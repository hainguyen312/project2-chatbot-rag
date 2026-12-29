/**
 * Lưu văn bản vào tài khoản và mở lại (docs/specs/drafting-v1/03-thiet-ke.md mục 12). Chỉ `luuBan` gửi giá trị đi, và chỉ gửi `ban.luu`:
 * phần đã lọc bỏ ô của bên kia (draft-build.ts phanLuu). Không ghi log: lỗi có thể kèm nội dung.
 */
import { useEffect, useSyncExternalStore } from "react";
import { banGui, cachIn, dungVanBan, oConThieu, phanLuu } from "@/lib/draft-build";
import { catVanBan, docVanBan, moiVanBan, xoaVanBan, type Ban, type LienKet, type VanBan } from "@/lib/draft-doc";
import { phanTep } from "@/lib/draft-tep";
import { conLaChu } from "@/lib/chu-phien";
import { DRAFTING } from "@/lib/drafting";
import { hieuLuc, type GiaTri, type MauVanBan } from "@/lib/draft-form";

export type DongY = { phien_ban: number; tieu_de: string; doan: string[]; dong_y: string; khong: string };
/** `soan`: tài khoản này được soạn văn bản (DRAFTING_USERS ở backend); null: chưa hỏi được. */
/** Loại soạn được, cho nút [Soạn văn bản]. */
export type LoaiSoan = { ma: string; ten: string; mo_ta: string };
export type TinhTrang = { ghi_duoc: boolean; con_van_ban: boolean | null; dong_y: DongY | null; soan: boolean | null; /** Được hỏi mô hình khi chưa hiểu câu sửa (DRAFTING_SUA_LLM). */ sua_llm?: boolean; /** Được gửi file không do VNLaw tạo để điền bảng (DRAFTING_IMPORT). */ nhap_tep?: boolean; loai?: LoaiSoan[] };
export type DongLuu = { id: string; ma_the: string; loai: string; ten: string; tao_luc: string; sua_luc: string; so_phien_ban: number; mo_duoc: boolean };
type BanLuu = { so: number; luc: string; mo_duoc: boolean; vai_tro?: string; v?: GiaTri; mau_da_doi?: boolean; o_khong_luu?: string[] };
export type VanBanLuu = DongLuu & { ban: BanLuu[]; mau: MauVanBan | null };
export type LayToken = () => Promise<string | null>;

export const MAT_MANG = "Mất kết nối, bạn thử lại nhé.";
const TAM_LOI = "Chưa làm được lúc này, bạn thử lại sau.";

/** `status` 0: không tới được máy chủ, chưa rõ yêu cầu đã chạy hay chưa. */
export type Tra<T = Record<string, unknown>> = { ok: boolean; status: number; d: T & { ma?: string; detail?: string; id?: string; so?: number } };
export async function goiLuu<T>(token: LayToken, method: string, duong: string, than?: unknown): Promise<Tra<T>> {
  try {
    const t = await token();
    const res = await fetch(`/api/drafting/${duong}`, {
      method, headers: { ...(t ? { Authorization: `Bearer ${t}` } : {}), ...(than ? { "Content-Type": "application/json" } : {}) },
      ...(than ? { body: JSON.stringify(than) } : {}),
    });
    const d = await res.json().catch(() => null);
    return { ok: res.ok && !!d, status: res.status, d: d ?? {} };
  } catch { return { ok: false, status: 0, d: {} as Tra<T>["d"] }; }
}
export const chuLoi = (r: Tra<unknown>) => (r.status === 0 ? MAT_MANG : typeof r.d.detail === "string" ? r.d.detail : TAM_LOI);

// ── Có được lưu không, còn văn bản nào không ────────────────────────────────
let tt: { uid: string; d: TinhTrang | null } | null = null;       // d null: đang hỏi
let ds: { uid: string; p: Promise<DongLuu[] | null> } | null = null;
const nghe = new Set<() => void>();
const bao = () => nghe.forEach((f) => f());
const dat = (uid: string, d: TinhTrang | null) => { tt = { uid, d }; bao(); };

// Lần gần nhất máy chủ trả lời: "soan" được soạn, "van" chỉ còn văn bản đã lưu, không có gì thì chưa từng thấy. Dùng khi đang hỏi hoặc mất
// mạng, để người được soạn không mất thẻ đang điền dở và người ngoài danh sách không thấy mục lạ.
const khoaNho = (uid: string) => `draft-quyen:${uid}`;
function docNho(uid: string): string | null { try { return localStorage.getItem(khoaNho(uid)); } catch { return null; } }
function ghiNho(uid: string, d: "soan" | "van" | null): void {
  if (!conLaChu(uid)) return;                                       // đã đăng xuất hoặc đổi người trong lúc chờ máy chủ
  try { if (d) localStorage.setItem(khoaNho(uid), d); else localStorage.removeItem(khoaNho(uid)); } catch { /* không nhớ được thì lần sau hỏi lại */ }
}
/** Được hiện thẻ và nút soạn cho tài khoản này. */
export const duocSoan = (d: TinhTrang | null, uid: string | null): boolean => DRAFTING && (d?.soan ?? (!!uid && docNho(uid) === "soan"));
/** Máy chủ vừa trả thẻ soạn cho tài khoản này. */
export function daSoan(uid: string): void {
  if (tt?.uid !== uid) return;                                      // đã đăng xuất hoặc đổi người trong lúc chờ trả lời
  ghiNho(uid, "soan");
  if (tt.d && !tt.d.soan) dat(uid, { ...tt.d, soan: true });
}

const cauDung = (c: unknown): c is DongY => {
  const d = c as DongY | null;
  return !!d && typeof d.phien_ban === "number" && Array.isArray(d.doan) && d.doan.length > 0 && [d.tieu_de, d.dong_y, d.khong, ...d.doan].every((x) => typeof x === "string" && !!x);
};
/** Tăng mỗi lần đổi người hoặc đăng xuất: câu trả lời về muộn hơn thì không được ghi lại dấu vết của người trước. */
let luotNguoi = 0;
const docLoai = (x: unknown): LoaiSoan[] => (Array.isArray(x) ? (x as LoaiSoan[]).filter((l) => !!l && typeof l.ma === "string" && typeof l.ten === "string" && !!l.ten).map((l) => ({ ma: l.ma, ten: l.ten, mo_ta: typeof l.mo_ta === "string" ? l.mo_ta : "" })) : []);
export async function taiTinhTrang(uid: string, token: LayToken): Promise<TinhTrang> {
  const luot = luotNguoi;
  const r = await goiLuu<TinhTrang>(token, "GET", "storage");
  const khong = r.status === 404 || r.status === 401;              // máy chủ chưa có tính năng này, hoặc hết phiên đăng nhập
  const nho = docNho(uid), soan = r.ok ? r.d.soan === true : khong ? false : nho === "soan" ? true : null;
  if (r.ok && luot === luotNguoi) ghiNho(uid, soan ? "soan" : r.d.con_van_ban === true || (r.d.con_van_ban !== false && nho) ? "van" : null);
  // Chưa kiểm được còn văn bản hay không: chỉ coi là có thể còn khi trình duyệt này từng thấy tài khoản được soạn hoặc có văn bản
  const dongY = cauDung(r.d.dong_y) ? r.d.dong_y : null;
  const d: TinhTrang = { ghi_duoc: r.ok && r.d.ghi_duoc === true && !!dongY, dong_y: dongY, con_van_ban: khong ? false : (r.ok ? r.d.con_van_ban : null) ?? (DRAFTING && (soan || nho) ? null : false), soan, ...(r.ok && soan && r.d.sua_llm === true ? { sua_llm: true } : {}), ...(r.ok && soan && r.d.nhap_tep === true ? { nhap_tep: true } : {}), ...(r.ok && soan ? { loai: docLoai(r.d.loai) } : {}) };
  if (tt?.uid === uid) dat(uid, d);
  return d;
}
/**
 * Quyền soạn trước khi gửi tin: đang hỏi máy chủ thì chờ câu trả lời đó, tối đa `ms`. Hết giờ hay lỗi thì trả điều đang biết.
 * Không gửi thêm request nào, để người ngoài danh sách không thấy gì khác.
 */
export function choDuocSoan(uid: string, ms = 3000): boolean | Promise<boolean> {
  const biet = () => tt?.uid === uid && tt.d !== null;
  const nay = () => duocSoan(tt?.uid === uid ? tt.d : null, uid);
  if (!DRAFTING) return false;
  if (biet() || nay()) return nay();
  return new Promise((xong) => {
    const f = () => { if (biet()) het(); }, het = () => { clearTimeout(t); nghe.delete(f); xong(nay()); };
    const t = setTimeout(het, ms);
    nghe.add(f);
  });
}
/** Loại này đang bật cho tài khoản, theo điều máy chủ trả lời gần nhất. */
export const nhapTepBat = (uid: string): boolean => tt?.uid === uid && !!tt.d?.nhap_tep;
export const loaiDangBat = (uid: string, ma: string): boolean => tt?.uid === uid && !!tt.d?.loai?.some((l) => l.ma === ma);
/** null: chưa biết. `uid` null: chưa đăng nhập, không hỏi. */
export function useTinhTrang(uid: string | null, token: LayToken): TinhTrang | null {
  useEffect(() => {
    if (!uid || tt?.uid === uid || !conLaChu(uid)) return;          // hiệu ứng có thể chạy sau khi vừa đăng xuất: không hỏi thay người đã đi
    dat(uid, null);
    void taiTinhTrang(uid, token);
  }, [uid, token]);
  return useSyncExternalStore((f) => { nghe.add(f); return () => { nghe.delete(f); }; }, () => (uid && tt?.uid === uid ? tt.d : null), () => null);
}
/** Khối "Văn bản của tôi" ở trang Lịch sử soạn thảo còn hiện khi đã tắt cờ lưu mà tài khoản còn văn bản, hoặc chưa kiểm được. */
export const hienMuc = (d: TinhTrang | null) => !!d && (d.ghi_duoc || d.con_van_ban !== false);
/** Đổi người hoặc đăng xuất: quên mọi tài khoản khác `uid`, kể cả điều trình duyệt nhớ về họ. */
export function quenTinhTrang(uid: string | null): void {
  try { for (const k of Object.keys(localStorage)) if (k.startsWith(khoaNho("")) && k !== khoaNho(uid ?? "")) localStorage.removeItem(k); } catch { /* không có bộ nhớ thì không có gì để quên */ }
  if (uid === null || (tt && tt.uid !== uid)) luotNguoi++;
  if (tt && tt.uid !== uid) tt = null;
  if (ds && ds.uid !== uid) ds = null;
  bao();
}
const doiCon = (uid: string, con: boolean) => { ds = null; if (tt?.uid === uid && tt.d) dat(uid, { ...tt.d, con_van_ban: con }); };

// ── Danh sách ────────────────────────────────────────────────────────────────
export const trang = (token: LayToken, truoc = "") =>
  goiLuu<{ van_ban: DongLuu[]; tiep: string | null }>(token, "GET", `docs${truoc ? `?truoc=${encodeURIComponent(truoc)}` : ""}`);
async function layHet(token: LayToken): Promise<DongLuu[] | null> {
  const ra: DongLuu[] = [];
  for (let tiep: string | null = ""; tiep !== null;) {
    const r: Awaited<ReturnType<typeof trang>> = await trang(token, tiep);
    if (!r.ok || !Array.isArray(r.d.van_ban)) return null;
    ra.push(...r.d.van_ban);
    tiep = r.d.tiep ?? null;
  }
  return ra;
}
/**
 * Mã gửi kèm khi lưu (`ma_the`) là mã thẻ soạn, chỉ khác hai số cuối: đổi vai trên cùng một thẻ thì có văn bản thứ hai. Nhờ vậy tìm được
 * văn bản đã lưu của một đoạn chat từ mọi máy mà không phải ghi gì thêm vào chat.
 */
export const cungThe = (a: string, b: string) => a.slice(0, 34) === b.slice(0, 34);
const maThe = (id: string, k: number) => id.slice(0, 34) + (parseInt(id.slice(34), 16) ^ k).toString(16).padStart(2, "0");
/** Văn bản đã lưu của các thẻ này; null: chưa kiểm được. `moi`: hỏi lại máy chủ, không dùng danh sách vừa lấy. */
export async function timDaLuu(uid: string, token: LayToken, ids: string[], moi = false): Promise<DongLuu[] | null> {
  if (moi || ds?.uid !== uid) ds = { uid, p: layHet(token) };
  const cho = ds!, xs = await cho.p;
  if (xs === null && ds === cho) ds = null;
  return xs && xs.filter((x) => ids.some((i) => cungThe(i, x.ma_the)));
}

// ── Lưu ──────────────────────────────────────────────────────────────────────
const chuan = (v: GiaTri) => JSON.stringify(Object.entries(v).sort(([a], [b]) => (a < b ? -1 : 1)));
const giong = (a: GiaTri | undefined, b: GiaTri | undefined) => !!a && !!b && chuan(a) === chuan(b);
/** Liên kết nhận bản mới của `b`: văn bản cùng vai, mới nhất. */
export const lienKetCua = (vb: VanBan, b: Ban): LienKet | undefined => (vb.luu ?? []).filter((l) => l.vai_tro === b.vai_tro).at(-1);
/** Số phiên bản ở máy chủ nếu nội dung được phép lưu của `b` đã ở đó. Chỉ điền lại ô của bên kia thì không có gì mới để lưu. */
export function daLuu(vb: VanBan, b: Ban): number | null {
  for (const l of vb.luu ?? []) if (l.ban[b.so]) return l.ban[b.so];
  const l = lienKetCua(vb, b);
  return l && vb.ban.some((x) => l.ban[x.so] === l.so && x.vai_tro === b.vai_tro && giong(x.luu, b.luu)) ? l.so : null;
}
/** Bản cũ hơn bản đã lưu thì không mời lưu nữa. */
export const luuThemDuoc = (vb: VanBan, b: Ban) => { const l = lienKetCua(vb, b); return !l || b.so > Math.max(0, ...Object.keys(l.ban).map(Number)); };

function ghiLienKet(uid: string, id: string, l: LienKet): void {
  const vb = docVanBan(uid, id);
  if (vb) catVanBan(uid, { ...vb, luu: [...(vb.luu ?? []).filter((x) => x.id !== l.id), l] });
}
/** Đối chiếu với bản ở máy chủ: phiên bản nào ở đây có nội dung giống thì coi là đã lưu. */
function ghep(vb: VanBan, d: VanBanLuu, vaiTro: string): LienKet {
  const cu = vb.luu?.find((l) => l.id === d.id), ban: Record<string, number> = { ...cu?.ban };
  for (const b of vb.ban) {
    const s = d.ban.filter((x) => x.v && x.vai_tro === b.vai_tro && giong(x.v, b.luu)).at(-1);
    if (s && !ban[b.so]) ban[b.so] = s.so;
  }
  return { id: d.id, ma_the: d.ma_the, vai_tro: vaiTro, so: d.so_phien_ban, ban };
}

export type KetQuaLuu =
  | { kq: "xong" }
  | { kq: "dong_y" }                                         // cần hiện hộp đồng ý
  | { kq: "van_ban_moi"; chu: string }                       // phải lưu thành văn bản mới, và hỏi đồng ý lại
  | { kq: "loi"; chu: string }
  | { kq: "ban" };                                           // đang lưu dở: bấm lần hai không làm gì
const CON_NGUYEN = "Văn bản trên trình duyệt này vẫn còn nguyên.";
const dangLuu = new Set<string>();

/** `dongY`: phiên bản câu hỏi người dùng vừa bấm đồng ý. `moi`: lưu thành văn bản mới dù đã có văn bản cùng vai. */
export async function luuBan(uid: string, token: LayToken, id: string, so: number, dongY?: number, moi = false): Promise<KetQuaLuu> {
  if (dangLuu.has(id)) return { kq: "ban" };
  dangLuu.add(id);
  try { return await luu(uid, token, id, so, dongY, moi); } finally { dangLuu.delete(id); }
}
async function luu(uid: string, token: LayToken, id: string, so: number, dongY: number | undefined, moi: boolean): Promise<KetQuaLuu> {
  const vb = docVanBan(uid, id), b = vb?.ban.find((x) => x.so === so);
  if (!vb || !b?.luu || !b.vai_tro) return { kq: "loi", chu: "Bản này chưa lưu được. Bạn bấm Sửa thông tin, cập nhật rồi lưu lại nhé." };
  const vaiTro = b.vai_tro, chung = { phien_ban_mau: b.phien_ban_mau, vai_tro: vaiTro, v: b.luu };
  const xong = (l: LienKet): KetQuaLuu => { ghiLienKet(uid, id, l); doiCon(uid, true); return { kq: "xong" }; };
  const loi = (r: Tra<unknown>): KetQuaLuu => (r.d.ma === "can_dong_y" ? { kq: "dong_y" }
    : { kq: "loi", chu: r.status === 0 ? `Mất kết nối nên chưa rõ đã lưu được chưa. ${CON_NGUYEN} Bạn bấm lưu lại nhé, không sợ bị trùng.`
      : `${chuLoi(r)}${/trình duyệt này/.test(chuLoi(r)) ? "" : ` ${CON_NGUYEN}`}` });
  const mo = (did: string) => goiLuu<VanBanLuu>(token, "GET", `docs/${did}`);

  const themVao = async (l: LienKet): Promise<KetQuaLuu> => {
    const r = await goiLuu(token, "POST", `docs/${l.id}/versions`, { ...chung, so_hien_co: l.so, ...(dongY ? { dong_y: dongY } : {}) });
    if (r.ok && typeof r.d.so === "number") return xong({ ...l, so: r.d.so, ban: { ...l.ban, [so]: r.d.so } });
    if (r.d.ma === "doi_vai" || r.d.ma === "khong_ro_vai") return { kq: "van_ban_moi", chu: chuLoi(r) };
    if (r.status === 404) {
      goLienKet(uid, l.id);
      return { kq: "loi", chu: `Văn bản đã lưu trước đây không còn trong tài khoản. ${CON_NGUYEN} Bạn có thể lưu lại từ đầu.` };
    }
    if (r.d.ma !== "ban_cu") return loi(r);
    const d = await mo(l.id);                                 // lần lưu trước đã tới nơi mà mất trả lời, hoặc máy khác vừa lưu thêm
    if (!d.ok) return loi(d);
    const g = ghep(vb, d.d, vaiTro);
    if (g.ban[so]) return xong(g);
    ghiLienKet(uid, id, g);
    return { kq: "loi", chu: `Tài khoản đã có bản mới hơn, lưu từ nơi khác. ${CON_NGUYEN} Bấm lưu lần nữa nếu bạn muốn thêm bản này; bản kia vẫn được giữ.` };
  };

  const l = moi ? undefined : lienKetCua(vb, b);
  if (l) return themVao(l);
  if (!dongY) return { kq: "dong_y" };
  const daDung = new Set((vb.luu ?? []).map((x) => x.ma_the));
  for (let k = 0, lan = 0; k < 256 && lan < 8; k++) {
    const ma_the = maThe(id, k);
    if (daDung.has(ma_the)) continue;
    lan++;
    const r = await goiLuu(token, "POST", "docs", { loai: vb.loai, ma_the, dong_y: dongY, ...chung });
    if (r.ok && r.d.id && typeof r.d.so === "number") return xong({ id: r.d.id, ma_the, vai_tro: vaiTro, so: r.d.so, ban: { [so]: r.d.so } });
    if (r.d.ma !== "da_luu" || !r.d.id) return loi(r);
    // Thẻ này đã được lưu: gửi lại sau khi mất mạng, hoặc lưu từ thẻ trình duyệt khác. Cùng vai thì nối vào, khác vai thì thử mã sau
    const d = await mo(r.d.id);
    if (d.ok && d.d.ban.at(-1)?.vai_tro === vaiTro) {
      const g = ghep(vb, d.d, vaiTro);
      return g.ban[so] ? xong(g) : themVao(g);
    }
    if (!d.ok && d.d.ma !== "khong_mo_duoc") return loi(d);
  }
  return { kq: "loi", chu: `${TAM_LOI} ${CON_NGUYEN}` };
}

// ── Mở lại ───────────────────────────────────────────────────────────────────
const cuaDong = (uid: string, d: Pick<DongLuu, "id" | "ma_the">) => {
  const xs = moiVanBan(uid);
  return xs.find((x) => x.luu?.some((l) => l.id === d.id)) ?? xs.find((x) => cungThe(x.id, d.ma_the));
};
/** Trình duyệt này còn đúng bản mới nhất đã lưu: dùng nó, không dựng lại. */
export function banDangGiu(uid: string, d: DongLuu): { id: string; so: number } | null {
  const vb = cuaDong(uid, d), l = vb?.luu?.find((x) => x.id === d.id);
  if (!vb || !l || l.so !== d.so_phien_ban) return null;
  const xs = vb.ban.filter((b) => b.vai_tro === l.vai_tro && daLuu(vb, b) === l.so);
  const b = xs.filter((x) => !x.thieu?.length).at(-1) ?? xs.at(-1);
  return b ? { id: vb.id, so: b.so } : null;
}
/** Cất văn bản lấy từ tài khoản vào thẻ trình duyệt, dựng theo mẫu hiện tại; bản đang giữ ở đây thì để nguyên. `the`: mã thẻ soạn trong đoạn chat đang mở. */
export function nhap(uid: string, d: VanBanLuu, the?: string): { id: string; so: number } | null {
  const { mau } = d, cu = the ? docVanBan(uid, the) : cuaDong(uid, d);
  const doc = d.ban.filter((b) => b.mo_duoc && b.v && b.vai_tro), vaiTro = doc.at(-1)?.vai_tro;
  if (!mau || !vaiTro) return null;
  const vb: VanBan = cu ?? { id: the ?? d.ma_the, loai: d.loai, ten: mau.ten, ra_soat: mau.ra_soat ?? null, ban: [] };
  const l = ghep(vb, d, vaiTro), ban = [...vb.ban], co = new Set(Object.values(l.ban));
  for (const b of doc) {
    if (co.has(b.so)) continue;
    const so = Math.max(cu ? (ban.at(-1)?.so ?? 0) + 1 : b.so, 1);
    const v = Object.fromEntries(Object.entries(b.v!).filter(([k]) => mau.truong.some((t) => t.id === k.split(":")[0])));
    const { x, hien } = hieuLuc(mau, v), thieu = oConThieu(mau, v, b.o_khong_luu ?? []);
    ban.push({
      so, luc: b.luc, phien_ban_mau: mau.phien_ban, khoi: dungVanBan(mau, v), v, nguon: {}, vai_tro: b.vai_tro!, gui: banGui(mau, v), luu: phanLuu(mau, b.vai_tro!, v), tep: phanTep(mau, v), cach_in: cachIn(mau, v),
      nhan: Object.fromEntries(hien.filter((t) => x[t.id]).map((t) => [t.id, t.ten])), ...(thieu.length ? { thieu } : {}), ...(b.mau_da_doi ? { mau_doi: true as const } : {}),
    });
    l.ban[so] = b.so;
  }
  if (!catVanBan(uid, { ...vb, ban, luu: [...(vb.luu ?? []).filter((x) => x.id !== l.id), l] })) return null;
  const so = Object.entries(l.ban).filter(([, s]) => s === doc.at(-1)!.so).map(([k]) => Number(k)).at(-1);
  return so ? { id: vb.id, so } : null;
}
/** Thẻ soạn trong chat có mã khác hai số cuối với bản vừa mở: gom về mã của thẻ. */
export function doiMa(uid: string, tu: string, sang: string): boolean {
  const vb = docVanBan(uid, tu);
  if (tu === sang || !vb || docVanBan(uid, sang) || !catVanBan(uid, { ...vb, id: sang })) return tu === sang;
  xoaVanBan(uid, tu);
  return true;
}

// ── Xoá ──────────────────────────────────────────────────────────────────────
/** Bỏ dấu "đã lưu" ở các bản đang giữ trên trình duyệt. `did` null: mọi văn bản. */
export function goLienKet(uid: string, did: string | null): void {
  for (const vb of moiVanBan(uid)) if (vb.luu?.some((l) => did === null || l.id === did)) catVanBan(uid, { ...vb, luu: did === null ? [] : vb.luu.filter((l) => l.id !== did) });
}
/** null: xong (kể cả khi văn bản đã bị xoá từ trước); còn lại là câu báo lỗi. */
export async function xoaDaLuu(uid: string, token: LayToken, did: string | null): Promise<string | null> {
  const r = await goiLuu(token, "DELETE", did === null ? "docs" : `docs/${did}`);
  if (!r.ok && !(did !== null && r.d.ma === "khong_co")) return r.status === 0 ? "Mất kết nối nên chưa rõ đã xoá được chưa. Bạn thử lại nhé." : chuLoi(r);
  goLienKet(uid, did);
  ds = null;
  if (did === null) doiCon(uid, false);
  else void taiTinhTrang(uid, token);
  return null;
}
