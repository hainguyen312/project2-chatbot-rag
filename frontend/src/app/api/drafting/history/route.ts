import { NextRequest, NextResponse } from "next/server";
import { listDraftFiles } from "@/lib/chats";
import { dongLichSu } from "@/lib/draft-lich-su";
import { requireUser } from "@/lib/server-auth";

const KHONG_CAT = { "Cache-Control": "private, no-store" };

/** Loại văn bản đã tạo và thời điểm, của chính người có token. Không trả nội dung tin nhắn hay tên đoạn chat; lỗi không kèm chi tiết. */
export async function GET(req: NextRequest) {
  const auth = await requireUser(req);
  if (auth instanceof NextResponse) { auth.headers.set("Cache-Control", KHONG_CAT["Cache-Control"]); return auth; }
  try {
    return NextResponse.json({ lich_su: dongLichSu(await listDraftFiles(auth.uid)) }, { headers: KHONG_CAT });
  } catch {
    return NextResponse.json({ error: "Chưa đọc được lịch sử soạn thảo" }, { status: 500, headers: KHONG_CAT });
  }
}
