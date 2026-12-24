// @vitest-environment jsdom
/** Báo lỗi của trang chat phải thấy được trên điện thoại, với mọi người dùng, kể cả người không được soạn văn bản. */
import { act, fireEvent, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { dongMay, dungMay, guiCau, luong, may, moChat, oChat, yen } from "./may-chat";

const user = { uid: "u1" }, lay = async () => "tok";
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
vi.mock("@/hooks/useAuth", () => ({ useAuth: () => ({ user, loading: false, configured: true, getIdToken: lay, signOut: async () => {} }) }));
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: () => null }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));

const bao = () => document.querySelector<HTMLElement>("form [role=alert]");
beforeEach(() => { dungMay(); may.soan = false; });                       // cờ soạn thảo tắt: người dùng thường
afterEach(dongMay);

describe("báo lỗi ngay trên ô chat", () => {
  it("lỗi khi gửi hiện trên ô chat, gửi lại được thì hết", async () => {
    await moChat();
    expect(bao()).toBeNull();
    await guiCau("vay tiền lãi bao nhiêu là quá cao");
    may.hong = true;
    await guiCau("còn phí phạt thì sao");
    expect(bao()!.textContent).toMatch(/^Không lưu được tin nhắn/);
    expect(luong()).toHaveLength(1);
    may.hong = false;
    await guiCau("còn phí phạt thì sao");
    expect(luong()).toHaveLength(2);
    expect(bao()).toBeNull();
  });

  it("thanh bên đang mở: máy tính chỉ hiện ở thanh bên, điện thoại hiện trên ô chat; thu thanh bên thì hiện ở mọi cỡ màn hình", async () => {
    await moChat();
    await guiCau("câu một"); may.hong = true; await guiCau("câu hai");
    expect(bao()!.className).toContain("md:hidden");
    await act(async () => { fireEvent.click(screen.getAllByRole("button", { name: /Thu gọn/ })[0]); });
    await yen();
    expect(bao()!.className).not.toContain("md:hidden");
    expect(oChat()).toBeTruthy();
  });
});
