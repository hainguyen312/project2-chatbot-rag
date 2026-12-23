"""Mẫu văn bản (types/*.yaml, phần thẻ điền và điều khoản): khai báo sai thì lỗi lúc nạp; GET /drafting/types/{ma}.

Dựng mọi tổ hợp biến thể và ví dụ tính tay nằm ở frontend/tests/draft-template.test.ts, chạy trên đúng khai báo mà API trả
(frontend/tests/fixtures/draft-vay.json; test dưới giữ hai bên khớp nhau).
"""
from __future__ import annotations

import ast
import copy
import json
import os
import re
from pathlib import Path

import pytest
import yaml
from fastapi import HTTPException

from services import drafting
from services.contract_review.rules import engine
from services.drafting import flags
from services.drafting import types as T

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "frontend/tests/fixtures/draft-vay.json"
GOC = yaml.safe_load((ROOT / "services/drafting/types/vay.yaml").read_text(encoding="utf-8"))
NO = yaml.safe_load((ROOT / "services/drafting/types/xac_nhan_no.yaml").read_text(encoding="utf-8"))


def _bat(monkeypatch, loai="vay", nhap="1"):
    for k, v in ((flags.DRAFTING, "1"), (flags.TYPES, loai), (flags.ALLOW_NHAP, nhap)):
        monkeypatch.setenv(k, v)


def _truong(d, ma):
    return next(t for t in d["truong"] if t["id"] == ma)


def _sua(f):
    d = copy.deepcopy(GOC)
    f(d)
    return d


@pytest.mark.parametrize("loi, sua", [
    ("phải có can_cu", lambda d: d.update(can_cu=None)),
    ("thiếu so_hieu", lambda d: d["can_cu"][0].pop("mapc")),
    ("trường không khai", lambda d: d["dieu_khoan"][0]["khoan"][0].update(noi_dung="Vay {tien_la}.")),
    ("định dạng lạ", lambda d: d["dieu_khoan"][0]["khoan"][0].update(noi_dung="Vay {so_tien|viet_hoa}.")),
    ("ngoặc nhọn thừa", lambda d: d["dieu_khoan"][0]["khoan"][0].update(noi_dung="Vay {so_tien.")),
    ("dẫn tới Điều không có", lambda d: d["dieu_khoan"][8]["khoan"][0].update(noi_dung="Theo Điều 10.")),
    ("khi chỉ có", lambda d: d["dieu_khoan"][0]["khoan"][1].update(khi={"eval": ["1"]})),
    ("không có lựa chọn", lambda d: d["dieu_khoan"][0]["khoan"][1].update(khi={"bang": {"co_lai": "chac_la_co"}})),
    ("khi dùng trường không khai", lambda d: _truong(d, "so_tien").update(khi={"co": ["ngay_giao"]})),      # ô đứng sau
    ("tran_tu_rule không tồn tại", lambda d: _truong(d, "lai_suat").update(tran_tu_rule="KHONG_CO")),
    ("khoá lạ", lambda d: _truong(d, "so_tien").update(tran=30)),
    ("trùng mã khoản", lambda d: d["dieu_khoan"][0]["khoan"][0].update(id="1c")),
])
def test_bad_template_fails_at_load(loi, sua):
    with pytest.raises(T.KhaiBaoLoi, match=loi):
        T.doc_loai(_sua(sua))


def test_ceiling_comes_from_the_rule_file(monkeypatch):
    rule = next(r for r in engine.load()[0] if r["id"] == "LAI_SUAT_VAY_TRAN")
    lai = _truong(T.LOAI["vay"].xuat(), "lai_suat")
    assert lai["tran"] == {"nguong": rule["nguong"], "don_vi": "%/năm", "can_cu": "Điều 468 khoản 1 Bộ luật Dân sự 2015"}
    monkeypatch.setitem(rule, "nguong", 15)
    assert _truong(T.LOAI["vay"].xuat(), "lai_suat")["tran"]["nguong"] == 15
    assert "20%" not in (ROOT / "services/drafting/types/vay.yaml").read_text(encoding="utf-8")


def test_law_references_exist_in_the_store():
    kho = ROOT / "law-crawler/phap-dien/demuc"
    ten = {"91/2015/QH13": "eb0e4753-243e-4344-90e6-70aaf5188a6d.html", "92/2015/QH13": "2a0ee4ce-22b7-4228-902b-c91c426ec79f.html"}
    if not all((kho / f).exists() for f in ten.values()):
        pytest.skip("không có kho Pháp Điển trong môi trường này")
    chu = {k: (kho / f).read_text(encoding="utf-8") for k, f in ten.items()}
    for c in GOC["can_cu"] + NO["can_cu"]:
        s = chu[c["so_hieu"]]
        i = s.find(c["mapc"])                             # bản kho cũ: name='…', bản mới: id="…"
        assert i > 0 and f"LQ.{c['dieu']}. " in s[i:i + 400], c


@pytest.mark.parametrize("ma, file", [("vay", FIXTURE), ("xac_nhan_no", FIXTURE.with_name("draft-xac-nhan-no.json"))])
def test_fixture_for_frontend_matches_the_api(ma, file):
    """Lệch thì chạy: DRAFTING_FIXTURE=1 python -m pytest tests/test_drafting_mau.py"""
    moi = json.dumps(T.LOAI[ma].xuat(), ensure_ascii=False, indent=1) + "\n"
    if os.getenv("DRAFTING_FIXTURE") == "1":
        file.write_text(moi, encoding="utf-8", newline="\n")
    assert file.read_text(encoding="utf-8") == moi


@pytest.mark.parametrize("loi, sua", [
    ("tinh phải là hiệu", lambda d: _truong(d, "da_tra").update(tinh={"hieu": ["goc_ban_dau", "lai_con_no"]})),      # ô đứng sau
    ("tinh phải là hiệu", lambda d: _truong(d, "da_tra").update(tinh={"tong": ["goc_ban_dau", "so_tien"]})),
    ("tinh phải là hiệu", lambda d: _truong(d, "da_tra").update(bat_buoc=True)),
    ("khong_qua phải là", lambda d: _truong(d, "so_tien").update(khong_qua="ngay_ky")),
    ("chi_nhan_ngay sai", lambda d: _truong(d, "ngay_ky").update(chi_nhan_ngay="hom_qua")),
    ("toi_thieu chỉ cho", lambda d: _truong(d, "so_tien").update(toi_thieu=2)),
    ("đúng một trong", lambda d: _truong(d, "ngay_nhan_tien")["nhac_khi"][0].update(qua_nam={"so": 1, "den": "ngay_ky"})),
    ("qua_nam sai", lambda d: _truong(d, "ngay_den_han_cu")["nhac_khi"][0].update(qua_nam={"so": 3, "den": "so_tien"})),
    ("rule không tồn tại", lambda d: _truong(d, "lai_con_no")["nhac_khi"][0]["lai_vuot"].update(rule="KHONG_CO")),
    ("dẫn tới khoản không có", lambda d: d["dieu_khoan"][0]["khoan"][0].update(noi_dung="Theo khoản {khoan:99}.")),
    ("có lúc bị ẩn", lambda d: d["dieu_khoan"][0]["khoan"][0].update(noi_dung="Theo khoản {khoan:2c}.")),
])
def test_bad_debt_template_fails_at_load(loi, sua):
    d = copy.deepcopy(NO)
    sua(d)
    with pytest.raises(T.KhaiBaoLoi, match=loi):
        T.doc_loai(d)


def test_debt_template_is_draft_level_and_reads_the_ceiling():
    assert T.LOAI["xac_nhan_no"].muc == "nhap" and NO["chu_du_an_duyet"] is None and NO["nguoi_duyet"] is None
    n = _truong(T.LOAI["xac_nhan_no"].xuat(), "lai_con_no")["nhac_khi"][0]
    assert n["lai_vuot"]["nguong"] == 20 and "20%/năm" in n["chu"] and "rule" not in n["lai_vuot"]
    assert "20%" not in (ROOT / "services/drafting/types/xac_nhan_no.yaml").read_text(encoding="utf-8")


def test_past_loan_reminder_offers_the_debt_paper_only_when_enabled(monkeypatch):
    nhac = lambda: _truong(drafting.khai_bao("vay"), "ngay_giao")["nhac_qua_khu"]  # noqa: E731
    _bat(monkeypatch, "vay")
    assert nhac().endswith("loại này mình chưa soạn được.")
    _bat(monkeypatch, "vay,xac_nhan_no")
    assert "soạn giấy xác nhận nợ" in nhac() and "chưa soạn được" not in nhac()
    assert "nhac_qua_khu_bat" not in json.dumps(drafting.khai_bao("vay"))
    from services.drafting import intent
    kq = intent.xet("soạn giấy xác nhận nợ")               # đúng câu mà lời nhắc bảo người dùng nhắn
    assert (kq.nhanh, kq.loai) == ("ro", "xac_nhan_no")


@pytest.mark.parametrize("cau, loai", [
    ("soạn giấy xác nhận nợ", "xac_nhan_no"), ("viết giúp tôi giấy xác nhận nợ 40 triệu", "xac_nhan_no"), ("làm giấy nhận nợ cho khoản vay cũ", "xac_nhan_no"),
    ("soạn biên bản xác nhận công nợ giữa tôi và em tôi", "xac_nhan_no"), ("soan giay xac nhan no", "xac_nhan_no"),
    ("soạn hợp đồng vay tiền", "vay"), ("viết hợp đồng cho vay 40 triệu", "vay"), ("làm giúp hợp đồng cho bạn tôi vay tiền 6 tháng", "vay"), ("soan hop dong vay tien", "vay"),
])
def test_debt_paper_and_loan_are_not_confused(cau, loai):
    from services.drafting import intent
    kq = intent.xet(cau)
    assert (kq.nhanh, kq.loai) == ("ro", loai), cau


@pytest.mark.parametrize("cau", ["viết giấy vay tiền", "làm giấy vay tiền"])
def test_ambiguous_loan_paper_asks_and_opens_the_right_card(cau, monkeypatch):
    from services.drafting import intent
    _bat(monkeypatch, "vay,xac_nhan_no")
    e = drafting.the_draft(intent.xet(cau))
    assert e["the"] == "lam_ro" and [(c["loai"], c["ten"]) for c in e["lua_chon"][:2]] == [("vay", "hợp đồng vay tiền"), ("xac_nhan_no", "giấy xác nhận nợ")]


def _endpoint():
    src = (ROOT / "rag_api.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "drafting_type")
    assert [ast.unparse(d) for d in fn.args.defaults] == ["Depends(require_login)"]        # cần đăng nhập, không trừ lượt hỏi
    assert [a.arg for a in fn.args.args] == ["ma", "uid"]                                  # không có chỗ nào nhận giá trị của thẻ
    fn.decorator_list, fn.args.defaults, fn.returns = [], [], None
    ns = {"drafting": drafting, "HTTPException": HTTPException}
    exec(compile(ast.Module([fn], []), "rag_api.py", "exec"), ns)
    return ns["drafting_type"]


def test_endpoint_follows_the_flags(monkeypatch):
    goi = _endpoint()
    for bien in ({}, {flags.DRAFTING: "1"}, {flags.DRAFTING: "1", flags.TYPES: "vay"}, {flags.TYPES: "vay", flags.ALLOW_NHAP: "1"}):
        for k in (flags.DRAFTING, flags.TYPES, flags.ALLOW_NHAP):
            monkeypatch.delenv(k, raising=False)
        for k, v in bien.items():
            monkeypatch.setenv(k, v)
        with pytest.raises(HTTPException) as e:
            goi("vay", "u1")
        assert e.value.status_code == 404
    _bat(monkeypatch, "vay,thue_nha")
    d = goi("vay", "u1")
    assert d["muc"] == "nhap" and len(d["dieu_khoan"]) == 9
    assert not re.search(r"chu_du_an_duyet|tu_khoa|ten_goi|mapc", json.dumps(d))
    for ma in ("thue_nha", "khong_co", "../vay"):                 # bật rồi mà chưa có điều khoản thì cũng không mở thẻ
        with pytest.raises(HTTPException):
            goi(ma, "u1")


def test_review_code_only_when_review_is_on(monkeypatch):
    from services import drafting
    for k, v in (("DRAFTING", "1"), ("DRAFTING_TYPES", "vay"), ("DRAFTING_ALLOW_NHAP", "1")):
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("DOC_REVIEW_V2", raising=False)
    assert drafting.khai_bao("vay")["ra_soat"] is None
    monkeypatch.setenv("DOC_REVIEW_V2", "1")
    assert drafting.khai_bao("vay")["ra_soat"] == "vay"


def test_debt_paper_identity_fields_all_have_labels():
    t = {x["id"]: x for x in T.LOAI["xac_nhan_no"].xuat()["truong"]}
    assert {i for i, x in t.items() if x["dinh_danh"]} == {f"{b}_{k}" for b in ("cho_vay", "vay") for k in ("ho_ten", "nam_sinh", "can_cuoc", "dia_chi", "dien_thoai")} | {"noi_ky"}
    assert all(x["dinh_danh"] == ("nhan_che" in x) for x in t.values()) and not any(x.get("nhan_che") == "quy_tac" for x in t.values())


def test_template_tells_browser_which_fields_are_identity():
    """Trình duyệt chỉ gửi rà soát khi mọi ô đều nói rõ: định danh thì có nhãn, còn lại là False."""
    t = {x["id"]: x for x in json.loads(FIXTURE.read_text(encoding="utf-8"))["truong"]}
    assert all(isinstance(x["dinh_danh"], bool) and x["dinh_danh"] == ("nhan_che" in x) for x in t.values())
    assert {i for i, x in t.items() if x.get("nhan_che") == "quy_tac"} == {"muc_dich"}


def test_server_keeps_browser_labels_and_masks_the_purpose():
    """Đúng bản mà trình duyệt gửi (draft-review.test.ts sinh): nhãn giữ nguyên, lớp thứ hai che nốt tên và số trong mục đích vay."""
    from pathlib import Path

    from services import doc_review
    from services.contract_review import fields, pii
    chu = (Path(__file__).resolve().parents[1] / "frontend/tests/fixtures/draft-vay-da-thay-nhan.txt").read_text(encoding="utf-8")
    m = pii.mask(doc_review.prepare_text(chu)[0])
    assert m.mapping == {"[CA_NHAN_3]": "Nguyễn Văn Quýt", "[SDT_3]": "0911111111"}
    assert m.text.strip() == chu.strip().replace("Nguyễn Văn Quýt", "[CA_NHAN_3]").replace("0911111111", "[SDT_3]")
    assert fields.ngay_ky_code(m.text)["gia_tri"] == "2027-01-02"


def test_identity_field_without_label_fails_at_load():
    for sua in (lambda t: t.pop("nhan_che"), lambda t: t.update(nhan_che="LA_LUNG")):
        d = copy.deepcopy(GOC)
        sua(_truong(d, "cho_vay_ho_ten"))
        with pytest.raises(T.KhaiBaoLoi, match="nhan_che"):
            T.doc_loai(d)


def test_drafted_loan_is_fully_masked_before_ai():
    """Bản chữ có đủ thông tin thật (người dùng tải file Word đã soạn lên rà soát) cũng phải che hết."""
    from pathlib import Path

    from services import doc_review
    from services.contract_review import pii
    chu = (Path(__file__).resolve().parents[1] / "frontend/tests/fixtures/draft-vay-gui-ra-soat.txt").read_text(encoding="utf-8")
    gia = ["Trần Thị Bưởi", "Bưởi", "001180000001", "thôn Đoài", "0900000001", "lê văn cam", "001090000002", "tổ dân phố số 5", "0900000002", "19031234567018"]
    assert pii.leaked(chu, gia) == gia
    for t in (chu, doc_review.prepare_text(chu)[0]):
        m = pii.mask(t)
        assert pii.leaked(m.text, gia) == []
        assert m.unmask(m.text).casefold() == t.casefold()
        for giu in ("60.000.000 đồng", "12%/năm", "02/01/2027", "Toà án có thẩm quyền", "Điều 9. Hiệu lực", "xã Yên Bình"):
            assert giu in m.text
