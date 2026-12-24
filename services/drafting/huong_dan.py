"""Hướng dẫn cho loại chưa có mẫu (08-loai-chua-co-mau.md), cờ DRAFTING_HUONG_DAN, chỉ cho người trong DRAFTING_USERS.

Mọi câu viết sẵn trong huong_dan.yaml. Không gọi mô hình. Mục chưa được chủ dự án duyệt chỉ hiện ở máy phát triển (DRAFTING_ALLOW_NHAP).
Không mục nào hợp, hoặc mục hợp đang ẩn: trả None, nơi gọi hiện câu cũ.

Bản gộp để đọc duyệt: python scripts/ghi_cau_chu_huong_dan.py → docs/specs/drafting-v1/09-cau-chu-huong-dan.md
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional

from services.contract_review import contract_types, flags as co_ra_soat

from . import flags, intent
from .chuan import Cau, Mau, chuan
from .types import LOAI, NGOAI, KhaiBaoLoi, _mau, _muc, _yaml

_VN = timezone(timedelta(hours=7))
TOI_DA_CHU = 510                       # một màn hình điện thoại 360 px; đo thật bằng Chrome, xem 08 mục 11
_KHOA = {"ma", "nhom", "cho", "mac_dinh", "khi", "tru", "nhan", "to_khai", "ten", "phien_ban", "ai_doi_chieu", "chu_du_an_duyet", "nguoi_duyet", "het_han",
         "mo_dau", "buoc", "noi_dung", "mang", "luu_y", "can_cu", "khong_can_cu", "ra_soat", "moi"}
MOI = "Đã có bản sẵn?"
NUT_RA_SOAT = "Tôi có bản sẵn, rà soát giúp"      # chữ trên nút ở trình duyệt (SoanMenu.tsx), test giữ hai nơi giống nhau


@dataclass(frozen=True)
class Muc:
    ma: str
    muc: str                           # nhap | thu_nghiem | da_duyet, như mẫu văn bản
    cho: Optional[str]
    khi: tuple[Mau, ...]
    tru: tuple[Mau, ...]
    nhan: tuple[Mau, ...]
    het_han: Optional[date]
    khai_bao: dict = field(repr=False, compare=False)

    def hop(self, c: Cau) -> bool:
        return (not self.khi or any(x.co_trong(c) for x in self.khi)) and not any(x.co_trong(c) for x in self.tru)


def doc_muc(d: dict[str, Any], nguon: dict[str, Any]) -> Muc:
    ma = str(d.get("ma") or "?")

    def can(dk: Any, msg: str) -> None:
        if not dk:
            raise KhaiBaoLoi(f"huong_dan {ma}: {msg}")

    can(set(d) <= _KHOA, f"khoá lạ {sorted(set(d) - _KHOA)}")
    can(d.get("ten") and d.get("mo_dau") and d.get("nhom") in ("A", "B", "C"), "thiếu ten, mo_dau hoặc nhom")
    can(bool(d.get("cho")) != bool(d.get("nhan")), "phải có đúng một trong cho, nhan")
    can(not d.get("cho") or d["cho"] in {*LOAI, *NGOAI}, "cho: loại lạ")
    can(bool(d.get("can_cu")) != bool(d.get("khong_can_cu")), "phải có can_cu, hoặc nói rõ khong_can_cu vì sao")
    for x in d.get("can_cu") or []:
        can(set(x) - {"phu"} == {"nguon", "dieu", "trich"} and x["nguon"] in nguon and x["trich"], "can_cu phải có nguon, dieu, trich")
    can(not d.get("ra_soat") or contract_types.ho_tro(d["ra_soat"]), "ra_soat: bộ rà soát chưa hỗ trợ loại này")
    can(not d.get("moi") or d.get("ra_soat"), "có moi mà thiếu ra_soat")
    dung = {x["nguon"] for x in d.get("can_cu") or []}
    can(not dung & {"dat_dai", "nha_o"} or d.get("het_han"), "dẫn Luật Đất đai 2024, Luật Nhà ở 2023 thì phải có het_han")
    can(isinstance((d.get("ai_doi_chieu") or {}).get("ngay"), date), "thiếu ngày AI đối chiếu")
    muc = _muc(d)
    can(not d.get("nguoi_duyet") or muc == "da_duyet", "có nguoi_duyet mà thiếu chu_du_an_duyet")
    can(len(van_ban(d, nguon)) <= TOI_DA_CHU, f"dài quá {TOI_DA_CHU} chữ cái")
    return Muc(ma, muc, d.get("cho"), _mau(d.get("khi")), _mau(d.get("tru")), _mau(d.get("nhan")), d.get("het_han"), d)


def _ngay(d: date) -> str:
    return f"{d:%d/%m/%Y}"


def van_ban(d: dict[str, Any], nguon: dict[str, Any]) -> str:
    """Đúng những chữ hiện cho người dùng, dạng markdown."""
    xs = [d["mo_dau"]]
    if d.get("buoc"):
        xs.append("\n".join(f"{i}. {x}" for i, x in enumerate(d["buoc"], 1)))
    if d.get("noi_dung"):
        xs.append("\n".join(f"- {x}" for x in d["noi_dung"]))
    if d.get("mang"):
        xs.append(f"**Nên mang:** {d['mang']}")
    xs += d.get("luu_y") or []
    dieu: dict[str, list[int]] = {}
    for x in d.get("can_cu") or []:
        if not x.get("phu"):
            dieu.setdefault(x["nguon"], []).append(x["dieu"])
    if dieu:
        xs.append("*Căn cứ: " + "; ".join(f"Điều {', '.join(map(str, sorted(set(v))))} {nguon[k]['ten']}" for k, v in dieu.items())
                  + f". Kiểm ngày {_ngay(d['ai_doi_chieu']['ngay'])}.*")
    return "\n\n".join(xs)


def _nap() -> tuple[dict[str, Any], dict[str, Muc]]:
    goc = _yaml("huong_dan.yaml")
    muc = {d["ma"]: doc_muc(d, goc["nguon"]) for d in goc["muc"]}
    if len(muc) != len(goc["muc"]):
        raise KhaiBaoLoi("huong_dan: trùng ma")
    for x in {m.cho for m in muc.values() if m.cho}:
        if sum(1 for m in muc.values() if m.cho == x and m.khai_bao.get("mac_dinh")) > 1:
            raise KhaiBaoLoi(f"huong_dan: hai mục mặc định cho {x}")
    return goc["nguon"], muc


NGUON, MUC = _nap()


def hom_nay() -> date:
    return datetime.now(_VN).date()


def hien(m: Muc) -> bool:
    """Mục được phép hiện lúc này."""
    duoc = m.muc != "nhap" or flags._on(flags.ALLOW_NHAP)
    return flags.huong_dan() and duoc and (m.het_han is None or hom_nay() <= m.het_han)


def _ma_neu_hien(m: Optional[Muc]) -> Optional[str]:
    return m.ma if m and hien(m) else None


def _xin_to_khai(c: Cau) -> bool:
    """"soạn tờ khai … giúp tôi": lời nhờ thật, không phải hỏi thủ tục hay kể chuyện."""
    d = intent._doc(c)
    if d.hoi or d.gian or intent._LAN_TRUOC.co_trong(c) or intent._HU.co_trong(c):
        return False
    return any(_TO_KHAI.co_trong(v) or (_LAM_TO_KHAI.co_trong(v) and intent._GIUP.co_trong(c)) for v in d.ve)


_TO_KHAI = Mau(rf"^ *(?:(?:tôi|mình|em|anh|chị) (?:muốn|cần|nhờ) )?(?:(?:nhờ|giúp|hộ|bạn|hãy|làm ơn) )*(?:soạn|viết)(?: \w+){{0,3}} tờ khai")
_LAM_TO_KHAI = Mau(r"(?:làm|điền|lập|soạn|viết)(?: \w+){0,3} tờ khai")


def truoc_llm(cau: str, the: Optional["intent.The"], chat_co_hop_dong: bool) -> Optional["intent.KetQua"]:
    """Riêng tầng code đã đủ để ra một mục hướng dẫn thì dùng luôn, khỏi gọi tầng 2."""
    if not flags.huong_dan():
        return None
    kq = gan(intent.xet(cau, the, chat_co_hop_dong=chat_co_hop_dong), cau)
    return kq if kq.huong_dan else None


def gan(kq: "intent.KetQua", cau: str) -> "intent.KetQua":
    """Gắn mục hướng dẫn hợp với câu. Chỉ đụng tới lượt vốn đã ra câu "chưa soạn được" hoặc câu hỏi chung không có lựa chọn nào."""
    if not flags.huong_dan():
        return kq
    c = chuan(cau)
    if kq.nhanh == "ngoai_pham_vi" or (kq.nhanh == "ro" and kq.loai not in flags.loai_bat()):
        ma = _ma_neu_hien(next((m for m in MUC.values() if m.cho == kq.loai and m.hop(c)), None))
        return replace(kq, huong_dan=ma) if ma else kq
    tu_nhan = None
    if kq.nhanh == "lam_ro" and not kq.lua_chon:
        tu_nhan = next((m for m in MUC.values() if any(x.co_trong(c) for x in m.nhan) and m.hop(c)), None)
    elif kq.nhanh == "khong" and _TO.co_trong(c) and _xin_to_khai(c):
        tu_nhan = next((m for m in MUC.values() if m.khai_bao.get("to_khai")), None)
    ma = _ma_neu_hien(tu_nhan)
    return intent.KetQua("ngoai_pham_vi", huong_dan=ma, goi_llm=kq.goi_llm) if ma else kq


_TO = Mau("tờ khai")


def loi(ma: Optional[str]) -> Optional[str]:
    return van_ban(MUC[ma].khai_bao, NGUON) if ma in MUC else None


def the(ma: Optional[str]) -> dict[str, str]:
    """Phần thêm vào sự kiện. Lời mời rà soát chỉ có khi bộ rà soát đang chạy và nhận loại này."""
    if ma not in MUC:
        return {}
    d = MUC[ma].khai_bao
    moi = d.get("ra_soat") and co_ra_soat.on(co_ra_soat.V2)
    return {"loi": van_ban(d, NGUON), **({"moi_ra_soat": d.get("moi") or MOI} if moi else {})}


def cua_loai(loai: Optional[str]) -> dict[str, str]:
    """Câu cho một lựa chọn bấm được: không có câu của người dùng để xét, nên chỉ dùng mục mặc định của loại."""
    m = next((m for m in MUC.values() if m.cho == loai and m.khai_bao.get("mac_dinh")), None)
    return the(_ma_neu_hien(m))


def ban_gop() -> str:
    """docs/specs/drafting-v1/09-cau-chu-huong-dan.md: mọi câu sẽ hiện ra, kèm trích luật."""
    ra = ["# 09. Câu chữ hướng dẫn cho loại chưa có mẫu, bản để duyệt", "",
          "**File này sinh từ `services/drafting/huong_dan.yaml`, không sửa tay.** Khung có vạch bên trái là đúng những chữ người dùng thấy.", "",
          "Duyệt mục nào thì tự điền `chu_du_an_duyet` của mục đó trong file YAML, vd `{ten: Nguyễn Văn A, ngay: 2026-12-25}`. Chưa điền thì mục không hiện ở production và",
          "người dùng thấy câu cũ. AI đã đối chiếu với nguồn ghi bên dưới; AI không phải người có chuyên môn luật.", "",
          "## Danh sách", "", "| Mục | Nhóm | Tự ẩn sau ngày |", "|---|---|---|"]
    ra += [f"| {m.khai_bao['ten']} (`{m.ma}`) | {m.khai_bao['nhom']} | {_ngay(m.het_han) if m.het_han else 'không'} |" for m in MUC.values()]
    for m in MUC.values():
        d = m.khai_bao
        ra += ["", f"## {d['ten']} (`{m.ma}`, phiên bản {d['phien_ban']})", "", *(f"> {x}".rstrip() for x in van_ban(d, NGUON).split("\n")), ""]
        if d.get("ra_soat"):
            ra += [f"Dưới câu trên có dòng \"{d.get('moi') or MOI}\" và nút **[{NUT_RA_SOAT}]**. Tắt phần rà soát thì không có dòng và nút này.", ""]
        if d.get("khong_can_cu"):
            ra.append(f"Không dẫn luật: {d['khong_can_cu']}")
            continue
        ra += ["**Trích luật** (chỗ […] là phần đã lược):", ""]
        ra += [f"- Điều {x['dieu']} {NGUON[x['nguon']]['ten']}: \"{x['trich']}\"" for x in d["can_cu"]]
    ra += ["", "## Nguồn đã mở", "", "| Văn bản | Bản đã đọc | Ngày mở | Ghi chú |", "|---|---|---|---|"]
    ra += [f"| {n['ten']} ({n['so_hieu']}) | [{n['ban']}]({n['link']}) | {_ngay(n['ngay_mo'])} | {n.get('ghi_chu', '')} |" for n in NGUON.values()]
    return "\n".join(ra) + "\n"

