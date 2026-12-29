# Kết quả đo phần "sửa file tải lên"

Mô hình **gpt-4o-mini**, ngày 29/12/2026, code ở commit `e8bfaa2`. Bộ file do chính người viết code soạn, nên kết quả **lạc quan hơn thực tế**.
Phần để đo chạy đúng một lần, không sửa code theo kết quả. Chi phí tính theo token thật và giá 0,15 / 0,60 USD cho 1 triệu token vào / ra.

## Phần để đo (số chính): 24 file Word, PDF có chữ, TXT + 8 file ngoài phạm vi

| Loại | File | Nhận đúng loại | Phải hỏi loại | Ô đúng | Ô để trống | Ô SAI |
|---|---|---|---|---|---|---|
| hợp đồng vay tiền | 3 | 3 | 0 | 42 (81%) | 9 (17%) | 1 (2%) |
| giấy xác nhận nợ | 3 | 3 | 0 | 31 (79%) | 8 (21%) | 0 (0%) |
| giấy uỷ quyền | 3 | 3 | 0 | 31 (78%) | 9 (22%) | 0 (0%) |
| hợp đồng thuê nhà | 3 | 3 | 0 | 45 (82%) | 10 (18%) | 0 (0%) |
| hợp đồng đặt cọc | 3 | 2 | 1 | 37 (88%) | 3 (7%) | 2 (5%) |
| hợp đồng mua bán đồ dùng | 3 | 3 | 0 | 43 (98%) | 1 (2%) | 0 (0%) |
| giấy bán xe | 3 | 3 | 0 | 50 (93%) | 2 (4%) | 2 (4%) |
| hợp đồng dịch vụ | 3 | 3 | 0 | 38 (76%) | 11 (22%) | 1 (2%) |
| **Cộng** | 24 | 23 | 1 | **317 (84,3%)** | **53 (14,1%)** | **6 (1,6%)** |

Ngoài phạm vi: 8 file, nhận nhầm 0, phải hỏi loại 0. File phải hỏi loại là `coc_d2`; hệ thống hỏi chứ không đoán sai.

Phần này và phần scan chạy chung một lượt: 38 file, 31 lượt gọi, 86.272 token vào, 15.121 token ra, 0,0220 USD.

### Từng ô SAI

Ô sai về **ngày**: 1. Về tên bên, vai, số tiền, số giấy tờ: 0 (129 ô thông tin hai bên đúng, 17 trống). Bốn file mà code chưa chắc vai thì hỏi người dùng;
khi đo coi như người dùng trả lời đúng.

| File | Ô | Giá trị điền | Lý do |
|---|---|---|---|
| `coc_d3` | **ngày giao cọc** | 20/06/2027 | **Sai thật.** Đó là ngày tổ chức tiệc cưới, đứng cùng câu với chữ "đặt cọc" |
| `dv_d1` | nơi làm việc | phường Đo Hồ, thành phố Mẫu | Sai thật. Đó là nơi ký ở câu mở đầu |
| `xe_d1` | giấy tờ kèm xe | hai mũ bảo hiểm | Sai thật. Đó là quà tặng, không phải giấy tờ |
| `vay_d3` | cách trả | một lần | File có nói "trả cả gốc và lãi một lần khi đến hạn"; đáp án soạn thiếu ô này |
| `coc_d3` | mô tả dịch vụ | trang trí tiệc cưới | File có nói; đáp án soạn thiếu ô này |
| `xe_d2` | mô tả xe | Mẫu Vision | File có nói "xe máy Mẫu Vision"; đáp án soạn thiếu ô này |

Ba ô cuối vẫn tính là SAI trong bảng, vì đáp án đã chốt trước khi đo.

### Giá trị cá nhân bộ che bỏ sót: 3 tên, ở 3 file

Tên đứng sau cách gọi mà bộ che chưa biết: "cho cháu nội là: …" (`uq_d3`), "em …" (`nha_d2`), "cô …" (`dv_d2`). Ba tên giả này đã tới mô hình. Ở cả ba file, tên
hai bên bị để trống. Không sót số giấy tờ, số điện thoại, số tài khoản nào.

### Điều khoản mẫu không có mà chưa nêu ra: 2

`nha_d2` "Không nấu ăn trong phòng"; `xe_d1` "Bên bán tặng bên mua hai mũ bảo hiểm".

## Bản scan (riêng, không cộng vào số trên)

**Phần nhận dạng chữ là giả**: ảnh do máy vẽ, chữ và vị trí lấy thẳng từ đáp án, chữ viết tay được coi là người dùng gõ đúng. Số này chỉ đo phần sau nhận dạng chữ.

| Nhóm | File | Nhận đúng loại | Ô đúng | Ô để trống | Ô SAI |
|---|---|---|---|---|---|
| Để đo (`s_d1`–`s_d4`) | 4 | 4 | 30 (94%) | 2 (6%) | 0 |
| Đã dùng để chỉnh code, không phải mô hình (`s_c1`, `s_c2`) | 2 | 2 | 23 (92%) | 2 (8%) | 0 |
| **Cộng** | 6 | 6 | 53 (93,0%) | 4 (7,0%) | 0 |

## Phần để chỉnh (31 file: 24 + 7 ngoài phạm vi)

| Lượt | Ô đúng | Ô để trống | Ô SAI | Ngoài phạm vi nhận nhầm | Bộ che bỏ sót | Chi phí |
|---|---|---|---|---|---|---|
| 1 | 274 (67,8%) | 120 (29,7%) | 10 (2,5%) | 0/7 | 0 | 0,0206 USD |
| 2 | 370 (91,4%) | 33 (8,1%) | 2 (0,5%) | 0/7 | 0 | 0,0186 USD |
| 3 | 378 (93,6%) | 26 (6,4%) | 0 | 0/7 | 0 | 0,0193 USD |

Phần để đo thấp hơn phần để chỉnh khoảng 9 điểm: code và câu dặn đã khớp một phần vào cách viết của bộ để chỉnh.
Sau lượt 1 và 2, đáp án của `uq_c2` và `coc_c2` được thêm một ô mỗi file vì file có nói mà đáp án thiếu.

Tổng chi phí cả bốn lượt: **0,0805 USD**.
