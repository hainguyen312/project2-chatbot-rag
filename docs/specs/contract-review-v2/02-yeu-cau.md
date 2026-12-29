# 02. Yêu cầu

## 1. Người dùng

Một vai trò duy nhất: **người dùng** (đăng nhập Firebase hoặc ẩn danh, như chat hiện tại). Không có duyệt, không
có người thứ hai. Admin vẫn là admin của hệ thống (eval, dữ liệu luật), không xem được rà soát của người dùng.

Đặc điểm: không phải luật sư; gửi lên **bất kỳ hợp đồng nào** mình đang cầm, hay gặp nhất là **thuê nhà, lao động,
mua bán (xe, đồ dùng, nhà đất), vay tiền, đặt cọc, dịch vụ**; muốn biết "có gì bất lợi cho tôi, có gì trái luật, nên
sửa câu nào", bằng lời dễ hiểu; rồi hỏi tiếp bot về hợp đồng đó hoặc về pháp luật liên quan.

Luồng mục tiêu: gửi hợp đồng → hệ thống nhận loại hợp đồng → rà soát → người dùng hỏi tiếp trong chat (về điều khoản
trong hợp đồng, hoặc câu hỏi pháp luật bất kỳ như chat hiện tại).

## 2. Mục tiêu

- Kết quả **ổn định và kiểm chứng được**: cùng hợp đồng chạy lại cho cùng phát hiện tầng luật; mỗi phát hiện trỏ
  đúng câu trong hợp đồng và đúng điều luật trong kho.
- **Theo góc nhìn của người dùng**: biết người dùng là bên nào, ưu tiên rủi ro cho bên đó.
- **Riêng tư**: dữ liệu định danh không đi ra ngoài (LLM, web search, log) và mặc định không lưu file gốc.
- **Đo được**: có bộ eval có nhãn; PR sửa prompt/luồng phải kèm số trước và sau.

## 3. Phạm vi

**Trong phạm vi** (ưu tiên P0 > P1 > P2, chi tiết ở `04-ke-hoach.md`):

| Ưu tiên | Chức năng |
|---|---|
| P0 | Eval có nhãn cho rà soát (đo bản hiện tại làm mốc) |
| P0 | Tách Điều/Khoản giữ offset; kiểm câu trích từ hợp đồng theo offset |
| P0 | Hỏi "bạn là bên nào", gợi ý tự động từ `cac_ben`, người dùng xác nhận |
| P0 | Che dữ liệu cá nhân trước mọi lời gọi ra ngoài; lưu lịch sử dạng đã che, file gốc chỉ lưu khi người dùng chọn |
| P0 | Tầng luật bằng code cho các ngưỡng phổ biến (danh sách ở `03-thiet-ke.md` mục 4) |
| P0 | Chữ viết tay trên bản scan: đánh dấu vùng viết tay/đọc kém, người dùng đối chiếu ảnh và xác nhận/gõ lại trước khi phân tích; rule không dùng giá trị chưa xác nhận |
| P1 | Nhận ảnh chụp điện thoại (JPG/PNG, nhiều trang) và văn bản viết tay toàn bộ (giấy vay, biên nhận cọc) |
| P1 | Danh mục nội dung bắt buộc/nên có theo loại hợp đồng (thay `thieu_sot` tự do) |
| P0 | Nhận hợp đồng **bất kỳ loại nào**: loại có bộ kiểm tra riêng thì rà soát đủ các tầng; phân loại chưa chắc thì hỏi người dùng xác nhận loại ngay trong chat; loại chưa hỗ trợ thì không rà soát, báo "chưa hỗ trợ, sẽ có trong bản cập nhật tới" và vẫn cho hỏi đáp (`03-thiet-ke.md` mục 11, 12; chốt 22/12/2026) |
| P1 | Nhận diện loại hợp đồng trên bản đã che (người dùng sửa được); tra căn cứ ưu tiên văn bản điều chỉnh loại đó, vẫn dự phòng toàn kho (`03-thiet-ke.md` mục 11) |
| P1 | Hỏi bot về hợp đồng vừa rà soát **ngay trong chat thường**: kết quả rà soát là một tin nhắn của bot, hỏi tiếp trong cùng cuộc trò chuyện (điều khoản, phát hiện, câu hỏi pháp luật liên quan), đọc từ bản đã che đã lưu qua tool, không gửi lại toàn văn mỗi lượt (`03-thiet-ke.md` mục 13) |
| P1 | Gửi hợp đồng ngay trong ô chat (file, link hoặc dán chữ); hệ thống nhận ra là hợp đồng và đề nghị rà soát, người dùng bấm một lần để chạy (`03-thiet-ke.md` mục 14) |
| P1 | Lọc/gắn cờ hiệu lực căn cứ theo ngày ký hợp đồng |
| P1 | Hướng xử lý theo pháp luật cho từng phát hiện, theo tình trạng hợp đồng: chưa ký → câu sửa (trước → sau, sao chép được) và điểm nên thương lượng; đã ký → hậu quả pháp lý của điều khoản và các bước xử lý; mỗi bước có căn cứ đã xác minh (`03-thiet-ke.md` mục 15) |
| P1 | Bên kia vi phạm hợp đồng đã rà soát (vd chậm thanh toán): bot tìm lại hợp đồng, đọc điều khoản liên quan, tính số ngày chậm, tiền phạt, lãi bằng code và gợi ý các bước xử lý theo pháp luật (`03-thiet-ke.md` mục 16) |
| P2 | Xuất báo cáo PDF/DOCX cho người dùng |
| P2 | Thêm bộ kiểm tra riêng cho loại hợp đồng mới, chọn theo thống kê loại `khac` người dùng gửi (chỉ thêm YAML + case eval, không đổi code) |

**Ngoài phạm vi**: vai trò/duyệt/giao việc; soạn hợp đồng từ đầu; so sánh hai phiên bản; ký số; gửi cho đối tác;
hợp đồng tiếng Anh; tư vấn thay luật sư; tự theo dõi Công báo (đã có quy trình admin cập nhật dữ liệu luật).

## 4. Câu chuyện người dùng và tiêu chí chấp nhận

**US1. Tải hợp đồng và chọn bên.**
Tôi tải hợp đồng thuê nhà, hệ thống đọc ra các bên và hỏi "Bạn là Bên thuê hay Bên cho thuê?" (đã chọn sẵn gợi ý).
- Tiêu chí: gợi ý chỉ từ `cac_ben` đọc được; người dùng đổi được trước khi chạy phân tích; có lựa chọn "Tôi chưa
  ký / đang xem giúp người khác" (khi đó rà soát trung lập, như bản hiện tại).
- Hỏi thêm "Hợp đồng này đã ký chưa?" (Chưa ký, đang thương lượng / Đã ký, đang thực hiện / Đã ký, đang có tranh
  chấp; mặc định "không rõ"). Câu trả lời quyết định hướng xử lý gợi ý (US6).
- Không có tên thật của các bên trong lời gọi LLM (xem US4).

**US2. Thấy chỗ trái luật, có căn cứ.**
- Mỗi phát hiện "trái luật" có: câu trích nguyên văn (tô sáng đúng vị trí trong hợp đồng), điều luật căn cứ lấy từ
  kho (tên, số điều, văn bản, tình trạng hiệu lực), giải thích dễ hiểu ≤ 4 câu, câu sửa đề xuất.
- Câu trích không có trong hợp đồng → phát hiện bị loại (không hiển thị).
- Ngưỡng định lượng (phạt %, lãi %, số ngày thử việc…) do code tính, giải thích ghi rõ con số trong hợp đồng và
  ngưỡng luật.

**US3. Thấy chỗ hợp pháp nhưng bất lợi cho tôi.**
- Tách riêng khỏi "trái luật", nhãn "Bất lợi cho bạn"; nói rõ bất lợi cho bên nào.
- Không dùng chữ "vi phạm" cho mục này.

**US4. Riêng tư.**
- Họ tên, CCCD/CMND, số điện thoại, email, số tài khoản, địa chỉ cụ thể, biển số xe, mã số thuế được thay bằng
  nhãn giữ loại chủ thể (`[CA_NHAN_1]`, `[DOANH_NGHIEP_1]`, `[CCCD_1]`…, `03-thiet-ke.md` mục 5) trước khi gửi LLM,
  embedding hoặc web search. Số tiền, %, ngày giữ nguyên.
- Kết quả hiển thị thay nhãn ngược lại trên trình duyệt hoặc ở bước trả kết quả, **bảng ánh xạ không lưu DB,
  không ghi log**.
- Lịch sử: mặc định lưu kết quả và văn bản đã che; file gốc chỉ lưu khi người dùng tích "Lưu cả file gốc".
- Có test "spy" chứng minh không giá trị định danh mẫu nào đi vào payload LLM/web.

**US5. Thiếu gì.**
- Theo loại hợp đồng, liệt kê nội dung bắt buộc hoặc nên có mà hợp đồng chưa có; mỗi mục có nguồn (điều luật trong
  kho hoặc ghi rõ "thực tiễn, không bắt buộc").
- Tách hai loại: "Thiếu" (không có điều khoản) và "Chưa đủ" (có điều khoản nhưng thiếu yếu tố cụ thể, nêu tên yếu tố
  và tô sáng câu trích). Không báo chung chung kiểu "nên chặt chẽ hơn".
- "Chưa đủ" tính theo bên người dùng đã chọn: yếu tố là nghĩa vụ của chính họ thì không báo là thiếu.
- Chỗ hệ thống không chắc (dẫn chiếu phụ lục, chữ viết tay chưa xác nhận…) hiện "Nên tự kiểm tra lại" kèm lý do.
- Cách làm theo `06-checklist.md`.

**US6. Biết phải làm gì với từng phát hiện.**
- Mỗi phát hiện có **hướng xử lý theo pháp luật**, theo tình trạng hợp đồng:
  - Chưa ký: câu thay thế đề xuất (trước → sau) có nút sao chép, và điểm nên thương lượng với bên kia.
  - Đã ký: điều khoản đó có hậu quả pháp lý gì (vd phần vượt mức luật cho phép không được áp dụng), và các bước
    nên làm (lập phụ lục sửa đổi, gửi thông báo bằng văn bản, giữ chứng cứ…).
  - Không rõ tình trạng: hiện cả hai, chưa ký trước.
- Mỗi bước dẫn căn cứ đã xác minh trong kho (tên, số điều, văn bản). Phát hiện "bất lợi" không có căn cứ luật thì
  hướng xử lý chỉ là thương lượng, không nói "trái luật".
- Câu đề xuất không chứa dữ liệu định danh thật ngoài những gì có trong hợp đồng.
- Phát hiện mức cao hoặc giá trị lớn: nhắc "nên hỏi ý kiến luật sư trước khi ký / trước khi khởi kiện".

**US7. Kết quả trung thực.**
- Không bao giờ hiện "Hợp đồng an toàn / không có rủi ro". Khi không có phát hiện: "Không tìm thấy vấn đề trong
  phạm vi đã kiểm tra" + danh sách đã kiểm những gì.
- Lời miễn trừ luôn hiện.

**US8. Hợp đồng có chữ viết tay.**
Tôi chụp hợp đồng thuê nhà in sẵn, chỗ trống điền tay (tên, số tiền, ngày, tiền cọc); hoặc tôi có tờ giấy vay tiền
viết tay toàn bộ.
- Sau bước đọc file, hệ thống hiện **danh sách vùng cần xác nhận**: mỗi vùng có ảnh cắt từ trang gốc, chữ OCR đọc
  được (nếu có) và ô để sửa. Vùng gồm: dòng OCR có độ tin cậy thấp, chỗ điền trên đường chấm chấm/gạch chân, chỗ có
  dấu sửa/gạch xoá, ghi chú ngoài lề.
- ~~Ô số không điền sẵn khi độ tin cậy thấp.~~ Từ 29/12/2026 (chủ dự án quyết định): có mô hình đọc chữ tay thì **mọi ô** đọc được đều
  điền sẵn, kể cả tiền, ngày, %, số giấy tờ, kèm nhãn "Máy đọc, chưa xác nhận" và cảnh báo khi giá trị không hợp lệ. Không có mô hình
  hoặc tắt cờ thì ô trống.
- Người dùng có ba lựa chọn cho mỗi vùng: **Xác nhận** (đúng như ô), **Sửa** (gõ lại), **Không đọc được**. Mỗi ô phải
  được bấm riêng; không có nút xác nhận hàng loạt cho bất kỳ loại ô nào.
- Văn bản viết tay toàn bộ: hiện toàn văn OCR cạnh ảnh từng trang, cho sửa trực tiếp; khuyến nghị rõ "bạn có thể gõ
  lại nội dung" nếu chất lượng OCR thấp (tỷ lệ dòng tin cậy thấp > ngưỡng).
- Phát hiện tầng luật dựa trên giá trị **chưa xác nhận hoặc bị bỏ qua** (kể cả ngày ký) → không kết luận "trái
  luật", chuyển `can_xem_lai` với lý do "giá trị viết tay chưa được xác nhận".
- Câu trích nằm trong vùng viết tay hiển thị nhãn "viết tay, bạn đã xác nhận" hoặc "viết tay, chưa xác nhận".
- Ảnh không gửi lên dịch vụ OCR đám mây hay mô hình thị giác của bên thứ ba (xem `03-thiet-ke.md` mục 9).

**US9. Hợp đồng loại "lạ" hoặc khó nhận loại** (chốt lại 22/12/2026).
Tôi gửi hợp đồng gia công, vận chuyển hay hợp tác kinh doanh, không thuộc các loại hệ thống hỗ trợ; hoặc hợp đồng mà
hệ thống không chắc là loại gì.
- Hệ thống không chắc loại → hỏi tôi ngay trong ô chat bằng một thẻ chọn loại (loại gợi ý chọn sẵn, các loại đang hỗ
  trợ, "Loại khác"); tôi bấm xác nhận rồi mới rà soát.
- Loại chưa hỗ trợ (hoặc hệ thống rà soát loại đó chưa đạt cổng chất lượng) → hệ thống không rà soát, báo: "Hệ thống
  chưa hỗ trợ rà soát <tên loại>. Chúng tôi sẽ hỗ trợ loại hợp đồng này trong các bản cập nhật sắp tới." Tôi vẫn hỏi
  đáp được về nội dung hợp đồng, và đổi được loại nếu hệ thống nhận sai.
- Không có kết luận "trái luật"/"bất lợi" nào cho loại chưa hỗ trợ; không rule của loại khác bị áp nhầm sang.

**US10. Hỏi tiếp về hợp đồng.**
Kết quả rà soát hiện thành một tin nhắn của bot trong cuộc trò chuyện. Tôi hỏi tiếp ngay bên dưới, như chat thường:
"Điều 5 có nghĩa là tôi mất cọc khi nào?", "Nếu bên kia chậm bàn giao thì tôi được gì?", hay một câu pháp luật chung
"Thử việc tối đa bao lâu?".
- Bot trả lời dựa trên điều khoản của chính hợp đồng (trích nguyên văn, có số Điều) và các phát hiện của lần rà soát;
  câu pháp luật chung trả lời như chat hiện tại (căn cứ từ kho, web khi cần).
- Câu trích từ hợp đồng phải có thật (kiểm theo offset như rà soát); không có trong hợp đồng thì nói rõ "hợp đồng không
  quy định", không bịa.
- Một cuộc trò chuyện có thể có nhiều hợp đồng; mặc định bot hiểu là hợp đồng gửi gần nhất, tôi nói "hợp đồng
  trước" thì bot chuyển sang hợp đồng đó.
- Hôm sau, ở cuộc trò chuyện khác, tôi hỏi "hợp đồng thuê nhà của tôi hôm trước" thì bot tìm lại được lần rà soát đó
  (chỉ của chính tôi) mà không cần tôi gửi lại file.
- Chỉ người đã rà soát mới dùng được hợp đồng đó trong chat; xoá lần rà soát thì chat mất ngữ cảnh hợp đồng và bot
  không còn nhớ hợp đồng đó.
- Bot không "nhớ" nội dung hợp đồng (tên, địa chỉ, số tiền) vào bộ nhớ dài hạn; chỉ nhớ là tôi có một hợp đồng loại gì,
  rà soát ngày nào.
- Dữ liệu cá nhân: chat chỉ thấy bản đã che; trình duyệt thay nhãn ngược khi hiển thị, và che câu hỏi của người dùng
  bằng chính bảng ánh xạ của hợp đồng trước khi gửi (gõ tên một bên → gửi đi là `[CA_NHAN_1]`).

**US12. Bên kia vi phạm hợp đồng.**
Ngày 1/1 tôi gửi hợp đồng nhờ rà soát. Ngày 12/12 tôi nhắn: "Bên B chưa thanh toán tiền tháng 10, 11".
- Bot nhận ra tôi đang nói về hợp đồng đã rà soát (tìm lại theo US10) và hỏi lại nếu tôi có nhiều hợp đồng cùng loại.
- Bot trích nguyên văn các điều khoản liên quan của chính hợp đồng: hạn và cách thanh toán, phạt vi phạm, bồi
  thường, lãi chậm trả, chấm dứt hợp đồng, thông báo, giải quyết tranh chấp. Hợp đồng không quy định điều gì thì nói
  rõ "hợp đồng không quy định", rồi nói luật quy định thế nào (căn cứ từ kho).
- Bot hỏi những dữ kiện còn thiếu (hạn thanh toán thực tế, đã trả một phần chưa, đã nhắc bằng văn bản chưa) trước
  khi tính.
- Số ngày chậm, tiền phạt, tiền lãi chậm trả do **code** tính và hiện cả cách tính; LLM không tự tính.
- Bot gợi ý các bước theo thứ tự: giữ chứng cứ → gửi văn bản yêu cầu thanh toán (có bản nháp) → áp phạt / yêu cầu
  bồi thường theo hợp đồng → thương lượng, hoà giải → khởi kiện hoặc trọng tài theo điều khoản giải quyết tranh chấp;
  kèm lưu ý thời hiệu. Mỗi bước có căn cứ đã xác minh, chọn văn bản có hiệu lực theo ngày ký hợp đồng.
- Nhắc "nên hỏi ý kiến luật sư" khi số tiền lớn hoặc định khởi kiện.

**US11. Gửi hợp đồng ngay trong chat.**
Tôi kéo file hợp đồng vào ô chat, dán link, hoặc dán nguyên văn hợp đồng, có thể kèm câu hỏi ("hợp đồng này có vấn đề
gì không?").
- Hệ thống nhận ra đây là hợp đồng và đề nghị: "Đây có vẻ là **hợp đồng thuê nhà**. Rà soát hợp đồng này?" với hai
  nút [Rà soát] / [Chỉ hỏi đáp]. Không tự chạy rà soát khi tôi chưa bấm. Loại gợi ý sửa được.
- Tôi gõ rõ "rà soát giúp" cùng tài liệu thì không phải bấm thêm.
- Dán một đoạn ngắn để hỏi một câu (vd một Điều) thì bot trả lời như chat thường, không đề nghị rà soát.
- Văn bản pháp luật không phải hợp đồng (quyết định, công văn, đơn từ) thì bot trả lời dựa trên nội dung đó như chat
  thường, không đưa vào luồng rà soát.
- Link riêng tư (cần đăng nhập) hay ảnh chụp chưa hỗ trợ: báo rõ "hãy tải file về rồi gửi" hoặc "chưa đọc được ảnh",
  không im lặng.

## 5. Yêu cầu phi chức năng

| Hạng mục | Mục tiêu |
|---|---|
| Thời gian | p50 ≤ 30 s, p95 ≤ 60 s cho hợp đồng 10 trang (đo ở eval) |
| Chi phí | Đo bằng `usage_meter` (endpoint `doc_review`); ghi vào báo cáo eval; không tăng quá 2× bản hiện tại nếu không có lý do |
| Ổn định | Tầng luật: chạy lại cùng hợp đồng cho cùng kết quả 100%; tầng LLM: `temperature` thấp, JSON schema, retry có giới hạn |
| Lỗi | Một bước lỗi không làm mất kết quả các bước đã xong; thông báo lỗi tiếng Việt cho người dùng |
| Tương thích | Tắt hết cờ → API, khuôn `result` và giao diện như hiện tại; lịch sử cũ vẫn mở được |
| Log | Không ghi nội dung hợp đồng, giá trị đã che, bảng ánh xạ, API key |
| OCR | Chạy trên server của mình, không OCR đám mây. PaddleOCR mới có chỗ gọi trong `pdf_extract.py`, **chưa được cài** (không có trong `requirements.txt`/`Dockerfile`): phải thêm, ghim phiên bản, ghi mức tăng kích thước image. Một trang ảnh ≤ 10 s trên máy chủ hiện tại (đo) |
