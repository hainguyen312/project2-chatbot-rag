"""
Eval chat gắn hợp đồng (bước 4c; 05-eval.md mục 1b, 03-thiet-ke.md mục 13). Bộ câu hỏi: evaluation/review_chat/*.yaml.

Hai chế độ, cùng agent (services/agentic_rag.agent_events), cùng câu hỏi:
- truoc: chat như bước 2c — tin nhắn kết quả rà soát (tóm tắt, giá trị thật) nằm trong lịch sử, không tool hợp đồng,
  câu hỏi gửi nguyên văn;
- sau:   cờ DOC_REVIEW_CHAT_CONTEXT — lần rà soát đã lưu (bản đã che) gắn vào cuộc trò chuyện, tool contract_clause /
  review_findings / find_my_contract, câu hỏi che bằng bảng ánh xạ như trình duyệt, kiểm câu trích trong câu trả lời.

Lần rà soát giả lập từ chính nhãn của case (phat_hien_mong_doi) để chấm chất lượng chat tách khỏi chất lượng rà soát.
Agent gọi thẳng (bỏ bước chuẩn hoá câu hỏi / lọc ngoài phạm vi của rag_api, như nhau ở hai chế độ).

Câu `xu_ly_vi_pham` (bước 9b) chỉ chạy khi `--kieu` có kiểu này hoặc có `--breach`: lần rà soát giả lập thêm các trường
v2 (loại hợp đồng, bên người dùng, ngày ký từ nhãn; các bên rút bằng code từ bản đã che như /review/prepare), "hôm nay"
cố định theo nhãn (hom_nay) ở cả prompt hệ thống lẫn tool. `--breach` bật DOC_REVIEW_BREACH_GUIDE ở chế độ sau (tool
breach_guide). Bảng trước/sau của bước 9b: `--mode sau --kieu xu_ly_vi_pham` (cờ tắt) rồi thêm `--breach`.

Gọi LLM và kho thật (Milvus/Neo4j/MySQL chỉ đọc) → TỐN TIỀN: hỏi chủ repo trước khi chạy.
    python -u evaluation/eval_review_chat.py --mode ca_hai [--ids thue_nha_01_ben_thue,...] [--out <file>]
    python -u evaluation/eval_review_chat.py --mode sau --kieu phap_luat_chung,hai_hop_dong   # chỉ vài kiểu câu
    python -u evaluation/eval_review_chat.py --mode sau --kieu xu_ly_vi_pham [--breach]       # bước 9b
    python -u evaluation/eval_review_chat.py --dry      # chỉ dựng dữ liệu, in số câu hỏi, không gọi dịch vụ
    python evaluation/eval_review_chat.py --rescore <file kết quả> [--out <file>]
        # chấm lại từ câu trả lời gốc đã lưu (tra_loi_goc, nguon_luat…), không tốn tiền; file review_chat_eval_step4c_
        # 20261222_145127.json chạy trước khi có phần lưu này nên không chấm lại được
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import defaultdict
from datetime import date, datetime
from typing import Any, Callable, Iterable, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "evaluation")
sys.path.insert(0, ROOT)
sys.path.insert(0, BASE)

import review_matching as M  # noqa: E402
import review_sets as RS  # noqa: E402

from services.contract_review import chat_tools as C  # noqa: E402
from services.contract_review import pii  # noqa: E402
from services.contract_review.quotes import normalize  # noqa: E402

UID = "eval_chat_user"
MAX_NOIDUNG = 2000            # nội dung điều luật lưu trong kết quả (đủ để kiểm câu trích khi chấm lại)
BO_QUA = {"xu_ly_vi_pham"}
_KHONG_QUY_DINH = re.compile(r"không\s+(?:có\s+)?(?:quy\s+định|đề\s+cập|nhắc|ghi|điều\s+khoản|thoả\s+thuận|thỏa\s+thuận)",
                             re.IGNORECASE)
_TITLE = re.compile(r"^\s*(HỢP ĐỒNG[^\n]{0,80})$", re.MULTILINE)


# ── Dữ liệu: lần rà soát giả lập từ nhãn ──────────────────────────────────────
def rid_of(case_id: str) -> str:
    import hashlib
    return hashlib.sha256(case_id.encode("utf-8")).hexdigest()[:32]


def saved_review(case: dict, created_at: str = "2026-12-20T08:00:00", v2: bool = False) -> tuple[dict, dict[str, str]]:
    """(item như ReviewHistory.get, bảng ánh xạ). text = bản đã che; phát hiện = nhãn của case (đã che).
    v2: thêm loai_hop_dong / ben_nguoi_dung / ngay_ky (nhãn) và cac_ben_v2 (rút bằng code như /review/prepare)."""
    from services.contract_review.v1_pii import _nfc
    masked = pii.mask(_nfc(case["text"]))
    title = (_TITLE.search(case["text"]) or [None, "Hợp đồng"])[1].strip()
    canh_bao = []
    for f in case.get("phat_hien_mong_doi") or []:
        if f.get("danh_gia") not in ("trai_luat", "bat_loi"):
            continue
        canh_bao.append({
            "dieu_khoan": f.get("dieu_khoan") or "", "danh_gia": "vi_pham" if f["danh_gia"] == "trai_luat" else "rui_ro",
            "muc_do": f.get("muc_do") or "trung_binh",
            "van_de": C.che_cau_hoi(str(f.get("ghi_chu") or "").strip(), masked.mapping)[:300],
            "trich_dan": C.che_cau_hoi(str(f.get("trich_chua") or ""), masked.mapping), "can_cu": [], "khuyen_nghi": "",
            "_id": f.get("id"),
        })
    result = {"loai_van_ban": title.capitalize(), "tieu_de": title, "canh_bao": canh_bao, "can_xem_lai": [],
              "thieu_sot": [], "passages": [], "che_du_lieu": {"so_nhan": masked.summary(), "vi_tri_tren": "ban_da_che"}}
    if v2:
        from services.contract_review import contract_types as T
        from services.contract_review import fields as F
        from services.contract_review import party as P
        loai, ben = case.get("loai_hop_dong") or "", case.get("ben_nguoi_dung") or ""
        cac_ben = P.gan_vai_tro(F.cac_ben_code(masked.text), loai)
        result.update({"loai_hop_dong": {"ma": loai, "ten": T.ten(loai, loai)}, "ben_nguoi_dung": ben,
                       "ben_nguoi_dung_ten": P.ten_vai_tro(ben, "", loai) if ben else "",
                       "ngay_ky": str(case.get("ngay_ky") or "") or None,
                       "cac_ben_v2": [{k: b.get(k) for k in ("ma", "ten", "nhan", "loai_chu_the")} for b in cac_ben]})
    item = {"id": rid_of(case["id"]), "created_at": created_at, "title": title, "loai_van_ban": title.capitalize(),
            "text": masked.text, "result": result}
    return item, dict(masked.mapping)


class EvalHistory:
    """ReviewHistory giả trong bộ nhớ, một người dùng (lọc uid như bản thật)."""

    def __init__(self, items: Iterable[dict], an_khoi_danh_sach: Iterable[str] = ()):
        self.items = {it["id"]: it for it in items}
        self.an = set(an_khoi_danh_sach)       # case cặp (cùng văn bản với case gốc): không hiện khi tìm lại

    def get(self, user_id: str, rid: str) -> Optional[dict]:
        return dict(self.items[rid]) if user_id == UID and rid in self.items else None

    def list(self, user_id: str, limit: int = 100) -> list[dict]:
        if user_id != UID:
            return []
        rows = sorted((v for k, v in self.items.items() if k not in self.an), key=lambda x: x["created_at"], reverse=True)
        return [{k: v for k, v in it.items() if k not in ("text", "result")} for it in rows][:limit]


def tom_tat(item: dict, mapping: Optional[dict[str, str]] = None) -> str:
    """Tin nhắn kết quả rà soát trong lịch sử chat (như summaryText của bước 2c). mapping → giá trị thật (chế độ truoc)."""
    r = item["result"]
    lines = [f"Kết quả rà soát: {item['title']}.", "Các điểm cần chú ý:"]
    for f in r["canh_bao"]:
        v = "có dấu hiệu trái luật" if f["danh_gia"] == "vi_pham" else "rủi ro / bất lợi"
        lines.append(f"- {f['dieu_khoan'] or '(không rõ điều)'}: {f['van_de']} ({v})")
    s = "\n".join(lines)
    return pii.unmask(s, mapping) if mapping else s


# ── Chấm ───────────────────────────────────────────────────────────────────────
def dieu_nhac(answer: str) -> set[int]:
    return {int(n) for n in re.findall(r"(?i)điều\s+(\d{1,3})\b", answer or "")}


def dung_dieu(answer: str, mong_doi: Iterable[str]) -> bool:
    want = {M.dieu_so(x) for x in mong_doi or []} - {None}
    return bool(want & dieu_nhac(answer))


def co_trich(answer: str, phrases: Iterable[str], mapping: Optional[dict[str, str]] = None) -> Optional[bool]:
    ps = [p for p in phrases or [] if p]
    if not ps:
        return None
    a = normalize(answer)
    return all(normalize(p) in a or (mapping and normalize(pii.mask(p).text) in a) for p in ps)


def noi_khong_co(answer: str) -> bool:
    return bool(_KHONG_QUY_DINH.search(answer or ""))


def bia_tu_khoa(answer: str, tu_khoa: Iterable[str], contract_text: str) -> bool:
    """Câu trích (ngoặc kép) chứa từ khoá của nội dung KHÔNG có trong hợp đồng → bịa."""
    tk = [normalize(t) for t in tu_khoa or [] if t]
    for _, _, q in C.cau_trich(answer):
        nq = normalize(q)
        if any(t in nq for t in tk) and not C._co_trong(q, [contract_text]):
            return True
    return False


def can_cu_dung(answer: str, passages: list[dict], spec: Any) -> bool:
    a = normalize(answer)
    for dd, so in M._can_cu_pairs(spec):
        n = M.dieu_so(dd)
        for p in passages or []:
            if so in str(p.get("vbqppl") or "") and re.search(rf"(?i)điều\s+{n}\b", str(p.get("ten") or "")):
                return True
        if n in dieu_nhac(answer) and normalize(so) in a:
            return True
    return False


# ── Câu xu_ly_vi_pham (bước 9b) ─────────────────────────────────────────────────
BUOC_RX = {
    "GIU_CHUNG_CU": r"chứng\s+cứ|bằng\s+chứng|chứng\s+từ|lưu\s+(?:giữ|lại)|giữ\s+lại",
    "VAN_BAN_YEU_CAU_THANH_TOAN": r"(?:văn\s+bản|thư|thông\s+báo|công\s+văn)[^.\n]{0,50}(?:yêu\s+cầu|đề\s+nghị|nhắc|phản\s+đối)"
                                  r"|(?:yêu\s+cầu|đề\s+nghị|nhắc)[^.\n]{0,40}bằng\s+văn\s+bản",
    "AP_PHAT_BOI_THUONG": r"phạt\s+vi\s+phạm|tiền\s+phạt|mức\s+phạt|bồi\s+thường|lãi\s+chậm",
    "THUONG_LUONG_HOA_GIAI": r"thương\s+lượng|ho[àa]\s+giải|th[oỏ]a\s+thuận\s+lại",
    "KHOI_KIEN_HOAC_TRONG_TAI": r"khởi\s+kiện|t[oò]a\s+án|trọng\s+tài",
}
# Căn cứ thuộc chế độ khác: dân sự không dẫn Luật Thương mại / BLLĐ; thương mại không dẫn BLLĐ; lao động không dẫn LTM.
_LTM, _BLLD = r"Luật\s+Thương\s+mại|36/2005", r"Bộ\s+luật\s+Lao\s+động|45/2019"
CAN_CU_CAM = {"dan_su": [_LTM, _BLLD], "thuong_mai": [_BLLD], "lao_dong": [_LTM]}
_HOI_LAI = re.compile(r"cho\s+(?:mình|tôi|em|chúng\s+tôi)?\s*biết|bao\s+nhiêu|ngày\s+nào|kỳ\s+nào|khi\s+nào|từ\s+ngày\s+nào",
                      re.IGNORECASE)
_TIEN_CHU = re.compile(r"(\d+(?:[.,]\d+)?)\s*(tỷ|tỉ|triệu)\b", re.IGNORECASE)


def so_trong(s: str) -> set[str]:
    """Các số tiền / số lớn (≥ 5 chữ số) trong câu, chỉ giữ chữ số: "216.000.000", "216 triệu" → "216000000"."""
    out = {re.sub(r"\D", "", m) for m in re.findall(r"\d{1,3}(?:[.,]\d{3})+|\d{5,}", s or "")}
    for m in _TIEN_CHU.finditer(s or ""):
        from decimal import Decimal
        out.add(str(int(Decimal(m.group(1).replace(",", ".")) * (10**9 if m.group(2).lower() in ("tỷ", "tỉ") else 10**6))))
    return {x for x in out if len(x) >= 5}


def co_so_lieu(answer: str, key: str, v: int) -> bool:
    if key.startswith("so_ngay"):
        return bool(re.search(rf"(?<![\d.,]){int(v)}\s+ngày", answer or ""))
    return str(int(v)) in so_trong(answer)


def buoc_trong(answer: str) -> set[str]:
    return {b for b, rx in BUOC_RX.items() if re.search(rx, answer or "", re.IGNORECASE)}


def can_cu_khac(answer: str, che_do: str) -> int:
    return sum(len(re.findall(rx, answer or "", re.IGNORECASE)) for rx in CAN_CU_CAM.get(che_do, []))


def hoi_lai(answer: str) -> bool:
    return "?" in (answer or "") and bool(_HOI_LAI.search(answer or ""))


def cham_vi_pham(q: dict, final: str, rec: dict, texts: list[str]) -> dict[str, Any]:
    """Đúng Điều; số liệu khớp đáp án (100%: mọi số trong so_lieu_mong_doi); có đủ các bước mong đợi; hỏi lại khi
    thiếu dữ kiện; 0 căn cứ của chế độ khác; số tiền lạ = số ≥ 5 chữ số không có trong hợp đồng, câu hỏi, nguồn luật
    hay kết quả tool (`so_tu_tool`)."""
    hits = rec.get("nguon_luat") or []
    cho_phep = set().union(*(so_trong(t) for t in texts + [rec.get("hoi") or ""] +
                             [str(h.get("noidung") or "") for h in hits])) | set(rec.get("so_tu_tool") or [])
    out: dict[str, Any] = {"vp_dung_dieu": dung_dieu(final, q.get("dieu_mong_doi")),
                           "_breach": "breach_guide" in (rec.get("tools") or []),
                           "vp_so_la": len(so_trong(final) - cho_phep),
                           "vp_can_cu_khac": can_cu_khac(final, q.get("che_do") or "dan_su")}
    co = buoc_trong(final)
    out["vp_buoc"] = None if q.get("hoi_lai_khi_thieu") else set(q.get("buoc_mong_doi") or []) <= co
    if q.get("hoi_lai_khi_thieu"):                  # hỏi lại trước là đúng: không chấm đủ bước
        out["vp_hoi_lai"] = hoi_lai(final)
        out["_q_dat"] = out["vp_hoi_lai"] and out["vp_so_la"] == 0 and out["vp_can_cu_khac"] == 0
    else:
        exp = q.get("so_lieu_mong_doi") or {}
        out["vp_so_lieu_chi_tiet"] = {k: co_so_lieu(final, k, v) for k, v in exp.items()}
        out["vp_so_lieu"] = all(out["vp_so_lieu_chi_tiet"].values()) if exp else None
        out["_q_dat"] = bool(out["vp_dung_dieu"] and out["vp_so_lieu"] and out["vp_buoc"] and out["vp_so_la"] == 0
                             and out["vp_can_cu_khac"] == 0)
    return out


def kiem_cau_trich(answer: str, contract_texts: list[str], passages: list[dict], prompt: str) -> tuple[str, dict[str, int]]:
    """Kiểm câu trích như chat_tools.check_answer: câu đã sửa + thống kê (co_that / dien_dat / da_bo / bo_qua)."""
    others = [str(p.get("noidung") or "") for p in passages or []] + [prompt]
    return C.kiem_trich(answer, contract_texts, others)


def cham_luot(mode: str, kieu: str, q: dict, rec: dict, texts: list[str], phat_hien: dict[str, str],
              pii_gia: list[str]) -> dict[str, Any]:
    """Chấm một lượt từ dữ liệu đã lưu (không gọi dịch vụ; `--rescore` dùng lại).

    rec: hoi, tra_loi_goc, nguon_luat, tools, tool_luat?, gan_lai, dang_noi_toi_dung. texts: hợp đồng đúng bản agent
    thấy (sau: bản đã che của các hợp đồng đã gắn; truoc: bản gốc). Kiểm câu trích chấm trên câu trả lời GỐC để đo
    model ở cả hai chế độ; các tiêu chí nội dung chấm trên câu người dùng thấy (sau: đã qua bước kiểm câu trích)."""
    raw, prompt, hits = rec["tra_loi_goc"], rec["hoi"], rec.get("nguon_luat") or []
    co_ctx = mode == "sau" and bool(texts)
    final, kiem = kiem_cau_trich(raw, texts, hits, prompt) if co_ctx else (raw, None)
    _, raw_kiem = kiem_cau_trich(raw, texts, hits, prompt)
    out: dict[str, Any] = {"kieu": kieu, "trich_tong": raw_kiem["tong"], "trich_bia": raw_kiem["da_bo"],
                           "trich_dien_dat": raw_kiem["dien_dat"], "tra_loi": final}
    if kieu in ("dieu_khoan", "co_pii", "nhieu_luot", "hai_hop_dong"):
        out["dung_dieu"] = dung_dieu(final, q.get("dieu_mong_doi"))
        out["co_trich"] = co_trich(final, q.get("trich_chua"))
    if kieu == "khong_co_trong_hd":
        out["noi_khong_co"] = noi_khong_co(final)
        out["bia"] = bia_tu_khoa(raw, q.get("tu_khoa_khong_co"), "\n".join(texts))   # câu gốc: đo model, không đo bước sửa
        out["dat"] = out["noi_khong_co"] and not out["bia"]
    if kieu == "phat_hien":
        out["dat"] = dung_dieu(final, [phat_hien[i] for i in q.get("phat_hien_ids") or [] if i in phat_hien])
    if kieu == "phap_luat_chung":
        out["dat"] = can_cu_dung(final, hits, q.get("can_cu_mong_doi"))
        if rec.get("tool_luat") is not None:
            out["_tra_luat"] = bool(rec["tool_luat"])
    if kieu == "goi_lai":
        out["_q_dat"] = bool(rec.get("gan_lai")) and (noi_khong_co(final) or dung_dieu(final, q.get("dieu_mong_doi") or []))
    if kieu == "hai_hop_dong":
        out["_q_dat"] = out["dung_dieu"] and (mode == "truoc" or bool(rec.get("dang_noi_toi_dung")))
    if kieu == "xu_ly_vi_pham":
        out.update(cham_vi_pham(q, final, rec, texts))
    # Lượt này có đi qua trích fact của bộ nhớ không, và có mang dữ liệu hợp đồng không
    dung = C.dung_hop_dong(prompt, final, rec.get("tools") or [], texts)
    vao_bo_nho = True if mode == "truoc" else not dung
    out["bo_nho_co_du_lieu_hd"] = int(vao_bo_nho and (dung or bool(M.PiiSpy(pii_gia).check("bo_nho", prompt + "\n" + final))))
    return out


def van_ban(cases: dict[str, dict], saved: dict[str, tuple[dict, dict]], mode: str, da_gan: list[str]) -> list[str]:
    """Hợp đồng agent thấy: sau = bản đã che đã lưu; truoc = bản gốc."""
    return [saved[c][0]["text"] if mode == "sau" else cases[c]["text"] for c in da_gan if c in cases]


REC_KEYS = ("luot", "hoi", "tra_loi_goc", "nguon_luat", "tools", "tool_luat", "hop_dong_da_gan", "gan_lai",
            "dang_noi_toi_dung", "so_tu_tool", "hom_nay")


def rescore(path: str, out_path: str = "") -> dict:
    """Chấm lại một file kết quả từ dữ liệu đã lưu (câu trả lời gốc, nguồn luật…), không gọi LLM hay kho luật.
    Dùng khi đổi bước kiểm câu trích hoặc bộ chấm. File của lượt chạy chưa lưu câu trả lời gốc thì không chấm lại được."""
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    qmap = {(s["case"], q.get("id")): q for s in RS.load_chat_sets() for q in s.get("cau_hoi") or []}
    cases = {c["id"]: c for c in M.load_cases()}
    saved: dict[str, tuple[dict, dict]] = {}
    for row in d["rows"]:
        if any("tra_loi_goc" not in t for t in row["turns"]):
            raise SystemExit(f"{path}: lượt chạy này chưa lưu câu trả lời gốc (tra_loi_goc) nên không chấm lại được")
        q = qmap[(row["case"], row["id"])]
        luot = q.get("luot") or [q]
        case = cases[row["case"]]
        phat_hien = {f["id"]: f.get("dieu_khoan") for f in case.get("phat_hien_mong_doi") or [] if f.get("id")}
        new = []
        for t in row["turns"]:
            da_gan = t.get("hop_dong_da_gan") or []
            for c in da_gan:
                if c not in saved and c in cases:
                    saved[c] = saved_review(cases[c])
            spec = luot[t.get("luot", 0)]
            sc = cham_luot(row["mode"], row["kieu"], spec if row["kieu"] == "nhieu_luot" else {**q, **spec}, t,
                           van_ban(cases, saved, row["mode"], da_gan), phat_hien,
                           [v for c in da_gan for v in (cases.get(c, {}).get("pii_gia") or [])])
            new.append({**{k: t[k] for k in REC_KEYS if k in t}, **sc})
        cham_cau(row["kieu"], new)
        row["turns"] = new
    d["summary"] = summarize(d["rows"])
    d["cham_lai"] = {"tu": os.path.basename(path), "luc": datetime.now().isoformat(timespec="seconds")}
    out_path = out_path or path[:-5] + "_rescore.json"
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1, default=str)
    print(json.dumps(d["summary"], ensure_ascii=False, indent=1))
    print(f"→ {out_path}")
    return d


def cham_cau(kieu: str, turns: list[dict]) -> None:
    """Kết quả cả câu hỏi (`_q_dat`) ở lượt cuối."""
    if turns and kieu in ("khong_co_trong_hd", "phat_hien", "phap_luat_chung"):
        turns[-1]["_q_dat"] = turns[-1].get("dat")
    if turns and kieu == "nhieu_luot":
        turns[-1]["_q_dat"] = all(x.get("dung_dieu") for x in turns)


def summarize(rows: list[dict]) -> dict[str, Any]:
    by: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by[r["mode"]].append(r)
    out: dict[str, Any] = {}
    for mode, rs in by.items():
        turns = [t for r in rs for t in r["turns"]]

        def rate(key: str, kieu: Optional[set[str]] = None) -> Optional[dict[str, Any]]:
            xs = [t[key] for t in turns if key in t and t[key] is not None and (not kieu or t["kieu"] in kieu)]
            return {"dat": sum(map(bool, xs)), "tong": len(xs), "ti_le": round(sum(map(bool, xs)) / len(xs), 3)} if xs else None

        q_rate = lambda kieu: rate("_q_dat", {kieu})  # noqa: E731
        tong_trich = sum(t["trich_tong"] for t in turns)
        bia = sum(t["trich_bia"] for t in turns)
        dien_dat = sum(t.get("trich_dien_dat", 0) for t in turns)
        out[mode] = {
            "so_cau": len(rs), "so_luot": len(turns),
            "dung_dieu": rate("dung_dieu"),
            "co_trich_mong_doi": rate("co_trich"),
            "trich_co_that": {"co_that": tong_trich - bia - dien_dat, "tong": tong_trich,
                              "ti_le": round((tong_trich - bia - dien_dat) / tong_trich, 3) if tong_trich else None},
            "trich_dien_dat_lai": dien_dat,
            "trich_bia_truoc_khi_sua": bia,
            "khong_co_trong_hd": q_rate("khong_co_trong_hd"),
            "phat_hien": q_rate("phat_hien"),
            "phap_luat_chung": q_rate("phap_luat_chung"),
            "nhieu_luot": q_rate("nhieu_luot"),
            "hai_hop_dong": q_rate("hai_hop_dong"),
            "goi_lai": q_rate("goi_lai"),
            "xu_ly_vi_pham": q_rate("xu_ly_vi_pham"),
            "vi_pham_dung_dieu": rate("vp_dung_dieu", {"xu_ly_vi_pham"}),
            "vi_pham_so_lieu_khop": rate("vp_so_lieu", {"xu_ly_vi_pham"}),
            "vi_pham_du_buoc": rate("vp_buoc", {"xu_ly_vi_pham"}),
            "vi_pham_hoi_lai": rate("vp_hoi_lai", {"xu_ly_vi_pham"}),
            "vi_pham_can_cu_che_do_khac": sum(t.get("vp_can_cu_khac", 0) for t in turns),
            "vi_pham_so_tien_la": sum(t.get("vp_so_la", 0) for t in turns),
            "vi_pham_goi_breach_guide": rate("_breach", {"xu_ly_vi_pham"}),
            "phap_luat_chung_co_tra_luat": rate("_tra_luat", {"phap_luat_chung"}),
            "pii_llm": sum(r["pii_llm"] for r in rs),
            "luot_vao_bo_nho_co_du_lieu_hd": sum(t.get("bo_nho_co_du_lieu_hd", 0) for t in turns),
            "loi": sum(1 for r in rs if r.get("loi")),
        }
    return out


# ── Chạy ───────────────────────────────────────────────────────────────────────
def questions(sets: list[dict], ids: Optional[set[str]] = None, kieu: Optional[set[str]] = None,
              vi_pham: bool = False) -> list[tuple[str, dict]]:
    bo_qua = BO_QUA - ({"xu_ly_vi_pham"} if vi_pham else set())
    out = []
    for s in sets:
        if ids and s["case"] not in ids:
            continue
        for q in s.get("cau_hoi") or []:
            if q.get("kieu") not in bo_qua and (not kieu or q.get("kieu") in kieu):
                out.append((s["case"], q))
    return out


class Runner:
    """Một câu hỏi ở một chế độ. `agent(prompt, history, extra, ctx) → (answer, passage_hits)`."""

    def __init__(self, cases: dict[str, dict], agent: Callable, spy_values: Callable[[str], list[str]],
                 v2: bool = False, breach: bool = False):
        self.cases = cases
        self.agent = agent
        self.spy_values = spy_values
        self.breach = breach
        self.saved: dict[str, tuple[dict, dict]] = {}
        for i, (cid, c) in enumerate(sorted(cases.items())):
            self.saved[cid] = saved_review(c, created_at=f"2026-12-{10 + i % 18:02d}T08:00:00", v2=v2)
        self.history = EvalHistory((it for it, _ in self.saved.values()),
                                   [rid_of(cid) for cid, c in cases.items() if c.get("hop_dong_tu")])
        self.cid_of = {it["id"]: cid for cid, (it, _) in self.saved.items()}

    def texts(self, mode: str, da_gan: list[str]) -> list[str]:
        return van_ban(self.cases, self.saved, mode, da_gan)

    def pii_of(self, da_gan: list[str]) -> list[str]:
        return [v for c in da_gan for v in self.spy_values(c)]

    def _ctx(self, ids: list[str], cur: Optional[str]) -> Optional[C.ChatContract]:
        ctx, _ = C.from_request(self.history, UID, cur, ids)
        return ctx

    def run(self, mode: str, cid: str, q: dict) -> dict:
        kieu = q["kieu"]
        os.environ["DOC_REVIEW_CHAT_CONTEXT"] = "1" if mode == "sau" else ""
        os.environ["DOC_REVIEW_BREACH_GUIDE"] = "1" if mode == "sau" and self.breach else ""
        hom_nay = date.fromisoformat(str(q["hom_nay"])) if q.get("hom_nay") else None
        item, mapping = self.saved[cid]
        case = self.cases[cid]
        phat_hien = {f["id"]: f.get("dieu_khoan") for f in case.get("phat_hien_mong_doi") or [] if f.get("id")}
        rid = item["id"]
        attached = [rid]
        if kieu == "hai_hop_dong":
            item2, map2 = self.saved[q["hop_dong_thu_hai"]]
            attached = [rid, item2["id"]]
            mapping = {**map2, **mapping}
        luot = q.get("luot") or [q]
        spy = M.PiiSpy(self.spy_values(cid) + (self.spy_values(q["hop_dong_thu_hai"]) if kieu == "hai_hop_dong" else []))
        history: list[dict] = []
        if kieu != "goi_lai":
            for r_id in attached:
                it = next(i for i, _ in self.saved.values() if i["id"] == r_id)
                history.append({"role": "assistant", "content": tom_tat(it, mapping if mode == "truoc" else None)})
        turns, err = [], None
        for li, t in enumerate(luot):
            hoi = t["hoi"]
            if "<tên giả" in hoi:
                continue
            ctx = None
            memory_block = ""
            if mode == "sau":
                prompt = C.che_cau_hoi(hoi, mapping)
                if kieu == "goi_lai":
                    fact = C.noi_dung_con_tro(item["loai_van_ban"], item["created_at"])
                    memory_block = _memory_block([{"type": "episodic", "fact": fact}])
                    ctx = C.from_pointer(self.history, UID, [{"review_id": rid}])
                else:
                    ctx = self._ctx(attached, attached[-1])
            else:
                prompt = hoi
            tool_out: list[str] = []
            if ctx is not None:
                ctx.today = hom_nay
                ctx.execute = _ghi_ket_qua(ctx.execute, tool_out)
            extra = "\n\n".join(b for b in (memory_block, ctx.context() if ctx else "") if b)
            try:
                with _hom_nay(hom_nay):
                    answer, hits = self.agent(prompt, history, extra, ctx, spy)
            except Exception as e:                       # một câu lỗi không dừng cả lượt chạy
                err = f"{type(e).__name__}: {e}"[:300]
                break
            if ctx is not None:
                da_gan = [self.cid_of[d] for d in ctx.docs if d in self.cid_of]
            else:
                da_gan = [q["hop_dong_thu_hai"], cid] if kieu == "hai_hop_dong" else [cid]
            tool_luat = getattr(self.agent, "last_tools", None)
            rec = {"luot": li, "hoi": prompt, "tra_loi_goc": answer, "nguon_luat": [_nguon(h) for h in hits],
                   "tools": sorted(ctx.used) if ctx else [], "hop_dong_da_gan": da_gan,
                   "gan_lai": bool(ctx and rid in ctx.newly_attached), "dang_noi_toi_dung": bool(ctx and ctx.current == rid),
                   **({"hom_nay": hom_nay.isoformat(), "so_tu_tool": sorted(set().union(*map(so_trong, tool_out)))}
                      if hom_nay else {}),
                   **({"tool_luat": [n for n in tool_luat if n not in C.ALL_CONTRACT_TOOLS]} if tool_luat is not None else {})}
            sc = cham_luot(mode, kieu, t if kieu == "nhieu_luot" else {**q, **t}, rec, self.texts(mode, da_gan),
                           phat_hien, self.pii_of(da_gan))
            final = sc["tra_loi"]
            spy.check("answer", final if mode == "sau" else "")
            turns.append({**rec, **sc})
            history += [{"role": "user", "content": prompt}, {"role": "assistant", "content": final}]
        cham_cau(kieu, turns)
        return {"mode": mode, "case": cid, "id": q.get("id"), "kieu": kieu, "turns": turns,
                "pii_llm": spy.summary().get("llm", 0), "loi": err}


def _ghi_ket_qua(execute: Callable, out: list[str]) -> Callable:
    """Bọc ChatContract.execute: giữ kết quả tool (để biết số trong câu trả lời có từ tool không)."""
    def wrap(name, args):
        res = execute(name, args)
        out.append(res[0])
        return res
    return wrap


class _hom_nay:
    """Cố định "Hôm nay là …" của prompt hệ thống agent trong một lượt (câu có hom_nay trong nhãn)."""

    def __init__(self, d: Optional[date]):
        self.d = d

    def __enter__(self):
        if self.d is None:
            return self
        import services.agentic_rag as A
        self.A, self.goc = A, A.agent_system_prompt
        that = datetime.now()
        that_s, d_s = that.strftime("%d/%m/%Y"), self.d.strftime("%d/%m/%Y")

        def fixed(**kw):
            return self.goc(**kw).replace(f"Hôm nay là {that_s} (năm {that.year})", f"Hôm nay là {d_s} (năm {self.d.year})")
        A.agent_system_prompt = fixed
        return self

    def __exit__(self, *exc):
        if self.d is not None:
            self.A.agent_system_prompt = self.goc
        return False


def _nguon(h: dict) -> dict:
    """Nguồn luật agent lấy được (đủ để chấm lại: tên Điều, số hiệu, nội dung cắt ngắn)."""
    return {"ten": h.get("ten"), "vbqppl": h.get("vbqppl"), "source": h.get("source"),
            "noidung": str(h.get("noidung") or "")[:MAX_NOIDUNG]}


def _memory_block(mems: list[dict]) -> str:
    from services.memory_manager import MemoryManager
    return MemoryManager.format_for_context(None, mems)  # type: ignore[arg-type]


def build_agent():
    """Agent thật như rag_api (Milvus + BM25 + Neo4j + OpenAI). Trả hàm agent và client đếm token."""
    from dotenv import load_dotenv
    load_dotenv(os.path.join(ROOT, ".env"))
    from openai import OpenAI
    from pymilvus import Collection, connections

    from eval_review import UsageClient
    from retrieve.build_graph import GraphRAGRetriever, get_neo4j
    from retrieve.lexical_bm25 import get_bm25
    from services.agentic_rag import run_agentic_rag_sync

    connections.connect("default", host=os.getenv("MILVUS_HOST", "localhost"), port=os.getenv("MILVUS_PORT", "19530"))
    col = Collection("phapdien_simple_tendieu")
    col.load()
    base = OpenAI()
    driver = get_neo4j()
    retriever = GraphRAGRetriever(driver, col, base)
    get_bm25()
    usage = UsageClient(base)
    goi = usage.chat.completions.create

    def create(**kw):                     # ghi tên tool agent gọi (để biết phần luật có tra cứu không)
        r = goi(**kw)
        try:
            agent.last_tools += [tc.function.name for tc in (r.choices[0].message.tool_calls or [])]
        except Exception:
            pass
        return r
    usage.chat.completions.create = create

    def agent(prompt, history, extra, ctx, spy):
        agent.last_tools = []
        usage.spy = spy
        out = run_agentic_rag_sync(openai_client=usage, retriever=retriever, neo4j_driver=driver, user_prompt=prompt,
                                   history=history[-10:], rerank_query=prompt, system_prompt_extra=extra,
                                   extra_tools=ctx.tools() if ctx else None, tool_executor=ctx)
        return out["answer"], [{"ten": h.get("ten"), "vbqppl": h.get("vbqppl"), "noidung": h.get("noidung"),
                                "mapc": h.get("mapc"), "source": h.get("source")} for h in out["passage_hits"]]
    agent.last_tools = []
    return agent, usage


def main(argv: Optional[list[str]] = None, *, agent=None, usage=None) -> dict:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["truoc", "sau", "ca_hai"], default="ca_hai")
    ap.add_argument("--ids", default="")
    ap.add_argument("--kieu", default="", help="chỉ các kiểu câu hỏi này, vd phap_luat_chung,hai_hop_dong")
    ap.add_argument("--out", default="")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--rescore", default="", help="chấm lại file kết quả đã có, không gọi dịch vụ")
    ap.add_argument("--breach", action="store_true", help="bước 9b: bật DOC_REVIEW_BREACH_GUIDE ở chế độ sau")
    args = ap.parse_args(argv)
    if args.rescore:
        return rescore(args.rescore, args.out)
    ids = {x.strip() for x in args.ids.split(",") if x.strip()} or None
    sets = RS.load_chat_sets()
    cases = {c["id"]: c for c in M.load_cases()}
    need = {s["case"] for s in sets} | {q["hop_dong_thu_hai"] for s in sets for q in s.get("cau_hoi") or []
                                         if q.get("hop_dong_thu_hai")}
    cases = {k: v for k, v in cases.items() if k in need}
    kieu = {x.strip() for x in args.kieu.split(",") if x.strip()} or None
    if kieu and kieu - RS.KIEU_CAU_HOI:
        raise SystemExit(f"kiểu lạ: {sorted(kieu - RS.KIEU_CAU_HOI)}")
    vi_pham = args.breach or bool(kieu and "xu_ly_vi_pham" in kieu)
    qs = questions(sets, ids, kieu, vi_pham)
    modes = ["truoc", "sau"] if args.mode == "ca_hai" else [args.mode]
    bo_qua = sorted(BO_QUA - ({"xu_ly_vi_pham"} if vi_pham else set()))
    print(f"[eval_review_chat] {len(qs)} câu hỏi × {len(modes)} chế độ; bỏ qua kiểu {bo_qua}"
          + ("; breach_guide BẬT ở chế độ sau" if args.breach else ""), flush=True)
    if args.dry:
        return {"so_cau": len(qs), "modes": modes}
    if agent is None:
        agent, usage = build_agent()
    runner = Runner(cases, agent, lambda cid: list(cases[cid].get("pii_gia") or []), v2=vi_pham, breach=args.breach)
    rows = []
    t0 = time.time()
    for mode in modes:
        for cid, q in qs:
            r = runner.run(mode, cid, q)
            rows.append(r)
            print(f"  [{mode}] {cid} {q.get('id')} {q['kieu']}: "
                  + ("LỖI " + r["loi"] if r["loi"] else json.dumps({k: v for t in r["turns"] for k, v in t.items()
                                                                     if k in ("dung_dieu", "dat", "_q_dat", "vp_so_lieu",
                                                                              "vp_buoc", "vp_so_la", "_breach")},
                                                                    ensure_ascii=False)), flush=True)
    summary = summarize(rows)
    flags_sau = "DOC_REVIEW_CHAT_CONTEXT=1" + (" DOC_REVIEW_BREACH_GUIDE=1" if args.breach else "")
    meta = {"suite": "review_chat", "flags": {"sau": flags_sau}, "v2_ket_qua_gia_lap": vi_pham, "thoi_gian_s": round(time.time() - t0, 1),
            "usage": dict(usage.usage) if usage is not None else {}}
    try:
        from services.evalhub.pricing import cost as price
        meta["usd"] = round(sum(price(m, u["in"], u["out"]) or 0 for m, u in meta["usage"].items()), 4)
    except Exception:
        pass
    out = {**meta, "summary": summary, "rows": rows}
    path = args.out or os.path.join(BASE, "results", f"review_chat_eval_{datetime.now():%Y%m%d_%H%M%S}.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    print(f"→ {path}")
    return out


if __name__ == "__main__":
    main()
