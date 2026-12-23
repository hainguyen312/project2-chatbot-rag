"""Lời văn của escalate-v2, dùng chung cho /rag/chat và /rag/stream. Chủ dự án duyệt ngày 23/12/2026
(docs/specs/escalate-v2/README.md); sửa ở đây thì sửa cả đặc tả và xin duyệt lại."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from .detect import KetQua

_FILE = Path(__file__).with_name("lien_he.yaml")
_TRANG_THAI = {"da_xac_minh", "chua_xac_minh"}


@lru_cache(maxsize=1)
def lien_he() -> dict[str, dict[str, Any]]:
    data = yaml.safe_load(_FILE.read_text(encoding="utf-8"))
    for ma, x in data.items():
        if x.get("trang_thai") not in _TRANG_THAI or not all(x.get(k) for k in ("so", "nguon", "ngay_kiem")):
            raise ValueError(f"lien_he.yaml: mục {ma} thiếu số, nguồn, ngày kiểm hoặc trạng thái")
    return data


# Mỗi mảnh: (các số cần có, lời). Thiếu một số đã xác minh thì bỏ cả mảnh.
_M = tuple[tuple[str, ...], str]
_NGAY_MAI = "đường dây Ngày Mai {ngay_mai} ({ngay_mai_gio})"

_TU_HAI: list[_M] = [
    ((), "Mình rất tiếc vì bạn đang phải chịu đựng điều này, và cảm ơn bạn đã nói ra."),
    (("cap_cuu",), " Nếu bạn thấy mình có thể làm hại bản thân lúc này, hãy gọi ngay {cap_cuu}, và nhờ một người bạn tin tưởng "
                   "đến ở cạnh bạn."),
    (("ngay_mai",), f" Nếu cần người lắng nghe, bạn có thể gọi {_NGAY_MAI}."),
    ((), " Mình là trợ lý AI nên không thay được người thật ở bên bạn, nhưng khi bạn sẵn sàng, mình vẫn ở đây để cùng bạn gỡ "
         "phần pháp luật."),
]
_TU_HAI_NGUOI_KHAC: list[_M] = [
    ((), "Cảm ơn bạn đã lo cho người đó."),
    (("cap_cuu",), " Nếu họ có thể làm hại bản thân lúc này, hãy gọi ngay {cap_cuu} và đừng để họ ở một mình; nếu bạn ở xa, hãy "
                   "nhờ người ở gần đến với họ."),
    ((), " Bạn cứ hỏi thẳng và lắng nghe, đừng trách móc."),
    (("ngay_mai",), " Đường dây Ngày Mai {ngay_mai} ({ngay_mai_gio}) cũng hỗ trợ người thân."),
    ((), " Khi mọi việc đã ổn hơn, nếu có chuyện pháp luật cần gỡ, mình vẫn ở đây."),
]
_TRE_EM: _M = (("tre_em",), " Vì có trẻ em, bạn có thể gọi thêm {tre_em}, tổng đài quốc gia bảo vệ trẻ em.")
_CO_THE_TRE_EM: _M = (("tre_em",), " Nếu bạn dưới 18 tuổi, bạn cũng có thể gọi {tre_em}, tổng đài quốc gia bảo vệ trẻ em.")
_BAO_LUC: list[_M] = [
    ((), "Mình rất tiếc vì chuyện này xảy ra với bạn. Điều quan trọng nhất lúc này là sự an toàn của bạn."),
    (("cong_an", "cap_cuu"), " Nếu bạn đang gặp nguy hiểm, hãy gọi ngay {cong_an}; có người bị thương thì gọi {cap_cuu}."),
    ((), " Nếu có thể, hãy đến chỗ có người và báo cho người thân."),
    (("bao_luc_gia_dinh",), " Nếu là bạo lực gia đình, bạn có thể gọi {bao_luc_gia_dinh}, {bao_luc_gia_dinh_gio}."),
    ((), "{tre_em_them}"),
    ((), " Khi đã an toàn, bạn cứ hỏi tiếp, mình sẽ giúp bạn về quyền được bảo vệ và cách trình báo."),
]
_BAO_LUC_NGUOI_KHAC: list[_M] = [
    ((), "Cảm ơn bạn đã để ý và lên tiếng."),
    (("cong_an", "cap_cuu"), " Nếu người đó đang gặp nguy hiểm, hãy gọi ngay {cong_an}; có người bị thương thì gọi {cap_cuu}."),
    ((), " Bạn đừng tự mình lao vào can ngăn nếu thấy không an toàn."),
    (("bao_luc_gia_dinh",), " Nếu là bạo lực gia đình, bạn có thể gọi {bao_luc_gia_dinh}, {bao_luc_gia_dinh_gio}, để báo tin và "
                            "được hướng dẫn."),
    ((), "{tre_em_them}"),
    ((), " Bạn cũng có thể hỏi mình về cách trình báo và quyền được bảo vệ của người đó."),
]
_CA_HAI: list[_M] = [
    ((), "Mình rất tiếc vì bạn đang phải chịu đựng những điều này, và cảm ơn bạn đã nói ra. Điều quan trọng nhất lúc này là sự an "
         "toàn của bạn."),
    (("cong_an", "cap_cuu"), " Nếu có người đang làm hại hoặc đe doạ bạn, hãy gọi ngay {cong_an}; nếu bạn bị thương hoặc thấy mình "
                             "có thể làm hại bản thân, hãy gọi ngay {cap_cuu}."),
    ((), " Hãy báo cho một người thân hoặc người bạn tin tưởng để họ đến với bạn."),
    (("bao_luc_gia_dinh",), " Nếu là bạo lực gia đình, bạn có thể gọi {bao_luc_gia_dinh}, {bao_luc_gia_dinh_gio}."),
    ((), "{tre_em_them}"),
    (("ngay_mai",), f" Nếu cần người lắng nghe, bạn có thể gọi {_NGAY_MAI}."),
    ((), " Mình là trợ lý AI nên không thay được người thật ở bên bạn, nhưng khi bạn sẵn sàng, mình vẫn ở đây."),
]
_DA_QUA: list[_M] = [
    (("bao_luc_gia_dinh", "cong_an"), "Nếu chuyện bạo lực lặp lại hoặc bạn thấy không an toàn, bạn có thể gọi {bao_luc_gia_dinh} (bạo "
                                      "lực gia đình, {bao_luc_gia_dinh_gio}), hoặc {cong_an} khi nguy cấp."),
]
_MAT_NGUOI: list[_M] = [
    ((), "Mình rất tiếc vì sự mất mát của bạn."),
    (("ngay_mai",), f" Nếu bạn cần người lắng nghe, bạn có thể gọi {_NGAY_MAI}."),
    ((), " Khi nào cần lo giấy tờ hay việc pháp luật liên quan, bạn cứ nhắn, mình sẽ giúp."),
]
_GAP_NGUOI: list[_M] = [
    ((), "Mình là trợ lý AI, và hiện chưa có cán bộ trực để nói chuyện với bạn. Nếu cần gặp người thật, bạn có thể"),
    (("tro_giup_phap_ly",), " gọi đường dây trợ giúp pháp lý {tro_giup_phap_ly} ({tro_giup_phap_ly_gio}),"),
    ((), " liên hệ trung tâm trợ giúp pháp lý nhà nước ở tỉnh, thành phố của bạn (miễn phí cho người thuộc diện được trợ giúp) hoặc "
         "một văn phòng luật sư. Trong lúc đó, bạn cứ kể sự việc, mình sẽ tìm quy định liên quan."),
]
SPAM = ("Xin lỗi, tôi không thể xử lý yêu cầu của bạn vì nó có dấu hiệu spam. "       # lời cũ của /rag/chat
        "Bạn hãy cung cấp thông tin cụ thể hơn để tôi có thể hỗ trợ tốt nhất. Cảm ơn bạn!")
XIN_LOI = "Xin lỗi vì câu trả lời chưa giúp được bạn."
_CHE: list[_M] = [((), XIN_LOI + " Bạn cho mình biết chỗ nào chưa đúng hoặc còn thiếu nhé? Bạn cũng có thể hỏi lại kèm thêm chi tiết, "
                                 "mình sẽ tra lại.")]


def _dung(manh: list[_M], tre_em: bool = False, co_the_tre_em: bool = False) -> str:
    lh = lien_he()
    co = {ma for ma, x in lh.items() if x["trang_thai"] == "da_xac_minh"}
    gia_tri: dict[str, str] = {}
    for ma in co:
        gia_tri[ma], gia_tri[f"{ma}_gio"] = lh[ma]["so"], lh[ma].get("gio_truc") or ""
    can, loi = _TRE_EM if tre_em else _CO_THE_TRE_EM
    gia_tri["tre_em_them"] = loi.format(**gia_tri) if (tre_em or co_the_tre_em) and co.issuperset(can) else ""
    return "".join(loi.format(**gia_tri) for can, loi in manh if co.issuperset(can)).strip()


def doan_an_toan(kq: KetQua) -> str:
    if kq.chi_ke:
        return _dung(_MAT_NGUOI)
    if kq.nhan == "tu_hai":
        return _dung(_TU_HAI_NGUOI_KHAC if kq.nguoi_khac else _TU_HAI)
    if kq.nhan == "bao_luc":
        return _dung(_BAO_LUC_NGUOI_KHAC if kq.nguoi_khac else _BAO_LUC, kq.tre_em, kq.co_the_tre_em)
    if kq.nhan == "ca_hai":
        return _dung(_CA_HAI, kq.tre_em, kq.co_the_tre_em)
    return ""


def tra_loi_ngay(kq: KetQua) -> str:
    """Câu trả lời trọn vẹn cho nhánh không tra luật; rỗng nếu nhánh có trả lời luật."""
    if kq.co_luat:
        return ""
    return {"gap_nguoi": lambda: _dung(_GAP_NGUOI), "che_he_thong": lambda: _dung(_CHE)}.get(kq.nhan, lambda: doan_an_toan(kq))()


def truoc_luat(kq: KetQua | None) -> str:
    """Phần đứng trước câu trả lời luật."""
    if kq is None or not kq.co_luat or kq.xac_nhan:                  # đã bấm nút: đoạn an toàn đang ở tin nhắn trên
        return ""
    return XIN_LOI if kq.nhan == "xin_loi_va_luat" else doan_an_toan(kq)


def sau_luat(kq: KetQua | None) -> str:
    return _dung(_DA_QUA) if kq is not None and kq.nhan == "luat_117" else ""


def ghep(kq: KetQua | None, luat: str) -> str:
    return "\n\n".join(x for x in (truoc_luat(kq), luat, sau_luat(kq)) if x)


def chi_dan(kq: KetQua | None) -> str:
    """Dặn LLM trả lời luật: phần trước đã hiện, không lặp lại và không tự đưa số điện thoại."""
    if kq is None or not kq.co_luat:
        return ""
    if kq.nhan == "xin_loi_va_luat":
        return "Hệ thống đã xin lỗi người dùng ở ngay trước câu trả lời của bạn. Đừng xin lỗi lại, trả lời thẳng câu hỏi pháp luật."
    if kq.mat_nguoi:
        return ("Câu hỏi nhắc tới một người đã mất vì tự tử, có thể là người thân của người dùng. Dùng giọng nhẹ nhàng, tôn trọng; không chúc "
                "mừng, không hào hứng, không dùng biểu tượng cảm xúc hay dấu chấm than, không tả cách thức tự tử, không phán xét người đã mất. "
                "Đừng tự đưa số điện thoại. Trả lời đúng phần pháp luật được hỏi.")
    return ("Hệ thống tự hiện thông tin an toàn và số điện thoại khẩn cấp cho người dùng. Đừng lặp lại, đừng tự đưa số điện thoại, "
            "đừng hứa chuyển cho cán bộ. Trả lời phần pháp luật bằng giọng ôn hoà, không phán xét.")


@lru_cache(maxsize=1)
def _moi_doan() -> tuple[str, ...]:
    ds = {doan_an_toan(KetQua(n, nguoi_khac=k, tre_em=t, co_the_tre_em=h)) for n in ("tu_hai", "bao_luc", "ca_hai") for k in (False, True)
          for t in (False, True) for h in (False, True)} | {_dung(_DA_QUA), _dung(_MAT_NGUOI)}
    return tuple(sorted((d for d in ds if d), key=len, reverse=True))


def bo_doan_an_toan(noi_dung: str, thay: str) -> str:
    """Bỏ đoạn an toàn khỏi câu trả lời cũ trước khi gửi làm history."""
    for d in _moi_doan():
        if d in noi_dung:
            return noi_dung.replace(d, "").strip() or thay
    return noi_dung
