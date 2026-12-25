"""
Quy định mặc định: điều luật có "trừ trường hợp có thoả thuận khác". Hợp đồng ghi khác đi thì không trái luật, chỉ có thể bất lợi cho một bên.

LLM đối chiếu hay bỏ qua vế đó và kết luận "trái luật". Chốt này áp cho mọi điều luật, đọc thẳng từ nguyên văn điều luật được dẫn. Chỉ hạ
"trái luật" xuống "bất lợi" khi chắc chắn; các trường hợp sau giữ nguyên:
- còn một căn cứ không phải quy định mặc định, hoặc căn cứ không có đoạn trích khớp nguyên văn;
- thoả thuận khác bị luật giới hạn ("nhưng không được…", "có lợi hơn cho…");
- nhận định nói tới mức trần hay điều cấm: có thể đang dựa vào một quy định bắt buộc mà không dẫn ra.
"""
from __future__ import annotations

import re
from typing import Any, Optional

_THOA_THUAN = r"th(?:oả|ỏa)\s+thuận"
_NGOAI_LE = re.compile(rf"trừ\s+(?:những\s+|các\s+)?(?:trường\s+hợp|khi)\s+[^.;]{{0,60}}?{_THOA_THUAN}\s+khác"
                       rf"|(?:nếu|khi|trường\s+hợp)\s+[^.;,]{{0,40}}?không\s+có\s+{_THOA_THUAN}\s+khác", re.IGNORECASE)
_GIOI_HAN = re.compile(r"(?<!\w)(?:nhưng|có lợi|không được|không quá|không trái|không sớm hơn|không thấp hơn|tối đa|tối thiểu|ít nhất|phù hợp với)(?!\w)", re.IGNORECASE)
_TRAN_CAM = re.compile(r"(?<!\w)(?:vượt|mức trần|trần lãi|tối đa|cấm|trái đạo đức|không được thoả thuận|không được thỏa thuận)(?!\w)", re.IGNORECASE)
_NOI_TRAI = re.compile(r"(?<!\w)(?:trái|vi phạm|vô hiệu|không (?:đúng|phù hợp|hợp pháp|hợp lệ)|sai (?:luật|quy định))(?!\w)", re.IGNORECASE)
_TACH = re.compile(r"\n+|(?<=[.;:])\s+(?=[a-zđ]\)\s)|(?<=\.)\s+")     # dòng, điểm a) b), câu. Dấu ";" giữa câu không tách: ngoại lệ cuối câu phủ cả câu
_DIEU = re.compile(r"Điều\s+(\d+[a-zđ]?)", re.IGNORECASE)
MAX_CAU = 700


def la_mac_dinh(cau: str) -> bool:
    """Câu luật cho các bên thoả thuận khác, không kèm giới hạn nào cho thoả thuận đó."""
    ds = list(_NGOAI_LE.finditer(cau or ""))
    return bool(ds) and not any(_GIOI_HAN.search(re.split(r"[.;]", cau[m.end():], maxsplit=1)[0]) for m in ds)


def cau_mac_dinh(trich: str, noidung: str) -> Optional[str]:
    """Câu luật nguyên văn chứa đoạn trích, nếu mọi câu mà đoạn trích chạm tới đều là quy định mặc định; không thì None."""
    from difflib import SequenceMatcher

    from services.doc_review import _norm_cmp

    vt, chuoi = [], ""
    for c in (" ".join(x.split()) for x in _TACH.split(noidung or "")):
        n = _norm_cmp(c)
        if n:
            vt.append((len(chuoi), len(chuoi) + len(n), c))
            chuoi += n + " "
    cham: list[str] = []
    doan = [x for x in (y.strip(" .,;:") for y in re.split(r"…|\.\.\.", _norm_cmp(trich))) if len(x) >= 15]
    for d in doan:
        a = chuoi.find(d)
        if a < 0:
            m = SequenceMatcher(None, d, chuoi, autojunk=False).find_longest_match(0, len(d), 0, len(chuoi))
            if m.size < 0.85 * len(d):
                return None
            a, d = m.b, d[m.a:m.a + m.size]
        cham += [c for x, y, c in vt if x < a + len(d) and a < y and sum(k.isalpha() for k in c) >= 4 and c not in cham]
    return " ".join(cham) if cham and all(la_mac_dinh(c) for c in cham) else None


def xet(cited: list[tuple[dict[str, Any], str]], van_de: str, giai_thich: str) -> Optional[list[tuple[dict[str, Any], str]]]:
    """Danh sách căn cứ (điều luật, đoạn trích) với đoạn trích mở rộng ra cả câu, khi "trái luật" chỉ dựa vào quy định mặc định; không thì None."""
    if _TRAN_CAM.search(f"{van_de} {giai_thich}"):
        return None
    ra, so = [], set()
    for h, trich in cited:
        cau = cau_mac_dinh(trich, h.get("noidung") or "") if trich else None
        if cau and h.get("source") != "web":
            so |= {m.group(1).lower() for m in _DIEU.finditer(h.get("vbqppl") or "")}
        ra.append((h, (cau if len(cau) <= MAX_CAU else trich) if cau else trich, bool(cau)))
    if not so:                                   # phải có ít nhất một điều Pháp Điển là quy định mặc định
        return None
    for h, trich, md in ra:
        if md:
            continue
        # Trang web chỉ nhắc lại đúng điều luật mặc định đó thì không thêm căn cứ nào mới
        nhac = {m.group(1).lower() for m in _DIEU.finditer(f"{trich} {h.get('ten') or ''}")}
        if h.get("source") != "web" or not nhac or not nhac <= so:
            return None
    return [(h, t) for h, t, _ in ra]


def ap(cited: list[tuple[dict[str, Any], str]], van_de: str, giai_thich: str, khuyen_nghi: str, ben: Optional[str]) -> Optional[dict[str, Any]]:
    """Phần thay cho phát hiện "trái luật" chỉ dựa vào quy định mặc định → "bất lợi", không còn lời nói trái luật; không phải trường hợp đó → None."""
    moi = xet(cited, van_de, giai_thich)
    if moi is None:
        return None
    k = next(i for i, (h, t) in enumerate(moi, start=1) if h.get("source") != "web" and t)
    ai = "bạn" if ben == "nguoi_dung" else "một bên"
    return {"cited": moi, "danh_gia": "rui_ro",
            "van_de": f"Điều khoản này khác với quy định áp dụng khi hai bên không thoả thuận khác, có thể bất lợi cho {ai}." if _NOI_TRAI.search(van_de) else van_de,
            "giai_thich": f"Khi hai bên không thoả thuận khác thì luật quy định: \"{moi[k - 1][1]}\" [{k}] Luật cho phép thoả thuận khác, nên điều khoản này "
                          f"không trái luật, nhưng có thể bất lợi cho {ai}.",
            "khuyen_nghi": "Nếu không muốn chịu phần bất lợi này, hãy thương lượng lại với bên kia trước khi ký." if _NOI_TRAI.search(khuyen_nghi) else khuyen_nghi}
