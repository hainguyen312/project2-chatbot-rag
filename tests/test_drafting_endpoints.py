"""Soạn thảo trong /rag/chat và /rag/stream: lượt ra thẻ dừng sớm, câu hỏi thường đi đúng đường cũ."""
from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest
import yaml

from services.drafting import flags
from tests.test_chat_safety import SRC, _endpoints, _req, bat, pipeline  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
DEV = [x for f in ("cau_thu", "cau_moi", "cau_vong_cuoi") for x in yaml.safe_load((ROOT / f"evaluation/drafting_intent/{f}.yaml").read_text(encoding="utf-8"))]
# Câu nhắc cả phòng trọ lẫn tiền cọc: nút gợi ý là đặt cọc, nhãn là thuê nhà. Đã biết, không đổi nhãn.
GOI_Y_KHAC_NHAN = {next(x["id"] for x in DEV if x["cau"] == "mình muốn trả phòng trọ sớm thì có mất tiền cọc không"): "dat_coc", "v055": "mua_ban"}      # v055: 05-eval.md, danh sách đã biết
TAT_CA = "vay,xac_nhan_no,uy_quyen_don_gian,thue_nha,dat_coc,mua_ban,ban_xe,dich_vu"


def _bat(monkeypatch, loai="vay", ai="u1"):
    for k, v in ((flags.DRAFTING, "1"), (flags.USERS, ai), (flags.TYPES, loai), (flags.ALLOW_NHAP, "1")):
        monkeypatch.setenv(k, v)


def _hoi(cau, x=None, ho_tro=True, history=()):
    r = _req(cau, history)
    r.ho_tro_the = ho_tro
    if x and x.get("the_dang_mo"):
        r.the_dang_mo = {"id": "a", "the": "dien", "loai": x["the_dang_mo"], "luot": 1}
    if x and x.get("chat_co_hop_dong"):
        r.review_id = "rv1"
    return r


def _chay(ns, tao):
    return [json.loads(x[6:]) for x in ns["rag_stream"](tao(), "u1")], vars(ns["rag_chat"](tao(), "u1"))


def test_draft_turn_stops_before_everything(pipeline, monkeypatch):  # noqa: F811
    _bat(monkeypatch)
    goi: dict = {}
    ns = _endpoints(pipeline.run_pre_retrieve, pipeline.Action, goi)
    for cau, the in (("soạn hợp đồng cho Nguyễn Văn Bình vay 50 triệu", "dien"), ("viết giấy vay tiền", "lam_ro"), ("soạn di chúc", "huong_dan"),
                     ("viết giấy nợ đề lùi ngày giúp tôi", "tu_choi")):
        evts, chat = _chay(ns, lambda: _hoi(cau))
        assert [(e["type"], e.get("stage")) for e in evts] == [("status", "reception"), ("status", "reception_done"), ("draft", None), ("done", None)]
        assert evts[1]["action"] == "draft" and evts[2]["the"] == the
        assert chat["draft"] == evts[2] and chat["answer"] == evts[2]["loi"] and chat["action"] == "draft"
        assert "Bình" not in json.dumps(evts, ensure_ascii=False)
    assert goi == {}                      # không agent, bộ nhớ, embedding, semantic cache, đặt tên, viết lại câu hỏi


@pytest.mark.parametrize("nhom", range(4))
def test_chat_questions_unchanged_when_on(pipeline, monkeypatch, nhom):  # noqa: F811
    """Mọi câu dev nhãn khong, hoi_dap: bật cờ thì sự kiện, câu trả lời và các lời gọi giống hệt khi tắt, chỉ thêm soan_loai."""
    xs = [x for x in DEV if x["nhanh"] in ("khong", "hoi_dap") and x["id"] != "v041"]       # v041: lỗi đã biết, 05-eval.md
    assert len(xs) == 116
    for x in xs[nhom::4]:
        ra = []
        for bat in (False, True):
            if bat:
                _bat(monkeypatch, TAT_CA)
            else:
                monkeypatch.delenv(flags.DRAFTING, raising=False)
            goi: dict = {}
            evts, chat = _chay(_endpoints(pipeline.run_pre_retrieve, pipeline.Action, goi), lambda: _hoi(x["cau"], x))
            loai = {e.pop("soan_loai", None) for e in evts if e["type"] == "meta"} | {chat.pop("soan_loai", None)}
            ra.append((evts, chat, repr(goi)))
            assert loai <= ({None, x.get("loai"), GOI_Y_KHAC_NHAN.get(x["id"])} if bat and (x["nhanh"] == "hoi_dap" or x["id"] in GOI_Y_KHAC_NHAN) else {None}), x["cau"]
        assert ra[0] == ra[1], x["cau"]


def test_off_or_unsupported_client_is_the_old_path(pipeline, monkeypatch):  # noqa: F811
    cau = "soạn hợp đồng vay tiền"
    ns = _endpoints(pipeline.run_pre_retrieve, pipeline.Action, {})
    cu = _chay(ns, lambda: _hoi(cau, ho_tro=False))
    assert _chay(ns, lambda: _hoi(cau)) == cu                         # tắt cờ, trình duyệt có gửi ho_tro_the
    _bat(monkeypatch)
    assert _chay(ns, lambda: _hoi(cau, ho_tro=False)) == cu           # bật cờ, trình duyệt cũ
    assert not any(e["type"] == "draft" for e in cu[0]) and "draft" not in cu[1]


@pytest.mark.parametrize("nhom", range(4))
def test_user_outside_the_list_is_the_flag_off_path(pipeline, monkeypatch, nhom):  # noqa: F811
    """Mọi câu dev, kể cả câu nhờ soạn: người ngoài DRAFTING_USERS nhận đúng sự kiện, câu trả lời và các lời gọi như khi tắt cờ."""
    from services.drafting import intent, llm

    def cam(*a, **k):
        raise AssertionError("không được nhận diện hay gọi mô hình cho người ngoài danh sách")
    monkeypatch.setattr(intent, "xet", cam)
    monkeypatch.setattr(llm, "tang_2", cam)
    for x in DEV[nhom::4]:
        ra = []
        for ai in (None, "", "u2, u3", "u1x", "*,u2"):
            if ai is None:
                monkeypatch.delenv(flags.DRAFTING, raising=False)
            else:
                _bat(monkeypatch, TAT_CA, ai)
            goi: dict = {}
            ra.append((*_chay(_endpoints(pipeline.run_pre_retrieve, pipeline.Action, goi), lambda: _hoi(x["cau"], x)), repr(goi)))
        assert all(r == ra[0] for r in ra[1:]), x["cau"]
        assert "soan_loai" not in json.dumps(ra[0][0]) and not ra[0][1].get("draft")


def test_star_or_uid_in_the_list_gets_the_card(pipeline, monkeypatch):  # noqa: F811
    for ai in ("*", " * ", "u1", "u2, u1"):
        _bat(monkeypatch, ai=ai)
        ns = _endpoints(pipeline.run_pre_retrieve, pipeline.Action, {})
        assert _chay(ns, lambda: _hoi("soạn hợp đồng vay tiền"))[1]["action"] == "draft", ai


def test_five_current_failures_are_no_longer_greetings(pipeline, monkeypatch):  # noqa: F811
    """01-hien-trang.md mục 1: các câu nhờ soạn bị trả lời bằng câu chào."""
    _bat(monkeypatch, TAT_CA)
    ns = _endpoints(pipeline.run_pre_retrieve, pipeline.Action, {})
    for x in DEV:
        if x["id"][0] != "v" and x["nhanh"] in ("ro", "lam_ro") and not x.get("the_dang_mo") and not x.get("chat_co_hop_dong"):
            assert _chay(ns, lambda: _hoi(x["cau"]))[1]["action"] == "draft", x["cau"]


def test_wiring_in_source():
    than = {n.name: ast.unparse(n) for n in ast.parse(SRC).body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    for f in ("_rag_chat", "rag_stream"):
        assert than[f].index("_nhan_dien_soan(") < than[f].index("_classify(")
    assert "ho_tro_the: bool = False" in than["RagChatRequest"] and "the_dang_mo: Optional[Any] = None" in than["RagChatRequest"]
