import { describe, expect, it } from "vitest";
import { coYSoan, nhanDoc, thayNhan, timRieng } from "@/lib/rieng-tu";

const thay = (c: string) => timRieng(c).map((r) => `${r.loai}:${r.chu}${r.cua ? `:${r.cua}` : ""}`);

describe("nhận ra thông tin nhận dạng", () => {
  it.each([
    ["số cmnd là 0 3 6 1 8 5 0 0 1 2 3 4", ["CCCD:0 3 6 1 8 5 0 0 1 2 3 4"]],
    ["căn cước ０３６１８５００１２３４", ["CCCD:036185001234"]],
    ["gọi +84 912 345 678", ["SDT:+84 912 345 678"]],
    ["gọi (028) 3822 1234", ["SDT:(028) 3822 1234"]],
    ["tk ngân hàng: 1234 5678 9012 3", ["STK:1234 5678 9012 3"]],
    ["tên tôi là hoa", ["CA_NHAN:hoa:toi"]],
    ["mình là nguyen thi hoa", ["CA_NHAN:nguyen thi hoa:toi"]],
    ["em là Hoa ạ", ["CA_NHAN:Hoa:toi"]],
    ["bên vay là lê văn thành", ["CA_NHAN:lê văn thành:ben_vay"]],
    ["địa chỉ nhà anh ấy ở 45 lê duẩn", ["DIA_CHI:45 lê duẩn"]],
    ["ở 12/4B Lý Thường Kiệt, P.7", ["DIA_CHI:12/4B Lý Thường Kiệt"]],
    ["sinh ngày 05/09/1987", ["NAM_SINH:05/09/1987"]],
  ])("%s", (c, r) => expect(thay(c)).toEqual(r));

  it.each(["số tiền 1.234.567 đồng", "vay 150000000 trong 24 tháng", "nợ 12 345 678 đồng", "từ 01/01/2025 đến 31/12/2026", "Bộ luật Dân sự 91/2015/QH13 điều 463 đến 471", "Luật Nhà ở 2023 có hiệu lực khi nào",
    "mua nhà ở xã hội cần gì", "Hồ Chí Minh có toà án không", "Hồ sơ gồm những gì", "Mai tôi ký được không", "gọi 1900 6192", "bên vay là người nước ngoài thì sao", "địa chỉ ghi sai thì sao", "tên hợp đồng là gì",
    "tôi là Luật sư", "tu van giup toi", "người sinh năm 2010 có được vay không?", "biển số xe 43A-123.45"])("không chặn: %s", (c) => expect(thay(c)).toEqual([]));

  it("không đoán bên: vay \"của tôi\", người thân, phủ định", () => {
    expect(thay("Nguyễn Văn A vay của tôi")).toEqual(["CA_NHAN:Nguyễn Văn A"]);
    expect(thay("vợ bên vay tên Hoa, số điện thoại 0912345678")).toEqual(["CA_NHAN:Hoa", "SDT:0912345678"]);
    expect(thay("bên vay không phải là Trần An mà là Lê Bình")).toEqual(["CA_NHAN:Trần An", "CA_NHAN:Lê Bình"]);
  });

  it("nhãn chạy tiếp số đã có, một người một nhãn", () => {
    const c = "ông Trần An và ông Lê Bình, ông Trần An đứng tên";
    const r = thayNhan(c, timRieng(c), {}, "bản rà soát có [CA_NHAN_3]");
    expect(r.chu).toBe("ông [CA_NHAN_4] và ông [CA_NHAN_5], ông [CA_NHAN_4] đứng tên");
    expect(nhanDoc(r.chu)).toBe("ông [họ tên 4] và ông [họ tên 5], ông [họ tên 4] đứng tên");
    expect(timRieng(r.chu)).toEqual([]);
  });

  it("ý soạn", () => {
    for (const c of ["soạn hợp đồng vay tiền", "cần tờ giấy để chị Yến ký", "lam giup giay uy quyen"]) expect(coYSoan(c), c).toBe(true);
    for (const c of ["vay tiền không trả thì sao?", "lãi bao nhiêu là vượt trần"]) expect(coYSoan(c), c).toBe(false);
  });
});
