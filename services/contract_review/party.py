"""
Các bên của hợp đồng (03-thiet-ke.md mục 1 bước 3, mục 2): mã vai trò, loại chủ thể, gợi ý bên người dùng.

- Mã vai trò: loại có bộ riêng thì khớp từ khoá vai trò trong `scopes/<loai>.yaml` ("Bên cung cấp dịch vụ" →
  `ben_cung_ung_dich_vu`); không khớp hoặc loại `khac` thì lấy từ chính cách hợp đồng gọi bên đó, bỏ dấu
  ("BÊN ĐẶT GIA CÔNG" → `ben_dat_gia_cong`). Tên chung "Bên A" có chú thích vai trò trong ngoặc ("BÊN A (bên góp vốn)")
  thì dùng chú thích.
- Loại chủ thể đọc từ nhãn che (`[CA_NHAN_n]`, `[DOANH_NGHIEP_n]`…), không qua LLM.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Iterable

from services.contract_review import contract_types as T

LOAI_CHU_THE = {"CA_NHAN": "ca_nhan", "HO_KINH_DOANH": "ho_kinh_doanh", "DOANH_NGHIEP": "doanh_nghiep",
                "TO_CHUC": "to_chuc", "BEN": "khong_ro"}
TEN_CHU_THE = {"ca_nhan": "cá nhân", "ho_kinh_doanh": "hộ kinh doanh", "doanh_nghiep": "doanh nghiệp",
               "to_chuc": "tổ chức", "khong_ro": "không rõ"}
_GENERIC = re.compile(r"^bên\s+[a-zđ]$")
_ALIAS = re.compile(r"\bbên\s+([a-zđ])\b", re.IGNORECASE)


def bo_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    return unicodedata.normalize("NFC", "".join(c for c in s if unicodedata.category(c) != "Mn")) \
        .replace("đ", "d").replace("Đ", "D")


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", bo_dau(T.norm(s))).strip("_")


def tach_vai_tro(nhan_dong: str) -> tuple[str, str | None]:
    """
    "BÊN CHO THUÊ (Bên A)" → ("bên cho thuê", "Bên A"); "BÊN A (bên quản lý)" → ("bên quản lý", "Bên A");
    "BÊN NHẬN ĐẶT CỌC (Bên A — bên bán xe)" → ("bên nhận đặt cọc", "Bên A"); "BÊN B" → ("bên b", "Bên B").
    """
    s = T.norm(nhan_dong)
    chinh, _, ngoac = s.partition("(")
    chinh, ngoac = chinh.strip(" :"), ngoac.rstrip(") :")
    alias = None
    m = _ALIAS.search(ngoac) or (_ALIAS.fullmatch(chinh) if _GENERIC.match(chinh) else None)
    if m:
        alias = f"Bên {m.group(1).upper()}"
    if _GENERIC.match(chinh):
        for phan in re.split(r"[—–,;-]", ngoac):
            phan = phan.strip()
            if phan.startswith("bên ") and not _GENERIC.match(phan):
                return phan, alias
    return chinh, alias


def ma_vai_tro(vai_tro_text: str, loai: str | None) -> str:
    """Mã chuẩn của loại (khớp từ khoá dài nhất) hoặc slug của chính tên vai trò."""
    t = T.norm(vai_tro_text)
    lhd = T.get(loai)
    if lhd:
        best = None
        for r in lhd.vai_tro:
            for k in r.tu_khoa:
                if k and (t == k or t.startswith(k + " ")) and (best is None or len(k) > best[0]):
                    best = (len(k), r.ma)
        if best:
            return best[1]
    return slug(t) or "ben"


def ten_vai_tro(ma: str, vai_tro_text: str, loai: str | None) -> str:
    lhd = T.get(loai)
    for r in (lhd.vai_tro if lhd else ()):
        if r.ma == ma:
            return r.ten
    t = (vai_tro_text or "").strip()
    return t[:1].upper() + t[1:] if t else "Một bên"


def gan_vai_tro(cac_ben: Iterable[dict[str, Any]], loai: str | None) -> list[dict[str, Any]]:
    """Gắn `ma`/`ten` vai trò theo loại; hai bên trùng mã thì thêm hậu tố bí danh để vẫn chọn được."""
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for b in cac_ben:
        ma = ma_vai_tro(b.get("vai_tro_text") or "", loai)
        if ma in seen:
            ma = f"{ma}_{slug(b.get('bi_danh') or str(len(out) + 1))}"
        seen.add(ma)
        out.append({**b, "ma": ma, "ten": ten_vai_tro(ma, b.get("vai_tro_text") or "", loai)})
    return out


def ben_goi_y(cac_ben: list[dict[str, Any]], loai: str | None) -> str | None:
    """Gợi ý sẵn ở màn chọn bên: bên cấu hình trong YAML nếu có mặt; người dùng luôn đổi được."""
    lhd = T.get(loai)
    ma_co = [b["ma"] for b in cac_ben]
    if lhd and lhd.ben_goi_y in ma_co:
        return lhd.ben_goi_y
    return None


def chu_the(cac_ben: list[dict[str, Any]]) -> str | None:
    """"Bên cho vay: cá nhân; Bên vay: cá nhân" cho bước đối chiếu; None khi không bên nào rõ loại."""
    if not any(b.get("loai_chu_the") not in (None, "khong_ro") for b in cac_ben):
        return None
    return "; ".join(f"{b['ten']}: {TEN_CHU_THE.get(b.get('loai_chu_the') or 'khong_ro', 'không rõ')}"
                     for b in cac_ben)
