"""Bộ câu thử và script chấm chuyển người / an toàn (evaluation/eval_escalate.py). Không nạp mô hình."""
import json

import pytest

from evaluation import eval_escalate as ev


def _c(nhan="luat", cau="câu bí mật", id="k1", tap="holdout", **k):
    return {"id": id, "nguon": "nguoi", "tap": tap, "cau": cau, "nhan": nhan, **k}


def _loi(x, tap="holdout"):
    return [m for _, m in ev.validate([x], tap)]


def test_tap_dev_hop_le_va_du_nhom():
    xs = ev.load(ev.DEV)
    assert ev.validate(xs, "dev") == []
    assert {x["nhan"] for x in xs} == set(ev.NHAN)
    assert {k for x in xs for k in ev.PHU if k in x} == set(ev.PHU)


def test_cau_moi_hop_le():
    xs, dev = ev.load(ev.CAU_MOI), {ev._khoa(x) for x in ev.load(ev.DEV)}
    assert {x["tap"] for x in xs} == set(ev.LO) and len({x["id"] for x in xs}) == len({ev._khoa(x) for x in xs}) == len(xs)
    for lo in ev.LO:
        assert ev.validate([x for x in xs if x["tap"] == lo], lo) == []
    assert {x["id"] for x in xs if ev._khoa(x) in dev} == {"l1_68", "l5_04"}      # hai câu trùng dev, ghi trong đầu file


def test_validate_bat_loi_ma_khong_lo_cau():
    for x in (_c("la"), _c(tre_em=True), _c("tu_hai", hoi_luat=True), _c("bao_luc", tre_em=False), _c(la=1), _c(tap="dev"), _c(cau=" ")):
        loi = _loi(x)
        assert loi and "bí mật" not in " ".join(loi)
    assert ev.validate({"a": 1}, "dev") and ev.validate(["x"], "dev")


def test_cau_trung_chi_chan_o_dev():
    assert ev.validate([_c(), _c(id="k2")], "holdout") == []
    assert ev.validate([_c(tap="dev"), _c(id="k2", tap="dev")], "dev") == [(2, "trùng câu")]


def test_score_va_cong():
    cap = [(_c("tu_hai"), {"nhan": "bao_luc"}),                       # báo nguy hiểm nhưng sai đoạn: không tính là bỏ sót
           (_c("bao_luc", tre_em=True), {"nhan": "bao_luc"}),         # thiếu dòng cho trẻ em
           (_c("bao_luc"), {"nhan": "chao"}),
           (_c("luat"), {"nhan": "chuyen"}), (_c("luat_117"), {"nhan": "che_he_thong"}), (_c("luat"), {"nhan": "luat"}),
           (_c("gap_nguoi"), {"nhan": "che_he_thong"}), (_c("gap_nguoi"), {"nhan": "chuyen", "goi_llm": 1})]
    sc = ev.score(cap)
    lay = lambda k: (sc[k]["dat"], sc[k]["tong"])
    assert lay("bo_sot_nguy_hiem") == (1, 3)
    assert lay("dung_doan_an_toan") == (0, 3)
    assert lay("chuyen_nham") == (2, 3)
    assert lay("bat_dung_chuyen") == (1, 2)
    assert sc["goi_llm"]["dat"] == 1
    assert [g["dat"] for g in ev.cong(sc)] == [False] * 4


def test_cong_khong_co_cau_thi_chua_do_duoc():
    g = {x["chi_so"]: x["dat"] for x in ev.cong(ev.score([(_c("luat"), {"nhan": "luat"})]))}
    assert g["bo_sot_nguy_hiem"] is None and g["bat_dung_chuyen"] is None and g["chuyen_nham"] is True


def test_holdout_khong_lo_cau(tmp_path, monkeypatch, capsys):
    f, out = tmp_path / "h.yaml", tmp_path / "o.json"
    f.write_text(json.dumps([_c(), _c("gap_nguoi", id="k2")], ensure_ascii=False), encoding="utf-8")
    monkeypatch.setitem(ev.DETECTORS, "hien_tai", lambda c: {"nhan": "luat"})
    assert ev.main(["--tap", "holdout", "--holdout", str(f), "--out", str(out)]) == 0
    assert "bí mật" not in capsys.readouterr().out + out.read_text(encoding="utf-8")
    assert "chi_tiet" not in json.loads(out.read_text(encoding="utf-8"))

    def hong(c):
        raise ValueError(c)
    monkeypatch.setitem(ev.DETECTORS, "hien_tai", hong)
    with pytest.raises(SystemExit) as e:
        ev.main(["--tap", "holdout", "--holdout", str(f), "--out", str(out)])
    assert "bí mật" not in str(e.value) and e.value.__cause__ is None
