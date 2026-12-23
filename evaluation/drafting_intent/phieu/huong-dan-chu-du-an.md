# Thu câu holdout: phần của chủ dự án

**Hiện trạng 23/12/2026:** chưa có câu của người thật trong holdout. File holdout đang dùng do một AI khác viết, ghi `nguon: ai`. Hướng
dẫn dưới đây dành cho lúc thu câu người thật; chỉ khi đó mới ghi `nguon: nguoi`.

**Không đưa file này cho người viết.** Nó ghi tình huống nào vốn nhập nhằng.

## Phát phiếu

- 6–8 người, mỗi người **một** phiếu, chia đều A, B, C. Nên có người lớn tuổi và người không rành luật.
- Gửi phiếu qua tin nhắn hoặc in ra. Không giải thích thêm, không gợi ý câu chữ, không nói phiếu dùng để thử cái gì.
- Người viết bỏ trống hay viết lạc đề thì cứ để nguyên, đừng nhờ viết lại.
- Hai người viết giống hệt nhau thì giữ cả hai câu, gán cùng một nhãn.
- Thấy tên, số điện thoại, số giấy tờ thật thì thay bằng giá trị bịa trước khi lưu.

Mỗi phiếu có 6 tình huống nhập nhằng, 2 thẻ đang mở, 1 rõ, 1 hỏi luật, 1 ngoài phạm vi, 1 kể tranh chấp. Bảy người cho 42 câu từ
tình huống nhập nhằng; một phần sẽ viết rõ, nên đếm lại sau khi gán nhãn. Chưa đủ 30 câu `lam_ro` thì thu thêm người.

| # | Phiếu A | Phiếu B | Phiếu C |
|---|---|---|---|
| 1 | nhập nhằng | nhập nhằng | nhập nhằng |
| 2 | hỏi luật | ngoài phạm vi | kể tranh chấp |
| 3 | nhập nhằng | nhập nhằng | nhập nhằng |
| 4 | rõ | thẻ đang mở | rõ |
| 5 | thẻ đang mở | nhập nhằng | nhập nhằng |
| 6 | nhập nhằng | rõ | thẻ đang mở |
| 7 | kể tranh chấp | hỏi luật | hỏi luật |
| 8 | nhập nhằng | nhập nhằng | nhập nhằng |
| 9 | ngoài phạm vi | thẻ đang mở | ngoài phạm vi |
| 10 | nhập nhằng | nhập nhằng | nhập nhằng |
| 11 | thẻ đang mở | kể tranh chấp | thẻ đang mở |
| 12 | nhập nhằng | nhập nhằng | nhập nhằng |

## Gán nhãn

Gán theo **câu người ta viết**, không theo tình huống: tình huống nhập nhằng mà câu viết rõ thì là `ro`. Dùng bảng quyết định ở
`docs/specs/drafting-v1/03-thiet-ke.md` mục 3 và các câu trong `cau_thu.yaml` làm mẫu. Gán xong **trước khi** xem kết quả của bộ
nhận diện, rồi không sửa nhãn nữa. Câu nào phân vân thì ghi lại, không bỏ đi.

Lưu thành một file YAML, `nguon: nguoi`, `tap: holdout`:

```yaml
- {id: h001, nguon: nguoi, tap: holdout, cau: "…", nhanh: lam_ro, gom: [vay, xac_nhan_no]}
- {id: h002, nguon: nguoi, tap: holdout, cau: "…", nhanh: cap_nhat, the_dang_mo: vay, goi_y: {lai_suat: 6}, can_xac_nhan: true}
```

Thẻ đang mở: A5, A11, B9 là `the_dang_mo: vay`; B4, C6, C11 là `the_dang_mo: thue_nha`.

Kiểm file (chỉ báo số thứ tự câu và tên trường sai, không in nội dung):

```
python evaluation/eval_drafting_intent.py --check --tap holdout --holdout <đường dẫn>
```

## Giữ kín

Giữ file **ngoài repo**, không dán câu vào chat với AI đang viết `intent.py` cho tới khi file đó làm xong. Khi chấm, truyền
`--holdout <đường dẫn>`; script chỉ in số tổng hợp. AI đã soạn các tình huống này nên biết tình huống, nhưng không được biết câu.
