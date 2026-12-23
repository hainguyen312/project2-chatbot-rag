"use client";

/**
 * Linh vật chào khách ở landing: nhô lên từ sau bàn, vẫy tay, hiện bong bóng lời chào rồi đứng yên (không lặp mãi cạnh chỗ đọc).
 * Bấm hoặc rê chuột vào thì vẫy lại. Máy bật "giảm chuyển động": hiện hình tĩnh, chỉ vẫy khi người dùng bấm.
 */
import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import Image from "next/image";
import { LottieSwap } from "./LottieSwap";

const REDUCE = "(prefers-reduced-motion: reduce)";
const WAVE_MS = 3300; // mascot-wave.json dài 92 khung (3,07 giây): chưa vẫy xong thì không vẫy lại từ đầu
const HELLO_MS = 3700; // mascot-hello.json dài 104 khung (3,47 giây)
const HELLO = "/lottie/mascot-hello.json";
const WAVE = "/lottie/mascot-wave.json";
const FILES = [WAVE];

function subscribe(fn: () => void) {
  const mq = window.matchMedia(REDUCE);
  mq.addEventListener("change", fn);
  return () => mq.removeEventListener("change", fn);
}

export function MascotHello({ height = 168, greeting = "Xin chào!", className = "" }: {
  height?: number; /** chữ trong bong bóng; để rỗng thì không hiện */ greeting?: string; className?: string;
}) {
  // null khi dựng ở server: chừa đúng khung, chưa vẽ gì, để không nháy hình tĩnh trước lúc nhô lên
  const reduce = useSyncExternalStore<boolean | null>(subscribe, () => window.matchMedia(REDUCE).matches, () => null);
  const [waves, setWaves] = useState(0);
  const freeAt = useRef(0);
  const width = Math.round((height * 252) / 244);

  const still = <Image src="/mascot.svg" alt="" width={width} height={height} unoptimized />;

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
      <button type="button" onClick={wave} onPointerEnter={(e) => { if (e.pointerType === "mouse" && !reduce) wave(); }}
        aria-label="Linh vật dê thẩm phán vẫy tay chào" className="block rounded-2xl" style={{ width, height }}>
        {reduce === null ? null
          : reduce && waves === 0 ? still
          : <LottieSwap id={`${waves}`} src={waves > 0 ? WAVE : HELLO} width={width} height={height} preload={FILES} fallback={reduce ? still : null}
              onShow={() => { freeAt.current = performance.now() + (waves > 0 ? WAVE_MS : HELLO_MS); }} />}
      </button>
      {greeting && reduce !== null && (
        <span className="anim-fade-up pointer-events-none absolute left-[88%] top-[8%] whitespace-nowrap rounded-2xl rounded-bl-sm px-3 py-1.5 text-[14px] font-medium"
          style={{ background: "var(--bg-surface)", color: "var(--text-primary)", border: "1px solid var(--border-strong)", boxShadow: "var(--shadow-sm)", animationDelay: reduce ? "0ms" : "900ms" }}>
          {greeting}
        </span>
      )}
    </div>
  );
}
