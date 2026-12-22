"""
Che dữ liệu cá nhân cho luồng v1 (`doc_review.review_events`), sau cờ DOC_REVIEW_PII_MASK (bước 3).

Bọc ngoài `review_events`, không sửa bên trong:
- Văn bản được che (pii.mask) **trước khi** vào `review_events`, nên mọi lời gọi ra ngoài (LLM phân tích/đối chiếu,
  embedding + tra cứu Pháp Điển, Tavily) chỉ thấy nhãn `[CA_NHAN_1]`, `[CCCD_1]`… Truy vấn tra cứu sinh từ văn bản
  đã che.
- `on_result` (lưu lịch sử) chạy bên trong nên nhận kết quả và văn bản **đã che**: lịch sử lưu bản đã che.
- Sự kiện `result` trả cho trình duyệt được thay nhãn bằng giá trị thật (03-thiet-ke.md mục 1, bước 11). Bảng ánh
  xạ chỉ sống trong lượt gọi này: không lưu, không ghi log.
- `vi_tri` (offset câu trích, cờ DOC_REVIEW_QUOTE_CHECK) tính trên văn bản đã che — trùng với văn bản lưu lịch sử.
- Che lỗi → báo lỗi, không bao giờ gửi bản chưa che.
"""
from __future__ import annotations

import unicodedata
from typing import Any, Callable, Iterator

from services.contract_review import pii

GENERIC_ERROR = "Có lỗi khi phân tích văn bản, vui lòng thử lại sau."


def _nfc(text: str) -> str:
    # Như doc_review._normalize nhưng giữ khoảng trắng: khoảng trắng dài giúp tách hai cột ở dòng chữ ký.
    return unicodedata.normalize("NFC", text or "").replace("\xa0", " ").replace("\r\n", "\n")


def review_events(inner: Callable[..., Iterator[dict[str, Any]]], client: Any, search: Any, raw_text: str,
                  *, tra_anh_xa: bool = False, **kwargs: Any) -> Iterator[dict[str, Any]]:
    """`inner` là `doc_review.review_events`; tham số còn lại giữ nguyên chữ ký của nó.

    tra_anh_xa (cờ DOC_REVIEW_CHAT_CONTEXT, bước 4c): sự kiện `result` kèm `anh_xa` (nhãn → giá trị thật) cho trình duyệt
    giữ, như /review/prepare của v2: trình duyệt che lại bản tóm tắt lưu trong chat và che câu hỏi về hợp đồng.
    Backend vẫn không lưu, không ghi log bảng này."""
    try:
        masked = pii.mask(_nfc(raw_text))
    except Exception as e:                       # không để lỗi che làm lộ bản gốc
        print(f"[DocReview] che dữ liệu cá nhân lỗi: {type(e).__name__}")
        yield {"type": "error", "message": GENERIC_ERROR}
        return
    so_nhan = masked.summary()
    print(f"[DocReview] che dữ liệu cá nhân: {so_nhan}")          # chỉ số đếm theo loại
    for ev in inner(client, search, masked.text, **kwargs):
        if ev.get("type") == "result":
            ev = pii.unmask_obj(ev, masked.mapping)
            ev["che_du_lieu"] = {"so_nhan": so_nhan, "vi_tri_tren": "ban_da_che"}
            if tra_anh_xa:
                ev["anh_xa"] = dict(masked.mapping)
        yield ev


# ── Chủ thể các bên cho bước đối chiếu ────────────────────────────────────────
# Đối chiếu (doc_review.verify_risks) cần biết hợp đồng giữa cá nhân hay có doanh nghiệp để áp nguyên tắc phạm vi đã
# có trong prompt ("quy định cho hợp đồng thương mại không mặc nhiên áp dụng cho hợp đồng dân sự giữa cá nhân").
# Trên văn bản đã che, loại chủ thể đọc được bằng code từ nhãn tên: không thêm dữ liệu cá nhân nào.
_TEN_LOAI = {"CA_NHAN": "cá nhân", "HO_KINH_DOANH": "hộ kinh doanh", "DOANH_NGHIEP": "doanh nghiệp",
             "TO_CHUC": "tổ chức"}


def party_kinds(cac_ben: list[dict[str, Any]], masked_text: str) -> str | None:
    """
    `cac_ben` do LLM bóc trên văn bản đã che → "Bên cho vay: cá nhân; Bên vay: cá nhân", hoặc None khi không bên nào
    xác định được loại. Chỉ tin nhãn có thật trong `masked_text` (LLM có thể bịa nhãn); một bên mang nhiều nhãn tên
    khác loại, hoặc chỉ có nhãn BEN/không nhãn → "không rõ".
    """
    co_that = {m.group(0).strip("[]") for m in pii._LABEL_RE.finditer(masked_text or "")}
    dong: list[str] = []
    biet = False
    for b in cac_ben or []:
        vai_tro = str(b.get("vai_tro") or "").strip() or "Một bên"
        loai = {m.group(1) for m in pii._LABEL_RE.finditer(str(b.get("ten") or ""))
                if f"{m.group(1)}_{m.group(2)}" in co_that and m.group(1) in _TEN_LOAI}
        ten = _TEN_LOAI[loai.pop()] if len(loai) == 1 else "không rõ"
        biet = biet or ten != "không rõ"
        dong.append(f"{vai_tro}: {ten}")
    return "; ".join(dong) if biet else None
