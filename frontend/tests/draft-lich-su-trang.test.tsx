// @vitest-environment jsdom
/** "Lịch sử soạn thảo" trên trang chat và trang /documents thật (docs/specs/drafting-v1/03-thiet-ke.md mục 14). Máy chủ giả, dữ liệu giả. */
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import * as docx from "docx";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MAU, V_MAU, bam, dongMay, dungCanh, dungMay, guiCau, luong, may, moChat } from "./may-chat";
import { docVanBan } from "@/lib/draft-doc";
import { taiLieu } from "@/lib/draft-docx";
import { dungBan, thuocTinh } from "@/lib/draft-tep";
import { dongLichSu, gioViet, type ThoLichSu } from "@/lib/draft-lich-su";
import type { DraftFile } from "@/lib/drafting";

vi.hoisted(() => { process.env.NEXT_PUBLIC_DRAFTING = "1"; });
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
const x = vi.hoisted(() => ({ token: async () => "tok", di: vi.fn(), router: { push: (u: string) => x.di(u), replace: (u: string) => x.di(u) } }));
vi.mock("next/navigation", () => ({ useRouter: () => x.router, useSearchParams: () => new URLSearchParams(), usePathname: () => "/" }));
vi.mock("@/hooks/useAuth", () => { const user = { uid: "u1", email: "thu@example.com" }; return { useAuth: () => ({ user, loading: false, configured: true, getIdToken: x.token, signOut: async () => {} }) }; });
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));

const MA = "11111111-2222-4333-8444-555555555555", T1 = "2026-12-20T01:00:00.000Z";
const tepTrong = (c = "c1"): DraftFile[] => ((may.chats.get(c)?.messages ?? []) as { draft_file?: DraftFile }[]).flatMap((m) => (m.draft_file ? [m.draft_file] : []));
const lichSu = () => dongLichSu([...may.chats.values()] as unknown as ThoLichSu[]);
beforeEach(() => {
  dungMay(); x.di.mockClear(); window.history.replaceState(null, "", "/");
  URL.createObjectURL = () => "blob:thu"; URL.revokeObjectURL = () => {}; HTMLAnchorElement.prototype.click = () => {};
  Blob.prototype.arrayBuffer ??= function (this: Blob) { return new Promise((ok, loi) => { const r = new FileReader(); r.onload = () => ok(r.result as ArrayBuffer); r.onerror = loi; r.readAsArrayBuffer(this); }); };
});
afterEach(dongMay);
/** Đặt giờ tạo cũ, để thấy rõ lần sau không đổi nó. */
function datGioCu() { const f = tepTrong()[0]; f.tao_luc = T1; }
async function moTrang() { const { default: P } = await import("@/app/documents/page"); await act(async () => { render(<P />); }); }
async function fileWord() {
  const mau = MAU.vay, b = { ...dungBan(mau, { v: V_MAU.vay, nguon: {}, vai_tro: mau.vai_tro[0].ma }), so: 2, luc: T1 };
  const s = atob(await docx.Packer.toBase64String(taiLieu(docx, b.khoi, mau.ten, await thuocTinh("vay", b))));
  return new File([Uint8Array.from(s, (c) => c.charCodeAt(0))], "ZQTENFILE.docx");
}

describe("ghi giờ từ trang chat", () => {
  it("tạo, rồi cập nhật: giờ tạo giữ nguyên", async () => {
    await dungCanh({ the: "vay", van_ban: false, vai: "x" }); await moChat();
    await screen.findByRole("button", { name: "Tạo văn bản" });
    const truoc = Date.now(); await bam("Tạo văn bản");
    await waitFor(() => expect(tepTrong().length).toBe(1));
    const [f] = tepTrong();
    expect(Date.parse(f.tao_luc!)).toBeGreaterThanOrEqual(truoc); expect(f.sua_luc).toBeUndefined();
    await bam("Sửa thông tin");
    fireEvent.change(document.querySelector("[data-truong=muc_dich] input")!, { target: { value: "sửa mái nhà" } });
    await bam("Cập nhật");
    await waitFor(() => expect(tepTrong()[0].sua_luc).toBeTruthy());
    expect(tepTrong()).toMatchObject([{ id: MA, tao_luc: f.tao_luc }]);
  }, 30_000);

  it("sửa bằng lời rồi hoàn tác: ghi giờ sửa, giờ tạo không đổi; câu hỏi sau đó không gửi giờ cho mô hình", async () => {
    await dungCanh({ the: "vay", van_ban: true, vai: "x" }); datGioCu(); await moChat();
    await screen.findByRole("button", { name: "Xem văn bản" });
    await guiCau("đổi số tiền thành 60 triệu"); await bam("Đồng ý");
    await waitFor(() => expect(tepTrong()[0].sua_luc).toBeTruthy());
    const s1 = tepTrong()[0].sua_luc!;
    await new Promise((r) => setTimeout(r, 5));
    await bam("Hoàn tác"); await bam("Đồng ý");
    await waitFor(() => expect(tepTrong()[0].sua_luc! > s1).toBe(true));
    expect(tepTrong()[0].tao_luc).toBe(T1);
    await guiCau("Vay tiền không trả thì sao?");
    await waitFor(() => expect(luong().length).toBe(1));
    expect(luong()[0].toan).not.toMatch(/tao_luc|sua_luc/);
  }, 30_000);

  it.each([["máy chủ từ chối", false], ["máy chủ đã ghi rồi mới mất trả lời", true]] as const)("tạo lỗi, %s: gỡ bản, không còn dòng lịch sử", async (_t, daGhi) => {
    await dungCanh({ the: "vay", van_ban: false, vai: "x" }); await moChat();
    await screen.findByRole("button", { name: "Tạo văn bản" });
    const goc = globalThis.fetch;
    let n = 0;
    vi.stubGlobal("fetch", vi.fn(async (u: RequestInfo | URL, i?: RequestInit) => {
      if (i?.method === "PATCH" && ++n === 1) { if (daGhi) { await goc(u, i); expect(lichSu().length).toBe(1); } throw new TypeError("mất mạng"); }
      return goc(u, i);
    }));
    await bam("Tạo văn bản");
    await screen.findByText("Chưa tạo được văn bản, bạn thử lại nhé.");
    expect(docVanBan("u1", MA)).toBeNull(); expect(tepTrong()).toEqual([]); expect(lichSu()).toEqual([]);
  }, 30_000);

  it("sửa bằng lời lỗi sau khi máy chủ đã ghi: giờ sửa cũng được trả lại", async () => {
    await dungCanh({ the: "vay", van_ban: true, vai: "x" }); datGioCu(); await moChat();
    await screen.findByRole("button", { name: "Xem văn bản" });
    await guiCau("đổi số tiền thành 60 triệu");
    const goc = globalThis.fetch;
    let n = 0;
    vi.stubGlobal("fetch", vi.fn(async (u: RequestInfo | URL, i?: RequestInit) => { const r = await goc(u, i); if (i?.method === "PATCH" && ++n === 1) throw new TypeError("mất mạng"); return r; }));
    await bam("Đồng ý");
    await waitFor(() => expect(n).toBe(2));
    expect(tepTrong()[0]).toMatchObject({ tao_luc: T1 }); expect(tepTrong()[0].sua_luc).toBeUndefined();
    expect(docVanBan("u1", MA)!.ban.length).toBe(1);
  }, 30_000);
});

describe("mở file từ trang lịch sử", () => {
  it("mở vào đoạn chat mới, chưa cập nhật thì không có dòng, không ghi giờ tạo; tên file không rời trình duyệt", async () => {
    may.chats.set("cu", { _id: "cu", title: "Đang xem dở", title_source: "user", pinned: false, messages: [{ role: "user", content: "hỏi" }], updated_at: T1 });
    await moTrang();
    await screen.findByText("Chưa có lịch sử nào");
    const f = await fileWord();
    await act(async () => { fireEvent.change(screen.getByLabelText("Chọn file Word đã tải"), { target: { files: [f] } }); });
    expect(x.di).toHaveBeenCalledWith("/chat");
    cleanup(); await moChat();
    await screen.findByRole("button", { name: "Cập nhật" });
    expect((may.chats.get("cu")!.messages as unknown[]).length).toBe(1);
    const moi = [...may.chats.keys()].find((k) => k !== "cu")!;
    expect(tepTrong(moi)).toMatchObject([{ loai: "vay", mo_lai: true }]); expect(tepTrong(moi)[0].tao_luc).toBeUndefined();
    expect(lichSu()).toEqual([]);
    fireEvent.change(document.querySelector("[data-truong=muc_dich] input")!, { target: { value: "sửa mái nhà" } });
    await bam("Cập nhật");
    await waitFor(() => expect(lichSu()).toMatchObject([{ loai: "vay", tao_luc: null, sua_luc: expect.any(String) }]));
    expect(may.goi.map((g) => g.toan).join() + may.log.join() + JSON.stringify([...may.chats.values()])).not.toContain("ZQTENFILE");
  }, 30_000);
});

describe("trang Lịch sử soạn thảo", () => {
  const dong = (id: string, them: object) => ({ role: "assistant", content: "x", kind: "draft_file", draft_file: { id, loai: "vay", ten: "ZQCHUOILA", ...them } });
  it("đủ tên, giờ Việt Nam, lối vào đoạn chat; dữ liệu cũ xếp cuối; không trộn với khối văn bản đã lưu", async () => {
    may.chats.set("c1", { _id: "c1", title: "ZQTEN", messages: [dong("22222222-2222-4333-8444-555555555555", { ten: "x" }), dong(MA, { tao_luc: T1, sua_luc: "2026-12-20T18:30:00.000Z" })], updatedAt: "2026-12-28T00:00:00.000Z" });
    await moTrang();
    const xs = within(await screen.findByRole("list", { name: "Văn bản đã tạo" })).getAllByRole("listitem");
    expect(xs.map((l) => l.textContent)).toEqual([`Hợp đồng vay tiềnTạo lúc ${gioViet(T1)}Cập nhật lúc 01:30 21/12/2026Mở đoạn chat`, "Hợp đồng vay tiềnKhông rõ giờ tạoMở đoạn chat"]);
    expect(within(xs[0]).getByRole("link").getAttribute("href")).toBe("/chat?id=c1");
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Lịch sử soạn thảo");
    expect(document.body.textContent).toContain("Hệ thống chỉ ghi loại văn bản và thời điểm tạo. Nội dung nằm trong file Word bạn đã tải về.");
    expect(document.body.textContent).not.toMatch(/ZQ|Văn bản của tôi/);
    expect(may.goi.some((g) => g.url.startsWith("/api/drafting/docs"))).toBe(false);
  });
  it("đang tải, lỗi rồi tải lại, trống", async () => {
    const goc = globalThis.fetch;
    let tha: (r: Response) => void = () => {};
    vi.stubGlobal("fetch", vi.fn((u: RequestInfo | URL, i?: RequestInit) => (String(u) === "/api/drafting/history" ? new Promise<Response>((r) => { tha = r; }) : goc(u, i))));
    await moTrang();
    await screen.findByText("Đang tải lịch sử…");
    await act(async () => { tha(new Response("{}", { status: 500 })); });
    expect(screen.getByRole("alert").textContent).toContain("Chưa tải được lịch sử.");
    vi.stubGlobal("fetch", goc);
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Tải lại" })); });
    await screen.findByText("Chưa có lịch sử nào"); expect(screen.queryByRole("alert")).toBeNull();
  });
  it("không được soạn thì về /chat và không hỏi lịch sử", async () => {
    may.soan = false; await moTrang();
    await waitFor(() => expect(x.di).toHaveBeenCalledWith("/chat"));
    expect(may.goi.some((g) => g.url === "/api/drafting/history")).toBe(false);
  });
});

describe("mở và xoá đoạn chat", () => {
  it("?id= của đoạn chat tạo ở tab khác: tải lại danh sách rồi mở; đã xoá thì báo", async () => {
    await dungCanh({ the: "vay", van_ban: true, vai: "x" }); await moChat(); cleanup();
    may.chats.set("c2", { _id: "c2", title: "Tab khác", title_source: "user", pinned: false, messages: [{ role: "user", content: "câu ở tab khác" }], updated_at: T1 });
    window.history.replaceState(null, "", "/chat?id=c2"); await moChat();
    await screen.findByText("câu ở tab khác"); cleanup();
    window.history.replaceState(null, "", "/chat?id=mat"); await moChat();
    expect((await screen.findAllByText(/Không mở được đoạn chat này, có thể nó đã bị xoá/)).length).toBeGreaterThan(0);
  }, 20_000);
  it("có văn bản đã tạo: hỏi trước, nói rõ lịch sử mất theo; huỷ thì còn, xoá thì hết dòng", async () => {
    await dungCanh({ the: "vay", van_ban: true, vai: "x" }); datGioCu(); await moChat();
    const goc = globalThis.fetch;
    vi.stubGlobal("fetch", vi.fn(async (u: RequestInfo | URL, i?: RequestInit) => { if (i?.method === "DELETE") may.chats.delete(String(u).split("/").at(-1)!); return goc(u, i); }));
    const moHop = async () => {
      const m = [...document.querySelectorAll<HTMLButtonElement>("button")].find((b) => /tùy chọn|tuỳ chọn|menu/i.test(b.getAttribute("aria-label") ?? "") && b.closest("li, div")?.textContent?.includes("Cuộc trò chuyện 1"))!;
      await act(async () => { fireEvent.click(m); });
      await act(async () => { fireEvent.click([...document.querySelectorAll<HTMLElement>("button")].filter((b) => /^Xóa/.test(b.textContent!.trim())).at(-1)!); });
      return screen.findByRole("dialog", { name: "Xoá đoạn chat?" });
    };
    const hop = await moHop();
    expect(hop.textContent).toContain("dòng ghi loại văn bản và thời điểm tạo trong “Lịch sử soạn thảo” cũng mất theo");
    await act(async () => { fireEvent.click(within(hop).getByRole("button", { name: "Huỷ" })); });
    expect(lichSu().length).toBe(1);
    const lai = await moHop();
    await act(async () => { fireEvent.click(within(lai).getByRole("button", { name: "Xoá đoạn chat" })); });
    await waitFor(() => expect(lichSu()).toEqual([])); expect(screen.queryByRole("dialog")).toBeNull();
  }, 20_000);
});
