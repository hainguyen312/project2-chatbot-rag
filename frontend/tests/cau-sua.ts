import { readFileSync } from "node:fs";
import { resolve } from "node:path";

export type CauSua = {
  id: string; the?: string | null; van_ban?: boolean; vai?: string | null; cau: string;
  viec: "sua" | "hoi" | "ngoai_o" | "chan" | "soan" | "tu_choi" | "hoan_tac" | "nhac_bam" | "chat";
  o?: Record<string, string | number>; hoi?: string; rieng?: [string, string, boolean][]; luat?: boolean; ghi_chu?: string;
};

/**
 * Đọc bộ câu dùng chung với bản Python. File chỉ dùng một dạng YAML: mỗi dòng một câu, `- {khoá: giá trị, …}`, nên đọc bằng vài dòng này
 * thay vì thêm thư viện. Ngày giữ dạng chữ "2027-01-15".
 */
export function docCau(duong?: string): CauSua[] {
  return readFileSync(duong || resolve(process.cwd(), "../evaluation/drafting_intent/cau_sua.yaml"), "utf-8").replace(/^\uFEFF/, "").split(/\r?\n/).filter((d) => d.startsWith("- ")).map((d) => {
    let i = 2;
    const trang = () => { while (d[i] === " ") i++; };
    const gt = (): unknown => {
      trang();
      if (d[i] === "{" || d[i] === "[") {
        const laMang = d[i++] === "[", mang: unknown[] = [], obj: Record<string, unknown> = {};
        for (trang(); d[i] !== "}" && d[i] !== "]"; trang()) {
          if (laMang) mang.push(gt());
          else { const j = d.indexOf(":", i), k = d.slice(i, j).trim(); i = j + 1; obj[k] = gt(); }
          trang(); if (d[i] === ",") i++;
        }
        i++;
        return laMang ? mang : obj;
      }
      if (d[i] === '"') { const m = /"(?:[^"\\]|\\.)*"/y; m.lastIndex = i; const x = m.exec(d)![0]; i += x.length; return JSON.parse(x); }
      const m = /[^,}\]]*/y; m.lastIndex = i; const x = m.exec(d)![0].trim(); i = m.lastIndex;
      return x === "null" ? null : x === "true" ? true : x === "false" ? false : /^\d+(?:\.\d+)?$/.test(x) ? Number(x) : x;
    };
    return gt() as CauSua;
  });
}
