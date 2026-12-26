// @vitest-environment jsdom
/** Thẻ điền gọn, trên cả 8 mẫu: ô nào được gập, ô có giá trị tự hiện, ô vừa xoá trắng không biến mất, văn bản không đổi. Dữ liệu giả. */
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MAU, V_MAU } from "./may-chat";
import { MAU_MOI } from "./mau-moi";
import { DraftCardView, type DraftHandlers } from "@/components/chat/DraftCard";
import { dungVanBan } from "@/lib/draft-build";
import { docVanBan } from "@/lib/draft-doc";
import { catBan, docBan, hieuLuc, kiem, suaBan, type BanCat, type GiaTri, type MauVanBan } from "@/lib/draft-form";
import { caHang, gapDuoc } from "@/lib/draft-gon";

const CAC: Record<string, [MauVanBan, GiaTri]> = { ...Object.fromEntries(["vay", "xac_nhan_no", "uy_quyen_don_gian"].map((m) => [m, [MAU[m], V_MAU[m]]])), ...Object.fromEntries(Object.entries(MAU_MOI).map(([m, d]) => [m, [d.mau, d.day_du]])) };
const LOAI = Object.keys(CAC);
/** Danh sách chủ dự án xem. Thêm ô không bắt buộc vào mẫu thì test này đỏ, để có người quyết ô đó có được gập không. */
const NGUOI = (...p: string[]) => p.flatMap((x) => [`${x}_nam_sinh`, `${x}_dien_thoai`]);
const GAP: Record<string, string[]> = {
  vay: NGUOI("cho_vay", "vay"),
  xac_nhan_no: NGUOI("cho_vay", "vay"),
  uy_quyen_don_gian: ["uq_dien_thoai", "duq_dien_thoai"],
  thue_nha: ["so_nguoi_o", "dich_vu_khac", "thoa_thuan_khac", ...NGUOI("cho_thue", "thue")],
  dat_coc: NGUOI("dat", "nhan"),
  mua_ban: ["giay_to", "noi_giao", "thoa_thuan_khac", ...NGUOI("ban", "mua")],
  ban_xe: ["giay_to", "noi_giao", "thoa_thuan_khac", ...NGUOI("ban", "mua")],
  dich_vu: ["noi_lam", "thoa_thuan_khac", ...NGUOI("cung_ung", "su_dung")],
};
/** Ô luôn hiện, xét theo mã ô và khai báo, viết tách khỏi gapDuoc để hai bên canh nhau. */
const LUON_HIEN = (t: MauVanBan["truong"][number]) => !!t.bat_buoc || !!t.nhac_trong || !!t.chan_chua_15 || !!t.nhac_chua_18 || t.kieu === "tien"
  || /^(ngan_hang|so_tai_khoan|ngay_ky|noi_ky|loi_da_biet|thua_dat|so_ngay_tra|so_ngay_tra_coc|bao_truoc|bao_truoc_ngay)$|_(can_cuoc|dia_chi|ho_ten)$/.test(t.id);

const tok = async () => "t";
let nho: string[] = [];
const the = (id: string) => document.querySelector<HTMLElement>(`[data-truong="${id}"]`);
const o = (id: string) => the(id)!.querySelector<HTMLInputElement>("input")!;
const nutThem = () => screen.queryAllByRole("button", { name: /^\+ Thêm thông tin/ });
async function mo(loai: string, b: Partial<BanCat> = {}) {
  const mau = CAC[loai][0], h: DraftHandlers = { uid: "u1", chatId: "c1", getToken: tok, busy: false, openId: "t1", onPatch: vi.fn(async () => true), onCreated: vi.fn(async () => true), onPick: vi.fn(), onClose: vi.fn(), onReplace: vi.fn() };
  vi.stubGlobal("fetch", vi.fn(async (u: string) => (u.endsWith("/settings") ? new Response('{"mode":"full"}') : u.startsWith("/api/memory") ? new Response(JSON.stringify({ memories: nho.map((fact) => ({ fact })) })) : new Response(JSON.stringify(mau)))));
  catBan("u1", "t1", { v: {}, nguon: {}, vai_tro: null, ...b });
  render(<DraftCardView card={{ id: "t1", the: "dien", loai, ten: mau.ten, trang_thai: "dang_dien", luot: 1 }} content="" {...h} />);
  await screen.findByRole("button", { name: "Tạo văn bản" });
  return h;
}

beforeEach(() => { sessionStorage.clear(); nho = []; Element.prototype.scrollIntoView = () => {}; });
afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.useRealTimers(); });

describe.each(LOAI)("%s", (loai) => {
  const [mau, v] = CAC[loai];

  it("đúng danh sách ô được gập; không ô luôn hiện nào nằm trong đó", () => {
    expect(mau.truong.filter(gapDuoc).map((t) => t.id).sort()).toEqual([...GAP[loai]].sort());
    expect(mau.truong.filter((t) => gapDuoc(t) && LUON_HIEN(t)).map((t) => t.id)).toEqual([]);
  });

  it("thẻ trống: mọi ô luôn hiện đều có, ô gập được nêu tên trên nút; mở ra rồi thu gọn", async () => {
    const chon = Object.fromEntries(mau.truong.filter((t) => t.kieu === "chon").map((t) => [t.id, v[t.id] ?? t.lua_chon![0].ma]));
    await mo(loai, { v: chon });
    const { hien } = hieuLuc(mau, docBan("u1", "t1")!.v);
    for (const t of hien) expect(!!the(t.id), t.id).toBe(!GAP[loai].includes(t.id));
    const ten = nutThem().map((b) => b.textContent!).join(" ");
    for (const t of hien.filter(gapDuoc)) expect(ten).toContain(t.ten.slice(1));
    for (const b of nutThem()) { expect(b.getAttribute("aria-expanded")).toBe("false"); fireEvent.click(b); expect(document.activeElement!.closest("[data-truong]")).toBeTruthy(); }
    // Thứ tự trong trang (thứ tự phím Tab) đúng thứ tự của mẫu
    expect([...document.querySelectorAll<HTMLElement>("[data-truong]")].map((e) => e.dataset.truong)).toEqual(["vai_tro", ...hien.map((t) => t.id)]);
    for (const b of screen.getAllByRole("button", { name: /^Thu gọn/ })) { expect(b.getAttribute("aria-expanded")).toBe("true"); fireEvent.click(b); }
    for (const id of GAP[loai]) expect(the(id), id).toBeNull();
  });

  it("mọi câu nhắc của mẫu, câu chỉ nằm trên trình duyệt và câu đóng tab là mất đều hiện, mỗi câu một dòng riêng", async () => {
    await mo(loai);
    for (const g of mau.ghi_chu_the) expect(screen.getByText(g).tagName).toBe("P");
    expect(screen.getByText("Thông tin bạn điền chỉ nằm trên trình duyệt này.")).toBeTruthy();
    expect(screen.getByText(/Đóng tab là mất phần đang điền dở\./)).toBeTruthy();
  });

  it("ô có giá trị sẵn thì tự hiện; giá trị sai ở ô gập được vẫn báo lỗi và bấm tạo nhảy tới đúng ô", async () => {
    const co = Object.fromEntries(GAP[loai].map((id) => [id, v[id] || (/nam_sinh/.test(id) ? "1980" : /dien_thoai/.test(id) ? "0900000001" : "x")]));
    await mo(loai, { v: { ...v, ...co }, vai_tro: mau.vai_tro[0].ma });
    for (const id of GAP[loai]) expect(o(id).value, id).toBe(co[id]);
    expect(nutThem()).toEqual([]);
    cleanup(); sessionStorage.clear();
    const dt = GAP[loai].find((id) => /dien_thoai/.test(id))!;
    vi.useFakeTimers({ toFake: ["Date"], now: new Date("2026-12-24T09:00:00") });
    expect(Object.keys(kiem(mau, { v, nguon: {}, vai_tro: mau.vai_tro[0].ma }, "2026-12-24").loi)).toEqual([]);
    await mo(loai, { v: { ...v, [dt]: "12" }, vai_tro: mau.vai_tro[0].ma });
    fireEvent.click(screen.getByRole("button", { name: "Tạo văn bản" }));
    expect(document.activeElement).toBe(o(dt));
    expect(within(the(dt)!).getByRole("alert").textContent).toContain("Số điện thoại gồm 10 chữ số");
  });

  it("văn bản tạo ra giống hệt bản dựng thẳng từ dữ liệu, kể cả khi ô gập đang trống", async () => {
    vi.useFakeTimers({ toFake: ["Date"], now: new Date("2026-12-24T09:00:00") });
    for (const bo of [[], GAP[loai]]) {
      cleanup(); sessionStorage.clear();
      const g = Object.fromEntries(Object.entries(v).filter(([k]) => !bo.includes(k)));
      const h = await mo(loai, { v: g, vai_tro: mau.vai_tro[0].ma });
      const day = docBan("u1", "t1")!.v;
      await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Tạo văn bản" })); });
      await waitFor(() => expect(h.onCreated).toHaveBeenCalled());
      expect(docVanBan("u1", "t1")!.ban[0].khoi).toEqual(dungVanBan(mau, day));
      expect(docVanBan("u1", "t1")!.ban[0].v).toMatchObject(g);
    }
  });
});

describe("ô gập", () => {
  it("vừa xoá trắng thì ô vẫn ở đó và giữ tiêu điểm; bấm Thu gọn mới gập", async () => {
    await mo("thue_nha", { v: { thue_dien_thoai: "0900000002" } });
    o("thue_dien_thoai").focus();
    fireEvent.change(o("thue_dien_thoai"), { target: { value: "" } });
    expect(document.activeElement).toBe(o("thue_dien_thoai"));
    const ben = screen.getByRole("region", { name: "Bên thuê" });
    fireEvent.click(within(ben).getByRole("button", { name: "+ Thêm thông tin (1): năm sinh" }));
    fireEvent.change(o("thue_nam_sinh"), { target: { value: "1" } });
    fireEvent.change(o("thue_nam_sinh"), { target: { value: "" } });
    expect(the("thue_nam_sinh")).toBeTruthy();
    fireEvent.click(within(ben).getByRole("button", { name: "Thu gọn: năm sinh, điện thoại" }));
    expect([the("thue_nam_sinh"), the("thue_dien_thoai")]).toEqual([null, null]);
    expect(within(ben).getByRole("button", { name: "+ Thêm thông tin (2): năm sinh, điện thoại" })).toBeTruthy();
  });

  it("bộ nhớ, tin nhắn, sửa bằng lời đưa giá trị vào thì ô tự hiện", async () => {
    nho = ["Người dùng sinh năm 1990"];
    await mo("thue_nha", { goi_y: { so_nguoi_o: "3" } });
    await waitFor(() => expect(o("so_nguoi_o").value).toBe("3"));
    expect(the("thue_nam_sinh")).toBeNull();
    fireEvent.click(screen.getByRole("radio", { name: "Bên thuê" }));
    await waitFor(() => expect(o("thue_nam_sinh").value).toBe("1990"));
    act(() => { suaBan("u1", "t1", (b) => ({ ...b, v: { ...b.v, dich_vu_khac: "Internet" } })); });
    await waitFor(() => expect(o("dich_vu_khac").value).toBe("Internet"));
  });

  it("bộ nhớ có hai năm sinh: ô năm sinh có lời nhắc nên không gập", async () => {
    nho = ["Người dùng sinh năm 1990", "Người dùng sinh năm 1991"];
    await mo("vay", { vai_tro: "ben_vay" });
    await waitFor(() => expect(the("vay_nam_sinh")?.textContent).toContain("hai năm sinh"));
    expect(the("cho_vay_nam_sinh")).toBeNull();
  });

  it("họ và tên cùng hàng với số căn cước khi năm sinh đang gập; ô lẻ thì giãn cả hàng", () => {
    const ben = MAU.vay.truong.filter((t) => t.ben === "ben_vay");
    expect([...caHang(ben.filter((t) => !gapDuoc(t)))]).toEqual(["vay_dia_chi"]);
    expect([...caHang(ben)]).toEqual(["vay_dien_thoai"]);
  });

  it("nút chọn là radio thật cùng một nhóm, để phím mũi tên của trình duyệt chạy", async () => {
    await mo("thue_nha");
    for (const id of ["vai_tro", "loai_nha", "dien_nuoc"]) {
      const r = [...the(id)!.querySelectorAll<HTMLInputElement>("input")];
      expect(r.length).toBeGreaterThan(1);
      expect(r.every((x) => x.type === "radio" && !!x.name && x.name === r[0].name && x.tabIndex === 0)).toBe(true);
    }
    expect(the("dien_nuoc")!.textContent).toContain("Lấy số trên đồng hồ");
  });
});
