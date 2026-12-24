// @vitest-environment jsdom
/** Sửa bằng lời trên trang chat thật: bảng trước → sau, chỉ [Đồng ý] mới áp dụng, hoàn tác, chữ lưu vào chat (07-sua-bang-loi.md mục 8). */
import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MAU, V_MAU, bam, dangHoi, dongMay, dungCanh, dungMay, guiCau, luong, may, moChat, oChat, raNgoai } from "./may-chat";
import { catVanBan, docVanBan } from "@/lib/draft-doc";
import { docBan } from "@/lib/draft-form";

vi.hoisted(() => { process.env.NEXT_PUBLIC_DRAFTING = "1"; });
const user = { uid: "u1" }, lay = async () => "tok";
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
vi.mock("@/hooks/useAuth", () => ({ useAuth: () => ({ user, loading: false, configured: true, getIdToken: lay, signOut: async () => {} }) }));
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: () => null }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));

const bang = () => screen.queryByRole("group", { name: "Sửa bằng lời" });
const chu = () => bang()?.textContent ?? "";
const dong = () => [...bang()!.querySelectorAll("li")].map((d) => d.textContent!.replace("đổi thành", " → ").replace("Ô mới hiện ra.", " (mới)"));
const o = (id: string) => document.querySelector<HTMLInputElement>(`[data-truong="${id}"] input:not([type=radio])`)!;
const vb = (id: string) => docVanBan("u1", id)!;
const the = async (c: Parameters<typeof dungCanh>[0] = {}) => { const id = await dungCanh(c); await moChat(); if (!c.van_ban) await waitFor(() => expect(o("so_tien") ?? document.querySelector("[data-truong]")).toBeTruthy()); return id; };
const tinCuoi = () => (may.chats.get("c1")!.messages as { role: string; content: string; kind?: string }[]).slice(-2);

beforeEach(dungMay);
afterEach(dongMay);

describe("văn bản đã tạo", () => {
  it("bỏ lãi: nêu cả ô kéo theo; Đồng ý thì có bản mới, bản cũ còn nguyên; hoàn tác thì thêm bản giống bản trước", async () => {
    const id = await the({ van_ban: true });
    await guiCau("bỏ lãi");
    expect(chu()).toContain("Hợp đồng vay tiền, sửa từ bản 1");
    expect(dong()).toEqual(["Có tính lãi khôngCó tính lãi → Không tính lãi", "Lãi suất12%/năm → không còn dùng", "Khi nào trả lãiMột lần cùng nợ gốc → không còn dùng", "Trả chậm có phải trả lãi khôngCó (mới)", "Trả nợ sớm thì tính lãi thế nàoVẫn trả đủ lãi cả kỳ → không còn dùng", "Báo trước mấy ngàychưa điền (mới)"]);
    expect(vb(id).ban).toHaveLength(1);
    const cu = JSON.stringify(vb(id).ban[0]), n = may.goi.length;
    await guiCau("ok");
    await guiCau("đồng ý");
    expect(chu()).toContain("Bạn bấm nút Đồng ý trong bảng");
    expect(vb(id).ban).toHaveLength(1);
    expect(may.goi.slice(n).filter((g) => g.method !== "GET")).toEqual([]);
    await bam("Đồng ý");
    expect(bang()).toBeNull();
    expect(vb(id).ban.map((b) => b.so)).toEqual([1, 2]);
    expect(JSON.stringify(vb(id).ban[0])).toBe(cu);
    expect(JSON.stringify(vb(id).ban[1].khoi)).not.toContain("12%/năm");
    expect(tinCuoi()).toEqual([{ role: "user", content: "Yêu cầu sửa: có tính lãi không.", kind: "draft_sua" }, { role: "assistant", content: "Đã đổi có tính lãi không trong Bản 2.", kind: "draft_sua" }]);
    await bam("Hoàn tác");
    expect(chu()).toContain("hoàn tác lần sửa vừa rồi");
    expect(vb(id).ban).toHaveLength(2);
    await bam("Đồng ý");
    expect(vb(id).ban).toHaveLength(3);
    expect(vb(id).ban[2].khoi).toEqual(vb(id).ban[0].khoi);
    expect(vb(id).ban[2].v).toEqual(vb(id).ban[0].v);
    expect(screen.queryByRole("button", { name: "Hoàn tác" })).toBeNull();
    await guiCau("hoàn tác");
    expect(chu()).toContain("không có lần sửa bằng lời nào để hoàn tác");
  });

  it("thiếu ô bắt buộc hoặc mẫu đã đổi phiên bản: mở thẻ điền tiếp, chưa tạo bản", async () => {
    const id = await the({ van_ban: true });
    catVanBan("u1", { ...vb(id), ban: vb(id).ban.map((b) => ({ ...b, phien_ban_mau: 99 })) });
    await guiCau("đổi số tiền thành 60 triệu");
    expect(chu()).toContain("Mẫu đã cập nhật từ lúc bạn tạo văn bản");
    await bam("Đồng ý");
    expect(vb(id).ban).toHaveLength(1);
    await waitFor(() => expect(o("so_tien").value).toBe("60.000.000"));
  });

  it("không lưu được vào chat thì gỡ bản vừa thêm", async () => {
    const id = await the({ van_ban: true });
    await guiCau("đổi số tiền thành 60 triệu");
    may.hong = true;
    await bam("Đồng ý");
    expect(vb(id).ban).toHaveLength(1);
    expect(bang()).not.toBeNull();
  });

  it("hai văn bản, không mở cái nào: hỏi sửa cái nào", async () => {
    const id = await dungCanh({ van_ban: true }), hai = "22222222-2222-4333-8444-555555555555";
    catVanBan("u1", { ...vb(id), id: hai });
    const c = may.chats.get("c1")!;
    c.messages = [...(c.messages as object[]), { role: "assistant", content: "Đã tạo.", kind: "draft_file", draft_file: { id: hai, loai: "vay", ten: "hợp đồng vay tiền" } }];
    await moChat();
    await guiCau("đổi số tiền thành 60 triệu");
    expect(chu()).toContain("Bạn muốn sửa văn bản nào?");
    await act(async () => { fireEvent.click(within(bang()!).getAllByRole("button", { name: /bản 1/ })[0]); });
    await waitFor(() => expect(dong()).toEqual(["Số tiền vay50.000.000 đồng → 60.000.000 đồng"]));
    await bam("Đồng ý");
    expect([vb(id).ban.length, vb(hai).ban.length]).toEqual([2, 1]);
  });
});

describe("thẻ đang điền", () => {
  it("lãi không nói tháng hay năm: hỏi, bảng ghi rõ đơn vị, Đồng ý thì điền vào ô; hoàn tác giữ ô đã sửa tay", async () => {
    const id = await the();
    await guiCau("đổi lãi thành 1%, số tiền thành 80 triệu");
    expect(chu()).toContain("1% là một năm hay một tháng?");
    await bam("1%/tháng");
    expect(dong()).toEqual(["Số tiền vay50.000.000 đồng → 80.000.000 đồng", "Lãi suất12%/năm → 12%/nămBạn nói 1%/tháng."]);
    expect(o("so_tien").value).toBe("50.000.000");
    await bam("Đồng ý");
    expect([o("so_tien").value, o("lai_suat").value]).toEqual(["80.000.000", "1"]);
    fireEvent.change(o("so_tien"), { target: { value: "90.000.000" } });
    await guiCau("hoàn tác");
    expect(chu()).toContain("Bạn đã sửa tay sau đó nên mình giữ nguyên: số tiền vay.");
    if (within(bang()!).queryByRole("button", { name: "Đồng ý" })) await bam("Đồng ý");
    expect(o("so_tien").value).toBe("90.000.000");
    expect(docBan("u1", id)!.v.so_tien).toBe("90.000.000");
  });

  it("chỉ tự hiểu là năm khi tính theo tháng sẽ vượt trần, và nói rõ đơn vị; vượt trần thì không có nút Đồng ý", async () => {
    await the();
    await guiCau("đổi lãi thành 10%");
    expect(dong()).toEqual(["Lãi suất12%/năm → 10%/năm"]);
    await guiCau("đổi lãi thành 30%");
    expect(dong()).toEqual(["Lãi suất12%/năm → 30%/năm"]);
    expect(chu()).toContain("vượt mức trần 20%/năm");
    expect(chu()).toMatch(/Điều 468/);
    expect(within(bang()!).queryByRole("button", { name: "Đồng ý" })).toBeNull();
    await bam("Đóng");
    expect(o("lai_suat").value).toBe("12");
  });

  it("nhắn thêm khi bảng đang chờ thì gộp vào một bảng; bỏ chọn dòng nào thì dòng đó giữ nguyên", async () => {
    await the();
    await guiCau("đổi số tiền thành 80 triệu");
    await guiCau("lãi 9%/năm nhé");
    expect(dong()).toHaveLength(2);
    await act(async () => { fireEvent.click(within(bang()!).getAllByRole("checkbox")[0]); });
    expect(chu()).toContain("Giữ nguyên");
    await bam("Đồng ý");
    expect([o("so_tien").value, o("lai_suat").value]).toEqual(["50.000.000", "9"]);
    expect(tinCuoi()[1].content).toBe("Đã đổi lãi suất.");
  });

  it("thiếu giá trị: hỏi tại chỗ, không gợi ý số; trả lời bằng ô nhập hoặc bằng tin nhắn", async () => {
    await the();
    await guiCau("giảm lãi xuống chút");
    expect(chu()).toContain("Lãi suất đang là 12%/năm. Bạn muốn còn bao nhiêu?");
    expect(within(bang()!).getByRole<HTMLInputElement>("textbox").value).toBe("");
    await guiCau("11%/năm");
    expect(dong()).toEqual(["Lãi suất12%/năm → 11%/năm"]);
    await guiCau("thôi");
    expect(bang()).toBeNull();
    await guiCau("đổi số tiền");
    fireEvent.change(within(bang()!).getByRole("textbox"), { target: { value: "70.000.000" } });
    await bam("Xem thay đổi");
    expect(dong()).toEqual(["Số tiền vay50.000.000 đồng → 70.000.000 đồng"]);
    expect(luong()).toHaveLength(0);
  });

  it("tên và số giấy tờ trong câu sửa vào thẳng ô, không rời trình duyệt, chat chỉ có tên ô", async () => {
    const SO = "001099012345", id = await the();
    await guiCau(`đổi căn cước thành ${SO}`);
    expect(dangHoi()).toBeNull();
    expect(chu()).toContain("Số căn cước này là của bên nào?");
    await bam("Bên vay");
    await bam("Đồng ý");
    expect(docBan("u1", id)!.v.vay_can_cuoc).toBe(SO);
    await guiCau("sửa tên bên cho vay thành Lý Thu Hà");
    await bam("Đồng ý");
    expect(o("cho_vay_ho_ten").value).toBe("Lý Thu Hà");
    expect(tinCuoi()[0].content).toBe("Yêu cầu sửa: họ và tên (Bên cho vay).");
    await guiCau("lãi vay tối đa là bao nhiêu");
    await waitFor(() => expect(luong()).toHaveLength(1));
    expect(JSON.stringify(luong()[0].body!.history)).not.toContain("Yêu cầu sửa");
    const s = raNgoai();
    for (const x of [SO, "Lý Thu Hà"]) expect(s.includes(x), x).toBe(false);
  });

  it("vừa sửa vừa hỏi luật: gửi đúng câu đã cho xem, bảng vẫn chờ", async () => {
    await the();
    await guiCau("đổi lãi thành 15%/năm, lãi tối đa là bao nhiêu?");
    expect(chu()).toContain("“lãi tối đa là bao nhiêu”");
    expect(luong()).toHaveLength(0);
    await bam("Hỏi luật câu này");
    await waitFor(() => expect(luong()).toHaveLength(1));
    expect(luong()[0].body!.prompt).toBe("lãi tối đa là bao nhiêu");
    await bam("Đồng ý");
    expect(o("lai_suat").value).toBe("15");
  });

  it("chưa hiểu hoặc ngoài các ô: trả lời tại chỗ, câu gốc chỉ gửi khi bấm và vẫn qua bộ chặn", async () => {
    await the();
    await guiCau("thêm điều khoản phạt 5 triệu nếu trả chậm");
    expect(chu()).toContain("chưa thêm hay sửa được điều khoản");
    await guiCau("đổi lãi thành mười phần trăm");
    expect(chu()).toContain("chưa rõ bạn muốn đổi ô nào");
    expect(oChat().value).toBe("đổi lãi thành mười phần trăm");
    expect(luong()).toHaveLength(0);
    await bam("Gửi như câu hỏi");
    await waitFor(() => expect(luong()).toHaveLength(1));
  });

  it("sửa tay khi bảng đang mở: cột trước đổi theo, Đồng ý không đè ô khác", async () => {
    await the();
    await guiCau("đổi lãi thành 9%/năm");
    fireEvent.change(o("lai_suat"), { target: { value: "14" } });
    fireEvent.change(o("so_tien"), { target: { value: "55.000.000" } });
    await waitFor(() => expect(dong()).toEqual(["Lãi suất14%/năm → 9%/năm"]));
    await bam("Đồng ý");
    expect([o("lai_suat").value, o("so_tien").value]).toEqual(["9", "55.000.000"]);
  });
});

it("người ngoài danh sách: câu sửa đi thẳng như chat thường, không có bảng, không tải mẫu", async () => {
  may.soan = false;
  await dungCanh({});
  await moChat();
  await guiCau("đổi lãi thành 10%/năm");
  await waitFor(() => expect(luong()).toHaveLength(1));
  expect(luong()[0].body!.prompt).toBe("đổi lãi thành 10%/năm");
  expect(bang()).toBeNull();
  expect(may.goi.some((g) => g.url.startsWith("/api/drafting/types/"))).toBe(false);
});
it("mẫu thử khớp mẫu thật ở giá trị đang có", () => expect(MAU.vay.truong.every((t) => t.kieu !== "chon" || !V_MAU.vay[t.id] || t.lua_chon!.some((c) => c.ma === V_MAU.vay[t.id]))).toBe(true));
