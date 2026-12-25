// @vitest-environment jsdom
/** Tắt cờ HUONG_DAN: người mới thấy đúng trang như trước, không có thẻ hay nút hướng dẫn, không ghi gì. */
import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { bam, dongMay, dungMay, luong, may, yen } from "./may-chat";
import ChatPage from "@/app/chat/page";

vi.hoisted(() => { delete process.env.NEXT_PUBLIC_HUONG_DAN; process.env.NEXT_PUBLIC_REVIEW_IN_CHAT = "1"; });
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
const token = vi.hoisted(() => async () => "tok");
vi.mock("@/hooks/useAuth", () => { const user = { uid: "u1" }; return { useAuth: () => ({ user, loading: false, configured: true, getIdToken: token, signOut: async () => {} }) }; });
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: () => null }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: ({ src }: { src: string }) => <i data-testid={src} />, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));
beforeEach(() => { dungMay(); may.soan = false; }); afterEach(dongMay);

it("người mới: màn hình cũ nguyên vẹn; gửi câu gợi ý xong cũng không có thẻ", async () => {
  render(<ChatPage />); await waitFor(() => expect(may.goi.some((g) => g.url === "/api/chats")).toBe(true)); await yen();
  const het = () => { expect(screen.queryByRole("region", { name: "Hướng dẫn lần đầu" })).toBeNull(); expect(screen.queryByRole("button", { name: "Xem hướng dẫn" })).toBeNull(); expect(document.body.textContent).toContain("Thông tin chỉ để tham khảo, không thay thế tư vấn của luật sư."); };
  het(); expect(screen.getAllByTestId("/lottie/hero-seal.json").length).toBeGreaterThan(0);
  for (const x of ["Hỏi bằng lời của bạn.", "Kéo thả hoặc bấm"]) expect(document.body.textContent).toContain(x);
  expect(screen.getByRole("list", { name: "Câu hỏi gợi ý" }).children.length).toBe(4);
  await bam(/Điều kiện để được kết hôn/); await waitFor(() => expect(luong().length).toBe(1)); await yen();
  het(); expect(localStorage.getItem("vnlaw-huong-dan")).toBeNull();
});
