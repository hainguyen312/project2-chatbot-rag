import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import {
  CHUA_SUA_BANG_LOI, DA_DONG, cardRequest, closeFill, draftMark, draftRequest, draftText, draftTitle, historyForLLM, keepCards, markCreated, markDraft, openCard, patchCard, pickOption, planDraft,
  readDraft, reopenCard, type DraftEvent, type DraftMessage,
} from "@/lib/drafting";

const E: DraftEvent = { type: "draft", the: "dien", loi: "Bạn muốn soạn hợp đồng vay tiền.", loai: "vay", ten: "hợp đồng vay tiền", goi_y: { so_tien: "50000000" } };
const HOI: DraftEvent = { ...E, the: "lam_ro", loi: "Tiền đã đưa chưa?", loai: null, ten: null,
  lua_chon: [{ nhan: "Chưa, sắp đưa tiền", loai: "vay" }, { nhan: "Rồi, đã đưa tiền", loai: "xac_nhan_no" }] };
const CAU = "soạn hợp đồng cho Nguyễn Văn Bình vay 50 triệu";
const src = (p: string) => readFileSync(new URL(`../src/${p}`, import.meta.url), "utf8");

describe("soạn thảo trong chat", () => {
  it("tắt cờ thì request như cũ", () => {
    expect(draftRequest(false)).toEqual({});
    expect(draftRequest()).toEqual({});
    expect(draftRequest(true)).toEqual({ ho_tro_the: true });
  });

  it("chỉ nhận sự kiện draft đúng dạng", () => {
    expect(readDraft({ type: "token" })).toBeNull();
    expect(readDraft({ type: "draft" })).toBeNull();
    expect(readDraft(E)).toBe(E);
  });

  it("câu hỏi làm rõ liệt kê đủ lựa chọn; tin nhắn trả lời không có giá trị điền sẵn", () => {
    expect(draftText(HOI)).toBe("Tiền đã đưa chưa?\n\n- Chưa, sắp đưa tiền\n- Rồi, đã đưa tiền");
    expect(draftText(E)).not.toMatch(/\d/);
  });

  it("tên đoạn chat đặt bằng code, chỉ ở lượt đầu và không đè tên người dùng đặt", () => {
    expect(draftTitle(E, { title_source: "auto" }, true)).toEqual({ title: "Soạn hợp đồng vay tiền", title_source: "llm" });
    expect(draftTitle(HOI, {}, true)?.title).toBe("Soạn văn bản");
    expect(draftTitle(E, { title_source: "user" }, true)).toBeNull();
    expect(draftTitle(E, { title_source: "auto" }, false)).toBeNull();
    expect(draftTitle(E, null, true)).toBeNull();
  });

  it("history gửi LLM chỉ còn tên loại, bản lưu giữ câu gốc", () => {
    const goc = [{ role: "user", content: "chào" }, { role: "assistant", content: "Chào bạn" }, { role: "user", content: CAU }];
    const luu = markDraft(goc, draftMark(E));
    expect(luu[2]).toEqual({ role: "user", content: CAU, soan: { loai: "vay", ten: "hợp đồng vay tiền" } });
    expect(luu[0]).toBe(goc[0]);
    const gui = historyForLLM(luu);
    expect(gui.map((m) => m.content)).toEqual(["chào", "Chào bạn", "Tôi muốn soạn hợp đồng vay tiền."]);
    expect(historyForLLM(markDraft(goc, draftMark(HOI)))[2].content).toBe("Tôi muốn soạn một văn bản.");
    expect(historyForLLM(goc)).toBe(goc);
  });

  it("hai nơi gửi history đều lọc; lượt soạn thảo không gọi LLM đặt tên; văn phòng 3D chưa nhận thẻ", () => {
    const chat = src("app/chat/page.tsx"), office = src("components/office/useOfficeChat.ts");
    expect(chat).toMatch(/history: historyForLLM\(/);
    expect(office).toMatch(/history: historyForLLM\(history\)/);
    expect(office).not.toContain("ho_tro_the");
    expect(chat).toMatch(/if \(draft\) \{[\s\S]{0,400}\} else if \(firstTurn\) \{\s*void chatActions\.nameChatWithLLM/);
  });
});

describe("thẻ trong tin nhắn", () => {
  type M = DraftMessage;
  const co = () => true, chua = () => false;
  const mot = planDraft<M>([], E, "a", chua);

  it("mở thẻ: gợi ý tách khỏi tin nhắn", () => {
    expect(JSON.stringify(mot.messages)).not.toContain("50000000");
    expect(mot.moi).toEqual({ id: "a", goi_y: { so_tien: "50000000" }, vai_tro: null });
    expect(openCard(mot.messages)?.id).toBe("a");
  });

  it("mỗi chat một thẻ đang điền: chưa nhập gì thì thay luôn, đã nhập thì hỏi và thẻ cũ giữ nguyên", () => {
    const thay = planDraft(mot.messages, E, "b", chua);
    expect([openCard(thay.messages)?.id, thay.xoa, thay.messages[0].draft?.trang_thai]).toEqual(["b", ["a"], "huy"]);
    const hoi = planDraft(mot.messages, E, "b", co);
    expect([openCard(hoi.messages)?.id, hoi.xoa, hoi.messages[1].draft?.cho]).toEqual(["a", [], "bo_ban_cu"]);
    const nua = planDraft(hoi.messages, E, "c", co);                       // yêu cầu thứ ba khi câu hỏi còn treo
    expect(nua.messages.map((m) => [m.draft?.id, m.draft?.trang_thai, m.draft?.cho])).toEqual([["a", "dang_dien", undefined], ["b", "huy", undefined], ["c", "dang_dien", "bo_ban_cu"]]);
    expect(nua.xoa).toEqual(["b"]);
  });

  it("the_dang_mo chỉ có mã, loại, lượt, ứng viên; có thẻ điền thì báo co_van_ban; tắt cờ thì không gửi", () => {
    expect(cardRequest(mot.messages, false)).toEqual({});
    expect(cardRequest([], true)).toEqual({});
    expect(cardRequest(mot.messages, true)).toEqual({ the_dang_mo: { id: "a", the: "dien", loai: "vay", luot: 1, ung_vien: [] }, co_van_ban: true });
    const hoi = planDraft<M>([], { ...HOI, luot: 1 }, "q", chua).messages;
    expect(cardRequest(hoi, true)).toEqual({ the_dang_mo: { id: "q", the: "lam_ro", loai: null, luot: 1, ung_vien: ["vay", "xac_nhan_no"] } });
    expect(cardRequest([...hoi, { role: "assistant", content: "câu trả lời thường" }], true)).toEqual({});
  });

  it("đóng bằng lời: chưa nhập thì đóng luôn, đã nhập thì hỏi", () => {
    const huy = { ...E, the: "huy" } as DraftEvent;
    expect(planDraft(mot.messages, huy, "x", chua)).toMatchObject({ xoa: ["a"], messages: [{ draft: { trang_thai: "huy" } }, { content: DA_DONG }] });
    const hoi = planDraft(mot.messages, huy, "x", co);
    expect([openCard(hoi.messages)?.id, hoi.messages[1].draft?.the, hoi.xoa]).toEqual(["a", "huy", undefined]);
  });

  it("sửa ô bằng lời chưa làm được: nói thật, không ghi giá trị vào đâu", () => {
    const p = planDraft(mot.messages, { ...E, the: "cap_nhat", goi_y: { lai_suat: "17.31" } }, "x", co);
    expect(p.messages[1].content).toBe(CHUA_SUA_BANG_LOI);
    expect([p.moi, JSON.stringify(p).includes("17.31")]).toEqual([undefined, false]);
  });

  it("bấm lựa chọn: mở thẻ, báo loại chưa có, hỏi luật; bấm lần hai không có tác dụng", () => {
    const hoi = planDraft<M>([], { ...HOI, lua_chon: [{ nhan: "Chưa", loai: "vay", ten: "hợp đồng vay tiền" }, { nhan: "Rồi", loai: "xac_nhan_no", loi: "Mình chưa soạn được loại này." },
      { nhan: "Tìm hiểu quy định", loai: null, viec: "hoi" }] }, "q", chua).messages;
    const a = pickOption(hoi, "q", 0, "n", chua);
    expect([openCard(a.messages)?.id, a.messages[1].content]).toEqual(["n", "Bạn muốn soạn hợp đồng vay tiền."]);
    expect(pickOption(a.messages, "q", 1, "n2", chua).messages).toBe(a.messages);
    expect(pickOption(hoi, "q", 1, "n", chua).messages[1]).toEqual({ role: "assistant", content: "Mình chưa soạn được loại này." });
    expect(pickOption(hoi, "q", 2, "n", chua).hoi).toMatch(/^Khi lập giấy tờ/);
  });

  it("tạo xong: khoá thẻ, một thẻ file cho mỗi văn bản, tin nhắn không có giá trị", () => {
    const T1 = "2026-12-29T01:00:00.000Z", T2 = "2026-12-29T02:00:00.000Z", a = markCreated(mot.messages, "a", T1);
    expect(a.dau).toBe(true);
    expect(a.messages.at(-1)).toEqual({ role: "assistant", content: "Đã tạo hợp đồng vay tiền.", kind: "draft_file", draft_file: { id: "a", loai: "vay", ten: "hợp đồng vay tiền", tao_luc: T1 } });
    expect(openCard(a.messages)).toBeNull();
    const sua = reopenCard(a.messages, "a", chua).messages, b = markCreated(sua, "a", T2);
    expect(b.messages.find((m) => m.draft_file)!.draft_file).toMatchObject({ tao_luc: T1, sua_luc: T2 });
    expect([openCard(sua)?.sua, b.dau, b.messages.length]).toEqual([1, false, a.messages.length]);
  });

  it("sửa văn bản khi đang điền thẻ khác thì hỏi; giữ lại hoặc đóng thì văn bản về lại trạng thái đã tạo", () => {
    const a = markCreated(mot.messages, "a").messages, hai = planDraft(a, E, "b", chua).messages;
    const hoi = reopenCard(hai, "a", co).messages;
    expect([openCard(hoi)?.id, hoi[0].draft?.cho]).toEqual(["b", "bo_ban_cu"]);
    expect(closeFill(hoi, "a")[0].draft?.trang_thai).toBe("da_tao");
    const thay = reopenCard(hai, "a", chua);
    expect([openCard(thay.messages)?.id, thay.xoa]).toEqual(["a", ["b"]]);
    expect(reopenCard(thay.messages, "a", co).messages).toBe(thay.messages);
    // đang sửa mà mở thẻ mới, hoặc nói đóng: không thành "đã huỷ"
    expect(planDraft(thay.messages, E, "c", chua).messages[0].draft?.trang_thai).toBe("da_tao");
    expect(planDraft(thay.messages, { ...E, the: "huy" } as DraftEvent, "c", chua).messages[0].draft?.trang_thai).toBe("da_tao");
  });

  it("tạo văn bản trong lúc chờ trả lời: thẻ file không bị bản chụp cũ xoá mất", () => {
    const hoi = [...mot.messages, { role: "user" as const, content: "hỏi" }], sau = markCreated(hoi, "a").messages;
    const luu = keepCards([...hoi, { role: "assistant" as const, content: "trả lời" }] as M[], sau);
    expect(luu.map((m) => m.kind ?? m.content)).toEqual(["draft", "hỏi", "draft_file", "trả lời"]);
    expect(keepCards(luu, luu)).toEqual(luu);
  });

  it("đóng thẻ trong lúc chờ trả lời thì lượt đó lưu xong thẻ vẫn đóng", () => {
    const sau = patchCard(mot.messages, "a", { trang_thai: "huy" });
    expect(keepCards(mot.messages, sau)[0].draft?.trang_thai).toBe("huy");
    expect(keepCards(mot.messages, undefined)).toBe(mot.messages);
  });
});
