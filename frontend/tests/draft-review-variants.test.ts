/** Biến thể của mẫu vay cho vòng khép kín soạn → rà soát (evaluation/eval_drafting_review.py). Dựng bằng đúng bộ dựng của trình duyệt, dữ liệu giả. */
import { expect, it } from "vitest";
import { banGui, chuThuan, dungVanBan } from "@/lib/draft-build";
import type { GiaTri, MauVanBan } from "@/lib/draft-form";
import KHAI_BAO from "./fixtures/draft-vay.json";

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

it("file biến thể khớp mẫu hiện tại", async () => {
  const ra = BIEN_THE.map(([id, ben, mo_ta, v]) => {
    const that = chuThuan(dungVanBan(VAY, { ...CHUNG, ...v })), text = banGui(VAY, { ...CHUNG, ...v })!.chu;      // `text` là đúng bản trình duyệt gửi
    return { id, ben_nguoi_dung: ben, mo_ta, pii_gia: PII.filter((p) => that.includes(p)), text };
  });
  await expect(`${JSON.stringify(ra, null, 1)}\n`).toMatchFileSnapshot("../../evaluation/drafting_review/vay.json");
});
