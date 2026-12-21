"""
Tách hợp đồng thành Điều / khoản / điểm, giữ offset trên văn bản đưa vào (03-thiet-ke.md mục 2).

Chỉ dùng quy tắc, không gọi LLM. Văn bản vào là văn bản đã qua `doc_review.prepare_text` (NFC, gộp khoảng trắng),
offset tính trên chính văn bản đó.

Nhận diện:
- Điều: dòng bắt đầu bằng "Điều N" / "ĐIỀU N", sau số là ".", ":", "-", "–", hết dòng, hoặc tên Điều viết HOA. Số
  Điều phải tăng dần và không nhảy quá xa. Hai điều kiện này chặn câu dẫn chiếu kiểu "Điều 468 Bộ luật Dân sự…" bị
  ngắt dòng ra đầu dòng.
- Khoản: trong một Điều, dòng bắt đầu bằng "N." / "N)" (N tăng dần từ 1); không có thì thử dạng "5.1." của Điều 5.
- Điểm: trong một khoản, dòng bắt đầu bằng "a)" / "a." / "đ)" (chữ cái tiếng Việt theo thứ tự).
Không tìm được Điều nào → một mục duy nhất `toan_van` phủ cả văn bản.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

_DIEU_HEAD = re.compile(r"^[ \t]*(?:Điều|ĐIỀU|điều)[ \t]+(\d{1,3})([^\n]*)$", re.MULTILINE)
_KHOAN_HEAD = re.compile(r"^[ \t]*(\d{1,2})[.)][ \t]+\S", re.MULTILINE)
_DIEM_HEAD = re.compile(r"^[ \t]*([a-zđ])[).][ \t]+\S", re.MULTILINE)
_DIEM_ORDER = "abcdđeghiklmnopqrstuvxy"   # thứ tự điểm trong văn bản pháp lý VN (không có f, j, w, z)
_MAX_JUMP = 3                             # Điều N+1..N+3 vẫn nhận (văn bản có thể thiếu một Điều)
_MAX_FIRST = 5

# Tham chiếu Điều trong chữ tự do: "Điều 5", "Điều 5.2", "khoản 2 Điều 5", "Điều 5 khoản 2", "điểm a khoản 2 Điều 5"
_REF_DOTTED = re.compile(r"điều\s+(\d{1,3})(?:\.(\d{1,2}))?(?:\.([a-zđ]))?", re.IGNORECASE)
_REF_KHOAN = re.compile(r"khoản\s+(\d{1,2})", re.IGNORECASE)
_REF_DIEM = re.compile(r"điểm\s+([a-zđ])\b", re.IGNORECASE)


@dataclass
class Clause:
    id: str                 # "d5", "d5.k2", "d5.k2.a", "mo_dau", "toan_van"
    nhan: str               # "Điều 5", "Điều 5.2", "Điều 5.2.a", "Phần mở đầu", "Toàn văn"
    start: int
    end: int
    dieu: Optional[int] = None
    khoan: Optional[int] = None
    diem: Optional[str] = None
    tieu_de: str = ""       # tên Điều (dòng tiêu đề, bỏ "Điều N."), chỉ có ở cấp Điều
    con: list["Clause"] = field(default_factory=list)

    @property
    def cap(self) -> str:
        if self.diem:
            return "diem"
        if self.khoan:
            return "khoan"
        return "dieu" if self.dieu else "khac"

    def to_dict(self) -> dict:
        d = {"id": self.id, "nhan": self.nhan, "start": self.start, "end": self.end}
        if self.tieu_de:
            d["tieu_de"] = self.tieu_de
        return d


def _dieu_heads(text: str) -> list[tuple[int, int, str, int]]:
    """[(n, start, title, end_of_heading_line)] cho các dòng tiêu đề Điều hợp lệ."""
    out: list[tuple[int, int, str, int]] = []
    prev = 0
    for m in _DIEU_HEAD.finditer(text):
        n = int(m.group(1))
        rest = m.group(2).strip()
        if rest and rest[0] not in ".:-–" and rest != rest.upper():
            continue                      # "Điều 468 Bộ luật…": câu dẫn chiếu, không phải tiêu đề
        ok = (n <= _MAX_FIRST) if not out else (prev < n <= prev + _MAX_JUMP)
        if not ok:
            continue
        line = m.group(0).strip()
        title = re.sub(r"^(?:Điều|ĐIỀU|điều)\s+\d{1,3}\s*[.:\-–]?\s*", "", line).strip()
        out.append((n, m.start() + (len(m.group(0)) - len(m.group(0).lstrip())), title, m.end()))
        prev = n
    return out


def _children(text: str, start: int, end: int, pattern: re.Pattern, ordinal) -> list[tuple[str, int]]:
    """Các đầu mục con (khoản/điểm) theo thứ tự tăng dần trong [start, end)."""
    out: list[tuple[str, int]] = []
    expect = 0
    for m in pattern.finditer(text, start, end):
        key = m.group(1)
        idx = ordinal(key)
        if idx is None or idx != expect + 1:
            continue
        out.append((key, m.start() + (len(m.group(0)) - len(m.group(0).lstrip()))))
        expect = idx
    return out


def _khoan_ord(k: str) -> Optional[int]:
    return int(k)


def _diem_ord(k: str) -> Optional[int]:
    i = _DIEM_ORDER.find(k)
    return i + 1 if i >= 0 else None


def _rstrip_end(text: str, start: int, end: int) -> int:
    while end > start and text[end - 1].isspace():
        end -= 1
    return end


def split_clauses(text: str) -> list[Clause]:
    """Danh sách Điều (mỗi Điều có `con` là các khoản, mỗi khoản có `con` là các điểm), theo thứ tự trong văn bản."""
    heads = _dieu_heads(text)
    if not heads:
        return [Clause("toan_van", "Toàn văn", 0, _rstrip_end(text, 0, len(text)))]
    out: list[Clause] = []
    if heads[0][1] > 0 and text[: heads[0][1]].strip():
        out.append(Clause("mo_dau", "Phần mở đầu", 0, _rstrip_end(text, 0, heads[0][1])))
    for i, (n, s, title, head_end) in enumerate(heads):
        e = heads[i + 1][1] if i + 1 < len(heads) else len(text)
        e = _rstrip_end(text, s, e)
        dieu = Clause(f"d{n}", f"Điều {n}", s, e, dieu=n, tieu_de=title)
        khoans = _children(text, head_end, e, _KHOAN_HEAD, _khoan_ord)
        if not khoans:
            dotted = re.compile(rf"^[ \t]*{n}\.(\d{{1,2}})\.?[ \t]+\S", re.MULTILINE)
            khoans = _children(text, head_end, e, dotted, _khoan_ord)
        for j, (k, ks) in enumerate(khoans):
            ke = _rstrip_end(text, ks, khoans[j + 1][1] if j + 1 < len(khoans) else e)
            kn = int(k)
            khoan = Clause(f"d{n}.k{kn}", f"Điều {n}.{kn}", ks, ke, dieu=n, khoan=kn)
            for t, (p, ps) in enumerate(diems := _children(text, ks, ke, _DIEM_HEAD, _diem_ord)):
                pe = _rstrip_end(text, ps, diems[t + 1][1] if t + 1 < len(diems) else ke)
                khoan.con.append(Clause(f"d{n}.k{kn}.{p}", f"Điều {n}.{kn}.{p}", ps, pe, dieu=n, khoan=kn, diem=p))
            dieu.con.append(khoan)
        out.append(dieu)
    return out


def iter_all(clauses: list[Clause]):
    for c in clauses:
        yield c
        yield from iter_all(c.con)


def clause_at(clauses: list[Clause], offset: int) -> Optional[Clause]:
    """Mục nhỏ nhất (điểm > khoản > Điều) chứa offset."""
    best: Optional[Clause] = None
    for c in clauses:
        if c.start <= offset < max(c.end, c.start + 1):
            best = c
            inner = clause_at(c.con, offset)
            return inner or best
    return best


def dieu_at(clauses: list[Clause], offset: int) -> Optional[Clause]:
    """Mục cấp cao nhất (Điều, phần mở đầu hoặc toàn văn) chứa offset."""
    for c in clauses:
        if c.start <= offset < max(c.end, c.start + 1):
            return c
    return None


def parse_ref(ref: str) -> Optional[tuple[int, Optional[int], Optional[str]]]:
    """Chữ tự do LLM ghi cho Điều/khoản ("Điều 5.2", "khoản 2 Điều 5"…) → (điều, khoản, điểm). Không có Điều → None."""
    ref = ref or ""
    m = _REF_DOTTED.search(ref)
    if not m:
        return None
    dieu = int(m.group(1))
    khoan = int(m.group(2)) if m.group(2) else None
    diem = m.group(3).lower() if m.group(3) else None
    if khoan is None and (mk := _REF_KHOAN.search(ref)):
        khoan = int(mk.group(1))
    if diem is None and (md := _REF_DIEM.search(ref)):
        diem = md.group(1).lower()
    return dieu, khoan, diem


def find_ref(clauses: list[Clause], ref: str) -> Optional[Clause]:
    """Mục ứng với tham chiếu; khoản/điểm không có thì lùi về cấp cha gần nhất có thật."""
    p = parse_ref(ref)
    if p is None:
        return None
    dieu, khoan, diem = p
    d = next((c for c in clauses if c.dieu == dieu and c.cap == "dieu"), None)
    if d is None or khoan is None:
        return d
    k = next((c for c in d.con if c.khoan == khoan), None)
    if k is None or diem is None:
        return k or d
    return next((c for c in k.con if c.diem == diem), None) or k
