/**
 * Đo sửa bằng lời (docs/specs/drafting-v1/05-eval.md mục 6). Chỉ in số tổng hợp; bộ dev thì kèm mã câu.
 *   npm run do:sua                                                    chỉ code, không gọi mô hình
 *   CO_MO_HINH=1 ENV_FILE=<.env có khoá> npm run do:sua                thêm mô hình, GỌI LLM THẬT, 3 lượt
 *   CAU_SUA=<bộ câu ngoài>                                            dùng được với cả hai cách trên
 *   LUOT=3  MAX_USD=0.4  MODEL=gpt-4o-mini  PYTHON=python              đổi được khi có mô hình
 *   LOI_DAN=v1                                                        bản lời dặn trong services/drafting/sua_llm.py
 *   UOC=1 (kèm CO_MO_HINH=1)                                          không gọi mô hình, chỉ ước chi phí
 *   CHI_MO_HINH=1 (kèm CO_MO_HINH=1)                                  bỏ phần code hiểu được, để thấy riêng sức của mô hình
 */
import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, rmSync } from "node:fs";
import { resolve } from "node:path";

const co = process.env.CO_MO_HINH === "1", luot = co ? Number(process.env.LUOT || 3) : 1;
let py = null, cong = "";
if (co) {
  if (!process.env.ENV_FILE) { console.error("Thiếu ENV_FILE=<file .env có khoá API>."); process.exit(2); }
  py = spawn(process.env.PYTHON || "python", ["evaluation/do_sua_llm.py", "--env-file", process.env.ENV_FILE, "--model", process.env.MODEL || "gpt-4o-mini", "--max-usd", process.env.MAX_USD || "0.4", ...(process.env.LOI_DAN ? ["--loi-dan", process.env.LOI_DAN] : []), ...(process.env.UOC === "1" ? ["--uoc"] : [])],
    { cwd: resolve(".."), env: { ...process.env, PYTHONUTF8: "1" }, stdio: ["ignore", "pipe", "pipe"] });
  var loi = "";
  py.stderr.on("data", (d) => { loi = (loi + d).slice(-1500); });
  cong = await new Promise((ok) => { py.stdout.on("data", (d) => { const m = /CONG (\d+)/.exec(String(d)); if (m) ok(m[1]); }); py.on("exit", () => ok("")); py.on("error", (e) => { loi = String(e); ok(""); }); });
  if (!cong) { console.error(`Không khởi động được máy phục vụ mô hình.\n${loi}`); process.exit(1); }
}
mkdirSync(".do-sua", { recursive: true });
const chay = (i) => new Promise((ok) => {
  const ra = resolve(`.do-sua/luot-${i}.json`);
  rmSync(ra, { force: true });
  const p = spawn("npx vitest run tests/do-sua.test.tsx", { shell: true, stdio: ["ignore", "pipe", "pipe"], env: { ...process.env, RA_JSON: ra, CONG_MO_HINH: cong } });
  let chu = "";
  for (const s of [p.stdout, p.stderr]) s.on("data", (d) => { chu = (chu + d).slice(-3000); });
  p.on("exit", () => { try { ok(JSON.parse(readFileSync(ra, "utf-8"))); } catch { if (!process.env.CAU_SUA) console.error(chu); ok(null); } });          // bộ ngoài: thông báo lỗi có thể trích lại câu
});
const kq = await Promise.all(Array.from({ length: luot }, (_, i) => chay(i + 1)));
const tong = co ? await fetch(`http://127.0.0.1:${cong}/`).then((r) => r.json()).catch(() => null) : null;
py?.kill();
const nhanSai = kq.find((k) => k?.nhan_sai)?.nhan_sai;
if (nhanSai) { console.error(`Bộ câu có ${nhanSai.length} nhãn sai, chưa đo:\n${nhanSai.map((x) => `  ${x}`).join("\n")}`); process.exit(1); }
if (process.env.UOC === "1") {
  if (!tong || kq.some((k) => !k)) { console.error("Không ước được."); process.exit(1); }
  console.log(`Ước ${tong.so_lan} lời gọi, khoảng ${tong.usd} USD (${tong.model.join(", ")}, ${process.env.LOI_DAN || "lời dặn đang dùng"}, ${luot} lượt). Chưa gọi mô hình nào.`);
  process.exit(0);
}
if (tong?.qua_tran) { console.error(`Đã chạm trần ${process.env.MAX_USD || "0.4"} USD nên dừng: ${tong.qua_tran} câu chưa được hỏi. Không in số vì sẽ sai. Đã tiêu ${tong.usd} USD.`); process.exit(3); }
if (kq.some((k) => !k)) { console.error(`Có lượt không chạy trọn, không in số.\n${process.env.CAU_SUA ? "" : loi ?? ""}`); process.exit(1); }
const model = co ? (tong?.model.join(", ") || "không có lời gọi nào") : "không gọi mô hình";
console.log(`\n${kq[0].so_cau} câu, ${kq[0].ngoai ? "bộ ngoài" : "bộ dev"}, ${process.env.CHI_MO_HINH ? "chỉ mô hình" : co ? "code + mô hình" : "chỉ code"}, ${model}${co ? `, ${luot} lượt, lời dặn ${process.env.LOI_DAN || "đang dùng"}` : ""}`);
for (const [j, d] of kq[0].dong.entries()) {
  const ma = [...new Set(kq.flatMap((k) => k.dong[j].cau))];
  console.log(`${d.ten.padEnd(18)} ${kq.map((k) => k.dong[j].gt.padEnd(17)).join(" ")} ngưỡng ${d.nguong}${ma.length ? `   ${ma.join(" ")}` : ""}`);
}
const { sua: cs, them: ct } = kq[0].chat, tl = ([a, b]) => `${a}/${b}${b ? ` (${((100 * a) / b).toFixed(1).replace(".", ",")}%)` : ""}`;
console.log(`chat thường phải qua mô hình khi thẻ vay đang mở: ${tl(cs)} câu chat của bộ này${ct[1] ? `, ${tl(ct)} câu "khong" của bộ nhận diện` : ""}`);
if (tong) {
  const ms = kq.flatMap((k) => k.chat.ms).sort((a, b) => a - b);
  console.log(`chờ mô hình (cắt ở 2,7 giây): mọi câu trung vị ${tong.cho_trung_vi} ms, 95% ${tong.cho_95} ms, bị cắt ${tong.bi_cat}/${tong.so_lan}${ms.length ? `; riêng ${ms.length} lượt câu chat trung vị ${ms[ms.length >> 1]} ms, 95% ${ms[Math.floor(ms.length * 0.95)]} ms` : ""}`);
}
if (tong) console.log(`lời gọi ${tong.so_lan}, có trả lời ${tong.co_tra_loi}, bỏ kết quả ${tong.bo_ket_qua}, ${tong.usd} USD, trung vị ${tong.ms_trung_vi} ms, lâu nhất ${tong.ms_cao_nhat} ms${tong.khoa_sai ? ", KHOÁ API SAI" : ""}`);
