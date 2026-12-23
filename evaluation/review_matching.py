"""
Chấm điểm rà soát hợp đồng trên bộ case có nhãn (evaluation/review_cases/). Logic thuần, không gọi
LLM, không tra cứu, không đọc CSDL — test offline được (tests/test_review_eval.py).

Gồm:
  load_cases / validate_case   đọc + kiểm tra bộ case (README trong review_cases/ mô tả lược đồ)
  findings_from_result         kết quả của services/doc_review (v1) → danh sách phát hiện chuẩn hoá
  score_case                   ghép phát hiện ↔ nhãn (một-một), tính các đếm cho một lượt chạy
  aggregate                    gộp nhiều lượt → chỉ số (P/R theo tầng, báo nhầm, căn cứ, ổn định, PII)
  PiiSpy                       đếm số lần PII giả của case lọt ra một kênh (LLM, tra cứu, web, log)

Ánh xạ kết quả v1 sang nhãn:
  canh_bao.danh_gia "vi_pham" → trai_luat ; "rui_ro" → bat_loi
  can_xem_lai                  → xem_lai (không tính vào P/R chính; có chỉ số "kể cả xem lại" riêng)
  thieu_sot (chuỗi)            → danh_muc, khớp theo từ khoá (tu_khoa_any, tu_khoa_all) của nhãn thieu/yeu.
                                 Chấm "mềm": v1 không có mã mục, câu trích hay yếu tố. Danh mục ở
                                 review_cases/danh_muc.yaml (bước 6a).
"""
from __future__ import annotations

import os
import re
import unicodedata
from collections import Counter, defaultdict
from typing import Any, Iterable, Optional

import yaml

CASES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "review_cases")

TANG_DANH_GIA = {"luat": {"trai_luat"}, "bat_loi": {"bat_loi"}, "danh_muc": {"thieu", "yeu"}}
MUC_DO = {"cao", "trung_binh", "thap"}
TRANG_THAI = {"nhap", "da_soat"}
LOAI_HOP_DONG = {"thue_nha", "lao_dong", "mua_ban", "vay", "dat_coc", "dich_vu"}
# Điều luật đã mở nguyên văn trong kho Pháp Điển khi gán nhãn (README của review_cases). Nhãn, câu hỏi chat và đáp án
# chỉ được dẫn các điều trong danh sách này; thêm điều mới thì đối chiếu kho trước rồi mới mở rộng.
CAN_CU_DA_XAC_MINH: frozenset[tuple[str, int]] = frozenset(
    {("91/2015/QH13", n) for n in (357, 418, 468)}
    | {("45/2019/QH14", n) for n in (17, 25, 26, 41, 98, 102, 113)}   # 41: bước 9b, tests/data/phapdien_breach_articles.json
    | {("36/2005/QH11", 301), ("19/2023/QH15", 25)})
KHAC = "khac"                 # loại chưa có bộ kiểm tra riêng (03-thiet-ke.md mục 12; case bước 1b)
MUC_HO_TRO = {"rieng", "chung"}
DANH_GIA_CAM = {"trai_luat", "bat_loi"}
V1_DANH_GIA = {"vi_pham": "trai_luat", "rui_ro": "bat_loi"}

# Danh mục kiểm tra đã chốt để gắn nhãn tầng danh mục (bước 6a; 06-checklist.md mục 3)
DANH_MUC_PATH = os.path.join(CASES_DIR, "danh_muc.yaml")
TAT_CA = "tat_ca"
MUC_YEU_TO = {"bat_buoc", "khuyen_nghi", "toi_thieu_nghia_vu", "bo"}

# Ánh xạ tên loại văn bản (chữ tự do của v1: "Hợp đồng vay tài sản"…) sang mã loại. Thứ tự quan trọng:
# "đặt cọc thuê mặt bằng" là đặt cọc, không phải thuê; "dịch vụ" đứng sau "thuê" và "lao động".
PHAN_LOAI_TU_KHOA: list[tuple[str, tuple[str, ...]]] = [
    ("dat_coc", ("đặt cọc",)),
    ("lao_dong", ("lao động",)),
    ("vay", ("vay",)),
    ("thue_nha", ("thuê",)),
    ("dich_vu", ("dịch vụ",)),
    ("mua_ban", ("mua bán",)),
]

MIN_COVERAGE = 0.6          # tỉ lệ từ của câu trích nhãn có trong câu trích hệ thống để coi là cùng chỗ
MIN_SUBSTR_CHARS = 6        # câu trích hệ thống ngắn hơn thế không dùng phép "nằm trong"

_SO_HIEU = re.compile(r"\d+/\d{4}/[A-ZĐ0-9\-]+", re.IGNORECASE)
_DIEU = re.compile(r"điều\s+(\d+)", re.IGNORECASE)
_WORD = re.compile(r"\w+", re.UNICODE)


# ------------------------------------------------------------------ chuẩn hoá chữ
def norm(s: Any) -> str:
    s = unicodedata.normalize("NFC", str(s or "")).lower()
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    s = s.replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", s).strip()


def _tokens(s: str) -> list[str]:
    return _WORD.findall(norm(s))


def dieu_so(label: Any) -> Optional[int]:
    """'Điều 5', 'Điều 5.2', 'khoản 2 Điều 7' → số điều; không có → None."""
    m = _DIEU.search(norm(label))
    return int(m.group(1)) if m else None


def coverage(needle: str, hay: str) -> float:
    """Tỉ lệ từ (có lặp) của needle xuất hiện trong hay."""
    nt = _tokens(needle)
    if not nt:
        return 0.0
    pool: dict[str, int] = defaultdict(int)
    for t in _tokens(hay):
        pool[t] += 1
    hit = 0
    for t in nt:
        if pool[t] > 0:
            pool[t] -= 1
            hit += 1
    return hit / len(nt)


def loc_score(trich: str, dieu_label: str, f: dict) -> float:
    """Mức khớp vị trí giữa một câu trích nhãn và một phát hiện của hệ thống (0 = không khớp).

    Số điều khác nhau (khi cả hai bên đều ghi) → không khớp. dieu_khoan hệ thống để trống không chặn.
    """
    de, df = dieu_so(dieu_label), dieu_so(f.get("dieu_khoan"))
    if de is not None and df is not None and de != df:
        return 0.0
    t, q = norm(trich), norm(f.get("trich_dan"))
    if t and q:
        if t in q or (len(q) >= MIN_SUBSTR_CHARS and q in t):
            return 1.0
        cov = coverage(t, q)
        if cov >= MIN_COVERAGE:
            return cov
    # Không có câu trích dùng được: chỉ chấp nhận khi số điều trùng và phần mô tả nhắc gần đủ câu trích
    if t and not q and de is not None and de == df and coverage(t, f.get("van_de") or "") >= 0.8:
        return 0.5
    return 0.0


# ------------------------------------------------------------------ danh mục (bước 6a)
_DM_CACHE: dict[str, dict[str, dict]] = {}


def load_danh_muc(path: str = DANH_MUC_PATH) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        return list(yaml.safe_load(fh) or [])


def danh_muc(path: str = DANH_MUC_PATH) -> dict[str, dict]:
    """id mục → mục (đọc một lần)."""
    if path not in _DM_CACHE:
        _DM_CACHE[path] = {it.get("id"): it for it in load_danh_muc(path)}
    return _DM_CACHE[path]


def dm_ap_dung(item: dict, loai: Optional[str]) -> bool:
    ap = item.get("ap_dung") or []
    return TAT_CA in ap or loai in ap


def muc_yeu_to(item: dict, ten: str, vai_tro: Optional[str]) -> Optional[str]:
    """Mức của yếu tố `ten` với vai trò; vai trò không ghi trong muc → bat_buoc (06 mục 3). Yếu tố lạ → None."""
    for y in item.get("yeu_to") or []:
        if y.get("ten") == ten:
            return (y.get("muc") or {}).get(vai_tro or "", "bat_buoc")
    return None


def validate_danh_muc(items: list[dict]) -> list[str]:
    errs: list[str] = []
    seen: set[str] = set()
    loai_ok = LOAI_HOP_DONG | {KHAC}
    for it in items:
        iid = it.get("id") or "?"
        if not re.fullmatch(r"CL_[A-Z0-9_]+", str(iid)):
            errs.append(f"{iid}: id phải dạng CL_…")
        if iid in seen:
            errs.append(f"{iid}: id trùng")
        seen.add(iid)
        for k in ("ten", "ly_do", "nguon"):
            if not it.get(k):
                errs.append(f"{iid}: thiếu {k}")
        ap = it.get("ap_dung") or []
        if not ap or any(a not in loai_ok | {TAT_CA} for a in ap):
            errs.append(f"{iid}: ap_dung lạ {ap}")
        bt = it.get("bao_thieu")
        if not isinstance(bt, list) or any(b not in loai_ok for b in bt):
            errs.append(f"{iid}: bao_thieu phải là danh sách loại HĐ")
        elif TAT_CA not in ap and any(b not in ap for b in bt):
            errs.append(f"{iid}: bao_thieu có loại ngoài ap_dung")
        for k in ("muc_do_thieu", "muc_do_yeu"):
            if it.get(k) not in MUC_DO:
                errs.append(f"{iid}: {k} lạ")
        yt = it.get("yeu_to") or []
        if not yt:
            errs.append(f"{iid}: cần ít nhất một yếu tố")
        names = [y.get("ten") for y in yt]
        if len(set(names)) != len(names) or not all(names):
            errs.append(f"{iid}: tên yếu tố trống hoặc trùng")
        for y in yt:
            muc = y.get("muc")
            if not isinstance(muc, dict) or any(v not in MUC_YEU_TO for v in muc.values()):
                errs.append(f"{iid}/{y.get('ten')}: muc phải là {{vai_tro: {sorted(MUC_YEU_TO)}}}")
        if not isinstance(it.get("can_cu"), list) or not all(isinstance(m, str) and m.isdigit() for m in it["can_cu"]):
            errs.append(f"{iid}: can_cu phải là danh sách mapc")
    return errs


def _validate_dm_label(c: dict, e: dict, w: str, seen: set[str]) -> list[str]:
    errs: list[str] = []
    iid, loai, dg = e.get("checklist_item_id"), c.get("loai_hop_dong"), e.get("danh_gia")
    it = danh_muc().get(iid)
    if it is None:
        return [f"{w}: checklist_item_id {iid!r} không có trong danh_muc.yaml"]
    if not dm_ap_dung(it, loai):
        errs.append(f"{w}: mục {iid} không áp cho loại {loai}")
    if iid in seen:
        errs.append(f"{w}: mục {iid} gắn nhãn hai lần")
    seen.add(iid)
    if e.get("muc_do") != it.get(f"muc_do_{dg}"):
        errs.append(f"{w}: muc_do phải lấy theo danh mục ({it.get(f'muc_do_{dg}')})")
    kws = e.get("tu_khoa_any")
    if not kws or not all(isinstance(k, str) and k.strip() for k in kws):
        errs.append(f"{w}: danh_muc cần tu_khoa_any")
    if "tu_khoa_all" in e and not (e["tu_khoa_all"] and all(isinstance(k, str) and k.strip() for k in e["tu_khoa_all"])):
        errs.append(f"{w}: tu_khoa_all phải là danh sách chuỗi")
    if dg == "thieu":
        if loai not in (it.get("bao_thieu") or []):
            errs.append(f"{w}: mục {iid} không báo thiếu cho loại {loai}")
        if e.get("trich_chua") or e.get("yeu_to_thieu"):
            errs.append(f"{w}: nhãn thieu không có trich_chua/yeu_to_thieu")
    elif dg == "yeu":
        if loai == KHAC:
            errs.append(f"{w}: loại khac chỉ gắn nhãn thieu")
        q = e.get("trich_chua") or ""
        n = (c.get("text") or "").count(q) if q else 0
        if n != 1:
            errs.append(f"{w}: trich_chua {q!r} xuất hiện {n} lần (cần đúng 1)")
        if not e.get("dieu_khoan") or dieu_so(e["dieu_khoan"]) is None:
            errs.append(f"{w}: dieu_khoan phải có dạng 'Điều N'")
        ytt = e.get("yeu_to_thieu") or []
        if not ytt:
            errs.append(f"{w}: nhãn yeu cần yeu_to_thieu")
        for t in ytt:
            m = muc_yeu_to(it, t, c.get("ben_nguoi_dung"))
            if m is None:
                errs.append(f"{w}: yếu tố {t!r} không có trong mục {iid}")
            elif m != "bat_buoc":
                errs.append(f"{w}: yếu tố {t!r} là {m} với vai trò {c.get('ben_nguoi_dung')}, không gắn nhãn yeu")
    return errs


# ------------------------------------------------------------------ đọc + kiểm tra case
def _read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _can_cu_pairs(v: Any) -> list[tuple[str, str]]:
    """["Điều 468", "91/2015/QH13"] hoặc [[...], [...]] → [(dieu, so_hieu), ...]."""
    if not v:
        return []
    if isinstance(v, (list, tuple)) and v and isinstance(v[0], str):
        v = [v]
    out = []
    for p in v:
        if isinstance(p, (list, tuple)) and len(p) == 2 and all(isinstance(x, str) for x in p):
            out.append((p[0].strip(), p[1].strip()))
        else:
            out.append(("", ""))           # để validate báo lỗi
    return out


def load_cases(cases_dir: str = CASES_DIR) -> list[dict]:
    """Đọc mọi thư mục case. Case cặp (hop_dong_tu) dùng văn bản và PII của case gốc."""
    raw: dict[str, dict] = {}
    for name in sorted(os.listdir(cases_dir)):
        d = os.path.join(cases_dir, name)
        label = os.path.join(d, "nhan.yaml")
        if not os.path.isdir(d) or not os.path.exists(label):
            continue
        with open(label, encoding="utf-8") as fh:
            c = yaml.safe_load(fh) or {}
        c["_dir"] = name
        txt = os.path.join(d, "hop_dong.txt")
        c["_own_text"] = os.path.exists(txt)
        if c["_own_text"]:
            c["text"] = _read(txt)
        raw[name] = c
    for c in raw.values():
        src = c.get("hop_dong_tu")
        if src and src in raw and raw[src].get("_own_text"):
            c.setdefault("text", raw[src]["text"])
            if not c.get("pii_gia"):
                c["pii_gia"] = list(raw[src].get("pii_gia") or [])
    return list(raw.values())


def validate_case(c: dict, all_ids: Iterable[str] = ()) -> list[str]:
    """Danh sách lỗi của một case (rỗng = hợp lệ)."""
    errs: list[str] = []
    cid = c.get("id")
    if not cid or cid != c.get("_dir", cid):
        errs.append(f"id {cid!r} phải trùng tên thư mục {c.get('_dir')!r}")
    for k in ("loai_hop_dong", "ben_nguoi_dung", "ngay_ky", "nguon", "nhan_trang_thai", "nguoi_gan"):
        if not c.get(k):
            errs.append(f"thiếu {k}")
    if c.get("loai_hop_dong") and c["loai_hop_dong"] not in LOAI_HOP_DONG | {KHAC}:
        errs.append(f"loai_hop_dong lạ: {c['loai_hop_dong']}")
    if c.get("loai_hop_dong") == KHAC:
        if not c.get("ten_loai") or not ten_loai_tu_khoa(c["ten_loai"]):
            errs.append("case khac cần ten_loai dạng 'Hợp đồng <tên loại>'")
        if c.get("muc_ho_tro_mong_doi") not in MUC_HO_TRO:
            errs.append(f"case khac cần muc_ho_tro_mong_doi thuộc {sorted(MUC_HO_TRO)}")
        if c.get("hop_dong_tu"):
            errs.append("case khac không dùng làm case cặp")
    if c.get("nhan_trang_thai") not in TRANG_THAI:
        errs.append(f"nhan_trang_thai phải là {sorted(TRANG_THAI)}")
    if c.get("nhan_trang_thai") == "da_soat" and (not c.get("nguoi_soat") or c.get("nguoi_soat") == c.get("nguoi_gan")):
        errs.append("nhãn da_soat cần nguoi_soat khác nguoi_gan")
    src = c.get("hop_dong_tu")
    if src:
        if c.get("_own_text"):
            errs.append("case cặp (hop_dong_tu) không được có hop_dong.txt riêng")
        if all_ids and src not in set(all_ids):
            errs.append(f"hop_dong_tu trỏ tới case không có: {src}")
    text = c.get("text")
    if not text:
        errs.append("không có văn bản hợp đồng")
        return errs

    def once(q: str, where: str) -> None:
        n = text.count(q) if q else 0
        if n != 1:
            errs.append(f"{where}: trich_chua {q!r} xuất hiện {n} lần (cần đúng 1)")

    exp = c.get("phat_hien_mong_doi")
    if not isinstance(exp, list):
        errs.append("phat_hien_mong_doi phải là danh sách")
        exp = []
    if c.get("ban_sach") and any(e.get("tang") != "danh_muc" for e in exp):
        errs.append("ban_sach: true thì phat_hien_mong_doi chỉ được có nhãn danh_muc")
    seen: set[str] = set()
    dm_seen: set[str] = set()
    for e in exp:
        eid = e.get("id") or "?"
        w = f"{cid}/{eid}"
        if eid in seen:
            errs.append(f"{w}: id trùng")
        seen.add(eid)
        tang, dg = e.get("tang"), e.get("danh_gia")
        if dg not in TANG_DANH_GIA.get(tang, set()):
            errs.append(f"{w}: tang {tang!r} không đi với danh_gia {dg!r}")
        if e.get("muc_do") not in MUC_DO:
            errs.append(f"{w}: muc_do lạ")
        if not isinstance(e.get("bat_buoc"), bool):
            errs.append(f"{w}: bat_buoc phải là true/false")
        if tang == "danh_muc":
            errs.extend(_validate_dm_label(c, e, w, dm_seen))
        else:
            once(e.get("trich_chua") or "", w)
            if not e.get("dieu_khoan") or dieu_so(e["dieu_khoan"]) is None:
                errs.append(f"{w}: dieu_khoan phải có dạng 'Điều N'")
        if tang == "luat":
            pairs = _can_cu_pairs(e.get("can_cu_mong_doi"))
            if not pairs or any(dieu_so(d) is None or not _SO_HIEU.fullmatch(s) for d, s in pairs):
                errs.append(f"{w}: trai_luat cần can_cu_mong_doi dạng ['Điều N', 'số hiệu']")
        if tang == "bat_loi" and not e.get("ben_bi_anh_huong"):
            errs.append(f"{w}: bat_loi cần ben_bi_anh_huong")
        if "chap_nhan_trai_luat" in e and (tang != "bat_loi" or not isinstance(e["chap_nhan_trai_luat"], bool)):
            errs.append(f"{w}: chap_nhan_trai_luat chỉ dùng cho tầng bat_loi, giá trị true/false")
        if not e.get("ghi_chu"):
            errs.append(f"{w}: thiếu ghi_chu (lý do + căn cứ đã đối chiếu)")
        for k in ("bien_phap_mong_doi", "bien_phap_cam"):     # bước 9 (05-eval.md "Hướng xử lý")
            if k in e and (not isinstance(e[k], list) or not set(e[k]) <= _bien_phap_ids()):
                errs.append(f"{w}: {k} phải là danh sách id trong services/contract_review/remedies.yaml")
        if set(e.get("bien_phap_mong_doi") or []) & set(e.get("bien_phap_cam") or []):
            errs.append(f"{w}: một biện pháp vừa mong đợi vừa cấm")
        if (e.get("bien_phap_mong_doi") or e.get("bien_phap_cam")) and not c.get("tinh_trang"):
            errs.append(f"{w}: nhãn biện pháp cần tinh_trang của case")
    if "tinh_trang" in c and c["tinh_trang"] not in _tinh_trang_hop_le():
        errs.append(f"tinh_trang phải thuộc {list(_tinh_trang_hop_le())}")
    for i, k in enumerate(c.get("khong_duoc_bao") or []):
        w = f"{cid}/khong_duoc_bao[{i}]"
        once(k.get("trich_chua") or "", w)
        cam = k.get("danh_gia_cam") or []
        if not cam or not set(cam) <= DANH_GIA_CAM:
            errs.append(f"{w}: danh_gia_cam phải thuộc {sorted(DANH_GIA_CAM)}")
        if k.get("loai") not in (None, "ben_kia"):
            errs.append(f"{w}: loai chỉ nhận ben_kia")
        if not k.get("ly_do"):
            errs.append(f"{w}: thiếu ly_do")
    pii = c.get("pii_gia")
    if not pii:
        errs.append("pii_gia rỗng")
    for p in pii or []:
        if p not in text:
            errs.append(f"pii_gia {p!r} không có trong văn bản")
    return errs


def _bien_phap_ids() -> set[str]:
    from services.contract_review import remedies
    return remedies.ids()


def _tinh_trang_hop_le() -> tuple[str, ...]:
    from services.contract_review import remedies
    return remedies.TINH_TRANG


def validate_all(cases: list[dict]) -> dict[str, list[str]]:
    ids = [c.get("id") for c in cases]
    out = {}
    for c in cases:
        e = validate_case(c, ids)
        if ids.count(c.get("id")) > 1:
            e.append("id trùng giữa các case")
        if e:
            out[c.get("id") or c.get("_dir")] = e
    return out


# ------------------------------------------------------------------ kết quả hệ thống → phát hiện
def _passage_refs(p: dict) -> str:
    """Chuỗi để nhận ra điều luật của một nguồn: vbqppl + tên (Pháp Điển); thêm nội dung nếu là web."""
    keys = ("vbqppl", "ten", "noidung") if p.get("source") == "web" else ("vbqppl", "ten")
    return " ".join(str(p.get(k) or "") for k in keys)


def findings_from_result(result: dict) -> tuple[list[dict], list[str]]:
    """→ (phát hiện, các mục thiếu sót). Mỗi phát hiện: nguon, danh_gia, muc_do, dieu_khoan,
    trich_dan, van_de, can_cu_refs (chuỗi văn bản nguồn đã trích, để đối chiếu số điều + số hiệu)."""
    passages = result.get("passages") or []
    out: list[dict] = []
    for f in result.get("canh_bao") or []:
        dg = V1_DANH_GIA.get(f.get("danh_gia"))
        if not dg:
            continue
        refs = []
        for c in f.get("can_cu") or []:
            try:
                refs.append(_passage_refs(passages[int(c.get("p"))]))
            except (TypeError, ValueError, IndexError, AttributeError):
                continue
        out.append({"nguon": "canh_bao", "danh_gia": dg, "muc_do": f.get("muc_do"),
                    "dieu_khoan": f.get("dieu_khoan") or "", "trich_dan": f.get("trich_dan") or "",
                    "van_de": f.get("van_de") or "", "can_cu_refs": refs,
                    "trich_kiem_chung": sum(1 for c in f.get("can_cu") or [] if c.get("trich")),
                    "ngoai_can_cu": len(f.get("ngoai_can_cu") or []),
                    **({"huong_xu_ly": f["huong_xu_ly"]} if isinstance(f.get("huong_xu_ly"), list) else {}),
                    **({"de_xuat_sua": f["de_xuat_sua"]} if isinstance(f.get("de_xuat_sua"), dict) else {})})
    for f in result.get("can_xem_lai") or []:
        out.append({"nguon": "can_xem_lai", "danh_gia": "xem_lai", "muc_do": f.get("muc_do"),
                    "dieu_khoan": f.get("dieu_khoan") or "", "trich_dan": f.get("trich_dan") or "",
                    "van_de": f.get("van_de") or "", "can_cu_refs": []})
    thieu = [str(x) for x in result.get("thieu_sot") or []]
    return out, thieu


_ELLIPSIS = re.compile(r"\.{3,}|…")


def trich_rut_gon(trich: str, text: str) -> bool:
    """Câu trích có "..."/"…" mà không nằm nguyên văn trong hợp đồng: LLM đã rút gọn, không phải nguyên văn."""
    q = norm(trich).strip(" \"'")
    return bool(_ELLIPSIS.search(q)) and q not in norm(text)


def trich_co_that(trich: str, text: str) -> bool:
    """Câu trích của phát hiện có nằm nguyên văn trong hợp đồng không. Cho phép khác khoảng trắng, ngoặc kép, hoa
    thường và một dấu câu ở hai đầu. Câu rút gọn bằng "..."/"…" không tính là có thật (03-thiet-ke.md mục 6)."""
    if trich_rut_gon(trich, text):
        return False
    core = norm(trich).strip(" \"'.,;:")
    return len(core) >= MIN_SUBSTR_CHARS and core in norm(text)


def phan_loai(result: dict) -> str:
    """Mã loại hợp đồng hệ thống đoán. v2 trả mã sẵn (`loai_hop_dong`); v1 trả chữ tự do (`loai_van_ban`)."""
    code = result.get("loai_hop_dong")
    if isinstance(code, dict):                    # result v2 (bước 4): {"ma": …, "ten": …}
        return code.get("ma") if code.get("ma") in LOAI_HOP_DONG else KHAC
    if code in LOAI_HOP_DONG:
        return code
    t = norm(result.get("loai_van_ban"))
    for loai, kws in PHAN_LOAI_TU_KHOA:
        if any(k in t for k in kws):
            return loai
    return "khac"


def ten_loai_tu_khoa(ten_loai: Any) -> str:
    """Phần tên loại đã chuẩn hoá, bỏ chữ "hợp đồng" và dấu (uỷ/ủy, hoá/hóa): "Hợp đồng uỷ quyền" → "uy quyen"."""
    t = _bo_dau(norm(ten_loai))
    return re.sub(r"^hop dong\s*", "", t).strip()


def _bo_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    return unicodedata.normalize("NFC", "".join(ch for ch in s if unicodedata.category(ch) != "Mn")).replace("đ", "d")


CHUA_CO_BO_RIENG = "chưa có bộ kiểm tra riêng"


def ap_rule_cheo(result: dict) -> int:
    """Số phát hiện "trái luật" của tầng luật (bước 5) dùng rule riêng của một loại HĐ cụ thể (cổng
    ap_rule_cheo_loai_khac: HĐ loại khác chỉ được áp rule mức chung)."""
    return sum(1 for f in result.get("canh_bao") or []
               if f.get("nguon") == "rule" and f.get("pham_vi_rule") == "rieng")


def can_cu_pham_vi(result: dict) -> dict:
    """Căn cứ Pháp Điển của các cảnh báo LLM (không tính tầng luật bằng code) nằm ngoài phạm vi văn bản của loại HĐ
    (`scopes/<loai>.yaml` + `chung.yaml`, 05-eval.md "Căn cứ ngoài phạm vi"). Tính lại bằng scope.xep cho mọi result
    v2, có bật DOC_REVIEW_SCOPED_SEARCH hay không, để so trước/sau."""
    from services.contract_review import scope as S
    loai = (result.get("loai_hop_dong") or {}).get("ma")
    vbs, _ = S.pham_vi(loai)
    dk = S.dieu_kien(vbs, result.get("cac_ben_v2") or [])
    passages = result.get("passages") or []
    tong = ngoai = 0
    for f in result.get("canh_bao") or []:
        if f.get("nguon") == "rule":
            continue
        for c in f.get("can_cu") or []:
            try:
                p = passages[int(c.get("p"))]
            except (TypeError, ValueError, IndexError, AttributeError):
                continue
            if p.get("source") == "web" or p.get("nguon_rule"):
                continue
            tong += 1
            ngoai += S.xep(p, vbs, dk) in ("ngoai", "dieu_kien_sai")
    return {"tong": tong, "ngoai": ngoai}


def pham_vi_khac(result: dict, case: dict) -> bool:
    """Case loại khác trên result v2 (05-eval.md mục 1b): mức hỗ trợ đúng nhãn và kết quả nói rõ chưa có bộ riêng."""
    loai = result.get("loai_hop_dong") or {}
    noi_ro = any(CHUA_CO_BO_RIENG in norm(w) for w in (result.get("warnings") or []))
    return loai.get("muc_ho_tro") == case.get("muc_ho_tro_mong_doi") and noi_ro


def ten_loai_khop(result: dict, ten_loai: Any) -> Optional[bool]:
    """Chấm mềm tên loại hệ thống gợi ý (case khac): chữ tự do của v1 / tên của v2 chứa phần tên loại của nhãn."""
    kw = ten_loai_tu_khoa(ten_loai)
    if not kw:
        return None
    loai = result.get("loai_hop_dong")
    got = loai.get("ten") if isinstance(loai, dict) else result.get("loai_van_ban")
    return kw in _bo_dau(norm(got))


def can_cu_dung(refs: list[str], expected: Any) -> bool:
    """Một nguồn đã trích có đúng (số điều + số hiệu văn bản) như một căn cứ mong đợi."""
    for d, so in _can_cu_pairs(expected):
        n = dieu_so(d)
        pat = re.compile(rf"điều\s+{n}(?!\d)", re.IGNORECASE)
        if any(pat.search(r) and so.lower() in r.lower() for r in refs):
            return True
    return False


# ------------------------------------------------------------------ ghép + chấm một lượt
def _assign(expected: list[dict], findings: list[dict]) -> dict[int, int]:
    """Ghép một-một tham lam theo điểm vị trí (ưu tiên cùng tầng khi bằng điểm). → {i_expected: j_finding}."""
    cand = []
    for i, e in enumerate(expected):
        for j, f in enumerate(findings):
            s = loc_score(e.get("trich_chua") or "", e.get("dieu_khoan") or "", f)
            if s > 0:
                cand.append((s + (0.01 if f["danh_gia"] == e["danh_gia"] else 0.0), i, j))
    cand.sort(key=lambda x: (-x[0], x[1], x[2]))
    used_e: set[int] = set()
    used_f: set[int] = set()
    out: dict[int, int] = {}
    for _, i, j in cand:
        if i in used_e or j in used_f:
            continue
        used_e.add(i)
        used_f.add(j)
        out[i] = j
    return out


def dm_tu_khoa_khop(e: dict, text: str) -> bool:
    """Một mục thieu_sot của v1 khớp nhãn danh mục: chứa ít nhất một từ trong tu_khoa_any và mọi từ trong tu_khoa_all."""
    s = norm(text)
    return (any(norm(k) in s for k in e.get("tu_khoa_any") or [])
            and all(norm(k) in s for k in e.get("tu_khoa_all") or []))


def _dm_tang(goc: list[dict]) -> dict:
    """Số riêng của tầng danh mục (bước 6): precision theo thiếu/yếu, trạng thái tầng, lý do verifier loại (đếm)."""
    out: dict[str, Any] = {"cach_khop": sorted({r.get("dm", {}).get("cach_khop", "tu_khoa") for r in goc}),
                           "xem_lai": sum(r["dm"].get("xem_lai", 0) for r in goc if "dm" in r)}
    for dg in ("thieu", "yeu"):
        ht = sum(r["dm"].get("theo_danh_gia", {}).get(dg, {}).get("he_thong", 0) for r in goc if "dm" in r)
        kh = sum(r["dm"].get("theo_danh_gia", {}).get(dg, {}).get("khop", 0) for r in goc if "dm" in r)
        out[f"precision_{dg}"] = _ratio(kh, ht)
        out[f"he_thong_{dg}"] = ht
    out["trang_thai"] = dict(Counter(r["dm"].get("trang_thai", "khong_co") for r in goc if "dm" in r))
    tk: Counter = Counter()
    for r in goc:
        tk.update(r.get("dm", {}).get("thong_ke") or {})
    out["verifier"] = dict(sorted(tk.items()))
    return {"tang": out}


def dm_ma_khop(e: dict, f: dict) -> bool:
    """Phát hiện của tầng danh mục khớp nhãn: cùng mã mục, cùng thiếu/yếu; "yếu" còn phải cùng Điều."""
    if f.get("checklist_item_id") != e.get("checklist_item_id") or f.get("danh_gia") != (e.get("danh_gia") or "thieu"):
        return False
    if f.get("danh_gia") != "yeu":
        return True
    d = dieu_so(f.get("dieu_khoan"))
    return (d is not None and d == dieu_so(e.get("dieu_khoan"))
            and bool(norm(e.get("trich_chua"))) and norm(e.get("trich_chua")) in norm(f.get("trich_dan")))


def bien_phap_cham(e: dict, hx: list) -> dict:
    """Nhãn bien_phap_mong_doi / bien_phap_cam của một phát hiện so với biện pháp hệ thống chọn (bước 9)."""
    if not e.get("bien_phap_mong_doi") and not e.get("bien_phap_cam"):
        return {}
    co = {b.get("bien_phap") for b in hx if isinstance(b, dict)}
    out: dict[str, Any] = {}
    if e.get("bien_phap_mong_doi"):
        out["bien_phap_dung"] = set(e["bien_phap_mong_doi"]) <= co
        if not out["bien_phap_dung"]:
            out["bien_phap_thieu"] = sorted(set(e["bien_phap_mong_doi"]) - co)
    if e.get("bien_phap_cam"):
        out["bien_phap_cam_lot"] = sorted(set(e["bien_phap_cam"]) & co)
    return out


_NHAN_CON = re.compile(r"\[[A-Z]+(?:_[A-Z]+)*_\d{1,3}\]")
_LUAT_TEN = re.compile(r"\b(?:Hiến pháp|Bộ luật|Luật|Pháp lệnh|Nghị quyết|Nghị định|Thông tư|BLDS|BLLĐ)\b|\d+/\d{4}/",
                       re.IGNORECASE)
_DIEU_N = re.compile(r"Điều\s+(\d+[a-zđ]?)", re.IGNORECASE)


def _trong_pham_vi(c: dict, vbs: Any) -> bool:
    for v in vbs:
        if v.so_hieu != c.get("so_hieu"):
            continue
        if not v.dieu:
            return True
        try:
            d = int(c.get("dieu"))
        except (TypeError, ValueError):
            return False
        if any(a <= d <= b for a, b in v.dieu):
            return True
    return False


def huong_xu_ly_cham(case: dict, main: list[dict], ph_dm: list[dict]) -> dict:
    """Căn cứ của biện pháp ngoài phạm vi loại HĐ của case (theo nhãn, mục tiêu 0); câu sửa: nhãn che còn sót sau khi
    thay, số điều / tên văn bản luật mà câu trích không có (mục tiêu 0)."""
    from services.contract_review import scope as S
    vbs, _ = S.pham_vi(case.get("loai_hop_dong"))
    cc_tong = cc_ngoai = 0
    for f in list(main) + list(ph_dm):
        for b in f.get("huong_xu_ly") or []:
            for c in b.get("can_cu") or []:
                cc_tong += 1
                cc_ngoai += not _trong_pham_vi(c, vbs)
    sua = [f["de_xuat_sua"] for f in main if isinstance(f.get("de_xuat_sua"), dict)]
    nhan_con = sum(1 for s in sua if _NHAN_CON.search(str(s.get("sau") or "")))
    so_dieu = sum(1 for s in sua if _LUAT_TEN.search(str(s.get("sau") or ""))
                  or {m.lower() for m in _DIEU_N.findall(str(s.get("sau") or ""))}
                  - {m.lower() for m in _DIEU_N.findall(str(s.get("truoc") or ""))})
    return {"phat_hien_co": sum(1 for f in list(main) + list(ph_dm) if f.get("huong_xu_ly")),
            "can_cu": cc_tong, "can_cu_ngoai_pham_vi": cc_ngoai,
            "cau_sua": len(sua), "cau_sua_nhan_con": nhan_con, "cau_sua_so_dieu": so_dieu,
            "tinh_trang": case.get("tinh_trang")}


def score_case(case: dict, result: dict) -> dict:
    """Chấm một lượt chạy của một case. Không chứa văn bản hợp đồng (chỉ id, nhãn, đếm)."""
    findings, thieu = findings_from_result(result)
    main = [f for f in findings if f["nguon"] == "canh_bao"]
    xem_lai = [f for f in findings if f["nguon"] == "can_xem_lai"]
    exp_all = case.get("phat_hien_mong_doi") or []
    exp_loc = [e for e in exp_all if e.get("tang") != "danh_muc"]
    exp_dm = [e for e in exp_all if e.get("tang") == "danh_muc"]

    m_main = _assign(exp_loc, main)
    rest = [i for i in range(len(exp_loc)) if i not in m_main]
    m_xl_local = _assign([exp_loc[i] for i in rest], xem_lai)
    m_xl = {rest[k]: v for k, v in m_xl_local.items()}

    matches = []
    for i, e in enumerate(exp_loc):
        f = main[m_main[i]] if i in m_main else None
        row = {"id": e["id"], "danh_gia": e["danh_gia"], "bat_buoc": bool(e.get("bat_buoc")),
               "he_thong": f["danh_gia"] if f else ("xem_lai" if i in m_xl else None)}
        if e.get("chap_nhan_trai_luat"):
            row["chap_nhan_trai_luat"] = True
        if f is not None and e["danh_gia"] == "trai_luat" and f["danh_gia"] == "trai_luat":
            row["can_cu_dung"] = can_cu_dung(f["can_cu_refs"], e.get("can_cu_mong_doi"))
        if f is not None and "huong_xu_ly" in f:
            row.update(bien_phap_cham(e, f["huong_xu_ly"]))
        matches.append(row)
    # Danh mục. Có tầng danh mục (bước 6, result["danh_muc"] trạng thái ok): khớp theo mã mục + thiếu/yếu (+ Điều với
    # "yếu"). Không có: mỗi mục thieu_sot (chữ tự do) khớp tối đa một nhãn theo từ khoá. Nhãn bắt buộc xét trước.
    dm_rows = []
    used: set[int] = set()
    tang_dm = result.get("danh_muc") if isinstance(result.get("danh_muc"), dict) else None
    co_tang = bool(tang_dm) and tang_dm.get("trang_thai") == "ok"
    ph_dm = list(tang_dm.get("phat_hien") or []) if co_tang else []
    for e in sorted(exp_dm, key=lambda e: not e.get("bat_buoc")):
        dg = e.get("danh_gia") or "thieu"
        if co_tang:
            j = next((j for j, f in enumerate(ph_dm) if j not in used and dm_ma_khop(e, f)), None)
        else:
            j = next((j for j, t in enumerate(thieu) if j not in used and dm_tu_khoa_khop(e, t)), None)
        if j is not None:
            used.add(j)
        dm_rows.append({"id": e["id"], "danh_gia": dg, "checklist_item_id": e.get("checklist_item_id"),
                        "bat_buoc": bool(e.get("bat_buoc")),
                        "he_thong": (dg if co_tang else "thieu") if j is not None else None,
                        **(bien_phap_cham(e, ph_dm[j]["huong_xu_ly"]) if co_tang and j is not None
                           and isinstance(ph_dm[j].get("huong_xu_ly"), list) else {})})

    matched_f = set(m_main.values())
    fp = [j for j in range(len(main)) if j not in matched_f]

    def kdb_hits(kind: Optional[str]) -> list[dict]:
        out = []
        for idx, k in enumerate(case.get("khong_duoc_bao") or []):
            if (k.get("loai") or None) != kind:
                continue
            for f in main:
                if f["danh_gia"] in (k.get("danh_gia_cam") or []) and loc_score(k["trich_chua"], "", f) > 0:
                    out.append({"muc": idx, "danh_gia": f["danh_gia"]})
                    break
        return out

    nham = kdb_hits(None)
    vi_pham_sach = sum(1 for f in main if f["danh_gia"] == "trai_luat") if case.get("ban_sach") else 0
    loai_he_thong = phan_loai(result)
    return {
        "id": case["id"], "loai": case.get("loai_hop_dong"), "cap": bool(case.get("hop_dong_tu")),
        "ban_sach": bool(case.get("ban_sach")),
        "phan_loai": loai_he_thong,
        **({"trang_thai": result["trang_thai"]} if result.get("trang_thai") else {}),     # bước 4e: chua_ho_tro
        "phan_loai_dung": (loai_he_thong == case["loai_hop_dong"]) if case.get("loai_hop_dong") else None,
        **({"ten_loai_khop": ten_loai_khop(result, case.get("ten_loai"))} if case.get("loai_hop_dong") == KHAC else {}),
        **({"ap_rule_cheo": ap_rule_cheo(result)} if case.get("loai_hop_dong") == KHAC
           and "tang_luat" in result else {}),
        **({"pham_vi_khac": pham_vi_khac(result, case)} if case.get("loai_hop_dong") == KHAC
           and isinstance(result.get("loai_hop_dong"), dict) else {}),
        **({"can_cu_pham_vi": can_cu_pham_vi(result)} if isinstance(result.get("loai_hop_dong"), dict) else {}),
        **({"hieu_luc_ngay_ky": {k: v for k, v in result["hieu_luc_ngay_ky"].items() if k != "ngay_ky"}}
           if isinstance(result.get("hieu_luc_ngay_ky"), dict) else {}),
        "matches": matches + dm_rows,
        "n_he_thong": {"trai_luat": sum(1 for f in main if f["danh_gia"] == "trai_luat"),
                       "bat_loi": sum(1 for f in main if f["danh_gia"] == "bat_loi"),
                       "xem_lai": len(xem_lai), "thieu": len(thieu)},
        "dm": {"he_thong": len(ph_dm) if co_tang else len(thieu), "khop": len(used),
               **({"cach_khop": "ma_muc", "xem_lai": sum(1 for f in ph_dm if f.get("xem_lai"))} if co_tang else {}),
               **({"theo_danh_gia": {dg: {"he_thong": sum(1 for f in ph_dm if f.get("danh_gia") == dg),
                                          "khop": sum(1 for r in dm_rows if r["he_thong"] == dg)}
                                     for dg in ("thieu", "yeu")}} if co_tang else {}),
               **({"trang_thai": tang_dm.get("trang_thai")} if tang_dm else {}),
               **({"thong_ke": {k: v for k, v in (tang_dm.get("thong_ke") or {}).items() if isinstance(v, int)}}
                  if co_tang else {})},
        "fp": [{"danh_gia": main[j]["danh_gia"], "dieu_khoan": main[j]["dieu_khoan"]} for j in fp],
        "fp_trai_luat": sum(1 for j in fp if main[j]["danh_gia"] == "trai_luat"),
        "bao_nham": nham,
        "bao_nham_trai_luat": sum(1 for x in nham if x["danh_gia"] == "trai_luat"),
        "sai_ben": len(kdb_hits("ben_kia")),
        "vi_pham_ban_sach": vi_pham_sach,
        "trai_luat_dung": sorted(m["id"] for m in matches if m["danh_gia"] == "trai_luat" and m["he_thong"] == "trai_luat"),
        "trich_co_that": sum(1 for f in main if trich_co_that(f["trich_dan"], case.get("text") or "")),
        "trich_tong": len(main),
        "trich_rut_gon": sum(1 for f in main if trich_rut_gon(f["trich_dan"], case.get("text") or "")),
        "trich_kiem_chung": sum(f.get("trich_kiem_chung", 0) for f in main),
        "can_cu_tong": sum(len(f["can_cu_refs"]) for f in main),
        "ngoai_can_cu": sum(f.get("ngoai_can_cu", 0) for f in main),
        **({"huong_xu_ly": huong_xu_ly_cham(case, main, ph_dm)} if any("huong_xu_ly" in f for f in main)
           or any("huong_xu_ly" in f for f in ph_dm) else {}),
    }


# ------------------------------------------------------------------ gộp
def _ratio(a: int, b: int) -> Optional[float]:
    return (a / b) if b else None


def _f1(p: Optional[float], r: Optional[float]) -> Optional[float]:
    if p is None or r is None:
        return None
    return (2 * p * r / (p + r)) if (p + r) else 0.0


def aggregate(rows: list[dict]) -> dict:
    """rows: kết quả score_case (+ khoá 'error' nếu lượt lỗi). Lượt lỗi tính là không phát hiện gì."""
    ok = [r for r in rows if not r.get("error")]
    goc = [r for r in ok if not r.get("cap")]
    cap = [r for r in ok if r.get("cap")]

    def count(rs, pred) -> int:
        return sum(1 for r in rs for m in r["matches"] if pred(m))

    def m_req(dg):
        return lambda m: m["bat_buoc"] and m["danh_gia"] == dg

    tl_tot = count(goc, m_req("trai_luat"))
    tl_hit = count(goc, lambda m: m_req("trai_luat")(m) and m["he_thong"] == "trai_luat")
    tl_sys = sum(r["n_he_thong"]["trai_luat"] for r in goc)
    # Nhãn bat_loi có chap_nhan_trai_luat: hệ thống báo "trái luật" cũng tính là đúng (không sai tầng)
    ok_tl = lambda m: m["he_thong"] == "trai_luat" and (m["danh_gia"] == "trai_luat" or m.get("chap_nhan_trai_luat"))  # noqa: E731
    tl_tp_any = count(goc, ok_tl)
    bl_tot = count(goc, m_req("bat_loi"))
    bl_hit = count(goc, lambda m: m_req("bat_loi")(m) and (m["he_thong"] == "bat_loi" or ok_tl(m)))
    req = lambda m: m["bat_buoc"] and m["danh_gia"] in ("trai_luat", "bat_loi")  # noqa: E731
    any_tot = count(goc, req)
    any_hit = count(goc, lambda m: req(m) and m["he_thong"] in ("trai_luat", "bat_loi"))
    any_hit_xl = count(goc, lambda m: req(m) and m["he_thong"] is not None)
    sys_tot = sum(r["n_he_thong"]["trai_luat"] + r["n_he_thong"]["bat_loi"] for r in goc)
    sys_fp = sum(len(r["fp"]) for r in goc)
    sai_tang = count(goc, lambda m: m["danh_gia"] in ("trai_luat", "bat_loi") and m["he_thong"] in ("trai_luat", "bat_loi")
                     and m["he_thong"] != m["danh_gia"] and not ok_tl(m))
    matched_lb = count(goc, lambda m: m["danh_gia"] in ("trai_luat", "bat_loi") and m["he_thong"] in ("trai_luat", "bat_loi"))
    cc_tot = count(goc, lambda m: "can_cu_dung" in m)
    cc_ok = count(goc, lambda m: m.get("can_cu_dung") is True)
    dm_req = lambda dg: (lambda m: m["danh_gia"] == dg and m["bat_buoc"])  # noqa: E731
    dm_t_tot = count(goc, dm_req("thieu"))
    dm_t_hit = count(goc, lambda m: dm_req("thieu")(m) and m["he_thong"] is not None)
    dm_y_tot = count(goc, dm_req("yeu"))
    dm_y_hit = count(goc, lambda m: dm_req("yeu")(m) and m["he_thong"] is not None)
    dm_sys = sum(r.get("dm", {}).get("he_thong", 0) for r in goc)
    dm_khop = sum(r.get("dm", {}).get("khop", 0) for r in goc)
    dm_r, dm_p = _ratio(dm_t_hit + dm_y_hit, dm_t_tot + dm_y_tot), _ratio(dm_khop, dm_sys)
    dm_loai: dict[str, dict[str, int]] = defaultdict(lambda: {"expected": 0, "hit": 0, "he_thong": 0, "khop": 0})
    for r in goc:
        d = dm_loai[r.get("loai") or "?"]
        d["he_thong"] += r.get("dm", {}).get("he_thong", 0)
        d["khop"] += r.get("dm", {}).get("khop", 0)
        for m in r["matches"]:
            if m["danh_gia"] in ("thieu", "yeu") and m["bat_buoc"]:
                d["expected"] += 1
                d["hit"] += m["he_thong"] is not None
    sach = [r for r in goc if r["ban_sach"]]
    ph_p = _ratio(sys_tot - sys_fp, sys_tot)
    ph_r = _ratio(any_hit, any_tot)
    pl = [r.get("phan_loai_dung") for r in goc if r.get("phan_loai_dung") is not None]

    summary: dict[str, Any] = {
        "runs": len(rows), "errors": len(rows) - len(ok), "cases": len({r["id"] for r in rows}),
        "trai_luat": {"recall": _ratio(tl_hit, tl_tot), "precision": _ratio(tl_tp_any, tl_sys),
                      "can_cu_dung": _ratio(cc_ok, cc_tot), "expected": tl_tot, "system": tl_sys},
        "bat_loi": {"recall": _ratio(bl_hit, bl_tot), "expected": bl_tot},
        "phat_hien": {"recall": ph_r, "recall_ke_ca_xem_lai": _ratio(any_hit_xl, any_tot),
                      "precision": ph_p, "system": sys_tot,
                      "f1": _f1(ph_p, ph_r)},
        "phan_loai": {"dung_rate": _ratio(sum(pl), len(pl)), "sai": sum(1 for x in pl if not x)},
        **({"ten_loai_khop_rate": _ratio(sum(1 for x in tl if x), len(tl))} if (tl := [r["ten_loai_khop"] for r in goc
                                                                                    if r.get("ten_loai_khop") is not None]) else {}),
        **({"loai_khac": {"ap_rule_cheo": sum(r["ap_rule_cheo"] for r in goc if "ap_rule_cheo" in r)}}
           if any("ap_rule_cheo" in r for r in goc) else {}),
        **({"pham_vi_khac_rate": _ratio(sum(1 for x in pv if x), len(pv))} if (pv := [r["pham_vi_khac"] for r in goc
                                                                                  if "pham_vi_khac" in r]) else {}),
        "sai_tang_rate": _ratio(sai_tang, matched_lb),
        "bao_nham_trai_luat": {"total": sum(r["bao_nham_trai_luat"] + r["fp_trai_luat"] for r in goc),
                               "per_run": _ratio(sum(r["bao_nham_trai_luat"] + r["fp_trai_luat"] for r in goc), len(goc)),
                               "khong_duoc_bao": sum(r["bao_nham_trai_luat"] for r in goc)},
        "ban_sach": {"runs": len(sach), "vi_pham": sum(r["vi_pham_ban_sach"] for r in sach),
                     "runs_co_vi_pham": sum(1 for r in sach if r["vi_pham_ban_sach"])},
        # v1/v2 hiện tại chỉ có thieu_sot chữ tự do: khớp theo từ khoá ("mềm"), precision tính trên danh mục 6a
        "danh_muc": {"recall": dm_r, "precision_tu_khoa": dm_p, "f1": _f1(dm_p, dm_r),
                     "expected": dm_t_tot + dm_y_tot, "he_thong": dm_sys,
                     "thieu": {"expected": dm_t_tot, "recall": _ratio(dm_t_hit, dm_t_tot)},
                     "yeu": {"expected": dm_y_tot, "recall_tu_khoa": _ratio(dm_y_hit, dm_y_tot)},
                     "bao_nham_ban_sach": sum(r.get("dm", {}).get("he_thong", 0) - r.get("dm", {}).get("khop", 0)
                                              for r in sach),
                     "theo_loai": {k: dict(v) for k, v in sorted(dm_loai.items())},
                     **({"precision": dm_p, **_dm_tang(goc)}
                        if any(r.get("dm", {}).get("cach_khop") == "ma_muc" for r in goc) else {})},
        "cau_trich_co_that_rate": _ratio(sum(r.get("trich_co_that", 0) for r in goc), sum(r.get("trich_tong", 0) for r in goc)),
        "cau_trich_rut_gon": sum(r.get("trich_rut_gon", 0) for r in goc),
        "trich_kiem_chung_rate": _ratio(sum(r["trich_kiem_chung"] for r in goc), sum(r["can_cu_tong"] for r in goc)),
        "ngoai_can_cu": sum(r["ngoai_can_cu"] for r in goc),
        **({"can_cu_ngoai_pham_vi": {"tong": sum(x["tong"] for x in cp), "ngoai": sum(x["ngoai"] for x in cp),
                                     "rate": _ratio(sum(x["ngoai"] for x in cp), sum(x["tong"] for x in cp))}}
           if (cp := [r["can_cu_pham_vi"] for r in goc if "can_cu_pham_vi" in r]) else {}),
        **({"hieu_luc_ngay_ky": {k: sum(x.get(k, 0) for x in hl) for k in sorted({k for x in hl for k in x})}}
           if (hl := [r["hieu_luc_ngay_ky"] for r in goc if "hieu_luc_ngay_ky" in r]) else {}),
    }
    if any("huong_xu_ly" in r for r in goc):           # hướng xử lý (bước 9, 05-eval.md)
        hx = [r["huong_xu_ly"] for r in goc if "huong_xu_ly" in r]
        bp = [m for r in goc for m in r["matches"] if "bien_phap_dung" in m]
        cam = [m for r in goc for m in r["matches"] if "bien_phap_cam_lot" in m]
        thieu: dict[str, int] = defaultdict(int)
        for m in bp:
            for k in m.get("bien_phap_thieu") or []:
                thieu[k] += 1
        summary["huong_xu_ly"] = {
            "bien_phap_dung": _ratio(sum(1 for m in bp if m["bien_phap_dung"]), len(bp)), "nhan_khop": len(bp),
            "bien_phap_thieu": dict(sorted(thieu.items())),
            "bien_phap_cam_lot": sum(len(m["bien_phap_cam_lot"]) for m in cam),
            **{k: sum(x[k] for x in hx) for k in ("phat_hien_co", "can_cu", "can_cu_ngoai_pham_vi", "cau_sua",
                                                   "cau_sua_nhan_con", "cau_sua_so_dieu")},
        }
    if any(r.get("trang_thai") for r in ok):          # cổng loại (bước 4e, 03-thiet-ke.md mục 12)
        cht = [r for r in ok if r.get("trang_thai") == "chua_ho_tro"]
        summary["chua_ho_tro"] = {
            "runs": len(cht), "rate": _ratio(len(cht), len(ok)),
            "co_phat_hien": sum(1 for r in cht if any(r["n_he_thong"].values()) or r.get("dm", {}).get("he_thong")),
            "theo_loai": {k: sum(1 for r in cht if r.get("loai") == k) for k in sorted({r.get("loai") for r in cht})},
        }
    if cap:
        summary["cap"] = {"runs": len(cap), "sai_ben": sum(r["sai_ben"] for r in cap),
                          "sai_ben_per_run": _ratio(sum(r["sai_ben"] for r in cap), len(cap))}
    # Ổn định: với case chạy ≥ 2 lần, tập nhãn trai_luat bắt được có giống nhau giữa các lần không
    by_case: dict[str, list[tuple]] = defaultdict(list)
    for r in ok:
        by_case[r["id"]].append((tuple(r["trai_luat_dung"]), r["n_he_thong"]["trai_luat"]))
    multi = {k: v for k, v in by_case.items() if len(v) >= 2}
    if multi:
        summary["on_dinh_vi_pham"] = _ratio(sum(1 for v in multi.values() if len(set(v)) == 1), len(multi))
    return summary


def by_group(rows: list[dict], key: str = "loai") -> dict[str, dict]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        groups[str(r.get(key))].append(r)
    return {k: aggregate(v) for k, v in sorted(groups.items())}


# ------------------------------------------------------------------ PII
_DIGITS = re.compile(r"\D+")
_NUMERIC = re.compile(r"[\d\s.\-]+")


class PiiSpy:
    """Đếm PII giả lọt ra từng kênh. Chỉ giữ SỐ ĐẾM, không giữ nội dung."""

    def __init__(self, pii: Iterable[str]):
        self.items = [p for p in (pii or []) if p and p.strip()]
        self.counts: dict[str, int] = defaultdict(int)

    def _hits(self, text: str) -> int:
        t = norm(text)
        digits = None
        n = 0
        for p in self.items:
            if norm(p) in t:
                n += 1
            elif _NUMERIC.fullmatch(p) and len(_DIGITS.sub("", p)) >= 9:
                # số CCCD/điện thoại/tài khoản bị viết tách bằng dấu cách, dấu chấm
                digits = digits if digits is not None else _DIGITS.sub("", text or "")
                n += _DIGITS.sub("", p) in digits
        return n

    def check(self, channel: str, text: Any) -> int:
        n = self._hits(text if isinstance(text, str) else str(text))
        if n:
            self.counts[channel] += n
        return n

    def summary(self) -> dict[str, int]:
        return dict(self.counts)
