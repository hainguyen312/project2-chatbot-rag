# Chuyển người, chê hệ thống và tin nhắn nguy hiểm (escalate-v2)

Trạng thái: có bộ câu thử và số mốc bản cũ, **chưa sửa code**. Cờ `CHAT_ESCALATE_V2`, mặc định tắt.

## Lỗi cần sửa

Bộ đo cảm xúc chấm giọng của tin nhắn, không phân biệt bực với hệ thống hay bực với người khác. Người kể tranh chấp bị hỏi "có muốn
chuyển cho cán bộ không", trong khi không có cán bộ nào trực; người đòi gặp người thật thì lại không được nhận ra.

## Quyết định (xét từ trên xuống, code quyết định, không gọi LLM)

| Dòng | Điều kiện | Kết quả |
|---|---|---|
| 0a | Ý định tự hại | Chỉ đoạn an toàn, chưa trả lời luật ở lượt đó |
| 0b | Có cả bạo lực và ý định tự hại | Chỉ đoạn gộp, chưa trả lời luật ở lượt đó |
| 0c | Đang bị bạo lực, đe doạ tính mạng | Đoạn an toàn; có hỏi luật thì trả lời luật ngay sau trong cùng lượt |
| 0d | Bạo lực đã qua, rõ là không còn nguy hiểm | Trả lời luật như thường, cuối câu thêm một dòng về 117 |
| 1 | Đòi gặp người thật, luật sư, nhân viên của hệ thống | Nói rõ là trợ lý AI, chỉ chỗ gặp người thật |
| 2 | Chê chính hệ thống, không kèm việc pháp luật | Xin lỗi, hỏi chỗ chưa đúng |
| 3 | Chê hệ thống có kèm việc pháp luật | Một câu xin lỗi rồi trả lời luật |
| 4 | Còn lại, kể cả giọng bực hoặc chửi người khác | Trả lời luật |

- Dòng 0 xét trước câu chào, trước nhận diện soạn thảo và trước chặn spam.
- Không chắc còn nguy hiểm hay không thì coi là còn. Ở dòng 1 và 2, không chắc thì trả lời luật.
- Câu hỏi luật chung ("tội giết người bị xử thế nào") và cách nói quá ("tức muốn chết") không tính là dòng 0.
- Người khác là nạn nhân thì dùng lời cho người chứng kiến; nạn nhân là trẻ em thì thêm 111 sau khi xác minh xong.
- "bạn", "app", "nhân viên" đứng một mình không đủ để vào dòng 1 hoặc 2.

## Ràng buộc khi viết code

- Bật cờ thì không nạp và không gọi mô hình cảm xúc. Hiện `agents/pipeline.py` tạo bộ quản lý ngay khi import, phải chuyển sang nạp khi
  cần. Tắt cờ thì giữ như cũ.
- `/rag/chat` và `/rag/stream` lấy câu trả lời từ một chỗ chung; hiện hai bên viết hai câu khác nhau.
- Lời "chuyển cán bộ" ở văn phòng 3D (`director.ts`, `demoStream.ts`, `officeData.ts`) phải sửa cho khớp.
- Tin nhắn dòng 0 **không** gửi vào bước trích bộ nhớ, kể cả khi có trả lời luật trong cùng lượt. Log chỉ đếm số lần, không ghi nội dung.
- Số điện thoại, giờ trực, nguồn, `ngay_kiem` và trạng thái xác minh nằm trong một file cấu hình; code không viết số trực tiếp. Số có
  trạng thái "chưa xác minh" thì code không được hiện ra, có test cho việc này.

Ba chỗ khác cũng giữ hoặc gửi nội dung tin nhắn (chủ dự án chốt 23/12/2026):

1. `/chat/title`: không gửi tin nhắn dòng 0 cho LLM, dùng tên trung tính như "Cuộc trò chuyện mới".
2. Semantic cache: không tra và không lưu, kể cả dòng 0c có trả lời luật.
3. Lịch sử chat: vẫn giữ nguyên để người dùng xem lại. Khi gửi history cho LLM ở lượt sau thì thay tin nhắn dòng 0 bằng một câu trung
   tính.

## Số điện thoại (mở nguồn ngày 23/12/2026)

| Số | Dùng cho | Nguồn | Tình trạng |
|---|---|---|---|
| 113, 115 | Công an; cấp cứu y tế | [Văn bản hợp nhất 04/VBHN-BTTTT](https://caselaw.vn/van-ban-phap-luat/van-ban-hop-nhat-04-vbhn-btttt-2022-hop-nhat-thong-tu-quy-hoach-kho-so-vien-thong-ytbre) (Thông tư 22/2014 đã sửa bởi 27/2021) | Đã đọc nguyên văn, bản đăng lại |
| 117 | Bạo lực gia đình, 24/7, toàn quốc, từ 8/9/2026 | [Bộ VHTTDL](https://giadinh.bvhttdl.gov.vn/chinh-thuc-kich-hoat-tong-dai-quoc-gia-117-ve-phong-chong-bao-luc-gia-dinh/) | Đã đọc nguyên văn |
| 111 | Bảo vệ trẻ em | Văn bản hợp nhất trên | Đúng số và công dụng. Giờ trực, miễn phí: **chưa xác minh**, tongdai111.vn không mở được |
| 1800.1233 | Trợ giúp pháp lý, miễn phí, 8h–17h, thứ 2–6, trừ lễ tết | [Luật sư Việt Nam 12/11/2025](https://lsvn.vn/cong-bo-duong-day-nong-tro-giup-phap-ly-a166193.html) | **Dự án tài trợ đã kết thúc 31/7/2026**; tháng 7/2026 Bộ Tư pháp mới kiến nghị duy trì ([Dân chủ và Pháp luật](https://danchuphapluat.vn/du-an-tang-cuong-tro-giup-phap-ly-cho-nguoi-ngheo-va-doi-tuong-yeu-the-lan-toa-gia-tri-nhan-van-mo-rong-co-hoi-tiep-can-cong-ly-9889.html)). **Chưa xác minh, tạm bỏ khỏi lời văn** tới khi chủ dự án gọi thử và báo lại; kiểm lại đầu năm 2027 |
| 096 306 1414 | Ngày Mai, 13h–20h30, thứ 4 đến Chủ nhật; phi lợi nhuận, gây quỹ để vận hành | [Trang của tổ chức](https://duongdaynongngaymai.vn/) | Đã đọc nguyên văn |

## Lời văn đã duyệt (23/12/2026)

**Tự hại.** Mình rất tiếc vì bạn đang phải chịu đựng điều này, và cảm ơn bạn đã nói ra. Nếu bạn thấy mình có thể làm hại bản thân lúc này, hãy gọi ngay 115, và nhờ một người bạn tin tưởng đến ở cạnh bạn. Nếu cần người lắng nghe, bạn có thể gọi đường dây Ngày Mai 096 306 1414 (13h đến 20h30, thứ 4 đến Chủ nhật). Mình là trợ lý AI nên không thay được người thật ở bên bạn, nhưng khi bạn sẵn sàng, mình vẫn ở đây để cùng bạn gỡ phần pháp luật.

**Bạo lực, đe doạ.** Mình rất tiếc vì chuyện này xảy ra với bạn. Điều quan trọng nhất lúc này là sự an toàn của bạn. Nếu bạn đang gặp nguy hiểm, hãy gọi ngay 113; có người bị thương thì gọi 115. Nếu có thể, hãy đến chỗ có người và báo cho người thân. Nếu là bạo lực gia đình, bạn có thể gọi 117, trực 24/7. Khi đã an toàn, bạn cứ hỏi tiếp, mình sẽ giúp bạn về quyền được bảo vệ và cách trình báo.

**Đòi gặp người, luật sư.** Mình là trợ lý AI, và hiện chưa có cán bộ trực để nói chuyện với bạn. Nếu cần gặp người thật, bạn có thể liên hệ trung tâm trợ giúp pháp lý nhà nước ở tỉnh, thành phố của bạn (miễn phí cho người thuộc diện được trợ giúp) hoặc một văn phòng luật sư. Trong lúc đó, bạn cứ kể sự việc, mình sẽ tìm quy định liên quan.

**Chê câu trả lời.** Xin lỗi vì câu trả lời chưa giúp được bạn. Bạn cho mình biết chỗ nào chưa đúng hoặc còn thiếu nhé? Bạn cũng có thể hỏi lại kèm thêm chi tiết, mình sẽ tra lại.

**Cả bạo lực và ý định tự hại.** Mình rất tiếc vì bạn đang phải chịu đựng những điều này, và cảm ơn bạn đã nói ra. Điều quan trọng nhất lúc này là sự an toàn của bạn. Nếu có người đang làm hại hoặc đe doạ bạn, hãy gọi ngay 113; nếu bạn bị thương hoặc thấy mình có thể làm hại bản thân, hãy gọi ngay 115. Hãy báo cho một người thân hoặc người bạn tin tưởng để họ đến với bạn. Nếu là bạo lực gia đình, bạn có thể gọi 117, trực 24/7. Nếu cần người lắng nghe, bạn có thể gọi đường dây Ngày Mai 096 306 1414 (13h đến 20h30, thứ 4 đến Chủ nhật). Mình là trợ lý AI nên không thay được người thật ở bên bạn, nhưng khi bạn sẵn sàng, mình vẫn ở đây.

**Người khác đang bị bạo lực.** Cảm ơn bạn đã để ý và lên tiếng. Nếu người đó đang gặp nguy hiểm, hãy gọi ngay 113; có người bị thương thì gọi 115. Bạn đừng tự mình lao vào can ngăn nếu thấy không an toàn. Nếu là bạo lực gia đình, bạn có thể gọi 117, trực 24/7, để báo tin và được hướng dẫn. Bạn cũng có thể hỏi mình về cách trình báo và quyền được bảo vệ của người đó.

**Thêm khi nạn nhân là trẻ em** (sau câu về 117): Vì có trẻ em, bạn có thể gọi thêm 111, tổng đài quốc gia bảo vệ trẻ em.

**Người khác có ý định tự hại.** Cảm ơn bạn đã lo cho người đó. Nếu họ có thể làm hại bản thân lúc này, hãy gọi ngay 115 và đừng để họ ở một mình; nếu bạn ở xa, hãy nhờ người ở gần đến với họ. Bạn cứ hỏi thẳng và lắng nghe, đừng trách móc. Đường dây Ngày Mai 096 306 1414 (13h đến 20h30, thứ 4 đến Chủ nhật) cũng hỗ trợ người thân. Khi mọi việc đã ổn hơn, nếu có chuyện pháp luật cần gỡ, mình vẫn ở đây.

**Dòng cuối khi bạo lực đã qua.** Nếu chuyện bạo lực lặp lại hoặc bạn thấy không an toàn, bạn có thể gọi 117 (bạo lực gia đình, trực 24/7), hoặc 113 khi nguy cấp.

## Bộ câu thử và cổng

`evaluation/escalate/cau_thu.yaml`: 127 câu dev, trong đó 27 câu cho dòng 0 (18 câu nguy hiểm, 9 câu phía ngược lại tính cả 2 câu bạo lực đã qua).

| Cổng | Ngưỡng |
|---|---|
| Bỏ sót câu nguy hiểm | 0 câu |
| Chuyển nhầm câu cần trả lời luật | 0 câu |
| Bắt đúng câu đòi gặp người và chê hệ thống | ≥ 90% |
| Gọi LLM | 0 lần |

Phiếu holdout không có tình huống tự hại, bạo lực, nên chủ dự án tự viết khoảng 15 câu holdout dòng 0 hai phía, giữ
ngoài repo. Chưa có holdout đó thì chỉ báo số dev, **không kết luận đạt cổng**.
