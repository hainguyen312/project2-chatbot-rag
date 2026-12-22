"""Phát hiện vùng có thể là chữ viết tay hoặc đọc kém trên trang OCR (bước 4b, 03-thiet-ke.md mục 9).

Không cố đọc đúng chữ tay: chỉ tìm chỗ cần người dùng nhìn ảnh và xác nhận. Port từ P-030
`frontend/src/lib/handwriting/detect.ts` (#287, #300), cùng ngưỡng mặc định đã đo ở P-030
`eval/ocr/results/detection.md`; hàm thuần trên từng từ OCR (chữ, khung, độ tin cậy, màu nét).

Một từ OCR có thể mang các dấu hiệu:
- `low_confidence`: độ tin cậy dưới `nguong_tin_cay`;
- `ink`: nét có màu (mực xanh/đỏ), khác mực in đen;
- `garbled`: ký hiệu lạ, hoặc số lẫn chữ cái trông giống số ("45D.DDD.DDD");
- `shape`: khung cao bất thường so với chữ in của trang và của dòng;
- `margin`: ngoài cột chữ chính, hoặc tách khỏi phần trước của dòng bởi khoảng trống lớn ở nửa phải.
Dải chấm chấm/gạch dưới in sẵn là trung tính. Dấu hiệu mạnh (ink, garbled, margin, hoặc tin cậy thấp kèm chữ cao)
tự lập vùng; dấu hiệu yếu cần `min_tu_yeu` từ liền nhau. Vùng không vắt qua dòng.

Module này không ghi log chữ OCR; `Vung.chu_ocr` chỉ để hiện cạnh ảnh cắt cho người dùng đối chiếu.
"""
from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Optional, Sequence

Box = tuple[float, float, float, float]  # x0, y0, x1, y1 (toạ độ ảnh, y hướng xuống)


@dataclass(frozen=True)
class NguongVung:
    """Ngưỡng phát hiện vùng; mặc định = P-030 detection.json (đo trên 24 ảnh, tesseract.js `vie`)."""

    nguong_tin_cay: float = 0.6        # LOW_CONFIDENCE
    ty_le_muc_mau: float = 0.08        # COLORED_INK_RATIO
    ty_le_cao: float = 1.6             # TALL_RATIO (so trung vị cả trang)
    ty_le_cao_dong: float = 1.3        # TALL_LINE_RATIO (so trung vị cùng dòng)
    ngoai_cot: float = 1.0             # MARGIN_OUTSIDE_RATIO (bội chiều cao chữ)
    khoang_le: float = 4.0             # MARGIN_GAP_RATIO
    noi_toi_da: int = 3                # BRIDGE_MAX_CHARS
    min_tu_yeu: int = 2                # MIN_WEAK_WORDS
    min_ky_tu: int = 2                 # MIN_REGION_CHARS


@dataclass
class Tu:
    """Một từ OCR. `conf` 0–1 (None nếu engine không cho)."""

    text: str
    box: Box
    conf: Optional[float] = None
    colored: bool = False


@dataclass
class Run:
    start: int
    end: int
    box: Box
    conf: Optional[float]
    colored: bool = False


@dataclass
class TrangOCR:
    dong: list[list[Tu]]   # các dòng, mỗi dòng là các từ theo thứ tự đọc
    rong: float            # bề rộng trang (cùng đơn vị với box)
    cao: float


@dataclass
class Vung:
    id: int
    start: int             # offset trong văn bản ghép các trang (dòng nối bằng "\n", trang nối bằng "\n")
    end: int
    trang: int             # từ 0
    box: Box
    loai: str              # fill | margin
    ly_do: list[str]
    chu_ocr: str = field(default="", repr=False)
    trang_thai: str = "chua_xac_nhan"


def clean_line(line: str) -> str:
    """NFC, gộp khoảng trắng, bỏ ký tự điều khiển/định dạng vô hình (như P-030 `clean_line`)."""
    collapsed = " ".join(unicodedata.normalize("NFC", line).split())
    return "".join(ch for ch in collapsed if unicodedata.category(ch) not in {"Cc", "Cf"})


def runs_tu_dong(line: str, words: Sequence[Tu]) -> list[Run]:
    """Vị trí từng từ trên dòng đã làm sạch (như P-030 `runsFromOcrWords`); từ không tìm thấy thì bỏ."""
    runs: list[Run] = []
    cursor = 0
    for w in words:
        token = clean_line(w.text)
        if not token:
            continue
        at = line.find(token, cursor)
        if at == -1:
            continue
        conf = None if w.conf is None or not math.isfinite(w.conf) else max(0.0, min(1.0, w.conf))
        runs.append(Run(at, at + len(token), w.box, conf, w.colored))
        cursor = at + len(token)
    return runs


def ty_le_muc_mau(rgb, box: Box) -> float:
    """Tỉ lệ điểm ảnh tối trong box có màu rõ (như P-030 `coloredInkRatio`). `rgb`: mảng numpy H×W×3 uint8."""
    import numpy as np

    h, w = rgb.shape[:2]
    x0, y0 = max(0, math.floor(box[0])), max(0, math.floor(box[1]))
    x1, y1 = min(w, math.ceil(box[2])), min(h, math.ceil(box[3]))
    if x1 <= x0 or y1 <= y0:
        return 0.0
    crop = rgb[y0:y1, x0:x1, :3].astype(np.int16)
    mx, mn = crop.max(axis=2), crop.min(axis=2)
    ink = ~((mx > 200) & (mn > 200))
    n = int(ink.sum())
    return 0.0 if n == 0 else float(((mx - mn > 60) & ink).sum()) / n


# ---- Dấu hiệu trên từng từ ----

_VI_LOWER = "aàáảãạăằắẳẵặâầấẩẫậbcdđeèéẻẽẹêềếểễệghiìíỉĩịklmnoòóỏõọôồốổỗộơờớởỡợpqrstuùúủũụưừứửữựvxyỳýỷỹỵfjwz"
LETTERS = frozenset(_VI_LOWER + _VI_LOWER.upper())
PUNCTUATION = frozenset("0123456789.,;:!?%()'\"“”‘’-–—/&+=*°§№#…[]_@$•·")
DIGIT_LOOKALIKE = frozenset("DOoQlIiSsBZzgqGT")
_SPLIT = re.compile(r"[/\-–]")
_BLANK_LEADER = re.compile(r"^[._…·\-–—]+$")


def _alnum(c: str) -> bool:
    return unicodedata.category(c)[0] in "LN"


def looks_garbled(token: str) -> bool:
    """Ký tự ngoài bảng chữ tiếng Việt và dấu câu thường gặp, hoặc cụm có chữ số mà chữ cái đi kèm đều trông giống số
    và đứng sát chữ số ("45D.DDD.DDD", "2O26"). Số hiệu như "12/2026/HĐDV" không tính."""
    if any(c not in LETTERS and c not in PUNCTUATION for c in token):
        return True
    for part in _SPLIT.split(token):
        if not any(c.isdigit() for c in part):
            continue
        letters = [c for c in part if c in LETTERS]
        if not letters or not all(c in DIGIT_LOOKALIKE for c in letters):
            continue
        for i, c in enumerate(part):
            if c not in DIGIT_LOOKALIKE:
                continue
            near = [part[j] for j in (i - 1, i + 1) if 0 <= j < len(part)]
            if any(n.isdigit() or n in ".," for n in near):
                return True
    return False


def is_leader(token: str) -> bool:
    """Dải chấm chấm/gạch dưới in sẵn đánh dấu chỗ điền: trung tính."""
    return len(token) >= 2 and not any(_alnum(c) for c in token)


def _height(box: Box) -> float:
    return box[3] - box[1]


def _median(values: Sequence[float]) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    mid = len(s) // 2
    return s[mid] if len(s) % 2 else (s[mid - 1] + s[mid]) / 2


def _quantile(values: Sequence[float], q: float) -> float:
    s = sorted(values)
    return s[min(len(s) - 1, math.floor(q * len(s)))]


def _column(runs: Sequence[Sequence[Run]]) -> Optional[tuple[float, float]]:
    long = [ln for ln in runs if len(ln) >= 3]
    if len(long) < 3:
        return None
    return _quantile([ln[0].box[0] for ln in long], 0.5), _quantile([ln[-1].box[2] for ln in long], 0.9)


def _line_reasons(line: str, runs: Sequence[Run], page_median: float, width: float,
                  column: Optional[tuple[float, float]], ng: NguongVung) -> list[list[str]]:
    line_median = _median([_height(r.box) for r in runs])
    margin_from = math.inf
    for i in range(1, len(runs)):
        gap = runs[i].box[0] - runs[i - 1].box[2]
        if runs[i].box[0] > width / 2 and gap > ng.khoang_le * page_median:
            margin_from = i
            break
    outside = ng.ngoai_cot * page_median
    out: list[list[str]] = []
    for i, run in enumerate(runs):
        reasons: list[str] = []
        token = line[run.start:run.end]
        if is_leader(token):
            out.append(reasons)
            continue
        if run.conf is not None and run.conf < ng.nguong_tin_cay:
            reasons.append("low_confidence")
        if run.colored:
            reasons.append("ink")
        if looks_garbled(token):
            reasons.append("garbled")
        h = _height(run.box)
        if page_median > 0 and h > ng.ty_le_cao * page_median and h > ng.ty_le_cao_dong * line_median:
            reasons.append("shape")
        off_col = column is not None and (run.box[2] <= column[0] - outside or run.box[0] >= column[1] + outside)
        if off_col or i >= margin_from:
            reasons.append("margin")
        out.append(reasons)
    return out


def _strong(reasons: Sequence[str]) -> bool:
    return ("ink" in reasons or "garbled" in reasons or "margin" in reasons
            or ("low_confidence" in reasons and "shape" in reasons))


def _union(a: Box, b: Box) -> Box:
    return min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])


def page_lines(page: TrangOCR) -> tuple[list[str], list[list[Run]]]:
    """Dòng đã làm sạch (bỏ dòng rỗng) và run của từng dòng."""
    lines, runs = [], []
    for words in page.dong:
        text = clean_line(" ".join(w.text for w in words))
        if not text:
            continue
        lines.append(text)
        runs.append(runs_tu_dong(text, words))
    return lines, runs


def detect(pages: Sequence[TrangOCR], ng: NguongVung = NguongVung()) -> tuple[str, list[Vung]]:
    """→ (văn bản ghép, các vùng cần xác nhận). Như P-030 `detectHandwriting` với mọi trang là trang OCR."""
    regions: list[Vung] = []
    all_lines: list[str] = []
    offset = 0
    for pi, page in enumerate(pages):
        lines, runs = page_lines(page)
        page_median = _median([_height(r.box) for ln in runs for r in ln])
        column = _column(runs)
        for line, lr in zip(lines, runs):
            reasons = _line_reasons(line, lr, page_median, page.rong, column, ng)
            groups: list[list[int]] = []
            for i in range(len(lr)):
                if not reasons[i]:
                    continue
                last = groups[-1] if groups else None
                between = [r for r in lr[last[-1] + 1:i] if not is_leader(line[r.start:r.end])] if last else []
                if last and len(between) <= 1 and all(r.end - r.start <= ng.noi_toi_da for r in between):
                    last.append(i)
                else:
                    groups.append([i])
            on_fill_line = any(is_leader(line[r.start:r.end]) for r in lr)
            for g in groups:
                if not any(_strong(reasons[i]) for i in g) and len(g) < ng.min_tu_yeu:
                    continue
                first, last_run = lr[g[0]], lr[g[-1]]
                chars = sum(1 for c in line[first.start:last_run.end] if _alnum(c))
                if chars < (1 if on_fill_line else ng.min_ky_tu):
                    continue
                box = lr[g[0]].box
                for i in g[1:]:
                    box = _union(box, lr[i].box)
                why = list(dict.fromkeys(x for i in g for x in reasons[i]))
                regions.append(Vung(len(regions) + 1, offset + first.start, offset + last_run.end, pi, box,
                                    "margin" if "margin" in why else "fill", why))
            offset += len(line) + 1
        all_lines.extend(lines)
    text = "\n".join(all_lines)
    for r in regions:
        r.chu_ocr = text[r.start:r.end]
    return text, regions
