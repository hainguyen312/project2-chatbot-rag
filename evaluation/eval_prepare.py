"""
Eval bước "chuẩn bị" của rà soát v2 (bước 4, 05-eval.md mục "Phân loại đúng"): loại HĐ, các bên, ngày ký.

Đo trên văn bản GỐC và văn bản ĐÃ CHE (chênh lệch = cái giá của việc che), hai nhánh:
- `code`: luồng thật (code đọc tiêu đề/dòng các bên/ngày; LLM chỉ khi code thiếu);
- `llm`: ép gọi LLM trên mọi case (đo nhánh dự phòng, vì bộ case trình bày rất chuẩn).
Chỉ số: loại đúng (case khac → khac), tên loại khớp (case khac), bên người dùng của nhãn có trong các bên nhận ra,
ngày ký đúng, PII giả lọt vào payload LLM (chỉ tính lượt chạy trên bản đã che).

    python evaluation/eval_prepare.py --model gpt-4o-mini [--out evaluation/results/prepare_eval_<...>.json]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "evaluation"))

import review_matching as M  # noqa: E402


def _spy_client(client, spy):
    from eval_review import UsageClient
    return UsageClient(client, spy)


def run(cases, client, *, masked: bool, force_llm: bool):
    from services.contract_review import fields as F
    from services.contract_review import pii
    rows = []
    for c in cases:
        text = unicodedata.normalize("NFC", c["text"])
        spy = M.PiiSpy(c.get("pii_gia") or [])
        uc = _spy_client(client, spy)
        t = pii.mask(text).text if masked else text
        err = None
        try:
            f = F.extract(uc, t, force_llm=force_llm)
        except Exception as e:            # lỗi JSON của mô hình… → một lượt lỗi
            f, err = None, f"{type(e).__name__}: {e}"[:200]
        row = {"id": c["id"], "loai_nhan": c["loai_hop_dong"], "error": err,
               "usage": {m: dict(v) for m, v in uc.usage.items()}}
        if f:
            lhd = f["loai_hop_dong"]
            row.update({
                "loai": lhd["ma"], "nguon": lhd["nguon"], "goi_llm": f["goi_llm"],
                "loai_dung": lhd["ma"] == c["loai_hop_dong"],
                "ben": [b["ma"] for b in f["cac_ben"]],
                "ben_dung": c.get("ben_nguoi_dung") in [b["ma"] for b in f["cac_ben"]],
                "ngay_ky": (f.get("ngay_ky") or {}).get("gia_tri"),
                "ngay_dung": (f.get("ngay_ky") or {}).get("gia_tri") == str(c.get("ngay_ky")),
            })
            if c["loai_hop_dong"] == M.KHAC:
                row["ten_loai"] = lhd["ten"]
                row["ten_loai_khop"] = M.ten_loai_khop({"loai_hop_dong": lhd}, c.get("ten_loai"))
        if masked:
            row["pii"] = spy.summary()
        rows.append(row)
    return rows


def summarize(rows):
    ok = [r for r in rows if not r["error"]]
    rate = lambda xs: round(sum(1 for x in xs if x) / len(xs), 3) if xs else None  # noqa: E731
    khac = [r for r in ok if r["loai_nhan"] == M.KHAC]
    calls = sum(v.get("calls", 0) for r in rows for v in r["usage"].values())
    return {
        "cases": len(rows), "errors": len(rows) - len(ok),
        "loai_dung": rate([r["loai_dung"] for r in ok]),
        "loai_dung_rieng": rate([r["loai_dung"] for r in ok if r["loai_nhan"] != M.KHAC]),
        "khac_dung": rate([r["loai_dung"] for r in khac]),
        "ten_loai_khop": rate([r.get("ten_loai_khop") for r in khac]),
        "ben_dung": rate([r["ben_dung"] for r in ok]),
        "ngay_dung": rate([r["ngay_dung"] for r in ok]),
        "goi_llm": sum(1 for r in ok if r["goi_llm"]),
        "llm_calls": calls,
        "pii_llm": sum((r.get("pii") or {}).get("llm", 0) for r in rows),
        "sai": [{k: r.get(k) for k in ("id", "loai_nhan", "loai", "ben", "ngay_ky", "error")} for r in rows
                if r["error"] or not (r["loai_dung"] and r["ben_dung"] and r["ngay_dung"])],
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=os.getenv("DOC_REVIEW_MODEL") or "gpt-4o-mini")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    os.environ["DOC_REVIEW_MODEL"] = args.model
    from openai import OpenAI

    import services.doc_review as dr
    dr.REVIEW_MODEL = args.model
    client = OpenAI()
    cases = [c for c in M.load_cases() if not c.get("hop_dong_tu")]     # case cặp dùng lại văn bản: bỏ trùng
    t0 = time.time()
    out = {"meta": {"model": args.model, "cases": len(cases), "time": time.strftime("%Y-%m-%d %H:%M:%S")},
           "runs": {}}
    for nhanh, force in (("code", False), ("llm", True)):
        for ban, masked in (("goc", False), ("da_che", True)):
            rows = run(cases, client, masked=masked, force_llm=force)
            out["runs"][f"{nhanh}_{ban}"] = {"summary": summarize(rows), "rows": rows}
            s = out["runs"][f"{nhanh}_{ban}"]["summary"]
            print(f"{nhanh:4} {ban:6} loại {s['loai_dung']} (riêng {s['loai_dung_rieng']}, khac {s['khac_dung']}, "
                  f"tên {s['ten_loai_khop']}) | bên {s['ben_dung']} | ngày {s['ngay_dung']} | "
                  f"LLM {s['llm_calls']} lượt | PII {s['pii_llm']} | lỗi {s['errors']}")
    out["meta"]["latency_s"] = round(time.time() - t0, 1)
    path = args.out or str(ROOT / "evaluation" / "results" /
                           f"prepare_eval_{args.model}_{time.strftime('%Y%m%d_%H%M%S')}.json")
    Path(path).write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print("✓ Lưu:", path)
    return out


if __name__ == "__main__":
    main()
