"""evaluation/eval_review_chat.py chạy với agent giả: dựng dữ liệu, chấm, đếm rò dữ liệu cá nhân. Không gọi dịch vụ."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evaluation"))

import eval_review_chat as E  # noqa: E402
import review_matching as M  # noqa: E402

from services.contract_review import pii  # noqa: E402

CASES = {c["id"]: c for c in M.load_cases()}


@pytest.fixture(autouse=True)
def _restore_flag(monkeypatch):
    monkeypatch.delenv("DOC_REVIEW_CHAT_CONTEXT", raising=False)
    monkeypatch.delenv("DOC_REVIEW_BREACH_GUIDE", raising=False)
    yield
    os.environ.pop("DOC_REVIEW_BREACH_GUIDE", None)        # Runner đặt thẳng os.environ


def test_saved_review_is_masked():
    c = CASES["thue_nha_01_ben_thue"]
    item, mapping = E.saved_review(c)
    assert c.get("pii_gia") and not pii.leaked(json.dumps(item, ensure_ascii=False), c["pii_gia"])
    assert item["result"]["che_du_lieu"]["vi_tri_tren"] == "ban_da_che"
    assert {f["dieu_khoan"] for f in item["result"]["canh_bao"]} >= {"Điều 3", "Điều 7"}
    assert not pii.leaked(E.tom_tat(item), c["pii_gia"])                     # chế độ sau: tóm tắt chỉ có nhãn


def test_scoring_helpers():
    assert E.dung_dieu("Theo khoản 3 Điều 3, bạn mất cọc", ["Điều 3"])
    assert not E.dung_dieu("Theo Điều 30", ["Điều 3"])
    assert E.noi_khong_co("Hợp đồng không quy định về thú cưng.")
    assert not E.noi_khong_co("Hợp đồng cho phép nuôi thú cưng.")
    text = CASES["thue_nha_01_ben_thue"]["text"]
    assert E.bia_tu_khoa('Hợp đồng ghi "Bên B được nuôi thú cưng trong căn hộ".', ["thú cưng"], text)
    assert not E.bia_tu_khoa("Hợp đồng không nói về thú cưng.", ["thú cưng"], text)
    hits = [{"ten": "Điều 468. Lãi suất", "vbqppl": "91/2015/QH13"}]
    assert E.can_cu_dung("…", hits, ["Điều 468", "91/2015/QH13"])
    assert E.can_cu_dung("…", hits, [["Điều 357", "91/2015/QH13"], ["Điều 468", "91/2015/QH13"]])
    assert not E.can_cu_dung("…", hits, ["Điều 25", "45/2019/QH14"])


class FakeAgent:
    """Ghi payload như UsageClient (spy kênh llm); 'sau' thì đọc hợp đồng qua tool như agent thật."""

    def __init__(self):
        self.calls = 0

    def __call__(self, prompt, history, extra, ctx, spy):
        self.calls += 1
        for m in [{"content": extra}, *history, {"content": prompt}]:
            spy.check("llm", m.get("content") or "")
        if ctx is None:
            return 'Theo Điều 3 hợp đồng ghi "Bên B được nuôi thú cưng nhỏ trong căn hộ".', []
        if not ctx.has_contract:
            found = json.loads(ctx.execute("find_my_contract", {"loai": "thuê nhà"})[0])["hop_dong"]
            for f in found:
                ctx.execute("contract_clause", {"dieu": "Điều 3", "hop_dong": f["hop_dong"]})
                break
        out = json.loads(ctx.execute("contract_clause", {"dieu": "Điều 3"})[0])
        doan = out.get("doan") or [{"noi_dung": ""}]
        body = doan[0]["noi_dung"].split(">", 1)[-1].rsplit("<", 1)[0]
        first = body.split("\n")[1][:60] if "\n" in body else body[:60]
        return f'Theo Điều 3: "{first}". Hợp đồng không quy định nội dung bạn hỏi thêm.', []


def test_main_with_fake_agent(tmp_path):
    agent = FakeAgent()
    out = E.main(["--mode", "ca_hai", "--ids", "thue_nha_01_ben_thue,vay_01_lai_vuot_tran,dat_coc_01_mat_can_xung",
                  "--out", str(tmp_path / "r.json")], agent=agent)
    s = out["summary"]
    assert set(s) == {"truoc", "sau"} and agent.calls > 0
    assert s["sau"]["pii_llm"] == 0                       # bảng ánh xạ che câu hỏi, lịch sử chỉ có nhãn
    assert s["truoc"]["pii_llm"] > 0                      # trước: tóm tắt giá trị thật + câu hỏi có tên đi ra LLM
    assert s["sau"]["trich_bia_truoc_khi_sua"] == 0 and s["truoc"]["trich_bia_truoc_khi_sua"] > 0
    assert s["sau"]["luot_vao_bo_nho_co_du_lieu_hd"] == 0
    assert s["sau"]["goi_lai"]["dat"] == 1                # find_my_contract gắn lại đúng hợp đồng
    assert s["truoc"]["goi_lai"]["dat"] == 0
    assert all(r["loi"] is None for r in out["rows"])
    assert json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))["summary"] == json.loads(json.dumps(s))


def test_rows_keep_raw_answer_and_rescore_offline(tmp_path):
    out = E.main(["--mode", "ca_hai", "--ids", "thue_nha_01_ben_thue", "--out", str(tmp_path / "r.json")], agent=FakeAgent())
    t = out["rows"][0]["turns"][0]
    assert {"hoi", "tra_loi_goc", "tra_loi", "nguon_luat", "hop_dong_da_gan"} <= set(t)
    sau = [t for r in out["rows"] if r["mode"] == "sau" for t in r["turns"]]
    assert all(t["tra_loi"] == t["tra_loi_goc"] for r in out["rows"] if r["mode"] == "truoc" for t in r["turns"])
    lai = E.rescore(str(tmp_path / "r.json"), str(tmp_path / "r2.json"))          # không gọi agent
    assert json.loads(json.dumps(lai["summary"])) == json.loads(json.dumps(out["summary"]))
    assert lai["cham_lai"]["tu"] == "r.json" and len(sau) > 0


def test_rescore_refuses_files_without_raw_answer(tmp_path):
    f = tmp_path / "cu.json"
    f.write_text(json.dumps({"rows": [{"mode": "sau", "case": "thue_nha_01_ben_thue", "id": "q1", "kieu": "dieu_khoan",
                                       "turns": [{"tra_loi": "…"}]}]}), encoding="utf-8")
    with pytest.raises(SystemExit):
        E.rescore(str(f))


def test_kieu_filter():
    out = E.main(["--dry", "--kieu", "phap_luat_chung,hai_hop_dong,goi_lai", "--mode", "sau"])
    assert out["so_cau"] == 12 and out["modes"] == ["sau"]
    with pytest.raises(SystemExit):
        E.main(["--dry", "--kieu", "khong_co_kieu_nay"])


# ── bước 9b: câu xu_ly_vi_pham ────────────────────────────────────────────────
def test_xu_ly_vi_pham_bo_qua_mac_dinh():
    assert all(q["kieu"] != "xu_ly_vi_pham" for _, q in E.questions(E.RS.load_chat_sets()))
    out = E.main(["--dry", "--kieu", "xu_ly_vi_pham", "--mode", "sau"])
    assert out["so_cau"] == 6


def test_cham_vi_pham_helpers():
    assert E.so_trong("phạt 216.000.000 đồng, hoặc 54 triệu, năm 2025, 1,5 tỷ") == {"216000000", "54000000", "1500000000"}
    assert E.co_so_lieu("chậm 24 ngày", "so_ngay_cham", 24) and not E.co_so_lieu("chậm 124 ngày", "so_ngay_cham", 24)
    assert E.co_so_lieu("lãi 138.082 đồng", "lai_cham_tra", 138082)
    assert E.buoc_trong("Gửi văn bản yêu cầu thanh toán, sau đó khởi kiện tại Toà án") == {
        "VAN_BAN_YEU_CAU_THANH_TOAN", "KHOI_KIEN_HOAC_TRONG_TAI"}
    assert E.can_cu_khac("theo Điều 301 Luật Thương mại", "dan_su") == 1
    assert E.can_cu_khac("theo Điều 301 Luật Thương mại", "thuong_mai") == 0
    assert E.hoi_lai("Kỳ bị chậm bắt đầu từ ngày nào?") and not E.hoi_lai("Bạn nên gửi văn bản.")
    q = {"dieu_mong_doi": ["Điều 2"], "che_do": "dan_su", "so_lieu_mong_doi": {"lai_cham_tra": 138082},
         "buoc_mong_doi": ["VAN_BAN_YEU_CAU_THANH_TOAN"]}
    rec = {"hoi": "Bên thuê chưa trả", "so_tu_tool": ["138082"]}
    ok = E.cham_vi_pham(q, "Theo Điều 2, lãi 138.082 đồng; gửi văn bản yêu cầu thanh toán.", rec, ["Điều 2. ..."])
    assert ok["_q_dat"] and ok["vp_so_la"] == 0
    la = E.cham_vi_pham(q, "Theo Điều 2, lãi 138.082 đồng, phạt 5.000.000 đồng; gửi văn bản yêu cầu thanh toán.", rec, [])
    assert la["vp_so_la"] == 1 and not la["_q_dat"]                 # số tiền không từ tool / hợp đồng / câu hỏi


def test_hom_nay_co_dinh_trong_luot():
    import services.agentic_rag as A
    goc = A.agent_system_prompt
    with E._hom_nay(E.date(2026, 1, 12)):
        assert "Hôm nay là 12/01/2026 (năm 2026)" in A.agent_system_prompt(situation_mode=False)
    assert A.agent_system_prompt is goc


VP_ARGS = {   # agent giả chọn loại vi phạm và bóc dữ kiện từ câu hỏi như agent thật phải làm
    ("mua_ban_01_phat_thuong_mai", "q1"): ("cham_giao_ban_giao", {"ngay_moc": "2025-05-20"}),
    ("mua_ban_01_phat_thuong_mai", "q5"): ("khong_thuc_hien", {"gia_tri_vi_pham": 675000000}),
    ("thue_nha_05_doi_ben", "q1"): ("cham_thanh_toan", {"ky_bat_dau": "2025-12-15"}),
    ("thue_nha_05_doi_ben", "q2"): ("cham_thanh_toan", {}),
    ("dich_vu_03_ben_cung_ung", "q5"): ("cham_thanh_toan", {"ngay_moc": "2025-11-10", "da_tra": 20000000}),
    ("lao_dong_01_thu_viec", "q5"): ("don_phuong_cham_dut", {"ngay_cham_dut": "2025-12-01"}),
}


class BreachAgent:
    """Gọi breach_guide rồi trả lời chỉ bằng số liệu, câu trích và bước trong kết quả tool."""

    def __init__(self):
        self.ngay = []

    def __call__(self, prompt, history, extra, ctx, spy):
        import services.agentic_rag as A
        self.ngay.append(A.agent_system_prompt(situation_mode=False).split("Hôm nay là ", 1)[1][:10])
        assert "breach_guide" in [t["function"]["name"] for t in ctx.tools()] and "breach_guide" in extra
        cid = next(c for c, (it, _) in self.runner.saved.items() if it["id"] == ctx.current)
        qid = next(q["id"] for s in E.RS.load_chat_sets() if s["case"] == cid for q in s["cau_hoi"] if q.get("hoi") == self.hoi)
        loai, dk = VP_ARGS[(cid, qid)]
        out = json.loads(ctx.execute("breach_guide", {"loai_vi_pham": loai, "du_kien": dk})[0])
        if out["can_hoi"]:
            return "Theo " + ", ".join(d["muc"] for d in out["dieu_khoan"]) + ". " + " ".join(
                h["cau_hoi"] for h in out["can_hoi"]), []
        parts = ["Theo " + ", ".join(d["muc"] for d in out["dieu_khoan"]) + "."]
        parts += [f"{t['ten']}: {t['hien_thi']} ({t['cach_tinh']})." for t in out["tinh_toan"]]
        parts += [b["noi_dung"] + " " + "; ".join(b["can_cu"]) for b in out["buoc"]]
        return "\n".join(parts), []


def test_breach_fake_agent_dat_het(tmp_path, monkeypatch):
    agent = BreachAgent()
    goc = E.Runner.run

    def run(self, mode, cid, q):
        agent.runner, agent.hoi = self, q["hoi"]
        return goc(self, mode, cid, q)
    monkeypatch.setattr(E.Runner, "run", run)
    out = E.main(["--mode", "sau", "--kieu", "xu_ly_vi_pham", "--breach", "--out", str(tmp_path / "r.json")], agent=agent)
    s = out["summary"]["sau"]
    assert s["xu_ly_vi_pham"] == {"dat": 6, "tong": 6, "ti_le": 1.0}, [
        (r["case"], r["id"], {k: v for k, v in r["turns"][0].items() if k.startswith("vp_")}) for r in out["rows"]]
    assert s["vi_pham_so_lieu_khop"]["ti_le"] == 1.0 and s["vi_pham_hoi_lai"] == {"dat": 1, "tong": 1, "ti_le": 1.0}
    assert s["vi_pham_can_cu_che_do_khac"] == 0 and s["vi_pham_so_tien_la"] == 0 and s["pii_llm"] == 0
    assert out["flags"]["sau"].endswith("DOC_REVIEW_BREACH_GUIDE=1") and out["v2_ket_qua_gia_lap"]
    assert set(agent.ngay) == {"12/01/2026", "15/07/2025", "01/03/2026"}       # "hôm nay" theo nhãn từng câu
    lai = E.rescore(str(tmp_path / "r.json"), str(tmp_path / "r2.json"))
    assert lai["summary"]["sau"]["xu_ly_vi_pham"] == s["xu_ly_vi_pham"]
