# Rà văn bản hết hiệu lực trong kho luật

Tra ngày 28/12/2026. Chưa ghi gì vào production, chưa nạp văn bản nào. **Nhóm A đã duyệt ngày 28/12/2026: 661 văn bản, người duyệt là chủ dự án, không phải luật sư.** Cùng ngày duyệt thêm 01/2021/NĐ-CP của nhóm B và 6 văn bản trung gian (mục TG). Phần còn lại của nhóm B và nhóm C chưa duyệt.

## 1. Kết luận chính

| Nhóm | Văn bản | Điều | Đề nghị |
|---|---|---|---|
| A1. Hết hiệu lực toàn bộ | 621 | 8.868 | Đã duyệt |
| A2. Chưa hết, đã có ngày hết toàn bộ | 40 | 514 | Đã duyệt, nhãn tự bật đúng ngày |
| B. Có ngoại lệ hoặc còn áp dụng một phần | 142 | 3.558 | Xem từng dòng |
| C. Chưa chắc | 418 | 4.903 | Không gắn nhãn |

Danh sách từng dòng, có link: [ra-van-ban-het-hieu-luc-danh-sach.md](ra-van-ban-het-hieu-luc-danh-sach.md). Nhãn chỉ có trong chat sau khi chạy lệnh ở [GAN-NHAN.md](../deploy/GAN-NHAN.md).

Trong nhóm A và B có:

- **16 văn bản cũ nay nằm ở nhiều văn bản mới.** 100/2019/NĐ-CP → 168/2024 và 336/2025 (đường bộ), 81/2026 (đường sắt). 144/2021/NĐ-CP → 282/2025 (an ninh trật tự, tệ nạn xã hội, bạo lực gia đình) và 106/2025 (phòng cháy).
- **56 văn bản cũ có bản thay cũng đã hết hiệu lực.** Cột "Thay thế bởi" ghi bản đang có hiệu lực, chuỗi nằm ở ghi chú. Ví dụ 35/2014/TT-BCA → 55/2021 → 116/2026.
- **146 văn bản chỉ bị bãi bỏ, không có bản thay.** Chat sẽ ghi "bị bãi bỏ bởi" và không dùng số đó để tìm nội dung mới. Trong đó 30 dòng là phán đoán của mình sau khi đọc nội dung hai văn bản, ghi chú có câu "Đã đối chiếu nội dung".

**Nghị định 134/2013/NĐ-CP không hết hiệu lực toàn bộ:** khoản 2 Điều 30 [133/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-133-2026-nd-cp-469331.htm) chỉ bãi bỏ phần điện lực, nên dòng này ở nhóm C.

### Dòng sai trong bản trước

Mình mở lại nguồn của cả 766 dòng "đã hết hiệu lực" ở PR #102, và thấy **6 dòng sai**. Cả 6 chưa được duyệt nên chưa ảnh hưởng tới chat.

| Văn bản | Bản trước ghi | Đúng là |
|---|---|---|
| **15/2018/NĐ-CP** (an toàn thực phẩm, 44 điều) | Hết từ 26/1/2026, thay bởi 46/2026 | **Vẫn còn hiệu lực.** [15/2026/NQ-CP](https://congbao.chinhphu.vn/van-ban/nghi-quyet-so-15-2026-nq-cp-469344.htm) tạm ngưng 46/2026 cho tới khi có Luật An toàn thực phẩm sửa đổi |
| 11/2020/TT-BLĐTBXH | Bị 68/2025/TT-BXD thay thế | Không có câu thay thế. Chuyển nhóm C |
| 17/2024/TT-BCA | Bị 116/2026/TT-BCA bãi bỏ | 116/2026 chỉ bãi bỏ hai điều của văn bản sửa đổi nó. Chuyển nhóm C |
| 160/2010/TT-BTC | Hết toàn bộ | Chỉ bị bãi bỏ một phần. Chuyển nhóm C |
| 153/2020/NĐ-CP | Sai ngày và sai nguồn | Hết từ 5/6/2026 theo 200/2026/NĐ-CP, có ngoại lệ. Nhóm B |
| 124/2007/TT-BTC | Sai ngày | Hết từ 1/7/2022 |

Kết quả theo phép kiểm bạn yêu cầu cho nhóm A1, làm sau khi đã sửa 5 dòng cuối bảng trên:

- **Văn bản từ 40 điều trở lên: kiểm đủ 47, sai 1** (15/2018/NĐ-CP). Sau khi chuyển dòng này sang nhóm C còn 46.
- **40 dòng ngẫu nhiên còn lại: sai 0** (hạt giống 20261228).

Mình cũng đối chiếu với các nghị quyết, quyết định "tiếp tục có hiệu lực" hoặc "tạm ngưng hiệu lực", và danh mục hết hiệu lực hằng năm của các bộ. Ngoài 15/2018 không thấy thêm dòng nào mâu thuẫn.

## 2. Tỉ lệ câu bị buộc tìm web

Đo ngày 28/12/2026. Không gọi Tavily, không gọi mô hình, chi phí 0 đồng.

| Bộ câu hỏi | Số câu | Trước | Gắn nhóm A | Gắn A và B |
|---|---|---|---|---|
| **Kết quả tra thật đã lưu ngày 25/12** (vector `text-embedding-3-small`) | 461 | **28,6%** | **49,7%** | **54,7%** |
| Tra bằng BM25 trên máy, để đối chiếu | 430 | 24,9% | 54,4% | 59,3% |

- **Số câu phải tìm web tăng gần gấp đôi.** Chi phí Tavily và thời gian chờ của các câu này tăng theo.
- Lý do: hệ thống buộc tìm web khi **bất kỳ** điều nào trong 5 điều đứng đầu thuộc văn bản đã hết hiệu lực. Nếu chỉ xét 3 điều đầu thì tỉ lệ là 48,4%, chỉ xét điều đứng đầu thì 36,2% (gắn cả A và B). Đây là số tham khảo, mình chưa đổi cách xét.
- Mức "trước" tính với kho đã nạp 7 luật. Dòng tra thật dùng kết quả tra trên bản sao đầy đủ của production.
- 68 trong 2.305 điều không tra được số hiệu, tính là không có nhãn, nên tỉ lệ thật có thể cao hơn một chút.
- Phép đo chỉ cho biết bao nhiêu câu phải tìm web, không cho biết câu trả lời có đúng hơn không.

Chạy lại: `python evaluation/eval_nhan_hieu_luc.py --cache <thư mục ngoài repo>`. Kết quả: `evaluation/results/nhan_hieu_luc_20261228.json`.

## 3. Script cho production

Script chỉ đọc: mở giao dịch `READ ONLY` và chỉ dùng `SELECT`. Đặt biến `$C` như ở [NAP-LUAT.md](../deploy/NAP-LUAT.md), rồi chạy:

```bash
$C exec -T backend python -m scripts.ra_luat_het_hieu_luc
$C exec -T backend python -m scripts.ra_luat_het_hieu_luc --json > ra-luat.json   # nếu cần bản JSON
```

Script chỉ thấy văn bản **đã có nhãn** hết hiệu lực trong MySQL. Văn bản ở nhóm A và B chỉ xuất hiện sau khi bạn duyệt và gắn nhãn.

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

- **Nhóm B:** nhãn gắn cho cả văn bản, nên sẽ sai với phần còn áp dụng. Nhóm này gồm cả câu "tiếp tục thực hiện theo", như 205/2011, 53/2014 và 94/2017/TT-BTC.
- **12/2015/NĐ-CP** ở nhóm C: điều trong kho thuộc phần thuế tài nguyên, còn 320/2025/NĐ-CP là nghị định về thuế thu nhập doanh nghiệp.
- **37/2010, 166/2015 và 142/2014/TT-BTC** ở nhóm C: danh mục của Bộ Tài chính ghi đã hết hiệu lực, nhưng mình chưa mở được câu bãi bỏ gốc.
- **6 văn bản thay thế sẽ hết hiệu lực đầu năm 2027** đã có sẵn trong sổ (mục TG), nên câu tìm web tự chuyển sang bản mới đúng ngày. Chủ dự án duyệt mục này ngày 28/12/2026; các dòng này không ghi vào bảng `vanban`.
- **177/2026/NĐ-CP** ký ngày 19/5/2026 nhưng Công báo ghi hiệu lực từ 1/5/2026. Danh sách lấy ngày in trên Công báo.
- **36/2009/TTLT-BQP-BNV-BLĐTBXH-BTC**: ngày hết 1/12/2024 sớm hơn ngày ký 52/2025/NĐ-CP. Đây là hiệu lực trở về trước, đúng câu trong nguồn.
- Kho có 138 số hiệu ghi sai dạng (427 điều), ví dụ `17/2016/TT-BTTTTQuy`, `35/2021/TT-`. Mình không kết luận về các số hiệu này.

Cách gắn nhãn nhóm A ở production: [GAN-NHAN.md](../deploy/GAN-NHAN.md). Đề xuất cho nhóm B: [de-xuat-nhom-b.md](de-xuat-nhom-b.md). Đo cách giảm tìm web: [giam-tim-web.md](giam-tim-web.md).

## 6. Cách tra và giới hạn

- Nguồn là 6.238 văn bản đọc được trên Công báo điện tử. Kho lấy theo bản chụp ngày 25/12/2026.
- Chỉ kết luận "hết hiệu lực" khi Công báo có câu bãi bỏ hoặc thay thế cả văn bản. Câu trích nằm trong sổ `services/lawdata/hieu_luc_van_ban.json`, mục B2.
- Máy lọc câu trước, mình đọc lại sau. Phần lớn văn bản ít điều chỉ được đọc nhanh, nên vẫn có thể sót lỗi.
- Không quét vbpl.vn vì trang này không cho máy đọc tự động.
- "Không thấy câu bãi bỏ" không có nghĩa là văn bản còn hiệu lực.
- Kho chữ Công báo còn thiếu khoảng 1.779 văn bản giai đoạn 2020-2026, chủ yếu là thông tư, một số là bản quét. Mình đã tìm theo tên và tải thêm phần liên quan, nhưng vẫn có thể sót một bản thay mới hơn.
- Câu chuyển tiếp không nêu số hiệu cũ thì không bắt được, nên nhóm A vẫn có thể còn dòng đáng lẽ thuộc nhóm B.
- Danh mục hằng năm của các bộ: khoảng một phần ba là bản quét hoặc không tải được chữ, chưa đối chiếu.
