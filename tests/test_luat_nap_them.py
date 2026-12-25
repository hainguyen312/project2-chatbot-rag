"""Luật nạp thêm từ Công báo: nguồn gửi mô hình, ngày hết hiệu lực khi nạp, lưu ý giá đất, dấu dữ liệu BM25, danh sách lĩnh vực thiếu. Không cần CSDL."""
import json
from datetime import date

import pytest

import services.agentic_rag as A
from retrieve import lexical_bm25 as B
from services import linh_vuc_thieu as L
from services.lawdata import status, store

NHAN = status.status_notes           # conftest thay hàm này bằng bản rỗng trong mọi test

DAT = {"mapc": "VB:31/2024/QH15:D5", "ten": "Điều 5. Nguyên tắc sử dụng đất", "noidung": "1. Đúng mục đích.", "tendemuc": "Luật Đất đai", "tenchude": store.VB_CHUDE_TEN,
       "vbqppl": "(Điều 5 Luật số 31/2024/QH15 theo văn bản hợp nhất số 44/VBHN-VPQH, có hiệu lực thi hành kể từ ngày 01/08/2024)", "score": 0.9, "source": "phapdien"}


# ── Nguồn gửi mô hình ──
def test_dieu_cong_bao_co_nguon_va_khong_co_ma_phap_dien(articles):
    it = A.hit_to_llm_item(DAT)
    assert it["nguon"] == "Công báo" and it["ma_phap_dien"] == "" and it["ten"] == "Nguyên tắc sử dụng đất"
    assert "nguon" not in A.hit_to_llm_item({**articles["M_KETHON"], "score": 1})


def test_dan_chieu_tu_dieu_cong_bao_khong_goi_la_ma_phap_dien():
    nguon = {"ten_nguon": DAT["ten"]}
    assert A.hit_to_llm_item({**DAT, "dan_chieu_tu": DAT["mapc"], "khoan": ["2"], **nguon})["duoc_dan_chieu_tu"] == "Điều 5 văn bản 31/2024/QH15 (dẫn chiếu khoản 2)"
    assert A.hit_to_llm_item({**DAT, "ngoai_le_cua": DAT["mapc"], **nguon})["ngoai_le_cua"].startswith("Điều 5 văn bản 31/2024/QH15 (Nguyên tắc sử dụng đất)")


def test_loi_dan_khong_goi_moi_dieu_la_phap_dien():
    p = A.agent_system_prompt(situation_mode=False)
    assert "KHÔNG ghi là Pháp Điển" in p and "công cụ Pháp Điển" not in p and "Pháp Điển là nguồn chính" not in p
    assert "Công báo" in json.dumps(A.RAG_AGENT_TOOLS, ensure_ascii=False)


def test_loi_dan_ra_soat_chi_doi_khi_co_dieu_cong_bao():
    import services.doc_review as R

    p = lambda it: [{"dieu_luat_ung_vien": [it]}]  # noqa: E731
    assert R._loi_dan_doi_chieu(p({"ma": "N1"})) == R._loi_dan_doi_chieu(p({"nguon": "web"})) == R._VERIFY_SYSTEM
    assert "không gọi là Pháp Điển" in R._loi_dan_doi_chieu(p(A.hit_to_llm_item(DAT)))


# ── Ngày hết hiệu lực ghi ngay khi nạp ──
class Cur:
    def __init__(self, nhat): self.nhat = nhat
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def execute(self, sql, args=None): self.nhat.append((sql, args))
    def fetchone(self): return None


class Conn:
    def __init__(self): self.nhat = []
    def cursor(self): return Cur(self.nhat)
    def commit(self): pass
    def rollback(self): pass
    def close(self): pass


def nap(monkeypatch, so, ten):
    c = Conn()
    monkeypatch.setattr(store, "connect", lambda: c)
    doc = {"so_hieu": "44/VBHN-VPQH", "goc_so_hieu": so, "is_vbhn": True, "loai": "Luật", "trich_yeu": ten, "hieu_luc_tu": "2024-08-01", "relations": [],
           "articles": [{"so": "1", "ten": "Phạm vi", "noidung": "x"}]}
    store.publish_document({"_id": "i", "doc": doc, "diff": {"items": [{"so": "1", "action": "new", "mapc": store.vb_mapc(so, "1")}]}, "source": {"nguon": "congbao"}})
    ra = {}
    for sql, args in c.nhat:
        if sql.startswith("INSERT INTO vanban (") and args[0] == so:
            ra.update(zip(sql.split("(")[1].split(")")[0].split(", "), args))
    return ra


@pytest.mark.parametrize("so, ten, thay", [("31/2024/QH15", "Đất đai", "47/2026/QH16"), ("27/2023/QH15", "Nhà ở", "56/2026/QH16")])
def test_nap_dat_dai_nha_o_ghi_ngay_het_hieu_luc(monkeypatch, so, ten, thay):
    r = nap(monkeypatch, so, ten)
    assert (r["hieu_luc_den"], r["thay_the_boi"], r["nguon"]) == ("2027-07-01", thay, "xac_minh") and "trang_thai" not in r


def test_nap_luat_khac_khong_co_ngay_het(monkeypatch):
    r = nap(monkeypatch, "68/2020/QH14", "Cư trú")
    assert r["trich_yeu"] == "Cư trú" and "hieu_luc_den" not in r and "thay_the_boi" not in r


# ── Nhãn và lưu ý giá đất theo ngày ──
def ghi_chu(monkeypatch, so, ngay):
    dong = {"so_hieu": so, "trang_thai": "con_hieu_luc", "hieu_luc_tu": None, "hieu_luc_den": date(2027, 7, 1), "thay_the_boi": store.so_da_duyet()[so]["thay_the_boi"], "nguon": "xac_minh"}

    class C(Cur):
        def execute(self, sql, args=None): self.kq = [dong] if "FROM vanban " in sql else []
        def fetchall(self): return self.kq
    c = Conn()
    c.cursor = lambda: C([])
    monkeypatch.setattr(status, "connect", lambda: c)
    monkeypatch.setattr(status, "hom_nay", lambda: ngay)
    return NHAN([{"mapc": f"VB:{so}:D1", "vbqppl": f"(Điều 1 Luật số {so}, có hiệu lực thi hành kể từ ngày 01/08/2024)"}])[f"VB:{so}:D1"]


@pytest.mark.parametrize("ngay, het, gia_dat", [(date(2026, 12, 25), False, True), (date(2027, 6, 30), False, True), (date(2027, 7, 1), True, True), (date(2027, 12, 31), True, True),
                                                (date(2028, 1, 1), True, False)])
def test_dat_dai_co_luu_y_gia_dat_den_het_2027(monkeypatch, ngay, het, gia_dat):
    n = ghi_chu(monkeypatch, "31/2024/QH15", ngay)
    assert (n["trang_thai"] == "het_hieu_luc") is het and "47/2026/QH16" in n["ghi_chu"]
    assert ("giá đất của Luật 31/2024/QH15 được áp dụng đến hết ngày 31/12/2027" in n["ghi_chu"]) is gia_dat
    assert n["nhan"] == ("Đã hết hiệu lực từ 01/07/2027" if het else "Sẽ hết hiệu lực từ 01/07/2027")


def test_nha_o_khong_co_luu_y_gia_dat(monkeypatch):
    assert "giá đất" not in ghi_chu(monkeypatch, "27/2023/QH15", date(2026, 12, 25))["ghi_chu"]


# ── BM25: tệp lưu ghi dấu dữ liệu ──
@pytest.fixture
def kho(monkeypatch, tmp_path):
    pytest.importorskip("bm25s")
    st = {"dau": "2-10", "rows": [{"mapc": "A", "ten": "Đăng ký thường trú", "noidung": "nơi cư trú"}, {"mapc": "B", "ten": "Kết hôn", "noidung": "điều kiện kết hôn"}], "doc": 0}

    def rows():
        st["doc"] += 1
        return list(st["rows"]), st["dau"]
    monkeypatch.setattr(B, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(B, "_mysql_rows", rows)
    monkeypatch.setattr(B, "dau_du_lieu", lambda: st["dau"])
    B.BM25Index.build()
    return st


def test_khoi_dong_lai_du_lieu_khong_doi_thi_dung_tep_luu(kho):
    assert B.BM25Index.load_or_build().search("kết hôn")[0][0] == "B" and kho["doc"] == 1


def test_khoi_dong_lai_du_lieu_da_doi_thi_dung_lai(kho):
    kho["rows"].append({"mapc": "VB:68/2020/QH14:D27", "ten": "Điều kiện đăng ký tạm trú", "noidung": "tạm trú"})
    kho["dau"] = "3-11"
    assert B.BM25Index.load_or_build().search("tạm trú")[0][0] == "VB:68/2020/QH14:D27" and kho["doc"] == 2
    B.BM25Index.load_or_build()
    assert kho["doc"] == 2                                  # lần sau dùng lại tệp vừa dựng


def test_tep_luu_kieu_cu_khong_co_dau_thi_dung_lai(kho):
    (B.CACHE_DIR / "meta.json").write_text(json.dumps(B._meta()), encoding="utf-8")
    B.BM25Index.load_or_build()
    assert kho["doc"] == 2


def test_khong_doc_duoc_mysql_thi_van_dung_tep_luu(kho, monkeypatch):
    monkeypatch.setattr(B, "dau_du_lieu", lambda: None)
    assert B.BM25Index.load_or_build().mapcs and kho["doc"] == 1


def test_ghi_do_dang_thi_lan_sau_dung_lai(kho, monkeypatch):
    import bm25s

    monkeypatch.setattr(bm25s.BM25, "save", lambda *a, **k: (_ for _ in ()).throw(OSError("hết chỗ")))
    with pytest.raises(OSError):
        B.BM25Index.build()
    assert not (B.CACHE_DIR / "meta.json").exists()


# ── Lĩnh vực thiếu ──
def test_luat_da_nap_thi_roi_danh_sach():
    bay = ["Cư trú", "Trí tuệ nhân tạo", "Quản lý thuế", "Trật tự, an toàn giao thông đường bộ", "Bảo hiểm xã hội", "Nhà ở", "Đất đai"]
    bo = L.linh_vuc_da_co(bay)
    assert bo == {"Giao thông đường bộ", "Bảo hiểm xã hội", "Nhà ở", "Đất đai"}
    chu = L.he_thong(bo)
    assert " 1 Đất đai" not in chu and " 3 Kinh doanh bất động sản" in chu       # số thứ tự các lĩnh vực còn lại giữ nguyên
    assert L.tach("thu hồi đất\n1", bo).linh_vuc is None and L.tach("x\n3", bo).linh_vuc == "Kinh doanh bất động sản"
    assert L.linh_vuc_da_co(["Kinh doanh bất động sản", "Đường bộ", "Đầu"]) == {"Kinh doanh bất động sản"}


def test_doc_luat_da_nap_bo_luat_het_hieu_luc_va_nho_lai(monkeypatch):
    dem = []

    class C(Cur):
        def execute(self, sql, args=None): dem.append(sql)
        def fetchall(self):
            return [{"loai": "Luật", "trich_yeu": "Nhà ở", "trang_thai": "con_hieu_luc", "hieu_luc_tu": None, "hieu_luc_den": None},
                    {"loai": "Luật", "trich_yeu": "Đất đai", "trang_thai": "con_hieu_luc", "hieu_luc_tu": None, "hieu_luc_den": date(2020, 1, 1)}]
    c = Conn()
    c.cursor = lambda: C([])
    monkeypatch.setattr(store, "connect", lambda: c)
    monkeypatch.setattr(L, "_nho", (float("-inf"), frozenset()))
    assert L.da_co() == {"Nhà ở"} == L.da_co() and len(dem) == 1


def test_loi_mysql_thi_giu_du_danh_sach(monkeypatch):
    monkeypatch.setattr(store, "connect", lambda: (_ for _ in ()).throw(OSError("x")))
    monkeypatch.setattr(L, "_nho", (float("-inf"), frozenset()))
    assert L.da_co() == frozenset() and all(f" {t}" in L.he_thong() for t in L.TEN)
