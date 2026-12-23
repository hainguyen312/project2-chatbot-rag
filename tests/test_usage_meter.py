"""Đo token/chi phí API thật (services/usage_meter.py) — không cần MySQL/OpenAI."""
import ast
import queue
import threading
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, Optional

import pytest
import yaml
from fastapi import FastAPI, Header, HTTPException
from fastapi.testclient import TestClient

from services import agentic_rag, auth_guard, usage_api, usage_meter, utils
from services.llm_client import RoutedClient

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def rows(monkeypatch):
    q: "queue.Queue[dict]" = queue.Queue()
    monkeypatch.setattr(usage_meter, "_q", q)
    monkeypatch.setattr(usage_meter, "_ensure_worker", lambda: None)
    monkeypatch.setattr(usage_meter, "ENABLED", True)
    prices = {"gpt-4o-mini": {"in": 0.15, "out": 0.60, "cached_in": 0.075},
              "text-embedding-3-small": {"in": 0.02, "out": 0.0}}
    monkeypatch.setattr(usage_meter, "_prices", lambda: prices)

    def take() -> list[dict]:
        out = []
        while not q.empty():
            out.append(q.get())
        return out
    return take


def _usage(pin, pout, cached=0):
    return SimpleNamespace(prompt_tokens=pin, completion_tokens=pout,
                           prompt_tokens_details=SimpleNamespace(cached_tokens=cached))


def test_price_counts_cached_tokens_at_cached_rate(rows):
    # 1M vào (400k cache) + 100k ra: 600k*0.15 + 400k*0.075 + 100k*0.60 = 0.09 + 0.03 + 0.06
    assert usage_meter.price_usd("gpt-4o-mini", 1_000_000, 400_000, 100_000) == pytest.approx(0.18)


def test_dated_model_name_uses_base_price(rows):
    assert usage_meter.price_usd("gpt-4o-mini-2024-07-18", 1_000_000) == pytest.approx(0.15)


def test_unknown_model_has_no_price(rows):
    usage_meter.record_openai("agent", "model-la", _usage(10, 5))
    assert rows()[0]["usd"] is None


def test_unit_priced_services(rows):
    assert usage_meter.price_usd("tavily", units=2) == pytest.approx(2 * usage_meter.UNIT_PRICES["tavily"])
    assert usage_meter.price_usd("whisper-1", units=60) == pytest.approx(60 * usage_meter.UNIT_PRICES["whisper-1"])


def test_record_openai_carries_request_tags(rows):
    with usage_meter.scope(request_id="r1", user_id="u1", endpoint="chat"):
        usage_meter.record_openai("agent", "gpt-4o-mini", _usage(1000, 200, cached=600))
    r = rows()[0]
    assert (r["feature"], r["request_id"], r["user_id"], r["endpoint"]) == ("agent", "r1", "u1", "chat")
    assert (r["tokens_in"], r["cached_in"], r["tokens_out"]) == (1000, 600, 200)
    assert r["usd"] == pytest.approx((400 * 0.15 + 600 * 0.075 + 200 * 0.60) / 1e6)


def test_missing_usage_is_flagged_not_dropped(rows):
    usage_meter.record_openai("agent", "gpt-4o-mini", None)
    r = rows()[0]
    assert r["tokens_in"] == 0 and '"usage_missing": true' in r["extra"]


def test_scoped_iter_tags_every_step_even_across_threads(rows):
    def gen():
        for i in range(3):
            usage_meter.record("step", extra={"i": i})
            yield i

    it = usage_meter.scoped_iter(gen(), {"request_id": "s1", "endpoint": "stream"})
    out = []
    for _ in range(3):  # mỗi bước ở một thread mới, như run_in_threadpool của Starlette
        t = threading.Thread(target=lambda: out.append(next(it)))
        t.start()
        t.join()
    assert out == [0, 1, 2]
    assert [r["request_id"] for r in rows()] == ["s1"] * 3
    assert usage_meter.current().get("request_id") is None  # không rò nhãn ra ngoài


def test_closing_scoped_iter_closes_inner_generator():
    closed = []

    def gen():
        try:
            yield 1
            yield 2
        finally:
            closed.append(True)

    it = usage_meter.scoped_iter(gen(), {"request_id": "c1"})
    assert next(it) == 1
    it.close()
    assert closed == [True]


def test_copy_context_run_keeps_tags_in_other_thread(rows):
    with usage_meter.scope(request_id="m1"):
        job = usage_meter.copy_context_run(usage_meter.record, "memory_extract", "gpt-4o-mini")
    t = threading.Thread(target=job)
    t.start()
    t.join()
    assert rows()[0]["request_id"] == "m1"


def test_disabled_meter_records_nothing(rows, monkeypatch):
    monkeypatch.setattr(usage_meter, "ENABLED", False)
    usage_meter.record("agent", "gpt-4o-mini", tokens_in=10)
    assert rows() == []


# ── Ghi theo nơi và model thật sự đã chạy ───────────────────────────────────
class _HetCredit(Exception):
    status_code = 429
    code = "insufficient_quota"


class _Stream(list):
    pass


def _client(ket_qua, **k):
    """client.chat.completions.create trả `ket_qua` (exception thì raise)."""
    def create(**kw):
        if isinstance(ket_qua, Exception):
            raise ket_qua
        return ket_qua
    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


def _resp(model, text="xin chào"):
    return SimpleNamespace(model=model, usage=_usage(1000, 100),
                           choices=[SimpleNamespace(message=SimpleNamespace(content=text, tool_calls=None))])


def _routed(openai, gateway, **k):
    return RoutedClient(openai, gateway, model="claude-haiku-5-5", model_map={"gpt-4.1": "claude-sonnet-5-5"}, **k)


def _goi_agent(client, stream=False):
    list(agentic_rag._answer_turn(client, {"model": "gpt-4.1", "messages": []}, stream))


@pytest.fixture
def gia(rows, monkeypatch):
    p = {"gpt-4.1": {"in": 2.0, "out": 8.0}, "claude-sonnet-5-5": {"in": 2.0, "out": 10.0}}
    monkeypatch.setattr(usage_meter, "_prices", lambda: p)
    return p


def test_openai_call_keeps_requested_model(rows, gia):
    _goi_agent(_routed(_client(_resp("gpt-4.1-2025-04-14")), _client(None)))
    r = rows()[0]
    assert (r["provider"], r["model"]) == ("openai", "gpt-4.1") and r["usd"] == pytest.approx(0.0028)


def test_gateway_call_uses_gateway_model_and_price(rows, gia):
    _goi_agent(_routed(_client(None), _client(_resp("claude-sonnet-5-5")), provider="gateway"))
    r = rows()[0]
    assert (r["provider"], r["model"]) == ("gateway", "claude-sonnet-5-5") and r["usd"] == pytest.approx(0.003)


def test_fallback_stream_is_recorded_as_gateway(rows, gia):
    chunks = _Stream([
        SimpleNamespace(model="claude-sonnet-5-5", usage=None,
                        choices=[SimpleNamespace(delta=SimpleNamespace(content="xin chào", tool_calls=None))]),
        SimpleNamespace(model="claude-sonnet-5-5", usage=_usage(1000, 100), choices=[])])
    _goi_agent(_routed(_client(_HetCredit("insufficient_quota")), _client(chunks), fallback=True), stream=True)
    r = rows()[0]
    assert (r["provider"], r["model"]) == ("gateway", "claude-sonnet-5-5") and r["usd"] == pytest.approx(0.003)


def test_server_reported_other_model_wins(rows, gia):
    _goi_agent(_routed(_client(None), _client(_resp("model-khac")), provider="gateway"))
    r = rows()[0]
    assert r["model"] == "model-khac" and r["usd"] is None


def test_failed_gateway_call_is_recorded_as_gateway(rows, gia, monkeypatch):
    monkeypatch.setattr(utils, "client", _routed(_client(None), _client(RuntimeError("hỏng")), provider="gateway"))
    assert utils._openai_chat([], model="gpt-4o-mini", feature="rewrite") is None
    r = rows()[0]
    assert (r["provider"], r["model"], r["ok"], r["tokens_in"]) == ("gateway", "claude-haiku-5-5", 0, 0)


def test_other_model_with_same_prefix_has_no_price(rows, gia):
    assert usage_meter.price_usd("gpt-4.1-nano", 1_000_000) is None
    assert usage_meter.price_usd("claude-sonnet-5-5-20260901", 1_000_000) == pytest.approx(2.0)


# ── Quyền và công tắc ───────────────────────────────────────────────────────
def _app(monkeypatch, role):
    """Router thật với đúng hàm require_admin của rag_api.py; Firebase và MongoDB là giả."""
    fn = next(n for n in ast.parse((ROOT / "rag_api.py").read_text(encoding="utf-8")).body
              if isinstance(n, ast.FunctionDef) and n.name == "require_admin")

    def verify(token):
        if token != "that":
            raise ValueError("token sai")
        return {"uid": "u1", "email": "a@example.com", "email_verified": True}

    ns = dict(Optional=Optional, Dict=Dict, Any=Any, Header=Header, HTTPException=HTTPException, auth_guard=auth_guard,
              firebase_admin=SimpleNamespace(_apps={"x": 1}), fb_auth=SimpleNamespace(verify_id_token=verify),
              _get_role=lambda email: role)
    exec(compile(ast.Module([fn], []), "rag_api", "exec", dont_inherit=True), ns)
    goi = []
    monkeypatch.setattr(usage_api, "summary", lambda days: goi.append(days) or {"days": days})
    monkeypatch.setattr(usage_api, "request_detail", lambda rid: goi.append(rid) or [])
    app = FastAPI()
    app.include_router(usage_api.build_router(ns["require_admin"]))
    return TestClient(app), goi


@pytest.mark.parametrize("path", ["/admin/usage", "/admin/usage/request/r1"])
def test_usage_is_admin_only(monkeypatch, path):
    for role in (None, "user"):
        client, goi = _app(monkeypatch, role)
        assert client.get(path).status_code == 401
        assert client.get(path, headers={"Authorization": "Bearer sai"}).status_code == 401
        assert client.get(path, headers={"Authorization": "Bearer that"}).status_code == 403
        assert goi == []                                            # không chạm tới số liệu
    client, goi = _app(monkeypatch, "admin")
    assert client.get(path, headers={"Authorization": "Bearer that"}).status_code == 200 and len(goi) == 1


def test_rag_api_mounts_usage_with_require_admin():
    assert "app.include_router(_build_usage_router(require_admin))" in (ROOT / "rag_api.py").read_text(encoding="utf-8")


def test_meter_can_be_switched_off_from_env_prod():
    env = yaml.safe_load((ROOT / "docker-compose.prod.yml").read_text(encoding="utf-8"))["services"]["backend"]["environment"]
    assert env["USAGE_METER"] == "${USAGE_METER:-1}"
