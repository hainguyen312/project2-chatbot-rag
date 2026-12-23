# Bước 4b mục 5: luồng chữ viết tay đầu cuối trên 24 PDF thật — 23/12/2026

Đo đúng đường sản phẩm, không gọi LLM (`evaluation/eval_handwriting_flow.py`):
PDF → `handwriting.doc_tai_lieu` (Tesseract `vie` 5.5 trên server, 2380 px, phát hiện vùng, ảnh cắt JPEG) →
`handwriting.goi_y` (VietOCR ONNX fp16 tinh chỉnh, onnxruntime 1.32 CPU; chỉ khi bật `DOC_REVIEW_HANDWRITING_OCR`) →
luật điền sẵn của trình duyệt (`frontend/src/lib/handwriting.ts` `dienSan`).

Bộ đo: 24 PDF của P-030 (12 trang mẫu × scan CamScanner / ảnh chụp điện thoại, 5 người viết), đáp án bán tổng hợp
`evaluation/data/handwriting_forms_p030.json` (giá trị bịa). Ảnh/PDF không nằm trong repo. P-030 đã dùng W3, W4 để chọn
checkpoint VietOCR, nên số chính là nhóm **giữ lại W1, W2, W5**; cột cả 24 PDF lạc quan hơn.
Ghép ô với vùng như mục 2b: ô tìm được dòng nhãn → vùng trên dòng đó kết thúc sau nhãn; không tìm được → vùng nằm giữa
hai dòng mẫu lân cận ("ghép theo vị trí", có thể dính vùng của ô bên cạnh).

Môi trường: container `python:3.12.16-slim-trixie`, tesseract 5.5.0-1+b1, tesseract-ocr-vie 1:4.1.0-2, numpy 2.5.5,
onnxruntime 1.32.0 (đúng `requirements.lock.txt`), 4 CPU.

## Chính sách điền sẵn: trước và sau

Lần đo đầu với chính sách của mục 3 (ô chữ điền sẵn khi xác suất ký tự thấp nhất ≥ 0,15) **không qua cổng "ô số bị
điền sẵn = 0"**: VietOCR đọc chữ số viết tay thành chữ cái, chữ đọc ra không có dạng số nên lọt qua luật "ô số không
điền sẵn" ("8%" → "sé p", "25/8/2025" → "đề tiểu", "15" → "tổ", "0,6%" → "%"). Thêm vùng `khong_doc_duoc` cả dòng
(Tesseract bỏ hẳn dòng) được điền phần chữ in mà mất số tay cùng dòng ("Lãi chậm thanh toán mỗi" cho dòng có "0,9%":
bấm xác nhận là mất con số).

Chính sách mới (`services/contract_review/vietocr.py` `to_suggestion`): ô chữ chỉ điền sẵn khi min ≥ 0,5 (trùng ngưỡng
"đọc kém" đã có), có ít nhất 2 chữ cái, vùng không phải `khong_doc_duoc`; chữ có "%" tính là ô số. **Chọn trên W3, W4**
(4 chính sách thử, chọn chính sách chặt nhất không mất ô chữ điền đúng nào trên W3, W4); quy tắc `khong_doc_duoc` có lý do
riêng ở trên và trên W3, W4 không có ô điền đúng nào thuộc loại vùng này, nhưng ví dụ "Lãi chậm thanh toán" là của W2
(nhóm giữ lại) nên số giữ lại của quy tắc này không còn hoàn toàn sạch.

| Bật cờ VietOCR | Trước (min ≥ 0,15), giữ lại | Sau, giữ lại | Trước, cả 24 | Sau, cả 24 |
|---|---|---|---|---|
| Ô số bị điền sẵn (sau luật trình duyệt) | **15** | **0** | **21** | **0** |
| … ô tìm được dòng nhãn | 3 | 0 | 8 | 0 |
| … ô ghép theo vị trí | 12 | 0 | 13 | 0 |
| Ô chữ được điền sẵn | 60 | 14 | 83 | 23 |
| … đúng hoàn toàn | 7 | 6 | 12 | 11 |
| … CER trung vị của giá trị điền sẵn | 39% | 11% | 29% | 4% |
| Vùng ngoài ô đáp án được điền sẵn (có dạng số) | – | – | 28 (0) | 8 (0) |

Ô chữ điền sẵn đúng mất 1 (min 0,47). Ô chữ không điền sẵn thì người dùng gõ; gợi ý vẫn hiện cạnh ô.

## Bảng chính (chính sách mới)

Phát hiện vùng và "lọt" không phụ thuộc cờ VietOCR (cờ chỉ thêm gợi ý); hai lần chạy tắt/bật cho cùng số.

| | Giữ lại W1, W2, W5 | Cả 24 PDF |
|---|---|---|
| Recall vùng, ô điền tay + sửa tay | 96.3% (208/216) | 93.5% (303/324) |
| … ô số | 96.7% (116/120) | 94.4% (170/180) |
| … ô chữ | 95.8% (92/96) | 92.4% (133/144) |
| … điền tay, scan | 96.0% (96/100) | 92.0% (138/150) |
| … điền tay, ảnh chụp | 96.0% (96/100) | 95.3% (143/150) |
| … sửa tay | 100.0% (16/16) | 91.7% (22/24) |
| Recall vùng, ghi chú lề | 37.5% (6/16) | 50.0% (12/24) |
| Vùng / trang | | 17.9 |
| Báo nhầm / trang (trong nhãn in của dòng ô, trên dòng chỉ có chữ in) | | 1.04 |
| Vùng trên dòng khác (chữ ký, số trang, chữ viết thêm) / trang | | 2.8 |
| **Ô viết tay không có vùng nào phủ** (mục tiêu 0) | 18 | 33 |
| … điền tay + sửa tay | 8 | 21 |
| … tìm được dòng nhãn, có chữ Tesseract đi vào văn bản như chữ in | 2 | 7 |
| … không định vị được dòng nhãn (Tesseract bỏ cả dòng) | 8 | 14 |
| **Ô số bị điền sẵn** (phải 0), backend / sau luật trình duyệt | 0 / 0 | 0 / 0 |
| CER ô chữ, tắt cờ: chữ Tesseract hiện cạnh ô (tham khảo) | 98% | 98% |
| CER ô chữ, bật cờ: gợi ý, không có thì chữ Tesseract (tham khảo) | 51% | 46% |
| CER ô chữ: gợi ý trên ảnh cắt JPEG (sản phẩm) / trên ảnh trang gốc | 51% / 50% | 46% / 45% |

CER lấy vùng gần đáp án nhất trên dòng ô (lạc quan, như P-030 `browser_suggest.py`), chặn trên 100%.

Thời gian mỗi trang (4 CPU): đọc + phát hiện vùng 3,8–4,0 s; gợi ý VietOCR 346 ms/vùng (408 vùng, khoảng 6 s/trang),
chạy khi trình duyệt gọi `/regions/suggestions` sau khi màn xác nhận đã hiện.

## Viết tay lọt: chưa đạt mục tiêu 0

Trong 7 ô (cả 24 PDF) có chữ Tesseract đi vào văn bản như chữ in, 6 ô chỉ là ký tự rác (`®`, `⁄`, `" —`, `; 9)`), 1 ô có
dạng số (`4..5` thay cho `15`, W1 p02 scan). Phần còn lại không có chữ của ô trong văn bản. Nghĩa là rủi ro chính của ô
không có vùng là **mất giá trị lặng lẽ**: LLM thấy chỗ trống và có thể báo "thiếu" (thiếu sót), không phải kết luận
"trái luật" dựa trên số tay chưa xác nhận. Các ô này không được ràng buộc của mục 4 bảo vệ (không có vùng thì không có
`chua_xac_nhan`). Ghi chú lề là phần yếu nhất (recall 37,5% trên nhóm giữ lại), như P-030 ADR 006.

Giảm số ô không có vùng cần cải thiện bước phát hiện (mục 2), không thuộc mục 5.

## Giấy phép model

Model VietOCR tinh chỉnh trên dữ liệu có UIT-HWDB: chỉ dùng học thuật, phi thương mại (P-030 ADR 006). Model không
commit, không nằm trong image; production mount chỉ đọc qua `VIETOCR_MODEL_DIR`. Cờ `DOC_REVIEW_HANDWRITING_OCR` mặc
định tắt.
