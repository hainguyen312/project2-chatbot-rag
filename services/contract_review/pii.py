"""
Che dữ liệu cá nhân trước mọi lời gọi ra ngoài: LLM, embedding, Tavily (03-thiet-ke.md mục 5, bước 3).

Chỉ dùng quy tắc, không gọi mạng. `mask(text)` trả `Masked`:
- `text`: văn bản đã che, mỗi giá trị thay bằng nhãn `[LOAI_n]`; cùng giá trị → cùng nhãn trong một văn bản.
- `spans`: (o_start, o_end, m_start, m_end, nhan) theo thứ tự, để đổi offset hai chiều.
- `mapping`: nhãn → giá trị thật. **Không lưu DB, không ghi log**; chỉ dùng để thay ngược khi trả kết quả.

Che: họ tên người, tên tổ chức của các bên, CCCD/CMND/hộ chiếu, số điện thoại, email, số tài khoản, mã số thuế/mã số
doanh nghiệp, số đăng ký hộ kinh doanh, biển số xe, địa chỉ có số nhà (phần "số … đường/phố/ngõ…"; phường, quận, tỉnh
giữ lại), địa chỉ không có số nhà (phần "thôn/ấp/xóm/tổ dân phố/khu phố …"; xã, huyện, tỉnh giữ lại), căn hộ/phòng/toà nhà/chung cư sau
chữ "Địa chỉ". Nhãn có sẵn trong văn bản (trình duyệt đã thay) giữ nguyên, nhãn mới đánh số tiếp. Giữ nguyên: số tiền, %, ngày, thời hạn, số Điều — tầng luật cần những con số này.

Nhãn tên giữ loại chủ thể: CA_NHAN (sau "Ông/Bà/Anh/Chị", "Họ và tên"), HO_KINH_DOANH, DOANH_NGHIEP (Công ty,
Doanh nghiệp tư nhân), TO_CHUC (Hợp tác xã, …), BEN (tên đứng sau "BÊN A:" mà không rõ loại).
"""
from __future__ import annotations

import copy
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Iterable

# ── Nhãn ──────────────────────────────────────────────────────────────────────
LOAI_TEN = ("CA_NHAN", "HO_KINH_DOANH", "DOANH_NGHIEP", "TO_CHUC", "BEN")
LOAI_SO = ("CCCD", "CMND", "HO_CHIEU", "SDT", "EMAIL", "STK", "MST", "DKKD", "BIEN_SO", "DIA_CHI")
# Chỉ trình duyệt đặt (văn bản do ứng dụng soạn, biết chắc ô nào là gì); quy tắc ở đây không tự nhận ra các loại này.
LOAI_TRINH_DUYET = ("NAM_SINH", "NGAN_HANG", "NOI_KY")
LOAI = LOAI_TEN + LOAI_SO + LOAI_TRINH_DUYET
# Nhãn trong chữ do LLM viết lại: chấp nhận cả khi LLM bỏ ngoặc vuông.
_LABEL_RE = re.compile(r"\[?\b(" + "|".join(LOAI) + r")_(\d{1,3})\b\]?")
# Nhãn đã có sẵn trong văn bản gửi lên (trình duyệt thay trước): giữ nguyên, nhãn mới đánh số tiếp theo.
_NHAN_CO_SAN = re.compile(r"\[(" + "|".join(LOAI) + r")_(\d{1,3})\]")

# ── Số ────────────────────────────────────────────────────────────────────────
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Dãy số dài (≥ 9 chữ số), có thể tách bằng dấu cách/dấu chấm: CCCD, CMND, SĐT, STK, MST.
_LONG_NUM = re.compile(r"(?<![\w./,-])\+?\d(?:[ .]?\d){8,18}(?![\w/])")
_MONEY_GROUPS = re.compile(r"[1-9]\d{0,2}(?:\.\d{3})+")
_MONEY_AFTER = re.compile(r"\s*(?:đồng|đ\b|vnđ|vnd|usd|triệu|tỷ|%)", re.IGNORECASE)
_PASSPORT = re.compile(r"(?<![\w])[A-Z]\d{7,8}(?![\w])")
_BIEN_SO = re.compile(r"(?<![\w.-])\d{2}[A-ZĐ]{1,2}\d?[- ]?\d{3}(?:\.\d{2}|\d{1,2})(?![\w])")
_DKKD = re.compile(r"(?:đăng ký (?:hộ )?kinh doanh|ĐKKD|mã số hộ kinh doanh)[^\n\d]{0,12}?\b([0-9][0-9A-Z]{7,14})\b",
                   re.IGNORECASE)
# Từ khoá đứng trước số trong cùng dòng → loại; lấy từ khoá gần số nhất.
_SO_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("CCCD", r"cccd|căn cước"),
    ("CMND", r"cmnd|chứng minh"),
    ("HO_CHIEU", r"hộ chiếu|passport"),
    ("STK", r"tài khoản|stk"),
    ("MST", r"mã số thuế|mst|mã số doanh nghiệp|msdn|mã số đơn vị"),
    ("SDT", r"điện thoại|đt|sđt|di động|zalo|hotline|liên hệ"),
)
_KW_RE = re.compile("|".join(f"(?P<{k}>(?<!\\w)(?:{p})(?!\\w))" for k, p in _SO_KEYWORDS), re.IGNORECASE)

# ── Địa chỉ có số nhà ─────────────────────────────────────────────────────────
_STREET = r"(?:đường|phố|đại lộ|quốc lộ|tỉnh lộ|ngõ|ngách|hẻm|kiệt|tổ|khu phố|thôn|ấp|xóm)"
# "số 7 ngách 12/5 đường Mẫu Đơn": phần số nhà + ngõ/ngách bằng regex, tên đường là các từ viết hoa (hoặc số) liền sau.
_DIA_CHI = re.compile(
    r"(?<!\w)số\s+\d+[A-Za-z]?(?:/\d+[A-Za-z]?)*"
    r"(?:\s+(?:ngõ|ngách|hẻm|kiệt)\s+[\d/]+[A-Za-z]?)*"
    r"\s+" + _STREET + r"(?=\s)",
    re.IGNORECASE,
)

# ── Địa chỉ không có số nhà ───────────────────────────────────────────────────
# Chỉ che phần nhỏ nhất ("thôn Đoài"), và chỉ khi có dấu hiệu là địa chỉ: có đơn vị hành chính đứng sau dấu phẩy ("…, xã Yên
# Bình") hoặc có chữ dẫn trước nó trên cùng dòng ("địa chỉ", "thường trú"). Tên cơ quan ("Nhà văn hoá thôn Đoài") giữ nguyên.
_DON_VI = r"(?:tổ dân phố|khu phố|khu tập thể|tổ|thôn|xóm|ấp|khóm|buôn|bản|làng|phum|sóc|TDP|KP)"
_HANH_CHINH = r"(?:xã|phường|thị trấn|đặc khu|quận|huyện|thị xã|thành phố|tỉnh|TP\.?|P\.|Q\.|H\.|X\.)"
_SO_THON = r"(?:số\s+)?\d+[A-Za-z]?(?![\w/%.])"
_THON = re.compile(r"(?<![\w])" + _DON_VI + r"\s+(?=\S)", re.IGNORECASE)
_SO_THON_RE = re.compile(_SO_THON, re.IGNORECASE)
_SAU_THON = re.compile(r"\s*(?:,|-|–|\s)\s*(?:" + _DON_VI + r"\s+[^,;:\n]{1,30}\s*[,–-]\s*)*" + r"(?P<hc>" + _HANH_CHINH + r")\s+(?!hội\b)(?P<ten>\w)", re.IGNORECASE)
_DAN_DIA_CHI = re.compile(r"(?<![\w])(?:địa chỉ|nơi ở|chỗ ở|nơi cư trú|cư trú|thường trú|tạm trú|hộ khẩu|trú tại|ngụ tại|quê quán)(?![\w])[^;\n]*$",
                          re.IGNORECASE)
_NHAN_DIA_CHI = re.compile(r"(?<![\w])(?:địa chỉ|nơi ở|chỗ ở|nơi cư trú|thường trú|tạm trú|hộ khẩu)(?: (?:thường trú|tạm trú|cư trú|hiện tại|hiện nay|liên hệ|liên lạc|nhận thư))?\s*:\s*", re.IGNORECASE)
_CO_QUAN = re.compile(
    r"(?<![\w])(?:uỷ ban|ủy ban|ubnd|hđnd|hội đồng|toà án|tòa án|tand|viện kiểm sát|công an|chi cục|cục|phòng|văn phòng|ban|trạm|trường|"
    r"nhà văn hoá|nhà văn hóa|trung tâm|hội|đoàn|tổ hoà giải|tổ hòa giải|hợp tác xã|chợ|đình|chùa|nhà trẻ|chi bộ|mặt trận)(?![\w])"
    r"(?:(?!\s(?:tại|ở|trú)\s)[^,;:.()\n]){0,60}$", re.IGNORECASE)
# Sau "Địa chỉ:" mà mở đầu bằng số nhà nhưng thiếu chữ "đường": "12 Nguyễn Trãi", "số 5B ngõ 10 Láng"
_SO_NHA = re.compile(r"(?:số nhà|nhà số|số)?\s*\d+[A-Za-z]?(?:[/-]\d+[A-Za-z]?)*\s+(?=[^\W\d_])(?:(?! [-–] )[^,;:\n(]){2,50}", re.IGNORECASE)
# Căn hộ, phòng, toà nhà, chung cư ngay sau chữ "Địa chỉ": "căn hộ 1205 toà A chung cư Mẫu", "P. 301, nhà B2". Dừng trước phường/xã/quận…
# "Phòng Tài chính", "Toà án", "Nhà văn hoá", "P. 5" (phường 5) không phải số phòng.
_DAN_CAN_HO = re.compile(r"(?<![\w])(?:địa chỉ|nơi ở|chỗ ở|nơi cư trú|thường trú|tạm trú|hộ khẩu)(?: (?:thường trú|tạm trú|cư trú|hiện tại|hiện nay|liên hệ|liên lạc|nhận thư))?\s*"
                         r"(?::|(?=\s)(?:\s(?:là|tại|ở))?)\s*(?:(?:là|tại|ở|số)\s+)?", re.IGNORECASE)
_MA_PHONG = r"(?:số\s+)?(?:[A-Za-z]{0,3}[.-]?\d[\w.-]*|[A-Za-z]\b)"
_PHAN_CAN_HO = (r"(?:(?:căn hộ|căn|phòng|toà nhà|tòa nhà|toà|tòa|tháp|block|lô|tầng|lầu|nhà|số nhà|đơn nguyên|cầu thang)\s+" + _MA_PHONG +
                r"|P\.?\s?[A-Za-z]?\d{3,}[A-Za-z]?|CH\.?\s?[A-Za-z]?\d[\w.-]*"
                r"|(?:toà nhà|tòa nhà|chung cư|khu chung cư|nhà chung cư|cao ốc|khu tập thể|tập thể|ktx|ký túc xá|khu đô thị|kđt|kđtm)\s+"
                r"(?:(?!" + _HANH_CHINH + r"\s)[\w&'’.-]+(?:[ \t]+(?=\S)|(?=[,;\n]|$))){1,7})")
_CAN_HO = re.compile(_PHAN_CAN_HO + r"(?:\s*[,–-]?\s*" + _PHAN_CAN_HO + r")*(?:\s*,\s*" + _SO_NHA.pattern + r")?(?=\s*(?:[,;.\n(–-]|$|" + _HANH_CHINH + r"\s))", re.IGNORECASE)
# "tổ", "bản", "làng" còn nhiều nghĩa khác ("tổ chức", "02 bản"): chỉ nhận khi đứng đầu một phần của địa chỉ
_NHIEU_NGHIA = {"tổ", "bản", "làng", "sóc"}
_DAU_PHAN = re.compile(r"(?:^|[,:;(–-]|(?<![\w])(?:tại|ở|trú|chỉ))\s*$", re.IGNORECASE)
_TU_THUONG = re.compile(r"[^\W\d_]+(?:[ \t]+[^\W\d_]+){0,3}")

# ── Tên ───────────────────────────────────────────────────────────────────────
# Tên gõ chữ thường sau "Họ và tên:" ("lê văn cam"): lấy trọn phần tới dấu ngắt, chỉ khi là 2 đến 6 từ thuần chữ
_TT = r"[^\W\d_]+(?:['’ʼ‘`][^\W\d_]+)*"
_TEN_THUONG = re.compile(_TT + r"(?:[ \t]" + _TT + r"){1,5}(?=[ \t]*(?:[,;.(\n]|$))")
_KHONG_PHAI_TEN = re.compile(r"(?<![\w])(?:sinh|năm|ngày|số|ký|ghi|rõ|chức|địa|chỉ|bên|đại|diện|người)(?![\w])", re.IGNORECASE)
_TITLE = re.compile(r"(?<![\w])(Ông|Bà|Anh|Chị|ÔNG|BÀ|ông|bà|anh|chị)\s+(?=\S)")
_HO_TEN = re.compile(r"(?<![\w])(?:Họ và tên|Họ tên|HỌ VÀ TÊN|HỌ TÊN)\s*:\s*(?:(?:Ông|Bà|Anh|Chị)\s+)?", re.UNICODE)
_ORG_PREFIX = re.compile(
    r"(?<![\w])(?P<p>công ty|doanh nghiệp tư nhân|hộ kinh doanh|hợp tác xã|liên hiệp hợp tác xã|văn phòng luật sư)\s+",
    re.IGNORECASE)
_ORG_TYPE = {"công ty": "DOANH_NGHIEP", "doanh nghiệp tư nhân": "DOANH_NGHIEP", "hộ kinh doanh": "HO_KINH_DOANH"}
# Chữ thường được phép nằm giữa tên tổ chức ("Công ty TNHH một thành viên …", "Công ty cổ phần …").
_ORG_LOWER_OK = {"một", "thành", "viên", "trách", "nhiệm", "hữu", "hạn", "cổ", "phần", "và", "&", "-", "tư", "nhân",
                 "hai", "mtv"}
_BEN_HEAD = re.compile(r"^[ \t]*BÊN\b[^:\n]{0,80}:\s*", re.MULTILINE)
_NHAY = "'’ʼ‘`"                                       # "H'Hen Niê", "K’Brôi": dấu nháy nằm giữa hai chữ cái là một phần của tên
_TU = r"[^\W\d_]+(?:[" + _NHAY + r"-][^\W\d_]+)*"
_WORD = re.compile(_TU + r"|&|-")
_WORD_OR_NUM = re.compile(_TU + r"|\d+(?:/\d+)?")


def _is_cap(w: str) -> bool:
    return bool(w) and w[0].isupper()


@dataclass
class Masked:
    text: str
    spans: list[tuple[int, int, int, int, str]] = field(default_factory=list)
    mapping: dict[str, str] = field(default_factory=dict)
    co_san: tuple[str, ...] = ()               # nhãn trình duyệt đã đặt; máy chủ không biết giá trị thật

    # ── đổi offset ──
    def to_original(self, m: int) -> int:
        """Offset trên bản đã che → offset trên văn bản gốc (rơi vào giữa nhãn thì về đầu giá trị gốc)."""
        delta = 0
        for o_s, o_e, m_s, m_e, _ in self.spans:
            if m < m_s:
                break
            if m < m_e:
                return o_s
            delta = o_e - m_e
        return m + delta

    def to_original_end(self, m: int) -> int:
        """Như `to_original` cho offset kết thúc (rơi vào giữa nhãn thì về cuối giá trị gốc)."""
        delta = 0
        for o_s, o_e, m_s, m_e, _ in self.spans:
            if m <= m_s:
                break
            if m <= m_e:
                return o_e
            delta = o_e - m_e
        return m + delta

    def to_masked(self, o: int) -> int:
        """Offset trên văn bản gốc → offset trên bản đã che (rơi vào giữa giá trị thì về đầu nhãn)."""
        delta = 0
        for o_s, o_e, m_s, m_e, _ in self.spans:
            if o < o_s:
                break
            if o < o_e:
                return m_s
            delta = m_e - o_e
        return o + delta

    def unmask(self, text: str) -> str:
        return unmask(text, self.mapping)

    def summary(self) -> dict[str, int]:
        """Số nhãn theo loại — chỉ số đếm, an toàn để ghi log."""
        out: dict[str, int] = {}
        for lab in (*self.co_san, *self.mapping):
            k = lab.strip("[]").rsplit("_", 1)[0]
            out[k] = out.get(k, 0) + 1
        return out


# ── Phát hiện ─────────────────────────────────────────────────────────────────
@dataclass
class _Hit:
    start: int
    end: int
    kind: str
    value: str
    prio: int


def _norm_key(kind: str, value: str) -> str:
    v = unicodedata.normalize("NFC", value).strip()
    if kind in LOAI_TEN or kind == "DIA_CHI":
        return " ".join(re.sub(f"[{_NHAY}]", "'", v.casefold()).split())
    if kind in ("EMAIL",):
        return v.casefold()
    return re.sub(r"[\s.\-]", "", v).upper()


def _num_kind(text: str, start: int, digits: str, plus: bool) -> str:
    line_start = text.rfind("\n", 0, start) + 1
    before = text[max(line_start, start - 60):start]
    last = None
    for m in _KW_RE.finditer(before):
        last = m
    if last is not None:
        return last.lastgroup or "STK"
    n = len(digits)
    if plus or (n in (10, 11) and digits.startswith("0")):
        return "SDT"
    if n == 12:
        return "CCCD"
    if n == 9:
        return "CMND"
    return "STK"


def _numbers(text: str) -> list[_Hit]:
    hits: list[_Hit] = []
    for m in _EMAIL.finditer(text):
        hits.append(_Hit(m.start(), m.end(), "EMAIL", m.group(), 9))
    for m in _DKKD.finditer(text):
        hits.append(_Hit(m.start(1), m.end(1), "DKKD", m.group(1), 8))
    for m in _BIEN_SO.finditer(text):
        hits.append(_Hit(m.start(), m.end(), "BIEN_SO", m.group(), 7))
    for m in _LONG_NUM.finditer(text):
        raw = m.group()
        digits = re.sub(r"\D", "", raw)
        plus = raw.startswith("+")
        if not plus and _MONEY_GROUPS.fullmatch(raw):
            continue                                         # 2.700.000.000 — số tiền
        if not plus and not digits.startswith("0") and _MONEY_AFTER.match(text, m.end()):
            continue                                         # 480000000 đồng
        hits.append(_Hit(m.start(), m.end(), _num_kind(text, m.start(), digits, plus), raw, 6))
    for m in _PASSPORT.finditer(text):
        before = text[max(0, m.start() - 40):m.start()].casefold()
        if "hộ chiếu" in before or "passport" in before:
            hits.append(_Hit(m.start(), m.end(), "HO_CHIEU", m.group(), 6))
    for m in _DIA_CHI.finditer(text):
        span = _take_name(text, m.end(), max_words=6, min_words=1, digits=True)
        if span is not None:
            hits.append(_Hit(m.start(), span[1], "DIA_CHI", text[m.start():span[1]], 5))
    return hits + _dia_chi_khac(text)


def _dia_chi_khac(text: str) -> list[_Hit]:
    """Địa chỉ không có số nhà, và số nhà đứng ngay sau "Địa chỉ:" mà thiếu chữ "đường"."""
    hits: list[_Hit] = []
    for m in _NHAN_DIA_CHI.finditer(text):
        n = _SO_NHA.match(text, m.end())
        if n:
            v = n.group().rstrip(" .")
            hits.append(_Hit(n.start(), n.start() + len(v), "DIA_CHI", v, 4))
    for m in _DAN_CAN_HO.finditer(text):
        c = _CAN_HO.match(text, m.end())
        if c:
            v = c.group().rstrip(" .,-–")
            hits.append(_Hit(c.start(), c.start() + len(v), "DIA_CHI", v, 6))
    for m in _THON.finditer(text):
        dong = text.rfind("\n", 0, m.start()) + 1
        truoc = text[max(dong, m.start() - 200):m.start()]
        co_dan = _DAN_DIA_CHI.search(truoc) is not None
        dv = m.group().strip().casefold()
        if dv in _NHIEU_NGHIA and not _DAU_PHAN.search(truoc):
            continue
        so = _SO_THON_RE.match(text, m.end())
        span = (so.start(), so.end()) if so else _take_name(text, m.end(), max_words=5, min_words=1, digits=True)
        if span is not None and so is None:
            duoi = re.compile(r"\s\d+[A-Za-z]?(?![\w/%.])").match(text, span[1])          # "khu phố Tân Lập 2"
            span = (span[0], duoi.end()) if duoi else span
        if dv == "tổ" and so is None:
            continue                                         # tổ của địa chỉ luôn đánh số
        if span is None and _NHAN_DIA_CHI.search(truoc):     # người dùng gõ chữ thường: "địa chỉ: thôn đoài, xã yên bình"
            t = _TU_THUONG.match(text, m.end())
            if t and text[t.end():t.end() + 1] in ("", ",", ";", ".", "\n", " ") and _SAU_THON.match(text, t.end()):
                span = t.span()
        if span is None or _CO_QUAN.search(truoc):
            continue
        sau = _SAU_THON.match(text, span[1])
        if co_dan or (sau and (sau["ten"].isupper() or sau["ten"].isdigit())):
            hits.append(_Hit(m.start(), span[1], "DIA_CHI", text[m.start():span[1]], 4))
    return hits


def _take_name(text: str, pos: int, *, max_words: int = 5, org: bool = False, min_words: int = 2,
               digits: bool = False) -> tuple[int, int] | None:
    """
    Từ `pos` lấy các từ viết hoa liên tiếp, cách nhau đúng một dấu cách → (start, end), hoặc None nếu ít hơn
    `min_words` từ (tổ chức: ≥ 1 từ; chữ thường trong `_ORG_LOWER_OK` được nằm giữa). `digits`: nhận cả từ là số
    (tên đường "3 Tháng 2").
    """
    i, n = pos, len(text)
    words: list[tuple[int, int, str]] = []
    while i < n and len(words) < (12 if org else max_words):
        j = i
        while j < n and text[j] in " \t":
            j += 1
        if words and j - i != 1:
            break                                            # khoảng trắng dài: sang cột khác (dòng chữ ký)
        i = j
        m = (_WORD_OR_NUM if digits else _WORD).match(text, i)
        if not m:
            break
        w = m.group()
        if _is_cap(w) or (digits and w.isdigit()) or (org and words and w.casefold() in _ORG_LOWER_OK):
            words.append((m.start(), m.end(), w))
            i = m.end()
        else:
            break
    while words and not _is_cap(words[-1][2]):
        words.pop()                                          # tên tổ chức phải kết thúc bằng chữ viết hoa
    if len(words) < (1 if org else min_words):
        return None
    return words[0][0], words[-1][1]


def _ten_mot_tu(text: str, pos: int) -> tuple[int, int] | None:
    """Tên một từ chỉ nhận khi có dấu nháy ("K'Brôi"); tên thường phải từ hai từ."""
    span = _take_name(text, pos, min_words=1)
    return span if span and re.search(f"[{_NHAY}]", text[span[0]:span[1]]) else None


def _names(text: str) -> list[_Hit]:
    hits: list[_Hit] = []
    for m in _ORG_PREFIX.finditer(text):
        span = _take_name(text, m.end(), org=True)
        if span is None:
            continue
        kind = _ORG_TYPE.get(m.group("p").casefold(), "TO_CHUC")
        hits.append(_Hit(m.start(), span[1], kind, text[m.start():span[1]], 4))
    for m in _TITLE.finditer(text):
        span = _take_name(text, m.end()) or _ten_mot_tu(text, m.end())
        if span is not None:
            hits.append(_Hit(span[0], span[1], "CA_NHAN", text[span[0]:span[1]], 3))
    for m in _HO_TEN.finditer(text):
        t = _TEN_THUONG.match(text, m.end())
        span = t.span() if t and not _KHONG_PHAI_TEN.search(t.group()) else _take_name(text, m.end()) or _ten_mot_tu(text, m.end())
        if span is not None:
            hits.append(_Hit(span[0], span[1], "CA_NHAN", text[span[0]:span[1]], 3))
    for m in _BEN_HEAD.finditer(text):
        if _TITLE.match(text, m.end()) or _ORG_PREFIX.match(text, m.end()):
            continue
        span = _take_name(text, m.end())
        if span is not None:
            hits.append(_Hit(span[0], span[1], "BEN", text[span[0]:span[1]], 2))
    return hits


def _dedupe_names(hits: list[_Hit]) -> dict[str, tuple[str, str]]:
    """
    Tên → (loại, giá trị chuẩn). Ứng viên lấy theo "Ông/Bà + các từ viết hoa" nên có hai kiểu sai, sửa bằng ba luật:
    1. "Bà Ông Thị Sen" sinh thêm "Thị Sen" (từ "Ông" bị coi là danh xưng) → bỏ tên ngắn là đuôi của tên dài mà phần
       thừa chỉ là một danh xưng.
    2. Dòng chữ ký hai cột sau khi gộp khoảng trắng: "Ông Thị Sen Lục Minh Trí" → bỏ tên dài chứa trọn một tên khác
       khi phần còn lại cũng đủ hai từ (là tên người khác).
    3. Còn lại: tên ngắn là đuôi của tên dài ("Văn An" ⊂ "Nguyễn Văn An") → giữ tên dài.
    """
    rank = {k: i for i, k in enumerate(("DOANH_NGHIEP", "HO_KINH_DOANH", "TO_CHUC", "CA_NHAN", "BEN"))}
    cand: dict[str, tuple[str, str]] = {}
    for h in hits:
        key = _norm_key(h.kind, h.value)
        old = cand.get(key)
        if old is None or rank[h.kind] < rank[old[0]]:
            cand[key] = (h.kind, " ".join(h.value.split()))
    titles = {"ông", "bà", "anh", "chị"}
    keys = set(cand)
    keys = {s for s in keys
            if not any(l != s and l.endswith(" " + s) and l[: -len(s) - 1] in titles for l in keys)}
    keys = {l for l in keys
            if not any(s != l and f" {s} " in f" {l} " and len(l.split()) - len(s.split()) >= 2 for s in keys)}
    keys = {s for s in keys if not any(l != s and l.endswith(" " + s) for l in keys)}
    return {k: cand[k] for k in sorted(keys, key=len, reverse=True)}


def _name_occurrences(text: str, names: dict[str, tuple[str, str]]) -> list[_Hit]:
    """Mọi lần xuất hiện của tên đã biết (không phân biệt hoa thường), kể cả "bà Lan" cho tên cá nhân."""
    hits: list[_Hit] = []
    given_count: dict[str, int] = {}
    for kind, value in names.values():
        if kind == "CA_NHAN":
            g = value.split()[-1].casefold()
            given_count[g] = given_count.get(g, 0) + 1
    for key, (kind, value) in names.items():
        pat = re.sub(f"[{_NHAY}]", f"[{_NHAY}]", r"\s+".join(re.escape(w) for w in value.split()))
        for m in re.finditer(r"(?<![\w])" + pat + r"(?![\w])", text, re.IGNORECASE):
            hits.append(_Hit(m.start(), m.end(), kind, value, 10))
        given = value.split()[-1]
        if kind == "CA_NHAN" and given_count.get(given.casefold()) == 1:
            for m in re.finditer(r"(?<![\w])(?:ông|bà|anh|chị|cô|chú)\s+(" + re.escape(given) + r")(?![\w])",
                                 text, re.IGNORECASE):
                hits.append(_Hit(m.start(1), m.end(1), kind, value, 1))
    return hits


def _resolve(hits: list[_Hit]) -> list[_Hit]:
    """Bỏ chồng lấn: ưu tiên prio cao, rồi dài hơn, rồi đứng trước."""
    chosen: list[_Hit] = []
    for h in sorted(hits, key=lambda h: (-h.prio, -(h.end - h.start), h.start)):
        if all(h.end <= c.start or h.start >= c.end for c in chosen):
            chosen.append(h)
    return sorted(chosen, key=lambda h: h.start)


def mask(text: str, ten_them: Iterable[tuple[int, int]] = ()) -> Masked:
    """Che `text`; nhãn đánh số theo thứ tự xuất hiện trong từng loại. `ten_them`: chỗ có tên người mà nơi gọi biết thêm (soạn thảo từ file);
    luồng rà soát không truyền."""
    san = [(m.start(), m.end(), m.group(1), int(m.group(2))) for m in _NHAN_CO_SAN.finditer(text)]
    names = _dedupe_names(_names(text) + [_Hit(a, b, "CA_NHAN", text[a:b], 3) for a, b in ten_them])
    hits = _resolve([h for h in _numbers(text) + _name_occurrences(text, names) if not any(h.start < e and s < h.end for s, e, _, _ in san)])
    labels: dict[tuple[str, str], str] = {}
    counters: dict[str, int] = {}
    for _, _, kind, n in san:
        counters[kind] = max(counters.get(kind, 0), n)
    mapping: dict[str, str] = {}
    out: list[str] = []
    spans: list[tuple[int, int, int, int, str]] = []
    pos = mpos = 0
    for h in hits:
        key = (h.kind, _norm_key(h.kind, h.value))
        lab = labels.get(key)
        if lab is None:
            counters[h.kind] = counters.get(h.kind, 0) + 1
            lab = f"[{h.kind}_{counters[h.kind]}]"
            labels[key] = lab
            mapping[lab] = h.value if h.kind in LOAI_TEN else text[h.start:h.end]
        out.append(text[pos:h.start])
        mpos += h.start - pos
        out.append(lab)
        spans.append((h.start, h.end, mpos, mpos + len(lab), lab))
        mpos += len(lab)
        pos = h.end
    out.append(text[pos:])
    return Masked("".join(out), spans, mapping, tuple(dict.fromkeys(text[s:e] for s, e, _, _ in san)))


# ── Thay ngược ────────────────────────────────────────────────────────────────
def unmask(text: str, mapping: dict[str, str]) -> str:
    if not text or not mapping:
        return text

    def rep(m: re.Match) -> str:
        return mapping.get(f"[{m.group(1)}_{m.group(2)}]", m.group())
    return _LABEL_RE.sub(rep, text)


def unmask_obj(obj: Any, mapping: dict[str, str]) -> Any:
    """Bản sao của obj (dict/list/str lồng nhau) với mọi chuỗi đã thay nhãn bằng giá trị thật."""
    if isinstance(obj, str):
        return unmask(obj, mapping)
    if isinstance(obj, dict):
        return {k: unmask_obj(v, mapping) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return type(obj)(unmask_obj(v, mapping) for v in obj)
    return copy.copy(obj)


def leaked(text: str, values: Iterable[str]) -> list[str]:
    """Giá trị nào còn trong `text` (so không phân biệt hoa thường, bỏ khoảng trắng thừa) — dùng cho test."""
    t = " ".join(text.casefold().split())
    return [v for v in values if v and " ".join(v.casefold().split()) in t]
