"""
Eval rà soát hợp đồng (services/doc_review.review_events) trên bộ case có nhãn evaluation/review_cases/.

Đo (xem evaluation/review_matching.py):
    trai_luat.recall / precision / can_cu_dung   tầng "trái luật" (v1: canh_bao.vi_pham)
    bat_loi.recall                               tầng "bất lợi" (v1: canh_bao.rui_ro)
    phat_hien.recall / recall_ke_ca_xem_lai / precision
    sai_tang_rate                                bắt đúng chỗ nhưng sai tầng
    bao_nham_trai_luat                           "trái luật" ở chỗ nhãn cấm hoặc không có nhãn
    ban_sach.vi_pham                             "trái luật" trên hợp đồng sạch
    danh_muc.recall / precision_tu_khoa          tầng danh mục (bước 6a; v1: thieu_sot, khớp mềm theo từ khoá)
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
    python evaluation/eval_review.py --only khac                     # chỉ case loại khác (bước 1b); --khac: chạy kèm

Ghi / phát lại (05-eval.md mục 4, evaluation/review_replay.py):
    python evaluation/eval_review.py --model gpt-4o-mini --repeat 3 --record evaluation/replay/<tên mốc>
    python evaluation/eval_review.py --replay evaluation/replay/<tên mốc> [--flags DOC_REVIEW_X=1]
        # không gọi mạng; model, web, repeat, chọn case lấy từ manifest của bản ghi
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
import review_replay as R  # noqa: E402

DEFAULT_CACHE = os.path.join(BASE, "runs", "review_cache")
QUOTA_MARKERS = ("insufficient_quota", "no credits")
SAFE_FP_FIELDS = ("danh_gia", "dieu_khoan")


# ── Bọc client / hàm tra cứu: đếm token, số lượt, PII ─────────────────────────
class UsageClient:
    """Bọc OpenAI client: cộng token theo model, đếm PII trong mọi message gửi đi."""

    def __init__(self, client: Any, spy: Optional[M.PiiSpy] = None):
        self._c, self.spy = client, spy
        self.usage: dict[str, dict[str, int]] = defaultdict(lambda: {"in": 0, "out": 0, "calls": 0})
        self.quota = False      # hết credit: doc_review đổi mọi lỗi thành câu chung nên phải bắt ở đây
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        if self.spy is not None:
            for m in kw.get("messages") or []:
                self.spy.check("llm", m.get("content") or "")
        try:
            r = self._c.chat.completions.create(**kw)
        except Exception as e:
            if any(s in str(e) for s in QUOTA_MARKERS):
                self.quota = True
            raise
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

    def wrapped(q, **kw):
        counter[channel] = counter.get(channel, 0) + 1
        if spy is not None:
            spy.check(channel, q)
        return fn(q, **kw)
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
    events = doc_review.review_events
    from services.contract_review import flags
    if flags.on(flags.PII_MASK):                 # bước 3: che trước mọi lời gọi ra ngoài, như endpoint /review
        from functools import partial
        from services.contract_review import v1_pii
        events = partial(v1_pii.review_events, doc_review.review_events)
    with contextlib.redirect_stdout(log):
        if flags.on(flags.V2):                   # bước 4: prepare → người dùng chọn bên của nhãn → analyze
            evs = _v2_events(case, doc_review, uc, s, w)
        else:
            evs = events(uc, s, case["text"], source={"kind": "eval", "name": case["id"]},
                         on_result=None, web_search=w)
        for ev in evs:
            if ev.get("type") == "result":
                result = ev
            elif ev.get("type") == "error":
                error = ev.get("message") or "error"
    spy.check("log", log.getvalue())
    return {"result": result, "error": error if result is None else None,
            "usage": {m: dict(v) for m, v in uc.usage.items()}, "calls": calls,
            "pii": spy.summary(), "latency_s": round(time.time() - t0, 2), "quota": uc.quota}


def _v2_events(case: dict, doc_review, client, search, web_search):
    """Luồng v2 như trình duyệt: prepare, chọn bên `ben_nguoi_dung` của nhãn, analyze, rồi thay nhãn bằng anh_xa."""
    from services.contract_review import drafts, pii, v2
    store = drafts.MemoryDrafts()
    try:
        p = v2.prepare(client, case["text"], store=store, owner="eval", source={"kind": "eval", "name": case["id"]})
    except Exception as e:                       # ReviewError / V2Error / lỗi LLM → một lượt lỗi
        yield {"type": "error", "message": str(e) or type(e).__name__}
        return
    want = case.get("ben_nguoi_dung")
    party = next((b["nhan"] for b in p["cac_ben"] if b["ma"] == want), None)
    if party is None:                            # hệ thống không nhận ra bên này: như người dùng chọn "trung lập"
        party = "trung_lap"
    xac_nhan = {}
    if p.get("xac_nhan_loai"):                   # bước 4e: thẻ xác nhận loại — người dùng giữ loại hệ thống gợi ý
        xac_nhan = {"contract_type": p["loai_hop_dong"]["ma"], "ten_loai": p["loai_hop_dong"].get("ten_goi_y")}
    if case.get("chon_loai"):                    # người dùng tự chọn loại trên thẻ (vd giấy xác nhận nợ rà soát theo loại vay)
        xac_nhan = {"contract_type": case["chon_loai"], "ten_loai": None}
    for ev in v2.analyze_events(doc_review.review_events, client, search, store=store, owner="eval",
                                draft_id=p["draft_id"], party=party, web_search=web_search, **xac_nhan,
                                tinh_trang=case.get("tinh_trang")):     # bước 9: nhãn tình trạng (cờ REMEDIES)
        if ev.get("type") == "result":
            ev = pii.unmask_obj(ev, p["anh_xa"])
            ev["prepare"] = {"loai": p["loai_hop_dong"]["ma"], "ben_khop": party != "trung_lap",
                             "ngay_ky": (p.get("ngay_ky") or {}).get("gia_tri")}
        yield ev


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


def flag_env(spec: Optional[str], mac_dinh_production: bool = False) -> tuple[dict[str, str], dict[str, str]]:
    """(cờ ghi vào kết quả, biến môi trường đặt cho lượt chạy). Bước 12a: container production có cờ bật sẵn → ghim MỌI
    cờ rà soát, kết quả không phụ thuộc môi trường chạy. Không chỉ định thì tắt hết như trước (khớp các mốc replay cũ);
    `--mac-dinh-production` lấy flags.MAC_DINH_PRODUCTION, `--flags` ghi đè từng cờ."""
    from services.contract_review import flags as review_flags

    flags = parse_flags(spec)
    if mac_dinh_production:
        flags = {**{k: str(int(v)) for k, v in review_flags.MAC_DINH_PRODUCTION.items()}, **flags}
    return flags, {**{n: "0" for n in review_flags.MAC_DINH_PRODUCTION}, **flags}


def select_cases(cases: list[dict], *, ids=None, only=None, pairs=False, khac=False, limit=None) -> list[dict]:
    if not pairs:
        cases = [c for c in cases if not c.get("hop_dong_tu")]
    # Case loại khác (bước 1b) mặc định không chạy, để số mốc của 24 case gốc so được với các lượt cũ.
    if not (khac or only == M.KHAC or ids):
        cases = [c for c in cases if c.get("loai_hop_dong") != M.KHAC]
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
    def search(query, top_k=None):
        _, hits = execute_agent_tool("vector_search", {"query": query, "top_k": top_k or doc_review.ARTICLES_PER_RISK},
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
    ap.add_argument("--repeat", type=int, default=None, help="chạy mỗi case N lần (đo độ ổn định; mặc định 1)")
    ap.add_argument("--model", default=None, help="model rà soát (đặt DOC_REVIEW_MODEL); mặc định như production")
    ap.add_argument("--web", choices=["auto", "always", "off"], default=None, help="mặc định auto")
    ap.add_argument("--flags", default=None, help="biến môi trường DOC_REVIEW_* cho tính năng mới, vd. DOC_REVIEW_X=1")
    ap.add_argument("--mac-dinh-production", action="store_true",
                    help="bật cờ theo flags.MAC_DINH_PRODUCTION (cấu hình production bước 12a); --flags ghi đè từng cờ")
    ap.add_argument("--pairs", action="store_true", help="chạy cả case cặp (cùng văn bản, đổi bên người dùng)")
    ap.add_argument("--khac", action="store_true", help="chạy cả case loại khác (gia công, vận chuyển…; --only khac để chỉ chạy chúng)")
    ap.add_argument("--cache-dir", default=None, help=f"lưu/đọc kết quả thô từng lượt (gợi ý {DEFAULT_CACHE})")
    ap.add_argument("--dry-run", action="store_true", help="chỉ kiểm tra bộ case, không gọi dịch vụ nào")
    ap.add_argument("--rescore-cache", default=None,
                    help="chấm lại từ thư mục cache thô của một lần chạy trước (không gọi dịch vụ nào; "
                         "dùng khi đổi cách chấm/chỉ số, không dùng khi đổi prompt hay luồng)")
    ap.add_argument("--rescore-of", default=None, help="file kết quả gốc của cache đó (lấy model/web/commit)")
    ap.add_argument("--record", default=None, metavar="DIR",
                    help="gọi thật và ghi mọi lời gọi LLM/tra cứu vào DIR (05-eval.md mục 4)")
    ap.add_argument("--replay", default=None, metavar="DIR",
                    help="phát lại bản ghi trong DIR, không gọi mạng; thiếu khoá thì dừng và liệt kê")
    ap.add_argument("--replay-base", default=None, metavar="DIR",
                    help="với --record: lời gọi có trong bản ghi DIR thì phát lại, lời gọi mới thì gọi thật "
                         "(đo một thay đổi chỉ thêm lời gọi, vd. tầng luật bước 5)")
    ap.add_argument("--resume", action="store_true",
                    help="với --record: lượt đã ghi sạch thì phát lại, chỉ gọi thật lượt thiếu/hỏng vì hết credit")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)

    if args.replay_base and not args.record:
        raise SystemExit("--replay-base chỉ dùng với --record")
    if args.resume and not args.record:
        raise SystemExit("--resume chỉ dùng với --record")
    if args.record and args.replay:
        raise SystemExit("--record và --replay không dùng cùng nhau")
    if (args.record or args.replay) and (args.cache_dir or args.rescore_cache):
        raise SystemExit("--record/--replay không dùng cùng --cache-dir/--rescore-cache")
    manifest = R.read_manifest(args.replay) if args.replay else {}
    for k in ("model", "web", "repeat", "ids", "only", "limit"):       # replay: mặc định như lượt ghi
        if getattr(args, k) is None and manifest.get(k) is not None:
            setattr(args, k, manifest[k])
    if args.replay and manifest.get("pairs"):
        args.pairs = True
    if args.replay and manifest.get("khac"):
        args.khac = True
    args.web = args.web or "auto"
    args.repeat = args.repeat or 1

    cases = M.load_cases(args.cases)
    errors = M.validate_all(cases)
    if errors:
        for cid, es in errors.items():
            for e in es:
                print(f"  ✗ {cid}: {e}")
        raise SystemExit(f"Bộ case có {sum(map(len, errors.values()))} lỗi — sửa trước khi chạy.")
    picked = select_cases(cases, ids=args.ids, only=args.only, pairs=args.pairs, khac=args.khac, limit=args.limit)
    n_req = sum(1 for c in picked for e in c.get("phat_hien_mong_doi") or [] if e.get("bat_buoc"))
    print(f"[eval_review] {len(picked)} case (× {args.repeat}) · {n_req} nhãn bắt buộc · "
          f"nhãn chưa soát: {sum(1 for c in picked if c.get('nhan_trang_thai') != 'da_soat')}")
    if args.dry_run:
        return {"cases": len(picked)}
    if args.rescore_cache:
        return rescore(picked, args)

    # Biến môi trường phải đặt TRƯỚC khi import services.* (đọc lúc import)
    os.environ["USAGE_METER"] = "0"          # không ghi bảng usage_calls của production
    flags, env = flag_env(args.flags, args.mac_dinh_production)
    os.environ.update(env)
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

    rr = None
    if args.replay:                                    # không kết nối dịch vụ nào
        rr = R.Replayer(args.replay)
        client, search, web_search = rr.client, rr.tool("search"), rr.tool("web")
    else:
        client, search, web_search = services if services is not None else build_services(args.web)
        if args.record and args.replay_base:
            rr = R.Overlay(args.record, client, args.replay_base)
            client, search, web_search = rr.client, rr.tool("search", search), rr.tool("web", web_search)
        elif args.record:
            rr = R.Recorder(args.record, client)
            client, search, web_search = rr.client, rr.tool("search", search), rr.tool("web", web_search)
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
            if run is None and args.resume and R.clean_run(args.record, c["id"], rep, QUOTA_MARKERS):
                old = R.Replayer(args.record)
                old.begin(c["id"], rep)
                run = run_review(c, doc_review=doc_review, client=old.client, search=old.tool("search"),
                                 web_search=old.tool("web") if web_search is not None else None)
                old.end()
                if old.missing:
                    raise SystemExit(f"--resume: lượt đã ghi {c['id']} rep={rep} không khớp code hiện tại "
                                     "(prompt/model/tra cứu đã đổi) — ghi lại từ đầu vào thư mục mới.")
            if run is None:
                if rr is not None:
                    rr.begin(c["id"], rep)
                run = run_review(c, doc_review=doc_review, client=client, search=search, web_search=web_search)
                if rr is not None:
                    rr.end(keep=not run.get("quota"))      # lượt hỏng vì hết credit không giữ
                if path and run.get("result") is not None:
                    with open(path, "w", encoding="utf-8") as fh:
                        json.dump(run, fh, ensure_ascii=False)
            if run.get("quota") or (run.get("error") and any(s in run["error"] for s in QUOTA_MARKERS)):
                raise SystemExit("OpenAI hết credit — dừng eval, không ghi kết quả. Lượt ghi (--record) giữ các "
                                 "lượt đã xong; nạp credit rồi chạy lại cùng lệnh với --resume để ghi tiếp.")
            row = score_run(c, run, rep)
            # báo nhầm: chỉ số điều + tầng; không ghi câu trích (văn bản hợp đồng)
            row["fp"] = [{k: f.get(k) for k in SAFE_FP_FIELDS} for f in row.get("fp") or []]
            rows.append(row)
            mark = "✗" if row.get("error") else "✓"
            print(f"  {mark} {c['id']:<34} rep={rep} tl={row.get('trai_luat_dung', [])} "
                  f"fp={len(row.get('fp') or [])} nham_tl={row.get('bao_nham_trai_luat', 0)} "
                  f"pii={sum((row.get('pii') or {}).values())}")

    if args.replay and rr.missing:
        seen = sorted({(m["case"], m["rep"], m["kind"], m["key"][:16]) for m in rr.missing})
        for cid, r, kind, key in seen[:50]:
            print(f"  ✗ thiếu {kind:<6} {cid} rep={r} {key}")
        raise SystemExit(f"Replay thiếu {len(seen)} khoá (prompt, model hay câu tra cứu đã đổi so với bản ghi) — "
                         "không ghi kết quả. Đổi prompt/model/tra cứu thì chạy thật (05-eval.md mục 4).")
    if args.replay and rr.unused:
        print(f"  ! {rr.unused} lời gọi đã ghi không được dùng (luồng gọi ít hơn lượt ghi)")

    meta = {
        "suite": "review", "model": model,
        "config": {**cfg, "repeat": args.repeat, "ids": args.ids, "only": args.only, "limit": args.limit,
                   "cases": len(picked), "nhan_chua_soat": sum(1 for c in picked if c.get("nhan_trang_thai") != "da_soat"),
                   **git_info()},
    }
    if args.record or args.replay:
        d = args.record or args.replay
        meta["config"]["replay"] = {"mode": "record" if args.record else "replay",
                                    "dir": os.path.relpath(d, ROOT).replace(os.sep, "/"),
                                    "ket_qua_luot_ghi": manifest.get("ket_qua")}
        if args.replay_base:
            meta["config"]["replay"]["base"] = os.path.relpath(args.replay_base, ROOT).replace(os.sep, "/")
            meta["config"]["replay"]["phat_lai"] = rr.replayed
            meta["config"]["replay"]["goi_that"] = rr.live
            print(f"  overlay: phát lại {rr.replayed} lời gọi, gọi thật {rr.live}")
    path = args.out or os.path.join(BASE, "results", f"review_eval_{model}_{time.strftime('%Y%m%d_%H%M%S')}.json")
    out = _finish(rows, meta, path)
    if args.record:
        R.write_manifest(args.record, {
            "model": model, "web": args.web, "repeat": args.repeat, "ids": args.ids, "only": args.only,
            "limit": args.limit, "pairs": args.pairs, "khac": args.khac, "flags": flags, "cases": len(picked),
            **({"replay_base": args.replay_base} if args.replay_base else {}),
            "ket_qua": os.path.basename(path), "ngay": time.strftime("%Y-%m-%d"), **git_info()})
    return out


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):        # console Windows (cp1252) không in được tiếng Việt
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
