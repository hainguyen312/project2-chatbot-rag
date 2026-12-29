"use client";

import { useEffect, useId, useRef, useState } from "react";
import type { User } from "firebase/auth";
import { Brain, Building2, ChevronsUpDown, LogOut } from "lucide-react";
import { MemoryModal } from "./MemoryPanel";

const row = "flex min-h-12 md:min-h-11 w-full items-center gap-3 rounded-lg px-3 text-sm transition-colors";

export function SidebarAccount({ user, compact, office, logout }: {
  user: User;
  compact: boolean;
  /** Địa chỉ Văn phòng 3D; không có (tắt cờ) thì không hiện dòng này. */
  office?: string;
  logout: () => void;
}) {
  const [expanded, setExpanded] = useState(false);
  const [memory, setMemory] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const id = useId();
  const [failed, setFailed] = useState<string>();
  const google = user.providerData?.find((p) => p.providerId === "google.com");
  const name = user.displayName?.trim() || google?.displayName?.trim() || user.email || "Tài khoản";
  const photo = google?.photoURL || user.photoURL;
  const initial = Array.from(name.split(/\s+/).at(-1) || name)[0].toLocaleUpperCase("vi");

  useEffect(() => {
    if (!expanded) return;
    const outside = (event: Event) => {
      if (!root.current?.contains(event.target as Node)) setExpanded(false);
    };
    document.addEventListener("pointerdown", outside);
    document.addEventListener("focusin", outside);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("focusin", outside);
    };
  }, [expanded]);

  function close() {
    setExpanded(false);
    trigger.current?.focus();
  }

  return (
    <div ref={root}
      className="mt-auto w-full shrink-0 border-t border-[var(--border)] p-2 pb-[max(.5rem,env(safe-area-inset-bottom))]"
      onKeyDown={(e) => {
        if (expanded && e.key === "Escape") {
          e.stopPropagation();
          close();
        }
      }}>
      <button ref={trigger} type="button" onClick={() => setExpanded(!expanded)}
        aria-label={`Tài khoản của ${name}`} aria-expanded={expanded} aria-controls={expanded ? id : undefined}
        title={name}
        className={`flex w-full items-center rounded-xl transition-colors hover:bg-[var(--bg-hover)] aria-expanded:bg-[var(--bg-hover)] ${compact ? "h-11 justify-center" : "gap-2.5 p-2 text-left"}`}>
        <span className="grid size-9 shrink-0 place-items-center overflow-hidden rounded-full bg-[var(--accent-light)] text-sm font-semibold text-[var(--accent-text)]" aria-hidden>
          {photo?.startsWith("https://") && failed !== photo ? (
            // Firebase supplies a per-user image URL, fetched directly without a referrer.
            // eslint-disable-next-line @next/next/no-img-element
            <img src={photo} alt="" width={36} height={36} referrerPolicy="no-referrer"
              className="size-full object-cover" onError={() => setFailed(photo)} />
          ) : initial}
        </span>
        {!compact && (
          <>
            <span className="min-w-0 flex-1 truncate text-sm font-medium text-[var(--text-primary)]">{name}</span>
            <ChevronsUpDown size={16} className="shrink-0 text-[var(--text-secondary)]" aria-hidden />
          </>
        )}
      </button>
      {expanded && (
        <div id={id} role="group" aria-label="Tùy chọn tài khoản"
          className="fixed left-2 z-[80] max-h-[60dvh] w-[min(284px,calc(85vw-16px))] md:w-64 overflow-auto rounded-2xl border border-[var(--border)] bg-[var(--bg-surface)] p-1.5 text-[var(--text-primary)]"
          style={{ bottom: "calc(4rem + max(.5rem, env(safe-area-inset-bottom)))", boxShadow: "var(--shadow-pop)" }}>
          <button type="button" aria-haspopup="dialog" className={`${row} hover:bg-[var(--bg-hover)]`}
            onClick={() => { close(); setMemory(true); }}>
            <Brain size={17} aria-hidden /> Bộ nhớ của tôi
          </button>
          {office && (
            <a href={office} className={`${row} hover:bg-[var(--bg-hover)]`} onClick={close}>
              <Building2 size={17} aria-hidden /> Văn phòng 3D
            </a>
          )}
          <div className="mx-2 my-1 border-t border-[var(--border)]" />
          <button type="button" className={`${row} text-[var(--danger-text)] hover:bg-[var(--danger-bg)]`}
            onClick={() => { close(); logout(); }}>
            <LogOut size={17} aria-hidden /> Đăng xuất
          </button>
        </div>
      )}
      {memory && <MemoryModal userId={user.uid} onClose={() => setMemory(false)} />}
    </div>
  );
}
