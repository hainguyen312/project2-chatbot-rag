// @vitest-environment jsdom
/**
 * Test spy (docs/specs/drafting-v1/05-eval.md mục 4): chạy đúng trang chat, điền mọi ô bằng giá trị giả có dấu riêng, rồi gửi tiếp tin nhắn, đóng, mở lại.
 * Không giá trị nào trong thẻ được có trong request (địa chỉ, header, body), bản lưu chat hay log trình duyệt. Chỗ duy nhất được có là sessionStorage.
 */
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { MauVanBan } from "@/lib/draft-form";
import { coDinhNguon, nguonSach, soiChuoi, soiGoi, traNguon, type Cap } from "./khong-lot";
import KHAI_BAO from "./fixtures/draft-vay.json";
import KHAI_BAO_NO from "./fixtures/draft-xac-nhan-no.json";
import KHAI_BAO_UQ from "./fixtures/draft-uy-quyen.json";
import { MAU_MOI } from "./mau-moi";
import { dongLichSu, type ThoLichSu } from "@/lib/draft-lich-su";

vi.hoisted(() => { process.env.NEXT_PUBLIC_DRAFTING = "1"; });

const user = { uid: "u1" };
// ViewTransition chỉ có trong bản React của Next
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
vi.mock("@/hooks/useAuth", () => ({ useAuth: () => ({ user, loading: false, configured: true, getIdToken: async () => "tok", signOut: async () => {} }) }));
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: () => null }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: ({ answers }: { answers: number }) => <i data-testid="mascot" data-answers={answers} /> }));

const VAY = KHAI_BAO as unknown as MauVanBan, NO = KHAI_BAO_NO as unknown as MauVanBan;
/** Giá trị giả, mỗi ô một dấu riêng, không trùng thứ gì trong giao diện hay tin nhắn. */
const GIA_VAY: Record<string, string> = {
  so_tien: "73519264", ngay_giao: "27/08/2031", so_tai_khoan: "918273645546372", ngan_hang: "NGANHANGZQ", thoi_han_thang: "37", bao_truoc_ngay: "43", lai_suat: "17,31",
  muc_dich: "MUCDICHZQ", cho_vay_ho_ten: "Tên ZQChoVay", cho_vay_nam_sinh: "1957", cho_vay_can_cuoc: "010203040507", cho_vay_dia_chi: "DIACHIZQMOT", cho_vay_dien_thoai: "0918273641",
  vay_ho_ten: "Tên ZQVay", vay_nam_sinh: "1963", vay_can_cuoc: "070605040301", vay_dia_chi: "DIACHIZQHAI", vay_dien_thoai: "0987612345", ngay_ky: "19/08/2031", noi_ky: "NOIKYZQ",
};
const CHON_VAY: Record<string, string> = { hinh_thuc_giao: "chuyen_khoan", thoi_han_kieu: "theo_thang", cach_tra: "hang_thang", co_lai: "co", tra_truoc_han: "den_ngay_tra" };
const CHUNG = Object.fromEntries(Object.entries(GIA_VAY).filter(([k]) => NO.truong.some((t) => t.id === k)));
const GIA_NO: Record<string, string> = { ...CHUNG, ngay_nhan_tien: "17/08/2013", goc_ban_dau: "91735284", ngay_giay_cu: "16/08/2013", ngay_den_han_cu: "14/09/2015", lai_con_no: "5172839", ngay_ky_dau: "27/09/2031", so_ky: "37" };
const CHON_NO = { giay_cu: "hop_dong", tinh_trang: "qua_han", lai_cu: "co", cach_tra: "hang_thang", co_lai: "co", tra_truoc_han: "den_ngay_tra" };
const GIA_UQ: Record<string, string> = {
  mo_ta_viec: "VIECUYQUYENZQ", noi_lam: "NOILAMZQ", ngay_het_han: "@", uq_ho_ten: "Tên ZQGiao", uq_nam_sinh: "1957", uq_can_cuoc: "010203040507", uq_dia_chi: "DIACHIZQMOT", uq_dien_thoai: "0918273641",
  duq_ho_ten: "Tên ZQNhan", duq_nam_sinh: "1963", duq_can_cuoc: "070605040301", duq_dia_chi: "DIACHIZQHAI", duq_dien_thoai: "0987612345",
};
{ const d = new Date(); d.setMonth(d.getMonth() + 5, 17); GIA_UQ.ngay_het_han = [d.getDate(), d.getMonth() + 1, d.getFullYear()].map((n) => String(n).padStart(2, "0")).join("/"); }
const CHON_UQ: Record<string, string> = { loai_viec: "nop_nhan", thu_lao: "khong", thoi_han_kieu: "den_ngay", uy_quyen_lai: "khong", nguoi_ky: "hai" };
/** Mẫu thêm sau: ô chọn và ô điền tách từ một bảng giá trị (mau-moi.ts). */
const MOI = Object.entries(MAU_MOI).map(([ma, m]) => {
  const chon = new Set(m.mau.truong.filter((t) => t.kieu === "chon").map((t) => t.id)), tach = (co: boolean) => Object.fromEntries(Object.entries(m.spy).filter(([k]) => chon.has(k) === co));
  return { ma, mau: m.mau, gia: tach(false), chon: tach(true) };
});
let VAI = "Bên cho vay";
let GIA = GIA_VAY, CHON = CHON_VAY;
const dang = (g: string) => [g, g.replace(",", "."), g.replace(/\B(?=(\d{3})+$)/g, "."), g.split("/").reverse().join("-"), g.split("/").join("-"), encodeURIComponent(g), g.normalize("NFD")];
/** "37", "43" quá ngắn để tìm trong mọi chuỗi: soi chúng ở các ô JSON riêng. */
const DAU: Cap[] = [...Object.entries(GIA_VAY), ...Object.entries(GIA_NO), ...Object.entries(GIA_UQ), ...MOI.flatMap((m) => Object.entries(m.gia)), ["da_tra", "18216020"] as const].filter(([, g]) => g.length > 3).flatMap(([o, g]) => dang(g).map((d) => [o, d] as const));      // 18216020: số đã trả mà app tự tính
/** Ô phải thành nhãn trước khi gửi rà soát. */
const DINH_DANH = VAY.truong.filter((t) => t.nhan_che && t.nhan_che !== "quy_tac").map((t) => t.id);
const MA_O = [GIA_VAY, GIA_NO, GIA_UQ, CHON_VAY, CHON_NO, CHON_UQ, ...MOI.flatMap((m) => [m.gia, m.chon])].flatMap((x) => Object.keys(x)).concat("da_tra");

type Goi = { url: string; method: string; toan: string; body: unknown };
let goi: Goi[] = [], log: string[] = [], luu: { messages: unknown[] }, suKien: object[] = [];
const ok = (d: unknown) => new Response(JSON.stringify(d), { status: 200, headers: { "Content-Type": "application/json" } });

async function mayChu(input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
  const url = String(input), method = init?.method ?? "GET", raw = init?.body instanceof FormData ? JSON.stringify(Object.fromEntries(init.body as unknown as Iterable<[string, string]>))
    : typeof init?.body === "string" ? init.body : init?.body ? "KHÔNG PHẢI CHUỖI" : "";
  goi.push({ url, method, toan: `${method} ${url} ${JSON.stringify(init?.headers ?? {})} ${raw}`, body: raw ? JSON.parse(raw) : null });
  const chat = () => ({ _id: "c1", title: "Cuộc trò chuyện 1", title_source: "auto", pinned: false, ...luu });
  if (url === "/api/chats" && method === "GET") return ok({ chats: [chat()] });
  if (url === "/api/chats/c1") { Object.assign(luu, JSON.parse(raw)); return ok({ chat: chat() }); }
  if (url === "/api/drafting/storage") return ok({ ghi_duoc: false, con_van_ban: false, dong_y: null, soan: true });
  if (url === "/api/drafting/types/vay") return ok({ ...VAY, ra_soat: "vay" });
  if (url === "/api/drafting/types/xac_nhan_no") return ok({ ...NO, ra_soat: "vay" });
  if (url === "/api/drafting/types/uy_quyen_don_gian") return ok({ ...KHAI_BAO_UQ, ra_soat: null });
  const moi = MOI.find((m) => url === `/api/drafting/types/${m.ma}`);
  if (moi) return ok({ ...moi.mau, ra_soat: MAU_MOI[moi.ma].khong_ra_soat ? null : moi.ma });
  if (url === "/api/review/prepare") return ok(CHUAN_BI);
  if (url === "/api/review") return new Response(`data: ${JSON.stringify(KET_QUA)}\n\n`, { status: 200 });
  if (url.endsWith("/settings")) return ok({ mode: "off" });
  if (url === "/api/stream") return new Response(suKien.map((e) => `data: ${JSON.stringify(e)}\n\n`).join(""), { status: 200 });
  return ok({});
}

/** Máy chủ chỉ thấy nhãn, không có gì để trả trong anh_xa. */
const CHUAN_BI = {
  draft_id: "d1", het_han_sau_giay: 1800, loai_hop_dong: { ma: "khac", ten: "Loại khác", phu: [], do_tin_cay: "thap", nguon: "code", trich_dan: null, muc_ho_tro: "chung", ten_goi_y: null },
  cac_loai: [{ ma: "vay", ten: "Hợp đồng vay" }, { ma: "khac", ten: "Loại khác" }], xac_nhan_loai: true, vai_tro_chuan: [], ben_goi_y: "ben_vay", ngay_ky: null, warnings: [], so_nhan: { CA_NHAN: 2 },
  cac_ben: [["ben_cho_vay", "Bên cho vay", 1], ["ben_vay", "Bên vay", 2]].map(([ma, ten, n]) => ({ ma, ten, vai_tro_text: ten, bi_danh: null, nhan: `[CA_NHAN_${n}]`, loai_chu_the: "ca_nhan", trich_dan: "" })),
  anh_xa: {},
};
const KET_QUA = { type: "result", version: 2, loai_van_ban: "Hợp đồng vay", tieu_de: "", tom_tat: "[CA_NHAN_1] cho [CA_NHAN_2] vay tiền.", cac_ben: [], y_chinh: [], canh_bao: [], history_id: "0123456789abcdef0123456789abcdef" };

const DIEN = { type: "draft", the: "dien", loai: "vay", ten: "hợp đồng vay tiền", loi: "Bạn muốn soạn hợp đồng vay tiền.", vai_tro: null, goi_y: {} };
const TRA_LOI = [{ type: "meta", action: "proceed", passages: [] }, { type: "token", text: "Theo quy định thì được." }, { type: "done" }];

beforeEach(async () => {
  coDinhNguon();
  GIA = GIA_VAY; CHON = CHON_VAY; VAI = "Bên cho vay";
  goi = []; log = []; luu = { messages: [] };
  sessionStorage.clear(); localStorage.clear();
  vi.stubGlobal("fetch", vi.fn(mayChu));
  vi.stubGlobal("matchMedia", () => ({ matches: false, addEventListener: () => {}, removeEventListener: () => {} }));
  Element.prototype.scrollIntoView = () => {};
  for (const k of ["log", "info", "warn", "error", "debug"] as const) vi.spyOn(console, k).mockImplementation((...a) => { log.push(a.map(String).join(" ")); });
  tep = [];
  let cho: Blob | null = null;
  URL.createObjectURL = (b) => { cho = b as Blob; return "blob:thu"; };
  URL.revokeObjectURL = () => {};
  HTMLAnchorElement.prototype.click = function () { expect(this.href).toBe("blob:thu"); tep.push({ ten: this.download, blob: cho! }); };
  navigator.sendBeacon = vi.fn((u, d) => { goi.push({ url: String(u), method: "BEACON", toan: `${u} ${d}`, body: null }); return true; });
});
afterEach(async () => {
  cleanup();
  const { chatActions } = await import("@/store/chat-store");
  await chatActions.setUserId(null);
  traNguon();
  vi.unstubAllGlobals(); vi.restoreAllMocks();
});

async function moTrang() {
  const { default: ChatPage } = await import("@/app/chat/page");
  render(<ChatPage />);
  await waitFor(() => expect(goi.some((g) => g.url === "/api/chats")).toBe(true));
}
async function gui(cau: string, ra: object[]) {
  suKien = ra;
  const truoc = goi.filter((g) => g.url === "/api/stream").length;
  fireEvent.change(document.querySelector("form textarea")!, { target: { value: cau } });
  await act(async () => { fireEvent.submit(document.querySelector("form textarea")!.closest("form")!); });
  await waitFor(() => expect(goi.filter((g) => g.url === "/api/stream").length).toBe(truoc + 1));
  return goi.filter((g) => g.url === "/api/stream").at(-1)!.body as Record<string, unknown>;
}
let tep: { ten: string; blob: Blob }[] = [];
async function taiWord(khung: HTMLElement, ten = /^hop-dong-vay-tien-\d{4}-\d\d-\d\d-ban-\d\.docx$/) {
  await waitFor(() => expect(khung.textContent).toContain("Đã tải về máy bạn."), { timeout: 10_000 });      // đã tự tải xong
  const n = tep.length;
  fireEvent.click(within(khung).getByRole("button", { name: "Tải Word" }));
  await waitFor(() => expect(tep.length).toBe(n + 1), { timeout: 10_000 });
  expect(tep[n].ten).toMatch(ten);
  expect(tep[n].blob.size).toBeGreaterThan(5000);
  await waitFor(() => expect(within(khung).getByRole("button", { name: "Tải Word" })).toBeTruthy());
}
const o = (id: string) => document.querySelector<HTMLInputElement>(`[data-truong="${id}"] input:not([type=radio])`);
/** Bấm mở mọi nhóm [+ Thêm thông tin], như người dùng làm để điền ô đang gập. */
const moThem = () => { for (const b of document.querySelectorAll<HTMLElement>("form button[aria-expanded=false]")) if (b.textContent!.startsWith("+ Thêm thông tin")) fireEvent.click(b); };
async function dienHet() {
  fireEvent.click(await screen.findByRole("radio", { name: VAI }));
  for (const [id, ma] of Object.entries(CHON)) fireEvent.click(document.querySelector(`[data-truong="${id}"] input[value="${ma}"]`)!);
  moThem();
  for (const [id, g] of Object.entries(GIA)) {
    expect(o(id), `không có ô ${id}`).toBeTruthy();
    fireEvent.change(o(id)!, { target: { value: g } });
    fireEvent.blur(o(id)!);
  }
}

/** Mọi khoá trong JSON (đệ quy), để bắt cả ô có giá trị quá ngắn. */
function khoaJson(x: unknown): string[] {
  return x && typeof x === "object" ? Object.entries(x).flatMap(([k, v]) => [k, ...khoaJson(v)]) : [];
}
function sach() {
  const khongMayChu = goi.filter((g) => !g.url.startsWith("/api/drafting/types/"));
  expect(khongMayChu.length).toBeGreaterThan(3);
  soiGoi(goi, DAU);
  for (const g of goi) for (const k of khoaJson(g.body)) expect(MA_O.includes(k), `khoá ô ${k} trong ${g.url}`).toBe(false);
  soiChuoi("bản lưu chat", JSON.stringify(luu), DAU);
  soiChuoi("log", log.join("\n"), DAU);
  // Thẻ file trong đoạn chat chỉ có đúng các khoá này; lịch sử đọc từ đó
  const tep = (luu.messages as { draft_file?: object }[]).flatMap((m) => (m.draft_file ? [m.draft_file] : []));
  for (const f of tep) for (const k of Object.keys(f)) expect(["id", "loai", "ten", "tao_luc", "sua_luc"], k).toContain(k);
  const ls = dongLichSu([{ _id: "c1", messages: luu.messages } as ThoLichSu]);
  expect(ls.length).toBe(tep.length);
  soiChuoi("lịch sử soạn thảo", JSON.stringify(ls), DAU);
  soiChuoi("localStorage", JSON.stringify({ ...localStorage }), DAU);
}

describe("giá trị trong thẻ không rời trình duyệt", () => {
  it("UUID và giờ máy cố định không chứa giá trị giả nào", () => nguonSach(DAU));

  it("điền mọi ô, bấm tạo, hỏi tiếp, nói đóng, bấm đóng, hoàn tác", async () => {
    await moTrang();
    await gui("soạn hợp đồng vay tiền", [DIEN, { type: "done" }]);
    await dienHet();
    fireEvent.click(screen.getByRole("button", { name: "Tạo văn bản" }));
    const khung = await screen.findByRole("dialog", { name: "Hợp đồng vay tiền" });
    expect(khung.textContent).toContain("Mẫu thử nghiệm, chưa được người có chuyên môn luật duyệt");
    expect(khung.textContent).toContain(GIA.vay_ho_ten);
    await waitFor(() => { for (const m of screen.getAllByTestId("mascot")) expect(m.dataset.answers).toBe("1"); });
    // Tải Word: nội dung chỉ nằm trong blob: của trình duyệt, tên file không có tên người
    await taiWord(khung);
    sach();
    // Sửa rồi cập nhật ra Bản 2, xem lại Bản 1, tải Word của Bản 1
    fireEvent.click(within(khung).getByRole("button", { name: "Sửa thông tin" }));
    await screen.findByRole("button", { name: "Cập nhật" });
    expect(screen.queryByRole("dialog")).toBeNull();
    fireEvent.change(o("muc_dich")!, { target: { value: "MUCDICHZQHAI" } });
    fireEvent.click(screen.getByRole("button", { name: "Cập nhật" }));
    const hai = await screen.findByRole("dialog", { name: "Hợp đồng vay tiền" });
    expect(hai.textContent).toContain("MUCDICHZQHAI");
    fireEvent.change(within(hai).getByRole("combobox", { name: "Phiên bản" }), { target: { value: "1" } });
    expect(hai.textContent).toContain("Mục đích vay: MUCDICHZQ.");
    await taiWord(hai);
    for (const m of screen.getAllByTestId("mascot")) expect(m.dataset.answers).toBe("1");        // cập nhật không mừng lại
    fireEvent.keyDown(hai, { key: "Escape" });
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Xem văn bản" }));
    expect((JSON.stringify(luu).match(/"draft_file":/g) ?? []).length).toBe(1);
    sach();
    // Mở thẻ sửa lại để đi tiếp các bước đóng, hoàn tác
    fireEvent.click(screen.getByRole("button", { name: "Xem văn bản" }));
    fireEvent.click(await screen.findByRole("button", { name: "Sửa thông tin" }));
    await screen.findByRole("button", { name: "Cập nhật" });
    // Phép thử có tác dụng: giá trị thật sự đã được nhận và cất ở chỗ duy nhất được phép
    const cat = JSON.stringify({ ...sessionStorage });
    for (const g of Object.values(GIA)) expect(cat.includes(g) || cat.includes(g.replace(/\B(?=(\d{3})+$)/g, ".")), g).toBe(true);
    sach();

    const body = await gui("Vay tiền không trả thì sao?", TRA_LOI);
    expect(body.the_dang_mo).toEqual({ id: expect.any(String), the: "dien", loai: "vay", luot: 1, ung_vien: [] });
    await waitFor(() => expect(JSON.stringify(luu)).toContain("Theo quy định thì được."), { timeout: 4000 });
    sach();

    await waitFor(() => expect(document.querySelector<HTMLTextAreaElement>("form textarea")!.disabled).toBe(false), { timeout: 5000 });
    await gui("thôi khỏi", [{ ...DIEN, the: "huy", loi: "x" }, { type: "done" }]);
    fireEvent.click(await screen.findByRole("button", { name: "Điền tiếp" }));
    expect(o("vay_ho_ten")!.value).toBe(GIA.vay_ho_ten);
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Đóng thẻ" })); });
    await waitFor(() => expect(Object.keys(sessionStorage).some((k) => k.startsWith("draft:"))).toBe(false));
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Hoàn tác" })); });
    await waitFor(() => expect(o("vay_ho_ten")?.value).toBe(GIA.vay_ho_ten));
    sach();
  }, 30_000);

  it("rà soát: chưa đồng ý thì không gửi gì; đồng ý thì gửi đúng bản đang xem, một lần, một nơi", async () => {
    await moTrang();
    await gui("soạn hợp đồng vay tiền", [DIEN, { type: "done" }]);
    await dienHet();
    fireEvent.click(screen.getByRole("button", { name: "Tạo văn bản" }));
    const khung = await screen.findByRole("dialog", { name: "Hợp đồng vay tiền" });
    expect(khung.textContent).toContain("In 2 bản, hai bên ký nháy từng trang và ký tên ở trang cuối.");
    const nut = within(khung).getByRole("button", { name: "Rà soát bản này" });
    fireEvent.click(nut);
    expect(within(khung).getByRole("group", { name: "Gửi Bản 1 để rà soát" }).textContent)
      .toMatch(/trình duyệt thay họ tên, năm sinh, số căn cước, địa chỉ, điện thoại, số tài khoản, ngân hàng và nơi ký bằng nhãn .*Giá trị thật ở lại trình duyệt này\..*Ô Mục đích vay vẫn được gửi nguyên chữ vì cần để rà soát/);
    fireEvent.click(within(khung).getByRole("button", { name: "Không gửi" }));
    expect(document.activeElement).toBe(nut);
    expect(goi.some((g) => g.url.startsWith("/api/review"))).toBe(false);
    sach();

    fireEvent.click(nut);
    await act(async () => { fireEvent.click(within(khung).getByRole("button", { name: "Đồng ý, gửi rà soát" })); });
    const the = await screen.findByRole("form", { name: "Xác nhận trước khi rà soát" });
    const gui1 = goi.filter((g) => g.url === "/api/review/prepare");
    expect(gui1.length).toBe(1);
    expect(Object.keys(gui1[0].body as object)).toEqual(["text"]);
    const chu = (gui1[0].body as { text: string }).text;
    soiChuoi("bản gửi rà soát", chu, DINH_DANH.flatMap((id) => dang(GIA[id]).map((d) => [id, d] as const)));
    expect(chu).toContain("Họ và tên: [CA_NHAN_1]");
    expect(chu).toContain("Ông/Bà [CA_NHAN_2]");
    expect(chu).toContain(`Mục đích vay: ${GIA.muc_dich}.`);
    expect(chu).not.toMatch(/Mẫu (nháp|thử nghiệm)/);
    // Tên thật vẫn hiện trên thẻ nhờ bảng nhãn ở trình duyệt, dù máy chủ không trả bảng nào
    expect(the.textContent).toContain(GIA.vay_ho_ten);
    // Thẻ nằm ngay dưới thẻ file, chọn sẵn loại và bên theo thẻ soạn
    expect(screen.getByRole("button", { name: "Xem văn bản" }).compareDocumentPosition(the) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(within(the).getByRole<HTMLSelectElement>("combobox").value).toBe("vay");
    expect(within(the).getByRole<HTMLInputElement>("radio", { name: /^Bên cho vay/ }).checked).toBe(true);
    expect(goi.some((g) => g.url === "/api/review")).toBe(false);
    await act(async () => { fireEvent.click(within(the).getByRole("button", { name: "Rà soát" })); });
    await waitFor(() => expect(JSON.stringify(luu)).toContain("review_result"));
    expect(goi.find((g) => g.url === "/api/review")!.body).toMatchObject({ draft_id: "d1", party: "[CA_NHAN_1]", contract_type: "vay" });
    await waitFor(() => expect(document.body.textContent).toContain(`${GIA.cho_vay_ho_ten} cho ${GIA.vay_ho_ten} vay tiền.`));
    goi = goi.filter((g) => g !== gui1[0]);                       // request đã được đồng ý có các điều khoản và mục đích vay; mọi chỗ khác vẫn sạch
    sach();
  }, 30_000);

  it("giá trị bóc từ tin nhắn vào ô nhưng không vào tin nhắn của trợ lý; đăng xuất thì xoá", async () => {
    await moTrang();
    await gui("soạn hợp đồng vay tiền", [{ ...DIEN, vai_tro: "ben_vay", goi_y: { so_tien: "73519264", lai_suat: "17.31" } }, { type: "done" }]);
    await waitFor(() => expect(o("so_tien")?.value).toBe("73.519.264"));
    expect(o("lai_suat")!.value).toBe("17,31");
    expect(within(document.querySelector<HTMLElement>('[data-truong="so_tien"]')!).getByText("Từ tin nhắn của bạn")).toBeTruthy();
    sach();
    const { donBanNhap } = await import("@/lib/draft-form");
    expect(Object.keys(sessionStorage).some((k) => k.startsWith("draft:u1:"))).toBe(true);
    donBanNhap("u1");
    expect(Object.keys(sessionStorage).some((k) => k.startsWith("draft:u1:"))).toBe(true);
    donBanNhap("u2");
    expect(Object.keys(sessionStorage).filter((k) => k.startsWith("draft:"))).toEqual([]);
  }, 20_000);

  it("giấy xác nhận nợ: điền mọi ô, tạo, tải Word, sửa, hỏi tiếp; số app tự tính cũng không rời trình duyệt", async () => {
    GIA = GIA_NO; CHON = CHON_NO;
    await moTrang();
    // Tin nhắn có số đã trả thì không tự điền số còn lại: không rõ người dùng nói số nào
    await gui("soạn giấy xác nhận nợ", [{ ...DIEN, loai: "xac_nhan_no", ten: "giấy xác nhận nợ", loi: "Bạn muốn soạn giấy xác nhận nợ.", goi_y: { so_tien: "73519264", da_tra: "18216020" } }, { type: "done" }]);
    await screen.findByRole("radio", { name: "Bên cho vay" });
    expect(o("so_tien")!.value).toBe("");
    await dienHet();
    const tra = document.querySelector<HTMLElement>('[data-truong="da_tra"]')!;
    expect(tra.querySelector("input")).toBeNull();
    expect(tra.textContent).toContain("18.216.020 đồng");
    fireEvent.click(screen.getByRole("button", { name: "Tạo văn bản" }));
    const khung = await screen.findByRole("dialog", { name: "Giấy xác nhận nợ" });
    for (const s of ["Nợ gốc đã trả: 18.216.020 đồng", "khoản 2.2 chia đều", GIA.vay_ho_ten]) expect(khung.textContent).toContain(s);
    within(khung).getByRole("button", { name: "Rà soát bản này" });       // rà soát theo loại vay
    await taiWord(khung, /^giay-xac-nhan-no-\d{4}-\d\d-\d\d-ban-1\.docx$/);
    sach();
    fireEvent.click(within(khung).getByRole("button", { name: "Sửa thông tin" }));
    await screen.findByRole("button", { name: "Cập nhật" });
    const cat = JSON.stringify({ ...sessionStorage });
    for (const g of Object.values(GIA)) expect(cat.includes(g) || cat.includes(g.replace(/\B(?=(\d{3})+$)/g, ".")), g).toBe(true);
    await waitFor(() => expect(document.querySelector<HTMLTextAreaElement>("form textarea")!.disabled).toBe(false), { timeout: 5000 });
    await gui("Vay tiền không trả thì sao?", TRA_LOI);
    await waitFor(() => expect(JSON.stringify(luu)).toContain("Theo quy định thì được."), { timeout: 4000 });
    sach();
  }, 30_000);

  it.each(["Người uỷ quyền", "Người được uỷ quyền"])("giấy uỷ quyền, vai %s: chữ tự gõ được xét ngay trên trình duyệt, không gửi đi; không có nút rà soát", async (vai) => {
    GIA = GIA_UQ; CHON = CHON_UQ; VAI = vai;
    await moTrang();
    await gui("soạn giấy uỷ quyền nộp hồ sơ", [{ ...DIEN, loai: "uy_quyen_don_gian", ten: "giấy uỷ quyền", loi: "Bạn muốn soạn giấy uỷ quyền." }, { type: "done" }]);
    await dienHet();
    const the = document.querySelector<HTMLElement>('[data-truong="mo_ta_viec"]')!, truoc = goi.length;
    fireEvent.change(o("mo_ta_viec")!, { target: { value: "VIECUYQUYENZQ rồi rút tiền giúp tôi" } });
    expect(the.textContent).toMatch(/Mẫu này không dùng để nhận, rút hoặc vay tiền.*văn phòng công chứng/);      // hiện ngay khi gõ, chưa rời ô
    fireEvent.click(screen.getByRole("button", { name: "Tạo văn bản" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    fireEvent.change(o("mo_ta_viec")!, { target: { value: GIA.mo_ta_viec } });
    fireEvent.click(document.querySelector('[data-truong="thu_lao"] input[value="co"]')!);
    expect(document.querySelector('[data-truong="thu_lao"]')!.textContent).toMatch(/chỉ dùng khi không trả thù lao/);
    fireEvent.click(screen.getByRole("button", { name: "Tạo văn bản" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    fireEvent.click(document.querySelector('[data-truong="thu_lao"] input[value="khong"]')!);
    expect(goi.length).toBe(truoc);
    fireEvent.click(screen.getByRole("button", { name: "Tạo văn bản" }));
    const khung = await screen.findByRole("dialog", { name: "Giấy uỷ quyền" });
    for (const s of [GIA.mo_ta_viec, GIA.noi_lam, GIA.duq_ho_ten, "NGƯỜI ĐƯỢC UỶ QUYỀN", "Cả hai người cùng mang giấy này"]) expect(khung.textContent).toContain(s);
    expect(khung.textContent).not.toContain("ký nháy");
    expect(within(khung).queryByRole("button", { name: "Rà soát bản này" })).toBeNull();
    await taiWord(khung, /^giay-uy-quyen-\d{4}-\d\d-\d\d-ban-1\.docx$/);
    fireEvent.keyDown(khung, { key: "Escape" });
    await waitFor(() => expect(document.querySelector<HTMLTextAreaElement>("form textarea")!.disabled).toBe(false), { timeout: 5000 });
    await gui("Vay tiền không trả thì sao?", TRA_LOI);
    await waitFor(() => expect(JSON.stringify(luu)).toContain("Theo quy định thì được."), { timeout: 4000 });
    sach();
  }, 30_000);

  it.each(MOI)("mẫu $ma: điền mọi ô, tạo, tải Word, gửi rà soát, hỏi tiếp; không giá trị nào rời trình duyệt trước khi đồng ý", async ({ ma, mau, gia, chon }) => {
    GIA = gia; CHON = chon; VAI = mau.vai_tro[0].ten;
    await moTrang();
    await gui("soạn văn bản", [{ ...DIEN, loai: ma, ten: mau.ten, loi: "Bạn muốn soạn văn bản." }, { type: "done" }]);
    const truoc = goi.length;
    await dienHet();
    fireEvent.click(screen.getByRole("button", { name: "Tạo văn bản" }));
    const khung = await screen.findByRole("dialog");
    expect(khung.textContent).toContain(`Mẫu ${mau.muc === "nhap" ? "nháp" : "thử nghiệm"}, chưa được người có chuyên môn luật duyệt`);
    for (const t of mau.truong) if (t.dinh_danh && gia[t.id]) expect(khung.textContent, t.id).toContain(gia[t.id]);
    await taiWord(khung, /^[a-z-]+-\d{4}-\d\d-\d\d-ban-1\.docx$/);
    soiGoi(goi.slice(truoc), DAU);
    sach();
    if (MAU_MOI[ma].khong_ra_soat) {                  // chưa rà soát được loại này: không có nút, không có gì được gửi đi
      expect(within(khung).queryByRole("button", { name: "Rà soát bản này" })).toBeNull();
      fireEvent.keyDown(khung, { key: "Escape" });
      await waitFor(() => expect(document.querySelector<HTMLTextAreaElement>("form textarea")!.disabled).toBe(false), { timeout: 5000 });
      await gui("Vay tiền không trả thì sao?", TRA_LOI);
      await waitFor(() => expect(JSON.stringify(luu)).toContain("Theo quy định thì được."), { timeout: 4000 });
      expect(goi.some((g) => g.url.startsWith("/api/review"))).toBe(false);
      sach();
      return;
    }
    fireEvent.click(within(khung).getByRole("button", { name: "Rà soát bản này" }));
    expect(goi.some((g) => g.url.startsWith("/api/review"))).toBe(false);
    await act(async () => { fireEvent.click(within(khung).getByRole("button", { name: "Đồng ý, gửi rà soát" })); });
    await screen.findByRole("form", { name: "Xác nhận trước khi rà soát" });
    const gui1 = goi.filter((g) => g.url === "/api/review/prepare");
    expect(gui1.length).toBe(1);
    const chu = (gui1[0].body as { text: string }).text;
    soiChuoi("bản gửi rà soát", chu, mau.truong.filter((t) => t.nhan_che && t.nhan_che !== "quy_tac" && gia[t.id]).flatMap((t) => dang(gia[t.id]).map((d) => [t.id, d] as const)));
    goi = goi.filter((g) => g !== gui1[0]);
    await waitFor(() => expect(document.querySelector<HTMLTextAreaElement>("form textarea")!.disabled).toBe(false), { timeout: 5000 });
    await gui("Vay tiền không trả thì sao?", TRA_LOI);
    await waitFor(() => expect(JSON.stringify(luu)).toContain("Theo quy định thì được."), { timeout: 4000 });
    sach();
  }, 30_000);

  it("hiện thẻ điền không bật bóng đèn; câu trả lời thường vẫn bật", async () => {
    await moTrang();
    await gui("soạn hợp đồng vay tiền", [DIEN, { type: "done" }]);
    await screen.findByRole("button", { name: "Tạo văn bản" });
    for (const m of screen.getAllByTestId("mascot")) expect(m.dataset.answers).toBe("0");
    await waitFor(() => expect(document.querySelector<HTMLTextAreaElement>("form textarea")!.disabled).toBe(false));
    await gui("Vay tiền không trả thì sao?", TRA_LOI);
    await waitFor(() => { for (const m of screen.getAllByTestId("mascot")) expect(m.dataset.answers).toBe("1"); });
  }, 20_000);
});
