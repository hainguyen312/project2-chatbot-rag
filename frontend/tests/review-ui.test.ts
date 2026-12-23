/** Bước 10: nhóm theo tầng, chia đoạn tô sáng, "đã kiểm tra những gì" (lib/review-ui.ts). */
import { describe, expect, it } from "vitest";

import { chiaDoan, daKiemTra, type KetQuaUi, nhomPhatHien, vungTo } from "@/lib/review-ui";
import { unmaskText } from "@/lib/review-v2";

const base: KetQuaUi = { canh_bao: [], can_xem_lai: [], thieu_sot: [] };

describe("nhomPhatHien", () => {
  it("chia trái luật / bất lợi / xem lại; lịch sử cũ không có danh_muc thì giữ thieu_sot", () => {
    const g = nhomPhatHien({
      ...base,
      canh_bao: [{ danh_gia: "rui_ro" }, { danh_gia: "vi_pham" }, { danh_gia: "rui_ro" }],
      can_xem_lai: [{}, {}],
      thieu_sot: ["Thiếu điều khoản phạt"],
    });
    expect(g).toEqual({ trai_luat: [1], bat_loi: [0, 2], xem_lai: [0, 1], danh_muc: [], thieu_sot: ["Thiếu điều khoản phạt"] });
  });

  it("tầng danh mục chạy được → dùng phát hiện có cấu trúc, không lặp chuỗi thieu_sot", () => {
    const g = nhomPhatHien({
      ...base, thieu_sot: ["chuỗi suy ra từ danh mục"],
      danh_muc: { trang_thai: "ok", da_kiem_tra: [], phat_hien: [{ danh_gia: "thieu", ten_muc: "Phạt vi phạm" }] },
    });
    expect(g.danh_muc).toEqual([0]);
    expect(g.thieu_sot).toEqual([]);
  });

  it("tầng danh mục lỗi → quay về thieu_sot do AI liệt kê", () => {
    const g = nhomPhatHien({ ...base, thieu_sot: ["x"], danh_muc: { trang_thai: "loi", da_kiem_tra: [], phat_hien: [] } });
    expect(g.danh_muc).toEqual([]);
    expect(g.thieu_sot).toEqual(["x"]);
  });
});

describe("vungTo", () => {
  it("bỏ vị trí thiếu, sai kiểu, rỗng; cắt vào độ dài văn bản", () => {
    const v = vungTo({
      ...base,
      canh_bao: [
        { danh_gia: "vi_pham", vi_tri: { start: 2, end: 5 } },
        { danh_gia: "rui_ro" },
        { danh_gia: "rui_ro", vi_tri: { start: 7, end: 7 } },
        { danh_gia: "rui_ro", vi_tri: { start: 8, end: 999 } },
      ],
      can_xem_lai: [{ vi_tri: { start: null, end: null } }, { vi_tri: { start: 1.5, end: 3 } }],
    }, 10);
    expect(v).toEqual([
      { id: "cb-0", loai: "trai_luat", start: 2, end: 5 },
      { id: "cb-3", loai: "bat_loi", start: 8, end: 10 },
    ]);
  });
});

describe("chiaDoan", () => {
  it("ghép lại đúng văn bản, đoạn chồng lấn lấy mức nặng hơn", () => {
    const text = "0123456789";
    const d = chiaDoan(text, [
      { id: "xl-0", loai: "xem_lai", start: 1, end: 6 },
      { id: "cb-0", loai: "trai_luat", start: 4, end: 8 },
    ]);
    expect(d.map((x) => x.text).join("")).toBe(text);
    expect(d).toEqual([
      { text: "0", ids: [], loai: null },
      { text: "123", ids: ["xl-0"], loai: "xem_lai" },
      { text: "45", ids: ["xl-0", "cb-0"], loai: "trai_luat" },
      { text: "67", ids: ["cb-0"], loai: "trai_luat" },
      { text: "89", ids: [], loai: null },
    ]);
  });

  it("ranh giới giữa nhãn che được nới ra mép nhãn; thay nhãn theo từng đoạn vẫn ra giá trị thật", () => {
    const text = "Bên vay [CA_NHAN_1] chịu lãi 30%/năm.";
    const i = text.indexOf("[CA_NHAN_1]");
    const d = chiaDoan(text, [{ id: "cb-0", loai: "trai_luat", start: i + 3, end: text.length }]);
    expect(d[1].text.startsWith("[CA_NHAN_1]")).toBe(true);
    const map = { "[CA_NHAN_1]": "Nguyễn Văn A" };
    expect(d.map((x) => unmaskText(x.text, map)).join("")).toBe("Bên vay Nguyễn Văn A chịu lãi 30%/năm.");
    const cuoi = chiaDoan(text, [{ id: "cb-0", loai: "bat_loi", start: 0, end: i + 4 }]);
    expect(cuoi[0].text).toBe("Bên vay [CA_NHAN_1]");
  });

  it("nội dung có thẻ HTML vẫn là chữ thường", () => {
    const d = chiaDoan("<img src=x onerror=alert(1)>", [{ id: "cb-0", loai: "bat_loi", start: 0, end: 5 }]);
    expect(d.map((x) => x.text).join("")).toBe("<img src=x onerror=alert(1)>");
  });

  it("văn bản rỗng → không đoạn nào", () => {
    expect(chiaDoan("", [])).toEqual([]);
  });
});

describe("daKiemTra", () => {
  it("v1 / lịch sử cũ → null", () => {
    expect(daKiemTra(base)).toBeNull();
  });

  it("gom tầng luật, danh mục, phạm vi tra cứu", () => {
    const k = daKiemTra({
      ...base,
      tang_luat: { da_kiem_tra: [
        { rule_id: "LAI_SUAT_VAY_TRAN", ten: "Lãi suất (Bộ luật Dân sự 2015, Điều 468 khoản 1)", ket_qua: "dat", gia_tri: 12, nguong: 20 },
        { rule_id: "X", ket_qua: "khong_ap_dung", ly_do: "bên cho vay là tổ chức tín dụng" },
      ] },
      danh_muc: { trang_thai: "ok", phat_hien: [], da_kiem_tra: [
        { id: "a", ten: "Thời hạn vay", ket_qua: "dat" }, { id: "b", ten: "Phạt vi phạm", ket_qua: "thieu" },
      ] },
      tra_cuu_pham_vi: { van_ban: ["BLDS 2015 — vay tài sản"], thieu_trong_kho: [{ ten: "Luật Nhà ở", ly_do: "kho chưa có" }] },
    });
    expect(k).toEqual({
      luat: [
        { ten: "Lãi suất (Bộ luật Dân sự 2015, Điều 468 khoản 1)", ket_qua: "Đạt mức luật định", chi_tiet: undefined },
        { ten: "X", ket_qua: "Không áp dụng cho hợp đồng này", chi_tiet: "bên cho vay là tổ chức tín dụng" },
      ],
      danh_muc: [{ ten: "Thời hạn vay", ket_qua: "Có" }, { ten: "Phạt vi phạm", ket_qua: "Thiếu" }],
      van_ban: ["BLDS 2015 — vay tài sản"],
      thieu_trong_kho: [{ ten: "Luật Nhà ở", ket_qua: "Chưa có trong kho", chi_tiet: "kho chưa có" }],
    });
  });
});

describe("render (bước 10: không render HTML từ nội dung)", () => {
  it("DocHighlight: thẻ HTML trong hợp đồng ra chữ thường, nhãn che được thay, chỗ tô có data-ids", async () => {
    const { createElement } = await import("react");
    const { renderToStaticMarkup } = await import("react-dom/server");
    const { DocHighlight } = await import("@/components/review/ReviewParts");
    const text = "Bên vay [CA_NHAN_1] chịu lãi 30%/năm.\n<img src=x onerror=alert(1)><b>đậm</b>";
    const s = text.indexOf("chịu");
    const html = renderToStaticMarkup(createElement(DocHighlight, {
      text, map: { "[CA_NHAN_1]": "Nguyễn Văn A" }, activeId: null, onPick: () => {},
      vung: [{ id: "cb-0", loai: "trai_luat", start: s, end: s + "chịu lãi 30%/năm.".length }],
    }));
    expect(html).not.toContain("<img");
    expect(html).not.toContain("<b>");
    expect(html).toContain("&lt;img src=x onerror=alert(1)&gt;&lt;b&gt;đậm&lt;/b&gt;");
    expect(html).toContain("Nguyễn Văn A");
    expect(html).not.toContain("[CA_NHAN_1]");
    expect(html).toMatch(/<mark data-ids="cb-0"[^>]*>chịu lãi 30%\/năm\.<\/mark>/);
  });

  it("DanhMucCard và DaKiemTraBlock hiện nội dung dạng chữ", async () => {
    const { createElement } = await import("react");
    const { renderToStaticMarkup } = await import("react-dom/server");
    const { DaKiemTraBlock, DanhMucCard } = await import("@/components/review/ReviewParts");
    const card = renderToStaticMarkup(createElement(DanhMucCard, {
      id: "dm-0", f: { danh_gia: "yeu", ten_muc: "Số tiền <i>vay</i>", dieu_khoan: "Điều 1", yeu_to_thieu: ["phương thức giao tiền"] },
    }));
    expect(card).toContain('id="the-dm-0"');
    expect(card).toContain("Số tiền &lt;i&gt;vay&lt;/i&gt; (Điều 1)");
    expect(card).toContain("Chưa có: phương thức giao tiền.");
    const kiem = renderToStaticMarkup(createElement(DaKiemTraBlock, {
      k: { luat: [{ ten: "Lãi suất", ket_qua: "Đạt mức luật định" }], danh_muc: [], van_ban: ["BLDS 2015"], thieu_trong_kho: [] },
    }));
    expect(kiem).toContain("Đã kiểm tra những gì");
    expect(kiem).toContain("Mức luật định (kiểm bằng code)");
    expect(kiem).not.toContain("Điều khoản nên có");
  });
});
