/** Kiểm tra chéo giá trị viết tay (lib/kiem-tra-cheo.ts): cảnh báo đúng chỗ đáng ngờ, im lặng với giá trị hợp lệ. */
import { describe, expect, it } from "vitest";
import { docTienChu, docTienSo, kiemTraCheo } from "@/lib/kiem-tra-cheo";

const mot = (nhan: string, chu: string) => kiemTraCheo([{ nhan, chu }])[0];

describe("từng ô", () => {
  it.each([
    ["Số CCCD", "001203004567"], ["Căn cước", "001 203 004 567"], ["Mã số thuế", "0100109106"], ["Mã số thuế", "0100109106-001"],
    ["Số điện thoại", "0912 345 678"], ["Điện thoại", "+84 912345678"], ["Điện thoại", "024 3825 1234"],
    ["Sinh ngày", "29/2/2024"], ["Hôm nay", "ngày 03 tháng 10 năm 2025"], ["Thời hạn hợp đồng đến", "21-8-26"], ["Trả lương vào ngày (hằng tháng)", "15"],
    ["Thuế GTGT", "10%"], ["Lãi chậm thanh toán mỗi ngày", "0,05%"], ["Lương thử việc bằng (% mức lương)", "100%"],
    ["Mức lương (bằng số)", "76.670.000 đồng/tháng"], ["Bằng chữ", "Sáu mươi bảy triệu bảy trăm nghìn đồng"],
    ["Địa chỉ", "Số 12, ngõ 3, Hà Nội"], ["Họ và tên", "Lê Văn Gạo"], ["", "0912345678"], ["", ""], ["Mã số thuế", "  "],
  ])("%s: %s không cảnh báo", (nhan, chu) => expect(mot(nhan, chu)).toBeNull());

  it.each([
    ["Số CCCD", "00120300456", "12 chữ số, ở đây có 11"], ["Số CCCD", "O01203004567", "chỉ có chữ số"], ["Mã số thuế", "415947105", "ở đây có 9"],
    ["Mã số thuế", "0100109107", "chữ số kiểm tra"], ["Số điện thoại", "912345678", "bắt đầu bằng 0"], ["Số điện thoại", "09123456789", "ở đây có 11"],
    ["Sinh ngày", "31/02/1990", "không phải một ngày có thật"], ["Sinh ngày", "29/2/2023", "không phải"], ["Sinh ngày", "1/1/2090", "tương lai"], ["Hôm nay", "ngày 3 tháng", "Chưa đủ"],
    ["Trả lương vào ngày (hằng tháng)", "45", "từ 1 đến 31"], ["Thuế GTGT", "10", "chưa có dấu %"], ["Thuế GTGT", "70%", "thường là"],
    ["Mức phạt vi phạm", "120%", "lớn hơn 100"], ["Lãi chậm thanh toán mỗi ngày", "5%", "rất cao"], ["Mức lương (bằng số)", "76.67.000 đồng", "Không đọc ra số tiền"],
    ["Bằng chữ", "Sáu mươi bảy triện đồng", "bằng chữ"], ["", "00120300456", "Có 11 chữ số"],
  ])("%s: %s cảnh báo “%s”", (nhan, chu, y) => expect(mot(nhan, chu)).toContain(y));
});

describe("số tiền với phần bằng chữ", () => {
  it("lệch thì báo ở cả hai ô, khớp thì thôi", () => {
    const cap = (so: string, chu: string) => kiemTraCheo([{ nhan: "Họ và tên", chu: "Lê Gạo" }, { nhan: "Giá trị trước thuế (bằng số)", chu: so }, { nhan: "Bằng chữ", chu }]);
    expect(cap("147.100.000 đồng", "Một trăm bốn mươi bảy triệu một trăm nghìn đồng")).toEqual([null, null, null]);
    const r = cap("147.000.000 đồng", "Một trăm bốn mươi bảy triệu một trăm nghìn đồng");
    expect(r[0]).toBeNull(); expect(r[1]).toBe("Số tiền bằng số (147.000.000) và bằng chữ (147.100.000) không khớp."); expect(r[2]).toBe(r[1]);
  });
  it("đọc số tiền bằng chữ", () => {
    for (const [s, n] of [["năm mươi triệu đồng chẵn", 50e6], ["Một tỷ hai trăm linh năm triệu đồng", 1205e6], ["mười lăm nghìn đồng", 15e3],
      ["hai mươi tư triệu", 24e6], ["ba nghìn hai triệu", null], ["linh tinh", null], ["", null]] as const) expect(docTienChu(s)).toBe(n);
  });
  it("đọc số tiền bằng số", () => {
    expect(docTienSo("67.700.000 đồng/tháng")).toBe(67.7e6); expect(docTienSo("67 700 000")).toBe(67.7e6); expect(docTienSo("5.00.000")).toBeNull(); expect(docTienSo("7O.000")).toBeNull();
  });
});
