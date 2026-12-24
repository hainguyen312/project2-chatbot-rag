"""Hướng dẫn cho loại chưa có mẫu (docs/specs/drafting-v1/08-loai-chua-co-mau.md), cờ DRAFTING_HUONG_DAN."""
from __future__ import annotations

import copy
import dataclasses
import hashlib
import json
from datetime import date
from pathlib import Path

import pytest
import yaml

from services import drafting
from services.contract_review import contract_types, flags as co_ra_soat
from services.drafting import flags, huong_dan as H, types as T

ROOT = Path(__file__).resolve().parent.parent
BO = [x for f in ("cau_thu", "cau_moi", "cau_vong_cuoi", "cau_tang_2") for x in yaml.safe_load((ROOT / f"evaluation/drafting_intent/{f}.yaml").read_text(encoding="utf-8"))]
DA_DUYET = yaml.safe_load((ROOT / "tests/data_drafting_huong_dan_da_duyet.yaml").read_text(encoding="utf-8")) or {}


@pytest.fixture(autouse=True)
def moi_truong(monkeypatch):
    for k, v in ((flags.DRAFTING, "1"), (flags.USERS, "u1"), (flags.TYPES, "vay,xac_nhan_no"), (flags.ALLOW_NHAP, "1"), (flags.HUONG_DAN, "1"), (co_ra_soat.V2, "1")):
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(H, "hom_nay", lambda: date(2026, 12, 25))


def _duyet(monkeypatch, *ma):
    """Coi như chủ dự án đã duyệt đúng các mục này, các mục khác thì chưa."""
    for k, m in H.MUC.items():
        monkeypatch.setitem(H.MUC, k, dataclasses.replace(m, muc="thu_nghiem" if k in ma else "nhap"))


def _ra(cau, uid="u1", client=None, x=None):
    the = {"id": "a", "the": "dien", "loai": x["the_dang_mo"], "luot": 1} if x and x.get("the_dang_mo") else None
    kq = drafting.nhan_dien(cau, uid=uid, ho_tro_the=True, client=client, the=the, chat_co_hop_dong=bool(x and x.get("chat_co_hop_dong")))
    return kq, drafting.the_draft(kq) if drafting.ra_the(kq) else None


@pytest.mark.parametrize("cau, ma", [
    ("soạn hợp đồng bán đất cho em trai tôi", "nha_dat"), ("làm hợp đồng tặng cho nhà cho con", "nha_dat"), ("soạn hợp đồng thế chấp sổ đỏ", "nha_dat"), ("soan hop dong mua ban nha", "nha_dat"),
    ("viết di chúc giúp bố tôi", "di_chuc"), ("soan di chuc", "di_chuc"), ("soạn giúp giấy tờ để lại căn nhà cho con gái khi tôi mất", "di_chuc"), ("soạn di chúc chia thừa kế", "di_chuc"),
    ("soạn văn bản chia thừa kế nhà của bố tôi đã mất", "chia_di_san"), ("soạn văn bản từ chối nhận di sản", "chia_di_san"), ("làm giấy khai nhận di sản giúp tôi", "chia_di_san"),
    ("soạn thoả thuận chia tài sản vợ chồng", "tai_san_vo_chong"), ("viết đơn ly hôn giúp tôi", "ly_hon"), ("soạn thoả thuận nuôi con sau ly hôn", "ly_hon"),
    ("làm giấy uỷ quyền cho anh tôi bán nhà", "uy_quyen_tai_san"), ("làm giấy uỷ quyền quản lý nhà cho em", "uy_quyen_tai_san"),
    ("soạn đơn xin nghỉ học", "don_to_khai"), ("viết giúp tôi đơn khiếu nại", "don_to_khai"), ("viet don xin nghi viec", "don_to_khai"),
    ("soạn tờ khai đăng ký khai sinh", "don_to_khai"), ("làm tờ khai thuế giúp tôi", "don_to_khai"),
    ("soạn giấy cho mượn đồ", "muon_do"), ("viết giấy mượn xe máy giúp tôi", "muon_do"), ("soạn hợp đồng gia công quần áo", "gia_cong"),
    ("soạn hợp đồng hợp tác làm ăn với bạn", "hop_tac"), ("soạn hợp đồng góp vốn mở quán với bạn", "hop_tac"), ("soạn hợp đồng góp vốn vào công ty", "to_chuc"),
    ("soạn hợp đồng lao động", "lao_dong"), ("soạn hợp đồng thuê giúp việc", "lao_dong"), ("soạn hợp đồng vay tiền với ngân hàng", "to_chuc"),
    ("soạn hợp đồng đặt cọc mua nhà", "dat_coc"), ("soạn hợp đồng mua bán máy tính cũ", "mua_ban"), ("soạn giấy bán xe máy", "ban_xe"),
    ("soạn hợp đồng thuê người thiết kế web", "dich_vu"), ("soạn hợp đồng thuê phòng trọ", "thue_nha"),
])
def test_sentence_gets_the_right_guide(cau, ma):
    kq, the = _ra(cau)
    assert kq.huong_dan == ma and the["the"] == "huong_dan" and the["loi"] == H.loi(ma)
    assert the.get("moi_ra_soat") == ((H.MUC[ma].khai_bao.get("moi") or H.MOI) if H.MUC[ma].khai_bao.get("ra_soat") else None)


@pytest.mark.parametrize("cau", [
    "soạn hợp đồng cho thuê đất", "làm giấy uỷ quyền ra toà",                              # chưa có mục, chưa xác minh: câu cũ
    "tờ khai đăng ký khai sinh cần những gì", "tôi viết tờ khai bị trả lại", "điền tờ khai thuế thế nào", "hôm qua tôi soạn tờ khai rồi",
    "viết đơn vay tiền cho em trai", "viết đơn xác nhận nợ giúp tôi", "đơn giản là tôi muốn soạn hợp đồng", "soạn công văn trả lời",
    "soạn hợp đồng cho mượn nhà", "soạn giấy cho mượn tiền", "viết giấy mượn 5 triệu", "mượn xe bạn rồi làm hỏng thì sao", "soạn hợp đồng cho thuê xe máy",
])
def test_other_sentences_keep_the_old_answer(cau, monkeypatch):
    moi = _ra(cau)
    monkeypatch.setenv(flags.HUONG_DAN, "0")
    assert moi == _ra(cau) and moi[0].huong_dan is None


def test_chat_and_cards_are_never_taken_over(monkeypatch):
    """Bộ dev: chỉ lượt vốn đã ra câu "chưa soạn được", và vài câu hỏi chung không có lựa chọn, đổi sang hướng dẫn.
    Câu đi như chat, thẻ điền, sửa ô, từ chối giữ nguyên."""
    bat = _ket_qua_bo_dev()
    monkeypatch.setenv(flags.HUONG_DAN, "0")
    tat = _ket_qua_bo_dev()
    khac = {k for k in tat if bat[k] != tat[k]}
    assert khac and all(tat[k][1]["the"] == "huong_dan" for k in khac if tat[k][1]["the"] != "lam_ro")
    assert {k: bat[k][0].huong_dan for k in khac if bat[k][0].huong_dan and tat[k][1]["the"] == "lam_ro"} == {"t017": "don_to_khai", "t018": "don_to_khai"}


def _ket_qua_bo_dev():
    ra = {}
    for x in BO:
        kq, the = _ra(x["cau"], x=x)
        ra[x["id"]] = (kq, the or {"the": "chat"})
    return ra


def test_type_with_a_template_uses_the_template(monkeypatch):
    """Loại đã bật thì ra thẻ điền; hướng dẫn chỉ dành cho loại chưa bật."""
    monkeypatch.setattr(flags, "loai_bat", lambda: ["vay", "dat_coc"])
    kq, the = _ra("soạn hợp đồng đặt cọc")
    assert kq.huong_dan is None and the["the"] == "dien"


def test_options_of_a_question_carry_the_guide(monkeypatch):
    xs = {c["loai"]: c for c in _ra("soạn hợp đồng mua bán")[1]["lua_chon"]}
    assert xs["dat_coc"]["loi"] == H.loi("dat_coc") and xs["dat_coc"]["moi_ra_soat"] == H.MOI
    assert xs["ban_xe"]["loi"] == H.loi("ban_xe") and "moi_ra_soat" not in xs["ban_xe"]


def test_review_offer_only_when_review_can_take_it(monkeypatch):
    """Mời rà soát mà bấm vào lại báo chưa hỗ trợ thì tệ hơn không mời."""
    assert all(contract_types.ho_tro(m.khai_bao["ra_soat"]) for m in H.MUC.values() if m.khai_bao.get("ra_soat"))
    assert not any(m.khai_bao.get("ra_soat") for m in H.MUC.values() if m.khai_bao["nhom"] != "B")      # không mời ở di chúc, nhà đất, đơn nộp toà
    monkeypatch.setenv(co_ra_soat.V2, "0")
    assert "moi_ra_soat" not in _ra("soạn hợp đồng đặt cọc")[1]


def test_button_text_is_the_same_in_both_places():
    s = (ROOT / "frontend/src/components/chat/SoanMenu.tsx").read_text(encoding="utf-8")
    assert H.NUT_RA_SOAT in s


@pytest.mark.parametrize("tat", [{flags.HUONG_DAN: "0"}, {flags.HUONG_DAN: ""}, {flags.ALLOW_NHAP: "0"}])
def test_flag_off_or_nothing_approved_changes_nothing(monkeypatch, tat):
    """Tắt cờ, hoặc bật cờ mà chưa mục nào được duyệt (như ở production): mọi câu trả lời giữ nguyên từng byte."""
    _duyet(monkeypatch)
    for k, v in tat.items():
        monkeypatch.setenv(k, v)
    xs = [x for x in BO if x["nhanh"] in ("ngoai_pham_vi", "lam_ro", "ro")]
    a = [json.dumps(_ra(x["cau"], x=x)[1], ensure_ascii=False) for x in xs]
    monkeypatch.setattr(H, "gan", lambda kq, cau: kq)
    monkeypatch.setattr(H, "truoc_llm", lambda *k: None)
    monkeypatch.setattr(H, "cua_loai", lambda loai: {})
    assert a == [json.dumps(_ra(x["cau"], x=x)[1], ensure_ascii=False) for x in xs]


def test_only_approved_items_show_in_production(monkeypatch):
    monkeypatch.delenv(flags.ALLOW_NHAP)
    _duyet(monkeypatch, "di_chuc")
    assert _ra("soạn di chúc")[1]["loi"] == H.loi("di_chuc")
    # mục hợp nhất chưa duyệt thì hiện câu cũ, không lấy mục khác của cùng loại thay vào
    assert _ra("soạn văn bản từ chối nhận di sản")[1]["loi"] == drafting.su_kien.NGOAI_PHAM_VI
    assert _ra("soạn hợp đồng bán đất")[1]["loi"] == drafting.su_kien.NGOAI_PHAM_VI


def test_item_hides_itself_when_the_law_ends(monkeypatch):
    assert H.MUC["nha_dat"].het_han == date(2027, 6, 30)            # Luật Đất đai 47/2026/QH16 có hiệu lực 01/07/2027
    monkeypatch.setattr(H, "hom_nay", lambda: date(2027, 6, 30))
    assert _ra("soạn hợp đồng bán đất")[0].huong_dan == "nha_dat"
    monkeypatch.setattr(H, "hom_nay", lambda: date(2027, 7, 1))
    assert _ra("soạn hợp đồng bán đất")[1]["loi"] == drafting.su_kien.NGOAI_PHAM_VI
    assert _ra("soạn di chúc")[0].huong_dan == "di_chuc"


def test_only_for_listed_users(monkeypatch):
    assert _ra("soạn di chúc", uid="u2") == (None, None)
    monkeypatch.setenv(flags.DRAFTING, "0")
    assert _ra("soạn di chúc") == (None, None) and not flags.huong_dan()


def test_no_model_call_and_nothing_typed_comes_back():
    class May:
        def __getattr__(self, ten):
            raise AssertionError("không được gọi mô hình")
    for cau in ("soạn đơn xin nghỉ học cho Nguyễn Văn Bình", "soạn di chúc cho Nguyễn Văn Bình", "soạn tờ khai cho Nguyễn Văn Bình"):
        assert "Bình" not in json.dumps(_ra(cau, client=May())[1], ensure_ascii=False)


# ── nội dung ─────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("ma", list(H.MUC))
def test_every_item_has_sources_and_is_short(ma):
    d = H.MUC[ma].khai_bao
    assert len(H.loi(ma)) <= H.TOI_DA_CHU and d["ai_doi_chieu"]["ngay"] <= date.today()
    for x in d.get("can_cu") or []:
        n = H.NGUON[x["nguon"]]
        assert n["link"].startswith("https://") and n["link"].split("/")[2].endswith(("chinhphu.vn", "vbpl.vn")) and n["ngay_mo"] and n["so_hieu"]
        assert x.get("phu") or f"{x['dieu']}" in H.loi(ma).split("*Căn cứ:")[1]


def test_bad_declaration_fails_at_load():
    goc = H.MUC["nha_dat"].khai_bao
    for sua in ({"het_han": None}, {"can_cu": None}, {"ai_doi_chieu": None}, {"cho": "la"}, {"la": 1}, {"nguoi_duyet": "A"}, {"mo_dau": "a" * 900}, {"nhan": ["đơn"]}, {"ra_soat": "nha_dat"}, {"moi": "Có bản sẵn?"}):
        with pytest.raises(T.KhaiBaoLoi):
            H.doc_muc({**copy.deepcopy(goc), **sua}, H.NGUON)
    assert H.doc_muc({**goc, "chu_du_an_duyet": None}, H.NGUON).muc == "nhap"
    assert H.doc_muc({**goc, "chu_du_an_duyet": {"ten": "A"}}, H.NGUON).muc == "thu_nghiem"


def bam(d: dict) -> str:
    x = {k: v for k, v in d.items() if k not in {"phien_ban", "ai_doi_chieu", "chu_du_an_duyet", "nguoi_duyet", "khi", "tru", "nhan", "to_khai", "mac_dinh", "cho"}}
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()


def loi_duyet(d: dict, so: dict) -> str | None:
    cu, moi = (so.get(d["ma"]) or {}).get(d["phien_ban"]), bam(d)
    if cu and cu != moi:
        return f"{d['ma']}: nội dung phiên bản {d['phien_ban']} đã duyệt bị đổi. Đưa chu_du_an_duyet về null và tăng phien_ban."
    if d.get("chu_du_an_duyet") and not cu:
        return (f"{d['ma']}: chưa có trong data_drafting_huong_dan_da_duyet.yaml. Mục vừa đổi thì đưa chu_du_an_duyet về null. "
                f"Chủ dự án vừa duyệt đúng bản này thì thêm: {d['phien_ban']}: {moi}")
    return None


@pytest.mark.parametrize("ma", list(H.MUC))
def test_approved_item_is_what_was_approved(ma):
    d = H.MUC[ma].khai_bao
    assert loi_duyet(d, DA_DUYET) is None
    duyet = {**copy.deepcopy(d), "chu_du_an_duyet": {"ten": "A"}}
    assert "chưa có" in loi_duyet(duyet, {})
    so = {ma: {d["phien_ban"]: bam(d)}}
    assert loi_duyet(duyet, so) is None and "bị đổi" in loi_duyet({**duyet, "mo_dau": d["mo_dau"] + " Thêm."}, so)


def test_review_file_matches_what_users_will_see():
    f = ROOT / "docs/specs/drafting-v1/09-cau-chu-huong-dan.md"
    assert f.read_text(encoding="utf-8") == H.ban_gop(), "Chạy lại: python scripts/ghi_cau_chu_huong_dan.py"


def test_production_default_is_off():
    s = (ROOT / "docker-compose.prod.yml").read_text(encoding="utf-8")
    assert "DRAFTING_HUONG_DAN: ${DRAFTING_HUONG_DAN:-0}" in s and "DRAFTING_ALLOW_NHAP" not in s
