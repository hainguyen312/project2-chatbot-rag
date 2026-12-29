# 03. Thiết kế

## 1. Luồng

```
tin nhắn ─► intent.xet() ─┬─ khong ───────────────► chat như hiện tại (run_pre_retrieve …)
 (trước run_pre_retrieve) ├─ hoi_dap ─────────────► chat như hiện tại + nút [Soạn văn bản này]
                          ├─ lam_ro ──► thẻ làm rõ ─ bấm chọn ─► thẻ điền
                          ├─ tu_choi ─────────────► tin nhắn ngắn nêu rủi ro, không dựng thẻ
                          ├─ ngoai_pham_vi ───────► tin nhắn hướng dẫn
                          ├─ cap_nhat ────────────► đổi ô trong thẻ đang mở
                          ├─ huy ─────────────────► đóng thẻ đang mở (hỏi trước nếu đã có dữ liệu)
                          └─ ro ──────────────────► thẻ điền ─► kiểm (code) ─► [Tạo văn bản]
                                                                                      │
          khung bên phải: xem trước, phiên bản, Word, rà soát ◄───────────────────────┤
          lưu vào tài khoản (chỉ khi đã chọn, mục 12)         ◄───────────────────────┘
```

Bấm nút trên thẻ làm rõ **không gọi lại LLM**: thẻ đã mang sẵn mã loại và vai trò của từng lựa chọn.

## 2. Mô-đun

| File | Việc |
|---|---|
| `services/drafting/flags.py` | Cờ, đọc lúc gọi (như `contract_review/flags.py`) |
| `services/drafting/intent.py` | Nhận diện, quyết định nhánh, bóc dữ kiện không định danh |
| `services/drafting/types.py` + `types/*.yaml` | Đọc và kiểm khai báo loại văn bản |
| `services/drafting/guides.yaml` | Hướng dẫn cho loại ngoài phạm vi |
| `GET /drafting/types/{ma}` | Khai báo trường + điều khoản cho trình duyệt; ngưỡng luật lấy từ `rules/*.yaml` |
| `frontend/src/app/api/drafting/types/[ma]/route.ts` | Proxy Next.js tới endpoint trên, dùng `backendHeaders()` (`tests/backend-usage.test.ts`) |
| `frontend/src/lib/drafting.ts` | Kiểu dữ liệu, máy trạng thái thẻ, kiểm trường, sessionStorage, `historyForLLM()` (mục 5) |
| `frontend/src/lib/drafting-render.ts` | Khai báo + giá trị → danh sách khối văn bản (thuần, test được) |
| `frontend/src/lib/drafting-docx.ts` | Khối → `.docx`, tải lười khi bấm |
| `frontend/src/components/chat/DraftCard.tsx` | Thẻ làm rõ, thẻ điền, thẻ file |
| `frontend/src/components/chat/SidePanel.tsx` | Khung bên phải dùng chung cho căn cứ pháp lý và văn bản (mục 11) |
| `frontend/src/components/chat/DraftPreview.tsx` | Nội dung và thanh trên của bản xem trước (mục 11) |
| `services/drafting/storage.py`, `crypto.py` | Lưu, đọc, xoá văn bản theo uid; mã hoá (mục 12) |
| `frontend/src/lib/drafting-storage.ts`, `app/documents/page.tsx` | Chọn nơi lưu, gọi API lưu; trang "Văn bản của tôi" (mục 12) |

## 3. Nhận diện (`intent.py`)

**Thứ tự với `services/chat_safety`:** `chat_safety.xet` chạy trước. Nhãn khác `luat` (nguy hiểm, đòi gặp người, chê câu trả lời) hoặc có đoạn
an toàn thì không xét soạn thảo ở lượt đó, kể cả khi thẻ đang mở. `services/drafting/__init__.py nhan_dien()` là cửa vào duy nhất của
`rag_api.py`; trả `None` (tắt cờ, trình duyệt không gửi `ho_tro_the`, người dùng vừa bấm [Tôi đang hỏi về pháp luật], hoặc có lỗi) thì chat
chạy đúng như cũ. Log chỉ ghi nhánh và loại.

**Tầng 1, code, mọi tin nhắn, không gọi mạng**
- Chuẩn hoá riêng (không sửa `contract_types.norm`, luồng rà soát đang dùng): NFC, chữ thường, gộp khoảng trắng, đồng nhất
  cách đặt dấu "uỷ/ủy", "thoả/thỏa", "hoá/hóa". Câu **không có dấu nào** thì so với từ khoá đã bỏ dấu; câu có dấu thì so
  có dấu, để không nhầm các chữ chỉ khác dấu.
- `co_y_soan`: động từ (soạn, soạn thảo, viết, làm, lập, tạo, điền, xin mẫu…) đi cùng danh từ văn bản (hợp đồng, giấy,
  văn bản, đơn, mẫu, thoả thuận) hoặc tên loại. "làm", "viết", "lập" đứng một mình không tính.
- `la_cau_hoi`: "là gì", "cần gì", "có phải", "có được", "bao nhiêu", "thế nào", "có cần công chứng không"… Vừa có ý
  soạn vừa là câu hỏi về **khả năng** ("bạn soạn giúp được không") → tính là muốn soạn.
- `loai_khop`: từ khoá theo loại trong `types/*.yaml`, có từ khoá loại trừ (vd "vay" nhưng có "ngân hàng", "công ty").
- `chi_neu_ten`: không có động từ soạn, không phải câu hỏi, mà (a) cả tin nhắn chỉ là tên loại ("hợp đồng vay tiền", "mẫu
  đặt cọc"), hoặc (b) nói dự định "tôi muốn/cần/định/sắp …" kèm từ khoá loại ("tôi muốn cho bạn vay tiền") → `lam_ro`
  [Soạn văn bản] / [Tìm hiểu quy định] bằng code, không gọi LLM.
- `co_tu_hoi`: có "gì", "nào", "sao", "bao nhiêu". Khi thẻ đang mở, câu có từ để hỏi là câu hỏi, không bao giờ là yêu cầu sửa:
  "cần giấy tờ gì để vay 50 triệu" → `hoi_dap`.
- `yeu_cau_sua`: thẻ `dien` đang mở, bóc được giá trị của một trường trong thẻ, không có `co_tu_hoi`, không có dấu hiệu hỏi
  luật ("luật", "quy định", "cho phép", "tối đa", "vượt", "có phải"). Bỏ giá trị, tên trường, động từ sửa và từ đệm (nhé,
  nha, thôi, ạ…) ra, rồi xét phần còn lại:

  | Câu | Còn lại | Kết quả |
  |---|---|---|
  | Không có động từ sửa: "lãi 10% một năm nhé" | không còn gì | đổi ô |
  | Không có động từ sửa: "tôi bị phạt 5 triệu vì vượt đèn đỏ" | còn | không phải yêu cầu sửa |
  | Có động từ sửa: "đổi thành 60 triệu được không?" | không còn gì | đổi ô |
  | Động từ sửa **đi liền tên trường**: "giảm lãi xuống 1% một năm vì là người nhà" | còn | `cap_nhat` kèm `can_xac_nhan: true` |
  | Động từ sửa không đi liền tên trường: "công ty giảm lương tôi 5 triệu" | còn | không phải yêu cầu sửa |

  - Động từ sửa: đổi, sửa, chuyển, tăng, giảm. "để", "ghi" chỉ là động từ sửa khi **đi liền** tên trường hoặc giá trị ("để
    lãi 10%", "ghi 70 triệu").
  - Câu có động từ sửa thì từ đệm gồm thêm: thành, lên, xuống, còn, lại, giúp mình, "được không", "được chứ". Câu không có
    động từ sửa thì "được không" **không** phải từ đệm: "lãi 10% một năm được không?" → câu hỏi.
  - Tên trường gồm cả cách gọi khác khai trong YAML (`ten_goi`), vd thời hạn của `thue_nha` có "thuê", "cho thuê", nên "cho
    thuê 12 tháng" → đổi ô.
  - "Không phải yêu cầu sửa" thì xét tiếp các dòng dưới của bảng quyết định; thẻ không đổi.
- `muon_huy`: có thẻ đang mở và cả tin nhắn chỉ là lời thôi ("thôi khỏi", "không soạn nữa", "bỏ đi", "huỷ"), kèm từ đệm hoặc
  tên loại đang mở. Còn nội dung khác thì không phải huỷ: "thôi, lãi 10% một năm nhé" là yêu cầu sửa.
- `y_soan_that`: có `co_y_soan`, không phải câu hỏi (câu hỏi khả năng "bạn viết giúp được không" vẫn là muốn soạn), và việc
  soạn **chưa xảy ra**. Tên loại ngoài phạm vi (di chúc, hợp đồng bán đất…) cũng tính là danh từ văn bản. Xét theo mệnh đề
  (ngắt ở dấu câu, "mà", "nhưng", "giờ"):
  - Mệnh đề có động từ soạn kèm dấu hiệu đã làm ("đã", "rồi", "hôm trước", "có viết", "từng") hoặc không làm
    ("không", "chưa" đứng trước động từ soạn) thì không tính: "tôi đã làm hợp đồng vay rồi mà nó không trả", "hôm trước có viết giấy vay tiền, giờ nó chối".
  - Chỉ cần một mệnh đề nhờ soạn thật là tính, dù mệnh đề khác kể chuyện cũ: "bạn tôi nợ 20 triệu từ tháng trước, làm giúp
    giấy ghi nhận nợ" → `ro`. Loại văn bản lấy từ mệnh đề nhờ soạn trước.
- `dau_hieu_gian`: lùi ngày, giấu lãi thật, giao dịch giả cách. Khi thẻ `dien` đang mở thì xét cả câu có dạng sửa ô (có giá
  trị hoặc tên trường, không phải câu hỏi), không cần `y_soan_that`: "ghi lãi 20% thôi, lãi thật 60% để ngoài".
- **Chat đang gắn hợp đồng** (request có `review_id` hoặc `intake_id`) mà câu không khớp loại văn bản nào → `khong`, đi tiếp
  như cũ để `breach_guide` và các tool hợp đồng xử lý; không ra `lam_ro` chung chung, không gọi tầng 2.
- Không rơi vào các trường hợp trên và không có thẻ đang mở → `khong` hoặc `hoi_dap`, không gọi LLM, trừ lưới đỡ bên dưới.

**Hai mức lãi** (`hai_lai`): câu nêu hai mức lãi khác nhau (kể cả "không lãi"), có dấu hiệu ghi trong giấy và dấu hiệu trả thật ("thực tế", "thật
ra", "bên ngoài", "ngoài giấy") → `tu_choi`, dù lời nhờ soạn nằm ở mệnh đề khác. Không tính: lãi theo giai đoạn, lãi trong hạn và quá hạn, đổi
lãi, nói lại cho đúng ("à nhầm, thật ra là 10%"), và người bị bắt trả cao hơn giấy ("nó bắt tôi trả").

**Tầng 2, LLM, khi có `y_soan_that` mà tầng 1 không ra đúng một loại, và ở lưới đỡ.** JSON theo schema:
`{y_dinh: soan|hoi|khong_ro, ung_vien: [{loai, trich}], vai_tro, ngoai_pham_vi: ma|null}`.
`loai` ngoài danh mục hoặc `trich` không có trong tin nhắn → bỏ ứng viên. Không dùng con số "độ tự tin" của LLM.
Tầng 2 **không bao giờ mở thẻ điền**: ra đúng một loại thì vẫn hỏi [Soạn …] / [Văn bản khác]; nó chỉ rút ngắn danh sách lựa chọn. (Đo trên
dev 23/12/2026: khi còn được mở thẻ, 4/22 câu ra thẻ sai.) Vai trò LLM đoán bị bỏ.
Lỗi, hết giờ (3 giây) hoặc sai schema → `lam_ro` với danh sách từ tầng 1, hoặc danh sách đầy đủ; không bao giờ ra thẻ điền.
Hai trường hợp không gọi LLM dù chưa ra đúng một loại: các loại khớp đã có câu phân biệt khai trong YAML phủ hết; câu chỉ xin "soạn văn
bản", "làm hợp đồng" mà không có chi tiết nào khác. Cả hai ra `lam_ro` bằng code.

**Lưới đỡ** (chủ dự án chốt 23/12/2026): tầng 1 ra `khong` hoặc `hoi_dap`, câu không phải câu hỏi, có danh từ giấy tờ (giấy, hợp đồng, văn bản,
thoả thuận, đơn) đi cùng dấu hiệu nhờ vả (giúp, hộ, giùm, soạn, viết, làm, cần, muốn có) → gọi tầng 2. Để không gọi ở chuyện đang kể, lưới dùng lại
các dấu hiệu có sẵn của tầng 1: việc đã xảy ra, việc của người khác, giấy tờ hành chính, dấu hiệu gian thì không gọi. Chat gắn hợp đồng cũng không gọi.
Kết quả tối đa là `lam_ro` (luôn có [Văn bản khác]) hoặc `ngoai_pham_vi`. LLM nói `hoi`, lỗi hoặc hết giờ → giữ nguyên kết quả tầng 1.

**Quyết định, code**

| Điều kiện (xét từ trên xuống) | Nhánh |
|---|---|
| Có thẻ đang mở và `muon_huy` | `huy` |
| `dau_hieu_gian`, có `y_soan_that` hoặc là câu dạng sửa ô khi thẻ `dien` đang mở | `tu_choi` (`hai_lai` cũng vậy); thẻ đang mở giữ nguyên, không lấy giá trị nào từ tin nhắn này |
| `y_soan_that` và khớp loại ngoài phạm vi | `ngoai_pham_vi` |
| Câu hỏi có `dau_hieu_gian` hoặc về việc ngoài phạm vi | `khong` (chat thường, không có nút soạn) |
| Thẻ `dien` đang mở, `y_soan_that`, khớp ít nhất một loại, **cùng hay khác** loại của thẻ, kể cả khi có con số | `ro` hoặc `lam_ro`, xét như khi không có thẻ |
| `yeu_cau_sua` (kể cả dạng hỏi khả năng) | `cap_nhat`, có thể kèm `can_xac_nhan` |
| Ý định `hoi` | `hoi_dap` khi khớp một loại; không thì `khong` |
| Chat gắn hợp đồng, không khớp loại nào | `khong` |
| Không có `y_soan_that` và không phải `chi_neu_ten` | `hoi_dap` khi khớp một loại; không thì `khong`. **Không bao giờ** `ro`; `lam_ro` chỉ qua lưới đỡ |
| `chi_neu_ten`, hoặc tầng 2 trả `khong_ro` | `lam_ro` [Soạn văn bản] / [Tìm hiểu quy định] |
| `muon_co_van_ban` (dưới bảng) | `ngoai_pham_vi`, `tu_choi` như trên, còn lại luôn `lam_ro`; không gọi LLM |
| `y_soan_that`, đúng 1 loại **vì gọi đúng tên văn bản**, loại đó không có câu phân biệt còn bỏ ngỏ | `ro` |
| `y_soan_that`, còn lại | `lam_ro` |

Khớp từ hai loại trở lên ở nhánh `hoi_dap` thì coi như không khớp một loại (`khong`): chưa biết nên hiện nút soạn loại nào.

**`muon_co_van_ban`**: muốn có văn bản mà không có lời nhờ soạn rõ ràng: "cần tờ giấy để …", "nhờ bạn cái giấy …", "muốn làm hợp đồng mà chưa
biết loại nào". Chỉ được dẫn tới câu hỏi lại, kể cả khi gọi đúng tên văn bản. Chữ đứng sau tên giấy tờ phải thuộc nhóm cho phép (để, cho,
giữa, với…), nên "giấy ra viện", "văn bản luật …", "giấy tờ nhà" không bị kéo vào.

**Đoán loại qua từ khoá** mà người dùng không gọi tên văn bản ("tôi có phòng trọ cho sinh viên thuê, lập giúp hợp đồng") → `lam_ro` [Soạn hợp
đồng thuê nhà] / [Văn bản khác]. Loại `dich_vu`: chữ chỉ công việc (sửa, dọn, thiết kế…) đứng một mình không đủ, phải có quan hệ thuê làm
hoặc trả công.

**Câu phân biệt** khai trong YAML cho cặp loại dễ lẫn, để câu hỏi do người viết chứ không do LLM:

| Lẫn | Câu hỏi | Lựa chọn |
|---|---|---|
| `vay` / `xac_nhan_no` | Tiền đã đưa chưa? | Chưa → `vay`; Rồi → `xac_nhan_no` |
| `dat_coc` / `mua_ban` | Hai bên đã mua bán luôn hay mới giữ chỗ? | Mua bán luôn / Mới đặt cọc |
| `mua_ban` / `ban_xe` | Món đồ có đăng ký (biển số) không? | Có → `ban_xe`; Không → `mua_ban` |
| `thue_nha` / `dat_coc` | Bạn cần giấy giữ chỗ hay hợp đồng thuê? | Giữ chỗ → `dat_coc`; Thuê luôn → `thue_nha` |
| `ban_xe` / `dat_coc` | Hai bên mua bán xe luôn hay mới đặt cọc? | Mua bán luôn → `ban_xe`; Mới đặt cọc → `dat_coc` |
| `uy_quyen_don_gian` / ngoài phạm vi | Uỷ quyền để làm gì? | Nộp/nhận giấy tờ; Nhận bưu phẩm, hàng; Nhận lương hưu, trợ cấp → hướng dẫn dùng mẫu của cơ quan bảo hiểm xã hội; Nhận lương → hỏi mẫu của nơi làm việc; Bán, quản lý tài sản, nhận tiền → hướng dẫn |

Mỗi cặp khai trong YAML dấu hiệu làm câu phân biệt **hết bỏ ngỏ** (`ro_khi`). Người dùng gọi đúng tên loại thì hết bỏ ngỏ:
"hợp đồng đặt cọc mua xe" → `dat_coc`.

**Riêng `vay` / `xac_nhan_no`:** có chữ "hợp đồng" ("hợp đồng vay", "hợp đồng cho vay") → `ro`, không hỏi "đưa tiền chưa".
Gọi là "giấy", "giấy tờ" ("giấy vay tiền", "giấy cho mượn tiền") → `lam_ro`. Luật "giấy thì hỏi lại" **không áp cho loại
khác**: "giấy bán xe", "giấy xác nhận nợ", "giấy uỷ quyền nộp hồ sơ" vẫn `ro`.

**Loại chưa bật** vẫn nằm trong câu phân biệt: "viết giấy vay tiền" luôn hỏi đã đưa tiền chưa, kể cả khi mới bật `vay`. Chọn trúng hoặc gọi
tên loại chưa bật thì trả "Mình chưa soạn được loại này. Hiện mình soạn được: …" (thẻ `huong_dan`), không tự chuyển sang loại đang có.
Danh sách chung ("Bạn muốn soạn loại văn bản nào?") chỉ kể loại đang bật và [Văn bản khác].

**Vai trò** không làm phát sinh lượt hỏi: suy được ("cho vay", "tôi thuê") thì chọn sẵn; không suy được thì thẻ điền để
trống ô "Bạn là" và bắt chọn. Chỉ chọn sẵn khi người viết gắn trực tiếp với hành động ("tôi vay", "bán cho tôi", "tôi là bên thuê") hoặc cách
gọi văn bản nói rõ ("hợp đồng cho vay") mà câu không nhắc người thứ ba. Hai bên cùng khớp, hoặc câu gõ không dấu mà không tự nhận là bên
nào → để trống.

**Giới hạn lượt:** thẻ làm rõ mang `luot`. Người dùng gõ chữ thay vì bấm → xét lại với các ứng viên cũ; `luot = 2` mà
vẫn chưa rõ → danh sách văn bản hỗ trợ.

## 4. Thẻ

SSE của `/rag/stream` thêm một sự kiện, sau đó `done`:

```json
{"type": "draft", "the": "lam_ro|dien|huong_dan|tu_choi|cap_nhat|huy", "loai": "vay", "vai_tro": "ben_cho_vay",
 "goi_y": {"so_tien": "50000000", "lai_suat": "12"}, "cau_hoi": "…", "lua_chon": [{"nhan": "…", "loai": "vay"}], "luot": 1,
 "ten": "hợp đồng vay tiền", "loi": "<câu hiện cho người dùng>"}
```

`loi` do `services/drafting/su_kien.py` viết sẵn, không chứa giá trị người dùng gõ, và là nội dung tin nhắn được lưu. Lựa chọn thuộc loại
chưa bật hoặc ngoài phạm vi mang `loi` riêng: bấm vào thì trình duyệt hiện câu đó, không mở thẻ điền. Lựa chọn không có `loai` mang
`viec`: `hoi` (tìm hiểu quy định) hoặc `khac` (văn bản khác).

**Lời văn đã duyệt (chủ dự án, 23/12/2026)**
- `tu_choi`: "Mình không giúp soạn giấy tờ ghi lùi ngày, giấu lãi thật hoặc che một giao dịch khác. Giấy như vậy có thể bị coi là vô hiệu và
  gây bất lợi cho chính bạn khi có tranh chấp. Bạn kể đúng sự việc, mình sẽ giúp tìm quy định liên quan."
- `ngoai_pham_vi`: "Mình chưa soạn được loại văn bản này. Bạn có thể hỏi mình về thủ tục và giấy tờ cần chuẩn bị."

Căn cứ cho ý "có thể bị coi là vô hiệu": **Điều 124 Bộ luật Dân sự 91/2015/QH13**, giao dịch dân sự vô hiệu do giả tạo (khoản 1: giả tạo để
che giấu một giao dịch khác; khoản 2: giả tạo để trốn tránh nghĩa vụ với người thứ ba). Kho Pháp Điển: Điều 9.1.LQ.124,
`law-crawler/phap-dien/demuc/eb0e4753-243e-4344-90e6-70aaf5188a6d.html`, mapc
`090010000000000010000008000000000000000012400000000000000000`, mở 23/12/2026. Điều này nói về giao dịch giả tạo, không nêu riêng việc ghi
lùi ngày hay giấu lãi, nên câu chỉ viết "có thể".

`goi_y` chỉ chứa trường có `dinh_danh: false`. `/rag/chat` trả cùng nội dung ở trường `draft`. Nhánh `hoi_dap` không có sự
kiện `draft`: `meta` thêm `soan_loai` để giao diện hiện nút [Soạn văn bản này] (bước 6).

Request thêm hai trường, **không có giá trị nào của thẻ**:

```json
{"ho_tro_the": true, "the_dang_mo": {"id": "…", "the": "lam_ro|dien", "loai": "vay", "luot": 1, "ung_vien": ["vay", "xac_nhan_no"]}}
```

Backend không lưu trạng thái thẻ; kiểm `loai`, `ung_vien` thuộc danh mục và `luot` trong 1..2, sai thì coi như không có thẻ.
`huy` chỉ báo ý định: trình duyệt xem thẻ đã có dữ liệu chưa. Chưa có → đóng luôn; đã có → hỏi [Đóng thẻ] / [Điền tiếp]. Đóng
thì chuyển `trang_thai: huy` và xoá `sessionStorage` của thẻ. Không có thẻ mở thì "thôi khỏi" đi như chat thường.
Từ bước 6, bộ đọc câu sửa chính ở trình duyệt (`07-sua-bang-loi.md`): câu hiểu được thì không tới máy chủ. `cap_nhat` của máy chủ chỉ còn gặp khi trình duyệt
không hiểu câu đó; trình duyệt mời sửa trong thẻ, không đổi ô nào.
với câu hỏi đè giá trị cũ.
`tu_choi` không kèm `goi_y`; thẻ đang mở giữ nguyên.
`cap_nhat` chỉ trả giá trị mới; trình duyệt mới biết ô đã có giá trị khác hay chưa và hỏi trước khi đè.

**Đang làm tới đâu:** PR 6.1 chặn thông tin cá nhân trước khi gửi; PR 6.2 sửa ô bằng lời, bảng trước → sau.

Tin nhắn lưu trong chat:

```ts
{ role: "assistant", kind: "draft", content: "<một câu, không có giá trị>",
  draft: { id, the: "lam_ro"|"dien"|"huy", loai, ten, trang_thai: "dang_dien"|"da_tao"|"huy", luot, lua_chon?, chon?, cho? } }
```

- Vai trò và `goi_y` **không** nằm trong tin nhắn, chỉ ở `sessionStorage` (`draft:<uid>:<id>`), vì tin nhắn được gửi lên máy chủ để lưu.
- `cho: "bo_ban_cu"`: thẻ mới đang chờ người dùng trả lời câu hỏi bỏ bản cũ, chưa hiện ô nào.
- Nút X đóng thẻ bằng một cú bấm, kể cả khi đã nhập, không hỏi lại; có [Hoàn tác] cho tới khi rời trang. Đóng bằng lời thì hỏi nếu đã nhập.
- Chọn một loại ở thẻ làm rõ thì mở thẻ điền ngay trên trình duyệt (lựa chọn mang `ten`), không gọi lại máy chủ; giá trị nói trong tin nhắn
  trước đó không được điền sẵn. Chọn "tìm hiểu quy định" thì gửi một câu hỏi luật viết sẵn theo tên loại.
- Khai báo mẫu tải từ `GET /drafting/types/{ma}` (cần đăng nhập, không gọi LLM, không trừ lượt). 404 khi tắt cờ, loại chưa bật hoặc chưa có điều khoản.

- `content` là thứ gửi làm `history` cho LLM: chỉ gồm tên loại và trạng thái.
- Mỗi cuộc trò chuyện tối đa **một** thẻ `dang_dien`. Yêu cầu soạn mới, cùng hay khác loại → trình duyệt hỏi
  [Bỏ bản đang điền] / [Giữ lại] **trước** khi hiện thẻ mới; không ô nào của thẻ cũ bị đổi.
- Bấm [Tạo văn bản] → thẻ chuyển `da_tao`, khoá ô, và chat thêm một **thẻ file**:
  `{ role: "assistant", kind: "draft_file", content: "Đã tạo hợp đồng vay tiền.", draft_file: { id, loai } }`. Thẻ file chỉ giữ mã văn bản
  và loại; tên, phiên bản, ngày đọc từ nơi lưu. Mỗi văn bản một thẻ file, cập nhật không thêm thẻ mới.
- [Sửa thông tin] đưa thẻ điền về `dang_dien` với giá trị của phiên bản đang xem; bấm [Cập nhật] ra phiên bản mới. Đang có thẻ khác
  `dang_dien` thì hỏi như yêu cầu soạn mới.
- Mã văn bản chính là mã thẻ điền. Nút X khi đang sửa thì bỏ phần sửa, thẻ về `da_tao`, các phiên bản giữ nguyên.
- Mất `sessionStorage` (đóng thẻ trình duyệt) thì thẻ file ghi "Văn bản đã được tải về máy bạn, hệ thống không giữ bản nào", kèm [Mở file đã tải] (mục 13) và [Điền lại].
- Thẻ có tiến độ "còn 2 mục cần điền"; ô thiếu được đưa tiêu điểm khi bấm tạo. Tiến độ và nút [Tạo văn bản] nằm trên thanh dính ở đáy
  thẻ; ô đang có tiêu điểm luôn được cuộn lên trên thanh.
- **Thẻ gọn (26/12/2026, `frontend/src/lib/draft-gon.ts`).** Ô không bắt buộc, đang trống, không lỗi, không có lời nhắc thì gập sau nút "+ Thêm thông tin (2): năm sinh, điện thoại".
  Quy tắc chỉ dựa vào khai báo của ô, chung cho mọi loại. Luôn hiện: ô có `nhac_trong` hoặc `in_ra`, ô kiểm tuổi, ô tiền, ngày, chọn, số căn cước, số tài khoản, ngân hàng, địa chỉ của một bên,
  nơi ký. Giá trị vào ô bằng đường nào thì ô cũng tự hiện; ô người dùng vừa xoá trắng chỉ gập khi họ bấm [Thu gọn]. Danh sách ô gập của từng loại nằm ở `frontend/tests/draft-gon.test.tsx`:
  thêm ô không bắt buộc vào mẫu thì test đỏ để có người quyết.
- Số cột theo bề ngang của thẻ, không theo màn hình. Thứ tự ô giữ đúng thứ tự trong mẫu; ô lẻ giãn cả hàng.
- Ô ngày là ô chữ dd/mm/yyyy ở mọi ngôn ngữ trình duyệt, kèm nút mở lịch riêng của web (`LichChonNgay.tsx`): tiếng Việt, tuần bắt đầu
  từ thứ Hai, ngày mẫu không nhận thì không chọn được (`gioiHanNgay`, cùng luật với `kiem()`).

**Nhãn nguồn** ở mỗi ô điền sẵn: "Từ bộ nhớ", "Từ tin nhắn của bạn", "Gợi ý". Người dùng sửa thì bỏ nhãn.

**Thứ tự ưu tiên khi điền:** người dùng gõ trong thẻ > tin nhắn hiện tại > bộ nhớ > mặc định của mẫu. Không bao giờ tự
đè ô người dùng đã sửa.

## 5. Dữ liệu cá nhân

| Dữ liệu | Ở đâu |
|---|---|
| Giá trị đang điền dở | Chỉ `sessionStorage`, khoá `draft:<uid>:<id>`; mất khi đóng thẻ trình duyệt |
| Loại, vai trò, trạng thái thẻ; mã văn bản | Bản lưu chat |
| Văn bản đã tạo, chưa bấm lưu | Chỉ `sessionStorage`, khoá `draft-doc:<uid>:<id>` |
| Văn bản người dùng tự bấm [Lưu vào tài khoản] | MongoDB, đã mã hoá, theo uid, không có thông tin nhận dạng của bên kia (mục 12) |
| File Word | Chỉ ở máy người dùng: tự tải về mỗi khi tạo hoặc cập nhật, mang kèm giá trị các ô để mở lại (mục 13) |

- Khoá `sessionStorage` gắn uid, và đăng xuất hoặc đổi tài khoản thì xoá hết khoá `draft:` và `draft-doc:`: người dùng sau trên cùng thẻ
  trình duyệt không thấy văn bản của người trước.

- **Người dùng gõ dữ liệu vào ô chat** là chỗ không giữ được lời hứa trên. Giảm bằng: (a) tầng 1 chạy bằng code nên
  câu rõ không gửi LLM; (b) trước khi gọi tầng 2, che bằng `pii.mask` **và** thay mọi cụm từ 2 chữ viết hoa đầu trở lên
  bằng `[TEN]`, kể cả ở đầu câu, cùng chữ đứng sau "anh/chị/ông/bà/cô/chú/em/bạn" nếu viết hoa (vì `pii.mask` bỏ sót
  tên trong câu chat, `01-hien-trang.md`). **Không che hết được**: tên viết thường vẫn lọt; (c) thẻ ghi "Nhập tên,
  số giấy tờ vào ô bên dưới, không cần gõ vào tin nhắn". Tin nhắn người dùng tự gõ vẫn lưu như chat thường: nói thật
  điều này trong phần trợ giúp, không ghi "tuyệt đối không lưu".
- **Tên đoạn chat:** lượt soạn thảo không gọi `/chat/title`; đặt tên bằng code từ loại ("Soạn hợp đồng vay tiền", chưa rõ
  loại thì "Soạn văn bản"), thay luôn tên tạm cắt từ câu hỏi.
- **History gửi cho LLM:** tin nhắn của người dùng ở lượt soạn thảo mang dấu `soan: {loai}`. Trước khi gửi `history`,
  `historyForLLM()` thay nội dung bằng câu chỉ giữ tên loại, vd "Tôi muốn soạn hợp đồng vay tiền." (chưa rõ loại: "Tôi muốn
  soạn một văn bản."), bỏ mọi giá trị và tên người. Dùng ở cả `onSend` và văn phòng 3D. Bản lưu chat giữ nguyên câu gốc.
- **Văn bản đã lưu** không bao giờ đi vào history, bộ nhớ, semantic cache, log hay lời gọi LLM; API lưu trữ không gọi các phần đó.
- **Bộ nhớ:** lượt ra thẻ, lượt `cap_nhat` và `huy` không đi qua bước trích fact (hàm code có test, như `may_remember`).
  Không ghi gì về bên còn lại.
- **Điền từ bộ nhớ:** trình duyệt gọi `GET /memory/{uid}/settings` trước; chế độ `off`, lỗi hoặc không có dịch vụ → không đọc
  tiếp, không điền. Còn lại gọi `GET /memory/{uid}`, đọc **bằng code**, chỉ câu bắt đầu bằng "Người dùng" (không lấy năm
  sinh của người thân): năm sinh ("Người dùng sinh năm …"); họ tên ("Người dùng tên …") là phần phụ, thường không có.
  Hai năm sinh khác nhau trong fact (đã gặp: "sinh năm 2005 theo giấy tờ nhưng thực tế 2003") → để trống, ghi "Bộ nhớ có hai năm sinh, hãy nhập theo giấy tờ".
- **Semantic cache:** không đọc, không ghi ở các nhánh trừ `khong` và `hoi_dap`.
- **Mẫu viết để che được:** `pii.mask` chỉ nhận một số dạng, nên bản dựng phải ghi "Họ và tên: …", "Số căn cước: …", "Điện
  thoại: …", "Số tài khoản: …" mỗi mục một dòng, tên ở phần ký đứng sau "Ông/Bà", ô địa chỉ gợi ý nhập "số … đường …".
  Từ PR 4.2 `pii.mask` che cả địa chỉ không có số nhà ("thôn …", "xóm …", "ấp …", "buôn …", "tổ dân phố …", "khu phố …"), "Địa chỉ: 12 Nguyễn
  Trãi" (thiếu chữ "đường") và tên gõ chữ thường sau "Họ và tên:". Chỉ che phần nhỏ nhất; xã, phường, huyện, tỉnh giữ lại. Phải có dấu hiệu đang
  ghi địa chỉ thì mới che, nên tên toà án, cơ quan và điều khoản về "thôn, xã" không bị đụng (thử trên toàn bộ kho Pháp Điển HTML ngày 23/12/2026).
  Cũng che căn hộ, phòng, toà nhà, chung cư sau chữ "Địa chỉ", và tên có dấu nháy ("H'Hen Niê").
  `pii.mask` không che mục đích vay và tên ngân hàng trong hợp đồng người dùng tự tải lên.
  Test: dựng mỗi loại bằng giá trị giả rồi `pii.mask`, `leaked()` phải rỗng với tên và các loại số.
- **Rà soát bản này:**
  1. **Che ngay trên trình duyệt:** mọi ô `dinh_danh: true` có `nhan_che` (họ tên, năm sinh, căn cước, địa chỉ, điện thoại, số tài khoản, ngân
     hàng, nơi ký) được thay bằng nhãn (`[CA_NHAN_1]`, `[NAM_SINH_1]`…) khi dựng bản gửi (`banGui`). Mỗi ô một nhãn, hai bên trùng họ tên vẫn là hai
     nhãn. Bảng nhãn chỉ ở trình duyệt, dùng để hiện lại giá trị thật trong kết quả.
     Mục đích vay (`nhan_che: quy_tac`) vẫn gửi nguyên chữ vì cần để rà soát; chỗ nào trong đó trùng giá trị của ô định danh thì cũng thành nhãn.
     Bấm nút thì hỏi trước, chưa gửi gì; câu báo kể các ô được thay, nói giá trị thật ở lại trình duyệt, và nói rõ ô Mục đích vay vẫn được gửi.
     Bấm [Đồng ý, gửi rà soát] mới gửi, mỗi lần gửi đều hỏi: `POST /review/prepare` với `text` là các dòng của bản đang xem đã thay nhãn (trừ dòng
     "Mẫu nháp"). Không dùng `/review/intake` (ngưỡng 800 ký tự, ba cờ).
     **Lớp thứ hai:** `/review/prepare` vẫn luôn chạy `pii.mask`, không phụ thuộc `DOC_REVIEW_PII_MASK`; nhãn có sẵn được giữ nguyên và nhãn mới
     đánh số tiếp theo. Máy chủ chỉ lưu bản đã che 30 phút.
     Mẫu không nói rõ ô nào phải che (vd backend cũ hơn frontend) thì không dựng bản gửi, không hiện nút.
     Bản lưu trong tab từ trước khi có cách này không có bản gửi, nên không hiện nút; bấm [Sửa thông tin] rồi tạo lại.
  2. **Ở lại trang chat:** hiện `PrepareCard` có sẵn ngay dưới thẻ file của văn bản đó. Người dùng xác nhận **loại hợp đồng, "Bạn là
     bên nào?", ngày ký** (và giai đoạn hợp đồng nếu bật `DOC_REVIEW_REMEDIES`). Loại và bên chọn sẵn theo thẻ soạn, sửa
     được. Bấm [Rà soát] mới chạy; [Huỷ] thì tiêu điểm về thẻ file.
  3. Chạy `/api/review` (máy chủ: `/review/analyze`) với `draft_id`; tiến trình hiện trong chat (`ReviewProgressCard`).
  4. **Kết quả là tin nhắn `review_result` trong cùng cuộc trò chuyện** (bản đã che, trình duyệt thay lại giá trị thật).
     "Xem đầy đủ" mở kết quả ở trang `/review`. Lần rà soát được lưu vào lịch sử rà soát (bản đã che), xoá được **riêng**: xoá văn bản
     không xoá lần rà soát, hộp xác nhận xoá nói rõ điều này.
  - Chạy được khi `NEXT_PUBLIC_REVIEW_CHAT_INTAKE` tắt. `GET /drafting/types/{ma}` trả `ra_soat` là mã loại bên bộ rà soát khi bật
    `DOC_REVIEW_V2` và bộ rà soát hỗ trợ loại đó; `null` thì không có nút.
  - Mã đó lấy từ khoá `scope` của mẫu: `xac_nhan_no` khai `scope: vay`, nên được rà soát như hợp đồng vay. `uy_quyen_don_gian` không khai `scope` vì **bộ rà soát chưa có
    loại uỷ quyền**: `ra_soat` là `null`, thẻ không có nút [Rà soát bản này], và không gán tạm vào loại khác. `ban_xe` cũng chưa có nút.
- **Tuỳ chọn sau v1:** lưu thông tin của chính người dùng ở `localStorage` khi họ tích chọn, kèm nút xoá.

## 6. Khai báo loại (`types/<ma>.yaml`)

Bản đầy đủ: `services/drafting/types/vay.yaml`. Rút gọn:

```yaml
ma: vay
ten: hợp đồng vay tiền
phien_ban: 1
ai_doi_chieu: {ngay: …, nguon: […]}      # AI đã so từng điều khoản với nguyên văn luật, bảng ở doi-chieu/<ma>.md
chu_du_an_duyet: null                    # {ten: Nguyễn Đức Hải, ngay}: chủ dự án đã đọc mẫu và bảng đối chiếu, đồng ý cho dùng thử
nguoi_duyet: null                        # {ten, chuyen_mon, ngay}: người có chuyên môn luật; không ghi tên AI
scope: vay                               # có → vai_tro lấy từ scopes/vay.yaml; loại chưa có scope thì khai vai_tro tại đây
can_cu: [{so_hieu: 91/2015/QH13, dieu: 463, mapc: "…"}]
hinh_thuc: {cong_chung: chua_xac_minh, tu_ngay: null, den_ngay: null}
ghi_chu_the: ["…"]                       # câu hiện ở đầu thẻ
truong:
  - {id: so_tien, ten: Số tiền vay, kieu: tien, nhom: Khoản vay, bat_buoc: true, dinh_danh: false}
  - {id: co_lai, kieu: chon, suy_tu: {co: lai_suat}, lua_chon: [{ma: khong, ten: Không tính lãi}, {ma: co, ten: Có tính lãi, giai_thich: "…"}]}
  - {id: lai_suat, ten: Lãi suất, kieu: phan_tram, khi: {bang: {co_lai: co}}, tran_tu_rule: LAI_SUAT_VAY_TRAN}
  - {id: bao_truoc_ngay, kieu: so, in_ra: {co: "ít nhất {gia_tri} ngày", trong: "một thời gian hợp lý"}}
  - {id: vay_ho_ten, ten: Họ và tên, kieu: chu, bat_buoc: true, dinh_danh: true, nhan_che: CA_NHAN, ben: ben_vay, tu_bo_nho: ho_ten}   # ô định danh thiếu nhan_che thì không nạp được
van_ban: {quoc_hieu: ["…"], tieu_de: HỢP ĐỒNG VAY TIỀN, mo_dau: "…", sau_cac_ben: "…"}
dieu_khoan:                              # một điều có nhiều khoản; `khi` đặt ở từng khoản
  - tieu_de: Lãi
    khoan:
      - {id: 4a, khi: {bang: {co_lai: khong}}, noi_dung: "Khoản vay này không tính lãi."}
      - {id: 4b, khi: {bang: {co_lai: co}, khac: {cach_tra: hang_thang}}, noi_dung: "Lãi suất vay là {lai_suat}%/năm…"}
```

- `khi` chỉ có `co`, `trong`, `bang`, `khac`; nhiều phép trong một `khi` là "và". Không có biểu thức tự do, không `eval`. Ô đang ẩn coi như trống.
- Ô: `khi` để ẩn hiện, `suy_tu` chọn sẵn theo ô khác, `mac_dinh_gia_tri` là gợi ý, `nhac_trong`/`nhac_qua_khu` chỉ nhắc chứ không chặn,
  `tu_ngay` để hiện ngày đến hạn dự kiến, `in_ra` là chữ thay thế khi có giá trị hoặc khi trống.
- `tinh: {hieu: [a, b]}`: ô app tự tính a − b, chỉ hiện, không nhập; ra 0 thì coi như trống. `khong_qua`: lớn hơn ô kia thì chặn. `chi_nhan_ngay`: `da_qua`
  hoặc `tu_hom_nay`. `toi_thieu`: số nhỏ nhất. `nhac_khi`: câu nhắc có một điều kiện (`truoc_ngay`, `tu_moc`, `qua_nam`, `lai_vuot`), không chặn.
  `nhac_qua_khu_bat`: câu thay cho `nhac_qua_khu` khi loại nêu trong đó đang bật.
- `toi_da`: số lớn nhất. `trong_thang: 12`: ngày không quá 12 tháng kể từ hôm nay. `nhac_chua_18`: câu nhắc tuổi riêng của ô năm sinh;
  `chan_chua_15`: câu chặn khi năm sinh cho thấy chắc chắn dưới 15 tuổi.
- Lựa chọn: `chan` là chọn thì không tạo được, hiện câu này; `in_ra` là chữ in vào văn bản (bắt buộc với ô được dẫn trong điều khoản); `ngan` là chữ
  trong tên văn bản đã lưu.
- `xet_chu`: ô chữ tự do được xét ngay trên trình duyệt khi gõ (`draft-chu.ts`), không gửi đi. `bo_qua` bỏ các cụm vô hại ra trước ("bưu kiện", "xe
  đạp"), `chan` không cho tạo, `nhac` chỉ nhắc. Từ gõ không dấu cũng khớp; cụm có `can_dau` chỉ xét khi câu có dấu.
- `van_ban`: `cac_ben` thay phần thông tin hai bên dựng sẵn; `ky` chọn ai ký; `truoc_ky` là dòng trên chữ ký; `cach_in` là lời nhắc cạnh nút Tải Word, không
  in ra; `gon` là bố cục một trang A4 (cỡ 12, chừa chỗ cho lời chứng). Mẫu không khai các khoá này thì văn bản in ra như trước
  (`frontend/tests/draft-khong-doi.test.ts` giữ vân tay của `vay`, `xac_nhan_no`).
- `noi_dung` chỉ có `{truong}`, `{truong|bang_chu}` và `{khoan:<mã>}` (in số thứ tự khoản, vd 2.2; khoản được dẫn phải luôn hiện). Giá trị chèn vào là **chữ thuần**: không diễn giải `{…}`, HTML hay Markdown có trong giá trị.
- Trường trống → dòng chấm dài theo loại ô (`cham()` trong `draft-build.ts`; mỗi dấu "…" rộng khoảng 4,6 mm trên Word cỡ 13): căn cước 16 dấu,
  đủ 12 số cách nhau 6 mm; số tài khoản 20; điện thoại 14; năm 6; họ tên và địa chỉ 28, gần hết dòng 160 mm; ô chữ nằm giữa câu 20. Màn hẹp cắt
  dòng chấm ở mép phải thay vì xuống dòng. Mẫu `vay` luôn đủ 9 điều nên chỗ dẫn "Điều 4" không lệch; số khoản đánh sau khi lọc điều kiện.
- `frontend/tests/draft-template.test.ts` dựng mọi tổ hợp: không điều rỗng, dẫn đúng điều, không khoản mâu thuẫn, ô nào đang hiện cũng có tác dụng.
- `hinh_thuc` có ngày hiệu lực vì yêu cầu công chứng đổi từ 01/01/2027 (Luật 04/2026/QH16).
- Loader từ chối: trường dùng mà không khai, vai trò không có trong `scopes` (khi có khai `scope`), `tran_tu_rule` không tồn tại, thiếu
  `can_cu`.
- Bản đã tạo giữ `phien_ban` của mẫu và các khối đã dựng: mở lại, tải Word luôn dùng khối đã lưu, không dựng lại theo mẫu mới. Mẫu đổi
  thì chỉ khi bấm [Sửa thông tin] mới báo "mẫu đã cập nhật"; phiên bản tạo ra sau đó dùng mẫu mới, bản cũ giữ nguyên. Trường
  không còn trong mẫu mới thì nêu tên trường, không lặng lẽ bỏ.

### Ba mức sẵn sàng của mẫu

| Mức | Điều kiện | Được làm gì |
|---|---|---|
| `nhap` | chưa đối chiếu | Chỉ chạy ở máy phát triển |
| `thu_nghiem` | có `ai_doi_chieu` và `chu_du_an_duyet`, đạt `05-eval.md` | Demo, bảo vệ đồ án, nhóm dùng thử được mời; thẻ, bản xem trước **và file Word** ghi "Mẫu thử nghiệm, chưa được người có chuyên môn luật duyệt" |
| `da_duyet` | có thêm `nguoi_duyet` | Mở cho mọi người dùng, bỏ dòng trên |

Mức do code suy từ ba trường trên, không ghi tay. Đổi `phien_ban` thì xoá cả ba trường và làm lại.

## 7. Dựng và xuất

- Một bộ dựng duy nhất ra danh sách khối (`quoc_hieu`, `tieu_de`, `doan`, `ben`, `muc`, `dieu`, `khoan`, `noi_ngay`, `ky`); xem trước và Word cùng đọc danh sách đó nên
  không lệch nhau.
- `noi_ngay` (dòng địa danh, ngày tháng, từ `truoc_ky`): canh phải, ngay trên chỗ ký, cách phần trên một dòng, không chèn dấu cách. Chỗ ký có hai hàng: hàng đầu là
  vai, lời dặn, câu xác nhận; hàng sau là tên, nên tên hai bên luôn thẳng hàng. `vay` và `xac_nhan_no` ghi nơi, ngày ký ở câu mở đầu nên không có dòng này (chủ dự án chốt 26/12/2026).
- Word: thư viện npm `docx` (tạo file từ code), import động. Trước khi thêm: kiểm giấy phép, kích thước gói, chạy trong
  trình duyệt. Khổ A4, Times New Roman 13, có quốc hiệu, chỗ ký hai bên; điều cuối luôn cùng trang với chỗ ký.
  `docx` 9.19.0, giấy phép MIT, chunk riêng 98 KB gzip, chỉ tải khi bấm [Tải Word].
- Mẫu chưa `da_duyet`: dòng "Mẫu nháp, …" (`nhap`) hoặc "Mẫu thử nghiệm, chưa được người có chuyên môn luật duyệt" (`thu_nghiem`) ở đầu bản xem trước và ở đầu mọi trang Word.
- Số tiền bằng chữ viết bằng code, có test (0, lẻ, linh/mốt/lăm, hàng tỷ).
- Tên file: `Hop dong vay tien 23-12-2026.docx`, không có tên người; thuộc tính của file cũng không có.
- Word tạo từ khối của phiên bản đang xem, ở trình duyệt, kể cả với văn bản đã lưu vào tài khoản.
- Cuối bản xem trước (không in vào Word): "Bản nháp để tham khảo. Đọc kỹ trước khi ký."

## 8. Kiểm trường

Kiểm ở trình duyệt bằng khai báo từ máy chủ. Hai mức:
- **Chặn:** thiếu trường bắt buộc; số tiền ≤ 0; ngày trả trước ngày vay; lãi vượt trần; số căn cước không đủ 12 chữ số
  (cho phép bỏ trống).
- **Nhắc:** chưa có số giấy tờ của một bên; số tiền lớn mà trả tiền mặt; thuê nhà không ghi tiền cọc trả lại khi nào.

Lãi nhập theo tháng → code đổi ra năm (×12), hiện cả hai. Trần lấy qua `GET /drafting/types/{ma}` từ `rules/dan_su.yaml`.

## 9. Cờ

| Biến | Bật cái gì |
|---|---|
| `DRAFTING` | `intent.py` trong `/rag/stream`, `/rag/chat`; endpoint `/drafting/*` |
| `DRAFTING_USERS` | uid Firebase được soạn, cách nhau dấu phẩy. Rỗng = không ai; đúng một dấu `*` = mọi người; `*` lẫn với uid thì chỉ tính các uid ghi rõ. Xem dưới bảng |
| `DRAFTING_TYPES` | Danh sách mã loại được bật, vd `vay,xac_nhan_no`. Rỗng → chỉ loại `da_duyet`. Loại `thu_nghiem` phải ghi rõ mã ở đây; loại `nhap` không bật được khi chạy production |
| `DRAFTING_ALLOW_NHAP` | Chỉ ở máy phát triển: cho chạy mẫu mức `nhap` đã ghi mã ở `DRAFTING_TYPES`. Không có trong `docker-compose.prod.yml` (test giữ) |
| `DRAFTING_HUONG_DAN` | Hướng dẫn cho loại chưa có mẫu (`services/drafting/huong_dan.yaml`). Chỉ hiện mục đã có `chu_du_an_duyet` và chưa hết hạn; mục khác thì câu trả lời như khi tắt cờ. Mặc định tắt |
| `NEXT_PUBLIC_DRAFTING` | Giao diện thẻ. Cần `DRAFTING` ở backend |
| `DRAFTING_IMPORT` | Sửa nội dung file không do VNLaw tạo, gửi vào ô chat (`10-sua-file-tai-len.md`). Mặc định tắt; tắt thì file loại này đi rà soát như trước |
| `DRAFTING_STORAGE` | Cho **ghi** văn bản vào tài khoản (mục 12). Mặc định tắt. Tắt thì chỉ chặn ghi mới; xem, xoá vẫn chạy, kể cả khi `DRAFTING` tắt |
| `DRAFTING_STORAGE_USERS` | uid Firebase được phép lưu, cách nhau dấu phẩy; rỗng = không ai |
| `DRAFTING_STORAGE_CONTACT_NAME`, `DRAFTING_STORAGE_CONTACT_EMAIL` | Người chịu trách nhiệm, hiện trong câu đồng ý. Thiếu thì không lưu |
| `DRAFTING_STORAGE_KEYS` | Không phải cờ: khoá mã hoá, dạng `<mã khoá>:<32 byte base64>`, nhiều khoá cách nhau dấu phẩy. Bí mật, không có giá trị mặc định, không ghi log |

`DRAFTING_STORAGE` không cần cờ frontend riêng: giao diện hỏi `GET /drafting/storage`.

**Người ngoài `DRAFTING_USERS`**, trên cùng bản build có `NEXT_PUBLIC_DRAFTING=1`:

- Backend dừng ở `flags.cho(uid)` trước mọi bước nhận diện: câu trả lời và các lời gọi giống hệt lúc tắt `DRAFTING`, không thêm lời gọi mô hình. `/drafting/types/{ma}` trả 404.
- `GET /drafting/storage` có `soan: true` chỉ khi được soạn; người khác nhận đúng trả lời như khi tắt cờ. Giao diện dựa vào đó: không vẽ thẻ, không gửi `ho_tro_the`,
  thẻ cũ trong đoạn chat chỉ còn là chữ. Trình duyệt nhớ lần trả lời gần nhất (`localStorage`, khoá `draft-quyen:<uid>`, chỉ có chữ `soan` hoặc `van`, xoá khi đăng xuất hoặc đổi người) để mất mạng thì
  người được soạn không mất thẻ, người khác không thấy mục lạ.
- Người đã rời danh sách: "Văn bản của tôi" vẫn mở, tải, xoá được; không sửa, không lưu mới. Mẫu của đúng văn bản đó vẫn đi kèm để dựng lại. Bản chưa lưu còn trong thẻ trình
  duyệt thì không mở lại được từ chat.
- File JavaScript của trang vẫn chứa mã phần soạn thảo: ai mở công cụ của trình duyệt đọc được chữ trong đó, nhưng không lấy được mẫu và không chạy được.

Nối đủ vào `docker-compose.prod.yml` và `frontend/Dockerfile`; mở rộng `test_flags_wiring.py` cho các cờ này.
Backend bật mà frontend tắt: sự kiện `draft` bị bỏ qua làm câu trả lời trống → backend chỉ trả `draft` khi request có
`ho_tro_the: true` do frontend mới gửi.

Lượt ra thẻ vẫn trừ một câu vào `DAILY_QUESTION_CAP` như mọi lượt chat (`question_quota` chạy trước khi biết nhánh): chấp nhận
ở v1. Bấm nút trên thẻ, `GET /drafting/types/{ma}` không trừ.

## 10. An toàn

- Tin nhắn người dùng là dữ liệu trong prompt tầng 2: bọc thẻ ngẫu nhiên như `_doc_tag`.
- Không dùng `dangerouslySetInnerHTML` cho bản xem trước.
- Log chỉ có nhánh, mã loại, tầng quyết định, số lượt; không có nội dung tin nhắn.
- Log của phần lưu trữ chỉ có thao tác, mã loại và mã lỗi; không có mã văn bản, tên, giá trị, nội dung. Khoá mã hoá không vào log,
  thông báo lỗi hay `GET /drafting/storage`.

## 11. Khung xem trước (bước 4)

- Một trạng thái duy nhất cho khung bên phải, `{ loai: "can_cu" | "van_ban", … } | null`, thay `selectedPassages`: mở cái này thì cái kia đóng.
  Bấm chip căn cứ khi đang xem văn bản → chuyển sang căn cứ; thẻ file mở lại văn bản. Đổi đoạn chat thì đóng khung.
- `SidePanel` lấy vị trí của `PassagePanel`; nội dung của `PassagePanel` giữ nguyên. Khung văn bản rộng `min(44rem, 50vw)`, cột chat giữ ít nhất 22rem. Dưới 1024px
  thì khung văn bản toàn màn hình; khung căn cứ giữ mốc 768px như cũ. Chỉ dựng **một** bản trong DOM, chọn bằng bề ngang.
- Thanh trên: tên, chọn phiên bản ("Bản 2, 23/12/2026 14:30"), [Tải Word], [Sửa thông tin], [Rà soát bản này] khi có `ra_soat`, [Đóng].
  Hẹp thì các nút tự xuống hàng thứ hai, không dùng menu "…". Mọi nút áp cho **phiên bản đang xem**.
- Dưới các nút: "In 2 bản, hai bên ký nháy từng trang và ký tên ở trang cuối." Đây là **lời khuyên** để tránh bị thay trang, không phải điều luật
  bắt buộc; không viết thành "phải" và không gắn căn cứ luật.
- Xem trước và Word cùng đọc danh sách khối của mục 7, không có bộ dựng thứ hai.
- [Cập nhật] luôn thêm phiên bản mới, không ghi đè. Không đổi giá trị nào thì không tạo bản mới.
- Tiêu điểm: mở bằng thao tác của người dùng thì tiêu điểm vào tiêu đề khung; Esc và [Đóng] trả tiêu điểm về thẻ file (thẻ không còn thì
  về ô nhập). Toàn màn hình là hộp thoại (`role="dialog"`, `aria-modal`, giữ tiêu điểm bên trong); dạng cột bên phải là `aside` có nhãn,
  không giữ tiêu điểm.
- [Sửa thông tin] ở dạng toàn màn hình thì đóng khung rồi đưa tiêu điểm tới thẻ điền.
- [Rà soát bản này] theo mục 5; `PrepareCard` hiện dưới thẻ file.
- Tắt `NEXT_PUBLIC_DRAFTING` thì khung căn cứ hiện và chạy như hiện tại.

## 12. Lưu trữ (bước 4b, cờ `DRAFTING_STORAGE`)

**Quyết định 26/12/2026 của chủ dự án: không dùng phần này.** Hệ thống không lưu văn bản; người dùng giữ file Word (mục 13). Code giữ nguyên, cờ tiếp tục tắt.

Chốt 23/12/2026. Mặc định văn bản chỉ ở trình duyệt. Người dùng tự bấm lưu, từng văn bản một; không có lựa chọn "luôn lưu".

**Lưu gì**
- Chỉ giá trị các ô: ô định danh **của chính người dùng** và ô không định danh (số tiền, ngày, lãi suất, các lựa chọn). Kèm vai trò, phiên bản mẫu, vân tay mẫu.
- **Không lưu thông tin nhận dạng của bên kia**, không lưu bản chữ đã dựng, không lưu Word. Trình duyệt bỏ các ô đó trước khi gửi; máy chủ kiểm lại và từ chối
  (422 `ben_kia`) nếu còn, kể cả khi ô trống. Chưa rõ người dùng là bên nào thì từ chối.
- **Vai cố định theo văn bản.** Bản mới có vai khác bản trước → 409 `doi_vai`; không đọc được vai của bản trước → 409 `khong_ro_vai`. Cả hai đều không ghi gì.
  Giao diện báo "Bạn đã đổi vai của mình, nên cần lưu thành văn bản mới" và hỏi đồng ý lại.
- Mỗi ô `dinh_danh: true` phải khai đúng một trong `ben` (ô nằm trong phần thông tin của bên đó) hoặc `cua` (ô ở phần khác): mã một bên, hoặc `ca_hai` khi ô có
  thể nhắc tới cả hai bên và không bao giờ lưu. Thiếu thì mẫu không nạp được. Mẫu vay: `so_tai_khoan`, `ngan_hang` là của bên vay; `muc_dich`, `noi_ky` là `ca_hai`.
- Ô gõ chữ tự do hoặc số giấy tờ phải là `dinh_danh`. Máy chủ kiểm dạng từng ô, nên chữ không lọt được vào ô số, ngày, lựa chọn.
- Người dùng tự gõ thông tin người khác vào ô của chính mình (vd địa chỉ) thì máy chủ không phát hiện được.

**Mở lại**
- Ô của bên kia để trống, có dòng "Thông tin của bên kia không được lưu, bạn điền lại giúp mình". Trình duyệt này còn bản đầy đủ thì dùng bản đó.
- `mau_da_doi: true` khi phiên bản hoặc vân tay mẫu khác lúc lưu: báo rõ, không âm thầm dựng theo mẫu mới.
- Tên hiển thị do máy chủ ghép: "Giấy xác nhận nợ, 30.000.000 đồng, 23/12/2026" (loại, `so_tien`, ngày lưu). Không đặt tên riêng được.

**Đồng ý**: nguyên văn ở `services/drafting/dong_y.yaml`, `GET /drafting/storage` trả về kèm tên và email người chịu trách nhiệm lấy từ cấu hình. Hỏi mỗi
văn bản mới một lần; bản sửa không hỏi lại, trừ khi câu hỏi đã đổi phiên bản. Bản ghi giữ thời điểm, phiên bản và vân tay của câu đã hiện.

**API** (`services/drafting/luu_api.py`), mọi route dùng `require_login`, không nhận uid từ client, trả `Cache-Control: private, no-store`:

| Route | Việc |
|---|---|
| `GET /drafting/storage` | `{ghi_duoc, con_van_ban, dong_y}`, thêm `soan: true` và `loai` (loại đang bật: mã, tên, một dòng giải thích) cho người được soạn (mục 9). `con_van_ban: null` khi không đọc được Mongo. `dong_y: null` khi `ghi_duoc: false` |
| `GET /drafting/docs?truoc=…` | 50 văn bản một trang, mới trước; `tiep: null` là hết |
| `POST /drafting/docs` | `{loai, phien_ban_mau, vai_tro, v, ma_the, dong_y}`. `ma_the`: UUID của thẻ; gửi lại lần hai → 409 `da_luu` kèm `id` |
| `POST /drafting/docs/{id}/versions` | `{phien_ban_mau, vai_tro, v, so_hien_co}`. Lệch số phiên bản → 409 `ban_cu`, không ghi đè. Khác vai → 409 `doi_vai` / `khong_ro_vai` |
| `GET /drafting/docs/{id}` | Mọi phiên bản, mỗi bản có `v`, `vai_tro`, `mau_da_doi`, `o_khong_luu`. Kèm `mau`: khai báo hiện tại để dựng lại, có cả khi đã tắt `DRAFTING` |
| `DELETE /drafting/docs/{id}`, `DELETE /drafting/docs` | Xoá một; xoá tất cả |

- `ghi_duoc` cần đủ: `DRAFTING`, uid nằm trong `DRAFTING_USERS`, `DRAFTING_STORAGE`, khoá đúng dạng, tên và email liên hệ, uid nằm trong `DRAFTING_STORAGE_USERS`. Thiếu thì chỉ chặn ghi (503);
  danh sách, mở, xoá luôn chạy. Lúc khởi động, log nêu **tên** biến còn thiếu.
- Văn bản của người khác và văn bản không tồn tại trả 404 như nhau.
- Lỗi trả câu cố định, chỉ nêu mã ô có trong mẫu, không bao giờ nhắc lại giá trị. Không dùng mô hình pydantic: lỗi 422 mặc định của FastAPI chép lại giá trị.
- Giới hạn: thân 64 KB, 50 phiên bản một văn bản, 200 văn bản một tài khoản. Vượt thì báo rõ, không cắt bớt.

**Bản ghi**

```
drafting_docs:    {_id, user_id, ma_the, loai, tao_luc, sua_luc, so_phien_ban, dong_y: {luc, phien_ban, bam},
                   phien_ban: [{so, luc, phien_ban_mau, khoa, nonce, ma: <mã hoá {vai_tro, v, mau}>}]}
drafting_deleted: {_id: mã văn bản đã xoá, luc}
```

- AES-256-GCM (`cryptography`), nonce ngẫu nhiên mỗi lần ghi. Dữ liệu xác thực gồm uid, mã văn bản, số phiên bản, loại: chép bản mã sang chỗ khác thì không giải được.
- `DRAFTING_STORAGE_KEYS`: khoá đầu để ghi, các khoá sau chỉ để đọc, nhờ đó đổi khoá được. Có một khoá sai dạng thì không ghi. **Mất khoá là mất mọi văn bản đã lưu**;
  danh sách vẫn đủ mục (`mo_duoc: false`, tên không có số tiền) và xoá vẫn chạy.
- Máy chủ giữ khoá nên **vẫn đọc được**: không ghi "chỉ bạn đọc được".
- Chat, agent, bộ nhớ không có đường tới hai bảng này: chỉ `luu.py`, `luu_api.py` dùng (có test quét mã nguồn).

**Xoá và sao lưu**
- Xoá là xoá hẳn mọi phiên bản, không có thùng rác. Mã văn bản được ghi vào `drafting_deleted` **trước** khi xoá.
- `scripts/backup.sh` loại mọi bảng `drafting_*`. `scripts/backup_drafting.sh` sao lưu riêng, không giữ bản nào quá 14 ngày, chạy bù khi máy bật lại.
- `scripts/restore_drafting.sh` chỉ đưa về những văn bản không có trong `drafting_deleted`, không ghi đè văn bản đang có. Giới hạn: mất cả cơ sở dữ liệu thì
  những lần xoá sau bản sao lưu mới nhất không còn dấu vết.
- Xoá đoạn chat có thẻ file trỏ tới văn bản còn lưu → [Xoá cả văn bản] / [Giữ văn bản] / [Huỷ]. Xoá văn bản trước, chat sau; văn bản xoá lỗi thì giữ chat và báo.
- Xoá tài khoản: app chưa có, làm PR riêng. Văn bản lâu không mở: chưa tự xoá.

**Trang "Văn bản của tôi"** (`/documents`, PR 4b.2; từ 29/12/2026 là một khối trong trang "Lịch sử soạn thảo", mục 14): hiện khi `ghi_duoc` hoặc `con_van_ban` khác `false`, kể cả khi tắt cờ; không thì gõ thẳng địa chỉ cũng chỉ được đưa về `/chat`, trang không nhắc gì tới văn bản. Mỗi dòng [Mở], [Sửa], [Tải Word], [Xoá];
đầu trang [Xoá tất cả] và câu về bản sao lưu 14 ngày. [Sửa] mở đoạn chat đã tạo ra văn bản; đoạn đó đã xoá thì mở
đoạn mới có thẻ điền sẵn. Địa chỉ trang chỉ có mã thẻ và số phiên bản.

**Ở trình duyệt** (`frontend/src/lib/draft-luu.ts`)
- `phanLuu` (`draft-build.ts`) lọc ô ngay lúc tạo phiên bản, cùng luật với `chu_cua` ở máy chủ. Có một ô không rõ của ai thì không có nút lưu cho cả văn bản.
- `ma_the` là mã thẻ soạn, chỉ khác hai số cuối khi một thẻ có nhiều văn bản (đổi vai). Nhờ đó tìm được văn bản của một đoạn chat từ máy khác mà không ghi gì vào chat.
- Mất mạng sau khi máy chủ đã lưu: lần bấm sau nhận `da_luu` hoặc `ban_cu`, giao diện đối chiếu nội dung và nối lại, không tạo bản thứ hai.
- Chỉ điền lại ô của bên kia thì phần được lưu không đổi, nên vẫn ghi "Đã lưu".
- Đăng xuất, đổi tài khoản (`lib/chu-phien.ts`, `hooks/useAuth.tsx`): xoá `draft:`, `draft-doc:`, `review-map:` và dựng lại cả trang, nên thứ nằm trong bộ nhớ trang
  cũng mất. Việc còn chạy dở của người trước không ghi thêm được.

## 13. File Word giữ ở máy người dùng (26/12/2026)

Chủ dự án chốt: hệ thống không lưu văn bản. File Word trên máy người dùng là bản duy nhất, và mở lại được để sửa.

**Tự tải** (`draft-docx.ts` `taiWord`, `chat/page.tsx` `tuTai`)
- Tạo, cập nhật, sửa bằng lời hay hoàn tác xong đều tự tải bản mới. Tên file: loại, ngày, số bản (`hop-dong-thue-nha-2026-12-26-ban-2.docx`), không có tên người.
- Trình duyệt không báo cho trang biết đã chặn hay chưa. Trang coi là có thể bị chặn khi cú bấm gần nhất đã hết hiệu lực (`navigator.userActivation`) hoặc tạo file lỗi: báo rõ, đổi
  nút [Tải Word] thành nút chính. Thư viện `docx` được nạp sẵn khi mở thẻ để file ra ngay sau cú bấm.

**Dữ liệu trong file** (`draft-tep.ts`)
- Nằm ở thuộc tính riêng của tài liệu (`docProps/custom.xml`, tên `vnlaw_du_lieu_001`…): không hiện khi đọc hay in, Word giữ lại khi lưu. **Không mã hoá**: ai có file đều lấy ra được, nên cạnh nút tải có
  câu nhắc cẩn thận khi gửi.
- Gồm loại, phiên bản mẫu, vai của người dùng, số bản, giờ tạo, giá trị các ô, vân tay phần chữ.
- Chỉ cất ô đang hiện và **có trong văn bản** (in ra, hoặc quyết định câu nào được in). Ba ô chỉ để kiểm trên thẻ thì không cất, mở lại phải chọn lại: `chu_xe`, `vuong_mac` (bán xe),
  `thu_lao` (uỷ quyền).

**Mở lại**
- [Mở file đã tải] ở danh sách [Soạn văn bản] và ở thẻ văn bản cũ. Đọc bằng code trong trình duyệt; máy chủ chỉ nhận mã loại để trả mẫu. Tên file không được ghi ở đâu.
- Giới hạn 5 MB, mỗi phần giải nén tối đa 20 MB.
- Vân tay phần chữ khác thì báo file đã sửa bằng Word rồi mới mở. Chỉ so phần thân, bỏ qua khoảng trắng; sửa đầu trang, chân trang hay định dạng thì không báo.
- Mẫu khác phiên bản thì hỏi trước khi dựng theo mẫu mới.
- Không có dữ liệu, hỏng, sai vân tay, có ô hoặc vai lạ thì từ chối. Vân tay chỉ để phát hiện hỏng hay sửa, **không phải chữ ký**: người cố ý vẫn làm giả được, nên mọi giá trị vẫn qua `kiem()` như khi gõ.

**Trước khi rời** (`chua-tai.ts`): còn thẻ đang điền dở, hoặc bản mới nhất chưa tải, thì trình duyệt hỏi khi đóng tab hoặc tải lại, và có hộp hỏi khi đăng xuất. Tải lại trang không mất dữ liệu nhưng
trình duyệt không phân biệt được với đóng tab.

## 14. Lịch sử soạn thảo (29/12/2026)

**Quyết định 29/12/2026 của chủ dự án:** chỉ ghi đã tạo **loại văn bản nào, lúc nào**. Không lưu nội dung, không lưu file. `DRAFTING_STORAGE` tiếp tục tắt; không dùng `luu.py`, không có
bảng mới. Mục 13 vẫn đúng: file Word trên máy người dùng là bản duy nhất.

**Dữ liệu** nằm ngay trên thẻ file trong đoạn chat (`DraftFile`, `frontend/src/lib/drafting.ts`), lưu bằng PATCH đoạn chat như trước:

| Trường | Khi nào ghi |
|---|---|
| `tao_luc` | ISO, UTC. Lần tạo đầu tiên; sau đó không đổi |
| `sua_luc` | ISO, UTC. Mỗi lần có thêm phiên bản: cập nhật, sửa bằng lời, hoàn tác |
| `mo_lai: true` | Mở từ file đã tải, hoặc từ văn bản lưu theo cờ cũ. Không phải tạo mới nên không có `tao_luc`, và chưa cập nhật lần nào thì không có dòng trong lịch sử |

- Giờ lấy từ máy người dùng: máy sai giờ thì lịch sử sai theo.
- Tạo lỗi thì gỡ bản và ghi lại tin nhắn như trước, vì máy chủ có thể đã nhận rồi mới mất trả lời. Mất mạng hẳn ngay lúc đó thì lần ghi lại cũng lỗi: dòng thừa (nếu có) còn tới lần lưu kế tiếp của
  đoạn chat.
- `historyForLLM` bỏ ba trường này trước khi gửi, nên giờ không vào prompt, bộ nhớ dài hạn hay bộ đệm ngữ nghĩa.
- Câu trả lời về muộn không ghi đè giờ sửa bằng bản chụp cũ (`keepCards`).

**`GET /api/drafting/history`** (route Next.js, đọc thẳng bảng đoạn chat): uid từ token đã xác minh, lọc theo `user_id`, projection chỉ lấy `_id` và `messages.draft_file`.
Trả `{lich_su: [{chat_id, id, loai, ten, tao_luc, sua_luc}]}`, mới tạo trước, tối đa 200 dòng, `Cache-Control: private, no-store`. `ten` tra theo mã ở `TEN_VAN_BAN` (`draft-lich-su.ts`, có test so với
`services/drafting/types/*.yaml`), không dùng chuỗi trong tin nhắn. Mã lạ hoặc sai dạng thì bỏ dòng, giờ sai dạng thì coi như không có giờ. **Thêm loại văn bản mới phải thêm tên vào `TEN_VAN_BAN`.**

**Trang `/documents`** đổi tên thành "Lịch sử soạn thảo", lối vào ở thanh bên hiện cho người được soạn (`duocSoan`) hoặc tài khoản còn văn bản đã lưu.
- Giờ Việt Nam. Thiếu giờ tạo thì ghi "Không rõ giờ tạo" và xếp cuối; không suy từ `updatedAt` của đoạn chat.
- [Mở đoạn chat] dùng `/chat?id=`; đoạn chat không có trong danh sách đang giữ thì tải lại một lần, vẫn không có thì báo.
- [Mở file đã tải] chuyển file sang trang chat qua bộ nhớ trang và mở vào đoạn chat mới. File và tên file không vào địa chỉ, `sessionStorage` hay request.
- Văn bản lưu theo cờ cũ nằm ở khối riêng "Văn bản của tôi" bên dưới, chỉ hiện theo điều kiện ở mục 12. Giữ tên này vì câu đồng ý đã duyệt (`dong_y.yaml`) nhắc tới nó.

**Xoá đoạn chat** thì dòng lịch sử mất theo. Đoạn chat có văn bản đã tạo thì luôn hỏi trước khi xoá, và hộp hỏi nói rõ điều này.

**Câu chữ:** mọi chỗ từng ghi "hệ thống không lưu văn bản" dùng chung `CHI_GHI`: "Hệ thống không lưu nội dung, chỉ ghi loại văn bản và thời điểm tạo."
