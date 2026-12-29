/**
 * Mở lại văn bản từ file Word đã tải (docs/specs/drafting-v1/03-thiet-ke.md mục 13). File mang kèm giá trị các ô trong thuộc tính riêng của
 * tài liệu: không hiện khi đọc hay in, Word giữ lại khi lưu. Mọi việc ở đây chạy trong trình duyệt: không gọi mạng, không ghi log.
 * Vân tay chỉ để nhận ra file hỏng hoặc bị sửa, không phải chữ ký: giá trị đọc ra vẫn phải qua phần kiểm ô như khi gõ tay.
 */
import { banGui, cachIn, dungVanBan, khoanDu, phanLuu, tachKy, type Khoi } from "@/lib/draft-build";
import { catVanBan, type Ban, type VanBan } from "@/lib/draft-doc";
import { hieuLuc, kyLai, type BanDien, type GiaTri, type MauVanBan, type TruongMau } from "@/lib/draft-form";

export const TOI_DA_TEP = 5 * 1024 * 1024;
/** Mỗi phần giải nén không quá mức này: file nén nhỏ mà bung ra rất lớn thì dừng. */
const TOI_DA_PHAN = 20 * 1024 * 1024;
const TEN = "vnlaw_du_lieu_", DOAN = 240;                      // Word chỉ chắc giữ thuộc tính ngắn hơn 255 ký tự
const DANG = 1;

export type DuLieuTep = { loai: string; phien_ban_mau: number; vai_tro: string; so: number; luc: string; v: GiaTri };
export type TepDaDoc = DuLieuTep & { /** Chữ trong file khác lúc web tạo. */ sua_word: boolean };
export class LoiTep extends Error {
  /** Vì sao không đọc được; null: lý do không thuộc phần đọc file. */
  get ma(): keyof typeof CHU_TEP | null { return (Object.keys(CHU_TEP) as (keyof typeof CHU_TEP)[]).find((k) => CHU_TEP[k] === this.message) ?? null; }
}

export const CHU_TEP = {
  qua_lon: "File quá lớn. Web chỉ mở file Word tối đa 5 MB.",
  khong_phai: "File này không có dữ liệu để mở lại. Web chỉ mở được file Word (.docx) do chính web tạo, và chưa bị ứng dụng khác bỏ phần dữ liệu đi kèm.",
  hong: "File bị hỏng nên không đọc được. Bạn thử một bản khác đã tải về nhé.",
  bi_sua: "Dữ liệu đi kèm trong file đã bị thay đổi hoặc không còn đủ, nên web không mở lại file này.",
  ban_moi: "File này do phiên bản web mới hơn tạo. Bạn tải lại trang rồi thử lại nhé.",
  trinh_duyet: "Trình duyệt này chưa mở lại được file Word. Bạn cập nhật trình duyệt rồi thử lại nhé.",
  sua_word: "File này đã được sửa bằng Word. Web chỉ mở lại các ô đã điền, không lấy phần bạn sửa trong Word.",
};

// ── Cất gì vào file ──────────────────────────────────────────────────────────
/** Ô có trong văn bản: in ra, hoặc quyết định câu nào được in. Ô chỉ để kiểm trên thẻ thì người nhận file không thấy, nên không cất. */
export function oTrongVanBan(mau: MauVanBan): Set<string> {
  const vb = { ...mau.van_ban, cach_in: undefined }, ra = new Set<string>();
  const khi = [...mau.dieu_khoan.flatMap((d) => d.khoan.map((k) => k.khi)), ...(vb.ky ?? []).map((k) => k.khi)];
  for (const k of khi) for (const id of [...(k?.co ?? []), ...(k?.trong ?? []), ...Object.keys(k?.bang ?? {}), ...Object.keys(k?.khac ?? {})]) ra.add(id);
  for (const m of JSON.stringify([vb, mau.dieu_khoan]).matchAll(/\{([a-z0-9_]+)(?:\|[^{}]*)?\}/g)) ra.add(m[1]);
  for (const t of mau.truong) if (t.ben && (!vb.cac_ben || t.tu_bo_nho === "ho_ten")) ra.add(t.id);
  return ra;
}
/** Giá trị đang hiện, có nội dung và có trong văn bản. Ô ẩn mà còn chữ cũ thì không cất. */
export function phanTep(mau: MauVanBan, v: GiaTri): GiaTri {
  const { x, hien } = hieuLuc(mau, v), co = oTrongVanBan(mau), ra: GiaTri = {};
  for (const t of hien) {
    if (t.tinh || !x[t.id] || !co.has(t.id)) continue;
    ra[t.id] = v[t.id].trim();
    if (t.kieu === "phan_tram") ra[kyLai(t.id)] = v[kyLai(t.id)] === "thang" ? "thang" : "nam";
  }
  return ra;
}
/** Một phiên bản dựng từ giá trị trên thẻ, chưa có số bản và giờ tạo. */
export function dungBan(mau: MauVanBan, b: BanDien): Omit<Ban, "so" | "luc"> {
  const { hien, x } = hieuLuc(mau, b.v);
  return {
    phien_ban_mau: mau.phien_ban, khoi: dungVanBan(mau, b.v), v: b.v, nguon: b.nguon, vai_tro: b.vai_tro, nhan: Object.fromEntries(hien.filter((t) => x[t.id]).map((t) => [t.id, t.ten])),
    gui: banGui(mau, b.v), luu: phanLuu(mau, b.vai_tro, b.v), tep: phanTep(mau, b.v), cach_in: cachIn(mau, b.v),
  };
}
/** Ô đang hiện trên thẻ mà file không mang theo: người dùng phải chọn lại. */
export const oNgoaiTep = (mau: MauVanBan, v: GiaTri): TruongMau[] => {
  const co = oTrongVanBan(mau);
  return hieuLuc(mau, v).hien.filter((t) => !t.tinh && !co.has(t.id));
};

// ── Vân tay ──────────────────────────────────────────────────────────────────
async function vanTay(s: string): Promise<string> {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, "0")).join("");
}
/** Word tách chữ thành nhiều mẩu và đổi kiểu xuống dòng khi lưu lại, nên chỉ so chữ, không so khoảng trắng. */
const gon = (s: string) => s.normalize("NFC").replace(/\s+/g, "");
/** Chữ phần thân, đúng thứ tự trong file (draft-docx.ts): chỗ ký có một hàng phần đầu rồi một hàng tên. */
export function chuThan(khoi: Khoi[]): string {
  const ky = khoi.filter((k) => k.k === "ky").map(tachKy);
  return gon([...khoi.filter((k) => k.k !== "muc" && k.k !== "ky").map((k) => (k.k === "khoan" ? khoanDu(k) : k.chu)), ...ky.flatMap((k) => k.dau), ...ky.map((k) => k.ten)].join("\n"));
}

const sangB64 = (s: string) => btoa(Array.from(new TextEncoder().encode(s), (b) => String.fromCharCode(b)).join(""));
const tuB64 = (s: string) => new TextDecoder("utf-8", { fatal: true }).decode(Uint8Array.from(atob(s), (c) => c.charCodeAt(0)));

/** Thuộc tính riêng gắn vào file Word. Bản tạo trước khi có phần này (`tep` trống) thì không gắn gì. */
export async function thuocTinh(loai: string, b: Pick<Ban, "so" | "luc" | "phien_ban_mau" | "vai_tro" | "tep" | "khoi">): Promise<{ name: string; value: string }[]> {
  if (!b.tep || !b.vai_tro) return [];
  const d: DuLieuTep = { loai, phien_ban_mau: b.phien_ban_mau, vai_tro: b.vai_tro, so: b.so, luc: b.luc, v: b.tep };
  const goi = sangB64(JSON.stringify({ dang: DANG, chu: await vanTay(chuThan(b.khoi)), ...d })), s = `${await vanTay(goi)}.${goi}`;
  return (s.match(new RegExp(`.{1,${DOAN}}`, "g")) ?? []).map((value, i) => ({ name: `${TEN}${String(i + 1).padStart(3, "0")}`, value }));
}

// ── Đọc file .docx (một file zip) ────────────────────────────────────────────
async function bung(nen: Uint8Array<ArrayBuffer>): Promise<Uint8Array> {
  const ds = new DecompressionStream("deflate-raw"), w = ds.writable.getWriter(), r = ds.readable.getReader(), xs: Uint8Array[] = [];
  const ghi = Promise.all([w.write(nen), w.close()]).catch(() => {});       // lỗi giải nén hiện ra ở phía đọc
  let n = 0;
  for (;;) {
    const { done, value } = await r.read();
    if (done) break;
    n += value.length;
    if (n > TOI_DA_PHAN) { await r.cancel().catch(() => {}); throw new LoiTep(CHU_TEP.qua_lon); }
    xs.push(value);
  }
  await ghi;
  const ra = new Uint8Array(n);
  let o = 0;
  for (const x of xs) { ra.set(x, o); o += x.length; }
  return ra;
}
/** Lấy vài phần của file zip theo mục lục ở cuối file. Đọc ra ngoài phạm vi thì DataView báo lỗi, nơi gọi coi là file hỏng. */
async function docZip(b: Uint8Array<ArrayBuffer>, can: string[]): Promise<Record<string, string>> {
  const d = new DataView(b.buffer, b.byteOffset, b.byteLength), ra: Record<string, string> = {};
  let cuoi = b.length - 22;
  while (cuoi >= 0 && cuoi > b.length - 65_600 && d.getUint32(cuoi, true) !== 0x06054b50) cuoi--;
  if (cuoi < 0 || d.getUint32(cuoi, true) !== 0x06054b50) throw new Error("zip");
  let o = d.getUint32(cuoi + 16, true);
  for (let i = d.getUint16(cuoi + 10, true); i > 0; i--) {
    if (d.getUint32(o, true) !== 0x02014b50) throw new Error("zip");
    const co = d.getUint16(o + 8, true), kieu = d.getUint16(o + 10, true), dai = d.getUint32(o + 20, true), dTen = d.getUint16(o + 28, true), dau = d.getUint32(o + 42, true);
    const ten = new TextDecoder().decode(b.subarray(o + 46, o + 46 + dTen));
    if (can.includes(ten)) {
      const tu = dau + 30 + d.getUint16(dau + 26, true) + d.getUint16(dau + 28, true), nen = b.subarray(tu, tu + dai);
      if (co & 1 || (kieu !== 0 && kieu !== 8) || nen.length !== dai) throw new Error("zip");
      ra[ten] = new TextDecoder().decode(kieu ? await bung(nen) : nen);
    }
    o += 46 + dTen + d.getUint16(o + 30, true) + d.getUint16(o + 32, true);
  }
  return ra;
}
function docXml(s: string): Document {
  const d = new DOMParser().parseFromString(s, "application/xml");
  if (d.getElementsByTagName("parsererror").length) throw new Error("xml");
  return d;
}

const chuoi = (x: unknown, dai: number): x is string => typeof x === "string" && !!x && x.length <= dai;
const soNguyen = (x: unknown): x is number => Number.isInteger(x) && (x as number) >= 1 && (x as number) <= 9999;
function dungDang(d: Record<string, unknown> | null): d is DuLieuTep & Record<string, unknown> {
  return !!d && typeof d === "object" && chuoi(d.loai, 40) && /^[a-z_]+$/.test(d.loai) && chuoi(d.vai_tro, 40) && soNguyen(d.phien_ban_mau) && soNguyen(d.so) && chuoi(d.luc, 30)
    && !Number.isNaN(Date.parse(d.luc)) && !!d.v && typeof d.v === "object" && !Array.isArray(d.v) && Object.keys(d.v).length <= 200 && Object.values(d.v).every((g) => chuoi(g, 5000));
}

export async function docTep(f: Blob): Promise<TepDaDoc> {
  if (f.size > TOI_DA_TEP) throw new LoiTep(CHU_TEP.qua_lon);
  if (typeof DecompressionStream === "undefined") throw new LoiTep(CHU_TEP.trinh_duyet);
  const b = new Uint8Array(await f.arrayBuffer());
  if (b.length < 4 || b[0] !== 0x50 || b[1] !== 0x4b) throw new LoiTep(CHU_TEP.khong_phai);                // không phải .docx: PDF, .doc cũ, Word đặt mật khẩu
  let than: Document, rieng: Document | null;
  try {
    const z = await docZip(b, ["word/document.xml", "docProps/custom.xml"]);
    if (!z["word/document.xml"]) throw new LoiTep(CHU_TEP.khong_phai);
    than = docXml(z["word/document.xml"]);
    rieng = z["docProps/custom.xml"] ? docXml(z["docProps/custom.xml"]) : null;
  } catch (e) { throw e instanceof LoiTep ? e : new LoiTep(CHU_TEP.hong); }

  const xs = [...(rieng?.getElementsByTagNameNS("*", "property") ?? [])].map((p) => [p.getAttribute("name") ?? "", p.textContent ?? ""] as const)
    .filter(([n]) => n.startsWith(TEN)).sort(([a], [c]) => (a < c ? -1 : 1));
  if (!xs.length) throw new LoiTep(CHU_TEP.khong_phai);
  const [vt, goi] = xs.map(([, g]) => g.trim()).join("").split(".");
  if (!goi || (await vanTay(goi)) !== vt) throw new LoiTep(CHU_TEP.bi_sua);
  let d: Record<string, unknown> | null = null;
  try { d = JSON.parse(tuB64(goi)) as Record<string, unknown>; } catch { /* không đúng dạng: báo bên dưới */ }
  if (typeof d?.dang === "number" && d.dang > DANG) throw new LoiTep(CHU_TEP.ban_moi);
  if (!dungDang(d)) throw new LoiTep(CHU_TEP.bi_sua);
  // Chữ đã xoá khi bật theo dõi thay đổi nằm ở w:delText nên cũng tính là đã sửa
  const chu = gon([...than.getElementsByTagNameNS("*", "t")].map((t) => t.textContent ?? "").join(""));
  const { loai, phien_ban_mau, vai_tro, so, luc, v } = d;
  return { loai, phien_ban_mau, vai_tro, so, luc, v, sua_word: (await vanTay(chu)) !== d.chu };
}

// ── Đưa vào thẻ ──────────────────────────────────────────────────────────────
export type TepHopMau = { v: GiaTri; vai_tro: string | null; doi_mau: boolean; /** Số ô trong file mà mẫu hiện tại không còn. */ bo: number };
/** Đối chiếu với mẫu hiện tại. Cùng phiên bản mà có ô hay vai lạ thì file đã bị sửa. */
export function hopMau(mau: MauVanBan, t: TepDaDoc): TepHopMau {
  const doi_mau = t.phien_ban_mau !== mau.phien_ban, vai = mau.vai_tro.some((r) => r.ma === t.vai_tro);
  const nhan = (k: string, g: string) => mau.truong.some((o) => !o.tinh && (o.id === k || (o.kieu === "phan_tram" && kyLai(o.id) === k && ["nam", "thang"].includes(g))));
  const giu = Object.entries(t.v).filter(([k, g]) => nhan(k, g)), bo = Object.keys(t.v).length - giu.length;
  if (!doi_mau && (bo || !vai)) throw new LoiTep(CHU_TEP.bi_sua);
  return { v: Object.fromEntries(giu), vai_tro: vai ? t.vai_tro : null, doi_mau, bo };
}
/** Cất vào thẻ trình duyệt đúng số bản trong file, để lần cập nhật sau là bản kế tiếp. false: trình duyệt không còn chỗ. */
export function catTep(uid: string, id: string, mau: MauVanBan, t: TepDaDoc, h: TepHopMau): boolean {
  const vb: VanBan = { id, loai: mau.ma, ten: mau.ten, ra_soat: mau.ra_soat ?? null, ban: [
    { ...dungBan(mau, { v: h.v, nguon: {}, vai_tro: h.vai_tro }), so: t.so, luc: t.luc, tu_tep: true, tai: "xong", ...(h.doi_mau ? { mau_doi: true as const } : {}) },
  ] };
  return catVanBan(uid, vb);
}
