"""Đọc và kiểm khai báo loại văn bản (types/*.yaml, ngoai_pham_vi.yaml). Khai báo sai thì lỗi ngay lúc nạp.

Mẫu trong YAML là biểu thức chính quy, viết bằng chữ thường có dấu; {co, kd} khi bản bỏ dấu cần mẫu riêng.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any, Optional

import yaml

from .chuan import Mau

HERE = os.path.dirname(os.path.abspath(__file__))
THU_TU = ("vay", "xac_nhan_no", "uy_quyen_don_gian", "thue_nha", "dat_coc", "mua_ban", "ban_xe", "dich_vu")
KIEU = {"tien", "phan_tram", "thang", "ngay", "chu"}


class KhaiBaoLoi(ValueError):
    pass


@dataclass(frozen=True)
class Truong:
    id: str
    ten: str
    kieu: str
    dinh_danh: bool
    mac_dinh: bool = False             # con số cùng kiểu không kèm tên trường thì vào ô này
    theo_thang: bool = False
    ten_goi: tuple[str, ...] = ()      # danh từ: "sửa <tên gọi> thành …"
    dong_tu_goi: tuple[str, ...] = ()  # động từ đứng trước giá trị: "vay 50 triệu"


@dataclass(frozen=True)
class LuaChon:
    nhan: str
    loai: Optional[str]                # None: [Tìm hiểu quy định], [Văn bản khác]
    tra_loi: Optional[Mau] = None


@dataclass(frozen=True)
class Hoi:
    cau_hoi: str
    lua_chon: tuple[LuaChon, ...]
    ro_khi: tuple[Mau, ...] = ()


@dataclass(frozen=True)
class Loai:
    ma: str
    ten: str
    ten_van_ban: tuple[Mau, ...] = ()
    tu_khoa: tuple[Mau, ...] = ()
    loai_tru: tuple[Mau, ...] = ()
    thang: frozenset = frozenset()
    thang_tu_khoa: frozenset = frozenset()
    hoi: Optional[Hoi] = None
    vai_tro: dict[str, str] = field(default_factory=dict)
    truong: tuple[Truong, ...] = ()
    phien_ban: int = 1
    muc: str = "nhap"

    def o(self, id_: str) -> Truong:
        return next(t for t in self.truong if t.id == id_)


def _muc(d: dict) -> str:
    if not (d.get("ai_doi_chieu") and d.get("chu_du_an_duyet")):
        return "nhap"
    return "da_duyet" if d.get("nguoi_duyet") else "thu_nghiem"


def _mau(xs: Any) -> tuple[Mau, ...]:
    return tuple(Mau.tu_yaml(x) for x in xs or [])


def doc_loai(d: dict, scope: Optional[dict] = None) -> Loai:
    """`scope`: khai báo tương ứng ở contract_review/scopes, để vai trò hai bên khớp với bộ rà soát."""
    ma = str(d.get("ma") or "")

    def can(dk: Any, msg: str) -> None:
        if not dk:
            raise KhaiBaoLoi(f"{ma or '?'}: {msg}")

    can(ma and d.get("ten") and d.get("tu_khoa") and d.get("vai_tro"), "thiếu ma, ten, tu_khoa hoặc vai_tro")
    muc = _muc(d)
    can(muc == "nhap" or d.get("can_cu"), "từ mức thu_nghiem phải có can_cu")
    can(not d.get("nguoi_duyet") or muc == "da_duyet", "có nguoi_duyet mà thiếu ai_doi_chieu hoặc chu_du_an_duyet")
    vai_tro = {v["ma"]: v["ten"] for v in d["vai_tro"]}
    if scope is not None:
        can(set(vai_tro) == {v["ma"] for v in scope["vai_tro"]}, "vai_tro không khớp scopes")
    truong = tuple(Truong(**{**t, "ten_goi": tuple(t.get("ten_goi") or ()), "dong_tu_goi": tuple(t.get("dong_tu_goi") or ())})
                   for t in d.get("truong") or [])
    can(len({t.id for t in truong}) == len(truong), "trùng mã trường")
    for t in truong:
        can(t.kieu in KIEU, f"trường {t.id}: kieu lạ")
    for k in KIEU:
        can(sum(1 for t in truong if t.kieu == k and t.mac_dinh) <= 1, f"hai trường mặc định cùng kiểu {k}")
    h = d.get("hoi")
    hoi = Hoi(h["cau_hoi"], tuple(LuaChon(x["nhan"], x["loai"], Mau.tu_yaml(x["tra_loi"])) for x in h["lua_chon"]), _mau(h.get("ro_khi"))) if h else None
    return Loai(ma=ma, ten=d["ten"], ten_van_ban=_mau(d.get("ten_van_ban")), tu_khoa=_mau(d["tu_khoa"]), loai_tru=_mau(d.get("loai_tru")),
                thang=frozenset(d.get("thang") or ()), thang_tu_khoa=frozenset(d.get("thang_tu_khoa") or ()), hoi=hoi, vai_tro=vai_tro,
                truong=truong, phien_ban=int(d.get("phien_ban") or 1), muc=muc)


def _yaml(*p: str) -> Any:
    with open(os.path.join(HERE, *p), encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _nap() -> tuple[dict[str, Loai], dict[str, Loai]]:
    loai: dict[str, Loai] = {}
    for ma in THU_TU:
        d = _yaml("types", f"{ma}.yaml")
        if d.get("ma") != ma:
            raise KhaiBaoLoi(f"{ma}.yaml: ma không khớp tên file")
        scope = _yaml("..", "contract_review", "scopes", f"{d['scope']}.yaml") if d.get("scope") else None
        loai[ma] = doc_loai(d, scope)
    ngoai = {ma: Loai(ma=ma, ten=d["ten"], ten_van_ban=_mau(d["dau_hieu"])) for ma, d in _yaml("ngoai_pham_vi.yaml").items()}
    moi = set(loai) | set(ngoai)
    for t in loai.values():
        la = (t.thang | t.thang_tu_khoa | {c.loai for c in (t.hoi.lua_chon if t.hoi else ())}) - moi
        if la:
            raise KhaiBaoLoi(f"{t.ma}: loại lạ {sorted(la)}")
    return loai, ngoai


LOAI, NGOAI = _nap()
