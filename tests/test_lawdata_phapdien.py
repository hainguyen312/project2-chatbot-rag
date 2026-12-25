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


@pytest.mark.xfail(strict=True, reason="lỗi đã biết: nguồn ghi dạng <a href=…>Điều 5</a> thì không đọc được số điều, nên điều VB: và điều Pháp Điển cùng tồn tại")
def test_source_written_as_a_link_is_matched(nap):
    lists, _ = nap([VB], [{**MOI, "vbqppl": "(<a href='http://vbpl.vn/x'>Điều 5</a> Luật số 31/2024/QH15, có hiệu lực)"}])
    assert lists["alias"]


@pytest.mark.xfail(strict=True, reason="lỗi đã biết: điều từng vắng mặt rồi có lại ở bản sau vẫn mang nhãn hết hiệu lực")
def test_article_that_comes_back_is_no_longer_marked_expired(nap):
    _, log = nap([CU], [CU])
    assert any("dieu_hieuluc" in s for s, _ in log)


@pytest.mark.xfail(strict=True, reason="lỗi đã biết: đề mục đổi số thì điều đổi mã; điều cũ bị ghi hết hiệu lực dù văn bản vẫn còn")
def test_article_that_only_changed_code_is_not_marked_expired(nap):
    lists, _ = nap([CU], [{**CU, "mapc": "099"}])
    assert lists["missing"] == []
