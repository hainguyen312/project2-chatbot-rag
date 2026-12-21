# 01. Hiện trạng chức năng rà soát (đọc từ code)

Đọc ngày 16/12/2026 trên `main` = `origin/main` = `47c35d8`. Lúc đọc, máy có sửa đổi chưa commit ở 12 file (phần đo
chi phí `usage_meter`, cả `services/doc_review.py` và `rag_api.py`): đó là việc đang làm dở của chủ repo, **không
được ghi đè hay commit hộ**. Session mới phải đọc lại code trước khi tin bảng dưới đây.

## 1. Đã có

| Phần | Ở đâu | Làm gì |
|---|---|---|
| API | `rag_api.py` `POST /review/analyze` (SSE) | Nhận file PDF/DOCX/TXT, link, hoặc chữ dán; quota `question_quota`; sự kiện `status{extract,analyze,search,verify}` → `result` \| `error` |
| Lấy chữ | `doc_review.text_from_bytes`, `fetch_link` | PDF qua `services/lawdata/pdf_extract.py` (OCR PaddleOCR nếu có cài), DOCX bằng thư viện chuẩn, HTML, Google Docs công khai; chống SSRF theo từng chặng redirect; giới hạn 15 MB, cắt 60.000 ký tự |
| Bước 1 LLM | `analyze_document`, prompt `_ANALYZE_SYSTEM` | Một lời gọi trả JSON: loại văn bản, các bên, tóm tắt, ý chính, ≤ 8 rủi ro (mỗi rủi ro có `truy_van` và `ten_dieu_luat` để tra), `thieu_sot` (tự do) |
| Tra cứu | `search_for_risks` | Mỗi rủi ro 2 truy vấn `vector_search` (hybrid Milvus + BM25 + Neo4j + rerank), gộp theo `mapc`; tra web Tavily theo cùng quy tắc với chat (`web_verify_reason`) |
| Bước 2 LLM | `verify_risks`, prompt `_VERIFY_SYSTEM` | Đối chiếu từng rủi ro với ứng viên mã ngắn `N1..Nk`; kết luận `vi_pham / rui_ro / chua_du_can_cu / khong_van_de` |
| Kiểm chứng bằng code | `verify_risks`, `quote_in_source`, `unverified_mentions`, `promote_phapdien` | Căn cứ phải thuộc ứng viên của chính rủi ro đó; đoạn trích luật phải khớp nguyên văn (≥ 85%); "vi phạm" chỉ dựa trên web độ tin cậy vừa → hạ thành "rủi ro"; điều luật nhắc trong lời giải thích mà không nằm trong căn cứ → gắn cờ `ngoai_can_cu` |
| Lịch sử | `services/review_history.py` (MongoDB + GridFS) | Lưu file gốc, toàn văn và kết quả theo `user_id` (mặc định `save=true` ở giao diện); xem, tải file, xoá một/xoá hết; gắn lại khi người dùng ẩn danh đăng nhập |
| Giao diện | `frontend/src/app/review/page.tsx` | Hiển thị tóm tắt, ý chính, cảnh báo + căn cứ (dùng lại panel "Căn cứ pháp lý" của chat), mục "cần xem lại", thiếu sót, lời miễn trừ |
| Test | `tests/test_doc_review.py` (~30 test), `tests/test_review_history.py` | Lấy chữ, SSRF, căn cứ bịa bị loại, đoạn trích bịa bị bỏ, web vs Pháp Điển, lỗi JSON |

Dữ liệu hiệu lực đã có: hit Pháp Điển có `hieu_luc.ghi_chu`; bảng MySQL `vanban` có `trang_thai`, `hieu_luc_tu`,
`hieu_luc_den`, `thay_the_boi` (`services/lawdata/store.py`); `vector_search` hạ điểm điều bị bãi bỏ (×0.4).

## 2. Khoảng trống (so với cách làm của P-030)

| # | Khoảng trống | Hệ quả cho người dùng | Mức |
|---|---|---|---|
| G1 | **Câu trích từ hợp đồng (`trich_dan`) không được kiểm** có thật trong văn bản; không có vị trí (offset) | LLM có thể "trích" câu không có trong hợp đồng; giao diện không tô sáng được đúng chỗ | Cao |
| G2 | **Không có tầng luật tính bằng code** (mức phạt, lãi suất, thử việc, thời hạn…). LLM tự so ngưỡng | Sai số, kết quả dao động giữa các lần chạy; không test được | Cao |
| G3 | **Không biết người dùng là bên nào** | "Bất lợi" luôn là bất lợi cho ai? Người thuê nhà và chủ nhà cần cảnh báo khác nhau | Cao |
| G4 | **Dữ liệu cá nhân gửi thẳng lên LLM** (họ tên, CCCD, địa chỉ, số tài khoản, SĐT) và lưu nguyên văn + file gốc vào Mongo | Rủi ro riêng tư lớn với người dùng phổ thông | Cao |
| G5 | **Không lọc hiệu lực theo ngày ký** hợp đồng; chỉ dặn LLM "bỏ điều hết hiệu lực" | Hợp đồng ký năm 2018 có thể bị đối chiếu với luật 2024 hoặc ngược lại | Trung bình |
| G6 | **Thiếu sót do LLM tự liệt kê**, không có danh mục nội dung bắt buộc theo loại hợp đồng | Không ổn định, không có căn cứ cho mục "thiếu" | Trung bình |
| G7 | **Không có eval có nhãn** cho rà soát (evalhub chỉ có retrieval, tool-call, memory, ngoại lệ) | Không đo được sửa prompt làm tốt hơn hay tệ hơn | Cao |
| G8 | **Đề xuất sửa chỉ là lời khuyên chung** (`khuyen_nghi`), không có câu thay thế cụ thể | Người dùng không biết sửa câu chữ thế nào để gửi lại đối tác | Trung bình |
| G9 | Không tách Điều/Khoản; một lời gọi LLM cho cả văn bản dài 60k ký tự | Bỏ sót điều khoản ở cuối; khó trỏ chính xác | Trung bình |
| G10 | Không hỏi tiếp được về hợp đồng vừa rà soát trong chat: `/review` và `/rag/chat` tách hẳn, agent chat không có tool đọc hợp đồng hay kết quả rà soát | Người dùng phổ thông thường cần hỏi "vậy tôi nên làm gì?", "Điều 5 nghĩa là gì?" | Trung bình |
| G13 | Prompt v1 không biết loại hợp đồng nào được hỗ trợ: mọi hợp đồng rà soát giống nhau, không nói rõ đã kiểm tới đâu | Hợp đồng loại "lạ" vẫn có thể bị gán rule/căn cứ của loại khác (vd trần phạt của Luật Thương mại cho vay dân sự, đo ở mốc bước 1) | Trung bình |
| G11 | Thẻ bọc hợp đồng cố định `<van_ban>`; hợp đồng có thể chứa `</van_ban>` để thoát thẻ | Lỗ hổng prompt injection | Trung bình |
| G12 | **Chữ viết tay**: không nhận ảnh chụp (giao diện chỉ cho `.pdf,.docx,.txt,.md`; `text_from_bytes` từ chối content-type ảnh, nhưng nếu thiếu content-type thì giải mã byte ảnh như chữ). PDF scan **trên thực tế chưa được OCR**: `_ocr_page` gọi PaddleOCR chỉ khi import được, mà PaddleOCR không có trong `requirements.txt`, `Dockerfile` hay `.venv`; `text_from_bytes` còn lọc bỏ cảnh báo "Cài PaddleOCR". Kể cả khi cài, `_ocr_page` **bỏ mất độ tin cậy và toạ độ từng dòng** (chỉ lấy chữ). Không đánh dấu chỗ điền tay/sửa tay; chữ OCR đọc sai sẽ đi thẳng vào LLM như sự thật. `extract_pdf` dùng chung với công cụ nạp văn bản luật (`services/lawdata/staging.py`) và chưa có test | Giấy vay tiền, biên nhận đặt cọc, hợp đồng mẫu điền tay (số tiền, ngày, lãi suất) bị đọc sai mà người dùng không biết; kết luận "trái luật" dựa trên con số OCR bịa | Cao |

Số đo từ P-030 (ADR 006, bộ 24 ảnh, 174 ô điền tay bán tổng hợp): Tesseract `vie` đọc đúng **0/300** ô điền tay,
VietOCR gốc CER khoảng 51%, và hay sai theo kiểu **trông hợp lệ** (số sai nhưng đúng định dạng). Chưa đo PaddleOCR
trên chữ tay tiếng Việt; không được giả định nó tốt hơn khi chưa đo.

## 3. Những gì P-030 có mà **không** mang sang

Chia vai trò chuyên viên/trưởng phòng, máy trạng thái hồ sơ và duyệt, giao việc, không tự duyệt, playbook tổ chức,
theo dõi Công báo tự động, so sánh phiên bản, soạn dự thảo từ mẫu, ẩn danh trên trình duyệt (ADR 004), hàng đợi job
Postgres. Người dùng ở đây là một cá nhân tự rà soát hợp đồng của mình.
