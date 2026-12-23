# Bước 4b mục 2a: chọn engine OCR chữ in cho phát hiện vùng viết tay (22/12/2026)

Bộ đo: 24 PDF thật của P-030 (12 trang mẫu × scan CamScanner / ảnh chụp điện thoại, người viết W1–W5), đáp án bán tổng hợp
`evaluation/data/handwriting_forms_p030.json` (P-030 origin/develop, eval/ocr/forms, giá trị bịa). PDF không nằm trong repo.
Phát hiện vùng: `services/contract_review/ocr_regions.py` (port `detect.ts` P-030, ngưỡng mặc định của P-030), chấm như P-030
`real.bench.test.ts`. Môi trường: container thử `python:3.12.16-slim-trixie` (cùng base backend), 4 CPU.

- Tesseract 5.5.0, `tesseract-ocr-vie` 1:4.1.0-2 (Debian; sha256 vie.traineddata `79df64ca…`), `--psm 3`, TSV theo từ.
- PaddleOCR 3.8.0 / paddlepaddle 3.3.1, `lang="vi"` → PP-OCRv6_medium_det/rec, `return_word_box=True`, `enable_mkldnn=False`
  (bật oneDNN thì lỗi PIR); điểm tin cậy chỉ có theo dòng.
- "1190 / 0,6" = ảnh rộng 1190 px (như P-030 prod), ngưỡng tin cậy 0,6. Tín hiệu mực màu bật (tắt thì recall đổi ≤ 1 ô, trừ Paddle).

| | Tess 1190 / 0,6 | Tess 1190 / 0,85 | Tess 2380 / 0,6 | Tess 2380 / 0,85 | Paddle 1190 / 0,6 | Paddle 1190 / 0,95 |
|---|---|---|---|---|---|---|
| Ô tìm được dòng nhãn | 294/348 | 294/348 | 269/348 | 269/348 | 277/348 | 277/348 |
| Recall fill, cả 24 PDF | 88.0% (220/250) | 89.6% (224/250) | 95.6% (217/227) | 96.0% (218/227) | 66.1% (160/242) | 96.3% (233/242) |
| Recall fill, giữ lại W1,W2,W5 | 85.0% (136/160) | 87.5% (140/160) | 97.2% (137/141) | 97.2% (137/141) | 69.8% (125/179) | 97.2% (174/179) |
| Recall mọi ô, giữ lại W1,W2,W5 | 81.9% (154/188) | 84.0% (158/188) | 94.0% (158/168) | 94.0% (158/168) | 66.2% (135/204) | 92.6% (189/204) |
| Recall edit | 81.8% (18/22) | 81.8% (18/22) | 90.9% (20/22) | 90.9% (20/22) | 57.1% (8/14) | 100.0% (14/14) |
| Recall margin | 54.5% (12/22) | 54.5% (12/22) | 60.0% (12/20) | 60.0% (12/20) | 19.0% (4/21) | 23.8% (5/21) |
| Recall fill/scan | 89.4% (110/123) | 90.2% (111/123) | 96.6% (114/118) | 96.6% (114/118) | 80.5% (99/123) | 98.4% (121/123) |
| Recall fill/phone | 86.6% (110/127) | 89.0% (113/127) | 94.5% (103/109) | 95.4% (104/109) | 51.3% (61/119) | 94.1% (112/119) |
| Recall fill/số | 86.5% (115/133) | 89.5% (119/133) | 95.9% (117/122) | 95.9% (117/122) | 76.1% (102/134) | 98.5% (132/134) |
| Recall bảo thủ fill (ô không thấy nhãn = sót) | 73.3% (220/300) | 74.7% (224/300) | 72.3% (217/300) | 72.7% (218/300) | 53.3% (160/300) | 77.7% (233/300) |
| Recall bảo thủ fill, giữ lại | 68.0% (136/200) | 70.0% (140/200) | 68.5% (137/200) | 68.5% (137/200) | 62.5% (125/200) | 87.0% (174/200) |
| Báo nhầm / trang | 1.17 | 1.75 | 0.67 | 1.12 | 3.62 | 3.88 |
| Dòng chỉ có chữ in bị đánh dấu | 12.1% (11/91) | 18.7% (17/91) | 5.6% (5/90) | 14.4% (13/90) | 57.3% (55/96) | 71.9% (69/96) |
| Vùng / trang | 13.6 | 14.9 | 14.5 | 15.5 | 13.6 | 17.9 |
| Sai khác chữ in (edit/độ dài, dòng in) | 0.9% | 0.9% | 1.3% | 1.3% | 15.8% | 15.8% |
| Giây OCR / trang (4 CPU) | 1.1 | 1.1 | 3.1 | 3.1 | 27.8 | 27.8 |

Cách đọc:
- "Recall" = ô tìm được dòng nhãn in và có vùng sau nhãn (định nghĩa của P-030). "Recall bảo thủ" tính ô không tìm được dòng nhãn
  là sót: phần lớn là dòng gần như toàn chữ tay bị Tesseract bỏ hẳn (vd p01_scan "Hôm nay, …", "Bằng chữ: …").
- "Giữ lại W1, W2, W5": P-030 dùng W3, W4 chọn checkpoint VietOCR; ngưỡng phát hiện vùng của P-030 thì đã chọn khi xem số
  của mọi người viết (ADR 006), nên với phát hiện vùng đây không phải tập kiểm sạch.
- Báo nhầm = vùng nằm hẳn trong nhãn in của dòng ô hoặc trên dòng chỉ có chữ in.

Kết luận: chọn **Tesseract `vie`**. PaddleOCR đọc chữ in tiếng Việt sai 15,8% (ra "DÖNG", "DIËN"), 87/87 báo nhầm là
"chữ lạ", đánh dấu 57–72% dòng chỉ có chữ in, và chậm gấp 9–25 lần. Paddle 2380 px không chạy (ước ~2 phút/trang).
Hạn chế lớn nhất còn lại của Tesseract: dòng toàn chữ tay bị bỏ hẳn khỏi kết quả (recall bảo thủ ~72%) — cần xử lý ở 2b.
