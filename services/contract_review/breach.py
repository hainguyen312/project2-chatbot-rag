"""
Xử lý khi bên kia vi phạm hợp đồng (bước 9b, 03-thiet-ke.md mục 16, US12). Cờ DOC_REVIEW_BREACH_GUIDE.

Tool `breach_guide` của chat gắn hợp đồng: agent chọn `loai_vi_pham` (mã trong vi_pham/*.yaml) và bóc `du_kien` từ
câu người dùng; MỌI phép tính ở đây là code (ngày, tiền, lãi, trần phạt, thời hiệu), có unit test. Kết quả: điều khoản
cần đọc (nguyên văn, bản đã che), dữ kiện còn thiếu (hỏi lại trước khi tính), số liệu kèm cách tính, các bước có căn cứ
(đã đối chiếu kho, vi_pham/_can_cu.yaml) và bản nháp văn bản yêu cầu (khuôn của code, dùng nhãn che).

Quy ước tính (ghi trong kết quả để người dùng kiểm):
- Hạn là ngày cuối cùng còn đúng hạn; số ngày chậm = hôm nay − hạn. "Trong N ngày kể từ ngày X": ngày đầu không tính
  → hạn = X + N. "Trong N ngày đầu của kỳ": tính cả ngày đầu kỳ → hạn = ngày đầu kỳ + N − 1. "Ngày N hằng tháng":
  ngày N của tháng người dùng nói (tháng ngắn hơn → ngày cuối tháng).
- Lãi chậm trả = số tiền còn nợ × lãi suất năm × số ngày chậm / 365, làm tròn đến đồng (nửa lên).
- Thời hiệu: cộng năm/tháng theo lịch (29/02 → 28/02 năm không nhuận), tính từ ngày sau hạn hoặc ngày người dùng nói.
"""
from __future__ import annotations

import re
from calendar import monthrange
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Optional

import yaml

DIR = Path(__file__).with_name("vi_pham")
CHE_DO = ("dan_su", "thuong_mai", "lao_dong")
TEN_CHE_DO = {"dan_su": "hợp đồng dân sự (Bộ luật Dân sự)", "thuong_mai": "hợp đồng thương mại giữa thương nhân "
              "(Luật Thương mại)", "lao_dong": "hợp đồng lao động (Bộ luật Lao động)"}
BUOC_IDS = ("GIU_CHUNG_CU", "VAN_BAN_YEU_CAU_THANH_TOAN", "AP_PHAT_BOI_THUONG", "THUONG_LUONG_HOA_GIAI",
            "KHOI_KIEN_HOAC_TRONG_TAI")
CC_KEYS = ("so_hieu", "ten_van_ban", "dieu", "mapc", "ten", "trich", "hieu_luc_tu")
TY_LE_LAI_MAC_DINH = Decimal("0.5")    # BLDS 468 k2: 50% mức lãi suất giới hạn (dẫn từ 357 k2 khi không thoả thuận)
NGAY_NAM = 365
MAX_TRICH = 600
MAX_DOAN_NHOM = 3
THOI_HIEU = {"dan_su": ("blds_429", 3, "năm"), "thuong_mai": ("tm_319", 2, "năm")}


# ── danh mục ──────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class LoaiViPham:
    id: str
    ten: str
    mo_ta: str
    ap_cho: tuple[str, ...]
    ben_bi_vi_pham: dict[str, str]
    dieu_khoan_can_doc: tuple[dict[str, Any], ...]
    phep_tinh: tuple[str, ...]
    can_cu: dict[str, tuple[str, ...]]
    buoc: tuple[dict[str, Any], ...]
    han_tu_nhom: str = ""
    can_cu_theo_loai: dict[str, tuple[str, ...]] = field(default_factory=dict)
    can_cu_theo_che_do_loai: dict[str, dict[str, tuple[str, ...]]] = field(default_factory=dict)
    luu_y_theo_loai: dict[str, str] = field(default_factory=dict)


@lru_cache(maxsize=1)
def can_cu_all() -> dict[str, dict[str, Any]]:
    d = yaml.safe_load((DIR / "_can_cu.yaml").read_text(encoding="utf-8"))["can_cu"]
    for k, c in d.items():
        miss = [x for x in CC_KEYS if not c.get(x)]
        if miss:
            raise ValueError(f"_can_cu.yaml {k}: thiếu {miss}")
    return d


@lru_cache(maxsize=1)
def load() -> dict[str, LoaiViPham]:
    from services.contract_review import contract_types as T

    cc, loai_ok, out = can_cu_all(), set(T.codes()), {}
    for p in sorted(DIR.glob("*.yaml")):
        if p.name.startswith("_"):
            continue
        d = yaml.safe_load(p.read_text(encoding="utf-8"))
        w = d.get("id") or p.stem
        if w != p.stem:
            raise ValueError(f"{p.name}: id phải trùng tên file")
        if not set(d["ap_cho"]) <= loai_ok:
            raise ValueError(f"{w}: ap_cho có loại lạ")
        buoc = tuple(d["buoc"])
        if [b["id"] for b in buoc] != list(BUOC_IDS):
            raise ValueError(f"{w}: buoc phải đủ và đúng thứ tự {BUOC_IDS}")
        refs = [k for v in d["can_cu"].values() for k in v]
        refs += [k for v in (d.get("can_cu_theo_loai") or {}).values() for k in v]
        refs += [k for v in (d.get("can_cu_theo_che_do_loai") or {}).values() for x in v.values() for k in x]
        refs += [k for b in buoc for v in (b.get("can_cu") or {}).values() for k in v]
        if set(refs) - set(cc):
            raise ValueError(f"{w}: căn cứ không có trong _can_cu.yaml: {sorted(set(refs) - set(cc))}")
        if set(d["can_cu"]) - set(CHE_DO):
            raise ValueError(f"{w}: chế độ lạ")
        out[w] = LoaiViPham(
            id=w, ten=d["ten"], mo_ta=d["mo_ta"], ap_cho=tuple(d["ap_cho"]), ben_bi_vi_pham=dict(d.get("ben_bi_vi_pham") or {}),
            dieu_khoan_can_doc=tuple(d["dieu_khoan_can_doc"]), phep_tinh=tuple(d["phep_tinh"]),
            can_cu={k: tuple(v) for k, v in d["can_cu"].items()}, buoc=buoc, han_tu_nhom=d.get("han_tu_nhom") or "",
            can_cu_theo_loai={k: tuple(v) for k, v in (d.get("can_cu_theo_loai") or {}).items()},
            can_cu_theo_che_do_loai={c: {k: tuple(v) for k, v in x.items()}
                                     for c, x in (d.get("can_cu_theo_che_do_loai") or {}).items()},
            luu_y_theo_loai=dict(d.get("luu_y_theo_loai") or {}))
    return out


def ma() -> list[str]:
    return list(load())


# ── ngày, tiền ────────────────────────────────────────────────────────────────
_NGAY_SO = re.compile(r"(\d{1,2})\s*[/.\-]\s*(\d{1,2})\s*[/.\-]\s*(\d{4})")
_NGAY_ISO = re.compile(r"^\s*(\d{4})-(\d{1,2})-(\d{1,2})")
_NGAY_CHU = re.compile(r"ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})", re.IGNORECASE)


def doc_ngay(v: Any) -> Optional[date]:
    if isinstance(v, date):
        return v
    s = str(v or "").strip()
    for rx, order in ((_NGAY_ISO, (0, 1, 2)), (_NGAY_SO, (2, 1, 0)), (_NGAY_CHU, (2, 1, 0))):
        m = rx.search(s)
        if m:
            g = [int(x) for x in m.groups()]
            try:
                return date(g[order[0]], g[order[1]], g[order[2]])
            except ValueError:
                return None
    return None


def cong_thang(d: date, n: int) -> date:
    y, m = divmod(d.month - 1 + n, 12)
    y += d.year
    return date(y, m + 1, min(d.day, monthrange(y, m + 1)[1]))


def cong_nam(d: date, n: int) -> date:
    return cong_thang(d, 12 * n)            # 29/02 + 1 năm → 28/02


def ngay_trong_thang(y: int, m: int, day: int) -> date:
    return date(y, m, min(day, monthrange(y, m)[1]))


_DON_VI = {"tỷ": 10**9, "tỉ": 10**9, "triệu": 10**6, "tr": 10**6, "nghìn": 10**3, "ngàn": 10**3}
_TIEN_CHU = re.compile(r"(\d+(?:[.,]\d+)?)\s*(tỷ|tỉ|triệu|tr|nghìn|ngàn)\b", re.IGNORECASE)


def doc_tien(v: Any) -> Optional[int]:
    """Số tiền (đồng) từ số hoặc chữ người dùng nói: 21000000, "21.000.000 đồng", "20 triệu", "1,5 tỷ"."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float, Decimal)):
        return int(Decimal(str(v)).quantize(Decimal(1), rounding=ROUND_HALF_UP)) if v >= 0 else None
    s = str(v).strip().lower()
    m = _TIEN_CHU.search(s)
    if m:
        return int(Decimal(m.group(1).replace(",", ".")) * _DON_VI[m.group(2)])
    m = re.search(r"\d{1,3}(?:[.,\s]\d{3})+|\d+", s)
    return int(re.sub(r"\D", "", m.group(0))) if m else None


def dong(x: Decimal | int | float) -> int:
    return int(Decimal(str(x)).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def fmt_tien(n: int) -> str:
    return f"{n:,}".replace(",", ".") + " đồng"


def fmt_ngay(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def _pct(x: Decimal | float) -> str:
    return f"{Decimal(str(x)).normalize():f}".replace(".", ",")


# ── đọc hợp đồng (bản đã che) ─────────────────────────────────────────────────
@dataclass
class Doan:
    nhom: str
    muc: str
    start: int
    end: int
    text: str


SearchFn = Callable[[str], list[tuple[str, int, int]]]          # từ khoá → [(nhãn mục, start, end)]


def doc_dieu_khoan(text: str, search: SearchFn, lvp: LoaiViPham) -> dict[str, list[Doan]]:
    """Mỗi nhóm: các mục chứa nguyên cụm từ khoá (theo thứ tự từ khoá), bỏ mục cha khi đã có mục con. Phép đọc số
    (hạn, phạt, lãi…) chạy trên mọi mục; phần trích đưa vào kết quả lấy tối đa MAX_DOAN_NHOM mục mỗi nhóm, ưu tiên
    mục khớp từ khoá đứng trước và mục đã dùng để tính."""
    out: dict[str, list[Doan]] = {}
    for g in lvp.dieu_khoan_can_doc:
        seen: list[Doan] = []
        for kw in g["tu_khoa"]:
            for muc, s, e in search(kw):
                if not any(d.start == s and d.end == e for d in seen):
                    seen.append(Doan(g["nhom"], muc, s, e, text[s:e]))
        la = [d for d in seen if not any(o is not d and d.start <= o.start and o.end <= d.end
                                         and (o.start, o.end) != (d.start, d.end) for o in seen)]
        out[g["nhom"]] = la
    return out


_TRONG_DAU_KY = re.compile(r"trong\s+(?:vòng\s+|thời\s+hạn\s+)?(\d{1,3})\s+ngày\s+đầu\s+(?:của\s+)?(?:mỗi\s+)?kỳ", re.I)
_KE_TU = re.compile(r"trong\s+(?:vòng\s+|thời\s+hạn\s+)?(\d{1,3})\s+ngày(\s+làm\s+việc)?\s+kể\s+từ\s+(?:ngày\s+)?([^.;,\n]{3,60})", re.I)
_HANG_THANG = re.compile(r"(?:vào\s+)?ngày\s+(\d{1,2})\s+(?:hằng|hàng|mỗi|của\s+mỗi)\s+tháng", re.I)
_CHAM_NHAT = re.compile(r"(?:chậm\s+nhất|hạn\s+chót|không\s+muộn\s+hơn)\s+(?:là\s+)?(?:vào\s+)?(?:ngày\s+)?"
                        r"(\d{1,2}\s*[/.\-]\s*\d{1,2}\s*[/.\-]\s*\d{4}|\d{1,2}\s+tháng\s+\d{1,2}\s+năm\s+\d{4})", re.I)


@dataclass
class Han:
    ngay: Optional[date] = None
    cach: str = ""
    nguon: str = ""                  # nguoi_dung | hop_dong
    muc: str = ""
    can: Optional[str] = None        # dữ kiện còn thiếu để tính hạn


def han_tu_cau(s: str, dk: dict[str, Any]) -> Optional[Han]:
    """Hạn từ một câu điều khoản + dữ kiện người dùng. None: câu không có mẫu hạn nào."""
    m = _TRONG_DAU_KY.search(s)
    if m:
        n, bd = int(m.group(1)), doc_ngay(dk.get("ky_bat_dau"))
        if bd is None:
            return Han(can="ky_bat_dau", cach=f"trong {m.group(1)} ngày đầu của kỳ")
        return Han(bd + timedelta(days=n - 1), f"kỳ bắt đầu {fmt_ngay(bd)}, trả trong {m.group(1)} ngày đầu của kỳ "
                   f"(tính cả ngày đầu kỳ) → hạn hết ngày {fmt_ngay(bd + timedelta(days=n - 1))}")
    m = _KE_TU.search(s)
    if m:
        n, moc = int(m.group(1)), doc_ngay(dk.get("ngay_moc"))
        if m.group(2):
            return Han(can="han", cach=f"{n} ngày làm việc: số ngày làm việc tuỳ lịch nghỉ, cần bạn cho biết hạn cụ thể")
        if moc is None:
            return Han(can="ngay_moc", cach=f"trong {n} ngày kể từ {m.group(3).strip()}")
        h = moc + timedelta(days=n)
        return Han(h, f"{n} ngày kể từ ngày {fmt_ngay(moc)} ({m.group(3).strip()}; ngày đầu không tính) → hạn hết "
                      f"ngày {fmt_ngay(h)}")
    m = _HANG_THANG.search(s)
    if m:
        day, ky = int(m.group(1)), doc_ngay(dk.get("ky_bat_dau"))
        if ky is None:
            return Han(can="ky_bat_dau", cach=f"ngày {day} hằng tháng")
        h = ngay_trong_thang(ky.year, ky.month, day)
        return Han(h, f"ngày {day} hằng tháng, kỳ tháng {ky.month}/{ky.year} → hạn ngày {fmt_ngay(h)}")
    m = _CHAM_NHAT.search(s)
    if m:
        h = doc_ngay(m.group(1)) or doc_ngay("ngày " + m.group(1))
        if h:
            return Han(h, f"hợp đồng ghi hạn {m.group(1)}")
    return None


def tim_han(doan: list[Doan], dk: dict[str, Any]) -> Han:
    if doc_ngay(dk.get("han")):
        h = Han(doc_ngay(dk["han"]), "theo ngày bạn cho biết", "nguoi_dung")
        for d in doan:                     # hợp đồng tính hạn từ một mốc: ngày đã truyền có thể là mốc, không phải hạn
            m = _KE_TU.search(d.text)
            if m and not m.group(2) and not dk.get("ngay_moc") and dk.get("han_da_xac_nhan") is not True:
                alt = h.ngay + timedelta(days=int(m.group(1)))
                h.muc, h.can = d.muc, None
                h.cach += (f"; lưu ý {d.muc} ghi trả trong {m.group(1)} ngày kể từ {m.group(3).strip()}: nếu "
                           f"{fmt_ngay(h.ngay)} là ngày đó thì hạn là {fmt_ngay(alt)}")
                h.nguon = "nguoi_dung_doi_chieu"
                break
        return h
    for d in doan:
        h = han_tu_cau(d.text, dk)
        if h is not None:
            h.nguon, h.muc = "hop_dong", d.muc
            return h
    return Han(can="han")


_PHAT_PCT = re.compile(r"phạt[^.;\n]{0,80}?(\d+(?:[.,]\d+)?)\s*%", re.I)
_PHAT_TIEN = re.compile(r"phạt[^.;\n]{0,80}?(\d{1,3}(?:\.\d{3})+)\s*(?:đồng|vnđ|vnd)", re.I)


@dataclass
class Phat:
    muc: str
    trich: str
    ti_le: Optional[Decimal] = None
    so_tien: Optional[int] = None
    co_so: str = "phan_vi_pham"      # phan_vi_pham | gia_tri_hop_dong


def doc_phat(doan: list[Doan]) -> Optional[Phat]:
    for d in doan:
        s = d.text
        if "lãi" in s.lower() and "phạt" not in s.lower():
            continue
        m = _PHAT_PCT.search(s)
        if m:
            co_so = "gia_tri_hop_dong" if re.search(r"giá\s+trị\s+(?:toàn\s+bộ\s+)?hợp\s+đồng", s[m.end():m.end() + 40], re.I) \
                else "phan_vi_pham"
            return Phat(d.muc, s.strip()[:MAX_TRICH], ti_le=Decimal(m.group(1).replace(",", ".")), co_so=co_so)
        m = _PHAT_TIEN.search(s)
        if m:
            return Phat(d.muc, s.strip()[:MAX_TRICH], so_tien=int(m.group(1).replace(".", "")))
    return None


def doc_lai(doan: list[Doan]) -> Optional[tuple[Decimal, str, str]]:
    """(lãi suất %/năm, mục, câu) của điều khoản lãi chậm trả."""
    from services.contract_review.rules import parse as Pa

    for d in doan:
        low = d.text.lower()
        if "lãi" in low and ("chậm" in low or "quá hạn" in low):
            so = Pa.phan_tram_nam(d.text)
            if so is not None:
                return Decimal(str(so.gia_tri)), d.muc, d.text.strip()[:MAX_TRICH]
    return None


_GIA_TRI = re.compile(r"(?:tổng\s+giá\s+trị\s+hợp\s+đồng|giá\s+trị\s+hợp\s+đồng|phí\s+dịch\s+vụ|tổng\s+giá)\s*(?:là\s*)?[:：]?\s*"
                      r"(\d{1,3}(?:\.\d{3})+)\s*(?:đồng|vnđ|vnd)", re.I)
_GIA_THUE = re.compile(r"giá\s+thuê\s*(?:là\s*)?[:：]?\s*(\d{1,3}(?:\.\d{3})+)\s*(?:đồng|vnđ|vnd)\s*/\s*tháng", re.I)
_THANG_KY = re.compile(r"(\d{1,2})\s+tháng\s+(?:một|1|mỗi)\s+lần|(\d{1,2})\s+tháng\s*/\s*lần|mỗi\s+(\d{1,2})\s+tháng", re.I)
_LUONG = re.compile(r"(?:mức\s+lương|lương\s+chính|tiền\s+lương)[^.;\n]{0,30}?(\d{1,3}(?:\.\d{3})+)\s*(?:đồng|vnđ|vnd)"
                    r"\s*/\s*tháng", re.I)
_KHONG_XD = re.compile(r"không\s+xác\s+định\s+thời\s+hạn", re.I)
_XD_THANG = re.compile(r"xác\s+định\s+thời\s+hạn[^.;\n]{0,20}?(\d{1,2})\s+tháng", re.I)
_BAO_TRUOC = re.compile(r"báo\s+trước[^.;\n]{0,40}?(\d{1,3})\s+ngày", re.I)


def _tim(rx: re.Pattern, doan: list[Doan]) -> Optional[tuple[re.Match, Doan]]:
    for d in doan:
        m = rx.search(d.text)
        if m:
            return m, d
    return None


def _so(m: re.Match, i: int = 1) -> int:
    return int(m.group(i).replace(".", ""))


# ── chế độ pháp lý ────────────────────────────────────────────────────────────
def _rule(rid: str) -> dict[str, Any]:
    from services.contract_review.rules import engine as E

    return next(r for r in E.load()[0] if r["id"] == rid)


def che_do(loai: str, result: dict[str, Any], dk: dict[str, Any]) -> tuple[Optional[str], str]:
    """(dan_su | thuong_mai | lao_dong | None = cần hỏi, lý do). Thương mại chỉ cho mua bán / dịch vụ giữa thương
    nhân (điều kiện như rule PHAT_VI_PHAM_THUONG_MAI_TRAN) và hợp đồng ký trong thời gian rule còn hiệu lực."""
    from services.contract_review.rules import engine as E

    if loai == "lao_dong":
        return "lao_dong", ""
    if loai not in ("mua_ban", "dich_vu"):
        return "dan_su", ""
    r = _rule("PHAT_VI_PHAM_THUONG_MAI_TRAN")
    ngay_ky = str(result.get("ngay_ky") or "")
    if ngay_ky and r.get("hieu_luc_den") and ngay_ky > str(r["hieu_luc_den"]):
        return "dan_su", "hợp đồng ký sau thời điểm quy định phạt vi phạm của Luật Thương mại được ghi nhận còn hiệu lực"
    cac_ben = list(result.get("cac_ben_v2") or [])
    ok, why = E._dieu_kien("ca_hai_thuong_nhan", cac_ben)
    loai_ct = [b.get("loai_chu_the") or "khong_ro" for b in cac_ben]
    if ok is None and len(loai_ct) >= 2 and "khong_ro" not in loai_ct:
        # chỉ một bên là thương nhân: tính theo BLDS, giữ lý do của rule để người dùng biết khi nào khác đi
        return "dan_su", why + "; hướng dẫn tính theo Bộ luật Dân sự"
    tn = dk.get("hai_ben_thuong_nhan")
    if ok is None and isinstance(tn, bool):
        ok, why = tn, "theo bạn cho biết"
    if ok is None:
        return None, why
    return ("thuong_mai" if ok else "dan_su"), why


# ── tính ──────────────────────────────────────────────────────────────────────
@dataclass
class KetQua:
    tinh_toan: list[dict[str, Any]] = field(default_factory=list)
    can_hoi: list[dict[str, str]] = field(default_factory=list)
    luu_y: list[str] = field(default_factory=list)
    gia_tri: dict[str, Any] = field(default_factory=dict)

    def them(self, id: str, ten: str, gia_tri: Any, hien_thi: str, cach_tinh: str, **extra: Any) -> None:
        self.tinh_toan.append({"id": id, "ten": ten, "gia_tri": gia_tri, "hien_thi": hien_thi, "cach_tinh": cach_tinh,
                               **extra})
        self.gia_tri[id] = gia_tri

    def hoi(self, id: str, cau: str) -> None:
        if not any(h["id"] == id for h in self.can_hoi):
            self.can_hoi.append({"id": id, "cau_hoi": cau})


CAU_HOI = {
    "han": "Hạn phải thực hiện (trả tiền / giao / bàn giao) là ngày nào?",
    "ky_bat_dau": "Kỳ bị chậm bắt đầu từ ngày nào (hoặc là kỳ tháng mấy, năm nào)?",
    "ngay_moc": "Mốc tính hạn trong hợp đồng xảy ra ngày nào (ví dụ ngày nhận đủ tiền, ngày nghiệm thu)?",
    "so_tien_cham": "Khoản tiền đến hạn phải trả là bao nhiêu?",
    "gia_tri_vi_pham": "Giá trị phần hàng / công việc bị vi phạm (chưa giao, giao sai) là bao nhiêu tiền?",
    "hai_ben_thuong_nhan": "Hai bên có đều là doanh nghiệp hoặc hộ kinh doanh không? (để biết áp Luật Thương mại hay "
                           "Bộ luật Dân sự cho tiền phạt)",
    "ngay_cham_dut": "Bên kia báo chấm dứt từ ngày nào?",
    "luong_thang": "Mức lương theo hợp đồng lao động là bao nhiêu một tháng?",
}


def _tinh_han(kq: KetQua, lvp: LoaiViPham, doan: dict[str, list[Doan]], dk: dict[str, Any]) -> Optional[date]:
    h = tim_han(doan.get(lvp.han_tu_nhom) or [], dk)
    if h.nguon == "nguoi_dung_doi_chieu":             # chưa chắc ngày đã truyền là hạn: hỏi trước, không tính
        kq.hoi("xac_nhan_han", f"Ngày {fmt_ngay(h.ngay)} là hạn trả hay là ngày tính hạn theo hợp đồng? ({h.cach})")
        return None
    if h.ngay is None:
        kq.hoi(h.can or "han", CAU_HOI.get(h.can or "han", CAU_HOI["han"])
               + (f" (hợp đồng ghi: {h.cach})" if h.cach else ""))
        return None
    kq.them("han", "Hạn", h.ngay.isoformat(), fmt_ngay(h.ngay), h.cach, nguon=h.nguon,
            **({"muc": h.muc} if h.muc else {}))
    if h.nguon == "hop_dong":
        kq.luu_y.append("Hạn đọc từ hợp đồng theo dữ kiện bạn nêu: hãy kiểm lại ngày này trước khi gửi yêu cầu.")
    return h.ngay


def _gia_tri_hd(doan: dict[str, list[Doan]]) -> Optional[tuple[int, str]]:
    allp = [d for v in doan.values() for d in v]
    t = _tim(_GIA_TRI, allp)
    return (_so(t[0]), t[1].muc) if t else None


def _so_tien_thanh_toan(kq: KetQua, loai: str, doan: dict[str, list[Doan]], dk: dict[str, Any]) -> Optional[int]:
    tien = doc_tien(dk.get("so_tien_cham"))
    if tien is not None:
        kq.them("so_tien", "Khoản tiền đến hạn", tien, fmt_tien(tien), "theo số tiền bạn cho biết", nguon="nguoi_dung")
        gv = _gia_tri_hd(doan) if loai != "thue_nha" else None
        if gv and tien < gv[0] and not dk.get("da_tra"):
            kq.luu_y.append(f"Khoản bạn nêu ({fmt_tien(tien)}) nhỏ hơn giá trị ghi ở {gv[1]} ({fmt_tien(gv[0])}): nếu "
                            f"đó là số bên kia đã trả thì khoản còn chậm là {fmt_tien(gv[0] - tien)}.")
    else:
        tt = doan.get("thanh_toan") or []
        if loai == "thue_nha":
            g, k = _tim(_GIA_THUE, tt), _tim(_THANG_KY, tt)
            if g:
                n = int(next(x for x in k[0].groups() if x)) if k else 1
                tien = _so(g[0]) * n
                kq.them("so_tien", "Tiền thuê một kỳ", tien, fmt_tien(tien),
                        f"{fmt_tien(_so(g[0]))}/tháng × {n} tháng mỗi kỳ "
                        f"({g[1].muc}{', ' + k[1].muc if k and k[1].muc != g[1].muc else ''})",
                        nguon="hop_dong")
        else:
            gv = _gia_tri_hd(doan)
            if gv:
                tien = gv[0]
                kq.them("so_tien", "Giá trị phải thanh toán theo hợp đồng", tien, fmt_tien(tien),
                        f"giá trị ghi ở {gv[1]}", nguon="hop_dong")
                kq.luu_y.append("Số tiền lấy theo tổng giá trị hợp đồng; nếu chỉ một đợt thanh toán đến hạn, hãy "
                                "cho biết số tiền của đợt đó để tính lại.")
        if tien is None:
            kq.hoi("so_tien_cham", CAU_HOI["so_tien_cham"])
            return None
    da_tra = doc_tien(dk.get("da_tra")) or 0
    if da_tra:
        if da_tra >= tien:
            kq.luu_y.append("Số đã trả bằng hoặc lớn hơn khoản đến hạn: không còn khoản chậm trả để tính.")
            return 0
        con = tien - da_tra
        kq.them("so_tien_con", "Số tiền còn chậm trả", con, fmt_tien(con),
                f"{fmt_tien(tien)} − {fmt_tien(da_tra)} đã trả")
        return con
    return tien


def _gia_tri_vi_pham(kq: KetQua, doan: dict[str, list[Doan]], dk: dict[str, Any], *, mac_dinh_ca_hd: bool) -> Optional[int]:
    v = doc_tien(dk.get("gia_tri_vi_pham"))
    if v is not None:
        kq.them("gia_tri_vi_pham", "Giá trị phần nghĩa vụ bị vi phạm", v, fmt_tien(v), "theo số bạn cho biết",
                nguon="nguoi_dung")
        return v
    gv = _gia_tri_hd(doan) if mac_dinh_ca_hd else None
    if gv:
        kq.them("gia_tri_vi_pham", "Giá trị phần nghĩa vụ bị vi phạm", gv[0], fmt_tien(gv[0]),
                f"chưa thực hiện phần nào → toàn bộ giá trị hợp đồng ({gv[1]})", nguon="hop_dong")
        kq.luu_y.append("Giả định bên kia chưa thực hiện phần nào; nếu đã giao / làm một phần, hãy cho biết giá trị "
                        "phần còn thiếu để tính lại.")
        return gv[0]
    kq.hoi("gia_tri_vi_pham", CAU_HOI["gia_tri_vi_pham"])
    return None


def _tien_phat(kq: KetQua, cd: Optional[str], doan: dict[str, list[Doan]], co_so: Optional[int]) -> None:
    p = doc_phat(doan.get("phat_vi_pham") or [])
    if p is None:
        kq.gia_tri["khong_co_phat"] = True
        kq.luu_y.append("Hợp đồng không có điều khoản phạt vi phạm: không đòi được tiền phạt, chỉ đòi được bồi "
                        "thường thiệt hại chứng minh được (và lãi chậm trả nếu là khoản tiền).")
        return
    kq.gia_tri["phat_muc"] = p.muc
    if cd is None:
        kq.hoi("hai_ben_thuong_nhan", CAU_HOI["hai_ben_thuong_nhan"])
        return
    if co_so is None:
        return
    if cd == "thuong_mai":
        r = _rule("PHAT_VI_PHAM_THUONG_MAI_TRAN")
        tran = Decimal(str(r["nguong"]))
        if p.ti_le is not None:
            tl = min(p.ti_le, tran)
            tien = dong(Decimal(co_so) * tl / 100)
            cach = (f"{_pct(tl)}% × {fmt_tien(co_so)} (giá trị phần nghĩa vụ bị vi phạm)"
                    + (f"; hợp đồng ghi {_pct(p.ti_le)}%"
                       f"{' giá trị hợp đồng' if p.co_so == 'gia_tri_hop_dong' else ''} nhưng giữa thương nhân mức "
                       f"phạt không quá {_pct(tran)}% giá trị phần nghĩa vụ bị vi phạm" if p.ti_le > tran
                       or p.co_so == "gia_tri_hop_dong" else ""))
        else:
            gioi_han = dong(Decimal(co_so) * tran / 100)
            tien = min(p.so_tien or 0, gioi_han)
            cach = f"hợp đồng ghi {fmt_tien(p.so_tien or 0)}; không quá {_pct(tran)}% × {fmt_tien(co_so)} = {fmt_tien(gioi_han)}"
        kq.them("tien_phat", "Tiền phạt vi phạm tối đa", tien, fmt_tien(tien), cach, muc=p.muc, tran_rule=r["id"])
        return
    if cd == "lao_dong":
        return
    if p.ti_le is not None:
        base = co_so
        if p.co_so == "gia_tri_hop_dong":
            gv = _gia_tri_hd(doan)
            base = gv[0] if gv else None
        if base is None:
            kq.hoi("gia_tri_vi_pham", CAU_HOI["gia_tri_vi_pham"])
            return
        tien = dong(Decimal(base) * p.ti_le / 100)
        kq.them("tien_phat", "Tiền phạt theo hợp đồng", tien, fmt_tien(tien),
                f"{_pct(p.ti_le)}% × {fmt_tien(base)} ({'giá trị hợp đồng' if p.co_so == 'gia_tri_hop_dong' else 'phần bị vi phạm'}; {p.muc})",
                muc=p.muc)
    else:
        kq.them("tien_phat", "Tiền phạt theo hợp đồng", p.so_tien, fmt_tien(p.so_tien or 0), f"mức ghi ở {p.muc}", muc=p.muc)


def _lai(kq: KetQua, cd: Optional[str], doan: dict[str, list[Doan]], con: Optional[int], so_ngay: Optional[int]) -> None:
    if cd is None or con is None or so_ngay is None or so_ngay <= 0 or con <= 0:
        return
    hd = doc_lai(doan.get("lai_cham_tra") or [])
    if cd == "thuong_mai":
        if hd is None:
            kq.luu_y.append("Giữa thương nhân, lãi chậm thanh toán theo lãi suất nợ quá hạn trung bình trên thị trường "
                            "tại thời điểm thanh toán (xem căn cứ): cần mức lãi suất thực tế nên hệ thống không tự tính.")
            return
        ls, cach_ls = hd[0], f"lãi suất hợp đồng ghi ở {hd[1]}"
    else:
        tran = Decimal(str(_rule("LAI_CHAM_TRA_TRAN")["nguong"]))
        if hd is None:
            ls, cach_ls = tran * TY_LE_LAI_MAC_DINH, (f"hợp đồng không thoả thuận lãi chậm trả → 50% × {_pct(tran)}%/năm "
                                                       f"= {_pct(tran * TY_LE_LAI_MAC_DINH)}%/năm (xem căn cứ)")
        elif hd[0] > tran:
            ls, cach_ls = tran, f"hợp đồng ghi {_pct(hd[0])}%/năm ({hd[1]}) nhưng không được vượt {_pct(tran)}%/năm"
        else:
            ls, cach_ls = hd[0], f"lãi suất hợp đồng ghi ở {hd[1]}"
    tien = dong(Decimal(con) * ls / 100 * so_ngay / NGAY_NAM)
    kq.them("lai_cham_tra", "Tiền lãi chậm trả", tien, fmt_tien(tien),
            f"{fmt_tien(con)} × {_pct(ls)}%/năm × {so_ngay} ngày / {NGAY_NAM} ({cach_ls})", lai_suat_nam=float(ls))


def _thoi_hieu(kq: KetQua, cd: Optional[str], moc: Optional[date]) -> None:
    if cd not in THOI_HIEU or moc is None:
        return
    key, n, _ = THOI_HIEU[cd]
    het = cong_nam(moc, n)
    kq.them("thoi_hieu", "Thời hiệu khởi kiện (ước tính)", het.isoformat(), fmt_ngay(het),
            f"{n} năm kể từ ngày {fmt_ngay(moc)} — tính từ ngày bạn biết (hoặc phải biết) quyền lợi bị xâm phạm; "
            f"luật sư xác định mốc chính xác", can_cu=key)


def _lao_dong(kq: KetQua, doan: dict[str, list[Doan]], dk: dict[str, Any], hom_nay: date) -> Optional[date]:
    luong = doc_tien(dk.get("luong_thang"))
    nguon = "nguoi_dung"
    if luong is None:
        t = _tim(_LUONG, doan.get("luong") or [])
        if t:
            luong, nguon = _so(t[0]), "hop_dong"
    if luong is None:
        kq.hoi("luong_thang", CAU_HOI["luong_thang"])
    else:
        kq.them("hai_thang_luong", "Khoản trả thêm ít nhất 02 tháng tiền lương", 2 * luong, fmt_tien(2 * luong),
                f"2 × {fmt_tien(luong)}/tháng (lương theo hợp đồng{'' if nguon == 'nguoi_dung' else ', đọc từ hợp đồng'})",
                nguon=nguon)
    th = doan.get("thoi_han") or []
    bt = None
    if _tim(_KHONG_XD, th):
        bt, cach = 45, "hợp đồng không xác định thời hạn"
    else:
        t = _tim(_XD_THANG, th)
        if t:
            n = _so(t[0])
            bt, cach = (30, f"hợp đồng xác định thời hạn {n} tháng (từ 12 đến 36 tháng)") if 12 <= n <= 36 else \
                ((3, f"hợp đồng xác định thời hạn {n} tháng (dưới 12 tháng): 03 ngày làm việc") if n < 12 else (None, ""))
    if bt is not None:
        kq.them("so_ngay_bao_truoc_toi_thieu", "Số ngày người sử dụng lao động phải báo trước (khi có lý do hợp pháp)",
                bt, f"{bt} ngày" + (" làm việc" if bt == 3 else ""), cach, can_cu="blld_36_k2")
    ngay = doc_ngay(dk.get("ngay_cham_dut"))
    if ngay is None:
        kq.hoi("ngay_cham_dut", CAU_HOI["ngay_cham_dut"])
        return None
    for key, n, ten in (("han_hoa_giai", 6, "Hạn yêu cầu hoà giải viên lao động"), ("han_toa_an", 12, "Hạn yêu cầu Toà án")):
        h = cong_thang(ngay, n)
        kq.them(key, ten, h.isoformat(), fmt_ngay(h),
                f"{n // 12 if n >= 12 else n} {'năm' if n >= 12 else 'tháng'} kể từ ngày {fmt_ngay(ngay)} (ngày bạn biết việc "
                "chấm dứt)", can_cu="blld_190")
    kq.luu_y.append("Nếu việc chấm dứt trái luật: còn phải trả tiền lương, đóng bảo hiểm trong những ngày bạn không "
                    "được làm việc; vi phạm thời hạn báo trước thì trả thêm tiền lương những ngày không báo trước. "
                    "Hai khoản này cần số ngày công thực tế nên hệ thống không tự tính.")
    if ngay <= hom_nay:
        kq.gia_tri["so_ngay_tu_cham_dut"] = (hom_nay - ngay).days
    return ngay


def _trich(doan: dict[str, list[Doan]], kq: KetQua) -> list[dict[str, Any]]:
    dung = {t.get("muc") for t in kq.tinh_toan} | {kq.gia_tri.get("phat_muc")}
    dung |= {m.strip() for t in kq.tinh_toan for m in re.findall(r"Điều\s+[\d.]+", t.get("cach_tinh") or "")}
    out = []
    for v in doan.values():
        uu = sorted(v, key=lambda d: (d.muc not in dung, v.index(d)))[:MAX_DOAN_NHOM]
        out += [{"nhom": d.nhom, "muc": d.muc, "start": d.start, "end": d.end, "noi_dung": d.text[:MAX_TRICH]}
                for d in sorted(uu, key=lambda d: d.start)]
    return out


# ── căn cứ, bước, bản nháp ────────────────────────────────────────────────────
def hien_thi_cc(c: dict[str, Any]) -> str:
    k = c.get("khoan")
    return f"Điều {c['dieu']}{f' khoản {k}' if k not in (None, '') else ''} {c['ten_van_ban']} ({c['so_hieu']})"


def _cc(key: str) -> dict[str, Any]:
    c = can_cu_all()[key]
    return {"ma": key, "hien_thi": hien_thi_cc(c),
            **{k: c.get(k) for k in ("so_hieu", "ten_van_ban", "dieu", "khoan", "ten", "trich")}}


def can_cu_cua(lvp: LoaiViPham, cd: str, loai: str) -> list[str]:
    ks = list(lvp.can_cu.get(cd, ())) + list(lvp.can_cu_theo_loai.get(loai, ()))
    ks += list(lvp.can_cu_theo_che_do_loai.get(cd, {}).get(loai, ()))
    return list(dict.fromkeys(ks))


def _ten_ben(result: dict[str, Any], loai: str) -> tuple[str, str]:
    """(bên người dùng, bên kia) theo vai trò trên bản đã che, vd ("Bên cho thuê", "Bên thuê ([CA_NHAN_2])")."""
    from services.contract_review import contract_types as T

    toi_ma = result.get("ben_nguoi_dung") or ""
    t = T.get(loai)
    ten = {r.ma: r.ten for r in (t.vai_tro if t else ())}
    ben = {b.get("ma"): b for b in result.get("cac_ben_v2") or []}

    def goi(m: str) -> str:
        b = ben.get(m) or {}
        n, nh = b.get("ten") or ten.get(m) or "", b.get("nhan") or ""
        return f"{n} ({nh})" if n and nh and nh not in n else (n or nh)

    kia = next((m for m in ten if m != toi_ma), "")
    return (goi(toi_ma) if toi_ma in ten else "Bên yêu cầu"), (goi(kia) or "Bên vi phạm")


def ban_nhap(lvp: LoaiViPham, result: dict[str, Any], loai: str, kq: KetQua, hom_nay: date) -> str:
    toi, kia = _ten_ben(result, loai)
    g = kq.gia_tri
    tieu_de = (result.get("tieu_de") or result.get("loai_van_ban") or "hợp đồng").strip()
    ky = doc_ngay(result.get("ngay_ky"))
    can = f"Căn cứ {tieu_de}{' ký ngày ' + fmt_ngay(ky) if ky else ''} giữa {toi} và {kia};"
    han = doc_ngay(g.get("han"))
    if lvp.id == "cham_thanh_toan":
        con = g.get("so_tien_con", g.get("so_tien"))
        if con is None or han is None:
            return ""
        lai = g.get("lai_cham_tra")
        body = [
            "VĂN BẢN YÊU CẦU THANH TOÁN", f"Kính gửi: {kia}", "", can,
            f"Khoản tiền {fmt_tien(g['so_tien'])} đến hạn thanh toán ngày {fmt_ngay(han)}"
            + (f"; {kia} đã trả {fmt_tien(g['so_tien'] - con)}" if con != g["so_tien"] else "") + ".",
            f"Đến ngày {fmt_ngay(hom_nay)}, số tiền {fmt_tien(con)} vẫn chưa được thanh toán"
            + (f" (chậm {g['so_ngay_cham']} ngày)" if g.get("so_ngay_cham") else "") + ".",
            f"Đề nghị {kia} thanh toán số tiền {fmt_tien(con)}"
            + (f" cùng tiền lãi chậm trả {fmt_tien(lai)} tính đến ngày {fmt_ngay(hom_nay)}" if lai else "")
            + " trong vòng … ngày kể từ ngày nhận văn bản này.",
        ]
    elif lvp.id == "cham_giao_ban_giao":
        if han is None:
            return ""
        body = ["VĂN BẢN YÊU CẦU THỰC HIỆN HỢP ĐỒNG", f"Kính gửi: {kia}", "", can,
                f"Theo hợp đồng, {kia} phải thực hiện việc giao / bàn giao / hoàn thành chậm nhất ngày {fmt_ngay(han)}. "
                f"Đến ngày {fmt_ngay(hom_nay)}, {kia} vẫn chưa thực hiện"
                + (f" (chậm {g['so_ngay_cham']} ngày)" if g.get("so_ngay_cham") else "") + ".",
                f"Đề nghị {kia} thực hiện đầy đủ nghĩa vụ trong vòng … ngày kể từ ngày nhận văn bản này"
                + (f" và thanh toán tiền phạt vi phạm {fmt_tien(g['tien_phat'])}" if g.get("tien_phat") else "") + "."]
    elif lvp.id == "don_phuong_cham_dut":
        ngay = doc_ngay(g.get("_ngay_cham_dut"))
        body = ["VĂN BẢN PHẢN ĐỐI VIỆC ĐƠN PHƯƠNG CHẤM DỨT HỢP ĐỒNG", f"Kính gửi: {kia}", "", can,
                f"{kia} đã thông báo chấm dứt hợp đồng" + (f" từ ngày {fmt_ngay(ngay)}" if ngay else "")
                + " không đúng thoả thuận trong hợp đồng / quy định của pháp luật.",
                f"Đề nghị {kia} tiếp tục thực hiện hợp đồng"
                + (f", hoặc thanh toán các khoản theo quy định (trong đó khoản trả thêm ít nhất "
                   f"{fmt_tien(g['hai_thang_luong'])})" if g.get("hai_thang_luong") else
                   ", hoặc bồi thường thiệt hại phát sinh")
                + " trong vòng … ngày kể từ ngày nhận văn bản này."]
    else:
        body = ["VĂN BẢN YÊU CẦU THỰC HIỆN ĐÚNG HỢP ĐỒNG", f"Kính gửi: {kia}", "", can,
                f"{kia} đã không thực hiện / thực hiện không đúng nghĩa vụ: … (mô tả cụ thể).",
                f"Đề nghị {kia} khắc phục trong vòng … ngày kể từ ngày nhận văn bản này"
                + (f" và thanh toán tiền phạt vi phạm {fmt_tien(g['tien_phat'])}" if g.get("tien_phat") else "") + "."]
    body += [f"Quá thời hạn trên, {toi} sẽ áp dụng các biện pháp theo hợp đồng và quy định của pháp luật, kể cả "
             "khởi kiện.", "", "…, ngày … tháng … năm …", toi, "(ký, ghi rõ họ tên)"]
    return "\n".join(body)


HUONG_DAN = ("Trả lời theo thứ tự: (1) hợp đồng quy định gì — trích nguyên văn trong ngoặc kép kèm số Điều từ "
             "dieu_khoan; điều khoản nào không có thì nói rõ hợp đồng không quy định; (2) bạn có thể yêu cầu gì — "
             "số liệu lấy NGUYÊN từ tinh_toan (hien_thi) kèm cách tính, không tự cộng trừ hay tính thêm; (3) các "
             "bước nên làm — theo buoc, nêu căn cứ; (4) lưu ý thời hạn (thời hiệu); (5) khi nào nên gặp luật sư. "
             "KHÔNG nêu con số nào không có trong tinh_toan hoặc câu trích; không tự giả định dữ kiện. Có can_hoi "
             "thì hỏi lại người dùng các câu đó trước, không tính thay. Có ban_nhap thì chép nguyên văn trong khối "
             "``` (giữ nhãn che như [CA_NHAN_1]).")


def guide(*, loai_vi_pham: str, du_kien: dict[str, Any] | None, text: str, search: SearchFn,
          result: dict[str, Any], hom_nay: date) -> dict[str, Any]:
    """Kết quả tool breach_guide (JSON được). `text`: bản đã che; `search`: tìm mục theo từ khoá (như contract_clause)."""
    cat = load()
    lvp = cat.get(str(loai_vi_pham or "").strip())
    if lvp is None:
        return {"loi": "loai_vi_pham không hợp lệ", "cac_loai": [{"ma": v.id, "ten": v.ten, "mo_ta": v.mo_ta}
                                                                 for v in cat.values()]}
    dk = {k: v for k, v in (du_kien or {}).items() if v not in (None, "")}
    loai = ((result.get("loai_hop_dong") or {}).get("ma") if isinstance(result.get("loai_hop_dong"), dict)
            else result.get("loai_hop_dong")) or ""
    out: dict[str, Any] = {"loai_vi_pham": lvp.id, "ten": lvp.ten, "hom_nay": fmt_ngay(hom_nay)}
    if loai not in lvp.ap_cho:
        from services.contract_review import contract_types as T
        out["chua_ho_tro"] = (f"Hướng dẫn \"{lvp.ten}\" chưa có cho {T.ten(loai, loai) if loai else 'loại hợp đồng này'}"
                              "; trả lời bằng điều khoản hợp đồng và tra cứu luật như bình thường, khuyên gặp luật sư.")
        return out
    toi = result.get("ben_nguoi_dung")
    can_la = lvp.ben_bi_vi_pham.get(loai)
    if can_la and toi and toi != can_la:
        out["luu_y_ben"] = ("Theo lần rà soát, người dùng không phải bên thường bị vi phạm kiểu này: hỏi lại người dùng "
                            "ai vi phạm trước khi hướng dẫn.")
    cd, ly_do = che_do(loai, result, dk)
    doan = doc_dieu_khoan(text, search, lvp)
    kq = KetQua()
    han = co_so = None
    if "han" in lvp.phep_tinh:
        han = _tinh_han(kq, lvp, doan, dk)
    if "so_tien" in lvp.phep_tinh:
        co_so = _so_tien_thanh_toan(kq, loai, doan, dk)
    if "gia_tri_vi_pham" in lvp.phep_tinh:
        co_so = _gia_tri_vi_pham(kq, doan, dk, mac_dinh_ca_hd=lvp.id == "cham_giao_ban_giao")
    so_ngay = None
    if "so_ngay_cham" in lvp.phep_tinh and han is not None:
        so_ngay = (hom_nay - han).days
        if so_ngay <= 0:
            kq.luu_y.append(f"Hôm nay ({fmt_ngay(hom_nay)}) chưa quá hạn ({fmt_ngay(han)}): chưa có vi phạm chậm hạn.")
        else:
            kq.them("so_ngay_cham", "Số ngày chậm", so_ngay, f"{so_ngay} ngày",
                    f"từ sau ngày {fmt_ngay(han)} đến ngày {fmt_ngay(hom_nay)}")
    if "lai_cham_tra" in lvp.phep_tinh:
        _lai(kq, cd, doan, co_so, so_ngay)
    if "bao_truoc" in lvp.phep_tinh and cd != "lao_dong":
        t = _tim(_BAO_TRUOC, doan.get("cham_dut") or [])
        if t:
            kq.gia_tri["bao_truoc_hop_dong"] = {"so_ngay": _so(t[0]), "muc": t[1].muc}
    if "tien_phat" in lvp.phep_tinh and cd != "lao_dong" and (so_ngay is None or so_ngay > 0):
        _tien_phat(kq, cd, doan, co_so if "so_tien" in lvp.phep_tinh or "gia_tri_vi_pham" in lvp.phep_tinh
                   else doc_tien(dk.get("gia_tri_vi_pham")))
    if "so_tien" in lvp.phep_tinh and co_so and ("lai_cham_tra" in kq.gia_tri or "tien_phat" in kq.gia_tri):
        phan = [(co_so, "tiền còn chậm trả")] + [(kq.gia_tri[k], t) for k, t in (("lai_cham_tra", "lãi chậm trả"),
                                                                                ("tien_phat", "tiền phạt"))
                                                if kq.gia_tri.get(k)]
        tong = sum(x for x, _ in phan)
        kq.them("tong_yeu_cau", "Tổng số tiền có thể yêu cầu đến hôm nay", tong, fmt_tien(tong),
                " + ".join(f"{fmt_tien(x)} {t}" for x, t in phan) + " (lãi tiếp tục tính đến ngày trả thực tế)")
    if "lao_dong" in lvp.phep_tinh and cd == "lao_dong":
        nc = _lao_dong(kq, doan, dk, hom_nay)
        if nc:
            kq.gia_tri["_ngay_cham_dut"] = nc.isoformat()
    if "thoi_hieu" in lvp.phep_tinh and cd in THOI_HIEU:
        moc = han + timedelta(days=1) if han else (doc_ngay(dk.get("ngay_biet")) or doc_ngay(dk.get("ngay_cham_dut")))
        _thoi_hieu(kq, cd, moc)
    if cd is None:
        kq.hoi("hai_ben_thuong_nhan", CAU_HOI["hai_ben_thuong_nhan"])
    cd_cc = cd or "dan_su"
    keys = can_cu_cua(lvp, cd_cc, loai)
    ngay_ky = str(result.get("ngay_ky") or "")
    if ngay_ky and any(ngay_ky < str(can_cu_all()[k]["hieu_luc_tu"]) for k in keys):
        kq.luu_y.append("Hợp đồng ký trước ngày một số văn bản căn cứ có hiệu lực: căn cứ dưới đây theo văn bản hiện "
                        "hành, cần luật sư đối chiếu văn bản áp dụng lúc ký.")
    if lvp.luu_y_theo_loai.get(loai):
        kq.luu_y.append(lvp.luu_y_theo_loai[loai])
    buoc = []
    for b in lvp.buoc:
        bk = [k for k in (b.get("can_cu") or {}).get(cd_cc, ()) if k in keys]
        buoc.append({"id": b["id"], "noi_dung": b["noi_dung"], "can_cu": [hien_thi_cc(can_cu_all()[k]) for k in bk]})
    out.update({
        "che_do": cd or "chua_ro", "che_do_ten": TEN_CHE_DO.get(cd or "", "chưa rõ (cần hỏi)"),
        **({"che_do_ly_do": ly_do} if ly_do else {}),
        "dieu_khoan": _trich(doan, kq),
        "khong_co": [g["nhom"] for g in lvp.dieu_khoan_can_doc if not doan.get(g["nhom"])],
        "can_hoi": kq.can_hoi,
        "tinh_toan": kq.tinh_toan,
        "luu_y": kq.luu_y,
        "buoc": buoc,
        "can_cu": [_cc(k) for k in keys],
        "huong_dan": HUONG_DAN,
    })
    if not kq.can_hoi:
        bn = ban_nhap(lvp, result, loai, kq, hom_nay)
        if bn:
            out["ban_nhap"] = bn
    return out


TOOL = {"type": "function", "function": {
    "name": "breach_guide",
    "description": (
        "Hướng dẫn khi BÊN KIA vi phạm hợp đồng người dùng đã gửi (chậm trả tiền, chậm giao / bàn giao, tự ý chấm dứt, "
        "không làm đúng cam kết): đọc điều khoản liên quan, TÍNH số ngày chậm / tiền phạt / lãi / thời hiệu bằng code, "
        "các bước xử lý có căn cứ và bản nháp văn bản yêu cầu. Gọi khi người dùng nói bên kia vi phạm và hỏi phải làm "
        "gì, đòi được bao nhiêu. Chỉ truyền dữ kiện người dùng ĐÃ nói, đúng ô (ngày mốc khác hạn, số đã trả khác số "
        "đến hạn); không tự đoán, không tự tính hạn hay số tiền: để trống thì code đọc từ hợp đồng."),
    "parameters": {"type": "object", "properties": {
        "loai_vi_pham": {"type": "string", "enum": []},
        "du_kien": {"type": "object", "description": "Dữ kiện người dùng đã nói (bỏ trống nếu không nói)", "properties": {
            "han": {"type": "string", "description": (
                "CHỈ khi người dùng nói thẳng đó là hạn trả / hạn giao (YYYY-MM-DD). Ngày nghiệm thu, ngày nhận hàng, "
                "ngày nhận đủ tiền, ngày ký, ngày bắt đầu kỳ KHÔNG phải hạn: đưa vào ngay_moc / ky_bat_dau")},
            "han_da_xac_nhan": {"type": "boolean", "description": "true khi người dùng đã xác nhận ngày ở han đúng là hạn"},
            "ky_bat_dau": {"type": "string", "description": "Ngày bắt đầu kỳ bị chậm (hoặc một ngày trong tháng của kỳ), YYYY-MM-DD"},
            "ngay_moc": {"type": "string", "description": (
                "Ngày xảy ra sự kiện mà hợp đồng dùng để tính hạn (nghiệm thu, nhận đủ tiền, giao hàng…), YYYY-MM-DD; "
                "code cộng thời hạn của hợp đồng")},
            "so_tien_cham": {"type": "number", "description": (
                "Tổng khoản đến hạn (đồng), CHỈ khi người dùng nói rõ số phải trả; KHÔNG phải số bên kia đã trả. Bỏ "
                "trống để code lấy từ hợp đồng")},
            "da_tra": {"type": "number", "description": "Số tiền bên kia ĐÃ trả (đồng), vd \"mới chuyển 20 triệu\" → 20000000"},
            "gia_tri_vi_pham": {"type": "number", "description": "Giá trị phần hàng / việc bị vi phạm (đồng) nếu người dùng nói"},
            "hai_ben_thuong_nhan": {"type": "boolean", "description": "Người dùng cho biết hai bên đều là doanh nghiệp / hộ kinh doanh hay không"},
            "ngay_cham_dut": {"type": "string", "description": "Ngày bên kia báo / bắt đầu chấm dứt, YYYY-MM-DD"},
            "luong_thang": {"type": "number", "description": "Lương tháng theo hợp đồng lao động (đồng) nếu người dùng nói"},
            "ngay_biet": {"type": "string", "description": "Ngày người dùng biết quyền lợi bị xâm phạm, YYYY-MM-DD"},
        }},
        "hop_dong": {"type": "string", "description": "Mã hợp đồng; bỏ trống = hợp đồng đang nói tới"},
    }, "required": ["loai_vi_pham"]},
}}


def tool_schema() -> dict[str, Any]:
    import copy

    t = copy.deepcopy(TOOL)
    p = t["function"]["parameters"]["properties"]["loai_vi_pham"]
    p["enum"] = ma()
    p["description"] = "; ".join(f"{v.id}: {v.mo_ta}" for v in load().values())
    return t
