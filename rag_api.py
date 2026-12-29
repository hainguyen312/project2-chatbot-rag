import asyncio
import os
import re
import tempfile
import time
import uuid as _uuid
from dataclasses import replace
from typing import Any, Dict, List, Literal, Optional

import firebase_admin
from dotenv import load_dotenv
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi import FastAPI, UploadFile, File
from firebase_admin import auth as fb_auth, credentials, storage as fb_storage
from openai import OpenAI
from pydantic import BaseModel, Field, model_serializer
import json as _json

# Nạp .env trước khi import các module khác
load_dotenv()

_FIREBASE_CRED   = os.getenv("FIREBASE_CRED_PATH", "firebase-credentials.json")
_FIREBASE_BUCKET = (os.getenv("FIREBASE_STORAGE_BUCKET") or "").strip()

# ── Init Firebase ─────────────────────────────────────────────────────────────
if not firebase_admin._apps:
    if _FIREBASE_CRED and os.path.exists(_FIREBASE_CRED):
        if not _FIREBASE_BUCKET:
            try:
                with open(_FIREBASE_CRED, encoding="utf-8") as _f:
                    _pid = (_json.load(_f).get("project_id") or "").strip()
                if _pid:
                    _FIREBASE_BUCKET = f"{_pid}.firebasestorage.app"
            except Exception:
                _FIREBASE_BUCKET = ""
        cred = credentials.Certificate(_FIREBASE_CRED)
        opts = {"storageBucket": _FIREBASE_BUCKET} if _FIREBASE_BUCKET else None
        firebase_admin.initialize_app(cred, opts)
        print(f"[Firebase] Initialized — bucket: {_FIREBASE_BUCKET or '(none)'}")
    else:
        print("[Firebase] Bỏ qua init — thiếu credentials hoặc bucket")

from agents.pipeline import Action, run_pre_retrieve
from agents.quick_agent import is_meta_conversation
from retrieve.build_graph import GraphRAGRetriever, get_neo4j
from services import chat_safety
from services.chat_safety import replies as safety_replies
from services import drafting
from retrieve.two_stage_search import client, collection
from services.agentic_rag import (
    RAG_AGENT_TOOLS,
    agent_events,
    execute_agent_tool,
    run_agentic_rag_sync,
)
from services.utils import (
    client as oai_client,
    detect_intent,
    embed_batch,
    rewrite_query_v2,
)
from services.semantic_cache import semantic_cache
from services import health as health_checks
from services import usage_cap
from services import usage_meter
from services import rate_limit
from services.sse import with_heartbeat
from services import auth_guard
from services.chat_title import generate_title as generate_chat_title
from services.memory_manager import MemoryManager
from services.roles import RoleStore

app = FastAPI(title="RAG Backend API", version="1.0.0")

# Chỉ Next.js (biết BACKEND_SHARED_SECRET) gọi được backend — services/internal_secret.py
from services.internal_secret import InternalSecretMiddleware  # noqa: E402

app.add_middleware(InternalSecretMiddleware, secret=os.getenv("BACKEND_SHARED_SECRET", ""))


# ── Xác thực ─────────────────────────────────────────────────────────────────
def require_login(authorization: Optional[str] = Header(default=None)) -> str:
    """Dependency cho MỌI endpoint gọi LLM: bắt buộc Firebase ID token, trả uid (khách bị chặn).
    Đặt trước khi định nghĩa endpoint — xem tests/test_llm_auth_wiring.py."""
    try:
        return auth_guard.require_uid(authorization, fb_auth.verify_id_token)
    except auth_guard.AuthError as e:
        raise HTTPException(status_code=e.status, detail=e.detail)


# Trần chung số câu hỏi/ngày cho cả hệ thống (DAILY_QUESTION_CAP, mặc định 300; 0 = tạm dừng).
daily_cap = usage_cap.DailyCap(lambda: _mysql_connect(), usage_cap.cap_from_env())
print(f"[UsageCap] Trần câu hỏi/ngày: {daily_cap.cap}")

# Rate limit theo user + IP (RATE_LIMIT_<LOẠI>_USER/IP) — services/rate_limit.py
rate_limiter = rate_limit.RateLimiter(rate_limit.rules_from_env())


def client_ip(request: Request) -> str:
    """IP người dùng: Next.js gửi X-Client-IP (lấy từ CF-Connecting-IP do Cloudflare đặt).
    Backend chỉ nhận request từ frontend trong mạng nội bộ (bước 5e: kèm shared secret)."""
    ip = (request.headers.get("x-client-ip") or "").strip()
    if ip:
        return ip[:64]
    return request.client.host if request.client else ""


def _rate_check(kind: str, uid: str, request: Request) -> None:
    wait = rate_limiter.check(kind, uid, client_ip(request))
    if wait:
        raise HTTPException(status_code=429, detail=rate_limit.MESSAGE.format(seconds=wait),
                            headers={"Retry-After": str(wait)})


def tts_access(request: Request, uid: str = Depends(require_login)) -> str:
    _rate_check("tts", uid, request)
    return uid


def stt_access(request: Request, uid: str = Depends(require_login)) -> str:
    _rate_check("stt", uid, request)
    return uid


def title_access(request: Request, uid: str = Depends(require_login)) -> str:
    _rate_check("title", uid, request)
    return uid


async def _chat_message(request: Request) -> tuple:
    """(tin nhắn, đã bấm nút hỏi luật) của lượt chat, để biết lượt có cần đoạn an toàn không trước khi trừ lượt hỏi.
    Chỉ đọc khi bật cờ CHAT_ESCALATE_V2; endpoint khác (rà soát, tải file) → (None, False)."""
    if not chat_safety.on() or not request.url.path.startswith("/rag/"):
        return None, False
    try:
        body = await request.json()                  # Starlette giữ lại body đã đọc
        return str(body.get("prompt") or "").strip(), body.get("hoi_luat") is True
    except Exception:
        return None, False


def question_quota(request: Request, uid: str = Depends(require_login), tin: tuple = Depends(_chat_message)) -> str:
    """Dependency cho endpoint ĐẶT CÂU HỎI (chat, stream, rà soát): đăng nhập → rate limit
    (user + IP) → trần chung/ngày. Rate limit trước để spam không tiêu trần chung.
    Vượt → 429 kèm thông điệp, không gọi LLM; không đếm được (MySQL lỗi) → 503.
    Cờ CHAT_ESCALATE_V2: lượt chỉ có đoạn an toàn thì không trừ; hết lượt vẫn hiện đoạn an toàn (_safety_only)."""
    _rate_check("question", uid, request)
    if chat_safety.khong_tru_luot(*tin):
        return uid
    try:
        daily_cap.consume()
    except usage_cap.CapExceeded:
        raise chat_safety.het_luot(*tin, usage_cap.CAP_MESSAGE) or HTTPException(status_code=429, detail=usage_cap.CAP_MESSAGE)
    except usage_cap.CapUnavailable:
        raise (chat_safety.het_luot(*tin, usage_cap.UNAVAILABLE_MESSAGE)
               or HTTPException(status_code=503, detail=usage_cap.UNAVAILABLE_MESSAGE))
    return uid


@app.exception_handler(chat_safety.HetLuot)
def _safety_only(request: Request, e: chat_safety.HetLuot):
    """Hết lượt hỏi mà tin nhắn cần đoạn an toàn: trả đoạn đó và thông báo hết lượt, không chạy endpoint nên không gọi LLM."""
    chat_safety.dem_dong_0()
    if not request.url.path.endswith("/stream"):
        return JSONResponse(RagChatResponse(action="safety", answer=e.tra_loi, **chat_safety.truong_meta(e.kq)).model_dump())
    evts = ({"type": "meta", "action": "safety", "passages": [], **chat_safety.truong_meta(e.kq, e.doan)},
            {"type": "token", "text": e.tra_loi}, {"type": "done"})
    return StreamingResponse((f"data: {_json.dumps(x, ensure_ascii=False)}\n\n" for x in evts), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ── Memory Manager (long-term memory cho user) ────────────────────────────────
MEMORY_ENABLED = os.getenv("MEMORY_ENABLED", "1").strip() in ("1", "true", "True", "yes")
MEMORY_TOP_K_API = int(os.getenv("MEMORY_TOP_K", "5"))
memory_manager: Optional[MemoryManager] = None
if MEMORY_ENABLED:
    try:
        memory_manager = MemoryManager(
            openai_client=client,
            mongo_uri=os.getenv("MONGODB_URI", ""),
            milvus_host=os.getenv("MILVUS_HOST", "localhost"),
            milvus_port=os.getenv("MILVUS_PORT", "19530"),
        )
        print("[Memory] MemoryManager initialized")
    except Exception as e:
        print(f"[Memory] Khởi tạo thất bại — tắt memory: {e}")
        memory_manager = None
else:
    print("[Memory] MEMORY_ENABLED=0 — bỏ qua khởi tạo MemoryManager")

neo4j_driver = get_neo4j()
two_stage_retriever = GraphRAGRetriever(
    neo4j_driver=neo4j_driver,
    milvus_collection=collection,
    openai_client=client,
)
_graph_stats = two_stage_retriever.graph_stats()
if _graph_stats.get("dieu"):
    print("[Neo4j] Đồ thị: " + ", ".join(f"{k}={v:,}" for k, v in _graph_stats.items()))
else:
    print("[Neo4j] ⚠️  Đồ thị RỖNG hoặc không kết nối được — dẫn chiếu/khoản/mở rộng đồ thị bị tắt, "
          "nội dung điều đọc từ MySQL. Build: python -m retrieve.build_graph")

# BM25 lexical index (hybrid search): load/build nền để request đầu không phải chờ
import threading  # noqa: E402
from retrieve.lexical_bm25 import get_bm25  # noqa: E402

threading.Thread(target=get_bm25, name="bm25-warmup", daemon=True).start()

# Agentic RAG — OpenAI function tools (bản đầy đủ trong services/agentic_rag.py)
TOOLS = RAG_AGENT_TOOLS


# ── Pydantic models ───────────────────────────────────────────────────────────
class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class RagChatRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    history: List[ChatMessage] = Field(default_factory=list)
    query_mode: Literal["normal", "situation"] = "normal"
    user_id: Optional[str] = None   # định danh người dùng để cá nhân hóa memory
    chat_id: Optional[str] = None   # để audit nguồn fact
    # Cờ DOC_REVIEW_CHAT_CONTEXT (bước 4c): hợp đồng đang nói tới + các hợp đồng đã gắn vào cuộc trò chuyện (cũ → mới).
    # Mỗi lượt backend kiểm lại chủ sở hữu; cờ tắt → bỏ qua.
    review_id: Optional[str] = None
    review_ids: List[str] = Field(default_factory=list)
    # Cờ DOC_REVIEW_CHAT_INTAKE (bước 4d): tài liệu gửi từ ô chat (bản nháp đã che của /review/intake) làm ngữ cảnh
    # cho lượt này. Mã của người khác hoặc đã hết hạn → 404.
    intake_id: Optional[str] = None
    # Cờ CHAT_ESCALATE_V2: người dùng bấm [Tôi đang hỏi về pháp luật] dưới đoạn an toàn, prompt là đúng tin nhắn đó.
    hoi_luat: bool = False
    # Cờ DRAFTING (docs/specs/drafting-v1): trình duyệt hiện được sự kiện draft; thẻ soạn đang mở {id, the, loai, luot, ung_vien},
    # không có giá trị nào của thẻ. Sai dạng thì coi như không có thẻ.
    ho_tro_the: bool = False
    the_dang_mo: Optional[Any] = None
    co_van_ban: bool = False       # đoạn chat có thẻ điền hoặc văn bản đang soạn: agent không được nói là đã đổi nó (drafting/khong_doi.py)


class RagChatResponse(BaseModel):
    answer: str
    action: str
    normalized_query: Optional[str] = None
    sources: List[Dict[str, str]] = Field(default_factory=list)
    passages: List[Dict[str, Any]] = Field(default_factory=list)
    confidence_score: float = 0.0
    hallucination_warning: bool = False
    cache_hit: bool = False
    memories_used: List[Dict[str, Any]] = Field(default_factory=list)
    review: Optional[Dict[str, Any]] = None   # bước 4c: {review_id, review_ids_moi, review_ids_mat, kiem_trich}
    an_toan: Optional[Dict[str, Any]] = None  # cờ CHAT_ESCALATE_V2: {loai} khi lượt có đoạn an toàn; không có thì bỏ hẳn trường
    draft: Optional[Dict[str, Any]] = None    # cờ DRAFTING: thẻ soạn thảo, cùng nội dung với sự kiện draft của /rag/stream
    soan_loai: Optional[str] = None           # cờ DRAFTING: câu hỏi về loại văn bản soạn được

    @model_serializer(mode="wrap")
    def _bo_truong_trong(self, handler):
        d = handler(self)
        for k in ("an_toan", "draft", "soan_loai"):
            if d.get(k) is None:
                d.pop(k, None)
        return d


class FeedbackRequest(BaseModel):
    chat_id: str
    msg_idx: int
    rating: Literal["up", "down"]


# ── Memory helpers ────────────────────────────────────────────────────────────
def _classify(req: "RagChatRequest", prompt: str, history: List[Dict[str, Any]]):
    """run_pre_retrieve, cộng nút hỏi luật: lượt chỉ có đoạn an toàn mà người dùng đã bấm nút thì trả lời luật."""
    d = run_pre_retrieve(prompt, history)
    if d.action == Action.SAFETY and req.hoi_luat:
        return replace(d, action=Action.PROCEED, answer_text=None, sentiment="neutral", safety=chat_safety.bam_hoi_luat(d.safety))
    return d


def _nhan_dien_soan(req: "RagChatRequest", prompt: str, uid: str):
    """Yêu cầu soạn thảo, xét trước run_pre_retrieve. None: tắt cờ, ngoài DRAFTING_USERS hoặc không áp dụng, chat chạy như cũ."""
    return drafting.nhan_dien(prompt, uid=uid, ho_tro_the=req.ho_tro_the, the=req.the_dang_mo, hoi_luat=req.hoi_luat, client=oai_client,
                              chat_co_hop_dong=bool(req.review_id or req.review_ids or req.intake_id))


def _canh_the(req: "RagChatRequest", uid: str) -> bool:
    """Đoạn chat có thẻ hoặc văn bản, và người này được soạn."""
    return req.co_van_ban is True and drafting.flags.cho(uid)


def _safe_normalized_query(prompt: str, rewritten: Optional[str]) -> str:
    """Bảo vệ rewrite_query: nếu LLM rewrite ra quá ngắn / vô nghĩa, fallback prompt gốc.

    Trường hợp gặp khi user gửi câu giới thiệu + hỏi capability (vd: "tôi là X, bạn
    làm gì được"), LLM rewrite cố ép thành topic pháp lý và trả về 1 từ rỗng nghĩa.
    """
    r = (rewritten or "").strip()
    if not r:
        return prompt
    # Bắt error message từ rewrite_query_v2 khi exception
    if r.startswith("Lỗi") or r.startswith("Error") or "Chưa cấu hình" in r:
        return prompt
    # < 2 từ hoặc < 6 ký tự được coi là quá ngắn để search hữu ích
    if len(r) < 6 or len(r.split()) < 2:
        return prompt
    return r


def _retrieve_user_memories(user_id: Optional[str], query: str) -> tuple[List[Dict[str, Any]], str]:
    """Lấy memory của user + format thành đoạn text gắn vào system prompt.

    Bọc try/except: lỗi Milvus/Mongo KHÔNG được làm chết request chính.
    """
    if not memory_manager or not user_id or not query:
        return [], ""
    try:
        mems = memory_manager.retrieve_memories(user_id, query, top_k=MEMORY_TOP_K_API)
        return mems, memory_manager.format_for_context(mems)
    except Exception as e:
        print(f"[Memory] retrieve error: {e}")
        return [], ""


_PERSONAL_RE = re.compile(
    r"\b(tôi|tui|mình|em|của tôi|của mình|cho tôi|cho mình|"
    r"đủ tuổi|tuổi của|sinh năm|năm sinh|giới tính)\b",
    re.IGNORECASE,
)


def _is_personal_query(prompt: str) -> bool:
    """Câu hỏi về tình huống riêng của người dùng ("tuổi của tôi…", "tôi có được…").

    Với loại câu này, câu trả lời phụ thuộc memory của từng user nên KHÔNG được
    dùng/ghi semantic cache (cache khoá theo normalized_query đã bỏ ngôi xưng và
    không phân biệt user → sẽ trả nhầm câu trả lời chung chung/của người khác).
    """
    return bool(_PERSONAL_RE.search(prompt or ""))


def _agent_user_prompt(original: str, normalized: str) -> str:
    """Agent phải thấy câu gốc (giữ ngôi xưng / tình huống cá nhân).

    Normalized query chỉ dùng cho tra cứu pháp lý — nếu gửi thay câu gốc, model
    tưởng đây là hỏi luật chung và bỏ qua năm sinh trong memory.
    """
    original = (original or "").strip()
    normalized = (normalized or "").strip()
    if not normalized or normalized == original:
        return original
    return (
        f"{original}\n\n"
        f"[Gợi ý truy vấn pháp lý để tra cứu, không thay thế câu hỏi gốc: {normalized}]"
    )


def _schedule_memory_update(
    user_id: Optional[str],
    user_msg: str,
    bot_msg: str,
    chat_id: Optional[str],
) -> None:
    """Chạy extraction + update memory ở background, không chặn response.

    Dùng asyncio.create_task khi có event loop, fallback threading nếu không.
    """
    if not memory_manager or not user_id or not user_msg or not bot_msg:
        return
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            loop.create_task(memory_manager.process_turn_async(
                user_id, user_msg, bot_msg, chat_id=chat_id
            ))
            return
    except RuntimeError:
        pass
    # Fallback: chạy trong thread riêng
    import threading
    def _run():
        try:
            asyncio.run(memory_manager.process_turn_async(
                user_id, user_msg, bot_msg, chat_id=chat_id
            ))
        except Exception as e:
            print(f"[Memory] background update error: {e}")
    threading.Thread(target=usage_meter.copy_context_run(_run), daemon=True).start()  # giữ nhãn đo chi phí


# ── Helpers ───────────────────────────────────────────────────────────────────
def _web_sources_markdown(web_sources: List[Dict[str, str]]) -> str:
    if not web_sources:
        return ""
    lines = ["\n\n---\n**Nguồn tham khảo từ web:**"]
    for src in web_sources:
        icon = "✅" if src.get("level") == "high" else "⚠️"
        lines.append(
            f"{icon} {src.get('label', '[Web]')} [{src.get('title', '')}]({src.get('url', '')})"
        )
    return "\n".join(lines)


def _build_passages(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    passages = []
    for hit in results:
        passages.append({
            "mapc":      hit.get("mapc", ""),
            "ten":       hit.get("ten", ""),
            "tenchuong": hit.get("tenchuong", ""),
            "tendemuc":  hit.get("tendemuc", ""),
            "tenchude":  hit.get("tenchude", ""),
            "vbqppl":    hit.get("vbqppl") or "",
            "noidung":   str(hit.get("noidung") or hit.get("passage", "")),
            "score":     round(float(hit.get("score", 0)), 4),
            "source":    hit.get("source", "phapdien"),
            "url":       hit.get("url", ""),
            "trust_level": hit.get("trust_level", "medium"),
            "source_label": hit.get("source_label", "[Web]"),
            **({"hieu_luc": hit["hieu_luc"]["nhan"]} if (hit.get("hieu_luc") or {}).get("nhan") else {}),
        })
    return passages


def _web_sources_from_passages(passages: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    web_sources: List[Dict[str, str]] = []
    for p in passages:
        if p.get("source") in ("web", "web_realtime") and p.get("url"):
            web_sources.append({
                "title": str(p.get("ten", "")),
                "url":   str(p.get("url", "")),
                "level": str(p.get("trust_level", "medium")),
                "label": str(p.get("source_label", "[Web]")),
            })
    return web_sources


def _dedup_results(raw_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen_keys: set = set()
    web_r, pd_r = [], []
    for hit in raw_results:
        key = hit.get("mapc") or hit.get("url") or hit.get("passage", "")[:100]
        if key in seen_keys:
            continue
        seen_keys.add(key)
        if hit.get("source") in ("web", "web_realtime"):
            web_r.append(hit)
        else:
            pd_r.append(hit)
    return (web_r + pd_r)[:20]


def _compute_confidence(passages: List[Dict[str, Any]], iterations: int) -> tuple:
    """
    Tính confidence score (0.0–1.0) và hallucination_warning dựa trên:
    - Điểm trung bình của top-5 passages
    - Phạt nếu toàn nguồn web, ít passages, hoặc agent hết vòng lặp
    """
    if not passages:
        return 0.0, True

    phapdien = [p for p in passages if p.get("source", "") not in ("web", "web_realtime")]
    top_scores = [p.get("score", 0.5) for p in passages[:5]]
    confidence = sum(top_scores) / len(top_scores) if top_scores else 0.0

    if not phapdien:
        confidence *= 0.70   # phạt nếu toàn nguồn web
    if len(passages) < 2:
        confidence *= 0.80   # phạt nếu ít nguồn
    if iterations >= 6:
        confidence *= 0.90   # phạt nếu agent đã dùng hết vòng lặp

    confidence = round(min(1.0, max(0.0, confidence)), 3)
    hallucination = confidence < 0.40 or not phapdien
    return confidence, hallucination


def _chunk_stream_text(text: str, max_chars: int = 32):
    """
    Tách văn bản thành nhiều SSE nhỏ (theo từ / dòng) để client hiển thị mượt,
    thay vì gửi một lần ~400 ký tự.
    """
    rest = text or ""
    if not rest:
        return
    while rest:
        if rest[0] == "\n":
            n = 1
            while n < len(rest) and rest[n] == "\n":
                n += 1
            yield rest[:n]
            rest = rest[n:]
            continue
        m = re.match(r"(\S+)(\s*)", rest)
        if m:
            piece = m.group(0)
            if len(piece) > max_chars:
                yield piece[:max_chars]
                rest = rest[max_chars:]
            else:
                yield piece
                rest = rest[len(piece) :]
        else:
            yield rest[0]
            rest = rest[1:]


def _strip_markdown(text: str) -> str:
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
    text = re.sub(r'\*(.*?)\*',     r'\1', text)
    text = re.sub(r'#{1,6}\s',       '',   text)
    text = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', text)
    text = re.sub(r'`{1,3}[^`]*`{1,3}', '', text)
    text = re.sub(r'---+', '', text)
    text = re.sub(r'\n+', '. ', text).strip()
    return text[:4096]


# ── Routes ────────────────────────────────────────────────────────────────────
SSE_HEARTBEAT_S = float(os.getenv("SSE_HEARTBEAT_SECONDS", "15"))
HEALTH_TIMEOUT_S = float(os.getenv("HEALTH_TIMEOUT_SECONDS", "3"))


def _mysql_connect():
    import pymysql
    from services.agentic_rag import _MYSQL_CFG
    return pymysql.connect(**_MYSQL_CFG, connect_timeout=2, read_timeout=2)


def _milvus_version() -> str:
    from pymilvus import utility
    return utility.get_server_version()


def _bm25_state():
    from retrieve import lexical_bm25
    return lexical_bm25._INDEX is not None, bool(lexical_bm25._FAILED)


@app.get("/health")
def health(response: Response) -> Dict[str, Any]:
    """Kiểm thật MySQL, Milvus, Neo4j (critical → 503 nếu lỗi); MongoDB, BM25 chỉ báo."""
    mongo = getattr(memory_manager, "_mongo_client", None) if memory_manager else None
    ok, checks = health_checks.run_checks(
        {
            "mysql": (lambda: health_checks.check_mysql(_mysql_connect), True),
            "milvus": (lambda: health_checks.check_milvus(collection, _milvus_version), True),
            "neo4j": (lambda: health_checks.check_neo4j(neo4j_driver), True),
            "mongodb": (lambda: health_checks.check_mongo(mongo), False),
            "bm25": (lambda: health_checks.check_bm25(_bm25_state), False),
            "daily_cap": (lambda: f"{daily_cap.used_today()}/{daily_cap.cap} câu hỏi hôm nay", False),
        },
        timeout=HEALTH_TIMEOUT_S,
    )
    if not ok:
        response.status_code = 503
    return {"ok": ok, "checks": checks}


@app.post("/rag/feedback")
def post_feedback(req: FeedbackRequest) -> Dict[str, bool]:
    """Lưu đánh giá thumbs up/down của người dùng cho một câu trả lời."""
    from services.history import update_feedback
    update_feedback(req.chat_id, req.msg_idx, req.rating)
    return {"ok": True}


@app.post("/rag/chat", response_model=RagChatResponse)
def rag_chat(req: RagChatRequest, uid: str = Depends(question_quota)) -> RagChatResponse:
    r = _rag_chat(req, uid)
    if _canh_the(req, uid) and r.action != "draft":      # agent không đổi được thẻ thì không được nói là đã đổi
        r.answer = drafting.khong_doi.loc(r.answer)
    return r


def _rag_chat(req: RagChatRequest, uid: str) -> RagChatResponse:
    req.user_id = uid  # luôn từ token, bỏ user_id client gửi
    usage_meter.bind(request_id=usage_meter.new_request_id(), user_id=uid, endpoint="chat")
    prompt = req.prompt.strip()
    history_for_processing = chat_safety.history_cho_llm([m.model_dump() for m in req.history])
    ctx, mat = _chat_contract(req, uid)    # bước 4c; cờ tắt → (None, [])
    soan = _nhan_dien_soan(req, prompt, uid)
    if drafting.ra_the(soan):              # dừng ở đây: không bộ nhớ, không semantic cache, không agent
        the = drafting.the_draft(soan)
        return RagChatResponse(answer=the["loi"], action="draft", draft=the)
    soan_meta = drafting.meta(soan)
    decision = _classify(req, prompt, history_for_processing)
    kq = decision.safety                   # None khi tắt cờ CHAT_ESCALATE_V2 hoặc câu hỏi thường
    an_toan = chat_safety.truong_meta(kq)
    if an_toan and kq.co_doan:
        chat_safety.dem_dong_0()

    if decision.action in (Action.SAFETY, Action.REPLY):
        return RagChatResponse(answer=decision.answer_text or "", action=decision.action.value, **an_toan)

    if decision.action == Action.QUICK_ANSWER:
        return RagChatResponse(answer=decision.answer_text or "", action="quick",
                               review=_chat_contract_meta(ctx, mat))

    if decision.action == Action.SPAM:
        return RagChatResponse(
            action="spam",
            answer=safety_replies.SPAM,
        )

    if decision.action == Action.ESCALATE:
        return RagChatResponse(
            action="escalate",
            answer=(
                "Mình rất tiếc khi đem lại trải nghiệm không tốt cho bạn. "
                "Bạn có muốn mình chuyển tiếp vấn đề cho cán bộ trực tiếp xử lý không?"
            ),
        )

    # Action.PROCEED
    base = (
        history_for_processing[:-1]
        if history_for_processing and history_for_processing[-1].get("role") == "user"
        else history_for_processing
    )
    latest_history = base[-10:]
    viet_lai = rewrite_query_v2(prompt, latest_history)
    normalized_query = _safe_normalized_query(prompt, viet_lai)

    # Có lời riêng đứng trước phần luật → code đã thấy việc pháp luật, không hỏi LLM có trong phạm vi không
    intent_result = "Có" if kq else detect_intent(normalized_query) or "Có"
    # Câu chào/giới thiệu/hỏi capability không nên bị reject (đáng lẽ pre_retrieve
    # bắt rồi, nhưng giữ guard này để chống lọt lưới khi prompt mix meta + intro)
    # Chat có hợp đồng (bước 4c): câu hỏi về nội dung hợp đồng ("tóm tắt Điều 3") không phải câu ngoài phạm vi.
    if "không" in intent_result.lower() and not is_meta_conversation(prompt) and not (ctx and ctx.has_contract):
        return RagChatResponse(
            action="proceed",
            normalized_query=normalized_query,
            answer=(
                "Có vẻ yêu cầu của bạn chưa rõ ràng hoặc không nằm trong phạm vi mình xử lý. "
                "Mình là trợ lý pháp lý hỗ trợ tìm kiếm và giải thích luật. "
                "Bạn có thể hỏi về các quy định, điều luật cụ thể, hoặc quy trình pháp lý mà bạn đang thắc mắc."
            ),
        )

    is_situation = req.query_mode == "situation"
    user_for_agent = _agent_user_prompt(prompt, normalized_query)

    # ── Lấy long-term memory để cá nhân hóa câu trả lời ───────────────────
    # Dùng prompt gốc (giữ "tôi/mình") cho memory retrieve — không dùng normalized_query
    # vì normalized đã strip ngôi xưng, làm giảm độ chính xác khi tìm fact về user.
    memories_used, memory_block = _retrieve_user_memories(req.user_id, prompt)
    ctx = ctx or _chat_contract_from_pointer(uid, memories_used)

    # ── Semantic cache lookup (bỏ qua câu chào hỏi / meta / có memory / chat có hợp đồng) ─────
    q_embedding: list = []
    use_cache = (
        not is_meta_conversation(prompt)
        and not _is_personal_query(prompt)
        and not memories_used
        and ctx is None
        and not _chat_has_contract_marks(req)
        and kq is None
        and not _canh_the(req, uid)
    )
    if use_cache:
        try:
            q_embedding = embed_batch([normalized_query], feature="embed_query")[0]
            cached = semantic_cache.get(q_embedding)
            usage_meter.record("semantic_cache", extra={"hit": bool(cached)})
            if cached:
                meta = cached.get("meta", {})
                cached_passages = meta.get("passages", [])
                cached_sources  = meta.get("sources", [])
                confidence, hallucination = _compute_confidence(cached_passages, meta.get("iterations", 1))
                # Vẫn schedule memory update cho cache hit (vì user vẫn vừa hội thoại 1 lượt)
                if _chat_may_remember(ctx, req, prompt, cached.get("answer", "")):
                    _schedule_memory_update(req.user_id, prompt, cached.get("answer", ""), req.chat_id)
                return RagChatResponse(
                    action="proceed",
                    normalized_query=normalized_query,
                    answer=cached.get("answer", ""),
                    sources=cached_sources,
                    passages=cached_passages,
                    confidence_score=confidence,
                    hallucination_warning=hallucination,
                    cache_hit=True,
                    **soan_meta,
                )
        except Exception as e:
            print(f"[Cache lookup error] {e}")

    try:
        agent_out = run_agentic_rag_sync(
            openai_client=oai_client,
            retriever=two_stage_retriever,
            neo4j_driver=neo4j_driver,
            user_prompt=user_for_agent,
            history=latest_history,
            situation_mode=is_situation,
            rerank_query=normalized_query,
            system_prompt_extra=_join_blocks(memory_block, ctx.context() if ctx else "", safety_replies.chi_dan(kq),
                                             drafting.khong_doi.CHI_DAN if _canh_the(req, uid) else ""),
            extra_tools=ctx.tools() if ctx else None,
            tool_executor=ctx,
            linh_vuc=getattr(viet_lai, "linh_vuc", None),
        )
    except Exception as e:
        return RagChatResponse(
            action="proceed",
            normalized_query=normalized_query,
            answer=safety_replies.ghep(kq, f"Mình gặp lỗi khi chạy tác tử tìm kiếm: {e}"),
            passages=[],
            **an_toan,
        )

    hits = _dedup_results(agent_out.get("passage_hits") or [])
    passages = _build_passages(hits)
    web_sources = _web_sources_from_passages(passages)
    raw_response = (agent_out.get("answer") or "").strip() or (
        "Mình chưa thể tạo câu trả lời lúc này do lỗi dịch vụ AI. "
        "Bạn vui lòng thử lại sau ít phút."
    )
    raw_response, kiem = _chat_contract_check(ctx, raw_response, passages, prompt)
    raw_response += _web_sources_markdown(web_sources)
    confidence, hallucination = _compute_confidence(passages, agent_out.get("iterations", 1))

    # ── Lưu vào semantic cache (không cache câu chào hỏi / meta) ──────────
    if q_embedding and not is_meta_conversation(prompt):
        try:
            semantic_cache.set(q_embedding, {
                "meta":   {"passages": passages, "sources": web_sources, "iterations": agent_out.get("iterations", 1)},
                "answer": raw_response,
            })
        except Exception as e:
            print(f"[Cache set error] {e}")

    # ── Schedule extraction + update memory ở background ───────────────────
    if _chat_may_remember(ctx, req, prompt, raw_response):
        _schedule_memory_update(req.user_id, prompt, raw_response, req.chat_id)

    return RagChatResponse(
        action="proceed",
        normalized_query=normalized_query,
        answer=safety_replies.ghep(kq, raw_response),
        sources=web_sources,
        passages=passages,
        confidence_score=confidence,
        hallucination_warning=hallucination,
        cache_hit=False,
        memories_used=memories_used,
        review=_chat_contract_meta(ctx, mat, kiem),
        **an_toan,
        **soan_meta,
    )


def _sse_stage(stage: str, text: str, **extra: Any) -> str:
    """Status event có cấu trúc cho UI văn phòng 3D (frontend/office).
    Giữ field `text` để UI chat cũ vẫn hiển thị bình thường."""
    payload: Dict[str, Any] = {"type": "status", "stage": stage, "text": text, **extra}
    return f"data: {_json.dumps(payload, ensure_ascii=False, default=str)}\n\n"


@app.post("/rag/stream")
def rag_stream(req: RagChatRequest, uid: str = Depends(question_quota)):
    req.user_id = uid  # luôn từ token, bỏ user_id client gửi
    """
    Server-Sent Events stream.
      data: {"type":"status", "text":"...", "stage"?: "...", "tool"?: "...", "iteration"?: n, "max"?: m}
        stage ∈ reception | reception_done | secretary | secretary_done | memory | cache
                | tool | tool_done | compose
      data: {"type":"meta",  "action":"...", "normalized_query":"...", "passages":[...], "iterations"?: n}
      data: {"type":"token", "text":"..."}
      data: {"type":"done"}
      data: {"type":"error", "message":"..."}
    Cờ DOC_REVIEW_CHAT_CONTEXT (bước 4c): meta có thêm "review"; chat có hợp đồng thì câu trả lời được giữ lại tới khi
    kiểm xong câu trích rồi mới đẩy token (câu trích bịa không bao giờ hiện ra).
    Cờ CHAT_ESCALATE_V2: lượt có đoạn an toàn thì mọi meta có "an_toan": {"loai"}, meta đầu tiên ra ngay sau khi phân loại và
    có thêm "doan" (đoạn an toàn) để giao diện hiện trước khi có phần trả lời luật. "nut": lượt chỉ có đoạn an toàn, giao diện hiện
    nút [Tôi đang hỏi về pháp luật]; bấm thì gửi lại đúng tin nhắn đó kèm hoi_luat=true.
    Cờ DRAFTING và request có ho_tro_the: yêu cầu soạn thảo trả một sự kiện {"type":"draft", ...} rồi done, không có meta hay token.
    """
    ctx0, mat = _chat_contract(req, uid)   # 404 trước khi mở luồng SSE

    def event_stream():
        ctx = ctx0
        prompt = req.prompt.strip()
        history_for_processing = chat_safety.history_cho_llm([m.model_dump() for m in req.history])
        yield _sse_stage("reception", "Lễ tân đang tiếp nhận yêu cầu...")
        soan = _nhan_dien_soan(req, prompt, uid)
        if drafting.ra_the(soan):          # dừng ở đây: không bộ nhớ, không semantic cache, không agent
            yield _sse_stage("reception_done", "Đã phân loại yêu cầu", action="draft")
            yield f"data: {_json.dumps(drafting.the_draft(soan), ensure_ascii=False)}\n\n"
            yield f"data: {_json.dumps({'type':'done'}, ensure_ascii=False)}\n\n"
            return
        soan_meta = drafting.meta(soan)
        decision = _classify(req, prompt, history_for_processing)
        kq = decision.safety               # None khi tắt cờ CHAT_ESCALATE_V2 hoặc câu hỏi thường
        an_toan = chat_safety.truong_meta(kq)
        truoc, sau = safety_replies.truoc_luat(kq), safety_replies.sau_luat(kq)
        if an_toan:
            if kq.co_doan:
                chat_safety.dem_dong_0()
            dau = chat_safety.truong_meta(kq, truoc or decision.answer_text or "")
            yield f"data: {_json.dumps({'type':'meta','action':decision.action.value,'passages':[], **dau}, ensure_ascii=False)}\n\n"
        yield _sse_stage("reception_done", "Đã phân loại yêu cầu", action=decision.action.value)
        if truoc:
            yield f"data: {_json.dumps({'type':'token','text':truoc + chr(10) * 2}, ensure_ascii=False)}\n\n"

        # ── QUICK / SPAM / ESCALATE ───────────────────────────────────────────
        if decision.action != Action.PROCEED:
            if decision.action == Action.QUICK_ANSWER or decision.answer_text:      # bật cờ: lời lấy từ chat_safety.replies
                answer = decision.answer_text or ""
            elif decision.action == Action.SPAM:
                answer = "Xin lỗi, yêu cầu có dấu hiệu spam. Vui lòng cung cấp thông tin cụ thể hơn."
            else:
                answer = "Mình rất tiếc. Bạn có muốn mình chuyển tiếp cho cán bộ xử lý không?"
            yield f"data: {_json.dumps({'type':'meta','action':decision.action.value,'passages':[], **_review_meta_field(ctx, mat), **an_toan}, ensure_ascii=False)}\n\n"
            for part in _chunk_stream_text(answer):
                yield f"data: {_json.dumps({'type':'token','text':part}, ensure_ascii=False)}\n\n"
            yield f"data: {_json.dumps({'type':'done'}, ensure_ascii=False)}\n\n"
            # QUICK_ANSWER thường là chỗ user tự giới thiệu ("Tôi là Hải, …") →
            # vẫn extract memory (LLM sẽ tự bỏ qua các turn không có info)
            if decision.action == Action.QUICK_ANSWER and _chat_may_remember(ctx, req, prompt, answer):
                _schedule_memory_update(req.user_id, prompt, answer, req.chat_id)
            return

        # ── PROCEED ───────────────────────────────────────────────────────────
        base = (
            history_for_processing[:-1]
            if history_for_processing and history_for_processing[-1].get("role") == "user"
            else history_for_processing
        )
        latest_history   = base[-10:]
        yield _sse_stage("secretary", "Thư ký đang chuẩn hoá câu hỏi...")
        viet_lai = rewrite_query_v2(prompt, latest_history)
        normalized_query = _safe_normalized_query(prompt, viet_lai)

        intent_result = "Có" if kq else detect_intent(normalized_query) or "Có"
        yield _sse_stage(
            "secretary_done",
            "Đã chuẩn hoá câu hỏi",
            normalized_query=normalized_query,
            in_scope="không" not in intent_result.lower() or is_meta_conversation(prompt) or bool(ctx and ctx.has_contract),
        )
        if "không" in intent_result.lower() and not is_meta_conversation(prompt) and not (ctx and ctx.has_contract):
            answer = (
                "Yêu cầu chưa rõ ràng hoặc ngoài phạm vi. "
                "Mình hỗ trợ tìm kiếm và giải thích pháp luật Việt Nam."
            )
            yield f"data: {_json.dumps({'type':'meta','action':'proceed','normalized_query':normalized_query,'passages':[]}, ensure_ascii=False)}\n\n"
            for part in _chunk_stream_text(answer):
                yield f"data: {_json.dumps({'type':'token','text':part}, ensure_ascii=False)}\n\n"
            yield f"data: {_json.dumps({'type':'done'}, ensure_ascii=False)}\n\n"
            return

        is_situation = req.query_mode == "situation"
        user_for_agent = _agent_user_prompt(prompt, normalized_query)

        # ── Lấy long-term memory để cá nhân hóa ─────────────────────────────
        # Dùng prompt gốc (giữ "tôi/mình") cho memory retrieve — không dùng normalized_query
        # vì normalized đã strip ngôi xưng, làm giảm độ chính xác khi tìm fact về user.
        memories_used, memory_block = _retrieve_user_memories(req.user_id, prompt)
        yield _sse_stage("memory", "Đã tra hồ sơ khách hàng", count=len(memories_used))
        ctx = ctx or _chat_contract_from_pointer(uid, memories_used)

        # ── Semantic cache lookup (bỏ qua câu chào hỏi / meta / có memory / chat có hợp đồng) ───
        q_embedding: list = []
        use_cache = (
            not is_meta_conversation(prompt)
            and not _is_personal_query(prompt)
            and not memories_used
            and ctx is None
            and not _chat_has_contract_marks(req)
            and kq is None
            and not _canh_the(req, uid)
        )
        if use_cache:
            try:
                q_embedding = embed_batch([normalized_query], feature="embed_query")[0]
                cached = semantic_cache.get(q_embedding)
                usage_meter.record("semantic_cache", extra={"hit": bool(cached)})
                yield _sse_stage("cache", "Kiểm tra sổ tay án lệ đã trả lời", hit=bool(cached))
                if cached:
                    meta = cached.get("meta", {})
                    cached_passages = meta.get("passages", [])
                    cached_sources  = meta.get("sources", [])
                    cc, hw = _compute_confidence(cached_passages, meta.get("iterations", 1))
                    yield f"data: {_json.dumps({'type':'meta','action':'proceed','normalized_query':normalized_query,'passages':cached_passages,'sources':cached_sources,'iterations':meta.get('iterations',1),'agentic':True,'confidence_score':cc,'hallucination_warning':hw,'cache_hit':True,'memories_used':memories_used, **soan_meta}, ensure_ascii=False)}\n\n"
                    for part in _chunk_stream_text(cached.get("answer", "")):
                        yield f"data: {_json.dumps({'type':'token','text':part}, ensure_ascii=False)}\n\n"
                    yield f"data: {_json.dumps({'type':'done'}, ensure_ascii=False)}\n\n"
                    if _chat_may_remember(ctx, req, prompt, cached.get("answer", "")):
                        _schedule_memory_update(req.user_id, prompt, cached.get("answer", ""), req.chat_id)
                    return
            except Exception as e:
                print(f"[Stream cache lookup error] {e}")

        def sse(obj: Dict[str, Any]) -> str:
            return f"data: {_json.dumps(obj, ensure_ascii=False, default=str)}\n\n"

        stream_full_answer = ""
        hold = ctx is not None      # giữ token tới khi kiểm xong câu trích (bước 4c); find_my_contract có thể gắn HĐ giữa lượt
        try:
            # Vòng agent DUY NHẤT (services/agentic_rag.agent_events) — cùng logic với /rag/chat, token stream thật
            for ev in agent_events(
                openai_client=oai_client, retriever=two_stage_retriever, neo4j_driver=neo4j_driver,
                user_prompt=user_for_agent, history=latest_history, situation_mode=is_situation,
                rerank_query=normalized_query, system_prompt_extra=_join_blocks(memory_block, ctx.context() if ctx else "", safety_replies.chi_dan(kq),
                                             drafting.khong_doi.CHI_DAN if _canh_the(req, uid) else ""),
                stream=True, extra_tools=ctx.tools() if ctx else None, tool_executor=ctx,
                linh_vuc=getattr(viet_lai, "linh_vuc", None),
            ):
                t = ev["type"]
                if t == "tool":
                    yield _sse_stage("tool", f"🔍 Đang gọi {ev['tool']}...", tool=ev["tool"], call_id=ev["call_id"],
                                     args=ev["args"], iteration=ev["iteration"], max=ev["max"])
                elif t == "tool_done":
                    yield _sse_stage("tool_done", f"✅ {ev['tool']} xong", tool=ev["tool"], call_id=ev["call_id"],
                                     count=ev["count"], titles=ev["titles"], iteration=ev["iteration"], max=ev["max"])
                elif t == "verify":
                    yield _sse_stage("verify", "Đang kiểm tra văn bản hiện hành trên web...",
                                     reason=ev["reason"], iteration=ev["iteration"], max=ev["max"])
                elif t == "compose":
                    yield _sse_stage("compose", "Luật sư đang soạn câu trả lời...",
                                     iteration=ev["iteration"], max=ev["max"])
                    passages = _build_passages(_dedup_results(ev["passage_hits"]))
                    web_sources = _web_sources_from_passages(passages)
                    cc, hw = _compute_confidence(passages, ev["iteration"])
                    yield sse({"type": "meta", "action": "proceed", "normalized_query": normalized_query,
                               "passages": passages, "sources": web_sources, "iterations": ev["iteration"],
                               "agentic": True, "confidence_score": cc, "hallucination_warning": hw,
                               "cache_hit": False, "memories_used": memories_used, **_review_meta_field(ctx, mat), **an_toan, **soan_meta})
                elif t == "token":
                    stream_full_answer += ev["text"]
                    if not hold:
                        yield sse({"type": "token", "text": ev["text"]})
                elif t == "final":
                    passages = _build_passages(_dedup_results(ev["passage_hits"]))
                    web_sources = _web_sources_from_passages(passages)
                    if not stream_full_answer.strip():
                        stream_full_answer = ("Mình chưa thể tạo câu trả lời lúc này do lỗi dịch vụ AI. "
                                              "Bạn vui lòng thử lại sau ít phút.")
                        if not hold:
                            yield sse({"type": "token", "text": stream_full_answer})
                    if hold:
                        stream_full_answer, kiem = _chat_contract_check(ctx, stream_full_answer, passages, prompt)
                        yield sse({"type": "review", **_review_meta_field(ctx, mat, kiem)})
                        for part in _chunk_stream_text(stream_full_answer):
                            yield sse({"type": "token", "text": part})
                    footer = _web_sources_markdown(web_sources)
                    if footer:
                        stream_full_answer += footer
                        yield sse({"type": "token", "text": footer})
                    if q_embedding and not is_meta_conversation(prompt):
                        try:
                            semantic_cache.set(q_embedding, {
                                "meta": {"passages": passages, "sources": web_sources,
                                         "iterations": ev["iterations"]},
                                "answer": stream_full_answer,
                            })
                        except Exception:
                            pass
            if sau:
                yield sse({"type": "token", "text": "\n\n" + sau})
        except Exception as e:
            if sau:
                yield sse({"type": "token", "text": sau})
            yield sse({"type": "error", "message": str(e)})

        yield sse({"type": "done"})
        if _chat_may_remember(ctx, req, prompt, stream_full_answer):
            _schedule_memory_update(req.user_id, prompt, stream_full_answer, req.chat_id)

    # Mỗi bước của generator chạy trong threadpool với context mới → gắn nhãn đo chi phí ở từng bước
    meter_tags = {"request_id": usage_meter.new_request_id(), "user_id": uid, "endpoint": "stream"}
    return StreamingResponse(
        with_heartbeat(usage_meter.scoped_iter(drafting.khong_doi.loc_sse(event_stream()) if _canh_the(req, uid) else event_stream(), meter_tags), SSE_HEARTBEAT_S),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# ── Auth (Firebase ID token) ─────────────────────────────────────────────────
class AuthVerifyRequest(BaseModel):
    id_token: str


class ClaimAnonymousRequest(BaseModel):
    id_token: str               # Firebase ID token để xác thực
    anonymous_id: str           # demo_xxx đang gắn dữ liệu cũ


def _verify_firebase_token(id_token: str) -> Dict[str, Any]:
    """Verify Firebase ID token, raise 401 nếu sai."""
    if not firebase_admin._apps:
        raise HTTPException(status_code=503, detail="Firebase Admin chưa khởi tạo")
    try:
        decoded = fb_auth.verify_id_token(id_token)
        return decoded
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Token không hợp lệ: {e}")


def resolve_user_id(body_user_id: Optional[str], authorization: Optional[str]) -> Optional[str]:
    """uid đã xác thực (token) hoặc None — xem services/auth_guard.py."""
    return auth_guard.resolve_user_id(body_user_id, authorization, fb_auth.verify_id_token)



@app.post("/auth/verify")
def auth_verify(req: AuthVerifyRequest) -> Dict[str, Any]:
    """Verify Firebase ID token, trả về uid + email + name."""
    decoded = _verify_firebase_token(req.id_token)
    return {
        "uid":   decoded.get("uid"),
        "email": decoded.get("email"),
        "name":  decoded.get("name") or decoded.get("email"),
        "picture": decoded.get("picture"),
    }


@app.post("/auth/claim_anonymous")
def auth_claim_anonymous(req: ClaimAnonymousRequest) -> Dict[str, Any]:
    """Sau khi user login lần đầu, re-tag toàn bộ chat + memory từ anonymous_id
    sang uid Firebase. Không xoá dữ liệu — chỉ update khoá user_id.
    """
    decoded = _verify_firebase_token(req.id_token)
    uid = decoded.get("uid")
    anon = (req.anonymous_id or "").strip()
    if not uid or not anon or not anon.startswith("demo_"):
        return {"ok": False, "reason": "invalid_ids"}

    moved_chats = 0
    moved_memories = 0

    # Chats: re-tag conversations.user_id từ anon → uid.
    if memory_manager and getattr(memory_manager, "_mongo_client", None) is not None:
        try:
            chats_col = memory_manager._mongo_client[memory_manager.mongo_db_name]["conversations"]
            res = chats_col.update_many(
                {"user_id": anon},
                {"$set": {"user_id": uid}},
            )
            moved_chats = res.modified_count
        except Exception as e:
            print(f"[Auth] Mongo chat re-tag fail: {e}")

    # Memories
    if memory_manager and memory_manager.mongo_col is not None:
        try:
            res = memory_manager.mongo_col.update_many(
                {"user_id": anon},
                {"$set": {"user_id": uid}},
            )
            moved_memories = res.modified_count
            # Cài đặt bộ nhớ: mang theo lựa chọn của phiên ẩn danh nếu tài khoản chưa có
            sc = getattr(memory_manager, "settings_col", None)
            if sc is not None and sc.find_one({"user_id": uid}) is None:
                sc.update_one({"user_id": anon}, {"$set": {"user_id": uid}})
        except Exception as e:
            print(f"[Auth] Mongo memory re-tag fail: {e}")

    moved_reviews = 0
    try:
        h = _get_review_history()
        if h is not None:
            moved_reviews = h.retag(anon, uid)
    except Exception as e:
        print(f"[Auth] Mongo review history re-tag fail: {e}")

    return {
        "ok": True,
        "uid": uid,
        "anonymous_id": anon,
        "moved_chats": moved_chats,
        "moved_memories": moved_memories,
        "moved_reviews": moved_reviews,
    }


# ── Admin (vai trò lưu ở MongoDB user_roles) ────────────────────────────────
_role_store: Optional[RoleStore] = None


def _get_role(email: str) -> Optional[str]:
    global _role_store
    if _role_store is None:
        _role_store = RoleStore.from_env()
        if _role_store is None:
            raise RuntimeError("Thiếu MONGODB_URI")
    return _role_store.get_role(email)


def require_admin(authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    """Dependency cho mọi route /admin/*: token hợp lệ + email đã xác minh + role admin."""
    if not firebase_admin._apps:
        raise HTTPException(status_code=503, detail="Firebase Admin chưa khởi tạo")
    try:
        return auth_guard.require_role("admin", authorization, fb_auth.verify_id_token, _get_role)
    except auth_guard.AuthError as e:
        raise HTTPException(status_code=e.status, detail=e.detail)


@app.get("/admin/me")
def admin_me(admin: Dict[str, Any] = Depends(require_admin)) -> Dict[str, Any]:
    return {"email": admin["email"], "role": admin["role"]}


# Công cụ dữ liệu pháp luật (/admin/ingest, /admin/staging, …) — xem services/lawdata
from services.lawdata.api import build_router as _build_lawdata_router  # noqa: E402
from services.lawdata.staging import resume_pending as _resume_lawdata  # noqa: E402

app.include_router(_build_lawdata_router(require_admin))
_resumed = _resume_lawdata()
if _resumed:
    print(f"[Lawdata] Tiếp tục {_resumed} mục đang dở trong hàng đợi")

# Đánh giá / benchmark / test (/admin/eval/*) — xem services/evalhub
from services.evalhub.api import build_router as _build_eval_router  # noqa: E402
from services.evalhub.runner import runner as _eval_runner  # noqa: E402

app.include_router(_build_eval_router(require_admin))
# Chi phí API thật (/admin/usage) — xem services/usage_meter.py, services/usage_api.py
from services.usage_api import build_router as _build_usage_router  # noqa: E402

app.include_router(_build_usage_router(require_admin))
_eval_interrupted = _eval_runner.recover()
if _eval_interrupted:
    print(f"[Eval] {_eval_interrupted} lần chạy dở bị đánh dấu interrupted")


# ── Memory CRUD endpoints ────────────────────────────────────────────────────
def _enforce_user_match(path_user_id: str, authorization: Optional[str]) -> str:
    """Người dùng đã đăng nhập chỉ thao tác memory của chính mình; uid không kèm token → 401."""
    try:
        return auth_guard.enforce_user_match(path_user_id, authorization, fb_auth.verify_id_token)
    except auth_guard.AuthError as e:
        raise HTTPException(status_code=e.status, detail=e.detail)


class DraftEditRequest(BaseModel):
    loai: Any = None
    cau: Any = None                # câu đã thay mọi giá trị bằng nhãn


@app.post("/drafting/edit")
def drafting_edit(req: DraftEditRequest, request: Request, uid: str = Depends(require_login)) -> Dict[str, Any]:
    """Cờ DRAFTING_SUA_LLM: ghép nhãn với ô cho câu sửa mà trình duyệt chưa hiểu. {"viec": null} là không dùng được, trình duyệt nói chưa hiểu."""
    if not drafting.flags.sua_llm(uid) or req.loai not in drafting.flags.loai_bat():
        raise HTTPException(status_code=404, detail="Not Found")
    question_quota(request, uid, (None, False))
    usage_meter.bind(request_id=usage_meter.new_request_id(), user_id=uid, endpoint="draft_edit")
    return drafting.sua_llm.hoi(oai_client, req.loai, req.cau) or {"viec": None, "doi": []}


def _nhap_tep_bat(uid: str) -> None:
    if not drafting.flags.nhap_tep(uid) or not drafting.flags.loai_moi():
        raise HTTPException(status_code=404, detail="Not Found")


@app.post("/drafting/import")
async def drafting_import(request: Request, file: Optional[UploadFile] = File(default=None), draft_id: str = Form(default=""), loai: str = Form(default=""),
                          uid: str = Depends(require_login)) -> Dict[str, Any]:
    """Cờ DRAFTING_IMPORT (drafting-v1/10): file không do VNLaw tạo → che → loại → giá trị từng ô kèm đoạn trích. `draft_id`: tiếp tục từ bản nháp
    đã che (đã xác nhận chữ viết tay, hoặc đã chọn `loai`). Trả `anh_xa` cho trình duyệt giữ; máy chủ không lưu, không ghi log giá trị thật."""
    _nhap_tep_bat(uid)
    _rate_check("question", uid, request)
    data, ten, ct = None, "", ""
    if file is not None and file.filename:
        data = await file.read(doc_review.MAX_UPLOAD_BYTES + 1)
        ten, ct = file.filename, file.content_type or ""
    usage_meter.bind(request_id=usage_meter.new_request_id(), user_id=uid, endpoint="draft_import")
    da_tru = False

    def tru_luot() -> None:
        """Chỉ trừ trần chung khi sắp gọi mô hình, và một lần cho mỗi lượt."""
        nonlocal da_tru
        if not da_tru:
            try:
                daily_cap.consume()
            except usage_cap.CapExceeded:
                raise HTTPException(status_code=429, detail=usage_cap.CAP_MESSAGE)
            except usage_cap.CapUnavailable:
                raise HTTPException(status_code=503, detail=usage_cap.UNAVAILABLE_MESSAGE)
            da_tru = True

    chung = {"store": _review_drafts(), "owner": uid, "truoc_khi_goi": tru_luot}
    try:
        if data is not None:
            return await asyncio.to_thread(drafting.nhap_tep.tu_file, oai_client, data, ten, ct, **chung)
        return await asyncio.to_thread(drafting.nhap_tep.tu_nhap, oai_client, draft_id.strip().lower(), loai.strip(), **chung)
    except drafting.nhap_tep.Loi as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/drafting/import/{draft_id}/{o}.jpg")
def drafting_import_image(draft_id: str, o: str, uid: str = Depends(require_login)) -> Response:
    """Phần trang scan quanh một ô, để người dùng đối chiếu. Chỉ chủ bản nháp, hết hạn cùng bản nháp, không lưu ở đâu ngoài bộ nhớ tiến trình."""
    _nhap_tep_bat(uid)
    data = drafting.nhap_tep.anh_o(uid, draft_id.strip().lower(), o)
    if data is None:
        raise HTTPException(status_code=404, detail="Not Found")
    return Response(content=data, media_type="image/jpeg", headers={"Cache-Control": "private, no-store"})


@app.get("/drafting/types/{ma}")
def drafting_type(ma: str, uid: str = Depends(require_login)) -> Dict[str, Any]:
    """Cờ DRAFTING: khai báo của một loại văn bản cho thẻ điền. Không nhận giá trị nào của thẻ, không trừ lượt hỏi."""
    d = drafting.khai_bao(ma, uid)
    if d is None:
        raise HTTPException(status_code=404, detail="Mình chưa soạn được loại văn bản này.")
    return d


# Lưu văn bản vào tài khoản (cờ DRAFTING_STORAGE) — services/drafting/luu.py. Kết nối riêng, chỉ router này giữ: chat và agent không có
# đường tới bảng này.
from services.drafting import luu as _luu_van_ban, luu_api as _luu_api  # noqa: E402
from functools import lru_cache as _lru_cache  # noqa: E402

app.include_router(_luu_api.build_router(require_login, _lru_cache(maxsize=1)(_luu_van_ban.Kho.from_env)))
if _luu_van_ban.thieu():
    print(f"[LuuVanBan] Chưa lưu được, thiếu hoặc sai: {', '.join(_luu_van_ban.thieu())}")


@app.get("/memory/{user_id}")
def list_memories(user_id: str, authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    """Liệt kê toàn bộ memory chưa xoá của user_id (sắp xếp mới → cũ)."""
    if not memory_manager:
        raise HTTPException(status_code=503, detail="Memory service không khả dụng")
    uid = _enforce_user_match(user_id, authorization)
    items = memory_manager.list_user_memories(uid)
    return {"user_id": uid, "count": len(items), "memories": items}


@app.delete("/memory/{user_id}/{memory_id}")
def delete_memory(user_id: str, memory_id: str,
                  authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    """Xoá hẳn 1 memory. memory_id = mem_id."""
    if not memory_manager:
        raise HTTPException(status_code=503, detail="Memory service không khả dụng")
    uid = _enforce_user_match(user_id, authorization)
    ok = memory_manager.delete_memory(uid, memory_id)
    return {"ok": ok, "user_id": uid, "memory_id": memory_id}


@app.delete("/memory/{user_id}")
def delete_all_memories(user_id: str,
                        authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    """Xoá toàn bộ memory của user (quyền được quên)."""
    if not memory_manager:
        raise HTTPException(status_code=503, detail="Memory service không khả dụng")
    uid = _enforce_user_match(user_id, authorization)
    n = memory_manager.delete_all_for_user(uid)
    return {"ok": True, "user_id": uid, "deleted": n}


class ChatTitleRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    answer: str = Field(default="", max_length=8000)


@app.post("/chat/title")
def chat_title(req: ChatTitleRequest, uid: str = Depends(title_access)) -> Dict[str, str]:
    """Tên ngắn (3–8 từ) cho đoạn chat từ câu hỏi đầu + câu trả lời — xem services/chat_title.py."""
    if chat_safety.dong_0(req.question):       # cờ CHAT_ESCALATE_V2: không gửi tin nhắn dòng 0 cho LLM đặt tên
        return {"title": chat_safety.TEN_TRUNG_TINH}
    usage_meter.bind(user_id=uid, endpoint="title")
    return {"title": generate_chat_title(oai_client, req.question, req.answer)}


# ── Rà soát văn bản người dùng tải lên (hợp đồng…) — xem services/doc_review.py ──
from services import doc_review  # noqa: E402
from functools import partial  # noqa: E402
from services.contract_review import flags as review_flags, v1_pii  # noqa: E402
from services.contract_review import v2 as review_v2  # noqa: E402
from services.review_history import ReviewHistory  # noqa: E402
from fastapi import Form  # noqa: E402
from urllib.parse import urlparse as _urlparse  # noqa: E402


def _review_search(query: str, top_k: Optional[int] = None) -> List[Dict[str, Any]]:
    # top_k: bước 7b (DOC_REVIEW_SCOPED_SEARCH) lấy pool rộng rồi chấm lại theo phạm vi loại hợp đồng
    _, hits = execute_agent_tool(
        "vector_search", {"query": query, "top_k": top_k or doc_review.ARTICLES_PER_RISK},
        retriever=two_stage_retriever, neo4j_driver=neo4j_driver, rerank_query=query,
    )
    return hits


_review_history: Optional[ReviewHistory] = None
_review_history_tried = False


def _get_review_history() -> Optional[ReviewHistory]:
    global _review_history, _review_history_tried
    if not _review_history_tried:
        _review_history_tried = True
        try:
            _review_history = ReviewHistory.from_env()
        except Exception as e:
            print(f"[ReviewHistory] Không kết nối được MongoDB — tắt lịch sử: {e}")
    return _review_history


# ── Hỏi về hợp đồng trong chat (bước 4c, 03-thiet-ke.md mục 13) — logic ở services/contract_review/chat_tools.py ──
from services.contract_review import chat_tools as review_chat  # noqa: E402
from services.contract_review import intake as review_intake  # noqa: E402


INTAKE_GONE = "Tài liệu đã hết hạn hoặc không tồn tại. Vui lòng gửi lại văn bản."


def _chat_contract(req: "RagChatRequest", uid: str):
    """(ChatContract | None, các mã đã mất); hợp đồng đang nói tới không dùng được → 404/409, không nói lý do.
    Bước 4d: có `intake_id` → bọc thêm tài liệu gửi từ ô chat (TaiLieuChat)."""
    if not review_flags.on(review_flags.CHAT_CONTEXT):
        return None, []
    try:
        ctx, mat = review_chat.from_request(_get_review_history() if (req.review_id or req.review_ids) else None,
                                            uid, req.review_id, req.review_ids)
    except review_chat.ContractUnavailable as e:
        raise HTTPException(status_code=e.status, detail=e.detail)
    if ctx is not None:
        print(f"[ChatContract] hop_dong={len(ctx.order)} rid={review_chat.hash_id(ctx.current or '')}")
    if req.intake_id and review_flags.chat_intake():
        d = review_v2.intake_doc(_review_drafts(), uid, req.intake_id.strip().lower())
        if d is None:
            raise HTTPException(status_code=404, detail=INTAKE_GONE)
        loai = (d.get("intake") or {}).get("loai") or {}
        ctx = review_intake.TaiLieuChat(d["masked_text"], ket_qua=(d.get("intake") or {}).get("ket_qua", ""),
                                        ten_loai=loai.get("ten"), inner=ctx)
        print(f"[ChatIntake] tai_lieu={len(ctx.full)} ky_tu")
    return ctx, mat


def _chat_contract_from_pointer(uid: str, memories_used: List[Dict[str, Any]]):
    if not any(m.get("review_id") for m in memories_used or []):
        return None
    return review_chat.from_pointer(_get_review_history(), uid, memories_used)


def _chat_has_contract_marks(req: "RagChatRequest") -> bool:
    if req.intake_id and review_flags.chat_intake():
        return True
    return review_chat.has_marks(req.review_id, req.review_ids, req.prompt)


def _join_blocks(*blocks: str) -> str:
    return "\n\n".join(b for b in blocks if b)


def _chat_contract_check(ctx, answer: str, passages: List[Dict[str, Any]], prompt: str):
    return review_chat.check_answer(ctx, answer, passages, prompt)


def _chat_may_remember(ctx, req: "RagChatRequest", prompt: str, answer: str) -> bool:
    if chat_safety.dong_0(prompt):             # cờ CHAT_ESCALATE_V2: tin nhắn dòng 0 không bao giờ vào bộ nhớ
        return False
    if getattr(ctx, "tai_lieu", False):        # bước 4d: lượt kèm tài liệu từ ô chat không đi qua trích fact
        return False
    return review_chat.may_remember(ctx, prompt, answer)


def _chat_contract_meta(ctx, mat: List[str], kiem: Optional[Dict[str, int]] = None) -> Optional[Dict[str, Any]]:
    return review_chat.meta(ctx, mat, kiem)


def _review_meta_field(ctx, mat: List[str], kiem: Optional[Dict[str, int]] = None) -> Dict[str, Any]:
    m = review_chat.meta(ctx, mat, kiem)
    return {"review": m} if m else {}


def _review_pointer_after_save(owner: str, rid: str, result: Dict[str, Any]) -> None:
    """Con trỏ bộ nhớ sau khi lưu lần rà soát; chạy nền (một lời gọi embedding cho câu cố định, không dữ liệu HĐ)."""
    if not memory_manager or not review_flags.on(review_flags.CHAT_CONTEXT):
        return
    from datetime import date as _date

    def run() -> None:
        try:
            review_chat.pointer_after_save(memory_manager, owner, rid, result, _date.today().isoformat())
        except Exception as e:
            print(f"[ChatContract] ghi con trỏ lỗi: {type(e).__name__}")
    threading.Thread(target=run, daemon=True).start()


def _review_pointer_delete(owner: str, rid: Optional[str]) -> None:
    if not memory_manager:
        return
    try:
        review_chat.pointer_delete(memory_manager, owner, rid)
    except Exception as e:
        print(f"[ChatContract] xoá con trỏ lỗi: {type(e).__name__}")


def _review_owner(user_id: Optional[str], authorization: Optional[str]) -> str:
    """uid đã xác thực (token); không có → 401."""
    uid = resolve_user_id(user_id, authorization)
    if not uid:
        raise HTTPException(status_code=401, detail="Không xác định được người dùng")
    return uid


def _require_review_history() -> ReviewHistory:
    h = _get_review_history()
    if h is None:
        raise HTTPException(status_code=503, detail="Lịch sử chưa được cấu hình (thiếu MONGODB_URI)")
    return h


def _review_web_search(query: str) -> List[Dict[str, Any]]:
    """Cùng công cụ web_search của chat (Tavily + lọc độ tin cậy nguồn)."""
    _, hits = execute_agent_tool(
        "web_search", {"query": query},
        retriever=two_stage_retriever, neo4j_driver=neo4j_driver, rerank_query=query,
    )
    return hits


_review_drafts_store = None


def _review_drafts():
    """Bản nháp v2 (services/contract_review/drafts.py): Mongo khi có MONGODB_URI, không thì bộ nhớ tiến trình."""
    global _review_drafts_store
    if _review_drafts_store is None:
        from services.contract_review import drafts
        try:
            _review_drafts_store = drafts.MongoDrafts.from_env() or drafts.MemoryDrafts()
        except Exception as e:
            print(f"[ReviewDrafts] Mongo lỗi ({type(e).__name__}) → dùng bộ nhớ tiến trình")
            _review_drafts_store = drafts.MemoryDrafts()
    return _review_drafts_store


_review_unsupported_store = None


def _review_unsupported_stats():
    """Đếm tên loại HĐ chưa hỗ trợ theo tháng (bước 4e, unsupported_stats.py): chỉ tên loại + số lần."""
    global _review_unsupported_store
    if _review_unsupported_store is None:
        from services.contract_review import unsupported_stats
        try:
            _review_unsupported_store = unsupported_stats.MongoStats.from_env() or unsupported_stats.MemoryStats()
        except Exception as e:
            print(f"[ReviewUnsupported] Mongo lỗi ({type(e).__name__}) → dùng bộ nhớ tiến trình")
            _review_unsupported_store = unsupported_stats.MemoryStats()
    return _review_unsupported_store


@app.get("/admin/review/unsupported-types")
def admin_review_unsupported_types(months: int = 6, admin: Dict[str, Any] = Depends(require_admin)) -> Dict[str, Any]:
    """Tên loại hợp đồng chưa hỗ trợ mà người dùng đã gửi, đếm theo tháng (03-thiet-ke.md mục 12)."""
    if not review_flags.on(review_flags.TYPE_GATE):
        raise HTTPException(status_code=404, detail="Not Found")
    return {"items": _review_unsupported_stats().list(max(1, min(months, 24)))}


@app.post("/review/intake")
async def review_intake_endpoint(
    request: Request,
    file: Optional[UploadFile] = File(default=None),
    url: str = Form(default=""),
    text: str = Form(default=""),
    cau_hoi: str = Form(default=""),
    uid: str = Depends(require_login),
) -> Dict[str, Any]:
    """
    Cờ DOC_REVIEW_CHAT_INTAKE (bước 4d, 03-thiet-ke.md mục 14): tài liệu gửi vào ô chat → lấy chữ (như /review) →
    che → nhận diện hợp đồng (code; LLM trên phần đầu bản đã che chỉ khi chưa chắc) → hành động cho ô chat
    (de_nghi | xac_nhan_loai | chua_ho_tro | chay_luon | hoi_dap). Lưu bản nháp đã che 30 phút (`intake_id`);
    trả `anh_xa` cho trình duyệt giữ. Không rà soát, không tra cứu.
    """
    if not review_flags.chat_intake():
        raise HTTPException(status_code=404, detail="Not Found")
    _rate_check("question", uid, request)          # có thể gọi LLM: tính vào rate limit, không trừ trần/ngày
    data: Optional[bytes] = None
    filename = content_type = ""
    if file is not None and file.filename:
        data = await file.read(doc_review.MAX_UPLOAD_BYTES + 1)
        filename, content_type = file.filename, file.content_type or ""
    try:
        # Bước 4b: bản scan (file hoặc link) → vùng viết tay để trống khi nhận diện, xác nhận ở bước [Rà soát]
        tl, raw, warnings, source = await asyncio.to_thread(
            review_v2.doc_dau_vao, data, filename, content_type, url.strip(), text.strip())
        if tl is not None:
            return await asyncio.to_thread(review_v2.intake_scan, oai_client, tl, store=_review_drafts(), owner=uid,
                                           source=source, cau_hoi=cau_hoi.strip()[:500])
        return await asyncio.to_thread(review_v2.intake, oai_client, raw, store=_review_drafts(), owner=uid,
                                       source=source, warnings=warnings, cau_hoi=cau_hoi.strip()[:500])
    except (doc_review.ReviewError, review_v2.V2Error) as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/review/prepare")
async def review_prepare(
    request: Request,
    file: Optional[UploadFile] = File(default=None),
    url: str = Form(default=""),
    text: str = Form(default=""),
    intake_id: str = Form(default=""),
    contract_type: str = Form(default=""),
    ten_loai: str = Form(default=""),
    uid: str = Depends(require_login),
) -> Dict[str, Any]:
    """
    Cờ DOC_REVIEW_V2 (bước 4): lấy chữ → che dữ liệu cá nhân → gợi ý loại HĐ, các bên, ngày ký; lưu bản nháp đã che
    30 phút. Trả `anh_xa` (nhãn → giá trị thật) cho trình duyệt giữ; backend không lưu bảng này.
    Bước 4d: `intake_id` (bản nháp của /review/intake) thay cho file/link/chữ; `contract_type` là loại người dùng đã
    chọn ở thẻ trong chat. Không trả `anh_xa` (trình duyệt đã giữ từ bước intake).
    """
    if not review_flags.on(review_flags.V2):
        raise HTTPException(status_code=404, detail="Not Found")
    _rate_check("question", uid, request)          # có thể gọi LLM: tính vào rate limit, không trừ trần/ngày
    if intake_id.strip() and review_flags.chat_intake():
        try:
            return await asyncio.to_thread(review_v2.prepare_from_intake, oai_client, store=_review_drafts(), owner=uid,
                                           intake_id=intake_id.strip().lower(), contract_type=contract_type.strip(),
                                           ten_loai=ten_loai)
        except review_v2.V2Error as e:
            raise HTTPException(status_code=400, detail=str(e))
    data: Optional[bytes] = None
    filename = content_type = ""
    if file is not None and file.filename:
        data = await file.read(doc_review.MAX_UPLOAD_BYTES + 1)
        filename, content_type = file.filename, file.content_type or ""
    try:
        # Bước 4b (cờ DOC_REVIEW_HANDWRITING): PDF scan / ảnh (file hoặc link) → OCR trên máy chủ, vùng viết tay cần
        # xác nhận
        tl, raw, warnings, source = await asyncio.to_thread(
            review_v2.doc_dau_vao, data, filename, content_type, url.strip(), text.strip())
        if tl is not None:
            return await asyncio.to_thread(review_v2.prepare_scan, oai_client, tl, store=_review_drafts(), owner=uid,
                                           source=source)
        return await asyncio.to_thread(review_v2.prepare, oai_client, raw, store=_review_drafts(), owner=uid,
                                       source=source, warnings=warnings)
    except (doc_review.ReviewError, review_v2.V2Error) as e:
        raise HTTPException(status_code=400, detail=str(e))


# ── Vùng viết tay của bản scan (bước 4b, 03-thiet-ke.md mục 1, 9) — logic ở services/contract_review/v2.py ──
_DRAFT_ID = re.compile(r"[0-9a-f]{32}")


def _review_handwriting_on(draft_id: str) -> str:
    if not (review_flags.on(review_flags.V2) and review_flags.on(review_flags.HANDWRITING)):
        raise HTTPException(status_code=404, detail="Not Found")
    did = (draft_id or "").strip().lower()
    if not _DRAFT_ID.fullmatch(did):
        raise HTTPException(status_code=404, detail="Not Found")
    return did


@app.get("/review/drafts/{draft_id}/regions/{rid}.jpg")
def review_region_image(draft_id: str, rid: int, uid: str = Depends(require_login)) -> Response:
    """Ảnh cắt một vùng (chỉ chủ bản nháp, hết hạn cùng bản nháp). Không lưu ở đâu ngoài bộ nhớ tiến trình."""
    data = review_v2.anh_vung(uid, _review_handwriting_on(draft_id), rid)
    if data is None:
        raise HTTPException(status_code=404, detail="Not Found")
    return Response(content=data, media_type="image/jpeg", headers={"Cache-Control": "private, no-store"})


@app.get("/review/drafts/{draft_id}/regions/suggestions")
async def review_region_suggestions(draft_id: str, uid: str = Depends(require_login)) -> Dict[str, Any]:
    """Cờ DOC_REVIEW_HANDWRITING_OCR: gợi ý chữ (VietOCR chạy trên máy chủ) cho vùng chưa xác nhận; tắt → rỗng.
    Gợi ý không phải xác nhận, không lưu vào bản nháp hay lịch sử."""
    did = _review_handwriting_on(draft_id)
    try:
        return await asyncio.to_thread(review_v2.goi_y_vung, uid, did)
    except review_v2.V2Error as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/review/drafts/{draft_id}/regions")
async def review_region_confirm(draft_id: str, request: Request, uid: str = Depends(require_login)) -> Dict[str, Any]:
    """Body `{"vung": [{"id", "trang_thai": xac_nhan|sua|bo_qua, "chu"?}]}` → ghép, che lại, bóc trường như
    /review/prepare → bản nháp MỚI (`draft_id`, `anh_xa` mới)."""
    did = _review_handwriting_on(draft_id)
    _rate_check("question", uid, request)          # có thể gọi LLM bóc trường: tính vào rate limit
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Dữ liệu gửi lên không hợp lệ")
    items = body.get("vung") if isinstance(body, dict) else None
    try:
        return await asyncio.to_thread(review_v2.xac_nhan_vung, oai_client, store=_review_drafts(), owner=uid,
                                       draft_id=did, items=items)
    except (doc_review.ReviewError, review_v2.V2Error) as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/review/analyze")
async def review_analyze(
    file: Optional[UploadFile] = File(default=None),
    url: str = Form(default=""),
    text: str = Form(default=""),
    user_id: str = Form(default=""),
    save: bool = Form(default=True),
    save_original: bool = Form(default=False),
    draft_id: str = Form(default=""),
    party: str = Form(default=""),
    contract_type: str = Form(default=""),
    ten_loai: str = Form(default=""),
    signed_on: str = Form(default=""),
    tinh_trang: str = Form(default=""),
    uid: str = Depends(question_quota),
):
    """
    Tóm tắt + cảnh báo rủi ro pháp lý cho văn bản (file PDF/DOCX/TXT, link, hoặc chữ dán vào).
    SSE: status {stage: extract|analyze|search|verify} → result | error.
    save=true và xác định được người dùng → lưu file gốc + kết quả vào lịch sử (result.history_id).
    Cờ DOC_REVIEW_PII_MASK bật: che dữ liệu cá nhân trước LLM/tra cứu/web, lịch sử lưu bản đã che và chỉ lưu file
    gốc khi save_original=true (mặc định không).
    """
    data: Optional[bytes] = None
    filename = content_type = ""
    if file is not None and file.filename:
        data = await file.read(doc_review.MAX_UPLOAD_BYTES + 1)
        filename, content_type = file.filename, file.content_type or ""
    url, text = url.strip(), text.strip()
    owner = uid if save else None  # user_id trong form bị bỏ qua — chỉ tin token
    if draft_id and review_flags.on(review_flags.V2):
        return _review_analyze_v2(uid, owner, draft_id, party, contract_type, ten_loai, signed_on, tinh_trang)

    def event_stream():
        def sse(ev: Dict[str, Any]) -> str:
            return f"data: {_json.dumps(ev, ensure_ascii=False, default=str)}\n\n"

        warnings: List[str] = []
        keep_bytes, keep_name, keep_ct = data, filename, content_type
        try:
            if data is not None:
                if len(data) > doc_review.MAX_UPLOAD_BYTES:
                    raise doc_review.ReviewError("File lớn hơn 15MB")
                yield sse(doc_review._status("extract", f"Đang đọc file {filename}…"))
                raw, warnings = doc_review.text_from_bytes(data, filename, content_type)
                source = {"type": "file", "name": filename}
            elif url:
                yield sse(doc_review._status("extract", "Đang tải nội dung từ link…"))
                body, ct, final_url = doc_review.fetch_link(url)
                path = _urlparse(final_url).path
                raw, warnings = doc_review.text_from_bytes(body, path, ct)
                source = {"type": "url", "url": url}
                if "html" not in ct.lower():
                    # Lưu bản tải về (PDF/DOCX…) phòng khi link sau này không còn
                    keep_bytes, keep_ct = body, ct.split(";")[0].strip()
                    keep_name = path.rsplit("/", 1)[-1] or "van_ban"
            elif text:
                raw, source = text, {"type": "text"}
            else:
                raise doc_review.ReviewError("Hãy chọn file, dán link hoặc dán nội dung văn bản")
        except doc_review.ReviewError as e:
            yield sse({"type": "error", "message": str(e)})
            return

        on_result = None
        history = _get_review_history() if owner else None
        if history is not None:
            def on_result(result: Dict[str, Any], doc_text: str) -> Dict[str, Any]:
                rid = history.save(owner, result, text=doc_text, file_bytes=keep_bytes,
                                   filename=keep_name, content_type=keep_ct)
                _review_pointer_after_save(owner, rid, result)
                return {"history_id": rid}

        events = doc_review.review_events
        if review_flags.on(review_flags.PII_MASK):
            events = partial(v1_pii.review_events, doc_review.review_events)
            if review_flags.on(review_flags.CHAT_CONTEXT):     # bước 4c: trả bảng ánh xạ cho trình duyệt che lại tóm tắt
                events = partial(events, tra_anh_xa=True)
            if not save_original:
                keep_bytes = None             # file gốc có dữ liệu cá nhân: chỉ lưu khi người dùng chọn
        for ev in events(oai_client, _review_search, raw, source=source,
                         warnings=warnings, on_result=on_result, web_search=_review_web_search):
            yield sse(ev)

    meter_tags = {"request_id": usage_meter.new_request_id(), "user_id": uid, "endpoint": "doc_review"}
    return StreamingResponse(with_heartbeat(usage_meter.scoped_iter(event_stream(), meter_tags), SSE_HEARTBEAT_S),
                             media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


def _review_analyze_v2(uid: str, owner: Optional[str], draft_id: str, party: str, contract_type: str,
                       ten_loai: str, signed_on: str, tinh_trang: str = "") -> StreamingResponse:
    """Bước 4: phân tích bản nháp đã che theo bên người dùng chọn; kết quả vẫn đã che (trình duyệt thay nhãn)."""
    history = _get_review_history() if owner else None
    on_result = None
    if history is not None:
        def on_result(result: Dict[str, Any], doc_text: str) -> Dict[str, Any]:
            rid = history.save(owner, result, text=doc_text)   # không giữ file gốc
            _review_pointer_after_save(owner, rid, result)
            return {"history_id": rid}

    def event_stream():
        for ev in review_v2.analyze_events(
                doc_review.review_events, oai_client, _review_search, store=_review_drafts(), owner=uid,
                draft_id=draft_id.strip(), party=party.strip(), contract_type=contract_type.strip() or None,
                ten_loai=ten_loai.strip() or None, signed_on=signed_on.strip() or None,
                on_result=on_result, web_search=_review_web_search, stats=_review_unsupported_stats(),
                **({"tinh_trang": tinh_trang.strip() or None} if review_flags.on(review_flags.REMEDIES) else {})):
            yield f"data: {_json.dumps(ev, ensure_ascii=False, default=str)}\n\n"

    return StreamingResponse(with_heartbeat(event_stream(), SSE_HEARTBEAT_S), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/review/history")
def review_history_list(user_id: str = "", authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    owner = _review_owner(user_id, authorization)
    return {"items": _require_review_history().list(owner)}


@app.get("/review/history/{rid}")
def review_history_get(rid: str, user_id: str = "",
                       authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    owner = _review_owner(user_id, authorization)
    item = _require_review_history().get(owner, rid)
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy lượt rà soát này")
    return item


@app.get("/review/history/{rid}/file")
def review_history_file(rid: str, user_id: str = "", authorization: Optional[str] = Header(default=None)):
    from urllib.parse import quote
    from fastapi.responses import Response

    owner = _review_owner(user_id, authorization)
    got = _require_review_history().get_file(owner, rid)
    if not got:
        raise HTTPException(status_code=404, detail="Lượt rà soát này không có file gốc")
    data, name, ct = got
    return Response(content=data, media_type=ct, headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(name)}",
        "Cache-Control": "private, no-store",
    })


@app.delete("/review/history/{rid}")
def review_history_delete(rid: str, user_id: str = "",
                          authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    owner = _review_owner(user_id, authorization)
    if not _require_review_history().delete(owner, rid):
        raise HTTPException(status_code=404, detail="Không tìm thấy lượt rà soát này")
    _review_pointer_delete(owner, rid)
    return {"ok": True}


@app.delete("/review/history")
def review_history_delete_all(user_id: str = "",
                              authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    owner = _review_owner(user_id, authorization)
    n = _require_review_history().delete_all(owner)
    _review_pointer_delete(owner, None)
    return {"ok": True, "deleted": n}


class MemorySettingsRequest(BaseModel):
    mode: Literal["no_sensitive", "full", "off"]


@app.get("/memory/{user_id}/settings")
def get_memory_settings(user_id: str, authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    """Chế độ bộ nhớ: no_sensitive (mặc định) | full | off."""
    if not memory_manager:
        raise HTTPException(status_code=503, detail="Memory service không khả dụng")
    uid = _enforce_user_match(user_id, authorization)
    return {"user_id": uid, "mode": memory_manager.get_mode(uid)}


@app.put("/memory/{user_id}/settings")
def put_memory_settings(user_id: str, req: MemorySettingsRequest,
                        authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    if not memory_manager:
        raise HTTPException(status_code=503, detail="Memory service không khả dụng")
    uid = _enforce_user_match(user_id, authorization)
    try:
        return {"user_id": uid, "mode": memory_manager.set_mode(uid, req.mode)}
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.post("/tts")
async def text_to_speech(req: dict, uid: str = Depends(tts_access)):
    from services.history import save_tts_url

    text    = (req.get("text") or "").strip()
    voice   = req.get("voice", "nova")
    chat_id = req.get("chat_id", "")
    msg_idx = req.get("msg_idx")

    if not text:
        return {"error": "text is required"}

    text = _strip_markdown(text)

    # ── Tạo audio bytes ───────────────────────────────────────────────────────
    tts_client  = OpenAI()
    audio_bytes = b""
    tts_started = time.monotonic()
    with tts_client.audio.speech.with_streaming_response.create(
        model="tts-1",
        voice=voice,
        input=text,
        response_format="mp3",
    ) as response:
        for chunk in response.iter_bytes(chunk_size=4096):
            audio_bytes += chunk
    usage_meter.record("tts", "tts-1", provider="openai", units=len(text), user_id=uid, endpoint="tts",
                       latency_ms=(time.monotonic() - tts_started) * 1000)

    # ── Upload lên Firebase Storage ───────────────────────────────────────────
    firebase_url = None
    if firebase_admin._apps and _FIREBASE_BUCKET:
        try:
            file_name = f"tts/{chat_id or 'unknown'}/{_uuid.uuid4().hex}.mp3"
            bucket    = fb_storage.bucket(_FIREBASE_BUCKET)   # ← explicit bucket name
            blob      = bucket.blob(file_name)

            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
                tmp.write(audio_bytes)
                tmp_path = tmp.name

            blob.upload_from_filename(tmp_path, content_type="audio/mpeg")
            os.unlink(tmp_path)

            blob.make_public()
            firebase_url = blob.public_url
            print(f"[TTS] Uploaded: {firebase_url}")

            if chat_id and msg_idx is not None:
                save_tts_url(chat_id, int(msg_idx), firebase_url)

        except Exception as e:
            print(f"[TTS Firebase] Lỗi upload: {e}")
    else:
        print("[TTS] Firebase chưa init — fallback stream trực tiếp")

    # ── Trả về ────────────────────────────────────────────────────────────────
    if firebase_url:
        return {"url": firebase_url, "chat_id": chat_id, "msg_idx": msg_idx}

    # Fallback: stream audio trực tiếp
    def generate():
        yield audio_bytes

    return StreamingResponse(
        generate(),
        media_type="audio/mpeg",
        headers={"Cache-Control": "no-cache"},
    )

@app.post("/stt")
async def speech_to_text(file: UploadFile = File(...), uid: str = Depends(stt_access)):
    from fastapi import UploadFile, File
    
    audio_bytes = await file.read()
    
    with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name
    
    try:
        stt_client = OpenAI()
        with open(tmp_path, "rb") as audio_file:
            stt_started = time.monotonic()
            transcription = stt_client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                language="vi",
                response_format="verbose_json",  # có duration (giây) → tính tiền theo phút
            )
        usage_meter.record("stt", "whisper-1", provider="openai", units=float(getattr(transcription, "duration", 0) or 0),
                           user_id=uid, endpoint="stt", latency_ms=(time.monotonic() - stt_started) * 1000)
        return {"text": transcription.text}
    finally:
        os.unlink(tmp_path)