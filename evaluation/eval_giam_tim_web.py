"""
So ba cách buộc tìm web khi kết quả tra cứu là luật cũ, sau khi gắn nhãn nhóm A. CHỈ ĐO, không đổi cách chạy. Không gọi mô hình, không gọi web, không cần CSDL.

  a  như hiện nay: bất kỳ điều nào trong 5 điều đầu là luật cũ
  b  điều đứng đầu là luật cũ, hoặc từ 2 điều trong 5 điều đầu
  c  như a, nhưng bỏ qua khi mọi văn bản thay thế đã có điều trong kho và có mặt trong 10 kết quả đầu

Dữ liệu: 461 câu của results/nap_7_luat_20261225.json (lượt sau_7_luat), vectơ text-embedding-3-small, bản sao đầy đủ của production. Tệp đó lưu thứ tự SAU
khi hạ điểm luật cũ, nên thứ tự gốc, số hiệu và tên điều lấy ở results/nap_7_luat_ma_dieu_20261228.json. Luật cũ = nhãn đã có từ trước cộng nhóm A. Câu bị buộc vì
lý do khác thì cách nào cũng vẫn bị buộc. Vài câu có luật cũ nằm trong 5 điều đầu nhưng không rõ vị trí: cách b tính là vẫn buộc và đếm riêng.
    python evaluation/eval_giam_tim_web.py [--out <tệp json>]
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "evaluation")]
NGAY = date(2026, 12, 28)


def cach_a(top: list[str], het: set[str]) -> bool:
    return any(s in het for s in top[:5])


def cach_b(top: list[str], het: set[str]) -> bool:
    return top[:1] != [] and top[0] in het or sum(s in het for s in top[:5]) >= 2


def cach_c(top: list[str], het: set[str], thay: dict[str, list[str]], kho: set[str], xet: int = 10) -> bool:
    co = kho & set(top[:xet])
    return any(not thay[s] or not set(thay[s]) <= co for s in top[:5] if s in het)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    from services import agentic_rag as A
    from services.lawdata.status import bai_bo_boi, ban_moi_nhat, tinh_trang
    from services.lawdata.store import so_da_duyet

    het = {so for so, r in so_da_duyet().items() if r["muc"] != "TG" and (r["muc"] != "B2" or r["nhom"] == "A")
           and tinh_trang({"trang_thai": r["ket_luan"], "hieu_luc_den": r["het_hieu_luc_tu"]}, NGAY) == "het_hieu_luc"}
    moi = {so for so in het if so_da_duyet()[so]["muc"] == "B2"}
    thay = {so: [] if bai_bo_boi(so, NGAY) else [s.strip() for s in ban_moi_nhat(so_da_duyet()[so]["thay_the_boi"], NGAY).split(",") if s.strip()] for so in het}
    luu = json.loads((ROOT / "evaluation/results/nap_7_luat_20261225.json").read_text(encoding="utf-8"))
    luot = luu["luot"]["sau_7_luat"]
    kho_dl = json.loads((ROOT / "evaluation/results/nap_7_luat_ma_dieu_20261228.json").read_text(encoding="utf-8"))
    dieu, kho = kho_dl["dieu"], set(kho_dl["so_dieu_ban_thay"])

    dem, lech, bo_qua = Counter(), [], {"b": [], "c": []}
    for cau, v in luot.items():
        ma = [m for m, _ in kho_dl["thu_tu_goc"][cau]]
        top = [dieu[m][0] for m in ma]
        ly = v["buoc"]
        vi_cu = bool(ly) and ly.startswith(A.EXPIRED_DOC)
        an = [x.split(" (")[0].strip() for x in ly.split(": ", 1)[1].split(";")] if vi_cu else []
        an = [x for x in an if x not in top[:5]]                       # có trong 5 điều đầu theo lý do đã lưu, không rõ vị trí
        if not vi_cu and not ly and cach_a(top, het - moi):
            lech.append(cau)
        # Lý do luật cũ được xét trước mức tiền: bỏ nó đi thì câu hỏi mức tiền vẫn bị buộc
        khac = (bool(ly) and not vi_cu) or bool(A._TIME_SENSITIVE.search(cau))
        kq = {"a": cach_a(top, het) or bool(an), "b": cach_b(top, het) or bool(an)}
        for k, xet in (("c", 10), ("c_top5", 5)):
            kq[k] = cach_c(top, het, thay, kho, xet) or any(not thay[x] or not set(thay[x]) <= kho & set(top[:xet]) for x in an)
        dem["b_khong_ro_vi_tri"] += bool(an) and not khac and not cach_b(top, het)
        dem["cau"] += 1
        dem["khac"] += khac
        for k, x in kq.items():
            dem[k] += khac or x
            dem[f"{k}_luat_cu"] += x
        for k in ("b", "c"):
            if kq["a"] and not kq[k]:
                if khac:
                    dem[f"{k}_bo_qua_nhung_van_buoc"] += 1
                    continue
                bo_qua[k].append({"cau": cau, "dieu_dung_dau": f"{dieu[ma[0]][1]} [{top[0]}]",
                                  "luat_cu": [{"vi_tri": i + 1, "so_hieu": s, "dieu": dieu[m][1], "het_tu": so_da_duyet()[s]["het_hieu_luc_tu"],
                                               "thay_the": thay[s], "bai_bo_boi": bai_bo_boi(s, NGAY)} for i, (m, s) in enumerate(zip(ma[:5], top)) if s in het]
                                  + [{"vi_tri": None, "so_hieu": x, "dieu": x, "het_tu": so_da_duyet()[x]["het_hieu_luc_tu"], "thay_the": thay[x], "bai_bo_boi": ""} for x in an]})
    n = dem["cau"]
    print(f"{n} câu, vectơ {luu['model_nhung']}, không gọi mô hình trả lời; {len(het)} văn bản luật cũ ({len(moi)} thuộc nhóm A)")
    print(f"buộc vì lý do khác: {dem['khac']} ({100 * dem['khac'] / n:.1f}%)")
    for k in ("a", "b", "c", "c_top5"):
        print(f"{k:7} buộc {dem[k]:4} = {100 * dem[k] / n:5.1f}%  (câu có lý do luật cũ {dem[k + '_luat_cu']})")
    print(f"lệch với lý do đã lưu: {len(lech)} câu {lech[:5]}; bỏ qua mà vẫn bị buộc vì lý do khác: b {dem['b_bo_qua_nhung_van_buoc']}, c {dem['c_bo_qua_nhung_van_buoc']}; "
          f"b: {dem['b_khong_ro_vi_tri']} câu không rõ vị trí luật cũ, tính là vẫn buộc")
    mau = {}
    for k, ds in bo_qua.items():
        buoc = max(1, len(ds) / 20)                     # rải đều theo thứ tự câu trong tệp, không chọn tay
        mau[k] = [ds[int(i * buoc)] for i in range(min(20, len(ds)))]
        print(f"\n== {k}: {len(ds)} câu không còn bị buộc, in {len(mau[k])}")
        for i, x in enumerate(mau[k], 1):
            print(f"{i}. {x['cau']}\n   đứng đầu: {x['dieu_dung_dau']}")
            for c in x["luat_cu"]:
                print(f"   luật cũ, vị trí {c['vi_tri']}: {c['dieu']} [{c['so_hieu']}] hết {c['het_tu']} → {', '.join(c['thay_the']) or 'chỉ bãi bỏ'}")
    if a.out:
        Path(a.out).write_text(json.dumps({"ngay": NGAY.isoformat(), "model_nhung": luu["model_nhung"], "model_tra_loi": None, "so_van_ban_luat_cu": len(het),
                                           "dem": dict(dem), "lech_voi_ly_do_da_luu": lech, "khong_con_bi_buoc": bo_qua, "in_20_cau": {k: [x["cau"] for x in v] for k, v in mau.items()}},
                                          ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
