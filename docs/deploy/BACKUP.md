# Backup & khôi phục

## Cái gì được backup

| Dữ liệu | Cách | File |
|---|---|---|
| MySQL `law` (pháp điển, `usage_daily`, `usage_calls`) | `mysqldump --single-transaction --set-gtid-purged=OFF` trong container | `mysql-law.sql.gz` |
| MongoDB Atlas `chatbot_rag` (chat, memory, vai trò, rà soát), **trừ các bảng `drafting_*`** | `mongodump --archive --gzip` (image `mongo:8.0.34`) | `mongo.archive.gz` |
| Neo4j | **không** — dựng lại từ MySQL (~1 phút, miễn phí) | — |
| Milvus | **không** — nhúng lại từ MySQL (~4 phút, ~0,05 USD) | — |
| Bí mật (`.env.prod`, `firebase-credentials.json`) | **không** — tự giữ trong trình quản lý mật khẩu | — |

Mỗi bản: `/home/deploy/backups/<YYYY-MM-DD_HHMMSS>/` gồm 2 file trên + `sha256sums` +
`manifest.txt` (số điều `pddieu`, db Mongo). Thư mục 700, file 600. Giữ **7 bản** mới nhất
(`KEEP`).

**Bản thiếu.** Một phần hỏng (vd không tới được MySQL) thì phần còn lại vào `/home/deploy/backups/thieu/<ngày>/`, có
`THIEU.txt` ghi thiếu gì, giữ 3 bản riêng (`KEEP_THIEU`). Bản thiếu không tính là bản tốt, không chép sang ổ thứ hai, không
đẩy bản đầy đủ nào ra khỏi 7 bản; script vẫn thoát ≠ 0. Cả hai phần hỏng thì không giữ gì.

## Lịch chạy

systemd timer `chatbot-backup.timer`: **03:15 hằng ngày** (giờ VN). Máy tắt lúc đó thì chạy bù ngay khi bật lại
(`Persistent=true`). Mỗi lần chạy:

- Chờ MySQL `healthy` tối đa 10 phút (`WAIT_MYSQL`), vì máy vừa bật hay đang deploy thì MySQL chưa sẵn sàng.
- Hỏng thì thử lại sau 15 phút, tối đa 3 lần.
- Có bản đầy đủ trong 6 giờ qua (`MIN_GIO`) thì không tạo thêm, để bản trùng ngày không đẩy bản cũ ra.
- Chung một khoá (`backups/.lock`) với cron cũ và lần chạy tay: không bao giờ có hai lần chạy cùng lúc.

Log: `/home/deploy/backups/backup.log`.

### Cài timer, gỡ cron (một lần)

Trước đây dùng cron `15 3 * * *`. Cron **không chạy bù**: máy tắt lúc 03:15 thì mất hẳn bản hôm đó. Cài sau khi bản có các file
này đã được deploy. Mở PowerShell, vào WSL bằng root (`wsl -d Ubuntu -u root`), rồi chạy lần lượt:

```bash
# 1. Cài và bật timer
install -m 644 /home/deploy/deploy/repo/scripts/systemd/chatbot-backup.{service,timer} /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now chatbot-backup.timer

# 2. Chạy ngay một lần, xem kết quả: phải có "Backup OK" (hoặc "bỏ qua" nếu vừa có bản đầy đủ trong 6 giờ)
systemctl start chatbot-backup.service; tail -n 5 /home/deploy/backups/backup.log

# 3. Bước 2 đạt thì gỡ cron. Chỉ bỏ dòng gọi backup.sh, có chép lại bản cũ
crontab -u deploy -l > /root/crontab-deploy.cu
grep -v 'bin/backup\.sh' /root/crontab-deploy.cu | crontab -u deploy -

# 4. Kiểm: không còn dòng backup.sh, timer có giờ chạy kế tiếp
crontab -u deploy -l; systemctl list-timers chatbot-backup.timer --no-pager
```

Quay lại như cũ: `systemctl disable --now chatbot-backup.timer && crontab -u deploy /root/crontab-deploy.cu`.

Chạy tay (user `deploy`): `/home/deploy/deploy/bin/backup.sh`. Lệnh này luôn tạo bản mới, không xét 6 giờ.

### Ổ thứ hai

Bản sao lưu nằm trong ổ ảo của WSL (`ext4.vhdx`), **cùng ổ C: với dữ liệu MySQL gốc**: hỏng ổ C: hay hỏng file vhdx là mất
MySQL lẫn bản sao lưu. MongoDB nằm trên Atlas nên không mất theo. Máy có ổ vật lý thứ hai là **D:**, nên chép sang đó:

```bash
# root trong WSL, sau khi cài timer
mkdir -p /etc/systemd/system/chatbot-backup.service.d
printf '[Service]\nEnvironment=BACKUP_MIRROR_DIR=/mnt/d/Backups/chatbot\n' > /etc/systemd/system/chatbot-backup.service.d/o-thu-hai.conf
systemctl daemon-reload && systemctl start chatbot-backup.service; tail -n 3 /home/deploy/backups/backup.log   # "Đã chép sang …"
```

Script kiểm sha256 sau khi chép và cũng giữ 7 bản ở đó. Ổ chưa gắn hoặc chép lỗi thì báo, lần sau chép bù.

- Bản sao lưu có nội dung chat và **không mã hoá**. Ai dùng được Windows trên máy này đều mở được file trên D:.
- Đừng để vào thư mục OneDrive của trường hay của cơ quan: nội dung chat của người dùng sẽ lên tài khoản do nơi khác quản lý.
- D: vẫn nằm trong cùng máy, không cứu được khi mất máy. Muốn chắc hơn thì thỉnh thoảng chép tay ra ổ cứng ngoài.

### Cảnh báo quá 48 giờ

`scripts/backup_check.sh` báo lỗi khi quá 48 giờ không có bản **đầy đủ** nào, hoặc bản chép sang ổ thứ hai đang lỗi. Windows gọi
nó 30 phút sau khi đăng nhập rồi mỗi 6 giờ, có lỗi thì hiện hộp thoại. Vì chạy từ ngoài WSL nên timer hỏng hay WSL không chạy
cũng vẫn báo. Cài trong PowerShell của Windows, không cần quyền quản trị:

```powershell
$d = "$env:LOCALAPPDATA\chatbot"; New-Item -ItemType Directory -Force $d | Out-Null
$w = (wsl.exe -d Ubuntu -u root -- wslpath -a ($d -replace '\\', '/')).Trim()
wsl.exe -d Ubuntu -u root -- cp /home/deploy/deploy/repo/scripts/windows/canh-bao-sao-luu.ps1 "$w/"
$a = New-ScheduledTaskAction -Execute powershell.exe -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$d\canh-bao-sao-luu.ps1`""
$t = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"; $t.Delay = "PT30M"
$t.Repetition = (New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Hours 6)).Repetition
$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit 0
Register-ScheduledTask -TaskName Chatbot-CanhBaoSaoLuu -Action $a -Trigger $t -Settings $s -Force

# Thử ngay: in kết quả, không hiện hộp thoại
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$d\canh-bao-sao-luu.ps1" -ChiIn
```

Gỡ: `Unregister-ScheduledTask Chatbot-CanhBaoSaoLuu`.

### Docker Desktop

Bật Docker Desktop khi nó đang tích hợp với distro `Ubuntu` thì nó chiếm `/var/run/docker.sock`. Container production vẫn chạy,
nhưng mọi lệnh `docker` trong Ubuntu nói chuyện với Docker Desktop, nên sao lưu "không thấy container mysql". Đây là nguyên nhân
của cả 5 lần hỏng 27/11, 29/11, 10/12, 12/12 và 13/12: theo syslog, lần nào Docker Desktop cũng được bật sau lần khởi động Docker
cuối cùng; các đêm Docker được khởi động lại sau đó thì đều chạy được. Không lần nào trùng lúc deploy hay lúc máy vừa bật.
MongoDB vẫn sao lưu được vì chỉ cần một container tạm.

- **Tránh hẳn:** Docker Desktop → Settings → Resources → WSL integration → tắt `Ubuntu`.
- **Đang bị:** tắt Docker Desktop, rồi `systemctl stop docker; systemctl restart docker.socket; systemctl start docker`
  (production gián đoạn khoảng 1 phút).
- Kiểm: `docker info --format '{{.OperatingSystem}}'` phải ra `Ubuntu …`, không phải `Docker Desktop`.

## Kiểm tra bản backup

```bash
B=$(ls -d /home/deploy/backups/20* | tail -1)
(cd "$B" && sha256sum -c sha256sums) && cat "$B/manifest.txt"
grep -E "OK|LỖI|THIẾU|THẤT BẠI" /home/deploy/backups/backup.log | tail
/home/deploy/deploy/bin/backup_check.sh
```

**Lần thử gần nhất: 24/12/2026, bản `2026-12-22_031502`**, container tạm trong WSL, mạng nội bộ riêng, xong thì xoá:

| Bước | Thời gian |
|---|---|
| Kiểm sha256 | 0,2 giây |
| Tạo container, chờ MySQL nhận kết nối | 10 giây |
| Nạp MySQL | 9,5 giây |
| Nạp MongoDB | 0,6 giây |
| **Tổng** | **20 giây** |

- MySQL: đủ 15 bảng. 14 bảng khớp cả số dòng lẫn `CHECKSUM TABLE` với production đang chạy (`pddieu` 71.173, `pdmuclienquan`
  38.435, `pdfile` 5.774, `pdchuong` 1.680); chỉ `usage_daily` khác (3 so với 4 dòng) vì là bộ đếm từng ngày.
- MongoDB: 8 bảng, `validate` đều đạt: `conversations` 26, `memories` 13, `doc_reviews` 1, `doc_review_files` 1 file, `memory_settings` 1,
  `user_roles` 1, `semantic_cache` 0. Không so với Atlas.

Thời gian này chưa gồm dựng lại Neo4j (~1 phút) và Milvus (~4 phút).

Lần trước, ngày 16/11, vào container tạm: MySQL khớp từng bảng (pddieu 66.706,
pdmuclienquan 38.435, pdchuong 1.583, pdfile 5.774, tiếng Việt đúng); Mongo 8 collection khớp số
document với Atlas. **Nên thử khôi phục lại mỗi tháng** (mục "Thử khôi phục" dưới).

## Khôi phục MySQL (production)

> Ghi đè dữ liệu `law` đang chạy. Dừng backend trước để không có ghi giữa chừng.

```bash
cd /home/deploy/apps/chatbot            # hoặc /home/deploy/deploy/repo
C="docker compose -f docker-compose.prod.yml --env-file .env.prod"
B=/home/deploy/backups/<bản>
(cd "$B" && sha256sum -c sha256sums)
$C stop backend
zcat "$B/mysql-law.sql.gz" \
  | $C exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot --default-character-set=utf8mb4'
$C exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot -N law -e "SELECT COUNT(*) FROM pddieu"'
$C start backend
```

Dump chứa `DROP TABLE IF EXISTS` cho từng bảng → nạp đè sạch. Dữ liệu điều thay đổi so với lúc
dựng đồ thị/vector → dựng lại Neo4j và Milvus (RUNBOOK).

## Khôi phục MongoDB Atlas

> `--drop` xoá collection trên Atlas trước khi nạp. Cân nhắc khôi phục vào DB khác trước để
> xem (`--nsFrom 'chatbot_rag.*' --nsTo 'chatbot_rag_restore.*'`).

```bash
B=/home/deploy/backups/<bản>
U=$(sed -n 's/^MONGODB_URI=//p' /home/deploy/apps/chatbot/.env.prod | tail -1)
MONGO_URI="$U" docker run --rm -e MONGO_URI -v "$B:/in:ro" mongo:8.0.34 \
  sh -c 'mongorestore --uri="$MONGO_URI" --archive=/in/mongo.archive.gz --gzip --drop'
unset U
```

## Thử khôi phục (không đụng production)

```bash
B=$(ls -d /home/deploy/backups/20* | tail -1); P=$(openssl rand -hex 12)
docker network create --internal rst        # mạng riêng, không ra Internet
docker run -d --rm --name rst-mysql --network rst -e MYSQL_ROOT_PASSWORD=$P mysql:9.6.0
docker run -d --rm --name rst-mongo --network rst mongo:8.0.34
# chờ ~30 s cho mysql
zcat "$B/mysql-law.sql.gz" | docker exec -i rst-mysql sh -c "MYSQL_PWD=$P mysql -uroot --default-character-set=utf8mb4"
docker exec rst-mysql sh -c "MYSQL_PWD=$P mysql -uroot -N law -e 'SELECT COUNT(*) FROM pddieu'"   # bằng số trong $B/manifest.txt
docker cp "$B/mongo.archive.gz" rst-mongo:/tmp/m.gz
docker exec rst-mongo sh -c 'mongorestore --archive=/tmp/m.gz --gzip --quiet && mongosh --quiet --eval "db.getSiblingDB(\"chatbot_rag\").getCollectionNames()"'
docker rm -fv rst-mysql rst-mongo; docker network rm rst
```

Test tự động của script: `tests/test_backup_script.py`, `tests/test_drafting_backup.py`.

## Văn bản của tôi (bảng `drafting_docs`, `drafting_deleted`)

Người dùng được hứa bản sao lưu văn bản của họ giữ tối đa 14 ngày, nên hai bảng này **không** nằm trong `mongo.archive.gz` mà sao lưu riêng vào
`/home/deploy/backups-drafting/`, bằng `scripts/backup_drafting.sh`. Nội dung đã mã hoá; khoá `DRAFTING_STORAGE_KEYS` không nằm trong bản sao lưu nào. Không chép
thư mục này sang OneDrive hay ổ khác: bản chép không tự xoá theo hạn.

Cài một lần (root), **trước khi** bật `DRAFTING_STORAGE`:

```bash
cp /home/deploy/deploy/repo/scripts/systemd/chatbot-backup-drafting.{service,timer} /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now chatbot-backup-drafting.timer
systemctl start chatbot-backup-drafting.service && journalctl -u chatbot-backup-drafting -n 5 --no-pager
```

Chạy 03:40 hằng ngày; máy tắt lúc đó thì chạy bù khi bật lại. Mỗi lần chạy xoá bản từ 13 ngày tuổi trước rồi mới tạo bản mới. Máy tắt lâu thì bản cũ vẫn nằm
trên ổ cho tới lúc bật lại.

Khôi phục (user `deploy`). Không dùng `mongorestore` trực tiếp cho hai bảng này: văn bản đã xoá sẽ sống lại.

```bash
/home/deploy/deploy/bin/restore_drafting.sh          # xem sẽ dùng bản nào, không ghi gì
/home/deploy/deploy/bin/restore_drafting.sh --ghi    # đưa về văn bản bị mất; văn bản đã xoá và văn bản đang có giữ nguyên
```

Mất cả cơ sở dữ liệu thì những lần xoá sau bản sao lưu mới nhất không còn dấu vết: báo người dùng kiểm lại danh sách.
