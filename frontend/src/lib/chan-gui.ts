/**
 * Cửa duy nhất trước khi một tin nhắn được lưu hay gửi đi (docs/specs/drafting-v1/07-sua-bang-loi.md mục 1, 3–6). Trang chat và văn phòng 3D
 * cùng gọi các hàm này. Chỉ gọi cho người được soạn văn bản; người khác thì không đụng tới.
 */
import { useMemo, useSyncExternalStore } from "react";
import { conLaChu } from "@/lib/chu-phien";
import { type MauVanBan, type TruongMau } from "@/lib/draft-form";
import { openCard, openQuestion, type DraftMessage } from "@/lib/drafting";
import { maskWith } from "@/lib/review-chat";
import { TEN_LOAI, boDau, chuThuong, chuanGoc, coYSoan, thayNhan, timRieng, type BangNhan, type BietSan, type LoaiRieng, type Rieng } from "@/lib/rieng-tu";

// ── Khay: giá trị đã giữ lại, theo từng đoạn chat ───────────────────────────
export type MucKhay = { loai: LoaiRieng; chu: string; cua: string | null };
export type Khay = { bang: BangNhan; muc: MucKhay[] };
/** Theo tài khoản: giá trị từng bị chặn, giá trị người dùng nói không phải thông tin cá nhân, thẻ đã nhắc khi ghi âm. */
type Nho = { chan: BietSan[]; bo: string[]; mic: string[] };

const khoaKhay = (uid: string, chatId: string) => `draft:${uid}:giu:${chatId}`;
const khoaNho = (uid: string) => `draft:${uid}:nho`;
const nghe = new Set<() => void>();
const docTho = (k: string): string | null => { try { return typeof window === "undefined" ? null : window.sessionStorage.getItem(k); } catch { return null; } };
const phan = <T,>(s: string | null): Partial<T> => { try { return (JSON.parse(s ?? "null") as Partial<T> | null) ?? {}; } catch { return {}; } };
/** Trình duyệt chặn sessionStorage thì vẫn chặn và thay nhãn được, chỉ không nhớ sang lần sau. */
function ghi(uid: string, k: string, d: unknown): void {
  if (!conLaChu(uid)) return;
  try { window.sessionStorage.setItem(k, JSON.stringify(d)); } catch { /* như trên */ }
  nghe.forEach((f) => f());
}
const khayTu = (s: string | null): Khay => { const d = phan<Khay>(s); return { bang: d.bang ?? {}, muc: d.muc ?? [] }; };
export const docKhay = (uid: string, chatId: string): Khay => khayTu(docTho(khoaKhay(uid, chatId)));
const docNho = (uid: string): Nho => { const d = phan<Nho>(docTho(khoaNho(uid))); return { chan: d.chan ?? [], bo: d.bo ?? [], mic: d.mic ?? [] }; };
export function xoaKhay(uid: string, chatId: string): void {
  try { window.sessionStorage.removeItem(khoaKhay(uid, chatId)); } catch { /* không cất được thì cũng không có gì để xoá */ }
  nghe.forEach((f) => f());
}
export function useKhay(uid: string, chatId: string): Khay {
  const tho = useSyncExternalStore((f) => { nghe.add(f); return () => { nghe.delete(f); }; }, () => docTho(khoaKhay(uid, chatId)), () => null);
  return useMemo(() => khayTu(tho), [tho]);
}

const gon = (s: string) => boDau(chuThuong(chuanGoc(s))).replace(/[\s.\-–_]+/g, " ").trim();
const cung = (a: MucKhay, b: MucKhay) => a.loai === b.loai && a.cua === b.cua && a.chu === b.chu;
export function themKhay(uid: string, chatId: string, ds: Rieng[], bang?: BangNhan): void {
  const k = docKhay(uid, chatId), muc = [...k.muc];
  for (const { loai, chu, cua } of ds) if (!muc.some((m) => cung(m, { loai, chu, cua }))) muc.push({ loai, chu, cua });
  ghi(uid, khoaKhay(uid, chatId), { bang: { ...k.bang, ...bang }, muc });
}
export function botKhay(uid: string, chatId: string, bo: MucKhay[]): void {
  const k = docKhay(uid, chatId);
  if (bo.length) ghi(uid, khoaKhay(uid, chatId), { ...k, muc: k.muc.filter((m) => !bo.some((b) => cung(m, b))) });
}

// ── Giá trị nhận dạng đang có trên trình duyệt này ───────────────────────────
const LOAI_O: [RegExp, LoaiRieng][] = [[/_ho_ten$/, "CA_NHAN"], [/_can_cuoc$/, "CCCD"], [/_dien_thoai$/, "SDT"], [/_dia_chi$/, "DIA_CHI"], [/^so_tai_khoan$/, "STK"]];
/** Mọi thẻ, mọi phiên bản văn bản, mọi khay của tài khoản này, không chỉ đoạn chat đang mở. */
export function bietSan(uid: string): BietSan[] {
  const ra = new Map<string, BietSan>();
  const them = (b: BietSan) => { const k = `${b.loai} ${gon(b.chu)}`; if (b.chu.trim() && (b.chac !== false || !ra.has(k))) ra.set(k, b); };
  const tuO = (v: unknown) => {
    for (const [id, g] of Object.entries((v ?? {}) as Record<string, unknown>)) {
      const l = LOAI_O.find(([r]) => r.test(id));
      if (l && typeof g === "string") them({ loai: l[1], chu: g });
    }
  };
  try {
    for (const k of Object.keys(window.sessionStorage)) {
      if (k.startsWith(`draft:${uid}:giu:`)) for (const m of khayTu(docTho(k)).muc) them({ loai: m.loai, chu: m.chu, chac: false });
      else if (k.startsWith(`draft:${uid}:`)) tuO(phan<{ v: unknown }>(docTho(k)).v);
      else if (k.startsWith(`draft-doc:${uid}:`)) for (const b of phan<{ ban: { v: unknown }[] }>(docTho(k)).ban ?? []) tuO(b.v);
    }
  } catch { /* không đọc được thì còn các dấu hiệu khác */ }
  for (const b of docNho(uid).chan) them(b);
  return [...ra.values()].filter((b) => b.loai !== "NAM_SINH");
}

// ── Xét một tin nhắn ─────────────────────────────────────────────────────────
type DoanChat = { _id: string; messages: DraftMessage[] } | null;
export type KetQuaChan = {
  /** gui: không có gì để giữ lại. giu: đã thay nhãn, gửi tiếp. hoi: dừng, chưa lưu và chưa gửi gì. */
  kieu: "gui" | "giu" | "hoi";
  /** Bản được phép lưu và gửi. */
  chu: string;
  rieng: Rieng[];
  bang: BangNhan;
  /** Tất cả chỉ là nghi ngờ (tên, địa chỉ, năm sinh): cho nút [Không phải, cứ gửi]. */
  boDuoc: boolean;
  /** Đoạn chat có thẻ điền hoặc văn bản để đưa giá trị vào. */
  coThe: boolean;
};
export const coTheHayVanBan = (ms: DraftMessage[]) => !!openCard(ms) || ms.some((m) => m.kind === "draft_file" && !!m.draft_file);
/** Đoạn chat đang giữ giá trị (đã thay nhãn trước đó) thì các tin sau cũng tự thay. */
const tuThay = (uid: string, chat: DoanChat, cau: string) =>
  !!chat && (!!openQuestion(chat.messages) || Object.keys(docKhay(uid, chat._id).bang).length > 0) || coYSoan(cau);
const daCo = (chat: DoanChat, anhXa: Record<string, string>) => `${chat?.messages.map((m) => m.content).join(" ") ?? ""} ${Object.keys(anhXa).join(" ")}`;
const locBo = (uid: string, ds: Rieng[]) => { const bo = docNho(uid).bo; return ds.filter((d) => d.chac || !bo.includes(gon(d.chu))); };

/** `anhXa`: bảng nhãn của hợp đồng đã rà soát trong đoạn chat; giá trị ở đó được thay trước, giữ đúng nhãn cũ. */
export function chanGui(uid: string, chat: DoanChat, cau: string, anhXa: Record<string, string> = {}): KetQuaChan {
  const daThay = maskWith(cau, anhXa), biet = bietSan(uid), coThe = !!chat && coTheHayVanBan(chat.messages);
  const tu = !coThe && tuThay(uid, chat, cau), khong: KetQuaChan = { kieu: "gui", chu: cau, rieng: [], bang: {}, boDuoc: false, coThe };
  if (!coThe && !tu && !timRieng(daThay, biet, true).length) return khong;
  const rieng = locBo(uid, timRieng(daThay, biet));
  if (!rieng.length) return khong;
  const { chu, bang } = thayNhan(daThay, rieng, chat ? docKhay(uid, chat._id).bang : {}, daCo(chat, anhXa));
  return { kieu: tu ? "giu" : "hoi", chu, rieng, bang, boDuoc: rieng.every((r) => !r.chac), coThe };
}

/**
 * Lịch sử gửi kèm: tin cũ của người dùng cũng thay nhãn (bản lưu từ trước có thể còn tên, số). Đoạn chat không dính tới soạn thảo thì chỉ
 * thay giá trị đang có trong thẻ và văn bản. Không có gì để thay thì trả nguyên mảng.
 */
export function lichSuGui<T extends { role: string; content: string }>(uid: string, chat: DoanChat, ms: T[]): T[] {
  if (!chat) return ms;
  const biet = bietSan(uid), khay = docKhay(uid, chat._id), giu = coTheHayVanBan(chat.messages) || !!openQuestion(chat.messages) || Object.keys(khay.bang).length > 0;
  if (!giu && !biet.length) return ms;
  let bang = khay.bang, doi = false;
  const co = daCo(chat, {}), ra = ms.map((m) => {
    if (typeof m.content !== "string") return m;
    const ds = locBo(uid, timRieng(m.content, biet, !(giu && m.role === "user")));
    if (!ds.length) return m;
    const r = thayNhan(m.content, ds, bang, co);
    bang = r.bang; doi = true;
    return { ...m, content: r.chu };
  });
  if (doi && Object.keys(bang).length !== Object.keys(khay.bang).length) ghi(uid, khoaKhay(uid, chat._id), { ...khay, bang });
  return ra;
}

/** Nhớ giá trị vừa bị dừng, để gửi lại ở đoạn chat khác vẫn bị chặn. */
export function nhoDaChan(uid: string, ds: Rieng[]): void {
  const n = docNho(uid), moi = ds.filter((d) => !n.chan.some((c) => c.loai === d.loai && gon(c.chu) === gon(d.chu))).map(({ loai, chu, chac }) => ({ loai, chu, chac }));
  if (moi.length) ghi(uid, khoaNho(uid), { ...n, chan: [...n.chan, ...moi] });
}
/** [Không phải, cứ gửi]: từ đây các chữ này không bị hỏi nữa. */
export function boChan(uid: string, ds: Rieng[]): void {
  const n = docNho(uid), xs = ds.map((d) => gon(d.chu));
  ghi(uid, khoaNho(uid), { ...n, chan: n.chan.filter((c) => !xs.includes(gon(c.chu))), bo: [...new Set([...n.bo, ...xs])] });
}

/** Tên các loại tìm thấy, để nói với người dùng mà không nhắc lại giá trị: "họ tên và số căn cước". */
export function keLoai(ds: { loai: LoaiRieng }[]): string {
  const xs = [...new Set(ds.map((d) => TEN_LOAI[d.loai]))];
  return xs.length > 1 ? `${xs.slice(0, -1).join(", ")} và ${xs.at(-1)}` : xs[0] ?? "";
}
export const DA_GIU = "Mình đã giữ lại thông tin cá nhân trên trình duyệt của bạn.";

// ── Ghi âm: nhắc một lần cho mỗi thẻ ─────────────────────────────────────────
export const NHAC_GHI_AM = "Âm thanh được gửi lên máy chủ để chuyển thành chữ. Bạn đừng đọc tên hay số giấy tờ.";
export const daNhacMic = (uid: string, the: string) => docNho(uid).mic.includes(the);
export function nhoNhacMic(uid: string, the: string): void {
  const n = docNho(uid);
  if (!n.mic.includes(the)) ghi(uid, khoaNho(uid), { ...n, mic: [...n.mic, the] });
}

// ── Đưa giá trị trong khay vào ô của thẻ ─────────────────────────────────────
/** Các ô nhận được loại giá trị này. */
export const oNhan = (mau: MauVanBan, loai: LoaiRieng): TruongMau[] => mau.truong.filter((t) => t.nhan_che === loai);
/**
 * Chỉ điền khi chắc: câu nói rõ của bên nào, đúng một ô, ô đang trống, và khay chỉ có một giá trị cho ô đó.
 * "Của tôi" chỉ có nghĩa khi đã chọn vai trò.
 */
export function tuDien(mau: MauVanBan, khay: MucKhay[], v: Record<string, string>, vaiTro: string | null): { id: string; muc: MucKhay }[] {
  const dich = khay.flatMap((muc) => {
    const ben = muc.cua === "toi" ? vaiTro : muc.cua, os = ben ? oNhan(mau, muc.loai).filter((t) => t.ben === ben) : [];
    return os.length === 1 ? [{ id: os[0].id, muc }] : [];
  });
  return dich.filter((d) => !(v[d.id] ?? "").trim() && dich.filter((x) => x.id === d.id).length === 1);
}
