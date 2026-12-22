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
