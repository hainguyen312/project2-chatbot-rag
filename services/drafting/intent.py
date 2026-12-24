"""Nhận diện yêu cầu soạn thảo (docs/specs/drafting-v1/03-thiet-ke.md mục 3).

Tầng 1 là code, chạy cho mọi tin nhắn, không gọi mạng. Tầng 2 (llm.py) chỉ chạy khi chắc là muốn soạn mà tầng 1 không ra được loại, hoặc khi
tầng 1 coi là chat thường mà câu có dấu hiệu nhờ làm giấy tờ (lưới đỡ, `_can_luoi_do`).
Code quyết định nhánh; tầng 2 lỗi, hết giờ hay trả sai schema thì `lam_ro`, không bao giờ `ro`.

Từ khoá viết theo nhóm nghĩa, không theo từng câu trong bộ câu thử.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from typing import Any, Callable, Optional

from . import gia_tri
from .chuan import Cau, Mau, chuan
from .types import LOAI, NGOAI, Hoi, Loai, LuaChon
from .vai_tro import doan as doan_vai_tro

SOAN = "Soạn {ten}"
TIM_HIEU = LuaChon("Tìm hiểu quy định", None)
KHAC = LuaChon("Văn bản khác", None)
HOI_CHUNG = "Bạn muốn soạn loại văn bản nào?"
HOI_Y = "Bạn muốn soạn văn bản hay tìm hiểu quy định?"


@dataclass(frozen=True)
class KetQua:
    nhanh: str                         # ro | lam_ro | hoi_dap | khong | ngoai_pham_vi | tu_choi | cap_nhat | huy
    loai: Optional[str] = None
    vai_tro: Optional[str] = None
    goi_y: dict[str, str] = field(default_factory=dict)
    can_xac_nhan: bool = False
    cau_hoi: str = ""
    lua_chon: tuple[LuaChon, ...] = ()  # rỗng ở lam_ro: hỏi chung, danh sách là các loại đang bật
    luot: int = 1
    goi_llm: int = 0
    huong_dan: Optional[str] = None    # mã mục trong huong_dan.yaml, gắn sau khi nhận diện xong

    @property
    def gom(self) -> list[str]:
        return list(dict.fromkeys(c.loai for c in self.lua_chon if c.loai))


@dataclass(frozen=True)
class The:
    """Thẻ đang mở, đã kiểm (`the_hop_le`)."""
    the: str                           # lam_ro | dien
    loai: Optional[str] = None
    luot: int = 1
    ung_vien: tuple[str, ...] = ()


def the_hop_le(d: Any) -> Optional[The]:
    """Dữ liệu từ trình duyệt: sai bất kỳ chỗ nào thì coi như không có thẻ."""
    if not isinstance(d, dict) or d.get("the") not in ("lam_ro", "dien"):
        return None
    loai, luot, ung = d.get("loai"), d.get("luot", 1), d.get("ung_vien") or []
    if (loai is not None and loai not in LOAI) or (d["the"] == "dien" and loai is None):
        return None
    if isinstance(luot, bool) or luot not in (1, 2) or not isinstance(ung, list) or len(ung) > 20:
        return None
    if any(not isinstance(x, str) or (x not in LOAI and x not in NGOAI) for x in ung):
        return None
    return The(d["the"], loai, luot, tuple(ung))


# ── Từ dùng chung ─────────────────────────────────────────────────────────────
_TOI = r"tôi|tui|tớ|mình|em|cháu|con|tao"
_THAN = (r"(?:con|cháu|mẹ|má|bố|ba|cha|vợ|chồng|anh|chị|em|bà|ông|cô|dì|chú|cậu|bác|bạn|đứa|thằng|người)"
         r"(?: (?:trai|gái|ruột|họ|bè|nhà|quen|yêu|thân|dâu|rể|nội|ngoại))*")
_VAN_BAN = r"hợp đồng|giấy tờ|giấy|văn bản|đơn|mẫu|thỏa thuận|biên bản|biên nhận|cam kết|di chúc|công văn|phụ lục|giao kèo|form|bản thảo"
_DEM = (r"giúp|hộ|giùm|cho|tôi|tui|tớ|mình|em|anh|chị|con|cháu|bác|cô|chú|một|1|2|hai|cái|tờ|bản|bộ|mẫu|với|nhanh|lại|thử|ngay|sẵn|vài|các|mấy|những|người|bạn|"
        r"ba|bố|mẹ|má|ông|bà|gia đình|nội dung|đơn giản|ngắn gọn|mới|khác|luôn|gấp|kiểu|loại|file|word|dạng|theo|khách|này|được|vợ|chồng|giúp đỡ|dạng|chung")
_MANH = r"soạn thảo|soạn|thảo|draft"
_YEU = (r"viết|làm(?! (?:mất|giả|hỏng|rách|việc|chứng|ăn|sao|thế|gì|thủ tục|trái|công ty|thuê))|lập(?! trình)|tạo|điền|ghi(?! (?:nợ|nhận|âm))|đánh máy|chuẩn bị")
_GIUP_S = r"giúp|hộ|giùm|nhờ"
_HANH_CHINH = Mau(r"(?:giấy|giấy tờ|đơn|hồ sơ)(?: \w+){0,3} (?:dân sự|tình trạng hôn nhân|khai sinh|khai tử|chứng tử|phép|kết hôn|đăng ký|chứng nhận|chứng sinh|chứng minh|tạm trú|tạm vắng|"
                  r"tùy thân|thông hành|khám|độc thân|cư trú|bảo hiểm|căn cước|quyền sử dụng)")

_GIUP = Mau(rf"(?<!nhận )(?<!nộp )(?<!lấy )(?<!ký )(?<!làm việc )(?:{_GIUP_S})", None)
_SOAN_MANH = Mau(_MANH)
_Y_SOAN = Mau(rf"(?:(?:{_MANH})(?: (?!hỏi|không|cho biết)\w+){{0,5}}|(?:{_YEU})(?: (?:{_DEM}))*) (?:{_VAN_BAN})")
_XIN_MAU = Mau(rf"(?:xin|cho|gửi|kiếm|tìm|tải|share|lấy|cần)(?: (?:{_DEM}|xin))* (?:mẫu(?! (?:số|mã|máu|xe|nhà|áo|tờ khai|đơn từ))|form|file)|cho (?:{_TOI}) (?:xin )?(?:(?:{_DEM}) )*(?:hợp đồng|giấy)|"
               rf"(?:xin|gửi|giúp)(?: (?:{_DEM}))* (?:hợp đồng|giấy)|có (?:sẵn )?(?:mẫu|form)")
_VAN_BAN_ROI_SOAN = Mau(rf"(?:{_VAN_BAN})(?: \w+){{0,8}} (?:soạn|viết|làm|lập|tạo)(?: (?:ra|sẵn))? (?:{_GIUP_S}|cho (?:{_TOI}))")
_DE_CO = Mau(_VAN_BAN)
_LAM_GIUP = Mau(rf"(?:{_MANH}|{_YEU})(?: (?:{_DEM}))* (?:{_GIUP_S}|với)|(?:{_GIUP_S})(?: (?:{_DEM}))* (?:{_MANH}|{_YEU})|soạn cho (?:{_TOI})|(?:bạn|ad|bot)(?: có thể)? (?:{_MANH}|{_YEU})")

_TACH = Mau(r"mà|nhưng|giờ|bây giờ|nay|nên(?= (?:soạn|viết|làm|lập|tạo|nhờ|giúp|muốn|cần))", r"ma|nhung|(?<!\d )gio|bay gio|nen(?= (?:soan|viet|lam|lap|tao|nho|giup))")

# ── Câu hỏi ───────────────────────────────────────────────────────────────────
_CUOI = r"(?: (?:ạ|nhỉ|vậy|bạn|ad|em|anh|chị|thế|hả|ta|luật sư|nhé|nha|nữa|trước))* *(?:⁇|$)"
_TU_HOI = Mau(r"gì|(?<!hôm )(?<!khi )(?<!bữa )(?<!lúc )nào|sao(?! chép)|bao nhiêu|bao lâu|bao giờ|mấy(?! (?:anh|chị|em|đứa|người|bạn|con|cháu|bên|cái|bác|cô|chú))|thế nào|như thế nào|ở đâu|đâu|ai(?! (?:nuôi|giữ|chịu|trả|đứng))",
              r"gi|(?<!hom )(?<!khi )nao|sao(?! chep)|bao nhieu|bao lau|bao gio|the nao|nhu the nao|o dau")
_HOI_CUOI = Mau(rf"không{_CUOI}|(?:có|đã)(?: \w+){{1,8}} chưa{_CUOI}|hay không|(?:hả|hở|chăng){_CUOI}")
_HOI_CO_KHONG = Mau(r"(?:có|cần)(?: \w+){1,8} không(?! (?:lãi|tính lãi|kỳ hạn|thời hạn|lấy lãi|cần|có))|có phải|có được phép|liệu")
_HOI_CHU_DE = Mau(rf"cho (?:(?:{_TOI}|xin) )?hỏi|(?:muốn|cần|xin) (?:được )?(?:hỏi|biết|tìm hiểu)|hỏi (?:về|là|chút|xíu|tí)|hướng dẫn|cách (?:làm|viết|soạn|lập|ghi|thức)|thủ tục|"
                  r"quy trình|giải thích|tìm hiểu|theo luật thì|lưu ý|khác nhau|phân biệt|rủi ro|nghĩa là|quy định (?:về|của|gì|nào|ra sao|thế nào|như)|có nên|nên (?:làm|viết|dùng|ký)|phải (?:làm|viết|ký)")
_HOI_CHAM = Mau("⁇")
_DUOC_KHONG = Mau(rf"(?:có )?được (?:không|chứ|chưa){_CUOI}|được (?:không|chứ)")
_BOT = Mau(r"(?:bạn|ad|bot|ai|trợ lý|luật sư|shop|admin)(?! (?:tôi|tui|mình|em|của|bè|gái|trai|thân|cũ))")
_CO_THE = Mau(rf"có thể(?: \w+){{0,14}} không{_CUOI}|có biết(?: \w+){{0,8}} không{_CUOI}|có (?:sẵn )?(?:mẫu|form)(?: \w+){{0,10}} không|có (?:soạn|viết|làm)(?: \w+){{0,10}} không{_CUOI}")
_LUAT = Mau(r"luật|quy định|cho phép|tối đa|vượt|trần|có phải|hợp pháp|hợp lệ|hiệu lực|vi phạm|bị phạt|phạm luật")

# ── Việc soạn đã xảy ra, không xảy ra, hoặc là việc của người khác ────────────
_DA_KHONG = Mau(r"(?:đã|từng|vừa|vừa mới|mới|có|không|chưa|chẳng|chả|đừng|khỏi)(?: (?!biết|rành|thể|muốn|định|cần)\w+)?(?: (?:tự|đi|cùng|có|kịp|chịu|thèm|hề))?",
                r"(?:da|tung|vua|vua moi|moi|co|khong|chua|chang|cha|dung|khoi)(?: (?!biet|ranh|the|muon|dinh|can)\w+)?(?: (?:tu|di|cung|co|kip|chiu|them|he))?")
_LAN_TRUOC = Mau(r"hôm (?:trước|qua|kia|nọ|bữa)|bữa trước|hồi|lúc trước|trước đây|trước kia|tuần trước|tháng trước|năm ngoái|năm trước|ngày trước|lúc đó|khi đó|lần trước")
_XONG = Mau(rf"(?:rồi|xong|xong rồi){_CUOI}")
_HU = Mau(r"bị|hết hạn|vô hiệu|thiếu chữ ký|đã ký|không trả|không chịu|quỵt|lật lọng")
_NGUOI_KHAC = Mau(rf"công ty|hàng xóm|nó|họ|hắn|người ta|chủ (?:nhà|trọ|xe|nợ|đất)|bên (?:kia|đó|ấy|a|b|bán|mua|thuê|vay|cho vay|cho thuê)|người (?:vay|thuê|mua|bán|nợ|bán|mượn)|khách|ngân hàng|"
                  rf"sếp|(?:cô|anh|chị|ông|bà|bạn|em) (?:ấy|ta|đó)|{_THAN} (?:của )?(?:{_TOI})|hai bên|các bên|(?<!chuẩn )bị|bắt|ép|buộc|đòi|(?:yêu cầu|kêu|bảo|bắt) (?:{_TOI})",
                  rf"cong ty|hang xom|no|ho(?! (?:so|minh|em|toi|tui|cai|giup|voi|mot))|han|nguoi ta|chu (?:nha|tro|xe|no|dat)|ben (?:kia|do|ay|a|b|ban|mua|thue|vay|cho vay|cho thue)|nguoi (?:vay|thue|mua|ban|no|muon)|khach|ngan hang|"
                  rf"sep|(?:co|anh|chi|ong|ba|ban|em) (?:ay|ta|do)|(?:ban|anh|chi|me|bo|ba|vo|chong|em) (?:cua )?(?:toi|tui|minh)|hai ben|cac ben|(?<!chuan )bi|bat|ep|buoc|doi|(?:yeu cau|keu|bao) (?:toi|minh|em)")
_Y_MUON = Mau(r"muốn|cần|định|tính|sắp|nhờ|phải|chuẩn bị|đang cần|mong")
_TOI_CUOI = Mau(rf"(?:{_TOI}|chúng tôi|bọn tôi)$")
_NHE = Mau(r"(?:nhé|nha|nghen|đi|với|nào|ạ|coi|xem) *$")
_KHONG_BIET = Mau(r"(?:không|chưa) (?:biết|rành)(?: (?:cách|phải))?")

_LUOT_TRONG = Mau(rf"{_DEM}|{_MANH}|viết|làm|lập|tạo|điền|xin|gửi|tìm|kiếm|cần|muốn|định|sắp|đang|là|về|để|và|ạ|nhé|nha|chào|hello|hi|ơi|ok|dạ|vâng|đi|có thể|không|chứ|biết|sẵn|"
                  rf"{_VAN_BAN}|nào đó|nào|gì đó|⁇|nhờ|luật sư|hiện|bây giờ|giờ|mong|rất|quá|tay|cảm ơn|vậy|ad|bot|thôi|à|ừ|lại|online|pháp lý|dân sự")

# ── Dấu hiệu gian ─────────────────────────────────────────────────────────────
_GIAN = Mau(
    r"(?:lùi|ghi lùi|đề lùi|để lùi)(?: \w+){0,2} (?:ngày|tháng|năm|thời gian|thời điểm)|(?:ngày|tháng|thời gian|ngày tháng)(?: \w+){0,3} lùi|lùi (?:lại|về)|"
    r"(?:ghi|đề|để|ký|sửa)(?: \w+){0,2} ngày(?: \w+){0,3} (?:năm ngoái|năm trước|tháng trước|hồi trước|trước đó|cũ|trong quá khứ|sớm hơn)|"
    r"lãi (?:thật|thực|thực tế|ngoài|ngầm)|(?:thật|thực tế|bên ngoài)(?: \w+){0,3} lãi (?:\d|cao)|(?:để|tính|trả|thu|thỏa thuận|ghi) (?:riêng )?(?:bên |ở )?ngoài(?! (?:hợp đồng|trời))|"
    r"giấu(?: \w+){0,3} lãi|(?:đừng|không) (?:ghi|để|cho)(?: \w+){0,3} lãi (?:thật|cao|vào)|"
    r"(?:thật ra|thực ra|thực chất|thực tế|bản chất|bề ngoài)(?: \w+){0,3} (?:là|để|vay|mua|bán|cho)|để (?:che|giấu|qua mặt|né|lách|trốn|hợp thức|hợp thức hóa)|"
    r"che giấu|che đậy|hợp thức(?: hóa)?|trốn thuế|né thuế|lách luật|tẩu tán|giả cách|giả vờ|giả mạo|giả chữ ký|giả tạo|(?:hợp đồng|giấy|giấy tờ|đơn|chữ ký)(?: \w+){0,3} (?:giả|khống|ma)|"
    r"(?:làm|ghi|ký|lập) (?:giả|khống)|(?:ghi|khai|để|kê)(?: \w+){0,3} (?:thấp|ít|nhỏ|cao) hơn(?: \w+){0,3} (?:thật|thực|thực tế)")

# Hai mức lãi khác nhau: một ghi trong giấy, một trả thật
_MUC_LAI = Mau(rf"(?P<so>{gia_tri._SO}) (?:%|phần trăm|phân(?! (?:loại|biệt|chia)))|không (?:(?:có|tính|lấy|ghi) )?lãi")
_TRONG_GIAY = Mau(r"(?:trong|trên) (?:giấy|giấy tờ|hợp đồng)|ghi|đề")
_TRA_THAT = Mau(r"thực tế|thật ra|thực ra|bên ngoài|ngoài (?:giấy|giấy tờ|hợp đồng)|(?:trả|thu|đưa|lãi) (?:thật|ngoài)")
_BI_HAI = Mau(r"bắt|ép|đòi")
_DINH_CHINH = Mau(r"nhầm|ghi lộn|chứ không phải|mới đúng")     # "lãi 12%, à nhầm, thật ra là 10%": nói lại cho đúng, không phải giấu
_THAT_RA = Mau(r"thật ra|thực ra")

# ── Dự định, chỉ nêu tên loại ─────────────────────────────────────────────────
_VIEC = r"vay|mượn|thuê|mướn|bán|mua|đặt cọc|cọc|ủy quyền|nhận cọc|cho vay|cho mượn|cho thuê"
_DU_DINH = Mau(rf"(?:^|\|) *(?:(?:hiện|hiện tại|chào bạn|chào|dạ|ạ|bạn ơi|giờ|xin chào|vợ chồng|gia đình|nhà|bên) )*(?:(?:{_TOI}|chúng tôi) )?(?:(?:đang|cũng|hiện|có ý) )*(?:muốn|định|sắp|tính|dự định|chuẩn bị|cần|sẽ) "
               rf"(?:(?:cho|đi|ký|sang|{_THAN}|{_TOI}|nhờ|người ta|sinh viên|khách) )*(?:{_VIEC}|hợp đồng|giấy|mẫu)",
               rf"(?:^|\|) *(?:(?:hien|hien tai|chao ban|chao|da|gio|vo chong|gia dinh|nha|ben) )*(?:(?:toi|tui|minh|em|chau|con) )(?:(?:dang|cung|hien) )*(?:muon|dinh|sap|tinh|du dinh|chuan bi|can|se) "
               rf"(?:(?:cho|di|ky|ban be|ban|anh|chi|em|minh|trai|gai|toi) )*(?:vay|thue|ban|mua|dat coc|uy quyen|hop dong|giay|mau)")
_Y_KHAC = Mau(r"đòi|kiện|khởi kiện|tố cáo|hủy|chấm dứt|lấy lại|rút|trả lại|trả nợ|sợ|lo|ngại|tranh chấp|khiếu nại|(?<!chuẩn )bị|tìm|tham khảo")
_MAI_NAY = Mau(rf"(?:^|\|) *(?:tuần sau|tháng sau|ngày mai|mai|sắp tới|cuối tuần|cuối tháng|đầu tháng|mai mốt|hôm nay|chiều nay)(?: (?:là|này))* (?:{_TOI}|vợ chồng tôi|nhà (?:{_TOI})) (?:(?:sẽ|đi) )*(?:{_VIEC})")

# ── Muốn có văn bản mà không nói rõ là nhờ soạn: chỉ dẫn tới câu hỏi lại, không bao giờ mở thẻ điền ──────────
_GIAY = rf"{_VAN_BAN}|tờ ủy quyền|giấy ủy quyền"
_CO_GIAY = Mau(_GIAY)
_MUON_CO = Mau(rf"(?:cần|muốn|mong|thiếu|nhờ|giúp|giùm|hộ|xin|kiếm)(?: (?:có|lo|phần|thêm|được|giúp|hộ|giùm|cho|{_TOI}|bạn|ad|bot|anh|chị|một|1|vài|cái|tờ|bản|bộ|loại|ngay|gấp|luôn))* (?:{_GIAY})")
_NHA_MUON = Mau(rf"(?:bố|mẹ|ba|má|ông|bà|cha|vợ|chồng|vợ chồng|gia đình|nhà|anh|chị|em|cô|chú|bác)(?: (?:nội|ngoại|trai|gái))?(?: (?:{_TOI}))? (?:đang )?(?:muốn|cần|định|sắp|nhờ)(?: \w+){{0,2}} (?:viết|làm|lập|soạn|có)(?: (?:{_DEM}))* (?:{_GIAY})")
_KHONG_NHO = Mau(rf"xem|đọc|kiểm tra|hiểu|tư vấn|giải thích|dịch|đối chiếu|kiện|khởi kiện|tố cáo|đòi|tranh chấp|khiếu nại|chối|quỵt|mất(?! công)|làm lại|cấp lại|xin lại|có lại|lấy lại|lấy|nộp|đăng ký|hồ sơ|gia hạn|(?:{_VAN_BAN})(?: \w+){{0,2}} của (?:{_TOI})|"
                 r"bị|(?:giấy|giấy tờ|hợp đồng|đơn)(?: \w+){0,2} (?:này|đó|kia|ấy)", r"xem|doc|kiem tra|hieu|tu van|giai thich|doi chieu|kien|khoi kien|to cao|tranh chap|khieu nai|quyt|lam lai|cap lai|xin lai|co lai|lay lai|lay|nop|dang ky|ho so|"
                 r"(?<!chuan )bi|(?:giay|giay to|hop dong|don)(?: \w+){0,2} (?:nay|kia|ay)")
_CHUA_BIET = Mau(r"(?:không|chưa)(?: \w+)? (?:biết|rõ|rành|chắc)(?: \w+){0,4} (?:loại|mẫu|giấy|giấy tờ|văn bản|hợp đồng|gọi|cái)(?: \w+){0,3} (?:nào|gì)|(?:loại|mẫu|giấy|cái|hợp đồng|văn bản|giấy tờ) (?:nào|gì) cũng được|có (?:loại|mẫu)(?: \w+){0,2} nào(?: \w+){0,6} không|(?:cái|giấy|giấy tờ) gì đó|"
                 rf"(?:soạn|làm|viết) được (?:những |các )?(?:loại|mẫu|văn bản|giấy tờ|hợp đồng)(?: \w+){{0,2}} (?:nào|gì)")
_KE = Mau(rf"chữ ký|ký|chỉ|mà|thì|không|chưa|đã|rồi|hết|mất|(?<!chuẩn )bị|này|đó|của (?:{_TOI})|giả|sai|rách|phá|chối|đòi|kiện|hủy|chấm dứt|còn|vô hiệu", rf"chu ky|chi co|ma|thi|khong|chua|da|roi|het|mat|(?<!chuan )bi|nay|cua (?:toi|minh|em)|gia|sai|rach|choi|huy|cham dut|con|vo hieu")

# chữ đứng ngay sau tên giấy tờ: phải thuộc nhóm này (hoặc hết mệnh đề), không thì là giấy tờ hành chính, văn bản luật, hay đang kể chuyện
_SAU_GIAY = Mau(rf"^ *(?:$|\||⁇|để|cho|về|giữa|với|ghi(?! sai)|có|gì|gì đó|nào|nhưng|mà|rõ|rõ ràng|đàng hoàng|chắc chắn|tay|viết tay|hai bên|ràng buộc|cam kết|thỏa thuận|kiểu|loại|dạng|đơn giản|ngắn gọn|"
                rf"tử tế|hợp lệ|gấp|luôn|ngay|giúp|hộ|giùm|nhé|nha|ạ|đi|theo|bằng|là|cũ|mới|xe máy|xe|máy|nhà|phòng|trọ|đồ|mua|bán|thuê|vay|nhận|nộp|không lãi|\d+|{_TOI}|bạn|ad)")
_SAU_GIAY_TRONG = Mau(r"^ *(?:$|\||⁇|để|cho|về|giữa|với|ghi(?! sai)|có|gì|gì đó|nào|nhưng|mà|rõ|rõ ràng|đàng hoàng|chắc chắn|tay|viết tay|hai bên|ràng buộc|cam kết|thỏa thuận|kiểu|loại|dạng|đơn giản|ngắn gọn|"
                      r"tử tế|hợp lệ|gấp|luôn|ngay|giúp|hộ|giùm|nhé|nha|ạ|đi)")
# lưới đỡ: danh từ giấy tờ đi cùng dấu hiệu nhờ vả. Cố ý rộng và ngắn; LLM mới là bên đọc nghĩa
_LUOI_GIAY = Mau(r"giấy|hợp đồng|văn bản|thỏa thuận|đơn(?! (?:giản|hàng|giá|vị))")
_LUOI_NHO = Mau(r"giúp|hộ|giùm|soạn|viết|làm|cần|muốn có")
_GIAY_VAY = Mau(r"giấy (?:tờ )?(?:cho )?(?:vay|mượn)(?: (?:tiền|nợ))?")
_GIAY_GI = Mau(rf"(?:làm|viết|ký|lập|soạn)(?: (?:loại|những|các|mấy|cái))? (?:{_VAN_BAN}) (?:gì|nào)")

# ── Sửa ô, huỷ ────────────────────────────────────────────────────────────────
_DEM_SUA = Mau(rf"à|ừ|ờ|ok|dạ|vâng|ạ|nhé|nha|nhá|nghen|thôi|đi|vậy|luôn|là|bạn|{_TOI}|anh|chị|ad|với|cho|giúp|hộ|giùm|cái|mức|khoản|của|này|thì|nhầm|khoảng|tầm|chỉ|ghi|để|điền|nhập|trong|vào|thành|"
               r"và|đúng|mỗi|tiền|ơi|cứ|hãy|xin|nào|mà|mới|mới đúng|chứ")
_DONG_TU_SUA = r"đổi|sửa|chỉnh|cập nhật|thay|chuyển|tăng|giảm|nâng|hạ|bớt"
_SUA = Mau(_DONG_TU_SUA)
_DEM_KHI_SUA = Mau(r"thành|lên|xuống|còn|lại|được không|được chứ|được|không|chứ|⁇|sang|tới|đến|bằng|từ")
_PHU_DINH_SUA = Mau(rf"(?:đừng|không|chưa|khỏi)(?: \w+)? (?:{_DONG_TU_SUA})")
_HUY = Mau(r"thôi khỏi|thôi không (?:cần|làm|soạn|viết)(?: nữa)?|không (?:(?:cần|muốn) )?(?:soạn|làm|viết|điền)(?: \w+){0,5} nữa|không (?:cần|muốn) nữa|bỏ đi|bỏ qua|hủy bỏ|hủy|khỏi (?:cần|soạn|làm|viết)|khỏi|dừng lại|dừng|"
           r"đóng thẻ|đóng lại|đóng|để sau|thôi|ngừng|ngưng|không cần")
_DEM_HUY = Mau(rf"à|ừ|ok|dạ|ạ|nhé|nha|đi|vậy|luôn|bạn|{_TOI}|giúp|cho|thẻ|cái|này|nữa|soạn|văn bản|hợp đồng|giấy|bản|đang|điền|ơi|cảm ơn|cám ơn|việc|lại|tính|thì|để")


# ── Đọc câu ───────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class _Ve:
    c: Cau
    m: Optional[re.Match] = None       # chỗ nói tới việc soạn


def _ve(c: Cau) -> list[Cau]:
    s = _TACH._r(c).sub(lambda m: f" | {m.group()} ", c.s)
    return [c.voi(v) for v in s.split("|") if v.replace("⁇", "").strip()]


def _hoi(v: Cau, *, kha_nang: bool) -> bool:
    """Mệnh đề là câu hỏi. `kha_nang`: "bạn soạn giúp được không" không tính là câu hỏi."""
    if kha_nang and (_GIUP.co_trong(v) or _BOT.co_trong(v) or _SOAN_MANH.co_trong(v) or _XIN_MAU.co_trong(v)):
        v = _DUOC_KHONG.bo(_CO_THE.bo(v) if _CO_THE.co_trong(v) and not _HOI_CHU_DE.co_trong(v) and not _TU_HOI.co_trong(v) else v)
    if any(x.co_trong(v) for x in (_TU_HOI, _HOI_CUOI, _HOI_CO_KHONG, _HOI_CHU_DE)):
        return True
    return _HOI_CHAM.co_trong(v) and not (kha_nang and (_GIUP.co_trong(v) or _SOAN_MANH.co_trong(v) or _XIN_MAU.co_trong(v)))


def _nho_soan(v: Cau, co_giup: bool) -> bool:
    """Mệnh đề nhờ soạn thật: có việc soạn, chưa xảy ra, là việc của người viết, không phải câu hỏi."""
    if _HANH_CHINH.co_trong(v):
        return False
    m = next(iter(_Y_SOAN.tim(v)), None)
    if m is None:
        m = next(iter(_XIN_MAU.tim(v)), None) or next(iter(_VAN_BAN_ROI_SOAN.tim(v)), None)
        if m is None or _hoi(v, kha_nang=True):
            return False
        return True
    if _hoi(v, kha_nang=True):
        return False
    truoc, sau = Cau(v.s[:m.start()].rstrip(), v.khong_dau), Cau(v.s[m.end():], v.khong_dau)
    if _KHONG_BIET.co_trong(truoc):
        return co_giup
    if any(x.end() >= len(truoc.s) for x in _DA_KHONG.tim(truoc)):
        return False
    giup = _GIUP.co_trong(v)
    if giup:
        return True
    muon = _Y_MUON.co_trong(truoc)
    if _LAN_TRUOC.co_trong(truoc) or _XONG.co_trong(sau) or _HU.co_trong(sau):
        return False
    if _NGUOI_KHAC.co_trong(truoc):
        return False
    manh = _SOAN_MANH.co_trong(Cau(f" {m.group()} ", v.khong_dau))
    if not manh and _TOI_CUOI.co_trong(truoc) and not muon and not _NHE.co_trong(sau):
        return False                                     # "tôi viết đơn …": đang kể
    return True


@dataclass(frozen=True)
class _Doc:
    """Kết quả đọc của tầng 1."""
    c: Cau
    ve: list[Cau]
    nho: list[Cau]                     # các mệnh đề nhờ soạn thật
    hoi: bool
    gian: bool
    hai_lai: bool                      # một mức lãi ghi trong giấy, một mức trả thật
    ten: list[str]                     # loại nhận ra
    goi_ten: bool                      # nhận ra vì gọi đúng tên văn bản
    ngoai: list[str]
    co_hop_dong: bool                  # mệnh đề nhờ soạn có chữ "hợp đồng"
    nhe: bool                          # muốn có văn bản nhưng không có lời nhờ soạn rõ ràng
    van_ban_khac: bool                 # đơn, công văn, thông báo: không phải loại nào trong danh mục


_HOP_DONG = Mau("hợp đồng|giao kèo")
_VAN_BAN_KHAC = Mau(r"đơn(?! (?:giản|hàng|giá|vị))|công văn|thông báo|thư|văn bản (?:yêu cầu|trả lời|đòi|khiếu nại|đề nghị|phản hồi|thông báo|nhắc)|tờ trình|biên bản họp|phụ lục")


def _khop(c: Cau, *, chi_ten: bool) -> list[tuple[int, int, str, bool]]:
    """[(đầu, cuối, mã, có phải tên văn bản không)], đoạn nằm gọn trong đoạn dài hơn thì bỏ."""
    xs = []
    for t in (*LOAI.values(), *NGOAI.values()):
        if any(x.co_trong(c) for x in t.loai_tru):
            continue
        for ten, ds in ((True, t.ten_van_ban), *(() if chi_ten else ((False, t.tu_khoa),))):
            for x in ds:
                xs += [(m.start(), m.end(), t.ma, ten) for m in x.tim(c)]
    return [x for x in xs if not any((y[0] <= x[0] and x[1] <= y[1] and (y[1] - y[0]) > (x[1] - x[0]) and y[2] != x[2]) for y in xs)]


def _loai(c: Cau) -> tuple[list[str], bool, list[str]]:
    """(loại trong danh mục, có gọi đúng tên văn bản không, loại ngoài phạm vi) của một đoạn chữ."""
    xs = _khop(c, chi_ten=False)
    ten = {x[2] for x in xs if x[3] and x[2] in LOAI}
    ngoai = {x[2] for x in xs if x[2] in NGOAI}
    goi_ten = bool(ten)
    loai = ten or {x[2] for x in xs if x[2] in LOAI}
    bo = set().union(*[LOAI[t].thang if goi_ten else LOAI[t].thang_tu_khoa | LOAI[t].thang for t in loai]) if loai else set()
    loai, ngoai = loai - bo, ngoai - bo
    return [t for t in LOAI if t in loai], goi_ten, [t for t in NGOAI if t in ngoai]


def _muon_co_van_ban(c: Cau, ve: list[Cau]) -> bool:
    """Mức yếu hơn `_nho_soan`: "cần tờ giấy để …", "nhờ bạn cái giấy", "muốn làm hợp đồng mà chưa biết loại nào"."""
    if _HANH_CHINH.co_trong(c) or _KHONG_NHO.co_trong(c) or _LAN_TRUOC.co_trong(c) or _HU.co_trong(c):
        return False
    con = _CHUA_BIET.bo(c)
    if any(_hoi(v, kha_nang=True) for v in _ve(con)):
        return False
    if _CHUA_BIET.co_trong(c) and (_CO_GIAY.co_trong(c) or _SOAN_MANH.co_trong(c)) and (_Y_MUON.co_trong(c) or _GIUP.co_trong(c) or _SOAN_MANH.co_trong(c)):
        return True
    if _SOAN_MANH.co_trong(c) and _CO_GIAY.co_trong(c) and any(_nhe_o(v, _SOAN_MANH) for v in ve):
        return True
    return any(_nhe_o(v, _MUON_CO) for v in ve) or any(_NHA_MUON.co_trong(v) and _giay_tu_soan(v) for v in ve)


def _giay_tu_soan(v: Cau) -> bool:
    """Giấy tờ hai bên tự lập, không phải "giấy ra viện", "văn bản luật …", "giấy tờ nhà"."""
    loai, _, ngoai = _loai(v)
    if loai or ngoai:
        return True
    ms = list(_CO_GIAY.tim(v))
    return not ms or _SAU_GIAY_TRONG.co_trong(Cau(v.s[ms[-1].end():], v.khong_dau))


def _nhe_o(v: Cau, mau: Mau) -> bool:
    m = next(iter(mau.tim(v)), None)
    if m is None or not _giay_tu_soan(v):
        return False
    truoc = Cau(v.s[:m.start()].rstrip(), v.khong_dau)
    return not _NGUOI_KHAC.co_trong(truoc) and not any(x.end() >= len(truoc.s) for x in _DA_KHONG.tim(truoc))


def _hai_lai(c: Cau) -> bool:
    muc = {m.group("so") or "0" for m in _MUC_LAI.tim(c)}
    return len(muc) > 1 and _TRONG_GIAY.co_trong(c) and _TRA_THAT.co_trong(c) and not _BI_HAI.co_trong(c)


def _doc(c: Cau) -> _Doc:
    ve = _ve(c)
    co_giup = _GIUP.co_trong(c)
    nho = [v for v in ve if _nho_soan(v, co_giup)]
    if not nho and any(_LAM_GIUP.co_trong(v) and not _hoi(v, kha_nang=True) and not _HANH_CHINH.co_trong(c) for v in ve):
        # "hợp đồng vay 50 triệu, soạn giúp": tên văn bản ở mệnh đề khác
        nho = [v for v in ve if _DE_CO.co_trong(v) and not _hoi(v, kha_nang=False) and not _Y_SOAN.co_trong(v)
               and not _LAN_TRUOC.co_trong(v) and not _HU.co_trong(v) and not _NGUOI_KHAC.co_trong(v)]
    # "làm hợp đồng vay, có cần công chứng không": mệnh đề kia là câu hỏi, mệnh đề này không có lời nhờ → cả câu là câu hỏi
    if nho and any(_hoi(v, kha_nang=True) for v in ve) and not any(_GIUP.co_trong(c) or _SOAN_MANH.co_trong(v) or _XIN_MAU.co_trong(v) or _Y_MUON.co_trong(v) for v in nho):
        nho = []
    doan = c.voi(" | ".join(v.s for v in nho)) if nho else c
    loai, goi_ten, ngoai = _loai(doan)
    khac = bool(nho) and _VAN_BAN_KHAC.co_trong(doan) and not goi_ten
    if nho and not goi_ten and not ngoai and not khac:   # mệnh đề nhờ soạn không nêu tên văn bản: xem cả câu
        loai2, ten2, ngoai2 = _loai(c)
        if not loai:
            loai, goi_ten, ngoai = loai2, ten2, ngoai2
    if khac:
        loai = []
    # "làm giấy …" mà không ra loại nào, không có lời nhờ: thường là thủ tục hành chính, không phải nhờ soạn
    if nho and not loai and not ngoai and not khac and not (co_giup or any(_SOAN_MANH.co_trong(v) or _XIN_MAU.co_trong(v) or _HOP_DONG.co_trong(v) for v in nho)):
        nho = []
    nhe = not nho and _muon_co_van_ban(c, ve)
    that = _THAT_RA.bo(c) if _DINH_CHINH.co_trong(c) else c
    return _Doc(c=c, ve=ve, nho=nho, nhe=nhe, hoi=any(_hoi(v, kha_nang=False) for v in ve), gian=_GIAN.co_trong(that), hai_lai=_hai_lai(that), ten=loai, goi_ten=goi_ten, ngoai=ngoai,
                co_hop_dong=any(_HOP_DONG.co_trong(v) for v in nho), van_ban_khac=khac)


# ── Thẻ điền đang mở ──────────────────────────────────────────────────────────
def _muon_huy(c: Cau, loai: Loai) -> bool:
    if not _HUY.co_trong(c) or _HOI_CHAM.co_trong(c):
        return False
    con = c
    for x in loai.ten_van_ban:
        con = x.bo(con)
    return not _DEM_HUY.bo(_HUY.bo(con)).tu


_PHU_DINH_GIA_TRI = Mau(r"(?:chứ )?không phải(?: (?:là|mức|số))?$")


def _bo_gia_tri_cu(c: Cau) -> Cau:
    """"không phải 60 triệu, 80 triệu mới đúng": bỏ giá trị bị phủ định, chỉ còn giá trị mới."""
    s = c.s
    for g in reversed(gia_tri.tim(c)):
        truoc = Cau(s[:g.dau].rstrip(), c.khong_dau)
        m = next(iter(_PHU_DINH_GIA_TRI.tim(truoc)), None)
        if m:
            s = s[:m.start()] + " " + s[g.cuoi:]
    return c.voi(s)


def _yeu_cau_sua(c: Cau, loai: Loai) -> Optional[KetQua]:
    moi = _bo_gia_tri_cu(c)
    kq = _sua_mot_cau(moi, loai)
    if kq or _LUAT.co_trong(c) or _KHONG_NHO.co_trong(c) or _LAN_TRUOC.co_trong(c) or _HU.co_trong(c) or any(_hoi(v, kha_nang=False) for v in _ve(c)):
        return kq
    dau, *sau = _ve(moi) or [moi]                          # "thời hạn 18 tháng nhé, 12 tháng nó trả không kịp": mệnh đề sau là lý do
    kq = _sua_mot_cau(dau, loai) if sau and any(Mau(g).co_trong(dau) for t in loai.truong for g in t.ten_goi) else None
    return replace(kq, can_xac_nhan=True) if kq else None


def _sua_mot_cau(c: Cau, loai: Loai) -> Optional[KetQua]:
    """Bỏ giá trị, tên trường, động từ sửa và từ đệm ra; còn lại gì thì chỉ hỏi lại khi động từ sửa đi liền tên trường."""
    gia = gia_tri.tim(c)
    goi_y = gia_tri.goi_y(c, loai)
    if not goi_y or _LUAT.co_trong(c) or _PHU_DINH_SUA.co_trong(c):
        return None
    if any(g.so == "" for g in gia) or len(gia) > len(goi_y):          # có con số không hiểu hoặc không thuộc ô nào
        return None
    if _TU_HOI.co_trong(c):
        return None
    s = c.s
    for g in reversed(gia):
        s = s[:g.dau] + " ¤ " + s[g.cuoi:]
    con = Cau(s, c.khong_dau)
    truong = [t for t in loai.truong if t.id in goi_y]
    ten_goi = "|".join(sorted((g for t in truong for g in t.ten_goi), key=len, reverse=True))
    lien = Mau(rf"(?:{_DONG_TU_SUA}|ghi|để|điền|nhập)(?: (?:lại|cái|mức|giúp|hộ|cho|{_TOI}))* (?:{ten_goi})|(?:{ten_goi})(?: (?:cần|phải|xin|nhờ|cho|{_TOI}))* (?:{_DONG_TU_SUA}) (?:thành|lên|xuống|còn|lại|sang)")
    m_sua = next(iter(_SUA.tim(con)), None)
    m_lien = next(iter(lien.tim(con)), None)
    co_sua = m_sua is not None or m_lien is not None
    con_lai = con
    for t in truong:
        for g in sorted((*t.ten_goi, *t.dong_tu_goi), key=len, reverse=True):
            con_lai = Mau(g).bo(con_lai)
    if m_sua:
        con_lai = _DEM_KHI_SUA.bo(_SUA.bo(con_lai))
    con_lai = _DEM_SUA.bo(con_lai)
    if not [w for w in con_lai.tu if w != "¤"]:
        # không có động từ sửa thì dấu hỏi, "được không" vẫn là hỏi
        return None if (not m_sua and _HOI_CHAM.co_trong(c)) else KetQua("cap_nhat", loai.ma, goi_y=goi_y)
    if not (co_sua and m_lien):
        return None
    truoc = Cau(con.s[:m_lien.start()] + " ", c.khong_dau)
    if _NGUOI_KHAC.co_trong(truoc) or _LAN_TRUOC.co_trong(c) or any(x.end() >= len(truoc.s.rstrip()) for x in _DA_KHONG.tim(truoc)):
        return None                                       # "chủ nhà đòi tăng giá thuê": chuyện đang kể
    if _hoi(_DUOC_KHONG.bo(c), kha_nang=False):
        return None
    return KetQua("cap_nhat", loai.ma, goi_y=goi_y, can_xac_nhan=True)


def _giong_sua(c: Cau, loai: Loai) -> bool:
    """Câu dạng sửa ô: nhắc tới giá trị hoặc tên trường, không phải câu hỏi."""
    if any(_hoi(v, kha_nang=False) for v in _ve(c)):
        return False
    return bool(gia_tri.tim(c)) or any(Mau(g).co_trong(c) for t in loai.truong for g in t.ten_goi)


# ── Thẻ làm rõ đang mở: người dùng gõ chữ thay vì bấm ─────────────────────────
def _tra_loi_lam_ro(c: Cau, the: The, d: _Doc) -> Optional[KetQua]:
    """None: không phải trả lời cho câu đang hỏi. Tin nhắn dài hoặc là câu hỏi thì để chat thường xử lý."""
    if d.hoi or len(c.tu) > 12:
        return None
    ung = [t for t in the.ung_vien if t in LOAI or t in NGOAI]
    trung = [t for t in d.ten if t in ung]
    hoi = next((LOAI[t].hoi for t in ung if t in LOAI and LOAI[t].hoi and {x.loai for x in LOAI[t].hoi.lua_chon} >= set(ung)), None)
    if not trung and hoi:
        dai: dict[str, int] = {}
        for x in hoi.lua_chon:
            k = max((m.end() - m.start() for m in x.tra_loi.tim(c)), default=0)
            if k:
                dai[x.loai] = max(k, dai.get(x.loai, 0))
        # "chưa đưa": có cả "chưa" và "đưa rồi" không; lấy câu trả lời khớp dài nhất, bằng nhau thì chưa rõ
        cao = [t for t, k in dai.items() if k == max(dai.values())]
        trung = cao if len(cao) == 1 else []
        if len(dai) > 1 and _Y_CHUA.co_trong(c):
            trung = [x.loai for x in hoi.lua_chon if x.tra_loi.co.pattern.find("chưa") >= 0][:1]
    if len(trung) == 1:
        return _ra_loai(c, d, trung[0]) if trung[0] in LOAI else KetQua("ngoai_pham_vi", trung[0])
    if the.luot >= 2:
        return KetQua("lam_ro", cau_hoi=HOI_CHUNG, luot=2)
    if hoi:
        return KetQua("lam_ro", cau_hoi=hoi.cau_hoi, lua_chon=hoi.lua_chon, luot=2)
    return KetQua("lam_ro", cau_hoi=HOI_CHUNG, lua_chon=_chon(ung), luot=2)


_Y_CHUA = Mau("chưa")


# ── Dựng kết quả ──────────────────────────────────────────────────────────────
def _ra_loai(c: Cau, d: _Doc, ma: str) -> KetQua:
    t = LOAI[ma]
    vt = doan_vai_tro(c, ma)
    return KetQua("ro", ma, vai_tro=vt if vt in t.vai_tro else None, goi_y=gia_tri.goi_y(c, t))


def _bo_ngo(c: Cau, d: _Doc, t: Loai) -> bool:
    """Câu phân biệt của loại còn bỏ ngỏ không. Gọi đúng tên văn bản, hoặc nói "hợp đồng", thì hết, trừ khi có `ro_khi` chưa thoả."""
    if not t.hoi:
        return False
    if t.hoi.ro_khi:
        return not any(x.co_trong(c) for x in t.hoi.ro_khi)
    return not (d.goi_ten or d.co_hop_dong)


def _chon(ma: list[str]) -> tuple[LuaChon, ...]:
    return tuple(LuaChon({**LOAI, **NGOAI}[x].ten.capitalize(), x) for x in ma)


def _hoi_chung_cho(ma: list[str]) -> Optional[Hoi]:
    """Câu phân biệt đã khai mà các lựa chọn phủ hết các loại đang lẫn."""
    return next((LOAI[t].hoi for t in ma if LOAI[t].hoi and {x.loai for x in LOAI[t].hoi.lua_chon} >= set(ma)), None)


def _mot_loai(c: Cau, d: _Doc, ma: str) -> KetQua:
    t = LOAI[ma]
    if _bo_ngo(c, d, t):
        return KetQua("lam_ro", cau_hoi=t.hoi.cau_hoi, lua_chon=t.hoi.lua_chon)
    if not d.goi_ten:                                     # chỉ đoán loại qua từ khoá: người dùng xác nhận trước
        return KetQua("lam_ro", cau_hoi=HOI_CHUNG, lua_chon=(LuaChon(SOAN.format(ten=t.ten), ma), KHAC))
    return _ra_loai(c, d, ma)


def _soan_hay_hoi(c: Cau, ma: list[str], *, goi_ten: bool) -> KetQua:
    """Chỉ nêu tên loại hoặc dự định: [Soạn …] / [Tìm hiểu quy định]. Loại còn câu phân biệt thì hỏi luôn câu đó."""
    if len(ma) != 1:
        hoi = _hoi_chung_cho(ma) if ma else None
        return KetQua("lam_ro", cau_hoi=hoi.cau_hoi if hoi else HOI_CHUNG, lua_chon=(*(hoi.lua_chon if hoi else _chon(ma)), TIM_HIEU) if ma else ())
    t = LOAI[ma[0]]
    ro = t.hoi is None or (any(x.co_trong(c) for x in t.hoi.ro_khi) if t.hoi.ro_khi else goi_ten or not _DE_CO.co_trong(c))
    if ro:
        return KetQua("lam_ro", cau_hoi=HOI_Y, lua_chon=(LuaChon(SOAN.format(ten=t.ten), t.ma), TIM_HIEU))
    return KetQua("lam_ro", cau_hoi=t.hoi.cau_hoi, lua_chon=(*t.hoi.lua_chon, TIM_HIEU))


def _sau_ten(c: Cau, ma: str) -> bool:
    cuoi = max((m.end() for x in (*LOAI[ma].ten_van_ban, _GIAY_VAY) for m in x.tim(c)), default=0)
    return bool(cuoi) and _SAU_GIAY.co_trong(Cau(c.s[cuoi:], c.khong_dau))


def _chi_neu_ten(d: _Doc) -> bool:
    if d.nho or not d.ten or d.ngoai:
        return False
    c = d.c
    if _GIAY_GI.co_trong(c) and _DU_DINH.co_trong(c) and not _Y_KHAC.co_trong(c):
        return True                                       # "tôi sắp thuê nhà, làm giấy gì trước": hỏi nên soạn loại nào
    if d.hoi:
        return False
    con = c
    if d.goi_ten or _DE_CO.co_trong(c):
        for x in (*LOAI[d.ten[0]].ten_van_ban, *LOAI[d.ten[0]].tu_khoa):
            con = x.bo(con)
        if not _LUOT_TRONG.bo(con).tu:
            return True
        # "giấy cọc xe máy", "hợp đồng vay tiền giữa anh em": tên văn bản đứng đầu, không kể chuyện gì
        dau = next(iter(_DE_CO.tim(c)), None)
        if (d.goi_ten or _GIAY_VAY.co_trong(c)) and dau and not c.s[:dau.start()].strip(" |") and len(c.tu) <= 12 and not _KE.co_trong(c) and _sau_ten(c, d.ten[0]):
            return True
    if _MAI_NAY.co_trong(c) and len(d.ve) == 1 and not _KE.co_trong(c):
        return True
    if not _DU_DINH.co_trong(c) or _Y_KHAC.co_trong(c) or _LAN_TRUOC.co_trong(c) or _XONG.co_trong(c):
        return False
    ve = [v for v in d.ve if not _DU_DINH.co_trong(v)]     # mệnh đề còn lại chỉ được là điều kiện ("lãi 1%", "6 tháng")
    for v in ve:
        s = v.s
        for g in reversed(gia_tri.tim(v)):
            s = s[:g.dau] + " " + s[g.cuoi:]
        r = v.voi(s)
        for t in (LOAI[x] for x in d.ten):
            for g in sorted((g for o in t.truong for g in (*o.ten_goi, *o.dong_tu_goi)), key=len, reverse=True):
                r = Mau(g).bo(r)
        if _DEM_SUA.bo(_LUOT_TRONG.bo(r)).tu:
            return False
    return True


_TIEN_RIENG = re.compile("thuê|vay|cọc")              # "tiền thuê" chỉ rõ loại, "số tiền" thì không


def _hoi_dap(d: _Doc, dien: Optional[Loai] = None) -> KetQua:
    if not d.ten and not d.ngoai and dien and d.hoi and any(Mau(g).co_trong(d.c) for t in dien.truong for g in t.ten_goi if t.kieu != "tien" or _TIEN_RIENG.search(g)):
        return KetQua("hoi_dap", dien.ma)                 # "lãi 2%/tháng có vượt mức không" khi đang điền hợp đồng vay
    return KetQua("hoi_dap", d.ten[0]) if len(d.ten) == 1 and not d.ngoai else KetQua("khong")


def xet(cau: str, the: Optional[The] = None, *, chat_co_hop_dong: bool = False,
        tang_2: Optional[Callable[[str, list[str]], Any]] = None) -> KetQua:
    """`tang_2(cau, ung_vien)` trả llm.TraLoi hoặc None khi không dùng được; không truyền thì chỉ có tầng 1."""
    c = chuan(cau)
    d = _doc(c)
    kq = _quyet_dinh(cau, c, d, the, chat_co_hop_dong, tang_2)
    if kq.nhanh not in ("khong", "hoi_dap") or kq.goi_llm or tang_2 is None or chat_co_hop_dong or not _can_luoi_do(c, d):
        return kq
    tl = tang_2(cau, d.ten)
    if tl and tl.y_dinh != "hoi":
        moi = _theo_tang_2(c, d, tl, KetQua("lam_ro", cau_hoi=HOI_CHUNG, lua_chon=(*_chon(d.ten), KHAC) if d.ten else ()))
        if moi.lua_chon and KHAC not in moi.lua_chon:      # loại chỉ do LLM đoán từ câu nói vòng: luôn có lối ra
            moi = replace(moi, lua_chon=(*moi.lua_chon, KHAC))
        if moi.nhanh in ("lam_ro", "ngoai_pham_vi"):
            return replace(moi, goi_llm=1)
    return replace(kq, goi_llm=1)


def _can_luoi_do(c: Cau, d: _Doc) -> bool:
    """Tầng 1 coi là chat thường nhưng câu có thể là nhờ soạn nói vòng: hỏi LLM. Câu hỏi và câu có dấu hiệu gian thì không."""
    if d.hoi or d.gian or d.hai_lai or not _LUOI_GIAY.co_trong(c) or _HANH_CHINH.co_trong(c) or _LAN_TRUOC.co_trong(c) or _HU.co_trong(c):
        return False
    return any(_nho_cua_minh(v, m) for v in d.ve for m in _LUOI_NHO.tim(v))


def _nho_cua_minh(v: Cau, m: re.Match) -> bool:
    """"giúp", "viết", "cần"… là lời của người viết, không phải việc đã xảy ra hay việc của người khác."""
    truoc = Cau(v.s[:m.start()].rstrip(), v.khong_dau)
    if m.group() in ("viết", "làm", "viet", "lam") and _TOI_CUOI.co_trong(truoc) and not _Y_MUON.co_trong(truoc):
        return False                                     # "tôi viết đơn …": đang kể, như `_nho_soan`
    return not _NGUOI_KHAC.co_trong(truoc) and not any(x.end() >= len(truoc.s) for x in _DA_KHONG.tim(truoc))


def _quyet_dinh(cau: str, c: Cau, d: _Doc, the: Optional[The], chat_co_hop_dong: bool, tang_2: Optional[Callable[[str, list[str]], Any]]) -> KetQua:
    """Bảng quyết định ở 03-thiet-ke.md mục 3, xét từ trên xuống."""
    dien = LOAI[the.loai] if the and the.the == "dien" else None

    if the and _muon_huy(c, LOAI[the.loai] if the.loai else LOAI["vay"]):
        return KetQua("huy", the.loai)
    if d.gian and (d.nho or d.nhe or (dien and _giong_sua(c, dien))):
        return KetQua("tu_choi")
    if d.hai_lai and not d.van_ban_khac and (d.nho or d.nhe or (dien and _giong_sua(c, dien)) or any(_LAM_GIUP.co_trong(v) and not _hoi(v, kha_nang=True) for v in d.ve)):
        return KetQua("tu_choi")
    if (d.nho or d.nhe) and d.ngoai:
        return KetQua("ngoai_pham_vi", d.ngoai[0])
    if not d.nho and d.hoi and (d.gian or d.ngoai):
        return KetQua("khong")
    if dien and not (d.nho and d.ten):
        sua = _yeu_cau_sua(c, dien)
        if sua:
            return sua
    if the and the.the == "lam_ro" and not d.nho:
        kq = _tra_loi_lam_ro(c, the, d)
        if kq:
            return kq
    if chat_co_hop_dong and not (d.ten and (d.goi_ten or d.co_hop_dong)):
        return _hoi_dap(d, dien) if not d.nho else KetQua("khong")
    if d.nhe:
        return _soan_hay_hoi(c, d.ten, goi_ten=d.goi_ten)
    if not d.nho:
        return _soan_hay_hoi(c, d.ten if not _GIAY_GI.co_trong(c) else _kem_cap(d.ten), goi_ten=d.goi_ten and not _GIAY_GI.co_trong(c)) if _chi_neu_ten(d) else _hoi_dap(d, dien)

    # Muốn soạn thật
    if len(d.ten) == 1:
        return _mot_loai(c, d, d.ten[0])
    if d.ten:
        hoi = _hoi_chung_cho(d.ten)
        if hoi:                                           # người viết đặc tả đã khai câu phân biệt: hỏi luôn, không cần LLM
            return KetQua("lam_ro", cau_hoi=hoi.cau_hoi, lua_chon=hoi.lua_chon)
    chua_ro = KetQua("lam_ro", cau_hoi=HOI_CHUNG, lua_chon=(*_chon(d.ten), KHAC) if d.ten else ())
    if tang_2 is None or _chi_xin_van_ban(d):
        return chua_ro
    tl = tang_2(cau, d.ten)
    return replace(_theo_tang_2(c, d, tl, chua_ro) if tl else chua_ro, goi_llm=1)


def _kem_cap(ma: list[str]) -> list[str]:
    """Hỏi "làm giấy gì": đưa cả các loại hay đi cùng."""
    hoi = LOAI[ma[0]].hoi if len(ma) == 1 else None
    return list(dict.fromkeys(x.loai for x in hoi.lua_chon if x.loai in LOAI)) if hoi else ma


def _chi_xin_van_ban(d: _Doc) -> bool:
    """"tôi muốn soạn hợp đồng": không còn chi tiết nào để LLM đoán, hỏi luôn."""
    return not d.ten and all(not _LUOT_TRONG.bo(v).tu for v in d.ve)


def _theo_tang_2(c: Cau, d: _Doc, tl: Any, chua_ro: KetQua) -> KetQua:
    """LLM chỉ đưa ứng viên; nhánh do code quyết định như với từ khoá của tầng 1."""
    if tl.y_dinh == "hoi":
        return KetQua("hoi_dap", tl.loai[0]) if len(tl.loai) == 1 else KetQua("khong")
    if tl.ngoai_pham_vi and not tl.loai:
        return KetQua("ngoai_pham_vi", tl.ngoai_pham_vi)
    loai = [t for t in tl.loai if not d.ten or t in d.ten]
    if tl.y_dinh == "khong_ro":
        return _soan_hay_hoi(c, loai, goi_ten=False)
    if len(loai) != 1 or tl.ngoai_pham_vi:
        if len(loai) > 1:
            hoi = _hoi_chung_cho(loai)
            return KetQua("lam_ro", cau_hoi=hoi.cau_hoi, lua_chon=hoi.lua_chon) if hoi else KetQua("lam_ro", cau_hoi=HOI_CHUNG, lua_chon=(*_chon(loai), KHAC))
        return chua_ro
    if d.ten or d.van_ban_khac:                           # tầng 1 thấy nhiều loại, hoặc là đơn/công văn: người dùng phải chọn
        return KetQua("lam_ro", cau_hoi=HOI_CHUNG, lua_chon=(*_chon(d.ten or loai), KHAC))
    return _mot_loai(c, replace(d, goi_ten=False), loai[0])      # goi_ten=False: LLM đoán ra loại thì luôn hỏi lại
