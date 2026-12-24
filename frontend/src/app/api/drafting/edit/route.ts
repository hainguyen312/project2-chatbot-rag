import type { NextRequest } from "next/server";
import { chuyen } from "@/lib/drafting-proxy";

/** Câu sửa đã thay mọi giá trị bằng nhãn → ô nào nhận nhãn nào (cờ DRAFTING_SUA_LLM). */
export const POST = (req: NextRequest) => chuyen(req, "edit");
