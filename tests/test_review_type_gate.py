"""Bước 4e: loại hợp đồng chưa hỗ trợ và xác nhận loại (03-thiet-ke.md mục 11, 12), cờ DOC_REVIEW_TYPE_GATE."""
import json
from datetime import date
from pathlib import Path

import pytest
import yaml

from evaluation import review_matching as M
from services import doc_review as dr
from services.contract_review import contract_types as T
from services.contract_review import drafts, unsupported_stats as U, v2
from tests.conftest import ScriptedChatClient, assistant
from tests.test_review_v2_prepare import SAMPLE, _analysis_llm, _cases, _llm

ROOT = Path(__file__).resolve().parents[1]
GATE = "DOC_REVIEW_TYPE_GATE"
GIA_CONG = next(t for cid, n, t in _cases() if cid == "khac_gia_cong_01")
LLM_KHAC = {"loai": "khac", "ten_loai_goi_y": "Hợp đồng gia công", "trich_loai": "HỢP ĐỒNG GIA CÔNG",
            "cac_ben": [], "ngay_ky_trich": ""}


@pytest.fixture
def gate(monkeypatch):
    monkeypatch.setenv(GATE, "1")
    monkeypatch.setattr(dr, "WEB_MODE", "off")


class Spy:
    def __init__(self):
        self.calls = 0

    def __call__(self, q, *a, **k):
        self.calls += 1
        return []


# ── cấu hình loại ─────────────────────────────────────────────────────────────
def test_supported_types_from_yaml():
    assert {t.loai for t in T.all_types() if t.ho_tro} == set(T.codes())     # 6 loại hiện có đều đã qua cổng
    assert T.ho_tro("vay") and not T.ho_tro("khac") and not T.ho_tro(None) and not T.ho_tro("xyz")


def test_ho_tro_must_be_bool_and_defaults_false(tmp_path, monkeypatch):
    src = (T.SCOPES_DIR / "vay.yaml").read_text(encoding="utf-8")
    (tmp_path / "vay.yaml").write_text(src.replace("ho_tro: true", "ho_tro: \"co\""), encoding="utf-8")
    monkeypatch.setattr(T, "SCOPES_DIR", tmp_path)
    T.all_types.cache_clear()
    try:
        with pytest.raises(ValueError, match="ho_tro"):
            T.all_types()
        (tmp_path / "vay.yaml").write_text("\n".join(l for l in src.splitlines() if not l.startswith("ho_tro:")),
                                           encoding="utf-8")
        T.all_types.cache_clear()
        assert T.codes() == ["vay"] and not T.ho_tro("vay")                 # thiếu dòng → chưa hỗ trợ
    finally:
        T.all_types.cache_clear()


def test_type_gate_reads_eval_per_type():
    """Cổng loại: mỗi loại `ho_tro: true` đạt ngưỡng trên nhóm của chính nó ở file eval mốc (05-eval.md, mục 12)."""
    t = yaml.safe_load((ROOT / "evaluation" / "review_thresholds.yaml").read_text(encoding="utf-8"))["cong_loai"]
    groups = json.loads((ROOT / t["file"]).read_text(encoding="utf-8"))["groups"]
    for loai in (x.loai for x in T.all_types() if x.ho_tro):
        g = groups.get(loai)
        assert g, f"{loai}: chưa có số eval riêng"
        assert g["cases"] >= t["so_case_toi_thieu"] and g["errors"] == 0, loai
        assert g["phat_hien"]["f1"] >= t["phat_hien_f1_toi_thieu"], loai
        if g["trai_luat"]["recall"] is not None:
            assert g["trai_luat"]["recall"] >= t["trai_luat_recall_toi_thieu"], loai
        assert g["ban_sach"]["vi_pham"] <= t["ban_sach_vi_pham_toi_da"], loai


def test_unsupported_message():
    assert T.thong_bao_chua_ho_tro("Hợp đồng gia công") == (
        "Hệ thống chưa hỗ trợ rà soát hợp đồng gia công. Chúng tôi sẽ hỗ trợ loại hợp đồng này trong các bản cập "
        "nhật sắp tới.")
    assert "loại hợp đồng này" in T.thong_bao_chua_ho_tro(None)


# ── prepare ───────────────────────────────────────────────────────────────────
def test_prepare_marks_support_and_confirmation(gate):
    p = v2.prepare(ScriptedChatClient([]), SAMPLE, store=drafts.MemoryDrafts(), owner="u1", source={"type": "text"})
    assert p["loai_hop_dong"]["ma"] == "vay" and p["loai_hop_dong"]["ho_tro"] is True
    assert p["xac_nhan_loai"] is False                                          # tiêu đề khớp từ khoá: tin cậy cao
    assert {c["ma"]: c["ho_tro"] for c in p["cac_loai"]}["khac"] is False
    q = v2.prepare(_llm(LLM_KHAC), GIA_CONG, store=drafts.MemoryDrafts(), owner="u1", source={"type": "text"})
    assert q["loai_hop_dong"]["ma"] == "khac" and q["loai_hop_dong"]["ho_tro"] is False and q["xac_nhan_loai"] is True


def test_prepare_without_flag_unchanged(monkeypatch):
    monkeypatch.delenv(GATE, raising=False)
    p = v2.prepare(ScriptedChatClient([]), SAMPLE, store=drafts.MemoryDrafts(), owner="u1", source={"type": "text"})
    assert "xac_nhan_loai" not in p and "ho_tro" not in p["loai_hop_dong"]
    assert all("ho_tro" not in c for c in p["cac_loai"])


# ── analyze ───────────────────────────────────────────────────────────────────
def _prep_khac():
    store = drafts.MemoryDrafts()
    p = v2.prepare(_llm(LLM_KHAC), GIA_CONG, store=store, owner="u1", source={"type": "text"})
    return store, p


def test_low_confidence_needs_confirmation_without_llm(gate):
    store, p = _prep_khac()
    client, search, stats = ScriptedChatClient([]), Spy(), U.MemoryStats()
    evs = list(v2.analyze_events(dr.review_events, client, search, store=store, owner="u1",
                                 draft_id=p["draft_id"], party="trung_lap", stats=stats))
    assert evs == [{"type": "error", "message": v2.CAN_XAC_NHAN_LOAI}]
    assert client.requests == [] and search.calls == 0 and stats.list() == []


def test_unsupported_type_not_reviewed(gate, capsys):
    store, p = _prep_khac()
    client, search, web, stats, saved = ScriptedChatClient([]), Spy(), Spy(), U.MemoryStats(), []
    evs = list(v2.analyze_events(dr.review_events, client, search, store=store, owner="u1", draft_id=p["draft_id"],
                                 party="trung_lap", contract_type="khac", web_search=web, stats=stats,
                                 on_result=lambda r, t: saved.append(r) or {"history_id": "h"}))
    assert len(evs) == 1
    r = evs[0]
    assert r["type"] == "result" and r["trang_thai"] == "chua_ho_tro" and r["version"] == 2
    assert r["thong_bao"] == T.thong_bao_chua_ho_tro("Hợp đồng gia công")
    assert r["loai_hop_dong"]["ma"] == "khac" and r["loai_hop_dong"]["ho_tro"] is False
    for k in ("canh_bao", "can_xem_lai", "rui_ro", "thieu_sot", "passages", "y_chinh"):
        assert r[k] == [], k
    assert T.CHUA_CO_BO_RIENG not in r["warnings"] and r["pham_vi"] == []     # không nói "đã rà soát theo nguyên tắc chung"
    assert "history_id" not in r and saved == []                               # không có gì để lưu lịch sử
    assert client.requests == [] and search.calls == 0 and web.calls == 0       # không gọi LLM rà soát, không tra cứu
    assert stats.list() == [{"thang": U.thang(), "ten": "hợp đồng gia công", "so_lan": 1}]
    assert "gia công" not in capsys.readouterr().out                            # log không ghi tên loại/nội dung
    sc = M.score_case({"id": "x", "loai_hop_dong": "khac", "ten_loai": "gia công", "phat_hien_mong_doi": []}, r)
    assert sc["trang_thai"] == "chua_ho_tro" and not any(sc["n_he_thong"].values())


def test_user_switches_to_supported_type_is_reviewed(gate):
    store, p = _prep_khac()
    client = _analysis_llm()
    evs = list(v2.analyze_events(dr.review_events, client, lambda q: [], store=store, owner="u1",
                                 draft_id=p["draft_id"], party="trung_lap", contract_type="dich_vu"))
    r = evs[-1]
    assert r["type"] == "result" and "trang_thai" not in r and len(client.requests) == 2
    assert r["loai_hop_dong"]["ma"] == "dich_vu" and r["loai_hop_dong"]["nguon"] == "nguoi_dung"
    assert r["loai_hop_dong"]["ho_tro"] is True


def test_supported_high_confidence_runs_without_confirmation(gate):
    store = drafts.MemoryDrafts()
    p = v2.prepare(ScriptedChatClient([]), SAMPLE, store=store, owner="u1", source={"type": "text"})
    client = _analysis_llm()
    ben_vay = next(b["nhan"] for b in p["cac_ben"] if b["ma"] == "ben_vay")
    r = list(v2.analyze_events(dr.review_events, client, lambda q: [], store=store, owner="u1",
                               draft_id=p["draft_id"], party=ben_vay))[-1]
    assert r["type"] == "result" and "trang_thai" not in r and r["loai_hop_dong"]["ho_tro"] is True


def test_supported_type_with_ho_tro_false_is_gated(gate, monkeypatch):
    monkeypatch.setattr(T, "ho_tro", lambda loai: False)                      # như khi tắt `ho_tro` của một loại
    store = drafts.MemoryDrafts()
    p = v2.prepare(ScriptedChatClient([]), SAMPLE, store=store, owner="u1", source={"type": "text"})
    client = ScriptedChatClient([])
    r = list(v2.analyze_events(dr.review_events, client, lambda q: [], store=store, owner="u1",
                               draft_id=p["draft_id"], party="trung_lap"))[-1]
    assert r["trang_thai"] == "chua_ho_tro" and client.requests == []
    assert "hợp đồng vay" in r["thong_bao"]


def test_stats_failure_does_not_break_user(gate):
    class Boom:
        def record(self, *_):
            raise RuntimeError("db")
    store, p = _prep_khac()
    r = list(v2.analyze_events(dr.review_events, ScriptedChatClient([]), Spy(), store=store, owner="u1",
                               draft_id=p["draft_id"], party="trung_lap", contract_type="khac", stats=Boom()))[-1]
    assert r["trang_thai"] == "chua_ho_tro"


def test_flag_off_khac_still_reviewed_as_before(monkeypatch):
    monkeypatch.delenv(GATE, raising=False)
    monkeypatch.setattr(dr, "WEB_MODE", "off")
    store, p = _prep_khac()
    client = _analysis_llm()
    r = list(v2.analyze_events(dr.review_events, client, lambda q: [], store=store, owner="u1",
                               draft_id=p["draft_id"], party="trung_lap"))[-1]
    assert "trang_thai" not in r and len(client.requests) == 2 and T.CHUA_CO_BO_RIENG in r["warnings"]


# ── thống kê tên loại ─────────────────────────────────────────────────────────
@pytest.mark.parametrize("raw,want", [
    ("Hợp đồng gia công", "hợp đồng gia công"),
    ("HỢP ĐỒNG VẬN CHUYỂN HÀNG HOÁ số 12/2025/HĐVC", "hợp đồng vận chuyển hàng hoá"),
    ("Hợp đồng uỷ quyền giữa [CA_NHAN_1] và [CA_NHAN_2]", "hợp đồng uỷ quyền"),
    ("Hợp đồng hợp tác kinh doanh ngày 01/02/2025", "hợp đồng hợp tác kinh doanh"),
    ("Biên bản bàn giao", U.KHAC), ("", U.KHAC), (None, U.KHAC), ("Hợp đồng", U.KHAC),
    ("Hợp đồng " + "rất dài " * 20, None),
])
def test_chuan_ten(raw, want):
    got = U.chuan_ten(raw)
    if want is None:
        assert len(got) <= U.MAX_LEN and got.startswith("hợp đồng")
    else:
        assert got == want
    assert not any(ch.isdigit() for ch in got) and "[" not in got


def test_memory_stats_count_by_month():
    s = U.MemoryStats()
    s.record("Hợp đồng gia công", today=date(2026, 11, 3))
    s.record("HỢP ĐỒNG GIA CÔNG số 7", today=date(2026, 12, 1))
    s.record("Hợp đồng gia công", today=date(2026, 12, 2))
    s.record("Hợp đồng uỷ quyền", today=date(2026, 12, 2))
    assert s.list() == [{"thang": "2026-11", "ten": "hợp đồng gia công", "so_lan": 1},
                        {"thang": "2026-12", "ten": "hợp đồng gia công", "so_lan": 2},
                        {"thang": "2026-12", "ten": "hợp đồng uỷ quyền", "so_lan": 1}]
    assert [r["thang"] for r in s.list(months=1)] == ["2026-12", "2026-12"]


def test_admin_endpoint_wired_behind_flag_and_admin():
    src = (ROOT / "rag_api.py").read_text(encoding="utf-8")
    i = src.index('@app.get("/admin/review/unsupported-types")')
    body = src[i:src.index("\n\n\n", i)]
    assert "Depends(require_admin)" in body and "review_flags.on(review_flags.TYPE_GATE)" in body
    assert "stats=_review_unsupported_stats()" in src


# ── eval: chấm kết quả chưa hỗ trợ ────────────────────────────────────────────
def test_aggregate_counts_unsupported_runs():
    base = {"matches": [], "n_he_thong": {"trai_luat": 0, "bat_loi": 0, "xem_lai": 0, "thieu": 0},
            "dm": {"he_thong": 0, "khop": 0}, "fp": [], "fp_trai_luat": 0, "bao_nham": [], "bao_nham_trai_luat": 0,
            "sai_ben": 0, "vi_pham_ban_sach": 0, "trai_luat_dung": [], "trich_co_that": 0, "trich_tong": 0,
            "trich_rut_gon": 0, "trich_kiem_chung": 0, "can_cu_tong": 0, "ngoai_can_cu": 0, "cap": False,
            "ban_sach": False, "phan_loai": "khac", "phan_loai_dung": True}
    rows = [{**base, "id": "a", "loai": "khac", "trang_thai": "chua_ho_tro"},
            {**base, "id": "b", "loai": "khac", "trang_thai": "chua_ho_tro"},
            {**base, "id": "c", "loai": "vay", "phan_loai": "vay"}]
    s = M.aggregate(rows)
    assert s["chua_ho_tro"] == {"runs": 2, "rate": 2 / 3, "co_phat_hien": 0, "theo_loai": {"khac": 2}}
    assert "chua_ho_tro" not in M.aggregate([rows[2]])
