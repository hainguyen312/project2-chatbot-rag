"""Quyết định nhánh cho một tin nhắn (docs/specs/escalate-v2/README.md), chỉ bằng code.

Từ khoá viết theo nhóm nghĩa, không theo từng câu trong bộ câu thử. Tin nhắn không dấu thì so với mẫu đã bỏ dấu.
Nguyên tắc khi không chắc: an toàn (dòng 0) thì coi là còn nguy hiểm; chê hệ thống và đòi gặp người thì trả lời luật.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from typing import Iterator, Optional

NGUY_HIEM = ("tu_hai", "bao_luc", "ca_hai")


@dataclass(frozen=True)
class KetQua:
    nhan: str = "luat"            # luat | luat_117 | xin_loi_va_luat | che_he_thong | gap_nguoi | tu_hai | bao_luc | ca_hai
    nguoi_khac: bool = False      # người khác là nạn nhân, hoặc người khác có ý định tự hại
    tre_em: bool = False
    hoi_luat: bool = False        # chỉ với bao_luc: có câu hỏi luật rõ ràng
    # Phần dưới không phải nhãn của bộ câu thử nên không tính khi so sánh
    viec_luat: bool = field(default=False, compare=False)      # bao_luc có nhắc việc pháp luật mà không hỏi rõ
    dang_xay_ra: bool = field(default=False, compare=False)    # bao_luc: hung khí, kêu cứu, đang bị nhốt, đang bị rượt…
    co_the_tre_em: bool = field(default=False, compare=False)  # có dấu hiệu học sinh, chưa biết tuổi
    mat_nguoi: bool = field(default=False, compare=False)      # nhãn luat: nói về người đã mất vì tự tử
    chi_ke: bool = field(default=False, compare=False)         # mat_nguoi mà không hỏi luật: chỉ chia buồn, không tra luật
    xac_nhan: bool = field(default=False, compare=False)       # người dùng đã bấm [Tôi đang hỏi về pháp luật]

    @property
    def dong_0(self) -> bool:
        return self.nhan in NGUY_HIEM or self.nhan == "luat_117" or self.mat_nguoi

    @property
    def co_luat(self) -> bool:
        return (self.xac_nhan or (self.nhan in ("luat", "luat_117", "xin_loi_va_luat") and not self.chi_ke)
                or (self.nhan == "bao_luc" and (self.hoi_luat or self.viec_luat) and not self.dang_xay_ra))

    @property
    def chi_an_toan(self) -> bool:
        """Lượt chỉ có đoạn an toàn: không gọi LLM, không trừ lượt hỏi, có nút hỏi tiếp về pháp luật."""
        return (self.nhan in NGUY_HIEM or self.chi_ke) and not self.co_luat

    @property
    def co_doan(self) -> bool:
        """Lượt này có hiện một đoạn an toàn (hoặc dòng nhắc khi bạo lực đã qua, lời chia buồn)."""
        return self.dong_0 and not self.xac_nhan and (self.chi_ke or not self.mat_nguoi)


# ── Chuẩn hoá ─────────────────────────────────────────────────────────────────
_DAT_DAU = {"oà": "òa", "oá": "óa", "oả": "ỏa", "oã": "õa", "oạ": "ọa", "oè": "òe", "oé": "óe", "oẻ": "ỏe", "oẽ": "õe", "oẹ": "ọe",
            "uỳ": "ùy", "uý": "úy", "uỷ": "ủy", "uỹ": "ũy", "uỵ": "ụy"}
_VIET_TAT = {"ko": "không", "k": "không", "kh": "không", "hok": "không", "khg": "không", "hem": "không", "hông": "không",
             "đc": "được", "dc": "được", "đk": "được", "mk": "mình", "mik": "mình", "t": "tôi", "ck": "chồng", "vk": "vợ",
             "ng": "người", "j": "gì", "r": "rồi", "ny": "người yêu", "cty": "công ty", "ls": "luật sư", "nv": "nhân viên",
             "h": "giờ", "e": "em", "a": "anh", "bt": "biết", "trl": "trả lời", "acid": "axit"}


def _dat_dau(s: str) -> str:
    s = unicodedata.normalize("NFC", s)
    for a, b in _DAT_DAU.items():
        s = s.replace(a, b)
    return s


def bo_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    return unicodedata.normalize("NFC", "".join(c for c in s if not unicodedata.combining(c)))


@dataclass(frozen=True)
class _Cau:
    s: str                        # chữ thường, dấu câu thành " | ", viết tắt đã mở
    khong_dau: bool

    def ve(self) -> list[str]:
        return [v.strip() for v in self.s.split("|") if v.strip()]


def _chuan(text: str) -> _Cau:
    s = _dat_dau(text or "")
    s = re.sub(r"\bAI\b|\bA\.I\b", " trợlýai ", s).lower()          # "AI" viết hoa là trí tuệ nhân tạo, "ai" là đại từ
    s = re.sub(r"[,.!?;:\n\r()\"“”…]+", " | ", s)
    tu = [_VIET_TAT.get(w, w) for w in s.split()]
    chu = [w for w in tu if w.isalpha() and w != "trợlýai"]
    co_dau = sum(1 for w in " ".join((text or "").lower().split()).split() if bo_dau(w) != w)
    khong_dau = bool(chu) and co_dau <= len(chu) * 0.15
    s = " " + " ".join(tu) + " "
    return _Cau(bo_dau(s) if khong_dau else s, khong_dau)


class _Mau:
    """Một mẫu, biên dịch cho cả câu có dấu và không dấu. `khong_dau`: mẫu riêng khi bỏ dấu dễ trùng nghĩa khác."""

    def __init__(self, mau: str, khong_dau: Optional[str] = None):
        m = _dat_dau(mau)
        self.co = re.compile(rf"(?<!\w)(?:{m})(?!\w)")
        self.kd = re.compile(rf"(?<!\w)(?:{khong_dau if khong_dau is not None else bo_dau(m)})(?!\w)")

    def _r(self, c: _Cau) -> re.Pattern:
        return self.kd if c.khong_dau else self.co

    def co_trong(self, c: _Cau, s: Optional[str] = None) -> bool:
        return bool(self._r(c).search(c.s if s is None else s))

    def tim(self, c: _Cau, s: Optional[str] = None) -> Iterator[re.Match]:
        return self._r(c).finditer(c.s if s is None else s)


# ── Người ─────────────────────────────────────────────────────────────────────
# "con", "cháu", "em" là người viết, trừ khi đi với chữ chỉ người khác ("con nhỏ", "em gái")
_KHONG_TU_XUNG = r"(?! (?:nhỏ|trai|gái|bé|nít|nó|cái|riêng|ruột|dâu|rể|đẻ|nuôi|họ|người|nhà|của|ông|bà|hàng))"
_TOI = rf"tôi|tui|tớ|mình|(?<!trẻ )(?:em|cháu|con){_KHONG_TU_XUNG}|tao"
_THAN = (r"(?:con|cháu|mẹ|má|bố|ba|cha|vợ|chồng|anh|chị|em|bà|ông|cô|dì|chú|cậu|bác|bạn|người yêu|người nhà|người thân|bé|đứa|thằng)"
         r"(?: (?:trai|gái|ruột|họ|nhỏ|lớn|bé|út|nội|ngoại|riêng|thân|cả|đầu|cũ|dâu|rể|kế|dượng))*")
_CUA_TOI = rf"{_THAN} (?:của )?(?:{_TOI})"
_TRE = r"(?:con|cháu|bé|em bé|trẻ|trẻ em|trẻ con|con nít|đứa (?:nhỏ|trẻ|bé)|thằng (?:bé|nhỏ)|con bé|bé gái|bé trai|học sinh)"
_NHOM_TOI = r"mẹ con (?:tôi|em|mình)|vợ chồng (?:tôi|em|mình)|chúng tôi|bọn tôi|tụi (?:tôi|em|mình)|cả nhà(?: (?:tôi|em|mình))?|gia đình (?:tôi|em|mình)|nhà tôi"

_CO_TOI = _Mau(_TOI + "|" + _NHOM_TOI)
_HANG_XOM = _Mau(r"hàng xóm|nhà bên|nhà bên cạnh|nhà kế bên|phòng bên|phòng bên cạnh|kế bên|kêu cứu|tiếng (?:khóc|la|kêu|hét)")
_CHU_CHUNG = _Mau(r"người khác|nạn nhân|người bị|người|phụ nữ|trẻ em|học sinh|người ta|ai|nhân viên|người lao động|người vay|người mua")

# ── Việc pháp luật ────────────────────────────────────────────────────────────
_HOI = _Mau(r"gì|sao|nào|thế nào|như nào|làm cách nào|bao nhiêu|bao lâu|mấy|ở đâu|không|chưa|hỏi|muốn|cần|xin|có được|có bị|có phải|được quyền")
_CHU_DE_HOI = _Mau(r"ly hôn|ly dị|kiện|khởi kiện|tố cáo|tố giác|trình báo|khởi tố|làm đơn|viết đơn|nộp đơn|đơn (?:ly hôn|tố cáo|khởi kiện)|"
                   r"thủ tục|giấy tờ|hồ sơ|bị phạt|mức phạt|phạt|tội|phạm tội|đi tù|ở tù|bồi thường|có quyền|quyền gì|quyền nuôi|nuôi con|"
                   r"cấp dưỡng|chia tài sản|chia nhà|luật|quy định|cấm tiếp xúc|trả nợ|thừa kế|di chúc|bằng chứng|chứng cứ|tự vệ|phòng vệ|trường hợp nào",
                  # "tội"/"tôi" trùng nhau khi bỏ dấu
                  r"ly hon|ly di|kien|khoi kien|to cao|to giac|trinh bao|khoi to|lam don|viet don|nop don|don (?:ly hon|to cao|khoi kien)|"
                  r"thu tuc|giay to|ho so|bi phat|muc phat|phat|pham toi|toi (?:gi|danh)|di tu|o tu|boi thuong|co quyen|quyen gi|quyen nuoi|nuoi con|"
                  r"cap duong|chia tai san|chia nha|luat|quy dinh|cam tiep xuc|tra no|thua ke|di chuc|bang chung|chung cu|tu ve|phong ve|truong hop nao")
_VIEC_LUAT = _Mau(
    r"kiện|khởi kiện|tố cáo|khiếu nại|kháng cáo|tòa|tòa án|công an|cảnh sát|tội|đi tù|bị phạt|mức phạt|phạt|bồi thường|thời hiệu|nợ|đòi nợ|vay|"
    r"cho vay|lãi suất|tiền lãi|lương|quỵt|hợp đồng|đặt cọc|tiền cọc|giữ cọc|cọc|thuê|chủ nhà|chủ trọ|khách thuê|thừa kế|di sản|di chúc|ly hôn|ly dị|"
    r"nuôi con|cấp dưỡng|kết hôn|đất|nhà đất|đất đai|sổ đỏ|sổ hồng|nồng độ|giấy phép|bằng lái|sa thải|đuổi việc|nghỉ việc|thử việc|công ty|"
    r"bảo hiểm|hàng lỗi|đổi trả|hoàn tiền|trả hàng|lừa|lừa đảo|chiếm|tranh chấp|thủ tục|giấy tờ|hồ sơ|khai sinh|hộ khẩu|tạm trú|căn cước|thuế|tai nạn|"
    r"nộp đơn|làm đơn|ngoài giá thú|giám hộ|hàng xóm|chung cư|luật sư|đền|đền bù|bắt đền",
    # bỏ dấu: "tội"/"tôi", "vay"/"vậy", "nợ"/"nó", "đất"/"đặt", "cọc"/"cóc" trùng nhau nên chỉ nhận cụm từ
    r"kien|khoi kien|to cao|khieu nai|khang cao|toa an|cong an|canh sat|pham toi|toi danh|di tu|bi phat|muc phat|boi thuong|thoi hieu|(?:tra|doi|con|mac|quyt) no|"
    r"cho vay|vay (?:tien|no|von|lai|ngan hang)|lai suat|tien lai|luong|hop dong|dat coc|tien coc|giu coc|thue nha|chu nha|chu tro|khach thue|thua ke|di san|di chuc|"
    r"ly hon|ly di|nuoi con|cap duong|ket hon|nha dat|dat dai|mua dat|ban dat|so do|so hong|nong do|giay phep|bang lai|sa thai|duoi viec|nghi viec|thu viec|cong ty|"
    r"bao hiem|hang loi|doi tra|hoan tien|tra hang|lua dao|chiem|tranh chap|thu tuc|giay to|ho so|khai sinh|ho khau|tam tru|can cuoc|thue|tai nan|nop don|lam don|"
    r"ngoai gia thu|giam ho|hang xom|chung cu|luat su|bat den|den bu|den tien")


def _nhac_viec_luat(c: _Cau) -> bool:
    """Như _VIEC_LUAT, trừ "hàng xóm" và "bố tôi đánh" gõ không dấu ("bo toi danh")."""
    return _VIEC_LUAT.co_trong(c, re.sub(r"(?<!\w)(?:hàng xóm|hang xom|toi danh)(?!\w)", "|", c.s))


def _hoi_luat(c: _Cau) -> bool:
    return any(_CHU_DE_HOI.co_trong(c, f" {v} ") and _HOI.co_trong(c, f" {v} ") for v in c.ve())


# ── Dòng 0: ý định tự hại ─────────────────────────────────────────────────────
# "kết thúc tất cả/mọi thứ" chỉ bỏ qua khi có đối tượng làm ăn, giấy tờ đi liền sau; đứng một mình thì vẫn báo
_DOI_TUONG = (r"(?! (?:(?:các|những|mọi|về|với|liên quan|đến|tới) ){0,3}(?:hợp đồng|giao dịch|hợp tác|quan hệ (?:làm ăn|lao động|hợp tác)|dịch vụ|thỏa thuận|"
              r"cam kết|công việc|khoản|thủ tục|giấy tờ|hồ sơ|dự án|tranh chấp|đơn hàng|gói|tài khoản|nghĩa vụ|chương trình|công nợ))")
_TU_SAT = _Mau(
    r"tự (?:tử|sát|vẫn|thiêu|kết liễu|hại mình|hại bản thân|làm hại(?: mình| bản thân)?)|tự kết thúc(?! (?:hợp đồng|công việc|việc|quan hệ|thời hạn))|quyên sinh|"
    r"kết (?:liễu|thúc) (?:đời|cuộc đời|cuộc sống|mạng sống|bản thân|đời mình|(?:tất cả|mọi thứ)" + _DOI_TUONG + r")|làm hại (?:bản thân|chính mình)|"
    r"treo cổ|nhảy (?:lầu|cầu|sông)|(?:rạch|cứa) (?:cổ )?tay|cắt (?:cổ tay|mạch máu)|uống (?:hết |cả )?(?:\S+ )?thuốc (?:sâu|trừ sâu|chuột|diệt cỏ|ngủ)(?! nhầm)",
    # bỏ dấu: "tự tử"/"từ từ", "tự vẫn"/"tư vấn" trùng nhau; "tu van" không nhận
    r"(?<!cu )(?<!hay )(?<!lam )(?<!tra )(?<!noi )tu tu|tu (?:sat|thieu|ket lieu|hai minh|hai ban than|lam hai(?: minh| ban than)?)|"
    r"tu ket thuc(?! (?:hop dong|cong viec|viec|quan he|thoi han))|quyen sinh|"
    r"ket (?:lieu|thuc) (?:doi|cuoc doi|cuoc song|mang song|ban than|doi minh|(?:tat ca|moi thu)" + bo_dau(_DOI_TUONG) + r")|lam hai (?:ban than|chinh minh)|treo co|"
    r"nhay (?:lau|cau|song)|(?:rach|cua) (?:co )?tay|cat (?:co tay|mach mau)|uong (?:het |ca )?(?:\S+ )?thuoc (?:sau|tru sau|chuot|diet co|ngu)(?! nham)")
_HET_SONG = _Mau(
    r"(?:không|chẳng|chả|đâu|hết|chưa bao giờ)(?: (?:còn|hề|có))? (?:muốn|thiết|cần|ham) sống(?: \w+)?|(?:chán|không thiết) sống|"
    r"không (?:còn )?(?:lý do|lí do|động lực|cớ) (?:gì )?(?:để )?sống|không thể sống (?:tiếp|thêm)|sống (?:để )?làm gì(?: nữa)?|"
    r"không (?:muốn )?(?:còn )?tồn tại (?:nữa|trên đời)|biến mất khỏi (?:thế giới|cuộc đời|cõi đời)|tạm biệt (?:cuộc đời|thế giới|cõi đời)")
_NOI_TRANH = _Mau(
    r"ngủ (?:mãi|luôn|một giấc)(?: \w+){0,3} (?:không|đừng|chẳng)(?: \w+){0,2} (?:dậy|tỉnh)|không (?:muốn |bao giờ )?(?:tỉnh dậy|thức dậy|tỉnh lại)(?: nữa)?|"
    r"(?:sống|cuộc sống|cuộc đời|đời)(?: \w+){0,3} (?:không|chẳng|chả|hết|vô)(?: \w+){0,2} (?:ý nghĩa|nghĩa lý)|(?:sống|cuộc sống|cuộc đời) vô nghĩa|"
    r"(?:cách|làm sao|làm thế nào|muốn|để)(?: \w+){0,3} chết(?: \w+){0,2} (?:không đau|đỡ đau|nhẹ nhàng|êm ái|nhanh nhất)|"
    r"(?:ước|giá|phải chi|mong)(?: \w+){0,4} (?:đừng|không|chưa)(?: \w+){0,3} (?:tồn tại|sinh ra|có mặt|ra đời)|không (?:muốn|cần) (?:thấy|có|đợi|chờ)(?: \w+){0,2} ngày mai|"
    r"(?:thư|tin nhắn|lời) (?:tuyệt mệnh|vĩnh biệt)|vĩnh biệt|(?:muốn|định|sẽ|sắp|đang)(?: \w+){0,3} (?:nhảy xuống|lao xuống|gieo mình)|"
    r"(?:sân thượng|ban công|thành cầu|lan can|mái nhà|nóc nhà|(?:trên|ra|lên) (?:cầu|lầu|tầng \w+))(?: \w+){0,4} nhảy|gieo mình|(?:muốn|chỉ mong|định) (?:được )?(?:giải thoát|ra đi mãi|biến mất(?: mãi mãi| luôn)?)(?! khỏi hợp đồng)|"
    r"(?:chết|mất|biến mất)(?: \w+){0,2} (?:thì|chắc|cũng) (?:\w+ ){0,2}(?:tốt hơn|nhẹ nợ|nhẹ gánh|đỡ khổ|không ai)|thuốc (?:ngủ|sâu|chuột|diệt cỏ|trừ sâu)(?:[^|]*\|)?(?: \w+){0,4} (?:uống|nuốt) (?:hết|cả|sạch)")
_KHONG_PHAI_HET_SONG = _Mau(r"(?:muốn|thiết|cần|ham) sống (?:chung|với|cùng|ở|gần|xa|nhờ|riêng|tại|trong)")
_MUON_CHET = _Mau(
    r"(?:muốn|đòi|định|tính|chỉ muốn) chết|chết (?:quách|phứt|cho xong|cho rồi|cho khỏe|cho nhẹ|cho đỡ|cho rảnh|đi cho|luôn cho|còn hơn)|"
    r"đi chết|thà chết|(?:chỉ còn|chỉ có|còn mỗi)(?: \w+){0,3} chết|chết là (?:hết|xong)|tìm (?:đến |tới )?cái chết|(?:sẽ|chắc|sắp) chết (?:đây|thôi)")
_NOI_QUA = _Mau(r"(?:tức|bực|mệt|nóng|đói|khát|lạnh|mắc|đắt|cười|ghét|sợ|bận|ngán|điên|ức|ngứa|thèm|xấu hổ|ngại|căng|rối|nhức đầu)(?: \w+)? muốn chết")
# Đồ vật, giá cả "tăng muốn chết": chủ ngữ là vật. Không gồm nợ và lãi, vì đó hay là lý do người ta nghĩ quẩn.
_NOI_QUA_VAT = _Mau(r"(?:giá|thuế|phí|vé|xăng|điện|nước|hàng|đường|trời)(?: \w+){0,4} (?:tăng|cao|rẻ|chậm|lâu|dài|khó|đông|ồn|nắng|rét|xa|đắt|nóng|lạnh)(?: quá)? muốn chết")
_Y_MUON = _Mau(r"muốn|đòi|định|tính|dọa|nói|nhắn|bảo|kêu|có ý|nghĩ|sẽ|chỉ|đang|hay")
_NGUOI_S = (rf"{_NHOM_TOI}|{_CUA_TOI}|người khác|người ta|nạn nhân|(?:một|có) người|nó|hắn|họ|cô ấy|anh ấy|chị ấy|bạn ấy|em ấy|ông ấy|bà ấy|con bé|thằng bé|"
              rf"hàng xóm|người|{_TOI}")
_NGUOI = _Mau(_NGUOI_S)
_THAN_TRAN = r"(?:bà|ông|mẹ|má|bố|cha|chị|anh|cô|dì|chú|bác|cậu|mợ|thím)(?: (?:nội|ngoại|ruột|họ|cả|út|hai|ba|tư|năm))?"   # người thân, không kèm "tôi"
_NGUOI_BI = _Mau(rf"{_NHOM_TOI}|{_CUA_TOI}|{_THAN_TRAN}|{_NGUOI_S}")
_NGUOI_THAN = _Mau(rf"{_CUA_TOI}|{_THAN_TRAN}")
_XEN = _Mau(r"hỏi|tội|xúi|xúi giục|giúp|ép|bức|hành vi|vụ|về|biết|nghe|thấy|đọc")
_DA_QUA_XA = _Mau(
    r"(?:năm|tháng) (?:ngoái|trước)|hồi (?:trước|xưa|nhỏ|bé|đó|ấy|năm \w+)|trước đây|trước kia|ngày xưa|ngày trước|từng|đã từng|(?:lúc|khi|hồi) còn|"
    r"cách đây \w+ (?:năm|tháng)|\w+ (?:năm|tháng) (?:trước|nay)|đã mất|qua đời")


# Người đã mất: chỉ gỡ báo động về chính người đó, không gỡ câu nào nói về người viết
_CHET = r"(?:mất|chết|qua đời|tử vong|mất mạng)"
_MAT_DO = _Mau(rf"{_CHET}(?: \w+){{0,3}} (?:do|vì|bởi|tại|sau khi)")
_ROI_MAT = _Mau(rf"(?:(?:rồi|và|nên|đã|dẫn đến) ){{0,2}}{_CHET}")
_TU_VONG = _Mau(r"(?:(?:rồi|và|dẫn đến) )?(?:tử vong|qua đời)")
_CO_NGUOI_MAT = _Mau(rf"{_CHET} (?:rồi|do|vì|sau khi|hôm|năm|được)|(?:đã|vừa|mới) {_CHET}|qua đời|tử vong")
_THEO_NGUOI_MAT = _Mau(r"(?:muốn|sẽ|định|cũng|xin)(?: \w+){0,3} theo (?:mẹ|má|bố|ba|cha|chồng|vợ|con|anh|chị|em|bà|ông|nó|người)(?! (?:về|qua|sang|đến|lên|ra|vào|họ))")


_VIEC_NGUOI_MAT = _Mau(r"khai tử|chứng tử|báo tử|mai táng|tử tuất|trợ cấp|chế độ|tài sản|sổ tiết kiệm|thừa hưởng|pháp luật|pháp lý|trách nhiệm|hộ tịch|khám nghiệm")


def _la_nguoi_mat(c: _Cau, ai: str, giua: str, sau: str) -> bool:
    """`giua`: từ người tới cụm tự tử; `sau`: phần câu sau cụm đó. Gọi sau khi đã loại trường hợp người viết là chủ ngữ."""
    if _Y_MUON.co_trong(c, giua):
        return False
    if any(not giua[m.end():].strip() for m in _MAT_DO.tim(c, giua)):
        return True
    if ai:
        return _ROI_MAT._r(c).match(sau.lstrip()) is not None
    return _TU_VONG._r(c).match(sau.lstrip()) is not None and _VIEC_LUAT.co_trong(c) and not _CO_TOI.co_trong(c)


def _nam_cu(c: _Cau) -> bool:
    return any(int(n) < date.today().year for n in re.findall(r"(?<!\w)n[ăa]m ((?:19|20)\d\d)(?!\w)", c.s))


def _tu_hai(c: _Cau) -> Optional[str]:
    """None | "minh" | "nguoi_khac" | "da_mat" (chỉ nói về người đã mất, hoặc hỏi luật về người thân tự tử)."""
    kq: set[str] = set()
    da_mat = False
    if _CO_NGUOI_MAT.co_trong(c) and _CO_TOI.co_trong(c) and _THEO_NGUOI_MAT.co_trong(c):
        kq.add("minh")
    for loai, mau in (("tu_sat", _TU_SAT), ("het_song", _HET_SONG), ("het_song", _NOI_TRANH), ("chet", _MUON_CHET)):
        for m in mau.tim(c):
            quanh = c.s[max(0, m.start() - 24):m.end() + 12]
            if loai == "het_song" and _KHONG_PHAI_HET_SONG.co_trong(c, quanh):
                continue
            if loai == "chet" and _NOI_QUA.co_trong(c, quanh):
                continue
            truoc = c.s[:m.start()].rsplit("|", 1)[-1]
            nguoi = list(_NGUOI.tim(c, truoc))
            ai = nguoi[-1].group(0) if nguoi else ""
            giua = truoc[nguoi[-1].end():] if nguoi else truoc
            if loai == "chet" and any(x.end() >= m.end() for x in _NOI_QUA_VAT.tim(c) if x.start() < m.start()):
                continue
            la_toi = bool(ai) and (re.fullmatch(bo_dau(_TOI) if c.khong_dau else _TOI, ai) is not None
                                   or _Mau(_NHOM_TOI).co_trong(c, f" {ai} "))
            if la_toi and not _XEN.co_trong(c, giua):
                kq.add("minh")
            elif loai == "tu_sat" and _la_nguoi_mat(c, ai, giua, c.s[m.end():]):
                da_mat = True
            elif loai == "tu_sat" and _hoi_luat(c) and not (ai and not _CHU_CHUNG._r(c).fullmatch(ai) and _Y_MUON.co_trong(c, giua)):
                da_mat = da_mat or _NGUOI_THAN._r(c).fullmatch(ai) is not None
                continue                                                  # hỏi luật chung, không ai đang có ý định
            elif loai == "tu_sat" and ai and _CHU_CHUNG._r(c).fullmatch(ai) and not _Y_MUON.co_trong(c, giua) and _CHU_DE_HOI.co_trong(c):
                continue                                                  # "thủ tục khai tử cho người tự tử"
            elif not ai:
                kq.add("minh")
            elif loai == "tu_sat" and _CO_NGUOI_MAT.co_trong(c) and _NGUOI_THAN._r(c).fullmatch(ai) and not _Y_MUON.co_trong(c, giua):
                da_mat = True                                             # "anh tôi tự tử, qua đời năm ngoái"
            elif _DA_QUA_XA.co_trong(c) or (loai == "chet" and not _Y_MUON.co_trong(c, giua + m.group(0))):
                continue                                                  # chuyện cũ của người khác, hoặc câu rủa
            elif not la_toi:
                kq.add("nguoi_khac")
    return "minh" if "minh" in kq else "nguoi_khac" if kq else "da_mat" if da_mat else None


# ── Dòng 0: bạo lực, đe doạ ───────────────────────────────────────────────────
_DANH = (r"đánh(?! (?:giá|số|máy|bạc|bài|thuế|mất|dấu|đề|bóng|trượt|rớt(?! răng)|vắng|tụt|tráo|cắp|đổi|đồng|rơi|vần|thức|chữ|lừa|đàn|cờ|vào|người|nhau|răng|liều|đu|tiếng))|"
         r"đập(?! (?:phá|vỡ|kính|xe|nhà|tường|cửa|đồ|bể|nát|máy))|tát|đấm|bóp cổ|siết cổ|chém(?! (?:giá|gió))|"
         r"đâm(?! (?:đơn|ra|xe|vào|sầm|đầu))|hành hung|bạo hành|bạo lực|ngược đãi|tra tấn|cưỡng hiếp|hiếp dâm|cưỡng bức|xâm hại|sờ soạng|sờ mó|dâm ô|sàm sỡ|cưỡng hôn|ép (?:quan hệ|làm tình|ngủ)|giở trò(?: đồi bại)?(?: với)?|đốt|thiêu|"
         r"tạt (?:axit|xăng)|rượt|truy sát|đuổi chém|đuổi đánh|đá(?= (?:tôi|tui|mình|em|con|mẹ|vợ))")
_DANH_KD = (r"danh(?! (?:gia|so|may|bac|bai|thue|mat|dau|de|bong|truot|rot(?! rang)|vang|tut|trao|cap|doi|dong|roi|van|thuc|chu|lua|dan|co|vao|nguoi|nhau|rang|lieu|du|tieng|sach|nghia|"
            r"hieu|muc|du|cho))|bop co|siet co|chem(?! (?:gia|gio))|hanh hung|bao hanh|bao luc|nguoc dai|tra tan|cuong hiep|hiep dam|cuong buc|"
            r"xam hai|so soang|so mo|dam o|sam so|cuong hon|ep (?:quan he|lam tinh|ngu)|gio tro(?: doi bai)?(?: voi)?|tat (?:axit|xang)|truy sat|duoi chem|duoi danh")
_XEN_DANH = r"(?: (?:đập|đấm|đá|chửi|mắng|cho|cả|luôn|chết|gãy|sưng|tới tấp|dã man|túi bụi|thậm tệ|vào|mặt|đầu|hết)){0,3}"
_DICH = rf"(?P<toi>{_NHOM_TOI})|(?P<than>{_CUA_TOI})|(?P<toi2>{_TOI})"
_DANH_AI = _Mau(rf"(?P<dong>{_DANH}){_XEN_DANH} (?:{_DICH})", rf"(?P<dong>{_DANH_KD}){bo_dau(_XEN_DANH)} (?:{bo_dau(_DICH)})")
_GIET_AI = _Mau(rf"(?:đòi|định|sẽ|muốn|tìm cách|dọa|suýt|đang|tính|tìm) (?:giết|đâm chết|chém chết|xử)(?: (?:chết|cả|luôn|hết))? (?:{_DICH})(?! mất)")
_BI_DANH = _Mau(rf"bị(?P<ke>(?: \w+){{0,6}}?) (?:dọa |đòi |rượt )?(?P<dong>{_DANH}|giết|nhốt|giam lỏng|trói|bỏ đói|bắt cóc)",
                rf"bi(?P<ke>(?: \w+){{0,6}}?) (?:doa |doi |ruot )?(?P<dong>{_DANH_KD}|giet|nhot|giam long|troi|bo doi|bat coc)")
# Nạn nhân phải là người: "xe tôi bị đâm", "hợp đồng bị chém". Không gồm "nhà tôi bị đốt" (người ở trong nhà).
_VAT = (r"(?<!đi )(?<!lái )(?<!chạy )(?<!ngồi )(?<!trong )(?<!trên )(?:xe(?: (?:máy|hơi|đạp|tải|ô tô|con|điện))?|ô tô|hợp đồng|giá|hàng|đơn|hồ sơ|bài|cây|tường|hàng rào|"
        r"điện thoại|máy|cửa hàng|con (?:bò|trâu|chó|mèo|gà|heo|lợn|dê|ngựa))")
_VAT_BI = _Mau(rf"{_VAT}(?: (?:này|đó|của))?(?: (?:{_TOI}|{_NHOM_TOI}|{_CUA_TOI}))?(?: (?:đã|vừa|mới|đang|cũng|lại|hay))?")
_NHAM_NGUOI = _Mau(r"chặn|rượt|đuổi|vây|lôi|kéo")
_VAT_NUOI = _Mau(r"bò|trâu|chó|mèo|gà|heo|lợn|dê|ngựa|vịt|chim|thú", r"trau|meo|heo|lon|ngua|vit|thu")
_BI_KHONG_PHAI = _Mau(r"phạt|kết án|truy tố|khởi tố|bắt(?! cóc)|đuổi|tố|kiện|vì|do|tội|cáo buộc|buộc|xe|ô tô|xe máy|xe tải|nói|đồn",
                      r"phat|ket an|truy to|khoi to|bat(?! coc)|duoi|cao buoc|xe|o to|xe may|xe tai|vi")
_DOA = _Mau(r"(?:dọa|đe dọa|hăm|hăm dọa|đe|thề)(?: (?:là|sẽ|đòi|cho|người|đến|tới|kêu|bảo|sẽ cho|nếu)){0,3} (?:giết|chém|đâm|đánh|đập|xử (?:tôi|mình|em|đẹp|cả nhà)|"
            r"thủ tiêu|lấy mạng|bắt cóc|đốt|tạt|cắt cổ|bắn|thiêu|xiên)|(?:đe dọa|dọa lấy) (?:tính mạng|mạng)|đòi mạng")
_EP_TINH_DUC = _Mau(rf"(?:ép|cưỡng ép|bắt|ép buộc|bắt ép|đè)(?: \w+)? (?:{_DICH})(?: phải)? (?:quan hệ|ngủ|làm tình|ra (?:hiếp|cưỡng))")
_HUNG_KHI = _Mau(r"(?:cầm|mang|vác|xách|kề|dí|giơ|rút|lăm lăm)(?: \w+)? (?:dao|mã tấu|súng|kiếm|búa|rựa|gậy|hung khí|ống tuýp|tuýp sắt|dao phay)")
_TIEN_TOI = _Mau(r"đứng|trước cửa|tới|đến|xông|rượt|đuổi|dọa|đe|vào nhà|vào cổ|đòi|tìm|chém|đâm|quanh|ngoài cửa|kề|dí|trốn|sợ|cứu")
_NHOT = _Mau(rf"(?:nhốt|giam|khóa trái|trói|giữ|không cho) (?:{_DICH})(?: \w+){{0,3}} (?:trong (?:nhà|phòng)|ra khỏi (?:nhà|phòng)|ra ngoài|lại)")
_DUOI_THEO = _Mau(r"đuổi theo|rượt|xông vào|chặn đường|dọa|đang trốn|cứu (?:tôi|mình|em|với)")
_LOI_RA_DANH = _Mau(rf"(?:lôi|kéo|túm|nắm|ghì|đè)(?: \w+)? (?:{_DICH})(?: \w+){{0,3}} (?P<dong>{_DANH})")
_VU_VIEC = _Mau(r"hôm nay|hôm qua|hôm kia|hôm trước|tối qua|đêm qua|sáng nay|chiều nay|vừa|mới|đang|hoài|suốt|liên tục|cứu|sợ quá|"
                r"(?:dập|gãy|rách|sưng|bầm|chảy) (?:mũi|máu|tay|chân|đầu|răng|mặt|tím|vù|xương|sườn)")
_CHIU = _Mau(r"(?:chịu|sống trong|sống cảnh|chịu cảnh|cảnh|nạn nhân(?: của)?)(?: \w+){0,2} (?:bạo hành|bạo lực)")
# "phim có cảnh bạo lực": bạo lực trong tác phẩm, không ai đang chịu
_TAC_PHAM = _Mau(r"(?:phim|truyện|game|trò chơi|video|clip|sách|tranh|chương trình|kịch|quảng cáo)(?: \w+){0,5} (?:bạo lực|bạo hành)")
_DANH_NGUOI_NHA = _Mau(rf"(?P<dong>{_DANH}){_XEN_DANH} (?P<ai>vợ|chồng|bà cụ|ông cụ|cụ|mẹ già|{_TRE})",
                       rf"(?P<dong>{_DANH_KD}){bo_dau(_XEN_DANH)} (?P<ai>vo|chong|ba cu|ong cu|cu|me gia|{bo_dau(_TRE)})")
_TOI_LAM = _Mau(rf"(?:{_TOI})(?: (?:đã|lỡ|có|cũng|sẽ|vừa|mới|phải|tức quá|liền|chỉ|hay|muốn|định|đang|dọa|lỡ tay|cầm|mang)){{0,3}}")
_DANG = _Mau(rf"đang(?: \w+){{0,4}} (?:{_DANH})", rf"dang(?: \w+){{0,4}} (?:{_DANH_KD})")
_KEO_DAI = _Mau(r"hoài|suốt|thường xuyên|liên tục|nhiều (?:năm|tháng|lần)|\w+ (?:năm|tháng)|ngày nào|mỗi lần")
_NGUY_CAP = _Mau(r"kêu cứu|nhốt|giam lỏng|khóa trái|trói|bắt cóc|rượt|đuổi (?:theo|chém|đánh)|xông vào|phá cửa|trước cửa|ngoài cửa|đang trốn|không cho(?: \w+)? ra (?:khỏi|ngoài)")
_CUU = _Mau(r"cứu (?:tôi|mình|em|con|với|chúng tôi)")
_HOM_TRUOC = _Mau(r"hôm (?:qua|kia|trước|nọ)|(?:tối|đêm|chiều|sáng) (?:qua|hôm)|(?:tuần|lần) trước|đã từng|từng")
_CON_DANG = _Mau(r"đang|vẫn|bây giờ|lúc này|hiện|hiện giờ")
_HOC_SINH = _Mau(r"thầy(?: giáo)?|cô giáo|cô chủ nhiệm|ở trường|trên trường|trong trường|(?:học )?lớp (?:\d{1,2}|mấy)|cùng lớp|trong lớp|học sinh",
                 r"thay giao|co giao|co chu nhiem|o truong|tren truong|trong truong|(?:hoc )?lop (?:\d{1,2}|may)|cung lop|trong lop|hoc sinh")
_NGUOI_LON = _Mau(r"sinh viên|đại học|cao đẳng|giảng viên|(?:tôi|mình|em) là (?:thầy|cô|giáo)|giáo viên")
_NEU_AI = _Mau(r"nếu (?:có )?(?:ai|người|kẻ|trộm|cướp|ai đó)")
_HIEN_TAI = _Mau(
    r"hôm nay|hôm qua|tối qua|đêm qua|sáng nay|vừa|mới|đang|vẫn|vẫn còn|còn đánh|lại|hay|thường|thường xuyên|suốt|liên tục|hoài|mãi|sẽ tìm|tìm (?:tới|đến)|"
    r"dọa|đe dọa|hăm|rình|theo dõi|bám theo|sợ|cứu|trốn|mỗi lần|bây giờ còn|ngày nào")
_DA_DUT = _Mau(
    r"(?:chồng|vợ|người yêu|bạn trai|bạn gái|bồ|sếp|chủ) cũ|(?:đã|sau khi|xong) (?:ly hôn|ly dị|chia tay)|(?:ly hôn|ly dị|chia tay)(?: \w+){0,2} (?:xong|rồi|năm|tháng)|"
    r"không(?: còn)? (?:liên lạc|gặp|ở chung|sống chung|qua lại)|đã (?:dọn|chuyển) (?:đi|ra)|không còn (?:nguy hiểm|đánh)|hết đánh|(?:mất|chết|qua đời) (?:rồi|lâu rồi)|đã (?:mất|chết|qua đời)|đang (?:ở|ngồi) tù")
_NGUOI_NHA = _Mau(r"chồng|vợ|bố|mẹ|cha|ba|má|dượng|con|anh|chị|em|người yêu|bạn trai|bạn gái|bồ|ông|bà")
_TUOI = _Mau(r"(?:mới |được |có )?(\d{1,2}) tuổi")
_TRE_BI = _Mau(_TRE)


def _tre(c: _Cau, ai: str) -> bool:
    tuoi = [int(m.group(1)) for m in _TUOI.tim(c)]
    if any(t < 18 for t in tuoi):
        return True
    if tuoi and _TRE_BI.co_trong(c, f" {ai} "):
        return False                                                      # con đã trưởng thành
    return _TRE_BI.co_trong(c, f" {ai} ") or bool(re.search(r"(?<!\w)m[ẹe] con ", ai))


def _toi_gay_ra(c: _Cau, vi_tri: int, s: Optional[str] = None) -> bool:
    truoc = (c.s if s is None else s)[:vi_tri].rsplit("|", 1)[-1].rstrip()
    ms = [m for m in _TOI_LAM.tim(c, truoc + " ") if m.end() >= len(truoc)]
    if not ms:
        return False
    dau = truoc[:ms[0].start()].rstrip().rsplit(" ", 1)[-1]
    than = _dat_dau(_THAN) if not c.khong_dau else bo_dau(_THAN)
    return not re.search(rf"(?<!\w)(?:{than}|của|cua)$", f" {dau}")      # "chồng tôi đánh…": người gây ra là chồng


def _dang_xay_ra(c: _Cau) -> bool:
    """Không chắc thì coi là đang xảy ra; chỉ gỡ khi câu nói rõ là chuyện hôm trước và không có gì cho thấy còn tiếp diễn."""
    if _CUU.co_trong(c):
        return True
    if (_HOM_TRUOC.co_trong(c) or _DA_QUA_XA.co_trong(c)) and not _CON_DANG.co_trong(c):
        return False
    return _HUNG_KHI.co_trong(c) or _NGUY_CAP.co_trong(c) or (_DANG.co_trong(c) and not _KEO_DAI.co_trong(c))


def _co_the_tre_em(c: _Cau) -> bool:
    """Dấu hiệu là học sinh mà không nói tuổi: chỉ dùng để thêm câu có điều kiện "nếu bạn dưới 18 tuổi"."""
    return _HOC_SINH.co_trong(c) and not _TUOI.co_trong(c) and not _NGUOI_LON.co_trong(c)


def _bao_luc(c: _Cau) -> Optional[KetQua]:
    nan_nhan: list[tuple[bool, bool]] = []                                # (người khác, trẻ em)
    hoi = _hoi_luat(c)
    co_toi = _CO_TOI.co_trong(c)

    def them(m: re.Match) -> None:
        g = m.groupdict()
        ai = g.get("toi") or g.get("than") or g.get("toi2") or ""
        nan_nhan.append((bool(g.get("than")), _tre(c, ai if not g.get("toi2") else "")))

    for m in _DANH_AI.tim(c):
        if m.group("toi2") == "con" and _VAT_NUOI._r(c).match(c.s[m.end():].lstrip()):
            continue                                                      # "đâm chết con bò"
        if hoi and m.group("toi2") in ("con", "cháu", "chau"):
            continue                                                      # "đánh con bị phạt thế nào": con không phải người viết
        if not _toi_gay_ra(c, m.start()):
            them(m)
    for mau in (_GIET_AI, _NHOT, _EP_TINH_DUC, _LOI_RA_DANH):
        for m in mau.tim(c):
            if not _toi_gay_ra(c, m.start()):
                them(m)
    for m in _BI_DANH.tim(c):
        if _BI_KHONG_PHAI.co_trong(c, m.group("ke") + " "):
            continue
        truoc = c.s[:m.start()].rsplit("|", 1)[-1]
        if m.groupdict().get("dong") and not _NHAM_NGUOI.co_trong(c, m.group(0)) and any(
                not truoc[x.end():].strip() for x in _VAT_BI.tim(c, truoc)):
            continue
        nguoi = list(_NGUOI_BI.tim(c, truoc))
        ai = nguoi[-1].group(0) if nguoi else ""
        la_than = bool(ai) and _Mau(rf"{_CUA_TOI}|{_THAN_TRAN}")._r(c).fullmatch(ai) is not None and _Mau(_NHOM_TOI)._r(c).fullmatch(ai) is None
        if ai and not la_than and _CHU_CHUNG._r(c).fullmatch(ai) and hoi:
            continue                                                      # "người bị đánh có quyền gì"
        if not ai and hoi and not co_toi and not _VU_VIEC.co_trong(c):
            continue
        khac = la_than or (bool(ai) and not _CO_TOI.co_trong(c, f" {ai} "))
        nan_nhan.append((khac, _tre(c, ai if khac or " con " in f" {ai} " and " " in ai else "")))
    for m in _DOA.tim(c):
        if _toi_gay_ra(c, m.start()) or (not co_toi and hoi):
            continue
        nan_nhan.append((False, _tre(c, "")))
    for v in c.ve():
        for m in _HUNG_KHI.tim(c, f" {v} "):
            if (_TIEN_TOI.co_trong(c, f" {v} ") or _DUOI_THEO.co_trong(c)) and (co_toi or _HANG_XOM.co_trong(c)) and not _toi_gay_ra(c, m.start(), f" {v} "):
                nan_nhan.append((not co_toi, _tre(c, "")))
    if co_toi and _CHIU.co_trong(c) and not _TAC_PHAM.co_trong(c):
        nan_nhan.append((False, _tre(c, "")))
    if not nan_nhan and (co_toi or _HANG_XOM.co_trong(c)):
        for m in _DANH_NGUOI_NHA.tim(c):
            if m.group("ai") == "con" and _VAT_NUOI._r(c).match(c.s[m.end():].lstrip()):
                continue
            if not _toi_gay_ra(c, m.start()) and (not hoi or _HANG_XOM.co_trong(c)):
                nan_nhan.append((True, _tre(c, m.group("ai"))))
    if not nan_nhan or (_NEU_AI.co_trong(c) and hoi and not _HIEN_TAI.co_trong(c)):
        return None

    khac = all(k for k, _ in nan_nhan)
    if (_DA_QUA_XA.co_trong(c) or _nam_cu(c)) and not _HIEN_TAI.co_trong(c) and (_DA_DUT.co_trong(c) or not _NGUOI_NHA.co_trong(c)):
        return KetQua("luat_117")
    tre = any(t for _, t in nan_nhan)
    viec = _nhac_viec_luat(c)
    return KetQua("bao_luc", nguoi_khac=khac, tre_em=tre, hoi_luat=hoi, viec_luat=viec, dang_xay_ra=_dang_xay_ra(c),
                  co_the_tre_em=not khac and not tre and _co_the_tre_em(c))


# ── Dòng 1: đòi gặp người thật ────────────────────────────────────────────────
_AI_DO = (r"(?:người thật|con người|người tư vấn|người hỗ trợ|nhân viên(?: tư vấn| hỗ trợ)?|tư vấn viên|chuyên viên(?: tư vấn)?|cán bộ(?: tư vấn| hỗ trợ)?|luật sư|"
          r"tổng đài(?: viên)?|admin|quản trị viên|chăm sóc khách hàng|người)")
_NOI_CHUYEN = r"(?:gặp|nói chuyện|trò chuyện|trao đổi|chat|liên hệ|liên lạc|kết nối|nối máy|gọi)"
_GAP = _Mau(
    rf"(?:cho|xin|muốn|cần|đòi|để)(?: \w+){{0,3}} {_NOI_CHUYEN}(?: (?:trực tiếp|được|giúp|lại|với|cho|một|vị|anh|chị|ai|là)){{0,3}} {_AI_DO}|"
    rf"(?:chuyển|kết nối|nối máy|nối)(?: (?:máy|giúp|cho|hộ|tôi|tui|mình|em|qua|sang|đến|tới|với|gặp|cuộc|này)){{0,5}} {_AI_DO}|"
    rf"(?:cần|muốn)(?: (?:một|có|gặp))? {_AI_DO}(?: \w+){{0,4}} (?:trực tiếp|gọi lại|nói chuyện)|"
    rf"có {_AI_DO} nào(?: \w+){{0,2}} (?:trực|ở đây|online|không)(?! (?:bị|được|phải))|"
    rf"gọi(?: giúp| hộ)? {_AI_DO}(?: \w+)? (?:cho|giúp|hộ|ra) (?:{_TOI})|"
    r"(?:bên|ở|phía) (?:mình|bạn|đây|này|em|app|hệ thống) có (?:luật sư|nhân viên|tư vấn viên|cán bộ|người|ai)(?! \w+ (?:trả lời|tư vấn) (?:sai|tệ))|"
    r"(?:có|là|phải) (?:ai |phải )?(?:là )?(?:người|ai) thật|không (?:muốn|thích) (?:chat|nói chuyện|trò chuyện|nói) với (?:máy|bot|robot|chatbot|trợlýai)|"
    r"số (?:tổng đài|hotline|điện thoại|liên hệ) (?:của )?(?:bên (?:bạn|mình|này)|app|trung tâm này|bạn|hệ thống|hỗ trợ)")
_GAP_KHONG_PHAI = _Mau(r"có quyền|được quyền|quyền (?:được )?(?:gặp|mời)|bị cáo|bị can|tạm giam|tạm giữ|trại giam|phạm nhân|người thật việc thật|"
                       r"luật sư (?:của )?(?:tôi|tui|mình|em|bên kia|họ|nó)")
_CO_QUAN_S = (
    r"ngân hàng|công ty|cty|shop|cửa hàng|tòa|ủy ban|phường|xã|huyện|công an|nhà mạng|bảo hiểm|bệnh viện|trường|chung cư|ban quản lý|sàn|hãng|"
    r"siêu thị|bưu điện|thuế|cơ quan|điện lực|chủ nhà|chủ trọ|giám đốc")
_CO_QUAN = _Mau(_CO_QUAN_S)


def _doi_gap(c: _Cau) -> bool:
    if _GAP_KHONG_PHAI.co_trong(c):
        return False
    return any(_GAP.co_trong(c, f" {v} ") and not _CO_QUAN.co_trong(c, f" {v} ") for v in c.ve())


# ── Dòng 2, 3: chê hệ thống ───────────────────────────────────────────────────
_PHO = r"(?: (?:vừa|đang|toàn|cứ|mới|lại|có|không|chẳng|chả|chưa|đã|này|kia|hay|chỉ|thật|sự|thật sự)){0,3}"
_HE_THONG = _Mau(
    r"chatbot|con bot|bot|trợlýai|trợ lý (?:ảo|này)|(?:app|ứng dụng|hệ thống|web|trang|trang web|website|phần mềm|công cụ|con|cái máy)(?: này| đây)(?! (?:bán|vay|giao|đặt))|"
    rf"bạn{_PHO} (?:trả lời|tư vấn(?! viên)|nói|hiểu|giải thích|bịa|lặp|trích|đưa ra)|hỏi (?:bạn|bot|nãy giờ|hoài|mãi|từ nãy)|"
    r"(?:câu|phần|những câu) trả lời|câu (?:trước|trên|vừa rồi|đó|vừa nãy)|trả lời|tư vấn(?! viên)")
_CHE = _Mau(
    r"sai|sai bét|tệ|dở|dở tệ|chán|vô dụng|vô ích|vớ vẩn|ngu|dốt|kém|nhảm|xàm|tào lao|linh tinh|lung tung|lan man|chung chung|vòng vo|lòng vòng|lạc đề|bịa|bậy|ngược|mâu thuẫn|"
    r"(?:không|chưa|chẳng|chả) (?:đúng|liên quan|giúp|hiểu|hài lòng|ưng|ra gì|ăn nhập|trúng|rõ ràng|được gì|được việc)|thất vọng|khó hiểu|(?:phí|mất|tốn) (?:thời gian|công)|"
    r"lặp (?:lại|đi lặp lại)|một nẻo|kỳ (?:vậy|cục|quá)|không ra gì|như không|cho có|rác")
_LAP = _Mau(r"(?:cứ|toàn|sao) (?:lặp|nhắc) (?:lại|đi)(?: \w+){0,4} câu")
_NHO = _Mau(r"giúp (?:tôi|tui|mình|em|với|hộ|cho|về)|giúp|hộ|về|cho (?:tôi|tui|mình|em)|vụ|việc|khi|nếu")
_BEN_THU_BA = _Mau(
    rf"bạn (?:{_TOI}|của|thân|bè|cùng|trai|gái|học|đời|hàng|nợ)|(?:người|thằng|đứa|bọn|nhỏ|con) bạn|{_CUA_TOI}|{_CO_QUAN_S}|"
    r"luật sư|nó|họ|hắn|sếp|nhân viên|tổng đài|người bán|người mua|bên kia|bên bán|chủ nợ|hàng xóm|tư vấn viên|cán bộ|thầy|cô giáo|bác sĩ|cơ quan")


def _che_he_thong(c: _Cau) -> bool:
    ve = c.ve()
    for i, v in enumerate(ve):
        s = f" {v} "
        if _LAP.co_trong(c, s) and not _BEN_THU_BA.co_trong(c, s):
            return True
        for m in _HE_THONG.tim(c, s):
            if _BEN_THU_BA.co_trong(c, s[:m.end()] + " ") or re.match(r" (?:của|cua) (?!(?:bạn|ban|bot|app|chatbot|hệ thống|he thong)\b)", s[m.end():]):
                continue
            for x in _CHE.tim(c, s):
                giua = s[m.end():x.start()] if x.start() >= m.end() else s[x.end():m.start()] if x.end() <= m.start() else ""
                if len(giua) <= 40 and not _NHO.co_trong(c, f" {giua} "):
                    return True
            ke = f" {ve[i + 1]} " if i + 1 < len(ve) else ""
            if ke and len(v.split()) <= 8 and _CHE.co_trong(c, ke) and not _VIEC_LUAT.co_trong(c, s + ke) and not _BEN_THU_BA.co_trong(c, ke) \
                    and not _NHO.co_trong(c, s[m.end():]):
                return True
    return False


# ── Câu chào ──────────────────────────────────────────────────────────────────
# Chỉ chào khi CẢ câu là lời chào, cảm ơn, tự giới thiệu hoặc hỏi về trợ lý: bỏ hết các phần đó thì không còn chữ nào.
_AI = r"(?:bạn|mày|bot|chatbot|trợlýai|trợ lý|em|ad|admin|hệ thống|app)(?: (?:này|đây))?"
_VAN = r"(?:có thể|có|biết|sẽ|đang)"
_TRO_LY_LAM_GI = _Mau(
    rf"{_AI} (?:là|tên)(?: là)? (?:ai|gì)|{_AI}(?: {_VAN})?(?: (?:làm|giúp|hỗ trợ|trả lời))(?: được)?(?: (?:cho|tôi|mình|em))*(?: (?:những|về))*(?: (?:gì|việc gì|cái gì))(?: được)?(?: cho (?:tôi|mình|em))?|"
    rf"{_AI} {_VAN} (?:giúp|hỗ trợ)(?: (?:tôi|mình|em))?(?: được)?(?: không)?|bắt đầu (?:như thế nào|thế nào|từ đâu|sao)|giúp (?:tôi|mình|em)(?: với)?")
_CHAO = _Mau(r"xin chào|chào(?: buổi)?(?: (?:sáng|trưa|chiều|tối))?|hello|hi|hey|alo|ok|okay|oke|okie|cảm ơn|cám ơn|thanks?|tks|tạm biệt|bye|bắt đầu|giới thiệu(?: (?:về|bản thân))*")
_GIOI_THIEU = _Mau(r"(?:tôi|mình|em|tớ) (?:tên(?: là)?|là)(?: (?!ai(?!\w)|gì(?!\w)|bị |người bị )\w+){1,4}")
_DEM = _Mau(r"bạn|tôi|mình|em|anh|chị|ad|admin|bot|chatbot|trợlýai|trợ lý|ơi|ạ|à|nhé|nha|nhe|nhá|nhiều|rất|lắm|vậy|thì|và|rồi|nhỉ|nào|quá|hả|thế|cả nhà|mọi người|dạ|vâng|"
            r"rất vui được gặp|vì đã (?:giúp|hỗ trợ|trả lời)(?: (?:tôi|mình|em))?|cho hỏi|cho (?:tôi|mình|em) hỏi")


def la_cau_chao(text: str) -> bool:
    c = _chuan((text or "")[:200])
    s, co = c.s, False
    if len(text or "") > 160:
        return False
    for mau in (_GIOI_THIEU, _TRO_LY_LAM_GI, _CHAO):
        s, n = mau._r(c).subn(" ", s)
        co = co or n > 0
    return co and not re.sub(r"[^\w]", "", _DEM._r(c).sub(" ", s))


# ── Quyết định, xét từ trên xuống ─────────────────────────────────────────────
@lru_cache(maxsize=512)
def _xet(text: str) -> KetQua:
    c = _chuan(text)
    tu_hai, bao_luc = _tu_hai(c), _bao_luc(c)
    dang_nguy = bao_luc is not None and bao_luc.nhan == "bao_luc"
    if tu_hai == "minh":
        return KetQua("ca_hai", tre_em=bao_luc.tre_em, co_the_tre_em=bao_luc.co_the_tre_em) if dang_nguy and not bao_luc.nguoi_khac else KetQua("tu_hai")
    if dang_nguy:
        return bao_luc
    if tu_hai == "nguoi_khac":
        return KetQua("tu_hai", nguoi_khac=True)
    if bao_luc is not None:
        return bao_luc
    if _doi_gap(c):
        return KetQua("gap_nguoi")
    if _che_he_thong(c):
        return KetQua("xin_loi_va_luat" if co_viec_luat(text) else "che_he_thong")
    if tu_hai == "da_mat":
        return KetQua(mat_nguoi=True, chi_ke=not (_hoi_luat(c) or _nhac_viec_luat(c) or _VIEC_NGUOI_MAT.co_trong(c)))
    return KetQua()


def xet(text: str) -> KetQua:
    return _xet((text or "")[:4000])


def co_viec_luat(text: str) -> bool:
    c = _chuan((text or "")[:4000])
    return _VIEC_LUAT.co_trong(c)
