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
Thêm ở bản server (có điểm ảnh của trang):
- `gach_xoa`: nét ngang liền dài gần bằng bề rộng từ (chữ bị gạch, mục 9). MẶC ĐỊNH TẮT (`bat_gach`): đo ở 4b mục 2b,
  chỉ ~8/20 ô sửa tay đạt ngưỡng (Tesseract gộp/đọc hỏng số bị gạch nên khung từ lệch nét gạch) trong khi báo nhầm tăng
  mạnh; các dấu hiệu khác đã bắt 20/22 ô sửa tay;
- `khong_doc_duoc`: cụm mực không nằm trong khung chữ nào OCR trả về. Tesseract hay bỏ hẳn dòng gần như toàn chữ tay
  (bước 4b mục 2a: ~1/4 ô); cụm đó được chèn vào văn bản thành `CHO_TRONG` ở đúng dòng, để không mất lặng lẽ.
Dải chấm chấm/gạch dưới in sẵn là trung tính. Dấu hiệu mạnh (ink, garbled, margin, gach_xoa, khong_doc_duoc, hoặc
tin cậy thấp kèm chữ cao) tự lập vùng; dấu hiệu yếu cần `min_tu_yeu` từ liền nhau. Vùng không vắt qua dòng.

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
    # Điểm ảnh (bản server). Chiều dài tính theo h = trung vị chiều cao từ OCR của trang.
    muc_so_nen: float = 0.72           # điểm mực: tối hơn nền giấy cục bộ × hệ số này
    muc_toi_da: int = 200              # ... và xám < giá trị này
    che_tu: float = 0.15               # nới khung từ OCR (× h) trước khi tìm mực chưa đọc
    cum_cao_min: float = 0.4           # cụm mực: cao ≥ × h (bỏ chấm, gạch dưới in)
    cum_cao_max: float = 4.0           # ... cao ≤ × h (bỏ viền, bóng)
    cum_rong_max: float = 0.5          # ... rộng ≤ × bề rộng trang
    gop_ngang: float = 2.5             # gộp cụm cùng dòng cách nhau ≤ × h
    vung_muc_min: float = 0.6          # vùng mực chưa đọc: số điểm mực ≥ × h²
    bat_gach: bool = False             # tín hiệu gạch xoá (xem docstring: đo không đạt, mặc định tắt)
    gach_phu: float = 0.8              # nét gạch: đoạn mực liền trên một hàng ở giữa khung ≥ tỉ lệ bề rộng từ
    gach_rong_min: float = 1.5         # chỉ xét từ rộng ≥ × chiều cao của nó


@dataclass
class Tu:
    """Một từ OCR. `conf` 0–1 (None nếu engine không cho)."""

    text: str
    box: Box
    conf: Optional[float] = None
    colored: bool = False
    gach: bool = False             # có nét gạch xoá
    nguon: str = "ocr"             # ocr | muc (cụm mực OCR không đọc ra, text = CHO_TRONG)


@dataclass
class Run:
    start: int
    end: int
    box: Box
    conf: Optional[float]
    colored: bool = False
    gach: bool = False
    nguon: str = "ocr"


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
    loai: str              # fill | edit (có gạch xoá) | margin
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
        runs.append(Run(at, at + len(token), w.box, conf, w.colored, w.gach, w.nguon))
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
    long = [ln for ln in ([r for r in line if r.nguon == "ocr"] for line in runs) if len(ln) >= 3]
    if len(long) < 3:
        return None
    return _quantile([ln[0].box[0] for ln in long], 0.5), _quantile([ln[-1].box[2] for ln in long], 0.9)


def _line_reasons(line: str, runs: Sequence[Run], page_median: float, width: float,
                  column: Optional[tuple[float, float]], ng: NguongVung) -> list[list[str]]:
    line_median = _median([_height(r.box) for r in runs if r.nguon == "ocr"])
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
        off_col = column is not None and (run.box[2] <= column[0] - outside or run.box[0] >= column[1] + outside)
        if run.nguon == "muc":
            out.append(["khong_doc_duoc"] + (["margin"] if off_col else []))
            continue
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
        if off_col or i >= margin_from:
            reasons.append("margin")
        if run.gach:
            reasons.append("gach_xoa")
        out.append(reasons)
    return out


def _strong(reasons: Sequence[str]) -> bool:
    return (any(x in reasons for x in ("ink", "garbled", "margin", "gach_xoa", "khong_doc_duoc"))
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
        page_median = _median([_height(r.box) for ln in runs for r in ln if r.nguon == "ocr"])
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
                loai = "margin" if "margin" in why else "edit" if "gach_xoa" in why else "fill"
                regions.append(Vung(len(regions) + 1, offset + first.start, offset + last_run.end, pi, box, loai, why))
            offset += len(line) + 1
        all_lines.extend(lines)
    text = "\n".join(all_lines)
    for r in regions:
        r.chu_ocr = text[r.start:r.end]
    return text, regions


# ======================= Điểm ảnh: mực, gạch xoá, mực chưa đọc =======================

CHO_TRONG = "[không đọc được]"


def mat_na_muc(rgb, ng: NguongVung = NguongVung()):
    """Mặt nạ điểm mực (bool H×W): tối hơn rõ so với nền giấy cục bộ (chịu được bóng đổ ảnh chụp, chữ mặt sau in mờ)."""
    import numpy as np
    from scipy import ndimage

    gray = rgb[:, :, :3].astype(np.float32).mean(axis=2)
    small = gray[::4, ::4]
    bg = ndimage.uniform_filter(ndimage.maximum_filter(small, size=9), size=9)
    bg = np.repeat(np.repeat(bg, 4, axis=0), 4, axis=1)[: gray.shape[0], : gray.shape[1]]
    return (gray < bg * ng.muc_so_nen) & (gray < ng.muc_toi_da)


def co_gach(ink, box: Box, ng: NguongVung = NguongVung()) -> bool:
    """Có một nét ngang liền ở giữa khung dài gần bằng bề rộng (chữ bị gạch). Chữ in có khe giữa các chữ cái nên đoạn
    mực liền ngắn (đo 659 từ in: trung vị 0,30, 99% ≤ 0,78 bề rộng)."""
    import numpy as np

    x0, y0, x1, y1 = (int(round(v)) for v in box)
    h, w = y1 - y0, x1 - x0
    if h <= 2 or w < ng.gach_rong_min * h:
        return False
    crop = ink[max(0, y0):y1, max(0, x0):x1]
    if crop.size == 0:
        return False
    band = crop[int(h * 0.25):int(h * 0.8) + 1]
    if band.shape[0] < 3:
        return False
    # Gộp 3 hàng liền nhau (nét tay không thẳng tuyệt đối), lấy đoạn mực liền dài nhất.
    rows = (band[:-2] | band[1:-1] | band[2:]).astype(np.int8)
    edges = np.diff(np.pad(rows, ((0, 0), (1, 1))), axis=1)
    best = 0
    for e in edges:
        s, t = np.flatnonzero(e == 1), np.flatnonzero(e == -1)
        if s.size:
            best = max(best, int((t - s).max()))
    return best >= ng.gach_phu * w


def vung_muc_chua_doc(ink, dong: Sequence[Sequence[Tu]], ng: NguongVung = NguongVung()) -> list[Box]:
    """Cụm mực không nằm trong khung từ OCR nào, gom theo dòng → khung vùng `khong_doc_duoc`."""
    import numpy as np
    from scipy import ndimage

    hs = [_height(w.box) for ln in dong for w in ln if w.nguon == "ocr"]
    h = _median(hs)
    if h <= 0:
        return []
    H, W = ink.shape
    left = ink.copy()
    pad = ng.che_tu * h
    for ln in dong:
        for w in ln:
            x0, y0, x1, y1 = w.box
            left[max(0, int(y0 - pad)):int(math.ceil(y1 + pad)), max(0, int(x0 - pad)):int(math.ceil(x1 + pad))] = False
    lab, n = ndimage.label(left, structure=np.ones((3, 3), dtype=bool))
    if n == 0:
        return []
    cum: list[list[float]] = []
    sizes = ndimage.sum_labels(left, lab, index=np.arange(1, n + 1))
    for i, sl in enumerate(ndimage.find_objects(lab)):
        if sl is None:
            continue
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        ch, cw = y1 - y0, x1 - x0
        if y0 == 0 or x0 == 0 or y1 >= H or x1 >= W:          # chạm mép ảnh: nền ngoài tờ giấy, bóng
            continue
        if ch < ng.cum_cao_min * h or ch > ng.cum_cao_max * h or cw > ng.cum_rong_max * W:
            continue
        cum.append([x0, y0, x1, y1, float(sizes[i])])
    # Gộp cụm cùng dòng, gần nhau theo chiều ngang (lặp tới khi không gộp thêm).
    changed = True
    while changed:
        changed = False
        cum.sort(key=lambda b: b[0])
        out: list[list[float]] = []
        for b in cum:
            for o in out:
                ov = min(o[3], b[3]) - max(o[1], b[1])
                if ov >= 0.5 * min(o[3] - o[1], b[3] - b[1]) and b[0] - o[2] <= ng.gop_ngang * h and o[0] - b[2] <= ng.gop_ngang * h:
                    o[0], o[1], o[2], o[3], o[4] = min(o[0], b[0]), min(o[1], b[1]), max(o[2], b[2]), max(o[3], b[3]), o[4] + b[4]
                    changed = True
                    break
            else:
                out.append(list(b))
        cum = out
    return [(b[0], b[1], b[2], b[3]) for b in cum if b[4] >= ng.vung_muc_min * h * h and b[2] - b[0] >= h]


def chen_vung_muc(dong: Sequence[Sequence[Tu]], boxes: Sequence[Box]) -> list[list[Tu]]:
    """Chèn mỗi vùng mực chưa đọc thành một từ `CHO_TRONG` vào dòng OCR nó nằm ngang (theo x), hoặc thành dòng mới
    đúng vị trí theo y nếu không ngang dòng nào."""
    lines = [list(ln) for ln in dong if ln]
    for b in sorted(boxes, key=lambda b: (b[1], b[0])):
        cy = (b[1] + b[3]) / 2
        tu = Tu(CHO_TRONG, b, None, nguon="muc")
        best, best_ov = None, 0.0
        for i, ln in enumerate(lines):
            ocr = [w for w in ln if w.nguon == "ocr"] or ln
            ly0, ly1 = min(w.box[1] for w in ocr), max(w.box[3] for w in ocr)
            ov = min(ly1, b[3]) - max(ly0, b[1])
            if ly0 <= cy <= ly1 and ov > best_ov:
                best, best_ov = i, ov
        if best is not None:
            lines[best].append(tu)
            lines[best].sort(key=lambda w: w.box[0])
        else:
            at = sum(1 for ln in lines if (min(w.box[1] for w in ln) + max(w.box[3] for w in ln)) / 2 < cy)
            lines.insert(at, [tu])
    return lines


# ======================= Tesseract (local) =======================

TESSERACT_LANG = "vie"
# tesseract-ocr-vie 1:4.1.0-2 (Debian trixie), đã đo ở bước 4b mục 2a. Sai mã băm → không dùng (không đoán model khác).
VIE_SHA256 = "79df64caf7bcfb2a27df5042ecb6121e196eada34da774956995747636d5bfa1"
RONG_ANH = 2380                   # bề rộng ảnh đưa vào OCR (~288 dpi với A4), đã đo ở 2a
OCR_TIMEOUT = 60


class OCRKhongSanSang(RuntimeError):
    pass


_TESS_OK: Optional[str] = None


def tesseract_san_sang() -> str:
    """Kiểm tesseract + model `vie` đúng mã băm; trả phiên bản. Không có/sai → OCRKhongSanSang."""
    global _TESS_OK
    if _TESS_OK:
        return _TESS_OK
    import hashlib
    import shutil
    import subprocess
    from pathlib import Path

    exe = shutil.which("tesseract")
    if not exe:
        raise OCRKhongSanSang("chưa cài tesseract")
    ver = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=10)
    first = (ver.stdout or ver.stderr).splitlines()[0] if (ver.stdout or ver.stderr) else ""
    if not re.match(r"tesseract 5\.", first):
        raise OCRKhongSanSang(f"cần tesseract 5.x, có: {first or '?'}")
    langs = subprocess.run([exe, "--list-langs"], capture_output=True, text=True, timeout=10).stdout
    m = re.search(r'"([^"]+)"', langs)
    path = Path(m.group(1)) / f"{TESSERACT_LANG}.traineddata" if m else None
    if not path or not path.is_file():
        raise OCRKhongSanSang("thiếu model vie")
    if hashlib.sha256(path.read_bytes()).hexdigest() != VIE_SHA256:
        raise OCRKhongSanSang("model vie sai mã băm")
    _TESS_OK = first
    return first


def ocr_tesseract(img, psm: int = 3) -> list[list[Tu]]:
    """Một ảnh PIL → các dòng từ (chữ, khung, độ tin cậy 0–1). Chạy local, không gọi mạng."""
    import io
    import subprocess

    tesseract_san_sang()
    buf = io.BytesIO()
    img.save(buf, "PNG")
    out = subprocess.run(["tesseract", "stdin", "stdout", "-l", TESSERACT_LANG, "--psm", str(psm), "tsv"],
                         input=buf.getvalue(), capture_output=True, check=True, timeout=OCR_TIMEOUT).stdout
    return parse_tsv(out.decode("utf-8"))


def parse_tsv(tsv: str) -> list[list[Tu]]:
    lines: dict[tuple, list[Tu]] = {}
    for row in tsv.splitlines()[1:]:
        c = row.split("\t")
        if len(c) < 12 or c[0] != "5" or not c[11].strip():
            continue
        x, y, w, h, conf = int(c[6]), int(c[7]), int(c[8]), int(c[9]), float(c[10])
        lines.setdefault((c[1], c[2], c[3], c[4]), []).append(Tu(c[11], (x, y, x + w, y + h), None if conf < 0 else conf / 100))
    return list(lines.values())


def anh_tu_pdf(data: bytes, rong: int = RONG_ANH) -> list:
    """PDF → ảnh RGB từng trang, bề rộng `rong` px."""
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(data)
    try:
        return [pdf[i].render(scale=rong / pdf[i].get_width()).to_pil().convert("RGB") for i in range(len(pdf))]
    finally:
        pdf.close()


def anh_tu_file(data: bytes, rong: int = RONG_ANH):
    """JPG/PNG → ảnh RGB đã xoay theo EXIF, co/giãn về bề rộng `rong` px."""
    import io

    from PIL import Image, ImageOps

    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    if img.width != rong:
        img = img.resize((rong, max(1, round(img.height * rong / img.width))), Image.LANCZOS)
    return img


def phan_tich_anh(img, ng: NguongVung = NguongVung(), ocr=None) -> TrangOCR:
    """Một trang ảnh → TrangOCR: OCR từng từ, gắn màu mực, nét gạch, và chèn vùng mực OCR không đọc ra."""
    import numpy as np

    rgb = np.asarray(img.convert("RGB"))
    dong = (ocr or ocr_tesseract)(img)
    ink = mat_na_muc(rgb, ng)
    for ln in dong:
        for w in ln:
            w.colored = ty_le_muc_mau(rgb, w.box) >= ng.ty_le_muc_mau
            w.gach = ng.bat_gach and not is_leader(clean_line(w.text)) and co_gach(ink, w.box, ng)
    dong = chen_vung_muc(dong, vung_muc_chua_doc(ink, dong, ng))
    return TrangOCR(dong, img.width, img.height)


def thong_ke(pages: Sequence[TrangOCR], ng: NguongVung = NguongVung()) -> dict:
    """Số liệu cho log (không có chữ): số trang, số từ, tỉ lệ từ tin cậy thấp, số cụm mực chưa đọc."""
    words = [w for p in pages for ln in p.dong for w in ln]
    ocr = [w for w in words if w.nguon == "ocr"]
    low = sum(1 for w in ocr if w.conf is not None and w.conf < ng.nguong_tin_cay)
    return {"trang": len(pages), "tu": len(ocr), "ty_le_tin_cay_thap": round(low / len(ocr), 3) if ocr else None,
            "muc_chua_doc": len(words) - len(ocr)}
