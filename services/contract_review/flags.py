"""Cờ bật/tắt hành vi mới (03-thiet-ke.md mục 10). Đọc lúc gọi, không lúc import, để đổi được khi chạy eval/test."""
from __future__ import annotations

import os

QUOTE_CHECK = "DOC_REVIEW_QUOTE_CHECK"     # kiểm câu trích của rủi ro theo offset (bước 2)
RANDOM_TAG = "DOC_REVIEW_RANDOM_TAG"       # thẻ bọc hợp đồng ngẫu nhiên mỗi lượt (bước 2)
PII_MASK = "DOC_REVIEW_PII_MASK"           # che dữ liệu cá nhân trước LLM/tra cứu/web (bước 3)
V2 = "DOC_REVIEW_V2"                       # /review/prepare, chọn bên, result v2 (bước 4)
RULES = "DOC_REVIEW_RULES"                 # tầng luật bằng code, cần V2 (bước 5)
PARTY_RISK = "DOC_REVIEW_PARTY_RISK"       # tầng bất lợi theo bên người dùng, cần V2 (bước 7)
SCOPED_SEARCH = "DOC_REVIEW_SCOPED_SEARCH" # chấm lại kết quả tra cứu theo phạm vi loại HĐ, cần V2 (bước 7b)
EFFECTIVE_DATE = "DOC_REVIEW_EFFECTIVE_DATE"  # hiệu lực căn cứ theo ngày ký, cần V2 (bước 8)
CHECKLIST = "DOC_REVIEW_CHECKLIST"         # tầng danh mục thiếu/yếu thay thieu_sot tự do, cần V2 (bước 6)
TYPE_GATE = "DOC_REVIEW_TYPE_GATE"         # chỉ rà soát loại ho_tro: true; loại khác → chua_ho_tro, cần V2 (bước 4e)
CHAT_CONTEXT = "DOC_REVIEW_CHAT_CONTEXT"   # hỏi về hợp đồng trong chat: review_id, tool hợp đồng, con trỏ bộ nhớ (bước 4c)
CHAT_INTAKE = "DOC_REVIEW_CHAT_INTAKE"     # ô chat nhận file/link/chữ dài, nhận diện hợp đồng (bước 4d); cần V2 và CHAT_CONTEXT
REMEDIES = "DOC_REVIEW_REMEDIES"           # hướng xử lý theo tình trạng HĐ + câu sửa gợi ý, cần V2 (bước 9)
BREACH_GUIDE = "DOC_REVIEW_BREACH_GUIDE"   # tool breach_guide khi bên kia vi phạm, cần CHAT_CONTEXT (bước 9b)
HANDWRITING = "DOC_REVIEW_HANDWRITING"      # bản scan: OCR trên server, vùng viết tay cần xác nhận, cần V2 (bước 4b)
IMAGES = "DOC_REVIEW_IMAGES"                # nhận ảnh JPG/PNG, cần HANDWRITING (bước 4b)
HANDWRITING_OCR = "DOC_REVIEW_HANDWRITING_OCR"  # gợi ý chữ cho vùng viết tay bằng VietOCR local (bước 4b mục 3)


# Bước 12a: giá trị mặc định của bản deploy production (docker-compose.prod.yml ghi `${X:-1}` / `${X:-0}` theo bảng này,
# tests/test_flags_wiring.py đối chiếu). Trong code cờ vẫn mặc định tắt: test, eval và chạy cục bộ giữ nguyên nghĩa
# "tắt hết thì như hiện tại"; production tắt nhanh một cờ bằng =0 trong .env.prod rồi `up -d backend`.
# Để tắt ở production, kèm lý do:
#   RANDOM_TAG        chưa qua eval (04-ke-hoach.md bước 2)
#   HANDWRITING_OCR   cần model VietOCR mount ở VIETOCR_MODEL_DIR; production chưa có model (thư mục mount rỗng)
#   IMAGES            nhận ảnh JPG/PNG là đường vào mới; bật cùng NEXT_PUBLIC_REVIEW_IMAGES khi chủ repo quyết định
MAC_DINH_PRODUCTION: dict[str, bool] = {
    QUOTE_CHECK: True, RANDOM_TAG: False, PII_MASK: True, V2: True, RULES: True, PARTY_RISK: True,
    SCOPED_SEARCH: True, EFFECTIVE_DATE: True, CHECKLIST: True, TYPE_GATE: True, CHAT_CONTEXT: True,
    CHAT_INTAKE: True, REMEDIES: True, BREACH_GUIDE: True, HANDWRITING: True, IMAGES: False, HANDWRITING_OCR: False,
}


def on(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in ("1", "true", "yes", "on")


def chat_intake() -> bool:
    """Bước 4d chạy khi bật cả ba: luồng rà soát v2 (bản nháp, chọn bên) và các chốt chat của bước 4c."""
    return on(CHAT_INTAKE) and on(V2) and on(CHAT_CONTEXT)
