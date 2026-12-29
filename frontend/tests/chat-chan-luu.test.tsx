// @vitest-environment jsdom
/** Trình duyệt chặn lưu: chỉ đọc window.localStorage / sessionStorage cũng ném lỗi. Trang chat vẫn phải dựng được và hỏi được. */
import { screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { dongMay, dungMay, guiCau, luong, may, moChat, oChat } from "./may-chat";
import { getOrCreateAnonId } from "@/lib/anon-id";

const user = { uid: "u1" }, lay = async () => "tok";
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
vi.mock("@/hooks/useAuth", () => ({ useAuth: () => ({ user, loading: false, configured: true, getIdToken: lay, signOut: async () => {} }) }));
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: () => null }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));

const KHO = ["localStorage", "sessionStorage"] as const;
const goc = new Map(KHO.map((k) => [k, Object.getOwnPropertyDescriptor(window, k)!]));
beforeEach(() => {
  dungMay(); may.soan = false;
  for (const k of KHO) Object.defineProperty(window, k, { configurable: true, get() { throw new DOMException("Access is denied for this document.", "SecurityError"); } });
});
afterEach(async () => {
  for (const [k, d] of goc) Object.defineProperty(window, k, d);
  await dongMay();
});

it("trang chat dựng được và gửi được câu hỏi", async () => {
  expect(() => window.localStorage).toThrow(); expect(() => window.sessionStorage).toThrow();
  expect(getOrCreateAnonId()).toBe("");
  await moChat();
  expect(screen.getByRole("heading", { level: 2 }).textContent).toContain("Bạn đang gặp vấn đề pháp lý gì?");
  expect(oChat().placeholder).toBe("Gõ câu hỏi…");
  const raSoat = screen.getByRole("link", { name: "Rà soát hợp đồng" });      // nút trên ô chat, không còn ở đầu trang
  expect(raSoat.getAttribute("href")).toBe("/review"); expect(oChat().closest("form")!.contains(raSoat)).toBe(true);
  await guiCau("Điều kiện để được kết hôn là gì?");
  await waitFor(() => expect(document.body.textContent).toContain("Theo quy định thì được."));
  expect(luong()).toHaveLength(1);
});
