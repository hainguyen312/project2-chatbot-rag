// @vitest-environment jsdom
/**
 * Đo bước 6 trên bộ câu có nhãn (docs/specs/drafting-v1/05-eval.md mục 6): gửi từng câu qua trang chat thật, soi mọi request, bản lưu chat và log.
 * `npm run do:sua` in bảng. Đo bộ câu khác: CAU_SUA=<đường dẫn> npm run do:sua, khi đó chỉ in số tổng hợp, không in câu nào.
 */
import { mkdirSync, writeFileSync } from "node:fs";
import { cleanup } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { docCau, type CauSua } from "./cau-sua";
import { bam, dangHoi, dongMay, dungCanh, dungMay, guiCau, luong, may, moChat, raNgoai } from "./may-chat";

vi.hoisted(() => { process.env.NEXT_PUBLIC_DRAFTING = "1"; });
const user = { uid: "u1" }, lay = async () => "tok";
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
vi.mock("@/hooks/useAuth", () => ({ useAuth: () => ({ user, loading: false, configured: true, getIdToken: lay, signOut: async () => {} }) }));
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: () => null }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));

const NGOAI = process.env.CAU_SUA, CAU = docCau(NGOAI);
type Ket = { c: CauSua; chan: boolean; lotSo: string[]; lotDan: string[]; lotKhong: string[] };
const kets: Ket[] = [];

/** Gửi câu như người dùng; bị hỏi thì đi tiếp đường gửi đi được, để biết bản thay nhãn có còn sót không. */
async function motCau(c: CauSua): Promise<Ket> {
  await dungCanh(c);
  await moChat();
  await guiCau(c.cau);
  const chan = !!dangHoi();
  if (chan) await bam("Gửi, thay bằng nhãn");
  const s = raNgoai(), lot = (c.rieng ?? []).filter(([l, g]) => (l === "so" ? s.includes(g) : new RegExp(`(?<![\\p{L}\\p{N}])${g.normalize("NFC").replace(/[.*+?^${}()|[\]\\/]/g, "\\$&")}(?![\\p{L}\\p{N}])`, "u").test(s)));
  if (c.viec !== "sua" && c.viec !== "hoi") expect(luong().length, c.id).toBeGreaterThan(0);       // câu thật sự đã đi hết đường gửi
  const lay = (f: (r: [string, string, boolean]) => boolean) => lot.filter(f).map((r) => r[1]);
  return { c, chan, lotSo: lay((r) => r[0] === "so"), lotDan: lay((r) => r[0] === "chu" && r[2]), lotKhong: lay((r) => r[0] === "chu" && !r[2]) };
}

beforeEach(dungMay);
afterEach(dongMay);

const phan = (a: number, b: number) => `${a}/${b} (${b ? ((100 * a) / b).toFixed(1).replace(".", ",") : "0"}%)`;
const LO = 4;
describe("bộ câu bước 6 qua trang chat thật", () => {
  // Chia lô để một câu treo không kéo cả bộ
  for (let i = 0; i < CAU.length; i += CAU.length / LO)
    it(`câu ${i + 1} đến ${Math.min(CAU.length, i + CAU.length / LO)}`, async () => {
      for (const c of CAU.slice(i, i + CAU.length / LO)) { kets.push(await motCau(c)); cleanup(); await dongMay(); dungMay(); }
    }, 60_000);

  it("phép đo có tác dụng: không có bộ chặn thì giá trị lọt ra và bị thấy", async () => {
    may.soan = false;
    const c = CAU.find((x) => x.viec === "soan" && x.rieng?.some((r) => r[0] === "so"))!, k = await motCau(c);
    expect(k.lotSo.length + k.lotDan.length + k.lotKhong.length).toBe(c.rieng!.length);
  });

  it("ngưỡng", () => {
    expect(kets).toHaveLength(CAU.length);
    const coRieng = (l: string, dan?: boolean) => kets.flatMap((k) => k.c.rieng ?? []).filter((r) => r[0] === l && (dan === undefined || r[2] === dan)).length;
    const chat = kets.filter((k) => !k.c.rieng && k.c.the !== null && k.c.viec === "chat"), nham = chat.filter((k) => k.chan);
    const so = kets.flatMap((k) => k.lotSo.map(() => k.c.id)), dan = kets.flatMap((k) => k.lotDan.map(() => k.c.id)), khong = kets.flatMap((k) => k.lotKhong.map(() => k.c.id));
    const dong: [string, string, string, string[]][] = [
      ["lot_so", `${so.length}/${coRieng("so")}`, "0", so], ["lot_co_dan", `${dan.length}/${coRieng("chu", true)}`, "0", dan],
      ["lot_khong_dan", phan(khong.length, coRieng("chu", false)), "chỉ báo số", khong], ["chan_nham", phan(nham.length, chat.length), "≤ 2%", nham.map((k) => k.c.id)],
    ];
    const chu = [`${CAU.length} câu, ${NGOAI ? "bộ ngoài" : "bộ dev"}, không gọi mô hình nào`, ...dong.map(([ten, gt, ng, ids]) => `${ten.padEnd(18)} ${gt.padEnd(16)} ngưỡng ${ng}${NGOAI || !ids.length ? "" : `   ${ids.join(" ")}`}`)].join("\n");
    if (process.env.IN_BANG) { mkdirSync(".do-sua", { recursive: true }); writeFileSync(".do-sua/bang.txt", chu); process.stdout.write(`\n${chu}\n`); }
    if (NGOAI) return;
    expect(so).toEqual([]);
    expect(dan).toEqual([]);
    expect(nham.length / chat.length).toBeLessThanOrEqual(0.02);
  });
});
