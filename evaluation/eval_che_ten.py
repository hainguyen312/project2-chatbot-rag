"""
Đo bộ che tên người (services/contract_review/pii.py) trên bộ câu giả `evaluation/che_ten/`. Không gọi mô hình, không mạng.

    python -m evaluation.eval_che_ten chinh            # phần để chỉnh luật
    python -m evaluation.eval_che_ten do               # phần để đo: chạy một lần sau khi chốt code
    python -m evaluation.eval_che_ten do --pii <file>  # chấm một bản pii.py khác (vd bản cũ lấy từ git)

Định dạng: mỗi dòng một câu; `{…}` là tên phải che; ⏎ xuống dòng, ⇥ tab; `NFD|` đầu dòng: đưa vào dạng dấu tách rời.
- lọt: một chỗ `{…}` còn chữ cái không nằm trong nhãn nào.
- che nhầm: một nhãn CA_NHAN/BEN phủ chữ cái nằm ngoài `{…}`.
"""
from __future__ import annotations

import argparse
import importlib.util
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Iterator

GOC = Path(__file__).resolve().parent / "che_ten"


def doc(phan: str, loai: str) -> Iterator[tuple[str, list[tuple[int, int]]]]:
    """→ (câu, [(đầu, cuối) của từng tên])."""
    for dong in (GOC / f"{phan}_{loai}.txt").read_text(encoding="utf-8").splitlines():
        if not dong.strip():
            continue
        nfd = dong.startswith("NFD|")
        dong = unicodedata.normalize("NFD" if nfd else "NFC", dong.removeprefix("NFD|")).replace("⏎", "\n").replace("⇥", "\t")
        chu, cho, dau = "", [], 0
        for m in re.finditer(r"[{}]", dong):
            chu += dong[dau:m.start()]
            dau = m.end()
            if m.group() == "{":
                cho.append((len(chu), len(chu)))
            else:
                cho[-1] = (cho[-1][0], len(chu))
        yield chu + dong[dau:], cho


def cham(pii: Any, chu: str, cho: list[tuple[int, int]]) -> tuple[list[str], list[str]]:
    """→ (tên lọt, đoạn che nhầm) của một câu."""
    m = pii.mask(chu)
    phu = {i for s in m.spans for i in range(s[0], s[1])}
    dung = {i for a, b in cho for i in range(a, b)}
    lot = [chu[a:b] for a, b in cho if any(chu[i].isalpha() and i not in phu for i in range(a, b))]
    nham = [chu[s[0]:s[1]] for s in m.spans if s[4].startswith(("[CA_NHAN", "[BEN")) and any(chu[i].isalpha() and i not in dung for i in range(s[0], s[1]))]
    return lot, nham


def chay(pii: Any, phan: str) -> dict[str, Any]:
    kq: dict[str, Any] = {"cau_co_ten": 0, "ten": 0, "lot": [], "nham_o_cau_co_ten": [], "cau_khong_ten": 0, "nham": []}
    for chu, cho in doc(phan, "co_ten"):
        lot, nham = cham(pii, chu, cho)
        kq["cau_co_ten"] += 1
        kq["ten"] += len(cho)
        kq["lot"] += [(chu, x) for x in lot]
        kq["nham_o_cau_co_ten"] += [(chu, x) for x in nham]
    for chu, cho in doc(phan, "khong_ten"):
        kq["cau_khong_ten"] += 1
        kq["nham"] += [(chu, x) for x in cham(pii, chu, cho)[1]]
    return kq


def _nap(duong: str) -> Any:
    spec = importlib.util.spec_from_file_location("pii_khac", duong)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["pii_khac"] = mod
    spec.loader.exec_module(mod)
    return mod


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("phan", choices=("chinh", "do"))
    ap.add_argument("--pii")
    a = ap.parse_args()
    if a.pii:
        pii = _nap(a.pii)
    else:
        from services.contract_review import pii
    kq = chay(pii, a.phan)
    print(f"{a.phan}: {kq['cau_co_ten']} câu có tên ({kq['ten']} chỗ), {kq['cau_khong_ten']} câu không có tên")
    print(f"lọt {len(kq['lot'])}/{kq['ten']}; che nhầm {len(kq['nham'])} ở câu không có tên, {len(kq['nham_o_cau_co_ten'])} ở câu có tên")
    for k, ten in (("lot", "LỌT"), ("nham", "NHẦM"), ("nham_o_cau_co_ten", "LỐ")):
        for chu, x in kq[k]:
            print(f"  {ten} {x!r} ← {unicodedata.normalize('NFC', chu)!r}")


if __name__ == "__main__":
    main()
