/**
 * Lượt có đoạn an toàn (cờ backend CHAT_ESCALATE_V2, docs/specs/escalate-v2). Backend trả `an_toan` trong sự kiện meta;
 * tắt cờ thì không bao giờ có trường này. Có trường này thì giao diện không hiện hiệu ứng vui.
 */
export type AnToan = { loai: "tu_hai" | "bao_luc" | "ca_hai" | "da_qua" };

export const NEUTRAL_TITLE = "Cuộc trò chuyện mới";

/** Đọc `an_toan` của một sự kiện: `luu` là phần lưu vào tin nhắn, `doan` là đoạn phải hiện ngay (chỉ có ở meta đầu tiên). */
export function readSafety(evt: { an_toan?: AnToan & { doan?: string } }): { luu: AnToan; doan: string } | null {
  if (!evt.an_toan) return null;
  return { luu: { loai: evt.an_toan.loai }, doan: evt.an_toan.doan ?? "" };
}

/** Tên trung tính cho cuộc trò chuyện đang mang tên cắt từ tin nhắn; `llm` để lượt sau không cắt lại từ tin nhắn đầu. */
export function neutralTitle(chat: { title_source?: string } | null | undefined, firstTurn: boolean) {
  if (!firstTurn || !chat || (chat.title_source && chat.title_source !== "auto")) return null;
  return { title: NEUTRAL_TITLE, title_source: "llm" as const };
}

/** Lỗi giữa chừng không được làm mất đoạn an toàn đã hiện. */
export const keepSafety = (doan: string, text: string) => (doan ? `${doan}\n\n${text}` : text);
