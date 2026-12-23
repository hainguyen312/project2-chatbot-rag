/**
 * Giao diện kết quả rà soát v2 (bước 10, 03-thiet-ke.md mục 3): nhóm phát hiện theo tầng, chia văn bản thành đoạn để tô
 * sáng câu trích, và "đã kiểm tra những gì". Hàm thuần, không đụng DOM; nội dung luôn hiển thị dạng chữ (không HTML).
 *
 * Offset của phát hiện nằm trên văn bản rà soát (v2: bản đã che, `che_du_lieu.vi_tri_tren = "ban_da_che"`; v1: bản gốc).
 * Trình duyệt thay nhãn che bằng giá trị thật SAU khi chia đoạn, nên ranh giới đoạn không được cắt ngang một nhãn.
 */

export type LoaiNhom = "trai_luat" | "bat_loi" | "thieu" | "xem_lai";

export const TEN_NHOM: Record<LoaiNhom, string> = {
  trai_luat: "Có dấu hiệu trái luật",
  bat_loi: "Rủi ro, bất lợi cho bạn",
  thieu: "Thiếu hoặc chưa đủ",
  xem_lai: "Cần xem lại",
};

/** Mức nghiêm trọng để chọn màu khi nhiều phát hiện chồng lên cùng một đoạn: số nhỏ hơn thắng. */
const HANG: Record<LoaiNhom, number> = { trai_luat: 0, bat_loi: 1, thieu: 2, xem_lai: 3 };

type ViTri = { start?: number | null; end?: number | null } | null | undefined;
type CanhBao = { danh_gia: string; vi_tri?: ViTri };
type XemLai = { vi_tri?: ViTri };
export type MucDanhMuc = {
  danh_gia: "thieu" | "yeu"; ten_muc: string; ly_do_muc?: string; muc_do?: string; dieu_khoan?: string | null;
  trich_dan?: string | null; start?: number | null; end?: number | null; yeu_to_thieu?: string[]; xem_lai?: string | null;
  checklist_item_id?: string;
};
export type DanhMuc = {
  trang_thai: "ok" | "loi" | "khong_ap_dung"; phat_hien: MucDanhMuc[];
  da_kiem_tra: { id: string; ten: string; ket_qua: "dat" | "thieu" | "yeu" }[];
};
export type TangLuat = {
  da_kiem_tra?: { rule_id: string; ten?: string; ket_qua: "dat" | "khong_ap_dung"; gia_tri?: number | null;
    nguong?: number | null; ly_do?: string | null }[];
};
export type TraCuuPhamVi = { van_ban?: string[]; thieu_trong_kho?: ({ ten: string; ly_do?: string } | string)[] };
export type KetQuaUi = {
  canh_bao: CanhBao[]; can_xem_lai: XemLai[]; thieu_sot: string[];
  danh_muc?: DanhMuc; tang_luat?: TangLuat; tra_cuu_pham_vi?: TraCuuPhamVi;
};

/** Mã phát hiện ổn định trong một kết quả, dùng làm id phần tử và nối thẻ ↔ chỗ tô sáng. */
export const maCanhBao = (i: number) => `cb-${i}`;
export const maXemLai = (i: number) => `xl-${i}`;
export const maDanhMuc = (i: number) => `dm-${i}`;

export type Nhom = {
  trai_luat: number[]; bat_loi: number[];   // chỉ số trong canh_bao
  xem_lai: number[];                         // chỉ số trong can_xem_lai
  danh_muc: number[];                        // chỉ số trong danh_muc.phat_hien (khi tầng danh mục chạy được)
  thieu_sot: string[];                       // chuỗi "thiếu sót" tự do (v1, lịch sử cũ, hoặc tầng danh mục lỗi)
};

/** Chia phát hiện theo tầng. Lịch sử cũ không có `danh_muc` → dùng `thieu_sot` như trước. */
export function nhomPhatHien(r: KetQuaUi): Nhom {
  const dm = r.danh_muc?.trang_thai === "ok" ? r.danh_muc.phat_hien : null;
  return {
    trai_luat: r.canh_bao.flatMap((f, i) => (f.danh_gia === "vi_pham" ? [i] : [])),
    bat_loi: r.canh_bao.flatMap((f, i) => (f.danh_gia === "vi_pham" ? [] : [i])),
    xem_lai: r.can_xem_lai.map((_, i) => i),
    danh_muc: dm ? dm.map((_, i) => i) : [],
    thieu_sot: dm ? [] : r.thieu_sot,
  };
}

export type VungTo = { id: string; loai: LoaiNhom; start: number; end: number };

function hopLe(start: unknown, end: unknown, n: number): [number, number] | null {
  if (typeof start !== "number" || typeof end !== "number" || !Number.isInteger(start) || !Number.isInteger(end)) return null;
  const s = Math.max(0, start), e = Math.min(n, end);
  return e > s ? [s, e] : null;
}

/** Chỗ cần tô sáng trên văn bản dài `n`: mọi phát hiện có vị trí hợp lệ. */
export function vungTo(r: KetQuaUi, n: number): VungTo[] {
  const out: VungTo[] = [];
  r.canh_bao.forEach((f, i) => {
    const se = hopLe(f.vi_tri?.start, f.vi_tri?.end, n);
    if (se) out.push({ id: maCanhBao(i), loai: f.danh_gia === "vi_pham" ? "trai_luat" : "bat_loi", start: se[0], end: se[1] });
  });
  if (r.danh_muc?.trang_thai === "ok") {
    r.danh_muc.phat_hien.forEach((f, i) => {
      const se = hopLe(f.start, f.end, n);
      if (se) out.push({ id: maDanhMuc(i), loai: "thieu", start: se[0], end: se[1] });
    });
  }
  r.can_xem_lai.forEach((f, i) => {
    const se = hopLe(f.vi_tri?.start, f.vi_tri?.end, n);
    if (se) out.push({ id: maXemLai(i), loai: "xem_lai", start: se[0], end: se[1] });
  });
  return out;
}

/** Nhãn che trong văn bản (khớp `LABEL` của review-v2.ts, chỉ dạng có ngoặc vì văn bản đã che luôn có ngoặc). */
const NHAN = /\[(?:CA_NHAN|HO_KINH_DOANH|DOANH_NGHIEP|TO_CHUC|BEN|CCCD|CMND|HO_CHIEU|SDT|EMAIL|STK|MST|DKKD|BIEN_SO|DIA_CHI|NAM_SINH|NGAN_HANG|NOI_KY)_\d{1,3}\]/g;

export type Doan = { text: string; ids: string[]; loai: LoaiNhom | null };

/**
 * Văn bản → các đoạn liền nhau; mỗi đoạn ghi những phát hiện phủ nó. Ranh giới rơi giữa một nhãn che được nới ra mép
 * nhãn (đầu vùng lùi về đầu nhãn, cuối vùng tiến tới cuối nhãn), để thay nhãn theo từng đoạn vẫn đúng.
 */
export function chiaDoan(text: string, vung: VungTo[]): Doan[] {
  if (!text) return [];
  const nhan: [number, number][] = [];
  for (const m of text.matchAll(NHAN)) nhan.push([m.index!, m.index! + m[0].length]);
  const noi = (x: number, dau: boolean) => {
    const k = nhan.find(([s, e]) => s < x && x < e);
    return k ? (dau ? k[0] : k[1]) : x;
  };
  const vs = vung.map((v) => ({ ...v, start: noi(v.start, true), end: noi(v.end, false) }));
  const moc = [...new Set([0, text.length, ...vs.flatMap((v) => [v.start, v.end])])].sort((a, b) => a - b);
  const out: Doan[] = [];
  for (let k = 0; k + 1 < moc.length; k++) {
    const [s, e] = [moc[k], moc[k + 1]];
    const phu = vs.filter((v) => v.start <= s && e <= v.end);
    const loai = phu.length ? phu.reduce((a, b) => (HANG[b.loai] < HANG[a.loai] ? b : a)).loai : null;
    const ids = phu.map((v) => v.id);
    const prev = out[out.length - 1];
    if (prev && prev.loai === loai && prev.ids.join() === ids.join()) prev.text += text.slice(s, e);
    else out.push({ text: text.slice(s, e), ids, loai });
  }
  return out;
}

export type MucKiem = { ten: string; ket_qua: string; chi_tiet?: string };
export type DaKiemTra = { luat: MucKiem[]; danh_muc: MucKiem[]; van_ban: string[]; thieu_trong_kho: MucKiem[] };

const KQ_LUAT = { dat: "Đạt mức luật định", khong_ap_dung: "Không áp dụng cho hợp đồng này" } as const;
const KQ_DM = { dat: "Có", thieu: "Thiếu", yeu: "Chưa đủ" } as const;

/** "Đã kiểm tra những gì" (03-thiet-ke.md mục 3, `da_kiem_tra`); null khi kết quả không có thông tin này (v1, lịch sử cũ). */
export function daKiemTra(r: KetQuaUi): DaKiemTra | null {
  const luat = (r.tang_luat?.da_kiem_tra ?? []).map((d) => ({
    ten: d.ten || d.rule_id,
    ket_qua: KQ_LUAT[d.ket_qua] ?? d.ket_qua,
    chi_tiet: d.ket_qua === "khong_ap_dung" ? (d.ly_do || undefined) : undefined,
  }));
  const danh_muc = r.danh_muc?.trang_thai === "ok"
    ? r.danh_muc.da_kiem_tra.map((d) => ({ ten: d.ten, ket_qua: KQ_DM[d.ket_qua] ?? d.ket_qua })) : [];
  const van_ban = r.tra_cuu_pham_vi?.van_ban ?? [];
  const thieu_trong_kho = (r.tra_cuu_pham_vi?.thieu_trong_kho ?? []).map((t) =>
    typeof t === "string" ? { ten: t, ket_qua: "Chưa có trong kho" }
      : { ten: t.ten, ket_qua: "Chưa có trong kho", chi_tiet: t.ly_do || undefined });
  return luat.length || danh_muc.length || van_ban.length || thieu_trong_kho.length
    ? { luat, danh_muc, van_ban, thieu_trong_kho } : null;
}
