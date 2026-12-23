import { NextRequest, NextResponse } from "next/server";
import { BACKEND_URL as BACKEND, backendHeaders } from "@/lib/backend";

/** Proxy gợi ý chữ (VietOCR chạy trên máy chủ, cờ DOC_REVIEW_HANDWRITING_OCR) cho vùng chưa xác nhận. Không cache. */
type Ctx = { params: Promise<{ id: string }> };
const DRAFT = /^[0-9a-f]{32}$/;

export async function GET(req: NextRequest, { params }: Ctx) {
  const { id } = await params;
  if (!DRAFT.test(id)) return NextResponse.json({ detail: "Not Found" }, { status: 404 });
  let res: Response;
  try {
    res = await fetch(`${BACKEND}/review/drafts/${id}/regions/suggestions`, {
      headers: backendHeaders(req), cache: "no-store", signal: AbortSignal.timeout(180_000),
    });
  } catch {
    return NextResponse.json({ goi_y: {} }, { status: 200 });     // không có gợi ý: người dùng gõ tay như khi tắt cờ
  }
  const body = await res.json().catch(() => ({ goi_y: {} }));
  return NextResponse.json(res.ok ? body : { goi_y: {} }, { headers: { "Cache-Control": "no-store" } });
}
