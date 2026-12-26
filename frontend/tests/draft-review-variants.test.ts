/** Biến thể của mẫu vay cho vòng khép kín soạn → rà soát (evaluation/eval_drafting_review.py). Dựng bằng đúng bộ dựng của trình duyệt, dữ liệu giả. */
import { expect, it } from "vitest";
import { banGui, chuThuan, dungVanBan } from "@/lib/draft-build";
import type { GiaTri, MauVanBan } from "@/lib/draft-form";
import DAT_COC_TAY from "../../evaluation/drafting_review/dat_coc.json";
import { MAU_MOI, PII as PII_MOI } from "./mau-moi";
import KHAI_BAO from "./fixtures/draft-vay.json";
import KHAI_BAO_NO from "./fixtures/draft-xac-nhan-no.json";

const VAY = KHAI_BAO as unknown as MauVanBan;
const CHUNG: GiaTri = {
  so_tien: "60.000.000", ngay_giao: "04/01/2027", cho_vay_ho_ten: "Trần Thị Bưởi", cho_vay_nam_sinh: "1980", cho_vay_can_cuoc: "001180000001", cho_vay_dia_chi: "thôn Đoài, xã Yên Bình, thành phố Hà Nội",
  cho_vay_dien_thoai: "0900000001", vay_ho_ten: "Lê Văn Cam", vay_nam_sinh: "1990", vay_can_cuoc: "001090000002", vay_dia_chi: "số 12 đường Hoa Mai, phường Yên Hoà, thành phố Hà Nội",
  vay_dien_thoai: "0900000002", ngay_ky: "02/01/2027", noi_ky: "phường Yên Hoà, thành phố Hà Nội",
};
const PII = ["Trần Thị Bưởi", "Lê Văn Cam", "001180000001", "001090000002", "0900000001", "0900000002", "thôn Đoài", "số 12 đường Hoa Mai", "19031234567018"];
const CK = { hinh_thuc_giao: "chuyen_khoan", so_tai_khoan: "19031234567018", ngan_hang: "Ngân hàng Ví Dụ" }, TM = { hinh_thuc_giao: "tien_mat" };
const BIEN_THE: [string, string, string, GiaTri][] = [
  ["bt1", "ben_cho_vay", "6 tháng, trả một lần, không lãi, chậm trả tính lãi theo luật", { ...TM, thoi_han_kieu: "theo_thang", thoi_han_thang: "6", cach_tra: "mot_lan", co_lai: "khong", lai_cham_tra: "theo_luat", bao_truoc_ngay: "15" }],
  ["bt2", "ben_vay", "6 tháng, trả góp, lãi 12%/năm, trả sớm vẫn đủ lãi, có mục đích vay", { ...CK, thoi_han_kieu: "theo_thang", thoi_han_thang: "6", cach_tra: "hang_thang", co_lai: "co", lai_suat: "12", tra_truoc_han: "theo_luat", muc_dich: "sửa nhà" }],
  ["bt3", "ben_cho_vay", "không kỳ hạn, lãi 9,5%/năm trả hằng tháng, để trống giấy tờ bên vay", { ...CK, so_tai_khoan: "", ngan_hang: "", vay_can_cuoc: "", vay_dien_thoai: "", vay_dia_chi: "", thoi_han_kieu: "khong_ky_han", co_lai: "co", lai_suat: "9,5", tra_lai: "hang_thang", bao_truoc_ngay: "30" }],
  ["bt4", "ben_vay", "đến một ngày, lãi đúng trần 20%/năm trả cùng gốc, trả sớm tính lãi đến ngày trả", { ...CK, thoi_han_kieu: "den_ngay", ngay_tra: "04/07/2028", co_lai: "co", lai_suat: "20", tra_lai: "cung_goc", tra_truoc_han: "den_ngay_tra", muc_dich: "mua xe máy" }],
  ["bt5", "ben_cho_vay", "12 tháng, trả góp, không lãi, chậm trả cũng không lãi", { ...TM, thoi_han_kieu: "theo_thang", thoi_han_thang: "12", cach_tra: "hang_thang", co_lai: "khong", lai_cham_tra: "khong_tinh" }],
  ["bt6", "ben_vay", "không kỳ hạn, không lãi, báo trước một thời gian hợp lý", { ...TM, thoi_han_kieu: "khong_ky_han", co_lai: "khong", lai_cham_tra: "theo_luat", muc_dich: "đóng học phí" }],
  ["bt7", "ben_vay", "24 tháng, trả gốc một lần, lãi 18%/năm trả hằng tháng, trả sớm vẫn đủ lãi", { ...CK, thoi_han_kieu: "theo_thang", thoi_han_thang: "24", cach_tra: "mot_lan", co_lai: "co", lai_suat: "18", tra_lai: "hang_thang", tra_truoc_han: "theo_luat" }],
  ["bt8", "ben_cho_vay", "6 tháng, trả góp, không lãi, chậm trả tính lãi theo luật", { ...CK, thoi_han_kieu: "theo_thang", thoi_han_thang: "6", cach_tra: "hang_thang", co_lai: "khong", lai_cham_tra: "theo_luat" }],
];

const NO = KHAI_BAO_NO as unknown as MauVanBan;
const NO_CHUNG: GiaTri = { ...CHUNG, ngay_nhan_tien: "15/03/2025", goc_ban_dau: "60.000.000", ngay_giay_cu: "15/03/2025", so_tien: "40.000.000", han_tra: "02/07/2027", ngay_ky_dau: "05/02/2027" };
const HD = { giay_cu: "hop_dong" }, GV = { giay_cu: "giay_vay" }, KG = { giay_cu: "khong" };
const QUA = { tinh_trang: "qua_han", ngay_den_han_cu: "15/09/2025" }, CHUA = { tinh_trang: "chua_den" }, KHONG_HEN = { tinh_trang: "khong_hen" };
const LAI_CU = { lai_cu: "co", lai_con_no: "3.500.000" }, HET_LAI = { lai_cu: "khong" };
const BIEN_THE_NO: typeof BIEN_THE = [
  ["no1", "ben_cho_vay", "trả một lần, không lãi, chậm trả tính lãi theo luật, không có giấy cũ", { ...KG, ...KHONG_HEN, ...HET_LAI, cach_tra: "mot_lan", co_lai: "khong", lai_cham_tra: "theo_luat", bao_truoc_ngay: "15" }],
  ["no2", "ben_vay", "chia đều 6 kỳ, lãi 12%/năm, có lãi cũ, trả sớm vẫn đủ lãi", { ...HD, ...CHUA, ...LAI_CU, cach_tra: "hang_thang", so_ky: "6", co_lai: "co", lai_suat: "12", tra_truoc_han: "theo_luat" }],
  ["no3", "ben_cho_vay", "khi bên cho vay yêu cầu, đã quá hạn, có lãi cũ, từ nay không lãi", { ...GV, ...QUA, ...LAI_CU, cach_tra: "khi_yeu_cau", co_lai: "khong", lai_cham_tra: "theo_luat", bao_truoc_ngay: "30" }],
  ["no4", "ben_vay", "trả một lần, lãi đúng trần 20%/năm trả cùng gốc, đã quá hạn, trả sớm tính lãi đến ngày trả", { ...HD, ...QUA, ...HET_LAI, cach_tra: "mot_lan", co_lai: "co", lai_suat: "20", tra_lai: "cung_goc", tra_truoc_han: "den_ngay_tra" }],
  ["no5", "ben_cho_vay", "chia đều 12 kỳ, không lãi, chậm trả cũng không lãi, chưa trả đồng gốc nào", { ...GV, ...CHUA, ...HET_LAI, so_tien: "60.000.000", cach_tra: "hang_thang", so_ky: "12", co_lai: "khong", lai_cham_tra: "khong_tinh" }],
  ["no6", "ben_vay", "khi bên cho vay yêu cầu, lãi 9,5%/năm trả hằng tháng, báo trước một thời gian hợp lý", { ...KG, ...KHONG_HEN, ...LAI_CU, cach_tra: "khi_yeu_cau", co_lai: "co", lai_suat: "9,5", tra_lai: "hang_thang" }],
  ["no7", "ben_vay", "trả một lần, lãi 18%/năm trả hằng tháng, có lãi cũ, trả sớm vẫn đủ lãi", { ...HD, ...QUA, ...LAI_CU, cach_tra: "mot_lan", co_lai: "co", lai_suat: "18", tra_lai: "hang_thang", tra_truoc_han: "theo_luat" }],
  ["no8", "ben_cho_vay", "chia đều 6 kỳ, không lãi, chậm trả tính lãi theo luật, có lãi cũ, quá hạn", { ...HD, ...QUA, ...LAI_CU, cach_tra: "hang_thang", so_ky: "6", co_lai: "khong", lai_cham_tra: "theo_luat" }],
];

it.each([["vay", VAY, CHUNG, BIEN_THE], ["xac_nhan_no", NO, NO_CHUNG, BIEN_THE_NO]] as const)("file biến thể khớp mẫu hiện tại: %s", async (ma, mau, chung, ds) => {
  const ra = ds.map(([id, ben, mo_ta, v]) => {
    const that = chuThuan(dungVanBan(mau, { ...chung, ...v })), text = banGui(mau, { ...chung, ...v })!.chu;      // `text` là đúng bản trình duyệt gửi
    return { id, ben_nguoi_dung: ben, mo_ta, pii_gia: PII.filter((p) => that.includes(p)), text };
  });
  await expect(`${JSON.stringify(ra, null, 1)}\n`).toMatchFileSnapshot(`../../evaluation/drafting_review/${ma}.json`);
});

/** Mẫu mới: ba bản Word và vài cách chọn dễ lệch luật. `coc1` của đặt cọc viết tay từ trước, giữ nguyên. */
const THEM: Record<string, [string, string, string, GiaTri][]> = {
  dat_coc: [["dc4", "ben_dat_coc", "đặt cọc dịch vụ, chỉ trả lại cọc", { loai_viec: "dich_vu", khi_tu_choi: "chi_tra_coc" }]],
  thue_nha: [["tn4", "ben_thue", "báo trước 15 ngày, trả một lần, không cọc", { bao_truoc: "ngay_15", ky_tra: "mot_lan", co_coc: "khong" }]],
  mua_ban: [["mb4", "ben_mua", "nhận trước trả sau, bên mua chịu vận chuyển, không bảo hành", { cach_tra: "tra_sau", phi_giao: "ben_mua", bao_hanh: "khong" }]],
  dich_vu: [["dv4", "ben_su_dung_dich_vu", "trả theo buổi, không tạo ra sản phẩm", { cach_lam: "theo_lich", cach_tinh: "theo_buoi", san_pham: "khong_co" }]],
};
const DAU_MA: Record<string, string> = { dat_coc: "dc", thue_nha: "tn", mua_ban: "mb", dich_vu: "dv" };
it.each(Object.keys(MAU_MOI).filter((ma) => !MAU_MOI[ma].khong_ra_soat))("file biến thể khớp mẫu mới: %s", async (ma) => {
  const m = MAU_MOI[ma], ds = [...m.word.map(([ten, ben, v], i) => [`${DAU_MA[ma]}${i + 1}`, ben, ten.replace(/^\d\. /, ""), v] as const), ...THEM[ma].map(([id, ben, mo_ta, v]) => [id, ben, mo_ta, { ...m.day_du, ...v }] as const)];
  const ra = ds.map(([id, ben, mo_ta, v]) => {
    const that = chuThuan(dungVanBan(m.mau, v));
    return { id, ben_nguoi_dung: ben, mo_ta, pii_gia: PII_MOI.filter((p) => that.includes(p)), text: banGui(m.mau, v)!.chu };
  });
  const tay = ma === "dat_coc" ? DAT_COC_TAY.filter((c) => c.id === "coc1") : [];
  await expect(`${JSON.stringify([...tay, ...ra], null, 1)}\n`).toMatchFileSnapshot(`../../evaluation/drafting_review/${ma}.json`);
});
