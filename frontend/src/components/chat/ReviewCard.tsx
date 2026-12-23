"use client";

import { CircleCheck, ExternalLink, FileText, Link2, ScrollText, TriangleAlert } from "lucide-react";
import { LottiePlayer } from "@/components/motion/LottiePlayer";
import type { Message } from "@/store/chat-store";
import { REVIEW_STAGES, readableSize, type ReviewSummary } from "@/lib/review-in-chat";

const VERDICT = {
  vi_pham: { label: "Có dấu hiệu trái luật", bg: "var(--danger-bg)", fg: "var(--danger-text)", bd: "var(--danger-border)" },
  rui_ro: { label: "Rủi ro / bất lợi", bg: "var(--status-bg)", fg: "var(--danger-text)", bd: "var(--status-border)" },
} as const;
const SEVERITY = { cao: "mức cao", trung_binh: "mức trung bình", thap: "mức thấp" } as const;
const SHOW = 5;

function Count({ n, label, tone }: { n: number; label: string; tone: "warn" | "caution" | "muted" }) {
  const s = tone === "warn" ? VERDICT.vi_pham : tone === "caution" ? VERDICT.rui_ro
    : { bg: "var(--bg-hover)", fg: "var(--text-secondary)", bd: "transparent" };
  return (
    <span className="inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[12px]"
      style={{ background: n ? s.bg : "var(--bg-hover)", color: n ? s.fg : "var(--text-muted)", border: `1px solid ${n ? s.bd : "transparent"}` }}>
      <b className="tabular-nums">{n}</b> {label}
    </span>
  );
}

/** Thẻ kết quả rà soát — một tin nhắn của bot trong chat. */
export function ReviewResultCard({ review }: { review: ReviewSummary }) {
  const c = review.counts;
  const clean = !review.findings.length;
  const href = review.history_id ? `/review?id=${encodeURIComponent(review.history_id)}` : null;
  return (
    <article aria-label="Kết quả rà soát hợp đồng" className="@container min-w-0 overflow-hidden rounded-xl"
      style={{ border: "1px solid var(--border)", background: "var(--bg-surface)" }}>
      <header className="flex items-start gap-3 px-4 pt-4">
        <ScrollText size={18} className="mt-0.5 shrink-0" style={{ color: "var(--accent-text)" }} aria-hidden />
        <div className="min-w-0">
          <p className="text-[12px] uppercase tracking-wide" style={{ color: "var(--text-muted)" }}>
            Kết quả rà soát{review.loai_van_ban ? ` · ${review.loai_van_ban}` : ""}
          </p>
          <h3 className="mt-0.5 text-[15px] font-semibold leading-snug" style={{ color: "var(--text-primary)" }}>
            {review.tieu_de || review.loai_van_ban || "Văn bản"}
          </h3>
        </div>
      </header>

      {review.tom_tat && (
        <p className="px-4 pt-2 text-[14px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>{review.tom_tat}</p>
      )}

      <div className="flex flex-wrap gap-1.5 px-4 pt-3">
        <Count n={c.vi_pham} label="dấu hiệu trái luật" tone="warn" />
        <Count n={c.rui_ro} label="rủi ro / bất lợi" tone="caution" />
        <Count n={c.can_xem_lai} label="cần xem lại" tone="muted" />
        <Count n={c.thieu_sot} label="nội dung còn thiếu" tone="muted" />
      </div>

      {clean ? (
        <p className="mx-4 mt-3 flex items-center gap-2 text-[14px]" style={{ color: "var(--ok-text)" }}>
          <CircleCheck size={16} aria-hidden /> Không thấy điều khoản trái luật hay bất lợi rõ ràng.
        </p>
      ) : (
        <ul className="mx-4 mt-3 overflow-hidden rounded-lg" style={{ border: "1px solid var(--border)" }}>
          {review.findings.slice(0, SHOW).map((f, i) => {
            const v = VERDICT[f.danh_gia];
            return (
              <li key={i} className="flex flex-col gap-1 px-3 py-2.5 @md:flex-row @md:items-baseline @md:gap-3"
                style={i ? { borderTop: "1px solid var(--border)" } : undefined}>
                <span className="w-24 shrink-0 text-[13px] font-medium" style={{ color: "var(--text-primary)" }}>
                  {f.dieu_khoan || "—"}
                </span>
                <div className="min-w-0 flex-1">
                  <p className="text-[14px]" style={{ color: "var(--text-primary)" }}>{f.van_de}</p>
                  {f.khuyen_nghi && (
                    <p className="mt-1 text-[13px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                      <span className="font-medium" style={{ color: "var(--text-primary)" }}>Hướng xử lý: </span>{f.khuyen_nghi}
                    </p>
                  )}
                  {!!f.can_cu?.length && (
                    <p className="mt-1 text-[12px]" style={{ color: "var(--text-muted)" }}>Căn cứ: {f.can_cu.join(" · ")}</p>
                  )}
                </div>
                <span className="inline-flex shrink-0 items-center self-start @md:self-auto rounded px-1.5 py-0.5 text-[11px] font-medium"
                  style={{ background: v.bg, color: v.fg, border: `1px solid ${v.bd}` }}
                  title={SEVERITY[f.muc_do]}>{v.label}</span>
              </li>
            );
          })}
          {review.findings.length > SHOW && (
            <li className="px-3 py-2 text-[13px]" style={{ borderTop: "1px solid var(--border)", color: "var(--text-muted)" }}>
              và {review.findings.length - SHOW} điểm khác — xem đầy đủ để đọc giải thích và nguyên văn căn cứ.
            </li>
          )}
        </ul>
      )}

      {review.truncated && (
        <p className="mx-4 mt-3 flex items-start gap-2 text-[13px]" style={{ color: "var(--danger-text)" }}>
          <TriangleAlert size={15} className="mt-0.5 shrink-0" aria-hidden />
          Văn bản quá dài nên chỉ phân tích phần đầu.
        </p>
      )}

      <footer className="mt-3 flex flex-wrap items-center justify-between gap-2 px-4 pb-4 pt-1">
        <span className="text-[12px]" style={{ color: "var(--text-muted)" }}>
          {review.history_error ? "Không lưu được vào lịch sử rà soát." : "Hỏi tiếp ngay bên dưới, ví dụ “Điều 5 có bất lợi cho tôi không?”"}
        </span>
        {href && (
          <a href={href} target="_blank" rel="noopener"
            className="inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-[13px] font-medium transition-colors hover:bg-[var(--bg-hover)]"
            style={{ color: "var(--accent-text)", border: "1px solid var(--border)" }}>
            Xem đầy đủ, giải thích và căn cứ <ExternalLink size={13} aria-hidden />
          </a>
        )}
      </footer>
    </article>
  );
}

/** Thẻ tiến trình trong lúc rà soát (~20 giây). */
export function ReviewProgressCard({ stage }: { stage: string | null }) {
  const at = Math.max(0, REVIEW_STAGES.findIndex((s) => s.id === stage));
  return (
    <div role="status" aria-live="polite" className="rounded-xl px-4 py-3"
      style={{ border: "1px solid var(--border)", background: "var(--bg-surface)" }}>
      <p className="mb-2 flex items-center gap-2 text-[14px] font-medium" style={{ color: "var(--text-primary)" }}>
        <LottiePlayer src="/lottie/contract-scan.json" loop width={20} height={24} /> Đang rà soát hợp đồng…
      </p>
      <ol className="space-y-1">
        {REVIEW_STAGES.map((s, i) => (
          <li key={s.id} className="flex items-center gap-2 text-[13px]"
            style={{ color: i < at ? "var(--text-secondary)" : i === at ? "var(--text-primary)" : "var(--text-muted)" }}>
            {i < at ? <CircleCheck size={14} aria-hidden className="anim-check-in" style={{ color: "var(--ok-text)" }} />
              : <span className="inline-block h-3.5 w-3.5 rounded-full" aria-hidden
                style={{ border: `1.5px solid ${i === at ? "var(--accent)" : "var(--border-strong)"}` }} />}
            {s.label}
          </li>
        ))}
      </ol>
    </div>
  );
}

/** Nhãn tài liệu kèm theo tin nhắn của người dùng (chỉ mô tả, không có nội dung). */
export function AttachmentChip({ a }: { a: NonNullable<Message["attachment"]> }) {
  const Icon = a.type === "url" ? Link2 : FileText;
  const label = a.type === "file" ? `${a.name ?? "Tệp"}${a.size ? ` · ${readableSize(a.size)}` : ""}`
    : a.type === "url" ? (a.url ?? "Link") : `Văn bản dán vào · ${(a.chars ?? 0).toLocaleString("vi-VN")} ký tự`;
  return (
    <span className="inline-flex max-w-full items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[13px]"
      style={{ background: "var(--bg-surface)", border: "1px solid var(--border)", color: "var(--text-secondary)" }}>
      <Icon size={14} className="shrink-0" aria-hidden />
      <span className="truncate">{label}</span>
    </span>
  );
}
