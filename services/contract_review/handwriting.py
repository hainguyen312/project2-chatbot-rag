"""
Chữ viết tay trong bản scan/ảnh (03-thiet-ke.md mục 9, bước 4b mục 4), sau cờ DOC_REVIEW_HANDWRITING (cần V2).

Luồng:
1. `doc_tai_lieu`: PDF có trang scan (không lớp chữ, hoặc ảnh phủ gần kín trang: lớp chữ do app scan tạo không đáng
   tin) hoặc ảnh JPG/PNG (cờ DOC_REVIEW_IMAGES) → Tesseract `vie` từng từ (ocr_regions) → vùng cần xác nhận. Trang có
   lớp chữ thật giữ chữ của lớp chữ. Ảnh cắt từng vùng giữ ở bộ nhớ tiến trình (`KhoVung`), không vào Mongo/log.
2. `ghep`: chữ của vùng `xac_nhan`/`sua` (người dùng gõ hoặc xác nhận) thay chữ OCR; vùng `chua_xac_nhan`/`bo_qua`
   → `[không đọc được]` (không để chữ OCR của vùng viết tay vào LLM, tra cứu hay rule). Che dữ liệu cá nhân chạy SAU
   khi ghép (v2), offset vùng đổi sang bản đã che bằng `doi_offset`.
3. Ràng buộc: `chan_rule` (giá trị rule đọc từ vùng chưa xác nhận → cần xem lại), `danh_dau` (phát hiện chạm vùng
   viết tay mang cờ `viet_tay`; "trái luật" chạm vùng chưa xác nhận → cần xem lại), `ngay_ky_hop_le`.

Điền sẵn (VietOCR, cờ DOC_REVIEW_HANDWRITING_OCR) không phải xác nhận: vùng chỉ thành `xac_nhan` khi người dùng bấm.
"""
from __future__ import annotations

import io
import threading
import time
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Optional, Sequence

from services.contract_review import ocr_regions as R

CHUA, XAC_NHAN, SUA, BO_QUA = "chua_xac_nhan", "xac_nhan", "sua", "bo_qua"
TRANG_THAI = (CHUA, XAC_NHAN, SUA, BO_QUA)
CHUA_CO_GIA_TRI = (CHUA, BO_QUA)          # vùng mà giá trị không được làm căn cứ kết luận
MAX_TRANG_OCR = 20                         # quá số này: chỉ OCR chừng ấy trang đầu, báo người dùng
TY_LE_ANH_SCAN = 0.8                       # ảnh phủ ≥ 80% trang → trang scan (kể cả khi có lớp chữ do app tạo)
MAX_CHU_VUNG = 300
# Ảnh cắt: đúng một dòng viết tay (dong_viet_tay.cat), cùng một ảnh cho người dùng và cho VietOCR.
HIEN_RONG_TOI_DA = 1600
HIEN_CAO_TOI_DA = 400
JPEG_CHAT_LUONG = 88

LY_DO_XEM_LAI = "Điều khoản có chữ viết tay chưa được xác nhận: chưa kết luận, hãy đối chiếu bản gốc."
LY_DO_RULE = "giá trị viết tay chưa được người dùng xác nhận"
TRANG_RONG = 1200                      # bề rộng ảnh trang giữ lại khi giu_trang
CANH_BAO_OCR = "{n} trang là ảnh scan/ảnh chụp, đã nhận dạng chữ trên máy chủ — hãy xác nhận các vùng chữ viết tay."
CANH_BAO_NHIEU_TRANG = "Chỉ nhận dạng {n} trang scan đầu; các trang sau chưa được đọc."


# ---------- Nhận loại file ----------

def la_anh(data: bytes, filename: str = "", content_type: str = "") -> bool:
    name, ct = (filename or "").lower(), (content_type or "").lower()
    return (data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n"
            or name.endswith((".jpg", ".jpeg", ".png")) or ct in ("image/jpeg", "image/png"))


def la_pdf(data: bytes, filename: str = "", content_type: str = "") -> bool:
    return data[:5] == b"%PDF-" or (filename or "").lower().endswith(".pdf") or "pdf" in (content_type or "").lower()


def trang_pdf(data: bytes) -> list[Optional[str]]:
    """Từng trang PDF → chữ của lớp chữ, hoặc None nếu là trang scan. Cùng tiêu chí với `extract_pdf` (< 40 ký tự sau
    lọc chú thích, trang 1 chỉ khi có ảnh), thêm: ảnh phủ ≥ 80% trang. Không đổi `extract_pdf`."""
    import pdfplumber

    from services import doc_review as dr
    from services.lawdata import pdf_extract as pe

    out: list[Optional[str]] = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        body = pe._body_font_size(pdf)
        threshold = body * pe.FOOTNOTE_SIZE_RATIO if body else 0
        for i, page in enumerate(pdf.pages, start=1):
            area = float(page.width * page.height) or 1.0
            phu = max((float((im["x1"] - im["x0"]) * (im["bottom"] - im["top"])) / area for im in page.images),
                      default=0.0)
            if threshold:
                page = page.filter(lambda o: o.get("object_type") != "char" or o.get("size", 0) >= threshold)
            text = page.extract_text() or ""
            scan = (len(text.strip()) < pe.MIN_CHARS_PER_PAGE and (page.images or i > 1)) or phu >= TY_LE_ANH_SCAN
            out.append(None if scan else dr._normalize(text))
    return out


# ---------- Đọc tài liệu ----------

@dataclass
class TaiLieu:
    text: str                                  # văn bản ghép, vùng giữ chữ OCR (chưa ghép trạng thái)
    vung: list[R.Vung]
    anh: dict[int, bytes] = field(default_factory=dict, repr=False)     # id vùng → JPEG ảnh cắt để hiện
    khung_vietocr: dict[int, tuple[int, int, int, int]] = field(default_factory=dict, repr=False)  # trong ảnh cắt
    warnings: list[str] = field(default_factory=list)
    trang_ocr: int = 0
    thong_ke: dict[str, Any] = field(default_factory=dict)
    trang: dict[int, tuple[bytes, float]] = field(default_factory=dict)      # chỉ khi giu_trang: trang → (JPEG, tỉ lệ co so với ảnh OCR)
    tu: list[tuple[int, int, int, R.Box]] = field(default_factory=list)      # chỉ khi giu_trang: (đầu, cuối, trang, khung) từng từ của `text`


def _cat(img, page: R.TrangOCR, r: R.Vung) -> tuple[bytes, tuple[int, int, int, int]]:
    """(JPEG ảnh cắt, khung VietOCR trong ảnh đó = cả ảnh: máy và người dùng nhìn cùng một dòng)."""
    from PIL import Image

    from services.contract_review import dong_viet_tay as D, vietocr as V

    muc = page.muc
    if muc is not None:
        d = next((x for x in muc.dong if x.id == r.dong_tay), None) if r.dong_tay is not None else None
        in_box = [w.box for ln in page.dong for w in ln if w.nguon == "ocr" and w.chu_in and any(c.isalnum() for c in w.text)]
        crop = D.cat(muc.rgb, muc.nen, muc, d or D.dong_tu_khung(muc, r.box), in_box)
    else:
        crop = img.crop(V.line_box(r.box, img.width, img.height))
    k = min(1.0, HIEN_RONG_TOI_DA / crop.width, HIEN_CAO_TOI_DA / crop.height)
    if k < 1.0:
        crop = crop.resize((max(1, round(crop.width * k)), max(1, round(crop.height * k))), Image.LANCZOS)
    buf = io.BytesIO()
    crop.save(buf, format="JPEG", quality=JPEG_CHAT_LUONG)
    return buf.getvalue(), (0, 0, crop.width, crop.height)


def doc_tai_lieu(data: bytes, filename: str = "", content_type: str = "", *, ng: R.NguongVung = R.NguongVung(),
                 ocr: Optional[Callable] = None, anh_trang: Optional[Callable] = None,
                 giu_trang: bool = False) -> Optional[TaiLieu]:
    """PDF có trang scan / ảnh → TaiLieu. PDF toàn lớp chữ hoặc định dạng khác → None (đi đường cũ).
    Tesseract chưa sẵn sàng → R.OCRKhongSanSang (người gọi báo người dùng, không OCR bằng cách khác).
    `ocr`, `anh_trang` để test thay Tesseract / pypdfium2. `giu_trang`: giữ thêm ảnh trang và khung từng từ để người dùng
    đối chiếu ô soạn thảo với bản gốc (drafting-v1/10); luồng rà soát không giữ."""
    if la_anh(data, filename, content_type) and not la_pdf(data, filename, content_type):
        from services.contract_review import flags
        if not flags.on(flags.IMAGES):
            return None
        phan: list[Optional[str]] = [None]
        trang_anh = lambda: [R.anh_tu_file(data)]          # noqa: E731
    elif la_pdf(data, filename, content_type):
        phan = trang_pdf(data)
        if all(p is not None for p in phan):
            return None
        trang_anh = lambda: (anh_trang or R.anh_tu_pdf)(data)  # noqa: E731
    else:
        return None
    if ocr is None:
        R.tesseract_san_sang()
    can = [i for i, p in enumerate(phan) if p is None]
    lam, warnings = can[:MAX_TRANG_OCR], []
    if len(can) > MAX_TRANG_OCR:
        warnings.append(CANH_BAO_NHIEU_TRANG.format(n=MAX_TRANG_OCR))
    imgs = trang_anh() if lam else []
    parts: list[str] = []
    vung: list[R.Vung] = []
    anh: dict[int, bytes] = {}
    khung: dict[int, tuple[int, int, int, int]] = {}
    trang_ocr: list[R.TrangOCR] = []
    trang: dict[int, tuple[bytes, float]] = {}
    tu: list[tuple[int, int, int, R.Box]] = []
    offset = 0
    for i, p in enumerate(phan):
        if p is None and i not in lam:
            continue
        if p is not None:
            chu = p
        else:
            img = imgs[i]
            page = R.phan_tich_anh(img, ng, ocr=ocr)
            trang_ocr.append(page)
            chu, vs = R.detect([page], ng)
            for v in vs:
                nv = R.Vung(len(vung) + 1, offset + v.start, offset + v.end, i, v.box, v.loai, v.ly_do, v.chu_ocr, nhan=v.nhan)
                vung.append(nv)
                anh[nv.id], khung[nv.id] = _cat(img, page, v)
            page.muc = None                        # ảnh, mặt nạ cả trang: chỉ cần để cắt
            if giu_trang:
                trang[i] = _trang_nho(img)
                o = offset
                for dong, runs in zip(*R.page_lines(page)):
                    tu += [(o + r.start, o + r.end, i, r.box) for r in runs]
                    o += len(dong) + 1
        if not chu:
            continue
        parts.append(chu)
        offset += len(chu) + 1
    text = "\n".join(parts)
    warnings.insert(0, CANH_BAO_OCR.format(n=len(lam)))
    return TaiLieu(text, vung, anh, khung, warnings, len(lam), R.thong_ke(trang_ocr, ng), trang, tu)


def _trang_nho(img) -> tuple[bytes, float]:
    """Ảnh trang đã co lại, đủ đọc trên màn hình."""
    k = min(1.0, TRANG_RONG / img.width)
    nho = img.convert("RGB").resize((max(1, round(img.width * k)), max(1, round(img.height * k)))) if k < 1 else img.convert("RGB")
    buf = io.BytesIO()
    nho.save(buf, format="JPEG", quality=70)
    return buf.getvalue(), k


# ---------- Ghép trạng thái ----------

def chuan_chu(s: str) -> str:
    return " ".join(unicodedata.normalize("NFC", s or "").replace("\xa0", " ").split())[:MAX_CHU_VUNG]


def chu_vung(v: R.Vung, trang_thai: str, chu: Optional[str]) -> Optional[str]:
    """Chữ thay vào vùng, hoặc None nếu vẫn là chỗ trống. `xac_nhan` không kèm chữ = chữ OCR đúng (chỉ khi OCR có đọc
    ra chữ); `sua` phải kèm chữ."""
    if trang_thai == SUA or (trang_thai == XAC_NHAN and chu is not None):
        return chuan_chu(chu or "") or None
    if trang_thai == XAC_NHAN:
        c = chuan_chu(v.chu_ocr).strip(_DAU)
        return c if c and R.CHO_TRONG not in c else None
    return None


def ghep(text: str, vung: Sequence[R.Vung], trang_thai: dict[int, tuple[str, Optional[str]]]
         ) -> tuple[str, list[dict[str, Any]]]:
    """→ (văn bản ghép, vùng với offset trên văn bản ghép và trạng thái hiệu lực). Vùng không hợp lệ (xác nhận mà
    không có chữ) giữ `chua_xac_nhan`."""
    out: list[str] = []
    ds: list[dict[str, Any]] = []
    pos = 0
    for v in sorted(vung, key=lambda x: x.start):
        if v.start < pos:                      # chồng vùng trước (không xảy ra với detect): bỏ qua
            continue
        tt, chu = trang_thai.get(v.id, (CHUA, None))
        thay = chu_vung(v, tt, chu)
        if thay is None:
            tt = BO_QUA if tt == BO_QUA else CHUA
            thay = R.CHO_TRONG
        s, e = _loi(text, v.start, v.end)      # dấu câu đầu/cuối vùng ("An," → "An") giữ ở ngoài phần thay
        out.append(text[pos:s])
        start = sum(len(x) for x in out)
        out.append(thay)
        muc = {"id": v.id, "trang": v.trang, "loai": v.loai, "trang_thai": tt, "start": start, "end": start + len(thay)}
        if tt in (XAC_NHAN, SUA) and _dinh_nhan_sau(thay, text[e:e + 4]):
            out.append(",")
            muc["het"] = muc["end"] + 1            # dấu phẩy thêm vào: ngoài giá trị, chỉ để tính lại vị trí
        ds.append(muc)
        pos = e
    out.append(text[pos:])
    return "".join(out), ds


_DAU = ",.;:!?)(\"'“”"


def _dinh_nhan_sau(chu: str, sau: str) -> bool:
    """Chữ người dùng xác nhận mà ngay sau là nhãn in viết hoa ("Nguyễn Văn An CCCD số…"): không có dấu ngắt thì bộ che tên
    nuốt luôn nhãn vào tên. Mẫu in chỉ có dải chấm ở chỗ đó nên phải thêm dấu phẩy."""
    s = sau.lstrip(" \t")
    return chu[-1:].isalpha() and s != sau and s[:1].isupper()


def _loi(text: str, s: int, e: int) -> tuple[int, int]:
    """Bỏ dấu câu ở hai đầu khoảng [s, e); khoảng chỉ toàn dấu câu thì giữ nguyên."""
    s2, e2 = s, e
    while s2 < e2 and text[s2] in _DAU:
        s2 += 1
    while e2 > s2 and text[e2 - 1] in _DAU:
        e2 -= 1
    return (s2, e2) if s2 < e2 else (s, e)


def doi_offset(ds: Sequence[dict[str, Any]], masked: Any, n: int) -> list[dict[str, Any]]:
    """Offset vùng trên văn bản ghép → trên bản đã che (nhãn che chạm vùng thì nới vùng ra phủ cả nhãn). Vùng nằm ngoài
    phần được giữ (văn bản bị cắt, `n` ký tự) bị bỏ."""
    out = []
    for v in ds:
        s, e = v["start"], v["end"]
        ms, me = masked.to_masked(s), _to_masked_end(masked, e)
        if ms >= n:
            continue
        out.append({**v, "start": ms, "end": min(max(me, ms), n)})
    return out


def _to_masked_end(masked: Any, o: int) -> int:
    delta = 0
    for o_s, o_e, m_s, m_e, _ in masked.spans:
        if o <= o_s:
            break
        if o <= o_e:
            return m_e
        delta = m_e - o_e
    return o + delta


def cong_khai(ds: Iterable[dict[str, Any]], tai_lieu_vung: Sequence[R.Vung] = ()) -> list[dict[str, Any]]:
    """Vùng gửi trình duyệt / lưu draft và lịch sử: chỉ id, trang, loại, lý do, trạng thái, offset (không chữ, không ảnh)."""
    ly_do = {v.id: list(v.ly_do) for v in tai_lieu_vung}
    return [{"id": v["id"], "trang": v["trang"], "loai": v["loai"], "trang_thai": v["trang_thai"],
             "start": v["start"], "end": v["end"], **({"ly_do": ly_do[v["id"]]} if v["id"] in ly_do else {})}
            for v in ds]


def doc_trang_thai(items: Any, ids: set[int]) -> dict[int, tuple[str, Optional[str]]]:
    """Form của trình duyệt: [{id, trang_thai, chu?}] → {id: (trạng thái, chữ)}. Mục lạ bị bỏ, không ném lỗi."""
    out: dict[int, tuple[str, Optional[str]]] = {}
    for it in items if isinstance(items, list) else []:
        if not isinstance(it, dict):
            continue
        try:
            rid = int(it.get("id"))
        except (TypeError, ValueError):
            continue
        tt = str(it.get("trang_thai") or "")
        if rid not in ids or tt not in TRANG_THAI:
            continue
        chu = it.get("chu")
        out[rid] = (tt, chu if isinstance(chu, str) else None)
    return out


# ---------- Ràng buộc với các tầng ----------

def khoang_chua(ds: Iterable[dict[str, Any]]) -> list[tuple[int, int]]:
    return [(v["start"], v["end"]) for v in ds or [] if v.get("trang_thai") in CHUA_CO_GIA_TRI]


def _cham(a: Optional[tuple[int, int]], ks: Sequence[tuple[int, int]]) -> bool:
    return a is not None and any(a[0] < e and s < a[1] for s, e in ks)


def chan_rule(tl: dict[str, Any], ks: Sequence[tuple[int, int]]) -> dict[str, Any]:
    """Tầng luật: phát hiện / kiểm ĐẠT / bất lợi đọc từ vùng chưa xác nhận → cần xem lại (không kết luận theo cả hai
    chiều: số OCR sai có thể làm "đạt" thành "vượt" và ngược lại)."""
    if not ks or not tl:
        return tl
    xem_lai = list(tl.get("can_xem_lai") or [])
    giu: dict[str, list] = {"phat_hien": [], "da_kiem_tra": [], "bat_loi": []}
    chan = 0
    for k in giu:
        for f in tl.get(k) or []:
            sp = (f["start"], f["end"]) if isinstance(f.get("start"), int) else None
            if _cham(sp, ks):
                chan += 1
                if not any(x.get("rule_id") == f.get("rule_id") and x.get("start") == f.get("start") for x in xem_lai):
                    xem_lai.append({"tang": "luat", "danh_gia": "can_xem_lai",
                                    **{k2: f.get(k2) for k2 in ("dieu_khoan", "trich_dan", "start", "end")},
                                    "ly_do": LY_DO_RULE, "can_cu": list(f.get("can_cu") or [])[:1]
                                    or _can_cu_rule(f.get("rule_id")), "nguon": "rule", "rule_id": f.get("rule_id")})
            else:
                giu[k].append(f)
    cho_phep = [c for c in tl.get("cho_phep") or [] if not any(_cham(tuple(sp), ks) for sp in c["doc_tu"])]
    return {**tl, **giu, "cho_phep": cho_phep, "can_xem_lai": xem_lai, "stats": {**(tl.get("stats") or {}), "chan_viet_tay": chan}}


def _can_cu_rule(rule_id: Optional[str]) -> list[dict]:
    from services.contract_review.rules import engine as E

    r = next((x for x in E.load()[0] if x["id"] == rule_id), None)
    return [{k: r["can_cu"].get(k) for k in ("so_hieu", "ten_van_ban", "dieu", "khoan", "mapc", "ten", "trich")}] \
        if r else []


def _span(f: dict, qi: Any) -> Optional[tuple[int, int]]:
    vt = f.get("vi_tri") or {}
    if isinstance(vt.get("start"), int) and vt["start"] >= 0 and isinstance(vt.get("end"), int):
        return vt["start"], vt["end"]
    if qi is None or not f.get("trich_dan"):
        return None
    loc = qi.locate(f["trich_dan"], f.get("dieu_khoan") or "")
    return (loc.start, loc.end) if loc.co_that else None


def danh_dau(result: dict[str, Any], ds: Sequence[dict[str, Any]], text: str) -> dict[str, Any]:
    """Cờ `viet_tay` cho phát hiện chạm vùng viết tay; "trái luật" (vi_pham) chạm vùng chưa xác nhận → cần xem lại.
    Thuần code, chạy lại nhiều lần cho cùng đầu vào vẫn ra cùng kết quả."""
    if not ds:
        return result
    from services.contract_review import quotes as Q
    from services.contract_review.clauses import split_clauses

    qi = Q.QuoteIndex(text, split_clauses(text)) if text else None
    tat_ca = [(v["start"], v["end"]) for v in ds]
    chua = khoang_chua(ds)
    canh_bao, xem_lai = [], [dict(f) for f in result.get("can_xem_lai") or []]
    ha = 0
    for f in result.get("canh_bao") or []:
        f = dict(f)
        sp = _span(f, qi)
        if _cham(sp, tat_ca):
            f["viet_tay"] = True
        if f.get("danh_gia") == "vi_pham" and _cham(sp, chua):
            ha += 1
            xem_lai.append({**{k: f.get(k) for k in ("dieu_khoan", "trich_dan", "van_de", "muc_do", "vi_tri", "nguon",
                                                     "rule_id") if f.get(k) is not None},
                            "tai_lieu": [c["p"] for c in f.get("can_cu") or [] if isinstance(c, dict) and "p" in c]
                            or list(f.get("tai_lieu") or []),
                            "ly_do_xem_lai": LY_DO_XEM_LAI, "viet_tay": True})
            continue
        canh_bao.append(f)
    for f in xem_lai:
        if _cham(_span(f, qi), tat_ca):
            f["viet_tay"] = True
    out = {**result, "canh_bao": canh_bao, "can_xem_lai": xem_lai}
    if isinstance(result.get("thieu_sot"), list):
        out["thieu_sot"] = [{**f, "viet_tay": True} if isinstance(f, dict) and _cham(_span(f, qi), tat_ca)
                            else f for f in result["thieu_sot"]]
    dem = {tt: sum(1 for v in ds if v["trang_thai"] == tt) for tt in TRANG_THAI}
    out["vung_viet_tay"] = {"so_vung": len(ds), **dem, "ha_trai_luat": ha,
                            "vung": [{k: v[k] for k in ("id", "trang", "loai", "trang_thai", "start", "end")}
                                     for v in ds]}
    return out


def ngay_ky_hop_le(ngay_ky: Optional[dict], text: str, ks: Sequence[tuple[int, int]]) -> Optional[dict]:
    """Ngày ký mà câu trích chạm vùng chưa xác nhận (hoặc chứa chỗ trống) → coi như không có ngày ký."""
    if not ngay_ky:
        return ngay_ky
    trich = str(ngay_ky.get("trich_dan") or "")
    if R.CHO_TRONG in trich:
        return None
    if ks and trich:
        i = text.find(trich)
        while i >= 0:
            if _cham((i, i + len(trich)), ks):
                return None
            i = text.find(trich, i + 1)
    return ngay_ky


# ---------- Kho bộ nhớ tiến trình (ảnh cắt + chữ OCR gốc: có dữ liệu cá nhân) ----------

class KhoVung:
    """draft_id → dữ liệu thô để ghép lại và ảnh cắt. Chỉ bộ nhớ tiến trình (uvicorn 1 worker), TTL như draft,
    giới hạn số mục; mất khi restart thì người dùng tải lại file. Không ghi DB, không log nội dung."""

    def __init__(self, ttl_s: int = 30 * 60, max_muc: int = 50, max_byte: int = 200 * 1024 * 1024):
        self.ttl_s, self.max_muc, self.max_byte = ttl_s, max_muc, max_byte
        self._d: dict[str, tuple[float, str, dict[str, Any]]] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _size(doc: dict[str, Any]) -> int:
        return (sum(len(b) for b in (doc.get("anh") or {}).values()) + len(doc.get("text") or "") * 4
                + sum(len(t[0]) for t in (doc.get("trang") or {}).values()))

    def put(self, did: str, owner: str, doc: dict[str, Any]) -> None:
        with self._lock:
            now = time.monotonic()
            for k in [k for k, (t, _, _) in self._d.items() if now - t > self.ttl_s]:
                del self._d[k]
            while self._d and (len(self._d) >= self.max_muc or
                               sum(self._size(x[2]) for x in self._d.values()) + self._size(doc) > self.max_byte):
                del self._d[min(self._d, key=lambda k: self._d[k][0])]
            self._d[did] = (now, owner, doc)

    def get(self, did: str, owner: str) -> Optional[dict[str, Any]]:
        with self._lock:
            hit = self._d.get(did)
        if not hit or time.monotonic() - hit[0] > self.ttl_s or hit[1] != owner:
            return None
        return hit[2]

    def pop(self, did: str, owner: str) -> Optional[dict[str, Any]]:
        with self._lock:
            hit = self._d.get(did)
            if not hit or hit[1] != owner:
                return None
            del self._d[did]
        return hit[2] if time.monotonic() - hit[0] <= self.ttl_s else None


KHO = KhoVung()


# ---------- Gợi ý chữ (VietOCR, cờ riêng) ----------

def goi_y(doc: dict[str, Any]) -> dict[int, Optional[dict[str, Any]]]:
    """Gợi ý cho vùng chưa xác nhận có dấu hiệu viết tay. Chỉ trả cho trình duyệt; không lưu draft/lịch sử/log.
    Kết quả nhớ trong `doc` (bộ nhớ tiến trình) để gọi lại không chạy model lần nữa."""
    from PIL import Image

    from services.contract_review import vietocr as V

    if not V.san_sang():
        return {}
    cache: dict[int, Optional[dict[str, Any]]] = doc.setdefault("goi_y", {})
    tt = {v["id"]: v["trang_thai"] for v in doc.get("vung_ghep") or []}
    for v in doc["vung"]:
        if v.id in cache or tt.get(v.id, CHUA) != CHUA or not V.wants_suggestion(v.ly_do):
            continue
        try:
            img = Image.open(io.BytesIO(doc["anh"][v.id])).convert("RGB")
            x0, y0, x1, y1 = doc["khung"][v.id]
            if x1 - x0 < 4 or y1 - y0 < 4:
                raise ValueError("vùng quá nhỏ")
            g = V.to_suggestion(V.recognize(V.trim_to_ink(img.crop((x0, y0, x1, y1)))), v.chu_ocr, v.nhan)
            cache[v.id] = {"chu_may_doc": g.text, "o_so": g.so, "dien_san": g.dien_san, "doc_kem": g.doc_kem}
        except Exception as e:  # noqa: BLE001 — một vùng lỗi không chặn vùng khác; không log chữ
            print(f"[Handwriting] gợi ý lỗi ở một vùng: {type(e).__name__}")
            cache[v.id] = None
    return {k: cache[k] for k in cache if tt.get(k, CHUA) == CHUA}
