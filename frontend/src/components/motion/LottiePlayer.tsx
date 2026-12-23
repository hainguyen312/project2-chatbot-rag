"use client";

/**
 * Phát một file Lottie JSON trong public/lottie (dựng bằng LottieFiles Creator).
 * - Thư viện (lottie-web bản light, SVG, không eval) và file JSON chỉ tải khi phần tử sắp vào màn hình.
 * - Chừa sẵn khung theo `width`/`height` để không xô lệch bố cục khi tải xong.
 * - Lặp: tải sớm, dừng khi ra khỏi màn hình. Một lần: phát khi đã hiện rõ (~35%) rồi giữ khung cuối.
 * - Vẫn chạy khi máy bật "giảm chuyển động": hình nhỏ, đứng tại chỗ, không trượt hay phóng to màn hình.
 * Chỉ để trang trí: luôn aria-hidden, chữ đi kèm mới mang nghĩa.
 */
import { useEffect, useEffectEvent, useRef } from "react";
import type { AnimationItem } from "lottie-web";

const dataCache = new Map<string, Promise<unknown>>();
function loadData(src: string) {
  let p = dataCache.get(src);
  if (!p) {
    p = fetch(src).then((r) => {
      if (!r.ok) throw new Error(`lottie ${src}: ${r.status}`);
      return r.json();
    });
    p.catch(() => dataCache.delete(src));
    dataCache.set(src, p);
  }
  return p;
}

/** Tải sẵn file để lần đầu phát không phải chờ mạng. */
export function preloadLottie(src: string) {
  loadData(src).catch(() => { /* lúc phát sẽ thử tải lại */ });
}

export function LottiePlayer({
  src, width, height, loop = false, delay = 0, className = "", style, onReady,
}: {
  src: string; width: number; height: number; loop?: boolean; delay?: number;
  className?: string; style?: React.CSSProperties;
  /** Gọi khi khung hình đầu đã vẽ xong */ onReady?: () => void;
}) {
  // <span> (không phải <div>) để đặt được cả trong <p>, <button>
  const box = useRef<HTMLSpanElement>(null);
  const ready = useEffectEvent(() => onReady?.());

  useEffect(() => {
    const el = box.current;
    if (!el) return;
    let anim: AnimationItem | null = null;
    let cancelled = false;
    let started = false; // chặn tải hai lần khi IntersectionObserver báo liên tiếp
    let timer: ReturnType<typeof setTimeout> | undefined;

    async function mount() {
      const [{ default: lottie }, data] = await Promise.all([
        import("lottie-web/build/player/lottie_light"),
        loadData(src),
      ]);
      if (cancelled || !el) return;
      anim = lottie.loadAnimation({
        container: el, renderer: "svg", loop, autoplay: false,
        animationData: data,
        rendererSettings: { preserveAspectRatio: "xMidYMid meet" },
      });
      anim.addEventListener("DOMLoaded", () => { if (!cancelled) ready(); });
      timer = setTimeout(() => anim?.play(), delay);
    }

    // Lặp: chỉ chạy khi đang thấy. Một lần: bắt đầu khi lần đầu thấy.
    const io = new IntersectionObserver(([e]) => {
      if (e.isIntersecting) {
        if (!started) { started = true; mount().catch(() => { /* thiếu file: để trống, không vỡ trang */ }); }
        else if (loop) anim?.play();
      } else if (loop) {
        anim?.pause();
      }
    }, loop ? { rootMargin: "120px" } : { threshold: 0.35 });
    io.observe(el);

    return () => {
      cancelled = true;
      clearTimeout(timer);
      io.disconnect();
      anim?.destroy();
    };
  }, [src, loop, delay]);

  return (
    <span ref={box} aria-hidden className={`pointer-events-none block shrink-0 ${className}`}
      style={{ width, height, ...style }} />
  );
}
