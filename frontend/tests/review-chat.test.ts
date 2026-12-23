/**
 * Bước 4c: che / thay nhãn ở trình duyệt (lib/review-chat.ts) và review_ids của cuộc trò chuyện (/api/chats/[id]).
 */
import { NextRequest } from "next/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import * as list from "@/app/api/chats/route";
import * as one from "@/app/api/chats/[id]/route";
import { _clearAuthCache } from "@/lib/server-auth";
import {
  hasLabels, mapStrings, maskWith, mergedMapping, nextReviewIds, saveMapping, unmaskWith, validIds,
} from "@/lib/review-chat";

const M = { "[CA_NHAN_1]": "Đỗ Văn Khoa", "[SDT_1]": "0905000333", "[CA_NHAN_2]": "Khoa" };
const A = "a".repeat(32);
const B = "b".repeat(32);

describe("maskWith / unmaskWith", () => {
  it("che giá trị có trong bảng, dài trước, không phân biệt hoa thường", () => {
    expect(maskWith("ông ĐỖ VĂN KHOA, sđt 0905000333", M)).toBe("ông [CA_NHAN_1], sđt [SDT_1]");
  });
  it("chỉ khớp nguyên từ (chuỗi con không bị che)", () => {
    expect(maskWith("củ Khoai của Khoa", M)).toBe("củ Khoai của [CA_NHAN_2]");
  });
  it("giá trị không có trong bảng đi nguyên", () => {
    expect(maskWith("số 0912345678", M)).toBe("số 0912345678");
  });
  it("thay nhãn ngược khi hiển thị, nhãn lạ giữ nguyên", () => {
    expect(unmaskWith("[CA_NHAN_1] gọi [SDT_1], còn [CCCD_1]", M)).toBe("Đỗ Văn Khoa gọi 0905000333, còn [CCCD_1]");
  });
  it("hai chiều", () => {
    const q = "Đỗ Văn Khoa có được giữ cọc không?";
    expect(unmaskWith(maskWith(q, M), M)).toBe(q);
  });
  it("hasLabels, mapStrings", () => {
    expect(hasLabels("Bên [CA_NHAN_1]")).toBe(true);
    expect(hasLabels("Bên A")).toBe(false);
    expect(mapStrings({ a: ["Đỗ Văn Khoa"], n: 1 }, (s) => maskWith(s, M))).toEqual({ a: ["[CA_NHAN_1]"], n: 1 });
  });
});

describe("review_ids", () => {
  it("validIds lọc định dạng, bỏ trùng", () => {
    expect(validIds([A, A.toUpperCase(), "x", null, B])).toEqual([A, B]);
    expect(validIds("abc")).toEqual([]);
  });
  it("nextReviewIds: mã mới gắn ra cuối, mã mất bị gỡ", () => {
    expect(nextReviewIds([A, B], [A], [])).toEqual([B, A]);
    expect(nextReviewIds([A, B], [], [A])).toEqual([B]);
  });
  it("mergedMapping báo thiếu khi máy này không có bảng", () => {
    const mem = new Map<string, string>();
    const s = { getItem: (k: string) => mem.get(k) ?? null, setItem: (k: string, v: string) => void mem.set(k, v), removeItem: (k: string) => void mem.delete(k) };
    saveMapping(A, M, s);
    expect(mergedMapping([A], s)).toEqual({ anhXa: M, thieu: false });
    expect(mergedMapping([A, B], s).thieu).toBe(true);
  });
});

// ── PATCH /api/chats/[id] nhận review_ids đã lọc ───────────────────────────
function fakeFetch(url: string | URL | Request, init?: RequestInit): Promise<Response> {
  if (!String(url).endsWith("/auth/verify")) throw new Error(`fetch không mong đợi: ${url}`);
  const { id_token } = JSON.parse(String(init?.body ?? "{}")) as { id_token?: string };
  return Promise.resolve(id_token === "tok-A"
    ? Response.json({ uid: "uid-A", email: "a@example.invalid" })
    : Response.json({ detail: "Token không hợp lệ" }, { status: 401 }));
}
beforeEach(() => { _clearAuthCache(); vi.stubGlobal("fetch", vi.fn(fakeFetch)); });
afterEach(() => vi.unstubAllGlobals());

const req = (method: string, path: string, body?: unknown) => new NextRequest(`http://localhost${path}`, {
  method, headers: { authorization: "Bearer tok-A", ...(body !== undefined ? { "content-type": "application/json" } : {}) },
  body: body === undefined ? undefined : JSON.stringify(body),
});

describe("PATCH review_ids", () => {
  it("lưu mã hợp lệ, bỏ mã sai định dạng", async () => {
    const created = await list.POST(req("POST", "/api/chats", { title: "Rà soát" }));
    const chat = ((await created.json()) as { chat: { _id: string } }).chat;
    const ctx = { params: Promise.resolve({ id: chat._id }) };
    const res = await one.PATCH(req("PATCH", `/api/chats/${chat._id}`, { review_ids: [A, "../x", B, A] }), ctx);
    expect(res.status).toBe(200);
    const got = ((await res.json()) as { chat: { review_ids?: string[] } }).chat;
    expect(got.review_ids).toEqual([A, B]);
  });
});
