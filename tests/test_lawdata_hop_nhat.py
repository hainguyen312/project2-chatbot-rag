"""Công cụ nạp luật: văn bản nhiều tệp PDF và văn bản hợp nhất của Văn phòng Quốc hội.

Mẫu chữ rút gọn theo cách trình bày thật trên Công báo (Luật 36/2024/QH15, 55/VBHN-VPQH, 79/VBHN-VPQH), mở ngày 2026-12-25.
"""
from datetime import date, timedelta

import pytest

from retrieve.legal_graph import split_khoan
from services.lawdata import sources
from services.lawdata.parser import parse_document
from services.lawdata.pdf_extract import _footnote_top, _so_mu_don_vi, join_parts
from services.lawdata.sources import parse_congbao_page

CDN = "https://congbaocdn.chinhphu.vn/CongBaoCP/x"
G7 = "https://g7.cdnchinhphu.vn/api/download/stream?Url=abc&file_name"


def _the(ten, so, ngay):
    return f'<a data-href="{CDN}/{ten}" title="Công báo số {so} ngày {ngay}">x</a>'


class TestTimTep:
    def test_lay_du_phan_dung_thu_tu_bo_ban_sao_va_word(self):
        html = (_the("51422.pdf", "979 + 980", "2024-08-24") + _the("51486.pdf", "977 + 978", "2024-08-24")
                + f'<a href="{G7}=977.pdf">tải</a><a href="{G7}=977.doc">tải</a><a href="{G7}=979.pdf">tải</a>'
                + f'<img src="{CDN}/bo-cong-an.png" title="BỘ CÔNG THƯƠNG">')
        pdfs, _ = parse_congbao_page(html, "https://congbao.chinhphu.vn/van-ban/x.htm")
        assert [p.rsplit("/", 1)[1] for p in pdfs] == ["51486.pdf", "51422.pdf"]

    def test_duoi_tep_la_signedpdf_van_nhan(self):
        pdfs, _ = parse_congbao_page(_the("a-signedsignedpdf", "1271+1272", "2015-12-31"), "https://congbao.chinhphu.vn/x.htm")
        assert len(pdfs) == 1

    def test_trang_cu_chi_co_link_tai(self):
        pdfs, _ = parse_congbao_page(f'<a href="{G7}=a.pdf">x</a><a href="{G7}=a.docx">x</a>', "https://congbao.chinhphu.vn/x.htm")
        assert len(pdfs) == 1 and pdfs[0].endswith("a.pdf")

    def _gia(self, monkeypatch, pdfs):
        class R:
            text = "".join(_the(t, 100 + i, "2024-08-24") for i, t in enumerate(pdfs))
        monkeypatch.setattr(sources, "_get", lambda url, *a, **k: R())

    def test_mot_phan_loi_thi_ca_van_ban_loi(self, monkeypatch):
        self._gia(monkeypatch, ["a.pdf", "b.pdf"])

        def tai(u):
            if u.endswith("b.pdf"):
                raise sources.SourceError("hỏng")
            return b"%PDF-a"
        monkeypatch.setattr(sources, "_download_pdf", tai)
        with pytest.raises(sources.SourceError, match="hỏng"):
            sources.fetch_url("https://congbao.chinhphu.vn/van-ban/x.htm")

    def test_hai_link_cung_noi_dung_chi_giu_mot(self, monkeypatch):
        self._gia(monkeypatch, ["a.pdf", "b.pdf", "c.pdf"])
        monkeypatch.setattr(sources, "_download_pdf", lambda u: b"%PDF-2" if u.endswith("c.pdf") else b"%PDF-1")
        assert sources.fetch_url("https://congbao.chinhphu.vn/van-ban/x.htm").pdfs == [b"%PDF-1", b"%PDF-2"]


P1 = """LUẬT
Trật tự, an toàn giao thông đường bộ
Chương I
QUY ĐỊNH CHUNG
Điều 1. Phạm vi điều chỉnh
1. Một.
Điều 2. Giải thích từ ngữ
1. Hai.
(Xem tiếp Công báo số 979 + 980)"""
P2 = """CÔNG BÁO/Số 977 + 978/Ngày 24-8-2024 1
MỤC LỤC
2 CÔNG BÁO/Số 979 + 980/Ngày 24-8-2024
Luật số 36/2024/QH15 ngày 27 tháng 6 năm 2024
Trật tự, an toàn giao thông đường bộ
(Tiếp theo Công báo số 977 + 978)
Điều 3. Quy tắc chung
1. Ba."""


class TestGhepPhan:
    def test_ghep_lien_mach(self):
        text, canh_bao = join_parts([P1, P2])
        d = parse_document(text, {})
        assert [a.so for a in d.articles] == ["1", "2", "3"] and not canh_bao
        assert not any("còn phần sau" in e for e in d.errors)
        assert d.articles[1].noidung == "1. Hai." and "MỤC LỤC" not in text and "Công báo số" not in text

    def test_khong_thay_cho_noi_thi_canh_bao_va_khong_cat(self):
        text, canh_bao = join_parts([P1, "Điều 3. Quy tắc chung\n1. Ba."])
        assert canh_bao and "Điều 3" in text

    def test_chi_co_phan_dau_thi_khong_duyet_duoc(self):
        assert any("còn phần sau" in e for e in parse_document(P1, {}).errors)


def _vbhn(hl_sua):
    return f"""CÔNG BÁO/Số 204/Ngày 10-04-2026 2
CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM
Độc lập - Tự do - Hạnh phúc
LUẬT
NHÀ Ở
Luật Nhà ở số 27/2023/QH15 ngày 27 tháng 11 năm 2023 của Quốc hội, có
hiệu lực kể từ ngày 01 tháng 8 năm 2024 , được sửa đổi, bổ sung bởi:
1. Luật số 43/2024/QH15 ngày 29 tháng 6 năm 2024 của Quốc hội sửa đổi,
bổ sung một số điều của Luật Đất đai số 31/2024/QH15, có hiệu lực kể từ ngày 01 tháng 8 năm 2024;
2. Luật Dân số số 113/2025/QH15 ngày 10 tháng 12 năm 2025 của Quốc hội,
có hiệu lực kể từ ngày {hl_sua.day:02d} tháng {hl_sua.month:02d} năm {hl_sua.year}.
Căn cứ Hiến pháp nước Cộng hòa xã hội chủ nghĩa Việt Nam;
Quốc hội ban hành Luật Nhà ở .
Chương I
QUY ĐỊNH CHUNG
Điều 1. Tổ chức, cá nhân nước ngoài được sở hữu nhà ở tại
Việt Nam
1. Áp dụng từ năm
2026. Hằng năm rà soát.
2.Bán nhà ở.
Điều 2. (được bãi bỏ)
Điều 3. Hiệu lực thi hành
Luật này có hiệu lực thi hành từ ngày 01 tháng 01 năm 2025.
VĂN PHÒNG QUỐC HỘI XÁC THỰC VĂN BẢN HỢP NHẤT
Hà Nội, ngày 26 tháng 3 năm 2026
Số: 79/VBHN-VPQH
CHỦ NHIỆM"""


class TestHopNhat:
    def test_ghi_vao_luat_goc_khong_ghi_vao_luat_sua_doi(self):
        d = parse_document(_vbhn(date(2024, 8, 1)), {})
        assert (d.is_vbhn, d.so_hieu, d.goc_so_hieu) == (True, "79/VBHN-VPQH", "27/2023/QH15")
        assert (d.trich_yeu, d.hieu_luc_tu, d.ngay_ban_hanh) == ("Nhà ở", "2024-08-01", "2026-03-26")
        assert [s["so_hieu"] for s in d.sua_boi] == ["43/2024/QH15", "113/2025/QH15"]
        assert not any("CHƯA có hiệu lực" in w for w in d.warnings)

    def test_canh_bao_khi_gop_san_quy_dinh_chua_ap_dung(self):
        mai = date.today() + timedelta(days=1)
        assert any("113/2025/QH15" in w and "CHƯA có hiệu lực" in w for w in parse_document(_vbhn(mai), {}).warnings)
        assert not any("CHƯA có hiệu lực" in w for w in parse_document(_vbhn(date.today()), {}).warnings)

    def test_dieu_khoan(self):
        d = parse_document(_vbhn(date(2024, 8, 1)), {})
        assert [a.so for a in d.articles] == ["1", "3"] and any("bãi bỏ: 2" in w for w in d.warnings)
        assert d.articles[0].ten.endswith("nhà ở tại Việt Nam")
        assert d.articles[0].noidung == "1. Áp dụng từ năm 2026. Hằng năm rà soát.\n\n2. Bán nhà ở."
        assert "VĂN PHÒNG" not in d.articles[1].noidung


def test_ten_dieu_ngat_dong_khong_nuot_khoan_1():
    d = parse_document("LUẬT\nĐẤT ĐAI\nĐiều 16. Trách nhiệm đối với đồng bào dân tộc thiểu số\n1. Có chính sách.\n2. Hỗ trợ.\n"
                       "Điều 17. Sửa đổi khoản 4 Điều 44 của Luật Thủy sản số\n18/2017/QH14\n1. Sửa đổi như sau.", {})
    assert d.articles[0].ten.endswith("thiểu số") and d.articles[0].noidung.startswith("1. Có chính sách.")
    assert d.articles[1].ten.endswith("số 18/2017/QH14")


class _Trang:
    width = 595

    def __init__(self, chars, rects):
        self.chars, self.rects, self.lines = chars, rects, []


def _c(t, x, top, size):
    return {"text": t, "x0": x, "top": top, "size": size}


class TestChuThich:
    KE = {"x0": 85, "x1": 229, "top": 700, "bottom": 700.8}

    def test_chu_thich_12_duoi_duong_ke(self):
        assert _footnote_top(_Trang([_c("a", 90, 100, 14)] * 9 + [_c("b", 90, 716, 12)] * 9, [self.KE]), 14) == 700

    def test_duong_ke_trong_than_bai_thi_giu(self):
        assert _footnote_top(_Trang([_c("a", 90, 716, 14)] * 9, [self.KE]), 14) is None

    def test_giu_so_mu_don_vi_bo_so_chu_thich(self):
        def dong(s):
            return [_c(t, i, 10, 9 if t in "23" and i == len(s) - 1 else 14) for i, t in enumerate(s)]
        assert _so_mu_don_vi(dong("08 m2"), 14) and _so_mu_don_vi(dong("50 cm3"), 14)
        assert not _so_mu_don_vi(dong("xem2"), 14) and not _so_mu_don_vi(dong("Luật3"), 14)


def test_khoan_chen_them():
    t = "18. A\n18a. B\n19. C"
    dau = "\n".join(f"{i}. x" for i in range(1, 18))
    assert [s for s, _ in split_khoan(f"{dau}\n{t}")][-3:] == ["18", "18a", "19"]
    assert [s for s, _ in split_khoan("1. A\n5a. B\n2. C")] == ["1", "2"]
