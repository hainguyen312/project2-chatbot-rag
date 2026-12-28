"""
Sửa nhãn hiệu lực trong kho luật đang chạy (việc A, 25/12/2026). MẶC ĐỊNH CHỈ CHẠY THỬ: in số dòng sẽ đổi, không ghi gì.

Lần nạp Pháp Điển 4/12/2026 ghi "hết hiệu lực" cho mọi điều vắng mặt ở bản mới. Script phân loại lại các điều đó:
  dòng tiêu đề (Mục, Tiểu mục) bị lưu thành điều   → bỏ khỏi MySQL, Milvus, đồ thị, BM25 (giữ trong dieu_lichsu)
  điều chỉ đổi mã, vẫn có trong bản mới            → bỏ dòng cũ khỏi mọi đường tìm, mã cũ thành alias sang mã mới
  còn lại                                          → nhãn "vắng mặt, chưa xác minh hiệu lực"
và nạp vào sổ cái văn bản (bảng vanban) những dòng đã được chủ dự án duyệt trong danh sách tra hiệu lực, trừ mục B2.
Chỉ cần gắn nhãn cho văn bản (mục B2, duyệt 28/12/2026) thì dùng scripts/gan_nhan_van_ban.py, đừng dùng script này.

  python -m scripts.sua_nhan_hieu_luc                      chạy thử, chỉ đọc
  python -m scripts.sua_nhan_hieu_luc --apply              sao lưu rồi ghi; in lệnh hoàn tác
  python -m scripts.sua_nhan_hieu_luc --chi-muc <bản lưu>  làm lại riêng phần chỉ mục nếu bước đó lỗi
  python -m scripts.sua_nhan_hieu_luc --undo <bản lưu>     hoàn tác từ bản sao lưu

Bản sao lưu nằm ở $LAWDATA_DIR/sao_luu (volume lawdata). Ghi hoặc hoàn tác xong phải khởi động lại backend để tiến
trình đang chạy nạp chỉ mục BM25 mới. Không gọi mô hình nào: vector cũ được sao lưu nguyên nên hoàn tác không phải nhúng lại.
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from services.lawdata import phapdien, store  # noqa: E402
from services.lawdata.status import NGUON_XAC_MINH, VANG_MAT  # noqa: E402

DANH_SACH = ROOT / "services" / "lawdata" / "hieu_luc_van_ban.json"
LO = 500


def _lo(xs, n=LO):
    xs = list(xs)
    for i in range(0, len(xs), n):
        yield xs[i:i + n]


def _chon(cur, bang: str, cot: str, gia_tri) -> list[dict]:
    out = []
    for lo in _lo(gia_tri):
        cur.execute(f"SELECT * FROM {bang} WHERE {cot} IN ({','.join(['%s'] * len(lo))})", lo)
        out += cur.fetchall()
    return out


def _dem(cur, bang: str, cot: str, gia_tri) -> int:
    n = 0
    for lo in _lo(gia_tri):
        cur.execute(f"SELECT COUNT(*) AS n FROM {bang} WHERE {cot} IN ({','.join(['%s'] * len(lo))})", lo)
        n += cur.fetchone()["n"]
    return n


# ── Kế hoạch (chỉ đọc) ───────────────────────────────────────────────────────
def doc_danh_sach(path: Path) -> tuple[list[dict], Counter]:
    """Dòng được phép nạp: chủ dự án đã duyệt (duyet = true) và kết luận còn/hết hiệu lực rõ ràng, có nguồn."""
    if not path.exists():
        return [], Counter()
    rows = json.loads(path.read_text(encoding="utf-8"))["van_ban"]
    dem = Counter("đã duyệt" if r.get("duyet") is True else "chưa duyệt" for r in rows)
    # Mục TG là văn bản trung gian không có trong kho: chỉ dùng để dò chuỗi thay thế lúc chạy, không thành dòng sổ cái.
    # Mục B2 gắn bằng scripts/gan_nhan_van_ban.py: script này còn bỏ điều, đổi mã, xoá vectơ nên không dùng cho đợt đó
    chon = [r for r in rows if r.get("duyet") is True and r.get("muc") not in ("TG", "B2") and r["ket_luan"] in ("con_hieu_luc", "het_hieu_luc") and r.get("nguon_url")]
    return chon, dem


def ke_hoach(cur, danh_sach: list[dict]) -> dict:
    cur.execute("SELECT mapc FROM dieu_hieuluc WHERE nguon='phapdien' AND hieu_luc_den IS NULL "
                "AND trang_thai IN ('het_hieu_luc', %s)", (VANG_MAT,))
    danh_dau = {r["mapc"] for r in cur.fetchall()}
    cur.execute("SELECT mapc, ten, noidung, vbqppl, demuc_id FROM pddieu")
    rows = cur.fetchall()
    vang = [r for r in rows if r["mapc"] in danh_dau]
    con = [r for r in rows if r["mapc"] not in danh_dau]
    kh = phapdien.phan_loai_vang(vang, con, set())
    kh["mo_coi"] = sorted(danh_dau - {r["mapc"] for r in rows})     # nhãn không còn điều nào mang
    kh["van_ban"] = danh_sach
    kh["tong_dieu"] = len(rows)
    return kh


def ma_bo(kh: dict) -> list[str]:
    return [a["alias"] for a in kh["alias"]] + kh["heading"]


def chuyen(kh: dict) -> list[tuple[str, str]]:
    """Mọi cặp (mã cũ, mã đang dùng): điều đổi mã và dòng tiêu đề có điều thật cùng nội dung."""
    return [(a["alias"], a["mapc"]) for a in kh["alias"]] + list(kh["heading_moi"].items())


def moi_alias(kh: dict) -> dict[str, str]:
    """Mã cũ → mapc đang dùng, gồm cả mã Pháp Điển trong tên điều cũ."""
    return {**{a["ma"]: a["mapc"] for a in kh["alias"] if a.get("ma")}, **dict(chuyen(kh))}


def in_ke_hoach(cur, kh: dict, dem_ds: Counter) -> None:
    bo, doi = ma_bo(kh), [cu for cu, _ in chuyen(kh)]
    mat = [m for m in kh["heading"] if m not in kh["heading_moi"]]
    print(f"Điều trong MySQL (pddieu): {kh['tong_dieu']:,} → {kh['tong_dieu'] - len(bo):,}")
    print(f"  bỏ dòng tiêu đề: {len(kh['heading']):,} (trong đó {len(kh['heading_moi']):,} trỏ được sang điều thật cùng nội dung)")
    print(f"  bỏ điều đổi mã, thay bằng alias: {len(kh['alias']):,}")
    print(f"  đổi nhãn sang vắng mặt, chưa xác minh: {len(kh['missing']):,}")
    print("Dòng của bảng khác:")
    print(f"  dieu_hieuluc: xoá {len(bo) + len(kh['mo_coi']):,}, sửa {len(kh['missing']):,}")
    print(f"  dieu_lichsu: thêm {len(bo):,}; mapc_alias: thêm {len(moi_alias(kh)):,}")
    for bang in ("pdfile", "pdtable"):
        print(f"  {bang}: chuyển sang mã đang dùng, bỏ dòng trùng {_dem(cur, bang, 'dieu_id', doi):,}; "
              f"xoá {_dem(cur, bang, 'dieu_id', mat):,}")
    lq = {r["id"]: r for cot in ("dieu_id1_id", "dieu_id2_id") for r in _chon(cur, "pdmuclienquan", cot, bo)}
    td = set(mat)
    xoa = sum(r["dieu_id1_id"] in td or r["dieu_id2_id"] in td for r in lq.values())
    print(f"  pdmuclienquan: chuyển sang mã đang dùng, bỏ dòng trùng {len(lq) - xoa:,}; xoá {xoa:,}")
    print(f"Danh sách tra hiệu lực: {dict(dem_ds) or 'không có tệp'}; sẽ nạp vào vanban: {len(kh['van_ban']):,}")
    print(f"Chỉ mục: xoá {len(bo):,} mã khỏi Milvus và Neo4j, dựng lại BM25, xoá bộ nhớ đệm câu trả lời.")


# ── Sao lưu ──────────────────────────────────────────────────────────────────
def _canh(driver, mapcs) -> list[dict]:
    from retrieve.legal_graph import _run

    out = []
    for lo in _lo(mapcs):
        out += _run(driver, """UNWIND $lo AS m MATCH (a:Dieu)-[e:THAM_CHIEU|LIEN_QUAN]->(b:Dieu {mapc: m})
                               RETURN a.mapc AS src, b.mapc AS tgt, type(e) AS loai, properties(e) AS tt""", lo=lo)
        out += _run(driver, """UNWIND $lo AS m MATCH (a:Dieu {mapc: m})-[e:THAM_CHIEU|LIEN_QUAN]->(b:Dieu)
                               RETURN a.mapc AS src, b.mapc AS tgt, type(e) AS loai, properties(e) AS tt""", lo=lo)
    return list({(c["src"], c["tgt"], c["loai"]): c for c in out}.values())


def _vector(collection, mapcs) -> list[dict]:
    out = []
    for lo in _lo(mapcs, 200):
        out += [{"id": int(r["id"]), "metadata": r["metadata"], "embedding": [float(x) for x in r["embedding"]]}
                for r in collection.query(f'metadata["mapc"] in {json.dumps(lo)}', output_fields=["id", "metadata", "embedding"],
                                          limit=16_000)]
    return out


def sao_luu(cur, driver, collection, kh: dict, thu_muc: Path) -> Path:
    bo = ma_bo(kh)
    dich = sorted({moi for _, moi in chuyen(kh)})
    lq = {r["id"]: r for cot in ("dieu_id1_id", "dieu_id2_id") for r in _chon(cur, "pdmuclienquan", cot, bo)}
    aliases = list(moi_alias(kh))
    alias_cu = {r["alias"]: r for r in _chon(cur, "mapc_alias", "alias", aliases) + _chon(cur, "mapc_alias", "mapc", bo)}
    goi = {
        "ma": "nhan-" + datetime.now().strftime("%Y%m%d%H%M%S"),
        "ke_hoach": {k: kh[k] for k in ("alias", "heading", "heading_moi", "missing", "mo_coi", "van_ban")},
        "mysql": {
            "pddieu": _chon(cur, "pddieu", "mapc", bo),
            "dieu_hieuluc": _chon(cur, "dieu_hieuluc", "mapc", bo + kh["missing"] + kh["mo_coi"]),
            "pdfile": _chon(cur, "pdfile", "dieu_id", bo), "pdtable": _chon(cur, "pdtable", "dieu_id", bo),
            "pdmuclienquan": list(lq.values()), "mapc_alias": list(alias_cu.values()),
            "vanban": _chon(cur, "vanban", "so_hieu", [v["so_hieu"] for v in kh["van_ban"]]),
        },
        "canh_dieu_bo": _canh(driver, bo),
        "canh_dieu_moi": _canh(driver, dich),
        "vector": _vector(collection, bo),
    }
    if len(goi["mysql"]["pddieu"]) != len(bo):
        raise RuntimeError("Sao lưu thiếu dòng pddieu, dừng, chưa ghi gì")
    thu_muc.mkdir(parents=True, exist_ok=True)
    f = thu_muc / f"{goi['ma']}.json.gz"
    with gzip.open(f, "wt", encoding="utf-8") as o:
        json.dump(goi, o, ensure_ascii=False, default=str)
    doc_ban_luu(f)                                      # đọc lại được mới cho ghi
    return f


def doc_ban_luu(f: Path) -> dict:
    with gzip.open(f, "rt", encoding="utf-8") as i:
        return json.load(i)


# ── Ghi MySQL (một giao dịch) ────────────────────────────────────────────────
def ghi_mysql(conn, kh: dict, ma: str) -> None:
    now = datetime.now()
    try:
        with conn.cursor() as cur:
            def bo(m: str, ly_do: str) -> None:
                cur.execute("INSERT INTO dieu_lichsu (mapc, ten, noidung, vbqppl, vbqppl_link, ly_do, staging_id, thay_doi_luc) "
                            "SELECT mapc, ten, noidung, vbqppl, vbqppl_link, %s, %s, %s FROM pddieu WHERE mapc=%s",
                            (ly_do, ma, now, m))
                cur.execute("DELETE FROM dieu_hieuluc WHERE mapc=%s", (m,))
                cur.execute("DELETE FROM pddieu WHERE mapc=%s", (m,))

            for cu, moi in chuyen(kh):
                store.thay_ma(cur, cu, moi)
            for cu, moi in moi_alias(kh).items():
                cur.execute("INSERT INTO mapc_alias (alias, mapc, tao_luc) VALUES (%s,%s,%s) "
                            "ON DUPLICATE KEY UPDATE mapc=VALUES(mapc)", (cu, moi, now))
            for a in kh["alias"]:
                bo(a["alias"], "doi_ma")
            for m in kh["heading"]:
                store.bo_dong_phu(cur, m)
                bo(m, "bo_tieu_de")
            for m in kh["mo_coi"]:
                cur.execute("DELETE FROM dieu_hieuluc WHERE mapc=%s", (m,))
            # Giữ cap_nhat_luc: đó là ngày nạp bản Pháp Điển mà điều này vắng mặt, dùng trong câu nhãn
            for lo in _lo(kh["missing"]):
                cur.execute(f"UPDATE dieu_hieuluc SET trang_thai=%s WHERE mapc IN ({','.join(['%s'] * len(lo))})",
                            [VANG_MAT, *lo])
            for v in kh["van_ban"]:
                store._upsert_vanban(cur, v["so_hieu"], {
                    "loai": v.get("loai"), "trich_yeu": v.get("ten"), "trang_thai": v["ket_luan"],
                    "hieu_luc_den": v.get("het_hieu_luc_tu"), "thay_the_boi": v.get("thay_the_boi"),
                    "nguon": NGUON_XAC_MINH, "nguon_url": v["nguon_url"], "cap_nhat_luc": now})
        conn.commit()
    except Exception:
        conn.rollback()
        raise


# ── Chỉ mục ──────────────────────────────────────────────────────────────────
def xoa_vector(collection, mapcs) -> None:
    for lo in _lo(mapcs):
        collection.delete(f'metadata["mapc"] in {json.dumps(lo)}')
    collection.flush()


def xoa_cache() -> int:
    from services.semantic_cache import semantic_cache

    col = semantic_cache._get_col()
    return col.delete_many({}).deleted_count if col is not None else 0


def dung_bm25() -> int:
    from retrieve.lexical_bm25 import BM25Index

    return len(set(BM25Index.build().mapcs))


def ghi_chi_muc(driver, collection, goi: dict) -> None:
    from retrieve.legal_graph import delete_dieu, move_edges

    kh = goi["ke_hoach"]
    move_edges(driver, chuyen(kh))
    print(f"  Neo4j: bỏ {delete_dieu(driver, ma_bo(kh)):,} điều")
    xoa_vector(collection, ma_bo(kh))
    print("  Milvus: xong")
    print(f"  BM25: {dung_bm25():,} điều")
    print(f"  Bộ nhớ đệm câu trả lời: xoá {xoa_cache()} mục")


# ── Hoàn tác ─────────────────────────────────────────────────────────────────
def _them_lai(cur, bang: str, rows: list[dict]) -> None:
    if rows:
        cot = list(rows[0])
        cur.executemany(f"REPLACE INTO {bang} ({','.join(cot)}) VALUES ({','.join(['%s'] * len(cot))})",
                        [[r[c] for c in cot] for r in rows])


def hoan_tac_mysql(conn, goi: dict) -> None:
    kh, b = goi["ke_hoach"], goi["mysql"]
    try:
        with conn.cursor() as cur:
            co = _dem(cur, "pddieu", "mapc", ma_bo(kh))
            if co:
                raise RuntimeError(f"{co} điều trong bản lưu đang có sẵn trong pddieu: đã hoàn tác rồi, hoặc bản nạp sau đã "
                                   "thêm lại. Dừng, không ghi đè.")
            _them_lai(cur, "pddieu", b["pddieu"])
            for bang in ("pdfile", "pdtable", "pdmuclienquan", "dieu_hieuluc"):
                _them_lai(cur, bang, b[bang])
            for lo in _lo(moi_alias(kh)):
                cur.execute(f"DELETE FROM mapc_alias WHERE alias IN ({','.join(['%s'] * len(lo))})", lo)
            _them_lai(cur, "mapc_alias", b["mapc_alias"])
            for lo in _lo([v["so_hieu"] for v in kh["van_ban"]]):
                cur.execute(f"DELETE FROM vanban WHERE so_hieu IN ({','.join(['%s'] * len(lo))})", lo)
            _them_lai(cur, "vanban", b["vanban"])
            cur.execute("DELETE FROM dieu_lichsu WHERE staging_id=%s", (goi["ma"],))
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def hoan_tac_do_thi(driver, conn, goi: dict) -> None:
    """Dựng lại các điều đã bỏ rồi đưa cạnh của chúng và của điều mang mã mới về đúng như bản lưu."""
    from retrieve.legal_graph import _batched, sync_mapcs

    kh = goi["ke_hoach"]
    dich = sorted({moi for _, moi in chuyen(kh)})
    sync_mapcs(driver, conn, ma_bo(kh))
    _batched(driver, "UNWIND $batch AS m MATCH (:Dieu)-[e:THAM_CHIEU]->(:Dieu {mapc: m}) DELETE e", dich)
    _batched(driver, "UNWIND $batch AS m MATCH (:Dieu {mapc: m})-[e:LIEN_QUAN]-(:Dieu) WITH DISTINCT e DELETE e", dich)
    _batched(driver, "UNWIND $batch AS m MATCH (:Dieu {mapc: m})-[e:THAM_CHIEU]->(:Dieu) DELETE e", ma_bo(kh))
    canh = {(c["src"], c["tgt"], c["loai"]): c for c in goi["canh_dieu_bo"] + goi["canh_dieu_moi"]}.values()
    for loai in ("THAM_CHIEU", "LIEN_QUAN"):
        _batched(driver, f"""UNWIND $batch AS c MATCH (a:Dieu {{mapc: c.src}}), (b:Dieu {{mapc: c.tgt}})
                             MERGE (a)-[e:{loai}]->(b) SET e = c.tt""", [c for c in canh if c["loai"] == loai])


def hoan_tac_vector(collection, goi: dict) -> None:
    xoa_vector(collection, ma_bo(goi["ke_hoach"]))
    for lo in _lo(goi["vector"], 200):
        collection.insert([[r["id"] for r in lo], [r["metadata"] for r in lo], [r["embedding"] for r in lo]])
    collection.flush()


# ── Lệnh ─────────────────────────────────────────────────────────────────────
def _ket_noi_chi_muc():
    from retrieve.build_graph import get_neo4j
    from retrieve.two_stage_search import collection

    if collection is None:
        raise RuntimeError("Không kết nối được Milvus, dừng, chưa ghi gì")
    driver = get_neo4j()
    driver.verify_connectivity()
    return driver, collection


def main() -> int:
    ap = argparse.ArgumentParser(description="Sửa nhãn hiệu lực (mặc định chạy thử)")
    nhom = ap.add_mutually_exclusive_group()
    nhom.add_argument("--apply", action="store_true", help="sao lưu rồi ghi thật")
    nhom.add_argument("--undo", type=Path, metavar="BẢN_LƯU")
    nhom.add_argument("--chi-muc", type=Path, metavar="BẢN_LƯU", help="làm lại phần chỉ mục")
    ap.add_argument("--danh-sach", type=Path, default=DANH_SACH)
    a = ap.parse_args()
    conn = store.connect()
    try:
        if a.undo or a.chi_muc:
            goi = doc_ban_luu(a.undo or a.chi_muc)
            driver, collection = _ket_noi_chi_muc()
            if a.chi_muc:
                ghi_chi_muc(driver, collection, goi)
            else:
                hoan_tac_mysql(conn, goi)
                print("Đã hoàn tác MySQL")
                hoan_tac_do_thi(driver, conn, goi)
                hoan_tac_vector(collection, goi)
                print(f"Đã hoàn tác Neo4j, Milvus; BM25 {dung_bm25():,} điều; xoá đệm {xoa_cache()} mục")
            print("Khởi động lại backend để nạp chỉ mục BM25.")
            return 0
        chon, dem = doc_danh_sach(a.danh_sach)
        with conn.cursor() as cur:
            kh = ke_hoach(cur, chon)
            in_ke_hoach(cur, kh, dem)
            if not a.apply:
                print("\nCHẠY THỬ, chưa ghi gì. Thêm --apply để sao lưu và ghi thật.")
                return 0
            driver, collection = _ket_noi_chi_muc()
            from services.lawdata.staging import DATA_DIR

            f = sao_luu(cur, driver, collection, kh, DATA_DIR / "sao_luu")
        print(f"\nĐã sao lưu: {f}\nHoàn tác: python -m scripts.sua_nhan_hieu_luc --undo {f}")
        goi = doc_ban_luu(f)
        conn.rollback()
        ghi_mysql(conn, kh, goi["ma"])
        print("Đã ghi MySQL")
        try:
            ghi_chi_muc(driver, collection, goi)
        except Exception as e:
            print(f"MySQL đã ghi nhưng chỉ mục lỗi: {e}\nLàm lại: python -m scripts.sua_nhan_hieu_luc --chi-muc {f}")
            return 1
        print("Xong. Khởi động lại backend để nạp chỉ mục BM25.")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
