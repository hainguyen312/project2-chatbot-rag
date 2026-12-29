/**
 * Hướng dẫn cho người lần đầu (cờ HUONG_DAN): câu chữ, luật chọn thẻ và chỗ nhớ "đã xem". Không có React ở đây.
 * Chỉ nhớ đã xem phần nào, theo trình duyệt. Không lưu câu hỏi hay thông tin của người dùng.
 */
import { citedPassages } from "@/components/chat/MessageRow";
import { CHI_GHI } from "@/lib/drafting";
import type { Chat, Message } from "@/store/chat-store";

/**
 * Ví dụ về lĩnh vực kho luật chưa có, dùng trong thẻ "Xong". Đây là chỗ duy nhất ghi danh sách này.
 * TRƯỚC KHI BẬT CỜ: đối chiếu với kho luật đang chạy ở production (docs/bao-cao/so-do-retrieval.md). Lĩnh vực nào đã nạp thì bỏ khỏi đây.
 */
export const LINH_VUC_THIEU = "đất đai, nhà ở, bảo hiểm xã hội";

/** Không đưa câu thuộc lĩnh vực kho luật đang thiếu, kể cả giao thông. */
export const CAU_MAU = ["Đang mang thai có bị sa thải không?", "Điều kiện để được kết hôn là gì?", "Vay tiền không trả có bị đi tù không?"];
export const BUOC_1 = { chon: "Chọn một câu để hỏi thử, hoặc gõ câu của bạn", coChu: "Bấm nút gửi để hỏi câu của bạn", nhac: "Đừng gõ số giấy tờ hay số tài khoản thật vào ô chat." };
export const XONG = {
  tieuDe: "Xong. Bạn đã biết hỏi và tự kiểm lại.",
  y: ["Đây là thông tin tham khảo, không thay luật sư.", `Dữ liệu còn thiếu vài lĩnh vực như ${LINH_VUC_THIEU}. Khi đó trợ lý có thể tìm thêm trên web.`],
};
export const RA_SOAT = {
  buoc: (v2: boolean) => ["Tải tệp Word hoặc PDF lên, hoặc dán nội dung.", ...(v2 ? ["Xem lại loại hợp đồng và chọn bạn là bên nào."] : []), "Đọc phần cần lưu ý, bấm vào căn cứ để tự kiểm."],
  nhac: "Kết quả để tham khảo, không thay luật sư. Không muốn giữ tệp thì bỏ dấu tích “Lưu file và kết quả vào lịch sử”.",
};
export const SOAN = {
  /** `sua`: đang sửa văn bản đã có, nút trên thẻ điền là "Cập nhật". */
  buoc: (sua: boolean) => ["Điền các ô có dấu *.", `Bấm “${sua ? "Cập nhật" : "Tạo văn bản"}” để xem trước. Sai thì bấm “Sửa thông tin”.`, "File Word tự tải về máy. In ra, hai bên đọc lại rồi ký."],
  nhac: `${CHI_GHI} Đóng tab khi chưa có file Word là mất.`,
};
export const TAO_XONG = { tieuDe: "Nhớ giữ file Word vừa tải về", chu: `${CHI_GHI} Muốn sửa tiếp thì bấm “Soạn văn bản” rồi “Mở file đã tải”. Hai bên nên đọc lại kỹ trước khi ký.` };
export const LUU_Y = "Chỉ để tham khảo, không thay luật sư.";

export type TheBuoc2 = { tieuDe: string; chu: string };
/** Thẻ bước 2 cho một câu trả lời. null: không hiện gì. */
export function theBuoc2(m: Message | undefined): TheBuoc2 | null {
  if (!m || m.role !== "assistant" || m.an_toan || m.kind) return null;
  const n = m.passages?.length ?? 0;
  if (!n) return { tieuDe: "Câu này chưa có điều luật kèm theo", chu: "Bạn hỏi tiếp hoặc kể rõ hơn nhé." };
  if (citedPassages(m.content, m.passages!).length) return { tieuDe: "Bấm nút đỏ ở trên để đọc điều luật", chu: "Trợ lý có thể nhầm. Bạn nên so câu trả lời với điều luật gốc." };
  return { tieuDe: `Bấm "Xem ${n} tài liệu đã tra" ở trên`, chu: "Trợ lý có thể nhầm. Bạn mở ra xem câu trả lời dựa vào đâu." };
}
/** Người đang gặp nguy hiểm: đoạn chat đó không có hướng dẫn nào, ở mọi bước. */
export const coAnToan = (c: Chat | null) => !!c?.messages.some((m) => m.an_toan);
/** Chưa hỏi câu nào ở mọi đoạn chat. */
export const chuaHoiGi = (cs: Chat[]) => cs.every((c) => !c.messages?.length);

// ── Đã xem ───────────────────────────────────────────────────────────────────
/** `tai_word`: lời nhắc sau khi tạo xong văn bản đầu tiên, nhớ riêng với hướng dẫn điền thẻ. */
export type PhanHuongDan = "hoi" | "ra_soat" | "soan" | "tai_word";
export const KHOA_DA_XEM = "vnlaw-huong-dan";
/** Trình duyệt chặn lưu thì nhớ ở đây, tới khi tải lại trang. */
const nho = new Set<PhanHuongDan>();
const nghe = new Set<() => void>();
function doc(): Record<string, unknown> {
  try { const d: unknown = JSON.parse(localStorage.getItem(KHOA_DA_XEM) ?? "{}"); return d && typeof d === "object" ? (d as Record<string, unknown>) : {}; } catch { return {}; }
}
export const daXem = (p: PhanHuongDan): boolean => nho.has(p) || doc()[p] === 1;
export function ghiDaXem(p: PhanHuongDan): void {
  try { localStorage.setItem(KHOA_DA_XEM, JSON.stringify({ ...doc(), [p]: 1 })); } catch { nho.add(p); }
  nghe.forEach((f) => f());
}
export const ngheDaXem = (f: () => void) => { nghe.add(f); return () => { nghe.delete(f); }; };
