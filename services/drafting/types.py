"""Đọc và kiểm khai báo loại văn bản (types/*.yaml, ngoai_pham_vi.yaml). Khai báo sai thì lỗi ngay lúc nạp.

Mẫu trong YAML là biểu thức chính quy, viết bằng chữ thường có dấu; {co, kd} khi bản bỏ dấu cần mẫu riêng.
"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional

import yaml

from . import mau
from .chuan import Mau

_log = logging.getLogger(__name__)
_VN = timezone(timedelta(hours=7))
HERE = os.path.dirname(os.path.abspath(__file__))
THU_TU = ("vay", "xac_nhan_no", "uy_quyen_don_gian", "thue_nha", "dat_coc", "mua_ban", "ban_xe", "dich_vu")
KIEU = {"tien", "phan_tram", "thang", "ngay", "chu", "chon", "so", "nam", "can_cuoc", "dien_thoai", "so_tai_khoan"}
_NHAN_DIEN = {"id", "ten", "kieu", "dinh_danh", "mac_dinh", "theo_thang", "ten_goi", "dong_tu_goi"}      # khoá mà bước nhận diện đọc
_THE = {"bat_buoc", "nhom", "ben", "khi", "goi_nhap", "in_ra", "lua_chon", "mac_dinh_gia_tri", "suy_tu", "sau_ngay", "tu_ngay", "tu_bo_nho", "nhac_trong", "nhac_qua_khu",
        "tran_tu_rule", "nhan_che", "cua", "tinh", "khong_qua", "chi_nhan_ngay", "toi_thieu", "nhac_khi", "nhac_qua_khu_bat",
        "toi_da", "trong_thang", "xet_chu", "nhac_chua_18", "chan_chua_15", "giai_thich"}                      # khoá của thẻ điền, xem mau.py


class KhaiBaoLoi(ValueError):
    pass


def hom_nay() -> date:
    return datetime.now(_VN).date()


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
    khai_bao: dict = field(default_factory=dict, repr=False, compare=False)      # YAML gốc

    @property
    def co_dieu_khoan(self) -> bool:
        """Dựng lại được văn bản đã lưu, kể cả khi mẫu đã hết hạn."""
        return bool(self.khai_bao.get("dieu_khoan"))

    @property
    def co_mau(self) -> bool:
        """Mở được thẻ điền: có điều khoản, và chưa qua ngày luật mà mẫu dựa vào hết hiệu lực."""
        han = self.khai_bao.get("het_han")
        return self.co_dieu_khoan and (han is None or hom_nay() <= han)

    @property
    def can_xem_lai(self) -> bool:
        ngay = self.khai_bao.get("xem_lai")
        return ngay is not None and hom_nay() >= ngay

    def xuat(self) -> dict[str, Any]:
        return mau.xuat(self.khai_bao, self.vai_tro, self.muc)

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
    can(all(d.get(k) is None or type(d[k]) is date for k in ("het_han", "xem_lai")), "het_han, xem_lai phải là ngày")
    can("27/2023/QH15" not in {c.get("so_hieu") for c in d.get("can_cu") or []} or (d.get("het_han") and d.get("xem_lai")), "dẫn Luật Nhà ở 2023 thì phải có het_han và xem_lai")
    vai_tro = {v["ma"]: v["ten"] for v in d["vai_tro"]}
    if scope is not None:
        can(set(vai_tro) == {v["ma"] for v in scope["vai_tro"]}, "vai_tro không khớp scopes")
    for t in d.get("truong") or []:
        can(set(t) <= _NHAN_DIEN | _THE, f"trường {t.get('id')}: khoá lạ {sorted(set(t) - _NHAN_DIEN - _THE)}")
        # Bản lưu vào tài khoản chỉ có thông tin của chính người dùng, nên ô định danh nào cũng phải rõ là của ai
        chu = [x for x in (t.get("ben"), t.get("cua")) if x is not None]
        can(len(chu) == 1 and chu[0] in {*vai_tro, *([mau.CA_HAI] if t.get("cua") else [])} if t.get("dinh_danh") else t.get("cua") is None,
            f"trường {t.get('id')}: ô định danh phải khai đúng một trong ben, cua; ô khác không có cua")
    truong = tuple(Truong(**{**{k: v for k, v in t.items() if k in _NHAN_DIEN}, "ten_goi": tuple(t.get("ten_goi") or ()), "dong_tu_goi": tuple(t.get("dong_tu_goi") or ())})
                   for t in d.get("truong") or [])
    can(len({t.id for t in truong}) == len(truong), "trùng mã trường")
    for t in truong:
        can(t.kieu in KIEU, f"trường {t.id}: kieu lạ")
    for k in KIEU:
        can(sum(1 for t in truong if t.kieu == k and t.mac_dinh) <= 1, f"hai trường mặc định cùng kiểu {k}")
    mau.kiem(d, vai_tro, can)
    h = d.get("hoi")
    hoi = Hoi(h["cau_hoi"], tuple(LuaChon(x["nhan"], x["loai"], Mau.tu_yaml(x["tra_loi"])) for x in h["lua_chon"]), _mau(h.get("ro_khi"))) if h else None
    return Loai(ma=ma, ten=d["ten"], ten_van_ban=_mau(d.get("ten_van_ban")), tu_khoa=_mau(d["tu_khoa"]), loai_tru=_mau(d.get("loai_tru")),
                thang=frozenset(d.get("thang") or ()), thang_tu_khoa=frozenset(d.get("thang_tu_khoa") or ()), hoi=hoi, vai_tro=vai_tro,
                truong=truong, phien_ban=int(d.get("phien_ban") or 1), muc=muc, khai_bao=d)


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
    ngoai = {ma: Loai(ma=ma, ten=d["ten"], ten_van_ban=_mau(d["dau_hieu"]), khai_bao=d) for ma, d in _yaml("ngoai_pham_vi.yaml").items()}
    moi = set(loai) | set(ngoai)
    for t in loai.values():
        la = (t.thang | t.thang_tu_khoa | {c.loai for c in (t.hoi.lua_chon if t.hoi else ())}) - moi
        if la:
            raise KhaiBaoLoi(f"{t.ma}: loại lạ {sorted(la)}")
    return loai, ngoai


def nhac_xem_lai(loai: dict[str, Loai]) -> None:
    for t in loai.values():
        if t.can_xem_lai:
            _log.warning("Mẫu %s đã tới ngày phải xem lại (%s); sau %s thẻ không mở nữa", t.ma, t.khai_bao["xem_lai"], t.khai_bao["het_han"])


LOAI, NGOAI = _nap()
nhac_xem_lai(LOAI)
