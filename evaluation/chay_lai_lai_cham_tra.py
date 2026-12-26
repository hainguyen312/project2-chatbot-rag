"""
Chạy lại phần gộp kết quả của bộ rà soát trên các lượt đã lưu, KHÔNG gọi mô hình, không tra cứu. Để kiểm luật "câu lãi chậm trả dẫn khoản 2 Điều 468
Bộ luật Dân sự mà không ghi mức nào khác thì không báo cần xem lại" (rules/cham_tra.theo_luat).

Dữ liệu: evaluation/results/drafting_mau_moi_ban_luu_20261226.json (31 lượt gpt-4.1 ngày 26/12/2026). Mỗi lượt giữ văn bản đã che, câu lãi chậm trả
mà mô hình đã trích, và mọi phát hiện. Phát hiện của luật viết bằng code về lãi chậm trả được bỏ ra rồi tính lại từ đầu; phát hiện khác giữ nguyên.
    python evaluation/chay_lai_lai_cham_tra.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from services.contract_review.rules import apply as A  # noqa: E402
from services.contract_review.rules import engine as E  # noqa: E402

LUU = ROOT / "evaluation/results/drafting_mau_moi_ban_luu_20261226.json"
RULE = "LAI_CHAM_TRA_TRAN"


def chay_lai(x: dict) -> dict:
    """→ {truoc, sau: số lần báo cần xem lại của luật này, bat: bản cố ý sai còn bị báo trái luật đúng câu, khac: phát hiện khác có đổi không}"""
    khoa = ("canh_bao", "can_xem_lai")
    cu = {k: x[k] for k in khoa}
    bo = {k: [f for f in cu[k] if f.get("rule_id") != RULE] for k in khoa}
    trich = [f for k in khoa for f in cu[k] if f.get("rule_id") == RULE]
    fields = {"lai_cham_tra": {"trich_dan": f["trich_dan"], "start": f["vi_tri"]["start"], "end": f["vi_tri"]["end"], "dieu_khoan": f["dieu_khoan"]} for f in trich[:1]}
    kq = E.run(loai=x["loai"], cac_ben=x["cac_ben_v2"], ngay_ky=x["ngay_ky"], fields=fields)
    tl = {"phat_hien": kq.phat_hien, "can_xem_lai": kq.can_xem_lai, "da_kiem_tra": kq.da_kiem_tra, "warnings": [], "bat_loi": [], "cho_phep": [], "stats": {}}
    moi = A.merge({**bo, "passages": x["passages"], "warnings": []}, tl, x["van_ban"])
    trai = [f for f in moi["canh_bao"] if f.get("danh_gia") == "vi_pham"]
    ngan = lambda s: " ".join(s.split()).rstrip(".")            # noqa: E731
    cau = ngan(x["cau_sai"]) if x["cau_sai"] else None
    return {"truoc": sum(f.get("rule_id") == RULE for f in cu["can_xem_lai"]), "sau": sum(f.get("rule_id") == RULE for f in moi["can_xem_lai"]),
            "trai_luat": len(trai), "bat": None if cau is None else any(ngan(f["trich_dan"]) in cau for f in trai),
            "khac_giu_nguyen": all([f for f in moi[k] if f.get("rule_id") != RULE] == bo[k] for k in khoa)}


def main() -> int:
    ds = json.loads(LUU.read_text(encoding="utf-8"))["luot"]
    ra = [(x, chay_lai(x)) for x in ds]
    for x, r in ra:
        print(f"{x['lan']:<8} {x['id']:<8} cần xem lại {r['truoc']} → {r['sau']} | trái luật {r['trai_luat']}" + ("" if r["bat"] is None else f" | bản cố ý sai: {'bắt được' if r['bat'] else 'SÓT'}"))
    dung, sai = [r for _, r in ra if r["bat"] is None], [r for _, r in ra if r["bat"] is not None]
    print(f"Bản đúng: {len(dung)} lượt, báo thừa {sum(r['truoc'] for r in dung)} → {sum(r['sau'] for r in dung)}")
    print(f"Bản cố ý sai: {len(sai)} lượt, bắt được {sum(r['bat'] for r in sai)}, báo thừa {sum(r['truoc'] for r in sai)} → {sum(r['sau'] for r in sai)}")
    print(f"Phát hiện khác giữ nguyên: {sum(r['khac_giu_nguyen'] for _, r in ra)}/{len(ra)}")
    return 0 if all(r["bat"] for r in sai) and all(r["khac_giu_nguyen"] for _, r in ra) else 1


if __name__ == "__main__":
    sys.exit(main())
