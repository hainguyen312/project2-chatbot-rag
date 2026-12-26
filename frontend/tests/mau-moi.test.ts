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

  it("văn bản nào cũng có dòng báo mức của mẫu; thuê nhà còn nháp, các mẫu khác thử nghiệm", () => {
    expect(mau.muc).toBe(mau.ma === "thue_nha" ? "nhap" : "thu_nghiem");
    expect(dungVanBan(mau, NEN)[0]).toEqual({ k: "muc", chu: `Mẫu ${mau.muc === "nhap" ? "nháp" : "thử nghiệm"}, chưa được người có chuyên môn luật duyệt` });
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

  it("trả nhà sớm: không chọn sẵn, chưa chọn thì báo thiếu", () => {
    const san = dienSan(mau, {}, { v: {}, nguon: {}, vai_tro: null }, NAY);
    expect(san.v.tra_nha_som).toBeFalsy();
    expect(kiem(mau, san, NAY).thieu).toContain("tra_nha_som");
    expect(loi({ tra_nha_som: "" }).thieu).toContain("tra_nha_som");
  });

  it("điện, nước theo đồng hồ riêng: giá bình quân trên hoá đơn, có trần, được xem hoá đơn; không còn ô giá cố định", () => {
    expect(mau.truong.map((t) => t.id).filter((id) => /gia_(dien|nuoc)/.test(id))).toEqual([]);
    const s = chu({ dien_nuoc: "dong_ho" });
    expect(s).toContain("số kWh trên đồng hồ riêng nhân với giá điện bình quân của tháng đó. Giá điện bình quân bằng tổng số tiền chia cho tổng số kWh trên hoá đơn tiền điện tháng đó.");
    expect(s).toContain("tổng số tiền chia cho tổng số m3 trên hoá đơn tiền nước tháng đó.");
    expect(s).toMatch(/thu của tất cả những người thuê dùng chung một hoá đơn không được vượt quá số tiền trên hoá đơn đó.*cho Bên thuê xem hoá đơn/);
    expect(s).not.toMatch(/đồng\/(kWh|m3)/);
    for (const c of ["hoa_don", "da_gom"]) expect(chu({ dien_nuoc: c })).not.toContain("bình quân");
  });

  it("điện, nước gộp vào giá thuê: thẻ nói là chưa xác minh", () => {
    const c = mau.truong.find((t) => t.id === "dien_nuoc")!.lua_chon!;
    expect(c.find((x) => x.ma === "da_gom")!.nhac).toMatch(/^Chưa xác minh/);
    expect(c.find((x) => x.ma === "dong_ho")!.nhac).toContain("Thông tư 60/2025/TT-BCT");
    expect(loi({ dien_nuoc: "da_gom" }).loi.dien_nuoc).toBeUndefined();
  });

  it("câu dẫn trả nhà sớm chỉ có khi hai bên chọn", () => {
    expect(chu({ tra_nha_som: "theo_luat" })).not.toContain("trả nhà sớm");
    expect(chu({ tra_nha_som: "bao_truoc" })).toMatch(/Ngoài các trường hợp tại khoản 8\.3, Bên thuê cũng được chấm dứt/);
  });
});

describe("mua bán", () => {
  const { mau, day_du: NEN } = MAU_MOI.mua_ban, chu = (v: GiaTri) => chuThuan(dungVanBan(mau, { ...NEN, ...v }));
  const loi = (v: GiaTri) => kiem(mau, { v: { ...NEN, ...v }, nguon: {}, vai_tro: "ben_mua" }, NAY);
  const O = ["mo_ta_hang", "loi_da_biet", "giay_to", "thoa_thuan_khac"];

  it("mọi ô chữ tự gõ, trừ địa chỉ, tên người và ngân hàng, đều xét danh sách chặn", () => {
    expect(mau.truong.filter((t) => t.kieu === "chu" && t.nhan_che === "quy_tac").map((t) => t.id)).toEqual(O);
    for (const id of O) expect(mau.truong.find((t) => t.id === id)!.xet_chu, id).toEqual(mau.truong.find((t) => t.id === O[0])!.xet_chu);
  });
  it.each([
    ["căn hộ tầng 5", /nhà, đất/], ["bán đất 100 m2", /nhà, đất/], ["manh dat 100m2", /nhà, đất/], ["nhà cấp 4", /nhà, đất/], ["nhà 3 tầng", /nhà, đất/], ["sổ đỏ số 12", /nhà, đất/], ["máy giặt và căn hộ", /nhà, đất/],
    ["xe máy Ví Dụ 2019", /biển số/], ["xe may cu", /biển số/], ["ô tô bốn chỗ", /biển số/], ["mô tô", /biển số/], ["xe tải nhỏ", /biển số/], ["kèm biển số 29-X1", /biển số/], ["mũ bảo hiểm và xe máy", /biển số/], ["xe máy điện", /biển số/],
    ["súng săn", /cấm mua bán/], ["pháo nổ", /cấm mua bán/], ["pháo", /cấm mua bán/], ["ma tuý", /cấm mua bán/], ["ngà voi", /cấm mua bán/], ["thuốc lá điện tử", /cấm mua bán/], ["thuốc kháng sinh", /cấm mua bán/], ["bán thận", /cấm mua bán/], ["bóng cười", /cấm mua bán/], ["bằng giả", /cấm mua bán/],
  ])("chặn ở mọi ô: %s", (s, r) => { for (const o of O) expect(loi({ [o]: s }).loi[o], o).toMatch(r); });
  it.each(["xe đạp trẻ em", "xe đạp điện", "xe đẩy em bé", "xe lăn", "lốp xe máy", "mũ bảo hiểm xe máy", "ô tô đồ chơi", "tủ nhà bếp", "tủ thuốc gia đình", "máy giặt đang để ở nhà", "đàn ghi ta", "phao bơi", "phích nước", "điện thoại dùng cho người già",
    "đất sạch trồng rau", "sách luật nhà đất", "súng bắn keo", "máy khoan", "kiểm tra tại chỗ", "ban ghe go"])("không chặn nhầm: %s", (s) => { for (const o of O) expect(loi({ [o]: s }).loi).toEqual({}); });
  it("vật nuôi, vàng thì nhắc, không chặn; chữ “cho” không bị hiểu là chó", () => {
    expect(loi({ mo_ta_hang: "chó cảnh ba tháng tuổi" }).nhac.mo_ta_hang).toMatch(/tiêm phòng/);
    expect(loi({ mo_ta_hang: "vàng miếng" }).nhac.mo_ta_hang).toMatch(/quy định riêng/);
    expect(loi({ mo_ta_hang: "ghế cho người già" }).nhac.mo_ta_hang).toBeUndefined();
  });
  it("trả sau thì bên bán giữ quyền sở hữu; cách khác thì chuyển khi nhận", () => {
    expect(chu({ cach_tra: "tra_sau" })).toContain("Bên bán giữ quyền sở hữu tài sản cho đến khi Bên mua trả đủ tiền.");
    expect(chu({ cach_tra: "khi_nhan" })).toContain("Quyền sở hữu tài sản chuyển sang Bên mua kể từ thời điểm Bên mua nhận tài sản.");
    expect(loi({ cach_tra: "tra_sau", han_tra_sau: "04/01/2027" }).loi.han_tra_sau).toBeTruthy();
    expect(loi({ tien_tra_truoc: "9.000.000" }).loi.tien_tra_truoc).toBeTruthy();
  });
  it("không bảo hành vẫn giữ quyền khi có khuyết tật; không ghi lỗi thì bên bán cam kết không biết lỗi nào", () => {
    expect(chu({ bao_hanh: "khong" })).toMatch(/không có thời hạn bảo hành[\s\S]*Sau khi mua mà phát hiện khuyết tật/);
    expect(chu({ loi_da_biet: "" })).toContain("Bên bán cam kết không biết tài sản có lỗi");
  });
});

describe("dịch vụ", () => {
  const { mau, day_du: NEN } = MAU_MOI.dich_vu, chu = (v: GiaTri) => chuThuan(dungVanBan(mau, { ...NEN, ...v }));
  const loi = (v: GiaTri) => kiem(mau, { v: { ...NEN, ...v }, nguon: {}, vai_tro: "ben_su_dung_dich_vu" }, NAY);
  const LAO_DONG = /hợp đồng lao động[\s\S]*hỏi mình ngay ở khung chat/, O = ["cong_viec", "ket_qua", "thoa_thuan_khac"];

  it("bên thuê quản lý hằng ngày thì chặn, dẫn sang hỏi đáp; trả theo tháng chỉ nhắc trên thẻ và cạnh nút tải", () => {
    const kq = loi({ cach_lam: "bi_quan_ly" });
    expect(kq.loi.cach_lam).toMatch(/không dùng cho[\s\S]*hợp đồng lao động[\s\S]*hỏi mình ngay ở khung chat/);
    expect(mau.dieu_khoan.flatMap((d) => d.khoan).some((k) => JSON.stringify(k).includes("bi_quan_ly"))).toBe(false);
    const nhac = (o: string) => mau.truong.find((t) => t.id === o)!.lua_chon!.filter((c) => LAO_DONG.test(c.nhac ?? "")).map((c) => c.ma);
    expect([nhac("cach_lam"), nhac("cach_tinh")]).toEqual([[], ["theo_thang"]]);
    expect(loi({ cach_tinh: "theo_thang" }).loi).toEqual({});
    const tai = (v: GiaTri) => cachIn(mau, { ...NEN, ...v })!.filter((s) => LAO_DONG.test(s)).length;
    expect([tai({}), tai({ cach_tinh: "theo_thang" })]).toEqual([0, 1]);
  });
  it("hạn kiểm tra tính từ khi bên cung ứng báo đã bàn giao, kể cả khi thiếu số điện thoại", () => {
    expect(chu({})).toContain("trong 3 ngày kể từ khi Bên cung ứng dịch vụ báo bằng văn bản hoặc tin nhắn là đã bàn giao");
    for (const o of ["cung_ung_dien_thoai", "su_dung_dien_thoai"]) expect(chu({ [o]: "" })).toContain("Ngoài việc báo đã bàn giao tại khoản 4.1, thông báo theo hợp đồng này gửi bằng văn bản.");
  });
  it.each(["lương 8 triệu một tháng, lương tháng trả mùng 5", "làm giờ hành chính", "làm từ 8 giờ đến 17 giờ", "8h đến 17h hằng ngày", "làm 8 tiếng một ngày", "làm theo ca", "chịu sự quản lý của cửa hàng", "cham cong hang ngay", "nhân viên bán hàng", "giúp việc nhà"])(
    "dấu hiệu lao động gõ vào ô chữ thì nhắc, không chặn: %s", (s) => { for (const o of O) { const k = loi({ [o]: s }); expect(k.nhac[o], o).toMatch(LAO_DONG); expect(k.loi).toEqual({}); } });
  it.each(["thiết kế logo", "dọn nhà", "sửa máy lạnh", "dạy kèm toán hai buổi một tuần", "viết phần mềm chấm công", "chụp ảnh nhân viên công ty", "chăm vườn mỗi tháng một lần"])("việc thường thì không nhắc: %s", (s) => { expect(loi({ cong_viec: s }).nhac.cong_viec).toBeUndefined(); });
  it.each(["đòi nợ giúp", "thi hộ", "khám chữa bệnh tại nhà"])("việc cấm hoặc cần giấy phép thì chặn: %s", (s) => { for (const o of O) expect(loi({ [o]: s }).loi[o]).toBeTruthy(); });
  it("bản quyền: ba cách khác nhau; người làm vẫn đứng tên", () => {
    expect(chu({ san_pham: "so_huu" })).toMatch(/là chủ sở hữu các quyền tài sản[\s\S]*tác giả vẫn có quyền đứng tên/);
    expect(chu({ san_pham: "chi_dung" })).toContain("Bên cung ứng dịch vụ giữ quyền tác giả");
    expect(chu({ san_pham: "khong_co" })).not.toMatch(/tác giả|xâm phạm/);
  });
  it("tạm ứng chỉ có khi trọn gói và không quá thù lao", () => {
    expect(chu({})).toContain("tạm ứng 2.000.000 đồng");
    expect(chu({ cach_tinh: "theo_buoi" })).not.toContain("tạm ứng");
    expect(loi({ tam_ung: "7.000.000" }).loi.tam_ung).toBeTruthy();
  });
});

describe("bán xe", () => {
  const { mau, day_du: NEN, word } = MAU_MOI.ban_xe, chu = (v: GiaTri) => chuThuan(dungVanBan(mau, { ...NEN, ...v }));
  const loi = (v: GiaTri) => kiem(mau, { v: { ...NEN, ...v }, nguon: {}, vai_tro: "ben_ban" }, NAY);
  const O = ["mo_ta_xe", "loi_da_biet", "giay_to", "thoa_thuan_khac"], tai = (v: GiaTri) => cachIn(mau, { ...NEN, ...v })!.join("\n");

  it("công chứng: không nói bắt buộc, không nói không cần; khuyên làm, hỏi trước, khoan ký", () => {
    const the = mau.ghi_chu_the!.join("\n");
    for (const s of [the, tai({})]) {
      expect(s).toMatch(/không nói rõ[\s\S]*nên công chứng hoặc chứng thực[\s\S]*trước khi làm thủ tục sang tên/i);
      expect(s).toMatch(/hỏi trước nơi đăng ký xe/i);
      expect(s).toMatch(/Khoan ký/);
    }
    const het = [JSON.stringify(mau), chu({})].join("\n");
    expect(het).not.toMatch(/(?:bắt buộc|phải|không cần|không phải) (?:được )?(?:công chứng|chứng thực)/i);
  });
  it("ngày ký để trống, không điền sẵn hôm nay", () => {
    expect(dienSan(mau, {}, { v: {}, nguon: {}, vai_tro: null }, NAY).v.ngay_ky).toBeUndefined();
    expect(loi({ ngay_ky: "" })).toMatchObject({ loi: {}, thieu: [] });
  });
  it.each([["chu_xe", "chua_sang_ten"], ["chu_xe", "cong_ty"], ["chu_xe", "khac"], ["vuong_mac", "the_chap"], ["vuong_mac", "tranh_chap"]])("không tạo văn bản, chỉ chỗ hỏi: %s = %s", (o, g) => {
    expect(loi({ [o]: g }).loi[o]).toMatch(/văn phòng công chứng/);
  });
  it.each(["xe đang thế chấp ngân hàng", "xe dang the chap", "cầm cố ở tiệm", "đang trả góp", "đang tranh chấp với anh trai", "xe mua lại chưa sang tên", "xe không chính chủ", "xe công ty thanh lý", "biển số giả", "đục số khung", "xe không có giấy tờ"])(
    "gõ vào ô chữ cũng chặn: %s", (s) => { for (const o of O) expect(loi({ [o]: s }).loi[o], o).toBeTruthy(); });
  it.each(["xe không thế chấp, không tranh chấp", "chưa từng cầm cố", "đã xoá thế chấp", "màu đỏ, sản xuất năm 2019", "sổ bảo hành, hai chìa khoá", "tranh dán hai bên sườn", "giấy chứng nhận kiểm định"])(
    "không chặn nhầm: %s", (s) => { for (const o of O) expect(loi({ [o]: s }).loi).toEqual({}); });
  it("đăng ký, biển số: bên bán giữ lại và nộp khi thu hồi trong 30 ngày; biển trúng đấu giá bán kèm thì chỉ nộp đăng ký", () => {
    for (const b of ["khong", "giu_lai"]) {
      expect(chu({ bien_dau_gia: b })).toContain("Bên bán giữ lại chứng nhận đăng ký xe và biển số xe, không giao cho Bên mua");
      expect(tai({ bien_dau_gia: b })).toContain("Bên bán giữ lại đăng ký xe và biển số");
    }
    const kem = chu({ bien_dau_gia: "ban_kem" });
    expect(kem).toContain("Bên bán giữ lại chứng nhận đăng ký xe, không giao cho Bên mua");
    expect(kem).toContain("biển số trúng đấu giá đi theo xe");
    expect(kem).not.toContain("chứng nhận đăng ký xe và biển số xe, không giao");
    expect(tai({ bien_dau_gia: "ban_kem" })).toMatch(/Biển số trúng đấu giá đi theo xe[\s\S]*30 ngày/);
    for (const [, , v] of word) expect(chu(v)).toContain("Trong thời hạn 30 ngày kể từ ngày làm giấy này, Bên bán làm thủ tục thu hồi");
  });
  it("gõ giao đăng ký, biển số cho bên mua hoặc không sang tên thì nhắc", () => {
    for (const s of ["giao luôn cà vẹt", "giao biển số", "giao đăng ký xe"]) expect(loi({ giay_to: s }).nhac.giay_to).toMatch(/bên bán giữ lại/);
    expect(loi({ thoa_thuan_khac: "không cần sang tên" }).nhac.thoa_thuan_khac).toMatch(/trách nhiệm của chủ xe/);
  });
  it("xe chung vợ chồng: người còn lại có chỗ ký, thẻ không hỏi thông tin của họ; xe riêng thì cam kết", () => {
    const c = chu({ so_huu: "chung" }), r = chu({ so_huu: "rieng" });
    expect(c).toMatch(/ký xác nhận tại Điều 8[\s\S]*Tôi là vợ hoặc chồng của Bên bán[\s\S]*Họ và tên: …+\nSố căn cước: …+\nChữ ký: …+/);
    expect(r).toContain("Bên bán cam kết xe là tài sản riêng của mình");
    expect(r).not.toContain("Tôi là vợ hoặc chồng");
    expect(tai({ so_huu: "chung" })).toContain("Vợ hoặc chồng của bên bán cũng phải ký");
    expect(tai({ so_huu: "rieng" })).not.toContain("Vợ hoặc chồng");
    expect(mau.truong.filter((t) => /vo_chong/.test(t.id))).toEqual([]);
  });
  it("tiền giữ lại không quá giá, và dẫn đúng khoản thu hồi", () => {
    expect(loi({ tien_giu_lai: "500.000.000" }).loi.tien_giu_lai).toBeTruthy();
    expect(chu({})).toContain("chứng nhận thu hồi nêu tại khoản 5.2");
  });
});
