// @vitest-environment jsdom
/** Dòng nêu nguồn thay cho "Độ tin cậy X%": chỉ đếm nguồn câu trả lời thật sự dẫn. */
import { cleanup, render, screen } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { MessageRow } from "@/components/chat/MessageRow";
import { PassagePanel } from "@/components/chat/PassagePanel";
import { soNguonWeb } from "@/lib/nguon-dan";
import type { Message, Passage } from "@/store/chat-store";
import { dongMay, dungMay, may, moChat } from "./may-chat";

const user = { uid: "u1" }, lay = async () => "tok";
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
vi.mock("@/hooks/useAuth", () => ({ useAuth: () => ({ user, loading: false, configured: true, getIdToken: lay, signOut: async () => {} }) }));
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: () => null }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));

const pd = (dieu: number, vb: string): Passage => ({ mapc: `${dieu}-${vb}`, ten: `Điều 1.1.LQ.${dieu}. Tên điều ${dieu}`, noidung: "nội dung", source: "phapdien", vbqppl: `(Điều ${dieu} ${vb}, có hiệu lực thi hành kể từ ngày 01/01/2017)` });
const web = (url: string): Passage => ({ mapc: "", ten: "Trang web", noidung: "nội dung", source: "web", url });
const cb = (dieu: number, so: string): Passage => ({ mapc: `VB:${so}:D${dieu}`, ten: `Điều ${dieu}. Tên điều ${dieu}`, noidung: "nội dung", source: "phapdien", tendemuc: "Luật Cư trú",
  vbqppl: `(Điều ${dieu} Luật số ${so} theo văn bản hợp nhất số 06/VBHN-VPQH, có hiệu lực thi hành kể từ ngày 01/07/2021)` });
const BLDS = "Bộ luật số 91/2015/QH13", ND = "Nghị định số 100/2019/NĐ-CP";
const TVPL = "https://thuvienphapluat.vn/van-ban/Luat-134-2025.aspx", BCP = "https://baochinhphu.vn/bai-1.htm";

const hien = (content: string, passages?: Passage[], them: Partial<Message> = {}) => {
  render(createElement(MessageRow, { m: { role: "assistant", content, passages, ...them }, idx: 0, isSelected: false, onSelect: () => {}, onSpeak: () => {},
    isSpeaking: false, isLoadingTTS: false, chatId: "c", onSaveTtsUrl: () => {}, isAnyTTSActive: false } as Parameters<typeof MessageRow>[0]));
  return document.body.textContent!;
};
const dong = () => /Dựa trên \d.*?(?:nguồn web|Pháp Điển(?! và))|Đã tra \d+ tài liệu/.exec(document.body.textContent!)?.[0] ?? null;
afterEach(async () => { cleanup(); });

describe("dòng nêu nguồn dưới câu trả lời", () => {
  it.each([
    ["chỉ đếm điều luật được dẫn, không đếm điều chỉ tra", "Theo Điều 468 Bộ luật số 91/2015/QH13 và Điều 5 Nghị định 100/2019/NĐ-CP.", [pd(468, BLDS), pd(5, ND), pd(328, BLDS)], "Dựa trên 2 điều luật Pháp Điển"],
    ["cùng một điều tra ra hai lần thì tính một", "Theo Điều 468 Bộ luật số 91/2015/QH13.", [pd(468, BLDS), pd(468, BLDS)], "Dựa trên 1 điều luật Pháp Điển"],
    ["có cả web", `Theo Điều 5 Nghị định 100/2019/NĐ-CP. Xem ${TVPL}`, [pd(5, ND), web(TVPL), web(BCP)], "Dựa trên 1 điều luật Pháp Điển và 1 nguồn web"],
    ["chỉ có web", `Xem ${TVPL} và ${BCP}.`, [pd(5, ND), web(TVPL), web(BCP)], "Dựa trên 2 nguồn web"],
    ["không dẫn nguồn nào", "Bạn nên hỏi lại cơ quan có thẩm quyền.", [pd(5, ND), web(TVPL)], "Đã tra 2 tài liệu"],
    ["dẫn bằng tên văn bản, không khớp chắc được thì không nêu số", "Theo Điều 468 Bộ luật Dân sự 2015 và Điều 5 Nghị định 100/2019/NĐ-CP.", [pd(468, BLDS), pd(5, ND)], "Đã tra 2 tài liệu"],
    ["dẫn bằng tên một luật chỉ có trên web thì vẫn đếm web", `Điều 1 Luật Trí tuệ nhân tạo 2025, xem ${TVPL}`, [pd(5, ND), web(TVPL)], "Dựa trên 1 nguồn web"],
  ])("%s", (_ten, cau, ps, ra) => {
    hien(cau, ps);
    expect(dong()).toBe(ra);
  });

  it.each([
    ["chỉ có luật nạp từ Công báo", "Theo Điều 27 Luật Cư trú số 68/2020/QH14.", [cb(27, "68/2020/QH14"), pd(5, ND)], "Dựa trên 1 điều luật Công báo"],
    ["Pháp Điển và Công báo", "Điều 27 Luật 68/2020/QH14, Điều 28 Luật 68/2020/QH14 và Điều 5 Nghị định 100/2019/NĐ-CP.", [cb(27, "68/2020/QH14"), cb(28, "68/2020/QH14"), pd(5, ND)],
      "Dựa trên 1 điều luật Pháp Điển và 2 điều luật Công báo"],
    ["đủ ba nguồn", `Điều 27 Luật 68/2020/QH14, Điều 5 Nghị định 100/2019/NĐ-CP, ${TVPL}`, [cb(27, "68/2020/QH14"), pd(5, ND), web(TVPL)],
      "Dựa trên 1 điều luật Pháp Điển, 1 điều luật Công báo và 1 nguồn web"],
  ])("điều mã VB: ghi là Công báo: %s", (_ten, cau, ps, ra) => {
    expect(hien(cau, ps)).toContain(ra);
    if (!ra.includes("Pháp Điển")) expect(document.body.textContent).not.toMatch(/Dựa trên[^.]*Pháp Điển/);
  });

  it("không có nguồn thì không hiện dòng này", () => {
    hien("Chào bạn!", []); expect(dong()).toBeNull(); cleanup();
    hien("Chào bạn!", undefined, { confidence_score: 0 }); expect(dong()).toBeNull();
  });

  it("không còn phần trăm tin cậy, câu cảnh báo giữ nguyên", () => {
    const chu = hien("Chưa có luật.", [pd(5, ND)], { confidence_score: 0.61, hallucination_warning: true });
    expect(chu).not.toMatch(/tin cậy|61|%/i);
    expect(screen.getByText("Câu trả lời này có thể chưa đủ cơ sở pháp lý. Hãy đối chiếu văn bản chính thức.")).toBeTruthy();
  });

  it("đếm nguồn web theo địa chỉ, tên miền hoặc tên trang; trang không được nhắc thì không tính", () => {
    const ps = [web(TVPL), web("https://thuvienphapluat.vn/khac.html"), web(BCP), web("https://cov.gov.vn/a.html")];
    expect(soNguonWeb("Nguồn: Thư viện Pháp luật, Báo Chính phủ.", ps)).toBe(2);
    expect(soNguonWeb(`[toàn văn](${TVPL}), Thư viện Pháp luật`, ps)).toBe(1);
    expect(soNguonWeb("xem cov.gov.vn", ps)).toBe(1);
    expect(soNguonWeb("xem media.cov.gov.vn hoặc cov.gov.vnx", ps)).toBe(0);
    expect(soNguonWeb("không dẫn gì", [{ ...web(""), ten: "Tổng hợp từ web" }])).toBe(0);
  });
});

describe("bảng tài liệu bên cạnh", () => {
  it("không hiện phần trăm ở từng tài liệu; giữ thứ tự và nhãn nguồn", () => {
    render(createElement(PassagePanel, { passages: [{ ...pd(5, ND), score: 0.61 }, { ...web(TVPL), score: 0.9 }, { ...pd(468, BLDS), score: 0.97 }], onClose: () => {} }));
    expect(document.body.textContent).not.toMatch(/\d\s*%/);
    expect(document.querySelector("[role=meter], [role=progressbar], meter, progress")).toBeNull();
    const dau = screen.getAllByRole("button").map((b) => b.textContent ?? "").filter((t) => t.startsWith("Tài liệu "));
    expect(dau).toEqual(["Tài liệu 1Pháp điển", "Tài liệu 2Web", "Tài liệu 3Pháp điển"]);
    const chu = document.body.textContent!;
    expect(chu.indexOf("Tên điều 5")).toBeLessThan(chu.indexOf("Tên điều 468"));       // không xếp lại theo điểm
  });
  it("điều mã VB: mang nhãn Công báo, câu đầu bảng nêu đúng nguồn", () => {
    const dau = () => screen.getAllByRole("button").map((b) => b.textContent ?? "").filter((t) => t.startsWith("Tài liệu "));
    const mo = (passages: Passage[], mobileEmbedded = false) => { cleanup(); render(createElement(PassagePanel, { passages, onClose: () => {}, mobileEmbedded })); return document.body.textContent!; };
    expect(mo([cb(27, "68/2020/QH14"), pd(5, ND), web(TVPL)])).toContain("Dựa trên Bộ Pháp điển và Công báo.");
    expect(dau()).toEqual(["Tài liệu 1Công báo", "Tài liệu 2Pháp điển", "Tài liệu 3Web"]);
    expect(mo([cb(27, "68/2020/QH14")])).not.toMatch(/Pháp điển/i);
    expect(mo([cb(27, "68/2020/QH14")], true)).toContain("Dựa trên Công báo");
    expect(mo([pd(5, ND)])).toContain("Dựa trên Bộ Pháp điển do Bộ Tư pháp Việt Nam biên soạn.");
  });
  it("điều cần lưu ý về hiệu lực thì hiện một câu ngắn, điều bình thường thì không", () => {
    const nhan = "Không có trong bản Pháp Điển 4/12/2026, chưa xác minh hiệu lực";
    render(createElement(PassagePanel, { passages: [{ ...pd(4, "Luật số 57/2020/QH14"), hieu_luc: nhan }, pd(468, BLDS)], onClose: () => {} }));
    expect(screen.getAllByText(nhan)).toHaveLength(1);
    expect(document.body.textContent).not.toMatch(/hết hiệu lực/i);
  });
});

describe("đoạn chat cũ", () => {
  it("mở lại đoạn đã lưu kèm điểm cũ thì hiện dòng nguồn, không hiện phần trăm", async () => {
    dungMay(); may.soan = false;
    may.chats.set("cu", { _id: "cu", title: "Đoạn cũ", title_source: "auto", pinned: false, updated_at: "2026-12-01T09:00:00Z", messages: [
      { role: "user", content: "vượt đèn đỏ phạt bao nhiêu" },
      { role: "assistant", content: "Theo Điều 5 Nghị định 100/2019/NĐ-CP.", passages: [pd(5, ND), pd(468, BLDS)], confidence_score: 0.61 }] });
    await moChat();
    expect(await screen.findByText("Dựa trên 1 điều luật Pháp Điển")).toBeTruthy();
    expect(document.body.textContent).not.toMatch(/Độ tin cậy|61\s*%/);
    await dongMay();
  });
});
