"use client";

/** Thẻ hướng dẫn hỏi câu đầu tiên (cờ HUONG_DAN): bước 1 ở đoạn chat trống, bước 2 và "Xong" dưới câu trả lời. */
import { MouseEvent, ReactNode, RefObject, useEffect, useLayoutEffect, useRef } from "react";
import { ChevronRight, FilePenLine, FileSearch } from "lucide-react";
import type { HuongDan } from "@/hooks/useHuongDan";
import { prefersReducedMotion } from "@/hooks/useMotion";
import type { LoaiSoan } from "@/lib/draft-luu";
import { BUOC_1, CAU_MAU, LUU_Y, XONG } from "@/lib/huong-dan";

const nutChu = "inline-flex min-h-11 shrink-0 items-center rounded-lg px-1.5 underline underline-offset-4 transition-colors hover:text-[var(--text-primary)]";
const nutVien = "min-h-11 w-full rounded-xl px-3.5 py-2.5 text-left text-[15px] leading-snug transition-colors hover:bg-[var(--bg-hover)] disabled:opacity-60";
const vien = { background: "var(--bg-main)", border: "1px solid var(--border-strong)" };

/** Đưa thẻ vào màn hình. Thẻ cao hơn vùng cuộn thì thấy phần đầu trước. */
function cuonToi(o: HTMLElement | null) {
  if (!o) return;
  const cao = o.closest(".overflow-y-auto")?.clientHeight ?? 0;
  o.scrollIntoView({ behavior: prefersReducedMotion() ? "auto" : "smooth", block: cao && o.offsetHeight > cao ? "start" : "nearest" });
}

function The({ nhan, onBoQua, tieuDe, khungRef, tieuDeRef, children }: {
  nhan?: string; onBoQua?: (e: MouseEvent) => void; tieuDe: string; children: ReactNode;
  khungRef?: RefObject<HTMLElement | null>; tieuDeRef?: RefObject<HTMLHeadingElement | null>;
}) {
  return (
    <section ref={khungRef} aria-label="Hướng dẫn lần đầu" className="anim-fade scroll-my-3 px-4 pb-4 text-left"
      style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)", borderRadius: "var(--radius-lg)", color: "var(--text-primary)", paddingTop: nhan ? 4 : 16 }}>
      {nhan && (
        <div className="flex items-center justify-between gap-3 text-[13px]" style={{ color: "var(--text-secondary)" }}>
          <span>{nhan}</span>
          <button type="button" onClick={onBoQua} className={`${nutChu} -mr-1.5`}>Bỏ qua</button>
        </div>
      )}
      <h2 ref={tieuDeRef} tabIndex={-1} className="rounded text-[17px] font-semibold leading-snug">{tieuDe}</h2>
      {children}
    </section>
  );
}

function Buoc1({ hd, ban, onHoi }: { hd: HuongDan; ban: boolean; onHoi: (cau: string) => void }) {
  const khung = useRef<HTMLElement>(null), tieuDe = useRef<HTMLHeadingElement>(null);
  // Chỉ khi người dùng bấm "Xem hướng dẫn"; thẻ tự hiện thì không lấy tiêu điểm
  useEffect(() => { if (hd.lan) { tieuDe.current?.focus({ preventScroll: true }); cuonToi(khung.current); } }, [hd.lan]);
  return (
    <The nhan="Bước 1 trong 2" onBoQua={hd.dong} tieuDe={hd.coChu ? BUOC_1.coChu : BUOC_1.chon} khungRef={khung} tieuDeRef={tieuDe}>
      {!hd.coChu && (
        <ul className="mt-2.5 grid gap-2 @min-[40rem]:grid-cols-3" aria-label="Câu hỏi mẫu">
          {CAU_MAU.map((c) => <li key={c}><button type="button" disabled={ban} onClick={() => onHoi(c)} className={`${nutVien} h-full`} style={vien}>{c}</button></li>)}
        </ul>
      )}
      <p className="mt-2.5 text-sm" style={{ color: "var(--text-secondary)" }}>{BUOC_1.nhac}</p>
    </The>
  );
}

/** Bước 1 ở đoạn chat trống, giữa tiêu đề trang và ô nhập. */
export function HuongDanTrong(p: { hd: HuongDan; ban: boolean; onHoi: (cau: string) => void }) {
  if (!p.hd.buoc1) return null;
  return <div className="shrink-0 px-3 pb-3 md:px-5 md:pb-9"><div className="mx-auto w-full" style={{ maxWidth: "var(--reading-width)" }}><Buoc1 {...p} /></div></div>;
}

/** Cuối hội thoại: bước 2, "Xong", hoặc bước 1 khi người dùng mở lại. */
export function HuongDanCuoi({ hd, ban, onHoi, loai, onSoan }: {
  hd: HuongDan; ban: boolean; onHoi: (cau: string) => void;
  /** Các loại tài khoản này soạn được; trống thì không có lối soạn. */
  loai: LoaiSoan[]; onSoan: () => void;
}) {
  const khung = useRef<HTMLElement>(null), daCuon = useRef("");
  const lan = hd.buoc2 ? `${hd.idx}:${hd.xong}` : "";
  useEffect(() => { if (lan && daCuon.current !== lan) { daCuon.current = lan; cuonToi(khung.current); } }, [lan]);
  if (hd.buoc1) return <Buoc1 hd={hd} ban={ban} onHoi={onHoi} />;
  if (!hd.buoc2) return null;
  if (!hd.xong) return (
    <The nhan="Bước 2 trong 2" onBoQua={hd.dong} tieuDe={hd.buoc2.tieuDe} khungRef={khung}>
      <p className="mt-1.5 text-[15px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>{hd.buoc2.chu}</p>
    </The>
  );
  const ten = loai.map((l) => l.ten).join(", ");
  return (
    <The tieuDe={XONG.tieuDe} khungRef={khung}>
      <ul className="mt-2 list-disc space-y-1 pl-5 text-[15px] leading-relaxed">{XONG.y.map((y) => <li key={y}>{y}</li>)}</ul>
      <p className="mb-2 mt-3.5 text-sm font-medium">Lần sau bạn có thể thử</p>
      <div className="grid gap-2 @min-[40rem]:grid-cols-2">
        <a href="/review" className={`${nutVien} flex items-center gap-3`} style={vien}>
          <Loi icon={<FileSearch size={18} aria-hidden />} ten="Xem hợp đồng trước khi ký" chu="Tải tệp Word hoặc PDF lên" />
        </a>
        {loai.length > 0 && (
          <button type="button" disabled={ban} onClick={onSoan} className={`${nutVien} flex items-center gap-3`} style={vien}>
            <Loi icon={<FilePenLine size={18} aria-hidden />} ten="Soạn văn bản" chu={ten.charAt(0).toUpperCase() + ten.slice(1)} />
          </button>
        )}
      </div>
      <button type="button" onClick={hd.dong} className="mt-3 inline-flex min-h-12 w-full items-center justify-center rounded-xl px-6 text-[15px] font-medium transition-colors hover:bg-[var(--accent-hover)] @min-[40rem]:min-h-11 @min-[40rem]:w-auto"
        style={{ backgroundColor: "var(--accent)", color: "var(--text-on-accent)" }}>Đã hiểu</button>
    </The>
  );
}
function Loi({ icon, ten, chu }: { icon: ReactNode; ten: string; chu: string }) {
  return (
    <>
      <span className="shrink-0">{icon}</span>
      <span className="min-w-0 flex-1"><span className="block font-medium">{ten}</span><span className="block text-[13px]" style={{ color: "var(--text-secondary)" }}>{chu}</span></span>
      <ChevronRight size={16} className="shrink-0" aria-hidden />
    </>
  );
}

/** Dòng lưu ý dưới ô nhập. Đoạn chat có lời nhắn an toàn thì không có nút hướng dẫn. */
export function LuuY({ hd, ban }: { hd: HuongDan; ban: boolean }) {
  return (
    <span className="-mb-3 -mt-2 flex min-h-11 flex-wrap items-center justify-center" style={{ color: "var(--text-secondary)" }}>
      {LUU_Y}
      {!hd.an && <button type="button" disabled={ban} onClick={hd.moLai} className={`${nutChu} font-medium disabled:opacity-60`} style={{ color: "var(--text-primary)" }}>Xem hướng dẫn</button>}
    </span>
  );
}

/**
 * Giữ ô nhập đứng yên khi thẻ bước 1 hiện ra hay co lại (danh sách chat tải xong, vừa đăng nhập): nội dung đứng giữa màn hình, nên thêm
 * khoảng trống ở phía đối diện. Khoảng này co được, nên không bao giờ làm trang phải cuộn thêm. Đo ở mỗi lần vẽ, như useFlip.
 */
export function GiuCho({ o, khoa }: { o: RefObject<HTMLElement | null>; khoa: string }) {
  const dem = useRef<HTMLDivElement>(null), truoc = useRef<{ khoa: string; y: number } | null>(null), bu = useRef(0);
  useLayoutEffect(() => {
    const e = o.current, d = dem.current, t = truoc.current;
    if (!e || !d) return;
    const y = () => e.getBoundingClientRect().top;
    if (t && t.khoa !== khoa) {
      bu.current = khoa ? bu.current + 2 * (y() - t.y) : 0;
      d.style.height = `${Math.abs(bu.current)}px`;
      d.style.order = bu.current < 0 ? "-1" : "1";
      // Không đủ chỗ mà người dùng đang ở trong ô: cuộn để ô vẫn ở chỗ cũ
      if (khoa && e.contains(document.activeElement) && d.parentElement) d.parentElement.scrollTop += y() - t.y;
      // Ba câu mẫu cao hơn chỗ trống sẵn có (điện thoại): phần còn lệch thì trượt tới, không nhảy
      const con = t.y - y();
      if (khoa && Math.abs(con) > 4 && !prefersReducedMotion()) {
        truoc.current = { khoa, y: y() };
        e.animate([{ transform: `translateY(${con}px)` }, { transform: "translateY(0)" }], { duration: 420, easing: "cubic-bezier(0.22, 1, 0.36, 1)" });
        return;
      }
    }
    truoc.current = { khoa, y: y() };
  });
  return <div ref={dem} aria-hidden className="shrink" />;
}
