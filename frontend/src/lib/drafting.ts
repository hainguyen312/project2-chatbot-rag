/**
 * Soạn thảo văn bản trong chat (docs/specs/drafting-v1), cờ NEXT_PUBLIC_DRAFTING, cần DRAFTING ở backend.
 * Nhận sự kiện `draft`, thẻ trong tin nhắn (làm rõ, điền, hỏi đóng), đặt tên đoạn chat, lọc lịch sử.
 * File này chỉ thấy loại và trạng thái của thẻ. Giá trị người dùng điền nằm ở lib/draft-form.ts, không đi vào tin nhắn hay request.
 */
export const DRAFTING = process.env.NEXT_PUBLIC_DRAFTING === "1";

export type DraftOption = { nhan: string; loai: string | null; viec?: "hoi" | "khac"; loi?: string; ten?: string };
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

/** Nội dung tin nhắn trả lời: dùng làm history, và để nơi không vẽ thẻ (tắt cờ, văn phòng 3D) vẫn đọc được. */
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

// ── Thẻ trong tin nhắn ───────────────────────────────────────────────────────
export type DraftCard = {
  id: string;
  /** `huy`: câu hỏi [Đóng thẻ] / [Điền tiếp] cho thẻ điền có mã `id`. */
  the: "lam_ro" | "dien" | "huy";
  loai: string | null; ten: string | null;
  trang_thai: "dang_dien" | "da_tao" | "huy";
  luot: number;
  lua_chon?: DraftOption[]; chon?: number;
  /** Đang hỏi [Bỏ bản đang điền] / [Giữ lại]; chưa hiện ô nào. */
  cho?: "bo_ban_cu";
};
export type DraftMessage = { role: "user" | "assistant"; content: string; kind?: string; draft?: DraftCard };

/** Sửa ô bằng lời là việc của bước 6: nói thật là chưa làm được, không để người dùng tưởng ô đã đổi. */
export const CHUA_SUA_BANG_LOI = "Mình chưa sửa được ô trong thẻ theo tin nhắn. Bạn sửa thẳng trong thẻ đang mở giúp mình nhé.";
export const DA_DONG = "Mình đã đóng thẻ soạn thảo.";
export const HOI_DONG = "Bạn muốn đóng thẻ đang điền dở?";
export const HOI_BO = "Bạn đang điền dở một thẻ khác. Bỏ bản đó để soạn bản mới?";

const the = (m: DraftMessage): DraftCard | null => (m.kind === "draft" && m.draft ? m.draft : null);
const dienMo = (d: DraftCard | null): d is DraftCard => !!d && d.the === "dien" && d.trang_thai === "dang_dien" && !d.cho;

/** Thẻ điền đang mở; mỗi cuộc trò chuyện có tối đa một. */
export function openCard(messages: DraftMessage[]): DraftCard | null {
  return messages.map(the).filter(dienMo).at(-1) ?? null;
}
/** Câu làm rõ còn chờ trả lời: chỉ khi nó là tin cuối của trợ lý. */
export function openQuestion(messages: DraftMessage[]): DraftCard | null {
  const d = messages.filter((m) => m.role === "assistant").map(the).at(-1);
  return d?.the === "lam_ro" && d.trang_thai === "dang_dien" && d.chon === undefined ? d : null;
}

/** Trường `the_dang_mo` của request: chỉ mã thẻ, loại, lượt và các loại đang hỏi. */
export function cardRequest(messages: DraftMessage[], on: boolean = DRAFTING): { the_dang_mo?: Record<string, unknown> } {
  if (!on) return {};
  const hoi = openQuestion(messages), d = hoi ?? openCard(messages);
  if (!d) return {};
  const ung = (d.lua_chon ?? []).flatMap((c) => (c.loai ? [c.loai] : []));
  return { the_dang_mo: { id: d.id, the: d.the, loai: hoi ? null : d.loai, luot: Math.min(2, Math.max(1, d.luot)), ung_vien: [...new Set(ung)] } };
}

/** Đổi trạng thái một thẻ. Trả mảng cũ nếu không có thẻ đó. */
export function patchCard<T extends DraftMessage>(messages: T[], id: string, doi: Partial<DraftCard>, loai: DraftCard["the"] = "dien"): T[] {
  return messages.some((m) => m.draft?.id === id && m.draft.the === loai)
    ? messages.map((m) => (m.draft?.id === id && m.draft.the === loai ? { ...m, draft: { ...m.draft, ...doi } } : m)) : messages;
}

/** Lúc chờ trả lời người dùng vẫn bấm được trên thẻ: giữ trạng thái mới nhất, không ghi đè bằng bản chụp lúc gửi. */
export function keepCards<T extends DraftMessage>(messages: T[], latest: DraftMessage[] | undefined): T[] {
  const moi = new Map((latest ?? []).flatMap((m) => (m.draft ? [[`${m.draft.the}:${m.draft.id}`, m.draft] as const] : [])));
  return moi.size ? messages.map((m) => (m.draft ? { ...m, draft: moi.get(`${m.draft.the}:${m.draft.id}`) ?? m.draft } : m)) : messages;
}

export type DraftPlan<T> = {
  messages: T[];
  /** Thẻ điền mới: cất gợi ý vào sessionStorage dưới mã này. */
  moi?: { id: string; goi_y: Record<string, string>; vai_tro: string | null };
  /** Thẻ vừa đóng: xoá bản đang điền. */
  xoa?: string[];
};
const tin = (content: string, draft?: DraftCard) => ({ role: "assistant" as const, content, ...(draft ? { kind: "draft" as const, draft } : {}) });

/** Đóng các câu làm rõ còn treo, để chỉ câu mới nhất bấm được. */
function dongCauHoi<T extends DraftMessage>(messages: T[]): T[] {
  return messages.map((m) => (m.draft && m.draft.the !== "dien" && m.draft.trang_thai === "dang_dien" && m.draft.chon === undefined
    ? { ...m, draft: { ...m.draft, trang_thai: "huy" } } : m));
}

/** Mở thẻ điền. Đang có thẻ khác người dùng đã nhập thì hỏi trước, không ô nào của thẻ cũ bị đổi. */
export function openFill<T extends DraftMessage>(messages: T[], e: Pick<DraftEvent, "loai" | "ten" | "loi" | "goi_y" | "vai_tro">, id: string,
  daNhap: (id: string) => boolean): DraftPlan<T> {
  // Thẻ mới còn đang chờ hỏi mà lại có yêu cầu mới nữa: bỏ thẻ chờ
  const cho = messages.flatMap((m) => (m.draft?.cho && m.draft.trang_thai === "dang_dien" ? [m.draft.id] : []));
  let ms = cho.reduce((xs, c) => patchCard(xs, c, { trang_thai: "huy", cho: undefined }), dongCauHoi(messages));
  const cu = openCard(ms), hoi = !!cu && daNhap(cu.id), xoa = [...cho];
  if (cu && !hoi) { ms = patchCard(ms, cu.id, { trang_thai: "huy" }); xoa.push(cu.id); }
  const card: DraftCard = { id, the: "dien", loai: e.loai, ten: e.ten, trang_thai: "dang_dien", luot: 1, ...(hoi ? { cho: "bo_ban_cu" } : {}) };
  return { messages: [...ms, tin(e.loi, card) as unknown as T], moi: { id, goi_y: e.goi_y ?? {}, vai_tro: e.vai_tro ?? null }, xoa };
}

/** Sự kiện `draft` → danh sách tin nhắn sau lượt này. */
export function planDraft<T extends DraftMessage>(messages: T[], e: DraftEvent, id: string, daNhap: (id: string) => boolean): DraftPlan<T> {
  const them = (ms: T[], t: ReturnType<typeof tin>) => [...ms, t as unknown as T];
  if (e.the === "dien") return openFill(messages, e, id, daNhap);
  if (e.the === "lam_ro" && e.lua_chon?.length)
    return { messages: them(dongCauHoi(messages), tin(draftText(e), { id, the: "lam_ro", loai: e.loai, ten: e.ten, trang_thai: "dang_dien", luot: e.luot ?? 1, lua_chon: e.lua_chon })) };
  if (e.the === "cap_nhat") return { messages: them(messages, tin(CHUA_SUA_BANG_LOI)) };
  if (e.the === "huy") {
    const cu = openQuestion(messages) ? null : openCard(messages);
    const ms = dongCauHoi(messages);
    if (cu && daNhap(cu.id)) return { messages: them(ms, tin(HOI_DONG, { ...cu, the: "huy" })) };
    return cu ? { messages: them(patchCard(ms, cu.id, { trang_thai: "huy" }), tin(DA_DONG)), xoa: [cu.id] } : { messages: them(ms, tin(DA_DONG)) };
  }
  return { messages: them(messages, tin(e.loi)) };                       // tu_choi, huong_dan: thẻ đang mở giữ nguyên
}

/** Bấm một lựa chọn ở câu làm rõ. `hoi`: câu hỏi luật cần gửi như tin nhắn thường. */
export function pickOption<T extends DraftMessage>(messages: T[], qid: string, i: number, id: string, daNhap: (id: string) => boolean): DraftPlan<T> & { hoi?: string } {
  const d = messages.map(the).find((x) => x?.the === "lam_ro" && x.id === qid), c = d?.lua_chon?.[i];
  if (!d || !c || d.chon !== undefined || d.trang_thai !== "dang_dien") return { messages };
  const ms = patchCard(messages, qid, { chon: i }, "lam_ro");
  if (c.viec === "hoi") {
    const nhan = d.lua_chon!.find((x) => /^Soạn /.test(x.nhan))?.nhan.replace(/^Soạn /, "") ?? d.ten;
    return { messages: ms, hoi: nhan ? `Pháp luật quy định thế nào về ${nhan}?` : "Khi lập giấy tờ, hợp đồng thì pháp luật yêu cầu những gì?" };
  }
  if (c.loi || !c.loai) return { messages: [...ms, tin(c.loi ?? "Bạn cho mình biết bạn cần loại văn bản nào nhé.") as unknown as T] };
  return openFill(ms, { loai: c.loai, ten: c.ten ?? null, loi: c.ten ? `Bạn muốn soạn ${c.ten}.` : "Bạn muốn soạn văn bản.", goi_y: {} }, id, daNhap);
}
