"""
Đầu nối LLM thứ hai: gateway chuẩn OpenAI (`/v1/chat/completions`, gọi được model Claude và Gemini), đặt CẠNH OpenAI.

Chỉ lời gọi chat (`client.chat.completions.create`) được định tuyến. Mọi thứ khác (embedding, TTS, STT…) vẫn đi
OpenAI: index Milvus, semantic cache và bộ nhớ dựng bằng `text-embedding-3-small` (1536 chiều), đổi model embedding là
phải dựng lại index.

Biến môi trường. Chưa đặt `LLM_GATEWAY_API_KEY` thì `make_client()` trả đúng `OpenAI()` như trước, không đổi gì:
  LLM_GATEWAY_API_KEY    key của gateway (không ghi log, không in)
  LLM_GATEWAY_BASE_URL   mặc định https://blue-llm.up.railway.app/v1
  LLM_GATEWAY_AGENT_MODEL  thay cho model của agent và rà soát (lời gọi có model = OPENAI_AGENT_MODEL, production
                         gpt-4.1); mặc định claude-sonnet-5-5, cùng hạng "cân bằng"
  LLM_GATEWAY_MODEL      thay cho mọi model OpenAI khác (OPENAI_MODEL gpt-4o-mini: viết lại câu hỏi, phạm vi, tiêu đề,
                         bộ nhớ); mặc định claude-haiku-5-5, cùng hạng "nhanh, rẻ". Gateway không có model GPT.
  LLM_GATEWAY_MODEL_MAP  tuỳ chọn, ánh xạ riêng từng model OpenAI, thắng hai biến trên: "gpt-4.1=claude-opus-5-5"
  LLM_GATEWAY_REASONING_EFFORT  mặc định none: tắt bước "suy nghĩ" của model qua gateway. Token suy nghĩ ăn vào
                         max_tokens của code → câu trả lời rỗng/cụt. Đặt rỗng để không gửi tham số này.
  LLM_GATEWAY_REASONING_EFFORT_MAP  mức riêng theo model gateway, "model=mức,…"; mặc định REASONING_THEO_MODEL.
                         Gateway hiểu tham số khác nhau theo model (đo 23/12/2026, JSON ~20 token):
                           claude-haiku-5-5: none → 0 token suy nghĩ; minimal → hết 60/60 token vào suy nghĩ
                           claude-sonnet-5-5: none → ~130–180 token suy nghĩ; minimal/low → 0
                           gemini-3.5-flash: none, minimal đều 0; không gửi → hết max_tokens vào suy nghĩ
  LLM_PROVIDER           openai (mặc định): gọi OpenAI trước | gateway: mọi lời gọi chat đi gateway
  LLM_GATEWAY_FALLBACK   1/true: khi LLM_PROVIDER=openai mà OpenAI hết credit → gọi lại đúng lời gọi đó qua gateway

Lưu ý dữ liệu: gateway là máy chủ trung gian của bên thứ ba; nội dung chat (và văn bản hợp đồng ĐÃ CHE ở luồng rà
soát) đi qua đó như đi qua OpenAI.
"""
from __future__ import annotations

import os
from typing import Any

DEFAULT_BASE_URL = "https://blue-llm.up.railway.app/v1"
DEFAULT_MODEL = "claude-haiku-5-5"
DEFAULT_AGENT_MODEL = "claude-sonnet-5-5"
REASONING_THEO_MODEL = {"claude-sonnet-5-5": "minimal"}
# Dấu hiệu "hết credit" trong lỗi của OpenAI (như evaluation/eval_review.py QUOTA_MARKERS).
HET_CREDIT = ("insufficient_quota", "no credits", "billing_hard_limit", "exceeded your current quota")


def _bat(name: str) -> bool:
    return (os.getenv(name) or "").strip().lower() in ("1", "true", "yes", "on")


def la_het_credit(err: BaseException) -> bool:
    """Lỗi OpenAI do hết credit/hạn mức tài khoản (không phải rate limit tạm thời hay lỗi nội dung)."""
    status = getattr(err, "status_code", None)
    if status not in (None, 400, 401, 402, 403, 429):
        return False
    text = " ".join(str(x) for x in (err, getattr(err, "code", None), getattr(err, "body", None)) if x).lower()
    return any(m in text for m in HET_CREDIT)


def _danh_dau(obj: Any, provider: str, model: Any) -> Any:
    """Ghi lên response/stream/lỗi: lời gọi thật sự đã chạy ở đâu, bằng model nào (usage_meter đọc qua da_chay)."""
    try:
        object.__setattr__(obj, "_llm_da_chay", (provider, str(model or "")))
    except (AttributeError, TypeError):
        pass
    return obj


def da_chay(obj: Any, model: Any = "") -> tuple[str, str]:
    """(nhà cung cấp, model) thật sự đã chạy; không có dấu (client OpenAI nguyên bản) → openai + model đã yêu cầu."""
    dau = getattr(obj, "_llm_da_chay", None)
    return dau if isinstance(dau, tuple) else ("openai", str(model or ""))


class _Completions:
    def __init__(self, router: "RoutedClient") -> None:
        self._r = router

    def create(self, **kw: Any) -> Any:
        return self._r._create(**kw)


class _Chat:
    def __init__(self, router: "RoutedClient") -> None:
        self.completions = _Completions(router)


class RoutedClient:
    """Bọc client OpenAI: `chat.completions.create` đi OpenAI hoặc gateway theo cấu hình; thuộc tính khác → OpenAI."""

    def __init__(self, openai_client: Any, gateway_client: Any, *, model: str, provider: str = "openai",
                 fallback: bool = False, model_map: dict[str, str] | None = None,
                 reasoning_effort: str | None = "none", reasoning_map: dict[str, str] | None = None) -> None:
        self._openai = openai_client
        self._gateway = gateway_client
        self.gateway_model = model
        self.model_map = dict(model_map or {})
        self.reasoning_effort = reasoning_effort or None
        self.reasoning_map = dict(REASONING_THEO_MODEL if reasoning_map is None else reasoning_map)
        self.provider = provider
        self.fallback = fallback
        self.chat = _Chat(self)

    def __getattr__(self, name: str) -> Any:            # embeddings, audio, models… → OpenAI
        return getattr(self._openai, name)

    def model_cho(self, model: Any) -> str:
        return self.model_map.get(str(model or ""), self.gateway_model)

    def _qua_gateway(self, kw: dict[str, Any]) -> Any:
        kw = {**kw, "model": self.model_cho(kw.get("model"))}
        effort = self.reasoning_map.get(kw["model"], self.reasoning_effort) if self.reasoning_effort else None
        if effort and "reasoning_effort" not in kw:
            kw["reasoning_effort"] = effort
        try:
            return _danh_dau(self._gateway.chat.completions.create(**kw), "gateway", kw["model"])
        except Exception as e:
            raise _danh_dau(e, "gateway", kw["model"])

    def _create(self, **kw: Any) -> Any:
        if self.provider == "gateway":
            return self._qua_gateway(kw)
        try:
            return self._openai.chat.completions.create(**kw)
        except Exception as e:
            if self.fallback and la_het_credit(e):
                print(f"[LLM] OpenAI hết credit → gateway ({self.model_cho(kw.get('model'))})")   # không log nội dung
                return self._qua_gateway(kw)
            raise


def doc_model_map(spec: str, ten: str = "LLM_GATEWAY_MODEL_MAP") -> dict[str, str]:
    """"a=b,c=d" → {"a": "b", "c": "d"}; mục sai dạng → ValueError (cấu hình sai thì báo ngay lúc khởi động)."""
    out: dict[str, str] = {}
    for part in (spec or "").split(","):
        if not part.strip():
            continue
        src, sep, dst = part.partition("=")
        if not sep or not src.strip() or not dst.strip():
            raise ValueError(f"{ten} sai dạng ở mục {part.strip()!r} (cần a=b)")
        out[src.strip()] = dst.strip()
    return out


def make_client() -> Any:
    """Client dùng chung cho chat + embedding. Không cấu hình gateway → `OpenAI()` nguyên bản."""
    from openai import OpenAI

    base = OpenAI()
    key = (os.getenv("LLM_GATEWAY_API_KEY") or "").strip()
    if not key:
        return base
    provider = (os.getenv("LLM_PROVIDER") or "openai").strip().lower()
    if provider not in ("openai", "gateway"):
        raise ValueError("LLM_PROVIDER phải là openai hoặc gateway")
    gateway = OpenAI(base_url=(os.getenv("LLM_GATEWAY_BASE_URL") or DEFAULT_BASE_URL).strip(), api_key=key,
                     timeout=120.0)
    model = (os.getenv("LLM_GATEWAY_MODEL") or DEFAULT_MODEL).strip()
    fallback = _bat("LLM_GATEWAY_FALLBACK")
    model_map: dict[str, str] = {}
    agent = (os.getenv("OPENAI_AGENT_MODEL") or "").strip()
    if agent:
        model_map[agent] = (os.getenv("LLM_GATEWAY_AGENT_MODEL") or DEFAULT_AGENT_MODEL).strip()
    model_map.update(doc_model_map(os.getenv("LLM_GATEWAY_MODEL_MAP") or ""))
    effort = os.getenv("LLM_GATEWAY_REASONING_EFFORT")
    effort = "none" if effort is None else effort.strip()
    reasoning_map = {**REASONING_THEO_MODEL,
                     **doc_model_map(os.getenv("LLM_GATEWAY_REASONING_EFFORT_MAP") or "",
                                     "LLM_GATEWAY_REASONING_EFFORT_MAP")}
    print(f"[LLM] gateway bật: provider={provider}, model={model}, map={model_map}, fallback={fallback}, "
          f"reasoning_effort={effort or '-'} {reasoning_map}")
    return RoutedClient(base, gateway, model=model, provider=provider, fallback=fallback, model_map=model_map,
                        reasoning_effort=effort, reasoning_map=reasoning_map)
