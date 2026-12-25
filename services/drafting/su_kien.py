"""Kết quả nhận diện → sự kiện `draft` (03-thiet-ke.md mục 4). Lời văn hiện cho người dùng nằm ở đây, không do LLM viết.

`loi` không bao giờ chứa giá trị người dùng gõ: nó được lưu làm nội dung tin nhắn và gửi lại trong history.
"""
from __future__ import annotations

from typing import Any

from . import huong_dan
from .intent import HOI_CHUNG, KHAC, KetQua
from .types import LOAI, NGOAI, LuaChon

# Chủ dự án duyệt 23/12/2026. "có thể bị coi là vô hiệu": Điều 124 Bộ luật Dân sự 91/2015/QH13, giao dịch dân sự vô hiệu do giả tạo
# (kho Pháp Điển, Điều 9.1.LQ.124, mở 23/12/2026).
TU_CHOI = ("Mình không giúp soạn giấy tờ ghi lùi ngày, giấu lãi thật hoặc che một giao dịch khác. Giấy như vậy có thể bị coi là vô hiệu và "
           "gây bất lợi cho chính bạn khi có tranh chấp. Bạn kể đúng sự việc, mình sẽ giúp tìm quy định liên quan.")
NGOAI_PHAM_VI = "Mình chưa soạn được loại văn bản này. Bạn có thể hỏi mình về thủ tục và giấy tờ cần chuẩn bị."
# Một dòng cho danh sách ở nút [Soạn văn bản]. Để ở đây, không thêm khoá vào mẫu: đổi mẫu thì dấu duyệt hết hiệu lực.
MO_TA = {"vay": "Dùng khi sắp giao tiền: hai bên thoả thuận số tiền, thời hạn và có tính lãi hay không.",
         "xac_nhan_no": "Dùng khi đã giao tiền từ trước: người vay xác nhận còn nợ bao nhiêu và hẹn ngày trả.",
         "uy_quyen_don_gian": "Nhờ người khác nộp, nhận giấy tờ hoặc nhận hàng thay bạn.",
         "dat_coc": "Dùng khi đưa hoặc nhận tiền cọc để sẽ mua bán, thuê hoặc làm dịch vụ.",
         "thue_nha": "Thuê hoặc cho thuê nhà, căn hộ, phòng trọ để ở.",
         "mua_ban": "Mua bán đồ dùng giữa hai người. Không dùng cho nhà đất và xe có biển số.",
         "ban_xe": "Bán xe máy, ô tô mà bên bán đứng tên trên đăng ký xe.",
         "dich_vu": "Thuê một người làm một việc có kết quả rõ, như thiết kế, sửa chữa, dạy kèm."}


def danh_sach(bat: list[str]) -> list[dict[str, str]]:
    """Loại đang bật và mở được thẻ điền ngay."""
    return [{"ma": x, "ten": LOAI[x].ten, "mo_ta": MO_TA.get(x, "")} for x in bat if LOAI[x].co_mau]


HUY = "Mình đã nhận yêu cầu dừng soạn văn bản."
CAP_NHAT = "Mình đã nhận yêu cầu sửa văn bản đang soạn."


def ngoai_pham_vi(ma: str | None) -> str:
    """Câu riêng của loại nếu ngoai_pham_vi.yaml có khai `loi`, không thì câu chung."""
    return (NGOAI[ma].khai_bao.get("loi") if ma in NGOAI else None) or NGOAI_PHAM_VI


def chua_bat(bat: list[str]) -> str:
    """Người dùng cần loại chưa bật: nói thẳng, chỉ kể tên loại đang có, không tự chuyển sang loại đó."""
    co = ", ".join(LOAI[x].ten for x in bat)
    return "Mình chưa soạn được loại này." + (f" Hiện mình soạn được: {co}." if co else "")


def _lua_chon(c: LuaChon, bat: list[str]) -> dict[str, Any]:
    d: dict[str, Any] = {"nhan": c.nhan, "loai": c.loai}
    if c.loai is None:
        d["viec"] = "khac" if c == KHAC else "hoi"
    elif c.loai in NGOAI:
        d.update(huong_dan.cua_loai(c.loai) or {"loi": ngoai_pham_vi(c.loai)})
    elif c.loai not in bat:
        d.update(huong_dan.cua_loai(c.loai) or {"loi": chua_bat(bat)})      # bấm thì trình duyệt hiện câu này, không mở thẻ điền
    else:
        d["ten"] = LOAI[c.loai].ten                       # bấm thì mở thẻ điền ngay, không hỏi lại máy chủ
    return d


def dung(kq: KetQua, bat: list[str]) -> dict[str, Any]:
    """`bat`: mã các loại đang bật. Loại chưa bật vẫn nằm trong câu hỏi phân biệt."""
    e: dict[str, Any] = {"type": "draft", "loai": kq.loai, "ten": LOAI[kq.loai].ten if kq.loai in LOAI else None}
    if kq.nhanh == "tu_choi":
        return {**e, "the": "tu_choi", "loi": TU_CHOI}
    if kq.nhanh == "ngoai_pham_vi":
        return {**e, "the": "huong_dan", "loi": ngoai_pham_vi(kq.loai), **huong_dan.the(kq.huong_dan)}
    if kq.nhanh == "huy":
        return {**e, "the": "huy", "loi": HUY}
    if kq.nhanh == "cap_nhat":
        return {**e, "the": "cap_nhat", "loi": CAP_NHAT, "goi_y": kq.goi_y, "can_xac_nhan": kq.can_xac_nhan}
    if kq.nhanh == "ro":
        if kq.loai not in bat:
            return {**e, "the": "huong_dan", "loi": chua_bat(bat), **huong_dan.the(kq.huong_dan)}
        return {**e, "the": "dien", "loi": f"Bạn muốn soạn {LOAI[kq.loai].ten}.", "vai_tro": kq.vai_tro, "goi_y": kq.goi_y}
    if kq.nhanh != "lam_ro":
        raise ValueError("nhánh này không có thẻ")
    chon = kq.lua_chon or (*(LuaChon(LOAI[x].ten.capitalize(), x) for x in bat), KHAC)
    xs = [_lua_chon(c, bat) for c in chon]
    for x in xs:
        if x.get("viec") == "khac":
            x["loi"] = chua_bat(bat)
    return {**e, "the": "lam_ro", "loi": kq.cau_hoi or HOI_CHUNG, "cau_hoi": kq.cau_hoi or HOI_CHUNG, "lua_chon": xs, "luot": kq.luot}
