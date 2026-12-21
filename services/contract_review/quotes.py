"""
Kiểm câu trích từ hợp đồng theo offset (03-thiet-ke.md mục 6).

Câu trích "có thật" khi nằm nguyên văn trong văn bản, chỉ cho phép khác: hoa/thường, khoảng trắng, kiểu ngoặc kép
(“ ” ‘ ’ → " '), gạch ngang (– — → -) và một dấu câu ở hai đầu. Câu có "..."/"…" mà không khớp nguyên văn là câu
rút gọn, không phải nguyên văn → không nhận. Quy tắc này khớp `evaluation/review_matching.trich_co_that`: câu nào
ở đây nhận thì eval cũng tính là có thật.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Optional

from services.contract_review.clauses import Clause, clause_at, dieu_at, find_ref

MIN_QUOTE_CHARS = 6
_EDGE = " \"'.,;:"
_ELLIPSIS = re.compile(r"\.{3,}|…")
_CHAR_MAP = {"“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-"}

# Trạng thái
OK = "ok"                    # tìm thấy đúng một chỗ (hoặc phân định được nhờ Điều LLM ghi)
NHIEU_CHO = "nhieu_cho"      # có thật nhưng lặp nhiều chỗ, không phân định được; vị trí = chỗ đầu tiên
KHONG_THAY = "khong_thay"    # không có trong văn bản
RUT_GON = "rut_gon"          # có "…" và không khớp nguyên văn
QUA_NGAN = "qua_ngan"        # rỗng hoặc < MIN_QUOTE_CHARS ký tự sau chuẩn hoá
DOAN_LIEN = "doan_lien"      # câu trích bị bỏ chữ giữa câu; trỏ đoạn liền nguyên văn trong Điều (contiguous_span)

# Quy tắc đoạn liền (03-thiet-ke.md mục 6, chốt 21/12/2026)
MAX_PIECES = 3
MIN_PIECE_CHARS = 6
MAX_SPAN_CHARS = 1000


@dataclass
class QuoteLoc:
    trang_thai: str
    start: int = -1
    end: int = -1
    so_cho: int = 0
    nhan: str = ""           # mục nhỏ nhất chứa đầu câu trích, vd "Điều 5.2"
    dieu: str = ""           # Điều chứa đầu câu trích, vd "Điều 5"

    @property
    def co_that(self) -> bool:
        return self.trang_thai in (OK, NHIEU_CHO)


def _norm_char(ch: str) -> str:
    ch = _CHAR_MAP.get(ch, ch)
    return ch.lower()


def normalize_with_map(text: str) -> tuple[str, list[int]]:
    """Chuẩn hoá như eval (NFC, chữ thường, ngoặc kép, gạch ngang, gộp khoảng trắng) và giữ bản đồ về offset gốc:
    ký tự thứ i của chuỗi chuẩn hoá đến từ text[idx[i]]. Văn bản vào phải đã NFC (prepare_text đã làm)."""
    out: list[str] = []
    idx: list[int] = []
    prev_space = True                      # bỏ khoảng trắng đầu
    for i, ch in enumerate(text):
        if ch.isspace():
            if not prev_space:
                out.append(" ")
                idx.append(i)
            prev_space = True
            continue
        prev_space = False
        for c in _norm_char(ch):
            out.append(c)
            idx.append(i)
    if out and out[-1] == " ":
        out.pop()
        idx.pop()
    return "".join(out), idx


def normalize(s: str) -> str:
    return normalize_with_map(unicodedata.normalize("NFC", s or ""))[0]


def _find_all(hay: str, needle: str) -> list[int]:
    out, i = [], hay.find(needle)
    while i >= 0:
        out.append(i)
        i = hay.find(needle, i + 1)
    return out


class QuoteIndex:
    """Chuẩn hoá văn bản một lần, tra nhiều câu trích."""

    def __init__(self, text: str, clauses: Optional[list[Clause]] = None):
        self.text = text
        self.clauses = clauses or []
        self.norm, self.idx = normalize_with_map(text)

    def locate(self, quote: str, dieu_hint: str = "") -> QuoteLoc:
        q = normalize(quote).strip(" \"'")
        core = q.strip(_EDGE)
        if len(core) < MIN_QUOTE_CHARS:
            return QuoteLoc(QUA_NGAN)
        hits = _find_all(self.norm, q) if q else []
        needle = q
        if not hits:
            if _ELLIPSIS.search(q):
                return QuoteLoc(RUT_GON)
            hits, needle = _find_all(self.norm, core), core
        if not hits:
            return QuoteLoc(KHONG_THAY)
        pos = hits[0]
        status = OK if len(hits) == 1 else NHIEU_CHO
        if len(hits) > 1 and dieu_hint and self.clauses:
            target = find_ref(self.clauses, dieu_hint)
            if target is not None:
                inside = [h for h in hits if target.start <= self.idx[h] < target.end]
                if len(inside) == 1:
                    pos, status = inside[0], OK
        start = self.idx[pos]
        end = self.idx[pos + len(needle) - 1] + 1
        c = clause_at(self.clauses, start) if self.clauses else None
        d = dieu_at(self.clauses, start) if self.clauses else None
        return QuoteLoc(status, start, end, len(hits), c.nhan if c else "", d.nhan if d else "")

    def contiguous_span(self, quote: str, dieu_hint: str) -> QuoteLoc:
        """Câu trích bị bỏ bớt chữ giữa câu (không có "…"): tìm đoạn liền trong Điều `dieu_hint` chứa toàn bộ câu trích
        theo thứ tự (03-thiet-ke.md mục 6). Thoả → QuoteLoc(DOAN_LIEN) trỏ đoạn liền; không → KHONG_THAY / RUT_GON."""
        q = normalize(quote).strip(" \"'")
        if _ELLIPSIS.search(q):
            return QuoteLoc(RUT_GON)
        core = q.strip(_EDGE)
        target = find_ref(self.clauses, dieu_hint) if self.clauses and dieu_hint else None
        dieu = next((c for c in self.clauses if c.cap == "dieu" and target is not None and c.dieu == target.dieu), None)
        if len(core) < MIN_QUOTE_CHARS or dieu is None:
            return QuoteLoc(KHONG_THAY)
        lo = next(i for i, o in enumerate(self.idx) if o >= dieu.start)
        hi = next((i for i, o in enumerate(self.idx) if o >= dieu.end), len(self.idx))
        hay = self.norm[lo:hi]
        pieces: list[tuple[int, int]] = []          # (vị trí trong hay, độ dài)
        qi, pos = 0, 0
        while qi < len(core):
            if core[qi] == " ":                        # khoảng trắng giữa các đoạn không tính là nội dung
                qi += 1
                continue
            found = None
            for length in range(len(core) - qi, 0, -1):
                j = hay.find(core[qi:qi + length], pos)
                if j >= 0:
                    found = (j, length)
                    break
            if found is None or found[1] < MIN_PIECE_CHARS or len(pieces) == MAX_PIECES:
                return QuoteLoc(KHONG_THAY)
            pieces.append(found)
            qi += found[1]
            pos = found[0] + found[1]
        start = self.idx[lo + pieces[0][0]]
        end = self.idx[lo + pieces[-1][0] + pieces[-1][1] - 1] + 1
        if q and q[-1] in ".,;:" and end < dieu.end and self.text[end] == q[-1]:
            end += 1                                   # lấy cả dấu câu cuối khi hợp đồng có đúng dấu đó
        if end - start > MAX_SPAN_CHARS:
            return QuoteLoc(KHONG_THAY)
        c = clause_at(self.clauses, start)
        return QuoteLoc(DOAN_LIEN, start, end, 1, c.nhan if c else "", dieu.nhan)


def locate_quote(quote: str, text: str, clauses: Optional[list[Clause]] = None, dieu_hint: str = "") -> QuoteLoc:
    return QuoteIndex(text, clauses).locate(quote, dieu_hint)
