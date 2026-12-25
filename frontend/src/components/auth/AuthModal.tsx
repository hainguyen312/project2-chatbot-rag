"use client";

/** Hộp đăng nhập / tạo tài khoản. Nơi mở phải đang giữ tiêu điểm: đóng hộp thì tiêu điểm về lại đúng chỗ đó.
 *  Đừng đặt trong một <form> khác: sự kiện submit của React đi xuyên portal lên form cha. */
import { FormEvent, useEffect, useId, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { X } from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import { loiDangNhap } from "@/lib/loi-dang-nhap";

const O_NHAP = "mt-1 min-h-11 w-full rounded-md border border-[var(--border-strong)] bg-[var(--bg-input)] px-3 py-2 text-base text-[var(--text-primary)] outline-none focus:border-[var(--accent)] focus:shadow-[var(--focus-ring)]";
const NHAN = "block text-sm font-medium text-[var(--text-primary)]";

export function AuthModal({ onClose, tieuDe: ten = "Đăng nhập", moTa = "Bạn cần đăng nhập để hỏi và xem lại những gì đã lưu." }: {
  onClose: () => void; /** Tiêu đề ở chế độ đăng nhập. */ tieuDe?: string; moTa?: string;
}) {
  const { signInEmail, signUpEmail, signInGoogle } = useAuth();
  const [mode, setMode] = useState<"signin" | "signup">("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const id = useId();
  const hop = useRef<HTMLDivElement>(null);
  const tieuDe = useRef<HTMLHeadingElement>(null);

  // Tiêu điểm vào tiêu đề, không vào ô email: điện thoại không bật bàn phím che mất nút Google
  useEffect(() => {
    const truoc = document.activeElement as HTMLElement | null;
    tieuDe.current?.focus({ preventScroll: true });
    return () => { if (truoc?.isConnected) truoc.focus({ preventScroll: true }); };
  }, []);

  // Nghe ở document: bấm vào nền thì tiêu điểm rơi ra body, Esc và Tab vẫn phải đúng
  useEffect(() => {
    const phim = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault(); e.stopPropagation();
        if (!busy) onClose();
        return;
      }
      if (e.key !== "Tab" || !hop.current) return;
      const xs = [...hop.current.querySelectorAll<HTMLElement>("button, input")];
      const o = document.activeElement, trong = hop.current.contains(o) && o !== tieuDe.current;
      if (e.shiftKey ? !trong || o === xs[0] : !trong || o === xs.at(-1)) {
        e.preventDefault();
        (e.shiftKey ? xs.at(-1) : xs[0])?.focus();
      }
    };
    document.addEventListener("keydown", phim, true);
    return () => document.removeEventListener("keydown", phim, true);
  }, [busy, onClose]);

  // Nút đang gửi dùng aria-disabled thay cho disabled: disabled làm nút mất tiêu điểm, người dùng bàn phím lạc chỗ khi có lỗi
  const chay = async (viec: () => Promise<void>) => {
    if (busy) return;
    setBusy(true);
    setErr(null);
    try {
      await viec();
      onClose();
    } catch (e) {
      setErr(loiDangNhap(e));
    } finally {
      setBusy(false);
    }
  };
  const submit = (e: FormEvent) => {
    e.preventDefault();
    void chay(() => (mode === "signin" ? signInEmail : signUpEmail)(email.trim(), password));
  };

  if (typeof document === "undefined") return null;
  return createPortal(
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/50 p-4">
      <div ref={hop} role="dialog" aria-modal="true" aria-labelledby={`${id}-ten`} aria-busy={busy || undefined}
        className="max-h-[calc(100dvh-2rem)] w-full max-w-sm overflow-y-auto rounded-xl border border-[var(--border)] bg-[var(--bg-surface)] p-6 shadow-2xl">
        <div className="flex items-center justify-between">
          <h2 ref={tieuDe} id={`${id}-ten`} tabIndex={-1} className="text-lg font-semibold text-[var(--accent-text)]" style={{ outline: "none", boxShadow: "none" }}>
            {mode === "signin" ? ten : "Tạo tài khoản"}
          </h2>
          <button type="button" onClick={onClose} aria-label="Đóng"
            className="-mr-3 inline-flex h-11 w-11 shrink-0 items-center justify-center rounded text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]">
            <X size={18} aria-hidden />
          </button>
        </div>
        <p className="mt-1 text-sm text-[var(--text-secondary)]">
          {moTa}
        </p>

        <button
          type="button"
          onClick={() => void chay(signInGoogle)}
          aria-disabled={busy}
          className="mt-4 flex min-h-11 w-full items-center justify-center gap-2 rounded-md border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 py-2 text-sm font-medium text-[var(--text-primary)] hover:bg-[var(--bg-hover)] aria-disabled:opacity-60"
        >
          <svg width="16" height="16" viewBox="0 0 48 48" aria-hidden>
            <path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3c-1.6 4.7-6.1 8-11.3 8a12 12 0 1 1 0-24 12 12 0 0 1 8.5 3.5l5.7-5.7A20 20 0 1 0 44 24c0-1.2-.1-2.4-.4-3.5z"/>
            <path fill="#FF3D00" d="M6.3 14.7l6.6 4.8C14.7 16 19 13 24 13c3 0 5.7 1.1 7.8 3l5.7-5.7A20 20 0 0 0 6.3 14.7z"/>
            <path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2A11.8 11.8 0 0 1 24 36c-5.2 0-9.6-3.3-11.3-8l-6.5 5A20 20 0 0 0 24 44z"/>
            <path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3a12 12 0 0 1-4.1 5.6l6.2 5.2C40.2 36.6 44 30.8 44 24c0-1.2-.1-2.4-.4-3.5z"/>
          </svg>
          Tiếp tục với Google
        </button>

        <div className="my-4 flex items-center gap-2 text-xs text-[var(--text-secondary)]">
          <span className="h-px flex-1 bg-[var(--bg-hover)]" /> hoặc <span className="h-px flex-1 bg-[var(--bg-hover)]" />
        </div>

        <form onSubmit={submit} className="space-y-3">
          <div>
            <label htmlFor={`${id}-email`} className={NHAN}>Email</label>
            <input
              id={`${id}-email`}
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className={O_NHAP}
            />
          </div>
          <div>
            <label htmlFor={`${id}-mk`} className={NHAN}>Mật khẩu (ít nhất 6 ký tự)</label>
            <input
              id={`${id}-mk`}
              type="password"
              required
              minLength={6}
              autoComplete={mode === "signin" ? "current-password" : "new-password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className={O_NHAP}
            />
          </div>
          {err && <p role="alert" className="text-sm text-[var(--danger-text)]">{err}</p>}
          <button
            type="submit"
            aria-disabled={busy}
            className="min-h-11 w-full rounded-md bg-[var(--accent)] px-3 py-2 text-sm font-medium text-[var(--text-on-accent)] hover:bg-[var(--accent-hover)] aria-disabled:opacity-60"
          >
            {busy ? "Đang xử lý…" : (mode === "signin" ? "Đăng nhập" : "Tạo tài khoản")}
          </button>
        </form>

        <p className="mt-1 text-center text-sm text-[var(--text-secondary)]">
          {mode === "signin" ? "Chưa có tài khoản? " : "Đã có tài khoản? "}
          <button
            type="button"
            onClick={() => { setMode(mode === "signin" ? "signup" : "signin"); setErr(null); }}
            className="min-h-11 rounded px-1 font-medium text-[var(--accent-text)] underline underline-offset-2"
          >
            {mode === "signin" ? "Đăng ký" : "Đăng nhập"}
          </button>
        </p>
      </div>
    </div>,
    document.body
  );
}
