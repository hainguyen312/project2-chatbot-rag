"""Gợi ý chữ cho vùng viết tay bằng VietOCR tinh chỉnh (ONNX, onnxruntime CPU trên server) — bước 4b mục 3.

Sau cờ `DOC_REVIEW_HANDWRITING_OCR` (mặc định tắt). Gợi ý chỉ để điền sẵn ô nhập; vùng chỉ thành `xac_nhan` khi người
dùng bấm. Gợi ý, ảnh cắt và xác suất chỉ nằm trong bộ nhớ của request: không vào bản nháp, lịch sử hay log.

Port từ P-030 (origin/develop):
- `eval/ocr/vietocr_onnx.py`: `preprocess` (cao 32 px, rộng làm tròn lên bội 10 trong [32, 512], LANCZOS, chia 255),
  `decode_ids`, `greedy_scored` (xác suất softmax của token được chọn mỗi bước), `char_probs`;
- `frontend/src/lib/handwriting/suggest.ts`: khung cắt quanh vùng, bỏ trắng thừa hai bên, phân loại ô số/chữ, chính
  sách điền sẵn.

Chính sách điền sẵn (chủ dự án quyết định, 03-thiet-ke.md mục 9): điền chữ VietOCR đọc được vào **mọi** ô có kết quả, kể cả số,
tiền, ngày, %. Người dùng xem ảnh và xác nhận từng ô; ô chưa xác nhận không vào mô hình, bảng soạn thảo hay kết luận. Máy đọc
sai nhiều và tự tin như nhau khi đúng và sai (P-030 `eval/ocr/results/finetune.md`: số đọc đúng `min` 0,72–0,93, sai
0,90–0,93), nên không có mức tin cậy nào được coi là đã đúng; dưới 0,5 thì ghi thêm "Dễ sai".

Model không nằm trong repo: `encoder.fp16.onnx`, `decoder.fp16.onnx` ở `VIETOCR_MODEL_DIR` hoặc `models/vietocr/`
(gitignore; Docker: mount thư mục, không bake vào image). Sai SHA-256 → từ chối nạp. Thiếu model hoặc thiếu onnxruntime →
không có gợi ý, luồng xác nhận chạy như khi tắt cờ.

Giấy phép: cấu hình (`vietocr_config/`) là Apache-2.0 của pbcquoc/vietocr v0.3.2. Trọng số gốc VietOCR không ghi giấy
phép; bản tinh chỉnh huấn luyện thêm trên UIT-HWDB (chỉ cho nghiên cứu). **Chỉ dùng học thuật, phi thương mại**
(P-030 ADR 006).
"""
from __future__ import annotations

import difflib
import hashlib
import logging
import math
import os
import re
import threading
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence

from services.contract_review import ocr_regions as R

log = logging.getLogger(__name__)

SOS, EOS, MAX_STEPS = 1, 2, 129   # vietocr: tối đa max_seq_length + 1 = 129 bước
MODEL_SHA256 = {
    "encoder.fp16.onnx": "8331208b253aad2323e55063617d6e463b44d05dd970796bd7a8d0e178d1a8c5",
    "decoder.fp16.onnx": "c186e7d73dbaf477f2e0fc14bfd906faab0fca017197d5d4672e7cd489e48361",
}
CONFIG_DIR = Path(__file__).parent / "vietocr_config"
DEFAULT_MODEL_DIR = Path(__file__).resolve().parents[2] / "models" / "vietocr"

TEXT_LOW_PROB = 0.5    # dưới mức này: ghi "Dễ sai"

# Khung cắt quanh box vùng, theo chiều cao box (P-030 suggest.ts): nét tay hay vượt box OCR (dấu, nét móc);
# lề ngang rộng hơn sẽ ăn vào chữ in liền kề.
PAD_Y, PAD_X = 0.35, 0.15
INK_DROP, TRIM_PAD = 45, 8


# ---------- Cấu hình, tiền xử lý, giải mã (port vietocr_onnx.py) ----------

def load_config(config_dir: Path = CONFIG_DIR) -> dict:
    import yaml

    config = yaml.safe_load((config_dir / "base.yml").read_text(encoding="utf-8"))
    config.update(yaml.safe_load((config_dir / "vgg-transformer.yml").read_text(encoding="utf-8")))
    return config


def preprocess(image, height: int = 32, min_width: int = 32, max_width: int = 512):
    """Như `process_image` của vietocr: cao 32 px, rộng làm tròn lên bội 10 trong [32, 512], LANCZOS, chia 255."""
    import numpy as np
    from PIL import Image

    img = image.convert("RGB")
    width, h = img.size
    new_w = math.ceil(int(height * float(width) / float(h)) / 10) * 10
    new_w = min(max(new_w, min_width), max_width)
    arr = np.asarray(img.resize((new_w, height), Image.Resampling.LANCZOS)).transpose(2, 0, 1) / 255
    return arr[np.newaxis].astype(np.float32)


def decode_ids(ids: Sequence[int], vocab: str) -> str:
    """Như `Vocab.decode`: bỏ <sos>, cắt tại <eos>; id ≥ 4 là ký tự thứ id − 4 của vocab."""
    ids = list(ids)
    first = 1 if SOS in ids else 0
    last = ids.index(EOS) if EOS in ids else None
    names = {0: "<pad>", 1: "<sos>", 2: "<eos>", 3: "*"}
    return "".join(names.get(i) or vocab[i - 4] for i in ids[first:last])


def _softmax_at(logits, index: int) -> float:
    import numpy as np

    z = logits.astype(np.float64)
    z = z - z.max()
    return float(math.exp(z[index]) / np.exp(z).sum())


def greedy_scored(encoder, decoder, image) -> tuple[list[int], list[float]]:
    """Giải mã tham lam; kèm xác suất token được chọn ở mỗi bước (cùng độ dài với `ids[1:]`)."""
    import numpy as np

    memory = encoder.run(None, {"img": image})[0]
    ids = [SOS]
    probs: list[float] = []
    for _ in range(MAX_STEPS):
        logits = decoder.run(None, {"tgt": np.asarray(ids, dtype=np.int64)[:, None], "memory": memory})[0][0]
        best = int(logits.argmax())
        probs.append(_softmax_at(logits, best))
        ids.append(best)
        if best == EOS:
            break
    return ids, probs


def char_probs(ids: Sequence[int], probs: Sequence[float]) -> list[float]:
    """Xác suất từng ký tự của chuỗi `decode_ids` (bỏ <sos>, cắt tại <eos>)."""
    ids = list(ids)
    last = ids.index(EOS) if EOS in ids else None
    return [round(p, 4) for p in probs[: (last - 1) if last is not None else None]]


# ---------- Nạp model ----------

class ModelKhongSanSang(RuntimeError):
    pass


def model_dir() -> Path:
    return Path(os.environ.get("VIETOCR_MODEL_DIR") or DEFAULT_MODEL_DIR)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass
class _Sessions:
    encoder: object
    decoder: object
    vocab: str
    dataset: dict


_lock = threading.Lock()
_sessions: Optional[_Sessions] = None


def load(directory: Optional[Path] = None) -> _Sessions:
    """Nạp một lần. Thiếu tệp, sai mã băm, thiếu onnxruntime → ModelKhongSanSang (không đoán model khác)."""
    global _sessions
    with _lock:
        if _sessions is not None and directory is None:
            return _sessions
        d = directory or model_dir()
        for name, digest in MODEL_SHA256.items():
            path = d / name
            if not path.is_file():
                raise ModelKhongSanSang(f"thiếu {name}")
            if _sha256(path) != digest:
                raise ModelKhongSanSang(f"{name} sai mã băm, từ chối nạp")
        try:
            import onnxruntime as ort
        except ImportError as e:
            raise ModelKhongSanSang("chưa cài onnxruntime") from e
        opts = ort.SessionOptions()
        opts.log_severity_level = 3
        enc = ort.InferenceSession(str(d / "encoder.fp16.onnx"), opts, providers=["CPUExecutionProvider"])
        dec = ort.InferenceSession(str(d / "decoder.fp16.onnx"), opts, providers=["CPUExecutionProvider"])
        cfg = load_config()
        s = _Sessions(enc, dec, cfg["vocab"], cfg["dataset"])
        if directory is None:
            _sessions = s
        return s


def san_sang() -> bool:
    """Có gợi ý được không (cờ bật + model đúng mã băm + onnxruntime). Không ném lỗi."""
    from services.contract_review import flags

    if not flags.on(flags.HANDWRITING_OCR):
        return False
    try:
        load()
        return True
    except ModelKhongSanSang as e:
        log.info("VietOCR không dùng được: %s", e)
        return False


@dataclass
class NhanDang:
    text: str
    probs: list[float]
    min: float


def recognize(image, sessions: Optional[_Sessions] = None) -> NhanDang:
    """Một ảnh dòng (PIL, đã cắt gọn) → chuỗi + xác suất từng ký tự."""
    s = sessions or load()
    arr = preprocess(image, s.dataset["image_height"], s.dataset["image_min_width"], s.dataset["image_max_width"])
    ids, probs = greedy_scored(s.encoder, s.decoder, arr)
    cp = char_probs(ids, probs)
    return NhanDang(decode_ids(ids, s.vocab), cp, min(cp) if cp else 0.0)


# ---------- Ảnh dòng cho VietOCR (port suggest.ts) ----------

def line_box(box: R.Box, width: float, height: float) -> tuple[int, int, int, int]:
    """Khung cắt (pixel ảnh trang) quanh box vùng."""
    h = max(1.0, box[3] - box[1])
    return (math.floor(max(0.0, box[0] - PAD_X * h)), math.floor(max(0.0, box[1] - PAD_Y * h)),
            math.ceil(min(width, box[2] + PAD_X * h)), math.ceil(min(height, box[3] + PAD_Y * h)))


def trim_to_ink(image):
    """Bỏ phần trắng thừa hai bên, giữ chiều cao (ảnh bị co về cao 32 px nên khoảng trắng làm chữ nhỏ đi)."""
    import numpy as np

    rgb = np.asarray(image.convert("RGB")).astype(np.float64)
    gray = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    hist = np.bincount(np.round(gray).astype(int).ravel(), minlength=256)
    median = int(np.searchsorted(np.cumsum(hist) * 2, gray.size))
    cols = np.flatnonzero((gray < median - INK_DROP).any(axis=0))
    if cols.size == 0:
        return image
    x0, x1 = max(0, int(cols[0]) - TRIM_PAD), min(gray.shape[1], int(cols[-1]) + 1 + TRIM_PAD)
    if x0 == 0 and x1 == gray.shape[1]:
        return image
    return image.crop((x0, 0, x1, gray.shape[0]))


# ---------- Chính sách điền sẵn (port suggest.ts) ----------

_LOOKALIKE = re.compile(r"[DOoIlSBZ]")
_LEADER = re.compile(r"(?:[._…·]\s*){3,}")


def is_numeric_value(text: str) -> bool:
    """Ô số: có chữ số, và chữ số + chữ cái giống chữ số nhiều hơn các chữ cái còn lại ("50.000.000", "8%", "150.DDD.DDD")."""
    digits = sum(c.isdigit() for c in text)
    lookalike = len(_LOOKALIKE.findall(text))
    letters = sum(c.isalpha() for c in text) - lookalike
    return digits > 0 and digits + lookalike >= letters


def wants_suggestion(reasons: Sequence[str]) -> bool:
    """Chỉ gợi ý cho vùng có dấu hiệu viết tay; chữ in đọc chưa chắc thì giữ chữ Tesseract (đọc chữ in tốt hơn)."""
    return any(r in ("ink", "shape", "garbled", "margin", "khong_doc_duoc") for r in reasons)


@dataclass
class GoiY:
    text: str             # chuỗi máy đọc, hiện cạnh ô
    min: float
    so: bool              # ô số (tiền, %, ngày, mã số)
    dien_san: str         # giá trị điền sẵn vào ô nhập; "" = để trống
    doc_kem: bool


def _tran(s: str) -> str:
    """Chữ thường, không dấu, chỉ chữ và số: để so chữ máy đọc với nhãn in."""
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
    return "".join(c for c in s if c.isalnum())


def bo_nhan_in(text: str, nhan: str) -> str:
    """Bỏ phần nhãn in ở đầu chữ máy đọc ("Mã số thuế: 0312345678" → "0312345678"); chỉ có nhãn → "". Cần khớp từ 2 từ trở
    lên hoặc khớp cả chuỗi: "ngày 15 tháng 5" sau nhãn "Trả lương vào ngày" là chữ viết tay, không phải nhãn."""
    tu, nh = text.split(), [t for t in nhan.split() if _tran(t)]
    if not tu or not nh:
        return text
    for k in range(len(tu), 0, -1):
        dau = _tran(" ".join(tu[:k]))
        if len(dau) < 4 or k < 2 and k < len(tu):
            continue
        for m in range(1, len(nh) + 1):
            if difflib.SequenceMatcher(None, dau, _tran(" ".join(nh[-m:]))).ratio() >= 0.85 and (m >= 2 or m == len(nh)):
                return " ".join(tu[k:]).lstrip(" .:,;-–")
    return text


def to_suggestion(rec: NhanDang, ocr_text: str = "", nhan: str = "") -> GoiY:
    """Chính sách điền sẵn (03-thiet-ke.md mục 9): điền mọi chữ máy đọc được, kể cả số. Để trống khi máy không đọc ra gì, chỉ
    đọc ra dấu câu, hoặc chỉ ra nhãn in. `ocr_text` (Tesseract) chỉ dùng để biết là ô số, không bao giờ dùng để điền."""
    text = bo_nhan_in(R.clean_line(_LEADER.sub(" ", rec.text)), nhan)
    if not any(c.isalnum() for c in text):
        text = ""
    mn = rec.min if text else 0.0
    ocr = "" if ocr_text == R.CHO_TRONG else ocr_text
    so = (bool(re.search(r"[\d%]", text)) or is_numeric_value(text)
          or is_numeric_value(R.clean_line(_LEADER.sub(" ", ocr))))
    return GoiY(text, mn, so, text, mn < TEXT_LOW_PROB)


def goi_y_vung(pages_img: Sequence, regions: Sequence[R.Vung], sessions: Optional[_Sessions] = None) -> dict[int, Optional[GoiY]]:
    """Gợi ý cho các vùng chưa xác nhận có dấu hiệu viết tay. `pages_img[i]`: ảnh trang i (đúng ảnh đã OCR).
    Vùng lỗi → None (người dùng gõ tay như khi tắt cờ). Không ghi chữ hay ảnh vào log."""
    out: dict[int, Optional[GoiY]] = {}
    s = sessions or load()
    for r in regions:
        if r.trang_thai != "chua_xac_nhan" or not wants_suggestion(r.ly_do):
            continue
        try:
            img = pages_img[r.trang]
            x0, y0, x1, y1 = line_box(r.box, img.width, img.height)
            if x1 - x0 < 4 or y1 - y0 < 4:
                raise ValueError("vùng quá nhỏ")
            out[r.id] = to_suggestion(recognize(trim_to_ink(img.crop((x0, y0, x1, y1))), s), r.chu_ocr, r.nhan)
        except Exception:  # noqa: BLE001 — một vùng lỗi không chặn các vùng khác
            log.warning("VietOCR lỗi ở một vùng (trang %d)", r.trang)
            out[r.id] = None
    return out
