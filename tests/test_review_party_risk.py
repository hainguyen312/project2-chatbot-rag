"""Bước 7: tầng bất lợi theo bên người dùng (cờ DOC_REVIEW_PARTY_RISK, luồng v2)."""
import json
from pathlib import Path

from services import doc_review as dr
from services.contract_review import v2
from tests.conftest import ScriptedChatClient, assistant

TEXT = (
    "HỢP ĐỒNG THUÊ NHÀ\n"
    "Điều 3. Bên A có quyền tăng giá thuê vào bất kỳ thời điểm nào.\n"
    "Điều 4. Bên B được cho thuê lại mà không cần hỏi Bên A.\n"
    "Điều 5. Bên vi phạm chịu phạt 20% giá trị hợp đồng.\n"
) * 3
ART = {"mapc": "M1", "ten": "Điều 1.LQ.472. Hợp đồng thuê tài sản", "vbqppl": "(Điều 472 Bộ luật số 91/2015/QH13)",
       "noidung": "Hợp đồng thuê tài sản là sự thoả thuận giữa các bên", "score": 0.8, "source": "phapdien"}
Q = "Hợp đồng thuê tài sản là sự thoả thuận giữa các bên"
j = lambda o: assistant(json.dumps(o, ensure_ascii=False))


def _analysis(risks):
    return j({"loai_van_ban": "Hợp đồng thuê nhà", "tieu_de": "HĐ thuê", "cac_ben": [], "tom_tat": "Thuê nhà.",
              "y_chinh": [], "thieu_sot": [], "rui_ro": risks})


R_NGUOI_DUNG = {"dieu_khoan": "Điều 3", "trich_dan": "tăng giá thuê vào bất kỳ thời điểm nào", "van_de": "đơn phương",
                "muc_do": "trung_binh", "truy_van": "tăng giá thuê", "ben_bi_bat_loi": "Bên B"}
R_BEN_KIA = {"dieu_khoan": "Điều 4", "trich_dan": "cho thuê lại mà không cần hỏi Bên A", "van_de": "bất lợi bên A",
             "muc_do": "trung_binh", "truy_van": "cho thuê lại", "ben_bi_bat_loi": "Bên A (bên cho thuê)"}
R_CAO_BEN_KIA = {"dieu_khoan": "Điều 5", "trich_dan": "phạt 20% giá trị hợp đồng", "van_de": "vượt trần",
                 "muc_do": "cao", "truy_van": "mức phạt", "ben_bi_bat_loi": "bên cho thuê"}


def _kl(i, dg):
    return {"id": i, "danh_gia": dg, "muc_do": "trung_binh", "can_cu": [{"ma": "N1", "trich": Q}],
            "giai_thich": "Xem [1].", "khuyen_nghi": "Sửa."}


BEN = {"nguoi_dung": ["Bên thuê", "bên thuê", "Bên B", "[CA_NHAN_2]"], "ben_kia": ["Bên cho thuê", "Bên A", "[CA_NHAN_1]"]}


def test_prompt_unchanged_without_party():
    c = ScriptedChatClient([_analysis([])])
    dr.analyze_document(c, TEXT)
    sys = c.requests[0]["messages"][0]["content"]
    assert "ben_bi_bat_loi" not in sys


def test_prompt_asks_party_name_but_not_user_side():
    c = ScriptedChatClient([_analysis([R_NGUOI_DUNG, {**R_BEN_KIA, "ben_bi_bat_loi": ""}])])
    out = dr.analyze_document(c, TEXT, hoi_ben=True)
    sys = c.requests[0]["messages"][0]["content"]
    assert "\"ben_bi_bat_loi\": \"bên chịu thiệt" in sys                    # trong khuôn JSON
    assert "NGƯỜI DÙNG" not in sys and "[CA_NHAN" not in sys                # prompt không phụ thuộc bên
    assert out["rui_ro"][0]["ben_bi_bat_loi_ten"] == "Bên B"
    assert "ben_bi_bat_loi_ten" not in out["rui_ro"][1]


def test_field_ignored_without_party():
    c = ScriptedChatClient([_analysis([R_BEN_KIA])])
    r = dr.analyze_document(c, TEXT)["rui_ro"][0]
    assert "ben_bi_bat_loi" not in r and "ben_bi_bat_loi_ten" not in r


def test_ben_phia():
    assert dr.ben_phia("Bên B", BEN) == "nguoi_dung"
    assert dr.ben_phia("bên cho thuê (Bên A)", BEN) == "ben_kia"
    assert dr.ben_phia("Bên thuê", BEN) == "nguoi_dung"                 # không lẫn với "bên cho thuê"
    assert dr.ben_phia("ca_hai", BEN) == "ca_hai"
    assert dr.ben_phia("Bên A và Bên B", BEN) == "ca_hai"
    assert dr.ben_phia("Bên Anh", BEN) is None                          # không khớp nửa chữ
    assert dr.ben_phia("người mua", BEN) is None and dr.ben_phia("", BEN) is None


def _run(risks, verdicts, **kw):
    c = ScriptedChatClient([_analysis(risks)] + ([j({"ket_luan": verdicts})] if verdicts is not None else []))
    queries = []
    evs = list(dr.review_events(c, lambda q: queries.append(q) or [ART], TEXT, source={"type": "text"}, **kw))
    return evs[-1], c, queries


def test_other_party_disadvantage_dropped_before_search(monkeypatch):
    monkeypatch.setattr(dr, "WEB_MODE", "off")
    res, c, queries = _run([R_NGUOI_DUNG, R_BEN_KIA], [_kl(0, "rui_ro")], ben_nguoi_dung=BEN)
    assert res["type"] == "result"
    assert [f["dieu_khoan"] for f in res["canh_bao"]] == ["Điều 3"]
    assert res["loc_ben"] == {"truoc_doi_chieu": 1, "sau_doi_chieu": 0}
    assert not any("cho thuê lại" in q for q in queries)              # không tra cứu điều khoản đã bỏ
    verify_payload = c.requests[1]["messages"][1]["content"]
    assert "cho thuê lại" not in verify_payload


def test_high_risk_kept_whatever_party(monkeypatch):
    monkeypatch.setattr(dr, "WEB_MODE", "off")
    res, _, _ = _run([R_CAO_BEN_KIA], [{**_kl(0, "vi_pham"), "muc_do": "cao"}], ben_nguoi_dung=BEN)
    assert [f["danh_gia"] for f in res["canh_bao"]] == ["vi_pham"]   # trái luật không phụ thuộc bên
    assert res["loc_ben"] == {"truoc_doi_chieu": 0, "sau_doi_chieu": 0}


def test_high_risk_of_other_party_dropped_if_only_disadvantage(monkeypatch):
    monkeypatch.setattr(dr, "WEB_MODE", "off")
    res, _, _ = _run([R_CAO_BEN_KIA], [_kl(0, "rui_ro")], ben_nguoi_dung=BEN)
    assert res["canh_bao"] == [] and res["loc_ben"]["sau_doi_chieu"] == 1


def test_review_list_of_other_party_dropped(monkeypatch):
    monkeypatch.setattr(dr, "WEB_MODE", "off")
    res, _, _ = _run([R_CAO_BEN_KIA, R_NGUOI_DUNG],
                     [{"id": 0, "danh_gia": "chua_du_can_cu", "muc_do": "cao", "can_cu": []},
                      {"id": 1, "danh_gia": "chua_du_can_cu", "muc_do": "cao", "can_cu": []}],
                     ben_nguoi_dung=BEN)
    assert [f["dieu_khoan"] for f in res["can_xem_lai"]] == ["Điều 3"]


def test_without_party_nothing_filtered(monkeypatch):
    monkeypatch.setattr(dr, "WEB_MODE", "off")
    res, _, _ = _run([R_NGUOI_DUNG, R_BEN_KIA], [_kl(0, "rui_ro"), _kl(1, "rui_ro")])
    assert len(res["canh_bao"]) == 2 and "loc_ben" not in res
    assert all("ben_bi_bat_loi" not in f for f in res["canh_bao"])


def test_ten_goi_ben():
    cac_ben = [{"ma": "ben_thue", "ten": "Bên thuê", "vai_tro_text": "bên thuê", "bi_danh": "Bên B", "nhan": "[CA_NHAN_2]"},
               {"ma": "ben_cho_thue", "ten": "Bên cho thuê", "vai_tro_text": "bên cho thuê", "bi_danh": "Bên A",
                "nhan": "[CA_NHAN_1]"}]
    g = v2.ten_goi_ben(cac_ben, "ben_thue", "Bên thuê")
    assert g == {"nguoi_dung": ["Bên thuê", "bên thuê", "Bên B", "[CA_NHAN_2]"],
                 "ben_kia": ["Bên cho thuê", "bên cho thuê", "Bên A", "[CA_NHAN_1]"]}
    assert v2.ten_goi_ben(cac_ben, "trung_lap", "Trung lập") is None


def _v2_run(monkeypatch, flag: bool):
    import yaml
    from services.contract_review import drafts
    case = Path(__file__).resolve().parents[1] / "evaluation" / "review_cases" / "thue_nha_01_ben_thue"
    text = (case / "hop_dong.txt").read_text(encoding="utf-8")
    pii_gia = yaml.safe_load((case / "nhan.yaml").read_text(encoding="utf-8")).get("pii_gia") or []
    monkeypatch.setattr(dr, "WEB_MODE", "off")
    for k in ("DOC_REVIEW_V2", "DOC_REVIEW_PII_MASK"):
        monkeypatch.setenv(k, "1")
    monkeypatch.delenv("DOC_REVIEW_RULES", raising=False)
    if flag:
        monkeypatch.setenv("DOC_REVIEW_PARTY_RISK", "1")
    else:
        monkeypatch.delenv("DOC_REVIEW_PARTY_RISK", raising=False)
    store = drafts.MemoryDrafts()
    p = v2.prepare(ScriptedChatClient([]), text, store=store, owner="u", source={"type": "text"})
    ben = next(b["nhan"] for b in p["cac_ben"] if b["ma"] == "ben_thue")
    c = ScriptedChatClient([_analysis([])])
    evs = list(v2.analyze_events(dr.review_events, c, lambda q: [], store=store, owner="u",
                                 draft_id=p["draft_id"], party=ben))
    return evs[-1], c.requests[0]["messages"][0]["content"], ben, pii_gia


def test_v2_flag_on_asks_party_name(monkeypatch):
    res, sys, ben, pii_gia = _v2_run(monkeypatch, True)
    assert res["type"] == "result" and "ben_goi" not in res
    assert "ben_bi_bat_loi" in sys and ben not in sys                     # hỏi tên bên chịu thiệt, không nêu người dùng
    for v in pii_gia:
        assert v not in sys


def test_v2_flag_off_prompt_like_v1(monkeypatch):
    res, sys, _, _ = _v2_run(monkeypatch, False)
    assert res["type"] == "result" and "ben_bi_bat_loi" not in sys
