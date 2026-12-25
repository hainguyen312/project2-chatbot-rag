"use client";

import { useSyncExternalStore } from "react";
import { authHeader } from "@/lib/client-auth";

export type Passage = {
  mapc: string;
  ten: string;
  tenchuong?: string;
  tendemuc?: string;
  tenchude?: string;
  noidung: string;
  score?: number;
  source?: string;
  url?: string;
  /** Văn bản gốc, vd. "(Điều 8 Luật số 52/2014/QH13, có hiệu lực …)" */
  vbqppl?: string;
  trust_level?: string;
  /** Câu ngắn về tình trạng hiệu lực khi có điều cần lưu ý, vd. "Đã hết hiệu lực từ 01/07/2021" */
  hieu_luc?: string;
};

export type MemoryUsed = {
  mem_id?: string;
  milvus_id?: number;
  fact: string;
  type: string;
  score?: number;
};

export interface Message {
  role: "user" | "assistant";
  content: string;
  passages?: Passage[];
  tts_url?: string|null;
  feedback?: "up" | "down" | null;
  /** Điểm truy hồi, không đo câu trả lời đúng hay sai: không hiện cho người dùng (lib/nguon-dan.ts). */
  confidence_score?: number | null;
  hallucination_warning?: boolean;
  cache_hit?: boolean;
  memories_used?: MemoryUsed[];
  /** Lượt có đoạn an toàn: không hiện hiệu ứng vui. Không có → lượt thường. */
  an_toan?: import("@/lib/chat-safety").AnToan;
  /** Lượt soạn thảo: tin nhắn này không gửi nguyên văn cho LLM ở lượt sau (lib/drafting.ts historyForLLM). */
  soan?: import("@/lib/drafting").DraftMark;
  /** Câu trả lời về một loại văn bản soạn được: mã loại, để hiện nút [Soạn văn bản này]. */
  soan_loai?: string;
  /** Hướng dẫn cho loại chưa có mẫu: câu đứng trên nút [Tôi có bản sẵn, rà soát giúp]. */
  moi_ra_soat?: string;
  /** Rà soát trong chat (bước 2c): tin nhắn kết quả rà soát. Không có → tin nhắn thường. */
  kind?: "review_result" | "intake" | "draft" | "draft_file" | "draft_sua";
  review?: import("@/lib/review-in-chat").ReviewSummary;
  /** Bước 4d: thẻ "Rà soát hợp đồng này?" sau khi gửi tài liệu vào ô chat (không có nội dung văn bản). */
  intake?: import("@/lib/review-intake").IntakeCard;
  /** Thẻ soạn thảo: loại và trạng thái, không có giá trị nào người dùng điền. */
  draft?: import("@/lib/drafting").DraftCard;
  /** Thẻ file của văn bản đã tạo: chỉ mã và loại, nội dung ở sessionStorage. */
  draft_file?: import("@/lib/drafting").DraftFile;
  /** Tài liệu người dùng gửi kèm (chỉ thông tin mô tả; nội dung không lưu trong chat). */
  attachment?: { type: "file" | "url" | "text"; name?: string; url?: string; size?: number; chars?: number };
}

export type Chat = {
  _id: string;
  title: string;
  /** auto = tên tạm cắt từ câu hỏi · llm = LLM đặt · user = người dùng tự đổi */
  title_source?: "auto" | "llm" | "user";
  pinned: boolean;
  messages: Message[];
  /** Bước 4c: mã các lần rà soát đã gắn (cũ → mới) */
  review_ids?: string[];
  updatedAt?: string;
  createdAt?: string;
  updated_at?: string;
  created_at?: string;
};

type ChatState = {
  chats: Chat[];
  activeId: string | null;
  loading: boolean;
  initialized: boolean;
  error: string | null;
  userId: string | null;
};

type Action =
  | { type: "SET_LOADING"; payload: boolean }
  | { type: "SET_ERROR"; payload: string | null }
  | { type: "SET_ACTIVE"; payload: string | null }
  | { type: "SET_CHATS"; payload: Chat[] }
  | { type: "UPSERT_CHAT"; payload: Chat }
  | { type: "REMOVE_CHAT"; payload: string }
  | { type: "RESET_FOR_USER"; payload: string | null };

const initialState: ChatState = {
  chats: [],
  activeId: null,
  loading: false,
  initialized: false,
  error: null,
  userId: null,
};

function getUpdatedValue(chat: Chat) {
  return chat.updated_at ?? chat.updatedAt ?? chat.created_at ?? chat.createdAt ?? "";
}

function sortChats(chats: Chat[]) {
  return [...chats].sort((a, b) => {
    if (a.pinned !== b.pinned) return a.pinned ? -1 : 1;
    return getUpdatedValue(b).localeCompare(getUpdatedValue(a));
  });
}

function reducer(state: ChatState, action: Action): ChatState {
  switch (action.type) {
    case "SET_LOADING":
      return { ...state, loading: action.payload };
    case "SET_ERROR":
      return { ...state, error: action.payload };
    case "SET_ACTIVE":
      return { ...state, activeId: action.payload };
    case "SET_CHATS": {
      const chats = sortChats(action.payload);
      const hasActive = chats.some((c) => c._id === state.activeId);
      return {
        ...state,
        chats,
        initialized: true,
        activeId: hasActive ? state.activeId : (chats[0]?._id ?? null),
      };
    }
    case "UPSERT_CHAT": {
      const exists = state.chats.some((c) => c._id === action.payload._id);
      const chats = exists
        ? state.chats.map((c) => (c._id === action.payload._id ? action.payload : c))
        : [...state.chats, action.payload];
      return {
        ...state,
        chats: sortChats(chats),
        activeId: state.activeId ?? action.payload._id,
      };
    }
    case "REMOVE_CHAT": {
      const chats = state.chats.filter((c) => c._id !== action.payload);
      return {
        ...state,
        chats,
        activeId: state.activeId === action.payload ? (chats[0]?._id ?? null) : state.activeId,
      };
    }
    case "RESET_FOR_USER": {
      return {
        ...initialState,
        userId: action.payload,
      };
    }
    default:
      return state;
  }
}

let state = initialState;
const listeners = new Set<() => void>();

function emit() {
  listeners.forEach((listener) => listener());
}

function dispatch(action: Action) {
  state = reducer(state, action);
  emit();
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function getState() {
  return state;
}

async function requestJson<T>(input: RequestInfo | URL, init?: RequestInit): Promise<T> {
  const merged: RequestInit = {
    ...init,
    headers: { ...(await authHeader()), ...(init?.headers ?? {}) },
  };
  const res = await fetch(input, merged);
  const data = (await res.json().catch(() => ({}))) as T & { error?: string; detail?: string };
  if (!res.ok) {
    throw new Error(data.detail || data.error || `Request failed with status ${res.status}`);
  }
  return data;
}

/** Người dùng lúc gọi còn đúng khi máy chủ trả lời. Đổi tài khoản giữa chừng thì bỏ kết quả, không đưa đoạn chat của người trước vào danh sách của người sau. */
const conNguoi = (uid: string | null) => getState().userId === uid;

const DEFAULT_TITLE_PREFIX = "Cuộc trò chuyện";

/**
 * Tên TẠM khi gửi câu hỏi đầu tiên (40 ký tự đầu của câu hỏi), để danh sách có tên ngay.
 * Trả null nếu đoạn chat đã có tên thật (không ghi đè).
 */
export function provisionalTitle(messages: Message[], chat: Pick<Chat, "title" | "title_source">) {
  if (chat.title_source && chat.title_source !== "auto") return null;
  if (!chat.title.startsWith(DEFAULT_TITLE_PREFIX)) return null;
  const firstUser = messages.find((m) => m.role === "user")?.content?.trim();
  if (!firstUser) return null;
  return {
    title: firstUser.length > 40 ? `${firstUser.slice(0, 40)}…` : firstUser,
    title_source: "auto" as const,
  };
}

export const chatActions = {
  setActiveChat(id: string | null) {
    dispatch({ type: "SET_ACTIVE", payload: id });
  },

  setError(message: string | null) {
    dispatch({ type: "SET_ERROR", payload: message });
  },

  async setUserId(userId: string | null) {
    const current = getState();
    if (current.userId === userId) return;
    dispatch({ type: "RESET_FOR_USER", payload: userId });
    if (userId) await chatActions.ensureChatsLoaded(true);
  },

  async ensureChatsLoaded(force = false) {
    const current = getState();
    if (!current.userId) return;
    if (current.initialized && !force) return;
    dispatch({ type: "SET_LOADING", payload: true });
    dispatch({ type: "SET_ERROR", payload: null });
    try {
      const data = await requestJson<{ chats: Chat[] }>("/api/chats");
      if (!conNguoi(current.userId)) return;
      dispatch({ type: "SET_CHATS", payload: data.chats ?? [] });
    } catch (error) {
      if (conNguoi(current.userId)) dispatch({ type: "SET_ERROR", payload: String(error) });
    } finally {
      if (conNguoi(current.userId)) dispatch({ type: "SET_LOADING", payload: false });
    }
  },

  /** Bản mới nhất trong store: hàm async đọc lại sau khi patch (state của lần render đã gọi hàm có thể đã cũ). */
  getChat(id: string): Chat | null {
    return getState().chats.find((c) => c._id === id) ?? null;
  },
  getActiveChat(): Chat | null {
    const s = getState();
    return s.chats.find((c) => c._id === s.activeId) ?? null;
  },

  async createChat() {
    dispatch({ type: "SET_ERROR", payload: null });
    const { userId } = getState();
    const data = await requestJson<{ chat: Chat }>("/api/chats", { method: "POST" });
    if (!conNguoi(userId)) return data.chat;
    dispatch({ type: "UPSERT_CHAT", payload: data.chat });
    dispatch({ type: "SET_ACTIVE", payload: data.chat._id });
    return data.chat;
  },

  async patchChat(id: string, patch: Partial<Chat>) {
    dispatch({ type: "SET_ERROR", payload: null });
    const { userId } = getState();
    const data = await requestJson<{ chat: Chat }>(`/api/chats/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(patch),
    });
    if (!conNguoi(userId)) return data.chat;
    dispatch({ type: "UPSERT_CHAT", payload: data.chat });
    return data.chat;
  },

  /**
   * Sau câu trả lời ĐẦU TIÊN: nhờ LLM đặt tên ngắn nêu đúng vấn đề pháp lý.
   * Chỉ thay tên tạm (title_source = "auto"); không bao giờ ghi đè tên người dùng tự đặt.
   * Lỗi mạng / LLM → giữ tên tạm, không báo lỗi lên giao diện.
   */
  async nameChatWithLLM(id: string, question: string, answer: string) {
    const chat = getState().chats.find((c) => c._id === id);
    if (!chat || chat.title_source !== "auto") return;
    try {
      const res = await fetch("/api/chats/title", {
        method: "POST",
        headers: { "Content-Type": "application/json", ...(await authHeader()) },
        body: JSON.stringify({ question, answer }),
      });
      const data = (await res.json().catch(() => ({}))) as { title?: string };
      const title = data.title?.trim();
      // người dùng có thể đã đổi tên trong lúc chờ LLM
      const latest = getState().chats.find((c) => c._id === id);
      if (!res.ok || !title || !latest || latest.title_source !== "auto") return;
      await chatActions.patchChat(id, { title, title_source: "llm" });
    } catch (e) {
      console.warn("[nameChatWithLLM]", e);
    }
  },

  async removeChat(id: string) {
    dispatch({ type: "SET_ERROR", payload: null });
    await requestJson<{ ok: boolean }>(`/api/chats/${id}`, { method: "DELETE" });
    dispatch({ type: "REMOVE_CHAT", payload: id });
  },

  updateMessageFeedback(chatId: string, msgIdx: number, rating: "up" | "down") {
    const current = getState();
    const chat = current.chats.find((c) => c._id === chatId);
    if (!chat) return;
    const updatedMessages = chat.messages.map((m, i) =>
      i === msgIdx ? { ...m, feedback: rating } : m
    );
    const updatedChat: Chat = { ...chat, messages: updatedMessages };
    dispatch({ type: "UPSERT_CHAT", payload: updatedChat });
  },
};

export function useChatStore<T>(selector: (s: ChatState) => T): T {
  return useSyncExternalStore(subscribe, () => selector(getState()), () => selector(initialState));
}
