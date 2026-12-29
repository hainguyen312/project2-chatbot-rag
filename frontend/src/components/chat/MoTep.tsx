"use client";
/** [Mở file đã tải]: chọn file Word do web tạo để sửa tiếp (docs/specs/drafting-v1/03-thiet-ke.md mục 13). File được đọc ngay trong trình duyệt. */
import { useRef } from "react";
import { FolderOpen } from "lucide-react";
import { HopThoai, nut, phu } from "@/components/chat/HopThoai";
import { CHU_TEP, type TepDaDoc, type TepHopMau } from "@/lib/draft-tep";
import type { MauVanBan } from "@/lib/draft-form";
import { GHI_RO } from "@/lib/nhap-tep";
import type { DraftFile } from "@/lib/drafting";

export const MO_LAI_TEP = "Nội dung nằm trong file Word bạn đã tải về, hệ thống không giữ bản nào.";
export type ChoMoTep = { tep: TepDaDoc; mau: MauVanBan; hop: TepHopMau; the?: { chatId: string; file: DraftFile }; /** File đang kẹp ở ô chat: mở xong mới bỏ khỏi ô. */ kep?: File };

export function NutMoTep({ id, ban, onTep }: { id?: string; ban: boolean; onTep: (f: File) => void }) {
  const o = useRef<HTMLInputElement>(null);
  return (
    <>
      <button type="button" id={id} disabled={ban} onClick={() => o.current?.click()} className={nut} style={phu}><FolderOpen size={16} aria-hidden />Mở file đã tải</button>
      <input ref={o} type="file" hidden aria-label="Chọn file Word đã tải" accept=".docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) onTep(f); }} />
    </>
  );
}

/** Chữ đã bị sửa bằng Word, hoặc mẫu đã đổi: nói trước, người dùng đồng ý mới mở. */
export function HoiMoTep({ cho, onMo, onDong, onDocLai }: { cho: ChoMoTep; onMo: () => void; onDong: () => void; /** Gửi file lên máy chủ để đọc lại từ chữ (DRAFTING_IMPORT). */ onDocLai?: () => void }) {
  const { tep, mau, hop } = cho, docLai = tep.sua_word ? onDocLai : undefined;
  return (
    <HopThoai ten={hop.doi_mau ? "Mẫu đã đổi từ lúc bạn tải file" : "File đã được sửa bằng Word"} onDong={onDong} cacNut={(
      <>
        <button type="button" className={nut} style={phu} onClick={onDong}>Không mở</button>
        <button type="button" className={nut} style={phu} onClick={onMo}>{docLai ? "Dùng giá trị đã lưu" : hop.doi_mau ? "Mở theo mẫu mới" : "Mở các ô đã điền"}</button>
        {docLai && <button type="button" className={nut} style={phu} onClick={docLai}>Đọc lại từ chữ trong file</button>}
      </>
    )}>
      {docLai ? <><p>“Dùng giá trị đã lưu” mở lại các ô như lúc bạn tải file về, không có phần bạn sửa trong Word.</p><p>“Đọc lại từ chữ trong file” lấy theo chữ đang có trong file. {GHI_RO}</p></> : tep.sua_word && <p>{CHU_TEP.sua_word}</p>}
      {hop.doi_mau && <p>File được tạo theo mẫu phiên bản {tep.phien_ban_mau}, mẫu hiện tại là phiên bản {mau.phien_ban}. Mở ra thì văn bản được dựng theo mẫu mới, câu chữ có thể khác file bạn đang giữ.</p>}
      {hop.bo > 0 && <p>Có {hop.bo} mục trong file không còn trong mẫu mới và sẽ không hiện.</p>}
      <p>File trên máy bạn không thay đổi.</p>
    </HopThoai>
  );
}
