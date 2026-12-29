// @vitest-environment jsdom
/** Khung trang cao theo vùng nhìn thấy (dvh). jsdom không tính bố cục nên ở đây chỉ giữ các điều kiện; bố cục đo trên Chrome, thanh công cụ iOS phải thử máy thật. */
import { readFileSync } from "node:fs";
import { screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { dongMay, dungMay, may, moChat } from "./may-chat";

vi.hoisted(() => { process.env.NEXT_PUBLIC_DRAFTING = "1"; });
const user = { uid: "u1" }, lay = async () => "tok";
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
vi.mock("@/hooks/useAuth", () => ({ useAuth: () => ({ user, loading: false, configured: true, getIdToken: lay, signOut: async () => {} }) }));
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: () => null }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));
beforeEach(dungMay);
afterEach(dongMay);

it.each(["chat", "review", "documents"])("/%s không dùng chiều cao 100vh", (t) => {
  expect(readFileSync(`src/app/${t}/page.tsx`, "utf8")).not.toMatch(/\bh-screen\b|["\s(]100vh/);
});
it.each([["được soạn", true], ["không được soạn", false]])("khung tin nhắn, người %s: giữ chữ ẩn ở trong và cuộn hết không kéo theo trang", async (_t, soan) => {
  may.soan = soan;
  may.chats.set("c1", { _id: "c1", title: "Đoạn giả", title_source: "user", pinned: false, messages: [{ role: "user", content: "Câu cũ" }], updated_at: "2026-12-24T09:00:00Z" });
  await moChat();
  const khung = (await screen.findByText("Câu cũ")).closest(".overflow-y-auto")!;
  expect([...khung.classList]).toEqual(expect.arrayContaining(["relative", "overscroll-contain"]));
  expect([...screen.getByRole("navigation", { name: "Các đoạn chat" }).classList]).toContain("overscroll-contain");
});
it("/review: khung cuộn giữ chữ ẩn của thẻ kết quả ở trong", () => {
  expect(readFileSync("src/app/review/page.tsx", "utf8")).toMatch(/<main className="relative [^"]*overflow-y-auto/);
});
