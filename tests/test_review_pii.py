"""Bước 3: che dữ liệu cá nhân (services/contract_review/pii.py, v1_pii.py; 03-thiet-ke.md mục 5)."""
import json
import re
from pathlib import Path

import pytest
import yaml

from evaluation import review_matching as M
from services import doc_review as dr
from services.contract_review import pii, v1_pii
from tests.conftest import ScriptedChatClient, assistant

CASES = Path(__file__).resolve().parents[1] / "evaluation" / "review_cases"

SAMPLE = (
    "HỢP ĐỒNG THUÊ NHÀ\n"
    "BÊN CHO THUÊ (Bên A): Bà Ông Thị Sen, sinh năm 1966, CCCD số 099166004422, địa chỉ số 7 ngách 12/5 đường Mẫu "
    "Đơn, phường Thử, Hà Nội; điện thoại 0905.000.111, email sen.ong.demo@example.com.\n"
    "BÊN THUÊ (Bên B): CÔNG TY TNHH MỘT THÀNH VIÊN MẪU AN\n"
    "Mã số doanh nghiệp: 0399999061. Đại diện: Ông Lục Minh Trí — Giám đốc.\n"
    "Điều 1. Bên A cho Bên B thuê nhà số 7 ngách 12/5 đường Mẫu Đơn, giá 15.000.000 đồng/tháng, từ ngày 01/07/2025.\n"
    "Điều 2. Tiền thuê chuyển vào tài khoản số 0041 0007 77888 của bà Sen. Chậm trả chịu lãi 10%/năm.\n"
    "Điều 3. Bên B giao xe biển số 30K-999.03 làm tài sản bảo đảm; phạt 480000000 đồng nếu vi phạm.\n"
    "BÊN A                                   BÊN B\n"
    "Ông Thị Sen                             Lục Minh Trí\n"
)
SAMPLE_PII = ["Ông Thị Sen", "099166004422", "số 7 ngách 12/5 đường Mẫu Đơn", "0905.000.111", "0905000111",
              "sen.ong.demo@example.com", "MỘT THÀNH VIÊN MẪU AN", "0399999061", "Lục Minh Trí", "0041 0007 77888",
              "30K-999.03"]


def _case_texts():
    for d in sorted(CASES.iterdir()):
        if (d / "hop_dong.txt").exists():
            nhan = yaml.safe_load((d / "nhan.yaml").read_text(encoding="utf-8"))
            yield d.name, (d / "hop_dong.txt").read_text(encoding="utf-8"), nhan.get("pii_gia") or []


# ── pii.mask ──────────────────────────────────────────────────────────────────
def test_masks_every_kind_and_keeps_entity_type():
    m = pii.mask(SAMPLE)
    spy = M.PiiSpy(SAMPLE_PII)
    assert spy.check("x", m.text) == 0, m.text
    kinds = {lab.strip("[]").rsplit("_", 1)[0]: v for lab, v in m.mapping.items()}
    assert kinds["CA_NHAN"] in ("Ông Thị Sen", "Lục Minh Trí")
    assert kinds["DOANH_NGHIEP"] == "CÔNG TY TNHH MỘT THÀNH VIÊN MẪU AN"
    for k in ("CCCD", "SDT", "EMAIL", "MST", "STK", "BIEN_SO", "DIA_CHI"):
        assert k in kinds, k
    assert "Bà [CA_NHAN_1]" in m.text and "Đại diện: Ông [CA_NHAN_2]" in m.text


def test_same_value_same_label_and_given_name_form():
    m = pii.mask(SAMPLE)
    assert m.text.count("[DIA_CHI_1]") == 2 and "[DIA_CHI_2]" not in m.text
    assert m.text.count("[CA_NHAN_1]") == 3            # đầu HĐ, "bà Sen", dòng chữ ký
    assert m.text.count("[CA_NHAN_2]") == 2
    assert m.mapping["[SDT_1]"] == "0905.000.111"
    assert "của bà [CA_NHAN_1]" in m.text


def test_keeps_money_percent_dates_and_article_numbers():
    m = pii.mask(SAMPLE)
    for keep in ("15.000.000 đồng/tháng", "01/07/2025", "10%/năm", "480000000 đồng", "Điều 3", "sinh năm 1966",
                 "phường Thử, Hà Nội"):
        assert keep in m.text, keep


def test_signature_columns_do_not_merge_names():
    flat = re.sub(r"[ \t]+", " ", SAMPLE)               # đã gộp khoảng trắng như prepare_text
    for t in (SAMPLE, flat):
        m = pii.mask(t)
        assert set(pii._dedupe_names(pii._names(t))) == {"ông thị sen", "lục minh trí",
                                                          "công ty tnhh một thành viên mẫu an"}
        assert re.search(r"\n\[CA_NHAN_1\] +\[CA_NHAN_2\]\n", m.text), m.text[-80:]


def test_offsets_map_both_ways():
    m = pii.mask(SAMPLE)
    for o_s, o_e, m_s, m_e, lab in m.spans:
        assert m.text[m_s:m_e] == lab
        assert m.to_original(m_s) == o_s and m.to_original_end(m_e) == o_e
        assert m.to_masked(o_s) == m_s and m.to_masked(o_s + 1) == m_s
    i = m.text.index("Điều 2")
    j = SAMPLE.index("Điều 2")
    assert m.to_original(i) == j and m.to_masked(j) == i
    assert m.to_original(len(m.text)) == len(SAMPLE)


def test_unmask_restores_values_and_tolerates_bare_labels():
    m = pii.mask(SAMPLE)
    back = m.unmask(m.text)
    assert not re.search(r"\[[A-Z_]+_\d+\]", back)
    for v in ("Ông Thị Sen", "099166004422", "0399999061", "30K-999.03"):
        assert v in back
    assert pii.unmask("Bên CA_NHAN_2 vi phạm", m.mapping) == "Bên Lục Minh Trí vi phạm"
    assert pii.unmask("[CA_NHAN_9] không có", m.mapping) == "[CA_NHAN_9] không có"
    obj = {"a": ["[CCCD_1]", {"b": "[MST_1]"}], "n": 3}
    out = pii.unmask_obj(obj, m.mapping)
    assert out == {"a": ["099166004422", {"b": "0399999061"}], "n": 3} and obj["a"][0] == "[CCCD_1]"


def test_plain_text_without_pii_is_unchanged():
    t = "Điều 5. Bên vi phạm chịu phạt 20% giá trị hợp đồng, tổng 2.700.000.000 đồng, trong 30 ngày.\n" * 3
    m = pii.mask(t)
    assert m.text == t and m.mapping == {} and m.spans == []


@pytest.mark.parametrize("cid,text,pii_gia", list(_case_texts()), ids=lambda v: v if isinstance(v, str) and
                         len(v) < 40 else "")
def test_eval_cases_no_fake_pii_left(cid, text, pii_gia):
    for t in (text, dr.prepare_text(text)[0]):
        m = pii.mask(t)
        spy = M.PiiSpy(pii_gia)
        assert spy.check("x", m.text) == 0, (cid, pii.leaked(m.text, pii_gia))


# ── v1_pii: spy trên toàn bộ luồng ────────────────────────────────────────────
ART = {"mapc": "M418", "ten": "Điều 14.1.LQ.418. Thoả thuận phạt vi phạm", "vbqppl": "Điều 418 Bộ luật Dân sự 2015",
       "noidung": "Mức phạt vi phạm do các bên thoả thuận", "score": 0.8, "source": "phapdien"}


def _llm():
    """LLM giả: nhắc lại nhãn bên A và một câu trích chứa nhãn, như mô hình thật hay làm."""
    analysis = {
        "loai_van_ban": "Hợp đồng", "tieu_de": "HĐ", "tom_tat": "[CA_NHAN_1] ký với [CA_NHAN_2].",
        "cac_ben": [{"vai_tro": "Bên A", "ten": "[CA_NHAN_1]"}], "y_chinh": [],
        "rui_ro": [{"dieu_khoan": "Điều 1", "trich_dan": "Bên B", "van_de": "Bất lợi cho [CA_NHAN_2]",
                    "muc_do": "cao", "truy_van": "phạt vi phạm [CA_NHAN_2]"}],
        "thieu_sot": [],
    }
    verify = {"ket_luan": [{"id": 0, "danh_gia": "rui_ro", "muc_do": "trung_binh",
                            "can_cu": [{"mapc": "M418", "trich": "Mức phạt vi phạm do các bên thoả thuận"}],
                            "giai_thich": "[CA_NHAN_2] chịu bất lợi [1].", "khuyen_nghi": "Thương lượng lại [1]."}]}
    return ScriptedChatClient([assistant(json.dumps(analysis, ensure_ascii=False)),
                               assistant(json.dumps(verify, ensure_ascii=False))])


@pytest.mark.parametrize("cid,text,pii_gia", [c for c in _case_texts() if c[2]], ids=lambda v: v if isinstance(v, str)
                         and len(v) < 40 else "")
def test_spy_no_fake_pii_reaches_llm_search_web_or_history(cid, text, pii_gia, monkeypatch, capsys):
    monkeypatch.setattr(dr, "WEB_MODE", "always")
    masked = pii.mask(v1_pii._nfc(text))
    client = _llm()
    spy = M.PiiSpy(pii_gia)
    queries: list[str] = []
    saved: dict = {}

    def search(q):
        queries.append(q)
        return [ART]

    def web(q):
        queries.append(q)
        return []

    def on_result(result, doc_text):
        saved["result"], saved["text"] = json.dumps(result, ensure_ascii=False), doc_text
        return {"history_id": "h1"}

    events = list(v1_pii.review_events(dr.review_events, client, search, text, source={"type": "text"},
                                       on_result=on_result, web_search=web))
    res = events[-1]
    assert res["type"] == "result", res
    payloads = [json.dumps(r["messages"], ensure_ascii=False) for r in client.requests]
    assert len(payloads) == 2 and queries
    for ch, items in (("llm", payloads), ("search", queries), ("history", [saved["text"], saved["result"]]),
                      ("log", [capsys.readouterr().out])):
        for it in items:
            spy.check(ch, it)
    assert spy.summary() == {}, (cid, spy.summary())
    # trình duyệt nhận giá trị thật; lịch sử giữ nhãn
    who = masked.mapping["[CA_NHAN_1]"]
    assert res["cac_ben"][0]["ten"] == who and "[CA_NHAN_1]" in saved["result"]
    assert res["history_id"] == "h1" and res["che_du_lieu"]["so_nhan"]["CA_NHAN"] >= 2


def test_mask_failure_never_sends_original(monkeypatch):
    def boom(_):
        raise RuntimeError("x")
    monkeypatch.setattr(pii, "mask", boom)
    client = ScriptedChatClient([])
    events = list(v1_pii.review_events(dr.review_events, client, lambda q: [], SAMPLE * 2, source={"type": "text"}))
    assert events == [{"type": "error", "message": v1_pii.GENERIC_ERROR}] and client.requests == []


def test_review_endpoint_wires_mask_and_skips_original_file():
    """rag_api không import được trong test (kết nối DB, tải model) → kiểm mã nguồn endpoint bằng AST."""
    import ast
    src = (Path(__file__).resolve().parents[1] / "rag_api.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.walk(ast.parse(src))
              if isinstance(n, ast.AsyncFunctionDef) and n.name == "review_analyze")
    body = ast.get_source_segment(src, fn)
    assert "save_original: bool = Form(default=False)" in body
    i = body.index("review_flags.on(review_flags.PII_MASK)")
    block = body[i:body.index("for ev in events(", i)]
    assert "partial(v1_pii.review_events, doc_review.review_events)" in block
    assert "if not save_original:" in block and "keep_bytes = None" in block


# ── Chủ thể các bên cho bước đối chiếu ────────────────────────────────────────
def test_party_kinds_reads_labels_present_in_text():
    text = "Bên A: Ông [CA_NHAN_1]. Bên B: [DOANH_NGHIEP_1], đại diện Bà [CA_NHAN_2]."
    assert v1_pii.party_kinds([{"vai_tro": "Bên cho vay", "ten": "Ông [CA_NHAN_1]"},
                               {"vai_tro": "Bên vay", "ten": "CA_NHAN_2"}], text) \
        == "Bên cho vay: cá nhân; Bên vay: cá nhân"
    assert v1_pii.party_kinds([{"vai_tro": "Bên bán", "ten": "[DOANH_NGHIEP_1]"},
                               {"vai_tro": "", "ten": "Ông [CA_NHAN_1]"}], text) \
        == "Bên bán: doanh nghiệp; Một bên: cá nhân"


def test_party_kinds_unknown_cases():
    text = "Bên A: Ông [CA_NHAN_1]. Bên B: [BEN_1]."
    # nhãn LLM bịa (không có trong văn bản), nhãn BEN, không nhãn, hai loại trong một bên → "không rõ"
    assert v1_pii.party_kinds([{"vai_tro": "Bên A", "ten": "[DOANH_NGHIEP_9]"},
                               {"vai_tro": "Bên B", "ten": "[BEN_1]"}], text) is None
    assert v1_pii.party_kinds([{"vai_tro": "Bên A", "ten": "Nguyễn Văn A"}], text) is None
    assert v1_pii.party_kinds([], text) is None
    mixed = "Ông [CA_NHAN_1] và [DOANH_NGHIEP_1]"
    assert v1_pii.party_kinds([{"vai_tro": "Bên A", "ten": mixed}, {"vai_tro": "Bên B", "ten": "[CA_NHAN_1]"}],
                              mixed) == "Bên A: không rõ; Bên B: cá nhân"


@pytest.mark.parametrize("flag", ["1", ""])
def test_verify_input_gets_party_kinds_only_with_pii_flag(flag, monkeypatch):
    monkeypatch.setenv("DOC_REVIEW_PII_MASK", flag)
    monkeypatch.setattr(dr, "WEB_MODE", "off")
    text = SAMPLE + "\nBên A: Ông [CA_NHAN_1]."
    client = _llm()
    events = list(dr.review_events(client, lambda q: [ART], text, source={"type": "text"}))
    assert events[-1]["type"] == "result"
    user = client.requests[1]["messages"][-1]["content"]
    if flag:
        assert user.startswith("Loại văn bản: Hợp đồng\nChủ thể các bên: Bên A: cá nhân\n\n{")
    else:   # tắt cờ: đầu vào đối chiếu như trước bước 3
        assert user.startswith("Loại văn bản: Hợp đồng\n\n{") and "Chủ thể" not in user


# ── Địa chỉ không có số nhà, địa chỉ và tên gõ thiếu dạng (soạn thảo bước 4.2) ─────────────────────────────────────────
@pytest.mark.parametrize("cau,ra", [
    ("Địa chỉ: thôn Đoài, xã Yên Bình, tỉnh Thử", "Địa chỉ: [DIA_CHI_1], xã Yên Bình, tỉnh Thử"),
    ("thường trú tại ấp 4, xã Thử Tân, huyện Mẫu", "thường trú tại [DIA_CHI_1], xã Thử Tân, huyện Mẫu"),
    ("Bà Lê Thị Mẫu, xóm Mẫu Hạ, xã Thử Lộc", "Bà [CA_NHAN_1], [DIA_CHI_1], xã Thử Lộc"),
    ("Địa chỉ: tổ dân phố số 5, phường Thử", "Địa chỉ: [DIA_CHI_1], phường Thử"),
    ("Địa chỉ: tổ 5, khu phố 3, phường Thử", "Địa chỉ: [DIA_CHI_1], [DIA_CHI_2], phường Thử"),
    ("nhà đất tại khu phố Tân Lập 2, phường Thử", "nhà đất tại [DIA_CHI_1], phường Thử"),
    ("ĐỊA CHỈ: THÔN ĐOÀI, XÃ YÊN BÌNH", "ĐỊA CHỈ: [DIA_CHI_1], XÃ YÊN BÌNH"),
    ("Địa chỉ: thôn đoài, xã yên bình", "Địa chỉ: [DIA_CHI_1], xã yên bình"),
    ("Địa chỉ: buôn Mẫu Ea, xã Thử Kao", "Địa chỉ: [DIA_CHI_1], xã Thử Kao"),
    ("Địa chỉ: 12 Nguyễn Trãi, phường Thử", "Địa chỉ: [DIA_CHI_1], phường Thử"),
    ("Địa chỉ: số 5B ngõ 10 Láng, phường Thử", "Địa chỉ: [DIA_CHI_1], phường Thử"),
    ("Địa chỉ: số 12 đường Hoa Mai, phường Thử", "Địa chỉ: [DIA_CHI_1], phường Thử"),
])
def test_addresses_without_house_number_are_masked(cau, ra):
    m = pii.mask(cau)
    assert m.text == ra
    assert m.unmask(m.text) == cau


@pytest.mark.parametrize("cau", [
    "Toà án nhân dân khu vực 3, tỉnh Thử có thẩm quyền giải quyết.",
    "Tranh chấp do Tòa án nhân dân huyện Mẫu, tỉnh Thử giải quyết.",
    "Có xác nhận của Uỷ ban nhân dân xã Yên Bình, tỉnh Thử.",
    "Công an xã Thử Tân, huyện Mẫu cấp ngày 01/02/2024.",
    "Giao tiền tại Nhà văn hoá thôn Đoài, xã Yên Bình.",
    "Ban quản lý khu phố 3, phường Thử xác nhận.",
    "Tổ hoà giải thôn Đoài, xã Yên Bình tiến hành hoà giải.",
    "Bên B giữ gìn trật tự, an ninh khu phố, tổ dân phố và nơi cư trú.",
    "Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản có giá trị như nhau.",
    "Bản Hợp đồng này gồm 5 trang.",
    "Tổ 3 người của Bên B thi công, nghiệm thu theo Điều 5.",
    "Bản án số 12, tỉnh Thử ban hành theo Điều 9 của Bộ luật.",
    "Theo quy định của pháp luật, thôn, xóm, ấp không phải cấp hành chính.",
    "TỔ CHỨC CHÍNH TRỊ, TỔ CHỨC CHÍNH TRỊ - XÃ HỘI",                       # bốn câu này lấy từ kho Pháp Điển, bản đầu che nhầm
    "đồng Việt Nam, tổ chức chính trị, tổ chức chính trị - xã hội, tổ chức phi chính phủ",
    "DANH MỤC CHỈ TIÊU THỐNG KÊ CƠ BẢN ÁP DỤNG CHO TUYẾN TỈNH, HUYỆN VÀ XÃ",
    "đã đăng ký thường trú tại Việt Nam: 01 bản chụp; Sổ hộ khẩu",
    "trẻ em thường trú ở thôn đặc biệt khó khăn, xã có điều kiện kinh tế - xã hội khó khăn",
    "Họ và tên: ……………\nĐịa chỉ: ……………\nSố căn cước: ……………",
    "Địa chỉ: ghi theo giấy tờ của từng bên.",
])
def test_agency_names_and_clauses_are_not_masked_as_addresses(cau):
    m = pii.mask(cau)
    assert m.text == cau, m.text


def test_lowercase_name_after_label_is_masked_everywhere():
    m = pii.mask("Họ và tên: lê văn cam\nĐiều 1. Vay tiền.\nÔng/Bà lê văn cam\nHọ và tên: Trần Thị bưởi, sinh năm 1980")
    assert pii.leaked(m.text, ["lê văn cam", "Trần Thị bưởi", "bưởi"]) == []
    assert "Điều 1. Vay tiền." in m.text and "sinh năm 1980" in m.text
    for t in ("Họ và tên: ghi rõ", "Họ và tên: người đại diện"):
        assert pii.mask(t).text == t


# ── Căn hộ, phòng, toà nhà sau chữ "Địa chỉ"; tên có dấu nháy; nhãn trình duyệt đã đặt ──
@pytest.mark.parametrize("goc, che", [
    ("Địa chỉ: căn hộ 1205 toà A chung cư Mẫu, phường Yên Hoà", "Địa chỉ: [DIA_CHI_1], phường Yên Hoà"),
    ("Địa chỉ: P. 301, nhà B2, khu tập thể Mẫu Sơn, phường Thử", "Địa chỉ: [DIA_CHI_1], phường Thử"),
    ("Địa chỉ thường trú: Phòng 1203, Tòa nhà CT5, KĐT Mẫu Mới, phường Thử", "Địa chỉ thường trú: [DIA_CHI_1], phường Thử"),
    ("có địa chỉ tại căn hộ A12.05 chung cư Mẫu phường Thử", "có địa chỉ tại [DIA_CHI_1] phường Thử"),
    ("Địa chỉ: Căn hộ số 5, tầng 3, tháp B, 12 Nguyễn Trãi, quận 1", "Địa chỉ: [DIA_CHI_1], quận 1"),
    ("Họ và tên: H'Hen Niê", "Họ và tên: [CA_NHAN_1]"),
    ("Họ và tên: h'hen niê", "Họ và tên: [CA_NHAN_1]"),
    ("Bà H’Hen Niê ký thay. Bà H'Hen Niê đã đọc.", "Bà [CA_NHAN_1] ký thay. Bà [CA_NHAN_1] đã đọc."),
    ("Ông K'Brôi nhận tiền", "Ông [CA_NHAN_1] nhận tiền"),
])
def test_flats_and_apostrophe_names_are_masked(goc, che):
    assert pii.mask(goc).text == che


@pytest.mark.parametrize("cau", [
    "Địa chỉ: P. 5, Q. 3, TP. Hồ Chí Minh", "Địa chỉ: Phòng Tài chính - Kế hoạch, UBND huyện Mẫu", "Địa chỉ: Toà án nhân dân quận 1", "Địa chỉ: Nhà văn hoá xã Mẫu",
    "Bên A cho Bên B thuê căn hộ 1205 toà A chung cư Mẫu", "Địa chỉ nhận thông báo do hai bên thoả thuận", "Địa chỉ là nơi nhận thông báo. Tầng 1 dùng để kinh doanh.",
    "Phòng 5 dùng để ở, phòng 6 để kho", "Sau đây gọi là 'Bên Cho Vay' và 'Khoản Vay'", "Ban quản lý nhà chung cư thông báo giá dịch vụ",
])
def test_flat_rule_leaves_other_text_alone(cau):
    assert pii.mask(cau).text == cau


def test_labels_set_by_the_browser_are_kept_and_numbering_continues():
    goc = "Họ và tên: [CA_NHAN_1]\nNăm sinh: [NAM_SINH_1]\nHọ và tên: [CA_NHAN_2]\nNgân hàng: [NGAN_HANG_1]\nMục đích vay: trả nợ cho ông Nguyễn Văn Bưởi, CCCD 001180000001, ở [NOI_KY_1]\nÔng/Bà [CA_NHAN_2]"
    m = pii.mask(goc)
    assert m.text == goc.replace("Nguyễn Văn Bưởi", "[CA_NHAN_3]").replace("001180000001", "[CCCD_1]")
    assert m.mapping == {"[CA_NHAN_3]": "Nguyễn Văn Bưởi", "[CCCD_1]": "001180000001"}
    assert m.unmask(m.text) == goc and pii.mask(m.text).text == m.text
    assert m.summary() == {"CA_NHAN": 3, "NAM_SINH": 1, "NGAN_HANG": 1, "NOI_KY": 1, "CCCD": 1}
