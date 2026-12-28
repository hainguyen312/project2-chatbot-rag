"""Script rà văn bản hết hiệu lực (scripts/ra_luat_het_hieu_luc.py): chỉ đọc, tính riêng từng văn bản thay thế, nhóm thiếu lên đầu."""
import datetime
import json
import re

import pytest

from scripts import ra_luat_het_hieu_luc as R

NGAY = datetime.date(2026, 12, 28)
CU = datetime.date(2026, 7, 1)


def _vb(so, thay=None, den=CU, tt="het_hieu_luc"):
    return {"so_hieu": so, "loai": "Luật", "trich_yeu": f"Tên {so}", "trang_thai": tt, "hieu_luc_tu": None, "hieu_luc_den": den, "thay_the_boi": thay}


def _dieu(so, n, vb=False):
    return [{"mapc": f"VB:{so}:D{i}" if vb else f"{so}-{i}", "ten": f"Điều {i}. X", "vbqppl": f"(Điều {i} Luật số {so}, có hiệu lực)"} for i in range(1, n + 1)]


VANBAN = [_vb("1/2010/QH12", "1/2025/QH15"), _vb("2/2010/QH12", "2/2025/QH15"), _vb("3/2010/QH12", "3/2025/QH15, 4/2025/QH15, 3/2025/QH15"),
          _vb("4/2010/QH12"), _vb("5/2010/QH12", "5/2025/QH15", den=datetime.date(2027, 3, 1)), _vb("6/2010/QH12", tt="con_hieu_luc", den=None)]
DIEU = [*_dieu("1/2010/QH12", 3), *_dieu("2/2010/QH12", 9), *_dieu("2/2025/QH15", 2, vb=True), *_dieu("3/2010/QH12", 5), *_dieu("3/2025/QH15", 4),
        *_dieu("4/2010/QH12", 7), {"mapc": "td", "ten": "Mục 1", "vbqppl": "(Điều 1 Luật số 1/2010/QH12, có hiệu lực)"}]


class Cur:
    def __init__(self, log): self.log = log
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def execute(self, sql, a=()): self.log.append(sql)
    def fetchall(self): return VANBAN if "FROM vanban" in self.log[-1] else DIEU


@pytest.fixture
def log(monkeypatch):
    log = []

    class Conn:
        def cursor(self): return Cur(log)
        def rollback(self): log.append("ROLLBACK")
        def close(self): log.append("CLOSE")
    monkeypatch.setattr(R.pymysql, "connect", lambda **k: Conn())
    monkeypatch.setattr(R, "hom_nay", lambda: NGAY)
    monkeypatch.setattr(R.sys, "argv", ["x"])
    return log


def test_missing_replacement_first_then_by_old_article_count():
    b = R.lap_bang(VANBAN, R.dem_dieu(DIEU), NGAY)
    assert [(r["nhom"], r["so_hieu"], r["so_dieu"]) for r in b] == [
        (R.THIEU, "3/2010/QH12", 5), (R.THIEU, "1/2010/QH12", 3), (R.CHUA_GHI, "4/2010/QH12", 7), (R.DU, "2/2010/QH12", 9)]
    # Nhiều văn bản thay thế: đếm riêng từng cái, thiếu một cái là đã thiếu; dòng tiêu đề không tính là điều
    assert [(t["so_hieu"], t["so_dieu"]) for t in b[0]["thay_the"]] == [("3/2025/QH15", 4), ("4/2025/QH15", 0)]


def test_law_expiring_later_is_listed_only_from_that_day():
    so = lambda ngay: {r["so_hieu"] for r in R.lap_bang(VANBAN, R.dem_dieu(DIEU), ngay)}
    assert "5/2010/QH12" not in so(datetime.date(2027, 2, 28)) and "5/2010/QH12" in so(datetime.date(2027, 3, 1))


def test_replacement_that_has_itself_expired_is_flagged():
    b = R.lap_bang([_vb("1/2010/QH12", "2/2010/QH12"), _vb("2/2010/QH12", "3/2025/QH15")], R.dem_dieu(DIEU), NGAY)
    assert {r["so_hieu"]: r["thay_the"][0]["cung_da_het"] for r in b} == {"1/2010/QH12": True, "2/2010/QH12": False}


def test_full_name_comes_from_the_article_when_the_ledger_cut_it():
    dieu = [{"mapc": "1", "ten": "Điều 1. X", "vbqppl": "(<a href='x'>Điều 1 Luật số 73/2021/QH14 Phòng, chống ma túy ngày 30/03/2021 của Quốc hội, có hiệu lực thi hành kể từ ngày 01/01/2022</a>)"}]
    v = {**_vb("73/2021/QH14", "120/2025/QH15"), "trich_yeu": "Phòng"}
    assert R.lap_bang([v], R.dem_dieu(dieu), NGAY, R.ten_tu_dieu(dieu))[0]["ten"] == "Luật Phòng, chống ma túy ngày 30/03/2021 của Quốc hội"
    assert R._ten({"loai": "Luật", "trich_yeu": "Luật Cư trú"}, "") == "Luật Cư trú"


def test_script_only_reads(log, capsys, monkeypatch):
    assert R.main() == 0
    assert log[0] == "START TRANSACTION READ ONLY" and log[-2:] == ["ROLLBACK", "CLOSE"]
    assert all(re.match(r"SELECT |START TRANSACTION READ ONLY$|ROLLBACK$|CLOSE$", x) for x in log)
    ra = capsys.readouterr().out
    assert ra.index(R.THIEU) < ra.index(R.CHUA_GHI) < ra.index(R.DU) and "hết từ 01/07/2026" in ra and "4/2025/QH15: 0 điều trong kho  ← THIẾU" in ra
    monkeypatch.setattr(R.sys, "argv", ["x", "--json"])
    R.main()
    assert json.loads(capsys.readouterr().out)["van_ban"][0]["so_hieu"] == "3/2010/QH12"
