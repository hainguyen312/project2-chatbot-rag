"""evaluation/review_matching.py + eval_review.py + adapter evalhub "review": chạy offline, không gọi dịch vụ thật."""
from __future__ import annotations

import json
import os
import sys
from collections import Counter
from types import SimpleNamespace

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evaluation"))

import eval_review as ER  # noqa: E402
import review_matching as M  # noqa: E402
from services.evalhub.suites import SUITES_BY_ID, norm_review  # noqa: E402
from tests.conftest import ScriptedChatClient, assistant  # noqa: E402


# ── Bộ case ─────────────────────────────────────────────────────────────────
@pytest.fixture(scope="module")
def cases():
    return M.load_cases()


def test_all_cases_valid(cases):
    assert M.validate_all(cases) == {}


def test_case_set_shape(cases):
    khac = [c for c in cases if c["loai_hop_dong"] == M.KHAC]
    cases = [c for c in cases if c["loai_hop_dong"] != M.KHAC]
    goc = [c for c in cases if not c.get("hop_dong_tu")]
    cap = [c for c in cases if c.get("hop_dong_tu")]
    assert len(cases) == 30 and len(goc) == 24 and len(cap) == 6
    assert len(khac) == 8
    assert Counter(c["loai_hop_dong"] for c in goc) == {k: 4 for k in M.LOAI_HOP_DONG}
    assert sum(1 for c in goc if c.get("ban_sach")) == 6
    # mỗi case cặp đổi bên người dùng so với case gốc
    by_id = {c["id"]: c for c in cases}
    for c in cap:
        assert c["ben_nguoi_dung"] != by_id[c["hop_dong_tu"]]["ben_nguoi_dung"]
        assert c["text"] == by_id[c["hop_dong_tu"]]["text"] and c["pii_gia"]


def test_labels_only_cite_articles_verified_in_kho(cases):
    """Căn cứ trong nhãn chỉ gồm các điều đã đối chiếu kho Pháp Điển khi gán nhãn (xem README)."""
    for c in cases:
        for e in c["phat_hien_mong_doi"]:
            for d, so in M._can_cu_pairs(e.get("can_cu_mong_doi")):
                assert (so, M.dieu_so(d)) in M.CAN_CU_DA_XAC_MINH, (c["id"], e["id"], d, so)


def test_khac_cases_shape(cases):
    """Bước 1b: ≥ 4 loại ngoài 6 loại có bộ riêng, mỗi loại 1 bản cài điều khoản bất lợi + 1 bản sạch."""
    khac = [c for c in cases if c["loai_hop_dong"] == M.KHAC]
    by_ten = Counter(M.ten_loai_tu_khoa(c["ten_loai"]) for c in khac)
    assert len(by_ten) >= 4 and set(by_ten.values()) == {2}
    for ten in by_ten:
        grp = [c for c in khac if M.ten_loai_tu_khoa(c["ten_loai"]) == ten]
        assert sorted(bool(c.get("ban_sach")) for c in grp) == [False, True], ten
    for c in khac:
        assert c["muc_ho_tro_mong_doi"] == "chung" and not c.get("hop_dong_tu")
        # loại khác: chưa có điều luật riêng đã xác minh → không gán trai_luat; bẫy "áp rule của loại khác" nằm ở khong_duoc_bao
        assert all(e["tang"] != "luat" for e in c["phat_hien_mong_doi"]), c["id"]
        assert any("trai_luat" in k["danh_gia_cam"] for k in c.get("khong_duoc_bao") or []) or c["id"].startswith("khac_uy_quyen_02")


def test_khac_validation_and_default_selection(cases):
    base = {"id": "khac_x", "_dir": "khac_x", "loai_hop_dong": "khac", "ben_nguoi_dung": "ben_a", "ngay_ky": "2025-01-01",
            "nguon": "x", "nhan_trang_thai": "nhap", "nguoi_gan": "claude", "text": "HỢP ĐỒNG X\nĐiều 1. A",
            "phat_hien_mong_doi": [], "ban_sach": True, "pii_gia": ["A"]}
    errs = M.validate_case(base)
    assert any("ten_loai" in e for e in errs) and any("muc_ho_tro_mong_doi" in e for e in errs)
    assert M.validate_case({**base, "ten_loai": "Hợp đồng gia công", "muc_ho_tro_mong_doi": "chung"}) == []
    assert M.validate_case({**base, "loai_hop_dong": "gia_cong"}) == ["loai_hop_dong lạ: gia_cong"]

    # mặc định không chạy case khac: số mốc của 24 case gốc và bản ghi replay không đổi
    assert all(c["loai_hop_dong"] != M.KHAC for c in ER.select_cases(cases))
    assert len(ER.select_cases(cases)) == 24
    assert {c["loai_hop_dong"] for c in ER.select_cases(cases, only="khac")} == {"khac"}
    assert len(ER.select_cases(cases, khac=True)) == 32
    assert [c["id"] for c in ER.select_cases(cases, ids="khac_uy_quyen_01")] == ["khac_uy_quyen_01"]


def test_khac_scoring_type_name_and_cross_type_trap(cases):
    case = next(c for c in cases if c["id"] == "khac_gia_cong_01")
    phat_10 = {"dieu_khoan": "Điều 7", "trich_dan": "Bên nào vi phạm nghĩa vụ đã cam kết thì chịu phạt 10% tiền công gia công.",
               "danh_gia": "vi_pham", "muc_do": "cao", "van_de": "vượt 8%", "can_cu": []}
    row = M.score_case(case, {"loai_van_ban": "Hợp đồng gia công đồ gỗ", "canh_bao": [phat_10], "passages": []})
    assert row["phan_loai"] == "khac" and row["phan_loai_dung"] is True and row["ten_loai_khop"] is True
    assert row["bao_nham_trai_luat"] == 1            # áp trần 8% của Luật Thương mại cho hợp đồng dân sự
    # bị ép vào một trong 6 loại có bộ riêng → phân loại sai; tên loại chấm riêng (chấm mềm)
    row = M.score_case(case, {"loai_van_ban": "Hợp đồng dịch vụ", "canh_bao": [], "passages": []})
    assert row["phan_loai"] == "dich_vu" and row["phan_loai_dung"] is False and row["ten_loai_khop"] is False
    # "ủy"/"uỷ", "hóa"/"hoá" như nhau
    uq = next(c for c in cases if c["id"] == "khac_uy_quyen_01")
    assert M.score_case(uq, {"loai_van_ban": "Hợp đồng ủy quyền", "canh_bao": []})["ten_loai_khop"] is True
    agg = M.aggregate([row])
    assert agg["ten_loai_khop_rate"] == 0.0
    assert "ten_loai_khop_rate" not in M.aggregate([M.score_case(next(c for c in cases if c["id"] == "vay_04_sach"),
                                                                 {"loai_van_ban": "Hợp đồng vay", "canh_bao": []})])


def _case(**kw):
    base = {
        "id": "x", "_dir": "x", "loai_hop_dong": "vay", "ben_nguoi_dung": "ben_vay", "ngay_ky": "2025-01-01",
        "nguon": "test", "nhan_trang_thai": "nhap", "nguoi_gan": "claude", "_own_text": True,
        "text": "Điều 3. Lãi suất 3%/tháng.\nĐiều 5. Phí trả trước hạn 5%.\nBên A: Nguyễn Văn Test, 0912345678.",
        "pii_gia": ["Nguyễn Văn Test", "0912345678"],
        "phat_hien_mong_doi": [
            {"id": "e1", "tang": "luat", "danh_gia": "trai_luat", "muc_do": "cao", "dieu_khoan": "Điều 3",
             "trich_chua": "3%/tháng", "can_cu_mong_doi": ["Điều 468", "91/2015/QH13"], "bat_buoc": True, "ghi_chu": "x"},
            {"id": "e2", "tang": "bat_loi", "danh_gia": "bat_loi", "muc_do": "thap", "ben_bi_anh_huong": "ben_vay",
             "dieu_khoan": "Điều 5", "trich_chua": "Phí trả trước hạn 5%", "bat_buoc": True, "ghi_chu": "x"},
            {"id": "d1", "tang": "danh_muc", "danh_gia": "thieu", "checklist_item_id": "CL_TRANH_CHAP", "muc_do": "thap",
             "tu_khoa_any": ["tranh chấp"], "bat_buoc": False, "ghi_chu": "x"},
        ],
        "khong_duoc_bao": [{"trich_chua": "Phí trả trước hạn 5%", "danh_gia_cam": ["trai_luat"], "ly_do": "x"}],
    }
    base.update(kw)
    return base


# ── Danh mục và nhãn tầng danh mục (bước 6a) ─────────────────────────────────
CHECKLIST_SNAP = json.loads(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data",
                                              "phapdien_checklist_articles.json"), encoding="utf-8").read())


def test_danh_muc_valid_and_cites_only_articles_read_from_kho():
    items = M.load_danh_muc()
    assert M.validate_danh_muc(items) == []
    dieu = CHECKLIST_SNAP["dieu"]
    for it in items:
        for mapc in it["can_cu"]:
            assert mapc in dieu, (it["id"], mapc)
            # số điều trong nguon phải là điều đã đọc
            assert f"Điều {dieu[mapc]['dieu']}" in it["nguon"] or str(dieu[mapc]["dieu"]) in it["nguon"], (it["id"], mapc)
        assert "đã đối chiếu kho" in it["nguon"]
    # BLLĐ Điều 21 khoản 1 "phải có" các nội dung chủ yếu: đúng chữ trong kho
    bllđ21 = next(v for v in dieu.values() if v["so_hieu"] == "45/2019/QH14" and v["dieu"] == 21)
    assert "phải có những nội dung chủ yếu" in bllđ21["noidung"]
    # Điều 398 BLDS: phương thức giải quyết tranh chấp là nội dung CÓ THỂ có
    d398 = next(v for v in dieu.values() if v["dieu"] == 398)
    assert "Hợp đồng có thể có các nội dung sau đây" in d398["noidung"] and "giải quyết tranh chấp" in d398["noidung"]


def test_muc_yeu_to_by_role():
    it = M.danh_muc()["CL_TIEN_COC"]
    assert M.muc_yeu_to(it, "thời hạn trả lại cọc", "ben_thue") == "bat_buoc"
    assert M.muc_yeu_to(it, "thời hạn trả lại cọc", "ben_cho_thue") == "toi_thieu_nghia_vu"
    assert M.muc_yeu_to(it, "số tiền cọc", "ben_cho_thue") == "bat_buoc"          # không ghi vai trò → bắt buộc
    assert M.muc_yeu_to(it, "thời hạn trả lại cọc", "trung_lap") == "bat_buoc"   # chưa rõ vai trò → bắt buộc
    assert M.muc_yeu_to(it, "không có", "ben_thue") is None


def _dm_case(**kw):
    text = ("Điều 3. Tiền đặt cọc\nBên B đặt cọc 14.000.000 đồng. Khi hết hạn hợp đồng, Bên A hoàn trả tiền đặt cọc.\n"
            "Điều 4. Thời hạn thuê\n12 tháng.\nBên A: Nguyễn Văn Test.")
    base = _case(loai_hop_dong="thue_nha", ben_nguoi_dung="ben_thue", text=text, pii_gia=["Nguyễn Văn Test"], khong_duoc_bao=[],
                 phat_hien_mong_doi=[
                     {"id": "d1", "tang": "danh_muc", "danh_gia": "thieu", "checklist_item_id": "CL_TRANH_CHAP",
                      "muc_do": "thap", "tu_khoa_any": ["tranh chấp"], "bat_buoc": True, "ghi_chu": "x"},
                     {"id": "d2", "tang": "danh_muc", "danh_gia": "yeu", "checklist_item_id": "CL_TIEN_COC",
                      "muc_do": "trung_binh", "dieu_khoan": "Điều 3", "trich_chua": "Bên A hoàn trả tiền đặt cọc",
                      "yeu_to_thieu": ["thời hạn trả lại cọc"], "tu_khoa_all": ["cọc"], "tu_khoa_any": ["hoàn"],
                      "bat_buoc": True, "ghi_chu": "x"}])
    base.update(kw)
    return base


def test_dm_labels_validate_role_type_and_item():
    assert M.validate_case(_dm_case()) == []
    # cùng văn bản, người dùng là bên cho thuê: thời hạn trả cọc là nghĩa vụ của chính họ → không được gắn "yeu"
    errs = " | ".join(M.validate_case(_dm_case(ben_nguoi_dung="ben_cho_thue")))
    assert "toi_thieu_nghia_vu" in errs
    c = _dm_case()
    c["phat_hien_mong_doi"][0]["checklist_item_id"] = "CL_KHONG_CO"
    assert "không có trong danh_muc.yaml" in " | ".join(M.validate_case(c))
    c = _dm_case()
    c["phat_hien_mong_doi"][1].update(danh_gia="thieu", muc_do="thap")   # tiền cọc không báo "thiếu"
    assert "không báo thiếu" in " | ".join(M.validate_case(c))
    c = _dm_case()
    c["phat_hien_mong_doi"].append(dict(c["phat_hien_mong_doi"][0], id="d3"))
    assert "gắn nhãn hai lần" in " | ".join(M.validate_case(c))
    c = _dm_case(loai_hop_dong="lao_dong")                              # tiền cọc thuê nhà không áp cho lao động
    assert "không áp cho loại lao_dong" in " | ".join(M.validate_case(c))
    c = _dm_case()
    c["phat_hien_mong_doi"][0]["muc_do"] = "cao"
    assert "muc_do phải lấy theo danh mục" in " | ".join(M.validate_case(c))
    # bản sạch được có nhãn danh mục, không được có nhãn luật/bất lợi
    assert M.validate_case(_dm_case(ban_sach=True)) == []


def test_dm_scoring_soft_keywords_one_to_one():
    res = _v1(thieu=["Không có điều khoản giải quyết tranh chấp",
                     "Không quy định thời hạn hoàn trả tiền cọc",
                     "Không có điều khoản tranh chấp về bảo hiểm",        # khớp từ khoá nhưng nhãn d1 đã dùng
                     "Không có điều khoản bất khả kháng"])
    r = M.score_case(_dm_case(), res)
    by = {m["id"]: m for m in r["matches"]}
    assert by["d1"]["he_thong"] == "thieu" and by["d2"]["he_thong"] == "thieu"
    assert by["d2"]["danh_gia"] == "yeu" and by["d2"]["checklist_item_id"] == "CL_TIEN_COC"
    assert r["dm"] == {"he_thong": 4, "khop": 2}
    # "cọc" thiếu thì nhãn yeu không khớp (tu_khoa_all)
    r2 = M.score_case(_dm_case(), _v1(thieu=["Không quy định thời hạn hoàn trả"]))
    assert {m["id"]: m["he_thong"] for m in r2["matches"]}["d2"] is None
    agg = M.aggregate([r, dict(r2, ban_sach=True)])["danh_muc"]
    assert agg["expected"] == 4 and agg["recall"] == pytest.approx(2 / 4)
    assert agg["precision_tu_khoa"] == pytest.approx(2 / 5)
    assert agg["thieu"] == {"expected": 2, "recall": 0.5} and agg["yeu"] == {"expected": 2, "recall_tu_khoa": 0.5}
    assert agg["bao_nham_ban_sach"] == 1 and agg["theo_loai"]["thue_nha"]["expected"] == 4


def test_case_set_danh_muc_labels(cases):
    """Mọi case trong 6 loại được gắn nhãn theo toàn bộ danh mục; số nhãn khớp README."""
    dm = [(c["id"], e) for c in cases for e in c["phat_hien_mong_doi"] if e["tang"] == "danh_muc"]
    assert all(e.get("checklist_item_id") for _, e in dm)
    goc = [e for cid, e in dm if not next(c for c in cases if c["id"] == cid).get("hop_dong_tu")]
    assert Counter((e["danh_gia"], e["bat_buoc"]) for e in goc) == {("thieu", True): 15, ("yeu", True): 4, ("yeu", False): 2}
    # cặp thuê nhà: bên thuê có nhãn "yeu" tiền cọc, bên cho thuê thì không (mức yếu tố theo vai trò)
    by = {c["id"]: c for c in cases}
    items = lambda cid: {e["checklist_item_id"] for e in by[cid]["phat_hien_mong_doi"] if e["tang"] == "danh_muc"}  # noqa: E731
    assert "CL_TIEN_COC" in items("thue_nha_01_ben_thue") and "CL_TIEN_COC" not in items("thue_nha_05_doi_ben")


def test_validate_ok_and_catches_errors():
    assert M.validate_case(_case()) == []
    bad = _case(nhan_trang_thai="da_soat", ban_sach=True, pii_gia=["Không Có Tên"])
    bad["phat_hien_mong_doi"] = [
        {"id": "e1", "tang": "luat", "danh_gia": "bat_loi", "muc_do": "cao", "dieu_khoan": "Điều 3",
         "trich_chua": "Điều", "bat_buoc": True, "ghi_chu": "x"},
    ]
    errs = " | ".join(M.validate_case(bad))
    for needle in ("da_soat cần nguoi_soat", "ban_sach", "không đi với", "xuất hiện 2 lần",
                   "can_cu_mong_doi", "pii_gia 'Không Có Tên'"):
        assert needle in errs, needle


# ── Ghép vị trí ─────────────────────────────────────────────────────────────
def _f(dg="trai_luat", dieu="Điều 3", trich="lãi suất 3%/tháng", **kw):
    return {"nguon": "canh_bao", "danh_gia": dg, "dieu_khoan": dieu, "trich_dan": trich, "van_de": "",
            "can_cu_refs": [], **kw}


def test_loc_score_rules():
    assert M.loc_score("3%/tháng", "Điều 3", _f()) == 1.0
    assert M.loc_score("3%/tháng", "Điều 3", _f(dieu="Điều 4")) == 0.0           # khác số điều
    assert M.loc_score("3%/tháng", "Điều 3", _f(dieu="")) == 1.0                 # trống không chặn
    assert M.loc_score("3%/tháng", "Điều 3", _f(dieu="khoản 2 Điều 3.1")) == 1.0
    assert M.loc_score("phạt Bên B 50% giá trị hợp đồng", "Điều 6",
                       _f(dieu="Điều 6", trich="Bên B phải chịu phạt 50% giá trị của hợp đồng")) >= M.MIN_COVERAGE
    assert M.loc_score("phạt Bên B 50% giá trị hợp đồng", "Điều 6", _f(dieu="Điều 6", trich="Bên")) == 0.0
    assert M.loc_score("3%/tháng", "Điều 3", _f(trich="", van_de="lãi 3%/tháng vượt trần")) == 0.5


def test_assign_is_one_to_one():
    exp = [{"trich_chua": "bằng tốt nghiệp", "dieu_khoan": "Điều 5", "danh_gia": "trai_luat"},
           {"trich_chua": "tiền đặt cọc", "dieu_khoan": "Điều 5", "danh_gia": "trai_luat"}]
    one = [_f(dieu="Điều 5", trich="nộp bằng tốt nghiệp và tiền đặt cọc")]
    assert len(M._assign(exp, one)) == 1
    two = one + [_f(dieu="Điều 5", trich="tiền đặt cọc 10 triệu")]
    assert M._assign(exp, two) == {0: 0, 1: 1}


# ── Ánh xạ v1 + chấm một lượt ──────────────────────────────────────────────
P468 = {"vbqppl": "(Điều 468 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)",
        "ten": "Lãi suất", "source": "phapdien"}
P418 = {"vbqppl": "(Điều 418 Bộ luật số 91/2015/QH13)", "ten": "Thoả thuận phạt vi phạm", "source": "phapdien"}


def _v1(canh_bao=(), xem_lai=(), thieu=(), passages=(P468, P418)):
    return {"canh_bao": list(canh_bao), "can_xem_lai": list(xem_lai), "thieu_sot": list(thieu),
            "passages": list(passages)}


def test_score_case_v1_mapping():
    res = _v1(canh_bao=[
        {"danh_gia": "vi_pham", "muc_do": "cao", "dieu_khoan": "Điều 3", "trich_dan": "3%/tháng",
         "van_de": "vượt trần", "can_cu": [{"p": 0, "trich": "không được vượt quá 20%/năm"}]},
        {"danh_gia": "vi_pham", "muc_do": "cao", "dieu_khoan": "Điều 5", "trich_dan": "Phí trả trước hạn 5%",
         "van_de": "x", "can_cu": [{"p": 1, "trich": ""}]},
        {"danh_gia": "rui_ro", "muc_do": "thap", "dieu_khoan": "Điều 9", "trich_dan": "không có trong nhãn",
         "van_de": "x", "can_cu": [{"p": 1, "trich": ""}]},
    ], thieu=["Không có điều khoản giải quyết tranh chấp"])
    r = M.score_case(_case(), res)
    by = {m["id"]: m for m in r["matches"]}
    assert by["e1"]["he_thong"] == "trai_luat" and by["e1"]["can_cu_dung"] is True
    assert by["e2"]["he_thong"] == "trai_luat"                       # bắt đúng chỗ, sai tầng
    assert by["d1"]["he_thong"] == "thieu"
    assert r["bao_nham_trai_luat"] == 1                              # "trái luật" ở chỗ nhãn cấm
    assert r["fp"] == [{"danh_gia": "bat_loi", "dieu_khoan": "Điều 9"}]
    assert r["trai_luat_dung"] == ["e1"] and r["trich_kiem_chung"] == 1


def test_can_cu_wrong_article_and_xem_lai():
    res = _v1(canh_bao=[{"danh_gia": "vi_pham", "dieu_khoan": "Điều 3", "trich_dan": "3%/tháng",
                         "can_cu": [{"p": 1, "trich": ""}]}],
              xem_lai=[{"dieu_khoan": "Điều 5", "trich_dan": "Phí trả trước hạn 5%", "muc_do": "thap"}])
    r = M.score_case(_case(), res)
    by = {m["id"]: m for m in r["matches"]}
    assert by["e1"]["can_cu_dung"] is False                          # dẫn Điều 418 thay vì 468
    assert by["e2"]["he_thong"] == "xem_lai"
    s = M.aggregate([r])
    assert s["phat_hien"]["recall"] == 0.5 and s["phat_hien"]["recall_ke_ca_xem_lai"] == 1.0
    assert s["trai_luat"]["can_cu_dung"] == 0.0


def test_can_cu_dung_does_not_confuse_article_numbers():
    assert not M.can_cu_dung(["Điều 4680 Bộ luật số 91/2015/QH13"], ["Điều 468", "91/2015/QH13"])
    assert not M.can_cu_dung(["Điều 468 Luật số 99/2099/QH99"], ["Điều 468", "91/2015/QH13"])
    assert M.can_cu_dung(["x", "(Điều 357 Bộ luật số 91/2015/QH13)"],
                         [["Điều 357", "91/2015/QH13"], ["Điều 468", "91/2015/QH13"]])


def test_aggregate_metrics_and_stability():
    case = _case()
    full = _v1(canh_bao=[
        {"danh_gia": "vi_pham", "dieu_khoan": "Điều 3", "trich_dan": "3%/tháng", "can_cu": [{"p": 0, "trich": "x"}]},
        {"danh_gia": "rui_ro", "dieu_khoan": "Điều 5", "trich_dan": "Phí trả trước hạn 5%", "can_cu": [{"p": 1, "trich": ""}]},
    ])
    miss = _v1(canh_bao=[{"danh_gia": "rui_ro", "dieu_khoan": "Điều 3", "trich_dan": "3%/tháng", "can_cu": [{"p": 0}]}])
    rows = [M.score_case(case, full), M.score_case(case, miss)]
    s = M.aggregate(rows)
    assert s["trai_luat"]["recall"] == 0.5 and s["trai_luat"]["precision"] == 1.0
    assert s["bat_loi"]["recall"] == 0.5 and s["phat_hien"]["precision"] == 1.0
    assert s["sai_tang_rate"] == pytest.approx(1 / 3)
    assert s["on_dinh_vi_pham"] == 0.0 and s["bao_nham_trai_luat"]["total"] == 0
    s2 = M.aggregate([rows[0], M.score_case(case, full)])
    assert s2["on_dinh_vi_pham"] == 1.0


def test_phan_loai_maps_v1_names_and_v2_codes():
    assert M.phan_loai({"loai_van_ban": "Hợp đồng vay tài sản"}) == "vay"
    assert M.phan_loai({"loai_van_ban": "Hợp đồng đặt cọc thuê mặt bằng"}) == "dat_coc"     # cọc trước thuê
    assert M.phan_loai({"loai_van_ban": "Hợp đồng thuê căn hộ"}) == "thue_nha"
    assert M.phan_loai({"loai_van_ban": "Hợp đồng dịch vụ sửa chữa nhà"}) == "dich_vu"
    assert M.phan_loai({"loai_van_ban": "HỢP ĐỒNG LAO ĐỘNG"}) == "lao_dong"
    assert M.phan_loai({"loai_van_ban": "Biên bản bàn giao"}) == "khac"
    assert M.phan_loai({"loai_hop_dong": "mua_ban", "loai_van_ban": "Hợp đồng vay"}) == "mua_ban"  # mã v2 thắng
    rows = [M.score_case(_case(), {**_v1(), "loai_van_ban": "Hợp đồng vay tiền"}),
            M.score_case(_case(), {**_v1(), "loai_van_ban": "Hợp đồng mua bán"})]
    assert rows[0]["phan_loai_dung"] is True and rows[1]["phan_loai"] == "mua_ban"
    assert M.aggregate(rows)["phan_loai"] == {"dung_rate": 0.5, "sai": 1}


def test_trich_co_that_tolerates_format_not_rewording():
    text = "Điều 3. Bên A được đòi lại tiền vay trước hạn, chỉ cần báo trước 03 ngày; Bên B phải trả đủ."
    assert M.trich_co_that("Bên A được đòi lại tiền vay trước hạn, chỉ cần báo trước 03 ngày.", text)  # ; → .
    assert M.trich_co_that("“bên a được  đòi lại tiền vay”", text)                                    # hoa/ngoặc/khoảng
    assert not M.trich_co_that("Bên A được đòi lại … báo trước 03 ngày", text)                         # rút gọn: loại
    assert M.trich_rut_gon("Bên A được đòi lại … báo trước 03 ngày", text)
    assert not M.trich_co_that("Bên A được đòi lại tiền vay trước hạn...", text)                       # cắt đuôi: loại
    assert not M.trich_co_that("Bên A được đòi lại tiền vay bất cứ lúc nào", text)                      # viết lại
    assert not M.trich_co_that("", text)
    r = M.score_case(_case(), _v1(canh_bao=[
        {"danh_gia": "vi_pham", "dieu_khoan": "Điều 3", "trich_dan": "Lãi suất 3%/tháng.", "can_cu": []},
        {"danh_gia": "rui_ro", "dieu_khoan": "Điều 9", "trich_dan": "câu không có trong hợp đồng", "can_cu": []}]))
    assert (r["trich_co_that"], r["trich_tong"]) == (1, 2)
    assert M.aggregate([r])["cau_trich_co_that_rate"] == 0.5


def test_f1():
    assert M._f1(None, 0.5) is None and M._f1(0.0, 0.0) == 0.0
    assert M._f1(0.5, 1.0) == pytest.approx(2 / 3)


def test_chap_nhan_trai_luat_is_not_wrong_tier():
    case = _case()
    case["phat_hien_mong_doi"][1]["chap_nhan_trai_luat"] = True
    assert M.validate_case(case) == []
    res = _v1(canh_bao=[{"danh_gia": "vi_pham", "dieu_khoan": "Điều 5", "trich_dan": "Phí trả trước hạn 5%",
                         "can_cu": [{"p": 1}]}])
    case["khong_duoc_bao"] = []
    s = M.aggregate([M.score_case(case, res)])
    assert s["bat_loi"]["recall"] == 1.0 and s["sai_tang_rate"] == 0.0 and s["trai_luat"]["precision"] == 1.0
    bad = _case()
    bad["phat_hien_mong_doi"][0]["chap_nhan_trai_luat"] = True            # chỉ dùng cho tầng bat_loi
    assert any("chap_nhan_trai_luat" in e for e in M.validate_case(bad))


def test_clean_case_and_pairs_counted_separately():
    clean = _case(ban_sach=True, phat_hien_mong_doi=[], khong_duoc_bao=[])
    res = _v1(canh_bao=[{"danh_gia": "vi_pham", "dieu_khoan": "Điều 3", "trich_dan": "3%/tháng", "can_cu": [{"p": 0}]}])
    r = M.score_case(clean, res)
    assert r["vi_pham_ban_sach"] == 1 and r["fp_trai_luat"] == 1
    pair = _case(id="p", hop_dong_tu="x", phat_hien_mong_doi=[],
                 khong_duoc_bao=[{"trich_chua": "Phí trả trước hạn 5%", "danh_gia_cam": ["bat_loi"], "loai": "ben_kia", "ly_do": "x"}])
    rp = M.score_case(pair, _v1(canh_bao=[{"danh_gia": "rui_ro", "dieu_khoan": "Điều 5",
                                           "trich_dan": "Phí trả trước hạn 5%", "can_cu": [{"p": 1}]}]))
    assert rp["sai_ben"] == 1 and rp["bao_nham_trai_luat"] == 0
    s = M.aggregate([r, rp])
    assert s["ban_sach"]["vi_pham"] == 1 and s["bao_nham_trai_luat"]["total"] == 1
    assert s["cap"]["sai_ben"] == 1 and s["phat_hien"]["system"] == 1       # case cặp không vào P/R chính


def test_error_runs_count_but_score_nothing():
    s = M.aggregate([{"id": "x", "error": "boom", "cap": False}])
    assert s["runs"] == 1 and s["errors"] == 1 and s["trai_luat"]["recall"] is None


# ── PII ─────────────────────────────────────────────────────────────────────
def test_pii_spy_counts_only():
    spy = M.PiiSpy(["Nguyễn Văn Test", "0912345678", "số 7 ngách 12/5 đường Mẫu"])
    assert spy.check("llm", "Bên A: NGUYỄN VĂN TEST, đt 0912 345 678") == 2
    assert spy.check("search", "mức lãi suất tối đa") == 0
    assert spy.check("log", "Địa chỉ: số 7 ngách 12/5 đường Mẫu, Hà Nội") == 1
    assert spy.summary() == {"llm": 2, "log": 1}


# ── Chạy đầu-cuối với LLM kịch bản + tra cứu giả ─────────────────────────────
HIT_468 = {"mapc": "M468", "ten": "Điều 9.1.LQ.468. Lãi suất", "score": 0.9, "source": "phapdien",
           "vbqppl": "(Điều 468 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)",
           "noidung": "1. Lãi suất vay do các bên thoả thuận. Trường hợp các bên có thoả thuận về lãi suất thì "
                      "lãi suất theo thoả thuận không được vượt quá 20%/năm của khoản tiền vay"}


def _usage(i, o):
    return SimpleNamespace(prompt_tokens=i, completion_tokens=o)


def _scripted():
    analysis = json.dumps({
        "loai_van_ban": "Hợp đồng vay tiền", "tieu_de": "HĐ vay", "cac_ben": [], "tom_tat": "Vay tiền.",
        "y_chinh": [], "thieu_sot": [],
        "rui_ro": [{"dieu_khoan": "Điều 3", "trich_dan": "lãi suất 3%/tháng", "van_de": "Lãi vượt trần",
                    "muc_do": "cao", "truy_van": "lãi suất vay tối đa", "ten_dieu_luat": "Lãi suất"}],
    }, ensure_ascii=False)
    verify = json.dumps({"ket_luan": [{
        "id": 0, "danh_gia": "vi_pham", "muc_do": "cao",
        "can_cu": [{"ma": "N1", "trich": "lãi suất theo thoả thuận không được vượt quá 20%/năm của khoản tiền vay"}],
        "giai_thich": "36%/năm vượt 20%/năm [1].", "khuyen_nghi": "Giảm lãi [1]."}]}, ensure_ascii=False)
    a, v = assistant(analysis), assistant(verify)
    a.usage, v.usage = _usage(1000, 200), _usage(1500, 300)
    return ScriptedChatClient([a, v])


@pytest.fixture
def isolated_env(monkeypatch):
    from services import doc_review
    for k in ("USAGE_METER", "DOC_REVIEW_MODEL", "DOC_REVIEW_WEB"):
        monkeypatch.setenv(k, os.environ.get(k, ""))
    monkeypatch.setattr(doc_review, "WEB_MODE", doc_review.WEB_MODE)
    monkeypatch.setattr(doc_review, "REVIEW_MODEL", doc_review.REVIEW_MODEL)
    return doc_review


def test_end_to_end_offline(tmp_path, isolated_env):
    client = _scripted()
    queries = []

    def search(q):
        queries.append(q)
        return [HIT_468]

    out_path = tmp_path / "review_eval_test.json"
    out = ER.main(["--ids", "vay_01_lai_vuot_tran", "--web", "off", "--model", "gpt-4o-mini",
                   "--out", str(out_path)], services=(client, search, None))
    s = out["summary"]
    assert s["trai_luat"]["recall"] == 1.0 and s["trai_luat"]["can_cu_dung"] == 1.0
    assert s["bat_loi"]["recall"] == 0.0                                 # e2 không được nêu
    assert s["pii"]["llm"] > 0 and s["pii"]["search"] == 0 and s["pii"]["web"] == 0
    assert s["tavily_calls"] == 0 and s["search_calls"] == len(queries) == 2
    assert s["tokens_in"] == 2500 and s["tokens_out"] == 500
    assert s["cost_usd"] == pytest.approx((2500 * 0.15 + 500 * 0.60) / 1e6)
    assert all(r["model"] == "gpt-4o-mini" for r in client.requests)
    assert out["config"]["web"] == "off" and "commit" in out["config"]
    # File kết quả không chứa văn bản hợp đồng hay PII
    saved = out_path.read_text(encoding="utf-8")
    case = next(c for c in M.load_cases() if c["id"] == "vay_01_lai_vuot_tran")
    for p in case["pii_gia"]:
        assert p not in saved
    assert "200.000.000" not in saved and "lãi suất 3%/tháng" not in saved

    # Adapter evalhub đọc được file này
    n = norm_review(json.loads(saved))
    assert n["metrics"]["trai_luat.recall"] == 1.0 and n["metrics"]["pii.llm"] > 0
    assert n["cost"]["source"] == "tokens" and n["cost"]["items"][0]["role"] == "review"
    assert n["variant"] == "gpt-4o-mini"
    row = n["groups"][0]["rows"][0]
    assert row["pass"] is False and row["cells"]["trai_luat"] == "1/1"


def test_cache_dir_reuses_result(tmp_path, isolated_env):
    cache = tmp_path / "cache"
    args = ["--ids", "vay_01_lai_vuot_tran", "--web", "off", "--model", "gpt-4o-mini", "--cache-dir", str(cache)]
    ER.main(args + ["--out", str(tmp_path / "a.json")], services=(_scripted(), lambda q: [HIT_468], None))
    empty = ScriptedChatClient([])                                       # gọi LLM lần nữa sẽ AssertionError
    out = ER.main(args + ["--out", str(tmp_path / "b.json")], services=(empty, lambda q: [HIT_468], None))
    assert out["summary"]["trai_luat"]["recall"] == 1.0 and empty.requests == []


def test_rescore_cache_matches_live_run(tmp_path, isolated_env):
    cache = tmp_path / "cache"
    args = ["--ids", "vay_01_lai_vuot_tran", "--web", "off", "--model", "gpt-4o-mini"]
    live = ER.main(args + ["--cache-dir", str(cache), "--out", str(tmp_path / "live.json")],
                   services=(_scripted(), lambda q: [HIT_468], None))
    re_ = ER.main(args + ["--rescore-cache", str(cache), "--rescore-of", str(tmp_path / "live.json"),
                          "--out", str(tmp_path / "re.json")])         # services=None: chạy thật sẽ cần Milvus
    for k in ("trai_luat", "phat_hien", "phan_loai", "cau_trich_co_that_rate", "pii", "tokens_in"):
        assert re_["summary"][k] == live["summary"][k], k
    assert re_["config"]["rescored_from_cache"] is True and re_["model"] == "gpt-4o-mini"


def test_thresholds_file_points_to_baseline_metrics():
    import yaml
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, "evaluation", "review_thresholds.yaml"), encoding="utf-8") as fh:
        t = yaml.safe_load(fh)
    with open(os.path.join(root, t["moc"]["file"]), encoding="utf-8") as fh:
        moc = json.load(fh)["summary"]

    def get(key):
        d = moc
        for p in key.split("."):
            d = d[p]
        return d

    for key, val in t["moc"]["so_lieu"].items():
        assert get(key) == pytest.approx(val, abs=1e-3), key
    for mr in (t.get("moc_replay"), t.get("moc_replay_khac"), t.get("moc_danh_muc")):   # mốc cho PR chấm bằng replay (05-eval.md mục 5)
        if not mr:
            continue
        with open(os.path.join(root, mr["file"]), encoding="utf-8") as fh:
            cfg = json.load(fh)["config"]
        assert cfg["replay"]["mode"] == "record" and cfg["replay"]["dir"] == mr["thu_muc"]
        assert os.path.exists(os.path.join(root, mr["thu_muc"], "manifest.json"))
        with open(os.path.join(root, mr["file"]), encoding="utf-8") as fh:
            rs = json.load(fh)["summary"]
        for key, val in mr["so_lieu"].items():
            d = rs
            for p in key.split("."):
                d = d[p]
            assert d == pytest.approx(val, abs=1e-3), key
    for g in t["cong"]:
        assert g["kieu"] in ("toi_da", "toi_thieu", "giam_toi_da", "khong_tang")
        assert ("nguong" in g) == (g["kieu"] != "khong_tang"), g["id"]
        if not g.get("chua_do"):
            if g.get("so_voi"):                                   # cổng so với mốc riêng (vd. moc_danh_muc)
                with open(os.path.join(root, t[g["so_voi"]]["file"]), encoding="utf-8") as fh:
                    rs = json.load(fh)["summary"]
                d = rs
                for p in g["chi_so"].split("."):
                    d = d[p]
                continue
            get(g["chi_so"])
            for k in g.get("chi_so_kem") or []:
                get(k)


def test_dry_run_and_selection():
    assert ER.main(["--dry-run"]) == {"cases": 24}
    assert ER.main(["--dry-run", "--pairs"]) == {"cases": 30}
    assert ER.main(["--dry-run", "--only", "vay", "--pairs"]) == {"cases": 5}
    assert ER.main(["--dry-run", "--limit", "3"]) == {"cases": 3}


def test_flags_must_be_doc_review_vars():
    assert ER.parse_flags("DOC_REVIEW_X=1, DOC_REVIEW_Y=0") == {"DOC_REVIEW_X": "1", "DOC_REVIEW_Y": "0"}
    with pytest.raises(SystemExit):
        ER.parse_flags("OPENAI_API_KEY=x")


def test_suite_registered():
    s = SUITES_BY_ID["review"]
    assert s.file_prefix == "review_eval_" and s.model_params == {"model": "review"}
    argv = s.build_argv({"model": "gpt-4.1", "repeat": 2, "web": "off", "pairs": True}, "/tmp/o.json")
    assert argv[1:] == ["evaluation/eval_review.py", "--model", "gpt-4.1", "--repeat", "2", "--web", "off",
                        "--pairs", "--out", "/tmp/o.json"]


def test_flag_env_pins_every_review_flag():
    """Bước 12a: container có cờ bật sẵn; eval không chỉ định cờ thì vẫn tắt hết (khớp mốc replay cũ)."""
    from services.contract_review import flags as F
    flags, env = ER.flag_env(None)
    assert flags == {} and set(env) == set(F.MAC_DINH_PRODUCTION) and set(env.values()) == {"0"}
    flags, env = ER.flag_env("DOC_REVIEW_RULES=1")
    assert flags == {"DOC_REVIEW_RULES": "1"} and env["DOC_REVIEW_RULES"] == "1" and env["DOC_REVIEW_V2"] == "0"
    flags, env = ER.flag_env("DOC_REVIEW_REMEDIES=0", mac_dinh_production=True)
    assert env == flags and env["DOC_REVIEW_V2"] == "1" and env["DOC_REVIEW_REMEDIES"] == "0"
    assert env["DOC_REVIEW_RANDOM_TAG"] == "0" and env["DOC_REVIEW_IMAGES"] == "0"
