#!/usr/bin/env bash
# Sao lưu riêng văn bản người dùng lưu vào tài khoản (docs/deploy/BACKUP.md mục "Văn bản của tôi").
#   - drafting_docs (đã mã hoá) → docs.archive.gz;  drafting_deleted (mã văn bản đã xoá) → deleted.archive.gz
#   - Không giữ bản nào quá 14 ngày. Xoá bản cũ chạy TRƯỚC và luôn chạy, kể cả khi sao lưu mới bị lỗi.
#   - Không chép sang BACKUP_MIRROR_DIR: bản chép ngoài tầm kiểm soát thì không giữ được hạn 14 ngày.
# Chạy bằng systemd timer chatbot-backup-drafting (Persistent=true: máy tắt lúc tới giờ thì chạy bù khi bật lại).
# Biến: DRAFTING_BACKUP_DIR, ENV_FILE, MONGO_IMAGE. Khôi phục: restore_drafting.sh.
set -Eeuo pipefail
TEN=backup-drafting
# shellcheck source=lib/backup_common.sh
. "$(dirname "${BASH_SOURCE[0]}")/lib/backup_common.sh"

don_cu() {
  # Lần chạy sau cách một ngày, nên xoá từ ngày thứ 13 để không bản nào sống qua ngày 14.
  local d han=$(((MAX_AGE_DAYS - 1) * 86400))
  find "$DRAFTING_BACKUP_DIR" -mindepth 1 -maxdepth 1 -type d \( -name '20??-??-??_*' -o -name '.tmp-*' \) | while read -r d; do
    case "$(basename "$d")" in
      .tmp-*) rm -rf -- "$d" ;;
      *) if [ "$(tuoi "$d")" -ge "$han" ]; then log "Xoá bản quá hạn $(basename "$d")"; rm -rf -- "$d"; fi ;;
    esac
  done
}

chep() {  # văn bản trước, danh sách đã xoá sau: cái gì xoá trong lúc chép cũng có trong danh sách đã xoá
  local f
  # shellcheck disable=SC2016
  mongo_run "$1" rw 'mongodump --uri="$MONGO_URI" --db="$DB" --collection=drafting_docs --archive=/b/docs.archive.gz --gzip --quiet &&
    mongodump --uri="$MONGO_URI" --db="$DB" --collection=drafting_deleted --archive=/b/deleted.archive.gz --gzip --quiet' || return 1
  # Bảng chưa có thì mongodump thoát 0 mà không tạo file. Chưa ai xoá gì thì chưa có drafting_deleted.
  [ -f "$1/docs.archive.gz" ] || return 2
  [ -f "$1/deleted.archive.gz" ] || log "Chưa có danh sách đã xoá"
  for f in "$1"/*.gz; do gzip -t "$f" || return 1; done
  (cd "$1" && sha256sum -- *.gz >sha256sums && chmod 600 ./*) || return 1
}

main() {
  local ten tmp rc=0
  mkdir -p "$DRAFTING_BACKUP_DIR"; chmod 700 "$DRAFTING_BACKUP_DIR"
  exec 9>"$DRAFTING_BACKUP_DIR/.lock"
  flock -n 9 || { log "Đang có lần khác chạy, bỏ qua"; exit 0; }
  don_cu
  nap_mongo || exit 1
  ten="$(date +%F_%H%M%S)"; tmp="$DRAFTING_BACKUP_DIR/.tmp-$ten"
  mkdir -m 700 "$tmp"
  chep "$tmp" || rc=$?
  if [ "$rc" -ne 0 ]; then
    rm -rf -- "$tmp"
    [ "$rc" = 2 ] && { log "Chưa có bảng văn bản nào, không tạo bản sao lưu"; exit 0; }       # không để bản rỗng thành "bản mới nhất"
    log "LỖI: sao lưu thất bại, xoá bản dở"; exit 1
  fi
  mv "$tmp" "$DRAFTING_BACKUP_DIR/$ten"
  log "OK → $ten"
}

{ main "$@"; exit $?; }
