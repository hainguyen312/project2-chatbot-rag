"""
Tên dùng lúc nạp rag_api.py phải được khai báo TRƯỚC dòng dùng.

Python tính ngay khi nạp: câu lệnh cấp module, decorator, giá trị mặc định và kiểu của tham số, thân class. Dùng tên
khai báo ở dưới thì báo NameError, backend tắt lúc khởi động. Kiểm bằng AST theo thứ tự chạy, không import rag_api
(import sẽ nối cơ sở dữ liệu); bước "Nạp thật rag_api" trong job docker của CI nạp thật với kết nối giả.
"""
from __future__ import annotations

import ast
import builtins
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "rag_api.py"
_SAN_CO = set(dir(builtins)) | {"__name__", "__file__", "__doc__", "__package__", "__spec__", "__loader__"}
_HAM = (ast.FunctionDef, ast.AsyncFunctionDef)


class _Duyet:
    """Đi theo thứ tự chạy, nhớ các tên đã khai báo. Nhánh if/try: coi như mọi nhánh đều đã chạy."""

    def __init__(self, bo_qua_kieu: bool):
        self.khung: list[set[str]] = [set(_SAN_CO)]
        self.bo_qua_kieu = bo_qua_kieu          # from __future__ import annotations: kiểu không được tính lúc nạp
        self.loi: list[tuple[int, str]] = []

    def di(self, *nut) -> None:
        for n in nut:
            if isinstance(n, list):
                self.di(*n)
            elif isinstance(n, ast.AST):
                getattr(self, f"di_{type(n).__name__}", self._con)(n)

    def _con(self, n) -> None:
        self.di(*(v for _, v in ast.iter_fields(n)))

    def _khai(self, ten: str) -> None:
        self.khung[-1].add(ten)

    def di_Name(self, n) -> None:
        if isinstance(n.ctx, ast.Store):
            self._khai(n.id)
        elif isinstance(n.ctx, ast.Load) and not any(n.id in k for k in self.khung):
            self.loi.append((n.lineno, n.id))

    def di_Import(self, n) -> None:
        for a in n.names:
            self._khai(a.asname or a.name.split(".")[0])

    di_ImportFrom = di_Import

    # Vế phải chạy trước vế trái
    def di_Assign(self, n) -> None:
        self.di(n.value, n.targets)

    def di_AugAssign(self, n) -> None:
        if isinstance(n.target, ast.Name):
            self.di(ast.copy_location(ast.Name(n.target.id, ast.Load()), n))
        self.di(n.value, n.target)

    def di_AnnAssign(self, n) -> None:
        self.di(n.value, None if self.bo_qua_kieu else n.annotation)
        if n.value is not None or not isinstance(n.target, ast.Name):
            self.di(n.target)

    def di_NamedExpr(self, n) -> None:
        self.di(n.value, n.target)

    def di_For(self, n) -> None:
        self.di(n.iter, n.target, n.body, n.orelse)

    def di_ExceptHandler(self, n) -> None:
        self.di(n.type)
        if n.name:
            self._khai(n.name)
        self.di(n.body)

    def _mac_dinh(self, a: ast.arguments) -> None:
        self.di(a.defaults, a.kw_defaults)

    def di_Lambda(self, n) -> None:
        self._mac_dinh(n.args)                  # thân lambda chạy sau

    def _ham(self, n) -> None:
        self.di(n.decorator_list)
        self._mac_dinh(n.args)
        if not self.bo_qua_kieu:
            a = n.args
            self.di(*(x.annotation for x in (*a.posonlyargs, *a.args, a.vararg, *a.kwonlyargs, a.kwarg) if x), n.returns)
        self._khai(n.name)                      # thân hàm chạy sau

    di_FunctionDef = di_AsyncFunctionDef = _ham

    def di_ClassDef(self, n) -> None:
        self.di(n.decorator_list, n.bases, n.keywords)
        self.khung.append({"__qualname__", "__module__"})
        self.di(n.body)
        self.khung.pop()
        self._khai(n.name)

    def _gom(self, n) -> None:
        self.khung.append(set())
        for g in n.generators:
            self.di(g.iter, g.target, g.ifs)
        self.di(*((n.key, n.value) if isinstance(n, ast.DictComp) else (n.elt,)))
        self.khung.pop()

    di_ListComp = di_SetComp = di_DictComp = di_GeneratorExp = _gom


def dung_truoc_khai_bao(ma: str) -> list[tuple[int, str]]:
    cay = ast.parse(ma)
    d = _Duyet(any(isinstance(n, ast.ImportFrom) and n.module == "__future__" and any(a.name == "annotations" for a in n.names)
                   for n in cay.body))
    d.di(cay.body)
    return d.loi


def test_rag_api_khong_dung_ten_truoc_khi_khai_bao():
    loi = dung_truoc_khai_bao(SRC.read_text(encoding="utf-8"))
    assert not loi, "Nạp rag_api.py sẽ báo NameError: " + "; ".join(f"dòng {d}: {t}" for d, t in loi)


@pytest.mark.parametrize("ma, ten", [
    ("def f(a=Form()): pass\nfrom fastapi import Form", "Form"),
    ("async def f(*, a=Form()): pass\nfrom fastapi import Form", "Form"),
    ("def f(a: Kieu): pass\nclass Kieu: pass", "Kieu"),
    ("def f() -> Kieu: pass\nclass Kieu: pass", "Kieu"),
    ("@bao\ndef f(): pass\ndef bao(g): return g", "bao"),
    ("x = y\ny = 1", "y"),
    ("x += 1", "x"),
    ("x: Kieu = 1\nKieu = int", "Kieu"),
    ("x: int\nprint(x)", "x"),
    ("if True:\n    chay()\ndef chay(): pass", "chay"),
    ("class A(Goc): pass\nclass Goc: pass", "Goc"),
    ("class A:\n    x: Kieu = None\nKieu = int", "Kieu"),
    ("class A:\n    def f(self, a=MAC): pass\nMAC = 1", "MAC"),
    ("f = lambda a=MAC: a\nMAC = 1", "MAC"),
    ("x = [i + y for i in range(3)]\ny = 1", "y"),
])
def test_bat_duoc_ten_dung_som(ma, ten):
    assert [t for _, t in dung_truoc_khai_bao(ma)] == [ten]
    with pytest.raises(NameError):              # đúng là Python cũng báo lỗi
        exec(compile(ma, "mau", "exec", dont_inherit=True), {"__name__": "mau"})


@pytest.mark.parametrize("ma", [
    "def f(): return y\ny = 1",
    "f = lambda: y\ny = 1",
    "class A:\n    def f(self): return y\ny = 1",
    "from __future__ import annotations\ndef f(a: Kieu) -> Kieu: pass\nx: Kieu = 1\nclass Kieu: pass",
    "def f(a: 'Kieu'): pass\nclass Kieu: pass",
    "class A:\n    x = 1\n    y = x\n    def f(self, a=x): pass",
    "try:\n    import json as j\nexcept ImportError as e:\n    print(e)\nj.dumps([k for k, v in {}.items() if v])",
    "for i in range(2): z = i\nprint(z)\nif (n := 2) > 1: print(n)",
    "with open(__file__) as f: pass\nf.closed",
])
def test_khong_bao_nham(ma):
    assert dung_truoc_khai_bao(ma) == []
