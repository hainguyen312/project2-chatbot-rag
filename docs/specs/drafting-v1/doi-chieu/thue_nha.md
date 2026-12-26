# Bảng đối chiếu: hợp đồng thuê nhà ở

Mẫu: `services/drafting/types/thue_nha.yaml`, phiên bản 2, mức `thu_nghiem`. AI đối chiếu ngày 26/12/2026.

**Mẫu này do chủ dự án duyệt để thử nghiệm ngày 26/12/2026. Chưa có người có chuyên môn luật duyệt.** Đổi nội dung mẫu thì phải duyệt lại
(`tests/test_drafting_da_duyet.py`).

**Phạm vi:** hai cá nhân, thuê nhà, căn hộ hoặc phòng để ở. Không dùng cho nhà ở xã hội, nhà ở công vụ, nhà thuộc tài sản công, thuê để kinh doanh.

**Nguồn:** Luật Nhà ở 27/2023/QH15, đọc ở [văn bản hợp nhất 79/VBHN-VPQH](https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-79-vbhn-vpqh-469209.htm) ngày 26/3/2026 (kho: `VB:27/2023/QH15`);
[Thông tư 60/2025/TT-BCT, Bộ Công Thương](https://moit.gov.vn/van-ban-phap-luat/thong-tu-quy-dinh-ve-thuc-hien-gia-ban-dien2.html) và
[Nghị định 133/2026/NĐ-CP, bản ký số ở cổng tỉnh Nghệ An](https://hcc.nghean.gov.vn/laws/detail/Trang-chu-Nghi-dinh-so-133-2026-ND-CP-cua-Chinh-phu-Quy-dinh-ve-xu-phat-vi-pham-hanh-chinh-trong-linh-vuc-dien-luc-2491/), đọc bản quét có chữ ký;
Bộ luật Dân sự 91/2015/QH13 (BLDS), Bộ luật Tố tụng dân sự 92/2015/QH13 (BLTTDS), kho Pháp Điển. Mở ngày 26/12/2026.

**Cột "Loại":** *Theo luật*: chép ý của điều luật. *Thoả thuận*: luật để hai bên tự định (Điều 398 BLDS), câu trong mẫu chỉ là thoả thuận thông thường.
*Chưa có căn cứ*: chưa tìm được điều luật nào nói tới, hoặc chưa đọc được nguyên văn.

## Đủ 11 nội dung của Điều 163 Luật Nhà ở

| Nội dung | Ở đâu trong văn bản |
|---|---|
| 1. Họ tên, địa chỉ các bên | Phần đầu: ô họ và tên, địa chỉ của hai bên |
| 2. Đặc điểm nhà và thửa đất ở | 1a, 1b, 1c |
| 3. Giá | 3a |
| 4. Thời hạn, phương thức trả tiền | 3b, 3b_ba_thang, 3b_mot_lan; 3c, 3c_ck |
| 5. Thời gian giao nhà, thời hạn thuê | 2a, 2b |
| 6. Quyền và nghĩa vụ | Điều 6, Điều 7 |
| 7. Cam kết | 9a, 9b |
| 8. Thoả thuận khác | 11a, 11a_trong |
| 9. Thời điểm có hiệu lực | 11b |
| 10. Ngày, tháng, năm ký | Câu mở đầu |
| 11. Chữ ký, họ tên | Phần ký |

`tests/test_drafting_mau.py` kiểm bảng này với mọi cách chọn trên thẻ.

## Từng khoản

LNO là Luật Nhà ở.

| Khoản | Nội dung | Căn cứ | Loại |
|---|---|---|---|
| 1a, 1b, 1c | Nhà, đặc điểm, thửa đất | LNO Điều 163 khoản 2 | Theo luật là phải ghi |
| 1d, 1d_trong, 1e | Đồ đạc, số người ở | Điều 398 | Thoả thuận |
| 1đ | Thuê để ở | Điều 480; LNO Điều 172 khoản 2 điểm c | Theo luật: phải dùng đúng mục đích |
| 2a | Ngày giao, biên bản giao nhà | LNO Điều 163 khoản 5; Điều 476 | Ngày giao: theo luật phải ghi. Biên bản: thoả thuận |
| 2b | Thời hạn thuê | LNO Điều 163 khoản 5, Điều 170 khoản 1; Điều 474 | Theo luật phải ghi |
| 2c | Gia hạn bằng văn bản, báo trước 30 ngày | Điều 421 | Thoả thuận |
| 3a | Giá thuê | LNO Điều 163 khoản 3, Điều 170 khoản 1; Điều 473 | Theo luật phải ghi |
| 3b, 3b_ba_thang, 3b_mot_lan | Trả theo kỳ hoặc một lần | LNO Điều 163 khoản 4, Điều 170 khoản 1; Điều 481 khoản 1 | Theo luật phải ghi; cách trả do hai bên chọn |
| 3c, 3c_ck | Tiền mặt hoặc chuyển khoản, giấy nhận tiền | LNO Điều 163 khoản 4 | Thoả thuận; giá trị của chứng từ: chưa có căn cứ riêng |
| 3d, 3d_doi | Giữ giá, hoặc đổi khi cả hai đồng ý | LNO Điều 172 khoản 3 điểm b; Điều 421 | Thoả thuận |
| 3đ | Trả chậm thì chịu lãi theo khoản 2 Điều 468 | Điều 357, Điều 468 khoản 2 | Theo luật |
| 4a_khong, 4a, 4b | Có hay không có cọc; cọc không phải tiền thuê trả trước | Điều 328 khoản 1 | Thoả thuận |
| 4c | Trả lại cọc, trừ khoản nào, có chứng từ | Điều 328 khoản 2 (trả lại hoặc trừ) | Trả lại: theo luật. Hạn trả, chứng từ: thoả thuận |
| 4d | Bên thuê từ chối hoặc bỏ ngang thì mất cọc | Điều 328 khoản 2 | Theo luật; đếm việc bỏ ngang là "từ chối thực hiện": thoả thuận |
| 4đ | Bên cho thuê từ chối hoặc đuổi trái thoả thuận thì trả cọc và khoản tương đương | Điều 328 khoản 2 | Như trên |
| 5a, 5b, 5b_trong | Trả đúng hoá đơn; dịch vụ khác | Điều 398 | Thoả thuận |
| 5a_dong_ho | Đồng hồ riêng: số kWh nhân giá bình quân trên hoá đơn tháng đó | Thông tư 60/2025/TT-BCT Điều 12 khoản 5 điểm c | Trần thu: theo luật. Cách chia theo giá bình quân: thoả thuận, để cộng các phòng lại không vượt hoá đơn |
| 5a_nuoc | Nước tính cùng cách | Điều 398 | Thoả thuận. **Chưa rõ** có quy định riêng cho chủ nhà thu tiền nước không, xem mục "Tiền điện, nước" |
| 5a_tran | Tổng tiền thu không vượt hoá đơn; cho xem hoá đơn | Thông tư 60/2025/TT-BCT Điều 12 khoản 5 điểm c; Nghị định 133/2026/NĐ-CP Điều 13 khoản 7 | Điện: theo luật. Nước, cho xem hoá đơn: thoả thuận |
| 5a_gom | Điện, nước đã gồm trong giá thuê | | **Chưa xác minh**: chưa rõ có vướng Thông tư 60/2025/TT-BCT không. Thẻ nhắc |
| 6a | Nhận tiền thuê, nhận lại nhà | Điều 481, Điều 482 khoản 1 | Theo luật |
| 6b | Giao nhà đúng; chất lượng, an toàn, điện, nước | Điều 476; LNO Điều 160 khoản 3 | Theo luật |
| 6c | Sửa hư hỏng; bên thuê tự sửa khi bên cho thuê không sửa | Điều 477 | Theo luật |
| 6d | Sử dụng ổn định; vào nhà phải báo trước | Điều 478 | Sử dụng ổn định: theo luật. Vào nhà: thoả thuận |
| 6đ | Đưa giấy tờ để đăng ký cư trú | | **Chưa có căn cứ**: chưa đọc Luật Cư trú. Là thoả thuận |
| 6e | Bán nhà phải báo, được ưu tiên mua; chủ mới phải cho thuê tiếp | LNO Điều 168 khoản 1, Điều 173 khoản 2 | Theo luật |
| 7a | Nhận nhà, sử dụng ổn định | Điều 476, Điều 478 | Theo luật |
| 7b | Trả đủ, đúng hạn | Điều 481 | Theo luật |
| 7c | Dùng đúng mục đích, giữ gìn, sửa nhỏ, bồi thường | Điều 479, Điều 480 | Theo luật |
| 7d | Không tự sửa kết cấu, không cho thuê lại | Điều 475, Điều 479 khoản 2; LNO Điều 170 khoản 4, Điều 172 khoản 2 điểm d, đ | Theo luật |
| 7đ, 7e | Trật tự, vệ sinh, phòng cháy; nội quy chung cư | LNO Điều 172 khoản 2 điểm e (trật tự, vệ sinh) | Phòng cháy, nội quy: chưa có căn cứ, là thoả thuận |
| 7g | Trả nhà như khi nhận; trả chậm | Điều 482 khoản 1, 4 | Theo luật |
| 8a | Khi nào chấm dứt | LNO Điều 171 khoản 2 | Theo luật |
| 8b | Bên cho thuê được chấm dứt khi nào | LNO Điều 172 khoản 1, 2 | Theo luật; bỏ điểm a (nhà công, nhà xã hội), điểm g vào câu cuối |
| 8c | Bên thuê được chấm dứt khi nào | LNO Điều 172 khoản 3 | Theo luật |
| 8c_som | Bên thuê được trả nhà sớm nếu báo trước | Điều 398, Điều 428 khoản 1 | Thoả thuận, chỉ có khi hai bên chọn. Thẻ không chọn sẵn, người dùng phải chọn |
| 8d | Báo trước mấy ngày | LNO Điều 172 khoản 4 | 30 ngày: theo luật. 15, 60 ngày: "các bên có thỏa thuận khác" |
| 8đ | Biên bản trả nhà, trả lại tiền thuê trả trước | Điều 428 khoản 3 | Trả lại tiền: suy từ luật. Biên bản: thoả thuận |
| 9a | Có quyền cho thuê; nhà đủ điều kiện | LNO Điều 160 khoản 1 điểm c, d, đ, khoản 3; Điều 161 | Theo luật. Khoản 2 điểm d: cho thuê không buộc có Giấy chứng nhận, nên mẫu không đòi |
| 9b | Thông tin đúng, tự nguyện | LNO Điều 163 khoản 7 | Thoả thuận |
| 10a, 10a_trong_1, 10a_trong_2 | Cách gửi thông báo | LNO Điều 172 khoản 4: "hình thức khác theo thỏa thuận" | Thoả thuận mà luật cho phép |
| 10b | Thương lượng, rồi Toà án | Điều 398 khoản 2 điểm g; BLTTDS Điều 26 khoản 3 | Thoả thuận; quyền ra Toà: theo luật |
| 11a, 11a_trong | Thoả thuận khác | LNO Điều 163 khoản 8 | Theo luật là một mục của hợp đồng |
| 11b | Hiệu lực khi bên sau cùng ký | LNO Điều 163 khoản 9, Điều 164 khoản 2; Điều 400 khoản 4, Điều 401 | Theo luật |
| 11c, 11d | Sửa đổi, số bản | Điều 421 khoản 3; LNO Điều 162 khoản 1 | Sửa đổi: theo luật. Số bản: thoả thuận |

**Trên thẻ:** thuê để kinh doanh thì chặn; báo trước 15 ngày, không ghi hạn trả cọc, không ghi thửa đất, trả một lần, trả tiền mặt thì nhắc. Hình thức: thuê
nhà ở không phải công chứng, chứng thực (LNO Điều 164 khoản 2). Đăng ký tạm trú và thuế: chỉ nhắc đi hỏi, chưa có căn cứ trong bảng này.

## Tiền điện, nước (phiên bản 2, 26/12/2026)

Lý do sửa: lần đo ngày 26/12/2026 (gpt-4.1) báo khoản ghi giá điện cố định 3.500 đồng/kWh là trái luật. Phiên bản 2 bỏ ô giá điện, giá nước cố định.

**Điện**

- Điểm c nói về "sinh viên và người lao động thuê nhà (bên thuê nhà không phải là một hộ gia đình)" và chỉ khi người thuê không ký hợp đồng trực tiếp với bên bán điện. Hộ
  gia đình thuê nhà theo điểm b, điểm đó **không** có câu về mức thu tối đa. Mẫu áp cùng một trần cho mọi người thuê: hộ gia đình được bảo vệ hơn mức luật ghi, không trái luật.
- **Hiệu lực.** Thông tư có hiệu lực từ 02/12/2025. Riêng điểm c khoản 5 Điều 12 (Điều 21 khoản 1) có hiệu lực từ "ngày thực hiện điều chỉnh mức giá bán lẻ điện bình
  quân gần nhất sau ngày Quyết định số 14/2025/QĐ-TTg có hiệu lực thi hành". Giá bình quân được điều chỉnh từ 01/11/2026
  ([Cổng Thông tin điện tử Chính phủ](https://xaydungchinhsach.chinhphu.vn/dieu-chinh-giam-gia-ban-le-dien-binh-quan-tu-ngay-1-11-2026-119261101071241627.htm)), nên muộn nhất từ ngày đó đã áp dụng.
- **Sửa đổi.** Nghị định 133/2026/NĐ-CP có hiệu lực từ 25/05/2026 (Điều 30 khoản 1), chưa thấy văn bản sửa. Thông tư 60/2025/TT-BCT chưa thấy văn bản sửa đã ban hành; có
  dự thảo sửa đổi ngày 18/11/2026 kèm công văn 9838/BCT-ĐL, dự thảo này không đụng tới Điều 12.
- Nghị định 133/2026/NĐ-CP bãi bỏ Điều 5 đến Điều 18 Nghị định 134/2013/NĐ-CP (Điều 30 khoản 2 điểm a). Kho luật còn Điều 11 cũ.
- Phần điện dùng chung và hao hụt giữa đồng hồ tổng và các đồng hồ riêng không ai trả theo công thức này. Muốn thu thì vẫn không được để tổng tiền thu vượt hoá đơn.

**Nước**

- [Nghị định 117/2007/NĐ-CP, bản hợp nhất của Bộ Xây dựng](https://moc.gov.vn/tl/tin-tuc/94925/hop-nhat-nghi-dinh-ve-san-xuat--cung-cap-va-tieu-thu-nuoc-sach.aspx): đọc bản
  hợp nhất, không thấy quy định nào về người thuê nhà hay chủ nhà thu tiền nước.
- Thông tư 145/2025/TT-BTC (hiệu lực 15/02/2026, thay Thông tư 44/2021/TT-BTC): cứ 04 người thuê tính là một hộ để áp giá bậc thang cho **hoá đơn của chủ nhà**. Không nói chủ nhà
  được thu của người thuê bao nhiêu. Chỉ đọc được [bản chép lại](https://luatnguyen.vn/van-ban-phap-luat/thong-tu-so-145-2025-tt-btc-huong-dan-cac-noi-dung-dac-thu-khi-ap-dung-phuong-phap-dinh-gia-chung-doi-voi-hang-hoa-dich-vu-do-nha-nuoc-dinh-gia-trong-dinh-gia-nuoc-sach-4145.html), chưa mở được bản gốc.
- **Chưa rõ** có quy định khác không, kể cả quy định của từng tỉnh. Theo quyết định của chủ dự án: tính theo hoá đơn như điện, bỏ ô giá nước.
- Nơi dùng nước giếng, không có hoá đơn: mẫu chưa có cách tính riêng. Thẻ nhắc ghi cách tính ở ô "Thoả thuận khác" (chủ dự án quyết định 26/12/2026).

**Đã gồm trong giá thuê: chưa xác minh.** Thông tư chỉ so "tổng tiền điện chủ nhà cho thuê thu" với hoá đơn, không nói tới tiền thuê đã gộp điện. Giữ lựa chọn này, thẻ nhắc.

## Luật Nhà ở mới từ 01/07/2027

Nguồn: [Luật Nhà ở 56/2026/QH16, Cổng Thông tin điện tử Chính phủ](https://xaydungchinhsach.chinhphu.vn/toan-van-luat-nha-o-119261217183935185.htm), mở 26/12/2026.

- Điều 128 khoản 1, 2: luật có hiệu lực từ 01/7/2027; Luật 27/2023/QH15 hết hiệu lực từ ngày đó, "trừ các quy định có liên quan tại Điều 129".
- Điều 129 có 14 khoản. Khoản 8 nói về hợp đồng thuê nhà ở **xã hội**, nhà cho lực lượng vũ trang. **Không khoản nào nói về hợp đồng thuê nhà ở thông thường ký
  trước 01/7/2027.** Khoản 14 giao Chính phủ "quy định chuyển tiếp đối với các nội dung chưa được quy định chuyển tiếp trong Luật này".
- **Kết luận: chưa rõ** hợp đồng ký trước 01/7/2027 mà còn hạn sau ngày đó theo luật nào. Chưa thấy nghị định. Thẻ nói đúng như vậy.
- Mẫu có `het_han: 2027-06-30`: từ 01/7/2027 thẻ không mở nữa, dù chủ dự án đã duyệt. **Ngày phải xem lại mẫu: 01/05/2027** (`xem_lai`), hoặc sớm hơn nếu có
  nghị định. Từ ngày đó máy chủ ghi cảnh báo mỗi lần khởi động. Hợp đồng đã lưu vẫn mở xem được.
- Ngày ký hoặc ngày giao nhà từ 01/07/2027 thì thẻ nhắc hỏi lại quy định mới.

## Chủ dự án đã quyết (26/12/2026)

Các quyết định về nội dung, chốt trước khi duyệt mẫu.

1. Trả nhà sớm: không chọn sẵn, bắt buộc người dùng chọn.
2. Báo trước: chọn sẵn 30 ngày, theo luật.
3. 4d: bên thuê bỏ ngang thì mất tiền cọc. Giữ.
4. Thửa đất: Điều 163 khoản 2 đòi mô tả, nhưng người thuê phòng thường không biết. Bỏ trống thì nhắc và in dòng chấm, không chặn. Giữ.

5. Điện, nước theo đồng hồ riêng: tính theo giá bình quân trên hoá đơn, bỏ ô giá cố định (phiên bản 2).

## Chưa xác minh được

- Quy định chuyển tiếp cho hợp đồng thuê nhà ở thông thường (mục trên).
- Mức chủ nhà được thu tiền nước; tiền điện gộp trong giá thuê (mục "Tiền điện, nước").
- Đăng ký tạm trú; thuế cho thuê nhà; phòng cháy, chữa cháy: chưa đọc nguyên văn.
- Hợp đồng thiếu mô tả thửa đất thì có bị coi là không đủ nội dung không: Điều 163 không nói hậu quả.

## Nguyên văn đã mở

### Điều 160 Luật Nhà ở (bản hợp nhất 79/VBHN-VPQH)

`VB:27/2023/QH15:D160`

> Điều 160. Điều kiện của nhà ở tham gia giao dịch
>
> 1. Giao dịch về mua bán, thuê mua, tặng cho, đổi, thế chấp, góp vốn bằng nhà ở thì nhà ở phải có đủ điều kiện sau đây:
>
> a) Có Giấy chứng nhận theo quy định của pháp luật, trừ trường hợp quy định tại khoản 2 Điều này;
>
> b) Không thuộc trường hợp đang có tranh chấp, khiếu nại, khiếu kiện về quyền sở hữu theo quy định của pháp luật về giải quyết tranh chấp, khiếu nại, tố cáo;
>
> c) Đang trong thời hạn sở hữu nhà ở đối với trường hợp sở hữu nhà ở có thời hạn;
>
> d) Không bị kê biên để thi hành án hoặc để chấp hành quyết định hành chính đã có hiệu lực pháp luật của cơ quan nhà nước có thẩm quyền hoặc không thuộc trường hợp bị áp dụng biện pháp khẩn cấp tạm thời, biện pháp ngăn chặn theo quyết định của Tòa án hoặc cơ quan nhà nước có thẩm quyền;
>
> đ) Không thuộc trường hợp đã có quyết định thu hồi đất, có thông báo giải tỏa, phá dỡ nhà ở của cơ quan có thẩm quyền;
>
> e) Điều kiện quy định tại điểm b và điểm c khoản này không áp dụng đối với trường hợp mua bán, thuê mua nhà ở hình thành trong tương lai.
>
> 2. Giao dịch về nhà ở sau đây thì nhà ở không bắt buộc phải có Giấy chứng nhận:
>
> a) Mua bán, thuê mua, thế chấp nhà ở hình thành trong tương lai; bán nhà ở trong trường hợp giải thể, phá sản;
>
> b) Tổ chức tặng cho nhà tình nghĩa, nhà tình thương, nhà đại đoàn kết;
>
> c) Mua bán, thuê mua nhà ở có sẵn của chủ đầu tư dự án đầu tư xây dựng nhà ở trong các trường hợp sau đây: nhà ở thuộc tài sản công; nhà ở xã hội, nhà ở cho lực lượng vũ trang nhân dân, nhà ở phục vụ tái định cư không thuộc tài sản công;
>
> d) Cho thuê, cho mượn, cho ở nhờ, ủy quyền quản lý nhà ở;
>
> đ) Nhận thừa kế nhà ở.
>
> Giấy tờ chứng minh điều kiện nhà ở tham gia giao dịch quy định tại khoản này thực hiện theo quy định của Chính phủ.
>
> 3. Trường hợp nhà ở cho thuê thì ngoài điều kiện quy định tại các điểm c, d và đ khoản 1 Điều này, nhà ở còn phải bảo đảm chất lượng, an toàn cho bên thuê nhà ở, có đầy đủ hệ thống điện, cấp nước, thoát nước, bảo đảm vệ sinh môi trường, trừ trường hợp các bên có thỏa thuận khác.

### Điều 161 Luật Nhà ở (bản hợp nhất 79/VBHN-VPQH)

`VB:27/2023/QH15:D161`

> Điều 161. Điều kiện của các bên tham gia giao dịch về nhà ở
>
> 1. Bên bán, cho thuê mua, cho thuê nhà ở, tặng cho, đổi, để thừa kế, thế chấp, góp vốn, cho mượn, cho ở nhờ, ủy quyền quản lý nhà ở phải đáp ứng điều kiện về chủ thể tham gia giao dịch theo quy định của pháp luật về dân sự.
>
> 2. Bên mua, thuê mua, thuê nhà ở, nhận tặng cho, nhận đổi, nhận thừa kế, nhận thế chấp, nhận góp vốn, mượn, ở nhờ, được ủy quyền quản lý nhà ở là cá nhân phải đáp ứng điều kiện về chủ thể tham gia giao dịch theo quy định của pháp luật về dân sự và thực hiện theo quy định sau đây:
>
> a) Nếu là cá nhân trong nước thì không bắt buộc phải có đăng ký cư trú tại nơi có nhà ở được giao dịch;
>
> b) Nếu là cá nhân nước ngoài, người Việt Nam định cư ở nước ngoài thì phải thuộc đối tượng được sở hữu nhà ở tại Việt Nam theo quy định của Luật này và không bắt buộc phải có đăng ký cư trú tại nơi có nhà ở được giao dịch. Đối với người Việt Nam định cư ở nước ngoài còn phải tuân thủ quy định của Luật Đất đai.
>
> 3. Bên mua, thuê mua, thuê nhà ở, nhận tặng cho, nhận đổi, nhận thừa kế, nhận thế chấp, nhận góp vốn, mượn, ở nhờ, được ủy quyền quản lý nhà ở là tổ chức thì phải đáp ứng điều kiện về chủ thể tham gia giao dịch theo quy định của pháp luật về dân sự và không phụ thuộc vào nơi đăng ký kinh doanh, nơi thành lập; trường hợp là tổ chức nước ngoài thì còn phải thuộc đối tượng được sở hữu nhà ở tại Việt Nam theo quy định của Luật này; nếu tổ chức được ủy quyền quản lý nhà ở thì còn phải có chức năng kinh doanh dịch vụ bất động sản và đang hoạt động tại Việt Nam theo quy định của pháp luật về kinh doanh bất động sản.

### Điều 162 Luật Nhà ở (bản hợp nhất 79/VBHN-VPQH)

`VB:27/2023/QH15:D162`

> Điều 162. Trình tự, thủ tục thực hiện giao dịch về nhà ở
>
> 1. Các bên tham gia giao dịch nhà ở thỏa thuận lập hợp đồng mua bán, thuê mua, thuê, tặng cho, đổi, thế chấp, góp vốn, cho mượn, cho ở nhờ, ủy quyền quản lý nhà ở (sau đây gọi chung là hợp đồng về nhà ở) có các nội dung quy định tại Điều 163 của Luật này; trường hợp tổ chức tặng cho nhà tình nghĩa, nhà tình thương, nhà đại đoàn kết thì chỉ cần lập hợp đồng tặng cho.
>
> 2. Các bên thỏa thuận để một bên thực hiện nộp hồ sơ đề nghị cơ quan nhà nước có thẩm quyền cấp Giấy chứng nhận đối với nhà ở đó; trường hợp mua, thuê mua nhà ở của chủ đầu tư dự án thì chủ đầu tư có trách nhiệm làm thủ tục để cơ quan nhà nước có thẩm quyền cấp Giấy chứng nhận cho bên mua, bên thuê mua, trừ trường hợp bên mua, bên thuê mua tự nguyện làm thủ tục đề nghị cấp Giấy chứng nhận.
>
> 3. Trường hợp bên mua, bên thuê mua, bên nhận tặng cho, nhận đổi, nhận góp vốn, nhận thừa kế nhà ở cùng với nhận chuyển quyền sử dụng đất ở và có quyền nhận quyền sử dụng đất ở có nhà ở đó thì khi thực hiện cấp Giấy chứng nhận, cơ quan nhà nước có thẩm quyền đồng thời công nhận quyền sở hữu nhà ở và quyền sử dụng đất ở cho bên nhận quyền sở hữu nhà ở.

### Điều 163 Luật Nhà ở (bản hợp nhất 79/VBHN-VPQH)

`VB:27/2023/QH15:D163`

> Điều 163. Hợp đồng về nhà ở
>
> Hợp đồng về nhà ở do các bên thỏa thuận và phải được lập thành văn bản bao gồm các nội dung sau đây:
>
> 1. Họ và tên của cá nhân, tên của tổ chức và địa chỉ của các bên;
>
> 2. Mô tả đặc điểm của nhà ở giao dịch và đặc điểm của thửa đất ở gắn với nhà ở đó.
>
> Đối với hợp đồng mua bán, hợp đồng thuê mua căn hộ chung cư thì các bên phải ghi rõ phần sở hữu chung, sử dụng chung; thời hạn sử dụng nhà chung cư theo hồ sơ thiết kế; diện tích sử dụng thuộc quyền sở hữu riêng; diện tích sàn căn hộ; mục đích sử dụng của phần sở hữu chung, sử dụng chung trong nhà chung cư theo đúng mục đích thiết kế đã được phê duyệt; giá dịch vụ quản lý vận hành nhà chung cư trong trường hợp chưa tổ chức Hội nghị nhà chung cư lần đầu; trách nhiệm đóng, mức đóng kinh phí bảo trì và thông tin tài khoản nộp kinh phí bảo trì;
>
> 3. Giá trị góp vốn, giá giao dịch nhà ở nếu hợp đồng có thỏa thuận về giá; trường hợp mua bán, cho thuê mua, cho thuê nhà ở mà Nhà nước có quy định về giá thì các bên phải thực hiện theo quy định đó;
>
> 4. Thời hạn và phương thức thanh toán tiền nếu là trường hợp mua bán, cho thuê mua, cho thuê nhà ở;
>
> 5. Thời gian giao nhận nhà ở; thời gian bảo hành nhà ở nếu là mua, thuê mua nhà ở được đầu tư xây dựng mới; thời hạn cho thuê mua, cho thuê, thế chấp, cho mượn, cho ở nhờ, ủy quyền quản lý nhà ở; thời hạn góp vốn; thời hạn sở hữu đối với trường hợp mua bán nhà ở có thời hạn;
>
> 6. Quyền và nghĩa vụ của các bên.
>
> Trường hợp thuê mua nhà ở thì phải ghi rõ quyền và nghĩa vụ của các bên về việc sửa chữa hư hỏng của nhà ở trong quá trình thuê mua;
>
> 7. Cam kết của các bên;
>
> 8. Thỏa thuận khác;
>
> 9. Thời điểm có hiệu lực của hợp đồng;
>
> 10. Ngày, tháng, năm ký kết hợp đồng;
>
> 11. Chữ ký và ghi rõ họ, tên của các bên, nếu là tổ chức thì phải đóng dấu (nếu có) và ghi rõ chức vụ của người ký.

### Điều 164 Luật Nhà ở (bản hợp nhất 79/VBHN-VPQH)

`VB:27/2023/QH15:D164`

> Điều 164. Công chứng, chứng thực hợp đồng và thời điểm có hiệu lực của hợp đồng về nhà ở
>
> 1. Trường hợp mua bán, thuê mua, tặng cho, đổi, góp vốn, thế chấp nhà ở thì phải thực hiện công chứng hoặc chứng thực hợp đồng, trừ trường hợp quy định tại khoản 2 Điều này.
>
> Đối với giao dịch quy định tại khoản này thì thời điểm có hiệu lực của hợp đồng là thời điểm hoàn thành việc công chứng hoặc chứng thực theo quy định của pháp luật về công chứng, chứng thực.
>
> 2. Trường hợp tổ chức tặng cho nhà tình nghĩa, nhà tình thương, nhà đại đoàn kết; mua bán, thuê mua nhà ở thuộc tài sản công; mua bán, thuê mua nhà ở mà một bên là tổ chức, bao gồm: nhà ở xã hội, nhà ở cho lực lượng vũ trang nhân dân, nhà ở phục vụ tái định cư; góp vốn bằng nhà ở mà có một bên là tổ chức; thuê, mượn, ở nhờ, ủy quyền quản lý nhà ở thì không phải thực hiện công chứng, chứng thực hợp đồng, trừ trường hợp các bên có nhu cầu.
>
> Đối với giao dịch quy định tại khoản này thì thời điểm có hiệu lực của hợp đồng là do các bên thỏa thuận; trường hợp các bên không có thỏa thuận thì thời điểm có hiệu lực của hợp đồng là thời điểm ký kết hợp đồng.
>
> 3. Văn bản thừa kế nhà ở được công chứng hoặc chứng thực theo quy định của pháp luật về dân sự.
>
> 4. Việc công chứng hợp đồng về nhà ở được thực hiện tại tổ chức hành nghề công chứng; việc chứng thực hợp đồng về nhà ở được thực hiện tại Ủy ban nhân dân cấp xã nơi có nhà ở.

### Điều 168 Luật Nhà ở (bản hợp nhất 79/VBHN-VPQH)

`VB:27/2023/QH15:D168`

> Điều 168. Mua bán nhà ở đang cho thuê
>
> 1. Trường hợp chủ sở hữu bán nhà ở đang cho thuê thì phải thông báo bằng văn bản cho bên thuê nhà ở biết về việc bán và điều kiện bán nhà ở; bên thuê nhà ở được quyền ưu tiên mua nếu đã thanh toán đủ tiền thuê nhà cho bên cho thuê tính đến thời điểm bên cho thuê có thông báo về việc bán nhà ở đang cho thuê, trừ trường hợp Bộ luật Dân sự có quy định khác. Trong thời hạn 30 ngày, kể từ ngày bên thuê nhà ở nhận được thông báo mà không mua thì chủ sở hữu nhà ở được quyền bán nhà ở đó cho người khác, trừ trường hợp các bên có thỏa thuận khác về thời hạn.
>
> 2. Trường hợp bán nhà ở đang cho thuê thuộc tài sản công thì thực hiện theo quy định tại Mục 2 Chương VIII của Luật này.

### Điều 170 Luật Nhà ở (bản hợp nhất 79/VBHN-VPQH)

`VB:27/2023/QH15:D170`

> Điều 170. Thời hạn thuê, giá thuê, cho thuê lại nhà ở
>
> 1. Bên cho thuê và bên thuê nhà ở được thỏa thuận về thời hạn thuê, giá thuê và hình thức trả tiền thuê nhà ở theo định kỳ hoặc trả một lần; trường hợp Nhà nước có quy định về giá thuê nhà ở thì các bên phải thực hiện theo quy định đó.
>
> 2. Trường hợp bên cho thuê thực hiện cải tạo nhà ở và được bên thuê đồng ý thì bên cho thuê được quyền điều chỉnh giá thuê nhà ở nếu thời gian cho thuê còn lại từ một phần ba thời hạn của hợp đồng thuê nhà ở trở xuống. Giá thuê nhà ở mới do các bên thỏa thuận; trường hợp không thỏa thuận được thì bên cho thuê có quyền đơn phương chấm dứt hợp đồng thuê nhà ở và phải bồi thường cho bên thuê theo quy định của pháp luật.
>
> 3. Bên cho thuê và bên thuê nhà ở được Nhà nước bảo hộ quyền và lợi ích hợp pháp trong quá trình thuê và cho thuê nhà ở.
>
> 4. Bên thuê có quyền cho thuê lại nhà ở mà mình đã thuê nếu được bên cho thuê đồng ý.

### Điều 171 Luật Nhà ở (bản hợp nhất 79/VBHN-VPQH)

`VB:27/2023/QH15:D171`

> Điều 171. Các trường hợp chấm dứt hợp đồng thuê nhà ở
>
> 1. Trường hợp thuê nhà ở thuộc tài sản công thì việc chấm dứt hợp đồng thuê nhà ở được thực hiện khi thuộc một trong các trường hợp quy định tại khoản 1 Điều 127 của Luật này.
>
> 2. Trường hợp thuê nhà ở không thuộc tài sản công thì việc chấm dứt hợp đồng thuê nhà ở được thực hiện khi thuộc một trong các trường hợp sau đây:
>
> a) Hợp đồng thuê nhà ở hết thời hạn; trường hợp trong hợp đồng không xác định thời hạn thì hợp đồng chấm dứt sau 90 ngày, kể từ ngày bên cho thuê nhà ở thông báo cho bên thuê nhà ở biết việc chấm dứt hợp đồng;
>
> b) Các bên thỏa thuận chấm dứt hợp đồng;
>
> c) Nhà ở cho thuê không còn;
>
> d) Bên thuê nhà ở là cá nhân chết hoặc có tuyên bố mất tích của Tòa án mà khi chết, mất tích không có ai đang cùng chung sống;
>
> đ) Bên thuê nhà ở là tổ chức giải thể, phá sản, chấm dứt hoạt động;
>
> e) Nhà ở cho thuê bị hư hỏng nặng, có nguy cơ sập đổ hoặc thuộc khu vực đã có quyết định thu hồi đất, giải tỏa nhà ở hoặc có quyết định phá dỡ của cơ quan nhà nước có thẩm quyền; nhà ở cho thuê thuộc trường hợp bị Nhà nước trưng mua, trưng dụng để sử dụng vào mục đích khác.
>
> Bên cho thuê phải thông báo bằng văn bản cho bên thuê biết trước ít nhất 30 ngày về việc chấm dứt hợp đồng thuê nhà ở quy định tại điểm này, trừ trường hợp bất khả kháng hoặc các bên có thỏa thuận khác;
>
> g) Trường hợp quy định tại Điều 172 của Luật này.

### Điều 172 Luật Nhà ở (bản hợp nhất 79/VBHN-VPQH)

`VB:27/2023/QH15:D172`

> Điều 172. Đơn phương chấm dứt thực hiện hợp đồng thuê nhà ở
>
> 1. Trong thời hạn thuê nhà ở theo thỏa thuận trong hợp đồng, bên cho thuê không được đơn phương chấm dứt thực hiện hợp đồng thuê nhà ở và thu hồi nhà ở đang cho thuê, trừ trường hợp quy định tại khoản 2 Điều này.
>
> 2. Bên cho thuê nhà ở có quyền đơn phương chấm dứt thực hiện hợp đồng thuê nhà ở và thu hồi nhà ở đang cho thuê khi thuộc một trong các trường hợp sau đây:
>
> a) Bên cho thuê nhà ở thuộc tài sản công, nhà ở xã hội, nhà ở cho lực lượng vũ trang nhân dân, nhà lưu trú công nhân trong khu công nghiệp cho thuê không đúng thẩm quyền hoặc không đúng đối tượng hoặc không đủ điều kiện theo quy định của pháp luật về nhà ở;
>
> b) Bên thuê không trả đủ tiền thuê nhà ở theo thỏa thuận trong hợp đồng từ 03 tháng trở lên mà không có lý do đã được thỏa thuận trong hợp đồng;
>
> c) Bên thuê sử dụng nhà ở không đúng mục đích đã thỏa thuận trong hợp đồng;
>
> d) Bên thuê tự ý đục phá, cơi nới, cải tạo, phá dỡ nhà ở đang thuê;
>
> đ) Bên thuê chuyển đổi, cho mượn, cho thuê lại nhà ở đang thuê mà không có sự đồng ý của bên cho thuê;
>
> e) Bên thuê làm mất trật tự, vệ sinh môi trường, ảnh hưởng nghiêm trọng đến sinh hoạt của những người xung quanh đã được bên cho thuê nhà ở hoặc tổ trưởng tổ dân phố, trưởng thôn, làng, ấp, bản, buôn, phum, sóc lập biên bản đến lần thứ ba mà vẫn không khắc phục;
>
> g) Trường hợp quy định tại khoản 2 Điều 170 của Luật này.
>
> 3. Bên thuê nhà ở có quyền đơn phương chấm dứt thực hiện hợp đồng thuê nhà ở khi thuộc một trong các trường hợp sau đây:
>
> a) Bên cho thuê nhà ở không sửa chữa nhà ở khi có hư hỏng nặng;
>
> b) Bên cho thuê nhà ở tăng giá thuê nhà ở bất hợp lý hoặc tăng giá thuê mà không thông báo cho bên thuê nhà ở biết trước theo thỏa thuận trong hợp đồng;
>
> c) Khi quyền sử dụng nhà ở bị hạn chế do lợi ích của người thứ ba.
>
> 4. Bên đơn phương chấm dứt thực hiện hợp đồng thuê nhà ở phải thông báo bằng văn bản hoặc bằng hình thức khác theo thỏa thuận trong hợp đồng cho bên kia biết trước ít nhất 30 ngày, trừ trường hợp các bên có thỏa thuận khác; trường hợp vi phạm quy định tại khoản này mà gây thiệt hại thì phải bồi thường theo quy định của pháp luật.

### Điều 173 Luật Nhà ở (bản hợp nhất 79/VBHN-VPQH)

`VB:27/2023/QH15:D173`

> Điều 173. Quyền tiếp tục thuê nhà ở
>
> 1. Trường hợp chủ sở hữu nhà ở chết mà thời hạn thuê nhà ở vẫn còn thì bên thuê nhà ở được tiếp tục thuê đến hết thời hạn hợp đồng. Người thừa kế có trách nhiệm tiếp tục thực hiện hợp đồng thuê nhà ở đã ký kết trước đó, trừ trường hợp các bên có thỏa thuận khác. Trường hợp chủ sở hữu không có người thừa kế hợp pháp thì thực hiện theo quy định của Bộ luật Dân sự.
>
> 2. Trường hợp chủ sở hữu nhà ở chuyển quyền sở hữu nhà ở đang cho thuê cho người khác mà thời hạn thuê nhà ở vẫn còn thì bên thuê nhà ở được tiếp tục thuê đến hết thời hạn hợp đồng; chủ sở hữu nhà ở mới có trách nhiệm tiếp tục thực hiện hợp đồng thuê nhà ở đã ký kết trước đó, trừ trường hợp các bên có thỏa thuận khác.
>
> 3. Khi bên thuê nhà ở chết mà thời hạn thuê nhà ở vẫn còn thì người đang cùng sinh sống với bên thuê nhà ở được tiếp tục thuê đến hết thời hạn hợp đồng thuê nhà ở, trừ trường hợp thuê nhà ở công vụ hoặc các bên có thỏa thuận khác hoặc pháp luật có quy định khác.

### Điều 328 Bộ luật Dân sự

`09001000000000003000001500000000000000000003000000000000000032800000000000000000`

> Điều 9.1.LQ.328. Đặt cọc
>
> (Điều 328 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Đặt cọc là việc một bên (sau đây gọi là bên đặt cọc) giao cho bên kia (sau đây gọi là bên nhận đặt cọc) một khoản tiền hoặc kim khí quý, đá quý hoặc vật có giá trị khác (sau đây gọi chung là tài sản đặt cọc) trong một thời hạn để bảo đảm giao kết hoặc thực hiện hợp đồng.
>
> 2. Trường hợp hợp đồng được giao kết, thực hiện thì tài sản đặt cọc được trả lại cho bên đặt cọc hoặc được trừ để thực hiện nghĩa vụ trả tiền; nếu bên đặt cọc từ chối việc giao kết, thực hiện hợp đồng thì tài sản đặt cọc thuộc về bên nhận đặt cọc; nếu bên nhận đặt cọc từ chối việc giao kết, thực hiện hợp đồng thì phải trả cho bên đặt cọc tài sản đặt cọc và một khoản tiền tương đương giá trị tài sản đặt cọc, trừ trường hợp có thoả thuận khác.

### Điều 357 Bộ luật Dân sự

`09001000000000003000001500000000000000000004000000000000000035700000000000000000`

> Điều 9.1.LQ.357. Trách nhiệm do chậm thực hiện nghĩa vụ trả tiền
>
> (Điều 357 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Trường hợp bên có nghĩa vụ chậm trả tiền thì bên đó phải trả lãi đối với số tiền chậm trả tương ứng với thời gian chậm trả.
>
> 2. Lãi suất phát sinh do chậm trả tiền được xác định theo thỏa thuận của các bên nhưng không được vượt quá mức lãi suất được quy định tại khoản 1 Điều 468 của Bộ luật này; nếu không có thỏa thuận thì thực hiện theo quy định tại khoản 2 Điều 468 của Bộ luật này.

### Điều 398 Bộ luật Dân sự

`09001000000000003000001500000000000000000007000000000000000039800000000000000000`

> Điều 9.1.LQ.398. Nội dung của hợp đồng
>
> (Điều 398 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Các bên trong hợp đồng có quyền thỏa thuận về nội dung trong hợp đồng.
>
> 2. Hợp đồng có thể có các nội dung sau đây:
>
> a) Đối tượng của hợp đồng;
>
> b) Số lượng, chất lượng;
>
> c) Giá, phương thức thanh toán;
>
> d) Thời hạn, địa điểm, phương thức thực hiện hợp đồng;
>
> đ) Quyền, nghĩa vụ của các bên;
>
> e) Trách nhiệm do vi phạm hợp đồng;
>
> g) Phương thức giải quyết tranh chấp.

### Điều 400 Bộ luật Dân sự

`09001000000000003000001500000000000000000007000000000000000040000000000000000000`

> Điều 9.1.LQ.400. Thời điểm giao kết hợp đồng
>
> (Điều 400 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Hợp đồng được giao kết vào thời điểm bên đề nghị nhận được chấp nhận giao kết.
>
> 2. Trường hợp các bên có thỏa thuận im lặng là sự trả lời chấp nhận giao kết hợp đồng trong một thời hạn thì thời điểm giao kết hợp đồng là thời điểm cuối cùng của thời hạn đó.
>
> 3. Thời điểm giao kết hợp đồng bằng lời nói là thời điểm các bên đã thỏa thuận về nội dung của hợp đồng.
>
> 4. Thời điểm giao kết hợp đồng bằng văn bản là thời điểm bên sau cùng ký vào văn bản hay bằng hình thức chấp nhận khác được thể hiện trên văn bản.
>
> Trường hợp hợp đồng giao kết bằng lời nói và sau đó được xác lập bằng văn bản thì thời điểm giao kết hợp đồng được xác định theo khoản 3 Điều này.

### Điều 401 Bộ luật Dân sự

`09001000000000003000001500000000000000000007000000000000000040100000000000000000`

> Điều 9.1.LQ.401. Hiệu lực của hợp đồng
>
> (Điều 401 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Hợp đồng được giao kết hợp pháp có hiệu lực từ thời điểm giao kết, trừ trường hợp có thỏa thuận khác hoặc luật liên quan có quy định khác.
>
> 2. Từ thời điểm hợp đồng có hiệu lực, các bên phải thực hiện quyền và nghĩa vụ đối với nhau theo cam kết. Hợp đồng chỉ có thể bị sửa đổi hoặc hủy bỏ theo thỏa thuận của các bên hoặc theo quy định của pháp luật.

### Điều 421 Bộ luật Dân sự

`09001000000000003000001500000000000000000007000000000000000042100000000000000000`

> Điều 9.1.LQ.421. Sửa đổi hợp đồng
>
> (Điều 421 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Các bên có thể thoả thuận sửa đổi hợp đồng.
>
> 2. Hợp đồng có thể được sửa đổi theo quy định tại Điều 420 của Bộ luật này.
>
> 3. Hợp đồng sửa đổi phải tuân theo hình thức của hợp đồng ban đầu.

### Điều 428 Bộ luật Dân sự

`09001000000000003000001500000000000000000007000000000000000042800000000000000000`

> Điều 9.1.LQ.428. Đơn phương chấm dứt thực hiện hợp đồng
>
> (Điều 428 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Một bên có quyền đơn phương chấm dứt thực hiện hợp đồng và không phải bồi thường thiệt hại khi bên kia vi phạm nghiêm trọng nghĩa vụ trong hợp đồng hoặc các bên có thỏa thuận hoặc pháp luật có quy định.
>
> 2. Bên đơn phương chấm dứt thực hiện hợp đồng phải thông báo ngay cho bên kia biết về việc chấm dứt hợp đồng, nếu không thông báo mà gây thiệt hại thì phải bồi thường.
>
> 3. Khi hợp đồng bị đơn phương chấm dứt thực hiện thì hợp đồng chấm dứt kể từ thời điểm bên kia nhận được thông báo chấm dứt. Các bên không phải tiếp tục thực hiện nghĩa vụ, trừ thỏa thuận về phạt vi phạm, bồi thường thiệt hại và thỏa thuận về giải quyết tranh chấp. Bên đã thực hiện nghĩa vụ có quyền yêu cầu bên kia thanh toán phần nghĩa vụ đã thực hiện.
>
> 4. Bên bị thiệt hại do hành vi không thực hiện đúng nghĩa vụ trong hợp đồng của bên kia được bồi thường.
>
> 5. Trường hợp việc đơn phương chấm dứt thực hiện hợp đồng không có căn cứ quy định tại khoản 1 Điều này thì bên đơn phương chấm dứt thực hiện hợp đồng được xác định là bên vi phạm nghĩa vụ và phải thực hiện trách nhiệm dân sự theo quy định của Bộ luật này, luật khác có liên quan do không thực hiện đúng nghĩa vụ trong hợp đồng.

### Điều 468 Bộ luật Dân sự

`09001000000000003000001600000000000000000004000000000000000046800000000000000000`

> Điều 9.1.LQ.468. Lãi suất
>
> (Điều 468 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Lãi suất vay do các bên thỏa thuận.
>
> Trường hợp các bên có thỏa thuận về lãi suất thì lãi suất theo thỏa thuận không được vượt quá 20%/năm của khoản tiền vay, trừ trường hợp luật khác có liên quan quy định khác. Căn cứ tình hình thực tế và theo đề xuất của Chính phủ, Ủy ban thường vụ Quốc hội quyết định điều chỉnh mức lãi suất nói trên và báo cáo Quốc hội tại kỳ họp gần nhất.
>
> Trường hợp lãi suất theo thỏa thuận vượt quá lãi suất giới hạn được quy định tại khoản này thì mức lãi suất vượt quá không có hiệu lực.
>
> 2. Trường hợp các bên có thoả thuận về việc trả lãi, nhưng không xác định rõ lãi suất và có tranh chấp về lãi suất thì lãi suất được xác định bằng 50% mức lãi suất giới hạn quy định tại khoản 1 Điều này tại thời điểm trả nợ.

### Điều 472 Bộ luật Dân sự

`09001000000000003000001600000000000000000005000000000000000047200000000000000000`

> Điều 9.1.LQ.472. Hợp đồng thuê tài sản
>
> (Điều 472 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Hợp đồng thuê tài sản là sự thỏa thuận giữa các bên, theo đó bên cho thuê giao tài sản cho bên thuê để sử dụng trong một thời hạn, bên thuê phải trả tiền thuê.
>
> Hợp đồng thuê nhà ở, hợp đồng thuê nhà để sử dụng vào mục đích khác được thực hiện theo quy định của Bộ luật này, Luật nhà ở và quy định khác của pháp luật có liên quan.

### Điều 473 Bộ luật Dân sự

`09001000000000003000001600000000000000000005000000000000000047300000000000000000`

> Điều 9.1.LQ.473. Giá thuê
>
> (Điều 473 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Giá thuê do các bên thoả thuận hoặc do người thứ ba xác định theo yêu cầu của các bên, trừ trường hợp luật có quy định khác.
>
> 2. Trường hợp không có thỏa thuận hoặc thỏa thuận không rõ ràng thì giá thuê được xác định theo giá thị trường tại địa điểm và thời điểm giao kết hợp đồng thuê.

### Điều 474 Bộ luật Dân sự

`09001000000000003000001600000000000000000005000000000000000047400000000000000000`

> Điều 9.1.LQ.474. Thời hạn thuê
>
> (Điều 474 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Thời hạn thuê do các bên thoả thuận; nếu không có thoả thuận thì được xác định theo mục đích thuê.
>
> 2. Trường hợp các bên không thoả thuận về thời hạn thuê và thời hạn thuê không thể xác định được theo mục đích thuê thì mỗi bên có quyền chấm dứt hợp đồng bất cứ lúc nào, nhưng phải thông báo cho bên kia trước một thời gian hợp lý.

### Điều 475 Bộ luật Dân sự

`09001000000000003000001600000000000000000005000000000000000047500000000000000000`

> Điều 9.1.LQ.475. Cho thuê lại
>
> (Điều 475 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> Bên thuê có quyền cho thuê lại tài sản mà mình đã thuê, nếu được bên cho thuê đồng ý.

### Điều 476 Bộ luật Dân sự

`09001000000000003000001600000000000000000005000000000000000047600000000000000000`

> Điều 9.1.LQ.476. Giao tài sản thuê
>
> (Điều 476 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Bên cho thuê phải giao tài sản cho bên thuê đúng số lượng, chất lượng, chủng loại, tình trạng, thời điểm, địa điểm đã thoả thuận và cung cấp thông tin cần thiết về việc sử dụng tài sản đó.
>
> 2. Trường hợp bên cho thuê chậm giao tài sản thì bên thuê có thể gia hạn giao tài sản hoặc hủy bỏ hợp đồng và yêu cầu bồi thường thiệt hại; nếu tài sản thuê không đúng chất lượng như thoả thuận thì bên thuê có quyền yêu cầu bên cho thuê sửa chữa, giảm giá thuê hoặc hủy bỏ hợp đồng và yêu cầu bồi thường thiệt hại.

### Điều 477 Bộ luật Dân sự

`09001000000000003000001600000000000000000005000000000000000047700000000000000000`

> Điều 9.1.LQ.477. Nghĩa vụ bảo đảm giá trị sử dụng của tài sản thuê
>
> (Điều 477 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Bên cho thuê phải bảo đảm tài sản thuê trong tình trạng như đã thoả thuận, phù hợp với mục đích thuê trong suốt thời gian cho thuê; phải sửa chữa những hư hỏng, khuyết tật của tài sản thuê, trừ hư hỏng nhỏ mà theo tập quán bên thuê phải tự sửa chữa.
>
> 2. Trường hợp tài sản thuê bị giảm sút giá trị sử dụng mà không do lỗi của bên thuê thì bên thuê có quyền yêu cầu bên cho thuê thực hiện một hoặc một số biện pháp sau đây:
>
> a) Sửa chữa tài sản;
>
> b) Giảm giá thuê;
>
> c) Đổi tài sản khác hoặc đơn phương chấm dứt thực hiện hợp đồng và yêu cầu bồi thường thiệt hại, nếu tài sản thuê có khuyết tật mà bên thuê không biết hoặc tài sản thuê không thể sửa chữa được mà do đó mục đích thuê không đạt được.
>
> 3. Trường hợp bên cho thuê đã được thông báo mà không sửa chữa hoặc sửa chữa không kịp thời thì bên thuê có quyền tự sửa chữa tài sản thuê với chi phí hợp lý, nhưng phải báo cho bên cho thuê và có quyền yêu cầu bên cho thuê thanh toán chi phí sửa chữa.

### Điều 478 Bộ luật Dân sự

`09001000000000003000001600000000000000000005000000000000000047800000000000000000`

> Điều 9.1.LQ.478. Nghĩa vụ bảo đảm quyền sử dụng tài sản cho bên thuê
>
> (Điều 478 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Bên cho thuê phải bảo đảm quyền sử dụng tài sản ổn định cho bên thuê.
>
> 2. Trường hợp có tranh chấp về quyền sở hữu đối với tài sản thuê mà bên thuê không được sử dụng tài sản ổn định thì bên thuê có quyền đơn phương chấm dứt thực hiện hợp đồng và yêu cầu bồi thường thiệt hại.

### Điều 479 Bộ luật Dân sự

`09001000000000003000001600000000000000000005000000000000000047900000000000000000`

> Điều 9.1.LQ.479. Nghĩa vụ bảo quản tài sản thuê
>
> (Điều 479 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Bên thuê phải bảo quản tài sản thuê, phải bảo dưỡng và sửa chữa nhỏ; nếu làm mất, hư hỏng thì phải bồi thường.
>
> Bên thuê không chịu trách nhiệm về những hao mòn tự nhiên do sử dụng tài sản thuê.
>
> 2. Bên thuê có thể tu sửa và làm tăng giá trị tài sản thuê, nếu được bên cho thuê đồng ý và có quyền yêu cầu bên cho thuê thanh toán chi phí hợp lý.

### Điều 480 Bộ luật Dân sự

`09001000000000003000001600000000000000000005000000000000000048000000000000000000`

> Điều 9.1.LQ.480. Nghĩa vụ sử dụng tài sản thuê đúng công dụng, mục đích
>
> (Điều 480 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Bên thuê phải sử dụng tài sản thuê theo đúng công dụng của tài sản và đúng mục đích đã thoả thuận.
>
> 2. Trường hợp bên thuê sử dụng tài sản không đúng mục đích, không đúng công dụng thì bên cho thuê có quyền đơn phương chấm dứt thực hiện hợp đồng và yêu cầu bồi thường thiệt hại.

### Điều 481 Bộ luật Dân sự

`09001000000000003000001600000000000000000005000000000000000048100000000000000000`

> Điều 9.1.LQ.481. Trả tiền thuê
>
> (Điều 481 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Bên thuê phải trả đủ tiền thuê đúng thời hạn đã thoả thuận; nếu không có thoả thuận về thời hạn trả tiền thuê thì thời hạn trả tiền thuê được xác định theo tập quán nơi trả tiền; nếu không thể xác định được thời hạn theo tập quán thì bên thuê phải trả tiền khi trả lại tài sản thuê.
>
> 2. Trường hợp các bên thoả thuận việc trả tiền thuê theo kỳ hạn thì bên cho thuê có quyền đơn phương chấm dứt thực hiện hợp đồng, nếu bên thuê không trả tiền trong ba kỳ liên tiếp, trừ trường hợp có thỏa thuận khác hoặc pháp luật có quy định khác.

### Điều 482 Bộ luật Dân sự

`09001000000000003000001600000000000000000005000000000000000048200000000000000000`

> Điều 9.1.LQ.482. Trả lại tài sản thuê
>
> (Điều 482 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)
>
> 1. Bên thuê phải trả lại tài sản thuê trong tình trạng như khi nhận, trừ hao mòn tự nhiên hoặc theo đúng như tình trạng đã thoả thuận; nếu giá trị của tài sản thuê bị giảm sút so với tình trạng khi nhận thì bên cho thuê có quyền yêu cầu bồi thường thiệt hại, trừ hao mòn tự nhiên.
>
> 2. Trường hợp tài sản thuê là động sản thì địa điểm trả lại tài sản thuê là nơi cư trú hoặc trụ sở của bên cho thuê, trừ trường hợp có thoả thuận khác.
>
> 3. Trường hợp tài sản thuê là gia súc thì bên thuê phải trả lại gia súc đã thuê và cả gia súc được sinh ra trong thời gian thuê, trừ trường hợp có thoả thuận khác. Bên cho thuê phải thanh toán chi phí chăm sóc gia súc được sinh ra cho bên thuê.
>
> 4. Khi bên thuê chậm trả tài sản thuê thì bên cho thuê có quyền yêu cầu bên thuê trả lại tài sản thuê, trả tiền thuê trong thời gian chậm trả và phải bồi thường thiệt hại; bên thuê phải trả tiền phạt vi phạm do chậm trả tài sản thuê, nếu có thoả thuận.
>
> 5. Bên thuê phải chịu rủi ro xảy ra đối với tài sản thuê trong thời gian chậm trả.

### Điều 26 Bộ luật Tố tụng dân sự

`37005000000000001000003000000000000000000010000000000000000002600000000000000000`

> Điều 37.5.LQ.26. Những tranh chấp về dân sự thuộc thẩm quyền giải quyết của Tòa án
>
> (Điều 26 Bộ luật số 92/2015/QH13, có hiệu lực thi hành kể từ ngày 01/07/2016)
>
> 1. Tranh chấp về quốc tịch Việt Nam giữa cá nhân với cá nhân.
>
> 2. Tranh chấp về quyền sở hữu và các quyền khác đối với tài sản.
>
> 3. Tranh chấp về giao dịch dân sự, hợp đồng dân sự.
>
> 4. Tranh chấp về quyền sở hữu trí tuệ, chuyển giao công nghệ, trừ trường hợp quy định tại khoản 2 Điều 30 của Bộ luật này.
>
> 5. Tranh chấp về thừa kế tài sản.
>
> 6. Tranh chấp về bồi thường thiệt hại ngoài hợp đồng.
>
> 7. Tranh chấp về bồi thường thiệt hại do áp dụng biện pháp ngăn chặn hành chính không đúng theo quy định của pháp luật về cạnh tranh, trừ trường hợp yêu cầu bồi thường thiệt hại được giải quyết trong vụ án hành chính.
>
> 8. Tranh chấp về khai thác, sử dụng tài nguyên nước, xả thải vào nguồn nước theo quy định của Luật tài nguyên nước.
>
> 9. Tranh chấp đất đai theo quy định của pháp luật về đất đai; tranh chấp về quyền sở hữu, quyền sử dụng rừng theo quy định của Luật bảo vệ và phát triển rừng.
>
> 10. Tranh chấp liên quan đến hoạt động nghiệp vụ báo chí theo quy định của pháp luật về báo chí.
>
> 11. Tranh chấp liên quan đến yêu cầu tuyên bố văn bản công chứng vô hiệu.
>
> 12. Tranh chấp liên quan đến tài sản bị cưỡng chế để thi hành án theo quy định của pháp luật về thi hành án dân sự.
>
> 13. Tranh chấp về kết quả bán đấu giá tài sản, thanh toán phí tổn đăng ký mua tài sản bán đấu giá theo quy định của pháp luật về thi hành án dân sự.
>
> 14. Các tranh chấp khác về dân sự, trừ trường hợp thuộc thẩm quyền giải quyết của cơ quan, tổ chức khác theo quy định của pháp luật.

### Điều 12 Thông tư 60/2025/TT-BCT (bản ký ngày 02/12/2025, trang 10–11)

`VB:60/2025/TT-BCT:D12`, chép từ bản quét. Khoản 5:

> 5. Bên mua điện sử dụng vào mục đích sinh hoạt của người thuê nhà để ở áp dụng như sau:
>
> a) Tại mỗi địa chỉ nhà cho thuê, bên bán điện chỉ giao kết một hợp đồng mua bán điện duy nhất. Chủ nhà cho thuê có trách nhiệm cung cấp thông tin về cư trú tại địa điểm sử dụng điện của người thuê nhà;
>
> b) Đối với trường hợp cho hộ gia đình thuê: Chủ nhà trực tiếp giao kết hợp đồng mua bán điện hoặc ủy quyền cho hộ gia đình thuê nhà giao kết hợp đồng mua bán điện (có cam kết thanh toán tiền điện), mỗi hộ gia đình thuê nhà được tính một định mức;
>
> c) Trường hợp cho sinh viên và người lao động thuê nhà (bên thuê nhà không phải là một hộ gia đình):
>
> - Đối với trường hợp bên thuê nhà có hợp đồng thuê nhà từ 12 tháng trở lên và có đăng ký tạm trú, thường trú (xác định theo thông tin về cư trú tại địa điểm sử dụng điện) thì chủ nhà trực tiếp giao kết hợp đồng mua bán điện hoặc đại diện bên thuê nhà giao kết hợp đồng mua bán điện (có cam kết thanh toán tiền điện của chủ nhà);
>
> - Trường hợp thời hạn cho thuê nhà dưới 12 tháng và chủ nhà không thực hiện kê khai được đầy đủ số người sử dụng điện thì áp dụng giá bán lẻ điện sinh hoạt của bậc 2: Từ 101 - 200 kWh cho toàn bộ sản lượng điện đo đếm được tại công tơ;
>
> - Trường hợp chủ nhà kê khai được đầy đủ số người sử dụng điện thì bên bán điện có trách nhiệm cấp định mức cho chủ nhà căn cứ vào thông tin về cư trú tại địa điểm sử dụng điện; cứ 04 (bốn) người được tính là một hộ sử dụng điện để tính số định mức áp dụng giá bán lẻ điện sinh hoạt, cụ thể: 01 (một) người được tính là 1/4 định mức, 02 (hai) người được tính là 1/2 định mức, 03 (ba) người được tính là 3/4 định mức, 04 (bốn) người được tính là 01 định mức. Khi có thay đổi về số người thuê nhà, chủ nhà cho thuê có trách nhiệm thông báo cho bên bán điện để điều chỉnh định mức tính toán tiền điện;
>
> - Trường hợp người thuê nhà không giao kết hợp đồng trực tiếp với bên bán điện thì tổng tiền điện chủ nhà cho thuê thu của người thuê nhà không được vượt quá tiền điện trong hoá đơn tiền điện hằng tháng do đơn vị bán lẻ điện phát hành;
>
> - Bên bán điện được phép yêu cầu bên mua điện cung cấp thông tin về cư trú tại địa điểm sử dụng điện để làm căn cứ xác định số người tính số định mức khi tính toán hóa đơn tiền điện.

### Điều 13 Nghị định 133/2026/NĐ-CP (bản ký ngày 06/4/2026, trang 16–17)

`VB:133/2026/NĐ-CP:D13`, chép từ bản quét. Khoản 7 và khoản 11 điểm c:

> 7. Phạt tiền từ 20.000.000 đồng đến 30.000.000 đồng đối với người cho thuê nhà thu tiền điện của người thuê nhà cao hơn quy định trong trường hợp mua điện theo giá bán lẻ điện để phục vụ mục đích sinh hoạt.
>
> 11. (…) c) Buộc nộp lại số lợi bất hợp pháp có được do thực hiện vi phạm hành chính (bao gồm cả mọi chi phí phát sinh do hành vi vi phạm gây ra) để hoàn trả cho cá nhân, tổ chức bị chiếm đoạt đối với hành vi vi phạm quy định tại khoản 7 Điều này. Người cho thuê nhà phải hoàn trả cho người thuê nhà số tiền đã thu thừa cộng với lãi suất do hai bên thỏa thuận trong hợp đồng. Trường hợp không xác định được cá nhân, tổ chức để hoàn trả thì nộp toàn bộ số tiền chênh lệch vào ngân sách nhà nước.
