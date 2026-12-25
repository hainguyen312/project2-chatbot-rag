// @vitest-environment jsdom
/** Cờ HUONG_DAN: hướng dẫn hỏi câu đầu tiên (bước 1, bước 2, xong, mở lại). Trang chat thật, máy chủ giả, dữ liệu giả. */
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { bam, dongMay, dungMay, guiCau, luong, may, oChat, yen } from "./may-chat";
import ChatPage from "@/app/chat/page";
import { CAU_MAU, KHOA_DA_XEM, LINH_VUC_THIEU, theBuoc2 } from "@/lib/huong-dan";
import type { Message, Passage } from "@/store/chat-store";

const fb = vi.hoisted(() => { process.env.NEXT_PUBLIC_HUONG_DAN = "1"; process.env.NEXT_PUBLIC_DRAFTING = "1"; process.env.NEXT_PUBLIC_REVIEW_IN_CHAT = "1"; return { user: null as object | null }; });
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
const token = vi.hoisted(() => async () => "tok");
vi.mock("@/hooks/useAuth", () => ({ useAuth: () => ({ user: fb.user, loading: false, configured: true, getIdToken: token, signOut: async () => {} }) }));
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: () => null }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: ({ src }: { src: string }) => <i data-testid={src} />, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));

const DIEU = { ten: "Điều 137. Bảo vệ thai sản", noi_dung: "Nội dung giả.", vbqppl: "(Điều 137 Bộ luật số 45/2019/QH14, có hiệu lực từ 01/01/2021)", source: "db" } as unknown as Passage;
const KHAC = { ...DIEU, ten: "Điều 35. Khác", vbqppl: "(Điều 35 Bộ luật số 45/2019/QH14, có hiệu lực từ 01/01/2021)" } as Passage;
const DO = "Căn cứ là Điều 137 Bộ luật Lao động số 45/2019/QH14.", LUU_Y = "Trợ lý có thể nhầm.";
const traLoi = (text: string, passages: Passage[], them: object = {}) => { may.suKien = [{ type: "meta", action: "proceed", passages, ...them }, { type: "token", text }, { type: "done" }]; };
const the = () => screen.queryByRole("region", { name: "Hướng dẫn lần đầu" });
const tieuDe = () => { const t = the(); return t ? within(t).getByRole("heading").textContent : null; };
const chu = () => the()?.textContent ?? "";
const CHON = "Chọn một câu để hỏi thử, hoặc gõ câu của bạn", GUI = "Bấm nút gửi để hỏi câu của bạn", XONG = "Xong. Bạn đã biết hỏi và tự kiểm lại.", NUT_DO = "Bấm nút đỏ ở trên để đọc điều luật";
const chatCu = (id: string, messages: object[] = []) => may.chats.set(id, { _id: id, title: `Đoạn ${id}`, title_source: "user", pinned: false, messages, updated_at: "2026-12-24T09:00:00Z" });
const HOI = { role: "user", content: "Câu cũ" }, DAP = { role: "assistant", content: DO, passages: [DIEU, KHAC] };
async function mo() {
  const r = render(<ChatPage />);
  if (fb.user) await waitFor(() => expect(may.goi.some((g) => g.url === "/api/chats")).toBe(true));
  await yen();
  return r;
}
const taiLai = async () => { cleanup(); const { chatActions } = await import("@/store/chat-store"); await chatActions.setUserId(null); return mo(); };
let cuon: Element[] = [];

beforeEach(() => {
  dungMay(); fb.user = { uid: "u1" }; may.soan = false; window.history.replaceState(null, "", "/chat");
  cuon = []; Element.prototype.scrollIntoView = function () { if (this.tagName === "SECTION") cuon.push(this); };
});
afterEach(dongMay);

describe("chọn thẻ bước 2 theo câu trả lời", () => {
  const m = (x: object): Message => ({ role: "assistant", content: "Theo quy định thì được.", ...x }) as Message;
  it.each([
    ["có nút đỏ", m({ content: DO, passages: [DIEU, KHAC] }), NUT_DO, "Trợ lý có thể nhầm. Bạn nên so câu trả lời với điều luật gốc."],
    ["có tài liệu, không nút đỏ", m({ passages: [DIEU, KHAC] }), 'Bấm "Xem 2 tài liệu đã tra" ở trên', "Trợ lý có thể nhầm. Bạn mở ra xem câu trả lời dựa vào đâu."],
    ["không tài liệu", m({}), "Câu này chưa có điều luật kèm theo", "Bạn hỏi tiếp hoặc kể rõ hơn nhé."],
    ["danh sách tài liệu trống", m({ passages: [] }), "Câu này chưa có điều luật kèm theo", "Bạn hỏi tiếp hoặc kể rõ hơn nhé."],
  ])("%s", (_t, tin, td, c) => expect(theBuoc2(tin)).toEqual({ tieuDe: td, chu: c }));
  it.each([["an_toan", m({ passages: [DIEU], content: DO, an_toan: { loai: "x" } })], ["kind", m({ kind: "intake" })], ["tin của người dùng", m({ role: "user" })], ["chưa có tin", undefined]])("%s: không hiện gì", (_t, tin) => expect(theBuoc2(tin)).toBeNull());
});

describe("bước 1", () => {
  it("người mới: đúng chữ, ẩn hình động, mô tả, gợi ý cũ và dòng kéo thả; không lấy tiêu điểm", async () => {
    await mo();
    expect(tieuDe()).toBe(CHON);
    expect(chu()).toContain("Bước 1 trong 2"); expect(chu()).toContain("Đừng gõ số giấy tờ hay số tài khoản thật vào ô chat.");
    expect(within(the()!).getAllByRole("button").map((b) => b.textContent)).toEqual(["Bỏ qua", "Đang mang thai có bị sa thải không?", "Điều kiện để được kết hôn là gì?", "Vay tiền không trả có bị đi tù không?"]);
    expect(screen.queryByTestId("/lottie/hero-seal.json")).toBeNull(); expect(screen.queryByRole("list", { name: "Câu hỏi gợi ý" })).toBeNull();
    expect(document.body.textContent).not.toMatch(/Hỏi bằng lời của bạn|Kéo thả/);
    expect(document.body.textContent).toContain("Chỉ để tham khảo, không thay luật sư.");
    expect(document.activeElement).toBe(document.body); expect(cuon).toEqual([]);
    expect(CAU_MAU.join()).not.toMatch(/giao thông|xe|đất|nhà|bảo hiểm/i);
  });

  it("danh sách chat chưa tải xong, hoặc tải lỗi, thì chưa hiện", async () => {
    let tha = () => {}; const cho = new Promise<void>((ok) => { tha = ok; }), cu = globalThis.fetch;
    vi.stubGlobal("fetch", vi.fn(async (u: RequestInfo | URL, i?: RequestInit) => { if (String(u) === "/api/chats") await cho; return cu(u, i); }));
    render(<ChatPage />); await act(async () => {});
    expect(the()).toBeNull(); expect(screen.getByRole("list", { name: "Câu hỏi gợi ý" })).toBeTruthy();
    tha(); await waitFor(() => expect(tieuDe()).toBe(CHON));
    vi.stubGlobal("fetch", vi.fn(async (u: RequestInfo | URL, i?: RequestInit) => (String(u) === "/api/chats" ? new Response("{}", { status: 500 }) : cu(u, i))));
    await taiLai(); expect(the()).toBeNull();
  });

  it("đã có đoạn chat có tin thì không hiện, kể cả khi mở đoạn mới; chỉ có đoạn trống thì vẫn hiện", async () => {
    chatCu("c1", [HOI, DAP]); await mo();
    expect(the()).toBeNull();
    await bam(/Đoạn chat mới/); await waitFor(() => expect(document.querySelector("#empty-title")).toBeTruthy());
    expect(the()).toBeNull(); expect(screen.getByRole("list", { name: "Câu hỏi gợi ý" })).toBeTruthy();
    may.chats.clear(); chatCu("c2"); await taiLai();
    expect(tieuDe()).toBe(CHON);
  });

  it("bấm câu mẫu là gửi luôn, thẻ đóng và ghi đã xem, không lưu câu hỏi", async () => {
    await mo(); await bam("Điều kiện để được kết hôn là gì?");
    await waitFor(() => expect(luong().length).toBe(1));
    expect(luong()[0].body!.prompt).toBe("Điều kiện để được kết hôn là gì?");
    expect(localStorage.getItem(KHOA_DA_XEM)).toBe('{"hoi":1}');
  });

  it("bỏ qua: về màn hình cũ, tải lại không hiện nữa", async () => {
    await mo(); await bam("Bỏ qua");
    expect(the()).toBeNull(); expect(screen.getByRole("list", { name: "Câu hỏi gợi ý" })).toBeTruthy(); expect(document.activeElement).toBe(oChat());
    expect(localStorage.getItem(KHOA_DA_XEM)).toBe('{"hoi":1}');
    await taiLai(); expect(the()).toBeNull();
  });

  it("giá trị đã lưu bị hỏng, hoặc của phần khác: vẫn hiện, và giữ phần khác khi ghi", async () => {
    localStorage.setItem(KHOA_DA_XEM, "[hỏng"); await mo(); expect(tieuDe()).toBe(CHON);
    localStorage.setItem(KHOA_DA_XEM, '{"soan":1}'); await taiLai(); expect(tieuDe()).toBe(CHON);
    await bam("Bỏ qua"); expect(JSON.parse(localStorage.getItem(KHOA_DA_XEM)!)).toEqual({ soan: 1, hoi: 1 });
  });

  it("vừa đăng nhập, ô có sẵn chữ: bản 'Bấm nút gửi', tiêu điểm vẫn ở ô nhập", async () => {
    fb.user = null; const r = await mo();
    fireEvent.change(oChat(), { target: { value: "Công ty nợ lương thì làm gì?" } });
    fb.user = { uid: "u1" }; await act(async () => { r.rerender(<ChatPage />); });
    await waitFor(() => expect(tieuDe()).toBe(GUI));
    expect(within(the()!).getAllByRole("button").map((b) => b.textContent)).toEqual(["Bỏ qua"]);
    expect(document.activeElement).toBe(oChat()); expect(oChat().value).toBe("Công ty nợ lương thì làm gì?"); expect(cuon).toEqual([]);
    fireEvent.change(oChat(), { target: { value: "" } }); expect(tieuDe()).toBe(GUI);       // không co giãn lúc đang gõ
  });

  it("gõ khi thẻ đang hiện: thẻ giữ nguyên, không đẩy ô nhập", async () => {
    await mo(); fireEvent.change(oChat(), { target: { value: "Tôi" } });
    expect(tieuDe()).toBe(CHON); expect(within(the()!).getAllByRole("button").length).toBe(4);
  });
});

describe("bước 2 và xong", () => {
  it("nút đỏ: hiện một lần cuộn; mở căn cứ thì xong; Đã hiểu thì đóng hẳn", async () => {
    traLoi(DO, [DIEU, KHAC]); await mo(); await bam(CAU_MAU[0]);
    await waitFor(() => expect(tieuDe()).toBe(NUT_DO));
    expect(chu()).toContain("Bước 2 trong 2"); expect(chu()).toContain(LUU_Y); expect(cuon.length).toBe(1);
    expect(document.querySelector("article")!.contains(the())).toBe(false);
    expect(document.querySelector("article")!.compareDocumentPosition(the()!) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    fireEvent.change(oChat(), { target: { value: "x" } }); expect(cuon.length).toBe(1);
    await bam(/Điều 137, Bộ luật/);
    expect(tieuDe()).toBe(XONG);
    expect(chu()).toContain("Đây là thông tin tham khảo, không thay luật sư.");
    expect(chu()).toContain(`Dữ liệu còn thiếu vài lĩnh vực như ${LINH_VUC_THIEU}. Khi đó trợ lý có thể tìm thêm trên web.`);
    expect(within(the()!).getByRole("link", { name: /Xem hợp đồng trước khi ký/ }).getAttribute("href")).toBe("/review");
    expect(within(the()!).queryByRole("button", { name: /Soạn văn bản/ })).toBeNull();       // tài khoản không được soạn
    await bam("Đã hiểu"); expect(the()).toBeNull();
    await guiCau("Câu nữa"); await waitFor(() => expect(luong().length).toBe(2)); expect(the()).toBeNull();
  });

  it("không có nút đỏ: số trên thẻ đúng số trên nút; mở bằng 'Xem tài liệu' cũng là xong, đóng khung thẻ vẫn còn", async () => {
    traLoi("Theo quy định thì được.", [DIEU, KHAC, KHAC]); await mo(); await bam(CAU_MAU[1]);
    await waitFor(() => expect(tieuDe()).toBe('Bấm "Xem 3 tài liệu đã tra" ở trên'));
    const nut = screen.getByRole("button", { name: "Xem các tài liệu đã tra cứu" }); expect(nut.textContent).toBe("Xem 3 tài liệu đã tra");
    fireEvent.click(nut); expect(tieuDe()).toBe(XONG); fireEvent.click(nut); expect(tieuDe()).toBe(XONG);
  });

  it("hỏi tiếp thì thẻ xuống câu mới nhất; mở căn cứ câu cũ không tính; sang đoạn khác thì thẻ không theo, quay lại cũng không", async () => {
    traLoi("Chào bạn.", []); await mo(); await guiCau("Chào");
    await waitFor(() => expect(tieuDe()).toBe("Câu này chưa có điều luật kèm theo"));
    traLoi(DO, [DIEU]); await guiCau("Mang thai có bị sa thải không?"); await waitFor(() => expect(tieuDe()).toBe(NUT_DO));
    await guiCau("Hỏi thêm"); await waitFor(() => expect(screen.getAllByRole("button", { name: /Điều 137, Bộ luật/ }).length).toBe(2));
    expect(screen.getAllByRole("region", { name: "Hướng dẫn lần đầu" }).length).toBe(1);
    fireEvent.click(screen.getAllByRole("button", { name: /Điều 137, Bộ luật/ })[0]); expect(tieuDe()).toBe(NUT_DO);
    const { chatActions } = await import("@/store/chat-store"), id = chatActions.getActiveChat()!._id;
    await bam(/Đoạn chat mới/); await waitFor(() => expect(chatActions.getActiveChat()?._id).not.toBe(id)); expect(the()).toBeNull();
    await act(async () => { chatActions.setActiveChat(id); }); expect(the()).toBeNull();
  });

  /** Thay trả lời của /api/stream cho tới khi gọi hàm trả về. */
  const hong = (f: () => Response) => { const cu = globalThis.fetch; vi.stubGlobal("fetch", vi.fn(async (u: RequestInfo | URL, i?: RequestInit) => (String(u) === "/api/stream" ? f() : cu(u, i)))); return () => vi.stubGlobal("fetch", cu); };
  const dong = (xs: object[]) => new Response(xs.map((e) => `data: ${JSON.stringify(e)}\n\n`).join(""), { status: 200 });
  const META = { type: "meta", action: "proceed", passages: [DIEU] }, CHU = { type: "token", text: DO };
  it.each([
    ["mất mạng trước khi có trả lời", () => { throw new TypeError("mất mạng"); }],
    ["mất mạng giữa chừng", () => new Response(new ReadableStream({ start(c) { c.enqueue(new TextEncoder().encode(`data: ${JSON.stringify(META)}\n\n`)); c.error(new TypeError("đứt")); } }), { status: 200 })],
    ["HTTP 502", () => new Response(JSON.stringify({ error: "x" }), { status: 502 })],
    ["HTTP 429", () => new Response(JSON.stringify({ error: "Hết lượt hôm nay." }), { status: 429 })],
    ["sự kiện error, kể cả khi đã có chữ và tài liệu", () => dong([META, CHU, { type: "error", message: "hỏng" }, { type: "done" }])],
    ["luồng đứt, thiếu done", () => dong([META, CHU])],
    ["xong mà không có chữ nào", () => dong([META, { type: "done" }])],
  ] as [string, () => Response][])("lỗi (%s): không hiện thẻ; hỏi lại được thì bước 2 vẫn hiện", async (_t, f) => {
    const lanh = hong(f), so = () => [...may.chats.values()].flatMap((c) => c.messages as Message[]).filter((m) => m.role === "assistant").length;
    await mo(); await bam(CAU_MAU[2]); await waitFor(() => expect(so()).toBe(1)); await yen();
    expect(the()).toBeNull(); expect(screen.getByRole("button", { name: "Xem hướng dẫn" })).toBeTruthy();
    await guiCau("Hỏi lại lần nữa"); await waitFor(() => expect(so()).toBe(2)); expect(the()).toBeNull();      // vẫn hỏng
    lanh(); traLoi(DO, [DIEU]); await guiCau(CAU_MAU[2]); await waitFor(() => expect(tieuDe()).toBe(NUT_DO));
  });

  it("đang ở bước 2 mà câu sau hỏng thì thẻ ẩn; câu sau nữa được thì hiện lại", async () => {
    traLoi(DO, [DIEU]); await mo(); await bam(CAU_MAU[0]); await waitFor(() => expect(tieuDe()).toBe(NUT_DO));
    const lanh = hong(() => new Response("{}", { status: 500 })); await guiCau("Câu hai"); await waitFor(() => expect(document.querySelectorAll("article").length).toBe(2)); expect(the()).toBeNull();
    lanh(); await guiCau("Câu ba"); await waitFor(() => expect(tieuDe()).toBe(NUT_DO));
  });

  it("nút đóng bảng căn cứ có tên cho trình đọc màn hình", async () => {
    traLoi(DO, [DIEU]); await mo(); await bam(CAU_MAU[0]); await waitFor(() => expect(tieuDe()).toBe(NUT_DO)); await bam(/Điều 137, Bộ luật/);
    const nut = screen.getAllByRole("button", { name: "Đóng căn cứ pháp lý" }); expect(nut.length).toBe(2);       // bản máy tính và bản điện thoại
    fireEvent.click(nut[0]); expect(screen.queryByRole("button", { name: "Đóng căn cứ pháp lý" })).toBeNull();
  });

  it("bỏ qua ở bước 2 thì thôi", async () => {
    await mo(); await bam(CAU_MAU[2]);
    await waitFor(() => expect(tieuDe()).toBe("Câu này chưa có điều luật kèm theo"));
    await bam("Bỏ qua"); expect(the()).toBeNull();
  });

  it("được soạn: có lối Soạn văn bản, tên lấy từ máy chủ, bấm thì mở danh sách loại", async () => {
    may.soan = true; may.loai = [{ ma: "a", ten: "loại giả một", mo_ta: "x" }, { ma: "b", ten: "loại giả hai", mo_ta: "y" }];
    traLoi(DO, [DIEU]); await mo(); await bam(CAU_MAU[0]); await waitFor(() => expect(tieuDe()).toBe(NUT_DO));
    await bam(/Điều 137, Bộ luật/);
    const nut = within(the()!).getByRole("button", { name: /Soạn văn bản/ }); expect(nut.textContent).toContain("Loại giả một, loại giả hai");
    await act(async () => { fireEvent.click(nut); }); expect(screen.getByRole("group", { name: "Chọn loại văn bản" })).toBeTruthy();
  });

  it("được soạn nhưng không có loại nào bật: không có lối soạn", async () => {
    may.soan = true; may.loai = []; traLoi(DO, [DIEU]); await mo(); await bam(CAU_MAU[0]); await waitFor(() => expect(tieuDe()).toBe(NUT_DO));
    await bam(/Điều 137, Bộ luật/); expect(tieuDe()).toBe(XONG); expect(within(the()!).queryByRole("button", { name: /Soạn văn bản/ })).toBeNull();
  });
});

describe("đoạn chat có lời nhắn an toàn", () => {
  const AN_TOAN = { an_toan: { loai: "bao_luc", doan: "Bạn gọi 113 ngay nhé." } };
  it("câu đầu có an_toan: không bước 2, không nút mở lại", async () => {
    traLoi(DO, [DIEU], AN_TOAN); await mo(); await guiCau("Tôi đang bị đánh"); await waitFor(() => expect([...may.chats.values()].some((c) => (c.messages as Message[]).some((m) => m.an_toan))).toBe(true)); await yen();
    expect(the()).toBeNull(); expect(screen.queryByRole("button", { name: "Xem hướng dẫn" })).toBeNull();
    expect(document.body.textContent).toContain("Chỉ để tham khảo, không thay luật sư.");
  });
  it("an_toan ở lượt sau: thẻ đang theo cũng biến mất, lượt thường tiếp theo cũng không có", async () => {
    traLoi(DO, [DIEU]); await mo(); await bam(CAU_MAU[0]); await waitFor(() => expect(tieuDe()).toBe(NUT_DO));
    traLoi(DO, [DIEU], AN_TOAN); await guiCau("Tôi đang bị đánh"); await yen(); expect(the()).toBeNull();
    traLoi(DO, [DIEU]); await guiCau("Hỏi tiếp"); await waitFor(() => expect(luong().length).toBe(3)); await yen(); expect(the()).toBeNull();
  });
});

describe("mở lại", () => {
  it("đoạn chat trống: hiện bước 1, tiêu điểm vào tiêu đề", async () => {
    localStorage.setItem(KHOA_DA_XEM, '{"hoi":1}'); await mo(); expect(the()).toBeNull();
    await bam("Xem hướng dẫn"); expect(tieuDe()).toBe(CHON);
    expect(document.activeElement).toBe(within(the()!).getByRole("heading"));
  });
  it("đoạn đã có tin: bước 1 ở cuối, cuộn tới, không tạo đoạn mới; gửi câu mẫu thì qua bước 2", async () => {
    chatCu("c1", [HOI, DAP]); traLoi(DO, [DIEU]); await mo(); expect(the()).toBeNull();
    await bam("Xem hướng dẫn"); expect(tieuDe()).toBe(CHON); expect(cuon).toEqual([the()]); expect(document.activeElement).toBe(within(the()!).getByRole("heading"));
    expect(may.goi.some((g) => g.method === "POST" && g.url === "/api/chats")).toBe(false);
    await bam(CAU_MAU[0]); await waitFor(() => expect(tieuDe()).toBe(NUT_DO)); expect(may.chats.size).toBe(1);
  });
  it("sang đoạn chat khác thì thẻ mở lại không đi theo", async () => {
    chatCu("c1", [HOI, DAP]); chatCu("c2", [HOI, DAP]); await mo(); await bam("Xem hướng dẫn"); expect(the()).toBeTruthy();
    const { chatActions } = await import("@/store/chat-store"); await act(async () => { chatActions.setActiveChat(chatActions.getActiveChat()!._id === "c1" ? "c2" : "c1"); });
    expect(the()).toBeNull();
  });
  it("khách: không tự hiện; mở lại thì thấy, bấm câu mẫu là điền vào ô, không gửi", async () => {
    fb.user = null; await mo(); expect(the()).toBeNull();
    await bam("Xem hướng dẫn"); expect(tieuDe()).toBe(CHON); await bam(CAU_MAU[2]);
    expect(oChat().value).toBe(CAU_MAU[2]); expect(document.activeElement).toBe(oChat()); expect(luong()).toEqual([]); expect(the()).toBeTruthy();
  });
});

// Để cuối: chỗ nhớ tạm sống tới khi tải lại trang thật
it("trình duyệt chặn lưu: nhớ trong bộ nhớ trang, mở đoạn mới không hiện lại", async () => {
  vi.spyOn(window, "localStorage", "get").mockImplementation(() => { throw new DOMException("chặn", "SecurityError"); });
  await mo(); expect(tieuDe()).toBe(CHON); await bam("Bỏ qua"); expect(the()).toBeNull();
  await bam(/Đoạn chat mới/); await yen(); expect(the()).toBeNull();
});
