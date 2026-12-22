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
    yield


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
