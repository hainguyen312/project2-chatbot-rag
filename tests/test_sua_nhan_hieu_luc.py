"""Script sửa nhãn hiệu lực (scripts/sua_nhan_hieu_luc.py): mặc định không ghi, chỉ nạp dòng đã duyệt, sao lưu trước khi ghi.
Vòng ghi rồi hoàn tác trên MySQL và Neo4j thật chạy tay với bản sao, xem docs/bao-cao/so-do-retrieval.md."""
import json
import sys

import pytest

from scripts import sua_nhan_hieu_luc as N
from services.lawdata import phapdien, store

VB = "(Điều 1 Luật số 1/2020/QH14, có hiệu lực)"
DIEU = {"mapc": "011", "ten": "Điều 1.1.LQ.31. Chứng nhận tạm trú", "noidung": "Nội dung thật", "vbqppl": VB, "demuc_id": "dm"}
TIEU_DE = {"mapc": "010", "ten": "Mục 1", "noidung": "Nội dung  thật", "vbqppl": "TẠM TRÚ", "demuc_id": "dm"}


def test_heading_points_to_the_article_with_the_same_text():
    kh = phapdien.phan_loai_vang([TIEU_DE], [DIEU], set())
    assert kh["heading"] == ["010"] and kh["heading_moi"] == {"010": "011"}


@pytest.mark.parametrize("dieu", [[], [{**DIEU, "demuc_id": "khac"}], [DIEU, {**DIEU, "mapc": "012"}]])
def test_heading_without_one_clear_match_points_nowhere(dieu):
    assert phapdien.phan_loai_vang([TIEU_DE], dieu, set())["heading_moi"] == {}


def test_empty_heading_does_not_match_an_empty_article():
    assert phapdien.phan_loai_vang([{**TIEU_DE, "noidung": " "}], [{**DIEU, "noidung": ""}], set())["heading_moi"] == {}


def _dong(so, **k):
    return {"so_hieu": so, "ket_luan": "het_hieu_luc", "nguon_url": "https://congbao.chinhphu.vn/x", "duyet": True, **k}


def test_only_approved_rows_with_a_source_are_loaded(tmp_path):
    f = tmp_path / "ds.json"
    f.write_text(json.dumps({"van_ban": [_dong("1"), _dong("2", duyet=None), _dong("3", duyet="có"), _dong("4", nguon_url=None),
                                         _dong("5", ket_luan="chua_xac_minh"), _dong("6", ket_luan="con_hieu_luc")]}), encoding="utf-8")
    chon, dem = N.doc_danh_sach(f)
    assert [r["so_hieu"] for r in chon] == ["1", "6"] and dem == {"đã duyệt": 4, "chưa duyệt": 2}


class Cur:
    def __init__(self, log): self.log, self.cuoi = log, ""
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def execute(self, sql, a=()): self.cuoi = " ".join(sql.split()); self.log.append(self.cuoi)
    def fetchone(self): return {"n": 0}

    def fetchall(self):
        if self.cuoi.startswith("SELECT mapc FROM dieu_hieuluc"):
            return [{"mapc": "010"}]
        return [dict(TIEU_DE), dict(DIEU)] if "FROM pddieu" in self.cuoi else []


class Conn:
    def __init__(self, log): self.log = log
    def cursor(self): return Cur(self.log)
    def commit(self): self.log.append("COMMIT")
    def rollback(self): self.log.append("ROLLBACK")
    def close(self): pass


def _chay(monkeypatch, *args):
    log = []
    monkeypatch.setattr(store, "connect", lambda: Conn(log))
    monkeypatch.setattr(sys, "argv", ["x", "--danh-sach", "khong-co.json", *args])
    return N.main, log


def test_default_run_only_reads(monkeypatch, capsys):
    main, log = _chay(monkeypatch)
    monkeypatch.setattr(N, "_ket_noi_chi_muc", lambda: pytest.fail("chạy thử không được nối chỉ mục"))
    assert main() == 0
    assert log and all(s.startswith("SELECT") for s in log) and "CHẠY THỬ" in capsys.readouterr().out


def test_nothing_is_written_when_the_backup_fails(monkeypatch):
    main, log = _chay(monkeypatch, "--apply")
    monkeypatch.setattr(N, "_ket_noi_chi_muc", lambda: (None, None))
    monkeypatch.setattr(N, "sao_luu", lambda *a: (_ for _ in ()).throw(RuntimeError("đĩa đầy")))
    with pytest.raises(RuntimeError):
        main()
    assert all(s.startswith("SELECT") for s in log)


def test_shipped_list_approves_only_decided_rows():
    ra_sao = lambda r: bool(r["thay_the_boi"] or r.get("bai_bo_boi"))  # noqa: E731
    rows = json.loads(N.DANH_SACH.read_text(encoding="utf-8"))["van_ban"]
    assert len({r["so_hieu"] for r in rows}) == len(rows) > 200
    for r in rows:
        assert r["ket_luan"] in ("het_hieu_luc", "con_hieu_luc", "chua_xac_minh")
        # Mục B2 (rà 28/12/2026) chủ dự án duyệt nhóm A và 01/2021/NĐ-CP; các mục khác duyệt 25/12/2026
        cho = r["ket_luan"] == "chua_xac_minh" or r["muc"] == "B2" and r["nhom"] != "A" and r["so_hieu"] != "01/2021/NĐ-CP"
        assert r["duyet"] is (None if cho else True), r["so_hieu"]
        assert r["ket_luan"] == "chua_xac_minh" or r.get("nguon_thu_cap") or r["nguon_url"].startswith(("https://congbao.chinhphu.vn/", "https://datafiles.chinhphu.vn/", "https://vanban.chinhphu.vn/"))
        assert r["ket_luan"] != "het_hieu_luc" or (r["het_hieu_luc_tu"] <= ("2026-12-28" if r["muc"] == "B2" else "2026-12-25") and ra_sao(r) and r["trich"])
        # Chỉ bị bãi bỏ thì không ghi văn bản thay thế; mỗi dòng của đợt rà 28/12/2026 thuộc một nhóm duyệt
        assert not (r.get("bai_bo_boi") and r["thay_the_boi"]), r["so_hieu"]
        assert r["muc"] not in ("B2", "TG") or r["nhom"] in "ABC" and (r["ket_luan"] != "chua_xac_minh" or r["nhom"] == "C")
        # Còn hiệu lực mà đã có luật thay thế thì phải có ngày hết, và ngược lại
        assert r["ket_luan"] != "con_hieu_luc" or bool(r["het_hieu_luc_tu"]) == ra_sao(r)
        assert len(r["thay_the_boi"] or "") <= 80                   # vanban.thay_the_boi VARCHAR(80)
    assert [r["so_hieu"] for r in rows if r.get("nguon_thu_cap")] == ["27/2023/QH15"]     # chủ dự án duyệt riêng; Công báo chưa đăng Luật 56/2026/QH16
    hinh_su = {r["so_hieu"]: r["het_hieu_luc_tu"] for r in rows if r["so_hieu"] in ("100/2015/QH13", "101/2015/QH13")}
    assert hinh_su == {"100/2015/QH13": "2027-03-01", "101/2015/QH13": "2027-03-01"}
