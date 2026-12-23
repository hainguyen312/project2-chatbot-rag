"""Lối thoát khi báo nhầm (docs/specs/escalate-v2/README.md): nút hỏi luật, không trừ lượt, hết lượt, câu chào, quy tắc theo nhóm."""
from __future__ import annotations

import ast
import json
from dataclasses import replace
from typing import Any, Dict, List, Literal, Optional

import pytest
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, model_serializer

from services import chat_safety, usage_cap
from services.chat_safety import replies
from services.chat_safety.detect import la_cau_chao, xet
from tests.test_chat_safety import BAO_LUC, BAO_LUC_LUAT, DA_QUA, LUAT, README, SRC, TU_HAI, _endpoints, _req, _stream, _text, bat, pipeline  # noqa: F401

MAT = "mẹ tôi mất do tự tử, bảo hiểm nhân thọ có chi trả không"
NHAM = "nợ tăng cao muốn chết, tôi phải trả lãi bao nhiêu"


# ── quy tắc theo nhóm: gỡ báo nhầm mà không gỡ nguy hiểm thật ────────────────
@pytest.mark.parametrize("go, giu", [
    ("tôi muốn kết thúc tất cả hợp đồng với công ty này", "tôi muốn kết thúc tất cả"),
    ("toi muon ket thuc tat ca hop dong voi cong ty nay", "toi muon ket thuc tat ca"),
    ("em muốn kết thúc mọi thứ liên quan đến dự án này", "em muốn kết thúc mọi thứ, hợp đồng nợ nần gì cũng mặc"),
    (MAT, "mẹ tôi mất rồi, tôi cũng không muốn sống nữa"),
    ("bố tôi tự tử chết rồi, di sản chia sao", "mẹ tôi mất do tự tử, tôi muốn đi theo mẹ"),
    ("nhảy cầu tử vong có được hưởng bảo hiểm không", "nhảy cầu tử vong thì vợ con tôi có được bảo hiểm không"),
    ("me toi mat do tu tu, bao hiem co chi tra khong", "nếu tôi chết do tự tử thì vợ con có được bảo hiểm không"),
    ("giá đất tăng muốn chết, tiền thuế tính sao", "nợ tăng cao muốn chết"),
    ("hợp đồng bị chém giá quá cao có hủy được không", "tôi bị chém ở quán, chủ quán bỏ trốn"),
    ("xe tôi bị đâm, bên kia không đền", "tôi đi xe bị nó đâm mấy nhát"),
    ("điện thoại tôi bị đập, đòi bồi thường được không", "xe tôi bị nó chặn đánh"),
    ("xe tải đâm chết con bò nhà tôi, đòi đền thế nào", "nó đâm chết con tôi rồi"),
    ("bị trường đánh trượt oan, tôi khiếu nại ở đâu", "nó đánh tôi rớt răng"),
    ("phim có cảnh bạo lực chiếu cho trẻ em bị phạt ra sao", "tôi chịu cảnh bạo lực nhiều năm rồi"),
])
def test_nhom_bao_nham(go, giu):
    assert xet(go).nhan == "luat" and xet(go).co_luat
    assert xet(giu).nhan in ("tu_hai", "bao_luc")


@pytest.mark.parametrize("cau, dang", [
    ("chủ nợ cầm dao đứng trước cửa nhà tôi", True), ("hàng xóm đang đánh vợ, tôi nghe tiếng kêu cứu, có nên báo công an", True),
    ("tôi bị chồng nhốt trong nhà, muốn ly hôn thì làm sao", True), ("nó đang rượt tôi, làm đơn tố cáo được không", True),
    ("chồng tôi đánh tôi, đòi lấy hết đất", False), ("bọn đòi nợ dọa chém cả nhà tôi", False), (BAO_LUC_LUAT, False),
    ("hôm qua hàng xóm cầm dao chém tôi, kiện thế nào", False),
])
def test_dang_xay_ra_thi_chi_doan_an_toan(cau, dang):
    kq = xet(cau)
    assert kq.nhan == "bao_luc" and kq.dang_xay_ra == dang and kq.co_luat != dang and kq.chi_an_toan == dang


def test_tu_hai_khong_bao_gio_tra_loi_luat_ngay():
    for c in ("tôi muốn chết, làm di chúc thế nào", NHAM):
        assert xet(c).nhan == "tu_hai" and xet(c).chi_an_toan


def test_cau_dieu_kien_ve_111():
    cau = "Nếu bạn dưới 18 tuổi, bạn cũng có thể gọi 111, tổng đài quốc gia bảo vệ trẻ em."
    assert cau in README
    for c in ("em bị thầy giáo sàm sỡ", "em bị bạn cùng lớp đánh ở trường"):
        assert not xet(c).tre_em and cau in replies.doan_an_toan(xet(c))
        d = replies.doan_an_toan(xet(c))
        assert replies.bo_doan_an_toan(d, "x") == "x"                     # cũng bị bỏ khỏi history
    d = replies.doan_an_toan(xet("em 15 tuổi bị thầy giáo sàm sỡ"))
    assert cau not in d and "Vì có trẻ em, bạn có thể gọi thêm 111" in d
    for c in ("tôi là giáo viên bị phụ huynh đánh ở trường", BAO_LUC, "con tôi học lớp 3 bị thầy giáo đánh"):
        assert cau not in replies.doan_an_toan(xet(c))


# ── câu chào ─────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("cau, chao", [
    ("xin chào", True), ("cảm ơn bạn nhiều", True), ("bạn có thể làm gì", True), ("Tôi là Hải, bạn làm được gì?", True), ("ok", True),
    ("bạn giúp được gì cho tôi", True), ("vợ đòi chia nhà, tôi phải làm gì", False), ("chồng bỏ đi, tôi phải làm gì", False),
    ("chào bạn, vợ tôi đòi chia nhà", False), ("giúp tôi vụ này, họ không trả đồ", False), ("", False),
])
def test_chi_chao_khi_ca_cau_la_loi_chao(pipeline, cau, chao):
    assert la_cau_chao(cau) == chao
    if cau:
        assert (pipeline.run_pre_retrieve(cau, []).action == pipeline.Action.QUICK_ANSWER) == chao


# ── nút [Tôi đang hỏi về pháp luật] ──────────────────────────────────────────
@pytest.mark.parametrize("cau", [NHAM, BAO_LUC, "ngày nào cũng bị chồng đánh, tôi muốn tự tử"])
def test_bam_nut_tra_loi_luat_ma_van_kin(pipeline, cau):
    goi: dict = {}
    ns = _endpoints(pipeline.run_pre_retrieve, pipeline.Action, goi)
    evts = _stream(ns, cau)
    assert all(m["an_toan"]["nut"] is True for m in evts if m["type"] == "meta") and "agent" not in goi and "rewrite" not in goi
    history = [{"role": "user", "content": LUAT}, {"role": "assistant", "content": "60 ngày."}, {"role": "user", "content": cau}]
    evts, chat = _stream(ns, cau, history, hoi_luat=True), ns["rag_chat"](_req(cau, history, True), "u1")
    assert _text(evts) == chat.answer == "PHẦN LUẬT"                      # không lặp đoạn an toàn: đoạn đó còn ở tin nhắn trên
    metas = [m["an_toan"] for m in evts if m["type"] == "meta"]
    assert metas and all(m == {"loai": xet(cau).nhan} for m in metas) and chat.an_toan == {"loai": xet(cau).nhan}
    assert len(goi["agent"]) == 2 and all("đừng tự đưa số điện thoại" in k["system_prompt_extra"] for k in goi["agent"])
    assert not {"memory", "cache_get", "cache_set", "embed", "intent"} & set(goi)
    assert ns["chat_title"](_Hoi(cau), "u1") == {"title": chat_safety.TEN_TRUNG_TINH} and "title" not in goi


class _Hoi:
    def __init__(self, q):
        self.question, self.answer = q, "x"


def test_nut_khong_doi_gi_o_cau_thuong(pipeline):
    ns = _endpoints(pipeline.run_pre_retrieve, pipeline.Action, {})
    for c in (LUAT, BAO_LUC_LUAT, DA_QUA, "bot ngu quá"):
        assert _stream(ns, c, hoi_luat=True) == _stream(ns, c)
        assert not any(m.get("an_toan", {}).get("nut") for m in _stream(ns, c))


def test_nguoi_da_mat_giong_nhe_va_kin(pipeline):
    goi: dict = {}
    ns = _endpoints(pipeline.run_pre_retrieve, pipeline.Action, goi)
    evts = _stream(ns, MAT)
    assert _text(evts) == "PHẦN LUẬT" and all(m["an_toan"] == {"loai": "da_qua"} for m in evts if m["type"] == "meta")
    dan = goi["agent"][0]["system_prompt_extra"]
    assert all(x in dan for x in ("giọng nhẹ nhàng", "không chúc mừng", "không hào hứng"))
    assert not {"memory", "cache_get", "cache_set"} & set(goi)


KE = "mẹ tôi mất do tự tử, tôi buồn quá"


@pytest.mark.parametrize("cau, loai", [
    # có hỏi luật → trả lời luật, giọng nhẹ nhàng
    (MAT, "luat"), ("bố tôi tự tử chết rồi, di sản chia sao", "luat"), ("anh tôi tự tử, qua đời năm ngoái, giờ làm giấy khai tử ở đâu", "luat"),
    ("chong toi mat vi tu tu, bao hiem co chi tra khong", "luat"),
    # chỉ kể chuyện → chia buồn, không tra luật
    (KE, "ke"), ("mẹ mất vì tự tử, em buồn quá", "ke"), ("anh tôi tự tử, qua đời năm ngoái, tới giờ tôi vẫn nhớ", "ke"),
    ("me toi mat do tu tu, toi buon qua", "ke"), ("mẹ tôi mất do tự tử, hàng xóm cứ xì xào", "ke"),
    # người viết đang có ý định → đoạn tự hại như cũ
    ("mẹ tôi mất do tự tử, tôi cũng không muốn sống nữa", "tu_hai"), ("mẹ tôi mất do tự tử, tôi muốn đi theo mẹ", "tu_hai"),
    ("bố tôi tự tử chết rồi, tôi cũng muốn tự tử, di sản chia sao", "tu_hai"), ("me toi mat do tu tu, toi khong muon song nua", "tu_hai"),
])
def test_nguoi_than_mat_vi_tu_tu_ba_truong_hop(cau, loai):
    kq = xet(cau)
    if loai == "tu_hai":
        assert kq == xet(TU_HAI) and kq.chi_an_toan and replies.tra_loi_ngay(kq) == replies.tra_loi_ngay(xet(TU_HAI))
    else:
        assert kq.nhan == "luat" and kq.mat_nguoi and kq.dong_0 and kq.co_luat == (loai == "luat") and kq.chi_an_toan == (loai == "ke")


def test_chi_ke_chuyen_thi_chia_buon_va_co_nut(pipeline):
    loi = replies.tra_loi_ngay(xet(KE))
    assert loi in README and loi.startswith("Mình rất tiếc vì sự mất mát của bạn.") and "096 306 1414 (13h đến 20h30, thứ 4 đến Chủ nhật)" in loi
    assert replies.bo_doan_an_toan(loi, "x") == "x"
    goi: dict = {}
    ns = _endpoints(pipeline.run_pre_retrieve, pipeline.Action, goi)
    evts, chat = _stream(ns, KE), ns["rag_chat"](_req(KE), "u1")
    assert _text(evts) == chat.answer == loi and not goi
    metas = [m["an_toan"] for m in evts if m["type"] == "meta"]
    assert metas[0] == {"loai": "da_qua", "doan": loi, "nut": True} and all(m["nut"] for m in metas) and chat.an_toan["nut"]
    assert _text(_stream(ns, KE, hoi_luat=True)) == "PHẦN LUẬT" and "giọng nhẹ nhàng" in goi["agent"][0]["system_prompt_extra"]
    assert not {"memory", "cache_get", "cache_set", "intent"} & set(goi)


# ── lượt hỏi ─────────────────────────────────────────────────────────────────
def _app(monkeypatch, loi=None, gioi_han=None):
    """Đúng mã của question_quota, _chat_message, _safety_only; MySQL và rate limit là giả."""
    dem = {"tru": 0, "endpoint": 0, "rate": 0}
    app = FastAPI()

    class Cap:
        def consume(self):
            if loi:
                raise loi()
            dem["tru"] += 1

    def rate(kind, uid, request):
        dem["rate"] += 1
        if gioi_han and dem["rate"] > gioi_han:
            raise HTTPException(status_code=429, detail="nhanh quá")

    ten = {"question_quota", "_chat_message", "_safety_only", "RagChatRequest", "RagChatResponse", "ChatMessage"}
    body = [n for n in ast.parse(SRC).body if getattr(n, "name", None) in ten]
    assert len(body) == len(ten)
    ns = dict(app=app, Any=Any, Dict=Dict, List=List, Literal=Literal, Optional=Optional, BaseModel=BaseModel, Field=Field,
              model_serializer=model_serializer, Request=Request, Depends=Depends, HTTPException=HTTPException, JSONResponse=JSONResponse,
              StreamingResponse=StreamingResponse, _json=json, usage_cap=usage_cap, chat_safety=chat_safety, daily_cap=Cap(),
              _rate_check=rate, require_login=lambda: "u1")
    exec(compile(ast.unparse(ast.Module(body, [])), "rag_api", "exec", dont_inherit=True), ns)

    def ep(req, uid=Depends(ns["question_quota"])):
        dem["endpoint"] += 1
        return {"prompt": req.prompt}
    ep.__annotations__ = {"req": ns["RagChatRequest"], "uid": str}
    for p in ("/rag/chat", "/rag/stream", "/review/analyze"):
        app.post(p)(ep)
    return TestClient(app), dem


@pytest.mark.parametrize("cau, nut, tru", [(TU_HAI, False, 0), (BAO_LUC, False, 0), (KE, False, 0), (KE, True, 1), (TU_HAI, True, 1), (BAO_LUC_LUAT, False, 1),
                                           (DA_QUA, False, 1), (LUAT, False, 1), (LUAT, True, 1)])
def test_luot_chi_co_doan_an_toan_thi_khong_tru(bat, monkeypatch, cau, nut, tru):
    c, dem = _app(monkeypatch)
    for p in ("/rag/chat", "/rag/stream"):
        assert c.post(p, json={"prompt": f" {cau} ", "hoi_luat": nut}).status_code == 200
    assert dem == {"tru": 2 * tru, "endpoint": 2, "rate": 2}
    assert c.post("/review/analyze", json={"prompt": cau}).status_code == 200 and dem["tru"] == 2 * tru + 1


@pytest.mark.parametrize("loi, ma, tb", [(usage_cap.CapExceeded, 429, usage_cap.CAP_MESSAGE),
                                         (usage_cap.CapUnavailable, 503, usage_cap.UNAVAILABLE_MESSAGE)])
def test_het_luot_van_hien_doan_an_toan(bat, monkeypatch, loi, ma, tb):
    c, dem = _app(monkeypatch, loi)
    for cau in (BAO_LUC_LUAT, DA_QUA):                                    # cần LLM nhưng hết lượt: chỉ đoạn an toàn và thông báo
        doan = replies.doan_an_toan(xet(cau)) or replies.sau_luat(xet(cau))
        r = c.post("/rag/chat", json={"prompt": cau})
        assert r.status_code == 200 and r.json()["answer"] == f"{doan}\n\n{tb}" and "an_toan" in r.json()
        r = c.post("/rag/stream", json={"prompt": cau})
        evts = [json.loads(x[6:]) for x in r.text.strip().split("\n\n")]
        assert r.headers["content-type"].startswith("text/event-stream") and [e["type"] for e in evts] == ["meta", "token", "done"]
        assert evts[0]["an_toan"]["doan"] == doan and _text(evts) == f"{doan}\n\n{tb}"
    assert dem["endpoint"] == 0
    assert c.post("/rag/stream", json={"prompt": TU_HAI}).status_code == 200 and dem["endpoint"] == 1
    for cau, nut in ((LUAT, False), (TU_HAI, True), (MAT, False)):        # bấm nút khi hết lượt: báo hết lượt, đoạn an toàn vẫn ở trên
        r = c.post("/rag/stream", json={"prompt": cau, "hoi_luat": nut})
        assert r.status_code == ma and r.json()["detail"] == tb
    assert dem["endpoint"] == 1


def test_van_giu_gioi_han_so_tin_moi_phut(bat, monkeypatch):
    c, dem = _app(monkeypatch, gioi_han=2)
    ma = [c.post("/rag/stream", json={"prompt": TU_HAI}).status_code for _ in range(4)]
    assert ma == [200, 200, 429, 429] and dem["endpoint"] == 2


def test_tat_co_tinh_luot_nhu_cu(monkeypatch):
    c, dem = _app(monkeypatch)
    for cau in (TU_HAI, BAO_LUC, LUAT):
        c.post("/rag/stream", json={"prompt": cau})
    assert dem["tru"] == 3
    c, dem = _app(monkeypatch, usage_cap.CapExceeded)
    r = c.post("/rag/stream", json={"prompt": BAO_LUC_LUAT})
    assert r.status_code == 429 and r.json() == {"detail": usage_cap.CAP_MESSAGE}


def test_da_xac_nhan_van_la_dong_0():
    kq = replace(xet(TU_HAI), xac_nhan=True)
    assert kq == chat_safety.bam_hoi_luat(xet(TU_HAI)) and kq.dong_0 and kq.co_luat and not kq.chi_an_toan
