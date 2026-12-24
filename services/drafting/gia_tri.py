"""Bóc con số không định danh (tiền, lãi, thời hạn, ngày) khỏi tin nhắn và gán vào trường của một loại văn bản.

Không chắc con số thuộc ô nào thì bỏ, không đoán. Số trần (không đơn vị, không nhóm nghìn) không bao giờ lấy: có thể là số căn cước,
số tài khoản, số điện thoại.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Optional

from .chuan import Cau, Mau
from .types import Loai, Truong

_CHU_SO = {"một": 1, "hai": 2, "ba": 3, "bốn": 4, "tư": 4, "năm": 5, "lăm": 5, "sáu": 6, "bảy": 7, "bẩy": 7, "tám": 8, "chín": 9}
_CHU = r"một|mốt|hai|ba|bốn|tư|năm|lăm|sáu|bảy|bẩy|tám|chín|mười|mươi|chục|trăm|nửa"
_SO = rf"(?:\d+(?:[·¸]\d+)*|(?:{_CHU})(?: (?:{_CHU}))*)"
_KY_THANG = r"(?:(?:/|một|1|mỗi|hàng|theo|cho|là) )*tháng"
_KY_NAM = r"(?:(?:/|một|1|mỗi|hàng|theo) )*năm"
_KY_KHAC = r"(?:(?:/|một|1|mỗi|hàng|theo) )*(?:ngày|tuần|quý)"
_DV = {"tỷ": 10**9, "tỉ": 10**9, "ty": 10**9, "ti": 10**9, "triệu": 10**6, "trieu": 10**6, "tr": 10**6, "củ": 10**6, "cu": 10**6, "nghìn": 10**3,
       "nghin": 10**3, "ngàn": 10**3, "ngan": 10**3, "k": 10**3}
_DON_VI = r"tỷ|tỉ|triệu|tr|củ|nghìn|ngàn|k"

LAI_PHAI_HOI = 5      # dưới mức này mà không nói tháng hay năm thì không đoán; trùng LAI_PHAI_HOI ở frontend/src/lib/sua-loi.ts
_PHAN_TRAM = Mau(rf"(?P<so>{_SO}) (?:%|phần trăm)(?: (?:(?P<thang>{_KY_THANG})|(?P<nam>{_KY_NAM})|(?P<khac>{_KY_KHAC})))?")
_PHAN_TRAM_KY_TRUOC = Mau(rf"(?:một|1|mỗi|hàng) (?P<ky>tháng|năm) (?P<so>{_SO}) (?:%|phần trăm)")
_TIEN = Mau(rf"(?P<than>{_SO} (?:{_DON_VI})(?: (?:{_SO} (?:{_DON_VI})|rưỡi|\d{{1,3}}(?! (?:tháng|năm|ngày|%|/|người|phòng|cái|bộ))))*|\d{{1,3}}(?:[·¸]\d{{3}})+)"
            rf"(?: (?:đồng|đ|vnđ|vnd))?(?: (?P<thang>{_KY_THANG})(?! (?:trước|nay|qua|này|sau)))?")
_THANG = Mau(rf"(?P<so>{_SO}) (?P<dv>tháng|năm)(?P<ruoi> rưỡi)?(?! (?:trước|nay|qua|rồi|ngoái|tuổi|sau))")
_NGAY = Mau(r"(?P<d>\d{1,2}) (?:/|tháng) (?P<m>\d{1,2}) (?:/|năm) (?P<y>\d{4})")
_NGAY_CHAM = Mau(r"(?P<d>\d{1,2})·(?P<m>\d{1,2})·(?P<y>\d{4})")
_KHONG_PHAI_HAN = Mau(r"(?:mới|được|chậm|trễ|quá|nợ|đã|thử việc|suốt|gần|hơn|cách đây)")
_TIEN_KHAC = Mau(r"(?:lương|phạt|thu nhập|mất|lương tháng|kiếm|bị)(?: \w+)?")


@dataclass(frozen=True)
class GiaTri:
    kieu: str
    so: str
    dau: int
    cuoi: int
    theo_thang: bool = False


def _so(chu: str) -> Optional[Decimal]:
    """Số viết bằng chữ số hoặc bằng chữ (tới hàng trăm). Không đọc được → None."""
    if chu[0].isdigit():
        nhom = re.split("[·¸]", chu)
        if len(nhom) > 2 or (len(nhom) == 2 and len(nhom[1]) == 3 and nhom[0] != "0"):
            return Decimal("".join(nhom)) if all(len(x) == 3 for x in nhom[1:]) else None
        try:
            return Decimal(".".join(nhom))
        except InvalidOperation:
            return None
    from services.chat_safety.detect import bo_dau

    so = {**_CHU_SO, **{bo_dau(k): v for k, v in _CHU_SO.items()}, "mốt": 1, "mot": 1}
    tu = chu.split()
    if tu in (["nửa"], ["nua"]):
        return Decimal("0.5")
    tong, cho = 0, None
    for w in tu:
        if w in so:
            if cho is not None:
                return None
            cho = so[w]
        elif w in ("trăm", "tram"):
            if cho is None or tong:
                return None
            tong, cho = cho * 100, None
        elif w in ("mươi", "muoi", "chục", "chuc") and cho is not None:
            tong, cho = tong + cho * 10, None
        elif w in ("mười", "muoi", "chục", "chuc") and cho is None:
            tong += 10
        else:
            return None
    return Decimal(tong + (cho or 0)) or None


def _tien(than: str) -> Optional[Decimal]:
    tu, tong, truoc, i = than.split(), Decimal(0), None, 0
    if len(tu) == 1:
        return _so(tu[0]) if re.search("[·¸]", tu[0]) else None
    while i < len(tu):
        j = i
        while j < len(tu) and tu[j] not in _DV and tu[j] not in ("rưỡi", "ruoi"):
            j += 1
        dv = tu[j] if j < len(tu) else None
        if dv in ("rưỡi", "ruoi"):
            tong += Decimal(truoc or 0) / 2
        elif dv is None:                                   # "3 tr 5" = 3,5 triệu; "1 tr 250" = 1,25 triệu
            so = " ".join(tu[i:j])
            if not so.isdigit() or not truoc:
                return None
            tong += Decimal(so) * truoc / (10 ** len(so))
        else:
            so = _so(" ".join(tu[i:j])) if j > i else None
            if so is None or (truoc and _DV[dv] >= truoc):
                return None
            truoc = _DV[dv]
            tong += so * truoc
        i = j + 1
    return tong if tong > 0 else None


def _viet(d: Decimal) -> str:
    s = format(d.normalize(), "f")
    return s


def tim(c: Cau) -> list[GiaTri]:
    """Mọi giá trị trong câu, theo thứ tự xuất hiện. `so` rỗng: nhận ra có con số nhưng không đọc chắc được."""
    s, out = c, []

    def lay(mau: Mau, doc) -> None:
        nonlocal s
        for m in list(mau.tim(s)):
            kieu, so, thang = doc(m)
            out.append(GiaTri(kieu, _viet(so) if isinstance(so, Decimal) else (so or ""), m.start(), m.end(), thang))
            s = Cau(s.s[:m.start()] + "¤" * (m.end() - m.start()) + s.s[m.end():], s.khong_dau)

    def pt(m):
        so = _so(m["so"])
        g = m.groupdict()
        if so is None or g.get("khac"):
            return "phan_tram", None, False
        ky_thang = bool(g.get("thang")) or (g.get("ky") or "") in ("tháng", "thang")
        if so < LAI_PHAI_HOI and not (ky_thang or g.get("nam") or g.get("ky")):
            return "phan_tram", None, False              # "lãi 2%" thường là một tháng: để trống cho người dùng tự điền
        return "phan_tram", so * 12 if ky_thang else so, False

    def ngay(m):
        try:
            return "ngay", date(int(m["y"]), int(m["m"]), int(m["d"])).isoformat(), False
        except ValueError:
            return "ngay", None, False

    def thang(m):
        truoc = Cau(s.s[max(0, m.start() - 14):m.start()].rstrip() + " ", s.khong_dau)
        so = _so(m["so"])
        if so is None or any(x.end() >= len(truoc.s.rstrip()) for x in _KHONG_PHAI_HAN.tim(truoc)):
            return "thang", None, False
        so = (so + Decimal("0.5") if m["ruoi"] else so) * (12 if m["dv"] in ("năm", "nam") else 1)
        return "thang", so if so == so.to_integral_value() and 0 < so <= 1200 else None, False

    lay(_NGAY, ngay)
    lay(_NGAY_CHAM, ngay)
    lay(_PHAN_TRAM_KY_TRUOC, pt)
    lay(_PHAN_TRAM, pt)
    lay(_TIEN, lambda m: ("tien", _tien(m["than"]), bool(m["thang"])))
    lay(_THANG, thang)
    return sorted(out, key=lambda g: g.dau)


# "mới trả lãi 5 triệu", "còn nợ 3 tháng tiền lãi 5 triệu": tiền lãi, không phải gốc. "vay không lãi 50 triệu", "vay lãi 12% 50 triệu" thì vẫn là gốc
_TIEN_LAI_TRUOC = Mau(r"(?<!không )(?<!không tính )(?<!không có )(?<!không lấy )lãi(?! suất)(?! \d+(?:[·¸]\d+)* (?:%|phần trăm))")
_TIEN_LAI_SAU = Mau(r"^ *(?:là )?(?:tiền )?lãi(?= *$| (?:rồi|thôi|và|còn|mà|nhé|nha|ạ|của|tháng|cho))")
_LAN_KHI_BO_DAU = {"mượn", "nợ"}                          # "muon": muốn/mượn; "no": nó/nợ


def _la_tien_lai(giua: str, sau: Cau) -> bool:
    return _TIEN_LAI_TRUOC.co_trong(sau.voi(giua)) or _TIEN_LAI_SAU.co_trong(sau)


def _ten(t: Truong) -> list[str]:
    return [*t.ten_goi, *t.dong_tu_goi]


def o_cua(c: Cau, g: GiaTri, loai: Loai) -> tuple[Optional[Truong], bool]:
    """(trường của giá trị, có gọi tên trường không). Tên gần nhất đứng trước, trong cùng mệnh đề, cách tối đa 4 chữ."""
    ung = [t for t in loai.truong if t.kieu == g.kieu and not t.dinh_danh]
    if not ung:
        return None, False
    truoc = Cau(c.s[:g.dau].split("|")[-1], c.khong_dau)
    sau_ve = Cau(c.s[g.cuoi:].split("|")[0], c.khong_dau)
    tot: Optional[tuple[int, int, Truong]] = None
    for t in ung:
        for goi in _ten(t):
            if c.khong_dau and goi in _LAN_KHI_BO_DAU:
                continue
            for m in Mau(goi).tim(truoc):
                if t.kieu == "tien" and "lãi" not in goi and _la_tien_lai(truoc.s[m.end():], sau_ve):
                    continue
                if len(truoc.s[m.end():].split()) <= 4 and (tot is None or (m.end(), m.end() - m.start()) > tot[:2]):
                    tot = (m.end(), m.end() - m.start(), t)
    sau = Cau(" " + " ".join(c.s[g.cuoi:].split("|")[0].split()[:3]) + " ", c.khong_dau)
    for t in ung:                                         # "50 triệu tiền cọc": tên đứng ngay sau thắng động từ đứng trước
        if any(m.start() <= 1 for goi in t.ten_goi for m in Mau(goi).tim(sau)) and not (tot and tot[2].ten_goi and any(
                m.end() == tot[0] for goi in tot[2].ten_goi for m in Mau(goi).tim(truoc))):
            return t, True
    if tot:
        return tot[2], True
    if g.kieu == "tien" and any(m.end() >= len(truoc.s.rstrip()) for m in _TIEN_KHAC.tim(truoc)):
        return None, False
    if g.theo_thang:
        return next((t for t in ung if t.theo_thang), None), False
    return next((t for t in ung if t.mac_dinh), None), False


def goi_y(c: Cau, loai: Loai) -> dict[str, str]:
    """{mã trường: giá trị}. Hai giá trị khác nhau cho một ô: lấy cái có gọi tên trường; vẫn hai cái thì bỏ ô đó."""
    co_ten: dict[str, set[str]] = {}
    khong_ten: dict[str, set[str]] = {}
    for g in tim(c):
        t, goi = o_cua(c, g, loai)
        if t and (goi or (g.kieu, g.so) != ("thang", "1")):          # "… một tháng" đứng lẻ là kỳ trả, không phải thời hạn
            (co_ten if goi else khong_ten).setdefault(t.id, set()).add(g.so)
    out = {}
    for t in loai.truong:
        xs = co_ten.get(t.id) or khong_ten.get(t.id) or set()
        if len(xs) == 1 and "" not in xs:
            out[t.id] = next(iter(xs))
    return out
