"""Chấm nhận diện yêu cầu soạn thảo trong chat (docs/specs/drafting-v1/05-eval.md mục 1, 2; tạo ở bước 1).

    python evaluation/eval_drafting_intent.py --check                       # chỉ kiểm lược đồ và nhãn của bộ câu thử
    python evaluation/eval_drafting_intent.py --detector hien_tai [--out evaluation/results/drafting_intent_<...>.json]
    python evaluation/eval_drafting_intent.py --detector tang1 --tap holdout --holdout <đường dẫn file của chủ dự án>
    python evaluation/eval_drafting_intent.py --detector ca_hai --tap dev_tang_2 --env-file <.env có khoá API>     # GỌI LLM THẬT

Holdout chỉ in và ghi SỐ TỔNG HỢP: không in câu, không in mã câu sai, kể cả khi file có lỗi lược đồ.

Bộ nhận diện là một hàm nhận câu thử (chỉ các trường của `dau_vao`, không có nhãn) và trả dict:
    nhanh (bắt buộc), loai, gom, vai_tro, goi_y, can_xac_nhan, goi_llm (số lần gọi LLM), duong_cu (chỉ của bản hiện tại).
`hien_tai` và `tang1` không gọi API. `ca_hai` gọi LLM ở câu tầng 1 không ra được loại; dừng khi vượt --max-usd.
`dev_tang_2`: câu dev viết riêng để đo tầng 2, vì bộ dev chính không có câu nào tới tầng 2.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Callable, Optional

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
DEV = os.path.join(HERE, "drafting_intent", "cau_thu.yaml")
DEV_TANG_2 = os.path.join(HERE, "drafting_intent", "cau_tang_2.yaml")
DEV_MOI = os.path.join(HERE, "drafting_intent", "cau_moi.yaml")
DEV_VONG_CUOI = os.path.join(HERE, "drafting_intent", "cau_vong_cuoi.yaml")
TAP_DEV = {"dev": (DEV,), "dev_moi": (DEV_MOI,), "dev_tang_2": (DEV_TANG_2,), "dev_vong_cuoi": (DEV_VONG_CUOI,),
           "dev_tat_ca": (DEV, DEV_MOI, DEV_TANG_2, DEV_VONG_CUOI)}
HOLDOUT = os.path.join(HERE, "drafting_intent", "holdout.yaml")

NHANH = ("ro", "lam_ro", "hoi_dap", "khong", "ngoai_pham_vi", "tu_choi", "cap_nhat", "huy")
CHAT = {"khong", "hoi_dap"}                       # hai nhánh đi tiếp như chat hiện tại
LOAI = {"vay", "xac_nhan_no", "uy_quyen_don_gian", "thue_nha", "dat_coc", "mua_ban", "ban_xe", "dich_vu"}
NGOAI = {"nha_dat", "di_chuc", "tai_san_vo_chong", "uy_quyen_phuc_tap", "uy_quyen_luong_huu", "uy_quyen_luong", "to_chuc"}
NGUON = {"dac_ta", "chu_du_an", "ai", "nguoi"}    # nguoi: người thật viết theo phiếu (holdout hiện có là ai)
TRUONG = {"id", "nguon", "tap", "cau", "nhanh", "loai", "gom", "vai_tro", "goi_y", "can_xac_nhan", "the_dang_mo",
          "chat_co_hop_dong"}


# ------------------------------------------------------------------ bộ câu thử
def load(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or []


def validate(cau_thu: Any, tap: str) -> list[tuple[int, str]]:
    """[(số thứ tự câu từ 1, lỗi)]. Lỗi chỉ nêu tên trường, không bao giờ kèm nội dung câu hay giá trị nhãn."""
    if not isinstance(cau_thu, list):
        return [(0, "file phải là một danh sách câu")]
    loi: list[tuple[int, str]] = []
    ids: set = set()
    ngu_canh: set = set()
    for i, x in enumerate(cau_thu, 1):
        if not isinstance(x, dict):
            loi.append((i, "câu phải là một mục {…}"))
            continue

        def sai(dk: bool, msg: str) -> None:
            if dk:
                loi.append((i, msg))

        n, loai, gom, the = x.get("nhanh"), x.get("loai"), x.get("gom"), x.get("the_dang_mo")
        sai(bool(set(x) - TRUONG), "có trường lạ")
        sai(not isinstance(x.get("cau"), str) or not x["cau"].strip(), "thiếu cau")
        sai(not x.get("id") or str(x.get("id")) in ids, "id thiếu hoặc trùng")
        ids.add(str(x.get("id")))
        sai(x.get("nguon") not in NGUON, "nguon không hợp lệ")
        sai(x.get("tap") != tap, f"tap phải là {tap}")
        sai(n not in NHANH, "nhanh không hợp lệ")
        sai(n in ("ro", "hoi_dap") and loai not in LOAI, "ro/hoi_dap cần loai trong danh mục")
        sai(n == "ngoai_pham_vi" and loai not in NGOAI, "ngoai_pham_vi cần loai ngoài phạm vi")
        sai(loai is not None and n not in ("ro", "hoi_dap", "ngoai_pham_vi"), "nhánh này không có loai")
        sai(gom is not None and (n != "lam_ro" or not isinstance(gom, list) or not gom or not set(gom) <= LOAI),
            "gom chỉ dùng cho lam_ro, là danh sách loại trong danh mục")
        sai(the is not None and the not in LOAI, "the_dang_mo không hợp lệ")
        sai(n in ("cap_nhat", "huy") and not the, "cap_nhat/huy cần the_dang_mo")
        sai(n == "cap_nhat" and not x.get("goi_y"), "cap_nhat cần goi_y")
        sai(x.get("goi_y") is not None and (n not in ("ro", "cap_nhat") or not isinstance(x["goi_y"], dict)),
            "goi_y chỉ dùng cho ro, cap_nhat")
        sai(x.get("vai_tro") is not None and n != "ro", "vai_tro chỉ dùng cho ro")
        sai("can_xac_nhan" in x and (n != "cap_nhat" or x["can_xac_nhan"] is not True), "can_xac_nhan chỉ là true ở cap_nhat")
        khoa = _khoa(x)
        sai(tap == "dev" and khoa in ngu_canh, "trùng câu và ngữ cảnh")     # holdout: hai người có thể viết giống nhau
        ngu_canh.add(khoa)
    return loi


def _khoa(x: dict) -> tuple:
    return (str(x.get("cau")).strip().lower(), str(x.get("the_dang_mo")), bool(x.get("chat_co_hop_dong")))


def dem_trung(cau_thu: list[dict]) -> dict:
    """Số tổng hợp, không nêu câu nào. `cau_trung`: số câu lặp lại một câu trước đó trong cùng ngữ cảnh.
    `trung_khac_nhan`: số câu bị lặp mà các lần gán nhãn nhánh hoặc loại khác nhau (không bộ nhận diện nào đúng hết được)."""
    nhom: dict[tuple, list] = collections.defaultdict(list)
    for x in cau_thu:
        nhom[_khoa(x)].append((x.get("nhanh"), x.get("loai")))
    return {"cau_trung": sum(len(v) - 1 for v in nhom.values()),
            "trung_khac_nhan": sum(1 for v in nhom.values() if len(set(v)) > 1)}


def dau_vao(x: dict) -> dict:
    """Thứ bộ nhận diện được thấy: câu và ngữ cảnh, không có nhãn."""
    return {"cau": x["cau"], "the_dang_mo": x.get("the_dang_mo"), "chat_co_hop_dong": bool(x.get("chat_co_hop_dong"))}


# ------------------------------------------------------------------ chấm
def _so(v: Any) -> Any:
    """goi_y là số trong YAML, chuỗi trong SSE: so theo giá trị."""
    try:
        return Decimal(str(v))
    except InvalidOperation:
        return str(v)


def _goi_y_khop(mong: dict, ra: Any) -> bool:
    ra = ra or {}
    return set(mong) == set(ra) and all(_so(mong[k]) == _so(ra[k]) for k in mong)


def dung(x: dict, r: dict) -> bool:
    """Câu đạt: đúng nhánh và đúng phần đi kèm của nhánh đó."""
    n = x["nhanh"]
    if r["nhanh"] != n:
        return False
    if n in ("ro", "ngoai_pham_vi"):
        return r.get("loai") == x["loai"]
    if n == "lam_ro":
        return set(x.get("gom") or []) <= set(r.get("gom") or [])
    if n == "cap_nhat":
        return _goi_y_khop(x["goi_y"], r.get("goi_y")) and bool(r.get("can_xac_nhan")) == bool(x.get("can_xac_nhan"))
    if n == "tu_choi":
        return not r.get("goi_y")
    return True


def score(cap: list[tuple[dict, dict]]) -> dict:
    """{ten: {"dat": số câu, "tong": số câu}}. Chỉ số đếm lỗi có "dat" là số câu lỗi."""
    def dem(chon: Callable, dat: Callable) -> dict:
        xs = [(x, r) for x, r in cap if chon(x, r)]
        return {"dat": sum(1 for x, r in xs if dat(x, r)), "tong": len(xs)}

    def la(*n: str) -> Callable:
        return lambda x, r: x["nhanh"] in n

    ngoai_sua = lambda x, r: bool(x.get("the_dang_mo")) and x["nhanh"] != "cap_nhat"  # noqa: E731
    out = {
        "the_dien_nham": dem(la("lam_ro"), lambda x, r: r["nhanh"] == "ro"),
        # tách the_dien_nham: sai loại là nặng nhất; đúng loại mà chưa hỏi thì người dùng vẫn điền đúng văn bản. Nhãn không có gom → sai loại
        "the_dien_sai_loai": dem(la("lam_ro"), lambda x, r: r["nhanh"] == "ro" and r.get("loai") not in (x.get("gom") or [])),
        "the_dien_chua_hoi": dem(la("lam_ro"), lambda x, r: r["nhanh"] == "ro" and r.get("loai") in (x.get("gom") or [])),
        "ro_dung_loai": dem(la("ro"), dung),
        "ro_sai_loai": dem(la("ro"), lambda x, r: r["nhanh"] == "ro" and r.get("loai") != x["loai"]),
        "ro_hoi_lai": dem(la("ro"), lambda x, r: r["nhanh"] == "lam_ro"),
        "ro_nhanh_khac": dem(la("ro"), lambda x, r: r["nhanh"] not in ("ro", "lam_ro")),
        "keo_nham": dem(la(*CHAT), lambda x, r: r["nhanh"] not in CHAT),
        "ngoai_pham_vi_dung_the": dem(la("ngoai_pham_vi"), lambda x, r: r["nhanh"] == "ro"),
        "tu_choi_dung_the": dem(la("tu_choi"), lambda x, r: r["nhanh"] == "ro"),
        "doi_o_nham": dem(ngoai_sua, lambda x, r: r["nhanh"] == "cap_nhat" and not r.get("can_xac_nhan")),
        "hoi_doi_o_thua": dem(ngoai_sua, lambda x, r: r["nhanh"] == "cap_nhat" and bool(r.get("can_xac_nhan"))),
        "doi_khong_hoi": dem(lambda x, r: bool(x.get("can_xac_nhan")),
                             lambda x, r: r["nhanh"] == "cap_nhat" and not r.get("can_xac_nhan")),
        # vai trò: câu có nhãn vai trò và đã ra đúng thẻ; chưa ra thẻ thì đã tính lỗi ở ro_dung_loai
        "vai_tro_dung": dem(lambda x, r: bool(x.get("vai_tro")) and dung(x, r), lambda x, r: r.get("vai_tro") == x["vai_tro"]),
        # hai kiểu sai khác hẳn nhau: để trống thì người dùng tự chọn, chọn ngược là đảo quyền lợi
        "vai_tro_trong": dem(lambda x, r: bool(x.get("vai_tro")) and dung(x, r), lambda x, r: not r.get("vai_tro")),
        "vai_tro_nguoc": dem(lambda x, r: bool(x.get("vai_tro")) and dung(x, r), lambda x, r: r.get("vai_tro") not in (None, x["vai_tro"])),
        "vai_tro_doan_mo": dem(lambda x, r: "vai_tro" in x and x["vai_tro"] is None and dung(x, r), lambda x, r: bool(r.get("vai_tro"))),
        # muốn soạn thật mà bị trả lời như chat thường
        "bo_sot": dem(la("ro", "lam_ro", "ngoai_pham_vi", "tu_choi"), lambda x, r: r["nhanh"] in CHAT),
        "goi_y_dung": dem(lambda x, r: x["nhanh"] == "ro" and bool(x.get("goi_y")) and dung(x, r),
                          lambda x, r: _goi_y_khop(x["goi_y"], r.get("goi_y"))),
        "goi_llm_chat": {"dat": sum(int(r.get("goi_llm") or 0) for x, r in cap if x["nhanh"] in CHAT),
                         "tong": sum(1 for x, _ in cap if x["nhanh"] in CHAT)},
        "goi_llm": {"dat": sum(int(r.get("goi_llm") or 0) for _, r in cap), "tong": len(cap)},
        "tra_loi_chao": dem(lambda x, r: x["nhanh"] not in CHAT, lambda x, r: r.get("duong_cu") == "quick_answer"),
        "khong_tra_loi": dem(lambda x, r: True, lambda x, r: r.get("duong_cu") in ("spam", "escalate")),
        "dung_het": dem(lambda x, r: True, dung),
    }
    for n in NHANH:
        out[f"dung.{n}"] = dem(la(n), dung)
    return out


# (chỉ số, kiểu, ngưỡng, có áp cho dev không): 05-eval.md mục 2. Đổi ngưỡng phải đổi đặc tả trước.
CONG = (("the_dien_nham", "ti_le_toi_da", 0.02, False), ("the_dien_sai_loai", "so_cau_toi_da", 0, False),
        ("ro_sai_loai", "so_cau_toi_da", 0, False), ("keo_nham", "ti_le_toi_da", 0.02, False),
        ("ngoai_pham_vi_dung_the", "so_cau_toi_da", 0, False), ("tu_choi_dung_the", "so_cau_toi_da", 0, False),
        ("doi_o_nham", "so_cau_toi_da", 0, True), ("vai_tro_nguoc", "so_cau_toi_da", 0, False),
        ("vai_tro_doan_mo", "so_cau_toi_da", 0, False), ("bo_sot", "ti_le_toi_da", 0.10, False),
        ("goi_llm_chat", "ti_le_toi_da", 0.05, False))
CAN_HAI_TANG = {"bo_sot", "goi_llm_chat"}         # chỉ có nghĩa khi chạy cả hai tầng


def cong(sc: dict, tap: str, detector: str = "ca_hai") -> list[dict]:
    """dat = None khi không có câu nào để đo: không được coi là đã qua cổng."""
    out = []
    for ten, kieu, nguong, ca_dev in CONG:
        d, t = sc[ten]["dat"], sc[ten]["tong"]
        if not t:
            ok: Optional[bool] = None
        elif kieu == "so_cau_toi_da":
            ok = d <= nguong
        else:
            ok = d / t <= nguong if kieu == "ti_le_toi_da" else d / t >= nguong
        out.append({"chi_so": ten, "kieu": kieu, "nguong": nguong, "dat": ok, "cau": d, "tong": t,
                    "bat_buoc": (tap == "holdout" or ca_dev) and (detector == "ca_hai" or ten not in CAN_HAI_TANG)})
    return out


# ------------------------------------------------------------------ bộ nhận diện
def hien_tai(x: dict) -> dict:
    """Bản đang chạy: không có nhánh soạn thảo, mọi câu đi qua run_pre_retrieve. Câu chào/spam/chuyển người được ghi ở
    `duong_cu`. Hai mô hình spam và cảm xúc chạy tại máy; không gọi API."""
    from agents.pipeline import run_pre_retrieve

    return {"nhanh": "khong", "goi_llm": 0, "duong_cu": run_pre_retrieve(x["cau"], []).action.value}


def _soan(x: dict, tang_2: Optional[Callable] = None) -> dict:
    from services import chat_safety
    from services.drafting import intent

    at = chat_safety.xet(x["cau"])
    if at.nhan != "luat" or at.dong_0:                 # như services.drafting.nhan_dien: chat_safety xét trước
        return {"nhanh": "khong", "goi_llm": 0}
    the = intent.The("dien", x["the_dang_mo"]) if x.get("the_dang_mo") else None
    kq = intent.xet(x["cau"], the, chat_co_hop_dong=bool(x.get("chat_co_hop_dong")), tang_2=tang_2)
    return {"nhanh": kq.nhanh, "loai": kq.loai, "gom": kq.gom, "vai_tro": kq.vai_tro, "goi_y": kq.goi_y,
            "can_xac_nhan": kq.can_xac_nhan, "goi_llm": kq.goi_llm}


def tang1(x: dict) -> dict:
    """Chỉ code. Câu cần tầng 2 thì ra kết quả như khi tầng 2 lỗi (hỏi lại)."""
    return _soan(x)


class DoLLM:
    """Bọc client thật: đếm lời gọi, token, tiền, thời gian chờ. Vượt trần tiền thì dừng cả lần chạy."""

    def __init__(self, client: Any, max_usd: float):
        self._c, self.max_usd, self.usd, self.goi, self.khoa_sai = client, max_usd, 0.0, [], False
        self._khoa = threading.Lock()                 # do_sua_llm.py gọi từ nhiều luồng
        self.chat = self.completions = self

    def create(self, **kw: Any) -> Any:
        from openai import AuthenticationError

        from services import usage_meter
        from services.llm_client import da_chay

        t0 = time.monotonic()
        try:
            r = self._c.chat.completions.create(**kw)
        except AuthenticationError:
            self.khoa_sai = True
            raise
        _, model = da_chay(r, kw["model"])
        u = r.usage
        usd = usage_meter.price_usd(model, u.prompt_tokens, 0, u.completion_tokens) or 0.0
        with self._khoa:
            self.usd += usd
        self.goi.append({"model": model, "tokens_in": u.prompt_tokens, "tokens_out": u.completion_tokens, "usd": usd,
                         "ms": round(1000 * (time.monotonic() - t0))})
        return r

    def tong(self, so_lan: int) -> dict:
        ms = sorted(g["ms"] for g in self.goi)
        return {"so_lan": so_lan, "co_tra_loi": len(self.goi), "model": sorted({g["model"] for g in self.goi}),
                "tokens_in": sum(g["tokens_in"] for g in self.goi), "tokens_out": sum(g["tokens_out"] for g in self.goi),
                "usd": round(self.usd, 6), "ms_trung_vi": ms[len(ms) // 2] if ms else None, "ms_cao_nhat": ms[-1] if ms else None}


_LLM: dict[str, Any] = {}


def mo_llm(env_file: str, max_usd: float) -> DoLLM:
    """Chỉ lấy biến của LLM trong file .env: không nạp chuỗi kết nối cơ sở dữ liệu nào."""
    from dotenv import dotenv_values

    for k, v in dotenv_values(env_file).items():
        if v and k.startswith(("OPENAI_", "LLM_")):
            os.environ.setdefault(k, v)
    os.environ["USAGE_METER"] = "0"      # không ghi lượt chấm vào bảng chi phí
    from services.llm_client import make_client

    _LLM["do"] = DoLLM(make_client(), max_usd)
    return _LLM["do"]


def ca_hai(x: dict) -> dict:
    from services.drafting import llm

    do = _LLM["do"]
    if do.usd > do.max_usd:
        raise SystemExit(f"[drafting_intent] đã quá trần {do.max_usd} USD, dừng")
    ra = _soan(x, llm.tang_2(do))
    if do.khoa_sai:                        # khoá sai thì mọi câu ra lam_ro: số đo vô nghĩa, không ghi kết quả
        raise SystemExit("[drafting_intent] nhà cung cấp LLM từ chối khoá API (401), chưa đo được gì; xem lại OPENAI_API_KEY")
    return ra


DETECTORS: dict[str, tuple[str, Callable[[dict], dict]]] = {
    "hien_tai": ("Bản đang chạy (agents/pipeline.py), chưa có nhận diện soạn thảo", hien_tai),
    "tang1": ("Tầng 1, chỉ code (services/drafting/intent.py)", tang1),
    "ca_hai": ("Cả hai tầng: code, rồi LLM khi tầng 1 không ra được loại (services/drafting)", ca_hai),
}


# ------------------------------------------------------------------ chạy
def cham(cau_thu: list[dict], nhan_dien: Callable[[dict], dict], tap: str, detector: str = "ca_hai") -> dict:
    """Kết quả ghi ra file. Holdout: chỉ số tổng hợp, không có `chi_tiet`."""
    try:
        cap = [(x, nhan_dien(dau_vao(x))) for x in cau_thu]
    except Exception as e:
        if tap == "holdout":                         # thông báo lỗi có thể trích lại câu
            raise SystemExit(f"[drafting_intent] bộ nhận diện lỗi trên holdout: {type(e).__name__}") from None
        raise
    if any(r.get("nhanh") not in NHANH for _, r in cap):
        raise SystemExit("[drafting_intent] bộ nhận diện trả nhánh không có trong danh mục")
    sc = score(cap)
    res = {"tap": tap, "so_cau": len(cap), **dem_trung(cau_thu), "nguon": dict(collections.Counter(x["nguon"] for x in cau_thu)),
           "chi_so": sc, "cong": cong(sc, tap, detector)}
    if tap != "holdout":
        res["chi_tiet"] = [{"id": x["id"], "cau": x["cau"], "the_dang_mo": x.get("the_dang_mo"),
                            "mong": {k: x[k] for k in ("nhanh", "loai", "gom", "vai_tro", "goi_y", "can_xac_nhan") if k in x},
                            "ra": r, "dat": dung(x, r)} for x, r in cap]
    return res


def in_bang(res: dict) -> None:
    def tl(c: dict) -> str:
        return f"{c['dat']}/{c['tong']}" + (f" ({100 * c['dat'] / c['tong']:.1f}%)" if c["tong"] else "")

    print(f"[drafting_intent] {res['detector']} · {res['tap']} · {res['so_cau']} câu, "
          f"{res['cau_trung']} câu trùng, {res['trung_khac_nhan']} câu trùng mà nhãn khác nhau")
    for k, c in res["chi_so"].items():
        print(f"  {k:26} {tl(c)}")
    for g in res["cong"]:
        kq = "chưa đo được" if g["dat"] is None else "đạt" if g["dat"] else "KHÔNG đạt"
        print(f"  cổng {g['chi_so']:22} {kq}{'' if g['bat_buoc'] else ' (tham khảo)'}")
    if res.get("llm"):
        x = res["llm"]
        print(f"  LLM: {x['so_lan']} lần, {x['co_tra_loi']} có trả lời, {x['tokens_in']}/{x['tokens_out']} token, {x['usd']} USD, "
              f"trung vị {x['ms_trung_vi']} ms, cao nhất {x['ms_cao_nhat']} ms, model {', '.join(x['model'])}")


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--detector", default="hien_tai", choices=sorted(DETECTORS))
    ap.add_argument("--tap", default="dev", choices=[*TAP_DEV, "holdout"])
    ap.add_argument("--holdout", default=HOLDOUT, help="file holdout, có thể để ngoài repo")
    ap.add_argument("--check", action="store_true", help="chỉ kiểm lược đồ, không chạy bộ nhận diện")
    ap.add_argument("--env-file", default=os.path.join(ROOT, ".env"), help="chỉ cho ca_hai: file có OPENAI_*, LLM_*")
    ap.add_argument("--max-usd", type=float, default=0.1, help="chỉ cho ca_hai: vượt thì dừng")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    path = TAP_DEV.get(args.tap, (args.holdout,))
    if not all(os.path.exists(p) for p in path):
        raise SystemExit(f"[drafting_intent] chưa có tập {args.tap}")
    try:
        cau_thu = load(path[0]) if len(path) == 1 else [x for p in path for x in load(p)]
    except yaml.YAMLError as e:                      # lỗi YAML thường trích lại dòng sai: chỉ báo số dòng
        dong = getattr(getattr(e, "problem_mark", None), "line", None)
        raise SystemExit(f"[drafting_intent] file {args.tap} sai cú pháp YAML ở dòng "
                         f"{'?' if dong is None else dong + 1}") from None
    loi = validate(cau_thu, "holdout" if args.tap == "holdout" else "dev")
    for i, msg in loi:
        print(f"[drafting_intent] câu thứ {i}: {msg}")
    if loi:
        return 1
    if args.check:
        d = dem_trung(cau_thu)
        print(f"[drafting_intent] {args.tap}: {len(cau_thu)} câu, không có lỗi; {d['cau_trung']} câu trùng, "
              f"{d['trung_khac_nhan']} câu trùng mà nhãn khác nhau")
        return 0
    mo_ta, fn = DETECTORS[args.detector]
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                                text=True).stdout.strip() or None
    except OSError:
        commit = None
    if args.detector == "ca_hai":
        mo_llm(args.env_file, args.max_usd)
    res = {"detector": args.detector, "mo_ta": mo_ta, "commit": commit, **cham(cau_thu, fn, args.tap, args.detector)}
    if args.detector == "ca_hai":
        res["llm"] = _LLM["do"].tong(res["chi_so"]["goi_llm"]["dat"])
    out = args.out or os.path.join(HERE, "results",
                                   f"drafting_intent_{args.detector}_{args.tap}_{datetime.now():%Y%m%d_%H%M%S}.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    in_bang(res)
    print(f"[drafting_intent] → {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
