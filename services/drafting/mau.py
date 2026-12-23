"""Phần văn bản của một loại (trường trên thẻ, điều khoản): kiểm khai báo lúc nạp và xuất cho trình duyệt.

Trình duyệt tự ẩn/hiện ô, kiểm ô và dựng văn bản từ khai báo này; giá trị người dùng điền không bao giờ tới đây.
`khi` chỉ có bốn phép co, trong, bang, khac, mọi vế nối bằng "và"; không có biểu thức tự do.
"""
from __future__ import annotations

import re
from typing import Any, Callable

from services.contract_review import pii

PHEP = {"co", "trong", "bang", "khac"}
DINH_DANG = {"bang_chu"}
MAC_DINH = {"hom_nay"}                                     # mặc định tính ở trình duyệt; còn lại phải là mã của một lựa chọn
TU_BO_NHO = {"ho_ten", "nam_sinh"}
_CHO = re.compile(r"\{([^{}]*)\}")
_DAN = re.compile(r"Điều (\d+)\b(?! Bộ luật| Luật)")
_CO_TRUONG = ("id", "ten", "kieu", "ben", "nhom", "bat_buoc", "khi", "goi_nhap", "in_ra", "mac_dinh_gia_tri", "suy_tu", "sau_ngay", "tu_ngay", "tu_bo_nho", "nhac_trong",
              "nhac_qua_khu", "lua_chon", "nhan_che")
QUY_TAC = "quy_tac"                                        # nhan_che: ô vẫn gửi nguyên chữ khi rà soát, chỉ máy chủ che theo quy tắc


def _rule_tran(ma: str) -> dict:
    from services.contract_review.rules import engine

    return next((r for r in engine.load()[0] if r["id"] == ma), {})


def _kiem_khi(khi: Any, truong: dict[str, dict], noi: str, can: Callable[[Any, str], None]) -> None:
    can(isinstance(khi, dict) and khi and set(khi) <= PHEP, f"{noi}: khi chỉ có {sorted(PHEP)}")
    for phep, v in khi.items():
        can(isinstance(v, dict if phep in ("bang", "khac") else list) and v, f"{noi}: vế {phep} sai dạng")
        for k in v:
            can(k in truong, f"{noi}: khi dùng trường không khai: {k}")
            if phep in ("bang", "khac"):
                can(v[k] in {c["ma"] for c in truong[k].get("lua_chon") or []}, f"{noi}: {k} không có lựa chọn {v[k]}")


def _kiem_chu(chu: str, truong: dict[str, dict], noi: str, can: Callable[[Any, str], None]) -> None:
    for x in _CHO.findall(chu):
        ten, _, dang = x.partition("|")
        can(ten in truong, f"{noi}: trường không khai: {ten}")
        can(not dang or (dang in DINH_DANG and truong[ten]["kieu"] == "tien"), f"{noi}: định dạng lạ: {x}")
    can(not re.search(r"[{}]", _CHO.sub("", chu)), f"{noi}: ngoặc nhọn thừa")


def kiem(d: dict, vai_tro: dict[str, str], can: Callable[[Any, str], None]) -> None:
    """Loại có `dieu_khoan` thì phải khai đủ. `can(điều kiện, câu lỗi)` ném KhaiBaoLoi."""
    dk = d.get("dieu_khoan")
    if not dk:
        return
    can(d.get("can_cu"), "có dieu_khoan thì phải có can_cu")
    can(all(c.get("so_hieu") and c.get("dieu") and re.fullmatch(r"\d{60}|\d{80}", str(c.get("mapc"))) for c in d["can_cu"]), "can_cu thiếu so_hieu, dieu hoặc mapc")
    vb = d.get("van_ban") or {}
    can(vb.get("tieu_de") and vb.get("mo_dau") and vb.get("sau_cac_ben"), "van_ban thiếu tieu_de, mo_dau hoặc sau_cac_ben")
    truoc: dict[str, dict] = {}
    for t in d["truong"]:
        noi = f"trường {t['id']}"
        can(t.get("ben") is None or t["ben"] in vai_tro, f"{noi}: ben lạ")
        can((t["kieu"] == "chon") == bool(t.get("lua_chon")), f"{noi}: chỉ kieu chon có lua_chon")
        if t.get("khi"):
            _kiem_khi(t["khi"], truoc, noi, can)            # chỉ dựa vào ô đứng trước, nên không vòng
        # Ô định danh quên khai cách che thì không nạp được, để giá trị không lặng lẽ rời trình duyệt lúc rà soát
        can(t.get("nhan_che") in ({QUY_TAC, *pii.LOAI} if t.get("dinh_danh") else {None}), f"{noi}: ô định danh phải có nhan_che, ô khác thì không")
        md = t.get("mac_dinh_gia_tri")
        can(md is None or md in MAC_DINH or md in {c["ma"] for c in t.get("lua_chon") or []}, f"{noi}: mac_dinh_gia_tri lạ")
        can(t.get("tu_bo_nho") is None or t["tu_bo_nho"] in TU_BO_NHO, f"{noi}: tu_bo_nho lạ")
        for k in ("sau_ngay", "tu_ngay"):
            can(t.get(k) is None or truoc.get(t[k], {}).get("kieu") == "ngay", f"{noi}: {k} phải là ô ngày đứng trước")
        if t.get("tran_tu_rule"):
            can(isinstance(_rule_tran(t["tran_tu_rule"]).get("nguong"), (int, float)), f"{noi}: tran_tu_rule không tồn tại")
        truoc[t["id"]] = t
    for t in d["truong"]:
        for k, v in (t.get("suy_tu") or {}).items():
            can(k in truoc and v in {c["ma"] for c in t.get("lua_chon") or []}, f"trường {t['id']}: suy_tu sai")
    _kiem_chu(vb["mo_dau"], truoc, "mo_dau", can)
    ma = [k["id"] for x in dk for k in x["khoan"]]
    can(len(set(ma)) == len(ma), "trùng mã khoản")
    for i, x in enumerate(dk, 1):
        can(x.get("tieu_de") and x.get("khoan"), f"Điều {i}: thiếu tiêu đề hoặc khoản")
        for k in x["khoan"]:
            noi = f"khoản {k['id']}"
            if k.get("khi"):
                _kiem_khi(k["khi"], truoc, noi, can)
            _kiem_chu(k["noi_dung"], truoc, noi, can)
            can(all(1 <= int(n) <= len(dk) for n in _DAN.findall(k["noi_dung"])), f"{noi}: dẫn tới Điều không có")


def xuat(d: dict, vai_tro: dict[str, str], muc: str) -> dict[str, Any]:
    """Khai báo gửi cho trình duyệt. Trần lấy từ rules/*.yaml lúc gọi, không chép số vào mẫu."""
    truong = []
    for t in d["truong"]:
        x = {k: t[k] for k in _CO_TRUONG if t.get(k) not in (None, False)}
        x["dinh_danh"] = bool(t.get("dinh_danh"))        # luôn có: trình duyệt không gửi rà soát khi không rõ ô nào phải che
        if t.get("tran_tu_rule"):
            r = _rule_tran(t["tran_tu_rule"])
            cc = r["can_cu"]
            x["tran"] = {"nguong": r["nguong"], "don_vi": r["don_vi"], "can_cu": f"Điều {cc['dieu']} khoản {cc['khoan']} {cc['ten_van_ban']}"}
        truong.append(x)
    return {"ma": d["ma"], "ten": d["ten"], "phien_ban": int(d.get("phien_ban") or 1), "muc": muc,
            "vai_tro": [{"ma": k, "ten": v} for k, v in vai_tro.items()], "ghi_chu_the": d.get("ghi_chu_the") or [], "truong": truong,
            "van_ban": d["van_ban"], "dieu_khoan": d["dieu_khoan"]}
