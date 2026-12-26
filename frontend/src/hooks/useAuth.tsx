"use client";

/**
 * Auth context cho Firebase. Cung cấp:
 * - user (Firebase User | null)
 * - loading (đang init)
 * - signInEmail / signUpEmail / signInGoogle / signOut
 * - getIdToken() → token string|null để gửi qua Authorization header
 *
 * Khi user login lần đầu, hook tự gọi backend /auth/claim_anonymous để
 * re-tag dữ liệu anonymous (demo_xxx) sang uid mới.
 */

import {
  Fragment,
  ReactNode,
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
} from "react";
import {
  GoogleAuthProvider,
  User,
  createUserWithEmailAndPassword,
  onAuthStateChanged,
  signInWithEmailAndPassword,
  signInWithPopup,
  signOut as fbSignOut,
} from "firebase/auth";
import { getFirebaseAuth, isFirebaseConfigured } from "@/lib/firebase";
import { donBanNhap } from "@/lib/draft-form";
import { baoDoiVanBan } from "@/lib/draft-doc";
import { quenTinhTrang } from "@/lib/draft-luu";
import { conChuaTai } from "@/lib/chua-tai";
import { chuPhien, datChuPhien } from "@/lib/chu-phien";
import { chatActions } from "@/store/chat-store";

type AuthCtx = {
  user: User | null;
  loading: boolean;
  configured: boolean;
  signInEmail: (email: string, password: string) => Promise<void>;
  signUpEmail: (email: string, password: string) => Promise<void>;
  signInGoogle: () => Promise<void>;
  signOut: () => Promise<void>;
  getIdToken: () => Promise<string | null>;
};

const Ctx = createContext<AuthCtx | null>(null);

const ANON_KEY = "rag_user_id";
const CLAIM_FLAG = "rag_anon_claimed";

async function claimAnonymousIfNeeded(token: string) {
  if (typeof window === "undefined") return;
  try {
    if (window.localStorage.getItem(CLAIM_FLAG)) return;
    const anon = window.localStorage.getItem(ANON_KEY);
    if (!anon || !anon.startsWith("demo_")) return;
    const res = await fetch("/api/auth/claim_anonymous", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id_token: token, anonymous_id: anon }),
    });
    if (res.ok) {
      window.localStorage.setItem(CLAIM_FLAG, "1");
    }
  } catch (e) {
    console.warn("[Auth] claim_anonymous failed:", e);
  }
}

/** Đăng xuất hoặc đổi tài khoản: xoá bản nháp, văn bản, bảng nhãn và danh sách chat của người trước khỏi bộ nhớ trình duyệt. */
export function donKhiDoiNguoi(uid: string | null) {
  datChuPhien(uid);
  donBanNhap(uid);
  baoDoiVanBan();
  quenTinhTrang(uid);
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const configured = isFirebaseConfigured();
  // Chưa cấu hình Firebase → không có gì để chờ (giá trị dựng sẵn lúc build, server = client).
  const [loading, setLoading] = useState(configured);
  /** Tăng khi một người rời đi: cả trang dựng lại từ đầu, nên thứ đang nằm trong bộ nhớ trang (ô đang gõ, thẻ, bảng nhãn, văn bản đang xem) mất theo. */
  const [phien, setPhien] = useState(0);
  const truoc = useRef<string | null>(null);

  useEffect(() => {
    if (!configured) return;
    const auth = getFirebaseAuth();
    const unsub = onAuthStateChanged(auth, async (u) => {
      const moi = u?.uid ?? null;
      donKhiDoiNguoi(moi);
      if (truoc.current && truoc.current !== moi) { void chatActions.setUserId(null); setPhien((n) => n + 1); }
      truoc.current = moi;
      setUser(u);
      setLoading(false);
      if (u) {
        try {
          const token = await u.getIdToken();
          await claimAnonymousIfNeeded(token);
        } catch (e) {
          console.warn("[Auth] getIdToken error:", e);
        }
      }
    });
    // Bấm Quay lại sau khi đăng xuất ở trang khác: trình duyệt có thể dựng lại nguyên trang cũ từ bộ nhớ
    const veTuBoNho = (e: PageTransitionEvent) => { if (e.persisted && chuPhien() !== (truoc.current ?? "")) window.location.reload(); };
    window.addEventListener("pageshow", veTuBoNho);
    return () => { unsub(); window.removeEventListener("pageshow", veTuBoNho); };
  }, [configured]);

  // Đóng tab, tải lại hay rời trang khi còn phần chưa tải về máy, ở bất kỳ trang nào của web: trình duyệt hỏi trước
  useEffect(() => {
    if (!user) return;
    const hoi = (e: BeforeUnloadEvent) => { if (conChuaTai(user.uid)) { e.preventDefault(); e.returnValue = true; } };      // returnValue: trình duyệt cũ
    window.addEventListener("beforeunload", hoi);
    return () => window.removeEventListener("beforeunload", hoi);
  }, [user]);

  const signInEmail = useCallback(async (email: string, password: string) => {
    await signInWithEmailAndPassword(getFirebaseAuth(), email, password);
  }, []);

  const signUpEmail = useCallback(async (email: string, password: string) => {
    await createUserWithEmailAndPassword(getFirebaseAuth(), email, password);
  }, []);

  const signInGoogle = useCallback(async () => {
    await signInWithPopup(getFirebaseAuth(), new GoogleAuthProvider());
  }, []);

  const signOut = useCallback(async () => {
    await fbSignOut(getFirebaseAuth());
    donKhiDoiNguoi(null);
    try { window.localStorage.removeItem(CLAIM_FLAG); } catch { /* trình duyệt chặn lưu: không có gì để xoá */ }
  }, []);

  const getIdToken = useCallback(async () => {
    if (!user) return null;
    try {
      return await user.getIdToken();
    } catch {
      return null;
    }
  }, [user]);

  return (
    <Ctx.Provider value={{
      user, loading, configured,
      signInEmail, signUpEmail, signInGoogle, signOut, getIdToken,
    }}>
      <Fragment key={phien}>{children}</Fragment>
    </Ctx.Provider>
  );
}

export function useAuth(): AuthCtx {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAuth must be used inside <AuthProvider>");
  return v;
}
