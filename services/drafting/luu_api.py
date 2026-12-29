"""API lưu văn bản: /drafting/storage, /drafting/docs… (services/drafting/luu.py). Không dùng mô hình pydantic cho thân yêu cầu: lỗi 422 mặc
định của FastAPI chép lại giá trị người dùng gửi."""
from __future__ import annotations

import json
from typing import Any, Callable, Optional

from fastapi import APIRouter, Depends, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from . import bat, flags, luu, su_kien

_KHONG_CAT = {"Cache-Control": "private, no-store"}


def _loi(e: luu.Loi) -> JSONResponse:
    return JSONResponse({"detail": e.chu, "ma": e.ma, **({"o": e.o} if e.o else {}), **e.them}, status_code=e.status, headers=_KHONG_CAT)


async def _than(req: Request) -> dict[str, Any]:
    b = b""
    async for x in req.stream():
        b += x
        if len(b) > luu.MAX_BODY:
            raise luu.Loi(413, "qua_lon", "Văn bản quá dài nên chưa lưu được.")
    try:
        d = json.loads(b)
    except (ValueError, RecursionError):
        d = None
    if not isinstance(d, dict):
        raise luu.Loi(422, "sai_dang", "Dữ liệu gửi lên không đúng dạng.")
    return d


def build_router(require_login: Callable[..., str], lay_kho: Callable[[], Optional[luu.Kho]]) -> APIRouter:
    r = APIRouter(prefix="/drafting")

    async def chay(viec: str, f: Callable[[luu.Kho], Any]) -> JSONResponse:
        """Mọi lỗi đều thành câu cố định; log chỉ có tên lỗi vì thông báo của Mongo có thể chép lại nội dung ghi."""
        try:
            kho = await run_in_threadpool(lay_kho)
            if kho is None:
                raise luu.Loi(503, *luu.TAM_LOI)
            return JSONResponse(await run_in_threadpool(f, kho), headers=_KHONG_CAT)
        except luu.Loi as e:
            return _loi(e)
        except Exception as e:
            print(f"[LuuVanBan] {viec} lỗi: {type(e).__name__}", flush=True)
        return _loi(luu.Loi(503, *luu.TAM_LOI))

    async def ghi(viec: str, req: Request, f: Callable[[luu.Kho, dict[str, Any]], Any]) -> JSONResponse:
        try:
            d = await _than(req)
        except luu.Loi as e:
            return _loi(e)
        return await chay(viec, lambda k: f(k, d))

    @r.get("/storage")
    async def trang_thai(uid: str = Depends(require_login)) -> JSONResponse:
        """`con_van_ban`: null khi không đọc được, để giao diện không ẩn nhầm mục "Văn bản của tôi". `soan` và `loai` chỉ có khi người này được soạn: người khác nhận đúng trả lời như khi tắt cờ."""
        con: Optional[bool] = None
        try:
            kho = await run_in_threadpool(lay_kho)
            con = await run_in_threadpool(kho.con, uid) if kho else None
        except Exception as e:
            print(f"[LuuVanBan] trang_thai lỗi: {type(e).__name__}", flush=True)
        duoc = con is not None and luu.ghi_duoc(uid)
        return JSONResponse({"ghi_duoc": duoc, "con_van_ban": con, "dong_y": luu.cau_dong_y() if duoc else None, **({"soan": True, "loai": su_kien.danh_sach(flags.loai_bat())} if bat(uid) else {}), **({"sua_llm": True} if bat(uid) and flags.sua_llm(uid) else {}), **({"nhap_tep": True} if bat(uid) and flags.nhap_tep(uid) else {})}, headers=_KHONG_CAT)

    @r.get("/docs")
    async def danh_sach(req: Request, uid: str = Depends(require_login)) -> JSONResponse:
        return await chay("danh_sach", lambda k: k.danh_sach(uid, req.query_params.get("truoc") or ""))

    @r.post("/docs")
    async def tao(req: Request, uid: str = Depends(require_login)) -> JSONResponse:
        return await ghi("tao", req, lambda k, d: k.tao(uid, d))

    @r.delete("/docs")
    async def xoa_het(uid: str = Depends(require_login)) -> JSONResponse:
        return await chay("xoa_het", lambda k: {"da_xoa": k.xoa_het(uid)})

    @r.get("/docs/{did}")
    async def mo(did: str, uid: str = Depends(require_login)) -> JSONResponse:
        return await chay("mo", lambda k: k.mo(uid, did))

    @r.post("/docs/{did}/versions")
    async def them_ban(did: str, req: Request, uid: str = Depends(require_login)) -> JSONResponse:
        return await ghi("them_ban", req, lambda k, d: k.them_ban(uid, did, d))

    @r.delete("/docs/{did}")
    async def xoa(did: str, uid: str = Depends(require_login)) -> JSONResponse:
        return await chay("xoa", lambda k: k.xoa(uid, did) or {"da_xoa": 1})

    return r
