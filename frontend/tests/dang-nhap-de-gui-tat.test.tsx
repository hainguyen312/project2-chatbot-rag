// @vitest-environment jsdom
/** Tắt cờ HUONG_DAN: khách thấy trang như trước, ô nhập khoá, không có nút mới. */
import { act, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { dongMay, dungMay, luong, oChat } from "./may-chat";
import ChatPage from "@/app/chat/page";

const fb = vi.hoisted(() => { delete process.env.NEXT_PUBLIC_HUONG_DAN; return { user: null as object | null }; });
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
vi.mock("@/hooks/useAuth", () => ({ useAuth: () => ({ user: fb.user, loading: false, configured: true, getIdToken: async () => null, signOut: async () => {} }) }));
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: () => null }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));
beforeEach(dungMay); afterEach(dongMay);

it("ô nhập và gợi ý khoá, không có nút đăng nhập dưới ô, đăng nhập xong không dời tiêu điểm", async () => {
  const { rerender } = render(<ChatPage />);
  expect(oChat().disabled).toBe(true); expect(oChat().placeholder).toBe("Đăng nhập (nút ở góc trên) để bắt đầu hỏi đáp");
  expect((screen.getByRole("button", { name: /Điều kiện để được kết hôn/ }) as HTMLButtonElement).disabled).toBe(true);
  expect(screen.queryByRole("button", { name: /^Đăng nhập để/ })).toBeNull(); expect(screen.queryByRole("dialog")).toBeNull();
  fb.user = { uid: "u1" };
  await act(async () => { rerender(<ChatPage />); });
  expect(oChat().disabled).toBe(false);
  expect(document.activeElement).toBe(document.body); expect(luong()).toEqual([]);
});
