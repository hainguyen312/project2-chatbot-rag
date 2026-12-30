# Sửa nội dung file gửi vào ô chat

Người dùng gửi một file vào ô chat và muốn sửa. File thuộc loại soạn được thì mở bảng các ô đã điền theo file. Không thuộc thì nói rõ.
Phần A chạy trên trình duyệt. Phần B cần máy chủ, sau cờ `DRAFTING_IMPORT` (mặc định tắt).

## 1. Phần A: file do VNLaw tạo

- Kẹp giấy, kéo thả, nút [Rà soát hợp đồng] đều qua `pickAttachment`. File .docx được `docTep` đọc ngay: không gọi mạng, không gọi mô hình.
- Hợp lệ và loại đang bật thì hiện `KhungTep` trên ô chat: [Sửa nội dung], [Rà soát hợp đồng], nút bỏ tệp. [Sửa nội dung] gọi `moTep` sẵn có.
- Bấm gửi khi chưa chọn thì `yVoiTep` (`lib/tep-dinh-kem.ts`) xét câu bằng quy tắc: rõ ý sửa thì mở bảng, rõ ý rà soát thì đi rà soát, còn
  lại (cả hai ý, câu hỏi, phủ định, ô trống) thì giữ khung và không gửi gì. Nhận diện chưa xong thì chờ xong; tệp bị đổi hoặc bỏ trong lúc chờ thì thôi.
- Vào [Sửa nội dung] thì chữ trong ô chat còn nguyên, không gửi, không lưu.
- Không được soạn, chưa đăng nhập, loại đang tắt: file VNLaw đi như trước. File không phải của VNLaw mà không sửa được: xem mục 3.

## 2. Phần B: file không do VNLaw tạo

Ngoại lệ về riêng tư, chủ dự án đồng ý ngày 29/12/2026: file được gửi lên máy chủ để đọc. Soạn mới và phần A vẫn giữ giá trị trong trình duyệt.

```
file → doc_scan / extract_input (có sẵn) ─ chữ ─────────────────────────┐
                                └ scan → còn vùng viết tay? → xác nhận ───┤ (chưa gọi mô hình)
                                                                         ↓
        che (pii.mask, có sẵn) → loại → mô hình lấy giá trị → code kiểm → bảng (trình duyệt ghép giá trị thật)
```

- **Đường gọi**: `POST /drafting/import` nhận file, hoặc `draft_id` của bản nháp vừa mở (đã xác nhận chữ viết tay, đã chọn loại). Trả `buoc`:
  `vung` | `chon_loai` | `chua_ho_tro` | `xong`. Bản nháp chỉ có chữ đã che, sống 30 phút, dùng kho sẵn có của rà soát.
- **Bản scan**: dùng chung màn xác nhận với rà soát (`components/shared/XacNhanVietTay.tsx`) và `/review/drafts/{id}/regions`. Giá trị máy điền sẵn mà chưa
  được bấm xác nhận thì không vào bảng. Bản nháp mang dấu `soan` nên bước xác nhận không gọi mô hình. Vùng bỏ qua hoặc
  chưa xác nhận là `[không đọc được]`, mô hình không thấy chữ đoán. Ảnh trang giữ trong bộ nhớ tiến trình cùng ảnh cắt, hết hạn cùng lúc.
- **Loại** (`services/drafting/nhap_tep.py`, `nhap_tep.yaml`): xét tiêu đề riêng cho luồng này, không sửa `contract_review/intake.py`. Tiêu đề rõ thì
  không gọi mô hình. Không rõ thì gpt-4o-mini đoán trên bản đã che, và chỉ nhận khi code cũng thấy dấu hiệu của loại đó; còn lại người dùng chọn.
  Nội dung ngoài phạm vi mẫu (nhà đất, thuê mặt bằng, uỷ quyền phải công chứng, một bên là công ty) thì coi là chưa hỗ trợ.
- **Báo chưa hỗ trợ trước khi bắt xác nhận chữ viết tay**: bản scan còn vùng viết tay thì `_chac_chua_ho_tro` xét chữ in trước, chỉ bằng code. Chắc là không
  soạn được thì trả `chua_ho_tro` ngay, không có bước `vung`. Tên loại nằm trong chỗ viết tay, hoặc trước dấu hiệu ngoài phạm vi còn chỗ chưa đọc được
  trong cùng câu, thì chưa coi là chắc và đi tiếp như thường. `to_chuc` cho biết lý do là một bên không phải cá nhân.
- **Giá trị**: mô hình chỉ trả mã ô, giá trị, đoạn trích. Code bỏ ô nếu đoạn trích không có trong văn bản, giá trị không nằm trong đoạn trích, sai
  kiểu, hoặc câu chứa nó không có chữ cho biết đó là ô ấy (`can` trong YAML). Lựa chọn phải có chữ làm chứng trong đoạn trích.
  Mô hình viết lại số tiền, ngày theo kiểu khác thì chỉ nhận khi câu trích có đúng giá trị đó. Bộ che chỉ thay phần đầu địa chỉ nên code nối nốt
  phần "…, xã …, tỉnh …" đứng ngay sau.
- **Hai bên**: mô hình chỉ gom thông tin theo người. Vai do code gán từ tiêu đề mục hoặc câu định nghĩa ("Bên A cho Bên B vay"). Không chắc thì hỏi
  người dùng. Mô hình nêu thiếu người mà file có đúng hai tên thì code lấy hai tên đó, và lấy số căn cước, điện thoại, địa chỉ, năm sinh khi khối của người
  đó có đúng một giá trị. Số giấy tờ, năm sinh nằm ngoài khối của người đó thì bỏ.
- **Trên bảng**: "Lấy từ file" (bấm xem đoạn trích), "Chưa thấy trong file", "Chữ viết tay chưa xác nhận", và với bản scan là "Cần đối chiếu". Còn ô cần
  đối chiếu thì chưa tạo được văn bản. Giá trị mặc định của mẫu và bộ nhớ không tự điền vào ô mà file không có.
- **Điều khoản mẫu không có**: mô hình chỉ trả số thứ tự; code chép nguyên văn từ file. Điều nào mô hình không nhắc tới thì cũng nêu ra.
- **Che**: ngoài `pii.mask` như rà soát, luồng này báo thêm các chỗ hay có tên trong giấy viết tay ("Tôi là …", "Người bán: …"). Rà soát không dùng phần
  thêm này nên kết quả không đổi. Tên ở chỗ lạ vẫn có thể lọt; số liệu bỏ sót đo ở `evaluation/eval_drafting_import.py`.
- **Ô không tự điền** vì chữ trong file không đủ chắc: `xac_nhan_no.da_tra`, `uy_quyen_don_gian.nguoi_ky`, `thue_nha.tra_nha_som`, `dat_coc.khi_tu_choi`,
  `thoa_thuan_khac`. Người dùng tự chọn.
- **pdfium** không chạy được nhiều luồng cùng lúc (tiến trình sập), nên mọi chỗ đọc PDF, kể cả rà soát, dùng chung một khoá.
- **Lưu gì**: đoạn chat và Lịch sử soạn thảo chỉ có loại văn bản. Tên file cũng không lưu, vì tên file hay có tên người.

## 3. Nhờ sửa mà hệ thống không sửa được

- File không phải của VNLaw, câu có ý sửa (`coYSua`, kể cả khi còn nhờ rà soát), mà cờ `DRAFTING_IMPORT` tắt hoặc người dùng không được soạn: hiện
  `KhungKhongSua` trên ô chat. Không tự chuyển sang rà soát, chưa gửi file, chưa lưu câu vào đoạn chat, chữ trong ô còn nguyên.
- Nút: [Rà soát hợp đồng], [Chỉ hỏi đáp], bỏ tệp; người được soạn có thêm [Soạn văn bản mới]. Gửi lại khi chưa chọn thì chỉ đưa tiêu điểm về khung.
- Đã bấm [Rà soát hợp đồng] (ở đây, ở `KhungTep` hoặc hộp chưa hỗ trợ) thì thẻ tài liệu không hỏi "Rà soát hợp đồng này?" nữa mà đi thẳng tới xác nhận
  chữ viết tay và chọn bên (`da_bam_truoc`). Loại chưa rà soát được hoặc chưa chắc loại thì thẻ báo và hỏi như thường.

![Khung ở 360px](anh/khong-sua-duoc-360.png) ![Người không được soạn](anh/khong-sua-duoc-khong-soan-360.png) ![Một bên là công ty](anh/chua-ho-tro-cong-ty-360.png)
![Khung trên máy tính](anh/khong-sua-duoc-may-tinh.png)
