// @vitest-environment jsdom
/** Tắt cờ rà soát trong chat: nút là liên kết tới /review. Tắt cờ Văn phòng 3D: menu tài khoản không có dòng đó. */
import { screen, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { bam, dongMay, dungMay, moChat, oChat } from "./may-chat";

vi.hoisted(() => { process.env.NEXT_PUBLIC_DRAFTING = "1"; delete process.env.NEXT_PUBLIC_REVIEW_IN_CHAT; process.env.NEXT_PUBLIC_OFFICE_3D = "0"; });
const user = { uid: "u1", displayName: "Người Thử" }, lay = async () => "tok";
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
vi.mock("@/hooks/useAuth", () => ({ useAuth: () => ({ user, loading: false, configured: true, getIdToken: lay, signOut: async () => {} }) }));
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: ({ profile }: { profile?: (ra: () => void) => React.ReactNode }) => (profile ? profile(() => {}) : null) }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));
beforeEach(dungMay);
afterEach(dongMay);

it("đã đăng nhập: nút là liên kết, menu không có Văn phòng 3D", async () => {
  await moChat();
  expect(within(oChat().closest("form")!).getByRole("link", { name: "Rà soát hợp đồng" }).getAttribute("href")).toBe("/review");
  await bam("Tài khoản của Người Thử");
  const m = within(screen.getByRole("group", { name: "Tùy chọn tài khoản" }));
  expect(m.getByRole("button", { name: "Bộ nhớ của tôi" })).toBeTruthy(); expect(m.queryByRole("link")).toBeNull();
});
