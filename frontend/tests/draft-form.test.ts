/** Lõi thẻ điền: ẩn/hiện, kiểm ô, thứ tự nguồn điền sẵn, bộ nhớ. */
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  VAI_TRO, chamNghin, conThieu, congThang, dienBoNho, dienSan, doc, docBoNho, goNgay, hieuLuc, kiem, kyLai, ngayISO, oDauTien, readMemory, type BanDien, type GiaTri, type MauVanBan,
} from "@/lib/draft-form";
import KHAI_BAO from "./fixtures/draft-vay.json";

const VAY = KHAI_BAO as unknown as MauVanBan;
const NAY = "2026-12-23";
const DU: GiaTri = { so_tien: "60.000.000", ngay_giao: "2026-12-25", hinh_thuc_giao: "tien_mat", thoi_han_kieu: "theo_thang", thoi_han_thang: "6", cach_tra: "mot_lan",
  co_lai: "co", lai_suat: "12", tra_lai: "cung_goc", tra_truoc_han: "theo_luat", cho_vay_ho_ten: "A B", vay_ho_ten: "C D" };
const ban = (v: GiaTri, vai_tro: string | null = "ben_vay"): BanDien => ({ v, nguon: {}, vai_tro });
const k = (v: GiaTri, vt?: string | null) => kiem(VAY, ban({ ...DU, ...v }, vt === undefined ? "ben_vay" : vt), NAY);

describe("kiểm ô", () => {
  it("đủ mục bắt buộc thì tạo được; thiếu căn cước chỉ nhắc", () => {
    const r = k({});
    expect([r.thieu, r.loi]).toEqual([[], {}]);
    expect(r.nhac.vay_can_cuoc).toContain("dòng chấm");
    expect(conThieu(k({ so_tien: "", vay_ho_ten: " " }))).toBe(2);
  });

  it("chưa chọn vai trò thì không cho tạo, và là ô đầu tiên", () => {
    const r = k({ so_tien: "" }, null);
    expect(r.thieu).toEqual([VAI_TRO, "so_tien"]);
    expect(oDauTien(VAY, r)).toBe(VAI_TRO);
    expect(k({}, "ben_la").thieu).toEqual([VAI_TRO]);
  });

  it("lãi vượt trần: chặn, nêu điều luật; nhập theo tháng thì đổi ra năm trước khi so", () => {
    expect(k({ lai_suat: "20" }).loi).toEqual({});
    expect(k({ lai_suat: "20,01" }).loi.lai_suat).toBe("Lãi suất 20,01%/năm vượt mức trần 20%/năm (Điều 468 khoản 1 Bộ luật Dân sự 2015). Phần vượt quá không có hiệu lực.");
    expect(k({ lai_suat: "1,5", [kyLai("lai_suat")]: "thang" }).loi).toEqual({});
    expect(k({ lai_suat: "2", [kyLai("lai_suat")]: "thang" }).loi.lai_suat).toContain("24%/năm");
    expect(conThieu(k({ lai_suat: "30" }))).toBe(1);
    for (const s of ["0", "abc", "-3", "1,2,3"]) expect(k({ lai_suat: s }).loi.lai_suat, s).toBeTruthy();
  });

  it("chọn có lãi mà bỏ trống mức lãi thì không cho tạo; chọn không lãi thì mức lãi cũ không tính", () => {
    expect(k({ lai_suat: "" }).thieu).toEqual(["lai_suat"]);
    const r = k({ co_lai: "khong", lai_suat: "50", lai_cham_tra: "theo_luat" });
    expect([r.loi, r.thieu]).toEqual([{}, []]);
    expect(hieuLuc(VAY, { ...DU, co_lai: "khong", lai_suat: "50" }).x.lai_suat).toBeUndefined();
  });

  it("ngày trả phải sau ngày giao; ngày giao đã qua thì nhắc thật và vẫn cho đi tiếp", () => {
    const den = { thoi_han_kieu: "den_ngay", cach_tra: "" };
    expect(k({ ...den, ngay_tra: "2026-12-25" }).loi.ngay_tra).toBe("Ngày trả phải sau ngày giao tiền (25/12/2026).");
    expect(k({ ...den, ngay_tra: "2026-12-26" }).loi).toEqual({});
    expect(k({ ...den, ngay_tra: "2027-02-30" }).loi.ngay_tra).toBeTruthy();
    const r = k({ ngay_giao: "2026-12-20" });
    expect(r.nhac.ngay_giao).toBe("Nếu tiền đã đưa rồi thì nên dùng giấy xác nhận nợ, loại này mình chưa soạn được.");
    expect(conThieu(r)).toBe(0);
    expect(k({ ngay_giao: NAY }).nhac.ngay_giao).toBeUndefined();
  });

  it("ngày gõ theo ngày/tháng/năm, tự thêm dấu gạch, không bao giờ hiểu thành tháng/ngày", () => {
    for (const s of ["5/1/2027", "05/01/2027", "05-01-2027", "05.01.2027", "2027-01-05"]) expect(ngayISO(s), s).toBe("2027-01-05");
    for (const s of ["12/20/2026", "31/02/2027", "5/1/27", "05/01", "abc", "00/01/2027"]) expect(ngayISO(s), s).toBeNull();
    expect(ngayISO("29/02/2028")).toBe("2028-02-29");
    let v = "";
    for (const c of "05012027") v = goNgay(v + c, v);
    expect(v).toBe("05/01/2027");
    for (const [s, truoc, ra] of [["5/1/2027", "5/1/202", "5/1/2027"], ["05//", "05/", "05/"], ["05", "05/", "05"], ["05/1/", "05/1", "05/1/"], ["20122026", "", "20/12/2026"]]) expect(goNgay(s, truoc), s).toBe(ra);
    expect(k({ ngay_giao: "12/25/2026" }).loi.ngay_giao).toContain("ngày/tháng/năm");
  });

  it("ký tự điều khiển dán vào bị bỏ, để không hỏng file Word", () => {
    expect(hieuLuc(VAY, { ...DU, vay_ho_ten: "Lê\u0001 Văn\u000b Cam" }).x.vay_ho_ten).toBe("Lê Văn Cam");
  });

  it("căn cước, điện thoại, năm sinh, số tiền", () => {
    expect(k({ vay_can_cuoc: "001 090 054 321" }).loi).toEqual({});
    expect(k({ vay_can_cuoc: "00109005432" }).loi.vay_can_cuoc).toContain("12 chữ số");
    expect(k({ vay_dien_thoai: "12345" }).loi.vay_dien_thoai).toBeTruthy();
    expect(k({ vay_nam_sinh: "2010" }).nhac.vay_nam_sinh).toContain("18 tuổi");
    expect(k({ vay_nam_sinh: "2030" }).loi.vay_nam_sinh).toBeTruthy();
    for (const s of ["0", "-5", "50 triệu"]) expect(k({ so_tien: s }).loi.so_tien, s).toBeTruthy();
    expect(chamNghin("0060000000")).toBe("60.000.000");
    expect(congThang("2027-01-31", 1)).toBe("2027-02-28");
    expect(congThang("2026-12-25", 6)).toBe("2027-06-25");
  });
});

describe("điền sẵn", () => {
  it("tin nhắn > gợi ý; ô suy ra được chọn theo; không đè ô người dùng đã sửa hay đã xoá trống", () => {
    const b = dienSan(VAY, { so_tien: "50000000", lai_suat: "1.5", thoi_han_thang: "6", ngay_ky: "2027-01-01" }, ban({ ngay_giao: "2027-02-02", lai_cham_tra: "" }), NAY);
    expect(b.v).toMatchObject({ so_tien: "50.000.000", lai_suat: "1,5", thoi_han_kieu: "theo_thang", co_lai: "co", ngay_ky: "01/01/2027", ngay_giao: "2027-02-02", lai_cham_tra: "" });
    expect(b.nguon).toMatchObject({ so_tien: "tin_nhan", co_lai: "tin_nhan", ngay_ky: "tin_nhan", tra_truoc_han: "goi_y" });
    expect(b.nguon.ngay_giao).toBeUndefined();
    expect(dienSan(VAY, {}, ban({}), NAY).v.ngay_ky).toBe("23/12/2026");
    expect(doc(VAY.truong[0], b.v)).toBe("50000000");
  });

  it("bộ nhớ: chỉ câu về chính người dùng; hai năm sinh thì để trống", () => {
    expect(docBoNho(["Người dùng sinh năm 2003", "Con trai người dùng sinh năm 2020", "Người dùng tên Lê Văn Cam", "Mẹ của Người dùng tên Trần Thị Bưởi"])).toEqual({ nam_sinh: "2003", ho_ten: "Lê Văn Cam" });
    expect(docBoNho(["Người dùng sinh năm 2005 theo giấy tờ nhưng thực tế 2003"])).toEqual({ hai_nam_sinh: true });
    expect(docBoNho(["Người dùng sinh năm 2005", "Người dùng sinh năm 2003"])).toEqual({ hai_nam_sinh: true });
    expect(docBoNho(["Người dùng tên công ty là gì"])).toEqual({});
  });

  it("bộ nhớ chỉ vào bên của người dùng, đổi vai trò thì đi theo, ô đã sửa giữ nguyên", () => {
    const nho = { ho_ten: "Lê Văn Cam", nam_sinh: "2003" };
    expect(dienBoNho(VAY, nho, ban({}, null)).v).toEqual({});
    const a = dienBoNho(VAY, nho, ban({ vay_ho_ten: "Tự gõ" }));
    expect(a.v).toEqual({ vay_ho_ten: "Tự gõ", vay_nam_sinh: "2003" });
    const doi = dienBoNho(VAY, nho, { ...a, vai_tro: "ben_cho_vay" });
    expect(doi.v).toEqual({ vay_ho_ten: "Tự gõ", cho_vay_ho_ten: "Lê Văn Cam", cho_vay_nam_sinh: "2003" });
    expect(doi.nguon).toEqual({ cho_vay_ho_ten: "bo_nho", cho_vay_nam_sinh: "bo_nho" });
  });

  afterEach(() => vi.unstubAllGlobals());
  it("tắt bộ nhớ, lỗi hoặc không có dịch vụ thì không đọc tiếp", async () => {
    for (const [status, body, so] of [[200, { mode: "off" }, 1], [503, {}, 1], [200, {}, 1], [200, { mode: "no_sensitive" }, 2]] as const) {
      const f = vi.fn(async (u: string) => new Response(JSON.stringify(u.endsWith("/settings") ? body : { memories: [{ fact: "Người dùng sinh năm 2003" }] }), { status }));
      vi.stubGlobal("fetch", f);
      expect(await readMemory("u1", "t")).toEqual(so === 2 ? { nam_sinh: "2003" } : {});
      expect(f).toHaveBeenCalledTimes(so);
    }
  });
});
