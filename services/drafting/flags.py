"""Cờ soạn thảo (docs/specs/drafting-v1/03-thiet-ke.md mục 9), đọc lúc gọi. Mặc định tắt hết."""
from __future__ import annotations

import os

DRAFTING = "DRAFTING"
USERS = "DRAFTING_USERS"              # uid Firebase được soạn, cách nhau dấu phẩy; rỗng → không ai; đúng một dấu "*" → mọi người
TYPES = "DRAFTING_TYPES"              # mã loại được bật, cách nhau dấu phẩy; rỗng → chỉ loại da_duyet
SUA_LLM = "DRAFTING_SUA_LLM"          # hỏi mô hình khi bộ đọc câu sửa chưa hiểu; vẫn chỉ cho người trong USERS
HUONG_DAN = "DRAFTING_HUONG_DAN"      # hướng dẫn cho loại chưa có mẫu (huong_dan.yaml); vẫn chỉ cho người trong USERS
NHAP_TEP = "DRAFTING_IMPORT"          # đọc file không do VNLaw tạo để điền bảng (10-sua-file-tai-len.md); vẫn chỉ cho người trong USERS
ALLOW_NHAP = "DRAFTING_ALLOW_NHAP"    # chỉ ở máy phát triển: cho chạy mẫu mức nhap. KHÔNG nối vào docker-compose.prod.yml


def _on(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in ("1", "true", "yes", "on")


def on() -> bool:
    return _on(DRAFTING)


def ai() -> set[str]:
    return {x.strip() for x in os.getenv(USERS, "").split(",") if x.strip()}


def cho(uid: str) -> bool:
    """Người này được soạn. "*" lẫn với uid thì không coi là mọi người: gõ nhầm không được mở cho tất cả."""
    ds = ai()
    return on() and bool(uid) and (ds == {"*"} or (uid != "*" and uid in ds))


def sua_llm(uid: str) -> bool:
    return cho(uid) and _on(SUA_LLM)


def nhap_tep(uid: str) -> bool:
    return cho(uid) and _on(NHAP_TEP)


def huong_dan() -> bool:
    """Nơi gọi đã kiểm người dùng bằng `cho(uid)`: người ngoài danh sách không bao giờ ra thẻ."""
    return on() and _on(HUONG_DAN)


def loai_bat() -> list[str]:
    """Mã loại được soạn, theo thứ tự khai báo. thu_nghiem phải ghi rõ mã; nhap cần thêm ALLOW_NHAP."""
    from . import types as T

    ghi = {x.strip() for x in os.getenv(TYPES, "").split(",") if x.strip()}
    muc_duoc = {"thu_nghiem", "da_duyet"} | ({"nhap"} if _on(ALLOW_NHAP) else set())
    if not ghi:
        return [ma for ma, t in T.LOAI.items() if t.muc == "da_duyet"]
    return [ma for ma, t in T.LOAI.items() if ma in ghi and t.muc in muc_duoc]


def loai_moi() -> list[str]:
    """Loại được mời soạn: đang bật và mở được thẻ. Mẫu đã qua `het_han` thì không mời nữa dù mã còn ghi trong DRAFTING_TYPES."""
    from . import types as T

    return [ma for ma in loai_bat() if T.LOAI[ma].co_mau]
