# Prompt khởi động session

Mở Claude Code ở thư mục gốc repo, dán nguyên khối dưới đây.

---

```text
Mình muốn thêm chức năng soạn thảo văn bản pháp luật cho cá nhân ngay trong chat: người dùng nhắn muốn soạn gì, bot
hiện thẻ có các trường cần điền ngay trong tin nhắn, điền sẵn phần đã biết; yêu cầu nhập nhằng thì phải làm rõ bằng nút
chọn, người dùng xác nhận rồi mới hiện thẻ điền.

Đặc tả ở docs/specs/drafting-v1/ (README, 01 đến 06). Làm theo thứ tự:

1. Đọc hết đặc tả, rồi đọc: agents/quick_agent.py, agents/pipeline.py, đoạn /rag/stream và /rag/chat trong rag_api.py,
   services/contract_review/{intake,flags,pii,contract_types,breach}.py, scopes/*.yaml, rules/dan_su.yaml,
   services/memory_manager.py, frontend: app/chat/page.tsx (onSend), components/chat/{IntakeCard,MessageRow}.tsx,
   lib/{review-intake,review-chat,review-v2}.ts, tests/test_flags_wiring.py.
2. Đối chiếu 01-hien-trang.md với code. Chỗ nào sai hoặc cũ thì liệt kê, đề xuất sửa đặc tả, chưa sửa code.
3. Các điểm ở mục "Đã chốt" của 04-ke-hoach.md: làm theo, không hỏi lại.
4. Trình bày kế hoạch cho đúng BƯỚC 1 (script chấm + mở rộng bộ câu thử + số mốc). Dừng lại chờ mình đồng ý.

Quy tắc:
- Mỗi bước là một nhánh, một PR; xong thì báo kết quả và chờ. Hỏi trước khi commit, push, mở PR, chạy eval gọi LLM thật.
- LLM không viết điều khoản. LLM chỉ nhận diện yêu cầu khi tầng code chưa rõ; code quyết định nhánh.
- Nhập nhằng thì không được hiện thẻ điền trước khi người dùng chọn.
- Giá trị người dùng điền trong thẻ không được rời trình duyệt, trừ khi họ bấm rà soát, hoặc đã đồng ý lưu vào tài khoản
  (bước 4b; khi đó cũng không gửi thông tin nhận dạng của bên kia). Phần điền dở không bao giờ rời trình duyệt. Viết test spy cho việc này trước khi viết
  giao diện.
- pii.mask bỏ sót tên trong câu chat thường: không coi nó là đủ ở bước nhận diện.
- Không chép số điều, ngưỡng hay nguyên văn luật từ trí nhớ: mở kho Pháp Điển hoặc văn bản chính thức, ghi nguồn và
  ngày. Chưa xác minh được thì để trống và báo mình, nhất là ban_xe và thue_nha.
- Không đọc tập holdout trước khi làm xong intent.py; không chỉnh từ khoá theo holdout, không nới ngưỡng, không sửa nhãn
  để qua cổng.
- Bạn làm phần đối chiếu nguồn luật (ai_doi_chieu), không tự ghi chu_du_an_duyet hay nguoi_duyet (đưa
  mẫu và bảng đối chiếu cho mình đọc, mình duyệt từng mẫu), không ghi mẫu là "đã duyệt pháp lý".
- Mọi hành vi sau cờ mặc định tắt; tắt cờ thì toàn bộ test cũ xanh mà không sửa kỳ vọng.
- Chạy toàn bộ pytest và npm test trước khi báo xong; ghi lệnh và số test vào mô tả PR.
- Commit và PR không thêm Co-Authored-By hay footer "Generated with Claude Code".
- Trả lời mình bằng tiếng Việt.
```
