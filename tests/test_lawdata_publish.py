"""Duyệt văn bản → cập nhật mọi chỉ mục (Milvus + Neo4j + BM25), lỗi thì 'Thử lại' làm nốt (services/lawdata)."""
import json

import pytest

from services.lawdata import staging, store


@pytest.fixture
def env(monkeypatch):
    st = {"row": {"status": "publishing", "doc": {"so_hieu": "X"}, "publish_report": None},
          "calls": [], "fail": set(), "changed": ["M1", "M2"]}

    monkeypatch.setattr(staging, "get_row", lambda iid, cols="*": dict(st["row"]))
    monkeypatch.setattr(staging, "_diff", lambda doc: {"items": []})

    def _set(iid, where_status=None, **fields):
        st["row"].update(fields)
        return 1

    monkeypatch.setattr(staging, "_set", _set)
    monkeypatch.setattr(store, "publish_document", lambda item: {"changed_mapcs": list(st["changed"])})

    def reindex(mapcs, embed_title_only=False, on_progress=None):
        st["calls"].append(("milvus", list(mapcs)))
        if "milvus" in st["fail"]:
            raise RuntimeError("milvus down")
        if on_progress:
            on_progress(len(mapcs), len(mapcs))
        return {"embedded": len(mapcs)}

    def sync(mapcs, deleted=()):
        st["calls"].append(("neo4j", list(mapcs), list(deleted)))
        if "neo4j" in st["fail"]:
            raise RuntimeError("neo4j down")
        return {"graph_dieu": len(mapcs)}

    monkeypatch.setattr(store, "reindex_mapcs", reindex)
    monkeypatch.setattr(store, "sync_graph", sync)
    monkeypatch.setattr(store, "rebuild_bm25_async", lambda: st["calls"].append(("bm25",)))
    # Tiến trình: ghi vào st["progress"] thay vì MySQL
    monkeypatch.setattr(staging.Progress, "_flush",
                        lambda self, force=False: st.__setitem__("progress", json.loads(json.dumps(self.state))))
    return st


def test_publish_updates_all_indexes(env):
    staging.publish("i1")
    assert env["calls"] == [("milvus", ["M1", "M2"]), ("neo4j", ["M1", "M2"], []), ("bm25",)]
    assert env["row"]["status"] == "published"
    assert env["row"]["publish_report"]["graph_dieu"] == 2


def test_graph_error_marks_retryable(env):
    env["fail"].add("neo4j")
    staging.publish("i1")
    assert env["row"]["status"] == "publish_error"
    assert "Neo4j: neo4j down" in env["row"]["error"]
    assert env["row"]["publish_report"]["pending_index"] == ["M1", "M2"]


def test_retry_reindexes_pending_even_if_diff_empty(env):
    env["fail"].add("milvus")
    staging.publish("i1")
    # Lần thử lại: MySQL đã có dữ liệu → diff không còn điều nào đổi, nhưng vẫn phải làm nốt chỉ mục
    env["fail"].clear()
    env["calls"].clear()
    env["changed"] = []
    env["row"]["status"] = "publishing"
    staging.publish("i1")
    assert ("neo4j", ["M1", "M2"], []) in env["calls"] and ("milvus", ["M1", "M2"]) in env["calls"]
    assert env["row"]["status"] == "published" and "pending_index" not in env["row"]["publish_report"]


def test_progress_log_for_admin(env):
    staging.publish("i1")
    p = env["progress"]
    msgs = [l["msg"] for l in p["log"]]
    assert msgs[0].startswith("So sánh lại") and msgs[-1] == "Hoàn tất"
    assert any(m.startswith("Nhúng vector Milvus") for m in msgs) and any(m.startswith("Neo4j xong") for m in msgs)
    assert p["step"] is None                      # xong → không còn bước đang chạy
    assert all(l["t"].endswith("+00:00") for l in p["log"])   # giờ có múi giờ → UI đổi sang GMT+7


def test_progress_log_marks_index_error(env):
    env["fail"].add("milvus")
    staging.publish("i1")
    levels = {l["msg"].split(":")[0]: l["level"] for l in env["progress"]["log"]}
    assert levels["Milvus lỗi"] == "error"
    assert env["progress"]["log"][-1]["level"] == "error"


def test_retry_clears_previous_error_and_progress(env, monkeypatch):
    env["row"].update(status="publish_error", kind="vanban", error="lỗi cũ", progress={"log": [1]})
    monkeypatch.setattr(staging, "enqueue", lambda job, iid: None)
    staging.retry("i1")
    assert env["row"]["status"] == "publishing"
    assert env["row"]["error"] is None and env["row"]["progress"] is None
