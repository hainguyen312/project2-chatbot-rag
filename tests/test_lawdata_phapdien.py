"""Nạp bản Pháp Điển mới (services/lawdata/phapdien.py): điều đã thêm tay (VB:…) chuyển sang mã Pháp Điển. Không cần CSDL."""
import pytest

from services.lawdata import phapdien, store

VB = {"mapc": "VB:31/2024/QH15:D5", "ten": "Điều 5. Nguyên tắc", "noidung": "nội dung", "vbqppl": "(Điều 5 Luật số 31/2024/QH15, có hiệu lực thi hành kể từ ngày 01/08/2024)"}
CU = {"mapc": "010", "ten": "Điều 1.1.LQ.1.", "noidung": "a", "vbqppl": "(Điều 1 Luật số 1/2020/QH14, có hiệu lực)"}


class Cur:
    def __init__(self, rows, log): self.rows, self.log = rows, log
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def execute(self, sql, a=()): self.log.append((" ".join(sql.split()), a))
    def fetchall(self): return [dict(r) for r in self.rows]


class Conn:
    def __init__(self, rows, log): self.rows, self.log = rows, log
    def cursor(self): return Cur(self.rows, self.log)
    def commit(self): self.log.append(("COMMIT", ()))
    def rollback(self): self.log.append(("ROLLBACK", ()))
    def close(self): pass


@pytest.fixture
def nap(monkeypatch):
    def chay(co_san, dieu):
        log = []
        monkeypatch.setattr(store, "connect", lambda: Conn(co_san, log))
        dump = {"dieu": dieu, "chuong": [], "demuc": [], "chude": []}
        lists = phapdien.compute(dump, True)["_lists"]
        phapdien._apply_mysql("x", dump, lists)
        return lists, log
    return chay


MOI = {"mapc": "450010000000000050", "ten": "Điều 45.1.LQ.5. Nguyên tắc", "noidung": "nội dung", "vbqppl": "(Điều 5 Luật số 31/2024/QH15 Đất đai, có hiệu lực thi hành kể từ ngày 01/08/2024)"}


def test_added_article_moves_to_the_phapdien_code(nap):
    lists, log = nap([VB, CU], [MOI, CU])
    assert lists["alias"] == [{"alias": VB["mapc"], "mapc": MOI["mapc"]}] and lists["missing"] == []
    sql = [s for s, a in log if VB["mapc"] in a]
    assert any(s.startswith("DELETE FROM pddieu") for s in sql) and any("INTO mapc_alias" in s for s in sql) and any(s.startswith("UPDATE dieu_hieuluc SET mapc") for s in sql)
    assert log[-1][0] == "COMMIT"


def test_added_article_stays_when_phapdien_does_not_have_it(nap):
    lists, log = nap([VB, CU], [CU])
    assert lists["alias"] == lists["missing"] == [] and not any(VB["mapc"] in a for _, a in log)


def test_source_written_as_a_link_is_matched(nap):
    lists, _ = nap([VB], [{**MOI, "vbqppl": "(<a href='http://vbpl.vn/x'>Điều 5</a> Luật số 31/2024/QH15, có hiệu lực)"}])
    assert lists["alias"]


def test_article_that_comes_back_is_no_longer_marked_expired(nap):
    _, log = nap([CU], [CU])
    assert any("dieu_hieuluc" in s for s, _ in log)


def test_article_that_only_changed_code_is_not_marked_expired(nap):
    lists, _ = nap([CU], [{**CU, "mapc": "099"}])
    assert lists["missing"] == [] and lists["alias"] == [{"alias": "010", "mapc": "099", "ma": "1.1.LQ.1"}]


def test_missing_article_is_marked_unverified_not_expired(nap):
    lists, log = nap([CU], [MOI])
    assert lists["missing"] == ["010"]
    ghi = [s for s, a in log if "010" in a and "dieu_hieuluc" in s]
    assert ghi and all("'vang_mat'" in s and "het_hieu_luc" not in s for s in ghi)


def test_heading_rows_leave_the_store_but_stay_in_history(nap):
    tieu_de = {"mapc": "020", "ten": "Mục 1", "noidung": "x", "vbqppl": "TẠM TRÚ"}
    lists, log = nap([tieu_de, CU], [CU])
    assert lists["heading"] == ["020"] and lists["missing"] == []
    sql = [s for s, a in log if "020" in a]
    assert sql[0].startswith("INSERT INTO dieu_lichsu") and sql[-1].startswith("DELETE FROM pddieu")


def test_renumbered_article_keeps_links_and_old_code(nap):
    _, log = nap([CU], [{**CU, "mapc": "099", "noidung": "a sửa"}])
    vi_tri = {s.split(" WHERE")[0]: i for i, (s, a) in enumerate(log) if "010" in a}
    assert vi_tri["UPDATE pdmuclienquan SET dieu_id1_id=%s"] < vi_tri["DELETE FROM pddieu"]
    assert {a[0] for s, a in log if s.startswith("INSERT INTO mapc_alias")} == {"010", "1.1.LQ.1"}


@pytest.mark.parametrize("vbqppl, pair", [
    ("(Điều 13Nghị định số 05/2012/NĐ-CP, có hiệu lực)", ("13", "05/2012/NĐ-CP")),
    ("(Điều 30 Luật 81/2006/QH11 Cư trú, có hiệu lực)", ("30", "81/2006/QH11")),
    ("(<a href='x#Dieu_34' target='_blank'>Điều 12</a> Thông tư số 09/2016/TT-BQP, có hiệu lực)", ("12", "09/2016/TT-BQP")),
    ("TẠM TRÚ", None),
])
def test_source_pair_reads_irregular_sources(vbqppl, pair):
    assert store.source_pair(vbqppl) == pair
