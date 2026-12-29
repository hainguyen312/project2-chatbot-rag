# Bật đọc chữ viết tay (VietOCR) ở production

Bật lên thì màn xác nhận chữ viết tay (rà soát hợp đồng và sửa file) **điền sẵn** chữ máy đọc vào từng ô; người dùng vẫn phải bấm xác nhận
từng ô. Tắt thì ô để trống như hiện nay, không báo lỗi. Tài liệu này **chưa được chạy ở production**.

> **Giấy phép: chỉ dùng cho học thuật, phi thương mại.** Trọng số gốc VietOCR không ghi giấy phép; bản tinh chỉnh huấn luyện thêm trên
> UIT-HWDB, bộ dữ liệu chỉ cho nghiên cứu (P-030 ADR 006). Nếu trang web có thu phí, có quảng cáo, hoặc phục vụ việc kinh doanh thì
> **không bật**. Không đưa hai file mô hình lên git, lên image hay cho người khác tải.

## Biết trước khi bật

- Phần lớn ô máy điền sẵn là **sai** và kiểm tra chéo không bắt được hết (`evaluation/results/handwriting_confirm_20261229.md`). Người dùng
  phải nhìn ảnh rồi mới bấm [Đúng].
- Ảnh không rời máy chủ: mô hình chạy trong container backend, bằng CPU, khoảng 0,6 giây mỗi ô khi máy rảnh.
- Cờ có tác dụng với **mọi người dùng**, không giới hạn theo uid.

| Biến | Giá trị | Ghi chú |
|---|---|---|
| `DOC_REVIEW_HANDWRITING_OCR` | `1` | Cần `DOC_REVIEW_V2` và `DOC_REVIEW_HANDWRITING` đang bật (production mặc định bật) |
| `VIETOCR_MODEL_HOST_DIR` | đường dẫn **tuyệt đối** tới thư mục chứa hai file | Compose mount chỉ đọc vào `/models/vietocr`. Bỏ trống thì trỏ vào thư mục trong bản clone deploy, nơi không có file |

Cách vào **[deploy]** và bốn dòng đặt `$D`, `$C`: `BAT-SOAN-THAO.md` mục "Chạy lệnh ở đâu" và "Chuẩn bị". Không mở Docker Desktop.

## Bước 1. Chép mô hình

**[deploy]** Tạo thư mục ngoài bản clone rồi chép (77 MB):

```bash
M=/home/deploy/deploy/models/vietocr
mkdir -p $M
cp /mnt/c/Users/Admin/Desktop/project2-chatbot-rag/models/vietocr/{encoder,decoder}.fp16.onnx $M/
chmod 755 /home/deploy/deploy/models $M && chmod 644 $M/*.onnx
```

Kiểm mã băm. Phải ra đúng hai chữ `OK`:

```bash
cd $M && sha256sum -c <<'EOF'
8331208b253aad2323e55063617d6e463b44d05dd970796bd7a8d0e178d1a8c5  encoder.fp16.onnx
c186e7d73dbaf477f2e0fc14bfd906faab0fca017197d5d4672e7cd489e48361  decoder.fp16.onnx
EOF
cd ~
```

Lệch thì **dừng**, chép lại từ đầu. Không sửa mã băm trong `services/contract_review/vietocr.py`.

## Bước 2. Bật

1. **[deploy]** `nano /home/deploy/apps/chatbot/.env.prod`, thêm:

   ```
   DOC_REVIEW_HANDWRITING_OCR=1
   VIETOCR_MODEL_HOST_DIR=/home/deploy/deploy/models/vietocr
   ```

2. **[deploy]** Tạo lại backend, không build. Trang gián đoạn khoảng 1–2 phút:

   ```bash
   $C up -d --no-build backend && $C ps backend
   ```

   Chờ tới khi cột STATUS ghi `healthy`.

## Bước 3. Kiểm tra

1. **[deploy]** Container thấy file, đọc được, và mô hình nạp được. Phải in `True`:

   ```bash
   $C exec -T backend python -c "from services.contract_review import vietocr; print(vietocr.san_sang())"
   ```

   In `False` thì xem lý do (thiếu file, sai mã băm, không có quyền đọc):

   ```bash
   $C exec -T backend python -c "from services.contract_review import vietocr; vietocr.load()"
   $C exec -T backend ls -l /models/vietocr
   ```

   Container chạy bằng user số 10001, nên mọi người phải đọc được file (`644`) và vào được các thư mục cha. Nếu `/home/deploy` chặn người khác
   thì Docker vẫn mount được; chỉ quyền của chính thư mục `vietocr` và hai file là quan trọng.
2. Trên web, gửi một bản scan **giá trị bịa** ở "Rà soát hợp đồng". Ô phải hiện "Đang đọc..." rồi có chữ, kèm "Máy đọc, chưa xác nhận".
3. Bấm [Đúng] một ô, để nguyên các ô khác, bấm [Lưu 1 chỗ]: dòng đếm là "Đã xác nhận 1/y". Rà soát tiếp thì các ô chưa bấm vẫn là chỗ
   trống, kết quả không được nhắc tới chữ máy đọc ở các ô đó.
4. **[deploy]** Chữ vừa đọc không được có trong log: `$C logs --since 15m backend | grep -c '<một giá trị vừa gõ>'` phải ra `0`.
5. **[deploy]** Bộ nhớ: `docker stats --no-stream chatbot-backend-1`. Backend có trần 6 GB.

## Tắt lại

**[deploy]** Sửa `DOC_REVIEW_HANDWRITING_OCR=0` trong `.env.prod` rồi:

```bash
$C up -d --no-build backend && $C ps backend
```

Ô viết tay trở lại để trống, người dùng tự gõ. Không cần xoá file mô hình, không cần build lại giao diện. Bản nháp đang mở lúc tạo lại backend sẽ mất;
người dùng nhận câu báo gửi lại file.
