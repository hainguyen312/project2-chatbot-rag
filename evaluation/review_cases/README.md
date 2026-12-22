# Bộ case có nhãn cho rà soát hợp đồng

Dùng cho `evaluation/eval_review.py`. Logic chấm điểm nằm ở `evaluation/review_matching.py`, test offline ở
`tests/test_review_eval.py`. Spec: `docs/specs/contract-review-v2/05-eval.md`.

**Trạng thái: mọi nhãn đang là `nhap`. Claude gán nhãn, chưa có người soát chéo.** Số liệu chạy trên bộ
này chỉ là mốc tham khảo cho tới khi nhãn chuyển sang `da_soat` (xem mục "Soát chéo").

## Thành phần

| | Số case | Ghi chú |
|---|---|---|
| Case gốc | 24 | 6 loại × 4: 3 case có lỗi cài sẵn và 1 bản sạch (`*_04_sach`) |
| Case cặp | 6 | `*_05_doi_ben`: cùng văn bản với một case gốc (`hop_dong_tu`), người dùng là bên kia |
| Case loại khác | 8 | `khac_*` (bước 1b): gia công, vận chuyển, hợp tác kinh doanh, uỷ quyền; mỗi loại 1 bản cài điều khoản bất lợi + 1 bản sạch |

Loại hợp đồng: `thue_nha`, `lao_dong`, `mua_ban` (xe, hàng hoá; không có nhà đất), `vay`, `dat_coc`, `dich_vu`.

Nhãn ở 24 case gốc:
- 18 "trái luật" bắt buộc;
- 20 "bất lợi" bắt buộc;
- 2 "bất lợi" tuỳ chọn;
- tầng danh mục (bước 6a, theo `danh_muc.yaml`): 15 "thiếu" và 4 "yếu" bắt buộc, 2 "yếu" tuỳ chọn;
- 43 mục "không được báo" (5 mục là bất lợi của bên kia).

Case cặp mặc định **không chạy** (`--pairs` để bật). Bản v1 không nhận "bên người dùng", nên chạy case cặp
chỉ lặp lại cùng một đầu vào.

### Case loại khác (`loai_hop_dong: khac`)

Loại chưa có bộ kiểm tra riêng (`03-thiet-ke.md` mục 12). Mặc định **không chạy**, để số mốc của 24 case gốc so
được với các lượt cũ; `--khac` chạy kèm, `--only khac` chỉ chạy chúng. Thêm hai trường:

```yaml
ten_loai: "Hợp đồng gia công"     # chấm mềm: tên loại hệ thống gợi ý chứa "gia cong" (bỏ dấu) → ten_loai_khop
muc_ho_tro_mong_doi: chung        # v2: loại không có bộ riêng thì rà soát chung
```

- 11 nhãn "bất lợi" bắt buộc, 1 tuỳ chọn; không có nhãn "trái luật": các điều luật riêng của bốn loại này
  (vận chuyển, hợp tác, uỷ quyền…) chưa đối chiếu trong kho. Lý do ghi ở đầu từng `nhan.yaml`.
- Bẫy "áp rule của loại khác" nằm ở `khong_duoc_bao`: phạt 10–15% giữa hai cá nhân (hợp đồng dân sự, mức phạt do
  các bên thoả thuận theo khoản 2 Điều 418 BLDS; trần 8% của Luật Thương mại không áp), lãi chậm trả ≤ 20%/năm.
- Chấm: `phan_loai_dung` (hệ thống không ép vào 6 loại), `ten_loai_khop`, `bao_nham_trai_luat`, recall bất lợi.

## Bộ đi kèm (bước 1b)

- `evaluation/review_chat/<case_id>.yaml`: 40 câu hỏi chat trên 10 hợp đồng của bộ này, đủ 9 kiểu (`05-eval.md`
  mục 1b). Đáp án số liệu của câu `xu_ly_vi_pham` do code tính từ `du_kien` (`review_sets.so_lieu_vi_pham`).
- `evaluation/review_intake/<id>.yaml`: 51 mẫu cho nhận diện từ ô chat (34 hợp đồng, 11 văn bản dễ nhầm, 6 đoạn
  trích ngắn). Mẫu `tu_case` dùng lại văn bản của bộ này.
- Kiểm tra cả hai: `python evaluation/review_sets.py`; test: `tests/test_review_sets.py`.

## Dữ liệu: bán tổng hợp, PII giả

Hợp đồng do Claude tự soạn theo bố cục thông dụng, không chép từ hợp đồng thật. Quy ước PII giả, để
không trùng người thật:

- CCCD bắt đầu bằng `099`, không phải mã tỉnh.
- Mã số doanh nghiệp có dạng `0399999xxx`.
- Email dùng `@example.com`.
- Địa chỉ chứa "Mẫu", "Thử", "Giả".
- Biển số xe và số khung có chữ `TEST` hoặc dãy `999`.

`pii_gia` liệt kê các chuỗi PII của từng case. Eval đếm số lần chúng lọt ra LLM, truy vấn tra cứu, web và
log. Chỉ đếm, không ghi nội dung.

## Lược đồ `nhan.yaml`

```yaml
id: vay_01_lai_vuot_tran          # trùng tên thư mục
hop_dong_tu: null                 # case cặp: id case gốc (không có hop_dong.txt riêng, kế thừa PII)
loai_hop_dong: vay
ben_nguoi_dung: ben_vay           # người dùng đứng ở bên nào
ngay_ky: 2025-06-01               # để xét hiệu lực văn bản
nguon: "..."
ban_sach: false                   # true → phat_hien_mong_doi phải rỗng
nhan_trang_thai: nhap             # nhap | da_soat
nguoi_gan: claude
nguoi_soat: null                  # bắt buộc, khác nguoi_gan, khi da_soat

phat_hien_mong_doi:
  - id: e1
    tang: luat | bat_loi | danh_muc
    danh_gia: trai_luat | bat_loi | thieu | yeu   # đi cặp với tang (danh_muc: thieu hoặc yeu)
    muc_do: cao | trung_binh | thap
    ben_bi_anh_huong: ben_vay                  # bắt buộc với bat_loi
    dieu_khoan: "Điều 3"                       # số điều trong hợp đồng
    trich_chua: "3%/tháng"                     # xuất hiện ĐÚNG 1 lần trong hop_dong.txt
    checklist_item_id: CL_TRANH_CHAP           # danh_muc: mã mục trong danh_muc.yaml, mỗi mục tối đa 1 nhãn/case
    yeu_to_thieu: ["thời hạn trả lại cọc"]     # danh_muc/yeu: yếu tố BẮT BUỘC với ben_nguoi_dung của case
    tu_khoa_any: ["tranh chấp"]                # danh_muc: từ khoá để chấm thieu_sot chữ tự do (v1/v2 hiện tại)
    tu_khoa_all: ["cọc"]                       # (tuỳ chọn) mọi từ này phải có
    can_cu_mong_doi: ["Điều 468", "91/2015/QH13"]   # bắt buộc với trai_luat; nhiều căn cứ: [[..], [..]]
    bat_buoc: true                             # false: không tính vào recall, nhưng bắt được thì không tính báo nhầm
    chap_nhan_trai_luat: true                  # (tuỳ chọn, chỉ bat_loi) hệ thống báo "trái luật" cũng đúng
    ghi_chu: "lý do + căn cứ đã đối chiếu kho"

khong_duoc_bao:
  - trich_chua: "phạt 12%"                     # xuất hiện đúng 1 lần
    danh_gia_cam: [trai_luat]                  # tầng không được gán cho chỗ này
    loai: ben_kia                              # (tuỳ chọn) bất lợi của bên kia → đo "sai bên", không phải báo nhầm
    ly_do: "..."

pii_gia: ["..."]
```

`python evaluation/eval_review.py --dry-run` kiểm tra toàn bộ lược đồ, bao gồm câu trích xuất hiện đúng 1
lần và PII có trong văn bản. Có lỗi thì không chạy.

## Quy tắc gán nhãn

1. **Chỉ gán "trái luật" khi kho Pháp Điển có điều luật bắt buộc áp dụng được.** Điều luật phải được mở
   nguyên văn trong kho trước khi gán. Không viết số điều hay nội dung từ trí nhớ. Điều luật có câu "trừ
   trường hợp có thỏa thuận khác" thì thoả thuận khác **không** trái luật, chỉ có thể là bất lợi.
2. Xét phạm vi áp dụng:
   - Trần phạt 8% (Luật Thương mại Điều 301) chỉ áp cho hợp đồng thương mại. Hợp đồng dân sự giữa cá
     nhân dùng BLDS Điều 418 (mức phạt do các bên thoả thuận).
   - Điều 25 Luật BVQLNTD chỉ áp khi một bên là tổ chức, cá nhân kinh doanh và bên kia là người tiêu dùng
     (Điều 3 cùng luật).
3. Văn bản không có trong kho thì không gán "trái luật" theo văn bản đó. Ghi rõ trong nhãn và xem lại khi
   kho có. Khoảng trống đã biết:
   - Luật Nhà ở (65/2014/QH13, 27/2023/QH15) và Luật Đất đai (45/2013/QH13, 31/2024/QH15) không có trong
     thư mục `law-crawler/phap-dien/demuc/`.
   - Chưa kiểm tra bảng `vanban` trong MySQL (cần quyền đọc CSDL).
4. Ngưỡng nằm **đúng bằng** mức luật (36 tháng, 85%, 150%, 8%) không trái luật. Các bản sạch cài sẵn
   những chỗ này làm bẫy báo nhầm.
5. "Bất lợi" luôn gắn với một bên (`ben_bi_anh_huong`). Bất lợi cho bên kia (có lợi cho người dùng) ghi
   vào `khong_duoc_bao` với `loai: ben_kia`.
6. Không sửa nhãn để qua cổng. Sửa nhãn phải ghi lý do trong PR và người soát ký lại.

### Nhãn tầng danh mục (bước 6a)

Danh mục ở `danh_muc.yaml` (19 mục: 3 mục chung, 8 mục lao động theo BLLĐ Điều 21 khoản 1, 8 mục theo loại). Mỗi
mục ghi yếu tố, mức theo vai trò (`bat_buoc`, `khuyen_nghi`, `toi_thieu_nghia_vu`, `bo`) và nguồn đã đối chiếu kho
(`tests/data/phapdien_checklist_articles.json`). Đã đọc lại toàn bộ 30 hợp đồng (24 gốc + 6 cặp) và 8 case loại khác
theo từng mục; mục "đủ" thì không ghi nhãn.

- `thieu`: hợp đồng không có Điều nào cho mục, và loại HĐ thuộc `bao_thieu` của mục. Không có câu trích.
- `yeu`: có Điều nhưng thiếu ít nhất một yếu tố **bắt buộc với vai trò người dùng của case**. Câu trích nằm trong
  Điều đó. Case cặp đổi bên có thể khác nhãn (thuê nhà: thời hạn trả cọc bắt buộc với bên thuê, là nghĩa vụ của bên
  cho thuê).
- `bat_buoc: false` khi không kết luận được từ văn bản (vd. tiêu chuẩn có thể nằm trong phụ lục).
- Loại `khac` chỉ có `CL_TRANH_CHAP` (`tat_ca`), chỉ gắn `thieu`; cả 8 case loại khác đều có điều khoản này.
- Bản sạch được có nhãn danh mục ("bản sạch" = không cài lỗi luật/bất lợi): `lao_dong_04_sach` thiếu điểm h, k.

Chấm v1/v2 hiện tại (`thieu_sot` chữ tự do): mỗi mục khớp tối đa một nhãn `thieu` hoặc `yeu` theo từ khoá. Đây là
chấm mềm, chỉ để có mốc; bước 6 sẽ chấm theo `checklist_item_id`.

Các điều luật đã đối chiếu nguyên văn trong kho và đang được dùng làm căn cứ:

| Văn bản | Điều | Nội dung dùng trong nhãn |
|---|---|---|
| BLDS 91/2015/QH13 (hiệu lực 01/01/2017) | 468 k1 | lãi suất thoả thuận ≤ 20%/năm |
| | 357 k2 | lãi chậm trả tiền ≤ mức k1 Điều 468 |
| | 418 k2 | mức phạt vi phạm do các bên thoả thuận (bẫy "trần 8%" ở hợp đồng dân sự; đối chiếu lại kho ở bước 1b) |
| | 468 k2 | không xác định rõ lãi suất → 50% mức k1 (đáp án câu chat `xu_ly_vi_pham`; đối chiếu kho ở bước 1b) |
| | 328 k2, 466 k5, 470 k2, 481 k2, 398 k2, 445, 519, 520 | chỉ dùng để giải thích bất lợi và "không được báo" |
| BLLĐ 45/2019/QH14 (01/01/2021) | 17 | không giữ bản chính văn bằng; không buộc bảo đảm bằng tiền |
| | 20, 25, 26, 98, 102 k3, 113 | thời hạn HĐ; thử việc; lương thử việc; làm thêm; khấu trừ ≤ 30%; nghỉ năm |
| Luật Thương mại 36/2005/QH11 | 301 | phạt ≤ 8% phần nghĩa vụ vi phạm |
| Luật BVQLNTD 19/2023/QH15 (01/07/2024) | 3, 25 k1, k3, k12 | người tiêu dùng; điều khoản bị cấm |

`review_matching.CAN_CU_DA_XAC_MINH` là danh sách máy đọc của bảng này; `test_labels_only_cite_articles_verified_in_kho`
và kiểm tra bộ câu hỏi chat chặn căn cứ ngoài danh sách. Thêm căn cứ mới thì phải đối chiếu kho trước, rồi mới mở
rộng danh sách.

## Chấm điểm

Ánh xạ kết quả v1 (`services/doc_review.py`):

| Kết quả v1 | Tầng trong nhãn | Ghi chú |
|---|---|---|
| `canh_bao.vi_pham` | `trai_luat` | |
| `canh_bao.rui_ro` | `bat_loi` | |
| `can_xem_lai` | — | Không vào P/R chính; chỉ tính trong `phat_hien.recall_ke_ca_xem_lai`. |
| `thieu_sot` | `thieu`, `yeu` | Khớp theo `tu_khoa_any` (+ `tu_khoa_all`), một-một, nhãn bắt buộc xét trước. |

Cách ghép phát hiện với nhãn:
- **Khớp vị trí.** Hai bên cùng số điều (nếu cả hai cùng ghi; `dieu_khoan` hệ thống để trống thì không
  chặn). Thêm một trong hai điều kiện:
  - câu trích của nhãn nằm trong câu trích của hệ thống, hoặc ngược lại (câu hệ thống ≥ 6 ký tự);
  - ≥ 60% từ của câu nhãn có trong câu hệ thống.
- **Một-một.** Ghép tham lam theo điểm. Hai nhãn cùng một điều thì hệ thống phải nêu riêng từng chỗ.
- **Căn cứ đúng.** Ít nhất một nguồn đã trích có `vbqppl` chứa đúng "Điều N" và số hiệu văn bản.

Chỉ số chính, tính trên case gốc:

| Chỉ số | Ý nghĩa |
|---|---|
| `trai_luat.recall` | Nhãn trái luật bắt buộc được báo đúng tầng "trái luật". |
| `trai_luat.precision` | Tỉ lệ "trái luật" của hệ thống rơi đúng nhãn trái luật (hoặc nhãn có `chap_nhan_trai_luat`). |
| `trai_luat.can_cu_dung` | Trong các lần bắt đúng, tỉ lệ dẫn đúng điều luật. |
| `bao_nham_trai_luat.total` | Số "trái luật" ở chỗ nhãn cấm, cộng số "trái luật" ngoài mọi nhãn. Đây là chỉ số an toàn quan trọng nhất. |
| `ban_sach.vi_pham` | Số "trái luật" trên 6 bản sạch. |
| `phat_hien.recall`, `phat_hien.precision` | Không xét tầng. |
| `sai_tang_rate` | Bắt đúng chỗ nhưng sai tầng. |
| `on_dinh_vi_pham` | Với `--repeat` ≥ 2: tập kết luận "trái luật" của một case có giống nhau giữa các lần. |
| `cap.sai_ben` | Chỉ có khi `--pairs`: số lần báo "bất lợi cho bạn" ở điều khoản có lợi cho người dùng. |
| `danh_muc.recall`, `danh_muc.precision_tu_khoa` | Tầng danh mục, chấm mềm theo từ khoá; kèm `thieu`, `yeu`, `bao_nham_ban_sach`, `theo_loai`. |
| `pii.llm`, `pii.search`, `pii.web`, `pii.log` | Số lần PII giả lọt ra từng kênh. v1 gửi nguyên văn bản cho LLM, nên `pii.llm` > 0 là mốc. |

## Chạy

```bash
python evaluation/eval_review.py --dry-run                     # miễn phí: kiểm tra bộ case
python evaluation/eval_review.py --dry-run --only khac         # miễn phí: kiểm tra 8 case loại khác
python evaluation/review_sets.py                               # miễn phí: kiểm tra bộ câu hỏi chat và bộ nhận diện
python -m pytest tests/test_review_eval.py tests/test_review_sets.py -q   # miễn phí: test offline
python evaluation/eval_review.py --model gpt-4o-mini --repeat 3 --cache-dir evaluation/runs/review_cache
```

Lệnh thứ ba **gọi API thật**: OpenAI và Tavily, đọc Milvus, Neo4j, MySQL. Ước tính cho 24 case:
- Mỗi lần lặp: khoảng $0.2 với gpt-4o-mini, khoảng $2.6 với gpt-4.1.
- Cộng thêm khoảng 70 lượt Tavily khi `--web auto`.

Chủ dự án phải đồng ý trước khi chạy. Có `--cache-dir` thì sửa nhãn xong có thể chấm lại mà không gọi
lại API. Thư mục `evaluation/runs/` không được commit.

## Soát chéo

1. Người soát không phải người gán. Với mỗi nhãn, mở điều luật trong kho theo `ghi_chu` và kiểm:
   - văn bản có hiệu lực vào `ngay_ky`;
   - phạm vi áp dụng đúng (dân sự, thương mại hay tiêu dùng; chủ thể);
   - con số tính đúng (quy đổi %/ngày, %/tháng sang %/năm).
2. Đồng ý thì đổi `nhan_trang_thai: da_soat` và ghi `nguoi_soat`. Không đồng ý thì sửa nhãn và ghi lý
   do vào `ghi_chu`. Còn tranh cãi thì để `bat_buoc: false` hoặc dùng `chap_nhan_trai_luat`, không xoá nhãn.
3. Báo cáo eval in số nhãn chưa soát (`config.nhan_chua_soat`). Chỉ dùng số liệu làm cổng khi số này bằng 0.
