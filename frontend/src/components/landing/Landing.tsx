"use client";

/**
 * Landing "/" (thiết kế lại 12/2026, tham khảo bố cục landing Intercom trên Mobbin): giấy kem, tiêu đề serif lớn
 * đậm–nhạt xen kẽ, một ô hỏi ngay giữa hero, nút đen bo tròn, nền chấm lưới, các khối hiện dần khi cuộn.
 * Ô hỏi ở hero mang ViewTransition "ask-box": gửi → sang /chat?q=… và ô hỏi "biến hình" thành ô nhập của khung chat.
 * Người đã đăng nhập vào "/" được chuyển thẳng tới /chat.
 */
import { FormEvent, ViewTransition, useEffect, useRef, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowRight, ArrowUp, Building2, Check, ChevronDown, FilePenLine, FileSearch, MessagesSquare, Moon, Scale, Sun,
} from "lucide-react";
import dynamic from "next/dynamic";
import styles from "./DraftShowcase.module.css";
import { FeatureMotion, InkLines, MockChat, MockDraft, MockReview, MockSituation, replayFeature, useFeaturePlayback } from "./FeatureMotion";
import { AuthButton } from "@/components/auth/AuthButton";
import { useAuth } from "@/hooks/useAuth";
import { useThemeMode } from "@/hooks/useThemeMode";
import { OFFICE_3D } from "@/lib/flags";
import { LottiePlayer } from "@/components/motion/LottiePlayer";
import { MascotHello } from "@/components/motion/MascotHello";
import { TypeText, typeDuration, type TypePart } from "@/components/motion/TypeText";

const DraftShowcase = dynamic(() => import("./DraftShowcase"));

const EXAMPLES = [
  "Công ty nợ lương 2 tháng thì tôi làm gì?",
  "Chủ nhà đòi tăng giá giữa hợp đồng có được không?",
  "Thủ tục ly hôn đơn phương gồm những bước nào?",
];

const MUTED = { color: "var(--text-muted)" };
const HERO_TITLE: TypePart[] = [
  { text: "Hỏi luật bằng", style: MUTED, br: true },
  { text: "lời của chính bạn,", br: true },
  { text: "nhận câu trả lời có căn cứ", style: MUTED },
];
const HERO_TYPE_DELAY = 200;
/** Các phần dưới tiêu đề hiện ra khi tiêu đề gõ xong. */
const HERO_AFTER = typeDuration(HERO_TITLE, 26, HERO_TYPE_DELAY);
const HELLO_DELAY = HERO_AFTER + 300;

/** Thêm class `is-visible` khi phần tử lọt vào màn hình (một lần). */
function useReveal<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (typeof IntersectionObserver === "undefined") { el.classList.add("is-visible"); return; }
    const io = new IntersectionObserver((entries) => {
      for (const e of entries) {
        if (e.isIntersecting) { e.target.classList.add("is-visible"); io.unobserve(e.target); }
      }
    }, { rootMargin: "0px 0px -10% 0px", threshold: 0.12 });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return ref;
}

function Reveal({ children, className = "", delay = 0, as: Tag = "div" }: {
  children: React.ReactNode; className?: string; delay?: number; as?: "div" | "li";
}) {
  const ref = useReveal<HTMLElement>();
  const props = { className: `reveal ${className}`, style: { transitionDelay: `${delay}ms` } };
  if (Tag === "li") return <li ref={ref as React.RefObject<HTMLLIElement>} {...props}>{children}</li>;
  return <div ref={ref as React.RefObject<HTMLDivElement>} {...props}>{children}</div>;
}

function Logo() {
  return (
    <span className="flex items-center gap-2.5">
      <Image src="/mascot-mark.svg" alt="" width={34} height={34} unoptimized className="shrink-0" />
      <span className="hidden min-[360px]:inline text-[15px] font-semibold tracking-tight" style={{ color: "var(--text-primary)" }}>VNLaw</span>
    </span>
  );
}

function PillLink({ href, children, dark = true }: { href: string; children: React.ReactNode; dark?: boolean }) {
  return (
    <Link href={href}
      className="hidden min-[480px]:inline-flex h-10 items-center gap-1.5 rounded-full px-4 text-sm font-medium transition-[background,transform] duration-200 hover:-translate-y-px"
      style={dark
        ? { background: "var(--accent)", color: "var(--text-on-accent)" }
        : { background: "var(--bg-surface)", color: "var(--text-primary)", border: "1px solid var(--border-strong)" }}>
      {children}
    </Link>
  );
}

export function Landing() {
  const { grid, active, reduced, optIn, toggleMotion } = useFeaturePlayback();
  const [demo, setDemo] = useState(false);
  const router = useRouter();
  const { user, loading } = useAuth();
  const [dark, toggleDark] = useThemeMode();
  const [q, setQ] = useState("");
  const [example, setExample] = useState(0);

  useEffect(() => {
    if (!loading && user) router.replace("/chat");
  }, [loading, user, router]);

  // Gợi ý trong ô hỏi đổi dần (dừng khi người dùng đã gõ)
  useEffect(() => {
    if (q) return;
    const t = setInterval(() => setExample((i) => (i + 1) % EXAMPLES.length), 3200);
    return () => clearInterval(t);
  }, [q]);

  function onAsk(e: FormEvent) {
    e.preventDefault();
    const text = q.trim();
    router.push(text ? `/chat?q=${encodeURIComponent(text)}` : "/chat");
  }

  return (
    <div className="min-h-screen" style={{ background: "var(--bg-base)", color: "var(--text-primary)" }}>
      {/* ── Thanh điều hướng ── */}
      <header className="sticky top-0 z-40 backdrop-blur-md" style={{ background: "color-mix(in srgb, var(--bg-base) 82%, transparent)", borderBottom: "1px solid var(--border)" }}>
        <nav className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-2 px-4 sm:gap-4 md:px-6" aria-label="Điều hướng chính">
          <Link href="/" aria-label="VNLaw — trang chủ"><Logo /></Link>
          <div className="hidden items-center gap-1 lg:flex">
            {[["#tinh-nang", "Tính năng"], ["#cach-hoat-dong", "Cách hoạt động"], ["#hoi-dap", "Hỏi đáp"]].map(([h, t]) => (
              <a key={h} href={h} className="rounded-full px-3 py-1.5 text-sm transition-colors hover:bg-[var(--bg-hover)]"
                style={{ color: "var(--text-secondary)" }}>{t}</a>
            ))}
          </div>
          <div className="flex items-center gap-1.5 whitespace-nowrap sm:gap-2">
            <button type="button" onClick={toggleDark}
              className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md transition-colors hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
              style={{ color: "var(--text-secondary)" }}
              title={dark ? "Chuyển sang nền sáng" : "Chuyển sang nền tối"} aria-label={dark ? "Chuyển sang nền sáng" : "Chuyển sang nền tối"}>
              {dark ? <Sun size={17} aria-hidden /> : <Moon size={17} aria-hidden />}
            </button>
            <AuthButton />
            <PillLink href="/chat">Bắt đầu hỏi <ArrowRight size={15} aria-hidden className="hidden sm:block" /></PillLink>
          </div>
        </nav>
      </header>

      <main>
        {/* ── Hero ── */}
        <section className="relative overflow-hidden">
          <div className={styles.glow} aria-hidden />
          <InkLines />
          <div className="dot-grid pointer-events-none absolute inset-0 opacity-60"
            style={{ maskImage: "radial-gradient(ellipse at 50% 35%, black 20%, transparent 70%)", WebkitMaskImage: "radial-gradient(ellipse at 50% 35%, black 20%, transparent 70%)" }}
            aria-hidden />
          <div className="relative mx-auto max-w-4xl px-4 pb-20 pt-8 text-center md:pb-28 md:pt-8">
            {/* Trang luật → dòng căn cứ được tô → dấu đỏ son (Lottie, dựng bằng LottieFiles Creator) */}
            <LottiePlayer src="/lottie/hero-seal.json" width={176} height={132} delay={250} className="mx-auto -mb-1" />
            <p className="anim-fade-up mx-auto inline-flex items-center gap-2 rounded-full px-3 py-1 text-[13px]"
              style={{ background: "var(--bg-surface)", border: "1px solid var(--border)", color: "var(--text-secondary)" }}>
              <Scale size={14} aria-hidden /> Trợ lý pháp luật Việt Nam · có dẫn căn cứ
            </p>
            <h1 className="font-display mt-6 text-[42px] leading-[1.04] md:text-[76px]">
              <TypeText parts={HERO_TITLE} delay={HERO_TYPE_DELAY} onceKey="landing-hero" />
            </h1>
            <p className="anim-fade-up mx-auto mt-6 max-w-xl text-[16px] leading-relaxed md:text-[17px]"
              style={{ color: "var(--text-secondary)", animationDelay: `${HERO_AFTER}ms` }}>
              Mỗi câu trả lời dẫn tới điều luật cụ thể trong Bộ pháp điển để bạn tự đọc nguyên văn và kiểm tra lại.
              Bạn cũng có thể phân tích tình huống, rà soát hợp đồng và soạn văn bản trong chat.
            </p>

            <form onSubmit={onAsk} className="anim-fade-up relative mx-auto mt-[72px] max-w-xl" style={{ animationDelay: `${HERO_AFTER + 120}ms` }}>
              {/* Linh vật đứng trên mép phải ô hỏi như ở khung chat; chờ ô hỏi hiện ra rồi mới nhô lên chào */}
              <div className="absolute bottom-full right-3 sm:hidden"><MascotHello height={64} delay={HELLO_DELAY} /></div>
              <div className="absolute bottom-full right-4 hidden sm:block"><MascotHello height={88} delay={HELLO_DELAY} /></div>
              <ViewTransition name="ask-box" share="morph" default="none">
                <div className="flex items-center gap-2 rounded-[22px] p-2 pl-4 transition-shadow focus-within:shadow-[var(--focus-ring)]"
                  style={{ background: "var(--bg-input)", border: "1px solid var(--border-strong)", boxShadow: "var(--shadow-input)" }}>
                  <label htmlFor="hero-ask" className="sr-only">Câu hỏi pháp luật của bạn</label>
                  <input id="hero-ask" value={q} onChange={(e) => setQ(e.target.value)} maxLength={2000}
                    placeholder={EXAMPLES[example]}
                    className="min-w-0 flex-1 bg-transparent py-2 text-[15px] outline-none placeholder:text-[var(--text-muted)]"
                    style={{ color: "var(--text-primary)", boxShadow: "none" }} />
                  <button type="submit"
                    className="inline-flex h-10 shrink-0 items-center gap-1.5 rounded-full px-3 text-sm sm:pl-4 font-medium transition-colors hover:bg-[var(--accent-hover)]"
                    style={{ background: "var(--accent)", color: "var(--text-on-accent)" }}>
                    <span className="hidden sm:inline">Hỏi ngay</span><span className="sr-only sm:hidden">Hỏi</span>
                    <ArrowUp size={16} strokeWidth={2.25} aria-hidden />
                  </button>
                </div>
              </ViewTransition>
              <p className="mt-3 flex items-center justify-center gap-1.5 text-[13px]" style={{ color: "var(--text-muted)" }}>
                <Check size={14} aria-hidden /> Thông tin tham khảo, không thay thế tư vấn của luật sư
              </p>
            </form>
          </div>
        </section>

        {/* ── Tính năng ── */}
        <section id="tinh-nang" className="scroll-mt-20 py-16 md:py-24" style={{ background: "var(--bg-sidebar)" }}>
          <div className="mx-auto max-w-6xl px-4 md:px-6">
            <Reveal className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="font-display text-[32px] leading-tight md:text-[44px]">
                <TypeText parts={[{ text: "Bốn tính năng,", style: MUTED }, { text: " một trợ lý" }]} delay={250} onceKey="landing-features" />
              </h2>
              {reduced && (
                <button type="button" onClick={toggleMotion}
                  className="rounded-full border border-[var(--border-strong)] bg-[var(--bg-surface)] px-4 py-2 text-sm hover:bg-[var(--bg-hover)]">
                  {optIn ? "Tắt hiệu ứng minh họa" : "Bật hiệu ứng minh họa"}
                </button>
              )}
            </Reveal>
            <ul ref={grid} data-motion={optIn ? "on" : undefined} className={`mt-10 grid gap-4 ${styles.features}`}>
              {[
                { icon: MessagesSquare, title: "Hỏi đáp pháp luật", body: "Đặt câu hỏi như nói chuyện. Bấm vào căn cứ để mở nguyên văn điều luật ngay bên cạnh câu trả lời.", mock: <MockChat />, href: "/chat" },
                { icon: Scale, title: "Phân tích tình huống", body: "Kể lại sự việc: ai, đã làm gì, hậu quả ra sao. Nhận phân tích quyền, nghĩa vụ và hướng xử lý.", mock: <MockSituation />, href: "/chat" },
                { icon: FileSearch, title: "Rà soát hợp đồng", body: "Tải PDF, Word hoặc dán nội dung. Nhận tóm tắt và các điều khoản cần lưu ý, kèm căn cứ.", mock: <MockReview />, href: "/review" },
                { icon: FilePenLine, title: "Soạn thảo văn bản", body: "Nói điều bạn cần, điền thông tin ngay trong câu trả lời rồi tạo văn bản theo mẫu. Bạn có thể rà soát ngay bản vừa tạo.", mock: <MockDraft />, href: null },
              ].map((f, i) => (
                <Reveal as="li" key={f.title} delay={i * 90}>
                  <div id={f.href ? undefined : "soan-thao"} className={styles.feature}
                    onPointerEnter={e => {
                      if (e.pointerType === "mouse") replayFeature(e.currentTarget);
                    }}
                    onFocus={e => {
                      if (e.target.matches(":focus-visible")) replayFeature(e.currentTarget);
                    }}
                    onPointerMove={e => {
                      if (e.pointerType !== "mouse") return;
                      const el = e.currentTarget;
                      const rect = el.getBoundingClientRect();
                      el.style.setProperty("--x", String((e.clientX - rect.left) / rect.width - .5));
                      el.style.setProperty("--y", String((e.clientY - rect.top) / rect.height - .5));
                    }}
                    onPointerLeave={e => {
                      e.currentTarget.style.removeProperty("--x");
                      e.currentTarget.style.removeProperty("--y");
                    }}>
                    <FeatureMotion playing={active === null || active === i}>{f.mock}</FeatureMotion>
                    <div className="flex flex-1 flex-col px-5 pb-5 pt-3">
                      <span className="flex items-center gap-2 text-[16px] font-semibold">
                        <f.icon size={18} aria-hidden /> {f.title}
                      </span>
                      <p className="mt-2 flex-1 text-[14.5px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>{f.body}</p>
                      {f.href ? (
                        <Link href={f.href} className={styles.try} aria-label={`Thử ngay · ${f.title}`}>Thử ngay <ArrowRight size={15} aria-hidden /></Link>
                      ) : (
                        <button type="button" className={styles.try} aria-haspopup="dialog" aria-label="Thử ngay · Soạn thảo văn bản" onClick={() => setDemo(true)}>Thử ngay <ArrowRight size={15} aria-hidden /></button>
                      )}
                    </div>
                  </div>
                </Reveal>
              ))}
            </ul>
            {demo && <DraftShowcase onClose={() => setDemo(false)} />}
            {OFFICE_3D && (
              <Reveal delay={120}>
                <Link href="/office?live=1"
                  className="mt-4 flex items-center justify-between gap-4 rounded-[20px] px-5 py-4 transition-colors hover:bg-[var(--bg-hover)]"
                  style={{ border: "1px dashed var(--border-strong)" }}>
                  <span className="flex items-center gap-3 text-[14.5px]">
                    <Building2 size={18} aria-hidden />
                    <span><b className="font-semibold">Văn phòng luật 3D</b>
                      <span style={{ color: "var(--text-secondary)" }}> — xem các trợ lý làm việc với câu hỏi của bạn.</span></span>
                  </span>
                  <ArrowRight size={16} aria-hidden />
                </Link>
              </Reveal>
            )}
          </div>
        </section>

        {/* ── Cách hoạt động ── */}
        <section id="cach-hoat-dong" className="scroll-mt-20 py-16 md:py-24">
          <div className="mx-auto grid max-w-6xl grid-cols-1 gap-10 px-4 md:grid-cols-[1fr_1.3fr] md:px-6">
            <Reveal>
              <h2 className="font-display text-[32px] leading-tight md:text-[44px]">
                <TypeText parts={[{ text: "Từ câu hỏi " }, { text: "đến điều luật,", style: MUTED }, { text: " trong vài giây" }]} delay={250} onceKey="landing-how" />
              </h2>
              <p className="mt-4 max-w-md text-[15px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                Hệ thống tìm điều luật liên quan trước, rồi mới viết câu trả lời dựa trên những gì tìm được.
                Nguồn web, nếu có dùng, được ghi rõ là nguồn web.
              </p>
              {/* Câu hỏi → trang luật, dòng căn cứ được tô → câu trả lời kèm chip căn cứ */}
              <LottiePlayer src="/lottie/how-flow.json" width={320} height={200} delay={200} className="mt-8 max-w-full" />
            </Reveal>
            <ol className="space-y-3">
              {[
                ["Bạn hỏi", "Bằng lời thường, gõ hoặc nói. Không cần biết thuật ngữ."],
                ["Tra cứu căn cứ", "Tìm trong Bộ pháp điển và văn bản pháp luật đã nạp; câu hỏi cần thông tin mới thì tra thêm web."],
                ["Trả lời có dẫn nguồn", "Mỗi ý chính gắn với điều luật. Bấm vào để đọc nguyên văn và tự kiểm tra."],
              ].map(([t, d], i) => (
                <Reveal as="li" key={t} delay={i * 90}>
                  <div className="flex gap-4 rounded-[18px] p-5" style={{ background: "var(--bg-surface)", border: "1px solid var(--border)" }}>
                    <span className="font-display flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-[17px]"
                      style={{ background: "var(--bg-hover)" }}>{i + 1}</span>
                    <div>
                      <p className="text-[15.5px] font-semibold">{t}</p>
                      <p className="mt-1 text-[14.5px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>{d}</p>
                    </div>
                  </div>
                </Reveal>
              ))}
            </ol>
          </div>
        </section>

        {/* ── Hỏi đáp ── */}
        <section id="hoi-dap" className="scroll-mt-20 py-16 md:py-24" style={{ background: "var(--bg-sidebar)" }}>
          <div className="mx-auto max-w-3xl px-4 md:px-6">
            <Reveal>
              <h2 className="font-display text-center text-[32px] leading-tight md:text-[44px]"><TypeText parts="Câu hỏi thường gặp" delay={250} onceKey="landing-faq" /></h2>
            </Reveal>
            <div className="mt-10 space-y-2">
              {[
                ["Câu trả lời lấy từ đâu?", "Từ Bộ pháp điển và các văn bản quy phạm pháp luật đã nạp vào hệ thống. Với câu hỏi cần thông tin mới, hệ thống tra thêm web và ghi rõ đó là nguồn web, để bạn biết nguồn nào chính thức."],
                ["Có thay thế được luật sư không?", "Không. Câu trả lời giúp bạn hiểu quy định và chuẩn bị câu hỏi, nhưng chỉ để tham khảo. Việc quan trọng hoặc đang tranh chấp, hãy hỏi luật sư hay cơ quan có thẩm quyền."],
                ["Tôi có cần đăng nhập không?", "Có. Đăng nhập bằng Google hoặc email để hỏi; các đoạn chat được lưu theo tài khoản của bạn."],
                ["Rà soát hợp đồng làm những gì?", "Bạn tải hợp đồng (PDF, Word) hoặc dán nội dung. Hệ thống tóm tắt, chỉ ra điều khoản cần lưu ý kèm căn cứ, và bạn hỏi tiếp về chính hợp đồng đó."],
              ].map(([qq, a], i) => (
                <Reveal key={qq} delay={i * 60}>
                  <details className="faq group rounded-[16px] px-5" style={{ background: "var(--bg-surface)", border: "1px solid var(--border)" }}>
                    <summary className="flex cursor-pointer list-none items-center justify-between gap-4 py-4 text-[15.5px] font-medium">
                      {qq}
                      <ChevronDown size={18} aria-hidden className="shrink-0 transition-transform duration-300 group-open:rotate-180"
                        style={{ color: "var(--text-muted)" }} />
                    </summary>
                    <p className="faq-body pb-5 text-[14.5px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>{a}</p>
                  </details>
                </Reveal>
              ))}
            </div>
          </div>
        </section>

        {/* ── Kêu gọi cuối ── */}
        <section className="px-4 py-16 md:py-24">
          <Reveal className="mx-auto max-w-5xl">
            <div className="relative overflow-hidden rounded-[28px] px-6 py-14 text-center md:py-20"
              style={{ background: "#1A1916", color: "#F3F1EC" }}>
              <div className="dot-grid pointer-events-none absolute inset-0 opacity-[0.12]" aria-hidden />
              <LottiePlayer src="/lottie/cta-bubble.json" loop width={72} height={50} className="relative mx-auto" />
              <h2 className="font-display relative mt-4 text-[32px] leading-tight md:text-[48px]"><TypeText parts="Bắt đầu với câu hỏi đầu tiên" delay={250} onceKey="landing-cta" /></h2>
              <p className="relative mx-auto mt-3 max-w-md text-[15px] leading-relaxed" style={{ color: "rgba(243,241,236,0.7)" }}>
                Kể vấn đề của bạn bằng lời thường. Căn cứ pháp lý luôn đi kèm câu trả lời.
              </p>
              <Link href="/chat"
                className="relative mt-8 inline-flex h-11 items-center gap-1.5 rounded-full px-5 text-sm font-medium transition-transform duration-200 hover:-translate-y-px"
                style={{ background: "#F3F1EC", color: "#1A1916" }}>
                Mở khung chat <ArrowRight size={15} aria-hidden />
              </Link>
            </div>
          </Reveal>
        </section>
      </main>

      <footer style={{ borderTop: "1px solid var(--border)" }}>
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-8 text-[13px] lg:flex-row lg:items-center lg:justify-between md:px-6"
          style={{ color: "var(--text-muted)" }}>
          <Logo />
          <p>Thông tin chỉ để tham khảo, không thay thế tư vấn của luật sư.</p>
          <div className="flex flex-wrap gap-4 lg:shrink-0">
            <Link href="/chat" className="hover:underline">Hỏi đáp</Link>
            <Link href="/chat" className="hover:underline">Phân tích tình huống</Link>
            <button type="button" className="hover:underline" onClick={() => setDemo(true)}>Soạn thảo</button>
            <Link href="/review" className="hover:underline">Rà soát hợp đồng</Link>
            {OFFICE_3D && <Link href="/office?live=1" className="hover:underline">Văn phòng 3D</Link>}
          </div>
        </div>
      </footer>
    </div>
  );
}
