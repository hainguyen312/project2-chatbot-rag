# 06. Tầng danh mục (checklist): thiếu và yếu

Làm theo mẫu tầng 2 của P-030 (`src/legal/checklist.py`, `src/services/checklist.py`, `src/models/checklist.py`,
`prompts/checklist_review.md` trên nhánh `develop` của repo P-030). Muốn xem chi tiết thì đọc code đó; file này chỉ
chép lại cách làm và những gì phải đổi cho chatbot.

## 1. Vì sao lấy P-030 làm mẫu, và số đo thật

Tầng 2 của P-030 ban đầu chỉ có một danh sách mục và prompt bảo LLM "tìm điều khoản thiếu hoặc yếu". Kết quả: LLM
báo rất nhiều, phần lớn sai. Số đo eval `replay` của P-030 (`eval/results/baseline/README.md` trên `develop`, đối chiếu
21/12/2026):

| Thời điểm | Precision / recall tầng 2 | TP / FP / FN | Thay đổi |
|---|---|---|---|
| Prompt cũ (20 case) | 0.31 / 0.80 | | Prompt tự do, LLM tự quyết "thiếu" hay "yếu" |
| Sau thiết kế lại prompt + verifier, 25/11 (20 case) | 0.34 / 1.00 | 15 / 29 / 0 | Tách thiếu/yếu, yếu tố bằng regex, LLM phải nêu yếu tố thiếu, code kiểm lại. README P-030 ghi "chưa đạt mục tiêu" |
| Sau #121 (21 case) | 0.31 / 1.00 | 15 / 33 / 0 | Thêm case; agent như trên |
| Sau #286 (23 case) | 0.48 / 1.00 | 23 / 25 / 0 | **Chỉ sửa nhãn** (bổ sung nhãn "thiếu" mà nhãn cũ bỏ sót). Agent không đổi |
| Sau #138, PR #357, 10/12 (24 case) | **0.97 / 0.97** | 38 / 1 / 1 | Mức yếu tố theo vai trò + gắn nhãn lại theo phiếu tiêu chí do pháp chế chốt. **Không đổi prompt** |

Đọc số cho đúng:
- Thiết kế lại prompt + verifier (tách thiếu/yếu, regex, LLM phải nêu yếu tố) chủ yếu tăng **recall** (0.80 → 1.00);
  precision gần như đứng yên (0.31 → 0.34). Vẫn cần làm, vì nó là khung để hai bước sau có tác dụng.
- Từ 0.31 lên 0.48 là nhờ sửa nhãn, không phải nhờ agent.
- Lên 0.97 có hai phần, đều không đổi prompt. Riêng việc chỉ báo yếu tố **bắt buộc với vai trò** đã giảm báo nhầm từ
  25 xuống 9 (đo trên nhãn cũ). Phần còn lại đến từ việc gắn nhãn lại theo phiếu tiêu chí mà người làm pháp chế đã chốt.
- Vậy precision đến từ **mức yếu tố theo vai trò** và **nhãn được chốt**, không từ prompt. Chatbot không nên kỳ vọng
  con số 0.97 nếu chưa có hai thứ đó.
- P-030 có người làm pháp chế chốt mức từng yếu tố. **Chatbot không có người đó**: mức trong file YAML là đề xuất,
  chủ repo phải chốt (nếu được thì nhờ người có chuyên môn xem), và mọi số đo phải ghi rõ đo trên nhãn nào.

## 2. Ý tưởng chính (giữ nguyên từ P-030)

1. **Danh mục là dữ liệu, không phải prompt.** Mỗi mục có tên, lý do, regex tên Điều, danh sách "yếu tố cần có" (mỗi
   yếu tố có tên và regex), mức của từng yếu tố theo vai trò, căn cứ được phép.
2. **Tách hai loại phát hiện**:
   - `thieu`: hợp đồng không có điều khoản nào cho mục đó. Không có câu trích.
   - `yeu`: có điều khoản nhưng thiếu ít nhất một yếu tố **bắt buộc**. Phải có câu trích nguyên văn, và phải nêu yếu
     tố nào thiếu.
3. **LLM đề xuất, code quyết.** LLM chỉ trả mã mục, loại, câu trích, tên yếu tố thiếu. Code tự định vị câu trích,
   chạy regex yếu tố trên Điều chứa câu trích, rồi giữ hoặc loại.
4. **"Không chỉ ra được yếu tố nào thiếu thì không báo."** Không báo vì "nên chặt hơn", "chưa rõ", "bất lợi". Điều
   khoản bất lợi thuộc tầng bất lợi (bước 7), không thuộc tầng này.
5. **Mức yếu tố theo vai trò của người dùng.** Cùng một điều khoản, thiếu "thời hạn thanh toán" là bất lợi cho bên
   nhận tiền, không phải cho bên trả tiền. Chỉ yếu tố `bat_buoc` với vai trò người dùng đã chọn mới làm căn cứ cho
   phát hiện `yeu`. Vai trò chỉ dùng ở verifier, **prompt không đổi theo vai trò**: nhờ vậy bản ghi replay dùng lại
   được khi chỉnh mức.
6. **Mức độ do code đặt** (từ YAML), không lấy mức LLM đề xuất.
7. **Không chắc thì đánh dấu "cần xem lại", không im lặng loại.** Có những trường hợp regex không đủ để kết luận
   (câu trích lặp nhiều chỗ, dẫn chiếu phụ lục, LLM nêu thiếu một yếu tố mà Điều đã có). Khi đó giữ phát hiện nhưng
   gắn `xem_lai` kèm lý do do code soạn.

## 3. Dữ liệu: `services/contract_review/checklists/<loai>.yaml`

Một file một loại hợp đồng, cộng `chung.yaml` cho các mục áp cho mọi loại. Hợp đồng loại `khac` (`03-thiet-ke.md`
mục 12) chỉ chạy các mục trong `chung.yaml` có `ap_dung` chứa `tat_ca`; với loại này vai trò lấy theo cách hợp đồng gọi
các bên, nên mục nào không có `muc` cho vai trò đó thì chỉ báo "thiếu" (không báo "yếu", vì không biết yếu tố nào là
nghĩa vụ của ai) và để mức thấp. Loader kiểm schema bằng Pydantic khi khởi
động; sai schema thì không chạy tầng này và ghi cảnh báo.

```yaml
# checklists/chung.yaml
- id: CL_THANH_TOAN
  ten: "Thanh toán"
  ly_do: "Cần ghi rõ số tiền, hạn trả, cách trả và hậu quả khi chậm trả để tránh tranh chấp về nghĩa vụ trả tiền."
  ap_dung: [thue_nha, mua_ban, dich_vu]       # loại HĐ áp mục này; `tat_ca` = mọi loại, kể cả `khac`
  bao_thieu: [thue_nha, mua_ban, dich_vu]     # loại được báo "thiếu hẳn"; loại khác chỉ báo "yếu". [] = chỉ báo "yếu"
  tieu_de: 'thanh toán|giá (?:thuê|bán|dịch vụ)'   # regex tên Điều (so với dòng "Điều N. <tên>")
  yeu_to:
    - ten: "số tiền"
      regex: '\d{1,3}(?:[.,]\d{3})+ ?(?:đồng|vnđ|vnd)'   # số tiền không bị che (03 mục 5)
      muc: {ben_thue: bat_buoc, ben_cho_thue: bat_buoc}
    - ten: "hạn thanh toán"
      regex: 'trước ngày \d+|ngày \d+ (?:hằng|hàng) tháng|trong (?:vòng )?\d+ ngày'
      muc: {ben_thue: khuyen_nghi, ben_cho_thue: bat_buoc}
    - ten: "phương thức thanh toán"
      regex: 'tiền mặt|chuyển khoản|tài khoản'
      muc: {ben_thue: khuyen_nghi, ben_cho_thue: khuyen_nghi}
    - ten: "hậu quả chậm thanh toán"
      regex: 'chậm (?:thanh toán|trả)|lãi chậm'
      muc: {ben_thue: toi_thieu_nghia_vu, ben_cho_thue: bat_buoc}
  ghi_de:                                     # yếu tố/tiêu đề riêng theo loại (vd lao động: "lương" thay "thanh toán")
    - loai: lao_dong
      tieu_de: 'tiền lương|lương'
      yeu_to: [...]
  muc_do_thieu: trung_binh
  muc_do_yeu: thap
  can_cu: []                                  # mapc đã xác minh trong kho; rỗng = dẫn chiếu mục danh mục, không gắn điều luật
  nguon: "thực tiễn, không bắt buộc"           # hoặc "BLDS 2015 Điều 398 k2 (đã đối chiếu kho)"
  # tuỳ chọn, cùng nghĩa với P-030:
  tim_toan_van: false            # yếu tố rải nhiều Điều (thời hạn, nghiệm thu): tìm trên toàn hợp đồng
  tieu_de_khong_lien_quan: ''    # với tim_toan_van: bỏ các Điều có tên khớp mẫu này khi tìm yếu tố
  cung_tim_o_tieu_de: ''         # yếu tố còn được tìm ở các Điều có tên khớp mẫu này
  trich_phai_dung_dieu: false    # "yếu" chỉ nhận khi Điều chứa câu trích có tên khớp tieu_de
  kiem_phu_luc: false            # câu trích dẫn chiếu phụ lục → giữ, gắn xem_lai
  bao_khi_thieu_ca: []           # thiếu CẢ các yếu tố này → vẫn báo "yếu", gắn xem_lai, dù từng yếu tố chỉ khuyến nghị
  bat_buoc_khi_mot_chieu: []     # đối tác được đơn phương chấm dứt mà người dùng không → các yếu tố này thành bắt buộc
  co: ''                         # tên cờ; mục sau cờ hỏi bằng lời gọi LLM riêng (mục 5)
```

Mức yếu tố (giống P-030):

| Mức | Nghĩa |
|---|---|
| `bat_buoc` | Thiếu thì báo "yếu" |
| `khuyen_nghi` | Không báo; chỉ dùng cho `bao_khi_thieu_ca` |
| `toi_thieu_nghia_vu` | Yếu tố này là nghĩa vụ của chính người dùng; thiếu thì có lợi cho họ, không báo |
| `bo` | Không xét |

Vai trò `trung_lap` ("Tôi chưa ký / xem giúp người khác") hoặc vai trò không có trong `muc` → mọi yếu tố coi là
`bat_buoc` (quy tắc của P-030 khi chưa rõ vai trò).

Regex: không phân biệt hoa thường; dấu cách trong regex khớp mọi khoảng trắng kể cả xuống dòng (PDF ngắt dòng giữa
câu). Regex chạy trên **văn bản đã che** (cùng văn bản LLM thấy). Nhãn che giữ số tiền, %, ngày (`03-thiet-ke.md` mục
5), nên regex số vẫn chạy; nếu sau này che cả số tiền thì regex phải nhận nhãn che tương ứng.

### Danh sách mục đề xuất cho đợt đầu

**Đề xuất, chưa chốt.** Chủ repo chốt tên mục, yếu tố và mức theo vai trò trước khi viết code. Cột "nguồn" là chỗ
cần đối chiếu: điều luật nào ghi "ứng viên" hoặc "phải xác minh" thì mở kho Pháp Điển đọc nội dung, không có trong kho thì ghi
`nguon: "thực tiễn, không bắt buộc"` và để `can_cu: []`.

| Loại | Mục | Yếu tố | Nguồn cần đối chiếu |
|---|---|---|---|
| chung (`tat_ca`) | Giải quyết tranh chấp | cách giải quyết (thương lượng, hoà giải, toà án, trọng tài) | BLDS 2015 Điều 398 k2 điểm g (đã đối chiếu kho, là nội dung **có thể** có → `bao_thieu` mức thấp) |
| chung (`tat_ca`) | Chấm dứt hợp đồng | trường hợp chấm dứt; báo trước bao lâu; xử lý tiền/tài sản khi chấm dứt; `bat_buoc_khi_mot_chieu` | thực tiễn |
| chung | Thanh toán (lao động: lương) | xem ví dụ trên | thực tiễn; lao động: BLLĐ 2019 Điều 21 k1 điểm đ (đã đối chiếu kho) |
| chung | Phạt vi phạm | mức phạt; cơ sở tính; trường hợp áp dụng. **Chỉ báo "yếu"**, không áp cho lao động | thực tiễn |
| thue_nha | Tiền cọc | số tiền; điều kiện trả lại; thời hạn trả lại; trường hợp bị khấu trừ | BLDS 2015 Điều 328 (đã đối chiếu kho k1, k2) |
| thue_nha | Thời hạn thuê | thời hạn; gia hạn; điều chỉnh giá thuê | thực tiễn; ứng viên BLDS 2015 Điều 473 "Giá thuê", 474 "Thời hạn thuê" (tên Điều đã thấy trong kho, nội dung phải đọc) |
| thue_nha | Sửa chữa, bàn giao | bên chịu sửa chữa; tình trạng khi giao và khi trả | ứng viên BLDS 2015 Điều 476 "Giao tài sản thuê", 477 "Nghĩa vụ bảo đảm giá trị sử dụng của tài sản thuê", 479 "Nghĩa vụ bảo quản tài sản thuê", 482 "Trả lại tài sản thuê" (tên đã thấy trong kho, nội dung phải đọc). Luật Nhà ở chưa có trong kho |
| lao_dong | Nội dung bắt buộc của HĐLĐ | thông tin hai bên (điểm a, b; trên bản đã che regex nhận nhãn `[CA_NHAN_n]`, `[DOANH_NGHIEP_n]`, `[CCCD_n]`); công việc, địa điểm (c); thời hạn (d); lương, hình thức và kỳ hạn trả (đ); nâng bậc, nâng lương (e); thời giờ làm việc, nghỉ (g); bảo hộ lao động (h); bảo hiểm (i); đào tạo (k) | BLLĐ 2019 Điều 21 k1 (đã đối chiếu kho 21/12/2026: "**phải có** những nội dung chủ yếu", điểm a–k) → báo "thiếu" mức cao hơn mục `chung`. Khoản 3 có ngoại lệ cho nông, lâm, ngư, diêm nghiệp. Thêm `("45/2019/QH14", 21)` vào danh sách đã xác minh của test |
| mua_ban | Đối tượng | tên tài sản/hàng; số lượng; chất lượng hoặc tình trạng | ứng viên BLDS 2015 Điều 431 "Đối tượng của hợp đồng mua bán", 432 "Chất lượng của tài sản mua bán" (tên đã thấy trong kho, nội dung phải đọc) |
| mua_ban | Giao nhận | thời hạn; địa điểm; giấy tờ kèm theo | ứng viên BLDS 2015 Điều 434 "Thời hạn thực hiện hợp đồng mua bán", 435 "Địa điểm giao tài sản", 436 "Phương thức giao tài sản" (tên đã thấy trong kho, nội dung phải đọc) |
| mua_ban | Bảo hành | thời hạn; cách xử lý lỗi | thực tiễn; ứng viên BLDS 2015 Điều 446 "Nghĩa vụ bảo hành", 447 "Quyền yêu cầu bảo hành", 448 "Sửa chữa vật trong thời hạn bảo hành" (tên đã thấy trong kho, nội dung phải đọc) |
| vay | Khoản vay và trả nợ | số tiền; thời hạn trả; cách trả; trả trước hạn | ứng viên BLDS 2015 Điều 466 "Nghĩa vụ trả nợ của bên vay", 469 "Thực hiện hợp đồng vay không kỳ hạn", 470 "Thực hiện hợp đồng vay có kỳ hạn" (tên đã thấy trong kho, nội dung phải đọc) |
| vay | Lãi | có lãi hay không; mức lãi; lãi chậm trả (ngưỡng do tầng luật kiểm, mục này chỉ xét có ghi hay không) | BLDS 2015 Điều 468, 357 (đã đối chiếu kho) |
| dat_coc | Mục đích và hậu quả cọc | cọc để bảo đảm việc gì; thời hạn giao kết; bên đặt cọc từ chối; bên nhận cọc từ chối | BLDS 2015 Điều 328 (đã đối chiếu kho: k1 mục đích bảo đảm giao kết hoặc thực hiện hợp đồng; k2 hậu quả) |
| dich_vu | Đối tượng, phạm vi dịch vụ | mô tả công việc; phạm vi; kết quả hoặc tiêu chuẩn; thời hạn hoàn thành | thực tiễn (P-030 có mục tương tự) |

Nhiều Điều BLDS ở trên là quy tắc áp dụng khi các bên không thoả thuận, nên hợp đồng "thiếu" mục đó thường không trái
luật: để `muc_do_thieu: thap`, nguồn ghi "BLDS có quy định áp dụng khi các bên không thoả thuận". Cột ứng viên chỉ là chỗ
bắt đầu đọc, chưa phải căn cứ: chỉ ghi vào `can_cu` sau khi đã đọc nội dung trong kho.

Bài học của P-030 về độ lớn danh mục: bắt đầu ít mục (P-030 chạy 5–6 mục chung rồi mới thêm 2 mục dịch vụ sau cờ). Mỗi
mục thêm vào phải có nhãn eval trước khi bật.

### Danh mục đã chốt (bước 6a)

Bản chốt để gắn nhãn: `evaluation/review_cases/danh_muc.yaml` (19 mục). Không có người làm pháp chế; Claude chốt theo
bảng đề xuất trên, đọc nguyên văn từng điều nguồn trong kho (`tests/data/phapdien_checklist_articles.json`, 22/12/2026),
chủ repo duyệt lại mức theo vai trò. Khác với bảng đề xuất:

- **Bỏ khỏi đợt này** (lý do ghi đầu file YAML): sửa chữa, bàn giao nhà thuê (BLDS 476, 477, 479, 482 đã có quy tắc khi
  hợp đồng không ghi); bảo hành mua bán (Điều 446 chỉ buộc khi có thoả thuận hoặc luật quy định); lãi vay (tầng luật
  kiểm ngưỡng); phạt vi phạm (không case nào để đo).
- **Lao động tách thành 8 mục** theo điểm c, d, đ, e, g, h, i, k khoản 1 Điều 21 BLLĐ ("phải có"), mỗi điểm một mã, để
  một nhãn "thiếu" chỉ đúng một nội dung. Điểm a, b (thông tin các bên) không đưa vào: nằm ở phần đầu, bị che PII.
- **Giải quyết tranh chấp** không báo thiếu cho lao động (Điều 21 khoản 1 không liệt kê).
- **Chấm dứt** chỉ áp cho thuê nhà và dịch vụ (hợp đồng kéo dài). "Xử lý tiền khi chấm dứt" để khuyến nghị: gắn nhãn
  thử thấy không kết luận nhất quán được.
- **Hậu quả chậm thanh toán** để khuyến nghị cho bên nhận tiền: BLDS Điều 357 đã cho đòi lãi chậm trả khi hợp đồng
  không ghi.
- **Tiền cọc thuê nhà** chỉ báo "yếu" (không đặt cọc không phải là thiếu); "thời hạn trả lại cọc" phải là mốc cụ thể,
  "khi hết hạn hợp đồng" chưa đủ.

Mốc đo trên nhãn mới (phát lại bản ghi, không gọi LLM; chấm mềm theo từ khoá vì v1/v2 hiện tại chỉ có `thieu_sot` chữ
tự do), 24 case gốc × 3 lượt, 19 nhãn bắt buộc (57 lượt-nhãn):

| Bản | Recall | Precision (từ khoá) | Thiếu: recall | Yếu: recall | Báo trên bản sạch không khớp nhãn |
|---|---|---|---|---|---|
| v1, mọi cờ tắt (`v1_gpt-4o-mini_20261221`) | 0.105 | 0.188 (6/32) | 0.133 | 0.0 | 3 |
| v2 hiện tại, đủ cờ tới bước 5b (`v2_coc_gpt-4o-mini_20261222`) | 0.105 | 0.125 (6/48) | 0.133 | 0.0 | 5 |

- Lao động: 36 lượt-nhãn (nâng lương, bảo hộ, đào tạo), hệ thống không bắt được lần nào.
- Phần bắt được chỉ là "không có điều khoản giải quyết tranh chấp" (thue_nha_01, mua_ban_02).
- Phần còn lại hệ thống báo là các mục ngoài danh mục (hình thức công chứng, bảo trì, sở hữu trí tuệ…).
- F1 tầng luật + bất lợi không đổi khi thêm nhãn (v2: 0.918).

File kết quả: `evaluation/results/review_eval_gpt-4o-mini_step6a_{v1,v2}_replay.json`.

## 4. Prompt: `services/contract_review/prompts/checklist.md`

Chép cấu trúc `prompts/checklist_review.md` của P-030, đổi giọng cho người dùng phổ thông. Khối do code render:
- `{{checklist_items}}`: mỗi mục một khối `- <id>: <tên>`, dòng `yếu tố cần có: a; b; c`, dòng `căn cứ được phép: …`
  hoặc `(không có, để trống)`. Mục không được báo "thiếu" với loại này thêm dòng `chỉ báo kind = "yeu"`.
- `{{clause_ids}}`: danh sách id Điều + nhãn ngắn do parser sinh (nhãn lạ thay bằng "Điều", không đưa chữ tự do của
  hợp đồng vào khối tin cậy). LLM dùng để gợi ý chỗ chèn điều khoản thiếu.
- Hợp đồng bọc thẻ ngẫu nhiên (`03-thiet-ke.md` mục 8), chèn **một lần, sau cùng** (hợp đồng có thể chứa chuỗi giống
  placeholder).

Chỉ dẫn bắt buộc trong prompt (giữ ý của P-030):
- Chỉ dùng id có trong danh sách; xét lần lượt từng mục; mỗi mục báo tối đa một lần.
- `thieu`: không trích, bỏ trống quote/article/yeu_to_thieu. Không báo "thiếu" nếu hợp đồng đã có Điều cho mục đó,
  kể cả dưới tên khác.
- `yeu`: phải nêu `yeu_to_thieu`, chép đúng tên yếu tố trong danh sách.
- Không chỉ ra được yếu tố nào thiếu thì không báo. Không báo vì "có thể chặt hơn", "nên cụ thể hơn", "bất lợi",
  "chưa rõ".
- Câu trích: một đoạn liên tục, chép nguyên văn, trong một Điều, cỡ một câu hoặc một khoản; không rút gọn, không
  "..." hay "…", không ghép đoạn, không chép cả Điều.
- `article`: Điều chứa câu trích, ghi đúng như hợp đồng ("Điều 3"). Offset chỉ là ước lượng.
- Không sinh tên luật, nguyên văn luật, số điều, URL; căn cứ chỉ chọn trong "căn cứ được phép" của chính mục đó.

## 5. Schema và lời gọi

```python
class ChecklistCandidate(BaseModel):          # extra="forbid"
    checklist_item_id: str
    kind: Literal["thieu", "yeu"]
    severity: Literal["cao", "trung_binh", "thap"]   # bị code ghi đè bằng mức trong YAML nếu YAML có
    quote: str | None = None                  # bắt buộc với "yeu"
    article: str | None = None
    start: int | None = None; end: int | None = None  # chỉ là gợi ý
    yeu_to_thieu: list[str] = []
    goi_y_chen_sau: str | None = None         # chỉ với "thieu": id Điều trong {{clause_ids}}
    reason: str; suggested_rewrite: str
    can_cu: str | None = None                 # mapc, phải nằm trong căn cứ được phép của mục

class ChecklistResponse(BaseModel):
    findings: list[ChecklistCandidate] = Field(max_length=100)
```

- Structured output; sai schema → thử lại tối đa 1 lần (mục 8 của `03-thiet-ke.md`); vẫn sai → trạng thái tầng
  `loi_schema`, không trả nửa vời.
- Loại hợp đồng không có mục nào → `khong_ap_dung`: không gọi LLM, ghi vào "đã kiểm tra những gì".
- **Mục sau cờ hỏi bằng lời gọi riêng.** P-030 đo được: gộp mục mới vào cùng lời gọi làm LLM bỏ sót mục cũ. Prompt
  của các mục sẵn có phải giữ nguyên từng chữ khi bật cờ mới. Một nhóm lỗi thì cả tầng lỗi (không ghi là đã kiểm mục
  chưa có câu trả lời).

## 6. Verifier: `services/contract_review/checklist.py`

Hàm thuần `verify_checklist(response, masked_text, clauses, items, loai, vai_tro, ben_nguoi_dung, vung_viet_tay)`
trả `(chap_nhan, so_bi_loai, dem_theo_ly_do)`. Không gọi mạng, không ghi DB. Thứ tự xét mỗi ứng viên:

**Chung**
1. Mã mục không thuộc danh mục của loại này → loại (`ma_la`).
2. Ứng viên `yeu`, mục không còn yếu tố `bat_buoc` nào với vai trò (kể cả khi tính `bat_buoc_khi_mot_chieu`), và
   mục không có kiểm tra riêng bằng code → loại (`khong_bat_buoc_voi_vai_tro`).

**`thieu`**

3. LLM vẫn trích câu cho mục "thiếu" và câu đó định vị được trong hợp đồng → không thể là "thiếu": xét như "yếu"; đạt
   tiêu chí thì đổi thành "yếu" (`thieu_thanh_yeu`), không thì loại (`thieu_co_trich`).
4. Loại hợp đồng không thuộc `bao_thieu` → loại. Mục đã báo "thiếu" rồi → loại (trùng). Hợp đồng có Điều mang tên khớp
   `tieu_de` → loại (`co_dieu`).
5. `goi_y_chen_sau` chỉ giữ khi là id Điều có thật.

**`yeu`**

6. Định vị câu trích **bằng code** (hàm `find_quote` của P-030):
   - Có "..." hay "…" mà không khớp nguyên văn tuyệt đối → loại.
   - Ưu tiên khớp tuyệt đối; không có thì khớp bỏ qua khác biệt khoảng trắng.
   - Nhiều chỗ khớp: chỉ xét các chỗ trong Điều mà `article` chỉ ra, chọn chỗ gần offset gợi ý nhất. Không phân định
     được → lấy chỗ đầu, gắn `xem_lai` (`trich_lap`).
   - Không tìm thấy → loại (`trich_khong_co`). Khác với tầng luật: "yếu" mà không có câu trích thật thì không có bằng chứng.
7. Câu trích quá dài (> 1.000 ký tự, hoặc > 50% văn bản khi văn bản > 300 ký tự) → `qua_dai`. Vắt qua hai Điều →
   `vat_dieu`. Ít hơn 8 âm tiết có chữ (không tính dòng tên Điều, số, nhãn che) → `qua_ngan`.
8. `trich_phai_dung_dieu` mà Điều chứa câu trích không khớp `tieu_de` → loại.
9. Vùng tìm yếu tố = Điều chứa câu trích (hoặc toàn văn nếu `tim_toan_van`, trừ `tieu_de_khong_lien_quan`, cộng các
   Điều khớp `cung_tim_o_tieu_de`). Mọi yếu tố `bat_buoc` với vai trò đều có trong vùng → loại (`da_du_yeu_to`).
10. `yeu_to_thieu` rỗng → loại (`khong_neu_yeu_to`). Không yếu tố nào được nêu là `bat_buoc` → loại
    (`neu_yeu_to_khong_bat_buoc`). Mọi yếu tố bắt buộc được nêu đều có trong vùng → loại (`yeu_to_da_co`).
11. Còn ít nhất một yếu tố bắt buộc thiếu thật, nhưng LLM nêu thêm yếu tố mà Điều đã có → giữ, gắn `xem_lai`
    (`neu_sai_mot_phan`).
12. Kiểm tra riêng bằng code, giữ và gắn `xem_lai` kèm lý do do code soạn (không dùng lý do của LLM):
    - `kiem_phu_luc` và câu trích dẫn chiếu phụ lục: "Hợp đồng dẫn chiếu phụ lục; hệ thống không đọc được phụ lục."
    - `bao_khi_thieu_ca`: Điều thiếu cả nhóm yếu tố.
    - `bat_buoc_khi_mot_chieu`: đối tác có quyền đơn phương chấm dứt (kể cả câu bị động "được chấm dứt bởi Bên A"),
      người dùng không có, hoặc có nhưng chỉ khi có điều kiện. Câu có phủ định ngay trước ("không được chấm dứt") không
      tính. Chép logic `one_sided_against_company` / `lopsided_against_company` của P-030 và test của nó.

**Sau cùng (cả hai loại)**

13. `can_cu` ngoài căn cứ được phép của chính mục → bỏ căn cứ, gắn `xem_lai` (`can_cu_la`).
14. Mức độ lấy từ `muc_do_thieu` / `muc_do_yeu` trong YAML; YAML không ghi thì giữ mức LLM.
15. Chữ viết tay (`03-thiet-ke.md` mục 9): vùng tìm yếu tố chứa vùng viết tay `chua_xac_nhan` hoặc `bo_qua` → không
    được loại vì "đã đủ" và không được báo "yếu" như đã kiểm: giữ (nếu có) nhưng gắn `xem_lai` "Có chữ viết tay chưa
    xác nhận ở điều khoản này". Lý do: chữ `[không đọc được]` làm regex không thấy yếu tố, dễ thành báo nhầm.
16. Offset lưu là offset code tìm được, đổi sang văn bản gốc qua bản đồ của `pii.py`; câu trích hiển thị lấy từ văn
    bản gốc theo offset đó, không lấy chữ LLM chép.

`dem_theo_ly_do` (chỉ số đếm, không có nội dung hợp đồng) ghi vào thống kê lượt chạy và vào kết quả eval, để biết
verifier đang loại vì lý do gì.

## 7. Đầu ra trong result v2

Thêm vào khuôn phát hiện (`03-thiet-ke.md` mục 3):

```jsonc
{
  "tang": "danh_muc",
  "danh_gia": "thieu | yeu",
  "checklist_item_id": "CL_THANH_TOAN",
  "ten_muc": "Thanh toán", "ly_do_muc": "…",         // lấy từ YAML, không lấy từ LLM
  "yeu_to_thieu": ["hạn thanh toán"],                 // chỉ những yếu tố code xác nhận là thiếu
  "trich_dan": null, "start": null, "end": null,      // "thieu" không có câu trích
  "goi_y_chen_sau": "Điều 7",                         // chỉ "thieu"
  "xem_lai": null,                                    // hoặc lý do do code soạn
  "nguon_muc": "thực tiễn, không bắt buộc",           // hoặc điều luật đã đối chiếu kho
  "nguon": "llm"
}
```

- Giao diện: "Thiếu" và "Chưa đủ" tách nhóm; mục có `xem_lai` hiện nhãn "Nên tự kiểm tra lại" và lý do.
- `da_kiem_tra` liệt kê mọi mục đã xét (kể cả mục không có phát hiện) và các loại `khong_ap_dung`.
- Tầng danh mục không đi qua bước tra căn cứ (7): căn cứ lấy theo `can_cu` trong YAML (`03-thiet-ke.md` mục 11).
- Trùng Điều với phát hiện tầng luật cùng chủ đề → tầng luật thắng (mục 4). Trùng Điều với phát hiện tầng bất lợi →
  giữ cả hai, giao diện gom theo Điều.

## 8. Test

- Loader: mọi file YAML qua schema; mọi `id` duy nhất; mọi `ten` trong `muc` có trong `yeu_to`; mọi `mapc` trong
  `can_cu` có trong kho (test đọc danh sách đã đối chiếu, như `test_labels_only_cite_articles_verified_in_kho`).
- Regex: mỗi yếu tố có ít nhất một câu khớp và một câu không khớp, viết bằng câu thật trong hợp đồng mẫu, có ca xuống
  dòng giữa câu.
- Verifier: mỗi lý do loại ở mục 6 có ít nhất một test; ca đổi vai trò cùng văn bản cho kết quả khác; ca câu trích lặp;
  ca viết tay chưa xác nhận.
- Prompt: khối hợp đồng xuất hiện đúng một lần; hợp đồng chứa `{{checklist_items}}` không làm hỏng prompt; bật cờ mục
  mới không đổi chữ nào của prompt nhóm cũ (so hash).
- Tắt `DOC_REVIEW_CHECKLIST` → kết quả có `thieu_sot` tự do như hiện tại, `tests/test_doc_review.py` xanh không sửa.

## 9. Eval cho tầng này

Chi tiết ở `05-eval.md` (nhãn `thieu`/`yeu`, chỉ số, ngưỡng). Ba việc rút từ P-030:
- **Gắn nhãn trước, ở PR riêng.** Đọc lại từng hợp đồng theo danh mục đã chốt, gắn mọi chỗ thiếu/yếu. Nhãn thiếu làm
  precision thấp giả (P-030 0.31 → 0.48 chỉ do bổ sung nhãn). Đo lại bản hiện tại (`thieu_sot` tự do) trên nhãn mới
  để có mốc.
- **Ghi replay** output `ChecklistResponse` theo hash prompt. Phần lớn công sức chỉnh precision nằm ở verifier và mức
  yếu tố, không đổi prompt; có replay thì chạy lại không tốn tiền và không dao động theo LLM (P-030 #138 không gọi lại
  LLM lần nào).
- **Khi đổi nhãn và đổi code cùng đợt, báo hai bảng**: số trên nhãn cũ và trên nhãn mới, như P-030 đã làm, để biết
  phần nào do code.

## 10. Bản đã làm ở bước 6 (khác đề xuất ở mục 4–6)

Code: `services/contract_review/checklist.py`, dữ liệu `services/contract_review/checklists/*.yaml` (cùng mục, tên,
yếu tố, mức với `evaluation/review_cases/danh_muc.yaml`; test giữ hai nơi trùng nhau). Cờ `DOC_REVIEW_CHECKLIST`.

- **"Thiếu" do code chọn trước, LLM chỉ xác nhận.** Mục là ứng viên "thiếu" khi loại HĐ thuộc `bao_thieu`, không Điều
  nào có tên khớp `tieu_de`, và phần thân (từ Điều đầu tiên) không khớp regex `co_mat`. Code đã thấy nội dung thì mục
  không bao giờ bị báo "thiếu" (thay cho bước 3–4 mục 6). LLM trả lời từng ứng viên `co_noi_dung` true/false; true
  kèm câu trích định vị được → bỏ; true mà không chứng minh được, hoặc LLM bỏ qua ứng viên → vẫn báo, gắn `xem_lai`.
- **Hai phần trong một lời gọi**: phần A (xác nhận ứng viên thiếu), phần B (chưa đủ). Phần B chỉ liệt kê mục có yếu
  tố bắt buộc với bên người dùng mà regex kiểm được, và chỉ liệt kê các yếu tố đó. JSON đọc tay, mục sai dạng bị bỏ và
  đếm (`sai_dang`); JSON hỏng → tầng `loi`, giữ `thieu_sot` tự do kèm cảnh báo.
- **Căn cứ** lấy cả `can_cu` của mục trong YAML; LLM không chọn căn cứ (bỏ bước 13 mục 6).
- **Yếu tố không kiểm được bằng regex** (`regex: null`: tên hàng hoá, mô tả công việc) coi là luôn có: không nhận
  "yếu" chỉ vì thiếu chúng.
- **Offset** là offset trên bản đã che, như các tầng khác (`che_du_lieu.vi_tri_tren: ban_da_che`); trình duyệt thay nhãn.
- **Chưa làm**: `bao_khi_thieu_ca`, `bat_buoc_khi_mot_chieu`, `trich_phai_dung_dieu` (chưa mục nào cần); mục sau cờ
  riêng (`co`); vùng viết tay mới có tham số `vung_chua_xac_nhan`, chưa có nguồn (bước 4b).
- **Giao diện**: `thieu_sot` được thay bằng chuỗi do code soạn từ phát hiện ("Thiếu điều khoản về …", "… chưa đủ: chưa
  có …"); kết quả đầy đủ ở `result.danh_muc` (`trang_thai`, `phat_hien`, `da_kiem_tra`, `thong_ke`). Tách nhóm
  "Thiếu"/"Chưa đủ" trên giao diện làm sau.

### Bộ kiểm tra riêng cho phần "thiếu" bằng code

`evaluation/review_checklist_holdout/`: hợp đồng tự soạn, diễn đạt khác bộ case, chỉ dùng để đo regex `co_mat`/`tieu_de`.

| Bộ | Ứng viên đúng | Ứng viên thừa (LLM phải gạt) | Sót (không cứu được) |
|---|---|---|---|
| 24 case gốc (đã dùng để viết regex) | 15 | 0 | 0 |
| Bộ A, 7 HĐ (soạn trước, nhưng đã nhìn kết quả khi sửa regex) | 6 | 0 | 0 |
| Bộ B, 8 HĐ (chạy một lần, không sửa regex theo nó) | 8 | 1 | 1 |

Regex nguyên mẫu (viết trên 24 case) chạy trên bộ A lần đầu: 6 đúng, **15 thừa**, 0 sót — regex khớp bộ đã thấy không
nói gì về văn bản mới. Bộ B: thừa "ngừng hợp đồng" (chấm dứt), sót "Khiếu nại" (Điều tên "Khiếu nại" bị coi là có điều
khoản tranh chấp; nhãn này còn bàn được).
