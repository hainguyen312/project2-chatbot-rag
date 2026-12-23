"""Khoá hành vi hiện tại của `services.lawdata.pdf_extract` (bước 4b, trước khi thêm OCR vùng viết tay).

`extract_pdf` dùng chung cho rà soát hợp đồng (`doc_review.text_from_bytes`) và luồng admin nạp văn bản luật
(`lawdata.staging.process`). Các test này ghi lại hành vi đang có, kể cả chỗ chưa hay, để thay đổi sau này
không vô tình làm khác luồng nạp luật. Đổi kỳ vọng ở đây = đổi hành vi nạp luật: phải có lý do riêng.

PDF mẫu dựng tay (font Helvetica chuẩn, ảnh xám 8×8), không cần thư viện tạo PDF. OCR luôn được thay bằng
hàm giả, để kết quả không phụ thuộc máy có cài PaddleOCR hay không.
"""
from __future__ import annotations

import sys
import types

import pytest

pytest.importorskip("pdfplumber")

from services import doc_review as dr  # noqa: E402
from services.lawdata import pdf_extract as pe  # noqa: E402

LONG = "Dieu 1. Doi tuong cua hop dong la dich vu tu van phap ly"  # > 40 ký tự


def _esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def make_pdf(pages: list[dict]) -> bytes:
    """pages: [{"runs": [(cỡ chữ, x, y, chữ)], "image": bool}] → bytes PDF một-file tối giản."""
    objs: dict[int, bytes] = {
        3: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        4: b"<< /Type /XObject /Subtype /Image /Width 8 /Height 8 /ColorSpace /DeviceGray "
           b"/BitsPerComponent 8 /Length 64 >>\nstream\n" + bytes(range(0, 256, 4)) + b"\nendstream",
    }
    kids = []
    for i, pg in enumerate(pages):
        pid, cid = 5 + 2 * i, 6 + 2 * i
        kids.append(f"{pid} 0 R")
        ops = []
        if pg.get("image"):
            ops.append("q 300 0 0 300 150 300 cm /Im1 Do Q")
        for size, x, y, text in pg.get("runs", []):
            ops.append(f"BT /F1 {size} Tf {x} {y} Td ({_esc(text)}) Tj ET")
        stream = "\n".join(ops).encode("latin-1")
        objs[cid] = b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream"
        objs[pid] = (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> "
                     f"/XObject << /Im1 4 0 R >> >> /Contents {cid} 0 R >>").encode()
    objs[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objs[2] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(pages)} >>".encode()
    out, offsets = bytearray(b"%PDF-1.4\n"), {}
    for n in sorted(objs):
        offsets[n] = len(out)
        out += b"%d 0 obj\n" % n + objs[n] + b"\nendobj\n"
    xref = len(out)
    size = max(objs) + 1
    out += b"xref\n0 %d\n0000000000 65535 f \n" % size
    for n in range(1, size):
        out += b"%010d 00000 n \n" % offsets[n]
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (size, xref)
    return bytes(out)


def text_page(*lines: str, size: float = 12) -> dict:
    return {"runs": [(size, 72, 760 - 20 * k, ln) for k, ln in enumerate(lines)]}


SCAN = {"image": True}     # ảnh, không lớp chữ
BLANK: dict = {}           # không ảnh, không chữ


@pytest.fixture
def ocr(monkeypatch):
    """Thay `_ocr_page`: `ocr.set({số trang: chữ})`; trang không có trong map → None (như chưa cài PaddleOCR)."""
    state: dict = {"map": {}, "calls": []}

    def fake(page):
        state["calls"].append(page.page_number)
        return state["map"].get(page.page_number)

    monkeypatch.setattr(pe, "_ocr_page", fake)
    state["set"] = lambda m: state["map"].update(m)
    return state


# ---------- PDF có lớp chữ ----------

def test_text_layer_pdf(ocr):
    res = pe.extract_pdf(make_pdf([text_page(LONG, "Dieu 2. Gia dich vu"), text_page(LONG)]))
    assert res.pages == 2
    assert res.text == f"{LONG}\nDieu 2. Gia dich vu\n{LONG}"
    assert (res.scanned_pages, res.ocr_pages, res.warnings) == ([], [], [])
    assert ocr["calls"] == []


def test_text_page_with_image_is_not_scan(ocr):
    pg = text_page(LONG) | {"image": True}
    res = pe.extract_pdf(make_pdf([pg]))
    assert res.scanned_pages == [] and ocr["calls"] == []


# ---------- Lọc chú thích (< 80% cỡ chữ thân bài) ----------

def _footnote_pdf() -> bytes:
    body = [(12, 72, 760 - 20 * k, LONG) for k in range(5)]
    # "Dieu 5" cỡ 12 rồi số chú thích "1" cỡ 7 nâng lên kiểu số mũ (mép trên ngang chữ cỡ 12) (độ rộng Helvetica của "Dieu 5" = 2,89 em)
    sup = [(12, 72, 600, "Dieu 5"), (7, 72 + 2.89 * 12, 604, "1"), (12, 72 + 2.89 * 12 + 4, 600, " Quyen cua ben A")]
    small_kept = [(10, 72, 560, "Ghi chu co chu 10 van duoc giu")]  # 10 ≥ 9,6
    foot = [(8, 72, 60, "1 Chu thich cuoi trang bi bo")]
    return make_pdf([{"runs": body + sup + small_kept + foot}])


def test_footnote_filter_drops_small_chars(ocr):
    import io

    import pdfplumber

    data = _footnote_pdf()
    with pdfplumber.open(io.BytesIO(data)) as pdf:  # đối chứng: không lọc thì dính thành "Dieu 51"
        assert "Dieu 51" in pdf.pages[0].extract_text()
    res = pe.extract_pdf(data)
    assert "Dieu 51" not in res.text
    assert "Dieu 5 Quyen cua ben A" in res.text
    assert "Ghi chu co chu 10 van duoc giu" in res.text
    assert "Chu thich cuoi trang" not in res.text
    assert res.scanned_pages == []


def test_body_size_is_most_common_and_filter_can_empty_a_page(ocr):
    # Trang 2 toàn chữ cỡ 8 (< 9,6) bị lọc sạch → bị coi là trang scan (dù có lớp chữ thật).
    res = pe.extract_pdf(make_pdf([text_page(LONG, LONG, LONG), text_page(LONG, size=8)]))
    assert res.text == f"{LONG}\n{LONG}\n{LONG}\n"
    assert res.scanned_pages == [2]
    assert ocr["calls"] == [2]


def test_body_font_size_helper():
    import io

    import pdfplumber

    with pdfplumber.open(io.BytesIO(_footnote_pdf())) as pdf:
        assert pe._body_font_size(pdf) == 12.0
    with pdfplumber.open(io.BytesIO(make_pdf([BLANK]))) as pdf:
        assert pe._body_font_size(pdf) == 0.0


# ---------- Trang scan, không có OCR ----------

def test_scan_without_ocr(ocr):
    res = pe.extract_pdf(make_pdf([text_page(LONG), SCAN, BLANK]))
    assert res.scanned_pages == [2, 3] and res.ocr_pages == []
    assert ocr["calls"] == [2, 3]
    assert res.text == f"{LONG}\n\n"
    assert res.warnings == ["2 trang không có lớp chữ (bản scan): [2, 3]. "
                            "Cài PaddleOCR để OCR local, hoặc tìm bản PDF có lớp chữ."]


def test_page_one_without_image_is_never_scan(ocr):
    assert pe.extract_pdf(make_pdf([BLANK, text_page(LONG)])).scanned_pages == []
    assert pe.extract_pdf(make_pdf([text_page("Ngan")])).scanned_pages == []
    assert pe.extract_pdf(make_pdf([SCAN])).scanned_pages == [1]


def test_short_text_threshold_is_40_chars(ocr):
    assert pe.extract_pdf(make_pdf([text_page(LONG), text_page("x" * 39)])).scanned_pages == [2]
    assert pe.extract_pdf(make_pdf([text_page(LONG), text_page("x" * 40)])).scanned_pages == []


def test_warning_lists_first_ten_pages(ocr):
    res = pe.extract_pdf(make_pdf([BLANK] * 12))
    assert res.scanned_pages == list(range(2, 13))
    assert res.warnings == ["11 trang không có lớp chữ (bản scan): [2, 3, 4, 5, 6, 7, 8, 9, 10, 11]. "
                            "Cài PaddleOCR để OCR local, hoặc tìm bản PDF có lớp chữ."]


def test_real_ocr_page_returns_none_without_paddleocr(monkeypatch):
    monkeypatch.setitem(sys.modules, "paddleocr", None)  # import → ImportError
    assert pe._ocr_page(object()) is None


# ---------- Trang scan, có OCR ----------

def test_scan_with_ocr_replaces_text_and_normalizes(ocr):
    ocr["set"]({2: "Đie\u0302\u0300u\xa05. Gia\u0301"})  # dạng tổ hợp + nbsp
    res = pe.extract_pdf(make_pdf([text_page(LONG), SCAN]))
    assert res.scanned_pages == [2] and res.ocr_pages == [2]
    assert res.text == f"{LONG}\nĐiều 5. Giá"
    assert res.warnings == ["1 trang được OCR — cần đối chiếu kỹ chính tả/dấu."]


def test_ocr_empty_string_counts_as_not_ocr(ocr):
    ocr["set"]({1: ""})
    res = pe.extract_pdf(make_pdf([SCAN]))
    assert res.scanned_pages == [1] and res.ocr_pages == []
    assert "Cài PaddleOCR" in res.warnings[0]


def test_mixed_ocr_only_reports_ocr_warning(ocr):
    # Trang 2 OCR được, trang 3 không: chỉ còn cảnh báo OCR, trang 3 thiếu chữ không được nhắc.
    ocr["set"]({2: "Chu OCR"})
    res = pe.extract_pdf(make_pdf([text_page(LONG), SCAN, BLANK]))
    assert res.scanned_pages == [2, 3] and res.ocr_pages == [2]
    assert res.text == f"{LONG}\nChu OCR\n"
    assert res.warnings == ["1 trang được OCR — cần đối chiếu kỹ chính tả/dấu."]


def test_ocr_error_propagates(monkeypatch):
    def boom(page):
        raise RuntimeError("paddle hỏng")

    monkeypatch.setattr(pe, "_ocr_page", boom)
    with pytest.raises(RuntimeError, match="paddle hỏng"):
        pe.extract_pdf(make_pdf([SCAN]))


def test_real_ocr_page_call_contract(monkeypatch):
    """Cách `_ocr_page` gọi PaddleOCR (API 2.x): tham số khởi tạo, 300 dpi, `.ocr(..., cls=True)`, chỉ giữ chữ."""
    import numpy as np

    seen: dict = {"init": [], "ocr": []}

    class FakePaddle:
        def __init__(self, **kw):
            seen["init"].append(kw)

        def ocr(self, img, cls=None):
            seen["ocr"].append((type(img), img.shape, cls))
            return [[[[[0, 0], [9, 0], [9, 9], [0, 9]], ("Dòng một", 0.99)],
                     [[[0, 10], [9, 10], [9, 19], [0, 19]], ("Dòng hai", 0.41)]], None]

    class FakePage:
        def to_image(self, resolution):
            seen["res"] = resolution
            return types.SimpleNamespace(original=np.zeros((4, 3, 3), dtype=np.uint8))

    monkeypatch.setitem(sys.modules, "paddleocr", types.SimpleNamespace(PaddleOCR=FakePaddle))
    monkeypatch.setattr(pe, "_OCR", None, raising=False)
    monkeypatch.delattr(pe, "_OCR")  # chưa khởi tạo → lần gọi đầu tạo bộ OCR
    assert pe._ocr_page(FakePage()) == "Dòng một\nDòng hai"
    assert pe._ocr_page(FakePage()) == "Dòng một\nDòng hai"
    assert seen["init"] == [{"lang": "vi", "use_angle_cls": True, "show_log": False}]  # khởi tạo một lần
    assert seen["res"] == 300
    assert seen["ocr"] == [(np.ndarray, (4, 3, 3), True)] * 2


# ---------- Chỗ gọi: doc_review.text_from_bytes ----------

def test_text_from_bytes_pdf_text_layer(ocr):
    text, warnings = dr.text_from_bytes(make_pdf([text_page(LONG)]), "hd.pdf")
    assert (text, warnings) == (LONG, [])


def test_text_from_bytes_scan_without_ocr_hides_install_hint(ocr):
    _, warnings = dr.text_from_bytes(make_pdf([text_page(LONG), SCAN]), "hd.pdf")
    assert warnings == ["1/2 trang là ảnh scan, không đọc được chữ — kết quả có thể thiếu nội dung các trang này."]


def test_text_from_bytes_keeps_ocr_warning(ocr):
    ocr["set"]({2: "Chu OCR"})
    text, warnings = dr.text_from_bytes(make_pdf([text_page(LONG), SCAN, BLANK]), "x", "application/pdf")
    assert text == f"{LONG}\nChu OCR\n"
    assert warnings == ["1 trang được OCR — cần đối chiếu kỹ chính tả/dấu."]


def test_text_from_bytes_broken_pdf():
    with pytest.raises(dr.ReviewError, match="Không đọc được file PDF"):
        dr.text_from_bytes(b"%PDF-1.4 hong", "hd.pdf")


def test_text_from_bytes_ocr_error_becomes_review_error(monkeypatch):
    monkeypatch.setattr(pe, "_ocr_page", lambda page: (_ for _ in ()).throw(RuntimeError("x")))
    with pytest.raises(dr.ReviewError, match="Không đọc được file PDF: x"):
        dr.text_from_bytes(make_pdf([SCAN]), "hd.pdf")
