"""
Tỉ lệ câu bị buộc tìm web trước và sau khi gắn các nhãn hết hiệu lực ở mục B2 của sổ hiệu lực. KHÔNG gọi mô hình, không gọi web, không cần CSDL.

Hai cách tra, cùng cách tính:
  tra thật   461 câu, 10 điều đứng đầu đã lưu ở results/nap_7_luat_20261225.json (vector text-embedding-3-small + đồ thị, bản sao đầy đủ của production)
  BM25       mọi câu trong eval_web_verify.bo_cau(), tra trên bản HTML trong repo; không có vector nên chỉ dùng để đối chiếu
"Sau" = câu vốn đã bị buộc, cộng câu có văn bản mang nhãn mới trong 5 điều đứng đầu (đúng cách tính của agentic_rag.van_ban_het).
Không đọc tập holdout nào.
    python evaluation/eval_nhan_hieu_luc.py --cache <thư mục ngoài repo> [--out <tệp json>]
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "evaluation")]
NGAY = "2026-12-28"


def so_cua(mapc: str, vbqppl: str) -> str:
    from scripts.ra_luat_het_hieu_luc import so_hieu_cua
    return so_hieu_cua(mapc, vbqppl)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--cache", required=True)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    from eval_web_verify import bo_cau, kho_luat
    from services import agentic_rag as A

    so = json.loads((ROOT / "services/lawdata/hieu_luc_van_ban.json").read_text(encoding="utf-8"))["van_ban"]
    het = [r for r in so if r["ket_luan"] == "het_hieu_luc" and r["het_hieu_luc_tu"] <= NGAY]
    cu = {r["so_hieu"] for r in het if r["muc"] != "B2"}
    nhom = {g: {r["so_hieu"] for r in het if r["muc"] == "B2" and r["nhom"] in g} for g in ("A", "AB", "ABC")}
    tra = kho_luat(Path(a.cache))
    dieu = tra.kho.dieu
    ra: dict = {}

    def dem(ten: str, cau: list[tuple[str | None, list[str]]]) -> None:
        """cau: (lý do đang bị buộc hoặc None, số hiệu của 5 điều đứng đầu)"""
        n = len(cau)
        kq = {"cau": n, "truoc": sum(bool(ly) for ly, _ in cau)}
        for g, ds in nhom.items():
            kq[f"sau_{g}"] = sum(bool(ly) or bool(set(top) & ds) for ly, top in cau)
        for k in (1, 3):                   # chỉ để tham khảo: hành vi hiện tại luôn xét 5 điều
            kq[f"sau_ABC_top{k}"] = sum(bool(ly) or bool(set(top[:k]) & nhom["ABC"]) for ly, top in cau)
        kq["co_nhan_moi_trong_top5"] = sum(bool(set(top) & nhom["ABC"]) for _, top in cau)
        ra[ten] = kq
        p = lambda k: 100 * kq[k] / max(1, n)  # noqa: E731
        print(f"{ten:34} {n:4} câu | trước {p('truoc'):5.1f}% | nhóm A {p('sau_A'):5.1f}% | A+B {p('sau_AB'):5.1f}% | cả ba {p('sau_ABC'):5.1f}% "
              f"| câu có nhãn mới trong 5 điều đầu {p('co_nhan_moi_trong_top5'):5.1f}% "
              f"| nếu chỉ xét 3 điều đầu {p('sau_ABC_top3'):5.1f}%, 1 điều đầu {p('sau_ABC_top1'):5.1f}%")

    luu = json.loads((ROOT / "evaluation/results/nap_7_luat_20261225.json").read_text(encoding="utf-8"))
    that, thieu, vb = [], Counter(), Counter()
    for v in luu["luot"]["sau_7_luat"].values():
        top = []
        for m in v["m"][:5]:
            if m in dieu:
                top.append(so_cua(m, dieu[m].get("vbqppl") or ""))
            elif m.startswith("VB:"):
                top.append(so_cua(m, ""))
            else:
                thieu["dieu"] += 1
        that.append((v["buoc"], top))
        if not v["buoc"]:
            vb.update(set(top) & nhom["ABC"])
    dem("tra thật (" + luu["model_nhung"] + ")", that)
    print(f"  không tìm thấy số hiệu của {thieu['dieu']}/{sum(len(v['m'][:5]) for v in luu['luot']['sau_7_luat'].values())} điều trong bản HTML của repo (tính là không có nhãn)")
    print("  văn bản làm thêm nhiều câu bị buộc nhất:", vb.most_common(12))

    tong = []
    for bo, ds in bo_cau().items():
        muc = []
        for c in ds:
            h = tra(c)
            top = [so_cua(x.get("mapc") or "", x.get("vbqppl") or "") for x in h[:5]]
            ly = A.web_verify_reason(c, h, {"vector_search"}, named_in=(c,), het={s: "" for s in top if s in cu})
            muc.append((ly, top))
        dem("BM25: " + bo, muc)
        tong += muc
    dem("BM25: TỔNG", tong)
    if a.out:
        Path(a.out).write_text(json.dumps({"ngay": NGAY, "model_nhung": luu["model_nhung"], "model_tra_loi": None,
                                           "ghi_chu": "không gọi mô hình, không gọi web; sau_A/sau_AB/sau_ABC: gắn nhãn nhóm A, A và B, cả ba nhóm",
                                           "so_van_ban": {g: len(s) for g, s in nhom.items()}, "dieu_khong_ro_so_hieu": thieu["dieu"], "ket_qua": ra,
                                           "van_ban_buoc_them_nhieu_nhat": dict(vb.most_common(30))}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
