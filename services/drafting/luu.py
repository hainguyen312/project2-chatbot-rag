"""Lưu văn bản vào tài khoản (docs/specs/drafting-v1/03-thiet-ke.md mục 12), cờ DRAFTING_STORAGE.

- Chỉ nhận giá trị các ô của chính người dùng và nội dung giao dịch. Ô định danh của bên kia, hoặc có thể nhắc tới cả hai bên, bị từ chối.
- Nội dung mã hoá AES-256-GCM trước khi ghi; thiếu hoặc sai khoá thì không ghi gì. Mất khoá là mất văn bản.
- Tắt cờ chỉ chặn ghi: danh sách, mở, xoá vẫn chạy.
- Agent, bộ nhớ chat không được dùng file này; chỉ luu_api.py gọi (tests/test_drafting_luu.py).
Log chỉ có thao tác, mã loại, tên lỗi.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import os
import re
import uuid
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from typing import Any, Optional

import yaml

from . import flags
from .types import HERE, LOAI, Loai

STORAGE = "DRAFTING_STORAGE"
USERS = "DRAFTING_STORAGE_USERS"             # uid Firebase được phép lưu, cách nhau dấu phẩy; rỗng = không ai
KEYS = "DRAFTING_STORAGE_KEYS"               # "<mã khoá>:<32 byte base64>", nhiều khoá cách nhau dấu phẩy; khoá đầu để ghi
CONTACT_NAME = "DRAFTING_STORAGE_CONTACT_NAME"
CONTACT_EMAIL = "DRAFTING_STORAGE_CONTACT_EMAIL"

# Tiền tố chung drafting_: scripts/backup.sh loại mọi bảng có tiền tố này, scripts/backup_drafting.sh sao lưu riêng.
DOCS = "drafting_docs"
DELETED = "drafting_deleted"                 # {_id: mã văn bản, luc}: để khôi phục sao lưu không làm văn bản đã xoá sống lại
MAX_BODY = 64 * 1024
MAX_BAN = 50
MAX_VAN_BAN = 200
TRANG = 50
_VN = timezone(timedelta(hours=7))
_MA_THE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")      # crypto.randomUUID() ở trình duyệt


class Loi(Exception):
    """Lỗi trả cho người dùng. `chu` và `o` không bao giờ chứa giá trị họ gửi."""

    def __init__(self, status: int, ma: str, chu: str, o: Optional[list[str]] = None, them: Optional[dict[str, Any]] = None):
        super().__init__(ma)
        self.status, self.ma, self.chu, self.o, self.them = status, ma, chu, o or [], them or {}


KHONG_CO = ("khong_co", "Không tìm thấy văn bản này.")
KHONG_MO = ("khong_mo_duoc", "Không mở được văn bản này lúc này. Văn bản vẫn còn, bạn thử lại sau.")
TAM_LOI = ("tam_loi", "Chưa làm được lúc này, bạn thử lại sau.")


# ── Khoá ──────────────────────────────────────────────────────────────────────
def doc_khoa() -> tuple[list[tuple[str, bytes]], bool]:
    """([(mã khoá, khoá)], mọi khoá đều đúng dạng). Khoá sai không bao giờ được in ra."""
    ra: list[tuple[str, bytes]] = []
    dung = True
    for x in filter(None, (p.strip() for p in os.getenv(KEYS, "").split(","))):
        ma, _, b = x.partition(":")
        try:
            k = base64.b64decode(b, validate=True)
        except (binascii.Error, ValueError):
            k = b""
        if re.fullmatch(r"[a-z0-9]{1,16}", ma) and len(k) == 32 and ma not in {m for m, _ in ra}:
            ra.append((ma, k))
        else:
            dung = False
    return ra, dung and bool(ra)


def _kem(uid: str, did: str, so: int, loai: str) -> bytes:
    """Dữ liệu xác thực: chép bản mã sang người, văn bản, phiên bản hay loại khác thì không giải được."""
    return json.dumps(["drafting-v1", uid, did, so, loai], ensure_ascii=False).encode()


def _ma_hoa(d: dict[str, Any], uid: str, did: str, so: int, loai: str) -> dict[str, Any]:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    ks, dung = doc_khoa()
    if not dung:
        raise Loi(503, "chua_luu_duoc", CHUA_LUU)
    nonce = os.urandom(12)
    chu = json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode()
    return {"khoa": ks[0][0], "nonce": nonce, "ma": AESGCM(ks[0][1]).encrypt(nonce, chu, _kem(uid, did, so, loai))}


def _giai_ma(b: dict[str, Any], uid: str, did: str, loai: str) -> Optional[dict[str, Any]]:
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    k = dict(doc_khoa()[0]).get(b.get("khoa"))
    if k is None:
        return None
    try:
        return json.loads(AESGCM(k).decrypt(bytes(b["nonce"]), bytes(b["ma"]), _kem(uid, did, b["so"], loai)))
    except (InvalidTag, ValueError, KeyError, TypeError):
        return None


# ── Điều kiện được lưu ────────────────────────────────────────────────────────
CHUA_LUU = "Hiện chưa lưu thêm được. Văn bản vẫn còn trên trình duyệt này."


def lien_he() -> Optional[tuple[str, str]]:
    ten, email = os.getenv(CONTACT_NAME, "").strip(), os.getenv(CONTACT_EMAIL, "").strip()
    return (ten, email) if ten and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) else None


def thieu() -> list[str]:
    """Tên các biến còn thiếu hoặc sai khi đã bật DRAFTING_STORAGE; không bao giờ có giá trị."""
    if not flags._on(STORAGE):
        return []
    return [ten for ten, ok in ((flags.DRAFTING, flags.on()), (flags.USERS, flags.ai()), (KEYS, doc_khoa()[1]), (f"{CONTACT_NAME}/{CONTACT_EMAIL}", lien_he()), (USERS, _duoc_phep())) if not ok]


def _duoc_phep() -> set[str]:
    return {x.strip() for x in os.getenv(USERS, "").split(",") if x.strip()}


def ghi_duoc(uid: str) -> bool:
    """Lưu mới cần được soạn. Người đã rời DRAFTING_USERS chỉ còn mở, tải và xoá văn bản cũ."""
    return flags._on(STORAGE) and not thieu() and flags.cho(uid) and uid in _duoc_phep()


@lru_cache(maxsize=1)
def _cau() -> dict[str, Any]:
    with open(os.path.join(HERE, "dong_y.yaml"), encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def cau_dong_y() -> dict[str, Any]:
    d, lh = _cau(), lien_he()
    if lh is None:
        raise Loi(503, "chua_luu_duoc", CHUA_LUU)
    return {**d, "doan": [x.replace("{ten}", lh[0]).replace("{email}", lh[1]) for x in d["doan"]]}


def _dong_y(gui: Any, luc: datetime) -> dict[str, Any]:
    """Bằng chứng đồng ý: thời điểm, phiên bản và dấu vân tay của đúng câu đã hiện."""
    d = cau_dong_y()
    if type(gui) is not int or gui != d["phien_ban"]:
        raise Loi(409, "can_dong_y", "Bạn cần đọc và đồng ý trước khi lưu.")
    return {"luc": luc, "phien_ban": gui, "bam": hashlib.sha256(json.dumps(d, ensure_ascii=False, sort_keys=True).encode()).hexdigest()}


# ── Kiểm giá trị ──────────────────────────────────────────────────────────────
def chu_cua(t: dict[str, Any]) -> Optional[str]:
    """Ô định danh là của ai: mã một bên, hoặc CA_HAI. None: ô không định danh."""
    return (t.get("ben") or t["cua"]) if t.get("dinh_danh") else None


def khong_luu(loai: Loai, vai_tro: str) -> list[str]:
    """Mã các ô không được gửi lên khi người dùng là `vai_tro`."""
    return [t["id"] for t in loai.khai_bao["truong"] if chu_cua(t) not in (None, vai_tro)]


def _so(s: str) -> str:
    return re.sub(r"[\s.]", "", s)


def _ngay(s: str) -> bool:
    m = re.fullmatch(r"(\d{1,2})[/.\-\s](\d{1,2})[/.\-\s](\d{4})", s, re.A)
    n = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s, re.A)
    try:
        date(*map(int, (m[3], m[2], m[1]) if m else n.groups()))      # type: ignore[union-attr]
        return True
    except (AttributeError, ValueError):
        return False


# Cùng cách đọc với frontend/src/lib/draft-form.ts `doc`: chữ không lọt được vào ô số, ngày, lựa chọn
_DANG = {
    "tien": lambda s: re.fullmatch(r"\d{1,15}", _so(s), re.A), "phan_tram": lambda s: re.fullmatch(r"\d{1,4}([.,]\d{1,4})?", s, re.A),
    "thang": lambda s: re.fullmatch(r"\d{1,4}", s, re.A), "so": lambda s: re.fullmatch(r"\d{1,4}", s, re.A), "ngay": _ngay,
    "nam": lambda s: re.fullmatch(r"(19|20)\d{2}", s, re.A), "can_cuoc": lambda s: re.fullmatch(r"\d{12}", _so(s), re.A),
    "dien_thoai": lambda s: re.fullmatch(r"0\d{9}", _so(s), re.A), "so_tai_khoan": lambda s: re.fullmatch(r"\d{4,24}", _so(s), re.A),
    "chu": lambda s: len(s) <= 500,
}


def _kiem(loai: Loai, vai_tro: Any, v: Any) -> dict[str, str]:
    if not isinstance(vai_tro, str) or vai_tro not in loai.vai_tro:
        raise Loi(422, "thieu_vai_tro", "Chưa rõ bạn là bên nào nên chưa lưu được.")
    if not isinstance(v, dict):
        raise Loi(422, "sai_dang", "Dữ liệu gửi lên không đúng dạng.")
    o = {t["id"]: t for t in loai.khai_bao["truong"]}
    ky = {f"{k}:ky" for k, t in o.items() if t["kieu"] == "phan_tram"}
    cam = [k for k in khong_luu(loai, vai_tro) if k in v]              # có mặt là từ chối, kể cả khi trống
    if cam:
        raise Loi(422, "ben_kia", "Thông tin của bên kia không được lưu.", cam)
    if any(k not in o and k not in ky for k in v):
        raise Loi(422, "o_la", "Có ô không thuộc mẫu này.")            # không nhắc lại tên ô: có thể là chữ người dùng gõ
    ra: dict[str, str] = {}
    for k, s in v.items():
        s = s.strip() if isinstance(s, str) else s
        if s == "":
            continue
        dung = isinstance(s, str) and (s in ("thang", "nam") if k in ky else s in {c["ma"] for c in o[k]["lua_chon"]} if o[k]["kieu"] == "chon"
                                       else bool(_DANG[o[k]["kieu"]](s)))
        if not dung:
            raise Loi(422, "sai_dang", "Có ô chưa đúng dạng.", [k])
        ra[k] = s
    if not ra:
        raise Loi(422, "trong", "Văn bản chưa có nội dung nào để lưu.")
    return ra


@lru_cache(maxsize=32)
def bam_mau(ma: str) -> str:
    """Vân tay của phần mẫu ảnh hưởng tới văn bản in ra: mẫu đổi mà quên tăng phien_ban vẫn phát hiện được."""
    d = LOAI[ma].khai_bao
    o = [{k: t.get(k) for k in ("id", "ten", "kieu", "ben", "khi", "in_ra", "tinh", "lua_chon")} for t in d["truong"]]
    return hashlib.sha256(json.dumps([d["van_ban"], d["dieu_khoan"], d["vai_tro"], o], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


# ── Kho ───────────────────────────────────────────────────────────────────────
def _gio() -> datetime:
    t = datetime.now(timezone.utc)
    return t.replace(microsecond=t.microsecond // 1000 * 1000)


def _iso(t: datetime) -> str:
    return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).isoformat()


def ten_van_ban(loai: str, luc: datetime, v: Optional[dict[str, str]]) -> str:
    """"Giấy xác nhận nợ, 30.000.000 đồng, 23/12/2026": loại, lựa chọn có `ngan`, số tiền, ngày lưu. Không bao giờ lấy từ ô chữ."""
    ten = LOAI[loai].ten if loai in LOAI else "văn bản"
    tien = _so((v or {}).get("so_tien", ""))
    chon = [c["ngan"] for t in (LOAI[loai].khai_bao.get("truong") or [] if loai in LOAI else []) if t["kieu"] == "chon"
            for c in t["lua_chon"] if c.get("ngan") and c["ma"] == (v or {}).get(t["id"])]
    luc = (luc if luc.tzinfo else luc.replace(tzinfo=timezone.utc)).astimezone(_VN)
    return ", ".join([ten[0].upper() + ten[1:], *chon, *([f"{int(tien):,} đồng".replace(",", ".")] if tien.isdigit() else []), luc.strftime("%d/%m/%Y")])


class Kho:
    def __init__(self, docs: Any, deleted: Any):
        self.docs, self.deleted = docs, deleted

    @classmethod
    def from_env(cls) -> Optional["Kho"]:
        uri = os.getenv("MONGODB_URI", "").strip()
        if not uri:
            return None
        from pymongo import MongoClient

        db = MongoClient(uri, serverSelectionTimeoutMS=10000)[os.getenv("MONGODB_DB") or "chatbot_rag"]
        return cls(db[DOCS], db[DELETED])

    def tao_index(self) -> None:
        """Chỉ gọi trước lần ghi: chưa bật cờ thì không tạo bảng nào."""
        self.docs.create_index([("user_id", 1), ("tao_luc", -1), ("_id", -1)])
        self.docs.create_index([("user_id", 1), ("ma_the", 1)], unique=True)

    # ghi
    def _ban(self, uid: str, did: str, so: int, loai: Loai, gui: dict[str, Any], luc: datetime) -> dict[str, Any]:
        v = _kiem(loai, gui.get("vai_tro"), gui.get("v"))
        return {"so": so, "luc": luc, "phien_ban_mau": loai.phien_ban, **_ma_hoa({"vai_tro": gui["vai_tro"], "v": v, "mau": bam_mau(loai.ma)}, uid, did, so, loai.ma)}

    @staticmethod
    def _loai(uid: str, ma: Any, phien_ban_mau: Any) -> Loai:
        if not ghi_duoc(uid):
            raise Loi(503, "chua_luu_duoc", CHUA_LUU)
        if not isinstance(ma, str) or ma not in flags.loai_bat() or not LOAI[ma].co_mau:
            raise Loi(422, "loai_la", "Mình chưa lưu được loại văn bản này.")
        if type(phien_ban_mau) is not int or phien_ban_mau != LOAI[ma].phien_ban:
            raise Loi(409, "mau_da_doi", "Mẫu này vừa được cập nhật. Bạn tải lại trang rồi tạo lại văn bản.")
        return LOAI[ma]

    def tao(self, uid: str, gui: dict[str, Any]) -> dict[str, Any]:
        from pymongo.errors import DuplicateKeyError

        loai = self._loai(uid, gui.get("loai"), gui.get("phien_ban_mau"))
        ma_the = gui.get("ma_the")
        if not isinstance(ma_the, str) or not _MA_THE.fullmatch(ma_the):
            raise Loi(422, "sai_dang", "Dữ liệu gửi lên không đúng dạng.")
        luc, did = _gio(), uuid.uuid4().hex
        dy = _dong_y(gui.get("dong_y"), luc)
        ban = self._ban(uid, did, 1, loai, gui, luc)
        self.tao_index()
        cu = self.docs.find_one({"user_id": uid, "ma_the": ma_the}, {"_id": 1})
        if cu is None and self.docs.count_documents({"user_id": uid}, limit=MAX_VAN_BAN) >= MAX_VAN_BAN:
            raise Loi(409, "day", f"Tài khoản đã lưu {MAX_VAN_BAN} văn bản. Bạn xoá bớt rồi lưu lại.")
        try:
            if cu is None:
                self.docs.insert_one({"_id": did, "user_id": uid, "ma_the": ma_the, "loai": loai.ma, "tao_luc": luc, "sua_luc": luc,
                                      "so_phien_ban": 1, "dong_y": dy, "phien_ban": [ban]})
                print(f"[LuuVanBan] tao loai={loai.ma}", flush=True)
                return {"id": did, "so": 1, "luc": _iso(luc)}
        except DuplicateKeyError:                                      # bấm hai lần, hoặc gửi lại sau khi mất mạng
            cu = self.docs.find_one({"user_id": uid, "ma_the": ma_the}, {"_id": 1})
        raise Loi(409, "da_luu", "Văn bản này đã được lưu.", them={"id": (cu or {}).get("_id")})

    def them_ban(self, uid: str, did: str, gui: dict[str, Any]) -> dict[str, Any]:
        d = self.docs.find_one({"_id": did, "user_id": uid}, {"loai": 1, "so_phien_ban": 1, "dong_y": 1, "phien_ban": {"$slice": -1}})
        if d is None:
            raise Loi(404, *KHONG_CO)
        loai = self._loai(uid, d["loai"], gui.get("phien_ban_mau"))
        luc, cu = _gio(), d["so_phien_ban"]
        if type(gui.get("so_hien_co")) is not int or gui["so_hien_co"] != cu:
            raise Loi(409, "ban_cu", "Văn bản này đã có bản mới hơn. Bạn mở lại rồi sửa.", them={"so": cu})
        if cu >= MAX_BAN:
            raise Loi(409, "day", f"Văn bản này đã có {MAX_BAN} bản. Bạn lưu thành văn bản mới.")
        ban = self._ban(uid, did, cu + 1, loai, gui, luc)
        # Vai cố định theo văn bản: đổi vai thì "bên kia" của bản trước thành "của bạn", và ô không được lưu sẽ đổi theo
        truoc = _giai_ma(d["phien_ban"][-1], uid, did, loai.ma) if d.get("phien_ban") else None
        if truoc is None:
            raise Loi(409, "khong_ro_vai", "Không đọc được bản đã lưu trước đó nên chưa thêm bản mới được. Bạn cần lưu thành văn bản mới.")
        if truoc.get("vai_tro") != gui["vai_tro"]:
            raise Loi(409, "doi_vai", "Bạn đã đổi vai của mình, nên cần lưu thành văn bản mới.")
        dat: dict[str, Any] = {"sua_luc": luc, "so_phien_ban": cu + 1}
        if d["dong_y"]["phien_ban"] != cau_dong_y()["phien_ban"]:      # câu đồng ý đã đổi từ lần trước thì phải hỏi lại
            dat["dong_y"] = _dong_y(gui.get("dong_y"), luc)
        r = self.docs.update_one({"_id": did, "user_id": uid, "so_phien_ban": cu}, {"$push": {"phien_ban": ban}, "$set": dat})
        if not r.matched_count:
            raise Loi(409, "ban_cu", "Văn bản này đã có bản mới hơn. Bạn mở lại rồi sửa.")
        print(f"[LuuVanBan] them_ban loai={loai.ma}", flush=True)
        return {"id": did, "so": cu + 1, "luc": _iso(luc)}

    # đọc
    def con(self, uid: str) -> bool:
        return self.docs.find_one({"user_id": uid}, {"_id": 1}) is not None

    def _tom(self, d: dict[str, Any]) -> dict[str, Any]:
        r = _giai_ma(d["phien_ban"][-1], d["user_id"], d["_id"], d["loai"]) if d.get("phien_ban") else None
        return {"id": d["_id"], "ma_the": d["ma_the"], "loai": d["loai"], "ten": ten_van_ban(d["loai"], d["tao_luc"], r and r["v"]),
                "tao_luc": _iso(d["tao_luc"]), "sua_luc": _iso(d["sua_luc"]), "so_phien_ban": d["so_phien_ban"], "mo_duoc": r is not None}

    def danh_sach(self, uid: str, truoc: str = "") -> dict[str, Any]:
        loc: dict[str, Any] = {"user_id": uid}
        if truoc:
            m = re.fullmatch(r"(\d{1,14})_([0-9a-f]{32})", truoc, re.A)
            if not m:
                raise Loi(422, "sai_dang", "Trang không hợp lệ.")
            t = datetime.fromtimestamp(int(m[1]) // 1000, timezone.utc) + timedelta(milliseconds=int(m[1]) % 1000)
            loc["$or"] = [{"tao_luc": {"$lt": t}}, {"tao_luc": t, "_id": {"$lt": m[2]}}]
        ds = list(self.docs.find(loc, {"phien_ban": {"$slice": -1}}).sort([("tao_luc", -1), ("_id", -1)]).limit(TRANG + 1))
        con, ds = len(ds) > TRANG, ds[:TRANG]
        cuoi = ds[-1] if con else None
        return {"van_ban": [self._tom(d) for d in ds],
                "tiep": f"{round(datetime.fromisoformat(_iso(cuoi['tao_luc'])).timestamp() * 1000)}_{cuoi['_id']}" if cuoi else None}

    def mo(self, uid: str, did: str) -> dict[str, Any]:
        d = self.docs.find_one({"_id": did, "user_id": uid})
        if d is None:
            raise Loi(404, *KHONG_CO)
        tom, ban, co = self._tom(d), [], d["loai"] in LOAI and LOAI[d["loai"]].co_dieu_khoan
        for b in d["phien_ban"]:
            r = _giai_ma(b, uid, did, d["loai"])
            x = {"so": b["so"], "luc": _iso(b["luc"]), "phien_ban_mau": b["phien_ban_mau"], "mo_duoc": r is not None}
            if r is not None:
                doi = not co or b["phien_ban_mau"] != LOAI[d["loai"]].phien_ban or r["mau"] != bam_mau(d["loai"])
                x |= {"vai_tro": r["vai_tro"], "v": r["v"], "mau_da_doi": doi, "o_khong_luu": khong_luu(LOAI[d["loai"]], r["vai_tro"]) if co else []}
            ban.append(x)
        if not any(b["mo_duoc"] for b in ban):
            raise Loi(503, *KHONG_MO)
        # Kèm mẫu hiện tại để dựng lại: tắt DRAFTING, bỏ loại khỏi DRAFTING_TYPES hay đưa người này khỏi DRAFTING_USERS thì văn bản đã lưu vẫn mở được
        from . import khai_bao

        return {**tom, "ban": ban, "mau": (khai_bao(d["loai"], uid) or {**LOAI[d["loai"]].xuat(), "ra_soat": None}) if co else None}

    # xoá: ghi dấu đã xoá trước, để lỗi giữa chừng cũng không khiến bản sao lưu làm văn bản sống lại
    def _danh_dau(self, ids: list[str]) -> None:
        for i in ids:
            self.deleted.update_one({"_id": i}, {"$setOnInsert": {"luc": _gio()}}, upsert=True)

    def xoa(self, uid: str, did: str) -> None:
        if self.docs.find_one({"_id": did, "user_id": uid}, {"_id": 1}) is None:
            raise Loi(404, *KHONG_CO)
        self._danh_dau([did])
        self.docs.delete_one({"_id": did, "user_id": uid})
        print("[LuuVanBan] xoa", flush=True)

    def xoa_het(self, uid: str) -> int:
        n = 0
        while ids := [d["_id"] for d in self.docs.find({"user_id": uid}, {"_id": 1}).limit(100)]:
            self._danh_dau(ids)
            n += self.docs.delete_many({"_id": {"$in": ids}, "user_id": uid}).deleted_count
        print(f"[LuuVanBan] xoa_het so={n}", flush=True)
        return n
