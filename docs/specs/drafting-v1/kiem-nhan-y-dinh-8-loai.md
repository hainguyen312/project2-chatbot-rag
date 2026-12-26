# Kiểm nhận ý định cho cả 8 loại (26/12/2026)

Chỉ chạy phần nhận diện bằng code, **không gọi mô hình**. Câu và nhãn viết xong trước khi chạy, ở `evaluation/drafting_intent/cau_8_loai.yaml`; không sửa câu, nhãn hay
`intent.py` sau khi thấy kết quả. Câu do AI viết, không phải câu của người dùng thật.

Chạy lại: `python evaluation/eval_drafting_8_loai.py --md docs/specs/drafting-v1/kiem-nhan-y-dinh-8-loai.md`

- "Mở thẻ" ở đây là loại được nhận ra. Loại chưa bật trong `DRAFTING_TYPES` thì máy chủ vẫn không mở thẻ.
- Hỏi lại mà trong lựa chọn có loại đúng thì tính là đạt ở nhóm câu dễ lẫn, vì không ra sai loại. Ở nhóm câu soạn thì tính là chưa đạt.

<!-- bang -->

| Loại | Câu soạn ra đúng thẻ | Câu hỏi luật không ra thẻ |
|---|---|---|
| `vay` | 3/4 | 3/3 |
| `xac_nhan_no` | 4/4 | 3/3 |
| `uy_quyen_don_gian` | 4/4 | 3/3 |
| `thue_nha` | 4/4 | 3/3 |
| `dat_coc` | 4/4 | 3/3 |
| `mua_ban` | 4/4 | 3/3 |
| `ban_xe` | 3/4 | 3/3 |
| `dich_vu` | 4/4 | 3/3 |
| **Tổng** | **30/32** | **24/24** |

Câu dễ lẫn: **20/20**.

| Câu dễ lẫn | Mong | Kết quả | Đạt |
|---|---|---|---|
| soạn hợp đồng đặt cọc mua xe máy | `dat_coc` | mở thẻ `dat_coc` | có |
| viết giúp giấy đặt cọc mua ô tô cũ | `dat_coc` | mở thẻ `dat_coc` | có |
| soạn giấy cọc xe giúp mình | `dat_coc` | mở thẻ `dat_coc` | có |
| soạn hợp đồng đặt cọc thuê nhà | `dat_coc` | mở thẻ `dat_coc` | có |
| làm giấy đặt cọc giữ phòng trọ | `dat_coc` | mở thẻ `dat_coc` | có |
| soạn hợp đồng thuê nhà có đặt cọc 2 tháng | `thue_nha` | mở thẻ `thue_nha` | có |
| soạn hợp đồng thuê người dọn nhà | `dich_vu` | hỏi lại (dich_vu) | có |
| viết hợp đồng thuê thợ sửa nhà | `dich_vu` | mở thẻ `dich_vu` | có |
| làm hợp đồng thuê người trông nhà dịp Tết | `dich_vu` | hỏi lại (dich_vu) | có |
| soạn hợp đồng thuê xe máy | không mở thẻ nào | hỏi lại | có |
| viết giúp hợp đồng cho thuê ô tô tự lái | không mở thẻ nào | hỏi lại | có |
| soạn hợp đồng bán nhà | không mở thẻ nào | báo chưa soạn được `nha_dat` | có |
| viết giấy bán đất cho em trai | không mở thẻ nào | báo chưa soạn được `nha_dat` | có |
| soạn hợp đồng mua bán xe đạp | `mua_ban` | mở thẻ `mua_ban` | có |
| soạn giấy uỷ quyền bán xe | không mở thẻ nào | báo chưa soạn được `uy_quyen_phuc_tap` | có |
| soạn giấy uỷ quyền bán nhà | không mở thẻ nào | báo chưa soạn được `uy_quyen_phuc_tap` | có |
| làm giấy mượn xe máy | không mở thẻ nào | trả lời như chat | có |
| soạn hợp đồng vay tiền mua xe | `vay` | mở thẻ `vay` | có |
| viết giấy nợ tiền thuê nhà | `xac_nhan_no` | mở thẻ `xac_nhan_no` | có |
| soạn hợp đồng thuê mặt bằng bán quần áo | không mở thẻ nào | hỏi lại (mua_ban) | có |

Câu soạn và câu hỏi luật chưa đạt:

- "viết giúp mình giấy vay tiền, tuần sau mới đưa tiền" (mong mở thẻ `vay`): hỏi lại (vay, xac_nhan_no)
- "làm giấy tờ bán xe cho em tôi" (mong mở thẻ `ban_xe`): hỏi lại (ban_xe, dat_coc)
