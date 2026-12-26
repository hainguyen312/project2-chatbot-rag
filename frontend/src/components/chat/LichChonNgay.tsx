"use client";
/**
 * Lịch chọn ngày của thẻ điền: tiếng Việt, tuần bắt đầu từ thứ Hai, làm mờ ngày mẫu không nhận. Người dùng vẫn gõ được ở ô chữ.
 * Bàn phím theo mẫu lưới ngày của ARIA: mũi tên, Home/End, PageUp/PageDown (kèm Shift: năm), Enter, Esc.
 */
import { useEffect, useId, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { CalendarDays, ChevronDown, ChevronLeft, ChevronRight } from "lucide-react";
import { congThang, homNay, ngayISO, vietNgay, type GioiHan } from "@/lib/draft-form";

const THU = [["T2", "Thứ Hai"], ["T3", "Thứ Ba"], ["T4", "Thứ Tư"], ["T5", "Thứ Năm"], ["T6", "Thứ Sáu"], ["T7", "Thứ Bảy"], ["CN", "Chủ Nhật"]];
const congNgay = (s: string, n: number) => new Date(Date.parse(s) + n * 864e5).toISOString().slice(0, 10);
/** 0: thứ Hai … 6: Chủ Nhật. */
const thu = (s: string) => (new Date(s).getUTCDay() + 6) % 7;
const nhanNgay = (s: string) => `${THU[thu(s)][1]}, ${vietNgay(s)}`;

const nutNho = "inline-flex h-9 items-center justify-center rounded-full outline-none transition-colors hover:bg-[var(--bg-hover)] focus-visible:shadow-[var(--focus-ring)] disabled:pointer-events-none disabled:opacity-35 any-pointer-coarse:h-10";

export function LichChonNgay({ ten, iso, gioiHan, onChon }: { ten: string; iso: string; gioiHan: GioiHan; onChon: (iso: string) => void }) {
  const nutMo = useRef<HTMLButtonElement>(null);
  const [mo, setMo] = useState(false);
  const nhan = `Chọn ${ten.toLowerCase()} trên lịch`;
  const dong = (veNut: boolean) => { setMo(false); if (veNut) nutMo.current?.focus({ preventScroll: true }); };
  return (
    <>
      <button ref={nutMo} type="button" aria-label={nhan} title={nhan} aria-haspopup="dialog" aria-expanded={mo} onClick={() => setMo((m) => !m)}
        className="absolute right-0 top-0 inline-flex h-10 w-11 scroll-mb-32 scroll-mt-4 items-center justify-center rounded-lg outline-none hover:bg-[var(--bg-hover)] focus-visible:shadow-[var(--focus-ring)]">
        <CalendarDays size={16} aria-hidden />
      </button>
      {mo && <Bang nhan={nhan} iso={iso} gioiHan={gioiHan} neo={nutMo} onDong={dong} onChon={(s) => { onChon(s); dong(true); }} />}
    </>
  );
}

function Bang({ nhan, iso, gioiHan: { tu, den }, neo, onChon, onDong }: {
  nhan: string; iso: string; gioiHan: GioiHan; neo: React.RefObject<HTMLButtonElement | null>; onChon: (iso: string) => void; onDong: (veNut: boolean) => void;
}) {
  const id = useId(), hop = useRef<HTMLDivElement>(null), nay = homNay();
  const duoc = (s: string) => (!tu || s >= tu) && (!den || s <= den);
  /** Ngày đang trỏ; tháng đang xem là tháng của ngày này. */
  const [tro, setTro] = useState(() => iso || (tu && nay < tu ? tu : den && nay > den ? den : nay));
  const [xemThang, setXemThang] = useState(false);
  /** Đưa tiêu điểm vào ngày đang trỏ: lúc mở và khi đi bằng phím, không phải khi bấm nút đổi tháng. */
  const vaoNgay = useRef(true);
  const nam = Number(tro.slice(0, 4)), thang = Number(tro.slice(5, 7)), dau = `${tro.slice(0, 8)}01`;
  const soNgay = Number(congNgay(congThang(dau, 1), -1).slice(8));

  const den1 = (s: string, phim = false) => { if (!ngayISO(s)) return; vaoNgay.current = phim; setTro(s); };      // ngoài khoảng năm 1900 đến 2200 thì đứng yên

  // Đặt cạnh ô: phía dưới, thiếu chỗ thì phía trên; đi theo ô khi trang cuộn
  useLayoutEffect(() => {
    const dat = () => {
      const o = neo.current?.parentElement?.getBoundingClientRect(), h = hop.current;
      if (!o || !h) return;
      const cao = h.offsetHeight, le = 8, duoi = window.innerHeight - o.bottom, tren = duoi < cao + 2 * le && o.top > duoi;
      h.style.left = `${Math.max(le, Math.min(o.left, window.innerWidth - h.offsetWidth - le))}px`;
      h.style.top = `${Math.max(le, Math.min(tren ? o.top - cao - 6 : o.bottom + 6, window.innerHeight - cao - le))}px`;
    };
    // Cả trên lẫn dưới đều không đủ chỗ thì cuộn ô lên đầu, để lịch không che ô
    const o = neo.current?.parentElement?.getBoundingClientRect(), cao = (hop.current?.offsetHeight ?? 0) + 16;
    if (o && window.innerHeight - o.bottom < cao && o.top < cao) neo.current!.scrollIntoView({ block: "start" });
    dat();
    window.addEventListener("resize", dat);
    window.addEventListener("scroll", dat, true);
    return () => { window.removeEventListener("resize", dat); window.removeEventListener("scroll", dat, true); };
  }, [neo]);
  useEffect(() => {
    if (vaoNgay.current) hop.current?.querySelector<HTMLElement>("[data-ngay][tabindex='0']")?.focus({ preventScroll: true });
    vaoNgay.current = false;
  }, [tro, xemThang]);
  useEffect(() => {
    const ngoai = (e: PointerEvent) => { const t = e.target as Node; if (!hop.current?.contains(t) && !neo.current?.contains(t)) onDong(false); };
    document.addEventListener("pointerdown", ngoai);
    return () => document.removeEventListener("pointerdown", ngoai);
  }, [neo, onDong]);

  function phim(e: React.KeyboardEvent) {
    e.stopPropagation();                                      // khung xem trước cũng nghe Esc và Tab
    if (e.key === "Escape") { e.preventDefault(); onDong(true); return; }
    if (e.key === "Tab") {
      const xs = [...hop.current!.querySelectorAll<HTMLElement>("button:not(:disabled):not([tabindex='-1'])")], o = document.activeElement;
      if (o === (e.shiftKey ? xs[0] : xs.at(-1))) { e.preventDefault(); (e.shiftKey ? xs.at(-1) : xs[0])?.focus(); }
      return;
    }
    if (!(e.target as HTMLElement).dataset.ngay) return;
    const toi = { ArrowLeft: () => congNgay(tro, -1), ArrowRight: () => congNgay(tro, 1), ArrowUp: () => congNgay(tro, -7), ArrowDown: () => congNgay(tro, 7), Home: () => congNgay(tro, -thu(tro)),
      End: () => congNgay(tro, 6 - thu(tro)), PageUp: () => congThang(tro, e.shiftKey ? -12 : -1), PageDown: () => congThang(tro, e.shiftKey ? 12 : 1) }[e.key];
    if (toi) { e.preventDefault(); den1(toi(), true); }
  }

  const buoc = xemThang ? 12 : 1, donVi = xemThang ? "Năm" : "Tháng";
  const o = [...Array<null>(thu(dau)).fill(null), ...Array.from({ length: soNgay }, (_, i) => congNgay(dau, i))];
  const hang = Array.from({ length: 6 }, (_, i) => Array.from({ length: 7 }, (_, j) => o[i * 7 + j] ?? null));      // luôn sáu hàng: đổi tháng thì bảng không nhảy
  const khoang = tu && den ? `Từ ${vietNgay(tu)} đến ${vietNgay(den)}` : tu ? `Từ ${vietNgay(tu)} trở đi` : den ? `Đến hết ${vietNgay(den)}` : "";

  return createPortal(
    <div ref={hop} role="dialog" aria-modal="true" aria-label={nhan} aria-describedby={khoang ? `${id}-k` : undefined} onKeyDown={phim}
      className="anim-scale-in fixed z-[900] max-h-[calc(100dvh-1rem)] w-[19rem] max-w-[calc(100vw-1rem)] overflow-y-auto rounded-2xl p-3 any-pointer-coarse:w-[21rem]"
      style={{ background: "var(--bg-surface)", border: "1px solid var(--border)", color: "var(--text-primary)", boxShadow: "var(--shadow-pop)" }}>
      <div className="flex items-center justify-between gap-1">
        <button type="button" aria-label={`${donVi} trước`} disabled={!ngayISO(congThang(dau, -buoc))} onClick={() => den1(congThang(tro, -buoc))} className={`${nutNho} w-9 any-pointer-coarse:w-10`}><ChevronLeft size={18} aria-hidden /></button>
        <button type="button" aria-expanded={xemThang} aria-label={xemThang ? `Năm ${nam}, quay lại chọn ngày` : `Tháng ${thang} năm ${nam}, đổi tháng`} onClick={() => setXemThang((x) => !x)}
          className={`${nutNho} gap-1.5 whitespace-nowrap px-2 text-[15px] font-semibold`}>
          {xemThang ? `Năm ${nam}` : `Tháng ${thang}, ${nam}`}<ChevronDown size={15} aria-hidden className={`transition-transform ${xemThang ? "rotate-180" : ""}`} />
        </button>
        <button type="button" aria-label={`${donVi} sau`} disabled={!ngayISO(congThang(dau, buoc))} onClick={() => den1(congThang(tro, buoc))} className={`${nutNho} w-9 any-pointer-coarse:w-10`}><ChevronRight size={18} aria-hidden /></button>
      </div>
      <p aria-live="polite" className="sr-only">{xemThang ? `Năm ${nam}` : `Tháng ${thang} năm ${nam}`}</p>

      {xemThang ? (
        <div className="mt-1 grid h-[15.5rem] grid-cols-3 content-evenly gap-1.5 any-pointer-coarse:h-[17rem]">
          {Array.from({ length: 12 }, (_, i) => {
            const d = `${tro.slice(0, 4)}-${String(i + 1).padStart(2, "0")}-01`, cuoi = congNgay(congThang(d, 1), -1), dang = iso.slice(0, 7) === d.slice(0, 7);
            return (
              <button key={d} type="button" aria-pressed={dang} disabled={!!((tu && cuoi < tu) || (den && d > den))}
                onClick={() => { den1(congThang(tro, i + 1 - thang), true); setXemThang(false); }}
                className="h-12 rounded-xl text-sm outline-none transition-colors hover:bg-[var(--bg-hover)] focus-visible:shadow-[var(--focus-ring)] disabled:pointer-events-none disabled:opacity-35"
                style={dang ? { background: "var(--accent)", color: "var(--text-on-accent)" } : d.slice(0, 7) === nay.slice(0, 7) ? { border: "1px solid var(--border-strong)" } : undefined}>Tháng {i + 1}</button>
            );
          })}
        </div>
      ) : (
        <table role="grid" aria-label={`Tháng ${thang} năm ${nam}`} className="mt-1 w-full table-fixed border-collapse text-sm">
          <thead><tr>{THU.map(([ngan, dai]) => <th key={ngan} scope="col" abbr={dai} className="h-8 text-xs font-medium" style={{ color: "var(--text-secondary)" }}>{ngan}</th>)}</tr></thead>
          <tbody>
            {hang.map((h, i) => (
              <tr key={i} className="h-9 any-pointer-coarse:h-10">
                {h.map((s, j) => {
                  if (!s) return <td key={j} />;
                  const chon = s === iso, co = duoc(s);
                  return (
                    <td key={j} aria-selected={chon} className="p-0 text-center">
                      <button type="button" data-ngay={s} tabIndex={s === tro ? 0 : -1} aria-label={`${nhanNgay(s)}${s === nay ? ", hôm nay" : ""}`} aria-current={s === nay ? "date" : undefined}
                        aria-disabled={!co || undefined} onClick={() => { if (co) onChon(s); }}
                        className={`relative inline-flex h-9 w-full max-w-9 items-center justify-center rounded-full tabular-nums outline-none transition-colors focus-visible:shadow-[var(--focus-ring)] any-pointer-coarse:h-10 any-pointer-coarse:max-w-10 ${co ? chon ? "" : "hover:bg-[var(--bg-hover)]" : "cursor-not-allowed line-through"} ${s === nay || chon ? "font-semibold" : ""}`}
                        style={chon ? { background: "var(--accent)", color: "var(--text-on-accent)" } : co ? undefined : { color: "var(--text-muted)", opacity: 0.6 }}>
                        {Number(s.slice(8))}
                        {s === nay && <span aria-hidden className="absolute bottom-1 h-1 w-1 rounded-full" style={{ background: "currentColor" }} />}
                      </button>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <div className="mt-2 flex items-center justify-between gap-2 pt-2" style={{ borderTop: "1px solid var(--border)" }}>
        <p id={`${id}-k`} className="min-w-0 px-1 text-xs" style={{ color: "var(--text-secondary)" }}>{khoang}</p>
        <span className="flex shrink-0 gap-1">
          {iso && <button type="button" className={`${nutNho} px-3 text-sm`} style={{ color: "var(--text-secondary)" }} onClick={() => onChon("")}>Xoá</button>}
          <button type="button" className={`${nutNho} px-3 text-sm font-medium`} disabled={!duoc(nay)} onClick={() => onChon(nay)}>Hôm nay</button>
        </span>
      </div>
    </div>, document.body);
}
