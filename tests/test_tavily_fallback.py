"""Tìm web qua Tavily: lưu tạm 24 giờ, ghi log khi hết hạn mức. Không gọi mạng."""
import importlib.util
import sys
import types
from pathlib import Path

import pytest

from services import usage_meter


class HetHanMuc(Exception):
    pass


@pytest.fixture
def T(monkeypatch):
    """Module thật (conftest thay bằng bản giả) với TavilyClient giả."""
    monkeypatch.setitem(sys.modules, "tavily", types.SimpleNamespace(TavilyClient=lambda api_key=None: None))
    spec = importlib.util.spec_from_file_location("tavily_that", Path(__file__).resolve().parents[1] / "retrieve" / "tavily_fallback.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.goi, m.ghi, m.gio, m.loi = [], [], [1000.0], None

    def search(**kw):
        m.goi.append(kw["query"])
        if m.loi:
            raise m.loi
        return {"results": [{"title": "Luật", "content": "luật điều khoản nghị định quy định", "url": "https://vbpl.vn/1", "score": 0.9}] if m.co else []}
    m.co = True
    monkeypatch.setattr(m, "client", types.SimpleNamespace(search=search))
    monkeypatch.setattr(m, "time", types.SimpleNamespace(monotonic=lambda: m.gio[0]))
    monkeypatch.setattr(usage_meter, "record", lambda *a, **k: m.ghi.append(k))
    return m


def test_same_query_within_24h_costs_no_credit(T):
    a = T.search_tavily("Luật  AI")
    a[0]["ten"] = "bị sửa ở nơi gọi"
    b = T.search_tavily("luật ai")                                  # khác hoa thường, khoảng trắng
    assert len(T.goi) == 1 and b[0]["ten"] == "Luật"
    assert [k["units"] for k in T.ghi] == [2, 0] and T.ghi[1]["extra"] == {"cache": True}
    T.gio[0] += 86399
    T.search_tavily("luật ai")
    assert len(T.goi) == 1
    T.gio[0] += 2
    T.search_tavily("luật ai")
    assert len(T.goi) == 2


def test_other_query_or_top_k_is_searched(T):
    T.search_tavily("a b"), T.search_tavily("a c"), T.search_tavily("a b", top_k=3)
    assert len(T.goi) == 3


def test_empty_and_failed_searches_are_not_kept(T):
    T.co = False
    assert T.search_tavily("x y") == [] and T.search_tavily("x y") == []
    T.loi = RuntimeError("mạng")
    assert T.search_tavily("x y") == []
    T.loi, T.co = None, True
    assert T.search_tavily("x y") and len(T.goi) == 4


def test_cache_is_bounded_keeps_no_query_text_and_can_be_off(T, monkeypatch):
    monkeypatch.setattr(T, "CACHE_MAX", 2)
    for q in ("một hai", "ba bốn", "năm sáu"):
        T.search_tavily(q)
    assert len(T._cache) == 2 and "ba bốn" not in repr(T._cache)
    T._cache.clear()
    monkeypatch.setattr(T, "CACHE_TTL", 0)
    T.search_tavily("một hai"), T.search_tavily("một hai")
    assert len(T.goi) == 5 and not T._cache


def test_quota_exhausted_is_logged_and_metered(T, capsys):
    T.loi = HetHanMuc("This request exceeds your plan's set usage limit. Please upgrade your plan")
    assert T.search_tavily("câu riêng của khách") == []
    out = capsys.readouterr().out
    assert "[Tavily] HẾT HẠN MỨC" in out and "câu riêng" not in out
    assert T.ghi[-1]["ok"] is False and T.ghi[-1]["units"] == 0 and T.ghi[-1]["extra"] == {"loi": "het_han_muc"}


def test_other_errors_are_not_called_quota(T, capsys):
    T.loi = HetHanMuc("Your request has been blocked due to excessive requests.")
    T.search_tavily("x y")
    assert "HẾT HẠN MỨC" not in capsys.readouterr().out and T.ghi[-1]["extra"] == {"loi": "HetHanMuc"}
    e = Exception("")
    e.response = types.SimpleNamespace(status_code=432)
    assert T.het_han_muc(e)
