import { conLaChu } from "@/lib/chu-phien";
import { xetChu, type XetChu } from "@/lib/draft-chu";

/**
 * Lõi của thẻ điền (docs/specs/drafting-v1/03-thiet-ke.md mục 4, 5, 8): ẩn/hiện ô, đọc và kiểm ô, điền sẵn, cất trong sessionStorage.
 * Giá trị chỉ ở trình duyệt. File này không gọi mạng, trừ readMemory() chỉ ĐỌC bộ nhớ của chính người dùng; không ghi log.
 */

/** Bốn phép, mọi vế nối bằng "và". */
export type Khi = { co?: string[]; trong?: string[]; bang?: Record<string, string>; khac?: Record<string, string> };
export type KieuTruong = "tien" | "phan_tram" | "thang" | "ngay" | "chu" | "chon" | "so" | "nam" | "can_cuoc" | "dien_thoai" | "so_tai_khoan";
export type TruongMau = {
  id: string; ten: string; kieu: KieuTruong; ben?: string; nhom?: string; bat_buoc?: boolean; khi?: Khi; goi_nhap?: string;
  in_ra?: { co: string; trong: string }; mac_dinh_gia_tri?: string; suy_tu?: Record<string, string>; sau_ngay?: string; tu_ngay?: string;
  tu_bo_nho?: "ho_ten" | "nam_sinh"; nhac_trong?: string; nhac_qua_khu?: string;
  /** `chan`: chọn thì không tạo được, hiện câu này. `in_ra`: chữ của lựa chọn khi in vào văn bản. */
  lua_chon?: { ma: string; ten: string; giai_thich?: string; nhac?: string; chan?: string; in_ra?: string; ngan?: string }[];
  tran?: { nguong: number; don_vi: string; can_cu: string };
  /** Ô định danh: loại nhãn trình duyệt thay vào trước khi gửi rà soát. "quy_tac": vẫn gửi nguyên chữ, chỉ máy chủ che theo quy tắc. */
  nhan_che?: string;
  dinh_danh?: boolean;
  /** Ô định danh ở phần chung là của bên nào; "ca_hai": có thể nhắc tới cả hai bên, không bao giờ lưu vào tài khoản. */
  cua?: string;
  /** Ô app tự tính, không nhập được: hiệu của hai ô tiền đứng trước. */
  tinh?: { hieu: [string, string] };
  /** Lớn hơn ô này thì chặn. */
  khong_qua?: string;
  chi_nhan_ngay?: "da_qua" | "tu_hom_nay";
  toi_thieu?: number;
  toi_da?: number;
  /** Ngày không quá số tháng này kể từ hôm nay. */
  trong_thang?: number;
  /** Ô chữ tự do: cụm từ chặn hoặc nhắc. */
  xet_chu?: XetChu;
  /** Câu nhắc riêng khi có thể chưa đủ 18 tuổi. */
  nhac_chua_18?: string;
  /** Câu chặn khi theo năm sinh thì chắc chắn chưa đủ 15 tuổi. */
  chan_chua_15?: string;
  /** Dòng phụ dưới ô chữ. */
  giai_thich?: string;
  nhac_khi?: { chu: string; truoc_ngay?: string; tu_moc?: string; qua_nam?: { so: number; den: string }; lai_vuot?: { goc: string; tu: string; den: string; nguong: number } }[];
};
export type MauVanBan = {
  ma: string; ten: string; phien_ban: number; muc: "nhap" | "thu_nghiem" | "da_duyet";
  vai_tro: { ma: string; ten: string }[]; ghi_chu_the: string[]; truong: TruongMau[];
  van_ban: {
    quoc_hieu?: string[]; tieu_de: string; mo_dau?: string; sau_cac_ben?: string;
    /** In gọn trong một trang. */
    gon?: boolean;
    /** Các dòng thay cho phần thông tin hai bên dựng sẵn. */
    cac_ben?: string[]; truoc_ky?: string;
    /** Ai ký; không khai thì mọi bên cùng ký. `loi`: câu người đó xác nhận, đứng trên chữ ký. */
    ky?: { ben: string; khi?: Khi; loi?: string }[];
    /** Lời nhắc cạnh nút Tải Word, không in ra giấy. */
    cach_in?: { chu: string; khi?: Khi }[];
  };
  /** Mã loại bên bộ rà soát; không có thì không hiện nút [Rà soát bản này] */
  ra_soat?: string | null;
  dieu_khoan: { tieu_de: string; khoan: { id: string; khi?: Khi; noi_dung: string }[] }[];
};

/** Giá trị đúng như người dùng gõ (tiền đã chấm nhóm nghìn). Lãi nhập theo tháng: `<id>:ky` = "thang". */
export type GiaTri = Record<string, string>;
export type Nguon = "tin_nhan" | "bo_nho" | "goi_y" | "tep";
export const NHAN_NGUON: Record<Nguon, string> = { tin_nhan: "Từ tin nhắn của bạn", bo_nho: "Từ bộ nhớ", goi_y: "Gợi ý", tep: "Lấy từ file" };
/** `nguon`: ô điền sẵn và chưa ai sửa. Ô không có nguồn mà có giá trị là do người dùng nhập. */
export type BanDien = { v: GiaTri; nguon: Record<string, Nguon>; vai_tro: string | null };
export const VAI_TRO = "vai_tro";
export const kyLai = (id: string) => `${id}:ky`;

// ── Đọc giá trị ──────────────────────────────────────────────────────────────
const so = (s: string) => s.replace(/[\s.]/g, "");
export const chamNghin = (s: string) => so(s).replace(/^0+(?=\d)/, "").replace(/\B(?=(\d{3})+$)/g, ".");
const phanTram = (s: string): number | null => (/^\d{1,4}([.,]\d{1,4})?$/.test(s.trim()) ? Number(s.trim().replace(",", ".")) : null);
const tron = (x: number) => Math.round(x * 1e6) / 1e6;
export const vietSo = (x: number) => String(tron(x)).replace(".", ",");
function ngayDung(s: string): boolean {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s);
  if (!m || Number(m[1]) < 1900 || Number(m[1]) > 2200) return false;
  const d = new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3])));
  return d.toISOString().slice(0, 10) === s;
}
export const vietNgay = (s: string) => s.split("-").reverse().join("/");
/** "5/1/2027", "05-01-2027" hoặc dạng chuẩn "2027-01-05" → "2027-01-05"; không phải ngày có thật thì null. */
export function ngayISO(s: string): string | null {
  const m = /^(\d{1,2})[/.\-\s](\d{1,2})[/.\-\s](\d{4})$/.exec(s.trim());
  const iso = m ? `${m[3]}-${m[2].padStart(2, "0")}-${m[1].padStart(2, "0")}` : s.trim();
  return ngayDung(iso) ? iso : null;
}
/** Tự thêm dấu gạch khi gõ tới: "2012" → "20/12/". Đang xoá thì để yên. */
export function goNgay(s: string, truoc: string): string {
  if (s.length < truoc.length) return s;
  const m = /^(\d{2})\/?(\d{0,2})\/?(\d{0,4})$/.exec(s);
  if (!m || /^\d\d\/\d\//.test(s)) return s;
  return `${m[1]}/${m[2]}${m[2].length === 2 ? `/${m[3]}` : ""}`;
}
export function homNay(d = new Date()): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

/** Ngày tương ứng sau `n` tháng; tháng không có ngày đó thì lấy ngày cuối tháng (Điều 148 khoản 3 Bộ luật Dân sự). */
export function congThang(s: string, n: number): string {
  const [y, m, d] = s.split("-").map(Number), t = m - 1 + n;
  const cuoi = new Date(Date.UTC(y, t + 1, 0)).getUTCDate();
  return new Date(Date.UTC(y, t, Math.min(d, cuoi))).toISOString().slice(0, 10);
}

/** Giá trị gõ → dạng chuẩn để tính và in; null: không đọc được. */
export function doc(t: TruongMau, v: GiaTri): string | null {
  // Ký tự điều khiển (dán từ nơi khác) làm hỏng file Word: bỏ
  const s = (v[t.id] ?? "").replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\uFFFE\uFFFF]/g, "").trim();
  if (!s) return "";
  switch (t.kieu) {
    case "tien": return /^\d{1,15}$/.test(so(s)) && Number(so(s)) > 0 ? String(Number(so(s))) : null;
    case "phan_tram": {
      const x = phanTram(s);
      return x === null || x <= 0 ? null : String(tron(v[kyLai(t.id)] === "thang" ? x * 12 : x));
    }
    case "thang": case "so": return /^\d{1,4}$/.test(s) && Number(s) >= 1 ? String(Number(s)) : null;
    case "ngay": return ngayISO(s);
    case "nam": return /^(19|20)\d{2}$/.test(s) ? s : null;
    case "can_cuoc": return /^\d{12}$/.test(so(s)) ? so(s) : null;
    case "dien_thoai": return /^0\d{9}$/.test(so(s)) ? so(s) : null;
    case "so_tai_khoan": return /^\d{4,24}$/.test(so(s)) ? so(s) : null;
    case "chon": return t.lua_chon?.some((c) => c.ma === s) ? s : null;
    default: return s.replace(/\s+/g, " ");
  }
}

// ── Ẩn/hiện ──────────────────────────────────────────────────────────────────
export function dung(khi: Khi | undefined, x: GiaTri): boolean {
  if (!khi) return true;
  return (khi.co ?? []).every((k) => !!x[k]) && (khi.trong ?? []).every((k) => !x[k])
    && Object.entries(khi.bang ?? {}).every(([k, m]) => x[k] === m) && Object.entries(khi.khac ?? {}).every(([k, m]) => x[k] !== m);
}

/** Giá trị ô tự tính; null khi chưa đủ số hoặc ra số âm. */
export function tinhRa(t: TruongMau, x: GiaTri): number | null {
  const [a, b] = t.tinh!.hieu.map((k) => x[k]);
  return a && b && Number(a) >= Number(b) ? Number(a) - Number(b) : null;
}

/** Giá trị chuẩn của các ô đang hiện; ô ẩn hoặc sai coi như trống. `khi` chỉ dựa vào ô đứng trước nên đi một lượt là đủ. */
export function hieuLuc(mau: MauVanBan, v: GiaTri): { x: GiaTri; hien: TruongMau[] } {
  const x: GiaTri = {}, hien: TruongMau[] = [];
  for (const t of mau.truong) {
    if (!dung(t.khi, x)) continue;
    hien.push(t);
    x[t.id] = t.tinh ? String(tinhRa(t, x) || "") : doc(t, v) ?? "";      // ô tự tính ra 0 thì coi như trống: "chưa trả"
  }
  return { x, hien };
}

// ── Kiểm ─────────────────────────────────────────────────────────────────────
const SAI: Partial<Record<KieuTruong, string>> = {
  tien: "Nhập số tiền lớn hơn 0, chỉ gồm chữ số.", phan_tram: "Nhập một số lớn hơn 0, ví dụ 12 hoặc 1,5.",
  thang: "Nhập số tháng nguyên, từ 1 trở lên.", so: "Nhập số nguyên, từ 1 trở lên.", ngay: "Nhập ngày theo dạng ngày/tháng/năm, ví dụ 05/01/2027.",
  nam: "Nhập năm sinh gồm 4 chữ số.", can_cuoc: "Số căn cước phải đủ 12 chữ số. Chưa có thì để trống.",
  dien_thoai: "Số điện thoại gồm 10 chữ số, bắt đầu bằng 0.", so_tai_khoan: "Số tài khoản chỉ gồm chữ số.",
};

export type KetQuaKiem = {
  /** Ô có giá trị nhưng sai: không cho tạo. */
  loi: Record<string, string>;
  /** Ô bắt buộc còn trống, theo thứ tự trên thẻ (kể cả vai trò). */
  thieu: string[];
  /** Nhắc, vẫn cho đi tiếp. */
  nhac: Record<string, string>;
};

function nhacKhi(t: TruongMau, x: GiaTri): string[] {
  const g = x[t.id];
  return (t.nhac_khi ?? []).filter((n) => {
    if (n.truoc_ngay) return g < n.truoc_ngay;
    if (n.tu_moc) return g >= n.tu_moc;
    if (n.qua_nam) return !!x[n.qua_nam.den] && congThang(g, n.qua_nam.so * 12) < x[n.qua_nam.den];
    const l = n.lai_vuot;
    if (!l || !x[l.goc] || !x[l.tu] || !x[l.den]) return false;
    const ngay = (Date.parse(x[l.den]) - Date.parse(x[l.tu])) / 864e5;
    return Number(g) > (Number(x[l.goc]) * l.nguong * ngay) / 36500;
  }).map((n) => n.chu);
}

export function kiem(mau: MauVanBan, b: BanDien, nay: string): KetQuaKiem {
  const { x, hien } = hieuLuc(mau, b.v);
  const kq: KetQuaKiem = { loi: {}, thieu: mau.vai_tro.some((r) => r.ma === b.vai_tro) ? [] : [VAI_TRO], nhac: {} };
  for (const t of hien) {
    if (t.tinh) continue;
    const co = !!(b.v[t.id] ?? "").trim(), g = x[t.id];
    if (!co) {
      if (t.bat_buoc) kq.thieu.push(t.id);
      else if (t.nhac_trong) kq.nhac[t.id] = t.nhac_trong;
      continue;
    }
    if (!g) { kq.loi[t.id] = SAI[t.kieu] ?? "Giá trị này không hợp lệ."; continue; }
    if (t.tran && Number(g) > t.tran.nguong) {
      kq.loi[t.id] = `Lãi suất ${vietSo(Number(g))}%/năm vượt mức trần ${vietSo(t.tran.nguong)}${t.tran.don_vi} (${t.tran.can_cu}). Phần vượt quá không có hiệu lực.`;
      continue;
    }
    if (t.trong_thang && g > congThang(nay, t.trong_thang)) { kq.loi[t.id] = `${t.ten} không được quá ngày ${vietNgay(congThang(nay, t.trong_thang))}, tức ${t.trong_thang} tháng kể từ hôm nay.`; continue; }
    if (t.toi_da && Number(g) > t.toi_da) { kq.loi[t.id] = `${t.ten} không được quá ${t.toi_da}.`; continue; }
    const xet = t.xet_chu ? xetChu(t.xet_chu, g) : {};
    if (xet.chan) { kq.loi[t.id] = xet.chan; continue; }
    if (xet.nhac) kq.nhac[t.id] = xet.nhac;
    const moc = t.sau_ngay ? mau.truong.find((o) => o.id === t.sau_ngay) : undefined;
    if (moc && x[moc.id] && g <= x[moc.id]) { kq.loi[t.id] = `${t.ten} phải sau ${moc.ten.toLowerCase()} (${vietNgay(x[moc.id])}).`; continue; }
    if (t.chi_nhan_ngay === "da_qua" && g > nay) { kq.loi[t.id] = `${t.ten} không thể ở tương lai.`; continue; }
    if (t.chi_nhan_ngay === "tu_hom_nay" && g < nay) { kq.loi[t.id] = `${t.ten} không được lùi về trước hôm nay (${vietNgay(nay)}).`; continue; }
    if (t.toi_thieu && Number(g) < t.toi_thieu) { kq.loi[t.id] = `${t.ten} phải từ ${t.toi_thieu} trở lên.`; continue; }
    const tran = t.khong_qua ? mau.truong.find((o) => o.id === t.khong_qua) : undefined;
    if (tran && x[tran.id] && Number(g) > Number(x[tran.id])) {
      kq.loi[t.id] = `${t.ten} không được lớn hơn ${tran.ten.toLowerCase()} (${chamNghin(x[tran.id])} đồng).`;
      continue;
    }
    if (t.kieu === "nam" && Number(g) > Number(nay.slice(0, 4))) { kq.loi[t.id] = "Năm sinh không thể ở tương lai."; continue; }
    // Hiệu hai năm là tuổi cao nhất có thể đạt trong năm nay: dưới 15 thì chắc chắn chưa đủ; đúng 15 thì còn tuỳ ngày sinh, chỉ nhắc
    if (t.chan_chua_15 && Number(nay.slice(0, 4)) - Number(g) < 15) { kq.loi[t.id] = t.chan_chua_15; continue; }
    if (t.kieu === "nam" && Number(nay.slice(0, 4)) - Number(g) <= 18)
      kq.nhac[t.id] = t.nhac_chua_18 ?? "Người này có thể chưa đủ 18 tuổi. Cần xem họ có được tự ký hợp đồng không.";
    if (t.nhac_qua_khu && g < nay) kq.nhac[t.id] = t.nhac_qua_khu;
    const c = t.lua_chon?.find((o) => o.ma === g);
    if (c?.chan) { kq.loi[t.id] = c.chan; continue; }
    if (c?.nhac) kq.nhac[t.id] = c.nhac;
    const them = nhacKhi(t, x);
    if (them.length) kq.nhac[t.id] = [kq.nhac[t.id], ...them].filter(Boolean).join(" ");
  }
  return kq;
}
/** Khoảng ngày ô này nhận, để lịch làm mờ ngày ngoài khoảng. Cùng luật với kiem(). */
export type GioiHan = { tu?: string; den?: string };
export function gioiHanNgay(t: TruongMau, x: GiaTri, nay: string): GioiHan {
  const sau = t.sau_ngay && x[t.sau_ngay] ? new Date(Date.parse(x[t.sau_ngay]) + 864e5).toISOString().slice(0, 10) : "";
  const tu = [sau, t.chi_nhan_ngay === "tu_hom_nay" ? nay : ""].sort().at(-1), den = [t.chi_nhan_ngay === "da_qua" ? nay : "", t.trong_thang ? congThang(nay, t.trong_thang) : ""].filter(Boolean).sort()[0];
  return { ...(tu ? { tu } : {}), ...(den ? { den } : {}) };
}
export const conThieu = (k: KetQuaKiem) => k.thieu.length + Object.keys(k.loi).length;

/** Ô đầu tiên cần sửa khi bấm tạo, theo thứ tự trên thẻ. */
export function oDauTien(mau: MauVanBan, k: KetQuaKiem): string | null {
  return [VAI_TRO, ...mau.truong.map((t) => t.id)].find((id) => k.thieu.includes(id) || id in k.loi) ?? null;
}

// ── Điền sẵn: gõ tay > tin nhắn > bộ nhớ > gợi ý của mẫu ────────────────────
export const vietVao = (t: TruongMau, g: string) => (t.kieu === "tien" ? chamNghin(g) : t.kieu === "phan_tram" ? g.replace(".", ",") : t.kieu === "ngay" ? vietNgay(g) : g);

export function dienSan(mau: MauVanBan, goiY: Record<string, string>, b: BanDien, nay: string): BanDien {
  const v = { ...b.v }, nguon = { ...b.nguon };
  const dat = (id: string, g: string, n: Nguon) => {
    if (v[id] !== undefined) return;                       // có rồi, hoặc người dùng đã xoá trống
    v[id] = g; nguon[id] = n;
  };
  // Ô tự tính không nhận số từ tin nhắn. Tin nhắn có số đã trả ("nợ 50 triệu, trả được 10 triệu") thì "nợ" có thể là số ban đầu:
  // chỉ điền số còn lại khi ba con số khớp nhau, không khớp thì để trống. Số vay ban đầu đi với "vay" nên vẫn điền.
  const boQua = new Set(mau.truong.flatMap((t) => {
    if (!t.tinh) return [];
    const [dau, con] = t.tinh.hieu, tra = goiY[t.id];
    return tra && Number(goiY[dau]) - Number(goiY[con]) !== Number(tra) ? [t.id, con] : [t.id];
  }));
  for (const t of mau.truong) if (goiY[t.id] && !boQua.has(t.id)) dat(t.id, vietVao(t, goiY[t.id]), "tin_nhan");
  for (const t of mau.truong) for (const [k, ma] of Object.entries(t.suy_tu ?? {})) if (goiY[k]) dat(t.id, ma, "tin_nhan");
  for (const t of mau.truong) if (t.mac_dinh_gia_tri) dat(t.id, t.mac_dinh_gia_tri === "hom_nay" ? vietNgay(nay) : t.mac_dinh_gia_tri, "goi_y");
  return { ...b, v, nguon };
}

export type BoNho = { ho_ten?: string; nam_sinh?: string; hai_nam_sinh?: boolean };
export const HAI_NAM_SINH = "Bộ nhớ có hai năm sinh, hãy nhập theo giấy tờ.";

/** Đọc bằng code, chỉ câu nói về chính người dùng. */
export function docBoNho(facts: string[]): BoNho {
  const kq: BoNho = {}, nam = new Set<string>(), ten = new Set<string>();
  for (const f of facts.map((s) => s.normalize("NFC").trim())) {
    if (/^Người dùng sinh /.test(f)) for (const y of f.match(/\b(?:19|20)\d{2}\b/g) ?? []) nam.add(y);
    const m = /^Người dùng (?:có )?(?:họ )?tên (?:là )?((?:\p{Lu}\p{Ll}*)(?: \p{Lu}\p{Ll}*){1,5})\.?$/u.exec(f);
    if (m) ten.add(m[1]);
  }
  if (nam.size === 1) kq.nam_sinh = [...nam][0];
  if (nam.size > 1) kq.hai_nam_sinh = true;
  if (ten.size === 1) kq.ho_ten = [...ten][0];
  return kq;
}

/** Chỉ điền cho bên của người dùng. Đổi vai trò thì gỡ ô bộ nhớ ở bên cũ; ô người dùng đã sửa giữ nguyên. */
export function dienBoNho(mau: MauVanBan, nho: BoNho, b: BanDien): BanDien {
  const v = { ...b.v }, nguon = { ...b.nguon };
  for (const t of mau.truong) {
    if (!t.tu_bo_nho) continue;
    if (nguon[t.id] === "bo_nho" && t.ben !== b.vai_tro) { delete v[t.id]; delete nguon[t.id]; }
    const g = nho[t.tu_bo_nho];
    if (g && t.ben === b.vai_tro && v[t.id] === undefined) { v[t.id] = g; nguon[t.id] = "bo_nho"; }
  }
  return { ...b, v, nguon };
}

/** Tắt bộ nhớ, lỗi hoặc không có dịch vụ → không đọc, không điền. */
export async function readMemory(uid: string, token: string | null): Promise<BoNho> {
  try {
    const headers: Record<string, string> = token ? { Authorization: `Bearer ${token}` } : {};
    const goc = `/api/memory/${encodeURIComponent(uid)}`;
    const cd = await fetch(`${goc}/settings`, { headers });
    const mode = cd.ok ? ((await cd.json()) as { mode?: string }).mode : undefined;
    if (mode !== "no_sensitive" && mode !== "full") return {};
    const r = await fetch(goc, { headers });
    if (!r.ok) return {};
    const d = (await r.json()) as { memories?: { fact?: string }[] };
    return docBoNho((d.memories ?? []).map((m) => m.fact ?? ""));
  } catch {
    return {};
  }
}

// ── Cất trong thẻ trình duyệt ────────────────────────────────────────────────
const TIEN_TO = "draft:";
const khoa = (uid: string, id: string) => `${TIEN_TO}${uid}:${id}`;
const kho = (): Storage | null => {
  try { return typeof window === "undefined" ? null : window.sessionStorage; } catch { return null; }
};
/** Bản điền từ file người dùng gửi (lib/nhap-tep.ts). Đoạn trích có thông tin thật nên chỉ nằm cùng chỗ với giá trị các ô, và mất khi tạo xong. */
export type TepNguon = {
  draft_id: string; scan: boolean; trich: Record<string, string>; /** Ô → tên ảnh trên máy chủ, chỉ có ở bản scan. */ anh: Record<string, string>;
  /** Ô nằm ở chỗ chữ viết tay chưa xác nhận. */ chua_xn: string[]; /** Ô của bản scan người dùng đã đối chiếu. */ da_xem: string[];
  canh_bao: string[]; /** Điều khoản trong file mà mẫu không có, nguyên văn. */ dieu_khoan: { nhan: string; chu: string }[];
};
/** Ô đang hiện, lấy từ bản scan, chưa ai xác nhận hay sửa: còn ô như vậy thì chưa tạo được văn bản. Sửa ô thì `nguon` mất nên ô tự ra khỏi danh sách. */
export function canDoiChieu(b: BanCat, hien: TruongMau[]): string[] {
  return b.tep?.scan ? hien.filter((t) => b.nguon[t.id] === "tep" && !!b.v[t.id] && !b.tep!.da_xem.includes(t.id)).map((t) => t.id) : [];
}
/** `tu_ban`: đang sửa từ phiên bản nào của văn bản đã tạo. */
export type BanCat = BanDien & { goi_y?: Record<string, string>; tu_ban?: number; /** Mở từ file đã tải: hiện ngay ô sai hoặc còn thiếu. */ tu_tep?: true; tep?: TepNguon };
/** Mã các thẻ đang có bản điền dở của `uid` trong thẻ trình duyệt này. */
export function moiBan(uid: string): string[] {
  const dau = khoa(uid, "");
  try { return Object.keys(kho() ?? {}).filter((k) => k.startsWith(dau)).map((k) => k.slice(dau.length)); } catch { return []; }
}

export function docBan(uid: string, id: string): BanCat | null {
  try {
    const b = JSON.parse(kho()?.getItem(khoa(uid, id)) ?? "null") as BanCat | null;
    return b && typeof b.v === "object" && b.v && typeof b.nguon === "object" && b.nguon ? b : null;
  } catch { return null; }
}
export function catBan(uid: string, id: string, b: BanCat): void {
  if (!conLaChu(uid)) return;                               // đã đăng xuất trong lúc chờ
  try { kho()?.setItem(khoa(uid, id), JSON.stringify(b)); } catch { /* bộ nhớ trình duyệt đầy hoặc bị chặn: bản đang điền vẫn còn trên màn hình */ }
  ngheCat.forEach((f) => f());
}
const ngheCat = new Set<() => void>();
/** Báo mỗi khi bản đang điền đổi, kể cả gõ tay trên thẻ. */
export const theoDoiCat = (f: () => void) => { ngheCat.add(f); return () => { ngheCat.delete(f); }; };
export const viTriBan = (uid: string, id: string): string | null => { try { return kho()?.getItem(khoa(uid, id)) ?? null; } catch { return null; } };
const ngheBan = new Set<() => void>();
/** Báo khi bản đang điền được sửa từ ngoài thẻ (sửa bằng lời), để thẻ đọc lại. */
export const theoDoiBan = (f: () => void) => { ngheBan.add(f); return () => { ngheBan.delete(f); }; };
/** Sửa bản đang điền từ ngoài thẻ. false: thẻ đã đóng hoặc trình duyệt không cất được, chưa đổi gì. */
export function suaBan(uid: string, id: string, f: (b: BanCat) => BanCat): boolean {
  const cu = docBan(uid, id);
  if (!cu || !conLaChu(uid)) return false;
  try { kho()?.setItem(khoa(uid, id), JSON.stringify(f(cu))); } catch { return false; }
  ngheBan.forEach((g) => g());
  ngheCat.forEach((g) => g());
  return true;
}
export function xoaBan(uid: string, id: string): void {
  try { kho()?.removeItem(khoa(uid, id)); } catch { /* như trên */ }
  ngheCat.forEach((f) => f());
}
/** Người dùng đã tự nhập ô nào chưa (không tính ô điền sẵn). Ô lấy từ file họ gửi thì tính: bỏ đi là phải gửi lại file. */
export function daNhap(uid: string, id: string): boolean {
  const b = docBan(uid, id);
  return !!b && Object.entries(b.v).some(([k, g]) => !!g && !k.includes(":") && (!b.nguon[k] || b.nguon[k] === "tep"));
}
/** Đăng xuất (uid null) hoặc đổi tài khoản: xoá bản nháp không thuộc `uid`, để người dùng sau không thấy. */
export function donBanNhap(uid: string | null): void {
  const s = kho();
  if (!s) return;
  try {
    for (const k of Object.keys(s))
      if ((k.startsWith(TIEN_TO) || k.startsWith("draft-doc:")) && !(uid && k.split(":")[1] === uid)) s.removeItem(k);
  } catch { /* như trên */ }
}
