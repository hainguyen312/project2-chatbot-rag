"""Đo bước phát hiện vùng viết tay (bước 4b mục 2a) với từng engine OCR chữ in trên server.

Bộ đo: 24 PDF thật của P-030 (12 trang mẫu × scan CamScanner / ảnh chụp điện thoại, 5 người viết), đáp án bán tổng hợp
`evaluation/data/handwriting_forms_p030.json` (xuất từ P-030 eval/ocr/forms, giá trị bịa). Ảnh/PDF không nằm trong repo:
truyền thư mục bằng `--pdfs`.

Cách chấm giống P-030 `frontend/src/lib/handwriting/real.bench.test.ts` + `eval/ocr/bench.py`:
- vị trí ô = dòng OCR khớp nhãn in của ô nhất (chi phí sửa ≤ 0,4 độ dài nhãn), mỗi dòng chỉ thuộc một ô;
- ô "được phát hiện" nếu có vùng trên dòng đó kết thúc sau nhãn;
- báo nhầm: vùng nằm hẳn trong nhãn in của dòng ô, hoặc trên dòng chỉ có chữ in (tiêu đề, tên Điều...);
- vùng trên dòng khác (số trang, chữ ký, chữ viết thêm) đếm riêng, chưa kết luận.

Chạy (trong môi trường có engine; không gọi mạng, không gọi LLM):
    python evaluation/eval_handwriting_regions.py --pdfs <thư mục PDF> --engine tesseract --width 1190 --out kq.json
Không ghi chữ OCR vào log; file kết quả có chữ OCR của vùng (dữ liệu bịa) để soát lỗi.
"""
from __future__ import annotations

import argparse
import io
import json
import math
import re
import statistics
import subprocess
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any, Callable, Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.contract_review import ocr_regions as R  # noqa: E402

FORMS = Path(__file__).parent / "data" / "handwriting_forms_p030.json"
MAX_LABEL_COST = 0.4
GIU_LAI = ("W1", "W2", "W5")   # P-030 dùng W3, W4 chọn checkpoint VietOCR
_QUOTES = dict.fromkeys(map(ord, "\"'“”‘’„‟`´"), None)


# ---------- Ghép nhãn (P-030 eval/ocr/bench.py) ----------

def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text).translate(_QUOTES).casefold()
    return re.sub(r"\s+", " ", text).strip()


def _approx_prefix(target: str, line: str) -> tuple[int, int]:
    previous = [0] * (len(line) + 1)
    for i, t in enumerate(target, 1):
        current = [i]
        for j, c in enumerate(line, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (t != c)))
        previous = current
    cost = min(previous)
    return cost, previous.index(cost)


def best_match(lines: Sequence[str], target: str) -> Optional[tuple[float, int, int]]:
    best = None
    for index, line in enumerate(lines):
        if len(line) < len(target) // 2:
            continue
        cost, end = _approx_prefix(target, line)
        ratio = cost / len(target)
        if best is None or ratio < best[0]:
            best = (ratio, index, end)
    return best


def one_field_per_line(entries: list[dict]) -> list[dict]:
    best: dict[int, dict] = {}
    for e in entries:
        held = best.get(e["line"])
        if held is None or e["cost"] < held["cost"]:
            best[e["line"]] = e
    return [e for e in entries if best[e["line"]] is e]


def field_positions(lines: Sequence[str], spec: dict) -> tuple[list[dict], list[dict]]:
    lowered = [c.lower() for c in lines]
    if any(len(a) != len(b) for a, b in zip(lines, lowered)):
        raise ValueError("hạ chữ thường làm đổi độ dài dòng")
    entries = []
    for f in spec["fields"]:
        m = best_match(lowered, R.clean_line(f["label"]).lower())
        if m is not None and m[0] <= MAX_LABEL_COST:
            entries.append({"id": f["id"], "kind": f["kind"], "type": f["type"], "line": m[1], "end": m[2], "cost": m[0]})
    printed = []
    for text in spec["printed"]:
        m = best_match(lowered, R.clean_line(text).lower())
        if m is not None and m[0] <= MAX_LABEL_COST:
            printed.append({"line": m[1], "cost": m[0]})
    return one_field_per_line(entries), printed


# ---------- Engine ----------

def render(pdf_path: Path, width: int):
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(str(pdf_path))
    try:
        page = pdf[0]
        img = page.render(scale=width / page.get_width()).to_pil().convert("RGB")
    finally:
        pdf.close()
    return img


def ocr_tesseract(img, psm: int = 3) -> list[list[R.Tu]]:
    buf = io.BytesIO()
    img.save(buf, "PNG")
    out = subprocess.run(["tesseract", "stdin", "stdout", "-l", "vie", "--psm", str(psm), "tsv"],
                         input=buf.getvalue(), capture_output=True, check=True).stdout.decode("utf-8")
    lines: dict[tuple, list[R.Tu]] = {}
    for row in out.splitlines()[1:]:
        c = row.split("\t")
        if len(c) < 12 or c[0] != "5" or not c[11].strip():
            continue
        x, y, w, h, conf = int(c[6]), int(c[7]), int(c[8]), int(c[9]), float(c[10])
        lines.setdefault((c[1], c[2], c[3], c[4]), []).append(
            R.Tu(c[11], (x, y, x + w, y + h), None if conf < 0 else conf / 100))
    return list(lines.values())


_PADDLE = None


def ocr_paddle(img) -> list[list[R.Tu]]:
    """PaddleOCR 3.x: một dòng một khung + một điểm; tách từ bằng `return_word_box` (khung từ, điểm của dòng)."""
    import numpy as np

    global _PADDLE
    if _PADDLE is None:
        from paddleocr import PaddleOCR

        _PADDLE = PaddleOCR(lang="vi", use_doc_orientation_classify=False, use_doc_unwarping=False,
                            use_textline_orientation=False, return_word_box=True,
                            enable_mkldnn=False)  # paddle 3.3 + oneDNN: lỗi PIR ConvertPirAttribute2RuntimeAttribute
    res = _PADDLE.predict(np.array(img)[:, :, ::-1].copy())[0]
    words_all = res.get("text_word") or []
    boxes_all = res.get("text_word_region") or []
    out: list[list[R.Tu]] = []
    order = sorted(range(len(res["rec_texts"])), key=lambda i: (res["rec_boxes"][i][1], res["rec_boxes"][i][0]))
    for i in order:
        score = float(res["rec_scores"][i])
        words = words_all[i] if i < len(words_all) else None
        wboxes = boxes_all[i] if i < len(boxes_all) else None
        tus: list[R.Tu] = []
        if words is not None and wboxes is not None and len(words) == len(wboxes):
            # Token là ký tự đơn hoặc cụm ("p01", " ("); dấu cách trong token tách từ.
            cur: list = ["", None]

            def flush() -> None:
                if cur[0]:
                    tus.append(R.Tu(cur[0], cur[1], score))
                cur[0], cur[1] = "", None

            for t, b in zip(words, wboxes):
                if t[:1].isspace():
                    flush()
                core = t.strip()
                if core:
                    pts = np.array(b, dtype=float).reshape(-1, 2)
                    bb = (pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max())
                    cur[0] += core
                    cur[1] = bb if cur[1] is None else R._union(cur[1], bb)
                if t[-1:].isspace() or (core and " " in core):
                    flush()
            flush()
        if not tus:
            x0, y0, x1, y1 = (float(v) for v in res["rec_boxes"][i])
            tus = [R.Tu(res["rec_texts"][i], (x0, y0, x1, y1), score)]
        out.append(tus)
    return out


ENGINES: dict[str, Callable] = {"tesseract": ocr_tesseract, "paddle": ocr_paddle}


# ---------- Đo ----------

def wilson(k: int, n: int) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    z, p = 1.96, k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [max(0.0, (c - m) / d), min(1.0, (c + m) / d)]


def page_id(name: str) -> tuple[str, str]:
    m = re.match(r"trang-(\d+)-(scan|anh)", name)
    if not m:
        raise ValueError(name)
    return f"p{m.group(1)}", "scan" if m.group(2) == "scan" else "phone"


def ocr_all(pdfs: Path, engine: str, width: int) -> list[dict]:
    fn = ENGINES[engine]
    pages = []
    for pdf in sorted(pdfs.glob("trang-*.pdf")):
        img = render(pdf, width)
        t0 = time.perf_counter()
        dong = fn(img)
        dt = time.perf_counter() - t0
        t1 = time.perf_counter()
        ng = R.NguongVung()
        rgb = __import__("numpy").asarray(img)
        ink = R.mat_na_muc(rgb, ng)
        for line in dong:
            for w in line:
                w.colored = R.ty_le_muc_mau(rgb, w.box) >= ng.ty_le_muc_mau
                w.gach = not R.is_leader(R.clean_line(w.text)) and R.co_gach(ink, w.box, ng)
        muc = R.vung_muc_chua_doc(ink, dong, ng)
        dt_px = time.perf_counter() - t1
        pid, source = page_id(pdf.stem)
        pages.append({"name": f"{pid}_{source}", "page": pid, "source": source, "seconds": dt, "seconds_px": dt_px,
                      "width": img.width, "height": img.height, "dong": dong, "muc": muc})
        print(f"  {pdf.name}: OCR {dt:.1f}s, điểm ảnh {dt_px:.1f}s, {len(dong)} dòng, {len(muc)} cụm mực chưa đọc", flush=True)
    return pages


def _line_boxes(trang: R.TrangOCR) -> list[R.Box]:
    _, runs = R.page_lines(trang)
    out = []
    for ln in runs:
        b = ln[0].box if ln else (0, 0, 0, 0)
        for r in ln[1:]:
            b = R._union(b, r.box)
        out.append(b)
    return out


def anchors(lines: Sequence[str], spec: dict, fields: list[dict]) -> dict[int, int]:
    """Chỉ số dòng mẫu → chỉ số dòng OCR, cho mọi dòng mẫu tìm thấy (ô đã định vị + dòng chữ in khớp nhãn)."""
    lowered = [c.lower() for c in lines]
    by_field = {f["id"]: f["line"] for f in fields}
    out = {}
    for t, item in enumerate(spec["dong_mau"]):
        if item["field"] is not None:
            if item["field"] in by_field:
                out[t] = by_field[item["field"]]
            continue
        m = best_match(lowered, R.clean_line(item["text"]).lower())
        if m is not None and m[0] <= MAX_LABEL_COST:
            out[t] = m[1]
    return out


def measure(pages: list[dict], forms: dict, ng: R.NguongVung, ink: bool, gach: bool = False, muc: bool = False) -> dict:
    rows, false_alarms = [], []
    tally = {"total": 0, "in_field": 0, "in_label": 0, "on_printed": 0, "other": 0}
    printed_found = printed_hit = 0
    located = expected = 0
    printed_cost: list[float] = []
    for pg in pages:
        spec = forms["trang"][pg["page"]]
        writer = spec["writer"]
        dong = [[R.Tu(w.text, w.box, w.conf, w.colored and ink, w.gach and gach) for w in ln] for ln in pg["dong"]]
        if muc:
            dong = R.chen_vung_muc(dong, pg.get("muc", []))
        trang = R.TrangOCR(dong, pg["width"], pg["height"])
        line_boxes = _line_boxes(trang)
        lines, _ = R.page_lines(trang)
        _, regions = R.detect([trang], ng)
        starts, off = [], 0
        for ln in lines:
            starts.append(off)
            off += len(ln) + 1
        found = []
        for r in regions:
            k = max(i for i, s in enumerate(starts) if s <= r.start)
            found.append({"k": k, "s": r.start - starts[k], "e": r.end - starts[k], "reasons": r.ly_do, "text": r.chu_ocr})
        fields, printed = field_positions(lines, spec)
        expected += len(spec["fields"])
        located += len(fields)
        field_lines: dict[int, list[dict]] = {}
        for f in fields:
            field_lines.setdefault(f["line"], []).append(f)
            hits = [r for r in found if r["k"] == f["line"] and r["e"] > f["end"]]
            rows.append({"page": pg["page"], "source": pg["source"], "writer": writer, "id": f["id"], "kind": f["kind"],
                         "type": f["type"], "detected": bool(hits),
                         "reasons": sorted({x for r in hits for x in r["reasons"]})})
        got = {f["id"] for f in fields}
        anc = anchors(lines, spec, fields)
        order = {item["field"]: t for t, item in enumerate(spec["dong_mau"]) if item["field"] is not None}
        for f in spec["fields"]:
            if f["id"] in got:
                continue
            # Không tìm được dòng nhãn. Ghi chú lề: neo theo dòng Điều. Còn lại: neo theo vị trí trong mẫu.
            # "Phát hiện theo vị trí" = có vùng nằm (theo y) giữa hai dòng mẫu lân cận đã tìm thấy, không nằm trên chúng.
            t = order.get(f["id"])
            pos_hit = False
            if t is not None:
                prev = [anc[u] for u in range(t - 1, -1, -1) if u in anc][:1]
                nxt = [anc[u] for u in range(t + 1, len(spec["dong_mau"])) if u in anc][:1]
                lo = line_boxes[prev[0]][3] if prev else -1
                hi = line_boxes[nxt[0]][1] if nxt else math.inf
                anchor_lines = set(anc.values())
                pos_hit = any(lo <= (r.box[1] + r.box[3]) / 2 <= hi and fk["k"] not in anchor_lines
                              for r, fk in zip(regions, found))
            rows.append({"page": pg["page"], "source": pg["source"], "writer": writer, "id": f["id"],
                         "kind": f["kind"], "type": f["type"], "detected": False, "reasons": [], "located": False,
                         "pos_hit": pos_hit})
        printed_lines = {p["line"] for p in printed}
        printed_cost += [p["cost"] for p in printed]
        printed_found += len(printed)
        printed_hit += sum(1 for k in printed_lines if any(r["k"] == k for r in found))
        tally["total"] += len(found)
        for r in found:
            for x in r["reasons"]:
                tally[f"ly_do:{x}"] = tally.get(f"ly_do:{x}", 0) + 1
            fs = field_lines.get(r["k"])
            if fs and any(r["e"] > f["end"] for f in fs):
                tally["in_field"] += 1
            elif fs:
                tally["in_label"] += 1
                false_alarms.append({"page": pg["name"], "where": "nhãn in của dòng ô", "text": r["text"], "reasons": r["reasons"]})
            elif r["k"] in printed_lines:
                tally["on_printed"] += 1
                false_alarms.append({"page": pg["name"], "where": "dòng chỉ có chữ in", "text": r["text"], "reasons": r["reasons"]})
            else:
                tally["other"] += 1
                if "khong_doc_duoc" in r["reasons"]:
                    tally["other_khong_doc_duoc"] = tally.get("other_khong_doc_duoc", 0) + 1

    def grp(pred) -> dict:
        allr = [r for r in rows if pred(r)]
        sub = [r for r in allr if r.get("located", True)]
        k = sum(r["detected"] for r in sub)
        kp = k + sum(1 for r in allr if r.get("pos_hit"))
        return {"n": len(sub), "detected": k, "rate": k / len(sub) if sub else None, "ci95": wilson(k, len(sub)),
                "n_all": len(allr), "rate_bao_thu": k / len(allr) if allr else None, "ci95_bao_thu": wilson(k, len(allr)),
                "detected_all": kp, "rate_tong": kp / len(allr) if allr else None, "ci95_tong": wilson(kp, len(allr))}

    groups = {
        "tất cả": grp(lambda r: True),
        "fill": grp(lambda r: r["kind"] == "fill"),
        "edit": grp(lambda r: r["kind"] == "edit"),
        "margin": grp(lambda r: r["kind"] == "margin"),
        "fill/scan": grp(lambda r: r["kind"] == "fill" and r["source"] == "scan"),
        "fill/phone": grp(lambda r: r["kind"] == "fill" and r["source"] == "phone"),
        "fill/so": grp(lambda r: r["kind"] == "fill" and r["type"] == "so"),
        "fill/chu": grp(lambda r: r["kind"] == "fill" and r["type"] == "chu"),
        "fill/giữ lại W1,W2,W5": grp(lambda r: r["kind"] == "fill" and r["writer"] in GIU_LAI),
        "tất cả/giữ lại W1,W2,W5": grp(lambda r: r["writer"] in GIU_LAI),
    }
    for w in sorted({forms["trang"][p["page"]]["writer"] for p in pages}):
        groups[f"fill/{w}"] = grp(lambda r, w=w: r["kind"] == "fill" and r["writer"] == w)
    n_pages = len(pages)
    held = [p for p in pages if forms["trang"][p["page"]]["writer"] in GIU_LAI]
    return {
        "groups": groups,
        "located": {"fields": located, "expected": expected},
        "regions": tally,
        "false_alarms_per_page": (tally["in_label"] + tally["on_printed"]) / n_pages if n_pages else None,
        "regions_per_page": tally["total"] / n_pages if n_pages else None,
        "printed_only_lines": {"found": printed_found, "with_region": printed_hit,
                               "rate": printed_hit / printed_found if printed_found else None},
        "printed_line_edit_ratio_mean": statistics.mean(printed_cost) if printed_cost else None,
        "missed_fill": [f"{r['page']}_{r['source']}#{r['id']}" for r in rows
                        if r["kind"] == "fill" and not r["detected"] and r.get("located", True)],
        "unlocated": [f"{r['page']}_{r['source']}#{r['id']}" for r in rows if not r.get("located", True)],
        "pages_heldout": len(held),
        "false_alarms": false_alarms,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdfs", type=Path)
    ap.add_argument("--engine", choices=sorted(ENGINES))
    ap.add_argument("--rescore", type=Path, help="chấm lại từ OCR đã lưu trong một file kết quả (không OCR lại)")
    ap.add_argument("--width", type=int, default=1190, help="bề rộng ảnh render (P-030 prod: 1190 px)")
    ap.add_argument("--conf", type=float, action="append", help="thử thêm ngưỡng tin cậy (mặc định 0,6)")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    forms = json.loads(FORMS.read_text(encoding="utf-8"))
    if args.rescore:
        old = json.loads(args.rescore.read_text(encoding="utf-8"))
        meta = old.get("page_meta", {})
        pages = []
        for name, lines in old["ocr"].items():
            pid, _, source = name.partition("_")
            m = meta.get(name, {})
            pages.append({"name": name, "page": pid, "source": source, "seconds": m.get("seconds"),
                          "width": m.get("width", old["width"]), "height": m.get("height", 0),
                          "dong": [[R.Tu(w["t"], tuple(w["b"]), w["c"], w["ink"], w.get("g", False)) for w in ln]
                                   for ln in lines],
                          "muc": [tuple(b) for b in old.get("muc", {}).get(name, [])]})
        result: dict[str, Any] = {k: old[k] for k in ("engine", "width", "pages", "seconds_per_page")}
        result["runs"] = {}
    else:
        if not (args.pdfs and args.engine):
            ap.error("cần --pdfs và --engine (hoặc --rescore)")
        print(f"OCR {args.engine} @ {args.width}px", flush=True)
        pages = ocr_all(args.pdfs, args.engine, args.width)
        secs = [p["seconds"] for p in pages]
        result = {
            "engine": args.engine, "width": args.width, "pages": len(pages),
            "seconds_per_page": {"mean": statistics.mean(secs), "max": max(secs)},
            "runs": {},
        }
    result["page_meta"] = {p["name"]: {"seconds": p["seconds"], "width": p["width"], "height": p["height"]} for p in pages}
    for conf in [0.6] + [c for c in (args.conf or []) if c != 0.6]:
        ng = R.NguongVung(nguong_tin_cay=conf)
        for name, gach, muc in (("goc", False, False), ("+gach", True, False), ("+muc", False, True), ("day_du", True, True)):
            result["runs"][f"conf={conf} {name}"] = measure(pages, forms, ng, True, gach, muc)
    result["ocr"] = {p["name"]: [[{"t": w.text, "b": [round(v, 1) for v in w.box], "c": w.conf, "ink": w.colored,
                                   "g": w.gach} for w in ln] for ln in p["dong"]] for p in pages}
    result["muc"] = {p["name"]: [[round(v, 1) for v in b] for b in p.get("muc", [])] for p in pages}
    px = [p.get("seconds_px") for p in pages if p.get("seconds_px") is not None]
    if px:
        result["seconds_px_per_page"] = {"mean": statistics.mean(px), "max": max(px)}
    args.out.write_text(json.dumps(result, ensure_ascii=False, default=float), encoding="utf-8")
    for key, run in result["runs"].items():
        g = run["groups"]
        print(f"{key}: recall tất cả {g['tất cả']['detected']}/{g['tất cả']['n']} (bảo thủ /{g['tất cả']['n_all']}), "
              f"fill {g['fill']['rate']:.3f} (bảo thủ {g['fill']['rate_bao_thu']:.3f}, tổng {g['fill']['rate_tong']:.3f}), "
              f"báo nhầm/trang {run['false_alarms_per_page']:.2f}, dòng in bị đánh dấu {run['printed_only_lines']['rate']:.3f}")


if __name__ == "__main__":
    main()
