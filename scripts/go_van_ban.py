"""
Gỡ một luật đã nạp từ Công báo ra khỏi kho. MẶC ĐỊNH CHỈ CHẠY THỬ: in số dòng sẽ xoá, không ghi gì.

  python -m scripts.go_van_ban 68/2020/QH14            chạy thử, chỉ đọc
  python -m scripts.go_van_ban 68/2020/QH14 --apply    gỡ thật

Chỉ xoá điều mang mã "VB:<số hiệu>:D…", tức điều do trang quản trị thêm vào. Điều của Bộ Pháp điển không bị đụng tới; nếu lần nạp đã SỬA nội dung điều
Pháp điển nào thì script dừng và liệt kê, vì xoá không trả lại được nội dung cũ. Nội dung các điều bị gỡ giữ trong bảng dieu_lichsu (ly_do = go_van_ban).
Chạy lại nhiều lần không sao: bước chỉ mục lỗi giữa chừng thì chạy lại đúng lệnh cũ. Muốn nạp lại thì vào trang quản trị duyệt như lần đầu.
Xong phải khởi động lại backend để tiến trình đang chạy nạp chỉ mục BM25 mới. Không gọi mô hình nào.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from services.lawdata import store  # noqa: E402

LY_DO = "go_van_ban"
_SO_HIEU = re.compile(r"\d+(?:/\d{4})?/[0-9A-ZĐa-zđ-]+(?:/[0-9A-ZĐa-zđ-]+)*")


def _n(cur, sql: str, args) -> int:
    cur.execute(sql, args)
    return cur.fetchone()["n"]


def ke_hoach(cur, so: str) -> dict:
    """Những gì sẽ bị xoá (chỉ đọc)."""
    cur.execute("SELECT mapc FROM pddieu WHERE mapc LIKE %s", (f"VB:{so}:D%",))
    ma = [r["mapc"] for r in cur.fetchall()]
    cur.execute("SELECT mapc FROM dieu_lichsu WHERE mapc LIKE %s AND ly_do=%s", (f"VB:{so}:D%", LY_DO))
    da_go = [r["mapc"] for r in cur.fetchall()]
    cur.execute("SELECT so_hieu FROM vanban WHERE goc_so_hieu=%s AND is_vbhn=1", (so,))
    ban = [r["so_hieu"] for r in cur.fetchall()]                   # các bản hợp nhất đã nạp cho luật này
    # Điều Pháp điển bị lần nạp này ghi đè nội dung
    cur.execute("SELECT DISTINCT l.mapc FROM dieu_lichsu l JOIN dieu_hieuluc h ON h.mapc=l.mapc "
                "WHERE h.so_hieu=%s AND l.mapc NOT LIKE 'VB:%%' AND l.ly_do IN ('hop_nhat','cap_nhat')", (so,))
    ghi_de = [r["mapc"] for r in cur.fetchall()]
    ph = ",".join(["%s"] * (len(ban) + 1))
    # Văn bản khác bị đánh dấu hết hiệu lực vì ô quan hệ được tích lúc duyệt (dòng đã đối chiếu nguồn mà ghi số luật gốc là đúng, không tính)
    cur.execute(f"SELECT so_hieu FROM vanban WHERE trang_thai='het_hieu_luc' AND thay_the_boi IN ({ph}) AND NOT (thay_the_boi=%s AND COALESCE(nguon, '')='xac_minh')",
                [so, *ban, so])
    return {"so": so, "ma": ma, "da_go": da_go, "ban": ban, "ghi_de": ghi_de, "danh_dau": [r["so_hieu"] for r in cur.fetchall()],
            "quan_he": _n(cur, f"SELECT COUNT(*) AS n FROM vanban_quanhe WHERE so_hieu IN ({ph})", [so, *ban])}


def ghi_mysql(conn, kh: dict) -> None:
    """Xoá trong một giao dịch, giữ nội dung ở dieu_lichsu."""
    so, now, tien_to = kh["so"], datetime.now(), f"VB:{kh['so']}:D%"
    cac = [so, *kh["ban"]]
    ph = ",".join(["%s"] * len(cac))
    try:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO dieu_lichsu (mapc, ten, noidung, vbqppl, vbqppl_link, ly_do, staging_id, thay_doi_luc) "
                        "SELECT mapc, ten, noidung, vbqppl, vbqppl_link, %s, NULL, %s FROM pddieu WHERE mapc LIKE %s", (LY_DO, now, tien_to))
            for m in kh["ma"]:
                store.bo_dong_phu(cur, m)
            cur.execute("DELETE FROM dieu_hieuluc WHERE mapc LIKE %s", (tien_to,))
            cur.execute("DELETE FROM pddieu WHERE mapc LIKE %s", (tien_to,))
            cur.execute("DELETE FROM pdchuong WHERE mapc LIKE %s", (f"VB:{so}:C%",))
            cur.execute("DELETE FROM pddemuc WHERE id=%s", (f"VB:{so}",))
            cur.execute("DELETE FROM vanban_cautruc WHERE so_hieu=%s", (so,))
            cur.execute(f"DELETE FROM vanban_quanhe WHERE so_hieu IN ({ph})", cac)
            # Dòng đã đối chiếu nguồn (ngày hết hiệu lực, văn bản thay thế) thì giữ: đúng cả khi luật không còn trong kho
            cur.execute(f"DELETE FROM vanban WHERE so_hieu IN ({ph}) AND COALESCE(nguon, '') <> 'xac_minh'", cac)
            cur.execute(f"UPDATE law_staging SET status='rejected', error=%s WHERE status IN ('published','publish_error') AND so_hieu IN ({ph})",
                        [f"Đã gỡ khỏi kho lúc {now:%H:%M %d/%m/%Y}", *cac])
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def ghi_chi_muc(driver, collection, kh: dict) -> None:
    from retrieve.legal_graph import _run, delete_dieu
    from scripts.sua_nhan_hieu_luc import dung_bm25, xoa_cache, xoa_vector

    so, ma = kh["so"], sorted({*kh["ma"], *kh["da_go"]})
    print(f"  Neo4j: bỏ {delete_dieu(driver, ma):,} điều")
    _run(driver, "MATCH (n:Chuong) WHERE n.mapc STARTS WITH $p DETACH DELETE n", p=f"VB:{so}:C")
    _run(driver, "MATCH (n:DeMuc {id: $i}) DETACH DELETE n", i=f"VB:{so}")
    _run(driver, "MATCH (n:VanBan) WHERE n.so_hieu IN $b DETACH DELETE n", b=kh["ban"])
    xoa_vector(collection, ma)
    con = collection.query(f'metadata["mapc"] in {json.dumps(ma[:200])}', output_fields=["id"], limit=1)
    if con:
        raise RuntimeError("Milvus vẫn còn vectơ của luật này, chạy lại lệnh")
    print("  Milvus: xong")
    print(f"  BM25: {dung_bm25():,} điều")
    print(f"  Bộ nhớ đệm câu trả lời: xoá {xoa_cache()} mục")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Gỡ một luật nạp từ Công báo (mặc định chạy thử)")
    ap.add_argument("so_hieu", help="số hiệu luật GỐC, vd. 68/2020/QH14 (không phải số văn bản hợp nhất)")
    ap.add_argument("--apply", action="store_true", help="gỡ thật")
    a = ap.parse_args(argv)
    so = a.so_hieu.strip()
    if not _SO_HIEU.fullmatch(so):
        print("Số hiệu không đúng dạng, ví dụ đúng: 68/2020/QH14")
        return 2
    conn = store.connect()
    try:
        with conn.cursor() as cur:
            kh = ke_hoach(cur, so)
        if not kh["ma"] and not kh["da_go"]:
            print(f"Kho không có điều nào nạp thêm của {so}. Nếu vừa gõ số văn bản hợp nhất thì gõ lại số hiệu luật gốc.")
            return 1
        print(f"Văn bản {so}: gỡ {len(kh['ma']):,} điều" + (f", bản hợp nhất {', '.join(kh['ban'])}" if kh["ban"] else ""))
        print(f"  quan hệ với văn bản khác: xoá {kh['quan_he']:,}")
        if not kh["ma"]:
            print(f"  MySQL đã gỡ từ trước ({len(set(kh['da_go'])):,} điều), chỉ làm lại phần chỉ mục.")
        if kh["ghi_de"]:
            print(f"DỪNG: lần nạp đã sửa nội dung {len(kh['ghi_de'])} điều của Bộ Pháp điển, xoá không trả lại được: {', '.join(kh['ghi_de'][:5])}")
            return 1
        if kh["danh_dau"]:
            print(f"LƯU Ý: khi nạp đã đánh dấu hết hiệu lực các văn bản {', '.join(kh['danh_dau'])}. Script không đổi lại; vào tab Hiệu lực để sửa nếu cần.")
        if not a.apply:
            print("\nCHẠY THỬ, chưa ghi gì. Thêm --apply để gỡ thật.")
            return 0
        from scripts.sua_nhan_hieu_luc import _ket_noi_chi_muc

        driver, collection = _ket_noi_chi_muc()
        conn.rollback()
        if kh["ma"]:
            ghi_mysql(conn, kh)
            print("Đã ghi MySQL")
        try:
            ghi_chi_muc(driver, collection, kh)
        except Exception as e:
            print(f"MySQL đã gỡ nhưng chỉ mục lỗi: {e}\nChạy lại đúng lệnh này để làm nốt.")
            return 1
        print("Xong. Khởi động lại backend để nạp chỉ mục BM25.")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
