/** Bản gửi rà soát và dòng chấm (docs/specs/drafting-v1/03-thiet-ke.md mục 5, 7). */
import { describe, expect, it } from "vitest";
import { cham, chuThuan, dungVanBan, khoanDu } from "@/lib/draft-build";
import type { GiaTri, MauVanBan } from "@/lib/draft-form";
import { chonSan, type PrepareResult } from "@/lib/review-v2";
import KHAI_BAO from "./fixtures/draft-vay.json";

const VAY = KHAI_BAO as unknown as MauVanBan;
/** Người dùng ở quê, địa chỉ không có số nhà, gõ một tên bằng chữ thường. tests/test_drafting_mau.py che đúng file này rồi kiểm không sót. */
const V: GiaTri = {
  so_tien: "60.000.000", ngay_giao: "04/01/2027", hinh_thuc_giao: "chuyen_khoan", so_tai_khoan: "19031234567018", ngan_hang: "Ngân hàng Ví Dụ", thoi_han_kieu: "theo_thang", thoi_han_thang: "6",
  cach_tra: "hang_thang", co_lai: "co", lai_suat: "12", tra_truoc_han: "theo_luat", cho_vay_ho_ten: "Trần Thị Bưởi", cho_vay_nam_sinh: "1980", cho_vay_can_cuoc: "001180000001",
  cho_vay_dia_chi: "thôn Đoài, xã Yên Bình, tỉnh Thử", cho_vay_dien_thoai: "0900000001", vay_ho_ten: "lê văn cam", vay_nam_sinh: "1990", vay_can_cuoc: "001090000002",
  vay_dia_chi: "tổ dân phố số 5, phường Thử, tỉnh Thử", vay_dien_thoai: "0900000002", ngay_ky: "02/01/2027", noi_ky: "xã Yên Bình, tỉnh Thử",
};

describe("bản gửi rà soát", () => {
  it("đúng các dòng của bản xem trước, không có dòng mẫu nháp, khớp file mẫu mà test bộ che đọc", async () => {
    const ks = dungVanBan(VAY, V), chu = chuThuan(ks);
    expect(chu).not.toContain("Mẫu nháp");
    for (const k of ks) if (k.k !== "muc") expect(chu).toContain(k.k === "khoan" ? khoanDu(k) : k.chu);
    await expect(`${chu}\n`).toMatchFileSnapshot("./fixtures/draft-vay-gui-ra-soat.txt");
  });

  it("chọn sẵn loại và bên theo thẻ soạn; máy chủ không có loại hay bên đó thì giữ gợi ý của máy chủ", () => {
    const p = { loai_hop_dong: { ma: "khac", ten: "Loại khác", do_tin_cay: "thap" }, cac_loai: [{ ma: "vay", ten: "Hợp đồng vay" }], xac_nhan_loai: true,
      cac_ben: [{ ma: "ben_cho_vay" }, { ma: "ben_vay" }], ben_goi_y: "ben_vay" } as unknown as PrepareResult;
    expect(chonSan(p, "vay", "ben_cho_vay")).toMatchObject({ ben_goi_y: "ben_cho_vay", xac_nhan_loai: false, loai_hop_dong: { ma: "vay", do_tin_cay: "cao" } });
    expect(chonSan(p, "thue_nha", null)).toMatchObject({ ben_goi_y: "ben_vay", xac_nhan_loai: true, loai_hop_dong: { ma: "khac" } });
  });
});

describe("dòng chấm theo loại ô", () => {
  const trong = Object.fromEntries(Object.entries(V).filter(([k]) => !/can_cuoc|dia_chi|ho_ten|dien_thoai|nam_sinh|tai_khoan|ngan_hang|noi_ky/.test(k)));
  const chu = chuThuan(dungVanBan(VAY, trong)).split("\n");
  // Word cỡ 13: "…" rộng 13pt; dòng 160mm = 453pt
  const PT = 13, DONG = 453, MM = 2.835;
  it("căn cước đủ chỗ viết 12 số, mỗi số ít nhất 6mm", () => {
    const d = chu.filter((x) => x.startsWith("Số căn cước: "));
    expect(d.length).toBe(2);
    for (const x of d) expect((x.split(": ")[1].length * PT) / 12).toBeGreaterThanOrEqual(6 * MM - 0.01);
  });
  it("họ tên và địa chỉ gần hết dòng nhưng không tràn", () => {
    for (const nhan of ["Họ và tên", "Địa chỉ"]) {
      const d = chu.filter((x) => x.startsWith(`${nhan}: …`));
      expect(d.length).toBe(2);
      for (const x of d) {
        const rong = x.split(": ")[1].length * PT + (nhan.length + 2) * 7;      // chữ thường trung bình dưới 7pt
        expect(rong).toBeGreaterThan(DONG * 0.85); expect(rong).toBeLessThanOrEqual(DONG);
      }
    }
  });
  it("ô giữa câu ngắn hơn, mọi ô đều có dòng chấm", () => {
    expect(chu.find((x) => x.startsWith("Hôm nay"))).toContain(`tại ${cham("chu", true)}, chúng tôi`);
    expect(chu).toContain(`Ngân hàng: ${cham("chu")}`);
    expect(cham("chu", true).length).toBeLessThan(cham("chu").length);
  });
});
