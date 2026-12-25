# Bảng đối chiếu: giấy uỷ quyền làm một việc đơn giản

Mẫu: `services/drafting/types/uy_quyen_don_gian.yaml`, phiên bản 1, mức `thu_nghiem`. AI đối chiếu ngày 24/12/2026.

**Mẫu này do chủ dự án duyệt để thử nghiệm ngày 26/12/2026. Chưa có người có chuyên môn luật duyệt.** Đổi nội dung mẫu thì phải duyệt lại
(`tests/test_drafting_da_duyet.py`).

**Phạm vi:** một cá nhân uỷ quyền cho một cá nhân nộp hồ sơ, nhận giấy tờ, nhận bưu phẩm hoặc nhận hàng, không thù lao. Không dùng để nhận tiền, lương
hưu, trợ cấp, vay, mua bán, chuyển quyền sở hữu tài sản, việc nhà đất, đăng ký hay sang tên xe, ly hôn, việc ở Toà án.

**Nguồn:** Bộ luật Dân sự 91/2015/QH13 (BLDS), Nghị định 23/2015/NĐ-CP và Thông tư 01/2020/TT-BTP, kho Pháp Điển trong repo; Nghị định 280/2025/NĐ-CP
([bản ký](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/10/280-cp.signed.pdf)). Mở ngày 24/12/2026.

| Khoản | Nội dung | Căn cứ | Loại |
|---|---|---|---|
| Phần đầu | Ai uỷ quyền cho ai | BLDS Điều 138 khoản 1 | Theo luật |
| 1a | Việc được uỷ quyền, chép từ ô người dùng gõ | Điều 141 khoản 1 điểm c | Theo luật: phạm vi theo nội dung uỷ quyền |
| 1b | Nơi thực hiện | | Lựa chọn của mẫu |
| 1c | Được ký giấy giao nhận, biên nhận cần cho việc đó | | Lựa chọn của mẫu |
| 1d | Không được bán, tặng cho, cầm cố, vay tiền, làm việc khác | Điều 141 khoản 1 | Lựa chọn của mẫu, nói rõ giới hạn của phạm vi |
| 2a_xong | Hiệu lực đến khi xong việc, không quá 01 năm từ ngày ký | Điều 140 khoản 1; Điều 563 | Thoả thuận. **Mức tối đa 01 năm là lựa chọn của mẫu**, không phải trần của luật |
| 2a_thang | Hiệu lực theo số tháng | Điều 563 | Thoả thuận. **Tối đa 12 tháng là lựa chọn của mẫu** |
| 2a_ngay | Hiệu lực đến một ngày | Điều 563 | Thoả thuận. **Ngày hết hạn không quá 01 năm kể từ ngày tạo là lựa chọn của mẫu** |
| 2b | Xong việc sớm thì hết hiệu lực | Điều 140 khoản 3 điểm c | Theo luật |
| 3a_khong | Không được uỷ quyền lại, trừ trường hợp luật cho phép | Điều 564 khoản 1 | Theo luật |
| 3a_co | Đồng ý cho uỷ quyền lại trong phạm vi Điều 1 | Điều 564 khoản 1 điểm a, khoản 2 | Theo luật |
| 4a | Không có thù lao | Điều 562 | Theo luật: chỉ trả thù lao khi có thoả thuận |
| 4b | Cung cấp giấy tờ, thanh toán chi phí hợp lý | Điều 567 khoản 1, 3 | Theo luật |
| 4c_hai | Báo kết quả, giữ gìn giấy tờ, giữ bí mật, giao lại | Điều 565 khoản 1, 3, 4, 5 | Theo luật |
| 4c_mot | Như trên, viết là "Tôi yêu cầu người được uỷ quyền…" | Điều 568 khoản 1, 2; Điều 565 | Người kia chưa ký nên giấy không hứa thay họ |
| 4d | Chịu trách nhiệm về cam kết trong phạm vi uỷ quyền | Điều 567 khoản 2 | Theo luật |
| 5a | Mỗi bên chấm dứt bất cứ lúc nào, báo trước một thời gian hợp lý | Điều 569 khoản 1, 2 (không có thù lao) | Theo luật |
| 5b | Người uỷ quyền báo bằng văn bản cho nơi đã nêu | Điều 569 khoản 1 đoạn 2 | Theo luật |

Không đưa khoản bồi thường vào mẫu: chứng thực chữ ký trên giấy uỷ quyền chỉ áp dụng khi "không có nghĩa vụ bồi thường của bên được uỷ quyền" (Nghị định
23/2015 Điều 24 khoản 4 điểm d). Bồi thường theo luật (Điều 565 khoản 6) vẫn áp dụng dù giấy không nhắc.

**Trên thẻ**

- Chặn: có thù lao; mô tả việc hoặc nơi làm rõ là ngoài phạm vi; thời hạn trên 12 tháng; ngày hết hạn đã qua hoặc quá 01 năm kể từ ngày tạo; chắc chắn
  dưới 15 tuổi.
- Chỉ nhắc: chữ chưa chắc (tiền, xe, ngân hàng, tài sản, kết hôn, ký hợp đồng, ký giấy tờ thay, thuê nhà…); một trong hai người có thể chưa đủ 18 tuổi; cho uỷ quyền lại.
- Việc xét chữ chạy trên trình duyệt (`frontend/src/lib/draft-chu.ts`), không gửi đi, không ghi log. Đây là lưới bắt cụm từ, **không bắt được mọi cách
  nói**; khoản 1d trong giấy là lớp thứ hai.

**Lời nhắc chứng thực**

- Nộp, nhận giấy tờ và nhận bưu phẩm: thuộc Thông tư 01/2020 Điều 14 khoản 2 điểm a, b. Thẻ nhắc khoan ký, mang giấy và căn cước đến ký tại chỗ
  (Nghị định 23/2015 Điều 24 khoản 2: "ký trước mặt"). Cả hai cùng ký thì cả hai cùng đi (Thông tư 01/2020 Điều 13 khoản 2).
- Nhận hàng: không có tên trong khoản 2 Điều 14, nên theo khoản 3 không chứng thực chữ ký trên giấy uỷ quyền mà theo thủ tục chứng thực giao dịch.
- Thẻ chỉ nói "UBND xã, phường hoặc tổ chức hành nghề công chứng", không nêu phí, không hứa nơi đó sẽ nhận.

**Tuổi.** Chủ dự án chốt ngày 24/12/2026: năm sinh cho thấy chắc chắn dưới 15 tuổi (năm nay trừ năm sinh nhỏ hơn 15) thì chặn, với cả hai bên. Đúng 15 thì
còn tuỳ ngày sinh, nên từ đó tới 18 chỉ nhắc. Người uỷ quyền: Điều 21 khoản 3 đòi người đại diện theo pháp luật đồng ý, mẫu không có chỗ cho người đó
ký. Người được uỷ quyền: Điều 138 khoản 3 chỉ nói tới người từ đủ 15 tuổi.

**Rà soát.** Bộ rà soát chưa có loại uỷ quyền, nên mẫu không khai `scope`, thẻ không có nút [Rà soát bản này], và không gán tạm vào loại khác.

**Lương hưu, trợ cấp.** Thông tư 01/2020 có cho chứng thực chữ ký trên giấy uỷ quyền nhận hộ, nhưng nơi chi trả có mẫu và thời hạn riêng. Mẫu không
nhận việc này; máy chủ trả lời ngoài phạm vi (`uy_quyen_luong_huu`) kèm gợi ý dùng mẫu của cơ quan bảo hiểm xã hội.

**Nhận lương.** Cũng là ngoài phạm vi (`uy_quyen_luong`), gợi ý hỏi mẫu của nơi làm việc.

**Khiếu nại, tố cáo.** Chặn. Luật Khiếu nại 02/2011/QH13 Điều 12 khoản 1 điểm a chỉ cho uỷ quyền khi người khiếu nại "ốm đau, già yếu, có nhược điểm về thể
chất hoặc vì lý do khách quan khác mà không thể tự mình khiếu nại" (kho Pháp Điển, mở 24/12/2026).

## Chưa xác minh được

- **Công văn 349/BTTP-CC,CT,QTV ngày 03/4/2026** của Cục Bổ trợ tư pháp: chưa đọc bản gốc. Nguồn thứ cấp: chủ dự án đọc bản tóm tắt trên Thư Viện Pháp Luật
  ([bài 109605](https://thuvienphapluat.vn/chinh-sach-phap-luat-moi/vn/ho-tro-phap-luat/chinh-sach-moi/109605/cong-van-huong-dan-chung-thuc-chu-ky-trong-giay-uy-quyen-moi-nhat-cong-van-349-bttp-cc-ct-qtv))
  ngày 24/12/2026; theo đó công văn vẫn dẫn Điều 14 Thông tư 01/2020 với đúng bốn nhóm việc, việc khác theo thủ tục chứng thực giao dịch. Không trái bảng này.
- Giá trị của giấy uỷ quyền chỉ có một chữ ký: BLDS viết "hợp đồng uỷ quyền là sự thoả thuận giữa các bên" (Điều 562); chưa tìm được nguồn chính thức
  nói thẳng về giấy một bên ký.
- Quy định về uỷ quyền nhận lương hưu (tối đa 12 tháng, chứng thực; bỏ giới hạn từ 01/3/2027): mới đọc qua báo, chưa đọc nguyên văn luật.
- Thông tư 30/2025 và việc Điều 14 Thông tư 01/2020 còn nguyên: chưa đọc được nguyên văn.
- Phần hết hiệu lực của Thông tư 04/2020/TT-BTP (việc hộ tịch không được uỷ quyền).
- Phí chứng thực; Văn bản hợp nhất 753/VBHN-BTP.

## Nguyên văn đã mở

### Điều 21 Bộ luật Dân sự

`09001000000000001000000300000000000000000001000000000000000002100000000000000000`

> Điều 9.1.LQ.21. Người chưa thành niên
>
> (Điều 21 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Người chưa thành niên là người chưa đủ mười tám tuổi.
>
> 2. Giao dịch dân sự của người chưa đủ sáu tuổi do người đại diện theo pháp luật của người đó xác lập, thực hiện.
>
> 3. Người từ đủ sáu tuổi đến chưa đủ mười lăm tuổi khi xác lập, thực hiện giao dịch dân sự phải được người đại diện theo pháp luật đồng ý, trừ giao dịch dân sự phục vụ nhu cầu sinh hoạt hàng ngày phù hợp với lứa tuổi.
>
> 4. Người từ đủ mười lăm tuổi đến chưa đủ mười tám tuổi tự mình xác lập, thực hiện giao dịch dân sự, trừ giao dịch dân sự liên quan đến bất động sản, động sản phải đăng ký và giao dịch dân sự khác theo quy định của luật phải được người đại diện theo pháp luật đồng ý.

### Điều 138 Bộ luật Dân sự

`090010000000000010000009000000000000000013800000000000000000`

> Điều 9.1.LQ.138. Đại diện theo ủy quyền
>
> (Điều 138 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Cá nhân, pháp nhân có thể uỷ quyền cho cá nhân, pháp nhân khác xác lập, thực hiện giao dịch dân sự.
>
> 3. Người từ đủ mười lăm tuổi đến chưa đủ mười tám tuổi có thể là người đại diện theo uỷ quyền, trừ trường hợp pháp luật quy định giao dịch dân sự phải do người từ đủ mười tám tuổi trở lên xác lập, thực hiện.

(Bỏ khoản 2, về hộ gia đình, tổ hợp tác.)

### Điều 140 Bộ luật Dân sự

`090010000000000010000009000000000000000014000000000000000000`

> Điều 9.1.LQ.140. Thời hạn đại diện
>
> (Điều 140 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Thời hạn đại diện được xác định theo văn bản ủy quyền, theo quyết định của cơ quan có thẩm quyền, theo điều lệ của pháp nhân hoặc theo quy định của pháp luật.
>
> 2. Trường hợp không xác định được thời hạn đại diện theo quy định tại khoản 1 Điều này thì thời hạn đại diện được xác định như sau:
>
> a) Nếu quyền đại diện được xác định theo giao dịch dân sự cụ thể thì thời hạn đại diện được tính đến thời điểm chấm dứt giao dịch dân sự đó;
>
> b) Nếu quyền đại diện không được xác định với giao dịch dân sự cụ thể thì thời hạn đại diện là 01 năm, kể từ thời điểm phát sinh quyền đại diện.
>
> 3. Đại diện theo ủy quyền chấm dứt trong trường hợp sau đây:
>
> a) Theo thỏa thuận;
>
> b) Thời hạn ủy quyền đã hết;
>
> c) Công việc được uỷ quyền đã hoàn thành;
>
> d) Người được đại diện hoặc người đại diện đơn phương chấm dứt thực hiện việc ủy quyền;
>
> đ) Người được đại diện, người đại diện là cá nhân chết; người được đại diện, người đại diện là pháp nhân chấm dứt tồn tại;
>
> e) Người đại diện không còn đủ điều kiện quy định tại khoản 3 Điều 134 của Bộ luật này;
>
> g) Căn cứ khác làm cho việc đại diện không thể thực hiện được.
>
> 4. Đại diện theo pháp luật chấm dứt trong trường hợp sau đây:
>
> a) Người được đại diện là cá nhân đã thành niên hoặc năng lực hành vi dân sự đã được khôi phục;
>
> b) Người được đại diện là cá nhân chết;
>
> c) Người được đại diện là pháp nhân chấm dứt tồn tại;
>
> d) Căn cứ khác theo quy định của Bộ luật này hoặc luật khác có liên quan.

### Điều 141 Bộ luật Dân sự

`090010000000000010000009000000000000000014100000000000000000`

> Điều 9.1.LQ.141. Phạm vi đại diện
>
> (Điều 141 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Người đại diện chỉ được xác lập, thực hiện giao dịch dân sự trong phạm vi đại diện theo căn cứ sau đây:
>
> a) Quyết định của cơ quan có thẩm quyền;
>
> b) Điều lệ của pháp nhân;
>
> c) Nội dung ủy quyền;
>
> d) Quy định khác của pháp luật.
>
> 2. Trường hợp không xác định được cụ thể phạm vi đại diện theo quy định tại khoản 1 Điều này thì người đại diện theo pháp luật có quyền xác lập, thực hiện mọi giao dịch dân sự vì lợi ích của người được đại diện, trừ trường hợp pháp luật có quy định khác.
>
> 3. Một cá nhân, pháp nhân có thể đại diện cho nhiều cá nhân hoặc pháp nhân khác nhau nhưng không được nhân danh người được đại diện để xác lập, thực hiện giao dịch dân sự với chính mình hoặc với bên thứ ba mà mình cũng là người đại diện của người đó, trừ trường hợp pháp luật có quy định khác.
>
> 4. Người đại diện phải thông báo cho bên giao dịch biết về phạm vi đại diện của mình.

### Điều 562 Bộ luật Dân sự

`09001000000000003000001600000000000000000013000000000000000056200000000000000000`

> Điều 9.1.LQ.562. Hợp đồng uỷ quyền
>
> (Điều 562 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Hợp đồng uỷ quyền là sự thỏa thuận giữa các bên, theo đó bên được uỷ quyền có nghĩa vụ thực hiện công việc nhân danh bên uỷ quyền, bên uỷ quyền chỉ phải trả thù lao nếu có thoả thuận hoặc pháp luật có quy định.

### Điều 563 Bộ luật Dân sự

`09001000000000003000001600000000000000000013000000000000000056300000000000000000`

> Điều 9.1.LQ.563. Thời hạn ủy quyền
>
> (Điều 563 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Thời hạn ủy quyền do các bên thoả thuận hoặc do pháp luật quy định; nếu không có thoả thuận và pháp luật không có quy định thì hợp đồng ủy quyền có hiệu lực 01 năm, kể từ ngày xác lập việc ủy quyền.

### Điều 564 Bộ luật Dân sự

`09001000000000003000001600000000000000000013000000000000000056400000000000000000`

> Điều 9.1.LQ.564. Ủy quyền lại
>
> (Điều 564 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Bên được ủy quyền được ủy quyền lại cho người khác trong trường hợp sau đây:
>
> a) Có sự đồng ý của bên ủy quyền;
>
> b) Do sự kiện bất khả kháng nếu không áp dụng ủy quyền lại thì mục đích xác lập, thực hiện giao dịch dân sự vì lợi ích của người ủy quyền không thể thực hiện được.
>
> 2. Việc ủy quyền lại không được vượt quá phạm vi ủy quyền ban đầu.
>
> 3. Hình thức hợp đồng ủy quyền lại phải phù hợp với hình thức ủy quyền ban đầu.

### Điều 565 Bộ luật Dân sự

`09001000000000003000001600000000000000000013000000000000000056500000000000000000`

> Điều 9.1.LQ.565. Nghĩa vụ của bên được uỷ quyền
>
> (Điều 565 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Thực hiện công việc theo uỷ quyền và báo cho bên uỷ quyền về việc thực hiện công việc đó.
>
> 2. Báo cho người thứ ba trong quan hệ thực hiện uỷ quyền về thời hạn, phạm vi uỷ quyền và việc sửa đổi, bổ sung phạm vi uỷ quyền.
>
> 3. Bảo quản, giữ gìn tài liệu và phương tiện được giao để thực hiện việc uỷ quyền.
>
> 4. Giữ bí mật thông tin mà mình biết được trong khi thực hiện việc uỷ quyền.
>
> 5. Giao lại cho bên uỷ quyền tài sản đã nhận và những lợi ích thu được trong khi thực hiện việc uỷ quyền theo thoả thuận hoặc theo quy định của pháp luật.
>
> 6. Bồi thường thiệt hại do vi phạm nghĩa vụ quy định tại Điều này.

### Điều 567 Bộ luật Dân sự

`09001000000000003000001600000000000000000013000000000000000056700000000000000000`

> Điều 9.1.LQ.567. Nghĩa vụ của bên uỷ quyền
>
> (Điều 567 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Cung cấp thông tin, tài liệu và phương tiện cần thiết để bên được uỷ quyền thực hiện công việc.
>
> 2. Chịu trách nhiệm về cam kết do bên được uỷ quyền thực hiện trong phạm vi uỷ quyền.
>
> 3. Thanh toán chi phí hợp lý mà bên được uỷ quyền đã bỏ ra để thực hiện công việc được uỷ quyền; trả thù lao cho bên được uỷ quyền, nếu có thoả thuận về việc trả thù lao.

### Điều 568 Bộ luật Dân sự

`09001000000000003000001600000000000000000013000000000000000056800000000000000000`

> Điều 9.1.LQ.568. Quyền của bên uỷ quyền
>
> (Điều 568 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Yêu cầu bên được uỷ quyền thông báo đầy đủ về việc thực hiện công việc uỷ quyền.
>
> 2. Yêu cầu bên được uỷ quyền giao lại tài sản, lợi ích thu được từ việc thực hiện công việc uỷ quyền, trừ trường hợp có thoả thuận khác.
>
> 3. Được bồi thường thiệt hại, nếu bên được uỷ quyền vi phạm nghĩa vụ quy định tại Điều 565 của Bộ luật này.

### Điều 569 Bộ luật Dân sự

`09001000000000003000001600000000000000000013000000000000000056900000000000000000`

> Điều 9.1.LQ.569. Đơn phương chấm dứt thực hiện hợp đồng uỷ quyền
>
> (Điều 569 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Trường hợp uỷ quyền có thù lao, bên uỷ quyền có quyền đơn phương chấm dứt thực hiện hợp đồng bất cứ lúc nào, nhưng phải trả thù lao cho bên được uỷ quyền tương ứng với công việc mà bên được uỷ quyền đã thực hiện và bồi thường thiệt hại; nếu uỷ quyền không có thù lao thì bên uỷ quyền có thể chấm dứt thực hiện hợp đồng bất cứ lúc nào, nhưng phải báo trước cho bên được uỷ quyền một thời gian hợp lý.
>
> Bên uỷ quyền phải báo bằng văn bản cho người thứ ba biết về việc bên uỷ quyền chấm dứt thực hiện hợp đồng; nếu không báo thì hợp đồng với người thứ ba vẫn có hiệu lực, trừ trường hợp người thứ ba biết hoặc phải biết về việc hợp đồng uỷ quyền đã bị chấm dứt.
>
> 2. Trường hợp uỷ quyền không có thù lao, bên được uỷ quyền có quyền đơn phương chấm dứt thực hiện hợp đồng bất cứ lúc nào, nhưng phải báo trước cho bên uỷ quyền biết một thời gian hợp lý; nếu uỷ quyền có thù lao thì bên được uỷ quyền có quyền đơn phương chấm dứt thực hiện hợp đồng bất cứ lúc nào và phải bồi thường thiệt hại cho bên uỷ quyền, nếu có.

### Điều 14 Thông tư 01/2020/TT-BTP

`15001000000000002000000300000000000000000240000000000000000000802721100010001400`

> Điều 15.1.TT.2.14. Chứng thực chữ ký trên Giấy ủy quyền theo quy định tại khoản 4 Điều 24 Nghị định số 23/2015/NĐ-CP
>
> (Điều 14 Thông tư số 01/2020/TT-BTP, có hiệu lực thi hành kể từ ngày 20/04/2020)
>
> 1. Việc ủy quyền theo quy định tại điểm d khoản 4 Điều 24 Nghị định số 23/2015/NĐ-CP thỏa mãn đầy đủ các điều kiện như không có thù lao, không có nghĩa vụ bồi thường của bên được ủy quyền và không liên quan đến việc chuyển quyền sở hữu tài sản, quyền sử dụng bất động sản thì được thực hiện dưới hình thức chứng thực chữ ký trên giấy ủy quyền.
>
> 2. Phù hợp với quy định tại khoản 1 Điều này, việc chứng thực chữ ký trên giấy ủy quyền được thực hiện trong các trường hợp sau đây:
>
> a) Ủy quyền về việc nộp hộ, nhận hộ hồ sơ, giấy tờ, trừ trường hợp pháp luật quy định không được ủy quyền;
>
> b) Ủy quyền nhận hộ lương hưu, bưu phẩm, trợ cấp, phụ cấp;
>
> c) Ủy quyền nhờ trông nom nhà cửa;
>
> d) Ủy quyền của thành viên hộ gia đình để vay vốn tại Ngân hàng chính sách xã hội.
>
> 3. Đối với việc ủy quyền không thuộc một trong các trường hợp quy định tại khoản 2 Điều này thì không được yêu cầu chứng thực chữ ký trên giấy ủy quyền; người yêu cầu chứng thực phải thực hiện các thủ tục theo quy định về chứng thực hợp đồng, giao dịch.

### Nghị định 23/2015/NĐ-CP (trích)

`150010000000000020000003000000000000000002400000000000000000`, Điều 24 khoản 4 điểm d:

> d) Chứng thực chữ ký trong Giấy ủy quyền đối với trường hợp ủy quyền không có thù lao, không có nghĩa vụ bồi thường của bên được ủy quyền và không liên quan đến việc chuyển quyền sở hữu tài sản, quyền sử dụng bất động sản.
