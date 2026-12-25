"""Bảng đợt 1 của đồ án phải lấy từ lượt chạy có thật (scripts/make_thesis_tables.py)."""
import pytest

from scripts import make_thesis_tables as mt


def test_first_round_table_matches_the_per_question_run(tmp_path, monkeypatch):
    monkeypatch.setattr(mt, "OUT", str(tmp_path))
    mt.tab_dot1()
    s = (tmp_path / "tab_dot1.tex").read_text(encoding="utf-8")
    assert "Vector nội dung & 0{,}180 & 0{,}80 & 0{,}414 & 0{,}540" in s and "results/rerank.json" in s
    assert "0{,}84" not in s and "0{,}82" not in s


def test_impossible_average_is_refused():
    assert mt.boi_so(0.8, 5, "Hit@10") == 0.8
    with pytest.raises(SystemExit):
        mt.boi_so(0.8407, 5, "Hit@10")
