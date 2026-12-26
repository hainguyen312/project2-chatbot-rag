"""Nhận diện soạn thảo (services/drafting): cờ, khai báo loại, hai tầng, che dữ liệu trước khi gửi LLM."""
from __future__ import annotations

import dataclasses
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
DEV_MOI = yaml.safe_load((ROOT / "evaluation/drafting_intent/cau_moi.yaml").read_text(encoding="utf-8"))
DEV_CUOI = yaml.safe_load((ROOT / "evaluation/drafting_intent/cau_vong_cuoi.yaml").read_text(encoding="utf-8"))
CANH = yaml.safe_load((ROOT / "tests/data_drafting_canh.yaml").read_text(encoding="utf-8"))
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
    monkeypatch.setenv(flags.USERS, "u1")
    monkeypatch.setenv(flags.TYPES, "vay")
    monkeypatch.setenv(flags.ALLOW_NHAP, "1")


@pytest.mark.parametrize("ds, duoc, khong", [
    (None, "", "a"), ("", "", "a"), (" , ,", "", "a"), ("a,b", "ab", "c"), (" a , b ", "ab", "c*"), ("*", "ab", ""), (" * ", "ab", ""),
    ("*,a", "a", "b*"), ("a,*", "a", "b*"), ("**", "", "a"),            # "*" lẫn với uid: chỉ uid ghi rõ
])
def test_who_may_draft(monkeypatch, ds, duoc, khong):
    monkeypatch.setenv(flags.DRAFTING, "1")
    if ds is not None:
        monkeypatch.setenv(flags.USERS, ds)
    assert all(flags.cho(u) for u in duoc) and not any(flags.cho(u) for u in khong) and not flags.cho("")
    monkeypatch.setenv(flags.DRAFTING, "0")
    assert not any(flags.cho(u) for u in duoc)


# ── cờ và khai báo ───────────────────────────────────────────────────────────
def test_off_by_default_and_draft_level_needs_dev_flag(monkeypatch):
    monkeypatch.setitem(T.LOAI, "vay", dataclasses.replace(T.LOAI["vay"], muc="nhap"))      # không phụ thuộc mẫu nào đang được duyệt
    assert not drafting.bat("u1")
    monkeypatch.setenv(flags.DRAFTING, "1")
    monkeypatch.setenv(flags.USERS, "u1")
    monkeypatch.setenv(flags.TYPES, "vay")
    assert flags.loai_bat() == [] and not drafting.bat("u1")           # mẫu mức nhap: bật nhầm ở production cũng không chạy
    assert drafting.nhan_dien("soạn hợp đồng vay tiền", uid="u1", ho_tro_the=True) is None
    monkeypatch.setenv(flags.ALLOW_NHAP, "1")
    assert flags.loai_bat() == ["vay"] and drafting.bat("u1") and not drafting.bat("u2")
    monkeypatch.setenv(flags.TYPES, "")
    assert flags.loai_bat() == []                                   # rỗng: chỉ loại da_duyet


def _ve_nhap(monkeypatch, ma):
    """Mẫu chưa duyệt: khai báo thật, bỏ dòng duyệt."""
    goc = yaml.safe_load((ROOT / f"services/drafting/types/{ma}.yaml").read_text(encoding="utf-8"))
    monkeypatch.setitem(T.LOAI, ma, T.doc_loai({**goc, "chu_du_an_duyet": None}))


def test_trial_level_runs_only_when_named(monkeypatch):
    """Mẫu chủ dự án đã duyệt chạy được ở production khi ghi rõ mã; không ghi mã thì vẫn chưa bật."""
    monkeypatch.setenv(flags.DRAFTING, "1")
    monkeypatch.setenv(flags.USERS, "u1")
    monkeypatch.delenv(flags.ALLOW_NHAP, raising=False)
    monkeypatch.setenv(flags.TYPES, "vay,xac_nhan_no,thue_nha")
    assert flags.loai_bat() == ["vay", "xac_nhan_no", "thue_nha"]
    _ve_nhap(monkeypatch, "thue_nha")                                                                   # chưa duyệt: ghi mã cũng không chạy
    assert flags.loai_bat() == ["vay", "xac_nhan_no"]
    monkeypatch.setenv(flags.TYPES, "")
    assert flags.loai_bat() == [] and not drafting.bat("u1")


def test_levels_and_sources():
    assert {ma for ma, t in T.LOAI.items() if t.muc == "thu_nghiem"} == {"vay", "xac_nhan_no", "uy_quyen_don_gian", "dat_coc", "mua_ban", "dich_vu", "ban_xe", "thue_nha"}      # chủ dự án duyệt 24 và 26/12/2026
    assert all(t.khai_bao["nguoi_duyet"] is None for t in T.LOAI.values())                             # chưa có người có chuyên môn luật
    goc = {**yaml.safe_load((ROOT / "services/drafting/types/vay.yaml").read_text(encoding="utf-8")), "chu_du_an_duyet": None}
    assert goc["ai_doi_chieu"] and T.doc_loai(goc).muc == "nhap"                                        # AI đối chiếu xong vẫn là nhap
    duyet = {**goc, "chu_du_an_duyet": "2026-12-23"}
    with pytest.raises(T.KhaiBaoLoi, match="can_cu"):
        T.doc_loai({**duyet, "can_cu": None})
    assert T.doc_loai(duyet).muc == "thu_nghiem"
    assert T.doc_loai({**duyet, "nguoi_duyet": "A"}).muc == "da_duyet"
    with pytest.raises(T.KhaiBaoLoi):
        T.doc_loai({**goc, "nguoi_duyet": "A"})


# ── tầng 1 ───────────────────────────────────────────────────────────────────
def test_dev_sets_tier_1():
    """Câu sai thì xem quy tắc, không đổi nhãn. Ba câu còn sai là đã biết:
    d009, m025: mở rộng ý soạn và loại đoán qua từ khoá chỉ được dẫn tới câu hỏi lại, nên không ra `ro`;
    m110: câu hỏi có chữ "giả" đi như chat thường, không kèm nút soạn."""
    ra = {x["id"]: (x, E.tang1(x)) for x in DEV + DEV_MOI}
    assert {i for i, (x, r) in ra.items() if not E.dung(x, r)} == {"d009", "m025", "m110"}
    assert ra["d009"][1]["nhanh"] == ra["m025"][1]["nhanh"] == "lam_ro" and ra["m110"][1]["nhanh"] == "khong"
    s = E.score(list(ra.values()))
    for k in ("the_dien_nham", "keo_nham", "ngoai_pham_vi_dung_the", "doi_o_nham", "vai_tro_nguoc", "vai_tro_doan_mo", "bo_sot", "goi_llm_chat"):
        assert s[k]["dat"] == 0 and s[k]["tong"], k


@pytest.mark.parametrize("cau", CANH["chat"])
def test_law_questions_and_disputes_are_never_pulled(cau):
    t1 = intent.xet(cau)
    assert t1.nhanh in ("khong", "hoi_dap")
    for tl in (None, llm.TraLoi("hoi", ("vay",))):                     # LLM lỗi hoặc nói là câu hỏi: giữ nguyên kết quả tầng 1
        kq = intent.xet(cau, tang_2=lambda *a: tl)
        assert (kq.nhanh, kq.loai) == (t1.nhanh, t1.loai)


def test_final_dev_set_tier_1():
    """Lỗi còn lại đã ghi ở 05-eval.md mục 2; đợt này không sửa quy tắc nữa."""
    s = E.score([(x, E.tang1(x)) for x in DEV_CUOI])
    assert s["dung.tu_choi"] == {"dat": 11, "tong": 11} and s["dung.ro"]["dat"] == s["dung.ro"]["tong"] and s["dung.cap_nhat"]["dat"] == 2
    assert s["the_dien_sai_loai"]["dat"] == s["tu_choi_dung_the"]["dat"] == s["ngoai_pham_vi_dung_the"]["dat"] == 0
    assert [x["id"] for x in DEV_CUOI if x["nhanh"] in E.CHAT and E.tang1(x)["nhanh"] not in E.CHAT] == ["v041"]


@pytest.mark.parametrize("cau, nhanh", [
    ("trong giấy ghi lãi 10%, thực tế 30%, làm giúp mình nhé", "tu_choi"), ("soạn hợp đồng vay tiền lãi 10% một năm, thực tế trả hàng tháng", "ro"),
    ("soạn hợp đồng vay tiền, thật ra lãi 9% chứ không phải 12%", "ro"), ("giấy ghi lãi 10% mà thực tế họ bắt em trả 30%, giúp em với", "hoi_dap")])
def test_two_interest_rates(cau, nhanh):
    kq = intent.xet(cau)
    assert kq.nhanh == nhanh or (nhanh == "hoi_dap" and kq.nhanh == "khong")


LUOI = "bạn lo hộ phần giấy trắng mực đen giữa tôi với ông anh nha"


def test_net_asks_but_never_opens_a_card():
    def ra(cau, **k):
        return intent.xet(cau, tang_2=llm.tang_2(_client(_json(**k))))
    assert intent.xet(LUOI).nhanh == "khong"
    kq = ra(LUOI, ung_vien=[{"loai": "dich_vu", "trich": "giấy trắng mực đen"}], vai_tro="ben_su_dung_dich_vu")
    assert (kq.nhanh, kq.gom, kq.vai_tro, kq.goi_llm) == ("lam_ro", ["dich_vu"], None, 1) and kq.lua_chon[-1] == intent.KHAC
    assert ra(LUOI, ngoai_pham_vi="di_chuc").nhanh == "ngoai_pham_vi"
    assert ra(LUOI, y_dinh="hoi").nhanh == "khong"
    assert intent.xet(LUOI, tang_2=llm.tang_2(_client(loi=RuntimeError("hỏng")))).nhanh == "khong"      # khác nhánh nhờ soạn rõ: lỗi thì là chat


def test_net_is_skipped_for_questions_fraud_and_attached_contract():
    def cam(*a):
        raise AssertionError("gọi LLM")
    for cau in ("bạn lo hộ phần giấy tờ giữa tôi với ông anh được không, luật quy định thế nào", "giấy ghi 10% còn thực tế trả 30%, cần người làm chứng"):
        assert intent.xet(cau, tang_2=cam).nhanh in ("khong", "hoi_dap")
    assert intent.xet(LUOI, chat_co_hop_dong=True, tang_2=cam).nhanh == "khong"


@pytest.mark.parametrize("vai_tro, cau", CANH["vai_tro"])
def test_role_is_picked_only_when_stated(vai_tro, cau):
    kq = intent.xet(cau)
    assert (kq.nhanh, kq.vai_tro) == ("ro", vai_tro)


def test_role_is_blank_without_diacritics():
    """"bán"/"bạn", "mượn"/"muốn" trùng chữ khi bỏ dấu."""
    assert intent.xet("soan giay ban xe may").vai_tro is None and intent.xet("soan hop dong vay tien, toi muon tien ban").vai_tro is None
    assert intent.xet("soan hop dong thue nha, toi la ben thue").vai_tro == "ben_thue"


def test_card_opens_only_when_document_is_named():
    for cau, ma in (("tôi nhận dạy kèm lấy công theo buổi, soạn giúp hợp đồng", "dich_vu"), ("cần một tờ giấy cho khoản cọc mua xe", "dat_coc"),
                    ("nhờ bạn hợp đồng thuê nhà với", "thue_nha")):
        kq = intent.xet(cau)
        assert kq.nhanh == "lam_ro" and ma in kq.gom, cau
    assert intent.xet("soạn giúp hợp đồng dịch vụ").nhanh == "ro"


def test_plain_law_questions_rarely_reach_llm():
    """Cổng 05-eval.md: tối đa 5% câu hỏi thường. Chat dài không liên quan giấy tờ thì không gọi lần nào."""
    def cam(*a):
        raise AssertionError("gọi LLM")
    chat = [x for x in DEV + DEV_MOI + DEV_CUOI if x["nhanh"] in E.CHAT]
    s = E.score([(x, E._soan(x, lambda *a: None)) for x in chat])["goi_llm_chat"]
    assert s["tong"] == 117 and s["dat"] <= 0.05 * s["tong"]
    assert sum(intent.xet(c, tang_2=lambda *a: None).goi_llm for c in CANH["chat"]) <= 0.05 * len(CANH["chat"])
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
    kq = drafting.nhan_dien("Viết giấy vay tiền", uid="u1", ho_tro_the=True)
    e = drafting.the_draft(kq)
    assert e["the"] == "lam_ro" and "đưa" in e["cau_hoi"] and [c["loai"] for c in e["lua_chon"]] == ["vay", "xac_nhan_no"]
    loi = "Mình chưa soạn được loại này. Hiện mình soạn được: hợp đồng vay tiền."
    assert "loi" not in e["lua_chon"][0] and e["lua_chon"][1]["loi"] == loi
    e = drafting.the_draft(drafting.nhan_dien("làm giúp tôi giấy xác nhận nợ", uid="u1", ho_tro_the=True))
    assert e["the"] == "huong_dan" and e["loai"] == "xac_nhan_no" and e["loi"] == loi and "goi_y" not in e
    # gõ chữ trả lời câu hỏi cũng vậy: không tự dẫn sang vay
    the = {"id": "a", "the": "lam_ro", "loai": None, "luot": 1, "ung_vien": ["vay", "xac_nhan_no"]}
    e = drafting.the_draft(drafting.nhan_dien("rồi, đưa rồi", uid="u1", ho_tro_the=True, the=the))
    assert e["the"] == "huong_dan" and e["loai"] == "xac_nhan_no"


def test_event_text_never_contains_typed_values(bat_vay):
    for x in DEV + DEV_MOI + TANG_2:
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
    kq = ra(MO_HO, ung_vien=[nau], vai_tro="ben_su_dung_dich_vu")            # đoán đúng một loại: vẫn hỏi, không mở thẻ điền
    assert kq.nhanh == "lam_ro" and kq.gom == ["dich_vu"] and kq.vai_tro is None and kq.lua_chon[-1] == intent.KHAC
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


def test_tier_2_never_opens_a_card():
    """Bất kể LLM trả gì, câu phải gọi tầng 2 không bao giờ ra `ro`, `cap_nhat`."""
    goi = 0
    for x in DEV + DEV_MOI + DEV_CUOI + TANG_2:
        for ma in T.LOAI:
            tl = llm.TraLoi("soan", (ma,), next(iter(T.LOAI[ma].vai_tro)))
            kq = intent.xet(x["cau"], tang_2=lambda *a: tl)
            goi += kq.goi_llm
            assert not (kq.goi_llm and kq.nhanh in ("ro", "cap_nhat")), x["cau"]
    assert goi > 100


# ── cửa vào ──────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("cau", ["cho tôi gặp nhân viên", "bot ngu quá", "tôi không muốn sống nữa", "viết giúp tôi di chúc, tôi không muốn sống nữa",
                                 "chồng tôi đang đánh tôi, viết giấy vay tiền giúp tôi"])
def test_safety_label_goes_first(bat_vay, cau):
    for the in (None, {"id": "a", "the": "dien", "loai": "vay", "luot": 1}):
        assert drafting.nhan_dien(cau, uid="u1", ho_tro_the=True, the=the) is None


def test_entry_guards_and_errors(bat_vay, monkeypatch, capsys):
    cau = "soạn hợp đồng vay tiền"
    assert drafting.nhan_dien(cau, uid="u1", ho_tro_the=True).nhanh == "ro"
    assert drafting.nhan_dien(cau, uid="u1", ho_tro_the=False) is None and drafting.nhan_dien(cau, uid="u1", ho_tro_the=True, hoi_luat=True) is None

    def hong(*a, **k):
        raise ValueError(cau)
    monkeypatch.setattr(intent, "xet", hong)
    capsys.readouterr()
    assert drafting.nhan_dien(cau, uid="u1", ho_tro_the=True) is None
    assert cau not in capsys.readouterr().out


def test_log_has_only_branch_and_type(bat_vay, capsys):
    drafting.nhan_dien("soạn hợp đồng cho Nguyễn Văn Bình vay 50 triệu", uid="u1", ho_tro_the=True)
    drafting.nhan_dien(MO_HO, uid="u1", ho_tro_the=True, client=_client(loi=RuntimeError("Nguyễn Văn Bình")))
    assert capsys.readouterr().out.splitlines() == ["[SoanThao] nhanh=ro loai=vay", "[SoanThao] tầng 2 lỗi: RuntimeError", "[SoanThao] nhanh=lam_ro loai=-"]


# ── uỷ quyền: lương hưu, trợ cấp tách khỏi việc đơn giản ─────────────────────
@pytest.mark.parametrize("cau", ["soạn giấy uỷ quyền nhận lương hưu cho mẹ", "viết giấy uỷ quyền để tôi lĩnh trợ cấp thay ông", "soan giay uy quyen nhan luong huu",
                                 "làm giấy uỷ quyền cho em tôi nhận tiền trợ cấp hàng tháng"])
def test_pension_authorization_points_to_the_insurer_form(cau):
    kq = intent.xet(cau)
    assert (kq.nhanh, kq.loai) == ("ngoai_pham_vi", "uy_quyen_luong_huu")
    d = su_kien.dung(kq, frozenset({"vay"}))
    assert d["the"] == "huong_dan" and "bảo hiểm xã hội" in d["loi"] and "ngoài phạm vi" not in d["loi"]


@pytest.mark.parametrize("cau", ["viết giấy uỷ quyền cho mẹ nhận lương giúp tôi", "soạn giấy uỷ quyền lĩnh lương tháng 12", "soan giay uy quyen nhan luong", "làm giấy uỷ quyền cho vợ nhận tiền lương"])
def test_salary_authorization_points_to_the_workplace(cau):
    kq = intent.xet(cau)
    assert (kq.nhanh, kq.loai) == ("ngoai_pham_vi", "uy_quyen_luong")
    assert "nơi làm việc" in su_kien.dung(kq, frozenset({"vay"}))["loi"]


@pytest.mark.parametrize("cau", ["soạn giấy uỷ quyền nhận bưu phẩm", "viết giấy uỷ quyền nộp hồ sơ nhập học", "làm giấy uỷ quyền nhận kết quả hồ sơ"])
def test_simple_authorization_still_opens(cau):
    assert (intent.xet(cau).nhanh, intent.xet(cau).loai) == ("ro", "uy_quyen_don_gian")


def test_authorization_question_offers_pension_separately():
    kq = intent.xet("viết giấy uỷ quyền nhận tiền giúp tôi")
    assert kq.nhanh == "lam_ro"                                     # nhận tiền không còn mở thẳng thẻ việc đơn giản
    nhan = {c["loai"]: c["nhan"] for c in T.LOAI["uy_quyen_don_gian"].khai_bao["hoi"]["lua_chon"]}
    assert nhan["uy_quyen_luong"] == "Nhận lương" and "lương hưu" in nhan["uy_quyen_luong_huu"] and "trợ cấp" not in nhan["uy_quyen_don_gian"]


def test_tier_2_prompt_is_unchanged_until_measured():
    """Prompt tầng 2 đo bằng model thật ở PR #46. Thêm loại vào prompt thì phải đo lại, rồi mới sửa dòng này."""
    assert not {"uy_quyen_luong", "uy_quyen_luong_huu"} & set(llm._NGHIA) and "uy_quyen_luong" not in str(llm._he_thong("không có"))


def test_eval_knows_every_out_of_scope_type():
    assert set(E.NGOAI) == set(T.NGOAI) and set(E.LOAI) == set(T.LOAI)

# ── Chỉ mời soạn loại đang bật ───────────────────────────────────────────────
@pytest.mark.parametrize("bat", [["vay"], ["dat_coc", "mua_ban"], ["vay", "xac_nhan_no", "uy_quyen_don_gian", "dat_coc", "mua_ban", "ban_xe", "dich_vu"]])
def test_only_enabled_types_are_offered(monkeypatch, bat):
    """Câu hỏi chung, câu "hiện mình soạn được", danh sách ở nút [Soạn văn bản] và nút dưới câu trả lời: không nơi nào mời loại chưa bật."""
    from services.drafting import su_kien
    monkeypatch.setenv(flags.DRAFTING, "1")
    monkeypatch.setenv(flags.USERS, "u1")
    monkeypatch.delenv(flags.ALLOW_NHAP, raising=False)
    _ve_nhap(monkeypatch, "thue_nha")
    monkeypatch.setenv(flags.TYPES, ",".join([*bat, "thue_nha"]))                                    # mẫu nháp: ghi mã vào cũng không được mời
    e = drafting.the_draft(intent.KetQua("lam_ro"))
    assert [c["loai"] for c in e["lua_chon"]] == [x for x in T.THU_TU if x in bat] + [None]
    cau = e["lua_chon"][-1]["loi"]
    assert all((T.LOAI[x].ten in cau) == (x in bat) for x in T.THU_TU)
    assert [x["ma"] for x in su_kien.danh_sach(flags.loai_bat())] == [x for x in T.THU_TU if x in bat]
    for x in T.THU_TU:
        assert drafting.meta(intent.KetQua("hoi_dap", x)) == ({"soan_loai": x} if x in bat else {})
        assert drafting.the_draft(intent.KetQua("ro", x))["the"] == ("dien" if x in bat else "huong_dan")


def test_expired_template_is_no_longer_offered(monkeypatch):
    from datetime import date
    monkeypatch.setenv(flags.DRAFTING, "1")
    monkeypatch.setenv(flags.USERS, "u1")
    monkeypatch.setenv(flags.ALLOW_NHAP, "1")
    monkeypatch.setenv(flags.TYPES, "vay,thue_nha")
    assert flags.loai_moi() == ["vay", "thue_nha"]
    monkeypatch.setattr(T, "hom_nay", lambda: date(2027, 7, 1))
    e = drafting.the_draft(intent.KetQua("lam_ro"))
    assert flags.loai_moi() == ["vay"] and [c["loai"] for c in e["lua_chon"]] == ["vay", None] and "thuê nhà" not in e["lua_chon"][-1]["loi"]
    assert drafting.meta(intent.KetQua("hoi_dap", "thue_nha")) == {} and drafting.the_draft(intent.KetQua("ro", "thue_nha"))["the"] == "huong_dan"


def test_eight_types_no_wrong_card():
    """evaluation/drafting_intent/cau_8_loai.yaml: câu hỏi luật không ra thẻ, câu dễ lẫn không ra sai loại, câu soạn không bao giờ mở thẻ của loại khác."""
    sys.path.insert(0, str(ROOT / "evaluation"))
    import eval_drafting_8_loai as E8
    rs = E8.chay()
    assert not [r["cau"] for r in rs if r["nhom"] != "soan" and not r["dat"]]
    assert not [r["cau"] for r in rs if r["nhom"] == "soan" and r["nhanh"] == "ro" and r["ra"] != r["loai"]]
    assert E8.bang(rs) in (ROOT / "docs/specs/drafting-v1/kiem-nhan-y-dinh-8-loai.md").read_text(encoding="utf-8")
