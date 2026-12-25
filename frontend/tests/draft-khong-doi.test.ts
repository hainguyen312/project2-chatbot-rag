import { createHash } from "node:crypto";
import * as docx from "docx";
import { strFromU8, unzipSync } from "fflate";
import { describe, expect, it } from "vitest";
import { dungVanBan } from "@/lib/draft-build";
import { taiLieu } from "@/lib/draft-docx";
import { dung, hieuLuc, type GiaTri, type MauVanBan } from "@/lib/draft-form";
import NO from "./fixtures/draft-xac-nhan-no.json";
import VAY from "./fixtures/draft-vay.json";

/** Vân tay chữ in ra và file Word của hai mẫu đầu, lấy trước khi thêm mẫu uỷ quyền. Dòng mức mẫu ("Mẫu nháp…") không tính. Mẫu đổi phiên bản thì mới được đổi.
 * Số thứ ba (file Word) đổi ngày 26/12/2026 theo yêu cầu của chủ dự án: tên hai bên ở hàng riêng của bảng chữ ký. Chữ in ra (số thứ hai) giữ nguyên. */
const MONG: Record<string, [number, string, string]> = {
  vay: [80, "e9f1b8eaaec122f9", "e8e54769bc40bece"],
  xac_nhan_no: [504, "c943f193058234eb", "bf6f7882c160702a"],
};
const CHU: Partial<Record<string, string>> = { tien: "12.345.678", phan_tram: "12", thang: "7", so: "6", ngay: "05/03/2027", chu: "Chữ thử", nam: "1990", can_cuoc: "001122334455", dien_thoai: "0912345678", so_tai_khoan: "123456789" };
const bam = (s: string) => createHash("sha256").update(s).digest("hex").slice(0, 16);

describe("hai mẫu đầu không đổi chữ in ra", () => {
  it.each([["vay", VAY], ["xac_nhan_no", NO]] as const)("%s: mọi cách chọn, điền đủ và để trống", async (ma, kb) => {
    const mau = kb as unknown as MauVanBan, day = Object.fromEntries(mau.truong.filter((t) => CHU[t.kieu]).map((t) => [t.id, CHU[t.kieu]!]));
    let xs: GiaTri[] = [day, {}];
    for (const t of mau.truong) if (t.kieu === "chon") xs = xs.flatMap((v) => (dung(t.khi, hieuLuc(mau, v).x) ? t.lua_chon!.map((c) => ({ ...v, [t.id]: c.ma })) : [v]));
    const khoi = xs.map((v) => dungVanBan(mau, v).filter((k) => k.k !== "muc"));
    const z = unzipSync(new Uint8Array(await docx.Packer.toArrayBuffer(taiLieu(docx, khoi[0], mau.ten))));
    const chu = khoi.map((ks) => ks.map((k) => [k.k, k.so ?? "", k.chu].join("|")).join("\n")).join("\n\n");
    expect([xs.length, bam(chu), bam(strFromU8(z["word/document.xml"]))]).toEqual(MONG[ma]);
  }, 30_000);
});
