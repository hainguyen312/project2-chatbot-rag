# Gắn nhãn hết hiệu lực cho 661 văn bản nhóm A

Chủ dự án tự chạy. Chưa chạy bước nào ở production. Đã chạy thử đủ các lệnh ngày 28/12/2026 trên MySQL dựng từ bản sao lưu production cùng ngày, Neo4j dựng lại từ đó và một MongoDB trống.

- Nhóm A: 621 văn bản đã hết hiệu lực và 40 văn bản đã có ngày hết. Duyệt ngày 28/12/2026, người duyệt là chủ dự án, không phải luật sư.
- Lệnh chỉ ghi bảng `vanban`, nút văn bản trong đồ thị Neo4j, và xoá bộ nhớ đệm câu trả lời. Không bỏ điều, không đổi mã, không đụng vectơ hay chỉ mục từ khoá, không gọi API trả phí.
- **Đừng dùng `scripts.sua_nhan_hieu_luc` cho việc này**: lệnh đó còn bỏ điều, đổi mã và xoá vectơ.
- Merge PR thì máy tự lên bản mới, nhưng **chưa có nhãn nào** cho tới khi chạy bước 4.
- **Sau khi gắn, chat tìm web nhiều hơn:** ước tính từ 28,6% lên 49,7% số câu. Cách giảm: [giam-tim-web.md](../bao-cao/giam-tim-web.md).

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
Văn bản nhóm A đã duyệt: 661 (hôm nay: 621 đã hết hiệu lực, 40 chưa tới ngày hết)
  số điều trong kho thuộc các văn bản này: 9,382; văn bản không còn điều nào trong kho: 0
MySQL, bảng vanban: thêm 661, sửa 0, giữ nguyên 0
Neo4j, nút VanBan: đổi 661, giữ nguyên 0
...
CHẠY THỬ, chưa ghi gì.
```

- Từ 1/1/2027, số "đã hết" tăng dần và số "chưa tới ngày" giảm. Tổng luôn là 661.
- Có dòng "sửa" thì lệnh in từng dòng, cũ và mới. Xem kỹ trước khi ghi: đó là văn bản đã có nhãn từ trang quản trị.
- Tổng khác 661 thì lệnh tự dừng.

**4. Ghi thật.** Mất vài giây.

```bash
$C exec -T backend python -m scripts.gan_nhan_van_ban --apply
```

Mong đợi: "Đã sao lưu: …", "Đã ghi MySQL: 661 dòng", "Neo4j: 661 nút", "Bộ nhớ đệm câu trả lời: xoá … mục", "Xong." **Chép lại dòng "Trả lại toàn bộ"**, đó là lệnh hoàn tác.

Nếu báo "MySQL đã ghi nhưng đồ thị hoặc bộ nhớ đệm lỗi": chạy lại đúng lệnh này, rồi chạy lệnh xoá bộ nhớ đệm ở cuối trang.

**5. Chạy lại lần hai** đúng lệnh ở bước 4. Mong đợi: "thêm 0, sửa 0, giữ nguyên 661", "đổi 0", "Đã gắn đủ, không có gì để đổi."

**6. Kiểm nhãn.** Chỉ đọc:

```bash
$C exec -T backend python - <<'PY'
from services.lawdata import status
for so in ("100/2019/NĐ-CP", "144/2021/NĐ-CP", "26/2014/NĐ-CP", "03/2017/NĐ-CP", "15/2018/NĐ-CP", "01/2021/NĐ-CP"):
    n = status.status_notes([{"mapc": "x", "vbqppl": f"(Điều 1 Văn bản số {so} Tên ngày, có hiệu lực)"}])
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
| 01/2021/NĐ-CP | **không có nhãn** (nhóm B, chưa duyệt) |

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

- Có nhiều bản `nhan-van-ban-…` thì dùng **bản đầu tiên**. Các bản sau lưu tình trạng khi đã gắn một phần.
- Mong đợi: "xoá 661 dòng vốn chưa có", "Neo4j: 661 nút", "Xong."
- Văn bản nào bạn đã sửa ở trang quản trị sau khi gắn thì lệnh bỏ qua và in số hiệu ra.

## Về sau

- Tới ngày hết hiệu lực, nhãn trong chat tự đổi. Riêng phần đồ thị cần chạy lại lệnh ở bước 4, nên chạy một lần sau 1/2/2027 và một lần sau 1/3/2027 (ngày hết muộn nhất trong nhóm A).
- Xoá riêng bộ nhớ đệm câu trả lời:

```bash
$C exec -T backend python -c "from scripts.sua_nhan_hieu_luc import xoa_cache; print('đã xoá', xoa_cache())"
```
