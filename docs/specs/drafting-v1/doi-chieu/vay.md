# Bảng đối chiếu: hợp đồng vay tiền

Mẫu: `services/drafting/types/vay.yaml`, phiên bản 1, mức `thu_nghiem`. AI đối chiếu ngày 23/12/2026.

**Mẫu này do chủ dự án duyệt để thử nghiệm ngày 24/12/2026. Chưa có người có chuyên môn luật duyệt.** Đổi nội dung mẫu thì phải duyệt lại
(`tests/test_drafting_da_duyet.py`).

**Nguồn:** kho Pháp Điển trong repo, mở ngày 23/12/2026.
- Bộ luật Dân sự 91/2015/QH13 (BLDS): `law-crawler/phap-dien/demuc/eb0e4753-243e-4344-90e6-70aaf5188a6d.html`
- Bộ luật Tố tụng dân sự 92/2015/QH13 (BLTTDS): `law-crawler/phap-dien/demuc/2a0ee4ce-….html`

**Cột "Loại":** *Theo luật*: lời văn bám nội dung điều luật. *Thoả thuận*: luật để hai bên tự chọn hoặc không nói tới, mẫu chọn sẵn một cách.
Tên khoản (1a, 4b…) là mã trong file mẫu; số in ra văn bản do code đánh lại, vd 1.1, 4.2.

| Khoản | Nội dung | Căn cứ | Loại |
|---|---|---|---|
| 1a | Cho vay số tiền | Điều 463 | Theo luật |
| 1b | Mục đích vay, quyền kiểm tra, quyền đòi sớm khi dùng sai | Điều 467 | Thoả thuận mà Điều 467 cho phép; quyền kiểm tra và đòi sớm theo luật |
| 1b_khong_ky_han | Như 1b, bỏ câu đòi trước thời hạn | Điều 467, 469 | Như 1b. Không có kỳ hạn thì bên cho vay vốn đòi được bất cứ lúc nào |
| 1c | Không có tài sản bảo đảm | | Thoả thuận, đúng phạm vi mẫu |
| 2a, 7a | Giao đủ tiền, đúng ngày | Điều 465 khoản 1 | Theo luật |
| 2b, 2c | Tiền mặt có giấy nhận tiền; chuyển khoản có chứng từ | | Thoả thuận, để có bằng chứng |
| 3a, 3b | Thời hạn vay | Điều 278 khoản 1 | Thoả thuận |
| 3c | Không kỳ hạn, báo trước | Điều 469 | Theo luật. Câu "ngày đến hạn là ngày ghi trong thông báo" là thoả thuận, để biết lãi quá hạn tính từ đâu |
| 3d, 3e | Trả gốc một lần, xác định ngày đến hạn | Điều 466 khoản 1, 278 | Thoả thuận |
| 3đ | Chia đều hằng tháng, ngày đến hạn từng kỳ | Điều 282; tháng thiếu ngày: Điều 148 khoản 3 | Thoả thuận |
| 3g | Đến hạn vào ngày nghỉ thì sang ngày làm việc tiếp theo | Điều 148 khoản 5; Điều 145 khoản 1 cho thoả thuận khác | Theo luật |
| 3h | Nơi trả nợ, hoặc chuyển khoản theo thông báo | Điều 466 khoản 3 | Nơi cư trú: theo luật. Chuyển khoản và cách thông báo: thoả thuận |
| 4a | Không tính lãi | Điều 463 | Theo luật: chỉ trả lãi khi có thoả thuận |
| 4b, 4b_tra_gop | Lãi suất; từ ngày đến hạn thì gốc quá hạn chỉ chịu lãi Điều 5 | Điều 468 khoản 1; Điều 466 khoản 5 | Mức lãi: thoả thuận trong trần của luật. Không tính chồng hai loại lãi: theo Điều 466 khoản 5, lãi trong hạn chỉ "tương ứng với thời hạn vay" |
| 4c | Lãi tháng chia 12, ngày lẻ chia 365 | | Thoả thuận: luật không quy định cách chia |
| 4d, 4đ, 4e | Khi nào trả lãi | | Thoả thuận |
| 5a | Không lãi, chậm trả thì chịu lãi theo khoản 2 Điều 468 | Điều 466 khoản 4 | Theo luật |
| 5b | Không lãi, chậm trả cũng không tính lãi | Điều 466 khoản 4: "trừ trường hợp có thoả thuận khác" | Thoả thuận |
| 5c | Gốc quá hạn chịu 150% lãi suất vay | Điều 466 khoản 5 điểm b | Theo luật; luật cho thoả thuận khác, mẫu không mở lựa chọn |
| 5d | Lãi đến hạn chưa trả chịu lãi theo khoản 2 Điều 468 | Điều 466 khoản 5 điểm a | Theo luật |
| 5đ_goc, 5đ_lai, 5đ_khong_lai | Chậm kỳ nào tính riêng kỳ đó | Điều 282 | Theo luật. Chỉ có khi trả theo kỳ và có tính lãi chậm trả |
| 5e, 5e_khong_lai | Lãi chậm trả tính theo ngày, chia 365 | | Thoả thuận |
| 6a | Không lãi: trả sớm, có báo trước | Điều 470 khoản 1 | Theo luật |
| 6b, 6b_tra_gop | Có lãi: trả sớm vẫn đủ lãi | Điều 470 khoản 2 | Theo luật. Câu về trả trước một phần: thoả thuận |
| 6c | Có lãi: chỉ trả lãi đến ngày trả, có báo trước | Điều 470 khoản 2: "trừ trường hợp có thoả thuận khác" | Thoả thuận |
| 6d, 6đ | Không kỳ hạn: trả lúc nào cũng được, lãi đến lúc trả | Điều 469 khoản 1, 2 | Theo luật |
| 7b, 7b_muc_dich | Không đòi tiền trước thời hạn | Điều 465 khoản 3, 467, 470 khoản 1 | Theo luật; ngoại lệ dùng sai mục đích theo Điều 467 |
| 7c | Trả đủ, đúng hạn | Điều 466 khoản 1, Điều 463 | Theo luật |
| 7d | Quyền xin giấy xác nhận đã trả | | Thoả thuận, để có bằng chứng |
| 7đ | Đổi chỗ ở, số điện thoại thì báo | Điều 277 khoản 2 | Luật chỉ buộc bên có quyền báo khi đổi nơi cư trú; mở rộng cho hai bên và số điện thoại là thoả thuận |
| 7e, 7e_trong_1, 7e_trong_2 | Cách gửi thông báo | | Thoả thuận. Thiếu số điện thoại của một trong hai bên thì chỉ in "bằng văn bản" |
| 8a | Thương lượng, rồi Toà án có thẩm quyền | BLDS Điều 398 khoản 2 điểm g; BLTTDS Điều 26 khoản 3 | Thương lượng trước: thoả thuận. Không ghi tên hay cấp toà |
| 9a | Có hiệu lực khi bên sau cùng ký | Điều 401 khoản 1, 400 khoản 4 | Theo luật |
| 9b | Sửa đổi bằng văn bản | Điều 421 khoản 1, 3 | Theo luật |
| 9c | Hai bản, mỗi bên một bản | | Thoả thuận |

**Phần đầu:** quốc hiệu, tiêu ngữ và câu mở đầu là **theo thói quen trình bày**, không phải luật buộc với hợp đồng giữa hai cá nhân.

**Trên thẻ**
- Trần lãi 20%/năm lấy từ luật rà soát `LAI_SUAT_VAY_TRAN` (Điều 468 khoản 1), không ghi số riêng trong mẫu.
- Nhắc khi một bên chưa đủ 18 tuổi: Điều 20 khoản 1 (người thành niên).

## Ví dụ tính tay

Vay 60 triệu, 12%/năm, 6 tháng, trễ 30 ngày. Lãi quá hạn 150% × 12% = 18%/năm; lãi trên tiền lãi chậm trả 50% × 20% = 10%/năm. Phép tính chi tiết và
test: `frontend/tests/draft-template.test.ts`.

| Cách trả | Lãi trong hạn | Lãi trên gốc quá hạn | Lãi trên lãi chậm trả |
|---|---|---|---|
| Gốc và lãi một lần | 3.600.000 | 887.671 | 29.589 |
| Gốc một lần, lãi hằng tháng, trễ kỳ cuối | 3.600.000 | 887.671 | 4.932 |
| Chia đều hằng tháng, trễ kỳ cuối | 2.100.000 | 147.945 | 822 |
| Chia đều hằng tháng, trễ kỳ 3 | 2.100.000 | 147.945 | 3.288 |
| Không lãi, một lần, tính lãi chậm trả theo luật | 0 | 493.151 | 0 |
| Không lãi, chia đều, trễ kỳ cuối | 0 | 82.192 | 0 |
| Không lãi, không tính lãi chậm trả | 0 | 0 | 0 |

## Chủ dự án đã chấp nhận (24/12/2026)

Đây là lựa chọn của chủ dự án khi duyệt mẫu để thử nghiệm, không phải ý kiến của người có chuyên môn luật.

- Trễ hạn trả gốc thì gốc quá hạn chịu lãi bằng 150% lãi suất vay (5c).
- Trễ hạn trả lãi thì tiền lãi đó chịu thêm lãi theo khoản 2 Điều 468 (5d).
- Vay không lãi mà trả chậm thì mặc định có lãi chậm trả theo luật (5a); người dùng đổi được sang không tính (5b).
- Vay có lãi mà trả sớm thì mặc định vẫn đủ lãi cả kỳ (6b); người dùng đổi được sang chỉ trả lãi đến ngày trả (6c).
- Trả hằng tháng mà trễ một kỳ thì bên cho vay chưa được đòi cả khoản. Mẫu không có điều khoản này, thẻ báo trước cho bên cho vay.
- Dùng tiền sai mục đích đã ghi thì bên cho vay được đòi trước hạn (1b).

## Chưa xác minh được

- Tình trạng hiệu lực hiện nay của BLDS trên vbpl.vn: trang cần JavaScript, chưa đọc được. Các bài viết năm 2026 tìm thấy vẫn dẫn trần 20%/năm, nhưng
  đó không phải nguồn chính thức. Cũng chưa thấy nghị quyết nào của Uỷ ban thường vụ Quốc hội điều chỉnh mức này.
- Luật Công chứng mới 04/2026/QH16, hiệu lực 01/01/2027: mới đọc qua báo, không thấy nhắc hợp đồng vay. Vì vậy `hinh_thuc.cong_chung` để
  `chua_xac_minh` và thẻ không nói gì về công chứng.
- Nghị quyết 01/2019/NQ-HĐTP về lãi: chỉ đọc bản đăng lại ở hoatieu.vn, khớp với 5c và 5d, không đưa vào căn cứ.
- Điều khoản "chậm một kỳ thì đòi cả khoản": luật không nói thẳng, nên mẫu không có; thẻ báo trước cho bên cho vay ở lựa chọn chia đều hằng tháng.

## Nguyên văn đã mở

Chép tự động từ kho, bỏ dòng "Điều này có nội dung liên quan đến…" do kho thêm. Dòng mã dưới mỗi điều là mapc trong kho.

### Điều 20 Bộ luật Dân sự

`09001000000000001000000300000000000000000001000000000000000002000000000000000000`

> Điều 9.1.LQ.20. Người thành niên
>
> (Điều 20 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Người thành niên là người từ đủ mười tám tuổi trở lên.
>
> 2. Người thành niên có năng lực hành vi dân sự đầy đủ, trừ trường hợp quy định tại các điều 22, 23 và 24 của Bộ luật này.

### Điều 145 Bộ luật Dân sự

`09001000000000001000001000000000000000000001000000000000000014500000000000000000`

> Điều 9.1.LQ.145. Áp dụng cách tính thời hạn
>
> (Điều 145 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Cách tính thời hạn được áp dụng theo quy định của Bộ luật này, trừ trường hợp có thoả thuận khác hoặc pháp luật có quy định khác.
>
> 2. Thời hạn được tính theo dương lịch, trừ trường hợp có thoả thuận khác.

### Điều 148 Bộ luật Dân sự

`09001000000000001000001000000000000000000001000000000000000014800000000000000000`

> Điều 9.1.LQ.148. Kết thúc thời hạn
>
> (Điều 148 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Khi thời hạn tính bằng ngày thì thời hạn kết thúc tại thời điểm kết thúc ngày cuối cùng của thời hạn.
>
> 2. Khi thời hạn tính bằng tuần thì thời hạn kết thúc tại thời điểm kết thúc ngày tương ứng của tuần cuối cùng của thời hạn.
>
> 3. Khi thời hạn tính bằng tháng thì thời hạn kết thúc tại thời điểm kết thúc ngày tương ứng của tháng cuối cùng của thời hạn; nếu tháng kết thúc thời hạn không có ngày tương ứng thì thời hạn kết thúc vào ngày cuối cùng của tháng đó.
>
> 4. Khi thời hạn tính bằng năm thì thời hạn kết thúc tại thời điểm kết thúc ngày, tháng tương ứng của năm cuối cùng của thời hạn.
>
> 5. Khi ngày cuối cùng của thời hạn là ngày nghỉ cuối tuần hoặc ngày nghỉ lễ thì thời hạn kết thúc tại thời điểm kết thúc ngày làm việc tiếp theo ngày nghỉ đó.
>
> 6. Thời điểm kết thúc ngày cuối cùng của thời hạn vào lúc hai mươi tư giờ của ngày đó.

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

### Điều 282 Bộ luật Dân sự

`09001000000000003000001500000000000000000002000000000000000028200000000000000000`

> Điều 9.1.LQ.282. Thực hiện nghĩa vụ theo định kỳ
>
> (Điều 282 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Nghĩa vụ được thực hiện theo định kỳ theo thoả thuận, theo quy định của pháp luật hoặc quyết định của cơ quan có thẩm quyền.
>
> Việc chậm thực hiện nghĩa vụ theo từng kỳ cũng bị coi là chậm thực hiện nghĩa vụ.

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

### Điều 463 Bộ luật Dân sự

`09001000000000003000001600000000000000000004000000000000000046300000000000000000`

> Điều 9.1.LQ.463. Hợp đồng vay tài sản
>
> (Điều 463 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Hợp đồng vay tài sản là sự thỏa thuận giữa các bên, theo đó bên cho vay giao tài sản cho bên vay; khi đến hạn trả, bên vay phải hoàn trả cho bên cho vay tài sản cùng loại theo đúng số lượng, chất lượng và chỉ phải trả lãi nếu có thoả thuận hoặc pháp luật có quy định.

### Điều 465 Bộ luật Dân sự

`09001000000000003000001600000000000000000004000000000000000046500000000000000000`

> Điều 9.1.LQ.465. Nghĩa vụ của bên cho vay
>
> (Điều 465 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Giao tài sản cho bên vay đầy đủ, đúng chất lượng, số lượng vào thời điểm và địa điểm đã thoả thuận.
>
> 2. Bồi thường thiệt hại cho bên vay, nếu bên cho vay biết tài sản không bảo đảm chất lượng mà không báo cho bên vay biết, trừ trường hợp bên vay biết mà vẫn nhận tài sản đó.
>
> 3. Không được yêu cầu bên vay trả lại tài sản trước thời hạn, trừ trường hợp quy định tại Điều 470 của Bộ luật này hoặc luật khác có liên quan quy định khác.

### Điều 466 Bộ luật Dân sự

`09001000000000003000001600000000000000000004000000000000000046600000000000000000`

> Điều 9.1.LQ.466. Nghĩa vụ trả nợ của bên vay
>
> (Điều 466 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Bên vay tài sản là tiền thì phải trả đủ tiền khi đến hạn; nếu tài sản là vật thì phải trả vật cùng loại đúng số lượng, chất lượng, trừ trường hợp có thoả thuận khác.
>
> 2. Trường hợp bên vay không thể trả vật thì có thể trả bằng tiền theo trị giá của vật đã vay tại địa điểm và thời điểm trả nợ, nếu được bên cho vay đồng ý.
>
> 3. Địa điểm trả nợ là nơi cư trú hoặc nơi đặt trụ sở của bên cho vay, trừ trường hợp có thoả thuận khác.
>
> 4. Trường hợp vay không có lãi mà khi đến hạn bên vay không trả nợ hoặc trả không đầy đủ thì bên cho vay có quyền yêu cầu trả tiền lãi với mức lãi suất theo quy định tại khoản 2 Điều 468 của Bộ luật này trên số tiền chậm trả tương ứng với thời gian chậm trả, trừ trường hợp có thoả thuận khác hoặc luật có quy định khác.
>
> 5. Trường hợp vay có lãi mà khi đến hạn bên vay không trả hoặc trả không đầy đủ thì bên vay phải trả lãi như sau:
>
> a) Lãi trên nợ gốc theo lãi suất thỏa thuận trong hợp đồng tương ứng với thời hạn vay mà đến hạn chưa trả; trường hợp chậm trả thì còn phải trả lãi theo mức lãi suất quy định tại khoản 2 Điều 468 của Bộ luật này;
>
> b) Lãi trên nợ gốc quá hạn chưa trả bằng 150% lãi suất vay theo hợp đồng tương ứng với thời gian chậm trả, trừ trường hợp có thoả thuận khác.

### Điều 467 Bộ luật Dân sự

`09001000000000003000001600000000000000000004000000000000000046700000000000000000`

> Điều 9.1.LQ.467. Sử dụng tài sản vay
>
> (Điều 467 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Các bên có thể thoả thuận về việc tài sản vay phải được sử dụng đúng mục đích vay. Bên cho vay có quyền kiểm tra việc sử dụng tài sản và có quyền đòi lại tài sản vay trước thời hạn nếu đã nhắc nhở mà bên vay vẫn sử dụng tài sản trái mục đích.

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

### Điều 469 Bộ luật Dân sự

`09001000000000003000001600000000000000000004000000000000000046900000000000000000`

> Điều 9.1.LQ.469. Thực hiện hợp đồng vay không kỳ hạn
>
> (Điều 469 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Đối với hợp đồng vay không kỳ hạn và không có lãi thì bên cho vay có quyền đòi lại tài sản và bên vay cũng có quyền trả nợ vào bất cứ lúc nào, nhưng phải báo cho nhau biết trước một thời gian hợp lý, trừ trường hợp có thoả thuận khác.
>
> 2. Đối với hợp đồng vay không kỳ hạn và có lãi thì bên cho vay có quyền đòi lại tài sản bất cứ lúc nào, nhưng phải báo trước cho bên vay một thời gian hợp lý và được trả lãi đến thời điểm nhận lại tài sản, còn bên vay cũng có quyền trả lại tài sản bất cứ lúc nào và chỉ phải trả lãi cho đến thời điểm trả nợ, nhưng cũng phải báo trước cho bên cho vay một thời gian hợp lý.

### Điều 470 Bộ luật Dân sự

`09001000000000003000001600000000000000000004000000000000000047000000000000000000`

> Điều 9.1.LQ.470. Thực hiện hợp đồng vay có kỳ hạn
>
> (Điều 470 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Đối với hợp đồng vay có kỳ hạn và không có lãi thì bên vay có quyền trả lại tài sản bất cứ lúc nào, nhưng phải báo trước cho bên cho vay một thời gian hợp lý, còn bên cho vay chỉ được đòi lại tài sản trước kỳ hạn, nếu được bên vay đồng ý.
>
> 2. Đối với hợp đồng vay có kỳ hạn và có lãi thì bên vay có quyền trả lại tài sản trước kỳ hạn, nhưng phải trả toàn bộ lãi theo kỳ hạn, trừ trường hợp có thoả thuận khác hoặc luật có quy định khác.

### Điều 26 Bộ luật Tố tụng dân sự

`37005000000000001000003000000000000000000010000000000000000002600000000000000000`

> Điều 37.5.LQ.26. Những tranh chấp về dân sự thuộc thẩm quyền giải quyết của Tòa án
>
> (Điều 26 Bộ luật số 92/2015/QH13, có hiệu lực thi hành kể từ ngày 01/07/2016)
>
> …
>
> 3. Tranh chấp về giao dịch dân sự, hợp đồng dân sự.

