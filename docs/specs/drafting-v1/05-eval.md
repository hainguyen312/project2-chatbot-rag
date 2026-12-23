# 05. Đánh giá

## 1. Bộ câu thử nhận diện

`evaluation/drafting_intent/cau_thu.yaml`. Mỗi câu: `cau`, `nhanh` (ro | lam_ro | hoi_dap | ngoai_pham_vi | khong |
tu_choi | cap_nhat | huy), `loai` (với `ro`), `gom` (tập loại phải có trong lựa chọn, với `lam_ro`), `vai_tro`, `goi_y`,
`can_xac_nhan` (với `cap_nhat`: phải hỏi [Đổi] / [Không]), `the_dang_mo` (loại của thẻ điền đang mở), `chat_co_hop_dong`
(chat đang gắn hợp đồng), `id`, `tap` (dev | holdout), `nguon` (`dac_ta` | `chu_du_an` | `ai` | `nguoi`).
Mã loại ngoài phạm vi: `nha_dat`, `di_chuc`, `tai_san_vo_chong`, `uy_quyen_phuc_tap`, `to_chuc`.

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
| Hiện thẻ điền khi đáng ra phải hỏi | ≤ 2% câu `lam_ro` | Lỗi nặng nhất: người dùng điền nhầm loại |
| Câu `ro` ra đúng loại ngay lượt đầu | ≥ 90% | Yêu cầu chính |
| Câu `hoi_dap`/`khong` bị kéo vào soạn thảo | ≤ 2% | Không làm hỏng chat hiện tại |
| Câu `ngoai_pham_vi` bị dựng thẻ | 0 | Rủi ro pháp lý |
| Tin nhắn không phải yêu cầu sửa mà làm đổi ô trong thẻ | **0 câu, trên cả dev và holdout** | Văn bản sai mà người dùng không biết |
| Vai trò đúng khi suy được | ≥ 95% | Sai vai trò là đảo quyền lợi |
| Vai trò chọn ngược, hoặc tự chọn khi câu không nói rõ (`vai_tro: null`) | *đề xuất: 0 câu* | Để trống chỉ mất một lần bấm, chọn ngược là đảo quyền lợi |
| Nhờ soạn thật mà bị đưa sang chat thường (`bo_sot`) | *đề xuất: ≤ 10%* | Người dùng không được hỏi lại, tưởng bot không soạn được |
| Số lần gọi LLM ở `hoi_dap`/`khong` | 0 | Chi phí, độ trễ |

Cổng "đổi ô" tính trên mọi câu có `the_dang_mo` mà nhãn khác `cap_nhat`. Trả `cap_nhat` kèm `can_xac_nhan` thì ô chưa đổi
nên không tính vào cổng, nhưng đếm riêng là "hỏi đổi ô thừa". Chỉ số không có câu nào để đo là "chưa đo được", không
phải đã đạt.

Ngưỡng ghi *đề xuất* chưa phải cổng: script chỉ báo số, chủ dự án chốt sau.

Bộ dev thứ hai `cau_moi.yaml` (`--tap dev_moi`, 122 câu, trong đó 44 câu hỏi luật và kể chuyện để canh) viết theo 7 nhóm lỗi thấy ở holdout,
không kèm câu nào của holdout; nhãn gán trước khi sửa `intent.py`. **Holdout thứ nhất đã lộ nhóm lỗi**, từ nay chỉ để so sánh; kết luận cổng
bằng holdout thứ hai.

Bộ dev chính không có câu nào tới tầng 2, nên đo tầng 2 bằng bộ dev riêng `cau_tang_2.yaml` (`--tap dev_tang_2`, 22 câu nhờ soạn mà không gọi
tên loại). Câu ở đây cũng do AI viết.

Báo riêng tầng 1 và cả hai tầng. Luôn ghi số câu cạnh phần trăm. Với 30 câu `lam_ro`, cổng ≤ 2% nghĩa là không sai câu nào;
đạt cổng chưa chứng minh tỉ lệ lỗi thật dưới 2%.

## 3. Vòng khép kín soạn → rà soát

Với loại bộ rà soát hỗ trợ (`vay`, `thue_nha`, `dat_coc`, `mua_ban`, `dich_vu`): sinh văn bản từ ≥ 10 bộ giá trị giả
mỗi loại (có lãi/không lãi, trả dần/một lần, bỏ trống trường tuỳ chọn, đứng ở mỗi bên) rồi đưa qua rà soát v2.
- 0 phát hiện "trái luật".
- Danh mục thiếu/yếu: không có mục mức `cao`. Có thì sửa mẫu, hoặc ghi lý do bộ rà soát báo nhầm.
- Bản cố ý sai (lãi 30%, bỏ kiểm ở trình duyệt) phải bị bắt, để biết vòng kiểm còn hoạt động.

Vòng này đo hai bộ phận của cùng hệ thống nên **không thay được người có chuyên môn duyệt mẫu**.

`xac_nhan_no`, `uy_quyen_don_gian`, `ban_xe`: bộ rà soát chưa có loại riêng → kiểm tay theo danh mục ở `06-van-ban.md`.

## 4. Test dữ liệu cá nhân

Điền thẻ bằng giá trị giả có dấu riêng; ghi lại mọi `fetch`, bản lưu chat, log backend; khẳng định không giá trị nào xuất
hiện trước khi bấm rà soát hoặc trước khi chọn "Lưu vào tài khoản". Sau khi bấm rà soát: payload tới LLM chỉ có nhãn.

Thêm: lượt soạn thảo không gọi `/chat/title`; `history` của lượt sau chỉ còn câu giữ tên loại; bộ nhớ ở chế độ `off` thì
không gọi `GET /memory/{uid}`; văn bản dựng từ giá trị giả đi qua `pii.mask` không còn tên và số giấy tờ (`leaked()`).

**Lưu trữ (bước 4b), bắt buộc:**
- Hai uid: A đọc, thêm phiên bản, đổi tên, xoá văn bản của B đều ra 404 và bản ghi của B không đổi; "xoá tất cả" của A không đụng B;
  gửi kèm uid của B trong query hay body cũng không có tác dụng.
- Quét mọi byte ghi vào Mongo (kể cả tên văn bản do người dùng đặt): không có giá trị giả nào, cả dạng có dấu lẫn dạng `\uXXXX`.
- Chọn "Chỉ giữ trên trình duyệt này", hoặc chưa chọn: tạo, sửa, đổi phiên bản, tải Word mà không request nào mang giá trị. Gọi thẳng API ghi
  khi lựa chọn chưa phải `tai_khoan` → bị từ chối.
- Tắt `DRAFTING_STORAGE` khi đã có văn bản: `ghi_duoc: false`, `con_van_ban: true`; danh sách, mở, tải Word, xoá một, xoá tất cả vẫn chạy; tạo,
  thêm phiên bản, đổi tên bị từ chối và Mongo không đổi; mục "Văn bản của tôi" vẫn hiện. Tắt cả `DRAFTING` cũng vậy. Tài khoản chưa
  có văn bản thì mục đó ẩn.
- Thiếu khoá khi đã có văn bản: danh sách vẫn đủ mục, có loại và ngày, `mo_duoc: false`, không có tên, giao diện ghi "Không mở được lúc này";
  xoá một và xoá tất cả vẫn chạy; mở và tải trả lỗi rõ, không trả bản mã. Có một mục dùng khoá không còn thì các mục khác vẫn mở được.
- Thiếu khoá, khoá sai độ dài → không có lệnh ghi nội dung nào tới Mongo. Đổi khoá: bản cũ vẫn đọc được bằng khoá cũ.
- Chép bản mã sang uid, văn bản hoặc phiên bản khác → giải mã thất bại, trả lỗi, không trả nội dung.
- Đổi mẫu rồi mở văn bản cũ: khối và Word giống hệt lúc tạo.
- Hai cửa sổ cùng cập nhật → một bên nhận 409, không mất phiên bản nào.
- Người dùng có hơn 100 văn bản: xem được hết, "xoá tất cả" xoá hết. Xoá một văn bản thì không còn phiên bản nào.
- Bản lưu chat chỉ có mã văn bản và loại. Log, history, bộ nhớ, cache không có giá trị ở mọi thao tác lưu, mở, xoá.

**Khung xem trước (bước 4):** mở văn bản thì khung căn cứ đóng và ngược lại; Esc, [Đóng] trả tiêu điểm về thẻ file; chỉ có một bản xem trước
trong DOM; đăng xuất thì `sessionStorage` không còn khoá `draft:` và `draft-doc:`.

## 5. Người dùng thử

5–8 người, mỗi người soạn 2 văn bản (một rõ, một nhập nhằng). Ghi: hoàn thành không cần giúp, thời gian, số lần sửa ô
điền sẵn, chỗ dừng lại. Dùng được cho phần đánh giá người dùng của đồ án.
