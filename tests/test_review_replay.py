"""Ghi / phát lại eval rà soát (evaluation/review_replay.py, 05-eval.md mục 4)."""
import json
import os
import socket
import sys
from types import SimpleNamespace

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "evaluation"))

import eval_review as ER  # noqa: E402
import review_replay as R  # noqa: E402

from tests.conftest import ScriptedChatClient, assistant  # noqa: E402

CASE = "vay_01_lai_vuot_tran"
HIT = {"mapc": "M468", "ten": "Điều 9.1.LQ.468. Lãi suất", "score": 0.9, "source": "phapdien",
       "vbqppl": "(Điều 468 Bộ luật số 91/2015/QH13, có hiệu lực thi hành kể từ ngày 01/01/2017)",
       "noidung": "1. Lãi suất vay do các bên thoả thuận. Trường hợp các bên có thoả thuận về lãi suất thì "
                  "lãi suất theo thoả thuận không được vượt quá 20%/năm của khoản tiền vay"}


def _resp(obj, i, o):
    r = assistant(json.dumps(obj, ensure_ascii=False))
    r.usage = SimpleNamespace(prompt_tokens=i, completion_tokens=o)
    return r


def _analysis():
    return {"loai_van_ban": "Hợp đồng vay tiền", "tieu_de": "HĐ vay", "cac_ben": [], "tom_tat": "Vay tiền.",
            "y_chinh": [], "thieu_sot": [],
            "rui_ro": [{"dieu_khoan": "Điều 3", "trich_dan": "lãi suất 3%/tháng", "van_de": "Lãi vượt trần",
                        "muc_do": "cao", "truy_van": "lãi suất vay tối đa", "ten_dieu_luat": "Lãi suất"}]}


def _verify(danh_gia):
    return {"ket_luan": [{"id": 0, "danh_gia": danh_gia, "muc_do": "cao",
                          "can_cu": [{"ma": "N1", "trich": "lãi suất theo thoả thuận không được vượt quá 20%/năm"}],
                          "giai_thich": "36%/năm vượt 20%/năm [1].", "khuyen_nghi": "Giảm lãi [1]."}]}


def _client():
    # rep 0 kết luận vi_pham, rep 1 rui_ro: phát lại phải giữ đúng phản hồi của từng lượt
    return ScriptedChatClient([_resp(_analysis(), 1000, 200), _resp(_verify("vi_pham"), 1500, 300),
                               _resp(_analysis(), 1000, 200), _resp(_verify("rui_ro"), 1500, 300)])


@pytest.fixture
def env(monkeypatch):
    from services import doc_review
    for k in ("USAGE_METER", "DOC_REVIEW_MODEL", "DOC_REVIEW_WEB", "DOC_REVIEW_TAG_KEY",
              "DOC_REVIEW_QUOTE_CHECK", "DOC_REVIEW_RANDOM_TAG"):
        monkeypatch.setenv(k, os.environ.get(k, ""))
    monkeypatch.setattr(doc_review, "WEB_MODE", doc_review.WEB_MODE)
    monkeypatch.setattr(doc_review, "REVIEW_MODEL", doc_review.REVIEW_MODEL)
    return doc_review


@pytest.fixture
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("replay không được kết nối dịch vụ")
    monkeypatch.setattr(ER, "build_services", boom)
    monkeypatch.setattr(socket.socket, "connect", boom)
    monkeypatch.setattr(socket, "create_connection", boom)


def _record(tmp_path, extra=()):
    rec = tmp_path / "rec"
    out = ER.main(["--ids", CASE, "--web", "off", "--model", "gpt-4o-mini", "--repeat", "2",
                   "--record", str(rec), "--out", str(tmp_path / "rec.json"), *extra],
                  services=(_client(), lambda q: [HIT], None))
    return rec, out


def _same(a, b):
    sa = {k: v for k, v in a["summary"].items() if k != "avg_latency_s"}
    sb = {k: v for k, v in b["summary"].items() if k != "avg_latency_s"}
    assert sa == sb
    ra = [{k: v for k, v in r.items() if k != "latency_s"} for r in a["rows"]]
    rb = [{k: v for k, v in r.items() if k != "latency_s"} for r in b["rows"]]
    assert ra == rb


def test_replay_reproduces_recorded_run_without_network(tmp_path, env, no_network):
    rec, live = _record(tmp_path)
    assert sorted(os.listdir(rec)) == sorted([f"{CASE}__r0.json.gz", f"{CASE}__r1.json.gz", "manifest.json"])
    assert [r["trai_luat_dung"] for r in live["rows"]] != [[], []]      # hai lượt khác nhau thật
    # Không truyền --model/--web/--repeat/--ids: lấy từ manifest
    rep = ER.main(["--replay", str(rec), "--out", str(tmp_path / "rep.json")])
    _same(live, rep)
    assert rep["config"]["replay"] == {"mode": "replay", "dir": os.path.relpath(rec, ROOT).replace(os.sep, "/"),
                                       "ket_qua_luot_ghi": "rec.json"}
    assert live["config"]["replay"]["mode"] == "record"


def test_record_files_hold_hashes_not_prompts(tmp_path, env):
    import gzip
    rec, _ = _record(tmp_path)
    raw = gzip.decompress((rec / f"{CASE}__r0.json.gz").read_bytes()).decode("utf-8")
    case = next(c for c in ER.M.load_cases() if c["id"] == CASE)
    for p in case["pii_gia"]:
        assert p not in raw                                              # không lưu prompt (có hợp đồng)
    assert "Bạn là" not in raw and "200.000.000" not in raw
    data = json.loads(raw)
    assert [c["kind"] for c in data["calls"]] == ["llm", "search", "search", "llm"]
    assert all(len(c["key"]) == 64 for c in data["calls"])


def test_recording_is_byte_stable(tmp_path, env):
    a, _ = _record(tmp_path / "a")
    b, _ = _record(tmp_path / "b")
    for name in (f"{CASE}__r0.json.gz", f"{CASE}__r1.json.gz"):
        assert (a / name).read_bytes() == (b / name).read_bytes()


def test_post_llm_flag_replays(tmp_path, env, no_network):
    rec, _ = _record(tmp_path)
    out = ER.main(["--replay", str(rec), "--flags", "DOC_REVIEW_QUOTE_CHECK=1", "--out", str(tmp_path / "q.json")])
    assert out["config"]["flags"] == {"DOC_REVIEW_QUOTE_CHECK": "1"}


def test_hmac_tag_keeps_prompt_stable_for_replay(tmp_path, env, no_network, monkeypatch):
    rec, live = _record(tmp_path, ["--flags", "DOC_REVIEW_RANDOM_TAG=1"])
    rep = ER.main(["--replay", str(rec), "--flags", "DOC_REVIEW_RANDOM_TAG=1", "--out", str(tmp_path / "r.json")])
    _same(live, rep)
    # Tắt thẻ → prompt đổi ("van_ban") → thiếu khoá. (main() đặt cờ vào os.environ; chạy thật mỗi lệnh một
    # tiến trình, trong test phải tự xoá cờ của lần gọi trước.)
    monkeypatch.setenv("DOC_REVIEW_RANDOM_TAG", "")
    with pytest.raises(SystemExit, match="thiếu"):
        ER.main(["--replay", str(rec), "--out", str(tmp_path / "x.json")])


def test_changed_prompt_stops_and_lists_missing_keys(tmp_path, env, no_network, monkeypatch, capsys):
    rec, _ = _record(tmp_path)
    monkeypatch.setattr(env, "_ANALYZE_SYSTEM", env._ANALYZE_SYSTEM + "\nThêm một câu.")
    out = tmp_path / "changed.json"
    with pytest.raises(SystemExit, match="Replay thiếu 2 khoá"):
        ER.main(["--replay", str(rec), "--out", str(out)])
    assert not out.exists()
    lines = [l for l in capsys.readouterr().out.splitlines() if "✗ thiếu" in l]
    assert len(lines) == 2 and all("llm" in l and CASE in l for l in lines)


def test_changed_model_or_missing_run_stops(tmp_path, env, no_network):
    rec, _ = _record(tmp_path)
    with pytest.raises(SystemExit, match="thiếu"):
        ER.main(["--replay", str(rec), "--model", "gpt-4.1", "--out", str(tmp_path / "m.json")])
    with pytest.raises(SystemExit, match="thiếu"):
        ER.main(["--replay", str(rec), "--repeat", "3", "--out", str(tmp_path / "r3.json")])


def test_recorded_errors_replay_as_errors(tmp_path):
    def bad(q):
        raise TimeoutError("milvus chậm")
    rec = R.Recorder(str(tmp_path), client=None)
    rec.begin("c", 0)
    with pytest.raises(TimeoutError):
        rec.tool("search", bad)("lãi suất")
    rec.end()
    rp = R.Replayer(str(tmp_path))
    rp.begin("c", 0)
    with pytest.raises(RuntimeError, match="TimeoutError: milvus chậm"):
        rp.tool("search")("lãi suất")
    assert rp.missing == []


def test_record_and_replay_options_conflict(tmp_path):
    with pytest.raises(SystemExit):
        ER.main(["--record", str(tmp_path / "a"), "--replay", str(tmp_path / "b")])
    with pytest.raises(SystemExit):
        ER.main(["--replay", str(tmp_path), "--cache-dir", str(tmp_path / "c")])
    with pytest.raises(SystemExit, match="manifest"):
        ER.main(["--replay", str(tmp_path)])


class _QuotaAfter(ScriptedChatClient):
    """Trả n phản hồi rồi báo hết credit như OpenAI (429)."""

    def __init__(self, responses, n):
        super().__init__(responses)
        self.n = n

    def _create(self, **kwargs):
        if len(self.requests) >= self.n:
            self.requests.append(kwargs)
            raise RuntimeError("Error code: 429 - You have no credits remaining. Add credits to continue")
        return super()._create(**kwargs)


def test_quota_error_stops_eval(tmp_path, env):
    """doc_review đổi lỗi thành câu chung; eval vẫn phải nhận ra hết credit và dừng, không ghi kết quả."""
    out = tmp_path / "q.json"
    with pytest.raises(SystemExit, match="hết credit"):
        ER.main(["--ids", CASE, "--web", "off", "--model", "gpt-4o-mini", "--out", str(out)],
                services=(_QuotaAfter([], 0), lambda q: [HIT], None))
    assert not out.exists()


def test_resume_records_only_missing_runs(tmp_path, env, monkeypatch):
    rec = tmp_path / "rec"
    base = ["--ids", CASE, "--web", "off", "--model", "gpt-4o-mini", "--repeat", "2", "--record", str(rec)]
    full = _client()
    # Lượt 1: rep 0 xong, rep 1 hết credit ở lời gọi thứ 3 → dừng; giữ r0, không giữ r1
    with pytest.raises(SystemExit, match="hết credit"):
        ER.main(base + ["--out", str(tmp_path / "a.json")],
                services=(_QuotaAfter(list(full._responses), 2), lambda q: [HIT], None))
    assert sorted(os.listdir(rec)) == [f"{CASE}__r0.json.gz"]
    # Lượt 2 (--resume): chỉ gọi thật rep 1 — client chỉ còn đúng 2 phản hồi của rep 1
    rest = ScriptedChatClient(list(_client()._responses)[2:])
    monkeypatch.setenv("DOC_REVIEW_QUOTE_CHECK", "")
    resumed = ER.main(base + ["--resume", "--out", str(tmp_path / "b.json")], services=(rest, lambda q: [HIT], None))
    assert len(rest.requests) == 2 and rest._responses == []
    # Bằng đúng một lượt ghi liền mạch
    fresh = ER.main(["--ids", CASE, "--web", "off", "--model", "gpt-4o-mini", "--repeat", "2", "--record",
                     str(tmp_path / "rec2"), "--out", str(tmp_path / "c.json")],
                    services=(_client(), lambda q: [HIT], None))
    _same(fresh, resumed)
    for name in (f"{CASE}__r0.json.gz", f"{CASE}__r1.json.gz"):
        assert (rec / name).read_bytes() == (tmp_path / "rec2" / name).read_bytes()
    with pytest.raises(SystemExit):
        ER.main(["--resume", "--ids", CASE])


@pytest.mark.parametrize("moc", ["moc_replay", "moc_replay_khac"])
def test_committed_baseline_replays_to_recorded_numbers(tmp_path, env, no_network, moc):
    """Bản ghi mốc trong repo, cả hai cờ tắt → đúng số của lượt ghi (chặn thay đổi làm lệch luồng v1 khi tắt cờ)."""
    import yaml
    with open(os.path.join(ROOT, "evaluation", "review_thresholds.yaml"), encoding="utf-8") as fh:
        mr = yaml.safe_load(fh)[moc]
    with open(os.path.join(ROOT, mr["file"]), encoding="utf-8") as fh:
        recorded = json.load(fh)
    out = ER.main(["--replay", os.path.join(ROOT, mr["thu_muc"]), "--out", str(tmp_path / "r.json")])
    # Bước 6a thay nhãn danh mục (05-eval.md mục 1): phần danh mục của file mốc là số trên nhãn cũ. Mọi chỉ số khác
    # vẫn phải trùng file mốc; phần danh mục so với mốc đo lại trên nhãn mới (danh_muc_6a).
    _same(_bo_danh_muc(recorded), _bo_danh_muc(out))
    if mr.get("danh_muc_6a"):
        with open(os.path.join(ROOT, mr["danh_muc_6a"]), encoding="utf-8") as fh:
            assert out["summary"]["danh_muc"] == json.load(fh)["summary"]["danh_muc"]
    else:
        assert out["summary"]["danh_muc"]["expected"] == 0


def _bo_danh_muc(out):
    rows = [{**{k: v for k, v in r.items() if k != "dm"},
             "matches": [m for m in r.get("matches") or [] if m.get("danh_gia") not in ("thieu", "yeu")]}
            for r in out["rows"]]
    return {"summary": {k: v for k, v in out["summary"].items() if k != "danh_muc"}, "rows": rows}


def test_overlay_replays_known_calls_and_goes_live_for_new_ones(tmp_path, env):
    rec, live = _record(tmp_path)
    os.remove(rec / f"{CASE}__r1.json.gz")             # lượt r1 "mới": phải gọi thật
    fresh = ScriptedChatClient([_resp(_analysis(), 1000, 200), _resp(_verify("rui_ro"), 1500, 300)])
    new = tmp_path / "new"
    out = ER.main(["--ids", CASE, "--web", "off", "--model", "gpt-4o-mini", "--repeat", "2", "--record", str(new),
                   "--replay-base", str(rec), "--out", str(tmp_path / "ov.json")],
                  services=(fresh, lambda q: [HIT], None))
    _same(live, out)
    assert out["config"]["replay"]["phat_lai"] == 4 and out["config"]["replay"]["goi_that"] == 4
    # bản ghi mới đủ để phát lại thuần, không mạng
    rep = ER.main(["--replay", str(new), "--out", str(tmp_path / "rep.json")])
    _same(live, rep)


def test_replay_base_requires_record():
    with pytest.raises(SystemExit):
        ER.main(["--replay-base", "x"])


def test_tool_kwargs_are_part_of_key_and_old_keys_unchanged(tmp_path):
    """Bước 7b gọi search(q, top_k=30): khoá gồm cả top_k; lời gọi không tham số phụ giữ khoá cũ (bản ghi cũ đọc được)."""
    assert R.tool_key("search", R._tool_arg("lãi", {})) == R.tool_key("search", "lãi")
    rec = R.Recorder(str(tmp_path), client=None)
    rec.begin("c", 0)
    search = lambda q, top_k=5: [{"mapc": f"{q}-{top_k}"}]
    assert rec.tool("search", search)("lãi", top_k=30) == [{"mapc": "lãi-30"}]
    assert rec.tool("search", search)("lãi") == [{"mapc": "lãi-5"}]
    rec.end()
    rp = R.Replayer(str(tmp_path))
    rp.begin("c", 0)
    assert rp.tool("search")("lãi") == [{"mapc": "lãi-5"}]
    assert rp.tool("search")("lãi", top_k=30) == [{"mapc": "lãi-30"}]
    assert rp.missing == []


def test_duplicate_tool_calls_in_one_run_share_one_result(tmp_path):
    """Hai rủi ro cùng câu tra web chạy song song: chỉ gọi một lần, lần sau dùng lại → phát lại không phụ thuộc thứ tự."""
    import itertools
    import threading
    n = itertools.count()
    live = lambda q: [{"mapc": f"web-{next(n)}"}]               # mỗi lần gọi thật trả khác nhau (như Tavily)
    rec = R.Recorder(str(tmp_path), client=None)
    rec.begin("c", 0)
    w = rec.tool("web", live)
    out = []
    ts = [threading.Thread(target=lambda: out.append(w("lãi suất"))) for _ in range(4)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert all(o == out[0] for o in out) and next(n) == 1         # chỉ một lời gọi thật
    rec.end()
    rp = R.Replayer(str(tmp_path))
    rp.begin("c", 0)
    assert rp.tool("web")("lãi suất") == out[0] and rp.tool("web")("lãi suất") == out[0]
    assert rp.missing == []
