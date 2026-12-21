import { NextRequest, NextResponse } from "next/server";
import { BACKEND_URL as BACKEND, backendHeaders } from "@/lib/backend";

/**
 * Proxy multipart (file / url / text) → backend /review/prepare (bước 4). Trả JSON: draft_id, gợi ý loại hợp đồng,
 * các bên, ngày ký và bảng ánh xạ nhãn che (chỉ trình duyệt giữ; không ghi log ở đây).
 */
export async function POST(req: NextRequest) {
  const ct = req.headers.get("content-type");
  const headers = backendHeaders(req, ct ? { "Content-Type": ct } : {});
  let upstream: Response;
  try {
    upstream = await fetch(`${BACKEND}/review/prepare`, {
      method: "POST", headers, body: await req.arrayBuffer(), signal: AbortSignal.timeout(120_000),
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
