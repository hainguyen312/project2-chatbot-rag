/** Bước 4b: vùng chữ viết tay (lib/handwriting.ts) và route proxy /api/review/drafts/[id]/regions… */
import { NextRequest } from "next/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import * as confirm from "@/app/api/review/drafts/[id]/regions/route";
import * as image from "@/app/api/review/drafts/[id]/regions/[rid]/route";
import * as suggest from "@/app/api/review/drafts/[id]/regions/suggestions/route";
import { anhXaTuIntake, conLai, dienSan, type GoiY, laSo, mucGui, type VungXacNhan } from "@/lib/handwriting";

const V = (id: number, chu_ocr: string, trang_thai: VungXacNhan["trang_thai"] = "chua_xac_nhan", chu?: string): VungXacNhan =>
  ({ id, trang: 0, loai: "fill", trang_thai, start: 0, end: 1, chu_ocr, ...(chu ? { chu } : {}) });
const G = (dien_san: string, o_so = false): GoiY => ({ chu_may_doc: dien_san || "50.000.000", o_so, dien_san, doc_kem: false });

describe("chính sách điền sẵn", () => {
  it("mọi ô có kết quả đều điền sẵn, kể cả số, tiền, ngày, %", () => {
    for (const s of ["50.000.000", "8%", "12/3/2025", "001203004567"]) expect(dienSan(V(1, ""), G(s, true))).toBe(s);
  });
  it("chữ Tesseract không bao giờ điền vào ô; không có mô hình thì trống", () => {
    expect(dienSan(V(1, "50.000.000"), G("", true))).toBe("");
    expect(dienSan(V(1, "50.000.000"), undefined)).toBe("");
    expect(dienSan(V(1, "Nguyen"), G("Nguyễn Văn An"))).toBe("Nguyễn Văn An");
    expect(dienSan(V(1, "Nguyen"), G(""))).toBe("");
    expect(dienSan(V(1, "Nguyen"), null)).toBe("");
  });
  it("vùng đã xử lý hiện lại chữ đã xác nhận/sửa", () => {
    expect(dienSan(V(1, "12", "xac_nhan"), null)).toBe("12");
    expect(dienSan(V(1, "Nguyen", "sua", "Nguyễn"), null)).toBe("Nguyễn");
    expect(dienSan(V(1, "1Z", "xac_nhan", "12"), G("13"))).toBe("12");
    expect(dienSan(V(1, "12", "bo_qua"), G("13"))).toBe("");
  });
  it("phân loại ô số như suggest.ts", () => {
    for (const s of ["50.000.000", "8%", "12/3/2025", "150.DDD.DDD"]) expect(laSo(s)).toBe(true);
    for (const s of ["Nguyễn Văn An", "", "Công ty 3 Sao"]) expect(laSo(s)).toBe(false);
  });
});

describe("mục gửi backend", () => {
  const vung = [V(1, "12"), V(2, "Nguyen Van"), V(3, "50.000"), V(4, "x")];
  it("trùng chữ máy đọc → xac_nhan, khác → sua, bỏ qua → bo_qua, chưa chạm/ô trống → không gửi", () => {
    const items = mucGui(vung, {
      1: { trang_thai: "xac_nhan", chu: " 12 " }, 2: { trang_thai: "xac_nhan", chu: "Nguyễn  Văn" },
      3: { trang_thai: "bo_qua", chu: "" }, 4: { trang_thai: "xac_nhan", chu: "   " },
    });
    expect(items).toEqual([{ id: 1, trang_thai: "xac_nhan", chu: "12" }, { id: 2, trang_thai: "sua", chu: "Nguyễn Văn" },
      { id: 3, trang_thai: "bo_qua" }]);
  });
  it("đã lưu rồi gõ lại mà chưa xác nhận lại → về chưa xác nhận", () => {
    expect(mucGui([V(1, "", "sua", "cũ"), V(2, "", "sua", "b")], { 2: { trang_thai: "xac_nhan", chu: "mới" } }, new Set([1])))
      .toEqual([{ id: 1, trang_thai: "chua_xac_nhan" }, { id: 2, trang_thai: "sua", chu: "mới" }]);
  });
  it("đếm chỗ còn lại và ô số còn lại", () => {
    expect(conLai(vung)).toEqual({ tong: 4, so: 2 });
    expect(conLai([...vung, V(5, "1", "bo_qua")], { 1: { trang_thai: "bo_qua", chu: "" } })).toEqual({ tong: 3, so: 1 });
  });
});

const ID = "0123456789abcdef0123456789abcdef";
let seen: { url: string; auth: string | null; body?: string }[] = [];
let reply: () => Response;
beforeEach(() => {
  seen = [];
  reply = () => Response.json({ ok: true });
  vi.stubGlobal("fetch", vi.fn(async (url: string | URL | Request, init?: RequestInit) => {
    seen.push({ url: String(url), auth: new Headers(init?.headers).get("authorization"), body: init?.body as string | undefined });
    return reply();
  }));
});
afterEach(() => vi.unstubAllGlobals());

const req = (path: string, init: RequestInit = {}) =>
  new NextRequest(`http://localhost${path}`, { ...init, headers: { authorization: "Bearer t", ...(init.headers ?? {}) } } as never);
const ctx = <T,>(p: T) => ({ params: Promise.resolve(p) });

describe("route proxy vùng viết tay", () => {
  it("xác nhận: chuyển JSON + token tới backend", async () => {
    const r = await confirm.POST(req(`/api/review/drafts/${ID}/regions`, { method: "POST", body: '{"vung":[]}' }), ctx({ id: ID }));
    expect(r.status).toBe(200);
    expect(seen).toEqual([{ url: `http://backend.test/review/drafts/${ID}/regions`, auth: "Bearer t", body: '{"vung":[]}' }]);
  });
  it("từ chối draft id lạ, không gọi backend", async () => {
    for (const id of ["../x", "ABC", `${ID}0`]) {
      expect((await confirm.POST(req("/x", { method: "POST", body: "{}" }), ctx({ id }))).status).toBe(404);
      expect((await image.GET(req("/x"), ctx({ id, rid: "1" }))).status).toBe(404);
      expect((await suggest.GET(req("/x"), ctx({ id }))).status).toBe(404);
    }
    expect((await image.GET(req("/x"), ctx({ id: ID, rid: "1.jpg" }))).status).toBe(404);
    expect(seen).toEqual([]);
  });
  it("ảnh: JPEG, không cache", async () => {
    reply = () => new Response(new Uint8Array([0xff, 0xd8, 0xff]), { headers: { "content-type": "image/jpeg" } });
    const r = await image.GET(req("/x"), ctx({ id: ID, rid: "3" }));
    expect(seen[0].url).toBe(`http://backend.test/review/drafts/${ID}/regions/3.jpg`);
    expect(r.headers.get("content-type")).toBe("image/jpeg");
    expect(r.headers.get("cache-control")).toBe("private, no-store");
  });
  it("gợi ý lỗi → rỗng (người dùng gõ tay như khi tắt cờ)", async () => {
    reply = () => Response.json({ detail: "x" }, { status: 500 });
    expect(await (await suggest.GET(req("/x"), ctx({ id: ID }))).json()).toEqual({ goi_y: {} });
  });
});

describe("anhXaTuIntake (bản scan gửi qua ô chat)", () => {
  it("bản scan: dùng bảng ánh xạ máy chủ trả cho bản nháp mới", () => {
    expect(anhXaTuIntake({ vung_can_xac_nhan: [V(1, "")], anh_xa: { "[CA_NHAN_1]": "A" } }, { "[CA_NHAN_1]": "cũ" }))
      .toEqual({ "[CA_NHAN_1]": "A" });
  });
  it("văn bản thường hoặc máy chủ không trả bảng: dùng bảng đã giữ từ bước intake", () => {
    expect(anhXaTuIntake({ anh_xa: {} }, { "[CA_NHAN_1]": "A" })).toEqual({ "[CA_NHAN_1]": "A" });
    expect(anhXaTuIntake({ vung_can_xac_nhan: [V(1, "")], anh_xa: {} }, { "[CA_NHAN_1]": "A" })).toEqual({ "[CA_NHAN_1]": "A" });
    expect(anhXaTuIntake({}, null)).toEqual({});
  });
});
