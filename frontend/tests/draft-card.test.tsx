// @vitest-environment jsdom
/** Hành vi thẻ: bàn phím, tiến độ, nhãn nguồn, lỗi tại ô, đóng một cú bấm. */
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { DraftCardView, type DraftHandlers } from "@/components/chat/DraftCard";
import { catBan, docBan } from "@/lib/draft-form";
import type { DraftCard } from "@/lib/drafting";
import KHAI_BAO from "./fixtures/draft-vay.json";

const THE: DraftCard = { id: "t1", the: "dien", loai: "vay", ten: "hợp đồng vay tiền", trang_thai: "dang_dien", luot: 1 };
const xuLy = (): DraftHandlers => ({ uid: "u1", getToken: tok, busy: false, openId: "t1", onPatch: vi.fn(async () => true), onPick: vi.fn(), onClose: vi.fn(), onReplace: vi.fn() });
const tok = async () => "t";
const o = (id: string) => document.querySelector<HTMLInputElement>(`[data-truong="${id}"] input`)!;
let ma = 200;

beforeEach(() => {
  sessionStorage.clear(); ma = 200;
  Element.prototype.scrollIntoView = () => {};
  vi.stubGlobal("fetch", vi.fn(async (u: string) => (u.endsWith("/settings") ? new Response('{"mode":"no_sensitive"}')
    : u.startsWith("/api/memory") ? new Response(JSON.stringify({ memories: [{ fact: "Người dùng sinh năm 1990" }] })) : new Response(JSON.stringify(KHAI_BAO), { status: ma }))));
  catBan("u1", "t1", { v: {}, nguon: {}, vai_tro: null, goi_y: { so_tien: "50000000" } });
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe("thẻ điền", () => {
  it("vai trò trống thì bắt chọn; bấm tạo đưa tiêu điểm tới ô thiếu; Enter cũng tạo", async () => {
    render(<DraftCardView card={THE} content="" {...xuLy()} />);
    const tao = await screen.findByRole("button", { name: "Tạo văn bản" });
    expect(document.querySelectorAll('[data-truong="vai_tro"] input:checked').length).toBe(0);
    fireEvent.click(tao);
    expect(document.activeElement).toBe(screen.getByRole("radio", { name: "Bên cho vay" }));
    expect(screen.getByText("Bạn chọn giúp mình là bên nào.")).toBeTruthy();
    fireEvent.click(screen.getByRole("radio", { name: "Bên vay" }));
    fireEvent.submit(tao.closest("form")!);
    expect(document.activeElement).toBe(o("ngay_giao"));
    expect(o("ngay_giao").getAttribute("aria-invalid")).toBe("true");
    expect(document.getElementById(o("ngay_giao").getAttribute("aria-describedby")!.split(" ").at(-1)!)!.textContent).toBe("Mục này cần điền.");
  });

  it("đếm số mục còn thiếu, nhãn nguồn mất khi người dùng sửa, bộ nhớ vào đúng bên", async () => {
    render(<DraftCardView card={THE} content="" {...xuLy()} />);
    // vai trò, ngày giao, cách giao, thời hạn, có lãi, hai họ tên
    await waitFor(() => expect(screen.getAllByText("Còn 7 mục cần điền").length).toBe(2));
    expect(screen.getByText("Từ tin nhắn của bạn")).toBeTruthy();
    fireEvent.change(o("so_tien"), { target: { value: "50.000.0001" } });
    expect(o("so_tien").value).toBe("500.000.001");
    expect(screen.queryByText("Từ tin nhắn của bạn")).toBeNull();
    fireEvent.click(screen.getByRole("radio", { name: "Bên vay" }));
    expect([o("vay_nam_sinh").value, o("cho_vay_nam_sinh").value]).toEqual(["1990", ""]);
    expect(screen.getByText("Từ bộ nhớ")).toBeTruthy();
    expect(screen.getAllByText("Còn 6 mục cần điền").length).toBe(2);
  });

  it("lãi vượt trần báo ngay khi đang gõ, không đợi rời ô; mỗi lựa chọn nói rõ bên nào chịu", async () => {
    render(<DraftCardView card={THE} content="" {...xuLy()} />);
    fireEvent.click(await screen.findByRole("radio", { name: "Có tính lãi" }));
    fireEvent.change(o("lai_suat"), { target: { value: "36" } });
    expect(screen.getByRole("alert").textContent).toMatch(/36%\/năm vượt mức trần 20%\/năm \(Điều 468 khoản 1/);
    fireEvent.change(screen.getByRole("combobox", { name: "Lãi tính theo" }), { target: { value: "thang" } });
    fireEvent.change(o("lai_suat"), { target: { value: "1" } });
    expect(screen.queryByRole("alert")).toBeNull();
    expect(screen.getByText("Tức 12%/năm, 1%/tháng.")).toBeTruthy();
    const giaiThich = (id: string) => { const xs = document.querySelectorAll(`[data-truong="${id}"] input`); expect(xs.length).toBe(2); return xs; };
    for (const i of giaiThich("tra_truoc_han")) {
      const chu = document.getElementById(i.getAttribute("aria-describedby")!)!.textContent!;
      expect(chu).toMatch(/Bên vay/); expect(chu).toMatch(/Bên cho vay/);
    }
    fireEvent.click(screen.getByRole("radio", { name: "Không tính lãi" }));
    for (const i of giaiThich("lai_cham_tra")) expect(document.getElementById(i.getAttribute("aria-describedby")!)!.textContent).toMatch(/Bên (cho )?vay .*(phải trả thêm|không được nhận)/);
  });

  it("đóng bằng một cú bấm, kể cả đã nhập; hoàn tác lấy lại; tải lại thì không còn", async () => {
    const h = xuLy();
    const { rerender } = render(<DraftCardView card={THE} content="" {...h} />);
    await screen.findByRole("button", { name: "Tạo văn bản" });
    fireEvent.change(o("vay_ho_ten"), { target: { value: "Lê Văn Cam" } });
    fireEvent.click(screen.getByRole("button", { name: "Đóng thẻ" }));
    expect(h.onPatch).toHaveBeenCalledExactlyOnceWith("t1", { trang_thai: "huy" });
    rerender(<DraftCardView card={{ ...THE, trang_thai: "huy" }} content="" {...h} openId={null} />);
    await waitFor(() => expect(docBan("u1", "t1")).toBeNull());
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Hoàn tác" }));
    fireEvent.click(screen.getByRole("button", { name: "Hoàn tác" }));
    rerender(<DraftCardView card={THE} content="" {...h} />);
    await waitFor(() => expect(o("vay_ho_ten").value).toBe("Lê Văn Cam"));
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Đóng thẻ" }));
  });

  it("mở lại mà bản nháp không còn thì nói rõ; loại chưa có mẫu thì nói rõ và vẫn đóng được", async () => {
    sessionStorage.clear();
    const { unmount } = render(<DraftCardView card={THE} content="" {...xuLy()} />);
    expect(await screen.findByText(/Phần bạn đã điền trước đây không còn/)).toBeTruthy();
    unmount(); ma = 404;
    render(<DraftCardView card={THE} content="" {...xuLy()} />);
    expect(await screen.findByText("Mình chưa soạn được loại văn bản này.")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Đóng thẻ" })).toBeTruthy();
  });

  it("câu làm rõ: bấm một nút, đã chọn thì khoá; hỏi trước khi bỏ bản đang điền", () => {
    const h = xuLy(), hoi: DraftCard = { ...THE, id: "q", the: "lam_ro", lua_chon: [{ nhan: "Chưa, sắp đưa tiền", loai: "vay" }, { nhan: "Rồi, đã đưa tiền", loai: "xac_nhan_no" }] };
    const { rerender } = render(<DraftCardView card={hoi} content={"Tiền đã đưa chưa?\n\n- …"} {...h} />);
    fireEvent.click(screen.getByRole("button", { name: "Rồi, đã đưa tiền" }));
    expect(h.onPick).toHaveBeenCalledWith("q", 1);
    rerender(<DraftCardView card={{ ...hoi, chon: 1 }} content="Tiền đã đưa chưa?" {...h} />);
    expect(screen.queryAllByRole("button")).toEqual([]);
    rerender(<DraftCardView card={{ ...THE, id: "t2", cho: "bo_ban_cu" }} content="" {...h} />);
    expect(document.querySelector("input")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Giữ lại" }));
    expect(h.onReplace).toHaveBeenCalledWith("t2", false);
  });
});
