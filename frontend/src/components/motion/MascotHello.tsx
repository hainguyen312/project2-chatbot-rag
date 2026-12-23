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

export function MascotHello({ height = 168, greeting = "Xin chào!", bubble = "right", className = "" }: {
  height?: number; /** chữ trong bong bóng; để rỗng thì không hiện */ greeting?: string; bubble?: "right" | "top"; className?: string;
}) {
  const [waves, setWaves] = useState(0);
  const freeAt = useRef(0);
  const width = Math.round((height * 252) / 244);

  // Tính lại lúc hình thật sự hiện (onShow): mạng chậm cũng không bị vẫy chen ngang
  useEffect(() => { freeAt.current = performance.now() + HELLO_MS; }, []);
  function wave() {
    const now = performance.now();
    if (now < freeAt.current) return;
    freeAt.current = now + WAVE_MS;
    setWaves((n) => n + 1);
  }

  return (
    <div className={`relative ${className}`} style={{ width, height }}>
      <button type="button" onClick={wave} onPointerEnter={(e) => { if (e.pointerType === "mouse") wave(); }}
        aria-label="Linh vật dê thẩm phán vẫy tay chào" className="block rounded-2xl" style={{ width, height }}>
        <LottieSwap id={`${waves}`} src={waves > 0 ? WAVE : HELLO} width={width} height={height} preload={FILES}
          onShow={() => { freeAt.current = performance.now() + (waves > 0 ? WAVE_MS : HELLO_MS); }} />
      </button>
      {greeting && (
        <span className={`anim-fade-up pointer-events-none absolute whitespace-nowrap rounded-2xl font-medium ${bubble === "top"
          ? "bottom-full right-0 mb-1 rounded-br-sm px-2.5 py-1 text-[13px]" : "left-[88%] top-[8%] rounded-bl-sm px-3 py-1.5 text-[14px]"}`}
          style={{ background: "var(--bg-surface)", color: "var(--text-primary)", border: "1px solid var(--border-strong)", boxShadow: "var(--shadow-sm)", animationDelay: "900ms" }}>
          {greeting}
        </span>
      )}
    </div>
  );
}
