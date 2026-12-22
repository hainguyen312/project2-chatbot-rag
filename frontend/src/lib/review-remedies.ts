/**
 * Hướng xử lý theo pháp luật (bước 9, 03-thiet-ke.md mục 15; cờ backend DOC_REVIEW_REMEDIES).
 * Biện pháp và căn cứ do code backend chọn từ danh mục; câu sửa do AI viết trên bản đã che, backend đã kiểm.
 * Trình duyệt chỉ hiển thị chữ (không render HTML) và thay nhãn che bằng bảng ánh xạ như phần còn lại của kết quả.
 */
export type TinhTrang = "chua_ky" | "da_ky" | "tranh_chap" | "khong_ro";

export type CanCuBienPhap = {
  so_hieu: string; ten_van_ban: string; dieu: number | string; khoan?: number | string | null;
  mapc: string; ten: string; trich: string;
};
export type HuongXuLy = {
  bien_phap: string;
  ap_dung: Exclude<TinhTrang, "khong_ro">;
  noi_dung: string;
  can_cu: CanCuBienPhap[];
};
export type DeXuatSua = { truoc: string; sau: string };

export const AP_DUNG_TEN: Record<HuongXuLy["ap_dung"], string> = {
  chua_ky: "Nếu chưa ký", da_ky: "Nếu đã ký", tranh_chap: "Khi đã có vi phạm hoặc tranh chấp",
};

/** Nhóm theo tình trạng theo thứ tự backend gửi; chỉ có tiêu đề nhóm khi có từ hai nhóm (tình trạng "không rõ"). */
export function nhomHuongXuLy(hx: HuongXuLy[] | undefined): { tieu_de: string | null; items: HuongXuLy[] }[] {
  const groups: { key: HuongXuLy["ap_dung"]; items: HuongXuLy[] }[] = [];
  for (const b of hx ?? []) {
    if (!b || typeof b.noi_dung !== "string" || !b.noi_dung) continue;
    const g = groups.find((x) => x.key === b.ap_dung);
    if (g) g.items.push(b);
    else groups.push({ key: b.ap_dung, items: [b] });
  }
  const many = groups.length > 1;
  return groups.map((g) => ({ tieu_de: many ? AP_DUNG_TEN[g.key] ?? null : null, items: g.items }));
}

/** "Bộ luật Dân sự 2015, Điều 468 khoản 1" */
export function canCuNhan(c: CanCuBienPhap): string {
  const k = c.khoan !== undefined && c.khoan !== null && String(c.khoan).trim() ? ` khoản ${c.khoan}` : "";
  return `${c.ten_van_ban}, Điều ${c.dieu}${k}`;
}

/** Một dòng cho thẻ kết quả trong chat và lịch sử gửi kèm câu hỏi (không có căn cứ dài). */
export function huongXuLyText(hx: HuongXuLy[] | undefined): string {
  return nhomHuongXuLy(hx)
    .map((g) => (g.tieu_de ? `${g.tieu_de}: ` : "") + g.items.map((b) => b.noi_dung).join(" "))
    .join(" · ");
}
