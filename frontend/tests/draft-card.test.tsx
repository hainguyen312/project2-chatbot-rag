// @vitest-environment jsdom
/** Hành vi thẻ: bàn phím, tiến độ, nhãn nguồn, lỗi tại ô, đóng một cú bấm. */
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { DraftCardView, type DraftHandlers } from "@/components/chat/DraftCard";
import { docVanBan } from "@/lib/draft-doc";
import { catBan, daNhap, docBan } from "@/lib/draft-form";
import type { DraftCard } from "@/lib/drafting";
import KHAI_BAO from "./fixtures/draft-vay.json";

const THE: DraftCard = { id: "t1", the: "dien", loai: "vay", ten: "hợp đồng vay tiền", trang_thai: "dang_dien", luot: 1 };
const xuLy = (): DraftHandlers => ({ uid: "u1", chatId: "c1", getToken: tok, busy: false, openId: "t1", onPatch: vi.fn(async () => true), onCreated: vi.fn(async () => true), onPick: vi.fn(), onClose: vi.fn(), onReplace: vi.fn() });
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
  it("mẫu chủ dự án đã duyệt: thẻ ghi thử nghiệm, không còn ghi nháp", async () => {
    render(<DraftCardView card={THE} content="" {...xuLy()} />);
    expect(await screen.findByText("Mẫu thử nghiệm, chưa được người có chuyên môn luật duyệt.")).toBeTruthy();
    expect(document.body.textContent).not.toContain("Mẫu nháp");
  });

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
    expect(await screen.findByText("Còn 7 mục cần điền")).toBeTruthy();
    expect(screen.getByText("Từ tin nhắn của bạn")).toBeTruthy();
    fireEvent.change(o("so_tien"), { target: { value: "50.000.0001" } });
    expect(o("so_tien").value).toBe("500.000.001");
    expect(screen.queryByText("Từ tin nhắn của bạn")).toBeNull();
    fireEvent.click(screen.getByRole("radio", { name: "Bên vay" }));
    expect([o("vay_nam_sinh").value, o("cho_vay_nam_sinh")]).toEqual(["1990", null]);      // ô còn trống thì gập
    expect(screen.getByText("Từ bộ nhớ")).toBeTruthy();
    expect(screen.getByText("Còn 6 mục cần điền")).toBeTruthy();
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

  it("ô ngày: chữ dd/mm/yyyy, lịch chọn ra cũng hiện dd/mm/yyyy; bàn phím mở được lịch", async () => {
    render(<DraftCardView card={THE} content="" {...xuLy()} />);
    await screen.findByRole("button", { name: "Tạo văn bản" });
    expect([o("ngay_giao").type, o("ngay_giao").placeholder]).toEqual(["text", "dd/mm/yyyy"]);
    const lich = document.querySelector<HTMLInputElement>('[data-truong="ngay_giao"] input[type=date]')!;
    lich.showPicker = vi.fn();
    fireEvent.click(screen.getByRole("button", { name: "Chọn ngày giao tiền trên lịch" }));
    expect(lich.showPicker).toHaveBeenCalledOnce();
    fireEvent.change(lich, { target: { value: "2027-01-05" } });
    expect(o("ngay_giao").value).toBe("05/01/2027");
    fireEvent.change(o("ngay_giao"), { target: { value: "7/2/2027" } });
    fireEvent.blur(o("ngay_giao"));
    expect([o("ngay_giao").value, lich.value]).toEqual(["07/02/2027", "2027-02-07"]);
  });

  const DU = { ngay_giao: "05/01/2027", hinh_thuc_giao: "tien_mat", thoi_han_kieu: "theo_thang", thoi_han_thang: "6", cach_tra: "mot_lan", co_lai: "khong", lai_cham_tra: "theo_luat",
    so_tien: "60.000.000", cho_vay_ho_ten: "Trần Thị Bưởi", vay_ho_ten: "Lê Văn Cam" };
  it("tạo, sửa từ bản 1, cập nhật: thêm bản mới, bản cũ nguyên; không đổi gì thì không thêm", async () => {
    catBan("u1", "t1", { v: DU, nguon: {}, vai_tro: "ben_vay" });
    const h = xuLy();
    const { rerender } = render(<DraftCardView key="0" card={THE} content="" {...h} />);
    fireEvent.click(await screen.findByRole("button", { name: "Tạo văn bản" }));
    await waitFor(() => expect(docBan("u1", "t1")).toBeNull());
    expect(h.onCreated).toHaveBeenCalledExactlyOnceWith("t1");             // chỉ mã thẻ, không có giá trị
    const mot = docVanBan("u1", "t1")!.ban[0];
    catBan("u1", "t1", { v: mot.v, nguon: mot.nguon, vai_tro: mot.vai_tro, tu_ban: 1 });
    rerender(<DraftCardView key="1" card={{ ...THE, sua: 1 }} content="" {...h} />);
    const nut = await screen.findByRole("button", { name: "Cập nhật" });
    expect(screen.getByText(/Đang sửa từ Bản 1/)).toBeTruthy();
    fireEvent.click(nut);
    expect(await screen.findByText(/chưa đổi gì so với Bản 1/)).toBeTruthy();
    fireEvent.change(o("so_tien"), { target: { value: "70000000" } });
    fireEvent.click(nut);
    await waitFor(() => expect(docVanBan("u1", "t1")!.ban.map((b) => b.so)).toEqual([1, 2]));
    expect(docVanBan("u1", "t1")!.ban[0]).toEqual(mot);
    expect(JSON.stringify(docVanBan("u1", "t1")!.ban[1].khoi)).toContain("Bảy mươi triệu đồng");
  });

  it("chat chưa lưu được hoặc trình duyệt hết chỗ: báo rõ, giữ phần đã điền, không để lại phiên bản", async () => {
    catBan("u1", "t1", { v: DU, nguon: {}, vai_tro: "ben_vay" });
    const h = { ...xuLy(), onCreated: vi.fn(async () => false) };
    render(<DraftCardView card={THE} content="" {...h} />);
    fireEvent.click(await screen.findByRole("button", { name: "Tạo văn bản" }));
    expect(await screen.findByText(/Chưa tạo được văn bản/)).toBeTruthy();
    expect([docVanBan("u1", "t1"), daNhap("u1", "t1")]).toEqual([null, true]);
    const cat = Storage.prototype.setItem;
    Storage.prototype.setItem = function (k, v) { if (k.startsWith("draft-doc:")) throw new Error("đầy"); cat.call(this, k, v); };
    try {
      fireEvent.click(screen.getByRole("button", { name: "Tạo văn bản" }));
      expect(await screen.findByText(/không còn chỗ/)).toBeTruthy();
      expect(h.onCreated).toHaveBeenCalledOnce();
    } finally { Storage.prototype.setItem = cat; }
  });

  it("mẫu đổi từ lúc tạo: nói rõ và nêu tên mục không còn; đóng thẻ sửa thì văn bản vẫn còn", async () => {
    const { themBan } = await import("@/lib/draft-doc");
    themBan("u1", { id: "t1", loai: "vay", ten: "hợp đồng vay tiền" }, { phien_ban_mau: 0, khoi: [], v: DU, nguon: {}, vai_tro: "ben_vay", nhan: { so_tien: "Số tiền vay", cu: "Người làm chứng" } });
    catBan("u1", "t1", { v: DU, nguon: {}, vai_tro: "ben_vay", tu_ban: 1 });
    const h = xuLy();
    render(<DraftCardView card={{ ...THE, sua: 1 }} content="" {...h} />);
    expect(await screen.findByText(/Mẫu mới không còn mục: Người làm chứng\./)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Đóng thẻ" }));
    expect(h.onPatch).toHaveBeenCalledWith("t1", { trang_thai: "da_tao" });
    expect(docVanBan("u1", "t1")!.ban.length).toBe(1);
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
