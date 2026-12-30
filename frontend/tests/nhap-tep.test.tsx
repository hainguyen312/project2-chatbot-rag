// @vitest-environment jsdom
/**
 * File không do VNLaw tạo kẹp vào ô chat (docs/specs/drafting-v1/10-sua-file-tai-len.md phần B), chạy trên trang chat thật, máy chủ giả, dữ liệu giả.
 */
import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import * as docx from "docx";
import { strFromU8, strToU8, unzipSync, zipSync } from "fflate";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MAU, V_MAU, bam, dongMay, dungMay, guiCau, luong, may, moChat, oChat, raNgoai, yen } from "./may-chat";
import { moiVanBan } from "@/lib/draft-doc";
import { taiLieu } from "@/lib/draft-docx";
import { canDoiChieu, docBan, type MauVanBan } from "@/lib/draft-form";
import { dungBan, thuocTinh } from "@/lib/draft-tep";
import { CHUAN_BI, NHAN_DIEN } from "./ra-soat-gia";
import { GHI_RO, THEO_MAU, cauChuaHoTro, ghepTuFile, type TepXong } from "@/lib/nhap-tep";

vi.hoisted(() => { for (const k of ["DRAFTING", "REVIEW_IN_CHAT", "REVIEW_CHAT_INTAKE"]) process.env[`NEXT_PUBLIC_${k}`] = "1"; });
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
const x = vi.hoisted(() => ({ token: async () => "tok", user: { uid: "u1", email: "thu@example.com" } }));
vi.mock("@/hooks/useAuth", async (goc) => ({ AuthProvider: (await goc<typeof import("@/hooks/useAuth")>()).AuthProvider, useAuth: () => ({ user: x.user, loading: false, configured: true, getIdToken: x.token, signOut: async () => {} }) }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/lib/firebase", () => ({ isFirebaseConfigured: () => true, getFirebaseAuth: () => ({}) }));

const D = "a".repeat(32), D2 = "b".repeat(32);
const LOAI = [{ ma: "vay", ten: "hợp đồng vay tiền" }, { ma: "xac_nhan_no", ten: "giấy xác nhận nợ" }];
const ANH_XA = { "[CA_NHAN_1]": "Lê Văn Gạo", "[CA_NHAN_2]": "Trần Thị Nếp", "[CCCD_1]": "001080000901", "[CCCD_2]": "00119000090" };
const o = (v: string, trich = `… ${v} …`, them = {}) => ({ v, trich, ...them });
const xong = (doi: Partial<TepXong> = {}): TepXong => ({
  buoc: "xong", draft_id: D, cac_loai: LOAI, warnings: [], scan: false, loai: "vay", ten: "hợp đồng vay tiền", anh_xa: ANH_XA, ben: [], chua_xac_nhan: [],
  vai: [{ ma: "ben_cho_vay", ten: "Bên cho vay", tien_to: "cho_vay_" }, { ma: "ben_vay", ten: "Bên vay", tien_to: "vay_" }],
  o: { so_tien: o("30000000", "Bên cho vay cho [CA_NHAN_2] vay 30.000.000 đồng"), ngay_giao: o("2027-01-05"), cho_vay_ho_ten: o("[CA_NHAN_1]", "Bên cho vay: Ông [CA_NHAN_1]"), vay_ho_ten: o("[CA_NHAN_2]"), cho_vay_can_cuoc: o("[CCCD_1]"), vay_can_cuoc: o("[CCCD_2]") },
  dieu_khoan: [{ nhan: "Điều 4", chu: "Điều 4. [CA_NHAN_2] giao xe đạp cho bên cho vay giữ." }], ...doi });
const THAT = ["Lê Văn Gạo", "Trần Thị Nếp", "001080000901", "30.000.000", "giao xe đạp", "nguoi that"];
const file = (ten = "hop dong nguoi that.pdf") => new File(["%PDF-"], ten);
const oTep = () => document.querySelector<HTMLInputElement>('input[type=file][accept=".pdf,.docx,.txt,.md"]')!;
const khung = () => screen.queryByRole("group", { name: "Bạn muốn làm gì với file này?" });
const kep = async (f: File) => { await act(async () => { fireEvent.change(oTep(), { target: { files: [f] } }); }); };
const goi = (u: string) => may.goi.filter((g) => g.url === u);
const nhap = () => goi("/api/drafting/import");
const the = () => document.querySelector<HTMLFormElement>("form[id^=draft-]")!;
const ban = () => docBan("u1", the().id.slice(6))!;
const oCua = (id: string) => the().querySelector<HTMLElement>(`[data-truong="${id}"]`)!;
const daMo = async () => { await waitFor(() => expect(document.querySelector("form[id^=draft-] [data-truong=so_tien]")).toBeTruthy()); };
/** Đoạn chat, lịch sử, log, localStorage: không giá trị nào từ file, không tên file. */
function chatSach() {
  const s = [JSON.stringify([...may.chats.values()]), ...may.goi.filter((g) => !g.url.startsWith("/api/drafting/import") && !g.url.startsWith("/api/drafting/types")).map((g) => g.toan), may.log.join("\n"), JSON.stringify({ ...localStorage })].join("\n");
  for (const g of THAT) expect(s.includes(g), g).toBe(false);
}

beforeEach(() => {
  dungMay(); may.nhapTep = () => xong(); may.loai = LOAI.map((l) => ({ ...l, mo_ta: "x" }));
  URL.createObjectURL = () => "blob:anh"; URL.revokeObjectURL = () => {};
  Blob.prototype.arrayBuffer ??= function (this: Blob) { return new Promise((ok, loi) => { const r = new FileReader(); r.onload = () => ok(r.result as ArrayBuffer); r.onerror = loi; r.readAsArrayBuffer(this); }); };
});
afterEach(async () => { await dongMay(); });

describe("khung chọn", () => {
  it.each(["a.pdf", "a.docx", "a.txt", "a.md"])("%s: hiện khung có câu báo gửi lên máy chủ, chưa bấm thì chưa gửi gì", async (ten) => {
    await moChat(); const n = may.goi.length; await kep(file(ten));
    await waitFor(() => expect(khung()?.textContent).toContain(GHI_RO));
    expect(within(khung()!).getAllByRole("button").map((b) => b.textContent || b.getAttribute("aria-label"))).toEqual(["Bỏ tệp đính kèm", "Sửa nội dung", "Rà soát hợp đồng"]);
    await guiCau("điều 5 nghĩa là gì");
    expect(khung()!.textContent).toContain("Chưa gửi gì."); expect(may.goi.length).toBe(n);
  });
  it("cờ tắt: không có khung khi kẹp, câu rà soát đi rà soát đúng như trước", async () => {
    may.nhapTep = null; await moChat(); await kep(file()); await yen();
    expect(khung()).toBeNull(); expect(screen.getByRole("button", { name: "Bỏ tệp đính kèm" })).toBeTruthy();
    await guiCau("rà soát giúp tôi");
    await waitFor(() => expect(goi("/api/review/intake").length).toBe(1)); expect(nhap()).toEqual([]);
  });
  it("câu rõ ý sửa: đọc file, chữ còn nguyên trong ô, không vào đoạn chat; câu rõ ý rà soát: đi rà soát", async () => {
    await moChat(); await kep(file()); await waitFor(() => expect(khung()).toBeTruthy());
    await guiCau("sửa số tiền giúp tôi"); await daMo();
    expect(oChat().value).toBe("sửa số tiền giúp tôi"); expect(JSON.stringify([...may.chats.values()])).not.toContain("sửa số tiền"); expect(luong()).toEqual([]);
    await kep(file()); await waitFor(() => expect(khung()).toBeTruthy()); await guiCau("rà soát giúp tôi");
    await waitFor(() => expect(goi("/api/review/intake").length).toBe(1)); expect(nhap().length).toBe(1);
  });
  it("đổi tệp lúc đang đọc: kết quả của tệp cũ bị bỏ", async () => {
    let tha!: () => void; may.nhapTep = () => new Promise((r) => { tha = () => r(xong()); });
    await moChat(); await kep(file()); await waitFor(() => expect(khung()).toBeTruthy());
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Sửa nội dung" })); });
    await waitFor(() => expect(khung()!.textContent).toContain("Đang đọc file"));
    await kep(file("khac.pdf")); await act(async () => { tha(); }); await yen();
    expect(the()).toBeNull(); expect(khung()!.textContent).toContain("khac.pdf");
  });
});

describe("bảng soạn thảo", () => {
  const mo = async () => { await moChat(); await kep(file()); await waitFor(() => expect(khung()).toBeTruthy()); await bam("Sửa nội dung"); await daMo(); };
  it("ghép giá trị thật ở trình duyệt, sai dạng thì để trống, không tự gợi ý; đoạn chat chỉ có loại văn bản", async () => {
    await mo(); const b = ban();
    expect(b.v).toMatchObject({ so_tien: "30.000.000", ngay_giao: "05/01/2027", cho_vay_ho_ten: "Lê Văn Gạo", vay_ho_ten: "Trần Thị Nếp", cho_vay_can_cuoc: "001080000901", vay_can_cuoc: "", ngay_ky: "", co_lai: "" });
    expect(Object.values(b.nguon).every((n) => n === "tep")).toBe(true);
    expect(khung()).toBeNull(); chatSach();
    expect([...may.chats.values()][0].title).toBe("Sửa hợp đồng vay tiền");
    expect(JSON.stringify([...may.chats.values()])).toContain("Bạn muốn sửa hợp đồng vay tiền từ file đã gửi.");
  });
  it("dấu nguồn mở đoạn trích; ô không thấy thì báo; sửa ô thì hết dấu", async () => {
    await mo(); const so = within(oCua("so_tien")), dau = so.getByRole("button", { name: /^Lấy từ file: / });
    expect(dau.getAttribute("aria-expanded")).toBe("false"); fireEvent.click(dau);
    expect(so.getByRole("group", { name: /^Trong file: / }).textContent).toContain("Bên cho vay cho Trần Thị Nếp vay 30.000.000 đồng");
    expect(oCua("ngay_ky").textContent).toContain("Chưa thấy trong file"); expect(oCua("co_lai").textContent).toContain("Chưa thấy trong file");
    fireEvent.change(so.getByRole("textbox"), { target: { value: "31000000" } });
    expect(so.queryByRole("button", { name: /Lấy từ file/ })).toBeNull();
    fireEvent.change(so.getByRole("textbox"), { target: { value: "" } }); expect(oCua("so_tien").textContent).not.toContain("Chưa thấy trong file");
  });
  it("ghi rõ là văn bản mới theo mẫu; điều khoản mẫu không có được chép nguyên văn", async () => {
    await mo(); expect(the().textContent).toContain(THEO_MAU);
    expect(the().querySelector("details")!.textContent).toContain("Điều 4. Trần Thị Nếp giao xe đạp cho bên cho vay giữ.");
    expect(ban().v).not.toHaveProperty("dieu_khoan");
  });
  it("chưa rõ ai là bên nào: hỏi, và điền theo câu trả lời", async () => {
    const ben = [{ o: { ho_ten: o("[CA_NHAN_1]") } }, { o: { ho_ten: o("[CA_NHAN_2]") } }];
    may.nhapTep = () => xong({ o: { so_tien: o("30000000") }, ben });
    await moChat(); await kep(file()); await waitFor(() => expect(khung()).toBeTruthy()); await bam("Sửa nội dung");
    const hop = await screen.findByRole("dialog", { name: "Ai là bên nào?" }), tiep = within(hop).getByRole("button", { name: "Mở bảng soạn thảo" }) as HTMLButtonElement;
    expect(tiep.disabled).toBe(true); expect(the()).toBeNull();
    fireEvent.click(within(hop).getByRole("radio", { name: "Lê Văn Gạo là bên vay, Trần Thị Nếp là bên cho vay" }));
    await bam("Mở bảng soạn thảo"); await daMo();
    expect(ban().v).toMatchObject({ vay_ho_ten: "Lê Văn Gạo", cho_vay_ho_ten: "Trần Thị Nếp" }); chatSach();
    const kq = ghepTuFile(MAU.vay, xong({ o: {}, ben }), null); expect([kq.v.vay_ho_ten, kq.v.cho_vay_ho_ten]).toEqual(["", ""]);
  });
  it("tên bị cụt phần họ, nhãn chưa ghép được thì để trống", () => {
    const kq = ghepTuFile(MAU.vay, xong({ o: { cho_vay_ho_ten: o("Văn Gạo"), vay_ho_ten: o("[CA_NHAN_9]") } }), null);
    expect([kq.v.cho_vay_ho_ten, kq.v.vay_ho_ten, kq.nguon]).toEqual(["", "", {}]);
  });
});

describe("loại văn bản và lỗi", () => {
  const gui = async () => { await moChat(); await kep(file()); await waitFor(() => expect(khung()).toBeTruthy()); await bam("Sửa nội dung"); };
  it("chưa chắc loại: người dùng chọn, không gửi lại file, vẫn ghép được giá trị thật", async () => {
    may.nhapTep = (t) => (t.loai ? { ...xong({ draft_id: D2 }), anh_xa: undefined } : { buoc: "chon_loai", draft_id: D, cac_loai: LOAI, warnings: [], anh_xa: ANH_XA });
    await gui(); const hop = await screen.findByRole("dialog", { name: "File này là loại văn bản nào?" });
    fireEvent.click(within(hop).getByRole("radio", { name: "Hợp đồng vay tiền" })); await bam("Tiếp tục"); await daMo();
    expect(nhap().map((g) => g.body)).toEqual([{ file: expect.anything() }, { draft_id: D, loai: "vay" }]); expect(ban().v.cho_vay_ho_ten).toBe("Lê Văn Gạo");
  });
  it("chưa hỗ trợ: nêu tên loại và các loại đang bật; [Rà soát hợp đồng] chỉ khi rà soát được; [Chỉ hỏi đáp]", async () => {
    may.nhapTep = () => ({ buoc: "chua_ho_tro", draft_id: D, cac_loai: LOAI, warnings: [], anh_xa: {}, ten: "hợp đồng lao động", ra_soat: true });
    await gui(); const hop = await screen.findByRole("dialog");
    expect(hop.textContent).toContain("Hệ thống chưa hỗ trợ sửa hợp đồng lao động. Hiện hỗ trợ: hợp đồng vay tiền, giấy xác nhận nợ. Bạn có muốn rà soát không?");
    await act(async () => { fireEvent.click(within(hop).getByRole("button", { name: "Rà soát hợp đồng" })); }); await yen();
    await waitFor(() => expect(goi("/api/review/intake").length).toBe(1)); expect(screen.queryByRole("dialog")).toBeNull();
    may.nhapTep = () => ({ buoc: "chua_ho_tro", draft_id: D, cac_loai: LOAI, warnings: [], anh_xa: {}, ten: "di chúc", ra_soat: false });
    await kep(file()); await waitFor(() => expect(khung()).toBeTruthy()); await bam("Sửa nội dung");
    const hop2 = await screen.findByRole("dialog"); expect(within(hop2).queryByRole("button", { name: "Rà soát hợp đồng" })).toBeNull(); expect(hop2.textContent).not.toContain("rà soát không");
    await act(async () => { fireEvent.click(within(hop2).getByRole("button", { name: "Chỉ hỏi đáp" })); }); await yen();
    await waitFor(() => expect(goi("/api/review/intake").length).toBe(2)); expect(the()).toBeNull();
  });
  it("một bên là công ty: nêu lý do; [Rà soát hợp đồng] dùng lại đúng file, không hỏi rà soát lần hai", async () => {
    may.nhapTep = () => ({ buoc: "chua_ho_tro", draft_id: D, cac_loai: LOAI, warnings: [], anh_xa: {}, ten: "hợp đồng dịch vụ", to_chuc: "công ty", ra_soat: true });
    may.raSoat = (d) => (d === "intake" ? NHAN_DIEN : CHUAN_BI);
    await gui(); const hop = await screen.findByRole("dialog", { name: "Chưa sửa được văn bản này" });
    expect(hop.textContent).toContain("Đây có vẻ là hợp đồng dịch vụ có một bên là công ty. Hệ thống mới hỗ trợ soạn và sửa văn bản giữa hai cá nhân. Bạn có muốn rà soát hợp đồng này không?");
    expect(cauChuaHoTro({ buoc: "chua_ho_tro", draft_id: D, cac_loai: LOAI, warnings: [], anh_xa: {}, ten: "", to_chuc: "tổ chức", ra_soat: false })).toBe("Văn bản này có một bên là tổ chức. Hệ thống mới hỗ trợ soạn và sửa văn bản giữa hai cá nhân.");
    await act(async () => { fireEvent.click(within(hop).getByRole("button", { name: "Rà soát hợp đồng" })); }); await yen();
    await screen.findByRole("form", { name: "Xác nhận trước khi rà soát" });
    expect(goi("/api/review/intake").length).toBe(1); expect(goi("/api/review/intake")[0].body).toHaveProperty("file"); expect(document.body.textContent).not.toContain("Rà soát hợp đồng này?");
  });
  it.each(["File này trống, không có nội dung để đọc.", "File có mật khẩu nên không đọc được. Bạn bỏ mật khẩu rồi gửi lại nhé."])("lỗi đọc file: %s", async (detail) => {
    may.nhapTep = () => new Response(JSON.stringify({ detail }), { status: 400 });
    await gui(); expect(within(khung()!).getByRole("alert").textContent).toBe(detail); expect([...may.chats.values()]).toEqual([]);
  });
  it("mất kết nối: báo thử lại, file còn đó", async () => {
    may.nhapTep = () => { throw new Error("mạng"); };
    await gui(); expect(khung()!.textContent).toContain("Mất kết nối khi đọc file"); chatSach();
  });
});

describe("file VNLaw", () => {
  async function tep(sua: (z: Record<string, Uint8Array>) => void) {
    const mau: MauVanBan = MAU.vay, b = { ...dungBan(mau, { v: V_MAU.vay, nguon: {}, vai_tro: mau.vai_tro[0].ma }), so: 2, luc: "2026-12-20T05:00:00.000Z" };
    const s = await docx.Packer.toBase64String(taiLieu(docx, b.khoi, mau.ten, await thuocTinh("vay", b))), z = unzipSync(Uint8Array.from(atob(s), (c) => c.charCodeAt(0)));
    sua(z); return new File([zipSync(z).slice() as BlobPart], "a.docx");
  }
  const suaChu = (z: Record<string, Uint8Array>) => { z["word/document.xml"] = strToU8(strFromU8(z["word/document.xml"]).replace("Ngô Gia Huy", "Ngô Gia Huỳnh")); };
  const vnlaw = () => screen.findByRole("group", { name: /bạn đã soạn trên VNLaw/ });
  it("đã sửa bằng Word: [Dùng giá trị đã lưu] không gọi mạng, [Đọc lại từ chữ trong file] gửi file", async () => {
    await moChat(); await kep(await tep(suaChu)); await vnlaw(); await bam("Sửa nội dung");
    const hop = await screen.findByRole("dialog"); expect(hop.textContent).toContain(GHI_RO); expect(nhap()).toEqual([]);
    await bam("Đọc lại từ chữ trong file"); await daMo(); expect(nhap().length).toBe(1); expect(ban().v.cho_vay_ho_ten).toBe("Lê Văn Gạo");
  });
  it("[Dùng giá trị đã lưu]: như trước, file không rời trình duyệt", async () => {
    await moChat(); await kep(await tep(suaChu)); await vnlaw(); await bam("Sửa nội dung"); await screen.findByRole("dialog");
    await bam("Dùng giá trị đã lưu"); await screen.findByRole("button", { name: "Cập nhật" }); expect(nhap()).toEqual([]); expect(raNgoai()).not.toContain("Ngô Gia Huy");
  });
  it("cờ tắt: hộp hỏi như cũ, không có lựa chọn đọc lại", async () => {
    may.nhapTep = null; await moChat(); await kep(await tep(suaChu)); await vnlaw(); await bam("Sửa nội dung"); await screen.findByRole("dialog");
    expect(screen.queryByRole("button", { name: /Đọc lại/ })).toBeNull(); expect(screen.getByRole("button", { name: "Mở các ô đã điền" })).toBeTruthy();
  });
  it("dữ liệu đi kèm bị hỏng: nói rõ và cho đọc lại", async () => {
    await moChat(); await kep(await tep((z) => { z["docProps/custom.xml"] = strToU8(strFromU8(z["docProps/custom.xml"]).replace(/[0-9a-f]{8}/, "00000000")); }));
    await waitFor(() => expect(khung()?.textContent).toContain("dữ liệu đi kèm đã bị thay đổi")); await bam("Sửa nội dung"); await daMo(); expect(nhap().length).toBe(1);
  });
});

describe("bản scan", () => {
  const vung = (tt1 = "chua_xac_nhan", tt2 = "chua_xac_nhan") => [
    { id: 1, trang: 0, loai: "viet_tay", trang_thai: tt1, chu_ocr: "Lê Vun Gao", start: 0, end: 1 }, { id: 2, trang: 0, loai: "viet_tay", trang_thai: tt2, chu_ocr: "30.0O0.000", start: 2, end: 3 }];
  const buocVung = (id = D, v = vung()) => ({ buoc: "vung", draft_id: id, het_han_sau_giay: 1800, anh_xa: ANH_XA, warnings: [], vung_can_xac_nhan: v, goi_y_chu: false });
  const scan = (doi: Partial<TepXong> = {}) => xong({ draft_id: D2, scan: true, o: { so_tien: o("30000000", "vay 30.000.000 đồng", { anh: true }), cho_vay_ho_ten: o("[CA_NHAN_1]", "Ông [CA_NHAN_1]", { anh: false }) }, ...doi });
  const mo = async () => { await moChat(); await kep(file()); await waitFor(() => expect(khung()).toBeTruthy()); await bam("Sửa nội dung"); };

  it("có chữ viết tay: màn xác nhận trước, xác nhận một phần, rồi mới lấy giá trị", async () => {
    const thu: string[] = [];
    may.nhapTep = (t) => { thu.push(t.draft_id ? `lay:${t.draft_id}` : "file"); return t.draft_id ? { ...scan({ chua_xac_nhan: ["so_tien"], o: { cho_vay_ho_ten: o("[CA_NHAN_1]") } }), anh_xa: undefined } : buocVung(); };
    may.vung = (t) => { thu.push(`xac_nhan:${t.vung.map((v) => `${v.id}${v.trang_thai}${v.chu ?? ""}`)}`); return buocVung(D2, vung("sua")); };
    await mo(); const hop = await screen.findByRole("dialog", { name: "File có chữ viết tay" });
    expect(the()).toBeNull(); expect(hop.textContent).toContain("Đã xác nhận 0/2"); expect(hop.textContent).not.toContain("Lê Vun Gao"); expect(within(hop).queryByRole("button", { name: /tất cả/i })).toBeNull();
    for (const i of within(hop).getAllByRole("textbox")) expect((i as HTMLInputElement).value).toBe("");           // chữ máy đoán không điền sẵn
    fireEvent.change(within(hop).getByRole("textbox", { name: /ô 1$/ }), { target: { value: "Lê Văn Gạo" } });
    fireEvent.click(within(hop).getAllByRole("button", { name: /^Xác nhận: / })[0]);
    expect((within(hop).getByRole("button", { name: "Lấy thông tin vào bảng" }) as HTMLButtonElement).disabled).toBe(true);        // chưa lưu mà lấy thì mất chỗ vừa xác nhận
    await bam(/^Lưu 1 chỗ/);
    await bam("Lấy thông tin vào bảng"); await daMo();
    expect(thu).toEqual(["file", "xac_nhan:1suaLê Văn Gạo", `lay:${D2}`]);
    expect(ban().v.so_tien).toBe(""); expect(oCua("so_tien").textContent).toContain("Chữ viết tay chưa xác nhận");
    expect(JSON.stringify(ban())).not.toContain("30.0O0.000");
    const s = JSON.stringify([...may.chats.values()]) + may.log.join(); for (const g of ["Lê Văn Gạo", "Lê Vun Gao", "30.0O0", "blob:"]) expect(s).not.toContain(g);
  });
  it("đóng thẻ giữa chừng: không điền gì, báo gửi lại file", async () => {
    may.nhapTep = () => buocVung(); await mo(); await screen.findByRole("dialog"); await bam("Thôi");
    expect(screen.queryByRole("dialog")).toBeNull(); expect(khung()!.textContent).toContain("gửi lại file"); expect(the()).toBeNull(); expect(nhap().length).toBe(1);
  });
  it("hết hạn giữa chừng: đóng hộp, báo gửi lại", async () => {
    may.nhapTep = (t) => (t.draft_id ? new Response(JSON.stringify({ detail: "File đã hết hạn lưu tạm (30 phút). Bạn gửi lại file nhé." }), { status: 400 }) : buocVung());
    await mo(); await screen.findByRole("dialog"); await bam("Lấy thông tin vào bảng");
    expect(screen.queryByRole("dialog")).toBeNull(); expect(within(khung()!).getByRole("alert").textContent).toContain("hết hạn"); expect(the()).toBeNull();
  });
  it("còn ô cần đối chiếu thì không tạo được; đưa tới ô đầu tiên; xem ảnh; xác nhận hoặc sửa thì hết", async () => {
    const v = { ...V_MAU.vay }, day = Object.fromEntries(Object.entries(v).filter(([k]) => !/ho_ten/.test(k)).map(([k, g]) => [k, o(g.replace(/^([\d.]+)$/, (s) => s.replace(/\./g, "")), g, { anh: k === "so_tien" })]));
    may.nhapTep = () => scan({ o: { ...day, cho_vay_ho_ten: o("[CA_NHAN_1]"), vay_ho_ten: o("[CA_NHAN_2]") } });
    await mo(); await daMo(); fireEvent.click(within(the()).getByRole("radio", { name: "Bên cho vay" }));
    const can = () => within(the()).queryAllByRole("button", { name: /^Cần đối chiếu: / }), n = can().length;
    expect(n).toBeGreaterThan(5); expect(the().textContent).toContain(`Còn ${n} ô cần đối chiếu với bản scan`);
    await act(async () => { fireEvent.submit(the()); }); await yen();
    expect(the().textContent).toContain(`Chưa tạo được: còn ${n} ô cần đối chiếu`); expect(document.activeElement).toBe(can()[0]); expect(moiVanBan("u1")).toEqual([]);
    const so = within(oCua("so_tien")); fireEvent.click(so.getByRole("button", { name: /^Cần đối chiếu: / }));
    expect((await so.findByRole("img")).getAttribute("src")).toBe("blob:anh"); expect(goi(`/api/drafting/import/${D2}/so_tien`).length).toBe(1);
    fireEvent.click(so.getByRole("button", { name: /^Đã đúng: / })); expect(document.activeElement).toBe(so.getByRole("button", { name: /^Lấy từ file: / }));
    const ten = within(oCua("vay_ho_ten")); fireEvent.click(ten.getByRole("button", { name: /^Cần đối chiếu: / })); expect(ten.queryByRole("img")).toBeNull(); expect(ten.getByRole("group").textContent).toContain("Trong file:");
    fireEvent.change(ten.getByRole("textbox"), { target: { value: "Trần Thị Nết" } }); expect(can().length).toBe(n - 2);
    for (let b = can(); b.length; b = can()) fireEvent.click(within(b[0].closest<HTMLElement>("[data-truong]")!).getByRole("button", { name: /^Đã đúng: / }));
    await act(async () => { fireEvent.submit(the()); }); await yen(); await waitFor(() => expect(moiVanBan("u1").length).toBe(1));
    expect(JSON.stringify([...may.chats.values()])).not.toMatch(/Nết|Lê Văn Gạo|50\.000\.000/);
  });
  it("Word, PDF có chữ, TXT: không có ô nào phải đối chiếu", () => {
    const b = ghepTuFile(MAU.vay, xong(), null); expect(canDoiChieu(b, MAU.vay.truong)).toEqual([]);
    expect(canDoiChieu(ghepTuFile(MAU.vay, scan(), null), MAU.vay.truong)).toEqual(["so_tien", "cho_vay_ho_ten"]);
  });
  it("số sai dạng trong bản scan: để trống, không sửa hộ", () => {
    const b = ghepTuFile(MAU.vay, scan({ o: { cho_vay_can_cuoc: o("00108000090"), so_tai_khoan: o("12a45"), vay_dien_thoai: o("900000001"), so_tien: o("3O000000"), ngay_giao: o("2027-02-31") } }), null);
    expect(["cho_vay_can_cuoc", "so_tai_khoan", "vay_dien_thoai", "so_tien", "ngay_giao"].map((k) => b.v[k])).toEqual(["", "", "", "", ""]); expect(b.nguon).toEqual({});
  });
});
