"use client";

/** Khung thẻ hướng dẫn dùng chung cho hỏi, rà soát và soạn văn bản (cờ HUONG_DAN). */
import { MouseEvent, ReactNode, RefObject } from "react";
import { prefersReducedMotion } from "@/hooks/useMotion";

export const nutChu = "inline-flex min-h-11 shrink-0 items-center rounded-lg px-1.5 underline underline-offset-4 transition-colors hover:text-[var(--text-primary)]";

/** Đưa thẻ vào màn hình. Thẻ cao hơn vùng cuộn thì thấy phần đầu trước. */
export function cuonToi(o: HTMLElement | null, dau = false) {
  if (!o) return;
  const cao = o.closest(".overflow-y-auto")?.clientHeight ?? 0;
  o.scrollIntoView({ behavior: prefersReducedMotion() ? "auto" : "smooth", block: dau || (cao && o.offsetHeight > cao) ? "start" : "nearest" });
}

export function The({ nhan, onBoQua, onDaHieu, tieuDe, khungRef, tieuDeRef, className = "", children }: {
  /** Dòng nhỏ trên cùng, kèm nút "Bỏ qua". */
  nhan?: string; onBoQua?: (e: MouseEvent) => void;
  /** Có thì nút "Đã hiểu" nằm cùng hàng với tiêu đề. */
  onDaHieu?: (e: MouseEvent) => void; tieuDe: string; children: ReactNode; className?: string;
  khungRef?: RefObject<HTMLElement | null>; tieuDeRef?: RefObject<HTMLHeadingElement | null>;
}) {
  return (
    <section ref={khungRef} aria-label="Hướng dẫn lần đầu" className={`anim-fade scroll-my-3 px-4 pb-4 text-left ${className}`}
      style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)", borderRadius: "var(--radius-lg)", color: "var(--text-primary)", paddingTop: nhan || onDaHieu ? 4 : 16 }}>
      {nhan && (
        <div className="flex items-center justify-between gap-3 text-[13px]" style={{ color: "var(--text-secondary)" }}>
          <span>{nhan}</span>
          <button type="button" onClick={onBoQua} className={`${nutChu} -mr-1.5`}>Bỏ qua</button>
        </div>
      )}
      <div className="flex items-center justify-between gap-3">
        <h2 ref={tieuDeRef} tabIndex={-1} className="rounded text-[17px] font-semibold leading-snug">{tieuDe}</h2>
        {onDaHieu && <button type="button" onClick={onDaHieu} className={`${nutChu} -mr-1.5 text-sm font-medium`}>Đã hiểu</button>}
      </div>
      {children}
    </section>
  );
}

/** Các bước đánh số và dòng nhắc cuối thẻ. */
export function CacBuoc({ buoc, nhac }: { buoc: string[]; nhac?: string | null }) {
  return (
    <>
      <ol className="mt-1 list-decimal space-y-1 pl-5 text-[15px] leading-relaxed">{buoc.map((b) => <li key={b}>{b}</li>)}</ol>
      {nhac && <p className="mt-2.5 text-sm leading-relaxed" style={{ color: "var(--text-secondary)" }}>{nhac}</p>}
    </>
  );
}
