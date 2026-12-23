"""Đầu nối LLM thứ hai (services/llm_client.py): định tuyến chat OpenAI ↔ gateway, không gọi mạng."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from services import llm_client as L

ENV = ("LLM_GATEWAY_API_KEY", "LLM_GATEWAY_BASE_URL", "LLM_GATEWAY_MODEL", "LLM_GATEWAY_MODEL_MAP", "LLM_PROVIDER",
       "LLM_GATEWAY_FALLBACK", "LLM_GATEWAY_REASONING_EFFORT", "LLM_GATEWAY_AGENT_MODEL", "OPENAI_AGENT_MODEL",
       "LLM_GATEWAY_REASONING_EFFORT_MAP")


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    for k in ENV:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-khong-that")


class HetCredit(Exception):
    status_code = 429
    code = "insufficient_quota"


class Fake:
    def __init__(self, ten, loi=None):
        self.ten, self.loi, self.goi = ten, loi, []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))
        self.embeddings = SimpleNamespace(create=lambda **kw: f"emb-{ten}")

    def _create(self, **kw):
        self.goi.append(kw)
        if self.loi:
            raise self.loi
        return f"tra-loi-{self.ten}"


def test_no_gateway_key_is_plain_openai():
    from openai import OpenAI

    c = L.make_client()
    assert type(c) is OpenAI                                     # tắt: y như trước


def test_default_models_haiku_and_sonnet(monkeypatch):
    monkeypatch.setenv("LLM_GATEWAY_API_KEY", "sk-gw-test")
    monkeypatch.setenv("OPENAI_AGENT_MODEL", "gpt-4.1")
    c = L.make_client()
    assert c.model_cho("gpt-4.1") == "claude-sonnet-5-5"          # agent + rà soát
    assert c.model_cho("gpt-4o-mini") == "claude-haiku-5-5"       # việc nhẹ
    monkeypatch.setenv("LLM_GATEWAY_AGENT_MODEL", "claude-opus-5-5")
    monkeypatch.setenv("LLM_GATEWAY_MODEL", "gemini-3.5-flash")
    c = L.make_client()
    assert (c.model_cho("gpt-4.1"), c.model_cho("gpt-4o-mini")) == ("claude-opus-5-5", "gemini-3.5-flash")
    monkeypatch.setenv("LLM_GATEWAY_MODEL_MAP", "gpt-4.1=claude-sonnet-5")
    assert L.make_client().model_cho("gpt-4.1") == "claude-sonnet-5"     # bảng riêng thắng


def test_make_client_with_key(monkeypatch):
    monkeypatch.setenv("LLM_GATEWAY_API_KEY", "sk-gw-test")
    monkeypatch.setenv("LLM_GATEWAY_MODEL_MAP", "gpt-4.1=claude-sonnet-5-5")
    c = L.make_client()
    assert isinstance(c, L.RoutedClient)
    assert c.provider == "openai" and c.fallback is False and c.gateway_model == L.DEFAULT_MODEL
    assert str(c._gateway.base_url).rstrip("/") == L.DEFAULT_BASE_URL
    assert c.model_cho("gpt-4.1") == "claude-sonnet-5-5" and c.model_cho("gpt-4o-mini") == L.DEFAULT_MODEL
    monkeypatch.setenv("LLM_PROVIDER", "khac")
    with pytest.raises(ValueError):
        L.make_client()


def test_provider_openai_default_no_fallback():
    oa, gw = Fake("openai"), Fake("gw")
    c = L.RoutedClient(oa, gw, model="gemini-3.5-flash")
    assert c.chat.completions.create(model="gpt-4o-mini", messages=[]) == "tra-loi-openai"
    assert gw.goi == []
    assert c.embeddings.create(input="x") == "emb-openai"       # embedding luôn đi OpenAI


def test_provider_gateway_replaces_model_keeps_params():
    oa, gw = Fake("openai"), Fake("gw")
    c = L.RoutedClient(oa, gw, model="gemini-3.5-flash", provider="gateway",
                       model_map={"gpt-4.1": "claude-sonnet-5-5"})
    tools = [{"type": "function", "function": {"name": "t"}}]
    assert c.chat.completions.create(model="gpt-4.1", messages=[{"role": "user", "content": "a"}], tools=tools,
                                     stream=True) == "tra-loi-gw"
    assert oa.goi == []
    assert gw.goi == [{"model": "claude-sonnet-5-5", "messages": [{"role": "user", "content": "a"}], "tools": tools,
                       "stream": True, "reasoning_effort": "minimal"}]       # Sonnet: minimal (đo 23/12/2026)
    c.chat.completions.create(model="gpt-4o-mini", messages=[])
    assert gw.goi[-1]["model"] == "gemini-3.5-flash"
    assert c.embeddings.create(input="x") == "emb-openai"


def test_fallback_only_on_out_of_credit():
    oa, gw = Fake("openai", loi=HetCredit("You exceeded your current quota")), Fake("gw")
    c = L.RoutedClient(oa, gw, model="gemini-3.5-flash", fallback=True)
    assert c.chat.completions.create(model="gpt-4o-mini", messages=[]) == "tra-loi-gw"
    assert len(oa.goi) == 1 and gw.goi[0]["model"] == "gemini-3.5-flash"

    khac = Fake("openai", loi=ValueError("lỗi khác"))
    c2 = L.RoutedClient(khac, Fake("gw"), model="m", fallback=True)
    with pytest.raises(ValueError):
        c2.chat.completions.create(model="gpt-4o-mini", messages=[])

    tat = L.RoutedClient(Fake("openai", loi=HetCredit("insufficient_quota")), Fake("gw"), model="m")
    with pytest.raises(HetCredit):                                # chưa bật fallback: lỗi như cũ
        tat.chat.completions.create(model="gpt-4o-mini", messages=[])


def test_reasoning_effort_only_on_gateway(monkeypatch):
    oa, gw = Fake("openai"), Fake("gw")
    c = L.RoutedClient(oa, gw, model="m", provider="gateway", reasoning_effort="low")
    c.chat.completions.create(model="x", messages=[], reasoning_effort="high")      # code tự đặt: giữ nguyên
    c.chat.completions.create(model="x", messages=[])
    assert [g["reasoning_effort"] for g in gw.goi] == ["high", "low"]
    L.RoutedClient(oa, gw, model="m", reasoning_effort="").chat.completions.create(model="x", messages=[])
    assert "reasoning_effort" not in oa.goi[-1]                                    # OpenAI: không thêm gì
    monkeypatch.setenv("LLM_GATEWAY_API_KEY", "sk-gw-test")
    assert L.make_client().reasoning_effort == "none"
    monkeypatch.setenv("LLM_GATEWAY_REASONING_EFFORT", "")
    assert L.make_client().reasoning_effort is None


def test_reasoning_effort_per_gateway_model(monkeypatch):
    """Đo 23/12/2026: Haiku cần none, Sonnet cần minimal để không tốn token suy nghĩ."""
    oa, gw = Fake("openai"), Fake("gw")
    c = L.RoutedClient(oa, gw, model="claude-haiku-5-5", provider="gateway", model_map={"gpt-4.1": "claude-sonnet-5-5"})
    c.chat.completions.create(model="gpt-4.1", messages=[])
    c.chat.completions.create(model="gpt-4o-mini", messages=[])
    assert [(g["model"], g["reasoning_effort"]) for g in gw.goi] == [("claude-sonnet-5-5", "minimal"),
                                                                     ("claude-haiku-5-5", "none")]
    monkeypatch.setenv("LLM_GATEWAY_API_KEY", "sk-gw-test")
    monkeypatch.setenv("LLM_GATEWAY_REASONING_EFFORT_MAP", "claude-haiku-5-5=low")
    assert L.make_client().reasoning_map == {"claude-sonnet-5-5": "minimal", "claude-haiku-5-5": "low"}
    monkeypatch.setenv("LLM_GATEWAY_REASONING_EFFORT", "")
    c = L.make_client()
    c._gateway = gw
    c.provider = "gateway"
    c.chat.completions.create(model="gpt-4.1", messages=[])
    assert "reasoning_effort" not in gw.goi[-1]                       # đặt rỗng: không gửi cho model nào


def test_la_het_credit():
    assert L.la_het_credit(HetCredit("x"))
    e = Exception("Error code: 429 - {'error': {'code': 'insufficient_quota'}}")
    assert L.la_het_credit(e)
    tam = Exception("Rate limit reached for gpt-4o-mini, please try again in 2s")
    tam.status_code = 429
    assert not L.la_het_credit(tam)                              # rate limit tạm thời: không đổi đầu nối
    loi500 = Exception("insufficient_quota")
    loi500.status_code = 500
    assert not L.la_het_credit(loi500)


def test_model_map_parse():
    assert L.doc_model_map("") == {}
    assert L.doc_model_map(" a = b , c=d ,") == {"a": "b", "c": "d"}
    with pytest.raises(ValueError):
        L.doc_model_map("a-b")


def test_shared_clients_use_make_client():
    import ast
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for rel in ("services/utils.py", "retrieve/two_stage_search.py"):
        src = (root / rel).read_text(encoding="utf-8")
        assert "client = make_client()" in src and "OpenAI()" not in src, rel
        ast.parse(src)
