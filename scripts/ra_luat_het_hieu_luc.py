"""
Rà văn bản hết hiệu lực trong kho luật đang chạy: văn bản thay thế đã có trong kho chưa. CHỈ ĐỌC, không có lệnh ghi nào.

  python -m scripts.ra_luat_het_hieu_luc            in bảng
  python -m scripts.ra_luat_het_hieu_luc --json     in JSON

Mỗi dòng: số hiệu, tên, số điều trong kho, ngày hết hiệu lực, rồi từng văn bản thay thế kèm số điều của nó đang có trong kho.
Thứ tự: thiếu luật thay thế, rồi chưa ghi văn bản thay thế, rồi đã đủ, cuối cùng là văn bản chỉ bị bãi bỏ (không có gì để nạp); trong mỗi nhóm xếp theo số điều của văn bản cũ trong kho.

Tự mở kết nối riêng với giao dịch READ ONLY (MySQL từ chối mọi lệnh ghi). Không dùng store.connect() vì hàm đó tạo bảng nếu thiếu.
Chỉ đọc hai bảng vanban, pddieu; không đụng Milvus, Neo4j, Mongo, không gọi mô hình.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pymysql

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from services.lawdata.phapdien import la_tieu_de  # noqa: E402
from services.lawdata.status import bai_bo_boi, ban_moi_nhat, hom_nay, tinh_trang  # noqa: E402
from services.lawdata.store import mysql_cfg, source_pair  # noqa: E402

THIEU, CHUA_GHI, DU = "THIẾU LUẬT THAY THẾ", "CHƯA GHI VĂN BẢN THAY THẾ", "ĐÃ CÓ LUẬT THAY THẾ TRONG KHO"
CHI_BO = "CHỈ BỊ BÃI BỎ, KHÔNG CÓ BẢN THAY"
NHOM = (THIEU, CHUA_GHI, DU, CHI_BO)


def so_hieu_cua(mapc: str, vbqppl: str | None) -> str:
    """Điều nạp từ Công báo mang mã VB:<số hiệu văn bản gốc>:D<điều>; điều Pháp điển thì đọc ở ghi chú nguồn."""
    if mapc.startswith("VB:") and ":D" in mapc:
        return mapc[3:].rsplit(":D", 1)[0]
    p = source_pair(vbqppl or "")
    return p[1] if p else ""


def dem_dieu(rows) -> Counter:
    return Counter(so for r in rows if not la_tieu_de(r["ten"]) and (so := so_hieu_cua(r["mapc"], r["vbqppl"])))


def ten_tu_dieu(rows) -> dict[str, str]:
    """Tên đầy đủ lấy ở ghi chú nguồn của điều ("… số 73/2021/QH14 Phòng, chống ma túy ngày …, có hiệu lực"): cột trich_yeu có dòng bị cắt ở dấu phẩy."""
    ten: dict[str, str] = {}
    for r in rows:
        chu = " ".join(re.sub(r"<[^>]*>", " ", r["vbqppl"] or "").split())
        so = so_hieu_cua(r["mapc"], r["vbqppl"])
        m = re.search(re.escape(so) + r"\s+(.+?),? có hiệu lực", chu) if so else None
        if m and len(m.group(1)) > len(ten.get(so, "")):
            ten[so] = m.group(1)
    return ten


def _ten(v: dict, day_du: str) -> str:
    loai, ten = v.get("loai") or "", max(v.get("trich_yeu") or "", day_du, key=len)
    return ten if ten.lower().startswith(loai.lower()) else f"{loai} {ten}".strip()


def lap_bang(vanban: list[dict], dem: Counter, ngay=None, ten: dict[str, str] | None = None) -> list[dict]:
    ngay = ngay or hom_nay()
    het = {v["so_hieu"] for v in vanban if tinh_trang(v, ngay) == "het_hieu_luc"}
    ra = []
    for v in vanban:
        if v["so_hieu"] not in het:
            continue
        bo = bai_bo_boi(v["so_hieu"], ngay)
        # Dò tới bản đang có hiệu lực; dò không ra thì giữ số ghi trong sổ cái
        ghi = "" if bo else ban_moi_nhat(v.get("thay_the_boi"), ngay) or v.get("thay_the_boi") or ""
        thay = [{"so_hieu": s, "so_dieu": dem[s], "cung_da_het": s in het}
                for s in dict.fromkeys(x.strip() for x in ghi.split(",")) if s]
        nhom = CHI_BO if bo else CHUA_GHI if not thay else THIEU if any(not t["so_dieu"] for t in thay) else DU
        ra.append({"nhom": nhom, "so_hieu": v["so_hieu"], "ten": _ten(v, (ten or {}).get(v["so_hieu"], "")),
                   "so_dieu": dem[v["so_hieu"]], "het_tu": str(v.get("hieu_luc_den") or "")[:10], "thay_the": thay, "bai_bo_boi": bo})
    return sorted(ra, key=lambda r: (NHOM.index(r["nhom"]), -r["so_dieu"], r["so_hieu"]))


def in_bang(bang: list[dict], ngay) -> None:
    print(f"Tính tới {ngay:%d/%m/%Y}: {len(bang)} văn bản hết hiệu lực")
    for nhom in NHOM:
        dong = [r for r in bang if r["nhom"] == nhom]
        if not dong:
            continue
        print(f"\n== {nhom}: {len(dong)} văn bản, {sum(r['so_dieu'] for r in dong):,} điều cũ trong kho ==")
        for r in dong:
            het = "/".join(reversed(r["het_tu"].split("-"))) if r["het_tu"] else "chưa ghi ngày"
            print(f"{r['so_dieu']:>5} điều | {r['so_hieu']} | {r['ten'][:90]} | hết từ {het}")
            if r["bai_bo_boi"]:
                print(f"{'':12}bị bãi bỏ bởi {r['bai_bo_boi']}")
            for t in r["thay_the"]:
                print(f"{'':12}→ {t['so_hieu']}: {t['so_dieu']} điều trong kho" + ("" if t["so_dieu"] else "  ← THIẾU")
                      + ("  (văn bản này cũng đã hết hiệu lực)" if t["cung_da_het"] else ""))


def doc_kho() -> tuple[list[dict], list[dict]]:
    conn = pymysql.connect(**mysql_cfg())
    try:
        with conn.cursor() as cur:
            cur.execute("START TRANSACTION READ ONLY")
            cur.execute("SELECT so_hieu, loai, trich_yeu, trang_thai, hieu_luc_tu, hieu_luc_den, thay_the_boi FROM vanban")
            vanban = list(cur.fetchall())
            cur.execute("SELECT mapc, ten, vbqppl FROM pddieu")
            return vanban, list(cur.fetchall())
    finally:
        conn.rollback()
        conn.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="Rà văn bản hết hiệu lực (chỉ đọc)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    vanban, dieu = doc_kho()
    ngay = hom_nay()
    bang = lap_bang(vanban, dem_dieu(dieu), ngay, ten_tu_dieu(dieu))
    if a.json:
        print(json.dumps({"ngay": str(ngay), "van_ban": bang}, ensure_ascii=False, indent=1))
    else:
        in_bang(bang, ngay)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
