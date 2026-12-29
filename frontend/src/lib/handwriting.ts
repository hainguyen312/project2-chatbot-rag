/**
 * Vùng chữ viết tay của bản scan/ảnh (bước 4b, 03-thiet-ke.md mục 9). Ảnh cắt, chữ máy đọc và gợi ý chỉ sống trong
 * bộ nhớ trang: không lưu sessionStorage, không gửi đi đâu ngoài backend của chính người dùng.
 *
 * Có VietOCR thì chữ máy đọc điền sẵn vào mọi ô, kể cả số, tiền, ngày, %. Điền sẵn không phải xác nhận: vùng chỉ thành
 * `xac_nhan`/`sua` khi người dùng bấm "Đúng" hoặc "Xác nhận" cho đúng ô đó. Chữ Tesseract đọc không bao giờ điền vào ô.
 */
import type { PrepareResult } from "@/lib/review-v2";

export type TrangThaiVung = "chua_xac_nhan" | "xac_nhan" | "sua" | "bo_qua";
export type VungXacNhan = {
  id: number; trang: number; loai: "fill" | "edit" | "margin"; trang_thai: TrangThaiVung;
  start: number; end: number; ly_do?: string[];
  /** Chữ Tesseract đọc ở vùng ("" khi máy không đọc ra chữ). Chỉ để đối chiếu, không điền sẵn. */
  chu_ocr: string;
  /** Nhãn in cùng dòng ("Mã số thuế"), "" khi không đọc chắc */
  nhan?: string;
  /** Chữ người dùng đã xác nhận hoặc sửa */
  chu?: string;
};
export type GoiY = { chu_may_doc: string; o_so: boolean; dien_san: string; doc_kem: boolean };
/** Lựa chọn của người dùng trên màn xác nhận (chưa gửi). */
export type LuaChon = { trang_thai: "xac_nhan" | "bo_qua"; chu: string };
export type MucGui = { id: number; trang_thai: "xac_nhan" | "sua" | "bo_qua" | "chua_xac_nhan"; chu?: string };

export const LOAI_VUNG: Record<VungXacNhan["loai"], string> = { fill: "Chữ điền tay", edit: "Chỗ sửa tay", margin: "Ghi chú ngoài lề" };
export const TEN_TRANG_THAI: Record<TrangThaiVung, string> = {
  chua_xac_nhan: "Chưa xác nhận", xac_nhan: "Đã xác nhận", sua: "Đã sửa", bo_qua: "Không đọc được",
};

const gon = (s: string) => s.normalize("NFC").replace(/\s+/g, " ").trim();

/** Chữ máy đọc (Tesseract) trông như ô số: có chữ số, hoặc chữ số + chữ cái dễ nhầm (DOoIlSBZ) không ít hơn chữ còn lại. */
export function laSo(text: string): boolean {
  const digits = (text.match(/\d/g) ?? []).length;
  const lookalike = (text.match(/[DOoIlSBZ]/g) ?? []).length;
  const letters = (text.match(/\p{L}/gu) ?? []).length - lookalike;
  return digits > 0 && digits + lookalike >= letters;
}

/** Giá trị có sẵn trong ô: chữ đã xác nhận, không thì chữ VietOCR đọc (kể cả số). Không có mô hình → trống. */
export function dienSan(v: VungXacNhan, g: GoiY | null | undefined): string {
  if (v.trang_thai === "sua" || v.trang_thai === "xac_nhan") return v.chu || v.chu_ocr;
  if (v.trang_thai === "bo_qua") return "";
  return g?.dien_san ?? "";
}

/** Tên của ô: nhãn in cùng dòng nếu máy đọc được. */
export const tenO = (v: VungXacNhan, stt: number): string => v.nhan?.trim() || `${LOAI_VUNG[v.loai] ?? "Chữ viết tay"} ${stt}`;

/**
 * Lựa chọn → mục gửi backend. Chữ trùng chữ máy đọc → `xac_nhan`, khác → `sua`; ô trống mà bấm xác nhận → bỏ (giữ
 * chưa xác nhận). Vùng người dùng chưa chạm không gửi. `boXacNhan`: vùng đã lưu nhưng người dùng gõ lại mà chưa xác nhận
 * lại → về `chua_xac_nhan`, để giá trị cũ không còn được dùng.
 */
export function mucGui(vung: VungXacNhan[], chon: Record<number, LuaChon>, boXacNhan: ReadonlySet<number> = new Set()): MucGui[] {
  const out: MucGui[] = [];
  for (const v of vung) {
    const c = chon[v.id];
    if (!c && boXacNhan.has(v.id)) out.push({ id: v.id, trang_thai: "chua_xac_nhan" });
    if (!c) continue;
    if (c.trang_thai === "bo_qua") { out.push({ id: v.id, trang_thai: "bo_qua" }); continue; }
    const chu = gon(c.chu);
    if (!chu) continue;
    out.push(chu === gon(v.chu_ocr) ? { id: v.id, trang_thai: "xac_nhan", chu } : { id: v.id, trang_thai: "sua", chu: chu.slice(0, 300) });
  }
  return out;
}

/** Số vùng còn chưa xử lý, và trong đó bao nhiêu trông như ô số (để nhắc trước khi rà soát). */
export function conLai(vung: VungXacNhan[], chon: Record<number, LuaChon> = {}): { tong: number; so: number } {
  const chua = vung.filter((v) => v.trang_thai === "chua_xac_nhan" && !chon[v.id]);
  return { tong: chua.length, so: chua.filter((v) => laSo(v.chu_ocr)).length };
}

const DRAFT = /^[0-9a-f]{32}$/;

async function authHeaders(token: string | null, extra: Record<string, string> = {}): Promise<Record<string, string>> {
  return token ? { ...extra, Authorization: `Bearer ${token}` } : extra;
}

export const HET_HAN = "Bản nháp đã hết hạn lưu tạm (30 phút). Bạn gửi lại file nhé.";

/** Ảnh cắt một vùng → object URL (người gọi giải phóng bằng URL.revokeObjectURL). */
export async function taiAnhVung(draftId: string, rid: number, token: string | null): Promise<string | null> {
  if (!DRAFT.test(draftId)) return null;
  const res = await fetch(`/api/review/drafts/${draftId}/regions/${rid}`, { headers: await authHeaders(token), cache: "no-store" });
  if (!res.ok) return null;
  return URL.createObjectURL(await res.blob());
}

export async function taiGoiY(draftId: string, token: string | null): Promise<Record<string, GoiY | null>> {
  if (!DRAFT.test(draftId)) return {};
  const res = await fetch(`/api/review/drafts/${draftId}/regions/suggestions`, { headers: await authHeaders(token), cache: "no-store" });
  if (!res.ok) return {};
  const data = await res.json().catch(() => ({}));
  return (data?.goi_y ?? {}) as Record<string, GoiY | null>;
}

export type PrepareCoVung = PrepareResult & { vung_can_xac_nhan?: VungXacNhan[]; goi_y_chu?: boolean };

/** [Rà soát] trong chat từ intake_id: bản scan (có vùng viết tay) → máy chủ trả `anh_xa` của bản nháp mới, dùng bảng
 *  đó; văn bản thường → máy chủ không trả, dùng bảng trình duyệt đã giữ từ bước intake. */
export function anhXaTuIntake(data: Partial<PrepareCoVung>, daGiu: Record<string, string> | null): Record<string, string> {
  if (data.vung_can_xac_nhan?.length && data.anh_xa && Object.keys(data.anh_xa).length) return data.anh_xa;
  return daGiu ?? {};
}

/** Gửi trạng thái vùng → bản nháp mới (draft_id, anh_xa mới). Lỗi → ném Error có thông điệp của máy chủ. */
export async function guiXacNhan(draftId: string, items: MucGui[], token: string | null): Promise<PrepareCoVung> {
  if (!DRAFT.test(draftId)) throw new Error("Bản nháp không hợp lệ");
  const res = await fetch(`/api/review/drafts/${draftId}/regions`, {
    method: "POST", headers: await authHeaders(token, { "Content-Type": "application/json" }),
    body: JSON.stringify({ vung: items }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Không lưu được xác nhận, vui lòng thử lại");
  return data as PrepareCoVung;
}
