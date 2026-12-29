# Đọc và xác nhận chữ viết tay: trước và sau (29/12/2026)

- **Mô hình**: VietOCR fine-tune, ONNX fp16 (`encoder.fp16.onnx`, `decoder.fp16.onnx`, mã băm khớp `vietocr.py`); chữ in: Tesseract 5.5.0, gói `vie`.
- **Dữ liệu**: 24 trang P-030 (12 bản CamScanner, 12 ảnh chụp điện thoại, 324 ô điền hoặc sửa tay, 24 ghi chú viết thêm), cộng `p03_phone.pdf` và
  `CamScanner_trang_03.pdf`. Giá trị trong các file là bịa. File, ảnh cắt và chữ đọc được không nằm trong repo.
- **Cách chạy**: container tạm, không mạng, từ image backend dựng bằng `Dockerfile` của repo, mã nguồn và mô hình mount chỉ đọc.
  Lệnh: `evaluation/eval_handwriting_confirm.py doc` rồi `cham`. "Trước" là `main` ở `3e5f614`.

| Chỉ số | Trước | Sau |
|---|---|---|
| Từ in đọc được, `p03_phone` (tin cậy từ 0,6) | 9 (1) | 134 (109) |
| Từ in đọc được, `CamScanner_trang_03` (tin cậy từ 0,6) | 159 (117) | 125 (115) |
| Từ tin cậy từ 0,6, trung bình 24 trang | 101,9 | 108,2 |
| Tìm ra ô viết tay | 318/324 (98,1%) | 324/324 (100%) |
| Tìm ra ghi chú viết thêm | 13/24 | 13/24 |
| Vùng mỗi trang | 19,8 | 14,7 |
| Vùng nhầm mỗi trang (nhãn in, dòng chỉ có chữ in) | 1,29 | 0,04 |
| Vùng khác mỗi trang (gạch, chữ ký) | 3,75 | 0,46 |
| Ảnh cắt có thêm nét của dòng khác, 24 trang | 276/475 (máy đếm) | 4/353 (soát mắt) |
| … `p03_phone` | 9/11 (máy đếm) | 0/15 (soát mắt) |
| … `CamScanner_trang_03` | 9/18 (máy đếm), chủ dự án đếm 7/18 | 0/15 (soát mắt) |
| Ảnh cắt mất dấu hoặc mất nét do cắt, 24 trang | 52/475 (máy đếm) | 0/353 (soát mắt) |
| Ô số: máy đọc đúng hoàn toàn | 48/175 (27,4%) | 72/180 (40,0%) |
| Ô chữ: máy đọc đúng hoàn toàn | 24/143 (16,8%) | 37/144 (25,7%) |
| Ô số được điền sẵn, đúng hoàn toàn | không điền | 72/180 (40,0%) |
| Ô chữ được điền sẵn, đúng hoàn toàn | không điền | 37/144 (25,7%) |
| Ô số sai mà kiểm tra chéo không báo | chưa có | 41/108 (38,0%) |
| Ô chữ sai mà kiểm tra chéo không báo | chưa có | 67/107 (62,6%) |
| Ô số đúng mà vẫn bị báo | chưa có | 9/72 |
| Đọc và tìm vùng, giây mỗi trang | 7,6 | 7,0 |
| Đọc chữ tay, giây mỗi trang | 12,9 | 9,2 |

## Đọc bảng này thế nào

- **Phần lớn ô điền sẵn là sai** (60% ô số, 74% ô chữ), và 108 ô sai trong số đó không có cảnh báo nào. Người dùng phải so từng ô với ảnh.
- Luật tách dòng được chỉnh khi nhìn chính 26 trang này, nên số "sau" không phải số trên dữ liệu chưa thấy; bản scan khác có thể kém hơn.
- Số "trước" của ảnh cắt do máy đếm (nét ngoài dòng, nét nằm ngoài khung), số "sau" do người soát 383 ảnh. Hai cách đếm khác nhau.
- 4 ảnh còn nét dòng khác đều ở trang 8: "mại" của dòng trên viết chồng lên chữ T của "Tinh" ở dòng dưới. Không tách chắc được nên giữ nét ở cả hai ảnh.
  Ở trang 9, "đồng" viết xuống dưới cuối phần bằng chữ thuộc cùng một giá trị nên nằm chung ảnh, không tính.
- Một số ảnh còn sót mẩu nhãn in nhỏ ("(1)", "ty") cạnh dòng viết tay. Chữ sát mép giấy bị cụt ngay từ bản chụp.
- `CamScanner_trang_03` giảm tổng số từ in: phần giảm chủ yếu là từ rác Tesseract đọc từ nét bút; từ tin cậy 117 xuống 115.
- Giá trị trong bộ đo là bịa nên mã số thuế thường sai chữ số kiểm tra. Bỏ riêng cảnh báo này: ô số sai không báo là 43/108, ô số đúng bị báo là 3/72.
- Thời gian đo trên cùng máy với production: "trước" chạy 4 container song song, "sau" chạy 2, nên phần nhanh hơn không hoàn toàn do mã mới
  (một lần đo giữa chừng với 4 container: 7,2 và 9,5 giây).
