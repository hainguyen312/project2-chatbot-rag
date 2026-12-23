"""Bước 5: tầng luật bằng code. Mỗi rule ≥ 3 test (vượt ngưỡng, đúng ngưỡng, không áp dụng) + đọc số + gộp kết quả."""
import json
from pathlib import Path

import pytest

from services.contract_review.rules import apply as A
from services.contract_review.rules import engine as E
from services.contract_review.rules import parse as Pa

SNAP = json.loads((Path(__file__).parent / "data" / "phapdien_rule_articles.json").read_text(encoding="utf-8"))
CN = {"ma": "a", "loai_chu_the": "ca_nhan"}
DN = {"ma": "b", "loai_chu_the": "doanh_nghiep"}


def F(trich, dieu="Điều 3", start=100):
    return {"trich_dan": trich, "start": start, "end": start + len(trich), "dieu_khoan": dieu}


def run(loai, fields, cac_ben=None, ngay="2025-03-01"):
    return E.run(loai=loai, cac_ben=cac_ben if cac_ben is not None else [CN, DN], ngay_ky=ngay, fields=fields)


def ids(kq):
    return [x["rule_id"] for x in kq.phat_hien]


# ── YAML hợp lệ và căn cứ khớp nguyên văn kho Pháp Điển ─────────────────────────
def test_rules_load_and_unique():
    rules, truong = E.load()
    assert len(rules) >= 10 and len({r["id"] for r in rules}) == len(rules)


@pytest.mark.parametrize("rule", E.load()[0], ids=lambda r: r["id"])
def test_can_cu_trich_is_verbatim_from_phapdien_snapshot(rule):
    c = rule["can_cu"]
    art = SNAP["dieu"][c["mapc"]]
    assert art["ten"] == c["ten"]
    assert f"Điều {c['dieu']} " in art["vbqppl"] and c["so_hieu"] in art["vbqppl"]
    norm = lambda s: " ".join(s.split())
    # trích có thể gồm nhiều khoản liền nhau: từng câu đều phải có nguyên văn trong điều
    for part in [p for p in c["trich"].split("; 2. ") if p]:
        part = norm(part.rstrip(";"))
        assert part in norm(art["noidung"]) or norm("2. " + part) in norm(art["noidung"]), part
    if rule.get("kieu") == "cho_phep" or rule["doc"] == "co_mat":
        return
    if rule.get("kieu") == "mac_dinh":        # mức mặc định phải là nguyên văn của chính điều luật căn cứ
        assert norm(rule["mac_dinh_trich"]) in norm(art["noidung"]) and "thoả thuận khác" in art["noidung"]
        return
    nguon = SNAP["dieu"][rule.get("nguong_tu_mapc") or c["mapc"]]["noidung"]
    nguongs = [rule["nguong"]] + ([180, 60] if rule.get("nguong_theo") == "thu_viec_theo_chuc_danh" else [])
    for n in nguongs:
        assert f"{n:g}" in nguon


# ── đọc số ─────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("s,v", [("lãi suất 3%/tháng", 36), ("0,1%/ngày", 36.5), ("1,8% một tháng", 21.6),
                                 ("20%/năm", 20), ("lãi 1,5 % mỗi tháng", 18)])
def test_phan_tram_nam(s, v):
    assert Pa.phan_tram_nam(s).gia_tri == pytest.approx(v)


def test_phan_tram_nam_ambiguous_or_missing_period():
    assert Pa.phan_tram_nam("lãi 3%") is None
    assert Pa.phan_tram_nam("lãi 1%/tháng, quá hạn 2%/tháng") is None
    assert "× 12" in Pa.phan_tram_nam("3%/tháng").quy_doi


def test_so_ngay_so_thang_so_tien():
    assert Pa.so_ngay("thử việc 90 ngày").gia_tri == 90
    assert Pa.so_ngay("thử việc 02 tháng").gia_tri == 60
    assert Pa.so_thang("thời hạn 48 tháng").gia_tri == 48
    assert Pa.so_thang("thời hạn 3 năm").gia_tri == 36
    assert Pa.so_thang("thời hạn 20 ngày") is None
    assert Pa.so_tien("lương 8.500.000 đồng/tháng").gia_tri == 8_500_000
    assert Pa.phan_tram("phạt 8% và 10%") is None


# ── LAI_SUAT_VAY_TRAN ─────────────────────────────────────────────────────────
VAY_CN = [{"ma": "ben_cho_vay", "loai_chu_the": "ca_nhan"}, {"ma": "ben_vay", "loai_chu_the": "ca_nhan"}]


def test_lai_vay_vuot():
    kq = run("vay", {"lai_suat_vay": F("lãi suất 3%/tháng")}, VAY_CN)
    assert ids(kq) == ["LAI_SUAT_VAY_TRAN"]
    f = kq.phat_hien[0]
    assert f["so_lieu"]["gia_tri"] == 36 and "36%/năm" in f["van_de"] and f["can_cu"][0]["dieu"] == 468


def test_lai_vay_dung_nguong():
    kq = run("vay", {"lai_suat_vay": F("lãi suất 20%/năm")}, VAY_CN)
    assert not kq.phat_hien and kq.da_kiem_tra[0]["ket_qua"] == "dat"
    assert not run("vay", {"lai_suat_vay": F("1,5%/tháng")}, VAY_CN).phat_hien      # 18%/năm


def test_lai_vay_khong_ap_dung():
    assert not run("thue_nha", {"lai_suat_vay": F("3%/tháng")}).phat_hien           # không phải HĐ vay
    to_chuc = [{"ma": "ben_cho_vay", "loai_chu_the": "doanh_nghiep"}, {"ma": "ben_vay", "loai_chu_the": "ca_nhan"}]
    kq = run("vay", {"lai_suat_vay": F("3%/tháng")}, to_chuc)
    assert not kq.phat_hien and kq.can_xem_lai[0]["rule_id"] == "LAI_SUAT_VAY_TRAN"   # có thể là TCTD
    assert not run("vay", {"lai_suat_vay": F("3%/tháng")}, VAY_CN, ngay="2016-06-01").phat_hien  # trước hiệu lực


def test_lai_vay_khong_doc_duoc_so():
    kq = run("vay", {"lai_suat_vay": F("lãi suất theo thoả thuận hai bên")}, VAY_CN)
    assert not kq.phat_hien and kq.can_xem_lai


# ── LAI_CHAM_TRA_TRAN ─────────────────────────────────────────────────────────
def test_lai_cham_tra_vuot():
    assert ids(run("thue_nha", {"lai_cham_tra": F("0,2%/ngày")}, [CN, CN])) == ["LAI_CHAM_TRA_TRAN"]


def test_lai_cham_tra_dung_nguong():
    assert not run("dich_vu", {"lai_cham_tra": F("lãi 1,5%/tháng")}, [CN, CN]).phat_hien


def test_lai_cham_tra_khong_ap_dung():
    assert not run("mua_ban", {"lai_cham_tra": F("0,2%/ngày")}, [DN, DN]).phat_hien     # hai thương nhân
    assert not run("vay", {"lai_cham_tra": F("0,2%/ngày")}, [CN, CN]).phat_hien          # vay: không áp
    assert ids(run("khac", {"lai_cham_tra": F("5%/tháng")}, [CN, CN])) == ["LAI_CHAM_TRA_TRAN"]  # mức chung


# ── PHAT_VI_PHAM_THUONG_MAI_TRAN ──────────────────────────────────────────────
def test_phat_vuot():
    assert ids(run("mua_ban", {"muc_phat_vi_pham": F("phạt 15% giá trị hợp đồng")}, [DN, DN])) == \
        ["PHAT_VI_PHAM_THUONG_MAI_TRAN"]


def test_phat_dung_nguong():
    assert not run("mua_ban", {"muc_phat_vi_pham": F("phạt 8% giá trị phần nghĩa vụ bị vi phạm")}, [DN, DN]).phat_hien


def test_phat_khong_ap_dung():
    kq = run("mua_ban", {"muc_phat_vi_pham": F("phạt 15%")}, [CN, CN])
    assert not kq.phat_hien and kq.da_kiem_tra[0]["ket_qua"] == "khong_ap_dung"
    kq = run("mua_ban", {"muc_phat_vi_pham": F("phạt 15%")}, [CN, DN])
    assert not kq.phat_hien and kq.can_xem_lai                                   # một bên thương nhân
    assert not run("thue_nha", {"muc_phat_vi_pham": F("phạt 15%")}, [DN, DN]).phat_hien
    kq = run("mua_ban", {"muc_phat_vi_pham": F("phạt 15%")}, [DN, DN], ngay="2028-02-01")   # sau hiệu lực
    assert not kq.phat_hien and any("PHAT_VI_PHAM_THUONG_MAI_TRAN" in w for w in kq.warnings)


# ── lao động ──────────────────────────────────────────────────────────────────
def test_thu_viec_vuot_theo_chuc_danh():
    kq = run("lao_dong", {"thoi_gian_thu_viec": F("thử việc 90 ngày"),
                          "chuc_danh": F("chức danh: nhân viên kế toán")})
    assert ids(kq) == ["THU_VIEC_THOI_GIAN_TOI_DA"] and kq.phat_hien[0]["so_lieu"]["nguong"] == 60
    assert ids(run("lao_dong", {"thoi_gian_thu_viec": F("thử việc 200 ngày")})) == ["THU_VIEC_THOI_GIAN_TOI_DA"]


def test_thu_viec_dung_nguong():
    assert not run("lao_dong", {"thoi_gian_thu_viec": F("thử việc 60 ngày"),
                                "chuc_danh": F("vị trí: kỹ sư phần mềm")}).phat_hien
    assert not run("lao_dong", {"thoi_gian_thu_viec": F("thử việc 150 ngày"),
                                "chuc_danh": F("chức danh: Giám đốc điều hành")}).phat_hien


def test_thu_viec_khong_ro_chuc_danh_khong_ket_luan():
    kq = run("lao_dong", {"thoi_gian_thu_viec": F("thử việc 90 ngày")})
    assert not kq.phat_hien and kq.can_xem_lai
    assert not run("lao_dong", {"thoi_gian_thu_viec": F("thử việc 5 ngày")}).can_xem_lai
    assert not run("vay", {"thoi_gian_thu_viec": F("thử việc 200 ngày")}).phat_hien


def test_luong_thu_viec():
    assert ids(run("lao_dong", {"luong_thu_viec": F("bằng 70% mức lương")})) == ["LUONG_THU_VIEC_TOI_THIEU"]
    assert not run("lao_dong", {"luong_thu_viec": F("bằng 85% mức lương")}).phat_hien
    kq = run("lao_dong", {"luong_thu_viec": F("lương thử việc 6.000.000 đồng"),
                          "luong_chinh_thuc": F("mức lương 10.000.000 đồng")})
    assert ids(kq) == ["LUONG_THU_VIEC_TOI_THIEU"] and kq.phat_hien[0]["so_lieu"]["gia_tri"] == 60
    assert not run("thue_nha", {"luong_thu_viec": F("70%")}).phat_hien


def test_lam_them():
    assert ids(run("lao_dong", {"luong_lam_them_ngay_thuong": F("trả 120% lương")})) == ["LUONG_LAM_THEM_NGAY_THUONG"]
    assert not run("lao_dong", {"luong_lam_them_ngay_thuong": F("ít nhất 150%")}).phat_hien
    assert not run("dich_vu", {"luong_lam_them_ngay_thuong": F("120%")}).phat_hien


def test_nghi_hang_nam_ignores_month_condition():
    q = F("Người lao động làm đủ 12 tháng được nghỉ hằng năm 10 ngày làm việc, hưởng nguyên lương")
    assert ids(run("lao_dong", {"nghi_hang_nam": q})) == ["NGHI_HANG_NAM_TOI_THIEU"]
    assert Pa.so_ngay_nghi("nghỉ 12 ngày, thêm 01 ngày mỗi 5 năm") is None          # nhiều mức → không đoán


def test_nghi_hang_nam():
    assert ids(run("lao_dong", {"nghi_hang_nam": F("nghỉ hằng năm 10 ngày làm việc")})) == ["NGHI_HANG_NAM_TOI_THIEU"]
    assert not run("lao_dong", {"nghi_hang_nam": F("nghỉ hằng năm 12 ngày làm việc")}).phat_hien
    assert not run("thue_nha", {"nghi_hang_nam": F("10 ngày")}).phat_hien


def test_khau_tru():
    assert ids(run("lao_dong", {"khau_tru_luong": F("khấu trừ tối đa 50% tiền lương")})) == ["KHAU_TRU_LUONG_TOI_DA"]
    assert not run("lao_dong", {"khau_tru_luong": F("khấu trừ không quá 30%")}).phat_hien
    assert not run("vay", {"khau_tru_luong": F("50%")}).phat_hien


def test_giu_ban_chinh():
    assert ids(run("lao_dong", {"giu_ban_chinh_giay_to": F("nộp bản chính bằng tốt nghiệp")})) == \
        ["CAM_GIU_BAN_CHINH_GIAY_TO"]
    assert not run("lao_dong", {"giu_ban_chinh_giay_to": F("nộp bản sao bằng tốt nghiệp")}).phat_hien
    assert not run("thue_nha", {"giu_ban_chinh_giay_to": F("bản chính")}).phat_hien


def test_bao_dam_bang_tien():
    assert ids(run("lao_dong", {"bao_dam_bang_tien": F("nộp tiền đặt cọc 10.000.000 đồng")})) == ["CAM_BAO_DAM_BANG_TIEN"]
    assert not run("lao_dong", {"bao_dam_bang_tien": F("người lao động được cấp đồng phục")}).phat_hien
    assert not run("dat_coc", {"bao_dam_bang_tien": F("đặt cọc 10.000.000 đồng")}).phat_hien


def test_thoi_han_hdld():
    assert ids(run("lao_dong", {"thoi_han_hop_dong": F("thời hạn 48 tháng")})) == ["THOI_HAN_HDLD_XAC_DINH_TOI_DA"]
    assert not run("lao_dong", {"thoi_han_hop_dong": F("thời hạn 36 tháng")}).phat_hien
    assert not run("thue_nha", {"thoi_han_hop_dong": F("48 tháng")}).phat_hien


def test_khong_thu_viec_hd_duoi_1_thang():
    tv = F("thời gian thử việc 06 ngày")
    assert ids(run("lao_dong", {"thoi_gian_thu_viec": tv, "thoi_han_hop_dong": F("thời hạn 20 ngày", start=300)})) == \
        ["KHONG_THU_VIEC_HD_DUOI_1_THANG"]
    assert not run("lao_dong", {"thoi_gian_thu_viec": tv, "thoi_han_hop_dong": F("thời hạn 01 tháng", start=300)}).phat_hien
    assert not run("lao_dong", {"thoi_gian_thu_viec": tv}).phat_hien                  # không rõ thời hạn: không áp
    assert not run("thue_nha", {"thoi_gian_thu_viec": tv, "thoi_han_hop_dong": F("20 ngày", start=300)}).phat_hien


def test_truong_can_by_type():
    assert {t["key"] for t in E.truong_can("vay")} == {"lai_suat_vay", "lai_qua_han_vay", "muc_phat_vi_pham"}
    assert "muc_phat_vi_pham" not in {t["key"] for t in E.truong_can("lao_dong")}
    assert "lai_cham_tra" in {t["key"] for t in E.truong_can("khac")}
    assert "muc_phat_vi_pham" in {t["key"] for t in E.truong_can("mua_ban")}


# ── bóc trường + gộp ──────────────────────────────────────────────────────────
TEXT = ("HỢP ĐỒNG VAY TIỀN\nĐiều 1. Số tiền vay\nBên A cho Bên B vay 100.000.000 đồng.\n"
        "Điều 3. Lãi suất\nLãi suất cho vay là 3%/tháng, trả vào ngày 05 hằng tháng.\nĐiều 4. Điều khoản khác\n"
        "Hai bên cam kết thực hiện đúng hợp đồng.\n")


class FakeClient:
    def __init__(self, payload):
        self.payload, self.calls = payload, []
        self.chat = self
        self.completions = self

    def create(self, **kw):
        self.calls.append(kw)

        class M:
            pass
        m = M()
        m.choices = [M()]
        m.choices[0].message = M()
        m.choices[0].message.content = json.dumps(self.payload, ensure_ascii=False)
        m.usage = None
        return m


def test_extract_fields_checks_quotes():
    c = FakeClient({"truong": {"lai_suat_vay": {"trich": "Lãi suất cho vay là 3%/tháng", "dieu_khoan": "Điều 3"},
                               "bia": {"trich": "x"}}})
    f, st = A.extract_fields(c, TEXT, "vay")
    assert f["lai_suat_vay"]["dieu_khoan"].startswith("Điều 3") and st["co_trich"] == 1
    c2 = FakeClient({"truong": {"lai_suat_vay": {"trich": "Lãi suất cho vay là 2%/tháng", "dieu_khoan": "Điều 3"}}})
    f2, st2 = A.extract_fields(c2, TEXT, "vay")
    assert not f2 and st2["bo_trich"] == 1                   # câu trích bịa → bỏ, không kết luận


def test_extract_fields_no_call_without_fields(monkeypatch):
    monkeypatch.setattr(E, "truong_can", lambda loai: [])
    c = FakeClient({})
    assert A.extract_fields(c, TEXT, "khac") == ({}, {"goi_llm": False, "truong": 0, "co_trich": 0, "bo_trich": 0})
    assert not c.calls


def _tl(text=TEXT):
    c = FakeClient({"truong": {"lai_suat_vay": {"trich": "Lãi suất cho vay là 3%/tháng", "dieu_khoan": "Điều 3"}}})
    meta = {"loai_hop_dong": {"ma": "vay"}, "cac_ben_v2": VAY_CN, "ngay_ky": "2025-03-01"}
    return A.run(c, text, meta)


def test_merge_rule_replaces_llm_violation_same_spot():
    s = TEXT.index("Lãi suất cho vay")
    llm = {"dieu_khoan": "Điều 3", "trich_dan": "Lãi suất cho vay là 3%/tháng", "danh_gia": "vi_pham", "muc_do": "cao",
           "van_de": "x", "can_cu": [{"p": 0}], "vi_tri": {"start": s, "end": s + 20}}
    other = {"dieu_khoan": "Điều 4", "trich_dan": "Hai bên cam kết", "danh_gia": "rui_ro", "muc_do": "thap",
             "van_de": "y", "can_cu": []}
    res = {"canh_bao": [llm, other], "can_xem_lai": [], "passages": [{"mapc": "m0", "vbqppl": "(Điều 468 Bộ luật số 91/2015/QH13)"}],
           "warnings": []}
    out = A.merge(res, _tl(), TEXT)
    rule = [f for f in out["canh_bao"] if f.get("nguon") == "rule"]
    assert len(rule) == 1 and len(out["canh_bao"]) == 2 and out["tang_luat"]["thay_llm"] == 1
    p = out["passages"][rule[0]["can_cu"][0]["p"]]
    assert "Điều 468" in p["vbqppl"] and "91/2015/QH13" in p["vbqppl"]
    assert "3%/tháng × 12 = 36%/năm" in rule[0]["giai_thich"]
    assert A.merge(res, _tl(), TEXT) == out                  # thuần code, chạy lại ra cùng kết quả


def test_merge_downgrades_llm_violation_when_code_says_within_limit():
    text = TEXT.replace("3%/tháng", "1,5%/tháng")
    s = text.index("Lãi suất cho vay")
    c = FakeClient({"truong": {"lai_suat_vay": {"trich": "Lãi suất cho vay là 1,5%/tháng", "dieu_khoan": "Điều 3"}}})
    tl = A.run(c, text, {"loai_hop_dong": {"ma": "vay"}, "cac_ben_v2": VAY_CN, "ngay_ky": "2025-03-01"})
    llm = {"dieu_khoan": "Điều 3", "trich_dan": "Lãi suất cho vay là 1,5%/tháng", "danh_gia": "vi_pham", "muc_do": "cao",
           "van_de": "x", "can_cu": [{"p": 0}], "vi_tri": {"start": s, "end": s + 20}}
    res = {"canh_bao": [llm], "can_xem_lai": [], "warnings": [],
           "passages": [{"mapc": "m0", "vbqppl": "(Điều 468 Bộ luật số 91/2015/QH13)", "ten": "Lãi suất"}]}
    out = A.merge(res, tl, text)
    assert out["canh_bao"] == [] and out["tang_luat"]["ha_llm"] == 1
    assert "Kiểm bằng code: 18" in out["can_xem_lai"][0]["ly_do_xem_lai"]
    # LLM cùng câu nhưng viện điều khác → vẫn hạ (code đã kiểm đúng câu đó)
    res2 = {**res, "passages": [{"mapc": "m0", "vbqppl": "(Điều 357 Bộ luật số 91/2015/QH13)"}]}
    assert A.merge(res2, tl, text)["canh_bao"] == []
    # chỉ chạm đuôi câu, viện điều khác → giữ
    e = text.index("\n", s)
    llm_duoi = {**llm, "trich_dan": text[s + 25:e], "vi_tri": {"start": s + 25, "end": e}}
    res3 = {**res2, "canh_bao": [llm_duoi]}
    assert len(A.merge(res3, tl, text)["canh_bao"]) == 1


def test_merge_no_rule_output_keeps_result():
    res = {"canh_bao": [{"danh_gia": "vi_pham"}], "can_xem_lai": [], "passages": [], "warnings": []}
    out = A.merge(res, {"phat_hien": [], "can_xem_lai": [], "da_kiem_tra": [], "warnings": [], "stats": {}}, TEXT)
    assert out["canh_bao"] == res["canh_bao"] and out["tang_luat"]["phat_hien"] == 0


def test_run_swallows_errors():
    class Boom:
        chat = None
    out = A.run(Boom(), TEXT, {"loai_hop_dong": {"ma": "vay"}})
    assert out["loi"] and out["phat_hien"] == []


def test_phat_loai_khac():
    kq = run("khac", {"muc_phat_vi_pham": F("tổng mức phạt không quá 12% tiền công")}, [CN, CN])
    assert not kq.phat_hien and kq.da_kiem_tra[0]["ket_qua"] == "khong_ap_dung"
    kq = run("khac", {"muc_phat_vi_pham": F("phạt 12%")}, [DN, DN])
    assert not kq.phat_hien and kq.can_xem_lai                   # loại khác: chỉ xem lại, không kết luận


def test_merge_downgrades_llm_301_between_individuals():
    text = ("HỢP ĐỒNG GIA CÔNG\nĐiều 3. Thời hạn\nBên B chậm giao thì chịu phạt 0,5% tiền công mỗi ngày, "
            "tổng mức phạt không quá 12% tiền công.\nĐiều 4. Khác\nHai bên cam kết thực hiện.\n")
    c = FakeClient({"truong": {"muc_phat_vi_pham": {"trich": "tổng mức phạt không quá 12% tiền công", "dieu_khoan": "Điều 3"},
                               "lai_cham_tra": None}})
    tl = A.run(c, text, {"loai_hop_dong": {"ma": "khac"}, "cac_ben_v2": [CN, CN], "ngay_ky": "2025-06-05"})
    s = text.index("tổng mức phạt")
    llm = {"dieu_khoan": "Điều 3", "trich_dan": "tổng mức phạt không quá 12% tiền công", "danh_gia": "vi_pham",
           "muc_do": "cao", "van_de": "vượt 8%", "can_cu": [{"p": 0}], "vi_tri": {"start": s, "end": s + 30}}
    res = {"canh_bao": [llm], "can_xem_lai": [], "warnings": [],
           "passages": [{"mapc": "m", "vbqppl": "(Điều 301 Luật số 36/2005/QH11)", "ten": "Mức phạt vi phạm"}]}
    out = A.merge(res, tl, text)
    assert out["canh_bao"] == [] and out["tang_luat"]["ha_llm"] == 1
    assert "không áp dụng" in out["can_xem_lai"][0]["ly_do_xem_lai"]


# ── đầu-cuối trong luồng v2 (cờ DOC_REVIEW_RULES) ──────────────────────────────
def test_v2_flow_with_rules_flag(monkeypatch, capsys):
    import yaml
    from services import doc_review as dr
    from services.contract_review import drafts, v2
    from tests.conftest import ScriptedChatClient, assistant

    cases = Path(__file__).resolve().parents[1] / "evaluation" / "review_cases" / "vay_01_lai_vuot_tran"
    text = (cases / "hop_dong.txt").read_text(encoding="utf-8")
    pii_gia = yaml.safe_load((cases / "nhan.yaml").read_text(encoding="utf-8")).get("pii_gia") or []
    monkeypatch.setattr(dr, "WEB_MODE", "off")
    for k in ("DOC_REVIEW_V2", "DOC_REVIEW_RULES", "DOC_REVIEW_PII_MASK", "DOC_REVIEW_QUOTE_CHECK"):
        monkeypatch.setenv(k, "1")
    store = drafts.MemoryDrafts()
    p = v2.prepare(ScriptedChatClient([]), text, store=store, owner="u", source={"type": "text"})
    assert p["loai_hop_dong"]["ma"] == "vay"
    j = lambda o: assistant(json.dumps(o, ensure_ascii=False))
    rules_resp = j({"truong": {"lai_suat_vay": {"trich": "Lãi suất cho vay là 3%/tháng", "dieu_khoan": "Điều 3"}}})
    analysis = j({"loai_van_ban": "Hợp đồng vay tiền", "tieu_de": "HĐ vay", "tom_tat": "Vay.", "cac_ben": [],
                  "y_chinh": [], "thieu_sot": [],
                  "rui_ro": [{"dieu_khoan": "Điều 3", "trich_dan": "Lãi suất cho vay là 3%/tháng", "van_de": "Lãi cao",
                              "muc_do": "cao", "truy_van": "lãi suất vay tối đa"}]})
    verify = j({"ket_luan": [{"id": 0, "danh_gia": "vi_pham", "muc_do": "cao",
                              "can_cu": [{"ma": "N1", "trich": "không được vượt quá 20%/năm"}],
                              "giai_thich": "Vượt [1].", "khuyen_nghi": "Giảm [1]."}]})
    client = ScriptedChatClient([rules_resp, analysis, verify])
    hit = {"mapc": "09001000000000003000001600000000000000000004000000000000000046800000000000000000",
           "ten": "Điều 9.1.LQ.468. Lãi suất", "score": 0.9, "source": "phapdien",
           "vbqppl": "(Điều 468 Bộ luật số 91/2015/QH13)", "noidung": "không được vượt quá 20%/năm của khoản tiền vay"}
    ben = next(b["nhan"] for b in p["cac_ben"] if b["ma"] == "ben_vay")
    evs = list(v2.analyze_events(dr.review_events, client, lambda q: [hit], store=store, owner="u",
                                 draft_id=p["draft_id"], party=ben))
    assert any(e.get("stage") == "rules" for e in evs)
    res = evs[-1]
    assert res["type"] == "result", res
    vp = [f for f in res["canh_bao"] if f["danh_gia"] == "vi_pham"]
    assert len(vp) == 1 and vp[0]["nguon"] == "rule" and vp[0]["so_lieu"]["gia_tri"] == 36
    assert res["tang_luat"]["phat_hien"] == 1 and res["tang_luat"]["thay_llm"] == 1
    p0 = res["passages"][vp[0]["can_cu"][0]["p"]]
    assert "Điều 468" in p0["vbqppl"]
    blob = json.dumps(client.requests, ensure_ascii=False) + json.dumps(res, ensure_ascii=False) + capsys.readouterr().out
    for v in pii_gia:
        assert v not in blob


def test_v2_flow_rules_flag_off_makes_no_extra_call(monkeypatch):
    from services.contract_review import flags
    monkeypatch.delenv("DOC_REVIEW_RULES", raising=False)
    assert not flags.on(flags.RULES)


def test_merge_rule_replaces_same_topic_llm_risk_only():
    s = TEXT.index("Lãi suất cho vay")
    e = TEXT.index("\n", s)
    p468 = {"mapc": "m0", "vbqppl": "(Điều 468 Bộ luật số 91/2015/QH13)"}
    p_tt = {"mapc": "m1", "vbqppl": "(Điều 5 Thông tư số 13/2014/TT-NHNN)"}
    rr = lambda a, b, p: {"dieu_khoan": "Điều 3", "trich_dan": TEXT[a:b], "danh_gia": "rui_ro", "muc_do": "cao",
                          "van_de": "x", "vi_tri": {"start": a, "end": b}, "can_cu": [{"p": p}]}
    cung_cau_dieu_khac = rr(s, e, 1)                 # cùng câu, viện văn bản khác → cùng chủ đề, rule thay
    cham_mep = rr(s + 20, e, 1)                      # chỉ chạm đuôi phần rule đã đọc ("3%/tháng, trả vào…"), viện văn bản khác
    vien_468 = rr(s + 20, e, 0)                      # chạm câu, viện cùng Điều 468 → rule thay
    res = {"canh_bao": [cung_cau_dieu_khac, cham_mep, vien_468], "can_xem_lai": [], "passages": [p468, p_tt],
           "warnings": []}
    out = A.merge(res, _tl(), TEXT)
    kept = [f for f in out["canh_bao"] if f.get("nguon") != "rule"]
    assert kept == [cham_mep] and out["tang_luat"]["thay_llm"] == 2


# ── Luật BVQLNTD Điều 25 ──────────────────────────────────────────────────────
HKD_CUNG_UNG = {"ma": "ben_cung_ung_dich_vu", "loai_chu_the": "ho_kinh_doanh"}
CN_SU_DUNG = {"ma": "ben_su_dung_dich_vu", "loai_chu_the": "ca_nhan"}


def test_ntd_loai_tru_quyen():
    q = F("Bên B không có quyền giảm tiền dịch vụ hay yêu cầu bồi thường trong mọi trường hợp")
    assert ids(run("dich_vu", {"loai_tru_quyen_khach_hang": q}, [HKD_CUNG_UNG, CN_SU_DUNG])) == ["NTD_LOAI_TRU_QUYEN"]
    # câu không có cụm loại trừ → không kết luận
    assert not run("dich_vu", {"loai_tru_quyen_khach_hang": F("Bên B nghiệm thu trong 3 ngày")},
                   [HKD_CUNG_UNG, CN_SU_DUNG]).phat_hien
    # hai bên kinh doanh → không áp; bên cung ứng là cá nhân → xem lại; ký trước 01/07/2024 → không áp
    assert not run("dich_vu", {"loai_tru_quyen_khach_hang": q},
                   [HKD_CUNG_UNG, {"ma": "ben_su_dung_dich_vu", "loai_chu_the": "doanh_nghiep"}]).phat_hien
    kq = run("dich_vu", {"loai_tru_quyen_khach_hang": q}, [{"ma": "ben_cung_ung_dich_vu", "loai_chu_the": "ca_nhan"},
                                                         CN_SU_DUNG])
    assert not kq.phat_hien and kq.can_xem_lai
    assert not run("dich_vu", {"loai_tru_quyen_khach_hang": q}, [HKD_CUNG_UNG, CN_SU_DUNG], ngay="2024-03-01").phat_hien
    assert not run("vay", {"loai_tru_quyen_khach_hang": q}, [HKD_CUNG_UNG, CN_SU_DUNG]).phat_hien


def test_ntd_don_phuong_thay_doi():
    q = F("Bên A được thay đổi món ăn, sảnh tiệc tương đương mà không cần sự đồng ý của Bên B")
    ben = [{"ma": "ben_cung_ung_dich_vu", "loai_chu_the": "doanh_nghiep"}, CN_SU_DUNG]
    assert ids(run("dich_vu", {"don_phuong_thay_doi": q}, ben)) == ["NTD_DON_PHUONG_THAY_DOI"]
    assert not run("dich_vu", {"don_phuong_thay_doi": F("Hai bên thoả thuận thay đổi thực đơn bằng văn bản")}, ben).phat_hien
    assert not run("mua_ban", {"don_phuong_thay_doi": q}, [{"ma": "ben_ban", "loai_chu_the": "doanh_nghiep"},
                                                          {"ma": "ben_mua", "loai_chu_the": "doanh_nghiep"}]).phat_hien


def test_tach_ve_nhieu_muc_phat():
    q = F("Bên B chậm thanh toán thì chịu phạt 10% giá trị phần nghĩa vụ bị vi phạm; Bên A giao hàng chậm thì chịu "
          "phạt 8% giá trị phần hàng giao chậm.", dieu="Điều 4", start=500)
    kq = run("mua_ban", {"muc_phat_vi_pham": q}, [DN, DN])
    assert ids(kq) == ["PHAT_VI_PHAM_THUONG_MAI_TRAN"]
    f = kq.phat_hien[0]
    assert f["trich_dan"].startswith("Bên B chậm thanh toán") and "8%" not in f["trich_dan"]
    assert f["start"] == 500 and f["end"] == 500 + len(f["trich_dan"])
    assert [d["ket_qua"] for d in kq.da_kiem_tra] == ["dat"] and kq.da_kiem_tra[0]["start"] > 500
    # một vế không đọc được → không đoán
    q2 = F("phạt 10% hoặc 12%; phạt 8%")
    assert not run("mua_ban", {"muc_phat_vi_pham": q2}, [DN, DN]).phat_hien


def test_phat_301_khong_ap_cho_vay_giua_ca_nhan():
    kq = run("vay", {"muc_phat_vi_pham": F("Bên B chịu phạt 12% số tiền chậm trả")}, VAY_CN)
    assert not kq.phat_hien and kq.da_kiem_tra[0]["ket_qua"] == "khong_ap_dung"
    kq = run("vay", {"muc_phat_vi_pham": F("phạt 12%")}, [{"ma": "ben_cho_vay", "loai_chu_the": "doanh_nghiep"},
                                                         {"ma": "ben_vay", "loai_chu_the": "doanh_nghiep"}])
    assert not kq.phat_hien and kq.can_xem_lai                       # vay giữa doanh nghiệp: chỉ xem lại
    assert not run("lao_dong", {"muc_phat_vi_pham": F("phạt 12%")}, [DN, DN]).phat_hien


def test_lai_qua_han_chi_xac_nhan():
    kq = run("vay", {"lai_qua_han_vay": F("Nợ gốc quá hạn chịu lãi bằng 150% lãi suất vay tại Điều 3")}, VAY_CN)
    assert not kq.phat_hien and kq.da_kiem_tra[0]["ket_qua"] == "dat"
    kq = run("vay", {"lai_qua_han_vay": F("lãi quá hạn bằng 200% lãi suất vay")}, VAY_CN)
    assert not kq.phat_hien and kq.can_xem_lai                       # không bao giờ kết luận trái luật
    assert not run("thue_nha", {"lai_qua_han_vay": F("200% lãi suất vay")}, [CN, CN]).can_xem_lai


def test_extract_fields_accepts_plain_string():
    c = FakeClient({"truong": {"lai_suat_vay": "Lãi suất cho vay là 3%/tháng"}})
    f, st = A.extract_fields(c, TEXT, "vay")
    assert f["lai_suat_vay"]["dieu_khoan"].startswith("Điều 3") and st["co_trich"] == 1


def test_merge_downgrades_llm_301_on_civil_loan():
    text = ("HỢP ĐỒNG VAY\nĐiều 6. Phạt\nBên B chịu phạt 12% số tiền chậm trả.\nĐiều 7. Khác\nKhông.\n")
    c = FakeClient({"truong": {"muc_phat_vi_pham": "Bên B chịu phạt 12% số tiền chậm trả."}})
    tl = A.run(c, text, {"loai_hop_dong": {"ma": "vay"}, "cac_ben_v2": VAY_CN, "ngay_ky": "2025-01-01"})
    s = text.index("Bên B chịu phạt")
    llm = {"dieu_khoan": "Điều 6", "trich_dan": "Bên B chịu phạt 12% số tiền chậm trả", "danh_gia": "vi_pham",
           "muc_do": "cao", "van_de": "vượt 8%", "can_cu": [{"p": 0}], "vi_tri": {"start": s, "end": s + 35}}
    p301 = {"mapc": "m", "vbqppl": "(Điều 301 Luật số 36/2005/QH11)"}
    out = A.merge({"canh_bao": [llm], "can_xem_lai": [], "warnings": [], "passages": [p301]}, tl, text)
    assert out["canh_bao"] == [] and "không áp dụng" in out["can_xem_lai"][0]["ly_do_xem_lai"]
    # LLM viện điều khác (vd BLDS 418) → giữ: "không áp dụng" chỉ phủ chính Điều 301
    p418 = {"mapc": "m", "vbqppl": "(Điều 418 Bộ luật số 91/2015/QH13)"}
    out2 = A.merge({"canh_bao": [llm], "can_xem_lai": [], "warnings": [], "passages": [p418]}, tl, text)
    assert len(out2["canh_bao"]) == 1


def test_pham_vi_rule_and_cross_type_metric():
    from evaluation import review_matching as M
    assert A._pham_vi_rule("LAI_CHAM_TRA_TRAN") == "chung" and A._pham_vi_rule("LAI_SUAT_VAY_TRAN") == "rieng"
    res = {"canh_bao": [{"nguon": "rule", "pham_vi_rule": "rieng"}, {"nguon": "rule", "pham_vi_rule": "chung"}, {}]}
    assert M.ap_rule_cheo(res) == 1


# ── đặt cọc: so với mặc định của luật (BLDS Điều 328 khoản 2) ────────────────────
@pytest.mark.parametrize("s,v", [
    ("Nếu Bên A từ chối bán, Bên A trả lại tiền đặt cọc và một khoản tiền tương đương tiền đặt cọc.", 1),
    ("Nếu Bên A không cho thuê, Bên A trả lại tiền đặt cọc và một khoản tiền bằng tiền đặt cọc.", 1),
    ("Nếu Bên A từ chối bán xe, Bên A chỉ phải hoàn trả cho Bên B số tiền đặt cọc đã nhận.", 0),
    ("Nếu bên nhận cọc từ chối, phải trả gấp đôi tiền cọc.", 1),
    ("Nếu Bên B từ chối bán, Bên B phải trả lại tiền đặt cọc và bồi thường thêm cho Bên A gấp 05 lần tiền đặt cọc.", 5),
])
def test_coc_ben_nhan(s, v):
    assert Pa.coc_ben_nhan(s).them == v


@pytest.mark.parametrize("s", [
    "Nếu Bên B từ chối bán hoặc giao không đủ hàng vì bất kỳ lý do gì, kể cả thời tiết, Bên B trả lại cọc và một khoản tương đương tiền cọc.",
    "Bên A trả lại tiền đặt cọc và một khoản tiền tương đương tiền đặt cọc.",          # không có điều kiện kích hoạt
    "Nếu Bên A từ chối bán, Bên A trả lại cọc và phạt thêm 10.000.000 đồng.",           # khoản thêm không quy ra bội số
    "Nếu Bên A từ chối bán, hai bên thương lượng.",
])
def test_coc_ben_nhan_no_guess(s):
    assert Pa.coc_ben_nhan(s) is None


def test_coc_ben_dat():
    assert Pa.coc_ben_dat("Nếu Bên B từ chối mua, tiền đặt cọc thuộc về Bên A.").them == 0
    assert Pa.coc_ben_dat("Nếu Bên A từ chối mua, Bên A mất tiền đặt cọc.").them == 0
    x = Pa.coc_ben_dat("Nếu Bên B từ chối mua xe, Bên B mất toàn bộ tiền đặt cọc và phải nộp thêm cho Bên A khoản phạt "
                       "30.000.000 đồng.")
    assert x.them is None and x.nguyen_van == "30.000.000 đồng"
    # điều kiện bị mở rộng → không còn là trường hợp "từ chối" của luật → không kết luận (để LLM)
    assert Pa.coc_ben_dat("Nếu Bên B không ký hợp đồng thuê vì bất kỳ lý do gì, kể cả khi Bên A thay đổi giá thuê, "
                          "Bên B mất toàn bộ tiền đặt cọc.") is None


def _coc(nhan=None, dat=None, loai="dat_coc"):
    f = {}
    if nhan:
        f["coc_ben_nhan_tu_choi"] = F(nhan, start=300)
    if dat:
        f["coc_ben_dat_tu_choi"] = F(dat, start=100)
    return run(loai, f, cac_ben=[CN, CN])


def test_coc_default_is_checked_not_flagged():
    kq = _coc(nhan="Nếu Bên A từ chối bán, Bên A trả lại tiền đặt cọc và một khoản tiền tương đương tiền đặt cọc.",
              dat="Nếu Bên B từ chối mua, tiền đặt cọc thuộc về Bên A.")
    assert kq.bat_loi == [] and kq.phat_hien == [] and kq.can_xem_lai == []
    assert sorted(d["rule_id"] for d in kq.da_kiem_tra if d.get("mac_dinh")) == ["COC_BEN_DAT_TU_CHOI",
                                                                                    "COC_BEN_NHAN_TU_CHOI"]


def test_coc_lower_than_default_disadvantages_depositor():
    kq = _coc(nhan="Nếu Bên A từ chối bán xe, Bên A chỉ phải hoàn trả cho Bên B số tiền đặt cọc đã nhận.")
    [b] = kq.bat_loi
    assert b["ben"] == "ben_dat_coc" and b["danh_gia"] == "bat_loi" and kq.phat_hien == []   # không bao giờ trái luật
    assert "0 lần" in b["van_de"] and b["can_cu"][0]["dieu"] == 328


def test_coc_higher_than_default_disadvantages_receiver_and_extra_penalty_depositor():
    kq = _coc(nhan="Nếu Bên B từ chối bán, Bên B phải trả lại tiền đặt cọc và bồi thường thêm cho Bên A gấp 05 lần "
                   "tiền đặt cọc.",
              dat="Nếu Bên B từ chối mua xe, Bên B mất toàn bộ tiền đặt cọc và phải nộp thêm khoản phạt 30.000.000 đồng.")
    assert sorted((b["rule_id"], b["ben"]) for b in kq.bat_loi) == [("COC_BEN_DAT_TU_CHOI", "ben_dat_coc"),
                                                                     ("COC_BEN_NHAN_TU_CHOI", "ben_nhan_dat_coc")]
    assert any("30.000.000 đồng" in b["van_de"] for b in kq.bat_loi)


def test_coc_rules_only_for_deposit_contracts():
    kq = _coc(nhan="Nếu Bên A từ chối bán xe, Bên A chỉ phải hoàn trả cho Bên B số tiền đặt cọc đã nhận.", loai="mua_ban")
    assert kq.bat_loi == [] and kq.da_kiem_tra == []


def test_late_interest_150_marks_default():
    kq = run("vay", {"lai_qua_han_vay": F("Nợ gốc quá hạn chịu lãi bằng 150% lãi suất tại Điều 3.")})
    [d] = [d for d in kq.da_kiem_tra if d["rule_id"] == "LAI_QUA_HAN_VAY_MAC_DINH"]
    assert d["mac_dinh"] is True
    kq = run("vay", {"lai_qua_han_vay": F("Nợ gốc quá hạn chịu lãi bằng 120% lãi suất tại Điều 3.")})
    assert "mac_dinh" not in [d for d in kq.da_kiem_tra if d["rule_id"] == "LAI_QUA_HAN_VAY_MAC_DINH"][0]


def _res(*fs, passages=()):
    return {"canh_bao": list(fs), "can_xem_lai": [], "passages": list(passages), "warnings": []}


def _llm(dg, trich, dieu="Điều 3"):
    return {"dieu_khoan": dieu, "trich_dan": trich, "danh_gia": dg, "muc_do": "cao", "van_de": "v", "can_cu": [],
            "giai_thich": "g", "khuyen_nghi": "k"}


TXT = ("Điều 3. Xử lý tiền đặt cọc\n1. Nếu Bên B từ chối mua, tiền đặt cọc thuộc về Bên A.\n"
       "2. Nếu Bên A từ chối bán xe, Bên A chỉ phải hoàn trả cho Bên B số tiền đặt cọc đã nhận.\n")


def _tl_coc(party):
    kq = E.run(loai="dat_coc", cac_ben=[CN, CN], ngay_ky="2025-03-01", fields={
        "coc_ben_dat_tu_choi": F("Nếu Bên B từ chối mua, tiền đặt cọc thuộc về Bên A.", start=TXT.index("Nếu Bên B")),
        "coc_ben_nhan_tu_choi": F("Nếu Bên A từ chối bán xe, Bên A chỉ phải hoàn trả cho Bên B số tiền đặt cọc đã nhận.",
                                  start=TXT.index("Nếu Bên A"))})
    return {"phat_hien": kq.phat_hien, "can_xem_lai": kq.can_xem_lai, "da_kiem_tra": kq.da_kiem_tra,
            "warnings": kq.warnings, "stats": {},
            "bat_loi": [{**b, "ben_bi_bat_loi": A.ben_tuong_doi(b["ben"], party)} for b in kq.bat_loi]}


def test_merge_drops_llm_disadvantage_on_default_clause_and_adds_rule_disadvantage(monkeypatch):
    monkeypatch.setenv("DOC_REVIEW_PARTY_RISK", "1")
    res = _res(_llm("rui_ro", "Nếu Bên B từ chối mua, tiền đặt cọc thuộc về Bên A."),
               _llm("vi_pham", "Bên A chỉ phải hoàn trả cho Bên B số tiền đặt cọc đã nhận"))
    out = A.merge(res, _tl_coc("ben_dat_coc"), TXT)
    assert [(f["danh_gia"], f.get("nguon"), f.get("ben_bi_bat_loi")) for f in out["canh_bao"]] == \
        [("rui_ro", "rule", "nguoi_dung")]                    # LLM "trái luật" trên câu đó bị thay; câu mặc định: bỏ
    tl = out["tang_luat"]
    assert tl["bat_loi"] == 1 and tl["bo_bat_loi_mac_dinh"] == 1 and tl["thay_llm"] == 1 and tl["phat_hien"] == 0
    assert out["passages"][out["canh_bao"][0]["can_cu"][0]["p"]]["mapc"].endswith("32800000000000000000")


def test_merge_rule_disadvantage_for_other_party_hidden_with_party_flag(monkeypatch):
    monkeypatch.setenv("DOC_REVIEW_PARTY_RISK", "1")
    llm = _llm("rui_ro", "Bên A chỉ phải hoàn trả cho Bên B số tiền đặt cọc đã nhận")
    out = A.merge(_res(llm), _tl_coc("ben_nhan_dat_coc"), TXT)
    assert out["canh_bao"] == [llm] and out["tang_luat"]["bat_loi"] == 0
    monkeypatch.delenv("DOC_REVIEW_PARTY_RISK")
    out = A.merge(_res(llm), _tl_coc("ben_nhan_dat_coc"), TXT)       # không lọc theo bên → hiện, ghi bên kia
    assert [(f.get("nguon"), f.get("ben_bi_bat_loi")) for f in out["canh_bao"]] == [("rule", "ben_kia")]


def test_ben_tuong_doi():
    assert A.ben_tuong_doi("ben_dat_coc", "ben_dat_coc") == "nguoi_dung"
    assert A.ben_tuong_doi("ben_dat_coc", "ben_nhan_dat_coc") == "ben_kia"
    assert A.ben_tuong_doi("ben_dat_coc", "trung_lap") is None and A.ben_tuong_doi("ben_dat_coc", None) is None


def test_ten_rule_from_verified_can_cu():
    """Bước 10: tên rule cho mục "đã kiểm tra những gì" lấy từ căn cứ đã xác minh trong YAML, không viết tay."""
    assert A.ten_rule("LAI_SUAT_VAY_TRAN") == "Lãi suất (Bộ luật Dân sự 2015, Điều 468 khoản 1)"
    assert A.ten_rule("KHONG_CO") == "KHONG_CO"
    for r in E.load()[0]:
        assert A.ten_rule(r["id"]) and A.ten_rule(r["id"]) != r["id"]


# ── Báo thừa về trần lãi: code đã đọc chắc mức lãi vay thì bỏ phát hiện của LLM ──
BAO_LAI = "Lãi suất này có thể vượt quá mức lãi suất cho phép theo quy định của pháp luật, gây thiệt hại cho Bên vay."


def _gop_lai(cau, van_de=BAO_LAI, *, doc=None, them="", danh_gia="rui_ro", ben=None, trich=None):
    """Rule đọc `doc` (mặc định cả câu), LLM báo `van_de` ở `trich` → kết quả sau khi gộp."""
    text = f"HỢP ĐỒNG VAY TIỀN\nĐiều 4. Lãi\n4.1. {cau}\n{them}\nĐiều 5. Chậm trả\n5.1. Nợ gốc quá hạn chưa trả chịu lãi bằng 150% lãi suất vay tại Điều 4.\n"
    doc = doc or cau
    i = text.index(doc)
    kq = E.run(loai="vay", cac_ben=ben or VAY_CN, ngay_ky="2026-12-01", fields={"lai_suat_vay": {"trich_dan": doc, "start": i, "end": i + len(doc), "dieu_khoan": "Điều 4"}})
    tl = {"phat_hien": kq.phat_hien, "can_xem_lai": kq.can_xem_lai, "da_kiem_tra": kq.da_kiem_tra, "warnings": [], "bat_loi": [], "stats": {}}
    f = {"dieu_khoan": "Điều 4.1", "trich_dan": trich or doc, "van_de": van_de, "danh_gia": danh_gia, "muc_do": "cao", "can_cu": []}
    res = {"canh_bao": [f] if danh_gia else [], "can_xem_lai": [] if danh_gia else [{k: v for k, v in f.items() if k != "danh_gia"}], "passages": []}
    return A.merge(res, tl, text)


def _bao(r):
    return r["canh_bao"] + r["can_xem_lai"]


@pytest.mark.parametrize("cau", ["Lãi suất vay là 12%/năm, tính trên nợ gốc còn lại.", "Lãi suất vay là 20%/năm.", "Lãi suất 1,5%/tháng."])
@pytest.mark.parametrize("danh_gia", ["rui_ro", "vi_pham", None])
def test_false_alarm_on_loan_rate_is_dropped_when_code_read_it(cau, danh_gia):
    r = _gop_lai(cau, danh_gia=danh_gia)
    assert _bao(r) == [] and r["tang_luat"]["bo_bao_thua_lai"] == 1


@pytest.mark.parametrize("cau", ["Lãi suất vay là 30%/năm.", "Lãi suất 2%/tháng."])
def test_rate_over_the_ceiling_is_still_reported(cau):
    r = _gop_lai(cau)
    assert [(f["nguon"], f["danh_gia"]) for f in r["canh_bao"]] == [("rule", "vi_pham")]


@pytest.mark.parametrize("cau, doc, them", [
    ("Bên vay trả lãi 1%/tháng cộng phí 3%/tháng.", None, ""),                              # đọc cả câu: hai mức, rule không kết luận
    ("Bên vay trả lãi 1%/tháng cộng phí 3%/tháng.", "lãi 1%/tháng", ""),                    # trích thiếu phần phí
    ("Lãi suất 1%/tháng.", None, "4.2. Bên vay trả thêm phí quản lý 3%/tháng."),            # phí nằm ở khoản khác
    ("Lãi suất 1%/tháng.", None, "4.2. Phí hồ sơ: 5.000.000 đồng, trừ thẳng vào tiền vay."),
    ("Lãi suất 1%/tháng.", None, "4.2. Từ tháng thứ ba, lãi suất là 4%/tháng."),
    ("Lãi suất 1%/tháng.", None, "4.2. Mỗi tháng Bên vay trả tiền lãi 3.000.000 đồng."),
    ("Lãi suất 1%.", None, ""), ("Lãi suất theo thoả thuận miệng.", None, ""),              # không đọc chắc được
])
def test_unsure_rate_keeps_the_report(cau, doc, them):
    r = _gop_lai(cau, doc=doc, them=them)
    assert any(f["van_de"] == BAO_LAI for f in _bao(r))


@pytest.mark.parametrize("van_de", [
    "Lãi chậm trả có thể vượt quá mức pháp luật cho phép.", "Lãi quá hạn 150% có thể vượt trần theo quy định.", "Mức phạt cộng với lãi có thể vượt mức cho phép.",
    "Lãi suất và phí có thể vượt mức tối đa theo quy định.", "Lãi suất này cao hơn lãi ngân hàng.", "Lãi suất có thể vượt mức cho phép, ngoài ra không rõ ngày trả lãi.",
    "Trả trước hạn vẫn phải chịu lãi suất vượt quá quy định.",
])
def test_other_interest_findings_are_kept(van_de):
    assert [f["van_de"] for f in _bao(_gop_lai("Lãi suất vay là 12%/năm.", van_de))] == [van_de]


def test_report_kept_when_lender_may_be_a_credit_institution_or_other_clause():
    to_chuc = [{"ma": "ben_cho_vay", "loai_chu_the": "doanh_nghiep"}, {"ma": "ben_vay", "loai_chu_the": "ca_nhan"}]
    assert len(_bao(_gop_lai("Lãi suất vay là 12%/năm.", ben=to_chuc))) == 1
    assert len(_bao(_gop_lai("Lãi suất vay là 12%/năm.", trich="Nợ gốc quá hạn chưa trả chịu lãi bằng 150% lãi suất vay tại Điều 4."))) == 1


# ── Trả nợ trước hạn phải trả đủ lãi: luật cho phép khi vay có kỳ hạn và có lãi (BLDS Điều 470 khoản 2) ──
BAO_TRA_SOM = "Điều khoản này có thể trái quy định về quyền trả nợ trước hạn của bên vay, vì buộc trả đủ lãi cả thời gian chưa sử dụng vốn."
CAU_TRA_SOM = "Bên vay được trả nợ trước hạn, nhưng phải trả toàn bộ tiền lãi theo thời hạn vay."


def _tra_som(cau=CAU_TRA_SOM, van_de=BAO_TRA_SOM, *, ky="Thời hạn vay là 6 tháng, tính từ ngày Bên vay nhận đủ tiền.", lai="Lãi suất vay là 12%/năm.",
             them="", danh_gia="vi_pham", ben="ben_vay", cac_ben=None, trich=None, loai="vay", ngay="2026-12-01", giai_thich=""):
    text = f"HỢP ĐỒNG VAY TIỀN\nĐiều 3. Thời hạn vay và cách trả nợ\n3.1. {ky}\nĐiều 4. Lãi\n4.1. {lai}\nĐiều 6. Trả nợ trước hạn\n6.1. {cau}\n{them}\n"
    meta = {"loai_hop_dong": {"ma": loai}, "cac_ben_v2": cac_ben or VAY_CN, "ngay_ky": ngay, "ben_nguoi_dung": ben}
    tl = A.run(FakeClient({"truong": {}}), text, meta)
    f = {"dieu_khoan": "Điều 6.1", "trich_dan": trich or cau, "van_de": van_de, "giai_thich": giai_thich, "muc_do": "cao", "can_cu": [], "danh_gia": danh_gia}
    res = {"canh_bao": [f], "can_xem_lai": [], "passages": [], "loai_hop_dong": {"ma": loai}}
    return f, tl, A.merge(res, tl, text)


@pytest.mark.parametrize("kw", [
    {}, {"cau": "Bên vay được trả nợ trước hạn, nhưng phải trả đủ tổng tiền lãi theo lịch trả ban đầu. Trả trước một phần thì hai bên thoả thuận lại lịch trả bằng văn bản."},
    {"cau": "Bên B được trả nợ trước hạn nhưng phải trả toàn bộ tiền lãi của thời hạn vay còn lại."},
    {"ky": "Thời hạn vay tính từ ngày Bên vay nhận đủ tiền đến hết ngày 04/07/2027."}, {"lai": "Lãi suất 1%/tháng, trả hằng tháng."},
    {"danh_gia": "rui_ro", "van_de": "Trả toàn bộ lãi khi trả nợ trước hạn trái nguyên tắc tự do hợp đồng và có thể bị Toà án tuyên vô hiệu."},
], ids=["mau", "tra_gop", "vay_02", "den_ngay", "lai_thang", "bat_loi_nhung_noi_vo_hieu"])
def test_full_interest_on_early_repayment_becomes_a_note(kw):
    _, _, out = _tra_som(**kw)
    [x] = out["canh_bao"]
    assert x["danh_gia"] == "rui_ro" and x["rule_id"] == "VAY_TRA_SOM_DU_LAI" and x["dieu_khoan"] == "Điều 6.1" and out["tang_luat"]["ha_tra_som"] == 1
    assert "Luật cho phép" in x["van_de"] and "bất lợi cho bên vay" in x["van_de"] and "không buộc phải sửa" in x["giai_thich"]
    assert "Điều 470" in out["passages"][x["can_cu"][0]["p"]]["vbqppl"] and x["can_cu"][0]["trich"] in SNAP["dieu"][out["passages"][0]["mapc"]]["noidung"]
    assert out["tang_luat"]["phat_hien"] == 0                 # không đếm là "trái luật"


@pytest.mark.parametrize("kw", [
    {"ky": "Khoản vay này không có kỳ hạn. Bên cho vay có quyền đòi lại tiền vay bất cứ lúc nào."},
    {"ky": "Thời hạn vay là 6 tháng.", "them": "6.2. Bên cho vay được quyền đòi lại toàn bộ số tiền vay vào bất kỳ thời điểm nào."},
    {"ky": "Bên vay trả hết nợ khi bên cho vay yêu cầu."},
    {"ky": "Hai bên sẽ bàn về ngày trả sau."},
    {"ky": "Thời hạn vay là 6 tháng.", "them": "Phụ lục: thời hạn vay là 12 tháng."},
    {"lai": "Tiền lãi do hai bên tự thoả thuận miệng."},
    {"lai": "Nợ quá hạn chịu lãi 10%/năm."},
    {"cac_ben": [{"ma": "ben_cho_vay", "loai_chu_the": "to_chuc"}, {"ma": "ben_vay", "loai_chu_the": "ca_nhan"}]},
    {"ngay": "2016-05-01"}, {"loai": "mua_ban"},
], ids=["khong_ky_han", "doi_luc_nao_cung_duoc", "khi_yeu_cau", "khong_ghi_ky_han", "hai_ky_han", "khong_ro_lai", "chi_co_lai_qua_han", "to_chuc", "truoc_2017", "loai_khac"])
def test_early_repayment_rule_not_applied_when_unsure(kw):
    f, tl, out = _tra_som(**kw)
    assert not tl.get("cho_phep") and out["canh_bao"] == [f]


@pytest.mark.parametrize("kw", [
    {"cau": "Bên B được trả nợ trước hạn, nhưng phải thanh toán toàn bộ tiền lãi của cả thời hạn vay và một khoản phí trả trước hạn bằng 5% số tiền gốc trả trước.",
     "van_de": "Phí trả trước hạn 5% cộng toàn bộ lãi là trái luật."},
    {"cau": CAU_TRA_SOM + " Ngoài ra Bên vay chịu phạt 10% số tiền trả sớm.", "trich": "Ngoài ra Bên vay chịu phạt 10% số tiền trả sớm.", "van_de": "Mức phạt trả sớm trái luật."},
    {"cau": CAU_TRA_SOM + " Ngoài ra Bên vay chịu phạt 10% số tiền trả sớm."},
    {"them": "6.2. Phí trả nợ trước hạn là 5% số tiền trả trước.", "trich": "Phí trả nợ trước hạn là 5% số tiền trả trước.", "van_de": "Phí trả nợ trước hạn cộng thêm lãi là trái luật."},
    {"van_de": "Buộc trả đủ lãi khi trả nợ trước hạn là trái luật, và mức lãi vượt trần 20%/năm."},
    {"van_de": "Điều khoản không nói cách thông báo.", "danh_gia": "rui_ro"},
    {"van_de": "Trả nợ trước hạn vẫn phải trả đủ lãi, bất lợi cho bên vay.", "danh_gia": "rui_ro"},
], ids=["phi_cung_cau", "phat_cau_khac", "cung_khoan_co_phat", "phi_khoan_khac", "lai_vuot_tran", "chuyen_khac", "bat_loi_dung_muc"])
def test_early_repayment_other_findings_survive(kw):
    f, _, out = _tra_som(**kw)
    assert out["canh_bao"] == [f] and not out["tang_luat"].get("ha_tra_som")


def test_early_repayment_note_has_no_forced_edit(monkeypatch):
    """Lưu ý không kèm câu sửa, không kèm "sửa điều khoản này trước khi ký"; bất lợi cho bên kia thì không hiện (cờ theo bên)."""
    from services.contract_review import remedies as R
    _, _, out = _tra_som()
    for tt in ("chua_ky", "da_ky", "tranh_chap", "khong_ro"):
        [x] = R.apply(out, tt)["canh_bao"]
        assert {h["bien_phap"] for h in x["huong_xu_ly"]} == {"TRA_SOM_THUONG_LUONG"} and not R.can_sua(x)
    monkeypatch.setenv("DOC_REVIEW_PARTY_RISK", "1")
    assert _tra_som(ben="ben_cho_vay")[2]["canh_bao"] == [] and len(_tra_som(ben="trung_lap")[2]["canh_bao"]) == 1


def test_early_repayment_rule_waits_for_unconfirmed_handwriting():
    from services.contract_review import handwriting as H
    _, tl, _ = _tra_som()
    for sp in tl["cho_phep"][0]["doc_tu"]:                     # câu trả sớm, kỳ hạn, mức lãi: chỗ nào là chữ viết tay chưa xác nhận cũng thôi
        assert H.chan_rule(tl, [sp])["cho_phep"] == []
    assert len(H.chan_rule(tl, [(0, 3)])["cho_phep"]) == 1


# ── Lãi chậm trả đúng mức Điều 466 khoản 5 (rules/cham_tra.py): không trái luật, LLM báo ở đúng câu đó thì bỏ ──
QH = "Nợ gốc quá hạn chưa trả chịu lãi bằng 150% lãi suất vay tại Điều 4, tương ứng với thời gian chậm trả."
LL = ("Tiền lãi tính theo Điều 4 mà đến hạn chưa trả thì Bên vay phải trả đủ, và phải trả thêm lãi trên số tiền lãi chậm trả đó "
      "theo mức lãi suất quy định tại khoản 2 Điều 468 Bộ luật Dân sự năm 2015.")
BAO_QH = "Lãi suất chậm trả 150% của 18%/năm = 27%/năm, vượt trần 20%/năm theo Bộ luật Dân sự, có thể bị vô hiệu phần vượt quá."
BAO_LL = "Điều khoản này có thể dẫn đến việc tính lãi trên lãi (lãi kép), không phù hợp với quy định pháp luật dân sự về lãi suất chậm trả."


def _cham(cho="5.1", van_de=None, *, qh=QH, ll=LL, lai="Lãi suất vay là 18%/năm, tính trên nợ gốc chưa trả.", them="", o="can_xem_lai", danh_gia="vi_pham",
          cac_ben=None, loai="vay", ngay="2027-01-02", giai_thich="", truong=None):
    text = f"HỢP ĐỒNG VAY TIỀN\nĐiều 4. Lãi\n4.1. {lai}\nĐiều 5. Chậm trả\n5.1. {qh}\n5.2. {ll}\n{them}\n"
    tl = A.run(FakeClient({"truong": truong or {}}), text, {"loai_hop_dong": {"ma": loai}, "cac_ben_v2": cac_ben or VAY_CN, "ngay_ky": ngay, "ben_nguoi_dung": "ben_vay"})
    f = {"dieu_khoan": f"Điều {cho}", "trich_dan": qh if cho == "5.1" else ll, "van_de": van_de or (BAO_QH if cho == "5.1" else BAO_LL), "muc_do": "cao",
         "giai_thich": giai_thich, "can_cu": [], **({"danh_gia": danh_gia} if o == "canh_bao" else {})}
    res = {"canh_bao": [], "can_xem_lai": [], "passages": [], "loai_hop_dong": {"ma": loai}, o: [f]}
    return f, tl, A.merge(res, tl, text)


@pytest.mark.parametrize("o", ["canh_bao", "can_xem_lai"])
@pytest.mark.parametrize("kw", [
    {}, {"cho": "5.2"}, {"lai": "Lãi suất vay là 20%/năm."}, {"lai": "Lãi suất 1,5%/tháng, trả hằng tháng."}, {"qh": "Nợ gốc quá hạn chịu lãi 27%/năm."},
    {"qh": "Nợ gốc quá hạn chịu lãi bằng 120% mức lãi suất cho vay."}, {"cho": "5.2", "ll": "Bên vay trả thêm lãi 10%/năm trên số tiền lãi chậm trả."},
    {"them": "5.3. Tiền lãi còn nợ không được cộng vào nợ gốc và không tính thêm lãi."}, {"them": "5.3. Bên vay không phải chịu phạt hay phí khi chậm trả."},
    {"cho": "5.2", "giai_thich": "Pháp luật chỉ cho phép tính lãi trên nợ gốc, không cho phép tính lãi trên lãi đã quá hạn."},
], ids=["150", "lai_tren_lai", "dung_tran", "lai_thang", "ghi_nam", "120", "10_nam", "khong_nhap_goc", "khong_phat", "giai_thich"])
def test_late_interest_within_article_466_is_not_reported(kw, o):
    _, tl, out = _cham(o=o, **kw)
    assert {c["rule_id"] for c in tl["cho_phep"]} == {"VAY_LAI_QUA_HAN_DUNG_MUC", "VAY_LAI_TREN_LAI_DUNG_MUC"}
    assert out["canh_bao"] == [] and out["can_xem_lai"] == [] and out["tang_luat"]["bo_cham_tra"] == 1


@pytest.mark.parametrize("kw", [
    {"qh": QH.replace("150", "200")}, {"qh": "Nợ gốc quá hạn chịu lãi 28%/năm."}, {"qh": "Nợ gốc quá hạn chịu lãi 0,3%/ngày."},
    {"lai": "Lãi suất vay là 21%/năm."}, {"lai": "Lãi suất vay là 3%/tháng."}, {"lai": "Lãi suất do hai bên thoả thuận sau."}, {"lai": "Lãi suất vay là 12%/năm, từ tháng thứ tư là 18%/năm."},
    {"lai": "Lãi suất vay là 12%/năm. Ngoài ra mỗi tháng trả thêm tiền lãi 500.000 đồng."}, {"lai": "Lãi suất vay là 12%/năm. Phí quản lý là 1%/tháng."},
    {"them": "5.3. Tiền lãi chậm trả được nhập vào nợ gốc để tính lãi kỳ sau."}, {"them": "5.3. Bên vay chịu lãi kép."},
    {"cho": "5.2", "ll": "Bên vay phải trả thêm lãi 12%/năm trên số tiền lãi chậm trả."}, {"cho": "5.2", "ll": "Bên vay trả lãi trên tiền lãi chậm trả bằng 150% mức quy định tại khoản 2 Điều 468."},
    {"cho": "5.2", "ll": "Bên vay trả lãi trên tiền lãi chậm trả gấp đôi mức quy định tại khoản 2 Điều 468."}, {"qh": "Nợ gốc và tiền lãi quá hạn chịu lãi bằng 150% lãi suất vay."},
    {"them": "5.3. Bên vay chậm trả còn chịu phạt 5% số tiền chậm trả."}, {"them": "5.3. Phí nhắc nợ là 200.000 đồng mỗi lần."}, {"them": "Điều 6. Khác\n6.1. Quá hạn 10 ngày thì Bên vay bồi thường 3.000.000 đồng."},
    {"cac_ben": [{"ma": "ben_cho_vay", "loai_chu_the": "to_chuc"}, {"ma": "ben_vay", "loai_chu_the": "ca_nhan"}]},
    {"cac_ben": [{"ma": "ben_cho_vay", "loai_chu_the": "khong_ro"}, {"ma": "ben_vay", "loai_chu_the": "ca_nhan"}]},
    {"ngay": "2016-05-01"}, {"loai": "mua_ban"},
], ids=["200", "28_nam", "ngay", "vay_21", "vay_36", "khong_ro_lai", "hai_muc", "them_tien_lai", "phi_thang", "nhap_goc", "lai_kep", "lai_lai_12", "lai_lai_150", "gap_doi", "goc_va_lai",
        "phat", "phi", "boi_thuong", "to_chuc", "khong_ro_ben", "truoc_2017", "loai_khac"])
def test_late_interest_still_reported_when_over_or_unsure(kw):
    f, _, out = _cham(o="canh_bao", **kw)
    assert out["canh_bao"] == [f] and not out["tang_luat"].get("bo_cham_tra")


@pytest.mark.parametrize("van_de", [
    "Lãi quá hạn tạo gánh nặng cho bên vay nếu chậm trả lâu.", "Điều khoản không nêu cách thông báo khi lãi chậm trả phát sinh, có thể trái luật.",
    "Lãi chậm trả cộng với phí có thể vượt trần.", "Điều khoản này trái luật vì không cho bên vay gia hạn."])
def test_other_findings_on_late_interest_clause_survive(van_de):
    f, _, out = _cham(van_de=van_de, o="canh_bao", danh_gia="rui_ro")
    assert out["canh_bao"] == [f]


def test_finding_on_another_clause_survives_late_interest_rule():
    text_f, tl, _ = _cham()
    text = f"HỢP ĐỒNG VAY TIỀN\nĐiều 4. Lãi\n4.1. Lãi suất vay là 18%/năm, tính trên nợ gốc chưa trả.\nĐiều 5. Chậm trả\n5.1. {QH}\n5.2. {LL}\n\n"
    f = {**text_f, "trich_dan": "Lãi suất vay là 18%/năm, tính trên nợ gốc chưa trả.", "dieu_khoan": "Điều 4.1", "danh_gia": "vi_pham"}
    assert A.merge({"canh_bao": [f], "can_xem_lai": [], "passages": []}, tl, text)["canh_bao"] == [f]


def test_overdue_200_percent_is_reported_even_if_llm_is_silent():
    qh = QH.replace("150", "200")
    tr = {"lai_qua_han_vay": {"trich": qh, "dieu_khoan": "Điều 5"}}
    text = f"HỢP ĐỒNG VAY TIỀN\nĐiều 4. Lãi\n4.1. Lãi suất vay là 18%/năm.\nĐiều 5. Chậm trả\n5.1. {qh}\n"
    tl = A.run(FakeClient({"truong": tr}), text, {"loai_hop_dong": {"ma": "vay"}, "cac_ben_v2": VAY_CN, "ngay_ky": "2027-01-02"})
    [x] = A.merge({"canh_bao": [], "can_xem_lai": [], "passages": []}, tl, text)["can_xem_lai"]
    assert x["trich_dan"].startswith("Nợ gốc quá hạn") and "200" in x["ly_do_xem_lai"]


def test_late_interest_rule_waits_for_unconfirmed_handwriting():
    from services.contract_review import handwriting as H
    _, tl, _ = _cham()
    for c in tl["cho_phep"]:
        for sp in c["doc_tu"]:
            assert all(x["rule_id"] != c["rule_id"] for x in H.chan_rule(tl, [sp])["cho_phep"])


@pytest.mark.parametrize("cau, thoi", [
    ("Khoản vay này không tính lãi.", True), ("Khoản vay này không tính lãi. Trường hợp Bên vay chậm trả thì áp dụng Điều 5.", True),
    ("Từ ngày ký giấy này đến ngày đến hạn, nợ gốc chưa trả không tính lãi.", True), ("Bên vay không phải trả lãi.", True), ("Vay không lãi.", True),
    ("Không tính lãi trong 3 tháng đầu.", False), ("Không tính lãi, trừ khi bên cho vay yêu cầu.", False), ("Không tính lãi tháng đầu, sau đó theo thoả thuận.", False),
    ("Lãi suất do hai bên thoả thuận miệng.", False), ("Lãi suất không cố định.", False)])
def test_no_interest_clause_needs_no_rate_check(cau, thoi):
    text = f"HỢP ĐỒNG VAY TIỀN\nĐiều 4. Lãi\n4.1. {cau}\n"
    tl = A.run(FakeClient({"truong": {"lai_suat_vay": {"trich": cau, "dieu_khoan": "Điều 4"}}}), text,
               {"loai_hop_dong": {"ma": "vay"}, "cac_ben_v2": VAY_CN, "ngay_ky": "2027-01-02"})
    out = A.merge({"canh_bao": [], "can_xem_lai": [], "passages": []}, tl, text)
    assert [x["van_de"] for x in out["can_xem_lai"]] == ([] if thoi else ["Cần đối chiếu với Bộ luật Dân sự 2015 Điều 468"])
