import * as docx from "docx";
import { strFromU8, unzipSync } from "fflate";
import { describe, expect, it } from "vitest";
import { cachIn, chuThuan, dungVanBan, phanLuu } from "@/lib/draft-build";
import { xetChu } from "@/lib/draft-chu";
import { taiLieu } from "@/lib/draft-docx";
import { conThieu, dienSan, dung, hieuLuc, kiem, type GiaTri, type MauVanBan } from "@/lib/draft-form";
import KHAI_BAO from "./fixtures/draft-uy-quyen.json";

const UQ = KHAI_BAO as unknown as MauVanBan, NAY = "2026-12-24";
const NEN: GiaTri = {
  loai_viec: "nhan", mo_ta_viec: "Trích lục khai sinh của tôi, theo giấy hẹn số 123", noi_lam: "UBND phường Bến Thành, 92 đường Thử", thu_lao: "khong", thoi_han_kieu: "xong_viec", uy_quyen_lai: "khong", nguoi_ky: "mot",
  thoi_han_thang: "3", ngay_het_han: "20/06/2027",
  uq_ho_ten: "Nguyễn Văn An", uq_nam_sinh: "1980", uq_can_cuoc: "001122334455", uq_dia_chi: "12 phố Một", uq_dien_thoai: "0911111111",
  duq_ho_ten: "Trần Thị Bưởi", duq_nam_sinh: "1985", duq_can_cuoc: "554433221100", duq_dia_chi: "34 phố Hai", duq_dien_thoai: "0922222222",
};
const chu = (v: GiaTri) => chuThuan(dungVanBan(UQ, { ...NEN, ...v }));
const loi = (v: GiaTri, nay = NAY) => kiem(UQ, { v: { ...NEN, ...v }, nguon: {}, vai_tro: "ben_uy_quyen" }, nay);
const xet = xetChu.bind(null, UQ.truong.find((t) => t.id === "mo_ta_viec")!.xet_chu!);

describe("giấy uỷ quyền: mọi cách chọn", () => {
  let xs: GiaTri[] = [NEN];
  for (const t of UQ.truong) if (t.kieu === "chon" && t.id !== "thu_lao") xs = xs.flatMap((v) => t.lua_chon!.map((c) => ({ ...v, [t.id]: c.ma })));

  it("không còn chỗ trống, không sót dấu mẫu, dẫn đúng số khoản", () => {
    expect(xs.length).toBe(5 * 3 * 2 * 2);
    for (const v of xs) {
      expect(conThieu(kiem(UQ, { v, nguon: {}, vai_tro: "ben_uy_quyen" }, NAY))).toBe(0);
      const ks = dungVanBan(UQ, v), khoan = Object.fromEntries(ks.filter((k) => k.k === "khoan").map((k) => [k.so!, k.chu]));
      const than = ks.filter((k) => k.k !== "noi_ngay");     // dòng nơi, ngày ký luôn để điền tay
      expect(chuThuan(than)).not.toMatch(/[{}…]|undefined|null/);
      expect(khoan["1.3"]).toContain("nêu tại khoản 1.1.");
      expect(khoan["1.1"]).toContain(NEN.mo_ta_viec);
      expect(khoan["5.2"]).toContain("nêu tại khoản 1.2.");
      expect(khoan["1.2"]).toContain(NEN.noi_lam);
      for (const k of ks) for (const [, n] of k.chu.matchAll(/khoản (\d\.\d)/g)) expect(khoan[n]).toBeTruthy();
      expect(ks.filter((k) => k.k === "ky").map((k) => k.chu.split("\n")[0])).toEqual(v.nguoi_ky === "hai" ? ["NGƯỜI UỶ QUYỀN", "NGƯỜI ĐƯỢC UỶ QUYỀN"] : ["NGƯỜI UỶ QUYỀN"]);
    }
  });

  it("một chữ ký thì giấy không hứa thay người chưa ký; hai chữ ký thì giữ câu cũ", () => {
    expect(chu({ nguoi_ky: "mot" })).toContain("Tôi yêu cầu người được uỷ quyền báo cho tôi kết quả");
    expect(chu({ nguoi_ky: "mot" })).not.toMatch(/Tôi đã đọc và nhận làm/);
    expect(chu({ nguoi_ky: "hai" })).toMatch(/\. Người được uỷ quyền báo cho tôi kết quả/);
    expect(chu({ nguoi_ky: "hai" })).toContain("NGƯỜI ĐƯỢC UỶ QUYỀN\n(Ký, ghi rõ họ tên)\nTôi đã đọc và nhận làm việc nêu trong giấy này.\nTrần Thị Bưởi");
  });

  it("chưa điền gì thì in dòng chấm, không in mã của lựa chọn", () => {
    expect(chuThuan(dungVanBan(UQ, {}))).not.toMatch(/[{}]|undefined|xong_viec/);
  });

  it("lời nhắc chứng thực khớp loại việc, không nêu phí, không hứa", () => {
    for (const v of xs) {
      const c = cachIn(UQ, v)!.join("\n");
      expect(c).toContain("UBND xã, phường hoặc tổ chức hành nghề công chứng");
      expect(c).not.toMatch(/phí|đồng|sẽ được|chắc chắn|ký nháy/);
      expect(/chứng thực giao dịch/.test(c)).toBe(v.loai_viec === "hang");
      expect(/khoan ký/.test(c)).toBe(v.loai_viec !== "hang");
      expect(/Cả hai người cùng/.test(c)).toBe(v.loai_viec !== "hang" && v.nguoi_ky === "hai");
    }
  });
});

describe("chặn và nhắc trên thẻ", () => {
  it("có thù lao thì không tạo được", () => {
    expect(loi({ thu_lao: "co" }).loi.thu_lao).toMatch(/không trả thù lao.*văn phòng công chứng/);
    expect(dienSan(UQ, {}, { v: {}, nguon: {}, vai_tro: null }, NAY).v.thu_lao).toBeUndefined();           // không chọn sẵn
  });

  it("thời hạn tối đa 12 tháng, ngày hết hạn trong 01 năm", () => {
    const t = (n: string) => loi({ thoi_han_kieu: "so_thang", thoi_han_thang: n }).loi.thoi_han_thang;
    const d = (n: string) => loi({ thoi_han_kieu: "den_ngay", ngay_het_han: n }).loi.ngay_het_han;
    expect([t("1"), t("12")]).toEqual([undefined, undefined]);
    expect(t("13")).toMatch(/không được quá 12/);
    expect([d("24/12/2026"), d("24/12/2027")]).toEqual([undefined, undefined]);
    expect(d("25/12/2027")).toMatch(/không được quá ngày 24\/12\/2027/);
    expect(d("23/12/2026")).toMatch(/lùi về trước hôm nay/);
    expect(loi({ thoi_han_kieu: "xong_viec", thoi_han_thang: "99" }).loi).toEqual({});                     // ô ẩn không chặn
    expect(dienSan(UQ, { thoi_han_thang: "3" }, { v: {}, nguon: {}, vai_tro: null }, NAY).v).toMatchObject({ thoi_han_kieu: "so_thang", thoi_han_thang: "3" });
  });

  it("nhắc hỏi nơi nhận khi một trong hai người có thể chưa đủ 18 tuổi, không chặn", () => {
    const k = loi({ uq_nam_sinh: "2009", duq_nam_sinh: "2010" });
    expect(k.nhac.uq_nam_sinh).toMatch(/Hỏi nơi nhận trước.*Điều 21/);
    expect(k.nhac.duq_nam_sinh).toMatch(/Hỏi nơi nhận trước.*Điều 138 khoản 3/);
    expect(k.loi).toEqual({});
    expect(loi({}).nhac.uq_nam_sinh).toBeUndefined();
  });

  it("chắc chắn dưới 15 tuổi theo năm sinh thì chặn cả hai bên; đúng 15 năm thì còn tuỳ ngày sinh, chỉ nhắc", () => {
    for (const [o, dieu] of [["uq_nam_sinh", /chưa đủ 15 tuổi.*Điều 21/], ["duq_nam_sinh", /chưa đủ 15 tuổi.*Điều 138 khoản 3/]] as const) {
      expect(loi({ [o]: "2012" }).loi[o]).toMatch(dieu);
      expect(loi({ [o]: "2011" }).loi).toEqual({});
      expect(loi({ [o]: "2011" }).nhac[o]).toMatch(/có thể chưa đủ 18 tuổi/);
      expect(loi({ [o]: "2012" }, "2027-01-01").loi).toEqual({});              // sang năm 2027 thì chưa chắc nữa
    }
  });

  const CHAN: [string, RegExp][] = [
    ["nhận tiền bán hàng tháng 12", /tiền/], ["Nhận hộ tôi số tiền 5 triệu", /tiền/], ["nhan tien giup toi", /tiền/], ["nhận 5.000.000 đồng từ anh Nam", /tiền/], ["nhận giấy tờ và tiền", /tiền/], ["nhận lương tháng 12", /tiền/],
    ["Rút tiền ở ngân hàng", /tiền/], ["rút sổ tiết kiệm", /tiền/], ["nộp hồ sơ vay vốn", /vay/], ["ký giấy vay giúp tôi", /vay/], ["ho so vay ngan hang", /vay/],
    ["bán xe máy", /bán/], ["ban nha giup toi", /bán/], ["nộp hồ sơ chuyển nhượng căn hộ", /chuyển nhượng/], ["CHUYỂN NHƯỢNG", /chuyển nhượng/], ["nhận sổ đỏ", /nhà đất/], ["Lấy Sổ Đỏ ở huyện", /nhà đất/], ["nhận sổ hồng", /nhà đất/],
    ["đăng ký xe máy", /sang tên xe/], ["dang ky xe", /sang tên xe/], ["sang tên xe cho tôi", /sang tên xe/], ["nhận biển số", /sang tên xe/],
    ["nộp đơn ly hôn", /ly hôn/], ["nop don ly hon", /ly hôn/], ["nộp đơn khởi kiện", /kiện tụng/], ["theo vụ kiện của tôi", /kiện tụng/], ["nộp giấy tờ ở toà án", /Toà án/], ["nộp giấy ở TÒA ÁN nhân dân", /Toà án/], ["ra toà thay tôi", /Toà án/],
    ["Trích lục khai sinh, sau đó rút tiền giúp tôi", /tiền/],
    ["nhận cọc thuê phòng", /tiền/], ["lấy lại cọc giúp tôi", /tiền/], ["nhan tien coc", /tiền/], ["nhận đặt cọc", /tiền/], ["nhận chuyển khoản thay tôi", /tiền/], ["nhan chuyen khoan", /tiền/], ["nhận giấy báo và nhận tiền", /tiền/],
    ["giao dịch nhà đất", /nhà đất/], ["mua căn hộ", /nhà đất/], ["làm thủ tục mua một mảnh đất", /nhà đất/], ["mua nha giup toi", /nhà đất/], ["giao dịch bất động sản", /nhà đất/],
    ["nộp đơn khiếu nại", /khiếu nại/], ["nop don khieu nai", /khiếu nại/], ["nộp đơn tố cáo", /tố cáo/], ["nop don to cao", /tố cáo/], ["tố cáo hàng xóm", /tố cáo/],
  ];
  it.each(CHAN)("chặn: %s", (s, vi) => {
    expect(xet(s).chan).toMatch(vi);
    expect(xet(s).chan).toMatch(/vì .*văn phòng công chứng(?: hoặc luật sư)?\.$/);
    expect(loi({ mo_ta_viec: s }).loi.mo_ta_viec).toMatch(vi);
    expect(loi({ noi_lam: s }).loi.noi_lam).toMatch(vi);
  });

  it.each([
    "nhận xe đạp đồ chơi", "nộp hồ sơ xin việc ở ngân hàng", "nhận bằng ở Trường Đại học Luật", "Trích lục khai sinh của tôi, theo giấy hẹn số 123", "nhận bưu kiện", "nhận 2 kiện hàng", "nhận kiện quần áo", "nộp đủ điều kiện dự thi",
    "nhân tiện nộp giúp hồ sơ nhập học", "nhận váy cưới đã đặt", "nhận sơ đồ lớp học", "nhận bản sao học bạ", "nhan ban sao hoc ba", "nhận hoá đơn tiền điện", "nhận biên lai thu tiền học", "nhận hàng ở cửa hàng bán lẻ",
    "Toà nhà A2, 12 đường Láng", "toà soạn báo Tuổi Trẻ", "Toà S1.02 khu đô thị", "nhận vé ở quầy bán vé", "nhận 2 đồng hồ", "nhận đồng phục cho con", "nhận lương thực cứu trợ", "đăng ký khai sinh cho con", "nhận quà tặng cho con", "nhận đơn thuốc", "bạn tôi nhận giúp thư",
    "nhận hợp đồng lao động của tôi", "nộp hồ sơ thuê nhà ở xã hội", "nhận giấy báo chuyển khoản", "nhận cốc sứ đã đặt", "nhận tủ to cao 2 mét", "nhận sách mua ở nhà sách", "nhận thuốc mua nhà thuốc Long Châu", "nhận đất nặn cho con", "nhận biên nhận đặt cọc",
    "ký hợp đồng thay tôi", "ký giấy tờ thay tôi", "thuê nhà", "nhận linh kiện máy tính", "nhận bảng điểm", "nhận hồ sơ người bán gửi", "gửi xe ở bãi xe số 2", "nhận chứng chỉ ở trung tâm ngoại ngữ",
  ])("không chặn nhầm: %s", (s) => {
    expect(xet(s).chan).toBeUndefined();
    expect(loi({ mo_ta_viec: s, noi_lam: s }).loi).toEqual({});
  });

  it("chưa chắc thì chỉ nhắc, việc thường thì không nhắc gì", () => {
    expect(xet("nộp hồ sơ xin việc ở ngân hàng").nhac).toMatch(/mẫu riêng/);
    for (const s of ["ký hợp đồng thay tôi", "ký giấy tờ thay tôi", "thuê nhà giúp tôi", "nộp hồ sơ thuê nhà ở xã hội", "ky hop dong"]) expect(xet(s).nhac, s).toMatch(/chỉ cho ký giấy giao nhận/);
    for (const s of ["nhận hợp đồng lao động của tôi", "nhận giấy báo chuyển khoản"]) expect(xet(s), s).toEqual({});
    expect(xet("nộp tiền điện").nhac).toMatch(/nhận, rút hay vay tiền/);
    expect(xet("nhận giấy tờ xe").nhac).toMatch(/công chứng/);
    expect(xet("nộp tờ khai đăng ký kết hôn").nhac).toMatch(/tự mình đi làm/);
    for (const s of ["Trích lục khai sinh của tôi", "nhận xe đạp đồ chơi", "nhận bằng ở Trường Đại học Luật", "nhận bưu kiện"]) expect(xet(s)).toEqual({});
  });
});

describe("lưu, rà soát, in", () => {
  it("hai vai: chỉ thông tin của mình được lưu; mô tả việc, nơi làm và bên kia thì không", () => {
    for (const [vai, minh, kia] of [["ben_uy_quyen", "uq_", "duq_"], ["ben_duoc_uy_quyen", "duq_", "uq_"]]) {
      const l = phanLuu(UQ, vai, NEN)!;
      expect(Object.keys(l).filter((k) => k.startsWith(minh)).length).toBe(5);
      expect(Object.keys(l).filter((k) => k.startsWith(kia) || ["mo_ta_viec", "noi_lam"].includes(k))).toEqual([]);
      expect(l.loai_viec).toBe("nhan");
    }
  });

  it("không có loại bên bộ rà soát", () => { expect(UQ.ra_soat ?? null).toBeNull(); });

  it("Word: một người ký thì ô bên trái trống", async () => {
    const xml = async (v: GiaTri) => strFromU8(unzipSync(new Uint8Array(await docx.Packer.toArrayBuffer(taiLieu(docx, dungVanBan(UQ, { ...NEN, ...v }), UQ.ten))))["word/document.xml"]);
    const mot = await xml({}), hai = await xml({ nguoi_ky: "hai" });
    expect([mot, hai].map((s) => s.match(/<w:tc>/g)!.length)).toEqual([4, 4]);     // hàng đầu và hàng tên
    for (const i of [1, 3]) expect(mot.split("<w:tc>")[i]).not.toMatch(/<w:t[ >]/);
    expect(dung({ khac: { nguoi_ky: "hai" } }, hieuLuc(UQ, NEN).x)).toBe(true);
  });
});
