"""Quy định "trừ trường hợp có thoả thuận khác": khác quy định đó không phải trái luật (services/contract_review/rules/mac_dinh.py). Không gọi mô hình."""
import json
from pathlib import Path

import pytest

from services import doc_review as dr
from services.contract_review.rules import mac_dinh as MD
from services.contract_review.rules import parse as Pa
from tests.conftest import ScriptedChatClient, assistant


def D(so, noidung, bo="Bộ luật số 91/2015/QH13", **kw):
    return {"mapc": f"M{so}", "ten": f"Điều {so}", "vbqppl": f"(Điều {so} {bo})", "noidung": noidung, "score": .9, "source": "phapdien", **kw}


D328 = D(328, "1. Đặt cọc là việc một bên giao cho bên kia một khoản tiền để bảo đảm giao kết hoặc thực hiện hợp đồng.\n2. Trường hợp hợp đồng được giao kết, thực "
              "hiện thì tài sản đặt cọc được trả lại cho bên đặt cọc hoặc được trừ để thực hiện nghĩa vụ trả tiền; nếu bên đặt cọc từ chối việc giao kết, thực hiện hợp "
              "đồng thì tài sản đặt cọc thuộc về bên nhận đặt cọc; nếu bên nhận đặt cọc từ chối việc giao kết, thực hiện hợp đồng thì phải trả cho bên đặt cọc tài sản "
              "đặt cọc và một khoản tiền tương đương giá trị tài sản đặt cọc, trừ trường hợp có thoả thuận khác.")
T328 = "nếu bên nhận đặt cọc từ chối việc giao kết, thực hiện hợp đồng thì phải trả cho bên đặt cọc tài sản đặt cọc và một khoản tiền tương đương giá trị tài sản đặt cọc"
D466 = D(466, "5. Trường hợp vay có lãi mà khi đến hạn bên vay không trả hoặc trả không đầy đủ thì bên cho vay có quyền yêu cầu trả lãi như sau:\na) Lãi trên nợ gốc theo lãi "
              "suất thỏa thuận trong hợp đồng; trường hợp chậm trả thì còn phải trả lãi theo mức lãi suất quy định tại khoản 2 Điều 468 của Bộ luật này;\nb) Lãi trên nợ gốc "
              "quá hạn chưa trả bằng 150% lãi suất vay theo hợp đồng tương ứng với thời gian chậm trả, trừ trường hợp có thoả thuận khác.")
T466A, T466B = "trường hợp chậm trả thì còn phải trả lãi theo mức lãi suất quy định tại khoản 2 Điều 468", "Lãi trên nợ gốc quá hạn chưa trả bằng 150% lãi suất vay theo hợp đồng"
D468 = D(468, "1. Lãi suất vay do các bên thỏa thuận. Trường hợp các bên có thỏa thuận về lãi suất thì lãi suất theo thỏa thuận không được vượt quá 20%/năm của khoản tiền vay, "
              "trừ trường hợp luật khác có liên quan quy định khác.")
T468 = "lãi suất theo thỏa thuận không được vượt quá 20%/năm của khoản tiền vay"


@pytest.mark.parametrize("cau", [
    "Bên thuê chịu chi phí, trừ trường hợp có thoả thuận khác.",
    "Trừ trường hợp các bên có thỏa thuận khác hoặc pháp luật có quy định khác, bên bán chịu chi phí vận chuyển.",
    "Nếu các bên không có thoả thuận khác thì trả tại nơi cư trú của bên có quyền.",
    "Bên thuê không được cho thuê lại, trừ khi hai bên có thỏa thuận khác.",
])
def test_default_rules_are_recognised(cau):
    assert MD.la_mac_dinh(cau)


@pytest.mark.parametrize("cau", [
    "Mức phạt không quá 8% giá trị phần nghĩa vụ bị vi phạm.",
    "Lãi suất không được vượt quá 20%/năm, trừ trường hợp luật khác có liên quan quy định khác.",
    "Trừ trường hợp có thoả thuận khác, thời hạn đại lý chỉ chấm dứt sau một thời gian hợp lý nhưng không sớm hơn sáu mươi ngày.",
    "Tiền lương trả theo tháng, trừ trường hợp có thỏa thuận khác có lợi hơn cho người lao động.",
    "Các bên có thể thoả thuận khác về nơi giao hàng không trái pháp luật.",
])
def test_mandatory_or_limited_rules_are_not_default(cau):
    assert not MD.la_mac_dinh(cau)


def test_quote_is_widened_to_the_sentence_with_the_exception():
    c = MD.cau_mac_dinh(T328, D328["noidung"])
    assert c.startswith("Trường hợp hợp đồng được giao kết") and c.endswith("trừ trường hợp có thoả thuận khác.") and c in D328["noidung"]
    assert MD.cau_mac_dinh(T466B, D466["noidung"]) and MD.cau_mac_dinh(T466A, D466["noidung"]) is None           # hai điểm của cùng một khoản
    assert MD.cau_mac_dinh("một đoạn không có trong điều luật này đâu", D328["noidung"]) is None


def test_exception_in_one_sentence_does_not_cover_the_next():
    nd = "1. Bên bán chịu chi phí vận chuyển, trừ trường hợp có thoả thuận khác. Bên bán phải cung cấp thông tin cần thiết về tài sản mua bán."
    assert MD.cau_mac_dinh("Bên bán chịu chi phí vận chuyển", nd)
    assert MD.cau_mac_dinh("Bên bán phải cung cấp thông tin cần thiết về tài sản mua bán", nd) is None


@pytest.mark.parametrize("cited, van_de, giu", [
    ([(D328, T328)], "Trái quy định về đặt cọc", False),
    ([(D466, T466B)], "Trái quy định", True),                                                     # về lãi: trần lãi có thể ở văn bản khác
    ([(D468, T468)], "Lãi cao", True),
    ([(D328, T328), (D468, T468)], "Trái quy định", True),                                      # còn một căn cứ bắt buộc
    ([(D466, T466A + " … " + T466B)], "Trái quy định", True),                                    # trích cả phần không cho thoả thuận khác
    ([(D328, "")], "Trái quy định về đặt cọc", True),                                             # không có đoạn trích đã kiểm
    ([(D466, T466B)], "Lãi quá hạn 24%/năm vượt mức 20%/năm", True),                             # có thể dựa vào trần lãi mà không dẫn ra
    ([(D466, T466B)], "Thoả thuận này thuộc điều cấm của luật", True),
])
def test_only_pure_default_violations_are_lowered(cited, van_de, giu):
    assert (MD.xet(cited, "", van_de, "") is None) is giu


CAU_LAI = "Nợ gốc quá hạn chưa trả chịu lãi 40%/năm cho tới khi trả xong."


@pytest.mark.parametrize("cau, van_de, giai_thich", [
    (CAU_LAI, "Lãi quá hạn 40%/năm, cao hơn 20%/năm", "Trái quy định [1]."),
    (CAU_LAI, "Mức lãi quá hạn 40%/năm là quá cao", "Trái quy định [1]."),
    (CAU_LAI, "Lãi quá hạn 40%/năm quá mức pháp luật cho phép", "Trái quy định [1]."),
    (CAU_LAI, "Lãi quá hạn không nằm trong giới hạn của luật", "Trái quy định [1]."),
    (CAU_LAI, "Trái quy định về trả nợ", "Trái quy định [1]."),                                    # chỉ câu hợp đồng nói tới lãi
    ("Trả chậm thì mỗi năm chịu thêm 40% số nợ.", "Trái quy định về trả nợ", "Trái quy định [1]."),   # chỉ câu luật nói tới lãi
])
def test_overdue_interest_is_never_lowered(cau, van_de, giai_thich):
    assert not any("vượt" in x for x in (cau, van_de, giai_thich))
    assert MD.ap([(D466, T466B)], cau, van_de, giai_thich, "Sửa lại [1].", "nguoi_dung") is None


@pytest.mark.parametrize("trich_hd, van_de, giai_thich", [
    ("Bên B trả thêm 3%/tháng.", "Trái quy định", ""), ("Trả chậm thì tính tiền lời.", "Trái quy định", ""), ("", "Trái quy định", "Đây là khoản lãi [1]."),
    ("", "Trái quy định về la\u0303i", ""),                                                         # chữ có dấu tách rời (NFD)
])
def test_interest_anywhere_keeps_illegal_even_when_the_cited_rule_is_not_about_interest(trich_hd, van_de, giai_thich):
    assert MD.xet([(D328, T328)], trich_hd, van_de, giai_thich) is None


@pytest.mark.parametrize("noi", ["cao hơn mức quy định", "quá mức", "quá cao", "ngoài giới hạn", "thấp hơn luật định", "chưa đạt mức luật định", "không đủ mức", "dưới mức quy định",
                                 "ít nhất 30 ngày", "tối thiểu", "quá 8% giá trị hợp đồng"])
def test_talk_of_a_level_keeps_illegal_in_every_place(noi):
    c = [(D328, T328)]
    assert MD.xet(c, "", "Trái quy định", "") and [MD.xet(c, noi, "Trái quy định", ""), MD.xet(c, "", noi, ""), MD.xet(c, "", "Trái quy định", noi)] == [None] * 3


def test_overdue_is_not_mistaken_for_a_level():
    assert MD.xet([(D328, T328)], "Quá hạn ký hợp đồng thì Bên B chỉ trả lại tiền đặt cọc.", "Trái quy định", "")


def test_web_source_repeating_the_same_article_adds_nothing_but_another_article_does():
    web = lambda ten, nd: {"mapc": "web:1", "ten": ten, "noidung": nd, "source": "web", "trust_level": "high"}  # noqa: E731
    t = "bên nhận cọc phải trả gấp đôi theo Điều 328 Bộ luật Dân sự"
    assert MD.xet([(D328, T328), (web("Phạt cọc", t), t)], "", "Trái quy định", "")
    t2 = "theo Điều 328 và Điều 123 thì thoả thuận này vô hiệu"
    assert MD.xet([(D328, T328), (web("Phạt cọc", t2), t2)], "", "Trái quy định", "") is None
    assert MD.xet([(web("Phạt cọc", D328["noidung"]), T328)], "", "Trái quy định", "") is None        # chỉ có web: không đủ để hạ


# ── trong luồng rà soát ───────────────────────────────────────────────────────
CAU = "Nếu Bên B từ chối bán thì Bên B chỉ trả lại tiền đặt cọc, không phải trả thêm khoản nào."
VB = ("HỢP ĐỒNG ĐẶT CỌC\nBÊN ĐẶT CỌC (Bên A): Bà Trần Thị Bưởi.\nBÊN NHẬN ĐẶT CỌC (Bên B): Ông Lê Văn Cam.\nĐiều 4. Xử lý tiền cọc\n"
      f"Nếu Bên A từ chối mua thì mất toàn bộ tiền đặt cọc. {CAU}\n")
BEN = {"nguoi_dung": ["Bên đặt cọc", "Bên A"], "ben_kia": ["Bên nhận đặt cọc", "Bên B"]}


def _chay(monkeypatch, luat, trich, *, bat=True, ben="Bên A", goc="Trái với quy định về đặt cọc", cau=CAU):
    monkeypatch.setattr(dr, "WEB_MODE", "off")
    monkeypatch.setenv("DOC_REVIEW_RULES", "1" if bat else "0")
    j = lambda o: assistant(json.dumps(o, ensure_ascii=False))  # noqa: E731
    c = ScriptedChatClient([
        j({"loai_van_ban": "Hợp đồng đặt cọc", "tom_tat": "x", "rui_ro": [{"dieu_khoan": "Điều 4", "trich_dan": cau, "van_de": goc, "muc_do": "cao", "truy_van": "đặt cọc",
                                                                          "ben_bi_bat_loi": ben}]}),
        j({"ket_luan": [{"id": 0, "danh_gia": "vi_pham", "muc_do": "cao", "can_cu": [{"ma": "N1", "trich": trich}], "giai_thich": "Điều khoản này trái quy định [1].",
                         "khuyen_nghi": "Sửa vì trái luật [1]."}]})])
    return list(dr.review_events(c, lambda q: [luat], VB, source={"type": "text"}, ben_nguoi_dung=BEN))[-1]


def test_deposit_clause_is_disadvantage_not_illegal(monkeypatch):
    r = _chay(monkeypatch, D328, T328)
    [f] = r["canh_bao"]
    chu = f"{f['van_de']} {f['giai_thich']} {f['khuyen_nghi']}"
    assert f["danh_gia"] == "rui_ro" and f["ben_bi_bat_loi"] == "nguoi_dung" and "bất lợi cho bạn" in f["van_de"]
    assert "Riêng quy định này cho phép hai bên thoả thuận khác" in chu and "không trái luật" not in chu
    assert "trái quy định" not in chu and "trái với" not in chu and "vì trái luật" not in chu
    assert r["passages"][f["can_cu"][0]["p"]]["mapc"] == "M328" and f["can_cu"][0]["trich"].endswith("trừ trường hợp có thoả thuận khác.")


def test_mandatory_rule_stays_illegal_and_flag_off_is_unchanged(monkeypatch):
    [f] = _chay(monkeypatch, D468, T468, goc="Lãi 30%/năm", cau="Lãi suất 30%/năm")["canh_bao"]
    assert f["danh_gia"] == "vi_pham" and f["giai_thich"] == "Điều khoản này trái quy định [1]."
    [f] = _chay(monkeypatch, D328, T328, bat=False)["canh_bao"]
    assert f["danh_gia"] == "vi_pham"


def test_overdue_interest_stays_illegal_in_the_review_flow(monkeypatch):
    [f] = _chay(monkeypatch, D466, T466B, goc="Lãi quá hạn 40%/năm, cao hơn 20%/năm", cau=CAU)["canh_bao"]
    assert f["danh_gia"] == "vi_pham" and f["van_de"] == "Lãi quá hạn 40%/năm, cao hơn 20%/năm" and f["giai_thich"] == "Điều khoản này trái quy định [1]."


def test_lowered_finding_against_the_other_side_is_hidden_like_any_disadvantage(monkeypatch):
    assert _chay(monkeypatch, D328, T328, ben="Bên B")["canh_bao"] == []


# ── bộ đọc câu đặt cọc: vế phủ định ───────────────────────────────────────────
@pytest.mark.parametrize("s, v", [
    (CAU, 0),
    ("Nếu Bên B từ chối bán thì Bên B trả lại tiền đặt cọc và không chịu phạt.", 0),
    ("Nếu Bên B từ chối bán thì chỉ trả lại tiền đặt cọc, không phải trả gấp đôi.", 0),              # trước đây đọc thành đúng mặc định
    ("Nếu Bên B từ chối bán thì chỉ trả lại tiền đặt cọc, không phải trả khoản tiền tương đương tiền đặt cọc.", 0),
    ("Nếu Bên B từ chối bán thì trả lại cọc và một khoản tương đương tiền cọc, không phải bồi thường thêm.", 1),
])
def test_negated_extra_payment_is_read_as_none(s, v):
    assert Pa.coc_ben_nhan(s).them == v


def test_negation_does_not_hide_a_real_penalty():
    assert Pa.coc_ben_nhan("Nếu Bên B từ chối bán thì trả lại tiền cọc, không phải trả thêm lãi nhưng phải phạt thêm 5.000.000 đồng.") is None
    assert Pa.coc_ben_dat("Nếu Bên A từ chối mua thì mất tiền cọc và không phải trả thêm khoản nào.").them == 0
    assert Pa.coc_ben_dat("Nếu Bên A từ chối mua thì mất tiền cọc và phải trả thêm 5.000.000 đồng.").them is None
