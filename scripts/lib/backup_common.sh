# Dùng chung cho backup_drafting.sh, restore_drafting.sh (source, không chạy trực tiếp).
: "${ENV_FILE:=/home/deploy/deploy/secrets/.env.prod}"
: "${DRAFTING_BACKUP_DIR:=/home/deploy/backups-drafting}"
: "${MONGO_IMAGE:=mongo:8.0.34}"
: "${MONGO_NETWORK:=}"            # chỉ dùng khi thử với Mongo trong Docker
MAX_AGE_DAYS=14                   # câu đồng ý hứa với người dùng: không giữ bản sao lưu quá 14 ngày

log() { printf '%s [%s] %s\n' "$(date '+%F %T')" "${TEN:-backup}" "$*"; }

# Đọc 1 biến từ ENV_FILE mà không source cả file (không in giá trị).
env_get() {
  [ -r "$ENV_FILE" ] || return 0
  sed -n "s/^$1=//p" "$ENV_FILE" | tail -n1 | sed -E 's/^"(.*)"$/\1/; s/^'"'"'(.*)'"'"'$/\1/'
}

# Tuổi (giây) của thư mục <YYYY-MM-DD_HHMMSS>; tên không đọc được thì coi như quá cũ.
tuoi() {
  local n d t
  n="$(basename "$1")"; d="${n%_*}"; t="${n#*_}"
  t="$(date -d "$d ${t:0:2}:${t:2:2}:${t:4:2}" +%s 2>/dev/null)" || { echo 999999999; return; }
  echo "$(($(date +%s) - t))"
}

nap_mongo() {  # đặt MONGO_URI, DB (export) hoặc báo lỗi
  MONGO_URI="$(env_get MONGODB_URI)"; DB="$(env_get MONGODB_DB)"
  [ -n "$MONGO_URI" ] && [ -n "$DB" ] || { log "LỖI: thiếu MONGODB_URI hoặc MONGODB_DB trong $ENV_FILE"; return 1; }
  export MONGO_URI DB
  docker image inspect "$MONGO_IMAGE" >/dev/null 2>&1 || docker pull -q "$MONGO_IMAGE" >/dev/null || { log "LỖI: không tải được $MONGO_IMAGE"; return 1; }
}

# mongo_run <thư mục gắn vào /b> <ro|rw> <lệnh sh>: URI qua biến môi trường, không lộ trên dòng lệnh.
mongo_run() {
  docker run --rm -e MONGO_URI -e DB -e HOME=/tmp ${MONGO_NETWORK:+--network "$MONGO_NETWORK"} -v "$1:/b:$2" --user "$(id -u):$(id -g)" "$MONGO_IMAGE" sh -c "$3"
}
