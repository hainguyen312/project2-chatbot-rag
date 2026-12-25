"""
Câu hỏi có nêu đích danh một văn bản (tên luật, tên viết tắt, số hiệu) mà kết quả Pháp Điển không thuộc văn bản đó không.

Điểm truy hồi không trả lời được việc này: "Luật AI" kéo về "Kê biên quyền sở hữu trí tuệ" với điểm cao vì trùng chữ. Ở đây so tên với ĐỀ MỤC của
từng kết quả và so số hiệu với `vbqppl`. Thuần code, không gọi mô hình. Trùng chữ một phần không tính: "trí tuệ nhân tạo" không thuộc "Sở hữu trí tuệ".
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Iterable, NamedTuple, Optional


# Tên gọi thường ngày của đề mục: "luật hôn nhân ly hôn chia tài sản", "luật thừa kế"
TEN_GOI = {"hon nhan": ("hon nhan gia dinh",), "ly hon": ("hon nhan gia dinh",), "thua ke": ("dan su",), "ho khau": ("cu tru",), "tam tru": ("cu tru",), "thuong tru": ("cu tru",),
           "giao thong": ("giao thong duong bo", "trat tu an toan giao thong duong bo"), "an toan giao thong": ("trat tu an toan giao thong duong bo",)}
_GIAO_THONG_KHAC = re.compile(r"giao thong (?:duong )?(?:thuy|sat|hang khong)")


class VanBan(NamedTuple):
    chu: tuple[str, ...]            # các chữ theo sau "luật" (đã bỏ dấu), để so với tên đề mục
    ten: tuple[str, ...]            # phần được coi là tên
    viet_tat: bool = False
    so: str = ""                    # "134"
    nam: str = ""                   # "2025"
    loai: str = ""                  # "luat" | "nghi dinh" | "thong tu"… khi nêu số hiệu


# Viết tắt tiếng Anh. Viết tắt tiếng Việt (BHXH, TNCN, HNGĐ…) thì so bằng chữ cái đầu của tên đề mục, không cần danh sách.
MO_RONG = {"ai": "tri tue nhan tao", "it": "cong nghe thong tin", "ip": "so huu tri tue"}

_CHU = re.compile(r"[^\W_]+(?:/[^\W_]+)*")
_NOI = {"va", "cac", "ve"}
# Các danh sách dưới so CÓ DẤU ("số" khác "sở hữu", "mà" khác "ma tuý"); câu gõ không dấu thì so bản bỏ dấu.
# "pháp luật", "kỷ luật", "sinh viên luật"…: chữ đứng trước cho biết "luật" không mở đầu một tên
_TRUOC = set("pháp kỷ kỉ quy định điều học viên ngành khoa trường nhân phòng ty văn môn".split())
# Chữ đứng ngay sau "luật" cho biết đây không phải tên. Người/vật trong câu "theo luật con tôi được…" cũng ở đây.
_KHONG_MO_DAU = set("sư gia pháp lệ định quy hiện mới nào này đó kia ấy cũ chơi bóng rừng liên tương riêng chung khác người con vợ chồng cha mẹ bố ông bà anh chị hai một nhà bên "
                    "tôi mình em bạn họ nó chúng ta ai gì".split())
_VAN_LA_TEN = {("người", "cao"), ("người", "khuyết"), ("nhà", "ở"), ("nhà", "giáo"), ("cư", "trú")}
_DUNG = set("là gì thì có được bị phải không chưa nào sao thế như này đó kia ấy hiện mới cũ năm số ở tại vn cho khi nếu hoặc hay của với để mà nhé ạ theo vừa sẽ đã đang cũng "
            "tôi mình em bạn ai đi quy điều khoản điểm ra giờ vậy nhỉ hả rồi nói bắt cấm mức".split())
# "luật ai cũng phải theo": chữ "ai" viết thường là đại từ, không phải AI
_AI_DAI_TU = set("cũng phải được là chịu làm ban đặt này đó có bị sẽ cho đúng sai biết hiểu".split())
_KHONG_VIET_TAT = set("vn tp hcm hn ubnd hdnd qh csgt eu tw nxb ok".split())
_CO_SO = re.compile(r"(?<!\w)(bo luat|luat|nghi dinh|thong tu lien tich|thong tu|nghi quyet|phap lenh|quyet dinh|nd|tt|nq|qd)\s*(?:so\s*)?(\d{1,4})(?:/(\d{4}))?(?:/[\w-]+)?(?!\w|[.,]\d|\s*(?:nam|thang|ngay|nguoi|trieu|%))")
_SO_TRAN = re.compile(r"(?<!\w)(\d{1,4})/(\d{4})/(?:qh|nd|tt|nq|ubtvqh|qd)[\w-]*")
_LOAI = {"nd": "nghi dinh", "tt": "thong tu", "nq": "nghi quyet", "qd": "quyet dinh", "bo luat": "luat", "thong tu lien tich": "thong tu"}
_THEO_CHU_DE = re.compile(r"(?<!\w)(?:nghi dinh|thong tu)\s+(?:quy dinh\s+)?ve\s+")


def bo_dau(s: str) -> str:
    """Bỏ dấu, giữ hoa thường."""
    s = unicodedata.normalize("NFD", s or "").replace("đ", "d").replace("Đ", "D")
    return " ".join("".join(c for c in s if not unicodedata.combining(c)).split())


_BO_DAU = {id(t): {bo_dau(x) for x in t} for t in (_TRUOC, _KHONG_MO_DAU, _DUNG, _AI_DAI_TU)}


def _chu(s: str) -> list[str]:
    return _CHU.findall(s)


def _trong(tap: set, chu: str, khong_dau: bool) -> bool:
    return chu in tap or (khong_dau and chu in _BO_DAU[id(tap)])


_VAN_LA_TEN_KD = {(bo_dau(a), bo_dau(b)) for a, b in _VAN_LA_TEN}


def _van_la_ten(a: str, b: str, khong_dau: bool) -> bool:
    """Hai chữ liền nhau là một phần của tên dù từng chữ nằm trong danh sách loại: "nhà ở", không dấu thì cả "cu tru" (cũ/cư)."""
    return (a, b) in _VAN_LA_TEN or (khong_dau and (a, b) in _VAN_LA_TEN_KD)


def _cat(goc: list[str], khong_dau: bool) -> tuple[str, ...]:
    """Phần tên: tới chữ đầu tiên không thể thuộc tên, tối đa 8 chữ."""
    ra: list[str] = []
    nho = [x.lower() for x in goc[:9]] + [""]
    for i, c in enumerate(nho[:-1][:8]):
        if c[0].isdigit() or (_trong(_DUNG, c, khong_dau) and not (i and _van_la_ten(nho[i - 1], c, khong_dau)) and not _van_la_ten(c, nho[i + 1], khong_dau)):
            break
        ra.append(bo_dau(c))
    return tuple(ra)


def _nam_sau(chu: list[str], tu: int) -> str:
    sau = [c for c in chu[tu:tu + 3] if c not in ("nam", "sua", "doi", "moi")]
    return sau[0] if sau and re.fullmatch(r"(?:19|20)\d\d", sau[0]) else ""


def _ten_luat(goc: list[str]) -> Iterable[VanBan]:
    chu, nho = [bo_dau(c).lower() for c in goc], [c.lower() for c in goc]
    kd, cau_hoa = all(c.isascii() for c in goc), len(goc) > 3 and all(x.isupper() for x in goc)
    for i, c in enumerate(chu):
        if re.fullmatch(r"BL[A-ZĐ]{2,5}", goc[i]):                      # BLDS, BLHS, BLTTDS… đứng một mình
            yield VanBan((c[2:],), (c[2:],), True, nam=_nam_sau(chu, i + 1))
            continue
        if c != "luat" or (i and _trong(_TRUOC, nho[i - 1], kd) and not goc[i][0].isupper()):
            continue
        j = i + 1
        while j < len(chu) and chu[j] in _NOI:
            j += 1
        if j >= len(chu):
            continue
        dau, sau = chu[j], nho[j + 1] if j + 1 < len(chu) else ""
        hoa = goc[j].isupper() and 2 <= len(goc[j]) <= 8 and goc[j].isalpha() and not cau_hoa
        if dau in _KHONG_VIET_TAT or chu[j:j + 2] in (["viet", "nam"], ["cong", "ty"]):
            continue
        if goc[j] == "AI" or (dau == "ai" and goc[j] in ("ai", "Ai", "A.I") and (not sau or not _trong(_AI_DAI_TU, sau, kd) or chu[j + 1:j + 3] == ["thi", "sao"])):
            yield VanBan(tuple(MO_RONG["ai"].split()), tuple(MO_RONG["ai"].split()), nam=_nam_sau(chu, j + 1))
            continue
        if hoa:
            mo = tuple(MO_RONG.get(dau, "").split())
            yield VanBan(mo or (dau,), mo or (dau,), not mo, nam=_nam_sau(chu, j + 1))
            continue
        if _trong(_KHONG_MO_DAU, nho[j], kd) and not _van_la_ten(nho[j], sau, kd) \
                and (not goc[j][0].isupper() or cau_hoa):
            continue
        ten = _cat(goc[j:], kd)
        if len(ten) >= 2 or (len(ten) == 1 and goc[j][0].isupper() and not cau_hoa):
            yield VanBan(tuple(chu[j:j + 16]), ten, nam=_nam_sau(chu, j + len(ten)))


def tim(cau: str) -> list[VanBan]:
    """Các văn bản được nêu đích danh trong câu."""
    cau = unicodedata.normalize("NFC", cau or "").replace("A.I.", "AI").replace("A.I", "AI")
    thuong = bo_dau(cau).lower()
    ra = [VanBan((), (), so=m[2].lstrip("0"), nam=m[3] or "", loai=_LOAI.get(m[1], m[1])) for m in _CO_SO.finditer(thuong)]
    ra += [VanBan((), (), so=m[1].lstrip("0"), nam=m[2]) for m in _SO_TRAN.finditer(thuong) if not any(v.so == m[1].lstrip("0") for v in ra)]
    ra += _ten_luat(_chu(cau))
    goc = _chu(cau)
    for m in _THEO_CHU_DE.finditer(" ".join(_chu(thuong))):
        sau = goc[len(" ".join(_chu(thuong))[:m.end()].split()):]
        ten = _cat(sau, all(c.isascii() for c in goc))
        if len(ten) >= 2:
            ra.append(VanBan(tuple(bo_dau(c).lower() for c in sau[:16]), ten))
    return list(dict.fromkeys(ra))


def _bo_noi(chu: Iterable[str]) -> list[str]:
    ds = [c for c in chu if c not in _NOI]
    return ds[1:] if ds[:2] == ["phong", "chong"] else ds                   # "luật chống tham nhũng" = "Phòng, chống tham nhũng"


def _mo_dau(a: list[str], b: list[str]) -> bool:
    return bool(a) and b[:len(a)] == a


_LOAI_DAU = (["bo", "luat"], ["luat"], ["phap", "lenh"], ["nghi", "quyet"], ["nghi", "dinh"], ["thong", "tu"], ["quyet", "dinh"])


def _bo_loai(dm: list[str]) -> list[str]:
    """Văn bản nạp thêm có đề mục "Luật Đất đai", Pháp Điển ghi "Đất đai": bỏ chữ chỉ loại ở đầu. Giữ nguyên đề mục "Luật sư"."""
    for loai in _LOAI_DAU:
        if dm[:len(loai)] == loai and len(dm) > len(loai) and dm != ["luat", "su"]:
            return dm[len(loai):]
    return dm


def _trai_tat(ten: list[str], muc: list[str]) -> list[str]:
    """Trải chữ viết tắt nằm giữa tên theo tên đề mục: "thuế TNCN" với "thuế thu nhập cá nhân" thành tên đủ."""
    ra: list[str] = []
    for c in ten:
        sau = muc[len(ra):len(ra) + len(c)]
        ra += sau if len(c) >= 3 and len(sau) == len(c) and "".join(x[0] for x in sau) == c else [c]
    return ra


def thuoc(v: VanBan, h: dict[str, Any]) -> bool:
    """Kết quả Pháp Điển `h` có thuộc văn bản hoặc đề mục được nêu không."""
    vb = bo_dau(str(h.get("vbqppl") or "")).lower().split(" boi ")[0]       # phần sau "bởi" là văn bản sửa đổi, không phải văn bản chứa điều này
    if v.so:
        return re.search(rf"{re.escape(v.loai)}[^/\d]*\s0*{v.so}/{v.nam or r'[0-9]{4}'}(?!\d)" if v.loai else rf"(?<!\d)0*{v.so}/{v.nam}(?!\d)", vb) is not None
    dm = _bo_loai(_chu(bo_dau(str(h.get("tendemuc") or "")).lower()))
    if not dm or (v.nam and f"/{v.nam}/" not in vb):
        return False
    if v.viet_tat:
        dau = ["".join(c[0] for c in ds) for ds in (dm, _bo_noi(dm))]
        return any(d.startswith(v.ten[0]) or (len(v.ten[0]) >= 4 and v.ten[0] in d) for d in dau)       # ATGT trong "trật tự, an toàn giao thông…"
    muc = _bo_noi(dm)
    ten, chu = _trai_tat(_bo_noi(v.ten), muc), _trai_tat(_bo_noi(v.chu), muc)
    noi = " ".join(ten)
    goi = next((g for k, g in TEN_GOI.items() if noi == k or noi.startswith(k + " ")), ()) if not _GIAO_THONG_KHAC.match(noi) else ()
    if any(_mo_dau(g.split(), muc) for g in goi):
        return True
    return _mo_dau(muc, chu) or _mo_dau(ten, muc)                # "luật đất đai thu hồi đất" ⊃ "Đất đai"; "luật giao thông" ⊂ "Giao thông đường bộ"


_NAM_THEM = re.compile(r"(?:\s*\b(?:trong\s+)?năm)?\s*(?<![\w/.-])20\d\d(?![\w/]|-\w)", re.IGNORECASE)


def bo_nam_them(cau_tim: str, cac_cau: Iterable[Optional[str]]) -> str:
    """
    Bỏ năm (20xx) mà mô hình tự thêm vào câu tìm web: "Luật AI Việt Nam 2026" kéo về bài tin tức thay cho trang văn bản luật. Người dùng có nêu đúng năm
    đó, hoặc có nêu số hiệu văn bản, thì giữ nguyên. Năm nằm trong số hiệu (134/2025/QH15) không bị bỏ.
    """
    cac = [c or "" for c in cac_cau]
    if any(v.so for c in cac for d in c.splitlines() for v in tim(d)):
        return cau_tim
    co = set(re.findall(r"(?<!\d)20\d\d(?!\d)", " ".join(cac)))
    moi = " ".join(_NAM_THEM.sub(lambda m: m[0] if m[0][-4:] in co else " ", cau_tim).split())
    return moi if len(moi.split()) >= 2 else cau_tim


def ngoai_ket_qua(cac_cau: Iterable[Optional[str]], phapdien: list[dict[str, Any]]) -> bool:
    """Có văn bản được nêu trong một trong các câu (câu gốc, câu viết lại) mà không kết quả nào thuộc văn bản đó."""
    return any(not any(thuoc(v, h) for h in phapdien) for c in cac_cau for d in (c or "").splitlines() for v in tim(d))
