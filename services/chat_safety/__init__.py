"""Chuyển người, chê hệ thống và tin nhắn nguy hiểm (docs/specs/escalate-v2/README.md), cờ CHAT_ESCALATE_V2.

Chỉ dùng code: không gọi LLM, không nạp mô hình. detect.py quyết định, replies.py giữ lời văn, lien_he.yaml giữ số điện thoại.
"""
from __future__ import annotations

import os
import threading
from typing import Any, Optional

from .detect import KetQua, co_viec_luat, xet  # noqa: F401
from . import replies

FLAG = "CHAT_ESCALATE_V2"
TEN_TRUNG_TINH = "Cuộc trò chuyện mới"
CAU_TRUNG_TINH = "Tôi vừa kể một chuyện riêng của mình."
DAP_TRUNG_TINH = "Mình đã gửi thông tin hỗ trợ."

_dem = 0
_khoa = threading.Lock()


def on() -> bool:
    return os.getenv(FLAG, "").strip().lower() in ("1", "true", "yes", "on")


def dong_0(cau: Optional[str]) -> bool:
    """Tin nhắn thuộc dòng 0 (kể cả bạo lực đã qua): không vào bộ nhớ, semantic cache, tên do LLM đặt, history."""
    return on() and bool(cau) and xet(cau).dong_0


def dem_dong_0() -> None:
    """Log chỉ có số lần, không có nội dung, loại hay người dùng."""
    global _dem
    with _khoa:
        _dem += 1
        n = _dem
    print(f"[AnToan] Số lượt có đoạn an toàn từ khi khởi động: {n}", flush=True)


def history_cho_llm(history: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Thay tin nhắn dòng 0 và đoạn an toàn của các lượt trước bằng câu trung tính. Tắt cờ → trả nguyên list."""
    if not on():
        return history
    out = []
    for m in history:
        noi_dung = m.get("content") or ""
        if m.get("role") == "user" and dong_0(noi_dung):
            m = {**m, "content": CAU_TRUNG_TINH}
        elif m.get("role") == "assistant":
            m = {**m, "content": replies.bo_doan_an_toan(noi_dung, DAP_TRUNG_TINH)}
        out.append(m)
    return out


def truong_meta(kq: Optional[KetQua], doan: str = "") -> dict[str, Any]:
    """Trường riêng trong sự kiện meta để giao diện không hiện hiệu ứng vui. `doan`: đoạn an toàn phải hiện ngay."""
    if kq is None or not kq.dong_0:
        return {}
    return {"an_toan": {"loai": "da_qua" if kq.nhan == "luat_117" else kq.nhan, **({"doan": doan} if doan else {})}}
