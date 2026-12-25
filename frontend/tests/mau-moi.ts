/** Dữ liệu giả dùng chung cho test các mẫu thêm sau (mau-moi.test.ts, draft-review-variants.test.ts, draft-spy.test.tsx). Không có người, số, địa chỉ thật. */
import type { GiaTri, MauVanBan } from "@/lib/draft-form";
import DAT_COC from "./fixtures/draft-dat-coc.json";
import THUE_NHA from "./fixtures/draft-thue-nha.json";
import MUA_BAN from "./fixtures/draft-mua-ban.json";
import DICH_VU from "./fixtures/draft-dich-vu.json";
import BAN_XE from "./fixtures/draft-ban-xe.json";

export type MauMoi = {
  mau: MauVanBan;
  /** Hai vai và tiền tố ô của mỗi vai. */
  vai: [[string, string], [string, string]];
  so_to_hop: number;
  /** Bộ rà soát chưa có loại này: thẻ không có nút rà soát, không có file ở evaluation/drafting_review. */
  khong_ra_soat?: true;
  /** Đủ mọi ô, dùng làm nền khi thử từng cách chọn. */
  day_du: GiaTri;
  /** Ba bản Word để đọc: [tên file, bên của người dùng, giá trị]. */
  word: [string, string, GiaTri][];
  /** Giá trị có dấu riêng cho test spy; ô nào không ghi thì lấy từ `day_du`. */
  spy: GiaTri;
};

const NGUOI = (p: string, i: 1 | 2): GiaTri => ({
  [`${p}_ho_ten`]: ["Trần Thị Bưởi", "Lê Văn Cam"][i - 1], [`${p}_nam_sinh`]: ["1980", "1990"][i - 1], [`${p}_can_cuoc`]: ["001180000001", "001090000002"][i - 1],
  [`${p}_dia_chi`]: ["thôn Đoài, xã Yên Bình, thành phố Hà Nội", "số 12 đường Hoa Mai, phường Yên Hoà, thành phố Hà Nội"][i - 1], [`${p}_dien_thoai`]: ["0900000001", "0900000002"][i - 1],
});
const DAI = (p: string): GiaTri => ({
  [`${p}_ho_ten`]: "Công Tằng Tôn Nữ Thị Hoàng Nguyên Phương Quỳnh Trâm Anh",
  [`${p}_dia_chi`]: "căn hộ số 2508, tầng 25, tòa nhà Ví Dụ Một, khu đô thị Thử Nghiệm Phía Đông Mở Rộng, ngõ 215/34/7 đường Nguyễn Văn Thử Dài, tổ dân phố số 18, phường Ví Dụ Trung, thành phố Hồ Chí Minh",
});
const SPY = (a: string, b: string): GiaTri => ({
  [`${a}_ho_ten`]: "Tên ZQMot", [`${a}_nam_sinh`]: "1957", [`${a}_can_cuoc`]: "010203040507", [`${a}_dia_chi`]: "DIACHIZQMOT", [`${a}_dien_thoai`]: "0918273641",
  [`${b}_ho_ten`]: "Tên ZQHai", [`${b}_nam_sinh`]: "1963", [`${b}_can_cuoc`]: "070605040301", [`${b}_dia_chi`]: "DIACHIZQHAI", [`${b}_dien_thoai`]: "0987612345",
  noi_ky: "NOIKYZQ", ngay_ky: "19/08/2031",
});
const KY = { ngay_ky: "02/01/2027", noi_ky: "phường Yên Hoà, thành phố Hà Nội" };
const CK = { hinh_thuc_giao: "chuyen_khoan", so_tai_khoan: "19031234567018", ngan_hang: "Ngân hàng Ví Dụ" }, CK_SPY = { hinh_thuc_giao: "chuyen_khoan", so_tai_khoan: "918273645546372", ngan_hang: "NGANHANGZQ" };
export const PII = ["Trần Thị Bưởi", "Lê Văn Cam", "001180000001", "001090000002", "0900000001", "0900000002", "thôn Đoài", "số 12 đường Hoa Mai", "19031234567018", "Ngân hàng Ví Dụ"];

const COC: GiaTri = {
  ...NGUOI("dat", 1), ...NGUOI("nhan", 2), ...KY, ...CK, loai_viec: "nha_dat", bao_dam: "giao_ket",
  mo_ta_nha_dat: "nhà hai tầng và 60 m2 đất tại số 7 phố Thử, thửa đất số 15, tờ bản đồ số 3, giấy chứng nhận số AB 000111", mo_ta_thue: "phòng 302, số 7 phố Thử, 25 m2",
  mo_ta_mua_ban: "máy ảnh cũ, kèm một ống kính, còn dùng tốt", mo_ta_dich_vu: "chụp ảnh cưới ngày 20/03/2027",
  gia_du_kien: "3.250.000.000", so_tien_coc: "150.000.000", ngay_giao_coc: "02/01/2027", han_ky: "02/03/2027", ngay_hop_dong_chinh: "20/12/2026", han_thuc_hien: "02/03/2027", khi_xong: "tru_tien", khi_tu_choi: "theo_luat", so_ngay_tra: "7",
};
const THUE: GiaTri = {
  ...NGUOI("cho_thue", 1), ...NGUOI("thue", 2), ...KY, ...CK, loai_nha: "can_ho", dia_chi_nha: "căn hộ 1203, toà Ví Dụ, số 9 phố Thử, phường Yên Hoà, thành phố Hà Nội", dac_diem: "68 m2, hai phòng ngủ, hai phòng vệ sinh, còn tốt",
  thua_dat: "thửa đất số 21, tờ bản đồ số 4", do_dac: "hai giường, một tủ lạnh, hai máy lạnh", so_nguoi_o: "4", ngay_giao: "04/01/2027", thoi_han_thang: "6", gia_thue: "9.500.000", ky_tra: "hang_thang", ngay_tra: "5",
  tang_gia: "giu_nguyen", co_coc: "co", tien_coc: "19.000.000", so_ngay_tra_coc: "7", dien_nuoc: "dong_ho", gia_dien: "3.500", gia_nuoc: "25.000", dich_vu_khac: "Internet 200.000 đồng/tháng", bao_truoc: "ngay_30", tra_nha_som: "theo_luat",
  thoa_thuan_khac: "Bên thuê được nuôi một con mèo",
};
const MUA: GiaTri = {
  ...NGUOI("ban", 1), ...NGUOI("mua", 2), ...KY, ...CK, mo_ta_hang: "máy tính xách tay Ví Dụ X1, màu bạc, số máy VD-000111", so_luong: "1", tinh_trang: "da_dung", loi_da_biet: "pin còn 80%, xước góc phải nắp máy", giay_to: "hoá đơn mua hàng, hộp, sạc theo máy",
  gia: "8.500.000", cach_tra: "tra_truoc", tien_tra_truoc: "2.000.000", ngay_giao: "05/01/2027", han_tra_sau: "05/03/2027", noi_giao: "nhà bên mua, số 12 đường Hoa Mai", phi_giao: "ben_ban", bao_hanh: "co", thang_bao_hanh: "3", thoa_thuan_khac: "bên bán cài lại máy trước khi giao",
};
const VIEC: GiaTri = {
  ...NGUOI("cung_ung", 1), ...NGUOI("su_dung", 2), ...KY, ...CK, cong_viec: "thiết kế logo và bộ nhận diện cho quán cà phê", ket_qua: "ba phương án logo, một bộ file in và file gốc, in rõ ở khổ 2 cm", cach_lam: "tu_chu", noi_lam: "tại nhà bên cung ứng dịch vụ", vat_tu: "ben_cung_ung",
  ngay_bat_dau: "04/01/2027", han_ban_giao: "04/02/2027", cach_tinh: "tron_goi", thu_lao: "6.000.000", tam_ung: "2.000.000", so_ngay_tra: "5", ngay_xem: "3", so_lan_sua: "2", san_pham: "so_huu", bao_truoc: "7", thoa_thuan_khac: "bên cung ứng dịch vụ được đưa logo vào hồ sơ năng lực",
};
const XE: GiaTri = {
  ...NGUOI("ban", 1), ...NGUOI("mua", 2), ...KY, ...CK, chu_xe: "ben_ban", vuong_mac: "khong", so_huu: "chung", loai_xe: "o_to", mo_ta_xe: "nhãn hiệu Ví Dụ, số loại VD5, màu trắng, sản xuất năm 2021", bien_so: "00A-000.11", so_khung: "VDKHUNG0000001", so_may: "VDMAY000001",
  bien_dau_gia: "ban_kem", loi_da_biet: "đã thay đèn trước, xước sườn phải", giay_to: "hai chìa khoá, sổ bảo hành", gia: "420.000.000", cach_tra: "giu_lai", tien_giu_lai: "20.000.000", ngay_giao: "12/01/2027", noi_giao: "nhà bên bán, thôn Đoài",
  phi_sang_ten: "ben_mua", thoa_thuan_khac: "bên bán rửa xe trước khi giao",
};

export const MAU_MOI: Record<string, MauMoi> = {
  dat_coc: {
    mau: DAT_COC as unknown as MauVanBan, vai: [["ben_dat_coc", "dat"], ["ben_nhan_dat_coc", "nhan"]], so_to_hop: 4 * 2 * 2 * 2 * 2, day_du: COC,
    word: [
      ["1. Don gian - dat coc mua may anh", "ben_dat_coc", { ...NGUOI("dat", 1), ...NGUOI("nhan", 2), ...KY, loai_viec: "mua_ban", bao_dam: "giao_ket", mo_ta_mua_ban: COC.mo_ta_mua_ban, so_tien_coc: "2.000.000", ngay_giao_coc: "02/01/2027", hinh_thuc_giao: "tien_mat",
        han_ky: "15/01/2027", khi_xong: "tru_tien", khi_tu_choi: "theo_luat" }],
      ["2. Day du - dat coc mua nha dat", "ben_dat_coc", COC],
      ["3. Ca kho - da ky hop dong, ten dai, thieu giay to, chi tra lai coc", "ben_nhan_dat_coc", { ...COC, ...DAI("dat"), ...DAI("nhan"), dat_can_cuoc: "", nhan_can_cuoc: "", nhan_dien_thoai: "", so_tai_khoan: "", ngan_hang: "", noi_ky: "", loai_viec: "thue_nha",
        bao_dam: "thuc_hien", khi_xong: "tra_lai", khi_tu_choi: "chi_tra_coc", so_ngay_tra: "", gia_du_kien: "12.345.678", so_tien_coc: "24.691.355" }],
    ],
    spy: { ...SPY("dat", "nhan"), ...CK_SPY, loai_viec: "nha_dat", bao_dam: "giao_ket", mo_ta_nha_dat: "NHADATZQ", gia_du_kien: "7351926481", so_tien_coc: "91735284", ngay_giao_coc: "27/08/2031", han_ky: "14/09/2031", khi_xong: "tru_tien", khi_tu_choi: "theo_luat", so_ngay_tra: "37" },
  },
  thue_nha: {
    mau: THUE_NHA as unknown as MauVanBan, vai: [["ben_cho_thue", "cho_thue"], ["ben_thue", "thue"]], so_to_hop: 3 * 3 * 2 * 2 * 2 * 3 * 3 * 2, day_du: THUE,
    word: [
      ["1. Don gian - thue phong tro", "ben_thue", { ...NGUOI("cho_thue", 1), ...NGUOI("thue", 2), ...KY, loai_nha: "phong", dia_chi_nha: "phòng 5, số 7 phố Thử, phường Yên Hoà, thành phố Hà Nội", dac_diem: "18 m2, có gác, vệ sinh riêng", ngay_giao: "04/01/2027", thoi_han_thang: "6",
        gia_thue: "2.800.000", ky_tra: "hang_thang", ngay_tra: "5", hinh_thuc_giao: "tien_mat", tang_gia: "giu_nguyen", co_coc: "khong", dien_nuoc: "hoa_don", bao_truoc: "ngay_30", tra_nha_som: "bao_truoc" }],
      ["2. Day du - thue can ho", "ben_cho_thue", THUE],
      ["3. Ca kho - ten dai, thieu giay to, tra ba thang, qua ngay luat moi", "ben_thue", { ...THUE, ...DAI("cho_thue"), ...DAI("thue"), loai_nha: "nha", dia_chi_nha: DAI("x").x_dia_chi, thua_dat: "", do_dac: "", so_nguoi_o: "", thoa_thuan_khac: "", dich_vu_khac: "", cho_thue_can_cuoc: "",
        cho_thue_dien_thoai: "", so_tai_khoan: "", ngan_hang: "", noi_ky: "", ky_tra: "ba_thang", thoi_han_thang: "14", gia_thue: "21.500.000", tang_gia: "thoa_thuan", tien_coc: "43.000.000", so_ngay_tra_coc: "", bao_truoc: "ngay_60", tra_nha_som: "bao_truoc" }],
    ],
    spy: { ...SPY("cho_thue", "thue"), ...CK_SPY, loai_nha: "phong", dia_chi_nha: "NHATHUEZQ", dac_diem: "DACDIEMZQ", thua_dat: "THUADATZQ", do_dac: "DODACZQ", so_nguoi_o: "37", ngay_giao: "27/08/2031", thoi_han_thang: "43", gia_thue: "73519264", ky_tra: "hang_thang", ngay_tra: "17",
      tang_gia: "giu_nguyen", co_coc: "co", tien_coc: "91735284", so_ngay_tra_coc: "19", dien_nuoc: "dong_ho", gia_dien: "8264", gia_nuoc: "61937", dich_vu_khac: "DICHVUZQ", bao_truoc: "ngay_30", tra_nha_som: "theo_luat", thoa_thuan_khac: "THOATHUANZQ" },
  },
  mua_ban: {
    mau: MUA_BAN as unknown as MauVanBan, vai: [["ben_ban", "ban"], ["ben_mua", "mua"]], so_to_hop: 2 * 4 * 2 * 2 * 2, day_du: MUA,
    word: [
      ["1. Don gian - mua ban may anh cu", "ben_mua", { ...NGUOI("ban", 1), ...NGUOI("mua", 2), ...KY, mo_ta_hang: "máy ảnh cũ, kèm một ống kính", so_luong: "1", tinh_trang: "da_dung", gia: "3.500.000", cach_tra: "khi_nhan", hinh_thuc_giao: "tien_mat", ngay_giao: "02/01/2027",
        noi_giao: "nhà bên bán", phi_giao: "ben_ban", bao_hanh: "khong" }],
      ["2. Day du - mua ban may tinh, tra truoc, co bao hanh", "ben_ban", MUA],
      ["3. Ca kho - ten dai, thieu giay to, nhan truoc tra sau", "ben_ban", { ...MUA, ...DAI("ban"), ...DAI("mua"), ban_can_cuoc: "", mua_can_cuoc: "", ban_dien_thoai: "", so_tai_khoan: "", ngan_hang: "", noi_ky: "", noi_giao: DAI("x").x_dia_chi, loi_da_biet: "", giay_to: "", thoa_thuan_khac: "",
        mo_ta_hang: "bộ bàn ghế ăn gỗ sồi gồm một bàn dài 1,8 m, tám ghế, một tủ bát đĩa cùng bộ, màu nâu sẫm, mặt bàn kính cường lực dày 10 mm", so_luong: "10", tinh_trang: "moi", gia: "24.691.355", cach_tra: "tra_sau", phi_giao: "ben_mua", thang_bao_hanh: "12" }],
    ],
    spy: { ...SPY("ban", "mua"), ...CK_SPY, mo_ta_hang: "MONDOZQ", so_luong: "37", tinh_trang: "da_dung", loi_da_biet: "LOIZQ", giay_to: "GIAYTOZQ", gia: "73519264", cach_tra: "tra_truoc", tien_tra_truoc: "9173528", ngay_giao: "27/08/2031", noi_giao: "NOIGIAOZQ", phi_giao: "ben_ban",
      bao_hanh: "co", thang_bao_hanh: "43", thoa_thuan_khac: "THOATHUANZQ" },
  },
  dich_vu: {
    mau: DICH_VU as unknown as MauVanBan, vai: [["ben_cung_ung_dich_vu", "cung_ung"], ["ben_su_dung_dich_vu", "su_dung"]], so_to_hop: 2 * 3 * 3 * 2 * 3, day_du: VIEC,
    word: [
      ["1. Don gian - don nha", "ben_su_dung_dich_vu", { ...NGUOI("cung_ung", 1), ...NGUOI("su_dung", 2), ...KY, cong_viec: "dọn nhà trước Tết", ket_qua: "ba phòng, bếp và cửa kính sạch bụi", cach_lam: "tu_chu", vat_tu: "ben_cung_ung", ngay_bat_dau: "20/01/2027", han_ban_giao: "21/01/2027", cach_tinh: "tron_goi",
        thu_lao: "1.200.000", hinh_thuc_giao: "tien_mat", ngay_xem: "1", san_pham: "khong_co" }],
      ["2. Day du - thiet ke logo, tam ung, ban quyen thuoc ben thue", "ben_cung_ung_dich_vu", VIEC],
      ["3. Ca kho - ten dai, thieu giay to, theo lich hen, tra theo thang", "ben_cung_ung_dich_vu", { ...VIEC, ...DAI("cung_ung"), ...DAI("su_dung"), cung_ung_can_cuoc: "", su_dung_can_cuoc: "", su_dung_dien_thoai: "", so_tai_khoan: "", ngan_hang: "", noi_ky: "", noi_lam: DAI("x").x_dia_chi,
        cong_viec: "viết bài và chụp ảnh sản phẩm cho cửa hàng, mỗi tuần ba bài", ket_qua: "bài viết đúng chính tả kèm hai ảnh rõ nét", cach_lam: "theo_lich", vat_tu: "ben_su_dung", cach_tinh: "theo_thang", thu_lao: "7.654.321", tam_ung: "", so_ngay_tra: "", so_lan_sua: "", bao_truoc: "", thoa_thuan_khac: "", san_pham: "chi_dung", han_ban_giao: "30/06/2027" }],
    ],
    spy: { ...SPY("cung_ung", "su_dung"), ...CK_SPY, cong_viec: "CONGVIECZQ", ket_qua: "KETQUAZQ", cach_lam: "tu_chu", noi_lam: "NOILAMZQ", vat_tu: "ben_cung_ung", ngay_bat_dau: "27/08/2031", han_ban_giao: "14/09/2031", cach_tinh: "tron_goi", thu_lao: "73519264", tam_ung: "9173528", so_ngay_tra: "37",
      ngay_xem: "43", so_lan_sua: "19", san_pham: "so_huu", bao_truoc: "61", thoa_thuan_khac: "THOATHUANZQ" },
  },
  ban_xe: {
    mau: BAN_XE as unknown as MauVanBan, vai: [["ben_ban", "ban"], ["ben_mua", "mua"]], so_to_hop: 2 * 2 * 3 * 3 * 2 * 2, khong_ra_soat: true, day_du: XE,
    word: [
      ["1. Don gian - ban xe may", "ben_ban", { ...NGUOI("ban", 1), ...NGUOI("mua", 2), chu_xe: "ben_ban", vuong_mac: "khong", so_huu: "rieng", loai_xe: "xe_may", mo_ta_xe: "nhãn hiệu Ví Dụ, số loại VD1, màu đỏ, sản xuất năm 2019", bien_so: "00-X1 000.11", so_khung: "VDKHUNG0000002", so_may: "VDMAY000002",
        bien_dau_gia: "khong", gia: "15.000.000", cach_tra: "khi_nhan", hinh_thuc_giao: "tien_mat", ngay_giao: "12/01/2027", noi_giao: "nhà bên bán", phi_sang_ten: "ben_mua" }],
      ["2. Day du - ban o to, bien trung dau gia ban kem, vo chong cung ky", "ben_mua", XE],
      ["3. Ca kho - ten dai, thieu giay to, giu lai so trung dau gia, chua co ngay ky", "ben_ban", { ...XE, ...DAI("ban"), ...DAI("mua"), ban_can_cuoc: "", mua_can_cuoc: "", ban_dien_thoai: "", so_tai_khoan: "", ngan_hang: "", ngay_ky: "", noi_ky: "", noi_giao: DAI("x").x_dia_chi, loi_da_biet: "", giay_to: "", thoa_thuan_khac: "",
        mo_ta_xe: "nhãn hiệu Ví Dụ Phiên Bản Đặc Biệt Kỷ Niệm, số loại VD-2000 GX bản đủ, màu xanh đen phối bạc, sản xuất năm 2018, đăng ký lần đầu năm 2019", bien_dau_gia: "giu_lai", gia: "324.691.355", cach_tra: "khi_ky", phi_sang_ten: "ben_ban" }],
    ],
    spy: { ...SPY("ban", "mua"), ...CK_SPY, chu_xe: "ben_ban", vuong_mac: "khong", so_huu: "chung", loai_xe: "xe_may", mo_ta_xe: "MOTAXEZQ", bien_so: "BIENSOZQ", so_khung: "SOKHUNGZQ", so_may: "SOMAYZQ", bien_dau_gia: "khong", loi_da_biet: "LOIZQ", giay_to: "GIAYTOZQ",
      gia: "73519264", cach_tra: "giu_lai", tien_giu_lai: "9173528", ngay_giao: "27/08/2031", noi_giao: "NOIGIAOZQ", phi_sang_ten: "ben_mua", thoa_thuan_khac: "THOATHUANZQ" },
  },
};
