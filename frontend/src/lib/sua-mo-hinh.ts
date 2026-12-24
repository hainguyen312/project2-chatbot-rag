/**
 * Hỏi mô hình cho câu sửa mà bộ đọc câu chưa hiểu (docs/specs/drafting-v1/07-sua-bang-loi.md mục 10, cờ DRAFTING_SUA_LLM ở máy chủ). Mọi giá trị
 * trong câu được thay bằng nhãn ngay tại đây; mô hình chỉ ghép nhãn với ô. Không gửi giá trị đang có trong thẻ, không gửi lịch sử chat.
 */
import { goiLuu, type LayToken } from "@/lib/draft-luu";
import type { GiaTri, MauVanBan } from "@/lib/draft-form";
import { chuThuong, chuanGoc } from "@/lib/rieng-tu";
import { apDoi, coYSua, datGiaTri, hopO, nenHoi, noiToi, timGiaTri, type Doi, type KetSua, type Mieng, type NguCanhSua } from "@/lib/sua-loi";

type Gt = Extract<Mieng, { l: "gt" }>;
type Nhan = { tu: number; den: number; ten: string; m?: Gt; chu?: string };
export type CauNhan = { cau: string; nhan: Nhan[] };
const LOAI: Record<Gt["k"], string> = { tien: "TIEN", phan_tram: "PHAN_TRAM", ngay: "NGAY", thang: "THOI_GIAN", so_ngay: "THOI_GIAN", ky: "SO", so: "SO" };
const HOA = /(?<![\p{L}\p{N}])\p{Lu}[\p{L}\p{N}]*(?:\s+\p{Lu}[\p{L}\p{N}]*)*/gu;

/** null: câu này không được gửi (câu hỏi, có thông tin nhận dạng, dấu hiệu gian…) hoặc còn sót chữ số. */
export function thayGiaTri(cau: string, nc: NguCanhSua, v: GiaTri): CauNhan | null {
  const goc = chuanGoc(cau), che = chuThuong(goc);
  if (!nenHoi(cau, nc)) return null;
  const ds: Omit<Nhan, "ten">[] = timGiaTri(che).filter(({ m }) => m.k !== "ky" || m.v !== "1").map(({ tu, den, m }) => ({ tu, den, m }));
  const them = (tu: number, den: number) => { if (den > tu && !ds.some((d) => tu < d.den && d.tu < den)) ds.push({ tu, den, chu: goc.slice(tu, den) }); };
  // Chữ đang có trong các ô chữ của thẻ, rồi mọi chữ viết hoa không đứng đầu câu: có thể là tên người, nơi chốn
  for (const t of nc.mau.truong) {
    const x = t.kieu === "chon" || t.kieu === "tien" ? "" : chuThuong(chuanGoc((v[t.id] ?? "").trim()));
    if (/\p{L}{2}/u.test(x)) for (let i = che.indexOf(x); i >= 0; i = che.indexOf(x, i + x.length)) them(i, i + x.length);
  }
  for (const m of goc.matchAll(HOA)) if (!/(?:^|[.!?\n]\s*)$/.test(goc.slice(0, m.index)) || m[0].includes(" ")) them(m.index, m.index + m[0].length);
  ds.sort((a, b) => a.tu - b.tu);
  const dem: Record<string, number> = {};
  const nhan: Nhan[] = ds.map((d) => { const l = d.m ? LOAI[d.m.k] : "CHU"; dem[l] = (dem[l] ?? 0) + 1; return { ...d, ten: `[${l}_${dem[l]}]` }; });
  let ra = "", i = 0;
  for (const n of nhan) { ra += goc.slice(i, n.tu) + n.ten; i = n.den; }
  ra += goc.slice(i);
  return /\d/.test(ra.replace(/\[[A-Z_]+_\d+\]/g, "")) || ra.length > 400 ? null : { cau: ra, nhan };
}

const gon = (s: string) => s.toLowerCase().split(/\s+/).join(" ").trim();
const PHU_DINH = /(?<!\p{L})(?:không|ko|hông|khong|khỏi|khoi|miễn|mien|bỏ|đừng|dung|chẳng|chả|chưa)(?!\p{L})/iu;
/** Lựa chọn mang nghĩa "không" ("không tính lãi") phải có từ phủ định trong câu; lựa chọn khác và giá trị thì không được dựa trên cụm bị phủ định. */
const traiPhuDinh = (cau: string, trich: string, chon?: { ma: string; ten: string }) => (chon && /^khong/.test(chon.ma) ? !PHU_DINH.test(cau) : PHU_DINH.test(trich) && !(chon && PHU_DINH.test(chon.ten)));
/** Mô hình bỏ qua một vế có ý sửa: kết quả thiếu thì cũng là không dùng được. */
function boSot(cn: CauNhan, nc: NguCanhSua, trich: string[], daCo: Set<string>): boolean {
  const cau = gon(cn.cau);
  const boQua = (x: string) => noiToi(x).some((c) => c.ids.some((id) => nc.mau.truong.some((t) => t.id === id)) && !c.ids.some((id) => daCo.has(id)));
  return cau.split(/[,;.!?]| và /).map((x) => x.trim())
    .some((x) => !!x && (boQua(x) || (!/\[[a-z_]+_\d+\]/.test(x) && !trich.some((t) => t.includes(x) || x.includes(t)) && coYSua(x, nc))));
}
/** Đổi nhãn về giá trị và kiểm lại từ đầu, không tin máy chủ đã kiểm. Sai một chỗ thì null: bỏ cả kết quả. */
export function docKetQua(d: unknown, cn: CauNhan, nc: NguCanhSua, v: GiaTri): KetSua | null {
  const k = d as { viec?: unknown; doi?: unknown } | null;
  if (k?.viec === "khong" || k?.viec === "ngoai_o") return { kieu: k.viec };
  if (k?.viec !== "sua" || !Array.isArray(k.doi) || !k.doi.length) return null;
  const doi: Doi[] = [], cho: Extract<KetSua, { kieu: "hoi" }>[] = [], daCo = new Set<string>(), daDung = new Set<string>();
  const trich: string[] = [];
  for (const x of k.doi as { o?: unknown; gia_tri?: unknown; cach?: unknown; trich?: unknown }[]) {
    const t = nc.mau.truong.find((y) => y.id === x?.o);
    if (!t || t.dinh_danh || t.tinh || daCo.has(t.id)) return null;
    daCo.add(t.id);
    if (typeof x.trich !== "string" || !x.trich.trim() || !gon(cn.cau).includes(gon(x.trich))) return null;
    trich.push(gon(x.trich));
    const hoi = { kieu: "hoi" as const, gi: "gia_tri" as const, o: t.id, chon: [], doi: [], luat: null, sot: [] };
    if (x.cach === "chua_noi" && x.gia_tri === null) { cho.push(hoi); continue; }
    if (t.kieu === "chon") {
      const c = t.lua_chon?.find((y) => y.ma === x.gia_tri);
      if (x.cach !== "dat" || !c || traiPhuDinh(cn.cau, x.trich, c)) return null;
      if (c.ma === "khong" && t.id === "co_lai" && cn.nhan.some((y) => y.m?.k === "phan_tram")) return null;      // vẫn đang nêu một mức lãi
      doi.push({ id: t.id, v: x.gia_tri as string });
      continue;
    }
    const n = cn.nhan.find((y) => y.ten === x.gia_tri);
    if (!n || daDung.has(n.ten)) return null;
    daDung.add(n.ten);
    if (traiPhuDinh(cn.cau, x.trich)) return null;
    if (n.chu !== undefined) { if (t.kieu !== "chu" || x.cach !== "dat") return null; doi.push({ id: t.id, v: n.chu }); continue; }
    if (!hopO(t, n.m!)) return null;
    if (x.cach === "them_bot") { cho.push(hoi); continue; }
    if (x.cach !== "dat") return null;
    const r = datGiaTri(nc.mau, t, n.m!);
    if ("id" in r) doi.push(r); else cho.push({ ...hoi, gi: r.gi, chon: r.chon });
  }
  // Ô cha mà ô con đã nói rõ ("có lãi" khi đã có mức lãi) thì không coi là yêu cầu riêng
  const goi = doi.filter((d) => {
    if (!/^(?:co_lai|thoi_han_kieu)$/.test(d.id)) return true;
    const con = doi.filter((y) => y !== d);
    return !con.length || apDoi(nc.mau, { ...v, [d.id]: "" }, con)?.[d.id] !== d.v;
  });
  if (cho.length > 1 || boSot(cn, nc, trich, daCo)) return null;
  return cho.length ? { ...cho[0], doi: goi } : { kieu: "sua", doi: goi, luat: null, sot: [] };
}
/** Kết quả mô hình chỉ được thêm vào, không được trái với phần code đã hiểu. */
export function hopVoi(code: KetSua, moi: KetSua): boolean {
  if (code.kieu !== "sua" && code.kieu !== "hoi") return true;
  const co = moi.kieu === "sua" || moi.kieu === "hoi" ? moi.doi : [];
  return code.kieu === "sua" && code.doi.every((d) => co.some((x) => x.id === d.id && gon(x.v) === gon(d.v) && (x.ky ?? "") === (d.ky ?? "")));
}

export const CHO_MO_HINH_MS = 3000;
/** null: lỗi, quá 3 giây, hoặc kết quả không dùng được. */
export async function hoiMoHinh(cau: string, nc: NguCanhSua, v: GiaTri, token: LayToken): Promise<KetSua | null> {
  const cn = thayGiaTri(cau, nc, v);
  if (!cn) return null;
  let hen: ReturnType<typeof setTimeout> | undefined;
  const het = new Promise<null>((r) => { hen = setTimeout(() => r(null), CHO_MO_HINH_MS); });
  const r = await Promise.race([goiLuu<{ viec: unknown; doi: unknown }>(token, "POST", "edit", { loai: nc.mau.ma, cau: cn.cau }), het]);
  clearTimeout(hen);
  return r?.ok ? docKetQua(r.d, cn, nc, v) : null;
}
