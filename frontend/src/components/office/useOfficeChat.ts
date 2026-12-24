"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useAuth } from "@/hooks/useAuth";
import { chatActions, provisionalTitle, useChatStore, type Message } from "@/store/chat-store";
import { insertAfter, keepSafety, lawQuestion, neutralTitle, readSafety, type AnToan } from "@/lib/chat-safety";
import { DRAFTING, dangSoan, historyForLLM } from "@/lib/drafting";
import { boChan, chanGui, lichSuGui, nhoDaChan, themKhay, useKhay, type KetQuaChan } from "@/lib/chan-gui";
import { choDuocSoan, duocSoan, useTinhTrang } from "@/lib/draft-luu";
import { mergedMapping, validIds } from "@/lib/review-chat";
import { nhanDoc } from "@/lib/rieng-tu";
import { demoStream } from "./demoStream";
import { director, type Passage, type StreamEvent } from "./director";

export type OfficeMessage = {
  role: "user" | "assistant";
  content: string;
  passages?: Passage[];
  cache_hit?: boolean;
  an_toan?: AnToan;
};

const chatOwnerId = (u: { uid: string } | null) => u?.uid ?? null;

/** Cùng key/format với trang chat chính → dùng chung danh sách hội thoại. */
function getOrCreateAnonUserId(): string | null {
  try {
    const key = "rag_user_id";
    let id = window.localStorage.getItem(key);
    if (!id) {
      id = `demo_${crypto.randomUUID().slice(0, 8)}`;
      window.localStorage.setItem(key, id);
    }
    return id;
  } catch {
    return null;
  }
}

/**
 * Gửi câu hỏi tới /api/stream (proxy SSE → rag_api) và chuyển từng event
 * cho director để các nhân vật diễn. Câu trả lời chỉ hiện khi đã nhận đủ.
 *
 * Live: dùng chung chat-store với trang chat chính — tự tạo hội thoại mới khi
 * chưa có, lưu tin nhắn vào /api/chats, gửi chat_id cho backend, và mở tiếp
 * được hội thoại cũ. Mock: chỉ giữ tin nhắn cục bộ, không lưu.
 */
export function useOfficeChat(mock: boolean, initialChatId: string | null = null) {
  const { user, getIdToken } = useAuth();
  const [anonId, setAnonId] = useState<string | null>(null);
  useEffect(() => setAnonId(getOrCreateAnonUserId()), []);
  const userId = user?.uid || anonId;

  const { chats, activeId, loading, initialized } = useChatStore((s) => s);
  const activeChat = useMemo(() => chats.find((c) => c._id === activeId) ?? null, [chats, activeId]);

  // Chặn thông tin nhận dạng: cùng một hàm với trang chat (lib/chan-gui.ts), chỉ cho người được soạn văn bản
  const soan = duocSoan(useTinhTrang(DRAFTING && !mock ? chatOwnerId(user) : null, getIdToken), user?.uid ?? null) && !mock;
  const khay = useKhay(user?.uid ?? "", activeId ?? "");
  const [chan, setChan] = useState<{ chatId: string | null; cau: string; mode: "normal" | "situation"; kq: KetQuaChan } | null>(null);
  if (chan && chan.chatId !== activeId) setChan(null);

  const [mockMessages, setMockMessages] = useState<OfficeMessage[]>([]);
  const [busy, setBusy] = useState(false);
  /** Đoạn an toàn hiện ngay khi nhận được, trước khi có phần trả lời luật */
  const [safetyNow, setSafetyNow] = useState("");
  /** Tin nhắn đang chờ phần luật sau khi bấm [Tôi đang hỏi về pháp luật] */
  const [lawIdx, setLawIdx] = useState<number | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const busyRef = useRef(false);

  // Lịch sử chat chỉ cho người đã đăng nhập (server lấy uid từ ID token).
  const chatOwner = user?.uid ?? null;
  useEffect(() => {
    void chatActions.setUserId(chatOwner);
  }, [chatOwner]);

  // Mở đúng hội thoại truyền qua ?chat=<id> sau khi danh sách đã tải.
  const appliedInitial = useRef(false);
  useEffect(() => {
    if (appliedInitial.current || !initialized || !initialChatId) return;
    appliedInitial.current = true;
    if (chats.some((c) => c._id === initialChatId)) chatActions.setActiveChat(initialChatId);
  }, [initialized, initialChatId, chats]);

  const saved: OfficeMessage[] = mock ? mockMessages : soan ? ((activeChat?.messages ?? []) as OfficeMessage[]).map((m) => ({ ...m, content: nhanDoc(m.content) }))
    : ((activeChat?.messages ?? []) as OfficeMessage[]);
  const messages: OfficeMessage[] =
    safetyNow && saved.at(-1)?.role === "user" ? [...saved, { role: "assistant", content: safetyNow }] : saved;

  const streamTurn = useCallback(
    async (
      text: string,
      history: OfficeMessage[],
      queryMode: "normal" | "situation",
      chatId: string | null,
      signal: AbortSignal,
      law = false,
    ) => {
      let answer = "";
      let passages: Passage[] = [];
      let cacheHit = false;
      let extra: Partial<Message> = {};
      let safetyText = "";
      let failed: string | null = null;

      const handleEvt = (evt: StreamEvent): boolean => {
        director.handle(evt);
        if (evt.type === "status" && evt.text) setStatus(evt.text);
        else if (evt.type === "meta") {
          passages = evt.passages ?? [];
          cacheHit = !!evt.cache_hit;
          const e = evt as StreamEvent & Partial<Message>;
          extra = {
            confidence_score: e.confidence_score ?? null,
            hallucination_warning: e.hallucination_warning ?? false,
            memories_used: e.memories_used ?? [],
          };
          const s = readSafety(evt);
          if (s) {
            extra.an_toan = s.luu;
            if (s.doan) {
              safetyText = s.doan;
              setSafetyNow(s.doan);
            }
          }
          setStatus("Luật sư đang trình bày câu trả lời…");
        } else if (evt.type === "token") answer += evt.text ?? "";
        else if (evt.type === "error") {
          failed = evt.message ?? "Lỗi không xác định";
          answer += `\n\n⚠️ ${failed}`;
          return true;
        } else if (evt.type === "done") return true;
        return false;
      };

      try {
        if (!chatId) {
          const turn = history.filter((m) => m.role === "user").length - 1;
          for await (const evt of demoStream(text, signal, { turn })) if (handleEvt(evt)) break;
        } else {
          const token = await getIdToken();
          const headers: Record<string, string> = { "Content-Type": "application/json" };
          if (token) headers["Authorization"] = `Bearer ${token}`;
          const res = await fetch("/api/stream", {
            method: "POST",
            headers,
            signal,
            body: JSON.stringify({
              prompt: text,
              history: historyForLLM(history).map(({ role, content }) => ({ role, content })),
              query_mode: queryMode,
              user_id: userId,
              chat_id: chatId,
              ...(law ? { hoi_luat: true } : {}),
              ...(duocSoan(null, user?.uid ?? null) && dangSoan(history) ? { co_van_ban: true } : {}),
            }),
          });
          if (!res.ok || !res.body) {
            const data = (await res.json().catch(() => ({}))) as { error?: string };
            if (res.status === 401) throw new Error("Vui lòng đăng nhập để đặt câu hỏi.");
            if (res.status === 429 && data.error) throw new Error(data.error);
            throw new Error(`HTTP ${res.status}`);
          }

          const reader = res.body.getReader();
          const decoder = new TextDecoder();
          let buffer = "";
          let finished = false;
          while (!finished) {
            const { value, done } = await reader.read();
            if (done) break;
            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split("\n");
            buffer = lines.pop() ?? "";
            for (const line of lines) {
              if (!line.startsWith("data: ")) continue;
              let evt: StreamEvent;
              try {
                evt = JSON.parse(line.slice(6));
              } catch {
                continue;
              }
              if (handleEvt(evt)) finished = true;
            }
          }
        }
      } catch (e) {
        failed = (e as Error).name === "AbortError" ? "" : (e as Error).message;
        if ((e as Error).name !== "AbortError") {
          answer = keepSafety(answer.includes(safetyText) ? "" : safetyText, `${answer}\n\n⚠️ Không kết nối được backend: ${(e as Error).message}`);
          director.handle({ type: "error", message: (e as Error).message });
        }
      }
      director.handle({ type: "done" });
      const reply = {
        role: "assistant" as const,
        content: answer.trim() || "Văn phòng chưa thể trả lời. Vui lòng thử lại.",
        passages,
        cache_hit: cacheHit,
        tts_url: null,
        ...extra,
      };
      return { reply, failed: failed ?? (answer.trim() ? null : "Văn phòng chưa thể trả lời. Vui lòng thử lại.") };
    },
    [getIdToken, userId, user],
  );

  const send = useCallback(
    /** `daXet`: bản người dùng đã chọn gửi ở hộp hỏi. Trả "dung": chưa lưu, chưa gửi gì, chữ phải còn trong ô nhập. */
    async (prompt: string, queryMode: "normal" | "situation", daXet?: string): Promise<"dung" | undefined> => {
      let text = (daXet ?? prompt).trim();
      if (!text || busyRef.current) return;
      busyRef.current = true;
      setBusy(true);
      setError(null);
      setChan(null);
      const ctrl = new AbortController();
      abortRef.current = ctrl;

      try {
        if (mock) {
          const history = [...mockMessages, { role: "user" as const, content: text }];
          setMockMessages(history);
          setStatus("Khách hàng đang trình bày…");
          director.beginQuestion(text);
          const { reply } = await streamTurn(text, history, queryMode, null, ctrl.signal);
          setMockMessages((m) => [...m, reply]);
          return;
        }

        const uid = user?.uid ?? "";
        const quyen = uid ? choDuocSoan(uid) : false, soanTin = typeof quyen === "boolean" ? quyen : await quyen;
        if (typeof quyen !== "boolean" && (chatActions.getActiveChat()?._id ?? null) !== (activeChat?._id ?? null)) return "dung";
        let giu: KetQuaChan | null = null;
        if (soanTin && daXet === undefined) {
          const kq = chanGui(uid, activeChat, text, mergedMapping(validIds(activeChat?.review_ids)).anhXa);
          if (kq.kieu === "hoi") {
            nhoDaChan(uid, kq.rieng);
            setChan({ chatId: activeId, cau: text, mode: queryMode, kq });
            return "dung";
          }
          if (kq.kieu === "giu") { giu = kq; text = kq.chu; }
        }

        // Live: giống luồng chat chính — chưa có hội thoại thì tạo mới.
        let chat = activeChat;
        if (!chat) {
          try {
            chat = await chatActions.createChat();
          } catch (err) {
            setError(`Không tạo được cuộc trò chuyện: ${String(err)}`);
            return;
          }
        }
        const chatId = chat._id;
        if (giu) themKhay(uid, chatId, giu.rieng, giu.bang);
        const nextMessages: Message[] = [...chat.messages, { role: "user", content: text }];
        try {
          await chatActions.patchChat(chatId, { messages: nextMessages, ...provisionalTitle(soanTin ? nextMessages.map((m) => ({ ...m, content: nhanDoc(m.content) })) : nextMessages, chat) });
        } catch (err) {
          setError(`Không lưu được tin nhắn: ${String(err)}`);
          return;
        }

        setStatus("Khách hàng đang trình bày…");
        director.beginQuestion(text);
        const { reply } = await streamTurn(
          text, soanTin ? lichSuGui(uid, { _id: chatId, messages: nextMessages }, nextMessages) : nextMessages, queryMode, chatId, ctrl.signal);
        try {
          await chatActions.patchChat(chatId, { messages: [...nextMessages, reply] });
          // Lượt hỏi đầu tiên → LLM đặt lại tên hồ sơ (chạy nền)
          const firstTurn = nextMessages.filter((m) => m.role === "user").length === 1;
          if (reply.an_toan) {
            // Lượt có đoạn an toàn: tên trung tính, không gửi tin nhắn cho LLM đặt tên
            const t = neutralTitle(chatActions.getChat(chatId), firstTurn);
            if (t) await chatActions.patchChat(chatId, t);
          } else if (firstTurn && reply.content) {
            void chatActions.nameChatWithLLM(chatId, text, reply.content);
          }
        } catch (err) {
          setError(`Không lưu được câu trả lời: ${String(err)}`);
        }
      } finally {
        busyRef.current = false;
        setBusy(false);
        setSafetyNow("");
        setStatus(null);
        abortRef.current = null;
      }
    },
    [mock, mockMessages, activeChat, activeId, user, streamTurn],
  );

  /** [Gửi, thay bằng nhãn] hoặc [Không phải, cứ gửi]. */
  const guiSauKhiHoi = useCallback((boQua: boolean) => {
    if (!chan || !user || busyRef.current) return;
    if (boQua) boChan(user.uid, chan.kq.rieng);
    else if (chan.chatId) themKhay(user.uid, chan.chatId, [], chan.kq.bang);
    return send(chan.cau, chan.mode, boQua ? chan.cau : chan.kq.chu);
  }, [chan, user, send]);
  /** Cất vào khay của đoạn chat; thẻ chỉ có ở trang chat nên trả về đường dẫn tới đó. */
  const catVaoThe = useCallback((): string | null => {
    if (!chan?.chatId || !user) return null;
    themKhay(user.uid, chan.chatId, chan.kq.rieng);
    setChan(null);
    return `/chat?id=${encodeURIComponent(chan.chatId)}`;
  }, [chan, user]);

  /** Bấm [Tôi đang hỏi về pháp luật]: trả lời luật cho đúng câu hỏi đó, chèn ngay dưới đoạn an toàn. */
  const askLaw = useCallback(
    async (idx: number, queryMode: "normal" | "situation") => {
      const goc = activeChat ? lawQuestion(activeChat.messages, idx) : null;
      if (mock || !activeChat || !goc || busyRef.current) return;
      busyRef.current = true;
      setBusy(true);
      setError(null);
      setLawIdx(idx);
      const ctrl = new AbortController();
      abortRef.current = ctrl;
      try {
        const uid = user?.uid ?? "", soanTin = uid ? await choDuocSoan(uid) : false;
        const kq = soanTin ? chanGui(uid, activeChat, goc, mergedMapping(validIds(activeChat.review_ids)).anhXa) : null;
        if (kq && kq.kieu !== "gui") themKhay(uid, activeChat._id, [], kq.bang);
        const { reply, failed } = await streamTurn(
          kq?.chu ?? goc, soanTin ? lichSuGui(uid, activeChat, activeChat.messages.slice(0, idx)) : activeChat.messages.slice(0, idx), queryMode, activeChat._id, ctrl.signal, true);
        // Lỗi thì không ghi thêm tin nhắn: đoạn an toàn và nút vẫn còn đó
        if (failed !== null) setError(failed || null);
        else await chatActions.patchChat(activeChat._id, { messages: insertAfter(activeChat.messages, idx, reply) });
      } catch (err) {
        setError(`Không lưu được câu trả lời: ${String(err)}`);
      } finally {
        busyRef.current = false;
        setBusy(false);
        setLawIdx(null);
        setStatus(null);
        abortRef.current = null;
      }
    },
    [mock, activeChat, user, streamTurn],
  );

  const stop = useCallback(() => abortRef.current?.abort(), []);

  /** Vụ việc mới: live → bỏ chọn, câu hỏi kế tiếp sẽ tạo hội thoại mới. */
  const reset = useCallback(() => {
    if (busyRef.current) return;
    if (mock) setMockMessages([]);
    else chatActions.setActiveChat(null);
  }, [mock]);

  const openChat = useCallback((id: string) => {
    if (busyRef.current) return;
    chatActions.setActiveChat(id);
  }, []);

  return {
    messages,
    busy,
    status,
    error,
    send,
    chan: soan ? chan : null,
    guiSauKhiHoi,
    catVaoThe,
    dongChan: () => setChan(null),
    /** Các nhãn đã đặt trong đoạn chat này, để biết tin nào đã được giữ lại thông tin. */
    nhanDaGiu: soan ? Object.keys(khay.bang).map(nhanDoc) : [],
    askLaw,
    lawIdx,
    stop,
    reset,
    chats,
    activeChat,
    chatsLoading: loading,
    openChat,
  };
}
