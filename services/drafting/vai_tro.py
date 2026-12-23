"""Đoán người viết là bên nào. Không chắc thì None: thẻ điền bắt chọn, không hỏi thêm lượt."""
from __future__ import annotations

from typing import Optional

from .chuan import Cau, Mau

_TOI = r"tôi|tui|mình|tớ|em|cháu|con"
_TOI_CHAC = r"tôi|tui|mình|tớ"
_NGUOI = (r"(?:con|cháu|mẹ|má|bố|ba|cha|vợ|chồng|anh|chị|em|bà|ông|cô|dì|chú|cậu|bác|bạn|đứa|thằng|người|khách|sinh viên|hàng xóm|đồng nghiệp|nó|họ|hắn)"
          r"(?: (?:trai|gái|ruột|họ|bè|nhà|quen|yêu|thân|dâu|rể|nội|ngoại|ta|ấy|khác))*(?: (?:của )?(?:tôi|tui|mình|tớ|em))?")
_KHONG_TEN = r"(?!xin|hỏi|hợp|đồng|mẫu|giấy|làm|soạn|viết|vay|mượn|thuê|là|để|tiền)"
_TU_BAN = rf"(?<!cho )(?<!bạn )(?<!anh )(?<!chị )(?<!em )(?<!mẹ )(?<!bố )(?<!ba )(?<!vợ )(?<!chồng )(?<!của )(?<!trai )(?<!gái )(?<!họ )(?<!con )(?<!cho bạn )(?:{_TOI_CHAC})"


def _tien(dt: str) -> tuple[Mau, Mau]:
    """(người viết là bên đưa tiền, là bên nhận tiền)."""
    dua = Mau(rf"cho (?:{_NGUOI}|(?:{_KHONG_TEN}\w+ ){{0,3}}{_KHONG_TEN}\w+) (?:vay|mượn)(?! (?:của|từ))|cho (?:vay|mượn)|(?:{_NGUOI}|\w+) (?:còn |đang |đã )?(?:{dt})(?: tiền)? (?:của )?(?:{_TOI_CHAC})(?! (?:là|cần|muốn))|"
              rf"(?:bạn|anh|chị|em|cô|chú|bác|cậu|người|thằng|đứa)(?: \w+)? (?:{_TOI_CHAC}) (?:còn |đang |đã )?(?:{dt})(?! (?:của|từ))")
    nhan = Mau(rf"cho (?:{_TOI_CHAC}) (?:vay|mượn)|{_TU_BAN}(?: (?:đang|cần|muốn|sắp|đi|có|còn|định|đã|mới|tính))* (?:{dt})|(?:{dt})(?: tiền)?(?: \w+)? (?:của|từ) (?!tôi|tui|mình)")
    return dua, nhan


_VAY = _tien("vay|mượn")
_NO = _tien("vay|mượn|nợ|thiếu")
_RIENG: dict[str, tuple[tuple[str, Mau], ...]] = {
    # khai thẳng, xét trước
    "vay": (("ben_cho_vay", Mau(rf"(?:{_TOI})(?: \w+)? (?:là )?(?:người|bên) cho vay|(?:{_TOI}) là chủ nợ")), ("ben_vay", Mau(rf"(?:{_TOI})(?: \w+)? (?:là )?(?:người|bên) (?:đi )?vay"))),
    "xac_nhan_no": (("ben_cho_vay", Mau(rf"(?:{_TOI}) (?:là )?(?:người|bên) cho vay|(?:{_TOI}) là chủ nợ")), ("ben_vay", Mau(rf"(?:{_TOI}) (?:là )?(?:người|bên) (?:đi )?(?:vay|nợ)"))),
    "thue_nha": (("ben_cho_thue", Mau(rf"(?:{_TOI}) (?:là |làm )?(?:chủ (?:nhà|trọ|phòng)|(?:người|bên) cho thuê)")), ("ben_thue", Mau(rf"(?:{_TOI}) (?:là )?(?:người|bên|khách) (?:đi )?thuê"))),
    "dat_coc": (("ben_nhan_dat_coc", Mau(rf"(?:{_TOI}) (?:là )?(?:người|bên) (?:nhận|bán|cho thuê)")), ("ben_dat_coc", Mau(rf"(?:{_TOI}) (?:là )?(?:người|bên) (?:đặt|mua|thuê)"))),
    "mua_ban": (("ben_ban", Mau(rf"(?:{_TOI}) (?:là )?(?:người|bên) bán")), ("ben_mua", Mau(rf"(?:{_TOI}) (?:là )?(?:người|bên) mua"))),
    "ban_xe": (("ben_ban", Mau(rf"(?:{_TOI}) (?:là )?(?:người|bên) bán")), ("ben_mua", Mau(rf"(?:{_TOI}) (?:là )?(?:người|bên) mua"))),
}
_SUY: dict[str, tuple[tuple[str, Mau], ...]] = {
    "vay": (("ben_cho_vay", _VAY[0]), ("ben_vay", _VAY[1])),
    "xac_nhan_no": (("ben_cho_vay", _NO[0]), ("ben_vay", _NO[1])),
    "thue_nha": (
        ("ben_cho_thue", Mau(rf"cho (?:{_NGUOI} )?thuê|cho (?:{_KHONG_TEN}\w+ ){{1,3}}thuê|(?:{_NGUOI}) thuê (?:nhà|phòng|trọ)(?: \w+){{0,2}} (?:của )?(?:{_TOI_CHAC})|khách (?:thuê )?(?:mới|vào)")),
        ("ben_thue", Mau(rf"cho (?:{_TOI_CHAC}) thuê|{_TU_BAN}(?: (?:đang|cần|muốn|sắp|đi|định|mới|tính))* thuê|đi thuê|thuê(?: \w+){{0,3}} của"))),
    "dat_coc": (
        ("ben_nhan_dat_coc", Mau(rf"nhận (?:tiền )?(?:đặt )?cọc|(?:khách|họ|nó|người ta|người mua|bên mua|người thuê)(?: \w+){{0,2}} (?:đặt|đưa|chuyển|giao) (?:tiền )?cọc|cọc (?:để )?(?:bán|cho thuê)")),
        ("ben_dat_coc", Mau(rf"cọc(?: tiền)?(?: để)?(?: giữ chỗ)? (?:mua|thuê)|{_TU_BAN}(?: (?:đang|cần|muốn|sắp|định|đã|mới))* (?:đặt|đưa|chuyển|giao|xuống|bỏ) (?:tiền )?(?:trước )?cọc"))),
    "mua_ban": (("ben_ban", Mau(rf"(?<!mua )(?<!người )(?<!bên )(?<!của )bán(?! (?:cho (?:{_TOI_CHAC})))")), ("ben_mua", Mau(rf"(?<!người )(?<!bên )mua(?! bán)|bán cho (?:{_TOI_CHAC})"))),
    "dich_vu": (
        ("ben_su_dung_dich_vu", Mau(rf"(?<!làm )thuê(?: \w+){{0,3}} (?:thợ|người|bạn|bên|đội|thiết kế|chụp|quay|làm|sửa|viết|dạy|gia sư)|{_TU_BAN}(?: \w+)? thuê")),
        ("ben_cung_ung_dich_vu", Mau(rf"cho (?:khách|bên|một khách|một bên|người ta)|{_TU_BAN}(?: (?:đang|sẽ|sắp))* (?:nhận|làm|thiết kế|chụp|quay|dạy|sửa|viết)(?: \w+){{0,4}} (?:cho|thuê)|nhận (?:làm|thiết kế|chụp|quay|dạy|sửa|viết)"))),
    "uy_quyen_don_gian": (
        ("ben_duoc_uy_quyen", Mau(rf"ủy quyền(?: \w+){{0,3}} cho (?:{_TOI_CHAC})|(?:thay|giúp|hộ) (?:cho )?(?:mẹ|má|bố|ba|cha|ông|bà|vợ|chồng)")),
        ("ben_uy_quyen", Mau(rf"ủy quyền (?:cho|nhờ) (?!(?:{_TOI_CHAC})(?!\w))\w+|(?:thay|giúp|hộ) (?:cho )?(?:{_TOI_CHAC})|ủy quyền(?: \w+){{0,3}} (?:nhận|nộp|lấy|làm) (?:hộ|giúp|thay)|{_TU_BAN}(?: (?:đang|cần|muốn|sắp|định))* ủy quyền"))),
}
_SUY["ban_xe"] = _SUY["mua_ban"]


def doan(c: Cau, ma: str) -> Optional[str]:
    for vt, x in _RIENG.get(ma, ()):
        if x.co_trong(c):
            return vt
    ra = {vt for vt, x in _SUY.get(ma, ()) if x.co_trong(c)}
    return next(iter(ra)) if len(ra) == 1 else None
