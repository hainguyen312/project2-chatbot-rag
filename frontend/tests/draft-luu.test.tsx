// @vitest-environment jsdom
/**
 * Lưu văn bản vào tài khoản (docs/specs/drafting-v1/05-eval.md mục 4): chạy đúng trang chat và trang "Văn bản của tôi", máy chủ giả giữ dữ liệu trong bộ nhớ.
 * Chưa đồng ý thì không giá trị nào rời trình duyệt; đồng ý rồi thì không có giá trị nào của bên kia, của mục đích vay hay nơi ký.
 */
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { chuCua, phanLuu } from "@/lib/draft-build";
import { doiMa, luuBan } from "@/lib/draft-luu";
import { docVanBan, type VanBan } from "@/lib/draft-doc";
import type { MauVanBan } from "@/lib/draft-form";
import { dongLichSu, type ThoLichSu } from "@/lib/draft-lich-su";
import { coDinhNguon, nguonSach, soiChuoi, soiGoi, traNguon, type Cap } from "./khong-lot";
import KHAI_BAO from "./fixtures/draft-vay.json";
import KHAI_BAO_NO from "./fixtures/draft-xac-nhan-no.json";

vi.hoisted(() => { process.env.NEXT_PUBLIC_DRAFTING = "1"; });
const auth = vi.hoisted(() => ({ nghe: null as null | ((u: unknown) => void) }));
const chuyenTrang = vi.hoisted(() => vi.fn());
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
vi.mock("@/lib/firebase", () => ({ getFirebaseAuth: () => ({}), googleProvider: () => ({}), isFirebaseConfigured: () => true }));
vi.mock("firebase/auth", () => ({ onAuthStateChanged: (_a: unknown, f: (u: unknown) => void) => { auth.nghe = f; return () => {}; }, signOut: async () => { auth.nghe?.(null); }, signInWithPopup: async () => {} }));
vi.mock("next/navigation", () => ({ useRouter: () => ({ push: chuyenTrang, replace: chuyenTrang }), useSearchParams: () => new URLSearchParams(), usePathname: () => "/" }));
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: () => null }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));

const MAU: Record<string, MauVanBan> = { vay: KHAI_BAO as unknown as MauVanBan, xac_nhan_no: KHAI_BAO_NO as unknown as MauVanBan };
const TEN = { vay: "Hợp đồng vay tiền", xac_nhan_no: "Giấy xác nhận nợ" };
/** Của ai, ghi tay ở đây để không dùng lại chính hàm đang thử. */
const CHO_VAY = { cho_vay_ho_ten: "Tên ZQChoVay", cho_vay_nam_sinh: "1957", cho_vay_can_cuoc: "010203040507", cho_vay_dia_chi: "DIACHIZQMOT", cho_vay_dien_thoai: "0918273641" };
const TAI_KHOAN = { so_tai_khoan: "918273645546372", ngan_hang: "NGANHANGZQ" };
const VAY = { vay_ho_ten: "Tên ZQVay", vay_nam_sinh: "1963", vay_can_cuoc: "070605040301", vay_dia_chi: "DIACHIZQHAI", vay_dien_thoai: "0987612345" };
const CAM = { noi_ky: "NOIKYZQ" }, MUC_DICH = { muc_dich: "MUCDICHZQ" };
const KHOAN = { so_tien: "73519264", ngay_ky: "19/08/2031" };
const CA = {
  vay: { chon: { hinh_thuc_giao: "chuyen_khoan", thoi_han_kieu: "theo_thang", cach_tra: "hang_thang", co_lai: "co", tra_truoc_han: "den_ngay_tra" },
    gia: { ...KHOAN, ngay_giao: "27/08/2031", thoi_han_thang: "37", bao_truoc_ngay: "43", lai_suat: "17,31" }, choVay: CHO_VAY, vay: { ...VAY, ...TAI_KHOAN }, cam: { ...CAM, ...MUC_DICH } },
  xac_nhan_no: { chon: { giay_cu: "hop_dong", tinh_trang: "qua_han", lai_cu: "co", cach_tra: "hang_thang", co_lai: "co", tra_truoc_han: "den_ngay_tra" },
    gia: { ...KHOAN, ngay_nhan_tien: "17/08/2013", goc_ban_dau: "91735284", ngay_giay_cu: "16/08/2013", ngay_den_han_cu: "14/09/2015", lai_con_no: "5172839", ngay_ky_dau: "27/09/2031", so_ky: "37", lai_suat: "17,31" }, choVay: CHO_VAY, vay: VAY, cam: CAM },
};
type Loai = keyof typeof CA;
const dang = (g: string) => [g, g.replace(",", "."), g.replace(/\B(?=(\d{3})+$)/g, "."), g.split("/").reverse().join("-"), encodeURIComponent(g), g.normalize("NFD")];
let banHoi = 7;                  // phiên bản câu đồng ý ở máy chủ
const DONG_Y = { phien_ban: 7, tieu_de: "CÂU HỎI TỪ MÁY CHỦ?", doan: ["ĐOẠN MỘT TỪ MÁY CHỦ.", "ĐOẠN HAI TỪ MÁY CHỦ."], dong_y: "ĐỒNG Ý MÁY CHỦ", khong: "KHÔNG MÁY CHỦ" };

type Goi = { url: string; method: string; toan: string; body: Record<string, never> & { v?: Record<string, string>; ma_the?: string } };
type Doc = { id: string; ma_the: string; loai: Loai; mo_duoc: boolean; ban: { so: number; vai_tro: string; v: Record<string, string>; phien_ban_mau: number }[] };
let goi: Goi[] = [], log: string[] = [], chats: Record<string, unknown>[] = [], docs: Doc[] = [], suKien: object[] = [], ghiDuoc = true, duoc = true, mau = MAU, tep: string[] = [], n = 0;
/** Trả về Response hoặc ném lỗi mạng để chen vào trước máy chủ; "sau": làm xong rồi mới mất mạng. */
let chen: (g: Goi) => Response | "sau" | void = () => {};
const tra = (d: unknown, status = 200) => new Response(JSON.stringify(d), { status, headers: { "Content-Type": "application/json" } });
const dongCua = (d: Doc) => ({ id: d.id, ma_the: d.ma_the, loai: d.loai, ten: TEN[d.loai], tao_luc: "2026-12-23T01:00:00Z", sua_luc: "2026-12-23T01:00:00Z", so_phien_ban: d.ban.length, mo_duoc: d.mo_duoc });

function luuTru(g: Goi): Response {
  const p = g.url.replace("/api/drafting/", ""), b = g.body as Record<string, never>;
  if (p === "history") return tra({ lich_su: dongLichSu(chats as unknown as ThoLichSu[]) });
  if (p === "storage") return tra({ ghi_duoc: ghiDuoc, con_van_ban: docs.length > 0, dong_y: ghiDuoc ? { ...DONG_Y, phien_ban: banHoi } : null, ...(duoc ? { soan: true } : {}) });
  if (p === "docs" && g.method === "GET") return tra({ van_ban: docs.map(dongCua), tiep: null });
  if (p === "docs" && g.method === "DELETE") { const da_xoa = docs.length; docs = []; return tra({ da_xoa }); }
  if (p === "docs") {
    const cu = docs.find((d) => d.ma_the === b.ma_the);
    if (cu) return tra({ ma: "da_luu", detail: "Văn bản này đã được lưu.", id: cu.id }, 409);
    if (b.dong_y !== DONG_Y.phien_ban) return tra({ ma: "can_dong_y", detail: "x" }, 409);
    const d: Doc = { id: (++n).toString(16).padStart(32, "0"), ma_the: b.ma_the, loai: b.loai, mo_duoc: true, ban: [{ so: 1, vai_tro: b.vai_tro, v: b.v, phien_ban_mau: b.phien_ban_mau }] };
    docs.push(d);
    return tra({ id: d.id, so: 1, luc: "x" });
  }
  const d = docs.find((x) => p.startsWith(`docs/${x.id}`));
  if (!d) return tra({ ma: "khong_co", detail: "Không tìm thấy văn bản này." }, 404);
  if (g.method === "DELETE") { docs = docs.filter((x) => x !== d); return tra({ da_xoa: 1 }); }
  if (g.method === "GET") return tra({ ...dongCua(d), mau: mau[d.loai], ban: d.ban.map((x) => ({ ...x, luc: "2026-12-23T01:00:00Z", mo_duoc: d.mo_duoc, mau_da_doi: x.phien_ban_mau !== mau[d.loai].phien_ban,
    o_khong_luu: mau[d.loai].truong.filter((t) => { const c = t.ben ?? t.cua; return c && c !== x.vai_tro; }).map((t) => t.id) })) });
  if (b.so_hien_co !== d.ban.length) return tra({ ma: "ban_cu", detail: "Đã có bản mới hơn." }, 409);
  if (d.ban.at(-1)!.vai_tro !== b.vai_tro) return tra({ ma: "doi_vai", detail: "Bạn đã đổi vai của mình, nên cần lưu thành văn bản mới." }, 409);
  if (banHoi !== DONG_Y.phien_ban && b.dong_y !== banHoi) return tra({ ma: "can_dong_y", detail: "x" }, 409);
  d.ban.push({ so: d.ban.length + 1, vai_tro: b.vai_tro, v: b.v, phien_ban_mau: b.phien_ban_mau });
  return tra({ id: d.id, so: d.ban.length, luc: "x" });
}
async function mayChu(input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
  const url = String(input), method = init?.method ?? "GET", raw = typeof init?.body === "string" ? init.body : "";
  const g: Goi = { url, method, toan: `${method} ${url} ${JSON.stringify(init?.headers ?? {})} ${raw}`, body: raw ? JSON.parse(raw) : {} };
  goi.push(g);
  const c = chen(g);
  if (c instanceof Response) return c;
  if (url.startsWith("/api/drafting/") && !url.includes("/types/")) { const r = luuTru(g); if (c === "sau") throw new TypeError("mất mạng"); return r; }
  if (url === "/api/chats" && method === "GET") return tra({ chats });
  if (url === "/api/chats") { const chat = { _id: `c${chats.length + 1}`, title: "Mới", title_source: "auto", pinned: false, messages: [] }; chats = [chat, ...chats]; return tra({ chat }); }
  if (url.startsWith("/api/chats/")) {
    const id = url.split("/").at(-1), chat = chats.find((x) => x._id === id)!;
    if (method === "DELETE") { chats = chats.filter((x) => x !== chat); return tra({ ok: true }); }
    Object.assign(chat, g.body);
    return tra({ chat: { ...chat } });
  }
  const t = /types\/(\w+)$/.exec(url);
  if (t) return duoc ? tra({ ...mau[t[1]], ra_soat: "vay" }) : tra({ detail: "x" }, 404);
  if (url.endsWith("/settings")) return tra({ mode: "off" });
  if (url === "/api/stream") return new Response(suKien.map((e) => `data: ${JSON.stringify(e)}\n\n`).join(""), { status: 200 });
  return tra({});
}

beforeEach(() => {
  coDinhNguon();
  goi = []; log = []; docs = []; tep = []; ghiDuoc = true; duoc = true; mau = MAU; chen = () => {}; banHoi = DONG_Y.phien_ban;
  chats = [{ _id: "c1", title: "Chat một", title_source: "auto", pinned: false, messages: [] }];
  chuyenTrang.mockReset();
  sessionStorage.clear(); localStorage.clear(); window.history.replaceState(null, "", "/");
  vi.stubGlobal("fetch", vi.fn(mayChu));
  vi.stubGlobal("matchMedia", () => ({ matches: false, addEventListener: () => {}, removeEventListener: () => {} }));
  Element.prototype.scrollIntoView = () => {};
  for (const k of ["log", "info", "warn", "error", "debug"] as const) vi.spyOn(console, k).mockImplementation((...a) => { log.push(a.map(String).join(" ")); });
  URL.createObjectURL = () => "blob:thu"; URL.revokeObjectURL = () => {};
  HTMLAnchorElement.prototype.click = function () { tep.push(this.download); };
});
afterEach(async () => {
  await act(async () => { auth.nghe?.(null); });
  cleanup();
  traNguon();
  vi.unstubAllGlobals(); vi.restoreAllMocks();
});

const nguoi = (uid: string) => ({ uid, email: null, getIdToken: async () => `tok-${uid}` });
async function mo(trang: "chat" | "documents", uid = "u1") {
  const [{ AuthProvider }, { default: Trang }] = await Promise.all([import("@/hooks/useAuth"), trang === "chat" ? import("@/app/chat/page") : import("@/app/documents/page")]);
  const r = render(<AuthProvider><Trang /></AuthProvider>);
  await act(async () => { auth.nghe!(nguoi(uid)); });
  await waitFor(() => expect(goi.some((g) => g.url === (trang === "chat" ? "/api/chats" : "/api/drafting/docs"))).toBe(true));
  return r;
}
const o = (id: string) => document.querySelector<HTMLInputElement>(`[data-truong="${id}"] input:not([type=radio])`);
const dat = (id: string, g: string) => { expect(o(id), `không có ô ${id}`).toBeTruthy(); fireEvent.change(o(id)!, { target: { value: g } }); fireEvent.blur(o(id)!); };
/** Bấm mở mọi nhóm [+ Thêm thông tin], như người dùng làm để điền ô đang gập. */
const moThem = () => { for (const b of document.querySelectorAll<HTMLElement>("form button[aria-expanded=false]")) if (b.textContent!.startsWith("+ Thêm thông tin")) fireEvent.click(b); };
async function soan(loai: Loai, vai: "Bên cho vay" | "Bên vay") {
  suKien = [{ type: "draft", the: "dien", loai, ten: TEN[loai].toLowerCase(), loi: "Bạn muốn soạn văn bản.", vai_tro: null, goi_y: {} }, { type: "done" }];
  await waitFor(() => expect(document.querySelector<HTMLTextAreaElement>("form textarea")?.disabled).toBe(false));
  fireEvent.change(document.querySelector("form textarea")!, { target: { value: "soạn giúp" } });
  await act(async () => { fireEvent.submit(document.querySelector("form textarea")!.closest("form")!); });
  fireEvent.click(await screen.findByRole("radio", { name: vai }));
  const c = CA[loai];
  for (const [id, ma] of Object.entries(c.chon)) fireEvent.click(document.querySelector(`[data-truong="${id}"] input[value="${ma}"]`)!);
  moThem();
  for (const [id, g] of Object.entries({ ...c.gia, ...c.choVay, ...c.vay, ...c.cam })) dat(id, g);
  fireEvent.click(screen.getByRole("button", { name: "Tạo văn bản" }));
  return screen.findByRole("dialog", { name: TEN[loai] });
}
const bam = (ten: string | RegExp, trong: HTMLElement = document.body) => act(async () => { fireEvent.click(within(trong).getByRole("button", { name: ten })); });
const guiLuu = () => goi.filter((g) => g.method === "POST" && g.url.startsWith("/api/drafting/docs"));
const hopHoi = () => screen.findByRole("dialog", { name: DONG_Y.tieu_de });
async function luuDau() { await bam("Lưu vào tài khoản"); await hopHoi(); await bam(DONG_Y.dong_y); }
const cap = (gia: Record<string, string>): Cap[] => Object.entries(gia).flatMap(([k, v]) => dang(v).map((d) => [k, d] as const));
function khongLot(xs: Goi[], gia: Record<string, string>) {
  soiGoi(xs, cap(gia));
}
const khoLuuTru = () => JSON.stringify({ ...sessionStorage });

describe("lưu vào tài khoản", () => {
  it("UUID và giờ máy cố định không chứa giá trị giả nào", () => {
    for (const c of Object.values(CA)) nguonSach(cap(Object.fromEntries(Object.entries({ ...c.gia, ...c.choVay, ...c.vay, ...c.cam }).filter(([, v]) => v.length > 3))));
  });

  it.each((["vay", "xac_nhan_no"] as const).flatMap((l) => (["Bên cho vay", "Bên vay"] as const).map((v) => [l, v] as const)))("%s, %s: chỉ gửi sau khi đồng ý, và không gửi ô của bên kia", async (loai, vai) => {
    const c = CA[loai], toi = vai === "Bên cho vay" ? c.choVay : c.vay, kia = vai === "Bên cho vay" ? c.vay : c.choVay;
    const moi = { ...c.gia, ...c.choVay, ...c.vay, ...c.cam };
    const khac = Object.fromEntries(Object.entries(moi).filter(([, v]) => v.length > 3));
    await mo("chat");
    const khung = await soan(loai, vai);
    expect(await within(khung).findByText("Chỉ có trên trình duyệt này")).toBeTruthy();
    // Ba cách không đồng ý: nút Không, dấu X, Esc
    for (const dong of ["khong", "x", "esc"]) {
      await bam("Lưu vào tài khoản", khung);
      const hop = await hopHoi();
      for (const d of DONG_Y.doan) expect(within(hop).getByText(d)).toBeTruthy();
      expect(within(hop).getAllByRole("button").some((b) => b === document.activeElement || (b as HTMLButtonElement).autofocus || b.getAttribute("type") !== "button")).toBe(false);
      if (dong === "khong") await bam(DONG_Y.khong, hop);
      else if (dong === "x") await bam("Đóng", hop);
      else await act(async () => { fireEvent.keyDown(hop, { key: "Escape" }); });
      expect(screen.queryByRole("dialog", { name: DONG_Y.tieu_de })).toBeNull();
      expect(screen.getByRole("dialog", { name: TEN[loai] })).toBeTruthy();        // Esc chỉ đóng hộp, không đóng khung
    }
    expect(guiLuu()).toEqual([]);
    khongLot(goi, khac);

    await luuDau();
    await within(khung).findByText("Đã lưu Bản 1");
    expect(within(khung).queryByRole("button", { name: /^Lưu/ })).toBeNull();
    expect(guiLuu().length).toBe(1);
    const g = guiLuu()[0], v = g.body.v!;
    khongLot([g], { ...kia, ...c.cam });
    for (const k of [...Object.keys(kia), ...Object.keys(c.cam), "da_tra"]) expect(k in v, k).toBe(false);
    for (const k of [...Object.keys(toi), ...Object.keys(c.gia), ...Object.keys(c.chon)]) expect(k in v, `thiếu ${k}`).toBe(true);
    expect(g.body).toMatchObject({ loai, vai_tro: vai === "Bên cho vay" ? "ben_cho_vay" : "ben_vay", dong_y: 7 });
    khongLot(goi.filter((x) => x !== g), khac);
    soiChuoi("bản lưu chat, log hoặc localStorage", `${JSON.stringify(chats)}${log.join()}${JSON.stringify({ ...localStorage })}`, Object.entries(khac));
  }, 40_000);

  it("sửa thì không tự lưu; [Lưu bản mới] không hỏi lại; chỉ điền lại ô của bên kia thì không có gì để lưu", async () => {
    await mo("chat");
    const khung = await soan("vay", "Bên cho vay");
    await luuDau();
    await within(khung).findByText("Đã lưu Bản 1");
    const sua = async (id: string, g: string) => { await bam("Sửa thông tin"); await screen.findByRole("button", { name: "Cập nhật" }); dat(id, g); await bam("Cập nhật"); return screen.findByRole("dialog", { name: TEN.vay }); };
    let k = await sua("so_tien", "81000000");
    await within(k).findByText("Chỉ có trên trình duyệt này");
    expect(guiLuu().length).toBe(1);
    await bam("Lưu bản mới", k);
    await within(k).findByText("Đã lưu Bản 2");
    expect(guiLuu().length).toBe(2);
    expect(guiLuu()[1].url).toMatch(/\/versions$/);
    khongLot([guiLuu()[1]], { ...CA.vay.vay, ...CA.vay.cam });
    k = await sua("vay_ho_ten", "Tên ZQKhac");
    await within(k).findByText("Đã lưu Bản 3");
    expect(guiLuu().length).toBe(2);
    expect(docs.length).toBe(1);
  }, 40_000);

  it("đã đồng ý câu cũ, câu hỏi đổi bản: lưu bản mới của văn bản cũ thì hỏi lại; không đồng ý thì không lưu", async () => {
    await mo("chat");
    await soan("vay", "Bên cho vay");
    await luuDau();
    await screen.findByText("Đã lưu Bản 1");
    banHoi = 8;
    await bam("Sửa thông tin"); await screen.findByRole("button", { name: "Cập nhật" }); dat("so_tien", "81000000"); await bam("Cập nhật");
    const k = await screen.findByRole("dialog", { name: TEN.vay });
    await bam("Lưu bản mới", k);
    await bam(DONG_Y.khong, await hopHoi());
    expect(docs[0].ban.length).toBe(1);
    await bam("Lưu bản mới", k);
    await bam(DONG_Y.dong_y, await hopHoi());
    await within(k).findByText("Đã lưu Bản 2");
    expect(guiLuu().at(-1)!.body.dong_y).toBe(8);
    expect(docs.length).toBe(1);
  }, 40_000);

  it("đổi vai: báo phải lưu thành văn bản mới, hỏi đồng ý lại, văn bản cũ giữ nguyên", async () => {
    await mo("chat");
    await soan("vay", "Bên cho vay");
    await luuDau();
    await screen.findByText("Đã lưu Bản 1");
    await bam("Sửa thông tin");
    await screen.findByRole("button", { name: "Cập nhật" });
    fireEvent.click(screen.getByRole("radio", { name: "Bên vay" }));
    await bam("Cập nhật");
    await screen.findByText("Bạn đã đổi vai của mình, nên cần lưu thành văn bản mới.");
    const truoc = JSON.stringify(docs[0]);
    await bam("Lưu thành văn bản mới");
    await hopHoi();
    expect(guiLuu().length).toBe(1);
    await bam(DONG_Y.dong_y);
    await screen.findByText("Đã lưu Bản 2");
    expect(docs.length).toBe(2);
    expect(JSON.stringify(docs[0])).toBe(truoc);
    expect(docs[1].ban[0].vai_tro).toBe("ben_vay");
    khongLot([guiLuu().at(-1)!], { ...CHO_VAY, ...CA.vay.cam });
  }, 40_000);

  it("bấm hai lần, hoặc mất mạng sau khi máy chủ đã lưu: chỉ có một văn bản, bản trên trình duyệt còn nguyên", async () => {
    await mo("chat");
    const khung = await soan("vay", "Bên vay");
    await waitFor(() => expect(khung.textContent).toContain("Đã tải về máy bạn."), { timeout: 10_000 });      // tạo xong là tự tải Word
    const truoc = khoLuuTru();
    chen = (g) => { if (g.method === "POST" && g.url === "/api/drafting/docs") { chen = () => {}; return "sau"; } };
    await luuDau();
    expect((await within(khung).findByRole("alert")).textContent).toMatch(/Mất kết nối.*vẫn còn nguyên/);
    expect(within(khung).getByText("Chỉ có trên trình duyệt này")).toBeTruthy();
    expect(khoLuuTru()).toBe(truoc);
    await luuDau();
    await within(khung).findByText("Đã lưu Bản 1");
    expect(docs.length).toBe(1);
    expect(docs[0].ban.length).toBe(1);
    // Hai lần bấm liền nhau trên cùng bản: lần hai không gửi
    await bam("Sửa thông tin"); await screen.findByRole("button", { name: "Cập nhật" });
    dat("so_tien", "81000000"); await bam("Cập nhật");
    const nut = await screen.findByRole("button", { name: "Lưu bản mới" }), so = guiLuu().length;
    await act(async () => { fireEvent.click(nut); fireEvent.click(nut); });
    await screen.findByText("Đã lưu Bản 2");
    expect(guiLuu().length).toBe(so + 1);
    const id = docs[0].ma_the, vb = Object.keys(sessionStorage).find((k) => k.startsWith("draft-doc:u1:"))!.split(":")[2];
    expect(id.slice(0, 34)).toBe(vb.slice(0, 34));
    const doc = docVanBan("u1", vb)!;
    sessionStorage.setItem(`draft-doc:u1:${vb}`, JSON.stringify({ ...doc, luu: [] }));
    const hai = await Promise.all([luuBan("u1", async () => "t", vb, 1, 7), luuBan("u1", async () => "t", vb, 1, 7)]);
    expect(hai.map((x) => x.kq).sort()).toEqual(["ban", "xong"]);
    expect(docs.length).toBe(1);
  }, 40_000);

  it("máy chủ báo lỗi thì hiện lý do; tắt cờ lưu thì không có nút; mẫu không rõ ô của ai thì không có nút", async () => {
    await mo("chat");
    const khung = await soan("vay", "Bên cho vay");
    chen = (g) => (g.method === "POST" && g.url === "/api/drafting/docs" ? tra({ ma: "tam_loi", detail: "Chưa lưu được lúc này." }, 503) : undefined);
    await luuDau();
    expect((await within(khung).findByRole("alert")).textContent).toBe("Chưa lưu được lúc này. Văn bản trên trình duyệt này vẫn còn nguyên.");
    await act(async () => { auth.nghe?.(null); }); cleanup();

    ghiDuoc = false; chen = () => {}; goi = [];
    chats = [{ _id: "c1", title: "Chat một", title_source: "auto", pinned: false, messages: [] }];
    await mo("chat");
    const k2 = await soan("vay", "Bên cho vay");
    expect(within(k2).queryByRole("button", { name: /^Lưu/ })).toBeNull();
    expect(screen.getAllByRole("link", { name: "Lịch sử soạn thảo" }).length).toBeGreaterThan(0);      // lối vào theo quyền soạn, không theo cờ lưu
    await act(async () => { auth.nghe?.(null); }); cleanup();

    ghiDuoc = true; goi = [];
    chats = [{ _id: "c1", title: "Chat một", title_source: "auto", pinned: false, messages: [] }];
    mau = { ...MAU, vay: { ...MAU.vay, truong: MAU.vay.truong.map((t) => (t.id === "noi_ky" ? { ...t, cua: undefined } : t)) } };
    await mo("chat");
    const k3 = await soan("vay", "Bên cho vay");
    await within(k3).findByText("Chỉ có trên trình duyệt này");
    expect(within(k3).queryByRole("button", { name: /^Lưu/ })).toBeNull();
  }, 60_000);

  it("chủ của ô phải rõ ràng; ô chữ tự do không định danh cũng coi là không rõ", () => {
    const m = MAU.vay, t = m.truong.find((x) => x.id === "noi_ky")!;
    expect(chuCua(m, t)).toBe("ca_hai");
    for (const sai of [{ cua: "ai_do" }, { cua: undefined }, { ben: "ben_vay" }, { dinh_danh: undefined }, { dinh_danh: false }]) expect(chuCua(m, { ...t, ...sai } as typeof t), JSON.stringify(sai)).toBeUndefined();
    expect(phanLuu(m, null, {})).toBeUndefined();
    expect(phanLuu(m, "nguoi_la", {})).toBeUndefined();
  });
});

describe("Văn bản của tôi", () => {
  /** Lưu một văn bản thật qua trang chat rồi rời trang. `giu`: thẻ trình duyệt còn bản đầy đủ. */
  async function daCo(giu: boolean, loai: Loai = "vay") {
    await mo("chat");
    await soan(loai, "Bên cho vay");
    await luuDau();
    await screen.findByText("Đã lưu Bản 1");
    await waitFor(() => expect(tep.length).toBe(1), { timeout: 10_000 });      // tạo xong là tự tải Word
    tep = [];
    cleanup();
    if (!giu) sessionStorage.clear();
    goi = [];
  }
  it("đang tải, lỗi rồi tải lại, trống", async () => {
    let tha: (r: Response) => void = () => {};
    vi.stubGlobal("fetch", vi.fn((u: RequestInfo | URL, i?: RequestInit) => (String(u) === "/api/drafting/docs" ? (goi.push({ url: String(u), method: "GET", toan: "", body: {} }), new Promise<Response>((r) => { tha = r; })) : mayChu(u, i))));
    await mo("documents");
    expect(screen.getByText("Đang tải danh sách…")).toBeTruthy();
    await act(async () => { tha(tra({ ma: "tam_loi", detail: "Chưa đọc được." }, 503)); });
    expect(screen.getByRole("alert").textContent).toContain("Chưa tải được danh sách. Chưa đọc được.");
    vi.stubGlobal("fetch", vi.fn(mayChu));
    await bam("Tải lại");
    await screen.findByText("Chưa có văn bản nào");
    expect(screen.queryByRole("button", { name: "Xoá tất cả" })).toBeNull();
  });

  it("còn bản đầy đủ thì dùng ngay, không gọi máy chủ; tải Word không hỏi", async () => {
    await daCo(true);
    await mo("documents");
    await bam("Mở Hợp đồng vay tiền");
    const k = await screen.findByRole("dialog", { name: TEN.vay });
    expect(k.textContent).toContain(VAY.vay_ho_ten);
    expect(goi.some((g) => /docs\/[0-9a-f]{32}/.test(g.url))).toBe(false);
    await act(async () => { fireEvent.keyDown(k, { key: "Escape" }); });
    await bam("Tải Word Hợp đồng vay tiền");
    await waitFor(() => expect(tep.length).toBe(1), { timeout: 10_000 });
  }, 40_000);

  it("không còn thì để trống ô bên kia và nhắc; tải Word thì hỏi; sửa thì mở thẻ có sẵn phần đã lưu", async () => {
    await daCo(false);
    await mo("documents");
    await bam("Mở Hợp đồng vay tiền");
    const k = await screen.findByRole("dialog", { name: TEN.vay });
    expect(k.textContent).toContain("Thông tin của bên kia và phần bạn tự mô tả không được lưu, bạn điền lại giúp mình.");
    expect(k.textContent).toContain(CHO_VAY.cho_vay_ho_ten);
    for (const x of [...Object.values(CA.vay.vay), "NOIKYZQ", "MUCDICHZQ"]) expect(k.textContent!.includes(x), x).toBe(false);
    await act(async () => { fireEvent.keyDown(k, { key: "Escape" }); });
    await bam("Tải Word Hợp đồng vay tiền");
    const hoi = await screen.findByRole("dialog", { name: "Văn bản còn thiếu thông tin" });
    expect(tep).toEqual([]);
    await bam("Tải bản có dòng chấm", hoi);
    await waitFor(() => expect(tep.length).toBe(1), { timeout: 10_000 });
    await bam("Tải Word Hợp đồng vay tiền");
    await bam("Điền trước", await screen.findByRole("dialog", { name: "Văn bản còn thiếu thông tin" }));
    expect(chuyenTrang.mock.calls[0][0]).toMatch(/^\/chat\?sua=[0-9a-f-]{36}&ban=1$/);
    cleanup();
    window.history.replaceState(null, "", chuyenTrang.mock.calls[0][0]);
    await mo("chat");
    await screen.findByRole("button", { name: "Cập nhật" });
    expect(window.location.search).toBe("");
    expect(o("cho_vay_ho_ten")!.value).toBe(CHO_VAY.cho_vay_ho_ten);
    expect(o("vay_ho_ten")!.value).toBe("");
    expect(chats.length).toBe(1);                                    // đoạn chat cũ còn: dùng lại, không tạo thêm
    dat("vay_ho_ten", "Tên ZQDienLai");
    await bam("Cập nhật");
    expect((await screen.findByRole("dialog", { name: TEN.vay })).textContent).toContain("Tên ZQDienLai");
    await screen.findByText("Đã lưu Bản 2");           // phần được lưu không đổi
    khongLot(goi, { ...CA.vay.vay, a: "Tên ZQDienLai" });
  }, 60_000);

  it("đoạn chat đã xoá thì mở đoạn mới có sẵn thẻ; chat chỉ nhận mã và loại", async () => {
    await daCo(false);
    chats = [];
    await mo("documents");
    await bam("Sửa Hợp đồng vay tiền");
    await waitFor(() => expect(chuyenTrang).toHaveBeenCalled());
    cleanup();
    window.history.replaceState(null, "", chuyenTrang.mock.calls[0][0]);
    await mo("chat");
    await screen.findByRole("button", { name: "Cập nhật" });
    expect(chats.length).toBe(1);
    khongLot(goi, { ...CHO_VAY, so_tien: KHOAN.so_tien });
  }, 40_000);

  it("mẫu đã đổi: báo trước khi dựng lại, không đồng ý thì không mở", async () => {
    await daCo(false);
    mau = { ...MAU, vay: { ...MAU.vay, phien_ban: 9 } };
    await mo("documents");
    await bam("Mở Hợp đồng vay tiền");
    await bam("Không mở", await screen.findByRole("dialog", { name: "Mẫu đã đổi từ lúc bạn lưu" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(khoLuuTru()).not.toContain("draft-doc:");
    await bam("Mở Hợp đồng vay tiền");
    await bam("Dựng theo mẫu mới", await screen.findByRole("dialog", { name: "Mẫu đã đổi từ lúc bạn lưu" }));
    expect((await screen.findByRole("dialog", { name: TEN.vay })).textContent).toContain("Dựng theo mẫu mới");
  }, 40_000);

  it("không mở được: nói rõ, vẫn xoá được", async () => {
    await daCo(false);
    docs[0].mo_duoc = false;
    await mo("documents");
    await screen.findByText(/Hiện không mở được/);
    expect(screen.queryByRole("button", { name: /^(Sửa|Tải Word)/ })).toBeNull();
    screen.getByRole("button", { name: "Xoá Hợp đồng vay tiền" });
  }, 40_000);

  it("xoá một và xoá tất cả đều hỏi, nói rõ 14 ngày; lỗi thì còn nguyên", async () => {
    await daCo(true);
    ghiDuoc = false;                                                  // cờ lưu đã tắt vẫn xem và xoá được
    await mo("documents");
    await bam("Xoá Hợp đồng vay tiền");
    let hop = await screen.findByRole("dialog", { name: "Xoá văn bản này?" });
    expect(hop.textContent).toContain("tối đa 14 ngày");
    await bam("Không xoá", hop);
    expect(docs.length).toBe(1);
    chen = (g) => (g.method === "DELETE" ? tra({ ma: "tam_loi", detail: "Chưa xoá được." }, 503) : undefined);
    await bam("Xoá tất cả");
    hop = await screen.findByRole("dialog", { name: "Xoá tất cả văn bản đã lưu?" });
    expect(hop.textContent).toContain("tối đa 14 ngày");
    await bam("Xoá tất cả", hop);
    expect(within(hop).getByRole("alert").textContent).toBe("Chưa xoá được.");
    expect(docs.length).toBe(1);
    chen = () => {};
    await bam("Xoá tất cả", hop);
    await screen.findByText("Chưa có văn bản nào");
    expect(docs).toEqual([]);
    expect(khoLuuTru()).toContain("draft-doc:u1:");                    // bản trên trình duyệt không bị xoá theo
  }, 40_000);

  it("mục ở thanh bên vẫn hiện khi tắt cờ lưu mà còn văn bản", async () => {
    await daCo(true);
    ghiDuoc = false;
    await mo("chat");
    expect((await screen.findAllByRole("link", { name: "Lịch sử soạn thảo" })).length).toBeGreaterThan(0);
  }, 40_000);
});

describe("xoá đoạn chat có văn bản đã lưu", () => {
  async function denHop() {
    await mo("chat");
    await soan("vay", "Bên cho vay");
    await luuDau();
    await screen.findByText("Đã lưu Bản 1");
    goi = [];
    const { chatActions } = await import("@/store/chat-store");
    const chat = chatActions.getChat("c1")!;
    const m = [...document.querySelectorAll<HTMLButtonElement>("aside button, button")].find((b) => /tùy chọn|tuỳ chọn|menu/i.test(b.getAttribute("aria-label") ?? "") && b.closest("li, div")?.textContent?.includes(chat.title));
    expect(m, "không thấy nút menu của đoạn chat").toBeTruthy();
    await act(async () => { fireEvent.click(m!); });
    const xoa = [...document.querySelectorAll<HTMLElement>("button, [role=menuitem]")].filter((b) => /^Xo[áa]|^Xóa/.test(b.textContent!.trim())).at(-1);
    await act(async () => { fireEvent.click(xoa!); });
    return screen.findByRole("dialog", { name: "Đoạn chat này có văn bản đã lưu" });
  }
  it("huỷ, rồi giữ văn bản: chỉ xoá chat", async () => {
    const hop = await denHop();
    expect(within(hop).getAllByRole("button").map((b) => b.textContent)).toEqual(["", "Huỷ", "Giữ văn bản", "Xoá cả văn bản"]);
    await bam("Huỷ", hop);
    expect(chats.length).toBe(1);
    expect(goi.some((g) => g.method === "DELETE")).toBe(false);
  }, 40_000);
  it("giữ văn bản thì chat mất, văn bản và bản đầy đủ còn", async () => {
    await bam("Giữ văn bản", await denHop());
    await waitFor(() => expect(chats.length).toBe(0));
    expect(docs.length).toBe(1);
    expect(khoLuuTru()).toContain("draft-doc:u1:");
  }, 40_000);
  it("xoá văn bản lỗi thì giữ chat và báo; thử lại thì xoá cả hai, văn bản trước", async () => {
    const hop = await denHop();
    chen = (g) => { if (g.method === "DELETE") throw new TypeError("mất mạng"); };
    await bam("Xoá cả văn bản", hop);
    expect(within(hop).getByRole("alert").textContent).toMatch(/Chưa xoá được văn bản nên đoạn chat vẫn được giữ/);
    expect(chats.length).toBe(1);
    chen = () => {}; goi = [];
    await bam("Xoá cả văn bản", hop);
    await waitFor(() => expect(chats.length).toBe(0));
    expect(docs).toEqual([]);
    expect(goi.filter((g) => g.method === "DELETE").map((g) => g.url.split("/")[2])).toEqual(["drafting", "chats"]);
    expect(khoLuuTru()).not.toContain("draft-doc:u1:");
  }, 40_000);
  it("chưa kiểm được có văn bản hay không thì không xoá gì", async () => {
    await mo("chat");
    await soan("vay", "Bên cho vay");
    await luuDau();
    await screen.findByText("Đã lưu Bản 1");
    const { XoaChat } = await import("@/components/chat/DraftLuu");
    chen = (g) => (g.url === "/api/drafting/docs" ? tra({ ma: "tam_loi", detail: "x" }, 503) : undefined);
    const xoa = vi.fn(async () => true);
    render(<XoaChat uid="u1" token={async () => "t"} ten="x" the={[docs[0].ma_the]} coLuu lichSu onXoa={xoa} onDong={() => {}} />);
    await screen.findByText(/nên chưa xoá gì/);
    expect(xoa).not.toHaveBeenCalled();
  }, 40_000);
});

describe("đổi người dùng trên cùng máy", () => {
  it.each(["đăng xuất", "đổi tài khoản"])("%s: không còn văn bản, bản nháp, bảng nhãn, cả trong bộ nhớ trang lẫn trình duyệt", async (cach) => {
    await mo("chat");
    const khung = await soan("vay", "Bên cho vay");
    await luuDau();
    await within(khung).findByText("Đã lưu Bản 1");
    await bam("Sửa thông tin");
    await screen.findByRole("button", { name: "Cập nhật" });
    dat("vay_ho_ten", "Tên ZQDangGo");
    sessionStorage.setItem("review-map:0123", JSON.stringify({ "[CA_NHAN_1]": "Tên ZQNhan" }));
    chats = []; docs = [];
    const { getState } = await import("@/store/chat-store").then((m) => ({ getState: (m as unknown as { chatActions: { getChat: (i: string) => unknown } }).chatActions }));
    await act(async () => { auth.nghe!(cach === "đăng xuất" ? null : nguoi("u2")); });
    await waitFor(() => expect(getState.getChat("c1")).toBeFalsy());
    const con = `${khoLuuTru()}${JSON.stringify({ ...localStorage })}${document.body.innerHTML}${[...document.querySelectorAll("input, textarea")].map((e) => (e as HTMLInputElement).value).join()}`;
    for (const x of ["ZQ", "review-map:", "draft:u1", "draft-doc:u1", KHOAN.so_tien, "73.519.264"]) expect(con.includes(x), x).toBe(false);
  }, 40_000);

  it("việc còn dở của người trước không ghi thêm gì sau khi đăng xuất", async () => {
    const { datChuPhien, chuPhien } = await import("@/lib/chu-phien");
    const { catVanBan } = await import("@/lib/draft-doc");
    datChuPhien("u1"); datChuPhien(null);
    const vb: VanBan = { id: "0", loai: "vay", ten: "x", ban: [] };
    expect(catVanBan("u1", vb)).toBe(false);
    datChuPhien("u2");
    expect(catVanBan("u1", vb)).toBe(false);
    expect(chuPhien()).toBe("u2");
    expect(khoLuuTru()).not.toContain("draft-doc");
    expect(doiMa("u1", "0", "1")).toBe(false);
  });

  const hoiQuyen = () => goi.filter((g) => g.url === "/api/drafting/storage").length;
  const dauQuyen = () => Object.keys({ ...localStorage }).filter((k) => k.startsWith("draft-quyen"));

  it("đăng xuất đúng lúc khung văn bản vừa hiện, trước khi khung kịp hỏi quyền lưu: không hỏi, không để lại dấu vết; đăng nhập lại thì hỏi lại", async () => {
    ghiDuoc = false;
    await mo("chat");
    await waitFor(() => expect(dauQuyen()).toEqual(["draft-quyen:u1"]));
    let truoc = -1;
    // Trang vừa vẽ khung thì báo đăng xuất ngay: hiệu ứng của khung chưa chạy
    const rinh = new MutationObserver(() => {
      if (truoc >= 0 || !document.querySelector('[role=dialog][aria-labelledby$="-ten"]')) return;
      truoc = hoiQuyen();
      auth.nghe?.(null);
    });
    rinh.observe(document.body, { childList: true, subtree: true });
    await soan("vay", "Bên cho vay").catch(() => null);                                // khung có thể đã đóng vì đăng xuất
    await waitFor(() => expect(truoc).toBeGreaterThan(0));
    rinh.disconnect();
    await act(async () => { await new Promise((r) => setTimeout(r, 50)); });
    expect(hoiQuyen()).toBe(truoc);
    expect(dauQuyen()).toEqual([]);
    cleanup();

    ghiDuoc = true; goi = [];
    chats = [{ _id: "c1", title: "Chat một", title_source: "auto", pinned: false, messages: [] }];
    await mo("chat");
    const khung = await soan("vay", "Bên cho vay");
    expect(await within(khung).findByRole("button", { name: "Lưu vào tài khoản" })).toBeTruthy();
    expect(hoiQuyen()).toBe(1);
  }, 40_000);

  it("xoá một văn bản, đăng xuất trước khi máy chủ trả lời: không ghi lại dấu vết", async () => {
    const { xoaDaLuu } = await import("@/lib/draft-luu");
    docs = [{ id: "a1", ma_the: "m1", loai: "vay", mo_duoc: true, ban: [] }];
    await mo("chat");
    await waitFor(() => expect(dauQuyen()).toEqual(["draft-quyen:u1"]));
    let tha = () => {};
    const cho = new Promise<void>((ok) => { tha = ok; });
    vi.stubGlobal("fetch", vi.fn(async (i: RequestInfo | URL, init?: RequestInit) => { if (init?.method === "DELETE") await cho; return mayChu(i, init); }));
    const truoc = hoiQuyen(), xoa = xoaDaLuu("u1", async () => "tok-u1", "a1");
    await act(async () => { auth.nghe!(null); });
    expect(dauQuyen()).toEqual([]);
    tha();
    expect(await xoa).toBeNull();
    await waitFor(() => expect(hoiQuyen()).toBe(truoc + 1));                              // xoá xong vẫn hỏi lại như cũ, chỉ không ghi
    await act(async () => { await new Promise((r) => setTimeout(r, 50)); });
    expect(docs).toEqual([]);
    expect(dauQuyen()).toEqual([]);
  }, 40_000);

  it.each([["bình thường", false], ["trình duyệt chặn sessionStorage", true]] as const)("đăng nhập, %s: vẫn hỏi máy chủ và nhớ quyền", async (_t, chan) => {
    const { chuPhien } = await import("@/lib/chu-phien");
    if (chan) vi.spyOn(window, "sessionStorage", "get").mockImplementation(() => { throw new DOMException("chặn", "SecurityError"); });
    await mo("chat");
    await waitFor(() => expect(dauQuyen()).toEqual(["draft-quyen:u1"]));
    expect(chuPhien()).toBe(chan ? null : "u1");
    expect(hoiQuyen()).toBe(1);
    expect(goi.find((g) => g.url === "/api/drafting/storage")!.toan).toContain("tok-u1");
    expect((await screen.findAllByRole("link", { name: "Lịch sử soạn thảo" })).length).toBeGreaterThan(0);
  }, 40_000);
});

describe("DRAFTING_USERS: tài khoản không được soạn, trên bản build có bật soạn thảo", () => {
  const TRA_LOI = [{ type: "meta", action: "proceed", passages: [] }, { type: "token", text: "Theo quy định thì được." }, { type: "done" }];
  const DAU_VET = /soạn|văn bản của tôi|lưu vào tài khoản|sửa thông tin|xem văn bản|mẫu (?:thử nghiệm|nháp)/i;
  /** Mọi chữ người dùng thấy hoặc máy đọc màn hình đọc, kể cả nhãn và gợi ý trong ô nhập. */
  const chuTrang = () => [document.body.textContent, ...[...document.querySelectorAll("*")].flatMap((e) => ["aria-label", "title", "placeholder"].map((a) => e.getAttribute(a) ?? ""))].join("\n");
  const roiTrang = async () => { await act(async () => { auth.nghe?.(null); }); cleanup(); };
  async function hoi(cau: string) {
    suKien = TRA_LOI;
    const truoc = goi.filter((g) => g.url === "/api/stream").length;
    await waitFor(() => expect(document.querySelector<HTMLTextAreaElement>("form textarea")?.disabled).toBe(false), { timeout: 5000 });
    fireEvent.change(document.querySelector("form textarea")!, { target: { value: cau } });
    await act(async () => { fireEvent.submit(document.querySelector("form textarea")!.closest("form")!); });
    await waitFor(() => expect(goi.filter((g) => g.url === "/api/stream").length).toBe(truoc + 1));
    return goi.filter((g) => g.url === "/api/stream").at(-1)!.body as Record<string, unknown>;
  }

  it.each([["máy chủ trả lời", false], ["hỏi quyền bị lỗi", true]] as const)("người chưa từng được soạn, %s: không dấu vết, không lấy mẫu", async (_t, loi) => {
    duoc = false; ghiDuoc = false;
    if (loi) chen = (g) => (g.url === "/api/drafting/storage" ? tra({}, 503) : undefined);
    await mo("chat");
    await waitFor(() => expect(goi.some((g) => g.url === "/api/drafting/storage")).toBe(true));
    await act(async () => {});
    expect(chuTrang()).not.toMatch(DAU_VET);
    const body = await hoi("Vay tiền không trả thì sao?");
    if (!loi) for (const k of ["ho_tro_the", "the_dang_mo"]) expect(k in body, k).toBe(false);       // đúng như bản tắt cờ
    await waitFor(() => expect(JSON.stringify(chats)).toContain("Theo quy định thì được."), { timeout: 5000 });
    expect(chuTrang()).not.toMatch(DAU_VET);
    expect(goi.some((g) => g.url.includes("/types/"))).toBe(false);
    expect(JSON.stringify({ ...localStorage })).not.toContain("draft");
  }, 30_000);

  it("người đã rời danh sách: chat không còn thẻ; trang văn bản vẫn mở, tải, xoá, không sửa", async () => {
    await mo("chat");
    await soan("vay", "Bên cho vay");
    await luuDau();
    await screen.findByText("Đã lưu Bản 1");
    await roiTrang();

    duoc = false; ghiDuoc = false; goi = [];
    await mo("chat");
    await screen.findAllByRole("link", { name: "Lịch sử soạn thảo" });
    expect(await screen.findByText("Đã tạo hợp đồng vay tiền.")).toBeTruthy();                       // tin nhắn cũ còn là chữ thường
    expect(document.querySelector("[data-truong]")).toBeNull();
    for (const ten of [/Xem văn bản/, /Sửa thông tin/, /Tải Word/, /Lưu vào tài khoản/]) expect(screen.queryByRole("button", { name: ten }), String(ten)).toBeNull();
    const body = await hoi("Vay tiền không trả thì sao?");
    for (const k of ["ho_tro_the", "the_dang_mo"]) expect(k in body, k).toBe(false);
    expect(goi.some((g) => g.url.includes("/types/"))).toBe(false);
    await roiTrang();

    sessionStorage.clear();                                                                         // máy khác: phải dựng lại từ tài khoản
    await mo("documents");
    const dong = await within(await screen.findByRole("list", { name: "Văn bản đã lưu" })).findByRole("listitem");
    expect(within(dong).getAllByRole("button").map((b) => b.textContent)).toEqual(["Mở", "Tải Word", "Xoá"]);
    await bam(/^Mở/, dong);
    const khung = await screen.findByRole("dialog", { name: "Hợp đồng vay tiền" });
    expect(khung.textContent).toContain(CHO_VAY.cho_vay_ho_ten);
    expect(within(khung).queryByRole("button", { name: /Sửa/ })).toBeNull();
    await bam("Tải Word", khung);
    const thieu = screen.queryAllByRole("dialog").find((d) => d !== khung);
    if (thieu) await act(async () => { fireEvent.click(within(thieu).getAllByRole("button").find((b) => /^(?:Vẫn )?[Tt]ải/.test(b.textContent!))!); });
    await waitFor(() => expect(tep.length).toBe(1), { timeout: 10_000 });
    await bam(/^Xoá Hợp đồng/, dong);
    await bam("Xoá", await screen.findByRole("dialog", { name: "Xoá văn bản này?" }));
    await screen.findByText("Chưa có văn bản nào");
    expect(docs).toEqual([]);
    expect(document.body.textContent).not.toMatch(/bạn soạn trong đoạn chat/i);
  }, 60_000);

  it("người ngoài danh sách gõ thẳng /documents: về chat, không nhắc gì tới văn bản, không hỏi danh sách", async () => {
    ghiDuoc = false; duoc = false;
    let tha = () => {};
    const cho = new Promise<void>((ok) => { tha = ok; });
    vi.stubGlobal("fetch", vi.fn(async (i: RequestInfo | URL, init?: RequestInit) => { if (String(i) === "/api/drafting/storage") await cho; return mayChu(i, init); }));
    const [{ AuthProvider }, { default: Trang }] = await Promise.all([import("@/hooks/useAuth"), import("@/app/documents/page")]);
    render(<AuthProvider><Trang /></AuthProvider>);
    const sach = () => expect(document.body.textContent).not.toMatch(/văn bản|soạn/i);
    sach();                                                                     // chưa đăng nhập
    await act(async () => { auth.nghe!(nguoi("u1")); });
    sach(); expect(chuyenTrang).not.toHaveBeenCalled();                          // đang hỏi máy chủ
    await act(async () => { tha(); });
    await waitFor(() => expect(chuyenTrang).toHaveBeenCalledWith("/chat"));
    sach(); expect(goi.some((g) => g.url.startsWith("/api/drafting/docs"))).toBe(false);
  }, 40_000);

  it("đăng xuất khi máy chủ chưa trả lời: câu trả lời về muộn không ghi lại dấu vết", async () => {
    let tha = () => {};
    const cho = new Promise<void>((ok) => { tha = ok; });
    vi.stubGlobal("fetch", vi.fn(async (i: RequestInfo | URL, init?: RequestInit) => { if (String(i) === "/api/drafting/storage") await cho; return mayChu(i, init); }));
    const { quenTinhTrang, taiTinhTrang } = await import("@/lib/draft-luu");
    const hoi = taiTinhTrang("u1", async () => "tok");
    quenTinhTrang(null);
    tha();
    expect((await hoi).soan).toBe(true);
    expect(JSON.stringify({ ...localStorage })).not.toContain("draft-quyen");
  });

  it("người được soạn đăng xuất, người ngoài danh sách vào cùng trình duyệt: không còn dấu vết", async () => {
    await mo("chat");
    await soan("vay", "Bên cho vay");
    await roiTrang();
    expect(Object.keys({ ...localStorage, ...sessionStorage }).filter((k) => /draft/.test(k))).toEqual([]);
    duoc = false; ghiDuoc = false; chats = []; goi = [];
    await mo("chat", "u2");
    await waitFor(() => expect(goi.some((g) => g.url === "/api/drafting/storage")).toBe(true));
    await act(async () => {});
    expect(chuTrang()).not.toMatch(DAU_VET);
    expect(JSON.stringify({ ...localStorage, ...sessionStorage })).not.toMatch(/draft|u1/);
  }, 40_000);

  it("người được soạn: hỏi quyền bị lỗi thì thẻ và mục văn bản vẫn còn", async () => {
    await mo("chat");
    await soan("vay", "Bên cho vay");
    const nho = localStorage.getItem("draft-quyen:u1");
    expect(nho).toBe("soan");
    await roiTrang();
    localStorage.setItem("draft-quyen:u1", nho!);                                                    // tải lại trang, không phải đăng xuất
    chen = (g) => (g.url === "/api/drafting/storage" ? tra({}, 503) : undefined);
    goi = [];
    await mo("chat");
    expect(await screen.findByRole("group", { name: "Hợp đồng vay tiền" })).toBeTruthy();              // thẻ file, không phải chữ thường
    expect((await screen.findAllByRole("link", { name: "Lịch sử soạn thảo" })).length).toBeGreaterThan(0);
    expect((await hoi("Vay tiền không trả thì sao?")).ho_tro_the).toBe(true);
  }, 40_000);
});
