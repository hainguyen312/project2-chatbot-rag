"""Tra căn cứ theo phạm vi văn bản của loại hợp đồng (03-thiet-ke.md mục 11, bước 7b; cờ DOC_REVIEW_SCOPED_SEARCH).

Ưu tiên, không lọc cứng: lấy pool rộng hơn từ `vector_search` hiện có, code chấm lại điểm theo phạm vi
(`scopes/<loai>.yaml` → `van_ban`, cộng phần chung `scopes/chung.yaml`), rồi trả về số kết quả như cũ.
- văn bản `chinh` / `chung` của loại → nhân hệ số tăng;
- văn bản `dieu_kien` (vd Luật Thương mại khi hai bên là thương nhân): điều kiện đúng → tăng; sai → giảm mạnh (vd áp
  Luật Thương mại cho hợp đồng giữa hai cá nhân); chưa rõ → giữ nguyên;
- ngoài phạm vi → nhân hệ số giảm, gắn `ngoai_pham_vi: true`;
- không kết quả nào trong phạm vi → giữ thứ hạng toàn kho như v1 (dự phòng, có đếm).
Hệ số là cấu hình (HE_SO), chọn bằng eval. Mọi `so_hieu` và khoảng Điều trong YAML đã mở kho Pháp Điển để xác minh.
"""
from __future__ import annotations

import re
import threading
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable

import yaml

SCOPES_DIR = Path(__file__).with_name("scopes")
CHUNG = "chung"
POOL = 30
HE_SO = {"chinh": 1.3, "chung": 1.15, "dieu_kien": 1.15, "dieu_kien_sai": 0.6, "ngoai": 0.8}
VAI_TRO = ("chinh", "chung", "dieu_kien")
DIEU_KIEN = ("ca_hai_thuong_nhan", "kinh_doanh_voi_nguoi_tieu_dung")   # điều kiện của rules.engine._dieu_kien
_SO_DIEU = re.compile(r"Điều\s+(\d+)[a-zđ]?\s+.+?\s+số\s+([0-9]+/[0-9]{4}/[A-ZĐ0-9\-]+)")


@dataclass(frozen=True)
class VanBan:
    so_hieu: str
    vai_tro: str
    dieu: tuple[tuple[int, int], ...] = ()          # rỗng = cả văn bản
    ap_dung_khi: str | None = None                  # tên điều kiện của rules.engine._dieu_kien
    ten: str = ""


@dataclass
class Stats:
    goi: int = 0
    du_phong: int = 0
    trong_pham_vi: int = 0
    ngoai_pham_vi: int = 0
    dieu_kien_sai: int = 0
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def as_dict(self) -> dict[str, int]:
        return {k: getattr(self, k) for k in ("goi", "du_phong", "trong_pham_vi", "ngoai_pham_vi", "dieu_kien_sai")}


def _khoang(v: Any) -> tuple[tuple[int, int], ...]:
    """"385-429" | [430, 454] | ["116-129", 328] → ((385, 429),)…"""
    if v is None:
        return ()
    items = v if isinstance(v, list) and not (len(v) == 2 and all(isinstance(x, int) for x in v)) else [v]
    out = []
    for it in items:
        if isinstance(it, int):
            out.append((it, it))
        elif isinstance(it, list):
            out.append((int(it[0]), int(it[1])))
        else:
            a, _, b = str(it).partition("-")
            out.append((int(a), int(b or a)))
    return tuple(out)


def _read(p: Path) -> tuple[tuple[VanBan, ...], tuple[dict[str, str], ...]]:
    d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    vbs = []
    for x in d.get("van_ban") or ():
        if x.get("vai_tro") not in VAI_TRO:
            raise ValueError(f"{p.name}: vai_tro '{x.get('vai_tro')}' không hợp lệ")
        if x.get("ap_dung_khi") and x["ap_dung_khi"] not in DIEU_KIEN:
            raise ValueError(f"{p.name}: ap_dung_khi '{x['ap_dung_khi']}' không có")
        vbs.append(VanBan(str(x["so_hieu"]), x["vai_tro"], _khoang(x.get("dieu")), x.get("ap_dung_khi"),
                          str(x.get("ten") or "")))
    thieu = tuple({"ten": str(t["ten"]), "ly_do": str(t.get("ly_do") or "")} for t in d.get("thieu_trong_kho") or ())
    return tuple(vbs), thieu


@lru_cache(maxsize=None)
def pham_vi(loai: str | None) -> tuple[tuple[VanBan, ...], tuple[dict[str, str], ...]]:
    """(văn bản, thiếu trong kho) của loại; loại không có file (khac) → chỉ phần chung."""
    vb_c, thieu_c = _read(SCOPES_DIR / f"{CHUNG}.yaml")
    p = SCOPES_DIR / f"{loai}.yaml"
    if not loai or loai == CHUNG or not p.exists():
        return vb_c, thieu_c
    vb, thieu = _read(p)
    return vb + vb_c, thieu + thieu_c


def so_dieu(hit: dict[str, Any]) -> tuple[int, str] | None:
    m = _SO_DIEU.search(hit.get("vbqppl") or "")
    return (int(m.group(1)), m.group(2)) if m else None


def xep(hit: dict[str, Any], vbs: tuple[VanBan, ...], dk: dict[str, bool | None]) -> str:
    """Vai trò của một kết quả tra cứu trong phạm vi: chinh | chung | dieu_kien | dieu_kien_sai | dieu_kien_chua_ro |
    ngoai. Điều thuộc nhiều mục → mục ưu tiên cao nhất."""
    sd = so_dieu(hit)
    if not sd:
        return "ngoai"
    n, so = sd
    best = "ngoai"
    rank = {"chinh": 0, "chung": 1, "dieu_kien": 2, "dieu_kien_chua_ro": 3, "dieu_kien_sai": 4, "ngoai": 5}
    for v in vbs:
        if v.so_hieu != so or (v.dieu and not any(a <= n <= b for a, b in v.dieu)):
            continue
        r = v.vai_tro
        if v.ap_dung_khi:
            ok = dk.get(v.ap_dung_khi)
            r = "dieu_kien" if ok else ("dieu_kien_sai" if ok is False else "dieu_kien_chua_ro")
        if rank[r] < rank[best]:
            best = r
    return best


def dieu_kien(vbs: tuple[VanBan, ...], cac_ben: list[dict[str, Any]]) -> dict[str, bool | None]:
    from services.contract_review.rules import engine
    out: dict[str, bool | None] = {}
    for v in vbs:
        if v.ap_dung_khi and v.ap_dung_khi not in out:
            out[v.ap_dung_khi] = engine._dieu_kien(v.ap_dung_khi, cac_ben, {})[0]
    return out


def cham_lai(hits: list[dict[str, Any]], loai: str | None, cac_ben: list[dict[str, Any]], *,
             top_k: int, stats: Stats | None = None) -> list[dict[str, Any]]:
    """Chấm lại pool kết quả theo phạm vi; trả top_k (bản sao). Web giữ nguyên vị trí tương đối theo điểm."""
    vbs, _ = pham_vi(loai)
    dk = dieu_kien(vbs, cac_ben)
    pd = [h for h in hits if h.get("source", "phapdien") == "phapdien"]
    xs = [xep(h, vbs, dk) for h in pd]
    trong = [x for x in xs if x in ("chinh", "chung", "dieu_kien")]
    if stats is not None:
        with stats._lock:
            stats.goi += 1
            if not trong:
                stats.du_phong += 1
    if not trong:                       # dự phòng: thứ hạng toàn kho như v1
        return [dict(h) for h in hits[:top_k]]
    out = []
    for h, x in zip(pd, xs):
        he_so = HE_SO.get(x, 1.0) if x != "dieu_kien_chua_ro" else 1.0
        g = {**h, "score": round(float(h.get("score", 0.0)) * he_so, 6), "pham_vi": x}
        if x in ("ngoai", "dieu_kien_sai"):
            g["ngoai_pham_vi"] = True
        out.append(g)
    out.sort(key=lambda h: -float(h.get("score", 0.0)))
    out = out[:top_k]
    if stats is not None:
        with stats._lock:
            for g in out:
                if g.get("ngoai_pham_vi"):
                    stats.ngoai_pham_vi += 1
                else:
                    stats.trong_pham_vi += 1
                stats.dieu_kien_sai += g.get("pham_vi") == "dieu_kien_sai"
    return out + [dict(h) for h in hits if h.get("source", "phapdien") != "phapdien"]


def search_fn(search: Callable[..., list[dict[str, Any]]], loai: str | None, cac_ben: list[dict[str, Any]], *,
              top_k: int, pool: int = POOL, stats: Stats | None = None) -> Callable[[str], list[dict[str, Any]]]:
    """Bọc hàm tra cứu: lấy pool rộng (`search(q, top_k=pool)`), chấm lại, trả top_k."""
    def run(q: str) -> list[dict[str, Any]]:
        return cham_lai(search(q, top_k=pool) or [], loai, cac_ben, top_k=top_k, stats=stats)
    return run
