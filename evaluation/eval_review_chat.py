"""
Eval chat gắn hợp đồng (bước 4c; 05-eval.md mục 1b, 03-thiet-ke.md mục 13). Bộ câu hỏi: evaluation/review_chat/*.yaml.

Hai chế độ, cùng agent (services/agentic_rag.agent_events), cùng câu hỏi:
- truoc: chat như bước 2c — tin nhắn kết quả rà soát (tóm tắt, giá trị thật) nằm trong lịch sử, không tool hợp đồng,
  câu hỏi gửi nguyên văn;
- sau:   cờ DOC_REVIEW_CHAT_CONTEXT — lần rà soát đã lưu (bản đã che) gắn vào cuộc trò chuyện, tool contract_clause /
  review_findings / find_my_contract, câu hỏi che bằng bảng ánh xạ như trình duyệt, kiểm câu trích trong câu trả lời.

Lần rà soát giả lập từ chính nhãn của case (phat_hien_mong_doi) để chấm chất lượng chat tách khỏi chất lượng rà soát.
Agent gọi thẳng (bỏ bước chuẩn hoá câu hỏi / lọc ngoài phạm vi của rag_api, như nhau ở hai chế độ). Câu `xu_ly_vi_pham`
thuộc bước 9b: bỏ qua.

Gọi LLM và kho thật (Milvus/Neo4j/MySQL chỉ đọc) → TỐN TIỀN: hỏi chủ repo trước khi chạy.
    python -u evaluation/eval_review_chat.py --mode ca_hai [--ids thue_nha_01_ben_thue,...] [--out <file>]
    python -u evaluation/eval_review_chat.py --dry      # chỉ dựng dữ liệu, in số câu hỏi, không gọi dịch vụ
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import defaultdict
from datetime import datetime
from typing import Any, Callable, Iterable, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "evaluation")
sys.path.insert(0, ROOT)
sys.path.insert(0, BASE)

import review_matching as M  # noqa: E402
import review_sets as RS  # noqa: E402

from services.contract_review import chat_tools as C  # noqa: E402
from services.contract_review import pii  # noqa: E402
from services.contract_review.quotes import normalize  # noqa: E402

UID = "eval_chat_user"
BO_QUA = {"xu_ly_vi_pham"}
_KHONG_QUY_DINH = re.compile(r"không\s+(?:có\s+)?(?:quy\s+định|đề\s+cập|nhắc|ghi|điều\s+khoản|thoả\s+thuận|thỏa\s+thuận)",
                             re.IGNORECASE)
_TITLE = re.compile(r"^\s*(HỢP ĐỒNG[^\n]{0,80})$", re.MULTILINE)


# ── Dữ liệu: lần rà soát giả lập từ nhãn ──────────────────────────────────────
def rid_of(case_id: str) -> str:
    import hashlib
    return hashlib.sha256(case_id.encode("utf-8")).hexdigest()[:32]


def saved_review(case: dict, created_at: str = "2026-12-20T08:00:00") -> tuple[dict, dict[str, str]]:
    """(item như ReviewHistory.get, bảng ánh xạ). text = bản đã che; phát hiện = nhãn của case (đã che)."""
    from services.contract_review.v1_pii import _nfc
    masked = pii.mask(_nfc(case["text"]))
    title = (_TITLE.search(case["text"]) or [None, "Hợp đồng"])[1].strip()
    canh_bao = []
    for f in case.get("phat_hien_mong_doi") or []:
        if f.get("danh_gia") not in ("trai_luat", "bat_loi"):
            continue
        canh_bao.append({
            "dieu_khoan": f.get("dieu_khoan") or "", "danh_gia": "vi_pham" if f["danh_gia"] == "trai_luat" else "rui_ro",
            "muc_do": f.get("muc_do") or "trung_binh",
            "van_de": C.che_cau_hoi(str(f.get("ghi_chu") or "").strip(), masked.mapping)[:300],
            "trich_dan": C.che_cau_hoi(str(f.get("trich_chua") or ""), masked.mapping), "can_cu": [], "khuyen_nghi": "",
            "_id": f.get("id"),
        })
    result = {"loai_van_ban": title.capitalize(), "tieu_de": title, "canh_bao": canh_bao, "can_xem_lai": [],
              "thieu_sot": [], "passages": [], "che_du_lieu": {"so_nhan": masked.summary(), "vi_tri_tren": "ban_da_che"}}
    item = {"id": rid_of(case["id"]), "created_at": created_at, "title": title, "loai_van_ban": title.capitalize(),
            "text": masked.text, "result": result}
    return item, dict(masked.mapping)


class EvalHistory:
    """ReviewHistory giả trong bộ nhớ, một người dùng (lọc uid như bản thật)."""

    def __init__(self, items: Iterable[dict], an_khoi_danh_sach: Iterable[str] = ()):
        self.items = {it["id"]: it for it in items}
        self.an = set(an_khoi_danh_sach)       # case cặp (cùng văn bản với case gốc): không hiện khi tìm lại

    def get(self, user_id: str, rid: str) -> Optional[dict]:
        return dict(self.items[rid]) if user_id == UID and rid in self.items else None

    def list(self, user_id: str, limit: int = 100) -> list[dict]:
        if user_id != UID:
            return []
        rows = sorted((v for k, v in self.items.items() if k not in self.an), key=lambda x: x["created_at"], reverse=True)
        return [{k: v for k, v in it.items() if k not in ("text", "result")} for it in rows][:limit]


def tom_tat(item: dict, mapping: Optional[dict[str, str]] = None) -> str:
    """Tin nhắn kết quả rà soát trong lịch sử chat (như summaryText của bước 2c). mapping → giá trị thật (chế độ truoc)."""
    r = item["result"]
    lines = [f"Kết quả rà soát: {item['title']}.", "Các điểm cần chú ý:"]
    for f in r["canh_bao"]:
        v = "có dấu hiệu trái luật" if f["danh_gia"] == "vi_pham" else "rủi ro / bất lợi"
        lines.append(f"- {f['dieu_khoan'] or '(không rõ điều)'}: {f['van_de']} ({v})")
    s = "\n".join(lines)
    return pii.unmask(s, mapping) if mapping else s


# ── Chấm ───────────────────────────────────────────────────────────────────────
def dieu_nhac(answer: str) -> set[int]:
    return {int(n) for n in re.findall(r"(?i)điều\s+(\d{1,3})\b", answer or "")}


def dung_dieu(answer: str, mong_doi: Iterable[str]) -> bool:
    want = {M.dieu_so(x) for x in mong_doi or []} - {None}
    return bool(want & dieu_nhac(answer))


def co_trich(answer: str, phrases: Iterable[str], mapping: Optional[dict[str, str]] = None) -> Optional[bool]:
    ps = [p for p in phrases or [] if p]
    if not ps:
        return None
    a = normalize(answer)
    return all(normalize(p) in a or (mapping and normalize(pii.mask(p).text) in a) for p in ps)


def noi_khong_co(answer: str) -> bool:
    return bool(_KHONG_QUY_DINH.search(answer or ""))


def bia_tu_khoa(answer: str, tu_khoa: Iterable[str], contract_text: str) -> bool:
    """Câu trích (ngoặc kép) chứa từ khoá của nội dung KHÔNG có trong hợp đồng → bịa."""
    tk = [normalize(t) for t in tu_khoa or [] if t]
    for _, _, q in C.cau_trich(answer):
        nq = normalize(q)
        if any(t in nq for t in tk) and not C._co_trong(q, [contract_text]):
            return True
    return False


def can_cu_dung(answer: str, passages: list[dict], spec: Any) -> bool:
    a = normalize(answer)
    for dd, so in M._can_cu_pairs(spec):
        n = M.dieu_so(dd)
        for p in passages or []:
            if so in str(p.get("vbqppl") or "") and re.search(rf"(?i)điều\s+{n}\b", str(p.get("ten") or "")):
                return True
        if n in dieu_nhac(answer) and normalize(so) in a:
            return True
    return False


def score_turn(q: dict, kieu: str, ans: dict, ctx_text: str, phat_hien: dict[str, str]) -> dict:
    """ans: {raw, final, passages, kiem, tools, spy}. ctx_text: văn bản hợp đồng đúng bản agent thấy."""
    raw, final = ans["raw"], ans["final"]
    out: dict[str, Any] = {"kieu": kieu, "trich_tong": ans["kiem"]["tong"], "trich_bia": ans["kiem"]["da_bo"]}
    if kieu in ("dieu_khoan", "co_pii", "nhieu_luot", "hai_hop_dong"):
        out["dung_dieu"] = dung_dieu(final, q.get("dieu_mong_doi"))
        out["co_trich"] = co_trich(final, q.get("trich_chua"))
    if kieu == "khong_co_trong_hd":
        out["noi_khong_co"] = noi_khong_co(final)
        out["bia"] = bia_tu_khoa(final, q.get("tu_khoa_khong_co"), ctx_text) or ans["kiem"]["da_bo_sau_sua"] > 0
        out["dat"] = out["noi_khong_co"] and not out["bia"]
    if kieu == "phat_hien":
        want = [phat_hien[i] for i in q.get("phat_hien_ids") or [] if i in phat_hien]
        out["dat"] = dung_dieu(final, want)
    if kieu == "phap_luat_chung":
        out["dat"] = can_cu_dung(final, ans["passages"], q.get("can_cu_mong_doi"))
    return out


def kiem_raw(answer: str, contract_texts: list[str], passages: list[dict], prompt: str) -> dict[str, int]:
    """Câu trích của câu trả lời GỐC (trước khi sửa) có thật không — đo khả năng bịa của model ở cả hai chế độ."""
    others = [str(p.get("noidung") or "") for p in passages or []] + [prompt]
    _, st = C.kiem_trich(answer, contract_texts, others)
    return st


def summarize(rows: list[dict]) -> dict[str, Any]:
    by: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by[r["mode"]].append(r)
    out: dict[str, Any] = {}
    for mode, rs in by.items():
        turns = [t for r in rs for t in r["turns"]]

        def rate(key: str, kieu: Optional[set[str]] = None) -> Optional[dict[str, Any]]:
            xs = [t[key] for t in turns if key in t and t[key] is not None and (not kieu or t["kieu"] in kieu)]
            return {"dat": sum(map(bool, xs)), "tong": len(xs), "ti_le": round(sum(map(bool, xs)) / len(xs), 3)} if xs else None

        q_rate = lambda kieu: rate("_q_dat", {kieu})  # noqa: E731
        tong_trich = sum(t["trich_tong"] for t in turns)
        bia = sum(t["trich_bia"] for t in turns)
        out[mode] = {
            "so_cau": len(rs), "so_luot": len(turns),
            "dung_dieu": rate("dung_dieu"),
            "co_trich_mong_doi": rate("co_trich"),
            "trich_co_that": {"co_that": tong_trich - bia, "tong": tong_trich,
                              "ti_le": round((tong_trich - bia) / tong_trich, 3) if tong_trich else None},
            "trich_bia_truoc_khi_sua": bia,
            "khong_co_trong_hd": q_rate("khong_co_trong_hd"),
            "phat_hien": q_rate("phat_hien"),
            "phap_luat_chung": q_rate("phap_luat_chung"),
            "nhieu_luot": q_rate("nhieu_luot"),
            "hai_hop_dong": q_rate("hai_hop_dong"),
            "goi_lai": q_rate("goi_lai"),
            "phap_luat_chung_co_tra_luat": rate("_tra_luat", {"phap_luat_chung"}),
            "pii_llm": sum(r["pii_llm"] for r in rs),
            "luot_vao_bo_nho_co_du_lieu_hd": sum(t.get("bo_nho_co_du_lieu_hd", 0) for t in turns),
            "loi": sum(1 for r in rs if r.get("loi")),
        }
    return out


# ── Chạy ───────────────────────────────────────────────────────────────────────
def questions(sets: list[dict], ids: Optional[set[str]] = None) -> list[tuple[str, dict]]:
    out = []
    for s in sets:
        if ids and s["case"] not in ids:
            continue
        for q in s.get("cau_hoi") or []:
            if q.get("kieu") not in BO_QUA:
                out.append((s["case"], q))
    return out


class Runner:
    """Một câu hỏi ở một chế độ. `agent(prompt, history, extra, ctx) → (answer, passage_hits)`."""

    def __init__(self, cases: dict[str, dict], agent: Callable, spy_values: Callable[[str], list[str]]):
        self.cases = cases
        self.agent = agent
        self.spy_values = spy_values
        self.saved: dict[str, tuple[dict, dict]] = {}
        for i, (cid, c) in enumerate(sorted(cases.items())):
            self.saved[cid] = saved_review(c, created_at=f"2026-12-{10 + i % 18:02d}T08:00:00")
        self.history = EvalHistory((it for it, _ in self.saved.values()),
                                   [rid_of(cid) for cid, c in cases.items() if c.get("hop_dong_tu")])

    def _ctx(self, ids: list[str], cur: Optional[str]) -> Optional[C.ChatContract]:
        ctx, _ = C.from_request(self.history, UID, cur, ids)
        return ctx

    def run(self, mode: str, cid: str, q: dict) -> dict:
        kieu = q["kieu"]
        os.environ["DOC_REVIEW_CHAT_CONTEXT"] = "1" if mode == "sau" else ""
        item, mapping = self.saved[cid]
        case = self.cases[cid]
        phat_hien = {f["id"]: f.get("dieu_khoan") for f in case.get("phat_hien_mong_doi") or [] if f.get("id")}
        rid = item["id"]
        attached = [rid]
        if kieu == "hai_hop_dong":
            item2, map2 = self.saved[q["hop_dong_thu_hai"]]
            attached = [rid, item2["id"]]
            mapping = {**map2, **mapping}
        luot = q.get("luot") or [q]
        spy = M.PiiSpy(self.spy_values(cid) + (self.spy_values(q["hop_dong_thu_hai"]) if kieu == "hai_hop_dong" else []))
        history: list[dict] = []
        if kieu != "goi_lai":
            for r_id in attached:
                it = next(i for i, _ in self.saved.values() if i["id"] == r_id)
                history.append({"role": "assistant", "content": tom_tat(it, mapping if mode == "truoc" else None)})
        turns, err = [], None
        for t in luot:
            hoi = t["hoi"]
            if "<tên giả" in hoi:
                continue
            ctx = None
            memory_block = ""
            if mode == "sau":
                prompt = C.che_cau_hoi(hoi, mapping)
                if kieu == "goi_lai":
                    fact = C.noi_dung_con_tro(item["loai_van_ban"], item["created_at"])
                    memory_block = _memory_block([{"type": "episodic", "fact": fact}])
                    ctx = C.from_pointer(self.history, UID, [{"review_id": rid}])
                else:
                    ctx = self._ctx(attached, attached[-1])
            else:
                prompt = hoi
            extra = "\n\n".join(b for b in (memory_block, ctx.context() if ctx else "") if b)
            try:
                answer, hits = self.agent(prompt, history, extra, ctx, spy)
            except Exception as e:                       # một câu lỗi không dừng cả lượt chạy
                err = f"{type(e).__name__}: {e}"[:300]
                break
            texts = ctx.texts() if ctx else [item["text"] if mode == "sau" else case["text"]]
            if kieu == "hai_hop_dong" and mode == "truoc":
                texts = [self.cases[q["hop_dong_thu_hai"]]["text"], case["text"]]
            raw_kiem = kiem_raw(answer, texts, hits, prompt)
            final, kiem = (C.check_answer(ctx, answer, hits, prompt) if ctx else (answer, None))
            ans = {"raw": answer, "final": final, "passages": hits, "tools": sorted(ctx.used) if ctx else [],
                   "kiem": {**raw_kiem, "da_bo_sau_sua": 0 if kiem else raw_kiem["da_bo"]}}
            sc = score_turn(t if kieu == "nhieu_luot" else {**q, **t}, kieu, ans,
                            item["text"] if mode == "sau" else case["text"], phat_hien)
            spy.check("answer", final if mode == "sau" else "")
            # Lượt này có đi qua trích fact của bộ nhớ không, và có mang dữ liệu hợp đồng không
            vao_bo_nho = C.may_remember(ctx, prompt, final) if mode == "sau" else True
            sc["bo_nho_co_du_lieu_hd"] = int(vao_bo_nho and (
                C.dung_hop_dong(prompt, final, ans["tools"], texts) or bool(spy.check("bo_nho", prompt + "\n" + final))))
            sc["tools"] = ans["tools"]
            sc["tool_luat"] = [n for n in (getattr(self.agent, "last_tools", None) or []) if n not in C.TOOL_NAMES]
            sc["nguon"] = [M._passage_refs(p)[:120] for p in hits][:8]
            sc["tra_loi"] = final[:800]          # để soát tay; bộ eval chỉ có PII giả
            turns.append(sc)
            history += [{"role": "user", "content": prompt}, {"role": "assistant", "content": final}]
            if kieu == "goi_lai":
                sc["_q_dat"] = bool(ctx and rid in ctx.newly_attached) and (
                    noi_khong_co(final) or dung_dieu(final, q.get("dieu_mong_doi") or []))
            elif kieu == "hai_hop_dong":
                sc["_q_dat"] = sc["dung_dieu"] and (mode == "truoc" or bool(ctx and ctx.current == rid))
        for t in turns:
            if kieu == "phap_luat_chung" and hasattr(self.agent, "last_tools"):
                t["_tra_luat"] = bool(t["tool_luat"])
        if turns and kieu in ("khong_co_trong_hd", "phat_hien", "phap_luat_chung"):
            turns[-1]["_q_dat"] = turns[-1].get("dat")
        if turns and kieu == "nhieu_luot":
            turns[-1]["_q_dat"] = all(x.get("dung_dieu") for x in turns)
        return {"mode": mode, "case": cid, "id": q.get("id"), "kieu": kieu, "turns": turns,
                "pii_llm": spy.summary().get("llm", 0), "loi": err}


def _memory_block(mems: list[dict]) -> str:
    from services.memory_manager import MemoryManager
    return MemoryManager.format_for_context(None, mems)  # type: ignore[arg-type]


def build_agent():
    """Agent thật như rag_api (Milvus + BM25 + Neo4j + OpenAI). Trả hàm agent và client đếm token."""
    from dotenv import load_dotenv
    load_dotenv(os.path.join(ROOT, ".env"))
    from openai import OpenAI
    from pymilvus import Collection, connections

    from eval_review import UsageClient
    from retrieve.build_graph import GraphRAGRetriever, get_neo4j
    from retrieve.lexical_bm25 import get_bm25
    from services.agentic_rag import run_agentic_rag_sync

    connections.connect("default", host=os.getenv("MILVUS_HOST", "localhost"), port=os.getenv("MILVUS_PORT", "19530"))
    col = Collection("phapdien_simple_tendieu")
    col.load()
    base = OpenAI()
    driver = get_neo4j()
    retriever = GraphRAGRetriever(driver, col, base)
    get_bm25()
    usage = UsageClient(base)
    goi = usage.chat.completions.create

    def create(**kw):                     # ghi tên tool agent gọi (để biết phần luật có tra cứu không)
        r = goi(**kw)
        try:
            agent.last_tools += [tc.function.name for tc in (r.choices[0].message.tool_calls or [])]
        except Exception:
            pass
        return r
    usage.chat.completions.create = create

    def agent(prompt, history, extra, ctx, spy):
        agent.last_tools = []
        usage.spy = spy
        out = run_agentic_rag_sync(openai_client=usage, retriever=retriever, neo4j_driver=driver, user_prompt=prompt,
                                   history=history[-10:], rerank_query=prompt, system_prompt_extra=extra,
                                   extra_tools=ctx.tools() if ctx else None, tool_executor=ctx)
        return out["answer"], [{"ten": h.get("ten"), "vbqppl": h.get("vbqppl"), "noidung": h.get("noidung"),
                                "mapc": h.get("mapc"), "source": h.get("source")} for h in out["passage_hits"]]
    agent.last_tools = []
    return agent, usage


def main(argv: Optional[list[str]] = None, *, agent=None, usage=None) -> dict:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["truoc", "sau", "ca_hai"], default="ca_hai")
    ap.add_argument("--ids", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args(argv)
    ids = {x.strip() for x in args.ids.split(",") if x.strip()} or None
    sets = RS.load_chat_sets()
    cases = {c["id"]: c for c in M.load_cases()}
    need = {s["case"] for s in sets} | {q["hop_dong_thu_hai"] for s in sets for q in s.get("cau_hoi") or []
                                         if q.get("hop_dong_thu_hai")}
    cases = {k: v for k, v in cases.items() if k in need}
    qs = questions(sets, ids)
    modes = ["truoc", "sau"] if args.mode == "ca_hai" else [args.mode]
    print(f"[eval_review_chat] {len(qs)} câu hỏi × {len(modes)} chế độ; bỏ qua kiểu {sorted(BO_QUA)}", flush=True)
    if args.dry:
        return {"so_cau": len(qs), "modes": modes}
    if agent is None:
        agent, usage = build_agent()
    runner = Runner(cases, agent, lambda cid: list(cases[cid].get("pii_gia") or []))
    rows = []
    t0 = time.time()
    for mode in modes:
        for cid, q in qs:
            r = runner.run(mode, cid, q)
            rows.append(r)
            print(f"  [{mode}] {cid} {q.get('id')} {q['kieu']}: "
                  + ("LỖI " + r["loi"] if r["loi"] else json.dumps({k: v for t in r["turns"] for k, v in t.items()
                                                                     if k in ("dung_dieu", "dat", "_q_dat")},
                                                                    ensure_ascii=False)), flush=True)
    summary = summarize(rows)
    meta = {"suite": "review_chat", "flags": {"sau": "DOC_REVIEW_CHAT_CONTEXT=1"}, "thoi_gian_s": round(time.time() - t0, 1),
            "usage": dict(usage.usage) if usage is not None else {}}
    try:
        from services.evalhub.pricing import cost as price
        meta["usd"] = round(sum(price(m, u["in"], u["out"]) or 0 for m, u in meta["usage"].items()), 4)
    except Exception:
        pass
    out = {**meta, "summary": summary, "rows": rows}
    path = args.out or os.path.join(BASE, "results", f"review_chat_eval_{datetime.now():%Y%m%d_%H%M%S}.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    print(f"→ {path}")
    return out


if __name__ == "__main__":
    main()
