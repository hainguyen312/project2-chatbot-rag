"use client";
import { useEffect, useMemo, useState } from "react";
import { Check, LoaderCircle, PenLine, ScanText, X } from "lucide-react";
import {
  conLai, dienSan, type GoiY, guiXacNhan, laSo, LOAI_VUNG, type LuaChon, mucGui, type PrepareCoVung,
  taiAnhVung, taiGoiY, TEN_TRANG_THAI, type VungXacNhan,
} from "@/lib/handwriting";

/**
 * Xác nhận vùng chữ viết tay của bản scan/ảnh (bước 4b, 03-thiet-ke.md mục 9). Người dùng nhìn ảnh cắt rồi gõ/xác nhận
 * chữ, hoặc bấm "Không đọc được". Vùng chưa xác nhận không được làm căn cứ kết luận "trái luật".
 * Ô số không bao giờ điền sẵn; gợi ý máy đọc chỉ hiện cạnh ô.
 */
export function RegionsCard({ prep, busy, getToken, onApplied, soan }: {
  prep: PrepareCoVung; busy: boolean; getToken: () => Promise<string | null>;
  onApplied: (next: PrepareCoVung) => void;
  /** Dùng trước khi điền bảng soạn thảo: chỉ khác lời dẫn, vì ở đó không có kết luận rà soát. */
  soan?: boolean;
}) {
  const vung = useMemo(() => prep.vung_can_xac_nhan ?? [], [prep.vung_can_xac_nhan]);
  const [anh, setAnh] = useState<Record<number, string | null>>({});
  const [goiY, setGoiY] = useState<Record<string, GoiY | null>>({});
  const [nhap, setNhap] = useState<Record<number, string>>({});
  const [chon, setChon] = useState<Record<number, LuaChon>>({});
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [mo, setMo] = useState(() => vung.some((v) => v.trang_thai === "chua_xac_nhan"));

  // Ảnh cắt: tải bằng fetch (cần token), giữ object URL trong bộ nhớ trang, giải phóng khi đổi bản nháp
  useEffect(() => {
    let huy = false;
    const urls: string[] = [];
    (async () => {
      const token = await getToken();
      for (const v of vung) {
        const u = await taiAnhVung(prep.draft_id, v.id, token).catch(() => null);
        if (u) urls.push(u);
        if (huy) break;
        setAnh((a) => ({ ...a, [v.id]: u }));
      }
    })();
    return () => { huy = true; urls.forEach((u) => URL.revokeObjectURL(u)); setAnh({}); };
  }, [prep.draft_id, vung, getToken]);

  // Gợi ý VietOCR (cờ backend): gọi sau khi màn đã hiện, không chặn người dùng
  useEffect(() => {
    if (!prep.goi_y_chu || !vung.some((v) => v.trang_thai === "chua_xac_nhan")) return;
    let huy = false;
    (async () => {
      const g = await taiGoiY(prep.draft_id, await getToken()).catch((): Record<string, GoiY | null> => ({}));
      if (huy) return;
      setGoiY(g);
      setNhap((n) => {
        const out = { ...n };
        for (const v of vung) if (out[v.id] === undefined) {
          const s = dienSan(v, g[String(v.id)]);
          if (s) out[v.id] = s;
        }
        return out;
      });
    })();
    return () => { huy = true; };
  }, [prep.draft_id, prep.goi_y_chu, vung, getToken]);

  useEffect(() => {
    setChon({}); setErr(null);
    setNhap(Object.fromEntries(vung.map((v) => [v.id, dienSan(v, null)]).filter(([, s]) => s)));
  }, [vung]);

  const con = conLai(vung, chon);
  const items = mucGui(vung, chon);
  const daXong = vung.length - conLai(vung).tong;

  async function luu() {
    if (!items.length || saving) return;
    setSaving(true); setErr(null);
    try {
      onApplied(await guiXacNhan(prep.draft_id, items, await getToken()));
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Không lưu được xác nhận, vui lòng thử lại");
    } finally {
      setSaving(false);
    }
  }

  if (!vung.length) return null;
  const off = busy || saving;
  const field = "w-full rounded-lg px-3 py-2 text-sm outline-none focus:shadow-[var(--focus-ring)]";
  const fieldStyle = { background: "var(--bg-input)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" };

  return (
    <section className="anim-fade-up mt-6 rounded-xl p-4" aria-label="Xác nhận chữ viết tay"
      style={{ background: "var(--bg-surface)", border: "1px solid var(--border)" }}>
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="flex items-center gap-2 text-base font-semibold"><ScanText size={17} aria-hidden />Xác nhận chữ viết tay</h3>
          <p className="mt-1 text-xs leading-relaxed" style={{ color: "var(--text-muted)" }}>
            Bản scan có {vung.length} chỗ có thể là chữ viết tay hoặc đọc chưa rõ. Máy không đọc chắc chữ tay: hãy nhìn ảnh và
            gõ lại đúng chữ, hoặc chọn “Không đọc được”. {soan ? "Chỗ chưa xác nhận sẽ để trống trong bảng." : "Chỗ chưa xác nhận sẽ không được dùng để kết luận trái luật."}
          </p>
        </div>
        <button type="button" onClick={() => setMo((x) => !x)} aria-expanded={mo}
          className="shrink-0 rounded-md px-2 py-1 text-xs hover:bg-[var(--bg-hover)]" style={{ color: "var(--text-muted)" }}>
          {mo ? "Thu gọn" : `Mở (${daXong}/${vung.length} đã xử lý)`}
        </button>
      </div>

      {mo && (
        <ol className="mt-4 flex flex-col gap-3">
          {vung.map((v) => <VungItem key={v.id} v={v} soan={soan} anh={anh[v.id]} g={goiY[String(v.id)]} off={off}
            nhap={nhap[v.id] ?? ""} chon={chon[v.id]} field={field} fieldStyle={fieldStyle}
            onNhap={(s) => { setNhap((n) => ({ ...n, [v.id]: s })); setChon((c) => { const o = { ...c }; delete o[v.id]; return o; }); }}
            onChon={(c) => setChon((x) => { const o = { ...x }; if (c) o[v.id] = c; else delete o[v.id]; return o; })} />)}
        </ol>
      )}

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        <p className="text-xs leading-relaxed" role="status" style={{ color: con.tong ? "var(--text-secondary)" : "var(--ok-text)" }}>
          {con.tong
            ? `Còn ${con.tong} chỗ chưa xác nhận${con.so ? `, trong đó ${con.so} ô có vẻ là số (tiền, %, ngày)` : ""}. ${soan ? "Xác nhận xong thì bấm lưu." : "Bạn vẫn rà soát được; hệ thống coi các chỗ này là chưa đọc được."}`
            : "Đã xử lý hết các chỗ cần xác nhận."}
        </p>
        <button type="button" onClick={luu} disabled={off || !items.length}
          className="inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
          style={{ background: "var(--accent)", color: "var(--text-on-accent)" }}>
          {saving ? <LoaderCircle size={16} className="animate-spin" aria-hidden /> : <Check size={16} aria-hidden />}
          {saving ? "Đang cập nhật…" : `Lưu ${items.length || ""} xác nhận`.replace("  ", " ")}
        </button>
      </div>
      {err && <p role="alert" className="mt-2 text-xs" style={{ color: "var(--danger-text)" }}>{err}</p>}
    </section>
  );
}

function VungItem({ v, soan, anh, g, off, nhap, chon, field, fieldStyle, onNhap, onChon }: {
  v: VungXacNhan; soan?: boolean; anh: string | null | undefined; g: GoiY | null | undefined; off: boolean; nhap: string;
  chon: LuaChon | undefined; field: string; fieldStyle: React.CSSProperties;
  onNhap: (s: string) => void; onChon: (c: LuaChon | null) => void;
}) {
  const so = (g?.o_so ?? false) || laSo(v.chu_ocr);
  const trang = chon ? (chon.trang_thai === "bo_qua" ? "bo_qua" : "xac_nhan") : v.trang_thai;
  const id = `vung-${v.id}`;
  return (
    <li className="rounded-lg p-3" style={{ border: `1px solid ${trang === "chua_xac_nhan" ? "var(--border-strong)" : "var(--border)"}` }}>
      <div className="flex flex-wrap items-center gap-2 text-xs" style={{ color: "var(--text-muted)" }}>
        <span className="font-medium" style={{ color: "var(--text-secondary)" }}>Chỗ {v.id}</span>
        <span>· trang {v.trang + 1} · {LOAI_VUNG[v.loai]}{so ? " · ô số" : ""}</span>
        <span className="ml-auto rounded px-1.5 py-0.5" style={{ border: "1px solid var(--border)" }}>
          {chon ? (chon.trang_thai === "bo_qua" ? "Sẽ bỏ qua" : "Sẽ xác nhận") : TEN_TRANG_THAI[v.trang_thai]}
        </span>
      </div>
      <div className="mt-2 overflow-x-auto rounded" style={{ background: "var(--bg-base)" }}>
        {/* eslint-disable-next-line @next/next/no-img-element -- object URL trong bộ nhớ trang, next/image không tối ưu được */}
        {anh ? <img src={anh} alt={`Ảnh chỗ ${v.id}, trang ${v.trang + 1}`} className={soan ? "max-h-40 max-w-full" : "max-h-40 max-w-none"} />
          : <p className="px-3 py-4 text-xs" style={{ color: "var(--text-muted)" }}>{anh === null ? "Không tải được ảnh." : "Đang tải ảnh…"}</p>}
      </div>
      {(v.chu_ocr || g?.chu_may_doc) && (
        <p className="mt-2 text-xs leading-relaxed" style={{ color: "var(--text-muted)" }}>
          {soan ? "Gợi ý của máy, chưa được xác nhận" : "Máy đọc"}: {v.chu_ocr ? <q>{v.chu_ocr}</q> : null}
          {g?.chu_may_doc && g.chu_may_doc !== v.chu_ocr ? <> {v.chu_ocr ? "· " : ""}gợi ý <q>{g.chu_may_doc}</q>{g.doc_kem ? " (đọc kém)" : ""}</> : null}
          {so ? " — ô số: hãy tự gõ theo ảnh, máy hay đọc sai số." : " — chỉ để tham khảo, hãy đối chiếu ảnh."}
        </p>
      )}
      <div className="mt-2 flex flex-wrap items-center gap-2">
        <label htmlFor={id} className="sr-only">Chữ đúng ở chỗ {v.id}</label>
        <input id={id} value={nhap} onChange={(e) => onNhap(e.target.value)} disabled={off || chon?.trang_thai === "bo_qua"}
          maxLength={300} placeholder={so ? "Gõ đúng con số trong ảnh" : "Gõ đúng chữ trong ảnh"} inputMode={so ? "text" : undefined}
          className={`${field} min-w-[12rem] flex-1`} style={fieldStyle} />
        <button type="button" disabled={off || !nhap.trim()} onClick={() => onChon(chon?.trang_thai === "xac_nhan" ? null : { trang_thai: "xac_nhan", chu: nhap })}
          aria-pressed={chon?.trang_thai === "xac_nhan"}
          className="inline-flex h-9 items-center gap-1.5 rounded-lg px-3 text-sm disabled:opacity-50"
          style={{ border: `1px solid ${chon?.trang_thai === "xac_nhan" ? "var(--accent)" : "var(--border-strong)"}`,
            background: chon?.trang_thai === "xac_nhan" ? "var(--accent-light)" : "transparent" }}>
          <PenLine size={14} aria-hidden />Xác nhận
        </button>
        <button type="button" disabled={off} onClick={() => onChon(chon?.trang_thai === "bo_qua" ? null : { trang_thai: "bo_qua", chu: "" })}
          aria-pressed={chon?.trang_thai === "bo_qua"}
          className="inline-flex h-9 items-center gap-1.5 rounded-lg px-3 text-sm disabled:opacity-50"
          style={{ border: `1px solid ${chon?.trang_thai === "bo_qua" ? "var(--accent)" : "var(--border-strong)"}`,
            background: chon?.trang_thai === "bo_qua" ? "var(--accent-light)" : "transparent" }}>
          <X size={14} aria-hidden />Không đọc được
        </button>
      </div>
    </li>
  );
}
