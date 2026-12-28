"""Văn bản cũ bị tách cho nhiều văn bản, bản thay cũng đã cũ, và văn bản chỉ bị bãi bỏ. Dùng chính sổ trong repo với dòng thử được coi là đã duyệt."""
import datetime
import json

import pytest

from scripts import ra_luat_het_hieu_luc as R
from services import agentic_rag as A
from services.lawdata import status, store
from tests.test_hieu_luc_vang_mat import so_cai  # noqa: F401  (fixture)

SO = json.loads(store.SO_DA_DUYET.read_text(encoding="utf-8"))["van_ban"]
DONG = {r["so_hieu"]: r for r in SO}
CHI_BO = "15/2013/TT-BYT"                   # bị 155/2018/NĐ-CP bãi bỏ, không có bản thay


@pytest.fixture
def duyet(monkeypatch):
    """Coi các dòng này là đã duyệt, không ghi vào sổ thật."""
    def dat(*so, them=()):
        dong = {**{s: {**DONG[s], "duyet": True} for s in so}, **{r["so_hieu"]: r for r in them}}
        for mod in (status, store):
            monkeypatch.setattr(mod, "so_da_duyet", lambda: dong)
        return dong
    return dat


def _tra(so_cai, so, thay=None):
    """Kết quả tra một điều của văn bản `so`, sổ cái MySQL ghi đúng như dòng trong sổ (hoặc `thay`)."""
    r = DONG[so]
    return so_cai([], [{"so_hieu": so, "trang_thai": "het_hieu_luc", "hieu_luc_tu": None, "hieu_luc_den": datetime.date.fromisoformat(r["het_hieu_luc_tu"]),
                        "thay_the_boi": thay or r["thay_the_boi"], "nguon": "xac_minh"}])


@pytest.fixture
def tra(so_cai, monkeypatch):  # noqa: F811
    from tests import test_hieu_luc_vang_mat as T

    def f(so, thay=None):
        monkeypatch.setitem(T.HIT, "vbqppl", f"(Điều 5 {DONG[so]['loai']} số {so} Tên văn bản, có hiệu lực thi hành kể từ ngày 01/01/2015)")
        return _tra(so_cai, so, thay)
    return f


@pytest.mark.parametrize("so, thay", [
    ("100/2019/NĐ-CP", "168/2024/NĐ-CP, 336/2025/NĐ-CP, 81/2026/NĐ-CP"),       # đường bộ trước, đường sắt sau
    ("144/2021/NĐ-CP", "282/2025/NĐ-CP, 106/2025/NĐ-CP"),                       # an ninh, tệ nạn, bạo lực gia đình; phòng cháy
    ("35/2014/TT-BCA", "116/2026/TT-BCA")])                                     # 55/2021 không còn hiệu lực
def test_note_search_and_notice_use_every_law_in_force(duyet, tra, so, thay):
    duyet(so)
    h = tra(so)
    het = A.van_ban_het([h])
    assert het == {so: thay} and f"thay thế bởi {thay}" in h["hieu_luc"]["ghi_chu"]
    assert A.cau_tim_thay_the("mức phạt", het) == "mức phạt " + thay.replace(",", "")
    assert f"{so} (thay thế bởi {thay})" in A.luu_y_luat_cu(het)
    assert "55/2021" not in A.cau_tim_thay_the("cư trú", het) + A.luu_y_luat_cu(het)


def test_every_added_replacement_has_an_official_source():
    for so, them in (("100/2019/NĐ-CP", {"168/2024/NĐ-CP", "336/2025/NĐ-CP"}), ("144/2021/NĐ-CP", {"106/2025/NĐ-CP"}), ("35/2014/TT-BCA", {"116/2026/TT-BCA"})):
        assert {n["so_hieu"] for n in DONG[so]["nguon_them"]} == them
    for r in SO:
        thay = [s.strip() for s in (r["thay_the_boi"] or "").split(",") if s.strip()]
        nguon = {n["so_hieu"] for n in r.get("nguon_them", [])}
        for n in r.get("nguon_them", []):
            assert n["url"].startswith("https://congbao.chinhphu.vn/") and n["ve"].split("/")[0] in n["trich"], (r["so_hieu"], n["so_hieu"])
        if r["muc"] == "B2" and len(thay) > 1:
            assert len(set(thay) - nguon) <= 1, r["so_hieu"]                    # nhiều nhất một số có nguồn ở chính dòng này (nguon_url)
    assert "Chuỗi thay thế: 35/2014/TT-BCA → 55/2021/TT-BCA → 116/2026/TT-BCA" in DONG["35/2014/TT-BCA"]["ghi_chu"]


def test_law_whose_replacement_is_suspended_is_not_marked_expired():
    r = DONG["15/2018/NĐ-CP"]                                                   # 46/2026/NĐ-CP thay nó nhưng đang bị tạm ngưng hiệu lực
    assert (r["ket_luan"], r["het_hieu_luc_tu"], r["thay_the_boi"], r["nhom"]) == ("con_hieu_luc", None, None, "C")
    assert "nghi-quyet-so-15-2026-nq-cp" in r["nguon_url"] and "tiếp tục có hiệu lực" in r["trich"]
    assert not any("46/2026/NĐ-CP" in (x["thay_the_boi"] or "").split(", ") for x in SO)


def test_no_row_points_at_a_law_the_ledger_knows_is_gone():
    het = {r["so_hieu"] for r in SO if r["ket_luan"] == "het_hieu_luc" and r["het_hieu_luc_tu"] <= "2026-12-28"}
    for r in SO:
        assert not {s.strip() for s in (r["thay_the_boi"] or "").split(",")} & het, r["so_hieu"]


def test_ledger_row_naming_the_middle_law_is_followed_to_the_end(duyet, tra):
    # MySQL còn ghi bản trung gian 55/2021; sổ đã duyệt biết nó cũng bị thay
    duyet("35/2014/TT-BCA", them=[{"so_hieu": "55/2021/TT-BCA", "het_hieu_luc_tu": "2026-07-01", "thay_the_boi": "116/2026/TT-BCA"}])
    h = tra("35/2014/TT-BCA", "55/2021/TT-BCA")
    assert h["hieu_luc"]["thay_the_boi"] == "116/2026/TT-BCA"
    assert "thay thế bởi 55/2021/TT-BCA; văn bản đang có hiệu lực hiện nay là 116/2026/TT-BCA" in h["hieu_luc"]["ghi_chu"]


def test_chain_moves_on_the_day_the_next_law_takes_effect(duyet):
    duyet("26/2025/TT-BNNMT", "110/2025/TT-BTC")
    ngay = datetime.date.fromisoformat
    assert status.ban_moi_nhat("26/2025/TT-BNNMT", ngay("2027-01-14")) == "26/2025/TT-BNNMT"
    assert status.ban_moi_nhat("26/2025/TT-BNNMT", ngay("2027-01-15")) == "65/2026/TT-BNNMT"
    assert status.ban_moi_nhat("110/2025/TT-BTC", ngay("2027-02-01")) == ""     # cuối chuỗi chỉ bị bãi bỏ: không còn số nào để tìm
    vong = [{"so_hieu": a, "het_hieu_luc_tu": "2020-01-01", "thay_the_boi": b} for a, b in (("1/2010/NĐ-CP", "2/2011/NĐ-CP"), ("2/2011/NĐ-CP", "1/2010/NĐ-CP"))]
    duyet(them=vong)
    assert status.ban_moi_nhat("1/2010/NĐ-CP")                                  # sổ ghi vòng thì vẫn dừng


def test_repealed_only_is_never_called_replaced(duyet, tra):
    duyet(CHI_BO)
    bo = DONG[CHI_BO]["bai_bo_boi"]
    assert bo == "155/2018/NĐ-CP" and DONG[CHI_BO]["thay_the_boi"] is None
    h = tra(CHI_BO, bo)                                                         # kể cả khi MySQL còn ghi nó là văn bản thay thế
    het, ghi_chu = A.van_ban_het([h]), h["hieu_luc"]["ghi_chu"]
    assert het == {CHI_BO: ""} and f"bị bãi bỏ bởi {bo}, không có văn bản thay thế" in ghi_chu
    luu_y = A.luu_y_luat_cu(het)
    assert f"{CHI_BO} (bị bãi bỏ bởi {bo})" in luu_y and "thay thế bởi" not in luu_y + ghi_chu
    ly_do = A.web_verify_reason("Hỏi", [h], {"vector_search"}, named_in=("Hỏi",))
    assert ly_do == f"{A.EXPIRED_DOC}: {CHI_BO} ({A.NO_REPLACEMENT})"
    lenh = A.web_verify_instruction(ly_do)["content"]
    assert bo not in lenh and "tìm quy định hiện hành theo nội dung câu hỏi" in lenh and "phải nêu số hiệu văn bản thay thế" not in lenh


def test_repealing_number_is_not_used_to_search(duyet):
    duyet(CHI_BO)
    het = {CHI_BO: ""}
    assert A.cau_tim_thay_the("chất lượng thuốc theo Nghị định số 155/2018/NĐ-CP mới nhất", het) == "chất lượng thuốc mới nhất"
    assert A.cau_tim_thay_the("155/2018/NĐ-CP", het) == CHI_BO
    assert A.cau_tim_thay_the("Nghị định 155/2018/NĐ-CP", het, ("155/2018/NĐ-CP quy định gì",)) == "Nghị định 155/2018/NĐ-CP"      # người dùng hỏi về chính nó
    assert A.cau_tim_thay_the("Thông tư 1155/2018/NĐ-CP", het) == "Thông tư 1155/2018/NĐ-CP"


def test_mixed_reason_keeps_both_instructions(duyet):
    duyet(CHI_BO)
    lenh = A.web_verify_instruction(f"{A.EXPIRED_DOC}: 35/2014/TT-BCA (thay thế bởi 116/2026/TT-BCA); {CHI_BO} ({A.NO_REPLACEMENT})")["content"]
    assert "phải nêu số hiệu văn bản thay thế" in lenh and "chỉ bị bãi bỏ" in lenh


def test_unapproved_rows_change_nothing(duyet, tra):
    assert not any(r["duyet"] for r in SO if r["muc"] == "B2" and r["nhom"] != "A" and r["so_hieu"] != "01/2021/NĐ-CP")
    duyet()                                 # sổ không có dòng nào được duyệt
    assert status.bai_bo_boi(CHI_BO) == "" and status.ban_moi_nhat("26/2025/TT-BNNMT", datetime.date(2028, 1, 1)) == "26/2025/TT-BNNMT"
    assert tra(CHI_BO, "155/2018/NĐ-CP")["hieu_luc"]["thay_the_boi"] == "155/2018/NĐ-CP"


def test_approved_middle_laws_move_the_chain_on_their_day():
    """Sổ thật: 112/2008/QĐ-BNN → 58/2025/TT-BNNMT, bản này lại bị 67/2026 thay từ 15/1/2027."""
    thay = store.so_da_duyet()["112/2008/QĐ-BNN"]["thay_the_boi"]
    assert [status.ban_moi_nhat(thay, datetime.date(2027, 1, n)) for n in (14, 15)] == ["58/2025/TT-BNNMT", "67/2026/TT-BNNMT"]


@pytest.mark.parametrize("dieu, co", [("29", True), ("28", False), ("2", False)])
def test_article_note_reaches_model_and_user(so_cai, monkeypatch, dieu, co):  # noqa: F811
    from tests import test_hieu_luc_vang_mat as T
    so, ly = "01/2021/NĐ-CP", "Điều 120 Nghị định 168/2025/NĐ-CP"
    monkeypatch.setitem(T.HIT, "vbqppl", f"(Điều {dieu} Nghị định số {so} Về đăng ký doanh nghiệp ngày 04/01/2021 của Chính phủ, có hiệu lực thi hành kể từ ngày 04/01/2021)")
    h = _tra(so_cai, so)
    hl = h["hieu_luc"]            # _build_passages: chữ hiện ở khung căn cứ pháp lý của người dùng
    assert (ly in A.hit_to_llm_item(h)["tinh_trang_hieu_luc"], ly in T._build_passages()([h])[0]["hieu_luc"]) == (co, co)
    assert "đã hết hiệu lực từ 01/07/2025" in hl["ghi_chu"] and "168/2025/NĐ-CP" in hl["ghi_chu"] and hl["nhan"].startswith("Đã hết hiệu lực từ 01/07/2025")
    assert h["score"] < h["diem_goc"] and A.van_ban_het([h]) == {so: "168/2025/NĐ-CP"}
    assert "hieu_luc" not in so_cai() or ly not in so_cai()["hieu_luc"]["nhan"]        # chưa gắn nhãn thì chưa hiện gì


def test_article_notes_have_a_source():
    for r in SO:
        for dieu, n in (r.get("luu_y_dieu") or {}).items():
            assert r["duyet"] is True and dieu.isdigit() and n["nguon_url"].startswith("https://congbao.chinhphu.vn/") and f"Điều {dieu}" in n["trich"] and r["so_hieu"] in n["trich"] and n["ngay_mo"]
    assert [r["so_hieu"] for r in SO if r.get("luu_y_dieu")] == ["01/2021/NĐ-CP"]


def test_loading_one_replacement_keeps_the_full_list(duyet, monkeypatch):
    from tests import test_luat_nap_them as T
    ghi = []
    monkeypatch.setattr(store, "connect", lambda: T.Conn())
    monkeypatch.setattr(store, "_upsert_vanban", lambda cur, so, f: ghi.append((so, f)))
    duyet("100/2019/NĐ-CP", CHI_BO)
    quan_he = [{"loai": "het_hieu_luc", "so_hieu": s, "xac_nhan": True} for s in ("100/2019/NĐ-CP", CHI_BO, "9/2000/NĐ-CP")]
    doc = {"so_hieu": "81/2026/NĐ-CP", "loai": "Nghị định", "hieu_luc_tu": "2026-05-15", "articles": [], "relations": quan_he}
    store.publish_document({"_id": "i", "doc": doc, "diff": {"items": []}, "source": {}})
    d = dict(ghi)
    assert d["100/2019/NĐ-CP"]["thay_the_boi"] == "168/2024/NĐ-CP, 336/2025/NĐ-CP, 81/2026/NĐ-CP"
    assert d[CHI_BO]["thay_the_boi"] is None and d["9/2000/NĐ-CP"]["thay_the_boi"] == "81/2026/NĐ-CP"


def test_audit_script_has_its_own_group_for_repealed_only(duyet):
    duyet(CHI_BO)
    vb = [{"so_hieu": s, "loai": "Thông tư", "trich_yeu": s, "trang_thai": "het_hieu_luc", "hieu_luc_tu": None, "hieu_luc_den": datetime.date(2019, 1, 1), "thay_the_boi": t}
          for s, t in ((CHI_BO, "155/2018/NĐ-CP"), ("1/2010/TT-BYT", "2/2020/TT-BYT"))]
    b = R.lap_bang(vb, R.Counter(), datetime.date(2026, 12, 28))
    assert [(r["nhom"], r["so_hieu"], r["bai_bo_boi"]) for r in b] == [(R.THIEU, "1/2010/TT-BYT", ""), (R.CHI_BO, CHI_BO, "155/2018/NĐ-CP")] and b[1]["thay_the"] == []
