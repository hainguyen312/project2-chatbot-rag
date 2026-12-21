"use client";

/**
 * Chữ "gõ ra" từng ký tự, có con trỏ chạy theo; chạy MỘT lần.
 * - Thuần CSS (mỗi ký tự một animation-delay) nên chạy ngay khi trang vẽ, không chờ JS, không xô bố cục
 *   (ký tự đã chiếm chỗ, chỉ ẩn bằng opacity).
 * - Tách theo grapheme (Intl.Segmenter) để giữ nguyên dấu tiếng Việt.
 * - `onceKey`: mỗi lần tải trang chỉ gõ một lần cho key đó; lần hiển thị sau (vd. mở đoạn chat mới) hiện chữ luôn.
 * - Nằm trong `.reveal` chưa hiện (landing) thì tạm dừng, tới khi cuộn tới mới gõ.
 * Trình đọc màn hình đọc câu nguyên vẹn (sr-only); phần ký tự rời là aria-hidden.
 */
import { Fragment, useEffect, useState } from "react";

export type TypePart = { text: string; style?: React.CSSProperties; className?: string; br?: boolean };

const played = new Set<string>();

function graphemes(s: string): string[] {
  if (typeof Intl !== "undefined" && "Segmenter" in Intl) {
    return Array.from(new Intl.Segmenter("vi", { granularity: "grapheme" }).segment(s), (x) => x.segment);
  }
  return Array.from(s);
}

/** Thời gian gõ xong (ms) — để canh các phần tử hiện sau. */
export function typeDuration(parts: TypePart[] | string, speed = 26, delay = 0) {
  const list = typeof parts === "string" ? [{ text: parts }] : parts;
  return delay + list.reduce((n, p) => n + graphemes(p.text).length, 0) * speed;
}

export function TypeText({ parts, speed = 26, delay = 0, onceKey }: {
  parts: TypePart[] | string; speed?: number; delay?: number; onceKey?: string;
}) {
  const list = typeof parts === "string" ? [{ text: parts }] : parts;
  const full = list.map((p) => p.text).join(" ");
  // Chốt ở lần render đầu: đã gõ ở lần hiển thị trước (cùng lần tải trang) thì hiện chữ luôn.
  // Chỉ đọc `played` ở trình duyệt: trên server module sống qua nhiều request, đọc ở đó sẽ lệch HTML với client.
  const [animate] = useState(() => !(onceKey && typeof window !== "undefined" && played.has(onceKey)));
  useEffect(() => { if (onceKey) played.add(onceKey); }, [onceKey]);

  if (!animate) {
    return <>{list.map((p, i) => (
      <Fragment key={i}><span className={p.className} style={p.style}>{p.text}</span>{p.br && <br />}</Fragment>
    ))}</>;
  }

  let n = 0;
  const total = list.reduce((k, p) => k + graphemes(p.text).length, 0);
  return (
    <>
      <span className="sr-only">{full}</span>
      <span aria-hidden className="type-text">
        {list.map((p, i) => (
          <Fragment key={i}>
            <span className={p.className} style={p.style}>
              {graphemes(p.text).map((g, j) => {
                const idx = n++;
                return (
                  <span key={j} className={idx === total - 1 ? "tw-ch tw-last" : "tw-ch"}
                    style={{ "--tw-d": `${delay + idx * speed}ms`, "--tw-s": `${speed}ms` } as React.CSSProperties}>{g}</span>
                );
              })}
            </span>
            {p.br && <br />}
          </Fragment>
        ))}
      </span>
    </>
  );
}
