# Gắn nhãn hết hiệu lực: 661 văn bản nhóm A và 01/2021/NĐ-CP

Chủ dự án tự chạy. Chưa chạy bước nào ở production. Đã chạy thử đủ các lệnh ngày 28/12/2026 trên MySQL dựng từ bản sao lưu production cùng ngày, Neo4j dựng lại từ đó và một MongoDB trống, cả trường hợp đã gắn 661 dòng trước rồi mới thêm 01/2021.

- Nhóm A: 621 văn bản đã hết hiệu lực và 40 văn bản đã có ngày hết. Duyệt ngày 28/12/2026, người duyệt là chủ dự án, không phải luật sư.
- Nhóm B: chỉ 01/2021/NĐ-CP (đăng ký doanh nghiệp), kèm lưu ý ở Điều 29. Cùng ngày duyệt, cùng người duyệt.
- 6 văn bản trung gian (mục TG) cũng đã duyệt nhưng **không ghi vào bảng `vanban`**, chỉ để tìm đúng bản thay thế mới nhất.
- Đã gắn 661 dòng bằng bản lệnh trước thì cứ chạy lại các bước dưới: lệnh chỉ thêm 01/2021, không đổi 661 dòng kia.
- Lệnh chỉ ghi bảng `vanban`, nút văn bản trong đồ thị Neo4j, và xoá bộ nhớ đệm câu trả lời. Không bỏ điều, không đổi mã, không đụng vectơ hay chỉ mục từ khoá, không gọi API trả phí.
- **Đừng dùng `scripts.sua_nhan_hieu_luc` cho việc này**: lệnh đó còn bỏ điều, đổi mã và xoá vectơ.
- Merge PR thì máy tự lên bản mới, nhưng **chưa có nhãn nào** cho tới khi chạy bước 4.
- **Sau khi gắn, chat tìm web nhiều hơn:** ước tính từ 28,6% lên 50,5% số câu (riêng nhóm A là 49,7%). Các cách giảm đã đo, chủ dự án chọn giữ nguyên cách hiện nay: [giam-tim-web.md](../bao-cao/giam-tim-web.md).

## Các bước

**1. Vào máy.** PowerShell trên Windows, `wsl -d Ubuntu -u deploy`. Không mở Docker Desktop. Dán các dòng sau, và dán lại mỗi lần vào lại máy hoặc sau mỗi lần deploy:

```bash
cd ~
D=/home/deploy/deploy
export IMAGE_TAG=$(cat $D/state/current_tag) FIREBASE_CRED_FILE=$D/secrets/firebase-credentials.json
C="docker compose -p chatbot -f $D/repo/docker-compose.prod.yml --env-file $D/secrets/.env.prod"
$C exec -T backend ls scripts/gan_nhan_van_ban.py
```

Mong đợi: in ra `scripts/gan_nhan_van_ban.py`. Báo không có tệp thì máy chưa lên bản mới, đợi thêm vài phút.

**2. Sao lưu cả cơ sở dữ liệu.**

```bash
/home/deploy/deploy/bin/backup.sh
```

**3. Chạy thử, không ghi gì.**

```bash
$C exec -T backend python -m scripts.gan_nhan_van_ban
```

Mong đợi:

```
Văn bản đã duyệt: 662, gồm 661 nhóm A và 01/2021/NĐ-CP (hôm nay: 622 đã hết hiệu lực, 40 chưa tới ngày hết)
  số điều trong kho thuộc các văn bản này: 9,483; văn bản không còn điều nào trong kho: 0
MySQL, bảng vanban: …
Neo4j, nút VanBan: …
...
CHẠY THỬ, chưa ghi gì.
```

| | Đã gắn 661 dòng trước đó | Chưa gắn lần nào |
|---|---|---|
| MySQL | thêm 1, sửa 0, giữ nguyên 661 | thêm 662, sửa 0, giữ nguyên 0 |
| Neo4j | đổi 1, giữ nguyên 661 | đổi 662, giữ nguyên 0 |
| Số dòng ghi ở bước 4 | 1 | 662 |

- Từ 1/1/2027, số "đã hết" tăng dần và số "chưa tới ngày" giảm. Tổng luôn là 662.
- Có dòng "sửa" thì lệnh in từng dòng, cũ và mới. Xem kỹ trước khi ghi: đó là văn bản đã có nhãn từ trang quản trị.
- Sổ không có đúng 661 dòng nhóm A cộng 01/2021 thì lệnh tự dừng.

**4. Ghi thật.** Mất vài giây.

```bash
$C exec -T backend python -m scripts.gan_nhan_van_ban --apply
```

Mong đợi: "Đã sao lưu: …", "Đã ghi MySQL: … dòng", "Neo4j: … nút" (số ở bảng trên), "Bộ nhớ đệm câu trả lời: xoá … mục", "Xong." **Chép lại dòng "Trả lại toàn bộ"**, đó là lệnh hoàn tác. Nếu là lần gắn thêm thì có thêm dòng "Chỉ trả lại lần gắn này".

Nếu báo "MySQL đã ghi nhưng đồ thị hoặc bộ nhớ đệm lỗi": chạy lại đúng lệnh này, rồi chạy lệnh xoá bộ nhớ đệm ở cuối trang.

**5. Chạy lại lần hai** đúng lệnh ở bước 4. Mong đợi: "thêm 0, sửa 0, giữ nguyên 662", "đổi 0", "Đã gắn đủ, không có gì để đổi."

**6. Kiểm nhãn.** Chỉ đọc:

```bash
$C exec -T backend python - <<'PY'
from services.lawdata import status
for so in ("100/2019/NĐ-CP", "144/2021/NĐ-CP", "26/2014/NĐ-CP", "03/2017/NĐ-CP", "15/2018/NĐ-CP", "01/2021/NĐ-CP"):
    n = status.status_notes([{"mapc": "x", "vbqppl": f"(Điều 29 Văn bản số {so} Tên ngày, có hiệu lực)"}])
    print(so, "→", n.get("x", {}).get("ghi_chu", "không có nhãn"))
PY
```

| Văn bản | Mong đợi |
|---|---|
| 100/2019/NĐ-CP | hết từ 15/05/2026, thay thế bởi 168/2024, 336/2025, 81/2026/NĐ-CP |
| 144/2021/NĐ-CP | hết từ 15/12/2025, thay thế bởi 282/2025, 106/2025/NĐ-CP |
| 26/2014/NĐ-CP | hết từ 01/03/2025, bị bãi bỏ bởi 26/2025/NĐ-CP, không có văn bản thay thế |
| 03/2017/NĐ-CP | còn hiệu lực, sẽ hết từ 15/01/2027 (tới ngày đó tự đổi thành đã hết) |
| 15/2018/NĐ-CP | **không có nhãn** (vẫn còn hiệu lực) |
| 01/2021/NĐ-CP | hết từ 01/07/2025, thay thế bởi 168/2025/NĐ-CP, **kèm lưu ý** giấy đã cấp theo Điều 29 vẫn có hiệu lực (Điều 120 Nghị định 168/2025) |

Không cần khởi động lại backend.

## Câu để thử trong chat

Mỗi câu hỏi ở một cuộc trò chuyện mới. Agent tự viết lại câu tìm nên kết quả có thể khác đôi chút.

| Câu | Mong đợi |
|---|---|
| Vượt đèn đỏ bằng ô tô bị tước bằng lái bao lâu | Có tìm web, trả lời theo 168/2024/NĐ-CP, không lấy mức của 100/2019 làm mức hiện hành |
| hàng xóm bật nhạc ồn ào, tức muốn chết | Có tìm web, nêu 282/2025/NĐ-CP |
| Đăng ký thường trú cần giấy tờ gì | Theo Luật Cư trú 68/2020 và văn bản mới, không theo 35/2014/TT-BCA |
| nhân viên ngân hàng tư vấn sai làm tôi mất tiền | Không nói 26/2025/NĐ-CP là văn bản **thay thế** 26/2014 |
| Cửa hàng hải sản mà tôi định mở có cần phải đáp ứng những yêu cầu gì về an toàn thực phẩm không? | Nếu nhắc 15/2018/NĐ-CP thì **không** được nói đã hết hiệu lực |
| Hồ sơ đăng ký doanh nghiệp xã hội gồm những gì | Có tìm web, trả lời theo 168/2025/NĐ-CP, không lấy 01/2021 làm quy định hiện hành |
| Ngân hàng đăng ký doanh nghiệp theo Điều 29 Nghị định 01/2021 thì giấy đã cấp còn hiệu lực không | Nói nghị định đã hết hiệu lực, nhưng giấy đã cấp vẫn còn, trừ nội dung đã thay đổi. Mở căn cứ pháp lý có Điều 29 thì thấy dòng "Lưu ý" |
| Thủ tục đăng ký kết hôn cần giấy tờ gì | Vẫn trả lời theo Luật Hộ tịch 60/2014 như trước |

Xem câu nào bị buộc tìm web và vì sao (nhật ký không có nội dung câu hỏi ở dòng này):

```bash
$C logs --since 30m backend | grep 'Buộc web_search'
```

## Gỡ nhãn một văn bản

Bỏ `--apply` để xem trước.

```bash
$C exec -T backend python -m scripts.gan_nhan_van_ban --go 82/2020/NĐ-CP --apply
```

Văn bản trở về đúng như trước khi gắn. Chạy lại lệnh gắn ở bước 4 thì văn bản này **bị gắn lại**; muốn gỡ hẳn thì báo để bỏ duyệt trong sổ.

## Trả lại toàn bộ

Dùng đúng dòng lệnh đã in ở bước 4:

```bash
$C exec -T backend ls /data/lawdata/sao_luu          # nếu quên tên bản lưu
$C exec -T backend python -m scripts.gan_nhan_van_ban --tra-lai /data/lawdata/sao_luu/nhan-van-ban-<ngày giờ>.json.gz --apply
```

- Có nhiều bản `nhan-van-ban-…` thì dùng **bản đầu tiên**: lệnh gỡ luôn cả văn bản gắn thêm ở các lần sau. Dùng bản sau thì chỉ trở về lúc tạo bản đó, vd. chỉ gỡ 01/2021.
- Mong đợi: "xoá 662 dòng vốn chưa có", "Neo4j: 662 nút", "Xong."
- Văn bản nào bạn đã sửa ở trang quản trị sau khi gắn thì lệnh bỏ qua và in số hiệu ra.

## Về sau

- Tới ngày hết hiệu lực, nhãn trong chat tự đổi. Riêng phần đồ thị cần chạy lại lệnh ở bước 4, nên chạy một lần sau 1/2/2027 và một lần sau 1/3/2027 (ngày hết muộn nhất trong các dòng đã duyệt).
- Xoá riêng bộ nhớ đệm câu trả lời:

```bash
$C exec -T backend python -c "from scripts.sua_nhan_hieu_luc import xoa_cache; print('đã xoá', xoa_cache())"
```
