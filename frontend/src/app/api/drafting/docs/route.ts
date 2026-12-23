import type { NextRequest } from "next/server";
import { chuyen } from "@/lib/drafting-proxy";

export function GET(req: NextRequest) {
  const truoc = req.nextUrl.searchParams.get("truoc");
  return chuyen(req, `docs${truoc ? `?truoc=${encodeURIComponent(truoc)}` : ""}`);
}
export const POST = (req: NextRequest) => chuyen(req, "docs");
/** Xoá tất cả. */
export const DELETE = (req: NextRequest) => chuyen(req, "docs");
