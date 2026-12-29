# Bộ file giả cho phần "sửa file tải lên"

Người viết code tự soạn, mọi tên, số giấy tờ, địa chỉ là giả. Vì vậy số đo ở đây lạc quan hơn file thật.

| File | Dùng để | Gồm |
|---|---|---|
| `chinh.txt` | Chỉnh code | 24 file (8 loại × 3) + 7 ngoài phạm vi |
| `do.txt` | Đo, không chỉnh theo | 24 file (8 loại × 3) + 8 ngoài phạm vi |
| `scan.txt` | Bản scan giả | `s_c*` để chỉnh, `s_d*` để đo. Báo số riêng |

Mỗi file mở đầu bằng `### mã | loại | dạng`. `{mã_ô:chữ trong file}` là đáp án của một ô. Trong bản scan, `[[tay]]` là chữ viết tay, `[[bo]]` là chỗ
người dùng bỏ qua. Cách đọc nằm trong `bo_file.py`.

Bản scan được vẽ thành ảnh và OCR là giả: phần nhận dạng chữ của Tesseract không được đo ở đây.

Sửa một file dạng pdf thì in lại (cần Chrome và Node, chạy ở thư mục gốc):

    python -c "import json; from evaluation.drafting_import import bo_file as B; print(json.dumps([{'ma': t.ma, 'chu': t.chu} for p in ('chinh', 'do') for t in B.doc(p) if t.dang == 'pdf']))" | node evaluation/drafting_import/in_pdf.mjs

Chạy đo: xem đầu file `evaluation/eval_drafting_import.py`. Chỉ `--that` là tốn phí.
