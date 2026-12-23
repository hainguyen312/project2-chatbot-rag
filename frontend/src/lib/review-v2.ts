/**
 * Rà soát v2 (bước 4): kiểu dữ liệu của /review/prepare và thay nhãn che bằng giá trị thật ở trình duyệt.
 * Bảng ánh xạ chỉ sống trong bộ nhớ trang và sessionStorage của tab (mất khi đóng tab); backend không lưu.
 */
export type PrepareParty = {
  ma: string; ten: string; vai_tro_text: string; bi_danh: string | null; nhan: string;
  loai_chu_the: "ca_nhan" | "ho_kinh_doanh" | "doanh_nghiep" | "to_chuc" | "khong_ro"; trich_dan: string;
};
export type PrepareResult = {
  draft_id: string;
  het_han_sau_giay: number;
  loai_hop_dong: {
    ma: string; ten: string; phu: string[]; do_tin_cay: "cao" | "thap"; nguon: string;
    trich_dan: string | null; muc_ho_tro: "rieng" | "chung"; ten_goi_y: string | null;
    /** Cờ DOC_REVIEW_TYPE_GATE (bước 4e): loại này có được rà soát không */
    ho_tro?: boolean;
  };
  cac_loai: { ma: string; ten: string; ho_tro?: boolean }[];
  /** Cờ DOC_REVIEW_TYPE_GATE: hệ thống chưa chắc loại → người dùng phải xác nhận loại trước khi rà soát */
  xac_nhan_loai?: boolean;
  cac_ben: PrepareParty[];
  /** Cờ DOC_REVIEW_REMEDIES (bước 9): hỏi tình trạng hợp đồng cùng lúc chọn bên */
  hoi_tinh_trang?: boolean;
  cac_tinh_trang?: { ma: string; ten: string }[];
  vai_tro_chuan: { ma: string; ten: string }[];
  ben_goi_y: string | null;
  ngay_ky: { gia_tri: string; trich_dan: string; nguon: string } | null;
  anh_xa: Record<string, string>;
  so_nhan: Record<string, number>;
  warnings: string[];
};
export type V2Meta = {
  version?: number;
  ben_nguoi_dung?: string; ben_nguoi_dung_ten?: string;
  loai_hop_dong?: { ma: string; ten: string; phu: string[]; muc_ho_tro: "rieng" | "chung"; nguon: string; ho_tro?: boolean } | string;
  /** Bước 4e: loại chưa hỗ trợ → không có kết luận rà soát, chỉ `thong_bao` */
  trang_thai?: "chua_ho_tro";
  thong_bao?: string;
  ngay_ky?: string; ngay_ky_nguon?: "hop_dong" | "nguoi_dung" | "mac_dinh_hom_nay";
  /** Bước 9: tình trạng hợp đồng người dùng chọn (chỉ có khi bật hướng xử lý) */
  tinh_trang?: "chua_ky" | "da_ky" | "tranh_chap" | "khong_ro";
  pham_vi?: string[];
  che_du_lieu?: { so_nhan: Record<string, number>; thay_nhan?: string; vi_tri_tren?: string };
};

export const CHU_THE: Record<PrepareParty["loai_chu_the"], string> = {
  ca_nhan: "cá nhân", ho_kinh_doanh: "hộ kinh doanh", doanh_nghiep: "doanh nghiệp", to_chuc: "tổ chức", khong_ro: "",
};

const LABEL = /\[?\b(CA_NHAN|HO_KINH_DOANH|DOANH_NGHIEP|TO_CHUC|BEN|CCCD|CMND|HO_CHIEU|SDT|EMAIL|STK|MST|DKKD|BIEN_SO|DIA_CHI|NAM_SINH|NGAN_HANG|NOI_KY)_(\d{1,3})\b\]?/g;

/** Thay nhãn (kể cả khi mô hình bỏ ngoặc vuông) bằng giá trị thật; nhãn không có trong bảng thì giữ nguyên. */
export function unmaskText(s: string, map: Record<string, string>): string {
  return s.replace(LABEL, (m, kind: string, n: string) => map[`[${kind}_${n}]`] ?? m);
}

export function unmaskDeep<T>(v: T, map: Record<string, string>): T {
  if (typeof v === "string") return unmaskText(v, map) as T;
  if (Array.isArray(v)) return v.map((x) => unmaskDeep(x, map)) as T;
  if (v && typeof v === "object") {
    const out: Record<string, unknown> = {};
    for (const [k, x] of Object.entries(v as Record<string, unknown>)) out[k] = unmaskDeep(x, map);
    return out as T;
  }
  return v;
}

/** Văn bản vừa soạn: đã biết loại và người dùng là bên nào, nên chọn sẵn ở thẻ xác nhận. Người dùng vẫn sửa được. */
export function chonSan(p: PrepareResult, loai: string, vaiTro: string | null): PrepareResult {
  const t = p.cac_loai.find((x) => x.ma === loai);
  const ben = p.cac_ben.some((b) => b.ma === vaiTro) ? vaiTro : p.ben_goi_y;
  return { ...p, ben_goi_y: ben, ...(t ? { xac_nhan_loai: false, loai_hop_dong: { ...p.loai_hop_dong, ma: t.ma, ten: t.ten, do_tin_cay: "cao" as const } } : {}) };
}

const KEY = (id: string) => `review-map:${id}`;
export function rememberMap(historyId: string, map: Record<string, string>) {
  try { sessionStorage.setItem(KEY(historyId), JSON.stringify(map)); } catch { /* bộ nhớ tab đầy/tắt: bỏ qua */ }
}
export function recallMap(historyId: string): Record<string, string> | null {
  try {
    const s = sessionStorage.getItem(KEY(historyId));
    return s ? (JSON.parse(s) as Record<string, string>) : null;
  } catch {
    return null;
  }
}
