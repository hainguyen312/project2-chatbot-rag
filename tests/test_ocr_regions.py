"""`services.contract_review.ocr_regions`: port của P-030 `frontend/src/lib/handwriting/detect.ts`.

Các ca phát hiện vùng chép từ P-030 `handwriting.test.ts` ("phát hiện vùng viết tay"), cùng dữ liệu và kỳ vọng,
để bản Python cho đúng kết quả như bản đã đo trên bộ ảnh thật.
"""
from __future__ import annotations

import numpy as np
import pytest

from services.contract_review import ocr_regions as R

WIDTH = 595


def ocr_line(line: str, y: float, specs: dict | None = None) -> list[R.Tu]:
    """Một dòng OCR theo từ, mặc định chữ in tin cậy cao (cao 10, rộng 6/ký tự, cách 4), như `ocrLine` của P-030."""
    specs = specs or {}
    words, x = [], 60.0
    for i, word in enumerate(line.split(" ")):
        s = specs.get(i, {})
        x0 = s.get("x", x)
        box = (x0, y, x0 + len(word) * 6, y + s.get("h", 10))
        words.append(R.Tu(word, box, s.get("conf", 0.95), s.get("colored", False)))
        x = box[2] + 4
    return words


def ocr_page(lines: list[str], specs: dict | None = None) -> R.TrangOCR:
    specs = specs or {}
    return R.TrangOCR([ocr_line(ln, 100 + i * 20, specs.get(i)) for i, ln in enumerate(lines)], WIDTH, 842)


def regions(page: R.TrangOCR, **kw) -> list[R.Vung]:
    return R.detect([page], R.NguongVung(**kw))[1]


LINES = [
    "HỢP ĐỒNG DỊCH VỤ",
    "Đại diện: Ông Nguyen Van Huong",
    "Điều 5. Bên vi phạm chịu phạt 12% 8% giá trị phần nghĩa vụ bị vi phạm.",
    "Giá trị hợp đồng: 150.000.000",
]
SPECS = {
    1: {3: {"conf": 0.4}, 4: {"conf": 0.45}, 5: {"conf": 0.4}},
    2: {7: {"conf": 0.5}, 8: {"h": 22}},
    3: {4: {"x": 560}},
}
PROSE = [
    "Điều 1. Nội dung dịch vụ của hợp đồng này",
    "Bên B bảo trì hệ thống máy chủ cho Bên A",
    "Giá trị là rất lớn trong hợp đồng",
    "Lãi chậm trả 0,15% mỗi ngày kể từ hạn",
]


def test_low_confidence_tall_and_margin():
    text, rs = R.detect([ocr_page(LINES, SPECS)])
    assert [(r.chu_ocr, r.loai, r.ly_do) for r in rs] == [
        ("Nguyen Van Huong", "fill", ["low_confidence"]),
        ("12% 8%", "fill", ["low_confidence", "shape"]),
        ("150.000.000", "margin", ["margin"]),
    ]
    assert text == "\n".join(LINES)
    for r in rs:
        assert text[r.start:r.end] == r.chu_ocr
        assert r.trang_thai == "chua_xac_nhan"


@pytest.mark.parametrize("bad", ["45D.DDD.DDD", "2O26", "‡joÀn2", "HÄII", "1S0.000", "@›"])
def test_garbled(bad):
    assert R.looks_garbled(bad)


@pytest.mark.parametrize("ok", ["12/2026/HĐDV", "150.000.000", "0,15%/ngày", "Điều", "Hường", "lienhe@anphat.vn", "(Bên", "8%."])
def test_not_garbled(ok):
    assert not R.looks_garbled(ok)


def test_ink_heading_margin_gap_and_bridge():
    lines = ["HỢP ĐỒNG DỊCH VỤ", "Hôm nay, ngày 05 tháng 3 năm 2026", "Điều 5. Phạt vi phạm Đã ký", "Giá trị là 150.000.000 đồng"]
    page = ocr_page(lines)
    for w in page.dong[0]:   # tiêu đề: cả dòng cao gấp đôi
        w.box = (w.box[0], w.box[1], w.box[2], w.box[1] + 20)
    for i in (2, 3, 5, 6):   # ngày điền tay mực xanh; "3" giữa chừng như chữ in
        page.dong[1][i + 1].colored = True
    page.dong[2][5].box = (470, 140, 490, 150)
    page.dong[2][6].box = (494, 140, 510, 150)
    page.dong[3][3].colored = True
    rs = regions(page)
    assert [(r.chu_ocr, r.loai) for r in rs] == [("05 tháng 3 năm 2026", "fill"), ("Đã ký", "margin"), ("150.000.000", "fill")]
    assert rs[0].ly_do == ["ink"]


def test_weak_signal_needs_two_words():
    assert regions(ocr_page(PROSE, {2: {3: {"conf": 0.3}}})) == []
    rs = regions(ocr_page(PROSE, {2: {3: {"conf": 0.3}, 4: {"conf": 0.3}}}))
    assert [(r.chu_ocr, r.ly_do) for r in rs] == [("rất lớn", ["low_confidence"])]
    assert [r.chu_ocr for r in regions(ocr_page(PROSE, {2: {3: {"conf": 0.3, "h": 22}}}))] == ["rất"]


def test_leader_is_neutral():
    assert regions(ocr_page([*PROSE, "Số CCCD: ......"], {4: {2: {"conf": 0.1}}})) == []
    filled = ["Số CCCD: 65e1 ...... 4b5", *PROSE]
    rs = regions(ocr_page(filled, {0: {2: {"conf": 0.2}, 3: {"conf": 0.1}, 4: {"conf": 0.2}}}))
    assert [r.chu_ocr for r in rs] == ["65e1 ...... 4b5"]


def test_margin_by_column_not_page_edge():
    specs = {i: {0: {"x": 20}} for i in range(len(PROSE))}
    assert regions(ocr_page(PROSE, specs)) == []
    specs[1] = {0: {"x": 20}, 8: {"x": 520}}
    assert [(r.chu_ocr, r.loai) for r in regions(ocr_page(PROSE, specs))] == [("cho Bên A", "margin")]


# ---------- Phần thêm của bản server ----------

def test_threshold_is_config():
    page = ocr_page(PROSE, {2: {3: {"conf": 0.7}, 4: {"conf": 0.7}}})
    assert regions(page) == []
    assert [r.chu_ocr for r in regions(page, nguong_tin_cay=0.85)] == ["rất lớn"]


def test_offsets_across_pages():
    p1, p2 = ocr_page(PROSE), ocr_page(LINES, SPECS)
    text, rs = R.detect([p1, p2])
    assert {r.trang for r in rs} == {1}
    for r in rs:
        assert text[r.start:r.end] == r.chu_ocr


def test_unknown_conf_and_empty_words():
    page = R.TrangOCR([[R.Tu("  ", (0, 0, 1, 1)), R.Tu("Điều", (60, 100, 84, 110), None)]], WIDTH, 842)
    assert R.page_lines(page)[0] == ["Điều"]
    assert regions(page) == []


def test_colored_ink_ratio():
    img = np.full((20, 40, 3), 255, dtype=np.uint8)
    img[5:15, 2:12] = (20, 20, 20)       # mực đen
    img[5:15, 22:32] = (30, 60, 200)     # mực xanh
    assert R.ty_le_muc_mau(img, (0, 0, 14, 20)) == 0.0
    assert R.ty_le_muc_mau(img, (20, 0, 34, 20)) == 1.0
    assert R.ty_le_muc_mau(img, (0, 0, 40, 20)) == pytest.approx(0.5)
    assert R.ty_le_muc_mau(img, (50, 50, 60, 60)) == 0.0


# ---------- Điểm ảnh (bản server): ảnh mẫu tự vẽ ----------

from PIL import Image, ImageDraw  # noqa: E402

H = 30  # chiều cao "chữ in" trên ảnh mẫu


def _printed(draw: ImageDraw.ImageDraw, x: int, y: int, n: int) -> R.Tu:
    """Một "từ in": n khối chữ cái đen cách nhau (khe giữa chữ), trả về từ OCR tương ứng."""
    for i in range(n):
        draw.rectangle([x + i * 22, y + 6, x + i * 22 + 15, y + H], fill=(15, 15, 15))
    return R.Tu("chu" * n, (x, y, x + n * 22 - 7, y + H), 0.95)


def _page(width=1200, height=700):
    img = Image.new("RGB", (width, height), (250, 250, 248))
    return img, ImageDraw.Draw(img)


def test_ink_mask_ignores_paper_shadow_and_faint_bleed():
    img, d = _page()
    for x in range(1200):   # bóng đổ: nền tối dần sang phải
        d.line([(x, 0), (x, 699)], fill=(250 - x // 10, 250 - x // 10, 248 - x // 10))
    d.rectangle([100, 100, 300, 130], fill=(215, 215, 215))   # chữ mặt sau in mờ
    d.rectangle([100, 300, 300, 330], fill=(30, 40, 160))     # mực xanh thật
    ink = R.mat_na_muc(np.asarray(img))
    assert ink[100:131, 100:301].mean() < 0.05
    assert ink[300:331, 100:301].mean() > 0.9
    assert ink[500:600, 900:1100].mean() < 0.01


def test_unread_ink_found_and_inserted_on_its_line():
    img, d = _page()
    line1 = [_printed(d, 60, 100, 4), _printed(d, 160, 100, 3)]
    line2 = [_printed(d, 60, 300, 5)]
    # Chữ tay OCR bỏ sót: nét xanh ngoằn ngoèo sau nhãn dòng 1, và một dòng chữ tay riêng giữa hai dòng
    d.line([(320, 125), (360, 100), (400, 128), (440, 102), (480, 126)], fill=(30, 50, 170), width=5)
    d.line([(80, 215), (140, 190), (200, 218), (260, 192)], fill=(30, 50, 170), width=5)
    for x in range(520, 900, 12):   # dải chấm chấm in sẵn: không phải vùng
        d.ellipse([x, 124, x + 4, 128], fill=(20, 20, 20))
    d.rectangle([0, 600, 1199, 699], fill=(40, 40, 40))   # nền ngoài tờ giấy chạm mép ảnh: không phải vùng
    rgb = np.asarray(img)
    boxes = R.vung_muc_chua_doc(R.mat_na_muc(rgb), [line1, line2])
    assert len(boxes) == 2
    assert sorted(round(b[0], -1) for b in boxes) == [80, 320]
    dong = R.chen_vung_muc([line1, line2], boxes)
    assert [[w.nguon for w in ln] for ln in dong] == [["ocr", "ocr", "muc"], ["muc"], ["ocr"]]
    text, rs = R.detect([R.TrangOCR(dong, 1200, 700)])
    assert text.splitlines()[0].endswith(R.CHO_TRONG) and text.splitlines()[1] == R.CHO_TRONG
    assert [r.ly_do for r in rs] == [["khong_doc_duoc"], ["khong_doc_duoc"]]
    assert all(text[r.start:r.end] == R.CHO_TRONG for r in rs)


def test_no_unread_ink_on_clean_printed_page():
    img, d = _page()
    dong = [[_printed(d, 60, 100 + 60 * k, 4), _printed(d, 160, 100 + 60 * k, 6)] for k in range(6)]
    assert R.vung_muc_chua_doc(R.mat_na_muc(np.asarray(img)), dong) == []


def test_strike_detector_and_default_off():
    img, d = _page()
    plain = _printed(d, 60, 100, 4)
    struck = _printed(d, 60, 300, 4)
    d.line([(55, 320), (60 + 4 * 22, 318)], fill=(30, 50, 170), width=4)
    ink = R.mat_na_muc(np.asarray(img))
    assert not R.co_gach(ink, plain.box)
    assert R.co_gach(ink, struck.box)
    # Cờ gạch mặc định tắt (đo không đạt ở 4b mục 2b); bật thì vùng loại "edit"
    assert R.NguongVung().bat_gach is False
    struck.gach = True
    rs = regions(R.TrangOCR([[plain], [struck]], 1200, 700))
    assert [(r.loai, r.ly_do) for r in rs] == [("edit", ["gach_xoa"])]


def test_phan_tich_anh_with_fake_ocr():
    img, d = _page()
    tu = _printed(d, 60, 100, 4)
    d.line([(200, 125), (260, 100), (320, 128)], fill=(30, 50, 170), width=5)
    page = R.phan_tich_anh(img, ocr=lambda im: [[tu]])
    assert [w.nguon for w in page.dong[0]] == ["ocr", "muc"]
    assert R.thong_ke([page]) == {"trang": 1, "tu": 1, "ty_le_tin_cay_thap": 0.0, "muc_chua_doc": 1}


def test_parse_tsv():
    tsv = ("level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
           "4\t1\t1\t1\t1\t0\t10\t10\t200\t30\t-1\t\n"
           "5\t1\t1\t1\t1\t1\t10\t10\t50\t30\t96.5\tĐiều\n"
           "5\t1\t1\t1\t1\t2\t70\t10\t20\t30\t-1\t \n"
           "5\t1\t1\t1\t2\t1\t10\t50\t60\t30\t41\t12%\n")
    dong = R.parse_tsv(tsv)
    assert [[(w.text, w.box, w.conf) for w in ln] for ln in dong] == [
        [("Điều", (10, 10, 60, 40), 0.965)], [("12%", (10, 50, 70, 80), 0.41)]]


def test_tesseract_hash_pinned(monkeypatch, tmp_path):
    import subprocess

    (tmp_path / "vie.traineddata").write_bytes(b"khong phai model that")
    monkeypatch.setattr(R, "_TESS_OK", None)
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/tesseract")

    def fake_run(cmd, **kw):
        out = "tesseract 5.5.0\n" if "--version" in cmd else f'List of available languages in "{tmp_path}/" (1):\nvie\n'
        return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(R.OCRKhongSanSang, match="sai mã băm"):
        R.tesseract_san_sang()
    monkeypatch.setattr("shutil.which", lambda name: None)
    with pytest.raises(R.OCRKhongSanSang, match="chưa cài"):
        R.tesseract_san_sang()


def test_image_inputs_resized_and_exif_rotated():
    import io

    img = Image.new("RGB", (600, 300), "white")
    exif = Image.Exif()
    exif[0x0112] = 6   # xoay 90°
    buf = io.BytesIO()
    img.save(buf, "JPEG", exif=exif)
    out = R.anh_tu_file(buf.getvalue(), rong=1000)
    assert out.size == (1000, 2000)


def test_pdf_pages_rendered_at_width():
    pytest.importorskip("pypdfium2")
    from tests.test_pdf_extract import make_pdf, text_page

    pages = R.anh_tu_pdf(make_pdf([text_page("Dieu 1"), {"image": True}]), rong=800)
    assert len(pages) == 2   # pdfium làm tròn lên: lệch tối đa 1 px
    assert all(abs(p.width - 800) <= 1 and abs(p.height - 842 * 800 / 595) <= 1 for p in pages)


@pytest.mark.skipif(__import__("shutil").which("tesseract") is None, reason="máy không cài tesseract")
def test_real_tesseract_smoke():
    R.tesseract_san_sang()


# ---------- Tách mực màu (4b, giảm vùng sót) ----------

XANH = (30, 50, 170)


def _nguech(d: ImageDraw.ImageDraw, x: int, y: int, dai: int, cao: int = 26, fill=XANH, width=5):
    """Nét chữ tay ngoằn ngoèo dài `dai` px, cao `cao` px, góc trên trái (x, y)."""
    d.line([(x + i, y + (cao if (i // 20) % 2 else 0)) for i in range(0, dai + 1, 20)], fill=fill, width=width)


def test_colored_mask_keeps_blue_red_strokes_not_black_or_lone_fringe():
    img, d = _page()
    _printed(d, 60, 100, 6)                                       # chữ in đen
    _nguech(d, 300, 100, 300)                                     # chữ tay xanh
    _nguech(d, 300, 300, 300, fill=(180, 30, 30))                 # chữ tay đỏ
    d.rectangle([900, 500, 912, 530], fill=(40, 40, 90))          # một chữ in lẻ ám xanh khi scan (ít mực, đứng riêng)
    rgb = np.asarray(img)
    ink = R.mat_na_muc(rgb)
    mau = R.mat_na_mau(rgb, ink)
    assert mau[95:135, 60:190].sum() == 0
    assert mau[95:135, 295:610].sum() > 0.8 * ink[95:135, 295:610].sum()
    assert mau[295:335, 295:610].sum() > 0.8 * ink[295:335, 295:610].sum()
    assert mau[495:535, 895:915].sum() == 0


def test_paper_fill_follows_gray_photo_paper():
    img = Image.new("RGB", (400, 200), (196, 198, 190))   # nền ảnh chụp xám
    ImageDraw.Draw(img).rectangle([100, 80, 160, 110], fill=XANH)
    nen = R.nen_giay(np.asarray(img))
    assert np.abs(nen[95, 130].astype(int) - (196, 198, 190)).max() <= 3   # không tô trắng 255


def test_colored_regions_margin_note_tall_kept_accent_merged():
    img, d = _page(1200, 900)
    dong = [[_printed(d, 60, 100 + 80 * k, 4), _printed(d, 160, 100 + 80 * k, 8)] for k in range(8)]
    _nguech(d, 1080, 330, 119, cao=150)                            # ghi chú lề phải: cao 5h, chạm mép phải ảnh
    _nguech(d, 400, 120, 200)                                     # chữ tay trên dòng 1
    d.line([(470, 90), (480, 102), (490, 92), (500, 104)], fill=XANH, width=4)   # dấu ngã ngay trên chữ tay
    boxes = [v.box for v in R.detect([R.phan_tich_anh(img, ocr=lambda im: [list(x) for x in dong])])[1]]
    assert any(b[0] >= 1070 and b[3] - b[1] > 4 * H for b in boxes)
    tren_dong1 = [b for b in boxes if b[1] < 160]
    assert len(tren_dong1) == 1 and tren_dong1[0][1] <= 92


def test_printed_dot_leader_detected_by_pixels_not_handwriting():
    img, d = _page()
    for x in range(100, 500, 12):                                 # dải chấm in: OCR hay đọc thành "°e°s°e"
        d.ellipse([x, 124, x + 4, 128], fill=(20, 20, 20))
    _nguech(d, 600, 70, 200, cao=50, fill=(20, 20, 20))           # nét tay cao, khung từ OCR chỉ ôm phần chân
    ink = R.mat_na_muc(np.asarray(img))
    assert R.la_dai_cham(ink, (100, 118, 500, 130), H)
    assert not R.la_dai_cham(ink, (600, 108, 800, 130), H)


def test_unread_box_joins_line_it_mostly_overlaps():
    line = [R.Tu("Bằng", (60, 100, 120, 130), 0.9), R.Tu("chữ:", (130, 100, 190, 130), 0.9)]
    # Chữ tay viết cao hơn dòng: tâm (y=97) ở trên dòng nhãn nhưng chồng 20/30 px chiều cao dòng
    dong = R.chen_vung_muc([line], [(300, 64, 500, 130)])
    assert len(dong) == 1 and [w.nguon for w in dong[0]] == ["ocr", "ocr", "muc"]


def test_ocr_retried_without_balancing_when_page_loses_lines():
    img, d = _page()
    dong = [[_printed(d, 60, 100 + 60 * k, 6)] for k in range(6)]
    _nguech(d, 300, 100, 300)
    goi: list = []

    def fake_ocr(im):          # lượt 1 (ảnh đã cân bằng nền): Tesseract bỏ nửa dưới trang; lượt 2 (chưa cân bằng): đủ dòng
        goi.append(im)
        return [list(ln) for ln in (dong[:2] if len(goi) == 1 else dong)]

    page = R.phan_tich_anh(img, ocr=fake_ocr)
    assert len(goi) == 2 and np.asarray(goi[0])[600, 1000].min() == 255 and np.asarray(goi[1])[600, 1000].tolist() == [250, 250, 248]
    assert all(R.mat_na_muc(np.asarray(x))[95:135, 295:610].mean() < 0.01 for x in goi)      # cả hai lượt đều đã gỡ nét bút
    assert sum(w.nguon == "ocr" for ln in page.dong for w in ln) == 6
    in_den = R.mat_na_muc(np.asarray(img))
    assert R.ty_le_phu(in_den, dong[:2]) < 0.5 <= R.ty_le_phu(in_den, dong)

    goi.clear()
    page = R.phan_tich_anh(img, ocr=lambda im: (goi.append(im), [list(ln) for ln in dong])[1])
    assert len(goi) == 1                                          # phủ đủ: không OCR lần hai


def test_color_split_flag_off_is_old_path():
    img, d = _page()
    _printed(d, 60, 100, 4)
    _nguech(d, 300, 100, 300)
    goi: list = []
    R.phan_tich_anh(img, R.NguongVung(tach_mau=False, can_bang=False), ocr=lambda im: (goi.append(im), [[_printed(d, 60, 100, 4)]])[1])
    assert len(goi) == 1 and np.array_equal(np.asarray(goi[0]), np.asarray(img))


def test_ocr_garbage_on_painted_handwriting_dropped():
    img, d = _page()
    nhan = _printed(d, 60, 100, 6)
    _nguech(d, 300, 100, 300)

    def fake_ocr(im):           # Tesseract đọc quầng mực sót ở chỗ đã tô nền thành ký tự rác
        return [[nhan], [R.Tu("¬", (310, 98, 340, 128), 0.3), R.Tu("on", (420, 100, 470, 128), 0.2)]]

    page = R.phan_tich_anh(img, ocr=fake_ocr)
    assert [w.text for ln in page.dong for w in ln if w.nguon == "ocr"] == [nhan.text]
