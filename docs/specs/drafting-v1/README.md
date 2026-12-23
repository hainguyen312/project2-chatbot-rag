# Soạn thảo văn bản trong chat (v1)

Người dùng cá nhân nhắn "tôi muốn soạn hợp đồng cho vay" → bot trả một **thẻ xác nhận soạn thảo** có các trường cần
điền, điền sẵn những gì đã biết → người dùng sửa/điền ngay trong tin nhắn → xem trước, tải Word, rà soát được luôn.
Yêu cầu nhập nhằng thì bot **làm rõ bằng nút chọn trước**, người dùng chọn xong mới hiện thẻ điền.

| File | Nội dung |
|---|---|
| [KICKOFF_PROMPT.md](KICKOFF_PROMPT.md) | Prompt dán vào session Claude Code đầu tiên |
| [01-hien-trang.md](01-hien-trang.md) | Code đang có gì dùng được, chỗ nào cản (đọc ở `bfd5cfd`, 23/12/2026) |
| [02-yeu-cau.md](02-yeu-cau.md) | Phạm vi, câu chuyện người dùng, tiêu chí chấp nhận |
| [03-thiet-ke.md](03-thiet-ke.md) | Luồng, nhận diện, thẻ, dữ liệu cá nhân, dựng văn bản, cờ |
| [04-ke-hoach.md](04-ke-hoach.md) | Chia PR, điều kiện xong |
| [05-eval.md](05-eval.md) | Bộ câu thử, chỉ số, cổng |
| [06-van-ban.md](06-van-ban.md) | Từng loại văn bản: trường, điều khoản, luật kiểm, căn cứ cần xác minh |

## Nguyên tắc

1. **Mẫu do người duyệt, code điền, LLM chỉ hiểu yêu cầu.** LLM không viết điều khoản.
2. **Không chắc thì hỏi, không đoán.** Từ hai loại trở lên → nút chọn. Bấm nút là xác nhận.
3. **Giá trị trong thẻ không rời trình duyệt** cho tới khi người dùng bấm "Rà soát bản này". Máy chủ chỉ biết loại văn
   bản, vai trò, trạng thái thẻ.
4. **Thiếu thì chừa dòng chấm, không bịa.** Chỉ chặn khi thiếu thứ làm văn bản vô nghĩa.
5. **Một nguồn cho mỗi con số luật**: lấy từ `services/contract_review/rules/*.yaml`, không chép sang chỗ khác.
6. **Căn cứ phải mở nguyên văn mới dùng** (kho Pháp Điển, hoặc văn bản chính thức khi kho chưa có và ghi rõ nguồn).
7. **Bản nháp, không phải tư vấn.** Văn bản buộc công chứng/chứng thực mà ngoài phạm vi thì chỉ hướng dẫn thủ tục.
8. **Sau cờ, mặc định tắt**; tắt cờ thì chat chạy y như hiện tại.
