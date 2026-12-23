/** Mẫu giấy xác nhận nợ: dựng mọi tổ hợp, chỗ dẫn, mâu thuẫn, ô tự tính, các câu nhắc và ví dụ tính tay. Khai báo lấy từ đúng thứ API trả. */
import { describe, expect, it } from "vitest";
import { banGui, chuThuan, dungVanBan, type Khoi } from "@/lib/draft-build";
import { conThieu, dienSan, dung, hieuLuc, kiem, type GiaTri, type MauVanBan } from "@/lib/draft-form";
import KHAI_BAO from "./fixtures/draft-xac-nhan-no.json";

const NO = KHAI_BAO as unknown as MauVanBan;
const NAY = "2026-12-23";
const NEN: GiaTri = {
  ngay_nhan_tien: "15/03/2025", goc_ban_dau: "60.000.000", ngay_giay_cu: "14/03/2025", ngay_den_han_cu: "15/09/2025", ngay_ky: "02/01/2027", so_tien: "40.000.000", lai_con_no: "3.500.000",
  han_tra: "02/07/2027", ngay_ky_dau: "05/02/2027", so_ky: "6", lai_suat: "12", noi_ky: "Hà Nội",
  cho_vay_ho_ten: "Trần Thị Bưởi", cho_vay_nam_sinh: "1980", cho_vay_can_cuoc: "001180000001", cho_vay_dia_chi: "thôn Đoài", vay_ho_ten: "Lê Văn Cam", vay_nam_sinh: "1990", vay_can_cuoc: "001090000002", vay_dia_chi: "số 5 phố Thử",
};
function toHop(): GiaTri[] {
  let xs: GiaTri[] = [NEN];
  for (const t of NO.truong) if (t.kieu === "chon") xs = xs.flatMap((v) => (dung(t.khi, hieuLuc(NO, v).x) ? t.lua_chon!.map((c) => ({ ...v, [t.id]: c.ma })) : [v]));
  for (const [id, g] of [["bao_truoc_ngay", "15"], ["cho_vay_dien_thoai", "0912345678"], ["vay_dien_thoai", "0987654321"], ["so_tien", "60.000.000"]]) xs = xs.flatMap((v) => [v, { ...v, [id]: g }]);
  return xs;
}
const TO_HOP = toHop();
const khoan = (ks: Khoi[]) => ks.filter((k) => k.k === "khoan");
const cua = (v: GiaTri) => { const ks = khoan(dungVanBan(NO, v)); return { ks, x: hieuLuc(NO, v).x, id: ks.map((k) => k.id!), chu: ks.map((k) => k.chu).join("\n"), o: (id: string) => ks.find((k) => k.id === id)?.chu ?? "" }; };
const dem = (id: string[], ...ma: string[]) => id.filter((i) => ma.includes(i)).length;
const DU: GiaTri = { ...NEN, giay_cu: "hop_dong", tinh_trang: "qua_han", lai_cu: "co", cach_tra: "mot_lan", co_lai: "co", tra_lai: "cung_goc", tra_truoc_han: "theo_luat" };
const k = (v: GiaTri = {}) => kiem(NO, { v: { ...DU, ...v }, nguon: {}, vai_tro: "ben_vay" }, NAY);

describe("mọi tổ hợp", () => {
  it("đủ tổ hợp, không khoản nào chết", () => {
    // giấy cũ 3 × hạn cũ 3 × lãi cũ 2 × (một lần: 2 + 2×2; chia đều: 2 + 2; khi yêu cầu: 2 + 2) × 16
    expect(TO_HOP.length).toBe(3 * 3 * 2 * 14 * 16);
    const co = new Set(TO_HOP.flatMap((v) => cua(v).id));
    expect(NO.dieu_khoan.flatMap((d) => d.khoan.map((x) => x.id)).filter((i) => !co.has(i))).toEqual([]);
  });

  it("hợp lệ, đánh số liền, không còn chỗ trống", () => {
    for (const v of TO_HOP) {
      expect(conThieu(kiem(NO, { v, nguon: {}, vai_tro: "ben_vay" }, NAY))).toBe(0);
      const { ks, chu } = cua(v);
      for (let d = 1; d <= 9; d++) {
        const so = ks.filter((x) => x.so!.startsWith(`${d}.`)).map((x) => x.so);
        expect(so.length).toBeGreaterThan(0);
        expect(so).toEqual(so.map((_, i) => `${d}.${i + 1}`));
      }
      expect(chu).not.toMatch(/[{}…]|undefined|null|NaN/);
    }
  }, 20_000);                                     // chạy hết tổ hợp, máy bận thì quá 5 giây mặc định

  it("dẫn đúng số điều và số khoản", () => {
    const TEN: Record<string, RegExp> = { 2: /^Số tiền còn nợ/, 3: /^Thời hạn và cách trả nợ$/, 4: /^Lãi/, 5: /^Chậm trả$/, 7: /^Quyền và nghĩa vụ/ };
    for (const v of TO_HOP) {
      const { ks, o } = cua(v);
      for (const x of ks) {
        for (const [, n] of x.chu.matchAll(/Điều (\d+)(?!\d| Bộ luật)/g)) expect(NO.dieu_khoan[Number(n) - 1].tieu_de, x.id).toMatch(TEN[n]);
        for (const [, n] of x.chu.matchAll(/khoản (\d+\.\d+)/g)) expect(ks.find((y) => y.so === n)?.chu, x.id).toMatch(/^Nợ gốc còn lại: /);
      }
      if (o("3b")) expect(o("3b")).toMatch(/nợ gốc còn lại nêu tại khoản \d\.\d chia đều cho số kỳ/);
      expect(o("3h")).toContain("Điều 7");
    }
  });

  it("không có hai khoản mâu thuẫn", () => {
    for (const v of TO_HOP) {
      const { id, x, chu, o } = cua(v), co = x.co_lai === "co", ky = x.cach_tra === "hang_thang", yc = x.cach_tra === "khi_yeu_cau", cu = x.lai_cu === "co", nhan = JSON.stringify(v);
      for (const nhom of [["1b_hop_dong", "1b_giay_vay", "1b_khong"], ["2a", "2a_chua"], ["2c", "2c_het"], ["3a", "3a_lai_cu", "3b", "3c"], ["4a", "4a_ky", "4b", "4b_ky"], ["5a", "5b", "5c"],
        ["6a", "6b", "6b_ky", "6c", "6d", "6đ"], ["7e", "7e_trong_1", "7e_trong_2"]]) expect(dem(id, ...nhom), `${nhom} ${nhan}`).toBe(1);
      expect(dem(id, "4đ_ky", "4đ_thang", "4đ_goc")).toBe(co ? 1 : 0);
      expect(dem(id, "3e", "3e_lai_cu")).toBe(yc ? 1 : 0);
      expect(id.includes("7b")).toBe(!yc);
      expect(id.includes("2d")).toBe(x.tinh_trang === "qua_han");
      expect(id.includes("3d")).toBe(x.tinh_trang !== "khong_hen");
      expect(chu.includes("giấy vay cũ")).toBe(x.giay_cu !== "khong");
      expect(id.includes("9d")).toBe(x.giay_cu !== "khong");
      // Lãi cũ: nói rõ lúc nào trả, đúng một chỗ, và không sinh thêm lãi
      expect(dem(id, "3a_lai_cu", "3b_lai_cu", "3e_lai_cu")).toBe(cu ? 1 : 0);
      expect(o("4d")).toBe(cu ? "Tiền lãi còn nợ nêu tại Điều 2 không được cộng vào nợ gốc và không tính thêm lãi." : "");
      expect(chu).not.toMatch(/số tiền chậm trả/);                   // "số tiền" gồm cả lãi cũ
      if (o("5a")) expect(o("5a")).toContain("lãi trên nợ gốc chậm trả");
      if (co) { expect(o("5d")).toMatch(/^Tiền lãi tính theo Điều 4/); if (ky) expect(o("5đ_goc")).toContain("nợ gốc và tiền lãi tính theo Điều 4 chậm trả"); }
      if (!co) expect(chu).not.toMatch(/150%|%\/năm|chia 12/);
      if (id.includes("5b")) expect(chu).not.toMatch(/lãi chậm trả(?! nếu có)|phải trả lãi/i);
      // Không dùng mốc của khoản vay mới; Điều 4 và 5 nói về số dư giảm dần
      expect(chu).not.toMatch(/nhận đủ tiền|thời hạn vay|hợp đồng này/);
      expect(khoanCua(cua(v).ks, "4", "5")).not.toMatch(/nợ gốc còn lại/);
      expect(o("7g")).toBe("Hai bên đã biết: việc Bên vay thừa nhận nợ tại giấy này là căn cứ để bắt đầu lại thời hiệu khởi kiện theo Điều 157 Bộ luật Dân sự năm 2015.");
    }
  });
  const khoanCua = (ks: Khoi[], ...d: string[]) => ks.filter((x) => d.includes(x.so!.split(".")[0])).map((x) => x.chu).join("\n");

  it("mọi ô đang hiện đều có tác dụng: xoá trống thì văn bản đổi", () => {
    for (const v of TO_HOP.filter((o) => o.bao_truoc_ngay && o.cho_vay_dien_thoai && o.vay_dien_thoai)) {
      const goc = JSON.stringify(dungVanBan(NO, v));
      for (const t of hieuLuc(NO, v).hien) if (t.kieu !== "chon" && !t.tinh) expect(JSON.stringify(dungVanBan(NO, { ...v, [t.id]: "" })) === goc, t.id).toBe(false);
    }
  });

  it("bản gửi rà soát không có giá trị định danh nào, thay nhãn ngược lại ra đúng bản gốc", () => {
    for (const v of TO_HOP.filter((_, i) => i % 37 === 0)) {
      const g = banGui(NO, v)!;
      for (const t of NO.truong) if (t.dinh_danh && v[t.id]) expect(g.chu, t.id).not.toContain(v[t.id]);
      expect(Object.entries(g.anh_xa).reduce((s, [n, that]) => s.replaceAll(n, that), g.chu)).toBe(chuThuan(dungVanBan(NO, v)));
      expect(g.con_lai).toEqual([]);
    }
  });
});

describe("thẻ", () => {
  it("app tự tính số đã trả; còn lại lớn hơn ban đầu thì chặn", () => {
    expect(hieuLuc(NO, DU).x.da_tra).toBe("20000000");
    expect(cua(DU).o("2a")).toBe("Nợ gốc đã trả: 20.000.000 đồng (bằng chữ: Hai mươi triệu đồng).");
    expect(cua({ ...DU, so_tien: "60.000.000" }).o("2a_chua")).toBe("Bên vay chưa trả nợ gốc.");
    expect(hieuLuc(NO, { ...DU, da_tra: "999" }).x.da_tra).toBe("20000000");      // giá trị cũ trong trình duyệt không thắng số tự tính
    expect(k({ so_tien: "60.000.001" }).loi).toEqual({ so_tien: "Nợ gốc còn lại không được lớn hơn số tiền vay ban đầu (60.000.000 đồng)." });
    expect(k({ so_tien: "60.000.000" }).loi).toEqual({});
  });
  it("tin nhắn có số đã trả thì không tự điền số còn lại, trừ khi ba số khớp; số vay ban đầu vẫn điền", () => {
    const trong = { v: {}, nguon: {}, vai_tro: null };
    expect(dienSan(NO, { so_tien: "50000000", da_tra: "10000000" }, trong, NAY).v).toEqual({ ngay_ky: "23/12/2026", lai_cham_tra: "theo_luat", tra_truoc_han: "theo_luat" });
    expect(dienSan(NO, { so_tien: "50000000" }, trong, NAY).v.so_tien).toBe("50.000.000");
    const v = (g: Record<string, string>) => { const x = dienSan(NO, g, trong, NAY).v; return [x.goc_ban_dau, x.so_tien, x.da_tra]; };
    expect(v({ goc_ban_dau: "50000000", da_tra: "10000000" })).toEqual(["50.000.000", undefined, undefined]);
    expect(v({ goc_ban_dau: "50000000", so_tien: "40000000", da_tra: "10000000" })).toEqual(["50.000.000", "40.000.000", undefined]);
    expect(v({ goc_ban_dau: "50000000", so_tien: "30000000", da_tra: "10000000" })).toEqual(["50.000.000", undefined, undefined]);
    expect(v({ goc_ban_dau: "50000000", so_tien: "30000000" })).toEqual(["50.000.000", "30.000.000", undefined]);
  });
  it("ngày: không lùi ngày ký, ngày đã qua không ở tương lai, ngày trả sau ngày ký", () => {
    expect(k({ ngay_ky: "22/12/2026" }).loi.ngay_ky).toBe("Ngày ký giấy này không được lùi về trước hôm nay (23/12/2026).");
    expect(k({ ngay_ky: "23/12/2026" }).loi).toEqual({});
    for (const id of ["ngay_nhan_tien", "ngay_giay_cu", "ngay_den_han_cu"]) expect(k({ [id]: "24/12/2026" }).loi[id], id).toContain("không thể ở tương lai");
    expect(k({ ngay_den_han_cu: "15/03/2025" }).loi.ngay_den_han_cu).toContain("phải sau ngày bên vay nhận tiền");
    expect(k({ han_tra: "02/01/2027" }).loi.han_tra).toContain("phải sau ngày ký giấy này");
    expect(k({ cach_tra: "hang_thang", ngay_ky_dau: "01/01/2027" }).loi.ngay_ky_dau).toContain("phải sau");
    expect(k({ cach_tra: "hang_thang", so_ky: "1" }).loi.so_ky).toBe("Số kỳ phải từ 2 trở lên.");
    expect(k({ ngay_ky: "" }).thieu).toEqual(["ngay_ky"]);
  });
  it("quá hạn trên 03 năm: nhắc hỏi luật sư, không nói còn hay hết thời hiệu, không chặn", () => {
    const cu = { ngay_nhan_tien: "01/02/2020", ngay_giay_cu: "01/02/2020" };
    expect(k({ ...cu, ngay_den_han_cu: "02/01/2024" }).nhac.ngay_den_han_cu).toBeUndefined();      // đúng 03 năm tới ngày ký
    const r = k({ ...cu, ngay_den_han_cu: "01/01/2024" });
    expect(r.nhac.ngay_den_han_cu).toMatch(/trên 03 năm.*cả hai bên.*còn khác nhau.*hỏi luật sư trước khi ký/);
    expect(r.nhac.ngay_den_han_cu).not.toMatch(/hết thời hiệu|còn thời hiệu/);
    expect(conThieu(r)).toBe(0);
  });
  it("vay trước 2017, lãi cũ cao hơn trần: nhắc, không chặn", () => {
    expect(k({ ngay_nhan_tien: "31/12/2016" }).nhac.ngay_nhan_tien).toContain("01/01/2017");
    expect(k({ ngay_nhan_tien: "01/01/2017" }).nhac.ngay_nhan_tien).toBeUndefined();
    // 60.000.000 × 20% × 658 ngày ÷ 365 = 21.632.876
    expect(k({ lai_con_no: "21632876" }).nhac.lai_con_no).toBeUndefined();
    const r = k({ lai_con_no: "21632877" });
    expect(r.nhac.lai_con_no).toContain("20%/năm");
    expect(conThieu(r)).toBe(0);
  });
  it("nhắc theo lựa chọn", () => {
    expect(k({ co_lai: "khong", lai_cham_tra: "theo_luat" }).nhac.co_lai).toBe("Từ ngày ký giấy này, khoản nợ không còn lãi, dù giấy vay cũ có tính lãi.");
    for (const lai_cu of ["co", "khong"]) expect(k({ lai_cu }).nhac.lai_cu).toContain("Bên cho vay cần kiểm tra đủ nợ gốc và tiền lãi");
    expect(k().nhac.cach_tra).toContain("không được đòi trước hạn");
    expect(NO.ghi_chu_the.join(" ")).toMatch(/một khoản vay.*Vay nhiều lần thì làm mỗi khoản một giấy/);
  });
});

/** Tính bằng đúng con số và câu chữ trong văn bản đã dựng: sửa mẫu làm lãi cũ sinh lãi hoặc hai loại lãi chồng nhau thì số dưới đây sai. */
function tinh(v: GiaTri, tre: number) {
  const { x, o, chu } = cua(v), P = Number(x.so_tien), n = Number(x.so_ky), lai = Number(/lãi suất vay là ([\d,]+)%/.exec(chu)?.[1].replace(",", ".") ?? 0) / 100;
  const moi = Math.floor(P / n / 1000) * 1000, cu = Number(x.lai_con_no ?? 0);
  const gocTre = moi * (lai ? (lai * Number(/bằng (\d+)% lãi suất vay/.exec(chu)![1])) / 100 : 0.1) * tre / 365;
  const laiCuTre = /không tính thêm lãi\.$/.test(o("4d")) && !/số tiền chậm trả/.test(chu) ? 0 : cu * 0.1 * tre / 365;
  return { moi, cuoi: P - moi * (n - 1), gocTre: Math.round(gocTre), laiCuTre: Math.round(laiCuTre) };
}
it("ví dụ tính tay: còn 40 triệu, 6 kỳ, lãi cũ 3,5 triệu, trễ kỳ đầu 30 ngày", () => {
  const V = { ...DU, cach_tra: "hang_thang" };
  // Mỗi kỳ 40.000.000 ÷ 6 làm tròn xuống nghìn = 6.666.000; kỳ cuối 6.670.000. Gốc trễ 18%: 6.666.000 × 18% × 30 ÷ 365 = 98.620. Lãi cũ không sinh lãi
  expect(tinh(V, 30)).toEqual({ moi: 6_666_000, cuoi: 6_670_000, gocTre: 98_620, laiCuTre: 0 });
  // Không lãi, theo luật 10%: 6.666.000 × 10% × 30 ÷ 365 = 54.789
  expect(tinh({ ...V, co_lai: "khong", lai_cham_tra: "theo_luat" }, 30)).toEqual({ moi: 6_666_000, cuoi: 6_670_000, gocTre: 54_789, laiCuTre: 0 });
});
