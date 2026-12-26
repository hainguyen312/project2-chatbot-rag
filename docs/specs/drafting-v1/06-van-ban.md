# 06. Từng loại văn bản

Dấu ◆ = bắt buộc điền. Mọi bên đều có: ◆ họ tên, năm sinh, số căn cước, địa chỉ, số điện thoại (`dinh_danh: true`),
in theo dạng `pii.mask` nhận được (`03-thiet-ke.md` mục 5, "Mẫu viết để che được").
Cột căn cứ là **danh sách cần mở nguyên văn để xác minh**, chưa phải căn cứ đã duyệt.

## vay: Hợp đồng vay tiền (BLDS 2015 Điều 463, 466, 468, 469, 470)

- **Trường:** ◆ số tiền; ◆ ngày giao tiền; ◆ thời hạn (tháng hoặc ngày trả) hoặc chọn "không kỳ hạn"; lãi suất; cách
  giao tiền (tiền mặt/chuyển khoản + tài khoản); cách trả (một lần/hằng tháng); mục đích vay; trả trước hạn; lãi khi quá
  hạn; tài sản bảo đảm (chỉ ghi nhận "không có" ở v1).
- **Điều khoản:** khoản vay và số tiền bằng chữ; giao nhận; thời hạn, cách trả; lãi (không lãi/có lãi); quá hạn; trả
  trước hạn; quyền và nghĩa vụ; giải quyết tranh chấp; hiệu lực, số bản.
- **Kiểm:** lãi ≤ trần của `LAI_SUAT_VAY_TRAN`; ngày trả sau ngày giao; không kỳ hạn thì đổi điều khoản đòi nợ.
- **Bẫy:** có thoả thuận trả lãi nhưng không ghi mức → luật tính bằng 50% mức trần (Điều 468 khoản 2). Ô lãi trống phải
  in rõ "không tính lãi", không để lửng.

## xac_nhan_no: Giấy xác nhận nợ (Điều 463, 466, 468)

Đã có mẫu ở mức `nhap`: `types/xac_nhan_no.yaml`, bảng `doi-chieu/xac_nhan_no.md`. Một giấy cho một khoản vay.

- **Trường:** ◆ ngày nhận tiền, số vay ban đầu, giấy tờ cũ, hạn cũ; ◆ nợ gốc còn lại, lãi còn nợ tới ngày ký; ◆ cách trả (một lần, chia đều, khi bên cho
  vay yêu cầu), lãi từ ngày ký. Số đã trả do app tính, không nhập.
- **Điều khoản:** **cả hai bên ký**. Lãi cũ không cộng vào gốc, không sinh thêm lãi. Có câu nhắc Điều 157 về thời hiệu, không ghi ngày bắt đầu.
- **Kiểm:** còn lại > ban đầu → chặn; ngày nhận không ở tương lai; quá hạn trên 03 năm → nhắc hỏi luật sư.
- **Bẫy:** không cho nhập "ngày lập" lùi về quá khứ; ngày nhận tiền là trường riêng.

## uy_quyen_don_gian: Giấy uỷ quyền (Điều 138, 140, 562–569; Nghị định 23/2015 Điều 24, Thông tư 01/2020/TT-BTP Điều 14)

Đã có mẫu ở mức `thu_nghiem` (chủ dự án duyệt 26/12/2026): `types/uy_quyen_don_gian.yaml`, bảng `doi-chieu/uy_quyen_don_gian.md`.

- **Trường:** ◆ loại việc (nộp, nhận giấy tờ; nhận bưu phẩm; nhận hàng), mô tả việc, nơi làm; ◆ thù lao; thời hạn (tối đa 12 tháng, lựa chọn của mẫu);
  uỷ quyền lại; một hay hai người ký. Lương hưu, trợ cấp là ngoài phạm vi: gợi ý dùng mẫu của cơ quan bảo hiểm xã hội.
- **Chặn trên thẻ:** có thù lao; mô tả việc hoặc nơi làm nói tới nhận, rút, vay tiền, mua bán, nhà đất, đăng ký xe, ly hôn, kiện tụng. Chữ chưa chắc thì chỉ nhắc.
- **Rà soát:** chưa có loại uỷ quyền nên không có nút.
- **Bẫy:** không ghi thời hạn → luật tính 01 năm từ ngày xác lập (Điều 563), nên in rõ. Chữ ký phải ký trước mặt người
  chứng thực: thẻ nhắc **chưa ký trước**. Cơ quan nhận có thể có mẫu riêng: nhắc hỏi trước.
- Văn bản chứng thực đã sửa bởi Nghị định 280/2025 (từ 01/11/2025) và Nghị định 18/2026: đọc bản hợp nhất.

## thue_nha: Hợp đồng thuê nhà ở, phòng trọ (Luật Nhà ở 27/2023/QH15 Điều 163, 164, 170–172; BLDS 472–482, 328)

Đã có mẫu ở mức `nhap`: `types/thue_nha.yaml`, bảng `doi-chieu/thue_nha.md`. Luật Nhà ở 27/2023 hết hiệu lực 01/07/2027: mẫu có `xem_lai`
(01/05/2027, máy chủ ghi cảnh báo khi khởi động) và `het_han` (30/06/2027, sau đó thẻ không mở; văn bản đã lưu vẫn xem được).

- **Trường:** ◆ địa chỉ nhà/phòng; diện tích, tình trạng, đồ có sẵn; ◆ giá thuê/tháng; ◆ ngày trả; cách trả; ◆ ngày giao
  nhà; ◆ thời hạn; tiền cọc, ngày trả lại cọc, khoản được trừ; điện, nước, dịch vụ; ai sửa chữa; số người ở; báo trước khi
  chấm dứt (gợi ý 30 ngày); tăng giá.
- **Điều khoản:** đủ 11 nội dung của Điều 163. Test: mỗi nội dung trỏ tới ít nhất một điều khoản của mẫu.
- **Kiểm:** báo trước < 30 ngày → nhắc (luật cho thoả thuận khác); cọc không ghi ngày trả lại → nhắc.
- **Căn cứ:** kho Pháp Điển **chưa có** Luật Nhà ở 2023 → dùng văn bản hợp nhất chính thức, ghi URL và ngày mở vào YAML;
  luật này đã được sửa đổi sau 2023, phải đọc bản mới nhất.
- **Hình thức:** văn bản; không buộc công chứng. Nhắc bên cho thuê về đăng ký tạm trú, thuế (chỉ nhắc, không tư vấn).

## dat_coc: Hợp đồng đặt cọc (Điều 328)

Đã có mẫu ở mức `nhap`: `types/dat_coc.yaml`, bảng `doi-chieu/dat_coc.md`.

- **Trường:** ◆ đặt cọc để làm gì (giao kết/thực hiện hợp đồng nào); ◆ số tiền cọc; ◆ hạn ký hợp đồng chính; mô tả tài
  sản; giá dự kiến; cách xử lý khi một bên từ chối (mặc định theo luật).
- **Nhà đất:** được soạn đặt cọc, kèm cảnh báo kiểm tra giấy chứng nhận, quy hoạch, tranh chấp, đồng sở hữu.
- **Bẫy:** ghi rõ "đặt cọc", vì tiền đưa trước không ghi rõ có thể bị coi là trả trước.

## mua_ban: Mua bán đồ dùng (Điều 430–454)

Đã có mẫu ở mức `nhap`: `types/mua_ban.yaml`, bảng `doi-chieu/mua_ban.md`. Danh sách chặn xét ở mọi ô chữ tự gõ.

- **Trường:** ◆ món đồ; tình trạng; ◆ giá; ◆ ngày giao; cách trả; bảo hành; nguồn gốc.
- **Loại trừ:** nhà đất, xe có đăng ký, động vật hoang dã, vũ khí, thuốc, hàng cấm → không dựng thẻ.

## ban_xe: Giấy bán xe (Thông tư 79/2024/TT-BCA Điều 6, 12, 16 và các thông tư sửa đổi)

- **Trường:** ◆ loại xe, nhãn hiệu; ◆ biển số; ◆ số khung; ◆ số máy; ◆ giá; ngày giao; xe có thế chấp không.
- **Dừng, chưa viết mẫu (26/12/2026):** chưa xác minh được giấy bán xe của cá nhân có buộc công chứng hoặc chứng thực để sang tên không. Đã đọc:
  - Điều 12 khoản 2 Thông tư 79/2024 ở [bản hợp nhất 41/VBHN-BCA](https://xaydungchinhsach.chinhphu.vn/van-ban-hop-nhat-thong-tu-quy-dinh-ve-cap-thu-hoi-chung-nhan-dang-ky-xe-bien-so-xe-co-gioi-xe-may-chuyen-dung-119251114070809667.htm):
    chỉ ghi "văn bản chuyển nhượng … theo quy định của pháp luật", không nhắc công chứng, chứng thực, cũng không nói là không cần.
  - Hai thông tư sửa sau bản hợp nhất đó, đọc ở file của Bộ Công an: [37/2026](https://vanban.bocongan.gov.vn/co-so-du-lieu-van-ban/thong-tu-sua-doi-bo-sung-mot-so-dieu-cua-cac-thong-tu-quy-dinh-ve-dang-ky-kiem-dinh-phuong-tien-1778226403)
    (sửa điểm c khoản 2 Điều 16) và [62/2026](https://vanban.bocongan.gov.vn/co-so-du-lieu-van-ban/thong-tu-quy-dinh-ve-phan-cap-cat-giam-don-gian-hoa-thu-tuc-hanh-chinh-thuoc-pham-vi-quan-ly-cua-bo-cong-an-1780647572) (Điều 7): không sửa Điều 6, Điều 12.
    Thông tư 105/2026 nói về giấy phép lái xe, không liên quan.
  - [Hỏi đáp của Bộ Công an](https://bocongan.gov.vn/chinh-sach-phap-luat/chi-tiet-cau-hoi/64e17db8-6cba-4dae-9503-3225401a03dd): người dân hỏi thẳng "có cần phải công chứng không", Bộ chỉ chép Điều 16, 17, không trả lời câu đó.
  - Bản hợp nhất mới hơn (20/VBHN-BCA) chưa tìm thấy ở nguồn chính thức.
- **Đã xác minh, dùng khi viết mẫu** (Điều 6 khoản 5): người bán giữ lại đăng ký và biển số, không giao cho người mua; nộp khi làm thủ tục thu hồi, trong 30 ngày kể
  từ ngày làm giấy tờ chuyển quyền. Xe bán kèm biển số trúng đấu giá thì chỉ nộp đăng ký. Xong thủ tục thu hồi thì người mua mới đăng ký tên mình.

## dich_vu: Dịch vụ cá nhân (Điều 513–521)

Đã có mẫu ở mức `nhap`: `types/dich_vu.yaml`, bảng `doi-chieu/dich_vu.md`.

- **Trường:** ◆ công việc; ◆ kết quả bàn giao; ◆ thù lao; ◆ hạn; tạm ứng; số lần sửa; quyền với sản phẩm.
- **Bẫy:** có dấu hiệu quan hệ lao động (giờ làm cố định, chịu quản lý, trả lương tháng) → nhắc, dẫn sang hỏi đáp.

## Danh mục kiểm tay cho mỗi mẫu

1. Mọi căn cứ đã mở nguyên văn, ghi ngày mở, còn hiệu lực.
2. Bỏ trống hết trường tuỳ chọn: câu văn vẫn đọc được, không có câu cụt.
3. Đổi vai người dùng: tên hai bên vào đúng chỗ.
4. Tên rất dài, địa chỉ nhiều dòng, số tiền lẻ: không vỡ bố cục Word.
5. AI đối chiếu từng điều khoản với nguyên văn luật, ghi `ai_doi_chieu`: điều khoản nào dựa vào điều nào, chỗ nào chỉ là
   thoả thuận thông thường, chỗ nào chưa tìm được căn cứ. Không tìm được thì nói rõ, không suy đoán.
6. Chủ dự án đọc mẫu cùng bảng đó, ghi `chu_du_an_duyet`.
7. Trước khi mở cho mọi người dùng: người có chuyên môn luật đọc, ghi `nguoi_duyet`.
