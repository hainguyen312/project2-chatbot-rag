/**
 * Khung chung cho các test chạy trang chat và văn phòng 3D thật rồi soi mọi request, bản lưu chat và log (docs/specs/drafting-v1/05-eval.md mục 6).
 * Máy chủ là giả, dữ liệu là giả.
 */
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { createElement } from "react";
import { expect, vi } from "vitest";
import type { MauVanBan } from "@/lib/draft-form";
import VAY from "./fixtures/draft-vay.json";
import NO from "./fixtures/draft-xac-nhan-no.json";
import UQ from "./fixtures/draft-uy-quyen.json";
import type { CauSua } from "./cau-sua";
import { dongLichSu, type ThoLichSu } from "@/lib/draft-lich-su";

export const MAU = { vay: VAY, xac_nhan_no: NO, uy_quyen_don_gian: UQ } as unknown as Record<string, MauVanBan>;
export const TEN = { vay: "hợp đồng vay tiền", xac_nhan_no: "giấy xác nhận nợ", uy_quyen_don_gian: "giấy uỷ quyền" } as Record<string, string>;
export type Goi = { url: string; method: string; toan: string; body: Record<string, unknown> | null };
export const may = {
  goi: [] as Goi[], log: [] as string[], chats: new Map<string, Record<string, unknown>>(), suKien: [] as object[], soan: true, hong: false, soChat: 0, cho: null as Promise<void> | null,
  /** Danh sách loại cho nút [Soạn văn bản]. */
  loai: null as { ma: string; ten: string; mo_ta: string }[] | null,
  /** Trả lời của /api/drafting/edit. Có thì tài khoản này được hỏi mô hình. */
  /** Trả lời của /api/drafting/import (cờ DRAFTING_IMPORT). Có thì tài khoản này được gửi file không do VNLaw tạo. */
  nhapTep: null as ((than: { file?: File; draft_id?: string; loai?: string }) => Promise<Response | object> | Response | object) | null,
  /** Trả lời của /api/review/intake và /api/review/prepare. */
  raSoat: null as ((duong: "intake" | "prepare", than: Record<string, string>) => object) | null,
  /** Trả lời của /api/review/drafts/<mã>/regions. */
  vung: null as ((than: { vung: { id: number; trang_thai: string; chu?: string }[] }) => object) | null,
  moHinh: null as ((than: { loai: string; cau: string }) => Promise<unknown>) | null,
};
export const TRA_LOI = [{ type: "meta", action: "proceed", passages: [] }, { type: "token", text: "Theo quy định thì được." }, { type: "done" }];
const ok = (d: unknown, status = 200) => new Response(JSON.stringify(d), { status, headers: { "Content-Type": "application/json" } });

async function mayChu(input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
  const url = String(input), method = init?.method ?? "GET";
  const raw = init?.body instanceof FormData ? JSON.stringify(Object.fromEntries(init.body as unknown as Iterable<[string, string]>)) : typeof init?.body === "string" ? init.body : "";
  may.goi.push({ url, method, toan: `${method} ${url} ${JSON.stringify(init?.headers ?? {})} ${raw}`, body: raw ? JSON.parse(raw) : null });
  if (url === "/api/chats" && method === "POST") {
    const id = `m${++may.soChat}`, c = { _id: id, title: `Cuộc trò chuyện ${id}`, title_source: "auto", pinned: false, messages: [], updated_at: `2026-12-24T10:00:0${may.soChat}Z` };
    may.chats.set(id, c);
    return ok({ chat: c });
  }
  if (url === "/api/chats") return ok({ chats: [...may.chats.values()] });
  const m = /^\/api\/chats\/(\w+)$/.exec(url);
  if (m && m[1] !== "title") {
    if (may.hong) return ok({ error: "hỏng" }, 500);
    if (method === "PATCH" || method === "PUT") Object.assign(may.chats.get(m[1])!, JSON.parse(raw));
    return ok({ chat: { ...may.chats.get(m[1])! } });
  }
  if (url === "/api/drafting/history") return ok({ lich_su: dongLichSu([...may.chats.values()] as unknown as ThoLichSu[]) });
  if (url === "/api/drafting/storage") { if (may.cho) await may.cho; return may.soan ? ok({ ghi_duoc: false, con_van_ban: false, dong_y: null, soan: true, ...(may.loai ? { loai: may.loai } : {}), ...(may.moHinh ? { sua_llm: true } : {}), ...(may.nhapTep ? { nhap_tep: true } : {}) }) : ok({ detail: "Not Found" }, 404); }
  const t = /^\/api\/drafting\/types\/(\w+)$/.exec(url);
  if (t) return ok({ ...MAU[t[1]], ra_soat: null });
  if (url === "/api/drafting/edit") { const d = may.moHinh ? await may.moHinh(JSON.parse(raw)) : null; return d ? ok(d) : ok({ detail: "Not Found" }, 404); }
  if (url === "/api/drafting/import") { if (!may.nhapTep) return ok({ detail: "Not Found" }, 404); const d = await may.nhapTep(Object.fromEntries(init!.body as unknown as Iterable<[string, string]>)); return d instanceof Response ? d : ok(d); }
  if (/^\/api\/drafting\/import\/[0-9a-f]{32}\/\w+$/.test(url)) return new Response("jpg", { status: 200 });
  if (/^\/api\/review\/drafts\/[0-9a-f]{32}\/regions$/.test(url) && may.vung) return ok(may.vung(JSON.parse(raw)));
  const rs = /^\/api\/review\/(intake|prepare)$/.exec(url);
  if (rs && may.raSoat) return ok(may.raSoat(rs[1] as "intake" | "prepare", JSON.parse(raw)));
  if (url.endsWith("/settings")) return ok({ mode: "off" });
  if (url === "/api/stream") return new Response(may.suKien.map((e) => `data: ${JSON.stringify(e)}\n\n`).join(""), { status: 200 });
  return ok({});
}

export function dungMay(): void {
  Object.assign(may, { goi: [], log: [], chats: new Map(), suKien: TRA_LOI, soan: true, hong: false, soChat: 0, cho: null, moHinh: null, nhapTep: null, raSoat: null, vung: null, loai: null });
  sessionStorage.clear(); localStorage.clear();
  vi.stubGlobal("fetch", vi.fn(mayChu));
  vi.stubGlobal("matchMedia", () => ({ matches: true, addEventListener: () => {}, removeEventListener: () => {} }));      // giảm chuyển động: câu trả lời hiện ngay
  Element.prototype.scrollIntoView = () => {};
  Element.prototype.scrollTo = (() => {}) as typeof Element.prototype.scrollTo;
  Object.defineProperty(document, "hidden", { configurable: true, get: () => true });
  for (const k of ["log", "info", "warn", "error", "debug"] as const) vi.spyOn(console, k).mockImplementation((...a) => { may.log.push(a.map(String).join(" ")); });
  navigator.sendBeacon = vi.fn((u, d) => { may.goi.push({ url: String(u), method: "BEACON", toan: `${u} ${d}`, body: null }); return true; });
}
export async function dongMay(): Promise<void> {
  cleanup();
  const { chatActions } = await import("@/store/chat-store");
  await chatActions.setUserId(null);
  const { quenTinhTrang } = await import("@/lib/draft-luu");
  quenTinhTrang(null);
  vi.unstubAllGlobals(); vi.restoreAllMocks();
}

/** Giá trị trên thẻ mẫu, đúng như ghi ở đầu cau_sua.yaml. */
export const V_MAU: Record<string, Record<string, string>> = {
  vay: { so_tien: "50.000.000", ngay_giao: "10/01/2027", hinh_thuc_giao: "chuyen_khoan", thoi_han_kieu: "theo_thang", thoi_han_thang: "12", cach_tra: "mot_lan", co_lai: "co", lai_suat: "12", tra_lai: "cung_goc",
    lai_cham_tra: "theo_luat", tra_truoc_han: "theo_luat", cho_vay_ho_ten: "Ngô Gia Huy", vay_ho_ten: "Phan Quốc Toản", ngay_ky: "24/12/2026" },
  xac_nhan_no: { ngay_nhan_tien: "05/05/2025", goc_ban_dau: "60.000.000", giay_cu: "khong", tinh_trang: "chua_den", so_tien: "35.000.000", lai_cu: "khong", cach_tra: "mot_lan", han_tra: "30/04/2027", co_lai: "khong",
    lai_cham_tra: "theo_luat", tra_truoc_han: "theo_luat", cho_vay_ho_ten: "Ngô Gia Huy", vay_ho_ten: "Phan Quốc Toản", ngay_ky: "24/12/2026" },
  uy_quyen_don_gian: { loai_viec: "nop_nhan", mo_ta_viec: "nộp hồ sơ xin cấp giấy phép", noi_lam: "UBND phường Hải Châu", thu_lao: "khong", thoi_han_kieu: "xong_viec", uy_quyen_lai: "khong", nguoi_ky: "mot",
    uq_ho_ten: "Ngô Gia Huy", duq_ho_ten: "Phan Quốc Toản" },
};
/** Dựng đoạn chat đúng ngữ cảnh của một câu thử, cất thẻ hoặc văn bản vào sessionStorage như khi dùng thật. */
export async function dungCanh(c: Pick<CauSua, "the" | "van_ban" | "vai">, uid = "u1", them: object[] = []): Promise<string> {
  const loai = c.the === undefined ? "vay" : c.the, id = "11111111-2222-4333-8444-555555555555";
  const messages: object[] = [...them];
  if (loai) {
    const vai = c.vai === null ? null : loai === "uy_quyen_don_gian" ? "ben_uy_quyen" : "ben_cho_vay", v = V_MAU[loai];
    messages.push({ role: "assistant", content: `Bạn muốn soạn ${TEN[loai]}.`, kind: "draft", draft: { id, the: "dien", loai, ten: TEN[loai], trang_thai: c.van_ban ? "da_tao" : "dang_dien", luot: 1 } });
    if (c.van_ban) {
      const { dungVanBan, banGui } = await import("@/lib/draft-build"), { themBan } = await import("@/lib/draft-doc");
      messages.push({ role: "assistant", content: `Đã tạo ${TEN[loai]}.`, kind: "draft_file", draft_file: { id, loai, ten: TEN[loai] } });
      themBan(uid, { id, loai, ten: TEN[loai], ra_soat: null }, { phien_ban_mau: MAU[loai].phien_ban, khoi: dungVanBan(MAU[loai], v), v, nguon: {}, vai_tro: vai, nhan: {}, gui: banGui(MAU[loai], v) });
    } else {
      const { catBan } = await import("@/lib/draft-form");
      catBan(uid, id, { v, nguon: {}, vai_tro: vai });
    }
  }
  may.chats.set("c1", { _id: "c1", title: "Cuộc trò chuyện 1", title_source: "auto", pinned: false, messages, updated_at: "2026-12-24T09:00:00Z" });
  return id;
}

export async function moChat(): Promise<void> {
  const { default: ChatPage } = await import("@/app/chat/page");
  render(createElement(ChatPage));
  await waitFor(() => expect(may.goi.some((g) => g.url === "/api/chats")).toBe(true));
  await waitFor(() => expect(document.querySelector<HTMLTextAreaElement>("form textarea")?.disabled).toBe(false));
  if (may.soan && !may.cho) await waitFor(async () => { const { duocSoan } = await import("@/lib/draft-luu"); expect(may.goi.some((g) => g.url === "/api/drafting/storage") && duocSoan(null, "u1")).toBe(true); });
}
export const oChat = () => document.querySelector<HTMLTextAreaElement>("textarea[aria-label='Câu hỏi của bạn']")!;
/** Gõ và bấm gửi, đợi tới khi yên: đã gửi xong, hoặc đã dừng lại hỏi. */
export async function guiCau(cau: string): Promise<void> {
  fireEvent.change(oChat(), { target: { value: cau } });
  await act(async () => { fireEvent.submit(oChat().closest("form")!); });
  await yen();
}
export async function yen(): Promise<void> {
  await act(async () => { await new Promise((r) => setTimeout(r, 0)); });
  await waitFor(() => expect(oChat().disabled).toBe(false), { timeout: 5000 });
}
export const bam = async (ten: string | RegExp) => { await act(async () => { fireEvent.click(screen.getByRole("button", { name: ten })); }); await yen(); };
export const luong = () => may.goi.filter((g) => g.url === "/api/stream");
export const dangHoi = () => screen.queryByRole("group", { name: "Tin nhắn chưa gửi" });

/** Mọi thứ đã rời trình duyệt hoặc được ghi lại ngoài sessionStorage. Giờ tạo, giờ sửa đúng dạng ISO thì bỏ ra: đó là giờ máy, có ngày trùng ngày trong thẻ mẫu. */
export function raNgoai(): string {
  const tho = [...may.goi.filter((g) => !g.url.startsWith("/api/drafting/types/")).map((g) => g.toan), JSON.stringify([...may.chats.values()]), may.log.join("\n"), JSON.stringify({ ...localStorage })].join("\n");
  const s = tho.replace(/"(?:tao|sua)_luc":"\d{4}-\d\d-\d\dT[\d:.]+Z"/g, '"luc":0');
  let giaiMa = s;
  try { giaiMa = decodeURIComponent(s.replace(/%(?![0-9a-f]{2})/gi, "%25")); } catch { /* không phải địa chỉ mã hoá */ }
  return `${s}\n${giaiMa}`.normalize("NFC");
}
