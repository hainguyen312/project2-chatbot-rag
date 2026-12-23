import type { NextRequest } from "next/server";
import { chuyen } from "@/lib/drafting-proxy";

/** Có được lưu không, còn văn bản đã lưu không, và câu hỏi đồng ý. */
export const GET = (req: NextRequest) => chuyen(req, "storage");
