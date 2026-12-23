"use client";

/**
 * Linh vật dê thẩm phán ở góc trên bên phải khung chat. Lúc chờ: thở, chớp mắt, gõ búa; đang trả lời: ngước nhìn, hiện bong bóng suy nghĩ;
 * vừa có câu trả lời (`answers` tăng): bóng đèn sáng trên đầu, gõ búa hai cái rồi về dáng chờ.
 * Chuyển động chạy mãi cạnh chỗ đọc nên phải tắt được: bấm vào linh vật để dừng/chạy, nhớ lựa chọn trên trình duyệt.
 * Máy bật "giảm chuyển động" và chưa chọn gì → đứng yên.
 */
import { useEffect, useState, useSyncExternalStore } from "react";
import Image from "next/image";
import { LottiePlayer, preloadLottie } from "./LottiePlayer";

const KEY = "mascot-motion";
const ANSWER_MS = 4200; // mascot-answer.json dài 3,8 giây; khung cuối trùng dáng chờ nên chờ dư một chút không bị giật
const REDUCE = "(prefers-reduced-motion: reduce)";
const listeners = new Set<() => void>();
let chosen: boolean | null = null; // lựa chọn trong phiên, dùng khi localStorage bị chặn

function subscribe(fn: () => void) {
  const mq = window.matchMedia(REDUCE);
  listeners.add(fn);
  mq.addEventListener("change", fn);
  return () => { listeners.delete(fn); mq.removeEventListener("change", fn); };
}
function isMoving() {
  if (chosen !== null) return chosen;
  try {
    const saved = localStorage.getItem(KEY);
    if (saved) return saved === "on";
  } catch { /* không đọc được: theo cài đặt của máy */ }
  return !window.matchMedia(REDUCE).matches;
}
function setMoving(on: boolean) {
  chosen = on;
  try { localStorage.setItem(KEY, on ? "on" : "off"); } catch { /* chỉ nhớ trong phiên */ }
  listeners.forEach((fn) => fn());
}

type Phase = "idle" | "thinking" | "answer";
const PHASES: Phase[] = ["idle", "thinking", "answer"];
const fileOf = (phase: Phase) => `/lottie/mascot-${phase}.json`;

/** Đổi trạng thái không chớp: hình đang hiện giữ nguyên tới khi hình mới vẽ xong khung đầu; lúc mới vào thì hiện hình tĩnh. */
function MovingMascot({ phase, run, width, height }: { phase: Phase; /** đổi số thì phát lại từ đầu */ run: number; width: number; height: number }) {
  const next = { id: `${phase}-${run}`, phase };
  const [shown, setShown] = useState<typeof next | null>(null);
  useEffect(() => { PHASES.forEach((p) => preloadLottie(fileOf(p))); }, []);

  const layers = shown && shown.id !== next.id ? [shown, next] : [next];
  return (
    <span className="relative block" style={{ width, height }}>
      {!shown && <Image src="/mascot.svg" alt="" width={width} height={height} unoptimized />}
      {layers.map((l) => (
        <LottiePlayer key={l.id} src={fileOf(l.phase)} loop={l.phase !== "answer"} width={width} height={height}
          className="absolute inset-0" style={{ visibility: l.id === shown?.id ? "visible" : "hidden" }} onReady={() => setShown(l)} />
      ))}
    </span>
  );
}

export function Mascot({ height, thinking = false, answers = 0, className = "" }: {
  height: number; thinking?: boolean; /** số câu trả lời đã nhận trong phiên */ answers?: number; className?: string;
}) {
  const [phase, setPhase] = useState<Phase>(thinking ? "thinking" : "idle");
  const [prev, setPrev] = useState({ thinking, answers });
  if (prev.thinking !== thinking || prev.answers !== answers) {
    setPrev({ thinking, answers });
    if (prev.answers !== answers) setPhase("answer");
    else if (thinking) setPhase("thinking");
    else if (phase === "thinking") setPhase("idle"); // xong mà không có câu trả lời (lỗi): không bật đèn
  }
  useEffect(() => {
    if (phase !== "answer") return;
    const t = setTimeout(() => setPhase("idle"), ANSWER_MS);
    return () => clearTimeout(t);
  }, [phase, answers]);

  const moving = useSyncExternalStore(subscribe, isMoving, () => false);
  const width = Math.round((height * 252) / 244);
  const label = moving ? "Dừng chuyển động của linh vật" : "Cho linh vật chuyển động";
  return (
    <button type="button" onClick={() => setMoving(!moving)} title={label} aria-label={label}
      className={`shrink-0 rounded-xl ${className}`} style={{ width, height }}>
      {moving
        ? <MovingMascot phase={phase} run={phase === "answer" ? answers : 0} width={width} height={height} />
        : <Image src="/mascot.svg" alt="" width={width} height={height} unoptimized />}
    </button>
  );
}
