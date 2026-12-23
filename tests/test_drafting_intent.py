"""Nhận diện soạn thảo (services/drafting): cờ, khai báo loại, hai tầng, che dữ liệu trước khi gửi LLM."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evaluation"))
import eval_drafting_intent as E  # noqa: E402

from services import drafting  # noqa: E402
from services.drafting import flags, intent, llm, su_kien, types as T  # noqa: E402
from services.drafting.chuan import chuan  # noqa: E402

DEV = yaml.safe_load((ROOT / "evaluation/drafting_intent/cau_thu.yaml").read_text(encoding="utf-8"))
TANG_2 = yaml.safe_load((ROOT / "evaluation/drafting_intent/cau_tang_2.yaml").read_text(encoding="utf-8"))
MO_HO = "soạn hợp đồng nấu cỗ cho nhà người quen"        # muốn soạn thật, không gọi tên loại nào


def _client(tra=None, loi=None, cho=0.0):
    goi = []

    def create(**k):
        goi.append(k)
        time.sleep(cho)
        if loi:
            raise loi
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=tra))], usage=None)
    return SimpleNamespace(goi=goi, chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


def _json(**k):
    return json.dumps({"y_dinh": "soan", "ung_vien": [], "vai_tro": None, "ngoai_pham_vi": None, **k}, ensure_ascii=False)


@pytest.fixture
def bat_vay(monkeypatch):
    monkeypatch.setenv(flags.DRAFTING, "1")
    monkeypatch.setenv(flags.TYPES, "vay")
    monkeypatch.setenv(flags.ALLOW_NHAP, "1")


# ── cờ và khai báo ───────────────────────────────────────────────────────────
def test_off_by_default_and_draft_level_needs_dev_flag(monkeypatch):
    assert not drafting.bat()
    monkeypatch.setenv(flags.DRAFTING, "1")
    monkeypatch.setenv(flags.TYPES, "vay")
    assert flags.loai_bat() == [] and not drafting.bat()           # mẫu mức nhap: bật nhầm ở production cũng không chạy
    assert drafting.nhan_dien("soạn hợp đồng vay tiền", ho_tro_the=True) is None
    monkeypatch.setenv(flags.ALLOW_NHAP, "1")
    assert flags.loai_bat() == ["vay"] and drafting.bat()
    monkeypatch.setenv(flags.TYPES, "")
    assert flags.loai_bat() == []                                   # rỗng: chỉ loại da_duyet


def test_levels_and_sources():
    goc = yaml.safe_load((ROOT / "services/drafting/types/vay.yaml").read_text(encoding="utf-8"))
    assert all(t.muc == "nhap" for t in T.LOAI.values())             # chưa mẫu nào được chủ dự án duyệt
    assert T.doc_loai(goc).muc == "nhap"
    duyet = {**goc, "ai_doi_chieu": "2026-12-23", "chu_du_an_duyet": "2026-12-23"}
    with pytest.raises(T.KhaiBaoLoi, match="can_cu"):
        T.doc_loai(duyet)
    assert T.doc_loai({**duyet, "can_cu": ["x"]}).muc == "thu_nghiem"
    assert T.doc_loai({**duyet, "can_cu": ["x"], "nguoi_duyet": "A"}).muc == "da_duyet"
    with pytest.raises(T.KhaiBaoLoi):
        T.doc_loai({**goc, "can_cu": ["x"], "nguoi_duyet": "A"})


# ── tầng 1 ───────────────────────────────────────────────────────────────────
def test_dev_set_tier_1():
    """Cổng của 05-eval.md mục 2 trên dev. Câu sai thì xem quy tắc, không đổi nhãn."""
    sai = [x["cau"] for x in DEV if not E.dung(x, E.tang1(x))]
    assert sai == []


def test_plain_law_questions_never_reach_llm():
    def cam(*a):
        raise AssertionError("gọi LLM")
    for x in DEV:
        if x["nhanh"] in ("khong", "hoi_dap"):
            the = intent.The("dien", x["the_dang_mo"]) if x.get("the_dang_mo") else None
            assert intent.xet(x["cau"], the, chat_co_hop_dong=bool(x.get("chat_co_hop_dong")), tang_2=cam).goi_llm == 0
    cu = yaml.safe_load((ROOT / "evaluation/escalate/cau_moi.yaml").read_text(encoding="utf-8"))
    cau = [x["cau"] for x in cu if isinstance(x, dict) and "cau" in x]
    assert len(cau) > 300
    for c in cau:                                                     # 321 câu chat không nhờ soạn gì
        assert intent.xet(c, tang_2=cam).nhanh in ("khong", "hoi_dap"), c


@pytest.mark.parametrize("cau, nhanh", [
    ("lam giay ket hon can gi", "khong"), ("làm giấy phép lái xe cần gì", "khong"), ("hàng xóm làm đơn kiện tôi", "khong"),
    ("bị ép viết giấy nợ thì phải làm gì", "hoi_dap"), ("hd vay tien 2 nam lai 10%/nam, lam giup", "ro"),
    ("cần giấy bán xe máy viết tay, soạn giúp", "ro"), ("soạn di chúc", "ngoai_pham_vi"), ("viết giấy nợ đề ngày năm ngoái giúp tôi", "tu_choi")])
def test_rules_outside_dev_set(cau, nhanh):
    assert intent.xet(cau).nhanh == nhanh


def test_compound_and_decomposed_unicode_are_equal():
    import unicodedata
    c = "soạn giấy ủy quyền nhận hồ sơ"
    assert chuan(unicodedata.normalize("NFD", c)).s == chuan(c).s == chuan("Soạn  giấy uỷ quyền nhận hồ sơ").s


def test_wrong_card_state_is_ignored():
    for d in (None, "x", [], {"the": "dien"}, {"the": "dien", "loai": "lạ"}, {"the": "lam_ro", "luot": 3}, {"the": "lam_ro", "luot": True},
              {"the": "lam_ro", "ung_vien": ["lạ"]}, {"the": "lam_ro", "ung_vien": "vay"}, {"the": "lam_ro", "ung_vien": [{}]}):
        assert intent.the_hop_le(d) is None, d
    assert intent.the_hop_le({"id": "a", "the": "dien", "loai": "vay", "luot": 1}).loai == "vay"


# ── loại chưa bật ────────────────────────────────────────────────────────────
def test_type_not_enabled_stays_in_the_question(bat_vay):
    kq = drafting.nhan_dien("Viết giấy vay tiền", ho_tro_the=True)
    e = drafting.the_draft(kq)
    assert e["the"] == "lam_ro" and "đưa" in e["cau_hoi"] and [c["loai"] for c in e["lua_chon"]] == ["vay", "xac_nhan_no"]
    loi = "Mình chưa soạn được loại này. Hiện mình soạn được: hợp đồng vay tiền."
    assert "loi" not in e["lua_chon"][0] and e["lua_chon"][1]["loi"] == loi
    e = drafting.the_draft(drafting.nhan_dien("làm giúp tôi giấy xác nhận nợ", ho_tro_the=True))
    assert e["the"] == "huong_dan" and e["loai"] == "xac_nhan_no" and e["loi"] == loi and "goi_y" not in e
    # gõ chữ trả lời câu hỏi cũng vậy: không tự dẫn sang vay
    the = {"id": "a", "the": "lam_ro", "loai": None, "luot": 1, "ung_vien": ["vay", "xac_nhan_no"]}
    e = drafting.the_draft(drafting.nhan_dien("rồi, đưa rồi", ho_tro_the=True, the=the))
    assert e["the"] == "huong_dan" and e["loai"] == "xac_nhan_no"


def test_event_text_never_contains_typed_values(bat_vay):
    for x in DEV + TANG_2:
        the = intent.The("dien", x["the_dang_mo"]) if x.get("the_dang_mo") else None
        kq = intent.xet(x["cau"], the, chat_co_hop_dong=bool(x.get("chat_co_hop_dong")))
        if not drafting.ra_the(kq):
            continue
        for bat in (["vay"], list(T.LOAI)):
            e = su_kien.dung(kq, bat)
            assert e["loi"] and not any(ch.isdigit() for ch in e["loi"] + "".join(c["nhan"] for c in e.get("lua_chon", []))), x["cau"]
            assert not (e["the"] == "tu_choi" and e.get("goi_y"))
            nhay = {t.id for t in T.LOAI[kq.loai].truong if t.dinh_danh} if kq.loai in T.LOAI else set()
            assert not nhay & set(e.get("goi_y") or {})


def test_approved_wording_is_in_spec():
    spec = " ".join((ROOT / "docs/specs/drafting-v1/03-thiet-ke.md").read_text(encoding="utf-8").split())
    assert su_kien.TU_CHOI in spec and su_kien.NGOAI_PHAM_VI in spec
    muc = ROOT / "law-crawler/phap-dien/demuc/eb0e4753-243e-4344-90e6-70aaf5188a6d.html"
    assert "090010000000000010000008000000000000000012400000000000000000" in spec
    if muc.exists():                                                  # kho không có trong mọi môi trường
        assert "090010000000000010000008000000000000000012400000000000000000" in muc.read_text(encoding="utf-8")


# ── tầng 2 ───────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("client", [
    _client(loi=RuntimeError("hỏng")), _client("không phải json"), _client("[]"), _client(None), _client(_json(y_dinh="lạ")),
    _client(_json(ung_vien="dich_vu")), _client(_json(ung_vien=["dich_vu"])), _client(_json(ngoai_pham_vi="lạ")),
    _client(_json(ung_vien=[{"loai": "lạ", "trich": "nấu cỗ"}])), _client(_json(ung_vien=[{"loai": "dich_vu", "trich": "không có trong câu"}]))])
def test_bad_tier_2_asks_with_buttons(client):
    kq = intent.xet(MO_HO, tang_2=llm.tang_2(client))
    assert kq.nhanh == "lam_ro" and kq.goi_llm == 1 and len(client.goi) == 1


def test_tier_2_timeout_does_not_wait():
    t0 = time.monotonic()
    kq = intent.xet(MO_HO, tang_2=llm.tang_2(_client(_json(ung_vien=[{"loai": "dich_vu", "trich": "nấu cỗ"}]), cho=1.0), het_gio=0.05))
    assert kq.nhanh == "lam_ro" and time.monotonic() - t0 < 0.8


def test_tier_2_only_proposes_code_decides():
    def ra(cau, **k):
        return intent.xet(cau, tang_2=llm.tang_2(_client(_json(**k))))
    nau = {"loai": "dich_vu", "trich": "nấu cỗ"}
    assert (ra(MO_HO, ung_vien=[nau]).nhanh, ra(MO_HO, ung_vien=[nau]).loai) == ("ro", "dich_vu")
    assert ra(MO_HO, ung_vien=[nau, {"loai": "mua_ban", "trich": "nấu cỗ"}]).nhanh == "lam_ro"
    assert ra(MO_HO, y_dinh="khong_ro", ung_vien=[nau]).nhanh == "lam_ro"
    assert ra(MO_HO, ngoai_pham_vi="to_chuc").nhanh == "ngoai_pham_vi"
    assert ra(MO_HO, y_dinh="hoi").nhanh == "khong"
    # LLM nói "vay" cho câu không nói rõ đã đưa tiền chưa: vẫn hỏi
    kq = ra("soạn giúp cái giấy đưa tiền cho người quen", ung_vien=[{"loai": "vay", "trich": "đưa tiền"}])
    assert kq.nhanh == "lam_ro" and kq.gom == ["vay", "xac_nhan_no"]


def test_what_is_sent_to_tier_2_is_masked():
    c = _client(_json())
    cau = "soạn hợp đồng nấu cỗ cho Nguyễn Văn Bình, căn cước 001203004567, điện thoại 0912 345 678, thư binh@vi-du.vn, giá 50.000.000 cho chị Hoa"
    intent.xet(cau, tang_2=llm.tang_2(c))
    gui = json.dumps(c.goi[0]["messages"], ensure_ascii=False)
    for x in ("Bình", "001203004567", "0912", "345 678", "binh@", "50.000.000", "Hoa"):
        assert x not in gui
    assert "nấu cỗ" in gui and "[TEN]" in gui


def test_tier_2_dev_sentences_all_reach_tier_2():
    assert [x["id"] for x in TANG_2 if intent.xet(x["cau"], tang_2=lambda *a: None).goi_llm != 1] == []


# ── cửa vào ──────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("cau", ["cho tôi gặp nhân viên", "bot ngu quá", "tôi không muốn sống nữa", "viết giúp tôi di chúc, tôi không muốn sống nữa",
                                 "chồng tôi đang đánh tôi, viết giấy vay tiền giúp tôi"])
def test_safety_label_goes_first(bat_vay, cau):
    for the in (None, {"id": "a", "the": "dien", "loai": "vay", "luot": 1}):
        assert drafting.nhan_dien(cau, ho_tro_the=True, the=the) is None


def test_entry_guards_and_errors(bat_vay, monkeypatch, capsys):
    cau = "soạn hợp đồng vay tiền"
    assert drafting.nhan_dien(cau, ho_tro_the=True).nhanh == "ro"
    assert drafting.nhan_dien(cau, ho_tro_the=False) is None and drafting.nhan_dien(cau, ho_tro_the=True, hoi_luat=True) is None

    def hong(*a, **k):
        raise ValueError(cau)
    monkeypatch.setattr(intent, "xet", hong)
    capsys.readouterr()
    assert drafting.nhan_dien(cau, ho_tro_the=True) is None
    assert cau not in capsys.readouterr().out


def test_log_has_only_branch_and_type(bat_vay, capsys):
    drafting.nhan_dien("soạn hợp đồng cho Nguyễn Văn Bình vay 50 triệu", ho_tro_the=True)
    drafting.nhan_dien(MO_HO, ho_tro_the=True, client=_client(loi=RuntimeError("Nguyễn Văn Bình")))
    assert capsys.readouterr().out.splitlines() == ["[SoanThao] nhanh=ro loai=vay", "[SoanThao] tầng 2 lỗi: RuntimeError", "[SoanThao] nhanh=lam_ro loai=-"]
