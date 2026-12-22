"""Bước 8: hiệu lực căn cứ theo ngày ký (services/contract_review/effective.py)."""
from services.contract_review import effective as E

BLDS = {"mapc": "m468", "source": "phapdien",
        "vbqppl": "(Điều 468 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)"}
LUAT_MOI = {"mapc": "mNTD", "source": "phapdien",
            "vbqppl": "(Điều 25 Luật số 19/2023/QH15, có hiệu lực thi hành kể từ ngày 01/07/2024)"}
SUA = {"mapc": "mBH", "source": "phapdien",
       "vbqppl": "(Điều 3 Nghị định số 112/2014/NĐ-CP, có hiệu lực thi hành kể từ ngày 15/01/2015, có nội dung được "
                 "sửa đổi bởi Điều 1 Nghị định số 34/2023/NĐ-CP có hiệu lực thi hành kể từ ngày 31/07/2023)"}
WEB = {"mapc": "", "source": "web", "url": "https://x"}
RULE = {"mapc": "mr", "source": "phapdien", "nguon_rule": True,
        "vbqppl": "(Điều 25 Luật số 19/2023/QH15, có hiệu lực thi hành kể từ ngày 01/07/2024)"}
NO_DB = lambda mapcs, so_hieus: {}


def vp(*ps, dg="vi_pham", **kw):
    return {"dieu_khoan": "Điều 5", "trich_dan": "x", "danh_gia": dg, "muc_do": "cao", "van_de": "v",
            "giai_thich": "g [1]", "khuyen_nghi": "k", "can_cu": [{"p": p, "trich": "t"} for p in ps],
            "tai_lieu": list(ps), **kw}


def res(findings, passages, **kw):
    return {"canh_bao": findings, "can_xem_lai": [], "passages": passages, "warnings": [], **kw}


def test_khoang_reads_vbqppl():
    k = E.khoang(BLDS, {})
    assert k["so_hieu"] == "91/2015/QH13" and k["tu"] == "2017-01-01" and k["den"] is None
    assert E.khoang(WEB, {}) is None


def test_in_force_kept_untouched():
    out = E.apply(res([vp(0)], [BLDS]), "2025-03-01", lookup=NO_DB)
    assert [f["danh_gia"] for f in out["canh_bao"]] == ["vi_pham"] and out["can_xem_lai"] == []
    assert "ghi_chu_hieu_luc" not in out["canh_bao"][0] and "hieu_luc_ngay_ky" not in out["passages"][0]
    assert out["hieu_luc_ngay_ky"]["ha_trai_luat"] == 0 and out["warnings"] == []


def test_signed_before_law_downgrades_violation_and_warns():
    out = E.apply(res([vp(0)], [LUAT_MOI]), "2023-05-10", lookup=NO_DB)
    assert out["canh_bao"] == []
    [x] = out["can_xem_lai"]
    assert "01/07/2024" in x["ly_do_xem_lai"] and "quy định cũ" in x["ly_do_xem_lai"]
    assert "danh_gia" not in x and x["tai_lieu"] == [0]
    assert out["passages"][0]["hieu_luc_ngay_ky"]["trang_thai"] == E.CHUA
    assert out["hieu_luc_ngay_ky"]["ha_trai_luat"] == 1


def test_boundary_same_day_is_in_force():
    out = E.apply(res([vp(0)], [LUAT_MOI]), "2024-07-01", lookup=NO_DB)
    assert len(out["canh_bao"]) == 1


def test_expired_before_signing_by_ledger():
    look = lambda mapcs, so: {"91/2015/QH13": "2025-01-01"}
    out = E.apply(res([vp(0)], [BLDS]), "2025-01-01", lookup=look)        # hết hiệu lực đúng ngày ký → không áp
    assert out["canh_bao"] == [] and "hết hiệu lực từ 01/01/2025" in out["can_xem_lai"][0]["ly_do_xem_lai"]
    out = E.apply(res([vp(0)], [BLDS]), "2024-12-31", lookup=look)
    assert len(out["canh_bao"]) == 1


def test_ledger_by_mapc_wins():
    out = E.apply(res([vp(0)], [BLDS]), "2025-06-01", lookup=lambda m, s: {"m468": "2025-01-01"})
    assert out["canh_bao"] == []


def test_one_basis_in_force_keeps_violation_with_note():
    out = E.apply(res([vp(0, 1)], [LUAT_MOI, BLDS]), "2023-05-10", lookup=NO_DB)
    [f] = out["canh_bao"]
    assert f["danh_gia"] == "vi_pham" and "01/07/2024" in f["ghi_chu_hieu_luc"]
    assert any("quy định cũ" in w for w in out["warnings"])


def test_amended_after_signing_noted_not_downgraded():
    out = E.apply(res([vp(0)], [SUA]), "2020-01-01", lookup=NO_DB)
    [f] = out["canh_bao"]
    assert f["danh_gia"] == "vi_pham" and "31/07/2023" in f["ghi_chu_hieu_luc"]
    assert out["hieu_luc_ngay_ky"]["can_cu_sua_sau"] == 1
    assert "ghi_chu_hieu_luc" not in E.apply(res([vp(0)], [SUA]), "2024-01-01", lookup=NO_DB)["canh_bao"][0]


def test_disadvantage_kept_with_note():
    out = E.apply(res([vp(0, dg="rui_ro")], [LUAT_MOI]), "2023-05-10", lookup=NO_DB)
    [f] = out["canh_bao"]
    assert f["danh_gia"] == "rui_ro" and f["ghi_chu_hieu_luc"]


def test_rule_findings_and_rule_passages_skipped():
    out = E.apply(res([vp(0, nguon="rule")], [RULE]), "2023-05-10", lookup=NO_DB)
    assert len(out["canh_bao"]) == 1 and "hieu_luc_ngay_ky" not in out["passages"][0]


def test_web_only_basis_untouched():
    out = E.apply(res([vp(0)], [WEB]), "2000-01-01", lookup=NO_DB)
    assert len(out["canh_bao"]) == 1


def test_default_today_date_warned():
    out = E.apply(res([], [], ngay_ky_nguon="mac_dinh_hom_nay"), "2026-12-22", lookup=NO_DB)
    assert any("Không tìm thấy ngày ký" in w for w in out["warnings"])


def test_no_date_returns_input():
    r = res([vp(0)], [LUAT_MOI])
    assert E.apply(r, None, lookup=NO_DB) is r


def test_input_not_mutated():
    r = res([vp(0)], [LUAT_MOI])
    E.apply(r, "2023-05-10", lookup=NO_DB)
    assert "hieu_luc_ngay_ky" not in r["passages"][0] and len(r["canh_bao"]) == 1


def test_db_lookup_failure_is_empty(monkeypatch):
    import services.lawdata.store as st
    monkeypatch.setattr(st, "connect", lambda: (_ for _ in ()).throw(RuntimeError("down")))
    assert E.db_lookup(["m"], ["91/2015/QH13"]) == {}



def test_removed_from_phapdien_without_date_only_noted():
    """Sổ cái ghi hết hiệu lực không ngày (mục Pháp Điển bị gỡ/thay): không hạ vi phạm, chỉ ghi chú đối chiếu."""
    ltm = {"mapc": "m3411", "source": "phapdien",
           "vbqppl": "(Điều 301 Luật số 36/2005/QH11, có hiệu lực thi hành kể từ ngày 01/01/2006)"}
    out = E.apply(res([vp(0)], [ltm]), "2025-03-01", lookup=lambda m, s: {"m3411": E.DA_GO})
    assert [f["danh_gia"] for f in out["canh_bao"]] == ["vi_pham"] and out["can_xem_lai"] == []
    assert "gỡ khỏi Pháp Điển" in out["canh_bao"][0]["ghi_chu_hieu_luc"]
    assert out["passages"][0]["hieu_luc_ngay_ky"]["trang_thai"] == E.DA_GO
    assert out["hieu_luc_ngay_ky"]["can_cu_da_go"] == 1 and out["hieu_luc_ngay_ky"]["ha_trai_luat"] == 0


def test_db_lookup_marks_undated_removed(monkeypatch):
    import datetime
    rows = {"vanban": [], "dieu": [{"mapc": "a", "trang_thai": "het_hieu_luc", "hieu_luc_den": None},
                                   {"mapc": "b", "trang_thai": "het_hieu_luc", "hieu_luc_den": datetime.date(2020, 1, 1)}]}

    class Cur:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def execute(self, q, args): self.k = "vanban" if "FROM vanban" in q else "dieu"
        def fetchall(self): return rows[self.k]

    class Conn:
        def cursor(self): return Cur()
        def close(self): pass
    import services.lawdata.store as st
    monkeypatch.setattr(st, "connect", lambda: Conn())
    assert E.db_lookup(["a", "b"], ["36/2005/QH11"]) == {"a": E.DA_GO, "b": "2020-01-01"}

# ── trong luồng v2 (cờ DOC_REVIEW_EFFECTIVE_DATE) ───────────────────────────────
def _v2(monkeypatch, flag, signed_on):
    import json
    from pathlib import Path
    from services import doc_review as dr
    from services.contract_review import drafts, v2
    from tests.conftest import ScriptedChatClient, assistant
    case = Path(__file__).resolve().parents[1] / "evaluation" / "review_cases" / "dich_vu_01_sua_nha"
    text = (case / "hop_dong.txt").read_text(encoding="utf-8")
    monkeypatch.setattr(dr, "WEB_MODE", "off")
    monkeypatch.setattr(E, "db_lookup", NO_DB)
    for k in ("DOC_REVIEW_V2", "DOC_REVIEW_PII_MASK"):
        monkeypatch.setenv(k, "1")
    for k in ("DOC_REVIEW_RULES", "DOC_REVIEW_PARTY_RISK", "DOC_REVIEW_SCOPED_SEARCH"):
        monkeypatch.delenv(k, raising=False)
    if flag:
        monkeypatch.setenv("DOC_REVIEW_EFFECTIVE_DATE", "1")
    else:
        monkeypatch.delenv("DOC_REVIEW_EFFECTIVE_DATE", raising=False)
    store = drafts.MemoryDrafts()
    p = v2.prepare(ScriptedChatClient([]), text, store=store, owner="u", source={"type": "text"})
    ben = p["cac_ben"][0]["nhan"]
    j = lambda o: assistant(json.dumps(o, ensure_ascii=False))
    analysis = j({"loai_van_ban": "Hợp đồng dịch vụ", "tieu_de": "x", "tom_tat": "x", "cac_ben": [], "y_chinh": [],
                  "thieu_sot": [], "rui_ro": [{"dieu_khoan": "Điều 5", "trich_dan": "x", "van_de": "loại trừ quyền",
                                               "muc_do": "cao", "truy_van": "quyền của người tiêu dùng"}]})
    verify = j({"ket_luan": [{"id": 0, "danh_gia": "vi_pham", "muc_do": "cao",
                              "can_cu": [{"ma": "N1", "trich": "Hạn chế, loại trừ quyền của người tiêu dùng"}],
                              "giai_thich": "x [1]", "khuyen_nghi": "y"}]})
    hit = {"mapc": "mNTD", "ten": "Điều 25", "score": 0.9, "source": "phapdien", "noidung": "Hạn chế, loại trừ quyền của người tiêu dùng",
           "vbqppl": "(Điều 25 Luật số 19/2023/QH15, có hiệu lực thi hành kể từ ngày 01/07/2024)"}
    evs = list(v2.analyze_events(dr.review_events, ScriptedChatClient([analysis, verify]), lambda q: [hit], store=store,
                                 owner="u", draft_id=p["draft_id"], party=ben, signed_on=signed_on))
    return evs[-1]


def test_v2_flag_on_signed_before_law(monkeypatch):
    res = _v2(monkeypatch, True, "2023-05-10")
    assert res["type"] == "result" and res["canh_bao"] == []
    assert "01/07/2024" in res["can_xem_lai"][-1]["ly_do_xem_lai"] and res["hieu_luc_ngay_ky"]["ha_trai_luat"] == 1


def test_v2_flag_on_signed_after_law(monkeypatch):
    res = _v2(monkeypatch, True, "2025-05-10")
    assert [f["danh_gia"] for f in res["canh_bao"]] == ["vi_pham"] and res["hieu_luc_ngay_ky"]["ha_trai_luat"] == 0


def test_v2_flag_off_untouched(monkeypatch):
    res = _v2(monkeypatch, False, "2023-05-10")
    assert [f["danh_gia"] for f in res["canh_bao"]] == ["vi_pham"] and "hieu_luc_ngay_ky" not in res
