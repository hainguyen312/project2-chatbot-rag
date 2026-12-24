/**
 * Bảng trước → sau, áp dụng và hoàn tác (docs/specs/drafting-v1/07-sua-bang-loi.md mục 8). Chỉ chạy trên trình duyệt. Không hàm nào ở đây tự đổi
 * giá trị: `dungBang` chỉ tính, `apVaoThe` và `taoBan` chỉ được gọi từ nút [Đồng ý] (hoặc nút tạo trên thẻ).
 */
import { banGui, cachIn, dungVanBan, phanLuu } from "@/lib/draft-build";
import { docVanBan, themBan, type Ban, type VanBan } from "@/lib/draft-doc";
import { VAI_TRO, chamNghin, doc, docBan, hieuLuc, kiem, kyLai, suaBan, vietNgay, vietSo, type BanDien, type GiaTri, type MauVanBan, type TruongMau } from "@/lib/draft-form";
import { goiLuu, type LayToken } from "@/lib/draft-luu";
import { openCard, type DraftMessage } from "@/lib/drafting";
import { boDau, chuThuong } from "@/lib/rieng-tu";
import { apDoi, xetSua, type Doi, type KetSua } from "@/lib/sua-loi";

// ── Sửa cái gì ───────────────────────────────────────────────────────────────
export type Dich = { la: "the" | "van_ban"; id: string; loai: string; ten: string };
/**
 * Thẻ đang mở đứng trước văn bản ở khung bên phải. Nhiều văn bản mà không mở cái nào thì trả hết, nơi gọi phải hỏi. Chỉ tính thứ còn đọc được
 * trên trình duyệt này.
 */
export function timDich(uid: string, ms: DraftMessage[], dangXem: string | null): Dich[] {
  const mo = openCard(ms);
  if (mo?.loai) return docBan(uid, mo.id) ? [{ la: "the", id: mo.id, loai: mo.loai, ten: mo.ten ?? "văn bản" }] : [];
  const vb = ms.flatMap((m) => (m.kind === "draft_file" && m.draft_file && docVanBan(uid, m.draft_file.id) ? [{ la: "van_ban" as const, ...m.draft_file }] : []));
  const xem = vb.filter((v) => v.id === dangXem);
  return xem.length ? xem : vb;
}
/** Giá trị đang có của thẻ hoặc phiên bản mới nhất của văn bản. */
export function banCuaDich(uid: string, d: Dich): (BanDien & { so?: number; phien_ban_mau?: number }) | null {
  if (d.la === "the") return docBan(uid, d.id);
  return docVanBan(uid, d.id)?.ban.at(-1) ?? null;
}

const khoMau = new Map<string, MauVanBan>();
/** Chỉ gửi mã loại. Không tải được thì null: tin đi đường thường, vẫn qua bộ chặn. */
export async function layMau(loai: string, token: LayToken): Promise<MauVanBan | null> {
  const co = khoMau.get(loai);
  if (co) return co;
  const r = await goiLuu<MauVanBan>(token, "GET", `types/${encodeURIComponent(loai)}`);
  if (!r.ok || !Array.isArray(r.d.truong)) return null;
  khoMau.set(loai, r.d);
  return r.d;
}

// ── Viết giá trị kèm đơn vị ──────────────────────────────────────────────────
const DON_VI: Record<string, string> = { bao_truoc_ngay: "ngày", so_ky: "kỳ" };
/** `g`: giá trị chuẩn. Luôn có đơn vị, kể cả khi đơn vị là do mình tự hiểu. */
export function viet(t: TruongMau, g: string): string {
  switch (t.kieu) {
    case "tien": return `${chamNghin(g)} đồng`;
    case "phan_tram": return `${vietSo(Number(g))}%/năm`;
    case "thang": return `${g} tháng`;
    case "so": return DON_VI[t.id] ? `${g} ${DON_VI[t.id]}` : g;
    case "ngay": return vietNgay(g);
    case "chon": return t.lua_chon?.find((c) => c.ma === g)?.ten ?? g;
    default: return g;
  }
}
export const vietDoi = (t: TruongMau, d: Doi): string =>
  t.kieu === "phan_tram" ? `${d.v}%/${d.ky === "thang" ? "tháng" : "năm"}` : viet(t, doc(t, { [d.id]: d.v }) || d.v);
/** Tên ô, có tên bên khi hai bên cùng có ô đó: "Số căn cước (Bên vay)". */
export function tenO(mau: MauVanBan, id: string): string {
  const t = mau.truong.find((x) => x.id === id), ben = mau.vai_tro.find((r) => r.ma === t?.ben)?.ten;
  const ten = (t?.ten ?? id).replace(/\s*\(tháng\)$/, "").replace(/(?:\s+không)?\?$/, "");          // "Có tính lãi không?" → "Có tính lãi"
  return ben ? `${ten} (${ben})` : ten;
}

// ── Bảng ─────────────────────────────────────────────────────────────────────
export type Dong = { id: string; ten: string; cu: string; moi: string; /** Người dùng nói tới ô này: bỏ chọn được. */ goi: boolean; ghi?: string };
export type Bang = {
  dong: Dong[];
  /** Sai ở những ô bảng này đụng tới: không có nút Đồng ý. */
  loi: string[];
  nhac: string[];
  /** Còn phải điền hoặc sửa trên thẻ mới đủ để ra văn bản. */
  con: string[];
  moi: GiaTri;
  /** Các ô không đặt được cùng những lựa chọn đang có. */
  ket: boolean;
};

export function dungBang(mau: MauVanBan, cu: BanDien, doi: Doi[], nay: string): Bang {
  const ap = apDoi(mau, cu.v, doi), v = ap ?? cu.v;
  return soSanh(mau, cu, v, doi.map((d) => d.id), nay, !ap);
}
function soSanh(mau: MauVanBan, cu: BanDien, v: GiaTri, goi: string[], nay: string, ket = false): Bang {
  const a = hieuLuc(mau, cu.v), b = hieuLuc(mau, v), k = kiem(mau, { ...cu, v }, nay), kCu = kiem(mau, cu, nay);
  const dong: Dong[] = [];
  for (const t of mau.truong) {
    const truoc = a.hien.includes(t), sau = b.hien.includes(t), ga = a.x[t.id] ?? "", gb = b.x[t.id] ?? "", la = goi.includes(t.id);
    // Giá trị sai (chưa đọc được) vẫn hiện đúng như đã gõ
    const vb = gb ? viet(t, gb) : (v[t.id] ?? "").trim();
    const kyThang = t.kieu === "phan_tram" && gb && v[kyLai(t.id)] === "thang" ? `Bạn nói ${v[t.id]}%/tháng.` : undefined;
    if (la && !ket) dong.push({ id: t.id, ten: tenO(mau, t.id), cu: truoc ? (ga ? viet(t, ga) : "chưa điền") : "chưa có", moi: sau ? vb || "để trống" : "không còn dùng", goi: true, ghi: kyThang });
    else if (truoc && sau && ga !== gb) dong.push({ id: t.id, ten: tenO(mau, t.id), cu: ga ? viet(t, ga) : "chưa điền", moi: vb || "để trống", goi: false });
    else if (truoc && !sau && ga) dong.push({ id: t.id, ten: tenO(mau, t.id), cu: viet(t, ga), moi: "không còn dùng", goi: false });
    else if (!truoc && sau) dong.push({ id: t.id, ten: tenO(mau, t.id), cu: "", moi: vb || "chưa điền", goi: false, ghi: "Ô mới hiện ra." });
  }
  const dung = new Set(dong.map((d) => d.id)), loiO = Object.keys(k.loi).filter((id) => dung.has(id) || !kCu.loi[id]);
  return {
    dong, loi: loiO.map((id) => k.loi[id]), nhac: Object.entries(k.nhac).filter(([id, c]) => dung.has(id) && kCu.nhac[id] !== c).map(([, c]) => c),
    con: [...k.thieu.map((id) => (id === VAI_TRO ? "bạn là bên nào" : tenO(mau, id))), ...Object.keys(k.loi).filter((id) => !loiO.includes(id)).map((id) => tenO(mau, id))], moi: v, ket,
  };
}
/** Không ô nào thật sự khác đi. */
export const khongDoi = (b: Bang) => !b.ket && b.dong.every((d) => d.cu === d.moi);

/** Thêm yêu cầu mới vào bảng đang chờ: cùng ô thì lấy cái sau, cái cũ trái với cái mới thì bỏ. */
export function gopDoi(mau: MauVanBan, v: GiaTri, cu: Doi[], moi: Doi[]): Doi[] {
  let ra = [...moi];
  for (const d of cu) {
    if (ra.some((x) => x.id === d.id)) continue;
    const thu = [d, ...ra], ap = apDoi(mau, v, thu);
    if (ap && thu.every((x) => hieuLuc(mau, ap).hien.some((t) => t.id === x.id))) ra = thu;
  }
  return ra;
}

// ── Câu trả lời ngắn cho câu đang hỏi ────────────────────────────────────────
type Hoi = Extract<KetSua, { kieu: "hoi" }>;
/** "tính theo năm", "11%/năm", "bên vay". null: không phải câu trả lời. */
export function traLoi(cau: string, h: Hoi, mau: MauVanBan, vaiTro: string | null): Doi | null {
  const s = chuThuong(cau).replace(/[.!,?]+$/g, "").trim(), k = boDau(s);
  if (h.gi === "don_vi") {
    const m = /^(?:(?:tinh |la )?(?:theo |mot |% )?)*(nam|thang)(?: (?:nhe|nha|a|di))?$/.exec(k);
    return m ? h.chon.find((c) => c.ky === (m[1] === "nam" ? "nam" : "thang")) ?? null : null;
  }
  if (h.gi === "ben") {
    const cua = /^(?:cua )?(?:toi|minh|em)$/.test(k) ? vaiTro : mau.vai_tro.find((r) => boDau(r.ten.toLowerCase()) === k.replace(/^cua /, ""))?.ma;
    return h.chon.find((c) => mau.truong.find((t) => t.id === c.id)?.ben === cua) ?? null;
  }
  if (h.gi !== "gia_tri" || !h.o || s.split(/\s+/).length > 5 || !/\d/.test(s)) return null;
  const r = xetSua(`đổi ${mau.truong.find((t) => t.id === h.o)!.ten.replace(/\s*\(.*\)|\?/g, "")} thành ${cau}`, { mau, vai_tro: vaiTro, coBang: false });
  return r.kieu === "sua" && r.doi.length === 1 && r.doi[0].id === h.o ? r.doi[0] : null;
}

// ── Áp dụng ──────────────────────────────────────────────────────────────────
export type LanSua = { dich: Dich; mau: MauVanBan; truoc: GiaTri; sau: GiaTri; nguon: BanDien["nguon"]; so_truoc?: number; so_sau?: number };
const khac = (a: GiaTri, b: GiaTri) => [...new Set([...Object.keys(a), ...Object.keys(b)])].filter((k) => (a[k] ?? "") !== (b[k] ?? ""));

export function apVaoThe(uid: string, id: string, truoc: GiaTri, moi: GiaTri): boolean {
  const doi = khac(truoc, moi);
  return suaBan(uid, id, (b) => {
    const v = { ...b.v }, nguon = { ...b.nguon };
    for (const k of doi) { v[k] = moi[k] ?? ""; delete nguon[k]; }
    return { ...b, v, nguon };
  });
}
/** Dựng và cất một phiên bản mới. null: trình duyệt không còn chỗ. */
export function taoBan(uid: string, vb: Pick<VanBan, "id" | "ten">, mau: MauVanBan, b: BanDien): number | null {
  const { hien, x } = hieuLuc(mau, b.v), nhan = Object.fromEntries(hien.filter((t) => x[t.id]).map((t) => [t.id, t.ten]));
  return themBan(uid, { id: vb.id, loai: mau.ma, ten: vb.ten, ra_soat: mau.ra_soat ?? null }, {
    phien_ban_mau: mau.phien_ban, khoi: dungVanBan(mau, b.v), v: b.v, nguon: b.nguon, vai_tro: b.vai_tro, nhan,
    gui: banGui(mau, b.v), luu: phanLuu(mau, b.vai_tro, b.v), cach_in: cachIn(mau, b.v),
  });
}

// ── Hoàn tác ─────────────────────────────────────────────────────────────────
export type BangHoan = { bang: Bang; /** Ô đã sửa tay sau đó, giữ nguyên. */ giu: string[] };
/** null: không còn hoàn tác được (thẻ đã đóng, văn bản đã có bản mới hơn). */
export function dungHoan(uid: string, l: LanSua, nay: string): BangHoan | null {
  const cu = banCuaDich(uid, l.dich);
  if (!cu || (l.dich.la === "van_ban" && cu.so !== l.so_sau)) return null;
  const doi = khac(l.truoc, l.sau), con = doi.filter((k) => (cu.v[k] ?? "") === (l.sau[k] ?? ""));
  const v = { ...cu.v };
  for (const k of con) v[k] = l.truoc[k] ?? "";
  const ten = (ks: string[]) => [...new Set(ks.map((k) => tenO(l.mau, k.split(":")[0])))];
  return { bang: soSanh(l.mau, cu, v, [], nay), giu: ten(doi.filter((k) => !con.includes(k))) };
}
export function hoanThe(uid: string, l: LanSua, moi: GiaTri): boolean {
  return suaBan(uid, l.dich.id, (b) => {
    const nguon = { ...b.nguon };
    for (const k of khac(b.v, moi)) if (l.nguon[k]) nguon[k] = l.nguon[k];
    return { ...b, v: moi, nguon };
  });
}
/** Bản mới giống hệt bản trước lần sửa. Không xoá bản nào, không dựng lại theo mẫu mới. */
export function hoanVanBan(uid: string, l: LanSua): number | null {
  const d = docVanBan(uid, l.dich.id), b = d?.ban.find((x) => x.so === l.so_truoc);
  if (!d || !b) return null;
  const giong: Omit<Ban, "so" | "luc"> & Partial<Pick<Ban, "so" | "luc">> = { ...b };
  delete giong.so; delete giong.luc;
  return themBan(uid, { id: d.id, loai: d.loai, ten: d.ten, ra_soat: d.ra_soat }, giong);
}

// ── Chữ lưu vào chat: chỉ tên ô, không có câu gốc hay giá trị ─────────────────
const ke = (xs: string[]) => (xs.length > 1 ? `${xs.slice(0, -1).join(", ")} và ${xs.at(-1)}` : xs[0] ?? "");
export function tinSua(oGoi: string[], viec: { so?: number; mo?: boolean; hoan?: boolean }): [DraftMessage, DraftMessage] {
  const o = ke(oGoi.map((t) => `“${t}”`));
  const tl = viec.mo ? `Đã đưa thay đổi vào thẻ: ${o}. Bạn điền nốt trên thẻ rồi bấm Cập nhật nhé.`
    : viec.hoan ? (viec.so ? `Đã hoàn tác. Bản ${viec.so} giống bản trước lần sửa.` : `Đã trả lại như trước: ${o}.`) : `Đã đổi ${o}${viec.so ? ` trong Bản ${viec.so}` : ""}.`;
  return [{ role: "user", content: viec.hoan ? "Yêu cầu hoàn tác." : `Yêu cầu sửa: ${o}.`, kind: "draft_sua" }, { role: "assistant", content: tl, kind: "draft_sua" }];
}
