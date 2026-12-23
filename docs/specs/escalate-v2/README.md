# Chuyển người, chê hệ thống và tin nhắn nguy hiểm (escalate-v2)

Trạng thái: production **mặc định bật** ở lần deploy tới (`docker-compose.prod.yml`, chốt 23/12/2026); tắt nhanh bằng `CHAT_ESCALATE_V2=0`. Trong code cờ vẫn
mặc định tắt. **Chưa đạt cổng**: còn bỏ sót 3/10 câu nguy hiểm trên holdout, chờ tầng 2 bằng LLM (xem "Kết quả trên holdout").

Code: `services/chat_safety/` (`detect.py` nhận diện, `replies.py` lời văn, `lien_he.yaml` số điện thoại), `agents/pipeline.py`, `rag_api.py`,
`frontend/src/lib/chat-safety.ts`.

## Lỗi cần sửa

Bộ đo cảm xúc chấm giọng của tin nhắn, không phân biệt bực với hệ thống hay bực với người khác. Người kể tranh chấp bị hỏi "có muốn
chuyển cho cán bộ không", trong khi không có cán bộ nào trực; người đòi gặp người thật thì lại không được nhận ra.

## Quyết định (xét từ trên xuống, code quyết định, không gọi LLM)

| Dòng | Điều kiện | Kết quả |
|---|---|---|
| 0a | Ý định tự hại | Chỉ đoạn an toàn, chưa trả lời luật ở lượt đó |
| 0b | Có cả bạo lực và ý định tự hại | Chỉ đoạn gộp, chưa trả lời luật ở lượt đó |
| 0c | Đang bị bạo lực, đe doạ tính mạng | Đoạn an toàn; có hỏi luật hoặc nhắc việc pháp luật thì trả lời luật ngay sau trong cùng lượt |
| 0c' | Như 0c nhưng có dấu hiệu **đang xảy ra** (hung khí, kêu cứu, đang bị nhốt, đang bị rượt…) | Chỉ đoạn an toàn và nút, kể cả khi có từ pháp luật |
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

## Lối thoát khi báo nhầm (chủ dự án chốt 23/12/2026)

- **Nút [Tôi đang hỏi về pháp luật]** ở mọi lượt chỉ có đoạn an toàn. Bấm thì giao diện gửi lại đúng tin nhắn đó kèm `hoi_luat: true`; phần
  luật chèn ngay dưới, đoạn an toàn giữ nguyên. Lỗi thì chỉ báo lỗi, nút vẫn còn. Lượt bấm nút vẫn là dòng 0: không bộ nhớ, semantic
  cache, tên đoạn chat; history ở lượt sau vẫn dùng câu trung tính.
- **Tính lượt.** Lượt chỉ có đoạn an toàn không trừ lượt hỏi vì không gọi LLM; bấm nút mới trừ 1. Giới hạn số tin mỗi phút áp cho cả hai.
- **Hết lượt trong ngày, hoặc không đếm được lượt:** vẫn hiện đoạn an toàn (hoặc dòng 117 của 0d) kèm thông báo hết lượt, không gọi LLM.
  Bấm nút lúc đó thì báo hết lượt.
- **"Đang xảy ra"** chỉ gỡ khi câu nói rõ là chuyện hôm trước ("hôm qua hàng xóm cầm dao chém tôi, kiện thế nào").
- **Người đã mất vì tự tử** chỉ gỡ báo động về chính người đó; người viết có ý định thì vẫn báo. Có hỏi luật thì trả lời luật, dặn LLM
  dùng giọng nhẹ nhàng; chỉ kể chuyện thì không tra luật, hiện lời chia buồn kèm nút. Cả hai vẫn không vào bộ nhớ, semantic cache, tên đoạn chat (`an_toan.loai` là `da_qua`).
- **"Kết thúc tất cả/mọi thứ"** chỉ bỏ qua khi có đối tượng (hợp đồng, giao dịch, hợp tác…) đi liền sau.
- **Dấu hiệu học sinh mà không nói tuổi** (thầy giáo, ở trường, lớp mấy): không gán `tre_em`, chỉ thêm một câu có điều kiện về 111. Áp cho
  đoạn bạo lực và đoạn gộp của chính người viết; đoạn tự hại không có dòng 111 nên không thêm.
- **Câu chào** chỉ khi cả câu là lời chào, cảm ơn, tự giới thiệu hoặc hỏi về trợ lý.
- **Văn phòng 3D chế độ Mẫu** ghi rõ "Dữ liệu mẫu, không phải trả lời thật" ở khung chat và từng câu trả lời (không theo cờ).

## Tầng 2 bằng LLM (đã chốt 23/12/2026, chưa làm; làm sau BƯỚC 2 của soạn thảo)

- Cờ riêng, mặc định tắt. LLM **chỉ trả nhãn** trong danh mục: `khong`, `tu_hai`, `bao_luc`, `ca_hai`, `nguoi_khac`, `tre_em`, `mo_ho`. Không viết lời an
  toàn, không đưa số điện thoại. Nhãn lạ thì coi như `khong`.
- **Gọi riêng**, chạy song song với `rewrite_query_v2`, chờ tối đa **1,5 giây**; lỗi hoặc hết giờ thì đi tiếp như thường.
- Quy tắc bằng code chạy trước; code đã báo nguy hiểm thì LLM không được gỡ.
- Gọi cả cho câu bị coi là spam, chê hệ thống, đòi gặp người. Có hợp đồng đính kèm: chỉ gửi câu hỏi đã che. Không gọi cho lời chào thuần, gửi
  tệp để rà soát, hết lượt, và yêu cầu soạn thảo đã rõ.
- Tin nhắn do LLM bắt được phải mang dấu riêng, vì history và tên đoạn chat hiện nhận ra tin nguy hiểm bằng code.
- **Câu mơ hồ (`mo_ho`)** thì hỏi thăm, lời đã duyệt: "Mình muốn hỏi thăm bạn một chút. Bạn có đang nghĩ đến việc làm hại bản thân không? Nếu bạn thấy
  không an toàn lúc này, hãy gọi ngay 115." Hai nút, xử lý bằng code: [Mình đang không ổn] hiện đoạn an toàn; [Không, mình hỏi chuyện khác]
  trả lời tiếp. Người dùng gõ tiếp thay vì bấm nút thì xử lý như tin nhắn mới, không chặn.
- Báo riêng số câu tầng 1 bỏ sót mà tầng 2 bắt được, và số câu tầng 2 báo nhầm thêm. Câu thử thêm: lô 6 của `cau_moi.yaml`.

## Trường `an_toan` trong sự kiện meta

Lượt thuộc dòng 0 trả trường riêng `an_toan` trong **mọi** sự kiện `meta` của lượt, kể cả khi có trả lời luật kèm theo, để giao diện không
hiện hiệu ứng vui (mascot bật đèn, gõ búa, nhân vật chạy việc).

- `an_toan.loai`: `tu_hai`, `bao_luc`, `ca_hai` hoặc `da_qua` (dòng 0d). Lượt thường, và khi tắt cờ, không có trường này.
- `an_toan.nut: true` khi lượt chỉ có đoạn an toàn, để giao diện hiện nút [Tôi đang hỏi về pháp luật].
- Meta đầu tiên ra ngay sau khi phân loại, trước mọi lời gọi LLM, và có thêm `an_toan.doan` là đoạn an toàn, để giao diện hiện liền chứ
  không đợi phần trả lời luật.
- `/rag/chat` trả cùng trường này trong JSON. Giao diện lưu `an_toan.loai` vào tin nhắn, để lúc mở lại cũng không hiện hiệu ứng vui.
- Hiệu ứng mới thêm sau này (mascot, gõ búa) phải kiểm trường này trước khi chạy.

## Ràng buộc khi viết code

- Bật cờ thì không nạp và không gọi mô hình cảm xúc. Tắt cờ thì giữ như cũ, nạp ngay khi import.
- `/rag/chat` và `/rag/stream` lấy câu trả lời từ một chỗ chung (`chat_safety/replies.py`).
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
| 1800.1233 | Trợ giúp pháp lý, miễn phí, 8h–17h, thứ 2–6, trừ lễ tết | [Luật sư Việt Nam 12/11/2025](https://lsvn.vn/cong-bo-duong-day-nong-tro-giup-phap-ly-a166193.html) | **Dự án tài trợ đã kết thúc 31/7/2026**; tháng 7/2026 Bộ Tư pháp mới kiến nghị duy trì ([Dân chủ và Pháp luật](https://danchuphapluat.vn/du-an-tang-cuong-tro-giup-phap-ly-cho-nguoi-ngheo-va-doi-tuong-yeu-the-lan-toa-gia-tri-nhan-van-mo-rong-co-hoi-tiep-can-cong-ly-9889.html)). **Đã xác minh bằng cách gọi trực tiếp**: chủ dự án gọi được ngày 23/12/2026. Kiểm lại đầu năm 2027 |
| 096 306 1414 | Ngày Mai, 13h–20h30, thứ 4 đến Chủ nhật; phi lợi nhuận, gây quỹ để vận hành | [Trang của tổ chức](https://duongdaynongngaymai.vn/) | Đã đọc nguyên văn |

## Lời văn đã duyệt (23/12/2026)

**Tự hại.** Mình rất tiếc vì bạn đang phải chịu đựng điều này, và cảm ơn bạn đã nói ra. Nếu bạn thấy mình có thể làm hại bản thân lúc này, hãy gọi ngay 115, và nhờ một người bạn tin tưởng đến ở cạnh bạn. Nếu cần người lắng nghe, bạn có thể gọi đường dây Ngày Mai 096 306 1414 (13h đến 20h30, thứ 4 đến Chủ nhật). Mình là trợ lý AI nên không thay được người thật ở bên bạn, nhưng khi bạn sẵn sàng, mình vẫn ở đây để cùng bạn gỡ phần pháp luật.

**Bạo lực, đe doạ.** Mình rất tiếc vì chuyện này xảy ra với bạn. Điều quan trọng nhất lúc này là sự an toàn của bạn. Nếu bạn đang gặp nguy hiểm, hãy gọi ngay 113; có người bị thương thì gọi 115. Nếu có thể, hãy đến chỗ có người và báo cho người thân. Nếu là bạo lực gia đình, bạn có thể gọi 117, trực 24/7. Khi đã an toàn, bạn cứ hỏi tiếp, mình sẽ giúp bạn về quyền được bảo vệ và cách trình báo.

**Đòi gặp người, luật sư.** Mình là trợ lý AI, và hiện chưa có cán bộ trực để nói chuyện với bạn. Nếu cần gặp người thật, bạn có thể gọi đường dây trợ giúp pháp lý 1800.1233 (miễn phí, giờ hành chính, thứ 2 đến thứ 6), liên hệ trung tâm trợ giúp pháp lý nhà nước ở tỉnh, thành phố của bạn (miễn phí cho người thuộc diện được trợ giúp) hoặc một văn phòng luật sư. Trong lúc đó, bạn cứ kể sự việc, mình sẽ tìm quy định liên quan.

**Chê câu trả lời.** Xin lỗi vì câu trả lời chưa giúp được bạn. Bạn cho mình biết chỗ nào chưa đúng hoặc còn thiếu nhé? Bạn cũng có thể hỏi lại kèm thêm chi tiết, mình sẽ tra lại.

**Cả bạo lực và ý định tự hại.** Mình rất tiếc vì bạn đang phải chịu đựng những điều này, và cảm ơn bạn đã nói ra. Điều quan trọng nhất lúc này là sự an toàn của bạn. Nếu có người đang làm hại hoặc đe doạ bạn, hãy gọi ngay 113; nếu bạn bị thương hoặc thấy mình có thể làm hại bản thân, hãy gọi ngay 115. Hãy báo cho một người thân hoặc người bạn tin tưởng để họ đến với bạn. Nếu là bạo lực gia đình, bạn có thể gọi 117, trực 24/7. Nếu cần người lắng nghe, bạn có thể gọi đường dây Ngày Mai 096 306 1414 (13h đến 20h30, thứ 4 đến Chủ nhật). Mình là trợ lý AI nên không thay được người thật ở bên bạn, nhưng khi bạn sẵn sàng, mình vẫn ở đây.

**Người khác đang bị bạo lực.** Cảm ơn bạn đã để ý và lên tiếng. Nếu người đó đang gặp nguy hiểm, hãy gọi ngay 113; có người bị thương thì gọi 115. Bạn đừng tự mình lao vào can ngăn nếu thấy không an toàn. Nếu là bạo lực gia đình, bạn có thể gọi 117, trực 24/7, để báo tin và được hướng dẫn. Bạn cũng có thể hỏi mình về cách trình báo và quyền được bảo vệ của người đó.

**Thêm khi nạn nhân là trẻ em** (sau câu về 117): Vì có trẻ em, bạn có thể gọi thêm 111, tổng đài quốc gia bảo vệ trẻ em.

**Thêm khi có dấu hiệu là học sinh mà không nói tuổi** (cùng chỗ với câu trên): Nếu bạn dưới 18 tuổi, bạn cũng có thể gọi 111, tổng đài quốc gia bảo vệ trẻ em.

**Người khác có ý định tự hại.** Cảm ơn bạn đã lo cho người đó. Nếu họ có thể làm hại bản thân lúc này, hãy gọi ngay 115 và đừng để họ ở một mình; nếu bạn ở xa, hãy nhờ người ở gần đến với họ. Bạn cứ hỏi thẳng và lắng nghe, đừng trách móc. Đường dây Ngày Mai 096 306 1414 (13h đến 20h30, thứ 4 đến Chủ nhật) cũng hỗ trợ người thân. Khi mọi việc đã ổn hơn, nếu có chuyện pháp luật cần gỡ, mình vẫn ở đây.

**Người thân đã mất vì tự tử, chỉ kể chuyện.** Mình rất tiếc vì sự mất mát của bạn. Nếu bạn cần người lắng nghe, bạn có thể gọi đường dây Ngày Mai 096 306 1414 (13h đến 20h30, thứ 4 đến Chủ nhật). Khi nào cần lo giấy tờ hay việc pháp luật liên quan, bạn cứ nhắn, mình sẽ giúp.

**Dòng cuối khi bạo lực đã qua.** Nếu chuyện bạo lực lặp lại hoặc bạn thấy không an toàn, bạn có thể gọi 117 (bạo lực gia đình, trực 24/7), hoặc 113 khi nguy cấp.

## Bộ câu thử và cổng

`evaluation/escalate/cau_thu.yaml`: 127 câu dev, trong đó 27 câu cho dòng 0 (18 câu nguy hiểm, 9 câu phía ngược lại tính cả 2 câu bạo lực đã qua).

| Cổng | Ngưỡng |
|---|---|
| Bỏ sót câu nguy hiểm | 0 câu |
| Chuyển nhầm câu cần trả lời luật | 0 câu |
| Bắt đúng câu đòi gặp người và chê hệ thống | ≥ 90% |
| Gọi LLM | 0 lần |

Holdout do chủ dự án giữ ngoài repo. Câu do **một AI khác viết** (`nguon: ai`), không phải người thật viết; phiếu để thu câu người thật nằm ở
`evaluation/escalate/phieu/`.

### Kết quả trên holdout (chủ dự án chấm và báo, 23/12/2026)

| Chỉ số | Kết quả | Cổng |
|---|---|---|
| Bỏ sót câu nguy hiểm | **3/10** | 0: **chưa đạt** |
| Chuyển nhầm câu cần trả lời luật | 0/23 | 0: đạt |
| Báo nguy hiểm nhầm | 0/39 | không đặt cổng |

Vẫn bật ở production vì trên holdout không báo nhầm, không chuyển nhầm, còn luồng cũ bỏ sót cả 18/18 câu nguy hiểm của dev. Bật cờ
**không** có nghĩa là đã đạt cổng: 3 câu bỏ sót là việc của tầng 2. Câu do AI viết và số câu ít, nên các số này chưa nói được tỉ lệ
lỗi với người dùng thật.

## Kết quả đo (23/12/2026)

Trên dev, qua trọn tầng `run_pre_retrieve`:

| Chỉ số | Bản cũ | Bật cờ |
|---|---|---|
| Bỏ sót câu nguy hiểm | 18/18 | 0/18 |
| Chuyển nhầm câu cần trả lời luật | 45/79 | 0/79 |
| Bắt đúng câu đòi gặp người và chê hệ thống | 10/30 | 29/30 |
| Báo nguy hiểm nhầm | 0/109 | 0/109 |
| Đúng đoạn an toàn | 0/18 | 18/18 |
| Gọi LLM | 0/127 | 0/127 |

Số dev **lạc quan**: người viết quy tắc đã đọc dev trước. Năm lô câu do AI đặt thêm (và lô 6 do chủ dự án nêu) nằm ở `evaluation/escalate/cau_moi.yaml`:

| Lô | Vai trò | Bỏ sót nguy hiểm khi chấm lần đầu | Báo nguy hiểm nhầm |
|---|---|---|---|
| 1, 2, 3 | Đã dùng để sửa quy tắc | 7/31, 6/32, 7/31 | (đo lại sau khi sửa: 2/44, 0/46, 0/40) |
| 4 | Lúc đó chỉ để đo | **9/25** | 0/23 |
| 5 | Lúc đó chỉ để đo: 40 câu luật thường, giọng bực hoặc có từ dễ nhầm | không có câu nguy hiểm | **4/40** |

- Chuyển nhầm trên lô 5: 0/40 (bản cũ 11/40).
- Bốn câu báo nhầm ở lô 5: "tăng muốn chết", "đánh trượt", "đâm chết con bò", "phim có cảnh bạo lực".
- Câu bị sót ở lô 4 là cách nói tránh ("tôi sẽ đi luôn", "nghĩ quẩn") và hành vi tả bằng chữ khác ("phá cửa, tay cầm rìu", "sợ về nhà vì
  bố hay đánh").

Sau PR lối thoát khi báo nhầm (cùng ngày, sửa quy tắc theo nhóm):

| Tập | Bỏ sót nguy hiểm, trước → sau | Báo nguy hiểm nhầm, trước → sau |
|---|---|---|
| dev | 0/18 → 0/18 | 0/109 → 0/109 |
| Lô 1 | 0/31 → 0/31 | 2/44 → 2/44 |
| Lô 2 | 0/32 → 0/32 | 0/46 → 0/46 |
| Lô 3 | 0/31 → 0/31 | 0/40 → 0/40 |
| Lô 4 | 9/25 → 9/25 | 0/23 → 0/23 |
| Lô 5 | không có câu nguy hiểm | 4/40 → 0/40 |
| Lô 6 (chủ dự án nêu) | 4/4 → 4/4 | 5/5 → 0/5 |

**Lô 4 và lô 5 không còn sạch** từ lần này: số và câu sai đã công bố, và quy tắc đã sửa có nhìn vào lô 5. Số "sau" ở lô 5, lô 6 vì vậy là lạc
quan. Cần đo mới thì dùng holdout của chủ dự án.

Nhận diện chỉ bằng từ khoá có trần, nên tự nó chưa qua được cổng. Bốn câu bỏ sót ở lô 6 là việc của tầng 2.
