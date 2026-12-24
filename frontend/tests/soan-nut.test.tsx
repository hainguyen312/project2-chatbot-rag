// @vitest-environment jsdom
/** Nút [Soạn văn bản] trên ô chat và [Soạn văn bản này] dưới câu trả lời (07-sua-bang-loi.md mục 12), trên trang chat thật. */
import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { bam, dongMay, dungCanh, dungMay, guiCau, luong, may, moChat, oChat, yen } from "./may-chat";
import { docBan } from "@/lib/draft-form";

vi.hoisted(() => { process.env.NEXT_PUBLIC_DRAFTING = "1"; });
const user = { uid: "u1" }, lay = async () => "tok";
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
vi.mock("@/hooks/useAuth", () => ({ useAuth: () => ({ user, loading: false, configured: true, getIdToken: lay, signOut: async () => {} }) }));
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: () => null }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));

const LOAI = [{ ma: "vay", ten: "hợp đồng vay tiền", mo_ta: "Dùng khi sắp giao tiền." }, { ma: "xac_nhan_no", ten: "giấy xác nhận nợ", mo_ta: "Dùng khi đã giao tiền." }];
type Tin = { role: string; content: string; kind?: string; soan_loai?: string; draft?: { id: string; loai: string; trang_thai: string; cho?: string } };
const tin = (id: string) => (may.chats.get(id)!.messages ?? []) as Tin[];
const the = (id: string) => tin(id).filter((m) => m.kind === "draft").map((m) => m.draft!);
const nut = () => screen.queryByRole("button", { name: "Soạn văn bản" });
const nay = () => screen.queryByRole("button", { name: /^Soạn văn bản này/ });
const ds = () => screen.queryByRole("group", { name: "Chọn loại văn bản" });
const traLoi = (soan_loai?: string) => [{ type: "meta", action: "proceed", passages: [], ...(soan_loai ? { soan_loai } : {}) }, { type: "token", text: "Vay tiền thì nên lập giấy." }, { type: "done" }];

beforeEach(() => { dungMay(); may.loai = LOAI; });
afterEach(dongMay);

describe("nút trên ô chat", () => {
  it("mỗi loại một dòng giải thích; chọn thì mở thẻ, đặt tên đoạn chat, không gọi mô hình", async () => {
    await moChat();
    expect(ds()).toBeNull();
    await bam("Soạn văn bản");
    expect(within(ds()!).getAllByRole("listitem").map((x) => x.textContent)).toEqual(["Hợp đồng vay tiềnDùng khi sắp giao tiền.", "Giấy xác nhận nợDùng khi đã giao tiền."]);
    expect(nut()!.getAttribute("aria-expanded")).toBe("true");
    await bam(/^Giấy xác nhận nợ/);
    await waitFor(() => expect(may.chats.size).toBe(1));
    const [id] = [...may.chats.keys()];
    await waitFor(() => expect(may.chats.get(id)!.title).toBe("Soạn giấy xác nhận nợ"));
    expect(the(id)).toMatchObject([{ loai: "xac_nhan_no", trang_thai: "dang_dien" }]);
    expect(ds()).toBeNull();
    expect(luong()).toEqual([]);
    expect(may.goi.some((g) => g.url === "/api/drafting/edit" || g.url === "/api/chats/title")).toBe(false);
  });

  it("Esc và nút đóng: đóng danh sách, tiêu điểm về nút; bấm ra ngoài thì đóng", async () => {
    await moChat();
    await bam("Soạn văn bản");
    expect(ds()!.contains(document.activeElement)).toBe(true);
    await act(async () => { fireEvent.keyDown(document.activeElement!, { key: "Escape" }); });
    expect(ds()).toBeNull(); expect(document.activeElement).toBe(nut());
    await bam("Soạn văn bản"); await bam("Đóng danh sách loại văn bản");
    expect(ds()).toBeNull(); expect(document.activeElement).toBe(nut());
    await bam("Soạn văn bản");
    await act(async () => { fireEvent.pointerDown(oChat()); });
    expect(ds()).toBeNull();
  });

  it("bấm hai lần liền: chỉ một thẻ", async () => {
    await moChat();
    await bam("Soạn văn bản");
    const b = within(ds()!).getByRole("button", { name: /^Hợp đồng vay tiền/ });
    await act(async () => { fireEvent.click(b); fireEvent.click(b); });
    await yen();
    expect(may.chats.size).toBe(1);
    expect(the([...may.chats.keys()][0])).toHaveLength(1);
  });

  it("đang điền dở loại khác thì hỏi, thẻ cũ giữ nguyên; cùng loại thì về lại thẻ đang mở", async () => {
    const cu = await dungCanh({});
    await moChat();
    await waitFor(() => expect(document.querySelector("[data-truong=so_tien]")).toBeTruthy());
    const v = JSON.stringify(docBan("u1", cu)!.v);
    await bam("Soạn văn bản"); await bam(/^Hợp đồng vay tiền/);
    expect(the("c1")).toHaveLength(1);
    await bam("Soạn văn bản"); await bam(/^Giấy xác nhận nợ/);
    await waitFor(() => expect(the("c1")).toHaveLength(2));
    expect(the("c1")).toMatchObject([{ id: cu, trang_thai: "dang_dien" }, { loai: "xac_nhan_no", cho: "bo_ban_cu" }]);
    expect(JSON.stringify(docBan("u1", cu)!.v)).toBe(v);
  });

  it("không lưu được thì báo, không để lại bản điền nào", async () => {
    await moChat();
    may.hong = true;
    await bam("Soạn văn bản"); await bam(/^Hợp đồng vay tiền/);
    expect(document.querySelector("form [role=alert]")!.textContent).toMatch(/Chưa lưu được thay đổi trên thẻ|Chưa mở được thẻ/);   // ngay trên ô chat: điện thoại không thấy thanh bên
    expect(Object.keys(sessionStorage).filter((k) => k.startsWith("draft:"))).toEqual([]);
    expect(oChat().disabled).toBe(false);
  });
});

describe("nút dưới câu trả lời", () => {
  it("câu trả lời về loại đang bật: có nút, bấm là mở thẻ, không gửi thêm câu nào", async () => {
    may.suKien = traLoi("vay");
    await moChat();
    await guiCau("vay tiền có cần lập hợp đồng không?");
    await waitFor(() => expect(nay()).toBeTruthy());
    expect(nay()!.textContent).toBe("Soạn văn bản này (hợp đồng vay tiền)");
    const id = [...may.chats.keys()][0];
    expect(tin(id).at(-1)).toMatchObject({ role: "assistant", soan_loai: "vay" });
    await bam(/^Soạn văn bản này/);
    await waitFor(() => expect(the(id)).toMatchObject([{ loai: "vay", trang_thai: "dang_dien" }]));
    expect(luong()).toHaveLength(1);
  });
  it.each([["không kèm loại", undefined], ["loại không có trong danh sách", "thue_nha"]])("%s: không có nút", async (_, ma) => {
    may.suKien = traLoi(ma);
    await moChat();
    await guiCau("vay tiền có cần lập hợp đồng không?");
    await waitFor(() => expect(document.body.textContent).toContain("Vay tiền thì nên lập giấy."));
    expect(nay()).toBeNull();
  });
});

it("người ngoài danh sách: không nút nào, kể cả với đoạn chat từng có soan_loai", async () => {
  may.soan = false;
  may.chats.set("c1", { _id: "c1", title: "Cũ", title_source: "llm", pinned: false, updated_at: "2026-12-24T09:00:00Z", messages: [{ role: "user", content: "vay tiền cần gì" }, { role: "assistant", content: "Cần lập giấy.", soan_loai: "vay" }] });
  await moChat();
  await waitFor(() => expect(document.body.textContent).toContain("Cần lập giấy."));
  expect(nut()).toBeNull(); expect(nay()).toBeNull();
  expect(document.body.textContent).not.toContain("Soạn văn bản");
});
it("bản dựng không có rà soát trong chat: tin có lời mời rà soát cũng không ra nút", async () => {
  may.chats.set("c1", { _id: "c1", title: "Cũ", title_source: "llm", pinned: false, updated_at: "2026-12-24T09:00:00Z", messages: [{ role: "user", content: "soạn cọc" }, { role: "assistant", content: "Chưa soạn được.", moi_ra_soat: "Đã có bản sẵn?" }] });
  await moChat();
  await waitFor(() => expect(document.body.textContent).toContain("Chưa soạn được."));
  expect(screen.queryByRole("button", { name: /rà soát giúp/ })).toBeNull();
});
it("máy chủ cũ chưa trả danh sách loại: không có nút", async () => {
  may.loai = null;
  await moChat();
  expect(nut()).toBeNull();
});
