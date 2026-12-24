"""Bộ câu bước 6 (evaluation/drafting_intent/cau_sua.yaml) chạy chung với bộ đọc câu ở trình duyệt. Bản Python chỉ giữ phần đang dùng: ở đây
kiểm nó không nói ngược với nhãn, và câu đã thay thông tin cá nhân bằng nhãn vẫn được nhận diện như câu gốc."""
from pathlib import Path

import pytest
import yaml

from services.drafting import intent

CAU = yaml.safe_load((Path(__file__).resolve().parent.parent / "evaluation/drafting_intent/cau_sua.yaml").read_text(encoding="utf-8"))
VIEC = {"sua", "hoi", "ngoai_o", "chan", "soan", "tu_choi", "hoan_tac", "nhac_bam", "chat"}
ten = lambda x: x["id"]  # noqa: E731


def _the(x):
    loai = x.get("the", "vay")
    return intent.The("dien", loai) if loai and not x.get("van_ban") else None


def _thay_nhan(x):
    cau, dem = x["cau"], 0
    for loai, gt, _ in x.get("rieng", []):
        dem += 1
        cau = cau.replace(gt, f"[{'CCCD' if loai == 'so' else 'CA_NHAN'}_{dem}]")
    return cau


def test_luoc_do():
    assert len(CAU) == 200 and len({x["id"] for x in CAU}) == 200
    for x in CAU:
        assert x["viec"] in VIEC and ("o" in x) == (x["viec"] == "sua") and ("hoi" in x) == (x["viec"] == "hoi"), x["id"]
        assert all(len(r) == 3 and r[1] in x["cau"] for r in x.get("rieng", [])), x["id"]


@pytest.mark.parametrize("x", [x for x in CAU if x["viec"] in ("chat", "ngoai_o", "tu_choi")], ids=ten)
def test_khong_doi_o_khi_nhan_noi_khong(x):
    assert intent.xet(x["cau"], _the(x)).nhanh != "cap_nhat"


@pytest.mark.parametrize("x", [x for x in CAU if x["viec"] == "sua" and not x.get("rieng")], ids=ten)
def test_da_nhan_la_sua_thi_gia_tri_dung(x):
    kq = intent.xet(x["cau"], _the(x))
    if kq.nhanh == "cap_nhat":                     # câu bản Python chưa hiểu thì trình duyệt lo, không mở rộng ở đây
        chung = {k: str(v) for k, v in (kq.goi_y or {}).items() if k in x["o"]}
        assert chung and all(v == str(x["o"][k]) for k, v in chung.items())


@pytest.mark.parametrize("x", [x for x in CAU if x["viec"] == "soan"], ids=ten)
def test_thay_nhan_khong_lam_lech_nhan_dien(x):
    goc, nhan = intent.xet(x["cau"]), intent.xet(_thay_nhan(x))
    assert (nhan.nhanh, nhan.loai) == (goc.nhanh, goc.loai)
