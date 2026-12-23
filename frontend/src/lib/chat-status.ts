/**
 * Dòng trạng thái khi chờ câu trả lời: nói việc hệ thống ĐANG làm, dựng từ dữ liệu thật của sự kiện (công cụ, cụm từ tra,
 * số kết quả). Sự kiện "*_done" tới khi việc đó đã xong, nên câu hiện ra nói việc kế tiếp chứ không nhắc lại việc cũ.
 */
export type StatusEvent = {
  stage?: string; text?: string; tool?: string; args?: Record<string, unknown>; count?: number; action?: string;
};

const TOOL_TEXT: Record<string, string> = {
  vector_search: "Đang tìm trong Bộ Pháp điển",
  graph_traverse: "Đang tra các điều luật được dẫn chiếu, liên quan",
  web_search: "Đang tìm trên web",
  get_full_article: "Đang đọc toàn văn điều luật",
  contract_clause: "Đang đọc điều khoản trong hợp đồng",
  review_findings: "Đang xem lại kết quả rà soát hợp đồng",
  find_my_contract: "Đang tìm hợp đồng bạn đã rà soát",
  breach_guide: "Đang đối chiếu điều khoản và tính số liệu vi phạm",
};
/** Công cụ trả về danh sách nguồn luật; các công cụ hợp đồng không gửi số kết quả nên không được báo "0 kết quả" */
const COUNTED: Record<string, string> = { vector_search: "điều luật", graph_traverse: "điều luật liên quan", web_search: "kết quả trên web" };

const quote = (v: unknown, n = 70) => {
  const s = typeof v === "string" ? v.replace(/\s+/g, " ").trim() : "";
  return s ? `: “${s.length > n ? `${s.slice(0, n - 1).trimEnd()}…` : s}”` : "";
};

export function statusText(evt: StatusEvent): string {
  switch (evt.stage) {
    case "reception": return "Đang đọc câu hỏi…";
    case "reception_done": return evt.action && evt.action !== "proceed" ? "Đang trả lời…" : "Đang làm rõ câu hỏi…";
    case "secretary": return "Đang làm rõ câu hỏi…";
    case "secretary_done": return "Đang chuẩn bị tra cứu…";
    case "memory":
    case "cache": return "Đang chọn nguồn luật để tra…";
    case "tool": {
      const label = TOOL_TEXT[evt.tool ?? ""];
      return label ? `${label}${quote(evt.args?.query ?? evt.args?.dieu ?? evt.args?.tu_khoa) || "…"}` : "Đang tra cứu thêm…";
    }
    case "tool_done": {
      const unit = COUNTED[evt.tool ?? ""];
      if (!unit || evt.count == null) return "Đang xem kết quả vừa tra…";
      return evt.count > 0 ? `Tìm được ${evt.count} ${unit}, đang đọc…` : "Chưa có kết quả phù hợp, đang tính bước tiếp theo…";
    }
    case "verify": return "Đang đối chiếu với văn bản hiện hành trên web…";
    case "compose": return composeText(0);
    default: return evt.text ?? "";
  }
}

/** Từ lúc bắt đầu viết tới khi câu trả lời hiện ra */
export function composeText(passages: number): string {
  return passages > 0 ? `Đang soạn câu trả lời từ ${passages} nguồn tìm được…` : "Đang soạn câu trả lời…";
}
