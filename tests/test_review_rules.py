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
    if rule["doc"] == "co_mat":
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
