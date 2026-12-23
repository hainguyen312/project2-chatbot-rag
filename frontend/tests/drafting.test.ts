import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { draftMark, draftRequest, draftText, draftTitle, historyForLLM, markDraft, readDraft, type DraftEvent } from "@/lib/drafting";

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
