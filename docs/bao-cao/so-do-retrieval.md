# Số đo dữ liệu và retrieval

Ngày đo: 25/12/2026. Đã xong phần 1 (độ phủ dữ liệu), phần 3 (bảng đồ án, mục 6) và phần sửa nhãn hiệu lực (mục 7, chưa chạy ở production). Phần 2 (đo đường chạy thật) chưa làm. Mục 1 đến 5 mô tả tình trạng **trước khi sửa**.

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
- **Giới hạn:** trang có nhiều tệp PDF thì chỉ lấy tệp đầu tiên, nên luật dài chia nhiều phần có thể thiếu điều. Cần đếm số điều trước khi duyệt. **Đã sửa ngày 25/12/2026**, đã thử với trang Công báo thật: [luat-can-nap.md](luat-can-nap.md), mục 2.
- **Chuyển mã `VB:` sang mã Pháp Điển: có**, tự động khi nạp bản mới, nếu trùng số điều và số hiệu. Mã cũ được giữ trong `mapc_alias` để đoạn chat cũ vẫn mở được.

Ba lỗi tìm thấy. **Đã sửa ở mục 7**, test tương ứng nay là test bình thường (`tests/test_lawdata_phapdien.py`):

1. Nguồn ghi dạng liên kết `<a href=…>Điều 5</a>` thì không đọc được số điều. 1.941/67.881 điều của bản mới không đọc được số điều hoặc số hiệu, nên nếu trùng với mã `VB:` thì hai bản cùng tồn tại.
2. Điều chỉ đổi mã bị ghi hết hiệu lực (nguyên nhân của 538 dòng ở mục 2.1).
3. Điều từng vắng mặt mà có lại ở bản sau vẫn mang nhãn hết hiệu lực. Khi Pháp Điển đăng lại đề mục Thanh niên với mã cũ, luật này sẽ vẫn bị coi là hết hiệu lực.

## 5. Ghi chú về cách đo

- Tệp `BoPhapDien_25122026.zip` không có trên máy này. Số liệu bản mới lấy từ bản đã giải nén ở thư mục chính (209 đề mục, 67.881 điều, khớp số chủ dự án đã kiểm).
- Bộ câu viết tay trong `eval_retrieval_nogt.py` có **42 câu**, không phải 50.
- Chạy lại mục 3: `python evaluation/eval_linh_vuc_thieu.py --hits <kết quả tìm>`; kết quả ở `evaluation/results/linh_vuc_thieu_20261225.json`.

## 6. Bảng đợt 1 trong đồ án

Bảng `tab_dot1.tex` lấy số từ `legacy/evaluation/results/results.json`. Số trong tệp đó sai: Hit@10 là 0,84 và 0,82 trên 5 câu, trong khi 5 câu chỉ có thể cho 0; 0,2; 0,4; 0,6; 0,8 hoặc 1.

**Đối chiếu ba tệp:**

- `rerank.json` khớp hoàn toàn với `retrieval_evaluation_results_1.json`, tệp có kết quả của từng câu. Tính lại trung bình từ từng câu cũng ra đúng số trong `rerank.json`.
- `results.json` có cùng khung (4 chiến lược, 5 mức k, 5 chỉ số, 100 số). So với `rerank.json`: **90 số cao hơn, 10 số bằng, không số nào thấp hơn**; các số cao hơn gấp 1,01 đến 1,35 lần.

**Lịch sử git:** `results.json` có từ commit đầu tiên (`71cb19a`, 24/3/2026, "init commit"), cùng lúc với `rerank.json` và ba tệp kết quả chi tiết. Nội dung chưa đổi lần nào; commit `6ad43fe` (16/11/2026) chỉ chuyển thư mục. Không có code nào trong ba commit chạm tới tệp này ghi ra tên `results.json`; script đánh giá ghi ra `retrieval_evaluation_results*.json`. Git không cho biết tệp được tạo thế nào.

**Đã sửa:** script lấy số từ `rerank.json`, tính lại từ từng câu và dừng nếu không khớp hoặc gặp số không thể xảy ra. Bảng mới: `docs/bao-cao/bang-do-an/tab_dot1.tex`.

| Chiến lược | P@10 cũ → mới | Hit@10 cũ → mới | nDCG@10 cũ → mới | MRR cũ → mới |
|---|---|---|---|---|
| Vector nội dung | 0,195 → 0,180 | 0,84 → 0,80 | 0,444 → 0,414 | 0,561 → 0,540 |
| Vector + độ trùng từ | 0,200 → 0,180 | 0,82 → 0,80 | 0,504 → 0,467 | 0,696 → 0,667 |
| Vector tên điều + độ trùng từ | 0,334 → 0,280 | 1,00 → 1,00 | 0,669 → 0,652 | 0,879 → 0,833 |
| Vector tên điều + LLM chấm lại | 0,356 → 0,340 | 1,00 → 1,00 | 0,891 → 0,861 | 0,949 → 0,900 |

Thứ tự bốn chiến lược không đổi. Tệp nguồn không ghi tên model đã dùng để chấm lại, nên bảng không nêu được.

**Rà các bảng khác** do script sinh: các tỉ lệ theo câu ở bảng truy xuất, trọng số và bộ nhớ đều có thể xảy ra với cỡ mẫu của chúng; số trung bình khớp với số từng câu. Hai điểm nên ghi chú trong quyển, không phải lỗi:

- Số vector ở Milvus (66.751) nhiều hơn số điều (66.706) 45 dòng; chưa tìm nguyên nhân.
- Bảng dữ liệu là ảnh chụp ngày 16/11/2026, trước khi nạp bản Pháp Điển 4/12/2026.

Thư mục quyển đồ án không có trong repo, nên các câu văn trích số cũ (0,84; 0,82; 0,891…) phải sửa tay.

## 7. Sửa nhãn hiệu lực

Code và script đã xong, **chưa chạy vào production**. Danh sách văn bản chờ duyệt: `docs/bao-cao/hieu-luc-van-ban-cho-duyet.md`.

### 7.1. Cách làm mới

- Vắng mặt ở bản Pháp Điển mới không còn bị coi là hết hiệu lực. Chỉ ghi "hết hiệu lực" khi Pháp Điển có ghi chú bãi bỏ, hoặc văn bản nằm trong danh sách đã duyệt và có link nguồn chính thức.
- Dòng tiêu đề và điều đổi mã bị bỏ khỏi MySQL, Milvus, đồ thị, BM25. Mã cũ trỏ sang điều đang dùng để đoạn chat cũ vẫn mở được.
- Điều còn lại mang nhãn "Không có trong bản Pháp Điển 4/12/2026, chưa xác minh hiệu lực". Nếu nằm trong 10 kết quả đầu thì chat buộc phải tìm web. Rà soát hợp đồng không bị buộc, vì có ghi chú hiệu lực riêng.
- Người dùng thấy nhãn này, ở dạng câu ngắn, trong bảng căn cứ.

### 7.2. Chạy thử trên production (chỉ đọc)

| | Số dòng |
|---|---|
| Dòng tiêu đề bị bỏ | 1.660 |
| Điều đổi mã, thay bằng alias | 542 |
| Điều đổi nhãn sang "chưa xác minh" | 1.090 |
| **`pddieu`** | **71.173 → 68.971** |
| `mapc_alias` thêm | 2.636 |
| `dieu_lichsu` thêm (giữ bản cũ) | 2.202 |

- Mục 2.1 ghi 538 và 1.094. Bộ đọc nguồn mới đọc được thêm số hiệu, nên 4 điều chuyển từ "chưa xác minh" sang "đổi mã". Tổng 1.632 không đổi.
- 1.552 dòng "tiêu đề" thật ra trùng nội dung với một điều đang có; mã cũ của chúng cũng được trỏ sang điều đó.
- 108 dòng tiêu đề không trùng điều nào. 79 tệp và 24 mục liên quan gắn ở các dòng này bị xoá cùng, có trong bản sao lưu.

**Ghi và hoàn tác thật trên cơ sở dữ liệu tạm** (MySQL và Neo4j tạm, dữ liệu chép từ bảng luật của production): sau khi ghi không còn mã nào bị bỏ sót; sau khi hoàn tác, 12/12 phần so sánh giống hệt ban đầu. Hoàn tác lần hai bị chặn. Milvus trong vòng này là bản giả trong bộ nhớ; dựng lại BM25 và xoá bộ nhớ đệm chưa được chạy thật.

### 7.3. Đo lại 461 câu

Mô phỏng dữ liệu sau khi sửa ngay trong tiến trình production, không ghi gì. Nhúng bằng `text-embedding-3-small`, không gọi mô hình trả lời.

| | Trước | Sau |
|---|---|---|
| Câu có điều bị ghi sai là hết hiệu lực (10 kết quả đầu) | 77 | **0** |
| Câu có dòng tiêu đề trong kết quả | có, không đếm | **0** |
| Câu có mã cũ đã bị thay | có, không đếm | **0** |
| Câu có điều "chưa xác minh" trong 5 / 10 kết quả đầu | | 2 / 12 |
| Câu bị buộc tìm web thêm vì lý do này | 0 | 12 (2,6%) |

77 là số câu có điều mang nhãn hết hiệu lực chỉ vì vắng mặt; một phần trong đó sau khi tra đúng là đã hết hiệu lực. Hạn chế: trọng số từ của BM25 chưa tính lại, đồ thị chỉ lọc bớt chứ chưa nối lại cạnh, nên thứ tự sau khi chạy thật có thể lệch nhẹ.

Trong 12 câu bị buộc web, nhiều câu chỉ dính điều không liên quan ở cuối danh sách (vd "bố tôi đánh bài thua hết tiền"). Siết còn 5 kết quả đầu thì chỉ còn 2 câu.

### 7.4. Kết quả tra hiệu lực

267 văn bản: 64 văn bản của 1.090 điều vắng mặt (A4), 203 luật, bộ luật, pháp lệnh trong bản 4/12/2026 (A5).

| | Đã hết hiệu lực | Còn hiệu lực | Chưa xác minh |
|---|---|---|---|
| A4 | 21 văn bản, 435 điều | 2 văn bản, 20 điều | 41 văn bản, 635 điều |
| A5 | **26 văn bản, 1.747 điều** | 11 văn bản, 1.440 điều | 166 văn bản, 10.858 điều |

- **26 luật, pháp lệnh ở A5 đã hết hiệu lực nhưng vẫn được trả về như đang có hiệu lực, không cảnh báo**: trong 5 kết quả đầu ở 46/461 câu, 10 kết quả đầu ở 77/461 câu. Nhiều nhất là Luật Thi hành án hình sự 41/2019/QH14 và Luật Quản lý thuế 38/2019/QH14.
- **Không luật thay thế nào của 26 văn bản đó có trong kho.** Duyệt danh sách thì các điều cũ mang nhãn và bị hạ điểm (cả A4 và A5: từ 47 xuống khoảng 1 câu còn chúng trong 5 kết quả đầu, ước tính trên kết quả đã lưu), nhưng kho không có điều mới để thay. Vì vậy có thêm mục buộc tìm web ở 7.6.
- 10 luật nữa còn hiệu lực hôm nay nhưng sẽ hết: Luật Tín ngưỡng, tôn giáo từ 1/1/2027; 9 luật từ 1/3/2027, có Bộ luật Hình sự 2015 và Bộ luật Tố tụng hình sự 2015. Nhãn tự đổi theo ngày (mục 7.6).
- Luật Kinh doanh bảo hiểm 24/2000/QH10 ghi còn hiệu lực: đúng 8 điều đang có trong kho được Luật 08/2022/QH15 giữ đến hết 31/12/2027.
- Thông tư hướng dẫn một văn bản đã bị thay thế **không** được suy ra là hết hiệu lực: Điều 57 khoản 2 Luật 64/2025/QH15 cho chúng tiếp tục có hiệu lực nếu không trái văn bản mới. Sáu thông tư về việc làm đã có thông tư bãi bỏ, nhưng từ 15/1/2027.
- Nguồn: Công báo điện tử và trang văn bản Chính phủ. `vbpl.vn` chặn truy cập tự động nên không dùng. Đã đọc 362 luật, pháp lệnh và 3.068 văn bản khác. "Chưa xác minh" ở A5 nghĩa là không thấy câu bãi bỏ, không phải đã xác nhận còn hiệu lực. Danh sách luật tải được thiếu năm 2021 và một phần năm 2019, 2020.

### 7.5. Chạy vào production (sau khi duyệt)

Trong container backend, sau khi đã triển khai bản có mã này:

```
python -m scripts.sua_nhan_hieu_luc                  # chạy thử
python -m scripts.sua_nhan_hieu_luc --apply          # sao lưu, ghi, in lệnh hoàn tác
python -m scripts.sua_nhan_hieu_luc --undo <bản lưu> # hoàn tác
```

Ghi hoặc hoàn tác xong phải khởi động lại backend. Dòng nào trong danh sách chưa được duyệt thì script bỏ qua; duyệt thêm sau rồi chạy lại cũng được.

### 7.6. Nhãn theo ngày và buộc tìm web khi kết quả là luật cũ

Chủ dự án đã duyệt 60 dòng (47 hết hiệu lực, 13 còn hiệu lực). 207 dòng chưa xác minh để trống, script không nạp.

- **Nhãn tính theo ngày hiện tại, giờ Việt Nam.** 11 văn bản còn hiệu lực đã có ngày hết. Trước ngày đó, người dùng thấy "Sẽ hết hiệu lực từ 01/03/2027" và điều luật không bị hạ điểm; từ ngày đó, nhãn đổi thành đã hết hiệu lực và bị hạ điểm, không phải chạy lại script.
- **Luật cũ trong 5 kết quả đầu, xét trước khi hạ điểm**, thì buộc tìm web một lần. Lý do nêu số hiệu văn bản thay thế; câu tìm thiếu số hiệu thì code tự thêm. Áp dụng cho chat, không đổi rà soát hợp đồng.
- **Điều "chưa xác minh"** chỉ xét 5 kết quả đầu (trước là 10).
- Luật Tương trợ tư pháp 08/2007/QH12 ghi đủ bốn luật thay thế (100, 101, 102, 103/2025/QH15); trước chỉ ghi số 100, là Luật Dẫn độ.

**Đo trên 461 câu.** Chạy trong tiến trình production, chỉ đọc, sổ cái giả lập từ 60 dòng đã duyệt. Nhúng bằng `text-embedding-3-small`; không gọi mô hình trả lời, không gọi Tavily. Mỗi câu tìm một lượt bằng câu gốc, còn agent thật có thể tìm nhiều lượt nên số thật có thể cao hơn.

| | Số câu | Tỉ lệ |
|---|---|---|
| Bị buộc tìm web vì các lý do sẵn có | 86 | 18,7% |
| Buộc thêm do luật cũ (mục 3) | 49 | 10,6% |
| Buộc thêm do chưa xác minh (mục 4) | 2 | 0,4% |
| **Buộc thêm do cả hai** (1 câu trùng) | **50** | **10,8%** |
| Tổng bị buộc | 136 | 29,5% |

- 53 câu có luật cũ trong 5 kết quả đầu trước khi hạ điểm. **Sau khi hạ điểm còn 0 câu**, tức là xét sau khi hạ thì không bắt được câu nào. 4 trong 53 câu vốn đã bị buộc vì lý do khác, nay lý do nêu được số hiệu mới.
- Giữ mức 10 kết quả đầu cho điều "chưa xác minh" thì buộc thêm 6 câu thay vì 2. Nếu tính theo điểm trước khi hạ thì 9 câu có điều chưa xác minh trong 5 kết quả đầu, thay vì 2.
- Mỗi câu bị buộc tốn thêm một lượt tìm Tavily.

### 7.7. Tập dượt trên bản sao đầy đủ

Milvus, etcd, MinIO, Neo4j chép từ volume production (gắn chỉ đọc); MySQL dựng từ bản sao lưu gần nhất. Mạng riêng không ra ngoài. Đủ 71.173 điều, 71.173 vectơ, 419.634 cạnh. Đã xoá sau khi xong.

| | `--apply` | `--undo` |
|---|---|---|
| Tổng thời gian | **63 giây** | **45 giây** |
| Trong đó dựng BM25 | 29 giây | 25 giây |
| Sao lưu | 14 giây | |
| Ghi MySQL / Neo4j / Milvus | 6 / 2 / 2 giây | dưới 3 / 5 / 13 giây |
| RAM cao nhất của script | 3,6 GB | 3,6 GB |

- **Bản sao lưu: 17 MB** (16.809.480 byte).
- **Tìm kiếm không ngừng trong lúc ghi.** Một tiến trình đóng vai backend cũ, tìm liên tục: 326 lượt lúc ghi, 262 lượt lúc hoàn tác, 0 lỗi, 0 lượt không có kết quả. Một lượt chậm nhất 1,9 giây; trung vị 0,07 giây.
- **Chatbot chỉ gián đoạn lúc khởi động lại backend.** Phần này không đo trên bản sao mà đọc từ log lần triển khai production 25/12/2026: 7 giây từ lúc container chạy tới lúc sẵn sàng, 16 giây nếu tính từ lúc tạo container. Ước tính **10 đến 20 giây**. Câu đang trả lời dở lúc đó sẽ bị cắt.
- Khoảng 40 giây giữa lúc ghi MySQL và lúc khởi động lại, backend cũ vẫn dùng BM25 cũ: mã đã bỏ bị lọc ra, kết quả vẫn đủ 10 điều.
- **Hoàn tác:** MySQL (9 bảng), Milvus, cạnh và khoản trong Neo4j, danh sách BM25 giống hệt ban đầu. Hai chỗ khác, đều vô hại: tên một đề mục trong Neo4j được cập nhật theo MySQL ("Tín ngưỡng, tôn giáo" thành "Tín ngưỡng, tôn giáo (loại bỏ)"); tệp BM25 khác byte nhưng 461/461 câu cho cùng kết quả và cùng điểm với production.

**Chưa tập dượt:** xoá bộ nhớ đệm câu trả lời (bản sao không có MongoDB). Script chạy trong container backend, giới hạn 6 GB và đang dùng khoảng 0,7 GB, nên đủ RAM; vẫn nên chạy lúc ít người dùng.

### 7.8. Luật mà mẫu văn bản và bộ rà soát dựa vào

Xem [luat-mau-va-ra-soat-dung.md](luat-mau-va-ra-soat-dung.md), chủ dự án đã duyệt 15/16. Không thấy văn bản nào đã hết hiệu lực; Thông tư 01/2020/TT-BTP chưa xác minh được bằng nguồn chính thức.

## 8. Mô hình chọn lĩnh vực thiếu trong bước viết lại câu hỏi

**Không đạt.** Bắt được đủ câu cần bắt (87–89%, ngưỡng 85%) nhưng buộc oan 8,3–8,5% số câu, ngưỡng là 3%. Cờ `LINH_VUC_THIEU` để tắt mặc định và không nối vào cấu hình production. Dừng ở đây, không chỉnh lời nhắc rồi đo lại.

Cách làm: `gpt-4o-mini` viết lại câu hỏi như cũ, thêm dòng thứ hai là số của một trong 60 lĩnh vực Pháp Điển thiếu, hoặc 0. Không thêm lời gọi nào. Ngưỡng ghi trong `evaluation/eval_linh_vuc_viet_lai.py` trước khi đo.

Đo ngày 25/12/2026 bằng `gpt-4o-mini-2024-07-18` (mô hình production dùng cho bước này), 472 câu, 3 lượt. Nhãn có từ trước: 45 câu thuộc lĩnh vực thiếu, 48 câu liên quan một phần ("gần").

| | Ngưỡng | Lượt 1 | Lượt 2 | Lượt 3 |
|---|---|---|---|---|
| Bắt được câu thuộc lĩnh vực thiếu | ≥ 85% | 40/45 (88,9%) | 39/45 (86,7%) | 40/45 (88,9%) |
| **Buộc oan trên 472 câu** | **≤ 3%** | **39 (8,3%)** | **40 (8,5%)** | **40 (8,5%)** |
| Câu "gần" bị chọn | báo riêng | 28 | 27 | 27 |
| Tổng câu bị buộc tìm web, trước (đã có 7.6) | | 139 (29,4%) | 139 | 139 |
| **Tổng nếu gộp thêm phần này** | | **205 (43,4%)** | **208 (44,1%)** | **205 (43,4%)** |

- Nếu chỉ tính câu bị buộc *thêm* so với trước thì oan 22–25 câu (4,7–5,3%), vẫn vượt ngưỡng.
- Oan nhiều nhất: "Bảo hiểm xã hội" cho câu về nợ lương, thai sản, trợ cấp thôi việc; "Các tổ chức tín dụng" cho câu về tài khoản, lãi suất; thuế TNCN lẫn với thuế doanh nghiệp và GTGT.
- Một số câu bị tính oan thực ra hợp lý (đất đai, giấy phép xây dựng) vì nhãn quy ước cả bộ `synthetic_queries` là "có trong kho". Không sửa nhãn.
- Sót ở cả ba lượt: bán xe không sang tên, tổng đài nhà mạng trừ tiền, cầm dao làm bếp ra đường, tiền điện chủ trọ.
- 21 câu đổi ý giữa ba lượt.
- Người viết lời nhắc đã xem các câu có nhãn trước khi đo, và câu dặn ghi 0 dựa trên lỗi của cách dùng từ điển ở mục 3. Số trên câu mới có thể kém hơn.

**Bước viết lại câu hỏi có kém đi không?** Kết quả tìm kiếm không kém đi rõ rệt, nhưng câu viết lại bị thay đổi nhiều và có lỗi mới.

| | Lời nhắc cũ, 2 lượt | Lời nhắc mới, 2 lượt |
|---|---|---|
| Hit@1, 100 câu có điều đúng | 24, 21 | 23, 23 |
| Hit@5 | 45, 44 | 43, 43 |
| Hit@10 | 58, 55 | 59, 57 |
| MRR | 0,337; 0,310 | 0,321; 0,319 |
| nDCG@10, 47 câu có nhãn mức liên quan | 0,488; 0,488 | 0,479; 0,502 |

- Hai lượt của lời nhắc cũ giống nhau 415/461 câu; cũ và mới chỉ giống nhau 230/461 câu.
- **Lỗi mới:** con số lĩnh vực dính vào câu tìm ở 3, 1, 3 câu mỗi lượt, vd "nợ lương công ty 0". Lời nhắc cũ không có câu nào.
- Tìm bằng công cụ của agent trên production, chỉ đọc, nhúng `text-embedding-3-small`. 47 câu vì 3 trong 50 câu có nhãn không nằm trong bộ 472. Điều chưa có nhãn tính là không liên quan: 136–151 trên 470 vị trí.

Chi phí: 0,37 USD. Không gọi Tavily. Số thô: `evaluation/results/linh_vuc_viet_lai_20261225.json`.

## 9. Nạp luật hiện hành

Xem [luat-can-nap.md](luat-can-nap.md) (bảng 9 luật, lỗi đã sửa ở công cụ nạp, các mốc 1/1/2027 đến 1/1/2028) và [NAP-LUAT.md](../deploy/NAP-LUAT.md) (cách nạp, kiểm, gỡ). **Chưa nạp gì vào production.**

### 9.1. Tập dượt nạp 7 luật rồi gỡ

Ngày 25/12/2026, trên bản sao đầy đủ của production, mạng riêng không ra ngoài, chạy mã của PR #87. Đã xoá bản sao.

- **Nạp:** 813 điều của 7 luật, 68.971 thành 69.784 điều, khớp ở MySQL, Milvus và Neo4j. Nội dung mọi điều giống bản công cụ đã đọc. Mỗi luật mất 18 đến 130 giây.
- **Đất đai, Nhà ở** có ngay ngày hết hiệu lực 1/7/2027 và văn bản thay thế.
- **BM25:** tiến trình nạp tắt trước khi dựng xong chỉ mục của luật cuối; lần khởi động sau nhận ra dữ liệu đã đổi, tự dựng lại trong 63 giây (lúc máy đang bận). Dữ liệu không đổi thì dùng tệp lưu, 1,8 giây.
- **Gỡ Luật Cư trú:** 38 điều ra khỏi cả ba kho và chỉ mục từ khoá trong 31 giây, sáu luật kia còn nguyên. 461 câu không câu nào còn trả về điều của luật này. Chạy lại lệnh lần nữa không hỏng gì.
- **Gỡ nốt sáu luật:** về đúng 68.971 điều. Còn lại có chủ ý: hai dòng sổ ghi ngày hết hiệu lực của Đất đai, Nhà ở. Đồ thị dư 50 cạnh "thay thế" và 39 nút văn bản, lấy từ 60 dòng sổ hiệu lực đã duyệt chứ không phải từ luật vừa gỡ; bước tìm không dùng tới.

### 9.2. Đo lại 461 câu

Cùng công cụ tìm của agent, câu gốc, mỗi câu một lượt, cờ như production (`LINH_VUC_THIEU` tắt). Nhúng bằng `text-embedding-3-small`, 1.185 đoạn, 50.051 token, 0,001 USD. **Không gọi mô hình trả lời, không gọi Tavily.**

| | Trước | Sau khi nạp 7 luật | Gỡ Cư trú | Gỡ cả 7 |
|---|---|---|---|---|
| **Buộc tìm web** | **135 (29,3%)** | **132 (28,6%)** | 134 (29,1%) | 137 (29,7%) |
| Câu có điều mới đứng đầu / trong 5 / trong 10 | 0 | 28 / 50 / 67 | 27 / 48 / 67 | 0 |
| 100 câu tự sinh, Hit@1 / @5 / @10 | 28 / 57 / 66 | 28 / 56 / 66 | 28 / 54 / 66 | 29 / 54 / 66 |
| 32 câu có điều `claude-sonnet-5-5` chấm mức 2 (16/11/2026), Hit@10 | 27 | 26 | 26 | 27 |
| nDCG@10, 47 câu có nhãn mức liên quan | 0,539 | 0,515 | 0,514 | 0,529 |

**Nạp luật gần như không làm giảm số lần buộc tìm web.** 73 câu bị buộc vì hỏi mức tiền, mức phạt, quy định hiện hành; 52 câu vì kết quả đứng đầu là văn bản đã hết hiệu lực. Hai số này không đổi.

Trong 28 câu có điều mới đứng đầu, 20 câu trước đó không bị buộc tìm web dù nhiều câu đang trả về điều lạc đề. Đọc từng câu:

- **Tốt lên rõ:** "Rút bảo hiểm xã hội một lần cần điều kiện gì" (Điều 70), "bán đất cho người nước ngoài được không" (Điều 44 Luật Đất đai, trước là điều về bán tiền ở biên giới), "bán nhà chưa có sổ có được không", các câu thuê nhà.
- **Xấu đi:** "Lao động nữ đang mang thai có bị sa thải không": trước là quyền chấm dứt hợp đồng của lao động mang thai (Bộ luật Lao động), nay là chế độ thai sản khi mang thai hộ. Điều cũ còn ở hạng 3.
- **Vẫn lạc đề, chỉ đổi điều sai này lấy điều sai khác:** "ban toi vay tien roi tron luon" ra điều về đất di tích, "gara sửa xe thay đồ dỏm" ra điều về người lái xe máy, câu đổ rác ra điều về mua nhà.

**Điều đúng bị đẩy khỏi 10 kết quả đầu:** xét 132 câu có nhãn (100 câu tự sinh, 32 câu mức 2). Cả thảy ba câu mất:

| Câu | Hạng trước, sau | Do luật mới? |
|---|---|---|
| Lao động nữ đang mang thai có bị sa thải không | 7, 13 | **Có.** Bảy điều thai sản của Luật Bảo hiểm xã hội chen lên trên một điều nghị định xử phạt. Câu này không còn điều nhãn mức 2 nào trong 10 kết quả đầu |
| Đăng ký thường trú cần giấy tờ gì | 9, 11 | **Có, và đúng ý.** Điều bị đẩy thuộc Luật Cư trú 2006 đã hết hiệu lực, nhường chỗ cho luật 2020 |
| Báo cáo hãng hàng không vi phạm | 5, ngoài danh sách | Không. Gỡ hết 7 luật vẫn mất |

**Dao động sẵn có:** thêm rồi xoá vectơ làm Milvus sắp lại chỉ mục tìm gần đúng. Sau khi gỡ cả 7 luật, dữ liệu như cũ mà 31/461 câu vẫn đổi kết quả đứng đầu, 89 câu đổi danh sách 10 điều. Đo hai lượt trên cùng dữ liệu thì giống hệt nhau. Vì vậy chênh lệch dưới khoảng 3 câu ở bảng trên không nói lên điều gì; nDCG giảm một phần còn do điều mới chưa có nhãn nên bị tính là không liên quan.

**21 câu kiểm** trong NAP-LUAT.md: điều cần dẫn đứng thứ nhất ở 10 câu, xa nhất là thứ 6. 18 câu chưa có vectơ nên chỉ thử bằng BM25 và đồ thị, chạy thật có thêm tìm theo nghĩa nên thứ hạng có thể khác.

Số thô: `evaluation/results/nap_7_luat_20261225.json`.

**Còn yếu:** câu chỉ có tên viết tắt ("luật BHXH", "luật ATGT", "luật AI") nhận ra đúng tên luật, nhưng khi thử không có vectơ thì tìm không ra điều nào của luật đó, nên vẫn buộc tìm web.

## 10. Điều luật có trong kho mà bộ rà soát tìm không ra (26/12/2026)

Lấy từ lần đo nút rà soát trên mẫu soạn thảo (gpt-4.1, tìm web tắt, bản sao kho 69.784 điều, `docs/specs/drafting-v1/do-ra-soat-mau-moi-ket-qua.md`). **Mới ghi nhận, chưa sửa.** Cả hai điều đều có trong kho
(đã hỏi thẳng bảng `pddieu`). Hai bản sai vẫn bị bắt, nhưng dẫn điều khác.

| Bản | Câu sai | Điều cần | Câu tìm mà mô hình đã dùng | Tìm ra |
|---|---|---|---|---|
| `dc_sai2` | Nhà đang bị kê biên thi hành án vẫn ký hợp đồng mua bán | Luật Nhà ở 27/2023/QH15 Điều 160 "Điều kiện của nhà ở tham gia giao dịch" | "chuyển nhượng nhà đất đang bị kê biên thi hành án"; "Điều kiện chuyển nhượng quyền sử dụng đất, quyền sở hữu nhà ở" | Nghị định 62/2015 Điều 24 (kê biên); Luật Đất đai Điều 45 |
| `dv_sai2` | Dịch vụ không đạt vẫn phải trả đủ tiền | Bộ luật Dân sự Điều 519 "Trả tiền dịch vụ" | "quyền từ chối thanh toán, giảm giá, bồi thường khi dịch vụ không đạt"; "Quyền của bên thuê dịch vụ khi dịch vụ không đạt yêu cầu" | Bộ luật Dân sự Điều 518; các điều về thẻ, séc và dịch vụ hàng hải |

- Mỗi câu tìm trả về khoảng 30 điều, không câu nào có điều cần. Vectơ trong kho làm từ **tên điều**, mà tên hai điều này không nhắc tới kê biên hay dịch vụ không đạt; nội dung nằm ở điểm d khoản 1 và khoản 4. Đây là
  phỏng đoán về nguyên nhân, chưa đo.
- Kho còn **Điều 11 Nghị định 134/2013/NĐ-CP**, đã bị bãi bỏ từ 25/05/2026 (Nghị định 133/2026/NĐ-CP Điều 30 khoản 2 điểm a bãi bỏ các điều từ Điều 5 đến Điều 18), và bộ rà soát đã dẫn điều này ở bản `tn4`.
- Kho chưa có Nghị định 133/2026/NĐ-CP và Thông tư 60/2025/TT-BCT (tiền điện của người thuê nhà).
