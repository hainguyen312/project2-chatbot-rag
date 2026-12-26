// @vitest-environment jsdom
/** Lịch chọn ngày của thẻ điền: lưới ngày, bàn phím, ngày không nhận, đóng và trả tiêu điểm. */
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { LichChonNgay } from "@/components/chat/LichChonNgay";
import { gioiHanNgay, kiem, vietNgay, type GioiHan, type MauVanBan } from "@/lib/draft-form";
import { MAU } from "./may-chat";
import { MAU_MOI } from "./mau-moi";

beforeEach(() => { vi.useFakeTimers({ toFake: ["Date"], now: new Date("2026-12-26T09:00:00") }); });
afterEach(() => { cleanup(); vi.useRealTimers(); });
function mo(iso = "", gioiHan: GioiHan = {}) {
  const onChon = vi.fn(), ngoai = vi.fn();
  render(<div onKeyDown={ngoai}><LichChonNgay ten="Ngày ký" iso={iso} gioiHan={gioiHan} onChon={onChon} /></div>);
  fireEvent.click(nutMo());
  return { onChon, ngoai };
}
const nutMo = () => screen.getByRole("button", { name: "Chọn ngày ký trên lịch" });
const hop = () => screen.queryByRole("dialog", { name: "Chọn ngày ký trên lịch" });
const dang = () => (document.activeElement as HTMLElement).dataset.ngay;
const phim = (key: string, them = {}) => fireEvent.keyDown(document.activeElement!, { key, ...them });

describe("lịch chọn ngày", () => {
  it("ô trống thì mở ở hôm nay, tuần bắt đầu từ thứ Hai, mỗi ngày đứng đúng cột", () => {
    mo();
    expect(dang()).toBe("2026-12-26");
    expect(screen.getAllByRole("columnheader").map((c) => c.textContent)).toEqual(["T2", "T3", "T4", "T5", "T6", "T7", "CN"]);
    const nut = [...hop()!.querySelectorAll<HTMLElement>("[data-ngay]")];
    expect(nut.length).toBe(31);
    for (const b of nut) expect((b.closest("td")!.cellIndex + 1) % 7, b.dataset.ngay).toBe(new Date(b.dataset.ngay!).getUTCDay());
    expect(screen.getByRole("button", { name: "Thứ Bảy, 26/12/2026, hôm nay" }).getAttribute("aria-current")).toBe("date");
  });

  it("bàn phím: mũi tên, Home, End, PageUp, PageDown, qua tháng và năm nhuận", () => {
    mo("2027-01-31");
    const di: [string, object, string][] = [["PageDown", {}, "2027-02-28"], ["ArrowRight", {}, "2027-03-01"], ["ArrowUp", {}, "2027-02-22"], ["End", {}, "2027-02-28"], ["Home", {}, "2027-02-22"],
      ["PageDown", { shiftKey: true }, "2028-02-22"], ["ArrowDown", {}, "2028-02-29"], ["PageUp", { shiftKey: true }, "2027-02-28"], ["ArrowLeft", {}, "2027-02-27"], ["PageUp", {}, "2027-01-27"]];
    for (const [k, them, ra] of di) { phim(k, them); expect(dang(), k).toBe(ra); }
  });

  it("chọn ngày thì điền, đóng và trả tiêu điểm; Esc đóng mà không báo ra ngoài; bấm ra ngoài thì đóng", () => {
    const { onChon, ngoai } = mo("2027-01-05");
    expect(document.querySelector("td[aria-selected=true]")!.textContent).toBe("5");
    phim("Escape");
    expect([hop(), document.activeElement, ngoai.mock.calls.length, onChon.mock.calls.length]).toEqual([null, nutMo(), 0, 0]);
    fireEvent.click(nutMo()); fireEvent.click(document.activeElement!);
    expect(onChon).toHaveBeenCalledExactlyOnceWith("2027-01-05");
    expect([hop(), document.activeElement]).toEqual([null, nutMo()]);
    fireEvent.click(nutMo()); fireEvent.pointerDown(document.body);
    expect(hop()).toBeNull();
  });

  it("Tab đi vòng trong lịch", () => {
    mo("2027-01-05");
    const xs = within(hop()!).getAllByRole("button").filter((b) => b.tabIndex === 0);
    xs.at(-1)!.focus(); phim("Tab"); expect(document.activeElement).toBe(xs[0]);
    phim("Tab", { shiftKey: true }); expect(document.activeElement).toBe(xs.at(-1));
  });

  it("đổi nhanh tháng, năm; Hôm nay; Xoá", () => {
    const { onChon } = mo("2027-01-31");
    fireEvent.click(screen.getByRole("button", { name: "Tháng 1 năm 2027, đổi tháng" }));
    fireEvent.click(screen.getByRole("button", { name: "Năm sau" }));
    fireEvent.click(screen.getByRole("button", { name: "Tháng 2" }));
    expect(dang()).toBe("2028-02-29");
    fireEvent.click(screen.getByRole("button", { name: "Tháng sau" }));
    expect(screen.getByRole("grid", { name: "Tháng 3 năm 2028" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Hôm nay" }));
    fireEvent.click(nutMo()); fireEvent.click(screen.getByRole("button", { name: "Xoá" }));
    expect(onChon.mock.calls).toEqual([["2026-12-26"], [""]]);
  });

  it("ngày mẫu không nhận thì không chọn được, và ghi rõ khoảng nhận", () => {
    const { onChon } = mo("", { tu: "2027-01-10", den: "2027-02-10" });
    expect(dang()).toBe("2027-01-10");
    expect(hop()!.textContent).toContain("Từ 10/01/2027 đến 10/02/2027");
    const chin = screen.getByRole("button", { name: "Thứ Bảy, 09/01/2027" });
    expect(chin.getAttribute("aria-disabled")).toBe("true");
    fireEvent.click(chin); expect(onChon).not.toHaveBeenCalled();
    expect(screen.getByRole<HTMLButtonElement>("button", { name: "Hôm nay" }).disabled).toBe(true);
    fireEvent.click(screen.getByRole("button", { name: /đổi tháng/ }));
    expect(screen.getByRole<HTMLButtonElement>("button", { name: "Tháng 3" }).disabled).toBe(true);
  });

  it("khoảng của lịch khớp phần kiểm ô, ở mọi ô ngày của 8 mẫu", () => {
    const nay = "2026-12-26", ds: MauVanBan[] = [...Object.values(MAU), ...Object.values(MAU_MOI).map((m) => m.mau)];
    let n = 0;
    for (const mau of ds) for (const t of mau.truong.filter((o) => o.kieu === "ngay")) {
      const goc = { ...t, khi: undefined, bat_buoc: false }, moc = mau.truong.find((o) => o.id === t.sau_ngay);
      const m = { ...mau, truong: [...(moc ? [{ ...moc, khi: undefined }] : []), goc] }, x: Record<string, string> = moc ? { [moc.id]: "2026-12-20" } : {};
      const { tu, den } = gioiHanNgay(t, x, nay);
      for (let i = -800; i <= 800; i++) {
        const s = new Date(Date.parse(nay) + i * 864e5).toISOString().slice(0, 10), v = { ...(moc ? { [moc.id]: "20/12/2026" } : {}), [t.id]: vietNgay(s) };
        const loi = t.id in kiem(m, { v, nguon: {}, vai_tro: null }, nay).loi;
        if (loi === ((!tu || s >= tu) && (!den || s <= den))) throw new Error(`${mau.ma} ${t.id} ${s}`);
      }
      n++;
    }
    expect(n).toBe(25);
  });
});
