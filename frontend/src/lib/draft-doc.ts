/**
 * Văn bản đã tạo và các phiên bản (docs/specs/drafting-v1/03-thiet-ke.md mục 6, 11). Chỉ ở sessionStorage của trình duyệt này.
 * Mỗi phiên bản giữ nguyên khối đã dựng: xem lại hay tải Word đều đọc khối đã lưu, không dựng lại theo mẫu mới.
 */
import { useMemo, useSyncExternalStore } from "react";
import type { BanGui, Khoi } from "@/lib/draft-build";
import type { GiaTri, Nguon } from "@/lib/draft-form";
import { conLaChu } from "@/lib/chu-phien";

export type Ban = {
  so: number; luc: string; phien_ban_mau: number; khoi: Khoi[];
  /** Giá trị trên thẻ lúc tạo, để [Sửa thông tin] điền lại đúng bản này. */
  v: GiaTri; nguon: Record<string, Nguon>; vai_tro: string | null;
  /** Tên các ô có giá trị: mẫu mới bỏ ô nào thì còn gọi được tên nó. */
  nhan: Record<string, string>;
  /** Bản đã thay nhãn để gửi rà soát, dựng cùng lúc với `khoi`. Bản tạo trước khi có phần này thì không rà soát được. */
  gui?: BanGui;
  /** Đúng những ô được gửi đi khi lưu vào tài khoản, lọc cùng lúc với `khoi` theo mẫu lúc đó. Không có thì không hiện nút lưu. */
  luu?: GiaTri;
  /** Đúng những ô được cất vào file Word để mở lại (draft-tep.ts phanTep). Không có thì file tải về không mở lại được. */
  tep?: GiaTri;
  /** "xong": đã giao file cho trình duyệt tải; "chan": có thể đã bị chặn, hoặc tạo file lỗi. Không có: chưa tải. */
  tai?: "xong" | "chan";
  /** Mở lại từ file Word đã tải. */
  tu_tep?: true;
  /** Lời nhắc khi in và ký; không có thì dùng câu chung. */
  cach_in?: string[];
  /** Mở lại từ tài khoản: tên các ô không được lưu nên đang trống. */
  thieu?: string[];
  /** Mở lại khi mẫu đã khác lúc lưu: câu chữ dựng theo mẫu mới. */
  mau_doi?: true;
};
/** Văn bản tương ứng trong tài khoản. Vai cố định theo văn bản nên đổi vai thì có thêm một liên kết. `ban`: số phiên bản ở trình duyệt → số ở máy chủ. */
export type LienKet = { id: string; ma_the: string; vai_tro: string; so: number; ban: Record<string, number> };
/** `ra_soat`: mã loại bên bộ rà soát, null thì không có nút [Rà soát bản này]. */
export type VanBan = { id: string; loai: string; ten: string; ra_soat?: string | null; ban: Ban[]; luu?: LienKet[] };

const TIEN_TO = "draft-doc:";
const khoa = (uid: string, id: string) => `${TIEN_TO}${uid}:${id}`;
const nghe = new Set<() => void>();
export const baoDoiVanBan = () => nghe.forEach((f) => f());

function docTho(uid: string, id: string): string | null {
  try { return typeof window === "undefined" ? null : window.sessionStorage.getItem(khoa(uid, id)); } catch { return null; }
}
function phanTich(s: string | null): VanBan | null {
  try {
    const d = JSON.parse(s ?? "null") as VanBan | null;
    return d && Array.isArray(d.ban) && d.ban.length && d.ban.every((b) => Array.isArray(b.khoi)) ? d : null;
  } catch { return null; }
}
export const docVanBan = (uid: string, id: string): VanBan | null => phanTich(docTho(uid, id));

export function catVanBan(uid: string, d: VanBan): boolean {
  if (!conLaChu(uid)) return false;                          // đã đăng xuất trong lúc chờ
  try {
    window.sessionStorage.setItem(khoa(uid, d.id), JSON.stringify(d));
    baoDoiVanBan();
    return true;
  } catch { return false; }                                  // hết chỗ hoặc bị chặn: nơi gọi phải báo cho người dùng
}
export function xoaVanBan(uid: string, id: string): void {
  try { window.sessionStorage.removeItem(khoa(uid, id)); } catch { /* không cất được thì cũng không có gì để xoá */ }
  baoDoiVanBan();
}

/** Luôn thêm phiên bản mới, không ghi đè. Trả số phiên bản, hoặc null nếu trình duyệt không cất được. */
export function themBan(uid: string, d: Omit<VanBan, "ban">, b: Omit<Ban, "so" | "luc">, luc = new Date()): number | null {
  const cu = docVanBan(uid, d.id), so = (cu?.ban.at(-1)?.so ?? 0) + 1;
  return catVanBan(uid, { ...cu, ...d, ban: [...(cu?.ban ?? []), { ...b, so, luc: luc.toISOString() }] }) ? so : null;
}
export function ghiTai(uid: string, id: string, so: number, tai: "xong" | "chan"): void {
  const d = docVanBan(uid, id);
  if (d?.ban.some((b) => b.so === so && b.tai !== tai)) catVanBan(uid, { ...d, ban: d.ban.map((b) => (b.so === so ? { ...b, tai } : b)) });
}
/** Gỡ phiên bản vừa thêm khi bước lưu vào chat thất bại. */
export function goBan(uid: string, id: string, so: number): void {
  const d = docVanBan(uid, id);
  if (!d) return;
  const ban = d.ban.filter((b) => b.so !== so);
  if (ban.length) catVanBan(uid, { ...d, ban }); else xoaVanBan(uid, id);
}

/** Mọi văn bản đang giữ trong thẻ trình duyệt này của `uid`. */
export function moiVanBan(uid: string): VanBan[] {
  try {
    const dau = `${TIEN_TO}${uid}:`;
    return Object.keys(window.sessionStorage).filter((k) => k.startsWith(dau)).flatMap((k) => docVanBan(uid, k.slice(dau.length)) ?? []);
  } catch { return []; }
}

export function useVanBan(uid: string, id: string): VanBan | null {
  const tho = useSyncExternalStore((f) => { nghe.add(f); return () => { nghe.delete(f); }; }, () => docTho(uid, id), () => null);
  return useMemo(() => phanTich(tho), [tho]);
}

const hai = (n: number) => String(n).padStart(2, "0");
/** "Bản 2, 23/12/2026 14:30", theo giờ của máy người dùng. */
export function tenBan(b: Pick<Ban, "so" | "luc">): string {
  const d = new Date(b.luc);
  return `Bản ${b.so}, ${hai(d.getDate())}/${hai(d.getMonth() + 1)}/${d.getFullYear()} ${hai(d.getHours())}:${hai(d.getMinutes())}`;
}
/** "hợp đồng thuê nhà", bản 2 → "hop-dong-thue-nha-2026-12-26-ban-2.docx". Chỉ có tên loại, ngày tạo và số bản, không bao giờ có tên người. */
export function tenFile(ten: string, b: Pick<Ban, "so" | "luc">): string {
  const s = ten.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/đ/g, "d").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  const d = new Date(b.luc);
  return `${s || "van-ban"}-${d.getFullYear()}-${hai(d.getMonth() + 1)}-${hai(d.getDate())}-ban-${b.so}.docx`;
}
