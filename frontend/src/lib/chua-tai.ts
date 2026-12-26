/** Còn gì sẽ mất nếu đóng tab hoặc đăng xuất: thẻ đang điền dở, hoặc văn bản có bản mới nhất chưa tải về máy (docs/specs/drafting-v1/03-thiet-ke.md mục 13). */
import { docVanBan, moiVanBan } from "@/lib/draft-doc";
import { daNhap, docBan, moiBan } from "@/lib/draft-form";
import { daLuu } from "@/lib/draft-luu";

/** Thẻ sửa một văn bản đã có thì chỉ tính khi khác bản gốc; ô trình duyệt điền sẵn thì không tính. */
function dangDo(uid: string, id: string): boolean {
  const b = docBan(uid, id), goc = b?.tu_ban === undefined ? undefined : docVanBan(uid, id)?.ban.find((x) => x.so === b.tu_ban);
  if (!b || !goc) return daNhap(uid, id);
  return b.vai_tro !== goc.vai_tro || [...new Set([...Object.keys(b.v), ...Object.keys(goc.v)])].some((k) => !b.nguon[k] && (b.v[k] ?? "") !== (goc.v[k] ?? ""));
}
export function conChuaTai(uid: string): boolean {
  if (moiBan(uid).some((id) => dangDo(uid, id))) return true;
  return moiVanBan(uid).some((vb) => { const b = vb.ban.at(-1)!; return b.tai !== "xong" && !b.tu_tep && daLuu(vb, b) === null; });
}
