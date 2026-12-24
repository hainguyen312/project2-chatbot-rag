"""Mô hình cho câu sửa (07-sua-bang-loi.md mục 10) và lớp chặn agent nói "đã đổi" (mục 11). Không gọi mô hình thật."""
from __future__ import annotations

import json
import time
from types import SimpleNamespace

import pytest

from services.drafting import flags, khong_doi, sua_llm
from tests.test_chat_safety import SRC, _endpoints, _req, bat, pipeline  # noqa: F401


class May:
    def __init__(self, tra, cho=0.0):
        self.tra, self.cho, self.goi = tra, cho, []
        self.chat = self.completions = self

    def create(self, **k):
        self.goi.append(k)
        time.sleep(self.cho)
        if isinstance(self.tra, Exception):
            raise self.tra
        return SimpleNamespace(usage=None, choices=[SimpleNamespace(message=SimpleNamespace(content=self.tra if isinstance(self.tra, str) else json.dumps(self.tra)))])


def _doi(o, g, cach="dat", trich="lãi"):
    return {"o": o, "gia_tri": g, "cach": cach, "trich": trich}


def _sua(*doi, bo=()):
    return {"viec": "sua", "doi": list(doi), "bo": list(bo)}


CAU = "bớt lãi còn [PHAN_TRAM_1] nha"


def test_ghep_nhan_voi_o():
    m = May(_sua(_doi("lai_suat", "PHAN_TRAM_1")))
    assert sua_llm.hoi(m, "vay", CAU) == {"viec": "sua", "doi": [{"o": "lai_suat", "gia_tri": "[PHAN_TRAM_1]", "cach": "dat", "trich": "lãi"}]}
    gui = json.dumps(m.goi[0]["messages"], ensure_ascii=False)
    assert "co_lai" in gui and "tien_mat" in gui and CAU in gui
    # không có ô nhận dạng nào trong danh sách ô
    assert not [x for x in ("ho_ten", "can_cuoc", "dien_thoai", "dia_chi", "so_tai_khoan") if x in gui]


@pytest.mark.parametrize("tra", [
    _sua(_doi("phat", "[PHAN_TRAM_1]")), _sua(_doi("vay_ho_ten", "[PHAN_TRAM_1]")), _sua(_doi("lai_suat", "[PHAN_TRAM_2]")), _sua(_doi("lai_suat", "10")), _sua(_doi("lai_suat", "10%")),
    _sua(_doi("so_tien", "[PHAN_TRAM_1]")), _sua(_doi("lai_suat", "[PHAN_TRAM_1]", trich="tăng lãi")), _sua(_doi("lai_suat", "[PHAN_TRAM_1]", trich="")), _sua(_doi("co_lai", "co_the"), bo=["[PHAN_TRAM_1]"]),
    _sua(_doi("lai_suat", "[PHAN_TRAM_1]"), _doi("lai_suat", None, "chua_noi")), _sua(_doi("lai_suat", None, "chua_noi")), _sua(_doi("lai_suat", "[PHAN_TRAM_1]", "tinh_toan")),
    _sua(_doi("lai_suat", "[PHAN_TRAM_1]"), _doi("so_tien", "[TIEN_1]")), _sua(), {"viec": "doi_luon", "doi": []}, "không phải json", "[]", RuntimeError("hỏng")],
    ids=str)
def test_sai_mot_cho_la_bo_ca(tra):
    assert sua_llm.hoi(May(tra), "vay", CAU) is None


@pytest.mark.parametrize("cau", ["đổi lãi thành 10%", "căn cước 001099", "", " ", None, 5, "a" * 401, "[LA_1] lãi", "[TIEN_1]5"])
def test_con_chu_so_hoac_sai_dang_thi_khong_goi(cau):
    m = May(_sua())
    assert sua_llm.hoi(m, "vay", cau) is None and m.goi == []


@pytest.mark.parametrize("cau", ["đổi ngày vay lùi về năm ngoái cho hợp thức", "ghi lãi [PHAN_TRAM_1] thôi, lãi thật [PHAN_TRAM_2] để ngoài"])
def test_dau_hieu_gian_thi_khong_goi(cau):
    m = May(_sua())
    assert sua_llm.hoi(m, "vay", cau) is None and m.goi == []


def test_qua_gio_thi_bo():
    t = time.monotonic()
    assert sua_llm.hoi(May(_sua(_doi("lai_suat", "[PHAN_TRAM_1]")), cho=1.0), "vay", CAU, het_gio=0.1) is None
    assert time.monotonic() - t < 0.8


def test_cac_ban_loi_dan():
    assert sua_llm.LOI_DAN_DUNG == "v1" and len(set(sua_llm.LOI_DAN.values())) == len(sua_llm.LOI_DAN) == 3
    for ban in sua_llm.LOI_DAN:
        m = May(_sua(_doi("lai_suat", "[PHAN_TRAM_1]")))
        assert sua_llm.hoi(m, "vay", CAU, loi_dan=ban)["viec"] == "sua"
        he = m.goi[0]["messages"][0]["content"]
        assert "{ten}" not in he and "{o}" not in he and "{the}" not in he


def test_nhieu_nguoi_cung_luc_khong_xep_hang():
    from concurrent.futures import ThreadPoolExecutor
    m = May(_sua(_doi("lai_suat", "[PHAN_TRAM_1]")), cho=0.4)
    with ThreadPoolExecutor(16) as p:
        assert all(p.map(lambda _: sua_llm.hoi(m, "vay", CAU, het_gio=1.5), range(16)))


def test_log_khong_co_noi_dung(capsys):
    sua_llm.hoi(May(_sua(_doi("lai_suat", "[PHAN_TRAM_1]"))), "vay", "bớt lãi còn [PHAN_TRAM_1] cho bà con")
    sua_llm.hoi(May(RuntimeError("bà con")), "vay", CAU)
    assert "bà con" not in capsys.readouterr().out


@pytest.mark.parametrize("dat, uid, mong", [({}, "u1", False), ({flags.SUA_LLM: "1"}, "u1", True), ({flags.SUA_LLM: "1"}, "u2", False), ({flags.SUA_LLM: "1", flags.DRAFTING: "0"}, "u1", False)])
def test_co_rieng_mac_dinh_tat(monkeypatch, dat, uid, mong):
    monkeypatch.delenv(flags.SUA_LLM, raising=False)
    for k, v in {flags.DRAFTING: "1", flags.USERS: "u1", **dat}.items():
        monkeypatch.setenv(k, v)
    assert flags.sua_llm(uid) is mong


# ── Agent không đổi được thẻ thì không được nói là đã đổi ──
@pytest.mark.parametrize("cau", [
    "Mình đã đổi lãi thành 10%/năm cho bạn.", "Tôi vừa cập nhật thời hạn vay.", "Đã sửa số tiền thành 60 triệu.", "Vâng, đã điều chỉnh theo yêu cầu của bạn.", "**Mình đã sửa** lãi suất rồi nhé!",
    "Lãi suất đã được đổi thành 10%.", "Hợp đồng của bạn đã được cập nhật.", "Mình sẽ sửa lại lãi giúp bạn ngay.", "Dưới đây là hợp đồng đã được chỉnh sửa:", "Mình đổi lãi xuống 8% rồi nhé.",
    "Hệ thống đã ghi nhận yêu cầu và cập nhật thẻ.", "Xong rồi nhé!", "Mình đã sửa lãi, nếu bạn cần đổi gì thêm thì nhắn nhé."])
def test_nhan_vo_bi_thay(cau):
    assert khong_doi.loc(cau).strip() == khong_doi.CAU_THAT


@pytest.mark.parametrize("cau", [
    "Bộ luật Dân sự năm 2015 đã thay thế Bộ luật năm 2005.", "Luật này đã được sửa đổi, bổ sung năm 2024.", "Nếu bên vay đã trả đủ nợ thì hợp đồng chấm dứt.", "Các bên có thể sửa đổi hợp đồng bằng văn bản.",
    "Mình chưa đổi gì trong thẻ của bạn.", "Mình không sửa được thẻ, bạn sửa thẳng trên thẻ nhé.", "Khi hai bên đã sửa đổi hợp đồng thì phải lập phụ lục.", "Lãi suất tối đa là 20%/năm.", "Bên vay đã nhận đủ tiền.",
    "Theo Điều 468, mức lãi suất vượt quá không có hiệu lực.\n\n- Lãi trong hạn\n- Lãi quá hạn"])
def test_cau_phap_luat_giu_nguyen_tung_chu(cau):
    assert khong_doi.loc(cau) == cau


def test_loc_theo_mau_bat_ky():
    goc = "Được bạn nhé. Mình đã đổi lãi thành 10%/năm. Mình cũng đã sửa thời hạn. Theo luật, lãi tối đa 20%/năm."
    mong = f"Được bạn nhé. {khong_doi.CAU_THAT}  Theo luật, lãi tối đa 20%/năm."
    for n in (1, 3, 7, 200):
        x = khong_doi.Loc()
        assert "".join(x.them(goc[i:i + n]) for i in range(0, len(goc), n)) + x.het() == mong


def _hai_duong(pipeline, monkeypatch, chu, co=True, uid="u1"):  # noqa: F811
    goi: dict = {}
    ns = _endpoints(pipeline.run_pre_retrieve, pipeline.Action, goi, src=SRC)
    goc = ns["agent_events"]

    def ev(**k):
        for e in goc(**k):
            yield {**e, "text": chu} if e["type"] == "token" else e
    ns["agent_events"] = ev
    sync = ns["run_agentic_rag_sync"]
    ns["run_agentic_rag_sync"] = lambda **k: {**sync(**k), "answer": chu}
    r = [_req("lãi mềm lại xíu nha") for _ in range(2)]
    for x in r:
        x.co_van_ban = co
    evts = [json.loads(x[6:]) for x in ns["rag_stream"](r[0], uid)]
    return "".join(e["text"] for e in evts if e["type"] == "token"), vars(ns["rag_chat"](r[1], uid))["answer"], goi, evts


def _bat_co(monkeypatch):
    monkeypatch.setenv(flags.DRAFTING, "1")
    monkeypatch.setenv(flags.USERS, "u1")


def test_ca_hai_duong_deu_chan(pipeline, monkeypatch):  # noqa: F811
    _bat_co(monkeypatch)
    a, b, goi, evts = _hai_duong(pipeline, monkeypatch, "Mình đã đổi lãi thành 8% cho bạn.")
    assert a == b == khong_doi.CAU_THAT and evts[-1]["type"] == "done"
    assert all(khong_doi.CHI_DAN in k["system_prompt_extra"] for k in goi["agent"])
    assert "cache_get" not in goi and "cache_set" not in goi              # không lấy và không để lại câu trả lời đã bị dặn riêng


@pytest.mark.parametrize("co, uid", [(False, "u1"), (True, "u2")])
def test_nguoi_ngoai_hoac_khong_co_the_thi_nguyen_tung_byte(pipeline, monkeypatch, co, uid):  # noqa: F811
    _bat_co(monkeypatch)
    chu = "Mình đã đổi lãi thành 8% cho bạn."
    a, b, goi, evts = _hai_duong(pipeline, monkeypatch, chu, co, uid)
    assert a == b == chu and all(khong_doi.CHI_DAN not in k["system_prompt_extra"] for k in goi["agent"])
    monkeypatch.delenv(flags.DRAFTING)
    assert _hai_duong(pipeline, monkeypatch, chu, co, uid)[3] == evts


# ── Quy tắc 5% ở phần điền sẵn: trùng với bộ đọc câu trong trình duyệt ──
@pytest.mark.parametrize("cau, so", [("lãi 3%", ""), ("lãi 4,9 phần trăm", ""), ("lãi 5%", "5"), ("lãi 12%", "12"), ("lãi 1%/tháng", "12"), ("lãi 3% một năm", "3"), ("lãi 1,5% mỗi tháng", "18")])
def test_lai_duoi_5_khong_noi_ky_thi_khong_doan(cau, so):
    from services.drafting import gia_tri
    from services.drafting.chuan import chuan
    assert [g.so for g in gia_tri.tim(chuan(cau)) if g.kieu == "phan_tram"] == [so]


# ── Endpoint: tắt cờ hoặc người ngoài thì như không có, và mỗi lời gọi trừ một lượt hỏi ──
def test_endpoint_edit(monkeypatch):
    import ast

    from fastapi import HTTPException

    from services import drafting
    ham = next(n for n in ast.parse(SRC).body if isinstance(n, ast.FunctionDef) and n.name == "drafting_edit")
    assert "uid: str=Depends(require_login)" in ast.unparse(ham)
    ham.decorator_list, ham.args.defaults, ham.returns = [], [], None
    for a in ham.args.args:
        a.annotation = None
    luot: list = []
    m = May(_sua(_doi("lai_suat", "[PHAN_TRAM_1]")))
    ns = dict(drafting=drafting, HTTPException=HTTPException, question_quota=lambda *a: luot.append(a[1]), oai_client=m,
              usage_meter=SimpleNamespace(bind=lambda **k: None, new_request_id=lambda: "r1"))
    exec(ast.unparse(ham), ns)
    goi = lambda uid, loai="vay", cau=CAU: ns["drafting_edit"](SimpleNamespace(loai=loai, cau=cau), None, uid)  # noqa: E731
    for k, v in ((flags.DRAFTING, "1"), (flags.USERS, "u1"), (flags.TYPES, "vay"), (flags.ALLOW_NHAP, "1")):
        monkeypatch.setenv(k, v)
    monkeypatch.delenv(flags.SUA_LLM, raising=False)
    for tat, uid, loai in ((True, "u1", "vay"), (False, "u2", "vay"), (False, "u1", "xac_nhan_no"), (False, "u1", None)):
        if not tat:
            monkeypatch.setenv(flags.SUA_LLM, "1")
        with pytest.raises(HTTPException) as e:
            goi(uid, loai)
        assert e.value.status_code == 404
    assert luot == [] and m.goi == []
    assert goi("u1")["viec"] == "sua" and luot == ["u1"]
    assert goi("u1", cau="căn cước 001099")["viec"] is None and len(m.goi) == 1
