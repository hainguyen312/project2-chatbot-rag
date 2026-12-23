"""Đoán người viết là bên nào. Chọn ngược là đảo quyền lợi nên không chắc thì None: thẻ điền bắt chọn, không hỏi thêm lượt.

Xét ba lớp, lớp trên có kết quả thì không xuống lớp dưới; trong một lớp mà hai bên cùng khớp thì None:
1. tự nhận: "tôi là bên thuê"; 2. người viết gắn trực tiếp với hành động: "tôi vay", "bán cho tôi", "nợ tôi";
3. cách gọi văn bản: "giấy bán xe", "hợp đồng cho vay". Lớp 3 bỏ khi câu nói tới người thứ ba ("giữa bố tôi và chú tôi").
Câu gõ không dấu chỉ xét lớp 1: "bán"/"bạn", "mượn"/"muốn" trùng chữ.
"""
from __future__ import annotations

from typing import Optional

from .chuan import Cau, Mau

_T = r"(?:tôi|tui|mình|tớ)"
_NGUOI_NHA = r"(?:con|cháu|mẹ|má|bố|ba|cha|vợ|chồng|anh|chị|em|bà|ông|cô|dì|chú|cậu|bác|bạn|đứa|thằng|người)"
_THAN = rf"{_NGUOI_NHA}(?: (?:trai|gái|ruột|họ|bè|nhà|quen|yêu|thân|dâu|rể|nội|ngoại|bạn|em|cháu))*"
# chủ ngữ là người viết: đầu mệnh đề hoặc sau "để"; "em", "con" chỉ khi không phải "em tôi", "em gái"
_CHU = (rf"(?:(?:^|\|)(?: (?:để|giờ|hiện|nay|vì|do|là|hôm nay|còn))*|để) (?:(?:vợ chồng |nhà |bên )?{_T}|em|con|cháu)(?! (?:{_T}|trai|gái|họ|ruột|dâu|rể|ấy|ta|út))"
        r"(?: (?:đang|cần|muốn|sắp|đi|có|còn|định|đã|mới|tính|sẽ|chuẩn bị|phải|vừa|cũng|là người))*")
_GIAY = r"hợp đồng|giấy|giấy tờ|mẫu|đơn|bản|tờ|văn bản"
_CHO_NGUOI = rf"cho (?!{_T} )(?:(?!(?:{_GIAY}|{_T} (?:hợp|giấy)) )\w+ ){{0,4}}"
_VIEC_DV = r"nhận|thiết kế|chụp|quay|dựng|dạy|sửa|sơn|viết|dịch|trang trí|trang điểm|nấu|vẽ|lập trình"


def _la(ten: str) -> Mau:
    return Mau(rf"(?<!mẹ )(?<!bố )(?<!ba )(?<!bạn )(?<!anh )(?<!chị )(?<!em )(?<!chồng )(?<!vợ )(?:{_T}|em|con)(?: (?:là|làm|đứng|ở))+ (?:{ten})")


def _tien(dt: str) -> tuple[Mau, Mau]:
    dua = Mau(rf"{_CHU} {_CHO_NGUOI}(?:vay|mượn)|(?:{dt})(?: tiền| nợ)?(?: của)? {_T}(?! (?:là|cần|muốn))")
    nhan = Mau(rf"cho {_T} (?:vay|mượn)|{_CHU} (?:{dt})")
    return dua, nhan


_BAN = Mau(rf"{_CHU} (?:bán|thanh lý)|mua(?: \w+){{0,4}} (?<!bạn )của {_T}")
_MUA = Mau(rf"{_CHU} mua|(?:bán|để)(?: \w+){{0,4}} cho {_T}")
_VAY, _NO = _tien("vay|mượn"), _tien("vay|mượn|nợ|thiếu")
_Cap = tuple[tuple[str, Mau], ...]

_TU_NHAN: dict[str, _Cap] = {
    "vay": (("ben_cho_vay", _la("(?:người|bên) (?:đưa tiền )?cho (?:vay|mượn)|chủ nợ|(?:người|bên) đưa tiền")), ("ben_vay", _la("(?:người|bên) (?:đi )?(?:vay|mượn|nhận tiền)"))),
    "thue_nha": (("ben_cho_thue", _la("chủ(?: nhà| trọ| phòng)?|(?:người|bên) cho thuê")), ("ben_thue", _la("(?:người|bên|khách) (?:đi )?thuê"))),
    "dat_coc": (("ben_nhan_dat_coc", _la("(?:người|bên) (?:nhận|bán|cho thuê)")), ("ben_dat_coc", _la("(?:người|bên) (?:đặt|đưa|mua|thuê)"))),
    "mua_ban": (("ben_ban", _la("(?:người|bên) bán")), ("ben_mua", _la("(?:người|bên) mua"))),
    "dich_vu": (("ben_su_dung_dich_vu", _la("(?:người|bên|khách) (?:đi )?(?:thuê|sử dụng|trả tiền)|khách hàng")), ("ben_cung_ung_dich_vu", _la("(?:người|bên|thợ) (?:nhận|làm|cung cấp|cung ứng|được thuê)"))),
    "uy_quyen_don_gian": (("ben_duoc_uy_quyen", _la("(?:người|bên) (?:được|nhận) ủy quyền")), ("ben_uy_quyen", _la("(?:người|bên) ủy quyền"))),
}
_TU_NHAN["xac_nhan_no"] = (_TU_NHAN["vay"][0], ("ben_vay", _la("(?:người|bên) (?:đi )?(?:vay|mượn|nợ|thiếu|nhận tiền)")))
_TU_NHAN["ban_xe"] = _TU_NHAN["mua_ban"]

_LAM: dict[str, _Cap] = {
    "vay": (("ben_cho_vay", _VAY[0]), ("ben_vay", _VAY[1])),
    "xac_nhan_no": (("ben_cho_vay", _NO[0]), ("ben_vay", _NO[1])),
    "thue_nha": (("ben_cho_thue", Mau(rf"{_CHU} {_CHO_NGUOI}thuê|thuê(?: \w+){{0,3}} (?<!bạn )của {_T}")), ("ben_thue", Mau(rf"cho {_T} thuê|{_CHU} thuê"))),
    "dat_coc": (("ben_nhan_dat_coc", Mau(rf"cọc(?: \w+){{0,3}} cho {_T}|{_CHU} (?:nhận|bán|cho thuê)")),
                ("ben_dat_coc", Mau(rf"{_CHU} (?:(?:đặt|đưa|chuyển|giao|xuống|bỏ) (?:tiền )?(?:trước )?cọc|cọc|mua|thuê)"))),
    "mua_ban": (("ben_ban", _BAN), ("ben_mua", _MUA)),
    "ban_xe": (("ben_ban", _BAN), ("ben_mua", _MUA)),
    "dich_vu": (("ben_su_dung_dich_vu", Mau(rf"{_CHU} (?:thuê|mướn|trả công|trả tiền)")), ("ben_cung_ung_dich_vu", Mau(rf"{_CHU} (?:{_VIEC_DV}|làm (?!{_GIAY}))|(?:thuê|mướn) {_T}"))),
    "uy_quyen_don_gian": (
        ("ben_duoc_uy_quyen", Mau(rf"ủy quyền(?: \w+){{0,3}} cho {_T}|nhờ {_T} (?:đi )?(?:nhận|nộp|lấy|làm)|{_CHU} (?:nhận|nộp|lấy|làm)(?: \w+){{0,4}} (?:thay|hộ|giúp) (?:cho )?{_NGUOI_NHA}")),
        ("ben_uy_quyen", Mau(rf"{_CHU} ủy quyền|(?:nhận|nộp|lấy|làm)(?: \w+){{0,4}} (?:thay|hộ|giúp) (?:cho )?{_T}"))),
}

_CHO_VAY = Mau(rf"{_CHO_NGUOI}(?:vay|mượn)|(?:^|\|) {_THAN} {_T} (?:còn |đang )?(?:vay|mượn|nợ|thiếu) (?:tiền|\d[\d·¸]*)")
_TEN: dict[str, _Cap] = {
    "vay": (("ben_cho_vay", _CHO_VAY),), "xac_nhan_no": (("ben_cho_vay", _CHO_VAY),),
    "thue_nha": (("ben_cho_thue", Mau(rf"{_CHO_NGUOI}thuê")),),
    "dat_coc": (("ben_nhan_dat_coc", Mau(r"nhận (?:tiền )?(?:đặt )?cọc|cọc (?:để )?(?:bán|cho thuê)")), ("ben_dat_coc", Mau(r"cọc(?: tiền)?(?: để)?(?: giữ chỗ)? (?:mua(?! bán)|thuê)"))),
    "mua_ban": (("ben_ban", Mau(r"(?<!mua )bán")), ("ben_mua", Mau("mua(?! bán)"))),
    "dich_vu": (("ben_cung_ung_dich_vu", Mau(r"cho (?:một )?khách|nhận (?:làm|thiết kế|chụp|quay|dạy|sửa|viết)")), ("ben_su_dung_dich_vu", Mau("(?:thuê|mướn) (?:thợ|người|đội)"))),
    "uy_quyen_don_gian": (("ben_duoc_uy_quyen", Mau("(?:nhận|nộp|lấy)(?: \\w+){0,4} (?:thay|hộ|giúp) (?:cho )?(?:mẹ|má|bố|ba|cha|ông|bà|vợ|chồng)")),
                          ("ben_uy_quyen", Mau(rf"ủy quyền cho (?!{_T})\w+|ủy quyền(?: \w+){{0,3}} (?:nhận|nộp|lấy|làm) (?:hộ|giúp|thay)"))),
}
_TEN["ban_xe"] = _TEN["mua_ban"]
_NGUOI_THU_BA = Mau(rf"giữa|(?<!ủy quyền )(?:cho|giúp|hộ|giùm) (?:vợ chồng |hai |mấy )?{_THAN}(?: của)? {_T}(?! (?:vay|mượn|thuê))|(?:cho|giúp|hộ) (?:hai|vợ chồng|mấy) {_NGUOI_NHA}|"
                    rf"(?:giúp|hộ|giùm) (?:cho )?(?:mẹ|má|bố|ba|cha|ông|bà|vợ|chồng|{_NGUOI_NHA} (?:trai|gái|họ))(?! (?:tiền|triệu))")


# "mẹ tôi uỷ quyền cho chị tôi", "anh tôi mua xe": người làm việc đó không phải người viết
_CHU_KHAC = Mau(rf"(?:^|\|) {_THAN} {_T}(?: (?:đang|cần|muốn|sắp|định|đã|mới))* (?:ủy quyền|mua|bán|thuê|cho|đặt cọc|cọc)")


def doan(c: Cau, ma: str) -> Optional[str]:
    lop = (_TU_NHAN,) if c.khong_dau else (_TU_NHAN, _LAM, _TEN)
    for x in lop:
        if x is _TEN and (_CHU_KHAC.co_trong(c) or (_NGUOI_THU_BA.co_trong(c) and not (ma == "uy_quyen_don_gian" and "ủy quyền cho" in c.s))):
            return None
        ra = {vt for vt, m in x.get(ma, ()) if m.co_trong(c)}
        if ra:
            return ra.pop() if len(ra) == 1 else None
    return None
