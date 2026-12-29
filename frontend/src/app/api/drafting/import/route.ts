import { NextRequest, NextResponse } from "next/server";
import { BACKEND_URL as BACKEND, backendHeaders } from "@/lib/backend";

const KHONG_CAT = { "Cache-Control": "private, no-store" };

/** Proxy multipart (file, hoặc draft_id + loai) → backend /drafting/import (cờ DRAFTING_IMPORT). Trả lời kèm bảng nhãn che, chỉ trình duyệt giữ; không ghi log ở đây. */
export async function POST(req: NextRequest) {
  const ct = req.headers.get("content-type");
  const loi = (status: number, detail: string) => NextResponse.json({ detail }, { status, headers: KHONG_CAT });
  try {
    const res = await fetch(`${BACKEND}/drafting/import`, {
      method: "POST", headers: backendHeaders(req, ct ? { "Content-Type": ct } : {}), body: await req.arrayBuffer(), cache: "no-store", signal: AbortSignal.timeout(150_000),
    });
    const d = (await res.json().catch(() => null)) as { detail?: unknown } | null;
    if (res.ok && d) return NextResponse.json(d, { headers: KHONG_CAT });
    return loi(res.ok ? 502 : res.status, res.status === 401 ? "Bạn cần đăng nhập để sửa file." : typeof d?.detail === "string" && res.status !== 404 ? d.detail : "Chưa đọc được file lúc này, bạn thử lại sau.");
  } catch {
    return loi(502, "Chưa đọc được file lúc này, bạn thử lại sau.");
  }
}
