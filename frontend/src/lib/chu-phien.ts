/**
 * Thẻ trình duyệt này đang của ai. Bảng nhãn → giá trị thật (review-map:…) không ghi uid trong khoá, nên phải nhớ chủ ở đây để dọn khi đổi người,
 * và để việc còn chạy dở của người trước không ghi thêm gì sau khi họ đăng xuất.
 */
const KHOA = "vnlaw-chu";

/** null: chưa biết (vừa mở thẻ); "": không ai đăng nhập. */
export function chuPhien(): string | null {
  try { return typeof window === "undefined" ? null : window.sessionStorage.getItem(KHOA); } catch { return null; }
}
/** `uid` còn được ghi vào bộ nhớ của thẻ này không. */
export const conLaChu = (uid: string): boolean => { const c = chuPhien(); return c === null || c === uid; };

/** Gọi mỗi lần trạng thái đăng nhập đổi. Trả true nếu trước đó là người khác, hoặc không rõ của ai. */
export function datChuPhien(uid: string | null): boolean {
  const cu = chuPhien(), moi = uid ?? "";
  if (cu === moi) return false;
  try {
    const s = window.sessionStorage;
    for (const k of Object.keys(s)) if (k.startsWith("review-map:")) s.removeItem(k);
    s.setItem(KHOA, moi);
  } catch { /* bộ nhớ thẻ bị chặn: không có gì để dọn */ }
  return true;
}
