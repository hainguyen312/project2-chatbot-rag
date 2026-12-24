"""Agent không đổi được thẻ hay văn bản đang soạn, nên không được nói là đã đổi (docs/specs/drafting-v1/07-sua-bang-loi.md mục 11).

`CHI_DAN` dặn agent; `Loc` là chốt bằng code: soi từng câu của câu trả lời, câu nào nhận là đã đổi hoặc sắp đổi thì thay bằng câu nói thật.
Chỉ dùng cho người trong DRAFTING_USERS, khi đoạn chat có thẻ điền hoặc văn bản.
"""
from __future__ import annotations

import json
import re
from typing import Iterable, Iterator

CHI_DAN = """[THẺ SOẠN THẢO] Người dùng đang có thẻ điền hoặc văn bản soạn dở trên màn hình. Bạn KHÔNG xem được và KHÔNG đổi được nó.
- Không nói đã sửa, đã đổi, đã cập nhật hay sẽ sửa giúp.
- Không tự viết hợp đồng, giấy tờ hay điều khoản. Không hỏi họ tên, số giấy tờ, địa chỉ, số tài khoản.
- Người dùng muốn đổi nội dung: nói rằng bạn chưa đổi gì, mời họ nhắn rõ tên ô và giá trị mới, hoặc sửa thẳng trên thẻ.
- Câu hỏi về pháp luật thì trả lời như bình thường."""
CAU_THAT = "Mình chưa đổi gì trong thẻ hay văn bản của bạn. Bạn nhắn rõ tên ô và giá trị mới, hoặc sửa thẳng trên thẻ giúp mình nhé."

_V = r"(?:thay đổi|sửa đổi|chỉnh sửa|điều chỉnh|cập nhật|áp dụng|bổ sung|ghi nhận|đổi|sửa|chỉnh|thay|thêm|bỏ|xo[áa]|xóa|ghi|điền|lưu|giảm|tăng|hạ|nâng|chuyển|gia hạn|soạn lại|làm lại|viết lại)"
_VAT = r"(?:hợp đồng|văn bản|thẻ|giấy|mẫu|bản|điều khoản|lãi|số tiền|khoản vay|thời hạn|ngày|thông tin|nội dung|mục|ô|cách trả|yêu cầu)"
_TOI = r"(?:mình|tôi|em|chúng tôi|chúng mình|hệ thống|trợ lý)"
_G = r"(?:\s+(?:cũng|vừa|mới|đã|xin|được|giúp|bạn|ngay|luôn|lại|xong|rồi|hoàn tất|việc|tự động))*"
_NHAN = [re.compile(m, re.IGNORECASE) for m in (
    rf"(?<!\w){_TOI}(?:\s+(?:cũng|xin))*\s+(?:đã|vừa|mới|sẽ){_G}\s+{_V}(?!\w)",
    rf"^\W*(?:(?:ok|vâng|dạ|được rồi|được|xong|xong rồi|rồi)\W+)*(?:đã|vừa){_G}\s+{_V}(?!\w)",
    rf"(?<!\w)(?:đã|vừa){_G}\s+{_V}(?!\w)[^.!?\n]*(?:cho bạn|giúp bạn|theo (?:yêu cầu|ý|đề nghị)(?: của)?(?: bạn)?)(?!\w)",
    rf"(?<!\w){_VAT}(?:\s+(?:vay|này|của bạn|mới|suất|trong thẻ|trả nợ|soạn dở))*\s+(?:hiện |nay |giờ )?(?:đã|vừa){_G}\s+{_V}(?!\w)[^.!?\n]*(?:\s(?:thành|còn|xuống|lên|sang|xong|rồi)(?!\w)|[.!]?\s*$)",
    rf"(?<!\w){_TOI}\s+{_V}(?!\w)[^.!?\n]*(?<!\w)(?:rồi|xong)(?!\w)",
    rf"^\W*(?:{_V}\s+)?(?:xong|hoàn tất)(?: rồi)?(?: (?:nhé|nha|bạn|ạ|cho bạn|nè))*\W*$",
    rf"(?:đây là|dưới đây là|gửi bạn)[^.!?\n]*{_VAT}[^.!?\n]*(?:đã|sau khi|vừa)(?: được)?\s+{_V}(?!\w)",
)]
# "Nếu bên cho vay đã đổi…", "Bộ luật đã sửa đổi": nói về pháp luật hoặc giả định
_LUAT = re.compile(r"(?<!\w)(?:nếu|khi|trường hợp|giả sử|bộ luật|luật|nghị định|thông tư|nghị quyết|quốc hội|chính phủ|các bên|hai bên|bên (?:cho )?vay|bên kia|điều \d+|chưa|không (?:thể )?(?:tự )?)(?!\w)", re.IGNORECASE)
_TOI_DA = re.compile(rf"(?<!\w){_TOI}(?:\s+(?:cũng|xin))*\s+(?:đã|vừa|mới|sẽ)(?!\w)", re.IGNORECASE)
_HET_CAU = re.compile(r"(?<=[.!?…:])(?=\s)|(?<=\n)")


def nhan_vo(cau: str) -> bool:
    """Câu nhận là đã đổi hoặc sẽ đổi thẻ, văn bản."""
    s = re.sub(r"[*_`#>]+", "", cau).strip()
    if not any(m.search(s) for m in _NHAN):
        return False
    return bool(_TOI_DA.search(s)) or not _LUAT.search(s)


class Loc:
    """Nhận chữ theo mẩu, chỉ đưa ra khi đã đủ một câu. Câu nhận vơ đầu tiên thành CAU_THAT, các câu sau thì bỏ."""

    def __init__(self) -> None:
        self._cho, self.da_thay = "", 0

    def _mot(self, cau: str) -> str:
        if not nhan_vo(cau):
            return cau
        self.da_thay += 1
        dau, cuoi = cau[:len(cau) - len(cau.lstrip())], cau[len(cau.rstrip()):]
        return dau + (CAU_THAT if self.da_thay == 1 else "") + cuoi

    def them(self, chu: str) -> str:
        ds = _HET_CAU.split(self._cho + chu)
        self._cho = ds.pop()
        return "".join(map(self._mot, ds))

    def het(self) -> str:
        ra, self._cho = (self._mot(self._cho) if self._cho else ""), ""
        return ra


def loc(chu: str) -> str:
    x = Loc()
    return x.them(chu) + x.het()


def loc_sse(dong: Iterable[str]) -> Iterator[str]:
    """Bọc luồng SSE: mọi nhánh trả lời (agent, cache, câu nhanh) đều đi qua."""
    x = Loc()

    def tok(chu: str) -> Iterator[str]:
        if chu:
            yield f"data: {json.dumps({'type': 'token', 'text': chu}, ensure_ascii=False)}\n\n"

    for d in dong:
        try:
            ev = json.loads(d[5:]) if d.startswith("data:") else {}
        except ValueError:
            ev = {}
        loai = ev.get("type") if isinstance(ev, dict) else None
        if loai == "token":
            yield from tok(x.them(ev.get("text") or ""))
            continue
        if loai in ("done", "error"):
            yield from tok(x.het())
        yield d
    yield from tok(x.het())
