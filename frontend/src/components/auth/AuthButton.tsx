"use client";

import { useCallback, useState } from "react";
import { LogIn, LogOut, User as UserIcon } from "lucide-react";
import { AuthModal } from "@/components/auth/AuthModal";
import { useAuth } from "@/hooks/useAuth";

export function AuthButton() {
  const { user, loading, configured, signOut } = useAuth();
  const [open, setOpen] = useState(false);
  const dong = useCallback(() => setOpen(false), []);

  if (loading) {
    return (
      <span className="inline-flex h-9 w-24 animate-pulse rounded-md bg-[var(--bg-hover)]" aria-label="Đang tải trạng thái đăng nhập" />
    );
  }

  if (!configured) {
    return (
      <span
        title="Firebase chưa cấu hình — xem frontend/src/lib/firebase.ts"
        className="inline-flex h-9 items-center rounded-md px-2.5 text-xs text-[var(--danger-text)]"
      >
        Chưa bật đăng nhập
      </span>
    );
  }

  if (user) {
    const name = user.displayName || user.email || "User";
    return (
      <div className="flex items-center gap-2">
        <span
          className="hidden h-9 items-center gap-1.5 px-1 text-sm text-[var(--text-secondary)] md:inline-flex"
          title={user.email ?? ""}
        >
          <UserIcon size={15} aria-hidden /> {name.length > 18 ? name.slice(0, 18) + "…" : name}
        </span>
        <button
          onClick={() => signOut()}
          className="inline-flex h-9 items-center gap-1.5 rounded-md px-2.5 text-sm text-[var(--text-secondary)] transition-colors hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
          title="Đăng xuất"
          aria-label="Đăng xuất"
        >
          <LogOut size={16} aria-hidden />
        </button>
      </div>
    );
  }

  return (
    <>
      <button
        onClick={(e) => { e.currentTarget.focus(); setOpen(true); }}   // Safari không đưa tiêu điểm vào nút vừa bấm
        aria-label="Đăng nhập"
        className="inline-flex h-9 items-center gap-1.5 rounded-md border border-[var(--border-strong)] px-2.5 sm:px-3 text-sm font-medium text-[var(--text-primary)] transition-colors hover:bg-[var(--bg-hover)]"
      >
        <LogIn size={16} aria-hidden /><span className="hidden sm:inline">Đăng nhập</span>
      </button>
      {open && <AuthModal onClose={dong} />}
    </>
  );
}
