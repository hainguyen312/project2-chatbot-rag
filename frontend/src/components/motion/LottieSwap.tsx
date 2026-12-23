"use client";

/**
 * Đổi qua lại giữa các file Lottie mà không chớp: hình đang hiện giữ nguyên tới khi hình mới vẽ xong khung đầu.
 * `id` đổi thì phát lại từ đầu. `fallback` hiện trong lúc chờ hình đầu tiên. `preload`: các file sẽ cần tới.
 */
import { useEffect, useState, type ReactNode } from "react";
import { LottiePlayer, preloadLottie } from "./LottiePlayer";

type Clip = { id: string; src: string; loop?: boolean };

export function LottieSwap({ id, src, loop = false, width, height, preload, fallback, onShow }: Clip & {
  width: number; height: number; /** mảng hằng, khai báo ngoài component */ preload?: readonly string[];
  fallback?: ReactNode; /** hình mới bắt đầu hiện */ onShow?: () => void;
}) {
  const next: Clip = { id, src, loop };
  const [shown, setShown] = useState<Clip | null>(null);
  useEffect(() => { preload?.forEach(preloadLottie); }, [preload]);

  const layers = shown && shown.id !== id ? [shown, next] : [next];
  return (
    <span className="relative block" style={{ width, height }}>
      {!shown && fallback}
      {layers.map((l) => (
        <LottiePlayer key={l.id} src={l.src} loop={l.loop} width={width} height={height}
          className="absolute inset-0" style={{ visibility: l.id === shown?.id ? "visible" : "hidden" }}
          onReady={() => { setShown(l); onShow?.(); }} />
      ))}
    </span>
  );
}
