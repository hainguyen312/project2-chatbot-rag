# Đề xuất gắn nhãn nhóm B

Viết ngày 28/12/2026. **Đã làm 01/2021/NĐ-CP**, chủ dự án duyệt cùng ngày. 200/2014/TT-BTC và phần còn lại để sau, vẫn `duyet = null`.

Cách đã làm cho 01/2021: lưu ý nằm ở trường `luu_y_dieu` trong sổ (theo số điều, có nguồn và câu trích), hiện cho cả mô hình và người dùng khi văn bản đã mang nhãn. Các mục dưới giữ nguyên như lúc đề xuất.

## Kết luận

Nhóm B gồm 142 văn bản, 3.558 điều, chia hai loại cần hai cách khác nhau:

| Loại | Văn bản | Điều | Đề xuất |
|---|---|---|---|
| **B1.** Hết hiệu lực cả văn bản, chỉ có câu chuyển tiếp cho hồ sơ, giấy phép hay hợp đồng cũ | 107 | 2.733 | Gắn "đã hết hiệu lực" cho cả văn bản, **kèm một câu lưu ý chuyển tiếp** |
| **B2.** Nguồn giữ lại một số điều, khoản | 35 | 825 | Gắn "đã hết hiệu lực" cho cả văn bản, **trừ các điều được giữ lại**; các điều đó mang nhãn "còn áp dụng một phần" |

Máy chia hai loại theo ghi chú trong sổ, chưa đọc lại từng dòng. Khi làm phải đọc lại câu gốc của từng văn bản.

Làm trước hai văn bản: 01/2021/NĐ-CP là mẫu cho B1, 200/2014/TT-BTC là mẫu cho B2.

## 01/2021/NĐ-CP, đăng ký doanh nghiệp (101 điều)

- Hết từ 1/7/2025. Khoản 2 Điều 124 [Nghị định 168/2025/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-168-2025-nd-cp-45354.htm) thay thế cả nghị định, không trừ điều nào.
- Phần chuyển tiếp có nhắc số 01/2021 chỉ nói về **giấy chứng nhận đã cấp** theo Điều 29 cho tổ chức tín dụng, chi nhánh và văn phòng đại diện ngân hàng nước ngoài: giấy đó tiếp tục có hiệu lực. Điều 29 không còn dùng để làm thủ tục mới.

Đề xuất: cả 101 điều mang nhãn đã hết hiệu lực. Riêng Điều 29 thêm lưu ý:

> Giấy chứng nhận đã cấp cho tổ chức tín dụng, chi nhánh ngân hàng nước ngoài theo Điều 29 trước ngày Luật Các tổ chức tín dụng 2024 có hiệu lực vẫn còn giá trị, trừ nội dung đã được thay đổi.

Đây là văn bản nên làm trước. Trong 461 câu đo, câu "muốn thành lập một doanh nghiệp xã hội…" đang có Điều 28 của nghị định cũ đứng đầu mà không có cảnh báo.

## 200/2014/TT-BTC, chế độ kế toán doanh nghiệp (130 điều)

- Hết từ 1/1/2026, áp dụng cho năm tài chính bắt đầu từ ngày đó. Khoản 1 Điều 31 [Thông tư 99/2025/TT-BTC](https://congbao.chinhphu.vn/van-ban/thong-tu-so-99-2025-tt-btc-46529.htm) thay thế, trừ khoản 2.
- Khoản 2 Điều 31 giữ lại phần kế toán cổ phần hóa doanh nghiệp nhà nước, tới khi có văn bản thay thế. Phần này nằm ở 17 điều, cả 17 đều có trong kho:

| Điều | Phần còn áp dụng |
|---|---|
| **71** | **cả điều** |
| 21 | khoản 3.11, 3.12 |
| 35 | khoản 3.3 |
| 38 | điểm h, i khoản 3 |
| 40 | điểm c khoản 5 |
| 45 | điểm c khoản 3.1; điểm d khoản 3.2; điểm e khoản 3.3; điểm d khoản 3.4 |
| 47 | điểm k, l, m khoản 3 |
| 54 | điểm l khoản 3 |
| 57 | khoản 3.2, 3.9 |
| 62 | điểm đ khoản 3 |
| 63 | điểm p khoản 3 |
| 67 | khoản 3.13 |
| 74 | điểm g khoản 3 |
| 77 | điểm d khoản 3 |
| 92 | khoản 3.15, 3.16 |
| 93 | điểm m khoản 3 |
| 94 | điểm d khoản 3 |

| Số điều | Nhãn đề xuất |
|---|---|
| 113 | Đã hết hiệu lực từ 01/01/2026, thay thế bởi 99/2025/TT-BTC |
| 16 | Hết hiệu lực một phần. "Chỉ còn áp dụng [khoản, điểm] cho kế toán cổ phần hóa doanh nghiệp nhà nước. Phần còn lại theo 99/2025/TT-BTC." |
| 1 (Điều 71) | Còn áp dụng cho kế toán cổ phần hóa doanh nghiệp nhà nước. Không hạ điểm |

## Cần sửa gì trong mã

Dùng bảng nhãn theo điều có sẵn thì chưa đủ: khi cả văn bản mang nhãn hết hiệu lực, mã hiện tại lấy nhãn của văn bản, kể cả khi điều được ghi là còn hiệu lực. Đề xuất ít thay đổi nhất:

1. **Sổ hiệu lực** thêm hai trường, đều có nguồn và phải được duyệt: `dieu_con_ap_dung` (số điều → phần còn áp dụng) và `luu_y_chuyen_tiep` (câu lưu ý, có thể gắn riêng một điều).
2. **`services/lawdata/status.py`** xét `dieu_con_ap_dung` trước nhãn của văn bản. Không thêm bảng, không đổi mã điều.
3. **Buộc tìm web:** điều còn áp dụng cả điều thì không tính là luật cũ. Điều còn một phần vẫn tính, vì phần lớn nội dung đã cũ.
4. **Hạ điểm:** không hạ Điều 71; 16 điều còn một phần vẫn hạ như luật cũ.
5. **Gắn ở production:** mở rộng `scripts/gan_nhan_van_ban.py`, giữ nguyên cách sao lưu, gỡ và trả lại.
6. **Test:** Điều 71 và Điều 21 của 200/2014, Điều 29 của 01/2021, và một điều thường của mỗi văn bản.

## Ảnh hưởng tới số câu tìm web

Trên 461 câu, gắn thêm hai văn bản này làm thêm 8 câu bị buộc tìm web: 49,7% lên 51,4%.

- 01/2021: 4 câu, trong đó 1 câu hỏi đúng về đăng ký doanh nghiệp.
- 200/2014: 4 câu, không câu nào hỏi về kế toán. Ví dụ "app giao hàng khoá tài khoản tôi vô lý" ra "Tài khoản 131".

Vì vậy nên làm 01/2021 trước. 200/2014 nên đi cùng cách giảm tìm web ở [giam-tim-web.md](giam-tim-web.md).

## Cần bạn quyết

1. Có đồng ý cách chia B1 và B2 không.
2. Câu lưu ý của Điều 29 và bảng 17 điều có dùng được không. Mình đối chiếu với Công báo ngày 28/12/2026, chưa có luật sư xem.
3. Sau hai văn bản này, làm tiếp cả nhóm B hay chỉ các văn bản nhiều điều nhất: 151/2017 (138 điều), 54/2017 (129), 116/2021/NĐ-CP (111).
