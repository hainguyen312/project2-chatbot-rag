import { readFileSync } from "node:fs";
import { beforeAll, describe, expect, it, vi } from "vitest";
import { NEUTRAL_TITLE, keepSafety, neutralTitle, readSafety } from "@/lib/chat-safety";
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

describe("văn phòng 3D", () => {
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
