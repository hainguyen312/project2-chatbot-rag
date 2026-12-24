"use client";
/**
 * Bảng trước → sau và các câu hỏi tại chỗ khi sửa bằng lời (docs/specs/drafting-v1/07-sua-bang-loi.md mục 8). Chỉ hiện trên trình duyệt, không lưu
 * vào chat. Chỉ nút [Đồng ý] mới áp dụng.
 */
import { useEffect, useId, useMemo, useRef, useState, useSyncExternalStore } from "react";
import { ArrowRight, PencilLine } from "lucide-react";
import { docVanBan, useVanBan } from "@/lib/draft-doc";
import { doc, docBan, homNay, theoDoiCat, viTriBan, vietNgay, type BanDien, type MauVanBan } from "@/lib/draft-form";
import { dungBang, dungHoan, khongDoi, tenO, viet, vietDoi, type Bang, type Dich, type LanSua } from "@/lib/sua-bang";
import type { Doi, KetSua } from "@/lib/sua-loi";

export type ChoSua = {
  chatId: string; ma: number;
  /** Câu gốc, chỉ để gửi như câu hỏi khi người dùng bấm. Không lưu ở đâu khác. */
  cau: string;
  dich?: Dich; mau?: MauVanBan;
  doi?: Doi[];
  hoi?: Extract<KetSua, { kieu: "hoi" }>;
  hoan?: LanSua;
  /** Câu trả lời tại chỗ. `gui`: có nút gửi câu gốc như câu hỏi. */
  loi?: { chu: string; gui: boolean };
  chonVanBan?: Dich[];
  nhac?: boolean;
  luat?: string | null; sot?: string[];
};
export const NGOAI_O_CHU = "Mình chỉ đổi được các ô có sẵn trong thẻ, chưa thêm hay sửa được điều khoản. Bạn có thể tải Word rồi tự thêm, và nên nhờ người có chuyên môn xem lại.";
export const CHUA_HIEU_CHU = "Mình chưa rõ bạn muốn đổi ô nào thành gì, nên chưa đổi gì cả. Bạn nói tên ô và giá trị mới, hoặc sửa thẳng trên thẻ giúp mình nhé.";
export const KHONG_CO_HOAN = "Mình không có lần sửa bằng lời nào để hoàn tác ở đây.";
export const NHAC_BAM = "Bạn bấm nút Đồng ý trong bảng để áp dụng giúp mình. Mình chưa đổi gì cả.";

const nut = "min-h-10 rounded-lg px-3.5 py-2 text-sm font-medium outline-none transition-colors focus-visible:shadow-[var(--focus-ring)] disabled:opacity-60";
const chinh = { background: "var(--accent)", color: "var(--text-on-accent)" };
const phu = { background: "var(--bg-surface)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" };
const nhat = { color: "var(--text-secondary)" };
const hoaDau = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

export type BangHandlers = {
  uid: string; ban: boolean;
  /** `moi`: đúng bảng đang hiện. */
  onDongY: (doi: Doi[], bang: Bang, mo: boolean) => void;
  onHoan: (l: LanSua, bang: Bang) => void;
  onDong: () => void;
  onTraLoi: (d: Doi) => void;
  onChonVanBan: (d: Dich) => void;
  onHoiLuat: (cau: string) => void;
  onGuiCau: () => void;
};

export function BangSua({ cho, ...h }: { cho: ChoSua } & BangHandlers) {
  const o = useRef<HTMLDivElement>(null);
  useEffect(() => { o.current?.scrollIntoView({ block: "nearest" }); }, [cho]);
  const { dich, mau } = cho;
  return (
    <div ref={o} role="group" aria-label="Sửa bằng lời" className="w-full max-w-xl scroll-mb-4 scroll-mt-4 rounded-xl px-4 py-4"
      style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" }}>
      {cho.chonVanBan && (
        <>
          <p role="status" className="text-[15px]">Bạn muốn sửa văn bản nào?</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {cho.chonVanBan.map((d) => <button key={d.id} type="button" disabled={h.ban} className={`${nut} text-left`} style={phu} onClick={() => h.onChonVanBan(d)}>{tenVanBan(h.uid, d)}</button>)}
          </div>
        </>
      )}
      {cho.loi && <p role="status" className="text-[15px] leading-relaxed">{cho.loi.chu}</p>}
      {dich && mau && cho.hoi && <Hoi key={cho.ma} hoi={cho.hoi} mau={mau} dich={dich} {...h} />}
      {dich && mau && (cho.doi || cho.hoan) && <Than key={cho.ma} cho={cho} dich={dich} mau={mau} {...h} />}
      {!!cho.sot?.length && <p className="mt-3 text-[13px] leading-relaxed" style={nhat}>Phần này mình chưa hiểu nên chưa đổi: {cho.sot.map((s) => `“${s}”`).join(", ")}.</p>}
      {cho.nhac && <p role="alert" className="mt-3 text-sm font-medium">{NHAC_BAM}</p>}
      {cho.luat && (
        <div className="mt-4 pt-3" style={{ borderTop: "1px solid var(--border)" }}>
          <p className="text-[13px]" style={nhat}>Bạn còn hỏi về pháp luật. Câu gửi đi sẽ là:</p>
          <p className="mt-1 break-words text-sm">“{cho.luat}”</p>
          <button type="button" disabled={h.ban} className={`${nut} mt-2`} style={phu} onClick={() => h.onHoiLuat(cho.luat!)}>Hỏi luật câu này</button>
        </div>
      )}
      {!(cho.doi || cho.hoan) && (
        <div className="mt-3 flex flex-wrap gap-2">
          {cho.loi?.gui && <button type="button" disabled={h.ban} className={nut} style={phu} onClick={h.onGuiCau}>Gửi như câu hỏi</button>}
          <button type="button" className={nut} style={phu} onClick={h.onDong}>{cho.loi || cho.luat ? "Đóng" : "Thôi"}</button>
        </div>
      )}
    </div>
  );
}

function tenVanBan(uid: string, d: Dich): string {
  const b = docVanBan(uid, d.id)?.ban.at(-1), x = b ? new Date(b.luc) : null;
  return b && x ? `${hoaDau(d.ten)}, bản ${b.so}, ${vietNgay(homNay(x))} ${String(x.getHours()).padStart(2, "0")}:${String(x.getMinutes()).padStart(2, "0")}` : hoaDau(d.ten);
}

/** Luôn so với giá trị đang có lúc này: sửa tay trên thẻ khi bảng đang mở thì cột "trước" đổi theo. */
function useHienTai(uid: string, d: Dich): (BanDien & { so?: number; phien_ban_mau?: number }) | null {
  const vb = useVanBan(uid, d.id);
  const tho = useSyncExternalStore(theoDoiCat, () => viTriBan(uid, d.id), () => null);
  return useMemo(() => (d.la === "the" ? (tho === null ? null : docBan(uid, d.id)) : vb?.ban.at(-1) ?? null), [tho, vb, uid, d]);
}

function Than({ cho, dich, mau, uid, ban, onDongY, onHoan, onDong }: { cho: ChoSua; dich: Dich; mau: MauVanBan } & BangHandlers) {
  const id = useId(), cu = useHienTai(uid, dich), nay = homNay();
  const [bo, setBo] = useState<Record<string, true>>({});
  const doi = useMemo(() => (cho.doi ?? []).filter((d) => !bo[d.id]), [cho.doi, bo]);
  const hoan = cho.hoan ? dungHoan(uid, cho.hoan, nay) : null;
  if (!cu || (cho.hoan && !hoan))
    return (
      <>
        <p role="status" className="text-[15px]">{cho.hoan ? "Văn bản hoặc thẻ này đã khác từ lần sửa đó nên mình không hoàn tác được nữa." : "Thẻ này đã đóng nên mình không đổi được nữa."}</p>
        <button type="button" className={`${nut} mt-3`} style={phu} onClick={onDong}>Đóng</button>
      </>
    );
  const b = hoan?.bang ?? dungBang(mau, cu, doi, nay), vb = dich.la === "van_ban", mauMoi = vb && !cho.hoan && cu.phien_ban_mau !== mau.phien_ban;
  const mo = vb && !cho.hoan && (mauMoi || b.con.length > 0), trong = khongDoi(b), hong = b.ket || b.loi.length > 0 || trong || (!cho.hoan && !doi.length);
  const dongBo = (cho.doi ?? []).filter((d) => bo[d.id]);
  return (
    <>
      <p id={`${id}-t`} className="flex items-start gap-2 text-[15px] font-semibold">
        <PencilLine size={18} aria-hidden className="mt-0.5 shrink-0" style={{ color: "var(--accent)" }} />
        <span>{hoaDau(dich.ten)}, {cho.hoan ? "hoàn tác lần sửa vừa rồi" : vb ? `sửa từ bản ${cu.so}` : "thẻ đang điền"}</span>
      </p>
      <ul aria-labelledby={`${id}-t`} className="mt-3">
        {[...b.dong.map((d) => ({ ...d, chon: true })), ...dongBo.map((d) => ({ id: d.id, ten: tenO(mau, d.id), cu: "", moi: "", goi: true, ghi: undefined, chon: false }))].map((d) => {
          const so = d.goi && (cho.doi?.length ?? 0) > 1;
          const than = (
            <span className="min-w-0 flex-1">
              <span className="block text-[13px]" style={nhat}>{d.ten}</span>
              {d.chon ? (
                <span className="flex flex-wrap items-center gap-x-2 text-[15px]">
                  {d.cu && <><span className="break-words">{d.cu}</span><ArrowRight size={14} aria-hidden style={nhat} /><span className="sr-only">đổi thành</span></>}
                  <b className="min-w-0 break-words font-semibold">{d.moi}</b>
                </span>
              ) : <span className="block text-[15px]" style={nhat}>Giữ nguyên</span>}
              {d.ghi && <span className="block text-[13px]" style={nhat}>{d.ghi}</span>}
            </span>
          );
          return (
            <li key={d.id} data-dong={d.id} data-goi={d.goi || undefined} style={{ borderTop: "1px solid var(--border)" }}>
              {so ? (
                <label className="flex min-h-10 cursor-pointer items-start gap-3 py-2.5">
                  <input type="checkbox" checked={d.chon} disabled={ban} className="mt-1 h-4 w-4 shrink-0 accent-[var(--accent)]"
                    onChange={() => setBo((x) => { const y = { ...x }; if (y[d.id]) delete y[d.id]; else y[d.id] = true; return y; })} />
                  {than}
                </label>
              ) : <div className="flex py-2.5">{than}</div>}
            </li>
          );
        })}
      </ul>
      <div className="space-y-2 text-[13px] leading-relaxed" style={nhat}>
        {!!hoan?.giu.length && <p>Bạn đã sửa tay sau đó nên mình giữ nguyên: {hoan.giu.join(", ").toLowerCase()}.</p>}
        {b.ket && <p role="alert" style={{ color: "var(--danger-text)" }}>Thay đổi này trái với một lựa chọn khác trên thẻ nên mình không tự đổi được. Bạn sửa thẳng trên thẻ giúp mình nhé.</p>}
        {b.loi.map((l) => <p key={l} role="alert" style={{ color: "var(--danger-text)" }}>{l}</p>)}
        {b.nhac.map((n) => <p key={n}>Lưu ý: {n}</p>)}
        {!hong && mauMoi && <p>Mẫu đã cập nhật từ lúc bạn tạo văn bản. Đồng ý thì mình mở thẻ để bạn xem lại, chưa tạo bản mới.</p>}
        {!hong && !mauMoi && mo && <p>Còn phải điền: {b.con.join(", ").toLowerCase()}. Đồng ý thì mình mở thẻ để bạn điền tiếp, chưa tạo bản mới.</p>}
        {!hong && vb && !mo && <p>Đồng ý thì có bản {cu.so! + 1}. Bản {cu.so} vẫn giữ nguyên.</p>}
        {trong && doi.length > 0 && <p role="status">Giá trị này đang như vậy rồi, không có gì để đổi.</p>}
        {trong && !!cho.hoan && <p role="status">Không còn gì để trả lại.</p>}
      </div>
      <div className="mt-4 flex flex-wrap gap-2">
        {!hong && <button type="button" disabled={ban} className={nut} style={chinh} onClick={() => (cho.hoan ? onHoan(cho.hoan, b) : onDongY(doi, b, mo))}>Đồng ý</button>}
        <button type="button" disabled={ban} className={nut} style={phu} onClick={onDong}>{hong ? "Đóng" : "Không đổi"}</button>
      </div>
    </>
  );
}

function Hoi({ hoi, mau, dich, uid, ban, onTraLoi }: { hoi: NonNullable<ChoSua["hoi"]>; mau: MauVanBan; dich: Dich } & BangHandlers) {
  const id = useId(), cu = useHienTai(uid, dich), t = mau.truong.find((x) => x.id === hoi.o);
  const [g, setG] = useState(""), [ky, setKy] = useState<"nam" | "thang">("nam"), [loi, setLoi] = useState("");
  const ben = (d: Doi) => mau.vai_tro.find((r) => r.ma === mau.truong.find((x) => x.id === d.id)?.ben)?.ten ?? tenO(mau, d.id);
  if (hoi.chon.length) {
    const cauHoi = hoi.gi === "don_vi" ? `${hoi.chon[0].v}% là một năm hay một tháng?`
      : hoi.gi === "ben" ? `${mau.truong.find((x) => x.id === hoi.chon[0].id)?.ten} này là của bên nào?` : `Bạn nêu hai giá trị cho ô ${t?.ten.toLowerCase()}. Bạn chọn cái nào?`;
    return (
      <>
        <p role="status" className="text-[15px]">{cauHoi}</p>
        <div className="mt-3 flex flex-wrap gap-2">
          {hoi.chon.map((d) => <button key={`${d.id}${d.v}${d.ky}`} type="button" disabled={ban} className={nut} style={phu} onClick={() => onTraLoi(d)}>{hoi.gi === "ben" ? ben(d) : t ? vietDoi(t, d) : d.v}</button>)}
        </div>
      </>
    );
  }
  if (!t) return null;
  const nayLa = cu ? doc(t, cu.v) : null, dang = nayLa ? ` đang là ${viet(t, nayLa)}` : " đang để trống";
  if (t.kieu === "chon")
    return (
      <>
        <p role="status" className="text-[15px]">{t.ten.replace(/\?$/, "")}{dang}. Bạn muốn đổi thành gì?</p>
        <div className="mt-3 flex flex-wrap gap-2">{t.lua_chon!.map((c) => <button key={c.ma} type="button" disabled={ban} className={`${nut} text-left`} style={phu} onClick={() => onTraLoi({ id: t.id, v: c.ma })}>{c.ten}</button>)}</div>
      </>
    );
  const xong = () => {
    const d: Doi = { id: t.id, v: g.trim().replace(/\s*(?:%|đồng|đ|tháng|ngày)$/u, ""), ...(t.kieu === "phan_tram" ? { ky } : {}) };
    if (!g.trim() || doc(t, { [t.id]: d.v }) === null) { setLoi(t.kieu === "ngay" ? "Nhập ngày theo dạng ngày/tháng/năm, ví dụ 05/01/2027." : "Mình chưa đọc được giá trị này, bạn nhập lại nhé."); return; }
    onTraLoi(d);
  };
  const vien = { background: "var(--bg-input)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" }, lop = "min-h-10 min-w-0 rounded-lg px-3 py-2 text-base outline-none focus:shadow-[var(--focus-ring)] sm:text-sm";
  return (
    <>
      <label htmlFor={`${id}-o`} role="status" className="block text-[15px]">{tenO(mau, t.id)}{dang}. Bạn muốn {t.kieu === "phan_tram" || t.kieu === "tien" || t.kieu === "thang" ? "còn bao nhiêu" : "đổi thành gì"}?</label>
      <div className="mt-3 flex flex-wrap gap-2">
        <input id={`${id}-o`} type="text" autoComplete="off" value={g} maxLength={200} className={`${lop} w-40 flex-1`} style={vien} aria-invalid={!!loi || undefined} aria-describedby={loi ? `${id}-l` : undefined}
          inputMode={t.kieu === "chu" ? undefined : t.kieu === "phan_tram" ? "decimal" : "text"} onChange={(e) => { setG(e.target.value); setLoi(""); }} onKeyDown={(e) => { if (e.key === "Enter" && !e.nativeEvent.isComposing) { e.preventDefault(); xong(); } }} />
        {t.kieu === "phan_tram" && (
          <select aria-label="Lãi tính theo" value={ky} onChange={(e) => setKy(e.target.value as "nam" | "thang")} className={lop} style={vien}>
            <option value="nam">% một năm</option><option value="thang">% một tháng</option>
          </select>
        )}
        {(t.kieu === "tien" || t.kieu === "thang") && <span className="self-center text-sm" style={nhat}>{t.kieu === "tien" ? "đồng" : "tháng"}</span>}
        <button type="button" disabled={ban} className={nut} style={chinh} onClick={xong}>Xem thay đổi</button>
      </div>
      {loi && <p id={`${id}-l`} role="alert" className="mt-1.5 text-[13px]" style={{ color: "var(--danger-text)" }}>{loi}</p>}
    </>
  );
}

/** Dòng ghi lại một lần sửa trong hội thoại, có nút hoàn tác ở lần gần nhất. */
export const DaSua = ({ chu, onHoan }: { chu: string; onHoan?: () => void }) => (
  <div className="flex flex-wrap items-center gap-x-3 gap-y-2 text-[15px]" role="status">
    <span>{chu}</span>
    {onHoan && <button type="button" className={nut} style={phu} onClick={onHoan}>Hoàn tác</button>}
  </div>
);
