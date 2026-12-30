/**
 * File không do VNLaw tạo → bảng soạn thảo (docs/specs/drafting-v1/10-sua-file-tai-len.md phần B, cờ DRAFTING_IMPORT ở máy chủ). File được gửi lên máy chủ
 * để đọc và che; máy chủ trả giá trị còn nhãn che, giá trị thật ghép ở đây bằng `anh_xa`. Không ghi log: lỗi có thể kèm nội dung.
 */
import { doc, kyLai, vietVao, type BanCat, type GiaTri, type MauVanBan, type TepNguon } from "@/lib/draft-form";
import type { LayToken } from "@/lib/draft-luu";
import type { PrepareCoVung } from "@/lib/handwriting";
import { unmaskText } from "@/lib/review-v2";

export const GHI_RO = "File được gửi lên máy chủ để đọc. Tên, số giấy tờ và thông tin cá nhân nhận ra được sẽ được che trước khi đưa vào mô hình AI.";
export const THEO_MAU = "Văn bản mới được soạn theo mẫu VNLaw, không phải bản sửa trực tiếp của file gốc.";
const LOI = "Chưa đọc được file lúc này, bạn thử lại sau.";

type OTep = { v: string; trich: string; anh?: boolean };
type Chung = { draft_id: string; warnings: string[]; anh_xa: Record<string, string>; cac_loai: { ma: string; ten: string }[] };
export type Vai = { ma: string; ten: string; tien_to: string };
export type KetQuaTep = Chung & (
  | ({ buoc: "vung" } & PrepareCoVung)
  | { buoc: "chon_loai" }
  | { buoc: "chua_ho_tro"; ten: string; ra_soat: boolean; /** Lý do là một bên không phải cá nhân ("công ty"…); `ten` khi đó là loại văn bản, rỗng là chưa chắc loại. */ to_chuc?: string | null }
  | { buoc: "xong"; scan: boolean; loai: string; ten: string; o: Record<string, OTep>; ben: { o: Record<string, OTep> }[]; vai: Vai[]; chua_xac_nhan: string[]; dieu_khoan: { nhan: string; chu: string }[] });
export type TepXong = Extract<KetQuaTep, { buoc: "xong" }>;
export class LoiNhap extends Error {}

/** Câu báo chưa sửa được file: nêu đúng lý do, chỉ mời rà soát khi loại đó rà soát được. */
export function cauChuaHoTro(kq: Extract<KetQuaTep, { buoc: "chua_ho_tro" }>): string {
  const moi = kq.ra_soat ? " Bạn có muốn rà soát" : "";
  if (kq.to_chuc) return `${kq.ten ? `Đây có vẻ là ${kq.ten} có` : "Văn bản này có"} một bên là ${kq.to_chuc}. Hệ thống mới hỗ trợ soạn và sửa văn bản giữa hai cá nhân.${moi && `${moi} hợp đồng này không?`}`;
  return `Hệ thống chưa hỗ trợ sửa ${kq.ten}. Hiện hỗ trợ: ${kq.cac_loai.map((l) => l.ten).join(", ")}.${moi && `${moi} không?`}`;
}

/** `anhXa`: bảng nhãn của bước trước, vì máy chủ không giữ và không gửi lại khi tiếp tục từ bản nháp. */
export async function guiTep(token: LayToken, gui: { file: File } | { draft_id: string; loai?: string }, anhXa: Record<string, string> = {}): Promise<KetQuaTep> {
  const fd = new FormData();
  if ("file" in gui) fd.append("file", gui.file);
  else { fd.append("draft_id", gui.draft_id); if (gui.loai) fd.append("loai", gui.loai); }
  let res: Response, d: Partial<KetQuaTep> & { detail?: unknown };
  try {
    const t = await token();
    res = await fetch("/api/drafting/import", { method: "POST", body: fd, headers: t ? { Authorization: `Bearer ${t}` } : {} });
    d = await res.json();
  } catch { throw new LoiNhap("Mất kết nối khi đọc file, bạn thử lại nhé."); }
  if (!res.ok || !["vung", "chon_loai", "chua_ho_tro", "xong"].includes(d.buoc ?? "")) throw new LoiNhap(!res.ok && typeof d.detail === "string" ? d.detail : LOI);
  return { ...d, warnings: d.warnings ?? [], cac_loai: d.cac_loai ?? [], anh_xa: d.anh_xa ?? anhXa } as KetQuaTep;
}

/** Bộ che đọc sót phần đầu của tên ("Văn An" thay cho "Nguyễn Văn An"): để trống còn hơn in thiếu họ. */
const TEN_CUT = /^(?:thị(?!\p{L})|văn \p{L}+$)/iu;

/**
 * Giá trị máy chủ trả về → bản đang điền. Mỗi giá trị qua đúng phần kiểm dạng của ô, sai thì để trống. Ô không có trong file cũng để trống, kể cả ô mẫu
 * thường tự gợi ý, để không lẫn với điều file đã ghi. `vai`: người thứ nhất, thứ hai trong file là bên nào; null là chưa chắc, để trống cả hai.
 */
export function ghepTuFile(mau: MauVanBan, kq: TepXong, vai: [string, string] | null): BanCat {
  const that = (s: string) => unmaskText(s, kq.anh_xa), v: GiaTri = {}, nguon: BanCat["nguon"] = {};
  const tep: TepNguon = { draft_id: kq.draft_id, scan: kq.scan, trich: {}, anh: {}, chua_xn: kq.chua_xac_nhan, da_xem: [], canh_bao: kq.warnings, dieu_khoan: kq.dieu_khoan.map((d) => ({ nhan: d.nhan, chu: that(d.chu) })) };
  const co = new Map(Object.entries(kq.o).map(([id, o]) => [id, { o, anh: id }]));
  if (vai) kq.ben.forEach((b, i) => {
    const tt = kq.vai.find((x) => x.ma === vai[i])?.tien_to;
    if (tt) for (const [k, o] of Object.entries(b.o)) co.set(`${tt}${k}`, { o, anh: `b${i}_${k}` });
  });
  for (const t of mau.truong) {
    if (t.tinh) continue;
    v[t.id] = "";
    const x = co.get(t.id), g = x && that(x.o.v);
    if (!x || !g || /\[[A-Z_]+_\d+\]/.test(g) || (t.id.endsWith("ho_ten") && TEN_CUT.test(g.trim()))) continue;
    const chuan = doc(t, { [t.id]: g, [kyLai(t.id)]: "nam" });
    if (!chuan) continue;
    v[t.id] = vietVao(t, chuan); nguon[t.id] = "tep"; tep.trich[t.id] = that(x.o.trich);
    if (x.o.anh) tep.anh[t.id] = x.anh;
  }
  return { v, nguon, vai_tro: null, tep };
}

/** Ảnh trang gốc quanh một ô của bản scan; null khi đã hết hạn hoặc không tải được. */
export async function anhO(token: LayToken, draftId: string, o: string): Promise<string | null> {
  try {
    const t = await token(), res = await fetch(`/api/drafting/import/${draftId}/${o}`, { headers: t ? { Authorization: `Bearer ${t}` } : {}, cache: "no-store" });
    return res.ok ? URL.createObjectURL(await res.blob()) : null;
  } catch { return null; }
}
