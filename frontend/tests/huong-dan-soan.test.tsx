// @vitest-environment jsdom
/** Cờ HUONG_DAN: hướng dẫn lần đầu soạn văn bản (thẻ trên thẻ điền) và lời nhắc tải Word sau khi tạo xong. Máy chủ giả, dữ liệu giả. */
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { bam, dongMay, dungCanh, dungMay, may, moChat, yen } from "./may-chat";
import { KHOA_DA_XEM } from "@/lib/huong-dan";

vi.hoisted(() => { process.env.NEXT_PUBLIC_HUONG_DAN = "1"; process.env.NEXT_PUBLIC_DRAFTING = "1"; });
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
const token = vi.hoisted(() => async () => "tok");
vi.mock("@/hooks/useAuth", () => { const user = { uid: "u1" }; return { useAuth: () => ({ user, loading: false, configured: true, getIdToken: token, signOut: async () => {} }) }; });
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: () => null }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));

const LOAI = [{ ma: "vay", ten: "hợp đồng vay tiền", mo_ta: "x" }, { ma: "xac_nhan_no", ten: "giấy xác nhận nợ", mo_ta: "y" }];
const MA = "11111111-2222-4333-8444-555555555555", MAT = "Hệ thống không lưu nội dung, chỉ ghi loại văn bản và thời điểm tạo. Đóng tab khi chưa có file Word là mất.", GIU = "Nhớ giữ file Word vừa tải về";
const the = () => screen.queryAllByRole("region", { name: "Hướng dẫn lần đầu" });
const tieuDe = () => the().map((t) => within(t).getByRole("heading").textContent);
const form = () => document.getElementById(`draft-${MA}`)!;
const daXem = () => JSON.parse(localStorage.getItem(KHOA_DA_XEM) ?? "{}");
const taoXong = async () => { await screen.findByRole("button", { name: "Tạo văn bản" }); await bam("Tạo văn bản"); await screen.findByRole("button", { name: "Xem văn bản" }); };
const dongTrang = async () => { cleanup(); await (await import("@/store/chat-store")).chatActions.setUserId(null); (await import("@/lib/draft-luu")).quenTinhTrang(null); may.goi = []; };
const taiLai = async () => { await dongTrang(); await moChat(); };
/** Máy chủ bật lưu văn bản vào tài khoản. */
function batLuu() {
  const cu = globalThis.fetch, dong_y = { phien_ban: 1, tieu_de: "T", doan: ["d"], dong_y: "Có", khong: "Không" };
  vi.stubGlobal("fetch", vi.fn(async (u: RequestInfo | URL, i?: RequestInit) => { const r = await cu(u, i); return String(u) === "/api/drafting/storage" ? new Response(JSON.stringify({ ...(await r.json()), ghi_duoc: true, dong_y }), { status: 200 }) : r; }));
}

beforeEach(() => { dungMay(); may.loai = LOAI; localStorage.setItem(KHOA_DA_XEM, '{"hoi":1}'); });
afterEach(dongMay);

describe("thẻ trên thẻ điền", () => {
  it("đã xem phần hỏi vẫn hiện: nằm ngay trên thẻ điền, đúng chữ, không lấy tiêu điểm", async () => {
    await dungCanh({ the: "vay", van_ban: false, vai: "x" }); await moChat();
    expect(tieuDe()).toEqual(["Có 3 bước"]);
    expect(within(the()[0]).getAllByRole("listitem").map((x) => x.textContent)).toEqual(["Điền các ô có dấu *.", "Bấm “Tạo văn bản” để xem trước. Sai thì bấm “Sửa thông tin”.", "File Word tự tải về máy. In ra, hai bên đọc lại rồi ký."]);
    expect(the()[0].textContent).toContain(MAT);
    expect(the()[0].nextElementSibling).toBe(form()); expect(the()[0].contains(document.activeElement)).toBe(false);
    expect(form().style.scrollMarginTop).toMatch(/px$/);                                  // cuộn tới thẻ điền vẫn thấy hướng dẫn
  });

  it("Đã hiểu: ẩn, trả lề cuộn, tiêu điểm về thẻ điền; tải lại không hiện nữa", async () => {
    await dungCanh({ the: "vay", van_ban: false, vai: "x" }); await moChat(); await bam("Đã hiểu");
    expect(the()).toEqual([]); expect(form().style.scrollMarginTop).toBe(""); expect(document.activeElement).toBe(form());
    expect(daXem()).toEqual({ hoi: 1, soan: 1 });
    await taiLai(); expect(form()).toBeTruthy(); expect(the()).toEqual([]);
  });

  it("đang bật lưu thì không nói đóng tab là mất, và không có lời nhắc sau khi tạo", async () => {
    batLuu(); await dungCanh({ the: "vay", van_ban: false, vai: "x" }); await moChat();
    await waitFor(() => expect(tieuDe()).toEqual(["Có 3 bước"])); await waitFor(() => expect(the()[0].textContent).not.toContain("Đóng tab"));
    await taoXong(); expect(the()).toEqual([]); expect(document.body.textContent).not.toContain(GIU); expect(daXem()).toEqual({ hoi: 1, soan: 1 });
  });

  it("chọn loại ở nút Soạn văn bản cũng thấy", async () => {
    await moChat(); await bam(/Soạn văn bản/); await bam(/Giấy xác nhận nợ/); await waitFor(() => expect(tieuDe()).toEqual(["Có 3 bước"]));
  });

  it("tài khoản không được soạn: không có gì, 'Xem hướng dẫn' mở bước 1", async () => {
    may.soan = false; await dungCanh({ the: "vay", van_ban: false, vai: "x" }); await moChat(); await yen();
    expect(the()).toEqual([]); await bam("Xem hướng dẫn"); expect(tieuDe()).toEqual(["Chọn một câu để hỏi thử, hoặc gõ câu của bạn"]);
  });

  it("đoạn chat có an_toan: không có thẻ nào, kể cả sau khi tạo xong", async () => {
    await dungCanh({ the: "vay", van_ban: false, vai: "x" }, "u1", [{ role: "user", content: "x" }, { role: "assistant", content: "Bạn gọi 113 nhé.", an_toan: { loai: "bao_luc" } }]); await moChat();
    expect(form()).toBeTruthy(); expect(the()).toEqual([]); expect(screen.queryByRole("button", { name: "Xem hướng dẫn" })).toBeNull();
    await taoXong(); expect(the()).toEqual([]); expect(daXem()).toEqual({ hoi: 1 });
  });

  it("'Xem hướng dẫn' khi thẻ điền chưa xong: mở lại thẻ này, tiêu điểm vào tiêu đề, không mở bước 1", async () => {
    localStorage.setItem(KHOA_DA_XEM, '{"hoi":1,"soan":1}'); await dungCanh({ the: "vay", van_ban: false, vai: "x" }); await moChat(); expect(the()).toEqual([]);
    await bam("Xem hướng dẫn"); expect(tieuDe()).toEqual(["Có 3 bước"]); expect(document.activeElement).toBe(within(the()[0]).getByRole("heading"));
    await bam("Đã hiểu"); expect(the()).toEqual([]);
  });

  it("sửa văn bản cũ: không tự hiện; bấm xem thì ghi đúng tên nút Cập nhật", async () => {
    await dungCanh({ the: "vay", van_ban: true, vai: "x" }); await moChat(); await bam("Xem văn bản"); await bam("Sửa thông tin"); await screen.findByRole("button", { name: "Cập nhật" });
    expect(the()).toEqual([]); await bam("Xem hướng dẫn"); expect(the()[0].textContent).toContain("Bấm “Cập nhật” để xem trước.");
  });
});

describe("vừa tạo xong văn bản", () => {
  it("lần đầu: lời nhắc nằm dưới thẻ file, đóng bản xem trước vẫn còn; Đã hiểu thì hết; văn bản thứ hai không nhắc", async () => {
    await dungCanh({ the: "vay", van_ban: false, vai: "x" }); await moChat(); await bam("Đã hiểu"); await taoXong();
    expect(tieuDe()).toEqual([GIU]); expect(the()[0].textContent).toContain("Hệ thống không lưu nội dung, chỉ ghi loại văn bản và thời điểm tạo.");
    expect(the()[0].previousElementSibling!.contains(document.getElementById(`draft-file-${MA}`))).toBe(true);
    fireEvent.click(screen.getByRole("button", { name: "Đóng bản xem trước" })); expect(tieuDe()).toEqual([GIU]);
    await bam("Đã hiểu"); expect(the()).toEqual([]); expect(document.activeElement).toBe(document.getElementById(`draft-file-${MA}`));
    expect(daXem()).toEqual({ hoi: 1, soan: 1, tai_word: 1 });
    await dongTrang(); sessionStorage.clear();
    await dungCanh({ the: "vay", van_ban: false, vai: "x" }); await moChat(); await taoXong(); expect(the()).toEqual([]);
  });

  it("tạo xong khi hướng dẫn điền còn mở: tính là đã xem; văn bản cũ mở từ lịch sử không nhắc", async () => {
    await dungCanh({ the: "vay", van_ban: false, vai: "x" }); await moChat(); expect(tieuDe()).toEqual(["Có 3 bước"]); await taoXong();
    expect(tieuDe()).toEqual([GIU]); expect(daXem()).toEqual({ hoi: 1, soan: 1, tai_word: 1 });
    localStorage.removeItem(KHOA_DA_XEM); await taiLai(); expect(screen.getByRole("button", { name: "Xem văn bản" })).toBeTruthy(); expect(the()).toEqual([]);
  });
});
