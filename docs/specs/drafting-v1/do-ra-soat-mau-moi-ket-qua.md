# Đo nút rà soát trên 4 mẫu mới: kết quả

Tiêu chí: [do-ra-soat-mau-moi.md](do-ra-soat-mau-moi.md), ghi lúc 11:42 ngày 26/12/2026, chạy lúc 11:47, không đổi sau khi thấy kết quả.

## Lần 1, ngày 26/12/2026, gpt-4.1

- 25 lượt, mỗi bản một lượt. **Bản đúng 16/17, bản cố ý sai 8/8.** Tiêu chí 1 không đạt.
- Kho luật: bản sao dựng từ bản sao lưu 26/12/2026 00:12, 69.784 điều. Không kết nối production.
- **Tìm web tắt: kết quả chưa gồm phần tìm web mà production có dùng.**
- Chi phí 1,32 USD, gồm 0,054 USD nhúng lại kho.
- Dữ liệu: `evaluation/results/drafting_mau_moi_gpt-4.1_20261226.json`. Mẫu lúc đo: commit `3e4aef0`.

| Loại | Bản đúng đạt | Bản sai bị bắt |
|---|---|---|
| Đặt cọc | 5/5 | 2/2 |
| Thuê nhà | 3/4 (trượt `tn4`) | 2/2 |
| Mua bán | 4/4 | 2/2 |
| Dịch vụ | 4/4 | 2/2 |

`tn4`, khoản 5.1 "Giá điện: 3.500 đồng/kWh…" bị báo trái luật, dẫn Điều 11 Nghị định 134/2013. `tn2`, `tn3` có đúng câu đó mà không bị báo.

- **Mẫu:** ô giá điện cố định có thể vượt mức được thu.
- **Bộ rà soát:** điều được dẫn phạt "Đơn vị bán lẻ điện", không phải người cho thuê nhà.
- **Kho luật:** Điều 5 đến Điều 18 Nghị định 134/2013 đã bị khoản 2 Điều 30 Nghị định 133/2026/NĐ-CP bãi bỏ từ 25/05/2026, nhưng kho vẫn còn; kho chưa có Nghị định 133/2026 và
  Thông tư 60/2025/TT-BCT.

Bốn bản sai về lãi chậm trả do luật viết bằng code bắt, không phải mô hình. `dc_sai2` và `dv_sai2` bị bắt đúng câu nhưng dẫn điều khác điều mong đợi, vì phần tìm luật không
đưa ra Luật Nhà ở Điều 160 và BLDS Điều 519.

## Lần đo sau khi sửa mẫu thuê nhà, ngày 26/12/2026, gpt-4.1

**Đo riêng, không gộp vào lần 1.** Kết quả 16/17 và 8/8 của lần 1 giữ nguyên.

- Mẫu thuê nhà phiên bản 2 (commit `f0fc020`): bỏ ô giá điện, giá nước cố định, tính theo hoá đơn. Cùng tiêu chí, cùng mô hình, cùng bản sao kho, tìm web tắt. Mỗi bản một lượt.
- **Bản đúng 4/4, bản cố ý sai 2/2.**
- Chi phí 0,363 USD, gồm 0,054 USD nhúng lại kho. Trần 0,6 USD.
- Dữ liệu: `evaluation/results/drafting_mau_moi_thue_nha_v2_gpt-4.1_20261226.json`.

| Bản | Lần 1 | Sau khi sửa |
|---|---|---|
| `tn1`, `tn2`, `tn3` | đạt | đạt |
| `tn4` | trượt (giá điện cố định) | đạt |
| `tn_sai1` (chấm dứt không cần lý do) | bắt được | bắt được, đúng câu 8.2 |
| `tn_sai2` (lãi 0,2%/ngày) | bắt được | bắt được, đúng câu 3.5 |

- Mỗi bản chỉ một lượt. Lần 1, `tn2` và `tn3` có cùng câu giá điện với `tn4` mà không bị báo, nên một lượt đạt chưa chứng minh bộ rà soát sẽ không bao giờ báo.
- Không lượt nào nhận xét về khoản điện nước mới. Kho chưa có Thông tư 60/2025/TT-BCT, nên **việc không báo không có nghĩa là bộ rà soát đã kiểm khoản này theo quy định mới**.
- Báo thêm, không tính vào đạt hay trượt: cả bốn bản đúng bị nhắc "cần đối chiếu Điều 357" ở câu lãi chậm trả; `tn2` bị nhắc bất lợi ở 4.5, `tn4` ở 8.5.

## Bỏ nhắc thừa ở câu lãi chậm trả, 26/12/2026

Chạy lại phần gộp kết quả trên 31 lượt đã lưu (25 lượt lần 1, 6 lượt sau khi sửa thuê nhà). **Không gọi mô hình, không đo lại**; số của hai lần đo ở trên giữ nguyên.
Câu dẫn khoản 2 Điều 468 Bộ luật Dân sự mà không ghi mức nào khác thì không còn báo "cần đối chiếu với Điều 357". Còn mức khác thì vẫn báo.

| | Trước | Sau |
|---|---|---|
| Lần 1: bản đúng bị nhắc thừa | 15/17 | 0/17 |
| Lần 1: bản cố ý sai bị bắt | 8/8 | 8/8 |
| Sau khi sửa thuê nhà: bản đúng bị nhắc thừa | 4/4 | 0/4 |
| Sau khi sửa thuê nhà: bản cố ý sai bị bắt | 2/2 | 2/2 |

- Mọi phát hiện khác trong 31 lượt giữ nguyên. Ở `mb3`, chính mô hình (không phải luật viết bằng code) nhắc câu này "không quy định rõ mức lãi suất cụ thể"; nhắc đó còn nguyên.
- Lệnh: `python evaluation/chay_lai_lai_cham_tra.py`. Dữ liệu: `evaluation/results/drafting_mau_moi_ban_luu_20261226.json`.
