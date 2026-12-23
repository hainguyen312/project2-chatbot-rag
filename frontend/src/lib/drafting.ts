/**
 * Soạn thảo văn bản trong chat (docs/specs/drafting-v1), cờ NEXT_PUBLIC_DRAFTING, cần DRAFTING ở backend.
 * Bước 2: nhận sự kiện `draft`, đặt tên đoạn chat, lọc lịch sử. Thẻ điền làm ở bước 3.
 */
export const DRAFTING = process.env.NEXT_PUBLIC_DRAFTING === "1";

export type DraftOption = { nhan: string; loai: string | null; viec?: "hoi" | "khac"; loi?: string };
export type DraftEvent = {
  type: "draft";
  the: "lam_ro" | "dien" | "huong_dan" | "tu_choi" | "cap_nhat" | "huy";
  /** Câu hiện cho người dùng, do backend viết sẵn; không chứa giá trị nào người dùng gõ. */
  loi: string;
  loai: string | null;
  ten: string | null;
  vai_tro?: string | null;
  goi_y?: Record<string, string>;
  lua_chon?: DraftOption[];
  luot?: number;
  can_xac_nhan?: boolean;
};

/** Dấu trên tin nhắn người dùng của lượt soạn thảo; `ten` là tên loại, null khi chưa rõ loại. */
export type DraftMark = { loai: string | null; ten: string | null };

/** Trường gửi kèm câu hỏi: báo backend là trình duyệt này hiện được sự kiện `draft`. Tắt cờ thì body như cũ. */
export const draftRequest = (on: boolean = DRAFTING): { ho_tro_the?: true } => (on ? { ho_tro_the: true } : {});

export const readDraft = (evt: { type?: string }): DraftEvent | null =>
  evt.type === "draft" && typeof (evt as DraftEvent).loi === "string" ? (evt as DraftEvent) : null;

/** Nội dung tin nhắn trả lời. Chưa có thẻ (bước 3) nên các lựa chọn hiện thành danh sách. */
export function draftText(e: DraftEvent): string {
  if (e.the !== "lam_ro" || !e.lua_chon?.length) return e.loi;
  return `${e.loi}\n\n${e.lua_chon.map((c) => `- ${c.nhan}`).join("\n")}`;
}

export const draftMark = (e: DraftEvent): DraftMark => ({ loai: e.loai, ten: e.ten });

/** Tên đoạn chat đặt bằng code, thay tên tạm cắt từ tin nhắn; "llm" để lượt sau không cắt lại từ tin nhắn đầu. */
export function draftTitle(e: DraftEvent, chat: { title_source?: string } | null | undefined, firstTurn: boolean) {
  if (!firstTurn || !chat || (chat.title_source && chat.title_source !== "auto")) return null;
  return { title: e.ten ? `Soạn ${e.ten}` : "Soạn văn bản", title_source: "llm" as const };
}

/** Gắn dấu soạn thảo vào tin nhắn người dùng cuối cùng. */
export function markDraft<T extends { role: string }>(messages: T[], mark: DraftMark): T[] {
  const i = messages.map((m) => m.role).lastIndexOf("user");
  return messages.map((m, k) => (k === i ? { ...m, soan: mark } : m));
}

/**
 * Lịch sử gửi cho LLM: tin nhắn của lượt soạn thảo chỉ còn tên loại, không có tên người hay con số. Bản lưu chat giữ câu gốc.
 * Không phụ thuộc cờ: tắt cờ sau khi đã dùng thì các lượt cũ vẫn được lọc. Không có dấu nào thì trả nguyên mảng.
 */
export function historyForLLM<T extends { role: string; content: string; soan?: DraftMark }>(messages: T[]): T[] {
  if (!messages.some((m) => m.soan)) return messages;
  return messages.map((m) =>
    m.role === "user" && m.soan ? { ...m, content: m.soan.ten ? `Tôi muốn soạn ${m.soan.ten}.` : "Tôi muốn soạn một văn bản." } : m);
}
