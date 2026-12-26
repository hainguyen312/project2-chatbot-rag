"""Mẫu văn bản (types/*.yaml, phần thẻ điền và điều khoản): khai báo sai thì lỗi lúc nạp; GET /drafting/types/{ma}.

Dựng mọi tổ hợp biến thể và ví dụ tính tay nằm ở frontend/tests/draft-template.test.ts, chạy trên đúng khai báo mà API trả
(frontend/tests/fixtures/draft-vay.json; test dưới giữ hai bên khớp nhau).
"""
from __future__ import annotations

import ast
import copy
import dataclasses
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
    for k, v in ((flags.DRAFTING, "1"), (flags.USERS, "u1"), (flags.TYPES, loai), (flags.ALLOW_NHAP, nhap)):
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
    for c in [c for x in T.LOAI.values() for c in x.khai_bao.get("can_cu") or [] if c["so_hieu"] in chu]:
        s = chu[c["so_hieu"]]
        i = s.find(c["mapc"])                             # bản kho cũ: name='…', bản mới: id="…"
        assert i > 0 and f"LQ.{c['dieu']}. " in s[i:i + 400], c


@pytest.mark.parametrize("ma, file", [("vay", FIXTURE), ("xac_nhan_no", FIXTURE.with_name("draft-xac-nhan-no.json")),
                                      ("uy_quyen_don_gian", FIXTURE.with_name("draft-uy-quyen.json")),
                                      ("dat_coc", FIXTURE.with_name("draft-dat-coc.json")), ("thue_nha", FIXTURE.with_name("draft-thue-nha.json")),
                                      ("mua_ban", FIXTURE.with_name("draft-mua-ban.json")), ("dich_vu", FIXTURE.with_name("draft-dich-vu.json")),
                                      ("ban_xe", FIXTURE.with_name("draft-ban-xe.json"))])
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


def test_debt_template_is_trial_level_and_reads_the_ceiling():
    assert T.LOAI["xac_nhan_no"].muc == "thu_nghiem" and NO["chu_du_an_duyet"] and NO["nguoi_duyet"] is None
    n = _truong(T.LOAI["xac_nhan_no"].xuat(), "lai_con_no")["nhac_khi"][0]
    assert n["lai_vuot"]["nguong"] == 20 and "20%/năm" in n["chu"] and "rule" not in n["lai_vuot"]
    assert "20%" not in (ROOT / "services/drafting/types/xac_nhan_no.yaml").read_text(encoding="utf-8")


def test_past_loan_reminder_offers_the_debt_paper_only_when_enabled(monkeypatch):
    nhac = lambda: _truong(drafting.khai_bao("vay", "u1"), "ngay_giao")["nhac_qua_khu"]  # noqa: E731
    _bat(monkeypatch, "vay")
    assert nhac().endswith("loại này mình chưa soạn được.")
    _bat(monkeypatch, "vay,xac_nhan_no")
    assert "soạn giấy xác nhận nợ" in nhac() and "chưa soạn được" not in nhac()
    assert "nhac_qua_khu_bat" not in json.dumps(drafting.khai_bao("vay", "u1"))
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
    duyet = T.LOAI["vay"]
    monkeypatch.setitem(T.LOAI, "vay", dataclasses.replace(duyet, muc="nhap"))
    for bien in ({}, {flags.DRAFTING: "1"}, {flags.DRAFTING: "1", flags.TYPES: "vay"}, {flags.TYPES: "vay", flags.ALLOW_NHAP: "1"},
                 *({flags.DRAFTING: "1", flags.TYPES: "vay", flags.ALLOW_NHAP: "1", **ai} for ai in ({}, {flags.USERS: ""}, {flags.USERS: "u2"}, {flags.USERS: "*,u2"}))):
        for k in (flags.DRAFTING, flags.USERS, flags.TYPES, flags.ALLOW_NHAP):
            monkeypatch.delenv(k, raising=False)
        for k, v in bien.items():
            monkeypatch.setenv(k, v)
        with pytest.raises(HTTPException) as e:
            goi("vay", "u1")
        assert e.value.status_code == 404
    _bat(monkeypatch, "vay,thue_nha")
    d = goi("vay", "u1")
    assert d["muc"] == "nhap" and len(d["dieu_khoan"]) == 9
    monkeypatch.setitem(T.LOAI, "vay", duyet)
    monkeypatch.delenv(flags.ALLOW_NHAP)
    assert goi("vay", "u1")["muc"] == "thu_nghiem"                # đã duyệt để thử nghiệm: không cần cờ của máy phát triển
    monkeypatch.setenv(flags.ALLOW_NHAP, "1")
    assert not re.search(r"chu_du_an_duyet|tu_khoa|ten_goi|mapc", json.dumps(d))
    goc = T.LOAI["thue_nha"]
    monkeypatch.setitem(T.LOAI, "thue_nha", dataclasses.replace(goc, khai_bao={k: v for k, v in goc.khai_bao.items() if k != "dieu_khoan"}))
    for ma in ("thue_nha", "khong_co", "../vay"):                 # bật rồi mà chưa có điều khoản thì cũng không mở thẻ
        with pytest.raises(HTTPException):
            goi(ma, "u1")


def test_review_code_only_when_review_is_on(monkeypatch):
    from services import drafting
    for k, v in (("DRAFTING", "1"), ("DRAFTING_USERS", "u1"), ("DRAFTING_TYPES", "vay"), ("DRAFTING_ALLOW_NHAP", "1")):
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("DOC_REVIEW_V2", raising=False)
    assert drafting.khai_bao("vay", "u1")["ra_soat"] is None
    monkeypatch.setenv("DOC_REVIEW_V2", "1")
    assert drafting.khai_bao("vay", "u1")["ra_soat"] == "vay"


def test_debt_paper_is_reviewed_as_a_loan(monkeypatch):
    _bat(monkeypatch, "vay,xac_nhan_no")
    monkeypatch.setenv("DOC_REVIEW_V2", "1")
    assert _endpoint()("xac_nhan_no", "u1")["ra_soat"] == "vay"
    monkeypatch.delenv("DOC_REVIEW_V2")
    assert _endpoint()("xac_nhan_no", "u1")["ra_soat"] is None


def test_debt_paper_review_is_not_skipped_as_other_type(monkeypatch):
    """Luồng giao diện: /review/prepare đoán "khac", chonSan chọn sẵn `ra_soat`, PrepareCard gửi contract_type đó → phải được rà soát thật."""
    from services import doc_review as dr
    from services.contract_review import drafts, v2
    from tests.conftest import ScriptedChatClient
    from tests.test_review_v2_prepare import _analysis_llm, _llm

    monkeypatch.setenv("DOC_REVIEW_TYPE_GATE", "1")
    monkeypatch.setattr(dr, "WEB_MODE", "off")
    chu = next(c["text"] for c in json.loads((ROOT / "evaluation/drafting_review/xac_nhan_no.json").read_text(encoding="utf-8")) if c["id"] == "no2")
    khac = _llm({"loai": "khac", "ten_loai_goi_y": "Giấy xác nhận nợ", "trich_loai": "GIẤY XÁC NHẬN NỢ", "ngay_ky_trich": "",
                 "cac_ben": [{"vai_tro": "Bên cho vay", "nhan": "[CA_NHAN_1]", "trich": "BÊN CHO VAY"}, {"vai_tro": "Bên vay", "nhan": "[CA_NHAN_2]", "trich": "BÊN VAY"}]})
    kho = drafts.MemoryDrafts()
    p = v2.prepare(khac, chu, store=kho, owner="u1", source={"type": "text"})
    loai = T.LOAI["xac_nhan_no"].khai_bao["scope"]
    assert p["loai_hop_dong"]["ma"] == "khac" and next(t for t in p["cac_loai"] if t["ma"] == loai)["ho_tro"] is True
    ben = next(b["nhan"] for b in p["cac_ben"] if b["ma"] == "ben_vay")

    def chay(ma, client):
        return list(v2.analyze_events(dr.review_events, client, lambda q: [], store=kho, owner="u1", draft_id=p["draft_id"], party=ben, contract_type=ma))[-1]
    assert chay("khac", ScriptedChatClient([]))["trang_thai"] == "chua_ho_tro"          # đúng cái bẫy đã gặp khi đo PR #56
    client = _analysis_llm()
    r = chay(loai, client)
    assert r["type"] == "result" and "trang_thai" not in r and r["loai_hop_dong"]["ma"] == "vay" and len(client.requests) == 2


@pytest.mark.parametrize("cau, mong", [
    ("anh Nam vay tôi 50 triệu", {"goc_ban_dau": "50000000"}), ("cho vay 100 triệu ngày 1/3/2024", {"goc_ban_dau": "100000000"}),
    ("mượn 20 triệu không lãi", {"goc_ban_dau": "20000000"}), ("vay không lãi 50 triệu", {"goc_ban_dau": "50000000"}), ("anh nam vay toi 50 trieu", {"goc_ban_dau": "50000000"}),
    ("tôi nợ anh ấy 7 triệu", {"so_tien": "7000000"}), ("bạn tôi thiếu tôi 20 triệu", {"so_tien": "20000000"}), ("giấy xác nhận nợ 40 triệu", {"so_tien": "40000000"}),
    ("Vay 50 triệu, còn nợ 30 triệu", {"goc_ban_dau": "50000000", "so_tien": "30000000"}), ("vay 50 triệu còn nợ 30 triệu", {"goc_ban_dau": "50000000", "so_tien": "30000000"}),
    ("còn nợ 30 triệu tiền vay", {"so_tien": "30000000"}), ("vay 50 triệu, trả được 10 triệu", {"goc_ban_dau": "50000000", "da_tra": "10000000"}),
    ("vay 50 triệu, mới trả lãi 5 triệu", {"goc_ban_dau": "50000000"}), ("mới trả lãi 5 triệu", {}), ("mới trả được 5 triệu tiền lãi", {}), ("còn nợ lãi 5 triệu", {}),
    ("khoản 40 triệu", {}), ("đổi số tiền thành 60 triệu", {}), ("toi muon lam giay 50 trieu", {}),
])
def test_debt_paper_puts_each_amount_in_the_right_box(cau, mong):
    from services.drafting import gia_tri
    from services.drafting.chuan import chuan
    assert gia_tri.goi_y(chuan(cau), T.LOAI["xac_nhan_no"]) == mong


@pytest.mark.parametrize("cau, nhanh, loai", [
    ("soạn giấy nhận nợ ngân hàng", "ngoai_pham_vi", "to_chuc"), ("soan giay nhan no ngan hang", "ngoai_pham_vi", "to_chuc"),
    ("soạn giấy nhận nợ 50 triệu của ngân hàng", "ngoai_pham_vi", "to_chuc"), ("viết giấy xác nhận nợ giữa tôi và công ty ABC", "ngoai_pham_vi", "to_chuc"),
    ("soạn giấy xác nhận nợ, chuyển khoản qua ngân hàng", "ro", "xac_nhan_no"), ("soạn giấy xác nhận nợ trả bằng chuyển khoản ngân hàng", "ro", "xac_nhan_no"),
    ("soạn giấy xác nhận nợ với bạn cùng công ty", "ro", "xac_nhan_no"),
])
def test_debt_to_a_bank_or_company_is_out_of_scope(cau, nhanh, loai):
    from services.drafting import intent
    kq = intent.xet(cau)
    assert (kq.nhanh, kq.loai) == (nhanh, loai)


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


# ── giấy uỷ quyền ────────────────────────────────────────────────────────────
def _uq():
    return yaml.safe_load((Path(T.__file__).parent / "types/uy_quyen_don_gian.yaml").read_text(encoding="utf-8"))


def _o(d, ma):
    return next(t for t in d["truong"] if t["id"] == ma)


@pytest.mark.parametrize("sua", [
    lambda d: _o(d, "loai_viec")["lua_chon"][0].pop("in_ra"),
    lambda d: _o(d, "thoi_han_thang").update(toi_da=0),
    lambda d: _o(d, "ngay_het_han").update(trong_thang="12"),
    lambda d: _o(d, "noi_lam").update(chan_chua_15="x"),
    lambda d: _o(d, "mo_ta_viec").update(xet_chu={"chan": [{"chu": "x", "mau": ["(chưa đóng"]}]}),
    lambda d: _o(d, "mo_ta_viec").update(xet_chu={"chan": [{"chu": "x", "mau": ["Nhận Tiền"]}]}),
    lambda d: _o(d, "mo_ta_viec").update(xet_chu={"la": []}),
    lambda d: d["van_ban"]["ky"].pop(0),
    lambda d: d["van_ban"].update(cach_in=[{"khi": {"bang": {"loai_viec": "khong_co"}}, "chu": "x"}]),
    lambda d: d["van_ban"]["cac_ben"].append("{khong_co}"),
])
def test_bad_authorization_template_fails_at_load(sua):
    d = _uq()
    T.doc_loai(d)
    sua(d)
    with pytest.raises(T.KhaiBaoLoi):
        T.doc_loai(d)


def test_authorization_is_trial_level_and_has_no_review(monkeypatch):
    t = T.LOAI["uy_quyen_don_gian"]
    assert t.muc == "thu_nghiem" and "scope" not in t.khai_bao                    # bộ rà soát chưa có loại này; không gán tạm vào loại khác
    assert t.khai_bao["chu_du_an_duyet"]["ten"] == "Nguyễn Đức Hải" and t.khai_bao["nguoi_duyet"] is None


# ── Các mẫu thêm sau: đặt cọc, thuê nhà … ────────────────────────────────────
MAU_MOI = ("dat_coc", "thue_nha", "mua_ban", "dich_vu", "ban_xe")
CO_RA_SOAT = tuple(m for m in MAU_MOI if m != "ban_xe")                                                  # bộ rà soát chưa có loại xe
DOI_CHIEU = ROOT / "docs/specs/drafting-v1/doi-chieu"


def _moi_khoan(d):
    return {k["id"]: k for x in d["dieu_khoan"] for k in x["khoan"]}


@pytest.mark.parametrize("ma", MAU_MOI)
def test_approved_new_template_is_trial_level_and_only_opens_when_named(monkeypatch, ma):
    """Chủ dự án duyệt 26/12/2026: thu_nghiem, chỉ mở khi ghi rõ mã và chỉ cho người trong danh sách."""
    d = T.LOAI[ma].khai_bao
    assert T.LOAI[ma].muc == "thu_nghiem" and d["chu_du_an_duyet"]["ten"] == "Nguyễn Đức Hải" and str(d["chu_du_an_duyet"]["ngay"]) == "2026-12-26" and d["nguoi_duyet"] is None
    _bat(monkeypatch, "vay", nhap="0")
    assert drafting.khai_bao(ma, "u1") is None
    _bat(monkeypatch, ma, nhap="0")
    assert drafting.khai_bao(ma, "u1")["muc"] == "thu_nghiem" and drafting.khai_bao(ma, "u2") is None


@pytest.mark.parametrize("ma", MAU_MOI)
def test_unapproved_template_is_a_draft_nobody_sees(monkeypatch, ma):
    """Bỏ dòng duyệt thì mẫu về mức nháp: bật cờ và ghi tên loại mà không có DRAFTING_ALLOW_NHAP thì không ai mở được."""
    goc = yaml.safe_load((ROOT / f"services/drafting/types/{ma}.yaml").read_text(encoding="utf-8"))
    monkeypatch.setitem(T.LOAI, ma, T.doc_loai({**goc, "chu_du_an_duyet": None}))
    assert T.LOAI[ma].muc == "nhap" and goc["ai_doi_chieu"]
    _bat(monkeypatch, ma, nhap="0")
    assert drafting.khai_bao(ma, "u1") is None and ma not in flags.loai_bat()
    monkeypatch.delenv(flags.ALLOW_NHAP)
    assert drafting.khai_bao(ma, "u1") is None
    _bat(monkeypatch, ma)
    assert drafting.khai_bao(ma, "u1")["muc"] == "nhap" and drafting.khai_bao(ma, "u2") is None


@pytest.mark.parametrize("ma", MAU_MOI)
def test_every_clause_and_law_reference_is_in_the_comparison_table(ma):
    d, bang = T.LOAI[ma].khai_bao, (DOI_CHIEU / f"{ma}.md").read_text(encoding="utf-8")
    o_dau = [o.strip() for l in bang.splitlines() if l.startswith("| ") and l.count("|") == 5 for o in l.split("|")[1].split(",")]
    khoan = list(_moi_khoan(d))
    assert sorted(o for o in o_dau if o != "Khoản") == sorted(khoan)
    for c in d["can_cu"]:
        assert f"`{c['mapc']}`" in bang and f"### Điều {c['dieu']} " in bang, c
    from services.contract_review import scopes  # noqa: F401  loại này rà soát được bằng đúng tên của nó
    assert d.get("scope") == (ma if ma in CO_RA_SOAT else None)


def test_rental_has_the_eleven_items_of_article_163():
    """Mỗi nội dung Điều 163 Luật Nhà ở nằm ở ít nhất một khoản luôn hiện, hoặc một nhóm khoản mà cách chọn nào cũng hiện đúng một."""
    d = T.LOAI["thue_nha"].khai_bao
    khoan, chon = _moi_khoan(d), {t["id"]: {c["ma"] for c in t["lua_chon"] if not c.get("chan")} for t in d["truong"] if t["kieu"] == "chon"}
    o = {t["id"]: t for t in d["truong"]}

    def luon(*ids):
        khi = [khoan[i].get("khi") for i in ids]
        if khi == [None]:
            return True
        if all(set(k) == {"bang"} and len(k["bang"]) == 1 for k in khi):
            (ten,), gia_tri = {next(iter(k["bang"])) for k in khi}, {next(iter(k["bang"].values())) for k in khi}
            return gia_tri == chon[ten] and o[ten]["bat_buoc"] and "khi" not in o[ten]
        return sorted(next(iter(k)) for k in khi) == ["co", "trong"] and len({str(next(iter(k.values()))) for k in khi}) == 1
    noi_dung = {2: [("1a",), ("1b",), ("1c",)], 3: [("3a",)], 4: [("3b", "3b_ba_thang", "3b_mot_lan"), ("3c", "3c_ck")], 5: [("2a",), ("2b",)],
                6: [("6c",), ("7b",)], 7: [("9a",), ("9b",)], 8: [("11a", "11a_trong")], 9: [("11b",)]}
    for n, nhom in noi_dung.items():
        for ids in nhom:
            assert luon(*ids), (n, ids)
    assert "{thua_dat}" in khoan["1c"]["noi_dung"] and "{thoi_han_thang}" in khoan["2b"]["noi_dung"]
    for b in ("cho_thue", "thue"):                                                                      # 1, 11: tên, địa chỉ, chỗ ký
        assert o[f"{b}_ho_ten"]["bat_buoc"] and f"{b}_dia_chi" in o
    assert "ky" not in d["van_ban"] and "{ngay_ky}" in d["van_ban"]["mo_dau"]                            # 10, 11: ngày ký; không khai `ky` thì cả hai bên ký


def test_rental_card_closes_when_the_housing_act_expires(monkeypatch, caplog):
    from datetime import date
    _bat(monkeypatch, "thue_nha,dat_coc")
    for ngay, mo, xem in ((date(2027, 4, 30), True, False), (date(2027, 5, 1), True, True), (date(2027, 6, 30), True, True), (date(2027, 7, 1), False, True)):
        monkeypatch.setattr(T, "hom_nay", lambda n=ngay: n)
        t = T.LOAI["thue_nha"]
        assert (t.co_mau, t.can_xem_lai, drafting.khai_bao("thue_nha", "u1") is not None) == (mo, xem, mo)
        assert t.co_dieu_khoan and T.LOAI["dat_coc"].co_mau                                               # văn bản đã lưu vẫn dựng lại được; mẫu khác không đổi
        caplog.clear()
        T.nhac_xem_lai(T.LOAI)
        assert [r.args[0] for r in caplog.records] == (["thue_nha"] if xem else [])


def test_housing_act_template_must_have_an_expiry():
    d = copy.deepcopy(T.LOAI["thue_nha"].khai_bao)
    d.pop("het_han")
    with pytest.raises(T.KhaiBaoLoi, match="het_han"):
        T.doc_loai(d)
    d["het_han"] = "2027-06-30"
    with pytest.raises(T.KhaiBaoLoi, match="phải là ngày"):
        T.doc_loai(d)


@pytest.mark.parametrize("mapc, dung", [("VB:27/2023/QH15:D163", True), ("VB:27/2023/QH15", False), ("VB:27/2023/QH15:163", False), ("123", False)])
def test_law_code_can_point_to_a_text_outside_the_codification(mapc, dung):
    d = copy.deepcopy(T.LOAI["thue_nha"].khai_bao)
    d["can_cu"][0]["mapc"] = mapc
    if dung:
        T.doc_loai(d)
    else:
        with pytest.raises(T.KhaiBaoLoi):
            T.doc_loai(d)


@pytest.mark.parametrize("ma", CO_RA_SOAT)
def test_new_drafts_pass_our_own_checklist(ma):
    """Bản gửi rà soát của mẫu (evaluation/drafting_review) không thiếu mục nào, không yếu mục nào, trừ chỗ người dùng tự chọn khác. Không gọi mô hình."""
    from services.contract_review import checklist as C
    from services.contract_review.rules import parse as P
    for c in json.loads((ROOT / f"evaluation/drafting_review/{ma}.json").read_text(encoding="utf-8")):
        vb = C.VanBan.of(c["text"])
        assert C.ung_vien_thieu(vb, ma) == [], c["id"]
        yeu = {(m.id, y.ten) for m in C.items_for(ma) for y in m.yeu_to if y.regex and not y.regex.search(C.chuan(c["text"]))}
        # tn4: không có tiền cọc. dc3, dc4: hai bên chọn "chỉ trả lại cọc", có câu xử lý nhưng không phải câu "mất cọc"
        tru = {"tn4": {("CL_TIEN_COC", "thời hạn trả lại cọc")}, **dict.fromkeys(("dc3", "dc4"), {("CL_MUC_DICH_COC", "xử lý khi bên đặt cọc từ chối")})}
        assert yeu == tru.get(c["id"], set()), c["id"]
        if ma == "dat_coc" and c["id"] != "coc1":
            dong = c["text"].split("\n")
            nhan = [x for x in (P.coc_ben_nhan(l) for l in dong if "Nếu Bên nhận đặt cọc từ chối" in l) if x]
            dat = [x for x in (P.coc_ben_dat(l) for l in dong if "Nếu Bên đặt cọc từ chối" in l and "thuộc về" in l) if x]
            chi_tra = c["id"] in ("dc3", "dc4")
            assert [x.them for x in nhan] == [0 if chi_tra else 1] and [x.them for x in dat] == ([] if chi_tra else [0]), c["id"]


@pytest.mark.parametrize("ma", CO_RA_SOAT)
def test_new_drafts_leave_nothing_for_the_second_mask(ma):
    """Trình duyệt đã thay nhãn; lớp che ở máy chủ giữ nguyên nhãn đó và không gặp tên, số nào còn sót."""
    from services import doc_review
    from services.contract_review import pii
    for c in json.loads((ROOT / f"evaluation/drafting_review/{ma}.json").read_text(encoding="utf-8")):
        if c["id"] == "coc1":
            continue                                     # viết tay từ trước, để nguyên tên cho lớp máy chủ che
        m = pii.mask(doc_review.prepare_text(c["text"])[0])
        assert not any(p in m.text for p in c["pii_gia"]) and "[CA_NHAN_1]" in m.text and "[CA_NHAN_2]" in m.text, c["id"]
