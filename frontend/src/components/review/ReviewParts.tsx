"use client";
import { type CSSProperties, type KeyboardEvent, useMemo } from "react";
import { ListChecks } from "lucide-react";
import { RemedyBlock } from "@/components/review/RemedyBlock";
import type { HuongXuLy } from "@/lib/review-remedies";
import { type DaKiemTra, type LoaiNhom, type MucDanhMuc, type MucKiem, type VungTo, chiaDoan, TEN_NHOM } from "@/lib/review-ui";
import { unmaskText } from "@/lib/review-v2";

/**
 * Bước 10: phần giao diện kết quả v2. Mọi nội dung (văn bản hợp đồng, trích dẫn, lời giải thích) đi vào React dưới dạng
 * chữ — không dùng dangerouslySetInnerHTML, nên thẻ HTML trong hợp đồng chỉ hiện ra như chữ thường.
 */

export const HL_STYLE: Record<LoaiNhom, CSSProperties> = {
  trai_luat: { background: "var(--danger-bg)", borderBottom: "2px solid var(--danger-text)" },
  bat_loi: { background: "var(--status-bg)", borderBottom: "2px solid var(--danger-border)" },
  thieu: { background: "var(--accent-light)", borderBottom: "2px dotted var(--text-muted)" },
  xem_lai: { borderBottom: "1px dashed var(--text-muted)" },
};

/** Phần tử đầu tiên trên văn bản mang phát hiện `id` (để cuộn tới). */
export const doanCua = (id: string) => document.querySelector<HTMLElement>(`[data-ids~="${id}"]`);
export const theCua = (id: string) => document.getElementById(`the-${id}`);

export function DocHighlight({ text, map, vung, activeId, onPick }: {
  /** văn bản đúng bản mà offset của phát hiện tính trên đó (v2: bản đã che) */
  text: string;
  /** bảng thay nhãn của tab này; null → giữ nhãn */
  map: Record<string, string> | null;
  vung: VungTo[]; activeId: string | null; onPick: (id: string) => void;
}) {
  const doan = useMemo(() => chiaDoan(text, vung), [text, vung]);
  const loaiCua = useMemo(() => new Map(vung.map((v) => [v.id, v.loai])), [vung]);
  const show = (s: string) => (map ? unmaskText(s, map) : s);
  const co = new Set(vung.map((v) => v.loai));
  return (
    <div>
      {co.size > 0 && (
        <ul className="mb-2 flex flex-wrap gap-x-4 gap-y-1 text-xs" style={{ color: "var(--text-muted)" }} aria-label="Chú thích tô sáng">
          {(Object.keys(HL_STYLE) as LoaiNhom[]).filter((k) => co.has(k)).map((k) => (
            <li key={k} className="inline-flex items-center gap-1.5">
              <span className="inline-block h-3 w-5 rounded-sm" style={HL_STYLE[k]} aria-hidden />{TEN_NHOM[k]}
            </li>
          ))}
        </ul>
      )}
      <div className="max-h-[28rem] overflow-y-auto whitespace-pre-wrap rounded-xl p-4 text-[13px] leading-relaxed"
        style={{ background: "var(--bg-surface)", border: "1px solid var(--border)", color: "var(--text-secondary)" }}>
        {doan.map((d, i) => {
          if (!d.loai) return <span key={i}>{show(d.text)}</span>;
          const id = d.ids.find((x) => loaiCua.get(x) === d.loai) ?? d.ids[0];
          const active = activeId !== null && d.ids.includes(activeId);
          const go = () => onPick(id);
          return (
            <mark key={i} data-ids={d.ids.join(" ")} role="button" tabIndex={0} title={TEN_NHOM[d.loai]}
              onClick={go} onKeyDown={(e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } }}
              className="cursor-pointer rounded-[2px]"
              style={{ ...HL_STYLE[d.loai], color: "var(--text-primary)", outline: active ? "2px solid var(--accent-text)" : undefined,
                outlineOffset: 1 }}>
              {show(d.text)}
            </mark>
          );
        })}
      </div>
    </div>
  );
}

const MUC_DO: Record<string, string> = { cao: "Mức cao", trung_binh: "Mức trung bình", thap: "Mức thấp" };

function Tag({ children, strong }: { children: React.ReactNode; strong?: boolean }) {
  return (
    <span className="inline-flex items-center rounded-full px-2 py-0.5 text-[11px] font-medium"
      style={strong
        ? { background: "var(--danger-bg)", color: "var(--danger-text)", border: "1px solid var(--danger-border)" }
        : { background: "var(--status-bg)", color: "var(--status-text)", border: "1px solid var(--status-border)" }}>
      {children}
    </span>
  );
}

/** Một mục của tầng danh mục: thiếu hẳn, hoặc có nhưng chưa đủ yếu tố bắt buộc. */
export function DanhMucCard({ f, id, onLocate, active }: {
  f: MucDanhMuc & { huong_xu_ly?: HuongXuLy[] }; id: string; onLocate?: () => void; active?: boolean;
}) {
  return (
    <article id={`the-${id}`} className="scroll-mt-24 rounded-xl px-4 py-3"
      style={{ background: "var(--bg-surface)", border: `1px solid ${active ? "var(--accent-text)" : "var(--border)"}` }}>
      <header className="flex flex-wrap items-center gap-2">
        <ListChecks size={16} style={{ color: "var(--text-muted)" }} aria-hidden />
        <h3 className="text-sm font-semibold">{f.ten_muc}{f.dieu_khoan ? ` (${f.dieu_khoan})` : ""}</h3>
        <Tag strong={f.danh_gia === "thieu"}>{f.danh_gia === "thieu" ? "Thiếu" : "Chưa đủ"}</Tag>
        {f.muc_do && MUC_DO[f.muc_do] && <Tag>{MUC_DO[f.muc_do]}</Tag>}
      </header>
      {f.trich_dan && <p className="mt-2 text-[13px] italic" style={{ color: "var(--text-secondary)" }}>“{f.trich_dan}”</p>}
      <p className="mt-2 text-sm leading-relaxed" style={{ color: "var(--text-secondary)" }}>
        {f.danh_gia === "yeu" && f.yeu_to_thieu?.length
          ? <>Chưa có: {f.yeu_to_thieu.join(", ")}.{f.ly_do_muc ? ` ${f.ly_do_muc}` : ""}</>
          : f.ly_do_muc}
      </p>
      {f.xem_lai && <p className="mt-1 text-xs leading-relaxed" style={{ color: "var(--text-muted)" }}>{f.xem_lai}</p>}
      {f.huong_xu_ly && <RemedyBlock hx={f.huong_xu_ly} />}
      {onLocate && <LocateButton onClick={onLocate} />}
    </article>
  );
}

export function LocateButton({ onClick }: { onClick: () => void }) {
  return (
    <button type="button" onClick={onClick}
      className="mt-2 inline-flex h-8 items-center gap-1.5 rounded-md px-2 text-xs transition-colors hover:bg-[var(--bg-hover)]"
      style={{ color: "var(--text-muted)" }}>
      Xem trên văn bản
    </button>
  );
}

function Bang({ title, rows }: { title: string; rows: MucKiem[] }) {
  if (!rows.length) return null;
  return (
    <div className="mt-3">
      <h4 className="text-xs font-semibold" style={{ color: "var(--text-secondary)" }}>{title}</h4>
      <ul className="mt-1 divide-y text-[13px]" style={{ borderColor: "var(--border)" }}>
        {rows.map((r, i) => (
          <li key={i} className="flex flex-wrap items-baseline gap-x-3 py-1.5" style={{ borderColor: "var(--border)" }}>
            <span className="min-w-0 flex-1">{r.ten}</span>
            <span style={{ color: "var(--text-muted)" }}>{r.ket_qua}</span>
            {r.chi_tiet && <span className="basis-full text-xs" style={{ color: "var(--text-muted)" }}>{r.chi_tiet}</span>}
          </li>
        ))}
      </ul>
    </div>
  );
}

/** "Đã kiểm tra những gì": mức luật định do code kiểm, danh mục điều khoản cần có, văn bản luật đã tra. */
export function DaKiemTraBlock({ k }: { k: DaKiemTra }) {
  return (
    <details className="mt-8 rounded-xl px-4 py-3" style={{ background: "var(--bg-surface)", border: "1px solid var(--border)" }}>
      <summary className="cursor-pointer text-sm font-semibold">Đã kiểm tra những gì</summary>
      <Bang title="Mức luật định (kiểm bằng code)" rows={k.luat} />
      <Bang title="Điều khoản nên có trong loại hợp đồng này" rows={k.danh_muc} />
      {k.van_ban.length > 0 && (
        <div className="mt-3">
          <h4 className="text-xs font-semibold" style={{ color: "var(--text-secondary)" }}>Văn bản luật được tra cứu</h4>
          <ul className="mt-1 list-disc space-y-0.5 pl-5 text-[13px]" style={{ color: "var(--text-secondary)" }}>
            {k.van_ban.map((v, i) => <li key={i}>{v}</li>)}
          </ul>
        </div>
      )}
      <Bang title="Chưa tra được (kho Pháp Điển chưa có)" rows={k.thieu_trong_kho} />
    </details>
  );
}
