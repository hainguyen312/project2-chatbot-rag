"use client";

import { type ReactNode, useCallback, useState } from "react";
import { LogIn, LogOut, User as UserIcon } from "lucide-react";
import { AuthModal } from "@/components/auth/AuthModal";
import { HopThoai, nguy, nut, phu } from "@/components/chat/HopThoai";
import { useAuth } from "@/hooks/useAuth";
import { conChuaTai } from "@/lib/chua-tai";
import { CHI_GHI } from "@/lib/drafting";

export function AuthButton({ profile }: { profile?: (logout: () => void) => ReactNode }) {
  const { user, loading, configured, signOut } = useAuth();
  const [open, setOpen] = useState(false);
  /** Đăng xuất là xoá phần soạn văn bản trên trình duyệt: còn gì chưa tải về thì hỏi trước. */
  const [hoiThoat, setHoiThoat] = useState(false);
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
    const logout = () => { if (conChuaTai(user.uid)) setHoiThoat(true); else void signOut(); };
    return (
      <>
        {profile ? profile(logout) : (
          <div className="flex items-center gap-2">
            <span
              className="hidden h-9 items-center gap-1.5 px-1 text-sm text-[var(--text-secondary)] md:inline-flex"
              title={user.email ?? ""}
            >
              <UserIcon size={15} aria-hidden /> {name.length > 18 ? name.slice(0, 18) + "…" : name}
            </span>
            <button
              onClick={logout}
              className="inline-flex size-10 shrink-0 items-center justify-center rounded-lg text-sm text-[var(--text-secondary)] transition-colors hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
              title="Đăng xuất"
              aria-label="Đăng xuất"
            >
              <LogOut size={16} aria-hidden />
            </button>
          </div>
        )}
        {hoiThoat && (
          <HopThoai ten="Văn bản chưa tải về máy" onDong={() => setHoiThoat(false)} cacNut={(
            <>
              <button type="button" className={nut} style={phu} onClick={() => setHoiThoat(false)}>Ở lại</button>
              <button type="button" className={nut} style={nguy} onClick={() => { setHoiThoat(false); void signOut(); }}>Vẫn đăng xuất</button>
            </>
          )}>
            <p>Bạn còn phần đang điền dở hoặc văn bản chưa tải về máy. {CHI_GHI} Đăng xuất là mất các phần này.</p>
          </HopThoai>
        )}
      </>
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
