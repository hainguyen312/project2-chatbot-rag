"use client";
import { useState } from "react";
import { Check, Copy } from "lucide-react";
import { type DeXuatSua, type HuongXuLy, canCuNhan, nhomHuongXuLy } from "@/lib/review-remedies";

/**
 * Khối "Nên làm gì" dưới một phát hiện (bước 9): biện pháp theo tình trạng hợp đồng, mỗi căn cứ mở được nguyên văn;
 * câu sửa gợi ý trước → sau có nút sao chép (chỉ khi hợp đồng chưa ký / không rõ).
 */
export function RemedyBlock({ hx, sua }: { hx?: HuongXuLy[]; sua?: DeXuatSua }) {
  const groups = nhomHuongXuLy(hx);
  const [copied, setCopied] = useState(false);
  if (!groups.length && !sua?.sau) return null;

  async function copy() {
    if (!sua?.sau) return;
    try {
      await navigator.clipboard.writeText(sua.sau);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch { /* trình duyệt chặn clipboard: người dùng vẫn chọn chữ để chép được */ }
  }

  return (
    <section className="mt-3 rounded-lg px-3 py-2.5" aria-label="Nên làm gì"
      style={{ background: "var(--bg-base)", border: "1px solid var(--border)" }}>
      <h4 className="text-xs font-semibold" style={{ color: "var(--text-secondary)" }}>Nên làm gì</h4>
      {groups.map((g, gi) => (
        <div key={gi} className="mt-2">
          {g.tieu_de && <p className="text-[11px] font-medium uppercase tracking-wide" style={{ color: "var(--text-muted)" }}>{g.tieu_de}</p>}
          <ol className="mt-1 list-decimal space-y-1.5 pl-5 text-sm leading-relaxed">
            {g.items.map((b) => (
              <li key={`${b.ap_dung}-${b.bien_phap}`}>
                <span>{b.noi_dung}</span>
                {b.can_cu.map((c) => (
                  <details key={c.mapc} className="mt-1 text-xs">
                    <summary className="cursor-pointer select-none" style={{ color: "var(--seal-text)" }}>
                      Căn cứ: {canCuNhan(c)}
                    </summary>
                    <blockquote className="mt-1 rounded px-2 py-1.5 italic leading-relaxed"
                      style={{ background: "var(--seal-light)", color: "var(--text-primary)" }}>
                      “{c.trich}”
                      <span className="mt-1 block not-italic" style={{ color: "var(--text-muted)" }}>{c.ten}</span>
                    </blockquote>
                  </details>
                ))}
              </li>
            ))}
          </ol>
        </div>
      ))}
      {sua?.sau && (
        <div className="mt-3">
          <p className="text-[11px] font-medium uppercase tracking-wide" style={{ color: "var(--text-muted)" }}>Câu sửa gợi ý</p>
          <div className="mt-1 grid gap-2 sm:grid-cols-2">
            <p className="rounded px-2 py-1.5 text-[13px] leading-relaxed line-through decoration-1"
              style={{ background: "var(--bg-surface)", color: "var(--text-muted)" }}>
              <span className="sr-only">Câu hiện tại: </span>{sua.truoc}
            </p>
            <p className="rounded px-2 py-1.5 text-[13px] leading-relaxed"
              style={{ background: "var(--accent-light)", color: "var(--text-primary)" }}>
              <span className="sr-only">Câu đề xuất: </span>{sua.sau}
            </p>
          </div>
          <div className="mt-1.5 flex items-center gap-2">
            <button type="button" onClick={copy}
              className="inline-flex h-8 items-center gap-1.5 rounded-md px-2 text-xs transition-colors hover:bg-[var(--bg-hover)]"
              style={{ color: "var(--text-secondary)", border: "1px solid var(--border)" }}>
              {copied ? <Check size={14} aria-hidden /> : <Copy size={14} aria-hidden />}
              Sao chép câu đề xuất
            </button>
            <span aria-live="polite" className="text-xs" style={{ color: "var(--ok-text)" }}>{copied ? "Đã sao chép" : ""}</span>
          </div>
          <p className="mt-1 text-xs" style={{ color: "var(--text-muted)" }}>
            Câu do AI soạn; hãy đọc lại trước khi gửi cho bên kia.{sua.sau.includes("…") ? " Điền con số bạn muốn vào chỗ “…”." : ""}
          </p>
        </div>
      )}
    </section>
  );
}
