import { describe, expect, it } from "vitest";
import { unmaskDeep, unmaskText } from "../src/lib/review-v2";

const MAP = { "[CA_NHAN_1]": "Lạc Văn Toàn", "[CCCD_1]": "099169003355", "[DOANH_NGHIEP_2]": "Công ty Mẫu" };

describe("unmask v2", () => {
  it("thay nhãn có ngoặc và nhãn mô hình bỏ ngoặc", () => {
    expect(unmaskText("Ông [CA_NHAN_1], CCCD CCCD_1", MAP)).toBe("Ông Lạc Văn Toàn, CCCD 099169003355");
  });
  it("giữ nguyên nhãn không có trong bảng và chữ thường", () => {
    expect(unmaskText("[CA_NHAN_9] và Điều 5", MAP)).toBe("[CA_NHAN_9] và Điều 5");
  });
  it("đi sâu vào object và mảng, không đổi số", () => {
    const r = unmaskDeep({ a: ["[DOANH_NGHIEP_2]", 3], b: { c: "Bên A: [CA_NHAN_1]" } }, MAP);
    expect(r).toEqual({ a: ["Công ty Mẫu", 3], b: { c: "Bên A: Lạc Văn Toàn" } });
  });
});
