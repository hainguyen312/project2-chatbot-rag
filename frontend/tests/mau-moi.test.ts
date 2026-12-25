/** Các mẫu thêm sau vay, xác nhận nợ, uỷ quyền: những điều mọi mẫu phải có. Dữ liệu ở mau-moi.ts. */
import * as docx from "docx";
import { strFromU8, unzipSync } from "fflate";
import { mkdirSync, writeFileSync } from "node:fs";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { bangChu, banGui, cachIn, chuThuan, dungVanBan, phanLuu } from "@/lib/draft-build";
import { taiLieu } from "@/lib/draft-docx";
import { conThieu, dienSan, dung, hieuLuc, kiem, type GiaTri } from "@/lib/draft-form";
import { MAU_MOI, PII } from "./mau-moi";

const NAY = "2026-12-26";
const DINH_DANH = /_(ho_ten|nam_sinh|can_cuoc|dia_chi|dien_thoai)$/;

let mang: ReturnType<typeof vi.fn>;
beforeEach(() => { mang = vi.fn(); vi.stubGlobal("fetch", mang); vi.stubGlobal("XMLHttpRequest", mang); vi.stubGlobal("WebSocket", mang); });
afterEach(() => { expect(mang, "điền, kiểm, dựng, che không được gọi mạng").not.toHaveBeenCalled(); vi.unstubAllGlobals(); });

describe.each(Object.entries(MAU_MOI))("%s", (_ma, m) => {
  const { mau, day_du: NEN } = m, [[vaiA, a], [vaiB, b]] = m.vai;
  const chu = (v: GiaTri) => chuThuan(dungVanBan(mau, v));
  const loi = (v: GiaTri) => kiem(mau, { v, nguon: {}, vai_tro: vaiA }, NAY);
  let xs: GiaTri[] = [NEN];
  for (const t of mau.truong) if (t.kieu === "chon") xs = xs.flatMap((v) => (dung(t.khi, hieuLuc(mau, v).x) ? t.lua_chon!.filter((c) => !c.chan).map((c) => ({ ...v, [t.id]: c.ma })) : [v]));
  const TRONG = Object.fromEntries(mau.truong.filter((t) => !t.bat_buoc).map((t) => [t.id, ""]));

  it("mức nháp: chủ dự án chưa duyệt, văn bản nào cũng có dòng báo", () => {
    expect(mau.muc).toBe("nhap");
    expect(dungVanBan(mau, NEN)[0]).toEqual({ k: "muc", chu: "Mẫu nháp, chưa được người có chuyên môn luật duyệt" });
  });

  it("mọi cách chọn, điền đủ hay bỏ trống ô tuỳ chọn: đủ điều, không sót dấu mẫu, dẫn đúng số khoản", () => {
    expect(xs.length).toBe(m.so_to_hop);
    for (const day of [true, false]) for (const g of xs) {
      const v = day ? g : { ...g, ...TRONG }, kq = kiem(mau, { v, nguon: {}, vai_tro: vaiA }, NAY), ks = dungVanBan(mau, v), s = chuThuan(ks);
      expect(kq.loi).toEqual({});
      expect(conThieu(kq)).toBe(0);
      if (/[{}]|undefined|null|NaN| {2}|\.\.(?!\.)| \.| ,/.test(s)) throw new Error(s.match(/.{0,60}([{}]|undefined|null|NaN| {2}|\.\.| \.| ,).{0,60}/)![0]);
      const dieu = ks.filter((k) => k.k === "dieu"), so = new Set(ks.filter((k) => k.k === "khoan").map((k) => k.so));
      expect(dieu.length).toBe(mau.dieu_khoan.length);
      for (const d of dieu) expect(so.has(`${d.so}.1`), `Điều ${d.so} rỗng`).toBe(true);
      for (const [, k] of s.matchAll(/khoản (\d+\.\d+)/g)) expect(so.has(k), k).toBe(true);
      expect(cachIn(mau, v)!.length).toBeGreaterThan(0);
    }
  }, 60_000);

  it("ô chữ ở cuối khoản có dấu chấm theo sau: bỏ trống thì dòng chấm ngắn lại, Word không kéo giãn chữ đứng trước", () => {
    const o = new Map(mau.truong.map((t) => [t.id, t.kieu]));
    for (const k of mau.dieu_khoan.flatMap((d) => d.khoan)) if (!k.noi_dung.includes("\n")) expect(o.get(k.noi_dung.match(/\{(\w+)\}$/)?.[1] ?? ""), k.id).not.toBe("chu");
  });

  it("chưa điền gì vẫn dựng được: ô bắt buộc báo thiếu, chỗ trống in dòng chấm", () => {
    const san = dienSan(mau, {}, { v: {}, nguon: {}, vai_tro: null }, NAY), kq = kiem(mau, san, NAY);
    expect(conThieu(kq)).toBeGreaterThan(3);
    expect(kq.loi).toEqual({});
    expect(chu(san.v)).toContain("………");
    expect(chu(san.v)).not.toMatch(/[{}]|undefined/);
  });

  it("số tiền có đủ bằng chữ", () => {
    const tien = mau.truong.filter((t) => t.kieu === "tien" && mau.dieu_khoan.some((d) => d.khoan.some((k) => k.noi_dung.includes(`{${t.id}|bang_chu}`))));
    expect(tien.length).toBeGreaterThan(0);
    for (const t of tien) for (const n of [1_000_001, 24_691_355, 3_250_000_000]) {
      const g = n.toLocaleString("vi-VN"), hien = xs.find((v) => hieuLuc(mau, v).hien.some((h) => h.id === t.id))!;
      expect(chu({ ...hien, [t.id]: g })).toMatch(new RegExp(`${g} đồng[^(]{0,20} \\(bằng chữ: ${bangChu(n)}\\)`));
    }
    expect([24_691_355, 3_250_000_000].map(bangChu)).toEqual(["Hai mươi bốn triệu sáu trăm chín mươi mốt nghìn ba trăm năm mươi lăm đồng", "Ba tỷ hai trăm năm mươi triệu đồng"]);
  });

  it("đổi vai hai bên: thông tin đi theo đúng bên, chữ của điều khoản không đổi", () => {
    const doi = Object.fromEntries(Object.entries(NEN).map(([k, g]) => [DINH_DANH.test(k) ? (k.startsWith(`${a}_`) ? k.replace(`${a}_`, `${b}_`) : k.replace(`${b}_`, `${a}_`)) : k, g]));
    const khoi = (v: GiaTri, k: string) => dungVanBan(mau, v).filter((x) => x.k === k).map((x) => x.chu);
    expect(khoi(doi, "khoan")).toEqual(khoi(NEN, "khoan"));
    expect(khoi(NEN, "ky").map((s) => s.split("\n").at(-1))).toEqual(["Ông/Bà Trần Thị Bưởi", "Ông/Bà Lê Văn Cam"]);
    expect(khoi(doi, "ky").map((s) => s.split("\n").at(-1))).toEqual(["Ông/Bà Lê Văn Cam", "Ông/Bà Trần Thị Bưởi"]);
    for (const [vai, minh, kia] of [[vaiA, a, b], [vaiB, b, a]]) {
      const l = Object.keys(phanLuu(mau, vai, NEN)!);
      expect(l.filter((k) => DINH_DANH.test(k)).sort()).toEqual(Object.keys(NEN).filter((k) => DINH_DANH.test(k) && k.startsWith(`${minh}_`)).sort());
      expect(l.some((k) => DINH_DANH.test(k) && k.startsWith(`${kia}_`))).toBe(false);
      for (const t of mau.truong) if (t.cua && t.cua !== vai) expect(l, t.id).not.toContain(t.id);        // tài khoản của bên kia, chữ tự gõ, địa chỉ nhà, nơi ký
    }
  });

  it("gửi rà soát: không giá trị định danh nào còn nguyên, kể cả khi gõ lẫn vào ô mô tả", () => {
    const tuDo = mau.truong.filter((t) => t.nhan_che === "quy_tac").map((t) => t.id);
    expect(tuDo.length).toBeGreaterThan(0);
    for (const g of xs) {
      const v = { ...g, ...Object.fromEntries(tuDo.map((id) => [id, `${NEN[id]}, của Lê Văn Cam, 0900000002`])) };
      const gui = banGui(mau, v)!;
      for (const p of PII) expect(gui.chu, p).not.toContain(p);
      for (const t of hieuLuc(mau, v).hien) if (t.nhan_che && t.nhan_che !== "quy_tac" && v[t.id]) expect(gui.chu, t.id).not.toContain(v[t.id]);
    }
    const gui = banGui(mau, NEN)!;
    expect(Object.values(gui.anh_xa)).toEqual(expect.arrayContaining(["Trần Thị Bưởi", "Lê Văn Cam"]));
    expect(gui.chu).toMatch(/\[CA_NHAN_1\][\s\S]*\[CA_NHAN_2\]/);
  }, 60_000);

  it("ba bản Word: dữ liệu hợp lệ, tên và địa chỉ dài vào đủ, thiếu giấy tờ thì có dòng chấm", async () => {
    expect(m.word.length).toBe(3);
    for (const [ten, vai, v] of m.word) {
      const kq = kiem(mau, { v, nguon: {}, vai_tro: vai }, NAY);
      expect([kq.loi, kq.thieu], ten).toEqual([{}, []]);
      const buf = new Uint8Array(await docx.Packer.toArrayBuffer(taiLieu(docx, dungVanBan(mau, v), mau.ten)));
      const xml = strFromU8(unzipSync(buf)["word/document.xml"]);
      for (const k of [`${a}_ho_ten`, `${b}_ho_ten`, `${a}_dia_chi`, `${b}_dia_chi`]) expect(xml, `${ten}: ${k}`).toContain(v[k]);
      if (process.env.MAU_WORD) {                 // MAU_WORD=<thư mục> npx vitest run tests/mau-moi.test.ts
        const thuMuc = `${process.env.MAU_WORD}/mau-word-${mau.ma.replaceAll("_", "-")}`;
        mkdirSync(thuMuc, { recursive: true });
        writeFileSync(`${thuMuc}/${ten}.docx`, buf);
      }
    }
    expect(m.word[2][2][`${a}_ho_ten`].length).toBeGreaterThan(50);
    expect(chu(m.word[2][2])).toMatch(/Số căn cước: …{10,}/);
  });
});

describe("đặt cọc", () => {
  const { mau, day_du: NEN } = MAU_MOI.dat_coc, chu = (v: GiaTri) => chuThuan(dungVanBan(mau, { ...NEN, ...v }));
  const loi = (v: GiaTri) => kiem(mau, { v: { ...NEN, ...v }, nguon: {}, vai_tro: "ben_dat_coc" }, NAY);
  const NHA_DAT = [/giấy chứng nhận/, /quy hoạch/, /tranh chấp/, /đồng sở hữu/];

  it("luôn ghi rõ đặt cọc, mục đích, và không phải tiền trả trước", () => {
    for (const loai_viec of ["nha_dat", "thue_nha", "mua_ban", "dich_vu"]) for (const bao_dam of ["giao_ket", "thuc_hien"]) {
      const s = chu({ loai_viec, bao_dam });
      expect(s).toContain("HỢP ĐỒNG ĐẶT CỌC");
      expect(s).toMatch(new RegExp(`tiền đặt cọc để bảo đảm việc ${bao_dam === "giao_ket" ? "giao kết" : "thực hiện"} hợp đồng`));
      expect(s).toContain("Khoản tiền này là tiền đặt cọc, không phải tiền trả trước.");
    }
  });

  it("một bên từ chối: chọn sẵn cách của luật; chọn cách khác thì có nhắc", () => {
    expect(dienSan(mau, {}, { v: {}, nguon: {}, vai_tro: null }, NAY).v.khi_tu_choi).toBe("theo_luat");
    const s = chu({});
    expect(s).toContain("Nếu Bên đặt cọc từ chối giao kết hợp đồng chính thì tiền đặt cọc thuộc về Bên nhận đặt cọc.");
    expect(s).toContain("Bên nhận đặt cọc phải trả lại tiền đặt cọc và trả thêm cho Bên đặt cọc một khoản tiền tương đương tiền đặt cọc.");
    expect(chu({ khi_tu_choi: "chi_tra_coc" })).not.toMatch(/thuộc về|tương đương tiền/);
    expect(mau.truong.find((t) => t.id === "khi_tu_choi")!.lua_chon!.map((c) => !!c.nhac)).toEqual([false, true]);
  });

  it("nhà đất: cảnh báo đủ bốn việc trên thẻ và cạnh nút tải; có điều khoản cam kết; loại khác thì không", () => {
    const the = mau.truong.find((t) => t.id === "loai_viec")!.lua_chon![0].nhac!, tai = cachIn(mau, NEN)!.join("\n");
    for (const r of NHA_DAT) { expect(the).toMatch(r); expect(tai).toMatch(r); }
    expect(chu({})).toContain("đã có giấy chứng nhận");
    expect(chu({})).toContain("cùng sở hữu nhà");
    expect(cachIn(mau, { ...NEN, loai_viec: "mua_ban" })!.join()).not.toMatch(/quy hoạch/);
    expect(chu({ loai_viec: "mua_ban" })).not.toMatch(/quy hoạch|kê biên/);
  });

  it.each(["mảnh đất 100 m2 ở xã Thử", "ban manh dat 100m2", "căn hộ tầng 5", "nhà cấp 4", "nha pho 3 tang", "lô đất nền", "sổ đỏ số 123", "quyền sử dụng đất"])("mua bán đồ mà gõ nhà đất thì chặn, chỉ sang đúng loại: %s", (s) => {
    expect(loi({ loai_viec: "mua_ban", mo_ta_mua_ban: s }).loi.mo_ta_mua_ban).toMatch(/chọn “Mua bán nhà, đất”/);
  });
  it.each(["súng săn", "ngà voi", "pháo nổ", "ma tuý đá"])("hàng cấm thì chặn: %s", (s) => { expect(loi({ loai_viec: "mua_ban", mo_ta_mua_ban: s }).loi.mo_ta_mua_ban).toMatch(/cấm hoặc hạn chế/); });
  it.each(["tủ nhà bếp cũ", "máy giặt đang để ở nhà", "đất sạch trồng rau, 20 bao", "tranh phong cảnh", "xe đạp trẻ em", "máy hút bụi nhà xưởng", "cây cảnh", "ban ghe go"])("không chặn nhầm: %s", (s) => { expect(loi({ loai_viec: "mua_ban", mo_ta_mua_ban: s }).loi).toEqual({}); });
  it("dịch vụ mà gõ mua bán nhà đất thì chặn; dọn nhà, sửa nhà thì không", () => {
    expect(loi({ loai_viec: "dich_vu", mo_ta_dich_vu: "bán nhà ở phố Thử" }).loi.mo_ta_dich_vu).toBeTruthy();
    for (const s of ["dọn nhà ngày 5/1", "sửa nhà bếp", "thiết kế căn hộ"]) expect(loi({ loai_viec: "dich_vu", mo_ta_dich_vu: s }).loi).toEqual({});
  });
  it("mua xe thì nhắc xem người đứng tên; hạn ký trong quá khứ thì chặn", () => {
    expect(loi({ loai_viec: "mua_ban", mo_ta_mua_ban: "xe máy cũ" }).nhac.mo_ta_mua_ban).toMatch(/đứng tên đăng ký xe/);
    expect(loi({ han_ky: "20/12/2026" }).loi.han_ky).toBeTruthy();
  });
});

describe("thuê nhà", () => {
  const { mau, day_du: NEN } = MAU_MOI.thue_nha, chu = (v: GiaTri) => chuThuan(dungVanBan(mau, { ...NEN, ...v }));
  const loi = (v: GiaTri) => kiem(mau, { v: { ...NEN, ...v }, nguon: {}, vai_tro: "ben_thue" }, NAY);

  it("thuê để kinh doanh thì chặn", () => { expect(loi({ loai_nha: "kinh_doanh" }).loi.loai_nha).toMatch(/để ở/); });

  it("chọn sẵn báo trước 30 ngày; ngắn hơn thì nhắc", () => {
    expect(dienSan(mau, {}, { v: {}, nguon: {}, vai_tro: null }, NAY).v.bao_truoc).toBe("ngay_30");
    expect(mau.truong.find((t) => t.id === "bao_truoc")!.lua_chon!.filter((c) => c.nhac).map((c) => c.ma)).toEqual(["ngay_15"]);
    expect(chu({ bao_truoc: "ngay_60" })).toContain("biết trước ít nhất 60 ngày");
  });

  it("ký hoặc giao nhà từ 01/07/2027 thì nhắc luật mới; trước đó thì không", () => {
    for (const o of ["ngay_ky", "ngay_giao"]) {
      expect(loi({ [o]: "01/07/2027" }).nhac[o]).toMatch(/Luật Nhà ở mới/);
      expect(loi({ [o]: "30/06/2027" }).nhac[o]).toBeUndefined();
    }
    expect(mau.ghi_chu_the!.join()).toMatch(/01\/07\/2027.*Chưa rõ/);
  });

  it("tiền cọc: trả lại khi nào, trừ gì, ai chấm dứt trái thoả thuận thì sao; không có cọc thì nói rõ", () => {
    expect(chu({})).toMatch(/trả lại tiền đặt cọc trong 7 ngày kể từ ngày trả nhà, sau khi trừ/);
    expect(loi({ so_ngay_tra_coc: "" }).nhac.so_ngay_tra_coc).toMatch(/Chưa ghi hạn/);
    const khong = chu({ co_coc: "khong" });
    expect(khong).toContain("Hai bên không có tiền đặt cọc.");
    expect(khong).not.toContain("tương đương tiền đặt cọc");
  });

  it("câu dẫn trả nhà sớm chỉ có khi hai bên chọn", () => {
    expect(chu({ tra_nha_som: "theo_luat" })).not.toContain("trả nhà sớm");
    expect(chu({ tra_nha_som: "bao_truoc" })).toMatch(/Ngoài các trường hợp tại khoản 8\.3, Bên thuê cũng được chấm dứt/);
  });
});
