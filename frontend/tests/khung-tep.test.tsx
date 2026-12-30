// @vitest-environment jsdom
/**
 * Kẹp file Word do VNLaw tạo vào ô chat (docs/specs/drafting-v1/10-sua-file-tai-len.md phần A), chạy trên trang chat thật, máy chủ giả, dữ liệu giả.
 * Chọn [Sửa nội dung] thì không giá trị nào trong file có trong request, bản lưu chat, log hay localStorage.
 */
import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import * as docx from "docx";
import { strFromU8, strToU8, unzipSync, zipSync } from "fflate";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MAU, TEN, V_MAU, bam, dongMay, dungMay, guiCau, luong, may, moChat, oChat, raNgoai, yen } from "./may-chat";
import { MAU_MOI } from "./mau-moi";
import { moiVanBan } from "@/lib/draft-doc";
import { taiLieu } from "@/lib/draft-docx";
import { docBan, hieuLuc, type GiaTri, type MauVanBan } from "@/lib/draft-form";
import { dungBan, oNgoaiTep, thuocTinh } from "@/lib/draft-tep";

vi.hoisted(() => { for (const k of ["DRAFTING", "REVIEW_IN_CHAT", "REVIEW_CHAT_INTAKE"]) process.env[`NEXT_PUBLIC_${k}`] = "1"; });
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
const x = vi.hoisted(() => ({ token: async () => "tok", user: { uid: "u1", email: "thu@example.com" } as { uid: string; email: string } | null }));
vi.mock("@/hooks/useAuth", async (goc) => ({ AuthProvider: (await goc<typeof import("@/hooks/useAuth")>()).AuthProvider, useAuth: () => ({ user: x.user, loading: false, configured: true, getIdToken: x.token, signOut: async () => {} }) }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/lib/firebase", () => ({ isFirebaseConfigured: () => true, getFirebaseAuth: () => ({}) }));

const CAC: Record<string, [MauVanBan, GiaTri]> = { ...Object.fromEntries(["vay", "xac_nhan_no", "uy_quyen_don_gian"].map((m) => [m, [MAU[m], V_MAU[m]]])), ...Object.fromEntries(Object.entries(MAU_MOI).map(([m, d]) => [m, [d.mau, d.day_du]])) };
const file = (b: Uint8Array, ten = "ten nguoi that.docx") => new File([b.slice() as BlobPart], ten);
async function taoTep(ma: string) {
  const [mau, v] = CAC[ma], b = { ...dungBan(mau, { v, nguon: {}, vai_tro: mau.vai_tro[0].ma }), so: 2, luc: "2026-12-20T05:00:00.000Z" };
  const s = await docx.Packer.toBase64String(taiLieu(docx, b.khoi, mau.ten, await thuocTinh(ma, b)));
  return Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
}
const oTep = () => document.querySelector<HTMLInputElement>('input[type=file][accept=".pdf,.docx,.txt,.md"]')!;
const khung = () => screen.queryByRole("group", { name: /bạn đã soạn trên VNLaw/ });
const kep = async (f: File) => { await act(async () => { fireEvent.change(oTep(), { target: { files: [f] } }); }); };
const tha = async (f: File) => { await act(async () => { fireEvent.drop(oChat(), { dataTransfer: { types: ["Files"], files: [f] } }); }); };
const nhanDien = () => may.goi.filter((g) => g.url.startsWith("/api/review"));
const daMo = async () => { await screen.findByRole("button", { name: "Cập nhật" }); };
/** File đọc xong khi test cho phép, để thử lúc đang nhận diện. */
function fileCham(b: Uint8Array, ten = "cham.docx") {
  const f = file(b, ten); let mo!: () => void;
  const cho = new Promise<void>((r) => { mo = r; });
  f.arrayBuffer = async () => { await cho; return b.slice().buffer as ArrayBuffer; };
  return { f, mo: async () => { await act(async () => { mo(); await new Promise((r) => setTimeout(r, 30)); }); } };
}
function sach(v: GiaTri) {
  const s = raNgoai();
  for (const g of Object.values(v)) if (g.length > 5 && !/^[a-z_0-9]+$/.test(g)) for (const d of [g, g.replace(/\./g, ""), g.split("/").reverse().join("-")].filter((c) => c !== "2026-12-24")) expect(s.includes(d.normalize("NFC")), d).toBe(false);
  expect(s).not.toContain("ten nguoi that");
}

beforeEach(() => {
  dungMay(); x.user = { uid: "u1", email: "thu@example.com" };
  for (const [m, [mau]] of Object.entries(CAC)) { MAU[m] = mau; TEN[m] = mau.ten; }
  may.loai = Object.keys(CAC).map((ma) => ({ ma, ten: CAC[ma][0].ten, mo_ta: "x" }));
  Blob.prototype.arrayBuffer ??= function (this: Blob) { return new Promise((ok, loi) => { const r = new FileReader(); r.onload = () => ok(r.result as ArrayBuffer); r.onerror = loi; r.readAsArrayBuffer(this); }); };
});
afterEach(async () => { await dongMay(); });

describe("nhận ra file do VNLaw tạo", () => {
  it("bộ file có đủ 8 loại", () => expect(Object.keys(CAC).length).toBe(8));

  it.each(Object.keys(CAC))("%s: hiện khung mà không gọi mạng; [Sửa nội dung] điền đủ ô, không giá trị nào rời trình duyệt", async (ma) => {
    const [mau, v] = CAC[ma], ngoai = oNgoaiTep(mau, v).map((o) => o.id);
    await moChat(); const n = may.goi.length;
    await kep(file(await taoTep(ma)));
    await waitFor(() => expect(khung()?.textContent).toContain(`Đây là ${mau.ten} bạn đã soạn trên VNLaw. Bạn muốn làm gì?`));
    expect(may.goi.length).toBe(n);
    await bam("Sửa nội dung"); await daMo();
    const id = moiVanBan("u1")[0].id, cat = hieuLuc(mau, docBan("u1", id)!.v).x;
    for (const [o, g] of Object.entries(hieuLuc(mau, v).x)) if (!ngoai.includes(o)) expect(cat[o], o).toBe(g);
    expect(khung()).toBeNull(); expect(nhanDien()).toEqual([]); expect(luong()).toEqual([]);
    expect(may.goi.slice(n).filter((g) => !/^\/api\/(chats|drafting\/types|memory)/.test(g.url)).map((g) => g.url)).toEqual([]);
    sach(v);
  }, 30_000);
});

describe("ba đường đính kèm", () => {
  it("kẹp giấy, nút [Rà soát hợp đồng] và kéo thả đều ra cùng một khung", async () => {
    await moChat(); const b = await taoTep("vay"), bamTep = vi.spyOn(oTep(), "click").mockImplementation(() => {});
    fireEvent.click(screen.getByRole("button", { name: "Đính kèm hợp đồng" }));
    fireEvent.click(screen.getByRole("button", { name: "Rà soát hợp đồng" }));
    expect(bamTep).toHaveBeenCalledTimes(2);                           // hai nút cùng mở một ô chọn tệp
    await kep(file(b)); await waitFor(() => expect(khung()).toBeTruthy());
    fireEvent.click(within(khung()!).getByRole("button", { name: "Bỏ tệp đính kèm" }));
    expect(khung()).toBeNull(); expect(document.activeElement).toBe(oChat());
    await tha(file(b)); await waitFor(() => expect(khung()).toBeTruthy());
  });
});

describe("bấm gửi khi chưa chọn", () => {
  it("câu rõ ý sửa: mở bảng, chữ còn nguyên trong ô, không lưu vào chat", async () => {
    await moChat(); await kep(file(await taoTep("vay"))); await waitFor(() => expect(khung()).toBeTruthy());
    await guiCau("sửa số tiền giúp tôi"); await daMo();
    expect(oChat().value).toBe("sửa số tiền giúp tôi");
    expect(raNgoai()).not.toContain("sửa số tiền giúp tôi"); expect(luong()).toEqual([]); expect(nhanDien()).toEqual([]);
    sach(V_MAU.vay);
  });
  it("câu rõ ý rà soát: gửi đi rà soát như trước", async () => {
    await moChat(); await kep(file(await taoTep("vay"))); await waitFor(() => expect(khung()).toBeTruthy());
    await guiCau("rà soát giúp tôi");
    await waitFor(() => expect(nhanDien().map((g) => g.url)).toEqual(["/api/review/intake"]));
    expect(nhanDien()[0].body!.cau_hoi).toBe("rà soát giúp tôi"); expect(khung()).toBeNull();
  });
  it.each(["rà soát rồi sửa giúp tôi", "điều 5 nghĩa là gì", ""])("cả hai ý, không rõ hoặc trống (%j): giữ khung, không gửi gì", async (cau) => {
    await moChat(); await kep(file(await taoTep("vay"))); await waitFor(() => expect(khung()).toBeTruthy());
    const n = may.goi.length; await guiCau(cau);
    expect(khung()!.textContent).toContain("Chưa gửi gì. Bạn chọn một trong hai việc dưới đây nhé.");
    expect(may.goi.length).toBe(n); expect(oChat().value).toBe(cau);
  });
  it("[Rà soát hợp đồng] trong khung: gửi đi ngay; Enter trong ô chat cũng dừng ở khung", async () => {
    await moChat(); await kep(file(await taoTep("vay"))); await waitFor(() => expect(khung()).toBeTruthy());
    await act(async () => { fireEvent.keyDown(oChat(), { key: "Enter" }); }); await yen();
    expect(khung()!.textContent).toContain("Chưa gửi gì.");
    await act(async () => { fireEvent.click(within(khung()!).getByRole("button", { name: "Rà soát hợp đồng" })); }); await yen();
    await waitFor(() => expect(nhanDien().length).toBe(1)); expect(khung()).toBeNull();
  });
  it("đang nhận diện mà bấm gửi: chờ xong mới xét", async () => {
    await moChat(); const c = fileCham(await taoTep("vay")); await kep(c.f);
    fireEvent.change(oChat(), { target: { value: "sửa giúp tôi" } });
    await act(async () => { fireEvent.submit(oChat().closest("form")!); });
    expect(nhanDien()).toEqual([]); expect(oChat().disabled).toBe(true);
    await c.mo(); await daMo();
    expect(nhanDien()).toEqual([]);
  });
  it("bỏ tệp lúc đang nhận diện: không gửi, không mở, không hiện khung", async () => {
    await moChat(); const c = fileCham(await taoTep("vay")); await kep(c.f);
    fireEvent.change(oChat(), { target: { value: "sửa giúp tôi" } });
    await act(async () => { fireEvent.submit(oChat().closest("form")!); });
    fireEvent.click(screen.getByRole("button", { name: "Bỏ tệp đính kèm" }));
    await c.mo(); await yen();
    expect(khung()).toBeNull(); expect(moiVanBan("u1")).toEqual([]); expect(nhanDien()).toEqual([]); expect(luong()).toEqual([]); expect(oChat().value).toBe("sửa giúp tôi");
  });
  it("đổi tệp lúc đang nhận diện: chỉ kết quả của tệp sau được dùng", async () => {
    await moChat(); const c = fileCham(await taoTep("vay")); await kep(c.f);
    await kep(file(await taoTep("thue_nha"))); await waitFor(() => expect(khung()?.textContent).toContain("hợp đồng thuê nhà"));
    await c.mo(); expect(khung()!.textContent).toContain("hợp đồng thuê nhà");
    await kep(new File(["x"], "khac.pdf")); expect(khung()).toBeNull();
  });
});

describe("giữ như hiện nay", () => {
  it("file Word thường, file hỏng, file có dữ liệu bị sửa: không hiện khung VNLaw, câu rà soát thì đi rà soát", async () => {
    await moChat(); const that = await taoTep("vay"), z = unzipSync(that);
    const thuong = { ...z }; delete thuong["docProps/custom.xml"];
    const biSua = { ...z, "docProps/custom.xml": strToU8(strFromU8(z["docProps/custom.xml"]).replace(/[0-9a-f]{8}/, "00000000")) };
    let i = 0;
    for (const f of [file(zipSync(thuong)), file(strToU8("PK hỏng")), file(zipSync(biSua))]) {
      await kep(f); await act(async () => { await new Promise((r) => setTimeout(r, 40)); });
      expect(khung()).toBeNull();
      await guiCau("rà soát giúp tôi"); i++;
      await waitFor(() => expect(nhanDien().length).toBe(i));
    }
  });
  it("loại đang tắt, hoặc người không được soạn thảo: không hiện khung", async () => {
    may.loai = [{ ma: "thue_nha", ten: "hợp đồng thuê nhà", mo_ta: "x" }];
    await moChat(); await kep(file(await taoTep("vay"))); await act(async () => { await new Promise((r) => setTimeout(r, 40)); });
    expect(khung()).toBeNull(); await guiCau("sửa giúp tôi"); await waitFor(() => expect(nhanDien().length).toBe(1));
  });
  it("tài khoản không được soạn: không hiện khung, gửi như trước", async () => {
    may.soan = false; await moChat(); await kep(file(await taoTep("vay"))); await act(async () => { await new Promise((r) => setTimeout(r, 40)); });
    expect(khung()).toBeNull(); await guiCau("sửa giúp tôi"); await waitFor(() => expect(nhanDien().length).toBe(1));
  });
  it("chưa đăng nhập: không có ô chọn tệp, thả tệp thì mời đăng nhập", async () => {
    x.user = null; const { default: Trang } = await import("@/app/chat/page"); const { render } = await import("@testing-library/react"); const { createElement } = await import("react");
    render(createElement(Trang)); await waitFor(() => expect(oChat()).toBeTruthy());
    expect(oTep()).toBeNull(); await tha(file(await taoTep("vay")));
    expect(khung()).toBeNull(); expect(document.body.textContent).toContain("Đăng nhập (nút ở góc trên) để gửi tệp.");
  });
  it("file đã sửa bằng Word: [Sửa nội dung] vẫn hỏi trước; không mở thì tệp còn đó", async () => {
    const z = unzipSync(await taoTep("vay")); z["word/document.xml"] = strToU8(strFromU8(z["word/document.xml"]).replace("Điều 1.", "Điều một."));
    await moChat(); await kep(file(zipSync(z))); await waitFor(() => expect(khung()).toBeTruthy());
    await bam("Sửa nội dung"); await screen.findByRole("dialog", { name: "File đã được sửa bằng Word" });
    await bam("Không mở"); expect(khung()).toBeTruthy(); expect(moiVanBan("u1")).toEqual([]);
    await bam("Sửa nội dung"); await bam("Mở các ô đã điền"); await daMo(); expect(khung()).toBeNull();
  });
});
