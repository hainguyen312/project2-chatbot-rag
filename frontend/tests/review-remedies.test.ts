import { describe, expect, it } from "vitest";
import { canCuNhan, huongXuLyText, nhomHuongXuLy, type HuongXuLy } from "@/lib/review-remedies";
import { summarizeResult } from "@/lib/review-in-chat";
import { unmaskDeep } from "@/lib/review-v2";

const CC = { so_hieu: "91/2015/QH13", ten_van_ban: "Bộ luật Dân sự 2015", dieu: 468, khoan: 1, mapc: "m", ten: "Điều 9.1.LQ.468. Lãi suất", trich: "t" };
const hx: HuongXuLy[] = [
  { bien_phap: "SUA_TRUOC_KHI_KY", ap_dung: "chua_ky", noi_dung: "Sửa trước khi ký.", can_cu: [] },
  { bien_phap: "LAI_VUOT_KHONG_HIEU_LUC", ap_dung: "da_ky", noi_dung: "Phần vượt không có hiệu lực.", can_cu: [CC] },
  { bien_phap: "PHU_LUC_SUA_DOI", ap_dung: "da_ky", noi_dung: "Lập phụ lục.", can_cu: [] },
];

describe("hướng xử lý (bước 9)", () => {
  it("nhóm theo tình trạng, chỉ có tiêu đề khi có từ hai nhóm", () => {
    const g = nhomHuongXuLy(hx);
    expect(g.map((x) => x.tieu_de)).toEqual(["Nếu chưa ký", "Nếu đã ký"]);
    expect(g[1].items.map((b) => b.bien_phap)).toEqual(["LAI_VUOT_KHONG_HIEU_LUC", "PHU_LUC_SUA_DOI"]);
    expect(nhomHuongXuLy(hx.slice(1)).map((x) => x.tieu_de)).toEqual([null]);
    expect(nhomHuongXuLy(undefined)).toEqual([]);
  });

  it("tên căn cứ có khoản khi có", () => {
    expect(canCuNhan(CC)).toBe("Bộ luật Dân sự 2015, Điều 468 khoản 1");
    expect(canCuNhan({ ...CC, khoan: null })).toBe("Bộ luật Dân sự 2015, Điều 468");
  });

  it("thẻ chat dùng biện pháp của code khi khuyen_nghi rỗng", () => {
    const s = summarizeResult({ canh_bao: [{ dieu_khoan: "Điều 3", van_de: "v", danh_gia: "vi_pham", muc_do: "cao", khuyen_nghi: "", huong_xu_ly: hx }] });
    expect(s.findings[0].khuyen_nghi).toBe(huongXuLyText(hx));
    expect(s.findings[0].khuyen_nghi).toContain("Nếu đã ký: Phần vượt không có hiệu lực.");
  });

  it("câu sửa được thay nhãn che như phần còn lại của kết quả", () => {
    const r = unmaskDeep({ de_xuat_sua: { truoc: "[CA_NHAN_1] trả 3%/tháng", sau: "[CA_NHAN_1] trả 1%/tháng" } }, { "[CA_NHAN_1]": "Nguyễn Văn A" });
    expect(r.de_xuat_sua.sau).toBe("Nguyễn Văn A trả 1%/tháng");
  });
});
