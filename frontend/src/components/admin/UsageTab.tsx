"use client";
import { Fragment, useCallback, useEffect, useRef, useState } from "react";
import { RefreshCw } from "lucide-react";
import { useAdminFetch } from "./api";
import { Button, Card, Notice, fmtTime } from "./ui";

type Day = { day: string; usd: number; usd_questions: number; calls: number; questions: number;
  tokens_in: number; cached_in: number; tokens_out: number };
type Feature = { feature: string; provider: string; model: string; calls: number; tokens_in: number; cached_in: number; tokens_out: number;
  units: number; usd: number; unpriced: number; avg_ms: number | null; errors: number };
type TopReq = { request_id: string; ts: string | null; user_id: string | null; endpoint: string | null; usd: number;
  calls: number; agent_calls: number; tokens_in: number; tokens_out: number; unpriced: number };
type Summary = {
  days: number; since: string;
  totals: { usd: number; calls: number; questions: number; tokens_in: number; cached_in: number; tokens_out: number;
    cached_ratio: number | null };
  by_day: Day[]; by_feature: Feature[];
  per_question: { n: number; avg_usd: number; max_usd: number; avg_agent_calls: number; avg_agent_tokens_in: number;
    agent_calls_hist: { agent_calls: number; n: number }[] };
  cache: { hits: number; lookups: number };
  top_requests: TopReq[];
};
type Call = { ts: string; feature: string; provider: string; model: string; tokens_in: number; cached_in: number; tokens_out: number;
  units: number | null; usd: number | null; latency_ms: number | null; ok: number; extra: string | null };

const FEATURE: Record<string, string> = {
  agent: "Agent trả lời", embed_query: "Nhúng câu hỏi (cache)", embed: "Nhúng (khác)", embed_lawdata: "Nhúng dữ liệu luật",
  memory_extract: "Trí nhớ: trích xuất", memory_decide: "Trí nhớ: quyết định", memory: "Trí nhớ (khác)",
  memory_embed: "Trí nhớ: nhúng", title: "Đặt tên chat", doc_review: "Rà soát tài liệu", web_search: "Tìm web (Tavily)",
  tts: "Đọc thành tiếng", stt: "Nhận giọng nói", intent: "Nhận diện ý định", rewrite: "Viết lại câu hỏi",
  chat_util: "LLM phụ (khác)",
};
const ENDPOINT: Record<string, string> = { chat: "Chat", stream: "Chat", doc_review: "Rà soát" };
const RANGES = [7, 14, 30, 90];

const usd = (v: number, d?: number) => {
  if (d === undefined && v > 0 && v < 0.00001) return "<$0.00001";
  const digits = d ?? (v === 0 ? 2 : Math.abs(v) < 0.01 ? 5 : Math.abs(v) < 1 ? 4 : 2);
  return `$${v.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits })}`;
};
const NO_PRICE = "chưa có giá";
/** Tiền của một nhóm lượt gọi: lượt không có giá không được hiện thành $0. */
const cost = (v: number, unpriced: number) => (!unpriced ? usd(v) : v > 0 ? `${usd(v)} + ${unpriced} lượt ${NO_PRICE}` : NO_PRICE);
const via = (provider: string) => (provider === "gateway" ? " · qua gateway" : "");
const num = (v: number) => Math.round(v).toLocaleString("vi-VN");
const compact = (v: number) => (v >= 1e6 ? `${(v / 1e6).toFixed(1)}M` : v >= 1e3 ? `${(v / 1e3).toFixed(1)}k` : `${Math.round(v)}`);
const pct = (v: number | null) => (v === null || Number.isNaN(v) ? "—" : `${(v * 100).toFixed(0)}%`);
const dayLabel = (d: string) => { const [, m, dd] = d.split("-"); return `${dd}/${m}`; };

function Stat({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <Card className="min-w-0">
      <div className="text-xs" style={{ color: "var(--text-secondary)" }}>{label}</div>
      <div className="mt-1 text-2xl font-semibold tabular-nums">{value}</div>
      {sub && <div className="mt-0.5 text-xs" style={{ color: "var(--text-muted)" }}>{sub}</div>}
    </Card>
  );
}

/** Cột chi phí theo ngày (một chuỗi), hover mỗi cột → tooltip. Ngày không có dữ liệu = 0. */
function DailyBars({ days, since, n }: { days: Day[]; since: string; n: number }) {
  const ref = useRef<HTMLDivElement>(null);
  const [w, setW] = useState(640);
  const [hover, setHover] = useState<number | null>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const ro = new ResizeObserver(([e]) => setW(Math.max(280, e.contentRect.width)));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const byDay = new Map(days.map((d) => [d.day, d]));
  const start = new Date(`${since}T00:00:00Z`);
  const series = Array.from({ length: n }, (_, i) => {
    const key = new Date(start.getTime() + i * 86400000).toISOString().slice(0, 10);
    return byDay.get(key) ?? { day: key, usd: 0, usd_questions: 0, calls: 0, questions: 0, tokens_in: 0, cached_in: 0, tokens_out: 0 };
  });
  const h = 200, ml = 56, mr = 8, mt = 10, mb = 24;
  const iw = w - ml - mr, ih = h - mt - mb;
  const max = Math.max(...series.map((d) => d.usd), 0);
  const step = max > 0 ? niceStep(max / 4) : 0.01;
  const top = max > 0 ? Math.ceil(max / step) * step : step * 4;
  const ticks = Array.from({ length: Math.round(top / step) + 1 }, (_, i) => i * step);
  const slot = iw / series.length;
  const bw = Math.max(2, Math.min(28, slot - 2));  // khe 2px giữa các cột
  const sy = (v: number) => mt + ih - (v / top) * ih;
  const every = Math.max(1, Math.ceil(series.length / Math.max(2, Math.floor(iw / 48))));
  const hd = hover !== null ? series[hover] : null;

  return (
    <div ref={ref} className="relative w-full min-w-0">
      <svg width={w} height={h} role="img" aria-label={`Chi phí theo ngày, ${n} ngày`} className="block">
        {ticks.map((t) => (
          <g key={t}>
            <line x1={ml} x2={w - mr} y1={sy(t)} y2={sy(t)} stroke="var(--border)" strokeWidth={1} />
            <text x={ml - 8} y={sy(t)} dy="0.32em" textAnchor="end" fontSize={11} fill="var(--text-muted)">{usd(t, t && t < 0.1 ? 3 : 2)}</text>
          </g>
        ))}
        {series.map((d, i) => {
          const x = ml + i * slot + (slot - bw) / 2;
          const y = sy(d.usd), bh = mt + ih - y;
          const r = Math.min(4, bw / 2, bh);
          return (
            <g key={d.day} onPointerEnter={() => setHover(i)} onPointerLeave={() => setHover(null)}>
              <rect x={ml + i * slot} y={mt} width={slot} height={ih} fill="transparent" />
              {bh > 0.5 && (
                <path fill="var(--accent)" opacity={hover === null || hover === i ? 1 : 0.55}
                  d={`M${x},${mt + ih}V${y + r}Q${x},${y} ${x + r},${y}H${x + bw - r}Q${x + bw},${y} ${x + bw},${y + r}V${mt + ih}Z`} />
              )}
              {i % every === 0 && (
                <text x={x + bw / 2} y={h - 6} fontSize={11} textAnchor="middle" fill="var(--text-muted)">{dayLabel(d.day)}</text>
              )}
            </g>
          );
        })}
      </svg>
      {hd && hover !== null && (
        <div className="pointer-events-none absolute z-10 rounded-lg px-2.5 py-1.5 text-xs shadow-sm"
          style={{ left: Math.min(Math.max(ml + hover * slot + slot / 2 - 90, 0), w - 180), top: 0, width: 180,
            background: "var(--bg-surface)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" }}>
          <div style={{ color: "var(--text-muted)" }}>{dayLabel(hd.day)}</div>
          <div className="font-semibold">{usd(hd.usd)}</div>
          <div style={{ color: "var(--text-secondary)" }}>{num(hd.questions)} câu hỏi · {num(hd.calls)} lượt gọi</div>
          <div style={{ color: "var(--text-secondary)" }}>Trả lời câu hỏi: {usd(hd.usd_questions)}</div>
        </div>
      )}
    </div>
  );
}

function niceStep(raw: number) {
  const mag = 10 ** Math.floor(Math.log10(raw));
  return [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? raw;
}

function ShareBar({ frac }: { frac: number }) {
  return (
    <div className="h-1.5 w-full rounded-full" style={{ background: "var(--status-bg)" }}>
      <div className="h-1.5 rounded-full" style={{ width: `${Math.max(frac * 100, frac > 0 ? 2 : 0)}%`, background: "var(--accent)" }} />
    </div>
  );
}

function RequestCalls({ id }: { id: string }) {
  const api = useAdminFetch();
  const [calls, setCalls] = useState<Call[] | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    api<{ calls: Call[] }>(`usage/request/${encodeURIComponent(id)}`).then((d) => setCalls(d.calls)).catch((e) => setErr(String(e.message ?? e)));
  }, [api, id]);
  if (err) return <div className="text-xs" style={{ color: "var(--danger-text)" }}>{err}</div>;
  if (!calls) return <div className="text-xs" style={{ color: "var(--text-muted)" }}>Đang tải…</div>;
  return (
    <table className="w-full text-xs tabular-nums">
      <thead style={{ color: "var(--text-muted)" }}>
        <tr><th className="py-1 text-left font-normal">Lúc</th><th className="text-left font-normal">Chức năng</th>
          <th className="text-right font-normal">Vào (cache)</th><th className="text-right font-normal">Ra</th>
          <th className="text-right font-normal">ms</th><th className="text-right font-normal">USD</th></tr>
      </thead>
      <tbody>
        {calls.filter((c) => c.feature !== "semantic_cache").map((c, i) => (
          <tr key={i} style={{ borderTop: "1px solid var(--border)", color: c.ok ? undefined : "var(--danger-text)" }}>
            <td className="py-1">{fmtTime(c.ts, { timeStyle: "medium" })}</td>
            <td>{FEATURE[c.feature] ?? c.feature} <span style={{ color: "var(--text-muted)" }}>{c.model}{via(c.provider)}</span></td>
            <td className="text-right">{num(c.tokens_in)}{c.cached_in ? ` (${num(c.cached_in)})` : ""}</td>
            <td className="text-right">{num(c.tokens_out)}</td>
            <td className="text-right">{c.latency_ms ?? "—"}</td>
            <td className="text-right">{c.usd !== null ? usd(c.usd) : c.ok ? NO_PRICE : "—"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function UsageTab() {
  const api = useAdminFetch();
  const [days, setDays] = useState(14);
  const [data, setData] = useState<Summary | null>(null);
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(false);
  const [open, setOpen] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setErr("");
    try { setData(await api<Summary>(`usage?days=${days}`)); }
    catch (e) { setErr(e instanceof Error ? e.message : String(e)); }
    finally { setLoading(false); }
  }, [api, days]);
  useEffect(() => { load(); }, [load]);

  const t = data?.totals;
  const featTotal = data ? data.by_feature.reduce((s, f) => s + f.usd, 0) : 0;
  const unpriced = data ? data.by_feature.filter((f) => f.unpriced > 0) : [];
  const histMax = data ? Math.max(1, ...data.per_question.agent_calls_hist.map((h) => h.n)) : 1;

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center gap-2">
        <div className="inline-flex rounded-lg p-0.5" style={{ border: "1px solid var(--border-strong)" }} role="group" aria-label="Khoảng thời gian">
          {RANGES.map((r) => (
            <button key={r} onClick={() => setDays(r)} aria-pressed={days === r}
              className="rounded-md px-2.5 py-1 text-sm"
              style={{ background: days === r ? "var(--accent-light)" : "transparent",
                color: days === r ? "var(--accent-text)" : "var(--text-secondary)", fontWeight: days === r ? 600 : 400 }}>
              {r} ngày
            </button>
          ))}
        </div>
        <Button onClick={load} disabled={loading}><RefreshCw size={14} className={loading ? "animate-spin" : ""} aria-hidden />Tải lại</Button>
        {data && <span className="text-xs" style={{ color: "var(--text-muted)" }}>Từ {dayLabel(data.since)} · giờ Việt Nam</span>}
      </div>

      {err && <Notice tone="warn">{err}</Notice>}
      {data && t && (
        <>
          {t.calls === 0 && <Notice tone="muted">Chưa có lượt gọi API nào được ghi trong khoảng này. Số liệu bắt đầu có từ khi bản đo chi phí được triển khai.</Notice>}
          {unpriced.length > 0 && (
            <Notice tone="warn">
              Chưa có giá cho: {[...new Set(unpriced.map((f) => f.model))].join(", ")}. Các lượt này không nằm trong tổng chi phí. Thêm giá ở tab Đánh giá &amp; test → Bảng giá.
            </Notice>
          )}

          <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
            <Stat label={`Tổng chi phí ${data.days} ngày`} value={usd(t.usd, 2)} sub={`${num(t.calls)} lượt gọi API`} />
            <Stat label="Trung bình / câu hỏi" value={usd(data.per_question.avg_usd)}
              sub={`${num(data.per_question.n)} câu · cao nhất ${usd(data.per_question.max_usd)}`} />
            <Stat label="Cache câu trả lời trúng" value={pct(data.cache.lookups ? data.cache.hits / data.cache.lookups : null)}
              sub={`${num(data.cache.hits)}/${num(data.cache.lookups)} lần tra`} />
            <Stat label="Token vào được prompt cache" value={pct(t.cached_ratio)}
              sub={`${compact(t.cached_in)}/${compact(t.tokens_in)} token vào · ${compact(t.tokens_out)} ra`} />
          </div>

          <Card>
            <div className="mb-2 text-sm font-medium">Chi phí theo ngày</div>
            <DailyBars days={data.by_day} since={data.since} n={data.days} />
          </Card>

          <Card>
            <div className="mb-2 text-sm font-medium">Theo chức năng</div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm tabular-nums">
                <thead className="text-xs" style={{ color: "var(--text-muted)" }}>
                  <tr>
                    <th className="py-1.5 text-left font-normal">Chức năng</th>
                    <th className="text-right font-normal">Lượt</th>
                    <th className="text-right font-normal">Token vào</th>
                    <th className="text-right font-normal">Cache</th>
                    <th className="text-right font-normal">Token ra</th>
                    <th className="text-right font-normal">TB ms</th>
                    <th className="text-right font-normal">USD</th>
                    <th className="w-28 pl-3 text-left font-normal">Tỉ trọng</th>
                  </tr>
                </thead>
                <tbody>
                  {data.by_feature.map((f) => (
                    <tr key={`${f.feature}|${f.provider}|${f.model}`} style={{ borderTop: "1px solid var(--border)" }}>
                      <td className="py-1.5">
                        {FEATURE[f.feature] ?? f.feature}
                        <div className="text-xs" style={{ color: "var(--text-muted)" }}>
                          {f.model}{via(f.provider)}{f.errors ? ` · ${f.errors} lỗi` : ""}
                          {f.feature === "web_search" ? ` · ${num(f.units)} credit` : f.feature === "tts" ? ` · ${compact(f.units)} ký tự`
                            : f.feature === "stt" ? ` · ${(f.units / 60).toFixed(1)} phút` : ""}
                        </div>
                      </td>
                      <td className="text-right">{num(f.calls)}</td>
                      <td className="text-right">{compact(f.tokens_in)}</td>
                      <td className="text-right">{f.tokens_in ? pct(f.cached_in / f.tokens_in) : "—"}</td>
                      <td className="text-right">{compact(f.tokens_out)}</td>
                      <td className="text-right">{f.avg_ms === null ? "—" : num(f.avg_ms)}</td>
                      <td className="text-right font-medium">{cost(f.usd, f.unpriced)}</td>
                      <td className="pl-3"><ShareBar frac={featTotal ? f.usd / featTotal : 0} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          <div className="grid gap-4 md:grid-cols-[1fr_2fr]">
            <Card>
              <div className="text-sm font-medium">Số lượt gọi agent mỗi câu hỏi</div>
              <div className="mb-3 text-xs" style={{ color: "var(--text-muted)" }}>
                TB {data.per_question.avg_agent_calls.toFixed(1)} lượt · {compact(data.per_question.avg_agent_tokens_in)} token vào / câu
              </div>
              <div className="flex flex-col gap-1.5">
                {data.per_question.agent_calls_hist.map((h) => (
                  <div key={h.agent_calls} className="grid grid-cols-[4.5rem_1fr_3rem] items-center gap-2 text-xs tabular-nums">
                    <span style={{ color: "var(--text-secondary)" }}>{h.agent_calls === 0 ? "0 (cache)" : `${h.agent_calls} lượt`}</span>
                    <ShareBar frac={h.n / histMax} />
                    <span className="text-right">{num(h.n)}</span>
                  </div>
                ))}
                {data.per_question.agent_calls_hist.length === 0 && <span className="text-xs" style={{ color: "var(--text-muted)" }}>Chưa có câu hỏi.</span>}
              </div>
            </Card>

            <Card className="min-w-0">
              <div className="mb-2 text-sm font-medium">Yêu cầu tốn nhất</div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm tabular-nums">
                  <thead className="text-xs" style={{ color: "var(--text-muted)" }}>
                    <tr><th className="py-1.5 text-left font-normal">Lúc</th><th className="text-left font-normal">Loại</th>
                      <th className="text-right font-normal">Agent</th><th className="text-right font-normal">Token vào</th>
                      <th className="text-right font-normal">USD</th></tr>
                  </thead>
                  <tbody>
                    {data.top_requests.map((r) => (
                      <Fragment key={r.request_id}>
                        <tr className="cursor-pointer hover:opacity-80" style={{ borderTop: "1px solid var(--border)" }}
                          onClick={() => setOpen(open === r.request_id ? null : r.request_id)} aria-expanded={open === r.request_id}>
                          <td className="py-1.5">{fmtTime(r.ts)}</td>
                          <td>{ENDPOINT[r.endpoint ?? ""] ?? r.endpoint}</td>
                          <td className="text-right">{r.agent_calls}</td>
                          <td className="text-right">{compact(r.tokens_in)}</td>
                          <td className="text-right font-medium">{cost(r.usd, r.unpriced)}</td>
                        </tr>
                        {open === r.request_id && (
                          <tr><td colSpan={5} className="pb-3"><RequestCalls id={r.request_id} /></td></tr>
                        )}
                      </Fragment>
                    ))}
                  </tbody>
                </table>
                {data.top_requests.length === 0 && <span className="text-xs" style={{ color: "var(--text-muted)" }}>Chưa có yêu cầu.</span>}
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
