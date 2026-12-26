# Bảng đối chiếu: hợp đồng dịch vụ

Mẫu: `services/drafting/types/dich_vu.yaml`, phiên bản 1, mức `thu_nghiem`. AI đối chiếu ngày 26/12/2026.

**Mẫu này do chủ dự án duyệt để thử nghiệm ngày 26/12/2026. Chưa có người có chuyên môn luật duyệt.** Đổi nội dung mẫu thì phải duyệt lại
(`tests/test_drafting_da_duyet.py`).

**Phạm vi:** hai cá nhân, thuê làm một việc có kết quả rõ, trả bằng tiền Việt Nam. Không dùng để thuê người làm theo giờ cố định, nhận lương tháng.

**Nguồn:** Bộ luật Dân sự 91/2015/QH13 (BLDS), Bộ luật Tố tụng dân sự 92/2015/QH13 (BLTTDS), Bộ luật Lao động 45/2019/QH14 (BLLĐ), kho Pháp Điển trong repo; Luật Sở
hữu trí tuệ 50/2005/QH11 (Luật SHTT) ở [bản hợp nhất 160/2026/VBHN-LQ-VPQH](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/10/160-vbhn-vpqh.signed.pdf) trên Cổng Chính phủ.
Mở ngày 26/12/2026. "Điều N" không ghi tên luật là của BLDS.

**Cột "Loại":** *Theo luật*: chép ý của điều luật. *Thoả thuận*: luật để hai bên tự định (Điều 398 BLDS), câu trong mẫu chỉ là thoả thuận thông thường.
*Chưa có căn cứ*: chưa tìm được điều luật nào nói tới, hoặc chưa đọc được nguyên văn.

| Khoản | Nội dung | Căn cứ | Loại |
|---|---|---|---|
| 1a, 1b | Công việc, kết quả, tiêu chuẩn | Điều 513, Điều 514 | Thoả thuận |
| 1c, 1c_lich | Tự sắp xếp, hoặc làm theo lịch hẹn | BLLĐ Điều 13 khoản 1 (đọc ngược) | Thoả thuận, để rõ là không chịu quản lý hằng ngày |
| 1d, 1đ | Nơi làm; ai lo vật tư | Điều 515 khoản 1, Điều 517 khoản 1 | Thoả thuận |
| 2a | Ngày bắt đầu, hạn bàn giao | Điều 517 khoản 1 | Thoả thuận |
| 2b | Bên thuê đưa tài liệu chậm thì lùi hạn | Điều 515 khoản 1 | Thoả thuận: luật buộc cung cấp tài liệu, không nói lùi hạn |
| 3a | Thù lao | Điều 519 khoản 1 | Thoả thuận |
| 3b | Tạm ứng là tiền trả trước | Điều 398 | Thoả thuận, để khỏi lẫn với đặt cọc |
| 3c, 3c_buoi, 3c_thang | Trả khi nào | Điều 519 khoản 3 | Thoả thuận. Luật: không thoả thuận thì trả khi hoàn thành |
| 3d, 3d_ck | Giấy nhận tiền, số tài khoản | Điều 519 khoản 3 | Thoả thuận; giá trị của chứng từ chuyển khoản: chưa có căn cứ riêng |
| 3đ | Trả chậm chịu lãi theo khoản 2 Điều 468 | Điều 357, Điều 468 khoản 2 | Theo luật |
| 4a | Hạn kiểm tra tính từ khi bên cung ứng báo bằng văn bản hoặc tin nhắn là đã bàn giao; quá hạn mà im lặng thì coi như nghiệm thu | | **Thoả thuận, chưa có căn cứ trong phần dịch vụ** |
| 4b | Chưa đạt thì làm lại, không thêm tiền | Điều 517 khoản 1 | Suy từ luật: phải làm đúng chất lượng |
| 4c | Số lần sửa theo ý thích | | Thoả thuận |
| 4d | Không đạt, không đúng hạn thì được giảm tiền, đòi bồi thường | Điều 519 khoản 4 | Theo luật |
| 5a, 5b, 5c | Làm đúng thoả thuận; không giao người khác; báo ngay khi thiếu tài liệu | Điều 517 khoản 1, 2, 4 | Theo luật |
| 5d | Bảo quản, trả tài liệu; giữ bí mật; bồi thường | Điều 517 khoản 3, 5, 6 | Theo luật; giữ bí mật chỉ có khi thoả thuận, và mẫu có thoả thuận |
| 5đ | Được yêu cầu cung cấp tài liệu, trả tiền | Điều 518 | Theo luật |
| 6a, 6b, 6c | Cung cấp tài liệu, trả tiền; được yêu cầu làm đúng | Điều 515, Điều 516 khoản 1 | Theo luật |
| 6d | Bên thuê sở hữu sản phẩm, gồm quyền tài sản và quyền công bố; tác giả vẫn đứng tên | Luật SHTT Điều 39 khoản 2, Điều 19 | Theo luật. "Khi đã trả đủ thù lao": thoả thuận |
| 6d_chi_dung | Người làm giữ bản quyền, bên thuê được dùng | Luật SHTT Điều 39 khoản 2: "trừ trường hợp có thoả thuận khác" | Thoả thuận mà luật cho phép; thẻ có nhắc |
| 6đ | Cam kết sản phẩm không xâm phạm quyền của người khác | | Thoả thuận |
| 7a | Bên thuê dừng khi không có lợi: báo trước, trả phần đã làm, bồi thường | Điều 520 khoản 1 | Theo luật; số ngày báo trước: thoả thuận |
| 7b | Vi phạm nghiêm trọng thì bên kia được dừng | Điều 520 khoản 2, Điều 516 khoản 2, Điều 428, Điều 423 khoản 2 | Theo luật |
| 7c | Thanh toán phần đã làm, trả lại tiền thừa | Điều 428 khoản 3 | Theo luật |
| 7d | Hết hạn mà chưa xong, vẫn làm, không ai phản đối thì tiếp tục | Điều 521 | Theo luật |
| 8a | Thoả thuận khác | Điều 398 | Thoả thuận |
| 8b, 8b_trong_1, 8b_trong_2 | Cách gửi thông báo | | Thoả thuận |
| 8c | Thương lượng, rồi Toà án | Điều 398 khoản 2 điểm g; BLTTDS Điều 26 khoản 3 | Thoả thuận; quyền ra Toà: theo luật |
| 9a | Có hiệu lực khi bên sau cùng ký | Điều 400 khoản 4, Điều 401 khoản 1 | Theo luật |
| 9b, 9c | Sửa đổi bằng văn bản; 02 bản | Điều 421 khoản 3 | Sửa đổi: theo luật. Số bản: thoả thuận |

**Trên thẻ**
- Chọn "làm theo giờ cố định, bên thuê quản lý hằng ngày" thì **chặn**, không tạo văn bản, đưa sẵn câu để hỏi ở khung chat. Căn cứ: BLLĐ Điều 13 khoản 1, việc làm có
  trả công và có sự quản lý, điều hành, giám sát của một bên thì được coi là hợp đồng lao động, dù gọi bằng tên khác.
- Trả theo tháng, hoặc gõ dấu hiệu lao động vào ô chữ (công việc, kết quả, thoả thuận khác) thì nhắc và đưa sẵn câu để hỏi, không chặn: có việc trả theo tháng mà vẫn
  là dịch vụ.
- Chặn việc bị cấm hoặc cần giấy phép riêng (đòi nợ, khám chữa bệnh…). Dịch vụ đòi nợ bị cấm kinh doanh: Điều 6 khoản 1 điểm h
  [Luật Đầu tư 143/2025/QH15](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/01/luat143-2025.pdf).

## Chủ dự án đã quyết (26/12/2026)

Các quyết định về nội dung, chốt trước khi duyệt mẫu.

1. Chọn "làm theo giờ cố định, bên thuê quản lý hằng ngày" thì chặn, dẫn sang hỏi đáp; bỏ khoản 1c_quan_ly. Tính tiền theo tháng chỉ nhắc.
2. 4a: giữ câu im lặng coi như nghiệm thu; hạn kiểm tra tính từ khi bên cung ứng báo bằng văn bản hoặc tin nhắn là đã bàn giao.
3. 6d: thẻ không chọn sẵn ai giữ bản quyền, người dùng phải chọn. Giữ.

## Chưa xác minh được

- Chuyển quyền tác giả giữa hai bên có cần đăng ký hay hình thức riêng không: chưa đọc. Mẫu chỉ dựa vào Điều 39.
- Thuế thu nhập cá nhân của người làm dịch vụ: chưa xét, mẫu không nhắc.
- Sáng chế, kiểu dáng công nghiệp làm ra khi làm dịch vụ: chưa xét, mẫu chỉ nói quyền tác giả.

## Nguyên văn đã mở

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

### Điều 423 Bộ luật Dân sự

`09001000000000003000001500000000000000000007000000000000000042300000000000000000`

> Điều 9.1.LQ.423. Huỷ bỏ hợp đồng
>
> (Điều 423 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Một bên có quyền huỷ bỏ hợp đồng và không phải bồi thường thiệt hại trong trường hợp sau đây:
>
> a) Bên kia vi phạm hợp đồng là điều kiện huỷ bỏ mà các bên đã thoả thuận;
>
> b) Bên kia vi phạm nghiêm trọng nghĩa vụ hợp đồng;
>
> c) Trường hợp khác do luật quy định.
>
> 2. Vi phạm nghiêm trọng là việc không thực hiện đúng nghĩa vụ của một bên đến mức làm cho bên kia không đạt được mục đích của việc giao kết hợp đồng.
>
> 3. Bên hủy bỏ hợp đồng phải thông báo ngay cho bên kia biết về việc hủy bỏ, nếu không thông báo mà gây thiệt hại thì phải bồi thường.

### Điều 428 Bộ luật Dân sự

`09001000000000003000001500000000000000000007000000000000000042800000000000000000`

> Điều 9.1.LQ.428. Đơn phương chấm dứt thực hiện hợp đồng
>
> (Điều 428 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Một bên có quyền đơn phương chấm dứt thực hiện hợp đồng và không phải bồi thường thiệt hại khi bên kia vi phạm nghiêm trọng nghĩa vụ trong hợp đồng hoặc các bên có thỏa thuận hoặc pháp luật có quy định.
>
> 2. Bên đơn phương chấm dứt thực hiện hợp đồng phải thông báo ngay cho bên kia biết về việc chấm dứt hợp đồng, nếu không thông báo mà gây thiệt hại thì phải bồi thường.
>
> 3. Khi hợp đồng bị đơn phương chấm dứt thực hiện thì hợp đồng chấm dứt kể từ thời điểm bên kia nhận được thông báo chấm dứt. Các bên không phải tiếp tục thực hiện nghĩa vụ, trừ thỏa thuận về phạt vi phạm, bồi thường thiệt hại và thỏa thuận về giải quyết tranh chấp. Bên đã thực hiện nghĩa vụ có quyền yêu cầu bên kia thanh toán phần nghĩa vụ đã thực hiện.
>
> 4. Bên bị thiệt hại do hành vi không thực hiện đúng nghĩa vụ trong hợp đồng của bên kia được bồi thường.
>
> 5. Trường hợp việc đơn phương chấm dứt thực hiện hợp đồng không có căn cứ quy định tại khoản 1 Điều này thì bên đơn phương chấm dứt thực hiện hợp đồng được xác định là bên vi phạm nghĩa vụ và phải thực hiện trách nhiệm dân sự theo quy định của Bộ luật này, luật khác có liên quan do không thực hiện đúng nghĩa vụ trong hợp đồng.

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

### Điều 513 Bộ luật Dân sự

`09001000000000003000001600000000000000000009000000000000000051300000000000000000`

> Điều 9.1.LQ.513. Hợp đồng dịch vụ
>
> (Điều 513 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Hợp đồng dịch vụ là sự thỏa thuận giữa các bên, theo đó bên cung ứng dịch vụ thực hiện công việc cho bên sử dụng dịch vụ, bên sử dụng dịch vụ phải trả tiền dịch vụ cho bên cung ứng dịch vụ.

### Điều 514 Bộ luật Dân sự

`09001000000000003000001600000000000000000009000000000000000051400000000000000000`

> Điều 9.1.LQ.514. Đối tượng của hợp đồng dịch vụ
>
> (Điều 514 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Đối tượng của hợp đồng dịch vụ là công việc có thể thực hiện được, không vi phạm điều cấm của luật, không trái đạo đức xã hội.

### Điều 515 Bộ luật Dân sự

`09001000000000003000001600000000000000000009000000000000000051500000000000000000`

> Điều 9.1.LQ.515. Nghĩa vụ của bên sử dụng dịch vụ
>
> (Điều 515 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Cung cấp cho bên cung ứng dịch vụ thông tin, tài liệu và các phương tiện cần thiết để thực hiện công việc, nếu có thoả thuận hoặc việc thực hiện công việc đòi hỏi.
>
> 2. Trả tiền dịch vụ cho bên cung ứng dịch vụ theo thoả thuận.

### Điều 516 Bộ luật Dân sự

`09001000000000003000001600000000000000000009000000000000000051600000000000000000`

> Điều 9.1.LQ.516. Quyền của bên sử dụng dịch vụ
>
> (Điều 516 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Yêu cầu bên cung ứng dịch vụ thực hiện công việc theo đúng chất lượng, số lượng, thời hạn, địa điểm và thoả thuận khác.
>
> 2. Trường hợp bên cung ứng dịch vụ vi phạm nghiêm trọng nghĩa vụ thì bên sử dụng dịch vụ có quyền đơn phương chấm dứt thực hiện hợp đồng và yêu cầu bồi thường thiệt hại.

### Điều 517 Bộ luật Dân sự

`09001000000000003000001600000000000000000009000000000000000051700000000000000000`

> Điều 9.1.LQ.517. Nghĩa vụ của bên cung ứng dịch vụ
>
> (Điều 517 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Thực hiện công việc đúng chất lượng, số lượng, thời hạn, địa điểm và thoả thuận khác.
>
> 2. Không được giao cho người khác thực hiện thay công việc nếu không có sự đồng ý của bên sử dụng dịch vụ.
>
> 3. Bảo quản và phải giao lại cho bên sử dụng dịch vụ tài liệu và phương tiện được giao sau khi hoàn thành công việc.
>
> 4. Báo ngay cho bên sử dụng dịch vụ về việc thông tin, tài liệu không đầy đủ, phương tiện không bảo đảm chất lượng để hoàn thành công việc.
>
> 5. Giữ bí mật thông tin mà mình biết được trong thời gian thực hiện công việc, nếu có thoả thuận hoặc pháp luật có quy định.
>
> 6. Bồi thường thiệt hại cho bên sử dụng dịch vụ, nếu làm mất, hư hỏng tài liệu, phương tiện được giao hoặc tiết lộ bí mật thông tin.

### Điều 518 Bộ luật Dân sự

`09001000000000003000001600000000000000000009000000000000000051800000000000000000`

> Điều 9.1.LQ.518. Quyền của bên cung ứng dịch vụ
>
> (Điều 518 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Yêu cầu bên sử dụng dịch vụ cung cấp thông tin, tài liệu và phương tiện để thực hiện công việc.
>
> 2. Được thay đổi điều kiện dịch vụ vì lợi ích của bên sử dụng dịch vụ mà không nhất thiết phải chờ ý kiến của bên sử dụng dịch vụ, nếu việc chờ ý kiến sẽ gây thiệt hại cho bên sử dụng dịch vụ, nhưng phải báo ngay cho bên sử dụng dịch vụ.
>
> 3. Yêu cầu bên sử dụng dịch vụ trả tiền dịch vụ.

### Điều 519 Bộ luật Dân sự

`09001000000000003000001600000000000000000009000000000000000051900000000000000000`

> Điều 9.1.LQ.519. Trả tiền dịch vụ
>
> (Điều 519 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Bên sử dụng dịch vụ phải trả tiền dịch vụ theo thoả thuận.
>
> 2. Khi giao kết hợp đồng, nếu không có thoả thuận về giá dịch vụ, phương pháp xác định giá dịch vụ và không có bất kỳ chỉ dẫn nào khác về giá dịch vụ thì giá dịch vụ được xác định căn cứ vào giá thị trường của dịch vụ cùng loại tại thời điểm và địa điểm giao kết hợp đồng.
>
> 3. Bên sử dụng dịch vụ phải trả tiền dịch vụ tại địa điểm thực hiện công việc khi hoàn thành dịch vụ, trừ trường hợp có thoả thuận khác.
>
> 4. Trường hợp dịch vụ được cung ứng không đạt được như thoả thuận hoặc công việc không được hoàn thành đúng thời hạn thì bên sử dụng dịch vụ có quyền giảm tiền dịch vụ và yêu cầu bồi thường thiệt hại.

### Điều 520 Bộ luật Dân sự

`09001000000000003000001600000000000000000009000000000000000052000000000000000000`

> Điều 9.1.LQ.520. Đơn phương chấm dứt thực hiện hợp đồng dịch vụ
>
> (Điều 520 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Trường hợp việc tiếp tục thực hiện công việc không có lợi cho bên sử dụng dịch vụ thì bên sử dụng dịch vụ có quyền đơn phương chấm dứt thực hiện hợp đồng, nhưng phải báo cho bên cung ứng dịch vụ biết trước một thời gian hợp lý; bên sử dụng dịch vụ phải trả tiền công theo phần dịch vụ mà bên cung ứng dịch vụ đã thực hiện và bồi thường thiệt hại.
>
> 2. Trường hợp bên sử dụng dịch vụ vi phạm nghiêm trọng nghĩa vụ thì bên cung ứng dịch vụ có quyền đơn phương chấm dứt thực hiện hợp đồng và yêu cầu bồi thường thiệt hại.

### Điều 521 Bộ luật Dân sự

`09001000000000003000001600000000000000000009000000000000000052100000000000000000`

> Điều 9.1.LQ.521. Tiếp tục hợp đồng dịch vụ
>
> (Điều 521 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Sau khi kết thúc thời hạn thực hiện công việc theo hợp đồng dịch vụ mà công việc chưa hoàn thành và bên cung ứng dịch vụ vẫn tiếp tục thực hiện công việc, bên sử dụng dịch vụ biết nhưng không phản đối thì hợp đồng dịch vụ đương nhiên được tiếp tục thực hiện theo nội dung đã thoả thuận cho đến khi công việc được hoàn thành.

### Điều 13 Bộ luật Lao động

`200020000000000030000010000000000000000001300000000000000000`

> Điều 20.2.LQ.13. Hợp đồng lao động
>
> (Điều 13 Bộ luật số 45/2019/QH14, có hiệu lực thi hành kể từ ngày 01/01/2021)
>
> 1. Hợp đồng lao động là sự thỏa thuận giữa người lao động và người sử dụng lao động về việc làm có trả công, tiền lương, điều kiện lao động, quyền và nghĩa vụ của mỗi bên trong quan hệ lao động.
>
> Trường hợp hai bên thỏa thuận bằng tên gọi khác nhưng có nội dung thể hiện về việc làm có trả công, tiền lương và sự quản lý, điều hành, giám sát của một bên thì được coi là hợp đồng lao động.
>
> 2. Trước khi nhận người lao động vào làm việc thì người sử dụng lao động phải giao kết hợp đồng lao động với người lao động.

### Điều 19 Luật Sở hữu trí tuệ (bản hợp nhất 160/2026/VBHN-LQ-VPQH)

`VB:50/2005/QH11:D19`

> Điều 19. Quyền nhân thân
>
> Quyền nhân thân bao gồm:
>
> 1. Đặt tên cho tác phẩm.
>
> Tác giả có quyền chuyển quyền sử dụng quyền đặt tên tác phẩm cho tổ chức, cá nhân nhận chuyển giao quyền tài sản quy định tại khoản 1 Điều 20 của Luật này;
>
> 2. Đứng tên thật hoặc bút danh trên tác phẩm; được nêu tên thật hoặc bút danh khi tác phẩm được công bố, sử dụng;
>
> 3. Công bố tác phẩm hoặc cho phép người khác công bố tác phẩm;
>
> 4. Bảo vệ sự toàn vẹn của tác phẩm không cho người khác xuyên tạc; không cho người khác sửa đổi, cắt xén tác phẩm dưới bất kỳ hình thức nào gây phương hại đến danh dự và uy tín của tác giả.

### Điều 39 Luật Sở hữu trí tuệ (bản hợp nhất 160/2026/VBHN-LQ-VPQH)

`VB:50/2005/QH11:D39`

> Điều 39. Chủ sở hữu quyền tác giả là tổ chức, cá nhân giao nhiệm vụ cho tác giả hoặc giao kết hợp đồng với tác giả
>
> 1. Tổ chức giao nhiệm vụ sáng tạo tác phẩm cho tác giả là người thuộc tổ chức mình là chủ sở hữu các quyền quy định tại Điều 20 và khoản 3 Điều 19 của Luật này, trừ trường hợp có thoả thuận khác.
>
> 2. Tổ chức, cá nhân giao kết hợp đồng với tác giả sáng tạo ra tác phẩm là chủ sở hữu các quyền quy định tại Điều 20 và khoản 3 Điều 19 của Luật này, trừ trường hợp có thoả thuận khác.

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
