"""Lệnh gắn nhãn cho 661 văn bản nhóm A và 01/2021/NĐ-CP: chỉ ghi nhãn văn bản, sao lưu trước, chạy lại không đổi gì, gỡ và trả lại được."""
import datetime
import json
import re

import pytest

import services.lawdata.staging as St
from retrieve import legal_graph as LG
from scripts import gan_nhan_van_ban as G
from services.lawdata import store
from services.semantic_cache import semantic_cache

SO = json.loads(store.SO_DA_DUYET.read_text(encoding="utf-8"))["van_ban"]
COT = ("so_hieu", "loai", "trich_yeu", "co_quan", "trang_thai", "hieu_luc_tu", "hieu_luc_den", "thay_the_boi", "nguon", "nguon_url", "cap_nhat_luc")
CO_SAN = dict(dict.fromkeys(COT), so_hieu="26/2014/NĐ-CP", loai="Nghị định", trich_yeu="tên cũ", trang_thai="con_hieu_luc", thay_the_boi="9/2099/NĐ-CP", nguon="congbao",
              cap_nhat_luc=datetime.datetime(2026, 1, 2, 3, 4, 5))


class MySQL:
    """Bảng vanban trong bộ nhớ; câu lệnh nào không thuộc bảng này mà ghi thì hỏng test."""

    def __init__(self):
        self.vb, self.log = {"26/2014/NĐ-CP": dict(CO_SAN), "15/2018/NĐ-CP": dict(CO_SAN, so_hieu="15/2018/NĐ-CP")}, []

    def cursor(self):
        return self

    __enter__ = lambda s: s  # noqa: E731
    __exit__ = lambda s, *a: False  # noqa: E731

    def execute(self, sql, args=()):
        self.log.append(sql)
        self.ra = []
        if sql.startswith("SELECT * FROM vanban WHERE"):
            self.ra = [dict(self.vb[s]) for s in args if s in self.vb]
        elif sql.startswith("DELETE FROM vanban WHERE so_hieu=%s"):
            self.vb.pop(args[0], None)
        elif sql.startswith("INSERT INTO vanban ("):
            moi = dict(zip(re.search(r"\((.*?)\)", sql).group(1).split(", "), args))
            for c in ("hieu_luc_den", "hieu_luc_tu"):
                if isinstance(moi.get(c), str):
                    moi[c] = datetime.date.fromisoformat(moi[c])
            if isinstance(moi["cap_nhat_luc"], str):
                moi["cap_nhat_luc"] = datetime.datetime.fromisoformat(moi["cap_nhat_luc"])
            cu = self.vb.get(moi["so_hieu"])
            if cu and "ON DUPLICATE" in sql:
                moi.update({c: cu[c] for c in ("loai", "trich_yeu") if cu[c]})
            self.vb[moi["so_hieu"]] = {**dict.fromkeys(COT), **(cu or {}), **moi}
        else:
            assert sql.startswith("SELECT"), sql

    def executemany(self, sql, ds):
        for a in ds:
            self.execute(sql, a)

    def fetchall(self):
        return self.ra

    commit = rollback = close = lambda self: None  # noqa: E731


class DoThi:
    """Nút VanBan và cạnh THAY_THE, hiểu đúng các câu Cypher của script."""

    def __init__(self):
        self.nut, self.canh, self.hong = {"26/2014/NĐ-CP": {}, "100/2019/NĐ-CP": {}, "moc": {}}, {("moc", "100/2019/NĐ-CP")}, False

    def run(self, _driver, cypher, **p):
        assert "OPTIONAL MATCH" in cypher
        return [{"so": s, "trang_thai": self.nut[s].get("trang_thai"), "hieu_luc_den": self.nut[s].get("hieu_luc_den"),
                 "thay": [a for a, b in self.canh if b == s]} for s in p["sos"] if s in self.nut]

    def batched(self, _driver, cypher, lo):
        if self.hong:
            raise RuntimeError("mất kết nối")
        for r in lo:
            if "DELETE v" in cypher:
                if r in self.nut and not any(r in c for c in self.canh):
                    del self.nut[r]
            elif "DELETE e" in cypher:
                self.canh = {(a, b) for a, b in self.canh if b != r["so"] or a in r["thay"]}
            elif "THAY_THE" in cypher:
                for a in r["thay"]:
                    self.nut.setdefault(a, {})
                    self.canh.add((a, r["so"]))
            else:
                self.nut.setdefault(r["so"], {}).update({k: r[k] for k in ("trang_thai", "hieu_luc_den")})

    def chup(self):
        return {k: {a: b for a, b in v.items() if b} for k, v in self.nut.items()}, set(self.canh)


class Dem:
    so = 3

    def delete_many(self, _):
        n, self.so = self.so, 0
        return type("R", (), {"deleted_count": n})


@pytest.fixture
def kho(monkeypatch, tmp_path):
    db, dt, dem = MySQL(), DoThi(), Dem()
    monkeypatch.setattr(store, "connect", lambda: db)
    monkeypatch.setattr(G, "_noi_do_thi", lambda: None)
    monkeypatch.setattr(LG, "_run", dt.run)
    monkeypatch.setattr(LG, "_batched", dt.batched)
    monkeypatch.setattr(semantic_cache, "_get_col", lambda: dem)
    monkeypatch.setattr(St, "DATA_DIR", tmp_path)
    return db, dt, dem, tmp_path / "sao_luu"


B = "01/2021/NĐ-CP"


def test_only_the_661_rows_of_group_a_and_one_of_group_b_are_approved():
    b2 = [r for r in SO if r["muc"] == "B2"]
    duyet = [r for r in b2 if r["duyet"] is not None]
    tg = [r for r in SO if r["muc"] == "TG"]            # văn bản trung gian: đã duyệt để dò chuỗi, không bao giờ thành dòng vanban
    assert len(tg) == 6 and not {r["so_hieu"] for r in tg} & {r["so_hieu"] for r in G.doc_so()}
    assert duyet == G.doc_so() and len(duyet) == 662
    assert all(r["duyet"] is True and (r["nhom"] == "A") == (r["so_hieu"] != B) and r["duyet_ngay"] == "2026-12-28" and r["nguoi_duyet"] == "chủ dự án, không phải luật sư" for r in duyet + tg)
    assert [sum(r["ket_luan"] == k for r in duyet) for k in ("het_hieu_luc", "con_hieu_luc")] == [622, 40]
    con = [r for r in b2 if r not in duyet]
    assert {n: sum(r["nhom"] == n for r in con) for n in "ABC"} == {"A": 0, "B": 141, "C": 418}
    assert not any("duyet_ngay" in r or "nguoi_duyet" in r for r in con)


@pytest.mark.parametrize("doi, bao", [
    (lambda r: None if r["so_hieu"] == "82/2020/NĐ-CP" else r, "660 dòng nhóm A"),
    (lambda r: None if r["so_hieu"] == B else r, "ngoài nhóm A: không có"),
    (lambda r: {**r, "duyet": True} if r["so_hieu"] == "200/2014/TT-BTC" else r, "01/2021/NĐ-CP, 200/2014/TT-BTC")])
def test_any_other_set_of_rows_stops(tmp_path, doi, bao):
    f = tmp_path / "so.json"
    f.write_text(json.dumps({"van_ban": [x for r in SO if (x := doi(r))]}), encoding="utf-8")
    with pytest.raises(RuntimeError, match=bao):
        G.doc_so(f)


def test_adding_the_new_row_leaves_the_661_alone_and_restore_covers_both(kho, monkeypatch, capsys):
    """Production đã gắn 661 dòng bằng bản trước, rồi chạy lại sau khi duyệt thêm 01/2021."""
    db, dt, _, luu = kho
    vb, nut, du = {k: dict(v) for k, v in db.vb.items()}, dt.chup(), G.doc_so()
    monkeypatch.setattr(G, "doc_so", lambda: [r for r in du if r["so_hieu"] != B])
    G.main(["--apply"])
    mot, nut_mot = {k: dict(v) for k, v in db.vb.items()}, dt.chup()
    dau = next(luu.iterdir())
    dau = dau.rename(luu / f"{G.TIEN_TO}20260101000000.json.gz")
    monkeypatch.setattr(G, "doc_so", lambda: du)
    capsys.readouterr()
    assert G.main(["--apply"]) == 0
    ra = capsys.readouterr().out
    assert "thêm 1, sửa 0, giữ nguyên 661" in ra and f"thêm {B}" in ra and "đổi 1, giữ nguyên 661" in ra and str(dau) in ra
    assert {k: v for k, v in db.vb.items() if k != B} == mot and db.vb[B]["thay_the_boi"] == "168/2025/NĐ-CP"
    assert G.main(["--apply"]) == 0 and "không có gì để đổi" in capsys.readouterr().out
    sau = max(luu.iterdir())
    sau = sau.rename(luu / f"{G.TIEN_TO}20260102000000.json.gz")
    assert G.main(["--tra-lai", str(sau), "--apply"]) == 0 and db.vb == mot and dt.chup() == nut_mot      # chỉ lần gắn thứ hai
    G.main(["--apply"])
    assert G.main(["--tra-lai", str(dau), "--apply"]) == 0 and db.vb == vb and dt.chup() == nut           # cả hai lần


def test_dry_run_writes_nothing(kho, capsys):
    db, dt, dem, luu = kho
    truoc = dt.chup()
    assert G.main([]) == 0
    assert "thêm 661, sửa 1, giữ nguyên 0" in (ra := capsys.readouterr().out) and "CHẠY THỬ" in ra
    assert len(db.vb) == 2 and dt.chup() == truoc and dem.so == 3 and not luu.exists()


def test_apply_labels_only_group_a_then_second_run_changes_nothing(kho, capsys):
    db, dt, dem, luu = kho
    assert G.main(["--apply"]) == 0
    assert len(db.vb) == 663 and db.vb["15/2018/NĐ-CP"] == dict(CO_SAN, so_hieu="15/2018/NĐ-CP") and dem.so == 0
    bo = db.vb["26/2014/NĐ-CP"]                         # chỉ bị bãi bỏ: phải xoá số hiệu thay thế cũ, giữ tên đã có
    assert (bo["trang_thai"], bo["thay_the_boi"], bo["trich_yeu"]) == ("het_hieu_luc", None, "tên cũ")
    assert dt.nut["100/2019/NĐ-CP"]["trang_thai"] == "het_hieu_luc"
    assert {a for a, b in dt.canh if b == "100/2019/NĐ-CP"} == {"168/2024/NĐ-CP", "336/2025/NĐ-CP", "81/2026/NĐ-CP"}
    sau, n, ban = {k: dict(v) for k, v in db.vb.items()}, dt.chup(), list(luu.iterdir())
    capsys.readouterr()
    assert G.main(["--apply"]) == 0
    assert "không có gì để đổi" in capsys.readouterr().out
    assert db.vb == sau and dt.chup() == n and list(luu.iterdir()) == ban


def test_future_date_is_not_linked_yet():
    n = {"trang_thai": "con_hieu_luc", "hieu_luc_den": "2099-01-01", "thay_the_boi": "1/2098/NĐ-CP"}
    assert G.do_thi_can_co(n) == {"trang_thai": "con_hieu_luc", "hieu_luc_den": "2099-01-01", "thay": []}
    assert G.do_thi_can_co({**n, "hieu_luc_den": "2020-01-01"}, {"admin"}) == {"trang_thai": "het_hieu_luc", "hieu_luc_den": "2020-01-01", "thay": ["1/2098/NĐ-CP", "admin"]}


def test_remove_one_then_restore_all(kho, capsys):
    db, dt, _, luu = kho
    vb, nut = {k: dict(v) for k, v in db.vb.items()}, dt.chup()
    G.main(["--apply"])
    ban = next(luu.iterdir())
    assert G.main(["--go", "26/2014/nd-cp", "--apply"]) == 0          # gõ thiếu dấu vẫn nhận
    assert db.vb["26/2014/NĐ-CP"] == vb["26/2014/NĐ-CP"] and len(db.vb) == 663
    assert G.main(["--go", "15/2018/NĐ-CP", "--apply"]) == 1          # không thuộc nhóm A
    assert G.main(["--tra-lai", str(ban)]) == 0 and len(db.vb) == 663  # chạy thử
    assert G.main(["--tra-lai", str(ban), "--apply"]) == 0
    assert db.vb == vb and dt.chup() == nut
    capsys.readouterr()
    assert G.main(["--tra-lai", str(ban), "--apply"]) == 0 and "Không có gì để trả lại" in capsys.readouterr().out


def test_row_edited_by_admin_afterwards_is_kept(kho, capsys):
    db, _, _, luu = kho
    G.main(["--apply"])
    db.vb["100/2019/NĐ-CP"]["trang_thai"] = "con_hieu_luc"
    G.main(["--tra-lai", str(next(luu.iterdir())), "--apply"])
    assert set(db.vb) == {"26/2014/NĐ-CP", "15/2018/NĐ-CP", "100/2019/NĐ-CP"}
    assert "BỎ QUA 1" in capsys.readouterr().out


def test_failures_do_not_write_or_can_be_finished(kho, monkeypatch, capsys):
    db, dt, dem, _ = kho
    monkeypatch.setattr(semantic_cache, "_get_col", lambda: None)
    with pytest.raises(RuntimeError, match="chưa ghi gì"):
        G.main(["--apply"])
    monkeypatch.setattr(semantic_cache, "_get_col", lambda: dem)
    monkeypatch.setattr(G, "sao_luu", lambda *a: (_ for _ in ()).throw(RuntimeError("đĩa đầy")))
    with pytest.raises(RuntimeError, match="đĩa đầy"):
        G.main(["--apply"])
    assert len(db.vb) == 2


def test_graph_failure_is_finished_by_running_again(kho, capsys):
    db, dt, dem, _ = kho
    dt.hong = True
    assert G.main(["--apply"]) == 1 and len(db.vb) == 663 and dem.so == 3
    dt.hong = False
    assert G.main(["--apply"]) == 0 and dem.so == 0 and dt.nut["82/2020/NĐ-CP"]["trang_thai"] == "het_hieu_luc"


def test_old_script_does_not_touch_these_rows():
    from scripts import sua_nhan_hieu_luc as N
    assert not {r["so_hieu"] for r in N.doc_danh_sach(N.DANH_SACH)[0]} & {r["so_hieu"] for r in SO if r["muc"] in ("B2", "TG")}


def test_measured_rules():
    from evaluation.eval_giam_tim_web import cach_a, cach_b, cach_c
    het, thay = {"cu", "bo"}, {"cu": ["moi"], "bo": []}
    assert cach_a(["x", "cu"], het) and not cach_a(["x"] * 5 + ["cu"], het)
    assert cach_b(["cu", "x"], het) and cach_b(["x", "cu", "cu"], het) and not cach_b(["x", "cu"], het) and not cach_b([], het)
    assert not cach_c(["cu", "moi"], het, thay, {"moi"}) and cach_c(["cu", "moi"], het, thay, set()) and cach_c(["cu", "x"], het, thay, {"moi"})
    assert cach_c(["bo", "moi"], het, thay, {"moi"})       # chỉ bị bãi bỏ thì không có bản thay để mà bỏ qua
