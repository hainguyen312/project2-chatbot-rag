# Soạn thảo văn bản trong chat (v1)

Người dùng cá nhân nhắn "tôi muốn soạn hợp đồng cho vay" → bot trả một **thẻ xác nhận soạn thảo** có các trường cần
điền, điền sẵn những gì đã biết → người dùng sửa/điền ngay trong tin nhắn → bấm tạo thì bản xem trước mở ở khung bên phải, tải Word, rà soát, lưu lại được.
Yêu cầu nhập nhằng thì bot **làm rõ bằng nút chọn trước**, người dùng chọn xong mới hiện thẻ điền.

| File | Nội dung |
|---|---|
| [KICKOFF_PROMPT.md](KICKOFF_PROMPT.md) | Prompt dán vào session Claude Code đầu tiên |
| [01-hien-trang.md](01-hien-trang.md) | Code đang có gì dùng được, chỗ nào cản (đọc ở `bfd5cfd`, 23/12/2026) |
| [02-yeu-cau.md](02-yeu-cau.md) | Phạm vi, câu chuyện người dùng, tiêu chí chấp nhận |
| [03-thiet-ke.md](03-thiet-ke.md) | Luồng, nhận diện, thẻ, dữ liệu cá nhân, dựng văn bản, cờ, khung xem trước (mục 11), lưu trữ (mục 12), lịch sử soạn thảo (mục 14) |
| [04-ke-hoach.md](04-ke-hoach.md) | Chia PR, điều kiện xong |
| [05-eval.md](05-eval.md) | Bộ câu thử, chỉ số, cổng |
| [06-van-ban.md](06-van-ban.md) | Từng loại văn bản: trường, điều khoản, luật kiểm, căn cứ cần xác minh |
| [07-sua-bang-loi.md](07-sua-bang-loi.md) | Bước 6: chặn thông tin cá nhân ở ô chat, sửa ô bằng lời |
| [08-loai-chua-co-mau.md](08-loai-chua-co-mau.md) | Bước 8: loại chưa có mẫu thì hướng dẫn gì (đã chốt 24/12/2026) |
| [09-cau-chu-huong-dan.md](09-cau-chu-huong-dan.md) | Toàn bộ câu chữ hướng dẫn kèm trích luật, để chủ dự án duyệt (sinh từ YAML) |
| [10-sua-file-tai-len.md](10-sua-file-tai-len.md) | Sửa nội dung file gửi vào ô chat: file do VNLaw tạo, và file khác (cờ `DRAFTING_IMPORT`) |

## Nguyên tắc

1. **Mẫu do người duyệt, code điền, LLM chỉ hiểu yêu cầu.** LLM không viết điều khoản.
2. **Không chắc thì hỏi, không đoán.** Từ hai loại trở lên → nút chọn. Bấm nút là xác nhận.
3. **Giá trị trong thẻ không rời trình duyệt**, trừ hai việc do người dùng chọn: bấm "Rà soát bản này", hoặc đã chọn "Lưu
   vào tài khoản" rồi bấm tạo văn bản. Ngoại lệ thứ ba, sau cờ `DRAFTING_IMPORT`: sửa file không do VNLaw tạo thì file được gửi
   lên máy chủ để đọc, có báo trước, mô hình chỉ thấy bản đã che (`10-sua-file-tai-len.md`). Phần đang điền dở không bao giờ rời trình duyệt. LLM không thấy giá trị trong hai
   trường hợp đầu.
4. **Thiếu thì chừa dòng chấm, không bịa.** Chỉ chặn khi thiếu thứ làm văn bản vô nghĩa.
5. **Một nguồn cho mỗi con số luật**: lấy từ `services/contract_review/rules/*.yaml`, không chép sang chỗ khác.
6. **Căn cứ phải mở nguyên văn mới dùng** (kho Pháp Điển, hoặc văn bản chính thức khi kho chưa có và ghi rõ nguồn).
7. **Bản nháp, không phải tư vấn.** Văn bản buộc công chứng/chứng thực mà ngoài phạm vi thì chỉ hướng dẫn thủ tục.
8. **Sau cờ, mặc định tắt**; tắt cờ thì chat chạy y như hiện tại.
