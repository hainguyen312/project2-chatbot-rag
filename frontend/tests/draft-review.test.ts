/** Bản gửi rà soát và dòng chấm (docs/specs/drafting-v1/03-thiet-ke.md mục 5, 7). */
import { describe, expect, it } from "vitest";
import { banGui, cham, chuThuan, dungVanBan, khoanDu } from "@/lib/draft-build";
import type { GiaTri, MauVanBan } from "@/lib/draft-form";
import { chonSan, type PrepareResult } from "@/lib/review-v2";
import { maskWith, unmaskWith } from "@/lib/review-chat";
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
    expect(chu).not.toMatch(/Mẫu (nháp|thử nghiệm)/);
    for (const k of ks) if (k.k !== "muc") expect(chu).toContain(k.k === "khoan" ? khoanDu(k) : k.chu);
    await expect(`${chu}\n`).toMatchFileSnapshot("./fixtures/draft-vay-gui-ra-soat.txt");
  });

  const HAI_BEN: [string, GiaTri][] = [
    ["căn hộ, phòng, tên có dấu nháy", { cho_vay_ho_ten: "H'Hen Niê", cho_vay_dia_chi: "căn hộ 1205 toà A chung cư Mẫu", vay_dia_chi: "P. 301, nhà B2" }],
    ["tên gõ chữ thường, tên một từ", { cho_vay_ho_ten: "trần thị bưởi", vay_ho_ten: "cam" }],
    ["hai bên trùng họ tên và địa chỉ", { cho_vay_ho_ten: "Lê Văn Cam", vay_ho_ten: "Lê Văn Cam", cho_vay_dia_chi: "xóm Mẫu", vay_dia_chi: "xóm Mẫu" }],
    ["mục đích vay nhắc lại thông tin hai bên", { muc_dich: "trả nợ thay cho LÊ VĂN CAM, điện thoại 0900000002" }],
  ];
  it.each(HAI_BEN)("không giá trị định danh nào trong bản gửi: %s", (_, them) => {
    const v = { ...V, ...them }, g = banGui(VAY, v)!;
    for (const t of VAY.truong) if (t.nhan_che && t.nhan_che !== "quy_tac") expect(g.chu.toLowerCase(), t.id).not.toContain(v[t.id].toLowerCase());
    // Thay nhãn ngược lại ra đúng bản xem trước (trừ chữ hoa thường của phần nhắc lại trong mục đích vay)
    expect(unmaskWith(g.chu, g.anh_xa).toLowerCase()).toBe(chuThuan(dungVanBan(VAY, v)).toLowerCase());
    // Hai bên luôn là hai nhãn khác nhau, đúng thứ tự bên cho vay rồi bên vay
    expect(g.anh_xa).toMatchObject({ "[CA_NHAN_1]": v.cho_vay_ho_ten, "[CA_NHAN_2]": v.vay_ho_ten });
    expect(g.chu.match(/^Họ và tên: .*$/gm)).toEqual(["Họ và tên: [CA_NHAN_1]", "Họ và tên: [CA_NHAN_2]"]);
    expect(g.con_lai).toEqual(["Mục đích vay"]);
  });
  it("backend cũ chưa khai nhan_che: không có bản gửi, thay vì gửi nguyên giá trị", () => {
    const bo = (ids: string[]) => ({ ...VAY, truong: VAY.truong.map((t) => (ids.includes(t.id) ? { ...t, dinh_danh: undefined, nhan_che: undefined } : t)) });
    expect(banGui(bo(VAY.truong.map((t) => t.id)), V)).toBeUndefined();
    expect(banGui(bo(["vay_ho_ten"]), V)).toBeUndefined();
  });
  it("ô trống vẫn là dòng chấm, không thành nhãn; ô không định danh giữ nguyên", () => {
    const g = banGui(VAY, { ...V, vay_can_cuoc: "", noi_ky: "" })!;
    expect(g.chu).toContain(`Số căn cước: ${cham("can_cuoc")}`);
    expect(g.chu).toContain("60.000.000 đồng (bằng chữ: Sáu mươi triệu đồng)");
    expect(g.chu).toContain("Lãi suất vay là 12%/năm");
    expect(Object.keys(g.anh_xa).some((k) => k.startsWith("[NOI_KY"))).toBe(false);
  });
  it("khớp file mẫu mà test bộ che của máy chủ đọc", async () => {
    const g = banGui(VAY, { ...V, muc_dich: "trả nợ thay cho ông Nguyễn Văn Quýt, số điện thoại 0911111111" })!;
    expect(maskWith("Lê Văn Cam", g.anh_xa)).toBe("[CA_NHAN_2]");
    await expect(`${g.chu}\n`).toMatchFileSnapshot("./fixtures/draft-vay-da-thay-nhan.txt");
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
