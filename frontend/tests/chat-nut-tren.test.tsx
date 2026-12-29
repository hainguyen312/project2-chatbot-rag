// @vitest-environment jsdom
/** Hai nút trên ô chat, liên kết "Trang rà soát" ở thanh bên và "Văn phòng 3D" trong menu tài khoản, trên trang chat thật. Máy chủ giả, dữ liệu giả. */
import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { bam, dongMay, dungMay, may, moChat, oChat } from "./may-chat";

const x = vi.hoisted(() => {
  process.env.NEXT_PUBLIC_DRAFTING = "1"; process.env.NEXT_PUBLIC_REVIEW_IN_CHAT = "1"; delete process.env.NEXT_PUBLIC_OFFICE_3D;
  return { user: null as object | null, stt: { recording: false, audioBlob: null as Blob | null } };
});
const lay = vi.hoisted(() => async () => "tok");
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
vi.mock("@/hooks/useAuth", () => ({ useAuth: () => ({ user: x.user, loading: false, configured: true, getIdToken: lay, signOut: async () => {} }) }));
vi.mock("@/hooks/useSTT", () => ({ useSTT: () => ({ ...x.stt, duration: 0, supported: true, startRecording: async () => {}, stopRecording: () => {}, cancelRecording: () => {}, clearBlob: () => {} }) }));
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: ({ profile }: { profile?: (ra: () => void) => React.ReactNode }) => (profile ? profile(() => {}) : null) }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));
vi.mock("@/components/chat/VoiceMessage", () => ({ VoiceMessage: () => null }));
vi.mock("@/components/chat/LiveWaveform", () => ({ LiveWaveform: () => null }));

const TEN = "Rà soát hợp đồng";
const oNhap = () => within(oChat()?.closest("form") ?? document.querySelector("form")!);
const nut = () => oNhap().getByRole("button", { name: TEN }) as HTMLButtonElement;
const tep = () => document.querySelector<HTMLInputElement>("input[type=file]")!;
const dauTrang = () => within(document.querySelector("header")!);
const chat = (id: string) => may.chats.set(id, { _id: id, title: "Đoạn giả", title_source: "user", pinned: false, messages: [{ role: "user", content: "Câu cũ" }], updated_at: "2026-12-24T09:00:00Z" });
const moMenu = async () => { await bam("Tài khoản của Người Thử"); return within(screen.getByRole("group", { name: "Tùy chọn tài khoản" })); };

beforeEach(() => {
  dungMay(); may.loai = [{ ma: "vay", ten: "hợp đồng vay tiền", mo_ta: "Dùng khi sắp giao tiền." }];
  x.user = { uid: "u1", displayName: "Người Thử" }; x.stt = { recording: false, audioBlob: null };
});
afterEach(dongMay);

describe("nút Rà soát hợp đồng", () => {
  it("đứng ngay sau Soạn văn bản, cùng kiểu; bấm mở ô chọn tệp, chọn xong chưa gọi API", async () => {
    await moChat();
    const soan = await waitFor(() => oNhap().getByRole("button", { name: "Soạn văn bản" }));
    expect(soan.nextElementSibling).toBe(nut()); expect(nut().className).toBe(soan.className);
    const mo = vi.spyOn(tep(), "click").mockImplementation(() => {}), truoc = may.goi.length;
    await bam(TEN);
    expect(mo).toHaveBeenCalledTimes(1);
    fireEvent.change(tep(), { target: { files: [new File(["giả"], "thue-nha.txt", { type: "text/plain" })] } });
    await waitFor(() => expect(document.body.textContent).toContain("thue-nha.txt"));
    expect(may.goi.length).toBe(truoc);
    expect((screen.getByRole("button", { name: "Gửi câu hỏi" }) as HTMLButtonElement).disabled).toBe(false);
  });
  it("người không được soạn vẫn thấy nút", async () => {
    may.soan = false; await moChat();
    expect(nut().disabled).toBe(false); expect(screen.queryByRole("button", { name: "Soạn văn bản" })).toBeNull();
  });
  it("chưa đăng nhập: là liên kết tới /review, không có menu tài khoản và không có lối Văn phòng 3D", async () => {
    x.user = null; may.soan = false;
    const { default: P } = await import("@/app/chat/page"), { render } = await import("@testing-library/react");
    await act(async () => { render(<P />); });
    expect(oNhap().getByRole("link", { name: TEN }).getAttribute("href")).toBe("/review");
    expect(oNhap().queryByRole("button", { name: TEN })).toBeNull();
    expect(screen.queryByRole("link", { name: "Văn phòng 3D" })).toBeNull();
    expect(screen.getAllByRole("link", { name: "Trang rà soát" })[0].getAttribute("href")).toBe("/review");
  });
  it.each([["đang ghi âm", { recording: true, audioBlob: null }], ["có bản ghi chờ gửi", { recording: false, audioBlob: new Blob(["x"]) }]])("%s thì khoá", async (_t, stt) => {
    x.stt = stt;
    const { default: P } = await import("@/app/chat/page"), { render } = await import("@testing-library/react");
    await act(async () => { render(<P />); });
    expect((oNhap().getByRole("button", { name: TEN }) as HTMLButtonElement).disabled).toBe(true);
  });
  it("đang gửi thì khoá, gửi xong thì mở lại", async () => {
    await moChat();
    const goc = globalThis.fetch;
    let tha = () => {};
    vi.stubGlobal("fetch", vi.fn(async (u: RequestInfo | URL, i?: RequestInit) => { if (String(u) === "/api/stream") await new Promise<void>((r) => { tha = r; }); return goc(u, i); }));
    fireEvent.change(oChat(), { target: { value: "Điều kiện kết hôn?" } });
    await act(async () => { fireEvent.submit(oChat().closest("form")!); });
    await waitFor(() => expect(nut().disabled).toBe(true));
    await waitFor(() => expect(vi.mocked(fetch).mock.calls.some(([u]) => String(u) === "/api/stream")).toBe(true));
    await act(async () => { tha(); });
    await waitFor(() => expect(nut().disabled).toBe(false));
  });
});

describe("thanh bên và đầu trang", () => {
  it("Trang rà soát đứng ngay sau Lịch sử soạn thảo: thanh bên mở, thu gọn, điện thoại; đầu trang chỉ còn nút đổi nền", async () => {
    await moChat();
    const sauLichSu = async (n: number) => {
      const xs = await waitFor(() => { const a = screen.getAllByRole("link", { name: "Trang rà soát" }); expect(a).toHaveLength(n); return a; });
      for (const a of xs) { expect(a.getAttribute("href")).toBe("/review"); expect(a.previousElementSibling?.getAttribute("href")).toBe("/documents"); }
    };
    await sauLichSu(1);
    await bam("Mở danh sách đoạn chat"); await sauLichSu(2); await bam("Đóng danh sách đoạn chat");
    await bam("Thu gọn thanh bên"); await sauLichSu(1);
    expect(dauTrang().queryAllByRole("link")).toEqual([]);
    expect(dauTrang().getAllByRole("button").map((b) => b.getAttribute("aria-label"))).toEqual(["Mở danh sách đoạn chat", expect.stringContaining("Chuyển sang nền")]);
  });
});

describe("Văn phòng 3D trong menu tài khoản", () => {
  it("đứng giữa Bộ nhớ của tôi và Đăng xuất, là liên kết thật; không mở đoạn chat thì live=1; bấm xong đóng menu", async () => {
    await moChat();
    const m = await moMenu();
    expect([...screen.getByRole("group", { name: "Tùy chọn tài khoản" }).children].map((e) => e.textContent!.trim())).toEqual(["Bộ nhớ của tôi", "Văn phòng 3D", "", "Đăng xuất"]);
    const a = m.getByRole("link", { name: "Văn phòng 3D" });
    expect(a.tagName).toBe("A"); expect(a.getAttribute("href")).toBe("/office?live=1"); expect(a.className).toBe(m.getByRole("button", { name: "Bộ nhớ của tôi" }).className);
    a.addEventListener("click", (e) => e.preventDefault());
    await act(async () => { fireEvent.click(a); });
    expect(screen.queryByRole("group", { name: "Tùy chọn tài khoản" })).toBeNull();
  });
  it("đang mở đoạn chat thì kèm mã; đúng cả khi thu gọn thanh bên", async () => {
    chat("c1"); await moChat(); await screen.findByText("Câu cũ");
    await bam("Thu gọn thanh bên");
    expect((await moMenu()).getByRole("link", { name: "Văn phòng 3D" }).getAttribute("href")).toBe("/office?chat=c1");
  });
});
