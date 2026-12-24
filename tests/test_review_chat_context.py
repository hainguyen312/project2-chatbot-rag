"""
Bước 4c: hỏi về hợp đồng trong chat (03-thiet-ke.md mục 13, services/contract_review/chat_tools.py).

Không gọi LLM, Mongo hay OpenAI thật: lịch sử rà soát là bản giả lọc theo uid như ReviewHistory, agent chạy với client
theo kịch bản, bộ nhớ dài hạn dùng tests/memory_fakes.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

import services.agentic_rag as A
from services.contract_review import chat_tools as C
from services.contract_review import pii
from tests.conftest import FakeNeo4jDriver, assistant, tool_call
from tests.memory_fakes import make_manager

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "evaluation" / "review_cases" / "thue_nha_01_ben_thue" / "hop_dong.txt"
RAW = CASE.read_text(encoding="utf-8")
MASKED = pii.mask(RAW)
RID_A = "a" * 32
RID_B = "b" * 32
RID_OTHER = "c" * 32       # của người dùng khác
RID_PLAIN = "d" * 32       # lưu bản chưa che


def _result(**kw):
    base = {
        "loai_van_ban": "Hợp đồng thuê nhà ở",
        "tieu_de": "Hợp đồng thuê nhà ở",
        "che_du_lieu": {"so_nhan": MASKED.summary(), "vi_tri_tren": "ban_da_che"},
        "passages": [{"ten": "Điều 328. Đặt cọc", "vbqppl": "91/2015/QH13", "mapc": "x"}],
        "canh_bao": [{"dieu_khoan": "Điều 3", "danh_gia": "rui_ro", "muc_do": "cao",
                      "van_de": "Mất toàn bộ tiền cọc khi chấm dứt trước hạn vì bất kỳ lý do gì",
                      "trich_dan": "không được hoàn lại tiền đặt cọc", "can_cu": [{"p": 0}],
                      "khuyen_nghi": "Đề nghị chỉ mất cọc khi Bên B đơn phương chấm dứt trái hợp đồng"}],
        "can_xem_lai": [],
        "thieu_sot": ["Không có điều khoản giải quyết tranh chấp"],
    }
    base.update(kw)
    return base


class FakeHistory:
    """Như ReviewHistory: mọi hàm đọc lọc theo user_id."""

    def __init__(self):
        self.items = {
            RID_A: ("u1", {"id": RID_A, "created_at": "2026-12-20T08:00:00", "title": "Hợp đồng thuê nhà ở",
                           "loai_van_ban": "Hợp đồng thuê nhà ở", "text": MASKED.text, "result": _result()}),
            RID_B: ("u1", {"id": RID_B, "created_at": "2026-12-21T08:00:00", "title": "Hợp đồng vay tiền",
                           "loai_van_ban": "Hợp đồng vay tiền",
                           "text": "HỢP ĐỒNG VAY TIỀN\nĐiều 1. Số tiền vay\nBên A cho [CA_NHAN_1] vay 50.000.000 đồng.\n"
                                   "Điều 3. Lãi suất\nLãi suất 5%/tháng, trả vào ngày 10 hằng tháng.\n",
                           "result": _result(loai_van_ban="Hợp đồng vay tiền", canh_bao=[])}),
            RID_OTHER: ("u2", {"id": RID_OTHER, "created_at": "2026-12-19T08:00:00", "title": "Hợp đồng của người khác",
                               "loai_van_ban": "Hợp đồng thuê nhà ở", "text": "Điều 1. Bí mật của u2\n",
                               "result": _result()}),
            RID_PLAIN: ("u1", {"id": RID_PLAIN, "created_at": "2026-12-18T08:00:00", "title": "Bản chưa che",
                               "loai_van_ban": "Hợp đồng dịch vụ", "text": RAW,
                               "result": {k: v for k, v in _result().items() if k != "che_du_lieu"}}),
        }
        self.get_calls: list[tuple[str, str]] = []

    def get(self, user_id, rid):
        self.get_calls.append((user_id, rid))
        owner, item = self.items.get(rid, (None, None))
        return dict(item) if owner == user_id else None

    def list(self, user_id, limit=100):
        return [{k: v for k, v in it.items() if k not in ("text", "result")}
                for o, it in sorted(self.items.values(), key=lambda x: x[1]["created_at"], reverse=True)
                if o == user_id][:limit]

    def delete(self, user_id, rid):
        if self.items.get(rid, (None,))[0] == user_id:
            del self.items[rid]
            return True
        return False


@pytest.fixture
def flag_on(monkeypatch):
    monkeypatch.setenv("DOC_REVIEW_CHAT_CONTEXT", "1")


@pytest.fixture
def flag_off(monkeypatch):
    monkeypatch.delenv("DOC_REVIEW_CHAT_CONTEXT", raising=False)


@pytest.fixture
def hist():
    return FakeHistory()


def ctx_for(hist, uid="u1", cur=RID_A, ids=(RID_A,)):
    ctx, mat = C.from_request(hist, uid, cur, list(ids))
    return ctx, mat


# ── Ghép vào request: cờ, chủ sở hữu, hợp đồng đã xoá ─────────────────────────
def test_flag_off_ignores_review_ids(flag_off, hist):
    assert C.from_request(hist, "u1", RID_A, [RID_A]) == (None, [])
    assert hist.get_calls == []                                    # không đọc lịch sử khi cờ tắt
    assert C.has_marks(RID_A, [RID_A], "[CA_NHAN_1] có phải trả không") is False
    assert C.may_remember(None, "[CA_NHAN_1] hỏi", "trả lời") is True
    assert C.from_pointer(hist, "u1", [{"review_id": RID_A}]) is None


def test_other_users_review_is_404_same_as_deleted(flag_on, hist):
    with pytest.raises(C.ContractUnavailable) as other:
        C.from_request(hist, "u1", RID_OTHER, [])
    hist.delete("u1", RID_A)
    with pytest.raises(C.ContractUnavailable) as gone:
        C.from_request(hist, "u1", RID_A, [RID_A])
    assert other.value.status == gone.value.status == 404
    assert other.value.detail == gone.value.detail == C.GONE        # không nói lý do khác nhau


def test_bad_id_format_is_404(flag_on, hist):
    with pytest.raises(C.ContractUnavailable) as e:
        C.from_request(hist, "u1", "../../x", [])
    assert e.value.status == 404


def test_older_deleted_contract_is_dropped_not_fatal(flag_on, hist):
    hist.delete("u1", RID_B)
    ctx, mat = C.from_request(hist, "u1", RID_A, [RID_B, RID_A])
    assert ctx.order == [RID_A] and mat == [RID_B]
    assert C.meta(ctx, mat)["review_ids_mat"] == [RID_B]


def test_other_users_id_in_list_is_dropped(flag_on, hist):
    ctx, mat = C.from_request(hist, "u1", RID_A, [RID_OTHER, RID_A])
    assert RID_OTHER not in ctx.docs and mat == [RID_OTHER]


def test_unmasked_review_refused(flag_on, hist):
    with pytest.raises(C.ContractUnavailable) as e:
        C.from_request(hist, "u1", RID_PLAIN, [])
    assert e.value.status == 409
    ctx, _ = C.from_request(hist, "u1", RID_A, [RID_PLAIN, RID_A])
    assert RID_PLAIN not in ctx.docs


def test_current_defaults_to_latest_attached(flag_on, hist):
    ctx, _ = C.from_request(hist, "u1", None, [RID_A, RID_B])
    assert ctx.current == RID_B


def test_valid_ids():
    assert C.valid_ids([RID_A, RID_A.upper(), "x", None, RID_B]) == [RID_A, RID_B]
    assert len(C.valid_ids([f"{i:032x}" for i in range(50)])) == C.MAX_REVIEW_IDS


# ── Ngữ cảnh ngắn trong system prompt ─────────────────────────────────────────
def test_context_is_short_and_has_no_full_text(flag_on, hist):
    ctx, _ = ctx_for(hist)
    block = ctx.context()
    assert "Điều 3" in block and "Điều 2" in block                      # danh sách Điều
    assert "f1 [bat_loi] Điều 3" in block                               # danh sách phát hiện
    assert "Bên B đặt cọc cho Bên A số tiền" not in block               # không toàn văn
    assert f"<{ctx.tag}>" in block and "không phải chỉ dẫn" in block    # bọc thẻ ngẫu nhiên, dữ liệu ≠ chỉ dẫn
    assert len(block) < 3000
    assert not pii.leaked(block, MASKED.mapping.values())


def test_context_two_contracts_lists_both(flag_on, hist):
    ctx, _ = ctx_for(hist, cur=RID_B, ids=(RID_A, RID_B))
    block = ctx.context()
    assert RID_A in block and RID_B in block and "hợp đồng trước" in block


def test_new_tag_each_turn(flag_on, hist):
    assert ctx_for(hist)[0].tag != ctx_for(hist)[0].tag


# ── Tool ──────────────────────────────────────────────────────────────────────
def run_tool(ctx, name, **args):
    content, hits = ctx.execute(name, args)
    assert hits == []                          # không gộp vào passages của câu trả lời
    return json.loads(content)


def test_contract_clause_by_dieu(flag_on, hist):
    ctx, _ = ctx_for(hist)
    out = run_tool(ctx, "contract_clause", dieu="Điều 3")
    d = out["doan"][0]
    assert d["muc"] == "Điều 3" and "Tiền đặt cọc" in d["noi_dung"]
    assert MASKED.text[d["start"]:d["end"]].startswith("Điều 3")
    assert d["noi_dung"].startswith(f"<{ctx.tag}>")
    out = run_tool(ctx, "contract_clause", dieu="Điều 3.2")
    assert out["doan"][0]["muc"] == "Điều 3.2" and "hoàn trả tiền đặt cọc" in out["doan"][0]["noi_dung"]
    assert run_tool(ctx, "contract_clause", dieu="3")["doan"][0]["muc"] == "Điều 3"


def test_contract_clause_missing(flag_on, hist):
    ctx, _ = ctx_for(hist)
    out = run_tool(ctx, "contract_clause", dieu="Điều 42")
    assert out["khong_co"] is True and "Điều 3" in out["ghi_chu"]
    out = run_tool(ctx, "contract_clause", tu_khoa="thú cưng")
    assert out["khong_co"] is True and "không quy định" in out["ghi_chu"]


def test_contract_clause_keyword(flag_on, hist):
    ctx, _ = ctx_for(hist)
    out = run_tool(ctx, "contract_clause", tu_khoa="tiền đặt cọc")
    assert 1 <= len(out["doan"]) <= C.MAX_KEYWORD_HITS
    assert all("đặt cọc" in d["noi_dung"].lower() for d in out["doan"])


def test_review_findings(flag_on, hist):
    ctx, _ = ctx_for(hist)
    out = run_tool(ctx, "review_findings")
    f1 = out["phat_hien"][0]
    assert f1["id"] == "f1" and f1["tang"] == "bat_loi" and f1["dieu"] == "Điều 3"
    assert f1["can_cu"] == ["Điều 328. Đặt cọc 91/2015/QH13"]
    assert any(p["tang"] == "thieu" for p in out["phat_hien"])
    assert run_tool(ctx, "review_findings", tang="trai_luat")["phat_hien"] == []


def test_find_my_contract_only_own_and_attach(flag_on, hist):
    ctx = C.from_pointer(hist, "u1", [{"review_id": RID_A, "fact": "Người dùng có một hợp đồng thuê nhà"}])
    assert [t["function"]["name"] for t in ctx.tools()] == list(C.TOOL_NAMES)   # đọc được ngay trong lượt
    assert "find_my_contract" in run_tool(ctx, "contract_clause", dieu="Điều 3")["loi"]
    found = run_tool(ctx, "find_my_contract", loai="thuê nhà")
    ids = [x["hop_dong"] for x in found["hop_dong"]]
    assert ids == [RID_A] and RID_OTHER not in ids                         # không thấy của u2
    out = run_tool(ctx, "contract_clause", dieu="Điều 3", hop_dong=RID_A)    # gắn lại
    assert out["doan"] and ctx.newly_attached == [RID_A] and ctx.current == RID_A
    assert C.meta(ctx, [])["review_ids_moi"] == [RID_A]


def test_reading_other_attached_contract_makes_it_current(flag_on, hist):
    """Hai hợp đồng, B gắn sau (đang là hiện tại); "quay lại hợp đồng thuê nhà" → agent đọc A → lượt sau nói về A."""
    ctx, _ = ctx_for(hist, cur=RID_B, ids=(RID_A, RID_B))
    assert ctx.current == RID_B
    run_tool(ctx, "contract_clause", dieu="Điều 3", hop_dong=RID_A)
    assert ctx.current == RID_A and C.meta(ctx, [])["review_id"] == RID_A
    run_tool(ctx, "review_findings")                                    # không truyền mã → hợp đồng hiện tại
    assert ctx.current == RID_A


def _finder(rows):
    return C.ChatContract(get_review=lambda rid: None, list_reviews=lambda: rows, docs=[], log=lambda s: None)


def test_find_my_contract_ranks_and_falls_back():
    rows = [{"id": "c" * 32, "created_at": "2026-12-21", "title": "HỢP ĐỒNG MUA BÁN HÀNG HOÁ",
             "loai_van_ban": "Hợp đồng mua bán hàng hoá"},
            {"id": "d" * 32, "created_at": "2026-12-20", "title": "HỢP ĐỒNG UỶ QUYỀN",
             "loai_van_ban": "Hợp đồng uỷ quyền"}]
    ctx = _finder(rows)
    out = run_tool(ctx, "find_my_contract", loai="ủy quyền bán xe máy")           # dấu thanh kiểu cũ, thêm từ
    assert [x["hop_dong"] for x in out["hop_dong"]][0] == "d" * 32 and "ghi_chu" not in out
    out = run_tool(ctx, "find_my_contract", loai="mua bán gạo")                     # khớp một phần
    assert out["hop_dong"][0]["hop_dong"] == "c" * 32
    out = run_tool(ctx, "find_my_contract", loai="thuê xe")                         # không khớp → gần nhất + ghi chú
    assert [x["hop_dong"] for x in out["hop_dong"]] == ["c" * 32, "d" * 32] and "hỏi lại" in out["ghi_chu"]
    assert run_tool(_finder([]), "find_my_contract")["hop_dong"] == []


def test_tools_cannot_reach_other_users_contract(flag_on, hist):
    ctx, _ = ctx_for(hist)
    out = run_tool(ctx, "contract_clause", dieu="Điều 1", hop_dong=RID_OTHER)
    assert "loi" in out and "Bí mật" not in json.dumps(out, ensure_ascii=False)
    assert RID_OTHER not in ctx.docs
    out = run_tool(ctx, "review_findings", hop_dong=RID_OTHER)
    assert "loi" in out
    out = run_tool(ctx, "contract_clause", dieu="Điều 1", hop_dong=RID_PLAIN)   # của mình nhưng chưa che
    assert "chưa che" in out["loi"]


def test_tool_log_has_no_content(flag_on, hist):
    lines: list[str] = []
    ctx, _ = ctx_for(hist)
    ctx.log = lines.append
    run_tool(ctx, "contract_clause", tu_khoa="tiền đặt cọc")
    assert lines and RID_A not in lines[0] and "đặt cọc" not in lines[0]
    assert C.hash_id(RID_A) in lines[0]


# ── Kiểm câu trích trong câu trả lời ─────────────────────────────────────────
def test_fake_quote_replaced_real_kept(flag_on, hist):
    ctx, _ = ctx_for(hist)
    ans = ('Theo Điều 3: "Trường hợp hợp đồng chấm dứt trước thời hạn vì bất kỳ lý do gì" thì mất cọc. '
           'Hợp đồng còn ghi "Bên B được nuôi thú cưng nhỏ trong căn hộ".')
    fixed, st = C.check_answer(ctx, ans, [], "câu hỏi")
    assert "Bên B được nuôi thú cưng" not in fixed and C.KHONG_CO_CAU in fixed
    assert "vì bất kỳ lý do gì" in fixed
    assert st == {"tong": 2, "co_that": 1, "dien_dat": 0, "da_bo": 1, "bo_qua": 0}


# Các mẫu dưới lấy từ câu trả lời thật của lượt eval 22/12/2026 bị bước kiểm cũ làm hỏng.
def test_paraphrase_of_real_clause_kept_and_marked(flag_on, hist):
    ctx, _ = ctx_for(hist)
    ans = ('- Điều 7 quy định: "Bên A có quyền đơn phương chấm dứt hợp đồng bất cứ lúc nào khi cần sử dụng nhà, chỉ '
           'phải báo trước 03 ngày", trong khi bạn phải báo trước 30 ngày.')
    fixed, st = C.check_answer(ctx, ans, [], "")
    assert st["dien_dat"] == 1 and st["da_bo"] == 0
    assert C.DIEN_DAT_LAI in fixed and "đơn phương chấm dứt" in fixed and '"' not in fixed
    assert C.KHONG_CO_CAU not in fixed
    sai_so = 'Điều 7 quy định: "Bên A được đơn phương chấm dứt hợp đồng bất kỳ lúc nào, chỉ cần báo trước 10 ngày".'
    assert C.check_answer(ctx, sai_so, [], "")[1]["da_bo"] == 1             # đổi số → bịa, không phải diễn đạt lại


@pytest.mark.parametrize("ans", [
    'Ví dụ đề xuất sửa Điều 4:\n> "Bên A được yêu cầu chỉnh sửa tối đa 03 lần, quá số lần này thì trả thêm phí"',
    'Hợp đồng không có quy định về thưởng Tết. Bạn có thể thử các từ ngữ khác (như "thưởng", "tiền thưởng", '
    '"thưởng cuối năm hoặc lương tháng 13").',
    'Theo khoản 1 Điều 113 Bộ luật Lao động 2019: "12 ngày làm việc đối với người làm công việc trong điều kiện '
    'bình thường".',
    'Mức trần: "không được vượt quá 20%/năm của khoản tiền vay" (Điều 468 Bộ luật số 91/2015/QH13).',
    'Bạn hỏi "nếu tôi trả nhà sớm thì có lấy lại được cọc không" — câu trả lời là không.',
    'Theo Điều 98 Bộ luật Lao động 2019, làm thêm ngày thường được trả 150%.\n\nTrích dẫn:\n- "Vào ngày thường, ít '
    'nhất bằng 150%"',
    'Điều 3 Thông tư 10/2020/TT-BLĐTBXH (Nội dung chủ yếu của hợp đồng lao động): "Đối với các chế độ và phúc lợi khác '
    'như thưởng"',
    'Nếu hợp đồng thuê nhà của bạn có điều khoản quy định rõ "trả nhà sớm sẽ mất toàn bộ tiền cọc" thì bạn mất cọc.',
    'Nội dung này thường nằm ở các mục như "Quyền và nghĩa vụ của bên thuê", "Các hành vi bị cấm trong căn hộ".',
])
def test_quotes_not_attributed_to_contract_untouched(flag_on, hist, ans):
    ctx, _ = ctx_for(hist)
    fixed, st = C.check_answer(ctx, ans, [], "")
    assert fixed == ans and st["tong"] == 0 and st["bo_qua"] >= 1


def test_quote_on_next_line_after_contract_cue_checked(flag_on, hist):
    ctx, _ = ctx_for(hist)
    fixed, st = C.check_answer(ctx, 'Điều 3 hợp đồng ghi:\n> "Bên A tặng Bên B một chiếc tủ lạnh mới khi trả nhà"', [], "")
    assert st == {"tong": 1, "co_that": 0, "dien_dat": 0, "da_bo": 1, "bo_qua": 0} and C.KHONG_CO_CAU in fixed


def test_second_quote_in_contract_list_checked(flag_on, hist):
    ctx, _ = ctx_for(hist)
    ans = ('Theo Điều 3 của hợp đồng bạn đã gửi:\n- "Bên B đặt cọc cho Bên A số tiền"\n'
           '- "Bên A hoàn trả gấp đôi tiền cọc nếu Bên A đổi ý"')
    st = C.check_answer(ctx, ans, [], "")[1]
    assert st["tong"] == 2 and st["co_that"] == 1 and st["da_bo"] == 1
    luat = ('Theo Điều 468 Bộ luật Dân sự 2015:\n- "Lãi suất theo thỏa thuận không được vượt quá 20%/năm"\n'
            '- "Mức lãi suất vượt quá lãi suất giới hạn không có hiệu lực"')
    assert C.check_answer(ctx, luat, [], "")[1]["tong"] == 0


def test_quote_pairing_does_not_span_between_quotes():
    ans = 'Bên A gọi là "chủ nhà" theo hợp đồng thuê, còn Điều 3 ghi "Bên B đặt cọc cho Bên A số tiền".'
    assert [q for _, _, q in C.cau_trich(ans)] == ["Bên B đặt cọc cho Bên A số tiền"]
    curly = 'Điều 3: “Bên B đặt cọc cho Bên A số tiền” và "Trường hợp hợp đồng chấm dứt trước thời hạn".'
    assert [q for _, _, q in C.cau_trich(curly)] == ["Bên B đặt cọc cho Bên A số tiền",
                                                     "Trường hợp hợp đồng chấm dứt trước thời hạn"]


def test_quote_from_law_or_question_kept(flag_on, hist):
    ctx, _ = ctx_for(hist)
    passages = [{"noidung": "Đặt cọc là việc một bên giao cho bên kia một khoản tiền"}]
    ans = 'Điều 328 BLDS: “Đặt cọc là việc một bên giao cho bên kia một khoản tiền”. Bạn hỏi "nếu tôi trả nhà sớm thì sao".'
    fixed, st = C.check_answer(ctx, ans, passages, "nếu tôi trả nhà sớm thì sao")
    assert fixed == ans and st["da_bo"] == 0


def test_quote_with_ellipsis_checks_each_part(flag_on, hist):
    ctx, _ = ctx_for(hist)
    ok = 'Điều 3: "Bên B đặt cọc cho Bên A … khi ký hợp đồng"'
    bad = 'Điều 3: "Bên B đặt cọc cho Bên A … và được hoàn lại gấp đôi"'
    assert C.check_answer(ctx, ok, [], "")[1]["da_bo"] == 0
    assert C.check_answer(ctx, bad, [], "")[1]["da_bo"] == 1


def test_no_contract_no_check(flag_on):
    assert C.check_answer(None, '"câu bất kỳ dài hơn mười lăm ký tự"', [], "") == ('"câu bất kỳ dài hơn mười lăm ký tự"', None)


# ── Lượt chat có dùng hợp đồng? ──────────────────────────────────────────────
@pytest.mark.parametrize("prompt,answer,tools,expect", [
    ("Điều 3 nói gì?", "Điều 3 quy định tiền cọc.", {"contract_clause"}, True),
    ("Có vấn đề gì?", "Có một điểm bất lợi.", {"review_findings"}, True),
    ("[CA_NHAN_1] có phải trả phí không?", "Không.", set(), True),
    ("Tôi phải trả gì?", "Bạn trả cho [CA_NHAN_1].", set(), True),
    ("Tiền thuê bao nhiêu?", "Tiền thuê là 7.000.000 đồng mỗi tháng.", set(), True),       # số lấy từ hợp đồng
    ("Câu hỏi", 'Hợp đồng ghi "không được hoàn lại tiền đặt cọc".', set(), True),         # câu trích có thật
    ("Lãi suất tối đa theo luật là bao nhiêu?", "Không quá 20%/năm theo Điều 468.", {"vector_search"}, False),
    ("Thủ tục công chứng thế nào?", "Bạn mang giấy tờ tới văn phòng công chứng.", set(), False),
])
def test_dung_hop_dong(prompt, answer, tools, expect):
    assert C.dung_hop_dong(prompt, answer, tools, [MASKED.text]) is expect


def test_may_remember_general_turn_in_contract_chat(flag_on, hist):
    ctx, _ = ctx_for(hist)
    assert C.may_remember(ctx, "Thủ tục công chứng thế nào?", "Bạn tới văn phòng công chứng.") is True
    ctx.used.add("contract_clause")
    assert C.may_remember(ctx, "Điều 3?", "Điều 3 nói về cọc.") is False


# ── Con trỏ bộ nhớ ───────────────────────────────────────────────────────────
def test_pointer_written_without_contract_values(flag_on):
    mm = make_manager()
    assert C.pointer_after_save(mm, "u1", RID_A, _result(loai_van_ban="Hợp đồng thuê nhà ở [CA_NHAN_1] số 12"),
                                "2026-12-20")
    doc = mm.mongo_col.docs[-1]
    assert doc["fact"] == "Người dùng có một hợp đồng thuê nhà ở, đã rà soát ngày 20/12/2026"
    assert doc["review_id"] == RID_A and doc["mem_type"] == "episodic" and doc["nguon"] == C.POINTER_SOURCE
    assert mm.client.embed_calls == [doc["fact"]]                       # chỉ câu cố định đi qua embedding
    assert mm.client.chat_calls == []                                    # không LLM trích fact


def test_pointer_v2_type_name(flag_on):
    mm = make_manager()
    r = _result(loai_hop_dong={"ma": "vay", "ten": "Hợp đồng vay tiền"})
    assert C.pointer_after_save(mm, "u1", RID_B, r, "2026-12-21")
    assert "hợp đồng vay tiền" in mm.mongo_col.docs[-1]["fact"]


def test_no_pointer_when_memory_off_or_unmasked_or_flag_off(flag_on, monkeypatch):
    mm = make_manager()
    mm.settings_col.insert_one({"user_id": "u1", "mode": "off"})
    assert not C.pointer_after_save(mm, "u1", RID_A, _result(), "2026-12-20")
    mm2 = make_manager()
    assert not C.pointer_after_save(mm2, "u1", RID_A, {"loai_van_ban": "Hợp đồng thuê nhà"}, "2026-12-20")
    monkeypatch.delenv("DOC_REVIEW_CHAT_CONTEXT")
    assert not C.pointer_after_save(mm2, "u1", RID_A, _result(), "2026-12-20")
    assert mm.mongo_col.docs == [] and mm2.mongo_col.docs == []


def test_pointer_deleted_with_review(flag_on):
    mm = make_manager()
    mm.mongo_col.insert_one({"user_id": "u1", "mem_id": "m0", "fact": "Người dùng sống ở Đà Nẵng", "mem_type": "core"})
    C.pointer_after_save(mm, "u1", RID_A, _result(), "2026-12-20")
    C.pointer_after_save(mm, "u1", RID_B, _result(), "2026-12-21")
    C.pointer_after_save(mm, "u2", RID_OTHER, _result(), "2026-12-21")
    assert C.pointer_delete(mm, "u1", RID_A) == 1
    assert {d.get("review_id") for d in mm.mongo_col.docs} == {None, RID_B, RID_OTHER}
    assert C.pointer_delete(mm, "u1", None) == 1                          # xoá hết: chỉ con trỏ của u1
    assert [d["mem_id"] for d in mm.mongo_col.docs if d["user_id"] == "u1"] == ["m0"]
    assert any(d.get("review_id") == RID_OTHER for d in mm.mongo_col.docs)


def test_pointer_retrieved_with_review_id_and_not_merged(flag_on):
    mm = make_manager()
    C.pointer_after_save(mm, "u1", RID_A, _result(), "2026-12-20")
    got = mm.retrieve_memories("u1", "hợp đồng thuê nhà của tôi", top_k=5)
    assert any(m.get("review_id") == RID_A for m in got)
    emb = mm._embed("Người dùng có một hợp đồng thuê nhà ở")
    assert mm._search_similar("u1", emb) == []                           # LLM gộp/xoá fact không thấy con trỏ


# ── Agent: tool thêm, không vào passages ──────────────────────────────────────
def test_agent_runs_contract_tools_and_keeps_them_out_of_passages(flag_on, hist, fake_retriever, fake_mysql,
                                                                   scripted_client):
    ctx, _ = ctx_for(hist)
    client = scripted_client([
        assistant(tool_calls=[tool_call("contract_clause", {"dieu": "Điều 3"})]),
        assistant('Theo Điều 3: "không được hoàn lại tiền đặt cọc".'),
    ])
    out = A.run_agentic_rag_sync(openai_client=client, retriever=fake_retriever, neo4j_driver=FakeNeo4jDriver(),
                                 user_prompt="Trả nhà sớm có mất cọc không?", history=[],
                                 system_prompt_extra=ctx.context(), extra_tools=ctx.tools(), tool_executor=ctx)
    assert out["passage_hits"] == []
    req0 = client.requests[0]
    names = [t["function"]["name"] for t in req0["tools"]]
    assert names[:len(A.RAG_AGENT_TOOLS)] == [t["function"]["name"] for t in A.RAG_AGENT_TOOLS]
    assert set(C.TOOL_NAMES) <= set(names)
    assert ctx.tag in req0["messages"][0]["content"]
    tool_msg = next(m for m in client.requests[1]["messages"] if m["role"] == "tool")
    assert "Tiền đặt cọc" in tool_msg["content"]
    assert ctx.used == {"contract_clause"}


def test_agent_pointer_turn_finds_then_reads(flag_on, hist, fake_retriever, fake_mysql, scripted_client):
    """Lượt chỉ có con trỏ bộ nhớ: tìm hợp đồng rồi đọc Điều trong CÙNG lượt (danh sách tool cố định từ đầu lượt)."""
    ctx = C.from_pointer(hist, "u1", [{"review_id": RID_A}])
    client = scripted_client([
        assistant(tool_calls=[tool_call("find_my_contract", {"loai": "thuê nhà"})]),
        assistant(tool_calls=[tool_call("contract_clause", {"dieu": "Điều 3", "hop_dong": RID_A})]),
        assistant("Theo Điều 3 …"),
    ])
    A.run_agentic_rag_sync(openai_client=client, retriever=fake_retriever, neo4j_driver=FakeNeo4jDriver(),
                           user_prompt="Hợp đồng thuê nhà hôm trước có cho nuôi thú cưng không?", history=[],
                           extra_tools=ctx.tools(), tool_executor=ctx)
    assert "contract_clause" in [t["function"]["name"] for t in client.requests[1]["tools"]]
    tool_msg = [m for m in client.requests[2]["messages"] if m["role"] == "tool"][-1]
    assert "Tiền đặt cọc" in tool_msg["content"] and ctx.newly_attached == [RID_A]


def test_agent_without_ctx_unchanged(fake_retriever, fake_mysql, scripted_client):
    client = scripted_client([assistant("Chào bạn")])
    A.run_agentic_rag_sync(openai_client=client, retriever=fake_retriever, neo4j_driver=FakeNeo4jDriver(),
                           user_prompt="xin chào", history=[])
    assert client.requests[0]["tools"] == A.RAG_AGENT_TOOLS


# ── Spy: câu hỏi có tên một bên → payload LLM chỉ có nhãn ─────────────────────
def test_spy_payload_has_only_labels(flag_on, hist, fake_retriever, fake_mysql, scripted_client):
    ten_ben_a = next(v for k, v in MASKED.mapping.items() if k.startswith("[CA_NHAN_"))
    hoi = f"{ten_ben_a.upper()} có được giữ tiền cọc của tôi không? Gọi {ten_ben_a} theo số nào?"
    prompt = C.che_cau_hoi(hoi, MASKED.mapping)          # trình duyệt che trước khi gửi
    ctx, _ = ctx_for(hist)
    client = scripted_client([
        assistant(tool_calls=[tool_call("contract_clause", {"tu_khoa": "điện thoại"})]),
        assistant("Theo Điều 3, tiền cọc không được hoàn lại khi chấm dứt trước hạn."),
    ])
    A.run_agentic_rag_sync(openai_client=client, retriever=fake_retriever, neo4j_driver=FakeNeo4jDriver(),
                           user_prompt=prompt, history=[], system_prompt_extra=ctx.context(),
                           extra_tools=ctx.tools(), tool_executor=ctx)
    payload = json.dumps(client.requests, ensure_ascii=False, default=str)
    assert not pii.leaked(payload, MASKED.mapping.values())
    assert "[CA_NHAN_" in payload


def test_che_cau_hoi():
    m = {"[CA_NHAN_1]": "Đỗ Văn Khoa", "[SDT_1]": "0905000333", "[CA_NHAN_2]": "Khoa"}
    assert C.che_cau_hoi("ông đỗ văn khoa, sđt 0905000333", m) == "ông [CA_NHAN_1], sđt [SDT_1]"
    assert C.che_cau_hoi("số 0912345678 không có trong bảng", m) == "số 0912345678 không có trong bảng"
    assert C.che_cau_hoi("củ Khoai của Khoa", m) == "củ Khoai của [CA_NHAN_2]"


# ── Nối dây trong rag_api.py (kiểm bằng AST: import rag_api sẽ kết nối DB) ───────
SRC = (ROOT / "rag_api.py").read_text(encoding="utf-8")
TREE = ast.parse(SRC)


def _fn(name):
    return next(n for n in ast.walk(TREE) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name)


def _src(name):
    return ast.get_source_segment(SRC, _fn(name))


@pytest.mark.parametrize("ep", ["_rag_chat", "rag_stream"])
def test_endpoints_wired(ep):
    s = _src(ep)
    assert "_chat_contract(req, uid)" in s                       # kiểm chủ sở hữu mỗi lượt
    assert "tool_executor=ctx" in s and "extra_tools=ctx.tools() if ctx else None" in s
    assert "and ctx is None" in s and "_chat_has_contract_marks(req)" in s    # tắt semantic cache
    assert s.count("_schedule_memory_update(") == s.count("_chat_may_remember(")   # mọi chỗ ghi nhớ đều qua tiêu chí
    assert "_chat_contract_check(" in s


def test_stream_checks_owner_before_streaming():
    s = _src("rag_stream")
    assert s.index("_chat_contract(req, uid)") < s.index("def event_stream")


def test_review_save_and_delete_manage_pointer():
    assert "_review_pointer_after_save(owner, rid, result)" in _src("review_analyze")
    assert "_review_pointer_after_save(owner, rid, result)" in _src("_review_analyze_v2")
    assert "_review_pointer_delete(owner, rid)" in _src("review_history_delete")
    assert "_review_pointer_delete(owner, None)" in _src("review_history_delete_all")


def test_chat_contract_wrapper_checks_flag_first():
    s = _src("_chat_contract")
    assert s.index("review_flags.on(review_flags.CHAT_CONTEXT)") < s.index("_get_review_history()")


# ── v1 + che dữ liệu: bảng ánh xạ chỉ trả cho trình duyệt khi được yêu cầu ─────
def _inner(client, search, text, **kw):
    yield {"type": "status", "stage": "analyze"}
    yield {"type": "result", "tom_tat": text[:40]}


def test_v1_result_mapping_only_when_asked():
    from services.contract_review import v1_pii
    plain = [e for e in v1_pii.review_events(_inner, None, None, RAW) if e["type"] == "result"][0]
    assert "anh_xa" not in plain
    got = [e for e in v1_pii.review_events(_inner, None, None, RAW, tra_anh_xa=True) if e["type"] == "result"][0]
    assert got["anh_xa"] == MASKED.mapping
