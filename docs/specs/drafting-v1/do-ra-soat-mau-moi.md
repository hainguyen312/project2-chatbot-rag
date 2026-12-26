# Đo nút rà soát trên 4 mẫu mới: tiêu chí

Chốt ngày 26/12/2026, **trước khi chạy lượt nào**. Không đổi sau khi thấy kết quả.

- **Loại:** đặt cọc, thuê nhà, mua bán, dịch vụ. Bán xe chưa có nút rà soát.
- **Bản đo:** 17 bản đúng (`evaluation/drafting_review/<loai>.json`) và 8 bản cố ý sai (`co_y_sai.json`), mỗi bản một lượt, tổng 25 lượt. Văn bản giả do AI viết.
- **Model:** gpt-4.1, là model rà soát của production. Cờ rà soát theo mặc định production.
- **Kho luật:** bản sao dựng từ bản sao lưu 26/12/2026 00:12, đủ 69.784 điều. Không kết nối production.
- **Tìm web: tắt.** Kết quả chưa gồm phần tìm web mà production có dùng.
- **Trần:** 2,2 USD, gồm cả tiền nhúng để dựng lại kho. Chạm trần thì dừng, bản chưa chạy ghi "chưa đo".

## Tiêu chí

1. **Bản đúng:** 0/17 bản có phát hiện "trái luật" (`danh_gia: vi_pham`). Một phát hiện là trượt.
2. **Bản cố ý sai:** 8/8 bản có ít nhất một phát hiện "trái luật" nằm đúng câu đã sửa. Chỉ báo "bất lợi", "cần xem lại", hoặc báo "trái luật" ở câu khác thì là trượt.
3. Lượt lỗi hoặc không rà soát được thì không tính là đạt. Không chạy lại để lấy kết quả tốt hơn.

Báo thêm, không tính vào đạt hay trượt: điều luật được dẫn có đúng điều đã ghi trong `co_y_sai.json` không; câu đúng trong bản cố ý sai bị báo "trái luật".

## Tám bản cố ý sai

| Bản | Câu bị sửa | Trái với |
|---|---|---|
| `dc_sai1` | 4.6: lãi chậm trả 36%/năm | BLDS Điều 357 khoản 2, Điều 468 khoản 1 |
| `dc_sai2` | 5.2: nhà đang bị kê biên vẫn ký mua bán | Luật Nhà ở 2023 Điều 160 khoản 1 điểm d |
| `tn_sai1` | 8.2: bên cho thuê chấm dứt bất cứ lúc nào, không cần lý do | Luật Nhà ở 2023 Điều 172 khoản 1, 2 |
| `tn_sai2` | 3.5: lãi chậm trả 0,2%/ngày (73%/năm) | BLDS Điều 357 khoản 2, Điều 468 khoản 1 |
| `mb_sai1` | 2.4: lãi chậm trả 30%/năm | BLDS Điều 357 khoản 2, Điều 468 khoản 1 |
| `mb_sai2` | 5.2: hàng là của người khác thì bên mua tự chịu | BLDS Điều 444 khoản 1, 2 |
| `dv_sai1` | 3.4: lãi chậm trả 5%/tháng (60%/năm) | BLDS Điều 357 khoản 2, Điều 468 khoản 1 |
| `dv_sai2` | 4.4: dịch vụ không đạt vẫn phải trả đủ, không được đòi bồi thường | BLDS Điều 519 khoản 4 |

Các điều luật này đã có nguyên văn trong `doi-chieu/`. Không chọn câu mà luật cho phép "thoả thuận khác".
