import { NextRequest, NextResponse } from "next/server";
import { BACKEND_URL as BACKEND, backendHeaders } from "@/lib/backend";

type Ctx = { params: Promise<{ id: string; o: string }> };

/** Proxy phần ảnh trang scan quanh một ô (JPEG); chỉ chủ bản nháp (backend kiểm token). Không cache. */
export async function GET(req: NextRequest, { params }: Ctx) {
  const { id, o } = await params;
  if (!/^[0-9a-f]{32}$/.test(id) || !/^[a-z0-9_]{1,60}$/.test(o)) return NextResponse.json({ detail: "Not Found" }, { status: 404 });
  let res: Response;
  try {
    res = await fetch(`${BACKEND}/drafting/import/${id}/${o}.jpg`, { headers: backendHeaders(req), cache: "no-store" });
  } catch {
    return NextResponse.json({ detail: "Không kết nối được máy chủ" }, { status: 502 });
  }
  if (!res.ok) return NextResponse.json({ detail: "Không có ảnh" }, { status: res.status });
  return new Response(res.body, { status: 200, headers: { "Content-Type": "image/jpeg", "Cache-Control": "private, no-store" } });
}
