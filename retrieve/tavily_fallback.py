import copy
import hashlib
import os
import threading
import time
from collections import OrderedDict
from dotenv import load_dotenv  # thêm dòng này

load_dotenv()  # load trước khi getenv
from urllib.parse import urlparse
from tavily import TavilyClient

TAVILY_API_KEY  = os.getenv("TAVILY_API_KEY")
MAX_WEB_RESULTS = 5

client = TavilyClient(api_key=TAVILY_API_KEY)

# ── Trust config ──────────────────────────────────────────────
TRUSTED_DOMAINS = {
    "thuvienphapluat.vn":  1.0,
    "vbpl.vn":             1.0,
    "moj.gov.vn":          1.0,
    "phapdien.moj.gov.vn": 1.0,
    "quochoi.vn":          0.95,
    "chinhphu.vn":         0.9,
    "toaan.gov.vn":        0.9,
    "luatvietnam.vn":      0.85,
    "lawnet.vn":           0.85,
}

UNTRUSTED_PATTERNS = [
    "blogspot", "wordpress", "facebook", "tiktok",
    "youtube", "forum", "wiki", "123doc", "tailieu",
    "slideshare", "scribd",
]

LEGAL_KEYWORDS = [
    "điều", "khoản", "nghị định", "thông tư", "luật",
    "bộ luật", "quyết định", "quy định", "xử phạt",
    "điều khoản", "văn bản", "pháp luật", "hành chính",
]


# ── Trust scoring ─────────────────────────────────────────────
def _compute_trust_score(result: dict) -> float:
    url     = result.get("url", "")
    content = (result.get("noidung") or "").lower()
    title   = (result.get("ten") or "").lower()
    domain  = urlparse(url).netloc.replace("www.", "")

    domain_score = 0.4
    for trusted, score in TRUSTED_DOMAINS.items():
        if trusted in domain:
            domain_score = score
            break
    for pattern in UNTRUSTED_PATTERNS:
        if pattern in domain:
            domain_score = 0.1
            break

    keyword_hits  = sum(1 for kw in LEGAL_KEYWORDS if kw in content or kw in title)
    content_score = min(keyword_hits / 5, 1.0)

    return round(domain_score * 0.7 + content_score * 0.3, 3)


def _classify_trust(score: float) -> tuple[str, str]:
    """Trả về (trust_level, source_label)."""
    if score >= 0.7:
        return "high",   "[Web]"
    elif score >= 0.4:
        return "medium", "[Web - tham khảo]"
    else:
        return "low",    "[Web - không tin cậy]"


def _filter_and_score(results: list[dict]) -> list[dict]:
    scored = []
    for r in results:
        score        = _compute_trust_score(r)
        level, label = _classify_trust(score)

        if level == "low":
            print(f"[Trust] Loại bỏ ({score}): {r.get('url','')}")
            continue

        r["trust_score"]  = score
        r["trust_level"]  = level
        r["source_label"] = label
        r["source"]       = "web"
        scored.append(r)

    scored.sort(key=lambda x: x["trust_score"], reverse=True)
    print(f"[Trust] Còn lại: {len(scored)}/{len(results)} kết quả sau lọc")
    return scored


# ── Public API ────────────────────────────────────────────────
SEARCH_DEPTH = "advanced"
CREDITS = {"basic": 1, "advanced": 2}  # Tavily tính credit theo độ sâu tìm kiếm


# Lưu tạm kết quả tìm trong bộ nhớ của tiến trình: cùng một câu tìm trong 24 giờ không tốn thêm credit. Mất khi khởi động lại. Khoá là mã băm nên không
# giữ câu tìm; chỉ lưu khi có kết quả (lỗi hay rỗng thì lần sau tìm lại). TAVILY_CACHE_TTL_SECONDS=0 để tắt.
CACHE_TTL = float(os.getenv("TAVILY_CACHE_TTL_SECONDS", "86400"))
CACHE_MAX = 500
_cache: "OrderedDict[str, tuple[float, list[dict]]]" = OrderedDict()
_cache_lock = threading.Lock()


def _cache_key(query: str, top_k: int) -> str:
    return hashlib.sha256(f"{SEARCH_DEPTH}|{top_k}|{' '.join(query.lower().split())}".encode()).hexdigest()


def _cache_get(key: str) -> list[dict] | None:
    with _cache_lock:
        luc, kq = _cache.get(key, (0.0, None))
        if kq is None:
            return None
        if time.monotonic() - luc >= CACHE_TTL:
            del _cache[key]
            return None
        return copy.deepcopy(kq)


def _cache_set(key: str, kq: list[dict]) -> None:
    if CACHE_TTL <= 0 or not kq:
        return
    with _cache_lock:
        _cache[key] = (time.monotonic(), copy.deepcopy(kq))
        _cache.move_to_end(key)
        while len(_cache) > CACHE_MAX:
            _cache.popitem(last=False)


def het_han_muc(e: BaseException) -> bool:
    """Tavily từ chối vì hết credit của gói (không phải gọi quá nhanh hay lỗi mạng)."""
    status = getattr(getattr(e, "response", None), "status_code", None)
    return status in (432, 433) or "usage limit" in str(e).lower()


def search_tavily(query: str, top_k: int = MAX_WEB_RESULTS) -> list[dict]:
    from services import usage_meter

    started = time.monotonic()
    key = _cache_key(query, top_k)
    cu = _cache_get(key)
    if cu is not None:
        print(f"[Tavily] Dùng kết quả đã lưu tạm ({len(cu)} kết quả, 0 credit)", flush=True)
        usage_meter.record("web_search", "tavily", provider="tavily", units=0, latency_ms=(time.monotonic() - started) * 1000, extra={"cache": True})
        return cu
    try:
        response = client.search(
            query=f"pháp luật Việt Nam {query}",
            search_depth=SEARCH_DEPTH,
            max_results=top_k,
            include_answer=True,
        )
    except Exception as e:
        het = het_han_muc(e)
        if het:
            print("[Tavily] HẾT HẠN MỨC: Tavily từ chối vì gói đã dùng hết credit. Mọi lần tìm web sẽ rỗng cho tới khi nâng gói hoặc sang kỳ mới.", flush=True)
        print(f"[Tavily] Lỗi search: {e}")
        usage_meter.record("web_search", "tavily", provider="tavily", units=0, ok=False, latency_ms=(time.monotonic() - started) * 1000,
                           extra={"loi": "het_han_muc" if het else type(e).__name__})
        return []
    usage_meter.record("web_search", "tavily", provider="tavily", units=CREDITS.get(SEARCH_DEPTH, 1),
                       latency_ms=(time.monotonic() - started) * 1000, extra={"depth": SEARCH_DEPTH})

    raw = []

    # Answer tổng hợp — chưa có URL nên trust mặc định medium
    if response.get("answer"):
        raw.append({
            "mapc": None, "ten": "Tổng hợp từ web",
            "noidung": response["answer"],
            "tenchuong": None, "tendemuc": None, "tenchude": None,
            "passage": response["answer"],
            "score": 0.9, "url": "",
            "trust_score": 0.55, "trust_level": "medium",
            "source_label": "[Web - tham khảo]", "source": "web",
        })

    for r in response.get("results", []):
        passage = "\n".join(filter(None, [r.get("title",""), r.get("content","")[:800]]))
        raw.append({
            "mapc": None, "ten": r.get("title",""),
            "noidung": r.get("content","")[:800],
            "tenchuong": None, "tendemuc": None, "tenchude": None,
            "passage": passage,
            "score": r.get("score", 0.5),
            "url":   r.get("url",""),
        })

    filtered = _filter_and_score(raw)
    print(f"[Tavily] Trả về {len(filtered)} kết quả sau trust filter")
    _cache_set(key, filtered)
    return filtered
