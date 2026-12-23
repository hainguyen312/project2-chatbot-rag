"""Bước 6: tầng danh mục thiếu/yếu (services/contract_review/checklist.py, cờ DOC_REVIEW_CHECKLIST)."""
import json
import os
import sys
from pathlib import Path

import pytest

from services import doc_review as dr
from services.contract_review import checklist as C
from services.contract_review import v2
from tests.conftest import ScriptedChatClient, assistant

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evaluation"))
import review_matching as M  # noqa: E402

j = lambda o: assistant(json.dumps(o, ensure_ascii=False))  # noqa: E731

TEXT = (
    "HỢP ĐỒNG THUÊ NHÀ\n"
    "Bên cho thuê (Bên A): [CA_NHAN_1]. Bên thuê (Bên B): [CA_NHAN_2].\n"
    "Điều 1. Nhà cho thuê\n"
    "Bên A cho Bên B thuê nhà số 22 đường Mẫu để ở, kèm trang thiết bị theo phụ lục kèm theo.\n"
    "Điều 2. Thời hạn thuê\n"
    "Thời hạn thuê là 12 tháng, từ ngày 01/02/2026 đến hết ngày 31/01/2027.\n"
    "Điều 3. Giá thuê và thanh toán\n"
    "Giá thuê 5.000.000 đồng/tháng, Bên B chuyển khoản trước ngày 05 hằng tháng.\n"
    "Điều 4. Tiền đặt cọc\n"
    "Bên B đặt cọc 10.000.000 đồng. Tiền cọc được hoàn lại khi hết hạn hợp đồng sau khi trừ các khoản Bên B còn nợ.\n"
    "Điều 5. Chấm dứt hợp đồng\n"
    "Mỗi bên muốn chấm dứt hợp đồng trước thời hạn phải báo trước cho bên kia ít nhất 30 ngày.\n"
    "Điều 6. Cam kết\n"
    "Bên A cam kết nhà không có tranh chấp, không bị kê biên.\n"
)
COC = "Tiền cọc được hoàn lại khi hết hạn hợp đồng sau khi trừ các khoản Bên B còn nợ."


def _vb(text=TEXT):
    return C.VanBan.of(text)


def _uv(text=TEXT, loai="thue_nha"):
    return C.ung_vien_thieu(_vb(text), loai)


def _yeu(**kw):
    e = {"id": "CL_TIEN_COC", "trich": COC, "dieu_khoan": "Điều 4", "yeu_to_thieu": ["thời hạn trả lại cọc"],
         "ly_do": "Không có hạn trả cọc.", "goi_y": "Ghi rõ trả cọc trong 07 ngày."}
    e.update(kw)
    return e


def _verify(data, vai_tro="ben_thue", text=TEXT, loai="thue_nha", **kw):
    vb = _vb(text)
    uv = C.ung_vien_thieu(vb, loai)
    return C.verify(data, vb, loai, vai_tro, uv, **kw)


# ── dữ liệu ──────────────────────────────────────────────────────────────────
def test_checklists_load_and_ids_unique():
    items = C.load()
    assert len(items) == len(set(items)) and items
    for m in items.values():
        assert m.can_cu and m.yeu_to


def test_checklists_match_eval_danh_muc():
    """Danh mục chạy thật trùng danh mục gắn nhãn eval (bước 6a) ở mọi trường ảnh hưởng tới nhãn."""
    dm = M.danh_muc()
    items = C.all_items()
    assert set(dm) == set(items)
    for iid, d in dm.items():
        m = items[iid]
        assert (m.ten, list(m.ap_dung), list(m.bao_thieu), m.muc_do_thieu, m.muc_do_yeu, list(m.can_cu)) == \
            (d["ten"], d["ap_dung"], d["bao_thieu"], d["muc_do_thieu"], d["muc_do_yeu"], d["can_cu"]), iid
        assert [(y.ten, y.muc) for y in m.yeu_to] == [(y["ten"], dict(y.get("muc") or {})) for y in d["yeu_to"]], iid


def test_checklists_cite_only_articles_read_from_kho():
    kho = json.loads((ROOT / "tests" / "data" / "phapdien_checklist_articles.json").read_text(encoding="utf-8"))["dieu"]
    for m in C.all_items().values():
        for mapc in m.can_cu:
            assert mapc in kho, (m.id, mapc)


def test_regex_examples():
    n = 0
    for m in C.all_items().values():
        for y in m.yeu_to:
            if y.regex is None:
                continue
            for s in y.vi_du["khop"]:
                assert y.co(C.chuan(s)), (m.id, y.ten, s)
                n += 1
            for s in y.vi_du["khong_khop"]:
                assert not y.co(C.chuan(s)), (m.id, y.ten, s)
                n += 1
    assert n >= 60


def test_regex_patterns_written_in_new_tone_style():
    import yaml
    for p in C.DIR.glob("*.yaml"):
        for d in yaml.safe_load(p.read_text(encoding="utf-8")):
            pats = [d["tieu_de"], d["co_mat"]] + [y["regex"] for y in d["yeu_to"] if y["regex"]]
            for pat in pats:
                assert C.chuan(pat).replace(" ", "") == pat.lower().replace(" ", "") or \
                    not any(o in pat for o in C._TONE_OLD), (d["id"], pat)


def test_chuan_folds_tone_and_whitespace():
    assert C.chuan("Hòa  giải\nTHỎA thuận, hủy") == "hoà giải thoả thuận, huỷ"


def test_regex_across_line_break():
    m = C.all_items()["CL_CHAM_DUT"]
    y = m.yeu_to_ten("thời hạn báo trước")
    assert y.co(C.chuan("phải báo\ntrước cho bên kia ít nhất 30 ngày"))


def test_load_rejects_bad_files(tmp_path):
    bad = tmp_path / "x.yaml"
    bad.write_text("- id: X\n  ten: x\n", encoding="utf-8")
    with pytest.raises(ValueError, match="thiếu trường"):
        C.load(tmp_path)
    good = (C.DIR / "vay.yaml").read_text(encoding="utf-8")
    bad.write_text(good.replace("regex: 'trước hạn'", "regex: '(trước hạn'"), encoding="utf-8")
    with pytest.raises(ValueError, match="regex lỗi"):
        C.load(tmp_path)
    bad.write_text(good.replace("      vi_du:\n        khop: [\"Bên B được trả nợ trước hạn", "      x:\n        khop: [\"Bên B được trả nợ trước hạn"),
                   encoding="utf-8")
    with pytest.raises(ValueError, match="vi_du"):
        C.load(tmp_path)


# ── ứng viên thiếu bằng code ─────────────────────────────────────────────────
def test_candidates_only_items_without_content():
    assert [m.id for m in _uv()] == ["CL_TRANH_CHAP"]          # "không có tranh chấp" ở Điều 6 không phải điều khoản


def test_candidate_dropped_when_article_title_matches():
    t = TEXT + "Điều 7. Giải quyết bất đồng\nHai bên tự thoả thuận.\n"
    assert _uv(t) == []


def test_candidates_respect_bao_thieu():
    assert "CL_TRANH_CHAP" not in [m.id for m in _uv(loai="lao_dong")]   # lao_dong không báo thiếu tranh chấp
    assert _uv("Điều 1. Nội dung\nBên B đặt cọc.\n", "thue_nha")[0].id != "CL_TIEN_COC"   # tiền cọc chỉ báo "yếu"


def test_eval_cases_candidates_equal_labels():
    for c in M.load_cases():
        if c.get("hop_dong_tu"):
            continue
        nhan = {e["checklist_item_id"] for e in c.get("phat_hien_mong_doi") or []
                if e.get("tang") == "danh_muc" and e.get("danh_gia") == "thieu"}
        assert {m.id for m in _uv(c["text"], c["loai_hop_dong"])} == nhan, c["id"]


# ── verifier: thiếu ──────────────────────────────────────────────────────────
def test_thieu_confirmed():
    ph, dem = _verify({"kiem_thieu": [{"id": "CL_TRANH_CHAP", "co_noi_dung": False, "goi_y_chen_sau": "Điều 6",
                                       "goi_y": "Thêm điều khoản giải quyết tranh chấp."}]})
    assert [(f["checklist_item_id"], f["danh_gia"], f["goi_y_chen_sau"], f["xem_lai"]) for f in ph] == \
        [("CL_TRANH_CHAP", "thieu", "Điều 6", None)]
    assert dem["thieu_xac_nhan"] == 1 and ph[0]["muc_do"] == "thap" and ph[0]["can_cu"]


def test_thieu_dropped_when_llm_quotes_real_content():
    ph, dem = _verify({"kiem_thieu": [{"id": "CL_TRANH_CHAP", "co_noi_dung": True,
                                       "trich": "Mỗi bên muốn chấm dứt hợp đồng trước thời hạn", "dieu_khoan": "Điều 5"}]})
    assert ph == [] and dem["llm_thay_noi_dung"] == 1


def test_thieu_kept_for_review_when_llm_claims_content_without_proof():
    ph, dem = _verify({"kiem_thieu": [{"id": "CL_TRANH_CHAP", "co_noi_dung": True, "trich": "Toà án giải quyết"}]})
    assert ph[0]["danh_gia"] == "thieu" and ph[0]["xem_lai"] and dem["thieu_llm_khong_chung_minh"] == 1


def test_thieu_kept_for_review_when_llm_skips_candidate():
    ph, dem = _verify({})
    assert ph[0]["xem_lai"] and dem["thieu_llm_bo_qua"] == 1


def test_thieu_outside_candidates_ignored_and_bad_insert_point_dropped():
    ph, dem = _verify({"kiem_thieu": [{"id": "CL_THANH_TOAN", "co_noi_dung": False},
                                      {"id": "CL_TRANH_CHAP", "co_noi_dung": False, "goi_y_chen_sau": "Điều 99"}]})
    assert [f["checklist_item_id"] for f in ph] == ["CL_TRANH_CHAP"] and ph[0]["goi_y_chen_sau"] is None
    assert dem["thieu_ngoai_ung_vien"] == 1


# ── verifier: chưa đủ ────────────────────────────────────────────────────────
def test_yeu_kept_when_code_confirms_missing_element():
    ph, dem = _verify({"chua_du": [_yeu()]})
    f = [x for x in ph if x["danh_gia"] == "yeu"][0]
    assert f["yeu_to_thieu"] == ["thời hạn trả lại cọc"] and f["dieu_khoan"] == "Điều 4"
    assert TEXT[f["start"]:f["end"]] == COC and f["trich_dan"] == COC and f["xem_lai"] is None
    assert dem["chua_du_giu"] == 1


def test_yeu_depends_on_user_role():
    # bên cho thuê: "thời hạn trả lại cọc" không bắt buộc; yếu tố bắt buộc của họ (số tiền, khấu trừ) đều đã có
    _, dem = _verify({"chua_du": [_yeu()]}, vai_tro="ben_cho_thue")
    assert dem["da_du_yeu_to"] == 1 and dem["chua_du_giu"] == 0


@pytest.mark.parametrize("entry,reason", [
    ({"id": "CL_KHOAN_VAY"}, "ma_la"),
    ({"trich": "Bên A cho Bên B thuê căn hộ cao cấp"}, "trich_khong_co"),
    ({"trich": "Tiền cọc … còn nợ."}, "trich_khong_co"),
    ({"trich": "Bên B đặt cọc 10.000.000 đồng."}, "qua_ngan"),
    ({"trich": "đến hết ngày 31/01/2027.\nĐiều 3. Giá thuê và thanh toán\nGiá thuê 5.000.000 đồng/tháng, Bên B chuyển khoản",
      "dieu_khoan": "Điều 2"}, "vat_dieu"),
    ({"trich": "x" * 1200}, "qua_dai"),
    ({"yeu_to_thieu": []}, "khong_neu_yeu_to"),
    ({"yeu_to_thieu": ["số tiền cọc"]}, "yeu_to_da_co"),
    ({"yeu_to_thieu": ["trường hợp bị khấu trừ"]}, "neu_yeu_to_khong_bat_buoc"),
])
def test_yeu_rejections(entry, reason):
    ph, dem = _verify({"chua_du": [_yeu(**entry)]})
    assert dem[reason] == 1 and not [f for f in ph if f["danh_gia"] == "yeu"], dict(dem)


def test_yeu_rejected_when_all_required_elements_present():
    t = TEXT.replace("được hoàn lại khi hết hạn hợp đồng", "được hoàn lại trong 07 ngày sau khi hết hạn hợp đồng")
    _, dem = _verify({"chua_du": [_yeu(trich=COC.replace("khi hết hạn", "trong 07 ngày sau khi hết hạn"))]}, text=t)
    assert dem["da_du_yeu_to"] == 1


def test_yeu_duplicate_and_non_required_item():
    _, dem = _verify({"chua_du": [_yeu(), _yeu()]})
    assert dem["trung"] == 1
    vb = _vb()
    _, dem = C.verify({"chua_du": [_yeu()]}, vb, "thue_nha", "ben_thue", [], muc_b=[])
    assert dem["ma_la"] == 1          # mục không được hỏi ở phần B thì không nhận


def test_yeu_partially_wrong_elements_flagged():
    ph, dem = _verify({"chua_du": [_yeu(yeu_to_thieu=["thời hạn trả lại cọc", "số tiền cọc"])]})
    f = [x for x in ph if x["danh_gia"] == "yeu"][0]
    assert f["yeu_to_thieu"] == ["thời hạn trả lại cọc"] and f["xem_lai"] and dem["neu_sai_mot_phan"] == 1


def test_yeu_repeated_quote_flagged():
    t = TEXT + "Điều 7. Điều khoản khác\n" + COC + "\n"
    ph, dem = _verify({"chua_du": [_yeu(dieu_khoan="")]}, text=t)
    assert dem["trich_lap"] == 1 and [f for f in ph if f["danh_gia"] == "yeu"][0]["xem_lai"]


def test_yeu_unconfirmed_handwriting_not_rejected_as_complete():
    t = TEXT.replace("được hoàn lại khi hết hạn hợp đồng", "được hoàn lại trong 07 ngày sau khi hết hạn hợp đồng")
    trich = COC.replace("khi hết hạn", "trong 07 ngày sau khi hết hạn")
    s = t.index(trich)
    ph, dem = _verify({"chua_du": [_yeu(trich=trich)]}, text=t, vung_chua_xac_nhan=[(s, s + 10)])
    f = [x for x in ph if x["danh_gia"] == "yeu"][0]
    assert f["xem_lai"] == C.XEM_LAI["viet_tay"] and dem["viet_tay"] == 1 and dem["da_du_yeu_to"] == 0


def test_yeu_appendix_reference_flagged():
    t = ("Điều 1. Công việc\nBên A sơn lại toàn bộ nhà của Bên B theo bảng khối lượng kèm theo hợp đồng này.\n"
         "Điều 2. Giá\nGiá 20.000.000 đồng, trả khi xong.\nĐiều 3. Tranh chấp\nToà án giải quyết.\n")
    ph, dem = _verify({"chua_du": [{"id": "CL_PHAM_VI_DV", "trich": "Bên A sơn lại toàn bộ nhà của Bên B theo bảng khối "
                                    "lượng kèm theo hợp đồng này.", "dieu_khoan": "Điều 1",
                                    "yeu_to_thieu": ["tiêu chuẩn kết quả hoặc nghiệm thu", "thời hạn hoàn thành"]}]},
                      vai_tro="ben_su_dung_dich_vu", text=t, loai="dich_vu")
    f = [x for x in ph if x["danh_gia"] == "yeu"][0]
    assert C.XEM_LAI["phu_luc"] in f["xem_lai"] and set(f["yeu_to_thieu"]) == \
        {"tiêu chuẩn kết quả hoặc nghiệm thu", "thời hạn hoàn thành"}


def test_verify_ignores_garbage():
    ph, dem = _verify({"kiem_thieu": "x", "chua_du": [1, None]})
    assert dem["sai_dang"] == 2 and [f["danh_gia"] for f in ph] == ["thieu"]


# ── prompt ───────────────────────────────────────────────────────────────────
def test_prompt_contract_once_and_placeholders_in_contract_harmless():
    t = TEXT + "Điều 7. Khác\n{ung_vien} {muc_yeu} {dieu} {tag}\n"
    vb = _vb(t)
    system, user, muc_b = C.build_prompt(vb, "thue_nha", "ben_thue", "hd_x", C.ung_vien_thieu(vb, "thue_nha"))
    assert t[:200] not in system and user.count("Điều 4. Tiền đặt cọc") == 1
    assert "{ung_vien}" in user and "{ung_vien}" not in system and "<hd_x>" in user
    assert "CL_TRANH_CHAP" in system and "Điều 1, Điều 2" in system
    assert "thời hạn trả lại cọc" in system and "trường hợp bị khấu trừ" not in system   # theo vai trò bên thuê
    assert "[CA_NHAN_1]" not in system and [m.id for m in muc_b][:1] == ["CL_THANH_TOAN"]


def test_prompt_lists_only_required_elements_for_role():
    vb = _vb()
    s1, _, _ = C.build_prompt(vb, "thue_nha", "ben_cho_thue", "t", [])
    assert "trường hợp bị khấu trừ" in s1 and "thời hạn trả lại cọc" not in s1


# ── chạy cả tầng, gộp kết quả ───────────────────────────────────────────────
def test_run_and_merge_replace_free_thieu_sot(monkeypatch):
    c = ScriptedChatClient([j({"kiem_thieu": [{"id": "CL_TRANH_CHAP", "co_noi_dung": False}], "chua_du": [_yeu()]})])
    meta = {"loai_hop_dong": {"ma": "thue_nha"}, "ben_nguoi_dung": "ben_thue"}
    tang = C.run(c, TEXT, meta)
    assert tang["trang_thai"] == "ok" and tang["thong_ke"]["ung_vien_thieu"] == 1
    assert {d["id"]: d["ket_qua"] for d in tang["da_kiem_tra"]}["CL_TIEN_COC"] == "yeu"
    out = C.merge({"thieu_sot": ["chữ tự do của LLM"], "warnings": []}, tang)
    assert len(out["thieu_sot"]) == 2 and "chữ tự do" not in " ".join(out["thieu_sot"])
    assert TEXT not in json.dumps(tang["thong_ke"], ensure_ascii=False)


def test_run_error_keeps_free_thieu_sot():
    c = ScriptedChatClient([assistant("không phải json")])
    tang = C.run(c, TEXT, {"loai_hop_dong": {"ma": "thue_nha"}, "ben_nguoi_dung": "ben_thue"})
    assert tang["trang_thai"] == "loi"
    out = C.merge({"thieu_sot": ["chữ tự do"], "warnings": []}, tang)
    assert out["thieu_sot"] == ["chữ tự do"] and out["warnings"]


def _v2_run(monkeypatch, flag: bool, responses):
    from services.contract_review import drafts
    monkeypatch.setattr(dr, "WEB_MODE", "off")
    for k in ("DOC_REVIEW_V2", "DOC_REVIEW_PII_MASK"):
        monkeypatch.setenv(k, "1")
    for k in ("DOC_REVIEW_RULES", "DOC_REVIEW_PARTY_RISK", "DOC_REVIEW_SCOPED_SEARCH", "DOC_REVIEW_EFFECTIVE_DATE"):
        monkeypatch.delenv(k, raising=False)
    if flag:
        monkeypatch.setenv("DOC_REVIEW_CHECKLIST", "1")
    else:
        monkeypatch.delenv("DOC_REVIEW_CHECKLIST", raising=False)
    case = ROOT / "evaluation" / "review_cases" / "thue_nha_01_ben_thue"
    text = (case / "hop_dong.txt").read_text(encoding="utf-8")
    store = drafts.MemoryDrafts()
    p = v2.prepare(ScriptedChatClient([]), text, store=store, owner="u", source={"type": "text"})
    ben = next(b["nhan"] for b in p["cac_ben"] if b["ma"] == "ben_thue")
    analysis = j({"loai_van_ban": "Hợp đồng thuê nhà", "tieu_de": "HĐ thuê", "cac_ben": [], "tom_tat": "Thuê nhà.",
                  "y_chinh": [], "thieu_sot": ["Thiếu điều khoản bảo hiểm"], "rui_ro": []})
    c = ScriptedChatClient(responses + [analysis])
    evs = list(v2.analyze_events(dr.review_events, c, lambda q: [], store=store, owner="u",
                                 draft_id=p["draft_id"], party=ben))
    return evs[-1], c


def test_v2_flag_off_untouched(monkeypatch):
    res, c = _v2_run(monkeypatch, False, [])
    assert res["type"] == "result" and "danh_muc" not in res and res["thieu_sot"] == ["Thiếu điều khoản bảo hiểm"]
    assert len(c.requests) == 1


def test_v2_flag_on_checklist_layer(monkeypatch):
    dm = j({"kiem_thieu": [{"id": "CL_TRANH_CHAP", "co_noi_dung": False}],
            "chua_du": [{"id": "CL_TIEN_COC", "trich": "Khi hết hạn hợp đồng, Bên A hoàn trả tiền đặt cọc cho Bên B",
                         "dieu_khoan": "Điều 3", "yeu_to_thieu": ["thời hạn trả lại cọc"]}]})
    res, c = _v2_run(monkeypatch, True, [dm])
    assert res["type"] == "result" and res["danh_muc"]["trang_thai"] == "ok"
    assert [(f["checklist_item_id"], f["danh_gia"]) for f in res["danh_muc"]["phat_hien"]] == \
        [("CL_TRANH_CHAP", "thieu"), ("CL_TIEN_COC", "yeu")]
    sys_dm = c.requests[0]["messages"][0]["content"]
    assert "CL_TRANH_CHAP" in sys_dm and "Phạm Thị" not in c.requests[0]["messages"][1]["content"]
    assert "Thiếu điều khoản bảo hiểm" not in res["thieu_sot"]


# ── chấm eval theo mã mục ────────────────────────────────────────────────────
def test_eval_scores_structured_findings_by_item_id():
    case = next(c for c in M.load_cases() if c["id"].startswith("thue_nha_01"))
    ph = [{"checklist_item_id": "CL_TRANH_CHAP", "danh_gia": "thieu"},
          {"checklist_item_id": "CL_TIEN_COC", "danh_gia": "yeu", "dieu_khoan": "Điều 7"},      # sai Điều
          {"checklist_item_id": "CL_THANH_TOAN", "danh_gia": "thieu"}]
    r = M.score_case(case, {"canh_bao": [], "danh_muc": {"trang_thai": "ok", "phat_hien": ph, "thong_ke": {"x": 1}}})
    by = {m["checklist_item_id"]: m["he_thong"] for m in r["matches"] if m.get("checklist_item_id")}
    assert by == {"CL_TRANH_CHAP": "thieu", "CL_TIEN_COC": None}
    assert r["dm"]["he_thong"] == 3 and r["dm"]["khop"] == 1 and r["dm"]["cach_khop"] == "ma_muc"
    assert r["dm"]["theo_danh_gia"] == {"thieu": {"he_thong": 2, "khop": 1}, "yeu": {"he_thong": 1, "khop": 0}}
    ph[1]["dieu_khoan"] = "Điều 3"
    r = M.score_case(case, {"canh_bao": [], "danh_muc": {"trang_thai": "ok", "phat_hien": ph}})
    assert r["dm"]["khop"] == 1                                   # đúng Điều nhưng không có câu trích
    ph[1]["trich_dan"] = "2. Khi hết hạn hợp đồng, Bên A hoàn trả tiền đặt cọc cho Bên B sau khi trừ chi phí"
    ph[1]["xem_lai"] = "x"
    r = M.score_case(case, {"canh_bao": [], "danh_muc": {"trang_thai": "ok", "phat_hien": ph}})
    assert r["dm"]["khop"] == 2 and r["dm"]["xem_lai"] == 1
    t = M.aggregate([r])["danh_muc"]["tang"]
    assert t["precision_thieu"] == 0.5 and t["precision_yeu"] == 1.0 and t["cach_khop"] == ["ma_muc"]
    assert t["trang_thai"] == {"ok": 1} and t["xem_lai"] == 1
    assert M.aggregate([r])["danh_muc"]["precision"] == 2 / 3


def test_holdout_files_have_labels():
    d = ROOT / "evaluation" / "review_checklist_holdout"
    import yaml
    lab = yaml.safe_load((d / "nhan.yaml").read_text(encoding="utf-8"))
    assert {p.stem for p in d.glob("*.txt")} == set(lab)
    for v in lab.values():
        assert set(v["thieu"]) <= set(C.all_items())
    assert os.path.exists(d / "nhan.yaml")
