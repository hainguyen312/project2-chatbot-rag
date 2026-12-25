"use client";

/** Hướng dẫn lần đầu soạn văn bản ở trang chat (cờ HUONG_DAN): thẻ trên thẻ điền, và lời nhắc tải Word sau khi tạo xong. */
import { MouseEvent, useState, useSyncExternalStore } from "react";
import { maTheFile } from "@/components/chat/DraftDoc";
import { openCard } from "@/lib/drafting";
import { HUONG_DAN } from "@/lib/flags";
import { coAnToan, daXem, ghiDaXem, ngheDaXem } from "@/lib/huong-dan";
import type { Chat } from "@/store/chat-store";

/** Nút vừa bấm bằng bàn phím sắp biến mất: đưa tiêu điểm tới thứ nằm cạnh nó. */
const veToi = (e: MouseEvent, id: string) => { if (e.detail === 0) document.getElementById(id)?.focus({ preventScroll: true }); };

export function useHuongDanSoan({ chat, duocSoan, coLuu }: {
  chat: Chat | null;
  /** Tài khoản này được soạn văn bản. */
  duocSoan: boolean;
  /** Đang bật lưu vào tài khoản: đóng tab không mất hẳn, nên không nói "đóng tab là mất". */
  coLuu: boolean;
}) {
  const xemRoi = useSyncExternalStore(ngheDaXem, () => daXem("soan"), () => true);
  /** Người dùng tự bấm "Xem hướng dẫn" khi thẻ điền này đang mở. */
  const [mo, setMo] = useState<{ id: string; lan: number } | null>(null);
  /** Văn bản đầu tiên, vừa tạo trong lần mở trang này. */
  const [vuaTao, setVuaTao] = useState<string | null>(null);
  const bat = HUONG_DAN && duocSoan && !!chat && !coAnToan(chat), dangDien = bat ? openCard(chat.messages) : null;
  if (mo && mo.id !== dangDien?.id) setMo(null);                    // thẻ đã đóng, đã tạo xong, hoặc sang đoạn chat khác
  const tuMo = !!dangDien && mo?.id === dangDien.id;
  // Lần đầu tự hiện chỉ ở thẻ soạn mới; sửa văn bản cũ thì chỉ hiện khi người dùng bấm xem
  const the = dangDien && (tuMo || (!xemRoi && !dangDien.sua)) ? dangDien : null;
  return {
    coLuu,
    /** Thẻ điền có hướng dẫn nằm ngay trên. */
    dien: the && { id: the.id, sua: the.sua ?? 0, lan: tuMo ? mo!.lan : 0 },
    /** Mã văn bản có lời nhắc tải Word nằm ngay dưới. */
    nhacTai: bat && !coLuu ? vuaTao : null,
    /** Đoạn đang mở có thẻ điền chưa xong. */
    dangDien: !!dangDien,
    moLai() { if (dangDien) setMo((m) => ({ id: dangDien.id, lan: (m?.lan ?? 0) + 1 })); },
    daHieu(e: MouseEvent) { ghiDaXem("soan"); setMo(null); if (the) veToi(e, `draft-${the.id}`); },
    daHieuTai(e: MouseEvent) { setVuaTao(null); if (vuaTao) veToi(e, maTheFile(vuaTao)); },
    /** Vừa tạo xong phiên bản đầu tiên của một văn bản. */
    daTao(id: string) {
      if (the) { ghiDaXem("soan"); setMo(null); }
      if (bat && !coLuu && !daXem("tai_word")) { ghiDaXem("tai_word"); setVuaTao(id); }
    },
  };
}
