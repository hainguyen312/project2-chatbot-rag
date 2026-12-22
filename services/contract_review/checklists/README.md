# Danh mục kiểm tra (tầng danh mục, bước 6)

Spec: `docs/specs/contract-review-v2/06-checklist.md`. Loader và verifier: `services/contract_review/checklist.py`.
Một file một loại hợp đồng, cộng `chung.yaml`. Đây cũng là danh mục dùng để gắn nhãn eval
(`evaluation/review_matching.load_danh_muc`).

Không có người làm pháp chế: Claude chốt theo đề xuất ở 06 mục 3, đối chiếu nguyên văn từng điều nguồn trong kho Pháp
Điển (`tests/data/phapdien_checklist_articles.json`, đọc 22/12/2026). Mức theo vai trò là đề xuất, chủ repo duyệt lại.

## Trường của một mục

| Trường | Nghĩa |
|---|---|
| `ap_dung` | Loại HĐ áp mục này; `tat_ca` = mọi loại, kể cả `khac` |
| `bao_thieu` | Loại được báo "thiếu hẳn"; loại khác chỉ báo "yếu"; `[]` = chỉ báo "yếu" |
| `tieu_de` | Regex tên Điều của mục (so với tên sau "Điều N.") |
| `co_mat` | Regex: văn bản có nội dung của mục. Không khớp → mục là **ứng viên "thiếu"**, LLM phải xác nhận (06 mục 6) |
| `yeu_to` | `{ten, regex, muc: {vai_tro: mức}, vi_du: {khop: [...], khong_khop: [...]}}`; vai trò không ghi → `bat_buoc` |
| `regex: null` | Yếu tố không kiểm được bằng regex (tên hàng hoá, mô tả công việc): coi là luôn có |
| `tim_toan_van` | Tìm yếu tố trên toàn văn (yếu tố hay nằm ở Điều khác), không chỉ Điều chứa câu trích |
| `kiem_phu_luc` | Câu trích dẫn chiếu phụ lục → giữ, gắn `xem_lai` |
| `can_cu`, `nguon` | mapc đã đối chiếu kho; nguồn ghi bằng chữ |

Regex: không phân biệt hoa thường; dấu cách khớp mọi khoảng trắng kể cả xuống dòng; chạy trên văn bản **đã che** sau khi
chuẩn hoá NFC và kiểu bỏ dấu ("hoá"/"hóa", "huỷ"/"hủy" coi như nhau). Mỗi yếu tố có ví dụ khớp/không khớp lấy từ câu
hợp đồng thật trong bộ case; `tests/test_review_checklist.py` chạy hết.

## Nguyên tắc chốt mức

- Một yếu tố chỉ `bat_buoc` với một vai trò khi thiếu nó làm vai trò đó mất quyền hoặc khó đòi quyền. BLDS đã có quy
  tắc mặc định cân bằng cho chỗ trống (vd. lãi chậm trả theo Điều 357, địa điểm giao theo Điều 435) → `khuyen_nghi`.
- Nghĩa vụ của chính người dùng mà hợp đồng bỏ trống → `toi_thieu_nghia_vu` (có lợi cho họ, không báo).
- Hợp đồng lao động: BLLĐ 2019 Điều 21 khoản 1 ghi "phải có" các nội dung a–k → bắt buộc với cả hai bên. Điểm a, b
  (thông tin các bên) không đưa vào: nằm ở phần đầu, không phải một Điều, và bị che PII.

## Để đợt sau (lý do)

- Sửa chữa, bàn giao nhà thuê: BLDS Điều 476, 477, 479, 482 đã quy định khi hợp đồng không ghi.
- Bảo hành mua bán: Điều 446 chỉ buộc bảo hành khi các bên thoả thuận hoặc luật quy định; báo "thiếu" cho mọi hợp
  đồng mua bán (kể cả xe cũ) sẽ nhiễu.
- Lãi vay: ngưỡng lãi do tầng luật kiểm (`rules/dan_su.yaml`).
- Phạt vi phạm: không case nào để đo.
- Chấm dứt cho mua_ban, vay, dat_coc, lao_dong: hợp đồng một lần hoặc luật đã quy định đầy đủ.
- `bao_khi_thieu_ca`, `bat_buoc_khi_mot_chieu` (06 mục 3): chưa mục nào cần.
