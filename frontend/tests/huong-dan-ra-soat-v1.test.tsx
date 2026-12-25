// @vitest-environment jsdom
/** Cờ HUONG_DAN ở /review, REVIEW_V2 tắt: còn 2 bước. */
import { act, cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import ReviewPage from "@/app/review/page";

vi.hoisted(() => { process.env.NEXT_PUBLIC_HUONG_DAN = "1"; delete process.env.NEXT_PUBLIC_REVIEW_V2; });
const token = vi.hoisted(() => async () => "tok");
vi.mock("@/hooks/useAuth", () => { const user = { uid: "u1" }; return { useAuth: () => ({ user, loading: false, configured: true, getIdToken: token, signOut: async () => {} }) }; });
vi.mock("next/navigation", () => ({ useRouter: () => ({ push: () => {}, replace: () => {} }) }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
const ok = (d: unknown, status = 200) => new Response(JSON.stringify(d), { status });
const the = () => screen.queryByRole("region", { name: "Hướng dẫn lần đầu" });
const buoc = () => within(the()!).getAllByRole("listitem").map((x) => x.textContent);
let tra: (u: string) => Response = () => ok({});
beforeEach(() => {
  localStorage.clear(); sessionStorage.clear(); window.history.replaceState(null, "", "/review"); tra = () => ok({});
  vi.stubGlobal("matchMedia", () => ({ matches: true, addEventListener: () => {}, removeEventListener: () => {} }));
  vi.stubGlobal("fetch", vi.fn(async (u: RequestInfo | URL) => (String(u).includes("history") ? ok({ items: [] }) : tra(String(u)))));
  Element.prototype.scrollIntoView = () => {}; window.scrollTo = (() => {}) as typeof window.scrollTo;
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
const mo = async () => { render(<ReviewPage />); await act(async () => {}); };

it("không có bước chọn bên", async () => {
  await mo(); expect(within(the()!).getByRole("heading").textContent).toBe("Có 2 bước");
  expect(buoc()).toEqual(["Tải tệp Word hoặc PDF lên, hoặc dán nội dung.", "Đọc phần cần lưu ý, bấm vào căn cứ để tự kiểm."]);
});
