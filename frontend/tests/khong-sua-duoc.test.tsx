// @vitest-environment jsdom
/**
 * Nhờ sửa một file mà hệ thống không sửa được (docs/specs/drafting-v1/10-sua-file-tai-len.md mục 3): nói ra và chờ chọn, không tự đi rà soát.
 * Chạy trên trang chat thật, máy chủ giả, dữ liệu giả.
 */
import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { bam, dongMay, dungCanh, dungMay, guiCau, luong, may, moChat, oChat, yen } from "./may-chat";
import { CHUAN_BI, CHUAN_BI_SCAN, NHAN_DIEN } from "./ra-soat-gia";

vi.hoisted(() => { for (const k of ["DRAFTING", "REVIEW_IN_CHAT", "REVIEW_CHAT_INTAKE"]) process.env[`NEXT_PUBLIC_${k}`] = "1"; });
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
const x = vi.hoisted(() => ({ token: async () => "tok", user: { uid: "u1", email: "thu@example.com" } }));
vi.mock("@/hooks/useAuth", async (goc) => ({ AuthProvider: (await goc<typeof import("@/hooks/useAuth")>()).AuthProvider, useAuth: () => ({ user: x.user, loading: false, configured: true, getIdToken: x.token, signOut: async () => {} }) }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/lib/firebase", () => ({ isFirebaseConfigured: () => true, getFirebaseAuth: () => ({}) }));

const CAU = "tôi cần sửa lại hợp đồng này", TEP = ["hop dong.pdf", "CamScanner_trang_03.pdf", "hop dong.docx"];
const oTep = () => document.querySelector<HTMLInputElement>('input[type=file][accept=".pdf,.docx,.txt,.md"]')!;
const kep = async (ten = TEP[1]) => { await act(async () => { fireEvent.change(oTep(), { target: { files: [new File(["%PDF-"], ten)] } }); }); await act(async () => { await new Promise((r) => setTimeout(r, 20)); }); };
const khung = () => screen.queryByRole("group", { name: /^Hệ thống chưa sửa trực tiếp được file này\./ });
const nut = () => within(khung()!).getAllByRole("button").map((b) => b.textContent || b.getAttribute("aria-label"));
const goi = (re: RegExp) => may.goi.filter((g) => re.test(g.url));
const DA_GUI = /^\/api\/(review|drafting\/import|stream)/;
const chonBen = () => screen.findByRole("form", { name: "Xác nhận trước khi rà soát" });
const HOI_LAN_HAI = "Rà soát hợp đồng này?";
/** Chưa gửi gì, đoạn chat không đổi, chữ và tệp còn đó. */
function conNguyen(truoc: string, cau: string) {
  expect(goi(DA_GUI)).toEqual([]); expect(JSON.stringify([...may.chats.values()])).toBe(truoc); expect(oChat().value).toBe(cau);
}
const mo = async (cau = CAU, ten?: string) => { await moChat(); await kep(ten); const truoc = JSON.stringify([...may.chats.values()]); await guiCau(cau); return truoc; };

beforeEach(() => {
  dungMay(); may.loai = [{ ma: "vay", ten: "hợp đồng vay tiền", mo_ta: "x" }]; may.raSoat = (d) => (d === "intake" ? NHAN_DIEN : CHUAN_BI);
  Blob.prototype.arrayBuffer ??= function (this: Blob) { return new Promise((ok, loi) => { const r = new FileReader(); r.onload = () => ok(r.result as ArrayBuffer); r.onerror = loi; r.readAsArrayBuffer(this); }); };
});
afterEach(async () => { await dongMay(); });

describe.each([["được soạn thảo, cờ đọc file tắt", true], ["không được soạn thảo", false]] as const)("%s", (_, soan) => {
  beforeEach(() => { may.soan = soan; });

  it.each(TEP)("%s kèm câu nhờ sửa: hiện khung, chưa gửi gì, đoạn chat không đổi", async (ten) => {
    const truoc = await mo(CAU, ten);
    expect(khung()!.textContent).toContain(`Hệ thống chưa sửa trực tiếp được file này. ${soan ? "Hiện chỉ sửa được file Word do VNLaw soạn. " : ""}Bạn có muốn rà soát hợp đồng này không?`);
    expect(nut()).toEqual(["Bỏ tệp đính kèm", "Rà soát hợp đồng", "Chỉ hỏi đáp", ...(soan ? ["Soạn văn bản mới"] : [])]);
    expect(khung()!.textContent).toContain(ten); expect(screen.getAllByRole("button", { name: "Bỏ tệp đính kèm" }).length).toBe(1);
    expect(document.activeElement).toBe(khung()); conNguyen(truoc, CAU);
  });
  it.each(["sửa giúp tôi", "sửa và rà soát"])("%s: cũng hiện khung", async (cau) => { const truoc = await mo(cau); expect(khung()).toBeTruthy(); conNguyen(truoc, cau); });
  it.each(["rà soát giúp tôi", "", "điều 5 nghĩa là gì"])("câu %j: đi như trước, không có khung", async (cau) => {
    await mo(cau); expect(khung()).toBeNull(); await waitFor(() => expect(goi(/^\/api\/review\/intake$/).length).toBe(1));
  });
  it("gửi lại khi chưa chọn, bằng nút hoặc Enter: đưa tiêu điểm về khung, không gửi", async () => {
    const truoc = await mo(); oChat().focus(); expect(document.activeElement).toBe(oChat());
    await guiCau(CAU); expect(document.activeElement).toBe(khung());
    oChat().focus(); await act(async () => { fireEvent.keyDown(oChat(), { key: "Enter" }); }); await yen();
    expect(document.activeElement).toBe(khung()); conNguyen(truoc, CAU);
  });
  it("[Rà soát hợp đồng]: nhận diện xong đi thẳng tới chọn bên, không hỏi rà soát lần nữa", async () => {
    await mo(); await act(async () => { fireEvent.click(within(khung()!).getByRole("button", { name: "Rà soát hợp đồng" })); }); await yen();
    const the = await chonBen(); expect(khung()).toBeNull(); expect(oChat().value).toBe(""); expect(document.activeElement?.contains(the) && document.activeElement !== document.body).toBe(true);
    expect(goi(/^\/api\/review/).map((g) => g.url)).toEqual(["/api/review/intake", "/api/review/prepare"]); expect(luong()).toEqual([]);
    expect(document.body.textContent).toContain("Đây có vẻ là Hợp đồng dịch vụ."); expect(document.body.textContent).not.toContain(HOI_LAN_HAI);
    expect(JSON.stringify([...may.chats.values()])).not.toContain(HOI_LAN_HAI);
    await bam("Huỷ"); expect(document.body.textContent).toContain(HOI_LAN_HAI);           // huỷ ở bước chọn bên thì thẻ mở lại để chọn
  });
  it("[Chỉ hỏi đáp]: gửi câu và tài liệu làm ngữ cảnh, không rà soát", async () => {
    await mo(); await bam("Chỉ hỏi đáp"); await waitFor(() => expect(luong().length).toBe(1));
    expect(luong()[0].body).toMatchObject({ prompt: CAU, intake_id: NHAN_DIEN.intake_id }); expect(goi(/prepare/)).toEqual([]); expect(khung()).toBeNull();
  });
  it("bỏ tệp: đóng khung, chữ còn, tiêu điểm về ô chat; kẹp tệp khác cũng đóng khung", async () => {
    const truoc = await mo(); await bam("Bỏ tệp đính kèm"); expect(khung()).toBeNull(); expect(document.activeElement).toBe(oChat()); conNguyen(truoc, CAU);
    await kep(); await guiCau(CAU); expect(khung()).toBeTruthy(); await kep("khac.pdf"); expect(khung()).toBeNull();
  });
});

describe("đã bấm [Rà soát hợp đồng]", () => {
  const bamRaSoat = async () => { await mo(); await act(async () => { fireEvent.click(within(khung()!).getByRole("button", { name: "Rà soát hợp đồng" })); }); await yen(); };
  it("bản scan: tới thẳng bước xác nhận chữ viết tay và chọn bên", async () => {
    may.raSoat = (d) => (d === "intake" ? NHAN_DIEN : CHUAN_BI_SCAN);
    await bamRaSoat(); await chonBen(); expect(document.body.textContent).toContain("Đã xác nhận 0/1"); expect(document.body.textContent).not.toContain(HOI_LAN_HAI);
  });
  it("loại không rà soát được, chưa chắc loại: báo và hỏi như trước, không tự rà soát", async () => {
    may.raSoat = () => ({ ...NHAN_DIEN, hanh_dong: "chua_ho_tro", loai_hop_dong: { ...NHAN_DIEN.loai_hop_dong, ho_tro: false } });
    await bamRaSoat(); await waitFor(() => expect(document.body.textContent).toContain("Hệ thống chưa hỗ trợ rà soát hợp đồng dịch vụ."));
    expect(goi(/prepare/)).toEqual([]);
    may.raSoat = () => ({ ...NHAN_DIEN, hanh_dong: "xac_nhan_loai" }); await kep(); await guiCau(CAU);
    await act(async () => { fireEvent.click(within(khung()!).getByRole("button", { name: "Rà soát hợp đồng" })); }); await yen();
    await waitFor(() => expect(document.body.textContent).toContain("Bạn chọn giúp loại hợp đồng.")); expect(goi(/prepare/)).toEqual([]);
  });
  it("câu có số giấy tờ: hỏi che trước, chọn xong vẫn đi rà soát, không hỏi lại", async () => {
    await dungCanh({ the: "vay" } as Parameters<typeof dungCanh>[0]); window.history.replaceState(null, "", "/chat?id=c1");           // đoạn chat đang có thẻ thì mới xét câu này
    await moChat(); await waitFor(() => expect(document.querySelector("form[id^=draft-]")).toBeTruthy());
    await kep(); await guiCau("sửa số căn cước của tôi thành 001080000901 giúp tôi");
    await act(async () => { fireEvent.click(within(khung()!).getByRole("button", { name: "Rà soát hợp đồng" })); }); await yen();
    const hop = screen.queryByRole("group", { name: "Tin nhắn chưa gửi" });
    expect(hop).toBeTruthy(); expect(khung()).toBeNull(); expect(goi(/^\/api\/review/)).toEqual([]);
    await act(async () => { fireEvent.click(within(hop!).getAllByRole("button").find((b) => /nhãn/i.test(b.textContent ?? ""))!); }); await yen();
    await chonBen(); expect(document.body.textContent).not.toContain(HOI_LAN_HAI); expect(goi(/^\/api\/review\/intake$/)[0].toan).not.toContain("001080000901");
  });
});

it("[Soạn văn bản mới]: mở danh sách loại; đóng lại thì khung còn đó", async () => {
  const truoc = await mo(); await bam("Soạn văn bản mới");
  expect(screen.getByRole("button", { name: /hợp đồng vay tiền/i })).toBeTruthy(); expect(khung()).toBeNull(); conNguyen(truoc, CAU);
  await guiCau(CAU); expect(document.activeElement).toBe(khung()); conNguyen(truoc, CAU);
  await bam("Soạn văn bản mới"); await bam(/hợp đồng vay tiền/i);
  await waitFor(() => expect(document.querySelector("form[id^=draft-]")).toBeTruthy()); expect(khung()).toBeNull(); expect(screen.queryByRole("button", { name: "Bỏ tệp đính kèm" })).toBeNull(); expect(goi(DA_GUI)).toEqual([]);
});
it("cờ đọc file bật và được soạn: câu nhờ sửa đi đọc file, không có khung này", async () => {
  may.nhapTep = () => ({ buoc: "chua_ho_tro", draft_id: "a".repeat(32), cac_loai: [], warnings: [], anh_xa: {}, ten: "di chúc", ra_soat: false });
  await mo(); expect(khung()).toBeNull(); await screen.findByRole("dialog"); expect(goi(/^\/api\/drafting\/import$/).length).toBe(1); expect(goi(/^\/api\/review/)).toEqual([]);
});
