/**
 * Chuyển yêu cầu văn bản đã lưu tới backend (services/drafting/luu_api.py). Thân yêu cầu có giá trị người dùng điền:
 * không đọc nội dung, không ghi log, không cho trình duyệt hay proxy giữ bản trả về.
 */
import { NextResponse, type NextRequest } from "next/server";
import { BACKEND_URL, backendHeaders } from "@/lib/backend";

const KHONG_CAT = { "Cache-Control": "private, no-store" };
const MAX = 64 * 1024;                                        // bằng MAX_BODY ở luu.py
const loi = (status: number, ma: string, detail: string) => NextResponse.json({ detail, ma }, { status, headers: KHONG_CAT });

export async function chuyen(req: NextRequest, duong: string): Promise<NextResponse> {
  let body: string | undefined;
  if (req.method === "POST") {
    if (Number(req.headers.get("content-length") ?? 0) > MAX) return loi(413, "qua_lon", "Văn bản quá dài nên chưa lưu được.");
    body = await req.text();
  }
  try {
    const res = await fetch(`${BACKEND_URL}/drafting/${duong}`, {
      method: req.method, body, cache: "no-store", signal: AbortSignal.timeout(30_000),
      headers: backendHeaders(req, body === undefined ? {} : { "Content-Type": "application/json" }),
    });
    const data = await res.json().catch(() => null);
    return data === null ? loi(502, "tam_loi", "Chưa làm được lúc này, bạn thử lại sau.") : NextResponse.json(data, { status: res.status, headers: KHONG_CAT });
  } catch {
    return loi(503, "tam_loi", "Chưa làm được lúc này, bạn thử lại sau.");
  }
}
/** Mã văn bản do máy chủ đặt; dạng khác thì trả như văn bản không tồn tại, không ghép vào đường dẫn. */
export const chuyenVanBan = async (req: NextRequest, ctx: { params: Promise<{ id: string }> }, duoi = "") => {
  const { id } = await ctx.params;
  return /^[0-9a-f]{32}$/.test(id) ? chuyen(req, `docs/${id}${duoi}`) : loi(404, "khong_co", "Không tìm thấy văn bản này.");
};
