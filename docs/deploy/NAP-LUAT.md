# Nạp 7 luật vào kho

Chủ dự án tự làm ở trang admin. Chưa làm bước nào ở production. Đã tập dượt cả 7 luật trên một bản sao đầy đủ của production ngày 25/12/2026.

Chưa nạp hai luật: **Thuế thu nhập cá nhân** và **Công chứng** đợi bản áp dụng từ 1/1/2027. Lý do chọn từng bản: [luat-can-nap.md](../bao-cao/luat-can-nap.md).

## Trước khi nạp

1. PR #87 đã merge và máy đã chạy bản mới. Bản cũ không ghi ngày hết hiệu lực của Luật Đất đai, Luật Nhà ở, và không có lệnh gỡ. Lần khởi động đầu sau khi lên bản này, backend dựng lại chỉ mục từ khoá, khoảng một phút; câu hỏi đầu tiên có thể phải chờ.
2. Vào máy: PowerShell trên Windows, `wsl -d Ubuntu -u deploy`. Không mở Docker Desktop. Dán các dòng sau, và dán lại mỗi lần vào lại máy hoặc sau mỗi lần deploy:

```bash
cd ~
D=/home/deploy/deploy
export IMAGE_TAG=$(cat $D/state/current_tag) FIREBASE_CRED_FILE=$D/secrets/firebase-credentials.json
C="docker compose -p chatbot -f $D/repo/docker-compose.prod.yml --env-file $D/secrets/.env.prod"
ls $D/repo/scripts/go_van_ban.py     # phải in ra tên file, không báo lỗi
```

3. Sao lưu ngay trước khi nạp:

```bash
/home/deploy/deploy/bin/backup.sh
```

## Các bước cho mỗi luật

Nạp **từng luật một**, xong và kiểm đạt mới sang luật sau. Tuần đầu chỉ nên nạp Cư trú.

1. Trang admin → **Thêm văn bản** → dán link ở bảng dưới vào ô "Link văn bản" → **Đưa 1 văn bản vào xử lý**. Chỉ dán link trang Công báo, không tải từng tệp PDF lên: luật dài có thể gồm nhiều tệp.
2. **Xem trong Chờ duyệt** → mở văn bản. Đọc mất từ vài giây (Cư trú) tới một, hai phút (Đất đai).
3. So với bảng: số hiệu, số hiệu văn bản gốc, số điều, ngày hiệu lực, cảnh báo. **Lệch bất cứ ô nào thì bấm Từ chối**, đừng sửa tay cho khớp.
4. Phần **Quan hệ với văn bản khác**: để nguyên như lúc mở ra. Với năm bản hợp nhất, chỉ một dòng "hợp nhất" được tích sẵn; Quản lý thuế và Trí tuệ nhân tạo không dòng nào được tích. **Không tích thêm và không bấm "Chọn tất cả".** Các dòng "Bãi bỏ", "Làm hết hiệu lực" là gợi ý máy đọc từ câu chữ, nhiều dòng sai: Luật Bảo hiểm xã hội gợi ý Bộ luật Lao động 45/2019/QH14 hết hiệu lực. Tích nhầm thì cả bộ luật đó mang nhãn hết hiệu lực trong chat.
5. **Duyệt và ghi vào kho.** Đợi trạng thái chuyển sang đã duyệt. Nếu báo lỗi chỉ mục thì bấm **Thử ghi lại**.
6. Đợi chỉ mục từ khoá dựng xong. Lệnh dưới in dòng cuối cùng; số điều phải bằng cột "Kho sau khi nạp" ở bảng:

```bash
$C logs --since 15m backend | grep '\[BM25\] Rebuilt' | tail -1
```

7. Xoá câu trả lời cũ còn trong bộ nhớ đệm (giữ tới 24 giờ), nếu không câu hỏi trùng vẫn ra câu trả lời lúc chưa có luật:

```bash
$C exec -T backend python -c "from scripts.sua_nhan_hieu_luc import xoa_cache; print('đã xoá', xoa_cache())"
```

8. Kiểm bằng số ở phần "Kiểm sau khi nạp", rồi hỏi 3 câu kiểm trong chat.

Chi phí mỗi luật: chỉ nhúng tên điều bằng `text-embedding-3-small`, dưới 0,001 USD.

## Bảng 7 luật

Nạp theo đúng thứ tự này thì cột cuối mới khớp (hiện kho có 68.971 điều). Nạp thứ tự khác thì cộng số điều vào số đang có.

| # | Luật | Link cần dán | Số hiệu / văn bản gốc | Số điều | Hiệu lực từ | Cảnh báo sẽ thấy | Kho sau khi nạp |
|---|---|---|---|---|---|---|---|
| 1 | **Cư trú** (thử trước) | `https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-06-vbhn-vpqh-468935.htm` | 06/VBHN-VPQH / 68/2020/QH14 | **38** | 01/07/2021 | không có | 69.009 |
| 2 | Trí tuệ nhân tạo | `https://congbao.chinhphu.vn/van-ban/luat-so-134-2025-qh15-468694.htm` | 134/2025/QH15 / không có | **35** | 01/03/2026 | không có | 69.044 |
| 3 | Quản lý thuế (bản gốc) | `https://congbao.chinhphu.vn/van-ban/luat-so-108-2025-qh15-468670.htm` | 108/2025/QH15 / không có | **53** | 01/07/2026 | không có | 69.097 |
| 4 | Trật tự, an toàn giao thông đường bộ | `https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-55-vbhn-vpqh-469185.htm` | 55/VBHN-VPQH / 36/2024/QH15 | **89** | 01/01/2025 | không có | 69.186 |
| 5 | Bảo hiểm xã hội | `https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-19-vbhn-vpqh-468972.htm` | 19/VBHN-VPQH / 41/2024/QH15 | **141** | 01/07/2025 | không có | 69.327 |
| 6 | Nhà ở | `https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-79-vbhn-vpqh-469209.htm` | 79/VBHN-VPQH / 27/2023/QH15 | **197** | 01/08/2024 | "Không nạp 1 điều đã được bãi bỏ: 192." (đúng) | 69.524 |
| 7 | Đất đai | `https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-44-vbhn-vpqh-469129.htm` | 44/VBHN-VPQH / 31/2024/QH15 | **260** | 01/08/2024 | không có | 69.784 |

**Quản lý thuế:** đúng là phải dán bản gốc. Bản hợp nhất 162/2026 có nội dung chỉ áp dụng từ 1/3/2027.

**Đất đai và Nhà ở** tự có ngày hết hiệu lực, không phải điền gì. Trong tab **Văn bản**, hai dòng này phải hiện hết hiệu lực từ 01/07/2027, thay thế bởi 47/2026/QH16 (Đất đai) và 56/2026/QH16 (Nhà ở). Người dùng thấy "Sẽ hết hiệu lực từ 01/07/2027"; từ ngày đó nhãn tự đổi thành đã hết. Riêng Đất đai, mô hình còn được dặn là quy định về giá đất áp dụng đến hết 31/12/2027.

## Kiểm sau khi nạp

Thay số hiệu bằng số hiệu **văn bản gốc**. Số điều trong MySQL và số vectơ phải bằng cột "Số điều":

```bash
$C exec -T backend python - 68/2020/QH14 <<'PY'
import sys
from services.lawdata.store import connect
from retrieve.two_stage_search import collection
so = sys.argv[1]
c = connect(); k = c.cursor()
k.execute("SELECT mapc FROM pddieu WHERE mapc LIKE %s", (f"VB:{so}:D%",)); ma = [r["mapc"] for r in k.fetchall()]
k.execute("SELECT hieu_luc_den, thay_the_boi FROM vanban WHERE so_hieu=%s", (so,)); print("sổ:", k.fetchone())
print("điều:", len(ma), "| vectơ:", len(collection.query(f'metadata["mapc"] in {ma}'.replace("'", '"'), output_fields=["id"])))
PY
```

### Ba câu hỏi kiểm cho mỗi luật

Hỏi mỗi câu trong một đoạn chat **mới**. Đạt khi câu trả lời dẫn đúng điều và bảng căn cứ ghi nhãn **Công báo**, không ghi Pháp điển.

| Luật | Câu hỏi | Phải dẫn |
|---|---|---|
| Cư trú | Điều kiện đăng ký tạm trú là gì? | Điều 27 |
| | Đăng ký thường trú cần hồ sơ gì? | Điều 21 |
| | Khi nào bị xóa đăng ký thường trú? | Điều 24 |
| Trí tuệ nhân tạo | Hệ thống trí tuệ nhân tạo được phân loại rủi ro thế nào? | Điều 9 |
| | Những hành vi nào bị cấm về trí tuệ nhân tạo? | Điều 7 |
| | Trách nhiệm minh bạch khi dùng trí tuệ nhân tạo là gì? | Điều 11 |
| Quản lý thuế | Hộ kinh doanh khai thuế, tính thuế thế nào? | Điều 13 |
| | Chậm nộp tiền thuế thì bị xử lý thế nào? | Điều 16 |
| | Khi nào bị ấn định thuế? | Điều 24 |
| Giao thông đường bộ | Giấy phép lái xe có bao nhiêu điểm và bị trừ điểm thế nào? | Điều 58 |
| | Các hạng giấy phép lái xe hiện nay | Điều 57 |
| | Xe máy được chở mấy người, có phải đội mũ bảo hiểm? | Điều 33 |
| Bảo hiểm xã hội | Điều kiện rút bảo hiểm xã hội một lần | Điều 70 |
| | Nghỉ thai sản khi sinh con được bao lâu? | Điều 53 |
| | Điều kiện hưởng trợ cấp hưu trí xã hội là gì? | Điều 21 |
| Nhà ở | Điều kiện mua nhà ở xã hội là gì? | Điều 78 |
| | Người nước ngoài được sở hữu bao nhiêu nhà ở tại Việt Nam? | Điều 19 |
| | Nhà chung cư trường hợp nào phải phá dỡ? | Điều 59 |
| Đất đai | Điều kiện chuyển nhượng quyền sử dụng đất là gì? | Điều 45 |
| | Nhà nước thu hồi đất ở thì được bồi thường thế nào? | Điều 98 |
| | Trường hợp nào không được bồi thường về đất khi thu hồi đất? | Điều 101 |

Trên bản sao, điều cần dẫn nằm trong 6 kết quả đầu ở cả 21 câu; câu trả lời của mô hình thì **chưa thử**. Chat vẫn có thể tìm thêm trên web (câu về mức tiền, hoặc luật cũ còn đứng cạnh luật mới), đó là bình thường.

## Gỡ một luật đã nạp

Gỡ khi số điều sai, câu kiểm trả lời sai, hoặc tới lúc thay bằng bản mới. Dùng số hiệu **văn bản gốc**, không phải số văn bản hợp nhất.

```bash
$C exec -T backend python -m scripts.go_van_ban 68/2020/QH14             # chạy thử, chỉ đọc: xem số điều sẽ gỡ
$C exec -T backend python -m scripts.go_van_ban 68/2020/QH14 --apply     # gỡ thật
$C restart backend                                                       # để chat dùng chỉ mục mới; gián đoạn 1–2 phút
```

- Chỉ gỡ điều do trang admin thêm vào, không đụng tới điều của Bộ Pháp điển. Nếu lần nạp đã sửa nội dung điều Pháp điển thì lệnh dừng và liệt kê; 7 luật trên không có điều nào như vậy.
- Lệnh tự xoá bộ nhớ đệm câu trả lời. Nội dung các điều đã gỡ còn trong bảng `dieu_lichsu`.
- Lỗi giữa chừng thì chạy lại đúng lệnh `--apply`.
- Nếu lúc duyệt lỡ tích ô "Làm hết hiệu lực" thì lệnh gỡ **không** đổi lại văn bản bị đánh dấu nhầm, chỉ liệt kê. Sửa ở tab **Văn bản**.
- Kiểm: lệnh ở phần "Kiểm sau khi nạp" phải ra `điều: 0`.
- Muốn nạp lại thì làm từ bước 1.

## Việc phải làm về sau

| Ngày | Việc |
|---|---|
| 1/1/2027 | Nạp Thuế TNCN và Công chứng, dùng bản áp dụng từ ngày này |
| 1/3/2027 | Quản lý thuế: chuyển sang bản hợp nhất 162/2026. Bảo hiểm xã hội: kiểm Luật 53/2026 |
| 1/7/2027 | Nạp Luật Đất đai 47/2026 và Luật Nhà ở 56/2026. **Đừng gỡ Luật Đất đai 31/2024 trước 1/1/2028**: quy định về giá đất còn áp dụng |

## Xem luật nào đã hết hiệu lực mà chưa có bản thay

Lệnh chỉ đọc, chạy lúc nào cũng được. Nhóm thiếu bản thay thế in trước, xếp theo số điều của luật cũ:

```bash
$C exec -T backend python -m scripts.ra_luat_het_hieu_luc
```

Danh sách rà ngày 28/12/2026 và đề xuất nạp tiếp: [ra-van-ban-het-hieu-luc.md](../bao-cao/ra-van-ban-het-hieu-luc.md).
