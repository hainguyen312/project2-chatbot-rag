"""Bước 4: phân loại, các bên, ngày ký (fields.py, party.py), bản nháp, luồng v2 (v2.py)."""
import json
import unicodedata
from pathlib import Path

import pytest
import yaml

from evaluation import review_matching as M
from services import doc_review as dr
from services.contract_review import contract_types as T
from services.contract_review import drafts, fields as F, party as P, pii, v2
from tests.conftest import ScriptedChatClient, assistant

CASES = Path(__file__).resolve().parents[1] / "evaluation" / "review_cases"


def _cases():
    out = []
    for d in sorted(CASES.iterdir()):
        if not (d / "nhan.yaml").exists():
            continue
        n = yaml.safe_load((d / "nhan.yaml").read_text(encoding="utf-8"))
        src = n.get("hop_dong_tu") or d.name
        text = (CASES / src / "hop_dong.txt").read_text(encoding="utf-8")
        out.append((d.name, n, unicodedata.normalize("NFC", text)))
    return out


# ── cấu hình loại ─────────────────────────────────────────────────────────────
def test_types_load_and_cover_eval_codes():
    assert set(T.codes()) == M.LOAI_HOP_DONG
    for t in T.all_types():
        assert t.tu_khoa and len(t.vai_tro) == 2 and t.ben_goi_y in {r.ma for r in t.vai_tro}
    assert T.muc_ho_tro("vay") == "rieng" and T.muc_ho_tro("khac") == "chung"


# ── code: toàn bộ case eval, trên văn bản đã che ──────────────────────────────
@pytest.mark.parametrize("cid,nhan,text", _cases(), ids=lambda v: v if isinstance(v, str) and len(v) < 40 else "")
def test_code_reads_type_parties_and_date_on_masked_cases(cid, nhan, text):
    m = pii.mask(text).text
    td = F.tieu_de(m)
    kw = F.phan_loai_tu_khoa(td["text"] if td else None)
    if nhan["loai_hop_dong"] == "khac":
        assert kw == []                       # không ép vào loại có bộ riêng; LLM quyết khac
    else:
        assert kw[0] == nhan["loai_hop_dong"]
    ben = P.gan_vai_tro(F.cac_ben_code(m), kw[0] if kw else None)
    assert nhan["ben_nguoi_dung"] in [b["ma"] for b in ben]
    assert all(b["nhan"] in m and b["loai_chu_the"] != "khong_ro" for b in ben)
    assert F.ngay_ky_code(m)["gia_tri"] == str(nhan["ngay_ky"])


def test_title_priority_hybrid_and_variants():
    assert F.phan_loai_tu_khoa("HỢP ĐỒNG ĐẶT CỌC THUÊ MẶT BẰNG") == ["dat_coc"]
    assert F.phan_loai_tu_khoa("HỢP ĐỒNG ĐẶT CỌC MUA BÁN NHÀ") == ["dat_coc", "mua_ban"]
    assert F.phan_loai_tu_khoa("HỢP ĐỒNG THUÊ PHÒNG TRỌ") == ["thue_nha"]
    assert F.phan_loai_tu_khoa("HỢP ĐỒNG GIA CÔNG") == []
    t = "CỘNG HOÀ\n\nHỢP ĐỒNG DỊCH VỤ\n(V/v sửa chữa nhà)\nHôm nay..."
    assert F.tieu_de(t)["text"] == "HỢP ĐỒNG DỊCH VỤ (V/v sửa chữa nhà)"
    assert F.tieu_de("Hợp đồng này được lập thành hai bản") is None


def test_parties_variants():
    t = ("HỢP ĐỒNG HỢP TÁC\nBÊN A (bên quản lý): Ông [CA_NHAN_1]\nBÊN B: [DOANH_NGHIEP_1]\n"
         "Đại diện: Bà [CA_NHAN_2]\nBên A và Bên B thoả thuận: như sau\nĐiều 1. ...\nBên C: [CA_NHAN_3]")
    ben = P.gan_vai_tro(F.cac_ben_code(t), None)
    assert [(b["ma"], b["nhan"], b["loai_chu_the"], b["bi_danh"]) for b in ben] == [
        ("ben_quan_ly", "[CA_NHAN_1]", "ca_nhan", "Bên A"), ("ben_b", "[DOANH_NGHIEP_1]", "doanh_nghiep", "Bên B")]
    t2 = "HỢP ĐỒNG LAO ĐỘNG\nNGƯỜI SỬ DỤNG LAO ĐỘNG:\n[DOANH_NGHIEP_1]\nNGƯỜI LAO ĐỘNG: Ông [CA_NHAN_2]\n"
    assert [b["ma"] for b in P.gan_vai_tro(F.cac_ben_code(t2), "lao_dong")] == [
        "nguoi_su_dung_lao_dong", "nguoi_lao_dong"]
    # vai trò đồng nghĩa trong YAML → mã chuẩn; hai bên trùng mã vẫn chọn được
    assert P.ma_vai_tro("bên cung cấp dịch vụ", "dich_vu") == "ben_cung_ung_dich_vu"
    dup = P.gan_vai_tro([{"vai_tro_text": "bên a", "bi_danh": "Bên A"}, {"vai_tro_text": "bên a", "bi_danh": "Bên B"}],
                        None)
    assert len({b["ma"] for b in dup}) == 2


def test_signing_date_skips_birth_and_id_dates():
    t = ("HỢP ĐỒNG\nBên A: Ông [CA_NHAN_1], sinh ngày 01 tháng 02 năm 1980, cấp ngày 03/04/2020\n"
         "Hà Nội, ngày 5/3/2025, hai bên ký hợp đồng\nĐiều 1")
    assert F.ngay_ky_code(t)["gia_tri"] == "2025-03-05"
    assert F.ngay_ky_code("HỢP ĐỒNG\nHôm nay, ngày 31 tháng 02 năm 2025\nĐiều 1") is None
    assert F.parse_ngay("ngày 09 tháng 9 năm 2025").isoformat() == "2025-09-09"


def test_chu_the_line():
    ben = [{"ten": "Bên cho vay", "loai_chu_the": "ca_nhan"}, {"ten": "Bên vay", "loai_chu_the": "doanh_nghiep"}]
    assert P.chu_the(ben) == "Bên cho vay: cá nhân; Bên vay: doanh nghiệp"
    assert P.chu_the([{"ten": "Bên A", "loai_chu_the": "khong_ro"}]) is None


# ── LLM dự phòng ──────────────────────────────────────────────────────────────
def _llm(obj):
    return ScriptedChatClient([assistant(json.dumps(obj, ensure_ascii=False))])


KHAC = ("HỢP ĐỒNG GIA CÔNG\nHôm nay, ngày 20 tháng 3 năm 2025\n"
        "BÊN ĐẶT GIA CÔNG (Bên A): Ông [CA_NHAN_1]\nBÊN NHẬN GIA CÔNG (Bên B): Ông [CA_NHAN_2]\nĐiều 1. Gia công tủ")


def test_llm_only_when_code_lacks_type_and_checks_quotes():
    c = _llm({"loai": "khac", "ten_loai_goi_y": "Hợp đồng gia công", "trich_loai": "HỢP ĐỒNG GIA CÔNG",
              "cac_ben": [], "ngay_ky_trich": ""})
    f = F.extract(c, KHAC)
    assert f["goi_llm"] and len(c.requests) == 1
    assert f["loai_hop_dong"]["ma"] == "khac" and f["loai_hop_dong"]["ten"] == "Hợp đồng gia công"
    assert f["loai_hop_dong"]["muc_ho_tro"] == "chung" and f["loai_hop_dong"]["do_tin_cay"] == "thap"
    assert [b["ma"] for b in f["cac_ben"]] == ["ben_dat_gia_cong", "ben_nhan_gia_cong"]   # code giữ phần mình đọc được
    # payload LLM là văn bản đã che (chỉ nhãn)
    assert "[CA_NHAN_1]" in json.dumps(c.requests[0]["messages"], ensure_ascii=False)


def test_llm_values_without_verifiable_quote_are_dropped():
    c = _llm({"loai": "vay", "trich_loai": "HỢP ĐỒNG VAY TIỀN (không có trong văn bản)",
              "cac_ben": [{"vai_tro": "Bên vay", "nhan": "[CA_NHAN_9]", "trich": "BÊN VAY: [CA_NHAN_9]"}],
              "ngay_ky_trich": "ngày 01 tháng 01 năm 2020"})
    f = F.extract(c, "Văn bản thoả thuận\nÔng [CA_NHAN_1] và Bà [CA_NHAN_2]")
    assert f["loai_hop_dong"]["ma"] == "khac" and f["loai_hop_dong"]["nguon"] == "mac_dinh"
    assert f["cac_ben"] == [] and f["ngay_ky"] is None


def test_code_path_makes_no_llm_call():
    t = "HỢP ĐỒNG VAY TIỀN\nngày 02 tháng 3 năm 2026\nBÊN CHO VAY (Bên A): Ông [CA_NHAN_1]\nBÊN VAY (Bên B): Bà [CA_NHAN_2]\n"
    c = ScriptedChatClient([])
    f = F.extract(c, t)
    assert not f["goi_llm"] and c.requests == []
    assert f["ben_goi_y"] == "ben_vay" and f["ngay_ky"]["gia_tri"] == "2026-03-02"


# ── bản nháp ──────────────────────────────────────────────────────────────────
def test_memory_drafts_owner_and_expiry(monkeypatch):
    s = drafts.MemoryDrafts(ttl_s=10)
    did = s.put("u1", {"masked_text": "x"})
    assert s.get("u1", did)["masked_text"] == "x" and s.get("u2", did) is None
    import time as _t
    t0 = _t.monotonic()
    monkeypatch.setattr(drafts.time, "monotonic", lambda: t0 + 11)
    assert s.get("u1", did) is None


# ── v2: prepare → analyze ─────────────────────────────────────────────────────
SAMPLE = next(t for cid, n, t in _cases() if cid == "vay_04_sach")
PII_VAY04 = yaml.safe_load((CASES / "vay_04_sach" / "nhan.yaml").read_text(encoding="utf-8")).get("pii_gia") or []
ART = {"mapc": "M468", "ten": "Điều 9.1.LQ.468. Lãi suất", "vbqppl": "Điều 468 Bộ luật Dân sự 2015",
       "noidung": "Lãi suất theo thỏa thuận không được vượt quá 20%/năm", "score": 0.8, "source": "phapdien"}


def _analysis_llm():
    a = {"loai_van_ban": "Hợp đồng vay tiền", "tieu_de": "HĐ vay", "tom_tat": "[CA_NHAN_1] cho [CA_NHAN_2] vay.",
         "cac_ben": [{"vai_tro": "Bên cho vay", "ten": "Ông [CA_NHAN_1]"}], "y_chinh": [],
         "rui_ro": [{"dieu_khoan": "Điều 3", "trich_dan": "Lãi suất 12%/năm", "van_de": "Lãi suất",
                     "muc_do": "thap", "truy_van": "lãi suất vay"}], "thieu_sot": []}
    v = {"ket_luan": [{"id": 0, "danh_gia": "khong_van_de", "muc_do": "thap", "can_cu": [], "giai_thich": "",
                       "khuyen_nghi": ""}]}
    return ScriptedChatClient([assistant(json.dumps(a, ensure_ascii=False)), assistant(json.dumps(v, ensure_ascii=False))])


def test_prepare_then_analyze_masked_end_to_end(monkeypatch, capsys):
    monkeypatch.setattr(dr, "WEB_MODE", "off")
    store = drafts.MemoryDrafts()
    prep_client = ScriptedChatClient([])                     # vay_04: code đọc đủ, không gọi LLM
    p = v2.prepare(prep_client, SAMPLE, store=store, owner="u1", source={"type": "text"})
    assert p["loai_hop_dong"]["ma"] == "vay" and p["ben_goi_y"] == "ben_vay" and p["ngay_ky"]["gia_tri"] == "2026-03-02"
    assert {b["ma"] for b in p["cac_ben"]} == {"ben_cho_vay", "ben_vay"}
    assert p["anh_xa"] and all(k.startswith("[") for k in p["anh_xa"])
    stored = json.dumps(store.get("u1", p["draft_id"]), ensure_ascii=False, default=str)
    for v in PII_VAY04:
        assert v not in stored                                # bản nháp chỉ có bản đã che
    assert "anh_xa" not in stored

    client, saved = _analysis_llm(), {}

    def on_result(result, text):
        saved["r"], saved["t"] = json.dumps(result, ensure_ascii=False), text
        return {"history_id": "h1"}

    ben_vay = next(b["nhan"] for b in p["cac_ben"] if b["ma"] == "ben_vay")
    evs = list(v2.analyze_events(dr.review_events, client, lambda q: [ART], store=store, owner="u1",
                                 draft_id=p["draft_id"], party=ben_vay, on_result=on_result))
    res = evs[-1]
    assert res["type"] == "result" and res["version"] == 2 and res["history_id"] == "h1"
    assert res["ben_nguoi_dung"] == "ben_vay" and res["loai_hop_dong"]["ma"] == "vay"
    assert res["loai_hop_dong"]["muc_ho_tro"] == "rieng" and res["ngay_ky_nguon"] == "hop_dong"
    assert res["che_du_lieu"]["thay_nhan"] == "trinh_duyet"
    # đối chiếu nhận loại chủ thể từ prepare
    user = client.requests[1]["messages"][-1]["content"]
    assert "Chủ thể các bên: Bên cho vay: cá nhân; Bên vay: cá nhân" in user
    blob = json.dumps(client.requests, ensure_ascii=False) + saved["r"] + saved["t"] + capsys.readouterr().out
    for v in PII_VAY04:
        assert v not in blob
    assert '"version": 2' in saved["r"]
    # Bước 10: bản đã che đi kèm sự kiện kết quả cho trình duyệt tô sáng; kết quả lưu lịch sử không có
    assert res["van_ban"] == store.get("u1", p["draft_id"])["masked_text"] == saved["t"]
    assert '"van_ban"' not in saved["r"]


def test_analyze_user_choices_win_and_khac_scope_note(monkeypatch):
    monkeypatch.setattr(dr, "WEB_MODE", "off")
    store = drafts.MemoryDrafts()
    c = _llm({"loai": "khac", "ten_loai_goi_y": "Hợp đồng gia công", "trich_loai": "HỢP ĐỒNG GIA CÔNG",
              "cac_ben": [], "ngay_ky_trich": ""})
    gia_cong = next(t for cid, n, t in _cases() if cid == "khac_gia_cong_01")
    p = v2.prepare(c, gia_cong, store=store, owner="u1", source={"type": "text"})
    assert p["loai_hop_dong"]["ma"] == "khac" and p["vai_tro_chuan"] == []
    evs = list(v2.analyze_events(dr.review_events, _analysis_llm(), lambda q: [], store=store, owner="u1",
                                 draft_id=p["draft_id"], party="ben_nhan_gia_cong", signed_on="2025-04-01"))
    res = evs[-1]
    assert res["loai_hop_dong"] == {"ma": "khac", "ten": "Hợp đồng gia công", "phu": [], "muc_ho_tro": "chung",
                                    "nguon": "llm"}
    assert res["ngay_ky"] == "2025-04-01" and res["ngay_ky_nguon"] == "nguoi_dung"
    assert T.CHUA_CO_BO_RIENG in res["warnings"] and res["pham_vi"] == [T.CHUA_CO_BO_RIENG]


@pytest.mark.parametrize("kw,msg", [({"draft_id": "nope", "party": "ben_vay"}, v2.DRAFT_EXPIRED),
                                    ({"party": "ben_ngoai"}, "Bên đã chọn không có trong hợp đồng"),
                                    ({"party": "ben_vay", "contract_type": "xyz"}, "Loại hợp đồng không hợp lệ")])
def test_analyze_rejects_bad_input_without_llm(kw, msg):
    store = drafts.MemoryDrafts()
    p = v2.prepare(ScriptedChatClient([]), SAMPLE, store=store, owner="u1", source={"type": "text"})
    client = ScriptedChatClient([])
    args = {"draft_id": p["draft_id"], **kw}
    evs = list(v2.analyze_events(dr.review_events, client, lambda q: [], store=store, owner="u1", **args))
    assert evs == [{"type": "error", "message": msg}] and client.requests == []


def test_other_user_cannot_use_draft():
    store = drafts.MemoryDrafts()
    p = v2.prepare(ScriptedChatClient([]), SAMPLE, store=store, owner="u1", source={"type": "text"})
    evs = list(v2.analyze_events(dr.review_events, ScriptedChatClient([]), lambda q: [], store=store, owner="u2",
                                 draft_id=p["draft_id"], party="ben_vay"))
    assert evs == [{"type": "error", "message": v2.DRAFT_EXPIRED}]


def test_endpoints_wired_behind_flag():
    src = (Path(__file__).resolve().parents[1] / "rag_api.py").read_text(encoding="utf-8")
    assert '@app.post("/review/prepare")' in src and "review_flags.on(review_flags.V2)" in src
    assert "if draft_id and review_flags.on(review_flags.V2):" in src
