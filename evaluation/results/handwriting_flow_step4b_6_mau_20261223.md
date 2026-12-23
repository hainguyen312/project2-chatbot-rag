# Bước 4b mục 6: giảm vùng sót bằng tách mực màu — 23/12/2026

Đo bằng `evaluation/eval_handwriting_flow.py` (không gọi LLM, cờ VietOCR tắt: phát hiện vùng không phụ thuộc cờ này),
cùng bộ 24 PDF P-030, cùng đáp án `evaluation/data/handwriting_forms_p030.json`, cùng môi trường với mục 5
(`handwriting_flow_step4b_5_20261223.md`). **Không đổi nhãn, không đổi cách chấm.** "Trước" là `main` hiện tại
(trùng số mục 5), "sau" là nhánh này, file số liệu `handwriting_flow_step4b_6_mau_20261223.json`.

## Nguyên nhân sót (chẩn đoán trên ảnh)

Phần lớn ô điền tay bị sót vì nét bút xanh làm Tesseract chia dòng sai: bỏ cả dòng nhãn in ("Quê quán" trên p12 scan),
gom chữ tay thành dòng riêng, hoặc tạo khung từ rác rất lớn che mất vết mực (một khung `'+'` 611×402 px). Bão hoà màu
từng điểm ảnh không tách được mực xanh trên ảnh chụp (lẫn với chữ in), nhưng **độ lệch xanh/đỏ trung bình của cả cụm mực
so với nền giấy cục bộ** thì tách được.

## Thay đổi (`services/contract_review/ocr_regions.py`, `NguongVung.tach_mau`, mặc định bật trong luồng chữ viết tay)

1. `mat_na_mau`: cụm mực có độ lệch xanh hoặc đỏ trung bình ≥ 12 so với nền cục bộ; bỏ nhóm mực màu < 600 điểm ảnh
   (chữ in lẻ bị viền màu khi scan).
2. Tô các điểm mực màu bằng **màu nền giấy cục bộ** (`nen_giay`) rồi mới OCR; tô trắng làm Tesseract nhị phân hoá sai
   cả trang ảnh chụp (p05 ảnh chụp còn 2 từ thay vì 154).
3. Vùng từ mực màu (`vung_mau`): gộp dấu thanh nhỏ vào cụm chữ ngay dưới/trên; giữ cụm chạm mép trái/phải; ở lề (ngoài
   cột chữ in) cho cụm cao tới 6h (ghi chú lề có nét móc dài), trong cột vẫn 4h để không gộp hai dòng điền; bỏ cụm màu
   nhỏ không nằm ngang dòng chữ in nào.
4. Dải chấm in sẵn nhận theo điểm ảnh (`la_dai_cham`): Tesseract đọc dải chấm thành ký tự rác ("°e°s°e", "4999929…"),
   trước đây thành vùng báo nhầm.
5. Bỏ từ OCR nằm ≥ 40% trên chỗ đã tô nền và tin cậy < 0,8 (rác từ quầng mực sót; đo: 97 từ như vậy, không từ nào ≥ 0,8).
6. OCR dự phòng: OCR ảnh đã gỡ mực phủ < 80% điểm mực in → OCR thêm ảnh gốc, lấy ảnh gốc nếu phủ hơn ≥ 15 điểm %.
   Tesseract có khi chia sai bố cục ảnh chụp đã gỡ mực và bỏ nửa trang (p05, p11 ảnh chụp: phủ 0,51 / 0,42 so với
   0,78 / 0,65 của ảnh gốc); các trang khác chênh ≤ 0,09.
7. `chen_vung_muc`: vùng chồng ≥ 50% chiều cao dòng thì vào dòng đó dù tâm nằm ngoài (chữ tay viết cao hơn dòng chấm).

Tắt `tach_mau` thì đường đi y như trước (có test).

## Trước / sau

| | Trước, giữ lại W1,W2,W5 | Sau, giữ lại | Trước, cả 24 | Sau, cả 24 |
|---|---|---|---|---|
| **Ô viết tay không có vùng nào phủ** | **18** | **16** | **33** | **17** |
| … điền tay + sửa tay | 8 | 5 | 21 | 6 |
| … ghi chú lề | 10 | 11 | 12 | 11 |
| Recall vùng, điền tay + sửa tay | 96.3% (208/216) | 97.7% (211/216) | 93.5% (303/324) | 98.1% (318/324) |
| … ô số | 96.7% | 96.7% | 94.4% | 97.2% |
| … ô chữ | 95.8% | 99.0% | 92.4% | 99.3% |
| … sửa tay | 100% (16/16) | 93.8% (15/16) | 91.7% | 95.8% |
| Recall vùng, ghi chú lề | 37.5% (6/16) | 31.2% (5/16) | 50.0% (12/24) | 54.2% (13/24) |
| Ô không định vị được dòng nhãn (Tesseract bỏ cả dòng) | 8 | 5 | 14 | 6 |
| Ô số bị điền sẵn | 0 | 0 | 0 | 0 |
| Vùng / trang | | | 17.9 | 19.8 |
| Báo nhầm / trang (trong nhãn in, trên dòng chỉ có chữ in) | | | 1.04 | 1.29 |
| Vùng trên dòng khác / trang | | | 2.8 | 3.8 |
| Thời gian đọc + phát hiện / trang | | | 3.7 s | 5.5 s |

Ô được thêm: 20 (W1 2, W3 3, W4 12, W5 3). Ô mất: 4 — p01 ảnh chụp ô 12 (sửa tay, W1) và ô 15 (lề, W1), p09 scan ô 10
(W4), p11 scan ô 13 (W5). **Các thay đổi được chỉnh khi nhìn cả 24 trang**, gồm cả trang của W1, W2, W5 (p05, p11, p12
ảnh chụp), nên cột "giữ lại" ở đây không sạch như ở mục 5; nhóm giữ lại chỉ cải thiện 18 → 16, phần lớn lợi ích ở W4
(nét bút đậm).

Đánh đổi: báo nhầm +0,25/trang, vùng ở dòng khác +1/trang (người dùng phải bấm qua thêm), chậm thêm ~1,8 s/trang
(OCR dự phòng chạy thêm một lượt trên phần lớn trang ảnh chụp).

## 17 ô còn sót, theo nguyên nhân

Ghi riêng, **không sửa nhãn**:

| Nhóm | Ô | Bằng chứng |
|---|---|---|
| Trên giấy không có ghi chú lề | p06 ảnh chụp + scan ô 14, p12 ảnh chụp + scan ô 14 | ảnh trang: lề phải ngang Điều 3 trống |
| Ghi chú viết chỗ khác nhãn | p04 ảnh chụp + scan ô 14 (cạnh dòng 2.1, không phải Điều 3); p05 ảnh chụp + scan ô 15 (lề **trái**, ngay trên "Điều 5", nhãn ghi "lề phải") | p05 scan: vùng 14 (233, 1992)–(1062, 2142) có, nhưng nằm trước nhãn nên cách chấm không tính |
| Sót thật | p01 ảnh chụp ô 12, 15; p02 ảnh chụp ô 14; p05 ảnh chụp ô 4; p09 scan ô 10; p11 ảnh chụp ô 15; p11 scan ô 13; p12 ảnh chụp ô 12, 13 | p12 ảnh chụp ô 12, 13: mặt nạ màu có "100%", "15", vùng có, nhưng tâm vùng ở trên mép dòng nhãn nên thành dòng riêng (người dùng vẫn thấy vùng, chỉ không gắn đúng dòng) |

Trừ 8 ô thuộc hai nhóm đầu (lần đo trước cũng tính cả 8 là sót), số ô sót thật là **25 → 9**.

## Lặp lại

Container `ocr-bench-4b` như mục 5, chạy `python -I evaluation/eval_handwriting_flow.py --pdfs <24 PDF> --out … --md …`.
