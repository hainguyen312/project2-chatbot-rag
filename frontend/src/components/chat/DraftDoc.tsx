"use client";
/** Văn bản đã tạo: thẻ file trong chat và khung xem trước bên phải (docs/specs/drafting-v1/03-thiet-ke.md mục 11). Mọi nút áp cho phiên bản đang xem. */
import { useEffect, useId, useRef, useState, useSyncExternalStore } from "react";
import { Download, FileSearch, FileText, Pencil, Printer, X } from "lucide-react";
import { khoanDu, tachKy, type Khoi } from "@/lib/draft-build";
import { HopThoai, chinh, nut, phu } from "@/components/chat/HopThoai";
import { LuuTaiKhoan, NHAC_BEN_KIA, useMoDaLuu } from "@/components/chat/DraftLuu";
import { MO_LAI_TEP, NutMoTep } from "@/components/chat/MoTep";
import { tenBan, useVanBan, type Ban, type VanBan } from "@/lib/draft-doc";
import { daLuu, timDaLuu, useTinhTrang, type DongLuu, type LayToken } from "@/lib/draft-luu";
import { CHI_GHI, type DraftFile } from "@/lib/drafting";

const CACH_IN = "In 2 bản, hai bên ký nháy từng trang và ký tên ở trang cuối.";
const hoa = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

/** Dòng kết thúc bằng dòng chấm thì cắt ở mép phải thay vì xuống dòng: màn hẹp vẫn gọn, Word vẫn đủ dài. */
const Dong = ({ chu }: { chu: string }) => chu.split("\n").map((t, i) => (
  <p key={i} data-dong className={/…{6,}$/.test(t) ? "overflow-hidden whitespace-nowrap" : undefined}>{t}</p>
));

/** Vẽ danh sách khối. File Word (lib/draft-docx.ts) đọc đúng danh sách này; tests/draft-docx.test.tsx so từng dòng hai bên. */
export function KhoiView({ khoi }: { khoi: Khoi[] }) {
  const ky = khoi.filter((k) => k.k === "ky");
  return (
    <div className="break-words text-[16px] leading-[1.6]" style={{ fontFamily: '"Times New Roman", Times, serif', color: "var(--text-primary)" }}>
      {khoi.filter((k) => k.k !== "ky").map((k, i) => {
        switch (k.k) {
          case "muc": return <p key={i} data-dong className="mb-4 text-center text-[14px] italic" style={{ color: "var(--danger-text)" }}>{k.chu}</p>;
          case "quoc_hieu": return <p key={i} data-dong className="text-center font-bold">{k.chu}</p>;
          case "tieu_de": return <h3 key={i} data-dong className="my-5 text-center text-[20px] font-bold">{k.chu}</h3>;
          case "ben": return <p key={i} data-dong className="mb-1 mt-4 font-bold">{k.chu}</p>;
          case "dieu": return <h4 key={i} data-dong className="mb-1.5 mt-5 font-bold">{k.chu}</h4>;
          case "khoan": return <div key={i} className="mb-1.5"><Dong chu={khoanDu(k)} /></div>;
          case "noi_ngay": return <p key={i} data-dong className="mt-[1.6em] text-right">{k.chu}</p>;      // cách phần trên một dòng
          default: return <div key={i} className="mb-1"><Dong chu={k.chu} /></div>;
        }
      })}
      {ky.length > 0 && (
        <div className={`${khoi.some((k) => k.k === "noi_ngay") ? "mt-1" : "mt-8"} grid grid-cols-2 gap-x-4 text-center`}>
          {ky.length === 1 && <div />}
          {ky.map((k, i) => (
            <div key={i} className="min-w-0">
              {tachKy(k).dau.map((t, j) => <p key={j} data-dong className={j ? "italic" : "font-bold"}>{t}</p>)}
            </div>
          ))}
          {/* Tên ở hàng riêng của lưới: thẳng hàng cả khi một bên có thêm câu xác nhận */}
          {ky.length === 1 && <div />}
          {ky.map((k, i) => <p key={`ten-${i}`} data-dong className="mt-20 min-w-0 font-bold">{tachKy(k).ten}</p>)}
        </div>
      )}
    </div>
  );
}

/** Tải Word khi còn trống ô của bên kia: điền trước, hay tải bản có dòng chấm để điền tay. */
export function HoiThieu({ thieu, onDien, onTai, onDong }: { thieu: string[]; onDien?: () => void; onTai: () => void; onDong: () => void }) {
  return (
    <HopThoai ten="Văn bản còn thiếu thông tin" onDong={onDong} cacNut={(
      <>
        <button type="button" className={nut} style={phu} onClick={() => { onDong(); onTai(); }}>Tải bản có dòng chấm</button>
        {onDien && <button type="button" className={nut} style={phu} onClick={() => { onDong(); onDien(); }}>Điền trước</button>}
      </>
    )}>
      <p>{NHAC_BEN_KIA}</p>
      <p>Còn trống: {thieu.join(", ")}.</p>
      <p>Bản có dòng chấm thì in ra rồi điền tay.</p>
    </HopThoai>
  );
}

/** `thieu`: ô còn trống vì không được lưu; `onDien`: mở thẻ để điền. */
function TaiWord({ uid, vb, ban, kieu, onDien }: { uid: string; vb: VanBan; ban: Ban; kieu: "chinh" | "phu"; onDien?: () => void }) {
  const { thieu } = ban;
  const [tt, setTt] = useState<"" | "dang" | "loi">("");
  const [hoi, setHoi] = useState(false);
  async function tai() {
    setTt("dang");
    try {
      const { taiWord } = await import("@/lib/draft-docx");
      await taiWord(uid, vb, ban);
      setTt("");
    } catch { setTt("loi"); }                                 // không ghi log: lỗi có thể kèm nội dung văn bản
  }
  return (
    <>
      <button type="button" disabled={tt === "dang"} onClick={() => (thieu?.length ? setHoi(true) : void tai())} className={nut} style={kieu === "chinh" ? chinh : phu}>
        <Download size={16} aria-hidden />{tt === "dang" ? "Đang tạo file…" : "Tải Word"}
      </button>
      {tt === "loi" && <span role="alert" className="text-[13px]" style={{ color: "var(--danger-text)" }}>Chưa tạo được file Word, bạn thử lại nhé.</span>}
      {hoi && <HoiThieu thieu={thieu!} onDien={onDien} onTai={() => void tai()} onDong={() => setHoi(false)} />}
    </>
  );
}

/** Dòng cạnh nút tải: file đã về máy chưa, và ai giữ nó. Văn bản đã nằm trong tài khoản (cờ lưu cũ) thì không nói là hệ thống không lưu nội dung. */
function DongTai({ vb, ban }: { vb: VanBan; ban: Ban }) {
  const khongLuu = daLuu(vb, ban) === null;
  if (ban.tai === "xong") return (
    <p role="status" className="mt-2 text-[13px]" style={{ color: "var(--text-secondary)" }}>
      Đã tải về máy bạn.{khongLuu && ` ${CHI_GHI} Bạn tự giữ file.`} File chứa các thông tin đã điền, cẩn thận khi gửi cho người khác.
    </p>
  );
  return (
    <p role={ban.tai ? "alert" : "status"} className="mt-2 text-[13px] font-medium" style={{ color: ban.tai ? "var(--danger-text)" : "var(--text-secondary)" }}>
      {ban.tai ? "File Word có thể chưa về máy vì trình duyệt chặn tải tự động. Bạn bấm “Tải Word” nhé." : "Bản này chưa tải về máy."}{khongLuu && ` ${CHI_GHI} Đóng tab là mất.`}
    </p>
  );
}

/** Thẻ file mà trình duyệt này không còn nội dung: xem tài khoản có bản đã lưu không. */
function MoBanLuu({ uid, token, id, banViec, onOpen, onRefill, onTep }: { uid: string; token: LayToken; id: string; banViec: boolean; onOpen: () => void; onRefill: () => void; onTep: (f: File) => void }) {
  const tt = useTinhTrang(uid, token), hoi = !!tt && tt.con_van_ban !== false;
  const [xs, setXs] = useState<DongLuu[] | null | undefined>();
  const [loi, setLoi] = useState<string | null>(null);
  const [dang, setDang] = useState(false);
  const { lay, hop } = useMoDaLuu(uid, token);
  const tk = useRef(token);
  useEffect(() => { tk.current = token; });
  useEffect(() => {
    if (!hoi) return;
    let song = true;
    void timDaLuu(uid, () => tk.current(), [id]).then((r) => { if (song) setXs(r); });
    return () => { song = false; };
  }, [hoi, uid, id]);
  async function mo(d: DongLuu) {
    setDang(true); setLoi(null);
    const r = await lay(d, id);
    setDang(false);
    if (typeof r === "string") setLoi(r); else if (r) onOpen();
  }
  const co = xs?.length ? xs : null;
  return (
    <>
      <p className="mt-0.5 text-[13px]" style={{ color: "var(--text-secondary)" }}>
        {co ? "Trình duyệt này không còn bản đầy đủ. Bản đã lưu trong tài khoản:" : MO_LAI_TEP}
      </p>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        {co ? co.map((d, i) => <button key={d.id} type="button" id={i ? undefined : maTheFile(id)} disabled={dang} onClick={() => void mo(d)} className={`${nut} text-left`} style={phu}>{dang ? "Đang mở…" : `Mở ${d.ten}`}</button>)
          : <><NutMoTep id={maTheFile(id)} ban={banViec} onTep={onTep} /><button type="button" disabled={banViec} onClick={onRefill} className={nut} style={phu}>Điền lại</button></>}
      </div>
      {loi && <p role="alert" className="mt-2 text-[13px]" style={{ color: "var(--danger-text)" }}>{loi}</p>}
      {hop}
    </>
  );
}

export const maTheFile = (id: string) => `draft-file-${id}`;

export function DraftFileCard({ file, uid, token, dangXem, banViec, onOpen, onRefill, onEdit, onTep }: {
  file: DraftFile; uid: string; token: LayToken; dangXem: boolean; onOpen: () => void; onRefill: () => void; onEdit: (so: number) => void;
  banViec: boolean; onTep: (f: File) => void;
}) {
  const vb = useVanBan(uid, file.id), cuoi = vb?.ban.at(-1), ten = hoa(file.ten);
  return (
    <div role="group" aria-label={ten} className="w-fit max-w-full rounded-xl px-4 py-3 md:max-w-[85%]"
      style={{ background: "var(--bg-surface)", border: "1px solid var(--border)", color: "var(--text-primary)" }}>
      <div className="flex items-start gap-3">
        <FileText size={20} className="mt-0.5 shrink-0" aria-hidden style={{ color: "var(--accent)" }} />
        <div className="min-w-0">
          <p className="text-[15px] font-semibold">{ten}</p>
          {cuoi ? <p className="mt-0.5 text-[13px]" style={{ color: "var(--text-secondary)" }}>{tenBan(cuoi)}</p>
            : <MoBanLuu uid={uid} token={token} id={file.id} banViec={banViec} onOpen={onOpen} onRefill={onRefill} onTep={onTep} />}
        </div>
      </div>
      {vb && cuoi && (
        <>
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <button type="button" id={maTheFile(file.id)} aria-pressed={dangXem} onClick={onOpen} className={nut} style={cuoi.tai === "chan" ? phu : chinh}>Xem văn bản</button>
          <TaiWord uid={uid} vb={vb} ban={cuoi} kieu={cuoi.tai === "chan" ? "chinh" : "phu"} onDien={() => onEdit(cuoi.so)} />
        </div>
        <DongTai vb={vb} ban={cuoi} />
        </>
      )}
    </div>
  );
}

const RONG = "(min-width: 1024px)";
const ngheRong = (f: () => void) => { const m = window.matchMedia(RONG); m.addEventListener("change", f); return () => m.removeEventListener("change", f); };

/** Từ 1024px là cột bên phải; hẹp hơn là hộp thoại toàn màn hình. Luôn chỉ có một bản trong trang. */
export function DraftPanel({ file, uid, token, soDau, onClose, onEdit, onReview, banViec }: {
  file: DraftFile; uid: string; token: LayToken; onClose: () => void;
  /** Phiên bản hiện lúc mở; không có thì bản mới nhất. */
  soDau?: number;
  /** Không có thì không sửa được ở nơi này (tắt cờ soạn thảo). */
  onEdit?: (so: number, toanManHinh: boolean) => void;
  /** Chỉ gọi sau khi người dùng đồng ý gửi bản đang xem lên máy chủ. Không có thì không hiện nút rà soát. */
  onReview?: (so: number, toanManHinh: boolean) => void; banViec: boolean;
}) {
  const gid = useId();
  const vb = useVanBan(uid, file.id);
  const [chon, setChon] = useState<number | null>(soDau ?? null);      // null: bản mới nhất
  const [hoiGui, setHoiGui] = useState<number | null>(null);  // số phiên bản đang hỏi "có gửi không"
  const nutRaSoat = useRef<HTMLButtonElement>(null);
  const cot = useSyncExternalStore(ngheRong, () => window.matchMedia(RONG).matches, () => true);
  const khung = useRef<HTMLDivElement>(null), tieuDe = useRef<HTMLHeadingElement>(null);
  useEffect(() => { tieuDe.current?.focus({ preventScroll: true }); }, []);
  const ban = vb?.ban.find((b) => b.so === chon) ?? vb?.ban.at(-1), ten = hoa(file.ten);

  function phim(e: React.KeyboardEvent) {
    if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); onClose(); return; }
    if (cot || e.key !== "Tab") return;
    const xs = [...khung.current!.querySelectorAll<HTMLElement>("button:not(:disabled), select, [tabindex='0']")];
    const o = document.activeElement, dau = xs[0], cuoi = xs.at(-1);
    if (e.shiftKey ? o === dau || o === tieuDe.current : o === cuoi) { e.preventDefault(); (e.shiftKey ? cuoi : dau)?.focus(); }
  }

  return (
    <div ref={khung} onKeyDown={phim} aria-labelledby={`${gid}-ten`} {...(cot ? { role: "complementary" } : { role: "dialog", "aria-modal": true })}
      className={cot ? "anim-panel-in flex min-w-0 flex-col" : "fixed inset-0 z-50 flex flex-col"}
      style={{ background: "var(--bg-sidebar)", ...(cot ? { flex: "0 1 min(44rem, 50vw)", borderLeft: "1px solid var(--border)" } : {}) }}>
      <div className="shrink-0 px-4 py-3" style={{ borderBottom: "1px solid var(--border)", color: "var(--text-primary)" }}>
        <div className="flex items-center justify-between gap-3">
          <h2 ref={tieuDe} id={`${gid}-ten`} tabIndex={-1} className="min-w-0 truncate text-base font-semibold outline-none">{ten}</h2>
          <button type="button" onClick={onClose} aria-label="Đóng bản xem trước" title="Đóng"
            className="-mr-1.5 inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-md outline-none hover:bg-[var(--bg-hover)] focus-visible:shadow-[var(--focus-ring)]">
            <X size={18} aria-hidden />
          </button>
        </div>
        {vb && ban && (
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <select aria-label="Phiên bản" value={ban.so} onChange={(e) => setChon(Number(e.target.value))}
              className="min-h-10 min-w-0 rounded-lg px-2.5 py-2 text-sm outline-none focus:shadow-[var(--focus-ring)] [.dark_&]:[color-scheme:dark]" style={phu}>
              {[...vb.ban].reverse().map((b) => <option key={b.so} value={b.so}>{tenBan(b)}</option>)}
            </select>
            <TaiWord key={ban.so} uid={uid} vb={vb} ban={ban} kieu="chinh" onDien={onEdit && (() => onEdit(ban.so, !cot))} />
            {onEdit && <button type="button" className={nut} style={phu} onClick={() => onEdit(ban.so, !cot)}><Pencil size={16} aria-hidden />Sửa thông tin</button>}
            {onReview && vb.ra_soat && ban.gui && (
              <button ref={nutRaSoat} type="button" className={nut} style={phu} disabled={banViec} aria-expanded={hoiGui === ban.so} aria-describedby={`${gid}-gui`}
                onClick={() => setHoiGui(hoiGui === ban.so ? null : ban.so)}><FileSearch size={16} aria-hidden />Rà soát bản này</button>
            )}
          </div>
        )}
        {vb && ban && <DongTai vb={vb} ban={ban} />}
        {vb && ban && onReview && vb.ra_soat && ban.gui && (
          <p id={`${gid}-gui`} className="mt-1.5 text-[13px]" style={{ color: "var(--text-secondary)" }}>Bấm “Rà soát bản này” thì nội dung được gửi đi để kiểm. Tên và thông tin cá nhân nhận ra được sẽ được che trước.</p>
        )}
        {vb && ban && <LuuTaiKhoan key={ban.so} uid={uid} vb={vb} ban={ban} token={token} />}
        {vb && ban && (
          <p className="mt-2 flex items-start gap-1.5 text-[13px]" style={{ color: "var(--text-secondary)" }}>
            <Printer size={15} className="mt-0.5 shrink-0" aria-hidden />
            <span className="space-y-1">{(ban.cach_in ?? [CACH_IN]).map((c) => <span key={c} className="block">{c}</span>)}</span>
          </p>
        )}
        {ban?.gui && hoiGui === ban.so && (
          <div role="group" aria-label={`Gửi Bản ${ban.so} để rà soát`} className="mt-3 rounded-lg px-3.5 py-3" style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)" }}>
            <p className="text-sm">
              Trước khi gửi, trình duyệt thay họ tên, năm sinh, số căn cước, địa chỉ, điện thoại, số tài khoản, ngân hàng và nơi ký bằng nhãn như [CA_NHAN_1]. Chỉ các điều khoản của Bản {ban.so} với các nhãn đó được gửi lên máy chủ để AI rà soát. Giá trị thật ở lại trình duyệt này.
            </p>
            <p className="mt-1.5 text-[13px]" style={{ color: "var(--text-secondary)" }}>
              {ban.gui.con_lai.length > 0 && <><b className="font-semibold">Ô {ban.gui.con_lai.join(", ")} vẫn được gửi nguyên chữ</b> vì cần để rà soát. Máy chủ che thêm theo quy tắc trước khi đưa cho AI nhưng có thể sót, bạn đừng ghi thông tin riêng ở đó. </>}
              Kết quả được lưu trong lịch sử rà soát của bạn, ở dạng nhãn.
            </p>
            <div className="mt-2.5 flex flex-wrap gap-2">
              <button type="button" autoFocus disabled={banViec} className={nut} style={chinh} onClick={() => { setHoiGui(null); onReview?.(ban.so, !cot); }}>Đồng ý, gửi rà soát</button>
              <button type="button" className={nut} style={phu} onClick={() => { setHoiGui(null); nutRaSoat.current?.focus(); }}>Không gửi</button>
            </div>
          </div>
        )}
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto p-3 outline-none focus-visible:shadow-[inset_var(--focus-ring)] sm:p-5" tabIndex={0} role="region" aria-label={`Nội dung ${file.ten}`}>
        {ban ? (
          <>
            {(!!ban.thieu?.length || ban.mau_doi) && (
              <div role="status" className="mb-3 space-y-1 rounded-lg px-3.5 py-2.5 text-[13px] leading-relaxed" style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)" }}>
                {!!ban.thieu?.length && <p><b className="font-semibold">{NHAC_BEN_KIA}</b> Còn trống: {ban.thieu.join(", ")}.</p>}
                {ban.mau_doi && <p>Dựng theo mẫu mới, câu chữ có thể khác bản lúc bạn lưu.</p>}
              </div>
            )}
            <div className="rounded-lg px-5 py-6 sm:px-10 sm:py-9" style={{ background: "var(--bg-surface)", border: "1px solid var(--border)" }}>
              <KhoiView khoi={ban.khoi} />
            </div>
            <p className="mt-3 text-center text-[13px]" style={{ color: "var(--text-secondary)" }}>Bản nháp để tham khảo. Đọc kỹ trước khi ký.</p>
          </>
        ) : <p className="text-sm" style={{ color: "var(--text-secondary)" }}>{MO_LAI_TEP}</p>}
      </div>
    </div>
  );
}
