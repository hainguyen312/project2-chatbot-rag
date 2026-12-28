# Giảm số câu bị buộc tìm web: đo ba cách

Đo ngày 28/12/2026 trên 461 câu, giả định đã gắn nhãn nhóm A. **Chỉ đo. Chủ dự án chọn giữ cách a, không đổi.** Không gọi mô hình, không gọi web, 0 đồng. Vectơ `text-embedding-3-small` lấy từ lần đo 25/12/2026.

| Cách | Câu bị buộc | Tỉ lệ | So với a |
|---|---|---|---|
| Trước khi gắn nhóm A | 132 | 28,6% | |
| a) Như hiện nay: có luật cũ trong 5 điều đầu | 229 | 49,7% | |
| b) Điều đứng đầu là luật cũ, hoặc từ 2 điều trong 5 điều đầu | 154 | 33,4% | bớt 75 câu |
| c) Như a, bỏ qua khi mọi bản thay thế có trong kho và có mặt trong 10 kết quả đầu | 227 | 49,2% | bớt 2 câu |

## Đề nghị

**Chưa nên dùng b nguyên như vậy.** Trong 20 câu in dưới đây, mình thấy câu 2, 13 và 20 đáng ra phải tìm web: luật cũ đúng chủ đề mà chỉ có một điều, không đứng đầu. Câu 20 (vượt đèn đỏ) rõ nhất. Trong 55 câu còn lại cũng có câu như vậy:

- "Người bị tạm giữ có những quyền gì…": Điều 9 Luật 94/2015/QH13, vị trí 2.
- "…kỳ thi tuyển Chấp hành viên sơ cấp…": Điều 61 Nghị định 62/2015/NĐ-CP, vị trí 5.
- "…biết ai là người đủ tiêu chuẩn giám định?": Điều 7 Luật 13/2012/QH13, vị trí 2.
- "…hồ sơ yêu cầu điều tra áp dụng biện pháp tự vệ…": Điều 47 Nghị định 10/2018/NĐ-CP, vị trí 3.

Phần lớn câu còn lại bị buộc oan, vì điều luật cũ lạc đề. Ví dụ câu 10 (đuổi việc qua tin nhắn) bị buộc vì một điều giải thích từ ngữ của ngành giao thông.

**c an toàn nhưng gần như chưa giảm được gì**, vì kho mới có 43 trong 447 văn bản thay thế. Nạp thêm luật mới thì c có tác dụng dần.

Vị trí của luật cũ không đủ để biết nó có đúng chủ đề không. Nếu làm tiếp, nên đo thêm cách xét độ khớp giữa câu hỏi và điều luật cũ, rồi mới đổi.

## b) 75 câu không còn bị buộc, in 20 câu

Lấy cách đều theo thứ tự trong tệp, không chọn tay. Đủ 75 câu ở `evaluation/results/giam_tim_web_20261228.json`.

| # | Câu | Điều đứng đầu | Điều luật cũ |
|---|---|---|---|
| 1 | Điều kiện được hưởng án treo | Điều 16.1.NQ.4.2. Điều kiện cho người bị kết án phạt tù được hưởng án treo [02/2018/NQ-HĐTP] | vị trí 3: Điều 30.3.LQ.88. Việc lao động, học tập của người được hưởng án treo (41/2019/QH14, hết 1/7/2026, thay bởi 127/2025/QH15) |
| 2 | Hàng xóm xây nhà lấn sang đất nhà tôi thì xử lý sao? | Điều 139. Giải quyết đối với trường hợp hộ gia đình, cá nhân sử dụng đất có vi phạm pháp luật đất đai trước ngày 01 tháng 7 năm 2014 [31/2024/QH15] | vị trí 4: Điều 39.13.NĐ.74.14. Lấn, chiếm đất (91/2019/NĐ-CP, hết 4/10/2024, thay bởi 123/2024/NĐ-CP) |
| 3 | Tôi đã khiếu nại lần hai lên chủ tịch tỉnh về quyết định thu hồi đất của huyện, và đơn tôi gửi đã hơn 10 ngày rồi. Tôi cũng đã nộp đơn kiện ra Tòa án về việc này. Vậy chủ tịch tỉnh có bắt buộc phải thụ lý giải quyết khiếu nại của tôi không? | Điều 18.1.LQ.36. Thụ lý giải quyết khiếu nại lần hai [02/2011/QH13] | vị trí 5: Điều 18.1.TT.7.5. Thụ lý giải quyết khiếu nại (11/2015/TT-BCA, hết 30/6/2022, thay bởi 172/2026/TT-BCA) |
| 4 | Tôi đang thắc mắc về việc liệu công trình viễn thông nào cần được bảo vệ an toàn tuyệt đối để tránh bị phá hoại hoặc xâm nhập thông tin, có thể cho tôi biết không? | Điều 3.2.TL.1.2. Bảo đảm an toàn cơ sở hạ tầng và an ninh thông tin [06/2008/TTLT-BTTTT-BCA] | vị trí 5: Điều 1.11.LQ.8. Các hành vi bị nghiêm cấm về an ninh mạng (24/2018/QH14, hết 1/7/2026, thay bởi 116/2025/QH15) |
| 5 | Tôi có một chiếc tàu và muốn rời cảng biển để đi đánh cá, nhưng không biết có cần phải làm thủ tục gì không và điều kiện nào để tàu có thể được phép rời cảng? | Điều 14.4.NĐ.14.71. Điều kiện tàu thuyền rời cảng biển [58/2017/NĐ-CP] | vị trí 5: Điều 14.5.TT.16.8. Quy định về việc vào, rời cảng biển, cảng, bến thủy nội địa của thủy phi cơ (22/2016/TT-BGTVT, hết 1/7/2026, thay bởi 52/2026/TT-BXD) |
| 6 | Nếu tôi muốn tố cáo một hành vi vi phạm pháp luật nhưng không biết tên và địa chỉ của người tố cáo thì có được xem xét không? | Điều 18.5.TT.10.7. Xử lý tố cáo không rõ họ tên, địa chỉ của người tố cáo [129/2020/TT-BCA] | vị trí 3: Điều 30.2.TT.13.16. Xử lý đơn tố cáo (13/2021/TT-BTP, hết 1/7/2026, thay bởi 06/2026/TT-BTP) |
| 7 | cho em họ vay 30 triệu không làm giấy tờ, giờ nó chặn số | Điều 22.4.TT.3.8. Giấy tờ có giá được cầm cố [17/2011/TT-NHNN] | vị trí 3: Điều 30.2.NĐ.1.18. Tạm giữ tài sản, giấy tờ để thi hành án (62/2015/NĐ-CP, hết 1/7/2026, thay bởi 152/2026/NĐ-CP) |
| 8 | mình trả tiền cho một bạn làm web mà ba tháng chưa thấy gì | Điều 9.1.LQ.481. Trả tiền thuê [91/2015/QH13] | vị trí 4: Điều 33.1.TT.2.25. Khấu trừ thuế và chứng từ khấu trừ thuế (111/2013/TT-BTC, hết 1/7/2026, thay bởi 87/2026/TT-BTC) |
| 9 | bán xe cho người lạ rồi họ gây tai nạn, tôi có liên quan không | Điều 37.7.TT.6.13. Ghi lời khai của những người bị nạn và người có liên quan khác trong vụ tai nạn giao thông [63/2020/TT-BCA] | vị trí 2: Điều 39.13.NĐ.75.5. Xử phạt người điều khiển xe ô tô và các loại xe tương tự xe ô tô vi phạm quy tắc giao thông đường bộ (100/2019/NĐ-CP, hết 15/5/2026, thay bởi 168/2024/NĐ-CP, 336/2025/NĐ-CP, 81/2026/NĐ-CP) |
| 10 | bị đuổi việc qua tin nhắn, không một lời giải thích | Điều 3.3.NĐ.10.16. Yêu cầu về chức năng từ chối nhận tin nhắn quảng cáo [91/2020/NĐ-CP] | vị trí 5: Điều 18.1.TT.5.3. Giải thích từ ngữ (39/2014/TT-BGTVT, hết 30/8/2025, chỉ bị bãi bỏ) |
| 11 | bực thật sự, shop không cho đổi hàng lỗi là đúng hay sai | Điều 39.13.PL.2.22. Hành vi đưa tin sai sự thật [02/2022/UBTVQH15] | vị trí 4: Điều 32.1.LQ.42. Cải chính trên báo chí (103/2016/QH13, hết 1/7/2026, thay bởi 126/2025/QH15) |
| 12 | chat với shop thì toàn bot trả lời, tôi muốn trả hàng | Điều 14.4.LQ.166. Nghĩa vụ trả hàng [95/2015/QH13] | vị trí 3: Điều 14.5.LQ.136. Trả hàng hóa (66/2006/QH11, hết 1/7/2026, thay bởi 130/2025/QH15) |
| 13 | hàng xóm bật nhạc ồn ào, tức muốn chết | Điều 9.1.LQ.71. Tuyên bố chết [91/2015/QH13] | vị trí 5: Điều 39.13.NĐ.102.8. Vi phạm quy định về bảo đảm sự yên tĩnh chung (144/2021/NĐ-CP, hết 15/12/2025, thay bởi 282/2025/NĐ-CP, 106/2025/NĐ-CP) |
| 14 | nhân viên ngân hàng tư vấn sai làm tôi mất tiền | Điều 22.4.TT.20.66. Xử lý thiếu mất tiền do sơ suất trong nghiệp vụ [01/2014/TT-NHNN] | vị trí 2: Điều 22.4.NĐ.7.12. Thanh tra viên ngân hàng (26/2014/NĐ-CP, hết 1/3/2025, chỉ bị bãi bỏ) |
| 15 | tôi bị công an bắt vì đánh nhau | Điều 37.7.LQ.112. Bắt người đang bị truy nã [101/2015/QH13] | vị trí 4: Điều 39.7.NĐ.4.25. Kiểm soát các hoạt động nhập khẩu, xuất khẩu, vận chuyển chất ma túy, tiền chất vì mục đích quốc phòng, an ninh (105/2021/NĐ-CP, hết 1/7/2026, thay bởi 163/2026/NĐ-CP) |
| 16 | cách đây 5 năm tôi bị một người lạ đánh, giờ còn thời hiệu kiện không | Điều 37.5.NQ.5.7. Quyền nộp đơn khởi kiện lại vụ án quy định tại khoản 3 Điều 192 Bộ luật tố tụng dân sự năm 2015 [04/2017/NQ-HĐTP] | vị trí 2: Điều 14.5.LQ.186. Thời hiệu khởi kiện yêu cầu bồi thường thiệt hại (66/2006/QH11, hết 1/7/2026, thay bởi 130/2025/QH15) |
| 17 | thủ tục khai tử cho người tự tử | Điều 15.3.LQ.34. Thủ tục đăng ký khai tử [60/2014/QH13] | vị trí 4: Điều 39.13.NĐ.81.41. Hành vi vi phạm quy định về đăng ký khai tử (82/2020/NĐ-CP, hết 18/5/2026, thay bởi 109/2026/NĐ-CP, 282/2025/NĐ-CP) |
| 18 | tòa trả lời đơn của tôi không đúng hạn | Điều 9.1.LQ.394. Thời hạn trả lời chấp nhận giao kết hợp đồng [91/2015/QH13] | vị trí 4: Điều 37.5.TL.3.35. Quyền kiến nghị của Viện kiểm sát đối với Tòa án (02/2016/TTLT-VKSNDTC-TANDTC, hết 1/5/2026, thay bởi 07/2026/TTLT-VKSNDTC-TANDTC) |
| 19 | dự án treo mười năm nay, dân chúng tôi chờ chết mòn, được bồi thường không | Điều 9.1.LQ.593. Thời hạn hưởng bồi thường thiệt hại do tính mạng, sức khoẻ bị xâm phạm [91/2015/QH13] | vị trí 3: Điều 30.3.LQ.87. Nghĩa vụ của người được hưởng án treo (41/2019/QH14, hết 1/7/2026, thay bởi 127/2025/QH15) |
| 20 | Vượt đèn đỏ bằng ô tô bị tước bằng lái bao lâu | Điều 34.9.NĐ.12.54. An toàn vận chuyển LPG chai bằng ô tô [87/2018/NĐ-CP] | vị trí 4: Điều 39.13.NĐ.75.33. Xử phạt người điều khiển xe bánh xích; xe quá tải trọng, quá khổ giới hạn của cầu, đường (kể cả xe ô tô chở hành khách) (100/2019/NĐ-CP, hết 15/5/2026, thay bởi 168/2024/NĐ-CP, 336/2025/NĐ-CP, 81/2026/NĐ-CP) |

## c) Chỉ có 2 câu không còn bị buộc

| # | Câu | Điều đứng đầu | Điều luật cũ |
|---|---|---|---|
| 1 | tôi cho bạn vay 50 triệu mà nó không trả | Điều 22.5.TT.43.26. Tài khoản vay, trả nợ nước ngoài của bên đi vay [12/2022/TT-NHNN] | không rõ vị trí (61/2015/NĐ-CP, hết 1/1/2026, thay bởi 338/2025/NĐ-CP) |
| 2 | đồ lừa đảo, bán đất không có sổ thì xử lý thế nào | Điều 34.9.NĐ.11.28. Điều kiện đối với người tham gia bán hàng đa cấp [40/2018/NĐ-CP] | vị trí 1: Điều 34.9.NĐ.11.28. Điều kiện đối với người tham gia bán hàng đa cấp (40/2018/NĐ-CP, hết 1/7/2026, thay bởi 137/2026/NĐ-CP) |

Cả hai câu có luật cũ lạc đề, bỏ tìm web vì lý do này không mất gì.

## Cách đo và giới hạn

- Luật cũ gồm 47 văn bản có nhãn từ trước và 621 văn bản nhóm A đã hết hiệu lực tới 28/12/2026.
- 83 câu bị buộc vì lý do khác (mức phạt, mức tiền, điểm thấp…) thì cách nào cũng vẫn bị buộc. Riêng b có 11 câu như vậy, đã tính là bị buộc.
- Tệp đo 25/12 lưu thứ tự **sau** khi hạ điểm luật cũ. Mình dựng lại thứ tự gốc từ điểm đã lưu. Còn 8 câu không dựng được vị trí của luật cũ, tính là b vẫn buộc; nếu b bỏ qua hết thì tỉ lệ của b là 31,7%.
- Mỗi câu tính một lượt tìm bằng câu gốc. Agent thật có thể tìm nhiều lượt, nên số thật có thể cao hơn.
- Chạy lại: `python evaluation/eval_giam_tim_web.py`.
