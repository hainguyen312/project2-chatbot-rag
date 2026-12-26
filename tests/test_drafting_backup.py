"""Sao lưu riêng văn bản người dùng: scripts/backup_drafting.sh, restore_drafting.sh, và backup.sh không còn chép các bảng drafting_*.
Phần có Mongo thật chạy khi DRAFTING_MONGO_TEST=1 (CI bật): dựng một container Mongo tạm, mạng riêng, tự gỡ sau khi xong."""
from __future__ import annotations

import base64
import os
import platform
import re
import shutil
import subprocess
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
THAT = os.getenv("DRAFTING_MONGO_TEST") == "1"
IMAGE = "mongo:8.0.34"
# mongod 8.0.34 tự thoát trên nhân Linux của runner GitHub (7.0.0-*-azure): SERVER-121912, docker-library/mongo#765, actions/runner-images#15005.
# Biến này là cách tránh được nêu ở docker-library/mongo#758; chỉ dùng cho container thử. Bỏ được khi IMAGE lên 8.0.37 trở lên (SERVER-131779);
# đổi IMAGE thì đổi cùng lúc MONGO_IMAGE ở scripts/backup.sh và scripts/lib/backup_common.sh.
TRANH_LOI_NHAN = ("-e", "GLIBC_TUNABLES=glibc.pthread.rseq=1")

can_bash = pytest.mark.skipif(os.name == "nt" or any(shutil.which(t) is None for t in ("bash", "flock", "gzip", "sha256sum")), reason="cần Linux có bash, flock, gzip, sha256sum")
can_mongo = pytest.mark.skipif(not THAT, reason="đặt DRAFTING_MONGO_TEST=1 để chạy với Mongo thật")

DOCKER_GIA = r'''#!/usr/bin/env python3
import gzip, os, sys
a = sys.argv[1:]
open(os.environ["STUB_LOG"], "a").write(" ".join(a) + "\n")
if a[:1] == ["run"]:
    assert not any("mongodb://" in x for x in a), "URI không được nằm trên dòng lệnh"
    if os.environ.get("STUB_FAIL"):
        sys.exit(1)
    if "mongodump" in a[-1]:
        vol = a[a.index("-v") + 1].split(":")[0]
        for f in ("docs", "deleted"):
            gzip.open(f"{vol}/{f}.archive.gz", "wb").write(b"x")
'''


def _ten(ngay: float) -> str:
    return (datetime.now() - timedelta(days=ngay)).strftime("%Y-%m-%d_%H%M%S")


@pytest.fixture
def gia(tmp_path):
    b = tmp_path / "bin"
    b.mkdir()
    (b / "docker").write_text(DOCKER_GIA)
    (b / "docker").chmod(0o755)
    (tmp_path / "env").write_text('MONGODB_URI="mongodb://u:p@h/x"\nMONGODB_DB=thu\n')
    kho = tmp_path / "kho"

    def chay(script="backup_drafting.sh", *ts, **bien):
        return subprocess.run(["bash", str(SCRIPTS / script), *ts], capture_output=True, text=True, timeout=60,
                              env={**os.environ, "PATH": f"{b}:{os.environ['PATH']}", "STUB_LOG": str(tmp_path / "log"), "ENV_FILE": str(tmp_path / "env"), "DRAFTING_BACKUP_DIR": str(kho), **bien})
    chay.kho, chay.tmp = kho, tmp_path
    return chay


def _co(kho):
    return sorted(p.name for p in kho.iterdir() if p.is_dir())


@can_bash
def test_no_copy_lives_past_14_days(gia):
    for n in (0.5, 5, 12.9, 13.1, 14, 20, 60):
        (gia.kho / _ten(n)).mkdir(parents=True)
    (gia.kho / ".tmp-2026-01-01_000000").mkdir()
    r = gia()
    assert r.returncode == 0, r.stdout + r.stderr
    con = _co(gia.kho)
    assert len(con) == 4                                      # 3 bản còn hạn và bản vừa tạo; lần chạy sau cách một ngày nên xoá từ ngày 13
    assert all(datetime.strptime(x, "%Y-%m-%d_%H%M%S") > datetime.now() - timedelta(days=13) for x in con)
    assert oct((gia.kho / con[-1] / "docs.archive.gz").stat().st_mode)[-3:] == "600"


@can_bash
@pytest.mark.parametrize("hong", ["mongo", "env"])
def test_old_copies_go_even_when_the_new_backup_fails(gia, hong):
    (gia.kho / _ten(30)).mkdir(parents=True)
    (gia.kho / _ten(2)).mkdir()
    if hong == "env":
        (gia.tmp / "env").write_text("X=1\n")
    r = gia(**({"STUB_FAIL": "1"} if hong == "mongo" else {}))
    assert r.returncode == 1 and "LỖI" in r.stdout and len(_co(gia.kho)) == 1


@can_bash
def test_restore_refuses_copies_past_14_days(gia):
    cu = gia.kho / _ten(15)
    cu.mkdir(parents=True)
    r = gia("restore_drafting.sh", "--ghi", str(cu))
    assert r.returncode == 1 and "quá 14 ngày" in r.stdout and not (gia.tmp / "log").exists()


@can_bash
def test_restore_without_flag_writes_nothing(gia):
    assert gia().returncode == 0
    truoc = (gia.tmp / "log").read_text()
    r = gia("restore_drafting.sh")
    assert r.returncode == 0 and "--ghi" in r.stdout and (gia.tmp / "log").read_text() == truoc


def test_timer_catches_up_after_the_machine_was_off():
    t = (SCRIPTS / "systemd/chatbot-backup-drafting.timer").read_text(encoding="utf-8")
    assert "Persistent=true" in t and re.search(r"^OnCalendar=\*-\*-\* \d\d:\d\d:00$", t, re.M)       # mỗi ngày một lần
    assert "bin/backup_drafting.sh" in (SCRIPTS / "systemd/chatbot-backup-drafting.service").read_text(encoding="utf-8")


def test_general_backup_excludes_the_tables():
    from services.drafting import luu
    s = (SCRIPTS / "backup.sh").read_text(encoding="utf-8")
    [lenh] = [x for x in s.splitlines() if "mongodump --uri" in x]
    [dau] = re.findall(r"--excludeCollectionsWithPrefix=(\w+)", lenh)
    assert "--db=" in lenh and luu.DOCS.startswith(dau) and luu.DELETED.startswith(dau) and "drafting_tam_docs".startswith(dau)
    assert "BACKUP_MIRROR_DIR" not in re.sub(r"(?m)^#.*$", "", (SCRIPTS / "backup_drafting.sh").read_text(encoding="utf-8"))


# ── Mongo thật ────────────────────────────────────────────────────────────────
def _d(*a, **k):
    return subprocess.run(["docker", *a], capture_output=True, text=True, timeout=180, check=True, **k).stdout.strip()


def _doi_mongo(ten: str, giay: float = 60) -> str:
    """URI của container khi đã trả lời. Container chết hoặc hết giờ thì báo ngay kèm log: chạy tiếp chỉ ra lỗi "Connection refused" khó hiểu."""
    from pymongo import MongoClient
    han, loi = time.monotonic() + giay, ""
    while True:
        tt = _d("inspect", "-f", "{{.State.Status}} exit={{.State.ExitCode}} oom={{.State.OOMKilled}}", ten)
        if not tt.startswith("running"):
            ly_do = f"container đã dừng ({tt})"
            break
        if time.monotonic() > han:
            ly_do = f"quá {giay:g} giây chưa kết nối được ({tt}; {loi})"
            break
        try:
            uri = "mongodb://" + _d("port", ten, "27017").splitlines()[0]
            with MongoClient(uri, serverSelectionTimeoutMS=1000) as c:
                c.admin.command("ping")
            return uri
        except Exception as e:
            loi = f"{type(e).__name__}: {str(e)[:200]}"
            time.sleep(0.5)
    log = subprocess.run(["docker", "logs", "--tail", "60", ten], capture_output=True, text=True, timeout=60)
    pytest.fail(f"Mongo thử ({IMAGE}) không chạy: {ly_do}. Nhân Linux {platform.release()}.\n--- log container ---\n{log.stdout}{log.stderr}", pytrace=False)


@pytest.fixture(scope="module")
def mongo():
    ten = f"thu-drafting-{uuid.uuid4().hex[:8]}"
    _d("network", "create", ten)
    try:
        # Không --rm: container chết thì còn log để đọc; `finally` gỡ nó
        _d("run", "-d", "--name", ten, "--network", ten, "--memory", "1g", *TRANH_LOI_NHAN, "-p", "127.0.0.1::27017", IMAGE)
        uri = _doi_mongo(ten)
        yield ten, uri
    finally:
        subprocess.run(["docker", "rm", "-f", "-v", ten], capture_output=True)
        subprocess.run(["docker", "network", "rm", ten], capture_output=True)


@pytest.fixture
def that(mongo, tmp_path, monkeypatch):
    from pymongo import MongoClient

    from services.drafting import flags, luu
    ten, uri = mongo
    db = f"thu_{uuid.uuid4().hex[:8]}"
    for k, v in {flags.DRAFTING: "1", flags.USERS: "*", flags.TYPES: "xac_nhan_no", flags.ALLOW_NHAP: "1", luu.STORAGE: "1", luu.USERS: "a,b", luu.KEYS: "k1:" + base64.b64encode(b"\7" * 32).decode(),
                 luu.CONTACT_NAME: "Người Phụ Trách", luu.CONTACT_EMAIL: "lien.he@example.com", "MONGODB_URI": uri, "MONGODB_DB": db}.items():
        monkeypatch.setenv(k, v)
    (tmp_path / "env").write_text(f"MONGODB_URI=mongodb://{ten}:27017\nMONGODB_DB={db}\n")

    class C:
        kho, dir, goc = luu.Kho.from_env(), tmp_path / "kho", MongoClient(uri)
        ten_db, mang = db, ten

        def chay(self, script, *ts, **bien):
            r = subprocess.run(["bash", str(SCRIPTS / script), *ts], capture_output=True, text=True, timeout=180,
                               env={**os.environ, "ENV_FILE": str(tmp_path / "env"), "DRAFTING_BACKUP_DIR": str(self.dir), "MONGO_NETWORK": ten, **bien})
            assert r.returncode == 0, r.stdout + r.stderr
            return r.stdout

        def tao(self, uid="a", tien="30.000.000"):
            return self.kho.tao(uid, {"loai": "xac_nhan_no", "phien_ban_mau": 1, "vai_tro": "ben_vay", "ma_the": str(uuid.uuid4()), "dong_y": luu.cau_dong_y()["phien_ban"], "v": {"so_tien": tien}})["id"]

        def ids(self, uid="a"):
            return {x["id"] for x in self.kho.danh_sach(uid)["van_ban"]}

    yield C()
    C.goc.drop_database(db)


@pytest.mark.parametrize("trang_thai, mong", [("exited exit=139 oom=false", "container đã dừng (exited exit=139"), ("running exit=0 oom=false", "quá 0.2 giây chưa kết nối được")])
def test_dead_or_silent_mongo_fails_at_once_with_its_log(monkeypatch, trang_thai, mong):
    monkeypatch.setitem(globals(), "_d", lambda *a, **k: trang_thai if a[0] == "inspect" else "127.0.0.1:1")
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, "LOG-CUA-CONTAINER", ""))
    dau = time.monotonic()
    with pytest.raises(pytest.fail.Exception) as e:
        _doi_mongo("x", 0.2)
    assert mong in str(e.value) and "LOG-CUA-CONTAINER" in str(e.value) and platform.release() in str(e.value)
    assert time.monotonic() - dau < 10


@can_mongo
def test_restore_never_brings_back_deleted_documents(that):
    giu, xoa, cua_b = that.tao(), that.tao(), that.tao("b")
    that.chay("backup_drafting.sh")
    that.kho.xoa("a", xoa)
    that.kho.xoa_het("b")
    moi = that.tao()
    that.kho.them_ban("a", giu, {"phien_ban_mau": 1, "vai_tro": "ben_vay", "so_hien_co": 1, "v": {"so_tien": "5.000.000"}})
    that.goc[that.ten_db].drafting_docs.delete_many({"_id": {"$in": [moi]}})      # mất do sự cố, không phải người dùng xoá; bản sao lưu không có nó
    ra = that.chay("restore_drafting.sh", "--ghi")
    assert "trong bản sao lưu: 3, khôi phục thêm: 0" in ra
    assert that.ids() == {giu} and that.ids("b") == set()
    assert [b["v"]["so_tien"] for b in that.kho.mo("a", giu)["ban"]] == ["30.000.000", "5.000.000"]        # bản mới hơn không bị ghi đè

    that.goc[that.ten_db].drafting_docs.drop()                                    # hỏng cả bảng: khôi phục phần còn lại, văn bản đã xoá vẫn mất
    assert "khôi phục thêm: 1" in that.chay("restore_drafting.sh", "--ghi")
    assert that.ids() == {giu} and that.ids("b") == set() and that.kho.mo("a", giu)["ban"][0]["v"] == {"so_tien": "30.000.000"}
    assert not [x for x in that.goc[that.ten_db].list_collection_names() if "tam" in x]
    assert xoa and cua_b


@can_mongo
def test_losing_the_whole_database_keeps_deletions_known_to_the_backup(that):
    giu, xoa = that.tao(), that.tao()
    that.chay("backup_drafting.sh")
    cu = next(that.dir.glob("20*"))
    that.kho.xoa("a", xoa)
    time.sleep(1.1)                                                               # tên thư mục tính tới giây
    that.chay("backup_drafting.sh")
    that.goc.drop_database(that.ten_db)
    that.chay("restore_drafting.sh", "--ghi")                                     # bản mới nhất: có cả danh sách đã xoá
    assert that.ids() == {giu}
    that.chay("restore_drafting.sh", "--ghi", str(cu))                            # nạp thêm bản cũ hơn cũng không sống lại
    assert that.ids() == {giu}


@can_mongo
def test_backup_before_anything_was_saved(that):
    assert "không tạo bản sao lưu" in that.chay("backup_drafting.sh") and not list(that.dir.glob("20*"))
    did = that.tao()                                                              # chưa ai xoá gì: chưa có bảng drafting_deleted
    that.chay("backup_drafting.sh")
    that.goc.drop_database(that.ten_db)
    that.chay("restore_drafting.sh", "--ghi")
    assert that.ids() == {did}


@can_mongo
def test_general_backup_really_has_no_saved_documents(that, tmp_path):
    that.tao()
    that.kho.xoa("a", that.tao())
    that.goc[that.ten_db].conversations.insert_one({"_id": 1})
    that.goc[that.ten_db].drafting_tam_docs.insert_one({"_id": 1})
    # MySQL không liên quan: chạy riêng phần MongoDB của backup.sh thật
    s = (SCRIPTS / "backup.sh").read_text(encoding="utf-8").replace('{ main "$@"; exit $?; }', 'backup_mongo "$1"')
    (tmp_path / "chung.sh").write_text(s, encoding="utf-8")
    ra = tmp_path / "ra"
    ra.mkdir()
    r = subprocess.run(["bash", str(tmp_path / "chung.sh"), str(ra)], capture_output=True, text=True, timeout=180, env={**os.environ, "ENV_FILE": str(tmp_path / "env"), "MONGO_NETWORK": that.mang})
    assert r.returncode == 0 and "MongoDB OK" in r.stdout, r.stdout + r.stderr
    _d("run", "--rm", "--network", that.mang, "-v", f"{ra}:/b:ro", IMAGE, "mongorestore", f"--host={that.mang}", "--archive=/b/mongo.archive.gz", "--gzip", "--quiet",
       f"--nsFrom={that.ten_db}.*", f"--nsTo={that.ten_db}_x.*")
    try:
        assert that.goc[f"{that.ten_db}_x"].list_collection_names() == ["conversations"]
    finally:
        that.goc.drop_database(f"{that.ten_db}_x")


@can_mongo
def test_storage_suite_on_real_mongo(mongo):
    """Chạy lại toàn bộ test_drafting_luu.py với Mongo thật thay cho bản giả."""
    import sys
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_drafting_luu.py"], cwd=ROOT, capture_output=True, text=True, timeout=400,
                       env={**os.environ, "DRAFTING_MONGO_URI": mongo[1]})
    assert r.returncode == 0, r.stdout[-3000:]
