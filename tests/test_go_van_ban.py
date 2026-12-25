"""Gỡ luật đã nạp: chạy thử không ghi, chặn khi đã sửa điều Pháp điển, chỉ đụng mã "VB:<số hiệu>:", chạy lại được. CSDL giả."""
import pytest

import scripts.go_van_ban as G

SO = "68/2020/QH14"


class Conn:
    def __init__(self, ma=(), da_go=(), ghi_de=(), ban=("06/VBHN-VPQH",)):
        self.kq = {"FROM pddieu WHERE": [{"mapc": m} for m in ma], "AND ly_do=": [{"mapc": m} for m in da_go], "JOIN dieu_hieuluc": [{"mapc": m} for m in ghi_de],
                   "goc_so_hieu=": [{"so_hieu": b} for b in ban]}
        self.ghi, self.xong, self.huy = [], 0, 0

    def cursor(self):
        c = self

        class Cur:
            def __enter__(self): return self
            def __exit__(self, *a): return False

            def execute(self, sql, args=None):
                self.r = next((v for k, v in c.kq.items() if k in sql), []) if sql.startswith("SELECT") else []
                if not sql.startswith("SELECT"):
                    c.ghi.append((sql, args))
            def fetchall(self): return self.r
            def fetchone(self): return {"n": 1}
        return Cur()

    def commit(self): self.xong += 1
    def rollback(self): self.huy += 1
    def close(self): pass


@pytest.fixture
def chay(monkeypatch):
    import scripts.sua_nhan_hieu_luc as N

    def _chay(conn, *args):
        chi_muc = []
        monkeypatch.setattr(G.store, "connect", lambda: conn)
        monkeypatch.setattr(N, "_ket_noi_chi_muc", lambda: (None, None))
        monkeypatch.setattr(G, "ghi_chi_muc", lambda d, c, kh: chi_muc.append(sorted({*kh["ma"], *kh["da_go"]})))
        return G.main(list(args)), chi_muc
    return _chay


MA = [f"VB:{SO}:D1", f"VB:{SO}:D2"]


def test_mac_dinh_chi_chay_thu(chay, capsys):
    c = Conn(MA)
    assert chay(c, SO) == (0, []) and c.ghi == [] and c.xong == 0
    assert "gỡ 2 điều" in (ra := capsys.readouterr().out) and "CHẠY THỬ" in ra


def test_go_that_chi_dung_ma_cua_luat_do(chay):
    c = Conn(MA)
    assert chay(c, SO, "--apply") == (0, [MA]) and c.xong == 1
    dieu = [(s, a) for s, a in c.ghi if "pddieu" in s]
    assert "INSERT INTO dieu_lichsu" in dieu[0][0]                                        # giữ nội dung trước, xoá sau
    assert [a for s, a in dieu if s.startswith("DELETE FROM pddieu")] == [(f"VB:{SO}:D%",)]
    assert all("WHERE" in s for s, _ in c.ghi if s.startswith(("DELETE", "UPDATE")))
    assert "'xac_minh'" in next(s for s, _ in c.ghi if s.startswith("DELETE FROM vanban WHERE"))


def test_da_sua_dieu_phap_dien_thi_dung(chay, capsys):
    c = Conn(MA, ghi_de=["39003000"])
    assert chay(c, SO, "--apply") == (1, []) and c.ghi == [] and "DỪNG" in capsys.readouterr().out


def test_mysql_da_go_ma_chi_muc_loi_thi_chay_lai_duoc(chay):
    c = Conn(da_go=MA)
    assert chay(c, SO, "--apply") == (0, [MA]) and c.ghi == []


@pytest.mark.parametrize("so, ma_thoat", [("Luật Cư trú", 2), ("%", 2), ("68/2020/QH14%", 2), ("06/VBHN-VPQH", 1), ("99/2020/QH14", 1)])
def test_go_nham_so_hieu_thi_khong_lam_gi(chay, so, ma_thoat):
    c = Conn(ban=())
    assert chay(c, so, "--apply") == (ma_thoat, []) and c.ghi == []


def test_mysql_loi_thi_quay_lai_va_khong_dung_chi_muc(chay, monkeypatch):
    c = Conn(MA)
    monkeypatch.setattr(G.store, "bo_dong_phu", lambda cur, m: (_ for _ in ()).throw(RuntimeError("x")))
    with pytest.raises(RuntimeError):
        chay(c, SO, "--apply")
    assert c.xong == 0 and c.huy >= 1
