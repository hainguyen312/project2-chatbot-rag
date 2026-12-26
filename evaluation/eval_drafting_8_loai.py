"""
Kiểm nhận ý định soạn thảo cho cả 8 loại, tầng code, không gọi mô hình, không gọi mạng. Câu thử: drafting_intent/cau_8_loai.yaml.
    python evaluation/eval_drafting_8_loai.py [--md docs/specs/drafting-v1/kiem-nhan-y-dinh-8-loai.md]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from services.drafting import intent  # noqa: E402
from services.drafting.types import THU_TU  # noqa: E402

CAU = yaml.safe_load((ROOT / "evaluation/drafting_intent/cau_8_loai.yaml").read_text(encoding="utf-8"))


def cham(nhom: str, loai: str | None, k: intent.KetQua) -> bool:
    if nhom == "soan":
        return k.nhanh == "ro" and k.loai == loai
    if nhom == "hoi_luat":
        return k.nhanh in ("hoi_dap", "khong")
    return (k.nhanh == "ro" and k.loai == loai) if k.nhanh == "ro" else (k.nhanh == "lam_ro" and loai in k.gom) if loai and k.nhanh == "lam_ro" and k.gom else k.nhanh != "ro"


def chay() -> list[dict]:
    ds = [("soan", x, c) for x in THU_TU for c in CAU["soan"][x]] + [("hoi_luat", x, c) for x in THU_TU for c in CAU["hoi_luat"][x]]
    ds += [("de_lan", d["loai"], d["cau"]) for d in CAU["de_lan"]]
    ra = []
    for nhom, loai, cau in ds:
        k = intent.xet(cau)
        ra.append({"nhom": nhom, "loai": loai, "cau": cau, "nhanh": k.nhanh, "ra": k.loai, "gom": k.gom, "dat": cham(nhom, loai, k)})
    return ra


NHANH = {"ro": "mở thẻ", "lam_ro": "hỏi lại", "hoi_dap": "trả lời như chat", "khong": "trả lời như chat", "ngoai_pham_vi": "báo chưa soạn được", "tu_choi": "từ chối"}


def bang(rs: list[dict]) -> str:
    dem = lambda ds: f"{sum(r['dat'] for r in ds)}/{len(ds)}"  # noqa: E731
    dong = ["| Loại | Câu soạn ra đúng thẻ | Câu hỏi luật không ra thẻ |", "|---|---|---|"]
    dong += [f"| `{x}` | " + " | ".join(dem([r for r in rs if r["nhom"] == n and r["loai"] == x]) for n in ("soan", "hoi_luat")) + " |" for x in THU_TU]
    dong += ["| **Tổng** | " + " | ".join(f"**{dem([r for r in rs if r['nhom'] == n])}**" for n in ("soan", "hoi_luat")) + " |", ""]
    dong += [f"Câu dễ lẫn: **{dem([r for r in rs if r['nhom'] == 'de_lan'])}**.", "", "| Câu dễ lẫn | Mong | Kết quả | Đạt |", "|---|---|---|---|"]
    dong += [f"| {r['cau']} | {'`' + r['loai'] + '`' if r['loai'] else 'không mở thẻ nào'} | {NHANH.get(r['nhanh'], r['nhanh'])}"
             f"{' `' + r['ra'] + '`' if r['ra'] else ''}{' (' + ', '.join(r['gom']) + ')' if r['gom'] else ''} | {'có' if r['dat'] else '**KHÔNG**'} |" for r in rs if r["nhom"] == "de_lan"]
    hong = [r for r in rs if not r["dat"] and r["nhom"] != "de_lan"]
    dong += ["", "Câu soạn và câu hỏi luật chưa đạt:" if hong else "Câu soạn và câu hỏi luật: không câu nào sai.", ""]
    dong += [f"- \"{r['cau']}\" (mong {'mở thẻ ' if r['nhom'] == 'soan' else 'không ra thẻ, '}`{r['loai']}`): {NHANH.get(r['nhanh'], r['nhanh'])}{' `' + r['ra'] + '`' if r['ra'] else ''}"
             f"{' (' + ', '.join(r['gom']) + ')' if r['gom'] else ''}" for r in hong]
    return "\n".join(dong).rstrip() + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--md")
    a = ap.parse_args()
    b = bang(chay())
    print(b)
    if a.md:
        p = ROOT / a.md
        dau = p.read_text(encoding="utf-8").split("<!-- bang -->")[0] if p.exists() else ""
        p.write_text(f"{dau}<!-- bang -->\n\n{b}", encoding="utf-8", newline="\n")
