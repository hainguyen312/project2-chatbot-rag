"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { Check, LoaderCircle, TriangleAlert, X, ZoomIn } from "lucide-react";
import { HopThoai } from "@/components/chat/HopThoai";
import {
  conLai, dienSan, type GoiY, guiXacNhan, HET_HAN, type LuaChon, mucGui, type PrepareCoVung, taiAnhVung, taiGoiY, tenO,
  TEN_TRANG_THAI, type VungXacNhan,
} from "@/lib/handwriting";
import { kiemTraCheo } from "@/lib/kiem-tra-cheo";

/**
 * Đọc và xác nhận chữ viết tay của bản scan, dùng chung cho rà soát hợp đồng và sửa file tải lên (03-thiet-ke.md mục 9).
 * Mỗi ô một ảnh cắt đúng một dòng. Máy đọc sẵn vào ô nhưng ô chỉ có giá trị khi người dùng bấm "Đúng", tự sửa rồi xác
 * nhận, hoặc bấm "Không đọc được". Không có nút xác nhận tất cả.
 */
export function XacNhanVietTay({ prep, busy, getToken, onApplied, onChoLuu, cauConLai }: {
  prep: PrepareCoVung; busy: boolean; getToken: () => Promise<string | null>;
  onApplied: (next: PrepareCoVung) => void;
  /** Số chỗ đã xác nhận trên màn nhưng chưa lưu */
  onChoLuu?: (n: number) => void;
  /** Nói rõ chỗ chưa xác nhận thì sao, tuỳ nơi dùng */
  cauConLai: string;
}) {
  const vung = useMemo(() => prep.vung_can_xac_nhan ?? [], [prep.vung_can_xac_nhan]);
  const [anh, setAnh] = useState<Record<number, string | null>>({});
  const [goiY, setGoiY] = useState<Record<string, GoiY | null>>({});
  const [dangDoc, setDangDoc] = useState(false);
  const [go, setGo] = useState<Record<number, string>>({});            // chữ người dùng tự gõ, không bao giờ bị máy ghi đè
  const [chon, setChon] = useState<Record<number, LuaChon>>({});
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [hetHan, setHetHan] = useState(false);
  const [xem, setXem] = useState<{ id: number; ten: string } | null>(null);
  const o = useRef<Record<number, HTMLInputElement | null>>({}), nutLuu = useRef<HTMLButtonElement>(null);
  const urls = useRef<Record<number, string>>({}), nhapSau = useRef<string | null>(null);

  // Bản nháp mới do chính màn này lưu thì giữ ảnh và chữ đang gõ dở; bản nháp của file khác thì bắt đầu lại.
  useEffect(() => {
    const tiep = nhapSau.current === prep.draft_id;
    nhapSau.current = null;
    if (!tiep) {
      Object.values(urls.current).forEach((u) => URL.revokeObjectURL(u));
      urls.current = {};
      setAnh({}); setGoiY({}); setGo({});
    } else setGo((g) => Object.fromEntries(Object.entries(g).filter(([id]) => vung.find((v) => v.id === Number(id))?.trang_thai === "chua_xac_nhan")));
    setChon({}); setErr(null); setHetHan(false);
    const t = setTimeout(() => setHetHan(true), Math.min((prep.het_han_sau_giay || 1800) * 1000, 2 ** 31 - 1));
    return () => clearTimeout(t);
  }, [prep.draft_id, prep.het_han_sau_giay, vung]);
  useEffect(() => () => { Object.values(urls.current).forEach((u) => URL.revokeObjectURL(u)); urls.current = {}; }, []);

  // Ảnh cắt: tải bằng fetch (cần token), giữ object URL trong bộ nhớ trang
  useEffect(() => {
    let huy = false;
    (async () => {
      const token = await getToken();
      for (const v of vung) {
        if (huy) return;
        if (urls.current[v.id]) continue;
        const u = await taiAnhVung(prep.draft_id, v.id, token).catch(() => null);
        if (huy) { if (u) URL.revokeObjectURL(u); return; }
        if (u) urls.current[v.id] = u;
        setAnh((a) => ({ ...a, [v.id]: u }));
      }
    })();
    return () => { huy = true; };
  }, [prep.draft_id, vung, getToken]);

  // VietOCR (cờ backend) chạy sau khi màn đã hiện. Không có mô hình, lỗi hay quá giờ thì ô trống, không báo lỗi.
  useEffect(() => {
    if (!prep.goi_y_chu || !vung.some((v) => v.trang_thai === "chua_xac_nhan")) return;
    let huy = false;
    setDangDoc(true);
    (async () => {
      const g = await taiGoiY(prep.draft_id, await getToken()).catch((): Record<string, GoiY | null> => ({}));
      if (huy) return;
      setGoiY((c) => ({ ...c, ...g })); setDangDoc(false);
    })();
    return () => { huy = true; setDangDoc(false); };
  }, [prep.draft_id, prep.goi_y_chu, vung, getToken]);

  const chu = (v: VungXacNhan) => go[v.id] ?? dienSan(v, goiY[v.id]);
  const suaLai = new Set(vung.filter((v) => v.trang_thai !== "chua_xac_nhan" && !chon[v.id] && go[v.id] !== undefined).map((v) => v.id));
  const xong = (v: VungXacNhan, c: Record<number, LuaChon> = chon) => !!c[v.id] || (v.trang_thai !== "chua_xac_nhan" && !suaLai.has(v.id));
  const boQua = (v: VungXacNhan) => (chon[v.id] ? chon[v.id].trang_thai === "bo_qua" : v.trang_thai === "bo_qua" && !suaLai.has(v.id));
  const items = mucGui(vung, chon, suaLai), choLuu = items.length;
  const soXong = vung.filter((v) => xong(v)).length, soBo = vung.filter(boQua).length;
  const canhBao = kiemTraCheo(vung.map((v) => ({ nhan: v.nhan ?? "", chu: boQua(v) ? "" : chu(v) })));
  const con = conLai(vung.filter((v) => !xong(v)).map((v) => ({ ...v, trang_thai: "chua_xac_nhan" as const })));
  const off = busy || saving || hetHan;

  const bao = useRef(onChoLuu);
  useEffect(() => { bao.current = onChoLuu; });
  useEffect(() => { bao.current?.(choLuu); }, [choLuu]);
  useEffect(() => () => bao.current?.(0), []);

  function dat(v: VungXacNhan, trang_thai: LuaChon["trang_thai"], sangO: boolean) {
    if (off || (trang_thai === "xac_nhan" && !chu(v).trim())) return;
    const moi = { ...chon, [v.id]: { trang_thai, chu: trang_thai === "bo_qua" ? "" : chu(v) } };
    setChon(moi);
    if (!sangO) return;
    const i = vung.indexOf(v), ke = [...vung.slice(i + 1), ...vung.slice(0, i)].find((x) => !xong(x, moi));
    // Đợi vẽ xong: nút Lưu lúc này có thể còn đang tắt
    setTimeout(() => {
      const el = ke ? o.current[ke.id] : nutLuu.current;
      el?.focus({ preventScroll: true });
      (el?.closest("li") ?? el)?.scrollIntoView?.({ block: "nearest" });
    }, 0);
  }

  async function luu() {
    if (!choLuu || off) return;
    setSaving(true); setErr(null);
    try {
      const next = await guiXacNhan(prep.draft_id, items, await getToken());
      nhapSau.current = next.draft_id;
      onApplied(next);
    } catch (e) {
      const m = e instanceof Error ? e.message : "Không lưu được xác nhận, vui lòng thử lại";
      if (/hết hạn/.test(m)) setHetHan(true); else setErr(m);
    } finally {
      setSaving(false);
    }
  }

  if (!vung.length) return null;
  return (
    <div>
      {hetHan && (
        <p role="alert" className="mb-3 rounded-lg px-3 py-2 text-sm" style={{ background: "var(--danger-bg)", border: "1px solid var(--danger-border)", color: "var(--danger-text)" }}>{HET_HAN}</p>
      )}
      <ol className="flex flex-col gap-3">
        {vung.map((v, i) => (
          <O key={v.id} v={v} ten={tenO(v, i + 1)} stt={i + 1} anh={anh[v.id]} g={goiY[v.id]} dangDoc={dangDoc && goiY[v.id] === undefined}
            chu={chu(v)} tuGo={go[v.id] !== undefined} xong={xong(v)} boQua={boQua(v)} canhBao={canhBao[i]} off={off}
            refO={(el) => { o.current[v.id] = el; }}
            onGo={(s) => { setGo((x) => ({ ...x, [v.id]: s })); setChon((c) => { const r = { ...c }; delete r[v.id]; return r; }); }}
            onDat={(t, sang) => dat(v, t, sang)}
            onXem={() => setXem({ id: v.id, ten: tenO(v, i + 1) })} />
        ))}
      </ol>
      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0 flex-1 basis-48 text-xs leading-relaxed" style={{ color: "var(--text-secondary)" }}>
          <p role="status" className="text-sm font-medium" style={{ color: con.tong ? "var(--text-primary)" : "var(--ok-text)" }}>
            Đã xác nhận {soXong}/{vung.length}{soBo ? ` (${soBo} chỗ không đọc được)` : ""}
          </p>
          <p>{con.tong ? cauConLai : choLuu ? "Bấm lưu để dùng các chỗ vừa xác nhận." : "Đã xử lý hết các chỗ viết tay."}</p>
        </div>
        <button ref={nutLuu} type="button" onClick={luu} disabled={off || !choLuu}
          className="inline-flex min-h-10 items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium outline-none transition-opacity hover:opacity-90 focus-visible:shadow-[var(--focus-ring)] disabled:cursor-not-allowed disabled:opacity-50"
          style={{ background: "var(--accent)", color: "var(--text-on-accent)" }}>
          {saving ? <LoaderCircle size={16} className="animate-spin" aria-hidden /> : <Check size={16} aria-hidden />}
          {saving ? "Đang lưu…" : choLuu ? `Lưu ${choLuu} chỗ` : "Lưu"}
        </button>
      </div>
      {err && <p role="alert" className="mt-2 text-sm" style={{ color: "var(--danger-text)" }}>{err}</p>}
      {xem && anh[xem.id] && (
        <HopThoai ten={xem.ten} rong onDong={() => setXem(null)} cacNut={null}>
          <div className="overflow-x-auto rounded-lg" style={{ background: "var(--bg-base)" }}>
            {/* eslint-disable-next-line @next/next/no-img-element -- object URL trong bộ nhớ trang */}
            <img src={anh[xem.id]!} alt={`Ảnh phóng to: ${xem.ten}`} className="block h-auto min-w-full max-w-none" />
          </div>
        </HopThoai>
      )}
    </div>
  );
}

const nutO = "inline-flex min-h-10 whitespace-nowrap items-center justify-center gap-1.5 rounded-lg px-3 text-sm outline-none focus-visible:shadow-[var(--focus-ring)] disabled:cursor-not-allowed disabled:opacity-50";

function O({ v, ten, stt, anh, g, dangDoc, chu, tuGo, xong, boQua, canhBao, off, refO, onGo, onDat, onXem }: {
  v: VungXacNhan; ten: string; stt: number; anh: string | null | undefined; g: GoiY | null | undefined; dangDoc: boolean;
  chu: string; tuGo: boolean; xong: boolean; boQua: boolean; canhBao: string | null; off: boolean;
  refO: (el: HTMLInputElement | null) => void; onGo: (s: string) => void;
  onDat: (t: LuaChon["trang_thai"], sangO: boolean) => void; onXem: () => void;
}) {
  const id = `vung-${v.id}`;
  const mayDien = !xong && !tuGo && !!chu;                             // chữ trong ô là của máy, chưa ai xác nhận
  const ghi = mayDien ? "Máy đọc, chưa xác nhận" : dangDoc && !xong && !tuGo ? "Đang đọc..." : "";
  const khung = canhBao ? "var(--status-border)" : mayDien ? "var(--accent)" : "var(--border-strong)";
  return (
    <li className="min-w-0 rounded-lg p-3" style={{ border: `1px solid ${xong ? "var(--border)" : "var(--border-strong)"}` }}>
      <div className="flex items-start justify-between gap-2">
        <label htmlFor={id} className="min-w-0 break-words text-sm font-medium">{ten}<span className="sr-only">, ô {stt}</span></label>
        <span className="shrink-0 rounded px-1.5 py-0.5 text-xs"
          style={xong && !boQua ? { background: "var(--ok-bg)", color: "var(--ok-text)" } : { border: "1px solid var(--border)", color: "var(--text-secondary)" }}>
          {boQua ? TEN_TRANG_THAI.bo_qua : xong ? TEN_TRANG_THAI.xac_nhan : TEN_TRANG_THAI.chua_xac_nhan}
        </span>
      </div>
      {anh ? (
        <button type="button" onClick={onXem} aria-label={`Phóng to ảnh: ${ten}`}
          className="group relative mt-2 block w-full cursor-zoom-in overflow-hidden rounded outline-none focus-visible:shadow-[var(--focus-ring)]" style={{ background: "var(--bg-base)" }}>
          {/* eslint-disable-next-line @next/next/no-img-element -- object URL trong bộ nhớ trang, next/image không tối ưu được */}
          <img src={anh} alt={`Ảnh chữ viết tay: ${ten}`} className="block h-auto max-h-40 w-auto max-w-full" />
          <span aria-hidden className="absolute bottom-1 right-1 hidden rounded p-1 group-hover:block" style={{ background: "var(--bg-surface)", color: "var(--text-secondary)" }}><ZoomIn size={14} /></span>
        </button>
      ) : <p className="mt-2 rounded px-3 py-4 text-xs" style={{ background: "var(--bg-base)", color: "var(--text-muted)" }}>{anh === null ? "Không tải được ảnh." : "Đang tải ảnh…"}</p>}
      <input id={id} ref={refO} value={chu} onChange={(e) => onGo(e.target.value)} disabled={off} maxLength={300} autoComplete="off" enterKeyHint="next"
        placeholder={boQua ? "" : "Gõ đúng chữ trong ảnh"} aria-describedby={`${id}-ghi${canhBao ? ` ${id}-canh` : ""}`}
        onKeyDown={(e) => {
          if (e.key !== "Enter" || e.nativeEvent.isComposing) return;   // bộ gõ tiếng Việt cũng dùng Enter để chốt chữ
          e.preventDefault(); onDat("xac_nhan", true);
        }}
        className="mt-2 w-full min-w-0 rounded-lg px-3 py-2 text-base outline-none focus:shadow-[var(--focus-ring)] sm:text-sm"
        style={{ background: mayDien ? "var(--accent-light)" : "var(--bg-input)", border: `1px ${mayDien ? "dashed" : "solid"} ${khung}`, color: "var(--text-primary)" }} />
      <p id={`${id}-ghi`} className="mt-1 text-xs leading-relaxed empty:hidden" style={{ color: "var(--text-secondary)" }}>
        {ghi}{mayDien && g?.doc_kem ? <strong className="ml-1.5 font-semibold" style={{ color: "var(--danger-text)" }}>Dễ sai</strong> : null}
      </p>
      {canhBao && (
        <p id={`${id}-canh`} className="mt-1.5 flex items-start gap-1.5 rounded-md px-2 py-1.5 text-xs leading-relaxed"
          style={{ background: "var(--status-bg)", border: "1px solid var(--status-border)", color: "var(--status-text)" }}>
          <TriangleAlert size={14} className="mt-0.5 shrink-0" aria-hidden /><span>{canhBao} Bạn xem lại ảnh.</span>
        </p>
      )}
      <div className="mt-2 flex flex-wrap gap-2">
        <button type="button" disabled={off || !chu.trim() || (xong && !boQua)} onClick={(e) => onDat("xac_nhan", e.detail === 0)} aria-label={`${mayDien ? "Đúng" : "Xác nhận"}: ${ten}`}
          className={`${nutO} flex-1 font-medium sm:flex-none`} style={{ background: "var(--accent-light)", border: "1px solid var(--accent)", color: "var(--accent-text)" }}>
          <Check size={15} aria-hidden />{mayDien ? "Đúng" : "Xác nhận"}
        </button>
        <button type="button" disabled={off || boQua} onClick={(e) => onDat("bo_qua", e.detail === 0)} aria-label={`Không đọc được: ${ten}`}
          className={`${nutO} flex-1 sm:flex-none`} style={{ border: "1px solid var(--border-strong)", color: "var(--text-primary)" }}>
          <X size={15} aria-hidden />Không đọc được
        </button>
      </div>
    </li>
  );
}
