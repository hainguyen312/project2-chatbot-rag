"""
Tầng luật bằng code (03-thiet-ke.md mục 4), sau cờ DOC_REVIEW_RULES (bước 5).

Đầu vào: loại HĐ, các bên (loại chủ thể từ nhãn che), ngày ký, và các trường đã bóc (mỗi trường = câu trích đã kiểm
có trong văn bản). Engine đọc số bằng code (parse.py), so ngưỡng trong YAML, ra phát hiện tầng luật:
- vượt ngưỡng + điều kiện áp dụng thoả → `trai_luat`;
- thiếu trường/không đọc được số/điều kiện chủ thể không rõ → `can_xem_lai` (không kết luận);
- trong ngưỡng → ghi vào `da_kiem_tra` (để giao diện nói rõ đã kiểm, và để hạ cảnh báo LLM trùng chỗ).
Rule `kieu: mac_dinh` (quy định "trừ trường hợp có thoả thuận khác", vd đặt cọc Điều 328 khoản 2): so điều khoản với
mức mặc định của luật — đúng mặc định → `da_kiem_tra` (kèm `mac_dinh`); lệch → `bat_loi` cho bên chịu thiệt theo
chiều lệch (không bao giờ "trái luật"); không đọc được → không kết luận.
Rule `kieu: cho_phep` (điều khoản luật cho phép mà LLM hay báo nhầm) không đọc trường nào: xem tra_som.py, cham_tra.py.
Ngày ký ngoài khoảng hiệu lực của rule → không áp, ghi `warnings`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

import yaml

from services.contract_review.rules import parse as Pa

RULES_DIR = Path(__file__).resolve().parent
THUONG_NHAN = {"doanh_nghiep", "ho_kinh_doanh"}
TO_CHUC = {"doanh_nghiep", "to_chuc"}
BEN_KINH_DOANH = {"ben_ban", "ben_cung_ung_dich_vu"}
BEN_KHACH = {"ben_mua", "ben_su_dung_dich_vu"}
# Chức danh người quản lý doanh nghiệp (BLLĐ 2019 Điều 25 khoản 1 dẫn Luật Doanh nghiệp): chỉ dùng để chọn trần 180
# ngày; chức danh không khớp → trần 60 ngày nếu biết chức danh, không biết → cần xem lại.
CHUC_DANH_QUAN_LY = ("giám đốc", "tổng giám đốc", "phó giám đốc", "chủ tịch", "thành viên hội đồng", "kế toán trưởng",
                     "người quản lý doanh nghiệp")


@dataclass
class KetQua:
    phat_hien: list[dict[str, Any]] = field(default_factory=list)
    can_xem_lai: list[dict[str, Any]] = field(default_factory=list)
    da_kiem_tra: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    bat_loi: list[dict[str, Any]] = field(default_factory=list)


@lru_cache(maxsize=1)
def load() -> tuple[tuple[dict, ...], tuple[dict, ...]]:
    rules, truong = [], []
    for p in sorted(RULES_DIR.glob("*.yaml")):
        d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        truong += d.get("truong") or []
        rules += d.get("rules") or []
    ids = [r["id"] for r in rules]
    if len(ids) != len(set(ids)):
        raise ValueError("rule id trùng")
    keys = {t["key"] for t in truong}
    for r in rules:
        if r.get("kieu") != "cho_phep" and r["truong"] not in keys:
            raise ValueError(f"{r['id']}: truong {r['truong']} chưa khai báo")
    return tuple(rules), tuple(truong)


def ap_cho(item: dict, loai: str) -> bool:
    ls = item.get("loai_hop_dong") or []
    return (loai in ls or "tat_ca" in ls) and loai not in (item.get("khong_ap_cho") or [])


def truong_can(loai: str) -> list[dict]:
    """Các trường cần bóc cho loại HĐ này (rule mức chung `tat_ca` áp cả loại `khac`)."""
    return [t for t in load()[1] if ap_cho(t, loai)]


# ── điều kiện chủ thể ─────────────────────────────────────────────────────────
def _dieu_kien(ten: Optional[str], cac_ben: list[dict], fields: Optional[dict] = None) -> tuple[bool | None, str]:
    """→ (True: áp | False: không áp | None: không rõ → cần xem lại, lý do)."""
    loai = [b.get("loai_chu_the") or "khong_ro" for b in cac_ben]
    if not ten:
        return True, ""
    if ten == "ca_hai_thuong_nhan":
        if len(loai) < 2 or "khong_ro" in loai:
            return None, "không xác định được các bên có phải thương nhân không"
        if all(x in THUONG_NHAN for x in loai):
            return True, ""
        if any(x in THUONG_NHAN for x in loai):
            return None, "chỉ một bên là thương nhân: Luật Thương mại chỉ áp khi bên kia chọn áp dụng"
        return False, "hợp đồng giữa các bên không phải thương nhân"
    if ten == "khong_phai_ca_hai_thuong_nhan":
        if len(loai) >= 2 and all(x in THUONG_NHAN for x in loai):
            return False, "hợp đồng giữa thương nhân: lãi chậm trả theo Luật Thương mại"
        return True, ""
    if ten == "ben_cho_vay_khong_phai_to_chuc":
        ben = [b for b in cac_ben if b.get("ma") == "ben_cho_vay"]
        if not ben or (ben[0].get("loai_chu_the") or "khong_ro") == "khong_ro":
            return None, "không rõ bên cho vay là cá nhân hay tổ chức"
        if ben[0]["loai_chu_the"] in TO_CHUC:
            return None, "bên cho vay là tổ chức: nếu là tổ chức tín dụng thì áp quy định riêng"
        return True, ""
    if ten == "kinh_doanh_voi_nguoi_tieu_dung":
        ban = [b for b in cac_ben if b.get("ma") in BEN_KINH_DOANH]
        khach = [b for b in cac_ben if b.get("ma") in BEN_KHACH]
        if not ban or not khach:
            return None, "không xác định được bên cung ứng/bán và bên mua/sử dụng"
        lb, lk = ban[0].get("loai_chu_the") or "khong_ro", khach[0].get("loai_chu_the") or "khong_ro"
        if lb in THUONG_NHAN and lk in THUONG_NHAN:
            return False, "hai bên đều kinh doanh: không phải hợp đồng với người tiêu dùng"
        if lb in THUONG_NHAN and lk == "ca_nhan":
            return True, ""
        return None, "không chắc bên bán/cung ứng là tổ chức, cá nhân kinh doanh hoặc bên kia là người tiêu dùng"
    if ten == "hop_dong_duoi_1_thang":
        th = Pa.so_ngay(((fields or {}).get("thoi_han_hop_dong") or {}).get("trich_dan") or "")
        if th is None:
            return False, "không đọc được thời hạn hợp đồng"
        return (True, "") if th.gia_tri < 30 else (False, "hợp đồng từ 01 tháng trở lên")
    raise ValueError(f"điều kiện lạ: {ten}")


# ── đọc số ────────────────────────────────────────────────────────────────────
def _doc(rule: dict, fields: dict[str, dict]) -> tuple[Optional[Pa.SoDoc], str]:
    f = fields.get(rule["truong"]) or {}
    trich = f.get("trich_dan") or ""
    kieu = rule["doc"]
    if kieu == "co_mat":
        s = " ".join(trich.lower().split())
        hit = next((k for k in rule.get("tu_khoa") or [] if k in s), None)
        return (Pa.SoDoc(1.0, hit), "") if hit else (None, "")
    if kieu == "ty_le_luong_thu_viec":
        pct = Pa.phan_tram(trich)
        if pct:
            return pct, ""
        a = Pa.so_tien(trich)
        b = Pa.so_tien((fields.get("luong_chinh_thuc") or {}).get("trich_dan") or "")
        if a and b and b.gia_tri > 0:
            v = round(a.gia_tri / b.gia_tri * 100, 2)
            return Pa.SoDoc(v, a.nguyen_van, f"{a.nguyen_van} / {b.nguyen_van} = {v:g}%"), ""
        return None, "không đọc được tỷ lệ lương thử việc"
    return Pa.DOC[kieu](trich), ""


def _so(gia_tri: float, phep: str, nguong: float) -> bool:
    return {"<=": gia_tri <= nguong, ">=": gia_tri >= nguong, "<": gia_tri < nguong, ">": gia_tri > nguong}[phep]


def _nguong_thu_viec(rule: dict, fields: dict[str, dict]) -> tuple[Optional[float], str]:
    cd = " ".join(((fields.get("chuc_danh") or {}).get("trich_dan") or "").lower().split())
    if not cd:
        return None, "không rõ chức danh công việc"
    if any(k in cd for k in CHUC_DANH_QUAN_LY):
        return 180, "đối với công việc của người quản lý doanh nghiệp"
    return 60, "(trần cao nhất cho công việc không phải người quản lý doanh nghiệp)"


def _fmt(x: float) -> str:
    return f"{x:g}".replace(".", ",")


def run(*, loai: str, cac_ben: list[dict], ngay_ky: Optional[str], fields: dict[str, dict]) -> KetQua:
    """
    `fields[key] = {"trich_dan": str, "start": int, "end": int, "dieu_khoan": str}` (chỉ trường có câu trích kiểm
    được). Trả phát hiện theo khuôn result v2 (tầng luat).
    """
    out = KetQua()
    rules, _ = load()
    for r in rules:
        if not ap_cho(r, loai) or r.get("kieu") == "cho_phep":
            continue
        if ngay_ky and (ngay_ky < (r.get("hieu_luc_tu") or "0000") or ngay_ky > (r.get("hieu_luc_den") or "9999")):
            out.warnings.append(f"Ngày ký {ngay_ky} ngoài thời gian áp dụng của quy định {r['id']}: không kiểm.")
            continue
        f = fields.get(r["truong"])
        if not f:
            continue                                   # hợp đồng không có điều khoản này: không có gì để kiểm
        if r.get("kieu") == "mac_dinh":
            _so_mac_dinh(out, r, f)
            continue
        ok, ly_do = _dieu_kien(r.get("dieu_kien"), cac_ben, fields)
        if ok is False:
            out.da_kiem_tra.append({"rule_id": r["id"], "ket_qua": "khong_ap_dung", "ly_do": ly_do, **_vi_tri(f)})
            continue
        so, loi = _doc(r, fields)
        if r["doc"] == "co_mat":
            if so is None:
                continue                               # câu trích không chứa cụm bị cấm: không kết luận
            if ok is None or loai in (r.get("chi_xem_lai_cho") or []):
                out.can_xem_lai.append(_xem_lai(r, f, ly_do or "chưa chắc hợp đồng thuộc phạm vi áp dụng của quy định"))
                continue
            out.phat_hien.append(_finding(r, f, None, r["thong_diep"]))
            continue
        if so is None and r["doc"] in TACH_VE:
            ve = _tach_ve(r, f)
            if ve:                                     # nhiều mức nối bằng ";": kiểm từng vế, mỗi vế một mức
                for so_v, f_v in ve:
                    _kiem_so(out, r, f_v, so_v, ok, ly_do, loai, fields)
                continue
        if so is None and r.get("khong_lai_thi_thoi") and Pa.khong_tinh_lai(f.get("trich_dan") or ""):
            out.da_kiem_tra.append({"rule_id": r["id"], "ket_qua": "khong_ap_dung", "ly_do": "khoản này ghi rõ không tính lãi", **_vi_tri(f)})
            continue
        if so is None:
            out.can_xem_lai.append(_xem_lai(r, f, loi or "không đọc được con số trong điều khoản"))
            continue
        _kiem_so(out, r, f, so, ok, ly_do, loai, fields)
    return out


TACH_VE = {"phan_tram", "phan_tram_nam"}


def _tach_ve(r: dict, f: dict) -> list[tuple[Pa.SoDoc, dict]]:
    """Câu trích có nhiều mức nối bằng ";" → [(số, vị trí vế)]; vế nào cũng phải đọc được đúng một mức, không thì []."""
    trich, base = f.get("trich_dan") or "", f.get("start")
    out, pos = [], 0
    for ve in trich.split(";"):
        s = ve.strip()
        if s and any(ch.isdigit() for ch in s):
            so = Pa.DOC[r["doc"]](s)
            if so is None:
                return []
            off = pos + ve.index(s)
            out.append((so, {**f, "trich_dan": s,
                             "start": base + off if isinstance(base, int) else base,
                             "end": base + off + len(s) if isinstance(base, int) else f.get("end")}))
        pos += len(ve) + 1
    return out if len(out) >= 2 else []


def _kiem_so(out: KetQua, r: dict, f: dict, so: Pa.SoDoc, ok: bool | None, ly_do: str, loai: str,
             fields: dict[str, dict]) -> None:
    nguong, ghi_chu = float(r["nguong"]), ""
    if r.get("nguong_theo") == "thu_viec_theo_chuc_danh" and _so(so.gia_tri, r["phep_so"], nguong):
        n2, ghi_chu = _nguong_thu_viec(r, fields)
        if n2 is None:
            if so.gia_tri > 6:                     # mức thấp nhất của Điều 25 (06 ngày làm việc)
                out.can_xem_lai.append(_xem_lai(r, f, ghi_chu))
            return
        nguong = n2
    if _so(so.gia_tri, r["phep_so"], nguong):
        md = r.get("mac_dinh")
        out.da_kiem_tra.append({"rule_id": r["id"], "ket_qua": "dat", "chac": ok is True, "gia_tri": so.gia_tri, "nguong": nguong,
                                **({"mac_dinh": True} if md is not None and so.gia_tri == float(md) else {}),
                                **_vi_tri(f)})
        return
    if r.get("chi_xac_nhan"):
        out.can_xem_lai.append(_xem_lai(r, f, f"mức {_fmt(so.gia_tri)} khác mức luật quy định khi không có "
                                              f"thoả thuận khác ({_fmt(nguong)}); cần đối chiếu thêm"))
        return
    if ok is None or loai in (r.get("chi_xem_lai_cho") or []):
        out.can_xem_lai.append(_xem_lai(r, f, ly_do or "chưa chắc hợp đồng thuộc phạm vi áp dụng của quy định"))
        return
    msg = r["thong_diep"].format(gia_tri=_fmt(so.gia_tri), nguong=_fmt(nguong), ghi_chu=ghi_chu).replace(" .", ".")
    out.phat_hien.append(_finding(r, f, {"hop_dong": so.nguyen_van, "quy_doi": so.quy_doi,
                                         "gia_tri": so.gia_tri, "nguong": nguong, "phep_so": r["phep_so"],
                                         "don_vi": r.get("don_vi")}, msg))


def _so_mac_dinh(out: KetQua, r: dict, f: dict) -> None:
    so = Pa.DOC_COC[r["doc"]](f.get("trich_dan") or "")
    if so is None:
        return                                         # không phải trường hợp của mặc định / không đọc được: để LLM
    md = float(r["mac_dinh"])
    if so.them is not None and so.them == md:
        out.da_kiem_tra.append({"rule_id": r["id"], "ket_qua": "dat", "mac_dinh": True, "gia_tri": so.them,
                                "nguong": md, **_vi_tri(f)})
        return
    thap = so.them is not None and so.them < md
    msg = r["thong_diep_thap" if thap else "thong_diep_cao"].format(
        gia_tri=_fmt(so.them) if so.them is not None else "", nguyen_van=so.nguyen_van)
    out.bat_loi.append({"tang": "bat_loi", "danh_gia": "bat_loi", "muc_do": r.get("muc_do", "cao"), **_vi_tri(f),
                        "van_de": msg, "ben": r["ben_thiet_neu_thap" if thap else "ben_thiet_neu_cao"],
                        "so_lieu": {"hop_dong": so.nguyen_van, "gia_tri": so.them, "mac_dinh": md},
                        "can_cu": [_can_cu(r)], "nguon": "rule", "rule_id": r["id"]})


def _vi_tri(f: dict) -> dict:
    return {k: f.get(k) for k in ("dieu_khoan", "trich_dan", "start", "end")}


def _can_cu(r: dict) -> dict:
    c = r["can_cu"]
    return {k: c.get(k) for k in ("so_hieu", "ten_van_ban", "dieu", "khoan", "mapc", "ten", "trich")}


def _finding(r: dict, f: dict, so_lieu: Optional[dict], msg: str) -> dict:
    return {"tang": "luat", "danh_gia": "trai_luat", "muc_do": r.get("muc_do", "cao"), **_vi_tri(f),
            "van_de": msg, "so_lieu": so_lieu, "can_cu": [_can_cu(r)], "nguon": "rule", "rule_id": r["id"]}


def _xem_lai(r: dict, f: dict, ly_do: str) -> dict:
    return {"tang": "luat", "danh_gia": "can_xem_lai", **_vi_tri(f), "ly_do": ly_do, "can_cu": [_can_cu(r)],
            "nguon": "rule", "rule_id": r["id"]}
