import { useEffect, useRef, useState, type ReactNode } from "react";
import {
  ArrowRight, BookOpen, Building2, Check, FileSearch, FileText, Handshake,
  Landmark, MessagesSquare, PenLine, Scale, TriangleAlert, UserRound,
} from "lucide-react";
import s from "./FeatureMotion.module.css";

export function InkLines() {
  return (
    <svg className={s.ink} viewBox="0 0 1440 800" preserveAspectRatio="none" fill="none" aria-hidden>
      {[0, 1].map(side => (
        <g key={side} transform={side ? "translate(1440 800) rotate(180)" : undefined}>
          {Array.from({ length: 13 }, (_, i) => (
            <path key={i} pathLength={1} style={{ animationDelay: `${i * 58}ms` }}
              d={`M-30 ${210 + i * 17} C${116 + i * 12} ${240 - i * 20} ${100 + i * 8} ${710 - i * 19} 480 ${750 - i * 8}`} />
          ))}
        </g>
      ))}
    </svg>
  );
}

// Một cột: ưu tiên hình minh họa gần giữa màn hình, kể cả khi cuộn ngược.
const motionKey = "vnlaw-feature-motion";
export function useFeaturePlayback() {
  const [reduced, setReduced] = useState(false);
  const [optIn, setOptIn] = useState(false);
  function toggleMotion() {
    const next = !optIn;
    setOptIn(next);
    try { sessionStorage.setItem(motionKey, next ? "1" : "0"); } catch { /* Chỉ giữ trong trang hiện tại. */ }
  }
  const grid = useRef<HTMLUListElement>(null);
  const [active, setActive] = useState<number | null>(null);
  useEffect(() => {
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    function refresh() {
      setReduced(media.matches);
      try { setOptIn(sessionStorage.getItem(motionKey) === "1"); } catch { /* Không có bộ nhớ phiên. */ }
    }
    refresh();
    media.addEventListener("change", refresh);
    return () => media.removeEventListener("change", refresh);
  }, []);
  useEffect(() => {
    const frames = Array.from(grid.current!.querySelectorAll<HTMLElement>("[data-preview]"));
    const single = window.matchMedia("(hover: none) and (max-width: 767px), (hover: none) and (max-height: 560px)");
    let raf = 0;
    function update() {
      raf = 0;
      let nearest = -1;
      let distance = Infinity;
      const center = (window.innerHeight + 64) / 2; // Trừ thanh điều hướng cố định.
      frames.forEach((frame, i) => {
        const { top, bottom, height } = frame.getBoundingClientRect();
        const visible = Math.min(bottom, window.innerHeight) - Math.max(top, 64);
        const delta = Math.abs(top + height / 2 - center);
        if (visible >= height * .45 && delta < distance) {
          nearest = i;
          distance = delta;
        }
      });
      setActive(nearest);
    }
    function schedule() {
      if (!raf) raf = requestAnimationFrame(update);
    }
    function stop() {
      window.removeEventListener("scroll", schedule);
      window.removeEventListener("resize", schedule);
      cancelAnimationFrame(raf);
      raf = 0;
    }
    function sync() {
      stop();
      if (!single.matches || (reduced && !optIn)) {
        setActive(null);
        return;
      }
      update();
      window.addEventListener("scroll", schedule, { passive: true });
      window.addEventListener("resize", schedule);
    }
    sync();
    single.addEventListener("change", sync);
    return () => {
      stop();
      single.removeEventListener("change", sync);
    };
  }, [reduced, optIn]);
  return { grid, active, reduced, optIn, toggleMotion };
}

export function replayFeature(card: HTMLElement) {
  const scene = card.querySelector("[data-preview]");
  for (const animation of scene?.getAnimations({ subtree: true }) ?? []) {
    if (animation instanceof CSSAnimation) {
      animation.currentTime = 0;
      animation.play();
    }
  }
}

export function FeatureMotion({ playing, children }: { playing: boolean; children: ReactNode }) {
  return (
    <div className={s.frame} data-preview="" aria-hidden>
      <div className={s.plane}>
        <div className={s.scene} data-play={playing}>{children}</div>
      </div>
    </div>
  );
}

export function MockChat() {
  const answer = "Bạn có thể yêu cầu công ty trả đủ tiền lương còn nợ. Mình đã tìm thấy căn cứ để bạn đối chiếu.";
  return (
    <>
      <div className={s.bubble}>Công ty nợ lương 2 tháng, tôi nên làm gì?</div>
      <div className={s.response}>
        <strong><Scale /> VNLaw</strong>
        <p>{answer.split(" ").map((word, i) => (
          <span key={i} style={{ animationDelay: `${720 + i * 56}ms` }}>{word} </span>
        ))}</p>
      </div>
      <div className={s.citation}><BookOpen /> Bộ luật Lao động <ArrowRight /></div>
    </>
  );
}

export function MockSituation() {
  return (
    <>
      <svg viewBox="0 0 500 280" className={s.route} preserveAspectRatio="none" fill="none">
        <path pathLength="1" d="M122 60 V72 Q122 92 142 92 H230 Q250 92 250 112 V129" />
        <path pathLength="1" d="M378 60 V72 Q378 92 358 92 H270 Q250 92 250 112 V129" />
        <path pathLength="1" d="M250 162 V173 Q250 185 232 185 H96 Q80 185 80 198 V209 M250 162 V209 M250 162 V173 Q250 185 268 185 H404 Q420 185 420 198 V209" />
      </svg>
      <div className={s.party}><UserRound /> Người lao động</div>
      <div className={s.party}><Building2 /> Công ty</div>
      <div className={s.issue}><MessagesSquare /> Chậm trả lương</div>
      <div className={s.options}>
        <span><FileText /> Yêu cầu</span><span><Handshake /> Hòa giải</span><span><Landmark /> Khởi kiện</span>
      </div>
    </>
  );
}

export function MockReview() {
  return (
    <>
      <div className={s.pages}>
        <strong><FileSearch /> Hợp đồng thuê nhà</strong>
        <div className={s.lines} />
        <span>Phạt cọc gấp ba</span>
        <div className={s.lines} />
        <span>Tăng giá bất kỳ lúc nào</span>
        <div className={s.lines} />
        <i className={s.scan} />
      </div>
      <div className={s.flag}><TriangleAlert /> Cần lưu ý</div>
      <div className={s.flag}><FileSearch /> Bất lợi cho bạn</div>
    </>
  );
}

export function MockDraft() {
  return (
    <>
      <div className={s.bubble}>Soạn hợp đồng thuê nhà <b>6 triệu</b>/tháng, <b>12 tháng</b>.</div>
      <div className={s.form}>
        <strong><PenLine /> Hợp đồng thuê nhà</strong>
        <div className={s.values}>
          <div>Giá thuê mỗi tháng<span>6.000.000 đồng</span></div>
          <div>Thời hạn thuê<span>12 tháng</span></div>
        </div>
        <div className={s.created}><Check /> Đã tạo văn bản <ArrowRight /> Rà soát bản này</div>
      </div>
    </>
  );
}
