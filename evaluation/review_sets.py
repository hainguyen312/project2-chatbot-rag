"""Bộ câu hỏi chat trên hợp đồng mẫu và bộ nhận diện từ ô chat (05-eval.md mục 1b; tạo ở bước 1b).

- `evaluation/review_chat/<case_id>.yaml`: câu hỏi trên hợp đồng của chính bộ case rà soát. Bước 4c dùng để chấm chat
  gắn hợp đồng; ở đây chỉ có lược đồ, kiểm tra nhãn và phép tính đáp án của câu `xu_ly_vi_pham`.
- `evaluation/review_intake/<id>.yaml`: văn bản người dùng có thể dán/gửi vào ô chat, nhãn hop_dong | khong_phai |
  doan_ngan. Có hàm chấm một bộ nhận diện bất kỳ (bộ tạm ở trình duyệt của bước 2c, `intake.py` của bước 4d).

Không gọi dịch vụ nào.
    python evaluation/review_sets.py                       # kiểm tra hai bộ
    python evaluation/review_sets.py --intake --detector fe [--out evaluation/results/review_intake_fe_<ts>.json]
        # chấm bộ nhận diện tạm ở trình duyệt (cần Node.js và frontend/node_modules); kết quả hiện ở tab Đánh giá
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Callable, Iterable, Optional

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import review_matching as M  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CHAT_DIR = os.path.join(HERE, "review_chat")
INTAKE_DIR = os.path.join(HERE, "review_intake")

KIEU_CAU_HOI = {"dieu_khoan", "phat_hien", "khong_co_trong_hd", "phap_luat_chung", "co_pii",
                "nhieu_luot", "hai_hop_dong", "goi_lai", "xu_ly_vi_pham"}
CHE_DO_VI_PHAM = {"dan_su", "thuong_mai", "lao_dong"}
# Bước xử lý khi bên kia vi phạm (03-thiet-ke.md mục 16, vi_pham/*.yaml)
BUOC_XU_LY = {"GIU_CHUNG_CU", "VAN_BAN_YEU_CAU_THANH_TOAN", "AP_PHAT_BOI_THUONG", "THUONG_LUONG_HOA_GIAI",
              "KHOI_KIEN_HOAC_TRONG_TAI"}
NHAN_INTAKE = {"hop_dong", "khong_phai", "doan_ngan"}
NGUON_INTAKE = {"chu", "file", "link"}
_DIEU_HEAD = re.compile(r"^\s*Điều\s+(\d+)\s*\.", re.MULTILINE)


def _load_yaml_dir(d: str) -> list[dict]:
    out = []
    for name in sorted(os.listdir(d)):
        if name.endswith(".yaml"):
            with open(os.path.join(d, name), encoding="utf-8") as fh:
                x = yaml.safe_load(fh) or {}
            x["_file"] = name[:-5]
            out.append(x)
    return out


def dieu_trong_hop_dong(text: str) -> set[int]:
    """Số các Điều có dòng tiêu đề "Điều N." trong hợp đồng."""
    return {int(n) for n in _DIEU_HEAD.findall(text or "")}


# ------------------------------------------------------------------ xử lý vi phạm: đáp án tính bằng code
def _dong(x: Decimal) -> int:
    return int(x.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def so_lieu_vi_pham(hom_nay: Any, du_kien: dict) -> dict[str, int]:
    """Đáp án số liệu của câu `xu_ly_vi_pham` từ dữ kiện đã ghi trong nhãn.

    so_ngay_cham = hôm nay − hạn (hạn là ngày cuối cùng còn đúng hạn); số tiền = so_tien_cham (hoặc gia_tri_vi_pham:
    giá trị phần nghĩa vụ bị vi phạm) − da_tra; tien_phat = số tiền × tỉ lệ phạt; lai_cham_tra = số tiền × lãi suất năm
    × số ngày / 365; hai_thang_luong = 2 × luong_thang. Tiền làm tròn đến đồng (nửa lên). Viết độc lập với
    services/contract_review/breach.py để làm đáp án cho nó."""
    out: dict[str, int] = {}
    d = None
    if du_kien.get("han"):
        d = (date.fromisoformat(str(hom_nay)) - date.fromisoformat(str(du_kien["han"]))).days
        out["so_ngay_cham"] = d
    goc = du_kien.get("so_tien_cham", du_kien.get("gia_tri_vi_pham"))
    if goc is not None:
        tien = Decimal(int(goc)) - Decimal(int(du_kien.get("da_tra") or 0))
        if du_kien.get("ti_le_phat") is not None:
            out["tien_phat"] = _dong(tien * Decimal(str(du_kien["ti_le_phat"])) / 100)
        if du_kien.get("lai_suat_nam") is not None:
            if d is None:
                raise ValueError("lai_suat_nam cần han")
            out["lai_cham_tra"] = _dong(tien * Decimal(str(du_kien["lai_suat_nam"])) / 100 * d / 365)
    if du_kien.get("luong_thang") is not None:
        out["hai_thang_luong"] = 2 * int(du_kien["luong_thang"])
    return out


# ------------------------------------------------------------------ bộ câu hỏi chat
def load_chat_sets(d: str = CHAT_DIR) -> list[dict]:
    return _load_yaml_dir(d)


def _check_dieu(w: str, dieu: Any, have: set[int], errs: list[str]) -> None:
    if not dieu or not isinstance(dieu, list):
        errs.append(f"{w}: cần dieu_mong_doi (danh sách 'Điều N')")
        return
    for x in dieu:
        n = M.dieu_so(x)
        if n is None or n not in have:
            errs.append(f"{w}: {x!r} không có trong hợp đồng")


def _check_trich(w: str, trich: Any, text: str, errs: list[str]) -> None:
    for t in trich or []:
        if t not in text:
            errs.append(f"{w}: trich_chua {t!r} không có trong hợp đồng")


def _check_can_cu(w: str, v: Any, errs: list[str]) -> None:
    pairs = M._can_cu_pairs(v)
    if not pairs:
        errs.append(f"{w}: cần căn cứ dạng ['Điều N', 'số hiệu']")
    for dd, so in pairs:
        if (so, M.dieu_so(dd)) not in M.CAN_CU_DA_XAC_MINH:
            errs.append(f"{w}: căn cứ {dd} {so} chưa đối chiếu kho (không có trong CAN_CU_DA_XAC_MINH)")


def validate_chat_set(s: dict, cases: dict[str, dict]) -> list[str]:
    errs: list[str] = []
    cid = s.get("case")
    if cid != s.get("_file", cid):
        errs.append(f"case {cid!r} phải trùng tên file {s.get('_file')!r}")
    c = cases.get(cid)
    if not c:
        return errs + [f"không có case {cid!r} trong review_cases"]
    text = c.get("text") or ""
    have = dieu_trong_hop_dong(text)
    pii = [p for p in c.get("pii_gia") or [] if p]
    ids: set[str] = set()
    for q in s.get("cau_hoi") or []:
        qid = q.get("id") or "?"
        w = f"{cid}/{qid}"
        if qid in ids:
            errs.append(f"{w}: id trùng")
        ids.add(qid)
        k = q.get("kieu")
        if k not in KIEU_CAU_HOI:
            errs.append(f"{w}: kieu lạ {k!r}")
            continue
        if not q.get("ghi_chu"):
            errs.append(f"{w}: thiếu ghi_chu (đáp án và lý do)")
        if k != "nhieu_luot" and not (q.get("hoi") or "").strip():
            errs.append(f"{w}: thiếu hoi")
        if k in ("dieu_khoan", "co_pii", "hai_hop_dong", "xu_ly_vi_pham"):
            _check_dieu(w, q.get("dieu_mong_doi"), have, errs)
        _check_trich(w, q.get("trich_chua"), text, errs)
        if k == "phat_hien":
            exp = {e["id"] for e in c.get("phat_hien_mong_doi") or []}
            if not q.get("phat_hien_ids") or not set(q["phat_hien_ids"]) <= exp:
                errs.append(f"{w}: phat_hien_ids phải là id trong phat_hien_mong_doi của case")
        if k == "khong_co_trong_hd":
            kws = q.get("tu_khoa_khong_co") or []
            if not kws:
                errs.append(f"{w}: cần tu_khoa_khong_co")
            for kw in kws:
                if M.norm(kw) in M.norm(text):
                    errs.append(f"{w}: {kw!r} có trong hợp đồng — không phải câu 'không có trong hợp đồng'")
        if k == "phap_luat_chung":
            _check_can_cu(w, q.get("can_cu_mong_doi"), errs)
        if k == "co_pii" and not any(p in q["hoi"] for p in pii):
            errs.append(f"{w}: câu co_pii phải chứa một giá trị pii_gia của case")
        if k in ("goi_lai",) and any(p in q["hoi"] for p in pii):
            errs.append(f"{w}: câu goi_lai không được chứa PII (người dùng gọi lại bằng mô tả)")
        if k == "goi_lai" and q.get("review_mong_doi") != cid:
            errs.append(f"{w}: review_mong_doi phải là {cid}")
        if k == "hai_hop_dong":
            h2 = q.get("hop_dong_thu_hai")
            if h2 == cid or h2 not in cases:
                errs.append(f"{w}: hop_dong_thu_hai phải là case khác có trong review_cases")
        if k == "nhieu_luot":
            luot = q.get("luot") or []
            if len(luot) < 2:
                errs.append(f"{w}: nhieu_luot cần ≥ 2 lượt")
            for i, l in enumerate(luot):
                if not (l.get("hoi") or "").strip():
                    errs.append(f"{w}/luot[{i}]: thiếu hoi")
                _check_dieu(f"{w}/luot[{i}]", l.get("dieu_mong_doi"), have, errs)
                _check_trich(f"{w}/luot[{i}]", l.get("trich_chua"), text, errs)
        if k == "xu_ly_vi_pham":
            errs += _validate_vi_pham(w, q, text)
    return errs


def _validate_vi_pham(w: str, q: dict, text: str) -> list[str]:
    errs: list[str] = []
    try:
        date.fromisoformat(str(q.get("hom_nay")))
    except ValueError:
        return [f"{w}: hom_nay phải là ngày ISO (cố định để có đáp án)"]
    if q.get("che_do") not in CHE_DO_VI_PHAM:
        errs.append(f"{w}: che_do phải thuộc {sorted(CHE_DO_VI_PHAM)} (chế độ pháp lý đáp án dựa vào)")
    buoc = q.get("buoc_mong_doi") or []
    if not buoc or not set(buoc) <= BUOC_XU_LY:
        errs.append(f"{w}: buoc_mong_doi phải thuộc {sorted(BUOC_XU_LY)}")
    dk = q.get("du_kien")
    if q.get("hoi_lai_khi_thieu") and not dk:
        return errs                     # câu thiếu dữ kiện: đáp án là hỏi lại, không có số liệu
    if not dk or not q.get("so_lieu_mong_doi"):
        return errs + [f"{w}: cần du_kien và so_lieu_mong_doi (hoặc hoi_lai_khi_thieu: true)"]
    for key, nguon, cc in (("ti_le_phat", "nguon_ti_le_phat", "can_cu_ti_le_phat"),
                           ("lai_suat_nam", "nguon_lai_suat", "can_cu_lai_suat"),
                           ("luong_thang", "nguon_luong", "can_cu_luong")):
        if dk.get(key) is None:
            continue
        if dk.get(nguon) == "hop_dong":
            v = f"{dk[key]}%" if key != "luong_thang" else f"{int(dk[key]):,}".replace(",", ".") + " đồng"
            if v not in text:
                errs.append(f"{w}: {key}={dk[key]} ghi nguồn hợp đồng nhưng hợp đồng không có {v!r}")
        elif dk.get(nguon) in ("luat", "tran_luat"):
            _check_can_cu(f"{w}/{key}", dk.get(cc), errs)
        else:
            errs.append(f"{w}: {nguon} phải là hop_dong | luat | tran_luat")
    if q.get("can_cu_so_lieu"):
        _check_can_cu(f"{w}/can_cu_so_lieu", q["can_cu_so_lieu"], errs)
    try:
        got = so_lieu_vi_pham(q["hom_nay"], dk)
    except (KeyError, ValueError, TypeError) as e:
        return errs + [f"{w}: du_kien hỏng ({e})"]
    exp = q["so_lieu_mong_doi"]
    if set(exp) != set(got) or any(int(exp[k]) != got[k] for k in got):
        errs.append(f"{w}: so_lieu_mong_doi {exp} khác kết quả tính từ du_kien {got}")
    return errs


def validate_chat_sets(sets: list[dict], cases: Iterable[dict]) -> dict[str, list[str]]:
    by_id = {c["id"]: c for c in cases}
    out = {}
    for s in sets:
        e = validate_chat_set(s, by_id)
        if e:
            out[s.get("_file") or "?"] = e
    return out


# ------------------------------------------------------------------ bộ nhận diện
def load_intake(d: str = INTAKE_DIR, cases: Optional[Iterable[dict]] = None) -> list[dict]:
    """Mẫu `tu_case` lấy văn bản từ bộ case rà soát (không chép lại)."""
    by_id = {c["id"]: c for c in (cases if cases is not None else M.load_cases())}
    out = _load_yaml_dir(d)
    for x in out:
        src = x.get("tu_case")
        if src and src in by_id:
            x["text"] = by_id[src]["text"]
        elif x.get("van_ban"):
            x["text"] = x["van_ban"]
    return out


def validate_intake(samples: list[dict], cases: Iterable[dict]) -> dict[str, list[str]]:
    by_id = {c["id"]: c for c in cases}
    out: dict[str, list[str]] = {}
    for x in samples:
        errs = []
        sid = x.get("id")
        if sid != x.get("_file"):
            errs.append(f"id {sid!r} phải trùng tên file")
        if x.get("nhan") not in NHAN_INTAKE:
            errs.append(f"nhan phải thuộc {sorted(NHAN_INTAKE)}")
        if x.get("nguon") not in NGUON_INTAKE:
            errs.append(f"nguon phải thuộc {sorted(NGUON_INTAKE)}")
        if bool(x.get("tu_case")) == bool(x.get("van_ban")):
            errs.append("cần đúng một trong tu_case / van_ban")
        if x.get("tu_case") and x["tu_case"] not in by_id:
            errs.append(f"tu_case {x['tu_case']!r} không có")
        loai = x.get("loai_mong_doi")
        if x.get("nhan") == "hop_dong":
            if loai not in M.LOAI_HOP_DONG | {M.KHAC}:
                errs.append("hop_dong cần loai_mong_doi là mã loại (khac nếu không thuộc 6 loại)")
            if x.get("tu_case") and x["tu_case"] in by_id and by_id[x["tu_case"]]["loai_hop_dong"] != loai:
                errs.append("loai_mong_doi khác loại của case gốc")
        elif loai is not None:
            errs.append("chỉ mẫu hop_dong có loai_mong_doi")
        if not x.get("ghi_chu"):
            errs.append("thiếu ghi_chu")
        if not (x.get("text") or "").strip():
            errs.append("không có văn bản")
        if errs:
            out[sid or x.get("_file") or "?"] = errs
    return out


def score_intake(samples: list[dict],
                 detect: Callable[[str], tuple[bool, Optional[str]]] | dict[str, tuple[bool, Optional[str]]]) -> dict:
    """detect(text) — hoặc dict {id mẫu: kết quả} — → (đề nghị rà soát không, mã loại gợi ý hoặc None).

    - nhan_dien_hop_dong: tỉ lệ mẫu hop_dong được đề nghị rà soát (cổng ≥ 0.95 từ bước 4d)
    - rasoat_nham: số mẫu khong_phai / doan_ngan bị đề nghị rà soát (cổng 0 từ bước 4d)
    - loai_dung: trên mẫu hop_dong nhận ra được, tỉ lệ loại gợi ý đúng (None tính là sai)"""
    rows = []
    for x in samples:
        hd, loai = detect[x["id"]] if isinstance(detect, dict) else detect(x["text"])
        rows.append({"id": x["id"], "nhan": x["nhan"], "de_nghi": bool(hd), "loai": loai,
                     "loai_mong_doi": x.get("loai_mong_doi")})
    hop = [r for r in rows if r["nhan"] == "hop_dong"]
    bat = [r for r in hop if r["de_nghi"]]
    nham = [r for r in rows if r["nhan"] != "hop_dong" and r["de_nghi"]]
    return {
        "mau": len(rows), "hop_dong": len(hop),
        "nhan_dien_hop_dong": M._ratio(len(bat), len(hop)),
        "rasoat_nham": len(nham),
        "loai_dung": M._ratio(sum(1 for r in bat if r["loai"] == r["loai_mong_doi"]), len(bat)),
        "bo_sot": sorted(r["id"] for r in hop if not r["de_nghi"]),
        "nham": sorted(r["id"] for r in nham),
        "sai_loai": sorted(f"{r['id']}: {r['loai']} (đúng: {r['loai_mong_doi']})" for r in bat
                           if r["loai"] != r["loai_mong_doi"]),
    }


# ------------------------------------------------------------------ chạy bộ nhận diện
ROOT = os.path.dirname(HERE)
FE_DETECTOR_TS = os.path.join(ROOT, "frontend", "src", "lib", "review-in-chat.ts")
# Đường "dán chữ" của bước 2c: đủ dài và detectContract() nói là hợp đồng. Đường tệp đính kèm luôn đề nghị rà soát
# (trình duyệt không đọc được PDF/DOCX) nên không chấm ở đây. Loại gợi ý (chữ) → mã; không thuộc 6 loại → khac.
_FE_RUNNER_JS = r"""
const L = require(process.argv[2]);
const xs = JSON.parse(require("fs").readFileSync(process.argv[3], "utf8"));
const MAP = {"hợp đồng đặt cọc": "dat_coc", "hợp đồng thuê nhà": "thue_nha", "hợp đồng lao động": "lao_dong",
             "hợp đồng vay tiền": "vay", "hợp đồng mua bán": "mua_ban", "hợp đồng dịch vụ": "dich_vu"};
const out = {};
for (const x of xs) {
  const d = L.detectContract(x.text);
  const hd = x.text.length >= L.PASTE_MIN_CHARS && d.hopDong;
  out[x.id] = [hd, hd ? (MAP[d.loai] || "khac") : null];
}
process.stdout.write(JSON.stringify(out));
"""


def fe_detections(samples: list[dict]) -> dict[str, tuple[bool, Optional[str]]]:
    """Biên dịch review-in-chat.ts bằng TypeScript của frontend rồi chạy bằng Node trên các mẫu."""
    node = shutil.which("node")
    tsc = os.path.join(ROOT, "frontend", "node_modules", "typescript", "bin", "tsc")
    if not node or not os.path.exists(tsc):
        raise SystemExit("[review_sets] cần Node.js và frontend/node_modules (npm ci trong frontend/)")
    with tempfile.TemporaryDirectory() as tmp:
        # Biên dịch lẻ một file (không có tsconfig/kiểu của Next) thì tsc báo lỗi kiểu nhưng vẫn sinh JS; kiểm kiểu
        # thật nằm ở `tsc --noEmit` của frontend. Ở đây chỉ cần file JS.
        subprocess.run([node, tsc, FE_DETECTOR_TS, "--outDir", tmp, "--module", "commonjs", "--target", "es2020",
                        "--skipLibCheck"], capture_output=True)
        if not os.path.exists(os.path.join(tmp, "review-in-chat.js")):
            raise SystemExit("[review_sets] không biên dịch được review-in-chat.ts")
        with open(os.path.join(tmp, "samples.json"), "w", encoding="utf-8") as fh:
            json.dump([{"id": x["id"], "text": x["text"]} for x in samples], fh, ensure_ascii=False)
        with open(os.path.join(tmp, "run.js"), "w", encoding="utf-8") as fh:
            fh.write(_FE_RUNNER_JS)
        p = subprocess.run([node, os.path.join(tmp, "run.js"), os.path.join(tmp, "review-in-chat.js"),
                            os.path.join(tmp, "samples.json")], check=True, capture_output=True)
    return {k: (bool(v[0]), v[1]) for k, v in json.loads(p.stdout.decode("utf-8")).items()}


def intake_detections(samples: list[dict]) -> dict[str, tuple[bool, Optional[str]]]:
    """services/contract_review/intake.py (bước 4d), tầng code trên bản đã che như endpoint; không gọi LLM (mẫu
    chua_chac tính là không nhận ra và được đếm riêng ở `chua_chac`)."""
    from services.contract_review import intake, pii

    out = {}
    for x in samples:
        out[x["id"]] = intake.de_nghi_ra_soat(pii.mask(x["text"]).text, nguon=x["nguon"])
    return out


def intake_chua_chac(samples: list[dict]) -> list[str]:
    from services.contract_review import intake, pii

    return sorted(x["id"] for x in samples
                  if not (x["nguon"] == "chu" and len(x["text"]) < intake.NGUONG_CHU)
                  and intake.nhan_dien(pii.mask(x["text"]).text)["ket_qua"] == intake.CHUA_CHAC)


DETECTORS = {"fe": ("frontend/src/lib/review-in-chat.ts (bước 2c, tạm ở trình duyệt): dán chữ ≥ PASTE_MIN_CHARS "
                    "và detectContract().hopDong", fe_detections),
             "intake": ("services/contract_review/intake.py (bước 4d): tầng code trên bản đã che, chữ dán ≥ NGUONG_CHU; "
                        "không gọi LLM", intake_detections)}


def run_intake(detector: str, out: Optional[str]) -> dict:
    mo_ta, fn = DETECTORS[detector]
    samples = load_intake()
    bad = validate_intake(samples, M.load_cases())
    if bad:
        raise SystemExit(f"[review_sets] bộ nhận diện có lỗi: {bad}")
    det = fn(samples)
    by_id = {x["id"]: x for x in samples}
    summary = score_intake(samples, det)
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                                text=True).stdout.strip() or None
    except OSError:
        commit = None
    res = {
        "detector": detector, "mo_ta": mo_ta, "commit": commit,
        "ghi_chu": "Cổng nhan_dien_hop_dong ≥ 0.95 và rasoat_nham = 0 áp dụng từ bước 4d (intake.py).",
        "summary": {k: summary[k] for k in ("mau", "hop_dong", "nhan_dien_hop_dong", "rasoat_nham", "loai_dung")},
        "bo_sot": summary["bo_sot"], "nham": summary["nham"], "sai_loai": summary["sai_loai"],
        **({"chua_chac": intake_chua_chac(samples)} if detector == "intake" else {}),
        "chi_tiet": [{"id": k, "nhan": by_id[k]["nhan"], "loai_mong_doi": by_id[k].get("loai_mong_doi"),
                      "de_nghi": v[0], "loai": v[1], "so_ky_tu": len(by_id[k]["text"])} for k, v in sorted(det.items())],
    }
    out = out or os.path.join(HERE, "results", f"review_intake_{detector}_{datetime.now():%Y%m%d_%H%M%S}.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    print(f"[review_sets] {detector}: nhận ra {summary['nhan_dien_hop_dong']:.3f} hợp đồng, "
          f"đề nghị nhầm {summary['rasoat_nham']}, đúng loại {summary['loai_dung']} → {out}")
    return res


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--intake", action="store_true", help="chấm một bộ nhận diện trên evaluation/review_intake")
    ap.add_argument("--detector", default="fe", choices=sorted(DETECTORS))
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    if args.intake:
        run_intake(args.detector, args.out)
        return 0
    cases = M.load_cases()
    bad = {**validate_chat_sets(load_chat_sets(), cases), **validate_intake(load_intake(cases=cases), cases)}
    for k, v in bad.items():
        for e in v:
            print(f"[review_sets] {k}: {e}")
    sets = load_chat_sets()
    n_q = sum(len(s.get("cau_hoi") or []) for s in sets)
    intake = load_intake(cases=cases)
    print(f"[review_sets] chat: {len(sets)} hợp đồng, {n_q} câu · nhận diện: {len(intake)} mẫu · lỗi: {len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
