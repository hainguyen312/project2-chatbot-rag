/** Danh sách khối → file Word, ngay trong trình duyệt. Thư viện `docx` chỉ tải khi người dùng bấm. Khối giống hệt bản xem trước (DraftDoc.tsx). */
import { khoanDu, tachKy, type Khoi } from "@/lib/draft-build";
import { ghiTai, tenFile, type Ban, type VanBan } from "@/lib/draft-doc";
import { thuocTinh } from "@/lib/draft-tep";

type Docx = typeof import("docx");
const CO = 26;                                                // cỡ chữ 13, tính bằng nửa điểm
const mm = (x: number) => Math.round(x * 56.6929);            // milimét → twip

/** `rieng`: dữ liệu để mở lại file (draft-tep.ts), không hiện khi đọc hay in. */
export function taiLieu(d: Docx, khoi: Khoi[], tieuDe: string, rieng: { name: string; value: string }[] = []) {
  const { AlignmentType: A } = d;
  /** Xuống dòng trong khối là xuống dòng trong đoạn. */
  const chu = (s: string, o: { bold?: boolean; italics?: boolean; size?: number } = {}) =>
    s.split("\n").map((t, i) => new d.TextRun({ text: t, ...(i ? { break: 1 } : {}), ...o }));
  const muc = khoi.filter((k) => k.k === "muc"), ky = khoi.filter((k) => k.k === "ky"), qh = khoi.filter((k) => k.k === "quoc_hieu");
  const gon = khoi.some((k) => k.gon), giua = (x: number) => (gon ? Math.round(x / 4) : x), co = gon ? 24 : CO;      // mẫu gọn: thu khoảng cách để vừa một trang
  const dieuCuoi = khoi.map((k) => k.k).lastIndexOf("dieu");          // đi cùng chỗ ký: không để trang ký đứng một mình, tách khỏi nội dung
  const than = khoi.filter((k) => k.k !== "muc" && k.k !== "ky").flatMap((k) => {
    const keepNext = ky.length > 0 && dieuCuoi >= 0 && khoi.indexOf(k) > dieuCuoi;
    switch (k.k) {
      case "quoc_hieu": return new d.Paragraph({ alignment: A.CENTER, spacing: { after: k === qh.at(-1) ? giua(240) : 0 }, children: chu(k.chu, { bold: true }) });
      case "tieu_de": return new d.Paragraph({ heading: d.HeadingLevel.TITLE, alignment: A.CENTER, spacing: { before: giua(120), after: giua(240) }, children: chu(k.chu, { bold: true, size: 32 }) });
      case "ben": return new d.Paragraph({ keepNext: true, spacing: { before: 160, after: 60 }, children: chu(k.chu, { bold: true }) });
      case "dieu": return new d.Paragraph({ heading: d.HeadingLevel.HEADING_1, keepNext: true, spacing: { before: giua(200), after: giua(80) }, children: chu(k.chu, { bold: true }) });
      // Mỗi dòng một đoạn: ngắt dòng bên trong đoạn căn đều hai bên thì Word kéo giãn dòng ngắn
      case "khoan": return khoanDu(k).split("\n").map((t, i, xs) => new d.Paragraph({ alignment: A.BOTH, keepNext, spacing: { after: i === xs.length - 1 ? giua(80) : 0 }, children: chu(t) }));
      // Địa danh, ngày tháng: canh phải, cách phần trên đúng một dòng
      case "noi_ngay": return new d.Paragraph({ alignment: A.RIGHT, keepNext: true, spacing: { before: gon ? 276 : 360, after: gon ? 60 : 120 }, children: chu(k.chu) });
      default: return new d.Paragraph({ keepNext, spacing: { after: giua(60) }, children: chu(k.chu) });
    }
  });
  const khongVien = { style: d.BorderStyle.NONE, size: 0, color: "auto" } as const;
  const o = (children: InstanceType<Docx["Paragraph"]>[]) => new d.TableCell({ width: { size: 50, type: d.WidthType.PERCENTAGE }, children });
  const trong = (keepNext: boolean) => (ky.length === 1 ? [o([new d.Paragraph({ keepNext, children: [] })])] : []);           // một người ký thì ký ở nửa bên phải
  const hangKy = (keepNext: boolean, oCua: (k: Khoi) => ReturnType<typeof o>) => new d.TableRow({ cantSplit: true, children: [...trong(keepNext), ...ky.map(oCua)] });
  return new d.Document({
    title: tieuDe, creator: "VNLaw", lastModifiedBy: "VNLaw", description: muc.map((k) => k.chu).join(" "), customProperties: rieng,
    styles: { default: {
      document: { run: { font: "Times New Roman", size: co }, paragraph: { spacing: { line: gon ? 240 : 300 } } },
      title: { run: { font: "Times New Roman", size: 32, color: "000000" } },
      heading1: { run: { font: "Times New Roman", size: co, color: "000000" } },
    } },
    sections: [{
      properties: { page: { size: { width: mm(210), height: mm(297) }, margin: { top: mm(gon ? 16 : 20), bottom: mm(gon ? 15 : 20), left: mm(gon ? 25 : 30), right: mm(20), header: mm(10), footer: mm(10) } } },
      // Ở đầu mọi trang, để tờ nào in ra rời cũng còn dòng này
      headers: { default: new d.Header({ children: muc.map((k) => new d.Paragraph({ alignment: A.CENTER, children: chu(k.chu, { italics: true, size: 20 }) })) }) },
      footers: { default: new d.Footer({ children: [new d.Paragraph({ alignment: A.CENTER, children: [new d.TextRun({ size: 20, children: [d.PageNumber.CURRENT, "/", d.PageNumber.TOTAL_PAGES] })] })] }) },
      children: [...than, ...(ky.length ? [
        ...(khoi.some((k) => k.k === "noi_ngay") ? [] : [new d.Paragraph({ keepNext: true, spacing: { before: 120 }, children: [] })]),
        new d.Table({
          width: { size: 100, type: d.WidthType.PERCENTAGE },
          borders: { top: khongVien, bottom: khongVien, left: khongVien, right: khongVien, insideHorizontal: khongVien, insideVertical: khongVien },
          rows: [
            hangKy(true, (k) => o(tachKy(k).dau.map((t, i) => new d.Paragraph({ alignment: A.CENTER, keepNext: true, children: chu(t, i ? { bold: false, italics: true } : { bold: true, italics: false }) })))),
            hangKy(false, (k) => o([new d.Paragraph({ alignment: A.CENTER, spacing: { before: gon ? 800 : 1500 }, children: chu(tachKy(k).ten, { bold: true, italics: false }) })])),      // chỗ trống để ký
          ],
        }),
        // Word buộc có một đoạn sau bảng cuối; để nhỏ nhất, không thì riêng đoạn trống này có thể sang trang mới
        new d.Paragraph({ spacing: { line: 20, lineRule: d.LineRuleType.EXACT }, children: [] })] : [])],
    }],
  });
}

/**
 * Tạo file rồi giao cho trình duyệt tải. `tuDong`: chạy sau khi bấm tạo hoặc cập nhật, không phải do bấm [Tải Word]. Trình duyệt không cho biết
 * đã chặn hay chưa; nó chỉ cho tải chắc chắn khi cú bấm gần nhất còn hiệu lực, nên quá lúc đó thì coi như có thể bị chặn. Trả false khi có thể bị chặn.
 */
export async function taiWord(uid: string, vb: Pick<VanBan, "id" | "loai" | "ten">, b: Ban, tuDong = false): Promise<boolean> {
  const d = await import("docx");
  const url = URL.createObjectURL(await d.Packer.toBlob(taiLieu(d, b.khoi, vb.ten, await thuocTinh(vb.loai, b))));
  const chac = !tuDong || (navigator.userActivation?.isActive ?? true);
  const a = document.createElement("a");
  a.href = url; a.download = tenFile(vb.ten, b);
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
  ghiTai(uid, vb.id, b.so, chac ? "xong" : "chan");
  return chac;
}
