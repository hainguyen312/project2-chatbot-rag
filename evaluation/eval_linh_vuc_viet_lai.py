"""
Bước viết lại câu hỏi chọn thêm lĩnh vực Pháp Điển thiếu (cờ LINH_VUC_THIEU). Gọi thật rewrite_query_v2 bằng OPENAI_MODEL (production: gpt-4o-mini).

Ngưỡng chủ dự án đặt TRƯỚC khi đo, xét từng lượt, cả ba lượt phải đạt:
  bắt được  >= 85% câu có nhãn "thieu"                     (mô hình chọn được một lĩnh vực; không tính nhờ lý do buộc khác)
  buộc oan  <= 3% của toàn bộ câu                          (nhãn "co" mà mô hình chọn một lĩnh vực)
Câu nhãn "gan" (một phần thuộc lĩnh vực thiếu) báo riêng, không tính là bắt được hay oan. Nhãn có từ trước, không sửa theo kết quả.
Lượt cu_*: lời nhắc đang chạy (tắt cờ), để so câu viết lại.
    python evaluation/eval_linh_vuc_viet_lai.py goi --out <thô.json> [--usd 0.4]
    python evaluation/eval_linh_vuc_viet_lai.py dem --tho <thô.json> [--buoc <lý do đang chạy từng câu.json>] --out <ra.json>
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "evaluation")]
LUOT = ("moi_1", "moi_2", "moi_3", "cu_1", "cu_2")
BAT_DUOC, OAN = 0.85, 0.03


def cau_do() -> dict[str, list[str]]:
    from eval_web_verify import bo_cau
    cay = ast.parse((ROOT / "evaluation/eval_retrieval_nogt.py").read_text(encoding="utf-8"))
    tay = next(ast.literal_eval(n.value) for n in cay.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "HANDWRITTEN_QUERIES")
    return {**bo_cau(), "viết tay (retrieval)": tay}


def goi(out: Path, tran: float) -> None:
    os.environ.update(LLM_PROVIDER="openai", LLM_GATEWAY_API_KEY="", LLM_GATEWAY_FALLBACK="0", USAGE_METER="0")    # đúng đường gọi của production
    os.environ.setdefault("OPENAI_MODEL", "gpt-4o-mini")
    from services import usage_meter, utils
    khoa, chi, ten_model, that = threading.Lock(), {"usd": 0.0, "vao": 0, "cache": 0, "ra": 0, "goi": 0}, set(), utils.client.chat.completions.create

    def dem(**kw):
        if chi["usd"] >= tran:
            raise RuntimeError("chạm trần chi phí")
        r = that(**kw)
        u, c = r.usage, getattr(r.usage.prompt_tokens_details, "cached_tokens", 0) or 0
        with khoa:
            ten_model.add(r.model)
            chi["usd"] += ((u.prompt_tokens - c) * .15 + c * .075 + u.completion_tokens * .6) / 1e6
            for k, v in (("vao", u.prompt_tokens), ("cache", c), ("ra", u.completion_tokens), ("goi", 1)):
                chi[k] += v
        return r
    from types import SimpleNamespace as N
    utils.client = N(chat=N(completions=N(create=dem)))
    usage_meter.record_openai = lambda *a, **k: None
    cau = list(dict.fromkeys(c for ds in cau_do().values() for c in ds))
    ra = json.loads(out.read_text(encoding="utf-8"))["luot"] if out.exists() else {}
    for ten in LUOT:                         # cờ đọc từ môi trường nên chạy từng lượt
        os.environ["LINH_VUC_THIEU"] = "1" if ten.startswith("moi") else "0"
        kq = ra.setdefault(ten, {})

        def mot(c: str) -> None:
            r = utils.rewrite_query_v2(c, [])
            if r:                            # None = lời gọi hỏng, để lần chạy sau gọi lại
                kq[c] = {"viet_lai": str(r), "linh_vuc": getattr(r, "linh_vuc", None)}
        with ThreadPoolExecutor(12) as ex:
            list(ex.map(mot, [c for c in cau if c not in kq]))
        print(ten, len(kq), "/", len(cau), chi, flush=True)
        out.write_text(json.dumps({"model": sorted(ten_model), "chi": chi, "luot": ra}, ensure_ascii=False, indent=1), encoding="utf-8")


def dem(tho: Path, buoc: Path | None, out: Path | None) -> None:
    d, bo = json.loads(tho.read_text(encoding="utf-8")), cau_do()
    nhan = json.loads((ROOT / "evaluation/do_phu/nhan_linh_vuc.json").read_text(encoding="utf-8"))["nhan"]
    san = json.loads(buoc.read_text(encoding="utf-8")) if buoc else {}
    rows = [(b, c, nhan.get(c, "co")) for b, ds in bo.items() for c in ds]
    ra: dict = {"model": d["model"], "chi": d["chi"], "nguong": {"bat_duoc": BAT_DUOC, "oan": OAN}, "luot": {}}
    for ten in (t for t in LUOT if t.startswith("moi")):
        lv = {c: v["linh_vuc"] for c, v in d["luot"][ten].items()}
        thieu = [c for _, c, n in rows if n == "thieu"]
        k = {"so_cau": len(rows), "thieu": len(thieu), "bat": sum(bool(lv[c]) for c in thieu), "oan": sum(n == "co" and bool(lv[c]) for _, c, n in rows),
             "gan": sum(n == "gan" for *_, n in rows), "gan_chon": sum(n == "gan" and bool(lv[c]) for _, c, n in rows)}
        k["ti_le_bat"], k["ti_le_oan"] = round(k["bat"] / k["thieu"], 4), round(k["oan"] / k["so_cau"], 4)
        k["dat"] = k["ti_le_bat"] >= BAT_DUOC and k["ti_le_oan"] <= OAN
        if san:
            s, m = [bool(san.get(c)) for _, c, _ in rows], [bool(san.get(c) or lv[c]) for _, c, _ in rows]
            k["buoc"] = {"truoc_b": sum(s), "gop_b": sum(m), "ti_le_truoc": round(sum(s) / len(s), 4), "ti_le_gop": round(sum(m) / len(m), 4),
                         "them_theo_nhan": {x: sum(b and not a and n == x for a, b, (*_, n) in zip(s, m, rows)) for x in ("thieu", "gan", "co")},
                         "thieu_bi_buoc": sum(b and n == "thieu" for b, (*_, n) in zip(m, rows))}
        k["cau_sot"] = [c for c in dict.fromkeys(thieu) if not lv[c]]
        k["cau_oan"] = {c: lv[c] for _, c, n in rows if n == "co" and lv[c]}
        ra["luot"][ten] = k
        print(ten, {a: b for a, b in k.items() if not a.startswith("cau_")})
    ra["dat"] = all(k["dat"] for k in ra["luot"].values())
    c3 = [[bool(d["luot"][t][c]["linh_vuc"]) for t in ra["luot"]] for c in d["luot"]["moi_1"]]
    ra["cau_doi_y_giua_ba_luot"] = sum(len(set(x)) > 1 for x in c3)
    v = lambda t, c: d["luot"][t][c]["viet_lai"].strip().lower()  # noqa: E731
    giong = lambda a, b: sum(v(a, c) == v(b, c) for c in d["luot"][a] if c in d["luot"][b])  # noqa: E731
    ra["viet_lai_giong_nhau"] = {"cau": len(d["luot"]["cu_1"]), "cu_1 = cu_2": giong("cu_1", "cu_2"), "moi_1 = moi_2": giong("moi_1", "moi_2"), "cu_1 = moi_1": giong("cu_1", "moi_1")}
    ra["so_chu_trung_binh"] = {t: round(sum(len(x["viet_lai"].split()) for x in k.values()) / len(k), 2) for t, k in d["luot"].items()}
    ra["sai_khuon"] = {t: sum("\n" in x["viet_lai"] or any(ch in x["viet_lai"] for ch in "?!,:;()[]{}\"") for x in k.values()) for t, k in d["luot"].items()}
    print({k: ra[k] for k in ("dat", "cau_doi_y_giua_ba_luot", "viet_lai_giong_nhau", "so_chu_trung_binh", "sai_khuon")})
    if out:
        out.write_text(json.dumps(ra, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("viec", choices=("goi", "dem"))
    ap.add_argument("--out", type=Path)
    ap.add_argument("--tho", type=Path)
    ap.add_argument("--buoc", type=Path)
    ap.add_argument("--usd", type=float, default=0.4)
    a = ap.parse_args()
    goi(a.out, a.usd) if a.viec == "goi" else dem(a.tho, a.buoc, a.out)
