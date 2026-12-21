"""evaluation/review_sets.py: bộ câu hỏi chat và bộ nhận diện từ ô chat (bước 1b). Offline, không gọi dịch vụ."""
from __future__ import annotations

import copy
import os
import sys
from collections import Counter

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evaluation"))

import review_matching as M  # noqa: E402
import review_sets as RS  # noqa: E402


@pytest.fixture(scope="module")
def cases():
    return M.load_cases()


@pytest.fixture(scope="module")
def chat_sets():
    return RS.load_chat_sets()


@pytest.fixture(scope="module")
def intake(cases):
    return RS.load_intake(cases=cases)


# ── bộ câu hỏi chat ──────────────────────────────────────────────────────────
def test_chat_sets_valid(chat_sets, cases):
    assert RS.validate_chat_sets(chat_sets, cases) == {}


def test_chat_set_shape(chat_sets, cases):
    """05-eval.md mục 1b: ~40 câu trên ~10 hợp đồng, đủ các kiểu, có cả hợp đồng loại khác."""
    qs = [q for s in chat_sets for q in s["cau_hoi"]]
    assert len(chat_sets) >= 10 and len(qs) >= 40
    assert set(Counter(q["kieu"] for q in qs)) == RS.KIEU_CAU_HOI
    loai = {c["id"]: c["loai_hop_dong"] for c in cases}
    assert M.KHAC in {loai[s["case"]] for s in chat_sets}
    # câu xu_ly_vi_pham: có câu đủ dữ kiện (số liệu có đáp án) và câu thiếu dữ kiện (phải hỏi lại)
    vp = [q for q in qs if q["kieu"] == "xu_ly_vi_pham"]
    assert any(q.get("so_lieu_mong_doi") for q in vp) and any(q.get("hoi_lai_khi_thieu") for q in vp)


def _one(chat_sets, case, qid):
    s = copy.deepcopy(next(x for x in chat_sets if x["case"] == case))
    s["cau_hoi"] = [q for q in s["cau_hoi"] if q["id"] == qid]
    return s, s["cau_hoi"][0]


@pytest.mark.parametrize("case,qid,mutate,msg", [
    ("thue_nha_01_ben_thue", "q1", lambda q: q.update(dieu_mong_doi=["Điều 12"]), "không có trong hợp đồng"),
    ("thue_nha_01_ben_thue", "q1", lambda q: q.update(trich_chua=["mất cọc gấp đôi"]), "trich_chua"),
    ("thue_nha_01_ben_thue", "q3", lambda q: q.update(tu_khoa_khong_co=["tiền đặt cọc"]), "có trong hợp đồng"),
    ("thue_nha_01_ben_thue", "q2", lambda q: q.update(phat_hien_ids=["e9"]), "phat_hien_ids"),
    ("thue_nha_01_ben_thue", "q5", lambda q: q.update(hoi="Hợp đồng của Vũ Thị Lan có cho nuôi chó không?"), "PII"),
    ("lao_dong_01_thu_viec", "q1", lambda q: q.update(can_cu_mong_doi=["Điều 24", "45/2019/QH14"]), "chưa đối chiếu kho"),
    ("lao_dong_01_thu_viec", "q3", lambda q: q.update(hoi="Thử việc 90 ngày có đúng luật không?"), "pii_gia"),
    ("vay_01_lai_vuot_tran", "q4", lambda q: q.update(hop_dong_thu_hai="vay_01_lai_vuot_tran"), "hop_dong_thu_hai"),
    ("mua_ban_01_phat_thuong_mai", "q1", lambda q: q["so_lieu_mong_doi"].update(tien_phat=405000000), "khác kết quả"),
    ("mua_ban_01_phat_thuong_mai", "q1", lambda q: q["du_kien"].update(nguon_ti_le_phat="hop_dong"), "hợp đồng không có '8%'"),
    ("thue_nha_05_doi_ben", "q1", lambda q: q.update(buoc_mong_doi=["GOI_CONG_AN"]), "buoc_mong_doi"),
])
def test_chat_validator_catches_bad_labels(chat_sets, cases, case, qid, mutate, msg):
    s, q = _one(chat_sets, case, qid)
    by_id = {c["id"]: c for c in cases}
    assert RS.validate_chat_set(s, by_id) == []
    mutate(q)
    errs = RS.validate_chat_set(s, by_id)
    assert any(msg in e for e in errs), errs


def test_so_lieu_vi_pham_is_computed_by_code():
    # hạn 19/12/2025 (ngày cuối còn đúng hạn), hôm nay 12/01/2026 → chậm 24 ngày; lãi 10%/năm, làm tròn nửa lên
    got = RS.so_lieu_vi_pham("2026-01-12", {"han": "2025-12-19", "so_tien_cham": 21_000_000, "lai_suat_nam": 10})
    assert got == {"so_ngay_cham": 24, "lai_cham_tra": 138_082}
    # năm nhuận: 28/02/2028 → 01/03/2028 là 2 ngày
    assert RS.so_lieu_vi_pham("2028-03-01", {"han": "2028-02-28", "so_tien_cham": 1})["so_ngay_cham"] == 2
    # tỉ lệ thập phân, làm tròn nửa lên đến đồng (không làm tròn kiểu ngân hàng)
    assert RS.so_lieu_vi_pham("2025-01-02", {"han": "2025-01-01", "so_tien_cham": 101, "ti_le_phat": 0.5})["tien_phat"] == 1
    assert RS.so_lieu_vi_pham("2025-01-02", {"han": "2025-01-01", "so_tien_cham": 2_700_000_000, "ti_le_phat": 8}) \
        == {"so_ngay_cham": 1, "tien_phat": 216_000_000}


# ── bộ nhận diện ─────────────────────────────────────────────────────────────
def test_intake_valid(intake, cases):
    assert RS.validate_intake(intake, cases) == {}


def test_intake_shape(intake, cases):
    """≥ 40 mẫu: mọi hợp đồng gốc của bộ case (cả loại khác), ≥ 10 văn bản dễ nhầm, ≥ 5 đoạn trích ngắn."""
    n = Counter(x["nhan"] for x in intake)
    assert len(intake) >= 40 and n["khong_phai"] >= 10 and n["doan_ngan"] >= 5
    goc = {c["id"] for c in cases if not c.get("hop_dong_tu")}
    assert {x["tu_case"] for x in intake if x.get("tu_case")} == goc
    assert any(x["nhan"] == "hop_dong" and x.get("van_ban") for x in intake)   # hợp đồng khó (không có tiêu đề "HỢP ĐỒNG")


def test_intake_validator_and_scoring(intake, cases):
    bad = [dict(intake[0], nhan="hop_dong", loai_mong_doi="gia_cong"), dict(intake[-1], nhan="la", tu_case="x", van_ban="y")]
    errs = RS.validate_intake(bad, cases)
    assert any("loai_mong_doi" in e for e in errs[bad[0]["id"]])
    assert {"nhan", "tu_case / van_ban"} <= {k for e in errs[bad[1]["id"]] for k in ("nhan", "tu_case / van_ban") if k in e}

    samples = [{"id": "a", "nhan": "hop_dong", "loai_mong_doi": "vay", "text": "vay"},
               {"id": "b", "nhan": "hop_dong", "loai_mong_doi": "khac", "text": "khac"},
               {"id": "c", "nhan": "khong_phai", "loai_mong_doi": None, "text": "vay quyet dinh"},
               {"id": "d", "nhan": "doan_ngan", "loai_mong_doi": None, "text": "dieu"}]
    r = RS.score_intake(samples, lambda t: ("vay" in t, "vay" if "vay" in t else None))
    assert r["nhan_dien_hop_dong"] == 0.5 and r["rasoat_nham"] == 1 and r["loai_dung"] == 1.0
    assert r["bo_sot"] == ["b"] and r["nham"] == ["c"]


# ── tab "Đánh giá & test" ────────────────────────────────────────────────────
def test_intake_suite_registered_and_committed_result_normalizes():
    import glob
    import json

    from services.evalhub.suites import SUITES_BY_ID, suite_for_file

    s = SUITES_BY_ID["review_intake"]
    assert s.build_argv({"detector": "fe"}, "/tmp/o.json")[1:] == [
        "evaluation/review_sets.py", "--intake", "--detector", "fe", "--out", "/tmp/o.json"]
    files = sorted(glob.glob(os.path.join(RS.HERE, "results", "review_intake_*.json")))
    assert files, "chưa có kết quả bộ nhận diện trong evaluation/results"
    assert suite_for_file(os.path.basename(files[-1])).id == "review_intake"
    raw = json.load(open(files[-1], encoding="utf-8"))
    n = s.normalize(raw)
    assert n["metrics"]["mau"] == len(raw["chi_tiet"]) and n["metrics"]["cost.total_usd"] == 0.0
    assert {m.key for m in s.metrics} <= set(n["metrics"])
    rows = n["groups"][0]["rows"]
    # một mẫu "đạt" khi: hợp đồng → đề nghị rà soát và đúng loại; không phải hợp đồng → không đề nghị
    assert sum(r["pass"] for r in rows) == round(raw["summary"]["nhan_dien_hop_dong"] * raw["summary"]["hop_dong"]) \
        + sum(1 for r in raw["chi_tiet"] if r["nhan"] != "hop_dong" and not r["de_nghi"]) - len(raw["sai_loai"])


def test_review_suite_has_khac_param():
    from services.evalhub.suites import SUITES_BY_ID

    s = SUITES_BY_ID["review"]
    argv = s.build_argv({"model": "gpt-4o-mini", "khac": True, "only": "khac"}, "/tmp/o.json")
    assert "--khac" in argv and argv[argv.index("--only") + 1] == "khac"
    assert "ten_loai_khop_rate" in {m.key for m in s.metrics}
