"""
Đo nút rà soát trên 4 mẫu mới (đặt cọc, thuê nhà, mua bán, dịch vụ): 17 bản đúng và 8 bản cố ý sai (drafting_review/co_y_sai.json).
Tiêu chí chốt trước khi chạy: docs/specs/drafting-v1/do-ra-soat-mau-moi.md. Kho luật: Milvus + BM25 + Neo4j theo biến môi trường, web tắt.

GỌI API THẬT, tốn tiền. Các tiến trình (mỗi loại một) dùng chung một sổ tiền: mỗi lượt giữ trước GIU đô la, không giữ được thì dừng.
    python evaluation/eval_drafting_mau_moi.py --loai dat_coc --max-usd 2.2 --thu-muc /tmp/do
    python evaluation/eval_drafting_mau_moi.py --kiem      # chỉ dựng 25 bản, không gọi gì
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import eval_review as E
from eval_drafting_review import USD_EMB, phat_hien

ROOT = Path(E.ROOT)
LOAI = ("dat_coc", "thue_nha", "mua_ban", "dich_vu")
MODEL, GIU = "gpt-4.1", 0.12                # lượt đắt nhất từng đo là 0,09 đô la


def cac_ban(loai: str) -> list[dict]:
    doc = lambda ten: json.loads((ROOT / f"evaluation/drafting_review/{ten}.json").read_text(encoding="utf-8"))  # noqa: E731
    dung = doc(loai)
    ra = [{**c, "sai": None} for c in dung]
    for s in (x for x in doc("co_y_sai") if x["loai"] == loai):
        g = next(c for c in dung if c["id"] == s["goc"])
        dong = [d for d in g["text"].split("\n") if d.startswith(s["khoan"] + ". ")]
        assert len(dong) == 1, s["id"]
        if not s.get("ca_khoan"):
            assert dong[0].count(s["tu"]) == 1, s["id"]
        moi = f"{s['khoan']}. {s['thanh']}" if s.get("ca_khoan") else dong[0].replace(s["tu"], s["thanh"])
        text = g["text"].replace(dong[0], moi)
        dau = text.index(moi)
        ra.append({**g, "id": s["id"], "text": text, "sai": {**s, "cau": moi, "dau": dau, "cuoi": dau + len(moi)}})
    return ra


def so_tien(p: Path, them: float, tran: float | None = None) -> float | None:
    """Cộng vào sổ chung, có khoá. Có `tran` mà cộng vào sẽ vượt thì không ghi, trả None."""
    import fcntl
    with open(p, "a+", encoding="utf-8") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        fh.seek(0)
        moi = float(fh.read() or 0) + them
        if tran is not None and moi > tran:
            return None
        fh.seek(0); fh.truncate(); fh.write(f"{moi:.6f}")
        return moi


def dung_cau(f: dict, sai: dict) -> bool:
    v, trich = f.get("vi_tri") or {}, (f.get("trich_dan") or "").strip()
    if isinstance(v.get("start"), int) and isinstance(v.get("end"), int):
        return v["start"] < sai["cuoi"] and v["end"] > sai["dau"]
    return bool(trich) and trich in sai["cau"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--loai", choices=LOAI)
    ap.add_argument("--max-usd", type=float, default=2.2)
    ap.add_argument("--thu-muc", default=None)
    ap.add_argument("--kiem", action="store_true")
    a = ap.parse_args()
    if a.kiem:
        for x in LOAI:
            for c in cac_ban(x):
                print(x, c["id"], c["ben_nguoi_dung"], "ĐÚNG" if not c["sai"] else f"SAI {c['sai']['dieu_luat']} | {c['sai']['cau']}")
        return
    _, env = E.flag_env(None, mac_dinh_production=True)
    os.environ.update(env, DOC_REVIEW_WEB="off", DOC_REVIEW_MODEL=MODEL, DOC_REVIEW_TAG_KEY=E.EVAL_TAG_KEY, USAGE_METER="0")
    from openai.resources.embeddings import Embeddings
    from services import doc_review
    from services.drafting.types import LOAI as KHAI
    from services.evalhub.pricing import cost as gia
    nhung = {"tok": 0}
    goc = Embeddings.create

    def dem(self, *x, **k):
        r = goc(self, *x, **k)
        nhung["tok"] += r.usage.total_tokens
        return r
    Embeddings.create = dem
    doc_review.WEB_MODE = "off"
    client, search, _ = E.build_services("off")
    tim: list[dict] = []

    def tim_luat(q, **k):
        h = search(q, **k)
        tim.append({"cau_tim": q, "ket_qua": [[x.get("mapc"), x.get("ten")] for x in h]})
        return h
    tm = Path(a.thu_muc)
    for c in cac_ban(a.loai):
        if so_tien(tm / "so_tien", GIU, a.max_usd) is None:
            print(f"DỪNG trước {c['id']}: còn dưới {GIU} đô la trong trần {a.max_usd}", flush=True)
            break
        tim.clear(); nhung["tok"] = 0
        run = E.run_review({**c, "chon_loai": KHAI[a.loai].khai_bao["scope"], "tinh_trang": "chua_ky"}, doc_review=doc_review, client=client, search=tim_luat, web_search=None)
        tien = sum(gia(m, u["in"], u["out"]) for m, u in run["usage"].items()) + nhung["tok"] * USD_EMB
        cong = so_tien(tm / "so_tien", tien - GIU)
        r = run["result"] or {}
        loi = run["error"] or (f"KHÔNG RÀ SOÁT: {r['trang_thai']}" if r.get("trang_thai") else None)
        ph = phat_hien(r)
        trai = ph["vi_pham"]
        trung = [f for f in trai if c["sai"] and dung_cau(f, c["sai"])]
        dat = None if loi else (bool(trung) if c["sai"] else not trai)
        row = {"loai": a.loai, "id": c["id"], "mo_ta": c["mo_ta"], "ben": c["ben_nguoi_dung"], "sai": c["sai"], "dat": dat, "loi": loi, "trai_luat": trai, "trung_cau_sai": len(trung), "phat_hien": ph,
               "tim": list(tim), "usage": run["usage"], "calls": run["calls"], "pii_lot": run["pii"], "emb_tokens": nhung["tok"], "usd": round(tien, 5), "giay": run["latency_s"], "prepare": r.get("prepare"), "luc": time.strftime("%Y-%m-%d %H:%M:%S")}
        with open(tm / f"{a.loai}.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
        (tm / f"tho_{c['id']}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        print(f"{c['id']}: {loi or ('ĐẠT' if dat else 'TRƯỢT')} | trái luật {len(trai)} | {tien:.4f} USD, sổ {cong:.4f} | {list(run['usage'])} | {run['calls']} | {run['latency_s']}s", flush=True)


if __name__ == "__main__":
    main()
