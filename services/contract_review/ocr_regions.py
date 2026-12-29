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
import threading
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
    # Mực màu (bút bi xanh/đỏ), bước 4b mục 6: tách khỏi ảnh TRƯỚC khi OCR chữ in. Chữ tay làm Tesseract phân đoạn sai
    # (bỏ cả dòng nhãn in, gộp nét tay thành từ rác có khung rất lớn che mực bên dưới). Phân loại theo cụm mực liền
    # (không theo điểm ảnh): ảnh chụp điện thoại làm màu xanh nhạt, chỉ trung bình cả nét mới tách được khỏi chữ in.
    tach_mau: bool = True
    mau_lech: float = 12.0             # cụm "màu": độ lệch xanh (hoặc đỏ) trung bình so với nền giấy cục bộ ≥ giá trị này
    mau_px_min: int = 15               # cụm mực màu nhỏ hơn: nhiễu
    can_bang: bool = True              # chia ảnh OCR cho nền giấy cục bộ (ảnh chụp nền xám → nền trắng)
    phu_thu_lai: float = 0.8           # OCR phủ < ngần này phần mực in → đọc thêm ảnh chưa cân bằng nền, chỉ lấy khi số
    hon_han: float = 1.1               # từ tin cậy nhiều hơn ≥ ngần này lần (để không trang nào kém cách cũ)
    tu_tren_mau: float = 0.4           # từ OCR (trên ảnh đã gỡ mực màu) có ≥ ngần này diện tích khung nằm trên chỗ đã
    tu_tren_mau_conf: float = 0.8      # tô nền và tin cậy < tu_tren_mau_conf → bỏ: Tesseract đọc quầng mực sót thành
                                       # ký tự rác, lập thành dòng riêng (đo P-030: 97 từ như vậy, không từ nào ≥ 0,8)
    mau_nhom_px: int = 600             # cụm màu chỉ được tách khi cả nhóm mực màu quanh nó (gom trong bán kính
    mau_nhom_r: int = 5                # mau_nhom_r × 4 px) có ≥ mau_nhom_px điểm: chữ in lẻ bị viền màu khi scan
                                       # ("n", "1", dấu chấm) đứng một mình, nét chữ tay đi thành chuỗi


@dataclass
class Tu:
    """Một từ OCR. `conf` 0–1 (None nếu engine không cho)."""

    text: str
    box: Box
    conf: Optional[float] = None
    colored: bool = False
    gach: bool = False             # có nét gạch xoá
    nguon: str = "ocr"             # ocr | muc (cụm mực OCR không đọc ra, text = CHO_TRONG)
    cham: bool = False             # điểm ảnh trong khung là dải chấm in sẵn (OCR đọc thành ký tự rác)
    dong_tay: Optional[int] = None # từ `muc`: dòng viết tay trong `TrangOCR.muc` (một giá trị trên một dòng)
    chu_in: bool = False           # không có nét bút trong khung: chữ in, đọc kém cũng không thành vùng


@dataclass
class Run:
    start: int
    end: int
    box: Box
    conf: Optional[float]
    colored: bool = False
    gach: bool = False
    nguon: str = "ocr"
    cham: bool = False
    dong_tay: Optional[int] = None
    chu_in: bool = False


@dataclass
class TrangOCR:
    dong: list[list[Tu]]   # các dòng, mỗi dòng là các từ theo thứ tự đọc
    rong: float            # bề rộng trang (cùng đơn vị với box)
    cao: float
    muc: object = field(default=None, repr=False)    # dong_viet_tay.TrangMuc: để cắt ảnh từng dòng, bỏ ngay sau khi cắt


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
    dong_tay: Optional[int] = None
    nhan: str = field(default="", repr=False)        # nhãn in cùng dòng, đứng trước vùng ("Mã số thuế")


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
        runs.append(Run(at, at + len(token), w.box, conf, w.colored, w.gach, w.nguon, w.cham, w.dong_tay, w.chu_in))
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
        if is_leader(token) or run.cham or run.chu_in:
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


_SO_CHU_THICH = re.compile(r"\s*[(\[{®°]?\s*\d{0,2}\s*[)\]}]\s*$")


def nhan_in(line: str, runs: Sequence[Run], i: int) -> str:
    """Nhãn in ngay trước vùng trên cùng dòng: "Mã số thuế: (3) ....." → "Mã số thuế". Đọc kém thì để trống."""
    tu: list[str] = []
    confs: list[float] = []
    for k in range(i - 1, -1, -1):
        r = runs[k]
        t = line[r.start:r.end]
        if r.nguon != "ocr" or r.colored:
            break
        if is_leader(t) or r.cham or not any(_alnum(c) for c in t):
            if tu:
                break
            continue
        ben = re.fullmatch(r"[A-D]\W*", t) and k and line[runs[k - 1].start:runs[k - 1].end].lower() == "bên"
        if not tu and sum(c.isalpha() for c in t) < 2 and not ben:
            continue                               # số chú thích, dải chấm đọc hỏng sát vùng
        tu.insert(0, t)
        confs.append(r.conf or 0.0)
    s = _SO_CHU_THICH.sub("", re.sub(r"[._…]{3,}.*$", "", " ".join(tu))).strip(" .,:;–-")
    s = re.sub(r"^\d{1,2}(?:\s*[.,-]\s*\d{0,2}){1,3}\s+(?=\D)", "", s)       # "2.1. Giá trị…" → "Giá trị…"
    if not confs or sum(confs) / len(confs) < 0.6 or sum(c.isalpha() for c in s) < 2:
        return ""
    return s if len(s) <= 90 else "…" + s[-88:].split(" ", 1)[-1]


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
                between = [r for r in lr[last[-1] + 1:i] if not (is_leader(line[r.start:r.end]) or r.cham)] if last else []
                # Mỗi dòng viết tay đã tách theo điểm ảnh là một giá trị: đứng riêng một vùng, không kéo theo chữ in.
                if last and (lr[i].dong_tay is not None or lr[last[-1]].dong_tay is not None):
                    groups.append([i])
                elif last and len(between) <= 1 and all(r.end - r.start <= ng.noi_toi_da for r in between):
                    last.append(i)
                else:
                    groups.append([i])
            on_fill_line = any(is_leader(line[r.start:r.end]) or r.cham for r in lr)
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
                regions.append(Vung(len(regions) + 1, offset + first.start, offset + last_run.end, pi, box, loai, why,
                                    dong_tay=first.dong_tay, nhan=nhan_in(line, lr, g[0])))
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


def nen_giay(rgb):
    """Màu nền giấy cục bộ (H×W×3 uint8), cùng cách ước lượng với `mat_na_muc` cho từng kênh. Tô nét mực màu bằng màu
    này (không tô trắng): ảnh chụp có nền xám, nét trắng tinh làm Tesseract nhị phân hoá sai cả trang (đo trên P-030
    trang 05 ảnh chụp: còn 2 từ OCR thay vì 154)."""
    import numpy as np
    from scipy import ndimage

    H, W = rgb.shape[:2]
    out = np.empty((H, W, 3), dtype=np.uint8)
    for c in range(3):
        small = rgb[::4, ::4, c].astype(np.float32)
        bg = ndimage.uniform_filter(ndimage.maximum_filter(small, size=9), size=9)
        out[:, :, c] = np.clip(np.repeat(np.repeat(bg, 4, axis=0), 4, axis=1)[:H, :W], 0, 255).astype(np.uint8)
    return out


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


def _lech_cum(rgb, ink, lab, n: int):
    """Độ lệch xanh hoặc đỏ trung bình của từng cụm mực so với nền giấy cục bộ (chỉ số = nhãn, 0 = nền)."""
    import numpy as np
    from scipy import ndimage

    out = np.zeros(n + 1, dtype=np.float32)
    if n == 0:
        return out
    f = rgb[:, :, :3].astype(np.float32)
    H, W = ink.shape
    idx = np.arange(1, n + 1)
    out[1:] = -999
    for a, b, c in ((2, 0, 1), (0, 1, 2)):         # xanh, đỏ
        kenh = f[..., a] - (f[..., b] + f[..., c]) / 2
        nen = np.where(ink, np.nan, kenh)[::8, ::8]
        giua = np.nanmedian(nen) if np.isfinite(nen).any() else 0.0
        nen = ndimage.uniform_filter(np.where(np.isnan(nen), giua, nen), size=15)
        nen = np.repeat(np.repeat(nen, 8, axis=0), 8, axis=1)[:H, :W]
        out[1:] = np.maximum(out[1:], ndimage.mean(kenh - nen, lab, idx))
    out[0] = 0
    return out


def mat_na_mau(rgb, ink, ng: NguongVung = NguongVung(), cum=None):
    """Mặt nạ mực màu (bool H×W): cụm mực liền (theo `ink`) có độ lệch xanh hoặc đỏ TRUNG BÌNH so với nền giấy cục bộ
    ≥ `mau_lech`. Trừ nền để khử ám màu ảnh chụp; trung bình cả cụm vì từng điểm ảnh của mực xanh trên ảnh chụp lẫn
    với chữ in đen (đo trên P-030: điểm ảnh chồng nhau, cụm tách được)."""
    import numpy as np
    from scipy import ndimage

    H, W = ink.shape
    out = np.zeros_like(ink)
    if cum is None:
        lab, n = ndimage.label(ink, structure=np.ones((3, 3), dtype=bool))
        cum = lab, n, _lech_cum(rgb, ink, lab, n)
    lab, n, lech = cum
    if n == 0:
        return out
    idx = np.arange(1, n + 1)
    lon = ndimage.sum_labels(ink, lab, idx) >= ng.mau_px_min
    mau = lon & (lech[1:] >= ng.mau_lech)
    if not mau.any():
        return out
    out = np.isin(lab, idx[mau])
    # Nhóm cụm màu gần nhau (làm ở 1/4 độ phân giải cho nhanh), bỏ nhóm quá ít mực.
    nho = out[: H // 4 * 4, : W // 4 * 4].reshape(H // 4, 4, W // 4, 4).any(axis=(1, 3))
    nhom, k = ndimage.label(ndimage.binary_dilation(nho, iterations=ng.mau_nhom_r), structure=np.ones((3, 3), bool))
    if k == 0:
        return out
    nhan = np.zeros((H, W), dtype=np.int32)
    nhan[: H // 4 * 4, : W // 4 * 4] = np.repeat(np.repeat(nhom, 4, axis=0), 4, axis=1)
    px = ndimage.sum_labels(out, nhan, index=np.arange(1, k + 1))
    return out & np.isin(nhan, 1 + np.flatnonzero(px >= ng.mau_nhom_px))


def _gom_cum(left, h: float, ng: NguongVung, px_min: float, rong_min: float) -> list[Box]:
    """Cụm điểm `left` → khung, gộp cụm cùng dòng gần nhau; bỏ cụm chạm mép ảnh, quá thấp/cao/rộng, quá ít mực."""
    import numpy as np
    from scipy import ndimage

    H, W = left.shape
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
        if y0 == 0 or y1 >= H or x0 == 0 or x1 >= W:   # nền ngoài tờ giấy, bóng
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
    return [(b[0], b[1], b[2], b[3]) for b in cum if b[4] >= px_min * h * h and b[2] - b[0] >= rong_min * h]


def _xoa_khung_tu(mask, dong: Sequence[Sequence[Tu]], h: float, ng: NguongVung):
    left = mask.copy()
    pad = ng.che_tu * h
    for ln in dong:
        for w in ln:
            x0, y0, x1, y1 = w.box
            left[max(0, int(y0 - pad)):int(math.ceil(y1 + pad)), max(0, int(x0 - pad)):int(math.ceil(x1 + pad))] = False
    return left


def _h_chu_in(dong: Sequence[Sequence[Tu]]) -> float:
    return _median([_height(w.box) for ln in dong for w in ln if w.nguon == "ocr"])


def vung_muc_chua_doc(ink, dong: Sequence[Sequence[Tu]], ng: NguongVung = NguongVung()) -> list[Box]:
    """Cụm mực không nằm trong khung từ OCR nào, gom theo dòng → khung vùng `khong_doc_duoc`."""
    h = _h_chu_in(dong)
    if h <= 0:
        return []
    return _gom_cum(_xoa_khung_tu(ink, dong, h, ng), h, ng, ng.vung_muc_min, 1.0)


def la_dai_cham(ink, box: Box, h: float) -> bool:
    """Điểm ảnh trong khung từ là dải chấm/gạch in sẵn: ≥ 3 cụm mực, ≥ 90% điểm mực thuộc cụm thấp (≤ 0,35h). Tesseract
    hay đọc dải chấm thành ký tự rác ("°e°s°e", "4999929…") nên `is_leader` theo chữ không nhận ra."""
    import numpy as np
    from scipy import ndimage

    x0, y0, x1, y1 = (int(round(v)) for v in box)
    if h <= 0 or x1 - x0 < 2 * h:
        return False
    # Đo chiều cao cụm trên vùng nới thêm h trên/dưới: khung từ của Tesseract có khi chỉ ôm phần chân nét chữ tay,
    # cắt trong khung thì nét tay cũng thành mẩu thấp như chấm.
    ty0 = max(0, y0 - int(h))
    crop = ink[ty0:y1 + int(h), max(0, x0):x1]
    lab, n = ndimage.label(crop, structure=np.ones((3, 3), dtype=bool))
    trong = np.zeros(crop.shape[0], dtype=bool)
    trong[max(0, y0) - ty0:y1 - ty0] = True
    tong = thap = dem = 0
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        if sl is None:
            continue
        cum = lab[sl] == i
        px = int(cum[trong[sl[0]]].sum())          # điểm mực của cụm nằm trong khung từ
        if px == 0:
            continue
        tong += px
        dem += 1
        if sl[0].stop - sl[0].start <= 0.35 * h:
            thap += px
    return dem >= 3 and tong > 0 and thap >= 0.9 * tong


def _bo_tu_tren_mau(dong: Sequence[Sequence[Tu]], mau, nguong: float, conf_max: float = 1.01) -> list[list[Tu]]:
    out = []
    for ln in dong:
        giu = []
        for w in ln:
            x0, y0, x1, y1 = (max(0, int(round(v))) for v in w.box)
            o = mau[y0:y1, x0:x1]
            if o.size == 0 or o.mean() < nguong or (w.conf is not None and w.conf >= conf_max):
                giu.append(w)
        if giu:
            out.append(giu)
    return out


def ty_le_phu(in_den, dong: Sequence[Sequence[Tu]]) -> float:
    """Phần điểm mực in (`in_den`) nằm trong khung từ OCR: OCR bỏ sót cả dòng thì tỉ lệ này tụt."""
    import numpy as np

    tong = int(in_den.sum())
    if tong == 0:
        return 1.0
    m = np.zeros(in_den.shape, dtype=bool)
    for ln in dong:
        for w in ln:
            x0, y0, x1, y1 = (max(0, int(round(v))) for v in w.box)
            m[y0:y1, x0:x1] = True
    return int((in_den & m).sum()) / tong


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
            # Chữ tay hay viết cao hơn dòng chấm chấm: tâm vùng có thể ngoài dòng nhãn mà vẫn chồng phần lớn dòng đó.
            if (ly0 <= cy <= ly1 or ov >= 0.5 * min(ly1 - ly0, b[3] - b[1])) and ov > best_ov:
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


PDFIUM_KHOA = threading.Lock()         # pdfium không an toàn đa luồng: hai yêu cầu cùng mở PDF có thể làm sập tiến trình


def anh_tu_pdf(data: bytes, rong: int = RONG_ANH) -> list:
    """PDF → ảnh RGB từng trang, bề rộng `rong` px."""
    import pypdfium2 as pdfium

    with PDFIUM_KHOA:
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

    from PIL import Image
    from scipy import ndimage

    from services.contract_review import dong_viet_tay as D

    rgb = np.asarray(img.convert("RGB"))
    x0, y0, x1, y1 = D.khung_anh(rgb)              # ảnh chụp đặt trong trang có viền trắng: chỉ xét phần ảnh
    ink = np.zeros(rgb.shape[:2], dtype=bool)
    ngoai = np.zeros(rgb.shape[:2], dtype=bool)
    ngoai[y0:y1, x0:x1] = D.ngoai_giay(rgb[y0:y1, x0:x1])
    ink[y0:y1, x0:x1] = mat_na_muc(rgb[y0:y1, x0:x1], ng) & ~ngoai[y0:y1, x0:x1]
    lech = np.zeros(1)
    lab, n = ndimage.label(ink, structure=np.ones((3, 3), dtype=bool))
    mau = None
    if ng.tach_mau:
        lech = _lech_cum(rgb, ink, lab, n)
        mau = mat_na_mau(rgb, ink, ng, (lab, n, lech))
    # Ảnh cho Tesseract: tô mực bút bằng nền giấy, rồi chia cho nền để ảnh chụp nền xám thành chữ đen trên giấy trắng.
    # Chỉ ảnh OCR đổi; mặt nạ mực, toạ độ và ảnh cắt vẫn từ ảnh gốc.
    nen = nen_giay(rgb) if (x0, y0, x1, y1) == (0, 0, img.width, img.height) else _nen_trong_khung(rgb, (x0, y0, x1, y1))
    sach = rgb
    if mau is not None and mau.any():
        mau = ndimage.binary_dilation(mau, iterations=2)
        sach = rgb.copy()
        sach[mau] = nen[mau]
    doc = ocr or ocr_tesseract
    in_den = ink if mau is None else ink & ~mau

    def loc(ds):
        return _bo_tu_tren_mau(ds, mau, ng.tu_tren_mau, ng.tu_tren_mau_conf) if mau is not None and mau.any() else ds

    dong = loc(doc(can_bang_nen(sach, nen) if ng.can_bang else Image.fromarray(sach)))
    if ng.can_bang and ty_le_phu(in_den, dong) < ng.phu_thu_lai:
        # Còn sót nhiều chữ in: đọc thêm ảnh chưa cân bằng, chỉ lấy khi được nhiều từ tin cậy hơn hẳn.
        khac = loc(doc(Image.fromarray(sach)))
        if _tu_tin_cay(khac, ng) >= ng.hon_han * max(1, _tu_tin_cay(dong, ng)):
            dong = khac
    h = _h_chu_in(dong)
    dong = _bo_tu_ngoai_giay(dong, ngoai, h)
    for ln in dong:
        for w in ln:
            w.colored = ty_le_muc_mau(rgb, w.box) >= ng.ty_le_muc_mau
            w.gach = ng.bat_gach and not is_leader(clean_line(w.text)) and co_gach(ink, w.box, ng)
            # Xét trên toàn bộ mực: trên ảnh đã gỡ mực màu, phần sót của nét tay chỉ còn mẩu thấp, giống dải chấm.
            w.cham = ng.tach_mau and not w.colored and la_dai_cham(ink, w.box, h)
    if not ng.tach_mau:
        return TrangOCR(chen_vung_muc(dong, vung_muc_chua_doc(in_den, dong, ng)), img.width, img.height)
    if h <= 0:                                     # OCR không ra chữ nào: vẫn tách được nét bút, cỡ chữ lấy từ chính nét
        h = _h_theo_muc(lab, n)
    khung = _khung_cum(lab, n)
    px = np.bincount(lab.ravel(), minlength=n + 1)
    px[0] = 0
    mau_cum = np.zeros(n + 1, dtype=bool)
    if mau is not None and mau.any():
        mau_cum[np.unique(lab[mau & ink])] = True
        mau_cum &= lech >= ng.mau_lech
    muc = D.phan_tich(lab, khung, px, np.maximum(lech, 0), mau_cum, dong, h)
    muc.rgb, muc.nen = rgb, nen
    # Từ OCR đè lên nét bút là chữ rác: nét đã có vùng riêng. Từ còn lại không chứa nét bút là chữ in.
    dong = _bo_tu_tren_but(dong, muc.but, ink & ~np.isin(lab, sorted(muc.cham)))
    co_but = any(not d.den for d in muc.dong)
    for ln in dong:
        for w in ln:
            # Từ có màu rõ mà không thuộc nét bút nào đã tách (số nhỏ đứng một mình): vẫn phải hỏi người dùng.
            w.chu_in = not any(_alnum(c) for c in w.text) or not w.colored and D.la_tu_in(muc, w.box, co_but)
    dong = D.bo_rac(D.chen(dong, muc), muc)
    return TrangOCR(dong, img.width, img.height, muc)


def _bo_tu_ngoai_giay(dong: Sequence[Sequence[Tu]], ngoai, h: float) -> list[list[Tu]]:
    """Mảng tối ngoài tờ giấy (góc bàn) hay bị Tesseract đọc thành một "từ" to, tin cậy thấp: bỏ."""
    def rac(w: Tu) -> bool:
        x0, y0, x1, y1 = (int(v) for v in w.box)
        o = ngoai[max(0, y0):y1, max(0, x0):x1]
        return (w.conf or 0) < 0.6 and y1 - y0 > 2.5 * h > 0 and o.size > 0 and float(o.mean()) >= 0.05

    return [ln for ln in ([w for w in ln if not rac(w)] for ln in dong) if ln]


def _tu_tin_cay(dong: Sequence[Sequence[Tu]], ng: NguongVung) -> int:
    return sum(1 for ln in dong for w in ln if (w.conf or 0) >= ng.nguong_tin_cay)


def can_bang_nen(rgb, nen):
    """Chia ảnh cho nền giấy cục bộ → nền trắng, chữ đen. Tesseract nhị phân hoá cả trang bằng một ngưỡng: ảnh nền xám đặt
    trên trang A4 viền trắng làm cả tờ giấy thành đen (0 từ). Đo trên 26 trang: luôn cân bằng cho nhãn in đọc được nhiều hơn
    chỉ thử lại khi đọc quá ít (03-thiet-ke.md mục 9)."""
    import numpy as np
    from PIL import Image

    return Image.fromarray(np.clip(rgb.astype(np.float32) * 255 / np.maximum(nen.astype(np.float32), 1), 0, 255).astype(np.uint8))


def _nen_trong_khung(rgb, k):
    import numpy as np

    x0, y0, x1, y1 = k
    out = np.maximum(rgb, 1).copy()
    out[y0:y1, x0:x1] = nen_giay(rgb[y0:y1, x0:x1])
    return out


def _khung_cum(lab, n: int):
    import numpy as np
    from scipy import ndimage

    out = np.zeros((n + 1, 4), dtype=np.int64)
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        if sl is not None:
            out[i] = sl[1].start, sl[0].start, sl[1].stop, sl[0].stop
    return out


def _h_theo_muc(lab, n: int) -> float:
    import numpy as np

    k = _khung_cum(lab, n)
    cao = (k[:, 3] - k[:, 1])[1:]
    cao = cao[(cao >= 12) & (cao <= 200)]
    return float(np.median(cao)) if cao.size >= 5 else 40.0


def _bo_tu_tren_but(dong: Sequence[Sequence[Tu]], but, ink) -> list[list[Tu]]:
    """Bỏ từ rác: mực trong khung (`ink` không kể chấm in của chỗ điền) phần lớn là nét bút, hoặc không có mực nào ngoài
    chấm in. Để lại thì mẩu số đọc từ vết bút còn sót vào thẳng văn bản như chữ in, chưa ai xác nhận."""
    out = []
    for ln in dong:
        giu = []
        for w in ln:
            x0, y0, x1, y1 = (max(0, int(round(v))) for v in w.box)
            m = int(ink[y0:y1, x0:x1].sum())
            if not any(_alnum(c) for c in w.text) or m and int(but[y0:y1, x0:x1].sum()) < 0.5 * m:
                giu.append(w)
        if giu:
            out.append(giu)
    return out


def thong_ke(pages: Sequence[TrangOCR], ng: NguongVung = NguongVung()) -> dict:
    """Số liệu cho log (không có chữ): số trang, số từ, tỉ lệ từ tin cậy thấp, số cụm mực chưa đọc."""
    words = [w for p in pages for ln in p.dong for w in ln]
    ocr = [w for w in words if w.nguon == "ocr"]
    low = sum(1 for w in ocr if w.conf is not None and w.conf < ng.nguong_tin_cay)
    return {"trang": len(pages), "tu": len(ocr), "ty_le_tin_cay_thap": round(low / len(ocr), 3) if ocr else None,
            "muc_chua_doc": len(words) - len(ocr)}
