/**
 * Lượt có đoạn an toàn (cờ backend CHAT_ESCALATE_V2, docs/specs/escalate-v2). Backend trả `an_toan` trong sự kiện meta;
 * tắt cờ thì không bao giờ có trường này. Có trường này thì giao diện không hiện hiệu ứng vui.
 */
export type AnToan = {
  loai: "tu_hai" | "bao_luc" | "ca_hai" | "da_qua";
  /** Lượt chỉ có đoạn an toàn: hiện nút [Tôi đang hỏi về pháp luật]. */
  nut?: boolean;
};

export const LAW_BUTTON = "Tôi đang hỏi về pháp luật";
export const LAW_WAITING = "Đang tra quy định cho câu hỏi của bạn…";
export const MOCK_LABEL = "Dữ liệu mẫu, không phải trả lời thật";

export const NEUTRAL_TITLE = "Cuộc trò chuyện mới";

/** Đọc `an_toan` của một sự kiện: `luu` là phần lưu vào tin nhắn, `doan` là đoạn phải hiện ngay (chỉ có ở meta đầu tiên). */
export function readSafety(evt: { an_toan?: AnToan & { doan?: string } }): { luu: AnToan; doan: string } | null {
  if (!evt.an_toan) return null;
  return { luu: { loai: evt.an_toan.loai, ...(evt.an_toan.nut ? { nut: true } : {}) }, doan: evt.an_toan.doan ?? "" };
}

type Msg = { role: string; content: string; an_toan?: AnToan };

/** Tin nhắn cần gửi lại khi bấm nút dưới tin `idx`; null khi tin đó không có nút hoặc đã được trả lời luật. */
export function lawQuestion(messages: Msg[], idx: number): string | null {
  const q = messages[idx - 1], next = messages[idx + 1];
  if (!messages[idx]?.an_toan?.nut || q?.role !== "user" || !q.content) return null;
  return next?.role === "assistant" && next.an_toan ? null : q.content;
}

/** Phần luật đứng ngay dưới đoạn an toàn, kể cả khi sau đó đã có tin nhắn khác. */
export const insertAfter = <T,>(messages: T[], idx: number, reply: T): T[] => [...messages.slice(0, idx + 1), reply, ...messages.slice(idx + 1)];

/** Tên trung tính cho cuộc trò chuyện đang mang tên cắt từ tin nhắn; `llm` để lượt sau không cắt lại từ tin nhắn đầu. */
export function neutralTitle(chat: { title_source?: string } | null | undefined, firstTurn: boolean) {
  if (!firstTurn || !chat || (chat.title_source && chat.title_source !== "auto")) return null;
  return { title: NEUTRAL_TITLE, title_source: "llm" as const };
}

/** Lỗi giữa chừng không được làm mất đoạn an toàn đã hiện. */
export const keepSafety = (doan: string, text: string) => (doan ? `${doan}\n\n${text}` : text);
