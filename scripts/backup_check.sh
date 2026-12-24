#!/usr/bin/env bash
# Có bản sao lưu đầy đủ nào trong MAX_GIO giờ qua không? Chỉ đọc. In một dòng cho người xem.
# Mã thoát: 0 ổn, 1 quá hạn hoặc bản chép sang ổ thứ hai đang lỗi. Windows gọi qua scripts/windows/canh-bao-sao-luu.ps1.
# Biến: BACKUP_DIR (/home/deploy/backups), MAX_GIO (48)
set -Eeuo pipefail
: "${BACKUP_DIR:=/home/deploy/backups}"
: "${MAX_GIO:=48}"

moi="" gio=0
# Bản thiếu nằm trong thieu/ nên không lọt vào đây; thiếu file hay còn THIEU.txt thì cũng không tính.
while read -r d; do
  [ -s "$d/mysql-law.sql.gz" ] && [ -s "$d/mongo.archive.gz" ] && [ -s "$d/sha256sums" ] && [ ! -e "$d/THIEU.txt" ] || continue
  n="$(basename "$d")"; t="${n#*_}"
  luc="$(date -d "${n%_*} ${t:0:2}:${t:2:2}:${t:4:2}" +%s 2>/dev/null)" || continue
  moi="$n"; gio=$((($(date +%s) - luc) / 3600)); break
done < <(find "$BACKUP_DIR" -mindepth 1 -maxdepth 1 -type d -name '20??-??-??_??????' 2>/dev/null | sort -r)

[ -n "$moi" ] || { echo "Không có bản sao lưu đầy đủ nào trong $BACKUP_DIR."; exit 1; }
if [ "$gio" -ge "$MAX_GIO" ]; then
  echo "Đã $gio giờ chưa có bản sao lưu đầy đủ. Bản gần nhất: $moi. Xem $BACKUP_DIR/backup.log."
  exit 1
fi
[ ! -e "$BACKUP_DIR/.guong-loi" ] || { echo "Bản sao lưu $moi chưa chép được sang ổ thứ hai. Xem $BACKUP_DIR/backup.log."; exit 1; }
echo "Bản sao lưu đầy đủ gần nhất: $moi ($gio giờ trước)."
