import { NextRequest, NextResponse } from "next/server";
import { BACKEND_URL as BACKEND, backendHeaders } from "@/lib/backend";

/**
 * Proxy JSON → backend POST /review/drafts/{id}/regions (bước 4b): trạng thái từng vùng viết tay → bản nháp mới
 * (draft_id, anh_xa mới). Chữ người dùng gõ chỉ đi tới backend; không ghi log ở đây.
 */
type Ctx = { params: Promise<{ id: string }> };
const DRAFT = /^[0-9a-f]{32}$/;

export async function POST(req: NextRequest, { params }: Ctx) {
  const { id } = await params;
  if (!DRAFT.test(id)) return NextResponse.json({ detail: "Not Found" }, { status: 404 });
  let upstream: Response;
  try {
    upstream = await fetch(`${BACKEND}/review/drafts/${id}/regions`, {
      method: "POST", headers: backendHeaders(req, { "Content-Type": "application/json" }),
      body: await req.text(), signal: AbortSignal.timeout(120_000),
    });
  } catch {
    return NextResponse.json({ detail: "Không kết nối được máy chủ phân tích" }, { status: 502 });
  }
  const body = await upstream.json().catch(() => ({}));
  if (!upstream.ok) {
    const detail = (body as { detail?: unknown }).detail;
    const msg = upstream.status === 401 ? "Cần đăng nhập để rà soát văn bản"
      : typeof detail === "string" ? detail : `Máy chủ trả lỗi ${upstream.status}`;
    return NextResponse.json({ detail: msg }, { status: upstream.status });
  }
  return NextResponse.json(body, { headers: { "Cache-Control": "no-store" } });
}
