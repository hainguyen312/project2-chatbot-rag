// @vitest-environment jsdom
/**
 * Tự tải Word, [Mở file đã tải] và cảnh báo trước khi rời (docs/specs/drafting-v1/03-thiet-ke.md mục 13), chạy trên trang chat thật.
 * Máy chủ giả, dữ liệu giả. Mọi bước: không giá trị nào của thẻ có trong request, bản lưu chat, log hay localStorage.
 */
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import * as docx from "docx";
import { strFromU8, strToU8, unzipSync, zipSync } from "fflate";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MAU, TEN, V_MAU, bam, dongMay, dungCanh, dungMay, guiCau, may, moChat, raNgoai, yen } from "./may-chat";
import { MAU_MOI } from "./mau-moi";
import { docVanBan, moiVanBan } from "@/lib/draft-doc";
import { taiLieu } from "@/lib/draft-docx";
import { docBan, hieuLuc, type GiaTri, type MauVanBan } from "@/lib/draft-form";
import { CHU_TEP, docTep, dungBan, oNgoaiTep, thuocTinh } from "@/lib/draft-tep";

vi.hoisted(() => { process.env.NEXT_PUBLIC_DRAFTING = "1"; });
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
const x = vi.hoisted(() => ({ token: async () => "tok", ra: vi.fn(async () => {}), nghe: null as ((u: unknown) => void) | null }));
vi.mock("@/hooks/useAuth", async (goc) => { const user = { uid: "u1", email: "thu@example.com" }; return { AuthProvider: (await goc<typeof import("@/hooks/useAuth")>()).AuthProvider, useAuth: () => ({ user, loading: false, configured: true, getIdToken: x.token, signOut: x.ra }) }; });
vi.mock("@/lib/firebase", () => ({ isFirebaseConfigured: () => true, getFirebaseAuth: () => ({}) }));
vi.mock("firebase/auth", () => ({ GoogleAuthProvider: class {}, createUserWithEmailAndPassword: vi.fn(), signInWithEmailAndPassword: vi.fn(), signInWithPopup: vi.fn(), signOut: vi.fn(), onAuthStateChanged: (_: unknown, f: (u: unknown) => void) => { x.nghe = f; return () => {}; } }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));

const MA = "11111111-2222-4333-8444-555555555555";
const CAC: Record<string, [MauVanBan, GiaTri]> = { ...Object.fromEntries(["vay", "xac_nhan_no", "uy_quyen_don_gian"].map((m) => [m, [MAU[m], V_MAU[m]]])), ...Object.fromEntries(Object.entries(MAU_MOI).map(([m, d]) => [m, [d.mau, d.day_du]])) };
let tep: { ten: string; blob: Blob }[] = [];
const file = (b: Uint8Array | Blob) => { const u = b instanceof Uint8Array ? b.slice() : b; return new File([u as BlobPart], "ten nguoi that.docx"); };
async function taoTep(ma: string, v = CAC[ma][1], doi: Partial<MauVanBan> = {}) {
  const mau = { ...CAC[ma][0], ...doi }, b = { ...dungBan(mau, { v, nguon: {}, vai_tro: mau.vai_tro[0].ma }), so: 2, luc: "2026-12-20T05:00:00.000Z" };
  const s = await docx.Packer.toBase64String(taiLieu(docx, b.khoi, mau.ten, await thuocTinh(ma, b)));
  return Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
}
async function chonTep(f: File, i = 0) { await act(async () => { fireEvent.change(screen.getAllByLabelText("Chọn file Word đã tải")[i], { target: { files: [f] } }); }); await yen(); }
async function moTuNut(f: File) { await bam("Soạn văn bản"); const ds = await screen.findByRole("group", { name: "Chọn loại văn bản" }); expect(within(ds).getByRole("button", { name: "Mở file đã tải" })).toBeTruthy(); await chonTep(f, screen.getAllByLabelText("Chọn file Word đã tải").findIndex((o) => ds.contains(o))); }
/** Sang máy khác hoặc đóng tab: bộ nhớ của thẻ trình duyệt không còn gì. */
async function dongTab() { cleanup(); await (await import("@/store/chat-store")).chatActions.setUserId(null); (await import("@/lib/draft-luu")).quenTinhTrang(null); sessionStorage.clear(); may.goi = []; }
const thoat = () => !window.dispatchEvent(new Event("beforeunload", { cancelable: true }));
function sach(v: GiaTri) {
  const s = raNgoai();
  for (const g of Object.values(v)) if (g.length > 5 && !/^[a-z_0-9]+$/.test(g)) for (const d of [g, g.replace(/\./g, ""), g.split("/").reverse().join("-")].filter((c) => c !== "2026-12-24")) expect(s.includes(d.normalize("NFC")), d).toBe(false);
  expect(s).not.toContain("ten nguoi that");
}

beforeEach(() => {
  dungMay(); tep = []; x.ra.mockClear();
  for (const [m, [mau]] of Object.entries(CAC)) { MAU[m] = mau; TEN[m] = mau.ten; }
  may.loai = Object.keys(CAC).map((ma) => ({ ma, ten: CAC[ma][0].ten, mo_ta: "x" }));
  let cho: Blob | null = null;
  URL.createObjectURL = (b) => { cho = b as Blob; return "blob:thu"; };
  URL.revokeObjectURL = () => {};
  HTMLAnchorElement.prototype.click = function () { tep.push({ ten: this.download, blob: cho! }); };
  Blob.prototype.arrayBuffer ??= function (this: Blob) { return new Promise((ok, loi) => { const r = new FileReader(); r.onload = () => ok(r.result as ArrayBuffer); r.onerror = loi; r.readAsArrayBuffer(this); }); };
});
afterEach(async () => { await dongMay(); Reflect.deleteProperty(navigator, "userActivation"); });

describe("tự tải về máy", () => {
  it("tạo xong thì tự tải; cập nhật thì tải bản mới; tên file có loại, ngày, số bản", async () => {
    await dungCanh({ the: "vay", van_ban: false, vai: "x" }); await moChat();
    const form = document.getElementById(`draft-${MA}`)!;
    await waitFor(() => expect(form.textContent).toContain("Thông tin bạn điền chỉ nằm trên trình duyệt này."));
    await bam("Tạo văn bản");
    await waitFor(() => expect(tep.length).toBe(1), { timeout: 10_000 });
    const khung = await screen.findByRole("complementary", { name: "Hợp đồng vay tiền" });
    await waitFor(() => expect(khung.textContent).toContain("Đã tải về máy bạn. Hệ thống không lưu nội dung, chỉ ghi loại văn bản và thời điểm tạo. Bạn tự giữ file. File chứa các thông tin đã điền, cẩn thận khi gửi cho người khác."));
    await bam("Sửa thông tin");
    fireEvent.change(document.querySelector("[data-truong=muc_dich] input")!, { target: { value: "sửa mái nhà" } });
    await bam("Cập nhật");
    await waitFor(() => expect(tep.length).toBe(2), { timeout: 10_000 });
    expect(tep.map((t) => t.ten)).toEqual([1, 2].map((n) => expect.stringMatching(new RegExp(`^hop-dong-vay-tien-\\d{4}-\\d\\d-\\d\\d-ban-${n}\\.docx$`))));
    expect((await docTep(tep[1].blob)).v.muc_dich).toBe("sửa mái nhà");
    sach({ ...V_MAU.vay, muc_dich: "sửa mái nhà" });
  }, 30_000);

  it("trình duyệt có thể chặn: báo rõ, nút Tải Word nổi bật; bấm tay thì hết báo", async () => {
    Object.defineProperty(navigator, "userActivation", { configurable: true, value: { isActive: false } });
    await dungCanh({ the: "vay", van_ban: false, vai: "x" }); await moChat();
    await screen.findByRole("button", { name: "Tạo văn bản" }); await bam("Tạo văn bản");
    const khung = await screen.findByRole("complementary", { name: "Hợp đồng vay tiền" });
    expect((await within(khung).findByRole("alert", {}, { timeout: 10_000 })).textContent).toContain("trình duyệt chặn tải tự động. Bạn bấm “Tải Word” nhé.");
    const nut = within(khung).getByRole("button", { name: "Tải Word" });
    expect(nut.getAttribute("style")).toContain("var(--accent)");
    await act(async () => { fireEvent.click(nut); });
    await waitFor(() => expect(within(khung).queryByRole("alert")).toBeNull(), { timeout: 10_000 });
    expect(khung.textContent).toContain("Đã tải về máy bạn.");
  }, 30_000);

  it("sửa bằng lời ở văn bản đã tạo, rồi hoàn tác: mỗi lần tự tải một bản", async () => {
    await dungCanh({ the: "vay", van_ban: true, vai: "x" }); await moChat();
    await screen.findByRole("button", { name: "Xem văn bản" });
    await guiCau("đổi số tiền thành 60 triệu"); await bam("Đồng ý");
    await waitFor(() => expect(tep.length).toBe(1), { timeout: 10_000 });
    expect((await docTep(tep[0].blob)).v.so_tien).toBe("60.000.000");
    await bam("Hoàn tác"); await bam("Đồng ý");
    await waitFor(() => expect(tep.length).toBe(2), { timeout: 10_000 });
    expect(await docTep(tep[1].blob)).toMatchObject({ so: 3, v: { so_tien: "50.000.000" } });
  }, 30_000);
});

describe("mở file đã tải", () => {
  it.each(Object.keys(CAC))("%s: mở ở máy khác đủ mọi ô, cập nhật ra bản kế tiếp, mở lại bản đó; không giá trị nào lên mạng", async (ma) => {
    const [mau, v] = CAC[ma], ngoai = oNgoaiTep(mau, v).map((o) => o.id), chuan = hieuLuc(mau, v).x;
    await moChat(); await moTuNut(file(await taoTep(ma)));
    await screen.findByRole("button", { name: "Cập nhật" });
    const id = moiVanBan("u1")[0].id;
    const kiemO = () => { const cat = hieuLuc(mau, docBan("u1", id)!.v).x; for (const [o, g] of Object.entries(chuan)) if (!ngoai.includes(o)) expect(cat[o], o).toBe(g); };
    await waitFor(kiemO);
    const form = document.getElementById(`draft-${id}`)!;
    for (const t of hieuLuc(mau, v).hien.filter((o) => o.kieu === "chu" && v[o.id])) expect(form.querySelector<HTMLInputElement>(`[data-truong="${t.id}"] input`)!.value, t.id).toBe(v[t.id]);
    if (ngoai.length) expect(form.textContent).toContain("File chỉ mang theo thông tin có trong văn bản, nên bạn chọn lại giúp mình:");
    for (const o of ngoai) fireEvent.click(form.querySelector(`[data-truong="${o}"] input[value="${v[o]}"]`)!);
    const chu = hieuLuc(mau, v).hien.find((o) => o.kieu === "chu" && /_ho_ten$/.test(o.id))!.id;
    fireEvent.change(form.querySelector(`[data-truong="${chu}"] input`)!, { target: { value: "Đỗ Thị Mận" } });
    for (const [o, g] of Object.entries(kiemNgay(mau, v))) fireEvent.change(form.querySelector(`[data-truong="${o}"] input`)!, { target: { value: g } });
    await bam("Cập nhật");
    await waitFor(() => expect(tep.length).toBe(1), { timeout: 10_000 });
    expect(tep[0].ten).toMatch(/-ban-3\.docx$/);
    sach({ ...v, chu: "Đỗ Thị Mận" });
    await dongTab(); await moChat();
    await moTuNut(file(tep[0].blob));
    await waitFor(() => expect(moiVanBan("u1")[0]?.ban[0]).toMatchObject({ so: 3 }));
    expect(moiVanBan("u1")[0].ban[0].v[chu]).toBe("Đỗ Thị Mận");
    sach({ ...v, chu: "Đỗ Thị Mận" });
  }, 40_000);

  it("thẻ văn bản cũ: câu mới, [Mở file đã tải] mở vào đúng thẻ đó; sai loại thì nói rõ", async () => {
    await dungCanh({ the: "vay", van_ban: true, vai: "x" }); sessionStorage.clear(); await moChat();
    await screen.findByText("Nội dung nằm trong file Word bạn đã tải về, hệ thống không giữ bản nào.");
    expect(screen.getByRole("button", { name: "Điền lại" })).toBeTruthy();
    await chonTep(file(await taoTep("thue_nha")));
    expect(document.body.textContent).toContain("File này là hợp đồng thuê nhà, không phải hợp đồng vay tiền.");
    expect(moiVanBan("u1")).toEqual([]);
    await chonTep(file(await taoTep("vay")));
    await screen.findByRole("button", { name: "Cập nhật" });
    expect(docVanBan("u1", MA)!.ban.map((b) => b.so)).toEqual([2]);
    expect(document.getElementById(`draft-${MA}`)!.textContent).toContain("Đang sửa từ Bản 2");
    sach(V_MAU.vay);
  }, 30_000);

  it("đã bấm Điền lại: thẻ trống thì file điền vào; đang gõ dở thì không ghi đè", async () => {
    await dungCanh({ the: "vay", van_ban: true, vai: "x" }); sessionStorage.clear(); await moChat();
    await bam("Điền lại");
    const o = () => document.querySelector<HTMLInputElement>("[data-truong=vay_ho_ten] input");
    await waitFor(() => expect(o()).toBeTruthy());
    fireEvent.change(o()!, { target: { value: "Đang Gõ Dở" } });
    await chonTep(file(await taoTep("vay")));
    expect(document.body.textContent).toContain("Bạn đang điền dở thẻ của văn bản này."); expect(o()!.value).toBe("Đang Gõ Dở");
    fireEvent.change(o()!, { target: { value: "" } });
    await chonTep(file(await taoTep("vay")));
    await waitFor(() => expect(o()?.value).toBe(V_MAU.vay.vay_ho_ten));
    expect(screen.getByRole("button", { name: "Cập nhật" })).toBeTruthy();
  }, 30_000);

  it("chữ đã sửa bằng Word: báo trước; không mở thì không có gì đổi", async () => {
    const z = unzipSync(await taoTep("vay")); z["word/document.xml"] = strToU8(strFromU8(z["word/document.xml"]).replace("Điều 1.", "Điều một."));
    const f = file(zipSync(z));
    await moChat(); await moTuNut(f);
    const hop = await screen.findByRole("dialog", { name: "File đã được sửa bằng Word" });
    expect(hop.textContent).toContain(CHU_TEP.sua_word);
    await bam("Không mở"); expect(moiVanBan("u1")).toEqual([]);
    await moTuNut(f); await bam("Mở các ô đã điền");
    await screen.findByRole("button", { name: "Cập nhật" });
  }, 30_000);

  it("mẫu đã đổi phiên bản: hỏi trước khi dựng theo mẫu mới", async () => {
    const f = file(await taoTep("vay", V_MAU.vay, { phien_ban: 99 }));
    await moChat(); await moTuNut(f);
    const hop = await screen.findByRole("dialog", { name: "Mẫu đã đổi từ lúc bạn tải file" });
    expect(hop.textContent).toContain("mẫu phiên bản 99"); expect(moiVanBan("u1")).toEqual([]);
    await bam("Mở theo mẫu mới");
    await screen.findByRole("button", { name: "Cập nhật" });
    expect(moiVanBan("u1")[0].ban[0].mau_doi).toBe(true);
  }, 30_000);

  it("file lạ: báo dễ hiểu, không gọi mạng, không thêm gì vào chat", async () => {
    await moChat(); await bam("Soạn văn bản");
    const n = may.goi.length;
    await chonTep(file(strToU8("không phải Word")));
    expect(document.body.textContent).toContain(CHU_TEP.khong_phai);
    expect(may.goi.length).toBe(n);
  });
});
/** Vài ô ngày chỉ nhận từ hôm nay; file cũ mở lại thì thẻ báo lỗi, người dùng chọn lại ngày. */
function kiemNgay(mau: MauVanBan, v: GiaTri): GiaTri {
  const d = new Date(); d.setMonth(d.getMonth() + 1, 15);
  const g = [d.getDate(), d.getMonth() + 1, d.getFullYear()].map((n) => String(n).padStart(2, "0")).join("/");
  return Object.fromEntries(hieuLuc(mau, v).hien.filter((o) => o.kieu === "ngay" && o.chi_nhan_ngay === "tu_hom_nay" && hieuLuc(mau, v).x[o.id] < new Date().toISOString().slice(0, 10)).map((o) => [o.id, g]));
}

describe("cảnh báo trước khi rời", () => {
  async function coNguoi() { const { AuthProvider } = await import("@/hooks/useAuth"); render(<AuthProvider><i /></AuthProvider>); await act(async () => { x.nghe!({ uid: "u1", getIdToken: x.token }); }); }
  it("đang điền dở hoặc chưa tải thì hỏi; đã tải, hoặc chỉ mở file ra mà chưa sửa, thì không", async () => {
    const { catBan, xoaBan } = await import("@/lib/draft-form"), { ghiTai } = await import("@/lib/draft-doc");
    await coNguoi(); expect(thoat()).toBe(false);
    catBan("u1", MA, { v: { ngay_ky: "24/12/2026" }, nguon: { ngay_ky: "goi_y" }, vai_tro: null }); expect(thoat()).toBe(false);       // chỉ có ô điền sẵn
    catBan("u1", MA, { v: { vay_ho_ten: "Đang Gõ" }, nguon: {}, vai_tro: null }); expect(thoat()).toBe(true);
    xoaBan("u1", MA); expect(thoat()).toBe(false);
    await dungCanh({ the: "vay", van_ban: true, vai: "x" }); expect(thoat()).toBe(true);
    ghiTai("u1", MA, 1, "chan"); expect(thoat()).toBe(true);
    ghiTai("u1", MA, 1, "xong"); expect(thoat()).toBe(false);
    const b = docVanBan("u1", MA)!.ban[0];
    catBan("u1", MA, { v: { ...b.v, noi_ky: "Huế" }, nguon: { noi_ky: "goi_y" }, vai_tro: b.vai_tro, tu_ban: 1 }); expect(thoat()).toBe(false);
    catBan("u1", MA, { v: { ...b.v, vay_ho_ten: "Khác" }, nguon: {}, vai_tro: b.vai_tro, tu_ban: 1 }); expect(thoat()).toBe(true);
  });

  it("đăng xuất: còn phần chưa tải thì hỏi, không thì ra luôn", async () => {
    const { AuthButton } = await import("@/components/auth/AuthButton");
    await dungCanh({ the: "vay", van_ban: true, vai: "x" });
    render(<AuthButton />);
    const ra = () => act(async () => { fireEvent.click(screen.getByRole("button", { name: "Đăng xuất" })); });
    await ra(); expect(x.ra).not.toHaveBeenCalled();
    expect(screen.getByRole("dialog", { name: "Văn bản chưa tải về máy" }).textContent).toContain("Hệ thống không lưu nội dung, chỉ ghi loại văn bản và thời điểm tạo. Đăng xuất là mất các phần này.");
    fireEvent.click(screen.getByRole("button", { name: "Ở lại" })); expect(x.ra).not.toHaveBeenCalled();
    await ra(); await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Vẫn đăng xuất" })); }); expect(x.ra).toHaveBeenCalledTimes(1);
    (await import("@/lib/draft-doc")).ghiTai("u1", MA, 1, "xong");
    await ra(); expect(x.ra).toHaveBeenCalledTimes(2);
  });
});
