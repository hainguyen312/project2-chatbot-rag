# Prompt khởi động session

Mở Claude Code ở `C:\Users\Admin\Desktop\project2-chatbot-rag`, dán nguyên khối dưới đây.

---

```text
Mình muốn nâng cấp chức năng rà soát văn bản đang có (services/doc_review.py, trang /review) thành rà soát hợp đồng
cho người dùng thông thường: một vai trò duy nhất, không chia vai trò, không có luồng duyệt.

Đặc tả nằm ở docs/specs/contract-review-v2/ (README, 01-hien-trang, 02-yeu-cau, 03-thiet-ke, 04-ke-hoach, 05-eval,
06-checklist).
Làm theo thứ tự:

1. Đọc hết bộ đặc tả, rồi đọc code liên quan: services/doc_review.py, services/review_history.py, đoạn /review trong
   rag_api.py, services/agentic_rag.py (vector_search, web_verify_reason, hit_to_llm_item), services/lawdata/store.py
   (bảng vanban), services/lawdata/pdf_extract.py (OCR PaddleOCR), services/evalhub/suites.py, frontend/src/app/review/page.tsx, tests/test_doc_review.py.
2. Đối chiếu 01-hien-trang.md với code. Chỗ nào đặc tả sai hoặc đã cũ thì liệt kê ra (code là nguồn sự thật), đề xuất
   sửa đặc tả, chưa sửa code.
3. Trả lời mình: kế hoạch chi tiết cho đúng BƯỚC 1 trong 04-ke-hoach.md (eval có nhãn + số mốc của bản hiện tại):
   file sẽ tạo, cấu trúc case, 3 case mẫu viết sẵn để mình duyệt cách gán nhãn, lệnh chạy, ước tính chi phí gọi API
   cho một lượt eval. Dừng lại chờ mình đồng ý.

Quy tắc làm việc:
- Mỗi bước trong 04-ke-hoach.md là một nhánh, một PR. Chỉ làm bước mình đã đồng ý; xong thì báo kết quả và chờ.
- Hỏi mình trước khi commit, push, mở PR, chạy thứ gì tốn tiền API nhiều (eval có gọi LLM thật), hay động vào dữ
  liệu Milvus/Neo4j/MySQL/Mongo.
- Trong repo đang có sửa đổi chưa commit của mình (phần usage_meter, cả trong doc_review.py và rag_api.py). Không
  ghi đè, không stash, không commit hộ; nếu bước nào cần sửa các file đó thì báo trước.
- Mọi hành vi mới nằm sau biến môi trường mặc định tắt (danh sách ở 03-thiet-ke.md mục 10). Tắt hết thì /review chạy
  như hiện tại và tests/test_doc_review.py, tests/test_review_history.py xanh mà không sửa kỳ vọng.
- LLM chỉ bóc tách và chọn mã căn cứ; mọi phép so ngưỡng, cộng trừ tiền/ngày làm bằng code có unit test.
- Không viết nguyên văn điều luật hay số điều từ trí nhớ vào code/rule: mở kho Pháp Điển để xác minh; kho không có
  thì để rule đó lại và ghi lý do.
- Chữ viết tay: không tin chữ OCR của vùng viết tay; giá trị chưa được người dùng xác nhận không được làm căn cứ
  kết luận "trái luật". Không gửi ảnh lên OCR đám mây hay mô hình thị giác bên thứ ba.
- Trước khi làm bất cứ việc gì về OCR/chữ viết tay: đọc services/lawdata/pdf_extract.py và các chỗ gọi nó
  (services/doc_review.py text_from_bytes, services/lawdata/staging.py), tóm tắt hành vi hiện tại cho mình trước khi
  viết code. Không đổi hành vi extract_pdf mà luồng nạp văn bản luật đang dùng; thêm test khoá hành vi cũ trước khi
  sửa (hiện chưa có test nào).
- Tầng danh mục (thiếu/yếu) làm theo 06-checklist.md: LLM chỉ đề xuất, code định vị câu trích và kiểm yếu tố bằng
  regex theo vai trò; mức yếu tố trong YAML là đề xuất, hỏi mình chốt trước khi viết code; gắn nhãn eval (bước 6a)
  trước khi viết verifier.
- Dữ liệu cá nhân không đi ra ngoài (LLM, embedding, Tavily, log). Dữ liệu eval chỉ là bán tổng hợp, PII giả.
- PR đổi prompt, luồng rà soát hay tra cứu phải kèm bảng eval trước/sau; không nới ngưỡng, không sửa nhãn để qua cổng.
- Chạy toàn bộ pytest trước khi báo xong, ghi lệnh và số test vào mô tả PR.
- Commit và PR không thêm dòng Co-Authored-By hay footer "Generated with Claude Code".
- Trả lời mình bằng tiếng Việt.
```
