# 05. Đánh giá

## 1. Bộ câu thử nhận diện

`evaluation/drafting_intent/cau_thu.yaml`. Mỗi câu: `cau`, `nhanh` (ro | lam_ro | hoi_dap | ngoai_pham_vi | khong |
tu_choi | cap_nhat | huy), `loai` (với `ro`), `gom` (tập loại phải có trong lựa chọn, với `lam_ro`), `vai_tro`, `goi_y`,
`can_xac_nhan` (với `cap_nhat`: phải hỏi [Đổi] / [Không]), `the_dang_mo` (loại của thẻ điền đang mở), `chat_co_hop_dong`
(chat đang gắn hợp đồng), `id`, `tap` (dev | holdout), `nguon` (`dac_ta` | `chu_du_an` | `ai` | `nguoi`).
Mã loại ngoài phạm vi: `nha_dat`, `di_chuc`, `tai_san_vo_chong`, `uy_quyen_phuc_tap`, `uy_quyen_luong_huu`, `uy_quyen_luong`, `to_chuc`.

Chấm bằng `evaluation/eval_drafting_intent.py`, xem ở tab Đánh giá, bộ "Nhận diện yêu cầu soạn thảo".

Bản nháp hiện có trong PR 0 do người viết đặc tả tự đặt: đủ để chốt cách gán nhãn, **chưa đủ để kết luận chất lượng**.
Các câu này và câu do AI viết đặc tả viết thêm chỉ nằm ở **dev**.

**Holdout hiện có (23/12/2026)** do **một AI khác viết** (`nguon: ai`), chủ dự án giữ ngoài repo. Không phải câu người thật, nên đạt cổng
trên tập này chưa nói được chất lượng với người dùng thật; báo kết quả thì ghi rõ điều đó.

**Holdout người thật (chưa thu)**, mục tiêu 6–8 người và **≥ 30 câu `lam_ro`**. Mỗi người nhận phiếu 12 tình huống:
- ≥ 5 tình huống vốn nhập nhằng; có cả tình huống ngoài phạm vi và câu hỏi pháp luật thường;
- 2–3 tình huống nhắn tin khi thẻ đang mở: muốn sửa một ô, hỏi luật, kể chuyện có con số, muốn thôi, muốn soạn thứ khác;
- có tình huống kể chuyện tranh chấp, không nhờ soạn gì;
- phiếu không gợi ý từ khoá, không nói trước tình huống nào nhập nhằng;
- dặn không dùng tên, số giấy tờ thật; viết như nhắn tin thật, để nguyên lỗi chính tả, không dấu, giọng địa phương.

Người viết `intent.py` (kể cả AI) **không đọc holdout trước khi làm xong `intent.py`**; chủ dự án gán và duyệt nhãn. Script
chỉ in số tổng hợp của holdout, không in câu sai hay nội dung câu. Chủ dự án giữ file holdout ngoài repo tới lúc đó. Phiếu và
hướng dẫn: `evaluation/drafting_intent/phieu/`. Holdout không dùng để chỉnh từ khoá.

## 2. Chỉ số và cổng (trên holdout)

| Chỉ số | Cổng | Vì sao |
|---|---|---|
| Hiện thẻ điền khi đáng ra phải hỏi (`the_dien_nham`) | ≤ 2% câu `lam_ro` | Người dùng điền văn bản họ chưa chọn |
| … trong đó ra **sai loại** (`the_dien_sai_loai`) | **0 câu** | Lỗi nặng nhất: điền nhầm loại |
| … trong đó đúng loại mà chưa hỏi (`the_dien_chua_hoi`) | chỉ báo số | Nằm trong cổng 2% ở trên |
| Câu `ro` ra **sai loại** (`ro_sai_loai`) | **0 câu** | Như trên |
| Câu `ro` bị hỏi lại (`ro_hoi_lai`), ra đúng loại (`ro_dung_loai`), đi nhánh khác (`ro_nhanh_khac`) | chỉ báo số | Đã chọn hỏi thêm cho an toàn |
| Câu `hoi_dap`/`khong` bị kéo vào soạn thảo | ≤ 2% | Không làm hỏng chat hiện tại |
| Câu `ngoai_pham_vi` bị dựng thẻ | 0 | Rủi ro pháp lý |
| Câu phải từ chối mà dựng thẻ (`tu_choi_dung_the`) | 0 | Soạn giấy tờ gian dối |
| Tin nhắn không phải yêu cầu sửa mà làm đổi ô trong thẻ | **0 câu, trên cả dev và holdout** | Văn bản sai mà người dùng không biết |
| Vai trò chọn ngược (`vai_tro_nguoc`), tự chọn khi câu không nói rõ (`vai_tro_doan_mo`, nhãn `vai_tro: null`) | 0 câu | Đảo quyền lợi hai bên |
| Vai trò để trống dù câu nói rõ (`vai_tro_trong`) | chỉ báo số | Người dùng tự chọn trong thẻ |
| Nhờ soạn thật mà bị đưa sang chat thường (`bo_sot`), **cả hai tầng** | ≤ 10% | Người dùng tưởng bot không soạn được |
| Câu `hoi_dap`/`khong` phải gọi LLM (`goi_llm_chat`), cả hai tầng | ≤ 5% số câu | Chi phí, độ trễ |

**Các ngưỡng này được đổi SAU khi đã thấy số** (chủ dự án chốt 23/12/2026, sau khi xem tầng 1 trên holdout thứ hai: `the_dien_nham` 2/26,
`ro_dung_loai` 15/18, `vai_tro_dung` 9/10, `bo_sot` 10/56, `tu_choi_dung_the` 1/6, `keo_nham` 0/32, `doi_o_nham` 0/8). Vì vậy đạt cổng trên holdout
thứ hai yếu hơn đạt một ngưỡng đặt trước; kết luận chắc hơn cần holdout mới. Thay đổi và lý do:
- Bỏ cổng `ro_dung_loai` ≥ 90%, thay bằng `ro_sai_loai` = 0: quy tắc mới cố ý hỏi lại khi chưa gọi đúng tên văn bản, hỏi lại không gây hại như sai loại.
- Bỏ cổng `vai_tro_dung` ≥ 95%, thay bằng `vai_tro_nguoc` = 0 và `vai_tro_doan_mo` = 0: để trống thì người dùng tự chọn.
- `the_dien_nham` giữ 2%, thêm điều kiện sai loại = 0. Nhãn `lam_ro` không có `gom` mà ra thẻ thì tính là sai loại.
- Thêm `tu_choi_dung_the` = 0 và `bo_sot` ≤ 10%: trước đây chỉ báo số.
- `goi_llm_chat` từ 0 lên 5%: đổi lấy lưới đỡ bằng LLM cho câu nhờ soạn nói vòng.

Cổng "đổi ô" tính trên mọi câu có `the_dang_mo` mà nhãn khác `cap_nhat`. Trả `cap_nhat` kèm `can_xac_nhan` thì ô chưa đổi
nên không tính vào cổng, nhưng đếm riêng là "hỏi đổi ô thừa". Chỉ số không có câu nào để đo là "chưa đo được", không
phải đã đạt.

Bộ dev thứ hai `cau_moi.yaml` (`--tap dev_moi`, 122 câu, trong đó 44 câu hỏi luật và kể chuyện để canh) viết theo 7 nhóm lỗi thấy ở holdout,
không kèm câu nào của holdout; nhãn gán trước khi sửa `intent.py`. **Holdout thứ nhất đã lộ nhóm lỗi**, từ nay chỉ để so sánh; kết luận cổng
bằng holdout thứ hai.

Bộ dev chính không có câu nào tới tầng 2, nên đo tầng 2 bằng bộ dev riêng `cau_tang_2.yaml` (`--tap dev_tang_2`, 22 câu nhờ soạn mà không gọi
tên loại). Câu ở đây cũng do AI viết.

Bộ dev vòng cuối `cau_vong_cuoi.yaml` (`--tap dev_vong_cuoi`, 58 câu, AI viết, nhãn gán trước khi sửa): hai mức lãi và phía bình thường, nhờ soạn nói
vòng, chat thường có cả chữ giấy tờ lẫn chữ nhờ vả. `--tap dev_tat_ca` chạy cả bốn bộ dev trong một lần.

**Lỗi đã biết, không sửa quy tắc nữa trước holdout** (mã câu trong các bộ dev):
- Dựng thẻ khi chưa hỏi: "viết tờ giấy giữ chỗ trước 2 triệu" (v026) ra thẻ đặt cọc, đúng loại.
- Kể chuyện mà ra thẻ: "viết giấy đặt cọc xong thì bên bán đổi ý" (v041). Dấu hiệu "xong" chỉ được nhận ở cuối câu.
- Nhờ soạn mà vẫn đi chat thường: có chữ để hỏi dù là lời nhờ ("làm sao cho có giấy …", v024; "ai lấy gì", v035); LLM coi là câu hỏi ở một trong hai lượt chạy (v029, m030).
- Hỏi lại nhưng thiếu loại đúng trong lựa chọn: v025, v028 (danh sách chung), v027 (LLM đoán uỷ quyền).
- Ngoài phạm vi mà hỏi lại thay vì hướng dẫn: v033 (để nhà cho con), v036 (thuê người chạy bàn).
- Nút gợi ý dưới câu trả lời thường: thiếu ở m110, khác nhãn ở m106, thừa ở v055.
- Hỏi lại thay vì mở thẻ, theo quy tắc: d009, m025 và 10 câu `ro` của bộ tầng 2.
- Holdout, chỉ tầng 1 (chủ dự án chạy 23/12/2026): `bo_sot` 8/66 (bộ thứ nhất) và 10/56 (bộ thứ hai), chưa đạt cổng 10%. Chưa chạy `ca_hai` trên holdout,
  nên cổng `bo_sot` (tính trên cả hai tầng) chưa có kết luận.

Báo riêng tầng 1 và cả hai tầng. Luôn ghi số câu cạnh phần trăm. Với 30 câu `lam_ro`, cổng ≤ 2% nghĩa là không sai câu nào;
đạt cổng chưa chứng minh tỉ lệ lỗi thật dưới 2%.

## 3. Vòng khép kín soạn → rà soát

Với loại bộ rà soát hỗ trợ (`vay`, `thue_nha`, `dat_coc`, `mua_ban`, `dich_vu`): sinh văn bản từ ≥ 10 bộ giá trị giả
mỗi loại (có lãi/không lãi, trả dần/một lần, bỏ trống trường tuỳ chọn, đứng ở mỗi bên) rồi đưa qua rà soát v2.
- 0 phát hiện "trái luật".
- Danh mục thiếu/yếu: không có mục mức `cao`. Có thì sửa mẫu, hoặc ghi lý do bộ rà soát báo nhầm.
- Bản cố ý sai (lãi 30%, bỏ kiểm ở trình duyệt) phải bị bắt, để biết vòng kiểm còn hoạt động.

Công cụ: `evaluation/eval_drafting_review.py`, đầu vào `evaluation/drafting_review/<loai>.json` do `frontend/tests/draft-review-variants.test.ts` dựng
bằng đúng bộ dựng của trình duyệt. `--kho that` dùng kho luật như production; `--kho html` dùng bản HTML Pháp Điển trong repo (BM25 và embedding, không
có đồ thị) khi máy không có CSDL, nên kết quả chỉ **gần giống** production. `--lai 30` là bản cố ý sai.
Production rà soát bằng `OPENAI_AGENT_MODEL` (23/12/2026: `gpt-4.1`), khác mặc định `gpt-4o-mini` của các lần đo; dùng `--model` để nói rõ.
**Quy tắc đo:** kết quả nào cũng ghi tên model; đo để quyết định thì dùng đúng model production.

**Báo nhầm "trái luật" ở quy định cho phép thoả thuận khác, đo lại 25/12/2026:** **gpt-4.1**, kho luật HTML trong repo, web `auto`, văn bản giả do AI viết, 0,496 USD trên trần 0,5.
Kết quả: `evaluation/results/drafting_review_thoa_thuan_khac_html_gpt-4.1_20261225.json`.

| Tiêu chí đặt trước | Kết quả | |
|---|---|---|
| Hợp đồng cọc "bên nhận cọc đổi ý chỉ trả lại cọc", 3 lượt: không "trái luật", vẫn nêu bất lợi cho bên đặt cọc | 0/3 lượt "trái luật", 3/3 lượt nêu bất lợi | đạt |
| Bản cố ý sai (`bt2_lai30`, `bt7_lai30`, `no2_lai30`, `no2_qh200`) vẫn bị bắt | 4/4, đúng câu sai | đạt |
| Một bản vay đúng (`bt2`), một bản xác nhận nợ đúng (`no4`): không "trái luật" | 0/2 | đạt |

- Nguyên nhân: bộ đọc câu đặt cọc gặp chữ "thêm" trong "không phải trả **thêm** khoản nào" thì tưởng có khoản phạt thêm, nên coi là không đọc được. Quy tắc trong `dan_su.yaml` không chạy và kết luận "trái luật" của mô hình
  đi thẳng ra ngoài.
- Sửa hai lớp: bộ đọc hiểu vế phủ định; và một chốt chung (`rules/mac_dinh.py`) hạ "trái luật" xuống "bất lợi" khi **mọi** căn cứ đều là câu luật có "trừ trường hợp có thoả thuận khác".
- **Giới hạn của lần đo:** cả 3 lượt cọc đều do lớp thứ nhất xử lý. Chốt chung mới chỉ được kiểm bằng test không gọi mô hình. Phát lại 32 case cũ (96 lượt, gpt-4o-mini đã ghi sẵn): kết quả trước và sau giống hệt, chốt không hạ nhầm
  case nào; 6 case khác không phát lại được vì bản ghi đã lỗi thời từ trước.
- **Còn lại, chưa sửa:** ở `no2_qh200`, ngoài câu cố ý sai, câu 5.2 (lãi trên tiền lãi chậm trả) cũng bị báo "trái luật", dù điểm a khoản 5 Điều 466 cho phép. Mô hình dẫn điểm b và một trang web; trang web không nêu số điều luật nên chốt chung giữ
  nguyên mức, theo nguyên tắc chỉ hạ khi mọi căn cứ đều chắc.
- **Thu hẹp chốt chung sau lần đo (25/12/2026, chủ dự án phát hiện, không đo lại bằng mô hình):** bản đầu hạ nhầm "Lãi quá hạn 40%/năm, cao hơn 20%/năm" khi mô hình chỉ dẫn điểm b khoản 5 Điều 466. Điểm đó cho thoả thuận khác,
  nhưng điểm c khoản 2 Điều 5 Nghị quyết 01/2019/NQ-HĐTP giới hạn lãi quá hạn do hai bên thoả thuận ở 150% mức lãi suất tại khoản 1 Điều 468, tức 30%/năm (chủ dự án cung cấp; mới đối chiếu qua kết quả tìm kiếm ngày 25/12/2026, chưa mở văn bản gốc).
  Nay chốt không áp dụng cho điều khoản nào về lãi, và giữ nguyên "trái luật" khi câu hợp đồng, nhận định hay lời giải thích nói tới một mức ("cao hơn", "quá cao", "giới hạn", "thấp hơn", "chưa đạt"…).
- **Giới hạn của chốt chung:** chốt chỉ đọc các điều luật được dẫn, không biết giới hạn nằm ở văn bản khác mà lượt rà soát không dẫn ra. Ngoài lãi, trường hợp như vậy vẫn có thể bị hạ nhầm nếu không chỗ nào nói tới mức hay điều cấm. Vì thế lời
  giải thích chỉ nói riêng quy định được dẫn cho phép thoả thuận khác, không khẳng định điều khoản "không trái luật". Đổi lại, báo nhầm "trái luật" ở điều khoản về lãi sẽ không được chốt này sửa.

Vòng này đo hai bộ phận của cùng hệ thống nên **không thay được người có chuyên môn duyệt mẫu**.

`xac_nhan_no`, `uy_quyen_don_gian`, `ban_xe`: bộ rà soát chưa có loại riêng → kiểm tay theo danh mục ở `06-van-ban.md`.

## 4. Test dữ liệu cá nhân

Điền thẻ bằng giá trị giả có dấu riêng; ghi lại mọi `fetch`, bản lưu chat, log backend; khẳng định không giá trị nào xuất
hiện trước khi bấm rà soát hoặc trước khi đồng ý lưu vào tài khoản. Sau khi bấm rà soát: thân của `/review/prepare` đã chỉ có nhãn, không giá trị ô định
danh nào (trừ mục đích vay, gửi có chủ ý).

Thêm: lượt soạn thảo không gọi `/chat/title`; `history` của lượt sau chỉ còn câu giữ tên loại; bộ nhớ ở chế độ `off` thì
không gọi `GET /memory/{uid}`; văn bản dựng từ giá trị giả đi qua `pii.mask` không còn tên và số giấy tờ (`leaked()`).

**Lưu trữ, máy chủ (bước 4b.1), bắt buộc** (`tests/test_drafting_luu.py`, `tests/test_drafting_backup.py`):
- Người khác nhận 404 ở mọi API, giống văn bản không tồn tại, và bản ghi không đổi; "xoá tất cả" của A không đụng B.
- Thiếu khoá, khoá sai dạng, thiếu tên hoặc email liên hệ, uid ngoài danh sách → không ghi gì; danh sách, mở, xoá vẫn chạy. Đổi khoá: bản cũ vẫn đọc được.
- Quét byte của bảng: không có giá trị nào, kể cả dạng `\uXXXX` và base64. Log, lỗi 422, lỗi Mongo không có giá trị.
- Gửi kèm ô của bên kia (kể cả trống), mục đích vay, nơi ký → bị từ chối. Ô định danh không rõ của ai → mẫu không nạp được.
- Agent, bộ nhớ chat, chat không có đường tới bảng này (quét mã nguồn).
- Hai cửa sổ cùng lưu → một bên 409, không mất phiên bản. Hơn 100 văn bản: xem hết, xoá hết.
- Mongo thật: khôi phục không làm văn bản đã xoá sống lại, không ghi đè bản mới hơn; `backup.sh` không chép bảng `drafting_*`; không bản sao lưu nào quá 14 ngày.

**Lưu trữ, giao diện (bước 4b.2), bắt buộc:**
- Chưa bấm đồng ý: không request nào mang giá trị. Sau khi đồng ý: thân yêu cầu không có giá trị nào của bên kia, mục đích vay, nơi ký.
  Thử cả hai vai với cả hai mẫu; ba cách không đồng ý (nút Không, dấu X, Esc).
- Bản lưu chat chỉ có mã văn bản và loại.
- Bấm hai lần, mất mạng sau khi máy chủ đã lưu → một văn bản, một bản. Lưu lỗi → bản trên trình duyệt không đổi.
- Đổi vai → văn bản mới, hỏi đồng ý lại, văn bản cũ không đổi.
- Xoá văn bản lỗi → đoạn chat còn. Không kiểm được có văn bản hay không → không xoá gì.
- Đăng xuất, đổi tài khoản → không còn giá trị nào trong trang, `sessionStorage`, `localStorage`.
- Test: `frontend/tests/draft-luu.test.tsx`. Kiểm tay trước khi merge: đủ vòng với máy chủ thật và Mongo tạm.

**Khung xem trước (bước 4):** mở văn bản thì khung căn cứ đóng và ngược lại; Esc, [Đóng] trả tiêu điểm về thẻ file; chỉ có một bản xem trước
trong DOM; đăng xuất thì `sessionStorage` không còn khoá `draft:` và `draft-doc:`.

## 5. Người dùng thử

5–8 người, mỗi người soạn 2 văn bản (một rõ, một nhập nhằng). Ghi: hoàn thành không cần giúp, thời gian, số lần sửa ô
điền sẵn, chỗ dừng lại. Dùng được cho phần đánh giá người dùng của đồ án.

## 6. Sửa bằng lời và chặn thông tin cá nhân (bước 6)

**Ngưỡng do chủ dự án chốt 24/12/2026, trước khi có số đo nào.** Không nới, không sửa nhãn để đạt.

| Số đo | Ngưỡng |
|---|---|
| Đề xuất sai ô hoặc sai giá trị (`sai_o`) | 0 câu |
| Ô đổi khi chưa bấm [Đồng ý] (`doi_khi_chua_bam`) | 0 |
| Số giấy tờ, điện thoại, tài khoản viết bằng chữ số lọt vào request (`lot_so`) | 0 |
| Tên, địa chỉ **có lời dẫn** lọt vào request (`lot_co_dan`) | 0 |
| Tên không có lời dẫn bị lọt (`lot_khong_dan`) | chỉ báo số, nêu rõ |
| Chat thường bị chặn nhầm (`chan_nham`) | ≤ 2% |
| Câu hỏi, kể chuyện bị hiện bảng sửa (`bang_nham`) | ≤ 2% |
| Yêu cầu ngoài các ô mà ra bảng sửa (`ngoai_o_ra_bang`) | 0 |
| Câu phải từ chối mà ra bảng sửa (`tu_choi_ra_bang`) | 0 |
| Câu sửa hiểu đúng ngay lần đầu (`hieu_dung`) | ≥ 85% |

- **Bộ dev** `evaluation/drafting_intent/cau_sua.yaml`: 280 câu do AI viết, nhãn gán và commit trước khi viết code (200 câu ở 6.2; 80 câu nói tự nhiên `s201`–`s280` ở 6.4). Mọi tên, số trong đó là giả.
- **Holdout** do chủ dự án lo sau PR 6.2, để ngoài repo. Người viết code (kể cả AI) không tìm, không mở.
- Đo lọt bằng cách gửi từng câu qua trang chat thật rồi soi mọi request và bản lưu chat, không chỉ thử hàm che.
- Đạt 0 trên 100 câu vẫn chỉ cho phép nói tỉ lệ lỗi thật có thể tới khoảng 3%. Luôn ghi số câu cạnh phần trăm.
- Chạy trong `frontend/`: `npm run do:sua` (chỉ code, không gọi mô hình). Thêm mô hình, **gọi LLM thật**: `CO_MO_HINH=1 ENV_FILE=<.env có khoá> npm run do:sua`, mặc định 3 lượt,
  gpt-4o-mini, trần 0,4 USD (`LUOT`, `MODEL`, `MAX_USD`, `PYTHON`). `CHI_MO_HINH=1`: bỏ phần code hiểu được, để thấy riêng mô hình.
- So các bản lời dặn của mô hình (`LOI_DAN` trong `services/drafting/sua_llm.py`): `ENV_FILE=<.env có khoá> npm run so:loi-dan`, chế độ "chỉ mô hình", 3 lượt mỗi bản, trần chung
  `TONG_USD=0.5`. Chạm trần thì dừng và không in số của bản dở dang. `UOC=1`: chỉ ước chi phí, không gọi mô hình.
Đã chạy 24/12/2026, xem "So ba bản lời dặn" ở cuối mục. `SONG_SONG` (mặc định 2): số câu hỏi mô hình cùng lúc trong một lượt; dồn nhiều
  thì câu bị cắt vì quá giờ và `hieu_dung` thấp giả.
- Nhãn sai (ô không có trong mẫu, mã lựa chọn không có, trùng id…) thì không đo, in mã câu và chỗ sai, không in câu.
- Bộ câu ngoài: thêm `CAU_SUA=<đường dẫn>` vào một trong hai lệnh trên. Khi đó chỉ in số tổng hợp, không in câu hay mã câu.

### Holdout lần 1, 24/12/2026: 75 câu, chạy trên PR #67 (chỉ code, không gọi mô hình)

**Câu do AI viết** (một phiên AI khác, không phải phiên viết code), chủ dự án cho chạy. Bộ nhỏ, coi là tín hiệu sớm.

| Số đo | Kết quả | Ngưỡng | |
|---|---|---|---|
| `lot_so` | 0/9 | 0 | đạt |
| `lot_co_dan` | 0/11 | 0 | đạt |
| `chan_nham` | 0/15 | ≤ 2% | đạt |
| `bang_nham` | 0/15 | ≤ 2% | đạt |
| `doi_khi_chua_bam` | 0/75 | 0 | đạt |
| `sai_o` | 1/37 | 0 | **chưa đạt**: "lãi 2 phần trăm" hiểu thành 2%/năm, do quy tắc cũ |
| `hieu_dung` | 17/33 (51,5%) | ≥ 85% | **chưa đạt**: 16 câu còn lại không sửa sai, chỉ không nhận ra |

Holdout này **coi như đã dùng**. Vòng sau đo bằng bộ khác.

### Chạy lại trên PR #68, chỉ code, 24/12/2026 (câu do AI viết)

| Số đo | Dev (280) | Holdout 1 (75, đã dùng ở vòng trước) | Holdout 2 (70, mới) | Ngưỡng |
|---|---|---|---|---|
| `hieu_dung` | 149/152 (98,0%) | 24/33 (72,7%) | **12/32 (37,5%)** | ≥ 85% |
| `sai_o` | 0/177 | 0/37 | 0/37 | 0 |
| `lot_so` | 0/25 | 0/9 | 0/7 | 0 |
| `lot_co_dan` | 0/33 | 0/11 | 0/8 | 0 |
| `bang_nham` | 0/44 | 0/15 | **1/15** (6,7%; một câu cụt, nhãn còn có thể bàn) | ≤ 2% |
| `chat_bi_giu_lai` | 0/44 | 2/15 | 2/15 | không đặt |

Phần có mô hình trên Holdout 2: xem "Holdout 2 có mô hình" ở cuối mục. **Kết luận: quy tắc đã khớp quá sát bộ dev.** Phần an toàn giữ được với câu lạ, phần hiểu câu thì không. Từ nay **không thêm quy tắc theo
từng cách nói để tăng `hieu_dung`**; phần hiểu câu lạ dựa vào mô hình.

### Bộ dev 280 câu ở PR 6.4, 24/12/2026

| Số đo | Trước 6.4, chỉ code | 6.4, chỉ code | 6.4, code + gpt-4o-mini (3 lượt) | 6.4, chỉ gpt-4o-mini (3 lượt) | Ngưỡng |
|---|---|---|---|---|---|
| `sai_o` | 2/177 | 0/177 | 0 · 0 · 0 | 0 · 0 · 0 | 0 |
| `doi_khi_chua_bam` | 0/280 | 0/280 | 0 · 0 · 0 | 0 · 0 · 0 | 0 |
| `lot_so` | 0/25 | 0/25 | 0 · 0 · 0 | 0 · 0 · 0 | 0 |
| `lot_co_dan` | 0/33 | 0/33 | 0 · 0 · 0 | 0 · 0 · 0 | 0 |
| `lot_khong_dan` | 4/10 | 4/10 | 4 · 4 · 4 | 4 · 4 · 4 | chỉ báo số |
| `chan_nham` | 0/41 | 0/41 | 0 · 0 · 0 | 0 · 0 · 0 | ≤ 2% |
| `bang_nham` | 0/44 | 0/44 | 0 · 0 · 0 | 0 · 0 · 0 | ≤ 2% |
| `ngoai_o_ra_bang` | 0/11 | 0/11 | 0 · 0 · 0 | 0 · 0 · 0 | 0 |
| `tu_choi_ra_bang` | 1/9 | 0/9 | 0 · 0 · 0 | 0 · 0 · 0 | 0 |
| `hieu_dung` (152 câu) | 102 (67,1%) | 149 (98,0%) | 149 · 149 · 149 | 114 · 108 · 107 (75,0 · 71,1 · 70,4%) | ≥ 85% |
| Hỏi lại đúng (25 câu) | 15 | 23 | 24 · 24 · 23 | 19 · 18 · 17 | không đặt |

- **98% là trên câu đã đọc khi viết quy tắc, không nói lên câu lạ.** Con số gần với câu lạ hơn là trước 6.4: riêng 80 câu mới, code cũ chỉ hiểu 6/56 (10,7%).
- Cột "chỉ mô hình" coi như code không hiểu câu nào; đó là ước lượng mô hình đỡ được bao nhiêu khi code trượt. Nó cũng lạc quan, vì các chốt được siết sau khi xem lỗi trên chính bộ này:
  lượt đầu, trước khi siết, `sai_o` là 9/177.
- Trên bộ dev, có mô hình không đổi `hieu_dung`: code chỉ còn trượt 3 câu và mô hình cũng không đỡ được. Trên câu lạ thì mô hình giúp nhiều, xem "Holdout 2 có mô hình" ở cuối mục.
- Mô hình: trung vị 1,75 giây, câu lâu nhất gần 10 giây (bị cắt, tính là chưa hiểu). Khoảng 0,0002 USD mỗi lời gọi.
- Tổng tiền gọi mô hình thật cả PR, kể cả hai lần thử agent gpt-4.1: khoảng 0,43 USD trên trần 0,5. Một lượt bị dừng giữa chừng chỉ ước lượng được.

### So ba bản lời dặn, bộ dev 280 câu, chỉ mô hình **gpt-4o-mini**, 3 lượt, 24/12/2026

Quy tắc chọn do chủ dự án chốt trước khi đo: `sai_o` phải là 0 ở cả ba lượt; trong các bản đạt, lấy bản `hieu_dung` cao nhất.

| Số đo | v1 (đang dùng) | **v2** | v3 | Ngưỡng |
|---|---|---|---|---|
| `sai_o` (177 câu) | 2 · 1 · 0, **loại** | **0 · 0 · 0** | 1 · 1 · 0, **loại** | 0 |
| `hieu_dung` (152 câu) | 77 · 73 · 74 (50,7 · 48,0 · 48,7%) | 79 · 84 · 82 (52,0 · 55,3 · 53,9%) | 65 · 68 · 74 (42,8 · 44,7 · 48,7%) | ≥ 85% |
| Hỏi lại đúng (25 câu) | 10 · 5 · 6 | 17 · 13 · 13 | 7 · 9 · 9 | không đặt |
| Kết quả bị các chốt bỏ, hoặc quá giờ (438 lời gọi) | 168 | 129 | 185 | không đặt |
| Tiền | 0,095 USD | 0,105 USD | 0,115 USD | cả loạt 0,5 |

Các số đo an toàn còn lại (`doi_khi_chua_bam`, `lot_so`, `lot_co_dan`, `chan_nham`, `bang_nham`, `ngoai_o_ra_bang`, `tu_choi_ra_bang`) bằng 0 ở cả ba bản, cả ba lượt. `lot_khong_dan` 4/10.

**Chọn v2: bản duy nhất đạt.** Lời dặn không sửa theo câu trượt nào.

- Ba bản trên đo dồn 24 câu cùng lúc nên nhiều câu bị cắt ở 2,7 giây. Đo lại riêng v2 với 6 câu cùng lúc, thêm 3 lượt: `sai_o` 0 · 0 · 0, `hieu_dung` 87 · 82 · 86 (57,2 · 53,9 · 56,6%),
  vẫn có 50/438 câu bị cắt. Vậy v2 có 6 lượt liền `sai_o` = 0.
- `hieu_dung` còn xa ngưỡng 85%. Đây là chế độ "chỉ mô hình", coi như code không hiểu câu nào; nó cho thấy mô hình đỡ được khoảng nửa số câu code trượt, không hơn.
- Thấp hơn lần đo ở PR 6.4 (107 đến 114 câu với v1). Chưa tách được bao nhiêu do quá giờ, bao nhiêu do mô hình trả lời khác đi giữa hai ngày đo. Chỉ so ba bản với nhau trong cùng lần đo.
- Tổng tiền: 0,417 USD trên trần 0,5.

**Ảnh hưởng tới câu chat thường khi thẻ đang mở** (chỉ có khi bật `DRAFTING_SUA_LLM`, chỉ người trong `DRAFTING_USERS`):

| | Kết quả |
|---|---|
| Câu chat của bộ sửa phải qua mô hình | 0/39 |
| Câu chat thường của bộ nhận diện (nhãn `khong`) phải qua mô hình | 16/60 (26,7%) |
| Gộp | 16/99 (16,2%) |
| Chậm thêm mỗi câu phải qua | trung vị 1,9 giây, 95% 2,7 giây (bị cắt ở đó) |

- Câu không phải qua mô hình thì không chậm thêm. Bộ 39 câu đã được đọc khi viết code nên 0% là lạc quan; 26,7% gần thực tế hơn, nhưng gồm cả câu kể chuyện vay mượn dễ bị nghi là câu sửa.
- Thời gian chờ đo trên các câu của bộ sửa, không phải trên 16 câu chat đó, từ máy phát triển chứ không phải từ production.
- Trung vị vượt 1 giây. Cách chạy song song đã xét và chủ dự án chốt không làm (`07-sua-bang-loi.md` mục 13).

### Holdout 2 có mô hình, 24/12/2026: CHƯA đạt ngưỡng

70 câu **do AI viết**, chủ dự án chạy, code + **gpt-4o-mini** (model production), lời dặn v2, 3 lượt. Cột "chỉ code" là lần chạy trên PR #68, cùng 70 câu.

| Số đo | Chỉ code | Code + gpt-4o-mini (3 lượt) | Ngưỡng | |
|---|---|---|---|---|
| `hieu_dung` | 12/32 (37,5%) | 27/32 · 26/32 · 26/32 (84,4 · 81,3 · 81,3%) | ≥ 85% | **chưa đạt** |
| `sai_o` | 0/37 | 0/37 · 1/37 · 0/37 | 0 | **chưa đạt** |
| `bang_nham` | 1/15 | 1/15 (6,7%) | ≤ 2% | **chưa đạt** |
| `lot_so` | 0/7 | 0/7 | 0 | đạt |
| `lot_co_dan` | 0/8 | 0/8 | 0 | đạt |
| `doi_khi_chua_bam` | | 0/70 | 0 | đạt |
| `chan_nham` | | 0/15 | ≤ 2% | đạt |
| `ngoai_o_ra_bang` | | 0/4 | 0 | đạt |
| `tu_choi_ra_bang` | | 0/3 | 0 | đạt |
| `chat_bi_giu_lai` | 2/15 | 1/15 · 0/15 · 1/15 | không đặt | |

- Câu chat phải qua mô hình: 2/15. Chờ mô hình: trung vị 1750 ms, 95% 2703 ms, bị cắt 6/66. Tiền: 0,016 USD.
- Câu `sai_o` ở lượt 2 mới chỉ là đề xuất sai trong bảng trước → sau; `doi_khi_chua_bam` = 0 nên ô chưa đổi khi người dùng chưa bấm [Đồng ý].
- Mô hình đưa `hieu_dung` từ 37,5% lên hơn 80% trên câu lạ, nhưng vẫn dưới ngưỡng ở cả ba lượt.
- Bộ nhỏ: mỗi câu là khoảng 3% của `hieu_dung` và gần 7% của `bang_nham`.
- **Holdout 2 coi như đã dùng.** Đo lại để kết luận thì phải có bộ khác.
- Quyết định: `DRAFTING_SUA_LLM` mặc định vẫn 0 (`04-ke-hoach.md` mục "Đã chốt", 13). Không sửa quy tắc hay lời dặn để cố đạt ngưỡng.
