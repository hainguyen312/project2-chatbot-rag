"""`services.contract_review.vietocr`: port VietOCR ONNX + chính sách gợi ý của P-030 (bước 4b mục 3)."""
from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

from services.contract_review import ocr_regions as R
from services.contract_review import vietocr as V

VOCAB = V.load_config()["vocab"]
PARITY = json.loads((Path(__file__).parent / "data" / "vietocr_parity_p030.json").read_text(encoding="utf-8"))


def _ids(text: str) -> list[int]:
    return [V.SOS] + [VOCAB.index(c) + 4 for c in text] + [V.EOS]


# ---------- Giải mã, tiền xử lý ----------

def test_vocab_and_dataset_from_config():
    cfg = V.load_config()
    assert len(VOCAB) == 229 and "đ" in VOCAB and "Ự" in VOCAB
    assert (cfg["dataset"]["image_height"], cfg["dataset"]["image_min_width"], cfg["dataset"]["image_max_width"]) == (32, 32, 512)


def test_decode_ids():
    assert V.decode_ids(_ids("Hường 8%"), VOCAB) == "Hường 8%"
    assert V.decode_ids([V.SOS, 4, 5, V.EOS, 6], VOCAB) == VOCAB[0] + VOCAB[1]   # cắt tại <eos>
    assert V.decode_ids([4, 3], VOCAB) == VOCAB[0] + "*"                           # không <sos>
    assert V.decode_ids([V.SOS, 0, 4], VOCAB) == "<pad>" + VOCAB[0]               # như Vocab.decode của vietocr


def test_char_probs_align_with_text():
    ids = _ids("ab")
    probs = [0.91234, 0.5, 0.99]   # 2 ký tự + <eos>
    assert V.char_probs(ids, probs) == [0.9123, 0.5]
    assert V.char_probs([V.SOS, 4, 5], [0.2, 0.3]) == [0.2, 0.3]   # không có <eos>: giữ hết


@pytest.mark.parametrize("size,width", [((100, 50), 70), ((10, 80), 32), ((4000, 40), 512), ((61, 32), 70)])
def test_preprocess_shape(size, width):
    arr = V.preprocess(Image.new("RGB", size, "white"))
    assert arr.shape == (1, 3, 32, width) and arr.dtype == np.float32 and float(arr.max()) == 1.0


class FakeSession:
    def __init__(self, outputs):
        self.outputs, self.calls = list(outputs), []

    def run(self, _names, feeds):
        self.calls.append({k: np.array(v) for k, v in feeds.items()})
        return [self.outputs.pop(0)]


def _logits(best: int, n: int = 237, margin: float = 3.0) -> np.ndarray:
    z = np.zeros((1, n), dtype=np.float32)
    z[0, best] = margin
    return z


def test_greedy_scored_with_fake_sessions():
    memory = np.zeros((5, 1, 256), dtype=np.float32)
    enc = FakeSession([memory])
    dec = FakeSession([_logits(10), _logits(11), _logits(V.EOS)])
    ids, probs = V.greedy_scored(enc, dec, np.zeros((1, 3, 32, 40), dtype=np.float32))
    assert ids == [V.SOS, 10, 11, V.EOS]
    expected = float(np.exp(3) / (np.exp(3) + 236))
    assert probs == pytest.approx([expected] * 3)
    assert [c["tgt"].ravel().tolist() for c in dec.calls] == [[1], [1, 10], [1, 10, 11]]   # chạy lại cả chuỗi mỗi bước
    assert dec.calls[0]["tgt"].shape == (1, 1) and dec.calls[0]["tgt"].dtype == np.int64


def test_greedy_stops_at_max_steps():
    enc = FakeSession([np.zeros((5, 1, 256), dtype=np.float32)])
    dec = FakeSession([_logits(10)] * V.MAX_STEPS)
    ids, probs = V.greedy_scored(enc, dec, np.zeros((1, 3, 32, 40), dtype=np.float32))
    assert len(ids) == V.MAX_STEPS + 1 and len(probs) == V.MAX_STEPS


# ---------- Tương đương với P-030 (cần model; không có thì bỏ qua) ----------

def _sessions_or_skip():
    pytest.importorskip("onnxruntime")
    try:
        return V.load(V.model_dir())
    except V.ModelKhongSanSang as e:
        pytest.skip(f"không có model VietOCR: {e}")


@pytest.mark.parametrize("case", PARITY["ca"], ids=lambda c: f"seed{c['seed']}")
def test_same_output_as_p030(case):
    from tests.vietocr_synth import synth_line

    s = _sessions_or_skip()
    arr = V.preprocess(synth_line(case["seed"]))
    assert list(arr.shape) == case["shape"]
    assert hashlib.sha256(arr.tobytes()).hexdigest() == case["input_sha256"]
    ids, probs = V.greedy_scored(s.encoder, s.decoder, arr)
    assert ids == case["ids"]
    assert V.decode_ids(ids, s.vocab) == case["text"]
    assert V.char_probs(ids, probs) == case["char_probs"]


# ---------- Nạp model: ghim mã băm ----------

def test_load_refuses_missing_and_wrong_hash(tmp_path):
    with pytest.raises(V.ModelKhongSanSang, match="thiếu encoder"):
        V.load(tmp_path)
    for name in V.MODEL_SHA256:
        (tmp_path / name).write_bytes(b"model gia")
    with pytest.raises(V.ModelKhongSanSang, match="sai mã băm"):
        V.load(tmp_path)


def test_model_dir_env(monkeypatch, tmp_path):
    monkeypatch.setenv("VIETOCR_MODEL_DIR", str(tmp_path))
    assert V.model_dir() == tmp_path
    monkeypatch.delenv("VIETOCR_MODEL_DIR")
    assert V.model_dir() == V.DEFAULT_MODEL_DIR


def test_flag_off_means_no_suggestions(monkeypatch):
    monkeypatch.delenv("DOC_REVIEW_HANDWRITING_OCR", raising=False)
    called = []
    monkeypatch.setattr(V, "load", lambda *a, **k: called.append(1))
    assert V.san_sang() is False and called == []


def test_flag_on_without_model_degrades(monkeypatch, tmp_path):
    monkeypatch.setenv("DOC_REVIEW_HANDWRITING_OCR", "true")
    monkeypatch.setattr(V, "_sessions", None)
    monkeypatch.setenv("VIETOCR_MODEL_DIR", str(tmp_path))
    assert V.san_sang() is False


# ---------- Chính sách điền sẵn (P-030 suggest.ts) ----------

@pytest.mark.parametrize("text", ["50.000.000", "8%", "12/3/2025", "0912 345 678", "150.DDD.DDD", "1O0"])
def test_numeric(text):
    assert V.is_numeric_value(text)


@pytest.mark.parametrize("text", ["Nguyễn Văn An", "Kiên Giang", "", "Công ty 3 Sao"])
def test_not_numeric(text):
    assert not V.is_numeric_value(text)


def nd(text: str, mn: float) -> V.NhanDang:
    return V.NhanDang(text, [mn] * len(text), mn)


def test_numbers_never_prefilled_even_when_confident():
    for text in ("67.700.000 đồng", "10%", "21/8/26", "9018967174"):
        g = V.to_suggestion(nd(text, 0.93))
        assert g.so and g.dien_san == "" and g.text == text
    # Chữ máy đọc không có số nhưng chữ Tesseract của vùng là dạng số → vẫn là ô số
    g = V.to_suggestion(nd("Sáu mươi", 0.9), ocr_text="6.7OO.OOO")
    assert g.so and g.dien_san == ""
    # Chữ số lẫn trong chữ → ô số
    assert V.to_suggestion(nd("đến 100.000 khi", 0.99)).dien_san == ""
    # Dấu % (VietOCR đọc "0,6%" ra "%") → ô số
    g = V.to_suggestion(nd("%", 0.91))
    assert g.so and g.dien_san == ""


def test_text_prefill_thresholds():
    assert V.to_suggestion(nd("Kiên Giang", 0.6)) == V.GoiY("Kiên Giang", 0.6, False, "Kiên Giang", False)
    # Bước 4b mục 5: đọc kém thì không điền sẵn (ô số bị đọc thành chữ cái có min 0,15–0,46: "8%" → "sé p")
    g = V.to_suggestion(nd("sé p", 0.46))
    assert g.dien_san == "" and g.doc_kem and g.text == "sé p"
    assert V.to_suggestion(nd("Kiên Giang", 0.5)).dien_san == "Kiên Giang"
    assert V.to_suggestion(nd("Kiên Giang", 0.14)).dien_san == ""
    # Ít hơn 2 chữ cái → không điền sẵn
    assert V.to_suggestion(nd("Á .", 0.95)).dien_san == ""
    # Vùng mực Tesseract không đọc ra chữ: có thể lẫn chữ in và số tay trên cùng dòng → không điền sẵn
    g = V.to_suggestion(nd("Lãi chậm thanh toán mỗi", 0.77), ly_do=["khong_doc_duoc", "low_confidence"])
    assert g.dien_san == "" and not g.doc_kem
    assert V.to_suggestion(nd("Kiên Giang", 0.77), ly_do=["low_confidence", "shape"]).dien_san == "Kiên Giang"
    assert V.to_suggestion(nd("..... Thảo ......", 0.7)).text == "Thảo"
    assert V.to_suggestion(nd("", 0.9)) == V.GoiY("", 0.0, False, "", True)


def test_wants_suggestion_only_for_handwriting_signals():
    assert V.wants_suggestion(["low_confidence", "shape"])
    assert V.wants_suggestion(["khong_doc_duoc"])
    assert not V.wants_suggestion(["low_confidence"])


# ---------- Ảnh dòng ----------

def test_line_box_and_trim():
    assert V.line_box((100, 200, 300, 240), 1000, 1000) == (94, 186, 306, 254)
    assert V.line_box((0, 0, 50, 20), 40, 15) == (0, 0, 40, 15)
    img = Image.new("RGB", (300, 40), "white")
    ImageDraw.Draw(img).line([(120, 10), (180, 30)], fill=(20, 20, 120), width=3)
    out = V.trim_to_ink(img)
    assert out.size[1] == 40 and 70 <= out.size[0] <= 80
    blank = Image.new("RGB", (100, 40), "white")
    assert V.trim_to_ink(blank) is blank


def test_goi_y_vung_skips_and_isolates_errors(monkeypatch, caplog):
    page = Image.new("RGB", (800, 400), "white")
    ImageDraw.Draw(page).line([(100, 110), (200, 130)], fill=(20, 20, 120), width=3)
    regs = [
        R.Vung(1, 0, 5, 0, (90, 100, 210, 135), "fill", ["ink"], "Thao"),
        R.Vung(2, 6, 9, 0, (90, 200, 210, 235), "fill", ["low_confidence"], "abc"),           # chữ in đọc kém: không gợi ý
        R.Vung(3, 10, 14, 0, (90, 300, 210, 335), "fill", ["shape"], "12", trang_thai="xac_nhan"),
        R.Vung(4, 15, 30, 0, (90, 100, 210, 135), "fill", ["garbled"], R.CHO_TRONG),
        R.Vung(5, 31, 35, 5, (0, 0, 10, 10), "fill", ["ink"], "x"),                            # trang không có → None
    ]
    seen = []

    def fake_recognize(img, s=None):
        seen.append(img.size)
        return nd("Thảo Nguyên", 0.7) if len(seen) == 1 else nd("1O%", 0.95)

    monkeypatch.setattr(V, "recognize", fake_recognize)
    with caplog.at_level(logging.DEBUG, logger=V.__name__):
        out = V.goi_y_vung([page], regs, sessions=object())
    assert set(out) == {1, 4, 5}
    assert out[1].dien_san == "Thảo Nguyên"
    assert out[4].so and out[4].dien_san == ""
    assert out[5] is None
    assert "Thảo" not in caplog.text and "1O%" not in caplog.text
