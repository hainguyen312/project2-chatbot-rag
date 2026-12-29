"use client";
import { useEffect, useId, useRef } from "react";
import { createPortal } from "react-dom";
import { X } from "lucide-react";

export const nut = "inline-flex min-h-10 items-center justify-center gap-2 rounded-lg px-3 py-2 text-sm font-medium outline-none transition-colors focus-visible:shadow-[var(--focus-ring)] disabled:opacity-60";
export const chinh = { background: "var(--accent)", color: "var(--text-on-accent)" };
export const phu = { background: "var(--bg-surface)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" };
export const nguy = { background: "var(--danger-bg)", border: "1px solid var(--danger-border)", color: "var(--danger-text)" };

/**
 * Hộp thoại hỏi trước khi làm. Tiêu điểm ban đầu ở tiêu đề, không ở nút nào: bấm Enter ngay không chọn hộ người dùng.
 * Màn hẹp thì cả hộp cuộn, nút nằm sau hết câu chữ. Esc, dấu X hay bấm ra ngoài đều là không làm. `khoa`: đang chạy, chưa đóng được.
 */
export function HopThoai({ ten, children, cacNut, onDong, khoa, rong }: {
  ten: string; children: React.ReactNode; cacNut: React.ReactNode; onDong: () => void; khoa?: boolean;
  /** Hộp rộng, để xem ảnh */
  rong?: boolean;
}) {
  const id = useId(), hop = useRef<HTMLDivElement>(null), dau = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    const truoc = document.activeElement as HTMLElement | null;
    dau.current?.focus({ preventScroll: true });
    return () => { if (truoc?.isConnected) truoc.focus({ preventScroll: true }); };
  }, []);
  const dong = () => { if (!khoa) onDong(); };
  function phim(e: React.KeyboardEvent) {
    e.stopPropagation();                                      // khung xem trước bên dưới cũng nghe Esc và Tab
    if (e.key === "Escape") { e.preventDefault(); dong(); }
    if (e.key !== "Tab") return;
    const xs = [...hop.current!.querySelectorAll<HTMLElement>("button:not(:disabled), a[href], [tabindex='0']")], o = document.activeElement;
    if (e.shiftKey ? o === xs[0] || o === dau.current : o === xs.at(-1)) { e.preventDefault(); (e.shiftKey ? xs.at(-1) : xs[0])?.focus(); }
  }
  return createPortal(
    <div className="fixed inset-0 z-[1000] flex items-end justify-center p-3 sm:items-center sm:p-4" style={{ background: "rgba(14, 19, 27, 0.5)" }}
      onKeyDown={phim} onMouseDown={(e) => { e.stopPropagation(); if (e.target === e.currentTarget) dong(); }} onClick={(e) => e.stopPropagation()}>
      <div ref={hop} role="dialog" aria-modal="true" aria-labelledby={id} aria-busy={khoa || undefined}
        className={`flex max-h-[calc(100dvh-1.5rem)] w-full ${rong ? "max-w-5xl" : "max-w-lg"} flex-col overflow-y-auto rounded-2xl sm:overflow-hidden`} style={{ background: "var(--bg-surface)", border: "1px solid var(--border)", color: "var(--text-primary)", boxShadow: "var(--shadow-pop)" }}>
        <div className="flex shrink-0 items-start justify-between gap-3 px-5 pb-1 pt-4">
          <h2 ref={dau} id={id} tabIndex={-1} className="pt-1.5 text-base font-semibold" style={{ outline: "none", boxShadow: "none" }}>{ten}</h2>
          <button type="button" onClick={dong} disabled={khoa} aria-label="Đóng" title="Đóng"
            className="-mr-2 inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-md outline-none hover:bg-[var(--bg-hover)] focus-visible:shadow-[var(--focus-ring)] disabled:opacity-60"><X size={18} aria-hidden /></button>
        </div>
        <div tabIndex={0} role="region" aria-labelledby={id} className="shrink-0 space-y-2.5 px-5 sm:min-h-0 sm:shrink sm:overflow-y-auto py-2 text-sm leading-relaxed outline-none focus-visible:shadow-[inset_var(--focus-ring)]">{children}</div>
        <div className="flex shrink-0 flex-col gap-2 px-5 pb-5 pt-3 sm:flex-row sm:flex-wrap sm:justify-end">{cacNut}</div>
      </div>
    </div>, document.body);
}
