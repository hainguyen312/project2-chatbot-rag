/** Mẫu hợp đồng vay: dựng mọi tổ hợp biến thể và ví dụ tính tay. Khai báo lấy từ đúng thứ API trả (tests/test_drafting_mau.py giữ khớp). */
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { bangChu, cham, dungVanBan, type Khoi } from "@/lib/draft-build";
import { dung, hieuLuc, type GiaTri, type MauVanBan } from "@/lib/draft-form";

const VAY = JSON.parse(readFileSync(new URL("./fixtures/draft-vay.json", import.meta.url), "utf8")) as MauVanBan;
const NEN: GiaTri = {
  so_tien: "60.000.000", ngay_giao: "2027-01-04", so_tai_khoan: "19031234567018", ngan_hang: "Ngân hàng A", thoi_han_thang: "6", ngay_tra: "2027-07-05", lai_suat: "12",
  cho_vay_ho_ten: "Trần Thị Bưởi", vay_ho_ten: "Lê Văn Cam", ngay_ky: "2027-01-02", noi_ky: "Hà Nội",
};

/** Mọi cách chọn các ô "chon" đang hiện, nhân với có/không của các ô tuỳ chọn làm đổi điều khoản. */
function toHop(): GiaTri[] {
  let xs: GiaTri[] = [NEN];
  for (const t of VAY.truong) {
    if (t.kieu !== "chon") continue;
    xs = xs.flatMap((v) => (dung(t.khi, hieuLuc(VAY, v).x) ? t.lua_chon!.map((c) => ({ ...v, [t.id]: c.ma })) : [v]));
  }
  for (const [id, g] of [["muc_dich", "sửa nhà"], ["bao_truoc_ngay", "15"], ["cho_vay_dien_thoai", "0912345678"], ["vay_dien_thoai", "0987654321"]])
    xs = xs.flatMap((v) => [v, { ...v, [id]: g }]);
  return xs;
}
const TO_HOP = toHop();
const khoan = (ks: Khoi[]) => ks.filter((k) => k.k === "khoan");
const cua = (v: GiaTri) => { const ks = dungVanBan(VAY, v); return { ks, x: hieuLuc(VAY, v).x, id: khoan(ks).map((k) => k.id!), chu: khoan(ks).map((k) => k.chu).join("\n") }; };
const dem = (id: string[], ...ma: string[]) => id.filter((i) => ma.includes(i)).length;

describe("mẫu vay: mọi tổ hợp", () => {
  it("đủ tổ hợp để kết luận", () => {
    // có kỳ hạn theo tháng: (trả một lần: không lãi 2 + có lãi 2×2) + (hằng tháng: 2 + 2) = 10; đến một ngày: 2 + 2×2 = 6; không kỳ hạn: 2 + 2 = 4
    expect(TO_HOP.length).toBe(2 * (10 + 6 + 4) * 16);
    const dung1 = new Set(TO_HOP.flatMap((v) => cua(v).id));
    expect(VAY.dieu_khoan.flatMap((d) => d.khoan.map((k) => k.id)).filter((i) => !dung1.has(i))).toEqual([]);      // không khoản nào chết
  });

  it("không điều nào rỗng, đánh số liền, không còn dấu {…}", () => {
    for (const v of TO_HOP) {
      const { ks } = cua(v);
      expect(ks.filter((k) => k.k === "dieu").map((k) => k.so)).toEqual(["1", "2", "3", "4", "5", "6", "7", "8", "9"]);
      for (let d = 1; d <= 9; d++) {
        const so = khoan(ks).filter((k) => k.so!.startsWith(`${d}.`)).map((k) => k.so);
        expect(so.length).toBeGreaterThan(0);
        expect(so).toEqual(so.map((_, i) => `${d}.${i + 1}`));
      }
      expect(ks.map((k) => k.chu).join("\n")).not.toMatch(/[{}]|undefined|null|NaN/);
    }
  });

  it("chỗ dẫn trỏ đúng điều nói về việc đó", () => {
    const TEN: Record<string, RegExp> = { 1: /^Khoản vay$/, 2: /^Giao tiền$/, 3: /^Thời hạn vay/, 4: /^Lãi$/, 5: /^Chậm trả$/, 7: /^Quyền và nghĩa vụ/ };
    for (const v of TO_HOP) for (const k of khoan(cua(v).ks))
      for (const [, n] of k.chu.matchAll(/Điều (\d+)(?!\d| Bộ luật)/g)) expect(VAY.dieu_khoan[Number(n) - 1].tieu_de, `${k.id}`).toMatch(TEN[n]);
    for (const v of TO_HOP) {
      const { ks } = cua(v), o = (id: string) => khoan(ks).find((k) => k.id === id)?.chu ?? "";
      expect(o("3h")).toContain("Điều 7");
      expect(khoan(ks).filter((k) => k.so!.startsWith("7.")).some((k) => k.chu.startsWith("Thông báo theo hợp đồng này"))).toBe(true);
      if (o("7b_muc_dich")) expect(o("1b")).toContain("trái mục đích");
      if (o("6d") || o("6đ")) expect(o("3c")).toContain("bất cứ lúc nào");
    }
  });

  it("không có hai khoản mâu thuẫn", () => {
    for (const v of TO_HOP) {
      const { id, x, chu } = cua(v), co = x.co_lai === "co", kkh = x.thoi_han_kieu === "khong_ky_han", gop = x.cach_tra === "hang_thang", nhan = JSON.stringify(v);
      for (const nhom of [["2b", "2c"], ["3a", "3b", "3c"], ["3d", "3đ", "3e"], ["4a", "4b", "4b_tra_gop"], ["5a", "5b", "5c"],
        ["6a", "6b", "6b_tra_gop", "6c", "6d", "6đ"], ["7e", "7e_trong_1", "7e_trong_2"]]) expect(dem(id, ...nhom), `${nhom} ${nhan}`).toBe(1);
      expect(dem(id, "4d", "4đ", "4e")).toBe(co ? 1 : 0);
      expect(dem(id, "7b", "7b_muc_dich")).toBe(kkh ? 0 : 1);
      expect(id.includes("7b_muc_dich")).toBe(!kkh && !!x.muc_dich);
      if (kkh) expect(chu).not.toMatch(/thời hạn vay (?:là|tính)|trước thời hạn|trước hạn|lịch trả ban đầu/i);
      if (!co) expect(chu).not.toMatch(/150%|%\/năm|chia 12/);
      // Lãi chậm trả theo từng kỳ: chỉ khi có kỳ trả hằng tháng và có tính lãi chậm trả; chọn 5b thì không khoản nào nói tới lãi chậm trả
      const cham = co || x.lai_cham_tra === "theo_luat";
      expect(dem(id, "5đ_goc", "5đ_lai", "5đ_khong_lai")).toBe(cham && (gop || x.tra_lai === "hang_thang") ? 1 : 0);
      expect(dem(id, "5e", "5e_khong_lai")).toBe(cham ? 1 : 0);
      if (id.includes("5b")) expect(chu).not.toMatch(/lãi chậm trả|phải trả lãi/i);
      expect(id.includes("6b_tra_gop")).toBe(gop && x.tra_truoc_han === "theo_luat");
      expect(chu.includes("tin nhắn tới số điện thoại")).toBe(!!x.cho_vay_dien_thoai && !!x.vay_dien_thoai);
    }
  });

  it("mọi ô đang hiện đều có tác dụng: xoá trống thì văn bản đổi", () => {
    const DAY: GiaTri = { ...NEN, muc_dich: "sửa nhà", bao_truoc_ngay: "15", cho_vay_nam_sinh: "1980", vay_nam_sinh: "1990", cho_vay_can_cuoc: "001080000001", vay_can_cuoc: "001090000002",
      cho_vay_dia_chi: "số 1", vay_dia_chi: "số 2", cho_vay_dien_thoai: "0912345678", vay_dien_thoai: "0987654321" };
    for (const v of TO_HOP.filter((o) => o.muc_dich && o.bao_truoc_ngay && o.cho_vay_dien_thoai && o.vay_dien_thoai)) {
      const day = { ...DAY, ...v }, goc = JSON.stringify(dungVanBan(VAY, day));
      for (const t of hieuLuc(VAY, day).hien) if (t.kieu !== "chon") expect(JSON.stringify(dungVanBan(VAY, { ...day, [t.id]: "" })) === goc, `${t.id} không có tác dụng`).toBe(false);
    }
  });

  it("ô trống in dòng chấm hoặc chữ thay thế; giá trị chèn vào là chữ thuần", () => {
    const { ks, chu } = cua({ ...NEN, hinh_thuc_giao: "chuyen_khoan", so_tai_khoan: "", thoi_han_kieu: "khong_ky_han", co_lai: "khong", lai_cham_tra: "theo_luat" });
    expect(chu).toContain(`Số tài khoản: ${cham("so_tai_khoan")}`);
    expect(chu).toContain("báo trước cho bên kia một thời gian hợp lý.");
    expect(ks.some((k) => k.chu === `Số căn cước: ${cham("can_cuoc")}`)).toBe(true);
    expect(cua({ ...NEN, muc_dich: "{so_tien} <b>$&</b>" }).chu).toContain("Mục đích vay: {so_tien} <b>$&</b>.");
    expect(ks.slice(0, 4).map((k) => k.chu)).toEqual(["Mẫu thử nghiệm, chưa được người có chuyên môn luật duyệt", "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", "Độc lập - Tự do - Hạnh phúc", "HỢP ĐỒNG VAY TIỀN"]);
  });

  it("số tiền bằng chữ", () => {
    const CAP: [number, string][] = [[0, "Không đồng"], [60_000_000, "Sáu mươi triệu đồng"], [1_005_000, "Một triệu không trăm linh năm nghìn đồng"],
      [21_000_000, "Hai mươi mốt triệu đồng"], [15_500_000, "Mười lăm triệu năm trăm nghìn đồng"], [111_111, "Một trăm mười một nghìn một trăm mười một đồng"],
      [2_000_000_005, "Hai tỷ không trăm linh năm đồng"], [1_250_000_000_000, "Một nghìn hai trăm năm mươi tỷ đồng"], [105, "Một trăm linh năm đồng"]];
    for (const [n, chu] of CAP) expect(bangChu(n)).toBe(chu);
  });
});

/**
 * Tính tiền phải trả bằng đúng con số và câu chữ đọc được từ hợp đồng đã dựng: sửa mẫu làm hai loại lãi chồng nhau thì các số dưới đây sai.
 * Mỗi phần gốc có kỳ đến hạn riêng (tháng thứ `han`), trả trễ `tre` ngày.
 */
function tinh(v: GiaTri, tre: (ky: number) => number) {
  const { x, chu, id } = cua(v);
  const P = Number(x.so_tien), n = Number(x.thoi_han_thang);
  const lai = Number(/Lãi suất vay là ([\d,]+)%\/năm/.exec(chu)?.[1].replace(",", ".") ?? 0) / 100;
  const boi = Number(/lãi bằng (\d+)% lãi suất vay/.exec(chu)?.[1] ?? 0) / 100;
  const luat = VAY.truong.find((t) => t.tran)!.tran!.nguong / 2 / 100;                       // Điều 468 khoản 2: 50% mức trần
  const dungTaiHan = /Từ ngày đến hạn[^.]*tính lãi theo Điều 5, không tính thêm lãi tại Điều này/.test(chu);
  const gop = id.includes("3đ");
  const moi = Math.floor(P / n / 1000) * 1000;
  const phan = gop ? Array.from({ length: n }, (_, i) => ({ goc: i < n - 1 ? moi : P - moi * (n - 1), han: i + 1 })) : [{ goc: P, han: n }];
  const doan: { goc: number; dieu: 4 | 5; tu: number; den: number }[] = [];                    // đơn vị: tháng; ngày trễ = 1/1000 tháng
  let trongHan = 0, gocTre = 0, laiTre = 0;
  for (const p of phan) {
    const d = tre(p.han);
    trongHan += p.goc * lai * (p.han / 12);
    if (lai) doan.push({ goc: p.han, dieu: 4, tu: 0, den: dungTaiHan ? p.han : p.han + d / 1000 });
    if (lai && !dungTaiHan) gocTre += p.goc * lai * d / 365;
    const suat = lai ? lai * boi : id.includes("5a") ? luat : 0;
    gocTre += p.goc * suat * d / 365;
    if (suat && d) doan.push({ goc: p.han, dieu: 5, tu: p.han, den: p.han + d / 1000 });
  }
  if (lai) {
    // tiền lãi đến hạn ở kỳ k: trả hằng tháng → lãi của tháng k trên gốc chưa đến hạn; trả cùng gốc → toàn bộ, ở kỳ cuối
    for (let k = 1; k <= n; k++) {
      const con = phan.filter((p) => p.han >= k).reduce((s, p) => s + p.goc, 0);
      const l = id.includes("4e") ? (k === n ? trongHan : 0) : con * lai / 12;
      laiTre += l * luat * tre(k) / 365;
    }
  }
  const chong = doan.some((a) => doan.some((b) => a !== b && a.goc === b.goc && a.tu < b.den && b.tu < a.den));
  return { trongHan: Math.round(trongHan), gocTre: Math.round(gocTre), laiTre: Math.round(laiTre), chong };
}

describe("ví dụ tính tay: vay 60 triệu, 12%/năm, 6 tháng, trễ 30 ngày", () => {
  const V = { ...NEN, hinh_thuc_giao: "tien_mat", thoi_han_kieu: "theo_thang", co_lai: "co", tra_truoc_han: "theo_luat" };
  const cuoi = (k: number) => (k === 6 ? 30 : 0);

  it("gốc và lãi trả một lần khi hết hạn", () => {
    // Trong hạn: 60.000.000 × 12% ÷ 12 × 6 = 3.600.000
    // Gốc quá hạn (Điều 5, 150% × 12% = 18%): 60.000.000 × 18% × 30 ÷ 365 = 887.671
    // Lãi trên 3.600.000 tiền lãi chậm trả (10%): 3.600.000 × 10% × 30 ÷ 365 = 29.589
    expect(tinh({ ...V, cach_tra: "mot_lan", tra_lai: "cung_goc" }, cuoi)).toEqual({ trongHan: 3_600_000, gocTre: 887_671, laiTre: 29_589, chong: false });
  });

  it("gốc trả một lần, lãi trả hằng tháng, trễ ở kỳ cuối", () => {
    // Lãi mỗi tháng 60.000.000 × 12% ÷ 12 = 600.000, sáu tháng 3.600.000; chỉ 600.000 của tháng cuối bị trễ
    // Gốc quá hạn như trên 887.671; 600.000 × 10% × 30 ÷ 365 = 4.932
    expect(tinh({ ...V, cach_tra: "mot_lan", tra_lai: "hang_thang" }, cuoi)).toEqual({ trongHan: 3_600_000, gocTre: 887_671, laiTre: 4_932, chong: false });
  });

  it("chia đều gốc hằng tháng, trễ kỳ cuối", () => {
    // Mỗi kỳ gốc 10.000.000. Lãi: 600.000 + 500.000 + 400.000 + 300.000 + 200.000 + 100.000 = 2.100.000
    // Kỳ 6 trễ: 10.000.000 × 18% × 30 ÷ 365 = 147.945; lãi kỳ 6: 100.000 × 10% × 30 ÷ 365 = 822
    expect(tinh({ ...V, cach_tra: "hang_thang" }, cuoi)).toEqual({ trongHan: 2_100_000, gocTre: 147_945, laiTre: 822, chong: false });
  });

  it("chia đều gốc hằng tháng, trễ kỳ 3: chỉ 10 triệu của kỳ đó chịu lãi quá hạn, 30 triệu chưa đến hạn vẫn 12%", () => {
    // Trong hạn vẫn 2.100.000 (không tính thêm Điều 4 trên phần quá hạn). Kỳ 3: 10.000.000 × 18% × 30 ÷ 365 = 147.945
    // Lãi kỳ 3 là 40.000.000 × 12% ÷ 12 = 400.000 → 400.000 × 10% × 30 ÷ 365 = 3.288
    expect(tinh({ ...V, cach_tra: "hang_thang" }, (k) => (k === 3 ? 30 : 0))).toEqual({ trongHan: 2_100_000, gocTre: 147_945, laiTre: 3_288, chong: false });
  });

  it("không lãi", () => {
    const K = { ...V, co_lai: "khong", lai_suat: "", tra_truoc_han: "" };
    // Theo luật (10%): trả một lần 60.000.000 × 10% × 30 ÷ 365 = 493.151; chia kỳ, trễ kỳ cuối 10.000.000 × 10% × 30 ÷ 365 = 82.192
    expect(tinh({ ...K, cach_tra: "mot_lan", lai_cham_tra: "theo_luat" }, cuoi)).toEqual({ trongHan: 0, gocTre: 493_151, laiTre: 0, chong: false });
    expect(tinh({ ...K, cach_tra: "hang_thang", lai_cham_tra: "theo_luat" }, cuoi)).toEqual({ trongHan: 0, gocTre: 82_192, laiTre: 0, chong: false });
    expect(tinh({ ...K, cach_tra: "mot_lan", lai_cham_tra: "khong_tinh" }, cuoi)).toEqual({ trongHan: 0, gocTre: 0, laiTre: 0, chong: false });
  });

  it("mọi biến thể có lãi đều dừng lãi Điều 4 ở ngày đến hạn", () => {
    for (const v of TO_HOP.filter((o) => o.co_lai === "co")) expect(cua(v).chu).toMatch(/Từ ngày đến hạn[^.]*Điều 5, không tính thêm lãi tại Điều này/);
    for (const v of TO_HOP.filter((o) => o.co_lai === "co" && o.thoi_han_kieu === "theo_thang")) expect(tinh(v, () => 30).chong).toBe(false);
  });
});
