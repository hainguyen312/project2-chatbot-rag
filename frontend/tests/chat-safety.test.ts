import { readFileSync } from "node:fs";
import { beforeAll, describe, expect, it, vi } from "vitest";
import { MOCK_LABEL, NEUTRAL_TITLE, insertAfter, keepSafety, lawQuestion, neutralTitle, readSafety } from "@/lib/chat-safety";
import { director, type StreamEvent } from "@/components/office/director";
import { STAFF } from "@/components/office/officeData";

const settle = () => new Promise((r) => setTimeout(r, 0));
const bubbles = () => STAFF.map((s) => director.getSnapshot().chars[s.id].bubble).filter(Boolean);
const busy = () => STAFF.filter((s) => director.getSnapshot().chars[s.id].busy).map((s) => s.id);
const SEQ: StreamEvent[] = [
  { type: "status", stage: "reception_done", action: "proceed" },
  { type: "status", stage: "secretary" },
  { type: "status", stage: "tool", tool: "vector_search", call_id: "t1", args: { query: "ly hôn" } },
  { type: "status", stage: "compose" },
];

describe("lượt có đoạn an toàn", () => {
  it("đọc trường an_toan, không có trường thì là lượt thường", () => {
    expect(readSafety({})).toBeNull();
    expect(readSafety({ an_toan: { loai: "bao_luc", doan: "Đoạn" } })).toEqual({ luu: { loai: "bao_luc" }, doan: "Đoạn" });
    expect(readSafety({ an_toan: { loai: "bao_luc" } })).toEqual({ luu: { loai: "bao_luc" }, doan: "" });
  });

  it("tên trung tính, không ghi đè tên người dùng đặt, không bị cắt lại từ tin nhắn ở lượt sau", () => {
    expect(neutralTitle({ title_source: "auto" }, true)).toEqual({ title: NEUTRAL_TITLE, title_source: "llm" });
    expect(neutralTitle({ title_source: "user" }, true)).toBeNull();
    expect(neutralTitle({ title_source: "auto" }, false)).toBeNull();
    expect(neutralTitle(null, true)).toBeNull();
  });

  it("lỗi giữa chừng vẫn giữ đoạn an toàn", () => {
    expect(keepSafety("Đoạn", "Lỗi")).toBe("Đoạn\n\nLỗi");
    expect(keepSafety("", "Lỗi")).toBe("Lỗi");
  });

  it("chat chính và văn phòng không gọi đặt tên khi có đoạn an toàn", () => {
    for (const f of ["src/app/chat/page.tsx", "src/components/office/useOfficeChat.ts"]) {
      const s = readFileSync(f, "utf8");
      const i = s.search(/if \((safety|reply\.an_toan)\) \{\s*\/\/ Lượt có đoạn an toàn/);
      expect(i, f).toBeGreaterThan(0);
      expect(s.indexOf("nameChatWithLLM", i), f).toBeGreaterThan(s.indexOf("neutralTitle", i));
    }
  });
});

describe("nút [Tôi đang hỏi về pháp luật]", () => {
  const u = (content: string) => ({ role: "user", content });
  const a = (content: string, an_toan?: { loai: "tu_hai"; nut?: boolean }) => ({ role: "assistant", content, an_toan });
  const nut = a("Đoạn", { loai: "tu_hai", nut: true });

  it("lưu dấu nút vào tin nhắn", () => {
    expect(readSafety({ an_toan: { loai: "tu_hai", nut: true, doan: "Đoạn" } })?.luu).toEqual({ loai: "tu_hai", nut: true });
  });

  it("chỉ hiện dưới lượt chỉ có đoạn an toàn, và gửi lại đúng tin nhắn đó", () => {
    const ms = [u("câu 1"), a("Trả lời"), u("câu 2"), nut, u("câu 3"), a("Trả lời")];
    expect(ms.map((_, i) => lawQuestion(ms, i))).toEqual([null, null, null, "câu 2", null, null]);
  });

  it("trả lời luật chèn ngay dưới đoạn an toàn, đoạn an toàn giữ nguyên, nút biến mất", () => {
    const ms = [u("câu 2"), nut, u("câu 3"), a("Trả lời")];
    const sau = insertAfter(ms, 1, a("Phần luật", { loai: "tu_hai" }));
    expect(sau.map((m) => m.content)).toEqual(["câu 2", "Đoạn", "Phần luật", "câu 3", "Trả lời"]);
    expect(sau.every((_, i) => lawQuestion(sau, i) === null)).toBe(true);
  });
});

describe("văn phòng 3D", () => {
  it("chế độ Mẫu ghi rõ ở khung chat và ở từng câu trả lời", () => {
    expect(MOCK_LABEL).toBe("Dữ liệu mẫu, không phải trả lời thật");
    expect(readFileSync("src/app/office/page.tsx", "utf8").match(/\{mock && [\s\S]{0,260}?\{MOCK_LABEL\}/g)).toHaveLength(2);
  });

  beforeAll(() => { vi.stubGlobal("performance", { now: () => 0 }); });

  it("có đoạn an toàn: nhân vật không diễn tới hết lượt, lượt sau diễn lại", async () => {
    director.beginQuestion("x");
    director.handle({ type: "status", stage: "reception" });
    director.handle({ type: "meta", passages: [], an_toan: { loai: "bao_luc", doan: "Đoạn" } });
    for (const e of SEQ) director.handle(e);
    director.handle({ type: "meta", passages: [], an_toan: { loai: "bao_luc" } });
    director.handle({ type: "done" });
    await settle();
    expect(bubbles()).toEqual([]);
    expect(busy()).toEqual([]);
    director.beginQuestion("y");
    for (const e of SEQ) director.handle(e);
    await settle();
    expect(busy().length).toBeGreaterThan(1);
  });

  it("không còn lời hứa chuyển cán bộ", () => {
    for (const f of ["director.ts", "demoStream.ts", "officeData.ts"])
      expect(readFileSync(`src/components/office/${f}`, "utf8"), f).not.toMatch(/chuyển (tiếp )?(cho )?cán bộ/);
  });
});
