"""
scripts/backup.sh với `docker` giả: tạo bản backup đủ file + sha256, giữ KEEP bản, một phần lỗi thì giữ phần
còn lại ở thieu/, chờ MySQL khoẻ, chép sang BACKUP_MIRROR_DIR, khoá chống chạy chồng. scripts/backup_check.sh: quá hạn thì báo.
"""
from __future__ import annotations

import fcntl
import gzip
import os
import shutil
import subprocess
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "backup.sh"
CHECK = ROOT / "scripts" / "backup_check.sh"

pytestmark = pytest.mark.skipif(
    any(shutil.which(t) is None for t in ("bash", "flock", "gzip", "sha256sum", "zcat")),
    reason="cần bash, flock, gzip, sha256sum, zcat",
)

FAKE_DOCKER = r'''#!/usr/bin/env python3
import gzip, os, sys
a = sys.argv[1:]
log = os.environ["STUB_LOG"]
open(log, "a").write(" ".join(a) + "\n")
if a[:2] == ["ps", "-q"]:
    svc = [x.rsplit("=", 1)[1] for x in a if x.startswith("label=com.docker.compose.service=")][0]
    if not (svc == "mysql" and os.environ.get("STUB_NO_MYSQL")):
        print(f"cid-{svc}")
elif a[:1] == ["inspect"]:       # STUB_HEALTH: trạng thái từng lần hỏi, lần cuối lặp lại
    xs = os.environ.get("STUB_HEALTH", "healthy").split(",")
    print(xs[min(open(log).read().count("\ninspect ") + open(log).read().startswith("inspect "), len(xs)) - 1])
elif a[:1] == ["info"]:
    print(os.environ.get("STUB_OS", "Ubuntu 24.04.1 LTS"))
elif a[:1] == ["exec"]:
    cmd = a[-1]
    if "mysqldump" in cmd:
        sys.stdout.write("-- MySQL dump\nINSERT INTO pddieu VALUES (1);\n")
        if not os.environ.get("STUB_TRUNCATED"):
            sys.stdout.write("-- Dump completed on 2026-11-16\n")
    elif "COUNT(*)" in cmd:
        print("66706")
elif a[:2] == ["image", "inspect"]:
    pass
elif a[:1] == ["run"]:
    if os.environ.get("STUB_MONGO_FAIL"):
        sys.exit(1)
    vol = a[a.index("-v") + 1].split(":")[0]
    with gzip.open(os.path.join(vol, "mongo.archive.gz"), "wb") as f:
        f.write(b"mongo-archive")
    assert "MONGO_URI" in os.environ and os.environ["MONGO_URI"].startswith("mongodb")
    assert not any("mongodb" in x for x in a), "URI không được nằm trên dòng lệnh"
'''


@pytest.fixture
def env(tmp_path):
    stub = tmp_path / "bin"
    stub.mkdir()
    (stub / "docker").write_text(FAKE_DOCKER)
    (stub / "docker").chmod(0o755)
    envfile = tmp_path / "env"
    envfile.write_text('X=1\nMONGODB_URI="mongodb+srv://u:p@h/x"\nMONGODB_DB=chatbot_rag\n')
    e = {**os.environ, "PATH": f"{stub}:{os.environ['PATH']}", "STUB_LOG": str(tmp_path / "docker.log"),
         "BACKUP_DIR": str(tmp_path / "backups"), "ENV_FILE": str(envfile), "KEEP": "3", "WAIT_MYSQL": "0", "WAIT_INTERVAL": "0"}
    for k in ("BACKUP_MIRROR_DIR", "SKIP_MONGO", "MIN_GIO", "KEEP_THIEU"):
        e.pop(k, None)

    class Ctx:
        tmp = tmp_path
        backups = tmp_path / "backups"

        def run(self, **extra):
            return subprocess.run(["bash", str(SCRIPT)], env={**e, **extra}, capture_output=True, text=True,
                                  timeout=60)

        def snapshots(self, root=None):
            root = root or self.backups
            return sorted(p.name for p in root.iterdir() if p.is_dir() and p.name != "thieu") if root.exists() else []

        def thieu(self):
            return self.snapshots(self.backups / "thieu")

        def ban(self, gio, *, thieu=False, bo=()):
            """Một bản sao lưu có sẵn, cũ `gio` giờ."""
            d = (self.backups / "thieu" if thieu else self.backups) / (datetime.now() - timedelta(hours=gio)).strftime("%Y-%m-%d_%H%M%S")
            d.mkdir(parents=True)
            for f in {"mysql-law.sql.gz", "mongo.archive.gz", "sha256sums"} - set(bo):
                (d / f).write_text("x")
            return d

        def check(self, **extra):
            return subprocess.run(["bash", str(CHECK)], env={**e, **extra}, capture_output=True, text=True, timeout=30)

    return Ctx()


def test_success_creates_complete_backup(env):
    r = env.run()
    assert r.returncode == 0, r.stdout + r.stderr
    [snap] = env.snapshots()
    d = env.backups / snap
    assert sorted(p.name for p in d.iterdir()) == ["manifest.txt", "mongo.archive.gz", "mysql-law.sql.gz", "sha256sums"]
    assert subprocess.run(["sha256sum", "-c", "sha256sums"], cwd=d, capture_output=True).returncode == 0
    assert gzip.open(d / "mysql-law.sql.gz").read().decode().rstrip().endswith("-- Dump completed on 2026-11-16")
    manifest = (d / "manifest.txt").read_text()
    assert "pddieu=66706" in manifest and "db=chatbot_rag" in manifest
    assert oct(d.stat().st_mode)[-3:] == "700" and oct((d / "mysql-law.sql.gz").stat().st_mode)[-3:] == "600"


def test_mysqldump_flags(env):
    env.run()
    log = (env.tmp / "docker.log").read_text()
    dump_call = log[log.index("exec mysqldump"):].split("\n")[0]
    for flag in ("--single-transaction", "--set-gtid-purged=OFF", "--databases law", "--routines"):
        assert flag in dump_call


def test_keeps_only_last_n(env):
    names = []
    for i in range(5):
        old = env.backups / f"2026-01-0{i + 1}_000000"
        old.mkdir(parents=True)
        names.append(old.name)
    assert env.run().returncode == 0
    snaps = env.snapshots()
    assert len(snaps) == 3
    assert names[0] not in snaps and names[1] not in snaps and names[2] not in snaps
    assert names[4] in snaps


@pytest.mark.parametrize("fail,con,mat", [
    ({"STUB_NO_MYSQL": "1"}, "mongo.archive.gz", "mysql"),
    ({"STUB_TRUNCATED": "1"}, "mongo.archive.gz", "mysql"),
    ({"STUB_HEALTH": "starting"}, "mongo.archive.gz", "mysql"),
    ({"STUB_MONGO_FAIL": "1"}, "mysql-law.sql.gz", "mongo"),
])
def test_one_part_failed_keeps_the_other_as_partial(env, fail, con, mat):
    r = env.run(**fail)
    assert r.returncode == 1 and env.snapshots() == []
    [t] = env.thieu()
    d = env.backups / "thieu" / t
    assert sorted(p.name for p in d.iterdir()) == sorted(["THIEU.txt", "manifest.txt", "sha256sums", con])      # phần hỏng không để lại file
    assert mat in (d / "THIEU.txt").read_text(encoding="utf-8")
    assert subprocess.run(["sha256sum", "-c", "sha256sums"], cwd=d, capture_output=True).returncode == 0
    assert "THIẾU" in r.stdout and "Backup OK" not in r.stdout


def test_both_parts_failed_leaves_nothing(env):
    r = env.run(STUB_NO_MYSQL="1", STUB_MONGO_FAIL="1")
    assert r.returncode == 1 and "THẤT BẠI" in r.stdout
    assert env.snapshots() == [] and env.thieu() == [] and not list(env.backups.glob(".tmp-*"))


def test_partials_never_push_out_a_full_backup(env):
    """Hỏng nhiều đêm liền: đủ KEEP bản đầy đủ vẫn còn nguyên, bản thiếu tự giữ số lượng riêng và không chép sang ổ thứ hai."""
    day_du = sorted(env.ban(24 * k).name for k in (3, 4, 5))
    for k in range(6, 11):
        env.ban(24 * k, thieu=True)
    mirror = env.tmp / "mirror"
    assert env.run(STUB_NO_MYSQL="1", BACKUP_MIRROR_DIR=str(mirror)).returncode == 1
    assert env.snapshots() == day_du
    assert len(env.thieu()) == 3 and not mirror.exists()
    assert env.run().returncode == 0
    assert len(env.snapshots()) == 3 and env.snapshots()[:2] == day_du[1:]


def test_waits_until_mysql_is_healthy(env):
    r = env.run(STUB_HEALTH="starting,starting,healthy", WAIT_MYSQL="30")
    assert r.returncode == 0, r.stdout + r.stderr
    assert len(env.snapshots()) == 1 and "Chờ MySQL (starting)" in r.stdout


def test_wait_is_bounded(env):
    t = time.monotonic()
    r = env.run(STUB_HEALTH="starting", WAIT_MYSQL="2", WAIT_INTERVAL="1")
    assert r.returncode == 1 and "chưa sẵn sàng sau 2s (starting)" in r.stdout and time.monotonic() - t < 20


def test_docker_desktop_is_named_as_the_cause(env):
    r = env.run(STUB_NO_MYSQL="1", STUB_OS="Docker Desktop")
    assert r.returncode == 1 and "Docker Desktop" in r.stdout
    assert "Docker Desktop" not in env.run(STUB_NO_MYSQL="1").stdout


def test_recent_full_backup_is_not_repeated(env):
    """Cron cũ và timer cùng giờ: lần sau không tạo bản trùng ngày. Bản thiếu mới tạo không được tính."""
    env.ban(20)
    env.ban(1, thieu=True)
    assert env.run(MIN_GIO="6").returncode == 0 and len(env.snapshots()) == 2
    r = env.run(MIN_GIO="6")
    assert r.returncode == 0 and "bỏ qua" in r.stdout and len(env.snapshots()) == 2


def test_leftover_from_power_loss_is_cleaned(env):
    (env.backups / ".tmp-2026-12-01_031500").mkdir(parents=True)
    assert env.run().returncode == 0 and not list(env.backups.glob(".tmp-*"))


def test_missing_mongo_uri_fails(env):
    (env.tmp / "env").write_text("X=1\n")
    assert env.run().returncode == 1 and env.snapshots() == []
    assert len(env.thieu()) == 1


def test_missing_db_name_fails(env):
    """Không biết tên cơ sở dữ liệu thì không loại được bảng văn bản người dùng: dừng, không chép tất cả."""
    (env.tmp / "env").write_text("MONGODB_URI=mongodb://u:p@h/x\n")
    r = env.run()
    assert r.returncode == 1 and "MONGODB_DB" in r.stdout and env.snapshots() == []


def test_skip_mongo_is_a_partial_backup(env):
    assert env.run(SKIP_MONGO="1").returncode == 0
    assert env.snapshots() == [] and len(env.thieu()) == 1


def test_mirror_copy_and_prune(env):
    mirror = env.tmp / "mirror"
    (mirror / "2025-12-31_000000").mkdir(parents=True)
    for i in range(3):
        (mirror / f"2026-01-0{i + 1}_000000").mkdir()
    r = env.run(BACKUP_MIRROR_DIR=str(mirror))
    assert r.returncode == 0, r.stdout + r.stderr
    [snap] = env.snapshots()
    assert snap in env.snapshots(mirror) and len(env.snapshots(mirror)) == 3
    assert "2025-12-31_000000" not in env.snapshots(mirror)


def test_lock_skips(env):
    env.backups.mkdir()
    with open(env.backups / ".lock", "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        r = env.run()
    assert r.returncode == 0 and env.snapshots() == []
    assert "Đang có backup khác" in r.stdout


def test_mirror_failure_is_reported_then_retried(env):
    """Ổ thứ hai chưa gắn: không tạo thư mục trong ổ WSL, có báo; gắn lại thì lần sau chép bù mà không sao lưu lại."""
    r = env.run(BACKUP_MIRROR_DIR="/mnt/q/khong-co-o-nay")
    assert r.returncode == 1 and "BACKUP_MIRROR_DIR" in r.stdout and not Path("/mnt/q/khong-co-o-nay").exists()
    assert len(env.snapshots()) == 1                                  # bản chính vẫn tốt
    k = env.check()
    assert k.returncode == 1 and "ổ thứ hai" in k.stdout
    mirror = env.tmp / "mirror"
    assert env.run(BACKUP_MIRROR_DIR=str(mirror), MIN_GIO="6").returncode == 0
    assert env.snapshots(mirror) == env.snapshots() and env.check().returncode == 0


def test_check_passes_with_a_recent_full_backup(env):
    d = env.ban(47)
    r = env.check()
    assert r.returncode == 0 and d.name in r.stdout


def test_check_warns_after_48_hours(env):
    env.ban(49)
    r = env.check()
    assert r.returncode == 1 and "49 giờ" in r.stdout


def test_check_does_not_count_partials(env):
    env.ban(1, thieu=True)
    env.ban(2, bo=["mysql-law.sql.gz"])
    (env.ban(3) / "THIEU.txt").write_text("x")
    r = env.check()
    assert r.returncode == 1 and "Không có bản sao lưu đầy đủ" in r.stdout
    cu = env.ban(60)
    assert cu.name in env.check().stdout


def test_check_without_backup_dir(env):
    assert env.check().returncode == 1


def test_timer_catches_up_and_does_not_double_run():
    d = ROOT / "scripts" / "systemd"
    timer, service = ((d / f"chatbot-backup.{x}").read_text(encoding="utf-8") for x in ("timer", "service"))
    assert "Persistent=true" in timer and "WantedBy=timers.target" in timer
    assert "MIN_GIO=" in service and "After=network-online.target docker.service" in service
    gioi_han = int(service.split("TimeoutStartSec=")[1].split()[0])
    assert gioi_han > 600 + 300                                       # dài hơn WAIT_MYSQL mặc định cộng thời gian sao lưu
