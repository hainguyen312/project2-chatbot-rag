#!/usr/bin/env bash
# Khôi phục văn bản người dùng từ bản của backup_drafting.sh, KHÔNG làm văn bản đã xoá sống lại.
#   scripts/restore_drafting.sh                  xem sẽ khôi phục bản nào, không ghi gì
#   scripts/restore_drafting.sh --ghi [thư mục]  khôi phục (mặc định bản mới nhất)
# Cách làm: nạp vào bảng tạm, gộp danh sách đã xoá, rồi chỉ chuyển sang bảng thật những văn bản KHÔNG có trong danh sách đó. Văn bản đang có
# thì giữ nguyên, không ghi đè. Bản sao lưu quá 14 ngày bị từ chối. Không dùng mongorestore --drop cho hai bảng này.
set -Eeuo pipefail
TEN=restore-drafting
# shellcheck source=lib/backup_common.sh
. "$(dirname "${BASH_SOURCE[0]}")/lib/backup_common.sh"

# shellcheck disable=SC2016
GOP='
const d = connect(process.env.MONGO_URI).getSiblingDB(process.env.DB);
d.drafting_tam_deleted.aggregate([{$merge: {into: "drafting_deleted", whenMatched: "keepExisting"}}]);
const truoc = d.drafting_docs.countDocuments(), tam = d.drafting_tam_docs.countDocuments();
d.drafting_tam_docs.aggregate([
  {$lookup: {from: "drafting_deleted", localField: "_id", foreignField: "_id", as: "x"}}, {$match: {x: []}}, {$unset: "x"},
  {$merge: {into: "drafting_docs", whenMatched: "keepExisting"}}]);
print("trong bản sao lưu: " + tam + ", khôi phục thêm: " + (d.drafting_docs.countDocuments() - truoc));'
DON='const d = connect(process.env.MONGO_URI).getSiblingDB(process.env.DB); d.drafting_tam_docs.drop(); d.drafting_tam_deleted.drop();'

don_tam() { mongo_run "$1" ro "mongosh --nodb --quiet --eval '$DON'" >/dev/null; }

main() {
  local ghi=0 b
  [ "${1:-}" = --ghi ] && { ghi=1; shift; }
  b="${1:-$(find "$DRAFTING_BACKUP_DIR" -mindepth 1 -maxdepth 1 -type d -name '20??-??-??_*' 2>/dev/null | sort | tail -n1)}"
  [ -n "$b" ] && [ -d "$b" ] || { log "LỖI: không có bản sao lưu nào"; exit 1; }
  b="$(cd "$b" && pwd)"
  [ "$(tuoi "$b")" -le $((MAX_AGE_DAYS * 86400)) ] || { log "LỖI: bản $(basename "$b") quá $MAX_AGE_DAYS ngày, không được dùng"; exit 1; }
  (cd "$b" && sha256sum -c --quiet sha256sums) || { log "LỖI: bản sao lưu hỏng"; exit 1; }
  if [ "$ghi" = 0 ]; then log "Sẽ khôi phục $(basename "$b"). Chạy lại với --ghi để làm thật."; exit 0; fi
  nap_mongo || exit 1
  don_tam "$b" || { log "LỖI: không kết nối được MongoDB"; exit 1; }
  # shellcheck disable=SC2016
  if ! mongo_run "$b" ro 'for x in docs deleted; do [ -f /b/$x.archive.gz ] || continue; mongorestore --uri="$MONGO_URI" --archive=/b/$x.archive.gz --gzip --quiet --noIndexRestore \
      --nsInclude="$DB.drafting_$x" --nsFrom="$DB.drafting_$x" --nsTo="$DB.drafting_tam_$x" || exit 1; done' ||
     ! mongo_run "$b" ro "mongosh --nodb --quiet --eval '$GOP'"; then
    don_tam "$b" || true
    log "LỖI: khôi phục thất bại, chạy lại được"; exit 1
  fi
  don_tam "$b" || { log "LỖI: chưa dọn được bảng tạm drafting_tam_*, chạy lại lệnh này"; exit 1; }
  log "Khôi phục xong từ $(basename "$b")"
}

{ main "$@"; exit $?; }
