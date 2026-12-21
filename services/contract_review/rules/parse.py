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


DOC = {"phan_tram_nam": phan_tram_nam, "phan_tram": phan_tram, "so_ngay": so_ngay, "so_ngay_nghi": so_ngay_nghi,
       "so_thang": so_thang,
       "so_tien": so_tien}
