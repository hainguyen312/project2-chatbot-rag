"use client";
/** Khung trên ô chat khi file kẹp vào là văn bản đã soạn trên VNLaw, hoặc file khác mà máy chủ đọc được để điền bảng (cờ DRAFTING_IMPORT) (docs/specs/drafting-v1/10-sua-file-tai-len.md). Chưa bấm thì chưa gửi gì. */
import { useId, type Ref } from "react";
import { X } from "lucide-react";
import { AttachmentChip } from "@/components/chat/ReviewCard";
import { chinh, nut, phu } from "@/components/chat/HopThoai";
import { GHI_RO } from "@/lib/nhap-tep";

export function KhungTep({ ten, tep, nhac, ban, dangDoc, hong, loi, onSua, onRaSoat, onBo }: {
  /** Loại văn bản của file VNLaw; không có là file khác, phải gửi lên máy chủ mới đọc được. */ ten?: string;
  /** Đang gửi và đọc file. */ dangDoc?: boolean; /** File VNLaw có dữ liệu đi kèm bị hỏng. */ hong?: boolean; loi?: string;
  tep: File; /** Đã bấm gửi mà câu chưa rõ muốn sửa hay rà soát. */ nhac: boolean; ban: boolean; onSua: () => void; onRaSoat: () => void; onBo: () => void;
}) {
  const id = useId();
  return (
    <div role="group" aria-labelledby={id} className="mb-2 rounded-xl px-3.5 py-3" style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" }}>
      <div className="flex items-center gap-1.5">
        <div className="min-w-0 flex-1"><AttachmentChip a={{ type: "file", name: tep.name, size: tep.size }} /></div>
        <button type="button" disabled={ban} onClick={onBo} title="Bỏ tệp" aria-label="Bỏ tệp đính kèm"
          className="-mr-1.5 inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-md outline-none hover:bg-[var(--bg-hover)] focus-visible:shadow-[var(--focus-ring)] disabled:opacity-60"><X size={18} aria-hidden /></button>
      </div>
      <p id={id} role="status" className="mt-2 text-[15px]">{ten ? `Đây là ${ten} bạn đã soạn trên VNLaw. Bạn muốn làm gì?` : "Bạn muốn làm gì với file này?"}</p>
      {!ten && (
        <div className="mt-1 space-y-1 text-[13px] leading-normal" style={{ color: "var(--text-secondary)" }}>
          {hong && <p>File do VNLaw tạo nhưng dữ liệu đi kèm đã bị thay đổi, nên chỉ đọc lại được từ chữ trong file.</p>}
          <p>{GHI_RO}</p>
        </div>
      )}
      {loi && <p role="alert" className="mt-1.5 text-[13px]" style={{ color: "var(--danger-text)" }}>{loi}</p>}
      {dangDoc && <p role="status" className="mt-1.5 text-[13px]" style={{ color: "var(--text-primary)" }}>Đang đọc file. Bản scan có thể mất một lúc…</p>}
      {nhac && <p role="alert" className="mt-1 text-[13px]" style={{ color: "var(--text-secondary)" }}>Chưa gửi gì. Bạn chọn một trong hai việc dưới đây nhé.</p>}
      <div className="mt-2.5 flex flex-wrap gap-2">
        <button type="button" disabled={ban} onClick={onSua} className={nut} style={chinh}>Sửa nội dung</button>
        <button type="button" disabled={ban} onClick={onRaSoat} className={nut} style={phu}>Rà soát hợp đồng</button>
      </div>
    </div>
  );
}

/**
 * Người dùng nhờ sửa file mà hệ thống không sửa được file đó: nói ra và để họ chọn, không tự đi rà soát (docs/specs/drafting-v1/10-sua-file-tai-len.md mục 3).
 * Chưa bấm thì chưa gửi, chưa lưu gì. Khung nhận tiêu điểm được để bấm gửi lại thì đưa người dùng về đây.
 */
export function KhungKhongSua({ ref, tep, soanDuoc, hong, ban, onRaSoat, onHoiDap, onSoan, onBo }: {
  ref: Ref<HTMLDivElement>; tep: File; soanDuoc: boolean; /** File VNLaw có dữ liệu đi kèm bị thay đổi. */ hong: boolean; ban: boolean;
  onRaSoat: () => void; onHoiDap?: () => void; onSoan?: () => void; onBo: () => void;
}) {
  const id = useId();
  return (
    <div ref={ref} tabIndex={-1} role="group" aria-labelledby={id} className="mb-2 rounded-xl px-3.5 py-3 outline-none focus:shadow-[var(--focus-ring)]"
      style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" }}>
      <div className="flex items-center gap-1.5">
        <div className="min-w-0 flex-1"><AttachmentChip a={{ type: "file", name: tep.name, size: tep.size }} /></div>
        <button type="button" disabled={ban} onClick={onBo} title="Bỏ tệp" aria-label="Bỏ tệp đính kèm"
          className="-mr-1.5 inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-md outline-none hover:bg-[var(--bg-hover)] focus-visible:shadow-[var(--focus-ring)] disabled:opacity-60"><X size={18} aria-hidden /></button>
      </div>
      <p id={id} className="mt-2 text-[15px]">
        Hệ thống chưa sửa trực tiếp được file này. {soanDuoc && "Hiện chỉ sửa được file Word do VNLaw soạn. "}Bạn có muốn rà soát hợp đồng này không?
      </p>
      {soanDuoc && hong && <p className="mt-1 text-[13px]" style={{ color: "var(--text-secondary)" }}>File này do VNLaw tạo nhưng dữ liệu đi kèm đã bị thay đổi nên không mở lại được.</p>}
      <div className="mt-2.5 flex flex-wrap gap-2">
        <button type="button" disabled={ban} onClick={onRaSoat} className={nut} style={chinh}>Rà soát hợp đồng</button>
        {onHoiDap && <button type="button" disabled={ban} onClick={onHoiDap} className={nut} style={phu}>Chỉ hỏi đáp</button>}
        {onSoan && <button type="button" disabled={ban} onClick={onSoan} className={nut} style={phu}>Soạn văn bản mới</button>}
      </div>
    </div>
  );
}
