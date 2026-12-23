"""Cờ soạn thảo (docs/specs/drafting-v1/03-thiet-ke.md mục 9), đọc lúc gọi. Mặc định tắt hết."""
from __future__ import annotations

import os

DRAFTING = "DRAFTING"
TYPES = "DRAFTING_TYPES"              # mã loại được bật, cách nhau dấu phẩy; rỗng → chỉ loại da_duyet
ALLOW_NHAP = "DRAFTING_ALLOW_NHAP"    # chỉ ở máy phát triển: cho chạy mẫu mức nhap. KHÔNG nối vào docker-compose.prod.yml


def _on(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in ("1", "true", "yes", "on")


def on() -> bool:
    return _on(DRAFTING)


def loai_bat() -> list[str]:
    """Mã loại được soạn, theo thứ tự khai báo. thu_nghiem phải ghi rõ mã; nhap cần thêm ALLOW_NHAP."""
    from . import types as T

    ghi = {x.strip() for x in os.getenv(TYPES, "").split(",") if x.strip()}
    muc_duoc = {"thu_nghiem", "da_duyet"} | ({"nhap"} if _on(ALLOW_NHAP) else set())
    if not ghi:
        return [ma for ma, t in T.LOAI.items() if t.muc == "da_duyet"]
    return [ma for ma, t in T.LOAI.items() if ma in ghi and t.muc in muc_duoc]
