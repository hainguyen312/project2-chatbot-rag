"""
Tên thẻ bọc hợp đồng trong prompt (03-thiet-ke.md mục 8).

Cờ DOC_REVIEW_RANDOM_TAG tắt → "van_ban" như bản hiện tại.
Bật → "hop_dong_" + 32 hex đầu của HMAC-SHA256(DOC_REVIEW_TAG_KEY, sha256(văn bản)):
- cùng văn bản → cùng thẻ (prompt ổn định, replay của eval dùng được);
- không có khoá thì không đoán được thẻ; sửa văn bản để chèn thẻ đóng thì thẻ đổi theo.
Thiếu khoá → uuid4 mỗi lượt, cảnh báo một lần mỗi tiến trình (không in giá trị khoá).
"""
from __future__ import annotations

import hashlib
import hmac
import os
import uuid

from services.contract_review import flags

KEY_ENV = "DOC_REVIEW_TAG_KEY"
_warned = False


def doc_tag(text: str) -> str:
    global _warned
    if not flags.on(flags.RANDOM_TAG):
        return "van_ban"
    key = os.getenv(KEY_ENV, "")
    if not key:
        if not _warned:
            print(f"[DocReview] thiếu {KEY_ENV}: thẻ bọc dùng uuid4 mỗi lượt, replay eval không dùng được")
            _warned = True
        return f"hop_dong_{uuid.uuid4().hex}"
    digest = hashlib.sha256((text or "").encode("utf-8")).digest()
    return "hop_dong_" + hmac.new(key.encode("utf-8"), digest, hashlib.sha256).hexdigest()[:32]
