// In các file dạng pdf của bộ file giả ra PDF có lớp chữ, bằng Chrome đã cài trên máy. Chạy lại khi sửa chinh.txt hoặc do.txt:
//   python -c "…bo_file…" | node in_pdf.mjs   (xem README.md)
import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url)), tam = mkdtempSync(join(tmpdir(), "in-pdf-"));
let s = ""; for await (const c of process.stdin) s += c;
mkdirSync(join(here, "pdf"), { recursive: true });
for (const { ma, chu } of JSON.parse(s)) {
  const h = join(tam, `${ma}.html`), esc = (x) => x.replace(/&/g, "&amp;").replace(/</g, "&lt;");
  writeFileSync(h, `<meta charset=utf-8><style>@page{size:A4;margin:20mm}body{font:13pt/1.5 "Times New Roman"}p{margin:0 0 4pt}</style>${chu.split("\n").map((d) => `<p>${esc(d)}</p>`).join("")}`);
  execFileSync(process.env.CHROME ?? "C:/Program Files/Google/Chrome/Application/chrome.exe", ["--headless=new", "--disable-gpu", "--no-pdf-header-footer", `--user-data-dir=${join(tam, "ho-so")}`, `--print-to-pdf=${join(here, "pdf", `${ma}.pdf`)}`, pathToFileURL(h).href], { stdio: "ignore" });
}
