/**
 * Dùng chung cho các test "giá trị trong thẻ không rời trình duyệt". Giá trị giả nên câu báo lỗi in được cả đoạn khớp.
 * Test tìm giá trị (vd năm sinh "1963", dạng có dấu chấm "1.963") trong toàn bộ chữ của request, nên thứ ngẫu nhiên nằm trong request phải cố định:
 * mã UUID và giờ máy từng chứa đúng bốn chữ số đó, CI đỏ dù không có gì lọt.
 */
import { expect, vi } from "vitest";

/** Giờ cố định của máy trong test; dạng ISO và dạng số mili giây đều không chứa giá trị giả nào (`nguonSach` kiểm). */
export const LUC = new Date("2026-12-24T05:00:00.000Z");
let dem = 0;
/** UUID đúng dạng, mỗi lần một mã, trừ số 4 của phiên bản thì chỉ có chữ a–f. */
export function uuidCoDinh(): `${string}-${string}-${string}-${string}-${string}` {
  const chu = (dem++).toString(6).padStart(8, "0").replace(/\d/g, (x) => "abcdef"[Number(x)]);
  return `${chu}-aaaa-4aaa-aaaa-aaaaaaaaaaaa`;
}

/** Gọi trong beforeEach. Chỉ giả Date: hẹn giờ, waitFor vẫn chạy thật. Trả lại như cũ: `traNguon` trong afterEach. */
export function coDinhNguon() {
  dem = 0;
  vi.useFakeTimers({ toFake: ["Date"], now: LUC });
  vi.spyOn(crypto, "randomUUID").mockImplementation(uuidCoDinh);
}
export const traNguon = () => { vi.useRealTimers(); };

/** Mọi dạng của giá trị giả không được trùng nguồn đã cố định, nếu không thì test đỏ oan. */
export function nguonSach(cam: Cap[]) {
  const nguon = [LUC.toISOString(), String(LUC.getTime()), ...Array.from({ length: 500 }, uuidCoDinh)].join("\n");
  soiChuoi("nguồn cố định", nguon, cam);
}

export type Goi = { url: string; method: string; toan: string; body: unknown };
/** [mã ô của thẻ, một dạng viết của giá trị] */
export type Cap = readonly [o: string, chu: string];

const quanh = (s: string, d: string) => {
  const i = s.indexOf(d);
  return `…${s.slice(Math.max(0, i - 40), i)}»${d}«${s.slice(i + d.length, i + d.length + 40)}…`;
};
/** Đường dẫn tới trường JSON chứa chuỗi, vd messages[1].draft.id; xét cả tên khoá. */
function duong(x: unknown, d: string, o = ""): string | null {
  if (x && typeof x === "object") {
    for (const [k, v] of Object.entries(x)) {
      const con = Array.isArray(x) ? `${o}[${k}]` : o ? `${o}.${k}` : k;
      const r = !Array.isArray(x) && k.includes(d) ? `${con} (tên khoá)` : duong(v, d, con);
      if (r) return r;
    }
    return null;
  }
  return String(x).includes(d) ? o || "(thân)" : null;
}

/** Đỏ nếu một giá trị có trong địa chỉ, header hay thân của request. */
export function soiGoi(xs: Goi[], cam: Cap[]) {
  for (const g of xs) for (const [o, d] of cam) {
    if (!g.toan.includes(d)) continue;
    const truong = g.url.includes(d) ? "địa chỉ" : duong(g.body, d) ?? "header hoặc nhiều trường liền nhau";
    expect.fail(`${o} lọt vào ${g.method} ${g.url}, trường ${truong}: ${quanh(g.toan, d)}`);
  }
}
export function soiChuoi(noi: string, s: string, cam: Cap[]) {
  for (const [o, d] of cam) if (s.includes(d)) expect.fail(`${o} trong ${noi}: ${quanh(s, d)}`);
}
