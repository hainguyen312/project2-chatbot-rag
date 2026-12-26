// @vitest-environment jsdom
/** Tải Word rồi mở lại (docs/specs/drafting-v1/03-thiet-ke.md mục 13): đủ 8 loại, file bị sửa, hỏng, quá lớn. Dữ liệu giả. */
import * as docx from "docx";
import { strFromU8, strToU8, unzipSync, zipSync } from "fflate";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { dungVanBan } from "@/lib/draft-build";
import { docVanBan, type Ban } from "@/lib/draft-doc";
import { taiLieu } from "@/lib/draft-docx";
import { conThieu, hieuLuc, kiem, kyLai, type GiaTri, type MauVanBan } from "@/lib/draft-form";
import { CHU_TEP, TOI_DA_TEP, catTep, docTep, dungBan, hopMau, oNgoaiTep, thuocTinh } from "@/lib/draft-tep";
import { V_MAU } from "./may-chat";
import { MAU_MOI } from "./mau-moi";
import NO from "./fixtures/draft-xac-nhan-no.json";
import UQ from "./fixtures/draft-uy-quyen.json";
import VAY from "./fixtures/draft-vay.json";

const DU = (p: string, i: number): GiaTri => ({ [`${p}_nam_sinh`]: `19${70 + i}`, [`${p}_can_cuoc`]: `00118000000${i}`, [`${p}_dia_chi`]: `số ${i} "phố" <Thử> & {so_tien}, phường Đoài`, [`${p}_dien_thoai`]: `090000000${i}` });
const CAC: [string, MauVanBan, GiaTri][] = [
  ["vay", VAY as unknown as MauVanBan, { ...V_MAU.vay, ...DU("cho_vay", 1), ...DU("vay", 2), so_tai_khoan: "19031234567018", ngan_hang: "Ngân hàng Ví Dụ", muc_dich: "sửa   nhà", noi_ky: "Hà Nội", lai_suat: "1,2", [kyLai("lai_suat")]: "thang" }],
  ["xac_nhan_no", NO as unknown as MauVanBan, { ...V_MAU.xac_nhan_no, ...DU("cho_vay", 1), ...DU("vay", 2), noi_ky: "Hà Nội" }],
  ["uy_quyen_don_gian", UQ as unknown as MauVanBan, { ...V_MAU.uy_quyen_don_gian, ...DU("uq", 1), ...DU("duq", 2) }],
  ...Object.entries(MAU_MOI).map(([ma, m]): [string, MauVanBan, GiaTri] => [ma, m.mau, m.day_du]),
];
const LUC = "2026-12-26T05:00:00.000Z";
const banCua = (mau: MauVanBan, v: GiaTri, so = 2): Ban => ({ ...dungBan(mau, { v, nguon: {}, vai_tro: mau.vai_tro[1].ma }), so, luc: LUC });
async function word(mau: MauVanBan, b: Ban, rieng?: { name: string; value: string }[]) {
  const s = await docx.Packer.toBase64String(taiLieu(docx, b.khoi, mau.ten, rieng ?? await thuocTinh(mau.ma, b)));
  return Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
}
const tep = (b: Uint8Array | string) => { const u = typeof b === "string" ? strToU8(b) : b; return { size: u.length, arrayBuffer: async () => u.slice().buffer } as unknown as Blob; };
/** Sửa một phần trong file rồi đóng gói lại, như Word làm khi lưu. */
function doi(b: Uint8Array, f: string, g: (s: string) => string) { const z = unzipSync(b); z[f] = strToU8(g(strFromU8(z[f]))); return zipSync(z); }
const cauLoi = (p: Promise<unknown>) => p.then(() => "không báo lỗi", (e: Error) => e.message);
beforeEach(() => sessionStorage.clear());

it("đủ 8 loại", () => expect(CAC.map(([ma]) => ma).sort()).toEqual(["ban_xe", "dat_coc", "dich_vu", "mua_ban", "thue_nha", "uy_quyen_don_gian", "vay", "xac_nhan_no"]));

describe.each(CAC)("%s", (ma, mau, v) => {
  it("tải rồi mở lại: đúng mọi ô có trong văn bản, đúng loại, vai, phiên bản mẫu, số bản; dựng lại ra đúng văn bản", async () => {
    const b = banCua(mau, v), t = await docTep(tep(await word(mau, b)));
    expect(t).toMatchObject({ loai: ma, vai_tro: mau.vai_tro[1].ma, phien_ban_mau: mau.phien_ban, so: 2, luc: LUC, sua_word: false });
    const ngoai = oNgoaiTep(mau, v).map((o) => o.id), { x, hien } = hieuLuc(mau, v), moi = hieuLuc(mau, t.v).x;
    expect(ngoai).toEqual({ ban_xe: ["chu_xe", "vuong_mac"], uy_quyen_don_gian: ["thu_lao"] }[ma] ?? []);
    for (const o of hien) expect(moi[o.id], o.id).toBe(ngoai.includes(o.id) ? "" : x[o.id]);
    expect(dungVanBan(mau, t.v)).toEqual(b.khoi);
    const h = hopMau(mau, t);
    expect(h).toMatchObject({ doi_mau: false, bo: 0, vai_tro: mau.vai_tro[1].ma });
    expect(catTep("u1", "x", mau, t, h)).toBe(true);
    expect(docVanBan("u1", "x")!.ban).toMatchObject([{ so: 2, tai: "xong", tu_tep: true, khoi: b.khoi }]);
  });

  it("dữ liệu đi kèm không đổi chữ nào trong thân, đầu và chân trang; chỉ có ô đang hiện và có trong văn bản", async () => {
    const an = Object.fromEntries(mau.truong.filter((o) => o.kieu === "chu").map((o) => [o.id, v[o.id] || "CHUANZQ"]));      // ô ẩn còn chữ cũ
    const b = banCua(mau, { ...an, ...v }), co = unzipSync(await word(mau, b)), khong = unzipSync(await word(mau, b, []));
    for (const f of Object.keys(khong).filter((n) => /^word\/(document|header\d|footer\d)\.xml$/.test(n))) expect(strFromU8(co[f]), f).toBe(strFromU8(khong[f]));
    const hien = new Set(hieuLuc(mau, b.v).hien.map((o) => o.id));
    for (const k of Object.keys(b.tep!)) expect(hien.has(k.split(":")[0]), k).toBe(true);
    for (const n of Object.keys(co).filter((x) => x !== "word/document.xml")) for (const g of ["CHUANZQ", v.vay_ho_ten, v.ban_ho_ten].filter(Boolean)) expect(strFromU8(co[n]).includes(g), `${g} trong ${n}`).toBe(false);
  });

  it("Word tách chữ và lưu lại thì vẫn coi là chưa sửa; sửa một chữ thì biết", async () => {
    const goc = await word(mau, banCua(mau, v));
    const tach = doi(goc, "word/document.xml", (s) => s.replace(/<w:r>(<w:rPr>.*?<\/w:rPr>)?<w:t( xml:space="preserve")?>([^<]{2})([^<]+)<\/w:t><\/w:r>/g, (_, p = "", __, a, c) => `<w:r>${p}<w:t xml:space="preserve">${a}</w:t></w:r><w:proofErr w:type="spellStart"/><w:r>${p}<w:t xml:space="preserve">${c}</w:t></w:r>`));
    expect(tach.length).not.toBe(goc.length);
    expect((await docTep(tep(tach))).sua_word).toBe(false);
    const sua = await docTep(tep(doi(goc, "word/document.xml", (s) => s.replace("Điều 1.", "Điều một."))));
    const suaKhac = await docTep(tep(doi(goc, "word/document.xml", (s) => s.replace("CỘNG HÒA", "CONG HOA"))));
    expect([sua.sua_word, suaKhac.sua_word]).toContain(true);
    expect(suaKhac.v).toEqual((await docTep(tep(goc))).v);
  });
});

describe("file không mở được", () => {
  const mau = CAC[0][1], b = () => banCua(mau, CAC[0][2]);
  it("không phải do web tạo: chữ thường, Word khác, zip khác, Word đã bị bỏ dữ liệu", async () => {
    for (const f of [tep("chào"), tep(""), tep("%PDF-1.7"), tep(zipSync({ "a.txt": strToU8("x") })), tep(await word(mau, b(), [])), tep(await word(mau, b(), [{ name: "Khac", value: "1" }]))]) expect(await cauLoi(docTep(f))).toBe(CHU_TEP.khong_phai);
  });
  it("hỏng: cắt cụt, nội dung nén sai, XML sai", async () => {
    const w = await word(mau, b());
    expect(await cauLoi(docTep(tep(w.slice(0, w.length / 2))))).toBe(CHU_TEP.hong);
    const nat = w.slice(); nat.fill(255, 60, 3000);
    expect(await cauLoi(docTep(tep(nat)))).toBe(CHU_TEP.hong);
    expect(await cauLoi(docTep(tep(doi(w, "word/document.xml", (s) => s.slice(0, 500)))))).toBe(CHU_TEP.hong);
  });
  it("quá lớn: từ chối trước khi đọc; nén nhỏ mà bung ra rất lớn cũng dừng", async () => {
    const doc = vi.fn();
    expect(await cauLoi(docTep({ size: TOI_DA_TEP + 1, arrayBuffer: doc } as unknown as Blob))).toBe(CHU_TEP.qua_lon);
    expect(doc).not.toHaveBeenCalled();
    const bom = zipSync({ "word/document.xml": new Uint8Array(21 * 1024 * 1024) });
    expect(bom.length).toBeLessThan(100_000);
    expect(await cauLoi(docTep(tep(bom)))).toBe(CHU_TEP.qua_lon);
  });
  it("dữ liệu bị sửa, thiếu một đoạn", async () => {
    const w = await word(mau, b());
    expect(await cauLoi(docTep(tep(doi(w, "docProps/custom.xml", (s) => s.replace(/(vnlaw_du_lieu_002.*?<vt:lpwstr>)(.)/, (_, a, c) => a + (c === "A" ? "B" : "A"))))))).toBe(CHU_TEP.bi_sua);
    expect(await cauLoi(docTep(tep(await word(mau, b(), (await thuocTinh("vay", b())).slice(0, -1)))))).toBe(CHU_TEP.bi_sua);
  });
  it("vân tay đúng nhưng nội dung lạ: ô lạ, vai lạ thì từ chối; giá trị sai thì thẻ báo lỗi và không cho tạo", async () => {
    const mo = async (doiBan: Partial<Ban>) => docTep(tep(await word(mau, b(), await thuocTinh("vay", { ...b(), ...doiBan }))));
    for (const x of [{ tep: { o_la: "x" } }, { tep: { "so_tien:ky": "nam" } }, { vai_tro: "ben_la" }] as Partial<Ban>[]) { const t = await mo(x); expect(() => hopMau(mau, t)).toThrow(CHU_TEP.bi_sua); }
    for (const x of [{ tep: { so_tien: 5 } as unknown as GiaTri }, { so: 0 }, { luc: "hôm qua" }, { tep: { muc_dich: "x".repeat(6000) } }]) expect(await cauLoi(mo(x))).toBe(CHU_TEP.bi_sua);
    expect(await cauLoi(docTep(tep(await word(mau, b(), await thuocTinh("../../x", b())))))).toBe(CHU_TEP.bi_sua);
    const h = hopMau(mau, await mo({ tep: { ...b().tep, cho_vay_can_cuoc: "abc", lai_suat: "95", [kyLai("lai_suat")]: "nam" } }));
    const k = kiem(mau, { v: h.v, nguon: {}, vai_tro: h.vai_tro }, "2026-12-26");
    expect(Object.keys(k.loi)).toEqual(expect.arrayContaining(["cho_vay_can_cuoc", "lai_suat"]));
    expect(conThieu(k)).toBeGreaterThan(0);
  });
  it("mẫu đã đổi phiên bản: báo, bỏ ô không còn và đếm", async () => {
    const t = await docTep(tep(await word(mau, b()))), moi = { ...mau, phien_ban: mau.phien_ban + 1, truong: mau.truong.filter((o) => o.id !== "muc_dich") };
    const h = hopMau(moi, t);
    expect(h).toMatchObject({ doi_mau: true, bo: 1 });
    expect("muc_dich" in h.v).toBe(false);
  });
});
