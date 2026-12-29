"""Bước 4b mục 4: bản scan/ảnh → vùng viết tay cần xác nhận → ghép → che → ràng buộc các tầng (handwriting.py, v2.py)."""
from __future__ import annotations

import io
import json
from types import SimpleNamespace

import pytest
from PIL import Image, ImageDraw

from services import doc_review as dr
from services.contract_review import drafts, handwriting as H, ocr_regions as R, pii, v2
from tests.test_pdf_extract import SCAN, make_pdf, text_page

HOP_DONG = [
    "HỢP ĐỒNG ĐẶT CỌC",
    "Hôm nay, ngày 12 tháng 3 năm 2025, tại Hà Nội, chúng tôi gồm:",
    "BÊN ĐẶT CỌC (Bên A): Ông Nguyễn Văn An, CCCD số 001203004567",
    "BÊN NHẬN ĐẶT CỌC (Bên B): Bà Trần Thị Bình, CCCD số 001198007654",
    "Điều 1. Tiền đặt cọc",
    "Bên A đặt cọc cho Bên B số tiền 50.000.000 đồng.",
    "Điều 2. Phạt cọc",
    "Nếu Bên B từ chối giao kết thì phải trả lại tiền cọc và một khoản tiền tương đương.",
]
VIET_TAY = {(1, "12"), (2, "Nguyễn"), (2, "Văn"), (2, "An,"), (5, "50.000.000")}   # (dòng, từ) viết bằng mực xanh
BI_MAT = ("Nguyễn Văn An", "50.000.000", "001203004567")


def _trang(lines=HOP_DONG, viet_tay=VIET_TAY, w=R.RONG_ANH, h=900):
    """Ảnh trang + OCR giả: chữ in là khối đen cách nhau, từ viết tay là nét mực xanh liền. OCR giả vẫn trả chữ ở chỗ
    viết tay, như Tesseract đọc rác từ vết bút: chữ đó không được lọt vào văn bản."""
    img = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(img)
    dong = []
    for li, line in enumerate(lines):
        x, y = 40, 60 + li * 90
        words = []
        for t in line.split(" "):
            box = (x, y, x + 13 * len(t), y + 30)
            if (li, t) in viet_tay:
                d.line([(px, y + (28 if k % 2 else 2)) for k, px in enumerate(range(x, box[2] + 1, 11))], fill=(30, 50, 170), width=4)
            else:
                for k in range(len(t)):
                    d.rectangle([x + 13 * k, y + 5, x + 13 * k + 8, y + 28], fill=(15, 15, 15))
            words.append(R.Tu(t, box, 0.93))
            x = box[2] + 10
            if (li, t) in viet_tay and t.endswith(","):               # dấu phẩy sau chỗ điền là chữ in của mẫu
                d.rectangle([x, y + 22, x + 5, y + 32], fill=(15, 15, 15))
                words.append(R.Tu(",", (x, y + 20, x + 7, y + 34), 0.93))
                x += 17
        dong.append(words)
    return img, (lambda _img: [list(ln) for ln in dong])


def _png(img) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def flags(monkeypatch):
    for k in ("DOC_REVIEW_V2", "DOC_REVIEW_HANDWRITING", "DOC_REVIEW_IMAGES"):
        monkeypatch.setenv(k, "true")
    for k in ("DOC_REVIEW_RULES", "DOC_REVIEW_CHECKLIST", "DOC_REVIEW_REMEDIES", "DOC_REVIEW_TYPE_GATE",
              "DOC_REVIEW_HANDWRITING_OCR", "DOC_REVIEW_EFFECTIVE_DATE", "DOC_REVIEW_SCOPED_SEARCH"):
        monkeypatch.delenv(k, raising=False)


@pytest.fixture
def tai_lieu(flags):
    img, ocr = _trang()
    return H.doc_tai_lieu(_png(img), "hd.png", "image/png", ocr=ocr)


class GhiClient:
    """Client LLM giả: trả "{}" cho mọi lời gọi, ghi lại nội dung gửi đi."""

    def __init__(self):
        self.sent: list[str] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.sent.append(json.dumps(kw.get("messages"), ensure_ascii=False))
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="{}", tool_calls=None))],
                               usage=None)


# ---------- Nhận trang scan ----------

def _full_page_image(pdf: bytes) -> bytes:
    """Ảnh của make_pdf phủ 300x300 pt; đổi thành phủ cả trang A4 (cùng độ dài chuỗi, xref không đổi)."""
    a, b = b"300 0 0 300 150 300", b"595 0 0 842 0 0    "
    assert len(a) == len(b) and a in pdf
    return pdf.replace(a, b)


def test_trang_pdf_classifies_pages():
    body = "Dieu 1. Ben A cam ket thanh toan day du va dung han cho Ben B theo hop dong nay."
    pdf = make_pdf([text_page(body), SCAN, {**text_page(body), "image": True}])
    out = H.trang_pdf(pdf)
    assert out[0] == body and out[1] is None and out[2] == body          # ảnh nhỏ + lớp chữ thật: giữ lớp chữ
    full = H.trang_pdf(_full_page_image(make_pdf([{**text_page(body), "image": True}])))
    assert full == [None]                    # ảnh phủ kín trang: lớp chữ do app scan tạo, không tin


def test_pdf_without_scan_pages_goes_old_path(flags):
    pdf = make_pdf([text_page("Dieu 1. Ben A cam ket thanh toan day du va dung han cho Ben B.")])
    assert H.doc_tai_lieu(pdf, "a.pdf", "application/pdf", ocr=lambda i: []) is None


def test_mixed_pdf_keeps_text_layer_and_offsets(flags):
    body = "Dieu 1. Ben A cam ket thanh toan day du va dung han cho Ben B theo hop dong nay."
    img, ocr = _trang()
    tl = H.doc_tai_lieu(make_pdf([text_page(body), SCAN]), "a.pdf", "application/pdf", ocr=ocr,
                        anh_trang=lambda data: [Image.new("RGB", (10, 10)), img])
    assert tl.text.startswith(body + "\nHỢP ĐỒNG ĐẶT CỌC")
    assert tl.trang_ocr == 1 and all(v.trang == 1 for v in tl.vung)
    assert [tl.text[v.start:v.end] for v in tl.vung] == [v.chu_ocr for v in tl.vung]


def test_image_needs_images_flag(monkeypatch, flags):
    img, ocr = _trang()
    monkeypatch.delenv("DOC_REVIEW_IMAGES")
    assert H.doc_tai_lieu(_png(img), "hd.png", "image/png", ocr=ocr) is None


def test_detects_handwriting_regions_with_crops(tai_lieu):
    # "12" là từ OCR có màu bút; hai dòng dài là nét bút đã tách, chữ Tesseract đọc ở đó là rác nên bỏ hẳn
    assert [v.chu_ocr for v in tai_lieu.vung] == ["12", R.CHO_TRONG, R.CHO_TRONG]
    assert [v.nhan for v in tai_lieu.vung] == ["Hôm nay, ngày", "BÊN ĐẶT CỌC (Bên A): Ông", "Bên A đặt cọc cho Bên B số tiền"]
    assert "Nguyễn" not in tai_lieu.text and "50.000.000" not in tai_lieu.text
    for v in tai_lieu.vung:
        crop = Image.open(io.BytesIO(tai_lieu.anh[v.id]))
        x0, y0, x1, y1 = tai_lieu.khung_vietocr[v.id]
        assert crop.format == "JPEG" and 0 <= x0 < x1 <= crop.width and 0 <= y0 < y1 <= crop.height
    assert tai_lieu.warnings[0].startswith("1 trang là ảnh scan")
    assert set(tai_lieu.thong_ke) >= {"trang", "tu"}                       # chỉ số đếm


def test_tesseract_missing(monkeypatch, flags):
    def khong():
        raise R.OCRKhongSanSang("chưa cài tesseract")

    monkeypatch.setattr(R, "tesseract_san_sang", khong)
    img, _ = _trang()
    with pytest.raises(dr.ReviewError, match="chưa đọc được ảnh"):
        v2.doc_scan(_png(img), "hd.png", "image/png")
    assert v2.doc_scan(make_pdf([SCAN]), "a.pdf", "application/pdf") is None    # PDF: đường cũ báo trang scan


def test_doc_scan_off_without_flags(monkeypatch):
    for k in ("DOC_REVIEW_HANDWRITING", "DOC_REVIEW_V2"):
        monkeypatch.delenv(k, raising=False)
    img, _ = _trang()
    assert v2.doc_scan(_png(img), "hd.png", "image/png") is None


# ---------- Ghép ----------

def test_ghep_states(tai_lieu):
    t, vs = tai_lieu.text, tai_lieu.vung
    ngay, ten, tien = (v.id for v in vs)
    merged, ds = H.ghep(t, vs, {})
    assert merged.count(R.CHO_TRONG) == 3 and not any(s in merged for s in ("Nguyễn", "50.000.000"))
    assert [d["trang_thai"] for d in ds] == [H.CHUA] * 3
    merged, ds = H.ghep(t, vs, {ngay: (H.XAC_NHAN, None), ten: (H.SUA, "  Nguyễn   Văn  Anh "),
                                tien: (H.BO_QUA, None)})
    assert "ngày 12 tháng 3" in merged and "Ông Nguyễn Văn Anh , CCCD" in merged
    assert "số tiền [không đọc được] đồng" in merged
    assert [d["trang_thai"] for d in ds] == [H.XAC_NHAN, H.SUA, H.BO_QUA]
    assert all(merged[d["start"]:d["end"]] in ("12", "Nguyễn Văn Anh", R.CHO_TRONG) for d in ds)
    assert dr._normalize(merged) == merged                       # che/chuẩn hoá không làm lệch offset vùng


def test_ghep_invalid_confirmations_stay_unconfirmed():
    v = R.Vung(1, 0, len(R.CHO_TRONG), 0, (0, 0, 1, 1), "fill", ["khong_doc_duoc"], R.CHO_TRONG)
    _, ds = H.ghep(R.CHO_TRONG + " x", [v], {1: (H.XAC_NHAN, None)})   # mực chưa đọc: "đúng" mà không gõ chữ
    assert ds[0]["trang_thai"] == H.CHUA
    _, ds = H.ghep(R.CHO_TRONG + " x", [v], {1: (H.SUA, "   ")})
    assert ds[0]["trang_thai"] == H.CHUA
    assert H.chuan_chu("a" * 1000) == "a" * H.MAX_CHU_VUNG


def test_confirmed_name_does_not_swallow_the_next_printed_label():
    goc = f"Ông {R.CHO_TRONG} CCCD số 001203004567, ở {R.CHO_TRONG} Điện thoại {R.CHO_TRONG} (di động)"
    ks, i = [], -1
    while (i := goc.find(R.CHO_TRONG, i + 1)) >= 0:
        ks.append(i)
    vs = [R.Vung(k + 1, i, i + len(R.CHO_TRONG), 0, (0, 0, 1, 1), "fill", ["ink"], R.CHO_TRONG) for k, i in enumerate(ks)]
    merged, ds = H.ghep(goc, vs, {1: (H.SUA, "Nguyễn Văn An"), 2: (H.SUA, "Hà Nội"), 3: (H.SUA, "0912345678")})
    assert merged == "Ông Nguyễn Văn An, CCCD số 001203004567, ở Hà Nội, Điện thoại 0912345678 (di động)"
    assert [merged[d["start"]:d["end"]] for d in ds] == ["Nguyễn Văn An", "Hà Nội", "0912345678"]
    assert "Nguyễn Văn An" in pii.mask(merged).mapping.values()
    assert H.ghep(goc, vs, {})[0] == goc                                  # chưa xác nhận thì không thêm gì


def test_doc_trang_thai_drops_bad_items():
    items = [{"id": 1, "trang_thai": "sua", "chu": "x"}, {"id": "2", "trang_thai": "bo_qua"},
             {"id": 9, "trang_thai": "sua"}, {"id": 3, "trang_thai": "duyet"}, "rac", {"id": None}]
    assert H.doc_trang_thai(items, {1, 2, 3}) == {1: ("sua", "x"), 2: ("bo_qua", None)}
    assert H.doc_trang_thai("khong phai list", {1}) == {}


def test_offsets_follow_masking():
    text = "Bên A: Ông Nguyễn Văn An, CCCD số 001203004567, ở Hà Nội."
    s = text.index("001203004567")
    ds = [{"id": 1, "trang": 0, "loai": "fill", "trang_thai": H.SUA, "start": s, "end": s + 12},
          {"id": 2, "trang": 0, "loai": "fill", "trang_thai": H.SUA, "start": s + 4, "end": s + 8}]
    m = pii.mask(text)
    out = H.doi_offset(ds, m, len(m.text))
    assert m.text[out[0]["start"]:out[0]["end"]] == "[CCCD_1]"
    assert m.text[out[1]["start"]:out[1]["end"]] == "[CCCD_1]"      # vùng nằm giữa giá trị bị che: phủ cả nhãn
    assert H.doi_offset(ds, m, 5) == []                              # ngoài phần được giữ (cắt độ dài)


# ---------- Ràng buộc ----------

def test_chan_rule_moves_conclusions_from_unconfirmed_values():
    tl = {"phat_hien": [{"rule_id": "lai_suat", "start": 10, "end": 30, "dieu_khoan": "Điều 3", "trich_dan": "x",
                         "can_cu": [{"dieu": 468}]},
                        {"rule_id": "phat", "start": 100, "end": 120, "can_cu": []}],
          "da_kiem_tra": [{"rule_id": "coc", "ket_qua": "dat", "start": 25, "end": 40}],
          "bat_loi": [], "can_xem_lai": [], "stats": {}}
    out = H.chan_rule(tl, [(20, 26)])
    assert [f["rule_id"] for f in out["phat_hien"]] == ["phat"] and out["da_kiem_tra"] == []
    assert [(x["rule_id"], x["ly_do"]) for x in out["can_xem_lai"]] == [("lai_suat", H.LY_DO_RULE),
                                                                        ("coc", H.LY_DO_RULE)]
    assert out["stats"]["chan_viet_tay"] == 2
    assert H.chan_rule(tl, []) is tl


def test_danh_dau_flags_and_demotes():
    text = "Điều 1. Tiền cọc [không đọc được] đồng.\nĐiều 2. Bên A ký tên Nguyễn Văn Anh."
    a = text.index("[không"), text.index("Nguyễn")
    ds = [{"id": 1, "trang": 0, "loai": "fill", "trang_thai": H.CHUA, "start": a[0], "end": a[0] + len(R.CHO_TRONG)},
          {"id": 2, "trang": 0, "loai": "fill", "trang_thai": H.SUA, "start": a[1], "end": a[1] + 14}]
    result = {"canh_bao": [
        {"danh_gia": "vi_pham", "trich_dan": "Tiền cọc [không đọc được] đồng.", "dieu_khoan": "Điều 1",
         "van_de": "Tiền cọc vượt mức", "can_cu": [{"p": 0}]},
        {"danh_gia": "rui_ro", "trich_dan": "Bên A ký tên Nguyễn Văn Anh.", "dieu_khoan": "Điều 2"},
        {"danh_gia": "vi_pham", "vi_tri": {"start": a[1], "end": a[1] + 5}, "trich_dan": "Nguyễn"},
        {"danh_gia": "rui_ro", "trich_dan": "Điều 1. Tiền cọc", "dieu_khoan": "Điều 1"}],
        "can_xem_lai": [], "thieu_sot": [{"trich_dan": "Bên A ký tên"}]}
    out = H.danh_dau(result, ds, text)
    assert [f["danh_gia"] for f in out["canh_bao"]] == ["rui_ro", "vi_pham", "rui_ro"]
    assert [f.get("viet_tay") for f in out["canh_bao"]] == [True, True, None]   # vi_pham trên vùng đã sửa: giữ
    assert len(out["can_xem_lai"]) == 1
    x = out["can_xem_lai"][0]
    assert x["viet_tay"] and x["ly_do_xem_lai"] == H.LY_DO_XEM_LAI and x["tai_lieu"] == [0]
    assert out["thieu_sot"] == [{"trich_dan": "Bên A ký tên"}]                   # không chạm vùng
    assert out["vung_viet_tay"]["so_vung"] == 2 and out["vung_viet_tay"]["ha_trai_luat"] == 1
    assert all(set(v) == {"id", "trang", "loai", "trang_thai", "start", "end"}
               for v in out["vung_viet_tay"]["vung"])                            # không lưu chữ vùng
    assert H.danh_dau(out, ds, text)["canh_bao"] == out["canh_bao"]              # chạy lại: không đổi
    assert H.danh_dau(result, [], text) is result


def test_ngay_ky_unconfirmed_counts_as_missing():
    text = "Hôm nay, ngày 12 tháng 3 năm 2025, tại Hà Nội"
    nk = {"gia_tri": "2025-03-12", "trich_dan": "ngày 12 tháng 3 năm 2025"}
    s = text.index("12")
    assert H.ngay_ky_hop_le(nk, text, [(s, s + 2)]) is None
    assert H.ngay_ky_hop_le(nk, text, [(0, 3)]) == nk
    assert H.ngay_ky_hop_le({"trich_dan": f"ngày {R.CHO_TRONG} tháng 3"}, text, []) is None
    assert H.ngay_ky_hop_le(None, text, [(0, 1)]) is None


def test_kho_vung_owner_ttl_and_cap(monkeypatch):
    k = H.KhoVung(ttl_s=10, max_muc=2)
    k.put("a", "u1", {"x": 1})
    assert k.get("a", "u2") is None and k.get("a", "u1") == {"x": 1}
    k.put("b", "u1", {})
    k.put("c", "u1", {})
    assert k.get("a", "u1") is None                       # quá số mục: bỏ mục cũ nhất
    assert k.pop("b", "u2") is None and k.pop("b", "u1") == {}
    big = H.KhoVung(max_byte=100)
    big.put("a", "u1", {"anh": {1: b"x" * 60}})
    big.put("b", "u1", {"anh": {1: b"x" * 60}})
    assert big.get("a", "u1") is None and big.get("b", "u1")       # quá tổng dung lượng: bỏ mục cũ nhất
    now = H.time.monotonic()
    monkeypatch.setattr(H.time, "monotonic", lambda: now + 11)
    assert k.get("c", "u1") is None


# ---------- Luồng v2: prepare → xác nhận → phân tích ----------

def test_chat_intake_scan_then_prepare_has_regions(tai_lieu):
    """Bước 4b qua ô chat: nhận diện trên văn bản mà vùng viết tay để trống (không gửi chữ OCR tay cho LLM); [Rà soát]
    từ intake_id hiện vùng cần xác nhận như /review, loại người dùng chọn ở thẻ vẫn được giữ."""
    store, kho, client = drafts.MemoryDrafts(), H.KhoVung(), GhiClient()
    src = {"type": "file", "name": "hd.png"}
    out = v2.intake_scan(client, tai_lieu, store=store, owner="u1", source=src, cau_hoi="rà soát giúp", kho=kho)
    d = store.get("u1", out["intake_id"])
    assert d["kind"] == "intake" and out["vung_viet_tay"] == 3
    assert d["masked_text"].count(R.CHO_TRONG) == 3
    assert not any(s in x for x in client.sent + [json.dumps(d, ensure_ascii=False)] for s in BI_MAT)
    assert kho.get(out["intake_id"], "u2") is None

    p = v2.prepare_from_intake(client, store=store, owner="u1", intake_id=out["intake_id"], contract_type="dat_coc",
                               kho=kho)
    assert [v["trang_thai"] for v in p["vung_can_xac_nhan"]] == [H.CHUA] * 3
    assert p["loai_hop_dong"]["ma"] == "dat_coc" and p["loai_hop_dong"]["nguon"] == "nguoi_dung"
    assert p["document"]["name"] == "hd.png"
    assert v2.anh_vung("u1", p["draft_id"], p["vung_can_xac_nhan"][0]["id"], kho=kho)[:3] == b"\xff\xd8\xff"
    assert kho.get(out["intake_id"], "u1") is not None           # bấm lại [Rà soát] sau khi huỷ vẫn được
    items = [{"id": v["id"], "trang_thai": "bo_qua"} for v in p["vung_can_xac_nhan"]]
    p2 = v2.xac_nhan_vung(client, store=store, owner="u1", draft_id=p["draft_id"], items=items, kho=kho)
    assert {v["trang_thai"] for v in p2["vung_can_xac_nhan"]} == {H.BO_QUA}
    assert p2["loai_hop_dong"]["ma"] == "dat_coc"                # lựa chọn ở thẻ chat không mất khi xác nhận vùng
    assert not any(s in x for x in client.sent for s in BI_MAT)


def test_chat_intake_text_unchanged_without_scan(monkeypatch):
    store, kho = drafts.MemoryDrafts(), H.KhoVung()
    out = v2.intake(GhiClient(), "Điều 1. " + "Bên A cho Bên B thuê nhà. " * 20, store=store, owner="u1",
                    source={"type": "file", "name": "hd.docx"})
    p = v2.prepare_from_intake(GhiClient(), store=store, owner="u1", intake_id=out["intake_id"], kho=kho)
    assert "vung_can_xac_nhan" not in p and p.get("anh_xa") == {}


def test_rag_api_intake_tries_scan():
    s = _rag_api_fn("review_intake_endpoint")
    assert s.index("review_v2.doc_dau_vao") < s.index("review_v2.intake_scan") < s.index("review_v2.intake,")


def test_prepare_confirm_analyze_flow(tai_lieu, capsys):
    store, kho, client = drafts.MemoryDrafts(), H.KhoVung(), GhiClient()
    out = v2.prepare_scan(client, tai_lieu, store=store, owner="u1", source={"type": "file", "name": "hd.png"},
                          kho=kho)
    d1 = store.get("u1", out["draft_id"])
    vs = out["vung_can_xac_nhan"]
    assert [v["trang_thai"] for v in vs] == [H.CHUA] * 3 and all(v["ly_do"] for v in vs)
    assert all(d1["masked_text"][v["start"]:v["end"]] == R.CHO_TRONG for v in vs)
    assert d1["vung"] == [{k: v[k] for k in ("id", "trang", "loai", "trang_thai", "start", "end")} for v in vs]
    assert out["ngay_ky"] is None                         # ngày ký nằm ở vùng chưa xác nhận
    assert [v["chu_ocr"] for v in vs] == ["12", "", ""]   # chỉ trong response
    assert vs[2]["nhan"] == "Bên A đặt cọc cho Bên B số tiền" and "nhan" not in d1["vung"][2]
    assert "chu_ocr" not in json.dumps(d1["vung"])
    assert out["goi_y_chu"] is False
    assert not any(s in x for x in client.sent + [json.dumps(d1, ensure_ascii=False)] for s in BI_MAT[:2])
    assert v2.anh_vung("u1", out["draft_id"], vs[0]["id"], kho=kho)[:3] == b"\xff\xd8\xff"
    assert v2.anh_vung("u2", out["draft_id"], vs[0]["id"], kho=kho) is None

    ngay, ten, tien = (v["id"] for v in vs)
    items = [{"id": ngay, "trang_thai": "xac_nhan"}, {"id": ten, "trang_thai": "sua", "chu": "Nguyễn Văn An"},
             {"id": tien, "trang_thai": "bo_qua"}]
    with pytest.raises(v2.V2Error):
        v2.xac_nhan_vung(client, store=store, owner="u2", draft_id=out["draft_id"], items=items, kho=kho)
    out2 = v2.xac_nhan_vung(client, store=store, owner="u1", draft_id=out["draft_id"], items=items, kho=kho)
    assert out2["draft_id"] != out["draft_id"] and kho.get(out["draft_id"], "u1") is None
    d2 = store.get("u1", out2["draft_id"])
    vs2 = {v["id"]: v for v in out2["vung_can_xac_nhan"]}
    assert [vs2[i]["trang_thai"] for i in (ngay, ten, tien)] == [H.XAC_NHAN, H.SUA, H.BO_QUA]
    assert vs2[ten]["chu"] == "Nguyễn Văn An" and "chu" not in vs2[ngay]
    assert d2["masked_text"][vs2[ten]["start"]:vs2[ten]["end"]].startswith("[CA_NHAN_")     # che SAU khi ghép
    assert "Nguyễn Văn An" in out2["anh_xa"].values() and "Nguyễn Văn An" not in d2["masked_text"]
    assert out2["ngay_ky"]["gia_tri"] == "2025-03-12"
    assert not any(s in x for x in client.sent for s in BI_MAT)

    def inner(client, search, text, **kw):
        yield {"type": "result", "warnings": [], "can_xem_lai": [], "passages": [], "canh_bao": [
            {"danh_gia": "vi_pham", "trich_dan": "Bên A đặt cọc cho Bên B số tiền [không đọc được] đồng.",
             "dieu_khoan": "Điều 1", "van_de": "Tiền cọc quá cao", "can_cu": []}]}

    ben = out2["cac_ben"][0]["nhan"]
    evs = list(v2.analyze_events(inner, client, None, store=store, owner="u1", draft_id=out2["draft_id"], party=ben))
    res = evs[-1]
    assert res["canh_bao"] == [] and res["can_xem_lai"][0]["ly_do_xem_lai"] == H.LY_DO_XEM_LAI
    assert res["vung_viet_tay"]["bo_qua"] == 1 and res["vung_viet_tay"]["sua"] == 1
    logs = capsys.readouterr().out
    assert not any(s in logs for s in BI_MAT + ("Trần Thị Bình",))


def test_analyze_passes_unconfirmed_spans_to_rules_and_checklist(tai_lieu, monkeypatch):
    from services.contract_review import checklist as CL
    from services.contract_review.rules import apply as RA

    store, kho = drafts.MemoryDrafts(), H.KhoVung()
    out = v2.prepare_scan(GhiClient(), tai_lieu, store=store, owner="u1", source={"type": "file"}, kho=kho)
    seen = {}
    monkeypatch.setenv("DOC_REVIEW_RULES", "true")
    monkeypatch.setenv("DOC_REVIEW_CHECKLIST", "true")
    span = next(v for v in out["vung_can_xac_nhan"] if v["id"] == 3)
    monkeypatch.setattr(RA, "run", lambda c, t, m: {"phat_hien": [{"rule_id": "r", "start": span["start"],
                                                                    "end": span["end"], "can_cu": []}],
                                                     "can_xem_lai": [], "da_kiem_tra": [], "bat_loi": [],
                                                     "warnings": [], "stats": {}})
    monkeypatch.setattr(RA, "merge", lambda o, tl, t: {**o, "tl": tl})

    def cl_run(c, t, m, vung_chua_xac_nhan=None):
        seen["cl"] = vung_chua_xac_nhan
        return {"trang_thai": "ok", "thong_ke": {}}

    monkeypatch.setattr(CL, "run", cl_run)
    monkeypatch.setattr(CL, "merge", lambda o, dm: o)

    def inner(client, search, text, **kw):
        yield {"type": "result", "warnings": [], "canh_bao": [], "can_xem_lai": [], "passages": []}

    ben = out["cac_ben"][0]["nhan"] if out["cac_ben"] else "trung_lap"
    res = list(v2.analyze_events(inner, GhiClient(), None, store=store, owner="u1", draft_id=out["draft_id"],
                                 party=ben))[-1]
    assert seen["cl"] == [(v["start"], v["end"]) for v in out["vung_can_xac_nhan"]]
    assert res["tl"]["phat_hien"] == [] and res["tl"]["can_xem_lai"][0]["ly_do"] == H.LY_DO_RULE


def test_suggestions_only_in_memory(tai_lieu, monkeypatch):
    from services.contract_review import vietocr as V

    store, kho = drafts.MemoryDrafts(), H.KhoVung()
    out = v2.prepare_scan(GhiClient(), tai_lieu, store=store, owner="u1", source={"type": "file"}, kho=kho)
    assert v2.goi_y_vung("u1", out["draft_id"], kho=kho) == {"goi_y": {}}          # cờ tắt: không gợi ý
    monkeypatch.setattr(V, "san_sang", lambda: True)
    reads = iter(["Thảo", "Nguyễn Văn An", "5O.OOO.OOO"])
    monkeypatch.setattr(V, "recognize", lambda img, s=None: V.NhanDang(next(reads), [0.9], 0.9))
    g = v2.goi_y_vung("u1", out["draft_id"], kho=kho)["goi_y"]
    assert g["2"] == {"chu_may_doc": "Nguyễn Văn An", "o_so": False, "dien_san": "Nguyễn Văn An", "doc_kem": False}
    assert g["3"]["o_so"] and g["3"]["dien_san"] == "5O.OOO.OOO"                    # số cũng điền sẵn, đúng như máy đọc
    d = store.get("u1", out["draft_id"])
    assert d["masked_text"].count(R.CHO_TRONG) == 3 and "5O.OOO.OOO" not in json.dumps(d, ensure_ascii=False)     # chưa xác nhận: không vào bản nháp
    assert "Nguyễn Văn An" not in json.dumps(store.get("u1", out["draft_id"]), ensure_ascii=False)
    assert v2.goi_y_vung("u1", out["draft_id"], kho=kho)["goi_y"] == g             # nhớ trong bộ nhớ, không đọc lại
    with pytest.raises(v2.V2Error):
        v2.goi_y_vung("u2", out["draft_id"], kho=kho)


# ---------- Nối dây trong rag_api.py (AST: import rag_api sẽ kết nối DB) ----------

def _rag_api_fn(name: str) -> str:
    import ast
    from pathlib import Path

    src = (Path(__file__).resolve().parents[1] / "rag_api.py").read_text(encoding="utf-8")
    n = next(n for n in ast.walk(ast.parse(src))
             if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name)
    return ast.get_source_segment(src, n)


def test_rag_api_region_endpoints_behind_flags():
    gate = _rag_api_fn("_review_handwriting_on")
    assert "review_flags.V2" in gate and "review_flags.HANDWRITING" in gate and "_DRAFT_ID.fullmatch" in gate
    for name in ("review_region_image", "review_region_suggestions", "review_region_confirm"):
        s = _rag_api_fn(name)
        assert "_review_handwriting_on(draft_id)" in s and "Depends(require_login)" in s
    assert '"Cache-Control": "private, no-store"' in _rag_api_fn("review_region_image")
    c = _rag_api_fn("review_region_confirm")
    assert c.index("_review_handwriting_on") < c.index("_rate_check(") < c.index("xac_nhan_vung")


def test_rag_api_prepare_tries_scan_before_old_path():
    s = _rag_api_fn("review_prepare")
    assert s.index("review_v2.doc_dau_vao") < s.index("review_v2.prepare_scan") < s.index("review_v2.prepare,")
    assert "review_v2.doc_scan" not in s and "review_v2.extract_input" not in s     # mọi nguồn qua doc_dau_vao


def test_doc_dau_vao_link_fetched_once_scan_then_text(monkeypatch):
    """Bước 4b: link trỏ tới PDF scan đi đường scan như file; không phải scan → chữ như cũ, không tải lại link."""
    tai = []
    monkeypatch.setattr(dr, "fetch_link", lambda url: tai.append(url) or (b"%PDF-x", "application/pdf",
                                                                           "https://vd.test/hd.pdf"))
    goi = []
    monkeypatch.setattr(v2, "doc_scan", lambda d, n, ct: goi.append((d, n, ct)) or "TL")
    assert v2.doc_dau_vao(None, "", "", "https://vd.test/x", "") == ("TL", "", [], {"type": "url", "url": "https://vd.test/x"})
    assert tai == ["https://vd.test/x"] and goi == [(b"%PDF-x", "/hd.pdf", "application/pdf")]

    monkeypatch.setattr(v2, "doc_scan", lambda d, n, ct: None)
    monkeypatch.setattr(dr, "text_from_bytes", lambda d, n, ct: ("chữ hợp đồng", ["cảnh báo"]))
    assert v2.doc_dau_vao(None, "", "", "https://vd.test/x", "") == \
        (None, "chữ hợp đồng", ["cảnh báo"], {"type": "url", "url": "https://vd.test/x"})
    assert len(tai) == 2                                                   # mỗi lượt một lần tải


def test_doc_dau_vao_file_and_text(monkeypatch):
    monkeypatch.setattr(v2, "doc_scan", lambda d, n, ct: "TL" if d == b"scan" else None)
    assert v2.doc_dau_vao(b"scan", "a.pdf", "application/pdf", "", "")[0] == "TL"
    assert v2.doc_dau_vao(b"scan", "a.pdf", "application/pdf", "", "")[3] == {"type": "file", "name": "a.pdf"}
    monkeypatch.setattr(dr, "fetch_link", lambda url: pytest.fail("không được tải link"))
    assert v2.doc_dau_vao(None, "", "", "", "Điều 1. Nội dung") == (None, "Điều 1. Nội dung", [], {"type": "text"})
