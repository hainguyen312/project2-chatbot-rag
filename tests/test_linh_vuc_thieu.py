"""Chọn lĩnh vực thiếu ngay trong bước viết lại câu hỏi (cờ LINH_VUC_THIEU, mặc định tắt)."""
import json
from pathlib import Path

import pytest

import services.agentic_rag as A
from services import linh_vuc_thieu as L
from services import utils
from tests.conftest import FakeNeo4jDriver, assistant, tool_call

PD = {"source": "phapdien", "score": 0.95}


@pytest.fixture
def goi(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "gia")
    ra = {"tra_loi": "thủ tục đăng ký tạm trú\n1", "loi_goi": []}
    monkeypatch.setattr(utils, "_openai_chat", lambda m, **k: ra["loi_goi"].append(m) or ra["tra_loi"])
    return ra


def test_tat_co_thi_nhu_cu(goi, monkeypatch):
    monkeypatch.delenv("LINH_VUC_THIEU", raising=False)
    kq = utils.rewrite_query_v2("đăng ký tạm trú", [])
    chu = "".join(m["content"] for m in goi["loi_goi"][0])
    assert kq == goi["tra_loi"] and type(kq) is str
    assert "VIỆC THỨ HAI" not in chu and "Danh sách:" not in chu and "- Chỉ trả về 1 dòng\n" in chu


def test_bat_co_van_chi_mot_loi_goi(goi, monkeypatch):
    monkeypatch.setenv("LINH_VUC_THIEU", "1")
    kq = utils.rewrite_query_v2("đăng ký tạm trú", [])
    assert len(goi["loi_goi"]) == 1 and kq == "thủ tục đăng ký tạm trú" and kq.linh_vuc == L.TEN[0]


@pytest.mark.parametrize("tra_loi, cau, so", [
    ("nợ lương\n0", "nợ lương", None), ("nợ lương\n999", "nợ lương", None), ("nợ lương", "nợ lương", None),
    ("nợ lương\nbảo hiểm", "nợ lương", None), ("a b\n\n 2 ", "a b", 2), ("", "", None), (None, "", None),
])
def test_tach(tra_loi, cau, so):
    kq = L.tach(tra_loi)
    assert kq == cau and kq.linh_vuc == (L.TEN[so - 1] if so else None)


def test_danh_sach_phu_dung_cac_de_muc_thieu():
    thieu = json.loads((Path(__file__).parents[1] / "law-crawler/de_muc_thieu_20261204.json").read_text(encoding="utf-8"))
    co = [d for *_, ds in L.LINH_VUC for d in ds]
    assert len(co) == len(set(co)) == 80 and all(d in json.dumps(thieu, ensure_ascii=False) for d in co)


def test_ly_do_buoc_web():
    q = "điều kiện đăng ký tạm trú"
    assert A.web_verify_reason(q, [PD], set()) is None
    assert A.web_verify_reason(q, [PD], set(), linh_vuc="Cư trú") == f"{A.MISSING_FIELD}: Cư trú"
    assert A.web_verify_reason(q, [PD], {"web_search"}, linh_vuc="Cư trú") is None
    assert "luật hiện hành của lĩnh vực" in A.web_verify_instruction(f"{A.MISSING_FIELD}: Cư trú")["content"]


@pytest.mark.parametrize("linh_vuc", [None, "Cư trú"])
def test_agent_nhan_linh_vuc(linh_vuc, fake_retriever, fake_mysql, scripted_client, monkeypatch):
    monkeypatch.setattr(A, "web_verify_reason", lambda *a, linh_vuc=None, **k: nhan.append(linh_vuc))
    nhan: list = []
    client = scripted_client([assistant(tool_calls=[tool_call("vector_search", {"query": "x"})]), assistant("xong")])
    A.run_agentic_rag_sync(openai_client=client, retriever=fake_retriever, neo4j_driver=FakeNeo4jDriver(), user_prompt="tạm trú", history=[],
                           linh_vuc=linh_vuc)
    assert nhan == [linh_vuc]
