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
CHI_NHAN_NGAY = {"da_qua", "tu_hom_nay"}                   # ngày không ở tương lai; ngày không lùi về quá khứ
_NHAC_KHI = {"truoc_ngay", "tu_moc", "qua_nam", "lai_vuot"}          # mỗi câu nhắc đúng một điều kiện, trình duyệt xét; chỉ nhắc, không chặn
# Mã điều trong kho: Pháp Điển (60 hoặc 80 chữ số), hoặc điều nạp từ văn bản mà Pháp Điển chưa có (services/lawdata/store.py)
_MAPC = re.compile(r"\d{60}|\d{80}|VB:[^\s:]+:D\d+[a-zđ]?")
KHOAN = "khoan:"                                           # {khoan:2b} in số thứ tự của khoản, vd 2.2
_CHO = re.compile(r"\{([^{}]*)\}")
_DAN = re.compile(r"Điều (\d+)\b(?! Bộ luật| Luật)")
_CO_TRUONG = ("id", "ten", "kieu", "ben", "nhom", "bat_buoc", "khi", "goi_nhap", "in_ra", "mac_dinh_gia_tri", "suy_tu", "sau_ngay", "tu_ngay", "tu_bo_nho", "nhac_trong",
              "nhac_qua_khu", "lua_chon", "nhan_che", "cua", "tinh", "khong_qua", "chi_nhan_ngay", "toi_thieu", "toi_da", "trong_thang", "xet_chu", "nhac_chua_18", "chan_chua_15", "giai_thich")
CHU_TU_DO = {"chu", "nam", "can_cuoc", "dien_thoai", "so_tai_khoan"}
CA_HAI = "ca_hai"                                          # cua: ô có thể nhắc tới cả hai bên, không bao giờ lưu vào tài khoản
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


def _kiem_chu(chu: str, truong: dict[str, dict], noi: str, can: Callable[[Any, str], None], khoan: dict[str, dict] | None = None) -> None:
    for x in _CHO.findall(chu):
        if x.startswith(KHOAN):
            k = (khoan or {}).get(x[len(KHOAN):])
            can(k and not k.get("khi"), f"{noi}: dẫn tới khoản không có hoặc có lúc bị ẩn: {x}")
            continue
        ten, _, dang = x.partition("|")
        can(ten in truong, f"{noi}: trường không khai: {ten}")
        can(truong[ten]["kieu"] != "chon" or truong[ten].get("in_ra") or all(c.get("in_ra") for c in truong[ten]["lua_chon"]), f"{noi}: {ten} in ra mà lựa chọn thiếu in_ra")
        can(not dang or (dang in DINH_DANG and truong[ten]["kieu"] == "tien"), f"{noi}: định dạng lạ: {x}")
    can(not re.search(r"[{}]", _CHO.sub("", chu)), f"{noi}: ngoặc nhọn thừa")


def _kiem_nhac(t: dict, truong: dict[str, dict], can: Callable[[Any, str], None]) -> None:
    noi = f"trường {t['id']}: nhac_khi"
    ngay = lambda k: truong.get(k, {}).get("kieu") == "ngay"  # noqa: E731
    for n in t.get("nhac_khi") or []:
        dk = set(n) - {"chu"}
        can(n.get("chu") and len(dk) == 1 and dk <= _NHAC_KHI, f"{noi} cần chu và đúng một trong {sorted(_NHAC_KHI)}")
        if "lai_vuot" in n:
            v = n["lai_vuot"]
            can(t["kieu"] == "tien" and truong.get(v.get("goc"), {}).get("kieu") == "tien" and ngay(v.get("tu")) and ngay(v.get("den")), f"{noi}: lai_vuot sai ô")
            can(isinstance(_rule_tran(v.get("rule")).get("nguong"), (int, float)), f"{noi}: rule không tồn tại")
        else:
            can(t["kieu"] == "ngay", f"{noi}: chỉ cho ô ngày")
            for k in ("truoc_ngay", "tu_moc"):
                can(k not in n or re.fullmatch(r"\d{4}-\d\d-\d\d", str(n[k])), f"{noi}: {k} sai")
            can("qua_nam" not in n or (isinstance(n["qua_nam"].get("so"), int) and ngay(n["qua_nam"].get("den"))), f"{noi}: qua_nam sai")


def _kiem_xet_chu(d: Any, noi: str, can: Callable[[Any, str], None]) -> None:
    """Cụm chữ chặn hoặc nhắc trong ô tự do, trình duyệt xét (frontend/src/lib/draft-chu.ts). Chữ thường, có dấu, "òa" chứ không "oà"."""
    can(isinstance(d, dict) and set(d) <= {"bo_qua", "chan", "nhac"} and (d.get("chan") or d.get("nhac")), f"{noi}: xet_chu sai khoá")
    ms = list(d.get("bo_qua") or [])
    for x in (*(d.get("chan") or []), *(d.get("nhac") or [])):
        can(set(x) == {"chu", "mau"} and x["chu"] and x["mau"], f"{noi}: xet_chu cần chu và mau")
        ms += x["mau"]
    for m in ms:
        s = m.get("mau") if isinstance(m, dict) else m
        can(isinstance(s, str) and s == s.lower().replace("\\W", "") and not re.search(r"\(\?<|\\[bBpP]", s), f"{noi}: mẫu xet_chu sai")
        try:
            re.compile(s)
        except re.error:
            can(False, f"{noi}: mẫu xet_chu không đọc được")


def _xuat_nhac(n: dict) -> dict:
    """Trần của lai_vuot lấy từ rules/*.yaml như tran, điền luôn vào câu nhắc."""
    if "lai_vuot" not in n:
        return n
    v = dict(n["lai_vuot"])
    r = _rule_tran(v.pop("rule"))
    return {"chu": n["chu"].replace("{nguong}", f"{r['nguong']}{r['don_vi']}"), "lai_vuot": {**v, "nguong": r["nguong"]}}


def kiem(d: dict, vai_tro: dict[str, str], can: Callable[[Any, str], None]) -> None:
    """Loại có `dieu_khoan` thì phải khai đủ. `can(điều kiện, câu lỗi)` ném KhaiBaoLoi."""
    dk = d.get("dieu_khoan")
    if not dk:
        return
    can(d.get("can_cu"), "có dieu_khoan thì phải có can_cu")
    can(all(c.get("so_hieu") and c.get("dieu") and _MAPC.fullmatch(str(c.get("mapc"))) for c in d["can_cu"]), "can_cu thiếu so_hieu, dieu hoặc mapc")
    vb = d.get("van_ban") or {}
    can(vb.get("tieu_de") and (vb.get("cac_ben") or (vb.get("mo_dau") and vb.get("sau_cac_ben"))), "van_ban thiếu tieu_de, mo_dau hoặc sau_cac_ben")
    truoc: dict[str, dict] = {}
    for t in d["truong"]:
        noi = f"trường {t['id']}"
        can(t.get("ben") is None or t["ben"] in vai_tro, f"{noi}: ben lạ")
        can((t["kieu"] == "chon") == bool(t.get("lua_chon")), f"{noi}: chỉ kieu chon có lua_chon")
        if t.get("khi"):
            _kiem_khi(t["khi"], truoc, noi, can)            # chỉ dựa vào ô đứng trước, nên không vòng
        # Ô định danh quên khai cách che thì không nạp được, để giá trị không lặng lẽ rời trình duyệt lúc rà soát
        can(t.get("nhan_che") in ({QUY_TAC, *pii.LOAI} if t.get("dinh_danh") else {None}), f"{noi}: ô định danh phải có nhan_che, ô khác thì không")
        can(t["kieu"] not in CHU_TU_DO or t.get("dinh_danh"), f"{noi}: ô gõ chữ tự do hoặc số giấy tờ phải là dinh_danh")
        md = t.get("mac_dinh_gia_tri")
        can(md is None or md in MAC_DINH or md in {c["ma"] for c in t.get("lua_chon") or []}, f"{noi}: mac_dinh_gia_tri lạ")
        can(t.get("tu_bo_nho") is None or t["tu_bo_nho"] in TU_BO_NHO, f"{noi}: tu_bo_nho lạ")
        for k in ("sau_ngay", "tu_ngay"):
            can(t.get(k) is None or truoc.get(t[k], {}).get("kieu") == "ngay", f"{noi}: {k} phải là ô ngày đứng trước")
        if t.get("tran_tu_rule"):
            can(isinstance(_rule_tran(t["tran_tu_rule"]).get("nguong"), (int, float)), f"{noi}: tran_tu_rule không tồn tại")
        kieu = {k: x["kieu"] for k, x in truoc.items()}
        hieu = (t.get("tinh") or {}).get("hieu")
        can(t.get("tinh") is None or (t["kieu"] == "tien" and set(t["tinh"]) == {"hieu"} and len(hieu) == 2 and all(kieu.get(k) == "tien" for k in hieu)
                                      and not t.get("bat_buoc") and not t.get("dinh_danh")), f"{noi}: tinh phải là hiệu của hai ô tiền đứng trước")
        can(t.get("khong_qua") is None or (t["kieu"] == "tien" and kieu.get(t["khong_qua"]) == "tien"), f"{noi}: khong_qua phải là ô tiền đứng trước")
        can(t.get("chi_nhan_ngay") is None or (t["kieu"] == "ngay" and t["chi_nhan_ngay"] in CHI_NHAN_NGAY), f"{noi}: chi_nhan_ngay sai")
        can(t.get("toi_thieu") is None or t["kieu"] in ("so", "thang"), f"{noi}: toi_thieu chỉ cho ô số")
        can(t.get("toi_da") is None or (t["kieu"] in ("so", "thang") and t["toi_da"] >= (t.get("toi_thieu") or 1)), f"{noi}: toi_da chỉ cho ô số")
        can(t.get("trong_thang") is None or (t["kieu"] == "ngay" and isinstance(t["trong_thang"], int)), f"{noi}: trong_thang chỉ cho ô ngày")
        for k in ("nhac_chua_18", "chan_chua_15"):
            can(t.get(k) is None or t["kieu"] == "nam", f"{noi}: {k} chỉ cho ô năm sinh")
        if t.get("xet_chu"):
            can(t["kieu"] == "chu", f"{noi}: xet_chu chỉ cho ô chữ")
            _kiem_xet_chu(t["xet_chu"], noi, can)
        truoc[t["id"]] = t
    for t in d["truong"]:
        _kiem_nhac(t, truoc, can)
        for k, v in (t.get("suy_tu") or {}).items():
            can(k in truoc and v in {c["ma"] for c in t.get("lua_chon") or []}, f"trường {t['id']}: suy_tu sai")
    for i, s in enumerate((*(vb.get("cac_ben") or []), vb.get("mo_dau") or "", vb.get("truoc_ky") or "")):
        _kiem_chu(s, truoc, f"van_ban dòng {i + 1}", can)
    for x in (*(vb.get("ky") or []), *(vb.get("cach_in") or [])):
        can(x.get("ben") in vai_tro if "ben" in x else x.get("chu"), "van_ban: ky cần ben, cach_in cần chu")
        if x.get("khi"):
            _kiem_khi(x["khi"], truoc, "van_ban", can)
    can(not vb.get("ky") or any(not x.get("khi") for x in vb["ky"]), "van_ban: phải luôn có ít nhất một người ký")
    ma = [k["id"] for x in dk for k in x["khoan"]]
    can(len(set(ma)) == len(ma), "trùng mã khoản")
    theo_ma = {k["id"]: k for x in dk for k in x["khoan"]}
    for i, x in enumerate(dk, 1):
        can(x.get("tieu_de") and x.get("khoan"), f"Điều {i}: thiếu tiêu đề hoặc khoản")
        for k in x["khoan"]:
            noi = f"khoản {k['id']}"
            if k.get("khi"):
                _kiem_khi(k["khi"], truoc, noi, can)
            _kiem_chu(k["noi_dung"], truoc, noi, can, theo_ma)
            can(all(1 <= int(n) <= len(dk) for n in _DAN.findall(k["noi_dung"])), f"{noi}: dẫn tới Điều không có")


def xuat(d: dict, vai_tro: dict[str, str], muc: str) -> dict[str, Any]:
    """Khai báo gửi cho trình duyệt. Trần lấy từ rules/*.yaml lúc gọi, không chép số vào mẫu."""
    truong = []
    for t in d["truong"]:
        x = {k: t[k] for k in _CO_TRUONG if t.get(k) not in (None, False)}
        x["dinh_danh"] = bool(t.get("dinh_danh"))        # luôn có: trình duyệt không gửi rà soát khi không rõ ô nào phải che
        if t.get("nhac_khi"):
            x["nhac_khi"] = [_xuat_nhac(n) for n in t["nhac_khi"]]
        if t.get("tran_tu_rule"):
            r = _rule_tran(t["tran_tu_rule"])
            cc = r["can_cu"]
            x["tran"] = {"nguong": r["nguong"], "don_vi": r["don_vi"], "can_cu": f"Điều {cc['dieu']} khoản {cc['khoan']} {cc['ten_van_ban']}"}
        truong.append(x)
    return {"ma": d["ma"], "ten": d["ten"], "phien_ban": int(d.get("phien_ban") or 1), "muc": muc,
            "vai_tro": [{"ma": k, "ten": v} for k, v in vai_tro.items()], "ghi_chu_the": d.get("ghi_chu_the") or [], "truong": truong,
            "van_ban": d["van_ban"], "dieu_khoan": d["dieu_khoan"]}
