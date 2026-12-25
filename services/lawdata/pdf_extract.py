"""
PDF → chữ.

- Bỏ chú thích cuối trang và số chú thích (chữ nhỏ hơn hẳn cỡ chữ nội dung), tránh lỗi
  "Điều 5" + chú thích "1" thành "Điều 51" trong văn bản hợp nhất.
- Văn bản hợp nhất: chú thích cuối trang chỉ nhỏ hơn nội dung một chút (12 so với 14), nên nhận bằng
  đường kẻ ngắn phía trên và bỏ mọi thứ dưới đường kẻ đó.
- Luật dài đăng ở nhiều số Công báo: ghép đủ các phần, bỏ trang bìa và dòng "Tiếp theo Công báo số …".
- Trang gần như không có chữ (bản scan) → OCR local nếu đã cài PaddleOCR, nếu không thì
  ghi cảnh báo để người duyệt biết (không gọi LLM để tiết kiệm token).
"""
from __future__ import annotations

import collections
import io
import re
import unicodedata
from dataclasses import dataclass, field

MIN_CHARS_PER_PAGE = 40      # ít hơn → coi là trang scan
FOOTNOTE_SIZE_RATIO = 0.8    # chữ nhỏ hơn 80% cỡ chữ nội dung → chú thích


@dataclass
class ExtractResult:
    text: str
    pages: int
    scanned_pages: list[int] = field(default_factory=list)   # 1-based
    ocr_pages: list[int] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _body_font_size(pdf) -> float:
    """Cỡ chữ phổ biến nhất, lấy ở các trang rải đều: trang đầu văn bản hợp nhất có khi toàn chú thích."""
    cnt: collections.Counter = collections.Counter()
    for p in pdf.pages[::max(1, len(pdf.pages) // 12)]:
        for c in p.chars:
            if c.get("text", "").strip():
                cnt[round(c["size"], 1)] += 1
    return cnt.most_common(1)[0][0] if cnt else 0.0


def _footnote_top(page, body: float) -> float | None:
    """Toạ độ đường kẻ ngắn ngăn chú thích cuối trang, None nếu trang không có. Phần dưới phải chủ yếu là chữ nhỏ hơn nội dung."""
    ke = [r["top"] for r in [*page.rects, *page.lines]
          if abs(r["bottom"] - r["top"]) < 2 and 0.15 * page.width < r["x1"] - r["x0"] < 0.4 * page.width and r["x0"] < 0.25 * page.width]
    for top in sorted(ke):
        duoi = [c["size"] for c in page.chars if c["top"] > top and c["text"].strip()]
        if duoi and sum(s < body * 0.95 for s in duoi) > 0.8 * len(duoi):
            return top
    return None


_DON_VI = re.compile(r"(?:^|[\s\d(/])[cdkm]?m$")


def _so_mu_don_vi(chars: list[dict], body: float) -> set[tuple]:
    """Số 2, 3 nhỏ đứng ngay sau đơn vị đo ("m2", "cm3") là nội dung luật, không phải số chú thích."""
    giu, truoc = set(), ""
    for c in chars:
        t = c.get("text", "")
        if t in ("2", "3") and c.get("size", 0) < body * FOOTNOTE_SIZE_RATIO and _DON_VI.search(truoc):
            giu.add((round(c["x0"], 1), round(c["top"], 1)))
        truoc = (truoc + t)[-5:]
    return giu


def _ocr_page(page) -> str | None:
    """OCR một trang bằng PaddleOCR (local). None nếu chưa cài."""
    try:
        from paddleocr import PaddleOCR  # type: ignore
    except ImportError:
        return None
    global _OCR
    try:
        _OCR
    except NameError:
        _OCR = PaddleOCR(lang="vi", use_angle_cls=True, show_log=False)  # noqa: F841
    import numpy as np  # paddle cần numpy

    img = page.to_image(resolution=300).original
    result = _OCR.ocr(np.array(img), cls=True)  # type: ignore[name-defined]
    lines = [ln[1][0] for block in (result or []) for ln in (block or [])]
    return "\n".join(lines)


def extract_pdf(data: bytes) -> ExtractResult:
    import pdfplumber

    out: list[str] = []
    res = ExtractResult(text="", pages=0)
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        res.pages = len(pdf.pages)
        body = _body_font_size(pdf)
        threshold = body * FOOTNOTE_SIZE_RATIO if body else 0
        for i, page in enumerate(pdf.pages, start=1):
            co_chu_thich = False           # bỏ chú thích xong gần như rỗng, nhưng vẫn không phải trang scan
            if body and (top := _footnote_top(page, body)) is not None:
                co_chu_thich = True
                page = page.filter(lambda o, top=top: o.get("object_type") != "char" or o.get("top", 0) < top)
            if threshold:
                mu = _so_mu_don_vi(page.chars, body)
                page = page.filter(lambda o, mu=mu: o.get("object_type") != "char" or o.get("size", 0) >= threshold
                                   or (round(o["x0"], 1), round(o["top"], 1)) in mu)
            text = page.extract_text() or ""
            if len(text.strip()) < MIN_CHARS_PER_PAGE and not co_chu_thich and (page.images or i > 1):
                res.scanned_pages.append(i)
                ocr = _ocr_page(page)
                if ocr:
                    res.ocr_pages.append(i)
                    text = ocr
            out.append(text)
    if res.scanned_pages and not res.ocr_pages:
        res.warnings.append(
            f"{len(res.scanned_pages)} trang không có lớp chữ (bản scan): {res.scanned_pages[:10]}. "
            "Cài PaddleOCR để OCR local, hoặc tìm bản PDF có lớp chữ."
        )
    elif res.ocr_pages:
        res.warnings.append(f"{len(res.ocr_pages)} trang được OCR — cần đối chiếu kỹ chính tả/dấu.")
    # "Ðiều" gõ bằng chữ Ð (U+00D0) nhìn giống hệt Đ (U+0110) nhưng làm mất điều khi tách
    res.text = unicodedata.normalize("NFC", "\n".join(out)).translate({0xA0: " ", 0xD0: "Đ", 0xF0: "đ"})
    return res


_XEM_TIEP = re.compile(r"^\s*\(?\s*Xem tiếp Công báo số [^\n]*$", re.IGNORECASE | re.MULTILINE)
_TIEP_THEO = re.compile(r"^\s*\(?\s*Tiếp theo Công báo số [^\n]*$", re.IGNORECASE | re.MULTILINE)


def join_parts(texts: list[str]) -> tuple[str, list[str]]:
    """Ghép chữ của các phần. Từ phần 2, bỏ trang bìa và tên văn bản in lại, tức mọi dòng tới hết dòng "(Tiếp theo Công báo số …)"."""
    out, warnings = [], []
    for i, t in enumerate(texts, start=1):
        if i > 1:
            m = _TIEP_THEO.search(t)
            if m and t.count("\n", 0, m.start()) <= 40:
                t = t[m.end():]
            else:
                warnings.append(f"Phần {i} không có dòng \"Tiếp theo Công báo số …\": kiểm tra chỗ nối giữa hai phần.")
        out.append(_XEM_TIEP.sub("", t) if i < len(texts) else t)
    return "\n".join(out), warnings


def extract_pdfs(parts: list[bytes]) -> ExtractResult:
    """Một văn bản nằm ở nhiều tệp PDF → một kết quả, số trang tính liên tục."""
    ds = [extract_pdf(p) for p in parts]
    if len(ds) == 1:
        return ds[0]
    text, noi = join_parts([d.text for d in ds])
    res = ExtractResult(text=text, pages=sum(d.pages for d in ds), warnings=[f"Ghép {len(ds)} tệp PDF.", *noi])
    truoc = 0
    for i, d in enumerate(ds, start=1):
        res.scanned_pages += [truoc + p for p in d.scanned_pages]
        res.ocr_pages += [truoc + p for p in d.ocr_pages]
        res.warnings += [f"Phần {i}: {w}" for w in d.warnings]
        truoc += d.pages
    return res
