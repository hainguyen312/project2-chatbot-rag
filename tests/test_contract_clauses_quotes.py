"""clauses.py (tách Điều/khoản/điểm giữ offset) và quotes.py (kiểm câu trích theo offset)."""
from __future__ import annotations

import glob
import os
import sys

import pytest

from services.contract_review import clauses as C
from services.contract_review import quotes as Q
from services.doc_review import prepare_text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CONTRACT = """HỢP ĐỒNG VAY TIỀN
Hôm nay, ngày 01 tháng 6 năm 2025, chúng tôi gồm Bên A và Bên B.

Điều 1. Số tiền vay
Bên A cho Bên B vay 100.000.000 đồng.

Điều 2. Lãi suất
1. Lãi suất 3%/tháng, trả vào ngày 05 hằng tháng.
2. Chậm trả lãi thì chịu lãi chậm trả.
a) Chậm dưới 10 ngày: nhắc nhở.
b) Chậm từ 10 ngày: Bên A được đòi lại toàn bộ tiền vay.

Điều 3: Trả nợ trước hạn
Bên B được trả nợ trước hạn, chỉ cần báo trước 03 ngày.
Điều 468 Bộ luật Dân sự được các bên tham khảo.

ĐIỀU 4 GIẢI QUYẾT TRANH CHẤP
Hai bên thương lượng; không được thì đưa ra toà án. Lãi suất 3%/tháng là thoả thuận tự nguyện.
"""


def _split(text=CONTRACT):
    t, _ = prepare_text(text)
    return t, C.split_clauses(t)


# ── clauses ──────────────────────────────────────────────────────────────────
def test_split_finds_dieu_khoan_diem_with_offsets():
    t, cs = _split()
    assert [c.nhan for c in cs] == ["Phần mở đầu", "Điều 1", "Điều 2", "Điều 3", "Điều 4"]
    d2 = cs[2]
    assert d2.tieu_de == "Lãi suất"
    assert [k.nhan for k in d2.con] == ["Điều 2.1", "Điều 2.2"]
    assert [p.nhan for p in d2.con[1].con] == ["Điều 2.2.a", "Điều 2.2.b"]
    for c in C.iter_all(cs):                         # offset trỏ đúng chữ, không dư khoảng trắng
        assert t[c.start:c.end] == t[c.start:c.end].strip()
    assert t[d2.start:].startswith("Điều 2. Lãi suất")
    assert t[d2.con[0].start:].startswith("1. Lãi suất 3%/tháng")
    assert cs[3].tieu_de == "Trả nợ trước hạn"       # "Điều 3:" cũng là tiêu đề
    assert cs[4].tieu_de == "GIẢI QUYẾT TRANH CHẤP"  # tên Điều viết HOA, không có dấu câu


def test_reference_line_is_not_a_heading():
    t, cs = _split()
    assert not any(c.dieu == 468 for c in cs)        # "Điều 468 Bộ luật Dân sự…" là câu dẫn chiếu
    d3 = cs[3]
    assert "Điều 468 Bộ luật Dân sự" in t[d3.start:d3.end]


def test_out_of_order_number_is_not_a_heading():
    t, _ = prepare_text("Điều 1. A\n" + "x " * 120 + "\nĐiều 2. B\nnội dung\nĐiều 9. Không phải Điều kế tiếp\nĐiều 3. C\nhết")
    assert [c.dieu for c in C.split_clauses(t)] == [1, 2, 3]


def test_dotted_khoan_numbering():
    t, _ = prepare_text("Điều 5. Thanh toán\n5.1. Trả tiền mặt.\n5.2 Trả trước ngày 10.\n" + "y " * 120)
    d5 = C.split_clauses(t)[0]
    assert [k.nhan for k in d5.con] == ["Điều 5.1", "Điều 5.2"]


def test_no_heading_gives_whole_text():
    t, _ = prepare_text("Giấy vay tiền. Tôi vay của ông X số tiền 10.000.000 đồng. " * 6)
    cs = C.split_clauses(t)
    assert [(c.id, c.start, c.end) for c in cs] == [("toan_van", 0, len(t))]


def test_clause_at_and_find_ref():
    t, cs = _split()
    off = t.index("Chậm từ 10 ngày")
    assert C.clause_at(cs, off).nhan == "Điều 2.2.b"
    assert C.dieu_at(cs, off).nhan == "Điều 2"
    assert C.clause_at(cs, 0).nhan == "Phần mở đầu"
    assert C.find_ref(cs, "Điều 2.1").nhan == "Điều 2.1"
    assert C.find_ref(cs, "khoản 2 Điều 2").nhan == "Điều 2.2"
    assert C.find_ref(cs, "điểm b khoản 2 Điều 2").nhan == "Điều 2.2.b"
    assert C.find_ref(cs, "Điều 2.7").nhan == "Điều 2"   # khoản không có → lùi về Điều
    assert C.find_ref(cs, "Điều 99") is None
    assert C.find_ref(cs, "phần cuối hợp đồng") is None


def test_split_all_eval_contracts():
    paths = sorted(glob.glob(os.path.join(ROOT, "evaluation", "review_cases", "*", "hop_dong.txt")))
    assert len(paths) >= 24
    for p in paths:
        t, _ = prepare_text(open(p, encoding="utf-8").read())
        nums = [c.dieu for c in C.split_clauses(t) if c.dieu]
        assert nums == list(range(1, len(nums) + 1)) and len(nums) >= 3, p


# ── quotes ───────────────────────────────────────────────────────────────────
def test_locate_exact_and_format_differences():
    t, cs = _split()
    qi = Q.QuoteIndex(t, cs)
    loc = qi.locate("Bên B được trả nợ trước hạn, chỉ cần báo trước 03 ngày.")
    assert loc.trang_thai == Q.OK and loc.dieu == "Điều 3"
    assert t[loc.start:loc.end] == "Bên B được trả nợ trước hạn, chỉ cần báo trước 03 ngày."
    # hoa/thường, khoảng trắng, ngoặc kép cong, dấu câu đổi ở cuối
    loc2 = qi.locate("“bên b được  trả nợ trước hạn, chỉ cần báo trước 03 ngày;”")
    assert loc2.co_that and (loc2.start, loc2.nhan) == (loc.start, "Điều 3")


def test_reject_fabricated_and_abbreviated():
    t, cs = _split()
    qi = Q.QuoteIndex(t, cs)
    assert qi.locate("Bên B được trả nợ trước hạn bất cứ lúc nào").trang_thai == Q.KHONG_THAY
    assert qi.locate("Bên A cho Bên B vay … chỉ cần báo trước 03 ngày").trang_thai == Q.RUT_GON
    assert qi.locate("Bên B được trả nợ trước hạn...").trang_thai == Q.RUT_GON
    assert qi.locate("").trang_thai == Q.QUA_NGAN
    assert qi.locate(" 3% ").trang_thai == Q.QUA_NGAN
    assert not qi.locate("Bên B được trả nợ trước hạn bất cứ lúc nào").co_that


def test_repeated_quote_resolved_by_dieu_hint():
    t, cs = _split()
    qi = Q.QuoteIndex(t, cs)
    loc = qi.locate("Lãi suất 3%/tháng")
    assert loc.trang_thai == Q.NHIEU_CHO and loc.so_cho == 2 and loc.co_that
    loc4 = qi.locate("Lãi suất 3%/tháng", dieu_hint="Điều 4")
    assert loc4.trang_thai == Q.OK and loc4.dieu == "Điều 4"
    assert qi.locate("Lãi suất 3%/tháng", dieu_hint="khoản 1 Điều 2").nhan == "Điều 2.1"


def test_quote_spanning_two_dieu_is_assigned_to_first():
    t, cs = _split()
    loc = Q.locate_quote("Bên A cho Bên B vay 100.000.000 đồng. Điều 2. Lãi suất", t, cs)
    assert loc.trang_thai == Q.OK and loc.dieu == "Điều 1"


def test_normalize_map_points_back_to_original():
    raw = "A  “Bên\nB”  –  x"
    n, idx = Q.normalize_with_map(raw)
    assert n == 'a "bên b" - x'
    assert all(Q._norm_char(raw[idx[i]]) == n[i] or (n[i] == " " and raw[idx[i]].isspace()) for i in range(len(n)))


def test_agrees_with_eval_matcher():
    """quotes.py nhận câu nào thì eval cũng tính câu đó là có thật (và ngược lại)."""
    sys.path.insert(0, os.path.join(ROOT, "evaluation"))
    import review_matching as M

    t, cs = _split()
    samples = [
        "Bên B được trả nợ trước hạn, chỉ cần báo trước 03 ngày.",
        "“bên b được  trả nợ trước hạn, chỉ cần báo trước 03 ngày;”",
        "Bên B được trả nợ trước hạn bất cứ lúc nào",
        "Bên A cho Bên B vay … chỉ cần báo trước 03 ngày",
        "Bên B được trả nợ trước hạn...",
        "Lãi suất 3%/tháng",
        "lãi suất 3%/tháng, trả vào ngày 05 hằng tháng",
        "3%",
        "",
    ]
    for s in samples:
        assert Q.locate_quote(s, t, cs).co_that == M.trich_co_that(s, CONTRACT), s


# ── contiguous_span: quy tắc đoạn liền ───────────────────────────────────────
def test_contiguous_span_limits():
    t, cs = _split()
    qi = Q.QuoteIndex(t, cs)
    # bỏ chữ giữa câu, 2 đoạn, trong đúng Điều 3
    loc = qi.contiguous_span("Bên B được trả nợ, chỉ cần báo trước 03 ngày", "Điều 3")
    assert loc.trang_thai == Q.DOAN_LIEN and loc.dieu == "Điều 3"
    assert t[loc.start:loc.end] == "Bên B được trả nợ trước hạn, chỉ cần báo trước 03 ngày"
    # thêm chữ không có trong Điều → không nhận
    assert qi.contiguous_span("Bên B được trả nợ bất cứ lúc nào", "Điều 3").trang_thai == Q.KHONG_THAY
    # đúng chữ nhưng sai thứ tự → không nhận
    assert qi.contiguous_span("chỉ cần báo trước 03 ngày, Bên B được trả nợ", "Điều 3").trang_thai == Q.KHONG_THAY
    # đoạn ngắn hơn 6 ký tự ("bên " = 4) → không nhận; "bên b " = 6 vừa đủ
    assert qi.contiguous_span("Bên trả nợ trước hạn", "Điều 3").trang_thai == Q.KHONG_THAY
    assert qi.contiguous_span("Bên B trả nợ trước hạn", "Điều 3").trang_thai == Q.DOAN_LIEN
    # 3 đoạn (mỗi đoạn ≥ 6 ký tự) vẫn nhận; giới hạn số đoạn kiểm ở test_contiguous_span_max_pieces
    assert qi.contiguous_span(THREE_PIECES, "Điều 4").trang_thai == Q.DOAN_LIEN
    # có "…" → không dùng quy tắc này
    assert qi.contiguous_span("Bên B được trả nợ … báo trước 03 ngày", "Điều 3").trang_thai == Q.RUT_GON
    # Điều không có thật / không ghi Điều → không nhận
    assert qi.contiguous_span("Bên B được trả nợ, chỉ cần báo trước 03 ngày", "Điều 9").trang_thai == Q.KHONG_THAY
    assert qi.contiguous_span("Bên B được trả nợ, chỉ cần báo trước 03 ngày", "").trang_thai == Q.KHONG_THAY


THREE_PIECES = "Hai bên thương lượng; không được toà án. Lãi suất là thoả thuận tự nguyện"


def test_contiguous_span_max_pieces(monkeypatch):
    t, cs = _split()
    monkeypatch.setattr(Q, "MAX_PIECES", 2)
    assert Q.QuoteIndex(t, cs).contiguous_span(THREE_PIECES, "Điều 4").trang_thai == Q.KHONG_THAY


def test_contiguous_span_max_length(monkeypatch):
    t, cs = _split()
    monkeypatch.setattr(Q, "MAX_SPAN_CHARS", 30)
    assert Q.QuoteIndex(t, cs).contiguous_span("Bên B được trả nợ, chỉ cần báo trước 03 ngày",
                                               "Điều 3").trang_thai == Q.KHONG_THAY
