#!/usr/bin/env bash
# Backup hằng ngày, chạy bằng systemd timer chatbot-backup (docs/deploy/BACKUP.md):
#   - MySQL `law` (dữ liệu pháp điển + usage_daily)  → mysql-law.sql.gz      (mysqldump trong container)
#   - MongoDB Atlas (chat, memory, vai trò, rà soát) → mongo.archive.gz      (mongodump, image mongo)
#     TRỪ các bảng drafting_* (văn bản người dùng lưu): sao lưu riêng, tối đa 14 ngày — scripts/backup_drafting.sh
#   - sha256sums + manifest.txt (số dòng pddieu, kích thước)
# Neo4j và Milvus KHÔNG backup: dựng lại từ MySQL (RUNBOOK "Dựng lại Neo4j / Milvus").
#
# Bản đầy đủ: $BACKUP_DIR/<ngày>, giữ KEEP bản gần nhất. Một phần hỏng thì phần còn lại vào $BACKUP_DIR/thieu/<ngày> (có THIEU.txt),
# giữ KEEP_THIEU bản: nằm riêng nên không bao giờ được tính là bản tốt, không đẩy bản đầy đủ ra khỏi KEEP.
# BACKUP_MIRROR_DIR (tuỳ chọn): chép bản đầy đủ sang ổ khác (vd /mnt/d/Backups/chatbot), cũng giữ KEEP bản.
#
# Biến: BACKUP_DIR (/home/deploy/backups), ENV_FILE (lấy MONGODB_URI/MONGODB_DB), COMPOSE_PROJECT (chatbot), KEEP (7), KEEP_THIEU (3),
#       WAIT_MYSQL (600: số giây chờ MySQL khoẻ), MIN_GIO (0: có bản đầy đủ mới hơn chừng này giờ thì không sao lưu lại),
#       BACKUP_MIRROR_DIR, MONGO_IMAGE, SKIP_MONGO (0; bản tạo ra là bản thiếu)
# Mã thoát ≠ 0 nếu phần nào lỗi, kể cả khi đã giữ được bản thiếu.

set -Eeuo pipefail

: "${BACKUP_DIR:=/home/deploy/backups}"
: "${ENV_FILE:=/home/deploy/deploy/secrets/.env.prod}"
: "${COMPOSE_PROJECT:=chatbot}"
: "${KEEP:=7}"
: "${KEEP_THIEU:=3}"
: "${WAIT_MYSQL:=600}"
: "${WAIT_INTERVAL:=5}"
: "${MIN_GIO:=0}"
: "${BACKUP_MIRROR_DIR:=}"
: "${MONGO_IMAGE:=mongo:8.0.34}"
: "${SKIP_MONGO:=0}"

log() { printf '%s [backup] %s\n' "$(date '+%F %T')" "$*"; }

container() {  # container của service trong project compose (không cần file compose)
  docker ps -q --filter "label=com.docker.compose.project=$COMPOSE_PROJECT" \
    --filter "label=com.docker.compose.service=$1" | head -n1
}

# Chờ container mysql healthy (máy vừa bật, hoặc đang deploy), tối đa WAIT_MYSQL giây. Đặt CID.
cho_mysql() {
  local han=$(($(date +%s) + WAIT_MYSQL)) tt noi=0
  while :; do
    CID="$(container mysql 2>/dev/null)" || CID=""
    tt="không thấy container"
    [ -z "$CID" ] || tt="$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' "$CID" 2>/dev/null)" || tt="không đọc được trạng thái"
    case "$tt" in healthy|running) return 0 ;; esac
    if [ "$(date +%s)" -ge "$han" ]; then
      log "LỖI: MySQL chưa sẵn sàng sau ${WAIT_MYSQL}s ($tt)"
      # Docker Desktop (WSL integration) chiếm /var/run/docker.sock: lệnh docker nói chuyện với máy khác, container production vẫn chạy.
      if [ "$(docker info --format '{{.OperatingSystem}}' 2>/dev/null)" = "Docker Desktop" ]; then
        log "LỖI: docker đang trỏ vào Docker Desktop, không phải Docker của production — xem BACKUP.md mục \"Docker Desktop\""
      fi
      return 1
    fi
    [ "$noi" = 1 ] || { log "Chờ MySQL ($tt)"; noi=1; }
    sleep "$WAIT_INTERVAL"
  done
}

# Đọc 1 biến từ ENV_FILE mà không source cả file (không in giá trị).
env_get() {
  [ -r "$ENV_FILE" ] || return 0
  sed -n "s/^$1=//p" "$ENV_FILE" | tail -n1 | sed -E 's/^"(.*)"$/\1/; s/^'"'"'(.*)'"'"'$/\1/'
}

# Lưu ý: hàm được gọi dạng `hàm || rc=1` → bash TẮT set -e bên trong; mọi lệnh phải tự `|| return 1`.
backup_mysql() {
  local out="$1/mysql-law.sql.gz" cid n
  cho_mysql || return 1
  cid="$CID"
  docker exec "$cid" sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysqldump -uroot --single-transaction --quick --routines --triggers --events --hex-blob --set-gtid-purged=OFF --default-character-set=utf8mb4 --databases law' \
    | gzip -6 >"$out" || { log "LỖI: mysqldump thất bại"; return 1; }
  gzip -t "$out" || { log "LỖI: file dump MySQL hỏng"; return 1; }
  zcat "$out" | tail -n1 | grep -q '^-- Dump completed' || { log "LỖI: dump MySQL không có dòng kết thúc"; return 1; }
  n="$(docker exec "$cid" sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot -N -B law -e "SELECT COUNT(*) FROM pddieu"')" \
    || { log "LỖI: không đếm được pddieu"; return 1; }
  printf 'mysql pddieu=%s\n' "$n" >>"$1/manifest.txt"
  log "MySQL OK ($(du -h "$out" | cut -f1), pddieu=$n)"
}

backup_mongo() {
  local dir="$1" uri db
  if [ "$SKIP_MONGO" = 1 ]; then log "SKIP_MONGO=1 — bỏ qua MongoDB"; return 0; fi
  uri="$(env_get MONGODB_URI)"; db="$(env_get MONGODB_DB)"
  [ -n "$uri" ] || { log "LỖI: không có MONGODB_URI trong $ENV_FILE"; return 1; }
  # Loại được bảng chỉ khi biết tên cơ sở dữ liệu; thiếu thì dừng, không chép nhầm văn bản người dùng vào bản giữ lâu.
  [ -n "$db" ] || { log "LỖI: không có MONGODB_DB trong $ENV_FILE"; return 1; }
  docker image inspect "$MONGO_IMAGE" >/dev/null 2>&1 || docker pull -q "$MONGO_IMAGE" >/dev/null \
    || { log "LỖI: không tải được $MONGO_IMAGE"; return 1; }
  # URI qua biến môi trường (không lộ trên dòng lệnh / ps); ghi thẳng vào thư mục backup.
  MONGO_URI="$uri" docker run --rm -e MONGO_URI ${MONGO_NETWORK:+--network "$MONGO_NETWORK"} -v "$dir:/out" --user "$(id -u):$(id -g)" \
    "$MONGO_IMAGE" sh -c 'exec mongodump --uri="$MONGO_URI" '"--db=$db"' --excludeCollectionsWithPrefix=drafting_ --archive=/out/mongo.archive.gz --gzip --quiet' \
    || { log "LỖI: mongodump thất bại"; return 1; }
  gzip -t "$dir/mongo.archive.gz" || { log "LỖI: file mongo.archive.gz hỏng/thiếu"; return 1; }
  printf 'mongo db=%s bytes=%s\n' "$db" "$(stat -c %s "$dir/mongo.archive.gz")" >>"$dir/manifest.txt"
  log "MongoDB OK ($(du -h "$dir/mongo.archive.gz" | cut -f1))"
}

prune() {  # prune <thư mục> <số bản giữ>: giữ các thư mục ngày mới nhất
  [ -d "$1" ] || return 0
  find "$1" -mindepth 1 -maxdepth 1 -type d -name '20??-??-??_*' | sort -r | tail -n +"$(($2 + 1))" |
    while read -r old; do log "Xoá bản cũ $old"; rm -rf -- "$old"; done
}

moi_nhat() { find "$BACKUP_DIR" -mindepth 1 -maxdepth 1 -type d -name '20??-??-??_??????' | sort | tail -n1; }

tuoi_gio() {  # tuổi (giờ) của thư mục <YYYY-MM-DD_HHMMSS>
  local n d t
  n="$(basename "$1")"; d="${n%_*}"; t="${n#*_}"
  t="$(date -d "$d ${t:0:2}:${t:2:2}:${t:4:2}" +%s 2>/dev/null)" || { echo 999999; return; }
  echo "$((($(date +%s) - t) / 3600))"
}

# Chép bản đầy đủ mới nhất sang BACKUP_MIRROR_DIR nếu ở đó chưa có. Lỗi thì để lại .guong-loi cho backup_check.sh.
chep_guong() {
  local dir name tam o
  if [ -z "$BACKUP_MIRROR_DIR" ]; then rm -f "$BACKUP_DIR/.guong-loi"; return 0; fi
  dir="$(moi_nhat)"
  [ -n "$dir" ] || return 0
  name="$(basename "$dir")"; tam="$BACKUP_MIRROR_DIR/.tmp-$name"
  if [ -d "$BACKUP_MIRROR_DIR/$name" ]; then rm -f "$BACKUP_DIR/.guong-loi"; return 0; fi
  # Ổ Windows chưa gắn thì mkdir sẽ tạo thư mục ngay trong ổ WSL, tưởng là đã chép ra ngoài.
  o="$(sed -nE 's#^(/mnt/[a-z])(/.*)?$#\1#p' <<<"$BACKUP_MIRROR_DIR")"
  if { [ -z "$o" ] || mountpoint -q "$o"; } && mkdir -p "$BACKUP_MIRROR_DIR" && rm -rf -- "$tam" && cp -r "$dir" "$tam" &&
     (cd "$tam" && sha256sum -c --quiet sha256sums) && mv "$tam" "$BACKUP_MIRROR_DIR/$name"; then
    rm -f "$BACKUP_DIR/.guong-loi"
    log "Đã chép sang $BACKUP_MIRROR_DIR/$name"
    prune "$BACKUP_MIRROR_DIR" "$KEEP"
  else
    log "LỖI: chép sang BACKUP_MIRROR_DIR=$BACKUP_MIRROR_DIR thất bại"
    date '+%F %T' >"$BACKUP_DIR/.guong-loi"
    return 1
  fi
}

main() {
  mkdir -p "$BACKUP_DIR"
  chmod 700 "$BACKUP_DIR"
  exec 9>"$BACKUP_DIR/.lock"
  flock -n 9 || { log "Đang có backup khác chạy — bỏ qua"; exit 0; }
  find "$BACKUP_DIR" -mindepth 1 -maxdepth 1 -type d -name '.tmp-*' -exec rm -rf -- {} +     # lần trước bị tắt máy giữa chừng

  local name tmp thieu="" cu
  cu="$(moi_nhat)"
  if [ "$MIN_GIO" -gt 0 ] && [ -n "$cu" ] && [ "$(tuoi_gio "$cu")" -lt "$MIN_GIO" ]; then
    log "Đã có bản đầy đủ $(basename "$cu") trong $MIN_GIO giờ qua — bỏ qua"
    chep_guong || exit 1
    exit 0
  fi
  name="$(date +%F_%H%M%S)"
  tmp="$BACKUP_DIR/.tmp-$name"
  mkdir -m 700 "$tmp"
  printf 'backup %s host=%s\n' "$name" "$(hostname)" >"$tmp/manifest.txt"

  # Phần hỏng không để lại file: bản thiếu chỉ chứa phần đã kiểm xong. MongoDB trước, để không phải đợi MySQL.
  backup_mongo "$tmp" || { rm -f "$tmp/mongo.archive.gz"; thieu="mongo"; }
  backup_mysql "$tmp" || { rm -f "$tmp/mysql-law.sql.gz"; thieu="${thieu:+$thieu }mysql"; }

  if [ "$thieu" = "mongo mysql" ] || { [ "$thieu" = mysql ] && [ "$SKIP_MONGO" = 1 ]; }; then
    log "Backup $name THẤT BẠI — không phần nào dùng được, xoá bản dở"
    rm -rf -- "$tmp"
    exit 1
  fi
  (cd "$tmp" && sha256sum -- *.gz >sha256sums)
  if [ -n "$thieu" ] || [ "$SKIP_MONGO" = 1 ]; then
    printf 'BẢN THIẾU, không có: %s\n' "${thieu:-mongo (SKIP_MONGO=1)}" | tee -a "$tmp/manifest.txt" >"$tmp/THIEU.txt"
    chmod 600 "$tmp"/*
    mkdir -p -m 700 "$BACKUP_DIR/thieu"
    mv "$tmp" "$BACKUP_DIR/thieu/$name"
    prune "$BACKUP_DIR/thieu" "$KEEP_THIEU"
    log "Backup $name THIẾU (${thieu:-mongo, SKIP_MONGO=1}) → $BACKUP_DIR/thieu/$name; bản đầy đủ mới nhất vẫn là $(basename "${cu:-(chưa có)}")"
    [ -z "$thieu" ] || exit 1
    exit 0
  fi
  chmod 600 "$tmp"/*
  mv "$tmp" "$BACKUP_DIR/$name"
  log "Backup OK → $BACKUP_DIR/$name"
  prune "$BACKUP_DIR" "$KEEP"
  chep_guong || exit 1
}

{ main "$@"; exit $?; }
