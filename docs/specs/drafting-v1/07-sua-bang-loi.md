# 07. Sửa bằng lời và chặn thông tin cá nhân (bước 6)

Chủ dự án chốt 24/12/2026. Mọi thứ ở đây chỉ chạy cho người trong `DRAFTING_USERS`; người ngoài thì trang chat giữ nguyên từng byte.

## 1. Thứ tự xét, tất cả ở trình duyệt

Một tin nhắn đi qua các bước dưới đây **trước** khi tạo đoạn chat, đặt tên, lưu hay gửi:

1. **Hiểu trọn câu sửa** (đoạn chat có thẻ điền hoặc văn bản): hiện bảng trước → sau, không gửi gì. (PR 6.2)
2. **Có thông tin nhận dạng** mà chưa hiểu trọn: dừng và hỏi (mục 3).
3. **Câu nhờ soạn, hoặc câu trả lời khi thẻ làm rõ đang mở**, có thông tin nhận dạng: tự thay bằng nhãn rồi đi tiếp (mục 4).
4. Còn lại: chat như thường. Dấu hiệu gian (lùi ngày, giấu lãi) luôn đi xuống bước này để máy chủ từ chối như cũ.

Bộ đọc câu sửa chính nằm ở trình duyệt. Bản Python (`intent.py`, `gia_tri.py`) chỉ giữ phần đang dùng, không mở rộng; hai bản chạy chung file câu thử
`evaluation/drafting_intent/cau_sua.yaml`. Cách nói của từng ô nằm ở mã trình duyệt, **không thêm khoá vào mẫu**, để dấu duyệt của `vay` và `xac_nhan_no` còn hiệu lực.

## 2. Nhận ra thông tin nhận dạng (`frontend/src/lib/rieng-tu.ts`)

| Loại | Dấu hiệu | Bỏ chặn được bằng [Không phải, cứ gửi] |
|---|---|---|
| Căn cước, CMND, hộ chiếu, điện thoại, số tài khoản, dãy số dài | Dạng số, kể cả viết cách, chấm, gạch; hoặc dãy ngắn hơn đứng sau "căn cước", "số tài khoản"… | Không |
| Email | Dạng email | Không |
| Họ tên | Sau lời dẫn ("tên bên vay là…", "anh Bình"); hoặc họ Việt kèm tên viết hoa; "trần văn …" | Có |
| Địa chỉ | Sau lời dẫn; số nhà kèm tên đường; thôn, xóm, ấp… | Có |
| Năm sinh | Sau "sinh năm", "năm sinh" (trừ câu hỏi) | Có |
| Trùng giá trị nhận dạng đang có trên trình duyệt | So cả dạng không dấu, không khoảng trắng, ở **mọi** thẻ và văn bản của tài khoản này | Không |

Không coi là thông tin nhận dạng: số tiền, lãi, ngày tháng, số hiệu văn bản luật.

## 3. Đoạn chat đã có thẻ điền hoặc văn bản: dừng và hỏi

"Tin này có vẻ chứa … Mình chưa gửi đi." kèm đúng bản sẽ gửi nếu thay nhãn.
- [Điền vào thẻ]: giá trị vào khay của thẻ (mục 5), không gửi gì. Chỉ có văn bản thì mở thẻ sửa.
- [Gửi, thay bằng nhãn]: lưu và gửi bản đã thay.
- [Sửa lại tin]: về ô chat, chữ còn nguyên.
- [Không phải, cứ gửi]: chỉ khi mọi thứ tìm thấy đều thuộc nhóm bỏ chặn được.

Đổi đoạn chat khi đang hỏi thì hộp hỏi đóng, chữ còn trong ô chat. Giá trị đã bị chặn được nhớ trong thẻ trình duyệt, nên gửi ở đoạn chat khác vẫn bị chặn.

## 4. Câu nhờ soạn đầu tiên: tự thay, không dừng

Câu có ý soạn (động từ soạn hoặc nhờ, kèm tên giấy tờ) hoặc trả lời thẻ làm rõ: thay bằng nhãn, lưu và gửi bản đã thay, rồi báo một dòng: "Mình đã giữ lại
thông tin cá nhân trên trình duyệt của bạn." Giá trị vào khay của đoạn chat và hiện khi thẻ mở ra.

Nhãn giống bên rà soát (`[CA_NHAN_1]`, `[CCCD_1]`…), số thứ tự chạy tiếp trong cả đoạn chat, kể cả nhãn của hợp đồng đã rà soát, để một nhãn không chỉ hai người.

Ở máy chủ, nhãn được coi như một từ, không phải chỗ ngắt câu (`chuan.py`), để "hợp đồng cho [CA_NHAN_1] vay" vẫn nhận ra như câu gốc.

## 5. Khay

Cất ở `sessionStorage`, khoá `draft:<uid>:giu:<mã đoạn chat>`, xoá khi đăng xuất, đổi tài khoản, xoá đoạn chat. Thẻ điền hiện từng giá trị kèm nút cho từng ô nhận được.
**Tự điền chỉ khi chắc**: câu nói rõ là của bên nào ("bên vay là…", "của tôi" khi đã chọn vai trò), ô đang trống, và chỉ có một giá trị cho ô đó. Không thì chờ người dùng
bấm. Không bao giờ đè ô đã có giá trị.

## 6. Mọi đường gửi đều qua cùng một hàm

`chanGui()` (`frontend/src/lib/chan-gui.ts`) là cửa duy nhất, dùng chung cho trang chat và văn phòng 3D. Áp cho: gửi thường, gửi lại sau lỗi, gõ lại câu cũ, nút [Tôi đang hỏi về
pháp luật], câu hỏi kèm tệp, chữ dán, đổi đoạn chat giữa chừng, tên đoạn chat, và **lịch sử gửi kèm** (tin nhắn cũ của người dùng cũng được thay nhãn trong request).
Trang chat hiện không có nút sửa tin cũ; "sửa rồi gửi" nghĩa là gõ lại trong ô chat.

**Giọng nói:** âm thanh rời trình duyệt trước khi thành chữ. Nhắc một lần cho mỗi thẻ trước khi ghi âm; trong lúc ghi luôn có một dòng nhỏ. Chữ nhận về vào ô chat rồi mới qua bộ chặn.

## 7. Phần không chặn được

- Tên viết thường không có lời dẫn: "bình vay tôi 50 triệu".
- Số đọc bằng chữ, hoặc chia ra nhiều tin nhắn.
- Giọng nói. Tệp, văn bản dài và liên kết gửi đi rà soát (theo luồng rà soát riêng).
- Tin nhắn ở đoạn chat không có thẻ, không có văn bản và không có ý soạn: chạy như chat thường.
- Mục đích vay, nơi ký, tên ngân hàng gõ trong câu mà không hiểu trọn.
- Số tiền, lãi, ngày trong câu hỏi luật: vẫn gửi, vì cần để trả lời.
- Bản đã lưu trên máy chủ từ trước.
- Chưa hỏi được máy chủ tài khoản này có được soạn không (chờ tối đa 3 giây) và trình duyệt chưa từng thấy tài khoản được soạn: coi như người ngoài.

Giao diện nói "Mình chặn khi nhận ra thông tin cá nhân", không nói "không bao giờ gửi".

## 8. Sửa bằng lời (PR 6.2)

- **Mọi lần sửa đều hiện bảng trước → sau, kể cả ô đang trống. Chỉ nút [Đồng ý] mới áp dụng.** Gõ "ok", "đồng ý" thì nhắc bấm nút.
- Bảng luôn ghi đơn vị ("10%/năm"), nêu cả ô bị ẩn, ô mới hiện và giá trị mặc định đi kèm.
- Lãi không nói tháng hay năm: hỏi lại, trừ khi tính theo tháng sẽ vượt trần thì hiểu là năm.
- Kiểm bằng đúng hàm `kiem()` của thẻ; giá trị sai thì không có nút Đồng ý.
- **Thẻ đang điền:** đồng ý thì điền vào ô. **Văn bản đã tạo:** ra bản mới, bản cũ còn nguyên. Thiếu ô bắt buộc hoặc mẫu đã đổi phiên bản: mở thẻ điền tiếp, chưa tạo bản.
- Nhiều thay đổi: một bảng, mỗi dòng bỏ chọn được, áp dụng một lần. Phần không hiểu thì nêu ra.
- Thiếu giá trị ("giảm lãi xuống chút"), không rõ bên, một ô hai giá trị: hỏi tại chỗ, không gợi ý con số.
- Ngoài các ô có sẵn: câu trả lời viết sẵn, không tự viết điều khoản.
- Vừa sửa vừa hỏi luật: bảng sửa kèm [Hỏi luật câu này], cho xem đúng câu sẽ gửi.
- Hoàn tác: nút sau mỗi lần sửa, hoặc gõ "hoàn tác"; cả hai đều mở bảng để bấm Đồng ý. Thẻ: trả lại các ô vừa đổi, trừ ô đã sửa tay sau đó. Văn bản: thêm bản mới giống bản trước.
- Chat chỉ lưu "Yêu cầu sửa: <tên ô>" và "Đã đổi …", không lưu câu gốc hay giá trị.
- Hai dòng đó không vào lịch sử gửi cho mô hình. Nút hoàn tác chỉ nhớ lần sửa gần nhất của đoạn chat và hết khi tải lại trang.
- Chữ số viết bằng lời ("mười phần trăm") chưa đọc được: nói là chưa hiểu, không đoán.

Chưa làm: nút [Soạn văn bản] và [Soạn văn bản này] (6.3); mô hình cho câu code chưa hiểu (6.4, quyết sau khi có số đo của 6.2).

## 9. Số đo và ngưỡng

Chốt 24/12/2026, **trước khi có số đo nào**. Xem `05-eval.md` mục 6.
