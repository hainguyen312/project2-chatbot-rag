"""
Xuất dữ liệu pháp điển đã nạp (bằng main.py) thành file JSON cho trang admin
"Cập nhật pháp điển" (POST /phapdien, services/lawdata/phapdien.py):

  {"chude": [...], "demuc": [...], "chuong": [...], "dieu": [...]}

Chạy trong thư mục law-crawler (MYSQL_* trỏ tới DB vừa nạp):
  python export_phapdien_json.py phapdien_20261204.json
"""
import json
import sys

from models.models import PDChuDe, PDChuong, PDDeMuc, PDDieu


def main(out_path):
    data = {
        "chude": [{"id": c.id, "ten": c.ten, "stt": c.stt} for c in PDChuDe.select().order_by(PDChuDe.stt)],
        "demuc": [{"id": d.id, "ten": d.ten, "chude_id": d.chude_id_id, "stt": d.stt}
                  for d in PDDeMuc.select().order_by(PDDeMuc.stt)],
        "chuong": [{"mapc": c.mapc, "ten": c.ten, "demuc_id": c.demuc_id_id, "chimuc": c.chimuc, "stt": c.stt}
                   for c in PDChuong.select()],
        "dieu": [{"mapc": d.mapc, "ten": d.ten, "noidung": d.noidung, "vbqppl": d.vbqppl,
                  "vbqppl_link": d.vbqppl_link, "chuong_id": d.chuong_id_id, "demuc_id": d.demuc_id_id,
                  "chude_id": d.chude_id_id, "chimuc": d.chimuc, "stt": d.stt}
                 for d in PDDieu.select().order_by(PDDieu.demuc_id, PDDieu.stt)],
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print({k: len(v) for k, v in data.items()}, "->", out_path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "phapdien.json")
