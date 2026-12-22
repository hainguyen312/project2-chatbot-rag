"""
Bước 9b: tool breach_guide (services/contract_review/breach.py, vi_pham/*.yaml), cờ DOC_REVIEW_BREACH_GUIDE.
Mọi phép tính ngày / tiền / lãi / trần phạt / thời hiệu có test ở đây, kể cả biên: trả một phần, hạn theo tháng (tháng
ngắn), năm nhuận. Căn cứ đối chiếu ảnh chụp kho Pháp Điển tests/data/phapdien_breach_articles.json.
"""
from __future__ import annotations

import json
import re
import shutil
from datetime import date
from pathlib import Path

import pytest
import yaml

from services.contract_review import breach as B
from services.contract_review import chat_tools as C
from services.contract_review import pii

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "evaluation" / "review_cases"
SNAP = json.loads((ROOT / "tests" / "data" / "phapdien_breach_articles.json").read_text(encoding="utf-8"))["dieu"]
DN = "doanh_nghiep"


@pytest.fixture(autouse=True)
def flags_on(monkeypatch):
    monkeypatch.setenv("DOC_REVIEW_CHAT_CONTEXT", "1")
    monkeypatch.setenv("DOC_REVIEW_BREACH_GUIDE", "1")


def ctx(text, loai, ben="", ngay_ky="", cac_ben=(), today=date(2026, 1, 12), mask=True):
    t = pii.mask(text).text if mask else text
    item = {"id": "a" * 32, "created_at": "2026-01-01", "title": "Hợp đồng", "loai_van_ban": loai, "text": t,
            "result": {"loai_hop_dong": {"ma": loai}, "ben_nguoi_dung": ben, "ngay_ky": ngay_ky,
                       "cac_ben_v2": [{"ma": m, "loai_chu_the": l} for m, l in cac_ben], "tieu_de": "Hợp đồng",
                       "canh_bao": [], "che_du_lieu": {"vi_tri_tren": "ban_da_che"}}}
    return C.ChatContract(get_review=lambda r: None, list_reviews=lambda: [], docs=[C.review_doc(item)],
                          log=lambda s: None, today=today)


def run(c, loai_vi_pham, **du_kien):
    return json.loads(c.execute("breach_guide", {"loai_vi_pham": loai_vi_pham, "du_kien": du_kien})[0])


def tt(out):
    return {t["id"]: t["gia_tri"] for t in out.get("tinh_toan", [])}


def hoi(out):
    return [h["id"] for h in out.get("can_hoi", [])]


def case(name):
    return (CASES / name / "hop_dong.txt").read_text(encoding="utf-8")


# ── ngày ──────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("s,want", [
    ("2025-12-15", date(2025, 12, 15)), ("15/12/2025", date(2025, 12, 15)), ("5-1-2026", date(2026, 1, 5)),
    ("ngày 3 tháng 10 năm 2025", date(2025, 10, 3)), ("29/02/2024", date(2024, 2, 29)),
    ("29/02/2025", None), ("", None), ("tháng sau", None), (None, None),
])
def test_doc_ngay(s, want):
    assert B.doc_ngay(s) == want


@pytest.mark.parametrize("d,n,want", [
    (date(2024, 1, 31), 1, date(2024, 2, 29)),       # năm nhuận
    (date(2025, 1, 31), 1, date(2025, 2, 28)),
    (date(2025, 8, 31), 6, date(2026, 2, 28)),
    (date(2025, 12, 15), 1, date(2026, 1, 15)),       # qua năm
    (date(2025, 3, 31), -1, date(2025, 2, 28)),
])
def test_cong_thang_ve_cuoi_thang(d, n, want):
    assert B.cong_thang(d, n) == want


def test_cong_nam_29_02():
    assert B.cong_nam(date(2024, 2, 29), 1) == date(2025, 2, 28)
    assert B.cong_nam(date(2024, 2, 29), 4) == date(2028, 2, 29)
    assert B.cong_nam(date(2025, 12, 20), 3) == date(2028, 12, 20)


@pytest.mark.parametrize("v,want", [
    (21000000, 21000000), ("21.000.000 đồng", 21000000), ("20 triệu", 20000000), ("1,5 tỷ", 1500000000),
    ("2,7 tỷ đồng", 2700000000), ("500 nghìn", 500000), (12.6, 13), (-5, None), (True, None), ("", None),
])
def test_doc_tien(v, want):
    assert B.doc_tien(v) == want


# ── hạn ───────────────────────────────────────────────────────────────────────
def test_han_ngay_dau_ky_tinh_ca_ngay_dau():
    h = B.han_tu_cau("thanh toán 03 tháng một lần, trong 05 ngày đầu của mỗi kỳ", {"ky_bat_dau": "2025-12-15"})
    assert h.ngay == date(2025, 12, 19)


def test_han_ke_tu_khong_tinh_ngay_dau():
    h = B.han_tu_cau("trong vòng 30 ngày kể từ ngày nhận đủ tiền thanh toán", {"ngay_moc": "2025-05-20"})
    assert h.ngay == date(2025, 6, 19)
    assert B.han_tu_cau("trong 90 ngày kể từ ngày nghiệm thu", {"ngay_moc": "2025-11-10"}).ngay == date(2026, 2, 8)


def test_han_ke_tu_qua_29_02():
    assert B.han_tu_cau("trong 30 ngày kể từ ngày giao", {"ngay_moc": "2024-02-10"}).ngay == date(2024, 3, 11)
    assert B.han_tu_cau("trong 30 ngày kể từ ngày giao", {"ngay_moc": "2023-02-10"}).ngay == date(2023, 3, 12)


def test_han_thieu_moc_thi_hoi():
    assert B.han_tu_cau("trong 05 ngày đầu của mỗi kỳ", {}).can == "ky_bat_dau"
    assert B.han_tu_cau("trong 30 ngày kể từ ngày nghiệm thu", {}).can == "ngay_moc"


def test_han_ngay_lam_viec_khong_tu_tinh():
    h = B.han_tu_cau("trong 10 ngày làm việc kể từ ngày nhận hoá đơn", {"ngay_moc": "2025-05-20"})
    assert h.ngay is None and h.can == "han"


@pytest.mark.parametrize("ky,want", [("2024-02-10", date(2024, 2, 29)), ("2025-02-01", date(2025, 2, 28)),
                                     ("2025-04-30", date(2025, 4, 30))])
def test_han_hang_thang_thang_ngan(ky, want):
    assert B.han_tu_cau("thanh toán vào ngày 31 hằng tháng", {"ky_bat_dau": ky}).ngay == want


def test_han_cham_nhat_va_nguoi_dung_ghi_de():
    assert B.han_tu_cau("thanh toán chậm nhất ngày 31/01/2024", {}).ngay == date(2024, 1, 31)
    d = [B.Doan("x", "Điều 2", 0, 10, "thanh toán chậm nhất ngày 31/01/2024")]
    h = B.tim_han(d, {"han": "2024-02-05"})
    assert h.ngay == date(2024, 2, 5) and h.nguon == "nguoi_dung"


# ── chậm thanh toán: hợp đồng mẫu (đáp án như evaluation/review_chat) ─────────
def test_thue_nha_cham_tien_thue_dap_an():
    c = ctx(case("thue_nha_01_ben_thue"), "thue_nha", "ben_cho_thue", "2025-09-15")
    out = run(c, "cham_thanh_toan", ky_bat_dau="2025-12-15")
    v = tt(out)
    assert out["che_do"] == "dan_su" and not out["can_hoi"]
    assert v["han"] == "2025-12-19" and v["so_tien"] == 21000000 and v["so_ngay_cham"] == 24
    assert v["lai_cham_tra"] == 138082                  # 21tr × 10% × 24/365, nửa lên
    assert "tien_phat" not in v and "phat_vi_pham" in out["khong_co"]
    assert any("không có điều khoản phạt" in x for x in out["luu_y"])
    assert any("ba kỳ liên tiếp" in x for x in out["luu_y"])      # BLDS 481 k2
    assert v["thoi_hieu"] == "2028-12-20"
    assert "138.082 đồng" in out["ban_nhap"] and "21.000.000 đồng" in out["ban_nhap"]


def test_thue_nha_thieu_ky_thi_hoi_lai_khong_tinh():
    c = ctx(case("thue_nha_01_ben_thue"), "thue_nha", "ben_cho_thue", "2025-09-15")
    out = run(c, "cham_thanh_toan")
    assert hoi(out) == ["ky_bat_dau"]
    assert {"so_ngay_cham", "lai_cham_tra"}.isdisjoint(tt(out)) and "ban_nhap" not in out


def test_dich_vu_tra_mot_phan():
    c = ctx(case("dich_vu_03_ben_cung_ung"), "dich_vu", "ben_cung_ung_dich_vu", "2025-10-03",
            [("ben_cung_ung_dich_vu", "ca_nhan"), ("ben_su_dung_dich_vu", DN)], today=date(2026, 3, 1))
    out = run(c, "cham_thanh_toan", ngay_moc="2025-11-10", da_tra=20000000)
    v = tt(out)
    assert out["che_do"] == "dan_su"
    assert v["han"] == "2026-02-08" and v["so_tien"] == 60000000 and v["so_tien_con"] == 40000000
    assert v["so_ngay_cham"] == 21 and v["lai_cham_tra"] == 230137       # lãi hợp đồng 10%/năm (Điều 6)
    assert v["tong_yeu_cau"] == 40230137                                 # tổng do code cộng, agent không tự cộng
    assert "40.000.000 đồng" in out["ban_nhap"] and "20.000.000 đồng" in out["ban_nhap"]


def test_da_tra_du_thi_khong_tinh_lai():
    c = ctx(case("dich_vu_03_ben_cung_ung"), "dich_vu", "ben_cung_ung_dich_vu", "2025-10-03",
            [("ben_cung_ung_dich_vu", "ca_nhan"), ("ben_su_dung_dich_vu", DN)], today=date(2026, 3, 1))
    out = run(c, "cham_thanh_toan", ngay_moc="2025-11-10", da_tra=60000000)
    assert "lai_cham_tra" not in tt(out) and any("không còn khoản chậm trả" in x for x in out["luu_y"])


HD_DS = ("HỢP ĐỒNG DỊCH VỤ\nĐiều 1. Giá trị\nPhí dịch vụ: 36.500.000 đồng.\nĐiều 2. Thanh toán\n"
         "Bên B thanh toán chậm nhất ngày 31/01/{y}.\n{lai}Điều 9. Tranh chấp\nGiải quyết tại Toà án.\n")
CA_NHAN = [("ben_cung_ung_dich_vu", "ca_nhan"), ("ben_su_dung_dich_vu", "ca_nhan")]


@pytest.mark.parametrize("y,days,lai", [(2024, 30, 300000), (2023, 29, 290000)])
def test_lai_qua_thang_2_nam_nhuan(y, days, lai):
    c = ctx(HD_DS.format(y=y, lai=""), "dich_vu", "ben_cung_ung_dich_vu", f"{y - 1}-12-01", CA_NHAN,
            today=date(y, 3, 1), mask=False)
    v = tt(run(c, "cham_thanh_toan"))
    assert v["so_ngay_cham"] == days and v["lai_cham_tra"] == lai        # mặc định 10%/năm


@pytest.mark.parametrize("cau,ls", [("lãi chậm trả 30%/năm", 20), ("lãi chậm trả 1%/tháng", 12),
                                    ("lãi chậm trả 15%/năm", 15)])
def test_lai_dan_su_theo_hop_dong_tran_20(cau, ls):
    hd = HD_DS.format(y=2025, lai=f"Điều 3. Chậm thanh toán\nBên chậm thanh toán chịu {cau}.\n")
    c = ctx(hd, "dich_vu", "ben_cung_ung_dich_vu", "2024-12-01", CA_NHAN, today=date(2025, 3, 2), mask=False)
    out = run(c, "cham_thanh_toan")
    t = next(x for x in out["tinh_toan"] if x["id"] == "lai_cham_tra")
    assert t["lai_suat_nam"] == ls
    assert t["gia_tri"] == B.dong(B.Decimal(36500000) * ls / 100 * 30 / 365)


def test_chua_qua_han_khong_tinh_lai_phat():
    c = ctx(HD_DS.format(y=2025, lai=""), "dich_vu", "ben_cung_ung_dich_vu", "2024-12-01", CA_NHAN,
            today=date(2025, 1, 31), mask=False)
    out = run(c, "cham_thanh_toan")
    assert {"so_ngay_cham", "lai_cham_tra", "tien_phat"}.isdisjoint(tt(out))
    assert any("chưa quá hạn" in x for x in out["luu_y"])


# ── thương mại: trần phạt 8%, lãi theo Điều 306 ──────────────────────────────
HD_TM = ("HỢP ĐỒNG MUA BÁN HÀNG HOÁ\nĐiều 1. Giá trị\nTổng giá trị hợp đồng: 1.000.000.000 đồng.\n"
         "Điều 2. Giao hàng\nBên A giao hàng chậm nhất ngày 10/03/2025.\nĐiều 3. Phạt vi phạm\n{phat}\n")
HAI_DN = [("ben_ban", DN), ("ben_mua", DN)]


def test_mua_ban_mau_cham_giao_dap_an():
    c = ctx(case("mua_ban_01_phat_thuong_mai"), "mua_ban", "ben_mua", "2025-05-12", HAI_DN, today=date(2025, 7, 15))
    out = run(c, "cham_giao_ban_giao", ngay_moc="2025-05-20")
    v = tt(out)
    assert out["che_do"] == "thuong_mai"
    assert v["han"] == "2025-06-19" and v["so_ngay_cham"] == 26 and v["tien_phat"] == 216000000
    t = next(x for x in out["tinh_toan"] if x["id"] == "tien_phat")
    assert "15%" in t["cach_tinh"] and "8%" in t["cach_tinh"] and t["muc"] == "Điều 5"


@pytest.mark.parametrize("phat,vp,want", [
    ("Bên vi phạm chịu phạt 15% giá trị hợp đồng.", 675000000, 54000000),          # trần 8% phần vi phạm
    ("Bên vi phạm chịu phạt 5% giá trị phần nghĩa vụ bị vi phạm.", 200000000, 10000000),
    ("Bên vi phạm chịu phạt 100.000.000 đồng.", 500000000, 40000000),             # số cố định, trần 8%
    ("Bên vi phạm chịu phạt 10.000.000 đồng.", 500000000, 10000000),
])
def test_tran_phat_thuong_mai(phat, vp, want):
    c = ctx(HD_TM.format(phat=phat), "mua_ban", "ben_mua", "2025-01-05", HAI_DN, today=date(2025, 4, 1), mask=False)
    assert tt(run(c, "khong_thuc_hien", gia_tri_vi_pham=vp))["tien_phat"] == want


def test_phat_dan_su_theo_hop_dong_khong_tran():
    cn = [("ben_ban", "ca_nhan"), ("ben_mua", "ca_nhan")]
    c = ctx(HD_TM.format(phat="Bên vi phạm chịu phạt 15% giá trị hợp đồng."), "mua_ban", "ben_mua", "2025-01-05",
            cn, today=date(2025, 4, 1), mask=False)
    out = run(c, "cham_giao_ban_giao")
    assert out["che_do"] == "dan_su" and tt(out)["tien_phat"] == 150000000


def test_lai_thuong_mai_khong_thoa_thuan_khong_tu_tinh():
    hd = HD_TM.format(phat="Không áp dụng.").replace("Bên A giao hàng", "Bên B thanh toán")
    c = ctx(hd, "mua_ban", "ben_ban", "2025-01-05", HAI_DN, today=date(2025, 4, 1), mask=False)
    out = run(c, "cham_thanh_toan")
    assert tt(out)["so_ngay_cham"] == 22 and "lai_cham_tra" not in tt(out)
    assert any("trung bình trên thị trường" in x for x in out["luu_y"])
    assert any(k["ma"] == "tm_306" for k in out["can_cu"])


def test_che_do_khong_ro_thi_hoi():
    c = ctx(HD_TM.format(phat="Bên vi phạm chịu phạt 15% giá trị hợp đồng."), "mua_ban", "ben_mua", "2025-01-05",
            today=date(2025, 4, 1), mask=False)
    out = run(c, "cham_giao_ban_giao")
    assert out["che_do"] == "chua_ro" and "hai_ben_thuong_nhan" in hoi(out) and "tien_phat" not in tt(out)
    out = run(c, "cham_giao_ban_giao", hai_ben_thuong_nhan=True)
    assert out["che_do"] == "thuong_mai" and tt(out)["tien_phat"] == 80000000


def test_ky_sau_hieu_luc_den_cua_tm_thi_dan_su():
    c = ctx(HD_TM.format(phat="Bên vi phạm chịu phạt 15% giá trị hợp đồng."), "mua_ban", "ben_mua", "2028-03-01",
            HAI_DN, today=date(2028, 6, 1), mask=False)
    assert run(c, "cham_giao_ban_giao")["che_do"] == "dan_su"


def test_thue_nha_luon_dan_su():
    assert B.che_do("thue_nha", {"cac_ben_v2": [{"loai_chu_the": DN}] * 2}, {})[0] == "dan_su"
    assert B.che_do("lao_dong", {}, {})[0] == "lao_dong"


# ── lao động ──────────────────────────────────────────────────────────────────
def test_lao_dong_mau():
    c = ctx(case("lao_dong_01_thu_viec"), "lao_dong", "nguoi_lao_dong", "2025-01-02")
    out = run(c, "don_phuong_cham_dut", ngay_cham_dut="2025-12-01")
    v = tt(out)
    assert out["che_do"] == "lao_dong"
    assert v["hai_thang_luong"] == 50000000 and v["so_ngay_bao_truoc_toi_thieu"] == 30
    assert v["han_hoa_giai"] == "2026-06-01" and v["han_toa_an"] == "2026-12-01"
    assert {k["ma"] for k in out["can_cu"]} == {"blld_39", "blld_36_k2", "blld_41_k1", "blld_190"}


@pytest.mark.parametrize("thoi_han,bt", [("Loại hợp đồng: không xác định thời hạn.", 45),
                                         ("Loại hợp đồng: xác định thời hạn 06 tháng.", 3),
                                         ("Loại hợp đồng: xác định thời hạn 36 tháng.", 30)])
def test_lao_dong_bao_truoc_toi_thieu(thoi_han, bt):
    hd = f"HỢP ĐỒNG LAO ĐỘNG\nĐiều 1. Thời hạn hợp đồng\n{thoi_han}\nĐiều 2. Chấm dứt\nTheo Bộ luật Lao động.\n"
    c = ctx(hd, "lao_dong", "nguoi_lao_dong", "2025-01-02", mask=False)
    out = run(c, "don_phuong_cham_dut", ngay_cham_dut="2025-08-31", luong_thang="10 triệu")
    v = tt(out)
    assert v["so_ngay_bao_truoc_toi_thieu"] == bt and v["hai_thang_luong"] == 20000000
    assert v["han_hoa_giai"] == "2026-02-28" and v["han_toa_an"] == "2026-08-31"


def test_lao_dong_thieu_luong_va_ngay_thi_hoi():
    hd = "HỢP ĐỒNG LAO ĐỘNG\nĐiều 1. Thời hạn hợp đồng\nKhông xác định thời hạn.\n"
    out = run(ctx(hd, "lao_dong", "nguoi_lao_dong", mask=False), "don_phuong_cham_dut")
    assert set(hoi(out)) == {"luong_thang", "ngay_cham_dut"} and "ban_nhap" not in out


# ── căn cứ ────────────────────────────────────────────────────────────────────
def _ws(s):
    return re.sub(r"\s+", " ", s).strip()


def test_can_cu_nguyen_van_theo_kho():
    for k, c in B.can_cu_all().items():
        a = SNAP[c["mapc"]]
        assert a["ten"] == c["ten"], k
        assert c["so_hieu"] in a["vbqppl"], k
        for doan in c["trich"].split(" … "):
            assert _ws(doan) in _ws(a["noidung"]), (k, doan[:60])
        assert re.search(rf"\.{c['dieu']}\. ", c["ten"]), k


SO_HIEU = {"dan_su": {"91/2015/QH13"}, "thuong_mai": {"91/2015/QH13", "36/2005/QH11"}, "lao_dong": {"45/2019/QH14"}}


def test_khong_co_can_cu_cua_che_do_khac():
    cc = B.can_cu_all()
    for lvp in B.load().values():
        for cd in lvp.can_cu:
            for loai in lvp.ap_cho:
                ks = B.can_cu_cua(lvp, cd, loai)
                assert {cc[k]["so_hieu"] for k in ks} <= SO_HIEU[cd], (lvp.id, cd, loai)
            for b in lvp.buoc:
                assert set((b.get("can_cu") or {}).get(cd, ())) <= set(lvp.can_cu[cd]) | {
                    k for v in lvp.can_cu_theo_loai.values() for k in v}, (lvp.id, b["id"])


def test_can_cu_theo_loai_chi_cho_loai_do():
    lvp = B.load()["cham_thanh_toan"]
    assert "blds_481_k2" in B.can_cu_cua(lvp, "dan_su", "thue_nha")
    assert "blds_481_k2" not in B.can_cu_cua(lvp, "dan_su", "dich_vu")
    lvp = B.load()["cham_giao_ban_giao"]
    assert "tm_37_k1" in B.can_cu_cua(lvp, "thuong_mai", "mua_ban")
    assert "tm_37_k1" not in B.can_cu_cua(lvp, "thuong_mai", "dich_vu")


def test_ket_qua_dan_su_khong_co_luat_thuong_mai():
    c = ctx(case("thue_nha_01_ben_thue"), "thue_nha", "ben_cho_thue", "2025-09-15")
    out = run(c, "cham_thanh_toan", ky_bat_dau="2025-12-15")
    s = json.dumps(out, ensure_ascii=False)
    assert "36/2005" not in s and "45/2019" not in s
    assert all(cc.startswith("Điều ") and "Bộ luật Dân sự" in cc for b in out["buoc"] for cc in b["can_cu"])


def test_buoc_du_va_dung_thu_tu():
    for lvp in B.load().values():
        assert [b["id"] for b in lvp.buoc] == list(B.BUOC_IDS)


def test_loader_tu_choi_can_cu_la_va_sai_thu_tu(tmp_path, monkeypatch):
    for p in B.DIR.glob("*.yaml"):
        shutil.copy(p, tmp_path / p.name)
    d = yaml.safe_load((tmp_path / "khong_thuc_hien.yaml").read_text(encoding="utf-8"))
    d["can_cu"]["dan_su"].append("blds_9999")
    (tmp_path / "khong_thuc_hien.yaml").write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
    monkeypatch.setattr(B, "DIR", tmp_path)
    B.load.cache_clear(), B.can_cu_all.cache_clear()
    try:
        with pytest.raises(ValueError, match="blds_9999"):
            B.load()
        d["can_cu"]["dan_su"].pop()
        d["buoc"] = list(reversed(d["buoc"]))
        (tmp_path / "khong_thuc_hien.yaml").write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
        B.load.cache_clear()
        with pytest.raises(ValueError, match="thứ tự"):
            B.load()
    finally:
        monkeypatch.undo()
        B.load.cache_clear(), B.can_cu_all.cache_clear()


# ── bản nháp, ngữ cảnh, cờ ────────────────────────────────────────────────────
def _so(s):
    return set(re.findall(r"\d[\d.]*\d|\d", s))


def test_ban_nhap_chi_dung_so_cua_code():
    for c, lvp, dk in [
        (ctx(case("thue_nha_01_ben_thue"), "thue_nha", "ben_cho_thue", "2025-09-15"), "cham_thanh_toan",
         {"ky_bat_dau": "2025-12-15"}),
        (ctx(case("mua_ban_01_phat_thuong_mai"), "mua_ban", "ben_mua", "2025-05-12", HAI_DN, today=date(2025, 7, 15)),
         "cham_giao_ban_giao", {"ngay_moc": "2025-05-20"}),
        (ctx(case("lao_dong_01_thu_viec"), "lao_dong", "nguoi_lao_dong", "2025-01-02"), "don_phuong_cham_dut",
         {"ngay_cham_dut": "2025-12-01"}),
    ]:
        out = run(c, lvp, **dk)
        nguon = " ".join(t["hien_thi"] for t in out["tinh_toan"]) + " " + out["hom_nay"]
        nguon += " " + " ".join(B.fmt_ngay(B.doc_ngay(x)) for x in ("2025-09-15", "2025-05-12", "2025-01-02", "2025-12-01"))
        assert out["ban_nhap"] and _so(out["ban_nhap"]) <= _so(nguon) | {"0", "2"}, lvp   # "02 tháng" trong câu chữ
        assert "…" in out["ban_nhap"]


def test_ban_nhap_dung_nhan_ben_va_hop_dong_da_che():
    c = ctx(case("thue_nha_01_ben_thue"), "thue_nha", "ben_cho_thue", "2025-09-15")
    out = run(c, "cham_thanh_toan", ky_bat_dau="2025-12-15")
    assert "Kính gửi: Bên thuê" in out["ban_nhap"] and out["ban_nhap"].rstrip().endswith("(ký, ghi rõ họ tên)")
    raw = case("thue_nha_01_ben_thue")
    for ten in re.findall(r"(?:Đỗ Văn Khoa|Vũ Thị Lan|0041000777888)", raw):
        assert ten not in json.dumps(out, ensure_ascii=False)
    assert all(d["noi_dung"].startswith(f"<{c.tag}>") for d in out["dieu_khoan"])


def test_sai_ben_thi_nhac_hoi_lai():
    c = ctx(case("thue_nha_01_ben_thue"), "thue_nha", "ben_thue", "2025-09-15")
    assert "luu_y_ben" in run(c, "cham_thanh_toan", ky_bat_dau="2025-12-15")


def test_loai_khong_hop_le_va_chua_ho_tro():
    c = ctx(case("thue_nha_01_ben_thue"), "thue_nha", "ben_cho_thue")
    out = run(c, "lua_dao")
    assert out["loi"] and {x["ma"] for x in out["cac_loai"]} == set(B.ma())
    vay = ctx("HỢP ĐỒNG VAY TIỀN\nĐiều 1. Số tiền vay\n50.000.000 đồng.\n", "vay", "ben_cho_vay", mask=False)
    out = run(vay, "cham_thanh_toan")
    assert "chua_ho_tro" in out and "tinh_toan" not in out


def test_co_tat_thi_khong_co_tool(monkeypatch):
    c = ctx(case("thue_nha_01_ben_thue"), "thue_nha", "ben_cho_thue")
    assert "breach_guide" in [t["function"]["name"] for t in c.tools()] and "breach_guide" in c.context()
    monkeypatch.delenv("DOC_REVIEW_BREACH_GUIDE")
    assert [t["function"]["name"] for t in c.tools()] == [t["function"]["name"] for t in C.TOOLS]
    assert "breach_guide" not in c.context()
    assert "Không có tool" in json.loads(c.execute("breach_guide", {"loai_vi_pham": "cham_thanh_toan"})[0])["loi"]


def test_khong_gan_hop_dong_thi_khong_co_tool():
    c = C.ChatContract(get_review=lambda r: None, list_reviews=lambda: [], docs=[], log=lambda s: None)
    assert "breach_guide" not in [t["function"]["name"] for t in c.tools()]


def test_schema_enum_theo_danh_muc():
    s = B.tool_schema()["function"]["parameters"]["properties"]["loai_vi_pham"]
    assert s["enum"] == B.ma() and B.TOOL["function"]["parameters"]["properties"]["loai_vi_pham"]["enum"] == []


def test_breach_guide_chan_ghi_bo_nho_dai_han():
    assert C.dung_hop_dong("bên thuê chậm trả", "Bạn nên gửi văn bản", ["breach_guide"], [])
    assert not C.dung_hop_dong("bên thuê chậm trả", "Bạn nên gửi văn bản", ["search_law"], [])


# ── kiểm chéo dữ kiện agent truyền (eval bước 9b: agent lấy ngày nghiệm thu làm hạn, số đã trả làm số đến hạn) ──
def _dv():
    return ctx(case("dich_vu_03_ben_cung_ung"), "dich_vu", "ben_cung_ung_dich_vu", "2025-10-03",
               [("ben_cung_ung_dich_vu", "ca_nhan"), ("ben_su_dung_dich_vu", DN)], today=date(2026, 3, 1))


def test_han_nguoi_dung_ma_hop_dong_tinh_tu_moc_thi_hoi_xac_nhan():
    out = run(_dv(), "cham_thanh_toan", han="2025-11-10", so_tien_cham=20000000)
    assert hoi(out) == ["xac_nhan_han"] and "08/02/2026" in out["can_hoi"][0]["cau_hoi"]
    assert {"han", "so_ngay_cham", "lai_cham_tra"}.isdisjoint(tt(out)) and "ban_nhap" not in out
    assert any("40.000.000 đồng" in x for x in out["luu_y"])        # 60tr − 20tr nếu 20tr là số đã trả


def test_han_da_xac_nhan_thi_tinh():
    v = tt(run(_dv(), "cham_thanh_toan", han="2026-02-08", han_da_xac_nhan=True, da_tra=20000000))
    assert v["so_ngay_cham"] == 21 and v["lai_cham_tra"] == 230137
