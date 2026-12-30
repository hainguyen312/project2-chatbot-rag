/** Trả lời giả của /api/review/intake và /api/review/prepare cho một hợp đồng dịch vụ. */
export const NHAN_DIEN = {
  intake_id: "e".repeat(32), hanh_dong: "de_nghi", ket_qua: "hop_dong", loai_hop_dong: { ma: "dich_vu", ten: "Hợp đồng dịch vụ", do_tin_cay: "cao", nguon: "tieu_de", ten_goi_y: null, ho_tro: true },
  muon_ra_soat: false, cac_loai: [{ ma: "dich_vu", ten: "Hợp đồng dịch vụ", ho_tro: true }, { ma: "khac", ten: "Loại khác", ho_tro: false }], anh_xa: {}, het_han_sau_giay: 1800, warnings: [],
};
export const CHUAN_BI = {
  draft_id: "f".repeat(32), het_han_sau_giay: 1800, loai_hop_dong: { ma: "dich_vu", ten: "Hợp đồng dịch vụ", phu: [], do_tin_cay: "cao", nguon: "tieu_de", trich_dan: null, muc_ho_tro: "rieng", ten_goi_y: null, ho_tro: true },
  cac_loai: NHAN_DIEN.cac_loai, vai_tro_chuan: [], ben_goi_y: null, ngay_ky: null, warnings: [], so_nhan: {},
  cac_ben: [["ben_su_dung", "Bên sử dụng dịch vụ"], ["ben_cung_ung", "Bên cung ứng dịch vụ"]].map(([ma, ten], i) => ({ ma, ten, vai_tro_text: ten, bi_danh: null, nhan: `[CA_NHAN_${i + 1}]`, loai_chu_the: "ca_nhan", trich_dan: "" })),
};
/** Bản scan còn một chỗ viết tay. */
export const CHUAN_BI_SCAN = { ...CHUAN_BI, anh_xa: { "[CA_NHAN_1]": "Lê Văn Gạo" }, goi_y_chu: false, vung_can_xac_nhan: [{ id: 1, trang: 0, loai: "viet_tay", trang_thai: "chua_xac_nhan", chu_ocr: "Lê Vun Gao", start: 0, end: 1 }] };
