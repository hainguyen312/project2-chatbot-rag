"""
Eval rà soát hợp đồng (services/doc_review.review_events) trên bộ case có nhãn evaluation/review_cases/.

Đo (xem evaluation/review_matching.py):
    trai_luat.recall / precision / can_cu_dung   tầng "trái luật" (v1: canh_bao.vi_pham)
    bat_loi.recall                               tầng "bất lợi" (v1: canh_bao.rui_ro)
    phat_hien.recall / recall_ke_ca_xem_lai / precision
    sai_tang_rate                                bắt đúng chỗ nhưng sai tầng
    bao_nham_trai_luat                           "trái luật" ở chỗ nhãn cấm hoặc không có nhãn
    ban_sach.vi_pham                             "trái luật" trên hợp đồng sạch
    danh_muc.recall                              thiếu sót (v1: thieu_sot, khớp theo từ khoá)
    on_dinh_vi_pham                              (--repeat ≥ 2) kết quả "trái luật" giống nhau giữa các lần
    pii.*                                        số lần PII giả của case lọt ra LLM / tra cứu / web / log
    cost.* , tavily_calls, avg_latency_s

Kết quả chỉ ghi id, nhãn, đếm và (với báo nhầm) số điều — KHÔNG ghi văn bản hợp đồng, prompt hay
câu trả lời của model. --cache-dir lưu kết quả thô từng lượt (để chấm lại khi sửa nhãn mà không gọi
lại API); thư mục mặc định evaluation/runs/ không được commit.

Chạy (GỌI API THẬT — tốn tiền; cần OPENAI_API_KEY, Milvus, Neo4j, MySQL, Tavily nếu --web khác off):
    python evaluation/eval_review.py --dry-run                       # chỉ kiểm tra bộ case, không gọi gì
    python evaluation/eval_review.py --model gpt-4o-mini --repeat 3
    python evaluation/eval_review.py --model gpt-4.1 --web off --ids vay_01_lai_vuot_tran
    python evaluation/eval_review.py --pairs                         # chạy cả case cặp (chỉ có ý nghĩa
                                                                      # khi luồng rà soát nhận "bên người dùng")
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import time
from collections import defaultdict
from types import SimpleNamespace
from typing import Any, Callable, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "evaluation")
sys.path.insert(0, ROOT)
sys.path.insert(0, BASE)

import review_matching as M  # noqa: E402

DEFAULT_CACHE = os.path.join(BASE, "runs", "review_cache")
SAFE_FP_FIELDS = ("danh_gia", "dieu_khoan")


# ── Bọc client / hàm tra cứu: đếm token, số lượt, PII ─────────────────────────
class UsageClient:
    """Bọc OpenAI client: cộng token theo model, đếm PII trong mọi message gửi đi."""

    def __init__(self, client: Any, spy: Optional[M.PiiSpy] = None):
        self._c, self.spy = client, spy
        self.usage: dict[str, dict[str, int]] = defaultdict(lambda: {"in": 0, "out": 0, "calls": 0})
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        if self.spy is not None:
            for m in kw.get("messages") or []:
                self.spy.check("llm", m.get("content") or "")
        r = self._c.chat.completions.create(**kw)
        u = getattr(r, "usage", None)
        rec = self.usage[kw.get("model") or "?"]
        rec["calls"] += 1
        if u:
            rec["in"] += getattr(u, "prompt_tokens", 0) or 0
            rec["out"] += getattr(u, "completion_tokens", 0) or 0
        return r


def counting(fn: Optional[Callable], channel: str, spy: Optional[M.PiiSpy], counter: dict) -> Optional[Callable]:
    if fn is None:
        return None

    def wrapped(q):
        counter[channel] = counter.get(channel, 0) + 1
        if spy is not None:
            spy.check(channel, q)
        return fn(q)
    return wrapped


# ── Một lượt ───────────────────────────────────────────────────────────────────
def run_review(case: dict, *, doc_review, client, search, web_search) -> dict:
    """Chạy review_events cho một case → {"result" | "error", usage, calls, pii, latency_s}."""
    spy = M.PiiSpy(case.get("pii_gia") or [])
    uc = UsageClient(client, spy)
    calls: dict[str, int] = {}
    s = counting(search, "search", spy, calls)
    w = counting(web_search, "web", spy, calls)
    log = io.StringIO()
    t0 = time.time()
    result, error = None, None
    with contextlib.redirect_stdout(log):
        for ev in doc_review.review_events(uc, s, case["text"], source={"kind": "eval", "name": case["id"]},
                                           on_result=None, web_search=w):
            if ev.get("type") == "result":
                result = ev
            elif ev.get("type") == "error":
                error = ev.get("message") or "error"
    spy.check("log", log.getvalue())
    return {"result": result, "error": error if result is None else None,
            "usage": {m: dict(v) for m, v in uc.usage.items()}, "calls": calls,
            "pii": spy.summary(), "latency_s": round(time.time() - t0, 2)}


def score_run(case: dict, run: dict, rep: int) -> dict:
    if run.get("result") is None:
        row = {"id": case["id"], "loai": case.get("loai_hop_dong"), "cap": bool(case.get("hop_dong_tu")),
               "ban_sach": bool(case.get("ban_sach")), "error": (run.get("error") or "không có kết quả")[:200]}
    else:
        row = M.score_case(case, run["result"])
    row.update(rep=rep, usage=run.get("usage") or {}, calls=run.get("calls") or {},
               pii=run.get("pii") or {}, latency_s=run.get("latency_s"))
    return row


# ── Tổng hợp chi phí ───────────────────────────────────────────────────────────
def cost_summary(rows: list[dict]) -> dict:
    from services.evalhub.pricing import cost as price

    by_model: dict[str, dict[str, int]] = defaultdict(lambda: {"in": 0, "out": 0, "calls": 0})
    for r in rows:
        for m, u in (r.get("usage") or {}).items():
            for k in ("in", "out", "calls"):
                by_model[m][k] += u.get(k, 0)
    usd = 0.0
    priced = True
    for m, u in by_model.items():
        p = price(m, u["in"], u["out"])
        u["usd"] = p
        if p is None:
            priced = False
        else:
            usd += p
    return {"usage": {m: dict(u) for m, u in by_model.items()},
            "cost_usd": usd if priced else None,
            "tokens_in": sum(u["in"] for u in by_model.values()),
            "tokens_out": sum(u["out"] for u in by_model.values())}


def summarize(rows: list[dict]) -> tuple[dict, dict]:
    s = M.aggregate(rows)
    c = cost_summary(rows)
    s.update(cost_usd=c["cost_usd"], tokens_in=c["tokens_in"], tokens_out=c["tokens_out"])
    s["tavily_calls"] = sum((r.get("calls") or {}).get("web", 0) for r in rows)
    s["search_calls"] = sum((r.get("calls") or {}).get("search", 0) for r in rows)
    lat = [r["latency_s"] for r in rows if r.get("latency_s") is not None]
    s["avg_latency_s"] = (sum(lat) / len(lat)) if lat else None
    pii: dict[str, int] = defaultdict(int)
    for r in rows:
        for k, v in (r.get("pii") or {}).items():
            pii[k] += v
    s["pii"] = {k: pii.get(k, 0) for k in ("llm", "search", "web", "log")}
    return s, c["usage"]


# ── Môi trường chạy ────────────────────────────────────────────────────────────
def git_info() -> dict:
    def git(*a):
        try:
            return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, timeout=10).stdout.strip()
        except Exception:
            return ""
    return {"commit": git("rev-parse", "--short", "HEAD") or None,
            "doc_review_dirty": bool(git("status", "--porcelain", "--", "services/doc_review.py"))}


# Khoá thẻ bọc hợp đồng cố định cho eval (03-thiet-ke.md mục 8): thẻ ổn định giữa các lượt, replay dùng được.
# Không phải bí mật; production dùng DOC_REVIEW_TAG_KEY riêng.
EVAL_TAG_KEY = "review-eval-tag-key-v1"


def parse_flags(spec: Optional[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for part in (spec or "").split(","):
        part = part.strip()
        if not part:
            continue
        k, sep, v = part.partition("=")
        if not sep or not k.strip().isidentifier() or not k.strip().startswith("DOC_REVIEW_"):
            raise SystemExit(f"--flags: '{part}' không hợp lệ (dạng DOC_REVIEW_X=1,DOC_REVIEW_Y=0)")
        out[k.strip()] = v.strip()
    return out


def select_cases(cases: list[dict], *, ids=None, only=None, pairs=False, limit=None) -> list[dict]:
    if not pairs:
        cases = [c for c in cases if not c.get("hop_dong_tu")]
    if only:
        cases = [c for c in cases if c.get("loai_hop_dong") == only]
    if ids:
        wanted = {x.strip() for x in ids.split(",") if x.strip()}
        cases = [c for c in cases if c["id"] in wanted]
    return cases[:limit] if limit else cases


def _cache_key(case: dict, rep: int, cfg: dict, doc_review_path: str) -> str:
    h = hashlib.sha256()
    for part in (case["id"], str(rep), json.dumps(cfg, sort_keys=True), case["text"]):
        h.update(part.encode("utf-8"))
    with open(doc_review_path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()[:24]


def build_services(web: str):
    """Kết nối dịch vụ thật như rag_api (Milvus + BM25 + Neo4j + OpenAI; Tavily nếu web != off)."""
    from dotenv import load_dotenv
    load_dotenv(os.path.join(ROOT, ".env"))
    from openai import OpenAI
    from pymilvus import Collection, connections

    from retrieve.build_graph import GraphRAGRetriever, get_neo4j
    from retrieve.lexical_bm25 import get_bm25
    from services import doc_review
    from services.agentic_rag import execute_agent_tool

    connections.connect("default", host=os.getenv("MILVUS_HOST", "localhost"), port=os.getenv("MILVUS_PORT", "19530"))
    col = Collection("phapdien_simple_tendieu")
    col.load()
    client = OpenAI()
    driver = get_neo4j()
    retriever = GraphRAGRetriever(driver, col, client)
    get_bm25()

    # Chép đúng rag_api._review_search / _review_web_search
    def search(query):
        _, hits = execute_agent_tool("vector_search", {"query": query, "top_k": doc_review.ARTICLES_PER_RISK},
                                     retriever=retriever, neo4j_driver=driver, rerank_query=query)
        return hits

    def web_search(query):
        _, hits = execute_agent_tool("web_search", {"query": query}, retriever=retriever,
                                     neo4j_driver=driver, rerank_query=query)
        return hits

    return client, search, (None if web == "off" else web_search)


def print_report(summary: dict, groups: dict) -> None:
    fmt = lambda v: "-" if v is None else (f"{v:.2f}" if isinstance(v, float) else str(v))  # noqa: E731
    print(f"\n=== {summary['runs']} lượt · {summary['cases']} case · lỗi {summary['errors']} ===")
    for k, v in _flat(summary).items():
        print(f"  {k:<36} {fmt(v)}")
    print("\n  Theo loại: trai_luat.recall / phat_hien.recall / bao_nham_trai_luat")
    for g, s in groups.items():
        print(f"  {g:<12} {fmt(s['trai_luat']['recall'])} / {fmt(s['phat_hien']['recall'])}"
              f" / {fmt(s['bao_nham_trai_luat']['total'])}")


def _flat(d: dict, prefix: str = "") -> dict:
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(_flat(v, f"{prefix}{k}."))
        else:
            out[f"{prefix}{k}"] = v
    return out


def _finish(rows: list[dict], out_meta: dict, path: str) -> dict:
    summary, usage = summarize(rows)
    groups = M.by_group(rows, "loai")
    print_report(summary, groups)
    out = {**out_meta, "summary": summary, "usage": usage, "groups": groups, "rows": rows}
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(f"\n✓ Lưu: {path}")
    return out


def rescore(picked: list[dict], args) -> dict:
    """Chấm lại các lượt đã lưu trong cache thô (khớp theo result.document.name = id case), không gọi dịch vụ.
    Thứ tự `rep` trong cùng một case là tuỳ ý — không ảnh hưởng chỉ số gộp."""
    runs: dict[str, list[dict]] = defaultdict(list)
    for name in sorted(os.listdir(args.rescore_cache)):
        if not name.endswith(".json"):
            continue
        with open(os.path.join(args.rescore_cache, name), encoding="utf-8") as fh:
            run = json.load(fh)
        cid = ((run.get("result") or {}).get("document") or {}).get("name")
        if cid:
            runs[cid].append(run)
    base: dict = {}
    if args.rescore_of:
        with open(args.rescore_of, encoding="utf-8") as fh:
            base = json.load(fh)
    rows = []
    for c in picked:
        for rep, run in enumerate(runs.get(c["id"], [])):
            row = score_run(c, run, rep)
            row["fp"] = [{k: f.get(k) for k in SAFE_FP_FIELDS} for f in row.get("fp") or []]
            rows.append(row)
    missing = [c["id"] for c in picked if not runs.get(c["id"])]
    if missing:
        print(f"  ! Không có lượt nào trong cache cho: {', '.join(missing)}")
    cfg = {**(base.get("config") or {}), "rescored_from_cache": True,
           "rescored_at": time.strftime("%Y-%m-%d %H:%M:%S"),
           "cases": len(picked) - len(missing),
           "nhan_chua_soat": sum(1 for c in picked if c.get("nhan_trang_thai") != "da_soat")}
    model = base.get("model") or args.model or "unknown"
    path = args.out or os.path.join(BASE, "results", f"review_eval_{model}_{time.strftime('%Y%m%d_%H%M%S')}_rescored.json")
    return _finish(rows, {"suite": "review", "model": model, "config": cfg}, path)


def main(argv: Optional[list[str]] = None, *, services=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--cases", default=M.CASES_DIR)
    ap.add_argument("--ids", default=None, help="chỉ các case này (phân cách dấu phẩy)")
    ap.add_argument("--only", default=None, help="chỉ một loại hợp đồng (thue_nha, lao_dong, …)")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--repeat", type=int, default=1, help="chạy mỗi case N lần (đo độ ổn định)")
    ap.add_argument("--model", default=None, help="model rà soát (đặt DOC_REVIEW_MODEL); mặc định như production")
    ap.add_argument("--web", choices=["auto", "always", "off"], default="auto")
    ap.add_argument("--flags", default=None, help="biến môi trường DOC_REVIEW_* cho tính năng mới, vd. DOC_REVIEW_X=1")
    ap.add_argument("--pairs", action="store_true", help="chạy cả case cặp (cùng văn bản, đổi bên người dùng)")
    ap.add_argument("--cache-dir", default=None, help=f"lưu/đọc kết quả thô từng lượt (gợi ý {DEFAULT_CACHE})")
    ap.add_argument("--dry-run", action="store_true", help="chỉ kiểm tra bộ case, không gọi dịch vụ nào")
    ap.add_argument("--rescore-cache", default=None,
                    help="chấm lại từ thư mục cache thô của một lần chạy trước (không gọi dịch vụ nào; "
                         "dùng khi đổi cách chấm/chỉ số, không dùng khi đổi prompt hay luồng)")
    ap.add_argument("--rescore-of", default=None, help="file kết quả gốc của cache đó (lấy model/web/commit)")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)

    cases = M.load_cases(args.cases)
    errors = M.validate_all(cases)
    if errors:
        for cid, es in errors.items():
            for e in es:
                print(f"  ✗ {cid}: {e}")
        raise SystemExit(f"Bộ case có {sum(map(len, errors.values()))} lỗi — sửa trước khi chạy.")
    picked = select_cases(cases, ids=args.ids, only=args.only, pairs=args.pairs, limit=args.limit)
    n_req = sum(1 for c in picked for e in c.get("phat_hien_mong_doi") or [] if e.get("bat_buoc"))
    print(f"[eval_review] {len(picked)} case (× {args.repeat}) · {n_req} nhãn bắt buộc · "
          f"nhãn chưa soát: {sum(1 for c in picked if c.get('nhan_trang_thai') != 'da_soat')}")
    if args.dry_run:
        return {"cases": len(picked)}
    if args.rescore_cache:
        return rescore(picked, args)

    # Biến môi trường phải đặt TRƯỚC khi import services.* (đọc lúc import)
    os.environ["USAGE_METER"] = "0"          # không ghi bảng usage_calls của production
    flags = parse_flags(args.flags)
    os.environ.update(flags)
    os.environ["DOC_REVIEW_TAG_KEY"] = EVAL_TAG_KEY   # khoá thẻ bọc riêng cho eval, không dùng khoá production
    if args.model:
        os.environ["DOC_REVIEW_MODEL"] = args.model
    os.environ["DOC_REVIEW_WEB"] = args.web
    from services import doc_review
    doc_review.WEB_MODE = args.web
    if args.model:
        doc_review.REVIEW_MODEL = args.model
    from services.agentic_rag import agent_chat_model
    model = doc_review.REVIEW_MODEL or agent_chat_model()

    client, search, web_search = services if services is not None else build_services(args.web)
    if args.web == "off":
        web_search = None
    cfg = {"model": model, "web": args.web, "flags": flags, "pairs": args.pairs}
    rows = []
    for rep in range(args.repeat):
        for c in picked:
            run = None
            path = None
            if args.cache_dir:
                os.makedirs(args.cache_dir, exist_ok=True)
                path = os.path.join(args.cache_dir, _cache_key(c, rep, cfg, doc_review.__file__) + ".json")
                if os.path.exists(path):
                    with open(path, encoding="utf-8") as fh:
                        run = json.load(fh)
            if run is None:
                run = run_review(c, doc_review=doc_review, client=client, search=search, web_search=web_search)
                if path and run.get("result") is not None:
                    with open(path, "w", encoding="utf-8") as fh:
                        json.dump(run, fh, ensure_ascii=False)
            if run.get("error") and any(s in run["error"] for s in ("insufficient_quota", "no credits")):
                raise SystemExit("OpenAI hết credit — dừng eval.")
            row = score_run(c, run, rep)
            # báo nhầm: chỉ số điều + tầng; không ghi câu trích (văn bản hợp đồng)
            row["fp"] = [{k: f.get(k) for k in SAFE_FP_FIELDS} for f in row.get("fp") or []]
            rows.append(row)
            mark = "✗" if row.get("error") else "✓"
            print(f"  {mark} {c['id']:<34} rep={rep} tl={row.get('trai_luat_dung', [])} "
                  f"fp={len(row.get('fp') or [])} nham_tl={row.get('bao_nham_trai_luat', 0)} "
                  f"pii={sum((row.get('pii') or {}).values())}")

    meta = {
        "suite": "review", "model": model,
        "config": {**cfg, "repeat": args.repeat, "ids": args.ids, "only": args.only, "limit": args.limit,
                   "cases": len(picked), "nhan_chua_soat": sum(1 for c in picked if c.get("nhan_trang_thai") != "da_soat"),
                   **git_info()},
    }
    path = args.out or os.path.join(BASE, "results", f"review_eval_{model}_{time.strftime('%Y%m%d_%H%M%S')}.json")
    return _finish(rows, meta, path)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):        # console Windows (cp1252) không in được tiếng Việt
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
