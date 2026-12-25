# Hiệu lực của các luật mà mẫu văn bản và bộ rà soát đang dựa vào

Tra ngày 25/12/2026. **Chủ dự án đã duyệt 15/16 văn bản ngày 25/12/2026**; Thông tư 01/2020/TT-BTP giữ "chưa xác minh". 6 văn bản trong số đã duyệt có dòng ở `services/lawdata/hieu_luc_van_ban.json` (91/2015, 45/2019, 52/2014, 36/2005, 19/2023, 92/2015) và đã chuyển thành "còn hiệu lực". Chưa đổi gì trong mẫu hay bộ rà soát.

**Kết luận: không thấy văn bản nào trong 16 văn bản dưới đây đã hết hiệu lực; 1 văn bản chưa xác minh được bằng nguồn chính thức (Thông tư 01/2020/TT-BTP). Ba luật về đất đai, nhà ở, kinh doanh bất động sản đã có luật thay thế được thông qua, hiệu lực 1/7/2027. Luật Thương mại 2005 mất nhiều phần từ 1/1/2028.**

Cách tra: tìm câu bãi bỏ hoặc thay thế trong 362 luật, pháp lệnh đã tải từ Công báo; tìm văn bản mới nhất trên Công báo còn lấy luật đó làm căn cứ; đối chiếu danh sách 38 luật Quốc hội thông qua tháng 11/2026 và chương trình lập pháp 2027. "Còn được viện dẫn" là bằng chứng gián tiếp: cho biết tới ngày đó cơ quan nhà nước vẫn áp dụng, không phải một lời xác nhận hiệu lực.

## 1. Bốn luật cần xem trước

| Văn bản | Kết luận | Luật thay thế đã ban hành? | Nguồn chính thức |
|---|---|---|---|
| Bộ luật Dân sự 91/2015/QH13 | **Còn hiệu lực** | Không | [Luật 27/2026/QH16](https://congbao.chinhphu.vn/van-ban/luat-so-27-2026-qh16-472123.htm), Điều 5 khoản 2 (Công báo 24/12/2026): hợp đồng giao kết từ 1/1/2028 "thực hiện theo quy định của Bộ luật Dân sự số 91/2015/QH13" |
| Bộ luật Lao động 45/2019/QH14 | **Còn hiệu lực**, sửa một số điều từ 1/3/2027 | Không, chỉ có luật sửa đổi | [Luật 52/2026/QH16](https://congbao.chinhphu.vn/van-ban/luat-so-52-2026-qh16-472146.htm), Điều 1 và Điều 6 khoản 1 (Công báo 25/12/2026) |
| Luật Hôn nhân và gia đình 52/2014/QH13 | **Còn hiệu lực** (bằng chứng gián tiếp) | Không thấy | [Nghị định 109/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-109-2026-nd-cp-469352.htm) ngày 1/4/2026 lấy làm căn cứ; [văn bản hợp nhất 121/VBHN-VPQH](https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-121-vbhn-vpqh-46059.htm) |
| Luật Thương mại 36/2005/QH11 | **Còn hiệu lực**, sửa từ 1/7/2027, **bị bãi bỏ nhiều phần từ 1/1/2028** | Không, chỉ có luật sửa đổi | [Luật 27/2026/QH16](https://congbao.chinhphu.vn/van-ban/luat-so-27-2026-qh16-472123.htm), Điều 1 khoản 11, Điều 5 khoản 1 và 2 |

Cả bốn đều không nằm trong 21 dự án luật Quốc hội dự kiến thông qua năm 2027 ([Nghị quyết 20/2026/UBTVQH16](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/9/nq_so_20_ve_chuong_trinh_lap_phap_2027.signed.pdf)). [Danh sách 38 luật tháng 11/2026](https://lsvn.vn/38-luat-va-18-nghi-quyet-duoc-quoc-hoi-thong-qua-tai-ky-hop-thu-2-a183517.html) (báo, không phải nguồn chính thức) cũng không có Bộ luật Dân sự hay Luật Hôn nhân và gia đình.

**Ảnh hưởng tới mã đang chạy:**

- **Luật Thương mại từ 1/1/2028.** Phần bị bãi bỏ gồm Điều 24, 25, 74, 76, Mục 2 Chương II, Mục 2 Chương III và toàn bộ Chương VII (chế tài: phạt vi phạm, bồi thường, lãi chậm trả, huỷ hợp đồng). Luật tách ngày: Điều 24, 74, Mục 2 Chương II, Mục 2 Chương III, Chương VII từ 1/1/2028; phần bãi bỏ còn lại từ 1/7/2027.
  - Quy tắc phạt 8% (`rules/thuong_mai.yaml`, Điều 301) đã có ngày dừng 31/12/2027, **khớp nguyên văn**. Trước đây ngày này chỉ dựa vào nguồn thứ cấp.
  - Bảng hướng dẫn khi bị vi phạm (`vi_pham/_can_cu.yaml`) dẫn Điều 37, 297, 300, 301, 302, 306, 307, 312, 319 và **chưa có ngày dừng**. Phạm vi mua bán và dịch vụ (`scopes/`) dẫn thêm Điều 24, 64, 74, 87, 292, 318. Chưa sai hôm nay; phải sửa trước 1/1/2028.
- **Bộ luật Lao động.** Các điều bộ rà soát đang dẫn (17, 20, 22, 24, 25, 26, 33, 36, 39, 41, 49, 50, 51, 98, 102, 113, 190) không điều nào bị Luật 52/2026 sửa. Câu hỏi chat về ngày nghỉ lễ thì có: Điều 112 thêm ngày 27/7 và 24/11.
- **Bộ luật Dân sự, Luật Hôn nhân và gia đình:** không phải đổi gì.

## 2. Các văn bản khác

| Văn bản | Nơi dùng | Kết luận | Nguồn |
|---|---|---|---|
| Luật Đất đai 31/2024/QH15 | hướng dẫn nhà đất, ghi chú phạm vi | Còn hiệu lực đến 30/6/2027; thay bởi 47/2026/QH16 | Ngày mở 24/12/2026 ghi trong `huong_dan.yaml`; luật mới **chưa có trên Công báo điện tử** hôm nay |
| Luật Nhà ở 27/2023/QH15 | hướng dẫn nhà đất, thuê nhà | Còn hiệu lực; luật mới 56/2026/QH16 hiệu lực 1/7/2027 | Chỉ có [báo](https://lsvn.vn/nguoi-thue-nha-o-thuoc-du-an-dau-tu-bang-von-nha-nuoc-khong-duoc-cho-thue-lai-cho-muon-a184067.html) và [trang luật](https://luatvietnam.vn/legal-updates/overview-of-the-housing-law-2026-no-56-2026-qh16-892-116810-article.html): **chưa xác minh được câu bãi bỏ** |
| Luật Kinh doanh bất động sản 29/2023/QH15 | ghi chú phạm vi mua bán | Còn hiệu lực; luật mới hiệu lực 1/7/2027, chưa rõ số hiệu | Chỉ có [báo](https://vietnamfinance.vn/tu-1-7-2027-loat-quy-dinh-moi-ve-kinh-doanh-bat-dong-san-nha-o-co-hieu-luc-d154320.html): **chưa xác minh** |
| Luật Bảo vệ quyền lợi người tiêu dùng 19/2023/QH15 | quy tắc và gợi ý sửa | Còn hiệu lực; Điều 28 bị sửa từ 1/7/2027, Điều 25 thì không | [Luật 27/2026/QH16](https://congbao.chinhphu.vn/van-ban/luat-so-27-2026-qh16-472123.htm), Điều 4 |
| Bộ luật Tố tụng dân sự 92/2015/QH13 | mẫu vay, xác nhận nợ (Điều 26) | Còn hiệu lực. Bản thay thế đang soạn, dự kiến thông qua 5/2028 | [Luật 142/2025/QH15](https://congbao.chinhphu.vn/van-ban/luat-so-142-2025-qh15-468702.htm) sửa một số điều; [Kế hoạch 683/KH-TANDTC](https://luatvietnam.vn/dan-su/ke-hoach-683-kh-tandtc-2026-nghien-cuu-xay-dung-bo-luat-to-tung-dan-su-sua-doi-455077-d6.html) |
| Luật Công chứng 46/2024/QH15 | hướng dẫn, mẫu vay | Còn hiệu lực, sửa từ 1/1/2027 | [Luật 04/2026/QH16](https://congbao.chinhphu.vn/van-ban/luat-so-04-2026-qh16-469531.htm); [Nghị định 413/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-413-2026-nd-cp-470967.htm) |
| Luật Các tổ chức tín dụng 32/2024/QH15 | ghi chú phạm vi vay | Còn hiệu lực | [Nghị định 436/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-436-2026-nd-cp-472104.htm) ngày 5/12/2026 lấy làm căn cứ |
| Luật Trí tuệ nhân tạo 134/2025/QH15 | ghi chú trong mã | Còn hiệu lực | [Nghị định 386/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-386-2026-nd-cp-470807.htm) |
| Nghị định 23/2015/NĐ-CP (chứng thực) | mẫu uỷ quyền, hướng dẫn | Còn hiệu lực, đã sửa nhiều lần | [Nghị định 18/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-18-2026-nd-cp-468765.htm), Điều 8 |
| Nghị định 145/2020/NĐ-CP | phạm vi lao động | Còn hiệu lực. Đang có dự thảo sửa | [Thông tư 74/2026/TT-BKHCN](https://congbao.chinhphu.vn/van-ban/thong-tu-so-74-2026-tt-bkhcn-472101.htm) ngày 2/12/2026; [tờ trình dự thảo](https://datafiles.chinhphu.vn/cpp/files/duthaovbpl/2026/Thang7/1.totrinhnd145.pdf) |
| Thông tư 01/2020/TT-BTP | mẫu uỷ quyền (Điều 14) | **Chưa xác minh.** Không thấy văn bản thay thế; [báo](https://lsvn.vn/de-xuat-quy-dinh-moi-khi-chung-thuc-so-yeu-ly-lich-a181508.html) nói đang có dự thảo thay thế | Không có nguồn chính thức |
| Nghị quyết 01/2019/NQ-HĐTP | quy tắc lãi | Còn hiệu lực. Trạng thái trên trang ghi "Đang có hiệu lực"; hiệu lực từ 15/3/2019 | [Văn bản quy phạm Tòa án](https://vbpq.toaan.gov.vn/webcenter/portal/htvb/chi-tiet?dDocName=TAND061339), do chủ dự án cung cấp, mở ngày 25/12/2026 |

Ba số hiệu khác có trong mã (47/2010/QH12, 65/2014/QH13, 66/2014/QH13) và 45/2013/QH13 chỉ nằm trong ghi chú "kho không có văn bản này", không làm căn cứ cho kết luận nào.

## 3. Điều cần biết thêm

- Trong 38 luật vừa thông qua còn các luật thay toàn bộ luật cũ mà Công báo điện tử chưa đăng, vd Luật sư, Nuôi con nuôi, Đấu giá tài sản, Xử lý vi phạm hành chính, Ban hành văn bản quy phạm pháp luật, Ngân sách nhà nước. Danh sách 60 văn bản đã duyệt **chưa có ngày hết hiệu lực** của các luật cũ tương ứng. Khi Công báo đăng thì phải tra bổ sung, sớm nhất là trước 1/3/2027. Mốc từng luật: [luat-can-nap.md](luat-can-nap.md), mục 3 (Luật Xử lý vi phạm hành chính mới áp dụng từ 1/1/2028).
- Sổ cái chỉ ghi được ngày hết hiệu lực của cả văn bản. Luật Thương mại hết hiệu lực từng phần theo ngày nên không ghi vào được; phải xử lý ở bộ rà soát.
