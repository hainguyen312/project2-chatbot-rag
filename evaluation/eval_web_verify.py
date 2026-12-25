"""
Tỉ lệ câu bị buộc tìm web (services/agentic_rag.web_verify_reason) trước và sau khi xét tên văn bản. KHÔNG gọi mô hình, không cần CSDL.

Kết quả Pháp Điển lấy bằng BM25 trên bản HTML trong repo (10 điều mỗi câu), đề mục suy từ mã điều và demuc.json. Khác production: không có vector, đồ
thị, câu viết lại, và không biết điểm thật nên coi luật "điểm thấp" không bao giờ kích hoạt → số "trước" thấp hơn thật, mức tăng là cận trên cho cùng
kết quả tra. `co_neu_ten` là cận trên tuyệt đối: mọi câu có nêu văn bản đều bị buộc.
Không đọc tập holdout nào.
    python evaluation/eval_web_verify.py --cache <thư mục ngoài repo>
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "evaluation")]


def bo_cau() -> dict[str, list[str]]:
    j = lambda f: json.loads((ROOT / "evaluation" / f).read_text(encoding="utf-8"))  # noqa: E731
    y = lambda f: next(v for v in [yaml.safe_load((ROOT / "evaluation" / f).read_text(encoding="utf-8"))] for v in ([v] if isinstance(v, list) else v.values()) if isinstance(v, list))  # noqa: E731
    dev = [c for f in ("drafting_intent/cau_thu.yaml", "drafting_intent/cau_moi.yaml") for c in y(f) if c.get("tap") != "holdout" and c.get("nhanh") == "hoi_dap"]
    kho = [c for f in ("escalate/cau_thu.yaml", "escalate/cau_moi.yaml") for c in y(f) if c.get("tap") != "holdout" and str(c.get("nhan")).startswith("luat")]
    return {"tool_call_cases": [c["query"] for c in j("tool_call_cases.json") if c["category"] != "tro_chuyen"],
            "data + data_v2 + gold": list(dict.fromkeys(c["query"] for f in ("data.json", "data_v2.json", "data_v3.json", "gold_candidates.json") for c in j(f))),
            "exception_cases": [c["cau_hoi"] for c in j("exception_cases.json") if c.get("cau_hoi")],
            "synthetic_queries": [c["query"] for c in j("synthetic_queries.json")],
            "drafting_intent hoi_dap (dev)": [c["cau"] for c in dev],
            "escalate luat": [c["cau"] for c in kho]}


def kho_luat(cache: Path):
    from eval_drafting_review import KhoHtml
    kho = KhoHtml(cache, None)
    d = json.loads((ROOT / "law-crawler/phap-dien/demuc.json").read_text(encoding="utf-8"))
    cd = {str(x["Value"]): str(x["STT"]) for x in json.loads((ROOT / "law-crawler/phap-dien/chude.json").read_text(encoding="utf-8"))}
    ten = {(cd[x["ChuDe"]], str(x["STT"])): x["Text"] for x in d}

    def tra(cau: str, k: int = 10) -> list[dict]:
        toks = kho.tok(cau)
        if not toks:
            return []
        ids, _ = kho.bm.retrieve([toks], k=40, show_progress=False)
        ra = []
        for m in list(dict.fromkeys(kho.ma[int(i)] for i in ids[0]))[:k]:
            x, ma = kho.dieu[m], re.match(r"Điều (\d+)\.(\d+)\.", kho.dieu[m]["ten"])
            ra.append({**x, "source": "phapdien", "score": 0.9, "tendemuc": ten.get(ma.groups(), "") if ma else ""})
        return ra
    tra.kho, tra.ten = kho, ten
    return tra


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--cache", required=True)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    from services import agentic_rag as A, ten_van_ban as T
    tra, ra, them = kho_luat(Path(a.cache)), {}, []
    for bo, ds in bo_cau().items():
        n = {"cau": len(ds), "truoc": 0, "sau": 0, "co_neu_ten": 0}
        for c in ds:
            h = tra(c)
            t, s = bool(A.web_verify_reason(c, h, {"vector_search"})), bool(A.web_verify_reason(c, h, {"vector_search"}, named_in=(c,)))
            n["truoc"] += t
            n["sau"] += s
            n["co_neu_ten"] += t or bool(T.tim(c))
            if s and not t:
                them.append({"bo": bo, "cau": c, "ten": [" ".join(v.ten) or f"{v.loai} {v.so}/{v.nam}" for v in T.tim(c)], "de_muc": sorted({x["tendemuc"] for x in h})})
        ra[bo] = n
    ra["TỔNG"] = {k: sum(x[k] for x in ra.values()) for k in ("cau", "truoc", "sau", "co_neu_ten")}
    for bo, n in ra.items():
        p = lambda k: 100 * n[k] / max(1, n["cau"])  # noqa: E731
        print(f"{bo:32} {n['cau']:4} câu | trước {p('truoc'):5.1f}% | sau {p('sau'):5.1f}% | tăng {p('sau') - p('truoc'):4.1f} điểm | cận trên tuyệt đối {p('co_neu_ten'):5.1f}%")
    for x in them:
        print("  +", x["cau"][:150], "→", x["ten"], x["de_muc"][:4])
    # Luật có trong Pháp Điển: hỏi thẳng tên thì bị buộc oan bao nhiêu (câu dựng từ mẫu, không phải câu người thật)
    muc = sorted({(x["ten"].split(".")[0][5:], x["ten"].split(".")[1], tra.ten.get(tuple(re.match(r"Điều (\d+)\.(\d+)\.", x["ten"]).groups()), ""))
                  for x in tra.kho.dieu.values() if re.match(r"Điều \d+\.\d+\.LQ\.", x["ten"])})
    oan = [t for _, _, t in muc if t and A.web_verify_reason("", tra(f"Luật {t} quy định thế nào"), {"vector_search"}, named_in=(f"Luật {t} quy định thế nào",))]
    print(f"Hỏi thẳng tên {len(muc)} luật có trong Pháp Điển: bị buộc {len(oan)}", oan)
    ra["hoi_ten_luat_co_trong_phap_dien"] = {"cau": len(muc), "sau": len(oan), "ten": oan}
    if a.out:
        Path(a.out).write_text(json.dumps({"model": None, "ghi_chu": "không gọi mô hình; BM25 trên HTML trong repo", "ket_qua": ra, "cau_bi_buoc_them": them},
                                          ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
