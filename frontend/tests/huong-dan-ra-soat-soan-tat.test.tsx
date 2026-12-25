// @vitest-environment jsdom
/** Tắt cờ HUONG_DAN: /review và phần soạn văn bản như trước, không có thẻ, không ghi gì. */
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { bam as bamChat, dongMay, dungCanh, dungMay, may, moChat } from "./may-chat";
import ReviewPage from "@/app/review/page";

vi.hoisted(() => { delete process.env.NEXT_PUBLIC_HUONG_DAN; process.env.NEXT_PUBLIC_REVIEW_V2 = "1"; process.env.NEXT_PUBLIC_DRAFTING = "1"; });
const token = vi.hoisted(() => async () => "tok");
vi.mock("@/hooks/useAuth", () => { const user = { uid: "u1" }; return { useAuth: () => ({ user, loading: false, configured: true, getIdToken: token, signOut: async () => {} }) }; });
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: () => null }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));
vi.mock("next/navigation", () => ({ useRouter: () => ({ push: () => {}, replace: () => {} }) }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
const KHOA = "vnlaw-huong-dan", MO_TA = "Tải lên hợp đồng mua bán, thuê nhà", ok = (d: unknown, status = 200) => new Response(JSON.stringify(d), { status });
const the = () => screen.queryByRole("region", { name: "Hướng dẫn lần đầu" });
let tra: (u: string) => Response = () => ok({});
beforeEach(() => {
  localStorage.clear(); sessionStorage.clear(); window.history.replaceState(null, "", "/review"); tra = () => ok({});
  vi.stubGlobal("matchMedia", () => ({ matches: true, addEventListener: () => {}, removeEventListener: () => {} }));
  vi.stubGlobal("fetch", vi.fn(async (u: RequestInfo | URL) => (String(u).includes("history") ? ok({ items: [] }) : tra(String(u)))));
  Element.prototype.scrollIntoView = () => {}; window.scrollTo = (() => {}) as typeof window.scrollTo;
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
const mo = async () => { render(<ReviewPage />); await act(async () => {}); };
const bam = (ten: string | RegExp) => act(async () => { fireEvent.click(screen.getByRole("button", { name: ten })); });
const phanTich = async () => { fireEvent.click(screen.getByRole("tab", { name: "Dán nội dung" })); fireEvent.change(document.querySelector("textarea")!, { target: { value: "Nội dung giả ".repeat(30) } }); await bam("Phân tích văn bản"); };

it("/review: đoạn mô tả cũ, không thẻ, không nút; bấm phân tích không ghi gì", async () => {
  await mo(); const het = () => { expect(the()).toBeNull(); expect(screen.queryByRole("button", { name: "Xem hướng dẫn" })).toBeNull(); expect(document.body.textContent).toContain(MO_TA); };
  het(); tra = () => ok({ detail: "Hỏng." }, 400); await phanTich(); await waitFor(() => expect(screen.getByRole("alert")).toBeTruthy());
  het(); expect(localStorage.getItem(KHOA)).toBeNull();
});

it("soạn văn bản: mở thẻ điền rồi tạo xong đều không có gì thêm", async () => {
  dungMay(); may.loai = []; await dungCanh({ the: "vay", van_ban: false, vai: "x" }); await moChat();
  const tao = await screen.findByRole("button", { name: "Tạo văn bản" }), form = tao.closest("form")!; expect(the()).toBeNull(); expect(form.style.scrollMarginTop).toBe("");
  await bamChat("Tạo văn bản"); await screen.findByRole("button", { name: "Xem văn bản" }); expect(the()).toBeNull(); expect(localStorage.getItem(KHOA)).toBeNull();
  await dongMay();
});
