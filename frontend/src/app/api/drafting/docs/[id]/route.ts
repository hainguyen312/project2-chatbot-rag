import type { NextRequest } from "next/server";
import { chuyenVanBan } from "@/lib/drafting-proxy";

type Ctx = { params: Promise<{ id: string }> };
export const GET = (req: NextRequest, ctx: Ctx) => chuyenVanBan(req, ctx);
export const DELETE = (req: NextRequest, ctx: Ctx) => chuyenVanBan(req, ctx);
