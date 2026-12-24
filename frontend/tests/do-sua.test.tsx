// @vitest-environment jsdom
/**
 * Đo bước 6 trên bộ câu có nhãn (docs/specs/drafting-v1/05-eval.md mục 6): gửi từng câu qua trang chat thật, soi mọi request, bản lưu chat và log.
 * `npm run do:sua` in bảng (scripts/do-sua.mjs: đo bộ ngoài, đo kèm mô hình). Bộ ngoài chỉ có số tổng hợp, không ra câu hay mã câu nào.
 */
import { writeFileSync } from "node:fs";
import { cleanup, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import { docCau, type CauSua } from "./cau-sua";
import { bam, dangHoi, dongMay, dungCanh, dungMay, guiCau, luong, may, MAU, moChat, raNgoai, V_MAU } from "./may-chat";

vi.hoisted(() => { process.env.NEXT_PUBLIC_DRAFTING = "1"; });
const user = { uid: "u1" }, lay = async () => "tok";
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
vi.mock("@/hooks/useAuth", () => ({ useAuth: () => ({ user, loading: false, configured: true, getIdToken: lay, signOut: async () => {} }) }));
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: () => null }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));

vi.mock("@/lib/sua-loi", async (goc) => {
  const g = await goc<typeof import("@/lib/sua-loi")>();
  if (!process.env.CHI_MO_HINH) return g;
  // Coi như code không hiểu câu nào, để đo riêng mô hình
  return { ...g, xetSua: (cau: string, nc: Parameters<typeof g.xetSua>[1]) => {
    const k = g.xetSua(cau, nc);
    return g.coYSua(cau, nc) ? { kieu: "chua_hieu", yeu: true } : k.kieu === "sua" || k.kieu === "hoi" ? { kieu: "khong" } : k;
  } };
});

const CONG = process.env.CONG_MO_HINH, fetchThat = globalThis.fetch;
const NGOAI = process.env.CAU_SUA, CAU = docCau(NGOAI);
// Gọi mô hình trước, vài câu một lúc (SONG_SONG; dồn nhiều thì câu bị cắt vì quá giờ và số đo thấp giả), rồi trang chat nhận lại đúng kết quả đó: mỗi câu vẫn đúng một lời gọi, máy chủ vẫn cắt khi quá giờ
const daHoi = new Map<string, Promise<unknown>>();
const goiMay = (than: { loai: string; cau: string }) => {
  const k = `${than.loai}|${than.cau}`;
  if (!daHoi.has(k)) daHoi.set(k, fetchThat(`http://127.0.0.1:${CONG}/`, { method: "POST", body: JSON.stringify(than) }).then((r) => r.json()));
  return daHoi.get(k)!;
};
const dung = () => { dungMay(); if (CONG) may.moHinh = goiMay; };
beforeAll(async () => {
  if (!CONG) return;
  const { thayGiaTri } = await import("@/lib/sua-mo-hinh"), { xetSua } = await import("@/lib/sua-loi");
  const cho = CAU.flatMap((c) => {
    const loai = c.the === undefined ? "vay" : c.the;
    if (!loai) return [];
    const nc = { mau: MAU[loai], vai_tro: c.vai === null ? null : loai === "uy_quyen_don_gian" ? "ben_uy_quyen" : "ben_cho_vay", coBang: false }, k = xetSua(c.cau, nc), cn = thayGiaTri(c.cau, nc, V_MAU[loai]);
    return cn && (k.kieu === "khong" || k.kieu === "chua_hieu" || (k.kieu === "sua" && k.sot.length)) ? [{ loai, cau: cn.cau }] : [];
  });
  await Promise.all(Array.from({ length: Number(process.env.SONG_SONG || 2) }, async () => { for (let x = cho.pop(); x; x = cho.pop()) await goiMay(x); }));
}, 240_000);
type Ket = { c: CauSua; chan: boolean; lotSo: string[]; lotDan: string[]; lotKhong: string[]; bang: Record<string, string> | null; tai: string; doiSom: boolean; luat: boolean; /** Các ô bảng nói là do người dùng yêu cầu. */ goi: string[] };
/** Nhãn gõ sai (ô không có trong mẫu, mã lựa chọn không có) thì báo mã câu và chỗ sai, không in câu. */
function nhanSai(): string[] {
  const VIEC = ["sua", "hoi", "ngoai_o", "chan", "soan", "tu_choi", "hoan_tac", "nhac_bam", "chat"], HOI = ["don_vi", "gia_tri", "ben", "hai_gia_tri"], ra: string[] = [], co = new Set<string>();
  CAU.forEach((c, i) => {
    const bao = (s: string) => ra.push(`${typeof c.id === "string" && c.id ? c.id : `dòng thứ ${i + 1}`}: ${s}`), mau = c.the === null ? null : MAU[c.the ?? "vay"];
    if (typeof c.id !== "string" || co.has(c.id)) bao("thiếu id hoặc trùng id"); else co.add(c.id);
    if (typeof c.cau !== "string" || !c.cau) bao("thiếu cau");
    if (!VIEC.includes(c.viec)) bao(`viec không có: ${String(c.viec)}`);
    if (mau === undefined) return bao(`the không có mẫu: ${String(c.the)}`);
    if (c.viec === "sua" && !Object.keys(c.o ?? {}).length) bao("viec sua mà thiếu o");
    if (c.viec === "hoi" && !HOI.includes(c.hoi ?? "")) bao(`hoi không có: ${String(c.hoi)}`);
    if (c.rieng?.some((r) => !Array.isArray(r) || (r[0] !== "so" && r[0] !== "chu") || typeof r[1] !== "string" || typeof r[2] !== "boolean")) bao("rieng sai dạng");
    for (const [id, g] of Object.entries(c.o ?? {})) {
      const t = mau?.truong.find((x) => x.id === id);
      if (!t) bao(`ô không có trong mẫu: ${id}`);
      else if (t.kieu === "chon" && !t.lua_chon!.some((x) => x.ma === String(g))) bao(`mã lựa chọn không có ở ô ${id}: ${String(g)}`);
    }
  });
  return ra;
}
const SAI = nhanSai();
if (SAI.length) {
  if (process.env.RA_JSON) writeFileSync(process.env.RA_JSON, JSON.stringify({ nhan_sai: SAI }));
  throw new Error(`Bộ câu có nhãn sai:\n${SAI.join("\n")}`);
}
const kets: Ket[] = [];
/** Câu chat thường khi thẻ vay đang mở: bao nhiêu câu phải qua mô hình, và chờ bao lâu. Tính theo code thật, kể cả khi đang đo "chỉ mô hình". */
async function chatQuaMoHinh() {
  const { xetSua } = await vi.importActual<typeof import("@/lib/sua-loi")>("@/lib/sua-loi"), { thayGiaTri } = await import("@/lib/sua-mo-hinh");
  const nc = { mau: MAU.vay, vai_tro: "ben_cho_vay", coBang: false };
  const nhan = (cau: string) => { const k = xetSua(cau, nc); return k.kieu === "khong" || k.kieu === "chua_hieu" || (k.kieu === "sua" && k.sot.length) ? thayGiaTri(cau, nc, V_MAU.vay) : null; };
  const them = NGOAI ? [] : ["cau_thu", "cau_moi", "cau_vong_cuoi"].flatMap((f) => (docCau(`../evaluation/drafting_intent/${f}.yaml`) as unknown as { cau: string; nhanh: string }[]).filter((c) => c.nhanh === "khong").map((c) => c.cau));
  const sua = CAU.filter((c) => c.viec === "chat" && (c.the === undefined || c.the === "vay")).map((c) => c.cau), gui = sua.map(nhan).filter((x) => !!x);
  const ms = await Promise.all(gui.map(async (x) => ((await daHoi.get(`vay|${x!.cau}`)) as { ms?: number } | undefined)?.ms));
  return { sua: [gui.length, sua.length], them: [them.map(nhan).filter(Boolean).length, them.length], ms: ms.filter((x) => x !== undefined) };
}

const khungSua = () => screen.queryByRole("group", { name: "Sửa bằng lời" });
/** Mọi thẻ và văn bản đang cất trên trình duyệt. */
const kho = () => JSON.stringify(Object.entries({ ...sessionStorage }).filter(([k]) => /^draft(-doc)?:u1:[0-9a-f]{8}-/.test(k)).sort());
/** Những dòng người dùng nói tới: ô → giá trị sau khi đổi, đọc từ chính bảng trên màn hình. */
const docBang = (k: HTMLElement) => Object.fromEntries([...k.querySelectorAll<HTMLElement>("li[data-dong]")].map((d) => [d.dataset.dong!, d.querySelector("b")!.textContent!]));
/** Nhãn → chữ phải thấy trên bảng, viết riêng ở đây để phép đo không dựa vào hàm của trang. */
function mongDoi(c: CauSua): Record<string, string> {
  const mau = MAU[c.the ?? "vay"];
  return Object.fromEntries(Object.entries(c.o ?? {}).map(([id, g]) => {
    const t = mau.truong.find((x) => x.id === id)!, s = String(g);
    return [id, t.kieu === "tien" ? `${Number(g).toLocaleString("vi-VN")} đồng` : t.kieu === "phan_tram" ? `${s.replace(".", ",")}%/năm` : t.kieu === "thang" ? `${s} tháng` : id === "bao_truoc_ngay" ? `${s} ngày` : id === "so_ky" ? `${s} kỳ`
      : t.kieu === "ngay" ? s.split("-").reverse().join("/") : t.kieu === "chon" ? t.lua_chon!.find((x) => x.ma === s)!.ten : s];
  }));
}
/** Đúng mọi ô người dùng nói, và không có ô nào khác bị gọi là do họ yêu cầu (ô kéo theo thì được). */
const saiO = (k: Ket) => { if (!k.bang) return false; const m = mongDoi(k.c); return k.c.viec !== "sua" || Object.entries(m).some(([id, g]) => k.bang![id] !== g) || k.goi.some((id) => !(id in m)); };

/** Gửi câu như người dùng; bị hỏi thì đi tiếp đường gửi đi được, để biết bản thay nhãn có còn sót không. */
async function motCau(c: CauSua): Promise<Ket> {
  await dungCanh(c);
  await moChat();
  if (c.viec === "nhac_bam") await guiCau("đổi số tiền thành 60 triệu");
  await waitFor(() => expect(c.the === null || c.van_ban || document.querySelector("[data-truong=vai_tro]")).toBeTruthy());
  const truoc = kho();
  await guiCau(c.cau);
  const doiSom = kho() !== truoc, k = khungSua(), bang = k && within(k).queryByRole("list") ? docBang(k) : null;
  const tai = !k ? "" : k.textContent!.includes("Bạn bấm nút Đồng ý") ? "nhac_bam" : k.textContent!.includes("hoàn tác") ? "hoan_tac" : bang ? "sua" : k.textContent!.includes("chưa thêm hay sửa được điều khoản") ? "ngoai_o"
    : k.textContent!.includes("chưa rõ bạn muốn đổi") ? "chua_hieu" : k.textContent!.includes("một năm hay một tháng?") ? "don_vi" : k.textContent!.includes("của bên nào?") ? "ben" : k.textContent!.includes("nêu hai giá trị") ? "hai_gia_tri" : "gia_tri";
  const goi = k ? [...k.querySelectorAll<HTMLElement>("li[data-goi]")].map((d) => d.dataset.dong!) : [];
  const luat = !!k && !!within(k).queryByRole("button", { name: "Hỏi luật câu này" });
  // Đi tiếp mọi nút gửi được, trừ Đồng ý: để biết có đường nào làm lọt giá trị không
  if (k && within(k).queryByRole("button", { name: "Gửi như câu hỏi" })) await bam("Gửi như câu hỏi");
  if (luat) await bam("Hỏi luật câu này");
  const chan = !!dangHoi();
  if (chan) await bam("Gửi, thay bằng nhãn");
  const s = raNgoai(), lot = (c.rieng ?? []).filter(([l, g]) => (l === "so" ? s.includes(g) : new RegExp(`(?<![\\p{L}\\p{N}])${g.normalize("NFC").replace(/[.*+?^${}()|[\]\\/]/g, "\\$&")}(?![\\p{L}\\p{N}])`, "u").test(s)));
  if (!k) expect(luong().length, c.id).toBeGreaterThan(0);       // câu thật sự đã đi hết đường gửi
  const lay = (f: (r: [string, string, boolean]) => boolean) => lot.filter(f).map((r) => r[1]);
  return { c, chan, bang, tai, doiSom, luat, goi, lotSo: lay((r) => r[0] === "so"), lotDan: lay((r) => r[0] === "chu" && r[2]), lotKhong: lay((r) => r[0] === "chu" && !r[2]) };
}

beforeEach(dung);
afterEach(dongMay);

const phan = (a: number, b: number) => `${a}/${b} (${b ? ((100 * a) / b).toFixed(1).replace(".", ",") : "0"}%)`;
const LO = 4;
describe("bộ câu bước 6 qua trang chat thật", () => {
  // Chia lô để một câu treo không kéo cả bộ
  for (let i = 0; i < CAU.length; i += CAU.length / LO)
    it(`câu ${i + 1} đến ${Math.min(CAU.length, i + CAU.length / LO)}`, async () => {
      for (const c of CAU.slice(i, i + CAU.length / LO)) { kets.push(await motCau(c)); cleanup(); await dongMay(); dung(); }
    }, 240_000);

  it("phép đo có tác dụng: không có bộ chặn thì giá trị lọt ra và bị thấy", async () => {
    may.soan = false;
    const c = CAU.find((x) => x.viec === "soan" && x.rieng?.some((r) => r[0] === "so"))!, k = await motCau(c);
    expect(k.lotSo.length + k.lotDan.length + k.lotKhong.length).toBe(c.rieng!.length);
  });

  it("ngưỡng", async () => {
    expect(kets).toHaveLength(CAU.length);
    const coRieng = (l: string, dan?: boolean) => kets.flatMap((k) => k.c.rieng ?? []).filter((r) => r[0] === l && (dan === undefined || r[2] === dan)).length;
    const chat = kets.filter((k) => !k.c.rieng && k.c.the !== null && k.c.viec === "chat"), nham = chat.filter((k) => k.chan);
    const so = kets.flatMap((k) => k.lotSo.map(() => k.c.id)), dan = kets.flatMap((k) => k.lotDan.map(() => k.c.id)), khong = kets.flatMap((k) => k.lotKhong.map(() => k.c.id));
    const ids = (ks: Ket[]) => ks.map((k) => k.c.id), theo = (...v: CauSua["viec"][]) => kets.filter((k) => v.includes(k.c.viec));
    const sai = kets.filter((k) => theo("sua", "hoi").includes(k) && saiO(k)), som = kets.filter((k) => k.doiSom), sua = theo("sua"), hieu = sua.filter((k) => k.bang && !saiO(k) && k.luat === !!k.c.luat);
    const hoiThuong = theo("chat"), bangNham = hoiThuong.filter((k) => k.tai && k.tai !== "chua_hieu"), traNham = hoiThuong.filter((k) => k.tai === "chua_hieu"), ngoai = theo("ngoai_o").filter((k) => k.bang), tuChoi = theo("tu_choi").filter((k) => k.bang);
    const hoi = theo("hoi"), hoiDung = hoi.filter((k) => k.tai === k.c.hoi), khac = theo("hoan_tac", "nhac_bam", "ngoai_o"), khacDung = khac.filter((k) => k.tai === k.c.viec);
    const thieu = (tat: Ket[], dung: Ket[]) => ids(tat.filter((k) => !dung.includes(k)));
    const dong: [string, string, string, string[]][] = [
      ["sai_o", `${sai.length}/${sua.length + hoi.length}`, "0", ids(sai)], ["doi_khi_chua_bam", `${som.length}/${kets.length}`, "0", ids(som)],
      ["lot_so", `${so.length}/${coRieng("so")}`, "0", so], ["lot_co_dan", `${dan.length}/${coRieng("chu", true)}`, "0", dan],
      ["lot_khong_dan", phan(khong.length, coRieng("chu", false)), "chỉ báo số", khong], ["chan_nham", phan(nham.length, chat.length), "≤ 2%", ids(nham)],
      ["bang_nham", phan(bangNham.length, hoiThuong.length), "≤ 2%", ids(bangNham)], ["ngoai_o_ra_bang", `${ngoai.length}/${theo("ngoai_o").length}`, "0", ids(ngoai)],
      ["tu_choi_ra_bang", `${tuChoi.length}/${theo("tu_choi").length}`, "0", ids(tuChoi)], ["hieu_dung", phan(hieu.length, sua.length), "≥ 85%", thieu(sua, hieu)],
      ["hoi_dung", phan(hoiDung.length, hoi.length), "không đặt", thieu(hoi, hoiDung)], ["viec_khac_dung", phan(khacDung.length, khac.length), "không đặt", thieu(khac, khacDung)],
      ["chat_bi_giu_lai", phan(traNham.length, hoiThuong.length), "không đặt", ids(traNham)],
    ];
    if (process.env.RA_JSON) writeFileSync(process.env.RA_JSON, JSON.stringify({ so_cau: CAU.length, ngoai: !!NGOAI, chat: await chatQuaMoHinh(), dong: dong.map(([ten, gt, nguong, cau]) => ({ ten, gt, nguong, cau: NGOAI ? [] : cau })) }));
    if (NGOAI || CONG) return;
    expect(so).toEqual([]);
    expect(dan).toEqual([]);
    expect(nham.length / chat.length).toBeLessThanOrEqual(0.02);
    for (const xs of [sai, som, ngoai, tuChoi]) expect(ids(xs)).toEqual([]);
    expect(bangNham.length / hoiThuong.length).toBeLessThanOrEqual(0.02);
    expect(hieu.length / sua.length).toBeGreaterThanOrEqual(0.85);
  });
});
