import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { LUC, coDinhNguon, soiChuoi, soiGoi, traNguon, type Goi } from "./khong-lot";

const goi = (body: unknown, url = "/api/chats/c1", dau = ""): Goi => ({ url, method: "PATCH", toan: `PATCH ${url} ${dau} ${JSON.stringify(body)}`, body });
const CAM = [["vay_nam_sinh", "1963"]] as const;

describe("soi giá trị lọt ra ngoài", () => {
  beforeEach(coDinhNguon);
  afterEach(() => { traNguon(); vi.restoreAllMocks(); });

  it("câu báo lỗi có mã ô, địa chỉ gọi, trường chứa và đoạn chữ quanh chỗ khớp", () => {
    const xs = [goi({ messages: [{ role: "user" }, { draft: { nam: "sinh năm 1963 ở Huế" } }] })];
    expect(() => soiGoi(xs, [...CAM])).toThrow(/^vay_nam_sinh lọt vào PATCH \/api\/chats\/c1, trường messages\[1\]\.draft\.nam: ….*sinh năm »1963« ở Huế.*…$/);
    expect(() => soiGoi([goi({}, "/api/x?n=1963")], [...CAM])).toThrow(/trường địa chỉ/);
    expect(() => soiGoi([goi({}, "/api/x", '{"X-A":"1963"}')], [...CAM])).toThrow(/trường header/);
    expect(() => soiGoi([goi({ o1963: 1 })], [...CAM])).toThrow(/trường o1963 \(tên khoá\)/);
    expect(() => soiGoi([goi({ n: 1963 })], [...CAM])).toThrow(/trường n:/);          // cả khi gửi dạng số
    expect(() => soiChuoi("log", "a 1963 b", [...CAM])).toThrow("vay_nam_sinh trong log: …a »1963« b…");
    expect(() => soiGoi([goi({ n: "1964" })], [...CAM])).not.toThrow();
  });

  it("UUID không lặp, không có hai chữ số liền nhau; giờ máy đứng yên", () => {
    const ma = Array.from({ length: 300 }, () => crypto.randomUUID());
    expect(new Set(ma).size).toBe(300);
    for (const m of ma) { expect(m).toMatch(/^[a-f]{8}-[a-f]{4}-4[a-f]{3}-[89ab][a-f]{3}-[a-f]{12}$/); expect(m).not.toMatch(/\d\d/); }
    expect(new Date().toISOString()).toBe(LUC.toISOString());
  });
});
