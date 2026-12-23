/**
 * Xét chữ người dùng tự gõ ("mô tả việc", "nơi thực hiện") xem có ra ngoài phạm vi của mẫu không, ngay trên trình duyệt, không gửi đi.
 * Cụm từ khai trong mẫu (types/*.yaml, `xet_chu`), viết có dấu; từ người dùng gõ không dấu vẫn khớp, từ có dấu khác thì không
 * ("nhân tiện" không phải "nhận tiền").
 */
export type MauChu = string | { mau: string; can_dau?: boolean };
export type XetChu = { bo_qua?: string[]; chan?: { chu: string; mau: MauChu[] }[]; nhac?: { chu: string; mau: MauChu[] }[] };

const boDau = (s: string) => s.normalize("NFD").replace(/\p{M}/gu, "").replace(/đ/g, "d");
const DAU = "̣̀́̃̉";
/** "Toà  án" và "tòa án", "uỷ" và "ủy" là một. Dấu câu giữ lại thành dấu ngắt để cụm từ không nối qua hai vế. */
const chuanChu = (s: string) => s.normalize("NFD").toLowerCase()
  .replace(new RegExp(`([ou])([aeuy])([${DAU}])(?![\\p{L}\\p{M}])`, "gu"), "$1$3$2").normalize("NFC")
  .replace(/[-–—_/"'“”‘’*()[\]]+/g, " ").replace(/\s+/g, " ").trim();

const kho = new Map<string, RegExp>();
function re(m: MauChu): RegExp {
  const { mau, can_dau } = typeof m === "string" ? { mau: m, can_dau: false } : m, k = `${can_dau ? 1 : 0}${mau}`;
  let r = kho.get(k);
  if (!r) {
    const than = mau.normalize("NFC").replace(/\\[wd]|\p{L}+/gu, (w) => {
      if (w === "\\w") return "[\\p{L}\\p{N}]";
      const k0 = boDau(w);
      return w === "\\d" || can_dau || k0 === w ? w : `(?:${w}|${k0})`;
    });
    r = new RegExp(`(?<![\\p{L}\\p{N}])(?:${than})(?![\\p{L}\\p{N}])`, "gu");
    kho.set(k, r);
  }
  r.lastIndex = 0;
  return r;
}

/** Cụm rõ là ngoài phạm vi → `chan`; chưa chắc → `nhac`. */
export function xetChu(x: XetChu, chu: string): { chan?: string; nhac?: string } {
  let s = chuanChu(chu);
  const coDau = boDau(s) !== s;
  for (const m of x.bo_qua ?? []) s = s.replace(re(m), " , ").replace(/\s+/g, " ");
  const co = (ms: MauChu[]) => ms.some((m) => (typeof m === "string" || !m.can_dau || coDau) && re(m).test(s));
  const chan = x.chan?.find((c) => co(c.mau));
  if (chan) return { chan: chan.chu };
  const nhac = (x.nhac ?? []).filter((c) => co(c.mau)).map((c) => c.chu);
  return nhac.length ? { nhac: nhac.join(" ") } : {};
}
