# Bảng đối chiếu: giấy bán xe

Mẫu: `services/drafting/types/ban_xe.yaml`, phiên bản 1, mức `thu_nghiem`. AI đối chiếu ngày 26/12/2026.

**Mẫu này do chủ dự án duyệt để thử nghiệm ngày 26/12/2026. Chưa có người có chuyên môn luật duyệt.** Đổi nội dung mẫu thì phải duyệt lại
(`tests/test_drafting_da_duyet.py`).

**Phạm vi:** hai cá nhân mua bán xe máy hoặc ô tô, bên bán một mình đứng tên trên đăng ký xe, trả bằng tiền Việt Nam. Xe của công ty, xe mua lại chưa sang
tên, xe nhiều người cùng đứng tên, xe đang thế chấp, cầm cố hoặc tranh chấp: thẻ không tạo văn bản, chỉ chỗ để hỏi.

**Nguồn, mở ngày 26/12/2026:**
- Bộ luật Dân sự 91/2015/QH13 (BLDS), Bộ luật Tố tụng dân sự 92/2015/QH13 (BLTTDS), Luật Hôn nhân và gia đình 52/2014/QH13 (LHNGĐ): kho Pháp Điển trong repo.
  Điều 26, 35 LHNGĐ đã so với [bản hợp nhất 121/VBHN-VPQH](https://congbaocdn.chinhphu.vn/CongBaoCP/VanBan/2025/8/46059/58694-1-20251299-1300121-vbhn-vpqh.pdf) (Công báo 11/9/2025): không đổi.
- Luật Trật tự, an toàn giao thông đường bộ 36/2024/QH15 (LTTATGT): [bản hợp nhất 55/VBHN-VPQH](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/3/55-vbhn-vpqh.pdf), đã gộp Luật 118/2025/QH15.
- Thông tư 79/2024/TT-BCA (TT 79): Cổng Pháp luật quốc gia. Điều 6, 12, 16, 17, 30 đã so từng chữ với [bản hợp nhất 41/VBHN-BCA](https://xaydungchinhsach.chinhphu.vn/van-ban-hop-nhat-thong-tu-quy-dinh-ve-cap-thu-hoi-chung-nhan-dang-ky-xe-bien-so-xe-co-gioi-xe-may-chuyen-dung-119251114070809667.htm):
  chỉ Điều 17 bỏ hai chữ "công ích". Hai thông tư sửa sau đó,
  [37/2026](https://vanban.bocongan.gov.vn/co-so-du-lieu-van-ban/thong-tu-sua-doi-bo-sung-mot-so-dieu-cua-cac-thong-tu-quy-dinh-ve-dang-ky-kiem-dinh-phuong-tien-1778226403) và [62/2026](https://vanban.bocongan.gov.vn/co-so-du-lieu-van-ban/thong-tu-quy-dinh-ve-phan-cap-cat-giam-don-gian-hoa-thu-tuc-hanh-chinh-thuoc-pham-vi-quan-ly-cua-bo-cong-an-1780647572), không sửa Điều 6 và Điều 12; 37/2026 sửa điểm c khoản 2 Điều 16, chép ở cuối bảng này.

"Điều N" không ghi tên văn bản là của BLDS.

**Cột "Loại":** *Theo luật*: chép ý của điều luật. *Thoả thuận*: luật để hai bên tự định (Điều 398 BLDS), câu trong mẫu chỉ là thoả thuận thông thường.
*Chưa có căn cứ*: chưa tìm được điều luật nào nói tới, hoặc chưa đọc được nguyên văn.

| Khoản | Nội dung | Căn cứ | Loại |
|---|---|---|---|
| 1a, 1b | Loại xe, nhãn hiệu, biển số, số khung, số máy | Điều 430, Điều 431, Điều 398 khoản 2 | Thoả thuận |
| 1c, 1c_trong | Hư hỏng, tai nạn đã biết; không ghi thì cam kết không biết | Điều 443, Điều 445 khoản 3 | Suy từ luật: bên mua đã biết khuyết tật thì bên bán không chịu trách nhiệm về khuyết tật đó |
| 1d, 1d_trong | Giấy tờ, đồ kèm theo, không gồm đăng ký xe | Điều 443 | Thoả thuận |
| 2a | Đứng tên trên đăng ký, xe hợp pháp, không tranh chấp, không thế chấp | Điều 431 khoản 2, Điều 444; TT 79 Điều 6 khoản 1 | Có quyền bán, không tranh chấp: theo luật. Phần còn lại: thoả thuận |
| 2b_rieng | Cam kết xe là của riêng | LHNGĐ Điều 33 khoản 1, khoản 3 | Thoả thuận. Cam kết này không thay được chứng cứ: không chứng minh được là của riêng thì coi là của chung |
| 2b_chung, 8d | Vợ hoặc chồng của bên bán đồng ý và cùng ký | LHNGĐ Điều 35 khoản 2, Điều 26 khoản 2 | Suy từ luật, xem mục "Xe là tài sản chung vợ chồng" |
| 2c | Người khác có quyền với xe thì bên mua được huỷ, đòi bồi thường | Điều 444 khoản 2 | Theo luật |
| 3a | Giá | Điều 433 khoản 1 | Thoả thuận |
| 3b_khi_nhan | Trả đủ khi nhận xe | Điều 434 khoản 3 | Theo luật khi không thoả thuận khác |
| 3b_khi_ky, 3b_giu_lai | Trả khi ký; hoặc giữ lại một phần tới khi có chứng nhận thu hồi | Điều 434 khoản 1, Điều 433 khoản 1 | Thoả thuận |
| 3c, 3c_ck | Giấy nhận tiền, số tài khoản | Điều 433 khoản 1 (phương thức thanh toán) | Thoả thuận; giá trị của chứng từ chuyển khoản: chưa có căn cứ riêng |
| 3d | Trả chậm chịu lãi theo khoản 2 Điều 468 | Điều 440 khoản 3, Điều 357, Điều 468 khoản 2 | Theo luật |
| 4a, 4b | Ngày, nơi giao | Điều 434 khoản 1, Điều 435, Điều 277 khoản 2 | Thoả thuận |
| 4c | Kiểm xe, so số khung, số máy; không đúng thì không nhận hoặc yêu cầu khắc phục | Điều 437 | Thoả thuận, theo ý của luật |
| 4d | Rủi ro chuyển sang bên mua khi nhận xe | Điều 441 | Thoả thuận. Tài sản phải đăng ký quyền sở hữu thì khoản 2 đặt mốc là lúc xong đăng ký, "trừ trường hợp có thoả thuận khác" |
| 4đ | Vi phạm giao thông, thiệt hại chia theo lúc giao xe | | Thoả thuận, chỉ có giá trị giữa hai bên. Với cơ quan nhà nước, người đứng tên vẫn chịu trách nhiệm của chủ xe tới khi thu hồi xong (TT 79 Điều 6 khoản 7) |
| 5a_nop_ca_hai | Bên bán giữ lại đăng ký và biển số, nộp khi thu hồi | TT 79 Điều 6 khoản 5 điểm a; LTTATGT Điều 39 khoản 6 điểm a | Theo luật |
| 5a_ban_kem | Biển trúng đấu giá bán kèm xe: chỉ nộp đăng ký | LTTATGT Điều 38 khoản 1 điểm c, Điều 39 khoản 6 điểm a; TT 79 Điều 6 khoản 5 điểm a | Theo luật |
| 5b | Bên bán làm thủ tục thu hồi trong 30 ngày kể từ ngày làm giấy | TT 79 Điều 6 khoản 5 điểm b | Theo luật. Giao chứng nhận thu hồi cho bên mua: suy từ Điều 16 khoản 2 điểm đ, hồ sơ sang tên cần giấy này |
| 5c | Bản chà số khung, số máy; bên mua làm thủ tục sang tên | TT 79 Điều 16 khoản 1 điểm c, Điều 6 khoản 5 điểm c, Điều 17 | Trình tự: theo luật. "Ngay sau khi nhận": thoả thuận, chưa thấy hạn riêng cho bên mua |
| 5d | Xin đăng ký xe tạm thời khi thu hồi | TT 79 Điều 17 khoản 1 điểm b | Theo luật là được cấp khi chủ xe có nhu cầu; bên bán phải xin giúp: thoả thuận |
| 5đ | Ai trả lệ phí, phí công chứng | Điều 442 | Thoả thuận. Không thoả thuận và không có quy định thì bên bán chịu (khoản 4), nên thẻ bắt chọn |
| 5e | Không làm thủ tục, gây thiệt hại thì bồi thường | | Thoả thuận |
| 6a | Cho biết thông tin, cách dùng | Điều 443 | Theo luật |
| 6b | Khuyết tật phát hiện sau khi mua | Điều 445 khoản 1, khoản 3 | Theo luật |
| 6c | Vi phạm nghiêm trọng thì được huỷ, trả lại những gì đã nhận | Điều 423, Điều 427 | Theo luật |
| 6d | Thoả thuận khác | Điều 398 | Thoả thuận |
| 7a, 7a_trong_1, 7a_trong_2 | Cách gửi thông báo | | Thoả thuận |
| 7b | Thương lượng, rồi Toà án | Điều 398 khoản 2 điểm g; BLTTDS Điều 26 khoản 3 | Thoả thuận; quyền ra Toà: theo luật |
| 8a | Có hiệu lực khi bên sau cùng ký, trừ khi luật quy định khác | Điều 400 khoản 4, Điều 401 khoản 1 | Theo luật |
| 8b, 8c | Sửa đổi bằng văn bản; 03 bản | Điều 421 khoản 3 | Sửa đổi: theo luật. Số bản: thoả thuận, thêm một bản để làm thủ tục |

**Trên thẻ**
- Công chứng, chứng thực: thẻ và lời nhắc cạnh nút tải chỉ nói quy định không nói rõ, nên làm, và hỏi trước nơi đăng ký xe. Ngày ký không điền sẵn, vì có thể
  phải ký trước mặt người chứng thực.
- Các trường hợp không tạo văn bản nằm ở hai ô chọn, và xét thêm chữ gõ ở bốn ô: mô tả xe, hư hỏng, giấy tờ kèm theo, thoả thuận khác. Đây là danh sách từ khoá, không
  bắt được mọi cách viết.
- Bộ rà soát chưa có loại này, nên không có nút [Rà soát bản này].

## Xe là tài sản chung vợ chồng

Luật nói (LHNGĐ):
- Điều 35 khoản 2: định đoạt tài sản chung phải có **thoả thuận bằng văn bản của vợ chồng** khi đó là động sản phải đăng ký quyền sở hữu, hoặc là nguồn thu nhập chủ yếu
  của gia đình.
- Điều 26 khoản 2: chỉ một người đứng tên mà tự bán trái quy định về đại diện thì giao dịch **vô hiệu**, trừ khi người mua ngay tình được pháp luật bảo vệ.
- Điều 33: tài sản tạo ra trong thời kỳ hôn nhân là của chung; có tranh chấp mà không chứng minh được là của riêng thì coi là của chung.
- Nghị định 126/2014/NĐ-CP Điều 13 khoản 2 (kho Pháp Điển): người kia có quyền yêu cầu Toà án tuyên giao dịch vô hiệu.

**Chủ dự án đã quyết: người còn lại cùng ký**, không chỉ nhắc. Chọn "của chung vợ chồng" thì khoản cuối của Điều 8 có câu đồng ý kèm chỗ để người đó tự ghi tên, số
căn cước và ký tay; thẻ không hỏi thông tin của người này. Cùng ký là đã có văn bản mà Điều 35 đòi; chỉ nhắc thì bên mua chịu rủi ro giao dịch vô hiệu.

Nơi đăng ký xe cũng xét tới hôn nhân: điểm c khoản 2 Điều 16 TT 79 (sửa năm 2026) chỉ cho dùng dữ liệu điện tử thay giấy chuyển quyền khi "dữ liệu về tình trạng hôn nhân của chủ xe"
đã có trên Cơ sở dữ liệu quốc gia về dân cư.

Chỗ chưa chắc: chưa thấy văn bản nào nói thẳng đăng ký xe là "đăng ký quyền sở hữu". Mẫu chọn cách an toàn hơn là coi như có.

## Chủ dự án đã quyết (26/12/2026)

Các quyết định về nội dung, chốt trước khi duyệt mẫu.

1. Xe chung vợ chồng: vợ hoặc chồng của bên bán cùng ký. Giữ.
2. Nhiều người cùng đứng tên trên đăng ký xe, kể cả hai vợ chồng: không tạo văn bản. Giữ.
3. 4d: rủi ro chuyển sang bên mua khi nhận xe, khác mốc của Điều 441 khoản 2. Giữ.
4. Số khung, số máy là ô bắt buộc. Giữ.

## Chưa xác minh được

- **Giấy bán xe của cá nhân có buộc công chứng hoặc chứng thực để sang tên không.** TT 79 Điều 12 khoản 2 chỉ ghi "văn bản chuyển nhượng … theo quy định của pháp luật".
  [Hỏi đáp của Bộ Công an](https://bocongan.gov.vn/chinh-sach-phap-luat/chi-tiet-cau-hoi/64e17db8-6cba-4dae-9503-3225401a03dd) được hỏi thẳng câu này nhưng không trả lời. Bản hợp nhất
  20/VBHN-BCA chưa tìm thấy ở nguồn chính thức. Mẫu không khẳng định bên nào.
- Làm giấy bán xe điện tử trên Cổng dịch vụ công (điểm c khoản 2 Điều 16 TT 79, sửa năm 2026): chưa tra cách làm, thẻ chưa nhắc tới.
- Đăng ký xe có phải là đăng ký quyền sở hữu không, nên mẫu **không ghi** lúc nào quyền sở hữu xe chuyển sang bên mua (Điều 161).
- Người mua lại xe kèm biển trúng đấu giá có được bán tiếp kèm biển đó không: Chính phủ quy định chi tiết, chưa đọc được nghị định. Thẻ nhắc hỏi nơi đăng ký xe.
- Mức phạt khi quá 30 ngày; mức và cách nộp lệ phí trước bạ, thuế: chưa đọc, thẻ không ghi con số.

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

### Điều 26 Luật Hôn nhân và gia đình

`080040000000000030000002000000000000000002600000000000000000`

> Điều 8.4.LQ.26. Đại diện giữa vợ và chồng trong trường hợp giấy chứng nhận quyền sở hữu, giấy chứng nhận quyền sử dụng đối với tài sản chung nhưng chỉ ghi tên vợ hoặc chồng
>
> (Điều 26 Luật số 52/2014/QH13, có hiệu lực thi hành kể từ ngày 01/01/2015)
>
> 1. Việc đại diện giữa vợ và chồng trong việc xác lập, thực hiện và chấm dứt giao dịch liên quan đến tài sản chung có giấy chứng nhận quyền sở hữu, giấy chứng nhận quyền sử dụng tài sản chỉ ghi tên vợ hoặc chồng được thực hiện theo quy định tại Điều 24 và Điều 25 của Luật này.
>
> 2. Trong trường hợp vợ hoặc chồng có tên trên giấy chứng nhận quyền sở hữu, giấy chứng nhận quyền sử dụng tài sản tự mình xác lập, thực hiện và chấm dứt giao dịch với người thứ ba trái với quy định về đại diện giữa vợ và chồng của Luật này thì giao dịch đó vô hiệu, trừ trường hợp theo quy định của pháp luật mà người thứ ba ngay tình được bảo vệ quyền lợi.

### Điều 33 Luật Hôn nhân và gia đình

`080040000000000030000003000000000000000003300000000000000000`

> Điều 8.4.LQ.33. Tài sản chung của vợ chồng
>
> (Điều 33 Luật số 52/2014/QH13, có hiệu lực thi hành kể từ ngày 01/01/2015)
>
> 1. Tài sản chung của vợ chồng gồm tài sản do vợ, chồng tạo ra, thu nhập do lao động, hoạt động sản xuất, kinh doanh, hoa lợi, lợi tức phát sinh từ tài sản riêng và thu nhập hợp pháp khác trong thời kỳ hôn nhân, trừ trường hợp được quy định tại khoản 1 Điều 40 của Luật này; tài sản mà vợ chồng được thừa kế chung hoặc được tặng cho chung và tài sản khác mà vợ chồng thỏa thuận là tài sản chung.
>
> Quyền sử dụng đất mà vợ, chồng có được sau khi kết hôn là tài sản chung của vợ chồng, trừ trường hợp vợ hoặc chồng được thừa kế riêng, được tặng cho riêng hoặc có được thông qua giao dịch bằng tài sản riêng.
>
> 2. Tài sản chung của vợ chồng thuộc sở hữu chung hợp nhất, được dùng để bảo đảm nhu cầu của gia đình, thực hiện nghĩa vụ chung của vợ chồng.
>
> 3. Trong trường hợp không có căn cứ để chứng minh tài sản mà vợ, chồng đang có tranh chấp là tài sản riêng của mỗi bên thì tài sản đó được coi là tài sản chung.

### Điều 35 Luật Hôn nhân và gia đình

`080040000000000030000003000000000000000003500000000000000000`

> Điều 8.4.LQ.35. Chiếm hữu, sử dụng, định đoạt tài sản chung
>
> (Điều 35 Luật số 52/2014/QH13, có hiệu lực thi hành kể từ ngày 01/01/2015)
>
> 1. Việc chiếm hữu, sử dụng, định đoạt tài sản chung do vợ chồng thỏa thuận.
>
> 2. Việc định đoạt tài sản chung phải có sự thỏa thuận bằng văn bản của vợ chồng trong những trường hợp sau đây:
>
> a) Bất động sản;
>
> b) Động sản mà theo quy định của pháp luật phải đăng ký quyền sở hữu;
>
> c) Tài sản đang là nguồn tạo ra thu nhập chủ yếu của gia đình.

### Điều 38 Luật Trật tự, an toàn giao thông đường bộ (bản hợp nhất 55/VBHN-VPQH)

`VB:36/2024/QH15:D38`

> Điều 38. Quyền và nghĩa vụ của người trúng đấu giá biển số xe
>
> 1. Người trúng đấu giá biển số xe có quyền sau đây:
>
> a) Được cấp quyết định xác nhận biển số xe trúng đấu giá sau khi nộp đủ số tiền trúng đấu giá;
>
> b) Được đăng ký biển số xe trúng đấu giá gắn với phương tiện thuộc sở hữu của mình tại cơ quan Công an nơi quản lý biển số xe trúng đấu giá hoặc nơi thường trú, tạm trú của cá nhân, trụ sở của tổ chức trúng đấu giá;
>
> c) Được chuyển nhượng, trao đổi, tặng cho, để thừa kế xe gắn với biển số xe trúng đấu giá;
>
> d) Trong thời hạn 30 ngày kể từ ngày có thông báo kết quả trúng đấu giá mà chưa được cấp quyết định xác nhận biển số xe trúng đấu giá, nếu người trúng đấu giá chết thì kết quả trúng đấu giá sẽ bị hủy, người thừa kế theo quy định của pháp luật về thừa kế được nhận đủ số tiền trúng đấu giá mà người trúng đấu giá đã nộp;
>
> đ) Trong thời hạn 12 tháng kể từ ngày được cấp quyết định xác nhận biển số xe trúng đấu giá, nếu người trúng đấu giá chết nhưng chưa thực hiện thủ tục đăng ký xe để gắn biển số xe trúng đấu giá thì kết quả trúng đấu giá sẽ bị hủy, người thừa kế theo quy định của pháp luật về thừa kế được nhận đủ số tiền trúng đấu giá mà người trúng đấu giá đã nộp.
>
> 2. Người trúng đấu giá biển số xe có nghĩa vụ sau đây:
>
> a) Nộp đủ số tiền trúng đấu giá trong thời hạn 30 ngày kể từ ngày có thông báo kết quả trúng đấu giá; tiền trúng đấu giá không bao gồm lệ phí đăng ký, cấp biển số xe. Sau thời hạn quy định, người trúng đấu giá biển số xe không nộp hoặc nộp không đủ tiền trúng đấu giá thì biển số xe trúng đấu giá được đấu giá lại hoặc chuyển vào hệ thống đăng ký, quản lý xe và người trúng đấu giá không được hoàn trả số tiền đặt trước, số tiền đã nộp, không được tham gia đấu giá biển số xe trong thời hạn 12 tháng kể từ ngày có thông báo kết quả trúng đấu giá;
>
> b) Thực hiện thủ tục đăng ký xe để gắn biển số xe trúng đấu giá trong thời hạn 12 tháng kể từ ngày được cấp quyết định xác nhận biển số xe trúng đấu giá; trường hợp sự kiện bất khả kháng hoặc trở ngại khách quan thì thời hạn này được kéo dài thêm nhưng tối đa không quá 06 tháng. Sau thời hạn quy định, người trúng đấu giá biển số xe không thực hiện thủ tục đăng ký xe để gắn biển số xe trúng đấu giá thì biển số xe trúng đấu giá được đấu giá lại hoặc chuyển vào hệ thống đăng ký, quản lý xe và người trúng đấu giá không được hoàn trả số tiền trúng đấu giá đã nộp;
>
> c) Không được chuyển nhượng, trao đổi, tặng cho, để thừa kế biển số xe trúng đấu giá, trừ trường hợp quy định tại điểm c khoản 1 Điều này.
>
> 3. Chính phủ quy định chi tiết Điều này.

### Điều 39 Luật Trật tự, an toàn giao thông đường bộ (bản hợp nhất 55/VBHN-VPQH)

`VB:36/2024/QH15:D39`

> Điều 39. Cấp, thu hồi chứng nhận đăng ký xe và biển số xe cơ giới, xe máy chuyên dùng tham gia giao thông đường bộ
>
> 1. Việc cấp mới chứng nhận đăng ký xe và biển số xe cơ giới, xe máy chuyên dùng phải bảo đảm các điều kiện sau đây:
>
> a) Chứng nhận nguồn gốc xe;
>
> b) Chứng nhận quyền sở hữu hợp pháp;
>
> c) Chứng từ hoàn thành nghĩa vụ tài chính.
>
> 2. Việc cấp chứng nhận đăng ký xe cơ giới, xe máy chuyên dùng trong trường hợp thay đổi chủ xe phải bảo đảm các điều kiện sau đây:
>
> a) Chứng nhận thu hồi đăng ký xe, biển số xe; chứng nhận thu hồi đăng ký xe đối với trường hợp chuyển nhượng, trao đổi, tặng cho, để thừa kế xe gắn với biển số xe trúng đấu giá;
>
> b) Các điều kiện quy định tại điểm b và điểm c khoản 1 Điều này.
>
> 3. Đổi chứng nhận đăng ký xe, biển số xe cơ giới, xe máy chuyên dùng trong các trường hợp sau đây:
>
> a) Chứng nhận đăng ký xe, biển số xe bị mờ, hỏng;
>
> b) Cải tạo, thay đổi màu sơn; thay đổi tên, số định danh của tổ chức, cá nhân hoặc thay đổi mục đích sử dụng;
>
> c) Khi chủ xe thay đổi địa chỉ và có nhu cầu đổi chứng nhận đăng ký xe;
>
> d) Chứng nhận đăng ký xe, biển số xe hết thời hạn sử dụng;
>
> đ) Cơ quan đăng ký xe thay đổi cấu trúc biểu mẫu chứng nhận đăng ký xe, biển số xe.
>
> 4. Cấp lại chứng nhận đăng ký xe, biển số xe cơ giới, xe máy chuyên dùng trong trường hợp chứng nhận đăng ký xe, biển số xe bị mất.
>
> 5. Xe cơ giới, xe máy chuyên dùng được cấp biển số xe và đăng ký tạm thời trong các trường hợp sau đây:
>
> a) Đã có chứng nhận chất lượng an toàn kỹ thuật và bảo vệ môi trường, phiếu kiểm tra chất lượng xuất xưởng xe cơ giới, xe máy chuyên dùng để di chuyển từ nhà máy đến kho, cảng hoặc từ kho, cảng, nhà máy, đại lý bán xe đến nơi đăng ký xe hoặc về các đại lý, kho lưu trữ khác;
>
> b) Xe làm thủ tục thu hồi để tái xuất hoặc chuyển quyền sở hữu; xe phục vụ các sự kiện do Đảng, Nhà nước tổ chức; xe đăng ký ở nước ngoài được cơ quan thẩm quyền cho phép bao gồm cả xe có tay lái bên phải (tay lái nghịch) vào Việt Nam quá cảnh, tạm nhập, tái xuất có thời hạn để tham dự hội nghị, hội chợ, triển lãm, thể dục, thể thao, du lịch; trừ trường hợp xe không phải cấp biển số xe tạm thời theo điều ước quốc tế mà nước Cộng hòa xã hội chủ nghĩa Việt Nam là thành viên và trường hợp quy định tại Điều 55 của Luật này;
>
> c) Xe chạy thử nghiệm thuộc đối tượng nghiên cứu phát triển có nhu cầu tham gia giao thông đường bộ đáp ứng quy định tại điểm h khoản 5 Điều 42 của Luật này.
>
> 6. Các trường hợp thu hồi chứng nhận đăng ký xe, biển số xe cơ giới, xe máy chuyên dùng bao gồm:
>
> a) Chuyển quyền sở hữu xe; trường hợp chuyển nhượng, trao đổi, tặng cho, để thừa kế xe gắn với biển số xe trúng đấu giá thì chỉ thu hồi chứng nhận đăng ký xe;
>
> b) Xe nhập khẩu được miễn thuế hoặc xe tạm nhập của cơ quan, tổ chức, cá nhân nước ngoài mà tái xuất, chuyển quyền sở hữu hoặc tiêu hủy; xe hết thời hạn đăng ký tại các khu kinh tế - thương mại đặc biệt, khu kinh tế cửa khẩu quốc tế;
>
> c) Xe đã đăng ký nhưng phát hiện hồ sơ xe bị làm giả hoặc có kết luận của cơ quan có thẩm quyền về việc thay đổi trái phép số khung, số máy; xe tháo máy để đăng ký sử dụng cho xe khác;
>
> d) Xe cơ giới hết niên hạn sử dụng, hư hỏng không sử dụng được;
>
> đ) Xe bị thải bỏ, bị mất không tìm được và chủ xe đề nghị thu hồi chứng nhận đăng ký xe, biển số xe;
>
> e) Việc cấp đăng ký, cấp biển số xe không đúng quy định của pháp luật.
>
> 7. Bộ trưởng Bộ Công an quy định trình tự, thủ tục cấp, thu hồi chứng nhận đăng ký xe, biển số xe cơ giới, xe máy chuyên dùng tham gia giao thông đường bộ, trừ trường hợp quy định tại khoản 8 Điều này.
>
> 8. Bộ trưởng Bộ Quốc phòng quy định trình tự, thủ tục cấp, thu hồi chứng nhận đăng ký xe, biển số xe cơ giới, xe máy chuyên dùng tham gia giao thông đường bộ do Bộ Quốc phòng quản lý.

### Điều 6 Thông tư 79/2024/TT-BCA

`VB:79/2024/TT-BCA:D6`

> Điều 6. Trách nhiệm của chủ xe
>
> 1. Chấp hành các quy định của pháp luật về đăng ký xe; kê khai trung thực, đầy đủ, chính xác thông tin quy định về đăng ký xe; chịu trách nhiệm trước pháp luật về tính hợp pháp của xe và hồ sơ xe; chủ xe có tài khoản ngân hàng khi nộp, nhận hoàn trả trực tuyến lệ phí đăng ký xe.
>
> 2. Đưa xe đến cơ quan đăng ký xe để kiểm tra khi làm thủ tục cấp mới chứng nhận đăng ký xe, biển số xe (trừ trường hợp đăng ký xe trực tuyến toàn trình), cấp chứng nhận đăng ký xe khi thay đổi chủ xe, đổi chứng nhận đăng ký xe khi cải tạo, thay đổi màu sơn.
>
> 3. Trường hợp làm thủ tục cấp mới chứng nhận đăng ký xe, biển số xe của công dân Việt Nam cho xe sản xuất, lắp ráp và xe nhập khẩu bằng dịch vụ công trực tuyến toàn trình, chủ xe sử dụng tài khoản định danh điện tử mức độ 2 kê khai, nộp hồ sơ qua cổng dịch vụ công hoặc Ứng dụng định danh quốc gia, không phải đưa xe đến để kiểm tra, khi nhận kết quả phải nộp phiếu kiểm tra chất lượng xuất xưởng có dán bản chà số máy, số khung của xe được đóng dấu giáp lai của cơ sở sản xuất xe (đối với xe sản xuất lắp ráp) hoặc giấy chứng nhận chất lượng an toàn kỹ thuật và bảo vệ môi trường xe nhập khẩu hoặc thông báo miễn kiểm tra chất lượng an toàn kỹ thuật và bảo vệ môi trường xe nhập khẩu có dán bản chà số máy, số khung của xe được đóng dấu giáp lai của đơn vị nhập khẩu xe (đối với xe nhập khẩu) cho cơ quan đăng ký xe.
>
> Trường hợp không có bản giấy thì nộp bản in từ hệ thống cơ sở dữ liệu điện tử phiếu kiểm tra chất lượng xuất xưởng có dán bản chà số máy, số khung xe đóng dấu giáp lai của cơ sở sản xuất xe (đối với xe sản xuất lắp ráp) hoặc chứng nhận chất lượng an toàn kỹ thuật và bảo vệ môi trường đối với xe nhập khẩu hoặc thông báo miễn kiểm tra chất lượng an toàn kỹ thuật và bảo vệ môi trường đối với xe nhập khẩu có dán bản chà số máy, số khung xe đóng dấu giáp lai của đơn vị nhập khẩu xe (đối với xe nhập khẩu).
>
> 4. Trong thời hạn 30 ngày, kể từ ngày được cơ quan có thẩm quyền cấp giấy chứng nhận về an toàn kỹ thuật và bảo vệ môi trường xe cơ giới cải tạo hoặc thay đổi thông tin về tên chủ xe, số định danh của chủ xe hoặc khi hết thời hạn chứng nhận đăng ký xe, chủ xe phải đến cơ quan đăng ký xe để làm thủ tục đổi hoặc thu hồi chứng nhận đăng ký xe, biển số xe (sau đây viết gọn là thủ tục thu hồi) theo quy định
>
> 5. Khi chuyển nhượng, trao đổi, tặng cho, để thừa kế xe (sau đây viết gọn là chuyển quyền sở hữu xe):
>
> a) Chủ xe phải giữ lại chứng nhận đăng ký xe, biển số xe (không giao cho tổ chức, cá nhân nhận chuyển quyền sở hữu xe) và nộp cho cơ quan đăng ký xe khi làm thủ tục thu hồi; trường hợp chuyển quyền sở hữu xe kèm theo biển số xe trúng đấu giá thì chủ xe nộp chứng nhận đăng ký xe cho cơ quan đăng ký xe khi làm thủ tục thu hồi;
>
> b) Trong thời hạn 30 ngày, kể từ ngày làm giấy tờ chuyển quyền sở hữu xe, chủ xe đứng tên trong chứng nhận đăng ký xe phải làm thủ tục thu hồi; trường hợp quá thời hạn trên mà chủ xe không làm thủ tục thu hồi hoặc giao chứng nhận đăng ký xe, biển số xe cho tổ chức, cá nhân nhận chuyển quyền sở hữu xe làm thủ tục thu hồi thì trước khi giải quyết người có thẩm quyền thực hiện thủ tục xử phạt vi phạm hành chính theo quy định; trường hợp chủ xe không đến làm thủ tục thu hồi thì người có thẩm quyền lập biên bản vi phạm hành chính đối với chủ xe và tiến hành xử phạt theo quy định của pháp luật, tổ chức, cá nhân nhận chuyển quyền sở hữu được ký vào biên bản vi phạm hành chính với tư cách là người chứng kiến và ký vào các giấy tờ có liên quan đến thủ tục thu hồi;
>
> c) Sau khi cơ quan đăng ký xe làm thủ tục thu hồi, tổ chức, cá nhân nhận chuyển quyền sở hữu làm thủ tục cấp chứng nhận đăng ký xe, biển số xe theo quy định.
>
> 6. Trong thời hạn 07 ngày làm việc, kể từ ngày xe hết niên hạn sử dụng, xe hư hỏng không sử dụng được, xe bị thải bỏ, chủ xe phải khai báo trên cổng dịch vụ công hoặc kê khai trực tiếp tại cơ quan đăng ký xe và nộp chứng nhận đăng ký xe, biển số xe cho cơ quan đăng ký xe hoặc Công an cấp xã (không phụ thuộc trụ sở, nơi cư trú của chủ xe) để làm thủ tục thu hồi.
>
> 7. Tổ chức, cá nhân đứng tên trong giấy chứng nhận đăng ký xe tiếp tục chịu trách nhiệm của chủ xe khi chưa thực hiện thu hồi chứng nhận đăng ký xe, biển số xe đối với trường hợp phải thu hồi theo quy định.

### Điều 12 Thông tư 79/2024/TT-BCA

`VB:79/2024/TT-BCA:D12`

> Điều 12. Chứng nhận quyền sở hữu hợp pháp
>
> Chứng nhận quyền sở hữu hợp pháp là chứng từ chuyển quyền sở hữu xe, gồm một trong các chứng từ sau đây:
>
> 1. Dữ liệu hóa đơn điện tử được hệ thống đăng ký, quản lý xe tiếp nhận từ cổng dịch vụ công hoặc cơ sở dữ liệu của cơ quan quản lý thuế. Trường hợp xe chưa có dữ liệu hoá đơn điện tử thì phải có hóa đơn giấy hoặc hóa đơn được chuyển đổi từ hóa đơn điện tử sang hóa đơn giấy theo quy định của pháp luật.
>
> 2. Quyết định của cơ quan có thẩm quyền hoặc văn bản chuyển nhượng, trao đổi, tặng cho, để thừa kế xe, chứng từ tài chính của xe theo quy định của pháp luật.
>
> 3. Đối với xe của cơ quan Công an thanh lý: Quyết định thanh lý xe của cấp có thẩm quyền và hóa đơn theo quy định.
>
> 4. Đối với xe của cơ quan Quân đội thanh lý: Văn bản xác nhận xe đã được loại khỏi trang bị quân sự của Cục Xe - Máy, Bộ Quốc phòng và hóa đơn theo quy định.

### Điều 16 Thông tư 79/2024/TT-BCA

`VB:79/2024/TT-BCA:D16`

> Điều 16. Hồ sơ đăng ký sang tên xe
>
> 1. Hồ sơ thu hồi
>
> a) Giấy khai thu hồi chứng nhận đăng ký xe, biển số xe;
>
> b) Giấy tờ của chủ xe theo quy định tại Điều 10 Thông tư này;
>
> c) 02 bản chà số máy, số khung của xe;
>
> d) Bản sao chứng từ chuyển quyền sở hữu xe theo quy định;
>
> đ) Chứng nhận đăng ký xe, biển số xe; trường hợp mất chứng nhận đăng ký xe hoặc mất biển số xe thì phải ghi rõ lý do trong giấy khai thu hồi chứng nhận đăng ký xe, biển số xe.
>
> Trong thời gian chờ nhận kết quả thu hồi, chủ xe được giữ lại biển số xe để sử dụng và phải nộp lại khi nhận chứng nhận thu hồi; trường hợp chủ xe không nộp lại biển số xe thì cơ quan đăng ký xe hủy kết quả và yêu cầu chủ xe làm lại thủ tục thu hồi trong trường hợp mất biển số xe theo quy định.
>
> 2. Hồ sơ đăng ký
>
> a) Giấy khai đăng ký xe;
>
> b) Giấy tờ của chủ xe quy định;
>
> c) Chứng từ chuyển quyền sở hữu xe theo quy định;
>
> d) Chứng từ lệ phí trước bạ xe theo quy định;
>
> đ) Chứng nhận thu hồi chứng nhận đăng ký xe, biển số xe.

### Điều 17 Thông tư 79/2024/TT-BCA

`VB:79/2024/TT-BCA:D17`

> Điều 17. Thủ tục đăng ký sang tên xe
>
> 1. Thủ tục thu hồi
>
> a) Chủ xe kê khai giấy khai thu hồi chứng nhận đăng ký xe, biển số xe trên cổng dịch vụ công, cung cấp mã hồ sơ đăng ký xe trực tuyến hoặc kê khai giấy khai thu hồi chứng nhận đăng ký xe, biển số xe (theo mẫu ĐKX11 ban hành kèm theo Thông tư này) tại cơ quan đăng ký xe; nộp hồ sơ thu hồi quy định tại khoản 1 Điều 16 Thông tư này và nhận giấy hẹn trả kết quả chứng nhận thu hồi chứng nhận đăng ký xe, biển số xe theo quy định;
>
> b) Sau khi kiểm tra hồ sơ xe hợp lệ, cơ quan đăng ký xe cấp 02 bản chứng nhận thu hồi chứng nhận đăng ký xe, biển số xe theo quy định có dán bản chà số máy, số khung và đóng dấu giáp lai của cơ quan đăng ký xe trên bản chà số máy, số khung xe (01 bản trả cho chủ xe, 01 bản lưu hồ sơ xe). Đối với xe tạm nhập, tái xuất của các đối tượng được hưởng quyền ưu đãi miễn trừ ngoại giao cấp 03 bản chứng nhận thu hồi chứng nhận đăng ký xe, biển số xe (02 bản trả cho chủ xe để nộp cho cơ quan hải quan và cơ quan đăng ký xe, 01 bản lưu hồ sơ xe).
>
> Trường hợp chủ xe có nhu cầu thì được cấp chứng nhận đăng ký xe tạm thời cùng với chứng nhận thu hồi chứng nhận đăng ký xe, biển số xe, không phải có hồ sơ đăng ký xe tạm thời.
>
> 2. Thủ tục đăng ký
>
> a) Tổ chức, cá nhân nhận chuyển quyền sở hữu xe kê khai giấy khai đăng ký xe theo quy định tại Điều 9 Thông tư này; đưa xe đến để kiểm tra và nộp hồ sơ theo quy định tại khoản 2 Điều 16 Thông tư này;
>
> b) Sau khi kiểm tra hồ sơ xe, thực tế xe đảm bảo hợp lệ thì được cơ quan đăng ký xe cấp chứng nhận đăng ký xe, biển số xe theo quy định tại điểm b khoản 2 Điều 14 Thông tư này;
>
> c) Nhận giấy hẹn trả kết quả, nộp lệ phí đăng ký xe và nhận biển số xe (trường hợp được cấp biển số xe theo quy định tại điểm c khoản 2 Điều 14 Thông tư này); trường hợp chủ xe có nhu cầu nhận trả kết quả đăng ký xe qua dịch vụ bưu chính công ích thì đăng ký với đơn vị dịch vụ bưu chính công ích;
>
> d) Nhận chứng nhận đăng ký xe tại cơ quan đăng ký xe hoặc từ đơn vị dịch vụ bưu chính công ích.
>
> Trường hợp biển số xe đã được cấp là biển 3 số hoặc biển 4 số thì đổi sang biển số định danh theo quy định tại Thông tư này.

### Điều 30 Thông tư 79/2024/TT-BCA

`VB:79/2024/TT-BCA:D30`

> Điều 30. Quản lý biển số xe trúng đấu giá, sau khi đăng ký xe
>
> 1. Khi chủ xe làm thủ tục đăng ký, cấp biển số trúng đấu giá khác (biển số đăng ký lần đầu) cho xe đã đăng ký biển số trúng đấu giá thì số biển số trúng đấu giá cũ được cơ quan đăng ký xe giữ lại và cấp khi chủ xe đăng ký xe khác (chưa có biển số) thuộc sở hữu của mình.
>
> 2. Khi chủ xe làm thủ tục thu hồi đăng ký, biển số trúng đấu giá (trừ trường hợp chuyển quyền sở hữu xe kèm theo biển số trúng đấu giá) thì số biển số trúng đấu giá được cơ quan đăng ký xe giữ lại và cấp khi chủ xe đăng ký xe khác (chưa có biển số) thuộc sở hữu của mình.
>
> 3. Trong quá trình sử dụng, nếu chứng nhận đăng ký xe, biển số xe bị hỏng, bị mất; cải tạo xe; thay đổi màu sơn hoặc có nhu cầu đổi chứng nhận đăng ký xe khi thay đổi địa chỉ thì chủ xe làm thủ tục đổi, cấp lại theo quy định.

### Điều 2 Thông tư 37/2026/TT-BCA (sửa điểm c khoản 2 Điều 16 Thông tư 79/2024/TT-BCA, hiệu lực từ 08/6/2026)

Đọc ở bản chụp có chữ ký trên trang của Bộ Công an.

> c. Chứng từ chuyển quyền sở hữu theo quy định.
>
> Trường hợp dữ liệu về tình trạng hôn nhân của chủ xe đã được cập nhật trên Cơ sở dữ liệu Quốc gia về dân cư thì dữ liệu điện tử chuyển quyền sở hữu trên Cổng dịch vụ công có giá trị pháp lý như Chứng từ chuyển quyền sở hữu bản giấy.
