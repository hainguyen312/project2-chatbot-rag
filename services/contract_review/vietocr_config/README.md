# Cấu hình VietOCR (vgg_transformer)

`base.yml` và `vgg-transformer.yml` là bản sao nguyên văn từ repo [pbcquoc/vietocr](https://github.com/pbcquoc/vietocr) ở thẻ
`v0.3.2` (giấy phép Apache-2.0), lấy qua P-030 `eval/ocr/vietocr_config/` (origin/develop). Ở đây chỉ dùng `vocab` và kích thước
ảnh (`dataset.image_height`, `image_min_width`, `image_max_width`) khi suy luận ONNX; đường dẫn tải trọng số trong tệp không dùng.

Trọng số tinh chỉnh (`encoder.fp16.onnx`, `decoder.fp16.onnx`) không nằm trong repo; mã băm ghim ở `../vietocr.py`. Trọng số gốc
VietOCR không ghi giấy phép, bản tinh chỉnh huấn luyện thêm trên UIT-HWDB (chỉ cho nghiên cứu): chỉ dùng học thuật, phi thương mại
(P-030 ADR 006).
