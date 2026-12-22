# Rà soát hợp đồng v2 (cho người dùng thông thường)

Bộ đặc tả nâng cấp chức năng rà soát văn bản đang có (`services/doc_review.py`, trang `/review`) thành rà soát hợp
đồng đáng tin hơn cho người dùng phổ thông. Luồng mục tiêu: người dùng gửi **hợp đồng bất kỳ** → hệ thống nhận loại
hợp đồng → rà soát (loại đang hỗ trợ thì đủ các tầng; chưa chắc loại thì hỏi người dùng xác nhận trong chat; loại chưa hỗ trợ
thì báo "chưa hỗ trợ" và chỉ cho hỏi đáp) → người dùng **hỏi tiếp
bot** về hợp đồng đó hoặc về pháp luật trong cùng chat. Rút kinh nghiệm từ dự án P-030 (BO-03 Legal Contract Agent, rà soát hợp
đồng cho phòng pháp chế), **bỏ toàn bộ phần chia vai trò / duyệt / giao việc** của P-030.

| File | Nội dung |
|---|---|
| [KICKOFF_PROMPT.md](KICKOFF_PROMPT.md) | Prompt dán vào session Claude Code đầu tiên ở thư mục này |
| [01-hien-trang.md](01-hien-trang.md) | Bản hiện có làm được gì, thiếu gì (đọc từ code ngày 16/12/2026, commit `47c35d8`) |
| [02-yeu-cau.md](02-yeu-cau.md) | Mục tiêu, người dùng, phạm vi, câu chuyện người dùng, tiêu chí chấp nhận |
| [03-thiet-ke.md](03-thiet-ke.md) | Pipeline v2, khuôn dữ liệu phát hiện, bất biến, cờ bật/tắt |
| [04-ke-hoach.md](04-ke-hoach.md) | Chia việc thành từng PR nhỏ, thứ tự, điều kiện xong |
| [05-eval.md](05-eval.md) | Bộ eval có nhãn, chỉ số, cổng chặn hồi quy |
| [06-checklist.md](06-checklist.md) | Tầng danh mục (thiếu/yếu) theo mẫu tầng 2 của P-030: YAML yếu tố, prompt, verifier, eval |

## Nguyên tắc xuyên suốt (tóm tắt)

1. **Code là nguồn sự thật.** Tài liệu này mô tả ý định; khi lệch với code thì đọc code, rồi sửa tài liệu.
2. **LLM bóc tách, code tính toán, code kiểm chứng.** Không để LLM tự cộng trừ tiền/ngày hay tự so ngưỡng luật.
3. **Căn cứ chỉ lấy từ kho** (Pháp Điển hoặc nguồn web đã lọc), LLM chỉ chọn mã, không tự viết nguyên văn luật.
4. **Câu trích từ hợp đồng phải có thật**, kiểm bằng code theo vị trí (offset) trong văn bản.
5. **Văn bản hợp đồng là dữ liệu không tin cậy**: bọc thẻ, không làm theo chỉ dẫn nằm trong hợp đồng.
6. **Kết quả chỉ để tham khảo**, không kết luận "hợp đồng an toàn"; luôn có lời miễn trừ.
7. **Mọi thay đổi hành vi nằm sau biến môi trường**, mặc định tắt; tắt hết thì `/review` chạy y như bản hiện tại.
8. **Có eval trước và sau** cho mọi PR đổi prompt, luồng rà soát hay cách tra cứu.
9. **Chữ viết tay không được tin mặc định**: vùng viết tay/đọc kém phải được người dùng xác nhận; giá trị chưa xác nhận
   không làm căn cứ kết luận "trái luật". OCR chỉ chạy trên máy chủ của mình, không gửi ảnh ra ngoài. **Trước khi
   làm bất cứ việc gì về OCR/chữ viết tay, đọc `services/lawdata/pdf_extract.py` và các chỗ gọi nó** (xem
   `03-thiet-ke.md` mục 9).
