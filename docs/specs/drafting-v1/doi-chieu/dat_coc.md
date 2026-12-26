# Bảng đối chiếu: hợp đồng đặt cọc

Mẫu: `services/drafting/types/dat_coc.yaml`, phiên bản 1, mức `thu_nghiem`. AI đối chiếu ngày 26/12/2026.

**Mẫu này do chủ dự án duyệt để thử nghiệm ngày 26/12/2026. Chưa có người có chuyên môn luật duyệt.** Đổi nội dung mẫu thì phải duyệt lại
(`tests/test_drafting_da_duyet.py`).

**Phạm vi:** hai cá nhân, đặt cọc bằng tiền Việt Nam, để bảo đảm việc ký hoặc thực hiện một hợp đồng mua bán, thuê nhà hoặc dịch vụ.

**Nguồn:** Bộ luật Dân sự 91/2015/QH13 (BLDS), Bộ luật Tố tụng dân sự 92/2015/QH13 (BLTTDS), Nghị định 21/2021/NĐ-CP về bảo đảm thực hiện nghĩa vụ, kho Pháp Điển trong repo, mở ngày 26/12/2026.

**Cột "Loại":** *Theo luật*: chép ý của điều luật. *Thoả thuận*: luật để hai bên tự định (Điều 398 BLDS), câu trong mẫu chỉ là thoả thuận thông thường.
*Chưa có căn cứ*: chưa tìm được điều luật nào nói tới, hoặc chưa đọc được nguyên văn.

| Khoản | Nội dung | Căn cứ | Loại |
|---|---|---|---|
| 1a, 1a_thuc_hien | Đặt cọc để bảo đảm việc ký hoặc thực hiện hợp đồng nào | Điều 328 khoản 1 | Theo luật: mục đích là phần luật định nghĩa |
| 1b_nha_dat, 1b_thue, 1b_mua_ban, 1b_dich_vu | Tài sản, công việc của hợp đồng chính | Điều 398 khoản 2 điểm a | Thoả thuận |
| 1c, 1c_thue | Giá đã thống nhất | Điều 398 khoản 2 điểm c | Thoả thuận |
| 2a | Số tiền cọc, bằng chữ | Điều 328 khoản 1 | Thoả thuận. Luật không giới hạn số tiền cọc |
| 2b, 2c, 2c_ck | Ngày giao, cách giao, giấy nhận tiền | Điều 280 khoản 1 | Thoả thuận; giấy nhận tiền và giá trị của chứng từ chuyển khoản: chưa có căn cứ riêng |
| 2d | Là tiền đặt cọc, không phải tiền trả trước | Điều 328 khoản 1; Nghị định 21/2021/NĐ-CP Điều 37 | Theo luật là phải nói rõ: không xác định rõ là tiền đặt cọc hay tiền trả trước thì được coi là tiền trả trước. Chữ trong mẫu là thoả thuận để tránh điều đó |
| 3a, 3a_thuc_hien | Thời hạn đặt cọc | Điều 328 khoản 1: "trong một thời hạn" | Theo luật là phải có thời hạn; ngày do hai bên chọn |
| 3b | Không nhận cọc của người khác trong thời hạn | | Thoả thuận, chưa có điều luật nói thẳng |
| 3c | Kéo dài thời hạn bằng văn bản | Điều 421 | Thoả thuận |
| 4a, 4a_tra_lai, 4a_thuc_hien, 4a_thuc_hien_tra_lai | Việc thành thì trừ vào tiền phải trả hoặc trả lại | Điều 328 khoản 2 | Theo luật: luật cho cả hai cách |
| 4b | Bên đặt cọc từ chối thì mất cọc | Điều 328 khoản 2 | Theo luật, là cách chọn sẵn |
| 4c | Bên nhận cọc từ chối thì trả cọc và một khoản tương đương | Điều 328 khoản 2 | Theo luật, là cách chọn sẵn |
| 4b_chi_tra, 4c_chi_tra | Bên nào từ chối cũng chỉ trả lại cọc | Điều 328 khoản 2: "trừ trường hợp có thoả thuận khác" | Thoả thuận mà luật cho phép; thẻ nhắc cọc ít tác dụng |
| 4d | Hết hạn mà một bên không ký, không làm thì coi là từ chối | | Thoả thuận: luật không nói thế nào là "từ chối" |
| 4đ | Cùng thoả thuận dừng, hoặc bất khả kháng thì trả lại cọc | Điều 351 khoản 2; định nghĩa ở Điều 156 khoản 1 | Suy từ luật: Điều 328 không nhắc tới bất khả kháng |
| 4e | Trả trong mấy ngày; trả chậm thì chịu lãi theo khoản 2 Điều 468 | Điều 278, Điều 357, Điều 468 khoản 2 | Số ngày: thoả thuận. Lãi chậm trả: theo luật |
| 5a, 5e | Có quyền ký và làm hợp đồng; đã báo đúng thông tin; tiền cọc là của mình | Điều 117, Điều 158 | Thoả thuận |
| 5b_nha_dat | Có giấy chứng nhận, không tranh chấp, không kê biên, không thế chấp | Luật Nhà ở 27/2023 Điều 160 khoản 1 điểm a, b, d (nhà ở; nguyên văn ở `thue_nha.md`) | Cam kết theo điều kiện giao dịch nhà. Với đất: Điều 45 Luật Đất đai, xem dưới |
| 5c_nha_dat | Người cùng sở hữu đồng ý, sẽ ký | Điều 218 khoản 2 | Theo luật: tài sản chung hợp nhất do các chủ thoả thuận. Chung theo phần thì mỗi người chỉ bán được phần của mình, nên vẫn cần mọi người ký để mua cả nhà |
| 5d_nha_dat | Đã báo quy hoạch, thu hồi đất, giải toả | Luật Nhà ở Điều 160 khoản 1 điểm đ (thu hồi, giải toả) | Thoả thuận; riêng quy hoạch: chưa có căn cứ |
| 5đ_nha_dat | Cam kết sai làm không ký được thì xử lý như bên nhận cọc từ chối | Điều 328 khoản 2, "thoả thuận khác" | Thoả thuận, chủ dự án quyết giữ |
| 6a, 6a_trong_1, 6a_trong_2 | Cách gửi thông báo | | Thoả thuận |
| 6b | Thương lượng, rồi Toà án | Điều 398 khoản 2 điểm g; BLTTDS Điều 26 khoản 3 | Thoả thuận; quyền ra Toà: theo luật |
| 7a | Có hiệu lực khi bên sau cùng ký | Điều 400 khoản 4, Điều 401 khoản 1 | Theo luật |
| 7b, 7c | Sửa đổi bằng văn bản; 02 bản | Điều 421 khoản 3 | Sửa đổi: theo luật. Số bản: thoả thuận |

**Trên thẻ**
- Nhà đất: chọn là hiện cảnh báo kiểm tra giấy chứng nhận, quy hoạch, tranh chấp, đồng sở hữu; cảnh báo lặp lại cạnh nút tải Word. Mô tả nhà đất ở ô mua
  bán đồ thì bị chặn và chỉ sang đúng loại, để không lách cảnh báo. Đồ bị cấm, hạn chế thì chặn. Mô tả xe thì nhắc xem người đứng tên và thế chấp.
- Chặn: hạn ký, hạn thực hiện đã qua. Nhắc: giao tiền mặt; chưa ghi giá; chưa có số tài khoản, căn cước; "chỉ trả lại cọc".
- `cong_chung: khong`: Điều 328 không đòi hình thức nào. Nhà đất thì khuyên hỏi văn phòng công chứng.

## Chủ dự án đã quyết (26/12/2026)

Các quyết định về nội dung, chốt trước khi duyệt mẫu.

1. 3b: không nhận cọc của người khác trong thời hạn. Giữ.
2. 4d: hết hạn mà không ký thì coi là từ chối. Giữ.
3. 5đ_nha_dat: cam kết về nhà đất sai thì xử lý như bên nhận cọc từ chối. Giữ.

## Chưa xác minh được

- Nghị định 21/2021/NĐ-CP: nguyên văn Điều 37 lấy ở kho Pháp Điển trong repo. Tìm trên web ngày 26/12/2026 không thấy văn bản sửa đổi hay thay thế, nhưng chưa mở được
  trang hiệu lực chính thức của nghị định.
- Án lệ 25/2018/AL về không phạt cọc vì lý do khách quan: mới đọc
  [bình luận của Tạp chí Toà án](https://tapchitoaan.vn/binh-luan-an-le-so-25-2018-al-ve-khong-phai-chiu-phat-coc-vi-ly-do-khach-quan), chưa mở được bản chính thức. Mẫu chỉ
  ghi bất khả kháng, không ghi "lý do khách quan".
- Điều kiện giao dịch đất: Luật Đất đai hiện hành (Điều 45) hết hiệu lực 01/07/2027 khi
  [Luật 47/2026/QH16](https://xaydungchinhsach.chinhphu.vn/toan-van-luat-dat-dai-so-47-2026-qh16-119261221150316149.htm) có hiệu lực. Vì vậy mẫu không dẫn Luật Đất đai trong chữ hợp đồng.
- Đất chưa có giấy chứng nhận thì có được nhận cọc không: chưa xác minh. Mẫu cam kết là đã có giấy; chưa có thì không dùng mẫu này.

## Nguyên văn đã mở

### Điều 117 Bộ luật Dân sự

`090010000000000010000008000000000000000011700000000000000000`

> Điều 9.1.LQ.117. Điều kiện có hiệu lực của giao dịch dân sự
>
> (Điều 117 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Giao dịch dân sự có hiệu lực khi có đủ các điều kiện sau đây:
>
> a) Chủ thể có năng lực pháp luật dân sự, năng lực hành vi dân sự phù hợp với giao dịch dân sự được xác lập;
>
> b) Chủ thể tham gia giao dịch dân sự hoàn toàn tự nguyện;
>
> c) Mục đích và nội dung của giao dịch dân sự không vi phạm điều cấm của luật, không trái đạo đức xã hội.
>
> 2. Hình thức của giao dịch dân sự là điều kiện có hiệu lực của giao dịch dân sự trong trường hợp luật có quy định.

### Điều 156 Bộ luật Dân sự

`09001000000000001000001000000000000000000002000000000000000015600000000000000000`

> Điều 9.1.LQ.156. Thời gian không tính vào thời hiệu khởi kiện vụ án dân sự, thời hiệu yêu cầu giải quyết việc dân sự
>
> (Điều 156 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Thời gian không tính vào thời hiệu khởi kiện vụ án dân sự, thời hiệu yêu cầu giải quyết việc dân sự là khoảng thời gian xảy ra một trong các sự kiện sau đây:
>
> 1. Sự kiện bất khả kháng hoặc trở ngại khách quan làm cho chủ thể có quyền khởi kiện, quyền yêu cầu không thể khởi kiện, yêu cầu trong phạm vi thời hiệu.
>
> Sự kiện bất khả kháng là sự kiện xảy ra một cách khách quan không thể lường trước được và không thể khắc phục được mặc dù đã áp dụng mọi biện pháp cần thiết và khả năng cho phép.
>
> Trở ngại khách quan là những trở ngại do hoàn cảnh khách quan tác động làm cho người có quyền, nghĩa vụ dân sự không thể biết về việc quyền, lợi ích hợp pháp của mình bị xâm phạm hoặc không thể thực hiện được quyền, nghĩa vụ dân sự của mình;
>
> 2. Chưa có người đại diện trong trường hợp người có quyền khởi kiện, người có quyền yêu cầu là người chưa thành niên, mất năng lực hành vi dân sự, có khó khăn trong nhận thức, làm chủ hành vi hoặc bị hạn chế năng lực hành vi dân sự;
>
> 3. Người chưa thành niên, người mất năng lực hành vi dân sự, người có khó khăn trong nhận thức, làm chủ hành vi, người bị hạn chế năng lực hành vi dân sự chưa có người đại diện khác thay thế trong trường hợp sau đây:
>
> a) Người đại diện chết nếu là cá nhân, chấm dứt tồn tại nếu là pháp nhân;
>
> b) Người đại diện vì lý do chính đáng mà không thể tiếp tục đại diện được.

### Điều 158 Bộ luật Dân sự

`09001000000000002000001100000000000000000001000000000000000015800000000000000000`

> Điều 9.1.LQ.158. Quyền sở hữu
>
> (Điều 158 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Quyền sở hữu bao gồm quyền chiếm hữu, quyền sử dụng và quyền định đoạt tài sản của chủ sở hữu theo quy định của luật.

### Điều 218 Bộ luật Dân sự

`09001000000000002000001300000000000000000002000000000000000021800000000000000000`

> Điều 9.1.LQ.218. Định đoạt tài sản chung
>
> (Điều 218 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Mỗi chủ sở hữu chung theo phần có quyền định đoạt phần quyền sở hữu của mình.
>
> 2. Việc định đoạt tài sản chung hợp nhất được thực hiện theo thoả thuận của các chủ sở hữu chung hoặc theo quy định của pháp luật.
>
> 3. Trường hợp một chủ sở hữu chung theo phần bán phần quyền sở hữu của mình thì chủ sở hữu chung khác được quyền ưu tiên mua.
>
> Trong thời hạn 03 tháng đối với tài sản chung là bất động sản, 01 tháng đối với tài sản chung là động sản, kể từ ngày các chủ sở hữu chung khác nhận được thông báo về việc bán và các điều kiện bán mà không có chủ sở hữu chung nào mua thì chủ sở hữu đó được quyền bán cho người khác. Việc thông báo phải được thể hiện bằng văn bản và các điều kiện bán cho chủ sở hữu chung khác phải giống như điều kiện bán cho người không phải là chủ sở hữu chung.
>
> Trường hợp bán phần quyền sở hữu mà có sự vi phạm về quyền ưu tiên mua thì trong thời hạn 03 tháng, kể từ ngày phát hiện có sự vi phạm về quyền ưu tiên mua, chủ sở hữu chung theo phần trong số các chủ sở hữu chung có quyền yêu cầu Tòa án chuyển sang cho mình quyền và nghĩa vụ của người mua; bên có lỗi gây thiệt hại phải bồi thường thiệt hại.
>
> 4. Trường hợp một trong các chủ sở hữu chung đối với bất động sản từ bỏ phần quyền sở hữu của mình hoặc khi người này chết mà không có người thừa kế thì phần quyền sở hữu đó thuộc về Nhà nước, trừ trường hợp sở hữu chung của cộng đồng thì thuộc sở hữu chung của các chủ sở hữu chung còn lại.
>
> 5. Trường hợp một trong các chủ sở hữu chung đối với động sản từ bỏ phần quyền sở hữu của mình hoặc khi người này chết mà không có người thừa kế thì phần quyền sở hữu đó thuộc sở hữu chung của các chủ sở hữu còn lại.
>
> 6. Trường hợp tất cả các chủ sở hữu từ bỏ quyền sở hữu của mình đối với tài sản chung thì việc xác lập quyền sở hữu được áp dụng theo quy định tại Điều 228 của Bộ luật này.

### Điều 277 Bộ luật Dân sự

`09001000000000003000001500000000000000000002000000000000000027700000000000000000`

> Điều 9.1.LQ.277. Địa điểm thực hiện nghĩa vụ
>
> (Điều 277 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Địa điểm thực hiện nghĩa vụ do các bên thoả thuận.
>
> 2. Trường hợp không có thoả thuận thì địa điểm thực hiện nghĩa vụ được xác định như sau:
>
> a) Nơi có bất động sản, nếu đối tượng của nghĩa vụ là bất động sản;
>
> b) Nơi cư trú hoặc trụ sở của bên có quyền, nếu đối tượng của nghĩa vụ không phải là bất động sản.
>
> Khi bên có quyền thay đổi nơi cư trú hoặc trụ sở thì phải báo cho bên có nghĩa vụ và phải chịu chi phí tăng lên do việc thay đổi nơi cư trú hoặc trụ sở, trừ trường hợp có thoả thuận khác.

### Điều 278 Bộ luật Dân sự

`09001000000000003000001500000000000000000002000000000000000027800000000000000000`

> Điều 9.1.LQ.278. Thời hạn thực hiện nghĩa vụ
>
> (Điều 278 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Thời hạn thực hiện nghĩa vụ do các bên thoả thuận, theo quy định của pháp luật hoặc theo quyết định của cơ quan có thẩm quyền.
>
> 2. Bên có nghĩa vụ phải thực hiện nghĩa vụ đúng thời hạn, trừ trường hợp Bộ luật này, luật khác có liên quan quy định khác.
>
> Trường hợp bên có nghĩa vụ đã tự ý thực hiện nghĩa vụ trước thời hạn và bên có quyền đã chấp nhận việc thực hiện nghĩa vụ thì nghĩa vụ được coi là đã hoàn thành đúng thời hạn.
>
> 3. Trường hợp không xác định được thời hạn thực hiện nghĩa vụ theo quy định tại khoản 1 Điều này thì mỗi bên có thể thực hiện nghĩa vụ hoặc yêu cầu thực hiện nghĩa vụ vào bất cứ lúc nào nhưng phải thông báo cho bên kia biết trước một thời gian hợp lý.

### Điều 280 Bộ luật Dân sự

`09001000000000003000001500000000000000000002000000000000000028000000000000000000`

> Điều 9.1.LQ.280. Thực hiện nghĩa vụ trả tiền
>
> (Điều 280 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Nghĩa vụ trả tiền phải được thực hiện đầy đủ, đúng thời hạn, đúng địa điểm và phương thức đã thoả thuận.
>
> 2. Nghĩa vụ trả tiền bao gồm cả tiền lãi trên nợ gốc, trừ trường hợp có thoả thuận khác.

### Điều 328 Bộ luật Dân sự

`09001000000000003000001500000000000000000003000000000000000032800000000000000000`

> Điều 9.1.LQ.328. Đặt cọc
>
> (Điều 328 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Đặt cọc là việc một bên (sau đây gọi là bên đặt cọc) giao cho bên kia (sau đây gọi là bên nhận đặt cọc) một khoản tiền hoặc kim khí quý, đá quý hoặc vật có giá trị khác (sau đây gọi chung là tài sản đặt cọc) trong một thời hạn để bảo đảm giao kết hoặc thực hiện hợp đồng.
>
> 2. Trường hợp hợp đồng được giao kết, thực hiện thì tài sản đặt cọc được trả lại cho bên đặt cọc hoặc được trừ để thực hiện nghĩa vụ trả tiền; nếu bên đặt cọc từ chối việc giao kết, thực hiện hợp đồng thì tài sản đặt cọc thuộc về bên nhận đặt cọc; nếu bên nhận đặt cọc từ chối việc giao kết, thực hiện hợp đồng thì phải trả cho bên đặt cọc tài sản đặt cọc và một khoản tiền tương đương giá trị tài sản đặt cọc, trừ trường hợp có thoả thuận khác.

### Điều 351 Bộ luật Dân sự

`09001000000000003000001500000000000000000004000000000000000035100000000000000000`

> Điều 9.1.LQ.351. Trách nhiệm dân sự do vi phạm nghĩa vụ
>
> (Điều 351 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Bên có nghĩa vụ mà vi phạm nghĩa vụ thì phải chịu trách nhiệm dân sự đối với bên có quyền.
>
> Vi phạm nghĩa vụ là việc bên có nghĩa vụ không thực hiện nghĩa vụ đúng thời hạn, thực hiện không đầy đủ nghĩa vụ hoặc thực hiện không đúng nội dung của nghĩa vụ.
>
> 2. Trường hợp bên có nghĩa vụ không thực hiện đúng nghĩa vụ do sự kiện bất khả kháng thì không phải chịu trách nhiệm dân sự, trừ trường hợp có thoả thuận khác hoặc pháp luật có quy định khác.
>
> 3. Bên có nghĩa vụ không phải chịu trách nhiệm dân sự nếu chứng minh được nghĩa vụ không thực hiện được là hoàn toàn do lỗi của bên có quyền.

### Điều 357 Bộ luật Dân sự

`09001000000000003000001500000000000000000004000000000000000035700000000000000000`

> Điều 9.1.LQ.357. Trách nhiệm do chậm thực hiện nghĩa vụ trả tiền
>
> (Điều 357 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Trường hợp bên có nghĩa vụ chậm trả tiền thì bên đó phải trả lãi đối với số tiền chậm trả tương ứng với thời gian chậm trả.
>
> 2. Lãi suất phát sinh do chậm trả tiền được xác định theo thỏa thuận của các bên nhưng không được vượt quá mức lãi suất được quy định tại khoản 1 Điều 468 của Bộ luật này; nếu không có thỏa thuận thì thực hiện theo quy định tại khoản 2 Điều 468 của Bộ luật này.

### Điều 398 Bộ luật Dân sự

`09001000000000003000001500000000000000000007000000000000000039800000000000000000`

> Điều 9.1.LQ.398. Nội dung của hợp đồng
>
> (Điều 398 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Các bên trong hợp đồng có quyền thỏa thuận về nội dung trong hợp đồng.
>
> 2. Hợp đồng có thể có các nội dung sau đây:
>
> a) Đối tượng của hợp đồng;
>
> b) Số lượng, chất lượng;
>
> c) Giá, phương thức thanh toán;
>
> d) Thời hạn, địa điểm, phương thức thực hiện hợp đồng;
>
> đ) Quyền, nghĩa vụ của các bên;
>
> e) Trách nhiệm do vi phạm hợp đồng;
>
> g) Phương thức giải quyết tranh chấp.

### Điều 400 Bộ luật Dân sự

`09001000000000003000001500000000000000000007000000000000000040000000000000000000`

> Điều 9.1.LQ.400. Thời điểm giao kết hợp đồng
>
> (Điều 400 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Hợp đồng được giao kết vào thời điểm bên đề nghị nhận được chấp nhận giao kết.
>
> 2. Trường hợp các bên có thỏa thuận im lặng là sự trả lời chấp nhận giao kết hợp đồng trong một thời hạn thì thời điểm giao kết hợp đồng là thời điểm cuối cùng của thời hạn đó.
>
> 3. Thời điểm giao kết hợp đồng bằng lời nói là thời điểm các bên đã thỏa thuận về nội dung của hợp đồng.
>
> 4. Thời điểm giao kết hợp đồng bằng văn bản là thời điểm bên sau cùng ký vào văn bản hay bằng hình thức chấp nhận khác được thể hiện trên văn bản.
>
> Trường hợp hợp đồng giao kết bằng lời nói và sau đó được xác lập bằng văn bản thì thời điểm giao kết hợp đồng được xác định theo khoản 3 Điều này.

### Điều 401 Bộ luật Dân sự

`09001000000000003000001500000000000000000007000000000000000040100000000000000000`

> Điều 9.1.LQ.401. Hiệu lực của hợp đồng
>
> (Điều 401 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Hợp đồng được giao kết hợp pháp có hiệu lực từ thời điểm giao kết, trừ trường hợp có thỏa thuận khác hoặc luật liên quan có quy định khác.
>
> 2. Từ thời điểm hợp đồng có hiệu lực, các bên phải thực hiện quyền và nghĩa vụ đối với nhau theo cam kết. Hợp đồng chỉ có thể bị sửa đổi hoặc hủy bỏ theo thỏa thuận của các bên hoặc theo quy định của pháp luật.

### Điều 421 Bộ luật Dân sự

`09001000000000003000001500000000000000000007000000000000000042100000000000000000`

> Điều 9.1.LQ.421. Sửa đổi hợp đồng
>
> (Điều 421 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Các bên có thể thoả thuận sửa đổi hợp đồng.
>
> 2. Hợp đồng có thể được sửa đổi theo quy định tại Điều 420 của Bộ luật này.
>
> 3. Hợp đồng sửa đổi phải tuân theo hình thức của hợp đồng ban đầu.

### Điều 468 Bộ luật Dân sự

`09001000000000003000001600000000000000000004000000000000000046800000000000000000`

> Điều 9.1.LQ.468. Lãi suất
>
> (Điều 468 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Lãi suất vay do các bên thỏa thuận.
>
> Trường hợp các bên có thỏa thuận về lãi suất thì lãi suất theo thỏa thuận không được vượt quá 20%/năm của khoản tiền vay, trừ trường hợp luật khác có liên quan quy định khác. Căn cứ tình hình thực tế và theo đề xuất của Chính phủ, Ủy ban thường vụ Quốc hội quyết định điều chỉnh mức lãi suất nói trên và báo cáo Quốc hội tại kỳ họp gần nhất.
>
> Trường hợp lãi suất theo thỏa thuận vượt quá lãi suất giới hạn được quy định tại khoản này thì mức lãi suất vượt quá không có hiệu lực.
>
> 2. Trường hợp các bên có thoả thuận về việc trả lãi, nhưng không xác định rõ lãi suất và có tranh chấp về lãi suất thì lãi suất được xác định bằng 50% mức lãi suất giới hạn quy định tại khoản 1 Điều này tại thời điểm trả nợ.

### Điều 26 Bộ luật Tố tụng dân sự

`37005000000000001000003000000000000000000010000000000000000002600000000000000000`

> Điều 37.5.LQ.26. Những tranh chấp về dân sự thuộc thẩm quyền giải quyết của Tòa án
>
> (Điều 26 Bộ luật số 92/2015/QH13, có hiệu lực thi hành kể từ ngày 01/07/2016)
>
> 1. Tranh chấp về quốc tịch Việt Nam giữa cá nhân với cá nhân.
>
> 2. Tranh chấp về quyền sở hữu và các quyền khác đối với tài sản.
>
> 3. Tranh chấp về giao dịch dân sự, hợp đồng dân sự.
>
> 4. Tranh chấp về quyền sở hữu trí tuệ, chuyển giao công nghệ, trừ trường hợp quy định tại khoản 2 Điều 30 của Bộ luật này.
>
> 5. Tranh chấp về thừa kế tài sản.
>
> 6. Tranh chấp về bồi thường thiệt hại ngoài hợp đồng.
>
> 7. Tranh chấp về bồi thường thiệt hại do áp dụng biện pháp ngăn chặn hành chính không đúng theo quy định của pháp luật về cạnh tranh, trừ trường hợp yêu cầu bồi thường thiệt hại được giải quyết trong vụ án hành chính.
>
> 8. Tranh chấp về khai thác, sử dụng tài nguyên nước, xả thải vào nguồn nước theo quy định của Luật tài nguyên nước.
>
> 9. Tranh chấp đất đai theo quy định của pháp luật về đất đai; tranh chấp về quyền sở hữu, quyền sử dụng rừng theo quy định của Luật bảo vệ và phát triển rừng.
>
> 10. Tranh chấp liên quan đến hoạt động nghiệp vụ báo chí theo quy định của pháp luật về báo chí.
>
> 11. Tranh chấp liên quan đến yêu cầu tuyên bố văn bản công chứng vô hiệu.
>
> 12. Tranh chấp liên quan đến tài sản bị cưỡng chế để thi hành án theo quy định của pháp luật về thi hành án dân sự.
>
> 13. Tranh chấp về kết quả bán đấu giá tài sản, thanh toán phí tổn đăng ký mua tài sản bán đấu giá theo quy định của pháp luật về thi hành án dân sự.
>
> 14. Các tranh chấp khác về dân sự, trừ trường hợp thuộc thẩm quyền giải quyết của cơ quan, tổ chức khác theo quy định của pháp luật.

### Điều 37 Nghị định 21/2021/NĐ-CP

`09003000000000003000001000000000000000000040000000000000000003700000000000000000`

> Điều 9.3.NĐ.37. Trường hợp không xác định rõ là tiền đặt cọc hoặc tiền trả trước
>
> (Điều 37 Nghị định số 21/2021/NĐ-CP, có hiệu lực thi hành kể từ ngày 15/05/2021)
>
> Trường hợp một bên trong hợp đồng giao cho bên kia một khoản tiền mà các bên không xác định rõ là tiền đặt cọc hoặc tiền trả trước thì số tiền này được coi là tiền trả trước.
