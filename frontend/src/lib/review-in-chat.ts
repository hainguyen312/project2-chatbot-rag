/**
 * Rà soát hợp đồng ngay trong chat (bước 2c, docs/specs/contract-review-v2/04-ke-hoach.md).
 * Cờ NEXT_PUBLIC_REVIEW_IN_CHAT=1; tắt → trang chat như cũ.
 *
 * Nhận diện ở đây là TẠM, chạy hoàn toàn trong trình duyệt, không gửi gì đi: chỉ quyết định có hỏi
 * "Rà soát?" hay không. Bước 4d thay bằng services/contract_review/intake.py (03-thiet-ke.md mục 14).
 */

import { type HuongXuLy, huongXuLyText } from "@/lib/review-remedies";

export const REVIEW_IN_CHAT = process.env.NEXT_PUBLIC_REVIEW_IN_CHAT === "1";

export const REVIEW_ACCEPT = ".pdf,.docx,.txt,.md";
export const REVIEW_MAX_BYTES = 15 * 1024 * 1024;
/**
 * Chữ dán ngắn hơn ngưỡng này là tin nhắn thường (vd hỏi về một Điều), không nhận diện.
 * Hợp đồng mẫu của bộ eval dài 1.130–2.850 ký tự nên ngưỡng phải thấp hơn thế.
 */
export const PASTE_MIN_CHARS = 800;

export type ReviewSource =
  | { type: "file"; file: File }
  | { type: "url"; url: string }
  | { type: "text"; text: string };

export type Detection = { hopDong: boolean; loai: string | null };

const NOT_CONTRACT_TITLE =
  /^\s*(QUYẾT ĐỊNH|CÔNG VĂN|THÔNG BÁO|TỜ TRÌNH|ĐƠN\b|BIÊN BẢN|NỘI QUY|QUY CHẾ|ĐIỀU LỆ|LUẬT\b|BỘ LUẬT|NGHỊ ĐỊNH|THÔNG TƯ|NGHỊ QUYẾT|GIẤY )/m;
const CONTRACT_TITLE = /^\s*(HỢP ĐỒNG|HĐ\b)[^\n]{0,80}$/m;
const DIEU = /^\s*Điều\s+\d{1,3}\b/gim;
const PARTY = /\b(BÊN|Bên)\s+(A|B|cho thuê|thuê|bán|mua|vay|cho vay|sử dụng lao động|đặt cọc|nhận đặt cọc|cung ứng|sử dụng dịch vụ)\b|\bngười lao động\b/g;
const SIGN = /ĐẠI DIỆN BÊN|ký,? ghi rõ họ tên|\(Ký tên/i;

const LOAI: [RegExp, string][] = [
  [/đặt cọc/i, "hợp đồng đặt cọc"],
  [/thuê (nhà|căn hộ|phòng|mặt bằng)/i, "hợp đồng thuê nhà"],
  [/lao động/i, "hợp đồng lao động"],
  [/vay/i, "hợp đồng vay tiền"],
  [/mua bán/i, "hợp đồng mua bán"],
  [/dịch vụ/i, "hợp đồng dịch vụ"],
];

/**
 * Hợp đồng hay không, và loại gợi ý. Bắt buộc có dòng tiêu đề "HỢP ĐỒNG …" ở phần đầu: văn bản luật
 * (vd trích Bộ luật Dân sự về hợp đồng vay) cũng có nhiều "Điều" và "Bên vay/Bên cho vay" nhưng không có
 * tiêu đề đó. Hợp đồng dán thiếu tiêu đề thì người dùng vẫn đính kèm tệp hoặc gõ "rà soát" được.
 */
export function detectContract(text: string): Detection {
  const head = text.slice(0, 600);
  const title = head.match(CONTRACT_TITLE)?.[0]?.trim() ?? null;
  if (!title) return { hopDong: false, loai: null };
  if (NOT_CONTRACT_TITLE.test(head.slice(0, head.indexOf(title)))) return { hopDong: false, loai: null };
  let score = 2;
  if ((text.match(DIEU) ?? []).length >= 3) score += 2;
  if ((text.match(PARTY) ?? []).length >= 2) score += 2;
  if (SIGN.test(text)) score += 1;
  if (score < 4) return { hopDong: false, loai: null };
  const known = LOAI.find(([re]) => re.test(title))?.[1];
  const fromTitle = title.length <= 60 ? title.replace(/^HĐ\b/, "HỢP ĐỒNG").toLowerCase() : null;
  return { hopDong: true, loai: known ?? fromTitle };
}

/** Người dùng gõ rõ ý rà soát cùng tài liệu → chạy luôn, không hỏi lại (03-thiet-ke.md mục 14). */
export function wantsReview(question: string): boolean {
  return /rà soát|kiểm tra (giúp |hộ )?(hợp đồng|văn bản)|bất lợi|rủi ro|có vấn đề gì|trái luật/i.test(question);
}

/** Tin nhắn chỉ là một link (có thể kèm vài chữ) → tách link ra. */
export function singleUrl(message: string): { url: string; rest: string } | null {
  const urls = message.match(/https?:\/\/\S+/gi) ?? [];
  if (urls.length !== 1) return null;
  const rest = message.replace(urls[0], "").trim();
  return rest.length <= 200 ? { url: urls[0], rest } : null;
}

export function readableSize(bytes: number): string {
  return bytes >= 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

/** Đọc luồng SSE của /api/review. */
export async function readSSE(res: Response, onEvent: (ev: Record<string, unknown>) => void) {
  const reader = res.body!.getReader();
  const dec = new TextDecoder();
  let buf = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    let i: number;
    while ((i = buf.indexOf("\n\n")) >= 0) {
      const chunk = buf.slice(0, i);
      buf = buf.slice(i + 2);
      const line = chunk.split("\n").find((l) => l.startsWith("data:"));
      if (!line) continue;
      try { onEvent(JSON.parse(line.slice(5).trim())); } catch { /* bỏ qua dòng hỏng */ }
    }
  }
}

export const REVIEW_STAGES = [
  { id: "extract", label: "Đọc văn bản" },
  { id: "analyze", label: "Tóm tắt, tìm điều khoản rủi ro" },
  { id: "search", label: "Tra cứu Pháp Điển và web" },
  { id: "verify", label: "Đối chiếu quy định" },
];

// ── Kết quả rà soát lưu trong tin nhắn chat (bản tóm gọn, không lưu toàn văn hợp đồng) ──────────
export type ReviewFindingBrief = {
  dieu_khoan: string; van_de: string; danh_gia: "vi_pham" | "rui_ro"; muc_do: "cao" | "trung_binh" | "thap";
  /** Hướng xử lý do bước đối chiếu viết dựa trên căn cứ đã tra (bỏ dấu [N]; tên căn cứ ở `can_cu`). */
  khuyen_nghi?: string;
  /** Tên ngắn các điều luật làm căn cứ, vd "Điều 468, Bộ luật 91/2015/QH13" (tối đa 3). */
  can_cu?: string[];
};
export type ReviewSummary = {
  history_id?: string;
  loai_van_ban: string;
  tieu_de: string;
  tom_tat: string;
  counts: { vi_pham: number; rui_ro: number; can_xem_lai: number; thieu_sot: number };
  findings: ReviewFindingBrief[];
  history_error?: string;
  truncated?: boolean;
};

type RawPassage = { ten?: string; vbqppl?: string; mapc?: string; noidung?: string; source?: string; url?: string };
type RawResult = {
  history_id?: string; history_error?: string;
  loai_van_ban?: string; tieu_de?: string; tom_tat?: string;
  canh_bao?: {
    dieu_khoan?: string; van_de?: string; danh_gia?: string; muc_do?: string; khuyen_nghi?: string;
    can_cu?: { p: number }[];
    /** Bước 9: biện pháp do code chọn (thay `khuyen_nghi` tự do) */
    huong_xu_ly?: HuongXuLy[];
  }[];
  passages?: RawPassage[];
  can_xem_lai?: unknown[]; thieu_sot?: unknown[];
  document?: { truncated?: boolean };
};

const SEV_RANK: Record<string, number> = { cao: 0, trung_binh: 1, thap: 2 };

/** "Giảm lãi [1] theo …[2]." → "Giảm lãi theo …." (thẻ trong chat không có danh sách điều luật để trỏ tới). */
const stripMarkers = (t: string) => t.replace(/\s*\[\d+\]/g, "").replace(/\s{2,}/g, " ").trim();

/** labelOf: tên ngắn của một điều luật (truyền citationOf từ MessageRow để tránh import vòng). */
export function summarizeResult(r: RawResult, labelOf: (p: RawPassage) => string = (p) => p.ten ?? ""): ReviewSummary {
  const cb = (r.canh_bao ?? []).filter((f) => f.danh_gia === "vi_pham" || f.danh_gia === "rui_ro");
  const passages = r.passages ?? [];
  const findings = cb
    .map((f) => ({
      dieu_khoan: f.dieu_khoan ?? "", van_de: f.van_de ?? "",
      danh_gia: f.danh_gia as ReviewFindingBrief["danh_gia"],
      muc_do: (f.muc_do && f.muc_do in SEV_RANK ? f.muc_do : "trung_binh") as ReviewFindingBrief["muc_do"],
      khuyen_nghi: f.khuyen_nghi ? stripMarkers(f.khuyen_nghi) : (huongXuLyText(f.huong_xu_ly) || undefined),
      can_cu: [...new Set((f.can_cu ?? []).map((c) => passages[c.p]).filter(Boolean).map(labelOf).filter(Boolean))].slice(0, 3),
    }))
    .sort((a, b) => (a.danh_gia === b.danh_gia ? 0 : a.danh_gia === "vi_pham" ? -1 : 1)
      || SEV_RANK[a.muc_do] - SEV_RANK[b.muc_do]);
  return {
    history_id: r.history_id, history_error: r.history_error,
    loai_van_ban: r.loai_van_ban ?? "", tieu_de: r.tieu_de ?? "", tom_tat: r.tom_tat ?? "",
    counts: {
      vi_pham: findings.filter((f) => f.danh_gia === "vi_pham").length,
      rui_ro: findings.filter((f) => f.danh_gia === "rui_ro").length,
      can_xem_lai: (r.can_xem_lai ?? []).length,
      thieu_sot: (r.thieu_sot ?? []).length,
    },
    findings,
    truncated: !!r.document?.truncated,
  };
}

const VERDICT_TEXT = { vi_pham: "có dấu hiệu trái luật", rui_ro: "rủi ro / bất lợi" } as const;

/**
 * Nội dung chữ của tin nhắn kết quả: thứ được gửi làm lịch sử khi người dùng hỏi tiếp (tạm, tới bước 4c
 * thay bằng tool đọc lần rà soát). Giữ ngắn: tóm tắt + danh sách phát hiện.
 */
export function summaryText(s: ReviewSummary): string {
  const lines = [`Kết quả rà soát: ${s.tieu_de || s.loai_van_ban || "văn bản"}${s.loai_van_ban && s.tieu_de ? ` (${s.loai_van_ban})` : ""}.`];
  if (s.tom_tat) lines.push(s.tom_tat);
  if (s.findings.length) {
    lines.push("Các điểm cần chú ý:");
    for (const f of s.findings.slice(0, 8)) {
      lines.push(`- ${f.dieu_khoan || "(không rõ điều)"}: ${f.van_de} (${VERDICT_TEXT[f.danh_gia]})`);
      if (f.khuyen_nghi) lines.push(`  Hướng xử lý: ${f.khuyen_nghi}`);
      if (f.can_cu?.length) lines.push(`  Căn cứ: ${f.can_cu.join("; ")}`);
    }
  } else {
    lines.push("Không tìm thấy điều khoản trái luật hay bất lợi rõ ràng.");
  }
  return lines.join("\n");
}
