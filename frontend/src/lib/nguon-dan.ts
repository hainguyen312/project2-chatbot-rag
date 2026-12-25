/**
 * Dòng nêu nguồn dưới câu trả lời: "Dựa trên N điều luật Pháp Điển và M nguồn web". Chỉ đếm nguồn câu trả lời thật sự dẫn, tính lại từ passages mỗi lần
 * hiển thị nên đúng cả với đoạn chat cũ. Không dùng confidence_score: đó là điểm truy hồi, không đo câu trả lời đúng hay sai.
 */
import type { Passage } from "@/store/chat-store";

const chuan = (s: string) => s.normalize("NFC").toLowerCase().replace(/\s+/g, " ");
const laWeb = (p: Passage) => p.source === "web" || p.source === "web_realtime";
const boDuoi = (u: string) => u.toLowerCase().replace(/^https?:\/\/(www\.)?/, "").replace(/[/#?]+$/, "");
/** Trang hay được dẫn bằng tên tiếng Việt thay vì địa chỉ. */
const TEN_TRANG: Record<string, string> = { "thuvienphapluat.vn": "thư viện pháp luật", "baochinhphu.vn": "báo chính phủ" };

const LOAI = "hiến pháp|bộ luật|luật|pháp lệnh|nghị quyết|nghị định|thông tư|quyết định";
/** "Điều 51 Bộ luật Hình sự": dẫn bằng tên. Đoạn sau đó, tới "Điều" kế tiếp, không có số hiệu. */
const DAN_BANG_TEN = new RegExp(`điều (\\d+[a-zđ]?) (?:của )?(?:${LOAI})(?![\\p{L}])((?:(?!điều \\d)[^;\\n])*)`, "gu");

/** Số nguồn web câu trả lời có dẫn: theo địa chỉ trang; chỉ nêu tên miền hoặc tên trang thì tính một nguồn cho trang đó. */
export function soNguonWeb(traLoi: string, passages: Passage[]): number {
  const a = chuan(traLoi), dan = new Set<string>(), trang = new Set<string>(), conLai = new Set<string>();
  for (const p of passages) {
    if (!laWeb(p) || !p.url) continue;
    const u = boDuoi(p.url), host = u.split("/")[0];
    const i = u.includes("/") ? a.indexOf(u) : -1;
    if (i >= 0) { dan.add(u); trang.add(host); } else conLai.add(host);
  }
  for (const h of conLai) {
    if (trang.has(h)) continue;
    const ten = TEN_TRANG[h];
    const mien = new RegExp(`(?<![\\w.-])(?:www\\.)?${h.replace(/[.]/g, "\\.")}(?![\\w-])`).test(a);
    if (mien || (ten && a.includes(ten))) dan.add(h);
  }
  return dan.size;
}

/** Có điều luật được dẫn bằng tên văn bản, trùng số điều với một tài liệu đã tra mà chưa khớp được: đếm sẽ thiếu. */
function khongChac(traLoi: string, passages: Passage[], daKhop: Set<string>): boolean {
  const chuaKhop = new Set(passages.filter((p) => !laWeb(p)).map((p) => /điều (\d+[a-zđ]?) /.exec(chuan(p.vbqppl ?? ""))?.[1]).filter((d) => d && !daKhop.has(d)));
  return [...chuan(traLoi).replace(/[*_`]/g, "").matchAll(DAN_BANG_TEN)].some((m) => !/\d+\/\d{4}/.test(m[2]) && chuaKhop.has(m[1]));
}

/** dieuDaDan: số điều của các điều luật Pháp Điển đã khớp với câu trả lời (citedPassages), cùng danh sách với các nút Căn cứ pháp lý. */
export function dongNguon(traLoi: string, passages: Passage[], dieuDaDan: (string | undefined)[]): string | null {
  if (!passages.length) return null;
  const n = dieuDaDan.length, m = soNguonWeb(traLoi, passages);
  if (n + m === 0 || khongChac(traLoi, passages, new Set(dieuDaDan.map((d) => (d ?? "").toLowerCase())))) return `Đã tra ${passages.length} tài liệu`;
  return `Dựa trên ${[n && `${n} điều luật Pháp Điển`, m && `${m} nguồn web`].filter(Boolean).join(" và ")}`;
}
