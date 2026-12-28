"""Luật cũ đã hết hiệu lực, luật thay thế không có trong kho, web không ra gì: câu trả lời không được trình bày luật cũ như luật hiện hành.
Mô hình giả ở đây cố tình trả lời sai (nói luật cũ là hiện hành) để kiểm phần do code bảo đảm. Không gọi API nào."""
import datetime

import pytest

import services.agentic_rag as A
from services.lawdata import status
from tests.conftest import FakeNeo4jDriver, assistant, tool_call
from tests.test_agent_loop import StreamingClient, chunk, tc_delta

CU, MOI = "38/2019/QH14", "108/2025/QH15"
HOI = "Thời hạn nộp hồ sơ khai thuế"
SAI = "Theo quy định hiện hành tại Điều 44 Luật Quản lý thuế 38/2019/QH14, thời hạn là ngày 20 của tháng sau."
NHAC = "Lưu ý về hiệu lực"
_DIEU = {"noidung": "Thời hạn nộp hồ sơ khai thuế", "tenchuong": "", "tendemuc": "Quản lý thuế", "tenchude": "Thuế"}
LUAT_CU = {**_DIEU, "mapc": "cu", "ten": "Điều 44. Thời hạn nộp hồ sơ khai thuế", "vbqppl": f"(Điều 44 Luật số {CU} Quản lý thuế, có hiệu lực từ ngày 01/07/2020)"}
LUAT_MOI = {**_DIEU, "mapc": "moi", "ten": "Điều 13. Khai thuế, tính thuế", "vbqppl": f"(Điều 13 Luật số {MOI} Quản lý thuế, có hiệu lực từ ngày 01/07/2026)"}
SO_CAI = {"so_hieu": CU, "trang_thai": "het_hieu_luc", "hieu_luc_tu": None, "hieu_luc_den": datetime.date(2026, 7, 1), "thay_the_boi": MOI, "nguon": "xac_minh"}
WEB = [{"mapc": "", "ten": f"Luật {MOI}", "noidung": "Nội dung mới", "url": "https://congbao.chinhphu.vn/x"}]


@pytest.fixture
def kho(monkeypatch, fake_retriever, articles, fake_mysql):
    """dat(điều trong kho, kết quả web, dòng sổ cái): dùng tool thật, chỉ thay nguồn dữ liệu."""
    that = status.annotate_hits

    def dat(dieu, web=(), so_cai=SO_CAI):
        articles.update({d["mapc"]: d for d in dieu})
        fake_retriever.fused = [{"mapc": d["mapc"], "score": 0.9} for d in dieu]
        nhan = {"cu": {"trang_thai": "het_hieu_luc", "ghi_chu": f"Văn bản {CU} đã hết hiệu lực.", "van_ban_het": CU,
                       "thay_the_boi": so_cai["thay_the_boi"] or ""}}
        monkeypatch.setattr(status, "status_notes", lambda hits: {h["mapc"]: nhan[h["mapc"]] for h in hits if h["mapc"] in nhan})
        monkeypatch.setattr(A, "annotate_hits", that)
        import sys
        monkeypatch.setattr(sys.modules["retrieve.tavily_fallback"], "search_tavily", lambda q, top_k=5: list(web))
        return fake_retriever
    return dat


def _hoi(retriever, client):
    return A.run_agentic_rag_sync(openai_client=client, retriever=retriever, neo4j_driver=FakeNeo4jDriver(), user_prompt=HOI, history=[])


def _kich_ban(tra_loi=SAI):
    return [assistant(tool_calls=[tool_call("vector_search", {"query": HOI}, "c1")]),
            assistant(tool_calls=[tool_call("web_search", {"query": HOI}, "c2")]), assistant(tra_loi)]


def test_old_law_is_never_presented_as_current_when_nothing_replaces_it(kho, scripted_client):
    client = scripted_client(_kich_ban())
    ra = _hoi(kho([LUAT_CU]), client)["answer"]
    dau, _, than = ra.partition("\n\n")
    assert NHAC in dau and CU in dau and MOI in dau and "đã hết hiệu lực" in dau
    assert "chưa tra được nội dung quy định thay thế" in dau and "không phải quy định đang áp dụng" in dau
    assert than == SAI                                              # lưu ý đứng trước mọi chữ mô hình viết
    # Mô hình cũng được dặn: bị buộc tìm web theo số hiệu mới, và biết web rỗng thì không được coi luật cũ là hiện hành
    assert client.requests[1]["tool_choice"] == A.WEB_SEARCH_TOOL_CHOICE and MOI in client.requests[1]["messages"][-1]["content"]
    web = client.requests[2]["messages"][-1]["content"]
    assert CU in web and "Không được trình bày các văn bản này như quy định hiện hành" in web and "KHÔNG chứng tỏ luật chưa có" in web


def test_streamed_answer_starts_with_the_notice(kho):
    r = kho([LUAT_CU])
    client = StreamingClient([[chunk(tool_calls=[tc_delta(0, id="c1", name="vector_search", args='{"query": "thuế"}')])],
                              [chunk(tool_calls=[tc_delta(0, id="c2", name="web_search", args='{"query": "thuế"}')])],
                              [chunk(SAI[:40]), chunk(SAI[40:])]])
    ev = list(A.agent_events(openai_client=client, retriever=r, neo4j_driver=FakeNeo4jDriver(), user_prompt=HOI, history=[], stream=True))
    chu = [e["text"] for e in ev if e["type"] == "token"]
    assert chu[0].startswith(f"> **{NHAC}") and "".join(chu) == ev[-1]["answer"] and ev[-1]["answer"].count(NHAC) == 1
    assert [e["type"] for e in ev].index("compose") < [e["type"] for e in ev].index("token")


def test_synthesis_turn_also_carries_the_notice(kho, scripted_client):
    client = scripted_client([*_kich_ban()[:2], assistant(SAI)])
    ra = A.run_agentic_rag_sync(openai_client=client, retriever=kho([LUAT_CU]), neo4j_driver=FakeNeo4jDriver(), user_prompt=HOI, history=[], max_iterations=2)
    assert ra["answer"].startswith("> **" + NHAC) and ra["answer"].endswith(SAI)


def test_unknown_replacement_still_gets_the_notice(kho, scripted_client):
    ra = _hoi(kho([LUAT_CU], so_cai={**SO_CAI, "thay_the_boi": None}), scripted_client(_kich_ban()))["answer"]
    assert NHAC in ra and CU in ra.partition("\n\n")[0] and "thay thế bởi" not in ra


def test_no_notice_when_the_new_law_is_in_the_corpus(kho, scripted_client):
    assert _hoi(kho([LUAT_CU, LUAT_MOI]), scripted_client(_kich_ban("Theo Luật 108/2025/QH15.")))["answer"] == "Theo Luật 108/2025/QH15."


def test_no_notice_when_the_web_returns_something(kho, scripted_client):
    assert _hoi(kho([LUAT_CU], web=WEB), scripted_client(_kich_ban("Theo Luật 108/2025/QH15.")))["answer"] == "Theo Luật 108/2025/QH15."


def test_no_notice_for_laws_in_force_or_an_empty_answer(kho, scripted_client):
    assert _hoi(kho([LUAT_MOI]), scripted_client([_kich_ban()[0], assistant("Trả lời.")]))["answer"] == "Trả lời."
    # Mô hình trả rỗng: để trống, nơi gọi báo lỗi dịch vụ như trước, không in riêng câu lưu ý
    assert _hoi(kho([LUAT_CU]), scripted_client([*_kich_ban(""), assistant("")]))["answer"] == ""


def test_several_replacements_one_in_the_corpus_is_enough():
    cu = {"source": "phapdien", "mapc": "cu", "score": 0.9, "hieu_luc": {"van_ban_het": CU, "thay_the_boi": f"1/2025/QH15, {MOI}"}}
    moi = {"source": "phapdien", "mapc": "moi", "score": 0.1, "vbqppl": LUAT_MOI["vbqppl"]}
    assert A.het_chua_co_ban_thay([cu]) == {CU: f"1/2025/QH15, {MOI}"} and A.het_chua_co_ban_thay([cu, moi]) == {}
