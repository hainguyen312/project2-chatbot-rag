"""
Vòng khép kín soạn → rà soát (docs/specs/drafting-v1/05-eval.md): đưa các biến thể của mẫu qua đúng bộ rà soát v2 với LLM thật.
Mục tiêu: 0 phát hiện "trái luật". Có phát hiện thì in nguyên văn, KHÔNG sửa bộ rà soát để cho qua.

Đầu vào `evaluation/drafting_review/<loai>.json` do frontend/tests/draft-review-variants.test.ts dựng (dữ liệu giả).

Tra luật, `--kho`:
    that   Milvus + BM25 + Neo4j như production (eval_review.build_services)
    html   không cần CSDL: BM25 trên bản HTML Pháp Điển trong repo, xếp lại bằng embedding (RRF). GẦN GIỐNG production, không giống hẳn:
           không có tầng đồ thị (dẫn chiếu, ngoại lệ, bản sửa đổi).

GỌI API THẬT, tốn tiền. Dừng khi chạm --max-usd.
    python evaluation/eval_drafting_review.py --kho html --repeat 3 --max-usd 0.45 --cache <thư mục ngoài repo>
"""
from __future__ import annotations

import argparse
import html
import json
import os
import pickle
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import eval_review as E

ROOT = Path(E.ROOT)
EMB, USD_EMB, USD_WEB = "text-embedding-3-small", 0.02 / 1e6, 0.008       # đô la một token; đô la một lượt Tavily basic
_DIEU = re.compile(r"<p class='pDieu'><a name='(\d+)'></a>(.*?)</p>(.*?)(?=<p class='p(?:Dieu|Chuong)'|\Z)", re.S)
_chu = lambda s: "\n".join(x.strip() for x in html.unescape(re.sub(r"<[^>]+>", "\n", s)).split("\n") if x.strip())  # noqa: E731


def doc_file(p: Path) -> list[dict]:
    s = p.read_text(encoding="utf-8", errors="replace")
    ten_demuc = _chu((re.search(r"<h3>(.*?)</h3>", s, re.S) or re.search(r"<title>(.*?)</title>", s, re.S) or [None, ""])[1])
    ra = []
    for ma, ten, than in _DIEU.findall(s):
        gc = re.search(r"<p class='pGhiChu'>(.*?)</p>", than, re.S)
        nd = re.search(r"<p class='pNoiDung'>(.*?)(?=<p class='pChiDan'>|\Z)", than, re.S)
        ra.append({"mapc": ma, "ten": _chu(ten).replace("\n", " "), "vbqppl": _chu(gc[1]).replace("\n", " ") if gc else "",
                   "noidung": _chu(nd[1]) if nd else "", "tendemuc": ten_demuc})
    return ra


class KhoHtml:
    def __init__(self, cache: Path, client):
        import bm25s
        from retrieve.lexical_bm25 import article_docs, tokenize
        self.client, self.tok, self.emb, self.emb_tokens, self.khoa = client, tokenize, {}, 0, threading.Lock()
        f = cache / "kho_html.pkl"
        if f.exists():
            self.dieu, self.ma, self.bm = pickle.loads(f.read_bytes())       # file do chính script này ghi
        else:
            files = sorted((ROOT / "law-crawler/phap-dien/demuc").glob("*.html"))
            with ThreadPoolExecutor(8) as ex:
                self.dieu = {d["mapc"]: d for ds in ex.map(doc_file, files) for d in ds}
            self.ma, corpus = [], []
            for d in self.dieu.values():
                for t in article_docs(d["ten"], d["noidung"]):
                    self.ma.append(d["mapc"]); corpus.append(tokenize(t))
            self.bm = bm25s.BM25(k1=1.2, b=0.75)
            self.bm.index(corpus, show_progress=False)
            cache.mkdir(parents=True, exist_ok=True)
            f.write_bytes(pickle.dumps((self.dieu, self.ma, self.bm)))
        print(f"[Kho] {len(self.dieu)} điều từ HTML Pháp Điển trong repo")

    def _nhung(self, xs: dict[str, str]):
        thieu = {k: v for k, v in xs.items() if k not in self.emb}
        if thieu:
            r = self.client.embeddings.create(model=EMB, input=[v[:3000] or " " for v in thieu.values()])
            with self.khoa:
                self.emb_tokens += r.usage.total_tokens
                self.emb.update({k: d.embedding for k, d in zip(thieu, r.data)})
        return [self.emb[k] for k in xs]

    def search(self, query, top_k=None):
        import numpy as np
        from services import doc_review
        from services.agentic_rag import row_to_full_hit
        toks = self.tok(query)
        if not toks:
            return []
        ids, _ = self.bm.retrieve([toks], k=80, show_progress=False)
        ung = list(dict.fromkeys(self.ma[int(i)] for i in ids[0]))[:40]
        q, *ds = self._nhung({f"q:{query}": query, **{m: f"{self.dieu[m]['ten']}\n{self.dieu[m]['noidung']}" for m in ung}})
        gan = [ung[i] for i in np.argsort(-(np.array(ds) @ np.array(q)))]
        diem = {m: 1 / (60 + ung.index(m)) + 1 / (60 + gan.index(m)) for m in ung}
        chon = sorted(ung, key=lambda m: -diem[m])[: top_k or doc_review.ARTICLES_PER_RISK]
        return [row_to_full_hit(self.dieu[m], score=round(diem[m] * 30, 4)) for m in chon]


def phat_hien(result: dict) -> dict[str, list[dict]]:
    """Mọi cảnh báo theo tầng (vi_pham là "trái luật"), nguyên văn (dữ liệu giả), kèm tên căn cứ."""
    ps, ra = result.get("passages") or [], {"vi_pham": []}
    for f in result.get("canh_bao") or []:
        ten = [(ps[c["p"]].get("vbqppl") or ps[c["p"]].get("ten")) for c in f.get("can_cu") or [] if isinstance(c.get("p"), int) and c["p"] < len(ps)]
        ra.setdefault(f.get("danh_gia") or "khac", []).append({**f, "ten_can_cu": ten})
    ra["can_xem_lai"] = result.get("can_xem_lai") or []
    return ra


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--loai", default="vay")
    ap.add_argument("--kho", choices=("that", "html"), required=True)
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--web", choices=("auto", "always", "off"), default="auto")
    ap.add_argument("--max-usd", type=float, default=0.45)
    ap.add_argument("--cache", required=True, help="thư mục NGOÀI repo cho chỉ mục và kết quả thô")
    ap.add_argument("--ids", default=None)
    ap.add_argument("--model", default=None, help="mặc định như máy đang chạy; production đặt OPENAI_AGENT_MODEL riêng nên phải nói rõ khi so")
    ap.add_argument("--lai", type=int, default=None, help="bản cố ý sai: thay lãi suất trong Điều 4 bằng số này, bộ rà soát PHẢI bắt được")
    ap.add_argument("--qua-han", type=int, default=None, help="bản cố ý sai: thay 150%% lãi suất vay ở Điều 5 bằng số này, bộ rà soát PHẢI báo ở đúng câu đó")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    _, env = E.flag_env(None, mac_dinh_production=True)
    os.environ.update(env, DOC_REVIEW_WEB=a.web, DOC_REVIEW_TAG_KEY=E.EVAL_TAG_KEY, USAGE_METER="0")
    if a.model:
        os.environ["DOC_REVIEW_MODEL"] = a.model
    from services import doc_review
    from services.evalhub.pricing import cost as gia
    doc_review.WEB_MODE = a.web
    cache = Path(a.cache)
    if a.kho == "that":
        client, search, web = E.build_services(a.web)
        kho = None
    else:
        from openai import OpenAI
        from services.agentic_rag import execute_agent_tool
        client = OpenAI()
        kho = KhoHtml(cache, client)
        search = kho.search
        web = None if a.web == "off" else (lambda q: execute_agent_tool("web_search", {"query": q}, retriever=None, neo4j_driver=None, rerank_query=q)[1])
    cases = json.loads((ROOT / f"evaluation/drafting_review/{a.loai}.json").read_text(encoding="utf-8"))
    from services.drafting.types import LOAI
    cases = [{**c, "chon_loai": LOAI[a.loai].khai_bao["scope"]} for c in cases]      # như giao diện: chonSan chọn sẵn loại theo `scope` của mẫu
    if a.ids:
        cases = [c for c in cases if c["id"] in a.ids.split(",")]
    if a.lai:
        cases = [{**c, "id": f"{c['id']}_lai{a.lai}", "text": re.sub(r"([Ll]ãi suất vay là )[\d,]+(%/năm)", rf"\g<1>{a.lai}\g<2>", c["text"])} for c in cases if "ãi suất vay là " in c["text"]]
    if a.qua_han:
        cases = [{**c, "id": f"{c['id']}_qh{a.qua_han}", "text": c["text"].replace("bằng 150% lãi suất vay", f"bằng {a.qua_han}% lãi suất vay")} for c in cases if "bằng 150% lãi suất vay" in c["text"]]
    rows, usd = [], 0.0
    for rep in range(a.repeat):
        for c in cases:
            if usd >= a.max_usd:
                print(f"DỪNG: đã tới {usd:.4f} USD, trần {a.max_usd}")
                break
            run = E.run_review({**c, "tinh_trang": "chua_ky"}, doc_review=doc_review, client=client, search=search, web_search=web)
            tien = [gia(m, u["in"], u["out"]) for m, u in run["usage"].items()]
            if None in tien:
                raise SystemExit(f"không có giá của model {list(run['usage'])}: dừng để không vượt trần")
            usd = usd + sum(tien) + run["calls"].get("web", 0) * USD_WEB
            r = run["result"] or {}
            if r.get("trang_thai"):                      # "chưa hỗ trợ loại này": không phải kết quả sạch
                run["error"] = f"KHÔNG RÀ SOÁT: {r['trang_thai']}"
            ph = phat_hien(r)
            rows.append({"id": c["id"], "mo_ta": c["mo_ta"], "ben": c["ben_nguoi_dung"], "rep": rep, "loi": run["error"], "loai": r.get("prepare"), "phat_hien": ph,
                         "calls": run["calls"], "usage": run["usage"], "pii_lot": run["pii"], "giay": run["latency_s"]})
            print(f"{c['id']} lần {rep + 1}: {run['error'] or {t: len(x) for t, x in ph.items()}} | lọt {run['pii']} | {run['calls']} | {run['latency_s']}s | cộng dồn {usd + (kho.emb_tokens * USD_EMB if kho else 0):.4f} USD", flush=True)
            cache.mkdir(parents=True, exist_ok=True)
            (cache / f"tho_{c['id']}_{rep}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    emb = kho.emb_tokens if kho else 0
    out = {"suite": "drafting_review", "loai": a.loai, "kho": a.kho, "web": a.web, "model": sorted({m for r in rows for m in r["usage"]}), "luc": time.strftime("%Y-%m-%d %H:%M:%S"), "usd": round(usd + emb * USD_EMB, 4), "emb_tokens": emb, "rows": rows}
    p = Path(a.out or ROOT / f"evaluation/results/drafting_review_{a.loai}_{a.kho}_{time.strftime('%Y%m%d_%H%M%S')}.json")
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8", newline="\n")
    print(f"Tổng {len(rows)} lượt, {out['usd']} USD → {p}")


if __name__ == "__main__":
    sys.exit(main())
