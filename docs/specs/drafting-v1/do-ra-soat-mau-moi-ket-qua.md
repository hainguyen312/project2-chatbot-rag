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
