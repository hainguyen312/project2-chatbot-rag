// @vitest-environment jsdom
/** Chặn thông tin nhận dạng: chạy trang chat và văn phòng 3D thật, soi mọi request (docs/specs/drafting-v1/07-sua-bang-loi.md mục 3–6). */
import { act, cleanup, fireEvent, render, renderHook, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { bam, dangHoi, dongMay, dungCanh, dungMay, guiCau, luong, may, moChat, oChat, raNgoai, TRA_LOI, yen } from "./may-chat";

vi.hoisted(() => { process.env.NEXT_PUBLIC_DRAFTING = "1"; });
const user = { uid: "u1" }, lay = async () => "tok";
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
vi.mock("@/hooks/useAuth", () => ({ useAuth: () => ({ user, loading: false, configured: true, getIdToken: lay, signOut: async () => {} }) }));
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: () => null }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));
vi.mock("@/components/chat/LiveWaveform", () => ({ LiveWaveform: () => null }));
const micBat = vi.fn();
let dangGhi = false;
vi.mock("@/hooks/useSTT", () => ({ useSTT: () => ({ startRecording: micBat, stopRecording: () => {}, cancelRecording: () => {}, clearBlob: () => {}, recording: dangGhi, audioBlob: null, duration: 0, supported: true }) }));

const SO = "001099012345", TEN = "Trần Quang Bình";
const HOI = `ông ${TEN} có căn cước ${SO} không trả thì kiện ở đâu`;
const sach = (...xs: string[]) => { const s = raNgoai(); for (const x of xs) expect(s.includes(x), `"${x}" đã rời trình duyệt`).toBe(false); };
const DIEN = (loai = "vay", ten = "hợp đồng vay tiền") => [{ type: "draft", the: "dien", loai, ten, loi: `Bạn muốn soạn ${ten}.`, vai_tro: null, goi_y: {} }, { type: "done" }];
const o = (id: string) => document.querySelector<HTMLInputElement>(`[data-truong="${id}"] input:not([type=radio])`);

beforeEach(() => { dungMay(); micBat.mockClear(); dangGhi = false; });
afterEach(dongMay);

describe("trang chat, đã có thẻ", () => {
  it("dừng trước khi tạo đoạn chat, lưu, đặt tên hay gửi; chữ còn trong ô nhập", async () => {
    await dungCanh({});
    await moChat();
    const n = may.goi.length;
    await guiCau(HOI);
    expect(dangHoi()?.textContent).toContain("Tin này có vẻ chứa họ tên và số căn cước. Mình chưa gửi đi.");
    expect(dangHoi()?.textContent).toContain("ông [họ tên 1] có căn cước [số căn cước 1] không trả");
    expect(may.goi.slice(n).filter((g) => g.method !== "GET")).toEqual([]);
    expect(oChat().value).toBe(HOI);
    expect(screen.queryByRole("button", { name: "Không phải, cứ gửi" })).toBeNull();      // có dãy số giấy tờ
    sach(TEN, SO);
  });

  it("gửi bản thay nhãn: request, bản lưu, tên đoạn chat và lượt sau đều chỉ có nhãn", async () => {
    await dungCanh({});
    await moChat();
    await guiCau(HOI);
    await bam("Gửi, thay bằng nhãn");
    await waitFor(() => expect(luong()).toHaveLength(1));
    expect(luong()[0].body!.prompt).toBe("ông [CA_NHAN_1] có căn cước [CCCD_1] không trả thì kiện ở đâu");
    await screen.findByText("Theo quy định thì được.");
    expect(screen.getAllByText(/ông \[họ tên 1\]/).length).toBeGreaterThan(1);          // tin nhắn và tên tạm của đoạn chat
    expect(screen.getByText("Mình đã giữ lại thông tin cá nhân trên trình duyệt của bạn.")).toBeTruthy();
    // Người khác, số khác: nhãn chạy tiếp; người cũ: nhãn cũ
    await guiCau(`còn bà Lý Thu Hà thì sao, ông ${TEN} là chồng bà ấy`);
    await bam("Gửi, thay bằng nhãn");
    await waitFor(() => expect(luong()).toHaveLength(2));
    expect(luong()[1].body!.prompt).toBe("còn bà [CA_NHAN_2] thì sao, ông [CA_NHAN_1] là chồng bà ấy");
    sach(TEN, SO, "Lý Thu Hà");
  });

  it("sửa lại tin: không gửi gì, sửa xong gửi thì được xét lại", async () => {
    await dungCanh({});
    await moChat();
    await guiCau(HOI);
    await bam("Sửa lại tin");
    expect(dangHoi()).toBeNull();
    expect(oChat().value).toBe(HOI);
    await guiCau(HOI.replace(`căn cước ${SO}`, "số máy 0912 345 678"));
    expect(dangHoi()?.textContent).toContain("số điện thoại");
    await guiCau("bên vay không trả thì kiện ở đâu?");
    await waitFor(() => expect(luong()).toHaveLength(1));
    expect(dangHoi()).toBeNull();
    sach(TEN, SO, "0912 345 678");
  });

  it("chỉ nghi là tên: bỏ chặn được, gửi nguyên văn và không hỏi lại chữ đó", async () => {
    await dungCanh({});
    await moChat();
    await guiCau("Phùng Khoang Mới có gần toà án nào không");
    await bam("Không phải, cứ gửi");
    await waitFor(() => expect(luong()).toHaveLength(1));
    expect(luong()[0].body!.prompt).toBe("Phùng Khoang Mới có gần toà án nào không");
    await screen.findByText("Theo quy định thì được.");
    await guiCau("từ Phùng Khoang Mới đi bao xa?");
    await waitFor(() => expect(luong()).toHaveLength(2));
  });

  it("điền vào thẻ: không gửi gì; rõ bên thì tự điền, không rõ thì chờ bấm, không đè ô đã có", async () => {
    await dungCanh({});
    await moChat();
    await screen.findByRole("button", { name: "Tạo văn bản" });
    await guiCau(`tên bên vay là ${TEN}, căn cước ${SO} đúng không nhỉ`);
    await bam("Điền vào thẻ");
    expect(luong()).toHaveLength(0);
    await waitFor(() => expect(o("vay_can_cuoc")!.value).toBe(SO));       // rõ là của bên vay, ô đang trống
    expect(o("vay_ho_ten")!.value).toBe("Phan Quốc Toản");                // đã có giá trị: không đè
    await bam(/Bên vay: họ/);
    expect(o("vay_ho_ten")!.value).toBe(TEN);
    expect(screen.queryByRole("region", { name: "Thông tin lấy từ tin nhắn" })).toBeNull();
    await guiCau("số 0912345678 gọi không ai nghe thì sao");
    await bam("Điền vào thẻ");
    expect([o("vay_dien_thoai"), o("cho_vay_dien_thoai")]).toEqual([null, null]);      // còn trống nên đang gập
    await bam(/^Bên cho vay: .*điện thoại/);
    expect(o("cho_vay_dien_thoai")!.value).toBe("0912345678");
    sach(TEN, SO, "0912345678");
  });

  it("gửi lại đúng số đã nằm trong khay: vẫn không có nút cứ gửi", async () => {
    await dungCanh({ the: null });
    may.suKien = DIEN();
    await moChat();
    await guiCau(`soạn hợp đồng vay tiền, bên kia có căn cước ${SO}`);
    await screen.findByRole("button", { name: "Tạo văn bản" });
    await guiCau(`${SO} là số gì`);
    expect(dangHoi()?.textContent).toContain("số căn cước");
    expect(screen.queryByRole("button", { name: "Không phải, cứ gửi" })).toBeNull();
  });

  it("giá trị đang nằm trong thẻ, gõ không dấu, cũng bị chặn", async () => {
    await dungCanh({});
    await moChat();
    await guiCau("phan quoc toan tron no thi lam sao");
    expect(dangHoi()?.textContent).toContain("họ tên");
    expect(luong()).toHaveLength(0);
  });
});

describe("lỗi, gửi lại, đổi đoạn chat", () => {
  it("lưu lỗi rồi gửi lại: cả hai lần đều chỉ có nhãn, nhãn không đổi", async () => {
    await dungCanh({});
    await moChat();
    may.hong = true;
    await guiCau(HOI);
    await bam("Gửi, thay bằng nhãn");
    expect(luong()).toHaveLength(0);
    expect(oChat().value).toBe(HOI);
    may.hong = false;
    await guiCau(oChat().value);
    expect(dangHoi()).toBeTruthy();
    await bam("Gửi, thay bằng nhãn");
    await waitFor(() => expect(luong()).toHaveLength(1));
    expect(luong()[0].body!.prompt).toContain("[CA_NHAN_1] có căn cước [CCCD_1]");
    sach(TEN, SO);
  });

  it("đang hỏi mà sang đoạn chat khác: hộp đóng, chữ còn; gửi ở đó, dù không có thẻ, vẫn bị chặn", async () => {
    await dungCanh({});
    may.chats.set("c2", { _id: "c2", title: "Đoạn khác", title_source: "user", pinned: false, messages: [{ role: "user", content: "xin chào" }], updated_at: "2026-12-24T08:00:00Z" });
    await moChat();
    await guiCau(HOI);
    const { chatActions } = await import("@/store/chat-store");
    await act(async () => chatActions.setActiveChat("c2"));
    expect(dangHoi()).toBeNull();
    expect(oChat().value).toBe(HOI);
    await guiCau(oChat().value);
    expect(dangHoi()).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Điền vào thẻ" })).toBeNull();
    expect(luong()).toHaveLength(0);
    sach(TEN, SO);
  });

  it("chưa biết quyền thì chờ; đổi đoạn chat trong lúc chờ thì không gửi", async () => {
    await dungCanh({});
    may.chats.set("c2", { _id: "c2", title: "Đoạn khác", title_source: "user", pinned: false, messages: [], updated_at: "2026-12-24T08:00:00Z" });
    let tha = () => {};
    may.cho = new Promise((r) => { tha = r; });
    await moChat();
    fireEvent.change(oChat(), { target: { value: HOI } });
    await act(async () => { fireEvent.submit(oChat().closest("form")!); });
    expect(may.goi.some((g) => g.toan.includes(SO))).toBe(false);
    const { chatActions } = await import("@/store/chat-store");
    await act(async () => chatActions.setActiveChat("c2"));
    await act(async () => { tha(); await new Promise((r) => setTimeout(r, 5)); });
    await yen();
    expect(luong()).toHaveLength(0);
    expect(oChat().value).toBe(HOI);
    sach(TEN, SO);
  });

  it("tin cũ trong lịch sử được thay nhãn khi gửi kèm", async () => {
    await dungCanh({}, "u1", [{ role: "user", content: `tôi là Vương Tuấn Kiệt, số 0987 654 321` }, { role: "assistant", content: "Chào bạn." }]);
    await moChat();
    await guiCau("cho vay miệng có đòi được không?");
    await waitFor(() => expect(luong()).toHaveLength(1));
    expect((luong()[0].body!.history as { content: string }[])[0].content).toBe("tôi là [CA_NHAN_1], số [SDT_1]");
  });

  it("[Tôi đang hỏi về pháp luật] gửi lại câu cũ: cũng thay nhãn", async () => {
    await dungCanh({}, "u1", [{ role: "user", content: HOI }, { role: "assistant", content: "Bạn có đang an toàn không?", an_toan: { nut: true } }]);
    await moChat();
    const nut = screen.queryByRole("button", { name: /hỏi về pháp luật/i });
    expect(nut).toBeTruthy();
    await act(async () => { fireEvent.click(nut!); });
    await waitFor(() => expect(luong()).toHaveLength(1));
    expect(luong()[0].body!.hoi_luat).toBe(true);
    for (const x of [TEN, SO]) expect(luong()[0].toan).not.toContain(x);
  });
});

describe("câu nhờ soạn đầu tiên", () => {
  it("không dừng: thay nhãn, báo một dòng, thẻ mở ra có giá trị; chỉ điền ô chắc chắn", async () => {
    await dungCanh({ the: null });
    await moChat();
    may.suKien = DIEN();
    await guiCau(`soạn hợp đồng vay tiền, bên vay là ${TEN}, căn cước ${SO}, chuyển vào stk 0451000223344`);
    expect(dangHoi()).toBeNull();
    await waitFor(() => expect(luong()).toHaveLength(1));
    expect(luong()[0].body!.prompt).toBe("soạn hợp đồng vay tiền, bên vay là [CA_NHAN_1], căn cước [CCCD_1], chuyển vào stk [STK_1]");
    expect(await screen.findByText("Mình đã giữ lại thông tin cá nhân trên trình duyệt của bạn.")).toBeTruthy();
    await waitFor(() => expect(o("vay_ho_ten")?.value).toBe(TEN));
    expect(o("vay_can_cuoc")!.value).toBe(SO);
    expect(o("cho_vay_ho_ten")!.value).toBe("");
    expect(screen.getByRole("region", { name: "Thông tin lấy từ tin nhắn" }).textContent).toContain("0451000223344");
    expect(screen.getByText(/hiện ra khi bạn chọn/)).toBeTruthy();
    sach(TEN, SO, "0451000223344");
  });

  it("\"của tôi\" chỉ điền sau khi chọn vai trò; hai người không rõ bên thì không đoán", async () => {
    await dungCanh({ the: null });
    await moChat();
    may.suKien = DIEN();
    await guiCau(`tôi tên là ${TEN}, soạn giúp hợp đồng cho Lý Thu Hà vay tiền`);
    await screen.findByRole("region", { name: "Thông tin lấy từ tin nhắn" });
    expect([o("vay_ho_ten")!.value, o("cho_vay_ho_ten")!.value]).toEqual(["", ""]);
    await act(async () => { fireEvent.click(screen.getByRole("radio", { name: "Bên cho vay" })); });
    await waitFor(() => expect(o("cho_vay_ho_ten")!.value).toBe(TEN));
    expect(o("vay_ho_ten")!.value).toBe("");
    sach(TEN, "Lý Thu Hà");
  });

  it("thẻ làm rõ đang mở: câu trả lời cũng tự thay nhãn", async () => {
    await dungCanh({ the: null });
    await moChat();
    may.suKien = [{ type: "draft", the: "lam_ro", loai: null, ten: null, loi: "Bạn cần loại nào?", lua_chon: [{ nhan: "Soạn hợp đồng vay tiền", loai: "vay" }], luot: 1 }, { type: "done" }];
    await guiCau("viết giấy tờ vay tiền");
    await screen.findByRole("button", { name: "Soạn hợp đồng vay tiền" });
    await guiCau(`cho ông ${TEN} vay`);
    await waitFor(() => expect(luong()).toHaveLength(2));
    expect(luong()[1].body!.prompt).toBe("cho ông [CA_NHAN_1] vay");
    sach(TEN);
  });

  it("đoạn chat xoá thì khay cũng mất", async () => {
    await dungCanh({ the: null });
    await moChat();
    await guiCau(`soạn hợp đồng cho ông ${TEN} vay tiền`);
    expect(Object.keys(sessionStorage).some((k) => k === "draft:u1:giu:c1")).toBe(true);
    const { xoaKhay } = await import("@/lib/chan-gui");
    act(() => xoaKhay("u1", "c1"));
    expect(Object.keys(sessionStorage).some((k) => k.startsWith("draft:u1:giu:"))).toBe(false);
  });
});

describe("người ngoài danh sách soạn", () => {
  it("gửi nguyên văn, body đúng như bản không có tính năng này", async () => {
    may.soan = false;
    await dungCanh({ the: null }, "u1", [{ role: "user", content: "tôi là Vương Tuấn Kiệt" }, { role: "assistant", content: "Chào bạn." }]);
    await moChat();
    await guiCau(`soạn hợp đồng cho ông ${TEN} vay, căn cước ${SO}`);
    await waitFor(() => expect(luong()).toHaveLength(1));
    expect(dangHoi()).toBeNull();
    const cau = `soạn hợp đồng cho ông ${TEN} vay, căn cước ${SO}`;
    expect(luong()[0].body).toEqual({
      prompt: cau, history: [{ role: "user", content: "tôi là Vương Tuấn Kiệt" }, { role: "assistant", content: "Chào bạn." }, { role: "user", content: cau }],
      query_mode: "normal", user_id: "u1", chat_id: "c1",
    });
    expect(Object.keys(sessionStorage).filter((k) => k.startsWith("draft:"))).toEqual([]);
  });
  it("bấm mic là ghi luôn, không có dòng nào thêm", async () => {
    may.soan = false; dangGhi = false;
    await dungCanh({ the: null });
    await moChat();
    fireEvent.click(screen.getByRole("button", { name: "Hỏi bằng giọng nói" }));
    expect(micBat).toHaveBeenCalledTimes(1);
    cleanup(); dangGhi = true;
    const { default: ChatPage } = await import("@/app/chat/page");
    render(<ChatPage />);
    await screen.findByRole("button", { name: "Dừng ghi âm" });
    expect(screen.queryByText(/Âm thanh được gửi/)).toBeNull();
  });
});

describe("ghi âm", () => {
  it("nhắc một lần cho mỗi thẻ; đang ghi thì có dòng nhỏ", async () => {
    await dungCanh({});
    await moChat();
    const mic = () => fireEvent.click(screen.getByRole("button", { name: "Hỏi bằng giọng nói" }));
    mic();
    expect(micBat).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Ghi âm" }));
    expect(micBat).toHaveBeenCalledTimes(1);
    mic();
    expect(micBat).toHaveBeenCalledTimes(2);
    cleanup(); dangGhi = true;
    const { default: ChatPage } = await import("@/app/chat/page");
    render(<ChatPage />);
    expect(await screen.findByText(/Âm thanh được gửi lên máy chủ/)).toBeTruthy();
  });
});

describe("văn phòng 3D", () => {
  async function moVanPhong() {
    const { useOfficeChat } = await import("@/components/office/useOfficeChat");
    const { result } = renderHook(() => useOfficeChat(false));
    await waitFor(() => expect(may.goi.some((g) => g.url === "/api/drafting/storage")).toBe(true));
    await waitFor(() => expect(result.current.activeChat?._id).toBe("c1"));
    return result;
  }
  it("gọi đúng hàm chặn của trang chat, không chép lại", async () => {
    const { readFileSync } = await import("node:fs");
    const ma = readFileSync("src/components/office/useOfficeChat.ts", "utf-8");
    expect(ma).toMatch(/import \{[^}]*chanGui[^}]*lichSuGui[^}]*\} from "@\/lib\/chan-gui"/);
    expect(ma).not.toMatch(/timRieng|thayNhan/);
  });
  it("dừng và hỏi; gửi bản thay nhãn", async () => {
    await dungCanh({});
    const h = await moVanPhong();
    let kq: unknown;
    await act(async () => { kq = await h.current.send(HOI, "normal"); });
    expect(kq).toBe("dung");
    expect(h.current.chan?.kq.kieu).toBe("hoi");
    expect(luong()).toHaveLength(0);
    sach(TEN, SO);
    await act(async () => { await h.current.guiSauKhiHoi(false); });
    expect(luong()[0].body!.prompt).toBe("ông [CA_NHAN_1] có căn cước [CCCD_1] không trả thì kiện ở đâu");
    sach(TEN, SO);
  });
  it("câu nhờ soạn đầu tiên tự thay nhãn; người ngoài danh sách gửi nguyên văn", async () => {
    await dungCanh({ the: null });
    const h = await moVanPhong();
    may.suKien = TRA_LOI;
    await act(async () => { await h.current.send(`soạn hợp đồng cho ông ${TEN} vay tiền`, "normal"); });
    expect(luong()[0].body!.prompt).toBe("soạn hợp đồng cho ông [CA_NHAN_1] vay tiền");
    sach(TEN);
    await dongMay(); dungMay(); may.soan = false;
    await dungCanh({ the: null });
    const h2 = await moVanPhong();
    await act(async () => { await h2.current.send(`soạn hợp đồng cho ông ${TEN} vay tiền`, "normal"); });
    expect(luong()[0].body).toEqual({ prompt: `soạn hợp đồng cho ông ${TEN} vay tiền`, history: [{ role: "user", content: `soạn hợp đồng cho ông ${TEN} vay tiền` }], query_mode: "normal", user_id: "u1", chat_id: "c1" });
  });
});
