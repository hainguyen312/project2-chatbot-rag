# Bước 8: người dùng nhờ soạn loại chưa có mẫu

**Trạng thái: chủ dự án đã chốt 24/12/2026** (kết quả ở mục 9). Nhóm C (PR 8.1) và nhóm B (PR 8.2) đã có code, sau cờ `DRAFTING_HUONG_DAN`. Câu chữ để duyệt: `09-cau-chu-huong-dan.md`.

## 1. Hiện nay

`ngoai_pham_vi.yaml` nhận ra các nhóm chưa soạn (uỷ quyền phức tạp, di chúc, vợ chồng, nhà đất, hợp đồng với công ty…). Thẻ trả một câu chung, chỉ hai nhóm nhận lương và lương hưu có câu riêng.
Người dùng biết là không soạn được, nhưng không biết làm gì tiếp.

## 2. Nguyên tắc

- Chưa có mẫu thì **không soạn**, kể cả "bản nháp để tham khảo". Agent cũng không được tự viết ra trong chat.
- **Không lấy mẫu trên mạng về soạn.**
- Mọi câu hướng dẫn viết sẵn trong file cấu hình, có điều luật, nguồn và ngày kiểm. Không để mô hình viết.
- Code quyết định nhánh. Không thêm lời gọi mô hình.
- Hướng dẫn nói nơi cần đến và việc cần chuẩn bị, không kết luận thay luật sư.

## 3. Ba nhóm trả lời

| Nhóm | Ví dụ | Thẻ hiện gì |
|---|---|---|
| A. Đơn, tờ khai nộp cơ quan nhà nước | đơn ly hôn, đăng ký cư trú, đăng ký khai sinh | Tên thủ tục, nơi nộp, link trang chính thức có mẫu, ngày kiểm link |
| B. Hợp đồng dân sự giữa cá nhân, chưa có mẫu | mượn đồ, hợp tác làm ăn, gia công | Danh sách nội dung nên có, dẫn điều luật; lời mời tải bản có sẵn lên rà soát |
| C. Việc cần công chứng, chứng thực hoặc đăng ký | nhà đất, di chúc, thoả thuận tài sản vợ chồng, uỷ quyền bán nhà | Các bước, nơi cần đến, giấy tờ nên mang, điều luật; không đưa danh sách điều khoản để tự viết |

Loại đã có trong kế hoạch (`dat_coc`, `mua_ban`, `ban_xe`, `dich_vu`, `thue_nha`) mà chưa bật: dùng nhóm B cho tới khi có mẫu.
Hợp đồng lao động và hợp đồng với công ty, ngân hàng: chưa có nhóm, xem điểm 5 mục 9.

## 4. Nội dung và căn cứ

Đã mở kho Pháp Điển trong repo ngày 24/12/2026. Bản kho này có thể cũ hơn luật hiện hành: trước khi viết câu hiện cho người dùng, phải đối chiếu lại văn bản chính thức.

| Dùng cho | Điều đã đọc | Ý chính |
|---|---|---|
| B, danh sách nội dung | Bộ luật Dân sự 2015, Điều 398 | Các bên tự thoả thuận; hợp đồng có thể có đối tượng, số lượng và chất lượng, giá và cách thanh toán, thời hạn, địa điểm, quyền và nghĩa vụ, trách nhiệm khi vi phạm, cách giải quyết tranh chấp |
| B, hợp tác làm ăn | Điều 505 | Nội dung chủ yếu của hợp đồng hợp tác |
| C, hình thức | Điều 119 khoản 2 | Luật đòi công chứng, chứng thực, đăng ký thì phải theo |
| C, đất | Điều 502, 503 | Phải lập văn bản, theo pháp luật đất đai; chuyển quyền có hiệu lực từ lúc đăng ký |
| C, tặng cho nhà đất | Điều 459 | Văn bản có công chứng, chứng thực hoặc phải đăng ký |
| C, di chúc | Điều 627, 628, 630, 631, 635, 636 | Hình thức, điều kiện hợp pháp, nội dung chủ yếu; **có thể** yêu cầu công chứng hoặc chứng thực, không phải lúc nào cũng bắt buộc |
| C, tài sản vợ chồng | Luật Hôn nhân và gia đình 2014, Điều 47, 48 | Chế độ tài sản theo thoả thuận: lập trước khi kết hôn, có công chứng hoặc chứng thực |
| A, thuận tình ly hôn | Bộ luật Tố tụng dân sự 2015, Điều 396; Luật Hôn nhân và gia đình, Điều 55 | Phải có đơn yêu cầu, cả hai cùng ký hoặc điểm chỉ |

**Chưa xác minh, để trống:** điều của Luật Đất đai 2024 về công chứng hợp đồng chuyển nhượng (tìm theo số điều trong kho không thấy); toà nào nhận đơn ly hôn sau các thay đổi về tổ chức toà án; nơi nộp từng loại tờ khai sau sắp xếp đơn vị hành chính.

## 5. Link mẫu chính thức

**Chỉ nhận** link từ danh sách tên miền viết sẵn trong cấu hình, đuôi `.gov.vn`, dùng `https`. Không nhận trang báo, trang luật tư nhân, link do mô hình hay kết quả tìm kiếm đưa ra.

Mỗi link lưu: tên thủ tục, cơ quan, địa chỉ, văn bản ban hành mẫu, ngày một người mở và xem, người xem. Ưu tiên trang thủ tục thay vì link thẳng tới file, vì file hay đổi tên.

Thử 24/12/2026 bằng lệnh tải tự động, một lần từ một máy:

| Trang | Kết quả |
|---|---|
| dichvucong.gov.vn, dichvucong.bocongan.gov.vn, baohiemxahoi.gov.vn, toaan.gov.vn | Mở được (200) |
| csdl.dichvucong.gov.vn, thutuc.dichvucong.gov.vn | 503 |
| vbpl.vn | 403 |

Kết quả 503 và 403 không chứng tỏ trang hỏng: có thể trang chặn máy tự động hoặc bận lúc đó. Vì vậy máy kiểm chỉ **báo để người xem**, trừ trường hợp chắc chắn ở mục 6. Bảng trên chỉ cho thấy trang chủ, chưa mở mẫu đơn cụ thể nào.

## 6. Link hỏng hoặc hết hiệu lực

| Tình huống | Xử lý |
|---|---|
| 404, 410, hoặc chuyển sang tên miền ngoài danh sách | Ẩn link ngay; thẻ vẫn hiện tên thủ tục, nơi nộp và "Bạn hỏi nơi nhận hồ sơ để lấy mẫu đang dùng" |
| 403, 503, quá giờ | Giữ link, báo người xem. Hai tuần liền không mở được thì ẩn |
| Quá 90 ngày chưa có người xem lại | Ẩn link, vẫn hiện phần chữ |
| Văn bản ban hành mẫu bị thay hoặc hết hiệu lực | Ẩn link và cả câu dựa trên văn bản đó, tới khi người xem duyệt lại |
| Điều luật trong kho đổi nội dung | Test so nội dung điều đã duyệt với kho, khác thì đỏ và nêu mã mục |

Máy kiểm chạy theo lịch mỗi tuần, ngoài đường chat. Người dùng không phải chờ link được kiểm. Link luôn kèm "Kiểm ngày …" và nhắc hỏi lại nơi nhận hồ sơ.

## 7. Mời tải văn bản có sẵn lên

Nhóm B và hợp đồng của nhóm C có nút **[Tôi có bản sẵn, rà soát giúp]**, mở luồng rà soát đang có. Không tạo luồng mới. Không hiện nút khi rà soát trong chat đang tắt, và không hiện ở di chúc,
đơn nộp toà: phần rà soát hiện nay làm cho hợp đồng, chưa được thử với các loại này.

## 8. Đếm loại hay được hỏi

- Chỉ tăng một con số theo **mã loại và ngày**. Không ghi câu, không ghi người, không ghi mã đoạn chat.
- Câu không khớp loại nào tính vào mã `khac`. Vì không giữ câu, không biết `khac` gồm những gì; đó là cái giá đã chọn.
- Con số nhỏ hơn 5 trong báo cáo ghi là "dưới 5".
- Dùng để chọn loại làm mẫu tiếp theo.
- Chỉ đếm người trong `DRAFTING_USERS`, nên lúc thử ít người con số chưa nói lên nhu cầu thật.

## 9. Điểm đã chốt

Chủ dự án chốt 24/12/2026: điểm 1 đồng ý; điểm 2 AI đối chiếu, chủ dự án duyệt từng mục; điểm 4, 5, 6 theo đề xuất; điểm 7 làm C rồi B.
Nhóm A và máy kiểm link là hướng phát triển sau, nên điểm 3 chưa cần. Trong lúc đó, gặp đơn, tờ khai thì nói chưa soạn được và nên hỏi mẫu ở nơi nhận hồ sơ.

Khác bản đề xuất: câu chữ rút ngắn cho vừa một màn hình điện thoại, căn cứ phụ và trích luật chỉ nằm trong file duyệt.
Chưa xác minh được nên để trống: toà nào nhận đơn ly hôn, nơi nộp từng tờ khai, uỷ quyền ra toà, thủ tục sang tên xe, điều tương ứng trong Luật Đất đai 47/2026/QH16. Mục nhà đất và thuê nhà tự ẩn sau 30/06/2027.

Nút [Tôi có bản sẵn, rà soát giúp] chỉ có ở loại bộ rà soát đang nhận: thuê nhà, đặt cọc, mua bán, dịch vụ, lao động, và hợp đồng với công ty, ngân hàng.
Không có ở mượn đồ, hợp tác, gia công, bán xe và cả nhóm C: bấm vào sẽ nhận câu "chưa hỗ trợ rà soát". Bộ rà soát nhận thêm loại nào thì thêm `ra_soat` cho mục đó.
Loại đã bật mẫu thì ra thẻ điền, không ra hướng dẫn.

Các câu hỏi đã đặt ra:

1. Đồng ý ba nhóm A, B, C và "không soạn, không lấy mẫu trên mạng"? Đề xuất: đồng ý.
2. Ai mở và xem link, điều luật định kỳ? Dự án không có chuyên viên pháp lý. Đề xuất: AI đối chiếu và ghi nguồn, chủ dự án duyệt từng mục như duyệt mẫu.
3. Hạn xem lại 90 ngày có vừa sức không? Dài hơn thì đỡ việc, nhưng dễ đưa mẫu cũ.
4. Di chúc: có nêu nội dung chủ yếu theo Điều 631 không? Đề xuất: không, chỉ nêu nơi cần đến, để người dùng không tự viết rồi sai hình thức.
5. Hợp đồng lao động, hợp đồng với công ty: chỉ nói chưa hỗ trợ và mời rà soát bản có sẵn, hay làm danh sách nội dung riêng? Đề xuất: cách đầu cho lượt này.
6. Có đếm mã loại như mục 8 không? Đề xuất: có.
7. Làm nhóm nào trước? Đề xuất: C, vì soạn sai thiệt hại lớn nhất; rồi B; A sau cùng vì phải giữ link.

## 10. Chia việc khi đã chốt

| PR | Nội dung | Xong khi |
|---|---|---|
| 8.1 | File hướng dẫn, thẻ cho nhóm C; test mỗi mục có nguồn và ngày | Chủ dự án duyệt từng mục |
| 8.2 | Nhóm B, nút mời rà soát | Như trên |
| 8.3 (để sau) | Nhóm A, danh sách tên miền, máy kiểm link | Có người mở từng link |
| 8.4 (chưa làm) | Đếm mã loại | Test chứng minh không ghi câu, người, đoạn chat |

Tất cả sau cờ riêng, mặc định tắt, chỉ cho người trong `DRAFTING_USERS`.

## 11. Đo độ dài

Chrome thật, khung 360×740: phần chat nhìn thấy cao 482 px (đã trừ thanh trên và ô nhập). Mục tiêu là mỗi mục nằm gọn trong đó.
Đo lại 24/12/2026 sau khi chủ dự án sửa ba câu: nhà đất 485 px, uỷ quyền tài sản 490 px, di chúc 515 px (dài hơn một dòng). Giữ nguyên câu chữ theo ý chủ dự án.
`TOI_DA_CHU` trong `services/drafting/huong_dan.py` là trần số chữ rút ra từ lần đo này; sửa câu chữ dài sát trần thì đo lại.
Điện thoại bật chữ lớn hoặc màn hình thấp hơn thì vẫn phải cuộn.
