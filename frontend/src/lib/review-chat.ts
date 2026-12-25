/**
 * Hỏi về hợp đồng trong chat (bước 4c, docs/specs/contract-review-v2/03-thiet-ke.md mục 13).
 *
 * Bảng ánh xạ (nhãn → giá trị thật, vd "[CA_NHAN_1]" → "Đỗ Văn Khoa") chỉ ở trình duyệt, trong sessionStorage của tab
 * theo mã lần rà soát, chung khoá với trang /review (lib/review-v2.ts rememberMap): mất khi đóng tab, không ghi xuống
 * đĩa lâu dài. Server (lịch sử chat, LLM, bộ nhớ) chỉ thấy nhãn:
 * - trước khi gửi câu hỏi: che các giá trị có trong bảng (`maskWith`);
 * - bản tóm tắt kết quả lưu trong chat được che lại trước khi lưu;
 * - khi hiển thị: thay nhãn bằng giá trị thật (`unmaskWith`). Tab khác / máy khác không có bảng → thấy nhãn.
 * Backend bật cờ DOC_REVIEW_CHAT_CONTEXT mới trả `anh_xa`; không có `anh_xa` thì chat chạy như bước 2c.
 */

export type AnhXa = Record<string, string>;

export const REVIEW_ID_RE = /^[0-9a-f]{32}$/;
export const MAX_REVIEW_IDS = 20;
const KEY = (rid: string) => `review-map:${rid}`;      // cùng khoá với lib/review-v2.ts
const LABEL_RE = /\[(CA_NHAN|HO_KINH_DOANH|DOANH_NGHIEP|TO_CHUC|BEN|CCCD|CMND|HO_CHIEU|SDT|EMAIL|STK|MST|DKKD|BIEN_SO|DIA_CHI|NAM_SINH|NGAN_HANG|NOI_KY)_(\d{1,3})\]/g;

const escapeRe = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** Giá trị thật → nhãn (nguyên từ); giá trị dài trước, không phân biệt hoa thường. Giống chat_tools.che_cau_hoi (Python). */
export function maskWith(text: string, anhXa: AnhXa): string {
  let out = text ?? "";
  const pairs = Object.entries(anhXa ?? {})
    .filter(([, v]) => v && v.trim().length >= 2)
    .sort((a, b) => b[1].length - a[1].length);
  // Chỉ khớp nguyên từ: tên "Khoa" không biến "khoa học" thành "[CA_NHAN_2] học"
  for (const [label, value] of pairs) {
    out = out.replace(new RegExp(`(?<![\\p{L}\\p{N}])${escapeRe(value.trim())}(?![\\p{L}\\p{N}])`, "giu"), label);
  }
  return out;
}

/** Nhãn → giá trị thật; nhãn không có trong bảng giữ nguyên. */
export function unmaskWith(text: string, anhXa: AnhXa): string {
  if (!text || !anhXa || !Object.keys(anhXa).length) return text;
  return text.replace(LABEL_RE, (m) => anhXa[m] ?? m);
}

export function hasLabels(text: string): boolean {
  LABEL_RE.lastIndex = 0;
  const yes = LABEL_RE.test(text ?? "");
  LABEL_RE.lastIndex = 0;
  return yes;
}

/** Áp `fn` lên mọi chuỗi trong obj (dict/list lồng nhau), trả bản sao. */
export function mapStrings<T>(obj: T, fn: (s: string) => string): T {
  if (typeof obj === "string") return fn(obj) as T;
  if (Array.isArray(obj)) return obj.map((v) => mapStrings(v, fn)) as T;
  if (obj && typeof obj === "object") {
    return Object.fromEntries(Object.entries(obj).map(([k, v]) => [k, mapStrings(v, fn)])) as T;
  }
  return obj;
}

export function validIds(ids: unknown): string[] {
  if (!Array.isArray(ids)) return [];
  const out: string[] = [];
  for (const x of ids) {
    const s = String(x ?? "").trim().toLowerCase();
    if (REVIEW_ID_RE.test(s) && !out.includes(s)) out.push(s);
  }
  return out.slice(-MAX_REVIEW_IDS);
}

/** review_ids sau một lượt: thêm mã mới gắn (cuối = đang nói tới), bỏ mã đã mất. */
export function nextReviewIds(current: string[] | undefined, moi: string[] = [], mat: string[] = []): string[] {
  const keep = (current ?? []).filter((id) => !mat.includes(id) && !moi.includes(id));
  return validIds([...keep, ...moi]);
}

// ── Lưu bảng ánh xạ ở trình duyệt ──────────────────────────────────────────
type Storage = Pick<globalThis.Storage, "getItem" | "setItem" | "removeItem">;
const store = (): Storage | null => {
  try { return typeof window !== "undefined" ? window.sessionStorage : null; } catch { return null; }   // trình duyệt chặn lưu: đọc thuộc tính này cũng ném lỗi
};

export function saveMapping(rid: string, anhXa: AnhXa, s: Storage | null = store()) {
  if (!s || !REVIEW_ID_RE.test(rid) || !anhXa || !Object.keys(anhXa).length) return;
  try { s.setItem(KEY(rid), JSON.stringify(anhXa)); } catch { /* đầy bộ nhớ / chế độ riêng tư: chỉ mất phần hiển thị giá trị thật */ }
}

export function loadMapping(rid: string, s: Storage | null = store()): AnhXa | null {
  if (!s || !REVIEW_ID_RE.test(rid)) return null;
  try {
    const v = JSON.parse(s.getItem(KEY(rid)) ?? "null");
    return v && typeof v === "object" ? (v as AnhXa) : null;
  } catch { return null; }
}

export function removeMapping(rid: string, s: Storage | null = store()) {
  try { s?.removeItem(KEY(rid)); } catch { /* bỏ qua */ }
}

/** Gộp bảng của các hợp đồng trong cuộc trò chuyện; `thieu` = có hợp đồng mà máy này không có bảng. */
export function mergedMapping(ids: string[] | undefined, s: Storage | null = store()): { anhXa: AnhXa; thieu: boolean } {
  const anhXa: AnhXa = {};
  let thieu = false;
  for (const id of ids ?? []) {
    const m = loadMapping(id, s);
    if (m) Object.assign(anhXa, m);
    else thieu = true;
  }
  return { anhXa, thieu };
}

export const NOTE_NO_MAPPING =
  "Tên và số giấy tờ hiện dạng nhãn như [CA_NHAN_1]: bảng đối chiếu giá trị thật chỉ giữ trong thẻ trình duyệt đã gửi hợp đồng, đóng thẻ là mất.";
