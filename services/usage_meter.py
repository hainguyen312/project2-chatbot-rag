"""
Đo token / chi phí API THẬT trên production → bảng MySQL `usage_calls`.

Mỗi lần gọi API trả phí (OpenAI chat/embedding/TTS/STT, Tavily) ghi một dòng: chức năng,
model, token vào / token vào được cache / token ra, độ trễ, USD (theo bảng giá admin
services/evalhub/pricing.py). Các lần gọi của cùng một câu hỏi chung `request_id`.

Thiết kế:
- Không chặn request: record() chỉ bỏ vào hàng đợi; một thread nền gom lô rồi INSERT.
- Không làm hỏng request: mọi lỗi đo/ghi chỉ in log.
- Nhãn (request_id, user_id, endpoint) đi theo contextvars: bind() trong endpoint thường;
  scoped_iter() cho generator của StreamingResponse (mỗi bước có thể chạy ở thread khác).
"""
from __future__ import annotations

import contextvars
import json
import os
import queue
import re
import threading
import time
import traceback
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Any, Iterator, Optional

from services.llm_client import da_chay

TABLE_SQL = """CREATE TABLE IF NOT EXISTS usage_calls (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    ts DATETIME(3) NOT NULL,              -- UTC
    day_vn DATE NOT NULL,                 -- ngày theo giờ Việt Nam (GMT+7), để gom theo ngày
    feature VARCHAR(32) NOT NULL,
    provider VARCHAR(20) NOT NULL DEFAULT '',  -- nơi thật sự chạy: openai | gateway | tavily
    model VARCHAR(80) NOT NULL DEFAULT '',     -- model thật sự chạy, không phải model code yêu cầu
    endpoint VARCHAR(40) NULL,
    request_id VARCHAR(40) NULL,
    user_id VARCHAR(128) NULL,
    tokens_in INT NOT NULL DEFAULT 0,     -- gồm cả phần được cache
    cached_in INT NOT NULL DEFAULT 0,
    tokens_out INT NOT NULL DEFAULT 0,
    units DOUBLE NULL,                    -- TTS: ký tự · STT: giây · Tavily: lần gọi
    usd DECIMAL(16, 10) NULL,             -- đủ nhỏ cho một lần nhúng câu hỏi (~0,0000004 USD) · NULL: model chưa có trong bảng giá
    latency_ms INT NULL,
    ok TINYINT NOT NULL DEFAULT 1,
    extra JSON NULL,
    KEY ix_day (day_vn, feature),
    KEY ix_req (request_id),
    KEY ix_user (user_id, day_vn)
) CHARACTER SET utf8mb4"""

VN = timezone(timedelta(hours=7))
ENABLED = os.getenv("USAGE_METER", "1") != "0"

# Giá không theo token (USD / đơn vị) — sửa bằng biến môi trường khi nhà cung cấp đổi giá.
UNIT_PRICES = {
    "tts-1": float(os.getenv("PRICE_TTS1_PER_1M_CHARS", "15")) / 1e6,       # $/ký tự
    "whisper-1": float(os.getenv("PRICE_WHISPER_PER_MIN", "0.006")) / 60,   # $/giây
    "tavily": float(os.getenv("PRICE_TAVILY_PER_CREDIT", "0.008")),         # $/credit (advanced = 2)
}

_ctx: contextvars.ContextVar[dict] = contextvars.ContextVar("usage_ctx", default={})
_q: "queue.Queue[dict]" = queue.Queue(maxsize=10_000)
_worker: Optional[threading.Thread] = None
_worker_lock = threading.Lock()
_prices_cache: tuple[float, dict] = (0.0, {})


# ── Nhãn theo request ────────────────────────────────────────────────────────
def new_request_id() -> str:
    return uuid.uuid4().hex[:16]


def current() -> dict:
    return dict(_ctx.get())


def bind(**tags: Any) -> None:
    """Gắn nhãn cho phần còn lại của context hiện tại (endpoint def chạy trong threadpool → không rò rỉ)."""
    _ctx.set({**_ctx.get(), **{k: v for k, v in tags.items() if v is not None}})


@contextmanager
def scope(**tags: Any) -> Iterator[None]:
    token = _ctx.set({**_ctx.get(), **{k: v for k, v in tags.items() if v is not None}})
    try:
        yield
    finally:
        _ctx.reset(token)


def scoped_iter(gen: Iterator, tags: dict) -> Iterator:
    """Bọc generator của StreamingResponse: mỗi bước next() chạy với nhãn `tags`.
    (Starlette chạy từng bước của generator đồng bộ trong threadpool, mỗi bước một context mới.)
    Đóng bọc (client ngắt) → đóng luôn generator gốc để nó dọn dẹp như trước."""
    try:
        while True:
            token = _ctx.set({**_ctx.get(), **tags})
            try:
                item = next(gen)
            except StopIteration:
                return
            finally:
                _ctx.reset(token)
            yield item
    finally:
        close = getattr(gen, "close", None)
        if close:
            token = _ctx.set({**_ctx.get(), **tags})
            try:
                close()
            finally:
                _ctx.reset(token)


def copy_context_run(fn, *args, **kwargs):
    """Chạy fn trong bản sao context hiện tại — dùng khi chuyển việc sang thread khác."""
    ctx = contextvars.copy_context()
    return lambda: ctx.run(fn, *args, **kwargs)


# ── Ghi ──────────────────────────────────────────────────────────────────────
def _prices() -> dict:
    global _prices_cache
    ts, p = _prices_cache
    if time.monotonic() - ts > 60:  # bảng giá admin có thể đổi; đọc lại mỗi phút
        try:
            from services.evalhub.pricing import load_prices

            p = load_prices()
        except Exception:
            p = p or {}
        _prices_cache = (time.monotonic(), p)
    return p


_NGAY_MODEL = re.compile(r"-(?:\d{4}-\d{2}-\d{2}|\d{8})$")


def _norm_model(model: str) -> str:
    """'gpt-4o-mini-2024-07-18' → 'gpt-4o-mini' nếu bảng giá chỉ có tên gốc. Chỉ bỏ đuôi ngày: 'gpt-4.1-nano' là model
    khác, không được lấy giá 'gpt-4.1'."""
    return model if model in _prices() else _NGAY_MODEL.sub("", model)


def price_usd(model: str, tokens_in: int = 0, cached_in: int = 0, tokens_out: int = 0,
              units: Optional[float] = None) -> Optional[float]:
    if model in UNIT_PRICES:
        return (units or 0) * UNIT_PRICES[model]
    p = _prices().get(_norm_model(model))
    if not p:
        return None
    p_cached = p.get("cached_in", p["in"])
    fresh = max(tokens_in - cached_in, 0)
    return (fresh * p["in"] + cached_in * p_cached + tokens_out * p["out"]) / 1e6


def record(feature: str, model: str = "", *, provider: str = "", tokens_in: int = 0, cached_in: int = 0, tokens_out: int = 0,
           units: Optional[float] = None, latency_ms: Optional[float] = None, ok: bool = True,
           extra: Optional[dict] = None, **tags: Any) -> None:
    if not ENABLED:
        return
    try:
        now = datetime.now(timezone.utc)
        row = {
            "ts": now.replace(tzinfo=None), "day_vn": now.astimezone(VN).date(),
            "feature": feature[:32], "provider": provider[:20], "model": (model or "")[:80],
            "tokens_in": int(tokens_in or 0), "cached_in": int(cached_in or 0), "tokens_out": int(tokens_out or 0),
            "units": units, "latency_ms": int(latency_ms) if latency_ms is not None else None, "ok": 1 if ok else 0,
            "usd": price_usd(model or feature, tokens_in, cached_in, tokens_out, units),
            "extra": json.dumps(extra, ensure_ascii=False, default=str) if extra else None,
        }
        ctx = {**_ctx.get(), **tags}
        row.update(endpoint=ctx.get("endpoint"), request_id=ctx.get("request_id"), user_id=ctx.get("user_id"))
        _ensure_worker()
        _q.put_nowait(row)
    except queue.Full:
        print("[UsageMeter] hàng đợi đầy — bỏ một bản ghi", flush=True)
    except Exception:
        traceback.print_exc()


def record_openai(feature: str, model: str, usage: Any, *, src: Any = None, reported: Optional[str] = None,
                  started: Optional[float] = None, ok: bool = True, extra: Optional[dict] = None) -> None:
    """usage: response.usage của chat completion / embedding (có thể None khi stream không trả usage).
    src: response, stream hoặc exception của lời gọi → biết nơi và model thật sự đã chạy (llm_client.da_chay).
    reported: tên model phía máy chủ báo lại; khác model đã gửi thì ghi theo tên này."""
    provider, model = da_chay(src, model)
    reported = reported or getattr(src, "model", None)
    if isinstance(reported, str) and reported and _NGAY_MODEL.sub("", reported) != _NGAY_MODEL.sub("", model):
        model = reported
    tin = getattr(usage, "prompt_tokens", 0) or 0
    tout = getattr(usage, "completion_tokens", 0) or 0
    details = getattr(usage, "prompt_tokens_details", None)
    cached = (getattr(details, "cached_tokens", 0) or 0) if details is not None else 0
    if usage is None:
        extra = {**(extra or {}), "usage_missing": True}
    record(feature, model, provider=provider, tokens_in=tin, cached_in=cached, tokens_out=tout, ok=ok, extra=extra,
           latency_ms=(time.monotonic() - started) * 1000 if started else None)


# ── Thread ghi nền ────────────────────────────────────────────────────────────
def _ensure_worker() -> None:
    global _worker
    if _worker and _worker.is_alive():
        return
    with _worker_lock:
        if not (_worker and _worker.is_alive()):
            _worker = threading.Thread(target=_run, name="usage-meter", daemon=True)
            _worker.start()


COLS = ("ts", "day_vn", "feature", "provider", "model", "endpoint", "request_id", "user_id", "tokens_in", "cached_in",
        "tokens_out", "units", "usd", "latency_ms", "ok", "extra")


def _connect():
    from services.lawdata.store import connect

    return connect()


def _run() -> None:
    table_ready = False
    while True:
        batch = [_q.get()]
        deadline = time.monotonic() + 2.0
        while len(batch) < 200 and time.monotonic() < deadline:
            try:
                batch.append(_q.get(timeout=max(deadline - time.monotonic(), 0.01)))
            except queue.Empty:
                break
        try:
            conn = _connect()
            try:
                with conn.cursor() as cur:
                    if not table_ready:
                        cur.execute(TABLE_SQL)
                        table_ready = True
                    cur.executemany(
                        f"INSERT INTO usage_calls ({', '.join(COLS)}) VALUES ({', '.join(['%s'] * len(COLS))})",
                        [tuple(r.get(c) for c in COLS) for r in batch])
                conn.commit()
            finally:
                conn.close()
        except Exception as e:
            print(f"[UsageMeter] ghi {len(batch)} bản ghi lỗi: {e}", flush=True)


def flush(timeout: float = 5.0) -> None:
    """Chờ hàng đợi ghi xong (dùng trong test/script)."""
    end = time.monotonic() + timeout
    while not _q.empty() and time.monotonic() < end:
        time.sleep(0.05)
