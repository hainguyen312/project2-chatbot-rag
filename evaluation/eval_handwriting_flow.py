"""Đo luồng chữ viết tay đầu cuối (bước 4b mục 5), đúng đường sản phẩm, không gọi LLM:

    PDF → handwriting.doc_tai_lieu (Tesseract `vie` trên server, phát hiện vùng, ảnh cắt JPEG)
        → handwriting.goi_y (VietOCR ONNX trên ảnh cắt, chính sách điền sẵn; chỉ khi bật DOC_REVIEW_HANDWRITING_OCR)
        → luật điền sẵn của trình duyệt (frontend/src/lib/handwriting.ts `dienSan`, chép lại ở `dien_san_fe`).

Bộ đo và cách ghép ô như mục 2 (`eval_handwriting_regions.py`): 24 PDF thật của P-030 (12 trang × scan/ảnh chụp, 5 người
viết), đáp án bán tổng hợp `evaluation/data/handwriting_forms_p030.json`. P-030 đã dùng W3, W4 để chọn checkpoint VietOCR nên
báo riêng W1, W2, W5 (giữ lại) và cả 24 PDF.

Chỉ số:
- recall vùng: ô có vùng phủ (ô tìm được dòng nhãn: vùng trên dòng đó kết thúc sau nhãn; không tìm được: vùng nằm giữa hai
  dòng mẫu lân cận, như "recall tổng" của mục 2b);
- vùng thừa/trang: vùng nằm hẳn trong nhãn in của dòng ô hoặc trên dòng chỉ có chữ in (báo nhầm); vùng trên dòng khác (chữ ký,
  số trang, chữ viết thêm) đếm riêng;
- viết tay lọt: ô viết tay không có vùng nào phủ, nên chữ Tesseract của ô (nếu có) đi vào văn bản như chữ in (mục tiêu 0);
- ô số được điền sẵn: ô đáp án loại số có vùng được điền sẵn một giá trị, tính ở backend (`dien_san`) và sau luật trình duyệt.
  Trước 29/12/2026 phải là 0; từ đó mọi ô đọc được đều điền sẵn, đo đúng/sai ở `eval_handwriting_confirm.py`;
- CER ô chữ (tham khảo): chữ gợi ý so với đáp án, lấy vùng gần đáp án nhất trên dòng ô (lạc quan, như P-030).

Chạy (trong môi trường có tesseract `vie`, onnxruntime và model VietOCR; không gọi mạng):
    DOC_REVIEW_HANDWRITING_OCR=1 VIETOCR_MODEL_DIR=<thư mục model> \\
        python evaluation/eval_handwriting_flow.py --pdfs <thư mục PDF> --out kq.json --md kq.md
File kết quả có chữ OCR/gợi ý của vùng (dữ liệu bịa) để soát lỗi; log chỉ in số đếm.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval_handwriting_regions import (  # noqa: E402
    FORMS, GIU_LAI, _line_boxes, anchors, field_positions, normalize, page_id, wilson,
)
from services.contract_review import handwriting as H  # noqa: E402
from services.contract_review import ocr_regions as R  # noqa: E402

_UNITS = re.compile(r"\s*đồng(?:/tháng)?$")
_LEADER = re.compile(r"(?:[._…·]\s*){3,}")
_BRACKETED = re.compile(r"^\S*[()\[\]{}|]\S*$")


# ---------- Luật trình duyệt (frontend/src/lib/handwriting.ts) ----------

def la_so_fe(text: str) -> bool:
    """`laSo` của frontend."""
    digits = len(re.findall(r"\d", text))
    lookalike = len(re.findall(r"[DOoIlSBZ]", text))
    letters = sum(c.isalpha() for c in text) - lookalike
    return digits > 0 and digits + lookalike >= letters


def chu_ocr_fe(v: R.Vung) -> str:
    """`chu_ocr` backend trả cho trình duyệt (v2._prepare_vung)."""
    c = H.chuan_chu(v.chu_ocr).strip(H._DAU)
    return "" if R.CHO_TRONG in c else c


def dien_san_fe(v: R.Vung, g: Optional[dict]) -> str:
    """`dienSan` của frontend cho vùng chưa xác nhận."""
    return (g or {}).get("dien_san") or ""


# ---------- Chấm ----------

def cer(hyp: str, ref: str) -> float:
    a, b = normalize(hyp), normalize(ref)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return min(1.0, prev[-1] / max(1, len(b)))


def key(text: str) -> str:
    return _UNITS.sub("", normalize(text)).replace(" ", "")


def after_label(line: str, end: int) -> str:
    """Chữ Tesseract sau nhãn của dòng ô (bỏ đường chấm và số thứ tự "(n)")."""
    toks = _LEADER.sub(" ", line[end:].replace(R.CHO_TRONG, " ")).split()
    while toks and len(toks[0]) <= 5 and _BRACKETED.match(toks[0]):
        toks.pop(0)
    return " ".join(toks)


def run_pdf(pdf: Path, suggest: bool) -> dict[str, Any]:
    captured: list = []
    orig = R.phan_tich_anh

    def spy(img, ng=R.NguongVung(), ocr=None):
        page = orig(img, ng, ocr=ocr)
        captured.append((img, page))
        return page

    R.phan_tich_anh = spy
    try:
        t0 = time.perf_counter()
        tl = H.doc_tai_lieu(pdf.read_bytes(), pdf.name, "application/pdf")
        t_doc = time.perf_counter() - t0
    finally:
        R.phan_tich_anh = orig
    if tl is None or len(captured) != 1:
        raise RuntimeError(f"{pdf.name}: không đi đường scan một trang")
    img, trang = captured[0]
    lines, _ = R.page_lines(trang)
    if tl.text != "\n".join(lines):
        raise RuntimeError(f"{pdf.name}: văn bản ghép lệch dòng OCR")
    out: dict[str, Any] = {"tl": tl, "img": img, "trang": trang, "lines": lines, "t_doc": t_doc, "goi_y": {},
                           "goi_y_goc": {}, "t_goi_y": 0.0}
    if suggest:
        doc = {"vung": tl.vung, "anh": tl.anh, "khung": tl.khung_vietocr}
        t0 = time.perf_counter()
        out["goi_y"] = H.goi_y(doc)
        out["t_goi_y"] = time.perf_counter() - t0
        # Đối chứng: cùng model trên ảnh trang gốc (không qua JPEG thu nhỏ), xem ảnh cắt có làm kém đi không.
        from services.contract_review import vietocr as V
        # Chẩn đoán: độ tin cậy nhỏ nhất của VietOCR trên đúng ảnh cắt sản phẩm (goi_y không trả số này cho trình duyệt).
        import io as _io

        from PIL import Image
        out["min"] = {}
        for v in tl.vung:
            if v.id in out["goi_y"] and out["goi_y"][v.id]:
                x0, y0, x1, y1 = tl.khung_vietocr[v.id]
                crop = Image.open(_io.BytesIO(tl.anh[v.id])).convert("RGB").crop((x0, y0, x1, y1))
                out["min"][v.id] = V.recognize(V.trim_to_ink(crop)).min
        out["goi_y_goc"] = {k: (None if g is None else {"chu_may_doc": g.text, "o_so": g.so, "dien_san": g.dien_san,
                                                         "doc_kem": g.doc_kem})
                            for k, g in V.goi_y_vung([img], tl.vung).items()}
    return out


def score(pdfs: Path, suggest: bool) -> dict[str, Any]:
    forms = json.loads(FORMS.read_text(encoding="utf-8"))
    rows: list[dict] = []
    extra = {"total": 0, "in_label": 0, "on_printed": 0, "other": 0, "pages": 0}
    outside_prefill: list[dict] = []
    timing = {"doc": [], "goi_y": [], "n_goi_y": 0}
    for pdf in sorted(pdfs.glob("trang-*.pdf")):
        pid, source = page_id(pdf.stem)
        spec = forms["trang"][pid]
        res = run_pdf(pdf, suggest)
        tl, trang, lines = res["tl"], res["trang"], res["lines"]
        timing["doc"].append(res["t_doc"])
        if suggest:
            timing["goi_y"].append(res["t_goi_y"])
            timing["n_goi_y"] += len(res["goi_y"])
        starts, off = [], 0
        for ln in lines:
            starts.append(off)
            off += len(ln) + 1
        found = []
        for v in tl.vung:
            k = max(i for i, s in enumerate(starts) if s <= v.start)
            g = res["goi_y"].get(v.id)
            gg = res["goi_y_goc"].get(v.id)
            found.append({"v": v, "k": k, "s": v.start - starts[k], "e": v.end - starts[k], "g": g, "gg": gg,
                          "be": (g or {}).get("dien_san", ""), "fe": dien_san_fe(v, g),
                          "fe_goc": dien_san_fe(v, gg), "min": res.get("min", {}).get(v.id),
                          "truoc": lines[k][max(0, v.start - starts[k] - 40):v.start - starts[k]],
                          "ly_do": v.ly_do, "loai": v.loai})
        fields, printed = field_positions(lines, spec)
        truths = {f["id"]: f for f in spec["fields"]}
        line_boxes = _line_boxes(trang)
        anc = anchors(lines, spec, fields)
        anchor_lines = set(anc.values())
        order = {item["field"]: t for t, item in enumerate(spec["dong_mau"]) if item["field"] is not None}
        by_line: dict[int, list[dict]] = {}
        used: set[int] = set()
        for f in fields:
            by_line.setdefault(f["line"], []).append(f)
        for f in spec["fields"]:
            loc = next((x for x in fields if x["id"] == f["id"]), None)
            if loc is not None:
                hits = [r for r in found if r["k"] == loc["line"] and r["e"] > loc["end"]]
                leaked_text = "" if hits else after_label(lines[loc["line"]], loc["end"])
            else:
                t = order.get(f["id"])
                hits = []
                if t is not None:
                    prev = [anc[u] for u in range(t - 1, -1, -1) if u in anc][:1]
                    nxt = [anc[u] for u in range(t + 1, len(spec["dong_mau"])) if u in anc][:1]
                    lo = line_boxes[prev[0]][3] if prev else -1
                    hi = line_boxes[nxt[0]][1] if nxt else float("inf")
                    hits = [r for r in found if lo <= (r["v"].box[1] + r["v"].box[3]) / 2 <= hi
                            and r["k"] not in anchor_lines]
                leaked_text = None
            used.update(id(r) for r in hits)
            truth = truths[f["id"]]["truth"]
            row = {"page": pid, "source": source, "writer": spec["writer"], "id": f["id"], "kind": f["kind"],
                   "type": f["type"], "located": loc is not None, "detected": bool(hits),
                   "leaked_text": leaked_text, "truth": truth,
                   "prefill_be": [r["be"] for r in hits if r["be"]], "prefill_fe": [r["fe"] for r in hits if r["fe"]],
                   "prefill_fe_goc": [r["fe_goc"] for r in hits if r["fe_goc"]],
                   "hits": [{"fe": r["fe"], "min": r["min"], "truoc": r["truoc"], "ly_do": r["ly_do"], "loai": r["loai"],
                             "chu_ocr": chu_ocr_fe(r["v"]), "goi_y": (r["g"] or {}).get("chu_may_doc"), "be": r["be"],
                             "nhan": getattr(r["v"], "nhan", "")} for r in hits]}
            if hits:
                row["cer_tess"] = min(cer(chu_ocr_fe(r["v"]), truth) for r in hits)
                sugg = [r["g"]["chu_may_doc"] for r in hits if r["g"]]
                row["cer_goi_y"] = min((cer(s, truth) for s in sugg), default=None)
                sugg_goc = [r["gg"]["chu_may_doc"] for r in hits if r["gg"]]
                row["cer_goi_y_goc"] = min((cer(s, truth) for s in sugg_goc), default=None)
                # Thấy khi bật cờ: gợi ý nếu vùng có, không thì chữ Tesseract (như browser_suggest của P-030).
                row["cer_bat_co"] = min(cer(r["g"]["chu_may_doc"] if r["g"] else chu_ocr_fe(r["v"]), truth) for r in hits)
            rows.append(row)
        printed_lines = {p["line"] for p in printed}
        extra["pages"] += 1
        extra["total"] += len(found)
        for r in found:
            fs = by_line.get(r["k"])
            if fs and any(r["e"] > f["end"] for f in fs):
                continue
            if fs:
                extra["in_label"] += 1
            elif r["k"] in printed_lines:
                extra["on_printed"] += 1
            elif id(r) not in used:
                extra["other"] += 1
            if id(r) not in used and r["fe"]:
                outside_prefill.append({"page": f"{pid}_{source}", "value": r["fe"], "numeric": la_so_fe(r["fe"]),
                                        "min": r["min"], "truoc": r["truoc"]})
        print(f"  {pdf.name}: {len(tl.vung)} vùng, {len(res['goi_y'])} gợi ý, "
              f"đọc {res['t_doc']:.1f}s, gợi ý {res['t_goi_y']:.1f}s", flush=True)
    return {"rows": rows, "extra": extra, "outside_prefill": outside_prefill, "timing": timing}


def summarize(result: dict, writers: Optional[tuple[str, ...]]) -> dict:
    rows = [r for r in result["rows"] if writers is None or r["writer"] in writers]

    def rate(sel, pred) -> dict:
        k = sum(1 for r in sel if pred(r))
        return {"k": k, "n": len(sel), "ci95": wilson(k, len(sel))}

    fe = [r for r in rows if r["kind"] in ("fill", "edit")]
    so = [r for r in fe if r["type"] == "so"]
    chu = [r for r in fe if r["type"] == "chu"]
    det_chu = [r for r in chu if r["detected"]]

    def mean(vals):
        vals = [v for v in vals if v is not None]
        return statistics.mean(vals) if vals else None

    def prefill_stats(field: str) -> dict:
        pre = [r for r in det_chu if r[field]]
        exact = [r for r in pre if any(key(p) == key(r["truth"]) for p in r[field])]
        return {"o_chu_dien_san": len(pre), "dung_hoan_toan": len(exact),
                "cer_trung_vi": statistics.median(min(cer(p, r["truth"]) for p in r[field]) for r in pre) if pre else None}

    return {
        "recall": {
            "fill+edit": rate(fe, lambda r: r["detected"]),
            "fill+edit/số": rate(so, lambda r: r["detected"]),
            "fill+edit/chữ": rate(chu, lambda r: r["detected"]),
            "fill/scan": rate([r for r in fe if r["kind"] == "fill" and r["source"] == "scan"], lambda r: r["detected"]),
            "fill/phone": rate([r for r in fe if r["kind"] == "fill" and r["source"] == "phone"], lambda r: r["detected"]),
            "edit": rate([r for r in fe if r["kind"] == "edit"], lambda r: r["detected"]),
            "margin": rate([r for r in rows if r["kind"] == "margin"], lambda r: r["detected"]),
        },
        "lot": {
            "o_khong_co_vung": sum(1 for r in rows if not r["detected"]),
            "trong_do_fill_edit": sum(1 for r in fe if not r["detected"]),
            "co_chu_ocr_vao_van_ban": sum(1 for r in rows if not r["detected"] and r["leaked_text"]),
            "dong_nhan_bi_mat": sum(1 for r in rows if not r["detected"] and r["leaked_text"] is None),
            "o_so_khong_co_vung": sum(1 for r in so if not r["detected"]),
        },
        "o_so_dien_san": {
            "backend": sum(1 for r in so if r["prefill_be"]),
            "trinh_duyet": sum(1 for r in so if r["prefill_fe"]),
            "trinh_duyet_anh_goc": sum(1 for r in so if r["prefill_fe_goc"]),
            "trinh_duyet_dong_nhan": sum(1 for r in so if r["prefill_fe"] and r["located"]),
            "trinh_duyet_theo_vi_tri": sum(1 for r in so if r["prefill_fe"] and not r["located"]),
            "chi_tiet": [{"o": f"{r['page']}_{r['source']}#{r['id']}", "be": r["prefill_be"], "fe": r["prefill_fe"]}
                         for r in so if r["prefill_be"] or r["prefill_fe"]],
        },
        "o_chu": {
            "phat_hien": len(det_chu),
            "cer_tesseract": mean(r.get("cer_tess") for r in det_chu),
            "cer_goi_y": mean(r.get("cer_goi_y") for r in det_chu),
            "cer_goi_y_anh_goc": mean(r.get("cer_goi_y_goc") for r in det_chu),
            "cer_bat_co": mean(r.get("cer_bat_co") for r in det_chu),
            "dien_san": prefill_stats("prefill_fe"),
            "dien_san_anh_goc": prefill_stats("prefill_fe_goc"),
        },
    }


def _pct(d: dict) -> str:
    return f"{100 * d['k'] / d['n']:.1f}% ({d['k']}/{d['n']})" if d["n"] else "–"


def _f(x: Optional[float]) -> str:
    return "–" if x is None else f"{100 * x:.0f}%"


def render_md(result: dict, sums: dict[str, dict], suggest: bool) -> str:
    cols = list(sums)
    out = ["| | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]

    def row(label, fn):
        out.append(f"| {label} | " + " | ".join(fn(sums[c]) for c in cols) + " |")

    for k in ("fill+edit", "fill+edit/số", "fill+edit/chữ", "fill/scan", "fill/phone", "edit", "margin"):
        row(f"Recall vùng {k}", lambda s, k=k: _pct(s["recall"][k]))
    row("Ô viết tay không có vùng (lọt), mọi ô", lambda s: str(s["lot"]["o_khong_co_vung"]))
    row("… trong đó fill/edit", lambda s: str(s["lot"]["trong_do_fill_edit"]))
    row("… có chữ Tesseract đi vào văn bản như chữ in", lambda s: str(s["lot"]["co_chu_ocr_vao_van_ban"]))
    row("… không định vị được dòng nhãn (Tesseract bỏ cả dòng)", lambda s: str(s["lot"]["dong_nhan_bi_mat"]))
    row("Ô số bị điền sẵn (backend)", lambda s: str(s["o_so_dien_san"]["backend"]))
    row("Ô số bị điền sẵn (sau luật trình duyệt)", lambda s: str(s["o_so_dien_san"]["trinh_duyet"]))
    row("… ô tìm được dòng nhãn / ô ghép theo vị trí", lambda s: f'{s["o_so_dien_san"]["trinh_duyet_dong_nhan"]} / '
        f'{s["o_so_dien_san"]["trinh_duyet_theo_vi_tri"]}')
    if suggest:
        row("Ô chữ có vùng", lambda s: str(s["o_chu"]["phat_hien"]))
        row("Ô chữ được điền sẵn", lambda s: str(s["o_chu"]["dien_san"]["o_chu_dien_san"]))
        row("… điền sẵn đúng hoàn toàn", lambda s: str(s["o_chu"]["dien_san"]["dung_hoan_toan"]))
        row("… CER trung vị của giá trị điền sẵn", lambda s: _f(s["o_chu"]["dien_san"]["cer_trung_vi"]))
        row("CER ô chữ: chữ Tesseract (tắt cờ, chỉ để tham khảo)", lambda s: _f(s["o_chu"]["cer_tesseract"]))
        row("CER ô chữ: bật cờ (gợi ý, không có thì chữ Tesseract)", lambda s: _f(s["o_chu"]["cer_bat_co"]))
        row("CER ô chữ: gợi ý trên ảnh cắt JPEG (sản phẩm)", lambda s: _f(s["o_chu"]["cer_goi_y"]))
        row("CER ô chữ: gợi ý trên ảnh trang gốc (đối chứng)", lambda s: _f(s["o_chu"]["cer_goi_y_anh_goc"]))
    e = result["extra"]
    out += ["", f"Vùng: {e['total']} trên {e['pages']} trang ({e['total'] / e['pages']:.1f}/trang); báo nhầm (trong nhãn in "
            f"của dòng ô {e['in_label']}, trên dòng chỉ có chữ in {e['on_printed']}) = "
            f"{(e['in_label'] + e['on_printed']) / e['pages']:.2f}/trang; vùng trên dòng khác (chữ ký, số trang, chữ viết thêm) "
            f"{e['other']} ({e['other'] / e['pages']:.1f}/trang)."]
    if suggest:
        op = result["outside_prefill"]
        t = result["timing"]
        out += [f"Vùng ngoài ô đáp án được điền sẵn: {len(op)} (có dạng số: {sum(p['numeric'] for p in op)}).",
                f"Thời gian: đọc + phát hiện {statistics.mean(t['doc']):.1f} s/trang; gợi ý {sum(t['goi_y']):.0f} s cho "
                f"{t['n_goi_y']} vùng ({1000 * sum(t['goi_y']) / max(1, t['n_goi_y']):.0f} ms/vùng)."]
    else:
        out += [f"Thời gian: đọc + phát hiện {statistics.mean(result['timing']['doc']):.1f} s/trang."]
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdfs", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--md", type=Path)
    args = ap.parse_args()
    from services.contract_review import flags, vietocr as V

    suggest = flags.on(flags.HANDWRITING_OCR)
    if suggest and not V.san_sang():
        raise SystemExit("bật DOC_REVIEW_HANDWRITING_OCR nhưng model VietOCR chưa sẵn sàng")
    print(f"Gợi ý VietOCR: {'bật' if suggest else 'tắt'}", flush=True)
    result = score(args.pdfs, suggest)
    sums = {"giữ lại W1,W2,W5": summarize(result, GIU_LAI), "cả 24 PDF": summarize(result, None)}
    md = render_md(result, sums, suggest)
    args.out.write_text(json.dumps({"goi_y": suggest, "env": {"VIETOCR_MODEL_DIR": bool(os.environ.get("VIETOCR_MODEL_DIR"))},
                                    "summary": sums, **result}, ensure_ascii=False, default=float), encoding="utf-8")
    if args.md:
        args.md.write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
