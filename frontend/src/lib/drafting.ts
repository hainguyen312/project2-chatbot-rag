/**
 * Soạn thảo văn bản trong chat (docs/specs/drafting-v1), cờ NEXT_PUBLIC_DRAFTING, cần DRAFTING ở backend.
 * Nhận sự kiện `draft`, thẻ trong tin nhắn (làm rõ, điền, hỏi đóng), đặt tên đoạn chat, lọc lịch sử.
 * File này chỉ thấy loại và trạng thái của thẻ. Giá trị người dùng điền nằm ở lib/draft-form.ts, không đi vào tin nhắn hay request.
 */
export const DRAFTING = process.env.NEXT_PUBLIC_DRAFTING === "1";

/** Nói đúng điều hệ thống giữ lại sau khi tạo văn bản. Dùng chung mọi nơi để các câu không lệch nhau. */
export const CHI_GHI = "Hệ thống không lưu nội dung, chỉ ghi loại văn bản và thời điểm tạo.";

export type DraftOption = { nhan: string; loai: string | null; viec?: "hoi" | "khac"; loi?: string; ten?: string; moi_ra_soat?: string };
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
  /** Mời gửi bản có sẵn để rà soát; backend chỉ gửi khi bộ rà soát nhận loại này. */
  moi_ra_soat?: string;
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
 * Hai dòng ghi lại một lần sửa bằng lời (`draft_sua`) không vào lịch sử, giờ tạo và giờ sửa văn bản cũng không.
 * Không phụ thuộc cờ: tắt cờ sau khi đã dùng thì các lượt cũ vẫn được lọc. Không có dấu nào thì trả nguyên mảng.
 */
export function historyForLLM<T extends { role: string; content: string; soan?: DraftMark }>(messages: T[]): T[] {
  const tep = (m: T) => (m as { draft_file?: DraftFile }).draft_file;
  if (!messages.some((m) => m.soan || tep(m) || (m as { kind?: string }).kind === "draft_sua")) return messages;
  return messages.filter((m) => (m as { kind?: string }).kind !== "draft_sua").map((m) => {
    const f = tep(m);
    return f ? { ...m, draft_file: { id: f.id, loai: f.loai, ten: f.ten } } : m;
  }).map((m) =>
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
  /** Số lần bấm [Sửa thông tin]. Có thì thẻ này đã ra văn bản: đóng thẻ là thôi sửa, văn bản vẫn còn. */
  sua?: number;
};
/**
 * Thẻ file: chỉ mã văn bản (trùng mã thẻ điền), loại và thời điểm. Phiên bản, nội dung đọc từ sessionStorage (lib/draft-doc.ts).
 * Trang "Lịch sử soạn thảo" đọc từ đây (03-thiet-ke.md mục 14).
 */
export type DraftFile = {
  id: string; loai: string; ten: string;
  /** ISO, UTC. Lần tạo đầu tiên; không có ở văn bản cũ và văn bản mở lại. */
  tao_luc?: string;
  /** ISO, UTC. Lần gần nhất có thêm phiên bản. */
  sua_luc?: string;
  /** Mở lại từ file đã tải hoặc từ tài khoản: không phải lần tạo mới. */
  mo_lai?: true;
};
export type DraftMessage = { role: "user" | "assistant"; content: string; kind?: string; draft?: DraftCard; draft_file?: DraftFile; moi_ra_soat?: string };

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
/** Đoạn chat có thẻ điền đang mở hoặc văn bản đã tạo. */
export const dangSoan = (ms: DraftMessage[]): boolean => !!openCard(ms) || ms.some((m) => m.kind === "draft_file" && !!m.draft_file);
/** Câu làm rõ còn chờ trả lời: chỉ khi nó là tin cuối của trợ lý. */
export function openQuestion(messages: DraftMessage[]): DraftCard | null {
  const d = messages.filter((m) => m.role === "assistant").map(the).at(-1);
  return d?.the === "lam_ro" && d.trang_thai === "dang_dien" && d.chon === undefined ? d : null;
}

/** Trường `the_dang_mo` của request: chỉ mã thẻ, loại, lượt và các loại đang hỏi. `co_van_ban`: agent không được nói là đã đổi thẻ hay văn bản. */
export function cardRequest(messages: DraftMessage[], on: boolean = DRAFTING): { the_dang_mo?: Record<string, unknown>; co_van_ban?: true } {
  if (!on) return {};
  const co = dangSoan(messages) ? { co_van_ban: true as const } : {};
  const hoi = openQuestion(messages), d = hoi ?? openCard(messages);
  if (!d) return co;
  const ung = (d.lua_chon ?? []).flatMap((c) => (c.loai ? [c.loai] : []));
  return { ...co, the_dang_mo: { id: d.id, the: d.the, loai: hoi ? null : d.loai, luot: Math.min(2, Math.max(1, d.luot)), ung_vien: [...new Set(ung)] } };
}

/** Đổi trạng thái một thẻ. Trả mảng cũ nếu không có thẻ đó. */
export function patchCard<T extends DraftMessage>(messages: T[], id: string, doi: Partial<DraftCard>, loai: DraftCard["the"] = "dien"): T[] {
  return messages.some((m) => m.draft?.id === id && m.draft.the === loai)
    ? messages.map((m) => (m.draft?.id === id && m.draft.the === loai ? { ...m, draft: { ...m.draft, ...doi } } : m)) : messages;
}

/** Đóng thẻ điền. Thẻ đang sửa một văn bản đã có thì về lại "đã tạo". */
export const closeFill = <T extends DraftMessage>(messages: T[], id: string): T[] =>
  patchCard(messages, id, { trang_thai: messages.some((m) => m.draft?.id === id && m.draft.the === "dien" && m.draft.sua) ? "da_tao" : "huy", cho: undefined });

/** Văn bản `id` vừa có thêm phiên bản: ghi giờ sửa, giờ tạo giữ nguyên. */
export const ghiSua = <T extends DraftMessage>(messages: T[], id: string, luc = new Date().toISOString()): T[] =>
  messages.map((m) => (m.draft_file?.id === id ? { ...m, draft_file: { ...m.draft_file, sua_luc: luc } } : m));

/** Bấm tạo hoặc cập nhật xong. Mỗi văn bản một thẻ file; `dau`: lần tạo đầu tiên. */
export function markCreated<T extends DraftMessage>(messages: T[], id: string, luc = new Date().toISOString()): { messages: T[]; dau: boolean } {
  const d = messages.map((m) => the(m)).find((x) => x?.the === "dien" && x.id === id);
  if (!d?.loai) return { messages, dau: false };
  const ms = patchCard(messages, id, { trang_thai: "da_tao", cho: undefined }), dau = !messages.some((m) => m.draft_file?.id === id);
  const ten = d.ten ?? "văn bản";
  return { messages: dau ? [...ms, { role: "assistant", content: `Đã tạo ${ten}.`, kind: "draft_file", draft_file: { id, loai: d.loai, ten, tao_luc: luc } } as unknown as T] : ghiSua(ms, id, luc), dau };
}

/** Lúc chờ trả lời người dùng vẫn bấm được trên thẻ: giữ trạng thái mới nhất và thẻ file mới, không ghi đè bằng bản chụp lúc gửi. */
export function keepCards<T extends DraftMessage>(messages: T[], latest: DraftMessage[] | undefined): T[] {
  const moi = new Map((latest ?? []).flatMap((m) => (m.draft ? [[`${m.draft.the}:${m.draft.id}`, m.draft] as const] : [])));
  const tep = new Map((latest ?? []).flatMap((m) => (m.draft_file ? [[m.draft_file.id, m.draft_file] as const] : [])));
  if (!moi.size && !tep.size) return messages;
  const ra = messages.map((m) => (m.draft ? { ...m, draft: moi.get(`${m.draft.the}:${m.draft.id}`) ?? m.draft }
    : m.draft_file ? { ...m, draft_file: tep.get(m.draft_file.id) ?? m.draft_file } : m));
  (latest ?? []).forEach((m, i) => { if (m.draft_file && !ra.some((x) => x.draft_file?.id === m.draft_file!.id)) ra.splice(i, 0, m as T); });
  return ra;
}

export type DraftPlan<T> = {
  messages: T[];
  /** Thẻ điền mới: cất gợi ý vào sessionStorage dưới mã này. */
  moi?: { id: string; goi_y: Record<string, string>; vai_tro: string | null };
  /** Thẻ vừa đóng: xoá bản đang điền. */
  xoa?: string[];
};
const tin = (content: string, draft?: DraftCard) => ({ role: "assistant" as const, content, ...(draft ? { kind: "draft" as const, draft } : {}) });

/** Tin nhắn hướng dẫn: câu chữ, kèm lời mời rà soát nếu có. */
const tinHuongDan = (loi: string, moi: unknown) => ({ ...tin(loi), ...(typeof moi === "string" && moi ? { moi_ra_soat: moi } : {}) });

/** Đóng các câu làm rõ còn treo, để chỉ câu mới nhất bấm được. */
function dongCauHoi<T extends DraftMessage>(messages: T[]): T[] {
  return messages.map((m) => (m.draft && m.draft.the !== "dien" && m.draft.trang_thai === "dang_dien" && m.draft.chon === undefined
    ? { ...m, draft: { ...m.draft, trang_thai: "huy" } } : m));
}

/** Dọn chỗ cho một thẻ điền sắp mở: bỏ thẻ còn chờ hỏi, đóng thẻ chưa nhập gì; thẻ đã nhập thì để nguyên và phải hỏi. */
function nhuong<T extends DraftMessage>(messages: T[], daNhap: (id: string) => boolean): { ms: T[]; hoi: boolean; xoa: string[] } {
  const xoa = messages.flatMap((m) => (m.draft?.cho && m.draft.trang_thai === "dang_dien" ? [m.draft.id] : []));
  let ms = xoa.reduce((xs, c) => closeFill(xs, c), messages);
  const cu = openCard(ms), hoi = !!cu && daNhap(cu.id);
  if (cu && !hoi) { ms = closeFill(ms, cu.id); xoa.push(cu.id); }
  return { ms, hoi, xoa };
}

/** [Sửa thông tin] hoặc [Điền lại]: thẻ điền của văn bản mở lại, giá trị do nơi gọi cất trước. Thẻ đang mở sẵn thì giữ nguyên. */
export function reopenCard<T extends DraftMessage>(messages: T[], id: string, daNhap: (id: string) => boolean): DraftPlan<T> {
  const d = messages.map(the).find((x) => x?.the === "dien" && x.id === id);
  if (!d || (d.trang_thai === "dang_dien" && !d.cho)) return { messages };
  const { ms, hoi, xoa } = nhuong(messages, daNhap);
  return { messages: patchCard(ms, id, { trang_thai: "dang_dien", sua: (d.sua ?? 0) + 1, cho: hoi ? "bo_ban_cu" : undefined }), xoa: xoa.filter((x) => x !== id) };
}

/** Mở thẻ điền. Đang có thẻ khác người dùng đã nhập thì hỏi trước, không ô nào của thẻ cũ bị đổi. */
export function openFill<T extends DraftMessage>(messages: T[], e: Pick<DraftEvent, "loai" | "ten" | "loi" | "goi_y" | "vai_tro">, id: string,
  daNhap: (id: string) => boolean): DraftPlan<T> {
  const { ms, hoi, xoa } = nhuong(dongCauHoi(messages), daNhap);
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
    return cu ? { messages: them(closeFill(ms, cu.id), tin(DA_DONG)), xoa: [cu.id] } : { messages: them(ms, tin(DA_DONG)) };
  }
  return { messages: them(messages, tinHuongDan(e.loi, e.moi_ra_soat)) };                       // tu_choi, huong_dan: thẻ đang mở giữ nguyên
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
  if (c.loi || !c.loai) return { messages: [...ms, tinHuongDan(c.loi ?? "Bạn cho mình biết bạn cần loại văn bản nào nhé.", c.moi_ra_soat) as unknown as T] };
  return openFill(ms, { loai: c.loai, ten: c.ten ?? null, loi: c.ten ? `Bạn muốn soạn ${c.ten}.` : "Bạn muốn soạn văn bản.", goi_y: {} }, id, daNhap);
}
