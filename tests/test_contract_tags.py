"""Thẻ bọc hợp đồng từ HMAC (services/contract_review/tags.py, 03-thiet-ke.md mục 8)."""
import hashlib
import hmac
import re

from services.contract_review import tags


def _on(monkeypatch, key=None):
    monkeypatch.setenv("DOC_REVIEW_RANDOM_TAG", "1")
    if key is None:
        monkeypatch.delenv("DOC_REVIEW_TAG_KEY", raising=False)
    else:
        monkeypatch.setenv("DOC_REVIEW_TAG_KEY", key)


def test_flag_off_keeps_old_tag(monkeypatch):
    monkeypatch.delenv("DOC_REVIEW_RANDOM_TAG", raising=False)
    monkeypatch.setenv("DOC_REVIEW_TAG_KEY", "k")
    assert tags.doc_tag("Điều 1. abc") == "van_ban"


def test_hmac_tag_deterministic_and_keyed(monkeypatch):
    _on(monkeypatch, "khoa-1")
    a, b = tags.doc_tag("Điều 1. Hợp đồng A"), tags.doc_tag("Điều 1. Hợp đồng A")
    assert a == b and re.fullmatch(r"hop_dong_[0-9a-f]{32}", a)
    expect = hmac.new(b"khoa-1", hashlib.sha256("Điều 1. Hợp đồng A".encode()).digest(), hashlib.sha256).hexdigest()[:32]
    assert a == "hop_dong_" + expect
    assert tags.doc_tag("Điều 1. Hợp đồng B") != a           # văn bản khác → thẻ khác
    _on(monkeypatch, "khoa-2")
    assert tags.doc_tag("Điều 1. Hợp đồng A") != a           # khoá khác → thẻ khác


def test_missing_key_falls_back_to_uuid_and_warns_once(monkeypatch, capsys):
    _on(monkeypatch)
    monkeypatch.setattr(tags, "_warned", False)
    a, b = tags.doc_tag("x"), tags.doc_tag("x")
    assert a != b and re.fullmatch(r"hop_dong_[0-9a-f]{32}", a)
    out = capsys.readouterr().out
    assert out.count("thiếu DOC_REVIEW_TAG_KEY") == 1


def test_key_never_printed(monkeypatch, capsys):
    _on(monkeypatch, "bi-mat-khong-in")
    tags.doc_tag("x")
    assert "bi-mat-khong-in" not in capsys.readouterr().out
