"""Lưu văn bản vào tài khoản (cờ DRAFTING_STORAGE). Mongo giả giữ đúng byte BSON sẽ ghi; đặt DRAFTING_MONGO_URI thì chạy cả bộ này với Mongo thật."""
from __future__ import annotations

import ast
import base64
import json
import os
import re
import uuid
from pathlib import Path
from types import SimpleNamespace

import bson
import pytest
import yaml
from fastapi import FastAPI, Header, HTTPException
from fastapi.testclient import TestClient

from services.drafting import flags, luu, luu_api, su_kien, types as T

ROOT = Path(__file__).resolve().parents[1]
K1, K2 = (f"k{i}:" + base64.b64encode(bytes([i]) * 32).decode() for i in (1, 2))          # khoá giả
MONGO = os.getenv("DRAFTING_MONGO_URI", "")
# Giá trị giả có dấu riêng: tìm ở bảng, log, lỗi
TOI = {"cho_vay_ho_ten": "Trần Thị Bưởi Zq", "cho_vay_nam_sinh": "1983", "cho_vay_can_cuoc": "001183774411", "cho_vay_dia_chi": "thôn Đoài Zq, xã Yên Bình", "cho_vay_dien_thoai": "0977441188"}
KHOAN = {"goc_ban_dau": "73.519.264", "so_tien": "30.118.264", "ngay_nhan_tien": "05/03/2024", "co_lai": "co", "lai_suat": "11,37", "lai_suat:ky": "nam", "cach_tra": "mot_lan"}
KIA = {"vay_ho_ten": "Lê Văn Cam Wx", "vay_can_cuoc": "001090885522", "vay_dia_chi": "ngõ Hến Wx", "vay_dien_thoai": "0966552233", "vay_nam_sinh": "1991"}
MOI = [*TOI.values(), *(v for k, v in KHOAN.items() if len(v) > 4 and k != "cach_tra"), *KIA.values(), "73519264", "30118264"]


def _khong_mui(x):
    return x.replace(tzinfo=None) if hasattr(x, "tzinfo") else x                          # Mongo so thời điểm, trả về không kèm múi giờ


def _khop(d, loc):
    for k, c in loc.items():
        if k == "$or":
            if not any(_khop(d, x) for x in c):
                return False
        elif isinstance(c, dict):
            if ("$in" in c and d.get(k) not in c["$in"]) or ("$lt" in c and not d[k] < _khong_mui(c["$lt"])):
                return False
        elif d.get(k) != _khong_mui(c):
            return False
    return True


class Bang:
    """Đủ phép mà luu.py dùng. `tho`: byte BSON của từng bản ghi."""

    def __init__(self):
        self.tho, self.ghi, self.hong = {}, 0, False

    def _tim(self, loc):
        if self.hong:
            raise RuntimeError("E11000 dup key: " + " ".join(MOI))       # lỗi Mongo có thể chép lại nội dung
        return [d for d in map(bson.decode, self.tho.values()) if _khop(d, loc)]

    def _cat(self, d):
        self.ghi += 1
        self.tho[d["_id"]] = bson.encode(d)

    def find(self, loc, proj=None):
        ds = self._tim(loc)
        if proj and "phien_ban" in proj:
            ds = [{**d, "phien_ban": d["phien_ban"][-1:]} for d in ds]
        return ConTro(ds)

    def find_one(self, loc, proj=None):
        return next(iter(self._tim(loc)), None)

    def count_documents(self, loc, limit=0):
        return min(len(self._tim(loc)), limit or 10**9)

    def create_index(self, *_a, **_k):
        pass

    def insert_one(self, d):
        from pymongo.errors import DuplicateKeyError
        if self._tim({"user_id": d["user_id"], "ma_the": d["ma_the"]}):
            raise DuplicateKeyError("dup")
        self._cat(d)

    def update_one(self, loc, sua, upsert=False):
        ds = self._tim(loc)
        if ds and ("$set" in sua or "$push" in sua):
            d = {**ds[0], **sua.get("$set", {})}
            for k, v in sua.get("$push", {}).items():
                d[k] = [*d[k], v]
            self._cat(d)
        elif not ds and upsert:
            self._cat({**loc, **sua["$setOnInsert"]})
        return SimpleNamespace(matched_count=len(ds))

    def delete_many(self, loc):
        ds = self._tim(loc)
        for d in ds:
            self.ghi += 1
            del self.tho[d["_id"]]
        return SimpleNamespace(deleted_count=len(ds))

    delete_one = delete_many


class ConTro(list):
    def sort(self, khoa):
        for k, chieu in reversed(khoa):
            super().sort(key=lambda d: d[k], reverse=chieu < 0)
        return self

    def limit(self, n):
        return ConTro(self[:n])


def _byte(bang) -> bytes:
    return b"".join(bang.tho.values()) if isinstance(bang, Bang) else b"".join(bson.encode(d) for d in bang.find({}))


@pytest.fixture
def moi_truong(monkeypatch):
    for k, v in {flags.DRAFTING: "1", flags.USERS: "a,b", flags.TYPES: "vay,xac_nhan_no", flags.ALLOW_NHAP: "1", luu.STORAGE: "1", luu.USERS: "a, b", luu.KEYS: K1,
                 luu.CONTACT_NAME: "Người Phụ Trách", luu.CONTACT_EMAIL: "lien.he@example.com"}.items():
        monkeypatch.setenv(k, v)
    return monkeypatch


@pytest.fixture
def kho(moi_truong):
    if not MONGO:
        yield luu.Kho(Bang(), Bang())
        return
    from pymongo import MongoClient
    c = MongoClient(MONGO, serverSelectionTimeoutMS=5000)
    ten = f"thu_{uuid.uuid4().hex[:8]}"
    yield luu.Kho(c[ten][luu.DOCS], c[ten][luu.DELETED])
    c.drop_database(ten)


@pytest.fixture
def goi(kho):
    def dang_nhap(authorization: str = Header(default="")) -> str:
        if not authorization:
            raise HTTPException(401, "Cần đăng nhập")
        return authorization

    app = FastAPI()
    app.include_router(luu_api.build_router(dang_nhap, lambda: kho))
    c = TestClient(app)

    def f(uid, cach, duong, than=None, **k):
        return c.request(cach, f"/drafting{duong}", headers={"authorization": uid} if uid else {}, **({"json": than} if than is not None else {}), **k)
    return f


def _than(v=None, **k):
    return {"loai": "xac_nhan_no", "phien_ban_mau": 1, "vai_tro": "ben_cho_vay", "ma_the": str(uuid.uuid4()), "dong_y": 3, "v": {**TOI, **KHOAN} if v is None else v, **k}


def _luu(goi, uid="a", **k):
    r = goi(uid, "POST", "/docs", _than(**k))
    assert r.status_code == 200, r.text
    return r.json()["id"]


# ── vòng đời ──────────────────────────────────────────────────────────────────
def test_save_list_open_new_version_delete(goi, kho):
    assert goi("a", "GET", "/storage").json()["con_van_ban"] is False
    did = _luu(goi)
    [x] = goi("a", "GET", "/docs").json()["van_ban"]
    assert re.fullmatch(r"Giấy xác nhận nợ, 30\.118\.264 đồng, \d\d/\d\d/\d{4}", x["ten"]) and x["mo_duoc"]
    d = goi("a", "GET", f"/docs/{did}")
    assert d.headers["cache-control"] == "private, no-store"
    [b] = d.json()["ban"]
    assert b["v"] == {**TOI, **KHOAN} and b["vai_tro"] == "ben_cho_vay" and b["mau_da_doi"] is False
    assert set(b["o_khong_luu"]) == {*KIA, "noi_ky"}
    r = goi("a", "POST", f"/docs/{did}/versions", {"phien_ban_mau": 1, "vai_tro": "ben_cho_vay", "so_hien_co": 1, "v": {**TOI, "so_tien": "9.000.000"}})
    assert r.status_code == 200 and r.json()["so"] == 2
    d = goi("a", "GET", f"/docs/{did}").json()
    assert [b["so"] for b in d["ban"]] == [1, 2] and "9.000.000 đồng" in d["ten"]
    assert goi("a", "GET", "/storage").json()["con_van_ban"] is True
    assert goi("a", "DELETE", f"/docs/{did}").status_code == 200
    assert goi("a", "GET", f"/docs/{did}").status_code == 404 and goi("a", "GET", "/docs").json()["van_ban"] == []
    assert kho.deleted.find_one({"_id": did})


def test_two_windows_do_not_overwrite_each_other(goi):
    did = _luu(goi)
    t = {"phien_ban_mau": 1, "vai_tro": "ben_cho_vay", "so_hien_co": 1, "v": KHOAN}
    assert goi("a", "POST", f"/docs/{did}/versions", t).status_code == 200
    r = goi("a", "POST", f"/docs/{did}/versions", t)
    assert r.status_code == 409 and r.json()["ma"] == "ban_cu"
    assert len(goi("a", "GET", f"/docs/{did}").json()["ban"]) == 2


def test_clicking_save_twice_keeps_one_document(goi):
    t = _than()
    did = goi("a", "POST", "/docs", t).json()["id"]
    r = goi("a", "POST", "/docs", t)
    assert r.status_code == 409 and r.json()["ma"] == "da_luu" and r.json()["id"] == did
    assert goi("b", "POST", "/docs", t).status_code == 200                                # cùng mã thẻ ở tài khoản khác: không đụng nhau, không lộ


def test_many_documents_are_paged_and_all_deleted(goi, kho):
    ids = {_luu(goi) for _ in range(luu.TRANG * 2 + 3)}
    b = _luu(goi, "b")
    thay, tiep, trang = [], "", 0
    while tiep is not None:
        r = goi("a", "GET", "/docs", params={"truoc": tiep}).json()
        thay += [x["id"] for x in r["van_ban"]]
        tiep, trang = r["tiep"], trang + 1
    assert trang == 3 and len(thay) == len(set(thay)) and set(thay) == ids
    assert goi("a", "DELETE", "/docs").json()["da_xoa"] == len(ids)
    assert goi("a", "GET", "/docs").json()["van_ban"] == [] and goi("b", "GET", f"/docs/{b}").status_code == 200
    assert kho.deleted.count_documents({}) == len(ids)


def test_limits(goi, moi_truong):
    moi_truong.setattr(luu, "MAX_VAN_BAN", 2)
    moi_truong.setattr(luu, "MAX_BAN", 1)
    did = _luu(goi)
    _luu(goi)
    assert goi("a", "POST", "/docs", _than()).json()["ma"] == "day"
    assert goi("a", "POST", f"/docs/{did}/versions", {"phien_ban_mau": 1, "vai_tro": "ben_cho_vay", "so_hien_co": 1, "v": KHOAN}).json()["ma"] == "day"
    assert goi("a", "POST", "/docs", _than({"cho_vay_ho_ten": "x" * luu.MAX_BODY})).status_code == 413


def _them(v=None, **k):
    return {"phien_ban_mau": 1, "vai_tro": "ben_cho_vay", "so_hien_co": 1, "v": KHOAN if v is None else v, **k}


def test_role_is_fixed_per_document(goi, kho):
    did = _luu(goi)
    truoc = _byte(kho.docs)
    r = goi("a", "POST", f"/docs/{did}/versions", _them(vai_tro="ben_vay"))
    assert r.status_code == 409 and r.json()["ma"] == "doi_vai" and r.json()["detail"] == "Bạn đã đổi vai của mình, nên cần lưu thành văn bản mới."
    # Ô của bên kia theo vai mới thì vẫn báo bên kia, không ghi gì
    assert goi("a", "POST", f"/docs/{did}/versions", _them({**TOI, **KHOAN}, vai_tro="ben_vay")).json()["ma"] == "ben_kia"
    assert _byte(kho.docs) == truoc
    assert goi("a", "POST", f"/docs/{did}/versions", _them()).status_code == 200
    r = goi("a", "POST", f"/docs/{did}/versions", _them(vai_tro="ben_vay", so_hien_co=2))              # so với bản mới nhất
    assert r.json()["ma"] == "doi_vai" and len(goi("a", "GET", f"/docs/{did}").json()["ban"]) == 2


def test_unreadable_previous_version_refuses_new_one(goi, kho, moi_truong):
    did = _luu(goi)
    truoc = _byte(kho.docs)
    moi_truong.setenv(luu.KEYS, K2)                                                       # mất khoá cũ: không biết vai của bản trước
    r = goi("a", "POST", f"/docs/{did}/versions", _them())
    assert r.status_code == 409 and r.json()["ma"] == "khong_ro_vai" and _byte(kho.docs) == truoc


def test_open_returns_the_template_even_when_drafting_is_off(goi, moi_truong):
    did = _luu(goi)
    moi_truong.setenv(flags.DRAFTING, "0")
    d = goi("a", "GET", f"/docs/{did}").json()
    assert d["mau"]["ma"] == "xac_nhan_no" and d["mau"]["dieu_khoan"] and all("dinh_danh" in t for t in d["mau"]["truong"])


def test_storage_lists_only_types_that_open_a_card(goi, moi_truong):
    """Nút [Soạn văn bản]: chỉ loại đang bật và có mẫu, mỗi loại một dòng giải thích."""
    moi_truong.setenv(flags.TYPES, "vay,xac_nhan_no,uy_quyen_don_gian,thue_nha,ban_xe")
    moi_truong.setenv(flags.ALLOW_NHAP, "1")
    ds = goi("a", "GET", "/storage").json()["loai"]
    assert [x["ma"] for x in ds] == ["vay", "xac_nhan_no", "uy_quyen_don_gian", "thue_nha", "ban_xe"] and all(x["ten"] and x["mo_ta"] for x in ds)
    from datetime import date
    from services.drafting import types as khai_bao_loai
    moi_truong.setattr(khai_bao_loai, "hom_nay", lambda: date(2027, 7, 1))                 # mẫu thuê nhà hết hạn: không mở được thẻ nữa
    assert [x["ma"] for x in goi("a", "GET", "/storage").json()["loai"]] == ["vay", "xac_nhan_no", "uy_quyen_don_gian", "ban_xe"]
    moi_truong.setenv(flags.TYPES, "vay")
    assert [x["ma"] for x in goi("a", "GET", "/storage").json()["loai"]] == ["vay"]


def test_user_who_left_the_list_keeps_saved_documents(goi, moi_truong):
    """Rời DRAFTING_USERS: vẫn xem (kèm mẫu để dựng lại, tải Word), xoá; không lưu mới, và trả lời giống hệt khi tắt cờ."""
    did, bo = _luu(goi), _luu(goi)
    assert goi("a", "GET", "/storage").json()["soan"] is True
    ra = []
    for bien, gt in ((flags.DRAFTING, "0"), (flags.USERS, "b")):
        with moi_truong.context() as m:
            m.setenv(bien, gt)
            ra.append([goi("a", "GET", d).json() for d in ("/storage", "/docs", f"/docs/{did}")])
            assert goi("a", "POST", "/docs", _than()).status_code == 503
    assert ra[0] == ra[1] and "soan" not in ra[1][0] and ra[1][0]["con_van_ban"] is True and ra[1][0]["ghi_duoc"] is False
    moi_truong.setenv(flags.USERS, "b")
    d = goi("a", "GET", f"/docs/{did}").json()
    assert d["ban"][0]["v"]["so_tien"] == KHOAN["so_tien"] and d["mau"]["dieu_khoan"]
    assert goi("a", "DELETE", f"/docs/{bo}").status_code == 200 and goi("a", "DELETE", "/docs").json()["da_xoa"] == 1
    assert goi("b", "GET", "/storage").json()["soan"] is True


# ── người khác ────────────────────────────────────────────────────────────────
def test_other_user_gets_404_everywhere(goi, kho):
    did = _luu(goi, "a")
    truoc = _byte(kho.docs)
    v = {"phien_ban_mau": 1, "vai_tro": "ben_cho_vay", "so_hien_co": 1, "v": KHOAN}
    la = uuid.uuid4().hex
    for cach, duoi, than in (("GET", "", None), ("DELETE", "", None), ("POST", "/versions", v), ("POST", "/versions", {**v, "user_id": "a", "uid": "a"})):
        r, khong = goi("b", cach, f"/docs/{did}{duoi}", than, params={"user_id": "a"}), goi("b", cach, f"/docs/{la}{duoi}", than)
        assert r.status_code == 404 and (r.json(), r.status_code) == (khong.json(), khong.status_code)      # như văn bản không tồn tại
    assert goi("b", "GET", "/docs", params={"user_id": "a"}).json()["van_ban"] == []
    assert goi("b", "GET", "/storage").json()["con_van_ban"] is False
    assert goi("b", "DELETE", "/docs").json()["da_xoa"] == 0
    assert _byte(kho.docs) == truoc and kho.deleted.count_documents({}) == 0


def test_login_required(goi):
    for cach, duong in (("GET", "/storage"), ("GET", "/docs"), ("POST", "/docs"), ("DELETE", "/docs"), ("GET", "/docs/x"), ("DELETE", "/docs/x"), ("POST", "/docs/x/versions")):
        assert goi("", cach, duong).status_code == 401


def test_ciphertext_moved_elsewhere_does_not_open(goi, kho):
    from datetime import datetime, timezone
    did = _luu(goi)
    goc = kho.docs.find_one({"_id": did})
    kho.docs.insert_one({**goc, "_id": "f" * 32, "user_id": "b"})                         # sang người khác
    assert goi("b", "GET", f"/docs/{'f' * 32}").status_code == 503
    kho.docs.insert_one({**goc, "_id": "e" * 32, "ma_the": "x"})                          # sang văn bản khác
    assert goi("a", "GET", f"/docs/{'e' * 32}").status_code == 503
    kho.docs.update_one({"_id": did}, {"$push": {"phien_ban": {**goc["phien_ban"][0], "so": 2, "luc": datetime.now(timezone.utc)}}})
    assert [b["mo_duoc"] for b in goi("a", "GET", f"/docs/{did}").json()["ban"]] == [True, False]      # sang phiên bản khác
    assert [x["mo_duoc"] for x in goi("b", "GET", "/docs").json()["van_ban"]] == [False]


# ── bên kia ───────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("o", [*KIA, "noi_ky"])
def test_other_party_fields_are_refused(goi, kho, o):
    for gt in (KIA.get(o, "xã Hến Wx"), ""):
        r = goi("a", "POST", "/docs", _than({**TOI, **KHOAN, o: gt}))
        assert r.status_code == 422 and r.json()["ma"] == "ben_kia" and r.json()["o"] == [o]
        assert not gt or gt not in r.text
    did = _luu(goi)
    r = goi("a", "POST", f"/docs/{did}/versions", {"phien_ban_mau": 1, "vai_tro": "ben_cho_vay", "so_hien_co": 1, "v": {**TOI, o: "x"}})
    assert r.status_code == 422 and kho.docs.count_documents({}) == 1 and kho.docs.find_one({"_id": did})["so_phien_ban"] == 1


def test_account_number_and_purpose_in_loan_contract(goi):
    v = {"so_tien": "50.000.000"}
    tk = {"so_tai_khoan": "19031234567018", "ngan_hang": "Ngân hàng Ví Dụ"}                # của bên vay
    assert goi("a", "POST", "/docs", _than({**v, **tk}, loai="vay", vai_tro="ben_vay")).status_code == 200
    assert goi("a", "POST", "/docs", _than({**v, **tk}, loai="vay", vai_tro="ben_cho_vay")).json()["o"] == list(tk)
    for vt in ("ben_vay", "ben_cho_vay"):
        assert goi("a", "POST", "/docs", _than({**v, "muc_dich": "cho Lê Văn Cam sửa nhà"}, loai="vay", vai_tro=vt)).json()["o"] == ["muc_dich"]


def test_without_a_role_nothing_is_saved(goi, kho):
    for vt in (None, "", "ca_hai", "ben_mua", ["ben_vay"]):
        assert goi("a", "POST", "/docs", _than(vai_tro=vt)).json()["ma"] == "thieu_vai_tro"
    assert _byte(kho.docs) == b""


def test_text_cannot_hide_in_number_date_or_choice_fields(goi, kho):
    for o, gt in (("so_tien", "của Lê Văn Cam Wx"), ("ngay_nhan_tien", "Lê Văn Cam Wx"), ("cach_tra", "Lê Văn Cam Wx"), ("lai_suat", "Cam Wx"), ("lai_suat:ky", "Cam Wx"),
                  ("ngay_nhan_tien", "31/02/2024"), ("so_tien", 5), ("so_tien", {"x": "Cam Wx"}), ("cho_vay_can_cuoc", "Cam Wx")):
        r = goi("a", "POST", "/docs", _than({o: gt}))
        assert r.status_code == 422 and r.json()["ma"] == "sai_dang" and "Wx" not in r.text, (o, gt)
    r = goi("a", "POST", "/docs", _than({"Lê Văn Cam Wx": "1"}))
    assert r.json()["ma"] == "o_la" and "Wx" not in r.text
    assert _byte(kho.docs) == b""


def test_every_identity_field_has_an_owner():
    for t in T.LOAI.values():
        for x in t.khai_bao.get("truong") or []:
            assert luu.chu_cua(x) in {*t.vai_tro, "ca_hai"} if x.get("dinh_danh") else luu.chu_cua(x) is None


@pytest.mark.parametrize("sua", [{"cua": None}, {"cua": "ben_la"}, {"cua": "ben_vay", "ben": "ben_vay"}])
def test_template_with_unclear_owner_does_not_load(sua):
    d = yaml.safe_load((ROOT / "services/drafting/types/vay.yaml").read_text(encoding="utf-8"))
    x = next(t for t in d["truong"] if t["id"] == "so_tai_khoan")
    x.update(sua)
    with pytest.raises(T.KhaiBaoLoi, match="so_tai_khoan"):
        T.doc_loai({k: v for k, v in d.items() if k != "chu_du_an_duyet"})


def test_free_text_must_be_marked_as_identity():
    d = yaml.safe_load((ROOT / "services/drafting/types/vay.yaml").read_text(encoding="utf-8"))
    x = next(t for t in d["truong"] if t["id"] == "muc_dich")
    x["dinh_danh"] = False
    del x["cua"], x["nhan_che"]
    with pytest.raises(T.KhaiBaoLoi, match="muc_dich"):
        T.doc_loai(d)


# ── khoá, cờ ──────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("khoa", ["", "k1", "k1:", "k1:abc", "k1:" + base64.b64encode(b"x" * 31).decode(), "k1:" + base64.b64encode(b"x" * 33).decode(), K1 + ",k2:sai", K1 + "," + K1,
                                  K1.split(":")[1], "K 1:" + K1.split(":")[1]])
def test_missing_or_bad_key_writes_nothing(goi, kho, moi_truong, khoa, capsys):
    moi_truong.setenv(luu.KEYS, khoa)
    s = goi("a", "GET", "/storage").json()
    assert s["ghi_duoc"] is False and s["dong_y"] is None and luu.thieu() == [luu.KEYS]
    assert goi("a", "POST", "/docs", _than()).status_code == 503
    assert _byte(kho.docs) == b"" and kho.deleted.count_documents({}) == 0
    assert not any(p and p in capsys.readouterr().out for p in [K1.split(":")[1]])


def test_lost_key_still_lists_and_deletes(goi, kho, moi_truong):
    did = _luu(goi)
    moi_truong.setenv(luu.KEYS, K2)
    moi = _luu(goi)
    ds = {x["id"]: x for x in goi("a", "GET", "/docs").json()["van_ban"]}
    assert ds[did]["mo_duoc"] is False and "đồng" not in ds[did]["ten"] and ds[moi]["mo_duoc"] is True      # một mục hỏng không làm hỏng cả danh sách
    r = goi("a", "GET", f"/docs/{did}")
    assert r.status_code == 503 and r.json()["ma"] == "khong_mo_duoc" and set(r.json()) == {"detail", "ma"}
    assert goi("a", "DELETE", f"/docs/{did}").status_code == 200
    moi_truong.delenv(luu.KEYS)
    assert goi("a", "DELETE", "/docs").json()["da_xoa"] == 1


def test_key_rotation(goi, kho, moi_truong):
    cu = _luu(goi)
    moi_truong.setenv(luu.KEYS, f"{K2},{K1}")
    moi = _luu(goi)
    assert kho.docs.find_one({"_id": moi})["phien_ban"][0]["khoa"] == "k2"
    for did in (cu, moi):
        assert goi("a", "GET", f"/docs/{did}").json()["ban"][0]["v"]["so_tien"] == KHOAN["so_tien"]


@pytest.mark.parametrize("bien, gt", [(luu.STORAGE, "0"), (flags.DRAFTING, "0"), (flags.USERS, ""), (flags.USERS, "b"), (luu.CONTACT_NAME, ""), (luu.CONTACT_EMAIL, ""), (luu.CONTACT_EMAIL, "khong-phai-email"), (luu.USERS, ""), (luu.USERS, "b")])
def test_flag_off_blocks_writes_only(goi, kho, moi_truong, bien, gt):
    did = _luu(goi)
    truoc = _byte(kho.docs)
    moi_truong.setenv(bien, gt)
    s = goi("a", "GET", "/storage").json()
    assert s["ghi_duoc"] is False and s["con_van_ban"] is True
    assert goi("a", "POST", "/docs", _than()).status_code == 503
    assert goi("a", "POST", f"/docs/{did}/versions", {"phien_ban_mau": 1, "vai_tro": "ben_cho_vay", "so_hien_co": 1, "v": KHOAN}).status_code == 503
    assert _byte(kho.docs) == truoc
    assert goi("a", "GET", f"/docs/{did}").json()["ban"][0]["v"] and len(goi("a", "GET", "/docs").json()["van_ban"]) == 1
    assert goi("a", "DELETE", f"/docs/{did}").status_code == 200


def test_storage_is_off_by_default_and_wired_to_production(monkeypatch):
    for k in (luu.STORAGE, luu.USERS, luu.KEYS, luu.CONTACT_NAME, luu.CONTACT_EMAIL):
        monkeypatch.delenv(k, raising=False)
    assert not luu.ghi_duoc("a") and luu.thieu() == []
    env = yaml.safe_load((ROOT / "docker-compose.prod.yml").read_text(encoding="utf-8"))["services"]["backend"]["environment"]
    assert env[luu.STORAGE] == "${DRAFTING_STORAGE:-0}"
    assert all(env[k] == f"${{{k}:-}}" for k in (luu.USERS, luu.KEYS, luu.CONTACT_NAME, luu.CONTACT_EMAIL))      # không giá trị mặc định nào


# ── đồng ý, mẫu đổi ───────────────────────────────────────────────────────────
def test_consent_text_and_proof(goi, kho, moi_truong):
    d = goi("a", "GET", "/storage").json()["dong_y"]
    chu = " ".join(d["doan"])
    assert "Người Phụ Trách, lien.he@example.com" in chu and "{" not in chu and "14 ngày" in chu and "nhạy cảm" in chu
    assert "Không lưu: họ tên" in chu and "đã đồng ý cho bạn" not in chu
    for dy in (None, 0, 1, 2, 4, True, "3"):
        assert goi("a", "POST", "/docs", _than(dong_y=dy)).json()["ma"] == "can_dong_y"
    assert _byte(kho.docs) == b""
    did = _luu(goi)
    x = kho.docs.find_one({"_id": did})["dong_y"]
    assert x["phien_ban"] == 3 and len(x["bam"]) == 64 and x["luc"]
    moi_truong.setattr(luu, "_cau", lambda: {**yaml.safe_load((ROOT / "services/drafting/dong_y.yaml").read_text(encoding="utf-8")), "phien_ban": 4})
    t = {"phien_ban_mau": 1, "vai_tro": "ben_cho_vay", "so_hien_co": 1, "v": KHOAN}
    assert goi("a", "POST", f"/docs/{did}/versions", t).json()["ma"] == "can_dong_y"      # câu hỏi đã đổi thì hỏi lại
    assert goi("a", "POST", f"/docs/{did}/versions", {**t, "dong_y": 4}).status_code == 200


@pytest.mark.parametrize("cu", [1, 2])
def test_account_that_agreed_to_older_text_is_asked_again(goi, kho, moi_truong, cu):
    """Văn bản cũ lưu khi còn câu đồng ý bản 1 hoặc 2: lưu bản sửa thì hỏi lại bằng câu bản 3, chưa đồng ý thì không ghi gì."""
    that = luu._cau
    moi_truong.setattr(luu, "_cau", lambda: {**that(), "phien_ban": cu})
    did = _luu(goi, dong_y=cu)
    assert kho.docs.find_one({"_id": did})["dong_y"]["phien_ban"] == cu
    moi_truong.setattr(luu, "_cau", that)
    truoc = _byte(kho.docs)
    t = {"phien_ban_mau": 1, "vai_tro": "ben_cho_vay", "so_hien_co": 1, "v": {**TOI, "so_tien": "9.000.000"}}
    for dy in ({}, {"dong_y": cu}):
        r = goi("a", "POST", f"/docs/{did}/versions", {**t, **dy})
        assert r.status_code == 409 and r.json()["ma"] == "can_dong_y"
    assert _byte(kho.docs) == truoc and goi("a", "GET", f"/docs/{did}").status_code == 200       # vẫn mở, vẫn xoá được
    hoi = goi("a", "GET", "/storage").json()["dong_y"]
    assert hoi["phien_ban"] == 3 and "phần bạn tự mô tả (như mục đích vay, việc uỷ quyền" in " ".join(hoi["doan"]) and "nơi làm việc" in " ".join(hoi["doan"])
    assert goi("a", "POST", f"/docs/{did}/versions", {**t, "dong_y": 3}).status_code == 200
    assert kho.docs.find_one({"_id": did})["dong_y"]["phien_ban"] == 3
    assert goi("a", "POST", f"/docs/{did}/versions", {**t, "so_hien_co": 2}).status_code == 200   # đã đồng ý bản 3 thì thôi hỏi


def test_consent_text_names_every_field_that_is_not_stored():
    """Ô không của riêng bên nào (nhà cho thuê, tài sản, biển số…) không bao giờ được lưu, và câu đồng ý phải nói đúng như vậy."""
    luu_, khong, *_ = luu._cau()["doan"]
    noi = {"địa chỉ nhà cho thuê": {"dia_chi_nha"}, "mô tả tài sản (nhà đất, món đồ, xe)": {"dac_diem", "thua_dat", "do_dac", "mo_ta_nha_dat", "mo_ta_thue", "mo_ta_mua_ban", "mo_ta_hang", "loi_da_biet", "giay_to", "mo_ta_xe"},
           "biển số": {"bien_so"}, "số khung": {"so_khung"}, "số máy": {"so_may"}, "nơi ký": {"noi_ky"}, "nơi giao": {"noi_giao"}, "nơi làm việc": {"noi_lam"},
           "phần bạn tự mô tả": {"muc_dich", "mo_ta_viec", "mo_ta_dich_vu", "cong_viec", "ket_qua", "dich_vu_khac", "thoa_thuan_khac"}}
    ca_hai = set()
    for loai in filter(lambda x: x.co_mau, T.LOAI.values()):
        rieng = {t["id"] for t in loai.khai_bao["truong"] if t.get("cua") == "ca_hai"}
        for vai in loai.vai_tro:
            assert rieng <= set(luu.khong_luu(loai, vai)), loai.ma
        ca_hai |= rieng
    assert ca_hai == set().union(*noi.values())                 # thêm ô mới thì phải xem lại câu đồng ý
    for cum in noi:
        assert cum in khong and cum not in luu_, cum


def test_authorization_paper_stores_own_part_only(goi, kho, moi_truong):
    moi_truong.setenv(flags.TYPES, "uy_quyen_don_gian")
    chon = {"loai_viec": "nhan", "thu_lao": "khong", "thoi_han_kieu": "den_ngay", "ngay_het_han": "20/06/2027", "uy_quyen_lai": "khong", "nguoi_ky": "mot"}
    nguoi = {k: {f"{k}_ho_ten": "Lê Văn Cam Wx", f"{k}_nam_sinh": "1991", f"{k}_can_cuoc": "001090885522", f"{k}_dia_chi": "ngõ Hến Wx", f"{k}_dien_thoai": "0966552233"} for k in ("uq", "duq")}
    for vai, minh, kia in (("ben_uy_quyen", "uq", "duq"), ("ben_duoc_uy_quyen", "duq", "uq")):
        k = {"loai": "uy_quyen_don_gian", "vai_tro": vai}
        for o, g in {**nguoi[kia], "mo_ta_viec": "Trích lục Wx", "noi_lam": "UBND phường Wx"}.items():
            r = goi("a", "POST", "/docs", _than({**chon, o: g}, **k))
            assert r.status_code == 422 and r.json()["o"] == [o] and "Wx" not in r.text, o
        did = _luu(goi, v={**chon, **nguoi[minh]}, **k)
        d = goi("a", "GET", f"/docs/{did}").json()
        assert re.fullmatch(r"Giấy uỷ quyền, nhận giấy tờ, \d\d/\d\d/\d{4}", d["ten"])
        assert set(d["ban"][0]["o_khong_luu"]) == {*nguoi[kia], "mo_ta_viec", "noi_lam"}


def test_contact_is_not_hard_coded():
    for p in [*(ROOT / "services/drafting").rglob("*.py"), *(ROOT / "services/drafting").glob("*.yaml"), ROOT / "docker-compose.prod.yml", ROOT / ".env.prod.example"]:
        assert not re.search(r"[\w.]+@gmail\.com", p.read_text(encoding="utf-8")), p.name


def test_changed_template_is_reported(goi, moi_truong):
    did = _luu(goi)
    moi_truong.setattr(luu, "bam_mau", lambda ma: "khac")                                 # đổi điều khoản mà quên tăng phien_ban
    b = goi("a", "GET", f"/docs/{did}").json()["ban"][0]
    assert b["mau_da_doi"] is True and b["v"]["so_tien"] == KHOAN["so_tien"]
    assert goi("a", "POST", "/docs", _than(phien_ban_mau=2)).json()["ma"] == "mau_da_doi"      # trang mở từ trước khi mẫu đổi


def test_disabled_type_is_not_saved_but_still_opens(goi, moi_truong):
    did = _luu(goi)
    moi_truong.setenv(flags.TYPES, "vay")
    assert goi("a", "POST", "/docs", _than()).json()["ma"] == "loai_la"
    assert goi("a", "GET", f"/docs/{did}").status_code == 200


# ── không lộ giá trị ──────────────────────────────────────────────────────────
def _bo_ngau_nhien(d: dict) -> dict:
    """Bỏ đúng các trường ngẫu nhiên, đúng chỗ của chúng: bốn chữ số có thể trùng tình cờ với mã hay byte ngẫu nhiên (khoảng 1 lần trong 1.500)."""
    ra = {k: v for k, v in d.items() if k not in ("_id", "ma_the")}
    if "phien_ban" in ra:
        ra["phien_ban"] = [{k: v for k, v in b.items() if k not in ("khoa", "nonce", "ma")} for b in ra["phien_ban"]]
    return ra


def _khong_doc_duoc(ma) -> None:
    """Bản mã: byte, không phải JSON, không phải chữ, không có đoạn chữ thường nào dài."""
    assert isinstance(ma, bytes) and len(ma) > 16, "ma không phải bản mã"
    with pytest.raises(ValueError):
        json.loads(ma)
    with pytest.raises(UnicodeDecodeError):
        ma.decode("utf-8")
    assert not re.search(rb"[\x20-\x7e]{24}", ma), "ma có đoạn chữ đọc được"


def _khong_lo_gia_tri(kho) -> None:
    ds = [*kho.docs.find({}), *kho.deleted.find({})]
    assert ds
    tho, gon = _byte(kho.docs) + _byte(kho.deleted), b"".join(bson.encode(_bo_ngau_nhien(d)) for d in ds)
    for s in MOI + ["Bưởi", "Đoài", "ben_cho_vay", "mot_lan"]:
        for dang in (s, s.encode("ascii", "backslashreplace").decode(), json.dumps(s)[1:-1], base64.b64encode(s.encode()).decode().rstrip("=")):
            b = dang.encode()
            assert b not in (gon if len(b) <= 4 else tho), s                             # tính theo byte: "Bưởi" dài 7 byte nên vẫn dò toàn bộ
    # Các trường đã bỏ ở trên phải đúng dạng, để không thành chỗ giấu giá trị
    for d in ds:
        assert re.fullmatch(r"[0-9a-f]{32}", d["_id"]), "_id"
        assert "ma_the" not in d or str(uuid.UUID(d["ma_the"])) == d["ma_the"], "ma_the"
        for b in d.get("phien_ban", []):
            assert b["khoa"] == K1.split(":")[0], "khoa"
            assert isinstance(b["nonce"], bytes) and len(b["nonce"]) == 12, "nonce"
            _khong_doc_duoc(b["ma"])


def test_table_holds_no_value_in_clear(goi, kho):
    _luu(goi)
    _khong_lo_gia_tri(kho)
    [d] = kho.docs.find({})
    assert set(d) == {"_id", "user_id", "ma_the", "loai", "tao_luc", "sua_luc", "so_phien_ban", "dong_y", "phien_ban"}
    assert set(d["phien_ban"][0]) == {"so", "luc", "phien_ban_mau", "khoa", "nonce", "ma"}


def test_random_bytes_equal_to_a_year_are_not_a_leak(goi, kho, monkeypatch):
    """Ca từng đỏ ngẫu nhiên trên CI: mã văn bản, mã thẻ, nonce tình cờ chứa đúng bốn chữ số của năm sinh."""
    monkeypatch.setattr(luu.uuid, "uuid4", lambda: uuid.UUID("708b3198-37b3-430d-915d-77b6bdb01991"))
    monkeypatch.setattr(luu.os, "urandom", lambda n: b"19831991zzzz"[:n])
    _luu(goi, ma_the="708b1983-37b3-430d-915d-77b6bdb01991")
    assert b"1983" in _byte(kho.docs) and b"1991" in _byte(kho.docs)
    _khong_lo_gia_tri(kho)


NAM = TOI["cho_vay_nam_sinh"]


@pytest.mark.parametrize("sua, bao", [
    pytest.param(lambda d, x: {**x, "ma": json.dumps(d, ensure_ascii=False).encode()}, "Trần Thị Bưởi Zq", id="ca-ban-khong-ma-hoa"),
    pytest.param(lambda d, x: {**x, "ma": json.dumps({"v": {"cho_vay_nam_sinh": d["v"]["cho_vay_nam_sinh"]}}).encode()}, "DID NOT RAISE", id="ma-la-json-chi-co-nam-sinh"),
    pytest.param(lambda d, x: {**x, "ma": b"nam sinh " + NAM.encode() + b" cua ben cho vay"}, "DID NOT RAISE", id="ma-la-chu-co-nam-sinh"),
    pytest.param(lambda d, x: {**x, "ma": x["ma"] + b"cho_vay_nam_sinh: " + NAM.encode() + b" ."}, "đoạn chữ đọc được", id="nam-sinh-noi-sau-ban-ma"),
    pytest.param(lambda d, x: {**x, "ma": NAM.encode()}, "không phải bản mã", id="ma-chi-la-nam-sinh"),
    pytest.param(lambda d, x: {**x, "nam_sinh": NAM}, NAM, id="nam-sinh-o-truong-rieng"),
    pytest.param(lambda d, x: {**x, "them": {"ma": NAM}}, NAM, id="nam-sinh-trong-truong-long"),
    pytest.param(lambda d, x: {**x, "khoa": NAM}, "khoa", id="nam-sinh-o-khoa"),
    pytest.param(lambda d, x: {**x, "nonce": NAM.encode()}, "nonce", id="nam-sinh-o-nonce"),
])
def test_leak_check_still_fails_when_a_value_is_stored_in_clear(goi, kho, monkeypatch, sua, bao):
    """Phép dò phải đỏ, đúng lý do, khi giá trị bị ghi thẳng, kể cả khi chỉ lọt năm sinh."""
    ma_hoa = luu._ma_hoa
    monkeypatch.setattr(luu, "_ma_hoa", lambda d, *k: sua(d, ma_hoa(d, *k)))
    _luu(goi)
    with pytest.raises((AssertionError, pytest.fail.Exception), match=re.escape(bao)):
        _khong_lo_gia_tri(kho)


def test_logs_and_errors_hold_no_value(goi, kho, capfd, caplog):
    caplog.set_level("DEBUG")
    did = _luu(goi)
    ra = [goi("a", "GET", "/docs/" + did + "x").text, goi("a", "POST", "/docs", _than({**TOI, **KIA})).text,
          goi("a", "POST", "/docs", [*MOI]).text, goi("a", "POST", "/docs", " ".join(MOI)).text, goi("a", "POST", "/docs", None, content=("{" + " ".join(MOI)).encode()).text,
          goi("a", "POST", "/docs", {"loai": MOI, "phien_ban_mau": MOI, "v": MOI, "ma_the": MOI}).text, goi("a", "POST", "/docs", _than(ma_the=" ".join(MOI))).text,
          goi("a", "POST", f"/docs/{did}/versions", {"so_hien_co": MOI, "phien_ban_mau": 1, "v": KIA}).text, goi("a", "GET", "/docs", params={"truoc": " ".join(MOI)}).text]
    if isinstance(kho.docs, Bang):
        kho.docs.hong = True                                                              # lỗi Mongo chép lại nội dung
        for cach, duong, than in (("POST", "/docs", _than()), ("GET", "/docs", None), ("GET", f"/docs/{did}", None), ("DELETE", "/docs", None), ("DELETE", f"/docs/{did}", None)):
            r = goi("a", cach, duong, than)
            assert r.status_code == 503 and r.json()["ma"] == "tam_loi"
            ra.append(r.text)
        assert goi("a", "GET", "/storage").json() == {"ghi_duoc": False, "con_van_ban": None, "dong_y": None, "soan": True, "loai": [{"ma": x, "ten": T.LOAI[x].ten, "mo_ta": su_kien.MO_TA[x]} for x in flags.loai_bat() if T.LOAI[x].co_mau]}
    o = capfd.readouterr()
    chu = " ".join([*ra, o.out, o.err, *(r.getMessage() for r in caplog.records if not r.name.startswith("httpx"))])      # httpx: máy khách của test
    for s in [*MOI, K1.split(":")[1]]:
        assert s not in chu, s
    assert did not in " ".join([*ra, o.out, o.err])
    assert "[LuuVanBan] tao loai=xac_nhan_no" in chu


# ── agent, bộ nhớ chat không chạm được ────────────────────────────────────────
def test_agent_chat_and_memory_cannot_reach_the_table():
    """Chỉ luu.py, luu_api.py biết bảng này; rag_api chỉ gắn router, không giữ kho ở biến nào mà endpoint khác dùng được."""
    duoc = {ROOT / "services/drafting/luu.py", ROOT / "services/drafting/luu_api.py"}
    dau = re.compile(r"drafting_docs|drafting_deleted|drafting_tam|DRAFTING_STORAGE|luu_api|import luu\b|drafting\.luu\b")
    for goc in ("services", "agents", "chat_history", "retrieve", "data_processing", "scripts"):
        for p in (ROOT / goc).rglob("*.py"):
            assert p in duoc or not dau.search(p.read_text(encoding="utf-8")), p
    src = (ROOT / "rag_api.py").read_text(encoding="utf-8")
    dong = [x for x in src.splitlines() if dau.search(x) or "_luu_" in x]
    assert len(dong) == 5 and sum("include_router" in x for x in dong) == 1, dong
    for ham in ast.walk(ast.parse(src)):
        if isinstance(ham, (ast.FunctionDef, ast.AsyncFunctionDef)):
            assert not {n.id for n in ast.walk(ham) if isinstance(n, ast.Name)} & {"_luu_van_ban", "_luu_api"}, ham.name


def test_agent_tools_do_not_offer_saved_documents():
    from services.agentic_rag import RAG_AGENT_TOOLS
    assert not re.search(r"drafting|văn bản đã lưu|văn bản của tôi", json.dumps(RAG_AGENT_TOOLS, ensure_ascii=False), re.I)
