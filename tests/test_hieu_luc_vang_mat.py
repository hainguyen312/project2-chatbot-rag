"""Điều vắng mặt ở bản Pháp Điển mới: không được gọi là hết hiệu lực, phải kiểm tra web, và người dùng thấy nhãn."""
import ast
import datetime
from pathlib import Path
from typing import Any, Dict, List

import pytest

from services.agentic_rag import EXPIRED_DOC, agent_events, cau_tim_thay_the, van_ban_het, web_verify_instruction, web_verify_reason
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


# ── Nhãn tính theo ngày ──────────────────────────────────────────────────────
BLHS = {"so_hieu": SO, "trang_thai": "con_hieu_luc", "hieu_luc_tu": None, "hieu_luc_den": datetime.date(2027, 3, 1),
        "thay_the_boi": "36/2026/QH16", "nguon": "xac_minh"}


@pytest.mark.parametrize("dieu", [[], [DIEU]])                              # có và không có trong bản Pháp Điển mới
def test_label_changes_on_the_expiry_date(so_cai, monkeypatch, dieu):
    def ngay(*a):
        monkeypatch.setattr(status, "hom_nay", lambda: datetime.date(*a))
        return so_cai(dieu, [BLHS])
    h = ngay(2027, 2, 28)
    assert h["score"] == 0.9 and h["hieu_luc"]["trang_thai"] != "het_hieu_luc" and not van_ban_het([h])
    assert "sẽ hết hiệu lực từ 01/03/2027" in h["hieu_luc"]["ghi_chu"] and "36/2026/QH16" in h["hieu_luc"]["ghi_chu"]
    assert "hết hiệu lực từ 01/03/2027" in h["hieu_luc"]["nhan"] and "Đã hết" not in h["hieu_luc"]["nhan"]
    h = ngay(2027, 3, 1)
    assert h["hieu_luc"]["nhan"] == "Đã hết hiệu lực từ 01/03/2027" and h["score"] < 0.9
    assert van_ban_het([h]) == {SO: "36/2026/QH16"}


@pytest.mark.parametrize("dong,truoc,sau", [
    ({"trang_thai": "het_hieu_luc", "hieu_luc_den": "2027-03-01"}, "con_hieu_luc", "het_hieu_luc"),        # ghi sớm
    ({"trang_thai": "chua_hieu_luc", "hieu_luc_tu": datetime.date(2027, 3, 1)}, "chua_hieu_luc", "con_hieu_luc"),
    ({"trang_thai": "het_hieu_luc"}, "het_hieu_luc", "het_hieu_luc"),                                      # không có ngày: theo nhãn
    ({"trang_thai": "con_hieu_luc"}, "con_hieu_luc", "con_hieu_luc"),
])
def test_dates_win_over_the_stored_label(dong, truoc, sau):
    assert status.tinh_trang(dong, datetime.date(2027, 2, 28)) == truoc
    assert status.tinh_trang(dong, datetime.date(2027, 3, 1)) == sau


def test_today_is_vietnam_time(monkeypatch):
    class Gio(datetime.datetime):
        @classmethod
        def now(cls, tz=None): return datetime.datetime(2027, 2, 28, 18, tzinfo=datetime.timezone.utc).astimezone(tz)
    monkeypatch.setattr(status, "datetime", Gio)
    assert status.hom_nay() == datetime.date(2027, 3, 1)


def test_repealed_article_keeps_its_label_when_the_law_is_still_in_force(so_cai):
    bo = "có nội dung bị bãi bỏ bởi Điều 2 Luật số 1/2020/QH14, có hiệu lực thi hành kể từ ngày 01/01/2020"
    het = {"a": {"trang_thai": "het_hieu_luc", "nhan": "Đã bị bãi bỏ", "ghi_chu": bo}}
    con = {"a": {"trang_thai": "con_hieu_luc", "ghi_chu": "sẽ hết hiệu lực từ 01/03/2027"}}
    g = status._gop(het, con)["a"]
    assert g["trang_thai"] == "het_hieu_luc" and g["nhan"] == "Đã bị bãi bỏ" and "01/03/2027" in g["ghi_chu"]
    assert status._gop(con, het)["a"] == het["a"]


# ── Luật cũ đứng đầu trước khi hạ điểm ───────────────────────────────────────
HET = {"so_hieu": SO, "trang_thai": "het_hieu_luc", "hieu_luc_tu": None, "hieu_luc_den": datetime.date(2026, 1, 1),
       "thay_the_boi": "108/2025/QH15", "nguon": "xac_minh"}
HOI = "quyền của thanh niên"


def _khac(n, score):
    return [{**HIT, "mapc": f"k{i}", "score": score, "vbqppl": ""} for i in range(n)]


def test_old_law_pushed_down_still_forces_a_search(so_cai):
    h = so_cai([], [HET])
    ket_qua = [*_khac(6, 0.8), h]                                          # trước khi hạ: hạng 1; sau khi hạ: hạng 7
    assert sorted(ket_qua, key=lambda x: -x["score"]).index(h) == 6
    ly_do = web_verify_reason(HOI, ket_qua, {"vector_search"}, named_in=(HOI,))
    assert ly_do == f"{EXPIRED_DOC}: {SO} (thay thế bởi 108/2025/QH15)"
    assert "số hiệu văn bản thay thế" in web_verify_instruction(ly_do)["content"]
    assert web_verify_reason(HOI + " bị phạt bao nhiêu", ket_qua, {"vector_search"}, named_in=(HOI,)) == ly_do   # nêu số hiệu mới, không nêu lý do chung
    assert not web_verify_reason(HOI, ket_qua, {"vector_search"})          # rà soát hợp đồng: không đổi
    assert not van_ban_het([*_khac(5, 0.95), h])                           # hạng 6 trước khi hạ thì thôi


def test_search_query_names_the_replacement():
    het = {"a": "108/2025/QH15", "b": "", "c": "9/2025/QH15"}
    assert cau_tim_thay_the("quản lý thuế", het) == "quản lý thuế 108/2025/QH15"
    assert cau_tim_thay_the("Luật 108/2025/qh15", het) == "Luật 108/2025/qh15"
    assert cau_tim_thay_the("q", {"a": "1/2025/QH15, 2/2025/QH15"}) == "q 1/2025/QH15 2/2025/QH15"
    assert cau_tim_thay_the("q", {"a": ""}) == "q"


def test_agent_searches_for_the_replacement_even_when_the_old_law_is_cut(so_cai, monkeypatch):
    """Lượt tìm trả hơn 12 điều: luật cũ bị hạ xuống cuối và không vào bucket, vẫn phải buộc tìm web."""
    from types import SimpleNamespace as NS
    from services import agentic_rag as A
    h, goi, web = so_cai([], [HET]), [], []

    def luot(client, kw, stream):
        goi.append(kw["tool_choice"])
        ten = "vector_search" if len(goi) == 1 else "web_search" if len(goi) == 2 else None
        yield ("end", [NS(id=str(len(goi)), function=NS(name=ten, arguments='{"query": "thanh niên"}'))] if ten else [], "" if ten else "xong")

    def chay(name, args, **kw):
        if name == "web_search":
            web.append(args["query"])
            return "[]", [{"source": "web", "url": "u", "score": 0.5}]
        return "[]", [*_khac(14, 0.8), h]
    monkeypatch.setattr(A, "_answer_turn", luot)
    monkeypatch.setattr(A, "execute_agent_tool", chay)
    ev = list(agent_events(openai_client=None, retriever=None, neo4j_driver=None, user_prompt=HOI, history=[], stream=False))
    assert [e["reason"] for e in ev if e["type"] == "verify"] == [f"{EXPIRED_DOC}: {SO} (thay thế bởi 108/2025/QH15)"]
    assert goi[1] == A.WEB_SEARCH_TOOL_CHOICE and web == ["thanh niên 108/2025/QH15"]
    assert not any(p.get("mapc") == "a" for p in ev[-1]["passage_hits"])


def test_unverified_article_counts_only_in_the_top_five(so_cai):
    h = {**so_cai([DIEU]), "score": 0.6}
    tim = lambda truoc: web_verify_reason(HOI, [*_khac(truoc, 0.95), h], {"vector_search"}, named_in=(HOI,))
    assert SO in tim(4) and tim(5) is None
