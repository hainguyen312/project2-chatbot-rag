"use client";

/** Trạng thái hướng dẫn hỏi câu đầu tiên ở trang chat (cờ HUONG_DAN). Luật và câu chữ ở lib/huong-dan.ts. */
import { MouseEvent, RefObject, useState, useSyncExternalStore } from "react";
import { useHuongDanSoan } from "@/hooks/useHuongDanSoan";
import { HUONG_DAN } from "@/lib/flags";
import { chuaHoiGi, coAnToan, daXem, ghiDaXem, ngheDaXem, theBuoc2 } from "@/lib/huong-dan";
import type { Chat } from "@/store/chat-store";

export function useHuongDan({ uid, daTai, chats, chat, chu, ban, oNhap, duocSoan, coLuu }: {
  uid: string | null;
  /** Danh sách chat của người này đã tải xong. */
  daTai: boolean; chats: Chat[]; chat: Chat | null;
  /** Chữ trong ô nhập. */
  chu: string;
  /** Đang gửi, đang chờ hoặc chữ trả lời đang chạy. */
  ban: boolean; oNhap: RefObject<HTMLTextAreaElement | null>;
  /** Được soạn văn bản; đang bật lưu vào tài khoản. */
  duocSoan: boolean; coLuu: boolean;
}) {
  const soan = useHuongDanSoan({ chat, duocSoan, coLuu });
  const xemRoi = useSyncExternalStore(ngheDaXem, () => daXem("hoi"), () => true);
  /** Người dùng tự bấm "Xem hướng dẫn". `so`: số tin lúc bấm; có tin mới thì thẻ tự đóng. */
  const [mo, setMo] = useState<{ chatId: string | null; so: number; lan: number } | null>(null);
  /** Đoạn chat đang được dẫn qua bước 2. `loi`: lượt vừa rồi hỏng nên chưa có gì để dẫn; hỏi lại được thì dẫn tiếp. */
  const [theo, setTheo] = useState<{ chatId: string; xong: boolean; loi: boolean } | null>(null);
  if (theo && theo.chatId !== chat?._id) setTheo(null);             // sang đoạn chat khác thì thẻ không đi theo

  const so = chat?.messages.length ?? 0, an = coAnToan(chat);
  const tuMo = !!mo && mo.so === so && (so === 0 || mo.chatId === chat?._id);
  const tuHien = !!uid && daTai && !xemRoi && so === 0 && chuaHoiGi(chats);
  const buoc1 = HUONG_DAN && !an && (tuMo || tuHien);

  // Ô nhập có chữ hay không chỉ xét lúc thẻ hiện ra hoặc lúc vừa đăng nhập. Đổi theo từng phím thì thẻ co giãn và đẩy ô nhập đang gõ.
  const lan = tuMo ? mo.lan : 0, khoa = buoc1 ? `${uid}:${lan}` : "";
  const [luc, setLuc] = useState({ khoa: "", coChu: false });
  if (luc.khoa !== khoa) setLuc({ khoa, coChu: !!chu.trim() });

  const buoc2 = HUONG_DAN && !an && !ban && !buoc1 && theo && theo.chatId === chat?._id && !theo.loi ? theBuoc2(chat.messages.at(-1)) : null;
  /** Nút vừa bấm bằng bàn phím sắp biến mất: đưa tiêu điểm về ô nhập. Bấm bằng tay thì thôi, để điện thoại không bật bàn phím. */
  const veO = (e: MouseEvent) => { if (e.detail === 0) oNhap.current?.focus({ preventScroll: true }); };
  return {
    soan, buoc1, coChu: luc.coChu, lan, khoa, buoc2, an, xong: !!buoc2 && !!theo?.xong, idx: so - 1,
    /** "Bỏ qua" hoặc "Đã hiểu". */
    dong(e: MouseEvent) { if (buoc1) ghiDaXem("hoi"); setMo(null); setTheo(null); veO(e); },
    /** "Xem hướng dẫn": đang điền dở văn bản thì mở hướng dẫn soạn, còn lại mở bước 1. */
    moLai() { if (soan.dangDien) soan.moLai(); else setMo((m) => ({ chatId: chat?._id ?? null, so, lan: (m?.lan ?? 0) + 1 })); },
    /** Tin của người dùng vừa lưu xong vào đoạn chat này. */
    daGui(chatId: string) {
      if (buoc1) { ghiDaXem("hoi"); setMo(null); setTheo({ chatId, xong: false, loi: false }); }
      else setTheo((t) => (t && !t.xong ? { ...t, loi: false } : null));
    },
    /** Lượt vừa gửi hỏng: mất mạng, máy chủ báo lỗi, hoặc luồng trả lời báo lỗi hay đứt giữa chừng. */
    daLoi() { setTheo((t) => t && { ...t, loi: true }); },
    /** Mở khung căn cứ của câu trả lời ở vị trí này. */
    daMoCanCu(idx: number) { if (buoc2 && idx === so - 1) setTheo((t) => t && { ...t, xong: true }); },
  };
}
export type HuongDan = ReturnType<typeof useHuongDan>;
