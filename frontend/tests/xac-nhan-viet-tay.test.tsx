// @vitest-environment jsdom
/** Màn xác nhận chữ viết tay dùng chung (components/shared/XacNhanVietTay.tsx): điền sẵn, xác nhận từng ô, bàn phím, hết hạn. */
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { RegionsCard } from "@/components/review/RegionsCard";
import { XacNhanVietTay } from "@/components/shared/XacNhanVietTay";
import type { GoiY, PrepareCoVung, VungXacNhan } from "@/lib/handwriting";

const D = "0123456789abcdef0123456789abcdef", D2 = "f".repeat(32);
const V = (id: number, nhan: string, them: Partial<VungXacNhan> = {}): VungXacNhan => ({ id, trang: 0, loai: "fill", trang_thai: "chua_xac_nhan", start: 0, end: 1, chu_ocr: "", nhan, ...them });
const G = (s: string, doc_kem = false): GoiY => ({ chu_may_doc: s, o_so: /\d/.test(s), dien_san: s, doc_kem });
const VUNG = [V(1, "Họ và tên"), V(2, "Mã số thuế"), V(3, "Thuế GTGT")];
const prep = (vung = VUNG, them: Partial<PrepareCoVung> = {}) => ({ draft_id: D, het_han_sau_giay: 1800, anh_xa: {}, warnings: [], vung_can_xac_nhan: vung, goi_y_chu: true, ...them }) as unknown as PrepareCoVung;

let goiY: () => Promise<Response>, gui: { vung: { id: number; trang_thai: string; chu?: string }[] }[], traGui: () => Response;
beforeEach(() => {
  goiY = async () => Response.json({ goi_y: { 1: G("Lê Văn Gạo"), 2: G("41594710", true), 3: null } });
  gui = []; traGui = () => Response.json({ ...prep(), draft_id: D2 });
  vi.stubGlobal("fetch", vi.fn(async (u: string, i?: RequestInit) => {
    if (u.endsWith("/suggestions")) return goiY();
    if (u.endsWith("/regions")) { gui.push(JSON.parse(String(i?.body))); return traGui(); }
    return new Response("jpg", { headers: { "content-type": "image/jpeg" } });
  }));
  let n = 0;
  URL.createObjectURL = vi.fn(() => `blob:${++n}`); URL.revokeObjectURL = vi.fn();
});
afterEach(() => { cleanup(); vi.useRealTimers(); vi.unstubAllGlobals(); });

const token = async () => "t";
const dung = (p = prep(), them: { onApplied?: (n: PrepareCoVung) => void; onChoLuu?: (n: number) => void } = {}) =>
  render(<XacNhanVietTay prep={p} busy={false} getToken={token} onApplied={them.onApplied ?? (() => {})} onChoLuu={them.onChoLuu} cauConLai="Chỗ chưa xác nhận để trống." />);
const o = (ten: string) => screen.getByRole("textbox", { name: new RegExp(`^${ten}`) }) as HTMLInputElement;
const the = (ten: string) => within(o(ten).closest("li")!);
const nut = (ten: RegExp) => screen.getByRole("button", { name: ten }) as HTMLButtonElement;
const doc = () => waitFor(() => expect(o("Họ và tên").value).toBe("Lê Văn Gạo"));

describe("điền sẵn", () => {
  it("điền chữ và số máy đọc, ghi rõ là máy đọc; đọc kém thêm Dễ sai; đọc rỗng thì trống", async () => {
    dung(); await doc();
    expect(o("Mã số thuế").value).toBe("41594710"); expect(o("Thuế GTGT").value).toBe("");
    expect(the("Họ và tên").getByText("Máy đọc, chưa xác nhận")).toBeTruthy(); expect(the("Họ và tên").queryByText("Dễ sai")).toBeNull();
    expect(the("Mã số thuế").getByText("Dễ sai")).toBeTruthy(); expect(the("Thuế GTGT").queryByText(/Máy đọc/)).toBeNull();
    expect(screen.getByText("Đã xác nhận 0/3")).toBeTruthy();
    expect(nut(/^Lưu/).disabled).toBe(true); expect(gui).toEqual([]);                      // điền sẵn không phải xác nhận
  });
  it("đang chờ thì ghi Đang đọc..., đọc xong không ghi đè chữ đã gõ hay đã xoá", async () => {
    let tra!: (r: Response) => void; goiY = () => new Promise((r) => { tra = r; });
    dung(); await waitFor(() => expect(screen.getAllByText("Đang đọc...").length).toBe(3));
    fireEvent.change(o("Họ và tên"), { target: { value: "Trần Thị Bình" } });
    fireEvent.change(o("Mã số thuế"), { target: { value: "1" } }); fireEvent.change(o("Mã số thuế"), { target: { value: "" } });
    await waitFor(() => expect(tra).toBeTruthy());
    await act(async () => tra(Response.json({ goi_y: { 1: G("Lê Văn Gạo"), 2: G("41594710"), 3: G("10%") } })));
    await waitFor(() => expect(o("Thuế GTGT").value).toBe("10%"));
    expect(o("Họ và tên").value).toBe("Trần Thị Bình"); expect(o("Mã số thuế").value).toBe(""); expect(screen.queryByText("Đang đọc...")).toBeNull();
  });
  it.each([["cờ tắt", prep(VUNG, { goi_y_chu: false }), null], ["máy chủ lỗi", prep(), () => Promise.resolve(new Response("x", { status: 500 }))], ["mất mạng", prep(), () => Promise.reject(new Error("x"))]])(
    "%s: ô trống, không báo lỗi", async (_t, p, f) => {
      if (f) goiY = f;
      dung(p); await waitFor(() => expect(screen.getAllByRole("img").length).toBe(3)); await waitFor(() => expect(screen.queryByText("Đang đọc...")).toBeNull());
      for (const x of screen.getAllByRole("textbox")) expect((x as HTMLInputElement).value).toBe("");
      expect(screen.queryByRole("alert")).toBeNull(); expect(document.body.textContent).not.toContain("Máy đọc");
    });
});

describe("xác nhận", () => {
  it("chỉ ô đã bấm được gửi đi; không có nút xác nhận tất cả", async () => {
    const cho = vi.fn(), ap = vi.fn(); dung(prep(), { onChoLuu: cho, onApplied: ap }); await doc();
    expect(screen.queryByRole("button", { name: /tất cả/i })).toBeNull();
    fireEvent.click(nut(/^Đúng: Họ và tên/), { detail: 1 }); fireEvent.click(nut(/^Không đọc được: Thuế GTGT/), { detail: 1 });
    expect(screen.getByText("Đã xác nhận 2/3 (1 chỗ không đọc được)")).toBeTruthy(); expect(cho).toHaveBeenLastCalledWith(2);
    fireEvent.click(nut(/^Lưu 2 chỗ/)); await waitFor(() => expect(ap).toHaveBeenCalled());
    expect(gui).toEqual([{ vung: [{ id: 1, trang_thai: "sua", chu: "Lê Văn Gạo" }, { id: 3, trang_thai: "bo_qua" }] }]);
  });
  it("sửa sau khi xác nhận thì phải xác nhận lại", async () => {
    dung(); await doc(); fireEvent.click(nut(/^Đúng: Họ và tên/)); expect(screen.getByText("Đã xác nhận 1/3")).toBeTruthy();
    fireEvent.change(o("Họ và tên"), { target: { value: "Lê Văn Gao" } });
    expect(screen.getByText("Đã xác nhận 0/3")).toBeTruthy(); expect(nut(/^Lưu/).disabled).toBe(true); expect(nut(/^Xác nhận: Họ và tên/)).toBeTruthy();
  });
  it("Enter xác nhận rồi sang ô chưa xác nhận kế tiếp, hết thì tới nút Lưu; bộ gõ đang chốt chữ thì chưa", async () => {
    dung(); await doc(); const a = o("Họ và tên"); a.focus();
    fireEvent.keyDown(a, { key: "Enter", isComposing: true }); expect(screen.getByText("Đã xác nhận 0/3")).toBeTruthy();
    fireEvent.keyDown(a, { key: "Enter" }); await waitFor(() => expect(document.activeElement).toBe(o("Mã số thuế")));
    fireEvent.keyDown(o("Mã số thuế"), { key: "Enter" }); await waitFor(() => expect(document.activeElement).toBe(o("Thuế GTGT")));
    fireEvent.keyDown(o("Thuế GTGT"), { key: "Enter" }); expect(screen.getByText("Đã xác nhận 2/3")).toBeTruthy();            // ô trống: không nhận
    fireEvent.click(nut(/^Không đọc được: Thuế GTGT/), { detail: 0 });                                                        // bấm bằng bàn phím
    await waitFor(() => expect(document.activeElement).toBe(nut(/^Lưu 3 chỗ/)));
  });
  it("lưu một phần: giữ chữ đang gõ dở ở ô khác, không tải lại ảnh", async () => {
    traGui = () => Response.json(prep([{ ...VUNG[0], trang_thai: "sua", chu: "Lê Văn Gạo" }, VUNG[1], VUNG[2]], { draft_id: D2 }));
    const ve = (p: PrepareCoVung) => <XacNhanVietTay prep={p} busy={false} getToken={token} onApplied={(n) => r.rerender(ve(n))} cauConLai="" />;
    const r = render(ve(prep())); await doc(); await waitFor(() => expect(screen.getAllByRole("img").length).toBe(3));
    const anh = () => vi.mocked(fetch).mock.calls.filter(([u]) => /regions\/\d+$/.test(String(u))).length, truoc = anh();
    fireEvent.change(o("Thuế GTGT"), { target: { value: "8" } }); fireEvent.click(nut(/^Đúng: Họ và tên/)); fireEvent.click(nut(/^Lưu 1 chỗ/));
    await waitFor(() => expect(screen.getByText("Đã xác nhận 1/3")).toBeTruthy());
    expect(o("Họ và tên").value).toBe("Lê Văn Gạo"); expect(o("Thuế GTGT").value).toBe("8"); expect(anh()).toBe(truoc);
  });
  it("file khác: không giữ chữ gõ của file cũ", async () => {
    const ve = (p: PrepareCoVung) => <XacNhanVietTay prep={p} busy={false} getToken={token} onApplied={() => {}} cauConLai="" />;
    const r = render(ve(prep())); await doc(); fireEvent.change(o("Thuế GTGT"), { target: { value: "8" } });
    r.rerender(ve(prep([...VUNG], { draft_id: D2 }))); await waitFor(() => expect(o("Thuế GTGT").value).toBe(""));
  });
});

describe("cảnh báo, ảnh, hết hạn", () => {
  it("cảnh báo ngay tại ô, gắn vào ô cho trình đọc màn hình, không tự sửa và không chặn", async () => {
    dung(); await doc(); const x = o("Mã số thuế"), c = the("Mã số thuế").getByText(/ở đây có 8/).closest("p")!;
    expect(x.getAttribute("aria-describedby")!.split(" ")).toContain(c.id); expect(x.value).toBe("41594710"); expect(nut(/^Đúng: Mã số thuế/).disabled).toBe(false);
  });
  it("ảnh vừa bề ngang khung, bấm vào thì phóng to, Esc đóng", async () => {
    dung(); await doc(); const a = screen.getByRole("img", { name: "Ảnh chữ viết tay: Họ và tên" });
    expect(a.className).toContain("max-w-full"); expect(a.className).not.toContain("max-w-none"); expect(a.parentElement!.className).not.toContain("overflow-x");
    fireEvent.click(nut(/^Phóng to ảnh: Họ và tên/)); const h = screen.getByRole("dialog", { name: "Họ và tên" });
    expect(within(h).getByRole("img", { name: "Ảnh phóng to: Họ và tên" })).toBeTruthy();
    fireEvent.keyDown(h, { key: "Escape" }); expect(screen.queryByRole("dialog")).toBeNull();
  });
  it("bản nháp hết hạn giữa chừng: báo gửi lại file và khoá ô", async () => {
    traGui = () => new Response(JSON.stringify({ detail: "Bản nháp đã hết hạn lưu tạm (30 phút). Bạn gửi lại file nhé." }), { status: 400 });
    dung(); await doc(); fireEvent.click(nut(/^Đúng: Họ và tên/)); fireEvent.click(nut(/^Lưu 1 chỗ/));
    expect((await screen.findByRole("alert")).textContent).toContain("gửi lại file"); expect(o("Họ và tên").disabled).toBe(true);
  });
  it("để màn mở quá 30 phút: tự báo hết hạn", async () => {
    vi.useFakeTimers(); dung(prep(VUNG, { goi_y_chu: false }));
    await act(async () => { await vi.advanceTimersByTimeAsync(1799_000); }); expect(screen.queryByRole("alert")).toBeNull();
    await act(async () => { await vi.advanceTimersByTimeAsync(2_000); }); expect(screen.getByRole("alert").textContent).toContain("gửi lại file");
  });
  it("thẻ rà soát dùng cùng thành phần; thu gọn rồi mở lại vẫn còn chữ gõ dở", async () => {
    render(<RegionsCard prep={prep()} busy={false} getToken={token} onApplied={() => {}} />); await doc();
    expect(document.body.textContent).toContain("không được dùng để kết luận khi rà soát");
    fireEvent.change(o("Thuế GTGT"), { target: { value: "8%" } }); fireEvent.click(nut(/^Thu gọn/)); fireEvent.click(nut(/^Mở/)); expect(o("Thuế GTGT").value).toBe("8%");
  });
});
