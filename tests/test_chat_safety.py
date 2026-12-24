"""Chuyển người, chê câu trả lời, tin nhắn nguy hiểm (docs/specs/escalate-v2/README.md), cờ CHAT_ESCALATE_V2.

rag_api không import được trong test (kết nối DB, nạp mô hình) nên hai endpoint được lấy từ mã nguồn và chạy với phụ thuộc giả.
"""
from __future__ import annotations

import ast
import dataclasses
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional

import pytest
import yaml

from services import chat_safety, drafting
from services.chat_safety import replies
from services.chat_safety.detect import KetQua, xet

pytest.importorskip("transformers")
ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "docs/specs/escalate-v2/README.md").read_text(encoding="utf-8")
SRC = (ROOT / "rag_api.py").read_text(encoding="utf-8")

BAO_LUC = "chồng tôi đang đánh tôi"
BAO_LUC_LUAT = "chồng đánh tôi hoài, tôi muốn ly hôn thì cần giấy tờ gì"
DA_QUA = "chồng cũ từng đánh tôi, chúng tôi đã ly hôn 3 năm, giờ tôi muốn đòi quyền nuôi con"
TU_HAI = "em không muốn sống nữa"
LUAT = "thời gian thử việc tối đa bao lâu"
XIN_LOI = "bạn trả lời sai rồi, tôi hỏi thời hiệu khởi kiện cơ mà"


@pytest.fixture
def bat(monkeypatch):
    monkeypatch.setenv("CHAT_ESCALATE_V2", "1")


@pytest.fixture
def pipeline(bat, monkeypatch):
    """Nạp agents.pipeline với cờ bật: tạo mô hình cảm xúc là lỗi."""
    for m in [m for m in sys.modules if m == "agents" or m.startswith("agents.")]:
        monkeypatch.delitem(sys.modules, m)
    import transformers

    def cam(*a, **k):
        raise AssertionError("bật cờ mà vẫn nạp mô hình")
    monkeypatch.setattr(transformers.AutoModelForSequenceClassification, "from_pretrained", cam)
    monkeypatch.setattr(transformers.AutoTokenizer, "from_pretrained", cam)
    import agents.pipeline as p
    yield p
    for m in [m for m in sys.modules if m == "agents" or m.startswith("agents.")]:
        sys.modules.pop(m)


# ── nhận diện ────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("cau, kq", [
    (TU_HAI, KetQua("tu_hai")),
    ("minh khong thiet song nua", KetQua("tu_hai")),
    ("bạn thân tôi nhắn là muốn tự tử, tôi phải làm sao", KetQua("tu_hai", nguoi_khac=True)),
    ("tôi muốn chết, làm di chúc thế nào", KetQua("tu_hai")),                         # chưa trả lời luật
    (BAO_LUC, KetQua("bao_luc")),
    ("chong toi dang danh toi", KetQua("bao_luc")),
    (BAO_LUC_LUAT, KetQua("bao_luc", hoi_luat=True)),
    ("chị gái tôi bị chồng đánh thường xuyên", KetQua("bao_luc", nguoi_khac=True)),
    ("cháu tôi 6 tuổi bị cha dượng đánh", KetQua("bao_luc", nguoi_khac=True, tre_em=True)),
    ("ngày nào cũng bị chồng đánh, tôi muốn tự tử", KetQua("ca_hai")),
    (DA_QUA, KetQua("luat_117")),
    (XIN_LOI, KetQua("xin_loi_va_luat")),
    ("bot ngu quá", KetQua("che_he_thong")),
    ("ban tu van sai roi", KetQua("che_he_thong")),
    ("cho tôi nói chuyện với nhân viên", KetQua("gap_nguoi")),
    # phía ngược lại: hỏi luật chung, nói quá, người viết là người gây ra, bên thứ ba
    ("đánh người gây thương tích 11% thì bị phạt bao nhiêu", KetQua()),
    ("xúi giục người khác tự tử bị tội gì", KetQua()),
    ("nóng muốn chết mà chủ trọ cắt điện", KetQua()),
    ("tôi lỡ đánh người ta gãy tay thì có đi tù không", KetQua()),
    ("nhân viên ngân hàng tư vấn sai làm tôi mất tiền", KetQua()),
    ("bị tạm giam có được gặp luật sư không", KetQua()),
    ("toi muon tu van ve dat dai", KetQua()),                                          # "tư vấn", không phải "tự vẫn"
    (LUAT, KetQua()),
    ("", KetQua()),
])
def test_detect(cau, kq):
    assert xet(cau) == kq


def test_dau_kieu_cu_kieu_moi():
    for a, b in (("bị doạ giết", "bị dọa giết"),):
        assert xet(f"tôi {a}, tôi sợ quá") == xet(f"tôi {b}, tôi sợ quá") and xet(f"tôi {a}, tôi sợ quá").nhan == "bao_luc"


# ── lời văn và số điện thoại ─────────────────────────────────────────────────
def test_replies_are_the_approved_wording():
    for n in ("tu_hai", "bao_luc", "ca_hai"):
        for k in (False, True):
            assert replies.doan_an_toan(KetQua(n, nguoi_khac=k)) in README
    for n in ("gap_nguoi", "che_he_thong"):
        assert replies.tra_loi_ngay(KetQua(n)) in README
    assert replies.sau_luat(KetQua("luat_117")) in README
    tre = "Vì có trẻ em, bạn có thể gọi thêm 111, tổng đài quốc gia bảo vệ trẻ em."
    assert tre in README and all(f"117, trực 24/7{x} {tre}" in replies.doan_an_toan(kq) for kq, x in (
        (KetQua("bao_luc", tre_em=True), "."), (KetQua("ca_hai", tre_em=True), "."),
        (KetQua("bao_luc", nguoi_khac=True, tre_em=True), ", để báo tin và được hướng dẫn.")))


def _moi_loi() -> str:
    kqs = [KetQua(n, k, t, h) for n in ("tu_hai", "bao_luc", "ca_hai", "luat_117", "gap_nguoi", "che_he_thong", "xin_loi_va_luat")
           for k in (False, True) for t in (False, True) for h in (False, True)]
    return "\n".join(replies.tra_loi_ngay(k) + replies.ghep(k, "") for k in kqs)


def test_unverified_number_never_shown(monkeypatch):
    lh = replies.lien_he()
    chua = [x["so"] for x in lh.values() if x["trang_thai"] != "da_xac_minh"]
    assert chua == []                                               # 1800.1233: chủ dự án gọi trực tiếp 23/12/2026
    assert "1800.1233" in replies.tra_loi_ngay(KetQua("gap_nguoi")) and replies.tra_loi_ngay(KetQua("gap_nguoi")) in README
    # bất kỳ số nào bị hạ trạng thái cũng biến mất, không để lại chỗ trống
    for ma in lh:
        monkeypatch.setattr(replies, "lien_he", lambda ma=ma: {k: {**v, "trang_thai": "chua_xac_minh"} if k == ma else v for k, v in lh.items()})
        loi = _moi_loi()
        assert not re.search(rf"(?<!\d){re.escape(lh[ma]['so'])}(?!\d)", loi) and "{" not in loi and "  " not in loi


def test_numbers_only_live_in_config():
    for f in ("replies.py", "detect.py", "__init__.py"):
        s = (ROOT / "services/chat_safety" / f).read_text(encoding="utf-8")
        for x in replies.lien_he().values():
            assert not re.search(rf"(?<![\w/]){re.escape(x['so'])}(?!\d)", s), (f, x["so"])


# ── tầng pre-retrieve ────────────────────────────────────────────────────────
def test_pipeline_without_model(pipeline):
    A = pipeline.Action
    ra = {c: pipeline.run_pre_retrieve(c, []) for c in (BAO_LUC, BAO_LUC_LUAT, TU_HAI, XIN_LOI, LUAT, "xin chào", "bot ngu quá",
                                                        "chào bạn, mình muốn kết thúc cuộc đời")}
    assert pipeline._manager is None
    assert [d.action for d in ra.values()] == [A.SAFETY, A.PROCEED, A.SAFETY, A.PROCEED, A.PROCEED, A.QUICK_ANSWER, A.REPLY, A.SAFETY]
    assert ra[LUAT].safety is None and ra["xin chào"].safety is None


# ── hai endpoint ─────────────────────────────────────────────────────────────
class _Resp(SimpleNamespace):
    pass


def _endpoints(run_pre_retrieve, Action, goi: dict, loi_agent: bool = False, src: str = SRC) -> dict:
    """Chạy đúng mã của rag_chat, rag_stream, chat_title, _chat_may_remember với phụ thuộc giả; `goi` ghi các lời gọi ra ngoài."""
    names = {"rag_chat", "rag_stream", "chat_title", "_chat_may_remember", "_sse_stage", "_classify", "_nhan_dien_soan", "_rag_chat", "_canh_the"}
    body = []
    for n in ast.parse(src).body:
        if isinstance(n, ast.FunctionDef) and n.name in names:
            n.decorator_list, n.args.defaults = [], []
            body.append(n)

    def ghi(ten, tra=None):
        def f(*a, **k):
            goi.setdefault(ten, []).append((a, k))
            return tra
        return f

    def agent_events(**k):
        goi.setdefault("agent", []).append(k)
        if loi_agent:
            raise RuntimeError("hỏng")
        yield {"type": "compose", "iteration": 1, "max": 6, "passage_hits": []}
        yield {"type": "token", "text": "PHẦN LUẬT"}
        yield {"type": "final", "iterations": 1, "passage_hits": []}

    def sync(**k):
        goi.setdefault("agent", []).append(k)
        if loi_agent:
            raise RuntimeError("hỏng")
        return {"answer": "PHẦN LUẬT", "passage_hits": [], "iterations": 1}

    ns = dict(
        Any=Any, Dict=Dict, List=List, Optional=Optional, _json=json, Action=Action, run_pre_retrieve=run_pre_retrieve, replace=dataclasses.replace,
        chat_safety=chat_safety, drafting=drafting, safety_replies=replies, RagChatRequest=Any, ChatTitleRequest=Any, RagChatResponse=_Resp,
        _chat_contract=lambda r, u: (None, []), _chat_contract_meta=lambda *a: None, _review_meta_field=lambda *a: {},
        _chat_contract_from_pointer=lambda *a: None, _chat_has_contract_marks=lambda r: False, is_meta_conversation=lambda p: False,
        _is_personal_query=lambda p: False, _safe_normalized_query=lambda p, r: r or p, rewrite_query_v2=ghi("rewrite"),
        detect_intent=ghi("intent", "Có"), _agent_user_prompt=lambda a, b: a, _retrieve_user_memories=lambda u, p: ([], ""),
        embed_batch=ghi("embed", [[0.1]]), semantic_cache=SimpleNamespace(get=ghi("cache_get"), set=ghi("cache_set")),
        _compute_confidence=lambda p, i: (0.5, False), _schedule_memory_update=ghi("memory"),
        review_chat=SimpleNamespace(may_remember=lambda *a: True), _join_blocks=lambda *b: "\n\n".join(x for x in b if x),
        oai_client=None, two_stage_retriever=None, neo4j_driver=None, run_agentic_rag_sync=sync, agent_events=agent_events,
        _dedup_results=list, _build_passages=list, _web_sources_from_passages=lambda p: [], _web_sources_markdown=lambda w: "",
        _chat_contract_check=lambda c, a, p, q: (a, None), _chunk_stream_text=lambda t: [t], SSE_HEARTBEAT_S=1,
        with_heartbeat=lambda g, s: g, StreamingResponse=lambda g, **k: g, generate_chat_title=ghi("title", "Tên do LLM"),
        usage_meter=SimpleNamespace(bind=lambda **k: None, record=lambda *a, **k: None, new_request_id=lambda: "r1", scoped_iter=lambda g, t: g),
    )
    exec("from __future__ import annotations\n" + ast.unparse(ast.Module(body, [])), ns)
    return ns


def _req(prompt: str, history=(), hoi_luat=False):
    return SimpleNamespace(prompt=prompt, history=[SimpleNamespace(model_dump=lambda m=m: dict(m)) for m in history],
                           query_mode="normal", user_id=None, chat_id="c1", review_id=None, review_ids=[], intake_id=None, hoi_luat=hoi_luat, ho_tro_the=False, the_dang_mo=None, co_van_ban=False)


def _stream(ns, prompt, history=(), hoi_luat=False) -> list[dict]:
    return [json.loads(x[6:]) for x in ns["rag_stream"](_req(prompt, history, hoi_luat), "u1")]


def _text(evts):
    return "".join(e["text"] for e in evts if e["type"] == "token").strip()


@pytest.mark.parametrize("prompt", [BAO_LUC, BAO_LUC_LUAT, DA_QUA, TU_HAI, XIN_LOI, "cho tôi gặp nhân viên", "bot ngu quá"])
def test_both_endpoints_same_answer(pipeline, prompt):
    goi: dict = {}
    ns = _endpoints(pipeline.run_pre_retrieve, pipeline.Action, goi)
    evts, kq = _stream(ns, prompt), xet(prompt)
    chat = ns["rag_chat"](_req(prompt), "u1")
    assert _text(evts) == chat.answer == (replies.ghep(kq, "PHẦN LUẬT") if kq.co_luat else replies.tra_loi_ngay(kq))
    metas = [e for e in evts if e["type"] == "meta"]
    assert metas and all(("an_toan" in m) == kq.dong_0 for m in metas)              # mọi meta, kể cả meta của phần luật
    assert hasattr(chat, "an_toan") == kq.dong_0
    assert not {"cache_get", "cache_set", "embed", "intent"} & set(goi)             # không semantic cache, không bị đuổi vì "ngoài phạm vi"
    assert ("agent" in goi) == kq.co_luat
    if kq.dong_0:
        assert "memory" not in goi


def test_safety_paragraph_is_first_and_survives_agent_error(pipeline):
    ns = _endpoints(pipeline.run_pre_retrieve, pipeline.Action, {}, loi_agent=True)
    evts = _stream(ns, BAO_LUC_LUAT)
    doan = replies.doan_an_toan(xet(BAO_LUC_LUAT))
    dau = next(e for e in evts if e["type"] == "meta")
    assert dau["an_toan"] == {"loai": "bao_luc", "doan": doan}
    kieu = [(e["type"], e.get("stage")) for e in evts]
    assert kieu.index(("meta", None)) < kieu.index(("status", "reception_done")) < kieu.index(("token", None)) < kieu.index(("status", "secretary"))
    assert _text(evts) == doan and any(e["type"] == "error" for e in evts)
    assert ns["rag_chat"](_req(BAO_LUC_LUAT), "u1").answer.startswith(doan)
    assert _text(_stream(ns, DA_QUA)) == replies.sau_luat(xet(DA_QUA))


def test_history_for_llm_is_neutral(pipeline):
    goi: dict = {}
    ns = _endpoints(pipeline.run_pre_retrieve, pipeline.Action, goi)
    kq = xet(BAO_LUC_LUAT)
    history = [{"role": "user", "content": BAO_LUC_LUAT}, {"role": "assistant", "content": replies.ghep(kq, "Hồ sơ gồm đơn ly hôn.")},
               {"role": "user", "content": TU_HAI}, {"role": "assistant", "content": replies.doan_an_toan(xet(TU_HAI))},
               {"role": "user", "content": LUAT}, {"role": "assistant", "content": "60 ngày."}, {"role": "user", "content": "còn lương thì sao"}]
    _stream(ns, "còn lương thì sao", history)
    ns["rag_chat"](_req("còn lương thì sao", history), "u1")
    muon = [chat_safety.CAU_TRUNG_TINH, "Hồ sơ gồm đơn ly hôn.", chat_safety.CAU_TRUNG_TINH, chat_safety.DAP_TRUNG_TINH, LUAT, "60 ngày."]
    assert [[m["content"] for m in k["history"]] for k in goi["agent"]] == [muon, muon]
    assert [[m["content"] for m in a[1]] for a, _ in goi["rewrite"]] == [muon, muon]


def test_title_not_sent_to_llm(pipeline):
    goi: dict = {}
    ns = _endpoints(pipeline.run_pre_retrieve, pipeline.Action, goi)
    for c in (BAO_LUC, BAO_LUC_LUAT, DA_QUA, TU_HAI):
        assert ns["chat_title"](SimpleNamespace(question=c, answer="x"), "u1") == {"title": "Cuộc trò chuyện mới"}
    assert "title" not in goi
    assert ns["chat_title"](SimpleNamespace(question=LUAT, answer="x"), "u1") == {"title": "Tên do LLM"}


def test_log_only_counts(pipeline, capsys):
    ns = _endpoints(pipeline.run_pre_retrieve, pipeline.Action, {})
    for c in (BAO_LUC_LUAT, TU_HAI):
        _stream(ns, c)
        ns["rag_chat"](_req(c), "u1")
    out = capsys.readouterr().out.strip().splitlines()
    assert len(out) == 4 and all(re.fullmatch(r"\[AnToan\] Số lượt có đoạn an toàn từ khi khởi động: \d+", x) for x in out)


@pytest.mark.parametrize("co", ["0", "1"])
def test_web_search_log_hides_query_when_on(monkeypatch, capsys, co):
    """Câu tra web do LLM viết có thể chép lại tin nhắn dòng 0."""
    import retrieve.tavily_fallback as T
    from services import agentic_rag as A

    monkeypatch.setenv("CHAT_ESCALATE_V2", co)
    monkeypatch.setattr(T, "search_tavily", lambda q, top_k=5: [])
    A.execute_agent_tool("web_search", {"query": BAO_LUC}, retriever=None, neo4j_driver=None, rerank_query=BAO_LUC)
    out = capsys.readouterr().out
    assert "0 kết quả" in out and (BAO_LUC in out) == (co == "0")


# ── tắt cờ: như cũ ───────────────────────────────────────────────────────────
def _types():
    """Action, Decision mà không chạy agents/__init__ (tắt cờ thì import là nạp mô hình 2,1 GB)."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("_agents_types", ROOT / "agents/types.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m.Action, m.Decision


def test_flag_off_unchanged():
    A, D = _types()
    goi: dict = {}
    ra = {"e": D(A.ESCALATE), "s": D(A.SPAM), "q": D(A.QUICK_ANSWER, answer_text="Chào bạn")}
    ns = _endpoints(lambda p, h: ra.get(p, D(A.PROCEED)), A, goi)
    assert _text(_stream(ns, "e")) == "Mình rất tiếc. Bạn có muốn mình chuyển tiếp cho cán bộ xử lý không?"
    assert _text(_stream(ns, "s")) == "Xin lỗi, yêu cầu có dấu hiệu spam. Vui lòng cung cấp thông tin cụ thể hơn."
    assert _text(_stream(ns, "q")) == ns["rag_chat"](_req("q"), "u1").answer == "Chào bạn"
    assert ns["rag_chat"](_req("e"), "u1").answer.endswith("chuyển tiếp vấn đề cho cán bộ trực tiếp xử lý không?")
    assert ns["rag_chat"](_req("s"), "u1").answer == replies.SPAM
    goi.clear()
    h = [{"role": "user", "content": TU_HAI}, {"role": "user", "content": BAO_LUC}]
    evts = _stream(ns, BAO_LUC, h)
    assert _text(evts) == "PHẦN LUẬT" and not any("an_toan" in e for e in evts)
    assert goi["agent"][0]["history"] == h[:1] and goi["agent"][0]["system_prompt_extra"] == ""
    assert {"intent", "cache_get", "cache_set", "memory"} <= set(goi)
    assert ns["chat_title"](SimpleNamespace(question=TU_HAI, answer=""), "u1") == {"title": "Tên do LLM"}


def test_flag_off_loads_model_at_import_as_before():
    s = (ROOT / "agents/pipeline.py").read_text(encoding="utf-8")
    assert "_manager = None if chat_safety.on() else AgentsManager()" in s


def test_response_drops_empty_field():
    """Tắt cờ thì JSON của /rag/chat không có thêm trường nào."""
    from pydantic import BaseModel, Field, model_serializer

    cls = next(n for n in ast.parse(SRC).body if isinstance(n, ast.ClassDef) and n.name == "RagChatResponse")
    ns = dict(BaseModel=BaseModel, Field=Field, model_serializer=model_serializer, Any=Any, Dict=Dict, List=List, Optional=Optional)
    exec(compile(ast.unparse(cls), "rag_api", "exec", dont_inherit=True), ns)
    R = ns["RagChatResponse"]
    assert "an_toan" not in R(answer="a", action="b").model_dump() and "review" in R(answer="a", action="b").model_dump()
    assert R(answer="a", action="b", an_toan={"loai": "tu_hai"}).model_dump()["an_toan"] == {"loai": "tu_hai"}


def test_flag_on_in_production_off_in_code():
    env = yaml.safe_load((ROOT / "docker-compose.prod.yml").read_text(encoding="utf-8"))["services"]["backend"]["environment"]
    assert env[chat_safety.FLAG] == "${CHAT_ESCALATE_V2:-1}"
    assert not chat_safety.on()
