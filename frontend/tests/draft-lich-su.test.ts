/**
 * "Lịch sử soạn thảo" (docs/specs/drafting-v1/03-thiet-ke.md mục 14): giờ tạo, giờ sửa trên thẻ file và GET /api/drafting/history.
 * Backend xác thực là giả; lib/chats chạy chế độ bộ nhớ, riêng phần projection thử với driver Mongo giả.
 */
import { readFileSync, readdirSync } from "node:fs";
import { NextRequest } from "next/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as list from "@/app/api/chats/route";
import * as one from "@/app/api/chats/[id]/route";
import { GET } from "@/app/api/drafting/history/route";
import { TEN_VAN_BAN, TOI_DA, coTepCho, datTep, dongLichSu, gioViet, layTep, type DongLichSu } from "@/lib/draft-lich-su";
import { ghiSua, historyForLLM, keepCards, markCreated, reopenCard, type DraftMessage } from "@/lib/drafting";
import { _clearAuthCache } from "@/lib/server-auth";

const T1 = "2026-12-29T01:00:00.000Z", T2 = "2026-12-29T02:00:00.000Z", T3 = "2026-12-29T03:00:00.000Z";
const ma = (n: number) => `${String(n).padStart(8, "0")}-aaaa-4aaa-8aaa-aaaaaaaaaaaa`;
const the = (id: string): DraftMessage => ({ role: "assistant", content: "Bạn muốn soạn hợp đồng vay tiền.", kind: "draft", draft: { id, the: "dien", loai: "vay", ten: "hợp đồng vay tiền", trang_thai: "dang_dien", luot: 1 } });
const tep = (f: object): DraftMessage => ({ role: "assistant", content: "x", kind: "draft_file", draft_file: f as DraftMessage["draft_file"] });
const file = (ms: DraftMessage[]) => ms.find((m) => m.draft_file)?.draft_file;

describe("giờ trên thẻ file", () => {
  it("lần đầu ghi giờ tạo; cập nhật, sửa bằng lời, hoàn tác ghi giờ sửa, giờ tạo không đổi", () => {
    const a = markCreated([the("a")], "a", T1);
    expect(file(a.messages)).toEqual({ id: "a", loai: "vay", ten: "hợp đồng vay tiền", tao_luc: T1 });
    const b = markCreated(reopenCard(a.messages, "a", () => false).messages, "a", T2);
    expect(b.dau).toBe(false);
    expect(file(b.messages)).toMatchObject({ tao_luc: T1, sua_luc: T2 });
    expect(file(ghiSua(b.messages, "a", T3))).toMatchObject({ tao_luc: T1, sua_luc: T3 });
    expect(file(ghiSua(b.messages, "khac", T3))).toMatchObject({ sua_luc: T2 });
  });
  it("văn bản cũ thiếu giờ tạo: cập nhật chỉ thêm giờ sửa, không bịa giờ tạo", () => {
    const f = file(markCreated([the("a"), tep({ id: "a", loai: "vay", ten: "x" })], "a", T2).messages)!;
    expect(f.sua_luc).toBe(T2); expect("tao_luc" in f).toBe(false);
  });
  it("cập nhật trong lúc chờ trả lời: bản chụp cũ không ghi đè giờ sửa", () => {
    const cu = markCreated([the("a")], "a", T1).messages, moi = ghiSua(cu, "a", T2);
    expect(file(keepCards(cu, moi))!.sua_luc).toBe(T2);
  });
  it("lịch sử gửi mô hình không có giờ; không có gì để bỏ thì trả nguyên mảng", () => {
    const ms = ghiSua(markCreated([{ role: "user", content: "hỏi" }, the("a")], "a", T1).messages, "a", T2);
    expect(JSON.stringify(historyForLLM(ms))).not.toMatch(/tao_luc|sua_luc|2026-12-29/);
    const thuong = [{ role: "user", content: "hỏi" }];
    expect(historyForLLM(thuong)).toBe(thuong);
  });
});

describe("dựng danh sách", () => {
  const f = (n: number, them: object = {}) => ({ draft_file: { id: ma(n), loai: "vay", ten: "x", ...them } });
  it("mới trước; thiếu hoặc sai giờ thì null và xếp cuối; tối đa 200", () => {
    const xs = dongLichSu([{ _id: "c1", messages: [f(1), f(2, { tao_luc: T1, sua_luc: T3 }), {}] }, { _id: "c2", messages: [f(3, { tao_luc: T2 }), f(4, { tao_luc: "hôm qua" }), f(5, { sua_luc: T1 })] }]);
    expect(xs.map((x) => x.id)).toEqual([ma(3), ma(2), ma(5), ma(1), ma(4)]);
    expect(xs.slice(-2).map((x) => x.tao_luc)).toEqual([null, null]);
    const nhieu = Array.from({ length: 250 }, (_, i) => f(i, { tao_luc: new Date(Date.parse(T1) + i * 1000).toISOString() }));
    const ra = dongLichSu([{ _id: "c", messages: nhieu }]);
    expect(ra.length).toBe(TOI_DA); expect(ra[0].id).toBe(ma(249));
  });
  it("mở từ file mà chưa cập nhật thì không có dòng; cập nhật rồi thì có, không có giờ tạo", () => {
    expect(dongLichSu([{ _id: "c", messages: [f(1, { mo_lai: true })] }])).toEqual([]);
    expect(dongLichSu([{ _id: "c", messages: [f(1, { mo_lai: true, sua_luc: T2 })] }])).toMatchObject([{ tao_luc: null, sua_luc: T2 }]);
  });
  it("loại lạ, mã sai dạng, dữ liệu hỏng thì bỏ, không lỗi", () => {
    expect(dongLichSu([{ _id: "c" }, { _id: "d", messages: [null as never, { draft_file: "x" }, f(1, { loai: "constructor" }), f(1, { loai: "Nguyễn Văn A" }), f(1, { id: "Nguyễn Văn A" })] }])).toEqual([]);
  });
  it("tên loại khớp với khai báo ở backend", () => {
    const thu = "../services/drafting/types/", khai = Object.fromEntries(readdirSync(thu).filter((x) => x.endsWith(".yaml")).map((x) => { const s = readFileSync(thu + x, "utf8"); return [/^ma: *(.+?)\r?$/m.exec(s)![1], /^ten: *(.+?)\r?$/m.exec(s)![1]]; }));
    expect(TEN_VAN_BAN).toEqual(khai);
  });
  it("giờ Việt Nam, qua nửa đêm và qua năm", () => {
    expect(gioViet("2026-12-29T07:05:00.000Z")).toBe("14:05 29/12/2026");
    expect(gioViet("2026-12-31T17:00:00.000Z")).toBe("00:00 01/01/2027");
  });
  it("file chờ mở: chỉ đúng người, lấy một lần", () => {
    const t = new File(["x"], "a.docx");
    datTep("u1", t); expect(coTepCho("u2")).toBe(false); expect(layTep("u1")).toBe(t); expect(layTep("u1")).toBeNull();
    datTep("u1", t); expect(layTep("u2")).toBeNull(); expect(layTep("u1")).toBeNull();
  });
});

describe("GET /api/drafting/history", () => {
  const TOKENS: Record<string, string> = { "tok-A": "ls-A", "tok-B": "ls-B" };
  let log: string[] = [];
  beforeEach(() => {
    _clearAuthCache(); log = [];
    vi.stubGlobal("fetch", vi.fn(async (_: unknown, init?: RequestInit) => { const uid = TOKENS[JSON.parse(String(init?.body)).id_token]; return uid ? Response.json({ uid }) : Response.json({}, { status: 401 }); }));
    for (const k of ["log", "info", "warn", "error", "debug"] as const) vi.spyOn(console, k).mockImplementation((...a) => { log.push(a.map(String).join(" ")); });
  });
  afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); });
  const req = (method: string, path: string, token?: string, body?: unknown, h: Record<string, string> = {}) =>
    new NextRequest(`http://localhost${path}`, { method, headers: { ...h, ...(token ? { authorization: `Bearer ${token}` } : {}) }, body: body === undefined ? undefined : JSON.stringify(body) });
  const ctx = (id: string) => ({ params: Promise.resolve({ id }) });
  const lichSu = async (token: string) => ((await (await GET(req("GET", "/api/drafting/history", token))).json()) as { lich_su: DongLichSu[] }).lich_su;
  async function chatCo(token: string, messages: unknown[], title = "Tên đoạn chat") {
    const id = ((await (await list.POST(req("POST", "/api/chats", token, { title }))).json()) as { chat: { _id: string } }).chat._id;
    expect((await one.PATCH(req("PATCH", `/api/chats/${id}`, token, { messages }), ctx(id))).status).toBe(200);
    return id;
  }

  it("không token, token sai, chỉ có x-user-id → 401, không cho giữ bản", async () => {
    for (const r of [req("GET", "/x"), req("GET", "/x", "tok-sai"), req("GET", "/x?user_id=ls-A", undefined, undefined, { "x-user-id": "ls-A" })]) {
      const res = await GET(r);
      expect(res.status).toBe(401); expect(res.headers.get("cache-control")).toBe("private, no-store");
    }
  });
  it("B không thấy lịch sử của A; xoá đoạn chat thì hết dòng", async () => {
    const id = await chatCo("tok-A", [tep({ id: ma(1), loai: "vay", ten: "x", tao_luc: T1 })]);
    expect(await lichSu("tok-A")).toEqual([{ chat_id: id, id: ma(1), loai: "vay", ten: "hợp đồng vay tiền", tao_luc: T1, sua_luc: null }]);
    expect(await lichSu("tok-B")).toEqual([]);
    expect((await GET(req("GET", "/x?user_id=ls-A", "tok-B", undefined, { "x-user-id": "ls-A" })).then((r) => r.json()))).toEqual({ lich_su: [] });
    expect((await one.DELETE(req("DELETE", `/api/chats/${id}`, "tok-A"), ctx(id))).status).toBe(200);
    expect(await lichSu("tok-A")).toEqual([]);
  });
  it("dấu riêng ở tên đoạn chat, tin nhắn, chuỗi lạ trong thẻ file: không có trong trả lời và log", async () => {
    const id = await chatCo("tok-A", [{ role: "user", content: "ZQDAU tin nhắn" }, { ...tep({ id: ma(2), loai: "thue_nha", ten: "ZQDAU Nguyễn Văn A", tao_luc: "ZQDAU", ghi_chu: "ZQDAU" }), content: "ZQDAU" }], "ZQDAU tên");
    const res = await GET(req("GET", "/x", "tok-A")), chu = await res.text();
    expect(res.headers.get("cache-control")).toBe("private, no-store");
    expect(JSON.parse(chu)).toEqual({ lich_su: [{ chat_id: id, id: ma(2), loai: "thue_nha", ten: "hợp đồng thuê nhà", tao_luc: null, sua_luc: null }] });
    expect(`${chu}${log.join()}`).not.toContain("ZQDAU");
    await one.DELETE(req("DELETE", `/api/chats/${id}`, "tok-A"), ctx(id));
  });
  it("Mongo: lọc theo user_id và chỉ lấy mã đoạn chat với thẻ file; lỗi thì không lộ chi tiết", async () => {
    const find = vi.fn(() => ({ toArray: async () => [{ _id: "c9", messages: [{}, { draft_file: { id: ma(3), loai: "vay", tao_luc: T1 } }] }] }));
    vi.resetModules(); vi.stubEnv("MONGODB_URI", "mongodb://gia");
    vi.doMock("mongodb", () => ({ MongoClient: class { connect = async () => {}; db = () => ({ collection: () => ({ find }) }); } }));
    try {
      const { GET: G } = await import("@/app/api/drafting/history/route");
      expect(((await (await G(req("GET", "/x", "tok-A"))).json()) as { lich_su: DongLichSu[] }).lich_su).toMatchObject([{ chat_id: "c9", id: ma(3) }]);
      expect(find.mock.calls).toEqual([[{ user_id: "ls-A", "messages.draft_file": { $exists: true } }, { projection: { _id: 1, "messages.draft_file": 1 } }]]);
      find.mockImplementation(() => { throw new Error("mongodb://bi-mat"); });
      const res = await G(req("GET", "/x", "tok-A"));
      expect(res.status).toBe(500); expect(await res.text()).not.toContain("bi-mat"); expect(log.join()).not.toContain("bi-mat");
    } finally { vi.doUnmock("mongodb"); vi.unstubAllEnvs(); vi.resetModules(); }
  });
});
