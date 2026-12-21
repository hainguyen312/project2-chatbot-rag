"""
Bản nháp giữa `POST /review/prepare` và `POST /review/analyze` (03-thiet-ke.md mục 1): chỉ văn bản ĐÃ CHE + trường đã
bóc, hết hạn sau 30 phút. Bảng ánh xạ nhãn → giá trị thật KHÔNG nằm ở đây (trả cho trình duyệt giữ, mục 5).

Có MONGODB_URI → collection `review_drafts` với TTL index; không có (dev, test) → bộ nhớ tiến trình.
"""
from __future__ import annotations

import os
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

TTL_S = 30 * 60
COLLECTION = "review_drafts"


class MemoryDrafts:
    def __init__(self, ttl_s: int = TTL_S):
        self.ttl_s = ttl_s
        self._d: dict[str, tuple[float, dict[str, Any]]] = {}
        self._lock = threading.Lock()

    def put(self, owner: str, doc: dict[str, Any]) -> str:
        did = uuid.uuid4().hex
        with self._lock:
            now = time.monotonic()
            for k in [k for k, (t, _) in self._d.items() if now - t > self.ttl_s]:
                del self._d[k]
            self._d[did] = (now, {**doc, "user_id": owner})
        return did

    def get(self, owner: str, did: str) -> Optional[dict[str, Any]]:
        with self._lock:
            hit = self._d.get(did)
        if not hit or time.monotonic() - hit[0] > self.ttl_s or hit[1].get("user_id") != owner:
            return None
        return hit[1]


class MongoDrafts:
    def __init__(self, collection: Any, ttl_s: int = TTL_S):
        self.col = collection
        self.ttl_s = ttl_s

    @classmethod
    def from_env(cls) -> Optional["MongoDrafts"]:
        uri = os.getenv("MONGODB_URI", "").strip()
        if not uri:
            return None
        from pymongo import MongoClient

        col = MongoClient(uri, serverSelectionTimeoutMS=10000)[os.getenv("MONGODB_DB") or "chatbot_rag"][COLLECTION]
        try:
            col.create_index("created_at", expireAfterSeconds=TTL_S)
        except Exception as e:
            print(f"[ReviewDrafts] Không tạo được TTL index: {type(e).__name__}")
        return cls(col)

    def put(self, owner: str, doc: dict[str, Any]) -> str:
        did = uuid.uuid4().hex
        self.col.insert_one({**doc, "_id": did, "user_id": owner, "created_at": datetime.now(timezone.utc)})
        return did

    def get(self, owner: str, did: str) -> Optional[dict[str, Any]]:
        d = self.col.find_one({"_id": did, "user_id": owner})
        if not d:
            return None
        created = d.get("created_at")
        if created is not None:   # TTL của Mongo dọn theo chu kỳ ~60 s: tự kiểm hạn
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) - created > timedelta(seconds=self.ttl_s):
                return None
        return d
