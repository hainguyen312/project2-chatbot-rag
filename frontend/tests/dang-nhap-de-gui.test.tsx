// @vitest-environment jsdom
/** Cờ HUONG_DAN: khách gõ câu hỏi trước, đăng nhập sau. Trang chat và AuthProvider thật, firebase/auth và máy chủ giả. */
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { dongMay, dungMay, luong, may, oChat } from "./may-chat";
import ChatPage from "@/app/chat/page";
import { AuthProvider } from "@/hooks/useAuth";

const fb = vi.hoisted(() => { process.env.NEXT_PUBLIC_HUONG_DAN = "1"; return { doi: null as ((u: object | null) => void) | null, email: vi.fn(), dangKy: vi.fn(), google: vi.fn() }; });
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
vi.mock("@/lib/firebase", () => ({ getFirebaseAuth: () => ({}), isFirebaseConfigured: () => true }));
vi.mock("firebase/auth", () => ({
  GoogleAuthProvider: class {}, onAuthStateChanged: (_: unknown, f: (u: object | null) => void) => { fb.doi = f; return () => {}; },
  signInWithEmailAndPassword: fb.email, createUserWithEmailAndPassword: fb.dangKy, signInWithPopup: fb.google, signOut: vi.fn(),
}));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));

const CAU = "Công ty nợ lương 2 tháng thì tôi làm gì?";
const AN = { uid: "u1", email: "an@example.com", getIdToken: async () => "tok" };
const hop = () => screen.queryByRole("dialog");
const nut = () => screen.queryByRole("button", { name: /^Đăng nhập để/ });
const nutGui = () => screen.getByRole("button", { name: "Gửi câu hỏi" }) as HTMLButtonElement;
const bam = (ten: string | RegExp) => act(async () => { fireEvent.click(screen.getByRole("button", { name: ten })); });
const go = (v: string) => fireEvent.change(oChat(), { target: { value: v } });
const enter = () => act(async () => { fireEvent.keyDown(oChat(), { key: "Enter" }); });
const doi = (u: object | null) => act(async () => { fb.doi!(u); });
const moTrang = () => render(<AuthProvider><ChatPage /></AuthProvider>);
const moKhach = async () => { moTrang(); await doi(null); };

beforeEach(() => {
  dungMay(); may.soan = false; window.history.replaceState(null, "", "/chat");
  for (const f of [fb.email, fb.dangKy, fb.google]) f.mockReset().mockImplementation(async () => { fb.doi!(AN); });
});
afterEach(dongMay);

describe("khách chưa đăng nhập", () => {
  it("gõ được, nút gửi khoá, chữ trên nút theo ô nhập", async () => {
    await moKhach();
    expect(oChat().disabled).toBe(false); expect(oChat().placeholder).toBe("Gõ câu hỏi…");
    expect(nut()!.textContent).toBe("Đăng nhập để bắt đầu hỏi");
    expect(document.body.textContent).not.toContain("Câu bạn viết vẫn còn");
    go(CAU);
    expect(nut()!.textContent).toBe("Đăng nhập để gửi câu này"); expect(nutGui().disabled).toBe(true);
    expect(document.body.textContent).toContain("Câu bạn viết vẫn còn trong ô sau khi đăng nhập.");
  });

  it("Enter mở hộp chứ không gửi; Esc trả về ô nhập; ô trống thì dùng câu chung", async () => {
    await moKhach(); go(CAU); oChat().focus(); await enter();
    expect(screen.getByRole("dialog", { name: "Đăng nhập để hỏi" }).textContent).toContain("Câu hỏi của bạn vẫn còn trong ô. Đăng nhập xong, bấm nút gửi là được.");
    await act(async () => { fireEvent.keyDown(document.activeElement!, { key: "Escape" }); });
    expect(hop()).toBeNull(); expect(document.activeElement).toBe(oChat()); expect(oChat().value).toBe(CAU);
    go(""); await enter();
    expect(screen.getByRole("dialog", { name: "Đăng nhập để hỏi" }).textContent).toContain("Bạn cần đăng nhập để hỏi và xem lại những gì đã lưu.");
    expect(luong()).toEqual([]); expect(may.chats.size).toBe(0);
  });

  it("câu gợi ý điền vào ô, không gửi", async () => {
    await moKhach(); await bam(/Điều kiện để được kết hôn/);
    expect(oChat().value).toBe("Điều kiện để được kết hôn là gì?"); expect(document.activeElement).toBe(oChat());
    expect(hop()).toBeNull(); expect(luong()).toEqual([]);
  });

  it("đang tải trạng thái đăng nhập: không hiện nút, Enter và gợi ý không gửi, không mở hộp", async () => {
    moTrang(); go(CAU);
    expect(nut()).toBeNull(); expect(nutGui().disabled).toBe(true);
    await enter(); await bam(/Điều kiện để được kết hôn/);
    expect(hop()).toBeNull(); expect(luong()).toEqual([]);
  });
});

describe("đăng nhập xong: chữ còn nguyên, tiêu điểm về ô nhập, không tự gửi", () => {
  const cach = {
    Google: async () => { await bam("Tiếp tục với Google"); },
    email: async () => { await dienGui(); expect(fb.email).toHaveBeenCalledTimes(1); },
    "đăng ký mới": async () => { await bam("Đăng ký"); await dienGui(); expect(fb.dangKy).toHaveBeenCalledTimes(1); },
  };
  async function dienGui() {
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "an@example.com" } });
    fireEvent.change(screen.getByLabelText(/^Mật khẩu/), { target: { value: "matkhau1" } });
    await act(async () => { fireEvent.submit(screen.getByLabelText("Email").closest("form")!); });
  }
  const moTu = { "nút dưới ô nhập": /^Đăng nhập để gửi/, "nút ở góc trên": "Đăng nhập" };
  it.each(Object.entries(moTu).flatMap(([n, t]) => Object.entries(cach).map(([c, f]) => [n, c, t, f] as const)))("%s, %s", async (_n, _c, ten, dangNhap) => {
    window.history.replaceState(null, "", `/chat?q=${encodeURIComponent(CAU)}`);
    await moKhach(); expect(oChat().value).toBe(CAU);
    await bam(ten); expect(hop()).toBeTruthy();
    await dangNhap();
    await waitFor(() => expect(may.goi.some((g) => g.url === "/api/chats")).toBe(true));
    expect(hop()).toBeNull(); expect(nut()).toBeNull();
    expect(oChat().value).toBe(CAU); expect(document.activeElement).toBe(oChat()); expect(oChat().selectionStart).toBe(CAU.length);
    expect(luong()).toEqual([]); expect(may.chats.size).toBe(0);
    await waitFor(() => expect(nutGui().disabled).toBe(false));
    await act(async () => { fireEvent.submit(oChat().closest("form")!); });
    await waitFor(() => expect(luong()).toHaveLength(1));
  });
  it("mở trang khi đã đăng nhập sẵn: không cướp tiêu điểm", async () => {
    moTrang(); await doi(AN);
    expect(document.activeElement).toBe(document.body);
  });
});

it("hồ sơ Google và đăng xuất nằm ở thanh bên, ảnh lỗi dùng chữ đầu của tên", async () => {
  const photoURL = "https://lh3.googleusercontent.com/avatar-test";
  moTrang();
  await doi({ ...AN, displayName: "Minh An", providerData: [{ providerId: "google.com", photoURL }] });
  const profile = screen.getByRole("button", { name: /Tài khoản của Minh An/ });
  const sidebar = screen.getByRole("complementary", { name: "Thanh bên" });
  expect(sidebar.contains(profile)).toBe(true);
  expect(screen.queryByRole("button", { name: "Đăng xuất" })).toBeNull();
  fireEvent.click(profile);
  expect(screen.getByRole("button", { name: "Bộ nhớ của tôi" })).toBeTruthy();
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(sidebar.contains(screen.getByRole("button", { name: "Đăng xuất" }))).toBe(true);
  fireEvent.keyDown(profile, { key: "Escape" });
  expect(screen.queryByRole("button", { name: "Bộ nhớ của tôi" })).toBeNull();
  const img = profile.querySelector("img")!;
  expect(img.src).toBe(photoURL);
  fireEvent.error(img);
  expect(profile.querySelector("img")).toBeNull();
  expect(profile.firstElementChild?.textContent).toBe("A");
  await doi(null);
  expect(screen.queryByRole("button", { name: /Tài khoản của Minh An/ })).toBeNull();
});
