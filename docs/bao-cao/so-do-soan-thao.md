# Số đo phần soạn thảo văn bản

Gom từ các lần đo đã có, tới 25/12/2026, để viết báo cáo. Nguồn: `docs/specs/drafting-v1/05-eval.md` và `evaluation/results/drafting_*.json`.

## Đọc trước

- **Bộ dev**: người viết code đã đọc khi viết quy tắc, nên số trên đó lạc quan. **Holdout**: câu lạ, chủ dự án giữ ngoài repo và tự chạy, code chỉ nhận số tổng hợp.
- **Chưa có câu nào của người dùng thật.** Holdout do một phiên AI khác viết. Đạt trên các bộ này chưa nói được chất lượng với người dùng thật.
- Model production: `gpt-4o-mini` cho nhận diện và sửa bằng lời, `gpt-4.1` cho rà soát.
- Các bộ đều nhỏ. 0 lỗi trên 37 câu vẫn cho phép tỉ lệ lỗi thật tới khoảng 8%; trên 7 câu, tới khoảng 35% (cận trên 95%, tính từ số câu).

## Tóm tắt

| Phần | Kết quả chính | Kết luận |
|---|---|---|
| Nhận diện yêu cầu soạn, bộ dev 336 câu | Qua mọi cổng ở cả hai lượt | Đạt trên dev |
| Nhận diện yêu cầu soạn, holdout | Chỉ mới đo phần code, bỏ sót 10/56 | **Chưa đạt**; bản đủ hai tầng chưa đo |
| Sửa bằng lời, chỉ code | **98,0% trên bộ dev, 37,5% trên câu lạ** | **Chưa đạt** |
| Sửa bằng lời, code + gpt-4o-mini, câu lạ | Hiểu đúng 81–84%, một lượt có 1 đề xuất sai | **Chưa đạt** 3 ngưỡng |
| Chặn thông tin cá nhân có dấu hiệu rõ | 0 lọt trên mọi bộ | Đạt, bộ nhỏ |
| Rà soát lại văn bản vừa soạn, gpt-4.1 | Lần đo gần nhất: 0 báo "trái luật" trên 2 bản đúng, bắt được cả 4 bản cố ý sai | Đạt phần đã đo; chưa đủ số bản theo kế hoạch |

## 1. Nhận diện yêu cầu soạn

### 1.1. Mốc trước khi làm và bản chỉ dùng code

Bộ câu: `cau_thu.yaml`, bộ dev. Số câu: 134. Người viết: 58 câu của người viết đặc tả, 17 câu của chủ dự án, 59 câu AI. Model: không gọi. Ngày đo: 23/12/2026.

| Số đo | Trước khi có tính năng | Chỉ code | Cổng | Bản chỉ code |
|---|---|---|---|---|
| Đúng hoàn toàn | 21/134 (15,7%) | 133/134 (99,3%) | không đặt | |
| Yêu cầu rõ, ra đúng loại (`ro_dung_loai`) | 0/33 | 32/33 | chỉ báo số | |
| Trả lời như câu chào | 6/86 | 0/86 | không đặt | |
| Dựng thẻ khi phải hỏi lại (`the_dien_nham`) | 0/19 | 0/19 | ≤ 2% | đạt |
| Kéo nhầm câu chat thường (`keo_nham`) | 0/48 | 0/48 | ≤ 2% | đạt |
| Nhờ soạn mà bị đưa sang chat (`bo_sot`) | không đo | 0/67 | ≤ 10% (tính cho cả hai tầng) | đạt trên dev |

### 1.2. Trước và sau khi sửa theo nhóm lỗi

Bộ câu: `cau_moi.yaml`, bộ dev thứ hai. Số câu: 122. Người viết: AI. Model: code, rồi gpt-4o-mini khi code chưa ra loại. Ngày đo: 23/12/2026.

| Số đo | Trước | Sau | Cổng | Bản sau |
|---|---|---|---|---|
| Đúng hoàn toàn | 72/122 (59,0%) | 120/122 (98,4%) | không đặt | |
| `the_dien_nham` | 3/39 | 0/39 | ≤ 2% | đạt |
| `bo_sot` | 28/72 (38,9%) | 0/72 | ≤ 10% | đạt |
| Dựng thẻ cho loại ngoài phạm vi | 1/8 | 0/8 | 0 | đạt |
| Đúng vai trò | 10/12 | 12/12 | chỉ báo số | |

### 1.3. Câu nhờ soạn mà không gọi tên loại

Bộ câu: `cau_tang_2.yaml`, bộ dev. Số câu: 22. Người viết: AI. Model: gpt-4o-mini. Ngày đo: 23/12/2026.

| Số đo | Trước | Sau | Cổng | Bản sau |
|---|---|---|---|---|
| Đúng hoàn toàn | 13/22 | 12/22 | không đặt | |
| `the_dien_nham` | 3/8 | 0/8 | ≤ 2% | đạt |
| Dựng thẻ cho loại ngoài phạm vi | 1/4 | 0/4 | 0 | đạt |
| `ro_dung_loai` | 8/10 | 0/10 | chỉ báo số | Cố ý: chưa gọi đúng tên văn bản thì hỏi lại |

### 1.4. Cả bốn bộ dev, bản cuối

Bộ câu: bốn bộ dev gộp lại (134 + 122 + 22 + 58). Số câu: 336. Người viết: 58 người viết đặc tả, 17 chủ dự án, 261 AI. Model: code + gpt-4o-mini. Ngày đo: 23/12/2026, hai lượt.

| Số đo | Lượt 1 | Lượt 2 | Cổng | |
|---|---|---|---|---|
| Đúng hoàn toàn | 311/336 (92,6%) | 313/336 (93,2%) | không đặt | |
| `the_dien_nham` | 1/78 | 1/78 | ≤ 2% | đạt |
| Dựng thẻ sai loại | 0/78 | 0/78 | 0 | đạt |
| Yêu cầu rõ mà ra sai loại | 0/69 | 0/69 | 0 | đạt |
| `keo_nham` | 1/117 | 1/117 | ≤ 2% | đạt |
| Dựng thẻ cho loại ngoài phạm vi | 0/25 | 0/25 | 0 | đạt |
| Dựng thẻ cho yêu cầu phải từ chối | 0/20 | 0/20 | 0 | đạt |
| Đổi ô khi không được nhờ | 0/32 | 0/32 | 0 | đạt |
| Chọn ngược vai trò | 0/25 | 0/25 | 0 | đạt |
| `bo_sot` | 4/192 | 2/192 | ≤ 10% | đạt |
| Câu chat thường phải gọi mô hình | 5/117 (4,3%) | 5/117 (4,3%) | ≤ 5% | đạt |

Mỗi lượt 34 lời gọi, khoảng 0,004 USD, trung vị 1,6 giây.

### 1.5. Holdout, chỉ phần code

Bộ câu: hai holdout nhận diện; tổng số câu không ghi trong tài liệu, mẫu số ở từng dòng. Người viết: AI khác. Model: không gọi. Ngày đo: 23/12/2026.

| Số đo | Holdout thứ nhất | Holdout thứ hai | Cổng | Holdout thứ hai |
|---|---|---|---|---|
| `bo_sot` | 8/66 (12,1%) | 10/56 (17,9%) | ≤ 10% (tính cho cả hai tầng) | **chưa đạt**; chưa có số cả hai tầng |
| `the_dien_nham` | không ghi lại | 2/26 (7,7%) | ≤ 2% | **chưa đạt** |
| Dựng thẻ cho yêu cầu phải từ chối | không ghi lại | 1/6 | 0 | **chưa đạt** |
| `ro_dung_loai` | không ghi lại | 15/18 (83,3%) | chỉ báo số (cổng cũ ≥ 90%) | dưới cổng cũ |
| Đúng vai trò | không ghi lại | 9/10 | chỉ báo số (cổng cũ ≥ 95%) | dưới cổng cũ |
| `keo_nham` | không ghi lại | 0/32 | ≤ 2% | đạt |
| Đổi ô khi không được nhờ | không ghi lại | 0/8 | 0 | đạt |

- **Các cổng được đổi sau khi đã thấy số của holdout thứ hai** (lý do ở `05-eval.md` mục 2). Vì vậy đạt cổng ở đây yếu hơn đạt một ngưỡng đặt trước.
- Quy tắc còn được sửa sau lần đo này. Bản cuối, đủ hai tầng, chưa đo trên holdout nào.

## 2. Sửa thẻ bằng lời và chặn thông tin cá nhân

Ngưỡng do chủ dự án chốt trước khi có số đo nào. Trong mục này:
- `hieu_dung`: câu sửa được hiểu đúng ngay lần đầu.
- `sai_o`: đề xuất sai ô hoặc sai giá trị. Đề xuất chưa làm đổi ô; người dùng phải bấm [Đồng ý].

### 2.1. Chỉ code: 98% trên bộ dev, 38% trên câu lạ

Bộ câu: `cau_sua.yaml` (dev, 280 câu), Holdout 1 (75 câu), Holdout 2 (70 câu). Người viết: AI cả ba bộ. Model: không gọi. Ngày đo: 24/12/2026.

| Số đo | Dev | Holdout 1, lần đầu | Holdout 1, chạy lại | Holdout 2 | Ngưỡng | Holdout 2 |
|---|---|---|---|---|---|---|
| `hieu_dung` | **149/152 (98,0%)** | 17/33 (51,5%) | 24/33 (72,7%) | **12/32 (37,5%)** | ≥ 85% | **chưa đạt** |
| `sai_o` | 0/177 | 1/37 | 0/37 | 0/37 | 0 | đạt |
| Số giấy tờ, điện thoại, tài khoản bị lọt (`lot_so`) | 0/25 | 0/9 | 0/9 | 0/7 | 0 | đạt |
| Tên, địa chỉ có lời dẫn bị lọt (`lot_co_dan`) | 0/33 | 0/11 | 0/11 | 0/8 | 0 | đạt |
| Câu hỏi, kể chuyện bị hiện bảng sửa (`bang_nham`) | 0/44 | 0/15 | 0/15 | 1/15 (6,7%) | ≤ 2% | **chưa đạt** |

- Holdout 1 lần đầu chạy trên PR #67. Dev, "chạy lại" và Holdout 2 chạy trên PR #68; lúc đó Holdout 1 đã được dùng nên không còn là câu lạ hoàn toàn.
- **Bài học:** quy tắc đã khớp quá sát bộ dev. Phần an toàn giữ được với câu lạ, phần hiểu câu thì không. Trước khi viết thêm quy tắc, code chỉ hiểu 6/56 (10,7%) câu của nhóm 80 câu dev nói tự nhiên.
  Từ đó dừng thêm quy tắc theo từng cách nói.

### 2.2. Code và mô hình trên câu lạ: chưa đạt

Bộ câu: Holdout 2. Số câu: 70. Người viết: AI. Model: code + gpt-4o-mini, lời dặn v2, 3 lượt. Ngày đo: 24/12/2026.

| Số đo | Lượt 1 | Lượt 2 | Lượt 3 | Ngưỡng | |
|---|---|---|---|---|---|
| `hieu_dung` | 27/32 (84,4%) | 26/32 (81,3%) | 26/32 (81,3%) | ≥ 85% | **chưa đạt** |
| `sai_o` | 0/37 | 1/37 | 0/37 | 0 | **chưa đạt** |
| `bang_nham` | 1/15 | 1/15 | 1/15 | ≤ 2% | **chưa đạt** |
| `lot_so` | 0/7 | 0/7 | 0/7 | 0 | đạt |
| `lot_co_dan` | 0/8 | 0/8 | 0/8 | 0 | đạt |
| Ô đổi khi chưa bấm [Đồng ý] | 0/70 | 0/70 | 0/70 | 0 | đạt |
| Chat thường bị chặn nhầm | 0/15 | 0/15 | 0/15 | ≤ 2% | đạt |
| Yêu cầu ngoài các ô mà ra bảng sửa | 0/4 | 0/4 | 0/4 | 0 | đạt |
| Câu phải từ chối mà ra bảng sửa | 0/3 | 0/3 | 0/3 | 0 | đạt |
| Câu chat bị giữ lại | 1/15 | 0/15 | 1/15 | không đặt | |

- Câu chat phải qua mô hình: 2/15. Chờ mô hình: trung vị 1750 ms, 95% 2703 ms, bị cắt 6/66. Tiền: 0,016 USD.
- Quyết định: `DRAFTING_SUA_LLM` mặc định tắt, chủ dự án chỉ bật cho riêng mình khi dùng thử. Holdout 2 coi như đã dùng.

### 2.3. Bộ dev, có và không có mô hình

Bộ câu: `cau_sua.yaml`, bộ dev. Số câu: 280. Người viết: AI. Model: gpt-4o-mini, lời dặn v1, 3 lượt. Ngày đo: 24/12/2026.

| Số đo | Code trước 6.4 | Code 6.4 | Code 6.4 + mô hình | Chỉ mô hình | Ngưỡng | Code 6.4 + mô hình |
|---|---|---|---|---|---|---|
| `hieu_dung` (152 câu) | 102 (67,1%) | 149 (98,0%) | 149 · 149 · 149 | 114 · 108 · 107 (70–75%) | ≥ 85% | đạt trên dev |
| `sai_o` (177 câu) | 2 | 0 | 0 · 0 · 0 | 0 · 0 · 0 | 0 | đạt trên dev |
| Câu phải từ chối mà ra bảng sửa (9 câu) | 1 | 0 | 0 · 0 · 0 | 0 · 0 · 0 | 0 | đạt trên dev |
| Tên **không** có lời dẫn bị lọt (10 câu) | 4 | 4 | 4 · 4 · 4 | 4 · 4 · 4 | chỉ báo số | giới hạn đã biết |

### 2.4. So ba bản lời dặn

Bộ câu: `cau_sua.yaml`, bộ dev. Số câu: 280. Người viết: AI. Model: chỉ gpt-4o-mini, 3 lượt. Ngày đo: 24/12/2026. Quy tắc chọn đặt trước: `sai_o` phải bằng 0 ở cả ba lượt, rồi mới xét `hieu_dung`.

| Số đo | v1 | v2 | v3 | Ngưỡng |
|---|---|---|---|---|
| `sai_o` (177 câu) | 2 · 1 · 0, loại | **0 · 0 · 0, chọn** | 1 · 1 · 0, loại | 0 |
| `hieu_dung` (152 câu) | 50,7 · 48,0 · 48,7% | 52,0 · 55,3 · 53,9% | 42,8 · 44,7 · 48,7% | ≥ 85%, **cả ba chưa đạt** |

v2 đo lại với ít câu cùng lúc hơn: `sai_o` 0 · 0 · 0, `hieu_dung` 57,2 · 53,9 · 56,6%. Chế độ này bỏ hết phần code hiểu được, không phải cách chạy thật. Tổng tiền 0,417 USD.

### 2.5. Ảnh hưởng tới chat thường khi thẻ đang mở

Bộ câu: 39 câu chat của bộ sửa và 60 câu chat thường của bộ nhận diện, đều là dev. Số câu: 99. Người viết: bộ sửa do AI; bộ nhận diện như mục 1.4. Model: gpt-4o-mini. Ngày đo: 24/12/2026. Không đặt ngưỡng.

| Số đo | Kết quả |
|---|---|
| Câu chat của bộ sửa phải qua mô hình | 0/39 |
| Câu chat thường của bộ nhận diện phải qua mô hình | 16/60 (26,7%) |
| Gộp | 16/99 (16,2%) |
| Chậm thêm mỗi câu phải qua | trung vị 1,9 giây, 95% 2,7 giây (bị cắt ở đó) |

Thời gian đo từ máy phát triển, trên các câu của bộ sửa.

## 3. Rà soát lại văn bản vừa soạn

Yêu cầu: bản đúng không bị báo "trái luật"; bản cố ý sai phải bị bắt. Kế hoạch là ít nhất 10 bộ giá trị mỗi loại; mới dựng 8 biến thể mỗi loại, nên **chưa đủ theo kế hoạch**.
Cổng "không thiếu mục mức cao" không có trong các file kết quả này nên không kết luận ở đây.

Bộ câu: biến thể hợp đồng vay (`bt`) và giấy xác nhận nợ (`no`) với giá trị giả, dựng bằng chính code của trình duyệt. Số bản: ở từng dòng. Người viết: AI. Ngày đo: 23/12/2026.

| Lần đo | Model | Kho luật | Bản đúng bị báo "trái luật" | Bản cố ý sai bị bắt | Tiền | |
|---|---|---|---|---|---|---|
| Vay | gpt-4o-mini | HTML Pháp Điển trong repo | 0/24 lượt (8 bản × 3) | 2/2 | 0,18 USD | đạt |
| Vay, lần đầu | gpt-4o-mini và gpt-4.1 | production | **1/12 lượt** | 2/2 | 0,26 USD | **chưa đạt** |
| Vay | gpt-4.1 | production | 0/8 | 1/1 | 0,42 USD | đạt |
| Xác nhận nợ | gpt-4.1 | production | **1/6**; 2 bản chưa rà soát vì chạm trần tiền | 1/1 | 0,48 USD | **chưa đạt** |
| Cả hai, sau khi thêm quy tắc lãi chậm trả | gpt-4.1 | production | 0/5; các bản còn lại chưa đo lại vì gần chạm trần | 3/3 | 0,45 USD | đạt phần đã đo |

Bản bị báo ở dòng xác nhận nợ (`no4`) là câu lãi chậm trả, bị cho là tính lãi chồng lãi. Sau khi thêm quy tắc, bản này không còn bị báo. Production rà soát bằng gpt-4.1, nên hai dòng có gpt-4o-mini chỉ để tham khảo.

### 3.1. Sửa báo nhầm "trái luật" ở quy định cho phép thoả thuận khác

Bộ câu: một hợp đồng đặt cọc giả, bốn bản cố ý sai, hai bản đúng. Số bản: 7, tổng 9 lượt. Người viết: AI. Model: gpt-4.1, kho luật HTML trong repo, có tìm web. Ngày đo: 25/12/2026. Tiền: 0,496 USD. Tiêu chí đặt trước khi đo.

| Tiêu chí | Kết quả | |
|---|---|---|
| Hợp đồng cọc: không báo "trái luật" | 0/3 lượt bị báo (trước khi sửa: 1/1, lượt thử ở mục 4) | đạt |
| Hợp đồng cọc: vẫn nêu bất lợi cho bên đặt cọc | 3/3 lượt | đạt |
| Bản cố ý sai vẫn bị bắt đúng câu | 4/4 | đạt |
| Bản vay đúng và bản xác nhận nợ đúng: không báo "trái luật" | 0/2 bị báo | đạt |

- Ngoài tiêu chí: một bản cố ý sai (`no2_qh200`) còn bị báo nhầm thêm một câu đúng luật về lãi trên tiền lãi chậm trả. Chưa sửa.
- Cả 3 lượt cọc do quy tắc đọc câu xử lý. Chốt chung cho các điều luật khác mới kiểm bằng test không gọi mô hình; trong lần đo này không phát hiện nào ở kết quả cuối do chốt hạ mức. Sau lần đo, chốt được thu hẹp: không áp dụng cho điều khoản về lãi (chi tiết ở `05-eval.md`); chưa đo lại bằng mô hình.
- Chưa đo với kho luật production.

## 4. Thử tay nút [Tôi có bản sẵn, rà soát giúp]

Bộ câu: một hợp đồng đặt cọc giả, file Word. Số bản: 1, một lượt. Người viết: AI. Model: gpt-4.1. Ngày: 24/12/2026. Đây là thử chức năng trên máy phát triển, kho luật HTML trong repo, tắt tìm web; không phải số đo chất lượng.

| Việc | Kết quả | |
|---|---|---|
| Bấm nút, chọn tệp, nhận diện loại, chọn bên, ra kết quả | Chạy hết, rà soát 25 giây, 0,0285 USD | đạt |
| Chọn tệp xong, chưa bấm gửi | Không request rà soát hay chat nào rời trình duyệt | đạt |
| Nhận định về Điều 4 (bên nhận cọc đổi ý chỉ trả lại cọc) | Báo "dấu hiệu trái luật" | **sai mức** |

Khoản 2 Điều 328 Bộ luật Dân sự 2015 có câu "trừ trường hợp có thoả thuận khác", nên đúng ra chỉ là bất lợi cho bên đặt cọc. Quy tắc của bộ rà soát (`services/contract_review/rules/dan_su.yaml`) cũng ghi như vậy nhưng
không chặn được câu này. Lỗi thuộc bộ rà soát, không thuộc nút; đã sửa ngày 25/12/2026, số đo ở mục 3.1.

## 5. Chưa đo

- Câu của người dùng thật, và buổi dùng thử 5–8 người (`05-eval.md` mục 5).
- Nhận diện đủ hai tầng trên holdout.
- Sửa bằng lời trên một holdout mới; cả hai holdout đều đã dùng.
- Rà soát đủ 10 bản mỗi loại bằng gpt-4.1 với kho luật production.
- Thời gian chờ mô hình đo từ máy chủ production.
