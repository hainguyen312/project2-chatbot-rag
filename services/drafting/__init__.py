"""Soạn thảo văn bản trong chat (docs/specs/drafting-v1), cờ DRAFTING. Bước 2: chỉ nhận diện và trả sự kiện `draft`.

`nhan_dien` là cửa vào duy nhất của rag_api: trả None thì chat chạy đúng như khi tắt cờ. Người ngoài DRAFTING_USERS luôn nhận None.
"""
from __future__ import annotations

from typing import Any, Optional

from services import chat_safety

from . import flags, huong_dan, intent, khong_doi, llm, nhap_tep, su_kien, sua_llm  # noqa: F401
from .intent import KetQua  # noqa: F401
from .types import LOAI

CHAT = ("khong", "hoi_dap")            # hai nhánh đi tiếp như chat hiện tại


def bat(uid: str) -> bool:
    """Người này được soạn và có ít nhất một loại đang bật."""
    return flags.cho(uid) and bool(flags.loai_bat())


def nhan_dien(cau: str, *, uid: str, ho_tro_the: bool, the: Any = None, chat_co_hop_dong: bool = False, hoi_luat: bool = False,
              client: Any = None) -> Optional[KetQua]:
    """None khi tắt cờ, người dùng ngoài danh sách, trình duyệt không hỗ trợ thẻ, người dùng vừa bấm [Tôi đang hỏi về pháp luật], hoặc chat_safety có nhãn khác
    "luat" (đòi gặp người, chê câu trả lời, tin nhắn nguy hiểm). chat_safety xét bằng code nên vẫn xét khi tắt CHAT_ESCALATE_V2."""
    if not ho_tro_the or hoi_luat or not bat(uid):
        return None
    try:
        an_toan = chat_safety.xet(cau)
        if an_toan.nhan != "luat" or an_toan.dong_0:
            return None
        the = intent.the_hop_le(the)
        kq = huong_dan.truoc_llm(cau, the, chat_co_hop_dong) or huong_dan.gan(
            intent.xet(cau, the, chat_co_hop_dong=chat_co_hop_dong, tang_2=llm.tang_2(client) if client is not None else None), cau)
    except Exception as e:                                # lỗi ở phần mới không được làm hỏng chat
        print(f"[SoanThao] nhận diện lỗi: {type(e).__name__}", flush=True)
        return None
    print(f"[SoanThao] nhanh={kq.nhanh} loai={kq.loai or '-'}", flush=True)
    return kq


def ra_the(kq: Optional[KetQua]) -> bool:
    """Lượt này trả sự kiện `draft` và dừng: không bộ nhớ, không semantic cache, không agent."""
    return kq is not None and kq.nhanh not in CHAT


def meta(kq: Optional[KetQua]) -> dict[str, str]:
    """Thêm vào meta của câu trả lời thường: loại để hiện nút [Soạn văn bản này] (bước 6)."""
    return {"soan_loai": kq.loai} if kq and kq.nhanh == "hoi_dap" and kq.loai in flags.loai_moi() else {}


def the_draft(kq: KetQua) -> dict[str, Any]:
    return su_kien.dung(kq, flags.loai_moi())


def khai_bao(ma: str, uid: str) -> Optional[dict[str, Any]]:
    """Khai báo trường và điều khoản của một loại đang bật, cho thẻ điền ở trình duyệt. None: tắt cờ, người dùng ngoài danh sách, loại chưa bật hoặc chưa có mẫu."""
    if not flags.cho(uid) or ma not in flags.loai_bat() or not LOAI[ma].co_mau:
        return None
    d = LOAI[ma].xuat()
    for t, goc in zip(d["truong"], LOAI[ma].khai_bao["truong"]):
        khac = goc.get("nhac_qua_khu_bat")                # loại phù hợp hơn đang bật thì mời dùng, chưa bật thì nói chưa soạn được
        if khac and khac["loai"] in flags.loai_bat():
            t["nhac_qua_khu"] = khac["chu"]
    return {**d, "ra_soat": _loai_ra_soat(ma)}


def _loai_ra_soat(ma: str) -> Optional[str]:
    """Mã loại hợp đồng bên bộ rà soát, để hiện nút [Rà soát bản này]. None: tắt DOC_REVIEW_V2 hoặc bộ rà soát chưa hỗ trợ loại này."""
    from services.contract_review import contract_types, flags as review_flags

    scope = LOAI[ma].khai_bao.get("scope")
    return scope if scope and review_flags.on(review_flags.V2) and contract_types.ho_tro(scope) else None
