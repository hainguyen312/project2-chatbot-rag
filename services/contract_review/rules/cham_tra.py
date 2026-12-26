"""
Lãi khi chậm trả trong hợp đồng vay có lãi (hai rule `kieu: cho_phep` trong dan_su.yaml), BLDS 2015 Điều 466 khoản 5:
- điểm b: lãi trên nợ gốc quá hạn, không quá 150% lãi suất vay;
- điểm a: lãi trên tiền lãi chậm trả, theo mức khoản 2 Điều 468 (50% của mức trần, tức 10%/năm).
LLM hay báo hai chỗ này là trái luật hoặc vượt trần. Thuần code, không gọi LLM. Chỉ trả về câu khi chắc cả:
- bên cho vay là cá nhân; cả văn bản chỉ có một mức lãi vay và mức đó không quá trần khoản 1 Điều 468;
- không nhập lãi vào gốc, không thu lãi trước, không có phạt hay phí đi cùng việc chậm trả;
- mọi câu ghi phần trăm cho việc chậm trả đều nằm trong hai mức trên.
Không chắc → [], phát hiện của LLM giữ nguyên.

Hợp đồng khác (rule LAI_CHAM_TRA_TRAN): `theo_luat` nhận ra câu chỉ dẫn mức khoản 2 Điều 468 Bộ luật Dân sự, là mức Điều 357 khoản 2 áp dụng khi
không có thoả thuận, nên không có con số nào để đối chiếu.
"""
from __future__ import annotations

import re
from typing import Any, Optional

from services.contract_review.clauses import split_clauses
from services.contract_review.rules import parse as Pa
from services.contract_review.rules.tra_som import _cau

GOC, LAI = "VAY_LAI_QUA_HAN_DUNG_MUC", "VAY_LAI_TREN_LAI_DUNG_MUC"
_I = re.IGNORECASE
_KY = r"\s*(?:/|một|mỗi|trên|theo|hằng|hàng)?\s*(?:năm|tháng|ngày)(?!\w)"
_PT = re.compile(rf"\d+(?:[.,]\d+)?\s*(?:%|phần trăm)(?P<ky>{_KY})?", _I)
_CO_LAI = re.compile(r"(?<!\w)lãi(?!\w)", _I)
_CHAM = re.compile(r"(?<!\w)(?:chậm|quá hạn|trễ)(?!\w)", _I)
_GOC_QUA_HAN = re.compile(r"(?<!\w)gốc(?!\w)[^.;\n]{0,40}(?:quá hạn|chậm|chưa trả)|(?:quá hạn|chậm)[^.;\n]{0,60}(?<!\w)gốc(?!\w)", _I)
_TREN_LAI = re.compile(r"trên\s+(?:(?:số|khoản|phần)\s+)*(?:tiền\s+)?lãi(?!\s*suất)(?!\w)", _I)
_GOC_VA_LAI = re.compile(r"gốc\s*(?:và|,|cùng|lẫn|cộng)\s*(?:(?:số|khoản|phần)\s+)*(?:tiền\s+)?lãi(?!\s*suất)(?!\w)", _I)
_LAI_SUAT_VAY = re.compile(r"\s*(?:của\s+|theo\s+|mức\s+)*lãi suất\s+(?:cho\s+)?(?:vay|thoả thuận|thỏa thuận|trong hạn|theo hợp đồng|(?:nêu\s+|quy định\s+|ghi\s+)?(?:tại|ở)\s+(?:khoản\s+[\d.]+\s+)?Điều)", _I)
_K2_468 = re.compile(r"khoản\s+2,?\s+Điều\s+468(?!\d)", _I)
_CONG_THEM = re.compile(r"gấp|\d+\s*lần|(?:hai|ba|bốn)\s+lần|cộng\s+(?:thêm|với)|ngoài\s|đồng thời", _I)
_THU = r"(?<!\w)(?:phí|phạt|bồi thường|phụ thu|đền)(?!\w)"
_THU_THEM = re.compile(_THU, _I)
_CHAM_CO_THU = re.compile(rf"(?:chậm|quá hạn|trễ)[^.;\n]{{0,120}}{_THU}|{_THU}[^.;\n]{{0,120}}(?:chậm|quá hạn|trễ)", _I)
_KHONG_THU = re.compile(r"không\s+(?:(?:phải|bị|chịu|tính|thu|có|áp dụng|trả|thêm)\s+)+(?:(?:khoản|tiền|bất kỳ)\s+)*(?:phí|phạt|bồi thường|phụ thu)(?:\s*(?:,|và|hay|hoặc)\s*(?:tiền\s+|khoản\s+)?(?:phí|phạt|bồi thường|phụ thu))*", _I)
_NHAP_GOC = re.compile(r"(?:nhập|cộng|gộp|chuyển|tính)[^.;\n]{0,40}(?:vào|thành)\s+(?:(?:số|khoản|phần|tiền|nợ|dư)\s+)*gốc|lãi kép|lãi chồng lãi|lãi mẹ đẻ lãi con", _I)
_THU_TRUOC = re.compile(r"(?:trừ|cắt|thu|trả)\s+(?:trước\s+)?(?:tiền\s+)?lãi\s+(?:trước|ngay khi)|(?:trừ|cắt|thu)\s+trước", _I)
_LAI_TIEN = re.compile(r"(?<!\w)lãi(?!\w)[^.;\n]{0,80}?\d[\d.,]*\s*(?:đồng|đ(?!\w)|vnđ|vnd|triệu|nghìn|ngàn|k(?!\w))", _I)

# Câu chỉ dẫn mức của luật (`theo_luat`)
_THEO_LUAT = re.compile(r"(?:(?:khoản\s+2,?\s+)?Điều\s+357\s*(?:và|,)\s*)?khoản\s+2,?\s+Điều\s+468,?\s+(?:của\s+)?(?:Bộ luật Dân sự|BLDS)(?:\s+(?:năm\s+)?2015)?(?:,?\s*\(?(?:số\s+)?91/2015/QH13\)?)?", _I)
_THOI_GIAN = re.compile(r"(?:quá|trong|sau|từ|trên)\s+(?:vòng\s+)?\d+\s*(?:\([^)\d]*\)\s*)?(?:ngày|tháng)(?!\w)", _I)
_SO_CHU = r"(?:một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|mươi|trăm|nghìn|ngàn|triệu|rưỡi|nửa)"
_TIEN_THEM = re.compile(r"(?<!\w)(?:phí|phạt|phụ thu)(?!\w)", _I)
_MUC_CHU = re.compile(rf"%|phần trăm|phần nghìn|(?<!\w){_SO_CHU}\s+(?:lần|phân|đồng(?!\s+thời))(?!\w)", _I)
_KHAC_LUAT = re.compile(r"(?<!\w)(?:gấp|nhân|nửa|tối đa|tối thiểu|ít nhất|cao hơn|thấp hơn|vượt|ngân hàng|(?:thoả thuận|thỏa thuận|mức|cách tính)\s+khác|không\s+(?:áp dụng|theo|tính|trả|phải|thấp|quá))(?!\w)", _I)
_CHAM_TIEN = re.compile(r"(?<!\w)(?:lãi|quá hạn|(?:chậm|trễ)\s+(?:trả|thanh toán|nộp|đóng|chuyển)|(?:trả|thanh toán|nộp|đóng)\s+(?:\w+\s+){0,3}(?:chậm|trễ))(?!\w)", _I)
_TIEN = re.compile(r"\d\s*(?:đồng|đ(?!\w)|vnđ|vnd|triệu|nghìn|ngàn|k(?!\w))|\d+\s*lần", _I)

# Phát hiện của LLM
_NOI_TRAI_LUAT = re.compile(r"trái|vi phạm|vô hiệu|không (?:phù hợp|đúng|được phép|cho phép|có hiệu lực|hợp pháp|được tính)|bất hợp pháp|vượt|(?<!\w)trần(?!\w)|quá mức|cao hơn|"
                            r"(?:luật|pháp luật)[^.;\n]{0,20} (?:hạn chế|cấm)", _I)
_CHUYEN_KHAC = re.compile(r"(?<!\w)(?:phí|(?<!lãi )phạt|bồi thường|phụ thu|nhập|trước hạn|trước thời hạn|không rõ|chưa rõ|không (?:ghi|nêu|quy định)|ngoài ra|đồng thời|bên cạnh đó)(?!\w)", _I)
_THU_KHAC = re.compile(r"(?<!\w)(?:phí|(?<!lãi )phạt|bồi thường|phụ thu)(?!\w)", _I)


def _phu_dinh(text: str, m: re.Match) -> bool:
    return re.search(r"không\s+(?:\w+\s+){0,3}$", text[max(0, m.start() - 30):m.start()], _I) is not None


def _nam(chu: str) -> Optional[float]:
    so = Pa.phan_tram_nam(re.sub(r"phần trăm", "%", chu, flags=_I))
    return so.gia_tri if so else None


def lai_vay(text: str, tran: float) -> Optional[tuple[float, tuple[int, int]]]:
    """(lãi suất vay %/năm, vị trí) khi văn bản chỉ ghi đúng một mức, không quá trần, không có khoản lãi nào khác."""
    if _THU_TRUOC.search(text) or any(not _phu_dinh(text, m) for m in _NHAP_GOC.finditer(text)):
        return None
    for m in _LAI_TIEN.finditer(text):
        a, b = _cau(text, *m.span())
        if not re.search(r"còn nợ", text[a:b], _I):          # tiền lãi cũ đã chốt trong giấy xác nhận nợ không phải lãi suất vay
            return None
    muc: dict[float, tuple[int, int]] = {}
    for m in _PT.finditer(text):
        if not m["ky"]:
            continue
        a, b = _cau(text, *m.span())
        if _CHAM.search(text[a:m.start()]) or (_CHAM.search(text[a:b]) and _TREN_LAI.search(text[a:b])):
            continue                                         # mức chậm trả: `tim` xét riêng
        so = _nam(m.group())
        if so is None or not _CO_LAI.search(text[a:b]):      # "phí 1%/tháng": khoản thu khác tính theo thời gian
            return None
        muc.setdefault(so, m.span())
    if len(muc) != 1:
        return None
    so, cho = next(iter(muc.items()))
    return (so, cho) if so <= tran else None


def _loai_cau(cau: str, lai: float, muc_goc: float, muc_lai: float) -> Optional[str]:
    """Câu thuộc rule nào; None: không chắc là đúng một trong hai mức."""
    if not (_CO_LAI.search(cau) and _CHAM.search(cau)) or _CONG_THEM.search(cau) or _GOC_VA_LAI.search(cau):
        return None
    pt = list(_PT.finditer(cau))
    if _TREN_LAI.search(cau):
        if _K2_468.search(cau):
            return LAI if not pt else None
        so = _nam(pt[0].group()) if len(pt) == 1 and pt[0]["ky"] else None
        return LAI if so is not None and so <= muc_lai else None
    if not _GOC_QUA_HAN.search(cau) or len(pt) != 1:
        return None
    if pt[0]["ky"]:
        so = _nam(pt[0].group())
        return GOC if so is not None and so <= lai * muc_goc / 100 else None
    so = Pa.phan_tram(re.sub(r"phần trăm", "%", pt[0].group(), flags=_I))
    return GOC if so and so.gia_tri <= muc_goc and _LAI_SUAT_VAY.match(cau[pt[0].end():]) else None


def tim(text: str, *, loai: str, cac_ben: list[dict], ngay_ky: Optional[str]) -> list[dict[str, Any]]:
    """→ [{rule_id, bo: True, dieu_khoan, start, end, doc_tu}] cho từng câu chắc chắn đúng mức của Điều 466 khoản 5."""
    from services.contract_review.rules import engine as E

    rs = {r["id"]: r for r in E.load()[0]}
    r = rs[GOC]
    if not E.ap_cho(r, loai) or (ngay_ky and ngay_ky < r["hieu_luc_tu"]) or E._dieu_kien(r["dieu_kien"], cac_ben)[0] is not True:
        return []
    lv = lai_vay(text, float(rs["LAI_SUAT_VAY_TRAN"]["nguong"]))
    sach = _KHONG_THU.sub(lambda m: " " * len(m.group()), text)      # "không phải chịu phạt" không phải là có phạt
    if lv is None or _CHAM_CO_THU.search(sach):
        return []
    dieu, ra, da = split_clauses(text), [], set()
    khoan = [c for d in dieu for c in (d.con or [d])]
    for m in _CHAM.finditer(text):
        a, b = _cau(text, *m.span())
        cau = text[a:b]
        if a in da or not _CO_LAI.search(cau):
            continue
        da.add(a)
        ma = _loai_cau(cau, lv[0], float(rs[GOC]["muc_toi_da"]), float(rs[LAI]["muc_toi_da"]))
        if ma is None:
            if _PT.search(cau):                              # còn một mức chậm trả khác, không chắc trong giới hạn
                return []
            continue
        d = next((d for d in dieu if d.start <= a < d.end), None)
        if _THU_THEM.search(sach[d.start:d.end] if d else sach[a:b]):
            continue
        c = next((c for c in khoan if c.start <= a < c.end), None)
        ra.append({"rule_id": ma, "bo": True, "dieu_khoan": c.nhan if c else "", "start": a, "end": b, "ben": None, "doc_tu": [(a, b), lv[1]]})
    return ra


def phu(sp: Optional[tuple[int, int]], cho: list[dict[str, Any]]) -> bool:
    """Ít nhất nửa đoạn mà phát hiện trích nằm trong các câu đã chắc."""
    if sp is None or sp[1] <= sp[0]:
        return False
    return sum(max(0, min(sp[1], c["end"]) - max(sp[0], c["start"])) for c in cho) * 2 >= sp[1] - sp[0]


def bao_nham(f: dict[str, Any]) -> bool:
    """LLM nói chính mức lãi chậm trả này trái luật hoặc vượt trần. Nói thêm chuyện khác (phí, phạt, câu chữ không rõ…) thì không."""
    vd = str(f.get("van_de") or "")
    chu = f"{vd} {f.get('giai_thich') or ''}"
    return (f.get("nguon") != "rule" and _CO_LAI.search(vd) is not None and not _CHUYEN_KHAC.search(vd) and not _THU_KHAC.search(chu)
            and (f.get("danh_gia") == "vi_pham" or _NOI_TRAI_LUAT.search(chu) is not None))



def theo_luat(text: str, start: int, end: int) -> bool:
    """
    Câu chứa [start, end) tính lãi chậm trả theo khoản 2 Điều 468 Bộ luật Dân sự và không có mức nào khác. False (vẫn cần đối chiếu) khi:
    - trong câu còn con số, mức viết bằng chữ, phí, phạt, hoặc chữ làm đổi mức của luật ("gấp", "cao hơn", "không áp dụng"…);
    - cùng khoản, sau dấu chấm hay chấm phẩy, có thêm phần trăm hoặc phí, phạt;
    - chỗ khác trong văn bản ghi phần trăm hay số tiền cho việc trả chậm.
    """
    a, b = _cau(text, start, end)
    cau = text[a:b]
    if len(_THEO_LUAT.findall(cau)) != 1 or not _CO_LAI.search(cau) or not _CHAM.search(cau):
        return False
    sach = lambda x: _KHONG_THU.sub(" ", x)                  # noqa: E731  "không phải chịu phạt" không phải là có phạt
    con = _THOI_GIAN.sub(" ", _THEO_LUAT.sub(" ", sach(cau)))
    if re.search(r"\d", con) or any(m.search(con) for m in (_MUC_CHU, _TIEN_THEM, _KHAC_LUAT, _NHAP_GOC)):
        return False
    dau = text.rfind("\n", 0, a) + 1
    cuoi = text.find("\n", b)
    quanh = sach(text[dau:a] + " " + text[b:cuoi if cuoi >= 0 else len(text)])
    if _MUC_CHU.search(quanh) or _TIEN_THEM.search(quanh):
        return False
    for khac in re.split(r"\n|;|\.(?=\s|$)", text[:a] + "\n" + text[b:]):
        if _CHAM_TIEN.search(khac) and (_MUC_CHU.search(khac) or _TIEN.search(khac)):
            return False
    return True
