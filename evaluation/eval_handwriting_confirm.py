"""Đo màn xác nhận chữ viết tay trước/sau khi đổi cách cắt ảnh và điền sẵn (03-thiet-ke.md mục 9). Không gọi LLM.

Hai bước, để bước chậm chạy song song trong container có Tesseract:

    python evaluation/eval_handwriting_confirm.py doc --ma <thư mục mã> --ra <thư mục> a.pdf b.pdf ...
        Đi đúng đường sản phẩm: handwriting.doc_tai_lieu (Tesseract `vie`) → handwriting.goi_y (VietOCR ONNX trên ảnh cắt).
        `--ma` trỏ tới bản mã cần đo (mặc định: repo này), để đo bản cũ bằng cùng một bộ chấm.
    python evaluation/eval_handwriting_confirm.py cham --ma <thư mục mã> --vao <thư mục> --out kq.json [--soat soat.json]
        Ghép vùng với đáp án (đúng cách của eval_handwriting_flow.score) và in bảng. `--soat`: số ảnh cắt nhiều dòng và mất nét
        đếm bằng mắt trên ảnh ghép, chép vào bảng (không đo tự động được: đáp án không có toạ độ nét).

Kiểm tra chéo nằm ở trình duyệt (frontend/src/lib/kiem-tra-cheo.ts). `cham` gọi đúng file đó qua node ≥ 22.18
(`evaluation/kiem_tra_cheo.mjs`); không có node thì để trống cột đó.

File ra có chữ đọc được và ảnh cắt (dữ liệu bịa): để ngoài git.
"""
from __future__ import annotations

import argparse
import json
import pickle
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent


def doc(ma: Path, ra: Path, pdfs: list[Path]) -> None:
    sys.path.insert(0, str(ma))
    from services.contract_review import handwriting as H, ocr_regions as R, vietocr as V

    ra.mkdir(parents=True, exist_ok=True)
    V.load()
    R.tesseract_san_sang()
    goc = R.phan_tich_anh
    for p in pdfs:
        trang: list = []

        def spy(img, ng=R.NguongVung(), ocr=None):
            page = goc(img, ng, ocr=ocr)
            trang.append(page)
            return page

        R.phan_tich_anh = spy
        t0 = time.perf_counter()
        try:
            tl = H.doc_tai_lieu(p.read_bytes(), p.name, "application/pdf")
        finally:
            R.phan_tich_anh = goc
        t1 = time.perf_counter()
        g = H.goi_y({"vung": tl.vung, "anh": tl.anh, "khung": tl.khung_vietocr})
        t2 = time.perf_counter()
        pg = trang[0]
        d = {"ten": p.stem, "text": tl.text, "vung": [vars(v) for v in tl.vung], "anh": tl.anh, "goi_y": g,
             "rong": pg.rong, "cao": pg.cao, "dong": [[vars(w) for w in ln] for ln in pg.dong], "t_doc": t1 - t0, "t_goi_y": t2 - t1}
        (ra / f"{p.stem}.pkl").write_bytes(pickle.dumps(d))
        print(f"{p.stem}: {len(tl.vung)} vùng, {len(g)} gợi ý, {t1 - t0:.1f}s + {t2 - t1:.1f}s", flush=True)


def cham(ma: Path, vao: Path) -> dict[str, Any]:
    sys.path[:0] = [str(HERE), str(ma)]
    import eval_handwriting_flow as F
    from services.contract_review import ocr_regions as R

    ds = {p.stem: pickle.loads(p.read_bytes()) for p in vao.glob("*.pkl")}

    def tu_pkl(pdf: Path, suggest: bool) -> dict[str, Any]:
        d = ds[pdf.stem]
        tr = R.TrangOCR([[R.Tu(**w) for w in ln] for ln in d["dong"]], d["rong"], d["cao"])
        lines, _ = R.page_lines(tr)
        if d["text"] != "\n".join(lines):
            raise RuntimeError(f"{pdf.name}: văn bản ghép lệch dòng OCR")
        tl = type("TL", (), {"vung": [R.Vung(**v) for v in d["vung"]], "text": d["text"]})
        return {"tl": tl, "trang": tr, "lines": lines, "t_doc": d["t_doc"], "t_goi_y": d["t_goi_y"], "goi_y": d["goi_y"], "goi_y_goc": {}}

    class ThuMuc:
        def glob(self, _):
            return [Path(t + ".pdf") for t in ds if t.startswith("trang-")]

    F.run_pdf = tu_pkl
    kq = F.score(ThuMuc(), True)                                   # type: ignore[arg-type]
    nhan = {}
    for t, d in ds.items():
        for v in d["vung"]:
            nhan[(t, v["start"])] = v.get("nhan") or ""
    tu = {t: (sum(1 for ln in d["dong"] for w in ln if w["nguon"] == "ocr"),
              sum(1 for ln in d["dong"] for w in ln if w["nguon"] == "ocr" and (w["conf"] or 0) >= 0.6)) for t, d in ds.items()}
    return {**kq, "tu": tu, "vung": {t: len(d["vung"]) for t, d in ds.items()},
            "t": {t: (d["t_doc"], d["t_goi_y"]) for t, d in ds.items()}, "key": F.key}


def kiem_cheo(rows: list[dict]) -> bool:
    """Gắn `canh_bao` cho từng giá trị máy đọc bằng đúng mã của trình duyệt."""
    vao = [[{"nhan": h.get("nhan") or r["label"], "chu": h["goi_y"] or ""} for h in r["hits"]] for r in rows]
    try:
        p = subprocess.run(["node", str(HERE / "kiem_tra_cheo.mjs")], input=json.dumps(vao), capture_output=True, text=True,
                           encoding="utf-8", timeout=60)
        ra = json.loads(p.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return False
    for r, cs in zip(rows, ra):
        for h, c in zip(r["hits"], cs):
            h["canh_bao"] = c
    return True


def bang(kq: dict[str, Any], soat: dict | None) -> tuple[str, dict]:
    key = kq["key"]
    forms = json.loads((HERE / "data" / "handwriting_forms_p030.json").read_text(encoding="utf-8"))["trang"]
    rows = kq["rows"]
    for r in rows:
        r["label"] = next(f["label"] for f in forms[r["page"]]["fields"] if f["id"] == r["id"]) if r["kind"] != "margin" else ""
    co_node = kiem_cheo(rows)
    fe = [r for r in rows if r["kind"] in ("fill", "edit")]
    n_trang = kq["extra"]["pages"]
    out: dict[str, Any] = {}

    def them(ten, k, n=None):
        out[ten] = (k, n)

    p30 = [t for t in kq["tu"] if t.startswith("trang-")]
    for t in ("p03_phone", "CamScanner_trang_03"):
        if t in kq["tu"]:
            them(f"Số từ Tesseract đọc được, {t} (tin cậy ≥ 0,6)", f"{kq['tu'][t][0]} ({kq['tu'][t][1]})")
    them("Số từ tin cậy ≥ 0,6, trung bình 24 trang", round(statistics.mean(kq["tu"][t][1] for t in p30), 1))
    them("Tìm ra ô viết tay (điền + sửa)", sum(r["detected"] for r in fe), len(fe))
    for ty, ten in (("so", "ô số"), ("chu", "ô chữ")):
        them(f"… {ten}", sum(r["detected"] for r in fe if r["type"] == ty), sum(r["type"] == ty for r in fe))
    mg = [r for r in rows if r["kind"] == "margin"]
    them("Tìm ra chữ viết thêm", sum(r["detected"] for r in mg), len(mg))
    e = kq["extra"]
    them("Vùng mỗi trang", round(e["total"] / n_trang, 1))
    them("Vùng nhầm mỗi trang (nhãn in, dòng chỉ có chữ in)", round((e["in_label"] + e["on_printed"]) / n_trang, 2))
    them("Vùng khác mỗi trang (nét gạch, chữ ký, số trang)", round(e["other"] / n_trang, 2))
    for k, ten in (("nhieu_dong", "Ảnh cắt có hơn một dòng (soát bằng mắt)"), ("mat_net", "Ảnh cắt mất dấu, mất nét (soát bằng mắt)")):
        if soat:
            them(ten, soat[k], soat["tong"])
    sai_lot = []
    for ty, ten in (("so", "số"), ("chu", "chữ")):
        co = [r for r in fe if r["type"] == ty and r["detected"]]
        dien = [r for r in co if any(h["be"] for h in r["hits"])]
        dung = [r for r in dien if any(key(h["be"]) == key(r["truth"]) for h in r["hits"] if h["be"])]
        may = [r for r in co if any(h["goi_y"] and key(h["goi_y"]) == key(r["truth"]) for h in r["hits"])]
        them(f"Máy đọc đúng hoàn toàn, ô {ten} (trên ô tìm ra)", len(may), len(co))
        them(f"Ô {ten} được điền sẵn", len(dien), len(co))
        them(f"Ô {ten} điền sẵn đúng hoàn toàn", len(dung), len(dien))
        sai = [r for r in dien if r not in dung]
        if co_node:
            lot = [r for r in sai if not any(h.get("canh_bao") for h in r["hits"] if h["be"])]
            them(f"Ô {ten} điền sẵn sai mà kiểm tra chéo không báo", len(lot), len(sai))
            them(f"Ô {ten} điền sẵn đúng mà vẫn báo", sum(1 for r in dung if any(h.get("canh_bao") for h in r["hits"] if h["be"] and key(h["be"]) == key(r["truth"]))), len(dung))
            sai_lot += [{"o": f"{r['page']}_{r['source']}#{r['id']}", "dung": r["truth"], "may": [h["be"] for h in r["hits"] if h["be"]]} for r in lot]
    them("Đọc + tìm vùng, giây mỗi trang", round(statistics.mean(t[0] for t in kq["t"].values()), 1))
    them("Đọc chữ tay, giây mỗi trang", round(statistics.mean(t[1] for t in kq["t"].values()), 1))
    fmt = lambda v: f"{v[0]}" if v[1] is None else f"{v[0]}/{v[1]} ({100 * v[0] / max(1, v[1]):.1f}%)"   # noqa: E731
    return "\n".join(f"| {k} | {fmt(v)} |" for k, v in out.items()), {"so_lieu": out, "sai_lot": sai_lot}


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="viec", required=True)
    a = sub.add_parser("doc")
    a.add_argument("--ma", type=Path, default=HERE.parent)
    a.add_argument("--ra", type=Path, required=True)
    a.add_argument("pdfs", nargs="+", type=Path)
    b = sub.add_parser("cham")
    b.add_argument("--ma", type=Path, default=HERE.parent)
    b.add_argument("--vao", type=Path, required=True)
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--soat", type=Path)
    x = ap.parse_args()
    if x.viec == "doc":
        return doc(x.ma, x.ra, x.pdfs)
    kq = cham(x.ma, x.vao)
    md, so = bang(kq, json.loads(x.soat.read_text(encoding="utf-8")) if x.soat else None)
    x.out.write_text(json.dumps({**so, "rows": kq["rows"]}, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
