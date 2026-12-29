"""Tách nét bút thành từng DÒNG viết tay và cắt mỗi vùng thành ảnh chỉ có đúng dòng đó (03-thiet-ke.md mục 9).

Đầu vào là điểm ảnh của trang và chữ in Tesseract đã đọc; không đọc chữ tay. Các bước:
1. `phan_tich`: nhãn cụm mực liền, đo độ lệch màu so với nền giấy; bỏ mảng tối ngoài tờ giấy.
2. Cụm bút = cụm có màu rõ, hoặc cụm lệch màu nhẹ đứng cùng dòng với nét bút (ảnh chụp làm nhạt mực), hoặc cụm đen
   Tesseract không đọc ra và không xếp thẳng hàng như chữ in. Chấm in của chỗ điền không phải nét bút.
3. Gom cụm chính thành dòng theo độ nghiêng của trang, nối các đoạn của cùng một dòng nếu giữa chúng không có chữ in;
   nét dính hai dòng được cắt ở khe giữa khi chỗ dính mảnh, dính dày thì giữ nguyên ở cả hai.
4. Dấu thanh, chấm nhỏ về dòng gần nhất theo chiều dọc; không chắc thì coi là của cả hai dòng (không xoá).
5. `cat`: khung ôm nét của dòng, nét của dòng khác lọt vào khung tô bằng màu nền giấy, dòng nghiêng hoặc cong được nắn.
Không ghi log chữ hay ảnh.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Sequence

from services.contract_review import ocr_regions as R

Box = R.Box


@dataclass(frozen=True)
class NguongDong:
    """Chiều dài tính theo h = trung vị chiều cao từ in của trang."""
    lech_nhe: float = 6.0          # cụm lệch màu nhẹ: chỉ là bút khi đứng cạnh nét bút cùng dòng
    dau_lech: float = 5.0          # nét còn sắc mực chừng này: từ OCR đọc kém trùm lên nó không phải chữ in
    muc_ro: float = 28.0           # cụm lệch màu chừng này chắc chắn là mực bút, không phải mép giấy hay bóng
    lech_ro: float = 30.0          # từ OCR lệch màu hơn chữ in của trang chừng này: là nét bút dù Tesseract đọc chắc
    chinh_cao: float = 0.6         # cụm chính (thân chữ) cao ≥; thấp hơn là dấu, chấm
    cao_max: float = 7.0           # cụm cao hơn: không phải chữ
    rong_max: float = 0.6          # cụm rộng hơn × bề rộng trang: không phải chữ
    noi_gan: float = 2.5           # nối hai cụm chính liền nhau trên cùng dòng khi cách nhau ≤
    noi_xa: float = 5.0            # nối hai đoạn cùng dòng, không có chữ in ở giữa, khi cách nhau ≤
    lech_dong: float = 0.55        # hai cụm cùng dòng: tâm thân chữ lệch ≤ × chiều cao thân điển hình
    dau_xa: float = 1.3            # dấu cách thân chữ ≤
    khong_chac: float = 0.75       # khoảng cách tới dòng thứ hai × hệ số này < dòng thứ nhất: không chắc, giữ ở cả hai
    dinh_manh: float = 0.45        # chỗ dính hai dòng rộng ≤ thì cắt được
    le_ngang: float = 0.6          # lề ảnh cắt
    le_doc: float = 0.18
    nan_tu: float = 0.12           # nắn khi dòng lệch ≥ × h giữa hai đầu
    thang_hang: float = 0.1        # chữ in: chân các chữ lệch nhau ≤


@dataclass
class DongTay:
    """Một giá trị viết tay trên một dòng."""
    id: int
    cum: set[int]                  # nhãn các cụm mực của dòng
    chinh: set[int]                # trong đó: cụm chính
    box: Box                       # khung ôm mọi nét của dòng
    chan: tuple[float, float, float]   # y chân chữ = a·x² + b·x + c
    den: bool = False              # nét không có màu


@dataclass
class TrangMuc:
    lab: object                    # H×W int32, nhãn cụm (0 = nền)
    khung: object                  # (n+1)×4: x0, y0, x1, y1
    px: object                     # số điểm mỗi cụm
    lech: object                   # độ lệch màu trung bình
    h: float
    nghieng: tuple[float, float]   # độ nghiêng dòng tại y = a + b·y
    dong: list[DongTay] = field(default_factory=list)
    but: Optional[object] = None   # H×W bool: điểm mực bút
    cham: set[int] = field(default_factory=set)      # chấm in của chỗ điền
    doc: list[Box] = field(default_factory=list)     # khung từ in (kể cả đọc kém), không gồm từ rác đọc từ nét bút
    rgb: Optional[object] = None   # ảnh gốc và nền giấy của nó, để cắt
    nen: Optional[object] = None


# ---------- Tờ giấy trong ảnh ----------

def khung_anh(rgb) -> tuple[int, int, int, int]:
    """Khung ảnh chụp đặt trong trang có viền trắng tinh (PDF tạo từ ảnh). Không có viền → cả trang."""
    import numpy as np

    H, W = rgb.shape[:2]
    toi = rgb[::2, ::2].min(axis=2) < 250
    hang, cot = np.flatnonzero(toi.mean(axis=1) > 0.02), np.flatnonzero(toi.mean(axis=0) > 0.02)
    if hang.size == 0 or cot.size == 0:
        return 0, 0, W, H
    x0, x1, y0, y1 = int(cot[0]) * 2, min(W, int(cot[-1]) * 2 + 2), int(hang[0]) * 2, min(H, int(hang[-1]) * 2 + 2)
    # Chỉ là ảnh đặt trong viền khi mép khung là nền xám liền (trang in thường có chữ cách mép, nền mép vẫn trắng).
    d = 12
    if y1 - y0 < 8 * d or x1 - x0 < 8 * d:
        return 0, 0, W, H
    dai = [rgb[y0 + 2:y0 + d, x0:x1], rgb[y1 - d:y1 - 2, x0:x1], rgb[y0:y1, x0 + 2:x0 + d], rgb[y0:y1, x1 - d:x1 - 2]]
    if sum(float(np.median(s)) < 245 for s in dai) < 3:
        return 0, 0, W, H
    return x0, y0, x1, y1


def ngoai_giay(rgb):
    """Mảng tối đặc: mặt bàn, góc nền ngoài tờ giấy, ảnh in. bool H×W, đã nới ra vành chuyển tiếp."""
    import numpy as np
    from scipy import ndimage

    H, W = rgb.shape[:2]
    small = rgb[::8, ::8].astype(np.float32).mean(axis=2)
    nen = ndimage.maximum_filter(small, size=5)
    giay = float(np.percentile(nen, 60))
    toi = nen < 0.6 * giay                     # nền tối cả một khoảng ≥ 40 px: không nét bút nào dày như vậy
    toi = ndimage.binary_dilation(toi, iterations=7) if toi.any() else toi
    return np.repeat(np.repeat(toi, 8, axis=0), 8, axis=1)[:H, :W]


# ---------- Độ nghiêng của trang ----------

def do_nghieng(dong: Sequence[Sequence[R.Tu]], h: float) -> tuple[float, float]:
    """Độ nghiêng dòng chữ in tại độ cao y: a + b·y (ảnh chụp phối cảnh: mỗi độ cao một độ nghiêng)."""
    import numpy as np

    ys, ss = [], []
    for ln in dong:
        w = [x for x in ln if x.nguon == "ocr" and (x.conf or 0) >= 0.6 and any(c.isalnum() for c in x.text)
             and 0.5 * h <= x.box[3] - x.box[1] <= 1.8 * h]
        if len(w) < 3 or w[-1].box[0] - w[0].box[0] < 6 * h:
            continue
        c = np.array([((x.box[0] + x.box[2]) / 2, (x.box[1] + x.box[3]) / 2) for x in w])
        i, j = np.triu_indices(len(c), 1)
        dx = c[j, 0] - c[i, 0]
        ok = dx > 3 * h
        if ok.any():
            ys.append(c[:, 1].mean())
            ss.append(float(np.median((c[j, 1] - c[i, 1])[ok] / dx[ok])))
    if not ss:
        return 0.0, 0.0
    ya, sa = np.array(ys), np.array(ss)
    if len(ss) < 5:
        return float(np.median(sa)), 0.0
    i, j = np.triu_indices(len(ya), 1)
    ok = np.abs(ya[j] - ya[i]) > 3 * h
    b = float(np.median((sa[j] - sa[i])[ok] / (ya[j] - ya[i])[ok])) if ok.any() else 0.0
    b = max(-3e-5, min(3e-5, b))
    return float(np.median(sa - b * ya)), b


# ---------- Phân tích ----------

def _than(cot_hang, y0: int) -> tuple[float, float, float]:
    """Từ số điểm mực mỗi hàng: (đầu thân, tâm, chân thân), bỏ 12% mực ở hai đầu (móc g, y; nét cao)."""
    import numpy as np

    c = np.cumsum(cot_hang)
    t = c[-1]
    return tuple(y0 + float(np.searchsorted(c, q * t)) for q in (0.12, 0.5, 0.88))  # type: ignore[return-value]


def _tu_in(dong, h: float) -> list[Box]:
    """Từ in đáng tin: có chữ/số, tin cậy ≥ 0,6, cỡ bình thường."""
    return [w.box for ln in dong for w in ln
            if w.nguon == "ocr" and (w.conf or 0) >= 0.6 and any(c.isalnum() for c in w.text)
            and w.box[3] - w.box[1] <= 1.8 * h and not w.colored]


def _mat_na_khung(shape, boxes: Sequence[Box], pad: float = 0.0):
    import numpy as np

    m = np.zeros(shape, dtype=bool)
    for x0, y0, x1, y1 in boxes:
        m[max(0, int(y0 - pad)):int(y1 + pad) + 1, max(0, int(x0 - pad)):int(x1 + pad) + 1] = True
    return m


def phan_tich(lab, khung, px, lech, mau_cum, dong: Sequence[Sequence[R.Tu]], h: float,
              ng: NguongDong = NguongDong()) -> TrangMuc:
    """`lab`, `khung`, `px`, `lech`: cụm mực của trang; `mau_cum[i]`: cụm i có màu rõ. `dong`: chữ Tesseract."""
    import numpy as np
    from scipy import ndimage

    n = len(px) - 1
    H, W = lab.shape
    tm = TrangMuc(lab, khung, px, lech, h, do_nghieng(dong, h))
    if n <= 0 or h <= 0:
        tm.but = np.zeros((H, W), dtype=bool)
        return tm
    idx = np.arange(n + 1)
    cao, rong = khung[:, 3] - khung[:, 1], khung[:, 2] - khung[:, 0]
    cham = _cham_in(khung, px, h)
    cds = np.array(sorted(cham), dtype=int)
    ccx, ccy = (khung[cds, 0] + khung[cds, 2]) / 2, (khung[cds, 1] + khung[cds, 3]) / 2

    def tren_cham(b, it_nhat: int = 2) -> bool:
        """Đứng trên dải chấm in của chỗ điền."""
        return int(((ccx >= b[0] - 0.5 * h) & (ccx <= b[2] + 0.5 * h) & (np.abs(ccy - b[3]) <= 0.55 * h)).sum()) >= it_nhat

    def lech_tb(b) -> float:
        o = lab[max(0, int(b[1])):int(b[3]) + 1, max(0, int(b[0])):int(b[2]) + 1]
        o = o[o > 0]
        return float(lech[o].mean()) if o.size else 0.0

    tm.cham = cham
    # Chữ tay nhạt có khi được Tesseract đọc với tin cậy cao: lệch màu và nằm trên dải chấm thì không phải chữ in.
    # Cũng vậy với từ lệch màu hẳn so với chữ in cả trang ("ngày 12 tháng 3" mà 12 viết bằng bút xanh).
    tu_in = [(b, lech_tb(b)) for b in _tu_in(dong, h)]
    ro_mau = ng.lech_ro + 2 * (float(np.median([v for _, v in tu_in])) if tu_in else 0.0)
    in_box = [b for b, v in tu_in if not (v >= ng.lech_nhe and tren_cham(b) or v >= ro_mau)]
    trong_in = ndimage.mean(_mat_na_khung((H, W), in_box, 0.05 * h), lab, idx) if in_box else np.zeros(n + 1)
    # Khung mọi từ OCR (kể cả đọc kém): nét đen nằm trong đó là chữ in đọc kém hoặc chữ tay đen → đi đường từ OCR.
    moi = [w.box for ln in dong for w in ln if w.nguon == "ocr" and w.box[3] - w.box[1] <= 2.2 * h]
    trong_ocr = ndimage.mean(_mat_na_khung((H, W), moi, 0.12 * h), lab, idx) if moi else np.zeros(n + 1)
    cao_mau = cao[mau_cum & (cao >= ng.chinh_cao * h) & (cao <= 4 * h)]
    hl = max(h, min(2.4 * h, float(np.median(cao_mau)))) if cao_mau.size else h      # cỡ thân chữ tay của trang
    # Mực màu rõ được cao hơn: móc chữ dòng trên dính liền chữ dòng dưới thành một nét, bước sau mới cắt.
    muc_ro = mau_cum & (lech >= ng.muc_ro)
    hop_le = (px > 0) & (cao <= max(ng.cao_max * h, 5 * hl) * np.where(muc_ro, 1.4, 1.0)) & (rong <= ng.rong_max * W)
    # Mép giấy, mép ảnh: nét dài sát rìa ảnh.
    ria = (khung[:, 0] <= h) | (khung[:, 1] <= 1.5 * h) | (khung[:, 2] >= W - h) | (khung[:, 3] >= H - 1.5 * h)
    hop_le &= ~(ria & ((rong > 6 * h) & (cao > 2 * h) & (px < 0.2 * rong * cao) & ~muc_ro | (cao >= 2 * h) & (rong <= 0.6 * h)))
    hop_le &= ~((rong > 10 * h) & (cao < 0.8 * h))              # đường kẻ, mép giấy
    hop_le[0] = False
    co_mau = mau_cum & hop_le & (trong_in < 0.6)
    vien = _vien_mau(co_mau, khung, lech, [w.box for ln in dong for w in ln if w.nguon == "ocr"
                     and (sum(c.isalpha() for c in w.text) >= 2 or any(c.isalpha() for c in w.text) and w.box[3] - w.box[1] >= 0.4 * h
                          and not tren_cham(w.box, 1))      # chấm in, vết bút hay bị đọc thành một chữ cái lẻ
                     and not tren_cham(w.box, 3)], lab, h)
    vien += _dam_vien_mau(co_mau, khung, lech, cham, h, ng, tren_cham)
    co_mau[vien] = False
    nhe = (lech >= ng.lech_nhe) & hop_le & (trong_in < 0.6) & ~co_mau
    nhe[vien] = False
    den = hop_le & ~co_mau & ~nhe & (trong_ocr < 0.5)
    den[vien] = False
    # Riêng với dấu nhỏ: Tesseract hay đọc chính nét bút nhạt thành "TT.", "7", "©-", có khi đọc trúng cả chữ tay. Từ một chữ
    # cái, hoặc mực trong khung có sắc bút thì không phải chữ in; từ đọc chắc phải rõ màu bút mới loại, vì chữ in chụp ảnh cũng ám màu nhẹ.
    sac = lech >= ng.dau_lech

    def co_sac(b, sac) -> bool:
        o = lab[max(0, int(b[1])):int(b[3]) + 1, max(0, int(b[0])):int(b[2]) + 1]
        o = o[o > 0]
        return o.size > 0 and float(sac[o].mean()) >= 0.3

    doc = [w for ln in dong for w in ln if w.nguon == "ocr" and sum(c.isalnum() for c in w.text) >= 2
           and w.box[3] - w.box[1] <= 2.2 * h and not co_sac(w.box, co_mau if (w.conf or 0) >= 0.6 else sac)]
    tm.doc = [w.box for w in doc]
    chac = [w.box for w in doc if (w.conf or 0) >= 0.6]
    trong_doc, trong_chac = (ndimage.mean(_mat_na_khung((H, W), o, 0.12 * h), lab, idx) if o else np.zeros(n + 1) for o in (tm.doc, chac))
    chinh = (cao >= ng.chinh_cao * h) | ((rong >= 1.2 * h) & (cao >= 0.3 * h))
    s_a, s_b = tm.nghieng

    than: dict[int, tuple[float, float, float]] = {}

    def do_than(i: int):
        if i not in than:
            x0, y0, x1, y1 = (int(v) for v in khung[i])
            than[i] = _than((lab[y0:y1, x0:x1] == i).sum(axis=1), y0)
        return than[i]

    def cung_dong(i: int, j: int, gap_max: float, lech_max: float) -> bool:
        a, b = (i, j) if khung[i, 0] <= khung[j, 0] else (j, i)
        gap = khung[b, 0] - khung[a, 2]
        if gap > gap_max * h:
            return False
        ta, tb = do_than(a), do_than(b)
        xa, xb = (khung[a, 0] + khung[a, 2]) / 2, (khung[b, 0] + khung[b, 2]) / 2
        d = (s_a + s_b * ta[1]) * (xb - xa)
        if abs(ta[1] + d - tb[1]) <= lech_max * hl:
            return True
        chong = min(ta[2] + d, tb[2]) - max(ta[0] + d, tb[0])
        return gap <= 1.0 * h and abs(ta[1] + d - tb[1]) <= 0.85 * hl and chong >= 0.6 * min(ta[2] - ta[0], tb[2] - tb[0]) > 0

    def co_in_giua(x0: float, x1: float, y: float) -> bool:
        if x1 - x0 < 0.6 * h:
            return False
        for b in in_box:
            if b[0] >= x0 - 0.3 * h and b[2] <= x1 + 0.3 * h and b[1] - 0.2 * h <= y <= b[3] + 0.2 * h:
                return True
        return False

    # --- cụm chính ---
    cao_qua = cao > 1.9 * hl                                    # có thể dính hai dòng: xét sau
    hat = [int(i) for i in np.flatnonzero(co_mau & chinh & ~cao_qua)]
    # Nét nhạt cạnh nét bút cùng dòng (lặp để đi hết chuỗi "18/4/2025").
    chu_ocr = [w.box for ln in dong for w in ln if w.nguon == "ocr" and sum(c.isalpha() for c in w.text) >= 2]
    trong_chu = ndimage.mean(_mat_na_khung((H, W), chu_ocr), lab, idx) if chu_ocr else np.zeros(n + 1)
    ung = [int(i) for i in np.flatnonzero(nhe & (cao >= ng.chinh_cao * h) & ~cao_qua & (trong_in < 0.3))
           if tren_cham(khung[i]) or lech[i] >= 1.5 * ng.lech_nhe and trong_chu[i] < 0.5]
    # Ô ngắn viết nhạt đứng một mình trên dải chấm ("24"): không có nét rõ nào bên cạnh để dựa vào.
    if hat:
        for i in list(ung):
            if lech[i] >= 1.5 * ng.lech_nhe and cao[i] >= 0.9 * h and trong_in[i] < 0.1 and tren_cham(khung[i]):
                hat.append(i)
                ung.remove(i)
    doi = True
    while doi and ung:
        doi = False
        for i in list(ung):
            if any(cung_dong(i, j, 1.6 * ng.noi_gan if tren_cham(khung[i]) else ng.noi_gan, ng.lech_dong * 0.8)
                   and not co_in_giua(min(khung[i, 2], khung[j, 2]), max(khung[i, 0], khung[j, 0]), do_than(i)[1])
                   for j in hat):
                hat.append(i)
                ung.remove(i)
                doi = True
    den_chinh = [int(i) for i in np.flatnonzero(den & chinh & ~cao_qua & (cao <= 4 * h) & (cao >= 0.4 * h))]

    def gom(ds: list[int]) -> list[list[int]]:
        ds = sorted(ds, key=lambda i: khung[i, 0])
        cha = {i: i for i in ds}

        def goc(i):
            while cha[i] != i:
                cha[i] = cha[cha[i]]
                i = cha[i]
            return i

        for p, i in enumerate(ds):
            for j in ds[p + 1:]:
                if khung[j, 0] - khung[i, 2] > ng.noi_gan * h and khung[j, 0] > khung[i, 2]:
                    break
                if goc(i) != goc(j) and cung_dong(i, j, ng.noi_gan, ng.lech_dong) and not co_in_giua(
                        min(khung[i, 2], khung[j, 2]), max(khung[i, 0], khung[j, 0]), do_than(i)[1]):
                    cha[goc(j)] = goc(i)
        nhom: dict[int, list[int]] = {}
        for i in ds:
            nhom.setdefault(goc(i), []).append(i)
        return list(nhom.values())

    def y_tai(g: list[int], x: float) -> float:
        """Tâm dòng tại x: theo độ nghiêng của trang, neo ở các cụm gần x nhất."""
        gan = sorted(g, key=lambda i: abs((khung[i, 0] + khung[i, 2]) / 2 - x))[:4]
        return float(np.median([do_than(i)[1] + (s_a + s_b * do_than(i)[1]) * (x - (khung[i, 0] + khung[i, 2]) / 2) for i in gan]))

    def chong_than(a: list[int], b: list[int], xa: float, xb: float) -> bool:
        """Chữ hoa đứng cạnh chữ thường ("T" + "uyết"): tâm lệch nhau nhưng thân chồng nhau quá nửa."""
        j = min(b, key=lambda i: khung[i, 0])
        for i in sorted(a, key=lambda i: -khung[i, 2])[:3]:
            if khung[j, 0] - khung[i, 2] > 2 * h or cao[i] < 0.8 * h:   # dấu của chữ cuối vươn ra ngoài thân chữ
                continue
            s = (s_a + s_b * do_than(i)[1]) * (xb - xa)
            a0, a1, b0, b1 = khung[i, 1] + s, khung[i, 3] + s, khung[j, 1], khung[j, 3]
            if min(a1, b1) - max(a0, b0) >= 0.4 * min(a1 - a0, b1 - b0) and max(a1, b1) - min(a0, b0) <= 2 * hl \
                    and abs(do_than(i)[2] + s - do_than(j)[2]) <= 0.45 * hl:   # chung chân chữ
                return True
        return False

    def than_chu(g: list[int]) -> list[int]:
        """Bỏ dấu viết to ra khỏi nhóm khi xét đầu và cuối của đoạn: dấu của chữ sau hay vươn quá thân chữ."""
        return [i for i in g if cao[i] >= 0.9 * h] or g

    def noi(nhom: list[list[int]]) -> list[list[int]]:
        doi = True
        while doi:
            doi = False
            nhom.sort(key=lambda g: min(khung[i, 0] for i in g))
            for p in range(len(nhom)):
                for q in range(p + 1, len(nhom)):
                    a, b = nhom[p], nhom[q]
                    xa, xb = max(khung[i, 2] for i in than_chu(a)), min(khung[i, 0] for i in than_chu(b))
                    if xb - xa > ng.noi_xa * h or xb - xa < -2 * h:
                        continue
                    xm = (xa + xb) / 2
                    ya, yb = y_tai(a, xm), y_tai(b, xm)
                    if abs(ya - yb) > ng.lech_dong * hl and not (
                            xb - xa <= 2 * h and abs(ya - yb) <= 0.9 * hl and chong_than(a, b, xa, xb)) or co_in_giua(xa, xb, (ya + yb) / 2):
                        continue
                    nhom[p] = a + b
                    del nhom[q]
                    doi = True
                    break
                if doi:
                    break
        return nhom

    nhom = noi(gom(hat))
    bo: set[int] = set()

    def la_le(g: list[int], cac: list[list[int]]) -> bool:
        """Nhóm 1–2 cụm nhỏ không phải một dòng chữ: gạch, vết bẩn, ngón tay ở rìa ảnh, hoặc dấu sắc/huyền/hỏi viết cao
        gần bằng thân chữ nằm ngay trên thân một dòng khác."""
        if all(cao[i] < 0.5 * h for i in g) or sum(px[i] for i in g) < 0.12 * h * h:
            return True
        x0, y0, x1, y1 = _om(khung, g)
        if dung_tren_cham(g):                                   # ô ngắn ("24", "1") nằm trên dải chấm: là giá trị
            return False
        if len(g) <= 2 and y1 - y0 < 0.8 * h and x1 - x0 < 1.5 * h:
            return True
        if len(g) <= 2 and (x0 <= 0.3 * h or x1 >= W - 0.3 * h or y0 <= 0.3 * h or y1 >= H - 0.3 * h):
            bo.update(i for i in g if not (muc_ro[i] and rong[i] < 1.5 * h))   # dấu của chữ cuối chạm mép ảnh vẫn là dấu
            return True
        if not nho_nhu_dau(g):
            return False
        # Mỗi cụm của nhóm đều nằm ngay trên thân một dòng lớn hơn (hai dấu của hai chữ liền nhau cũng ghép thành nhóm).
        lon = [o for o in cac if o is not g and sum(px[j] for j in o) > 2 * sum(px[j] for j in g)]
        return all(any(khung[j, 0] - 0.5 * h <= khung[i, 2] and khung[i, 0] <= khung[j, 2] + 0.5 * h
                       and (khung[i, 1] + khung[i, 3]) / 2 < do_than(j)[1] and khung[j, 1] - khung[i, 3] <= ng.dau_xa * h
                       for o in lon for j in o) for i in g)

    def dung_tren_cham(g: list[int]) -> bool:
        x0, y0, x1, y1 = _om(khung, g)
        return y1 - y0 >= 0.8 * h and int(((ccx >= x0 - h) & (ccx <= x1 + h) & (ccy >= (y0 + y1) / 2) & (ccy <= y1 + 0.35 * h)).sum()) >= 2

    def nho_nhu_dau(g: list[int]) -> bool:
        return len(g) <= 4 and all(cao[i] <= 1.2 * hl and rong[i] <= 1.6 * hl and px[i] <= 0.3 * hl * hl for i in g)

    # Nhóm nhỏ như dấu để riêng cho tới khi các nét cao ("tháng" dính liền) đã về dòng, rồi mới xét là dấu hay chữ.
    cho_xet = [g for g in nhom if nho_nhu_dau(g) and not dung_tren_cham(g)]
    nhom = [g for g in nhom if g not in cho_xet]

    # --- nét cao: dính hai dòng hay là nét một mình (chữ ký) ---
    kho = [int(i) for i in np.flatnonzero((co_mau | nhe & (trong_in < 0.3)) & cao_qua)]
    vua = [int(i) for i in np.flatnonzero(co_mau & ~cao_qua & (cao > 1.3 * hl))]
    chung: list[tuple[int, list[int], list[int]]] = []          # (cụm, dòng này, dòng kia)

    def qua_dong(i: int) -> list[tuple[float, int]]:
        x0, y0, x1, y1 = khung[i]
        ra = []
        for k, g in enumerate(nhom):
            con = [j for j in g if j != i]
            xa = max(min(khung[j, 0] for j in con) - x1, x0 - max(khung[j, 2] for j in con)) if con else 9e9
            if xa <= (4 if cao_qua[i] else 1.5) * h:
                y = y_tai(con, (x0 + x1) / 2)
                if xa > 1.5 * h and y1 < y + 0.3 * hl:          # dòng ở xa hơn: nét phải phủ hết thân dòng đó
                    continue
                # Nét cao có thể chỉ là phần móc của chữ trên ("g" đứt) dính vào chữ dưới: bắt đầu ngay dưới tâm dòng trên.
                if y0 - (0.45 * hl if cao_qua[i] else 0.1 * h) <= y <= y1 + 0.1 * h:
                    ra.append((y, k))
        ra.sort()
        return [c for p, c in enumerate(ra) if p == 0 or c[0] - ra[p - 1][0] > 0.6 * hl]

    def tach(c: int, y: int) -> int:
        """Cắt cụm c tại hàng y; phần dưới thành cụm mới, trả về nhãn của nó."""
        nonlocal khung, px, lech
        x0, y0, x1, y1 = (int(v) for v in khung[c])
        moi_id = len(px)
        duoi = lab[y:y1, x0:x1]
        duoi[duoi == c] = moi_id
        khung = np.vstack([khung, khung[c]])
        px, lech = np.append(px, 0), np.append(lech, lech[c])
        for k in (c, moi_id):
            m = lab[y0:y1, x0:x1] == k
            ry, rx = np.flatnonzero(m.any(axis=1)), np.flatnonzero(m.any(axis=0))
            px[k] = int(m.sum())
            khung[k] = [x0 + rx[0], y0 + ry[0], x0 + rx[-1] + 1, y0 + ry[-1] + 1] if ry.size else [x0, y0, x0, y0]
            than.pop(k, None)
        return moi_id

    for i in vua:
        q = qua_dong(i)
        if len(q) == 2 and khung[i, 1] <= q[0][0] + 0.1 * hl and khung[i, 3] >= q[1][0] + 0.3 * hl:
            for g in nhom:                                      # phủ trọn thân của hai dòng: hai chữ dính nhau
                if i in g:
                    g.remove(i)
            kho.append(i)
    nhom = [g for g in nhom if g]
    for i in kho:
        x0, y0, x1, y1 = (int(v) for v in khung[i])
        q = qua_dong(i)
        if not q:
            if co_mau[i]:
                nhom.append([i])
            continue
        if len(q) == 1:
            nhom[q[0][1]].append(i)
            continue
        # Cắt ở hàng mảnh nhất giữa hai dòng; chỗ dính dày thì để nét ở cả hai dòng.
        hang = (lab[y0:y1, x0:x1] == i).sum(axis=1)
        phan, truoc = i, [q[0][1]]
        for (ya, _), (yb, kb) in zip(q, q[1:]):
            lo, hi = int(ya + 0.25 * (yb - ya)) - y0, int(yb - 0.25 * (yb - ya)) - y0
            y_cat = lo + int(np.argmin(hang[lo:hi])) if hi > lo else -1
            if y_cat < 0 or hang[y_cat] > ng.dinh_manh * h:
                truoc.append(kb)
                continue
            moi_id = tach(phan, y0 + y_cat)
            for k in truoc:
                nhom[k].append(phan)
            for k in truoc[1:]:
                chung.append((phan, nhom[truoc[0]], nhom[k]))
            phan, truoc = moi_id, [kb]
        for k in truoc:
            nhom[k].append(phan)
        for k in truoc[1:]:
            chung.append((phan, nhom[truoc[0]], nhom[k]))
    # Hai dòng cùng nhận một nét mà phần còn lại nằm cạnh nhau (không chồng theo chiều ngang) thì là một dòng: "1̶4̶%̶".
    for i, u, v in chung:
        cu, cv = [j for j in u if j != i], [j for j in v if j != i]
        if u is v or not cu or not cv or u not in nhom or v not in nhom:
            continue
        u0, _, u1, _ = _om(khung, cu)
        v0, _, v1, _ = _om(khung, cv)
        if min(u1, v1) - max(u0, v0) <= 0.3 * h and max(u1, v1) - min(u0, v0) <= 8 * hl:
            u.extend(j for j in v if j not in u)
            nhom = [g for g in nhom if g is not v]
    cao, rong = khung[:, 3] - khung[:, 1], khung[:, 2] - khung[:, 0]
    tm.khung, tm.px, tm.lech = khung, px, lech

    tat = nhom + cho_xet
    nhom = nhom + [g for g in cho_xet if not la_le(g, tat)]
    nhom = noi([g for g in nhom if not la_le(g, nhom)])

    # Chữ lẻ có nét móc dài ("g", "đ") lệch tâm nên đứng riêng, nhưng nằm lọt giữa các chữ của một dòng: về dòng đó.
    def trong_than(i: int, o: list[int], ty_le: float) -> bool:
        x0, y0, x1, y1 = khung[i]
        if (x0 + x1) / 2 < min(khung[j, 0] for j in o) - 0.6 * h or (x0 + x1) / 2 > max(khung[j, 2] for j in o) + 0.6 * h:
            return False
        gan = sorted((j for j in o if j != i), key=lambda j: abs(khung[j, 0] + khung[j, 2] - x0 - x1))[:3]
        if not gan:
            return False
        s = s_a + s_b * (y0 + y1) / 2
        d = [s * (x0 + x1 - khung[j, 0] - khung[j, 2]) / 2 for j in gan]
        t0, t1 = float(np.median([do_than(j)[0] + e for j, e in zip(gan, d)])), float(np.median([do_than(j)[2] + e for j, e in zip(gan, d)]))
        return min(t1, y1) - max(t0, y0) >= ty_le * min(max(t1 - t0, 1), y1 - y0)

    def sat_cuoi(g: list[int]) -> bool:
        """Mẩu nằm sát mép phải của một dòng dài: đuôi chữ cuối bị đứt ("đồn" + "g")."""
        return any(o is not g and len(o) >= 6 and -0.5 * h <= khung[g[0], 0] - max(khung[j, 2] for j in o) <= 0.5 * h
                   and trong_than(g[0], o, 0.2) for o in nhom)

    # Đuôi chữ đứt rời ("đồn" + móc của "g"): bắt đầu từ nửa dưới của một chữ và treo ngay dưới nó.
    for g in [g for g in nhom if len(g) == 1 and cao[g[0]] <= 1.8 * hl and rong[g[0]] <= 1.3 * hl and not tren_cham(khung[g[0]])]:
        x0, y0, x1, y1 = khung[g[0]]
        for o in nhom:
            if o is not g and len(o) >= 3 and any(
                    min(x1, khung[j, 2]) - max(x0, khung[j, 0]) >= 0.6 * (x1 - x0) and (khung[j, 1] + khung[j, 3]) / 2 <= y0 <= khung[j, 3]
                    for j in o):
                o.append(g[0])
                g.clear()
                break
    nhom = [g for g in nhom if g]

    def lech_hang(i: int, g: list[int]) -> float:
        x, y = (khung[i, 0] + khung[i, 2]) / 2, do_than(i)[1]
        gan = [j for j in g if j != i and abs((khung[j, 0] + khung[j, 2]) / 2 - x) <= 20 * h]
        if not gan:
            return float("inf")
        return abs(y - float(np.median([do_than(j)[1] + (s_a + s_b * y) * (x - (khung[j, 0] + khung[j, 2]) / 2) for j in gan])))

    def lot_giua(g: list[int]) -> bool:
        """Chữ rời nằm lọt giữa hai chữ của một dòng dài ("Vận T-ải Tấn")."""
        return any(o is not g and len(o) >= 6 and min(khung[j, 2] for j in o) < khung[g[0], 0]
                   and khung[g[0], 2] < max(khung[j, 0] for j in o) and trong_than(g[0], o, 0.4) for o in nhom)

    for g in [g for g in nhom if len(g) == 1 and (not dung_tren_cham(g) or sat_cuoi(g) or lot_giua(g)) or len(g) in (2, 3)]:
        gx0, _, gx1, _ = _om(khung, g)
        if gx1 - gx0 > 4 * hl:
            continue
        chu = [i for i in g if cao[i] >= 0.8 * h] or g          # dấu đi kèm ("T" + "ả") không cần nằm trong thân dòng
        for ty_le in (0.4, 0.2):
            hop = [o for o in nhom if o is not g and len(o) >= 3 and len(o) > len(g) and all(trong_than(i, o, ty_le) and all(
                min(khung[j, 2], khung[i, 2]) - max(khung[j, 0], khung[i, 0]) <= 0.65 * rong[i] for j in o) for i in chu)
                and (len(g) == 1 or min(lech_hang(i, o) for i in chu) <= 0.6 * hl)]
            if len(hop) == 1:
                hop[0].extend(g)
                g.clear()
                break
    nhom = [g for g in nhom if g]

    # Cụm lệch hẳn khỏi dòng của nó mà nằm đúng hàng một dòng khác (dính nhau ở đuôi chữ to): trả về dòng kia.
    chuyen = []
    for g in nhom:
        for i in g if len(g) >= 4 else ():
            if sum(i in o for o in nhom) > 1 or lech_hang(i, g) <= 0.95 * hl:
                continue
            for o in nhom:
                if o is not g and len(o) >= 4 and lech_hang(i, o) <= 0.5 * hl and min(
                        max(khung[j, 0] - khung[i, 2], khung[i, 0] - khung[j, 2]) for j in o) <= ng.noi_xa * h:
                    chuyen.append((i, g, o))
                    break
    for i, g, o in chuyen:
        x0, y0, x1, y1 = (int(v) for v in khung[i])
        ya, yb = (y_tai([j for j in r if j != i], (x0 + x1) / 2) for r in (g, o))
        if cao[i] > 1.9 * hl and ya < yb:                       # móc của chữ trên dính đầu chữ dưới: cắt ở chỗ mảnh nhất
            lo, hi = max(0, int(ya + 0.2 * (yb - ya)) - y0), int(yb - 0.25 * (yb - ya)) - y0
            hang = (lab[y0:y1, x0:x1] == i).sum(axis=1)
            if hi > lo and hang[lo:hi].min() <= ng.dinh_manh * h:
                o.append(tach(i, y0 + lo + int(np.argmin(hang[lo:hi]))))
                continue
        g.remove(i)
        o.append(i)
    cao, rong = khung[:, 3] - khung[:, 1], khung[:, 2] - khung[:, 0]
    tm.khung, tm.px, tm.lech = khung, px, lech

    # Nét còn lại nằm trong thân một dòng viết tay mà không phải chữ in, không phải chấm in: là nét của dòng đó dù màu
    # nhạt ("/" của ngày tháng, chữ "g" đứt nét).
    da_co = set().union(*map(set, nhom)) if nhom else set()

    def ke_ben(i: int, o: list[int]) -> bool:
        """Nét nhạt ngay trước hoặc sau một chữ cùng dòng ("1" của "15", gạch của "7%"): ở chỗ điền, hoặc nơi không có
        chữ in nào."""
        trong = trong_ocr[i] < 0.1
        if trong and any(khung[j, 0] < khung[i, 2] and khung[i, 0] < khung[j, 2] and khung[j, 1] < khung[i, 3] and khung[i, 1] < khung[j, 3]
                         and abs(do_than(i)[1] - do_than(j)[1]) <= 0.8 * hl for j in o):
            return True                                         # hai nét chồng khung nhau: cùng một ký tự
        return (trong or any(tren_cham(khung[j]) for j in (i, *o))) and any(
            max(khung[i, 0] - khung[j, 2], khung[j, 0] - khung[i, 2]) <= 0.8 * h and cung_dong(i, j, 0.8, ng.lech_dong) for j in o)

    con_lai = [int(i) for i in np.flatnonzero(hop_le & (trong_in < 0.3) & ((trong_chu < 0.5) | (lech[:n + 1] >= ng.lech_nhe)) & (cao[:n + 1] >= 0.45 * h))]
    con_lai = [i for i in con_lai if i not in da_co and i not in cham and i not in bo and cao[i] <= 3 * hl]
    for _ in range(2):                                          # nối xong đoạn mới ra dòng dài hơn: xét lại một lần
        for i in list(con_lai):
            ung_vien = [o for o in nhom if len(o) >= 2 and trong_than(i, o, 0.5) and (
                lech[i] >= ng.lech_nhe or min(khung[j, 0] for j in o) < khung[i, 0] and khung[i, 2] < max(khung[j, 2] for j in o))
                or lech[i] >= ng.lech_nhe and cao[i] >= 0.9 * h and ke_ben(i, o)]
            if len(ung_vien) > 1:                               # hai đoạn cùng nhận: lấy đoạn có tâm gần hơn hẳn
                xa = sorted((min(abs(do_than(i)[1] - do_than(j)[1]) for j in o if khung[j, 0] <= khung[i, 2] + h
                                 and khung[j, 2] >= khung[i, 0] - h) if any(khung[j, 0] <= khung[i, 2] + h and khung[j, 2] >= khung[i, 0] - h
                                                                           for j in o) else 9e9, k) for k, o in enumerate(ung_vien))
                if xa[1][0] - xa[0][0] >= 0.3 * hl:
                    ung_vien = [ung_vien[xa[0][1]]]
            if len(ung_vien) == 1:
                ung_vien[0].append(i)
                con_lai.remove(i)
        nhom = noi(nhom)

    # Chữ đầu của dòng dưới viết dính vào chữ của dòng trên ("mại" chồng lên "T" của "Tinh"): không tách được thì giữ
    # nét ở cả hai dòng, để dòng dưới không mất chữ đầu.
    for g in nhom:
        for i in list(g):
            if cao[i] < 1.2 * hl or sum(i in o for o in nhom) > 1:
                continue
            for o in nhom:
                dau = min(o, key=lambda j: khung[j, 0])
                if o is g or len(o) < 3 or not any(tren_cham(khung[j]) for j in o) or khung[dau, 1] < khung[i, 1] or not -0.8 * h <= khung[dau, 0] - khung[i, 2] <= 0.5 * h:
                    continue
                if khung[i, 3] >= khung[dau, 3] - 0.6 * h and khung[i, 1] < khung[dau, 1] - 0.4 * h and do_than(i)[1] < khung[dau, 1]:
                    o.append(i)
                    break

    # --- nét đen Tesseract không đọc ra: chỉ là bút khi không xếp thẳng hàng như chữ in ---
    co_but_mau = bool(nhom)
    nhom_den = [g for g in noi(gom(den_chinh)) if not _la_chu_in(g, khung, h, ng, 0.45 if co_but_mau else 0.6)
                and (not co_but_mau or len(g) >= 3 or dung_tren_cham(g))
                and sum(px[i] for i in g) >= 0.6 * h * h
                and max(khung[i, 2] for i in g) - min(khung[i, 0] for i in g) >= h]
    nhom = [_bo_so_chu_thich(g, khung, h) for g in nhom]
    ket = [(g, False) for g in nhom] + [(g, True) for g in nhom_den]

    for k, (g, la_den) in enumerate(ket):
        cum = set(g)
        tm.dong.append(DongTay(k, cum, set(g), _om(khung, cum), (0.0, 0.0, 0.0), la_den))

    # --- dấu và nét nhỏ ---
    da = set().union(*(d.cum for d in tm.dong)) if tm.dong else set()
    than_but = sorted(set().union(*(d.chinh for d in tm.dong))) if tm.dong else []

    def sat_than(i: int) -> bool:
        """Nằm sát ngay trên hoặc cạnh thân một chữ bút: chỗ của dấu. Mẩu nhãn in của dòng trên thì ở xa hơn."""
        return any(khung[j, 0] <= khung[i, 2] and khung[i, 0] <= khung[j, 2] and khung[i, 1] < khung[j, 3]
                   and khung[j, 1] - khung[i, 3] <= 0.5 * h for j in than_but)

    n0 = len(mau_cum)
    for i in range(1, len(px)):
        if i in da or i in bo or i >= n0 or not hop_le[i] or px[i] < 4:
            continue
        if trong_in[i] >= 0.6 and (lech[i] < ng.dau_lech or trong_doc[i] >= 0.5):      # dấu có sắc bút đọc thành "7", "c~": không loại
            continue
        nho = cao[i] < 1.4 * hl and rong[i] < 3.5 * hl
        if not nho or (i in cham and not co_mau[i]):
            continue
        mau = bool(co_mau[i] or nhe[i])
        # Dấu huyền, sắc, ngã viết nhạt: mẩu dẹt nằm ngang, không giống mẩu chữ in nào.
        det = cao[i] <= 0.45 * h and rong[i] >= 1.3 * cao[i] and px[i] >= 0.05 * h * h
        in_nho = trong_chac[i] >= 0.5 or not det and (trong_doc[i] >= 0.5 or trong_ocr[i] >= 0.5 and lech[i] < (0.8 if sat_than(i) else 1.1) * ng.dau_lech)
        if not co_mau[i] and (in_nho and not tren_cham(khung[i]) or not det and _canh_nhau(i, khung, co_mau, cham, h)):
            continue                                            # chữ in nhỏ: số chú thích "(3)", mẩu nhãn
        _gan_dau(tm, i, mau, mau or not co_but_mau or lech[i] >= 3 or det, hl, ng)
    # Mẩu cỡ dấu treo dưới chữ dòng trên mà cũng nằm ngay trên thân chữ dòng dưới (móc chữ "g" hay dấu hỏi?): giữ ở cả hai.
    treo = [i for d in tm.dong for i in d.cum if 0.6 * h <= cao[i] <= 1.2 * h and rong[i] <= h and not d.den and any(
        khung[j, 0] <= khung[i, 2] and khung[i, 0] <= khung[j, 2] and do_than(j)[1] <= khung[i, 1] for j in d.chinh if j != i)]
    for i in treo:
        for d in tm.dong:
            if i not in d.cum and any(khung[j, 0] <= khung[i, 2] and khung[i, 0] <= khung[j, 2] and cao[j] >= 0.6 * h
                                      and khung[i, 3] <= do_than(j)[1] and khung[j, 1] - khung[i, 3] <= 0.8 * h for j in d.chinh):
                d.cum.add(i)
    # Mẩu nhỏ nằm sát ngay trên một chữ của dòng dưới mà xa mọi chữ khác của dòng nó đang thuộc: nét ngọn bị đứt, về dòng dưới.
    for d in tm.dong:
        for i in [i for i in d.cum if len(d.chinh) > 2 and cao[i] <= h and rong[i] <= h]:
            if any(max(khung[i, 0] - khung[j, 2], khung[j, 0] - khung[i, 2]) < 1.2 * h for j in d.chinh if j != i):
                continue
            for o in tm.dong:
                if o is not d and any(-0.1 * h <= khung[j, 1] - khung[i, 3] <= 0.2 * h and min(khung[i, 2], khung[j, 2])
                                      - max(khung[i, 0], khung[j, 0]) >= 0.5 * rong[i] for j in o.chinh):
                    d.cum.discard(i)
                    d.chinh.discard(i)
                    o.cum.add(i)
                    break
    but = np.zeros(len(px), dtype=bool)
    for d in tm.dong:
        d.box = _om(khung, d.cum)
        but[list(d.cum)] = True
        d.chan = _chan(d, khung, do_than, tm.nghieng, h)
    tm.but = but[lab]
    return tm


def _bo_so_chu_thich(g: list[int], khung, h: float) -> list[int]:
    """Số chú thích in nhỏ, nâng cao ("(3)") bị viền màu khi quét, đứng đầu dòng và cách chữ tay: không phải nét bút."""
    import numpy as np

    g = sorted(g, key=lambda i: khung[i, 0])
    for p in range(1, min(5, len(g))):
        dau, sau = g[:p], g[p:]
        if khung[sau[0], 0] - max(khung[i, 2] for i in dau) < 0.8 * h:
            continue
        chan = float(np.median([khung[i, 3] for i in sau[:6]]))
        nua = 0.55 * float(np.median([khung[i, 3] - khung[i, 1] for i in sau]))
        if all(khung[i, 3] - khung[i, 1] <= 0.9 * h and khung[i, 2] - khung[i, 0] <= 0.8 * h
               and (khung[i, 3] <= chan - 0.25 * h or khung[i, 3] - khung[i, 1] <= nua) for i in dau):
            return sau
    return g


def _om(khung, cum) -> Box:
    k = khung[sorted(cum)]
    return float(k[:, 0].min()), float(k[:, 1].min()), float(k[:, 2].max()), float(k[:, 3].max())


def _la_chu_in(g: Sequence[int], khung, h: float, ng: NguongDong, ty_le: float = 0.6) -> bool:
    """Chữ in: chân phần lớn chữ cái nằm trên một đường thẳng (chữ tay lên xuống). Cần đủ 4 cụm mới kết luận."""
    import numpy as np

    if len(g) < 4:
        return False
    x = np.array([(khung[i, 0] + khung[i, 2]) / 2 for i in g], dtype=float)
    y = np.array([khung[i, 3] for i in g], dtype=float)
    i, j = np.triu_indices(len(g), 1)
    dx = x[j] - x[i]
    ok = np.abs(dx) > 0.5 * h
    if not ok.any():
        return False
    s = float(np.median((y[j] - y[i])[ok] / dx[ok]))
    r = y - s * x
    return float((np.abs(r - np.median(r)) <= ng.thang_hang * h).mean()) >= ty_le


def _vien_mau(co_mau, khung, lech, tu_chu: Sequence[Box], lab, h: float):
    """Chữ in đậm bị viền màu khi chụp: đứng sát (≤ 0,45h), ngang hàng chân với chữ in khác trong/cạnh một từ OCR có chữ,
    và chỉ lệch màu vừa. Lan dần từ chữ in đen sang."""
    import numpy as np

    cao = khung[:, 3] - khung[:, 1]
    nghi = [int(i) for i in np.flatnonzero(co_mau & (lech < 22) & (cao >= 0.45 * h) & (cao <= 1.7 * h))]
    if not nghi or not tu_chu:
        return []
    den: set[int] = set()
    for x0, y0, x1, y1 in tu_chu:
        den |= {int(i) for i in np.unique(lab[max(0, int(y0)):int(y1) + 1, max(0, int(x0)):int(x1) + 1])}
    den = {i for i in den if i and not co_mau[i] and 0.45 * h <= cao[i] <= 1.7 * h}
    ra: list[int] = []
    doi = True
    while doi:
        doi = False
        ds = np.array(sorted(den | set(ra)), dtype=int)
        if ds.size == 0:
            break
        for i in list(nghi):
            k = khung[i]
            gap = np.maximum(khung[ds, 0] - k[2], k[0] - khung[ds, 2])
            hang = (np.abs(khung[ds, 3] - k[3]) <= 0.12 * h) | (np.abs(khung[ds, 1] - k[1]) <= 0.08 * h)
            chong = np.minimum(khung[ds, 3], k[3]) - np.maximum(khung[ds, 1], k[1]) >= 0.7 * np.minimum(cao[ds], cao[i])
            if ((gap <= 0.45 * h) & (gap >= -0.2 * h) & hang).any() or lech[i] < 16 and ((gap <= 0.25 * h) & (gap >= -0.2 * h) & chong).any():
                ra.append(i)
                nghi.remove(i)
                doi = True
    return ra


def _dam_vien_mau(co_mau, khung, lech, cham: set[int], h: float, ng: NguongDong, tren_cham) -> list[int]:
    """Cả đoạn chữ in bị viền màu, Tesseract không đọc ra: ≥ 6 cụm cỡ chữ in liền nhau, lệch màu vừa, chân thẳng tắp."""
    import numpy as np

    cao = khung[:, 3] - khung[:, 1]
    ds = sorted((int(i) for i in np.flatnonzero(co_mau & (lech < 22) & (cao >= 0.4 * h) & (cao <= 1.4 * h))), key=lambda i: khung[i, 0])
    ra: list[int] = []
    con = set(ds)
    for i in ds:
        if i not in con:
            continue
        chuoi = [i]
        for j in ds:
            if j in con and j != i and 0 <= khung[j, 0] - khung[chuoi[-1], 2] + 0.1 * h <= 0.8 * h \
                    and abs(khung[j, 3] - khung[chuoi[-1], 3]) <= 0.35 * h:
                chuoi.append(j)
        # Dãy chữ số viết đều cũng thẳng chân, nhưng đứng trên dải chấm của chỗ điền.
        # Chữ số đè lên chấm thì chấm dính vào nét, nên chỉ cần vài chấm còn thấy được dọc cả dãy, hoặc dải chấm ở cả hai đầu.
        a, b = khung[chuoi[0]], khung[chuoi[-1]]
        if tren_cham((a[0] - 2 * h, a[1], a[0] - 0.5 * h, a[3]), 3) and tren_cham((b[2] + 0.5 * h, b[1], b[2] + 2 * h, b[3]), 3):
            continue
        if len(chuoi) >= 6 and sum(tren_cham(khung[j], 1) for j in chuoi) < 0.3 * len(chuoi) and _la_chu_in(chuoi, khung, h, ng, 0.75):
            ra += chuoi
            con -= set(chuoi)
    return ra


def _cham_in(khung, px, h: float) -> set[int]:
    """Cụm thuộc dải chấm in: thấp, hẹp, có ≥ 3 cụm giống nó trên cùng hàng trong vòng 1,5h."""
    import numpy as np

    cao, rong = khung[:, 3] - khung[:, 1], khung[:, 2] - khung[:, 0]
    ds = np.flatnonzero((px > 0) & (cao <= 0.35 * h) & (rong <= 0.45 * h))
    ds = ds[ds > 0]
    if ds.size == 0:
        return set()
    cx, cy = (khung[ds, 0] + khung[ds, 2]) / 2, (khung[ds, 1] + khung[ds, 3]) / 2
    ra = set()
    thu_tu = np.argsort(cx)
    cx, cy, ds = cx[thu_tu], cy[thu_tu], ds[thu_tu]
    lo = np.searchsorted(cx, cx - 1.5 * h)
    hi = np.searchsorted(cx, cx + 1.5 * h)
    for k in range(len(ds)):
        if int((np.abs(cy[lo[k]:hi[k]] - cy[k]) <= 0.15 * h).sum()) >= 4:
            ra.add(int(ds[k]))
    return ra


def _canh_nhau(i: int, khung, co_mau, cham: set[int], h: float) -> bool:
    """Có một cụm không màu khác đứng sát bên, chân ngang nhau: các ký tự của một mẩu chữ in, không phải dấu của chữ tay."""
    import numpy as np

    x0, _, x1, y1 = khung[i]
    gap = np.maximum(khung[:, 0] - x1, x0 - khung[:, 2])
    ung = np.flatnonzero((np.abs(khung[:, 3] - y1) <= 0.15 * h) & (gap <= 0.35 * h) & (gap >= -0.1 * h)
                         & (khung[:, 3] - khung[:, 1] >= 0.3 * h))
    return any(int(j) != i and 0 < j < len(co_mau) and not co_mau[j] and int(j) not in cham for j in ung)


def _gan_dau(tm: TrangMuc, i: int, mau: bool, gan_mau: bool, hl: float, ng: NguongDong) -> None:
    """Dấu/nét nhỏ → dòng có thân chữ gần nhất theo chiều dọc. Dấu ở trên thân ưu tiên hơn dấu ở dưới (tiếng Việt chỉ
    có dấu nặng và dấu phẩy nằm dưới, đều là chấm nhỏ). Hai dòng gần ngang nhau → thuộc cả hai."""
    x0, y0, x1, y1 = (float(v) for v in tm.khung[i])
    h = tm.h
    la_cham = (y1 - y0) <= 0.5 * h and (x1 - x0) <= 0.5 * h
    ung = []
    for d in tm.dong:
        if d.box[0] - 0.8 * h > x1 or d.box[2] + 0.8 * h < x0 or d.box[1] - 2 * h > y1 or d.box[3] + 2 * h < y0:
            continue
        tot = None
        for j in d.chinh:
            a0, b0, a1, b1 = (float(v) for v in tm.khung[j])
            ngang = max(a0 - x1, x0 - a1, 0.0)
            if ngang > (0.6 if mau else 0.25) * h:
                continue
            if y1 <= (b0 + b1) / 2:
                doc = max(0.0, b0 - y1)
                if doc > 0.6 * h and la_cham and (y1 - y0) * (x1 - x0) < 0.12 * h * h:
                    continue                                    # vết bẩn phía trên: không dấu nào là một chấm xa thân
            elif y0 >= (b0 + b1) / 2:
                doc = max(0.0, y0 - b1) + (0.0 if la_cham else 1.1 * h)
            else:
                doc = 0.0
            k = doc + 0.5 * ngang
            tot = k if tot is None else min(tot, k)
        if tot is not None and tot <= (ng.dau_xa * max(h, 0.8 * hl) if gan_mau else 0.35 * h):
            ung.append((tot, d.id, d))
    if not ung:
        return
    if not la_cham:                                            # dấu có hình (hỏi, ngã, sắc) không bao giờ nằm dưới chữ
        tren = [t for t in ung if t[0] < 1.1 * h]
        ung = tren or ung
    ung.sort(key=lambda t: t[:2])
    ung[0][2].cum.add(i)
    if len(ung) > 1 and ung[1][0] * ng.khong_chac <= ung[0][0] + 0.02 * h and ung[1][0] - ung[0][0] < 0.35 * h:
        ung[1][2].cum.add(i)


def _chan(d: DongTay, khung, do_than, nghieng, h: float) -> tuple[float, float, float]:
    """Đường chân chữ của dòng: theo độ nghiêng của trang; dòng dài, đủ cụm thì khớp theo chính nét của dòng."""
    import numpy as np

    g = sorted(d.chinh)
    x = np.array([(khung[i, 0] + khung[i, 2]) / 2 for i in g], dtype=float)
    y = np.array([do_than(i)[1] for i in g], dtype=float)
    rong = float(x.max() - x.min())
    s = nghieng[0] + nghieng[1] * float(np.median(y))
    c = float(np.median(y - s * x))
    if len(g) < 6 or rong < 8 * h:
        return 0.0, s, c
    i, j = np.triu_indices(len(g), 1)
    ok = np.abs(x[j] - x[i]) > 0.3 * rong
    s2 = float(np.median((y[j] - y[i])[ok] / (x[j] - x[i])[ok])) if ok.any() else s
    if abs(s2 - s) > 0.12:                                     # khớp lệch hẳn trang: nét ít, không tin
        s2 = s
    c = float(np.median(y - s2 * x))
    a = 0.0
    if len(g) >= 12 and rong >= 20 * h:
        r = y - s2 * x - c
        giu = np.abs(r) <= 0.8 * h
        if giu.sum() >= 10:
            p = np.polyfit(x[giu] - x.mean(), r[giu], 2)
            if 0.15 * h <= abs(p[0]) * (rong / 2) ** 2 <= 1.5 * h:   # cong rõ nhưng không vô lý
                a = float(p[0])
                b = float(p[1]) - 2 * a * float(x.mean())
                return a, s2 + b, c + float(p[2]) - float(p[1]) * float(x.mean()) + a * float(x.mean()) ** 2
    return a, s2, c


# ---------- Ghép với chữ in ----------

def la_tu_in(tm: TrangMuc, box: Box, co_but_mau: bool, ng: NguongDong = NguongDong()) -> bool:
    """Từ OCR không có nét bút: không chạm dòng viết tay nào, và chữ thẳng hàng như in. Từ ít nét không xét được thẳng hàng:
    trang có bút màu thì coi là chữ in, trang không có bút màu thì giữ nghi ngờ (có thể là bút đen)."""
    import numpy as np

    x0, y0, x1, y1 = (max(0, int(round(v))) for v in box)
    o = tm.lab[y0:y1, x0:x1]
    if o.size == 0:
        return False
    tong = int((o > 0).sum())
    g = [int(i) for i in np.unique(o) if i and tm.khung[i, 3] - tm.khung[i, 1] >= 0.4 * tm.h
         and tm.khung[i, 3] - tm.khung[i, 1] <= 2 * tm.h]
    if tong and not g:                                         # chỉ có chấm, gạch in
        return True
    if len(g) >= 4:
        return _la_chu_in(g, tm.khung, tm.h, ng) or co_but_mau and y1 - y0 <= 1.6 * tm.h
    return co_but_mau


def chen(dong: Sequence[Sequence[R.Tu]], tm: TrangMuc) -> list[list[R.Tu]]:
    """Chèn mỗi dòng viết tay thành một từ `CHO_TRONG` vào dòng chữ in cùng hàng (xét theo độ nghiêng của trang), hoặc
    thành dòng mới đúng vị trí theo y."""
    import numpy as np

    a, b = tm.nghieng
    h = tm.h
    lines = [list(ln) for ln in dong if ln]
    cds = np.array(sorted(tm.cham), dtype=int)
    ccx, ccy = (tm.khung[cds, 0] + tm.khung[cds, 2]) / 2, (tm.khung[cds, 1] + tm.khung[cds, 3]) / 2

    def y_cham(d: DongTay) -> Optional[float]:
        """Độ cao dải chấm mà dòng viết tay đứng trên, quy về mép trái của dòng: chân của nhãn in cùng hàng."""
        x0, y0, x1, y1 = d.box
        A, B, C = d.chan
        m = (ccx >= x0 - 3 * h) & (ccx <= x1 + 3 * h)
        tam = A * ccx * ccx + B * ccx + C
        m &= (ccy >= tam - 0.3 * h) & (ccy <= tam + 1.6 * h)
        if m.sum() < 4:
            return None
        y = ccy[m] - (a + b * ccy[m]) * (ccx[m] - x0)
        giua = float(np.median(y))
        return giua if float((np.abs(y - giua) <= 0.35 * h).mean()) >= 0.5 else None

    def y_dong(ln: list[R.Tu], x: float) -> tuple[float, float]:
        """(y của dòng tại x, khoảng cách ngang tới từ gần nhất)"""
        chac = [w for w in ln if (w.conf or 0) >= 0.5 and any(c.isalnum() for c in w.text) and w.box[3] - w.box[1] <= 2 * h]
        w = min(chac or ln, key=lambda w: max(w.box[0] - x, x - w.box[2], 0.0))
        yc = (w.box[1] + w.box[3]) / 2
        if w.box[3] - w.box[1] > 2 * h:
            yc = w.box[3] - h / 2
        return yc + (a + b * yc) * (x - (w.box[0] + w.box[2]) / 2), max(w.box[0] - x, x - w.box[2], 0.0)

    con = []
    for d in sorted(tm.dong, key=lambda d: (d.box[1], d.box[0])):
        x = d.box[0]
        A, B, C = d.chan
        y = A * x * x + B * x + C
        yc = y_cham(d)
        tu = R.Tu(R.CHO_TRONG, d.box, None, nguon="muc", dong_tay=d.id)
        tot = None
        for i, ln in enumerate(lines):
            in_ = [w for w in ln if w.dong_tay is None]
            if sum(c.isalpha() for w in in_ for c in w.text) < 3:
                continue                                        # dòng chỉ có vùng viết tay hoặc chữ rác
            kem = 0.0 if any((w.conf or 0) >= 0.5 and sum(c.isalnum() for c in w.text) >= 2 for w in in_) else 0.5 * h
            yl, xa = y_dong([w for w in ln if w.dong_tay is None] or ln, x)
            # Dải chấm cho biết hàng chắc hơn tâm chữ tay (chữ to thường viết cao hoặc thấp hơn hàng).
            theo_cham = yc is not None and abs(yl + 0.35 * h - yc) <= 0.6 * h
            if theo_cham or abs(yl - y) <= 0.85 * h:
                k = (abs(yl + 0.35 * h - yc) if theo_cham else 0.4 * h + abs(yl - y)) + 0.03 * xa + kem
                if tot is None or k < tot[0]:
                    tot = (k, i)
        if tot is not None:
            lines[tot[1]].append(tu)
            lines[tot[1]].sort(key=lambda w: w.box[0])
        else:
            con.append((x, y, yc, tu))
    # Chữ to viết lệch hàng: về dòng nhãn gần nhất còn trống, nhãn nằm hẳn bên trái chữ tay. Chữ viết thêm giữa hai dòng
    # không đứng trên dải chấm nên không vào đường này.
    for x, y, yc, tu in con:
        tot = None
        for i, ln in enumerate(lines):
            nhan = [w for w in ln if w.dong_tay is None and sum(c.isalpha() for c in w.text) >= 2]
            if yc is None or any(w.dong_tay is not None for w in ln) or not nhan or max(w.box[2] for w in nhan) > x + 0.5 * h:
                continue
            k = abs(y_dong(nhan, x)[0] - y)
            if k <= 1.4 * h and (tot is None or k < tot[0]):
                tot = (k, i)
        if tot is not None:
            lines[tot[1]].append(tu)
            lines[tot[1]].sort(key=lambda w: w.box[0])
        else:
            lines.insert(sum(1 for ln in lines if y_dong(ln, x)[0] < y), [tu])
    return lines


def bo_rac(lines: Sequence[Sequence[R.Tu]], tm: TrangMuc) -> list[list[R.Tu]]:
    """Trên dòng có vùng viết tay, bỏ mẩu chữ OCR đọc hỏng từ vết bút sót: từ nằm lọt trong khung của dòng viết tay mà
    không chắc, và từ kém tin cậy đứng trên dải chấm sau vùng. Nhãn in phía trước không đụng tới."""
    import numpy as np

    h = tm.h
    cds = np.array(sorted(tm.cham), dtype=int)
    k = tm.khung[cds]
    dong = {d.id: d for d in tm.dong}
    out = []
    for ln in lines:
        vung = [dong[w.dong_tay] for w in ln if w.dong_tay is not None]
        if not vung:
            out.append(list(ln))
            continue
        giu, sau = [], False
        for w in ln:
            if w.dong_tay is not None:
                sau = True
                giu.append(w)
                continue
            x0, y0, x1, y1 = w.box
            xg, c, chu = (x0 + x1) / 2, w.conf or 0.0, sum(ch.isalpha() for ch in w.text)
            trong = any(d.box[0] - 0.3 * h <= xg <= d.box[2] + 0.3 * h for d in vung)
            cham = int(((k[:, 0] >= x0 - 0.3 * h) & (k[:, 2] <= x1 + 0.3 * h) & (k[:, 1] >= y0 - 0.5 * h) & (k[:, 3] <= y1 + 0.5 * h)).sum()) if len(k) else 0
            if trong and not (c >= 0.9 and chu >= 2) or sau and c < 0.6 and (cham >= 2 or chu < 2):
                continue
            giu.append(w)
        out.append(giu)
    return out


def dong_tu_khung(tm: TrangMuc, box: Box) -> DongTay:
    """Vùng dựng từ từ OCR (bút đen, chữ in nghi có sửa): các cụm mực nằm phần lớn trong khung → một dòng để cắt."""
    import numpy as np

    x0, y0, x1, y1 = (int(v) for v in box)
    ds = np.unique(tm.lab[max(0, y0):y1, max(0, x0):x1])
    cum = set()
    for i in ds:
        if i == 0:
            continue
        k = tm.khung[i]
        trong = max(0, min(k[2], x1) - max(k[0], x0)) * max(0, min(k[3], y1) - max(k[1], y0))
        if trong >= 0.5 * max(1, (k[2] - k[0]) * (k[3] - k[1])) and k[3] - k[1] <= 4 * tm.h:
            cum.add(int(i))
    s = tm.nghieng[0] + tm.nghieng[1] * (y0 + y1) / 2
    b = tuple(float(v) for v in box) if not cum else _om(tm.khung, cum)
    return DongTay(-1, cum, cum, b, (0.0, s, (y0 + y1) / 2 - s * (x0 + x1) / 2), True)


# ---------- Cắt ----------

def cat(rgb, nen, tm: TrangMuc, d: DongTay, tu_in: Sequence[Box] = (), ng: NguongDong = NguongDong()):
    """Ảnh PIL của đúng một dòng: ôm mọi nét của dòng, tô nét dòng khác, nắn dòng nghiêng/cong. `tu_in`: khung từ in,
    để lề ngang không ăn vào nhãn in."""
    import numpy as np
    from PIL import Image
    from scipy import ndimage

    H, W = tm.lab.shape
    h = tm.h
    x0, y0, x1, y1 = d.box
    a, b, c = d.chan
    f = lambda x: a * x * x + b * x                              # noqa: E731
    le_t, le_p = ng.le_ngang * h, ng.le_ngang * h
    ym = lambda x: f(x) + c                                      # noqa: E731
    for w in tu_in:                                              # dừng lề ở mép nhãn in hai bên
        if w[1] <= ym(x0) <= w[3] and x0 - le_t < w[2] <= x0 + 0.3 * h:
            le_t = max(0.12 * h, x0 - w[2] - 2)
        if w[1] <= ym(x1) <= w[3] and x1 - 0.3 * h <= w[0] < x1 + le_p:
            le_p = max(0.12 * h, w[0] - x1 - 2)
    cx0, cx1 = max(0, int(x0 - le_t)), min(W, int(x1 + le_p) + 1)
    pad = int(ng.le_doc * h) + 1
    xs = np.arange(cx0, cx1)
    lech = f(xs.astype(float))
    lech = lech - lech[len(lech) // 2]
    if np.ptp(lech) < ng.nan_tu * h:
        lech = np.zeros_like(lech)
    dy = np.round(lech).astype(int)
    m0, m1 = max(0, int(y0) - pad + min(0, int(dy.min())) - 1), min(H, int(y1) + pad + max(0, int(dy.max())) + 1)
    lab = tm.lab[m0:m1, cx0:cx1]
    anh = rgb[m0:m1, cx0:cx1].copy()
    nen_o = nen[m0:m1, cx0:cx1]
    cua = np.isin(lab, sorted(d.cum))
    # Khung dọc sau khi nắn: ôm nét của dòng.
    cot = np.arange(cx1 - cx0)
    hy, hx = np.nonzero(cua)
    if hy.size == 0:
        return Image.fromarray(anh)
    ty = hy - dy[hx]
    t0, t1 = int(ty.min()) - pad, int(ty.max()) + pad + 1
    # Tô mọi cụm lạ không nằm trên dải chân của dòng này (chấm in, nhãn in cùng dòng giữ nguyên).
    la = np.unique(lab[(lab > 0) & ~cua])
    if la.size:
        k = tm.khung[la]
        xg = np.clip((k[:, 0] + k[:, 2]) / 2, cx0, cx1 - 1)
        yg = (k[:, 1] + k[:, 3]) / 2 - ym(xg)
        # Chỉ xoá nét chắc chắn không phải của dòng này: nét dòng khác, chữ in hàng khác, chấm in hàng khác. Còn lại không
        # rõ của ai thì giữ, vì có thể là dấu viết nhạt.
        in_khac = np.zeros(la.size, dtype=bool)
        for w in tm.doc:
            if w[2] >= cx0 and w[0] <= cx1 and w[3] >= m0 and w[1] <= m1:
                in_khac |= (k[:, 0] >= w[0] - 0.2 * h) & (k[:, 2] <= w[2] + 0.2 * h) & (k[:, 1] >= w[1] - 0.2 * h) & (k[:, 3] <= w[3] + 0.2 * h)
        giu = np.where(np.isin(la, sorted(tm.cham)), np.abs(yg) <= 0.95 * h, ~in_khac & (k[:, 3] - k[:, 1] <= 2 * h)
                       & ((np.abs(yg) <= 0.9 * h) | (tm.lech[la] >= ng.dau_lech)))      # xa thân chữ mà đen tuyền: số chú thích in
        for w in tu_in:
            if w[2] < cx0 or w[0] > cx1 or w[3] < m0 or w[1] > m1:
                continue
            xw = min(max((w[0] + w[2]) / 2, cx0), cx1)
            trong = ((k[:, 0] >= w[0] - 0.2 * h) & (k[:, 2] <= w[2] + 0.2 * h) & (k[:, 1] >= w[1] - 0.2 * h) & (k[:, 3] <= w[3] + 0.2 * h))
            if abs((w[1] + w[3]) / 2 - ym(xw)) > 0.55 * h:
                giu &= ~trong
            else:
                giu |= trong
        giu &= ~np.isin(la, sorted(_cua_dong_khac(tm, d)))
        to = np.isin(lab, la[~giu])
        if to.any():
            to = ndimage.binary_dilation(to, iterations=2) & ~ndimage.binary_dilation(cua, iterations=1)
            anh[to] = _mau_giay(anh, lab > 0)[to]
    ra = np.empty((t1 - t0, cx1 - cx0, 3), dtype=np.uint8)
    ys = np.arange(t0, t1)[:, None] + dy[None, :]
    ngoai = (ys < 0) | (ys >= anh.shape[0])
    ys = np.clip(ys, 0, anh.shape[0] - 1)
    ra[:] = anh[ys, cot[None, :]]
    if ngoai.any():
        ra[ngoai] = nen_o[ys, np.broadcast_to(cot, ys.shape)][ngoai]
    return Image.fromarray(ra)


def _mau_giay(anh, muc):
    """Màu giấy tại từng điểm = trung bình các điểm không phải mực quanh đó (nền ước lượng bằng cực đại thì sáng hơn giấy
    thật, tô vào thành vệt)."""
    import numpy as np
    from scipy import ndimage

    giay = (~ndimage.binary_dilation(muc, iterations=3)).astype(np.float32)
    k = 41
    w = ndimage.uniform_filter(giay, k)
    out = np.empty(anh.shape, dtype=np.float32)
    chung = [float(np.median(anh[..., c][giay > 0])) if giay.any() else 255.0 for c in range(3)]
    for c in range(3):
        s = ndimage.uniform_filter(anh[..., c].astype(np.float32) * giay, k)
        out[..., c] = np.where(w > 0.02, s / np.maximum(w, 1e-6), chung[c])
    return np.clip(out, 0, 255).astype(np.uint8)


def _cua_dong_khac(tm: TrangMuc, d: DongTay) -> set[int]:
    return set().union(*(o.cum for o in tm.dong if o is not d)) - d.cum if len(tm.dong) > 1 else set()
