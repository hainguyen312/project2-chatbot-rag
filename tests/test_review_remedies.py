"""Bước 9: hướng xử lý theo pháp luật (services/contract_review/remedies.py, remedies.yaml; 03-thiet-ke.md mục 15)."""
import ast
import json
import re
from pathlib import Path

import pytest
import yaml

from services.contract_review import remedies as R
from services.contract_review.rules import engine as E

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "tests" / "data"


def _snapshot() -> dict:
    out = {}
    for f in ("phapdien_remedy_articles.json", "phapdien_rule_articles.json"):
        out.update(json.loads((DATA / f).read_text(encoding="utf-8"))["dieu"])
    return out


def _norm(s: str) -> str:
    return " ".join((s or "").split())


def _all_loai() -> list[str]:
    from services.contract_review import contract_types as T
    return list(T.codes()) + [T.KHAC]


def ids(hx):
    return [b["bien_phap"] for b in hx]


# ── danh mục: căn cứ đã mở trong kho ──────────────────────────────────────────
def test_catalog_loads_and_ids_unique():
    bs = R.load()
    assert len({b.id for b in bs}) == len(bs) >= 10


def test_every_can_cu_is_verbatim_in_store_snapshot():
    snap = _snapshot()
    n = 0
    for b in R.load():
        for c in b.can_cu:
            d = snap.get(c["mapc"])
            assert d, f"{b.id}: mapc {c['mapc']} không có trong ảnh chụp kho"
            assert d["ten"] == c["ten"], b.id
            assert f"Điều {c['dieu']} " in d["vbqppl"] and c["so_hieu"] in d["vbqppl"], b.id
            for part in c["trich"].split(" … "):
                assert _norm(part) in _norm(d["noidung"]), f"{b.id}: trích không có nguyên văn: {part[:60]}"
                n += 1
    assert n >= 10


def test_rules_bien_phap_point_to_catalog_and_chi_theo_rule_is_used():
    rule_bp = {x for r in E.load()[0] for x in r.get("bien_phap") or []}
    assert rule_bp <= R.ids()
    for b in R.load():
        if b.chi_theo_rule:
            assert b.id in rule_bp, f"{b.id} chỉ theo rule nhưng không rule nào ghi"
    r = next(x for x in E.load()[0] if x["id"] == "LAI_SUAT_VAY_TRAN")
    assert "LAI_VUOT_KHONG_HIEU_LUC" in r["bien_phap"]


def test_catalog_rejects_bad_entries(tmp_path):
    def bad(entry):
        p = tmp_path / "r.yaml"
        p.write_text(yaml.safe_dump({"bien_phap": [entry]}, allow_unicode=True), encoding="utf-8")
        R.load.cache_clear()
        try:
            with pytest.raises(ValueError):
                R.load(p)
        finally:
            R.load.cache_clear()
    ok = {"id": "X", "ap_dung": ["chua_ky"], "tang": ["bat_loi"], "noi_dung": "n"}
    bad({**ok, "ap_dung": ["khong_ro"]})                     # khong_ro không phải tình trạng áp dụng
    bad({**ok, "tang": ["web"]})
    bad({**ok, "noi_dung": {"da_ky": "n"}})                  # thiếu câu cho chua_ky
    bad({**ok, "loai": ["xe_may"]})
    bad({**ok, "can_cu": [{"mapc": "m"}]})                   # căn cứ thiếu trường
    bad({**ok, "tang": ["bat_loi"], "can_cu_theo_rule": True})


# ── chọn biện pháp: không căn cứ của loại hợp đồng khác ─────────────────────────
def _trong_pham_vi(c: dict, loai: str) -> bool:
    from evaluation.review_matching import _trong_pham_vi as tpv
    from services.contract_review import scope as S
    return tpv(c, S.pham_vi(loai)[0])


@pytest.mark.parametrize("loai", _all_loai())
def test_no_can_cu_outside_contract_type_scope(loai):
    rules = [r for r in E.load()[0] if E.ap_cho(r, loai)]
    for tang in R.TANG:
        for tt in R.TINH_TRANG:
            for md in R.MUC_DO:
                for vt in (None, "ben_mua", "ben_su_dung_dich_vu", "nguoi_lao_dong"):
                    cases = [((), None)] + [(tuple(r.get("bien_phap") or ()), r["can_cu"]) for r in rules]
                    for bp, cc in cases:
                        for b in R.chon(tang, tt, loai=loai, muc_do=md, vai_tro=vt, rule_bien_phap=bp, rule_can_cu=cc):
                            for c in b["can_cu"]:
                                assert _trong_pham_vi(c, loai), (loai, tang, tt, b["bien_phap"], c["so_hieu"])


def test_lao_dong_uses_labour_code_not_civil_code():
    for tt in ("da_ky", "khong_ro"):
        for tang in ("luat", "bat_loi", "danh_muc"):
            got = ids(R.chon(tang, tt, loai="lao_dong", muc_do="cao", rule_can_cu={"so_hieu": "45/2019/QH14", "mapc": "m"}))
            assert "PHU_LUC_SUA_DOI" not in got and "LD_SUA_DOI_BO_SUNG" in got
    for loai in ("vay", "thue_nha", "mua_ban", "khac"):
        got = ids(R.chon("bat_loi", "da_ky", loai=loai, muc_do="cao"))
        assert "PHU_LUC_SUA_DOI" in got and not any(x.startswith("LD_") for x in got)


def test_chua_ky_only_negotiation_and_no_legal_consequence():
    r = next(x for x in E.load()[0] if x["id"] == "LAI_SUAT_VAY_TRAN")
    got = R.chon("luat", "chua_ky", loai="vay", muc_do="cao", vai_tro="ben_vay",
                 rule_bien_phap=tuple(r["bien_phap"]), rule_can_cu=r["can_cu"])
    assert ids(got) == ["SUA_TRUOC_KHI_KY", "HOI_LUAT_SU"] and all(not b["can_cu"] for b in got)
    assert all(b["ap_dung"] == "chua_ky" for b in got)


def test_da_ky_rule_remedy_and_rule_can_cu():
    r = next(x for x in E.load()[0] if x["id"] == "LAI_SUAT_VAY_TRAN")
    got = R.chon("luat", "da_ky", loai="vay", muc_do="cao", vai_tro="ben_vay",
                 rule_bien_phap=tuple(r["bien_phap"]), rule_can_cu=r["can_cu"])
    assert ids(got)[:3] == ["LAI_VUOT_KHONG_HIEU_LUC", "THUC_HIEN_DUNG_QUY_DINH", "PHU_LUC_SUA_DOI"]
    assert got[1]["can_cu"][0]["mapc"] == r["can_cu"]["mapc"]           # căn cứ của chính rule
    # rule khác (lãi chậm trả) không được nhận câu "phần vượt không có hiệu lực" của Điều 468
    r2 = next(x for x in E.load()[0] if x["id"] == "LAI_CHAM_TRA_TRAN")
    got2 = R.chon("luat", "da_ky", loai="thue_nha", muc_do="cao", rule_bien_phap=tuple(r2.get("bien_phap") or ()),
                  rule_can_cu=r2["can_cu"])
    assert "LAI_VUOT_KHONG_HIEU_LUC" not in ids(got2) and "THUC_HIEN_DUNG_QUY_DINH" in ids(got2)


def test_bat_loi_never_gets_law_consequences():
    for loai in _all_loai():
        for tt in R.TINH_TRANG:
            got = ids(R.chon("bat_loi", tt, loai=loai, muc_do="cao", vai_tro="ben_mua",
                             rule_bien_phap=tuple(R.ids()), rule_can_cu={"mapc": "m", "so_hieu": "x"}))
            assert not {"LAI_VUOT_KHONG_HIEU_LUC", "THUC_HIEN_DUNG_QUY_DINH", "LD_VO_HIEU_TUNG_PHAN",
                        "NTD_DE_NGHI_CO_QUAN"} & set(got)


def test_khong_ro_shows_both_and_tranh_chap_keeps_evidence():
    a = R.chon("bat_loi", "chua_ky", loai="vay", muc_do="cao")
    b = R.chon("bat_loi", "da_ky", loai="vay", muc_do="cao")
    assert R.chon("bat_loi", "khong_ro", loai="vay", muc_do="cao") == a + b
    assert "GIU_BANG_CHUNG" in ids(R.chon("bat_loi", "tranh_chap", loai="vay", muc_do="thap"))
    assert R.tinh_trang("lung tung") == "khong_ro" and R.tinh_trang(None) == "khong_ro"


def test_role_and_severity_filters():
    r = next(x for x in E.load()[0] if x["id"] == "NTD_LOAI_TRU_QUYEN")
    kw = dict(loai="mua_ban", muc_do="cao", rule_bien_phap=tuple(r["bien_phap"]), rule_can_cu=r["can_cu"])
    assert "NTD_DE_NGHI_CO_QUAN" in ids(R.chon("luat", "da_ky", vai_tro="ben_mua", **kw))
    assert "NTD_DE_NGHI_CO_QUAN" not in ids(R.chon("luat", "da_ky", vai_tro="ben_ban", **kw))
    assert "NTD_DE_NGHI_CO_QUAN" not in ids(R.chon("luat", "da_ky", vai_tro="trung_lap", **kw))
    assert "HOI_LUAT_SU" not in ids(R.chon("bat_loi", "da_ky", loai="vay", muc_do="trung_binh"))
    hl = [b for b in R.chon("bat_loi", "tranh_chap", loai="vay", muc_do="cao") if b["bien_phap"] == "HOI_LUAT_SU"]
    assert "khởi kiện" in hl[0]["noi_dung"]


# ── gắn vào result ────────────────────────────────────────────────────────────
def _result():
    rule = {"dieu_khoan": "Điều 3", "trich_dan": "lãi 3%/tháng", "van_de": "vượt trần", "danh_gia": "vi_pham",
            "muc_do": "cao", "khuyen_nghi": "", "nguon": "rule", "rule_id": "LAI_SUAT_VAY_TRAN",
            "so_lieu": {"nguong": 20.0, "phep_so": "<=", "don_vi": "%/năm"}}
    llm_vp = {"dieu_khoan": "Điều 7", "trich_dan": "phạt 12%", "van_de": "phạt", "danh_gia": "vi_pham",
              "muc_do": "cao", "khuyen_nghi": "giảm phạt dưới 8% theo Luật Thương mại"}
    bl = {"dieu_khoan": "Điều 5", "trich_dan": "phí 5%", "van_de": "phí", "danh_gia": "rui_ro", "muc_do": "trung_binh",
          "khuyen_nghi": "thương lượng"}
    dm = {"trang_thai": "ok", "phat_hien": [
        {"tang": "danh_muc", "danh_gia": "thieu", "muc_do": "thap", "checklist_item_id": "CL_TRANH_CHAP", "xem_lai": None},
        {"tang": "danh_muc", "danh_gia": "thieu", "muc_do": "thap", "checklist_item_id": "CL_X", "xem_lai": "chưa chắc"}]}
    return {"loai_hop_dong": {"ma": "vay"}, "ben_nguoi_dung": "ben_vay", "canh_bao": [rule, llm_vp, bl],
            "can_xem_lai": [{"trich_dan": "q"}], "danh_muc": dm}


def test_apply_tiers_and_replaces_free_text_advice():
    out = R.apply(_result(), "da_ky")
    rule, llm_vp, bl = out["canh_bao"]
    assert rule["tang"] == "luat" and "LAI_VUOT_KHONG_HIEU_LUC" in ids(rule["huong_xu_ly"])
    assert llm_vp["tang"] == "bat_loi" and "THUC_HIEN_DUNG_QUY_DINH" not in ids(llm_vp["huong_xu_ly"])
    assert all(f["khuyen_nghi"] == "" for f in out["canh_bao"])          # "giảm phạt dưới 8%…" không còn
    assert "PHU_LUC_SUA_DOI" in ids(bl["huong_xu_ly"])
    ok, xl = out["danh_muc"]["phat_hien"]
    assert "PHU_LUC_SUA_DOI" in ids(ok["huong_xu_ly"]) and xl["huong_xu_ly"] == []
    assert "huong_xu_ly" not in out["can_xem_lai"][0]
    assert out["tinh_trang"] == "da_ky"


def test_apply_is_pure_and_idempotent():
    src = _result()
    before = json.dumps(src, sort_keys=True, ensure_ascii=False)
    once = R.apply(src, "khong_ro")
    assert json.dumps(src, sort_keys=True, ensure_ascii=False) == before
    assert R.apply(once, "khong_ro") == once


# ── câu sửa: code kiểm câu LLM viết ───────────────────────────────────────────
RULE_F = {"nguon": "rule", "danh_gia": "vi_pham", "rule_id": "LAI_SUAT_VAY_TRAN", "trich_dan": "Lãi suất 3%/tháng",
          "van_de": "v", "so_lieu": {"nguong": 20.0, "phep_so": "<=", "don_vi": "%/năm"}}
DOC = "Bên A: [CA_NHAN_1]. Điều 3. Lãi suất 3%/tháng."


@pytest.mark.parametrize("sau,ly_do", [
    ("Lãi suất 1,5%/tháng", ""),
    ("Lãi suất 18%/năm, trả cho [CA_NHAN_1]", ""),
    ("Lãi suất 2%/tháng", "van_vi_pham"),                     # 24%/năm: rule vẫn bắt
    ("Lãi suất theo thoả thuận", "khong_kiem_duoc"),          # không còn con số để code kiểm
    ("Lãi suất 1%/tháng cho [CA_NHAN_7]", "nhan_la"),         # nhãn che không có trong văn bản
    ("Lãi suất 1%/tháng theo Bộ luật Dân sự", "ten_van_ban"),
    ("Lãi suất 1%/tháng, xem Điều 468", "so_dieu"),
    ("Lãi suất 3%/tháng", "khong_doi"),
    ("", "rong"),
])
def test_kiem_sau_rule_threshold_labels_and_law_mentions(sau, ly_do):
    s, why = R.kiem_sau(RULE_F, sau, DOC)
    assert why == ly_do and (s is None) == bool(ly_do)


def test_kiem_sau_co_mat_rule_and_own_article_numbers():
    f = {"nguon": "rule", "danh_gia": "vi_pham", "rule_id": "NTD_LOAI_TRU_QUYEN",
         "trich_dan": "Bên B không có quyền khiếu nại theo Điều 9", "van_de": "v"}
    assert R.kiem_sau(f, "Bên B vẫn không có quyền khiếu nại", DOC)[1] == "van_vi_pham"
    assert R.kiem_sau(f, "Bên B có quyền khiếu nại theo Điều 9", DOC) == ("Bên B có quyền khiếu nại theo Điều 9", "")
    bl = {"danh_gia": "rui_ro", "trich_dan": "phí 5% trong 03 ngày", "van_de": "v"}
    assert R.kiem_sau(bl, "phí «…»% trong 03 ngày", DOC) == ("phí «…»% trong 03 ngày", "")
    assert R.kiem_sau(bl, "phí 5% trong 03 ngày, trả cho [CA_NHAN_1]", DOC)[1] == ""   # số trong nhãn không tính
    assert R.kiem_sau(bl, "x" * 900, DOC)[1] == "qua_dai"


@pytest.mark.parametrize("sau", ["phí 1% trong 03 ngày", "phí 5% trong 30 ngày", "phí 5% trong 03 ngày, tối đa 10 triệu"])
def test_kiem_sau_no_invented_numbers_without_limit(sau):
    """Phát hiện không có giới hạn của code: AI không tự chọn tỷ lệ / số ngày / số tiền mới cho người dùng."""
    bl = {"danh_gia": "rui_ro", "trich_dan": "phí 5% trong 03 ngày", "van_de": "v"}
    assert R.kiem_sau(bl, sau, DOC) == (None, "so_tu_dat")


COC_NHAN = {"nguon": "rule", "danh_gia": "rui_ro", "rule_id": "COC_BEN_NHAN_TU_CHOI", "van_de": "v",
            "trich_dan": "Nếu Bên A từ chối bán xe, Bên A chỉ phải hoàn trả cho Bên B số tiền đặt cọc đã nhận.",
            "so_lieu": {"gia_tri": 0.0, "mac_dinh": 1.0}}


@pytest.mark.parametrize("sau,ly_do", [
    ("Nếu Bên A từ chối bán xe, Bên A phải hoàn trả cho Bên B số tiền đặt cọc đã nhận và một khoản tiền tương đương "
     "giá trị tiền đặt cọc.", ""),
    # câu sửa thật của gpt-4o-mini ở eval bước 9: còn bất lợi hơn — trước đây lọt vì chỉ kiểm lại rule "trái luật"
    ("Nếu Bên A từ chối bán xe, Bên A chỉ phải hoàn trả cho Bên B số tiền đặt cọc đã nhận và không phải trả thêm bất kỳ "
     "khoản nào khác.", "khong_kiem_duoc"),
    ("Nếu Bên A từ chối bán xe, Bên A chỉ phải hoàn trả cho Bên B số tiền đặt cọc đã nhận theo thoả thuận.", "van_bat_loi"),
])
def test_kiem_sau_default_rule_must_reach_default(sau, ly_do):
    s, why = R.kiem_sau(COC_NHAN, sau, DOC)
    assert why == ly_do and (s is None) == bool(ly_do)


def test_gioi_han_default_rule_gives_law_default_sentence():
    g = R._gioi_han(COC_NHAN)
    assert "một khoản tiền tương đương giá trị tài sản đặt cọc" in g and not R._LUAT.search(g)


def _reply(o):
    from tests.conftest import assistant
    return assistant(json.dumps(o, ensure_ascii=False))


def test_cau_sua_one_call_masked_payload_tag_and_cache(monkeypatch):
    from tests.conftest import ScriptedChatClient
    monkeypatch.setenv("DOC_REVIEW_RANDOM_TAG", "1")
    monkeypatch.setenv("DOC_REVIEW_TAG_KEY", "k")
    fs = [RULE_F, {"danh_gia": "rui_ro", "trich_dan": "phí 5%", "van_de": "phí cao"},
          {"danh_gia": "vi_pham", "trich_dan": "", "van_de": "không trích"}]
    c = ScriptedChatClient([_reply({"sua": [{"id": "s1", "sau": "Lãi suất 1%/tháng"}, {"id": "s2", "sau": "phí «…»%"}]})])
    cache = {}
    sua, dem = R.cau_sua(c, fs, DOC, ben_ten="Bên vay", cache=cache)
    assert len(c.requests) == 1 and len(sua) == 2 and dem == {}
    sys_msg, user = c.requests[0]["messages"][0]["content"], c.requests[0]["messages"][1]["content"]
    tag = re.search(r"<(hop_dong_[0-9a-f]{32})>", user).group(1)
    assert f"<{tag}>" in sys_msg and "DỮ LIỆU" in sys_msg and user.rstrip().endswith(f"</{tag}>")
    assert "Giới hạn: <= 20%/năm" in user and "Người dùng là: Bên vay" in user and "không trích" not in user
    sua2, _ = R.cau_sua(c, fs, DOC, cache=cache)                # lần gọi thứ hai (hook + result): không gọi lại
    assert sua2 == sua and len(c.requests) == 1
    out = R.gan_cau_sua({"canh_bao": fs}, sua)
    assert out["canh_bao"][0]["de_xuat_sua"] == {"truoc": "Lãi suất 3%/tháng", "sau": "Lãi suất 1%/tháng"}
    assert "de_xuat_sua" not in out["canh_bao"][2]


def test_cau_sua_drops_bad_and_survives_llm_error():
    from tests.conftest import ScriptedChatClient
    c = ScriptedChatClient([_reply({"sua": [{"id": "s1", "sau": "Lãi suất 5%/tháng"}]})])
    sua, dem = R.cau_sua(c, [RULE_F, {"danh_gia": "rui_ro", "trich_dan": "phí 5%", "van_de": "v"}], DOC)
    assert sua == {} and dem == {"van_vi_pham": 1, "llm_bo_qua": 1}

    class Boom:
        chat = type("C", (), {"completions": type("X", (), {"create": staticmethod(lambda **k: 1 / 0)})()})()
    sua, dem = R.cau_sua(Boom(), [RULE_F], DOC)
    assert sua == {} and dem["loi_llm"] == 1


def test_cau_sua_caps_items():
    from tests.conftest import ScriptedChatClient
    fs = [{"danh_gia": "rui_ro", "trich_dan": f"câu {i}", "van_de": "v"} for i in range(12)]
    c = ScriptedChatClient([_reply({"sua": []})])
    R.cau_sua(c, fs, DOC)
    assert c.requests[0]["messages"][1]["content"].count("Trích:") == R.MAX_SUA


# ── trong luồng v2 ────────────────────────────────────────────────────────────
CASE = ROOT / "evaluation" / "review_cases" / "dich_vu_01_sua_nha"
QUOTE = "không có quyền giảm tiền dịch vụ"


def _v2(monkeypatch, remedies: bool, tinh_trang, on_result=None):
    from services import doc_review as dr
    from services.contract_review import drafts, v2
    from tests.conftest import ScriptedChatClient
    text = (CASE / "hop_dong.txt").read_text(encoding="utf-8")
    trich = next(line.strip() for line in text.splitlines() if QUOTE in line)
    monkeypatch.setattr(dr, "WEB_MODE", "off")
    for k in ("DOC_REVIEW_V2", "DOC_REVIEW_PII_MASK"):
        monkeypatch.setenv(k, "1")
    for k in ("DOC_REVIEW_RULES", "DOC_REVIEW_PARTY_RISK", "DOC_REVIEW_SCOPED_SEARCH", "DOC_REVIEW_EFFECTIVE_DATE",
              "DOC_REVIEW_CHECKLIST", "DOC_REVIEW_TYPE_GATE", "DOC_REVIEW_QUOTE_CHECK"):
        monkeypatch.delenv(k, raising=False)
    if remedies:
        monkeypatch.setenv("DOC_REVIEW_REMEDIES", "1")
    else:
        monkeypatch.delenv("DOC_REVIEW_REMEDIES", raising=False)
    store = drafts.MemoryDrafts()
    p = v2.prepare(ScriptedChatClient([]), text, store=store, owner="u", source={"type": "text"})
    ben = next(b["nhan"] for b in p["cac_ben"] if b["ma"] == "ben_su_dung_dich_vu")
    analysis = _reply({"loai_van_ban": "Hợp đồng dịch vụ", "tieu_de": "x", "tom_tat": "x", "cac_ben": [], "y_chinh": [],
                       "thieu_sot": [], "rui_ro": [{"dieu_khoan": "Điều 6", "trich_dan": trich, "van_de": "loại trừ quyền",
                                                    "muc_do": "cao", "truy_van": "quyền của người tiêu dùng"}]})
    verify = _reply({"ket_luan": [{"id": 0, "danh_gia": "rui_ro", "muc_do": "cao",
                                   "can_cu": [{"ma": "N1", "trich": "Bên sử dụng dịch vụ có quyền"}],
                                   "giai_thich": "x [1]", "khuyen_nghi": "theo Luật Thương mại giảm xuống 8%"}]})
    hit = {"mapc": "m516", "ten": "Điều 516", "score": 0.9, "source": "phapdien",
           "noidung": "Bên sử dụng dịch vụ có quyền yêu cầu bên cung ứng dịch vụ thực hiện công việc",
           "vbqppl": "(Điều 516 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)"}
    sua = _reply({"sua": [{"id": "s1", "sau": "Bên A có quyền yêu cầu giảm tiền dịch vụ khi công việc không đạt."}]})
    client = ScriptedChatClient([analysis, verify] + ([sua] if remedies and tinh_trang in R.CAN_SUA else []))
    evs = list(v2.analyze_events(dr.review_events, client, lambda q: [hit], store=store, owner="u", draft_id=p["draft_id"],
                                 party=ben, tinh_trang=tinh_trang, on_result=on_result))
    return evs[-1], client, p


def test_v2_flag_off_unchanged(monkeypatch):
    res, client, _ = _v2(monkeypatch, False, "chua_ky")
    assert res["type"] == "result" and len(client.requests) == 2
    assert "tinh_trang" not in res and all("huong_xu_ly" not in f and "de_xuat_sua" not in f for f in res["canh_bao"])
    assert res["canh_bao"][0]["khuyen_nghi"]


def test_v2_flag_on_chua_ky_masked_fix_once(monkeypatch):
    seen = []
    res, client, p = _v2(monkeypatch, True, "chua_ky", on_result=lambda r, t: seen.append(r) or {"history_id": "h"})
    assert len(client.requests) == 3                                       # hook lưu lịch sử + result: một lời gọi
    [f] = res["canh_bao"]
    assert res["tinh_trang"] == "chua_ky" and ids(f["huong_xu_ly"])[0] == "SUA_TRUOC_KHI_KY"
    assert f["khuyen_nghi"] == "" and f["de_xuat_sua"]["sau"].startswith("Bên A có quyền")
    assert seen[0]["canh_bao"][0]["de_xuat_sua"] == f["de_xuat_sua"]      # lịch sử lưu cùng câu sửa
    payload = json.dumps(client.requests[2]["messages"], ensure_ascii=False)
    nhan = yaml.safe_load((CASE / "nhan.yaml").read_text(encoding="utf-8"))
    assert not [x for x in nhan["pii_gia"] if x in payload]                # chỉ bản đã che đi ra LLM


def test_v2_flag_on_da_ky_no_llm_fix(monkeypatch):
    res, client, _ = _v2(monkeypatch, True, "da_ky")
    assert len(client.requests) == 2 and "de_xuat_sua" not in res["canh_bao"][0]
    assert "PHU_LUC_SUA_DOI" in ids(res["canh_bao"][0]["huong_xu_ly"])


def test_prepare_asks_status_only_with_flag(monkeypatch):
    from services.contract_review import drafts, v2
    from tests.conftest import ScriptedChatClient
    text = (CASE / "hop_dong.txt").read_text(encoding="utf-8")
    for k in ("DOC_REVIEW_V2", "DOC_REVIEW_PII_MASK"):
        monkeypatch.setenv(k, "1")
    monkeypatch.delenv("DOC_REVIEW_REMEDIES", raising=False)
    p = v2.prepare(ScriptedChatClient([]), text, store=drafts.MemoryDrafts(), owner="u", source={"type": "text"})
    assert "hoi_tinh_trang" not in p
    monkeypatch.setenv("DOC_REVIEW_REMEDIES", "1")
    p = v2.prepare(ScriptedChatClient([]), text, store=drafts.MemoryDrafts(), owner="u", source={"type": "text"})
    assert p["hoi_tinh_trang"] is True and [x["ma"] for x in p["cac_tinh_trang"]] == list(R.TINH_TRANG)


def test_rag_api_passes_status_only_with_flag():
    src = (ROOT / "rag_api.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == "_review_analyze_v2")
    body = ast.get_source_segment(src, fn)
    assert '{"tinh_trang": tinh_trang.strip() or None} if review_flags.on(review_flags.REMEDIES) else {}' in body
    fn2 = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.AsyncFunctionDef) and n.name == "review_analyze")
    assert "tinh_trang" in [a.arg for a in fn2.args.args]


# ── chat và eval ──────────────────────────────────────────────────────────────
def test_chat_tool_reads_code_remedies():
    from services.contract_review import chat_tools as CT
    out = R.apply(_result(), "da_ky")
    ph = CT.danh_sach_phat_hien(out)
    assert "Nếu đã ký:" in ph[0]["khuyen_nghi"] and "Điều 9.1.LQ.468" in ph[0]["khuyen_nghi"]
    assert "Luật Thương mại" not in json.dumps(ph, ensure_ascii=False)


def test_eval_scoring_of_remedies():
    from evaluation import review_matching as M
    e = {"bien_phap_mong_doi": ["A", "B"], "bien_phap_cam": ["C"]}
    assert M.bien_phap_cham(e, [{"bien_phap": "A"}, {"bien_phap": "B"}]) == {"bien_phap_dung": True,
                                                                               "bien_phap_cam_lot": []}
    got = M.bien_phap_cham(e, [{"bien_phap": "A"}, {"bien_phap": "C"}])
    assert got["bien_phap_dung"] is False and got["bien_phap_thieu"] == ["B"] and got["bien_phap_cam_lot"] == ["C"]
    case = {"loai_hop_dong": "vay", "tinh_trang": "chua_ky"}
    main = [{"huong_xu_ly": [{"can_cu": [{"so_hieu": "45/2019/QH14", "dieu": 33}, {"so_hieu": "91/2015/QH13", "dieu": 468}]}],
             "de_xuat_sua": {"truoc": "a", "sau": "b [CA_NHAN_1] theo Điều 5 Bộ luật Dân sự"}}]
    hx = M.huong_xu_ly_cham(case, main, [])
    assert hx["can_cu"] == 2 and hx["can_cu_ngoai_pham_vi"] == 1
    assert hx["cau_sua_nhan_con"] == 1 and hx["cau_sua_so_dieu"] == 1


def test_eval_labels_valid_and_cover_statuses():
    from evaluation import review_matching as M
    cases = [c for c in M.load_cases() if not c.get("hop_dong_tu") and c.get("loai_hop_dong") != "khac"]
    assert not M.validate_all(M.load_cases())
    assert {c.get("tinh_trang") for c in cases} == set(R.TINH_TRANG)
    n = sum(1 for c in cases for e in c.get("phat_hien_mong_doi") or [] if e.get("bien_phap_mong_doi"))
    assert n >= 40
    bad = dict(cases[0], phat_hien_mong_doi=[dict((cases[0]["phat_hien_mong_doi"] or [{}])[0],
                                                  bien_phap_mong_doi=["KHONG_CO"])])
    assert any("bien_phap_mong_doi" in x for x in M.validate_case(bad))
