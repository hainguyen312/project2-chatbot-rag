"use client";
/** Nút [Soạn văn bản] trên ô chat và danh sách loại đang bật (docs/specs/drafting-v1/07-sua-bang-loi.md mục 12). Bấm một loại là mở thẻ, không gọi mô hình. */
import { useEffect, useEffectEvent, useRef } from "react";
import { FilePenLine, FileSearch, Paperclip, X } from "lucide-react";
import { NutMoTep } from "@/components/chat/MoTep";
import type { LoaiSoan } from "@/lib/draft-luu";

const hoaDau = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

const NUT = "nut-soan-van-ban", KHUNG = "danh-sach-soan";
/** Hai nút trên ô chat: [Soạn văn bản] và [Rà soát hợp đồng]. */
const nutTren = "inline-flex min-h-8 items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-1 text-[13px] font-medium outline-none transition-colors hover:bg-[var(--bg-hover)] focus-visible:shadow-[var(--focus-ring)] disabled:opacity-60";
const vienTren = { border: "1px solid var(--border-strong)", color: "var(--text-primary)" };

export function NutSoan({ mo, ban, onClick }: { mo: boolean; ban: boolean; onClick: () => void }) {
  return (
    <button id={NUT} type="button" aria-expanded={mo} aria-controls={mo ? KHUNG : undefined} disabled={ban} onClick={onClick}
      className={nutTren} style={vienTren}>
      <FilePenLine size={15} aria-hidden />Soạn văn bản
    </button>
  );
}

/** `onChonTep`: mở ô chọn tệp của chat, chưa gửi gì đi. Không có (chưa đăng nhập, tắt cờ rà soát trong chat) thì là liên kết tới trang rà soát. */
export function NutRaSoat({ ban, onChonTep }: { ban: boolean; onChonTep?: () => void }) {
  const trong = <><FileSearch size={15} aria-hidden />Rà soát hợp đồng</>;
  if (!onChonTep && !ban) return <a href="/review" className={nutTren} style={vienTren}>{trong}</a>;
  return <button type="button" disabled={ban} onClick={onChonTep} className={nutTren} style={vienTren}>{trong}</button>;
}

/** Chỉ dựng khi đang mở. Esc, nút đóng hoặc bấm ra ngoài thì đóng; hai cách đầu trả tiêu điểm về nút. */
export function DanhSachSoan({ loai, ban, onChon, onDong, onTep }: { loai: LoaiSoan[]; ban: boolean; onChon: (l: LoaiSoan) => void; onDong: () => void; onTep: (f: File) => void }) {
  const khung = useRef<HTMLDivElement>(null), dong = useEffectEvent(onDong);
  useEffect(() => {
    khung.current?.querySelector<HTMLButtonElement>("li button")?.focus();
    const phim = (e: KeyboardEvent) => { if (e.key === "Escape") { dong(); document.getElementById(NUT)?.focus(); } };
    const bam = (e: PointerEvent) => { const t = e.target as Node; if (!khung.current?.contains(t) && !document.getElementById(NUT)?.contains(t)) dong(); };
    document.addEventListener("keydown", phim);
    document.addEventListener("pointerdown", bam);
    return () => { document.removeEventListener("keydown", phim); document.removeEventListener("pointerdown", bam); };
  }, []);
  return (
    <div ref={khung} id={KHUNG} role="group" aria-label="Chọn loại văn bản" className="mb-2 rounded-xl p-2"
      style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" }}>
      <div className="flex items-center justify-between gap-2 pl-2">
        <p className="text-sm font-medium">Bạn muốn soạn loại nào?</p>
        <button type="button" onClick={() => { onDong(); document.getElementById(NUT)?.focus(); }} title="Đóng" aria-label="Đóng danh sách loại văn bản"
          className="flex h-10 w-10 items-center justify-center rounded-lg outline-none hover:bg-[var(--bg-hover)] focus-visible:shadow-[var(--focus-ring)]" style={{ color: "var(--text-secondary)" }}>
          <X size={16} aria-hidden />
        </button>
      </div>
      <ul className="max-h-[40vh] overflow-y-auto p-1">
        {loai.map((l) => (
          <li key={l.ma}>
            <button type="button" disabled={ban} onClick={() => onChon(l)}
              className="w-full rounded-lg px-2 py-2 text-left outline-none transition-colors hover:bg-[var(--bg-hover)] focus-visible:shadow-[var(--focus-ring)] disabled:opacity-60">
              <span className="block text-[15px] font-medium">{hoaDau(l.ten)}</span>
              <span className="mt-0.5 block text-[13px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>{l.mo_ta}</span>
            </button>
          </li>
        ))}
      </ul>
      <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1.5 px-2 pb-1 pt-2.5" style={{ borderTop: "1px solid var(--border)" }}>
        <NutMoTep ban={ban} onTep={onTep} />
        <p className="min-w-0 flex-1 basis-48 text-[13px]" style={{ color: "var(--text-secondary)" }}>Sửa tiếp văn bản cũ từ file Word web đã tải về. File được đọc ngay trên máy bạn.</p>
      </div>
    </div>
  );
}

/** [Soạn văn bản này] dưới câu trả lời về một loại đang soạn được. */
export function NutSoanNay({ ten, ban, onClick }: { ten: string; ban: boolean; onClick: () => void }) {
  return (
    <button type="button" disabled={ban} onClick={onClick}
      className="mt-3 inline-flex min-h-10 items-center gap-1.5 rounded-lg px-3.5 py-1.5 text-left text-sm font-medium outline-none transition-colors hover:bg-[var(--bg-hover)] focus-visible:shadow-[var(--focus-ring)] disabled:opacity-60"
      style={{ border: "1px solid var(--border-strong)", color: "var(--text-primary)" }}>
      <FilePenLine size={15} className="shrink-0" aria-hidden /><span>Soạn văn bản này <span className="font-normal" style={{ color: "var(--text-secondary)" }}>({ten})</span></span>
    </button>
  );
}

/** Dưới hướng dẫn cho loại chưa có mẫu: mở ô chọn tệp của chat. Chưa gửi gì đi, người dùng còn xem tệp rồi mới bấm gửi. */
export function MoiRaSoat({ loi, ban, onClick }: { loi: string; ban: boolean; onClick: () => void }) {
  return (
    <div className="mt-3">
      <p className="text-sm" style={{ color: "var(--text-secondary)" }}>{loi}</p>
      <button type="button" disabled={ban} onClick={onClick}
        className="mt-1.5 inline-flex min-h-10 items-center gap-1.5 rounded-lg px-3.5 py-1.5 text-left text-sm font-medium outline-none transition-colors hover:bg-[var(--bg-hover)] focus-visible:shadow-[var(--focus-ring)] disabled:opacity-60"
        style={{ border: "1px solid var(--border-strong)", color: "var(--text-primary)" }}>
        <Paperclip size={15} className="shrink-0" aria-hidden />Tôi có bản sẵn, rà soát giúp
      </button>
    </div>
  );
}
