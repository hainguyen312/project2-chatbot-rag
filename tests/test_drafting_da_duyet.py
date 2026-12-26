"""Mẫu chủ dự án đã duyệt thì không được đổi nội dung dưới cùng một lần duyệt: đổi thì đưa chu_du_an_duyet về null và tăng phien_ban."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest
import yaml

from services.drafting import types as T

DA_DUYET = yaml.safe_load((Path(__file__).parent / "data_drafting_da_duyet.yaml").read_text(encoding="utf-8"))
# Không thuộc nội dung được duyệt: dòng duyệt, và phần chỉ dùng để nhận diện tin nhắn. Khoá mới thêm vào mẫu mặc định được tính.
_NGOAI = {"phien_ban", "ai_doi_chieu", "chu_du_an_duyet", "nguoi_duyet", "ten_van_ban", "tu_khoa", "loai_tru", "thang", "thang_tu_khoa", "hoi"}
_NGOAI_TRUONG = {"ten_goi", "dong_tu_goi", "mac_dinh", "theo_thang"}


def bam(d: dict) -> str:
    x = {k: v for k, v in d.items() if k not in _NGOAI}
    x["truong"] = [{k: v for k, v in t.items() if k not in _NGOAI_TRUONG} for t in d["truong"]]
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()


def loi(d: dict, da_duyet: dict = DA_DUYET) -> str | None:
    """None: hợp lệ. Bản đã có trong sổ thì chữ phải đúng như lúc duyệt; đang ghi đã duyệt thì phải có trong sổ."""
    cu, moi = (da_duyet.get(d["ma"]) or {}).get(d["phien_ban"]), bam(d)
    if cu and cu != moi:
        return f"{d['ma']}: nội dung phiên bản {d['phien_ban']} đã duyệt bị đổi. Đưa chu_du_an_duyet về null và tăng phien_ban."
    if d.get("chu_du_an_duyet") and not cu:
        return (f"{d['ma']}: phiên bản {d['phien_ban']} chưa có trong data_drafting_da_duyet.yaml. Mẫu vừa đổi thì đưa chu_du_an_duyet về null. "
                f"Chủ dự án vừa duyệt đúng bản này thì thêm: {d['phien_ban']}: {moi}")
    return None


@pytest.mark.parametrize("ma", T.THU_TU)
def test_approved_text_is_what_was_approved(ma):
    assert loi(T.LOAI[ma].khai_bao) is None


@pytest.mark.parametrize("ma", ["vay", "xac_nhan_no", "uy_quyen_don_gian", "dat_coc", "mua_ban", "dich_vu", "ban_xe", "thue_nha"])
def test_editing_an_approved_template_needs_null_and_a_new_version(ma):
    goc = T.LOAI[ma].khai_bao
    duyet = {**copy.deepcopy(goc), "phien_ban": 1, "chu_du_an_duyet": {"ten": "A"}}
    so = {ma: {1: bam(duyet)}}
    assert loi(duyet, so) is None

    def khoan(d):
        d["dieu_khoan"][0]["khoan"][0]["noi_dung"] += " Thêm một câu."

    def nhac(d):
        d["ghi_chu_the"][0] += " Thêm."

    def o(d):
        d["truong"][0]["bat_buoc"] = False

    for sua in (khoan, nhac, o, lambda d: d["can_cu"].pop(), lambda d: d["truong"].pop()):
        d = copy.deepcopy(duyet)
        sua(d)
        assert "bị đổi" in loi(d, so)                                              # chỉ sửa chữ
        assert "bị đổi" in loi({**d, "chu_du_an_duyet": None}, so)                  # quên tăng phien_ban
        assert "chưa có trong" in loi({**d, "phien_ban": 2}, so)                    # quên đưa về null
        assert loi({**d, "phien_ban": 2, "chu_du_an_duyet": None}, so) is None


def test_recognition_words_are_not_part_of_the_approval():
    d = copy.deepcopy(T.LOAI["vay"].khai_bao)
    d["tu_khoa"], d["truong"][0]["ten_goi"] = ["khác"], ["khác"]
    assert bam(d) == bam(T.LOAI["vay"].khai_bao)
