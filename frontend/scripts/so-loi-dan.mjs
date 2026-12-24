/**
 * So các bản lời dặn của mô hình sửa bằng lời, ở chế độ "chỉ mô hình" (docs/specs/drafting-v1/05-eval.md mục 6). GỌI LLM THẬT.
 *   UOC=1 ENV_FILE=<.env> npm run so:loi-dan          chỉ ước chi phí, không gọi mô hình
 *   ENV_FILE=<.env có khoá> npm run so:loi-dan        đo lần lượt từng bản, 3 lượt
 * TONG_USD=0.5 là trần chung cho mọi bản: bản sau chỉ được tiêu phần còn lại, chạm trần thì dừng cả loạt. BAN=v1,v2,v3 để chọn bản.
 */
import { spawnSync } from "node:child_process";

let con = Number(process.env.TONG_USD || 0.5), tong = 0;
const uoc = process.env.UOC === "1";
for (const ban of (process.env.BAN || "v1,v2,v3").split(",")) {
  if (!uoc && con <= 0) { console.error(`Hết trần tiền trước khi tới ${ban}.`); process.exit(3); }
  const r = spawnSync(process.execPath, ["scripts/do-sua.mjs"], { encoding: "utf-8", env: { ...process.env, CO_MO_HINH: "1", CHI_MO_HINH: "1", LOI_DAN: ban, MAX_USD: String(con) } });
  process.stdout.write(`\n=== ${ban} ===${r.stdout}`); process.stderr.write(r.stderr);
  if (r.status) process.exit(r.status);                    // chạm trần hoặc lỗi: dừng hẳn, không chạy bản sau
  const usd = Number(/([\d.]+) USD/.exec(r.stdout.split("\n").reverse().find((d) => d.includes(" USD")) ?? "")?.[1] ?? NaN);
  if (!Number.isFinite(usd)) { console.error("Không đọc được số tiền đã tiêu, dừng."); process.exit(1); }
  con -= usd; tong += usd;
}
console.log(`\n${uoc ? "Ước tổng" : "Đã tiêu"} ${tong.toFixed(4)} USD.`);
