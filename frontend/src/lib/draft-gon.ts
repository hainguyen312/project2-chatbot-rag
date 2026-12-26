/** Thẻ điền gọn (docs/specs/drafting-v1/03-thiet-ke.md mục 4): ô nào được gập, ô nào xếp nửa hàng. Một quy tắc cho mọi loại, chỉ dựa vào khai báo của ô. */
import type { TruongMau } from "@/lib/draft-form";

/**
 * Ô được gập khi đang trống. Không bao giờ gập ô mà để trống là văn bản tự ghi thay hoặc cần lời nhắc, ô có kiểm tuổi, ô tiền, ngày, số giấy tờ,
 * tài khoản, ngân hàng, địa chỉ của một bên, nơi ký, ô chọn.
 */
export function gapDuoc(t: TruongMau): boolean {
  if (t.bat_buoc || t.tinh || t.nhac_trong || t.in_ra || t.chan_chua_15 || t.nhac_chua_18) return false;
  if (["tien", "phan_tram", "ngay", "chon", "can_cuoc", "so_tai_khoan"].includes(t.kieu)) return false;
  return !(t.nhan_che === "NGAN_HANG" || t.nhan_che === "NOI_KY" || (t.nhan_che === "DIA_CHI" && t.ben));
}

/** Các lựa chọn ngắn, không có giải thích, nằm vừa trong nửa hàng. */
const chonNgan = (t: TruongMau) => t.lua_chon!.every((c) => !c.giai_thich) && t.lua_chon!.reduce((n, c) => n + c.ten.length + 6, 0) <= 44;
/** Ô nằm được trong nửa hàng: mọi ô trừ ô chọn dài và ô mô tả bắt buộc. */
function nuaDuoc(t: TruongMau): boolean {
  if (t.kieu === "chon") return chonNgan(t);
  return t.kieu !== "chu" || !t.bat_buoc || !!t.tu_bo_nho || t.nhan_che === "BIEN_SO";
}
/** Mã các ô chiếm cả hàng. Giữ nguyên thứ tự ô (thứ tự phím Tab); ô lẻ không có ô kế bên thì giãn ra cả hàng. */
export function caHang(o: TruongMau[]): Set<string> {
  const ra = new Set<string>();
  for (let i = 0; i < o.length; i++) {
    if (nuaDuoc(o[i]) && o[i + 1] && nuaDuoc(o[i + 1])) i++;
    else ra.add(o[i].id);
  }
  return ra;
}
