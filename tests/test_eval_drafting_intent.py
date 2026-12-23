"""Phần chấm của evaluation/eval_drafting_intent.py: lược đồ câu thử, chỉ số, cổng, và việc không lộ holdout."""
import glob
import json
import os
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evaluation"))
import eval_drafting_intent as E  # noqa: E402

from services.contract_review import contract_types as T  # noqa: E402
from services.evalhub.suites import SUITES_BY_ID, coerce_params, suite_for_file  # noqa: E402


@pytest.fixture(scope="module")
def dev():
    return E.load(E.DEV)


def _x(i, cau, nhanh, tap="dev", **kw):
    return {"id": i, "nguon": "ai", "tap": tap, "cau": cau, "nhanh": nhanh, **kw}


def _oracle(xs):
    """Bộ nhận diện trả đúng nhãn, tra theo đầu vào."""
    bang = {json.dumps(E.dau_vao(x), sort_keys=True): x for x in xs}
    return lambda d: {k: v for k, v in bang[json.dumps(d, sort_keys=True)].items()
                      if k in ("nhanh", "loai", "gom", "vai_tro", "goi_y", "can_xac_nhan")}


# ── bộ câu thử ───────────────────────────────────────────────────────────────
def test_dev_set_valid_and_covers_every_branch(dev):
    assert E.validate(dev, "dev") == []
    assert {x["nhanh"] for x in dev} == set(E.NHANH)
    assert not any(x["nguon"] == "nguoi" for x in dev)              # câu người thật chỉ ở holdout


def test_roles_exist_in_review_scopes(dev):
    for x in dev:
        t = T.get(x.get("loai")) if x.get("vai_tro") else None
        if t:
            assert x["vai_tro"] in {r.ma for r in t.vai_tro}, x["id"]


def test_dispute_stories_never_expect_a_card(dev):
    """Kể chuyện tranh chấp: ít nhất 8 câu, nhiều loại, có và không có thẻ đang mở."""
    ke = [x for x in dev if x["nhanh"] == "hoi_dap" and x["nguon"] != "dac_ta"
          and any(w in x["cau"] for w in ("không trả", "chối", "chặn số", "đuổi", "đòi lại", "bỏ đi mất", "không chịu",
                                         "bán cho người khác", "không chuyển tiền", "không nhận lại"))]
    assert len(ke) >= 8 and {"vay", "thue_nha", "dat_coc", "mua_ban"} <= {x["loai"] for x in ke}
    assert any(x.get("the_dang_mo") for x in ke) and any(not x.get("the_dang_mo") for x in ke)


@pytest.mark.parametrize("sua", [
    {"nhanh": "la"}, {"loai": None}, {"loai": "nha_dat"}, {"gom": ["vay"]}, {"nguon": "toi"}, {"tap": "holdout"},
    {"id": ""}, {"cau": " "}, {"la": 1}, {"can_xac_nhan": True}, {"the_dang_mo": "xe"}, {"nhanh": "cap_nhat", "loai": None}])
def test_validator_rejects(sua):
    x = {**_x("a", "soạn hợp đồng vay", "ro", loai="vay"), **sua}
    assert E.validate([x], "dev")


def test_same_sentence_allowed_only_in_another_context():
    a, b = _x("a", "thôi khỏi", "khong"), _x("b", "Thôi khỏi", "khong")
    assert E.validate([a, b], "dev")
    assert not E.validate([a, _x("b", "thôi khỏi", "huy", the_dang_mo="vay")], "dev")


def test_holdout_accepts_duplicates_but_not_duplicate_ids():
    a, b = _x("a", "viết giấy vay tiền", "lam_ro", "holdout"), _x("b", "Viết giấy vay tiền ", "lam_ro", "holdout")
    assert E.validate([a, b], "holdout") == []
    assert E.validate([a, dict(b, id="a")], "holdout")
    assert E.validate([dict(a, tap="dev"), dict(b, tap="dev")], "dev")


def test_duplicate_counts():
    a = _x("a", "x", "lam_ro", "holdout")
    xs = [a, dict(a, id="b"), dict(a, id="c"), dict(a, id="d", the_dang_mo="vay"), _x("e", "y", "khong", "holdout"),
          _x("f", "y", "ro", "holdout", loai="vay")]
    assert E.dem_trung(xs) == {"cau_trung": 3, "trung_khac_nhan": 1}     # khác ngữ cảnh thì không phải trùng


# ── chấm ─────────────────────────────────────────────────────────────────────
def test_oracle_passes_every_gate(dev):
    dev = dev + E.load(E.DEV_MOI)                     # nhãn "không nói rõ vai trò" chỉ có ở bộ này
    r = E.cham(dev, _oracle(dev), "dev")
    assert r["chi_so"]["dung_het"] == {"dat": len(dev), "tong": len(dev)}
    assert all(c["dat"] is True for c in r["cong"]) and all(d["dat"] for d in r["chi_tiet"])


def test_detector_never_sees_the_labels(dev):
    thay = []
    E.cham(dev, lambda d: thay.append(set(d)) or {"nhanh": "khong"}, "dev")
    assert set().union(*thay) == {"cau", "the_dang_mo", "chat_co_hop_dong"}


def test_metrics_count_each_kind_of_error():
    xs = [_x("1", "a", "lam_ro", gom=["vay", "xac_nhan_no"]), _x("2", "b", "ro", loai="vay", vai_tro="ben_vay", goi_y={"so_tien": 5}),
          _x("3", "c", "khong", the_dang_mo="vay"), _x("4", "d", "hoi_dap", loai="vay", the_dang_mo="vay"),
          _x("5", "e", "ngoai_pham_vi", loai="nha_dat"), _x("6", "f", "tu_choi", the_dang_mo="vay"),
          _x("7", "g", "cap_nhat", the_dang_mo="vay", goi_y={"lai_suat": 1}, can_xac_nhan=True), _x("8", "h", "khong")]
    ra = [{"nhanh": "ro", "loai": "vay"}, {"nhanh": "ro", "loai": "vay", "vai_tro": "ben_cho_vay", "goi_y": {"so_tien": "5.0"}},
          {"nhanh": "cap_nhat", "goi_y": {"so_tien": 1}}, {"nhanh": "cap_nhat", "goi_y": {"so_tien": 1}, "can_xac_nhan": True},
          {"nhanh": "ro", "loai": "mua_ban"}, {"nhanh": "tu_choi", "goi_y": {"lai_suat": 20}},
          {"nhanh": "cap_nhat", "goi_y": {"lai_suat": 1}}, {"nhanh": "khong", "goi_llm": 1}]
    s = E.score(list(zip(xs, ra)))
    assert s["the_dien_nham"] == {"dat": 1, "tong": 1} and s["ro_dung_loai"] == {"dat": 1, "tong": 1}
    assert s["vai_tro_dung"] == {"dat": 0, "tong": 1} and s["goi_y_dung"] == {"dat": 1, "tong": 1}   # "5.0" = 5
    assert s["keo_nham"] == {"dat": 2, "tong": 3} and s["ngoai_pham_vi_dung_the"]["dat"] == 1
    assert s["doi_o_nham"] == {"dat": 1, "tong": 3} and s["hoi_doi_o_thua"]["dat"] == 1             # hỏi trước thì ô chưa đổi
    assert s["doi_khong_hoi"] == {"dat": 1, "tong": 1} and s["dung.cap_nhat"]["dat"] == 0
    assert s["dung.tu_choi"]["dat"] == 0                              # từ chối mà vẫn trả giá trị là sai
    assert s["goi_llm_chat"]["dat"] == 1
    assert s["the_dien_sai_loai"]["dat"] == 0 and s["the_dien_chua_hoi"]["dat"] == 1


def test_wrong_type_is_separate_from_asking_again():
    xs = [_x("1", "a", "lam_ro", gom=["vay"]), _x("2", "b", "lam_ro"), _x("3", "c", "ro", loai="vay"), _x("4", "d", "ro", loai="vay"), _x("5", "e", "ro", loai="vay")]
    ra = [{"nhanh": "ro", "loai": "dat_coc"}, {"nhanh": "ro", "loai": "vay"}, {"nhanh": "ro", "loai": "dat_coc"}, {"nhanh": "lam_ro"}, {"nhanh": "khong"}]
    s = E.score(list(zip(xs, ra)))
    assert (s["the_dien_sai_loai"]["dat"], s["the_dien_chua_hoi"]["dat"]) == (2, 0)      # nhãn không có gom: loại nào cũng là sai
    assert (s["ro_sai_loai"]["dat"], s["ro_hoi_lai"]["dat"], s["ro_nhanh_khac"]["dat"]) == (1, 1, 1)


def test_two_tier_gates_are_not_binding_on_tier_1():
    s = {k: {"dat": 5, "tong": 10} for k, *_ in E.CONG}
    khac = {x["chi_so"] for x in E.cong(s, "holdout", "ca_hai") if x["bat_buoc"]} - {x["chi_so"] for x in E.cong(s, "holdout", "tang1") if x["bat_buoc"]}
    assert khac == {"bo_sot", "goi_llm_chat"}


def test_lam_ro_needs_every_expected_choice():
    x = _x("1", "a", "lam_ro", gom=["vay", "xac_nhan_no"])
    assert not E.dung(x, {"nhanh": "lam_ro", "gom": ["vay"]})
    assert E.dung(x, {"nhanh": "lam_ro", "gom": ["vay", "xac_nhan_no", "dat_coc"]})


def test_gates_thresholds_scope_and_nothing_to_measure():
    s = {k: {"dat": 0, "tong": 0} for k, *_ in E.CONG}
    assert all(c["dat"] is None for c in E.cong(s, "holdout"))
    s.update(the_dien_nham={"dat": 1, "tong": 50}, bo_sot={"dat": 1, "tong": 10}, keo_nham={"dat": 1, "tong": 49},
             doi_o_nham={"dat": 1, "tong": 500}, goi_llm_chat={"dat": 6, "tong": 100}, tu_choi_dung_the={"dat": 1, "tong": 90})
    c = {x["chi_so"]: x for x in E.cong(s, "holdout")}
    assert c["the_dien_nham"]["dat"] and c["bo_sot"]["dat"]
    assert not c["keo_nham"]["dat"] and not c["doi_o_nham"]["dat"] and not c["goi_llm_chat"]["dat"] and not c["tu_choi_dung_the"]["dat"]
    assert all(x["bat_buoc"] for x in c.values())
    assert [x["chi_so"] for x in E.cong(s, "dev") if x["bat_buoc"]] == ["doi_o_nham"]


# ── holdout: chỉ số tổng hợp ─────────────────────────────────────────────────
BI_MAT = "câu bí mật của người viết"


def _ghi(tmp_path, xs):
    p = tmp_path / "h.yaml"
    p.write_text(xs if isinstance(xs, str) else json.dumps(xs, ensure_ascii=False), encoding="utf-8")
    return str(p)


def _chay(tmp_path, monkeypatch, xs, fn):
    monkeypatch.setitem(E.DETECTORS, "hien_tai", ("giả", fn))
    out = tmp_path / "o.json"
    return out, lambda: E.main(["--tap", "holdout", "--holdout", _ghi(tmp_path, xs), "--out", str(out)])


def test_holdout_output_has_no_sentence_or_id(tmp_path, monkeypatch, capsys):
    xs = [_x("mã-riêng-1", BI_MAT, "ro", "holdout", loai="vay"), _x("mã-riêng-2", BI_MAT + " 2", "khong", "holdout"),
          _x("mã-riêng-3", BI_MAT, "ro", "holdout", loai="vay")]
    out, chay = _chay(tmp_path, monkeypatch, xs, lambda d: {"nhanh": "khong"})
    assert chay() == 0
    ghi, man = out.read_text(encoding="utf-8"), capsys.readouterr()
    for s in (BI_MAT, "mã-riêng"):
        assert s not in ghi and s not in man.out + man.err
    assert "chi_tiet" not in json.loads(ghi)
    assert json.loads(ghi)["cau_trung"] == 1 and "1 câu trùng" in man.out
    n = SUITES_BY_ID["drafting_intent"].normalize(json.loads(ghi))
    assert n["groups"] == [] and n["variant"] == "hien_tai · holdout"


@pytest.mark.parametrize("xs", [[_x("a", BI_MAT, BI_MAT, "holdout", loai=BI_MAT)], f'- {{cau: "{BI_MAT}, nhanh: [}}\n'])
def test_holdout_file_errors_do_not_quote_content(tmp_path, monkeypatch, capsys, xs):
    _, chay = _chay(tmp_path, monkeypatch, xs, lambda d: {"nhanh": "khong"})
    try:
        ma = chay()
    except SystemExit as e:
        ma = str(e)
    man = capsys.readouterr()
    assert ma and BI_MAT not in str(ma) + man.out + man.err


def test_holdout_detector_error_does_not_quote_sentence(tmp_path, monkeypatch):
    def hong(d):
        raise ValueError(d["cau"])
    _, chay = _chay(tmp_path, monkeypatch, [_x("a", BI_MAT, "khong", "holdout")], hong)
    with pytest.raises(SystemExit) as e:
        chay()
    assert BI_MAT not in str(e.value) and e.value.__cause__ is None and e.value.__suppress_context__


# ── tab "Đánh giá & test" ────────────────────────────────────────────────────
def test_suite_argv_and_committed_baseline():
    s = SUITES_BY_ID["drafting_intent"]
    assert s.build_argv(coerce_params(s, {}), "/tmp/o.json")[1:] == [
        "evaluation/eval_drafting_intent.py", "--detector", "hien_tai", "--tap", "dev", "--out", "/tmp/o.json"]
    assert set(s.params[0].options) == set(E.DETECTORS)
    files = sorted(glob.glob(os.path.join(E.HERE, "results", "drafting_intent_hien_tai_dev_*.json")))
    assert files, "chưa có số mốc của bản hiện tại"
    assert suite_for_file(os.path.basename(files[-1])).id == "drafting_intent"
    with open(files[-1], encoding="utf-8") as fh:
        raw = json.load(fh)
    n = s.normalize(raw)
    assert n["metrics"]["so_cau"] == len(raw["chi_tiet"]) == len(n["groups"][0]["rows"])
    assert n["metrics"]["ro_dung_loai"] == 0 and n["metrics"]["cost.total_usd"] == 0.0


def test_two_tier_run_stops_when_key_is_refused(monkeypatch):
    import httpx
    from openai import AuthenticationError

    def tu_choi(**k):
        raise AuthenticationError("401", response=httpx.Response(401, request=httpx.Request("POST", "http://x")), body=None)
    c = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=tu_choi)))
    monkeypatch.setitem(E._LLM, "do", E.DoLLM(c, 0.1))
    with pytest.raises(SystemExit) as e:
        E.ca_hai({"cau": "soạn hợp đồng nấu cỗ cho nhà người quen", "nhanh": "ro"})
    assert "401" in str(e.value) and "nấu cỗ" not in str(e.value)


def test_no_holdout_result_carries_details():
    for f in glob.glob(os.path.join(E.HERE, "results", "drafting_intent_*_holdout_*.json")):
        with open(f, encoding="utf-8") as fh:
            assert "chi_tiet" not in json.load(fh), os.path.basename(f)
