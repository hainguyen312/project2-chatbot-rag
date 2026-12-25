// @vitest-environment jsdom
/** Hộp đăng nhập với AuthProvider thật, chỉ firebase/auth là giả: bàn phím, tiêu điểm, tên cho trình đọc màn hình, câu lỗi, đăng xuất. */
import { act, cleanup, fireEvent, render, renderHook, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AuthButton } from "@/components/auth/AuthButton";
import { AuthProvider, useAuth } from "@/hooks/useAuth";
import { loiDangNhap } from "@/lib/loi-dang-nhap";

const fb = vi.hoisted(() => ({ doi: null as ((u: object | null) => void) | null, email: vi.fn(), dangKy: vi.fn(), google: vi.fn(), ra: vi.fn() }));
vi.mock("@/lib/firebase", () => ({ getFirebaseAuth: () => ({}), isFirebaseConfigured: () => true }));
vi.mock("firebase/auth", () => ({
  GoogleAuthProvider: class {}, onAuthStateChanged: (_: unknown, f: (u: object | null) => void) => { fb.doi = f; return () => {}; },
  signInWithEmailAndPassword: fb.email, createUserWithEmailAndPassword: fb.dangKy, signInWithPopup: fb.google, signOut: fb.ra,
}));

const loi = (code: string) => Object.assign(new Error(`Firebase: Error (${code}).`), { code });
const hop = () => screen.queryByRole("dialog");
const phim = (key: string, them = {}) => act(async () => { fireEvent.keyDown(document.activeElement ?? document.body, { key, ...them }); });
const nutMo = () => screen.getByRole("button", { name: "Đăng nhập" });
async function mo() {
  render(<AuthProvider><AuthButton /></AuthProvider>);
  await act(async () => { fb.doi!(null); });
  await act(async () => { fireEvent.click(nutMo()); });
}
function dien(email = "an@example.com", mk = "matkhau1") {
  fireEvent.change(screen.getByLabelText("Email"), { target: { value: email } });
  fireEvent.change(screen.getByLabelText("Mật khẩu (ít nhất 6 ký tự)"), { target: { value: mk } });
}
const gui = () => act(async () => { fireEvent.submit(screen.getByLabelText("Email").closest("form")!); });

beforeEach(() => {
  for (const f of [fb.email, fb.dangKy, fb.google, fb.ra]) f.mockReset().mockResolvedValue({});
  vi.stubGlobal("fetch", vi.fn(async () => new Response("{}")));
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });

describe("hộp đăng nhập", () => {
  it("có tên, nút Đóng, nhãn thật, câu giải thích và autocomplete theo từng chế độ", async () => {
    await mo();
    expect(screen.getByRole("dialog", { name: "Đăng nhập" }).getAttribute("aria-modal")).toBe("true");
    expect(screen.getByRole("button", { name: "Đóng" })).toBeTruthy();
    expect(hop()!.textContent).toContain("Bạn cần đăng nhập để hỏi. Các đoạn chat được lưu trong tài khoản của bạn.");
    const mk = screen.getByLabelText("Mật khẩu (ít nhất 6 ký tự)");
    expect(mk.getAttribute("autocomplete")).toBe("current-password");
    fireEvent.click(screen.getByRole("button", { name: "Đăng ký" }));
    expect(screen.getByRole("dialog", { name: "Tạo tài khoản" })).toBeTruthy();
    expect(mk.getAttribute("autocomplete")).toBe("new-password");
    dien(); await gui();
    expect(fb.dangKy).toHaveBeenCalledWith({}, "an@example.com", "matkhau1");
    expect(fb.email).not.toHaveBeenCalled();
  });

  it("mở thì tiêu điểm vào hộp; Esc và nút Đóng trả tiêu điểm về nút đã mở", async () => {
    await mo();
    expect(document.activeElement).toBe(screen.getByRole("heading", { name: "Đăng nhập" }));
    await phim("Escape");
    expect(hop()).toBeNull(); expect(document.activeElement).toBe(nutMo());
    await act(async () => { fireEvent.click(nutMo()); });
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Đóng" })); });
    expect(hop()).toBeNull(); expect(document.activeElement).toBe(nutMo());
  });

  it("Tab đi vòng trong hộp, kể cả khi tiêu điểm đã rơi ra ngoài", async () => {
    await mo();
    const dau = screen.getByRole("button", { name: "Đóng" }), cuoi = screen.getByRole("button", { name: "Đăng ký" });
    await phim("Tab", { shiftKey: true }); expect(document.activeElement).toBe(cuoi);
    await phim("Tab"); expect(document.activeElement).toBe(dau);
    await phim("Tab", { shiftKey: true }); expect(document.activeElement).toBe(cuoi);
    (document.activeElement as HTMLElement).blur(); expect(document.activeElement).toBe(document.body);
    await phim("Tab"); expect(document.activeElement).toBe(dau);
  });

  it("đang gửi thì Esc không đóng, không gửi lần hai; lỗi hiện ra rồi thì Esc đóng được", async () => {
    let hong!: (e: Error) => void;
    fb.google.mockImplementation(() => new Promise((_, r) => { hong = r; }));
    await mo();
    const g = screen.getByRole("button", { name: "Tiếp tục với Google" });
    g.focus();
    await act(async () => { fireEvent.click(g); });
    await phim("Escape"); expect(hop()).toBeTruthy();
    await act(async () => { fireEvent.click(g); });
    dien(); await gui();
    expect(fb.google).toHaveBeenCalledTimes(1); expect(fb.email).not.toHaveBeenCalled();
    await act(async () => { hong(loi("auth/popup-blocked")); });
    expect(screen.getByRole("alert").textContent).toContain("Trình duyệt đang chặn cửa sổ đăng nhập Google");
    expect(document.activeElement).toBe(g);
    await phim("Escape"); expect(hop()).toBeNull();
  });

  it("đăng nhập được thì hộp đóng", async () => {
    await mo(); dien(); await gui();
    expect(fb.email).toHaveBeenCalledWith({}, "an@example.com", "matkhau1");
    await waitFor(() => expect(hop()).toBeNull());
  });
});

describe("câu lỗi", () => {
  it.each([
    ["auth/invalid-credential", "Sai email hoặc mật khẩu."],
    ["auth/email-already-in-use", "Email đã được dùng."],
    ["auth/popup-blocked", "Trình duyệt đang chặn cửa sổ đăng nhập Google. Bạn cho phép mở cửa sổ rồi thử lại, hoặc dùng email."],
    ["auth/network-request-failed", "Không có kết nối mạng. Bạn kiểm tra mạng rồi thử lại nhé."],
    ["auth/too-many-requests", "Bạn đã thử quá nhiều lần. Chờ vài phút rồi thử lại nhé."],
    ["auth/invalid-email", "Email không hợp lệ. Bạn kiểm tra lại nhé."],
    ["auth/internal-error", "Chưa đăng nhập được, bạn thử lại nhé."],
  ])("%s", (ma, cau) => {
    expect(loiDangNhap(loi(ma))).toBe(cau);
    expect(loiDangNhap(new Error(`Firebase: Error (${ma}).`))).toBe(cau);
  });
  it.each([[undefined], [null], ["lạ"], [new Error("Something went wrong")]])("lỗi lạ %s: không lộ tiếng Anh", (e) => {
    expect(loiDangNhap(e)).toBe("Chưa đăng nhập được, bạn thử lại nhé.");
  });
});

it("trình duyệt chặn lưu: đăng nhập rồi đăng xuất không ném lỗi, không gọi nhận dữ liệu ẩn danh", async () => {
  const canhBao = vi.spyOn(console, "warn").mockImplementation(() => {});
  const goc = Object.getOwnPropertyDescriptor(window, "localStorage")!;
  Object.defineProperty(window, "localStorage", { configurable: true, get() { throw new DOMException("denied", "SecurityError"); } });
  try {
    const { result: auth } = renderHook(() => useAuth(), { wrapper: AuthProvider });
    await act(async () => { fb.doi!({ uid: "u1", getIdToken: async () => "tok" }); });
    expect(auth.current.user?.uid).toBe("u1");
    expect(vi.mocked(fetch).mock.calls.filter(([u]) => String(u).includes("claim_anonymous"))).toEqual([]);
    await act(async () => { await expect(auth.current.signOut()).resolves.toBeUndefined(); });
    expect(fb.ra).toHaveBeenCalledTimes(1);
  } finally { Object.defineProperty(window, "localStorage", goc); canhBao.mockRestore(); }
});
