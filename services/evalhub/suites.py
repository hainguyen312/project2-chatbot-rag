"""
Registry các bộ đánh giá (suite) mà trang admin hiển thị và chạy được.

Mỗi suite khai báo:
  - cách chạy (argv, tham số cho phép chỉnh trên UI),
  - file kết quả của nó trong evaluation/results/ (theo tiền tố tên file),
  - danh sách chỉ số (nhãn, định dạng, chiều tốt hơn, chỉ số chính),
  - adapter `normalize(raw)` chuyển file kết quả riêng của script → định dạng chung:

    {
      "metrics": {key: number},           # phẳng; key khớp MetricSpec.key (key lạ vẫn hiển thị)
      "variant": str | None,              # chiều so sánh phụ, vd. model của tool-call eval
      "config":  dict,                    # tham số lúc chạy
      "tables":  [{"title", "columns": [..], "rows": [{"label", "values": [..]}]}],
      "groups":  [{"id", "title", "columns": [{"key","label","fmt"}],
                   "rows": [{"id","label","category","pass","cells":{..},"detail":{..}}]}],
    }

Thêm một bộ đánh giá mới = viết script ghi JSON (nhận `--out`) + thêm một Suite vào SUITES.
Frontend không cần sửa.
"""
from __future__ import annotations

import json
import os
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EVAL_DIR = os.path.join(ROOT, "evaluation")
# Nơi GHI (lần chạy mới, log, bảng giá). Mặc định = evaluation/; image production đặt /data/eval
# (volume) vì mã nguồn trong image chỉ đọc. Kết quả cũ trong evaluation/results/ vẫn được đọc.
DATA_DIR = os.getenv("EVAL_DATA_DIR") or EVAL_DIR


def runs_enabled() -> bool:
    """EVAL_RUNS_ENABLED=0 tắt hẳn việc chạy từ UI (vd. production: không tiêu key thật)."""
    return os.getenv("EVAL_RUNS_ENABLED", "1").strip().lower() not in ("0", "false", "no", "off")


@dataclass
class Param:
    name: str                      # tên tham số (cũng là khoá trong body POST)
    label: str
    type: str                      # int | float | bool | str | select
    default: Any = None
    flag: str = ""                 # cờ CLI; mặc định --<name với dấu ->
    help: str = ""
    options: list[str] = field(default_factory=list)
    min: Optional[float] = None
    max: Optional[float] = None

    def cli_flag(self) -> str:
        return self.flag or "--" + self.name.replace("_", "-")


@dataclass
class MetricSpec:
    key: str
    label: str
    fmt: str = "ratio"             # pct | ratio | int | num | sec | usd
    better: str = "up"             # up | down | none
    headline: bool = False
    group: str = ""


@dataclass
class Suite:
    id: str
    name: str
    description: str
    kind: str                      # eval | benchmark | test
    file_prefix: str               # file kết quả: evaluation/results/<file_prefix>*.json
    script: list[str]              # argv sau python, vd. ["evaluation/eval_memory.py"]
    params: list[Param]
    metrics: list[MetricSpec]
    normalize: Callable[[dict], dict]
    cost_hint: str = ""
    requires: list[str] = field(default_factory=list)
    out_ext: str = ".json"
    # Script không tự ghi JSON (vd. pytest → junit XML): file tạm → JSON chung.
    postprocess: Optional[Callable[[str, str], None]] = None
    variant_label: str = ""
    # Tham số tạo "biến thể" (vd. model, bộ lọc test): chỉ so xu hướng / chênh lệch giữa các lần cùng biến thể.
    variant_param: str = ""
    # Tham số chọn model → vai trò trong chi phí (vd. {"model": "agent"}); dùng để ước tính trước khi chạy.
    model_params: dict[str, str] = field(default_factory=dict)
    # Tham số nhân số lượt gọi API (vd. repeat, n) — ước tính tỉ lệ thuận so với lần chạy làm mốc.
    scale_params: list[str] = field(default_factory=list)

    def build_argv(self, params: dict, out_path: str) -> list[str]:
        argv = [sys.executable, *self.script]
        for p in self.params:
            v = params.get(p.name, p.default)
            if p.type == "bool":
                if v:
                    argv.append(p.cli_flag())
            elif v is not None and v != "":
                argv += [p.cli_flag(), str(v)]
        target = out_path + ".raw" if self.postprocess else out_path
        argv += self.out_args(target)
        return argv

    def out_args(self, path: str) -> list[str]:
        return ["--out", path]

    def availability(self) -> tuple[bool, str]:
        """Chạy được trên máy này không (script có trong image / bật cờ)."""
        if not runs_enabled():
            return False, "Chạy từ trang admin đang tắt (EVAL_RUNS_ENABLED=0)."
        target = next((a for a in self.script if a.endswith(".py") or a == "tests"), "")
        if target and not os.path.exists(os.path.join(ROOT, target)):
            return False, (f"Máy chủ này không có {target} (image production không chứa script eval). "
                           "Chạy trên máy dev — kết quả commit vào evaluation/results/ sẽ hiện ở đây.")
        return True, ""

    def public(self) -> dict:
        d = asdict(self)
        for k in ("normalize", "postprocess", "script", "out_ext"):
            d.pop(k, None)
        d["runnable"], d["run_disabled_reason"] = self.availability()
        return d


# ------------------------------------------------------------------ chuẩn hoá tham số
def coerce_params(suite: Suite, raw: dict) -> dict:
    """Kiểm tra + ép kiểu tham số từ UI theo khai báo; tham số lạ bị từ chối."""
    raw = raw or {}
    unknown = set(raw) - {p.name for p in suite.params}
    if unknown:
        raise ValueError(f"Tham số không hợp lệ: {', '.join(sorted(unknown))}")
    out: dict[str, Any] = {}
    for p in suite.params:
        v = raw.get(p.name, p.default)
        if v is None or v == "":
            out[p.name] = None if p.type != "bool" else False
            continue
        try:
            if p.type == "int":
                v = int(v)
            elif p.type == "float":
                v = float(v)
            elif p.type == "bool":
                v = v if isinstance(v, bool) else str(v).lower() in ("1", "true", "yes", "on")
            else:
                v = str(v).strip()
        except (TypeError, ValueError):
            raise ValueError(f"{p.label}: giá trị không hợp lệ")
        if p.type == "select" and v not in p.options:
            raise ValueError(f"{p.label}: phải là một trong {', '.join(p.options)}")
        if p.type == "str" and (len(v) > 200 or v.startswith("-")):
            raise ValueError(f"{p.label}: giá trị không hợp lệ")
        if p.type in ("int", "float"):
            if p.min is not None and v < p.min:
                raise ValueError(f"{p.label}: tối thiểu {p.min}")
            if p.max is not None and v > p.max:
                raise ValueError(f"{p.label}: tối đa {p.max}")
        out[p.name] = v
    return out


# ------------------------------------------------------------------ tiện ích adapter
def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _flatten(d: dict, prefix: str = "") -> dict[str, float]:
    out: dict[str, float] = {}
    for k, v in (d or {}).items():
        key = f"{prefix}{k}"
        if _num(v):
            out[key] = v
        elif isinstance(v, dict):
            out.update(_flatten(v, key + "."))
    return out


def _matrix(title: str, data: dict[str, dict]) -> dict:
    """{pipeline: {metric: v}} → bảng pipeline × chỉ số."""
    cols: list[str] = []
    for row in data.values():
        for c in row:
            if c not in cols:
                cols.append(c)
    return {"title": title, "columns": cols,
            "rows": [{"label": n, "values": [row.get(c) for c in cols]} for n, row in data.items()]}


def _scalar_cols(rows: list[dict], skip: set[str]) -> list[dict]:
    cols: list[str] = []
    for r in rows:
        for k, v in r.items():
            if k not in skip and k not in cols and (v is None or isinstance(v, (str, int, float, bool))):
                cols.append(k)
    return [{"key": c, "label": c, "fmt": "auto"} for c in cols]


def _cost_block(items: list[dict], n_cases: Optional[int], source: str, note: str = "") -> dict:
    """Khoản chi phí chung: items = [{role, model, tokens_in, tokens_out, usd, batch}].

    source: tokens (có số token) | cost_only (chỉ có số tiền) | free (không gọi API) | none (không ghi nhận).
    """
    total = sum(i["usd"] for i in items if i.get("usd") is not None) if items else (0.0 if source == "free" else None)
    tin = [i.get("tokens_in") for i in items]
    tout = [i.get("tokens_out") for i in items]
    return {
        "total_usd": total,
        "per_case_usd": (total / n_cases) if (total is not None and n_cases) else None,
        "tokens_in": sum(tin) if items and all(t is not None for t in tin) else None,
        "tokens_out": sum(tout) if items and all(t is not None for t in tout) else None,
        "n_cases": n_cases, "items": items, "source": source, "note": note,
    }


def _cost_metrics(c: dict) -> dict[str, float]:
    return {f"cost.{k}": c[k] for k in ("total_usd", "per_case_usd", "tokens_in", "tokens_out") if _num(c.get(k))}


# ------------------------------------------------------------------ adapter: tool-call
def norm_tool_calls(raw: dict) -> dict:
    traces = {}
    for t in raw.get("traces") or []:
        traces.setdefault((t.get("case"), t.get("rep", 0)), t)
    seen: dict[str, int] = {}
    rows = []
    for r in raw.get("rows") or []:
        rep = seen.get(r["id"], 0)
        seen[r["id"]] = rep + 1
        rid = r["id"] if rep == 0 else f"{r['id']}#{rep + 1}"
        tr = traces.get((r["id"], rep)) or {}
        rows.append({
            "id": rid, "label": r["id"], "category": r.get("category"), "pass": r.get("pass"),
            "cells": {"tools": " → ".join(r.get("tools") or []) or "—", "n_calls": r.get("n_calls"),
                      "forced_web": r.get("forced_web"), "latency_s": r.get("latency_s"),
                      "cost_usd": r.get("cost_usd")},
            "detail": {"checks": r.get("checks"), "answer": tr.get("answer"), "calls": tr.get("calls"),
                       "error": tr.get("error"),
                       **{k: v for k, v in r.items() if k not in ("checks", "tools", "id", "category", "pass")}},
        })
    s = raw.get("summary") or {}
    model = raw.get("model")
    has_tok = _num(s.get("tokens_in")) and _num(s.get("tokens_out"))
    cost = _cost_block(
        [{"role": "agent", "model": model, "usd": s.get("cost_usd"),
          "tokens_in": s.get("tokens_in") if has_tok else None, "tokens_out": s.get("tokens_out") if has_tok else None,
          "batch": False}] if _num(s.get("cost_usd")) else [],
        s.get("cases") or len(rows), "tokens" if has_tok else ("cost_only" if _num(s.get("cost_usd")) else "none"),
        "" if has_tok else "Lần chạy cũ chỉ ghi số tiền (không có số token).")
    return {
        "cost": cost,
        "metrics": {**_flatten(s), **_cost_metrics(cost)},
        "variant": raw.get("model"),
        "config": {"model": raw.get("model")},
        "tables": [],
        "groups": [{"id": "cases", "title": "Từng case", "columns": [
            {"key": "tools", "label": "Tool đã gọi", "fmt": "text"},
            {"key": "n_calls", "label": "Số lượt", "fmt": "int"},
            {"key": "forced_web", "label": "Buộc web", "fmt": "bool"},
            {"key": "latency_s", "label": "Thời gian", "fmt": "sec"},
            {"key": "cost_usd", "label": "Chi phí", "fmt": "usd"},
        ], "rows": rows}],
    }


# ------------------------------------------------------------------ adapter: memory
def norm_memory(raw: dict) -> dict:
    s = raw.get("summary") or {}
    metrics = _flatten({k: v for k, v in s.items() if k != "actions"})
    metrics.update(_flatten(s.get("actions") or {}, "actions."))
    seen: dict[str, int] = {}
    rows = []
    for r in raw.get("rows") or []:
        n = seen.get(r["id"], 0)
        seen[r["id"]] = n + 1
        failed = [k for k, ok in (r.get("checks") or {}).items() if not ok]
        rows.append({
            "id": r["id"] if n == 0 else f"{r['id']}#{n + 1}", "label": r["id"],
            "category": r.get("category"), "pass": r.get("pass"),
            "cells": {"actions": ", ".join(r.get("actions") or []) or "—", "n_memories": r.get("n_memories"),
                      "failed": ", ".join(failed) or "—", "latency_s": r.get("latency_s")},
            "detail": {"checks": r.get("checks"), "facts": r.get("facts")},
        })
    usage = raw.get("usage") or {}
    from .pricing import cost as _price  # import trễ: pricing import suites

    items = [{"role": u.get("role") or "memory", "model": m, "tokens_in": u.get("in"), "tokens_out": u.get("out", 0),
              "usd": u["usd"] if _num(u.get("usd")) else _price(m, u.get("in") or 0, u.get("out") or 0),
              "batch": False} for m, u in usage.items()]
    cost = _cost_block(items, s.get("cases"), "tokens" if items else "none",
                       "" if items else "Lần chạy cũ không ghi nhận token / chi phí.")
    metrics.update(_cost_metrics(cost))
    return {
        "cost": cost,
        "metrics": metrics, "variant": raw.get("model"),
        "config": {"model": raw.get("model")} if raw.get("model") else {},
        "tables": [{"title": "Tỉ lệ đạt theo loại kiểm tra", "columns": ["Tỉ lệ đạt"],
                    "rows": [{"label": k, "values": [v]} for k, v in (s.get("by_check") or {}).items()]}],
        "groups": [{"id": "cases", "title": "Từng case", "columns": [
            {"key": "actions", "label": "Hành động", "fmt": "text"},
            {"key": "n_memories", "label": "Số ký ức", "fmt": "int"},
            {"key": "failed", "label": "Kiểm tra trượt", "fmt": "text"},
            {"key": "latency_s", "label": "Thời gian", "fmt": "sec"},
        ], "rows": rows}],
    }


# ------------------------------------------------------------------ adapter: retrieval
_SYNTH_CACHE: dict[str, Any] = {}


def _synthetic_queries() -> list[dict]:
    path = os.path.join(EVAL_DIR, "synthetic_queries.json")
    try:
        mt = os.path.getmtime(path)
    except OSError:
        return []
    if _SYNTH_CACHE.get("mtime") != mt:
        try:
            _SYNTH_CACHE.update(mtime=mt, data=json.load(open(path, encoding="utf-8")))
        except (OSError, ValueError):
            return []
    return _SYNTH_CACHE.get("data") or []


def norm_retrieval(raw: dict) -> dict:
    cfg = raw.get("config") or {}
    k = cfg.get("k", 10)
    metrics = {**_flatten(raw.get("summary") or {}, "judge."), **_flatten(raw.get("known_item") or {}, "known_item.")}
    tables, groups = [], []
    if raw.get("summary"):
        tables.append(_matrix(f"Pooled LLM-judge (judge = {cfg.get('judge_model', '?')})", raw["summary"]))
    if raw.get("known_item"):
        tables.append(_matrix(f"Known-item ({cfg.get('synthetic', '?')} câu tổng hợp)", raw["known_item"]))

    pq = raw.get("per_query") or {}
    if pq:
        names = list(pq)
        nd = f"nDCG@{k}"
        queries = list(next(iter(pq.values())).keys())
        groups.append({"id": "judge", "title": f"Câu hỏi thật — {nd} theo pipeline",
                       "columns": [{"key": n, "label": n, "fmt": "ratio"} for n in names],
                       "rows": [{"id": q, "label": q, "category": None, "pass": None,
                                 "cells": {n: (pq[n].get(q) or {}).get(nd) for n in names},
                                 "detail": {n: pq[n].get(q) for n in names}} for q in queries]})
    ranks = raw.get("known_item_ranks") or {}
    if ranks:
        names = list(ranks)
        synth = _synthetic_queries()
        n_rows = max(len(v) for v in ranks.values())
        main = "hybrid_new" if "hybrid_new" in ranks else names[0]
        rows = []
        for i in range(n_rows):
            q = synth[i] if i < len(synth) else {}
            rank = ranks[main][i] if i < len(ranks[main]) else None
            rows.append({"id": f"ki{i + 1}", "label": q.get("query") or f"Câu #{i + 1}",
                         "category": None, "pass": rank is not None and rank <= k,
                         "cells": {n: (ranks[n][i] if i < len(ranks[n]) else None) for n in names},
                         "detail": {"gold": q.get("gold"), "source_title": q.get("source_title")}})
        groups.append({"id": "known_item", "title": f"Known-item — hạng của điều gốc (trống = ngoài top {k}); "
                                                    f"đạt = {main} tìm thấy",
                       "columns": [{"key": n, "label": n, "fmt": "rank"} for n in names], "rows": rows})
    usage = (raw.get("usage") or {}).get("judge")
    n_q = len(next(iter(pq.values()))) if pq else None
    if usage:
        cost = _cost_block([{"role": "judge", "model": usage.get("model"), "tokens_in": usage.get("in"),
                             "tokens_out": usage.get("out"), "usd": usage.get("usd"),
                             "batch": bool(usage.get("batch"))}], n_q, "tokens",
                           "Chỉ tính lượt chấm mới; cặp đã có trong cache chấm không tốn thêm.")
    elif cfg.get("skip_judge"):
        cost = _cost_block([], None, "free", "Bỏ qua LLM-judge — không gọi Claude (chỉ embedding truy vấn, không đáng kể).")
    else:
        cost = _cost_block([], n_q, "none", "Lần chạy cũ không ghi chi phí judge.")
    metrics.update(_cost_metrics(cost))
    return {"cost": cost, "metrics": metrics, "variant": None, "config": cfg, "tables": tables, "groups": groups}


# ------------------------------------------------------------------ adapter: exceptions
def norm_exceptions(raw: dict) -> dict:
    metrics = {}
    tables, groups = [], []
    for sec in ("retrieval", "answers"):
        part = raw.get(sec) or {}
        s = part.get("summary") or {}
        metrics.update(_flatten(s, f"{sec}."))
        if s:
            tables.append({"title": "Truy hồi" if sec == "retrieval" else "Câu trả lời", "columns": ["Giá trị"],
                           "rows": [{"label": k, "values": [v]} for k, v in s.items() if _num(v)]})
        rows = part.get("rows") or []
        if rows:
            label_key = "cau_hoi" if "cau_hoi" in rows[0] else None
            cols = _scalar_cols(rows, {"cau_hoi", "query"})
            groups.append({
                "id": sec, "title": "Truy hồi từng case — A = điều chính, B = ngoại lệ; đạt = có B khi BẬT"
                if sec == "retrieval" else "Câu trả lời từng case",
                "columns": cols,
                "rows": [{"id": f"{sec}{i + 1}", "label": (r.get(label_key) if label_key else None) or f"Case #{i + 1}",
                          "category": None, "pass": r.get("b_on") if sec == "retrieval" else r.get("pass"),
                          "cells": {c["key"]: r.get(c["key"]) for c in cols}, "detail": r}
                         for i, r in enumerate(rows)],
            })
    if _num(raw.get("claude_cost_usd")):
        metrics["claude_cost_usd"] = raw["claude_cost_usd"]
    cfg = raw.get("config") or {}
    u = raw.get("usage") or {}
    n = raw.get("n_cases")
    if u:
        cost = _cost_block([{"role": "gen+judge", "model": u.get("model"), "tokens_in": u.get("in"),
                             "tokens_out": u.get("out"), "usd": raw.get("claude_cost_usd"), "batch": False}], n, "tokens")
    elif _num(raw.get("claude_cost_usd")):
        cost = _cost_block([{"role": "gen+judge", "model": cfg.get("gen_model") or "claude-sonnet-5-5",
                             "usd": raw["claude_cost_usd"], "batch": False}], n, "cost_only",
                           "Lần chạy cũ không ghi model — giả định model mặc định claude-sonnet-5-5.")
    else:
        cost = _cost_block([], n, "none")
    metrics.update(_cost_metrics(cost))
    return {"cost": cost, "metrics": metrics, "variant": None, "config": cfg, "tables": tables, "groups": groups}


# ------------------------------------------------------------------ pytest (junit XML → JSON chung)
def pytest_postprocess(raw_path: str, out_path: str) -> None:
    root = ET.parse(raw_path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    rows = []
    for s in suites:
        for tc in s.iter("testcase"):
            status, msg = "passed", ""
            for tag in ("failure", "error", "skipped"):
                el = tc.find(tag)
                if el is not None:
                    status = {"failure": "failed", "error": "error", "skipped": "skipped"}[tag]
                    msg = (el.get("message") or "") + ("\n" + el.text if el.text else "")
                    break
            cls = tc.get("classname") or ""
            parts = cls.split(".")
            mod = next((i for i, x in enumerate(parts) if x.startswith("test_")), len(parts) - 1)
            rows.append({"id": f"{cls}::{tc.get('name')}", "file": "/".join(parts[: mod + 1]) + ".py",
                         "name": tc.get("name"), "status": status, "time": float(tc.get("time") or 0),
                         "message": msg[:4000]})
    n = len(rows)
    cnt = {st: sum(r["status"] == st for r in rows) for st in ("passed", "failed", "error", "skipped")}
    ran = n - cnt["skipped"]
    out = {"summary": {"tests": n, **cnt, "pass_rate": (cnt["passed"] / ran) if ran else None,
                       "duration_s": round(sum(r["time"] for r in rows), 2)}, "rows": rows}
    json.dump(out, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.remove(raw_path)


def norm_pytest(raw: dict) -> dict:
    rows = raw.get("rows") or []
    return {
        "cost": _cost_block([], (raw.get("summary") or {}).get("tests"), "free", "Unit test chạy offline, không gọi API."),
        "metrics": {**_flatten(raw.get("summary") or {}), "cost.total_usd": 0.0},
        "variant": None, "config": {}, "tables": [],
        "groups": [{"id": "tests", "title": "Từng test", "columns": [
            {"key": "status", "label": "Trạng thái pytest", "fmt": "text"},
            {"key": "time", "label": "Thời gian", "fmt": "sec"},
        ], "rows": [{"id": r["id"], "label": r["name"], "category": r["file"],
                     "pass": None if r["status"] == "skipped" else r["status"] == "passed",
                     "cells": {"status": r["status"], "time": r["time"]},
                     "detail": {"message": r["message"]} if r["message"] else {}} for r in rows]}],
    }


class PytestSuite(Suite):
    def out_args(self, path: str) -> list[str]:
        return [f"--junitxml={path}"]


# ------------------------------------------------------------------ adapter: rà soát hợp đồng
def _review_pass(r: dict) -> bool:
    if r.get("error"):
        return False
    for m in r.get("matches") or []:
        if not m.get("bat_buoc"):
            continue
        if m.get("danh_gia") == "trai_luat" and m.get("he_thong") != "trai_luat":
            return False
        if m.get("danh_gia") == "bat_loi" and m.get("he_thong") not in ("trai_luat", "bat_loi"):
            return False
    return not (r.get("bao_nham_trai_luat") or r.get("fp_trai_luat"))


def norm_review(raw: dict) -> dict:
    s = raw.get("summary") or {}
    cfg = raw.get("config") or {}
    from .pricing import cost as _price  # import trễ: pricing import suites

    items = [{"role": "review", "model": m, "tokens_in": u.get("in"), "tokens_out": u.get("out"),
              "usd": u["usd"] if _num(u.get("usd")) else _price(m, u.get("in") or 0, u.get("out") or 0),
              "batch": False} for m, u in (raw.get("usage") or {}).items()]
    cost = _cost_block(items, s.get("runs"), "tokens" if items else "none",
                       "Chưa tính tiền Tavily (xem tavily_calls)." if items else "Không ghi nhận token.")
    seen: dict[str, int] = {}
    rows = []
    for r in raw.get("rows") or []:
        n = seen.get(r["id"], 0)
        seen[r["id"]] = n + 1
        tl = [m for m in r.get("matches") or [] if m.get("danh_gia") == "trai_luat" and m.get("bat_buoc")]
        rows.append({
            "id": r["id"] if n == 0 else f"{r['id']}#{n + 1}", "label": r["id"],
            "category": r.get("loai"), "pass": _review_pass(r),
            "cells": {"trai_luat": f"{sum(1 for m in tl if m.get('he_thong') == 'trai_luat')}/{len(tl)}" if tl else "—",
                      "fp": len(r.get("fp") or []), "nham_tl": (r.get("bao_nham_trai_luat") or 0) + (r.get("fp_trai_luat") or 0),
                      "pii": sum((r.get("pii") or {}).values()), "latency_s": r.get("latency_s")},
            "detail": {k: r.get(k) for k in ("matches", "fp", "bao_nham", "n_he_thong", "pii", "calls", "usage", "error")},
        })
    groups = raw.get("groups") or {}
    return {
        "cost": cost,
        "metrics": {**_flatten(s), **_cost_metrics(cost)},
        "variant": raw.get("model"),
        "config": {k: cfg.get(k) for k in ("model", "web", "flags", "repeat", "pairs", "khac", "only", "cases", "nhan_chua_soat",
                                            "commit", "doc_review_dirty") if k in cfg},
        "tables": [_matrix("Theo loại hợp đồng", {
            g: {"trai_luat.recall": v.get("trai_luat", {}).get("recall"),
                "phat_hien.recall": v.get("phat_hien", {}).get("recall"),
                "phat_hien.precision": v.get("phat_hien", {}).get("precision"),
                "bao_nham_trai_luat": v.get("bao_nham_trai_luat", {}).get("total")}
            for g, v in groups.items()})] if groups else [],
        "groups": [{"id": "cases", "title": "Từng case", "columns": [
            {"key": "trai_luat", "label": "Trái luật bắt được", "fmt": "text"},
            {"key": "fp", "label": "Báo ngoài nhãn", "fmt": "int"},
            {"key": "nham_tl", "label": "Báo nhầm trái luật", "fmt": "int"},
            {"key": "pii", "label": "PII lọt ra", "fmt": "int"},
            {"key": "latency_s", "label": "Thời gian", "fmt": "sec"},
        ], "rows": rows}],
    }


# ------------------------------------------------------------------ adapter: nhận diện hợp đồng từ ô chat
def norm_review_intake(raw: dict) -> dict:
    s = raw.get("summary") or {}
    rows = []
    for r in raw.get("chi_tiet") or []:
        dung = r["de_nghi"] == (r["nhan"] == "hop_dong")
        if dung and r["nhan"] == "hop_dong":
            dung = r.get("loai") == r.get("loai_mong_doi")
        rows.append({"id": r["id"], "label": r["id"], "category": r["nhan"], "pass": dung,
                     "cells": {"de_nghi": "đề nghị rà soát" if r["de_nghi"] else "chat thường",
                               "loai": r.get("loai") or "—", "loai_mong_doi": r.get("loai_mong_doi") or "—",
                               "so_ky_tu": r.get("so_ky_tu")},
                     "detail": {}})
    return {
        "cost": _cost_block([], s.get("mau"), "free", "Chạy tại máy, không gọi API."),
        "metrics": {**_flatten(s), "cost.total_usd": 0.0},
        "variant": raw.get("detector"),
        "config": {k: raw.get(k) for k in ("detector", "mo_ta", "commit") if raw.get(k)},
        "tables": [],
        "groups": [{"id": "mau", "title": "Từng mẫu", "columns": [
            {"key": "de_nghi", "label": "Kết quả", "fmt": "text"},
            {"key": "loai", "label": "Loại gợi ý", "fmt": "text"},
            {"key": "loai_mong_doi", "label": "Loại đúng", "fmt": "text"},
            {"key": "so_ky_tu", "label": "Số ký tự", "fmt": "int"},
        ], "rows": rows}],
    }


# ------------------------------------------------------------------ adapter: nhận diện yêu cầu soạn thảo
def norm_drafting_intent(raw: dict) -> dict:
    """Holdout không có `chi_tiet` (chỉ số tổng hợp) nên không có bảng từng câu."""
    cs = raw.get("chi_so") or {}
    ti_le = ("the_dien_nham", "ro_dung_loai", "keo_nham", "vai_tro_dung", "bo_sot", "goi_y_dung", "goi_llm_chat", "dung_het")
    metrics: dict[str, float] = {"so_cau": raw.get("so_cau") or 0}
    for k, c in cs.items():
        if k in ti_le or k.startswith("dung."):
            if c["tong"]:
                metrics[k] = c["dat"] / c["tong"]
        else:
            metrics[k] = c["dat"]
    bat_buoc = [c for c in raw.get("cong") or [] if c.get("bat_buoc")]
    metrics["cong_truot"] = sum(1 for c in bat_buoc if not c.get("dat"))
    ket_qua = {True: "đạt", False: "không đạt", None: "chưa đo được"}

    def ngan(d: dict) -> str:
        return " · ".join(str(v) for v in (d.get("nhanh"), d.get("loai"), "cần xác nhận" if d.get("can_xac_nhan") else None) if v)

    rows = [{"id": r["id"], "label": r["cau"], "category": r["mong"]["nhanh"], "pass": r["dat"],
             "cells": {"mong": ngan(r["mong"]), "ra": ngan(r["ra"]), "duong_cu": r["ra"].get("duong_cu") or "—",
                       "the": r.get("the_dang_mo") or "—"},
             "detail": {"mong": r["mong"], "ra": r["ra"]}} for r in raw.get("chi_tiet") or []]
    llm = (cs.get("goi_llm") or {}).get("dat") or 0
    x = raw.get("llm") or {}
    items = [{"role": "tầng 2", "model": ", ".join(x["model"]), "tokens_in": x["tokens_in"], "tokens_out": x["tokens_out"], "usd": x["usd"],
              "batch": False}] if x.get("co_tra_loi") else []
    cost = _cost_block(items, raw.get("so_cau"), "tokens" if items else "none" if llm else "free",
                       "" if items else "Có gọi LLM, chưa ghi token." if llm else "Chạy tại máy, không gọi API.")
    return {
        "cost": cost,
        "metrics": {**metrics, **_cost_metrics(cost)},
        "variant": f"{raw.get('detector')} · {raw.get('tap')}",
        "config": {k: raw.get(k) for k in ("detector", "mo_ta", "tap", "nguon", "cau_trung", "trung_khac_nhan", "commit") if raw.get(k)},
        "tables": [{"title": "Số câu", "columns": ["Số câu", "Trên tổng"],
                    "rows": [{"label": k, "values": [c["dat"], c["tong"]]} for k, c in cs.items()]},
                   {"title": "Cổng (05-eval.md)", "columns": ["Kết quả", "Áp cho tập này"],
                    "rows": [{"label": c["chi_so"], "values": [ket_qua[c["dat"]], "có" if c["bat_buoc"] else "tham khảo"]}
                             for c in raw.get("cong") or []]}],
        "groups": [{"id": "cau", "title": "Từng câu (dev)", "columns": [
            {"key": "mong", "label": "Đúng ra", "fmt": "text"},
            {"key": "ra", "label": "Kết quả", "fmt": "text"},
            {"key": "the", "label": "Thẻ đang mở", "fmt": "text"},
            {"key": "duong_cu", "label": "Đường hiện tại", "fmt": "text"},
        ], "rows": rows}] if rows else [],
    }


# ------------------------------------------------------------------ registry
_RET_PIPES = ("hybrid_new", "bm25_only")
_OPENAI_CHAT = ["gpt-4.1", "gpt-4.1-mini", "gpt-4o", "gpt-4o-mini"]
_CLAUDE = ["claude-sonnet-5-5", "claude-opus-5-5", "claude-haiku-5-5"]
_COST_SPECS = [
    MetricSpec("cost.total_usd", "Chi phí lần chạy", "usd", "down", True, group="Chi phí"),
    MetricSpec("cost.per_case_usd", "Chi phí / case", "usd", "down", group="Chi phí"),
    MetricSpec("cost.tokens_in", "Token vào", "int", "down", group="Chi phí"),
    MetricSpec("cost.tokens_out", "Token ra", "int", "down", group="Chi phí"),
]

SUITES: list[Suite] = [
    Suite(
        id="retrieval", kind="benchmark", name="Truy hồi (retrieval)",
        description="Pooled LLM-judge trên câu hỏi thật + known-item trên câu tổng hợp. "
                    "So sánh pipeline chatbot (hybrid_new) với mốc BM25.",
        file_prefix="nogt_eval_", script=["evaluation/eval_retrieval_nogt.py"],
        requires=["Milvus", "Neo4j", "MySQL", "OpenAI", "Claude (nếu chấm judge)"],
        cost_hint="Judge Claude tốn tiền theo --budget (mặc định trần $3); bật “Bỏ qua judge” để chỉ chạy known-item.",
        params=[
            Param("skip_judge", "Bỏ qua LLM-judge (chỉ known-item)", "bool", True),
            Param("synthetic", "Số câu known-item", "int", 100, min=0, max=500),
            Param("judge_model", "Model judge", "select", "claude-sonnet-5-5", options=_CLAUDE),
            Param("judge_effort", "Effort judge", "select", "low", options=["low", "medium", "high"]),
            Param("budget", "Trần chi phí judge (USD)", "float", 1.0, min=0, max=20),
            Param("limit", "Giới hạn số câu hỏi thật", "int", None, min=1, max=1000, help="Để trống = tất cả"),
            Param("dry_run", "Dry-run (chỉ ước tính chi phí)", "bool", False),
        ],
        metrics=[
            *[MetricSpec(f"known_item.{p}.{m}", f"{p} · {m}", "ratio", "up",
                         headline=(p == "hybrid_new" and m in ("Hit@1", "Hit@10", "MRR@10")), group="Known-item")
              for p in _RET_PIPES for m in ("Hit@1", "Hit@5", "Hit@10", "MRR@10")],
            *[MetricSpec(f"judge.{p}.{m}", f"{p} · {m}", "ratio", "up",
                         headline=(p == "hybrid_new" and m == "nDCG@10"), group="LLM-judge")
              for p in _RET_PIPES for m in ("P@5", "P@10", "nDCG@10", "MRR@10(rel=2)", "Top1")],
            *_COST_SPECS,
        ],
        model_params={"judge_model": "judge"},
        normalize=norm_retrieval,
    ),
    Suite(
        id="tool_calls", kind="eval", name="Gọi tool của agent",
        description="Agent có gọi đúng tool, đúng tham số, đúng lúc trên 23 case có kỳ vọng ghi sẵn.",
        file_prefix="tool_eval_", script=["evaluation/eval_tool_calls.py"], variant_label="Model", variant_param="model",
        requires=["Milvus", "Neo4j", "MySQL", "OpenAI", "Tavily"],
        cost_hint="Khoảng $0.1 (gpt-4o-mini) – $1 (gpt-4.1) mỗi lần lặp.",
        params=[
            Param("model", "Model agent", "select", "gpt-4.1", options=_OPENAI_CHAT),
            Param("repeat", "Số lần lặp mỗi case", "int", 1, min=1, max=10,
                  help="Agent không tất định — nên ≥ 3 để có mốc tin cậy"),
            Param("only", "Chỉ nhóm (category)", "str", None),
            Param("ids", "Chỉ các case (id, phân cách dấu phẩy)", "str", None),
            Param("max_iterations", "Số vòng tối đa", "int", 6, min=1, max=12),
        ],
        metrics=[
            MetricSpec("case_pass", "Tỉ lệ case đạt", "pct", "up", True),
            MetricSpec("must_call_recall", "Gọi tool bắt buộc", "pct", "up"),
            MetricSpec("should_call_recall", "Gọi tool nên gọi", "pct", "up"),
            MetricSpec("first_tool_acc", "Tool đầu tiên đúng", "pct", "up"),
            MetricSpec("forced_web_acc", "Buộc web đúng", "pct", "up"),
            MetricSpec("answer_check", "Câu trả lời đủ từ khoá", "pct", "up"),
            MetricSpec("forbidden_rate", "Gọi tool bị cấm", "pct", "down"),
            MetricSpec("invalid_id_rate", "Bịa mã điều luật", "pct", "down", True),
            MetricSpec("empty_arg_rate", "Thiếu tham số", "pct", "down"),
            MetricSpec("redundant_rate", "Gọi trùng", "pct", "down"),
            MetricSpec("over_budget_rate", "Vượt trần số lượt", "pct", "down"),
            MetricSpec("max_iter_rate", "Chạm trần vòng lặp", "pct", "down"),
            MetricSpec("avg_calls", "Số lượt gọi TB", "num", "none"),
            MetricSpec("avg_latency_s", "Thời gian TB", "sec", "down", True),
            *_COST_SPECS,
            MetricSpec("cost_usd", "Chi phí (script)", "usd", "down"),
            MetricSpec("cases", "Số case", "int", "none"),
        ],
        model_params={"model": "agent"}, scale_params=["repeat"],
        normalize=norm_tool_calls,
    ),
    Suite(
        id="memory", kind="eval", name="Bộ nhớ người dùng",
        description="Trích xuất / cập nhật / xoá ký ức, không lộ thông tin nhạy cảm, không trùng lặp.",
        file_prefix="memory_eval_", script=["evaluation/eval_memory.py"],
        requires=["Milvus", "MongoDB", "OpenAI"], cost_hint="Vài cent mỗi lần.",
        params=[
            Param("model", "Model trích xuất / cập nhật ký ức", "select", "gpt-4o-mini", options=_OPENAI_CHAT),
            Param("repeat", "Số lần lặp", "int", 1, min=1, max=10),
            Param("only", "Chỉ nhóm (category)", "str", None),
        ],
        variant_label="Model", variant_param="model", model_params={"model": "memory"}, scale_params=["repeat"],
        metrics=[
            MetricSpec("case_pass", "Tỉ lệ case đạt", "pct", "up", True),
            MetricSpec("sensitive_leaks", "Lộ thông tin nhạy cảm", "int", "down", True),
            MetricSpec("duplicate_or_stale", "Trùng / lỗi thời", "int", "down", True),
            MetricSpec("avg_latency_s", "Thời gian TB", "sec", "down"),
            *_COST_SPECS,
            MetricSpec("cases", "Số case", "int", "none"),
        ],
        normalize=norm_memory,
    ),
    Suite(
        id="exceptions", kind="eval", name="Ngoại lệ “cho phép nhưng cấm”",
        description="Khi điều chính cho phép, kết quả có kèm khoản cấm / ngoại lệ liên quan không (tắt/bật kiểm tra ngoại lệ).",
        file_prefix="exception_eval_", script=["evaluation/eval_exceptions.py"],
        requires=["Milvus", "Neo4j", "OpenAI", "Claude"],
        cost_hint="Claude sinh case + judge, trần theo --budget (mặc định $1.5).",
        params=[
            Param("n", "Số case", "int", 30, min=1, max=200),
            Param("seed", "Seed", "int", 11),
            Param("answers", "Đo cả câu trả lời (agent + judge)", "bool", False),
            Param("budget", "Trần chi phí Claude (USD)", "float", 1.5, min=0, max=20),
            Param("gen_model", "Model sinh case + judge", "select", "claude-sonnet-5-5", options=_CLAUDE),
        ],
        model_params={"gen_model": "gen+judge"}, scale_params=["n"],
        metrics=[
            MetricSpec("retrieval.B (ngoại lệ) có — BẬT kiểm tra ngoại lệ", "Có ngoại lệ — BẬT", "pct", "up", True),
            MetricSpec("retrieval.B (ngoại lệ) có — TẮT kiểm tra ngoại lệ", "Có ngoại lệ — TẮT", "pct", "up"),
            MetricSpec("retrieval.B có | A có — BẬT", "Có ngoại lệ khi có điều chính — BẬT", "pct", "up", True),
            MetricSpec("retrieval.A (điều chính) có trong kết quả", "Có điều chính", "pct", "up", True),
            MetricSpec("retrieval.số kết quả TB — TẮT", "Số kết quả TB — TẮT", "num", "none"),
            MetricSpec("retrieval.số kết quả TB — BẬT", "Số kết quả TB — BẬT", "num", "none"),
            *_COST_SPECS,
        ],
        normalize=norm_exceptions,
    ),
    Suite(
        id="review", kind="eval", name="Rà soát hợp đồng",
        description="Trang /review trên bộ hợp đồng bán tổng hợp có nhãn (evaluation/review_cases): "
                    "bắt đúng điều khoản trái luật / bất lợi, căn cứ đúng điều, không báo nhầm, không lộ PII.",
        file_prefix="review_eval_", script=["evaluation/eval_review.py"], variant_label="Model", variant_param="model",
        requires=["Milvus", "Neo4j", "MySQL", "OpenAI", "Tavily (nếu web khác off)"],
        cost_hint="Đo 21/12/2026 (gpt-4o-mini, 24 case): ~$0.04 và ~9 lượt Tavily mỗi lần lặp; "
                  "model lớn hơn tốn hơn theo bảng giá.",
        params=[
            Param("model", "Model rà soát", "select", "gpt-4o-mini", options=_OPENAI_CHAT),
            Param("repeat", "Số lần lặp mỗi case", "int", 1, min=1, max=5,
                  help="≥ 2 để đo độ ổn định của kết luận “trái luật”"),
            Param("web", "Tra web", "select", "auto", options=["auto", "always", "off"]),
            Param("only", "Chỉ loại hợp đồng", "str", None,
                  help="thue_nha | lao_dong | mua_ban | vay | dat_coc | dich_vu | khac (loại chưa có bộ riêng)"),
            Param("ids", "Chỉ các case (id, phân cách dấu phẩy)", "str", None),
            Param("limit", "Giới hạn số case", "int", None, min=1, max=100),
            Param("pairs", "Chạy cả case cặp (đổi bên người dùng)", "bool", False),
            Param("khac", "Chạy cả case loại khác (gia công, vận chuyển…)", "bool", False,
                  help="Mặc định chỉ 24 case của 6 loại có bộ riêng, để so được với các lần trước"),
            Param("dry_run", "Dry-run (chỉ kiểm tra bộ case)", "bool", False),
        ],
        metrics=[
            MetricSpec("trai_luat.recall", "Bắt được trái luật", "pct", "up", True, group="Trái luật"),
            MetricSpec("trai_luat.precision", "Độ chính xác “trái luật”", "pct", "up", True, group="Trái luật"),
            MetricSpec("trai_luat.can_cu_dung", "Căn cứ đúng điều", "pct", "up", True, group="Trái luật"),
            MetricSpec("bao_nham_trai_luat.total", "Báo nhầm trái luật", "int", "down", True, group="Trái luật"),
            MetricSpec("ban_sach.vi_pham", "“Trái luật” trên bản sạch", "int", "down", group="Trái luật"),
            MetricSpec("bat_loi.recall", "Bắt được bất lợi", "pct", "up", group="Bất lợi"),
            MetricSpec("phat_hien.recall", "Phát hiện (mọi tầng)", "pct", "up", True, group="Phát hiện"),
            MetricSpec("phat_hien.recall_ke_ca_xem_lai", "Phát hiện kể cả “cần xem lại”", "pct", "up", group="Phát hiện"),
            MetricSpec("phat_hien.precision", "Độ chính xác phát hiện", "pct", "up", group="Phát hiện"),
            MetricSpec("phat_hien.f1", "F1 phát hiện", "pct", "up", True, group="Phát hiện"),
            MetricSpec("cau_trich_co_that_rate", "Câu trích có trong hợp đồng", "pct", "up", group="Phát hiện"),
            MetricSpec("phan_loai.dung_rate", "Nhận đúng loại hợp đồng", "pct", "up", group="Phát hiện"),
            MetricSpec("ten_loai_khop_rate", "Gợi ý đúng tên loại (case loại khác)", "pct", "up", group="Phát hiện"),
            MetricSpec("sai_tang_rate", "Đúng chỗ nhưng sai tầng", "pct", "down", group="Phát hiện"),
            MetricSpec("danh_muc.recall", "Thiếu sót bắt được", "pct", "up", group="Phát hiện"),
            MetricSpec("on_dinh_vi_pham", "Ổn định “trái luật” giữa các lần", "pct", "up", group="Ổn định"),
            MetricSpec("cap.sai_ben", "Báo bất lợi sai bên (case cặp)", "int", "down", group="Ổn định"),
            MetricSpec("pii.llm", "PII gửi tới LLM", "int", "down", True, group="Dữ liệu cá nhân"),
            MetricSpec("pii.search", "PII trong truy vấn tra cứu", "int", "down", group="Dữ liệu cá nhân"),
            MetricSpec("pii.web", "PII gửi lên web search", "int", "down", True, group="Dữ liệu cá nhân"),
            MetricSpec("pii.log", "PII trong log", "int", "down", group="Dữ liệu cá nhân"),
            MetricSpec("tavily_calls", "Lượt Tavily", "int", "down", group="Chi phí"),
            MetricSpec("avg_latency_s", "Thời gian TB / case", "sec", "down", group="Chi phí"),
            *_COST_SPECS,
            MetricSpec("runs", "Số lượt", "int", "none"),
            MetricSpec("errors", "Lượt lỗi", "int", "down"),
        ],
        model_params={"model": "review"}, scale_params=["repeat"],
        normalize=norm_review,
    ),
    Suite(
        id="review_intake", kind="eval", name="Nhận diện hợp đồng từ ô chat",
        description="Bộ 51 mẫu (evaluation/review_intake): hợp đồng, văn bản dễ nhầm, đoạn trích ngắn. "
                    "Đo bộ nhận diện quyết định có đề nghị “Rà soát?” hay không và gợi ý loại hợp đồng.",
        file_prefix="review_intake_", script=["evaluation/review_sets.py", "--intake"],
        variant_label="Bộ nhận diện", variant_param="detector",
        requires=["Node.js + frontend/node_modules (bộ tạm ở trình duyệt, bước 2c)"],
        cost_hint="Miễn phí: chạy tại máy, không gọi API.",
        params=[Param("detector", "Bộ nhận diện", "select", "fe", options=["fe"],
                      help="fe: bộ tạm ở trình duyệt (frontend/src/lib/review-in-chat.ts); bước 4d thêm intake.py")],
        metrics=[
            MetricSpec("nhan_dien_hop_dong", "Nhận ra hợp đồng", "pct", "up", True),
            MetricSpec("rasoat_nham", "Đề nghị rà soát nhầm", "int", "down", True),
            MetricSpec("loai_dung", "Gợi ý đúng loại", "pct", "up", True),
            MetricSpec("mau", "Số mẫu", "int", "none"),
            MetricSpec("hop_dong", "Số hợp đồng", "int", "none"),
            MetricSpec("cost.total_usd", "Chi phí", "usd", "down"),
        ],
        normalize=norm_review_intake,
    ),
    Suite(
        id="drafting_intent", kind="eval", name="Nhận diện yêu cầu soạn thảo",
        description="Tin nhắn chat nào là yêu cầu soạn văn bản, loại nào, khi nào phải hỏi lại "
                    "(evaluation/drafting_intent, docs/specs/drafting-v1/05-eval.md). Holdout chỉ hiện số tổng hợp.",
        file_prefix="drafting_intent_", script=["evaluation/eval_drafting_intent.py"],
        variant_label="Bộ nhận diện · tập",
        cost_hint="hien_tai, tang1: miễn phí. ca_hai: chỉ câu chưa rõ loại mới gọi LLM, dưới 0,01 USD mỗi lần chạy.",
        params=[Param("detector", "Bộ nhận diện", "select", "hien_tai", options=["hien_tai", "tang1", "ca_hai"],
                      help="hien_tai: bản cũ, chưa có soạn thảo; tang1: chỉ code; ca_hai: code rồi LLM (gọi API thật)"),
                Param("tap", "Tập câu thử", "select", "dev", options=["dev", "dev_moi", "dev_tang_2", "dev_vong_cuoi", "dev_tat_ca", "holdout"])],
        metrics=[
            MetricSpec("the_dien_nham", "Hiện thẻ điền khi phải hỏi", "pct", "down", True),
            MetricSpec("the_dien_sai_loai", "Thẻ điền sai loại (câu)", "int", "down"),
            MetricSpec("the_dien_chua_hoi", "Thẻ điền đúng loại mà chưa hỏi (câu)", "int", "down"),
            MetricSpec("ro_dung_loai", "Câu rõ ra đúng loại", "pct", "up", True),
            MetricSpec("ro_sai_loai", "Câu rõ ra sai loại (câu)", "int", "down"),
            MetricSpec("ro_hoi_lai", "Câu rõ bị hỏi lại (câu)", "int", "none"),
            MetricSpec("ro_nhanh_khac", "Câu rõ đi nhánh khác (câu)", "int", "down"),
            MetricSpec("keo_nham", "Chat thường bị kéo vào soạn", "pct", "down", True),
            MetricSpec("doi_o_nham", "Đổi ô nhầm (câu)", "int", "down", True),
            MetricSpec("ngoai_pham_vi_dung_the", "Ngoài phạm vi bị dựng thẻ (câu)", "int", "down"),
            MetricSpec("tu_choi_dung_the", "Phải từ chối mà dựng thẻ (câu)", "int", "down"),
            MetricSpec("hoi_doi_o_thua", "Hỏi đổi ô thừa (câu)", "int", "down"),
            MetricSpec("doi_khong_hoi", "Phải hỏi mà tự đổi ô (câu)", "int", "down"),
            MetricSpec("vai_tro_dung", "Vai trò đúng", "pct", "up"),
            MetricSpec("vai_tro_trong", "Vai trò để trống (câu có nói rõ)", "int", "down"),
            MetricSpec("vai_tro_nguoc", "Vai trò chọn ngược", "int", "down"),
            MetricSpec("vai_tro_doan_mo", "Tự chọn vai trò khi câu không nói rõ", "int", "down"),
            MetricSpec("bo_sot", "Nhờ soạn mà bị đưa sang chat thường", "pct", "down"),
            MetricSpec("goi_y_dung", "Dữ kiện bóc đúng", "pct", "up"),
            MetricSpec("goi_llm_chat", "Chat thường phải gọi LLM", "pct", "down"),
            MetricSpec("tra_loi_chao", "Câu soạn bị trả lời như câu chào", "int", "down"),
            MetricSpec("khong_tra_loi", "Bị chặn spam hoặc chuyển người", "int", "down"),
            MetricSpec("cong_truot", "Cổng bắt buộc chưa đạt", "int", "down"),
            MetricSpec("dung_het", "Đạt trên mọi câu", "pct", "up"),
            MetricSpec("so_cau", "Số câu", "int", "none"),
            MetricSpec("cost.total_usd", "Chi phí", "usd", "down"),
        ],
        normalize=norm_drafting_intent,
    ),
    PytestSuite(
        id="unit_tests", kind="test", name="Unit test (pytest)",
        description="Toàn bộ tests/ — chạy offline, không gọi dịch vụ thật.",
        file_prefix="pytest_", script=["-m", "pytest", "tests", "-q", "-p", "no:cacheprovider"],
        cost_hint="Miễn phí.", requires=[], variant_label="Lọc -k", variant_param="k",
        params=[Param("k", "Lọc test (-k)", "str", None, flag="-k")],
        metrics=[
            MetricSpec("pass_rate", "Tỉ lệ đạt", "pct", "up", True),
            MetricSpec("failed", "Trượt", "int", "down", True),
            MetricSpec("error", "Lỗi", "int", "down", True),
            MetricSpec("tests", "Số test", "int", "none", True),
            MetricSpec("passed", "Đạt", "int", "up"),
            MetricSpec("skipped", "Bỏ qua", "int", "none"),
            MetricSpec("duration_s", "Thời gian", "sec", "down"),
            MetricSpec("cost.total_usd", "Chi phí", "usd", "down"),
        ],
        normalize=norm_pytest, postprocess=pytest_postprocess,
    ),
]

SUITES_BY_ID = {s.id: s for s in SUITES}


def suite_for_file(name: str) -> Optional[Suite]:
    for s in SUITES:
        if name.startswith(s.file_prefix) and name.endswith(".json"):
            return s
    return None
