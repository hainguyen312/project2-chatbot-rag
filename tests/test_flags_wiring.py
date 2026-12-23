"""Cờ rà soát v2 phải nối được tới production: mỗi cờ trong services/contract_review/flags.py có trong service backend
của docker-compose.prod.yml (mặc định 0), mỗi biến NEXT_PUBLIC_* frontend đọc có build arg trong compose và Dockerfile."""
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


def test_every_backend_flag_is_wired_and_off_by_default():
    env = COMPOSE["services"]["backend"]["environment"]
    names = _flag_names()
    assert len(names) >= 17
    for n in names:
        assert env.get(n) == f"${{{n}:-0}}", n


def test_every_next_public_var_is_a_build_arg():
    args = COMPOSE["services"]["frontend"]["build"]["args"]
    used = _next_public_used()
    assert {"NEXT_PUBLIC_REVIEW_V2", "NEXT_PUBLIC_REVIEW_IMAGES"} <= used
    for n in used:
        assert n in args, n
        assert re.search(rf"^ARG {n}=", DOCKERFILE, re.M), n
        assert re.search(rf"^\s+{n}=\${{{n}}}", DOCKERFILE, re.M), n


def test_review_frontend_flags_default_off():
    args = COMPOSE["services"]["frontend"]["build"]["args"]
    for n in ("NEXT_PUBLIC_REVIEW_V2", "NEXT_PUBLIC_REVIEW_IMAGES", "NEXT_PUBLIC_REVIEW_IN_CHAT", "NEXT_PUBLIC_REVIEW_CHAT_INTAKE"):
        assert args[n] == f"${{{n}:-0}}", n
