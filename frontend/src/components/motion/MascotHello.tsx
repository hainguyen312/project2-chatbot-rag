"use client";

/**
 * Linh vật chào khách ở landing: nhô lên từ sau bàn, vẫy tay, hiện bong bóng lời chào rồi đứng yên (không lặp mãi cạnh chỗ đọc).
 * Bấm hoặc rê chuột vào thì vẫy lại. Vẫn chạy khi máy bật "giảm chuyển động", như các hình Lottie khác (xem LottiePlayer): một lần, đứng tại chỗ.
 */
import { useEffect, useRef, useState } from "react";
import { LottieSwap } from "./LottieSwap";

const WAVE_MS = 3300; // mascot-wave.json dài 92 khung (3,07 giây): chưa vẫy xong thì không vẫy lại từ đầu
const HELLO_MS = 3700; // mascot-hello.json dài 104 khung (3,47 giây)
const HELLO = "/lottie/mascot-hello.json";
const WAVE = "/lottie/mascot-wave.json";
const FILES = [WAVE];

export function MascotHello({ height, delay = 0, greeting = "Xin chào!" }: {
  height: number; /** ms chờ trước khi nhô lên */ delay?: number; /** chữ trong bong bóng; để rỗng thì không hiện */ greeting?: string;
}) {
  const [waves, setWaves] = useState(0);
  const [due, setDue] = useState(false); // hết giờ chờ
  const [shown, setShown] = useState(false); // hình đã hiện (LottiePlayer đợi cuộn tới mới chạy) → bong bóng đi cùng
  const freeAt = useRef(0);
  const width = Math.round((height * 252) / 244);

  useEffect(() => {
    const t = setTimeout(() => setDue(true), delay);
    return () => clearTimeout(t);
  }, [delay]);
  function wave() {
    const now = performance.now();
    if (!shown || now < freeAt.current) return;
    freeAt.current = now + WAVE_MS;
    setWaves((n) => n + 1);
  }

  return (
    <div className="relative" style={{ width, height }}>
      <button type="button" onClick={wave} onPointerEnter={(e) => { if (e.pointerType === "mouse") wave(); }}
        aria-label="Linh vật dê thẩm phán vẫy tay chào" className="block rounded-2xl" style={{ width, height }}>
        {due && <LottieSwap id={`${waves}`} src={waves > 0 ? WAVE : HELLO} width={width} height={height} preload={FILES}
          onShow={() => { setShown(true); freeAt.current = performance.now() + (waves > 0 ? WAVE_MS : HELLO_MS); }} />}
      </button>
      {greeting && shown && (
        <span className="anim-fade-up pointer-events-none absolute right-full top-[22%] mr-1 whitespace-nowrap rounded-2xl rounded-br-sm px-2.5 py-1 text-[13px] font-medium"
          style={{ background: "var(--bg-surface)", color: "var(--text-primary)", border: "1px solid var(--border-strong)", boxShadow: "var(--shadow-sm)", animationDelay: "900ms" }}>
          {greeting}
        </span>
      )}
    </div>
  );
}
