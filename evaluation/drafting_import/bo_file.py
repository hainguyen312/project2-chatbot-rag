"""Bộ file giả cho phần đọc file để soạn thảo (docs/specs/drafting-v1/10-sua-file-tai-len.md). Mọi tên, số, địa chỉ đều bịa.

`chinh.txt` để chỉnh quy tắc, `do.txt` chỉ để đo, `scan.txt` là bản scan. Mỗi file mở đầu bằng "### mã | loại | dạng" (loại "-": ngoài phạm vi).
Đánh dấu đáp án ngay trong chữ: {ô:chữ trong file}, {ô:chữ trong file:giá trị đúng} khi viết khác dạng chuẩn, {ô=lựa chọn:chữ làm chứng}.
[[ngoai]] ở cuối dòng: điều khoản mẫu không có, phải được nêu ra. Chỉ ở scan.txt: [[tay]]…[[/tay]] là chữ viết tay người dùng xác nhận, [[bo]]…[[/bo]] là chữ viết tay người dùng bỏ qua.
"""
from __future__ import annotations

import html
import io
import os
import re
import zipfile
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
DUOI_CA_NHAN = ("ho_ten", "can_cuoc", "dien_thoai", "dia_chi")


@dataclass
class Tep:
    ma: str
    loai: str
    dang: str
    chu: str = ""
    dung: dict[str, str] = field(default_factory=dict)              # ô → giá trị đúng
    cho: dict[str, tuple[str, str]] = field(default_factory=dict)   # ô → (chữ trong file, dòng chứa nó)
    ngoai: list[str] = field(default_factory=list)
    tay: list[str] = field(default_factory=list)
    bo: list[str] = field(default_factory=list)
    co_dau: str = ""

    @property
    def ten_file(self) -> str:
        return f"{self.ma}.{'pdf' if self.dang == 'scan' else self.dang}"


def _chuan(loai: str, o: str, chu: str) -> str:
    from services.drafting.types import LOAI

    k = next(t["kieu"] for t in LOAI[loai].khai_bao["truong"] if t["id"] == o)
    if k == "ngay":
        d, m, y = re.findall(r"\d+", chu)
        return f"{y}-{int(m):02d}-{int(d):02d}"
    if k in ("tien", "can_cuoc", "dien_thoai", "so_tai_khoan"):
        return re.sub(r"\D", "", chu)
    if k in ("thang", "so", "nam"):
        return str(int(re.search(r"\d+", chu)[0]))
    return chu


def _doc_dong(dong: str, t: Tep) -> str:
    """Bỏ dấu đáp án của một dòng, kể cả khi lồng nhau."""
    cho: list[tuple[str, str]] = []

    def mo(s: str, i: int) -> tuple[str, int]:
        ra = ""
        while i < len(s) and s[i] != "}":
            if s[i] != "{":
                ra += s[i]
                i += 1
                continue
            m = re.match(r"\{([a-z_]+)(?:=([a-z_0-9]+))?:", s[i:])
            trong, j = mo(s, i + m.end())
            if m[2]:
                t.dung[m[1]] = m[2]
            else:
                trong, _, chuan = trong.partition(":") if ":" in trong else (trong, "", "")
                t.dung[m[1]] = chuan or _chuan(t.loai, m[1], trong)
            cho.append((m[1], m[2] or trong))
            ra += trong
            i = j + 1
        return ra, i

    ra = mo(dong, 0)[0]
    for o, v in cho:
        t.cho[o] = (v, ra.strip())
    return ra


def doc(ten: str) -> list[Tep]:
    ds: list[Tep] = []
    with open(os.path.join(HERE, f"{ten}.txt"), encoding="utf-8") as f:
        for khuc in re.split(r"^### ", f.read(), flags=re.M)[1:]:
            dau, _, than = khuc.partition("\n")
            t = Tep(*[x.strip() for x in dau.split("|")])
            t.loai = "" if t.loai == "-" else t.loai
            dong = []
            for d in than.strip("\n").split("\n"):
                ngoai = "[[ngoai]]" in d
                d = _doc_dong(d.replace("[[ngoai]]", "").rstrip(), t)
                if ngoai:
                    t.ngoai.append(re.sub(r"^(?:Điều \d+\. |\d+\. |- )", "", d).strip())
                dong.append(d)
            t.chu = re.sub(r" {2,}", " ", "\n".join(dong))          # bộ đọc gộp khoảng trắng; đáp án phải khớp theo
            t.cho = {o: tuple(re.sub(r" {2,}", " ", x) for x in v) for o, v in t.cho.items()}
            t.co_dau = t.chu
            t.tay = re.findall(r"\[\[tay\]\](.*?)\[\[/tay\]\]", t.chu)
            t.bo = re.findall(r"\[\[bo\]\](.*?)\[\[/bo\]\]", t.chu)
            assert t.dang == "scan" or not (t.tay or t.bo), t.ma
            # đáp án khớp với chữ sau khi xác nhận vùng: chỗ bỏ qua là chỗ trống
            sach = lambda x: re.sub(r"\[\[/?tay\]\]", "", re.sub(r"\[\[bo\]\].*?\[\[/bo\]\]", "[không đọc được]", x))          # noqa: E731
            t.chu = sach(t.chu)
            t.cho = {o: tuple(sach(x) for x in v) for o, v in t.cho.items()}
            t.dung = {o: sach(v) for o, v in t.dung.items()}
            ds.append(t)
    assert len({t.ma for t in ds}) == len(ds)
    return ds


def ca_nhan(t: Tep) -> list[str]:
    """Giá trị nhận dạng thật có trong file, để xem bộ che bỏ sót gì."""
    ds = [t.cho[o][0] for o in t.dung if o.endswith(tuple("_" + d for d in DUOI_CA_NHAN)) or o == "so_tai_khoan"]
    if not t.loai:                                         # file ngoài phạm vi không đánh dấu ô: lấy theo dạng
        ds = re.findall(r"(?<!\d)0\d{11}(?!\d)|(?<=Ông )[A-ZĐ]\w+(?: [A-ZĐ]\w+)+|(?<=Bà )[A-ZĐ]\w+(?: [A-ZĐ]\w+)+", t.chu)
    return list(dict.fromkeys(ds))


def docx(chu: str) -> bytes:
    w = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    than = "".join(f'<w:p><w:r><w:t xml:space="preserve">{html.escape(d)}</w:t></w:r></w:p>' for d in chu.split("\n"))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:document {w}><w:body>{than}</w:body></w:document>')
    return buf.getvalue()


def du_lieu(t: Tep) -> bytes:
    """Nội dung file để gửi. PDF có chữ được in sẵn bằng Chrome vào thư mục pdf/ (xem in_pdf.mjs)."""
    if t.dang == "docx":
        return docx(t.chu)
    if t.dang == "scan":
        return anh_scan(t)[0]
    if t.dang == "txt":
        return t.chu.encode("utf-8")
    with open(os.path.join(HERE, "pdf", f"{t.ma}.pdf"), "rb") as f:
        return f.read()


def anh_scan(t: Tep) -> tuple[bytes, list[list[tuple[str, tuple, bool]]]]:
    """Bản scan giả: một trang ảnh trong PDF (chữ viết tay màu mực xanh, phông nghiêng), kèm các từ và khung để thay Tesseract.
    Máy này không có Tesseract nên phần OCR là giả: chữ in đọc đúng, chữ viết tay đọc sai."""
    from PIL import Image, ImageDraw, ImageFont

    W, H = 1654, 2339
    img = Image.new("RGB", (W, H), "white")
    ve = ImageDraw.Draw(img)
    in_, tay = ImageFont.truetype("C:/Windows/Fonts/times.ttf", 32), ImageFont.truetype("C:/Windows/Fonts/ariali.ttf", 38)
    y, dong = 130, []
    for d in t.co_dau.split("\n"):
        x, tu = 130, []
        viet = False
        for w in re.sub(r"(\[\[/?(?:tay|bo)\]\])", r" \1 ", d).split():
            if re.fullmatch(r"\[\[/?(?:tay|bo)\]\]", w):
                viet = not w.startswith("[[/")
                continue
            f = tay if viet else in_
            dai = ve.textlength(w, font=f)
            if x + dai > W - 130:
                dong.append(tu)
                x, y, tu = 130, y + 62, []
            ve.text((x, y - (4 if viet else 0)), w, font=f, fill=(25, 45, 165) if viet else (15, 15, 15))
            tu.append((w, (x, y, x + dai, y + 38), viet))
            x += dai + 11
        dong.append(tu)
        y += 66
    assert y < H, t.ma
    buf = io.BytesIO()
    img.save(buf, format="PDF", resolution=200)
    return buf.getvalue(), [d for d in dong if d]


def ocr_gia(dong: list, rong: int = 1654):
    from services.contract_review import ocr_regions as R

    def doc_anh(img: object, psm: int = 3) -> list:
        k = img.width / rong
        return [[R.Tu("".join(reversed(w)) if v else w, tuple(z * k for z in b), 0.4 if v else 0.95) for w, b, v in d] for d in dong]
    return doc_anh


def tra_loi_ly_tuong(t: Tep) -> dict:
    """Điều một mô hình đọc đúng hoàn toàn sẽ trả về: để đo riêng phần kiểm của code, không gọi mạng."""
    from services.drafting.nhap_tep import DUOI, _tien_to

    tt = _tien_to(t.loai)
    ben, o = [], []
    for p in sorted(tt.values(), key=lambda p: t.chu.find(t.cho.get(p + "ho_ten", ("￿",))[0])):
        ben.append({d: {"v": t.cho[p + d][0], "trich": t.cho[p + d][1]} for d in DUOI if p + d in t.cho})
    ca = {p + d for p in tt.values() for d in DUOI}
    for k, (v, trich) in t.cho.items():
        if k not in ca:
            cau = next((c for c in re.split(r"(?<=[.;]) ", trich) if re.search(rf"(?<![\w.]){re.escape(v)}", c)), trich) if t.dung[k] != v else trich
            o.append({"o": k, "v": v, "trich": cau})
    return {"o": o, "ben": ben, "muc_co": []}
