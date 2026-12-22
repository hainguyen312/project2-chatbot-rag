"""Bước 7b: tra căn cứ theo phạm vi loại hợp đồng (services/contract_review/scope.py)."""
import json
from pathlib import Path

import pytest

from services.contract_review import contract_types as T
from services.contract_review import scope as S

DN = {"ma": "ben_ban", "loai_chu_the": "doanh_nghiep"}
DN2 = {"ma": "ben_mua", "loai_chu_the": "doanh_nghiep"}
CN = {"ma": "ben_ban", "loai_chu_the": "ca_nhan"}
CN2 = {"ma": "ben_mua", "loai_chu_the": "ca_nhan"}


def hit(dieu, so, score, mapc=None, source="phapdien"):
    return {"mapc": mapc or f"m{dieu}_{so}", "score": score, "source": source,
            "vbqppl": f"(Điều {dieu} Bộ luật số {so}, có hiệu lực thi hành kể từ ngày 01/01/2017)"}


def test_every_scope_file_loads_and_chung_is_not_a_type():
    assert "chung" not in T.codes()
    for loai in T.codes() + ["khac"]:
        vbs, thieu = S.pham_vi(loai)
        assert vbs and all(v.vai_tro in S.VAI_TRO for v in vbs)
        assert any(v.vai_tro == "chung" for v in vbs)                  # mọi loại kèm phần chung của BLDS
    assert {v.vai_tro for v in S.pham_vi("khac")[0]} == {"chung", "dieu_kien"}   # loại khác: chỉ phần chung


def test_commercial_law_needs_two_merchants_for_every_type():
    """Luật Thương mại trong phạm vi chung là văn bản có điều kiện: hai cá nhân → hạ điểm ở mọi loại, kể cả vay/khác."""
    for loai in ("vay", "thue_nha", "khac"):
        out = S.cham_lai([hit(301, "36/2005/QH11", 0.9), hit(400, "91/2015/QH13", 0.5)], loai, [CN, CN2], top_k=2)
        ltm = next(h for h in out if h["mapc"].startswith("m301"))
        assert ltm["pham_vi"] == "dieu_kien_sai" and ltm["ngoai_pham_vi"], loai
    out = S.cham_lai([hit(301, "36/2005/QH11", 0.9)], "khac", [DN, DN2], top_k=1)
    assert out[0]["pham_vi"] == "dieu_kien" and "ngoai_pham_vi" not in out[0]


def test_scope_so_hieu_verified_in_store():
    """Mọi so_hieu trong scopes/*.yaml phải có trong danh sách đã đối chiếu kho Pháp Điển (truy vấn 22/12/2026)."""
    verified = set(json.loads((Path(__file__).parent / "data" / "phapdien_scope_vanban.json").read_text(encoding="utf-8"))
                   ["so_hieu"])
    for loai in T.codes() + ["khac"]:
        for v in S.pham_vi(loai)[0]:
            assert v.so_hieu in verified, (loai, v.so_hieu)


def test_khoang_parsing():
    assert S._khoang(["385-429", 328]) == ((385, 429), (328, 328))
    assert S._khoang([430, 454]) == ((430, 454),)
    assert S._khoang(None) == ()


def test_in_scope_boosted_out_of_scope_marked():
    hits = [hit(301, "36/2005/QH11", 0.9), hit(473, "91/2015/QH13", 0.8), hit(5, "45/2019/QH14", 0.85)]
    out = S.cham_lai(hits, "thue_nha", [CN, CN2], top_k=3)
    assert [h["mapc"] for h in out][0] == "m473_91/2015/QH13"
    ltm = next(h for h in out if h["mapc"].startswith("m301"))
    assert ltm["ngoai_pham_vi"] and ltm["score"] < 0.9
    assert "ngoai_pham_vi" not in out[0]


def test_condition_true_false_unknown():
    h = [hit(301, "36/2005/QH11", 0.8), hit(433, "91/2015/QH13", 0.7)]
    two_dn = S.cham_lai(h, "mua_ban", [DN, DN2], top_k=2)
    two_cn = S.cham_lai(h, "mua_ban", [CN, CN2], top_k=2)
    unknown = S.cham_lai(h, "mua_ban", [DN, {"ma": "ben_mua"}], top_k=2)
    p = lambda out: next(x for x in out if x["mapc"].startswith("m301"))
    assert p(two_dn)["pham_vi"] == "dieu_kien" and p(two_dn)["score"] > 0.8 and "ngoai_pham_vi" not in p(two_dn)
    assert p(two_cn)["pham_vi"] == "dieu_kien_sai" and p(two_cn)["ngoai_pham_vi"] and p(two_cn)["score"] < 0.7
    assert p(unknown)["pham_vi"] == "dieu_kien_chua_ro" and p(unknown)["score"] == 0.8


def test_range_outside_listed_articles_is_out_of_scope():
    hits = [hit(472, "91/2015/QH13", 0.5), hit(10, "91/2015/QH13", 0.5), hit(466, "91/2015/QH13", 0.4)]
    out = S.cham_lai(hits, "vay", [], top_k=3)
    assert {h["mapc"]: h.get("pham_vi") for h in out} == {"m472_91/2015/QH13": "ngoai", "m10_91/2015/QH13": "ngoai",
                                                          "m466_91/2015/QH13": "chinh"}


def test_fallback_when_nothing_in_scope():
    st = S.Stats()
    hits = [hit(10, "59/2020/QH14", 0.9), hit(11, "59/2020/QH14", 0.8)]
    out = S.cham_lai(hits, "vay", [], top_k=1, stats=st)
    assert out == [hits[0]] and "pham_vi" not in out[0]
    assert st.as_dict()["du_phong"] == 1 and st.as_dict()["goi"] == 1


def test_top_k_and_web_kept_and_input_not_mutated():
    web = {"mapc": "web:1", "source": "web", "score": 0.99}
    hits = [hit(472, "91/2015/QH13", 0.5), hit(1, "59/2020/QH14", 0.6), web, hit(474, "91/2015/QH13", 0.4)]
    out = S.cham_lai(hits, "thue_nha", [], top_k=2)
    assert [h["mapc"] for h in out][:2] == ["m472_91/2015/QH13", "m474_91/2015/QH13"] and out[-1]["mapc"] == "web:1"
    assert hits[0]["score"] == 0.5 and "pham_vi" not in hits[0]


def test_strong_out_of_scope_hit_still_wins():
    """Ưu tiên, không lọc cứng: kết quả ngoài phạm vi điểm cao vẫn đứng đầu (gắn ngoai_pham_vi)."""
    out = S.cham_lai([hit(1, "59/2020/QH14", 0.95), hit(472, "91/2015/QH13", 0.5)], "thue_nha", [], top_k=2)
    assert out[0]["mapc"] == "m1_59/2020/QH14" and out[0]["ngoai_pham_vi"]


def test_search_fn_asks_wider_pool():
    seen = []
    fn = S.search_fn(lambda q, top_k: seen.append(top_k) or [hit(472, "91/2015/QH13", 0.5)], "thue_nha", [], top_k=5)
    assert fn("giá thuê")[0]["pham_vi"] == "chinh" and seen == [S.POOL]


def test_thieu_trong_kho_listed():
    names = " ".join(t["ten"] for t in S.pham_vi("thue_nha")[1])
    assert "Luật Nhà ở" in names


def test_bad_yaml_rejected(tmp_path, monkeypatch):
    (tmp_path / "chung.yaml").write_text("van_ban:\n  - {so_hieu: '91/2015/QH13', vai_tro: chinh_phu}\n", encoding="utf-8")
    monkeypatch.setattr(S, "SCOPES_DIR", tmp_path)
    S.pham_vi.cache_clear()
    try:
        with pytest.raises(ValueError):
            S.pham_vi("khac")
    finally:
        monkeypatch.undo()
        S.pham_vi.cache_clear()


# ── trong luồng v2 (cờ DOC_REVIEW_SCOPED_SEARCH) ────────────────────────────────
def _v2(monkeypatch, flag):
    from services import doc_review as dr
    from services.contract_review import drafts, v2
    from tests.conftest import ScriptedChatClient, assistant
    case = Path(__file__).resolve().parents[1] / "evaluation" / "review_cases" / "thue_nha_01_ben_thue"
    text = (case / "hop_dong.txt").read_text(encoding="utf-8")
    monkeypatch.setattr(dr, "WEB_MODE", "off")
    for k in ("DOC_REVIEW_V2", "DOC_REVIEW_PII_MASK"):
        monkeypatch.setenv(k, "1")
    for k in ("DOC_REVIEW_RULES", "DOC_REVIEW_PARTY_RISK"):
        monkeypatch.delenv(k, raising=False)
    (monkeypatch.setenv if flag else lambda k, v: monkeypatch.delenv(k, raising=False))("DOC_REVIEW_SCOPED_SEARCH", "1")
    store = drafts.MemoryDrafts()
    p = v2.prepare(ScriptedChatClient([]), text, store=store, owner="u", source={"type": "text"})
    ben = next(b["nhan"] for b in p["cac_ben"] if b["ma"] == "ben_thue")
    j = lambda o: assistant(json.dumps(o, ensure_ascii=False))
    analysis = j({"loai_van_ban": "Hợp đồng thuê nhà", "tieu_de": "x", "tom_tat": "x", "cac_ben": [], "y_chinh": [],
                  "thieu_sot": [], "rui_ro": [{"dieu_khoan": "Điều 5", "trich_dan": "tăng giá thuê vào bất kỳ thời điểm nào",
                                               "van_de": "đơn phương", "muc_do": "trung_binh", "truy_van": "tăng giá thuê"}]})
    verify = j({"ket_luan": [{"id": 0, "danh_gia": "rui_ro", "muc_do": "trung_binh",
                              "can_cu": [{"ma": "N1", "trich": "Giá thuê do các bên thỏa thuận"}],
                              "giai_thich": "x [1]", "khuyen_nghi": "y"}]})
    calls = []

    def search(q, top_k=None):
        calls.append(top_k)
        return [{"mapc": "mBH", "ten": "Điều 1", "score": 0.9, "source": "phapdien",
                 "vbqppl": "(Điều 1 Luật số 58/2014/QH13, có hiệu lực thi hành kể từ ngày 01/01/2016)", "noidung": "khác"},
                {"mapc": "m473", "ten": "Điều 9.1.LQ.473. Giá thuê", "score": 0.8, "source": "phapdien",
                 "vbqppl": "(Điều 473 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)",
                 "noidung": "Giá thuê do các bên thỏa thuận"}]
    evs = list(v2.analyze_events(dr.review_events, ScriptedChatClient([analysis, verify]), search, store=store,
                                 owner="u", draft_id=p["draft_id"], party=ben))
    return evs[-1], calls


def test_v2_scoped_search_flag_on(monkeypatch):
    res, calls = _v2(monkeypatch, True)
    assert res["type"] == "result" and calls and all(c == S.POOL for c in calls)
    assert res["passages"][0]["mapc"] == "m473"                       # trong phạm vi lên đầu
    assert any(p.get("ngoai_pham_vi") for p in res["passages"])
    tc = res["tra_cuu_pham_vi"]
    assert tc["goi"] == len(calls) and tc["du_phong"] == 0 and any("Luật Nhà ở" in t["ten"] for t in tc["thieu_trong_kho"])


def test_v2_scoped_search_flag_off(monkeypatch):
    res, calls = _v2(monkeypatch, False)
    assert res["type"] == "result" and all(c is None for c in calls) and "tra_cuu_pham_vi" not in res
    assert res["passages"][0]["mapc"] == "mBH" and not any(p.get("ngoai_pham_vi") for p in res["passages"])


def test_matching_counts_out_of_scope_basis():
    from evaluation import review_matching as M
    res = {"loai_hop_dong": {"ma": "thue_nha"}, "cac_ben_v2": [],
           "passages": [{"vbqppl": "(Điều 473 Bộ luật số 91/2015/QH13)"}, {"vbqppl": "(Điều 1 Luật số 58/2014/QH13)"},
                        {"source": "web"}, {"vbqppl": "(Điều 468 Bộ luật số 91/2015/QH13)", "nguon_rule": True}],
           "canh_bao": [{"can_cu": [{"p": 0}, {"p": 1}, {"p": 2}]}, {"nguon": "rule", "can_cu": [{"p": 1}]},
                        {"can_cu": [{"p": 3}]}]}
    assert M.can_cu_pham_vi(res) == {"tong": 2, "ngoai": 1}
