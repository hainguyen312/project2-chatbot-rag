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
- Số giấy tờ, điện thoại đọc bằng chữ, hoặc chia ra nhiều tin nhắn.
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
- Lãi không nói tháng hay năm: **dưới 5% thì luôn hỏi lại, từ 5% trở lên mới hiểu là năm** (chủ dự án sửa 24/12/2026). Quy tắc cũ chỉ hỏi khi tính theo tháng vẫn dưới trần
  20%/năm, nên "lãi 2 phần trăm" bị hiểu là 2%/năm, trong khi người nói thường có ý 2% một tháng; holdout sai đúng câu này. Phần điền sẵn ở máy chủ (`gia_tri.py`) theo cùng
  quy tắc: dưới 5% không nói kỳ thì để trống. Không nhãn nào trong 200 câu dev cũ trái quy tắc mới, nên không sửa nhãn nào.
- Kiểm bằng đúng hàm `kiem()` của thẻ; giá trị sai thì không có nút Đồng ý.
- **Thẻ đang điền:** đồng ý thì điền vào ô. **Văn bản đã tạo:** ra bản mới, bản cũ còn nguyên. Thiếu ô bắt buộc hoặc mẫu đã đổi phiên bản: mở thẻ điền tiếp, chưa tạo bản.
- Nhiều thay đổi: một bảng, mỗi dòng bỏ chọn được, áp dụng một lần. Phần không hiểu thì nêu ra.
- Thiếu giá trị ("giảm lãi xuống chút"), không rõ bên, một ô hai giá trị: hỏi tại chỗ, không gợi ý con số.
- Ngoài các ô có sẵn: câu trả lời viết sẵn, không tự viết điều khoản.
- Vừa sửa vừa hỏi luật: bảng sửa kèm [Hỏi luật câu này], cho xem đúng câu sẽ gửi.
- Hoàn tác: nút sau mỗi lần sửa, hoặc gõ "hoàn tác"; cả hai đều mở bảng để bấm Đồng ý. Thẻ: trả lại các ô vừa đổi, trừ ô đã sửa tay sau đó. Văn bản: thêm bản mới giống bản trước.
- Chat chỉ lưu "Yêu cầu sửa: <tên ô>" và "Đã đổi …", không lưu câu gốc hay giá trị.
- Hai dòng đó không vào lịch sử gửi cho mô hình. Nút hoàn tác chỉ nhớ lần sửa gần nhất của đoạn chat và hết khi tải lại trang.
- Số viết bằng lời đọc được: "mười phần trăm", "năm mươi triệu", "nửa năm". "Một tỷ hai" thì chưa đọc được, nói là chưa hiểu. Đọc không chắc ("hai ba triệu", "vài phần trăm", "trăm hai") thì hỏi lại.
- Câu có ý sửa mà cuối cùng vẫn không hiểu: **giữ lại, không gửi**, nói "Mình chưa rõ bạn muốn đổi ô nào thành gì, nên chưa đổi gì cả", kèm nút [Gửi như câu hỏi]. Trước đây câu này đi
  như chat thường. Đoạn chat có hợp đồng đang rà soát thì vẫn đi đường thường, vì câu có thể nói về hợp đồng đó.

Chưa làm: nút [Soạn văn bản] và [Soạn văn bản này] (6.3).

## 9. Số đo và ngưỡng

Chốt 24/12/2026, **trước khi có số đo nào**. Xem `05-eval.md` mục 6.

## 10. Mô hình cho câu code chưa hiểu (PR 6.4, cờ `DRAFTING_SUA_LLM`, mặc định tắt)

Chỉ cho người trong `DRAFTING_USERS`. Trình duyệt chờ tối đa 3 giây.

**Chủ dự án chốt 24/12/2026:** mặc định vẫn `0`. Chủ dự án tự bật khi dùng thử cho riêng mình; **chưa mở cho người khác**, vì Holdout 2 chưa đạt ngưỡng ở `hieu_dung`, `sai_o` và `bang_nham`
(`05-eval.md` mục 6). Không sửa quy tắc hay lời dặn để cố đạt ngưỡng. Cờ này không có danh sách người riêng: bật là áp cho mọi người trong `DRAFTING_USERS`, nên thêm người khác vào đó thì đưa về `0` trước.

**Câu nào được hỏi:** mọi câu mà phần code chưa hiểu trọn, trừ những câu ở "Không gọi" bên dưới. Không đòi câu phải có tên ô, giá trị hay động từ sửa: câu nói vòng thường không có thứ nào
trong đó. Trước đây các câu ấy rơi thẳng xuống chat, mô hình không bao giờ thấy. Kết quả chia hai trường hợp:
- Có dấu hiệu sửa: mô hình không hiểu nốt thì giữ câu lại (mục 8).
- Không có dấu hiệu sửa: chỉ giữ lại khi mô hình thấy có yêu cầu sửa; mọi kết quả khác, kể cả lỗi và quá giờ, thì đi như chat thường.

Vẫn **không** tới được mô hình: câu vừa sửa vừa hỏi mà code không hiểu phần sửa; câu sửa có nhắc chuyện đã qua ("hồi trước…") hoặc người thân ("anh em tôi…"); câu trên 300 chữ; câu dưới ba tiếng. Chấp nhận, vì mở ra
thì câu hỏi luật và kể chuyện dễ bị hiểu thành yêu cầu sửa.

**Gửi đi:** mã mẫu và câu đã thay **mọi** giá trị bằng nhãn: `[TIEN_1]`, `[PHAN_TRAM_1]`, `[NGAY_1]`, `[THOI_GIAN_1]`, `[SO_1]`, `[CHU_1]` (tên riêng, chữ đang có trong thẻ). Máy chủ
ghép thêm danh sách ô và lựa chọn từ mẫu, trừ ô nhận dạng. Không gửi giá trị đang có trong thẻ, không gửi lịch sử chat. Hai chốt: còn chữ số ngoài nhãn thì trình duyệt không gửi,
máy chủ không nhận.

**Không gọi:** câu có thông tin nhận dạng; câu hỏi, kể chuyện, chào hỏi, cảm ơn, "ok"; câu có dấu hiệu lùi ngày, giấu lãi, ghi khống số tiền; đoạn chat có hợp đồng đang rà soát.

**Nhận về:** mỗi thay đổi gồm mã ô, nhãn hoặc mã lựa chọn, và cụm từ trong câu làm căn cứ. Kiểm ở máy chủ rồi kiểm lại từ đầu ở trình duyệt. **Sai một chỗ là bỏ cả kết quả:**
- ô lạ, ô nhận dạng, nhãn lạ, lựa chọn lạ, giá trị tự nghĩ ra, nhãn sai kiểu với ô, một ô hoặc một nhãn dùng hai lần;
- căn cứ không có trong câu, hoặc là cụm bị phủ định ("đừng gộp cuối kỳ");
- chọn "không" mà câu không có từ phủ định, hoặc "không tính lãi" mà câu vẫn nêu một mức lãi;
- bỏ sót một nhãn, hay một vế có ý sửa;
- trái với phần code đã hiểu.

Kết quả dùng được thì đi qua đúng `kiem()`, quy tắc 5% và bảng trước → sau như phần code; chỉ [Đồng ý] mới áp dụng. Lỗi, quá giờ hoặc bị bỏ: nói chưa hiểu, mời sửa trên thẻ.

Log chỉ ghi loại kết quả. Model là `OPENAI_MODEL` (production: gpt-4o-mini). Mỗi lời gọi tính vào hạn mức câu hỏi trong ngày của người dùng; câu được hỏi
mô hình rồi đi tiếp như chat thường thì tốn hai lượt và chậm thêm tối đa 3 giây.

## 11. Agent không được nói "đã đổi" khi không đổi gì

Đã thử 24/12/2026 với gpt-4.1 (model agent của production), 8 câu có ý sửa, không có nguồn tra cứu: trong phần câu trả lời đã xem, agent không nói thẳng "đã đổi", nhưng tự viết cả một
hợp đồng khác trong chat và hỏi họ tên, số căn cước. Ba lớp chặn:
1. Trình duyệt giữ câu có ý sửa lại (mục 8), nên thường không tới agent.
2. Đoạn chat có thẻ hoặc văn bản thì request có `co_van_ban`; máy chủ dặn agent là không xem và không đổi được thẻ, không tự viết hợp đồng, không hỏi thông tin cá nhân. Thử lại cùng
   8 câu: không còn hai chuyện trên, 3 câu nói rõ là không sửa được thẻ. Các câu còn lại chỉ tư vấn chung, không nhắc tới thẻ.
3. Chốt bằng code (`khong_doi.py`): soi từng câu của câu trả lời, câu nào nhận là đã đổi hoặc sắp đổi thì thay bằng "Mình chưa đổi gì trong thẻ hay văn bản của bạn…". Câu nói về pháp luật
   ("Luật này đã được sửa đổi") giữ nguyên.

Lớp 3 dựa trên cách nói, nên vẫn có thể sót một cách nói lạ. Lượt có thẻ không dùng semantic cache. Người ngoài `DRAFTING_USERS`: câu trả lời giữ nguyên từng byte.

## 12. Hai nút mở thẻ (bước 6.3)

- **[Soạn văn bản]** cạnh "Kiểu câu hỏi", ngay trên ô chat. Bấm thì hiện danh sách loại đang bật, mỗi loại một dòng giải thích (`MO_TA` ở `su_kien.py`; không để trong mẫu, vì đổi mẫu là mất dấu duyệt).
- **[Soạn văn bản này]** ngay dưới câu trả lời về một loại đang bật. Máy chủ đã gửi `meta.soan_loai` cho nhánh hỏi đáp từ bước 1; nay trang chat lưu mã loại vào tin nhắn (`soan_loai`), nên tải lại trang nút vẫn còn.
- Bấm là mở thẻ ngay trên trình duyệt. Không gọi mô hình, không gửi tin nào, không tính lượt hỏi. Đoạn chat mới được đặt tên "Soạn …".
- Đang mở thẻ cùng loại thì cuộn về thẻ đó. Đang điền dở loại khác thì thẻ mới hỏi trước như khi nhờ soạn bằng lời; thẻ cũ giữ nguyên tới khi người dùng chọn.
- Danh sách nằm trong trả lời của `/drafting/storage` (`loai`), chỉ có khi người đó được soạn. Người ngoài `DRAFTING_USERS` nhận trả lời cũ, không thấy nút, kể cả ở đoạn chat từng có `soan_loai`. Tắt một loại thì nút của
  loại đó biến mất.
- Bàn phím: mở danh sách thì tiêu điểm vào loại đầu; Esc hoặc nút đóng thì đóng và trả tiêu điểm về nút.
- Lỗi (mất mạng, không lưu được) hiện ngay trên ô chat. Trước đây chỉ nằm trong thanh bên, nên trên điện thoại không thấy gì. Người ngoài danh sách vẫn như cũ.
- Văn phòng 3D chưa có hai nút này.

Ảnh ở 360px, dữ liệu giả: [danh sách loại](anh/nut-soan-360.png); [câu bị giữ lại có nút Gửi như câu hỏi](anh/giu-cau-360.png) (mục 8, 10).

## 13. Hỏi mô hình song song với chat: KHÔNG làm (chủ dự án chốt 24/12/2026)

Giữ lại phần phân tích dưới đây để biết đã cân nhắc gì. Cách rẻ hơn ở cuối mục cũng chưa làm.

**Vì sao:** khi thẻ đang mở, khoảng 16 đến 27% câu chat thường phải chờ mô hình, mỗi câu chậm thêm trung vị 1,9 giây (`05-eval.md` mục 6).

**Cách đã xét:** chỉ với câu mà code **không thấy dấu hiệu sửa** (`khong`). Câu có dấu hiệu sửa vẫn chờ như hiện nay, vì gửi nhầm nó vào chat là hỏng.

1. Gửi câu vào chat ngay, đồng thời hỏi mô hình. Chưa lưu và chưa hiện chữ nào của câu trả lời khi mô hình chưa xong.
2. Mô hình nói không phải câu sửa, lỗi hoặc quá giờ: hiện câu trả lời, phần đã về hiện ngay. Người dùng gần như không thấy chậm, vì chat thường cũng mất vài giây mới có chữ đầu.
3. Mô hình thấy yêu cầu sửa: huỷ lượt chat, bỏ phần đã nhận, hiện bảng trước → sau như hiện nay.

**Những chỗ vướng:**
- **Riêng tư:** ở bước 3 câu đã tới máy chủ. Ngày nay câu sửa chỉ rời trình duyệt sau khi mọi giá trị đã thành nhãn. Vì vậy **chỉ chạy song song khi câu không có giá trị nào** (không số tiền, ngày,
  phần trăm, tên đang có trong thẻ); câu có giá trị vẫn chờ mô hình trước.
- **Tiền:** lượt chat bị huỷ vẫn tốn tiền agent gpt-4.1 cho tới lúc máy chủ biết là đã huỷ, và phải hoàn lại một lượt hỏi cho người dùng.
- **Bộ nhớ và lịch sử:** máy chủ không được ghi lượt bị huỷ vào bộ nhớ, semantic cache hay tên đoạn chat. Cần kiểm từng chỗ ghi, có test.

**Cách rẻ hơn:** hạ hạn chờ của riêng nhóm câu `khong` từ 3 giây xuống khoảng 1 giây. Đỡ chậm, nhưng trung vị của mô hình đã 1,9 giây nên phần lớn câu nói vòng sẽ không còn được đỡ.
