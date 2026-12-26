"""Câu lãi chậm trả chỉ dẫn khoản 2 Điều 468 Bộ luật Dân sự: không báo "cần xem lại". Câu có mức khác: vẫn báo."""
import sys
from pathlib import Path

import pytest

from services.contract_review.rules import apply as A
from services.contract_review.rules import engine as E

RULE = "LAI_CHAM_TRA_TRAN"
CN = [{"ma": "ben_mua", "loai_chu_the": "ca_nhan"}, {"ma": "ben_ban", "loai_chu_the": "ca_nhan"}]
MUC = "theo mức lãi suất quy định tại khoản 2 Điều 468 Bộ luật Dân sự năm 2015"
CAU = f"Bên mua trả chậm thì phải trả thêm lãi trên số tiền chậm trả, tương ứng với thời gian chậm trả, {MUC}."


def _ra(cau=CAU, sau="", dieu_khac="", trich=None):
    """Kết quả gộp khi mô hình trích đúng câu này. → danh sách mã rule ở (trái luật, cần xem lại)"""
    text = f"HỢP ĐỒNG MUA BÁN\nĐiều 2. Thanh toán\n2.1. Giá bán là 5.000.000 đồng.\n2.2. {cau}{sau}\nĐiều 3. Khác\n3.1. {dieu_khac or 'Hai bên giữ hợp đồng này.'}\n"
    q = trich or cau
    i = text.index(q)
    kq = E.run(loai="mua_ban", cac_ben=CN, ngay_ky="2027-01-02", fields={"lai_cham_tra": {"trich_dan": q, "start": i, "end": i + len(q), "dieu_khoan": "Điều 2"}})
    tl = {"phat_hien": kq.phat_hien, "can_xem_lai": kq.can_xem_lai, "da_kiem_tra": kq.da_kiem_tra, "warnings": [], "bat_loi": [], "cho_phep": [], "stats": {}}
    out = A.merge({"canh_bao": [], "can_xem_lai": [], "passages": []}, tl, text)
    return [f["rule_id"] for f in out["canh_bao"]], [f["rule_id"] for f in out["can_xem_lai"]]


@pytest.mark.parametrize("kw", [
    {},
    {"trich": "phải trả thêm lãi trên số tiền chậm trả"},
    {"cau": "Bên mua chậm trả quá 05 (năm) ngày thì trả lãi theo khoản 2 Điều 468 của Bộ luật Dân sự 2015."},
    {"cau": "Tiền lãi chậm trả tính theo khoản 2, Điều 468 Bộ luật Dân sự số 91/2015/QH13."},
    {"cau": "Bên mua chậm trả một phần hoặc toàn bộ tiền thì chịu lãi theo khoản 2 Điều 357 và khoản 2 Điều 468 Bộ luật Dân sự 2015."},
    {"sau": " Ngoài ra Bên mua không phải chịu phạt hay phí nào khác."},
    {"dieu_khac": "Bên mua đặt trước 30% giá bán khi ký."},
    {"dieu_khac": "Bên bán giao hàng chậm quá 10 ngày thì Bên mua được huỷ hợp đồng."},
], ids=["mau", "trich_mot_ve", "qua_5_ngay", "so_hieu", "ca_357", "khong_phat", "phan_tram_khac_viec", "giao_cham"])
def test_statutory_rate_only_is_not_flagged(kw):
    assert _ra(**kw) == ([], [])


@pytest.mark.parametrize("kw", [
    {"cau": CAU[:-1] + " cộng 5% số tiền chậm trả."},
    {"cau": CAU.replace("theo mức", "bằng 150% mức")},
    {"cau": CAU.replace("theo mức", "gấp đôi mức")},
    {"cau": CAU.replace("theo mức", "bằng ba lần mức")},
    {"cau": CAU.replace("theo mức", "cao hơn mức")},
    {"cau": CAU.replace("theo mức", "không áp dụng mức")},
    {"cau": CAU[:-1] + " và hai phần trăm mỗi tháng."},
    {"cau": CAU[:-1] + " và 5.000 đồng mỗi ngày."},
    {"cau": CAU[:-1] + " và tiền phạt do Bên bán quyết định."},
    {"cau": CAU[:-1] + ", trừ khi hai bên có thoả thuận khác."},
    {"cau": CAU[:-1] + " hoặc lãi suất của ngân hàng."},
    {"cau": CAU[:-1] + ", tiền lãi được nhập vào nợ gốc."},
    {"sau": " Ngoài ra Bên mua chịu phạt chậm trả."},
    {"sau": " Bên mua trả thêm 0,2% mỗi ngày."},
    {"dieu_khac": "Bên mua trả chậm thì chịu lãi 3%/tháng."},
    {"dieu_khac": "Quá hạn thanh toán thì Bên mua trả thêm 200.000 đồng mỗi ngày."},
    {"cau": CAU.replace("khoản 2", "khoản 1")},
    {"cau": CAU.replace("Điều 468", "Điều 466")},
    {"cau": CAU.replace("Bộ luật Dân sự năm 2015", "Bộ luật Dân sự năm 2005")},
    {"cau": CAU.replace("Bộ luật Dân sự năm 2015", "Bộ luật Hình sự")},
    {"cau": "Bên mua trả chậm thì phải trả lãi theo thoả thuận của hai bên."},
], ids=["cong_5", "150", "gap_doi", "ba_lan", "cao_hon", "khong_ap_dung", "muc_bang_chu", "tien_moi_ngay", "tien_phat", "thoa_thuan_khac", "ngan_hang", "nhap_goc", "phat_cung_khoan",
        "phan_tram_cung_khoan", "dieu_khac_3", "dieu_khac_tien", "khoan_1", "dieu_466", "luat_2005", "luat_khac", "khong_dan_luat"])
def test_any_other_rate_is_still_flagged(kw):
    trai, xem = _ra(**kw)
    assert trai + xem == [RULE]


def test_rate_over_the_cap_is_still_a_violation():
    assert _ra("Bên mua trả chậm thì phải trả lãi 30%/năm.") == ([RULE], [])
    assert _ra(CAU[:-1] + ", và lãi 30%/năm.") == ([RULE], [])


def test_replay_of_saved_runs_keeps_every_wrong_draft():
    """Chạy lại trên kết quả gpt-4.1 đã lưu ngày 26/12/2026, không gọi mô hình."""
    import json

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evaluation"))
    import chay_lai_lai_cham_tra as C

    ra = [(x, C.chay_lai(x)) for x in json.loads(C.LUU.read_text(encoding="utf-8"))["luot"]]
    dau = [(x, r) for x, r in ra if x["lan"] == "lan_1"]
    assert len(ra) == 31 and len(dau) == 25 and all(r["khac_giu_nguyen"] for _, r in ra)
    assert sum(r["bat"] is not None for _, r in dau) == 8 and all(r["bat"] for _, r in ra if r["bat"] is not None)
    assert sum(r["truoc"] for x, r in dau if not x["cau_sai"]) == 15 and sum(r["sau"] for _, r in ra) == 0
