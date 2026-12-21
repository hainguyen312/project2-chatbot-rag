"use client";

/**
 * Hiệu ứng chuyển cảnh dùng chung cho khung chat.
 *
 * - useFlip: phần tử giữ nguyên trong DOM nhưng đổi chỗ (ô nhập: giữa màn hình ↔ đáy) → trượt từ chỗ cũ sang chỗ
 *   mới bằng kỹ thuật FLIP (đo trước/sau, chạy transform), không cần thư viện.
 * - useFreshFrom: chỉ số tin nhắn đầu tiên "mới" của đoạn chat đang mở — tin cũ tải từ lịch sử không chạy hiệu ứng,
 *   tin vừa gửi thì có.
 * Người dùng chọn giảm chuyển động (prefers-reduced-motion) thì không chạy gì.
 */
import { RefObject, useLayoutEffect, useRef, useState } from "react";

export function prefersReducedMotion(): boolean {
  return typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
}

/**
 * `key` đổi (vd. đoạn chat trống ↔ có tin) → phần tử trượt từ vị trí cũ tới vị trí mới.
 * Chỉ đo khi `measureEachRender` (trạng thái tĩnh, vd. lúc trống) hoặc lúc `key` đổi, để không đo lại mỗi token
 * khi đang nhận câu trả lời.
 */
export function useFlip<T extends HTMLElement>(ref: RefObject<T | null>, key: string | boolean, measureEachRender: boolean) {
  const last = useRef<DOMRect | null>(null);
  const lastKey = useRef(key);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    const changed = lastKey.current !== key;
    if (!changed && !measureEachRender && last.current) return;
    const rect = el.getBoundingClientRect();
    if (changed && last.current && !prefersReducedMotion()) {
      const dy = last.current.top - rect.top;
      if (Math.abs(dy) > 4) {
        el.animate(
          [{ transform: `translateY(${dy}px)` }, { transform: "translateY(0)" }],
          { duration: 460, easing: "cubic-bezier(0.22, 1, 0.36, 1)" },
        );
      }
    }
    last.current = rect;
    lastKey.current = key;
  });
}

/** Tin có chỉ số ≥ giá trị trả về là tin mới xuất hiện trong phiên này (đổi đoạn chat → mốc đặt lại). */
export function useFreshFrom(chatId: string | null, length: number): number {
  const [mark, setMark] = useState<{ id: string | null; from: number }>({ id: chatId, from: length });
  if (mark.id !== chatId) {
    // Mẫu "suy state từ props" của React: cập nhật ngay trong lúc render, không cần effect
    setMark({ id: chatId, from: length });
    return length;
  }
  return mark.from;
}
