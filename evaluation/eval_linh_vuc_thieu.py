"""
Đề xuất buộc web_search khi câu hỏi thuộc lĩnh vực Pháp Điển không có mà không nêu tên luật. CHỈ ĐO, chưa nối vào chat. KHÔNG gọi mô hình.

Vào: kết quả tìm (vector_search bằng câu gốc) đã lưu sẵn cho từng câu, từ điển lĩnh vực thiếu, nhãn từng câu.
"trước" = web_verify_reason đang chạy. "sau" = thêm luật: câu có từ trong từ điển thì buộc.
Oan = bị buộc THÊM mà nhãn là "co". Câu "gan" báo riêng, không tính là oan.
    python evaluation/eval_linh_vuc_thieu.py --hits <kq.json> --out <ra.json>
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "evaluation")]
chuan = lambda s: " ".join(unicodedata.normalize("NFC", s).lower().split())  # noqa: E731


def bo_tim(tu_dien: dict[str, list[str]]):
    mau = [(lv, re.compile(r"(?<!\w)(?:" + "|".join(re.escape(chuan(str(t))) for t in tu) + r")(?!\w)")) for lv, tu in tu_dien.items()]
    return lambda cau: [lv for lv, m in mau if m.search(chuan(cau))]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--hits", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    from eval_web_verify import bo_cau
    from services import agentic_rag as A
    hits = json.loads(Path(a.hits).read_text(encoding="utf-8"))
    nhan = json.loads((ROOT / "evaluation/do_phu/nhan_linh_vuc.json").read_text(encoding="utf-8"))["nhan"]
    tim = bo_tim(yaml.safe_load((ROOT / "evaluation/do_phu/tu_dien_linh_vuc_thieu.yaml").read_text(encoding="utf-8")))
    import ast
    cay = ast.parse((ROOT / "evaluation/eval_retrieval_nogt.py").read_text(encoding="utf-8"))
    viet_tay = next(ast.literal_eval(n.value) for n in cay.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "HANDWRITTEN_QUERIES")
    ra, rows = {}, []
    for bo, ds in {**bo_cau(), "viết tay (retrieval)": viet_tay}.items():
        for c in ds:
            h = [{**x, "source": "phapdien", "score": x["s"], "tendemuc": x["dm"], "vbqppl": x["vb"]} for x in hits[c]]
            rows.append({"bo": bo, "cau": c, "nhan": nhan.get(c, "co"), "ly_do_truoc": A.web_verify_reason(c, h, {"vector_search"}, named_in=(c,)), "linh_vuc": tim(c),
                         "diem_cao_nhat": max([x["s"] for x in hits[c]] or [0])})
    for bo in [*dict.fromkeys(r["bo"] for r in rows), "TỔNG"]:
        R = [r for r in rows if bo in (r["bo"], "TỔNG")]
        them = [r for r in R if r["linh_vuc"] and not r["ly_do_truoc"]]
        n = {"cau": len(R), "truoc": sum(bool(r["ly_do_truoc"]) for r in R), "sau": sum(bool(r["ly_do_truoc"] or r["linh_vuc"]) for r in R)}
        n["them_theo_nhan"] = {k: sum(r["nhan"] == k for r in them) for k in ("thieu", "gan", "co")}
        t = [r for r in R if r["nhan"] == "thieu"]
        n["cau_thieu"] = {"tong": len(t), "bi_buoc_truoc": sum(bool(r["ly_do_truoc"]) for r in t), "bi_buoc_sau": sum(bool(r["ly_do_truoc"] or r["linh_vuc"]) for r in t)}
        ra[bo] = n
        print(f"{bo:32} {n['cau']:4} | trước {100 * n['truoc'] / len(R):5.1f}% | sau {100 * n['sau'] / len(R):5.1f}% | thêm {n['them_theo_nhan']} | câu thiếu {n['cau_thieu']}")
    print("lý do trước:", {k: sum(k in (r["ly_do_truoc"] or "") for r in rows) for k in ("mức phạt", "thấp", "văn bản cụ thể", "không tìm thấy")})
    oan = [r for r in rows if r["linh_vuc"] and not r["ly_do_truoc"] and r["nhan"] == "co"]
    sot = [r for r in rows if r["nhan"] == "thieu" and not r["linh_vuc"] and not r["ly_do_truoc"]]
    for t, ds in (("OAN", oan), ("SÓT", sot)):
        for r in ds:
            print(" ", t, "|", r["cau"][:130], "|", r["linh_vuc"])
    if a.out:
        Path(a.out).write_text(json.dumps({"model": "text-embedding-3-small (nhúng câu tìm); không gọi mô hình trả lời", "ket_qua": ra, "oan": oan, "sot": sot, "rows": rows}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
