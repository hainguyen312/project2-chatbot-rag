"""
Đọc số từ câu trích hợp đồng bằng code (03-thiet-ke.md mục 4: LLM chỉ chỉ ra câu trích; mọi con số do code đọc).

Không đoán: câu trích không có đơn vị/kỳ rõ ràng, hoặc có nhiều giá trị khác nhau → None (engine đưa vào "cần xem lại").
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

_NUM = r"(\d{1,3}(?:[.,]\d{1,4})?)"
# "3%/tháng", "3 % một tháng", "0,1% mỗi ngày", "20%/năm", "1,5%/tháng trên số tiền…"
_PCT_KY = re.compile(_NUM + r"\s*%\s*(?:/|một|mỗi|trên\s+một|trên\s+mỗi|cho\s+mỗi|cho\s+một)?\s*(năm|tháng|ngày)\b",
                     re.IGNORECASE)
_PCT = re.compile(_NUM + r"\s*%")
_DAYS = re.compile(r"(\d{1,4})\s*(ngày làm việc|ngày|tuần|tháng|năm)\b", re.IGNORECASE)
_MONEY = re.compile(r"(\d{1,3}(?:\.\d{3})+|\d+)\s*(?:đồng|đ\b|vnđ|vnd)", re.IGNORECASE)
KY_NAM = {"năm": 1, "tháng": 12, "ngày": 365}


def _f(s: str) -> float:
    return float(s.replace(",", "."))


@dataclass(frozen=True)
class SoDoc:
    gia_tri: float
    nguyen_van: str           # đoạn số đã đọc, vd "3%/tháng"
    quy_doi: str = ""         # "3%/tháng × 12 = 36%/năm"


def phan_tram_nam(trich: str) -> Optional[SoDoc]:
    """Lãi suất quy ra %/năm. Nhiều mức khác nhau trong cùng câu → None."""
    hits = {(m.group(1), m.group(2).lower()) for m in _PCT_KY.finditer(trich or "")}
    if len(hits) != 1:
        return None
    so, ky = hits.pop()
    v = _f(so) * KY_NAM[ky]
    m = next(_PCT_KY.finditer(trich))
    qd = "" if ky == "năm" else f"{so}%/{ky} × {KY_NAM[ky]} = {round(v, 2):g}%/năm"
    return SoDoc(round(v, 4), m.group(0), qd)


def phan_tram(trich: str) -> Optional[SoDoc]:
    """Một mức phần trăm duy nhất (phạt, lương thử việc, lương làm thêm, khấu trừ)."""
    vals = {m.group(1) for m in _PCT.finditer(trich or "")}
    if len(vals) != 1:
        return None
    m = next(_PCT.finditer(trich))
    return SoDoc(_f(m.group(1)), m.group(0))


_KHONG_LAI = re.compile(r"(?<!\w)(?:không|miễn)\s+(?:phải\s+)?(?:(?:tính|có|lấy|trả|chịu|thu)\s+)?(?:tiền\s+)?lãi(?!\w)(?!\s+suất\s+(?:cao|vượt|quá|cố định))", re.IGNORECASE)
_KHONG_LAI_CO_DIEU_KIEN = re.compile(r"%|phần trăm|(?<!\w)(?:đầu|sau đó|sau thời gian|trừ|nếu|chỉ|một phần|khuyến mại|ưu đãi)(?!\w)|\d+\s*(?:tháng|năm|tuần|ngày)(?!\w)", re.IGNORECASE)


def khong_tinh_lai(trich: str) -> bool:
    """Câu ghi rõ không tính lãi, không kèm điều kiện ("3 tháng đầu", "trừ…", "sau đó…") và không nêu mức nào."""
    return _KHONG_LAI.search(trich) is not None and _KHONG_LAI_CO_DIEU_KIEN.search(trich) is None


def so_ngay(trich: str) -> Optional[SoDoc]:
    """Thời gian quy ra ngày (tháng = 30 ngày, ghi rõ quy đổi). Nhiều mức → None."""
    hits = {(m.group(1), m.group(2).lower()) for m in _DAYS.finditer(trich or "")}
    if len(hits) != 1:
        return None
    so, dv = hits.pop()
    he_so = {"ngày": 1, "ngày làm việc": 1, "tuần": 7, "tháng": 30, "năm": 365}[dv]
    m = next(_DAYS.finditer(trich))
    return SoDoc(float(int(so) * he_so), m.group(0), "" if he_so == 1 else f"{int(so)} {dv} ≈ {int(so) * he_so} ngày")


_NGAY = re.compile(r"(\d{1,3})\s*(ngày làm việc|ngày)\b", re.IGNORECASE)


def so_ngay_nghi(trich: str) -> Optional[SoDoc]:
    """Số ngày nghỉ: chỉ đọc đơn vị ngày (câu thường kèm điều kiện "làm đủ 12 tháng"). Nhiều mức ngày → None."""
    vals = {m.group(1).lstrip("0") or "0" for m in _NGAY.finditer(trich or "")}
    if len(vals) != 1:
        return None
    m = next(_NGAY.finditer(trich))
    return SoDoc(float(int(m.group(1))), m.group(0))


def so_thang(trich: str) -> Optional[SoDoc]:
    """Thời hạn quy ra tháng (năm = 12 tháng). Ngày/tuần → None (không đổi chính xác được)."""
    hits = {(m.group(1), m.group(2).lower()) for m in _DAYS.finditer(trich or "")}
    if len(hits) != 1:
        return None
    so, dv = hits.pop()
    if dv not in ("tháng", "năm"):
        return None
    m = next(_DAYS.finditer(trich))
    v = int(so) * (12 if dv == "năm" else 1)
    return SoDoc(float(v), m.group(0), "" if dv == "tháng" else f"{int(so)} năm = {v} tháng")


def so_tien(trich: str) -> Optional[SoDoc]:
    vals = {m.group(1) for m in _MONEY.finditer(trich or "")}
    if len(vals) != 1:
        return None
    m = next(_MONEY.finditer(trich))
    return SoDoc(float(m.group(1).replace(".", "")), m.group(0))


# ── đặt cọc (BLDS 2015 Điều 328 khoản 2) ──────────────────────────────────────
# Mặc định của luật khi một bên TỪ CHỐI giao kết, thực hiện hợp đồng: bên đặt cọc mất tài sản đặt cọc; bên nhận đặt
# cọc trả lại cọc và một khoản tương đương giá trị cọc — "trừ trường hợp có thoả thuận khác". Bộ đọc trả khoản phải
# trả THÊM (ngoài mất/trả lại cọc) theo bội số giá trị cọc, để engine so với mặc định. Không đoán:
# - điều kiện kích hoạt không phải "từ chối"/"không ký, không bán…", hoặc bị mở rộng ("vì bất kỳ lý do gì", "kể cả…")
#   → None: điều khoản đó không còn là trường hợp của mặc định, để LLM đánh giá;
# - không nhận ra cách ghi khoản thêm → None.
_MO_RONG = ("bất kỳ lý do", "bất kì lý do", "kể cả", "mọi trường hợp", "mọi lý do", "dù vì", "dù với")
_TU_CHOI = re.compile(r"từ chối|không\s+(?:ký|giao kết|thực hiện|mua|bán|cho thuê|thuê|nhận|giao)\b")
_SO_CHU = {"đôi": 2, "hai": 2, "ba": 3, "bốn": 4, "năm": 5}
_GAP = re.compile(r"gấp\s+(\d{1,2}|đôi|hai|ba|bốn|năm)(?:\s+lần)?")
_COC = r"(?:tài sản |số tiền |tiền |khoản tiền )?(?:đặt )?cọc"
_TUONG_DUONG = re.compile(r"khoản\s+(?:tiền\s+)?(?:tương đương|bằng)\s+(?:với\s+)?(?:giá trị\s+)?" + _COC)
_THEM = re.compile(r"\b(?:thêm|phạt)\b")
_CHI_TRA_LAI = re.compile(r"chỉ\s+(?:phải\s+)?(?:hoàn trả|trả lại|hoàn lại|trả)\b")
_MAT = re.compile(r"mất\s+(?:toàn bộ\s+|hết\s+)?" + _COC + r"|" + _COC + r"\s+(?:sẽ\s+)?thuộc về"
                  r"|không được\s+(?:hoàn|nhận|trả)\s+lại\s+" + _COC)


@dataclass(frozen=True)
class CocDoc:
    them: Optional[float]     # khoản phải trả thêm theo bội số giá trị cọc; None = có khoản thêm, không quy ra bội số
    nguyen_van: str


# "không phải trả thêm khoản nào", "không bị phạt", "không phải trả gấp đôi": nói KHÔNG có khoản thêm. Phải bỏ ra trước khi tìm khoản thêm,
# nếu không chữ "thêm", "gấp đôi" trong vế phủ định bị đọc thành có. Vế phủ định dừng ở dấu câu hoặc chữ "nhưng", "mà".
_KHONG_THEM = re.compile(r"(?:không|chẳng)\s+(?:(?:phải|bị|cần|chịu|có nghĩa vụ|có trách nhiệm)\s+)+(?:(?!\bnhưng\b|\bmà\b)[^.;,])*?"
                         r"\b(?:thêm|phạt|gấp|bồi thường|đền|tương đương)\b(?:(?!\bnhưng\b|\bmà\b)[^.;,])*")
_TRA_LAI = re.compile(r"\b(?:hoàn trả|trả lại|hoàn lại)\b[^.;]*\bcọc\b")


def _bo_phu_dinh(s: str) -> tuple[str, bool]:
    """→ (câu đã bỏ các vế nói không có khoản thêm, có vế như vậy hay không)."""
    t = _KHONG_THEM.sub(" ", s)
    return t, t != s


def _chuan(s: str) -> str:
    return " ".join((s or "").lower().split())


def _kich_hoat(s: str) -> bool:
    return bool(_TU_CHOI.search(s)) and not any(k in s for k in _MO_RONG)


def _boi(m: re.Match) -> float:
    v = m.group(1)
    return float(_SO_CHU[v]) if v in _SO_CHU else float(int(v))


def coc_ben_nhan(trich: str) -> Optional[CocDoc]:
    """Bên NHẬN đặt cọc từ chối: phải trả thêm bao nhiêu lần giá trị cọc (mặc định luật: 1)."""
    s = _chuan(trich)
    if not _kich_hoat(s):
        return None
    s, khong_them = _bo_phu_dinh(s)
    gap = list(_GAP.finditer(s))
    td = _TUONG_DUONG.search(s)
    if td and not gap:
        return CocDoc(1.0, td.group(0))
    if len(gap) == 1:
        m, truoc = gap[0], s[:gap[0].start()]
        if re.search(r"thêm[^.;]*$", truoc):                       # "bồi thường thêm … gấp 05 lần tiền cọc"
            return CocDoc(_boi(m), m.group(0))
        if re.search(r"(?:trả|hoàn trả|hoàn lại|trả lại)\s+(?:cho\s+bên\s+\S+\s+)?$", truoc):
            return CocDoc(_boi(m) - 1, m.group(0))                 # "trả gấp đôi tiền cọc" = cọc + 1 lần
        return None
    if gap:
        return None
    ct = _CHI_TRA_LAI.search(s) or (_TRA_LAI.search(s) if khong_them else None)
    if ct and not _THEM.search(s):
        return CocDoc(0.0, ct.group(0))
    return None


def coc_ben_dat(trich: str) -> Optional[CocDoc]:
    """Bên ĐẶT cọc từ chối: ngoài mất cọc còn phải trả thêm gì (mặc định luật: 0)."""
    s = _chuan(trich)
    mat = _MAT.search(s)
    if not _kich_hoat(s) or not mat:
        return None
    s, _ = _bo_phu_dinh(s)
    if not _THEM.search(s):
        return CocDoc(0.0, mat.group(0))
    gap = list(_GAP.finditer(s))
    if len(gap) == 1:
        return CocDoc(_boi(gap[0]), gap[0].group(0))
    tien = _MONEY.search(trich or "")
    return CocDoc(None, tien.group(0) if tien else "khoản phải trả thêm")


DOC = {"phan_tram_nam": phan_tram_nam, "phan_tram": phan_tram, "so_ngay": so_ngay, "so_ngay_nghi": so_ngay_nghi,
       "so_thang": so_thang,
       "so_tien": so_tien}
DOC_COC = {"coc_ben_nhan": coc_ben_nhan, "coc_ben_dat": coc_ben_dat}
