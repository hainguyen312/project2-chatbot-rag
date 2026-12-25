"use client";

/** Khách chưa đăng nhập (cờ HUONG_DAN): nút dưới ô nhập, và đưa tiêu điểm về ô nhập khi đăng nhập xong. */
import { RefObject, useEffect, useId, useRef } from "react";
import { LogIn } from "lucide-react";
import { HUONG_DAN } from "@/lib/flags";

export const HOP_DE_HOI = "Đăng nhập để hỏi";
export const HOP_CON_CHU = "Câu hỏi của bạn vẫn còn trong ô. Đăng nhập xong, bấm nút gửi là được.";

export function DangNhapDeGui({ coChu, onMo }: { coChu: boolean; onMo: () => void }) {
  const id = useId();
  return (
    <div className="mt-2.5 flex flex-col items-center gap-2 @min-[40rem]:flex-row @min-[40rem]:gap-3">
      <button type="button" aria-describedby={coChu ? id : undefined}
        onClick={(e) => { e.currentTarget.focus(); onMo(); }}   // Safari không đưa tiêu điểm vào nút vừa bấm
        className="inline-flex min-h-12 w-full shrink-0 items-center justify-center gap-2 rounded-xl px-4 text-[15px] font-medium transition-colors hover:bg-[var(--accent-hover)] @min-[40rem]:min-h-11 @min-[40rem]:w-auto"
        style={{ backgroundColor: "var(--accent)", color: "var(--text-on-accent)" }}>
        <LogIn size={17} aria-hidden />{coChu ? "Đăng nhập để gửi câu này" : "Đăng nhập để bắt đầu hỏi"}
      </button>
      {coChu && <p id={id} className="text-center text-sm" style={{ color: "var(--text-secondary)" }}>Câu bạn viết vẫn còn trong ô sau khi đăng nhập.</p>}
    </div>
  );
}

/**
 * Khách vừa đăng nhập ngay trên trang này, từ bất kỳ nút nào: nút vừa bấm đã biến mất nên tiêu điểm về ô nhập, con trỏ ở cuối chữ.
 * Mở trang khi đã đăng nhập sẵn thì không làm gì.
 */
export function useVeONhap(o: RefObject<HTMLTextAreaElement | null>, laKhach: boolean, uid: string | null) {
  const tungLaKhach = useRef(false);
  useEffect(() => {
    if (laKhach) tungLaKhach.current = true;
    else if (HUONG_DAN && uid && tungLaKhach.current) {
      tungLaKhach.current = false;
      o.current?.focus();
      o.current?.setSelectionRange(o.current.value.length, o.current.value.length);
    }
  }, [o, laKhach, uid]);
}
