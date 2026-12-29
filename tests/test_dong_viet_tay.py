"""Tách dòng viết tay và ảnh cắt (dong_viet_tay.py): mỗi ảnh đúng một dòng, đủ nét, không dính dòng bên cạnh. Trang giả tự vẽ."""
from __future__ import annotations

import io

import numpy as np
import pytest
from PIL import Image, ImageDraw

from services import doc_review as dr
from services.contract_review import dong_viet_tay as D, handwriting as H, ocr_regions as R, v2

H_IN, XANH, DO, GIAY = 34, (30, 50, 170), (190, 30, 30), (250, 250, 248)


class Trang:
    """Mẫu in: nhãn là khối đen, chỗ điền là dải chấm; chữ tay là nét cong liền từng từ, có dấu phía trên và móc phía dưới."""

    def __init__(self, w=1200, h=900, nen=GIAY, do_doc=0.0, cong=0.0):
        self.img = Image.new("RGB", (w, h), nen)
        self.d, self.dong, self.do_doc, self.cong, self.w = ImageDraw.Draw(self.img), [], do_doc, cong, w

    def _y(self, x, y):
        return y + self.do_doc * x + self.cong * ((x - self.w / 2) / (self.w / 2)) ** 2

    def nhan(self, y, chu, x=60, cham_toi=None, conf=0.95):
        ln = []
        for t in chu.split():
            w = 14 * len(t)
            for k in range(len(t)):
                yy = self._y(x + 14 * k, y)
                self.d.rectangle([x + 14 * k, yy + 6, x + 14 * k + 9, yy + H_IN], fill=(15, 15, 15))
            yy = self._y(x, y)
            ln.append(R.Tu(t, (x, yy, x + w - 4, yy + H_IN), conf))
            x += w + 10
        for cx in range(x, cham_toi or x, 12):
            self.d.rectangle([cx, self._y(cx, y) + H_IN - 4, cx + 3, self._y(cx, y) + H_IN], fill=(60, 60, 60))
        self.dong.append(ln)
        return x

    def tay(self, y, x, so_tu=3, mau=XANH, cao=38, dau=(), moc=(), dai=90):
        """Trả khung thật của dòng chữ tay, tính cả dấu và móc."""
        ys = []
        for t in range(so_tu):
            x0 = x + t * (dai + 26)
            p = [(px, self._y(px, y) + (0 if k % 2 else -cao)) for k, px in enumerate(range(x0, x0 + dai + 1, 15))]
            self.d.line(p, fill=mau, width=5, joint="curve")
            ys += [q[1] for q in p]
            if t in dau:
                b = self._y(x0 + 40, y) - cao - 20
                self.d.line([(x0 + 34, b + 10), (x0 + 52, b)], fill=mau, width=5)
                ys.append(b)
            if t in moc:
                b = self._y(x0 + 45, y)
                self.d.line([(x0 + 45, b), (x0 + 43, b + 34), (x0 + 28, b + 30)], fill=mau, width=5)
                ys.append(b + 34)
        return x, min(ys), x + so_tu * (dai + 26) - 26, max(ys)

    def chay(self):
        p = R.phan_tich_anh(self.img, ocr=lambda im: [list(x) for x in self.dong])
        text, vs = R.detect([p])
        return p, text, vs


def muc(im, mau=None):
    a = np.asarray(im.convert("RGB")).astype(int)
    if mau == "do":
        return (a[:, :, 0] - a[:, :, 2]) > 60
    if mau == "xanh":
        return (a[:, :, 2] - a[:, :, 0]) > 60
    return a.min(axis=2) < 150


def cat(p, v, tu_in=()):
    d = next(d for d in p.muc.dong if d.id == v.dong_tay)
    return D.cat(p.muc.rgb, p.muc.nen, p.muc, d, tu_in)


def _hai_dong(khe, **kw):
    """Hai dòng viết tay sát nhau; dòng dưới viết mực đỏ để kiểm được nét của nó có lọt vào ảnh dòng trên không."""
    t = Trang(**kw)
    for k in range(3):
        t.nhan(560 + 70 * k, "Điều khoản in sẵn của mẫu hợp đồng")
    x = t.nhan(200, "Họ và tên", cham_toi=1000)
    a = t.tay(200 + H_IN, x + 20, moc=(1,))
    x = t.nhan(200 + khe, "Địa chỉ", cham_toi=1000)
    b = t.tay(200 + khe + H_IN, x + 20, mau=DO, dau=(0, 2))
    return t, a, b


@pytest.mark.parametrize("khe", [110, 84, 78])
def test_two_close_lines_become_two_crops_without_each_other(khe):
    t, *_ = _hai_dong(khe)
    p, _, vs = t.chay()
    assert [v.nhan for v in vs] == ["Họ và tên", "Địa chỉ"]
    tren, duoi = (cat(p, v) for v in vs)
    goc = np.asarray(t.img)
    assert muc(tren, "do").sum() <= 5 and muc(duoi, "xanh").sum() <= 5            # nét dòng bên đã tô bằng nền giấy
    # Không mất nét: số điểm mực trong ảnh cắt bằng số điểm mực của dòng trên trang gốc
    assert muc(tren, "xanh").sum() >= 0.97 * muc(Image.fromarray(goc), "xanh").sum()
    assert muc(duoi, "do").sum() >= 0.97 * muc(Image.fromarray(goc), "do").sum()


def test_touching_lines_keep_ink_when_unsure():
    """Móc của dòng trên chạm nét dòng dưới: vẫn hai vùng, và không dòng nào bị xoá nét của chính nó."""
    t, *_ = _hai_dong(70)
    p, _, vs = t.chay()
    assert [v.nhan for v in vs] == ["Họ và tên", "Địa chỉ"]
    tren, duoi = (cat(p, v) for v in vs)
    assert muc(duoi, "do").sum() >= 0.95 * muc(t.img, "do").sum()
    assert muc(tren, "xanh").sum() + muc(duoi, "xanh").sum() >= 0.95 * muc(t.img, "xanh").sum()


def test_marks_and_descenders_of_the_line_are_kept():
    t = Trang()
    x = t.nhan(200, "Bằng chữ", cham_toi=1000)
    t.nhan(400, "Điều khoản in sẵn của mẫu")
    t.tay(200 + H_IN, x + 20, so_tu=5, dau=(0, 1, 4), moc=(0, 4))
    p, _, vs = t.chay()
    assert len(vs) == 1 and vs[0].nhan == "Bằng chữ"
    im = cat(p, vs[0])
    assert muc(im, "xanh").sum() >= 0.97 * muc(t.img, "xanh").sum()
    xs = np.flatnonzero(muc(im, "xanh").any(axis=0))
    assert xs[0] >= 3 and im.width - xs[-1] >= 4                              # nét đầu, nét cuối không sát mép
    assert xs[0] <= 1.5 * H_IN and im.width - xs[-1] <= 1.5 * H_IN            # lề ngang nhỏ: chữ to trong khung


@pytest.mark.parametrize("kw", [{"do_doc": 0.05}, {"do_doc": -0.045}, {"cong": 40}], ids=["nghieng", "nghieng_nguoc", "cong"])
def test_sloped_or_curved_page_keeps_one_line_per_crop(kw):
    t, *_ = _hai_dong(84, **kw)
    p, _, vs = t.chay()
    assert [v.nhan for v in vs] == ["Họ và tên", "Địa chỉ"]
    tren, duoi = (cat(p, v) for v in vs)
    assert muc(tren, "do").sum() <= 5 and muc(duoi, "xanh").sum() <= 5
    assert muc(tren, "xanh").sum() >= 0.93 * muc(t.img, "xanh").sum()         # nắn dòng nội suy lại điểm ảnh
    assert tren.height <= 3.6 * H_IN                                          # cắt theo độ nghiêng, không phải khung thẳng ôm cả dốc


def test_one_value_split_by_spaces_is_one_region():
    t = Trang()
    x = t.nhan(200, "Địa chỉ", cham_toi=1100)
    t.nhan(400, "Điều khoản in sẵn của mẫu")
    t.tay(200 + H_IN, x + 10, so_tu=2)
    t.tay(200 + H_IN, x + 330, so_tu=2)
    _, text, vs = t.chay()
    assert len(vs) == 1 and text.count(R.CHO_TRONG) == 1


def test_two_fields_on_one_row_stay_apart():
    t = Trang()
    x = t.nhan(200, "Bên A", cham_toi=520)
    t.tay(200 + H_IN, x + 10, so_tu=2)
    ln = t.dong[-1]
    x = t.nhan(200, "Điện thoại", x=560, cham_toi=1100)
    t.dong[-2:] = [ln + t.dong[-1]]
    t.tay(200 + H_IN, x + 10, so_tu=2, mau=DO)
    t.nhan(400, "Điều khoản in sẵn của mẫu")
    p, _, vs = t.chay()
    assert [v.nhan for v in vs] == ["Bên A", "Điện thoại"]
    assert muc(cat(p, vs[0]), "do").sum() == 0 and muc(cat(p, vs[1]), "xanh").sum() == 0


def test_printed_words_and_dot_leaders_alone_are_not_regions():
    t = Trang()
    t.nhan(150, "Số", cham_toi=400)
    t.nhan(250, "HỢP ĐỒNG DỊCH VỤ")
    t.nhan(350, "Địa chỉ", cham_toi=1100)
    _, text, vs = t.chay()
    assert vs == [] and R.CHO_TRONG not in text


def test_dark_desk_corner_is_not_a_region():
    t = Trang()
    x = t.nhan(200, "Mã số thuế", cham_toi=900)
    for k in range(4):
        t.nhan(320 + 70 * k, "Điều khoản in sẵn của mẫu hợp đồng")
    t.tay(200 + H_IN, x + 20)
    t.d.polygon([(1200, 640), (1200, 900), (900, 900)], fill=(55, 40, 35))
    _, _, vs = t.chay()
    assert [v.nhan for v in vs] == ["Mã số thuế"]


def test_dark_corner_read_as_a_word_is_dropped():
    """Tesseract đọc góc bàn thành một "từ" to, tin cậy thấp: không thành vùng."""
    t = Trang()
    for k in range(4):
        t.nhan(320 + 70 * k, "Điều khoản in sẵn của mẫu hợp đồng")
    t.d.polygon([(0, 0), (400, 0), (0, 170)], fill=(55, 40, 35))
    t.dong.insert(0, [R.Tu("“M7", (0, 0, 420, 175), 0.16)])
    _, text, vs = t.chay()
    assert vs == [] and "M7" not in text


def _chu(t, x, y, cao=38, mau=XANH, rong=30):
    """Một chữ rời: nét gấp khúc cao `cao`, chân ở y."""
    t.d.line([(x, y), (x + rong // 3, y - cao), (x + 2 * rong // 3, y), (x + rong, y - cao)], fill=mau, width=5, joint="curve")


def test_pale_digits_on_the_dots_are_pen_not_print():
    """Ảnh chụp làm nhạt mực: dãy chữ số thẳng chân, đều nhau trên dải chấm vẫn là chữ tay, không bị coi là chữ in đậm viền màu."""
    t = Trang()
    x = t.nhan(200, "Mã số thuế", cham_toi=800)
    for k in range(3):
        t.nhan(320 + 70 * k, "Điều khoản in sẵn của mẫu")
    for k in range(10):
        _chu(t, x + 20 + 40 * k, 200 + H_IN, cao=36, mau=(105, 105, 124), rong=24)
    _, _, vs = t.chay()
    assert len(vs) == 1 and vs[0].box[2] - vs[0].box[0] >= 36 * 10


def test_first_letter_glued_to_the_line_above_is_not_lost():
    """"mại" viết chồng lên chữ "T" của dòng dưới: dòng dưới vẫn phải còn chữ đầu, dòng trên vẫn đủ nét."""
    t = Trang()
    for k in range(3):
        t.nhan(560 + 70 * k, "Điều khoản in sẵn của mẫu hợp đồng")
    x = t.nhan(200, "Công ty", cham_toi=1000)
    for k in range(5):
        _chu(t, x - 150 + 40 * k, 188, cao=30)                               # dòng viết thêm phía trên
    t.d.line([(x + 50, 188), (x + 60, 160), (x + 70, 188), (x + 80, 160), (x + 90, 188)], fill=XANH, width=5)
    t.d.line([(x + 88, 188), (x + 88, 200 + H_IN)], fill=XANH, width=4)      # nét sổ chữ "T" mọc ra từ chữ cuối dòng trên
    for k in range(5):
        _chu(t, x + 108 + 45 * k, 200 + H_IN)
    p, _, vs = t.chay()
    tren, duoi = sorted(vs, key=lambda v: v.box[1] + v.box[3])
    assert len(vs) == 2 and duoi.box[0] <= x + 90 and tren.box[2] >= x + 88


def test_mark_hanging_between_two_lines_stays_in_both():
    """Nét cỡ dấu ngay dưới chữ dòng trên và ngay trên chữ dòng dưới: móc chữ "g" hay dấu hỏi, không chắc thì giữ cả hai."""
    t = Trang()
    for k in range(3):
        t.nhan(560 + 70 * k, "Điều khoản in sẵn của mẫu hợp đồng")
    x = t.nhan(200, "Công ty", cham_toi=1000)
    t.tay(200 + H_IN, x + 20, so_tu=4)
    x2 = t.nhan(278, "Họ và tên", cham_toi=1000)
    t.tay(278 + H_IN, x2 + 20, so_tu=4)
    g = x + 20 + 2 * 116 + 60
    t.d.line([(g - 2, 224), (g + 2, 232), (g, 252)], fill=DO, width=5)
    p, _, vs = t.chay()
    assert len(vs) == 2 and all(muc(cat(p, v), "do").sum() >= 60 for v in vs)


@pytest.mark.parametrize("chu,conf", [("7", 0.87), ("TT.", 0.3), ("c~", 0.71)])
def test_pale_mark_misread_as_print_stays_with_its_line(chu, conf):
    """Dấu viết nhạt trên ảnh chụp bị Tesseract đọc thành chữ: vẫn là dấu của dòng, không bị tô mất."""
    t = Trang()
    for i, y in enumerate((200, 320, 440)):
        x = t.nhan(y, "Bằng chữ là", cham_toi=1000)
        if i == 1:
            t.tay(y + H_IN - 2, x + 30)
            o = (x + 60, y - 28, x + 84, y - 16)                # dấu: xám hơi xanh, gần như màu chữ in
            t.d.line([(o[0], o[3]), (o[2], o[1])], fill=(92, 95, 104), width=6)
            t.dong.append([R.Tu(chu, (o[0] - 3, o[1] - 4, o[2] + 3, o[3] + 4), conf)])
    p, _, vs = t.chay()
    assert len(vs) == 1 and vs[0].box[1] <= o[1] + 2
    a = np.asarray(cat(p, vs[0]).convert("RGB")).astype(int)
    assert ((abs(a - np.array([92, 95, 104])).max(axis=2) <= 12).sum()) > 60


def test_no_region_inside_another():
    t, *_ = _hai_dong(84)
    t.d.line([(500, 214), (540, 206)], fill=XANH, width=4)                    # nét gạch rời giữa dòng
    p, _, vs = t.chay()
    ks = [v.box for v in vs]
    for a in ks:
        for b in ks:
            assert a is b or not (b[0] <= a[0] and b[1] <= a[1] and a[2] <= b[2] and a[3] <= b[3])


def test_blue_number_between_printed_words_still_needs_confirmation():
    """Tesseract đọc chắc một số nhỏ viết bằng bút xanh: không được coi là chữ in."""
    t = Trang()
    x = t.nhan(200, "ngày")
    t.d.line([(x + 6, 206), (x + 6, 232)], fill=XANH, width=4)
    t.d.line([(x + 14, 210), (x + 20, 204), (x + 26, 210), (x + 14, 232), (x + 28, 232)], fill=XANH, width=4)
    so = R.Tu("12", (x, 200, x + 32, 200 + H_IN), 0.95)
    ln = t.dong.pop()
    t.nhan(200, "tháng 3 năm 2025", x=x + 44)
    t.dong[-1] = [*ln, so, *t.dong[-1]]
    y = t.nhan(320, "Họ và tên", cham_toi=1000)
    t.tay(320 + H_IN, y + 20)
    _, text, vs = t.chay()
    merged, _ = H.ghep(text, vs, {})
    assert len(vs) == 2 and f"ngày {R.CHO_TRONG} tháng 3" in merged


def test_ocr_junk_beside_the_pen_never_reaches_the_text():
    t = Trang()
    x = t.nhan(200, "Mã số thuế", cham_toi=900)
    t.nhan(400, "Điều khoản in sẵn của mẫu")
    k = t.tay(200 + H_IN, x + 20)
    t.dong[0].append(R.Tu("24", (k[0] + 20, 196, k[0] + 60, 236), 0.42))      # mẩu số đọc từ vết bút
    _, text, vs = t.chay()
    assert "24" not in text and len(vs) == 1


# ---------- Ảnh chụp nền xám đặt trong trang có viền trắng ----------

def test_grey_photo_on_white_page_is_balanced_only_for_ocr():
    t = Trang(w=1000, h=800, nen=(150, 148, 140))
    x = t.nhan(200, "Mã số thuế", cham_toi=800)
    for k in range(3):
        t.nhan(320 + 70 * k, "Điều khoản in sẵn của mẫu")
    t.tay(200 + H_IN, x + 20)
    trang = Image.new("RGB", (1200, 1200), "white")
    trang.paste(t.img, (100, 200))
    dong = [[R.Tu(w.text, (w.box[0] + 100, w.box[1] + 200, w.box[2] + 100, w.box[3] + 200), w.conf) for w in ln] for ln in t.dong]
    vao = []
    p = R.phan_tich_anh(trang, ocr=lambda im: (vao.append(np.asarray(im)), [list(x) for x in dong])[1])
    assert vao[0][900, 600].min() >= 250 and vao[0].shape[:2] == (1200, 1200)            # nền xám thành trắng, toạ độ giữ nguyên
    assert vao[0][200 + 200 + 20, 100 + 60 + 4].max() < 60                                # chữ in vẫn đen
    assert np.array_equal(np.asarray(p.muc.rgb), np.asarray(trang))                       # ảnh cắt vẫn từ ảnh gốc
    _, vs = R.detect([p])
    assert [v.nhan for v in vs] == ["Mã số thuế"]
    assert abs(int(np.asarray(cat(p, vs[0]))[2, 2, 0]) - 150) < 12


# ---------- Sản phẩm: ảnh hiện cho người dùng là ảnh đưa vào mô hình ----------

def _png(img):
    b = io.BytesIO()
    img.save(b, "PNG")
    return b.getvalue()


@pytest.fixture
def co(monkeypatch):
    for k in ("DOC_REVIEW_V2", "DOC_REVIEW_HANDWRITING", "DOC_REVIEW_IMAGES", "DOC_REVIEW_HANDWRITING_OCR"):
        monkeypatch.setenv(k, "true")


def test_model_reads_exactly_the_image_the_user_sees(co, monkeypatch):
    from services.contract_review import vietocr as V

    t, *_ = _hai_dong(84, w=R.RONG_ANH)
    tl = H.doc_tai_lieu(_png(t.img), "a.png", "image/png", ocr=lambda im: [list(x) for x in t.dong])
    assert len(tl.vung) == 2
    for v in tl.vung:
        im = Image.open(io.BytesIO(tl.anh[v.id]))
        assert tl.khung_vietocr[v.id] == (0, 0, im.width, im.height) and im.width <= H.HIEN_RONG_TOI_DA
    thay = []
    monkeypatch.setattr(V, "san_sang", lambda: True)
    monkeypatch.setattr(V, "recognize", lambda im, s=None: (thay.append(im), V.NhanDang("0123", [0.9], 0.9))[1])
    H.goi_y({"vung": tl.vung, "anh": tl.anh, "khung": tl.khung_vietocr})
    assert len(thay) == 2
    assert muc(thay[0], "do").sum() <= 5 and muc(thay[1], "xanh").sum() <= 5


def test_blurry_photo_gets_a_clear_message(co, monkeypatch):
    img = Image.new("RGB", (R.RONG_ANH, 900), GIAY)
    that = H.doc_tai_lieu
    monkeypatch.setattr(H, "doc_tai_lieu", lambda d, f, c, **k: that(d, f, c, ocr=lambda im: [[R.Tu("Hợp", (60, 60, 120, 90), 0.9)]], **k))
    with pytest.raises(dr.ReviewError, match="^Ảnh chụp chưa đủ rõ để đọc chữ. Bạn chụp lại thẳng, đủ sáng, thấy trọn trang giấy, hoặc gửi file Word.$"):
        v2.doc_scan(_png(img), "a.png", "image/png")
    assert dr.MIN_DOC_CHARS == 200
