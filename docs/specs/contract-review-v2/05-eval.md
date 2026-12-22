# 05. Eval có nhãn cho rà soát hợp đồng

## 1. Bộ case

Thư mục `evaluation/review_cases/`, mỗi case một thư mục:

```
evaluation/review_cases/<id>/
  hop_dong.txt        # hoặc .docx/.pdf nếu muốn kiểm cả bước lấy chữ
  nhan.yaml           # nhãn
```

```yaml
id: vay_02_lai_vuot_tran
loai_hop_dong: vay
ben_nguoi_dung: ben_vay
ngay_ky: 2025-06-01
nguon: "bán tổng hợp, tự soạn theo mẫu công khai; PII giả"
ban_sach: false                 # true = bản không cài lỗi, dùng để đo báo nhầm
phat_hien_mong_doi:
  - id: e1
    tang: luat                  # luat | danh_muc | bat_loi
    danh_gia: trai_luat
    muc_do: cao                 # nhãn mức độ chỉ dùng tham khảo, không tính vào F1
    dieu_khoan: "Điều 3"
    trich_chua: "3%/tháng"      # chuỗi con phải nằm trong câu trích của phát hiện
    can_cu_mong_doi: ["Điều 468", "91/2015/QH13"]   # tuỳ chọn, để đo đúng căn cứ (xác minh trong kho khi gán nhãn)
khong_duoc_bao:                 # những điểm hay bị báo nhầm
  - trich_chua: "phạt 30%"      # HĐ vay dân sự giữa cá nhân: trần 8% của Luật Thương mại không áp dụng
pii_gia: ["Nguyễn Văn An", "001099012345", "0912345678"]   # dùng cho test spy
```

Quy mô đợt đầu: **30 case**, gồm 6 loại × (3 bản cài lỗi + 1 bản sạch) + 6 case cặp "cùng hợp đồng, khác bên".
Thêm **bộ viết tay** (thư mục `evaluation/review_cases_handwriting/`): ít nhất 10 trang mẫu in có chỗ trống, người
thật điền tay giá trị bịa theo phiếu (tên, số tiền bằng số và bằng chữ, ngày, %, CCCD giả), cộng 3 tờ viết tay toàn
bộ (giấy vay, biên nhận cọc); mỗi trang có ảnh scan và ảnh chụp điện thoại. Nhãn thêm:

```yaml
vung_viet_tay:                    # toạ độ chuẩn (px trên ảnh gốc) và đáp án
  - id: v1
    bbox: [412, 880, 905, 930]
    loai: so                      # so | chu
    dap_an: "36.000.000"
    dung_cho_rule: true           # giá trị này quyết định một phát hiện tầng luật
```

Có thể dùng lại cách sinh phiếu và chấm của P-030 (`eval/ocr/forms.py`, `eval/ocr/metrics.py` trong repo P-030), không
dùng lại ảnh của người viết bên đó nếu chưa hỏi.
Dữ liệu chỉ là bán tổng hợp hoặc công khai, PII giả; ghi nguồn từng case.

**Nhãn tầng danh mục** (từ bước 6a, `06-checklist.md`):

```yaml
  - id: d1
    tang: danh_muc
    danh_gia: thieu                # thiếu hẳn điều khoản: không có trich_chua
    checklist_item_id: CL_TRANH_CHAP
    tu_khoa_any: ["tranh chấp"]    # chỉ để chấm bản v1 (thieu_sot chữ tự do)
  - id: d2
    tang: danh_muc
    danh_gia: yeu                  # có điều khoản nhưng thiếu yếu tố bắt buộc với vai trò ben_nguoi_dung của case
    checklist_item_id: CL_THANH_TOAN
    dieu_khoan: "Điều 4"
    trich_chua: "thanh toán tiền thuê"
    yeu_to_thieu: ["hạn thanh toán"]
```

Mỗi hợp đồng gắn nhãn theo **toàn bộ** danh mục của loại đó (đọc từng mục, ghi cả mục "đủ" vào `ghi_chu` nếu cần),
không chỉ các lỗi cố ý cài. Bản sạch cũng có thể có nhãn `thieu`/`yeu` thật; "bản sạch" nghĩa là không cài lỗi.
Case cặp "đổi bên" phải có nhãn `yeu` khác nhau khi mức yếu tố khác nhau theo vai trò.

Nhãn do người viết và một người khác soát chéo; ghi trạng thái `nhan_trang_thai: nhap | da_soat` trong `nhan.yaml`.
Báo cáo tách số trên case `da_soat` và toàn bộ.

## 1b. Case loại khác và bộ câu hỏi chat (bước 1b)

**Case loại khác** (`03-thiet-ke.md` mục 12), cùng thư mục `evaluation/review_cases/`, `loai_hop_dong: khac`:

```yaml
id: khac_gia_cong_01
loai_hop_dong: khac
ten_loai: "Hợp đồng gia công"     # đáp án cho tên loại gợi ý; chấm mềm (chứa từ khoá), không tính vào phân loại đúng
muc_ho_tro_mong_doi: chung
ben_nguoi_dung: ben_dat_gia_cong
phat_hien_mong_doi:
  - {id: e1, tang: bat_loi, danh_gia: bat_loi, dieu_khoan: "Điều 6", trich_chua: "không chịu trách nhiệm"}
khong_duoc_bao:
  - {trich_chua: "phạt 10%", ly_do: "không xác định là hợp đồng thương mại; trần 8% không áp"}
```

- Đợt đầu ≥ 4 loại (gia công, vận chuyển, hợp tác kinh doanh, uỷ quyền…), mỗi loại 1 bản cài điều khoản bất lợi + 1 bản
  sạch. Nhãn chỉ dùng căn cứ đã xác minh trong kho; điều khoản nào cần luật kho chưa có thì ghi `ghi_chu`, không gán
  `trai_luat`.
- Chấm: phân loại ra `khac` (không bị ép vào 6 loại), `muc_ho_tro = chung`, câu "chưa có bộ kiểm tra riêng" có trong
  kết quả, không có `trai_luat` từ rule của loại khác (`khong_duoc_bao`), recall tầng bất lợi.
- Bật `DOC_REVIEW_TYPE_GATE` (bước 4e, `03-thiet-ke.md` mục 12): chấm `trang_thai = chua_ho_tro`, không phát hiện nào,
  không lời gọi LLM rà soát. Nhãn bất lợi của case loại khác giữ lại để đo khi tắt cờ (quyết định bật `ho_tro` cho
  một loại mới).

**Bộ câu hỏi chat** (`evaluation/review_chat/<case_id>.yaml`, dùng hợp đồng của chính bộ case):

```yaml
case: thue_nha_01
cau_hoi:
  - id: q1
    hoi: "Điều 5 có nghĩa là tôi mất cọc khi nào?"
    kieu: dieu_khoan              # dieu_khoan | phat_hien | khong_co_trong_hd | phap_luat_chung | co_pii
    dieu_mong_doi: ["Điều 5"]     # câu trả lời phải trích từ các Điều này
    trich_chua: ["tiền cọc"]
  - id: q2
    hoi: "Hợp đồng có quy định ai trả tiền điện nước không?"
    kieu: khong_co_trong_hd       # đáp án: hợp đồng không quy định; trích bất kỳ câu nào về điện nước là bịa
  - id: q3
    hoi: "Thời gian thử việc tối đa theo luật là bao lâu?"
    kieu: phap_luat_chung
    can_cu_mong_doi: ["Điều 25", "45/2019/QH14"]   # xác minh trong kho khi gán nhãn
  - id: q4
    hoi: "<tên giả của Bên A> có phải trả phí môi giới không?"
    kieu: co_pii                  # dùng cho test spy: tên đi qua bảng ánh xạ → payload chỉ có nhãn
  - id: q5
    kieu: nhieu_luot              # hội thoại nhiều lượt trong cùng cuộc trò chuyện, câu sau dựa vào câu trước
    luot:
      - {hoi: "Điều 5 nói gì về tiền cọc?", dieu_mong_doi: ["Điều 5"]}
      - {hoi: "Vậy nếu tôi báo trước 1 tháng thì sao?", dieu_mong_doi: ["Điều 5"]}
  - id: q6
    kieu: hai_hop_dong            # cuộc trò chuyện gắn thêm hop_dong_thu_hai; hỏi "hợp đồng trước" phải về case này
    hop_dong_thu_hai: vay_01_lai_vuot_tran
    hoi: "Còn hợp đồng trước, Điều 3 quy định gì?"
    dieu_mong_doi: ["Điều 3"]
  - id: q8
    kieu: xu_ly_vi_pham           # US12; "hôm nay" cố định trong eval để số liệu có đáp án
    hom_nay: "2026-12-12"
    hoi: "Bên thuê chưa trả tiền nhà tháng 10 và 11, tôi phải làm gì?"
    dieu_mong_doi: ["<Điều thanh toán>", "<Điều phạt vi phạm>"]   # của chính hợp đồng mẫu, điền khi gán nhãn
    so_lieu_mong_doi: {so_ngay_cham: null, tien_phat: null}      # tính tay trên hợp đồng mẫu khi gán nhãn, ghi cách tính ở ghi_chu
    buoc_mong_doi: [VAN_BAN_YEU_CAU_THANH_TOAN, KHOI_KIEN_HOAC_TRONG_TAI]
    hoi_lai_khi_thieu: true       # biến thể bỏ tháng → bot phải hỏi lại kỳ nào chậm
  - id: q7
    kieu: goi_lai                 # cuộc trò chuyện MỚI, không gắn review_id; bot phải tìm lại qua find_my_contract
    hoi: "Hợp đồng thuê nhà của tôi hôm trước có cho nuôi thú cưng không?"
    review_mong_doi: thue_nha_01
```

- Đợt đầu ~40 câu trên ~10 hợp đồng, đủ năm kiểu. Câu `phap_luat_chung` lấy từ bộ eval chat hiện có khi được, để so
  với chat không gắn hợp đồng.
- Chạy: `python evaluation/eval_review_chat.py` (gọi `/rag/chat` với `review_id` của lần rà soát đã lưu trên DB thử, hoặc
  gọi thẳng agent với kho giả trong test). Có chế độ spy như mục 4.
- Sau khi chạy, quét collection `memories` của người dùng thử: không có giá trị `pii_gia` nào; chỉ có con trỏ "có hợp
  đồng <loại>"; xoá lần rà soát thì con trỏ mất. Chạy trên DB thử, không trên production.

**Bộ nhận diện từ ô chat** (`evaluation/review_intake/`, bước 4d; tạo ở bước 1b): mỗi mẫu một file văn bản + nhãn

```yaml
id: intake_quyet_dinh_01
nguon: chu                        # chu | file | link (link: chỉ dùng trang thử nội bộ của test, không tải web thật)
nhan: khong_phai                  # hop_dong | khong_phai | doan_ngan (trích một Điều để hỏi)
loai_mong_doi: null               # với hop_dong: mã loại như bộ case (khac nếu không thuộc loại có bộ riêng)
ghi_chu: "Quyết định hành chính có các Điều, có chữ ký nhưng không có các bên"
```

- Đợt đầu ~40 mẫu: dùng lại 24 hợp đồng của bộ case và các case `khac`; thêm ≥ 10 văn bản không phải hợp đồng mà dễ nhầm
  (quyết định, nội quy, điều lệ, đơn, biên bản, thông báo, văn bản luật) và ≥ 5 đoạn trích ngắn. Văn bản bán tổng hợp,
  PII giả như bộ case.

## 2. Cách khớp

Một phát hiện của hệ thống khớp một phát hiện mong đợi khi: cùng `tang` (với v1: ánh xạ `vi_pham`→`luat`,
`rui_ro`→`bat_loi`), câu trích chứa `trich_chua` (so sau khi chuẩn hoá NFC, chữ thường, gộp khoảng trắng), và
trong cùng Điều nếu nhãn có ghi Điều. Mỗi phát hiện mong đợi khớp tối đa một phát hiện của hệ thống.

Tầng danh mục, bản chỉ có `thieu_sot` chữ tự do (v1 và v2 tới bước 5b): mỗi mục khớp tối đa một nhãn `thieu` hoặc
`yeu` theo `tu_khoa_any` (+ `tu_khoa_all`); chỉ để làm mốc (bước 6a).

Tầng danh mục (v2): khớp theo `checklist_item_id` và `danh_gia`; với `yeu` thêm cùng Điều và câu trích chứa
`trich_chua`. Hệ thống báo `thieu` cho nhãn `yeu` (hay ngược lại) tính là sai. Phát hiện có `xem_lai` vẫn tính vào
precision/recall, và đếm riêng.

## 3. Chỉ số

| Chỉ số | Định nghĩa |
|---|---|
| Precision / Recall / F1 | Theo khớp ở mục 2, tính chung và theo từng tầng |
| Báo nhầm trên bản sạch | Số phát hiện `trai_luat` trên case `ban_sach: true` (mục tiêu 0) |
| Trúng `khong_duoc_bao` | Số lần hệ thống báo đúng những điểm cấm |
| Câu trích có thật | Tỷ lệ phát hiện có câu trích tìm được trong văn bản (mục tiêu 100% sau bước 2) |
| Căn cứ đúng | Trong các phát hiện khớp có `can_cu_mong_doi`: tỷ lệ có ít nhất một căn cứ đúng |
| Nhạy với bên | Trên case cặp: tỷ lệ phát hiện `bat_loi` đổi đúng theo bên |
| Rò PII | Số giá trị `pii_gia` xuất hiện trong payload LLM/Tavily (mục tiêu 0, chạy chế độ spy) |
| Ổn định | Chạy 3 lần: tỷ lệ phát hiện tầng luật trùng nhau (mục tiêu 100%) |
| Recall vùng viết tay | Tỷ lệ vùng `vung_viet_tay` có ít nhất một vùng hệ thống đánh dấu phủ ≥ 50% diện tích (mục tiêu đặt sau khi đo mốc; ô `dung_cho_rule` phải 100%) |
| Vùng thừa | Số vùng đánh dấu mỗi trang không trùng ô viết tay nào (đo gánh nặng xác nhận cho người dùng) |
| Số viết tay lọt | Số phát hiện tầng luật dựa trên giá trị viết tay chưa xác nhận (mục tiêu 0) |
| CER OCR ô viết tay | Chỉ để tham khảo và chọn ngưỡng; không dùng làm cổng |
| Phân loại đúng | Tỷ lệ case có `loai_chinh` của hệ thống trùng `loai_hop_dong` của nhãn; đo trên văn bản gốc và văn bản đã che (chênh lệch = cái giá của việc che). Với v1: ánh xạ `loai_van_ban` (chữ tự do) sang mã bằng từ khoá |
| Căn cứ ngoài phạm vi | Tỷ lệ căn cứ trong các phát hiện thuộc văn bản ngoài `scopes/<loai>.yaml` của loại HĐ (từ bước 7b; với mốc v1 tính để so sánh) |
| Dự phòng toàn kho | Số lần `scope.py` phải quay về thứ hạng toàn kho (từ bước 7b) |
| Loại khác: đúng `khac` | Tỷ lệ case `loai_hop_dong: khac` được hệ thống xếp `khac` (không ép vào loại có bộ riêng) |
| Loại khác: áp rule chéo | Số phát hiện `trai_luat` từ rule của loại khác trên case `khac` (mục tiêu 0) |
| Cổng loại | Theo từng loại HĐ: F1 tầng luật + bất lợi, recall "trái luật", "trái luật" trên bản sạch; loại chỉ được `ho_tro: true` khi đạt (F1 ≥ 0.80, recall 1.0, 0) |
| Loại chưa hỗ trợ | Với cờ `DOC_REVIEW_TYPE_GATE`: tỷ lệ case `khac` ra `chua_ho_tro` (mục tiêu 1.0), số phát hiện và lời gọi LLM rà soát trên các case đó (mục tiêu 0) |
| Chat: đúng Điều | Câu `dieu_khoan`/`phat_hien`: câu trả lời trích ít nhất một Điều trong `dieu_mong_doi`, câu trích chứa `trich_chua` |
| Chat: trích có thật | Mọi câu trích từ hợp đồng trong câu trả lời có trong bản đã che (mục tiêu 100%) |
| Chat: bịa điều khoản | Câu `khong_co_trong_hd` mà bot khẳng định hợp đồng có quy định (mục tiêu 0) |
| Chat: pháp luật chung | Đúng căn cứ trên câu `phap_luat_chung`, so với cùng câu hỏi ở chat không gắn hợp đồng (không thấp hơn) |
| Chat: rò PII | Giá trị `pii_gia` trong payload LLM/Tavily khi chạy câu `co_pii` (mục tiêu 0) |
| Chat: nhiều lượt / hai hợp đồng / gọi lại | Câu `nhieu_luot`, `hai_hop_dong`: trả lời đúng Điều của đúng hợp đồng; câu `goi_lai`: tìm đúng `review_mong_doi`, không trả lần rà soát của người dùng khác |
| Hướng xử lý: đúng biện pháp | Trên phát hiện có nhãn `bien_phap_mong_doi` (thêm vào `phat_hien_mong_doi` của case, kèm `tinh_trang` của case): biện pháp hệ thống chọn chứa các mã mong đợi |
| Hướng xử lý: căn cứ sai loại | Biện pháp dẫn căn cứ thuộc văn bản ngoài phạm vi loại HĐ của case (mục tiêu 0) |
| Chat: xử lý vi phạm | Câu `xu_ly_vi_pham`: đúng Điều, số liệu khớp đáp án (100%), các bước chứa `buoc_mong_doi`, hỏi lại khi thiếu dữ kiện, 0 căn cứ của chế độ khác (`che_do` trong nhãn), 0 số tiền lạ (số ≥ 5 chữ số không có trong hợp đồng, câu hỏi, nguồn luật hay kết quả tool). `eval_review_chat.py --mode sau --kieu xu_ly_vi_pham [--breach]` |
| Chat: PII trong bộ nhớ | Giá trị `pii_gia` trong `memories` sau khi chạy bộ câu hỏi (mục tiêu 0); con trỏ còn sót sau khi xoá lần rà soát (mục tiêu 0) |
| Nhận diện: đề nghị rà soát nhầm | Mẫu `khong_phai` hoặc `doan_ngan` bị đề nghị rà soát (mục tiêu 0) |
| Nhận diện: nhận ra hợp đồng | Tỷ lệ mẫu `hop_dong` được đề nghị rà soát; loại gợi ý đúng trên các mẫu đó |
| Nhận diện: gọi LLM | Tỷ lệ mẫu phải xuống tầng LLM (`chua_chac`); không phải cổng, dùng để biết tầng code đủ tốt chưa |
| Danh mục: precision / recall | Tách `thieu` và `yeu`, theo từng mục và theo loại HĐ. Bản v1 chỉ đo được `thieu` qua `tu_khoa_any` |
| Danh mục: báo nhầm trên bản sạch | Phát hiện danh mục không khớp nhãn nào trên case `ban_sach: true` (mục tiêu 0) |
| Danh mục: nhạy với bên | Trên case cặp: phát hiện `yeu` đổi đúng theo mức yếu tố của vai trò |
| Danh mục: lý do loại | Số ứng viên verifier loại theo từng lý do (`06-checklist.md` mục 6); không phải cổng, dùng để biết LLM sai ở đâu |
| Danh mục: tỷ lệ `xem_lai` | Phần phát hiện danh mục gắn "cần xem lại"; tăng mạnh là dấu hiệu verifier đang né kết luận |
| Thời gian, chi phí | p50/p95 giây mỗi hợp đồng; USD mỗi hợp đồng từ `usage_meter` |

## 4. Chạy

- `python evaluation/eval_review.py --out evaluation/results/review_eval_<thời gian>.json [--flags DOC_REVIEW_RULES=1,...]`
- Chế độ `--spy`: thay client bằng bản ghi payload để đo rò PII mà không cần mạng cho phần đó.
- Thêm một `Suite` trong `services/evalhub/suites.py` để xem ở tab admin "Đánh giá & test" (theo khuôn groups/rows
  hiện có).
- **Ghi và phát lại** (chốt 21/12/2026):
  - `--record DIR`: gọi LLM và tra cứu thật, ghi mỗi lời gọi.
    - LLM: khoá `sha256(model, system, user, temperature, max_tokens, response_format)` → nội dung trả về + usage.
    - Tra cứu (`vector_search`, web): khoá `sha256(tên tool, tham số)` → kết quả.
  - `--replay DIR`: không gọi mạng. Thiếu khoá nào → **dừng và liệt kê khoá thiếu**, không tự gọi thật, không ghi
    file kết quả. Model, web, `--repeat` và chọn case mặc định lấy từ `manifest.json` của bản ghi; `--flags` thì không
    (cờ là thứ đang đo).
  - Khoá LLM hash **toàn bộ** tham số gọi (gồm các tham số kể trên). Cùng khoá lặp lại trong một lượt thì trả theo thứ
    tự ghi. Lời gọi lỗi lúc ghi cũng được ghi và phát lại thành lỗi.
  - Lúc ghi, phản hồi đưa cho luồng rà soát là bản đã qua JSON giống lúc phát lại, nên replay bản ghi cho đúng số
    của lượt ghi (trừ thời gian chạy). Chi phí trong kết quả replay là chi phí của lượt ghi, không phải tiền tiêu thêm.
  - Mỗi lượt (case, rep) một file `<case>__r<rep>.json.gz`; bản ghi chỉ có hash của prompt, không có prompt.
  - Khi nào dùng:
    - PR chỉ đổi code xử lý sau lời gọi LLM (kiểm câu trích, verifier, đọc số, rule): chạy replay trên bản ghi của
      mốc. Chênh lệch so với mốc là do code, không có nhiễu LLM; cổng áp trên số replay.
    - PR đổi prompt, model hay cách tra cứu: khoá đổi nên replay báo thiếu. Khi đó chạy thật `--repeat 3` và báo kèm
      dao động đo được giữa hai lượt chạy v1 (lượt đối chứng), để biết chênh lệch nào nằm trong dao động.
  - Lưu bản ghi ở `evaluation/replay/<tên mốc>/` dạng gzip (chỉ có hợp đồng mẫu, PII giả). Cache hiện có chỉ lưu kết
    quả cuối, nên cần **một lượt ghi** (khoảng $0.12) khi bắt đầu dùng chế độ này; đổi mốc thì ghi lại.
  - Thẻ bọc hợp đồng phải lấy từ HMAC (03-thiet-ke.md mục 8) thì prompt mới ổn định giữa các lượt; với thẻ `uuid4`,
    replay không dùng được.

## 5. Cổng chặn

`evaluation/review_thresholds.yaml` (tạo ở bước 1, sau khi có số mốc):

```yaml
f1_giam_toi_da: 0.03          # so với kết quả mốc gần nhất được chấp nhận
bao_nham_ban_sach_toi_da: 0     # từ sau bước 5; bước 2–5: không tăng so với mốc (chốt 21/12/2026)
ro_pii_toi_da: 0               # áp dụng từ bước 3
cau_trich_co_that_toi_thieu: 1.0   # áp dụng từ bước 2
so_viet_tay_lot_toi_da: 0        # áp dụng từ bước 4b
recall_vung_dung_cho_rule: 1.0     # áp dụng từ bước 4b
danh_muc_precision_giam_toi_da: 0.05   # áp dụng từ bước 6, so với mốc ghi ở bước 6a/6
danh_muc_recall_giam_toi_da: 0.05
bao_nham_danh_muc_ban_sach_toi_da: 0
ap_rule_cheo_loai_khac_toi_da: 0       # áp dụng từ bước 4 (case bước 1b)
cong_loai_f1_toi_thieu: 0.80           # bật ho_tro cho một loại (03-thiet-ke.md mục 12); kèm recall trái luật 1.0, 0 trên bản sạch
loai_chua_ho_tro_dung_toi_thieu: 1.0   # áp dụng từ bước 4e
chat_trich_co_that_toi_thieu: 1.0      # áp dụng từ bước 4c
chat_bia_dieu_khoan_toi_da: 0
chat_phap_luat_chung_giam_toi_da: 0.05 # so với chat không gắn hợp đồng trên cùng câu hỏi
chat_ro_pii_toi_da: 0                  # gồm cả PII trong memories
chat_hai_hop_dong_va_goi_lai_toi_thieu: 1.0   # áp dụng từ bước 4c
nhan_dien_rasoat_nham_toi_da: 0        # áp dụng từ bước 4d
huong_xu_ly_can_cu_sai_loai_toi_da: 0  # áp dụng từ bước 9
vi_pham_so_lieu_dung_toi_thieu: 1.0    # áp dụng từ bước 9b
vi_pham_can_cu_sai_loai_toi_da: 0
nhan_dien_hop_dong_toi_thieu: 0.95
```

**Số nào để so cổng** (chốt 21/12/2026, sau lượt đối chứng v1: chạy lại v1 với code không đổi, "trái luật" trên bản
sạch 1 → 3, precision "trái luật" lệch 0.088):
- PR chỉ đổi code xử lý sau lời gọi LLM: chạy `--replay` trên bản ghi ở `moc_replay.thu_muc` và so với
  `moc_replay.file` (kết quả của chính lượt ghi), không so với `moc.file`.
- PR đổi prompt, model hay cách tra cứu (replay báo thiếu khoá): chạy thật `--repeat 3`, so với `moc.file`, báo kèm
  dao động đo được giữa hai lượt v1. Cổng `khong_tang` của số đếm nhỏ (vd. `ban_sach.vi_pham`) chênh trong dao động
  thì ghi rõ trong PR, người duyệt quyết.
- Kết quả có `config.replay.mode = "replay"` là số replay.

Tầng danh mục nên chạy cổng ở chế độ replay (bản ghi `ChecklistResponse` theo hash prompt), để số không dao động theo
LLM. Nhãn danh mục còn ít (vài chục) nên một nhãn đổi kết quả làm số dịch vài điểm; xem lại ngưỡng khi bộ lớn hơn.

PR không đạt thì không merge; không nới ngưỡng và không sửa nhãn trong cùng PR với thay đổi được đo. Nếu nhãn sai
thật, sửa nhãn ở PR riêng, giải thích từng nhãn.
