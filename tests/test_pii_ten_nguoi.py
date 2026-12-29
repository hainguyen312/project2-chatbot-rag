"""Che tên người sau mọi nhãn chỉ người (services/contract_review/pii.py). Tên, số đều là giả."""
import time
import unicodedata

import pytest

from evaluation import eval_che_ten as E
from services import doc_review as dr
from services.contract_review import pii
from tests.test_drafting_nhap_tep import v2

TEN = "Trần Thế Thắm"
NHAN = ["Ông:", "Bà:", "Ông/Bà:", "Ông (Bà):", "Đại diện:", "Người đại diện:", "Người đại diện theo pháp luật:", "Bên A:", "Tên tôi là", "Tôi là", "Người liên hệ:",
        "Người nhận:", "Chủ tài khoản:", "Người làm chứng:", "em", "cô", "cháu nội là:", "con trai là", "Chức vụ: Giám đốc -", "Ông", "Bà", "Ông/bà", "Họ và tên:",
        "Đại diện: Ông", "BÊN A (Bên thuê):", "vợ là bà"]


@pytest.mark.parametrize("nhan", NHAN)
def test_name_after_every_label_in_every_form(nhan):
    cau = f"{nhan} {TEN} cam kết trả đủ."
    dang = {"thường": cau, "nhiều cách": f"{nhan}     {TEN} cam kết.", "hoa": f"{nhan.upper()} {TEN.upper()}", "không dấu": pii._bo_dau(cau),
            "NFD": unicodedata.normalize("NFD", cau), "chấm": f"{nhan} ........ {TEN} ........", "dấu cách cứng": f"{nhan}\xa0{TEN} cam kết"}
    if nhan.endswith(":"):
        dang |= {"xuống dòng": f"{nhan}\n{TEN}\nĐiều 1.", "không hai chấm": f"{nhan[:-1]} {TEN} cam kết"}
    for k, chu in dang.items():
        m = pii.mask(chu)
        assert m.summary() == {"CA_NHAN": 1}, (k, m.text)
        (a, b, *_), = m.spans
        assert pii._bo_dau(unicodedata.normalize("NFC", chu[a:b])).casefold() == "tran the tham", (k, chu[a:b])      # che đúng tên, không lấn chữ bên cạnh


def test_name_found_once_is_masked_everywhere():
    m = pii.mask(f"Đại diện: {TEN}.\nĐiều 1. TRẦN THẾ THẮM giao nhà. Em Thắm, chú Thắm, cô Thế Thắm và bà THẮM có mặt.\nTài khoản TRAN THE THAM.")
    assert m.text.count("[CA_NHAN_1]") == 7 and len(m.mapping) == 1 and pii.leaked(m.text, ["Thắm", "Tham"]) == []


def test_two_people_with_the_same_given_name():
    m = pii.mask("Bên A: Trần Thắm. Bên B: Lê Thắm. Bà Thắm giao nhà.")
    assert m.text == "Bên A: [CA_NHAN_1]. Bên B: [CA_NHAN_2]. Bà [CA_NHAN_3] giao nhà." and m.mapping["[CA_NHAN_3]"] == "Thắm"


def test_word_table_and_signature_block():
    bang = "Họ và tên\nNăm sinh\nCCCD\nLê Hữu Quyến\n1971\n001071000001\nMai Thị Lụa\n1975\n001075000002\n"
    ky = "BÊN A                  BÊN B\n(Ký, ghi rõ họ tên)    (Ký, ghi rõ họ tên)\n\nLê Hữu Quyến           Mai Thị Lụa"
    for t in (bang, ky, " ".join(ky.split(" ")), dr._normalize(ky)):
        m = pii.mask(t)
        assert m.summary()["CA_NHAN"] == 2 and pii.leaked(m.text, ["Quyến", "Lụa"]) == [], m.text


@pytest.mark.parametrize("cau", [
    "Đại diện: Giám đốc", "Tôi là chủ sở hữu.", "TÔI LÀ CHỦ SỞ HỮU", "Đại diện: Phó Chủ Tịch Hội Đồng Quản Trị", "BÊN A: BÊN CHO THUÊ", "ĐIỀU 4. QUYỀN VÀ NGHĨA VỤ CỦA CÁC BÊN",
    "PHẠM VI CÔNG VIỆC", "Phạm Vi Công Việc", "Người nhận: Đà Nẵng", "Theo Bộ luật Dân sự 2015.", "TUYÊN BỐ CHẾT\nĐiều 1. Khi một bên chết, hợp đồng chấm dứt.",
    "PHÂN BỐ DÂN CƯ", "CÔNG CỤ TÀI CHÍNH", "HỢP ĐỒNG THI CÔNG SỬA CHỮA NHÀ", "1. Chi Cục trưởng ký.", "Trường THPT Lê Hồng Phong", "số 5 Hai Bà Trưng", "tỉnh Bà Rịa - Vũng Tàu",
    "(Ký, ghi rõ họ tên)\nPHỤ LỤC HỢP ĐỒNG\nDANH MỤC TÀI SẢN", "Người bán nhận tiền: BLDS Điều 357", "Họ và tên: ……………\nÔng/Bà: ……………",
])
def test_not_a_person(cau):
    assert pii.mask(cau).text == cau


def test_a_known_given_name_does_not_eat_verbs():
    m = pii.mask("Bên A: Lê Thị Thu. Hằng tháng bà thu tiền nhà, anh thanh toán phần còn lại. Bà Thu ký.")
    assert m.text == "Bên A: [CA_NHAN_1]. Hằng tháng bà thu tiền nhà, anh thanh toán phần còn lại. Bà [CA_NHAN_1] ký."


def test_offsets_point_to_the_original_even_when_nfd_or_collapsed():
    goc = unicodedata.normalize("NFD", "Đại diện:" + " " * 80 + "Trần Thế Thắm") + "\n\n\n\n\n\n\n" + "Ông Lê\u200b Hữu Quyến ký, CCCD 001071000001."
    m = pii.mask(goc)
    assert [unicodedata.normalize("NFC", goc[a:b]).replace("\u200b", "") for a, b, *_ in m.spans] == ["Trần Thế Thắm", "Lê Hữu Quyến", "001071000001"]
    assert all(m.text[c:d] == nhan for _, _, c, d, nhan in m.spans) and m.text.endswith(".") and " " * 80 in m.text


def test_company_keeps_its_own_label():
    m = pii.mask("BÊN A: CÔNG TY TNHH MẪU AN\nĐại diện: Trần Thế Thắm - Giám đốc")
    assert m.text == "BÊN A: [DOANH_NGHIEP_1]\nĐại diện: [CA_NHAN_1] - Giám đốc"


@pytest.mark.parametrize("chu", ["Đại diện" + " " * 40000, "Bên A: " + "… " * 10000, "Ông Trần " * 3000, "." * 40000, "\n" * 40000 + "Ông", "BÊN A " * 4000], ids=range(6))
def test_long_repeated_input_stays_fast(chu):
    dau = time.perf_counter()
    pii.mask(chu)
    assert time.perf_counter() - dau < 5


def test_both_flows_use_the_same_masking(capsys):
    from services.drafting import nhap_tep
    chu = f"GIẤY VAY TIỀN\nTôi tên là: {TEN}\nNgười cho vay: Lò Thị Na\n" + "Hai bên thống nhất.\n" * 15
    assert v2._mask(chu)[2].text == pii.mask(dr._normalize(chu)).text and not hasattr(nhap_tep, "ten_them")
    assert TEN not in capsys.readouterr().out


def test_tuning_sentences():
    kq = E.chay(pii, "chinh")
    assert kq["lot"] == [] and kq["nham"] == [] and kq["nham_o_cau_co_ten"] == []
