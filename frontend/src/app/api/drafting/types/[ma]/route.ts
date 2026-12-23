import { NextRequest, NextResponse } from "next/server";

import { BACKEND_URL as BACKEND, backendHeaders } from "@/lib/backend";

/** Khai báo trường và điều khoản của một loại văn bản (cờ DRAFTING). Chỉ đọc: không có giá trị nào của thẻ đi qua đây. */
export async function GET(req: NextRequest, { params }: { params: Promise<{ ma: string }> }) {
  const { ma } = await params;
  const res = await fetch(`${BACKEND}/drafting/types/${encodeURIComponent(ma)}`, { cache: "no-store", headers: backendHeaders(req) });
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}
