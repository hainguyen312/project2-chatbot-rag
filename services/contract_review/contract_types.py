"""
Loại hợp đồng có bộ kiểm tra riêng (03-thiet-ke.md mục 11, 12): đọc từ `scopes/*.yaml`, không viết cứng trong code
hay prompt. Có file = loại mức `rieng`; còn lại là `khac` (mức `chung`).
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

SCOPES_DIR = Path(__file__).with_name("scopes")
KHAC = "khac"
CHUA_CO_BO_RIENG = ("Loại hợp đồng này chưa có bộ kiểm tra riêng; đã rà soát theo nguyên tắc chung về hợp đồng.")


@dataclass(frozen=True)
class VaiTro:
    ma: str
    ten: str
    tu_khoa: tuple[str, ...]


@dataclass(frozen=True)
class LoaiHopDong:
    loai: str
    ten: str
    uu_tien: int
    tu_khoa: tuple[str, ...]
    vai_tro: tuple[VaiTro, ...]
    ben_goi_y: str | None


def norm(s: str) -> str:
    """Chữ thường, NFC, gộp khoảng trắng; đồng nhất "uỷ/ủy", "hoá/hóa" không cần ở đây (từ khoá viết như văn bản)."""
    return " ".join(unicodedata.normalize("NFC", s or "").lower().split())


@lru_cache(maxsize=1)
def all_types() -> tuple[LoaiHopDong, ...]:
    out = []
    for p in sorted(SCOPES_DIR.glob("*.yaml")):
        if p.stem == "chung":              # phạm vi chung về hợp đồng (bước 7b, scope.py), không phải một loại
            continue
        d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        if d.get("loai") != p.stem:
            raise ValueError(f"{p.name}: loai phải trùng tên file")
        roles = tuple(VaiTro(r["ma"], r["ten"], tuple(norm(k) for k in r.get("tu_khoa") or ()))
                      for r in d.get("vai_tro") or ())
        goi_y = d.get("ben_goi_y")
        if goi_y is not None and goi_y not in {r.ma for r in roles}:
            raise ValueError(f"{p.name}: ben_goi_y không có trong vai_tro")
        out.append(LoaiHopDong(d["loai"], d["ten"], int(d.get("uu_tien", 100)),
                               tuple(norm(k) for k in d.get("tu_khoa") or ()), roles, goi_y))
    return tuple(sorted(out, key=lambda t: (t.uu_tien, t.loai)))


def by_code() -> dict[str, LoaiHopDong]:
    return {t.loai: t for t in all_types()}


def codes() -> list[str]:
    return [t.loai for t in all_types()]


def get(loai: str | None) -> LoaiHopDong | None:
    return by_code().get(loai or "")


def muc_ho_tro(loai: str | None) -> str:
    return "rieng" if get(loai) else "chung"


def ten(loai: str | None, ten_goi_y: str | None = None) -> str:
    t = get(loai)
    return t.ten if t else (ten_goi_y or "Hợp đồng (loại khác)")
