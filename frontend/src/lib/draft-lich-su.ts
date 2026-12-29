/**
 * "Lịch sử soạn thảo" (docs/specs/drafting-v1/03-thiet-ke.md mục 14): chỉ loại văn bản và thời điểm, đọc từ thẻ file trong đoạn chat.
 * Không có nội dung, tên đoạn chat hay giá trị nào người dùng điền.
 */

/** Tên loại theo mã. Lịch sử tra ở đây, không tin chuỗi `ten` trong tin nhắn. tests/draft-lich-su.test.ts so với services/drafting/types/*.yaml. */
export const TEN_VAN_BAN: Readonly<Record<string, string>> = {
  vay: "hợp đồng vay tiền", xac_nhan_no: "giấy xác nhận nợ", uy_quyen_don_gian: "giấy uỷ quyền", thue_nha: "hợp đồng thuê nhà",
  dat_coc: "hợp đồng đặt cọc", mua_ban: "hợp đồng mua bán đồ dùng", ban_xe: "giấy bán xe", dich_vu: "hợp đồng dịch vụ",
};
export const TOI_DA = 200;

export type DongLichSu = { chat_id: string; id: string; loai: string; ten: string; tao_luc: string | null; sua_luc: string | null };
/** Đoạn chat đã bỏ hết, chỉ còn mã và thẻ file. */
export type ThoLichSu = { _id: string; messages?: { draft_file?: unknown }[] };

const UUID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i, ISO = /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d{1,6})?Z$/;
const gio = (x: unknown): string | null => (typeof x === "string" && ISO.test(x) && !Number.isNaN(Date.parse(x)) ? new Date(x).toISOString() : null);

/** Thẻ file này có một dòng trong lịch sử. Văn bản mở lại từ bản có sẵn mà chưa cập nhật lần nào thì không phải lần tạo mới. */
export const coDong = (f: { mo_lai?: unknown; sua_luc?: unknown }): boolean => !f.mo_lai || !!f.sua_luc;

/** Mới tạo trước; thiếu giờ tạo thì xếp cuối. Mã, loại và giờ sai dạng không được đi tiếp ra ngoài. */
export function dongLichSu(chats: ThoLichSu[]): DongLichSu[] {
  const ra = chats.flatMap((c) => (Array.isArray(c.messages) ? c.messages : []).flatMap((m): DongLichSu[] => {
    const f = m?.draft_file as Record<string, unknown> | null | undefined;
    if (!f || typeof f !== "object" || typeof f.id !== "string" || !UUID.test(f.id) || typeof f.loai !== "string" || !Object.hasOwn(TEN_VAN_BAN, f.loai) || !coDong(f)) return [];
    return [{ chat_id: c._id, id: f.id, loai: f.loai, ten: TEN_VAN_BAN[f.loai], tao_luc: gio(f.tao_luc), sua_luc: gio(f.sua_luc) }];
  }));
  const so = (a: string | null, b: string | null) => (a === b ? 0 : a === null ? 1 : b === null ? -1 : a < b ? 1 : -1);
  return ra.sort((a, b) => so(a.tao_luc, b.tao_luc) || so(a.sua_luc, b.sua_luc)).slice(0, TOI_DA);
}

/** "14:30 29/12/2026" theo giờ Việt Nam, máy người dùng ở múi giờ nào cũng vậy. */
export function gioViet(iso: string): string {
  const d = new Date(Date.parse(iso) + 7 * 3600_000), h = (n: number) => String(n).padStart(2, "0");
  return `${h(d.getUTCHours())}:${h(d.getUTCMinutes())} ${h(d.getUTCDate())}/${h(d.getUTCMonth() + 1)}/${d.getUTCFullYear()}`;
}

// ── Chuyển file từ trang lịch sử sang trang chat ─────────────────────────────
/** Chỉ trong bộ nhớ trang: file không lên máy chủ, tên file không vào địa chỉ hay sessionStorage. */
let cho: { uid: string; tep: File } | null = null;
export const datTep = (uid: string, tep: File): void => { cho = { uid, tep }; };
export const coTepCho = (uid: string): boolean => cho?.uid === uid;
export function layTep(uid: string): File | null {
  const c = cho;
  cho = null;
  return c?.uid === uid ? c.tep : null;
}
