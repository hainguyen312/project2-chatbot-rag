import { describe, expect, it } from "vitest";
import { composeText, statusText } from "@/lib/chat-status";

describe("dòng trạng thái khi chờ câu trả lời", () => {
  it("nêu đúng công cụ và cụm từ đang tra, không lộ tên kỹ thuật", () => {
    expect(statusText({ stage: "tool", tool: "vector_search", args: { query: "thời gian thử việc" }, text: "🔍 Đang gọi vector_search..." }))
      .toBe("Đang tìm trong Bộ Pháp điển: “thời gian thử việc”");
    expect(statusText({ stage: "tool", tool: "graph_traverse", args: { mapcs: ["1"] } })).toBe("Đang tra các điều luật được dẫn chiếu, liên quan…");
    expect(statusText({ stage: "tool", tool: "tool_moi", text: "🔍 Đang gọi tool_moi..." })).toBe("Đang tra cứu thêm…");
    expect(statusText({ stage: "tool", tool: "web_search", args: { query: "a".repeat(200) } }).length).toBeLessThan(100);
  });

  it("báo số kết quả thật; công cụ hợp đồng không bị báo là không có kết quả", () => {
    expect(statusText({ stage: "tool_done", tool: "vector_search", count: 8 })).toBe("Tìm được 8 điều luật, đang đọc…");
    expect(statusText({ stage: "tool_done", tool: "web_search", count: 0 })).toContain("Chưa có kết quả");
    expect(statusText({ stage: "tool_done", tool: "contract_clause", count: 0 })).toBe("Đang xem kết quả vừa tra…");
  });

  it("việc đã xong thì nói việc kế tiếp", () => {
    expect(statusText({ stage: "cache", text: "Kiểm tra sổ tay án lệ đã trả lời" })).toBe("Đang chọn nguồn luật để tra…");
    expect(statusText({ stage: "secretary_done" })).toBe("Đang chuẩn bị tra cứu…");
    expect(statusText({ text: "Câu của backend" })).toBe("Câu của backend");
    expect(composeText(5)).toBe("Đang soạn câu trả lời từ 5 nguồn tìm được…");
    expect(composeText(0)).toBe("Đang soạn câu trả lời…");
  });
});
