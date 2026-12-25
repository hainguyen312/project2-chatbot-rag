/**
 * Dựng văn bản từ khai báo mẫu và giá trị trên thẻ, ngay trong trình duyệt. Bản xem trước và Word (bước 4) đọc chung danh sách khối này.
 * Giá trị chèn vào là chữ thuần: {…} hay HTML có trong giá trị không được diễn giải.
 */
import { chamNghin, dung, hieuLuc, kyLai, vietNgay, vietSo, type GiaTri, type MauVanBan, type TruongMau } from "@/lib/draft-form";
import { maskWith } from "@/lib/review-chat";

export type Khoi = { k: "muc" | "quoc_hieu" | "tieu_de" | "doan" | "ben" | "dieu" | "khoan" | "noi_ngay" | "ky"; chu: string; so?: string; id?: string; gon?: true };
/**
 * Dòng chấm để điền tay, dài theo loại ô (mỗi dấu … rộng 4,6 mm trên Word cỡ 13): căn cước đủ 12 số, mỗi số 6 mm; ô chữ như họ tên, địa chỉ
 * gần hết dòng 160 mm. `giua`: ô nằm giữa câu, phải chừa chỗ cho chữ còn lại.
 */
const SO_CHAM: Partial<Record<TruongMau["kieu"], number>> = { can_cuoc: 16, so_tai_khoan: 20, dien_thoai: 14, ngay: 8, nam: 6 };
export const cham = (kieu: TruongMau["kieu"], giua = false) => "…".repeat(kieu === "chu" ? (giua ? 20 : 28) : SO_CHAM[kieu] ?? 8);
/** Bản chữ thuần để gửi rà soát: đúng các dòng của bản xem trước, trừ dòng "Mẫu nháp". */
export const chuThuan = (khoi: Khoi[]) => khoi.filter((k) => k.k !== "muc").map((k) => (k.k === "khoan" ? khoanDu(k) : k.chu)).join("\n");
export type BanGui = {
  /** Văn bản gửi rà soát: mọi ô định danh đã là nhãn. */
  chu: string;
  /** Nhãn → giá trị thật. Chỉ ở trình duyệt. */
  anh_xa: Record<string, string>;
  /** Tên các ô định danh vẫn gửi nguyên chữ vì cần để rà soát (mục đích vay). */
  con_lai: string[];
};
/** Mỗi ô một nhãn riêng, kể cả khi hai ô cùng giá trị: hai bên trùng họ tên vẫn là hai bên khác nhau trong bản gửi. */
export function banGui(mau: MauVanBan, v: GiaTri): BanGui | undefined {
  // Có ô không rõ phải che hay không (vd backend cũ chưa trả hai khoá này) thì không có bản gửi, nút rà soát không hiện
  if (mau.truong.some((t) => t.dinh_danh !== false && !t.nhan_che)) return undefined;
  const { x, hien } = hieuLuc(mau, v), dem: Record<string, number> = {}, thay: Record<string, string> = {}, anh_xa: Record<string, string> = {};
  for (const t of hien) {
    if (!t.nhan_che || t.nhan_che === "quy_tac" || !x[t.id]) continue;
    dem[t.nhan_che] = (dem[t.nhan_che] ?? 0) + 1;
    thay[t.id] = `[${t.nhan_che}_${dem[t.nhan_che]}]`;
    anh_xa[thay[t.id]] = x[t.id];
  }
  const gui = hien.filter((t) => t.nhan_che === "quy_tac");
  for (const t of gui) if (x[t.id]) thay[t.id] = maskWith(x[t.id], anh_xa);       // "cho Lê Văn Cam sửa nhà"
  return { chu: chuThuan(dungVanBan(mau, v, thay)), anh_xa, con_lai: gui.map((t) => t.ten) };
}
// ── Phần được lưu vào tài khoản (03-thiet-ke.md mục 12) ─────────────────────
/** Ô định danh là của ai; null: ô không định danh; undefined: mẫu không nói rõ. Cùng luật với services/drafting/luu.py `chu_cua`. */
export function chuCua(mau: MauVanBan, t: TruongMau): string | null | undefined {
  if (t.dinh_danh === false) return t.kieu === "chu" ? undefined : null;       // chữ tự do có thể chứa tên người
  if (!t.dinh_danh || !t.ben === !t.cua) return undefined;
  const c = t.ben ?? t.cua!;
  return mau.vai_tro.some((r) => r.ma === c) || (!t.ben && c === "ca_hai") ? c : undefined;
}
/** Các ô được gửi đi khi lưu: ô đang hiện, của chính người dùng hoặc không định danh. undefined: không rõ vai hay không rõ ô nào của ai → không cho lưu. */
export function phanLuu(mau: MauVanBan, vaiTro: string | null, v: GiaTri): GiaTri | undefined {
  if (!mau.vai_tro.some((r) => r.ma === vaiTro) || mau.truong.some((t) => chuCua(mau, t) === undefined)) return undefined;
  const { x, hien } = hieuLuc(mau, v), ra: GiaTri = {};
  for (const t of hien) {
    const c = chuCua(mau, t), g = x[t.id];
    if (t.tinh || !g || (c !== null && c !== vaiTro)) continue;
    if (t.kieu === "phan_tram") { ra[t.id] = v[t.id].replace(/[^\d.,]/g, ""); ra[kyLai(t.id)] = v[kyLai(t.id)] === "thang" ? "thang" : "nam"; }
    else ra[t.id] = t.kieu === "tien" ? chamNghin(g) : t.kieu === "ngay" ? vietNgay(g) : g;
  }
  return ra;
}
/** Mở lại văn bản đã lưu: tên các ô không được lưu mà đang trống, để nhắc điền lại. */
export const oConThieu = (mau: MauVanBan, v: GiaTri, khongLuu: string[]): string[] => {
  const { x, hien } = hieuLuc(mau, v);
  return hien.filter((t) => khongLuu.includes(t.id) && !x[t.id]).map((t) => {
    const r = mau.vai_tro.find((b) => b.ma === t.ben);
    return r ? `${t.ten} (${r.ten})` : t.ten;
  });
};

/** Khối chữ ký tách làm hai: phần đầu (vai, lời dặn, câu xác nhận) và tên. Hai bên cùng một hàng tên thì tên luôn thẳng hàng. */
export const tachKy = (k: Khoi) => { const xs = k.chu.split("\n"); return { dau: xs.slice(0, -1), ten: xs.at(-1)! }; };
/** Chữ của một khoản kèm số, dùng cho cả xem trước và Word. */
export const khoanDu = (k: Khoi) => `${k.so}. ${k.chu}`;
/** Dòng nói mẫu chưa được duyệt, có trên thẻ, bản xem trước và mọi trang Word; mẫu đã duyệt thì không có. */
export const dongMuc = (muc: MauVanBan["muc"]) =>
  (muc === "da_duyet" ? null : `Mẫu ${muc === "nhap" ? "nháp" : "thử nghiệm"}, chưa được người có chuyên môn luật duyệt`);

const CS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"];
function baSo(n: number, du: boolean): string {
  const t = Math.floor(n / 100), c = Math.floor(n / 10) % 10, d = n % 10, ra: string[] = [];
  if (t || du) ra.push(CS[t], "trăm");
  if (c === 1) ra.push("mười"); else if (c > 1) ra.push(CS[c], "mươi"); else if (d && (t || du)) ra.push("linh");
  if (d) ra.push(d === 1 && c > 1 ? "mốt" : d === 5 && c > 0 ? "lăm" : CS[d]);
  return ra.join(" ");
}
/** 60000000 → "Sáu mươi triệu đồng". Tới dưới một triệu tỷ. */
export function bangChu(n: number): string {
  if (!Number.isSafeInteger(n) || n < 0 || n >= 1e15) return "";
  if (n === 0) return "Không đồng";
  const doc = (x: number, du: boolean): string => {
    const ra: string[] = [];
    let truoc = du;
    for (const [dv, ten] of [[1e6, "triệu"], [1e3, "nghìn"], [1, ""]] as const) {
      const p = Math.floor(x / dv) % 1000;
      if (p) ra.push(`${baSo(p, truoc)}${ten ? ` ${ten}` : ""}`);
      if (p) truoc = true;
    }
    return ra.join(" ");
  };
  const ty = Math.floor(n / 1e9), le = n % 1e9;
  const s = [ty ? `${doc(ty, false)} tỷ` : "", le ? doc(le, ty > 0) : ""].filter(Boolean).join(" ");
  return `${s[0].toUpperCase()}${s.slice(1)} đồng`;
}

function viet(t: TruongMau, g: string, dang: string, giua = false): string {
  if (t.kieu === "chon" && !t.in_ra) return t.lua_chon?.find((c) => c.ma === g)?.in_ra ?? cham("chu", giua);
  if (t.in_ra) return g ? t.in_ra.co.replace("{gia_tri}", () => g) : t.in_ra.trong;
  if (!g) return cham(t.kieu, giua);
  if (dang === "bang_chu") return bangChu(Number(g));
  if (t.kieu === "tien") return chamNghin(g);
  if (t.kieu === "phan_tram") return vietSo(Number(g));
  if (t.kieu === "ngay") return vietNgay(g);
  return g;
}

/** `thay`: chữ in ra thay cho giá trị của một số ô, dùng khi dựng bản gửi rà soát. */
export function dungVanBan(mau: MauVanBan, v: GiaTri, thay: Record<string, string> = {}): Khoi[] {
  const x = { ...hieuLuc(mau, v).x, ...thay };
  const o = new Map(mau.truong.map((t) => [t.id, t]));
  const soKhoan = new Map(mau.dieu_khoan.flatMap((d, i) => d.khoan.filter((k) => dung(k.khi, x)).map((k, j) => [k.id, `${i + 1}.${j + 1}`] as const)));
  const chen = (s: string) => s.replace(/\{khoan:([^{}]+)\}/g, (_, id: string) => soKhoan.get(id)!).replace(/\{([^{}|]+)(?:\|([^{}]+))?\}/g, (cho: string, id: string, dang: string | undefined, o1: number) =>
    viet(o.get(id)!, x[id] ?? "", dang ?? "", !["", "\n"].includes(s.charAt(o1 + cho.length))));
  const muc = dongMuc(mau.muc);
  const ra: Khoi[] = [
    ...(muc ? [{ k: "muc", chu: muc } as const] : []),
    ...(mau.van_ban.quoc_hieu ?? []).map((chu): Khoi => ({ k: "quoc_hieu", chu })),
    { k: "tieu_de", chu: mau.van_ban.tieu_de, ...(mau.van_ban.gon ? { gon: true as const } : {}) },
    ...(mau.van_ban.mo_dau ? [{ k: "doan", chu: chen(mau.van_ban.mo_dau) } as const] : []),
    ...(mau.van_ban.cac_ben ?? []).map((s): Khoi => ({ k: "doan", chu: chen(s) })),
  ];
  for (const r of mau.van_ban.cac_ben ? [] : mau.vai_tro) {
    ra.push({ k: "ben", chu: r.ten.toUpperCase() });
    for (const t of mau.truong) if (t.ben === r.ma) ra.push({ k: "doan", chu: `${t.ten}: ${viet(t, x[t.id] ?? "", "")}` });
  }
  if (mau.van_ban.sau_cac_ben) ra.push({ k: "doan", chu: mau.van_ban.sau_cac_ben });
  mau.dieu_khoan.forEach((d, i) => {
    ra.push({ k: "dieu", so: String(i + 1), chu: `Điều ${i + 1}. ${d.tieu_de}` });
    d.khoan.filter((k) => soKhoan.has(k.id)).forEach((k) => ra.push({ k: "khoan", so: soKhoan.get(k.id), id: k.id, chu: chen(k.noi_dung) }));
  });
  if (mau.van_ban.truoc_ky) ra.push({ k: "noi_ngay", chu: chen(mau.van_ban.truoc_ky) });
  for (const k of mau.van_ban.ky ?? []) {
    if (!dung(k.khi, x)) continue;
    const r = mau.vai_tro.find((b) => b.ma === k.ben)!, ten = mau.truong.find((t) => t.ben === k.ben && t.tu_bo_nho === "ho_ten");
    ra.push({ k: "ky", chu: [r.ten.toUpperCase(), "(Ký, ghi rõ họ tên)", ...(k.loi ? [k.loi] : []), (ten && x[ten.id]) || "…".repeat(9)].join("\n") });
  }
  for (const r of mau.van_ban.ky ? [] : mau.vai_tro) {
    const ten = mau.truong.find((t) => t.ben === r.ma && t.tu_bo_nho === "ho_ten");
    ra.push({ k: "ky", chu: `${r.ten.toUpperCase()}\n(Ký, ghi rõ họ tên)\nÔng/Bà ${ten && x[ten.id] ? x[ten.id] : "…".repeat(9)}` });
  }
  return ra;
}
/** Lời nhắc khi in và ký, theo cách chọn trên thẻ. undefined: mẫu không khai, dùng câu chung. */
export function cachIn(mau: MauVanBan, v: GiaTri): string[] | undefined {
  const { x } = hieuLuc(mau, v);
  return mau.van_ban.cach_in?.filter((c) => dung(c.khi, x)).map((c) => c.chu);
}
