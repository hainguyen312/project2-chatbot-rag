# Số đo dữ liệu và retrieval

Ngày đo: 25/12/2026. Mới xong phần 1 (độ phủ dữ liệu). Phần 2 (đo đường chạy thật) và phần 3 (sửa bảng trong đồ án) chưa làm.

Mô hình: chỉ `text-embedding-3-small` để nhúng câu tìm, như production; không gọi mô hình trả lời, không gọi Tavily. Production chỉ đọc.

## 1. Phạm vi dữ liệu

Production đã nạp bản Pháp Điển 4/12/2026 (duyệt ngày 4/12/2026).

| Trong bảng `pddieu` | Số dòng |
|---|---|
| Giữ nguyên so với lần nạp trước | 56.692 |
| Có sửa nội dung hoặc nguồn | 6.722 |
| Mới | 4.467 |
| **Cộng: bản 4/12/2026** | **67.881** |
| Cũ, không có ở bản mới, bị đánh dấu hết hiệu lực | 3.292 |
| Thêm tay từ văn bản (mã `VB:`) | 0 |
| **Tổng** | **71.173** |

**98 đề mục "không còn" ở bản mới: 96 đề mục vốn đã rỗng ở bản 306 đề mục trong repo.** Chúng chỉ có tên, không có điều nào. Đất đai, Nhà ở, Bảo hiểm xã hội, Giao thông đường bộ, Trật tự an toàn giao thông đường bộ, Công chứng, Sở hữu trí tuệ đều thuộc nhóm này, nên dữ liệu trong repo và production chưa từng có nội dung các đề mục đó. Chỉ Thanh niên (126 điều) và Khuyến công (96 điều) là từng có nội dung rồi mất.

- 11 đề mục ghi "loại bỏ". 5 đề mục khác vẫn có ở bản mới dưới mã khác. Còn lại **80 lĩnh vực thiếu thật** (đã gộp tên trùng).
- Bản mới còn 8 đề mục ghi "loại bỏ" nhưng vẫn có điều, 4.817 điều: Viên chức, Hàng không dân dụng, Thi hành án hình sự, Thi hành tạm giữ tạm giam, Tương trợ tư pháp, Tín ngưỡng tôn giáo, Dân số, Thuế tiêu thụ đặc biệt.
- Danh sách đầy đủ: `law-crawler/de_muc_thieu_20261204.json`. Chưa nối vào chat.

Lĩnh vực thiếu người dân hay hỏi: đất đai, nhà ở, xây dựng, kinh doanh bất động sản, bảo hiểm xã hội, giao thông đường bộ, khám chữa bệnh, công chứng, sở hữu trí tuệ, bảo vệ môi trường, tổ chức tín dụng, thuế giá trị gia tăng, thuế thu nhập doanh nghiệp, đầu tư, đấu thầu, phá sản, cán bộ công chức, công đoàn. Mức phạt của một số lĩnh vực này vẫn có một phần, vì các nghị định xử phạt nằm ở đề mục Xử lý vi phạm hành chính.

## 2. Điều đã hết hiệu lực

Chạy đúng `vector_search` của agent trên production, câu tìm là câu gốc.

| | Kết quả |
|---|---|
| Câu có điều bị đánh dấu hết hiệu lực trong 10 kết quả đầu | 77/461 |
| … trong 5 kết quả đầu | 2/461 |
| Những điều đó có nhãn cho mô hình (`tinh_trang_hieu_luc`) | tất cả |
| Có nhãn cho người dùng | **không**: `_build_passages` bỏ mất trường này, giao diện không hiện gì |

Điểm của điều hết hiệu lực bị nhân 0,4 nên thường xuống cuối, nhưng vẫn được trả về.

### 2.1. Nhãn "hết hiệu lực" đang sai ở nhiều điều

Lúc nạp, điều nào vắng mặt ở bản mới thì bị ghi hết hiệu lực. Vắng mặt không có nghĩa là hết hiệu lực. 3.292 dòng gồm:

| Nhóm | Số dòng | Thực tế |
|---|---|---|
| Tiêu đề mục, phần… bị bản nạp cũ lưu thành điều | 1.660 | không phải điều luật |
| Cùng điều, cùng nội dung, chỉ đổi mã (đề mục Thương mại 34.11 thành 34.13) | 449 | **vẫn nằm trong bản mới** |
| Cùng điều, đổi mã và đổi nội dung | 89 | bản mới có nội dung mới hơn |
| Văn bản vẫn còn ở bản mới, riêng điều này không | 404 | chưa xác minh |
| Cả văn bản không còn ở bản mới | 690 | chưa xác minh; có văn bản vẫn còn hiệu lực |

Ba ví dụ, lấy nguyên từ kết quả production:

1. "bên bán giao hàng không đúng hợp đồng thương mại thì sao": Điều 41 Luật Thương mại đứng đầu, không nhãn. Bản sao mã cũ của chính điều đó đứng thứ 6, kèm nhãn cho mô hình "Văn bản 36/2005/QH11 đã hết hiệu lực". Luật này vẫn còn hiệu lực ([LuatVietnam](https://luatvietnam.vn/linh-vuc-khac/luat-thuong-mai-so-36-2005-qh11-con-hieu-luc-khong-883-105487-article.html)). Điều hợp lệ và bản "hết hiệu lực" cùng số hiệu xuất hiện chung ở 12/461 câu.
2. "quyền và nghĩa vụ của thanh niên": 9/10 kết quả đầu mang nhãn hết hiệu lực, có Điều 4 Luật Thanh niên 57/2020/QH14. Luật này vẫn còn hiệu lực, được sửa đổi năm 2025 ([bản trên Thư viện Pháp luật](https://thuvienphapluat.vn/van-ban/Van-hoa-Xa-hoi/Luat-thanh-nien-so-57-2020-QH14-416260.aspx), [kế hoạch 2026 của Bộ Tư pháp](https://portalmedia.moj.gov.vn/api/v1/files/qd1131-btp-ban-hanh-kh-thuc-hien-qlnn-ve-thanh-nien-2026-019e4959e67e7d1292de25e06780d393.pdf)).
3. "trợ cấp thất nghiệp được tính như thế nào": 4 điều của Nghị định 374/2025/NĐ-CP đứng đầu; 6 điều theo Luật Việc làm 38/2013/QH13 và văn bản hướng dẫn cũ đứng sau, có nhãn. Đây là trường hợp chạy đúng ý.

### 2.2. Luật hết hiệu lực mà không có nhãn

Bản 4/12/2026 vẫn chứa 37 điều của Luật Cư trú 81/2006/QH11 và không có Luật Cư trú 68/2020/QH14. Luật 2006 hết hiệu lực từ 1/7/2021 ([Tạp chí Luật sư Việt Nam](https://lsvn.vn/luat-cu-tru-nam-2020-bao-dam-thuc-hien-tot-hon-quyen-tu-do-cu-tru-cua-cong-dan1630192565-a108188.html)). Câu "đăng ký tạm trú" nhận Điều 30 Luật 2006 ở vị trí đầu, điểm 0,985, không có nhãn nào. Chưa đếm được còn bao nhiêu văn bản như vậy: sổ văn bản (`vanban`) ở production đang rỗng.

## 3. Đề xuất buộc tìm web theo lĩnh vực thiếu

Luật đề xuất: câu hỏi có từ thuộc một lĩnh vực thiếu thì buộc `web_search`, dù không nêu tên luật. Từ điển: `evaluation/do_phu/tu_dien_linh_vuc_thieu.yaml`, AI viết trước khi đọc các bộ câu, không chỉnh sau khi đo. Nhãn từng câu do AI gán trước khi đo, chưa ai duyệt; sau khi đo chỉ sửa một câu lặp bị gán hai nhãn. **Chưa bật.**

Đo trên 472 câu có sẵn (461 câu khác nhau), điểm và kết quả tìm lấy từ production:

| | Trước | Sau |
|---|---|---|
| Câu bị buộc tìm web | 18,6% | **30,5%** (tăng 11,9 điểm) |
| Câu thuộc lĩnh vực thiếu được buộc | 16/45 | **38/45** |

56 câu bị buộc thêm: 22 câu thuộc lĩnh vực thiếu, 17 câu thuộc một phần (chủ yếu thuê nhà), **17 câu buộc oan**.

- "Hàng xóm xây nhà lấn sang đất nhà tôi": trước không bị buộc, sau có.
- Buộc oan nhiều nhất là từ "ngân hàng" (7 câu).
- Còn sót 7 câu, vd "hàng xóm lấn qua đất nhà tôi cả mét", "quyền và nghĩa vụ cơ bản của thanh niên".
- Mức tăng vượt 10 điểm, là ngưỡng dừng đã dùng ở #78. Mỗi lần tìm web tốn 2 credit Tavily.
- Khác với chạy thật: agent tự viết câu tìm và có thể tự gọi web, nên số câu thật sự tốn thêm credit sẽ thấp hơn.

Hướng khác, chưa đo: bước viết lại câu hỏi đã gọi `gpt-4o-mini` cho mỗi câu; có thể bảo nó chọn thêm một lĩnh vực trong danh sách thiếu. Không thêm lời gọi nào, và hiểu được câu không dùng đúng từ khoá.

Ngưỡng điểm 0,5 chỉ kích hoạt ở 12/472 câu.

## 4. Công cụ nạp văn bản ở trang admin

Chỉ đọc code và chạy test; chưa thử với trang Công báo thật.

- **Nạp luật từ Công báo: có.** Nhận link trang văn bản `congbao.chinhphu.vn/….htm`, link PDF, hoặc tệp PDF. Văn bản được tách điều, chờ admin duyệt rồi mới ghi.
- **Giới hạn:** trang có nhiều tệp PDF thì chỉ lấy tệp đầu tiên, nên luật dài chia nhiều phần có thể thiếu điều. Cần đếm số điều trước khi duyệt.
- **Chuyển mã `VB:` sang mã Pháp Điển: có**, tự động khi nạp bản mới, nếu trùng số điều và số hiệu. Mã cũ được giữ trong `mapc_alias` để đoạn chat cũ vẫn mở được.

Ba lỗi tìm thấy, chưa sửa, đã ghi thành test đánh dấu "lỗi đã biết" (`tests/test_lawdata_phapdien.py`):

1. Nguồn ghi dạng liên kết `<a href=…>Điều 5</a>` thì không đọc được số điều. 1.941/67.881 điều của bản mới không đọc được số điều hoặc số hiệu, nên nếu trùng với mã `VB:` thì hai bản cùng tồn tại.
2. Điều chỉ đổi mã bị ghi hết hiệu lực (nguyên nhân của 538 dòng ở mục 2.1).
3. Điều từng vắng mặt mà có lại ở bản sau vẫn mang nhãn hết hiệu lực. Khi Pháp Điển đăng lại đề mục Thanh niên với mã cũ, luật này sẽ vẫn bị coi là hết hiệu lực.

## 5. Ghi chú về cách đo

- Tệp `BoPhapDien_25122026.zip` không có trên máy này. Số liệu bản mới lấy từ bản đã giải nén ở thư mục chính (209 đề mục, 67.881 điều, khớp số chủ dự án đã kiểm).
- Bộ câu viết tay trong `eval_retrieval_nogt.py` có **42 câu**, không phải 50.
- Chạy lại mục 3: `python evaluation/eval_linh_vuc_thieu.py --hits <kết quả tìm>`; kết quả ở `evaluation/results/linh_vuc_thieu_20261225.json`.
