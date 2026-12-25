"""Buộc tìm web khi câu hỏi nêu một văn bản mà không kết quả Pháp Điển nào thuộc văn bản đó. Không gọi mô hình."""
import sys
from types import SimpleNamespace

import pytest

import services.agentic_rag as A
from services import ten_van_ban as T
from services.agentic_rag import NAMED_DOC_MISSING, WEB_SEARCH_TOOL_CHOICE, run_agentic_rag_sync, web_verify_reason
from tests.conftest import FakeNeo4jDriver, assistant, tool_call


def PD(de_muc, vbqppl="", score=0.9, ten=""):
    return {"source": "phapdien", "score": score, "tendemuc": de_muc, "vbqppl": vbqppl, "ten": ten}


# Ca lỗi production: 11 kết quả, điểm cao, đều lạc đề
LAC_DE = [PD("Thi hành án dân sự", "(Điều 84 Luật số 26/2008/QH12, có hiệu lực thi hành kể từ ngày 01/07/2009)", 0.81, "Điều 84. Kê biên quyền sở hữu trí tuệ"),
          PD("Sở hữu trí tuệ", "(Điều 3 Luật số 50/2005/QH11, có hiệu lực thi hành kể từ ngày 01/07/2006)", 0.74)] + [PD("Hải quan", "(Điều 75 Luật số 54/2014/QH13)", 0.68)] * 9
DAT = PD("Đất đai", "(Điều 5 Luật số 45/2013/QH13, có hiệu lực thi hành kể từ ngày 01/07/2014)")
DAN_SU = PD("Dân sự", "(Điều 328 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)")
ND100 = PD("Xử lý vi phạm hành chính", "(Điều 6 Nghị định số 100/2019/NĐ-CP, có hiệu lực thi hành kể từ ngày 01/01/2020, có nội dung được sửa đổi bởi Điều 2 Nghị định số 123/2021/NĐ-CP)")


def buoc(cau, kq, viet_lai=None):
    return web_verify_reason(cau, kq, {"vector_search"}, named_in=(cau, viet_lai)) == NAMED_DOC_MISSING


@pytest.mark.parametrize("cau", ["Luật AI thì sao", "luật ai thì sao", "luat ai thi sao", "LUẬT AI THÌ SAO", "đã có luật về AI chưa", "Luật A.I. quy định gì", "Luật Trí tuệ nhân tạo có hiệu lực chưa",
                                 "Luật TTNT có chưa", "luật 134/2025/QH15 nói gì", "134/2025/QH15"])
def test_reported_case_is_forced_despite_high_scores(cau):
    assert web_verify_reason(cau, LAC_DE, {"vector_search"}) is None                        # luật cũ: bỏ lọt vì điểm cao
    assert buoc(cau, LAC_DE)


def test_original_and_rewritten_question_are_both_checked():
    assert buoc("cái đó thì sao", LAC_DE, "Luật Trí tuệ nhân tạo") and buoc("Luật AI thì sao", LAC_DE, "quy định về công nghệ")
    assert buoc("Luật AI thì sao\n\n[Gợi ý truy vấn pháp lý để tra cứu, không thay thế câu hỏi gốc: quy định mới]", LAC_DE)


@pytest.mark.parametrize("cau, kq", [
    ("Luật Đất đai quy định gì về thu hồi đất", DAT), ("luật đất đai thu hồi đất thế nào", DAT), ("luat dat dai thu hoi dat", DAT), ("Luật Đất đai 2013", DAT), ("luật 45/2013/QH13", DAT),
    ("BLDS 2015 về đặt cọc", DAN_SU), ("Bộ luật Dân sự nói gì về đặt cọc", DAN_SU), ("luật thừa kế không có di chúc", DAN_SU), ("Bộ luật dân sự số 91/2015/QH13", DAN_SU),
    ("Nghị định 100/2019/NĐ-CP điều 6", ND100), ("nghị định 100 điều 6", ND100), ("NĐ 100/2019 điều 6", ND100),
    ("luật hôn nhân ly hôn chia tài sản", PD("Hôn nhân và gia đình")), ("Luật HNGĐ về ly hôn", PD("Hôn nhân và gia đình")), ("luật giao thông về nồng độ", PD("Giao thông đường bộ")),
    ("Luật BHXH về thai sản", PD("Bảo hiểm xã hội")), ("luật phòng chống ma tuý", PD("Phòng, chống ma túy")), ("luật chống tham nhũng", PD("Phòng, chống tham nhũng")),
    ("Luật PCCC", PD("Phòng cháy, chữa cháy và cứu nạn, cứu hộ")), ("luật nhà ở", PD("Nhà ở")), ("luật sở hữu trí tuệ", PD("Sở hữu trí tuệ")), ("luật công đoàn", PD("Công đoàn")),
])
def test_document_in_phap_dien_is_not_forced(cau, kq):
    assert T.tim(cau) and not buoc(cau, [*LAC_DE[2:], kq])


@pytest.mark.parametrize("cau, kq", [
    ("Luật Đất đai 2024", DAT), ("luật 31/2024/QH15", DAT),                                 # đúng đề mục nhưng là bản cũ
    ("Nghị định 168/2024/NĐ-CP điều 6", ND100), ("nghị định 123/2021 điều 2", ND100),       # chỉ được nhắc là văn bản sửa đổi
    ("Bộ luật Hình sự về trộm cắp", PD("Tố tụng hình sự")), ("Luật An toàn thông tin mạng", PD("An toàn thực phẩm")), ("nghị định về bảo vệ dữ liệu cá nhân", PD("Bảo vệ môi trường")),
])
def test_near_miss_is_forced(cau, kq):
    assert buoc(cau, [kq])


@pytest.mark.parametrize("cau", [
    "xin chào", "Cảm ơn bạn nhiều nhé!", "Bạn là ai?", "Điều kiện để được kết hôn là gì", "theo luật thì sao", "theo luật con tôi có được hưởng không", "luật ai cũng phải theo à",
    "tôi cần luật sư tư vấn", "vi phạm kỷ luật lao động", "theo quy định của pháp luật về trí tuệ", "sinh viên luật đi làm thêm", "pháp luật Việt Nam cho phép không", "Luật Việt Nam cho phép không",
    "nêu các điều luật liên quan", "luật mới nhất", "làm vậy có đúng luật không", "theo luật công ty phải trả lương không", "quyết định 3 ngày nữa nghỉ việc", "THEO LUẬT CON TÔI ĐƯỢC GÌ", "", None,
])
def test_ordinary_sentences_name_no_document(cau):
    assert T.tim(cau or "") == [] and not buoc(cau, LAC_DE)


def test_no_search_no_force_and_only_once():
    assert web_verify_reason("Luật AI thì sao", [], set(), named_in=("Luật AI thì sao",)) is None
    assert web_verify_reason("Luật AI thì sao", LAC_DE, {"web_search"}, named_in=("Luật AI thì sao",)) is None


def test_reason_does_not_repeat_the_question(capsys):
    noi = A.web_verify_instruction(NAMED_DOC_MISSING)["content"]
    assert "trí tuệ nhân tạo" in noi and "Tìm đúng tên" in noi and "Tìm đúng tên" not in A.web_verify_instruction("lý do khác")["content"]
    assert "Luật AI" not in capsys.readouterr().out


def test_contract_review_rule_is_unchanged():
    from services.doc_review import needs_web
    assert needs_web({"truy_van": "Luật AI", "van_de": "", "trich_dan": "theo Luật AI"}, LAC_DE) is None


def test_agent_forces_web_when_only_the_rewritten_question_names_the_law(fake_retriever, fake_mysql, scripted_client):
    client = scripted_client([assistant(tool_calls=[tool_call("vector_search", {"query": "trí tuệ nhân tạo"}, "c1")]),
                              assistant(tool_calls=[tool_call("web_search", {"query": "Luật Trí tuệ nhân tạo"}, "c2")]), assistant("xong")])
    run_agentic_rag_sync(openai_client=client, retriever=fake_retriever, neo4j_driver=FakeNeo4jDriver(), user_prompt="cái đó thì sao", history=[], rerank_query="Luật Trí tuệ nhân tạo")
    assert client.requests[1]["tool_choice"] == WEB_SEARCH_TOOL_CHOICE and NAMED_DOC_MISSING in client.requests[1]["messages"][-1]["content"]


def test_empty_web_result_tells_the_model_not_to_conclude_there_is_no_law(fake_retriever, fake_mysql, scripted_client, monkeypatch):
    monkeypatch.setitem(sys.modules, "retrieve.tavily_fallback", SimpleNamespace(search_tavily=lambda q, top_k=5: []))
    client = scripted_client([assistant(tool_calls=[tool_call("web_search", {"query": "Luật AI"}, "c1")]), assistant("xong")])
    out = run_agentic_rag_sync(openai_client=client, retriever=fake_retriever, neo4j_driver=FakeNeo4jDriver(), user_prompt="Luật AI thì sao", history=[])
    noi = client.requests[1]["messages"][-1]["content"]
    assert noi == A.WEB_EMPTY and "KHÔNG chứng tỏ luật chưa có" in noi and out["passage_hits"] == []


@pytest.mark.parametrize("tinh_huong", [False, True])
def test_prompt_forbids_claiming_there_is_no_law_before_web_search(tinh_huong):
    p = " ".join(A.agent_system_prompt(situation_mode=tinh_huong).split())
    assert 'KHÔNG KẾT LUẬN "CHƯA CÓ LUẬT"' in p and "khi chưa gọi web_search" in p and 'thì nói "chưa tìm thấy", không khẳng định là chưa có' in p
    assert '"không có quy định xử phạt' not in p


# ── bỏ năm mô hình tự thêm vào câu tìm web ────────────────────────────────────
@pytest.mark.parametrize("tim, cac_cau, ra", [
    ("Luật về trí tuệ nhân tạo Việt Nam 2026", ("Luật AI thì sao", "Luật về trí tuệ nhân tạo"), "Luật về trí tuệ nhân tạo Việt Nam"),
    ("Luật AI năm 2026 Việt Nam", ("Luật AI thì sao", None), "Luật AI Việt Nam"),
    ("Luật AI trong năm 2025, 2026", ("Luật AI thì sao",), "Luật AI ,"),
    ("Luật Đất đai 2024", ("Luật Đất đai 2024 có gì mới", None), "Luật Đất đai 2024"),
    ("Luật Đất đai 2024 2026", ("Luật Đất đai", "Luật Đất đai năm 2024"), "Luật Đất đai 2024"),        # năm ở câu viết lại thì giữ, năm khác thì bỏ
    ("Luật 134/2025/QH15 2026", ("Luật 134/2025/QH15 nói gì",), "Luật 134/2025/QH15 2026"),              # có số hiệu: giữ nguyên cả câu
    ("Luật AI số 134/2025/QH15", ("Luật AI thì sao",), "Luật AI số 134/2025/QH15"),
    ("luật 2026", ("Luật AI thì sao",), "luật 2026"),                                                    # bỏ đi thì không còn gì để tìm
])
def test_year_added_by_the_model_is_dropped(tim, cac_cau, ra):
    assert T.bo_nam_them(tim, cac_cau) == ra


def _tim_web(monkeypatch, fake_retriever, scripted_client, cau, cau_tim, truoc=()):
    ds = []
    monkeypatch.setitem(sys.modules, "retrieve.tavily_fallback", SimpleNamespace(search_tavily=lambda q, top_k=5: ds.append(q) or []))
    client = scripted_client([*truoc, assistant(tool_calls=[tool_call("web_search", {"query": cau_tim}, "w")]), assistant("xong")])
    run_agentic_rag_sync(openai_client=client, retriever=fake_retriever, neo4j_driver=FakeNeo4jDriver(), user_prompt=cau, history=[], rerank_query=cau)
    return ds


def test_agent_drops_the_year_only_when_forced_by_a_named_document(monkeypatch, fake_retriever, fake_mysql, scripted_client):
    tra = [assistant(tool_calls=[tool_call("vector_search", {"query": "x"}, "v")])]
    assert _tim_web(monkeypatch, fake_retriever, scripted_client, "Luật AI thì sao", "Luật AI 2026", tra) == ["Luật AI"]
    assert _tim_web(monkeypatch, fake_retriever, scripted_client, "Luật AI thì sao", "Luật AI 2026") == ["Luật AI 2026"]               # mô hình tự tìm
    assert _tim_web(monkeypatch, fake_retriever, scripted_client, "mức phạt mũ bảo hiểm", "mức phạt mũ 2026", tra) == ["mức phạt mũ 2026"]   # buộc vì lý do khác


# ── Luật nạp thêm từ Công báo: đề mục là "Luật Đất đai", Pháp Điển ghi "Đất đai" ──
def CB(ten, so):
    return {"mapc": f"VB:{so}:D1", "source": "phapdien", "score": 0.9, "tendemuc": f"Luật {ten}", "ten": "Điều 1. Phạm vi điều chỉnh",
            "vbqppl": f"(Điều 1 Luật số {so} theo văn bản hợp nhất số 06/VBHN-VPQH, có hiệu lực thi hành kể từ ngày 01/08/2024)"}


LUAT = {"DD": CB("Đất đai", "31/2024/QH15"), "NO": CB("Nhà ở", "27/2023/QH15"), "BHXH": CB("Bảo hiểm xã hội", "41/2024/QH15"),
        "GT": CB("Trật tự, an toàn giao thông đường bộ", "36/2024/QH15"), "CT": CB("Cư trú", "68/2020/QH14"), "TNCN": CB("Thuế thu nhập cá nhân", "109/2025/QH15"),
        "QLT": CB("Quản lý thuế", "108/2025/QH15"), "AI": CB("Trí tuệ nhân tạo", "134/2025/QH15"), "CC": CB("Công chứng", "46/2024/QH15")}
TEN_LUAT = [
    ("DD", "luật đất đai quy định gì"), ("DD", "luat dat dai quy dinh gi"), ("DD", "Luật Đất đai 2024 về thu hồi đất"), ("DD", "LĐĐ là gì, luật 31/2024/QH15"), ("DD", "Luật ĐĐ 2024 điều 1"),
    ("NO", "luật nhà ở về chung cư"), ("NO", "luat nha o ve chung cu"), ("NO", "Luật Nhà ở 2023"), ("NO", "luật số 27/2023/QH15"),
    ("BHXH", "Luật bảo hiểm xã hội về thai sản"), ("BHXH", "luat bao hiem xa hoi 2024"), ("BHXH", "Luật BHXH mới"), ("BHXH", "luat BHXH ve luong huu"), ("BHXH", "luật bảo hiểm nói gì về lương hưu"),
    ("GT", "luật trật tự, an toàn giao thông đường bộ"), ("GT", "luat trat tu an toan giao thong duong bo"), ("GT", "Luật ATGT"), ("GT", "luat ATGT"), ("GT", "Luật TTATGT đường bộ"),
    ("GT", "luật giao thông về nồng độ cồn"), ("GT", "luat giao thong duong bo"), ("GT", "luật an toàn giao thông"), ("GT", "luật trật tự ATGT đường bộ 2024"),
    ("CT", "luật cư trú 2020"), ("CT", "luat cu tru dang ky tam tru"), ("CT", "luật hộ khẩu mới"), ("CT", "luật tạm trú"), ("CT", "Luật 68/2020/QH14"),
    ("TNCN", "luật thuế thu nhập cá nhân"), ("TNCN", "luat thue thu nhap ca nhan 2025"), ("TNCN", "Luật TNCN"), ("TNCN", "luật thuế TNCN"), ("TNCN", "luat thue TNCN moi"), ("TNCN", "Luật thuế TNCN 2025 giảm trừ"),
    ("QLT", "luật quản lý thuế"), ("QLT", "luat quan ly thue 2025"), ("QLT", "Luật QLT"), ("QLT", "Luật quản lý thuế 108/2025/QH15"),
    ("AI", "luật AI"), ("AI", "luat ai thi sao"), ("AI", "Luật trí tuệ nhân tạo"), ("AI", "luat tri tue nhan tao 2025"), ("AI", "Luật TTNT"),
    ("CC", "luật công chứng"), ("CC", "luat cong chung 2024"), ("CC", "Luật công chứng về di chúc"),
]


@pytest.mark.parametrize("ma, cau", TEN_LUAT)
def test_luat_nap_them_duoc_nhan_theo_ten(ma, cau):
    assert T.tim(cau) and not T.ngoai_ket_qua([cau], [*LAC_DE[2:], LUAT[ma]])
    khac = [h for k, h in LUAT.items() if k != ma]
    assert T.ngoai_ket_qua([cau], khac)                              # chỉ có tám luật kia thì vẫn phải tìm web


@pytest.mark.parametrize("cau, h", [
    ("Luật Đất đai 2013", LUAT["DD"]), ("luật 45/2013/QH13", LUAT["DD"]), ("Luật Đường bộ", LUAT["GT"]), ("luật giao thông đường thủy", LUAT["GT"]), ("luật giao thông đường sắt", LUAT["GT"]),
    ("Luật thuế TNDN", LUAT["TNCN"]), ("Luật thuế GTGT", LUAT["TNCN"]), ("Luật BHYT", LUAT["BHXH"]), ("luật bảo hiểm y tế", LUAT["BHXH"]), ("Luật An toàn thực phẩm", LUAT["GT"]),
    ("Luật ATTP", LUAT["GT"]), ("Luật An toàn thông tin mạng", LUAT["GT"]), ("Luật Sở hữu trí tuệ", LUAT["AI"]), ("Luật Luật sư", PD("Dân sự")),
])
def test_luat_gan_ten_thi_khong_nhan(cau, h):
    assert T.ngoai_ket_qua([cau], [h])


def test_de_muc_luat_su_khong_bi_cat():
    assert not T.ngoai_ket_qua(["Luật Luật sư"], [PD("Luật sư")]) and not T.ngoai_ket_qua(["Luật Luật sư"], [CB("Luật sư", "30/2026/QH16")])
