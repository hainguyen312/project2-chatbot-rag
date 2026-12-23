"""
API admin "Chi phí" (/admin/usage): tổng hợp bảng usage_calls (services/usage_meter.py).

Câu hỏi = request của /rag/chat và /rag/stream (endpoint chat|stream). Ngày theo giờ Việt Nam.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Callable

from fastapi import APIRouter, Depends, HTTPException

from services import usage_meter

QUESTION_ENDPOINTS = ("chat", "stream")


def _f(v: Any) -> float:
    return float(v) if v is not None else 0.0


def summary(days: int) -> dict[str, Any]:
    days = min(max(days, 1), 90)
    since = (datetime.now(usage_meter.VN) - timedelta(days=days - 1)).date()
    ph = ",".join(["%s"] * len(QUESTION_ENDPOINTS))
    conn = usage_meter._connect()
    try:
        with conn.cursor() as cur:
            cur.execute(usage_meter.TABLE_SQL)
            cur.execute(f"""
                SELECT day_vn AS day, SUM(COALESCE(usd, 0)) AS usd, COUNT(*) AS calls,
                       SUM(tokens_in) AS tokens_in, SUM(cached_in) AS cached_in, SUM(tokens_out) AS tokens_out,
                       COUNT(DISTINCT CASE WHEN endpoint IN ({ph}) THEN request_id END) AS questions,
                       SUM(CASE WHEN endpoint IN ({ph}) THEN COALESCE(usd, 0) ELSE 0 END) AS usd_questions
                FROM usage_calls WHERE day_vn >= %s GROUP BY day_vn ORDER BY day_vn""",
                        (*QUESTION_ENDPOINTS, *QUESTION_ENDPOINTS, since))
            by_day = cur.fetchall()

            cur.execute("""
                SELECT feature, provider, model, COUNT(*) AS calls, SUM(tokens_in) AS tokens_in, SUM(cached_in) AS cached_in,
                       SUM(tokens_out) AS tokens_out, SUM(units) AS units, SUM(COALESCE(usd, 0)) AS usd,
                       SUM(usd IS NULL AND ok = 1) AS unpriced, AVG(latency_ms) AS avg_ms, SUM(ok = 0) AS errors
                FROM usage_calls WHERE day_vn >= %s AND feature <> 'semantic_cache'
                GROUP BY feature, provider, model ORDER BY usd DESC""", (since,))
            by_feature = cur.fetchall()

            # Mỗi câu hỏi: tổng chi phí, số lượt gọi agent, số token vào của agent
            cur.execute(f"""
                SELECT COUNT(*) AS n, AVG(usd) AS avg_usd, MAX(usd) AS max_usd,
                       AVG(agent_calls) AS avg_agent_calls, AVG(agent_in) AS avg_agent_in
                FROM (SELECT request_id, SUM(COALESCE(usd, 0)) AS usd, SUM(feature = 'agent') AS agent_calls,
                             SUM(CASE WHEN feature = 'agent' THEN tokens_in ELSE 0 END) AS agent_in
                      FROM usage_calls WHERE day_vn >= %s AND endpoint IN ({ph}) AND request_id IS NOT NULL
                      GROUP BY request_id) q""", (since, *QUESTION_ENDPOINTS))
            per_q = cur.fetchone() or {}

            cur.execute(f"""
                SELECT agent_calls, COUNT(*) AS n FROM (
                    SELECT request_id, SUM(feature = 'agent') AS agent_calls FROM usage_calls
                    WHERE day_vn >= %s AND endpoint IN ({ph}) AND request_id IS NOT NULL GROUP BY request_id) q
                GROUP BY agent_calls ORDER BY agent_calls""", (since, *QUESTION_ENDPOINTS))
            agent_calls_hist = cur.fetchall()

            cur.execute("""SELECT SUM(JSON_EXTRACT(extra, '$.hit') = true) AS hits, COUNT(*) AS lookups
                           FROM usage_calls WHERE day_vn >= %s AND feature = 'semantic_cache'""", (since,))
            cache = cur.fetchone() or {}

            cur.execute(f"""
                SELECT request_id, MIN(ts) AS ts, MAX(user_id) AS user_id, MAX(endpoint) AS endpoint,
                       SUM(COALESCE(usd, 0)) AS usd, COUNT(*) AS calls, SUM(feature = 'agent') AS agent_calls,
                       SUM(tokens_in) AS tokens_in, SUM(tokens_out) AS tokens_out,
                       SUM(usd IS NULL AND ok = 1 AND feature <> 'semantic_cache') AS unpriced
                FROM usage_calls WHERE day_vn >= %s AND request_id IS NOT NULL AND endpoint IN ({ph}, 'doc_review')
                GROUP BY request_id ORDER BY usd DESC LIMIT 15""", (since, *QUESTION_ENDPOINTS))
            top = cur.fetchall()
    finally:
        conn.close()

    total = sum(_f(d["usd"]) for d in by_day)
    tin = sum(_f(d["tokens_in"]) for d in by_day)
    cached = sum(_f(d["cached_in"]) for d in by_day)
    return {
        "days": days, "since": since.isoformat(),
        "totals": {
            "usd": total, "calls": sum(int(d["calls"]) for d in by_day),
            "questions": sum(int(d["questions"] or 0) for d in by_day),
            "tokens_in": tin, "cached_in": cached, "tokens_out": sum(_f(d["tokens_out"]) for d in by_day),
            "cached_ratio": cached / tin if tin else None,
        },
        "by_day": [{**d, "day": d["day"].isoformat(), "usd": _f(d["usd"]), "usd_questions": _f(d["usd_questions"]),
                    "tokens_in": _f(d["tokens_in"]), "cached_in": _f(d["cached_in"]), "tokens_out": _f(d["tokens_out"])}
                   for d in by_day],
        "by_feature": [{**f, "usd": _f(f["usd"]), "tokens_in": _f(f["tokens_in"]), "cached_in": _f(f["cached_in"]),
                        "tokens_out": _f(f["tokens_out"]), "units": _f(f["units"]),
                        "avg_ms": _f(f["avg_ms"]) if f["avg_ms"] is not None else None,
                        "unpriced": int(f["unpriced"] or 0), "errors": int(f["errors"] or 0)} for f in by_feature],
        "per_question": {"n": int(per_q.get("n") or 0), "avg_usd": _f(per_q.get("avg_usd")),
                         "max_usd": _f(per_q.get("max_usd")), "avg_agent_calls": _f(per_q.get("avg_agent_calls")),
                         "avg_agent_tokens_in": _f(per_q.get("avg_agent_in")),
                         "agent_calls_hist": [{"agent_calls": int(h["agent_calls"] or 0), "n": int(h["n"])}
                                              for h in agent_calls_hist]},
        "cache": {"hits": int(cache.get("hits") or 0), "lookups": int(cache.get("lookups") or 0)},
        "top_requests": [{**t, "ts": t["ts"].isoformat() if t["ts"] else None, "usd": _f(t["usd"]),
                          "tokens_in": _f(t["tokens_in"]), "tokens_out": _f(t["tokens_out"]),
                          "unpriced": int(t["unpriced"] or 0)} for t in top],
    }


def request_detail(request_id: str) -> list[dict[str, Any]]:
    conn = usage_meter._connect()
    try:
        with conn.cursor() as cur:
            cur.execute("""SELECT ts, feature, provider, model, tokens_in, cached_in, tokens_out, units, usd, latency_ms, ok, extra
                           FROM usage_calls WHERE request_id = %s ORDER BY ts, id""", (request_id,))
            rows = cur.fetchall()
    finally:
        conn.close()
    return [{**r, "ts": r["ts"].isoformat(), "usd": _f(r["usd"]) if r["usd"] is not None else None} for r in rows]


def build_router(require_admin: Callable[..., dict]) -> APIRouter:
    r = APIRouter(prefix="/admin/usage", dependencies=[Depends(require_admin)])

    @r.get("")
    def usage_summary(days: int = 14) -> dict[str, Any]:
        try:
            return summary(days)
        except Exception as e:
            raise HTTPException(503, f"Không đọc được số liệu chi phí: {e}")

    @r.get("/request/{request_id}")
    def usage_request(request_id: str) -> dict[str, Any]:
        return {"calls": request_detail(request_id[:40])}

    return r
