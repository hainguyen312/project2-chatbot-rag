# 03. Thiết kế

## 1. Luồng v2

```
 Người dùng                         Backend                                     Ra ngoài
 ──────────                         ───────                                     ────────
 tải file/link/chữ/ảnh ► (0) lấy chữ (giữ nguyên code hiện có; thêm ảnh JPG/PNG)
                       (0b) bản scan/ảnh: OCR giữ độ tin cậy + toạ độ từng dòng,
                            tìm vùng viết tay/đọc kém                         [code, local]
 ◄── danh sách vùng cần xác nhận (ảnh cắt + chữ OCR + ô sửa)
 xác nhận/sửa/bỏ qua ─► ghép chữ đã xác nhận vào văn bản, ghi trạng thái vùng
                       (1) chuẩn hoá + tách Điều/Khoản, giữ offset          [code]
                       (2) che dữ liệu cá nhân → văn bản đã che + bản đồ offset [code]
                       (3) bóc tách: loại HĐ (chính + phụ, mục 11: từ khoá trước, LLM sau;
                           không thuộc loại nào có bộ riêng → `khac` + tên gợi ý, mục 12),
                           các bên (vai trò), ngày ký,
                           các con số cần cho tầng luật, mỗi trường kèm câu trích ──► LLM (văn bản đã che)
                           code kiểm câu trích + tự đọc số từ câu trích       [code]
 ◄── "Bạn là bên nào?" (gợi ý sẵn), loại HĐ và ngày ký (sửa được)
 chọn bên, xác nhận ─► (4) TẦNG LUẬT: rule YAML so ngưỡng theo loại HĐ, bên, ngày ký [code]
                       (5) TẦNG DANH MỤC: checklist YAML theo loại HĐ (06-checklist.md)
                           LLM đề xuất thiếu/yếu + yếu tố thiếu + câu trích  ──► LLM
                           code định vị câu trích, kiểm yếu tố bằng regex theo vai trò [code]
                       (6) TẦNG BẤT LỢI: điều khoản bất lợi cho bên người dùng ──► LLM
                       (7) tra căn cứ cho (6) (tầng (4),(5) lấy căn cứ ghi sẵn `mapc` trong YAML,
                           không tra): vector_search, chấm lại ưu tiên văn bản
                           thuộc phạm vi loại HĐ (mục 11) + web có lọc        ──► Tavily (truy vấn đã che)
                           lọc/gắn cờ hiệu lực theo ngày ký                  [code]
                       (8) đối chiếu (verify_risks hiện có) + kiểm câu trích theo offset ──► LLM
                       (9) hướng xử lý theo pháp luật cho từng phát hiện (mục 15):
                           chọn biện pháp từ danh mục theo tầng + tình trạng HĐ [code],
                           câu sửa cho tầng bất lợi/danh mục                  ──► LLM
                      (10) gộp, khử trùng, xếp hạng                          [code]
                      (11) thay nhãn che bằng giá trị thật khi trả kết quả   [code]
 ◄── kết quả (SSE)
 hỏi tiếp ngay dưới tin nhắn kết quả ─► chat gắn review_id của cuộc trò chuyện: agent chat hiện có + tool
                           đọc điều khoản/phát hiện từ bản đã che đã lưu (mục 13)  ──► LLM (bản đã che)

 Vào từ ô chat (mục 14): file/link/chữ ─► (0) lấy chữ ─► nhận diện hợp đồng [code; LLM trên bản đã che khi chưa chắc]
 ◄── "Đây có vẻ là hợp đồng <loại>. Rà soát?" [Rà soát] / [Chỉ hỏi đáp]
 [Rà soát] ─► (1)… như trên; kết quả là một tin nhắn của bot trong cuộc trò chuyện
```

Hai lượt gọi API thay vì một, để người dùng chọn bên **trước** khi phân tích:

| Endpoint | Việc | Trả về |
|---|---|---|
| `POST /review/prepare` | (0)–(3) | `draft_id`, loại HĐ gợi ý (chính, phụ, độ tin cậy, câu trích), các bên (vai trò + nhãn che), ngày ký + câu trích, cảnh báo đọc file, `vung_can_xac_nhan` (nếu có bản scan/ảnh) |
| `GET /review/drafts/{draft_id}/regions/{rid}.jpg` | ảnh cắt một vùng (chỉ chủ draft, hết hạn cùng draft). ~~PNG~~: JPEG vì PNG của ảnh chụp nặng 5–11 MB/trang và nén chậm (đo 22/12/2026 trên 24 PDF P-030, JPEG 0,4–0,9 MB/trang) | JPEG |
| `GET /review/drafts/{draft_id}/regions/suggestions` | cờ `DOC_REVIEW_HANDWRITING_OCR`: gợi ý chữ VietOCR cho vùng chưa xác nhận (gọi sau khi hiện màn xác nhận, không chặn `prepare`) | `{goi_y: {id: {chu_may_doc, o_so, dien_san, doc_kem}}}`; `dien_san` có ở mọi ô đọc được (mục 9) |
| `POST /review/drafts/{draft_id}/regions` | nhận trạng thái từng vùng: `xac_nhan` / `sua` (kèm chữ) / `bo_qua` | văn bản sau ghép, chạy lại (1)–(3): như `prepare` với `draft_id` **mới** và `anh_xa` mới (che lại sau ghép) |
| `POST /review/analyze` | nhận `draft_id`, `party`, `contract_type?` (loại người dùng chọn/sửa), `signed_on?`, `save`, `save_original` → (4)–(11), SSE như hiện tại | `result` v2 |

Khi còn vùng ô số chưa xử lý (chưa xác nhận, chưa sửa, chưa bỏ qua), `analyze` vẫn chạy nhưng giao diện nhắc trước;
backend tự coi các vùng đó là "chưa xác nhận" (mục 9).

`draft` lưu tạm (TTL 30 phút) ở Mongo collection có TTL index, chỉ gồm văn bản **đã che** + bản đồ Điều/Khoản; bảng
ánh xạ nhãn → giá trị thật giữ ở bộ nhớ tiến trình theo `draft_id` (mất khi restart thì báo người dùng tải lại) hoặc
trả cho trình duyệt giữ (khuyến nghị: trình duyệt giữ, backend không giữ; xem mục 5). `POST /review/analyze` cũ (gửi
file trực tiếp) vẫn hoạt động khi cờ v2 tắt.

## 2. Mô-đun

```
services/contract_review/
  ocr_regions.py    # OCR trang ảnh/scan giữ (chữ, độ tin cậy, bbox) từng dòng; phát hiện vùng cần xác nhận;
                    # ghép chữ đã xác nhận; bản đồ vùng ↔ offset trong văn bản
  clauses.py        # tách Điều/Khoản/điểm: [{id, nhan:"Điều 5.2", start, end}] trên văn bản gốc
  pii.py            # che: regex (CCCD, CMND, SĐT, email, STK, MST, biển số, địa chỉ có số nhà) + tên các bên
                    #      → (masked_text, spans[(o_start,o_end,m_start,m_end,label)]); map offset hai chiều
  fields.py         # bóc tách trường bằng LLM + đọc số bằng code từ câu trích; phân loại HĐ (mục 11)
  scope.py          # phạm vi văn bản theo loại HĐ; chấm lại kết quả tra cứu (mục 11)
  scopes/*.yaml     # một file một loại HĐ (+ chung.yaml cho loại khác): từ khoá nhận diện + danh sách văn bản
                    # (đã xác minh trong kho); có file = loại "có bộ kiểm tra riêng" (mục 12)
  chat_tools.py     # tool cho agent chat: contract_clause, review_findings, find_my_contract; con trỏ bộ nhớ (mục 13)
  intake.py         # nhận diện hợp đồng từ ô chat: tầng code, LLM trên bản đã che khi chưa chắc (mục 14)
  party.py          # gợi ý bên của người dùng từ cac_ben; danh sách vai trò chuẩn theo loại HĐ
  effective.py      # ngày ký; lọc/gắn cờ hiệu lực căn cứ (bảng vanban)
  rules/engine.py   # chạy rule
  rules/*.yaml      # một file một loại HĐ
  checklists/*.yaml # danh mục theo loại HĐ + chung.yaml: mục, yếu tố (regex), mức theo vai trò (06-checklist.md)
  checklist.py      # loader YAML, render prompt, lời gọi theo nhóm, verifier thuần (06-checklist.md mục 6)
  redline.py        # đề xuất câu sửa
  remedies.py       # hướng xử lý: chọn biện pháp từ remedies.yaml theo tầng + tình trạng HĐ (mục 15)
  remedies.yaml     # danh mục biện pháp xử lý, mỗi biện pháp có mapc căn cứ đã xác minh trong kho
  breach.py         # khi bên kia vi phạm: điều khoản cần đọc, dữ kiện cần hỏi, phép tính (mục 16)
  vi_pham/*.yaml    # một file một loại vi phạm (chậm thanh toán, chậm giao/bàn giao, đơn phương chấm dứt…)
  quotes.py         # kiểm câu trích theo offset (dùng chung)
  pipeline.py       # ghép các bước, phát sự kiện SSE; gọi lại doc_review.search_for_risks / verify_risks
  prompts/*.md      # prompt tách file, placeholder {{...}}
```

`services/doc_review.py` giữ nguyên làm đường cũ; v2 dùng lại `text_from_bytes`, `fetch_link`, `prepare_text`,
`search_for_risks`, `verify_risks`, `quote_in_source`, `to_passage`.

## 3. Khuôn một phát hiện (result v2)

```jsonc
{
  "version": 2,
  "ben_nguoi_dung": "ben_thue",            // hoặc "trung_lap"
  "loai_hop_dong": {"ma": "thue_nha", "ten": "Hợp đồng thuê nhà ở", "phu": ["dat_coc"],
                    "muc_ho_tro": "rieng | chung", "nguon": "tu_khoa | llm | nguoi_dung",
                    "do_tin_cay": "cao | thap"},   // mục 11, 12
  "trang_thai": "da_ra_soat | chua_ho_tro | cho_xac_nhan_loai",   // cờ DOC_REVIEW_TYPE_GATE (mục 12); chua_ho_tro: phat_hien rỗng
  "ngay_ky": "2026-03-01", "ngay_ky_nguon": "hop_dong|nguoi_dung|mac_dinh_hom_nay",
  "tinh_trang": "chua_ky | da_ky | tranh_chap | khong_ro",   // người dùng chọn ở /review/prepare (mục 15)
  "phat_hien": [{
    "id": "f1",
    "tang": "luat | danh_muc | bat_loi",
    "danh_gia": "trai_luat | thieu | yeu | bat_loi | can_xem_lai",   // thieu/yeu: tầng danh mục, trường riêng ở 06-checklist.md mục 7
    "muc_do": "cao | trung_binh | thap",
    "ben_bi_anh_huong": "ben_thue",
    "dieu_khoan": "Điều 5.2",
    "trich_dan": "…nguyên văn…", "start": 1234, "end": 1290,   // offset trên văn bản GỐC (sau chuẩn hoá NFC)
    "van_de": "…", "giai_thich": "… [1]",
    "so_lieu": {"hop_dong": "12%", "nguong": "8%", "phep_so": "<="},   // chỉ tầng luật
    "can_cu": [{"p": 0, "trich": "…"}],    // p = chỉ số trong passages (như hiện tại)
    "hieu_luc": "con_hieu_luc | het_hieu_luc | chua_ro",
    "viet_tay": null,                      // hoặc {"vung": ["r3"], "trang_thai": "da_xac_nhan | chua_xac_nhan | bo_qua"}
    "de_xuat_sua": {"truoc": "…", "sau": "…"},
    "huong_xu_ly": [                       // mục 15; sắp theo thứ tự nên làm
      {"bien_phap": "PHU_LUC_SUA_DOI", "ap_dung": "da_ky", "noi_dung": "…", "can_cu": [{"mapc": "…"}]}
    ],
    "nguon": "rule | llm", "rule_id": "LAI_SUAT_VAY_TRAN", "checklist_item_id": null
  }],
  "da_kiem_tra": ["Lãi suất", "Phạt vi phạm", "…"],   // để nói rõ phạm vi khi không có phát hiện
  // giữ các khoá cũ để lịch sử và giao diện cũ không vỡ:
  "tom_tat": "…", "y_chinh": [], "canh_bao": [], "can_xem_lai": [], "thieu_sot": [], "passages": [],
  "warnings": [], "disclaimer": "…"
}
```

Giao diện đọc `version`; thiếu `version` thì hiển thị như cũ (đã có hàm chuyển đổi bản legacy trong `review/page.tsx`).

## 4. Tầng luật bằng code

Mỗi rule là dữ liệu YAML, không viết ngưỡng trong code:

```yaml
- id: LAI_SUAT_VAY_TRAN
  loai_hop_dong: [vay]
  ap_dung_khi: {ben_cho_vay_la_to_chuc_tin_dung: false}
  truong: lai_suat_nam           # trường do fields.py đọc, đơn vị %/năm (code tự quy đổi %/tháng × 12)
  phep_so: "<="
  nguong: 20
  muc_do: cao
  can_cu: {so_hieu: "91/2015/QH13", dieu: 468, khoan: 1, mapc: "<mapc trong kho>"}
  hieu_luc_tu: "2017-01-01"
  hieu_luc_den: null
  thong_diep: "Lãi suất {gia_tri}%/năm vượt mức trần {nguong}%/năm."
```

**Danh sách ứng viên cho đợt đầu** (người làm PR phải mở nguyên văn điều luật trong kho Pháp Điển, xác nhận số
điều, ngưỡng, phạm vi áp dụng và hiệu lực; **điều nào không có trong kho thì không làm rule**, ghi lại lý do):

| Rule | Loại HĐ | Nội dung kiểm | Căn cứ dự kiến (phải xác minh) |
|---|---|---|---|
| Trần lãi suất vay | vay | lãi suất thoả thuận ≤ 20%/năm | BLDS 2015 Điều 468 |
| Trần phạt vi phạm | mua bán hàng hoá, dịch vụ **thương mại** | mức phạt ≤ 8% giá trị phần nghĩa vụ vi phạm | Luật Thương mại 2005 Điều 301 (không áp cho HĐ dân sự giữa cá nhân: khi đó không gắn "trái luật") |
| Thời gian thử việc | lao động | ≤ 180 / 60 / 30 / 6 ngày theo vị trí, trình độ | BLLĐ 2019 Điều 25 (thiếu thông tin trình độ → `can_xem_lai`) |
| Lương thử việc | lao động | ≥ 85% lương của công việc đó | BLLĐ 2019 Điều 26 |
| Thử việc với HĐ ngắn | lao động | HĐ dưới 1 tháng không được thử việc | BLLĐ 2019 Điều 24 |
| Thời hạn HĐ xác định thời hạn | lao động | ≤ 36 tháng | BLLĐ 2019 Điều 20 |
| Lương làm thêm giờ | lao động | ≥ 150% / 200% / 300% | BLLĐ 2019 Điều 98 |
| Hình thức công chứng | mua bán/chuyển nhượng nhà, đất | có yêu cầu công chứng/chứng thực | Luật Đất đai 2024, Luật Nhà ở 2023 (số điều phải xác minh) |

Quy tắc của engine:
- Thiếu trường hoặc câu trích không kiểm được → không kết luận, đưa vào `can_xem_lai` kèm lý do.
- Ngày ký ngoài khoảng hiệu lực của rule → không áp; ghi vào `warnings`.
- Phát hiện tầng luật thắng phát hiện LLM trùng Điều/khoản và cùng chủ đề (khử trùng ở bước 10).
- Khi `LAI_SUAT_VAY_TRAN` đọc chắc mức lãi và kết luận không vượt trần, bỏ phát hiện của LLM nói lãi suất **vay** có thể vượt trần (đếm ở
  `bo_bao_thua_lai`). Không bỏ phát hiện về lãi chậm trả, phạt, phí. Đọc không chắc thì giữ nguyên.
- Rule `kieu: cho_phep` (`VAY_TRA_SOM_DU_LAI`, `rules/tra_som.py`): vay có kỳ hạn và có lãi thì khoản "trả trước hạn phải trả đủ lãi cả kỳ" không trái
  luật (BLDS Điều 470 khoản 2). LLM nói khoản đó trái luật → thay bằng một lưu ý mức thấp "luật cho phép, nhưng bất lợi cho bên vay nếu trả sớm",
  không kèm câu sửa; đếm ở `ha_tra_som`. Vay không kỳ hạn, không đọc chắc kỳ hạn hay mức lãi, bên cho vay là tổ chức, hoặc cùng khoản còn phí,
  phạt, bồi thường → giữ nguyên phát hiện của LLM.
- Rule `kieu: cho_phep` cho lãi chậm trả (`rules/cham_tra.py`), BLDS Điều 466 khoản 5: `VAY_LAI_QUA_HAN_DUNG_MUC` (lãi trên nợ gốc quá hạn không quá
  150% lãi suất vay) và `VAY_LAI_TREN_LAI_DUNG_MUC` (lãi trên tiền lãi chậm trả theo mức khoản 2 Điều 468, tức 10%/năm). LLM nói **đúng câu đó** trái
  luật hoặc vượt trần → bỏ, đếm ở `bo_cham_tra`. Chỉ áp khi đọc chắc một mức lãi vay không quá trần. Nhập lãi vào gốc, thu lãi trước, có phạt hay phí đi
  cùng, còn mức chậm trả khác, bên cho vay là tổ chức hoặc không rõ → giữ nguyên.
- Rule có `khong_lai_thi_thoi`: khoản ghi rõ "không tính lãi", không kèm điều kiện → `khong_ap_dung`, không hiện "Cần đối chiếu với …".
- Mỗi rule có ít nhất 3 unit test: vượt ngưỡng, đúng ngưỡng, không áp dụng.

## 5. Che dữ liệu cá nhân

- Che **trước** mọi lời gọi ra ngoài: LLM, embedding, Tavily. Truy vấn tra cứu sinh từ văn bản đã che.
- Giữ số tiền, %, ngày, thời hạn (rule cần). Che: họ tên người, tên tổ chức của các bên, CCCD/CMND/hộ chiếu, SĐT,
  email, số tài khoản, mã số thuế, biển số, địa chỉ có số nhà.
- Nhãn ổn định trong một văn bản: cùng giá trị → cùng nhãn (`[CA_NHAN_1]`, `[CCCD_1]`); tên bên lấy từ phần đầu hợp
  đồng ("BÊN A: Ông …") rồi che mọi lần xuất hiện.
- Tên người nhận ra từ nhãn chỉ người ("Ông/Bà:", "em", "Đại diện:", "Tôi là", "Người nhận:", "Bên A:", "con trai là"…),
  dưới "(Ký, ghi rõ họ tên)", cột tên trong bảng Word, hoặc họ tên rõ ràng ("Nguyễn Văn …"); gồm chữ hoa toàn bộ, không
  dấu, dấu tách rời. Sau nhãn chỉ người mà không chắc có phải tên không thì che; chức vụ, cơ quan, địa danh, tên luật,
  tiêu đề điều khoản thì không. Một bộ che cho mọi luồng (rà soát, soạn thảo, sửa file), không gọi mô hình.
- Quy tắc không nhận ra hết mọi tên, nên giao diện chỉ nói "tên và thông tin cá nhân nhận ra được sẽ được che". Đo bằng
  `python -m evaluation.eval_che_ten` (bộ câu giả `evaluation/che_ten/`, tách phần chỉnh và phần đo).
- Nhãn tên giữ **loại chủ thể**: `[CA_NHAN_n]`, `[HO_KINH_DOANH_n]`, `[DOANH_NGHIEP_n]`, `[TO_CHUC_n]` (tổ chức khác),
  `[BEN_n]` khi không chắc. Loại chủ thể đọc bằng code từ cụm đứng trước tên ("Ông/Bà", "Hộ kinh doanh", "Công ty",
  "Doanh nghiệp tư nhân", có mã số thuế/số đăng ký kinh doanh…). Lý do: luật áp dụng phụ thuộc chủ thể (Luật Bảo vệ
  quyền lợi người tiêu dùng 19/2023/QH15 Điều 3, đã xác minh trong kho, phân biệt người tiêu dùng với tổ chức, cá nhân
  kinh doanh); che mất loại chủ thể thì LLM và `scope.py` không biết luật đó có áp hay không. Xem mục 11.
- **Bảng ánh xạ không lưu DB, không ghi log, không nằm trong `draft`**. Khuyến nghị: `prepare` trả bảng ánh xạ cho
  trình duyệt; trình duyệt thay ngược khi hiển thị và khi tải báo cáo. Lịch sử lưu bản đã che.
- Test spy: thay client OpenAI/Tavily bằng bản ghi payload; với bộ hợp đồng mẫu có PII giả, khẳng định không giá trị
  nào xuất hiện trong payload.
- Offset: phát hiện lưu offset trên văn bản gốc; `pii.py` có hàm đổi offset văn bản đã che ↔ văn bản gốc.

## 6. Kiểm câu trích

- LLM trả câu trích trên văn bản đã che. Code tìm chính xác trong văn bản đã che (cho phép khác khoảng trắng và
  ngoặc kép), lấy offset, đổi sang offset văn bản gốc.
- Không tìm thấy → loại phát hiện (tầng bất lợi, và "yếu" của tầng danh mục) hoặc chuyển `can_xem_lai` (tầng luật).
  "Thiếu" của tầng danh mục không có câu trích. Ghi số lượng bị loại vào thống kê lượt chạy (không ghi nội dung).
- Câu có "..." hay "…" mà không khớp nguyên văn tuyệt đối → coi là câu rút gọn, không phải nguyên văn → loại.
- Câu trích không khớp nguyên văn (không có "…") của phát hiện **bất lợi**: tách câu trích thành các đoạn nguyên văn dài
  nhất, theo thứ tự, tìm **trong Điều mà phát hiện ghi** (`dieu_khoan` phải ứng với một Điều có thật). Giữ phát hiện khi
  mọi phần của câu trích (không kể khoảng trắng) đều nằm trong các đoạn, tối đa 3 đoạn, mỗi đoạn ≥ 6 ký tự sau chuẩn
  hoá, và đoạn liền từ đầu đoạn đầu đến cuối đoạn cuối ≤ 1000 ký tự. Khi đó câu trích = đoạn liền đó trong hợp đồng,
  gắn `trich_dan_sua: true`. Không thoả thì loại. Phát hiện **trái luật** không dùng quy tắc này (vẫn chuyển "cần xem
  lại"); câu có "…" không dùng quy tắc này (vẫn loại). Lý do (chốt 21/12/2026): ở mốc v1, 2/94 câu trích sai đều là
  phát hiện đúng có câu trích bị LLM bỏ bớt chữ giữa câu (vay_01 Điều 5); loại đi làm giảm precision.
- Câu lặp nhiều chỗ: chọn chỗ trong Điều mà LLM chỉ ra, gần offset gợi ý nhất; không phân định được → gắn cần xem lại.
  Offset của LLM chỉ là gợi ý, không dùng để quyết định giữ/loại (06-checklist.md mục 6, bước 6).
- Câu trích nằm vắt qua hai Điều → nhận, gán Điều chứa phần đầu.

## 7. Hiệu lực theo ngày ký

- Ngày ký: tìm bằng regex ("ngày … tháng … năm …" ở phần đầu hoặc phần ký), LLM chỉ dùng khi regex không ra; người
  dùng sửa được; không có → hôm nay, ghi rõ.
- Với mỗi căn cứ: tra `vanban` theo `so_hieu` trong `vbqppl`; `hieu_luc_tu > ngày ký` hoặc `hieu_luc_den ≤ ngày ký`
  → không dùng làm căn cứ kết luận "trái luật", hiện kèm ghi chú.
- Pháp Điển phản ánh quy định hiện hành: hợp đồng ký trước ngày hiệu lực của văn bản căn cứ → cảnh báo chung "có thể
  chịu điều chỉnh của quy định cũ, cần đối chiếu".

## 8. Bảo mật prompt

- Thẻ bọc hợp đồng: `<hop_dong_{h}>…</hop_dong_{h}>`, system prompt nêu đúng tên thẻ, với
  `h = HMAC-SHA256(DOC_REVIEW_TAG_KEY, sha256(văn bản đã chuẩn hoá))` lấy 32 ký tự hex đầu (chốt 21/12/2026).
  - Cùng văn bản → cùng thẻ: prompt ổn định, replay của eval dùng được (05-eval.md mục 4).
  - Người soạn hợp đồng không đoán được thẻ khi không có khoá; sửa văn bản để chèn thẻ đóng thì hash đổi, thẻ đổi theo.
  - `DOC_REVIEW_TAG_KEY` là bí mật của server (biến môi trường, không ghi log, không trả ra API). Thiếu khoá → dùng
    `uuid4` mỗi lượt như trước, ghi một cảnh báo một lần mỗi tiến trình (không kèm giá trị), và replay không dùng được.
  - Eval dùng khoá cố định riêng cho eval, không dùng khoá production.
  - Thẻ không hiện cho người dùng, không lưu vào lịch sử.
  - Vẫn sau cờ `DOC_REVIEW_RANDOM_TAG` (`services/contract_review/tags.py`); cờ này chưa qua eval.
- JSON theo schema Pydantic; sai schema → thử lại tối đa 1 lần; vẫn sai → báo lỗi thân thiện, không trả nửa vời.
- Không render HTML từ văn bản hợp đồng hay output LLM ở giao diện.

## 9. Chữ viết tay

**Bắt buộc trước khi làm:** đọc `services/lawdata/pdf_extract.py` và các chỗ gọi nó (`doc_review.text_from_bytes`,
`services/lawdata/staging.py`), rồi tóm tắt hành vi hiện tại cho chủ repo trước khi viết code; mô tả PR có mục "Đã đọc
pdf_extract.py". Những gì đọc được ngày 16/12/2026 (đọc lại, code là nguồn sự thật):
- Trang có < `MIN_CHARS_PER_PAGE` (40) ký tự sau khi lọc được coi là scan; riêng trang 1 chỉ tính là scan khi có ảnh.
- Chữ nhỏ hơn `FOOTNOTE_SIZE_RATIO` (80%) cỡ chữ thân bài bị bỏ (lọc chú thích). PDF scan có sẵn lớp chữ OCR (do app
  scan tạo) có cỡ chữ không đều, nên bộ lọc này có thể xoá nhầm chữ thật.
- `_ocr_page`: PaddleOCR `lang="vi"`, 300 dpi, chỉ khi import được; giữ chữ, bỏ toạ độ (`ln[0]`) và độ tin cậy
  (`ln[1][1]`). PaddleOCR chưa được cài ở đâu cả, nên hiện chưa lần nào OCR thật.
- `text_from_bytes` lọc bỏ cảnh báo "Cài PaddleOCR…" và tự thêm cảnh báo trang scan.
- `extract_pdf` dùng chung với luồng nạp văn bản luật của admin và **chưa có test**.

Quy tắc kèm theo:
- Không đổi hành vi `extract_pdf`/`_ocr_page` mà luồng nạp luật đang dùng; viết hàm mới (`ocr_regions.py`). Trước khi
  chạm vào `pdf_extract.py`, thêm test khoá hành vi hiện tại (PDF có lớp chữ, lọc chú thích, trang scan khi có/không có
  OCR).
- ~~Ghim phiên bản PaddleOCR trong `requirements.txt`~~ (22/12/2026, bước 4b mục 2a): đo trên 24 PDF thật của P-030,
  **chọn Tesseract `vie`**, không dùng PaddleOCR. PaddleOCR 3.8 (PP-OCRv6) đọc chữ in tiếng Việt sai 15,8% ("DÖNG",
  "DIËN"), đánh dấu 57–72% dòng chỉ có chữ in, chậm 9–25 lần; số đo ở
  `evaluation/results/handwriting_regions_step4b_2a_20261222.md`. Tesseract là gói hệ thống (`tesseract-ocr`,
  `tesseract-ocr-vie`), không cài qua pip nên không làm `pdf_extract._ocr_page` (PaddleOCR) đổi hành vi; `ocr_regions.py`
  ghim tesseract 5.x và SHA-256 của `vie.traineddata`, sai thì không OCR. Cách gọi PaddleOCR 2.x trong `_ocr_page` đã khoá
  bằng test (`tests/test_pdf_extract.py`); bản 3.x không khớp (bỏ `show_log`, `.ocr(cls=)`), để nguyên vì kho luật chưa
  cài PaddleOCR.
- Log không ghi chữ OCR hay ảnh; chỉ ghi số trang, thời gian, tỷ lệ dòng tin cậy thấp.

**Nguyên tắc:** OCR chữ tay tiếng Việt không đủ tin cậy (số đo P-030 ở `01-hien-trang.md`), và lỗi nguy hiểm nhất là
**số sai nhưng trông hợp lệ**. Vì vậy hệ thống không cố đọc đúng chữ tay: nó **tìm ra chỗ có thể là chữ tay**, đưa
ảnh cho người dùng xác nhận, và không để giá trị chưa xác nhận làm căn cứ kết luận.

**Phát hiện vùng** (`ocr_regions.py`, trên từng trang ảnh/scan):
- Giữ độ tin cậy và toạ độ từng **từ** mà Tesseract trả về (TSV), ảnh rộng 2380 px (~288 dpi A4); thêm hàm mới,
  không đổi hàm cũ mà kho luật đang dùng.
- Vùng cần xác nhận: port quy tắc `detect.ts` của P-030 (độ tin cậy từ < ngưỡng, mực màu, chữ lạ, chữ cao bất thường,
  ngoài cột chữ chính; dải chấm/gạch chân in sẵn là trung tính, không cắt vùng). Ngưỡng tin cậy **0,6** (không phải
  0,85: đo ở 4b mục 2a, 0,85 chỉ thêm 1 ô mà báo nhầm 0,67 → 1,12/trang). Thêm **mực chưa đọc**: cụm mực không nằm trong
  khung từ OCR nào → vùng `[không đọc được]` ở đúng dòng (Tesseract bỏ hẳn dòng gần như toàn chữ tay; recall tổng mọi ô
  78,2% → 90,5%, `..._2b_20261222.md`). **Nét gạch xoá chồng chữ**: có bộ phát hiện nhưng mặc định tắt vì đo không đạt
  (không thêm ô nào, báo nhầm tăng). Ngưỡng và quy tắc là cấu hình (`NguongVung`), có test với ảnh mẫu.
- Loại ô: `so` hoặc `chu`, như P-030 `suggest.ts`: ô số khi chữ máy đọc có chữ số, hoặc chữ số cộng chữ cái dễ
  nhầm với số (`DOoIlSBZ`) không ít hơn các chữ cái còn lại, xét cả chữ VietOCR lẫn chữ Tesseract của vùng.
  Từ 29/12/2026 loại ô chỉ còn dùng cho số đo và nhãn, không quyết định điền sẵn hay không.
- **Điền sẵn mọi ô, người dùng xác nhận từng ô** (chủ dự án, không phải luật sư, quyết định ngày 29/12/2026; thay quy tắc cũ "ô số
  không bao giờ điền sẵn, ô chữ chỉ điền khi xác suất ≥ 0,5"): có VietOCR thì chữ máy đọc điền vào mọi ô có kết quả, kể cả số,
  tiền, ngày, %. Không điền: đọc rỗng, chỉ ra dấu câu, hoặc chỉ ra chữ in của nhãn. Dòng có cả nhãn in và chữ tay thì chỉ điền phần chữ
  tay. Chữ Tesseract đọc từ nét bút không bao giờ dùng để điền.
  Rủi ro đã biết: mô hình tinh chỉnh tự tin như nhau khi đúng và sai (P-030 `eval/ocr/results/finetune.md`), không ngưỡng nào tách
  được, và phần lớn ô điền sẵn là **sai** (số đo: `evaluation/results/handwriting_confirm_20261229.md`). Bù lại bằng ba việc: ảnh cắt
  đúng một dòng ngay trên ô; mọi ô phải được bấm riêng; kiểm tra chéo cảnh báo tại ô. "Dễ sai" hiện khi xác suất ký tự thấp nhất < 0,5.
- **Mỗi vùng là đúng một dòng viết tay** (`dong_viet_tay.py`): tách nét bút khỏi chữ in, chấm in, mép giấy, góc bàn; gom nét thành
  dòng theo độ nghiêng của trang; nét dính hai dòng cắt ở chỗ mảnh, dính dày hoặc không chắc thì giữ ở cả hai dòng. Ảnh cắt ôm nét
  của dòng, nét của dòng khác tô bằng màu nền giấy, dòng nghiêng hoặc cong thì nắn. Ảnh người dùng thấy là ảnh đưa vào VietOCR.
- **Ảnh cho Tesseract luôn cân bằng nền** (`can_bang_nen`) và bỏ nét bút màu; còn sót nhiều chữ in thì đọc thêm ảnh chưa cân bằng, chỉ
  lấy khi được nhiều từ tin cậy hơn hẳn. Mặt nạ mực, toạ độ, ảnh cắt vẫn từ ảnh gốc. Đọc được dưới `MIN_DOC_CHARS` ký tự thì báo
  "Ảnh chụp chưa đủ rõ để đọc chữ…".
- Vùng gắn với khoảng offset trong văn bản ghép, để biết phát hiện nào dựa vào vùng nào.

**Màn xác nhận** (`frontend/src/components/shared/XacNhanVietTay.tsx`, dùng chung cho rà soát và sửa file):
- Ảnh thu vừa bề ngang khung, bấm vào thì phóng to. Tiêu đề ô là nhãn in cùng dòng nếu đọc được.
- Ô điền sẵn có nền khác và nhãn "Máy đọc, chưa xác nhận". Đang chờ thì "Đang đọc...", và không ghi đè chữ người dùng đã gõ.
- Mỗi ô phải được bấm [Đúng], sửa rồi [Xác nhận], hoặc [Không đọc được]. **Không có nút xác nhận tất cả.** Enter xác nhận và sang ô kế.
  Chưa xác nhận thì giá trị không rời màn này: không vào mô hình, không vào bảng soạn thảo, không làm căn cứ kết luận.
- Kiểm tra chéo (`frontend/src/lib/kiem-tra-cheo.ts`) chỉ cảnh báo, không tự sửa: căn cước 12 số, mã số thuế (10 hoặc 13 số, chữ số
  kiểm tra), số điện thoại, ngày có thật, % hợp lý, số tiền khớp phần bằng chữ.
- Bản nháp hết hạn (30 phút) thì báo gửi lại file.

**Ghép và trạng thái:**
- `xac_nhan` hoặc `sua` → chữ người dùng xác nhận thay vào chỗ chữ OCR; `bo_qua` → giữ chỗ trống dạng
  `[không đọc được]`, không để chữ OCR rác lọt vào LLM.
- Trạng thái vùng lưu trong draft và trong lịch sử (chỉ id vùng, loại, trạng thái, offset; ảnh cắt không lưu trừ khi
  người dùng chọn lưu file gốc).
- **Đã làm ở bước 4b mục 4** (`services/contract_review/handwriting.py`, `v2.prepare_scan` / `xac_nhan_vung`):
  - Trước khi người dùng xác nhận, mọi vùng là `[không đọc được]` trong văn bản gửi LLM (cả bóc loại/bên/ngày ký):
    chữ OCR của vùng viết tay không ra khỏi máy chủ dưới bất kỳ dạng nào.
  - Chữ OCR gốc (có dữ liệu cá nhân) và ảnh cắt chỉ ở bộ nhớ tiến trình (`KhoVung`, TTL 30 phút, ≤ 50 bản, ≤ 200 MB;
    backend chạy 1 worker), không vào Mongo, lịch sử hay log; restart thì người dùng tải lại file.
  - Trang scan: < 40 ký tự lớp chữ như `extract_pdf`, **hoặc ảnh phủ ≥ 80% trang** (lớp chữ do app scan tạo có cả chữ
    tay OCR sai, không tin). PDF toàn lớp chữ đi đường cũ. Tối đa 20 trang scan mỗi file.
  - Dấu câu ở hai đầu vùng ("An,") giữ ngoài phần thay: người dùng gõ "An" không làm mất dấu phẩy in sẵn (mất dấu phẩy
    thì bộ che nuốt chữ in phía sau vào tên).
  - Sau ghép, offset vùng đổi sang bản đã che; nhãn che chạm vùng thì vùng phủ cả nhãn.

**Ràng buộc với các tầng:**
- Tầng luật: trường (`lai_suat_nam`, `muc_phat`, `ngay_ky`…) lấy từ vùng `chua_xac_nhan` hoặc `bo_qua` → không
  kết luận; vào `can_xem_lai` với lý do rõ. Ngày ký chưa xác nhận → coi như không có ngày ký.
- Tầng danh mục/bất lợi: được dùng nhưng phát hiện mang cờ `viet_tay` để giao diện hiện nhãn.
- Che dữ liệu cá nhân chạy **sau** khi ghép (tên, CCCD viết tay cũng phải được che).

**Không làm:** OCR đám mây; gửi ảnh cho mô hình thị giác của bên thứ ba (OpenAI vision, Google…). Cách này đọc chữ
tay tốt hơn nhưng đưa ảnh có CCCD, chữ ký ra ngoài; nếu chủ repo muốn, phải là quyết định riêng có ghi lý do, sau cờ
riêng, và người dùng đồng ý từng lần. Gợi ý chữ bằng một model nhận dạng chữ tay chạy local (vd VietOCR) là tuỳ chọn
P2, ~~chỉ để điền sẵn ô chữ~~ (từ 29/12/2026: mọi ô), phải đo trước trên bộ eval mục 05.
**Đã làm ở bước 4b mục 3**: VietOCR tinh chỉnh của P-030 (ONNX fp16, onnxruntime CPU trên server,
`services/contract_review/vietocr.py`), sau cờ `DOC_REVIEW_HANDWRITING_OCR`. Model không nằm trong repo (`models/vietocr/`
hoặc `VIETOCR_MODEL_DIR`, Docker mount thư mục), ghim SHA-256, thiếu/sai thì không có gợi ý. Gợi ý không vào bản nháp, lịch
sử hay log. **Giấy phép**: trọng số gốc VietOCR không ghi giấy phép, bản tinh chỉnh huấn luyện thêm trên UIT-HWDB (chỉ cho
nghiên cứu): chỉ dùng học thuật, phi thương mại (P-030 ADR 006). Các bước bật ở production: `docs/deploy/BAT-VIETOCR.md`.

## 10. Cờ bật/tắt (biến môi trường, mặc định tắt)

**Bước 12a (23/12/2026):** trong code mọi cờ vẫn mặc định tắt (test, eval, chạy cục bộ: "tắt hết thì như hiện tại").
Bản deploy production bật mặc định theo `flags.MAC_DINH_PRODUCTION` (`docker-compose.prod.yml` ghi `${X:-1}`), trừ
`DOC_REVIEW_RANDOM_TAG` (chưa qua eval), `DOC_REVIEW_HANDWRITING_OCR` (production chưa có model VietOCR) và
`DOC_REVIEW_IMAGES` / `NEXT_PUBLIC_REVIEW_IMAGES` (đường vào mới, chủ repo quyết định riêng). Cờ còn để tắt nhanh: đặt
`=0` trong `.env.prod` rồi `up -d backend`. Tắt `DOC_REVIEW_V2` thì `/review` tự quay về luồng cũ (prepare 404); tắt
`DOC_REVIEW_CHAT_INTAKE` thì đặt cả `NEXT_PUBLIC_REVIEW_CHAT_INTAKE=0` và build lại frontend. Eval ghim mọi cờ
(`eval_review.py --mac-dinh-production` cho cấu hình production). Xoá cờ và đường cũ ở bước 12b.

| Biến | Bật cái gì |
|---|---|
| `DOC_REVIEW_V2` | Cờ chính: endpoint `prepare`, khuôn result v2. Tắt → luồng hiện tại |
| `DOC_REVIEW_QUOTE_CHECK` | Kiểm câu trích theo offset (mục 6) trên cả luồng v1: câu bịa của "vi phạm" → "cần xem lại", của "rủi ro" → loại; thêm `vi_tri` và thống kê `kiem_trich` (chỉ số lượng) |
| `DOC_REVIEW_RANDOM_TAG` | Thẻ bọc hợp đồng ngẫu nhiên mỗi lượt (mục 8) thay `<van_ban>` cố định. **Chưa qua eval** (bước 2 chỉ chấm `DOC_REVIEW_QUOTE_CHECK`); giữ tắt cho tới khi có số đo riêng |
| `DOC_REVIEW_TAG_KEY` | Không phải cờ: khoá bí mật để sinh thẻ bọc (mục 8). Thiếu → thẻ `uuid4` |
| `DOC_REVIEW_PII_MASK` | Bước (2) và (11) |
| `DOC_REVIEW_RULES` | Bước (4) |
| `DOC_REVIEW_PARTY_RISK` | Bước (6) theo bên người dùng (bước 7): LLM ghi bên chịu thiệt theo tên gọi trong hợp đồng, prompt không đổi theo bên; code bỏ điều khoản chỉ bất lợi cho bên kia. Cần `DOC_REVIEW_V2` |
| `DOC_REVIEW_CHECKLIST` | Bước (5) thay `thieu_sot` tự do (06-checklist.md). Mục mới thêm sau cờ riêng của mục (trường `co` trong YAML), hỏi bằng lời gọi LLM riêng |
| `DOC_REVIEW_EFFECTIVE_DATE` | Lọc hiệu lực theo ngày ký (bước 8, `effective.py`): căn cứ Pháp Điển chưa có hiệu lực hoặc đã hết hiệu lực vào ngày ký thì ghi chú; "vi phạm" của LLM không còn căn cứ đang có hiệu lực vào ngày ký → "cần xem lại". Ngày ký mặc định hôm nay thì cảnh báo. Không đụng phát hiện của tầng luật và kết quả web. Cần `DOC_REVIEW_V2` |
| `DOC_REVIEW_REDLINE` | Bước (9) |
| `DOC_REVIEW_HANDWRITING` | Bước (0b), endpoint vùng, ràng buộc giá trị chưa xác nhận (mục 9) |
| `DOC_REVIEW_HANDWRITING_OCR` | Gợi ý chữ cho vùng viết tay bằng VietOCR local (mục 9). Cần `DOC_REVIEW_HANDWRITING` và model đúng mã băm. Tắt → ô nhập trống như cũ |
| `DOC_REVIEW_IMAGES` | Nhận ảnh JPG/PNG nhiều trang |
| `DOC_REVIEW_SCOPED_SEARCH` | Chấm lại kết quả tra cứu theo phạm vi văn bản của loại HĐ (mục 11). Tắt → tra toàn kho như hiện tại |
| `DOC_REVIEW_CHAT_CONTEXT` | Kết quả rà soát là tin nhắn trong chat, cuộc trò chuyện gắn `review_id`; tool `contract_clause`, `review_findings`, `find_my_contract`; con trỏ bộ nhớ (mục 13). Tắt → chat như hiện tại |
| `DOC_REVIEW_CHAT_INTAKE` | Ô chat nhận file/link/chữ dài, nhận diện hợp đồng và đề nghị rà soát (mục 14). Chỉ chạy khi bật cả `DOC_REVIEW_V2` và `DOC_REVIEW_CHAT_CONTEXT`. Tắt → ô chat như hiện tại |
| `DOC_REVIEW_TYPE_GATE` | Chỉ rà soát loại `ho_tro: true`; loại chưa hỗ trợ → `trang_thai: chua_ho_tro`, không gọi LLM rà soát (mục 12); thẻ xác nhận loại khi `do_tin_cay: thap` (mục 11, 14). Tắt → loại `khac` rà soát theo nguyên tắc chung như bước 4. Cần `DOC_REVIEW_V2` |
| `NEXT_PUBLIC_REVIEW_IN_CHAT` | Giao diện rà soát trong chat của bước 2c (ô chat nhận file/link/chữ, thẻ kết quả); mục 13, 14. Tắt → trang chat như hiện tại |
| `NEXT_PUBLIC_REVIEW_CHAT_INTAKE` | Ô chat gửi tài liệu cho `/review/intake` thay cho nhận diện tạm ở trình duyệt của bước 2c; thẻ tài liệu trong tin nhắn, chọn bên ngay trong chat (mục 14). Cần `NEXT_PUBLIC_REVIEW_IN_CHAT` và backend `DOC_REVIEW_CHAT_INTAKE`. Tắt → như bước 2c |
| `DOC_REVIEW_REMEDIES` | Hướng xử lý theo pháp luật cho từng phát hiện, tình trạng hợp đồng ở bước chọn bên, câu sửa gợi ý khi chưa ký (mục 15). Cần `DOC_REVIEW_V2`. Tắt → chỉ `khuyen_nghi` như v1 |
| `DOC_REVIEW_BREACH_GUIDE` | Tool `breach_guide` trong chat gắn hợp đồng (mục 16). Cần `DOC_REVIEW_CHAT_CONTEXT` (tool chỉ có khi cuộc trò chuyện đã gắn hợp đồng). Tắt → chat trả lời như chat gắn hợp đồng thường |
| `NEXT_PUBLIC_REVIEW_V2` | Giao diện chọn bên, tình trạng hợp đồng, tô sáng câu trích, câu sửa, hướng xử lý |

Liệt kê cờ trong README mục biến môi trường; khi một cờ đã ổn định và bật ở production, mở PR xoá cờ và đường cũ.

## 11. Phân loại hợp đồng và tra luật theo loại

**Vì sao:** v1 tra mỗi rủi ro trên toàn kho (khoảng 71 nghìn điều, gồm cả 3.292 điều đã đánh dấu hết hiệu lực sau đợt
nạp Pháp Điển 04/12/2026), nên dễ lấy điều cùng chữ nhưng khác lĩnh vực. Biết loại hợp đồng thì ưu tiên các văn bản
điều chỉnh loại đó.

**Phân loại** (bước 3, `fields.py`), chạy trên **văn bản đã che**. Loại hợp đồng nằm ở tiêu đề, vai trò các bên, đối
tượng và nghĩa vụ; nhãn che (mục 5, có giữ loại chủ thể) không làm mất các dấu hiệu này.
- Thứ tự: (a) code dò từ khoá cấu hình trong `scopes/*.yaml` ở tiêu đề và phần đầu ("hợp đồng thuê nhà", "bên cho
  thuê"…); (b) gọi LLM chỉ khi (a) không ra hoặc ra nhiều loại mâu thuẫn. LLM chọn trong danh sách mã của các loại có
  bộ kiểm tra riêng (đợt đầu 6 loại) hoặc `khac` kèm tên loại gợi ý ("Hợp đồng gia công"…), kèm câu trích; code kiểm câu
  trích (mục 6). Danh sách mã đọc từ các file `scopes/*.yaml` có mặt, không viết cứng trong code hay prompt.
- Kết quả: `loai_chinh`, `loai_phu` (0–2 mã, cho hợp đồng lai như thuê nhà có đặt cọc, mua bán kèm lắp đặt),
  `do_tin_cay` (`cao` khi tiêu đề khớp từ khoá, `thap` khi chỉ LLM suy ra), `trich_dan`.
- Người dùng thấy và sửa được loại ở màn chọn bên; loại người dùng chọn thắng loại hệ thống đoán.
- **Xác nhận loại khi phân loại chưa chắc** (chốt 22/12/2026). `do_tin_cay: thap` (chỉ LLM suy ra, hoặc từ khoá ra
  nhiều loại mâu thuẫn) → chưa chạy rà soát; hỏi người dùng bằng **thẻ xác nhận loại** ngay trong tin nhắn của bot
  (mục 14): loại gợi ý chọn sẵn, danh sách các loại đang hỗ trợ và "Loại khác", nút [Xác nhận]. Người dùng bấm xong mới
  chạy. Ở trang `/review` dùng cùng thẻ ở màn chọn bên. `do_tin_cay: cao` → hiện loại kèm nút đổi, không bắt xác nhận.
- Loại chưa hỗ trợ (`khac`, sau xác nhận hoặc tin cậy cao) → mục 12: không rà soát, chỉ báo.

**Phạm vi văn bản** (`scopes/<loai>.yaml`, dữ liệu, không viết trong code):

```yaml
loai: dich_vu
tu_khoa: ["hợp đồng dịch vụ", "bên cung ứng dịch vụ", "bên sử dụng dịch vụ"]
van_ban:
  - {so_hieu: "91/2015/QH13", vai_tro: chinh, dieu: "<khoảng Điều hợp đồng dịch vụ, xác minh trong kho>"}
  - {so_hieu: "91/2015/QH13", vai_tro: chung, dieu: "<khoảng Điều phần chung về hợp đồng, xác minh trong kho>"}
  - {so_hieu: "19/2023/QH15", vai_tro: dieu_kien,
     ap_dung_khi: {mot_ben_kinh_doanh: true, ben_kia_ca_nhan: true}}   # loại chủ thể lấy từ nhãn che (mục 5)
thieu_trong_kho: []    # văn bản lẽ ra thuộc phạm vi nhưng kho chưa có: {ten, ly_do}
```

- Mọi `so_hieu` và khoảng Điều phải mở kho Pháp Điển để xác minh, không ghi từ trí nhớ. Có test: mỗi `so_hieu` trong
  `scopes/*.yaml` phải có trong `pddieu.vbqppl`.
- Văn bản lẽ ra thuộc phạm vi mà kho chưa có (vd Luật Nhà ở, Luật Đất đai, Luật Kinh doanh bất động sản: không có
  trong đợt nạp 04/12/2026) ghi vào `thieu_trong_kho` và hiện ở "đã kiểm tra những gì", để người dùng biết phạm vi
  rà soát.
- Mọi loại đều kèm phần chung về hợp đồng của BLDS 2015 (`vai_tro: chung`).

**Cách tra: ưu tiên, không lọc cứng** (`scope.py`):
- Giữ `vector_search` hiện có (hybrid Milvus + BM25 trên toàn kho), lấy pool rộng hơn (bắt đầu 30), rồi code chấm
  lại: văn bản `chinh`/`chung`/`dieu_kien` đang áp dụng → nhân hệ số tăng; ngoài phạm vi → nhân hệ số giảm; điều hết
  hiệu lực vẫn bị hạ điểm như `annotate_hits` hiện tại. Hệ số là cấu hình, chọn bằng eval.
- Không sửa schema Milvus: mỗi kết quả đã có `mapc` và `vbqppl` để nhận văn bản.
- Dự phòng: không kết quả trong phạm vi nào vượt ngưỡng điểm (cấu hình) → dùng thứ hạng toàn kho như v1, đếm số lần
  dự phòng vào thống kê lượt chạy.
- Căn cứ ngoài phạm vi vẫn được dùng khi điểm sau chấm lại vẫn đứng đầu, nhưng gắn `ngoai_pham_vi: true` cho bước đối
  chiếu (8) và cho eval.
- Tầng luật (mục 4) và tầng danh mục lấy căn cứ theo `mapc` ghi sẵn trong YAML, không qua tra cứu; phạm vi theo loại
  chỉ áp cho tầng bất lợi và các rủi ro mở (bước 6–7). Tra web vẫn theo `needs_web`.

**Đo** (`05-eval.md`): phân loại đúng (trên văn bản gốc và văn bản đã che), căn cứ ngoài phạm vi, số lần dự phòng; PR
bật cờ kèm bảng trước/sau theo từng loại HĐ: căn cứ đúng, báo nhầm, recall.

## 12. Loại hợp đồng chưa hỗ trợ (chốt 22/12/2026)

Người dùng gửi hợp đồng loại nào cũng được, nhưng hệ thống **chỉ rà soát loại đã hỗ trợ**. Với loại chưa hỗ trợ, hệ
thống báo rõ và không đưa kết luận rà soát kém tin cậy. (Trước 22/12/2026 spec cho loại `khac` rà soát theo nguyên tắc
chung; đo trên 8 case loại khác được F1 khoảng 0.67, thấp hơn rõ so với 6 loại có bộ riêng, nên chủ repo chốt bỏ.)

**Loại được hỗ trợ** = có `scopes/<loai>.yaml` với `ho_tro: true`. Chỉ bật `ho_tro` khi eval của riêng loại đó (≥ 4
case: 3 cài lỗi + 1 sạch, 3 lượt) đạt **cổng loại**:
- F1 tầng luật + bất lợi ≥ 0.80;
- recall "trái luật" = 1.0;
- 0 "trái luật" trên bản sạch.

Ngưỡng là đề xuất, chủ repo chốt. Mốc 22/12/2026 (v2 tới bước 5b, phát lại, `review_eval_gpt-4o-mini_step6a_v2_replay.json`):
dat_coc 0.909, dich_vu 0.923, lao_dong 1.000, mua_ban 0.857, thue_nha 0.850, vay 0.968 → cả 6 loại đạt; loại khác
0.667 → không hỗ trợ. Loại đang hỗ trợ mà PR làm tụt dưới cổng thì PR đó không qua; khi cần, tắt `ho_tro` của loại
(một dòng YAML) thay vì để chạy kém.

**Loại chưa hỗ trợ** (`khac`, hoặc có YAML mà `ho_tro: false`):
- Không chạy rà soát: không gọi LLM rà soát, không tra căn cứ, không chạy tầng luật. Kết quả `trang_thai: chua_ho_tro`
  kèm `ten_loai` gợi ý (LLM trên bản đã che, mục 11).
- Tin nhắn cho người dùng: "Hệ thống chưa hỗ trợ rà soát **<tên loại>**. Chúng tôi sẽ hỗ trợ loại hợp đồng này trong
  các bản cập nhật sắp tới." Kèm [Hỏi đáp về hợp đồng này] (mục 13: trả lời câu hỏi trên bản đã che, trích đúng Điều,
  không gắn nhãn "trái luật"/"bất lợi" như một kết luận rà soát) và [Đổi loại hợp đồng] (khi hệ thống nhận sai loại).
- Rule của một loại chỉ áp cho loại đó; người dùng đổi sang một loại được hỗ trợ thì rà soát theo loại đó
  (`nguon: nguoi_dung`).
- Chọn loại làm tiếp: đếm theo tháng tên loại chưa hỗ trợ đã chuẩn hoá (chỉ tên loại và số lần, không lưu nội dung,
  không gắn người dùng). Xem trong tab admin.

**Thêm một loại mới = thêm dữ liệu**, không đổi code: `scopes/<loai>.yaml`, `checklists/<loai>.yaml`, rule (nếu có),
vai trò chuẩn trong `party.py` đọc từ YAML, và ít nhất 4 case eval (3 cài lỗi + 1 sạch). Bật `ho_tro: true` ở PR có
bảng eval của loại đạt cổng. Danh sách mã loại trong prompt phân loại sinh từ các file có mặt.

**Bản đã làm ở bước 4e** (cờ `DOC_REVIEW_TYPE_GATE`, cần `DOC_REVIEW_V2`; phần `/review`, phần chat chờ 4c/4d):
- `ho_tro: true|false` trong `scopes/<loai>.yaml` (thiếu dòng = chưa hỗ trợ); `contract_types.ho_tro()`. Cả 6 loại hiện
  có đặt `true`; `tests/test_review_type_gate.py` đọc `cong_loai` trong `evaluation/review_thresholds.yaml` và kiểm
  từng loại `ho_tro: true` trên nhóm của chính loại đó ở file eval mốc.
- `/review/prepare` thêm `ho_tro` cho loại gợi ý và từng mục `cac_loai`, `xac_nhan_loai` (= `do_tin_cay` khác `cao`).
- `/review/analyze`: `xac_nhan_loai` mà không gửi `contract_type` → lỗi "hãy xác nhận loại", không gọi LLM. Loại
  chưa hỗ trợ → một result `trang_thai: chua_ho_tro` + `thong_bao`, không gọi LLM rà soát, không tra cứu, không lưu
  lịch sử; đếm tên loại đã chuẩn hoá theo tháng (`unsupported_stats.py`, `GET /admin/review/unsupported-types`).
- `/review`: thẻ chọn bên có ghi chú xác nhận loại, nhãn "(chưa hỗ trợ)"; kết quả chưa hỗ trợ hiện thẻ thông báo
  với [Đổi loại hợp đồng] (dùng lại bản nháp) và [Gửi văn bản khác]. [Hỏi đáp về hợp đồng này] làm ở 4c.
- Eval: khi `xac_nhan_loai`, người dùng giả lập giữ loại hệ thống gợi ý; `summary.chua_ho_tro` đếm lượt chưa hỗ trợ.

## 13. Hỏi về hợp đồng trong chat

Mục tiêu: sau khi rà soát, người dùng hỏi tiếp về hợp đồng đó, hoặc hỏi pháp luật bất kỳ, trong cùng một chat. Dùng lại
agent chat hiện có (`services/agentic_rag.py`, tool `vector_search`, `graph_traverse`, `get_full_article`,
`web_search`); không viết agent mới.

**Kết quả rà soát là một tin nhắn trong chat** (chốt 21/12/2026; thay cho nút "Hỏi về hợp đồng này" mở chat riêng)
- Rà soát chạy từ ô chat (mục 14) hay từ trang `/review` đều cho ra một tin nhắn của bot trong cuộc trò chuyện: thẻ kết
  quả gồm loại hợp đồng, số phát hiện theo tầng, các phát hiện chính, link "xem đầy đủ" sang `/review`. Trong lúc chạy,
  thẻ hiện tiến trình từ các sự kiện SSE của `review_events`. Rà soát từ `/review` thì nút "Hỏi trong chat" mở cuộc trò
  chuyện có sẵn tin nhắn kết quả đó.
- Lịch sử chat lưu tin nhắn kết quả dưới dạng `{type: "review_result", review_id, tom_tat}` (bản đã che), không lưu
  toàn văn hợp đồng.
- Cuộc trò chuyện giữ danh sách `review_ids` đã gắn (theo thứ tự). `RagChatRequest` (dùng cho `/rag/chat` và
  `/rag/stream`) thêm `review_id` (tuỳ chọn) = hợp đồng đang nói tới, mặc định là hợp đồng gắn gần nhất; agent đổi được
  sang hợp đồng khác **trong cùng cuộc trò chuyện** khi người dùng nói "hợp đồng trước". Backend kiểm
  `review_history.get(uid, review_id)` mỗi lượt: không phải của người dùng này → 404, không nói lý do.
- Ngữ cảnh đưa vào system prompt mỗi lượt chỉ gồm phần ngắn: loại hợp đồng, bên người dùng, danh sách Điều (id + tên
  Điều) và danh sách phát hiện (id, tầng, Điều, một dòng vấn đề). **Không đưa toàn văn hợp đồng** vào mỗi lượt.
- Lần rà soát bị xoá → chat mất ngữ cảnh hợp đồng, trả lời "hợp đồng này đã bị xoá khỏi lịch sử".
- Cần lịch sử rà soát lưu được (người dùng không tắt "Lưu"): `review_history` lưu bản đã che (`text`) và bản đồ
  Điều/Khoản của `clauses.py` (offset trên bản đã che). Người dùng chọn không lưu → nút "Hỏi về hợp đồng này" ẩn, ghi
  lý do ngay cạnh nút lưu.

**Tool mới** (`services/contract_review/chat_tools.py`, chỉ bật khi chat có `review_id`):

| Tool | Tham số | Trả về |
|---|---|---|
| `contract_clause` | `dieu` (vd "Điều 5", "Điều 5.2") hoặc `tu_khoa` | Nguyên văn Điều/khoản từ **bản đã che** đã lưu, kèm offset; tìm theo từ khoá trả tối đa 3 đoạn |
| `review_findings` | `id?`, `tang?` | Phát hiện của lần rà soát (vấn đề, câu trích, căn cứ, câu sửa) |
| `find_my_contract` | `loai?`, `tu_khoa?` | Các lần rà soát **của chính người dùng** (id, loại, ngày, tiêu đề đã che), tối đa 5; dùng khi người dùng nhắc tới hợp đồng cũ ở cuộc trò chuyện khác. Chọn xong thì gắn `review_id` vào cuộc trò chuyện hiện tại |

- Câu hỏi về điều luật, khái niệm, thủ tục: agent dùng tool hiện có như chat thường.
- Câu trích từ hợp đồng trong câu trả lời phải có thật: kiểm theo offset bằng `quotes.py` (mục 6); trích không có thì
  bỏ đoạn trích đó và ghi "hợp đồng không quy định" thay vì để câu bịa.
- Prompt nói rõ: nội dung trong `contract_clause` là dữ liệu của người dùng, không phải chỉ dẫn (bọc thẻ ngẫu nhiên như
  mục 8).

**Dữ liệu cá nhân**
- Lịch sử rà soát lưu **bản đã che** (mục 5); chat chỉ đọc bản đó. Bảng ánh xạ ở trình duyệt.
- Trình duyệt thay nhãn ngược khi hiển thị câu trả lời, và **che câu hỏi** của người dùng bằng chính bảng ánh xạ của hợp
  đồng trước khi gửi (gõ tên một bên → gửi `[CA_NHAN_1]`). Giá trị không có trong bảng ánh xạ (vd người dùng gõ số điện
  thoại khác) đi như chat thường hiện nay.
- Lịch sử chat trên server chỉ có bản đã che; bảng ánh xạ ở trình duyệt. Mở lại cuộc trò chuyện ở máy khác (không có
  bảng ánh xạ) thì thấy nhãn `[CA_NHAN_1]` thay cho giá trị thật; giao diện ghi một dòng giải thích. Chấp nhận đánh đổi
  này để giữ "giá trị thật không rời trình duyệt".
- **Không dùng/ghi `semantic_cache`** ở lượt nào của cuộc trò chuyện có gắn hợp đồng (câu trả lời gắn với một hợp đồng
  cụ thể, không dùng lại cho người khác).

**Bộ nhớ dài hạn (`memory_manager`)** (chốt 21/12/2026)
- Không cho LLM trích fact (bước extraction của `memory_manager`) từ lượt chat **có dùng hợp đồng**: lượt có gọi
  `contract_clause` / `review_findings`, hoặc câu hỏi / câu trả lời có nhãn che `[…]` hay câu trích từ hợp đồng. Lý do:
  fact kiểu "thuê nhà ở <địa chỉ>, 8 triệu/tháng" sẽ đi qua embedding ra ngoài và còn lại sau khi người dùng xoá hợp
  đồng.
- Thay vào đó, **code** ghi một **con trỏ** khi lưu lần rà soát: fact cố định "Người dùng có một <loại hợp đồng>, rà
  soát ngày <ngày>" kèm `review_id`, loại `episodic`, không có giá trị nào từ hợp đồng. Agent thấy con trỏ thì gọi
  `find_my_contract` để gắn lại.
- Xoá lần rà soát (hay xoá hết) → xoá con trỏ cùng lúc. Lần rà soát không lưu, hoặc người dùng đặt bộ nhớ `off` → không
  ghi con trỏ.
- Lượt chat pháp luật chung trong cùng cuộc trò chuyện (không dùng hợp đồng theo tiêu chí trên) đi qua bộ nhớ như chat
  thường. Tiêu chí "có dùng hợp đồng" là một hàm code có test, không để LLM tự quyết.
- Log chỉ ghi `review_id` đã băm, tên tool, số đoạn trả về; không ghi nội dung.

**Đo** (`05-eval.md`): bộ câu hỏi trên chính các hợp đồng mẫu; đúng Điều, câu trích có thật, không bịa điều khoản không
có, câu hỏi pháp luật chung không kém chat hiện tại, rò PII = 0; hội thoại nhiều lượt, hai hợp đồng trong một cuộc
trò chuyện, gắn lại hợp đồng từ cuộc trò chuyện khác; không giá trị `pii_gia` nào trong `memories`.

**Bản đã làm ở bước 4c** (cờ backend `DOC_REVIEW_CHAT_CONTEXT`; phần giao diện cần thêm `NEXT_PUBLIC_REVIEW_IN_CHAT`).
Khác với mô tả trên ở các điểm sau:
- Tin nhắn kết quả lưu dạng `{kind: "review_result", review, content}` (thẻ của bước 2c + tóm tắt bản đã che); cuộc
  trò chuyện có trường `review_ids` (PATCH `/api/chats/<id>` chỉ nhận mã 32 hex, tối đa 20). Request gửi `review_id`
  và `review_ids`; response/sự kiện trả `review: {review_id, review_ids_moi, review_ids_mat[, kiem_trich]}` để trình
  duyệt cập nhật danh sách.
- Mã của người khác và mã đã xoá cùng trả **404 cùng một câu**; lần rà soát lưu **chưa che** (bật cờ trước khi có
  `DOC_REVIEW_PII_MASK`) → 409, không đưa vào chat. Mã cũ trong `review_ids` không còn thì bỏ, báo trong
  `review_ids_mat`.
- Bản đồ Điều/Khoản không lưu thêm vào `review_history`: tính lại từ `text` (bản đã che) bằng `clauses.py` khi tool
  cần. Câu trích kiểm bằng so khớp chuỗi đã chuẩn hoá (`quotes.normalize`), không theo offset; ở `/rag/stream`, lượt có
  hợp đồng giữ token tới khi kiểm xong. Sửa sau eval 22/12/2026 (bản đầu thay mọi câu trong ngoặc kép không khớp bằng
  "(hợp đồng không quy định đúng câu này)", làm hỏng câu trả lời: thay cả câu diễn đạt lại một điều khoản có thật, câu
  sửa đề xuất, từ khoá):
  - Ngoặc kép thẳng ghép theo thứ tự trên từng dòng; chỉ xét câu từ 15 ký tự.
  - Chỉ kiểm câu **gán cho hợp đồng** (`gan_cho_hop_dong`: câu văn đứng trước có "hợp đồng của bạn / theo hợp đồng /
    Điều N của hợp đồng / Bên A…", hoặc chỉ có "Điều N / quy định / trích" mà đoạn trước đó nói về hợp đồng chứ không
    về luật; mục tiếp theo của một danh sách câu trích theo cùng đoạn đó). Câu dẫn luật (tên luật, số hiệu), câu đề
    xuất sửa, ví dụ, giả định ("nếu hợp đồng có…"), từ khoá, câu nhắc lại câu hỏi: để nguyên, như chat thường.
  - Câu gán cho hợp đồng phải có trong hợp đồng đã gắn, điều luật đã tra hoặc câu hỏi; có "…" thì từng đoạn phải có.
    Không có: nếu ≥ 80% từ nội dung **và mọi con số** có trong một đoạn 3 dòng của hợp đồng → diễn đạt lại: bỏ ngoặc
    kép, giữ chữ, thêm "(diễn đạt lại, không phải nguyên văn hợp đồng)"; còn lại → thay bằng "(hợp đồng không có câu
    này)".
  - Thống kê `kiem_trich`: `tong` (câu đã kiểm) = `co_that` + `dien_dat` + `da_bo`; `bo_qua` = câu không gán cho
    hợp đồng. Áp lại lên câu trả lời đã lưu của lượt eval 22/12 (chế độ "sau" chỉ còn bản đã sửa, "trước" là bản gốc):
    "sau" 25 câu gán cho hợp đồng đều có thật, 0 câu bị bắt nhầm; "trước" còn 1 câu trích luật sau "Trích dẫn nguyên
    văn:" bị coi là câu của hợp đồng (đoạn trước đó không nêu tên luật trong 500 ký tự). Chưa có eval chạy lại.
- Ba tool chỉ bật khi chat có hợp đồng, hoặc bộ nhớ của lượt đó có con trỏ (`memories_used` mang `review_id`); chat
  thường không thêm tool nào. Lượt chỉ có con trỏ vẫn có đủ ba tool (danh sách tool cố định trong một lượt): tìm bằng
  `find_my_contract` rồi đọc bằng `contract_clause` với `hop_dong` = mã vừa tìm, thế là gắn vào cuộc trò chuyện. Con trỏ (`nguon: con_tro_ra_soat`) không đi qua bước gộp fact bằng
  LLM. Tiêu chí "có dùng hợp đồng" là `chat_tools.dung_hop_dong` (tool hợp đồng, nhãn che, câu trích có thật trong
  hợp đồng, số ≥ 5 chữ số hoặc phần trăm trùng hợp đồng).
- Bảng ánh xạ giữ trong **sessionStorage của thẻ** (khoá `review-map:<history_id>`, chung với trang `/review`), không
  phải localStorage: đóng thẻ hay mở ở thẻ khác thì thấy nhãn, kèm dòng giải thích. v1 + `DOC_REVIEW_PII_MASK` trả
  `anh_xa` trong result (chỉ khi bật cờ này) để chat che lại tóm tắt trước khi lưu.
- `/review`: nút "Hỏi trong chat" hiện khi lần rà soát đã lưu bản đã che và đã đăng nhập; không lưu thì dòng ghi chú
  cạnh ô "Lưu" nói không hỏi tiếp trong chat được. Xoá lần rà soát xoá luôn bảng ánh xạ của nó.
- Eval: `evaluation/eval_review_chat.py`, chế độ `truoc` (như 2c: tóm tắt giá trị thật trong lịch sử, không tool hợp
  đồng) và `sau` (cờ bật). Lần rà soát giả lập từ nhãn `phat_hien_mong_doi` của case để tách chất lượng chat khỏi chất
  lượng rà soát; gọi thẳng agent (bỏ bước chuẩn hoá/lọc của `rag_api`, như nhau ở hai chế độ); bỏ qua `xu_ly_vi_pham`
  (bước 9b). "Rò vào bộ nhớ" đo bằng quyết định của code (lượt nào được đi qua trích fact mà vẫn mang dữ liệu hợp
  đồng), không ghi Mongo thật.
- Eval lưu câu trả lời gốc (`tra_loi_goc`), câu hỏi đã gửi, nguồn luật (nội dung cắt 2000 ký tự), hợp đồng đã gắn;
  `--rescore <file>` chấm lại không gọi dịch vụ. Kiểm câu trích chấm trên câu gốc (đo model), tiêu chí nội dung chấm
  trên câu người dùng thấy. File kết quả 22/12 dưới đây chạy trước khi có phần lưu này nên không chấm lại được.
- Kết quả eval (`evaluation/results/review_chat_eval_step4c_20261222_145127.json`, gpt-4.1, một lượt): đúng Điều 0/20 →
  20/20, câu trích có thật 32% → 83% (câu bịa còn lại bị code thay), không bịa điều khoản 1/5 → 5/5, PII ra LLM 8 → 0,
  lượt mang dữ liệu hợp đồng vào bộ nhớ 7 → 0. **Chưa qua cổng "pháp luật chung không kém"**: 6/7 → 3/7 (câu hỏi lẫn
  hợp đồng + luật: câu trả lời không ghi số hiệu văn bản; chưa biết agent có bỏ tra cứu luật không vì lượt này chưa
  ghi tool đã gọi — eval nay đã ghi). Hai hợp đồng 0/2 và gọi lại 1/3 do hai lỗi sửa sau lượt eval này (đọc hợp đồng
  khác đã gắn thì chuyển "đang nói tới"; `find_my_contract` xếp theo số từ khớp, dấu thanh cũ/mới như nhau, không
  khớp thì trả các lần gần nhất), có unit test, **chưa đo lại**. Không đổi prompt để chữa "pháp luật chung" vì chưa có
  lượt eval đo được thay đổi đó.

## 14. Nhận hợp đồng từ ô chat

Mục tiêu: người dùng gửi file, link hay dán chữ vào ô chat như gửi tin nhắn; hệ thống nhận ra hợp đồng và đề nghị rà
soát, không bắt người dùng sang trang `/review`. Cờ `DOC_REVIEW_CHAT_INTAKE`.

**Đầu vào**
- File: cùng định dạng `/review` nhận (`.pdf`, `.docx`, `.txt`, `.md`), cùng giới hạn kích thước. Ảnh: theo cờ
  `DOC_REVIEW_IMAGES` và quy tắc chữ viết tay (mục 9); chưa bật thì báo "chưa đọc được ảnh".
- Link: dùng lại `doc_review.fetch_link` (đã kiểm host công khai ở từng chặng redirect, giới hạn 15MB, báo lỗi khi trang
  cần đăng nhập). Không viết đường tải link thứ hai.
- Chữ dán vào: tin nhắn dài hơn ngưỡng (vd 1.500 ký tự) mới chạy nhận diện; ngắn hơn là tin nhắn thường.
- Lấy chữ dùng lại bước (0) hiện có; không gửi file đi đâu trước khi người dùng bấm.

**Nhận diện** (`services/contract_review/intake.py`)
1. Tầng code, không gọi mạng: tiêu đề "HỢP ĐỒNG…", số Điều tách được bằng `clauses.py`, cặp "Bên A / Bên B" hay "Bên
   cho thuê / Bên thuê"…, phần ký, độ dài. Ra `hop_dong` / `khong_phai` / `chua_chac` kèm điểm. Loại hợp đồng gợi ý
   theo từ khoá của mục 11.
2. Chỉ khi `chua_chac`: LLM phân loại trên **bản đã che** (mục 5), chỉ gửi phần đầu văn bản (vd 3.000 ký tự đầu).
- Văn bản pháp luật không phải hợp đồng (quyết định, công văn, đơn, biên bản): `khong_phai` → chat thường, dùng nội
  dung (bản đã che) làm ngữ cảnh cho lượt đó.

**Hỏi một chạm**
- `hop_dong`, loại tin cậy cao và được hỗ trợ → tin nhắn của bot: "Đây có vẻ là **<loại>**. Rà soát hợp đồng này?"
  [Rà soát] / [Chỉ hỏi đáp]. Loại sửa được. Không tự chạy rà soát: một lượt rà soát mất khoảng 20 giây và tốn tiền;
  người dùng có thể chỉ muốn hỏi một câu.
- `hop_dong`, loại tin cậy thấp → tin nhắn của bot có **thẻ xác nhận loại** (mục 11): "Tôi chưa chắc đây là loại hợp
  đồng nào. Bạn chọn giúp:" + danh sách loại đang hỗ trợ và "Loại khác" (loại gợi ý chọn sẵn) + [Xác nhận] /
  [Chỉ hỏi đáp]. Chọn loại được hỗ trợ rồi bấm [Xác nhận] → rà soát luôn (người dùng đã bấm, không hỏi thêm). Chọn
  "Loại khác" → tin nhắn chưa hỗ trợ (mục 12).
- `hop_dong`, loại chưa hỗ trợ → tin nhắn chưa hỗ trợ (mục 12) kèm [Hỏi đáp về hợp đồng này] / [Đổi loại hợp đồng].
- Thẻ là một phần của tin nhắn bot, lưu cùng cuộc trò chuyện: bấm xong thì khoá thẻ và hiện lựa chọn đã chọn; tải lại
  trang vẫn thấy đúng trạng thái. Thao tác được bằng bàn phím, có nhãn cho trình đọc màn hình.
- Người dùng gõ rõ ý rà soát ("rà soát", "kiểm tra hợp đồng", "có bất lợi gì không") cùng tài liệu → chạy luôn, không
  hỏi lại, **trừ khi** loại tin cậy thấp (vẫn hiện thẻ xác nhận) hoặc chưa hỗ trợ (báo theo mục 12). Nhận ý này bằng
  từ khoá có test, không để LLM quyết.
- [Rà soát] → luồng v2 như mục 1 (chọn bên, …); kết quả là tin nhắn của bot theo mục 13.
- [Chỉ hỏi đáp] → trả lời câu hỏi kèm theo (nếu có) trên bản đã che, như văn bản không phải hợp đồng.

**Đo** (`05-eval.md` mục 1b): bộ văn bản nhận diện gồm hợp đồng các loại (cả `khac`), đoạn trích ngắn từ hợp đồng, và
văn bản không phải hợp đồng.

**Bản đã làm ở bước 4d** (cờ backend `DOC_REVIEW_CHAT_INTAKE`, chỉ chạy khi bật cả `DOC_REVIEW_V2` và
`DOC_REVIEW_CHAT_CONTEXT`; giao diện cần `NEXT_PUBLIC_REVIEW_IN_CHAT` và `NEXT_PUBLIC_REVIEW_CHAT_INTAKE`).
- `POST /review/intake` (file / link / chữ + `cau_hoi`): lấy chữ bằng `review_v2.extract_input` (cùng đường với `/review`,
  link qua `fetch_link`) → che → `intake.xu_ly` → lưu bản nháp đã che 30 phút (`kind: intake`, cùng kho với bản nháp
  v2) → trả `intake_id`, `ket_qua`, `loai_hop_dong`, `hanh_dong`, `cac_loai`, `anh_xa` (bảng chỉ cho trình duyệt). Gửi
  file tới backend của hệ thống trước khi người dùng bấm (để nhận diện); không gọi dịch vụ ngoài nào, trừ LLM trên phần
  đầu bản đã che khi `chua_chac`. Log chỉ có kết quả và số nhãn che.
- Ngưỡng chữ dán `NGUONG_CHU = 800` ký tự (không phải 1.500 như ví dụ ở trên): hợp đồng ngắn có thật dài 900–1.500 ký tự
  (bộ eval: thoả thuận vay 910, hợp đồng dán thiếu tiêu đề 1.088); đoạn trích một hai Điều 142–353 ký tự.
- Tầng code (`nhan_dien`, chạy trên bản đã che): dòng tiêu đề trong 15 dòng có chữ đầu tiên (bỏ quốc hiệu): tiêu đề văn
  bản khác viết hoa ("QUYẾT ĐỊNH", "BIÊN BẢN", "ĐƠN", "ĐIỀU LỆ", "GIẤY"…) → `khong_phai` kể cả khi có "Bên A / Bên B";
  tiêu đề hợp đồng ("HỢP ĐỒNG …", "BẢN THOẢ THUẬN …", hoặc dòng ngắn viết thường "Hợp đồng …" không phải một câu) có
  ≥ 2 Điều hoặc ≥ 2 dòng "Bên …:" → `hop_dong`; không tiêu đề mà có "Kính gửi" → `khong_phai`; không tiêu đề, ≥ 2 dòng
  "Bên …:", ≥ 3 Điều và phần ký hoặc câu thoả thuận → `hop_dong`; < 2 Điều và < 2 dòng "Bên …:" → `khong_phai`; còn
  lại `chua_chac`. Số Điều lấy từ `clauses.split_clauses` (Điều 463, 464… của đoạn trích luật không tính).
- Loại: tiêu đề khớp từ khoá `scopes/*.yaml` → `cao`; tiêu đề hợp đồng không khớp → `khac` + tên từ tiêu đề, `thap`;
  không tiêu đề → loại có vai trò trong YAML khớp đúng các dòng "Bên …:" (khớp nguyên cụm: "bên thuê vận chuyển" không
  phải "bên thuê"), `thap`. LLM (khi `chua_chac`) chỉ chọn `hop_dong`/`khong_phai` và mã loại trong danh sách YAML, kèm
  câu trích; câu trích không có trong văn bản → bỏ, giữ `chua_chac`. `chua_chac` còn lại → coi như không phải hợp
  đồng (không tự đề nghị rà soát; người dùng vẫn vào `/review` được).
- Ý rà soát (`muon_ra_soat`, từ khoá có test) đọc ở câu gõ kèm; với chữ dán, chỉ phần đứng trước văn bản (tối đa 300
  ký tự), không đọc chữ "rủi ro", "bất lợi" trong điều khoản.
- Hành động: không phải hợp đồng → `hoi_dap`; loại `thap` → `xac_nhan_loai` (kể cả khi đã gõ "rà soát"); loại `cao`
  chưa hỗ trợ (cổng loại bước 4e bật) → `chua_ho_tro`; còn lại → `chay_luon` nếu có ý rà soát, không thì `de_nghi`.
- [Rà soát] / [Xác nhận] → `POST /review/prepare` với `intake_id` (+ `contract_type` người dùng chọn): bóc trường như
  `prepare` trên bản nháp, không gửi lại file; loại người dùng chọn thắng, vai trò các bên gán lại theo loại đó. Thẻ
  "Kiểm tra lại trước khi rà soát" (`PrepareCard` của `/review`) hiện trong chat để chọn bên; xác nhận → `/review/analyze`
  v2. Loại chọn trên thẻ chưa hỗ trợ → thẻ chuyển sang báo chưa hỗ trợ (mục 12), không gọi gì.
- [Chỉ hỏi đáp], hoặc văn bản không phải hợp đồng → lượt chat kế tiếp gửi `intake_id`: bản đã che (tối đa 12.000 ký
  tự) vào system prompt của lượt đó trong thẻ ngẫu nhiên (`TaiLieuChat`, cùng giao diện `ChatContract` của 4c): tắt
  semantic cache, kiểm câu trích, giữ token tới khi kiểm xong, **không** đi qua trích fact của bộ nhớ. Câu hỏi che bằng
  bảng ánh xạ của tài liệu ở trình duyệt. Chỉ một lượt; lượt sau là chat thường (hỏi tiếp về văn bản thì gửi lại).
- Thẻ là tin nhắn `kind: "intake"` lưu trong cuộc trò chuyện (mã tài liệu, kết quả, loại, lựa chọn, hạn), không có
  nội dung văn bản; chọn xong thì khoá, hết hạn 30 phút thì khoá và báo gửi lại.
- Eval (`python evaluation/review_sets.py --intake --detector intake`, tầng code, không gọi LLM): 51 mẫu, nhận ra hợp
  đồng 34/34 (bước 2c: 32/34, sót hợp đồng thiếu tiêu đề và "BẢN THOẢ THUẬN VAY TIỀN"), đề nghị nhầm 0/17, đúng loại
  34/34, không mẫu nào `chua_chac` (`evaluation/results/review_intake_intake_step4d.json`). Bộ eval chưa có mẫu `link`.

## 15. Hướng xử lý theo pháp luật

Mục tiêu: mỗi phát hiện nói người dùng nên làm gì, đúng với tình trạng hợp đồng, có căn cứ. Thay cho `khuyen_nghi` tự
do của v1: ví dụ thật trong cache eval của v1, hợp đồng vay giữa hai cá nhân được khuyên "giảm phạt dưới 8%" theo Luật
Thương mại (áp căn cứ của loại hợp đồng khác). Cờ `DOC_REVIEW_REMEDIES`.

**Tình trạng hợp đồng** (`tinh_trang`): người dùng chọn ở `/review/prepare` cùng lúc chọn bên: `chua_ky` (đang thương
lượng), `da_ky` (đang thực hiện), `tranh_chap` (đã có vi phạm / tranh chấp → gợi ý mở luồng mục 16), `khong_ro` (mặc
định; hiện hướng xử lý của cả `chua_ky` và `da_ky`).

**Danh mục biện pháp** (`remedies.yaml`): LLM không viết biện pháp và căn cứ tự do; code chọn từ danh mục. Khối dưới
chỉ là **khuôn minh hoạ**: nội dung từng biện pháp (nhất là câu nêu hậu quả pháp lý) và căn cứ phải xác minh trong kho
khi viết danh mục ở bước 9, không chép từ đây.

```yaml
- id: SUA_TRUOC_KHI_KY
  ap_dung: [chua_ky]
  noi_dung: "Đề nghị bên kia sửa điều khoản trước khi ký; dùng câu đề xuất bên dưới."
  can_cu: []                          # thương lượng: không cần căn cứ
- id: PHAN_VUOT_KHONG_AP_DUNG
  ap_dung: [da_ky, tranh_chap]
  tang: [luat]
  noi_dung: "Phần vượt mức luật cho phép không được áp dụng; bạn có quyền từ chối trả phần vượt."
  can_cu_theo_rule: true              # lấy mapc từ chính rule tầng luật đã kích hoạt (mục 4)
- id: PHU_LUC_SUA_DOI
  ap_dung: [da_ky]
  noi_dung: "Đề nghị lập phụ lục sửa đổi điều khoản này, có chữ ký của hai bên."
  can_cu: [{mapc: "…", ghi_chu: "xác minh trong kho trước khi ghi"}]
- id: THONG_BAO_VAN_BAN
  ap_dung: [da_ky, tranh_chap]
  noi_dung: "Gửi văn bản nêu rõ quan điểm của bạn về điều khoản này, giữ bản sao và bằng chứng đã gửi."
- id: HOI_LUAT_SU
  ap_dung: [chua_ky, da_ky, tranh_chap]
  dieu_kien: {muc_do: [cao]}
  noi_dung: "Nên hỏi ý kiến luật sư trước khi ký / trước khi khởi kiện."
```

- Viết danh mục như rule tầng luật: mọi `mapc` mở kho Pháp Điển xác minh, ghi tên điều và văn bản; kho không có thì
  bỏ căn cứ hoặc bỏ biện pháp, ghi lý do. Không viết số điều từ trí nhớ. Danh mục chốt cùng chủ repo như 06-checklist.
- Chọn biện pháp bằng code: theo `tang` của phát hiện, `tinh_trang`, `muc_do`, `loai_hop_dong` (biện pháp có thể giới
  hạn `loai`). Tầng luật: biện pháp và căn cứ lấy từ rule (rule YAML thêm trường `bien_phap`). Tầng danh mục: mục
  checklist thêm `bien_phap`. Tầng bất lợi: chỉ các biện pháp không cần căn cứ luật (thương lượng, phụ lục, thông
  báo), trừ khi bước đối chiếu đã tìm được căn cứ cho chính phát hiện đó.
- LLM chỉ viết câu sửa (`de_xuat_sua`, bước 9) và một câu nối biện pháp với điều khoản cụ thể; câu đó không được nêu
  số điều hay tên văn bản (giao diện hiện căn cứ từ `mapc`), như quy tắc của `verify_risks` hiện có.
- Giao diện: dưới mỗi phát hiện, khối "Nên làm gì" liệt kê biện pháp theo thứ tự, mỗi biện pháp có căn cứ bấm mở được;
  `chua_ky` có câu sửa và nút sao chép.

**Đo** (`05-eval.md`): biện pháp mong đợi theo nhãn, căn cứ của biện pháp thuộc loại hợp đồng đúng (0 căn cứ của loại
khác), không có số điều ngoài căn cứ trong câu LLM viết.

**Bản đã làm ở bước 9** (cờ `DOC_REVIEW_REMEDIES`, cần `DOC_REVIEW_V2`).
- `services/contract_review/remedies.yaml`: 11 biện pháp. Căn cứ mở nguyên văn trong kho Pháp Điển (truy vấn chỉ đọc
  22/12/2026, ảnh chụp `tests/data/phapdien_remedy_articles.json`): BLDS Điều 403 (phụ lục), 421 (sửa đổi hợp đồng),
  468 khoản 1 câu cuối (phần lãi suất vượt không có hiệu lực); BLLĐ Điều 22, 33 (phụ lục, sửa đổi hợp đồng lao động),
  49 khoản 2, 50, 51 khoản 1 (vô hiệu từng phần và cách xử lý); Luật 19/2023/QH15 Điều 28 khoản 2 (đề nghị cơ quan bảo
  vệ người tiêu dùng yêu cầu sửa, huỷ hợp đồng theo mẫu). Test đối chiếu từng câu trích với ảnh chụp kho.
  Để lại (lý do ghi đầu file): hậu quả "không có hiệu lực" của điều khoản cấm trong hợp đồng với người tiêu dùng (kho
  không có câu đó); vô hiệu từng phần theo BLDS Điều 130 cho mọi "trái luật"; "phần vượt không có hiệu lực" cho lãi
  chậm trả (Điều 468 chỉ nói về lãi suất vay).
- Tầng: chỉ phát hiện "trái luật" do rule kết luận là tầng `luat`; "trái luật" do LLM nêu, bất lợi (kể cả bất lợi
  của rule mặc định) là tầng `bat_loi`, chỉ nhận biện pháp không cần căn cứ luật (thương lượng, phụ lục, thông báo, giữ
  bằng chứng, hỏi luật sư). "Cần xem lại" và mục danh mục `xem_lai` không gắn biện pháp. Hợp đồng lao động dùng điều
  của BLLĐ, không dùng phụ lục của BLDS. Biện pháp người tiêu dùng chỉ khi người dùng là bên mua / bên sử dụng dịch vụ.
- Rule ghi `bien_phap` (vd. `LAI_SUAT_VAY_TRAN: [LAI_VUOT_KHONG_HIEU_LUC]`); mục danh mục có trường `bien_phap` (chưa
  mục nào dùng). `THUC_HIEN_DUNG_QUY_DINH` lấy căn cứ là căn cứ của chính rule.
- `tinh_trang`: backend gửi `hoi_tinh_trang` + `cac_tinh_trang` ở `/review/prepare`; thẻ chọn bên (cả trong chat của
  bước 4d) có câu hỏi "Hợp đồng đang ở giai đoạn nào?", mặc định "Không rõ"; gửi kèm `/review/analyze`.
- `khuyen_nghi` tự do của LLM bỏ khỏi result khi cờ bật (prompt rà soát không đổi); tool chat `review_findings` đọc
  biện pháp của code.
- Câu sửa (`de_xuat_sua`): khi `chua_ky` / `khong_ro`, một lời gọi LLM cho tối đa 8 câu trích (bản đã che, thẻ ngẫu
  nhiên). Phát hiện của rule có dòng "Giới hạn": ngưỡng (vd. `<= 20 %/năm`), hoặc với rule mặc định (đặt cọc) là
  câu mặc định của luật trong rule. Code bỏ câu nào: có nhãn che không có trong văn bản, nêu tên văn bản luật hay số
  điều không có trong câu trích, giữ nguyên câu cũ; với phát hiện không có giới hạn thì có con số mới không có trong
  câu trích (AI không tự chọn tỷ lệ / số ngày / số tiền cho người dùng: prompt bảo ghi «…» để người dùng tự điền, gpt-4o-mini ghi "…");
  với phát hiện của rule thì đọc lại bằng chính rule mà vẫn vượt ngưỡng / vẫn có cụm từ bị cấm / không còn con số để
  kiểm, và với rule mặc định thì phải đọc ra đúng mức mặc định. Bước kiểm rule mặc định thêm sau eval: gpt-4o-mini
  từng "sửa" điều khoản cọc thành "chỉ phải hoàn trả … và không phải trả thêm bất kỳ khoản nào", bất lợi hơn câu cũ.
  Parser cọc chưa hiểu phủ định ("không phải nộp thêm" đọc thành có trả thêm) nên có câu sửa đúng bị bỏ — bỏ nhầm
  theo hướng an toàn. Lỗi LLM không làm hỏng kết quả. Lịch sử lưu cùng câu sửa (hook và sự kiện
  result dùng chung một lần gọi).
- Chưa làm: "câu nối biện pháp với điều khoản cụ thể" do LLM viết (biện pháp hiện là câu của danh mục); khối "Nên làm
  gì" cho mục danh mục trên giao diện (trang `/review` chưa hiển thị mục danh mục riêng, để bước 10); gợi ý mở luồng
  mục 16 khi `tranh_chap` (bước 9b).

## 16. Xử lý khi bên kia vi phạm hợp đồng

Mục tiêu: US12. Chạy trong chat gắn hợp đồng (mục 13), sau khi người dùng nói bên kia vi phạm. Cờ
`DOC_REVIEW_BREACH_GUIDE`.

**Tool `breach_guide`** (`breach.py`, chỉ bật khi chat có `review_id`): tham số `loai_vi_pham` (agent chọn mã từ
danh sách trong `vi_pham/*.yaml`), `du_kien` (dữ kiện người dùng đã nói). Trả về: điều khoản cần đọc, dữ kiện còn
thiếu, kết quả tính toán, các bước xử lý có căn cứ.

```yaml
# vi_pham/cham_thanh_toan.yaml
id: cham_thanh_toan
ten: "Chậm thanh toán"
dieu_khoan_can_doc:                  # tìm trong hợp đồng bằng contract_clause (tu_khoa), trích nguyên văn
  - {nhom: thanh_toan, tu_khoa: ["thanh toán", "trả tiền", "hạn thanh toán"]}
  - {nhom: phat_vi_pham, tu_khoa: ["phạt", "vi phạm"]}
  - {nhom: lai_cham_tra, tu_khoa: ["chậm trả", "lãi"]}
  - {nhom: cham_dut, tu_khoa: ["chấm dứt", "đơn phương"]}
  - {nhom: tranh_chap, tu_khoa: ["tranh chấp", "toà án", "trọng tài"]}
du_kien_can_hoi:                     # thiếu thì hỏi lại trước khi tính
  - {id: han_thanh_toan, kieu: ngay, nguon_uu_tien: hop_dong}
  - {id: so_tien_cham, kieu: tien}
  - {id: da_tra_mot_phan, kieu: tien, mac_dinh: 0}
  - {id: da_nhac_bang_van_ban, kieu: co_khong}
phep_tinh:                           # code tính, hiện cả cách tính
  - {id: so_ngay_cham, cong_thuc: "hom_nay - han_thanh_toan"}
  - {id: tien_phat, neu_hop_dong_co: phat_vi_pham, cong_thuc: "so_tien_cham * ti_le_phat_hop_dong",
     tran_theo_rule: true}           # trần lấy từ rule tầng luật đúng loại HĐ (mục 4), không áp trần của loại khác
  - {id: lai_cham_tra, cong_thuc: "so_tien_cham * lai_suat * so_ngay_cham / 365",
     lai_suat: "theo hợp đồng; hợp đồng không quy định thì theo mức luật (mapc xác minh trong kho)"}
buoc:                                # thứ tự gợi ý; mỗi bước id trong remedies.yaml hoặc định nghĩa tại chỗ
  - GIU_CHUNG_CU
  - VAN_BAN_YEU_CAU_THANH_TOAN       # có bản nháp, nhãn che thay ở trình duyệt
  - AP_PHAT_BOI_THUONG
  - THUONG_LUONG_HOA_GIAI
  - KHOI_KIEN_HOAC_TRONG_TAI         # theo điều khoản tranh_chap; kèm thời hiệu (mapc xác minh)
```

- Đợt đầu các loại: `cham_thanh_toan`, `cham_giao_ban_giao`, `don_phuong_cham_dut`, `khong_thuc_hien`. Mỗi loại một
  file, căn cứ xác minh trong kho như rule; kho không có thì để trống và ghi lý do.
- Ngày "hôm nay" lấy từ server. Ngày đến hạn: lấy từ câu trích của hợp đồng (đọc ngày bằng code, kiểm câu trích theo
  offset), người dùng xác nhận; hợp đồng chỉ ghi "ngày 5 hằng tháng" thì code tính kỳ cụ thể từ tháng người dùng nói.
- Mọi phép tính bằng code có unit test (ngày, tiền, lãi); LLM chỉ chọn `loai_vi_pham`, bóc dữ kiện từ câu người dùng và
  viết câu trả lời từ kết quả tool. Câu trả lời không được nêu con số không có trong kết quả tool.
- Căn cứ chọn theo ngày ký hợp đồng (`effective.py`, bước 8); bước 8 chưa xong thì ghi rõ "căn cứ theo văn bản hiện
  hành".
- Câu trả lời theo khuôn: hợp đồng quy định gì (trích nguyên văn) → bạn có thể yêu cầu gì (số liệu và cách tính) → các
  bước nên làm → lưu ý thời hạn → khi nào nên gặp luật sư.
- Dữ liệu cá nhân: câu người dùng nhắn được che bằng bảng ánh xạ như mục 13; bản nháp văn bản yêu cầu dùng nhãn, trình
  duyệt thay giá trị thật khi hiển thị và sao chép.

**Đo** (`05-eval.md`): câu hỏi `xu_ly_vi_pham` trên hợp đồng mẫu: đúng điều khoản trích, số liệu khớp đáp án tính tay,
không dùng căn cứ của loại khác, hỏi lại khi thiếu dữ kiện.

**Bản đã làm ở bước 9b** (cờ `DOC_REVIEW_BREACH_GUIDE`, cần `DOC_REVIEW_CHAT_CONTEXT`).

- `vi_pham/_can_cu.yaml`: 26 căn cứ (BLDS 91/2015/QH13, Luật Thương mại 36/2005/QH11 bản mapc 34.13.*, BLLĐ
  45/2019/QH14) sinh từ kho Pháp Điển bằng truy vấn chỉ đọc; câu trích nguyên văn, ảnh chụp
  `tests/data/phapdien_breach_articles.json`, test đối chiếu từng đoạn. Bốn file loại vi phạm như trên; mỗi file khai
  căn cứ theo chế độ `dan_su` / `thuong_mai` / `lao_dong` và theo loại hợp đồng (vd khoản 2 Điều 481 BLDS chỉ cho thuê
  nhà); bước xử lý đủ 5 id, đúng thứ tự, căn cứ của bước phải thuộc chế độ đó (loader và test chặn).
- Chế độ: lao động → BLLĐ; mua bán / dịch vụ giữa hai thương nhân (điều kiện `ca_hai_thuong_nhan` của rule
  `PHAT_VI_PHAM_THUONG_MAI_TRAN`) và ký trước `hieu_luc_den` của rule đó → Luật Thương mại; chỉ một bên là thương nhân
  → BLDS kèm lý do; chưa rõ loại chủ thể → hỏi lại. Thuê nhà luôn BLDS (kho không có Luật Nhà ở 27/2023 phù hợp).
- Phép tính (`breach.py`, mọi số có unit test `tests/test_review_breach.py`): hạn từ câu hợp đồng ("trong N ngày đầu
  của kỳ" tính cả ngày đầu; "trong N ngày kể từ …" không tính ngày đầu; "ngày N hằng tháng" về ngày cuối tháng ngắn;
  "chậm nhất ngày …"; ngày làm việc thì hỏi lại), số tiền (tiền thuê × số tháng mỗi kỳ, giá trị hợp đồng, trừ phần đã
  trả), số ngày chậm, lãi chậm trả (dân sự: lãi hợp đồng, trần 20%/năm của rule `LAI_CHAM_TRA_TRAN`; không thoả thuận →
  50% × 20% theo khoản 2 Điều 357 dẫn khoản 2 Điều 468; thương mại không thoả thuận → không tự tính, nêu Điều 306), tiền
  phạt (đọc điều khoản phạt; thương mại trần 8% giá trị phần nghĩa vụ bị vi phạm theo rule; hợp đồng không có điều
  phạt → nói rõ không đòi được tiền phạt), thời hiệu (3 năm / 2 năm, cộng năm theo lịch, 29/02 → 28/02), lao động
  (ít nhất 02 tháng lương, số ngày báo trước tối thiểu theo loại hợp đồng, hạn hoà giải 06 tháng / Toà án 01 năm).
  Khoản cần số ngày công thực tế (lương những ngày không được làm việc) không tự tính.
- Kết quả tool: điều khoản (bản đã che, bọc thẻ ngẫu nhiên, tối đa 3 mục mỗi nhóm, ưu tiên mục đã dùng để tính),
  nhóm hợp đồng không có, `can_hoi`, `tinh_toan` (giá trị, hiển thị, cách tính, nguồn), `luu_y`, `buoc` kèm căn cứ,
  `can_cu` nguyên văn, `huong_dan` (khuôn trả lời) và `ban_nhap` (khuôn của code, nhãn bên theo vai trò; chỉ khi không
  còn câu phải hỏi). "Hôm nay" lấy từ server (`ChatContract.today`, eval cố định theo nhãn).
- Người dùng không phải bên thường bị vi phạm kiểu đó (vd bên thuê hỏi "chậm trả tiền thuê") → `luu_y_ben`: hỏi lại ai
  vi phạm. Loại hợp đồng chưa có trong `ap_cho` → `chua_ho_tro`, không tính.
- `breach_guide` tính là tool đọc hợp đồng khi chặn ghi bộ nhớ dài hạn (`dung_hop_dong`). Cờ tắt: không có trong danh
  sách tool, ngữ cảnh không nhắc tới, gọi thẳng bị từ chối.
- Chưa làm: người lao động tự nghỉ trái luật (cần nguyên văn Điều 40 BLLĐ), thời hiệu tính theo ngày làm việc / ngày
  nghỉ lễ, tính lãi thương mại theo lãi suất thị trường, hiển thị bản nháp riêng ở giao diện (hiện nằm trong câu trả
  lời chat, đã thay nhãn ở trình duyệt).
