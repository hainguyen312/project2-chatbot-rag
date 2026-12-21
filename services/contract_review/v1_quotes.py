"""
Kiểm câu trích cho kết quả của luồng v1 (`doc_review.verify_risks`), sau cờ DOC_REVIEW_QUOTE_CHECK (bước 2).

Theo 03-thiet-ke.md mục 6:
- Câu trích có thật → giữ, thêm `vi_tri` {start, end, dieu, muc} (offset trên văn bản đã qua prepare_text).
- Không có thật (không thấy, rút gọn bằng "…", rỗng):
  · "vi_pham" (tầng luật) → chuyển sang `can_xem_lai`, bỏ câu trích, ghi `ly_do_xem_lai`;
  · "rui_ro" (bất lợi): câu không có "…" mà các đoạn nguyên văn nằm liền trong Điều phát hiện ghi → giữ, câu trích
    = đoạn liền đó, `trich_dan_sua: true` (quy tắc đoạn liền, chốt 21/12/2026); còn lại → loại.
- Mục `can_xem_lai` có câu trích không có thật → bỏ câu trích, ghi `ly_do_xem_lai`.
Trả về thống kê số lượng (không có nội dung) để ghi vào kết quả và log.
"""
from __future__ import annotations

from typing import Any

from services.contract_review import quotes as Q
from services.contract_review.clauses import split_clauses

LY_DO_KHONG_THAY = "Không tìm thấy nguyên văn câu trích trong hợp đồng; hãy tự kiểm tra điều khoản này."


def _vi_tri(loc: Q.QuoteLoc) -> dict[str, Any]:
    return {"start": loc.start, "end": loc.end, "dieu": loc.dieu, "muc": loc.nhan, "chac_chan": loc.trang_thai in (Q.OK, Q.DOAN_LIEN)}


def apply(verified: dict[str, Any], text: str) -> dict[str, int]:
    qi = Q.QuoteIndex(text, split_clauses(text))
    stats = {"tong": 0, Q.OK: 0, Q.NHIEU_CHO: 0, Q.KHONG_THAY: 0, Q.RUT_GON: 0, Q.QUA_NGAN: 0,
             "sua_doan_lien": 0, "chuyen_xem_lai": 0, "loai": 0, "xoa_trich_xem_lai": 0}
    keep: list[dict[str, Any]] = []
    moved: list[dict[str, Any]] = []
    for f in verified.get("canh_bao") or []:
        loc = qi.locate(f.get("trich_dan") or "", f.get("dieu_khoan") or "")
        stats["tong"] += 1
        stats[loc.trang_thai] += 1
        if loc.co_that:
            f["vi_tri"] = _vi_tri(loc)
            keep.append(f)
        elif f.get("danh_gia") == "vi_pham":
            stats["chuyen_xem_lai"] += 1
            moved.append({"dieu_khoan": f.get("dieu_khoan") or "", "trich_dan": "", "van_de": f.get("van_de") or "",
                          "muc_do": f.get("muc_do") or "trung_binh", "tai_lieu": list(f.get("tai_lieu") or []),
                          "ly_do_xem_lai": LY_DO_KHONG_THAY})
        elif loc.trang_thai == Q.KHONG_THAY and (span := qi.contiguous_span(
                f.get("trich_dan") or "", f.get("dieu_khoan") or "")).trang_thai == Q.DOAN_LIEN:
            stats["sua_doan_lien"] += 1
            f["trich_dan"] = text[span.start:span.end]
            f["trich_dan_sua"] = True
            f["vi_tri"] = _vi_tri(span)
            keep.append(f)
        else:
            stats["loai"] += 1
    review = list(verified.get("can_xem_lai") or [])
    for item in review:
        if not item.get("trich_dan"):
            continue
        loc = qi.locate(item["trich_dan"], item.get("dieu_khoan") or "")
        if loc.co_that:
            item["vi_tri"] = _vi_tri(loc)
        else:
            stats["xoa_trich_xem_lai"] += 1
            item["trich_dan"] = ""
            item["ly_do_xem_lai"] = LY_DO_KHONG_THAY
    verified["canh_bao"] = keep
    verified["can_xem_lai"] = moved + review
    return stats
