import re
import threading
from typing import Any, Dict, List, Optional
from services import chat_safety
from services.chat_safety import replies as safety_replies
from .agents_manager import AgentsManager
from .types import Decision, Action
from .quick_agent import meta_conversation_fallback, try_quick_answer
from .spam_agent import SpamAgent

# Tắt cờ: nạp mô hình cảm xúc ngay lúc import như trước. Bật cờ: không nạp; tắt lại lúc đang chạy thì nạp ở lần cần đầu tiên.
_manager = None if chat_safety.on() else AgentsManager()
_manager_lock = threading.Lock()


def _get_manager() -> AgentsManager:
    global _manager
    if _manager is None:
        with _manager_lock:
            if _manager is None:
                _manager = AgentsManager()
    return _manager


def normalize(text: str) -> str:
    t = text.strip().lower()
    t = re.sub(r"\s+", " ", t)
    return t

def _run_v2(prompt: str, history: Optional[List[Any]]) -> Decision:
    """Cờ CHAT_ESCALATE_V2 (docs/specs/escalate-v2/README.md): chỉ code, không gọi mô hình cảm xúc."""
    p_norm = prompt.strip().lower()
    kq = chat_safety.xet(prompt)
    if kq.nhan != "luat" or kq.mat_nguoi:
        if kq.co_luat:
            return Decision(action=Action.PROCEED, sentiment="neutral", normalized_prompt=p_norm, safety=kq)
        return Decision(action=Action.SAFETY if kq.dong_0 else Action.REPLY, reason=kq.nhan,
                        answer_text=safety_replies.tra_loi_ngay(kq), normalized_prompt=p_norm, safety=kq)
    if not chat_safety.co_viec_luat(prompt):              # câu có việc pháp luật thì luôn trả lời luật (dòng 4)
        chao = chat_safety.la_cau_chao(prompt)            # "vợ đòi chia nhà, tôi phải làm gì" không phải câu chào
        quick = try_quick_answer(prompt) if chao else None
        ans = quick or (meta_conversation_fallback(prompt) if chao else None)
        if ans:
            return Decision(action=Action.QUICK_ANSWER, reason="quick_question_match" if quick else "meta_conversation",
                            answer_text=ans, normalized_prompt=p_norm)
        spam = SpamAgent().run(prompt, history or [])
        if spam.get("is_spam"):
            return Decision(action=Action.SPAM, reason=", ".join(map(str, spam.get("reasons") or [])),
                            answer_text=safety_replies.SPAM, normalized_prompt=p_norm)
    return Decision(action=Action.PROCEED, sentiment="neutral", normalized_prompt=p_norm)


def run_pre_retrieve(prompt: str, history: Optional[List[Any]] = None) -> Decision:
    """
    Chạy tầng pre-retrieve để xác định hướng xử lý trước khi gửi vào RAG.
    Trả về Decision với cùng cấu trúc như pipeline.py gốc.
    """
    if chat_safety.on():
        return _run_v2(prompt, history)

    # Normalize prompt
    p_norm = prompt.strip().lower()

    # Chào hỏi / meta — ưu tiên trước cache & RAG
    quick_ans = try_quick_answer(prompt)
    if quick_ans:
        return Decision(
            action=Action.QUICK_ANSWER,
            reason="quick_question_match",
            answer_text=quick_ans,
            normalized_prompt=p_norm,
        )
    meta_ans = meta_conversation_fallback(prompt)
    if meta_ans:
        return Decision(
            action=Action.QUICK_ANSWER,
            reason="meta_conversation",
            answer_text=meta_ans,
            normalized_prompt=p_norm,
        )

    results: Dict[str, Any] = _get_manager().analyze(prompt, history or [])
    action = results["action"]

    # Quyết định action theo cấu trúc gốc
    if action == "quick":
        return Decision(
            action=Action.QUICK_ANSWER,
            reason="quick_question_match",
            answer_text=results.get("answer_text", ""),
            normalized_prompt=p_norm,
        )
    
    if action == "spam":
        return Decision(
            action=Action.SPAM,
            reason=results.get("reason", ""),
            normalized_prompt=p_norm,
        )

    if action == "escalate":
        return Decision(
            action=Action.ESCALATE,
            reason=results.get("reason", ""),
            normalized_prompt=p_norm,
        )

    # B3: Mặc định — tiếp tục pipeline RAG
    return Decision(
        action=Action.PROCEED,
        sentiment=results.get("sentiment", ""),
        normalized_prompt=p_norm,
    )
