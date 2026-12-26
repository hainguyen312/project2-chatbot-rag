# Bảng đối chiếu: hợp đồng mua bán tài sản

Mẫu: `services/drafting/types/mua_ban.yaml`, phiên bản 1, mức `thu_nghiem`. AI đối chiếu ngày 26/12/2026.

**Mẫu này do chủ dự án duyệt để thử nghiệm ngày 26/12/2026. Chưa có người có chuyên môn luật duyệt.** Đổi nội dung mẫu thì phải duyệt lại
(`tests/test_drafting_da_duyet.py`).

**Phạm vi:** hai cá nhân mua bán đồ dùng, trả bằng tiền Việt Nam. Không dùng cho nhà đất, xe có biển số, hàng cấm, hàng cần giấy phép.

**Nguồn:** Bộ luật Dân sự 91/2015/QH13 (BLDS), Bộ luật Tố tụng dân sự 92/2015/QH13 (BLTTDS), kho Pháp Điển trong repo, mở ngày 26/12/2026. "Điều N" không
ghi tên luật là của BLDS.

**Cột "Loại":** *Theo luật*: chép ý của điều luật. *Thoả thuận*: luật để hai bên tự định (Điều 398 BLDS), câu trong mẫu chỉ là thoả thuận thông thường.
*Chưa có căn cứ*: chưa tìm được điều luật nào nói tới, hoặc chưa đọc được nguyên văn.

| Khoản | Nội dung | Căn cứ | Loại |
|---|---|---|---|
| 1a, 1b | Món đồ, số lượng, mới hay đã dùng | Điều 430, Điều 431, Điều 398 khoản 2 | Thoả thuận |
| 1c, 1c_trong | Lỗi đã biết; không ghi thì cam kết không biết lỗi nào | Điều 443, Điều 445 khoản 3 | Suy từ luật: bên mua đã biết khuyết tật thì bên bán không chịu trách nhiệm về khuyết tật đó |
| 1d, 1d_trong | Giấy tờ, phụ kiện kèm theo | Điều 443, Điều 438 | Thoả thuận |
| 2a | Giá | Điều 433 khoản 1 | Thoả thuận |
| 2b_khi_nhan | Trả đủ khi nhận | Điều 434 khoản 3 | Theo luật khi không thoả thuận khác |
| 2b_khi_ky, 2b_tra_truoc | Trả đủ hoặc trả một phần khi ký | Điều 434 khoản 1, Điều 433 khoản 1 | Thoả thuận; "không phải tiền đặt cọc" để khỏi lẫn với Điều 328 |
| 2b_tra_sau | Nhận trước, trả sau | Điều 453 | Theo luật là được thoả thuận, phải lập văn bản |
| 2c, 2c_ck | Giấy nhận tiền, số tài khoản | Điều 433 khoản 1 (phương thức thanh toán) | Thoả thuận; giá trị của chứng từ chuyển khoản: chưa có căn cứ riêng |
| 2d | Trả chậm chịu lãi theo khoản 2 Điều 468 | Điều 440 khoản 3, Điều 357, Điều 468 khoản 2 | Theo luật |
| 3a, 3b | Ngày, nơi giao | Điều 434 khoản 1, Điều 435, Điều 277 khoản 2 | Thoả thuận |
| 3c | Ai chịu tiền vận chuyển | Điều 442 | Chọn sẵn bên bán: theo luật khi không thoả thuận khác. Chọn bên mua: thoả thuận |
| 3d | Kiểm khi nhận; không đúng thì không nhận hoặc yêu cầu khắc phục | Điều 437, Điều 438, Điều 439 | Gộp ý của ba điều. Luật chia theo từng trường hợp chi tiết hơn |
| 3đ | Rủi ro chuyển sang bên mua khi nhận | Điều 441 khoản 1 | Theo luật |
| 3e | Quyền sở hữu chuyển khi nhận | Điều 161 khoản 1 | Theo luật |
| 3e_tra_sau | Bên bán giữ quyền sở hữu tới khi nhận đủ tiền | Điều 453 khoản 1 | Theo luật. Cấm bán, tặng cho, cầm cố trong thời gian đó: thoả thuận |
| 4a | Đúng mô tả; cho biết thông tin, cách dùng | Điều 443, Điều 445 khoản 2 | Theo luật |
| 4b, 4c | Bảo hành, tính từ lúc bên mua phải nhận | Điều 446, Điều 447, Điều 448 | Có bảo hành hay không: thoả thuận. Quyền khi còn hạn, chi phí: theo luật |
| 4b_khong | Không có thời hạn bảo hành | Điều 446: bảo hành do thoả thuận hoặc luật định | Thoả thuận; không làm mất quyền ở 4d |
| 4d | Khuyết tật phát hiện sau khi mua | Điều 445 khoản 1, khoản 3 | Theo luật |
| 5a, 5b | Đồ là của người bán; người khác có quyền thì bên mua được huỷ | Điều 431 khoản 2, Điều 444 | Theo luật. "Không đang cầm cố, thế chấp": thoả thuận |
| 5c | Nhận đồ, trả tiền đúng hẹn | Điều 430, Điều 440 | Theo luật |
| 5d | Vi phạm nghiêm trọng thì được huỷ, trả lại những gì đã nhận | Điều 423, Điều 427 | Theo luật |
| 5đ | Thoả thuận khác | Điều 398 | Thoả thuận |
| 6a, 6a_trong_1, 6a_trong_2 | Cách gửi thông báo | | Thoả thuận |
| 6b | Thương lượng, rồi Toà án | Điều 398 khoản 2 điểm g; BLTTDS Điều 26 khoản 3 | Thoả thuận; quyền ra Toà: theo luật |
| 7a | Có hiệu lực khi bên sau cùng ký | Điều 400 khoản 4, Điều 401 khoản 1 | Theo luật |
| 7b, 7c | Sửa đổi bằng văn bản; 02 bản | Điều 421 khoản 3 | Sửa đổi: theo luật. Số bản: thoả thuận |

**Trên thẻ**
- Chặn nhà đất, xe có đăng ký, hàng cấm, hàng cần giấy phép ở mọi ô chữ tự gõ: món đồ, lỗi đã biết, giấy tờ kèm theo, thoả thuận khác. Riêng ô nơi giao là
  địa chỉ nên không xét. Đây là danh sách từ khoá, không bắt được mọi cách viết. Xe đạp, xe đẩy, đồ chơi, phụ tùng xe không bị chặn.
- Căn cứ của việc chặn: Điều 431 khoản 1 (tài sản bị cấm hoặc hạn chế chuyển nhượng). Danh sách hàng lấy từ Điều 6
  [Luật Đầu tư 143/2025/QH15](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/01/luat143-2025.pdf), mở ngày 26/12/2026: ma tuý, động vật hoang dã, người và bộ phận cơ thể,
  pháo nổ, bảo vật quốc gia, thuốc lá điện tử. Luật này cấm **kinh doanh**, không nói thẳng về hai người dân mua bán một món.
- Trả sau thì có nhắc bên bán vẫn là chủ món đồ; trả hết trước thì có nhắc rủi ro.

## Chủ dự án đã quyết (26/12/2026)

Các quyết định về nội dung, chốt trước khi duyệt mẫu.

1. Danh sách chặn rộng hơn luật cấm: giữ. Thuốc chữa bệnh, thuốc lá, cổ vật, thuốc trừ sâu bị chặn; vàng, ngoại tệ, tiền ảo, rượu, vật nuôi chỉ nhắc.
2. 4d giữ quyền của bên mua khi đồ có khuyết tật, kể cả khi chọn "không bảo hành". Giữ.

## Chưa xác minh được

- Luật 34/2026/QH16 sửa Luật Đầu tư: chưa mở được nguyên văn. Tra ngày 26/12/2026 thấy nói có thêm khí N2O dùng để hít vào danh mục cấm; thẻ đã chặn "bóng cười".
- Súng, vũ khí, thuốc, thuốc lá, cổ vật: chặn để an toàn, chưa đối chiếu từng luật riêng.
- Bán hàng thường xuyên thì có thể phải theo luật thương mại và luật bảo vệ người tiêu dùng: chưa xét, mẫu chỉ dành cho hai cá nhân.

## Nguyên văn đã mở

### Điều 161 Bộ luật Dân sự

`09001000000000002000001100000000000000000001000000000000000016100000000000000000`

> Điều 9.1.LQ.161. Thời điểm xác lập quyền sở hữu, quyền khác đối với tài sản
>
> (Điều 161 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Thời điểm xác lập quyền sở hữu, quyền khác đối với tài sản thực hiện theo quy định của Bộ luật này, luật khác có liên quan; trường hợp luật không có quy định thì thực hiện theo thỏa thuận của các bên; trường hợp luật không quy định và các bên không có thỏa thuận thì thời điểm xác lập quyền sở hữu, quyền khác đối với tài sản là thời điểm tài sản được chuyển giao.
>
> Thời điểm tài sản được chuyển giao là thời điểm bên có quyền hoặc người đại diện hợp pháp của họ chiếm hữu tài sản.
>
> 2. Trường hợp tài sản chưa được chuyển giao mà phát sinh hoa lợi, lợi tức thì hoa lợi, lợi tức thuộc về bên có tài sản chuyển giao, trừ trường hợp có thỏa thuận khác.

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

### Điều 427 Bộ luật Dân sự

`09001000000000003000001500000000000000000007000000000000000042700000000000000000`

> Điều 9.1.LQ.427. Hậu quả của việc huỷ bỏ hợp đồng
>
> (Điều 427 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Khi hợp đồng bị hủy bỏ thì hợp đồng không có hiệu lực từ thời điểm giao kết, các bên không phải thực hiện nghĩa vụ đã thỏa thuận, trừ thỏa thuận về phạt vi phạm, bồi thường thiệt hại và thỏa thuận về giải quyết tranh chấp.
>
> 2. Các bên phải hoàn trả cho nhau những gì đã nhận sau khi trừ chi phí hợp lý trong thực hiện hợp đồng và chi phí bảo quản, phát triển tài sản.
>
> Việc hoàn trả được thực hiện bằng hiện vật. Trường hợp không hoàn trả được bằng hiện vật thì được trị giá thành tiền để hoàn trả.
>
> Trường hợp các bên cùng có nghĩa vụ hoàn trả thì việc hoàn trả phải được thực hiện cùng một thời điểm, trừ trường hợp có thỏa thuận khác hoặc pháp luật có quy định khác.
>
> 3. Bên bị thiệt hại do hành vi vi phạm nghĩa vụ của bên kia được bồi thường.
>
> 4. Việc giải quyết hậu quả của việc hủy bỏ hợp đồng liên quan đến quyền nhân thân do Bộ luật này và luật khác có liên quan quy định.
>
> 5. Trường hợp việc hủy bỏ hợp đồng không có căn cứ quy định tại các điều 423, 424, 425 và 426 của Bộ luật này thì bên hủy bỏ hợp đồng được xác định là bên vi phạm nghĩa vụ và phải thực hiện trách nhiệm dân sự do không thực hiện đúng nghĩa vụ theo quy định của Bộ luật này, luật khác có liên quan.

### Điều 430 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000043000000000000000000`

> Điều 9.1.LQ.430. Hợp đồng mua bán tài sản
>
> (Điều 430 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Hợp đồng mua bán tài sản là sự thỏa thuận giữa các bên, theo đó bên bán chuyển quyền sở hữu tài sản cho bên mua và bên mua trả tiền cho bên bán.
>
> Hợp đồng mua bán nhà ở, mua bán nhà để sử dụng vào mục đích khác được thực hiện theo quy định của Bộ luật này, Luật nhà ở và luật khác có liên quan.

### Điều 431 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000043100000000000000000`

> Điều 9.1.LQ.431. Đối tượng của hợp đồng mua bán
>
> (Điều 431 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Tài sản được quy định tại Bộ luật này đều có thể là đối tượng của hợp đồng mua bán. Trường hợp theo quy định của luật, tài sản bị cấm hoặc bị hạn chế chuyển nhượng thì tài sản là đối tượng của hợp đồng mua bán phải phù hợp với các quy định đó.
>
> 2. Tài sản bán thuộc sở hữu của người bán hoặc người bán có quyền bán.

### Điều 433 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000043300000000000000000`

> Điều 9.1.LQ.433. Giá và phương thức thanh toán
>
> (Điều 433 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Giá, phương thức thanh toán do các bên thoả thuận hoặc do người thứ ba xác định theo yêu cầu của các bên. Trường hợp pháp luật quy định giá, phương thức thanh toán phải theo quy định của cơ quan nhà nước có thẩm quyền thì thỏa thuận của các bên phải phù hợp với quy định đó.
>
> 2. Trường hợp không có thỏa thuận hoặc thỏa thuận không rõ ràng về giá, phương thức thanh toán thì giá được xác định theo giá thị trường, phương thức thanh toán được xác định theo tập quán tại địa điểm và thời điểm giao kết hợp đồng.

### Điều 434 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000043400000000000000000`

> Điều 9.1.LQ.434. Thời hạn thực hiện hợp đồng mua bán
>
> (Điều 434 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Thời hạn thực hiện hợp đồng mua bán do các bên thoả thuận. Bên bán phải giao tài sản cho bên mua đúng thời hạn đã thoả thuận; bên bán chỉ được giao tài sản trước hoặc sau thời hạn nếu được bên mua đồng ý.
>
> 2. Khi các bên không thoả thuận thời hạn giao tài sản thì bên mua có quyền yêu cầu bên bán giao tài sản và bên bán cũng có quyền yêu cầu bên mua nhận tài sản bất cứ lúc nào, nhưng phải báo trước cho nhau một thời gian hợp lý.
>
> 3. Bên mua thanh toán tiền mua theo thời gian thỏa thuận. Nếu không xác định hoặc xác định không rõ ràng thời gian thanh toán thì bên mua phải thanh toán ngay tại thời điểm nhận tài sản mua hoặc nhận giấy tờ chứng nhận quyền sở hữu tài sản.

### Điều 435 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000043500000000000000000`

> Điều 9.1.LQ.435. Địa điểm giao tài sản
>
> (Điều 435 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Địa điểm giao tài sản do các bên thoả thuận; nếu không có thoả thuận thì áp dụng quy định tại khoản 2 Điều 277 của Bộ luật này.

### Điều 436 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000043600000000000000000`

> Điều 9.1.LQ.436. Phương thức giao tài sản
>
> (Điều 436 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Tài sản được giao theo phương thức do các bên thoả thuận; nếu không có thoả thuận thì tài sản do bên bán giao một lần và trực tiếp cho bên mua.
>
> 2. Trường hợp theo thỏa thuận, bên bán giao tài sản cho bên mua thành nhiều lần mà bên bán thực hiện không đúng nghĩa vụ ở một lần nhất định thì bên mua có thể hủy bỏ phần hợp đồng liên quan đến lần vi phạm đó và yêu cầu bồi thường thiệt hại.

### Điều 437 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000043700000000000000000`

> Điều 9.1.LQ.437. Trách nhiệm do giao tài sản không đúng số lượng
>
> (Điều 437 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Trường hợp bên bán giao tài sản với số lượng nhiều hơn số lượng đã thoả thuận thì bên mua có quyền nhận hoặc không nhận phần dôi ra; nếu nhận thì phải thanh toán đối với phần dôi ra theo giá được thỏa thuận trong hợp đồng, trừ trường hợp có thỏa thuận khác.
>
> 2. Trường hợp bên bán giao ít hơn số lượng đã thoả thuận thì bên mua có một trong các quyền sau đây:
>
> a) Nhận phần đã giao và định thời hạn để bên bán giao tiếp phần còn thiếu;
>
> b) Nhận phần đã giao và yêu cầu bồi thường thiệt hại;
>
> c) Hủy bỏ hợp đồng và yêu cầu bồi thường thiệt hại nếu việc vi phạm làm cho bên mua không đạt được mục đích giao kết hợp đồng.

### Điều 438 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000043800000000000000000`

> Điều 9.1.LQ.438. Trách nhiệm do giao vật không đồng bộ
>
> (Điều 438 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Trường hợp vật được giao không đồng bộ làm cho mục đích sử dụng của vật không đạt được thì bên mua có một trong các quyền sau đây:
>
> a) Nhận và yêu cầu bên bán giao tiếp phần hoặc bộ phận còn thiếu, yêu cầu bồi thường thiệt hại và hoãn thanh toán phần hoặc bộ phận đã nhận cho đến khi vật được giao đồng bộ;
>
> b) Hủy bỏ hợp đồng và yêu cầu bồi thường thiệt hại.
>
> 2. Trường hợp bên mua đã trả tiền nhưng chưa nhận vật do giao không đồng bộ thì được trả lãi đối với số tiền đã trả theo lãi suất thỏa thuận giữa các bên nhưng không được vượt quá mức lãi suất được quy định tại khoản 1 Điều 468 của Bộ luật này; nếu không có thỏa thuận thì thực hiện theo quy định tại khoản 2 Điều 468 của Bộ luật này và yêu cầu bên bán bồi thường thiệt hại do giao vật không đồng bộ, kể từ thời điểm phải thực hiện hợp đồng cho đến khi vật được giao đồng bộ.

### Điều 439 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000043900000000000000000`

> Điều 9.1.LQ.439. Trách nhiệm giao tài sản không đúng chủng loại
>
> (Điều 439 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Trường hợp tài sản được giao không đúng chủng loại thì bên mua có một trong các quyền sau đây:
>
> 1. Nhận và thanh toán theo giá do các bên thoả thuận;
>
> 2. Yêu cầu giao tài sản đúng chủng loại và bồi thường thiệt hại;
>
> 3. Hủy bỏ hợp đồng và yêu cầu bồi thường thiệt hại nếu việc giao không đúng chủng loại làm cho bên mua không đạt được mục đích giao kết hợp đồng.
>
> Trường hợp tài sản gồm nhiều chủng loại mà bên bán không giao đúng với thỏa thuận đối với một hoặc một số loại thì bên mua có thể hủy bỏ phần hợp đồng liên quan đến loại tài sản đó và yêu cầu bồi thường thiệt hại.

### Điều 440 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000044000000000000000000`

> Điều 9.1.LQ.440. Nghĩa vụ trả tiền
>
> (Điều 440 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Bên mua có nghĩa vụ thanh toán tiền theo thời hạn, địa điểm và mức tiền được quy định trong hợp đồng.
>
> 2. Trường hợp các bên chỉ có thỏa thuận về thời hạn giao tài sản thì thời hạn thanh toán tiền cũng được xác định tương ứng với thời hạn giao tài sản. Nếu các bên không có thỏa thuận về thời hạn giao tài sản và thời hạn thanh toán tiền thì bên mua phải thanh toán tiền tại thời điểm nhận tài sản.
>
> 3. Trường hợp bên mua không thực hiện đúng nghĩa vụ trả tiền thì phải trả lãi trên số tiền chậm trả theo quy định tại Điều 357 của Bộ luật này.

### Điều 441 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000044100000000000000000`

> Điều 9.1.LQ.441. Thời điểm chịu rủi ro
>
> (Điều 441 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Bên bán chịu rủi ro đối với tài sản trước khi tài sản được giao cho bên mua, bên mua chịu rủi ro đối với tài sản kể từ thời điểm nhận tài sản, trừ trường hợp có thoả thuận khác hoặc luật có quy định khác.
>
> 2. Đối với hợp đồng mua bán tài sản mà pháp luật quy định tài sản đó phải đăng ký quyền sở hữu thì bên bán chịu rủi ro cho đến khi hoàn thành thủ tục đăng ký, bên mua chịu rủi ro kể từ thời điểm hoàn thành thủ tục đăng ký, trừ trường hợp có thoả thuận khác.

### Điều 442 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000044200000000000000000`

> Điều 9.1.LQ.442. Chi phí vận chuyển và chi phí liên quan đến việc chuyển quyền sở hữu
>
> (Điều 442 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Chi phí vận chuyển và chi phí liên quan đến việc chuyển quyền sở hữu do các bên thỏa thuận, trừ trường hợp pháp luật có quy định khác.
>
> 2. Trường hợp các bên không có thoả thuận hoặc thỏa thuận không rõ ràng thì chi phí vận chuyển và chi phí liên quan đến việc chuyển quyền sở hữu được xác định theo chi phí đã được công bố, quy định của cơ quan có thẩm quyền hoặc theo tiêu chuẩn ngành nghề.
>
> 3. Trường hợp không có căn cứ xác định theo quy định tại khoản 1 và khoản 2 Điều này thì chi phí vận chuyển và chi phí liên quan đến việc chuyển quyền sở hữu được xác định theo tiêu chuẩn thông thường hoặc theo tiêu chuẩn riêng phù hợp với mục đích giao kết hợp đồng.
>
> 4. Trường hợp các bên không có thoả thuận và pháp luật không quy định về chi phí vận chuyển và chi phí liên quan đến việc chuyển quyền sở hữu thì bên bán phải chịu chi phí vận chuyển đến địa điểm giao tài sản và chi phí liên quan đến việc chuyển quyền sở hữu.

### Điều 443 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000044300000000000000000`

> Điều 9.1.LQ.443. Nghĩa vụ cung cấp thông tin và hướng dẫn cách sử dụng
>
> (Điều 443 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Bên bán có nghĩa vụ cung cấp cho bên mua thông tin cần thiết về tài sản mua bán và hướng dẫn cách sử dụng tài sản đó; nếu bên bán không thực hiện nghĩa vụ này thì bên mua có quyền yêu cầu bên bán phải thực hiện trong một thời hạn hợp lý; nếu bên bán vẫn không thực hiện làm cho bên mua không đạt được mục đích giao kết hợp đồng thì bên mua có quyền hủy bỏ hợp đồng và yêu cầu bồi thường thiệt hại.

### Điều 444 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000044400000000000000000`

> Điều 9.1.LQ.444. Bảo đảm quyền sở hữu của bên mua đối với tài sản mua bán
>
> (Điều 444 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Bên bán có nghĩa vụ bảo đảm quyền sở hữu đối với tài sản đã bán cho bên mua không bị người thứ ba tranh chấp.
>
> 2. Trường hợp tài sản bị người thứ ba tranh chấp thì bên bán phải đứng về phía bên mua để bảo vệ quyền lợi của bên mua; nếu người thứ ba có quyền sở hữu một phần hoặc toàn bộ tài sản mua bán thì bên mua có quyền hủy bỏ hợp đồng và yêu cầu bên bán bồi thường thiệt hại.
>
> 3. Trường hợp bên mua biết hoặc phải biết tài sản mua bán thuộc sở hữu của người thứ ba mà vẫn mua thì phải trả lại tài sản cho chủ sở hữu và không có quyền yêu cầu bồi thường thiệt hại.

### Điều 445 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000044500000000000000000`

> Điều 9.1.LQ.445. Bảo đảm chất lượng vật mua bán
>
> (Điều 445 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Bên bán phải bảo đảm giá trị sử dụng hoặc các đặc tính của vật mua bán; nếu sau khi mua mà bên mua phát hiện khuyết tật làm mất giá trị hoặc giảm sút giá trị sử dụng của vật đã mua thì phải báo ngay cho bên bán khi phát hiện ra khuyết tật và có quyền yêu cầu bên bán sửa chữa, đổi vật có khuyết tật lấy vật khác, giảm giá và bồi thường thiệt hại, trừ trường hợp có thoả thuận khác.
>
> 2. Bên bán phải bảo đảm vật bán phù hợp với sự mô tả trên bao bì, nhãn hiệu hàng hoá hoặc phù hợp với mẫu mà bên mua đã lựa chọn.
>
> 3. Bên bán không chịu trách nhiệm về khuyết tật của vật trong trường hợp sau đây:
>
> a) Khuyết tật mà bên mua đã biết hoặc phải biết khi mua;
>
> b) Vật bán đấu giá, vật bán ở cửa hàng đồ cũ;
>
> c) Bên mua có lỗi gây ra khuyết tật của vật.

### Điều 446 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000044600000000000000000`

> Điều 9.1.LQ.446. Nghĩa vụ bảo hành
>
> (Điều 446 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Bên bán có nghĩa vụ bảo hành đối với vật mua bán trong một thời hạn, gọi là thời hạn bảo hành, nếu việc bảo hành do các bên thoả thuận hoặc pháp luật có quy định.
>
> Thời hạn bảo hành được tính kể từ thời điểm bên mua có nghĩa vụ phải nhận vật.

### Điều 447 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000044700000000000000000`

> Điều 9.1.LQ.447. Quyền yêu cầu bảo hành
>
> (Điều 447 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Trong thời hạn bảo hành, nếu bên mua phát hiện được khuyết tật của vật mua bán thì có quyền yêu cầu bên bán sửa chữa không phải trả tiền, giảm giá, đổi vật có khuyết tật lấy vật khác hoặc trả lại vật và lấy lại tiền.

### Điều 448 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000044800000000000000000`

> Điều 9.1.LQ.448. Sửa chữa vật trong thời hạn bảo hành
>
> (Điều 448 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Bên bán phải sửa chữa vật và bảo đảm vật có đủ các tiêu chuẩn chất lượng hoặc có đủ các đặc tính đã cam kết.
>
> 2. Bên bán chịu chi phí về sửa chữa và vận chuyển vật đến nơi sửa chữa và từ nơi sửa chữa đến nơi cư trú hoặc trụ sở của bên mua.
>
> 3. Bên mua có quyền yêu cầu bên bán hoàn thành việc sửa chữa trong thời hạn do các bên thoả thuận hoặc trong một thời gian hợp lý; nếu bên bán không thể sửa chữa được hoặc không thể hoàn thành việc sửa chữa trong thời hạn đó thì bên mua có quyền yêu cầu giảm giá, đổi vật có khuyết tật lấy vật khác hoặc trả lại vật và lấy lại tiền.

### Điều 453 Bộ luật Dân sự

`09001000000000003000001600000000000000000001000000000000000045300000000000000000`

> Điều 9.1.LQ.453. Mua trả chậm, trả dần
>
> (Điều 453 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Các bên có thể thoả thuận về việc bên mua trả chậm hoặc trả dần tiền mua trong một thời hạn sau khi nhận tài sản mua. Bên bán được bảo lưu quyền sở hữu đối với tài sản bán cho đến khi bên mua trả đủ tiền, trừ trường hợp có thoả thuận khác.
>
> 2. Hợp đồng mua trả chậm hoặc trả dần phải được lập thành văn bản. Bên mua có quyền sử dụng tài sản mua trả chậm, trả dần và phải chịu rủi ro trong thời gian sử dụng, trừ trường hợp có thoả thuận khác.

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
