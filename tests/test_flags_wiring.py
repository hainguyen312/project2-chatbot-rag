"""Cờ rà soát v2 phải nối được tới production: mỗi cờ trong services/contract_review/flags.py có trong service backend
của docker-compose.prod.yml (mặc định theo flags.MAC_DINH_PRODUCTION), mỗi biến NEXT_PUBLIC_* frontend đọc có build arg trong compose và Dockerfile."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from services.contract_review import flags

ROOT = Path(__file__).resolve().parent.parent
COMPOSE = yaml.safe_load((ROOT / "docker-compose.prod.yml").read_text(encoding="utf-8"))
DOCKERFILE = (ROOT / "frontend" / "Dockerfile").read_text(encoding="utf-8")


def _flag_names() -> list[str]:
    return sorted(v for k, v in vars(flags).items() if k.isupper() and isinstance(v, str) and v.startswith("DOC_REVIEW_"))


def _next_public_used() -> set[str]:
    out: set[str] = set()
    for p in (ROOT / "frontend" / "src").rglob("*"):
        if p.suffix in (".ts", ".tsx"):
            out |= set(re.findall(r"process\.env\.(NEXT_PUBLIC_[A-Z0-9_]+)", p.read_text(encoding="utf-8")))
    return out


def test_every_backend_flag_is_wired_with_production_default():
    env = COMPOSE["services"]["backend"]["environment"]
    names = _flag_names()
    assert len(names) >= 17 and set(names) == set(flags.MAC_DINH_PRODUCTION)
    for n in names:
        assert env.get(n) == f"${{{n}:-{int(flags.MAC_DINH_PRODUCTION[n])}}}", n


def test_production_defaults_step_12a():
    """Bật mặc định ở production trừ 3 cờ có lý do ghi trong flags.py; code vẫn mặc định tắt khi biến không đặt."""
    off = {n for n, v in flags.MAC_DINH_PRODUCTION.items() if not v}
    assert off == {flags.RANDOM_TAG, flags.HANDWRITING_OCR, flags.IMAGES}
    assert not any(flags.on(n) for n in flags.MAC_DINH_PRODUCTION)      # conftest bỏ đặt mọi cờ


def test_every_next_public_var_is_a_build_arg():
    args = COMPOSE["services"]["frontend"]["build"]["args"]
    used = _next_public_used()
    assert {"NEXT_PUBLIC_REVIEW_V2", "NEXT_PUBLIC_REVIEW_IMAGES"} <= used
    for n in used:
        assert n in args, n
        assert re.search(rf"^ARG {n}=", DOCKERFILE, re.M), n
        assert re.search(rf"^\s+{n}=\${{{n}}}", DOCKERFILE, re.M), n


def test_review_frontend_production_defaults():
    args = COMPOSE["services"]["frontend"]["build"]["args"]
    for n, v in (("NEXT_PUBLIC_REVIEW_V2", 1), ("NEXT_PUBLIC_REVIEW_IN_CHAT", 1), ("NEXT_PUBLIC_REVIEW_CHAT_INTAKE", 1),
                 ("NEXT_PUBLIC_REVIEW_IMAGES", 0)):
        assert args[n] == f"${{{n}:-{v}}}", n


def test_drafting_flags_wired_and_off_by_default():
    env = COMPOSE["services"]["backend"]["environment"]
    assert env["DRAFTING"] == "${DRAFTING:-0}" and env["DRAFTING_TYPES"] == "${DRAFTING_TYPES:-}"
    assert env["DRAFTING_USERS"] == "${DRAFTING_USERS:-}"            # trống: không ai
    assert env["DRAFTING_IMPORT"] == "${DRAFTING_IMPORT:-0}"         # đọc file không do VNLaw tạo
    assert COMPOSE["services"]["frontend"]["build"]["args"]["NEXT_PUBLIC_DRAFTING"] == "${NEXT_PUBLIC_DRAFTING:-0}"
    # mẫu chưa đối chiếu không có đường nào lên production
    for f in ("docker-compose.prod.yml", ".env.prod.example"):
        assert "ALLOW_NHAP" not in (ROOT / f).read_text(encoding="utf-8")


def test_first_time_guide_wired_and_off_by_default():
    assert "NEXT_PUBLIC_HUONG_DAN" in _next_public_used()
    assert COMPOSE["services"]["frontend"]["build"]["args"]["NEXT_PUBLIC_HUONG_DAN"] == "${NEXT_PUBLIC_HUONG_DAN:-0}"
