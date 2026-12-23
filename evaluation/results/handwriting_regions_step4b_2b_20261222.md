# Bước 4b mục 2b: phát hiện vùng trên server (Tesseract `vie`, 2380 px, ngưỡng tin cậy 0,6) — 22/12/2026

Cùng bộ đo và cách chấm như [mục 2a](handwriting_regions_step4b_2a_20261222.md). Thêm hai dấu hiệu dùng điểm ảnh của trang
(`services/contract_review/ocr_regions.py`):

- **mực chưa đọc** (`khong_doc_duoc`): cụm mực không nằm trong khung từ OCR nào, gom theo dòng, chèn vào văn bản thành
  `[không đọc được]` ở đúng dòng. Tesseract hay bỏ hẳn dòng gần như toàn chữ tay; trước đây phần đó mất lặng lẽ.
- **gạch xoá** (`gach_xoa`): đoạn mực liền trên một hàng giữa khung từ ≥ 0,8 bề rộng.

"Recall tổng" = ô tìm được dòng nhãn và có vùng sau nhãn, **cộng** ô không tìm được dòng nhãn nhưng có vùng nằm (theo y) giữa
hai dòng mẫu lân cận đã tìm thấy và không nằm trên chúng (thứ tự dòng mẫu: `dong_mau` trong đáp án). Đây là số chính của 2b:
ô có dòng nhãn bị OCR bỏ mất vẫn phải được hỏi lại.

| | Gốc (2a) | + gạch xoá | + mực chưa đọc (chọn) | Cả hai |
|---|---|---|---|---|
| Recall tổng, mọi ô, cả 24 PDF | 78.2% (272/348) | 78.2% (272/348) | 90.5% (315/348) | 90.5% (315/348) |
| Recall tổng, mọi ô, giữ lại W1,W2,W5 | 75.9% (176/232) | 75.9% (176/232) | 92.2% (214/232) | 92.2% (214/232) |
| Recall tổng fill | 79.3% (238/300) | 79.3% (238/300) | 93.7% (281/300) | 93.7% (281/300) |
| Recall tổng fill, giữ lại W1,W2,W5 | 77.0% (154/200) | 77.0% (154/200) | 96.0% (192/200) | 96.0% (192/200) |
| Recall tổng fill/số | 82.7% (129/156) | 82.7% (129/156) | 94.9% (148/156) | 94.9% (148/156) |
| Recall tổng fill/scan | 77.3% (116/150) | 77.3% (116/150) | 92.0% (138/150) | 92.0% (138/150) |
| Recall tổng fill/phone | 81.3% (122/150) | 81.3% (122/150) | 95.3% (143/150) | 95.3% (143/150) |
| Recall tổng edit | 91.7% (22/24) | 91.7% (22/24) | 91.7% (22/24) | 91.7% (22/24) |
| Recall tổng margin | 50.0% (12/24) | 50.0% (12/24) | 50.0% (12/24) | 50.0% (12/24) |
| Recall trên ô tìm được nhãn (định nghĩa P-030), mọi ô | 92.6% (249/269) | 92.6% (249/269) | 93.0% (252/271) | 93.0% (252/271) |
| Báo nhầm / trang | 0.67 | 0.88 | 1.04 | 1.25 |
| Dòng chỉ có chữ in bị đánh dấu | 5.6% (5/90) | 8.9% (8/90) | 5.6% (5/90) | 8.9% (8/90) |
| Vùng / trang | 14.5 | 14.8 | 17.9 | 18.1 |

Thời gian mỗi trang (4 CPU): OCR 3.6 s, xử lý điểm ảnh 0.48 s.

Vùng "mực chưa đọc" ở cấu hình chọn: 133 vùng; 87 nằm trên dòng không khớp nhãn nào. Xem ảnh cắt
44 vùng loại này ở 12 trang đầu: phần lớn là **cả dòng ô** (nhãn in + chữ tay) bị Tesseract bỏ hẳn, chữ ký, ghi chú viết thêm;
báo nhầm thấy được là vài dòng chữ in nhỏ/nghiêng bị bỏ ("(15) Ghi chú tay ở lề phải…", "ĐẠI DIỆN BÊN A", "5.2. Lãi chậm…").
Báo nhầm tăng 0,67 → 1,04/trang chủ yếu ở phần nhãn của dòng ô: số thứ tự "(n)" in cỡ 7 của mẫu (Tesseract bỏ, mực còn).

Quyết định:
- Bật "mực chưa đọc" (recall tổng mọi ô 78,2% → 90,5%; giữ lại W1,W2,W5: 75,9% → 92,2%).
- **Tắt gạch xoá** (`bat_gach=False`): không thêm ô nào, báo nhầm 0,67 → 0,88/trang. Lý do đo được: chỉ ~8/20 ô sửa tay có
  đoạn mực liền ≥ 0,7 bề rộng từ (Tesseract gộp hoặc đọc hỏng số bị gạch nên khung từ lệch nét gạch), 1,8% từ in cũng vượt.
  Các dấu hiệu khác đã bắt 22/24 ô sửa tay.
- Hạn chế còn lại: dòng bị bỏ hẳn thì cả nhãn in cũng thành `[không đọc được]` (mất chữ in của dòng đó); ghi chú lề recall 50%.

