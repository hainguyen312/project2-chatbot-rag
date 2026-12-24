"use client";
/** Hộp hỏi khi tin nhắn có thông tin nhận dạng (docs/specs/drafting-v1/07-sua-bang-loi.md mục 3). Trang chat và văn phòng 3D dùng chung. */
import { ShieldAlert } from "lucide-react";
import { DA_GIU, keLoai, type KetQuaChan } from "@/lib/chan-gui";
import { nhanDoc } from "@/lib/rieng-tu";

const nut = "min-h-10 rounded-lg px-3.5 py-2 text-sm font-medium outline-none transition-colors focus-visible:shadow-[var(--focus-ring)] disabled:opacity-60";
const chinh = { background: "var(--accent)", color: "var(--text-on-accent)" };
const phu = { border: "1px solid var(--border-strong)", color: "var(--text-primary)" };

export function ChanTin({ kq, ban, onDien, onGuiNhan, onSua, onCuGui }: {
  kq: KetQuaChan; ban: boolean;
  /** Không có: đoạn chat chưa có thẻ hay văn bản nào để điền. */
  onDien?: () => void; onGuiNhan: () => void; onSua: () => void; onCuGui: () => void;
}) {
  return (
    <div role="group" aria-label="Tin nhắn chưa gửi" className="mb-2 max-h-[60vh] overflow-y-auto rounded-xl px-4 py-3"
      style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" }}>
      <p role="alert" className="flex items-start gap-2 text-[15px]">
        <ShieldAlert size={18} aria-hidden className="mt-0.5 shrink-0" style={{ color: "var(--accent)" }} />
        <span>Tin này có vẻ chứa <b className="font-semibold">{keLoai(kq.rieng)}</b>. Mình chưa gửi đi.</span>
      </p>
      <p className="mt-2 text-[13px]" style={{ color: "var(--text-secondary)" }}>Nếu thay bằng nhãn, tin gửi đi sẽ là:</p>
      <p className="mt-1 line-clamp-4 break-words rounded-lg px-3 py-2 text-sm" style={{ background: "var(--bg-hover)" }}>{nhanDoc(kq.chu)}</p>
      <div className="mt-3 flex flex-wrap gap-2">
        {onDien && <button type="button" disabled={ban} className={nut} style={chinh} onClick={onDien}>Điền vào thẻ</button>}
        <button type="button" disabled={ban} className={nut} style={onDien ? phu : chinh} onClick={onGuiNhan}>Gửi, thay bằng nhãn</button>
        <button type="button" disabled={ban} className={nut} style={phu} onClick={onSua}>Sửa lại tin</button>
        {kq.boDuoc && <button type="button" disabled={ban} className={nut} style={phu} onClick={onCuGui}>Không phải, cứ gửi</button>}
      </div>
    </div>
  );
}

export const DaGiu = () => (
  <p role="status" className="mt-1.5 text-right text-[13px]" style={{ color: "var(--text-secondary)" }}>{DA_GIU}</p>
);
