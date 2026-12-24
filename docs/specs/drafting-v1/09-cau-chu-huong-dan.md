# 09. Câu chữ hướng dẫn cho loại chưa có mẫu, bản để duyệt

**File này sinh từ `services/drafting/huong_dan.yaml`, không sửa tay.** Khung có vạch bên trái là đúng những chữ người dùng thấy.

Duyệt mục nào thì tự điền `chu_du_an_duyet` của mục đó trong file YAML, vd `{ten: Nguyễn Văn A, ngay: 2026-12-25}`. Chưa điền thì mục không hiện ở production và
người dùng thấy câu cũ. AI đã đối chiếu với nguồn ghi bên dưới; AI không phải người có chuyên môn luật.

## Danh sách

| Mục | Nhóm | Tự ẩn sau ngày |
|---|---|---|
| Mua bán, tặng cho, thế chấp nhà đất (`nha_dat`) | C | 30/06/2027 |
| Chia di sản thừa kế (`chia_di_san`) | C | không |
| Di chúc (`di_chuc`) | C | không |
| Ly hôn (`ly_hon`) | C | không |
| Thoả thuận về tài sản vợ chồng (`tai_san_vo_chong`) | C | không |
| Uỷ quyền bán hoặc quản lý tài sản (`uy_quyen_tai_san`) | C | không |
| Đơn, tờ khai (`don_to_khai`) | A | không |
| Hợp tác làm ăn (`hop_tac`) | B | không |
| Hợp đồng lao động (`lao_dong`) | B | không |
| Hợp đồng với công ty, ngân hàng và loại tương tự (`to_chuc`) | B | không |
| Mượn đồ (`muon_do`) | B | không |
| Gia công (`gia_cong`) | B | không |
| Đặt cọc (`dat_coc`) | B | không |
| Mua bán đồ dùng (`mua_ban`) | B | không |
| Mua bán xe (`ban_xe`) | B | không |
| Dịch vụ, thuê người làm một việc (`dich_vu`) | B | không |
| Thuê nhà, phòng ở (`thue_nha`) | B | 30/06/2027 |

## Mua bán, tặng cho, thế chấp nhà đất (`nha_dat`, phiên bản 1)

> Mình chưa soạn được hợp đồng nhà đất. Giữa cá nhân thì phải công chứng hoặc chứng thực, giấy tay là chưa đủ.
>
> 1. Kiểm tra: có sổ chưa, đất có đang tranh chấp hay bị kê biên không.
> 2. Đến tổ chức hành nghề công chứng cùng tỉnh, thành phố, hoặc UBND xã, phường nơi có nhà đất.
> 3. Mua bán, tặng cho thì đăng ký biến động trong 30 ngày.
>
> **Nên mang:** giấy tờ tuỳ thân, giấy chứng nhận.
>
> *Căn cứ: Điều 27, 133 Luật Đất đai 2024; Điều 164 Luật Nhà ở 2023. Kiểm ngày 24/12/2026.*

**Trích luật** (chỗ […] là phần đã lược):

- Điều 27 Luật Đất đai 2024: "3. […] a) Hợp đồng chuyển nhượng, tặng cho, thế chấp, góp vốn bằng quyền sử dụng đất, quyền sử dụng đất và tài sản gắn liền với đất phải được công chứng hoặc chứng thực, trừ trường hợp quy định tại điểm b khoản này;"
- Điều 45 Luật Đất đai 2024: "a) Có Giấy chứng nhận quyền sử dụng đất […] b) Đất không có tranh chấp hoặc tranh chấp đã được giải quyết bởi cơ quan nhà nước có thẩm quyền, […] c) Quyền sử dụng đất không bị kê biên, áp dụng biện pháp khác để bảo đảm thi hành án"
- Điều 133 Luật Đất đai 2024: "a) Người sử dụng đất, chủ sở hữu tài sản gắn liền với đất thực hiện các quyền chuyển đổi, chuyển nhượng, thừa kế, tặng cho quyền sử dụng đất, tài sản gắn liền với đất; […] 3. Các trường hợp đăng ký biến động quy định tại các điểm a, b, i, k, l, m và q khoản 1 Điều này thì trong thời hạn 30 ngày kể từ ngày có biến động, người sử dụng đất phải đăng ký biến động tại cơ quan có thẩm quyền"
- Điều 164 Luật Nhà ở 2023: "1. Trường hợp mua bán, thuê mua, tặng cho, đổi, góp vốn, thế chấp nhà ở thì phải thực hiện công chứng hoặc chứng thực hợp đồng, trừ trường hợp quy định tại khoản 2 Điều này."
- Điều 503 Bộ luật Dân sự 2015: "Việc chuyển quyền sử dụng đất có hiệu lực kể từ thời điểm đăng ký theo quy định của Luật đất đai."
- Điều 42 Luật Công chứng 2024: "b) Bản sao giấy tờ tùy thân của người yêu cầu công chứng, […] c) Bản sao giấy chứng nhận quyền sở hữu, quyền sử dụng tài sản"
- Điều 44 Luật Công chứng 2024: "Công chứng viên của tổ chức hành nghề công chứng chỉ được công chứng giao dịch về bất động sản trong phạm vi tỉnh, thành phố trực thuộc trung ương nơi tổ chức hành nghề công chứng đặt trụ sở"
- Điều 5 Nghị định 23/2015/NĐ-CP: "6. Việc chứng thực các giao dịch liên quan đến quyền của người sử dụng đất được thực hiện tại Ủy ban nhân dân cấp xã nơi có đất, việc chứng thực các giao dịch về nhà ở được thực hiện tại Ủy ban nhân dân cấp xã nơi có nhà"

## Chia di sản thừa kế (`chia_di_san`, phiên bản 1)

> Mình chưa soạn được văn bản chia hay từ chối nhận di sản. Bạn có thể làm ở tổ chức hành nghề công chứng.
>
> 1. Có nhà đất thì chọn nơi cùng tỉnh, thành phố, và nên công chứng để làm căn cứ sang tên.
> 2. Chia di sản thì phải niêm yết xong, không có khiếu nại, tố cáo mới công chứng.
>
> **Nên mang:** giấy tờ tuỳ thân, giấy chứng tử, di chúc hoặc giấy tờ chứng minh quan hệ, giấy tờ tài sản.
>
> *Căn cứ: Điều 59 Luật Công chứng 2024. Kiểm ngày 24/12/2026.*

**Trích luật** (chỗ […] là phần đã lược):

- Điều 44 Luật Công chứng 2024: "Công chứng viên của tổ chức hành nghề công chứng chỉ được công chứng giao dịch về bất động sản trong phạm vi tỉnh, thành phố trực thuộc trung ương nơi tổ chức hành nghề công chứng đặt trụ sở"
- Điều 59 Luật Công chứng 2024: "a) Giấy chứng tử hoặc giấy tờ khác theo quy định của pháp luật chứng minh người để lại di sản đã chết; b) Di chúc trong trường hợp thừa kế theo di chúc; giấy tờ chứng minh quan hệ giữa người để lại di sản và người được hưởng di sản […] c) Giấy tờ chứng minh quyền sử dụng đất, quyền sở hữu tài sản của người để lại di sản […] 4. Tổ chức hành nghề công chứng có trách nhiệm niêm yết việc tiếp nhận công chứng văn bản phân chia di sản. Công chứng viên chỉ được công chứng văn bản phân chia di sản sau khi có xác nhận về việc đã hoàn thành việc niêm yết và không nhận được khiếu nại, tố cáo nào liên quan đến việc phân chia đó. […] 6. Văn bản phân chia di sản đã được công chứng là căn cứ để cơ quan nhà nước có thẩm quyền đăng ký việc chuyển quyền sử dụng đất, quyền sở hữu tài sản cho người được hưởng di sản."
- Điều 60 Luật Công chứng 2024: "1. Người thừa kế có thể yêu cầu công chứng văn bản từ chối nhận di sản theo quy định của Bộ luật Dân sự."

## Di chúc (`di_chuc`, phiên bản 1)

> Mình không soạn di chúc, vì sai hình thức thì có thể không hợp pháp.
>
> 1. Tự đến tổ chức hành nghề công chứng hoặc UBND xã, phường bất kỳ, không uỷ quyền được.
> 2. Không đi được thì mời công chứng viên tới.
> 3. Không biết chữ hoặc bị hạn chế về thể chất thì phải có người làm chứng lập văn bản, và phải công chứng hoặc chứng thực.
>
> **Nên mang:** giấy tờ tuỳ thân, giấy tờ tài sản.
>
> *Căn cứ: Điều 630 Bộ luật Dân sự 2015; Điều 58 Luật Công chứng 2024. Kiểm ngày 24/12/2026.*

**Trích luật** (chỗ […] là phần đã lược):

- Điều 630 Bộ luật Dân sự 2015: "b) Nội dung của di chúc không vi phạm điều cấm của luật, không trái đạo đức xã hội; hình thức di chúc không trái quy định của luật. […] 3. Di chúc của người bị hạn chế về thể chất hoặc của người không biết chữ phải được người làm chứng lập thành văn bản và có công chứng hoặc chứng thực. 4. Di chúc bằng văn bản không có công chứng, chứng thực chỉ được coi là hợp pháp, nếu có đủ các điều kiện được quy định tại khoản 1 Điều này."
- Điều 635 Bộ luật Dân sự 2015: "Người lập di chúc có thể yêu cầu công chứng hoặc chứng thực bản di chúc."
- Điều 636 Bộ luật Dân sự 2015: "Công chứng viên hoặc người có thẩm quyền chứng thực của Uỷ ban nhân dân cấp xã phải ghi chép lại nội dung mà người lập di chúc đã tuyên bố. Người lập di chúc ký hoặc điểm chỉ vào bản di chúc sau khi xác nhận bản di chúc đã được ghi chép chính xác và thể hiện đúng ý chí của mình."
- Điều 639 Bộ luật Dân sự 2015: "1. Người lập di chúc có thể yêu cầu công chứng viên tới chỗ ở của mình để lập di chúc."
- Điều 44 Luật Công chứng 2024: "trừ trường hợp công chứng di chúc"
- Điều 58 Luật Công chứng 2024: "1. Người lập di chúc không được ủy quyền cho người khác mà phải tự mình ký hoặc ký và điểm chỉ vào bản di chúc được công chứng."
- Điều 5 Nghị định 23/2015/NĐ-CP: "5. Việc chứng thực không phụ thuộc vào nơi cư trú của người yêu cầu chứng thực thực hiện trong các trường hợp sau đây: […] c) Chứng thực di chúc, chứng thực văn bản từ chối nhận di sản;"
- Điều 36 Nghị định 23/2015/NĐ-CP: "b) Giấy chứng nhận quyền sở hữu, quyền sử dụng hoặc giấy tờ thay thế được pháp luật quy định đối với tài sản mà pháp luật quy định phải đăng ký quyền sở hữu, quyền sử dụng"

## Ly hôn (`ly_hon`, phiên bản 1)

> Mình chưa soạn được đơn ly hôn hay thoả thuận khi ly hôn. Việc này do Toà án giải quyết.
>
> 1. Hỏi Toà án gần nơi ở: nộp đơn ở toà nào, mẫu đơn đang dùng, giấy tờ kèm theo.
> 2. Cả hai cùng muốn ly hôn thì nên thống nhất trước việc chia tài sản và nuôi con. Toà công nhận khi hai bên thật sự tự nguyện và quyền lợi của vợ và con được bảo đảm.
>
> *Căn cứ: Điều 55 Luật Hôn nhân và gia đình 2014. Kiểm ngày 24/12/2026.*

**Trích luật** (chỗ […] là phần đã lược):

- Điều 55 Luật Hôn nhân và gia đình 2014: "Trong trường hợp vợ chồng cùng yêu cầu ly hôn, nếu xét thấy hai bên thật sự tự nguyện ly hôn và đã thỏa thuận về việc chia tài sản, việc trông nom, nuôi dưỡng, chăm sóc, giáo dục con trên cơ sở bảo đảm quyền lợi chính đáng của vợ và con thì Tòa án công nhận thuận tình ly hôn; nếu không thỏa thuận được hoặc có thỏa thuận nhưng không bảo đảm quyền lợi chính đáng của vợ và con thì Tòa án giải quyết việc ly hôn."

## Thoả thuận về tài sản vợ chồng (`tai_san_vo_chong`, phiên bản 1)

> Mình chưa soạn được thoả thuận này. Bạn nên làm ở tổ chức hành nghề công chứng.
>
> 1. Chưa kết hôn: muốn tự chọn chế độ tài sản thì lập văn bản trước khi kết hôn, phải công chứng hoặc chứng thực.
> 2. Đã kết hôn: có thể chia tài sản chung bằng văn bản. Có nhà đất thì hỏi trước có bắt buộc công chứng không.
>
> **Nên mang:** giấy tờ tuỳ thân, giấy kết hôn nếu có, giấy tờ tài sản.
>
> Chia tài sản để trốn nợ, trốn cấp dưỡng thì vô hiệu.
>
> *Căn cứ: Điều 38, 42, 47 Luật Hôn nhân và gia đình 2014. Kiểm ngày 24/12/2026.*

**Trích luật** (chỗ […] là phần đã lược):

- Điều 38 Luật Hôn nhân và gia đình 2014: "1. Trong thời kỳ hôn nhân, vợ chồng có quyền thỏa thuận chia một phần hoặc toàn bộ tài sản chung, trừ trường hợp quy định tại Điều 42 của Luật này; […] 2. Thỏa thuận về việc chia tài sản chung phải lập thành văn bản. Văn bản này được công chứng theo yêu cầu của vợ chồng hoặc theo quy định của pháp luật."
- Điều 42 Luật Hôn nhân và gia đình 2014: "Việc chia tài sản chung trong thời kỳ hôn nhân bị vô hiệu khi thuộc một trong các trường hợp sau đây: 1. Ảnh hưởng nghiêm trọng đến lợi ích của gia đình; quyền, lợi ích hợp pháp của con chưa thành niên, […] 2. Nhằm trốn tránh thực hiện các nghĩa vụ sau đây: a) Nghĩa vụ nuôi dưỡng, cấp dưỡng; […] d) Nghĩa vụ trả nợ cho cá nhân, tổ chức;"
- Điều 47 Luật Hôn nhân và gia đình 2014: "Trong trường hợp hai bên kết hôn lựa chọn chế độ tài sản theo thỏa thuận thì thỏa thuận này phải được lập trước khi kết hôn, bằng hình thức văn bản có công chứng hoặc chứng thực."
- Điều 42 Luật Công chứng 2024: "b) Bản sao giấy tờ tùy thân của người yêu cầu công chứng, […] c) Bản sao giấy chứng nhận quyền sở hữu, quyền sử dụng tài sản […] d) Bản sao giấy tờ khác có liên quan đến giao dịch mà pháp luật quy định phải có."

## Uỷ quyền bán hoặc quản lý tài sản (`uy_quyen_tai_san`, phiên bản 1)

> Mình chưa soạn được giấy uỷ quyền này.
>
> 1. Thống nhất trước: việc được làm, tài sản, thời hạn. Không ghi thời hạn thì thường chỉ có hiệu lực 1 năm.
> 2. Hỏi nơi nhận: cần công chứng hay chứng thực.
> 3. Không đến cùng một nơi được thì hai bên có thể công chứng ở hai nơi.
> 4. Mua nhà đất mà chỉ cầm giấy uỷ quyền thì chưa được sang tên.
>
> **Nên mang:** giấy tờ tuỳ thân, giấy tờ tài sản.
>
> *Căn cứ: Điều 563 Bộ luật Dân sự 2015; Điều 57 Luật Công chứng 2024. Kiểm ngày 24/12/2026.*

**Trích luật** (chỗ […] là phần đã lược):

- Điều 562 Bộ luật Dân sự 2015: "Hợp đồng uỷ quyền là sự thỏa thuận giữa các bên, theo đó bên được uỷ quyền có nghĩa vụ thực hiện công việc nhân danh bên uỷ quyền"
- Điều 563 Bộ luật Dân sự 2015: "Thời hạn ủy quyền do các bên thoả thuận hoặc do pháp luật quy định; nếu không có thoả thuận và pháp luật không có quy định thì hợp đồng ủy quyền có hiệu lực 01 năm, kể từ ngày xác lập việc ủy quyền."
- Điều 503 Bộ luật Dân sự 2015: "Việc chuyển quyền sử dụng đất có hiệu lực kể từ thời điểm đăng ký theo quy định của Luật đất đai."
- Điều 42 Luật Công chứng 2024: "b) Bản sao giấy tờ tùy thân của người yêu cầu công chứng, […] c) Bản sao giấy chứng nhận quyền sở hữu, quyền sử dụng tài sản"
- Điều 57 Luật Công chứng 2024: "1. Trong trường hợp bên ủy quyền và bên được ủy quyền không thể cùng đến một tổ chức hành nghề công chứng thì bên ủy quyền được yêu cầu công chứng viên của tổ chức hành nghề công chứng mà mình lựa chọn chứng nhận việc đề nghị ủy quyền trong hợp đồng ủy quyền; bên được ủy quyền được yêu cầu công chứng viên của tổ chức hành nghề công chứng mà mình lựa chọn chứng nhận tiếp vào bản gốc của hợp đồng ủy quyền đó"

## Đơn, tờ khai (`don_to_khai`, phiên bản 1)

> Mình chưa soạn được đơn, tờ khai. Bạn nên hỏi mẫu ở nơi nhận hồ sơ, vì mỗi nơi có thể dùng mẫu riêng.
>
> Khi hỏi, bạn hỏi luôn phải kèm giấy tờ gì và nộp ở đâu.
>
> Bạn cũng có thể hỏi mình về quy định liên quan.

Không dẫn luật: Chỉ nói mình chưa làm được và chỉ chỗ hỏi, không nêu quy định nào.

## Hợp tác làm ăn (`hop_tac`, phiên bản 1)

> Mình chưa soạn được hợp đồng hợp tác. Hợp đồng này phải lập thành văn bản, nên ghi:
>
> - Mục đích, thời hạn hợp tác.
> - Họ tên, nơi cư trú từng người.
> - Ai góp gì: tiền, đồ, công sức.
> - Cách chia lãi, chịu lỗ.
> - Quyền và việc của từng người, ai đại diện.
> - Khi nào vào thêm, rút ra, chấm dứt.
>
> Góp tiền chậm phải trả lãi và bồi thường thiệt hại.
>
> *Căn cứ: Điều 504, 505, 506 Bộ luật Dân sự 2015. Kiểm ngày 24/12/2026.*

**Trích luật** (chỗ […] là phần đã lược):

- Điều 504 Bộ luật Dân sự 2015: "Hợp đồng hợp tác là sự thỏa thuận giữa các cá nhân, pháp nhân về việc cùng đóng góp tài sản, công sức để thực hiện công việc nhất định, cùng hưởng lợi và cùng chịu trách nhiệm. 2. Hợp đồng hợp tác phải được lập thành văn bản."
- Điều 505 Bộ luật Dân sự 2015: "Hợp đồng hợp tác có nội dung chủ yếu sau đây: 1. Mục đích, thời hạn hợp tác; 2. Họ, tên, nơi cư trú của cá nhân; tên, trụ sở của pháp nhân; 3. Tài sản đóng góp, nếu có; 4. Đóng góp bằng sức lao động, nếu có; 5. Phương thức phân chia hoa lợi, lợi tức; 6. Quyền, nghĩa vụ của thành viên hợp tác; 7. Quyền, nghĩa vụ của người đại diện, nếu có; 8. Điều kiện tham gia và rút khỏi hợp đồng hợp tác của thành viên, nếu có; 9. Điều kiện chấm dứt hợp tác."
- Điều 506 Bộ luật Dân sự 2015: "Trường hợp có thỏa thuận về góp tiền mà thành viên hợp tác chậm thực hiện thì phải có trách nhiệm trả lãi đối với phần tiền chậm trả theo quy định tại Điều 357 của Bộ luật này và phải bồi thường thiệt hại."

## Hợp đồng lao động (`lao_dong`, phiên bản 1)

> Mình chưa hỗ trợ soạn hợp đồng lao động. Bạn có thể hỏi mình về quy định liên quan.

Dưới câu trên có dòng "Đã có bản sẵn?" và nút **[Tôi có bản sẵn, rà soát giúp]**. Tắt phần rà soát thì không có dòng và nút này.

Không dẫn luật: chỉ nói chưa hỗ trợ (chủ dự án chốt điểm 5, 24/12/2026).

## Hợp đồng với công ty, ngân hàng và loại tương tự (`to_chuc`, phiên bản 1)

> Mình chưa hỗ trợ soạn loại hợp đồng này. Nếu bên kia là công ty, ngân hàng thì bạn nên xin bản của họ để đọc trước khi ký.

Dưới câu trên có dòng "Đã có bản sẵn? Mình rà soát được hợp đồng thuê nhà, đặt cọc, mua bán, dịch vụ, vay, lao động." và nút **[Tôi có bản sẵn, rà soát giúp]**. Tắt phần rà soát thì không có dòng và nút này.

Không dẫn luật: chỉ nói chưa hỗ trợ (chủ dự án chốt điểm 5, 24/12/2026).

## Mượn đồ (`muon_do`, phiên bản 1)

> Mình chưa soạn được giấy mượn đồ. Bản tự viết nên ghi:
>
> - Ai cho mượn, ai mượn.
> - Đồ gì, tình trạng, đang hỏng chỗ nào.
> - Mượn để làm gì, ngày trả.
> - Có được cho người khác mượn lại không.
> - Mất, hỏng thì đền thế nào.
>
> Không hẹn ngày trả thì bên mượn phải trả ngay khi dùng xong việc.
>
> *Căn cứ: Điều 496, 498 Bộ luật Dân sự 2015. Kiểm ngày 24/12/2026.*

**Trích luật** (chỗ […] là phần đã lược):

- Điều 494 Bộ luật Dân sự 2015: "bên cho mượn giao tài sản cho bên mượn để sử dụng trong một thời hạn mà không phải trả tiền"
- Điều 496 Bộ luật Dân sự 2015: "2. Không được cho người khác mượn lại, nếu không có sự đồng ý của bên cho mượn. 3. Trả lại tài sản mượn đúng thời hạn; nếu không có thoả thuận về thời hạn trả lại tài sản thì bên mượn phải trả lại tài sản ngay sau khi mục đích mượn đã đạt được. 4. Bồi thường thiệt hại, nếu làm mất, hư hỏng tài sản mượn."
- Điều 498 Bộ luật Dân sự 2015: "1. Cung cấp thông tin cần thiết về việc sử dụng tài sản và khuyết tật của tài sản, nếu có."

## Gia công (`gia_cong`, phiên bản 1)

> Mình chưa soạn được hợp đồng gia công. Bản tự viết nên ghi:
>
> - Sản phẩm, số lượng, chất lượng.
> - Ai lo nguyên vật liệu, khi nào giao.
> - Tiền công, cách trả.
> - Ngày và nơi giao sản phẩm.
> - Xử lý hàng lỗi, nguyên liệu thừa.
>
> Bên nhận làm chịu trách nhiệm về chất lượng, trừ khi lỗi do nguyên vật liệu hoặc chỉ dẫn không hợp lý của bên đặt.
>
> *Căn cứ: Điều 544, 546 Bộ luật Dân sự 2015. Kiểm ngày 24/12/2026.*

**Trích luật** (chỗ […] là phần đã lược):

- Điều 544 Bộ luật Dân sự 2015: "1. Cung cấp nguyên vật liệu theo đúng số lượng, chất lượng, thời hạn và địa điểm đã thỏa thuận cho bên nhận gia công; […] 3. Trả tiền công theo đúng thoả thuận."
- Điều 546 Bộ luật Dân sự 2015: "3. Giao sản phẩm cho bên đặt gia công đúng số lượng, chất lượng, phương thức, thời hạn và địa điểm đã thoả thuận. […] 5. Chịu trách nhiệm về chất lượng sản phẩm, trừ trường hợp sản phẩm không bảo đảm chất lượng do nguyên vật liệu mà bên đặt gia công cung cấp hoặc do sự chỉ dẫn không hợp lý của bên đặt gia công. 6. Hoàn trả nguyên vật liệu còn lại cho bên đặt gia công sau khi hoàn thành hợp đồng."

## Đặt cọc (`dat_coc`, phiên bản 1)

> Mình chưa soạn được hợp đồng đặt cọc. Bản tự viết nên ghi:
>
> - Hai bên là ai, cọc cho việc gì.
> - Số tiền cọc, ngày và cách giao.
> - Giá đã chốt, hạn ký hợp đồng chính.
> - Ai đổi ý thì xử lý tiền cọc ra sao.
>
> Không thoả thuận khác thì bên đặt đổi ý sẽ mất cọc; bên nhận đổi ý phải trả lại cọc và thêm một khoản bằng tiền cọc.
>
> *Căn cứ: Điều 328 Bộ luật Dân sự 2015. Kiểm ngày 24/12/2026.*

Dưới câu trên có dòng "Đã có bản sẵn?" và nút **[Tôi có bản sẵn, rà soát giúp]**. Tắt phần rà soát thì không có dòng và nút này.

**Trích luật** (chỗ […] là phần đã lược):

- Điều 328 Bộ luật Dân sự 2015: "để bảo đảm giao kết hoặc thực hiện hợp đồng. […] nếu bên đặt cọc từ chối việc giao kết, thực hiện hợp đồng thì tài sản đặt cọc thuộc về bên nhận đặt cọc; nếu bên nhận đặt cọc từ chối việc giao kết, thực hiện hợp đồng thì phải trả cho bên đặt cọc tài sản đặt cọc và một khoản tiền tương đương giá trị tài sản đặt cọc, trừ trường hợp có thoả thuận khác."

## Mua bán đồ dùng (`mua_ban`, phiên bản 1)

> Mình chưa soạn được hợp đồng mua bán. Bản tự viết nên ghi:
>
> - Hai bên là ai.
> - Món đồ, số lượng, tình trạng.
> - Giá, ngày và cách trả tiền.
> - Ngày, nơi giao.
> - Đồ lỗi thì đổi, trả hay sửa.
>
> Không hẹn ngày trả tiền thì bên mua phải trả ngay khi nhận đồ.
>
> *Căn cứ: Điều 398, 434 Bộ luật Dân sự 2015. Kiểm ngày 24/12/2026.*

Dưới câu trên có dòng "Đã có bản sẵn?" và nút **[Tôi có bản sẵn, rà soát giúp]**. Tắt phần rà soát thì không có dòng và nút này.

**Trích luật** (chỗ […] là phần đã lược):

- Điều 398 Bộ luật Dân sự 2015: "2. Hợp đồng có thể có các nội dung sau đây: a) Đối tượng của hợp đồng; b) Số lượng, chất lượng; c) Giá, phương thức thanh toán; d) Thời hạn, địa điểm, phương thức thực hiện hợp đồng;"
- Điều 434 Bộ luật Dân sự 2015: "Nếu không xác định hoặc xác định không rõ ràng thời gian thanh toán thì bên mua phải thanh toán ngay tại thời điểm nhận tài sản mua hoặc nhận giấy tờ chứng nhận quyền sở hữu tài sản."

## Mua bán xe (`ban_xe`, phiên bản 1)

> Mình chưa soạn được giấy bán xe. Trước khi giao tiền, bạn nên hỏi cơ quan đăng ký xe về giấy tờ và thủ tục sang tên. Hai bên nên ghi rõ:
>
> - Bên bán, bên mua là ai.
> - Xe: biển số, số khung, số máy, tình trạng.
> - Giá, ngày và cách trả tiền.
> - Ngày giao xe, giấy tờ xe.
> - Ai lo sang tên, ai trả phí.
>
> Người bán phải là chủ xe hoặc có quyền bán.
>
> *Căn cứ: Điều 398, 431 Bộ luật Dân sự 2015. Kiểm ngày 24/12/2026.*

**Trích luật** (chỗ […] là phần đã lược):

- Điều 398 Bộ luật Dân sự 2015: "2. Hợp đồng có thể có các nội dung sau đây: a) Đối tượng của hợp đồng; b) Số lượng, chất lượng; c) Giá, phương thức thanh toán; d) Thời hạn, địa điểm, phương thức thực hiện hợp đồng;"
- Điều 431 Bộ luật Dân sự 2015: "2. Tài sản bán thuộc sở hữu của người bán hoặc người bán có quyền bán."

## Dịch vụ, thuê người làm một việc (`dich_vu`, phiên bản 1)

> Mình chưa soạn được hợp đồng dịch vụ. Bản tự viết nên ghi:
>
> - Việc phải làm, thế nào là đạt.
> - Hạn xong, nơi làm.
> - Tiền công, trả mấy lần.
> - Ai đưa tài liệu, phương tiện.
> - Có phải giữ bí mật không.
>
> Làm không đạt hoặc trễ hạn thì bên thuê có quyền giảm tiền và yêu cầu bồi thường.
>
> *Căn cứ: Điều 517, 519 Bộ luật Dân sự 2015. Kiểm ngày 24/12/2026.*

Dưới câu trên có dòng "Đã có bản sẵn?" và nút **[Tôi có bản sẵn, rà soát giúp]**. Tắt phần rà soát thì không có dòng và nút này.

**Trích luật** (chỗ […] là phần đã lược):

- Điều 515 Bộ luật Dân sự 2015: "1. Cung cấp cho bên cung ứng dịch vụ thông tin, tài liệu và các phương tiện cần thiết để thực hiện công việc, nếu có thoả thuận hoặc việc thực hiện công việc đòi hỏi."
- Điều 517 Bộ luật Dân sự 2015: "1. Thực hiện công việc đúng chất lượng, số lượng, thời hạn, địa điểm và thoả thuận khác. […] 5. Giữ bí mật thông tin mà mình biết được trong thời gian thực hiện công việc, nếu có thoả thuận hoặc pháp luật có quy định."
- Điều 519 Bộ luật Dân sự 2015: "4. Trường hợp dịch vụ được cung ứng không đạt được như thoả thuận hoặc công việc không được hoàn thành đúng thời hạn thì bên sử dụng dịch vụ có quyền giảm tiền dịch vụ và yêu cầu bồi thường thiệt hại."

## Thuê nhà, phòng ở (`thue_nha`, phiên bản 1)

> Mình chưa soạn được hợp đồng thuê nhà ở. Hợp đồng này phải lập thành văn bản, không bắt buộc công chứng. Nên ghi:
>
> - Họ tên, địa chỉ hai bên.
> - Nhà ở đâu, đặc điểm.
> - Giá thuê, ngày và cách trả.
> - Ngày giao nhà, thời hạn thuê.
> - Quyền, nghĩa vụ, tiền cọc.
> - Ngày ký, ngày có hiệu lực, chữ ký.
>
> *Căn cứ: Điều 163, 164 Luật Nhà ở 2023. Kiểm ngày 24/12/2026.*

Dưới câu trên có dòng "Đã có bản sẵn?" và nút **[Tôi có bản sẵn, rà soát giúp]**. Tắt phần rà soát thì không có dòng và nút này.

**Trích luật** (chỗ […] là phần đã lược):

- Điều 163 Luật Nhà ở 2023: "Hợp đồng về nhà ở do các bên thỏa thuận và phải được lập thành văn bản bao gồm các nội dung sau đây: 1. Họ và tên của cá nhân, tên của tổ chức và địa chỉ của các bên; 2. Mô tả đặc điểm của nhà ở giao dịch […] 4. Thời hạn và phương thức thanh toán tiền nếu là trường hợp mua bán, cho thuê mua, cho thuê nhà ở; 5. Thời gian giao nhận nhà ở; […] 6. Quyền và nghĩa vụ của các bên. […] 9. Thời điểm có hiệu lực của hợp đồng; 10. Ngày, tháng, năm ký kết hợp đồng; 11. Chữ ký và ghi rõ họ, tên của các bên"
- Điều 164 Luật Nhà ở 2023: "2. […] thuê, mượn, ở nhờ, ủy quyền quản lý nhà ở thì không phải thực hiện công chứng, chứng thực hợp đồng, trừ trường hợp các bên có nhu cầu."

## Nguồn đã mở

| Văn bản | Bản đã đọc | Ngày mở | Ghi chú |
|---|---|---|---|
| Luật Đất đai 2024 (31/2024/QH15) | [Văn bản hợp nhất 44/VBHN-VPQH ngày 16/03/2026, Công báo](https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-44-vbhn-vpqh-469129.htm) | 24/12/2026 | Điều 27, 45, 133 chưa bị sửa. Luật Đất đai 47/2026/QH16 thay luật này từ 01/07/2027 (Điều 109 luật mới), nên mục dẫn luật này hết hạn 30/06/2027. |
| Luật Nhà ở 2023 (27/2023/QH15) | [Văn bản hợp nhất 79/VBHN-VPQH ngày 26/03/2026, Công báo](https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-79-vbhn-vpqh-469209.htm) | 24/12/2026 |  |
| Luật Công chứng 2024 (46/2024/QH15) | [Văn bản hợp nhất 50/VBHN-VPQH (đang áp dụng) và 109/VBHN-VPQH (từ 01/01/2027, theo Luật 04/2026/QH16), Công báo](https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-50-vbhn-vpqh-469180.htm) | 24/12/2026 | Trích theo bản đang áp dụng. Từ 01/01/2027 câu chữ Điều 42, 44, 57 đổi, nhưng các ý dùng ở đây không đổi. Bản mới ở https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-109-vbhn-vpqh-469574.htm |
| Nghị định 23/2015/NĐ-CP (23/2015/NĐ-CP) | [Văn bản hợp nhất 753/VBHN-BTP năm 2026 (đã gồm Nghị định 07/2025, 280/2025, 18/2026)](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/01/753-vbhn-btp.pdf) | 24/12/2026 |  |
| Bộ luật Dân sự 2015 (91/2015/QH13) | [Kho Pháp Điển trong repo (law-crawler/phap-dien), đề mục Dân sự](https://vbpl.vn/van-ban/chi-tiet/95942) | 24/12/2026 | Nguyên văn đọc trong kho; link là trang gốc của Bộ Tư pháp, mở 23/12/2026 khi làm mẫu vay. |
| Luật Hôn nhân và gia đình 2014 (52/2014/QH13) | [Văn bản hợp nhất 121/VBHN-VPQH ngày 27/08/2025, Công báo](https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-121-vbhn-vpqh-46059.htm) | 24/12/2026 |  |
