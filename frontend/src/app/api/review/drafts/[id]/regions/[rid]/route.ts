import { NextRequest, NextResponse } from "next/server";
import { BACKEND_URL as BACKEND, backendHeaders } from "@/lib/backend";

/** Proxy ảnh cắt một vùng viết tay (JPEG) của bản nháp; chỉ chủ bản nháp (backend kiểm token). Không cache. */
type Ctx = { params: Promise<{ id: string; rid: string }> };
const DRAFT = /^[0-9a-f]{32}$/;

export async function GET(req: NextRequest, { params }: Ctx) {
  const { id, rid } = await params;
  if (!DRAFT.test(id) || !/^\d{1,6}$/.test(rid)) return NextResponse.json({ detail: "Not Found" }, { status: 404 });
  let res: Response;
  try {
    res = await fetch(`${BACKEND}/review/drafts/${id}/regions/${rid}.jpg`, { headers: backendHeaders(req), cache: "no-store" });
  } catch {
    return NextResponse.json({ detail: "Không kết nối được máy chủ" }, { status: 502 });
  }
  if (!res.ok) return NextResponse.json({ detail: "Không có ảnh" }, { status: res.status });
  return new Response(res.body, { status: 200, headers: { "Content-Type": "image/jpeg", "Cache-Control": "private, no-store" } });
}
