"""
Đếm tên loại hợp đồng chưa hỗ trợ theo tháng (03-thiet-ke.md mục 12), để chọn loại làm tiếp.

Chỉ lưu tên loại đã chuẩn hoá và số lần: không lưu nội dung hợp đồng, không gắn người dùng. Tên loại lấy từ gợi ý
trên bản đã che (LLM hoặc tiêu đề) hoặc người dùng gõ, nên trước khi lưu còn được lọc: bỏ nhãn che, bỏ chữ số, cắt
ngắn, chỉ nhận tên bắt đầu bằng "hợp đồng"; tên khác gộp vào "khác".

Có MONGODB_URI → collection `review_unsupported_types` ({thang, ten, n}); không có (dev, test) → bộ nhớ tiến trình.
"""
from __future__ import annotations

import os
import re
import threading
import unicodedata
from collections import Counter
from datetime import date
from typing import Any, Optional

COLLECTION = "review_unsupported_types"
MAX_LEN = 60
KHAC = "khác"
_LABEL = re.compile(r"\[?\b[A-Z_]+_\d{1,3}\b\]?")


def chuan_ten(ten: Optional[str]) -> str:
    """"Hợp đồng gia công [DOANH_NGHIEP_1] số 12" → "hợp đồng gia công". Không phải tên loại → "khác"."""
    s = unicodedata.normalize("NFC", ten or "")
    s = _LABEL.sub(" ", s)
    s = re.sub(r"[\d#/\\.,;:()\[\]{}\"'“”–—-]+", " ", s)
    s = " ".join(s.lower().split())
    if not s.startswith("hợp đồng") or len(s) <= len("hợp đồng"):
        return KHAC
    s = s[:MAX_LEN].rsplit(" ", 1)[0] if len(s) > MAX_LEN else s
    for tu in (" số", " ngày", " giữa", " với", " về việc"):       # đuôi thường gặp sau tên loại
        i = s.find(tu, len("hợp đồng"))
        if i > 0:
            s = s[:i]
    return s.strip() or KHAC


def thang(today: Optional[date] = None) -> str:
    return (today or date.today()).strftime("%Y-%m")


class MemoryStats:
    def __init__(self) -> None:
        self._c: Counter[tuple[str, str]] = Counter()
        self._lock = threading.Lock()

    def record(self, ten: Optional[str], today: Optional[date] = None) -> str:
        key = (thang(today), chuan_ten(ten))
        with self._lock:
            self._c[key] += 1
        return key[1]

    def list(self, months: int = 6) -> list[dict[str, Any]]:
        with self._lock:
            rows = [{"thang": t, "ten": n, "so_lan": c} for (t, n), c in self._c.items()]
        keep = sorted({r["thang"] for r in rows}, reverse=True)[:months]
        return sorted((r for r in rows if r["thang"] in keep), key=lambda r: (r["thang"], -r["so_lan"], r["ten"]))


class MongoStats:
    def __init__(self, collection: Any):
        self.col = collection

    @classmethod
    def from_env(cls) -> Optional["MongoStats"]:
        uri = os.getenv("MONGODB_URI", "").strip()
        if not uri:
            return None
        from pymongo import MongoClient

        col = MongoClient(uri, serverSelectionTimeoutMS=10000)[os.getenv("MONGODB_DB") or "chatbot_rag"][COLLECTION]
        try:
            col.create_index([("thang", 1), ("ten", 1)], unique=True)
        except Exception as e:
            print(f"[ReviewUnsupported] Không tạo được index: {type(e).__name__}")
        return cls(col)

    def record(self, ten: Optional[str], today: Optional[date] = None) -> str:
        t, n = thang(today), chuan_ten(ten)
        self.col.update_one({"thang": t, "ten": n}, {"$inc": {"so_lan": 1}}, upsert=True)
        return n

    def list(self, months: int = 6) -> list[dict[str, Any]]:
        keep = sorted(self.col.distinct("thang"), reverse=True)[:months]
        rows = [{"thang": d["thang"], "ten": d["ten"], "so_lan": int(d.get("so_lan", 0))}
                for d in self.col.find({"thang": {"$in": keep}}, {"_id": 0})]
        return sorted(rows, key=lambda r: (r["thang"], -r["so_lan"], r["ten"]))
