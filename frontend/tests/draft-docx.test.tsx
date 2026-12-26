// @vitest-environment jsdom
/** Bản xem trước và file Word cùng đọc một danh sách khối: so từng dòng chữ hai bên. */
import { cleanup, render } from "@testing-library/react";
import * as docx from "docx";
import { strFromU8, unzipSync } from "fflate";
import { afterEach, describe, expect, it } from "vitest";
import { KhoiView } from "@/components/chat/DraftDoc";
import { dungVanBan } from "@/lib/draft-build";
import { tenBan, tenFile } from "@/lib/draft-doc";
import { taiLieu } from "@/lib/draft-docx";
import { dung, hieuLuc, type GiaTri, type MauVanBan } from "@/lib/draft-form";
import KHAI_BAO_UQ from "./fixtures/draft-uy-quyen.json";
import KHAI_BAO from "./fixtures/draft-vay.json";
import KHAI_BAO_NO from "./fixtures/draft-xac-nhan-no.json";

const VAY = KHAI_BAO as unknown as MauVanBan;
const W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main";
const NEN: GiaTri = { so_tien: "61.234.567", ngay_giao: "04/01/2027", so_tai_khoan: "19031234567018", thoi_han_thang: "6", ngay_tra: "05/07/2027", lai_suat: "12,5", muc_dich: `sửa <b>nhà</b> & "mua" {so_tien}`,
  cho_vay_ho_ten: "Trần Thị Bưởi", vay_ho_ten: "Lê Văn Cam", vay_dia_chi: "số 5 ".repeat(30), ngay_ky: "02/01/2027" };

async function moWord(ks: ReturnType<typeof dungVanBan>) {
  const b64 = await docx.Packer.toBase64String(taiLieu(docx, ks, "hợp đồng vay tiền"));
  return unzipSync(Uint8Array.from(atob(b64), (c) => c.charCodeAt(0)));
}
function dongWord(xml: string): string[] {
  const d = new DOMParser().parseFromString(xml, "application/xml");
  expect(d.querySelector("parsererror")).toBeNull();
  return [...d.getElementsByTagNameNS(W, "p")].map((p) => [...p.getElementsByTagNameNS(W, "*")].map((e) => (e.localName === "t" ? e.textContent : e.localName === "br" ? "\n" : "")).join(""))
    .flatMap((s) => s.split("\n")).filter(Boolean);
}
const dongXem = (ks: ReturnType<typeof dungVanBan>) => {
  const { container } = render(<KhoiView khoi={ks} />);
  return [...container.querySelectorAll("[data-dong]")].flatMap((e) => e.textContent!.split("\n")).filter(Boolean);
};
afterEach(cleanup);

describe("xem trước và Word ra cùng nội dung", () => {
  it("mọi cách chọn trên thẻ, từng dòng giống nhau và đúng thứ tự", async () => {
    let xs: GiaTri[] = [NEN];
    for (const t of VAY.truong) if (t.kieu === "chon") xs = xs.flatMap((v) => (dung(t.khi, hieuLuc(VAY, v).x) ? t.lua_chon!.map((c) => ({ ...v, [t.id]: c.ma })) : [v]));
    expect(xs.length).toBe(40);
    for (const v of xs) {
      const ks = dungVanBan(VAY, v), z = await moWord(ks);
      const dau = Object.keys(z).filter((f) => /^word\/header\d*\.xml$/.test(f)).flatMap((f) => dongWord(strFromU8(z[f])));
      const xem = dongXem(ks);
      expect([...dau, ...dongWord(strFromU8(z["word/document.xml"]))]).toEqual(xem);
      expect(xem[0]).toBe("Mẫu thử nghiệm, chưa được người có chuyên môn luật duyệt");
      expect(xem.length).toBeGreaterThan(40);
      cleanup();
    }
  }, 30_000);

  it("giấy xác nhận nợ: mỗi cách trả và cách tính lãi, từng dòng giống nhau", async () => {
    const NO = KHAI_BAO_NO as unknown as MauVanBan;
    const nen: GiaTri = { ...NEN, ngay_nhan_tien: "04/01/2024", goc_ban_dau: "71.234.567", giay_cu: "hop_dong", ngay_giay_cu: "02/01/2024", tinh_trang: "qua_han", ngay_den_han_cu: "04/01/2025", lai_cu: "co", lai_con_no: "1.234.567",
      han_tra: "05/07/2027", ngay_ky_dau: "05/02/2027", so_ky: "6" };
    let xs: GiaTri[] = [nen];
    for (const t of NO.truong) if (t.kieu === "chon" && !nen[t.id]) xs = xs.flatMap((v) => (dung(t.khi, hieuLuc(NO, v).x) ? t.lua_chon!.map((c) => ({ ...v, [t.id]: c.ma })) : [v]));
    expect(xs.length).toBe(14);
    for (const v of xs) {
      const ks = dungVanBan(NO, v), z = await moWord(ks);
      const dau = Object.keys(z).filter((f) => /^word\/header\d*\.xml$/.test(f)).flatMap((f) => dongWord(strFromU8(z[f])));
      expect([...dau, ...dongWord(strFromU8(z["word/document.xml"]))]).toEqual(dongXem(ks));
      cleanup();
    }
  }, 30_000);

  const UQ = KHAI_BAO_UQ as unknown as MauVanBan;
  const NEN_UQ: GiaTri = { loai_viec: "nop_nhan", mo_ta_viec: "hồ sơ nhập học", noi_lam: "Trường Thử", thu_lao: "khong", thoi_han_kieu: "xong_viec", uy_quyen_lai: "khong", uq_ho_ten: "Nguyễn Văn An", duq_ho_ten: "Trần Thị Bưởi" };

  it.each(["mot", "hai"])("giấy uỷ quyền, %s người ký: từng dòng giống nhau; địa danh, ngày tháng canh phải ngay trên chỗ ký, cách một dòng, không chèn dấu cách", async (nguoi_ky) => {
    const ks = dungVanBan(UQ, { ...NEN_UQ, nguoi_ky }), z = await moWord(ks), xml = strFromU8(z["word/document.xml"]);
    const dau = Object.keys(z).filter((f) => /^word\/header\d*\.xml$/.test(f)).flatMap((f) => dongWord(strFromU8(z[f])));
    expect([...dau, ...dongWord(xml)]).toEqual(dongXem(ks));
    const p = xml.slice(0, xml.indexOf("<w:tbl>")).match(/<w:p>.*?<\/w:p>/g)!.at(-1)!;                     // không còn đoạn nào chen giữa dòng này và chỗ ký
    expect(p).toMatch(/<w:jc w:val="right"\/>/); expect(p).toMatch(/w:before="276"/);
    const chu = dongWord(`<w:p xmlns:w="${W}">${p.replace(/^<w:p>|<\/w:p>$/g, "")}</w:p>`);
    expect(chu).toEqual([UQ.van_ban.truoc_ky]);
    const xem = [...document.querySelectorAll("[data-dong]")].find((e) => e.textContent === UQ.van_ban.truoc_ky)!;
    expect(xem.className).toContain("text-right"); expect(xem.className).toContain("mt-[1.6em]");
  });

  it("hai người ký: tên hai bên cùng một hàng, cả khi một bên có thêm câu xác nhận; áp dụng cho mọi mẫu", async () => {
    const NO = KHAI_BAO_NO as unknown as MauVanBan;
    for (const [mau, v, ten] of [[UQ, { ...NEN_UQ, nguoi_ky: "hai" }, ["Nguyễn Văn An", "Trần Thị Bưởi"]], [VAY, NEN, ["Ông/Bà Trần Thị Bưởi", "Ông/Bà Lê Văn Cam"]], [NO, NEN, ["Ông/Bà Trần Thị Bưởi", "Ông/Bà Lê Văn Cam"]]] as [MauVanBan, GiaTri, string[]][]) {
      const ks = dungVanBan(mau, v), d = new DOMParser().parseFromString(strFromU8((await moWord(ks))["word/document.xml"]), "application/xml");
      const hang = [...d.getElementsByTagNameNS(W, "tr")].map((r) => [...r.getElementsByTagNameNS(W, "tc")].map((c) => c.textContent));
      expect(hang.length).toBe(2);
      expect(hang[1]).toEqual(ten);
      const { container } = render(<KhoiView khoi={ks} />), o = [...container.querySelector(".grid")!.children];
      expect(o.slice(2).map((e) => e.textContent)).toEqual(ten);                                          // lưới hai cột: hai ô cuối là một hàng
      cleanup();
    }
  });

  it("đoạn căn đều hai bên không có ngắt dòng bên trong (Word sẽ kéo giãn dòng ngắn)", async () => {
    const xml = strFromU8((await moWord(dungVanBan(VAY, { ...NEN, hinh_thuc_giao: "chuyen_khoan" })))["word/document.xml"]);
    const deu = xml.match(/<w:p>.*?<\/w:p>/g)!.filter((p) => p.includes('w:val="both"'));
    expect(deu.some((p) => p.includes("Số tài khoản"))).toBe(true);
    expect(deu.filter((p) => p.includes("<w:br"))).toEqual([]);
  });

  it("điều cuối đi cùng chỗ ký, trang ký không đứng một mình", async () => {
    const xml = strFromU8((await moWord(dungVanBan(VAY, NEN)))["word/document.xml"]);
    const ps = xml.slice(0, xml.indexOf("<w:tbl>")).match(/<w:p>.*?<\/w:p>/g)!, cuoi = ps.findIndex((p) => p.includes("Điều 9."));
    expect(cuoi).toBeGreaterThan(0);
    const giu = (p: string) => /<w:keepNext\/>/.test(p);
    expect(ps.slice(cuoi).every(giu)).toBe(true);
    expect(giu(ps[cuoi - 1])).toBe(false);
  });

  it("khổ A4, Times New Roman 13; thông tin file không có tên người", async () => {
    const z = await moWord(dungVanBan(VAY, NEN));
    const xml = strFromU8(z["word/document.xml"]), kieu = strFromU8(z["word/styles.xml"]);
    expect(xml).toMatch(/w:w="1190\d"/); expect(xml).toMatch(/w:h="1683\d"/);
    expect(kieu).toContain("Times New Roman"); expect(kieu).toContain('w:sz w:val="26"');
    for (const f of Object.keys(z).filter((x) => !/^word\/document\.xml$/.test(x))) for (const g of ["Bưởi", "Cam", "61.234.567"]) expect(strFromU8(z[f]).includes(g), `${g} trong ${f}`).toBe(false);
  });

  it("mẫu đã duyệt thì bỏ dòng mẫu nháp ở cả hai bên", async () => {
    const ks = dungVanBan({ ...VAY, muc: "da_duyet" }, NEN), z = await moWord(ks);
    expect(dongXem(ks)[0]).toBe("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM");
    expect(Object.values(z).map((f) => strFromU8(f)).join("")).not.toMatch(/chưa được người/);
    expect(dungVanBan({ ...VAY, muc: "thu_nghiem" }, NEN)[0].chu).toMatch(/^Mẫu thử nghiệm/);
  });

  it("tên file và tên phiên bản", () => {
    const luc = new Date(2026, 11, 23, 14, 5).toISOString();
    expect(tenFile("hợp đồng vay tiền", { so: 1, luc })).toBe("hop-dong-vay-tien-2026-12-23-ban-1.docx");
    expect(tenFile("Giấy uỷ quyền / Đơn giản", { so: 12, luc })).toBe("giay-uy-quyen-don-gian-2026-12-23-ban-12.docx");
    expect(tenBan({ so: 2, luc })).toBe("Bản 2, 23/12/2026 14:05");
  });
});
