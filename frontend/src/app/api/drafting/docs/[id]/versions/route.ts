import type { NextRequest } from "next/server";
import { chuyenVanBan } from "@/lib/drafting-proxy";

export const POST = (req: NextRequest, ctx: { params: Promise<{ id: string }> }) => chuyenVanBan(req, ctx, "/versions");
