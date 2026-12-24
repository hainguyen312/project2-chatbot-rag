# Bảng đối chiếu: giấy xác nhận nợ

Mẫu: `services/drafting/types/xac_nhan_no.yaml`, phiên bản 1, mức `thu_nghiem`. AI đối chiếu ngày 23/12/2026.

**Mẫu này do chủ dự án duyệt để thử nghiệm ngày 24/12/2026. Chưa có người có chuyên môn luật duyệt.** Đổi nội dung mẫu thì phải duyệt lại
(`tests/test_drafting_da_duyet.py`).

**Phạm vi:** một khoản vay tiền Việt Nam giữa hai cá nhân, không có tài sản bảo đảm. Không dùng cho mua chịu, tiền công, bồi thường.

**Nguồn:** Bộ luật Dân sự 91/2015/QH13 (BLDS) và Bộ luật Tố tụng dân sự 92/2015/QH13, kho Pháp Điển trong repo, mở ngày 23/12/2026. Nguyên văn các
điều dùng chung với mẫu vay nằm ở [`vay.md`](vay.md); dưới đây chỉ chép Điều 157, 280, 429.

**Cột "Loại":** như `vay.md`.

| Khoản | Nội dung | Căn cứ | Loại |
|---|---|---|---|
| 1a | Bên vay xác nhận đã vay và đã nhận đủ tiền | Điều 463; Điều 157 khoản 1 điểm a | Xác nhận sự việc |
| 1b_hop_dong, 1b_giay_vay, 1b_khong | Giấy tờ lúc vay | | Xác nhận sự việc |
| 1c | Không phải khoản vay mới | | Thoả thuận, để không bị hiểu là vay thêm |
| 2a, 2a_chua | Nợ gốc đã trả; app tính từ số vay ban đầu trừ số còn lại | | Xác nhận sự việc |
| 2b | Nợ gốc còn lại | Điều 466 khoản 1 | Xác nhận sự việc |
| 2c, 2c_het | Tiền lãi còn nợ tới ngày ký | Điều 280 khoản 2 | Xác nhận sự việc |
| 2d | Quá hạn từ ngày nào | | Xác nhận sự việc |
| 2đ | Không còn nợ khoản nào khác từ khoản vay này | | Thoả thuận; thẻ nhắc bên cho vay kiểm tra trước khi ký |
| 3a, 3a_lai_cu | Trả một lần vào một ngày | Điều 278 khoản 1 | Thoả thuận |
| 3b, 3b_lai_cu | Chia đều hằng tháng theo ngày của kỳ đầu; lãi cũ trả cùng kỳ đầu | Điều 282; tháng thiếu ngày: Điều 148 khoản 3 | Thoả thuận |
| 3c | Trả khi có yêu cầu, có báo trước | Điều 469 | Theo luật. Câu xác định ngày đến hạn là thoả thuận |
| 3e, 3e_lai_cu | Khi đến hạn trả cả gốc, và lãi cũ nếu còn | Điều 466 khoản 1, Điều 280 | Thoả thuận |
| 3d | Hạn mới thay hạn cũ | Điều 421 khoản 1, 3 | Thoả thuận sửa hợp đồng cũ |
| 3g | Đến hạn vào ngày nghỉ | Điều 148 khoản 5, Điều 145 khoản 1 | Theo luật |
| 3h | Nơi trả, chuyển khoản | Điều 466 khoản 3 | Như mẫu vay |
| 4a, 4a_ky | Từ ngày ký không tính lãi | Điều 463 | Theo luật: chỉ trả lãi khi có thoả thuận |
| 4b, 4b_ky | Lãi suất tính trên nợ gốc chưa trả; quá hạn thì theo Điều 5 | Điều 468 khoản 1, Điều 466 khoản 5 | Mức lãi: thoả thuận trong trần của luật |
| 4c | Lãi tháng chia 12, ngày lẻ chia 365 | | Thoả thuận |
| 4đ_ky, 4đ_thang, 4đ_goc | Khi nào trả lãi, tính theo ngày ký hoặc kỳ trả gốc | | Thoả thuận |
| 4d | Lãi cũ không cộng vào gốc, không tính thêm lãi | Điều 466 khoản 5: "trừ trường hợp có thoả thuận khác" chỉ ghi ở điểm b | Thoả thuận có lợi cho bên vay, xem mục "Chưa xác minh được" |
| 5a | Không lãi, chậm trả thì chịu lãi trên **nợ gốc** chậm trả | Điều 466 khoản 4 | Theo luật, chỉ tính trên nợ gốc |
| 5b | Không lãi, chậm trả cũng không tính lãi | Điều 466 khoản 4 | Thoả thuận mà luật cho phép |
| 5c | Gốc quá hạn chịu 150% lãi suất vay | Điều 466 khoản 5 điểm b | Theo luật |
| 5d | Lãi tính theo Điều 4 đến hạn chưa trả thì chịu lãi | Điều 466 khoản 5 điểm a | Theo luật; không áp cho lãi cũ |
| 5đ_goc, 5đ_lai, 5đ_khong_lai | Chậm kỳ nào tính riêng kỳ đó; kỳ đầu có lãi cũ thì lãi cũ không tính vào | Điều 282 | Theo luật |
| 5e, 5e_khong_lai | Tính theo ngày, chia 365 | | Thoả thuận |
| 6a | Không lãi: trả sớm, có báo trước | Điều 470 khoản 1 | Theo luật |
| 6b, 6b_ky | Có lãi: trả sớm vẫn đủ lãi từ ngày ký đến ngày đến hạn | Điều 470 khoản 2 | Theo luật |
| 6c | Có lãi: chỉ trả lãi đến ngày trả | Điều 470 khoản 2 | Thoả thuận mà luật cho phép |
| 6d, 6đ | Trả lúc nào cũng được, lãi đến lúc trả | Điều 469 khoản 1, 2 | Theo luật |
| 7b | Không đòi trước ngày đến hạn | Điều 470 khoản 1, Điều 278 | Theo luật |
| 7c, 7d, 7đ, 7e, 7e_trong_1, 7e_trong_2 | Trả đủ, giấy nhận tiền, đổi chỗ ở, cách gửi thông báo | Điều 466 khoản 1, Điều 277 khoản 2 | Như mẫu vay |
| 7g | Thừa nhận nợ là căn cứ để bắt đầu lại thời hiệu khởi kiện | Điều 157 khoản 1 điểm a | Theo luật. Không ghi ngày bắt đầu |
| 8a | Thương lượng, rồi Toà án | BLDS Điều 398 khoản 2 điểm g; BLTTDS Điều 26 khoản 3 | Như mẫu vay |
| 9a, 9b, 9c | Hiệu lực, sửa đổi, số bản | Điều 400 khoản 4, 401 khoản 1, 421 | Như mẫu vay |
| 9d | Giấy vay cũ vẫn giữ phần không trái | Điều 421 | Thoả thuận |

**Trên thẻ**
- Chặn: nợ gốc còn lại lớn hơn số vay ban đầu; ngày ký lùi về trước hôm nay; ngày nhận tiền, ngày giấy cũ, ngày quá hạn ở tương lai; ngày trả không sau
  ngày ký; dưới 2 kỳ; lãi từ ngày ký vượt trần (Điều 468 khoản 1).
- Chỉ nhắc: quá hạn trên 03 năm tính tới ngày ký (Điều 429); nhận tiền trước 01/01/2017; lãi cũ cao hơn trần tính trên số vay ban đầu từ ngày nhận tiền
  đến ngày ký; từ ngày ký không còn lãi; hẹn ngày mới thì chưa được đòi; câu 2đ.
- Tin nhắn có số đã trả ("vay 50 triệu, trả được 10 triệu") thì không tự điền số còn lại, vì không rõ người dùng nói số nào.

## Ví dụ tính tay

Còn 40 triệu, 6 kỳ, lãi cũ 3,5 triệu, trễ kỳ đầu 30 ngày. Mỗi kỳ 6.666.000, kỳ cuối 6.670.000. Có lãi 12%/năm: gốc trễ chịu 18%/năm, 98.620 đồng. Không
lãi, theo luật 10%/năm: 54.789 đồng. Lãi cũ không sinh lãi ở cả hai trường hợp. Test: `frontend/tests/draft-xac-nhan-no.test.ts`.

## Chủ dự án đã chấp nhận (24/12/2026)

Đây là lựa chọn của chủ dự án khi duyệt mẫu để thử nghiệm, không phải ý kiến của người có chuyên môn luật.

- Ngoài số ghi trong giấy, bên vay không còn nợ khoản nào khác từ khoản vay này (2đ).
- Hạn trả mới thay hạn cũ (3d).
- Tiền lãi cũ không cộng vào gốc và không sinh thêm lãi (4d).
- Thừa nhận nợ là căn cứ để bắt đầu lại thời hiệu khởi kiện (7g). Mẫu không ghi ngày bắt đầu.
- Như mẫu vay: trễ gốc chịu lãi 150% (5c); lãi tính từ ngày ký mà trả trễ thì chịu thêm lãi theo khoản 2 Điều 468 (5d); không lãi mà trễ thì mặc định
  có lãi chậm trả (5a); trả sớm mặc định đủ lãi cả kỳ (6b, 6b_ky); trễ một kỳ thì chưa được đòi cả khoản (5đ).

## Chưa xác minh được

- Thừa nhận nợ **sau khi** đã hết 03 năm có làm thời hiệu bắt đầu lại không: Tạp chí Toà án nêu hai quan điểm và ghi chưa có hướng dẫn. Thẻ chỉ nhắc
  hỏi luật sư, không nói còn hay hết thời hiệu.
- Yêu cầu trả nợ gốc có áp dụng thời hiệu không: Giải đáp 02/TANDTC-PC ngày 02/8/2021 và Công văn 443/VKSTC-V9 mới đọc qua bài dẫn lại.
- Mốc 03 năm tính lại thế nào khi hai bên hẹn ngày trả mới. Vì vậy 7g không ghi ngày bắt đầu.
- Không tính thêm lãi trên tiền lãi cũ: điểm a khoản 5 Điều 466 không ghi "trừ trường hợp có thoả thuận khác" như điểm b. Mẫu coi đây là thoả thuận
  bên cho vay tự bỏ quyền; chưa tìm được nguồn chính thức nói thẳng.
- Khoản vay trước 01/01/2017 có thể phải theo Bộ luật Dân sự cũ ở một số nội dung. Thẻ nhắc hỏi luật sư.
- Các mục chưa xác minh của `vay.md` cũng áp dụng ở đây.

## Nguyên văn đã mở

### Điều 157 Bộ luật Dân sự

`09001000000000001000001000000000000000000002000000000000000015700000000000000000`

> Điều 9.1.LQ.157. Bắt đầu lại thời hiệu khởi kiện vụ án dân sự
>
> (Điều 157 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Thời hiệu khởi kiện vụ án dân sự bắt đầu lại trong trường hợp sau đây:
>
> a) Bên có nghĩa vụ đã thừa nhận một phần hoặc toàn bộ nghĩa vụ của mình đối với người khởi kiện;
>
> b) Bên có nghĩa vụ thừa nhận hoặc thực hiện xong một phần nghĩa vụ của mình đối với người khởi kiện;
>
> c) Các bên đã tự hoà giải với nhau.
>
> 2. Thời hiệu khởi kiện vụ án dân sự bắt đầu lại kể từ ngày tiếp theo sau ngày xảy ra sự kiện quy định tại khoản 1 Điều này.

### Điều 280 Bộ luật Dân sự

`09001000000000003000001500000000000000000002000000000000000028000000000000000000`

> Điều 9.1.LQ.280. Thực hiện nghĩa vụ trả tiền
>
> (Điều 280 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Nghĩa vụ trả tiền phải được thực hiện đầy đủ, đúng thời hạn, đúng địa điểm và phương thức đã thoả thuận.
>
> 2. Nghĩa vụ trả tiền bao gồm cả tiền lãi trên nợ gốc, trừ trường hợp có thoả thuận khác.

### Điều 429 Bộ luật Dân sự

`09001000000000003000001500000000000000000007000000000000000042900000000000000000`

> Điều 9.1.LQ.429. Thời hiệu khởi kiện về hợp đồng
>
> (Điều 429 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Thời hiệu khởi kiện để yêu cầu Tòa án giải quyết tranh chấp hợp đồng là 03 năm, kể từ ngày người có quyền yêu cầu biết hoặc phải biết quyền và lợi ích hợp pháp của mình bị xâm phạm.

## Điền sẵn từ tin nhắn và rà soát

- Số tiền đi với "vay", "cho vay", "mượn" vào ô số tiền vay ban đầu; chỉ "còn nợ", "nợ", "thiếu" mới vào ô nợ gốc còn lại. Tiền lãi ("mới trả lãi 5 triệu")
  không vào ô nào. Không rõ thì để trống.
- Mẫu dành cho hai cá nhân: nợ ngân hàng, công ty thì trả lời ngoài phạm vi (`to_chuc`).
- `scope: vay`: rà soát như hợp đồng vay. Hai khoản 5c, 5d đúng mức khoản 5 Điều 466 thì bộ rà soát không báo trái luật.
