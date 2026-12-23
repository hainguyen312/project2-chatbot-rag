"""
Khoản "trả nợ trước hạn vẫn phải trả đủ lãi cả kỳ hạn" trong hợp đồng vay (rule `kieu: cho_phep` trong dan_su.yaml).

BLDS 2015 Điều 470 khoản 2 cho phép đúng như vậy khi vay CÓ KỲ HẠN và CÓ LÃI, nên LLM báo "trái luật" ở khoản này là báo nhầm. Thuần code, không
thêm lời gọi LLM. Chỉ trả về câu khi chắc cả ba điều:
- văn bản ghi rõ một kỳ hạn, và không chỗ nào nói vay không kỳ hạn hay bên cho vay đòi lúc nào cũng được (khi đó là Điều 469, không phải 470);
- văn bản ghi mức lãi vay (không phải lãi chậm trả), bên cho vay là cá nhân (tổ chức tín dụng có quy định riêng);
- cùng khoản không có phí, tiền phạt hay bồi thường khi trả sớm.
Không chắc → [], phát hiện của LLM giữ nguyên.
"""
from __future__ import annotations

import re
from typing import Any, Optional

from services.contract_review.clauses import split_clauses

RULE_ID = "VAY_TRA_SOM_DU_LAI"
_I = re.IGNORECASE
_SO_KY = r"\d+(?:\s*\([^)\n]{1,30}\))?\s*(?:tháng|năm|tuần|ngày)(?!\w)"
_NGAY = r"\d{1,2}\s*[/.\-]\s*\d{1,2}\s*[/.\-]\s*\d{4}"
_KY_HAN = re.compile(rf"(?:thời hạn|kỳ hạn)\s+(?:cho\s+)?vay(?:\s+tiền)?[^.;]{{0,60}}?(?P<ky>{_SO_KY}|(?:đến|tới)\s+(?:hết\s+)?ngày\s+{_NGAY})"
                     rf"|một lần vào ngày\s+(?P<ngay>{_NGAY})|chia thành\s+(?P<so>\d+)\s+kỳ", _I)
_KHONG_KY_HAN = re.compile(r"không\s+(?:có\s+|xác định\s+|ghi\s+|quy định\s+|ấn định\s+)*(?:kỳ hạn|thời hạn)|vô thời hạn|"
                           r"(?:đòi|thu hồi|yêu cầu)[^.;\n]{0,80}bất (?:cứ|kỳ|kì) (?:lúc|khi|thời)|bất (?:cứ|kỳ|kì) (?:lúc|khi|thời)[^.;\n]{0,40}(?:đòi|yêu cầu)|"
                           r"(?:trả|hoàn trả|thanh toán)[^.;\n]{0,60}khi (?:bên cho vay|bên a|bên b|được)[^.;\n]{0,10}(?:yêu cầu|đòi)", _I)
_LAI_SUAT = re.compile(r"\d+(?:[.,]\d+)?\s*(?:%|phần trăm)\s*(?:/|một|mỗi|trên|theo|hằng|hàng)?\s*(?:năm|tháng|ngày)", _I)
_LAI_KHAC = re.compile(r"chậm|quá hạn|trễ|phạt|phí", _I)
_TRA_SOM = re.compile(r"(?:trả|tất toán|hoàn trả|thanh toán)[^.;\n]{0,40}(?:trước (?:thời |kỳ )?hạn|trước kỳ|sớm)", _I)
_DU_LAI = re.compile(r"(?:toàn bộ|đủ|đầy đủ|hết|cả|tổng)\s+(?:số\s+|tổng\s+)*(?:tiền\s+)?lãi[^.;\n]{0,30}?(?:thời hạn|kỳ hạn|cả kỳ|lịch trả|thời gian (?:vay|từ))", _I)
_KHONG_PHAI = re.compile(r"không (?:phải|cần|bị)[^.;\n]{0,40}lãi|(?:chỉ|chỉ phải)\s+(?:trả|tính|chịu)[^.;\n]{0,20}lãi", _I)
_THU_THEM = re.compile(r"(?<!\w)(?:phí|phạt|bồi thường|phụ thu|chi phí|đền|khoản tiền khác)(?!\w)", _I)

# Phát hiện của LLM: đang nói về việc trả sớm phải trả lãi, và cho rằng trái luật
_NOI_LAI_TRA_SOM = re.compile(r"(?<!\w)lãi(?!\w)|trước (?:thời |kỳ )?hạn|trả sớm", _I)
_NOI_TRAI_LUAT = re.compile(r"trái|vi phạm|vô hiệu|không (?:phù hợp|đúng|được phép|có hiệu lực|hợp pháp)|bất hợp pháp|"
                            r"trong khi (?:quy định|pháp luật|luật)", _I)
_CHUYEN_KHAC = re.compile(r"(?<!\w)(?:phí|phạt|bồi thường|phụ thu|vượt|trần|20\s*%|chậm|quá hạn|đòi|thu hồi|lãi kép|ngoài ra|đồng thời|bên cạnh đó)(?!\w)", _I)


def _cau(text: str, i: int, j: int) -> tuple[int, int]:
    """Câu chứa [i, j): từ sau dấu ngắt trước tới dấu ngắt sau; dấu chấm giữa hai chữ số không phải dấu ngắt."""
    ngat = [m.end() for m in re.finditer(r"\n|;|\.(?=\s|$)", text)]
    a = max([x for x in ngat if x <= i], default=0)
    b = min([x for x in ngat if x >= j], default=len(text))
    dau = re.match(r"\s*(?:\d+(?:\.\d+)*[.)]?\s+|[a-zđ][.)]\s+)?", text[a:b])
    return a + (dau.end() if dau else 0), b


def ky_han(text: str) -> Optional[tuple[int, int]]:
    """Chỗ ghi kỳ hạn vay; None khi không ghi, ghi hai kỳ hạn khác nhau, hoặc có chỗ nói vay không kỳ hạn."""
    if _KHONG_KY_HAN.search(text):
        return None
    ds = list(_KY_HAN.finditer(text))
    thang = {int(re.match(r"\d+", m["ky"])[0]) for m in ds if m["ky"] and re.search(r"tháng", m["ky"], _I)}
    return ds[0].span() if ds and len(thang) <= 1 else None


def lai_vay(text: str) -> Optional[tuple[int, int]]:
    for m in _LAI_SUAT.finditer(text):
        a, b = _cau(text, *m.span())
        if re.search(r"(?<!\w)lãi(?!\w)", text[a:b], _I) and not _LAI_KHAC.search(text[a:m.start()]):
            return m.span()
    return None


def tim(text: str, *, loai: str, cac_ben: list[dict], ngay_ky: Optional[str]) -> list[dict[str, Any]]:
    """→ [{rule_id, dieu_khoan, trich_dan, start, end, ben, can_cu, doc_tu}] cho từng câu chắc chắn thuộc Điều 470 khoản 2."""
    from services.contract_review.rules import engine as E

    r = next(x for x in E.load()[0] if x["id"] == RULE_ID)
    if not E.ap_cho(r, loai) or (ngay_ky and ngay_ky < r["hieu_luc_tu"]) or E._dieu_kien(r["dieu_kien"], cac_ben)[0] is not True:
        return []
    kh, lai = ky_han(text), lai_vay(text)
    if not kh or not lai:
        return []
    khoan = [c for d in split_clauses(text) for c in ([d] if not d.con else d.con)]
    ra = []
    for m in _DU_LAI.finditer(text):
        a, b = _cau(text, *m.span())
        cau = text[a:b]
        c = next((c for c in khoan if c.start <= a < c.end), None)
        if not _TRA_SOM.search(cau) or _KHONG_PHAI.search(cau) or _THU_THEM.search(text[c.start:c.end] if c else cau) or any(x["start"] == a for x in ra):
            continue
        ra.append({"rule_id": RULE_ID, "dieu_khoan": c.nhan if c else "", "trich_dan": cau.strip(), "start": a, "end": b, "ben": r["ben_thiet"],
                   "van_de": r["thong_diep"], "can_cu": [E._can_cu(r)], "doc_tu": [(a, b), kh, lai]})
    return ra


def bao_nham(f: dict[str, Any]) -> bool:
    """LLM cho rằng chính việc trả đủ lãi khi trả sớm là trái luật. Nói thêm chuyện khác (phí, phạt, trần lãi…) thì không."""
    vd = str(f.get("van_de") or "")
    chu = f"{vd} {f.get('giai_thich') or ''}"
    return (f.get("nguon") != "rule" and _NOI_LAI_TRA_SOM.search(vd) is not None and not _CHUYEN_KHAC.search(chu)
            and (f.get("danh_gia") == "vi_pham" or _NOI_TRAI_LUAT.search(chu) is not None))
