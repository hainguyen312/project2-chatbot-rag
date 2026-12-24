"""Chuẩn hoá tin nhắn cho nhận diện soạn thảo. Riêng cho phần này: không sửa `contract_types.norm` của luồng rà soát.

Câu có dấu thì so có dấu; câu gõ không dấu thì so với mẫu đã bỏ dấu.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any, Iterator, Optional

from services.chat_safety.detect import bo_dau

_DAT_DAU = {"oà": "òa", "oá": "óa", "oả": "ỏa", "oã": "õa", "oạ": "ọa", "oè": "òe", "oé": "óe", "oẻ": "ỏe", "oẽ": "õe", "oẹ": "ọe",
            "uỳ": "ùy", "uý": "úy", "uỷ": "ủy", "uỹ": "ũy", "uỵ": "ụy"}
_VIET_TAT = {"hđ": "hợp đồng", "hd": "hợp đồng", "hđồng": "hợp đồng", "hdong": "hợp đồng", "ko": "không", "k": "không", "kh": "không",
             "hok": "không", "khg": "không", "hông": "không", "hong": "không", "đc": "được", "dc": "được", "đk": "được", "mk": "mình",
             "mik": "mình", "mn": "mọi người", "t": "tôi", "ck": "chồng", "vk": "vợ", "ng": "người", "nguoi": "người", "j": "gì", "r": "rồi",
             "cty": "công ty", "nv": "nhân viên", "e": "em", "a": "anh", "c": "chị", "b": "bạn", "bn": "bao nhiêu", "ntn": "như thế nào",
             "uq": "ủy quyền", "gtờ": "giấy tờ", "vs": "với", "z": "vậy", "dùm": "giùm", "dum": "giùm", "gium": "giùm", "giúm": "giùm", "ô tô": "ô tô", "oke": "ok", "okay": "ok"}
_SO_TAT = {"k", "tr", "đ", "t"}   # đứng ngay sau con số thì là đơn vị tiền, không phải chữ viết tắt


def dat_dau(s: str) -> str:
    """NFC, một cách đặt dấu ("uỷ" → "ủy"). Gõ lệch "sọan", "tòan" → "soạn", "toàn"."""
    s = unicodedata.normalize("NFC", s)
    s = re.sub(r"([òóỏõọÒÓỎÕỌ])a(?=[ncmpti])", lambda m: "o" + unicodedata.normalize("NFC", "a" + unicodedata.normalize("NFD", m.group(1))[1:]), s)
    for a, b in _DAT_DAU.items():
        s = re.sub(rf"{a}(?!\w)", b, s) if a[0] == "o" else s.replace(a, b)
    return s


@dataclass(frozen=True)
class Cau:
    """`s`: chữ thường, có khoảng trắng hai đầu; dấu câu là " | ", dấu hỏi là " ⁇ | "; dấu trong số là "·" (chấm) và "¸" (phẩy)."""
    s: str
    khong_dau: bool

    def voi(self, s: str) -> "Cau":
        return Cau(f" {' '.join(s.split())} ", self.khong_dau)

    @property
    def tu(self) -> list[str]:
        return [w for w in self.s.split() if w not in ("|", "⁇")]


_NHAN = re.compile(r"\[[A-Z][A-Z_]*_\d+\]")


def chuan(text: str) -> Cau:
    # Trình duyệt đã thay tên, số giấy tờ bằng nhãn "[CA_NHAN_1]": coi như một từ, không phải chỗ ngắt câu ("hợp đồng cho [CA_NHAN_1] vay")
    s = _NHAN.sub(" nhan_che ", dat_dau(text or "")).lower()
    s = re.sub(r"(?<=\d)\.(?=\d)", "·", s)
    s = re.sub(r"(?<=\d),(?=\d)", "¸", s)
    s = re.sub(r"\?+", " ⁇ | ", s)
    s = re.sub(r"[,.!;:\n\r()\[\]\"“”'‘’…–—]+| - ", " | ", s)
    s = re.sub(r"(?<=\d)(?=[^\W\d_])|(?<=[^\W\d_])(?=\d)|(?=[%/])|(?<=[%/])", " ", s)
    tho = s.split()
    tu = [w if (w in _SO_TAT and i and tho[i - 1][-1].isdigit()) else _VIET_TAT.get(w, w) for i, w in enumerate(tho)]
    chu = [w for w in tho if w.isalpha()]
    co_dau = sum(1 for w in chu if bo_dau(w) != w)
    khong_dau = bool(chu) and co_dau <= len(chu) * 0.15
    s = f" {' '.join(tu)} "
    return Cau(bo_dau(s) if khong_dau else s, khong_dau)


# "(?! (?:giả|mất))" phải hết chữ: không thì "làm giấy" gõ không dấu ("lam giay") bị loại vì "gia"
_SAU = re.compile(r"\(\?! (\(\?:[^()]*\)|\w+)\)")


class Mau:
    """Một mẫu, biên dịch cho cả câu có dấu và không dấu. `kd`: mẫu riêng khi bỏ dấu dễ trùng nghĩa khác."""

    def __init__(self, co: str, kd: Optional[str] = None):
        co = _SAU.sub(r"(?! \1(?!\\w))", dat_dau(co))
        kd = kd and _SAU.sub(r"(?! \1(?!\\w))", kd)
        self.co = re.compile(rf"(?<!\w)(?:{co})(?!\w)")
        self.kd = re.compile(rf"(?<!\w)(?:{bo_dau(co) if kd is None else kd})(?!\w)")

    @classmethod
    def tu_yaml(cls, x: Any) -> "Mau":
        return cls(x["co"], x.get("kd")) if isinstance(x, dict) else cls(str(x))

    def _r(self, c: Cau) -> re.Pattern:
        return self.kd if c.khong_dau else self.co

    def co_trong(self, c: Cau) -> bool:
        return bool(self._r(c).search(c.s))

    def tim(self, c: Cau) -> Iterator[re.Match]:
        return self._r(c).finditer(c.s)

    def bo(self, c: Cau) -> Cau:
        return c.voi(self._r(c).sub(" ", c.s))
