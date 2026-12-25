"""Điều vắng mặt ở bản Pháp Điển mới: không được gọi là hết hiệu lực, phải kiểm tra web, và người dùng thấy nhãn."""
import ast
import datetime
from pathlib import Path
from typing import Any, Dict, List

import pytest

from services.agentic_rag import web_verify_reason
from services.lawdata import status
from services.lawdata.status import resolve_aliases, status_notes

SO = "57/2020/QH14"
HIT = {"mapc": "a", "ten": "Điều 23.4.LQ.4. Quyền và nghĩa vụ của thanh niên", "score": 0.9, "source": "phapdien",
       "vbqppl": f"(Điều 4 Luật số {SO} Thanh niên, có hiệu lực thi hành kể từ ngày 01/01/2021)"}
DIEU = {"mapc": "a", "trang_thai": "vang_mat", "nguon": "phapdien", "hieu_luc_tu": None, "hieu_luc_den": None,
        "cap_nhat_luc": datetime.datetime(2026, 12, 4, 8, 17)}


@pytest.fixture
def so_cai(monkeypatch):
    def dat(dieu=(), vanban=(), alias=()):
        class Cur:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def execute(self, sql, a=()): self.r = alias if "mapc_alias" in sql else dieu if "dieu_hieuluc" in sql else () if "quanhe" in sql else vanban
            def fetchall(self): return [dict(x) for x in self.r]

        class Conn:
            def cursor(self): return Cur()
            def close(self): pass
        monkeypatch.setattr(status, "connect", lambda: Conn())
        monkeypatch.setattr(status, "status_notes", status_notes)
        return status.annotate_hits([dict(HIT)])[0]
    return dat


@pytest.mark.parametrize("trang_thai", ["vang_mat", "het_hieu_luc"])       # het_hieu_luc: dòng do lần nạp trước ghi
def test_absent_article_is_unverified_not_expired(so_cai, trang_thai):
    h = so_cai([{**DIEU, "trang_thai": trang_thai}])
    assert h["hieu_luc"]["nhan"] == "Không có trong bản Pháp Điển 4/12/2026, chưa xác minh hiệu lực"
    assert "đã hết hiệu lực từ" not in h["hieu_luc"]["ghi_chu"] and h["score"] < 0.9


def test_verified_document_decides(so_cai):
    con = {"so_hieu": SO, "trang_thai": "con_hieu_luc", "hieu_luc_tu": None, "hieu_luc_den": None, "thay_the_boi": None, "nguon": "xac_minh"}
    h = so_cai([DIEU], [con])
    assert h["hieu_luc"]["nhan"].endswith("văn bản còn hiệu lực") and h["score"] == 0.9
    h = so_cai([DIEU], [{**con, "nguon": "upload"}])                        # chưa đối chiếu nguồn thì chưa coi là xác minh
    assert "chưa xác minh" in h["hieu_luc"]["nhan"]
    het = {**con, "trang_thai": "het_hieu_luc", "hieu_luc_den": datetime.date(2026, 1, 1), "thay_the_boi": "74/2025/QH15"}
    h = so_cai([DIEU], [het])
    assert h["hieu_luc"]["nhan"] == "Đã hết hiệu lực từ 01/01/2026" and "74/2025/QH15" in h["hieu_luc"]["ghi_chu"]
    assert so_cai([], [het])["hieu_luc"]["trang_thai"] == "het_hieu_luc"     # luật còn trong Pháp Điển nhưng đã bị thay thế


def _build_passages():
    """Lấy hàm từ mã nguồn: import rag_api sẽ kết nối DB."""
    cay = ast.parse((Path(__file__).parents[1] / "rag_api.py").read_text(encoding="utf-8"))
    ham = next(n for n in cay.body if isinstance(n, ast.FunctionDef) and n.name == "_build_passages")
    ns: dict = {"Any": Any, "Dict": Dict, "List": List}
    exec(compile(ast.Module([ham], []), "rag_api.py", "exec"), ns)
    return ns["_build_passages"]


def test_user_sees_a_short_label(so_cai):
    p = _build_passages()([so_cai([DIEU]), {**HIT, "mapc": "b"}])
    assert "chưa xác minh hiệu lực" in p[0]["hieu_luc"] and "hieu_luc" not in p[1]


def test_answer_built_on_unverified_articles_must_check_the_web(so_cai):
    h = so_cai([DIEU])
    manh = [{**HIT, "mapc": str(i), "score": 0.95} for i in range(4)]
    assert SO in web_verify_reason("quyền của thanh niên", [*manh, h], {"vector_search"}, named_in=("quyền của thanh niên",))
    assert web_verify_reason("quyền của thanh niên", manh, {"vector_search"}, named_in=("quyền của thanh niên",)) is None


def test_old_codes_open_the_current_article(so_cai):
    so_cai(alias=[{"alias": "3401100", "mapc": "3401300"}, {"alias": "34.11.LQ.1", "mapc": "3401300"}])
    assert resolve_aliases(["3401100", "34.11.LQ.1", "x"]) == ["3401300", "3401300", "x"]
