"""
Gắn nhãn hiệu lực cho 661 văn bản nhóm A và 01/2021/NĐ-CP của nhóm B, duyệt 28/12/2026. CHỈ ghi nhãn văn bản: bảng vanban và nút VanBan trong đồ thị. Không bỏ điều, không đổi mã,
không đụng tới Milvus hay BM25, không gọi mô hình. MỌI LỆNH MẶC ĐỊNH CHỈ CHẠY THỬ; thêm --apply mới ghi.

  python -m scripts.gan_nhan_van_ban                                 xem số dòng sẽ đổi
  python -m scripts.gan_nhan_van_ban --apply                         sao lưu, ghi, cập nhật đồ thị, xoá bộ nhớ đệm câu trả lời
  python -m scripts.gan_nhan_van_ban --go 82/2020/NĐ-CP --apply      gỡ nhãn một văn bản, trả về như trước khi gắn
  python -m scripts.gan_nhan_van_ban --tra-lai <bản lưu> --apply     trả lại như lúc tạo bản lưu, gồm cả văn bản gắn thêm ở các lần sau

Chạy lại lần hai không đổi gì; đã gắn nhóm A từ trước thì chỉ thêm dòng mới duyệt. Bản lưu ở $LAWDATA_DIR/sao_luu (volume lawdata). Dòng đã bị sửa ở trang quản trị sau khi gắn thì lệnh gỡ và trả lại bỏ qua,
chỉ liệt kê. Backend đọc nhãn thẳng từ MySQL nên không phải khởi động lại.
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from services.lawdata import store  # noqa: E402
from services.lawdata.status import NGUON_XAC_MINH, tinh_trang  # noqa: E402

SO_NHOM_A = 661                         # đúng những dòng chủ dự án đã duyệt; lệch thì dừng
NHOM_B = {"01/2021/NĐ-CP"}
NHAN = ("trang_thai", "hieu_luc_den", "thay_the_boi", "nguon", "nguon_url")
TIEN_TO = "nhan-van-ban-"
LO = 500


def khoa(so: str) -> str:
    """Cột so_hieu của MySQL không phân biệt hoa thường và dấu (Đ với D)."""
    return so.lower().replace("đ", "d")


def doc_so(path: Path | None = None) -> list[dict]:
    rows = json.loads((path or store.SO_DA_DUYET).read_text(encoding="utf-8"))["van_ban"]
    chon = [r for r in rows if r["muc"] == "B2" and r.get("duyet") is True]
    a, khac = [r for r in chon if r["nhom"] == "A"], {r["so_hieu"] for r in chon if r["nhom"] != "A"}
    if len(a) != SO_NHOM_A or khac != NHOM_B or len({khoa(r["so_hieu"]) for r in chon}) != SO_NHOM_A + len(NHOM_B):
        raise RuntimeError(f"Sổ có {len(a)} dòng nhóm A đã duyệt (cần đúng {SO_NHOM_A}), ngoài nhóm A: {', '.join(sorted(khac)) or 'không có'} "
                           f"(cần đúng {', '.join(sorted(NHOM_B))}). Dừng, chưa ghi gì.")
    return chon


def nhan_cua(r: dict) -> dict:
    return {"trang_thai": r["ket_luan"], "hieu_luc_den": r["het_hieu_luc_tu"], "thay_the_boi": r["thay_the_boi"],
            "nguon": NGUON_XAC_MINH, "nguon_url": r["nguon_url"]}


def _chu(v):
    return v.isoformat(*([" "] if isinstance(v, datetime) else [])) if isinstance(v, date) else v


def _nhan(row: dict | None) -> dict | None:
    return {c: _chu(row[c]) for c in NHAN} if row else None


# ── Đọc ──────────────────────────────────────────────────────────────────────
def doc_vanban(cur, sos: list[str]) -> dict[str, dict]:
    ra = {}
    for i in range(0, len(sos), LO):
        lo = sos[i:i + LO]
        cur.execute(f"SELECT * FROM vanban WHERE so_hieu IN ({','.join(['%s'] * len(lo))})", lo)
        ra.update({khoa(r["so_hieu"]): {k: _chu(v) for k, v in r.items()} for r in cur.fetchall()})
    return {so: ra[khoa(so)] for so in sos if khoa(so) in ra}


def doc_quan_he(cur, sos: list[str]) -> dict[str, set[str]]:
    """Cạnh THAY_THE do trang quản trị ghi (bảng vanban_quanhe): không được xoá khi đồng bộ đồ thị."""
    biet, ra = {khoa(s): s for s in sos}, {}
    cur.execute("SELECT so_hieu, doi_tuong FROM vanban_quanhe WHERE loai='thay_the'")
    for r in cur.fetchall():
        if so := biet.get(khoa(r["doi_tuong"])):
            ra.setdefault(so, set()).add(r["so_hieu"])
    return ra


def doc_do_thi(driver, sos: list[str]) -> dict[str, dict]:
    from retrieve.legal_graph import _run

    ra = _run(driver, """UNWIND $sos AS so MATCH (v:VanBan {so_hieu: so}) OPTIONAL MATCH (m:VanBan)-[:THAY_THE]->(v)
                         RETURN so, v.trang_thai AS trang_thai, v.hieu_luc_den AS hieu_luc_den, collect(DISTINCT m.so_hieu) AS thay""", sos=sos)
    return {r["so"]: {"trang_thai": r["trang_thai"], "hieu_luc_den": r["hieu_luc_den"], "thay": sorted(r["thay"])} for r in ra}


def do_thi_can_co(nhan: dict, quan_he: set[str] = frozenset()) -> dict:
    """Trạng thái nút VanBan ứng với nhãn, cùng quy tắc với legal_graph.write_admin_relations: chưa tới ngày hết thì chưa nối bản thay thế."""
    tt = tinh_trang(nhan)
    thay = {s.strip() for s in (nhan["thay_the_boi"] or "").split(",") if s.strip()} if tt != "con_hieu_luc" else set()
    return {"trang_thai": tt, "hieu_luc_den": nhan["hieu_luc_den"], "thay": sorted(thay | set(quan_he))}


# ── Ghi ──────────────────────────────────────────────────────────────────────
def ghi_mysql(conn, rows: list[dict]) -> None:
    now = datetime.now()
    cot = ("so_hieu", "loai", "trich_yeu", *NHAN, "cap_nhat_luc")
    sql = (f"INSERT INTO vanban ({', '.join(cot)}) VALUES ({', '.join(['%s'] * len(cot))}) ON DUPLICATE KEY UPDATE "
           "loai=COALESCE(loai, VALUES(loai)), trich_yeu=COALESCE(trich_yeu, VALUES(trich_yeu)), "
           + ", ".join(f"{c}=VALUES({c})" for c in (*NHAN, "cap_nhat_luc")))
    _giao_dich(conn, lambda cur: cur.executemany(sql, [[r["so_hieu"], r["loai"], r["ten"], *nhan_cua(r).values(), now] for r in rows]))


def tra_mysql(conn, cu: dict[str, dict | None]) -> None:
    def ghi(cur):
        for so, row in cu.items():
            cur.execute("DELETE FROM vanban WHERE so_hieu=%s", (so,))
            if row:
                cur.execute(f"INSERT INTO vanban ({', '.join(row)}) VALUES ({', '.join(['%s'] * len(row))})", list(row.values()))
    _giao_dich(conn, ghi)


def _giao_dich(conn, viec) -> None:
    try:
        with conn.cursor() as cur:
            viec(cur)
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def ghi_do_thi(driver, muon: dict[str, dict]) -> None:
    from retrieve.legal_graph import _batched

    lo = [{"so": so, **v} for so, v in muon.items()]
    _batched(driver, "UNWIND $batch AS r MERGE (v:VanBan {so_hieu: r.so}) SET v.trang_thai = r.trang_thai, v.hieu_luc_den = r.hieu_luc_den", lo)
    _batched(driver, "UNWIND $batch AS r MATCH (m:VanBan)-[e:THAY_THE]->(:VanBan {so_hieu: r.so}) WHERE NOT m.so_hieu IN r.thay DELETE e", lo)
    _batched(driver, """UNWIND $batch AS r MATCH (v:VanBan {so_hieu: r.so}) UNWIND r.thay AS so_moi
                        MERGE (m:VanBan {so_hieu: so_moi}) MERGE (m)-[:THAY_THE]->(v)""", lo)


def bo_nut_thua(driver, sos) -> None:
    """Nút chưa có trước khi gắn nhãn và không còn nối với gì."""
    from retrieve.legal_graph import _batched

    _batched(driver, "UNWIND $batch AS so MATCH (v:VanBan {so_hieu: so}) WHERE NOT (v)--() DELETE v", sorted(sos))


def _noi_dem():
    from services.semantic_cache import semantic_cache

    col = semantic_cache._get_col()
    if col is None:
        raise RuntimeError("Không nối được MongoDB nên sẽ không xoá được bộ nhớ đệm câu trả lời. Dừng, chưa ghi gì.")
    return col


def _noi_do_thi():
    from retrieve.build_graph import get_neo4j

    driver = get_neo4j()
    driver.verify_connectivity()
    return driver


def _thu_muc() -> Path:
    from services.lawdata.staging import DATA_DIR

    return DATA_DIR / "sao_luu"


def sao_luu(rows: list[dict], cu: dict[str, dict], do_thi: dict[str, dict], nut_co: set[str]) -> Path:
    sos = [r["so_hieu"] for r in rows]
    thay = {s.strip() for r in rows for s in (r["thay_the_boi"] or "").split(",") if s.strip()}
    goi = {"loai": "nhan_van_ban", "luc": datetime.now().isoformat(timespec="seconds"),
           "vanban": {so: cu.get(so) for so in sos}, "nhan": {r["so_hieu"]: nhan_cua(r) for r in rows},
           "do_thi": {so: do_thi.get(so) for so in sos}, "nut_chua_co": sorted((thay | set(sos)) - nut_co)}
    thu_muc = _thu_muc()
    thu_muc.mkdir(parents=True, exist_ok=True)
    f = thu_muc / f"{TIEN_TO}{datetime.now():%Y%m%d%H%M%S}.json.gz"
    with gzip.open(f, "xt", encoding="utf-8") as o:
        json.dump(goi, o, ensure_ascii=False)
    if doc_ban_luu(f) != goi:                           # đọc lại được, đủ dòng, mới cho ghi
        raise RuntimeError(f"Bản lưu {f} đọc lại không khớp. Dừng, chưa ghi gì.")
    return f


def doc_ban_luu(f: Path) -> dict:
    with gzip.open(f, "rt", encoding="utf-8") as i:
        goi = json.load(i)
    if goi.get("loai") != "nhan_van_ban":
        raise RuntimeError(f"{f} không phải bản lưu của lệnh gắn nhãn văn bản")
    return goi


def gop_ban_sau(f: Path) -> dict:
    """Bản lưu `f`, thêm những văn bản chỉ có ở các bản lưu sau nó: trả lại bản đầu tiên thì gỡ cả dòng được duyệt và gắn thêm về sau."""
    goi = doc_ban_luu(f)
    for sau in sorted(p for p in f.parent.glob(f"{TIEN_TO}*.json.gz") if p.name > f.name):
        g = doc_ban_luu(sau)
        them = [so for so in g["vanban"] if so not in goi["vanban"]]
        for muc in ("vanban", "nhan", "do_thi"):
            goi[muc].update({so: g[muc][so] for so in them})
        # Chỉ lấy nút của dòng thêm: nút khác đã được bản trước ghi nhận đúng lúc đó
        nut = {s.strip() for so in them for s in (so, *(g["nhan"][so]["thay_the_boi"] or "").split(",")) if s.strip()}
        goi["nut_chua_co"] = sorted({*goi["nut_chua_co"], *(nut & set(g["nut_chua_co"]))})
    return goi


def tim_ban_luu(so: str) -> tuple[str, Path] | None:
    """Bản lưu mới nhất có tình trạng TRƯỚC khi gắn nhãn của `so`, kèm số hiệu đúng như trong sổ."""
    for f in sorted(_thu_muc().glob(f"{TIEN_TO}*.json.gz"), reverse=True):
        goi = doc_ban_luu(f)
        for s in goi["vanban"]:
            if khoa(s) == khoa(so) and _nhan(goi["vanban"][s]) != goi["nhan"][s]:
                return s, f
    return None


# ── Lệnh ─────────────────────────────────────────────────────────────────────
def gan(conn, apply: bool) -> int:
    from scripts.ra_luat_het_hieu_luc import dem_dieu

    rows = doc_so()
    sos = [r["so_hieu"] for r in rows]
    with conn.cursor() as cur:
        cu, quan_he = doc_vanban(cur, sos), doc_quan_he(cur, sos)
        cur.execute("SELECT mapc, ten, vbqppl FROM pddieu")
        dem = dem_dieu(cur.fetchall())
    doi = [r for r in rows if _nhan(cu.get(r["so_hieu"])) != nhan_cua(r)]
    driver = _noi_do_thi()
    muon = {r["so_hieu"]: do_thi_can_co(nhan_cua(r), quan_he.get(r["so_hieu"], set())) for r in rows}
    do_thi = doc_do_thi(driver, sos)
    doi_nut = {so: v for so, v in muon.items() if do_thi.get(so) != v}
    tt = Counter(v["trang_thai"] for v in muon.values())
    print(f"Văn bản đã duyệt: {len(rows)}, gồm {SO_NHOM_A} nhóm A và {', '.join(sorted(NHOM_B))} (hôm nay: {tt['het_hieu_luc']} đã hết hiệu lực, {tt['con_hieu_luc']} chưa tới ngày hết)")
    print(f"  số điều trong kho thuộc các văn bản này: {sum(dem[so] for so in sos):,}; văn bản không còn điều nào trong kho: {sum(not dem[so] for so in sos)}")
    print(f"MySQL, bảng vanban: thêm {sum(r['so_hieu'] not in cu for r in doi)}, sửa {sum(r['so_hieu'] in cu for r in doi)}, giữ nguyên {len(rows) - len(doi)}")
    print(f"Neo4j, nút VanBan: đổi {len(doi_nut)}, giữ nguyên {len(rows) - len(doi_nut)}")
    print("Không đụng tới: điều luật, mã điều, vectơ, chỉ mục từ khoá.")
    if (them := [r["so_hieu"] for r in doi if r["so_hieu"] not in cu]) and len(them) <= 20:
        print(f"  thêm {', '.join(them)}")
    for r in [r for r in doi if r["so_hieu"] in cu][:20]:
        a, b = _nhan(cu[r["so_hieu"]]), nhan_cua(r)
        print(f"  sửa {r['so_hieu']}: " + "; ".join(f"{c} {a[c]} → {b[c]}" for c in NHAN if a[c] != b[c]))
    if not doi and not doi_nut:
        print("\nĐã gắn đủ, không có gì để đổi.")
        return 0
    if not apply:
        print("\nCHẠY THỬ, chưa ghi gì. Thêm --apply để sao lưu và ghi thật.")
        return 0
    dem_cau = _noi_dem()
    if doi:
        thay = {s.strip() for r in rows for s in (r["thay_the_boi"] or "").split(",") if s.strip()}
        f = sao_luu(rows, cu, do_thi, set(doc_do_thi(driver, sorted(thay | set(sos)))))
        dau = min(_thu_muc().glob(f"{TIEN_TO}*.json.gz"))         # bản đầu tiên giữ tình trạng trước mọi lần gắn
        lenh = "python -m scripts.gan_nhan_van_ban --tra-lai"
        print(f"\nĐã sao lưu: {f}")
        if dau != f:
            print(f"Chỉ trả lại lần gắn này: {lenh} {f} --apply")
        print(f"Trả lại toàn bộ như trước lần gắn đầu tiên: {lenh} {dau} --apply")
        conn.rollback()
        ghi_mysql(conn, doi)
        print(f"Đã ghi MySQL: {len(doi)} dòng")
    return _chi_muc(lambda: ghi_do_thi(driver, doi_nut), len(doi_nut), dem_cau)


def _chi_muc(viec, n: int, dem_cau) -> int:
    try:
        viec()
        print(f"  Neo4j: {n} nút")
        print(f"  Bộ nhớ đệm câu trả lời: xoá {dem_cau.delete_many({}).deleted_count} mục")
    except Exception as e:
        print(f"MySQL đã ghi nhưng đồ thị hoặc bộ nhớ đệm lỗi: {e}\nChạy lại đúng lệnh vừa rồi để làm nốt đồ thị, rồi xoá bộ nhớ đệm bằng lệnh trong docs/deploy/GAN-NHAN.md.")
        return 1
    print("Xong.")
    return 0


def tra_lai(conn, goi: dict, sos: list[str], apply: bool) -> int:
    with conn.cursor() as cur:
        nay = doc_vanban(cur, sos)
    cu = {so: goi["vanban"][so] for so in sos}
    bo_qua = [so for so in sos if _nhan(nay.get(so)) not in (goi["nhan"][so], _nhan(cu[so]))]
    lam = [so for so in sos if so not in bo_qua]
    driver = _noi_do_thi()
    do_thi = doc_do_thi(driver, lam)
    doi = {so: cu[so] for so in lam if nay.get(so) != cu[so]}
    doi_nut = [so for so in lam if do_thi.get(so) != goi["do_thi"][so]]
    print(f"MySQL, bảng vanban: xoá {sum(v is None for v in doi.values())} dòng vốn chưa có, trả lại {sum(v is not None for v in doi.values())}, "
          f"giữ nguyên {len(lam) - len(doi)}")
    print(f"Neo4j, nút VanBan: trả lại {len(doi_nut)}")
    if bo_qua:
        print(f"BỎ QUA {len(bo_qua)} văn bản đã bị sửa sau khi gắn nhãn, tự xem ở tab Văn bản: {', '.join(bo_qua)}")
    if not doi and not doi_nut:
        print("\nKhông có gì để trả lại.")
        return 0
    if not apply:
        print("\nCHẠY THỬ, chưa ghi gì. Thêm --apply để trả lại thật.")
        return 0
    dem_cau = _noi_dem()
    conn.rollback()
    tra_mysql(conn, doi)
    print(f"Đã ghi MySQL: {len(doi)} dòng")

    def viec():
        trong = {"trang_thai": None, "hieu_luc_den": None, "thay": []}
        ghi_do_thi(driver, {so: goi["do_thi"][so] or trong for so in doi_nut})
        moi = {s.strip() for so in doi_nut for s in (goi["nhan"][so]["thay_the_boi"] or "").split(",")}
        bo_nut_thua(driver, (moi | set(doi_nut)) & set(goi["nut_chua_co"]))
    return _chi_muc(viec, len(doi_nut), dem_cau)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Gắn nhãn hiệu lực cho văn bản đã duyệt (mặc định chạy thử)")
    nhom = ap.add_mutually_exclusive_group()
    nhom.add_argument("--go", metavar="SỐ_HIỆU", help="gỡ nhãn một văn bản")
    nhom.add_argument("--tra-lai", type=Path, metavar="BẢN_LƯU", help="trả lại như lúc tạo bản lưu này")
    ap.add_argument("--apply", action="store_true", help="ghi thật")
    a = ap.parse_args(argv)
    conn = store.connect()
    try:
        if a.go:
            tim = tim_ban_luu(a.go.strip())
            if not tim:
                print(f"Không có bản lưu nào của lệnh gắn nhãn chứa {a.go}. Kiểm lại số hiệu, ví dụ đúng: 82/2020/NĐ-CP")
                return 1
            print(f"Gỡ nhãn {tim[0]}, theo bản lưu {tim[1].name}")
            return tra_lai(conn, doc_ban_luu(tim[1]), [tim[0]], a.apply)
        if a.tra_lai:
            goi = gop_ban_sau(a.tra_lai)
            return tra_lai(conn, goi, list(goi["vanban"]), a.apply)
        return gan(conn, a.apply)
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
