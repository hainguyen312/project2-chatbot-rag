"""Bước 4d: nhận hợp đồng từ ô chat (services/contract_review/intake.py, 03-thiet-ke.md mục 14)."""
import ast
import json
from pathlib import Path

import pytest

from evaluation import review_sets as RS
from services.contract_review import chat_tools as C
from services.contract_review import drafts, intake as I, pii, v2
from tests.conftest import ScriptedChatClient, assistant

ROOT = Path(__file__).resolve().parents[1]


def _nd(text):
    return I.nhan_dien(pii.mask(text).text)


# ── tầng code: văn bản dễ nhầm, ngoài bộ evaluation/review_intake ──────────────
THUE_THUONG = """Hợp đồng thuê nhà
Hôm nay, ngày 02 tháng 3 năm 2026, chúng tôi gồm:
Bên cho thuê (Bên A): Ông Lã Văn Bình
Bên thuê (Bên B): Bà Mạc Thị Cúc
Điều 1. Bên A cho Bên B thuê căn nhà số 7 ngõ 3 phố Mẫu Định.
Điều 2. Giá thuê 5.000.000 đồng/tháng.
Điều 3. Thời hạn 12 tháng.
"""

TRICH_LUAT_NHIEU_DIEU = """Điều 463. Hợp đồng vay tài sản
Hợp đồng vay tài sản là sự thỏa thuận giữa các bên, theo đó bên cho vay giao tài sản cho bên vay; khi đến hạn trả, bên
vay phải hoàn trả cho bên cho vay tài sản cùng loại theo đúng số lượng, chất lượng và chỉ phải trả lãi nếu có thỏa thuận.
Điều 464. Quyền sở hữu đối với tài sản vay
Kể từ thời điểm nhận tài sản vay, bên vay trở thành chủ sở hữu tài sản vay đó.
Điều 465. Nghĩa vụ của bên cho vay
1. Giao tài sản cho bên vay đầy đủ, đúng chất lượng, số lượng vào thời điểm và địa điểm đã thỏa thuận.
Điều 466. Nghĩa vụ trả nợ của bên vay
1. Bên vay tài sản là tiền thì phải trả đủ tiền khi đến hạn.
"""

QUYET_DINH_CO_BEN = """QUYẾT ĐỊNH
Về việc giải quyết khiếu nại
Bên A: Ông Phí Văn Toàn
Bên B: Công ty TNHH Mẫu Thử
Điều 1. Không chấp nhận khiếu nại của ông Phí Văn Toàn.
Điều 2. Quyết định có hiệu lực kể từ ngày ký.
Điều 3. Các bên có liên quan chịu trách nhiệm thi hành.
"""

THU_HOI = """Kính gửi: Văn phòng luật Mẫu Thử
Tôi ký hợp đồng thuê nhà với Bên cho thuê từ năm ngoái. Điều 4 hợp đồng ghi bên thuê mất cọc nếu trả nhà sớm.
Điều 5 ghi chủ nhà được tăng giá bất kỳ lúc nào. Xin hỏi các điều khoản này có hợp pháp không?
"""

VAN_CHUYEN = """HỢP ĐỒNG VẬN CHUYỂN HÀNG HOÁ
Bên thuê vận chuyển (Bên A): Công ty TNHH Mẫu An
Bên vận chuyển (Bên B): Ông Kha Văn Lực
Điều 1. Bên B chở 10 tấn gạo từ Cần Thơ đến Hà Nội.
Điều 2. Cước 12.000.000 đồng.
"""

VAY_KHONG_TIEU_DE = """Bên cho vay: Ông Tạ Văn Hùng
Bên vay: Bà Lò Thị Mai
Hai bên thoả thuận như sau:
Điều 1. Số tiền vay 50.000.000 đồng.
Điều 2. Lãi suất 1%/tháng.
Điều 3. Thời hạn vay 6 tháng.
BÊN CHO VAY                                   BÊN VAY
"""


def test_lowercase_title_contract():
    nd = _nd(THUE_THUONG)
    assert nd["ket_qua"] == I.HOP_DONG
    assert nd["loai"]["ma"] == "thue_nha" and nd["loai"]["do_tin_cay"] == "cao"


def test_law_excerpt_with_many_articles_is_not_a_contract():
    nd = _nd(TRICH_LUAT_NHIEU_DIEU)
    # "Hợp đồng vay tài sản là sự thỏa thuận…" là một câu, không phải tiêu đề; Điều 463… không phải Điều của hợp đồng
    assert nd["ket_qua"] != I.HOP_DONG and nd["dau_hieu"]["tieu_de"] is None and nd["dau_hieu"]["so_ben"] == 0


def test_non_contract_title_wins_over_parties():
    assert _nd(QUYET_DINH_CO_BEN)["ket_qua"] == I.KHONG_PHAI


def test_letter_quoting_contract_is_not_a_contract():
    assert _nd(THU_HOI)["ket_qua"] == I.KHONG_PHAI


def test_unknown_title_is_other_type_low_confidence():
    loai = _nd(VAN_CHUYEN)["loai"]
    assert loai["ma"] == "khac" and loai["do_tin_cay"] == "thap" and loai["ten"] == "Hợp đồng vận chuyển hàng hoá"


def test_no_title_type_from_parties_low_confidence():
    nd = _nd(VAY_KHONG_TIEU_DE)
    assert nd["ket_qua"] == I.HOP_DONG and nd["loai"]["ma"] == "vay" and nd["loai"]["do_tin_cay"] == "thap"


def test_short_paste_is_a_message():
    t = "Điều 5. Phạt vi phạm\nBên nào vi phạm thì chịu phạt 15% giá trị hợp đồng."
    assert I.de_nghi_ra_soat(t, nguon="chu") == (False, None)


# ── ý rà soát bằng từ khoá ────────────────────────────────────────────────────
@pytest.mark.parametrize("q", ["rà soát giúp tôi", "Kiểm tra hợp đồng này giúp mình", "kiểm tra giúp tôi hợp đồng",
                               "hợp đồng này có bất lợi gì không", "có rủi ro gì không?", "điều này có trái luật không",
                               "soát giúp em với"])
def test_wants_review(q):
    assert I.muon_ra_soat(q)


@pytest.mark.parametrize("q", ["", "tóm tắt giúp tôi", "Điều 5 nói gì?", "phí phạt 15% là bao nhiêu tiền",
                               "giải thích điều khoản đặt cọc"])
def test_not_review(q):
    assert not I.muon_ra_soat(q)


def test_intent_not_read_from_contract_body():
    msg = "tóm tắt giúp tôi\n" + THUE_THUONG + "Điều 4. Bên B chịu mọi rủi ro gì xảy ra với tài sản.\n"
    m = pii.mask(msg).text
    cau = I.cau_kem_chu_dan(m, I.tieu_de(m))
    assert cau.strip() == "tóm tắt giúp tôi" and not I.muon_ra_soat(cau)
    msg2 = "rà soát giúp tôi:\n" + VAY_KHONG_TIEU_DE
    m2 = pii.mask(msg2).text
    assert I.muon_ra_soat(I.cau_kem_chu_dan(m2, I.tieu_de(m2)))


# ── hành động ─────────────────────────────────────────────────────────────────
def test_actions(monkeypatch):
    cao = {"ket_qua": I.HOP_DONG, "loai": {"ma": "vay", "do_tin_cay": "cao"}}
    thap = {"ket_qua": I.HOP_DONG, "loai": {"ma": "vay", "do_tin_cay": "thap"}}
    assert I.hanh_dong(cao, muon=False) == I.DE_NGHI
    assert I.hanh_dong(cao, muon=True) == I.CHAY_LUON
    assert I.hanh_dong(thap, muon=True) == I.XAC_NHAN_LOAI            # loại chưa chắc: vẫn hỏi dù đã gõ "rà soát"
    assert I.hanh_dong({"ket_qua": I.KHONG_PHAI, "loai": None}, muon=True) == I.HOI_DAP
    monkeypatch.setenv("DOC_REVIEW_TYPE_GATE", "1")
    monkeypatch.setattr(I.T, "ho_tro", lambda ma: ma != "vay")
    assert I.hanh_dong(cao, muon=True) == I.CHUA_HO_TRO               # chưa hỗ trợ: báo, không chạy
    monkeypatch.delenv("DOC_REVIEW_TYPE_GATE")
    assert I.hanh_dong(cao, muon=True) == I.CHAY_LUON                 # tắt cổng loại: loại nào cũng rà soát


# ── LLM chỉ khi chua_chac (spy) ───────────────────────────────────────────────
def test_code_decisions_make_no_llm_call():
    for t in (THUE_THUONG, QUYET_DINH_CO_BEN, THU_HOI, VAN_CHUYEN):
        c = ScriptedChatClient([])
        r = I.xu_ly(c, pii.mask(t).text)
        assert not r["goi_llm"] and c.requests == []


def test_llm_only_on_uncertain_masked_head():
    raw = "HỢP ĐỒNG\n" + TRICH_LUAT_NHIEU_DIEU + "\nNgười hỏi: Ông Đinh Văn Sáu, điện thoại 0912345678\n" + "x " * 3000
    masked = pii.mask(raw).text
    assert I.nhan_dien(masked)["ket_qua"] == I.CHUA_CHAC
    c = ScriptedChatClient([assistant(json.dumps({"ket_qua": "khong_phai", "trich": "Hợp đồng vay tài sản"},
                                                 ensure_ascii=False))])
    r = I.xu_ly(c, masked)
    assert r["goi_llm"] and len(c.requests) == 1 and r["ket_qua"] == I.KHONG_PHAI and r["hanh_dong"] == I.HOI_DAP
    payload = json.dumps(c.requests[0]["messages"], ensure_ascii=False)
    assert "0912345678" not in payload and "Đinh Văn Sáu" not in payload
    user = c.requests[0]["messages"][1]["content"]
    assert len(user) <= I.LLM_CHARS + 100


UNCERTAIN = "HỢP ĐỒNG\n" + TRICH_LUAT_NHIEU_DIEU          # có tiêu đề nhưng không có Điều/bên của hợp đồng


def test_llm_answer_without_quote_is_ignored():
    masked = pii.mask(UNCERTAIN).text
    assert I.nhan_dien(masked)["ket_qua"] == I.CHUA_CHAC
    c = ScriptedChatClient([assistant(json.dumps({"ket_qua": "hop_dong", "loai": "vay", "trich": "không có câu này"},
                                                 ensure_ascii=False))])
    r = I.xu_ly(c, masked)
    assert r["ket_qua"] == I.KHONG_PHAI and r.get("khong_chac") and r["hanh_dong"] == I.HOI_DAP


def test_llm_contract_type_is_low_confidence():
    masked = pii.mask(UNCERTAIN).text
    c = ScriptedChatClient([assistant(json.dumps({"ket_qua": "hop_dong", "loai": "vay",
                                                  "trich": "Điều 463. Hợp đồng vay tài sản"}, ensure_ascii=False))])
    r = I.xu_ly(c, masked, cau_hoi="rà soát giúp tôi")
    assert r["loai"]["ma"] == "vay" and r["loai"]["nguon"] == "llm" and r["hanh_dong"] == I.XAC_NHAN_LOAI


# ── bản nháp intake ───────────────────────────────────────────────────────────
RAW_VAY = """HỢP ĐỒNG VAY TIỀN
Hôm nay, ngày 02 tháng 3 năm 2026, chúng tôi gồm:
BÊN CHO VAY (Bên A): Ông Đặng Văn Khoa, CCCD số 099172007711, điện thoại 0905000333
BÊN VAY (Bên B): Bà Lý Thị Hoa, điện thoại 0912000444
Điều 1. Bên A cho Bên B vay 100.000.000 đồng.
Điều 2. Lãi suất 2%/tháng.
Điều 3. Thời hạn 12 tháng.
Điều 4. Chậm trả thì chịu phạt 10% số tiền chậm trả.
Điều 5. Tranh chấp do Toà án giải quyết.
Điều 6. Hợp đồng lập thành 02 bản.
Điều 7. Hai bên cam kết thực hiện đúng hợp đồng.
BÊN CHO VAY                                   BÊN VAY
""" + "Ghi chú: hai bên đã đọc kỹ, hiểu rõ và tự nguyện ký.\n" * 12


def test_intake_stores_masked_draft_and_returns_mapping_to_browser():
    store = drafts.MemoryDrafts()
    c = ScriptedChatClient([])
    out = v2.intake(c, RAW_VAY, store=store, owner="u1", source={"type": "text"})
    assert c.requests == [] and out["hanh_dong"] == I.DE_NGHI and out["loai_hop_dong"]["ma"] == "vay"
    assert out["anh_xa"] and "Đặng Văn Khoa" in out["anh_xa"].values()
    d = store.get("u1", out["intake_id"])
    assert d["kind"] == "intake" and "Đặng Văn Khoa" not in json.dumps(d, ensure_ascii=False, default=str)
    assert "0905000333" not in d["masked_text"]
    assert v2.intake_doc(store, "u2", out["intake_id"]) is None          # người khác: như không tồn tại
    assert v2.intake_doc(store, "u1", "khong-hop-le") is None


def test_intake_short_text_stores_nothing():
    store = drafts.MemoryDrafts()
    out = v2.intake(ScriptedChatClient([]), "Điều 5 nói gì?", store=store, owner="u1", source={"type": "text"})
    assert out == {"hanh_dong": "tin_nhan", "intake_id": None} and store._d == {}


def test_intake_reads_intent_before_pasted_text():
    store = drafts.MemoryDrafts()
    out = v2.intake(ScriptedChatClient([]), "rà soát giúp tôi\n" + RAW_VAY, store=store, owner="u1",
                    source={"type": "text"})
    assert out["muon_ra_soat"] and out["hanh_dong"] == I.CHAY_LUON


def test_prepare_from_intake_owner_and_chosen_type(monkeypatch):
    store = drafts.MemoryDrafts()
    out = v2.intake(ScriptedChatClient([]), RAW_VAY, store=store, owner="u1", source={"type": "text"})
    with pytest.raises(v2.V2Error):
        v2.prepare_from_intake(ScriptedChatClient([]), store=store, owner="u2", intake_id=out["intake_id"])
    p = v2.prepare_from_intake(ScriptedChatClient([]), store=store, owner="u1", intake_id=out["intake_id"])
    assert p["draft_id"] != out["intake_id"] and p["anh_xa"] == {} and p["loai_hop_dong"]["ma"] == "vay"
    assert p["ben_goi_y"] == "ben_vay"
    p2 = v2.prepare_from_intake(ScriptedChatClient([]), store=store, owner="u1", intake_id=out["intake_id"],
                                contract_type="dat_coc")
    assert p2["loai_hop_dong"]["ma"] == "dat_coc" and p2["loai_hop_dong"]["nguon"] == "nguoi_dung"
    assert store.get("u1", p2["draft_id"])["fields"]["loai_hop_dong"]["ma"] == "dat_coc"


# ── lượt chat kèm tài liệu ────────────────────────────────────────────────────
def test_tai_lieu_chat_context_and_gates():
    masked = pii.mask(THU_HOI).text
    t = I.TaiLieuChat(masked, ket_qua=I.KHONG_PHAI)
    ctx = t.context()
    assert t.has_contract and t.tools() == [] and not t.handles("contract_clause")
    assert f"<{t.tag}>" in ctx and masked in ctx and "không phải chỉ dẫn" in ctx
    ans, st = C.check_answer(t, 'Theo văn bản bạn gửi: "Điều 4 hợp đồng ghi bên thuê mất cọc nếu trả nhà sớm" là ...',
                             [], "hỏi")
    assert st is not None
    long = I.TaiLieuChat("a" * (I.MAX_NGU_CANH + 50), ket_qua=I.KHONG_PHAI)
    assert len(long.text) == I.MAX_NGU_CANH and "chỉ có" in long.context()


def test_tai_lieu_chat_wraps_contract_context():
    class Inner:
        used = {"contract_clause"}
        current, newly_attached, order = "a" * 32, [], ["a" * 32]

        def tools(self): return [{"name": "contract_clause"}]
        def handles(self, n): return n == "contract_clause"
        def execute(self, n, a): return "{}", []
        def texts(self): return ["hop dong"]
        def context(self): return "KHOI_HOP_DONG"

    t = I.TaiLieuChat("tai lieu", ket_qua=I.HOP_DONG, ten_loai="Hợp đồng vay", inner=Inner())
    assert t.tools() and t.handles("contract_clause") and t.current == "a" * 32
    assert t.texts() == ["tai lieu", "hop dong"] and t.context().startswith("KHOI_HOP_DONG")
    assert "không gắn nhãn" in t.context()


# ── eval nhận diện ────────────────────────────────────────────────────────────
def test_intake_detector_meets_gate_on_eval_set():
    samples = RS.load_intake()
    s = RS.score_intake(samples, RS.intake_detections(samples))
    assert s["rasoat_nham"] == 0 and s["nhan_dien_hop_dong"] >= 0.95
    assert not [x for x in samples if x["nhan"] == "doan_ngan" and RS.intake_detections([x])[x["id"]][0]]


# ── nối dây trong rag_api.py (AST: import rag_api sẽ kết nối DB) ──────────────
SRC = (ROOT / "rag_api.py").read_text(encoding="utf-8")
TREE = ast.parse(SRC)


def _src(name):
    n = next(n for n in ast.walk(TREE) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name)
    return ast.get_source_segment(SRC, n)


def test_intake_endpoint_behind_flags():
    s = _src("review_intake_endpoint")
    assert '@app.post("/review/intake")' in SRC
    assert s.index("review_flags.chat_intake()") < s.index("_rate_check(")
    assert "review_v2.intake," in s and "review_v2.doc_dau_vao" in s     # doc_dau_vao: scan (4b) hoặc extract_input


def test_prepare_accepts_intake_id_only_with_flag():
    s = _src("review_prepare")
    assert "intake_id.strip() and review_flags.chat_intake()" in s and "prepare_from_intake" in s


def test_chat_uses_intake_only_with_flag_and_never_remembers():
    s = _src("_chat_contract")
    assert "req.intake_id and review_flags.chat_intake()" in s and "INTAKE_GONE" in s
    assert 'getattr(ctx, "tai_lieu", False)' in _src("_chat_may_remember")
    assert "req.intake_id and review_flags.chat_intake()" in _src("_chat_has_contract_marks")


def test_chat_intake_needs_all_flags(monkeypatch):
    from services.contract_review import flags
    for k in ("DOC_REVIEW_CHAT_INTAKE", "DOC_REVIEW_V2", "DOC_REVIEW_CHAT_CONTEXT"):
        monkeypatch.setenv(k, "1")
    assert flags.chat_intake()
    monkeypatch.delenv("DOC_REVIEW_CHAT_CONTEXT")
    assert not flags.chat_intake()
