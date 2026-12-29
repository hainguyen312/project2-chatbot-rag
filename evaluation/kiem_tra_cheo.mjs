/** stdin: [[{nhan, chu}, …], …] → stdout: [[cảnh báo | null, …], …]. Dùng đúng mã kiểm tra chéo của trình duyệt (cần node ≥ 22.18). */
import { kiemTraCheo } from "../frontend/src/lib/kiem-tra-cheo.ts";

let s = "";
for await (const c of process.stdin.setEncoding("utf8")) s += c;
process.stdout.write(JSON.stringify(JSON.parse(s).map((x) => kiemTraCheo(x))));
