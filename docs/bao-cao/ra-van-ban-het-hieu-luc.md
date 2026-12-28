# Rà văn bản hết hiệu lực trong kho luật

Tra ngày 28/12/2026. Chỉ đọc và báo cáo: chưa ghi gì vào production, chưa nạp văn bản nào, chưa duyệt dòng nào trong danh sách mới.

## 1. Kết luận chính

- **766 nghị định, thông tư, quyết định trong kho có câu bãi bỏ hoặc thay thế trên Công báo và đã hết hiệu lực, nhưng chưa có nhãn.** Chúng chiếm 12.470 điều, khoảng 18% kho. Chat hiện vẫn có thể dẫn các điều này như luật đang áp dụng.
- Thêm 42 văn bản (536 điều) còn hiệu lực nhưng đã có ngày hết.
- 413 văn bản (4.837 điều) ghi "chưa rõ".
- **Thông tư 35/2014/TT-BCA đã hết hiệu lực từ 1/7/2021**, thay bởi [55/2021/TT-BCA](https://congbao.chinhphu.vn/van-ban/thong-tu-so-55-2021-tt-bca-33935.htm). Bản thay này cũng đã bị [116/2026/TT-BCA](https://congbao.chinhphu.vn/van-ban/thong-tu-so-116-2026-tt-bca-470078.htm) thay từ 1/7/2026.
- **Nghị định 134/2013/NĐ-CP không hết hiệu lực toàn bộ.** Khoản 2 Điều 30 [Nghị định 133/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-133-2026-nd-cp-469331.htm) (hiệu lực 25/5/2026) chỉ bãi bỏ phần điện lực. Phần an toàn đập thủy điện và phần tiết kiệm năng lượng vẫn còn. Vì vậy dòng này ghi "chưa rõ"; muốn gắn nhãn đúng thì phải gắn theo từng điều.

Danh sách đầy đủ có link từng dòng: [ra-van-ban-het-hieu-luc-danh-sach.md](ra-van-ban-het-hieu-luc-danh-sach.md).

## 2. Script cho production

Script chỉ đọc: mở giao dịch `READ ONLY` và chỉ dùng `SELECT`. Đặt biến `$C` như ở [NAP-LUAT.md](../deploy/NAP-LUAT.md), rồi chạy:

```bash
$C exec -T backend python -m scripts.ra_luat_het_hieu_luc
$C exec -T backend python -m scripts.ra_luat_het_hieu_luc --json > ra-luat.json   # nếu cần bản JSON
```

Script chỉ thấy văn bản **đã có nhãn** hết hiệu lực trong MySQL. 766 văn bản ở mục 1 chỉ xuất hiện sau khi bạn duyệt và gắn nhãn.

Mình chưa chạy script trên MySQL thật. Kết quả thử trên bản chụp dữ liệu ngày 25/12/2026, giả định 7 luật đã nạp: 47 văn bản hết hiệu lực, trong đó 34 văn bản (1.817 điều) thiếu ít nhất một văn bản thay thế. Đứng đầu:

| Luật cũ | Số điều | Bản thay thế chưa có trong kho |
|---|---|---|
| Thi hành án hình sự 41/2019/QH14 | 207 | 127/2025/QH15 |
| Hàng không dân dụng 66/2006/QH11 | 202 | 130/2025/QH15 |
| Thi hành án dân sự 26/2008/QH12 | 184 | 106/2025/QH15 |
| Thực hành tiết kiệm, chống lãng phí 44/2013/QH13 | 80 | 110/2025/QH15 |
| Công nghệ thông tin 67/2006/QH11 | 79 | 148/2025/QH15 |
| Thi hành tạm giữ, tạm giam 94/2015/QH13 | 73 | 128/2025/QH15 |
| Tương trợ tư pháp 08/2007/QH12 | 72 | 100, 101, 102 và 103/2025/QH15 |

## 3. Văn bản hay gặp, đã hết hoặc sắp hết hiệu lực

| Văn bản | Tên | Số điều trong kho | Hết từ | Văn bản bãi bỏ hoặc thay thế | Ghi chú |
|---|---|---|---|---|---|
| 35/2014/TT-BCA | Quy định chi tiết thi hành một số điều của Luật Cư trú và Nghị định số 31/2014/NĐ-CP ngày… | 28 | 1/7/2021 | [55/2021/TT-BCA](https://congbao.chinhphu.vn/van-ban/thong-tu-so-55-2021-tt-bca-33935.htm) |  |
| 36/2014/TT-BCA | Quy định về biểu mẫu sử dụng trong đăng ký, quản lý cư trú | 24 | 1/7/2021 | [56/2021/TT-BCA](https://congbao.chinhphu.vn/van-ban/thong-tu-so-56-2021-tt-bca-33936.htm) |  |
| 31/2014/NĐ-CP | Quy định chi tiết một số điều và biện pháp thi hành Luật Cư trú | 10 | 1/7/2021 | [62/2021/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-62-2021-nd-cp-33956.htm) |  |
| 144/2021/NĐ-CP | Quy định xử phạt vi phạm hành chính trong lĩnh vực an ninh, trật tự, an toàn xã hội;… | 81 | 15/12/2025 | [282/2025/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-282-2025-nd-cp-46543.htm) |  |
| 100/2019/NĐ-CP | Quy định xử phạt vi phạm hành chính trong lĩnh vực giao thông đường bộ và đường sắt | 86 | 15/5/2026 | [81/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-81-2026-nd-cp-469163.htm) |  |
| 82/2020/NĐ-CP | Quy định xử phạt vi phạm hành chính trong lĩnh vực bổ trợ tư pháp; hành chính tư pháp;… | 94 | 18/5/2026 | [109/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-109-2026-nd-cp-469352.htm) |  |
| 117/2020/NĐ-CP | Quy định xử phạt vi phạm hành chính trong lĩnh vực y tế | 118 | 15/5/2026 | [90/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-90-2026-nd-cp-469243.htm) |  |
| 12/2022/NĐ-CP | Quy định xử phạt vi phạm hành chính trong lĩnh vực lao động, bảo hiểm xã hội, người lao… | 64 | 10/9/2026 | [283/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-283-2026-nd-cp-470103.htm) |  |
| 16/2022/NĐ-CP | Quy định về xử phạt vi phạm hành chính về xây dựng | 86 | 26/8/2026 | [339/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-339-2026-nd-cp-470389.htm) |  |
| 45/2022/NĐ-CP | Quy định xử phạt vi phạm hành chính lĩnh vực bảo vệ môi trường | 78 | 14/11/2026 | [412/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-412-2026-nd-cp-471966.htm) |  |
| 01/2021/NĐ-CP | Về đăng ký doanh nghiệp | 101 | 1/7/2025 | [168/2025/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-168-2025-nd-cp-45354.htm) |  |
| 123/2020/NĐ-CP | Quy định về hóa đơn, chứng từ | 61 | 1/7/2026 | [254/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-254-2026-nd-cp-469957.htm) |  |
| 126/2020/NĐ-CP | Quy định chi tiết một số điều của Luật Quản lý thuế | 44 | 1/7/2026 | [252/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-252-2026-nd-cp-469958.htm) |  |
| 200/2014/TT-BTC | Hướng dẫn Chế độ kế toán Doanh nghiệp | 130 | 1/1/2026 | [99/2025/TT-BTC](https://congbao.chinhphu.vn/van-ban/thong-tu-so-99-2025-tt-btc-46529.htm) | Có ngoại lệ: các nội dung về kế toán cổ phần hóa doanh nghiệp nhà nước nêu tại khoản 2 Điều 31 Thông tư 99/2025/TT-BTC (ví dụ Điều 71, khoản 3.11 và 3.12 Điều 21) còn áp dụng tới khi có văn bản thay thế. |
| 146/2018/NĐ-CP | Quy định chi tiết và hướng dẫn biện pháp thi hành một số điều của Luật bảo hiểm y tế | 43 | 15/8/2025 | [188/2025/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-188-2025-nd-cp-45593.htm) |  |
| 54/2017/NĐ-CP | Quy định chi tiết một số điều và biện pháp thi hành Luật dược | 129 | 1/7/2025 | [163/2025/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-163-2025-nd-cp-45343.htm) |  |
| 151/2017/NĐ-CP | Quy định chi tiết một số điều của Luật Quản lý, sử dụng tài sản công | 138 | 1/7/2025 | [186/2025/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-186-2025-nd-cp-45548.htm) |  |
| 115/2020/NĐ-CP | quy định về tuyển dụng, sử dụng và quản lý viên chức | 68 | 1/7/2026 | [259/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-259-2026-nd-cp-469993.htm) |  |
| 62/2015/NĐ-CP | Quy định chi tiết và hướng dẫn thi hành một số điều của Luật Thi hành án dân sự | 82 | 1/7/2026 | [152/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-152-2026-nd-cp-469524.htm) |  |
| 20/2021/NĐ-CP | Quy định chính sách trợ giúp xã hội đối với đối tượng bảo trợ xã hội | 39 | 5/10/2026 | [335/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-335-2026-nd-cp-470340.htm) |  |
| 293/2025/NĐ-CP | Quy định mức lương tối thiểu đối với người lao động làm việc theo hợp đồng lao động | 5 | 1/1/2027 | [399/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-399-2026-nd-cp-470908.htm) |  |

Riêng 100/2019: xử phạt **đường bộ** nay theo 168/2024/NĐ-CP; 81/2026 chỉ thay phần đường sắt. Kho mới có 6 điều của 168/2024.

## 4. Đề xuất nạp trước

Chọn theo ba điều: người dùng hay hỏi, luật cũ đang nằm trong kho, và có đúng bản đang áp dụng trên Công báo. Mình đã đọc thử cả 10 văn bản bằng công cụ nạp trên máy, không ghi vào kho; số điều dưới đây là số công cụ đọc được.

| # | Nội dung | Văn bản (link Công báo) | Số điều | Hiệu lực từ | Lý do và lưu ý |
|---|---|---|---|---|---|
| 1 | Xử phạt về hôn nhân gia đình, hộ tịch, công chứng, luật sư, thi hành án | [109/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-109-2026-nd-cp-469352.htm) | 93 | 18/5/2026 | Thay 82/2020 (94 điều đang có trong kho) |
| 2 | Xử phạt về lao động, bảo hiểm xã hội | [283/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-283-2026-nd-cp-470103.htm) | 68 | 10/9/2026 | Thay 12/2022 (64 điều) |
| 3 | Đăng ký doanh nghiệp | [29/2026/VBHN-NĐ-BTC, bản hợp nhất của 168/2025/NĐ-CP](https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-29-2026-vbhn-nd-btc-470413.htm) | 122 | 1/7/2025 | Thay 01/2021 (101 điều). Phải dùng bản hợp nhất vì 168/2025 đã bị 296/2026 sửa từ 23/7/2026. Công cụ báo bỏ Điều 37 và 111 đã bãi bỏ |
| 4 | Hóa đơn, chứng từ điện tử | [254/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-254-2026-nd-cp-469957.htm) | 45 | 1/7/2026 | Thay 123/2020 (61 điều) |
| 5 | Hướng dẫn Luật Quản lý thuế | [252/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-252-2026-nd-cp-469958.htm) | 76 | 1/7/2026 | Thay 126/2020 (44 điều). Đi cùng Luật Quản lý thuế 108/2025 trong đợt 7 luật |
| 6 | Hướng dẫn Luật Cư trú | [116/2026/TT-BCA](https://congbao.chinhphu.vn/van-ban/thong-tu-so-116-2026-tt-bca-470078.htm) | 28 | 1/7/2026 | Thay 55/2021, văn bản đã thay 35/2014 (28 điều). Đi cùng Luật Cư trú 68/2020 |
| 7 | Bảo hiểm y tế | [188/2025/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-188-2025-nd-cp-45593.htm) | 72 | 15/8/2025, nhiều điều từ 1/7/2025 | Thay 146/2018 (43 điều) |
| 8 | Thi hành án dân sự | [106/2025/QH15](https://congbao.chinhphu.vn/van-ban/luat-so-106-2025-qh15-468668.htm) | 116 | 1/7/2026 | Thay 26/2008 (184 điều). Bị 34/2026/QH16 sửa một số điều (trong đó có Điều 10 và 26) từ 1/3/2027: tới ngày đó phải nạp lại bản hợp nhất |
| 9 | Viên chức | [129/2025/QH15](https://congbao.chinhphu.vn/van-ban/luat-so-129-2025-qh15-468689.htm) | 43 | 1/7/2026 | Thay 58/2010 (61 điều) |
| 10 | Lương tối thiểu | [399/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-399-2026-nd-cp-470908.htm) | 5 | 1/1/2027 | Thay 293/2025 (5 điều). **Chỉ nạp từ 1/1/2027** |

Chưa đề xuất, dù hay được hỏi:

- **[168/2024/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-168-2024-nd-cp-43733.htm)** (xử phạt giao thông đường bộ): đã bị [238/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-238-2026-nd-cp-469913.htm) sửa nhiều điểm. Mình không thấy bản hợp nhất; nạp bản gốc sẽ trả lời theo mức cũ ở những điểm đó. Nên nạp ngay khi có bản hợp nhất.
- **[282/2025/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-282-2025-nd-cp-46543.htm)** (xử phạt an ninh, trật tự): bị 17/2026, 59/2026 và [347/2026](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-347-2026-nd-cp-470418.htm) sửa hoặc bãi bỏ một phần. Cùng lý do.
- **[154/2024/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-154-2024-nd-cp-43275.htm)** (hướng dẫn Luật Cư trú): bị 58/2026 sửa từ 15/3/2026. Cùng lý do.
- Thuế thu nhập cá nhân và Công chứng: giữ kế hoạch cũ ở [luat-can-nap.md](luat-can-nap.md), chờ bản áp dụng từ 1/1/2027.
- Bộ luật Hình sự 36/2026/QH16 và Bộ luật Tố tụng hình sự 50/2026/QH16: tới 1/3/2027 mới có hiệu lực.

## 5. Cần xem kỹ khi duyệt

- **32 dòng có ngoại lệ** (cột ghi chú): văn bản cũ hết hiệu lực trừ vài điều. Nhãn hiện gắn cho cả văn bản, nên sẽ sai với các điều được giữ lại.
- **177/2026/NĐ-CP** ký ngày 19/5/2026 nhưng Công báo ghi hiệu lực từ 1/5/2026. Danh sách lấy ngày in trên Công báo.
- **36/2009/TTLT-BQP-BNV-BLĐTBXH-BTC**: ngày hết 1/12/2024 sớm hơn ngày ký 52/2025/NĐ-CP. Đây là hiệu lực trở về trước, đúng câu trong nguồn.
- Kho có 138 số hiệu ghi sai dạng (427 điều), ví dụ `17/2016/TT-BTTTTQuy`, `35/2021/TT-`. Mình không kết luận về các số hiệu này.

Cách duyệt: báo mình dòng nào được, dòng nào không. Mình đổi `duyet` thành `true` trong sổ, rồi gắn nhãn ở production theo quy trình `scripts/sua_nhan_hieu_luc.py` như lần trước.

## 6. Cách tra và giới hạn

- Nguồn là 6.238 văn bản đọc được trên Công báo điện tử. Kho lấy theo bản chụp ngày 25/12/2026.
- Chỉ kết luận "hết hiệu lực" khi Công báo có câu bãi bỏ hoặc thay thế cả văn bản. Câu trích nằm trong sổ `services/lawdata/hieu_luc_van_ban.json`, mục B2.
- Máy lọc câu trước, mình đọc lại sau. Phần lớn văn bản ít điều chỉ được đọc nhanh, nên vẫn có thể sót lỗi.
- Không quét vbpl.vn vì trang này không cho máy đọc tự động.
- "Không thấy câu bãi bỏ" không có nghĩa là văn bản còn hiệu lực.
