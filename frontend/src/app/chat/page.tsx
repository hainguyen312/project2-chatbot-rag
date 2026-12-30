"use client";

import { FormEvent, Fragment, ViewTransition, useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import Image from "next/image";
import Link from "next/link";
import { chatActions, Chat, Message, useChatStore, Passage, MemoryUsed, provisionalTitle } from "@/store/chat-store";
import {
  Search, MoreHorizontal, Pin, Trash2, Pencil,
  BookOpen, Menu, X, PanelLeftClose, PanelLeftOpen, SquarePen,
  ArrowUp, FileSearch, History, Mic, Moon, Paperclip, Square, Sun,
} from "lucide-react";
import { useTTS } from "@/hooks/useTTS";
import { useSTT } from "@/hooks/useSTT";
import { MessageRow, BotBubble, citationOf } from "@/components/chat/MessageRow";
import { PassagePanel, PassageFullModal } from "@/components/chat/PassagePanel";
import { DanhSachSoan, NutRaSoat, NutSoan, NutSoanNay, MoiRaSoat } from "@/components/chat/SoanMenu";
import { LiveWaveform } from "@/components/chat/LiveWaveform";
import { VoiceMessage } from "@/components/chat/VoiceMessage";
import { SidebarAccount } from "@/components/chat/SidebarAccount";
import { AuthButton } from "@/components/auth/AuthButton";
import { AuthModal } from "@/components/auth/AuthModal";
import { DangNhapDeGui, HOP_CON_CHU, HOP_DE_HOI, useVeONhap } from "@/components/huong-dan/DangNhapDeGui";
import { GiuCho, HuongDanCuoi, HuongDanTrong, LuuY } from "@/components/huong-dan/HuongDanHoi";
import { HuongDanSoan } from "@/components/huong-dan/HuongDanSoan";
import { useHuongDan } from "@/hooks/useHuongDan";
import { useAuth } from "@/hooks/useAuth";
import { getOrCreateAnonId } from "@/lib/anon-id";
import { useThemeMode } from "@/hooks/useThemeMode";
import { AttachmentChip, ReviewProgressCard } from "@/components/chat/ReviewCard";
import {
  REVIEW_IN_CHAT, REVIEW_ACCEPT, REVIEW_MAX_BYTES, PASTE_MIN_CHARS,
  detectContract, wantsReview, singleUrl, readSSE, summarizeResult, summaryText,
  type Detection, type ReviewSource,
} from "@/lib/review-in-chat";
import {
  NOTE_NO_MAPPING, hasLabels, loadMapping, mapStrings, maskWith, mergedMapping, nextReviewIds, saveMapping, unmaskWith,
  validIds, type AnhXa,
} from "@/lib/review-chat";
import {
  REVIEW_CHAT_INTAKE, INTAKE_EXPIRED, afterTypeChoice, cardText, daBamRaSoat, expired as intakeExpired, intakeIds, pendingIntake,
  toCard, type IntakeCard, type IntakeResponse,
} from "@/lib/review-intake";
import type { IntakeEvent } from "@/components/chat/IntakeCard";
import { PrepareCard, type PrepareChoice } from "@/components/review/PrepareCard";
import { chonSan, type PrepareResult } from "@/lib/review-v2";
import { RegionsCard } from "@/components/review/RegionsCard";
import { type PrepareCoVung, anhXaTuIntake } from "@/lib/handwriting";
import { HUONG_DAN, OFFICE_3D } from "@/lib/flags";
import { composeText, statusText } from "@/lib/chat-status";
import { useFlip, useFreshFrom } from "@/hooks/useMotion";
import { LottiePlayer } from "@/components/motion/LottiePlayer";
import { Mascot } from "@/components/motion/Mascot";
import { LAW_WAITING, insertAfter, keepSafety, lawQuestion, neutralTitle, readSafety, type AnToan } from "@/lib/chat-safety";
import {
  DRAFTING, cardRequest, closeFill, draftMark, draftRequest, draftText, draftTitle, ghiSua, historyForLLM, keepCards, markCreated, markDraft, openCard, openFill, patchCard, pickOption, planDraft,
  openQuestion, readDraft, reopenCard, type DraftCard, type DraftFile, type DraftEvent, type DraftPlan,
} from "@/lib/drafting";
import { catBan, daNhap, homNay, xoaBan, type BanCat } from "@/lib/draft-form";
import { docVanBan, ghiTai, goBan, xoaVanBan } from "@/lib/draft-doc";
import { DraftCardView } from "@/components/chat/DraftCard";
import { BangSua, CHUA_HIEU_CHU, DaSua, KHONG_CO_HOAN, NGOAI_O_CHU, type ChoSua } from "@/components/chat/BangSua";
import { apVaoThe, banCuaDich, dungHoan, gopDoi, hoanThe, hoanVanBan, layMau, taoBan, tenO, timDich, tinSua, traLoi, type Bang, type Dich, type LanSua } from "@/lib/sua-bang";
import { thoiDoi, xetSua, type Doi } from "@/lib/sua-loi";
import { hoiMoHinh, hopVoi } from "@/lib/sua-mo-hinh";
import { DraftFileCard, DraftPanel, maTheFile } from "@/components/chat/DraftDoc";
import { XoaChat } from "@/components/chat/DraftLuu";
import { HoiMoTep, type ChoMoTep } from "@/components/chat/MoTep";
import { KhungKhongSua, KhungTep } from "@/components/chat/KhungTep";
import { LoiNhap, ghepTuFile, guiTep, type TepXong } from "@/lib/nhap-tep";
import { HopNhapTep, type ViecTep } from "@/components/chat/NhapTep";
import { LoiTep, catTep, docTep, hopMau, type TepDaDoc } from "@/lib/draft-tep";
import { CAU_RA_SOAT, coYSua, yVoiTep } from "@/lib/tep-dinh-kem";
import { choDuocSoan, cungThe, daSoan, doiMa, duocSoan, hienMuc, loaiDangBat, nhapTepBat, useTinhTrang, type LoaiSoan } from "@/lib/draft-luu";
import { coDong, coTepCho, layTep } from "@/lib/draft-lich-su";
import { chuPhien } from "@/lib/chu-phien";
import { ChanTin, DaGiu } from "@/components/chat/ChanTin";
import {
  NHAC_GHI_AM, boChan, chanGui, coTheHayVanBan, daNhacMic, lichSuGui, nhoDaChan, nhoNhacMic, themKhay, useKhay, xoaKhay, type KetQuaChan,
} from "@/lib/chan-gui";
import { nhanDoc } from "@/lib/rieng-tu";
import { TypeText } from "@/components/motion/TypeText";

/** Câu hỏi mẫu ở màn hình trống — câu thật, mỗi câu một lĩnh vực người dân hay hỏi. */
const SUGGESTIONS = [
  { topic: "Lao động", q: "Lao động nữ đang mang thai có bị sa thải không?" },
  { topic: "Hôn nhân và gia đình", q: "Điều kiện để được kết hôn là gì?" },
  { topic: "Dân sự và hình sự", q: "Vay tiền không trả thì có bị đi tù không?" },
  { topic: "Giao thông", q: "Đi xe đạp điện không đội mũ bảo hiểm bị phạt bao nhiêu?" },
];
const SIDEBAR_KEY = "vnlaw-sidebar";
const SIDEBAR_W = 272;
const RAIL_W = 60;

function SidebarIconButton({ label, onClick, children }: { label: string; onClick: () => void; children: React.ReactNode }) {
  return (
    <button
      type="button" onClick={onClick} title={label} aria-label={label}
      className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md transition-colors hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
      style={{ color: "var(--text-secondary)" }}
    >
      {children}
    </button>
  );
}

if (typeof CanvasRenderingContext2D !== "undefined" &&
  !CanvasRenderingContext2D.prototype.roundRect) {
  CanvasRenderingContext2D.prototype.roundRect = function(
    x: number, y: number, w: number, h: number, r: number
  ) {
    this.beginPath();
    this.moveTo(x + r, y);
    this.arcTo(x + w, y, x + w, y + h, r);
    this.arcTo(x + w, y + h, x, y + h, r);
    this.arcTo(x, y + h, x, y, r);
    this.arcTo(x, y, x + w, y, r);
    this.closePath();
  };
}

/** Lỗi có thông điệp hiển thị nguyên cho người dùng (cần đăng nhập, hết lượt hỏi…). */
class UserFacingError extends Error {}

function sleep(ms: number) {
  return new Promise<void>((resolve) => setTimeout(resolve, ms));
}

/** Tốc độ gõ dần theo độ dài: câu ngắn chậm hơn, câu dài nhanh hơn (~1.5–8s). */
function getRevealTiming(textLength: number): { charStep: number; delayMs: number } {
  const len = textLength;
  if (len === 0) return { charStep: 1, delayMs: 0 };

  const MIN_TOTAL_MS = 1500;
  const MAX_TOTAL_MS = 8000;
  const targetMs = Math.min(MAX_TOTAL_MS, Math.max(MIN_TOTAL_MS, len * 8));

  let delayMs: number;
  if (len < 120) delayMs = 6;
  else if (len < 350) delayMs = 5;
  else if (len < 800) delayMs = 3;
  else delayMs = 2;

  delayMs = Math.min(14, Math.max(5, delayMs));
  const charStep = Math.max(1, Math.ceil(len / Math.ceil(targetMs / delayMs)));

  return { charStep, delayMs };
}

/**
 * Hiển thị dần theo thời gian thực — không bị kẹt khi chuyển tab trình duyệt.
 * Tab ẩn: hiện full text ngay.
 */
async function revealAnswerProgressively(
  text: string,
  setShown: (s: string) => void,
  opts?: { charStep?: number; delayMs?: number }
): Promise<void> {
  const t = text || "";
  if (!t) {
    setShown("");
    return;
  }
  if (typeof document !== "undefined" && document.hidden) {
    setShown(t);
    return;
  }

  const auto = getRevealTiming(t.length);
  const charStep = Math.max(1, opts?.charStep ?? auto.charStep);
  const delayMs = Math.max(0, opts?.delayMs ?? auto.delayMs);
  const totalMs = Math.max(1, Math.ceil(t.length / charStep) * delayMs);
  const start = performance.now();

  setShown("");
  while (true) {
    if (typeof document !== "undefined" && document.hidden) {
      setShown(t);
      return;
    }
    const elapsed = performance.now() - start;
    const progress = Math.min(1, elapsed / totalMs);
    const n = Math.min(t.length, Math.max(1, Math.ceil(progress * t.length)));
    setShown(t.slice(0, n));
    if (n >= t.length) break;
    await sleep(Math.min(delayMs, 32));
  }
  setShown(t);
}

export default function ChatPage() {
  const { chats, activeId, loading, error, initialized } = useChatStore((s) => s);
  const [search, setSearch]               = useState("");
  const [input, setInput]                 = useState("");
  const [sidebarOpen, setSidebarOpen]     = useState(true);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const [openMenuChatId, setOpenMenuChatId] = useState<string | null>(null);
  // Stores the pixel position of the "..." button so we can portal the menu there
  const [menuAnchor, setMenuAnchor] = useState<{ top: number; left: number } | null>(null);
  const [sending, setSending]             = useState(false);
  /** Số câu trả lời đã nhận (không tính lỗi, tin bị chặn, chuyển người hay lượt có đoạn an toàn): linh vật bật bóng đèn và gõ búa mỗi khi tăng */
  const [answers, setAnswers]             = useState(0);
  // Synchronous lock chặn double-submit khi user mash Enter/click trước khi
  // React kịp render disabled button (setSending là async).
  const sendingRef = useRef(false);
  const [renameChatId, setRenameChatId]   = useState<string | null>(null);
  const [renameValue, setRenameValue]     = useState("");
  const [loadingDots, setLoadingDots]     = useState(".");
  const [pendingStatus, setPendingStatus] = useState<string | null>(null);
  const [pendingChatId, setPendingChatId] = useState<string | null>(null);
  const [streamingChatId, setStreamingChatId] = useState<string | null>(null);
  /** Đang gõ dần câu trả lời đã nhận đủ (Markdown qua BotBubble). */
  const [revealedStreamText, setRevealedStreamText] = useState("");
  /** Đoạn an toàn hiện ngay khi nhận được, trước khi có phần trả lời luật */
  const [safetyNow, setSafetyNow] = useState<{ chatId: string; text: string; waiting: boolean; lawIdx?: number } | null>(null);
  /** Cả lượt có đoạn an toàn, tới khi nhả khoá gửi (safetyNow xoá sớm hơn, lúc còn đang lưu tên): linh vật đứng yên ở dáng chờ */
  const [safetyTurn, setSafetyTurn] = useState(false);
  /** true trong lúc reveal (kể cả chưa có ký tự nào — hiện bubble chờ). */
  const [postStreamReveal, setPostStreamReveal] = useState(false);
  const [darkMode, toggleDarkMode]       = useThemeMode();
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const searchRef = useRef<HTMLInputElement>(null);
  const [queryMode, setQueryMode]         = useState<"normal" | "situation">("normal");
  const { user: authUser, loading: authLoading, getIdToken } = useAuth();
  // Khách vãng lai bị chặn: mọi tính năng gọi LLM cần đăng nhập (server cũng kiểm).
  const needLogin = !authLoading && !authUser;
  /** Cờ HUONG_DAN: khách gõ được, chỉ không gửi được. Đang tải trạng thái đăng nhập cũng chưa cho gửi. */
  const khoaGui = needLogin || (HUONG_DAN && !authUser);
  const [moDangNhap, setMoDangNhap] = useState(false);
  useVeONhap(inputRef, needLogin, authUser?.uid ?? null);
  const [anonId, setAnonId]               = useState<string>("");
  useEffect(() => { setAnonId(getOrCreateAnonId()); }, []);
  // user_id ưu tiên Firebase uid khi đã login, fallback demo id ẩn danh
  const userId = authUser?.uid || anonId;
  /** Khung bên phải: mỗi lúc một thứ, mở cái này thì cái kia đóng. `focus`: điều luật cần cuộn tới; nonce đổi mỗi lần bấm để bấm lại vẫn cuộn */
  const [khung, setKhung] = useState<
    | { loai: "can_cu"; passages: Passage[]; idx: number; focus: { index: number; nonce: number } | null }
    | { loai: "van_ban"; chatId: string; id: string; nonce: number } | null>(null);
  const tinhTrang = useTinhTrang(authUser?.uid ?? null, getIdToken), coVanBan = hienMuc(tinhTrang);
  const [menuSoan, setMenuSoan] = useState(false), loaiSoan = tinhTrang?.loai ?? [];
  /** Tài khoản này được soạn văn bản. Không thì trang chat như bản tắt cờ: thẻ cũ chỉ còn là chữ. */
  const soanDuoc = duocSoan(tinhTrang, userId);
  /** Đoạn chat có văn bản đã tạo, đang hỏi trước khi xoá. `coLuu`: có thể còn văn bản trong tài khoản; `lichSu`: có dòng trong lịch sử soạn thảo. */
  const [xoaChat, setXoaChat] = useState<{ id: string; ten: string; the: string[]; coLuu: boolean; lichSu: boolean } | null>(null);
  /** Tin có thông tin nhận dạng, đang dừng chờ người dùng chọn. Chưa lưu, chưa gửi gì. */
  const [chanTin, setChanTin] = useState<{ chatId: string | null; cau: string; kq: KetQuaChan; plain: boolean; /** Đã chọn rà soát hay hỏi đáp cho tệp kẹp kèm. */ raSoat: boolean | "hoi_dap" } | null>(null);
  if (chanTin && chanTin.chatId !== activeId) setChanTin(null);
  const khay = useKhay(userId, activeId ?? "");
  /** Sửa bằng lời: bảng trước → sau hoặc câu hỏi đang chờ. Chỉ ở trình duyệt; chưa bấm Đồng ý thì chưa đổi gì. */
  const [choSua, setChoSua] = useState<ChoSua | null>(null);
  if (choSua && choSua.chatId !== activeId) setChoSua(null);
  const maSua = useRef(0);
  /** Lần sửa bằng lời gần nhất của từng đoạn chat, để hoàn tác. Tải lại trang thì hết. */
  const [lanSua, setLanSua] = useState<Record<string, LanSua | undefined>>({});
  /** Đang nhắc trước khi ghi âm (một lần cho mỗi thẻ). */
  const [nhacMic, setNhacMic] = useState<string | null>(null);
  const canCu = khung?.loai === "can_cu" ? khung : null;
  const selectedPassages = canCu?.passages ?? null, selectedMsgIdx = canCu?.idx ?? null, passageFocus = canCu?.focus ?? null;
  // Đổi đoạn chat thì đóng bản xem trước
  if (khung?.loai === "van_ban" && khung.chatId !== activeId) setKhung(null);
  const [fullViewPassage, setFullViewPassage]   = useState<Passage | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  // ── Rà soát trong chat (bước 2c, cờ NEXT_PUBLIC_REVIEW_IN_CHAT) ──
  const [attached, setAttached] = useState<File | null>(null);
  /** File Word do VNLaw tạo trong ô chat, đọc ngay trên trình duyệt. `nhac`: đã bấm gửi mà chưa rõ muốn làm gì. */
  const [tepNha, setTepNha] = useState<{ f: File; tep: TepDaDoc; nhac?: boolean } | null>(null);
  /** File kẹp không mở lại được trên trình duyệt: hỏi sửa hay rà soát khi máy chủ được phép đọc file (cờ DRAFTING_IMPORT). */
  const [tepLa, setTepLa] = useState<{ f: File; hong: boolean; nhac?: boolean; loi?: string; dangDoc?: boolean } | null>(null);
  /** Nhờ sửa một file mà hệ thống không sửa được: đang chờ người dùng chọn việc khác, chưa gửi gì. */
  const [khongSua, setKhongSua] = useState<{ f: File; hong: boolean } | null>(null);
  const khongSuaRef = useRef<HTMLDivElement>(null);
  const chonBenRef = useRef<HTMLDivElement>(null);
  /** Bước đang hỏi sau khi máy chủ đọc file: xác nhận chữ viết tay, chọn loại, ai là bên nào, hoặc chưa hỗ trợ. */
  const [viecTep, setViecTep] = useState<ViecTep | null>(null);
  /** Việc nhận diện của tệp đang kẹp. Đổi hoặc bỏ tệp thì kết quả về muộn không còn ai nhận. */
  const nhanTep = useRef<{ f: File; xong: Promise<TepDaDoc | null>; hong?: boolean } | null>(null);
  /** Đề nghị "Rà soát?" chờ người dùng bấm; chưa bấm thì không gửi gì đi. */
  const [offer, setOffer] = useState<{ source: ReviewSource; question: string; raw: string; det: Detection | null } | null>(null);
  const [reviewing, setReviewing] = useState<{ chatId: string; stage: string | null } | null>(null);
  // ── Nhận hợp đồng từ ô chat (bước 4d, cờ NEXT_PUBLIC_REVIEW_CHAT_INTAKE) ──
  /** Thẻ "Kiểm tra lại trước khi rà soát" (chọn bên) sau khi bấm [Rà soát] trên thẻ tài liệu */
  const [choLuuTay, setChoLuuTay] = useState(0);              // chỗ viết tay đã xác nhận mà chưa lưu
  const [chatPrep, setChatPrep] = useState<{ chatId: string; msgIdx: number; prep: PrepareResult; vanBan?: string } | null>(null);   // vanBan: rà soát văn bản vừa soạn, msgIdx = -1
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!REVIEW_CHAT_INTAKE) return;
    const t = window.setInterval(() => setNow(Date.now()), 30_000);   // thẻ tài liệu hết hạn sau 30 phút
    return () => window.clearInterval(t);
  }, []);
  const [dragOver, setDragOver] = useState(false);
  const dragDepth = useRef(0);
  const fileRef = useRef<HTMLInputElement>(null);
  // ref for the portal menu div — used to detect outside clicks
  const menuRef   = useRef<HTMLDivElement | null>(null);
  // tracks whether the current open-gesture already "consumed" a pointerdown
  const openingRef = useRef(false);

  /** Khung hỏi muốn sửa hay rà soát: chỉ cho người được soạn, và loại đang bật. */
  const loaiTep = soanDuoc && !needLogin && tepNha ? loaiSoan.find((l) => l.ma === tepNha.tep.loai) : undefined;
  const khungLa = REVIEW_IN_CHAT && soanDuoc && !needLogin && tinhTrang?.nhap_tep && tepLa?.f === attached ? tepLa : null;
  const khungTep = REVIEW_IN_CHAT && loaiTep && tepNha && tepNha.f === attached ? { ...tepNha, ten: loaiTep.ten } : null;
  // Danh sách loại (nút [Soạn văn bản mới]) và hộp chặn thông tin tạm thay chỗ khung này; đóng lại thì khung hiện lại
  const khungKhong = REVIEW_IN_CHAT && !khungTep && !khungLa && !chanTin && !(soanDuoc && menuSoan) && khongSua?.f === attached ? khongSua : null;
  useEffect(() => { if (khongSua) khongSuaRef.current?.focus(); }, [khongSua]);

  const activeChat = useMemo(
    () => chats.find((c) => c._id === activeId) ?? null,
    [chats, activeId]
  );
  // Đoạn chat trống: lời chào + ô nhập + gợi ý đứng giữa màn hình; có tin thì ô nhập trượt xuống đáy (useFlip)
  const isEmpty = !activeChat?.messages?.length;
  const composerRef = useRef<HTMLFormElement>(null);
  useFlip(composerRef, isEmpty, isEmpty);
  const hd = useHuongDan({ uid: authUser?.uid ?? null, daTai: initialized, chats, chat: activeChat, chu: input, ban: sending, oNhap: inputRef, duocSoan: soanDuoc, coLuu: !!tinhTrang?.ghi_duoc });
  /** Câu mẫu: khách thì điền vào ô, đã đăng nhập thì gửi luôn. */
  const hoiMau = (q: string) => { if (HUONG_DAN && !authUser) { setInput(q); inputRef.current?.focus(); } else void onSend(undefined, q); };
  const freshFrom = useFreshFrom(activeChat?._id ?? null, activeChat?.messages?.length ?? 0);

  // Bước 4c: chỉ hiện giá trị thật ở trình duyệt có bảng ánh xạ; server và LLM chỉ thấy nhãn
  // Bước 4d: tài liệu gửi từ ô chat cũng có bảng ánh xạ riêng (theo mã tài liệu)
  const mapIds = useMemo(() => [...(activeChat?.review_ids ?? []),
    ...(REVIEW_CHAT_INTAKE ? intakeIds(activeChat?.messages ?? []) : [])], [activeChat?.review_ids, activeChat?.messages]);
  const chatMap = useMemo(() => mergedMapping(mapIds), [mapIds]);
  const shown = (s: string) => unmaskWith(s, chatMap.anhXa);
  const showMsg = (m: Message): Message => (mapIds.length
    ? { ...m, content: shown(m.content), review: m.review ? mapStrings(m.review, shown) : m.review } : m);
  /** Người được soạn thì thấy nhãn dưới dạng đọc được; người khác không đổi gì. */
  const hienTin = (m: Message): Message => { const x = showMsg(m); return soanDuoc ? { ...x, content: nhanDoc(x.content) } : x; };
  const missingMapNote = !!mapIds.length && chatMap.thieu
    && !!activeChat?.messages.some((m) => hasLabels(m.content));

  // Từ /review "Hỏi trong chat": /chat?id=… → mở đúng cuộc trò chuyện khi danh sách đã tải
  const openIdRef = useRef<string | null>(null);
  useEffect(() => {
    const id = new URLSearchParams(window.location.search).get("id");
    if (!id) return;
    openIdRef.current = id;
    window.history.replaceState(null, "", "/chat");
  }, []);
  const taiLaiRef = useRef(false);
  useEffect(() => {
    const id = openIdRef.current;
    if (!id) return;
    if (chats.some((c) => c._id === id)) { chatActions.setActiveChat(id); openIdRef.current = null; return; }
    if (!initialized || taiLaiRef.current) return;
    // Danh sách trong trang có thể cũ (đoạn chat tạo ở tab khác): tải lại một lần, vẫn không có thì báo, không mở nhầm đoạn khác
    taiLaiRef.current = true;
    void chatActions.ensureChatsLoaded(true).then(() => {
      if (openIdRef.current !== id || chatActions.getChat(id)) return;
      openIdRef.current = null;
      chatActions.setError("Không mở được đoạn chat này, có thể nó đã bị xoá.");
    });
  }, [chats, initialized]);

  // Từ landing: /chat?q=… → điền sẵn câu hỏi (không tự gửi — có thể cần đăng nhập trước)
  useEffect(() => {
    const q = new URLSearchParams(window.location.search).get("q");
    if (!q) return;
    setInput(q.slice(0, 2000));
    window.history.replaceState(null, "", "/chat");
    inputRef.current?.focus();
  }, []);

  /** Ẩn bubble assistant vừa lưu trong lúc gõ dần (tránh hiện trùng). */
  const revealHideIdx = useMemo(() => {
    if (!activeChat || !postStreamReveal || streamingChatId !== activeChat._id) return -1;
    const last = activeChat.messages.length - 1;
    if (last < 0 || activeChat.messages[last]?.role !== "assistant") return -1;
    return last;
  }, [activeChat, postStreamReveal, streamingChatId]);

  const { speak, speakingIdx, loadingIdx } = useTTS();
  const {
    startRecording, stopRecording, cancelRecording, clearBlob,
    recording, audioBlob, duration, supported: sttSupported,
  } = useSTT();

  // Nhớ trạng thái thanh bên (mở / thu gọn) giữa các lần vào
  useEffect(() => {
    try { if (localStorage.getItem(SIDEBAR_KEY) === "collapsed") setSidebarOpen(false); } catch {}
  }, []);
  useEffect(() => {
    try { localStorage.setItem(SIDEBAR_KEY, sidebarOpen ? "open" : "collapsed"); } catch {}
  }, [sidebarOpen]);

  // Ô nhập tự giãn: thu về một dòng khi đã gửi xong
  useEffect(() => {
    const o = inputRef.current;
    if (!o || (input && !HUONG_DAN)) return;
    o.style.height = "auto";
    if (input) o.style.height = `${Math.min(o.scrollHeight, 200)}px`;   // chữ điền sẵn, và lúc ô hẹp lại vì hiện thêm nút sau khi đăng nhập
  }, [input, needLogin]);

  // Lịch sử chat (/api/chats) chỉ dành cho người đã đăng nhập: server lấy uid từ ID token.
  const chatOwner = authUser?.uid ?? null;
  useEffect(() => {
    void chatActions.setUserId(chatOwner);
  }, [chatOwner]);

  useEffect(() => {
    // Thẻ điền cao hơn màn hình: đưa tới đầu thẻ, không phải cuối thẻ
    const the = activeChat?.messages.at(-1)?.draft;
    const o = the?.the === "dien" && the.trang_thai === "dang_dien" ? document.getElementById(`draft-${the.id}`) : null;
    (o ?? bottomRef.current)?.scrollIntoView({ behavior: "smooth", block: o ? "start" : undefined });
  }, [activeChat?.messages, revealedStreamText]);
  // Đã bấm [Rà soát hợp đồng] từ trước: không còn thẻ nào để bấm, nên đưa thẳng tới bước xác nhận và chọn bên
  const toiChonBen = chatPrep && !chatPrep.vanBan && chatPrep.chatId === activeId && activeChat?.messages[chatPrep.msgIdx]?.intake?.da_bam_truoc ? chatPrep.msgIdx : null;
  useEffect(() => {
    if (toiChonBen === null) return;
    chonBenRef.current?.focus({ preventScroll: true });
    chonBenRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [toiChonBen]);

  // ── Outside-click logic: close the portal menu on any tap/click outside it ──
  useEffect(() => {
    if (!openMenuChatId) return;

    function handleOutside(e: PointerEvent) {
      // If this is the same gesture that opened the menu, ignore it
      if (openingRef.current) {
        openingRef.current = false;
        return;
      }
      if (menuRef.current && menuRef.current.contains(e.target as Node)) return;
      setOpenMenuChatId(null);
      setMenuAnchor(null);
    }

    document.addEventListener("pointerdown", handleOutside);
    return () => document.removeEventListener("pointerdown", handleOutside);
  }, [openMenuChatId]);

  useEffect(() => {
    if (!sending) { setLoadingDots("."); return; }
    const frames = [".", "..", "..."];
    let i = 0;
    const t = setInterval(() => { i = (i + 1) % frames.length; setLoadingDots(frames[i]); }, 350);
    return () => clearInterval(t);
  }, [sending]);

  useEffect(() => { setMobileSidebarOpen(false); }, [activeId]);

  async function createChat() { await chatActions.createChat(); }
  async function patchChat(id: string, patch: Partial<Chat>) {
    // Nhiều nơi gọi lưu lại bản chụp tin nhắn từ lúc bắt đầu chờ; thẻ soạn thảo có thể đã đổi trong lúc đó
    const messages = DRAFTING && patch.messages ? keepCards(patch.messages, chatActions.getChat(id)?.messages) : patch.messages;
    await chatActions.patchChat(id, messages ? { ...patch, messages } : patch);
  }
  /** `giu`: văn bản còn trong tài khoản, nên giữ bản đầy đủ trên trình duyệt này. */
  async function removeChat(id: string, giu: { ma_the: string }[] = []): Promise<boolean> {
    const the = (chatActions.getChat(id)?.messages ?? []).flatMap((m) => (m.draft ? [m.draft.id] : []));
    try { await chatActions.removeChat(id); } catch { chatActions.setError("Chưa xoá được đoạn chat, bạn thử lại nhé."); return false; }
    xoaKhay(userId, id);
    for (const x of the) { xoaBan(userId, x); if (!giu.some((d) => cungThe(d.ma_the, x))) xoaVanBan(userId, x); }
    return true;
  }
  async function yeuCauXoa(chat: Chat) {
    const tep = (chat.messages ?? []).flatMap((m) => (m.draft_file ? [m.draft_file] : []));
    if (!tep.length) { await removeChat(chat._id); return; }
    setXoaChat({ id: chat._id, ten: chat.title, the: tep.map((f) => f.id), coLuu: tinhTrang?.con_van_ban !== false, lichSu: tep.some(coDong) });
  }

  const saveTtsUrl = async (msgIdx: number, url: string) => {
    if (!activeChat) return;
    const updated = activeChat.messages.map((m, i) =>
      i === msgIdx ? { ...m, tts_url: url } : m
    );
    await patchChat(activeChat._id, { messages: updated });
  };

  const handleFeedback = async (msgIdx: number, rating: "up" | "down") => {
    if (!activeChat) return;
    chatActions.updateMessageFeedback(activeChat._id, msgIdx, rating);
    try {
      await fetch("/api/feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ chat_id: activeChat._id, msg_idx: msgIdx, rating }),
      });
    } catch (err) {
      console.error("[Feedback]", err);
    }
  };

  const handleRename = async () => {
    if (!renameChatId || !renameValue.trim()) return;
    await patchChat(renameChatId, { title: renameValue.trim(), title_source: "user" });
    setRenameChatId(null);
    setRenameValue("");
  };

  // ── Thẻ soạn thảo (cờ NEXT_PUBLIC_DRAFTING). Chỉ trạng thái thẻ được lưu vào chat; giá trị nằm trong DraftCard và sessionStorage ──
  const daNhapThe = (id: string) => daNhap(userId, id);
  function catThe(p: Pick<DraftPlan<Message>, "moi" | "xoa">, ban?: BanCat) {
    if (p.moi) catBan(userId, p.moi.id, ban ?? { v: {}, nguon: {}, vai_tro: p.moi.vai_tro, goi_y: p.moi.goi_y });
    for (const id of p.xoa ?? []) xoaBan(userId, id);
  }
  /**
   * Đổi thẻ trên bản mới nhất của cuộc trò chuyện. `traLai`: lần này có ghi giờ tạo hoặc giờ sửa. Lỗi thì ghi lại tin nhắn như trước, vì máy chủ
   * có thể đã nhận rồi mới mất trả lời, mà lịch sử soạn thảo không được còn dòng của bản đã gỡ. `ban`: giá trị sẵn cho thẻ mới, chỉ cất ở trình duyệt.
   */
  async function doiThe(chatId: string, f: (ms: Message[]) => DraftPlan<Message>, traLai = false, ban?: BanCat): Promise<boolean> {
    const chat = chatActions.getChat(chatId);
    if (!chat) return false;
    const p = f(chat.messages);
    if (p.messages === chat.messages) return false;
    try {
      if (p.moi) catThe({ moi: p.moi }, ban);
      await chatActions.patchChat(chatId, { messages: p.messages });
      catThe({ xoa: p.xoa });
      return true;
    } catch (err) {
      console.error("[draft]", err instanceof Error ? err.message : "lỗi");
      if (p.moi) catThe({ xoa: [p.moi.id] });
      const cu = traLai ? chatActions.getChat(chatId)?.messages : null;
      if (cu) await chatActions.patchChat(chatId, { messages: cu }).catch(() => {});
      chatActions.setError("Chưa lưu được thay đổi trên thẻ. Bạn thử lại nhé.");
      return false;
    }
  }
  const dongThe = (id: string, hoi: boolean) => (ms: Message[]): DraftPlan<Message> => {
    const xs = patchCard(ms, id, { trang_thai: "huy" }, "huy");
    return hoi ? { messages: closeFill(xs, id), xoa: [id] } : { messages: xs };
  };
  const thayThe = (id: string, bo: boolean) => (ms: Message[]): DraftPlan<Message> => {
    const cu = openCard(ms)?.id;
    if (!bo) return { messages: closeFill(ms, id), xoa: [id] };
    return { messages: patchCard(cu ? closeFill(ms, cu) : ms, id, { cho: undefined }), xoa: cu ? [cu] : [] };
  };
  async function chonLoai(chatId: string, qid: string, i: number) {
    if (sendingRef.current) return;
    let hoi: string | undefined;
    const moi = crypto.randomUUID();
    if (await doiThe(chatId, (ms) => { const p = pickOption(ms, qid, i, moi, daNhapThe); hoi = p.hoi; return p; }) && hoi) await onSend(undefined, hoi, true);
  }
  /** [Soạn văn bản], [Soạn văn bản này]: mở thẻ ngay trên trình duyệt, không gọi mô hình. Đang điền dở loại khác thì thẻ mới hỏi trước. */
  async function moLoai(l: Pick<LoaiSoan, "ma" | "ten">) {
    if (sendingRef.current) return;
    const dang = openCard((chatActions.getActiveChat() ?? activeChat)?.messages ?? []);
    const toi = (id: string) => requestAnimationFrame(() => { toiThe(id); document.getElementById(`draft-${id}`)?.focus({ preventScroll: true }); });
    if (dang?.loai === l.ma && !dang.cho) { toi(dang.id); return; }
    sendingRef.current = true; setSending(true);
    try {
      chatActions.setError(null);
      const chat = chatActions.getActiveChat() ?? activeChat ?? (await chatActions.createChat()), id = crypto.randomUUID(), dau = !chat.messages.length;
      const e = { loai: l.ma, ten: l.ten, loi: `Bạn muốn soạn ${l.ten}.`, goi_y: {}, vai_tro: null };
      if (!(await doiThe(chat._id, (ms) => openFill(ms, e, id, daNhapThe)))) return;
      const ten = draftTitle({ ...e, type: "draft", the: "dien" }, chat, dau);
      if (ten) await chatActions.patchChat(chat._id, ten).catch(() => {});
      if (chatActions.getActiveChat()?._id === chat._id) toi(id);
    } catch (err) {
      console.error("[draft]", err instanceof Error ? err.message : "lỗi");
      chatActions.setError("Chưa mở được thẻ soạn văn bản. Bạn thử lại nhé.");
    } finally {
      setSending(false);
      sendingRef.current = false;
    }
  }
  const toiThe = (id: string) => document.getElementById(`draft-${id}`)?.scrollIntoView({ block: "start" });
  const vanBanMo = khung?.loai === "van_ban" ? activeChat?.messages.find((m) => m.draft_file?.id === khung.id)?.draft_file ?? null : null;
  const moVanBan = (chatId: string, id: string) => setKhung({ loai: "van_ban", chatId, id, nonce: Date.now() });
  function dongVanBan() {
    const nut = khung?.loai === "van_ban" ? document.getElementById(maTheFile(khung.id)) : null;
    setKhung(null);
    (nut ?? inputRef.current)?.focus();
  }
  /** Phiên bản mới đã nằm trong sessionStorage; ở đây chỉ lưu trạng thái thẻ vào chat. Linh vật chỉ mừng lần tạo đầu tiên. */
  async function daTaoVanBan(chatId: string, id: string): Promise<boolean> {
    let dau = false;
    const ok = await doiThe(chatId, (ms) => { const p = markCreated(ms, id); dau = p.dau; return p; }, true);
    if (!ok) return false;
    if (dau) { setAnswers((n) => n + 1); hd.soan.daTao(id); }
    if (chatActions.getActiveChat()?._id === chatId) moVanBan(chatId, id);
    void tuTai(id);
    return true;
  }
  /** Tự tải file Word của bản mới nhất, chỉ khi bản đó đã chắc chắn được giữ. Lỗi thì khung xem trước báo và mời bấm [Tải Word]. */
  async function tuTai(id: string) {
    const vb = docVanBan(userId, id), b = vb?.ban.at(-1);
    if (!vb || !b) return;
    try { await (await import("@/lib/draft-docx")).taiWord(userId, vb, b, true); } catch { ghiTai(userId, id, b.so, "chan"); }      // không ghi log: lỗi có thể kèm nội dung
  }
  /** `so` null: văn bản không còn trên trình duyệt, điền lại từ đầu. */
  async function suaVanBan(chatId: string, id: string, so: number | null, dongKhung: boolean) {
    const b = docVanBan(userId, id)?.ban.find((x) => x.so === so);
    const dangMo = openCard(chatActions.getChat(chatId)?.messages ?? [])?.id === id;
    if (!dangMo) {
      if (b) catBan(userId, id, { v: b.v, nguon: b.nguon, vai_tro: b.vai_tro, tu_ban: b.so, ...(b.tu_tep ? { tu_tep: true as const } : {}) });
      if (!(await doiThe(chatId, (ms) => reopenCard(ms, id, daNhapThe)))) { xoaBan(userId, id); return; }
    }
    if (dongKhung) setKhung(null);
    // Chờ thẻ vẽ xong rồi mới đưa tiêu điểm tới
    requestAnimationFrame(() => { toiThe(id); document.getElementById(`draft-${id}`)?.focus({ preventScroll: true }); });
  }

  // ── [Mở file đã tải]: đọc trong trình duyệt, máy chủ chỉ thấy mã loại (lib/draft-tep.ts) ──
  const [choMo, setChoMo] = useState<ChoMoTep | null>(null);
  /** `the`: bấm ở thẻ văn bản cũ thì mở vào đúng thẻ đó; không có thì thêm thẻ mới vào đoạn chat đang mở. */
  async function moTep(f: File, the?: { chatId: string; file: DraftFile }, kep?: File) {
    if (sendingRef.current) return;
    sendingRef.current = true; setSending(true);
    chatActions.setError(null);
    let cho: ChoMoTep | null = null;
    try {
      const tep = await docTep(f), mau = await layMau(tep.loai, getIdToken);
      if (!mau) throw new LoiTep("Chưa tải được mẫu của loại văn bản này nên chưa mở được file. Bạn thử lại sau nhé.");
      if (the && the.file.loai !== tep.loai) throw new LoiTep(`File này là ${mau.ten}, không phải ${the.file.ten}. Muốn mở nó thì bấm “Soạn văn bản” rồi “Mở file đã tải”.`);
      if (the && openCard(chatActions.getChat(the.chatId)?.messages ?? [])?.id === the.file.id && daNhapThe(the.file.id)) throw new LoiTep("Bạn đang điền dở thẻ của văn bản này. Đóng thẻ đó rồi mở file nhé.");
      cho = { tep, mau, hop: hopMau(mau, tep), the, ...(kep ? { kep } : {}) };
    } catch (e) { chatActions.setError(e instanceof LoiTep ? e.message : "Chưa mở được file này. Bạn thử lại nhé."); } finally { sendingRef.current = false; setSending(false); }
    if (!cho) return;
    if (cho.tep.sua_word || cho.hop.doi_mau) setChoMo(cho); else await dienTuTep(cho);
  }
  async function dienTuTep({ tep, mau, hop, the, kep }: ChoMoTep) {
    setChoMo(null);
    const HET_CHO = "Trình duyệt không còn chỗ để mở văn bản. Bạn đóng bớt thẻ trình duyệt rồi thử lại nhé.";
    if (the) {
      const id = the.file.id, dangMo = openCard(chatActions.getChat(the.chatId)?.messages ?? [])?.id === id;
      if (dangMo && !(await doiThe(the.chatId, (ms) => ({ messages: closeFill(ms, id), xoa: [id] })))) return;      // thẻ trống đang mở: đóng rồi mở lại với giá trị trong file
      if (catTep(userId, the.file.id, mau, tep, hop)) await suaVanBan(the.chatId, the.file.id, tep.so, true); else chatActions.setError(HET_CHO);
      return;
    }
    try {
      const chat = chatActions.getActiveChat() ?? activeChat ?? (await chatActions.createChat()), id = crypto.randomUUID(), dau = !chat.messages.length;
      if (!catTep(userId, id, mau, tep, hop)) { chatActions.setError(HET_CHO); return; }
      const card: DraftCard = { id, the: "dien", loai: mau.ma, ten: mau.ten, trang_thai: "da_tao", luot: 1 };
      const them = [{ role: "assistant", content: `Bạn muốn sửa tiếp ${mau.ten} từ file đã tải.`, kind: "draft", draft: card },
        { role: "assistant", content: `Văn bản mở từ file: ${mau.ten}.`, kind: "draft_file", draft_file: { id, loai: mau.ma, ten: mau.ten, mo_lai: true } }] as Message[];
      if (!(await doiThe(chat._id, (ms) => ({ messages: [...ms, ...them] })))) { xoaVanBan(userId, id); return; }
      if (kep && nhanTep.current?.f === kep) boTep();
      if (dau) await chatActions.patchChat(chat._id, { title: `Sửa ${mau.ten}`, title_source: "llm" }).catch(() => {});
      await suaVanBan(chat._id, id, tep.so, true);
    } catch { chatActions.setError("Chưa mở được thẻ để sửa, bạn thử lại nhé."); }
  }

  // ── File không do VNLaw tạo: gửi lên máy chủ đọc và che, rồi điền bảng ở đây (lib/nhap-tep.ts). Không bước nào ghi vào đoạn chat trước khi mở bảng ──
  /** `gui` không có: gửi file từ đầu. Trả lời về sau khi đã đổi tệp, đổi người hoặc đóng hộp thì bỏ. */
  async function docTepLa(f: File, gui?: { draft_id: string; loai?: string }) {
    if (sendingRef.current) return;
    sendingRef.current = true; setSending(true);
    const chu = chuPhien(), truoc = viecTep?.f === f ? viecTep.kq : null;
    chatActions.setError(null);
    setTepLa((t) => ({ f, hong: t?.f === f && t.hong, dangDoc: true }));
    let kq: TepXong | null = null;
    try {
      const d = await guiTep(getIdToken, gui ?? { file: f }, truoc?.anh_xa);
      if (nhanTep.current?.f !== f || chu !== chuPhien()) return;
      if (d.buoc === "xong" && !d.ben.length) kq = d; else setViecTep({ f, kq: d });
      setTepLa((t) => (t?.f === f ? { ...t, dangDoc: false } : t));
    } catch (e) {
      if (nhanTep.current?.f !== f || chu !== chuPhien()) return;
      const loi = e instanceof LoiNhap ? e.message : "Chưa đọc được file lúc này, bạn thử lại sau.";
      // Hết hạn giữa chừng: đóng hộp, file còn trong khung để gửi lại
      if (gui && truoc && !/hết hạn/.test(loi)) setViecTep({ f, kq: truoc, loi }); else setViecTep(null);
      setTepLa((t) => (t?.f === f ? { ...t, dangDoc: false, loi } : t));
    } finally { sendingRef.current = false; setSending(false); }
    if (kq) await moBangTuFile(f, kq, null);
  }
  async function moBangTuFile(f: File, kq: TepXong, vai: [string, string] | null) {
    if (sendingRef.current) return;
    sendingRef.current = true; setSending(true);
    const loi = (chu: string) => { setViecTep((v) => (v ? { ...v, loi: chu } : v)); setTepLa((t) => (t?.f === f ? { ...t, loi: chu } : t)); };
    try {
      const mau = await layMau(kq.loai, getIdToken);
      if (!mau) { loi("Chưa tải được mẫu của loại văn bản này. Bạn thử lại sau nhé."); return; }
      const chat = chatActions.getActiveChat() ?? activeChat ?? (await chatActions.createChat()), id = crypto.randomUUID(), dau = !chat.messages.length;
      const e = { loai: mau.ma, ten: mau.ten, loi: `Bạn muốn sửa ${mau.ten} từ file đã gửi.`, goi_y: {}, vai_tro: null };
      if (!(await doiThe(chat._id, (ms) => openFill(ms, e, id, daNhapThe), false, ghepTuFile(mau, kq, vai)))) return;
      setViecTep(null);
      if (nhanTep.current?.f === f) boTep();
      if (dau) await chatActions.patchChat(chat._id, { title: `Sửa ${mau.ten}`, title_source: "llm" }).catch(() => {});
      if (chatActions.getActiveChat()?._id === chat._id) requestAnimationFrame(() => { toiThe(id); document.getElementById(`draft-${id}`)?.focus({ preventScroll: true }); });
    } catch { loi("Chưa mở được bảng soạn thảo, bạn thử lại nhé."); } finally { sendingRef.current = false; setSending(false); }
  }
  /** Đóng giữa chừng: chưa có gì vào bảng, ảnh và chữ viết tay bỏ luôn ở trình duyệt. */
  function dongViecTep() {
    const v = viecTep;
    setViecTep(null);
    if (v && v.kq.buoc !== "chua_ho_tro") setTepLa((t) => (t?.f === v.f ? { ...t, loi: "Bạn đã dừng giữa chừng nên chưa lấy thông tin nào. Muốn sửa tiếp thì bấm “Sửa nội dung” để gửi lại file." } : t));
  }
  function chonLoaiTep(ma: string) {
    if (!viecTep) return;
    if (ma === "khac") setViecTep({ f: viecTep.f, kq: { ...viecTep.kq, buoc: "chua_ho_tro", ten: "loại văn bản này", ra_soat: false } });
    else void docTepLa(viecTep.f, { draft_id: viecTep.kq.draft_id, loai: ma });
  }

  // Từ "Lịch sử soạn thảo" bấm [Mở file đã tải]: mở vào đoạn chat mới, không chen vào đoạn đang xem dở
  useEffect(() => {
    if (!soanDuoc || !initialized || !authUser || !coTepCho(authUser.uid)) return;
    if (activeId) { chatActions.setActiveChat(null); return; }
    const f = layTep(authUser.uid);
    if (f) void moTep(f);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- chỉ chạy khi có file đang chờ
  }, [initialized, authUser, soanDuoc, activeId]);

  /** Từ "Văn bản của tôi" bấm Sửa: mở đoạn chat đã tạo ra văn bản; đoạn đó không còn thì mở đoạn mới có sẵn thẻ. Chat chỉ nhận mã và loại. */
  async function suaTuTrang(ma: string, so: number) {
    const vb = docVanBan(userId, ma);
    if (!vb) { chatActions.setError("Văn bản này không còn trên trình duyệt này. Bạn mở lại từ mục Lịch sử soạn thảo."); return; }
    let chat = chats.find((c) => c.messages?.some((m) => m.draft_file && cungThe(m.draft_file.id, ma)));
    const id = chat?.messages.find((m) => m.draft_file && cungThe(m.draft_file.id, ma))?.draft_file?.id ?? ma;
    try {
      if (!chat || !(id === ma || doiMa(userId, ma, id))) {
        chat = await chatActions.createChat();
        const the: DraftCard = { id: ma, the: "dien", loai: vb.loai, ten: vb.ten, trang_thai: "da_tao", luot: 1 };
        await chatActions.patchChat(chat._id, { title: `Sửa ${vb.ten}`, title_source: "llm", messages: [
          { role: "assistant", content: `Bạn muốn sửa ${vb.ten} đã lưu.`, kind: "draft", draft: the },
          { role: "assistant", content: `Văn bản đã lưu: ${vb.ten}.`, kind: "draft_file", draft_file: { id: ma, loai: vb.loai, ten: vb.ten, mo_lai: true } },
        ] });
        await suaVanBan(chat._id, ma, so, true);
        return;
      }
      chatActions.setActiveChat(chat._id);
      await suaVanBan(chat._id, id, so, true);
    } catch { chatActions.setError("Chưa mở được thẻ để sửa, bạn thử lại nhé."); }
  }
  const suaRef = useRef<{ ma: string; so: number } | null>(null);
  useEffect(() => {
    const q = new URLSearchParams(window.location.search), ma = q.get("sua");
    if (!ma) return;
    suaRef.current = { ma, so: Number(q.get("ban")) };
    window.history.replaceState(null, "", "/chat");
  }, []);
  useEffect(() => {
    const s = suaRef.current;
    if (!soanDuoc || !s || !initialized || !authUser) return;
    suaRef.current = null;
    void suaTuTrang(s.ma, s.so);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- chạy một lần khi danh sách chat đã tải
  }, [initialized, authUser, soanDuoc]);

  /** Người dùng đã đồng ý gửi: gửi đúng phiên bản đang xem, đã thay nhãn, tới /review/prepare, rồi hiện thẻ xác nhận dưới thẻ file. */
  async function raSoatVanBan(chatId: string, id: string, so: number, dongKhung: boolean) {
    if (sendingRef.current) return;
    const vb = docVanBan(userId, id), b = vb?.ban.find((x) => x.so === so);
    if (!vb?.ra_soat || !b?.gui) return;
    sendingRef.current = true;
    setSending(true);
    setChatPrep(null);
    if (dongKhung) setKhung(null);
    setPendingChatId(chatId);
    setPendingStatus("Đang che tên, thông tin cá nhân nhận ra được và đọc các bên…");
    try {
      const fd = new FormData();
      fd.append("text", b.gui.chu);
      const token = await getIdToken();
      const res = await fetch("/api/review/prepare", { method: "POST", body: fd, headers: token ? { Authorization: `Bearer ${token}` } : {} });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        chatActions.setError(typeof data.detail === "string" && res.status !== 404 ? data.detail : "Chưa rà soát được văn bản này, bạn thử lại sau nhé.");
        return;
      }
      setChatPrep({ chatId, msgIdx: -1, vanBan: id, prep: chonSan({ ...data, anh_xa: { ...data.anh_xa, ...b.gui.anh_xa } } as PrepareResult, vb.ra_soat, b.vai_tro) });
      requestAnimationFrame(() => document.getElementById(`ra-soat-${id}`)?.focus());
    } catch {
      chatActions.setError("Mất kết nối khi gửi văn bản, vui lòng thử lại.");
    } finally {
      setPendingChatId(null); setPendingStatus(null);
      setSending(false);
      sendingRef.current = false;
    }
  }

  /** `lawIdx`: bấm [Tôi đang hỏi về pháp luật] dưới tin nhắn đó, trả lời luật cho đúng câu hỏi đứng trước. */
  async function onSend(e?: FormEvent, override?: string, plain = false, lawIdx?: number, daXet?: string, raSoat: boolean | "hoi_dap" = false) {
    e?.preventDefault();
    // Chặn re-entrant: nếu đang xử lý 1 request trước đó, bỏ qua submit này.
    if (sendingRef.current) return;
    if (HUONG_DAN && !authUser) { if (needLogin) setMoDangNhap(true); return; }
    let promptSent = (daXet ?? override ?? input).trim();
    if (raSoat === true && attached && !promptSent) promptSent = CAU_RA_SOAT;
    // Khung "chưa sửa được" đang chờ chọn: gửi lại thì chỉ đưa về khung
    if (khongSua && khongSua.f === attached && !khungTep && !khungLa && !plain && override === undefined && daXet === undefined && !raSoat) {
      setMenuSoan(false); setChanTin(null); setKhongSua({ ...khongSua });
      return;
    }
    if (!promptSent && !(REVIEW_IN_CHAT && attached && !plain)) return;
    if (needLogin) {
      chatActions.setError("Vui lòng đăng nhập để đặt câu hỏi.");
      return;
    }
    // Chặn thông tin nhận dạng trước mọi việc lưu và gửi, chỉ cho người được soạn văn bản. Chữ dán dài có thể là hợp đồng gửi rà soát:
    // để bước nhận diện bên dưới xem trước, không phải hợp đồng thì mới xét
    let giuLai: KetQuaChan | null = null, soanTin = false;
    const doanDich = () => (REVIEW_CHAT_INTAKE ? (chatActions.getActiveChat() ?? activeChat) : activeChat);
    if (DRAFTING && authUser) {
      const q = choDuocSoan(userId);
      if (typeof q === "boolean") soanTin = q;
      else {
        const doan = chatActions.getActiveChat()?._id ?? null;
        sendingRef.current = true; setSending(true);
        soanTin = await q;
        sendingRef.current = false; setSending(false);
        if ((chatActions.getActiveChat()?._id ?? null) !== doan) return;          // đã sang đoạn chat khác trong lúc chờ: chữ còn trong ô nhập
      }
    }
    // File do VNLaw tạo: chưa rõ muốn sửa hay rà soát thì giữ khung chọn, chưa gửi gì. Chờ quyền soạn hoặc chờ nhận diện mà tệp đã đổi thì thôi.
    if (REVIEW_IN_CHAT && attached && !plain && override === undefined && daXet === undefined && !raSoat) {
      const viec = nhanTep.current;
      sendingRef.current = true; setSending(true);
      const tep = viec?.f === attached ? await viec.xong : null;
      sendingRef.current = false; setSending(false);
      if (nhanTep.current !== viec) return;
      if (soanTin && tep && loaiDangBat(userId, tep.loai)) {
        const y = yVoiTep(promptSent);
        if (y === "sua") { void moTep(attached, undefined, attached); return; }
        if (y !== "ra_soat") { setTepNha({ f: attached, tep, nhac: true }); return; }
      } else if (soanTin && !tep && nhapTepBat(userId)) {
        const y = yVoiTep(promptSent);
        if (y === "sua") { void docTepLa(attached); return; }
        if (y !== "ra_soat") { setTepLa({ f: attached, hong: !!viec?.hong, nhac: true }); return; }
      } else if (!tep && coYSua(promptSent)) {
        chatActions.setError(null); setMenuSoan(false);
        setKhongSua({ f: attached, hong: !!viec?.hong });
        return;
      }
    }
    /** true: đã dừng, chờ người dùng chọn. */
    const xetTin = (): boolean => {
      if (!soanTin || daXet !== undefined) return false;
      const dich = doanDich(), kq = chanGui(userId, dich, promptSent, dich ? mergedMapping([...validIds(dich.review_ids), ...(REVIEW_CHAT_INTAKE ? intakeIds(dich.messages) : [])]).anhXa : {});
      if (kq.kieu === "gui") return false;
      if (kq.kieu === "hoi" && lawIdx === undefined) {
        nhoDaChan(userId, kq.rieng);
        chatActions.setError(null);
        setInput(promptSent);
        setChanTin({ chatId: activeId, cau: promptSent, kq, plain: plain || override !== undefined, raSoat });
        return true;
      }
      promptSent = kq.chu;
      giuLai = kq;
      return false;
    };
    const danDai = REVIEW_IN_CHAT && !plain && override === undefined && !attached && promptSent.length >= PASTE_MIN_CHARS;
    // Yêu cầu sửa thẻ hoặc văn bản: xử lý ngay trên trình duyệt, trước bước chặn, vì câu sửa được phép có tên và số giấy tờ
    if (soanTin && !plain && override === undefined && daXet === undefined && lawIdx === undefined && !attached && !danDai) {
      const q = xetSuaTin(doanDich(), promptSent);
      if (q) {
        const doan = chatActions.getActiveChat()?._id ?? null;
        sendingRef.current = true; setSending(true);
        const xong = await q.catch(() => false);
        sendingRef.current = false; setSending(false);
        if (xong || (chatActions.getActiveChat()?._id ?? null) !== doan) return;
      }
    }
    if (!danDai && xetTin()) return;
    if (REVIEW_IN_CHAT && !plain && override === undefined && (await routeToReview(promptSent, raSoat))) return;
    if (danDai && xetTin()) return;
    setChanTin(null);

    sendingRef.current = true;
    setSending(true);

    // Chưa chọn cuộc trò chuyện nào → tự tạo mới rồi gửi tin vào đó. Bước 4d: onSend được gọi tiếp ngay sau khi lưu
    // thẻ tài liệu → đọc bản mới nhất trong store thay vì state của lần render đã gọi
    let chat = REVIEW_CHAT_INTAKE ? (chatActions.getActiveChat() ?? activeChat) : activeChat;
    if (!chat) {
      try {
        chat = await chatActions.createChat();
      } catch (err) {
        console.error("[onSend] createChat", err);
        chatActions.setError(`Không tạo được cuộc trò chuyện: ${String(err)}`);
        setSending(false);
        sendingRef.current = false;
        return;
      }
    }

    const chatId = chat._id;
    const giu = giuLai as KetQuaChan | null;
    if (giu) themKhay(userId, chatId, giu.kieu === "giu" ? giu.rieng : [], giu.bang);
    // Bước 4c: cuộc trò chuyện có hợp đồng → che giá trị có trong bảng ánh xạ trước khi lưu và gửi đi
    const reviewIds = validIds(chat.review_ids);
    // Bước 4d: thẻ tài liệu đang chờ câu hỏi → lượt này kèm tài liệu (bản đã che ở backend) làm ngữ cảnh
    const intakeId = REVIEW_CHAT_INTAKE
      ? pendingIntake(lawIdx === undefined ? chat.messages : chat.messages.slice(0, Math.max(0, lawIdx - 1)), Date.now()) : null;
    const maskIds = [...reviewIds, ...(intakeId ? [intakeId] : [])];
    const promptOut = maskIds.length ? maskWith(promptSent, mergedMapping(maskIds).anhXa) : promptSent;
    const law = lawIdx !== undefined;
    const nextMessages: Message[] = law ? chat.messages : [...chat.messages, { role: "user", content: promptOut }];

    try {
      if (!law) await patchChat(chatId, { messages: nextMessages, ...provisionalTitle(soanTin ? nextMessages.map((m) => ({ ...m, content: nhanDoc(m.content) })) : nextMessages, chat) });
    } catch (err) {
      // Lưu thất bại (vd. MongoDB lỗi): nhả khóa để người dùng gửi lại được.
      console.error("[onSend] patchChat", err);
      chatActions.setError(`Không lưu được tin nhắn: ${String(err)}`);
      setSending(false);
      sendingRef.current = false;
      return;
    }

    if (law) {
      chatActions.setError(null);
      setSafetyNow({ chatId, text: "", waiting: true, lawIdx });
      setSafetyTurn(true);
    } else {
      setInput("");
      setPendingChatId(chatId);
      hd.daGui(chatId);
    }
    setPendingStatus(null);

    let fullText = "";
    let metaPassages: Passage[] = [];
    let metaAction = "";
    let streamDone = false; // thiếu "done": luồng đứt giữa chừng, câu trả lời có thể bị cụt
    let metaConfidence: number | null = null;
    let metaHallucination = false;
    let metaCacheHit = false;
    let metaMemoriesUsed: MemoryUsed[] = [];
    let safety: AnToan | null = null;
    let safetyText = "";
    let draft: DraftEvent | null = null, soanLoai = "";
    let failed = false;
    const firstTurn = !law && nextMessages.filter((m) => m.role === "user").length === 1;
    let reviewMeta: { review_ids_moi?: string[]; review_ids_mat?: string[] } | null = null;

    const persistAssistant = async (content: string) => {
      const reply: Message = {
        role: "assistant",
        content,
        passages: metaPassages,
        tts_url: null,
        confidence_score: metaConfidence,
        hallucination_warning: metaHallucination,
        cache_hit: metaCacheHit,
        memories_used: metaMemoriesUsed,
        ...(safety ? { an_toan: safety } : {}),
        ...(soanLoai ? { soan_loai: soanLoai } : {}),
      };
      const giu = keepCards(nextMessages, chatActions.getChat(chatId)?.messages);
      const sent = draft ? markDraft(giu, draftMark(draft)) : giu;
      if (draft && DRAFTING) {
        daSoan(userId);
        const p = planDraft(sent, draft, crypto.randomUUID(), daNhapThe);
        catThe({ moi: p.moi });
        await chatActions.patchChat(chatId, { messages: p.messages });
        catThe({ xoa: p.xoa });
        return;
      }
      await patchChat(chatId, { messages: law ? insertAfter(sent, lawIdx, reply) : [...sent, reply] });
    };

    try {
      const token = await getIdToken();
      const headers: Record<string, string> = { "Content-Type": "application/json" };
      if (token) headers["Authorization"] = `Bearer ${token}`;
      const lichSu = law ? nextMessages.slice(0, lawIdx) : nextMessages;
      const res = await fetch("/api/stream", {
        method: "POST",
        headers,
        body: JSON.stringify({
          prompt: promptOut,
          history: historyForLLM(soanTin ? lichSuGui(userId, { _id: chatId, messages: nextMessages }, lichSu) : lichSu),
          // Chưa biết có được soạn không thì vẫn gửi, máy chủ quyết định; biết là không thì gửi như bản tắt cờ
          ...draftRequest(DRAFTING && tinhTrang?.soan !== false),
          ...cardRequest(nextMessages, DRAFTING && tinhTrang?.soan !== false),
          ...(law ? { hoi_luat: true } : {}),
          query_mode: queryMode,
          user_id: userId,
          chat_id: chatId,
          ...(reviewIds.length ? { review_id: reviewIds[reviewIds.length - 1], review_ids: reviewIds } : {}),
          ...(intakeId ? { intake_id: intakeId } : {}),
        }),
      });
      if (!res.ok || !res.body) {
        const data = (await res.json().catch(() => ({}))) as { error?: string };
        if (res.status === 401) throw new UserFacingError("Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.");
        if (res.status === 404 && intakeId && data.error?.startsWith("Tài liệu đã hết hạn")) throw new UserFacingError(INTAKE_EXPIRED);
        // Hợp đồng đang nói tới đã bị xoá (hoặc không còn truy cập được) → gỡ khỏi cuộc trò chuyện, báo người dùng
        if ((res.status === 404 || res.status === 409) && reviewIds.length && data.error) {
          if (res.status === 404) await patchChat(chatId, { review_ids: reviewIds.slice(0, -1) }).catch(() => {});
          throw new UserFacingError(data.error);
        }
        if (res.status === 429 && data.error) throw new UserFacingError(data.error);
        throw new Error(`HTTP ${res.status}`);
      }

      const reader  = res.body.getReader();
      const decoder = new TextDecoder();
      let   buffer  = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() ?? "";
        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          const raw = line.slice(6).trim();
          if (!raw) continue;
          try {
            const evt = JSON.parse(raw) as {
              type: "meta" | "token" | "done" | "error" | "status" | "review" | "draft";
              text?: string; passages?: Passage[]; message?: string;
              stage?: string; tool?: string; args?: Record<string, unknown>; count?: number;
              confidence_score?: number; hallucination_warning?: boolean; cache_hit?: boolean;
              memories_used?: MemoryUsed[];
              review?: { review_ids_moi?: string[]; review_ids_mat?: string[] };
              action?: string; soan_loai?: string; an_toan?: AnToan & { doan?: string };
            };
            if (evt.review) reviewMeta = evt.review;
            const d = readDraft(evt);
            if (d) {
              setStreamingChatId(chatId);
              draft = d;
              fullText = draftText(d);
              continue;
            }
            if (evt.type === "status") {
              setPendingStatus(statusText(evt));
            } else if (evt.type === "meta") {
              setStreamingChatId(chatId);
              metaPassages    = evt.passages ?? [];
              metaAction      = evt.action ?? "";
              if (DRAFTING && typeof evt.soan_loai === "string") soanLoai = evt.soan_loai;
              metaConfidence  = evt.confidence_score ?? null;
              metaHallucination = evt.hallucination_warning ?? false;
              metaCacheHit    = evt.cache_hit ?? false;
              metaMemoriesUsed = evt.memories_used ?? [];
              const s = readSafety(evt);
              if (s) {
                safety = s.luu;
                setSafetyTurn(true);
                if (s.doan) safetyText = s.doan;
                // Chưa có đoạn nào mà còn phải tra luật thì chỉ hiện dòng chờ, không hiệu ứng
                if (!law && (s.doan || evt.action === "proceed"))
                  setSafetyNow({ chatId, text: safetyText, waiting: evt.action === "proceed" });
              }
              // Câu trả lời chỉ hiện khi đã nhận đủ → giữ dòng trạng thái tới khi lưu xong. Lượt có đoạn an toàn có dòng chờ riêng.
              if (safety) { setPendingStatus(null); setPendingChatId(null); }
              else setPendingStatus(composeText(metaPassages.length));
            } else if (evt.type === "token") {
              fullText += evt.text ?? "";
            } else if (evt.type === "error") {
              setStreamingChatId(chatId);
              failed = true;
              fullText += `\n\n⚠️ ${evt.message}`;
              break;
            } else if (evt.type === "done") {
              streamDone = true;
              break;
            }
          } catch { /* ignore */ }
        }
      }

      if (law && (failed || !fullText.trim())) throw new Error("Không trả lời được phần luật");
      const answer =
        fullText.trim() ||
        "Mình chưa thể tạo câu trả lời. Vui lòng thử lại.";

      if (failed || !streamDone || !fullText.trim()) hd.daLoi();
      // Lưu ngay — không phụ thuộc animation (chuyển tab / chuyển hội thoại vẫn có câu trả lời)
      await persistAssistant(answer);
      setPendingStatus(null); setPendingChatId(null);
      if (metaAction === "proceed" && fullText.trim() && streamDone && !failed && !safety && !draft && !law) setAnswers((n) => n + 1);
      setSafetyNow(null);
      if (law) setKhung((k) => (k?.loai === "can_cu" ? null : k));      // vị trí các tin phía sau đã dịch
      // Bước 4c: agent gắn lại hợp đồng cũ (find_my_contract) hoặc hợp đồng đã gắn bị xoá → cập nhật review_ids
      const rm = reviewMeta as { review_ids_moi?: string[]; review_ids_mat?: string[] } | null;
      if (rm && (rm.review_ids_moi?.length || rm.review_ids_mat?.length)) {
        await patchChat(chatId, { review_ids: nextReviewIds(reviewIds, rm.review_ids_moi, rm.review_ids_mat) }).catch(() => {});
      }
      // Lượt hỏi đầu tiên → nhờ LLM đặt lại tên đoạn chat (chạy nền, không chặn giao diện)
      if (safety) {
        // Lượt có đoạn an toàn: không gửi tin nhắn cho LLM đặt tên, không chạy hiệu ứng chữ
        const t = neutralTitle(chatActions.getChat(chatId), firstTurn);
        if (t) await patchChat(chatId, t).catch(() => {});
        return;
      }
      if (draft) {
        // Lượt soạn thảo: tên đặt bằng code, không gửi tin nhắn cho LLM đặt tên
        const t = draftTitle(draft, chatActions.getChat(chatId), firstTurn);
        if (t) await patchChat(chatId, t).catch(() => {});
        if (DRAFTING) return;            // thẻ hiện ngay, không chạy hiệu ứng chữ
      } else if (firstTurn) {
        void chatActions.nameChatWithLLM(chatId, promptOut, answer);
      }

      setStreamingChatId(chatId);
      setRevealedStreamText("");
      setPostStreamReveal(true);
      await revealAnswerProgressively(answer, setRevealedStreamText);
      setPostStreamReveal(false);
      setRevealedStreamText("");
      setStreamingChatId(null);
    } catch (err) {
      console.error("[onSend]", err);
      if (law) {
        // Đoạn an toàn và nút vẫn còn đó: chỉ báo lỗi, không ghi thêm tin nhắn
        chatActions.setError(err instanceof UserFacingError ? err.message : "Mình chưa trả lời được phần pháp luật. Bạn bấm lại nút giúp mình nhé.");
        return;
      }
      hd.daLoi();
      const errMsg = keepSafety(safetyText, err instanceof UserFacingError ? err.message : "Mình gặp lỗi kết nối. Vui lòng thử lại sau.");
      metaPassages = [];
      await persistAssistant(errMsg);
      setPendingStatus(null); setPendingChatId(null);
      setSafetyNow(null);
      if (safety) {
        const t = neutralTitle(chatActions.getChat(chatId), firstTurn);
        if (t) await patchChat(chatId, t).catch(() => {});
        return;
      }
      setStreamingChatId(chatId);
      setRevealedStreamText("");
      setPostStreamReveal(true);
      await revealAnswerProgressively(errMsg, setRevealedStreamText);
      setPostStreamReveal(false);
      setRevealedStreamText("");
      setStreamingChatId(null);
    } finally {
      setSending(false); setPendingStatus(null); setPendingChatId(null);
      setStreamingChatId(null); setSafetyNow(null); setSafetyTurn(false);
      setRevealedStreamText("");
      setPostStreamReveal(false);
      sendingRef.current = false;
    }
  }

  // ── Sửa bằng lời ────────────────────────────────────────────────────────────
  const datCho = (c: Omit<ChoSua, "ma">) => { setChanTin(null); setChoSua({ ...c, ma: ++maSua.current }); };
  const dongCho = (c: ChoSua) => setChoSua(c.luat ? { chatId: c.chatId, ma: ++maSua.current, cau: c.cau, luat: c.luat } : null);
  /** false: đoạn chat không có gì để sửa. Promise trả true: đã xử lý tại chỗ, không lưu và không gửi câu này. */
  function xetSuaTin(chat: Chat | null | undefined, cau: string, chon?: Dich): Promise<boolean> | false {
    if (!chat || openQuestion(chat.messages)) return false;
    const ds = chon ? [chon] : timDich(userId, chat.messages, vanBanMo?.id ?? null), dich = ds.at(-1);
    return dich ? xetVoiMau(chat, cau, dich, ds) : false;
  }
  async function xetVoiMau(chat: Chat, cau: string, dich: Dich, ds: Dich[]): Promise<boolean> {
    const mau = await layMau(dich.loai, getIdToken), cu = banCuaDich(userId, dich);
    if (!mau || !cu || (chatActions.getActiveChat()?._id ?? null) !== chat._id) return false;
    const chatId = chat._id, truoc = choSua?.chatId === chatId ? choSua : null, coBang = !!(truoc?.doi || truoc?.hoan), cung = truoc?.dich?.id === dich.id ? truoc : null;
    if (truoc && !truoc.loi && thoiDoi(cau)) { setInput(""); dongCho(truoc); return true; }
    let k = xetSua(cau, { mau, vai_tro: cu.vai_tro, coBang });
    if (cung?.hoi && (k.kieu === "khong" || k.kieu === "chua_hieu")) {
      const d = traLoi(cau, cung.hoi, mau, cu.vai_tro);
      if (d) k = { kieu: "sua", doi: [...cung.hoi.doi, d], luat: null, sot: [] };
    }
    // Code chưa hiểu, không thấy dấu hiệu sửa, hoặc mới hiểu một phần: hỏi mô hình bằng câu đã thay giá trị (cờ DRAFTING_SUA_LLM). Kết quả vẫn qua
    // đúng bảng bên dưới. Câu không có dấu hiệu sửa thì chỉ giữ lại khi mô hình thấy có yêu cầu sửa, còn lại đi như chat thường
    if (tinhTrang?.sua_llm && !validIds(chat.review_ids).length && (k.kieu === "khong" || k.kieu === "chua_hieu" || (k.kieu === "sua" && k.sot.length > 0))) {
      const m = await hoiMoHinh(cau, { mau, vai_tro: cu.vai_tro, coBang }, cu.v, getIdToken);
      if ((chatActions.getActiveChat()?._id ?? null) !== chatId || banCuaDich(userId, dich) === null) return false;
      // Mô hình nói không phải câu sửa: chỉ đi như chat thường khi code cũng chỉ đoán
      if (m?.kieu === "khong") { if (k.kieu === "chua_hieu" && k.yeu) return false; }
      else if (m && (k.kieu !== "khong" || m.kieu === "sua" || m.kieu === "hoi") && hopVoi(k, m)) k = m;
    }
    if (k.kieu === "khong" || k.kieu === "tu_choi") return false;
    if (k.kieu === "nhac_bam") { setInput(""); setChoSua({ ...truoc!, nhac: true }); return true; }
    if (k.kieu === "hoan_tac") { setInput(""); moHoanTac(chatId); return true; }
    if (k.kieu !== "sua" && k.kieu !== "hoi") {
      // Đoạn chat có hợp đồng đang rà soát: câu này có thể nói về hợp đồng đó, để đi đường thường
      if (validIds(chat.review_ids).length) return false;
      datCho({ chatId, cau, loi: { chu: k.kieu === "ngoai_o" ? NGOAI_O_CHU : CHUA_HIEU_CHU, gui: true } });
      if (k.kieu === "ngoai_o") setInput(""); else setInput(cau);
      return true;
    }
    setInput("");
    if (ds.length > 1) { datCho({ chatId, cau, chonVanBan: ds }); return true; }
    const luat = k.luat ?? cung?.luat;
    if (k.kieu === "hoi") datCho({ chatId, cau, dich, mau, hoi: { ...k, doi: gopDoi(mau, cu.v, cung?.doi ?? [], k.doi) }, luat, sot: k.sot });
    else datCho({ chatId, cau, dich, mau, doi: gopDoi(mau, cu.v, cung?.doi ?? [], k.doi), luat, sot: k.sot });
    return true;
  }
  function moHoanTac(chatId: string) {
    const l = lanSua[`${userId}:${chatId}`];
    datCho(l && dungHoan(userId, l, homNay()) ? { chatId, cau: "", dich: l.dich, mau: l.mau, hoan: l } : { chatId, cau: "", loi: { chu: KHONG_CO_HOAN, gui: false } });
  }
  const ghiLanSua = (chatId: string, l: LanSua | undefined) => setLanSua((x) => ({ ...x, [`${userId}:${chatId}`]: l }));
  /** Chat chỉ nhận tên ô. */
  const themTin = (chatId: string, tin: ReturnType<typeof tinSua>, truoc?: (ms: Message[]) => DraftPlan<Message>, traLai = false) =>
    doiThe(chatId, (ms) => { const p = truoc?.(ms) ?? { messages: ms }; return { ...p, messages: [...p.messages, ...(tin as Message[])] }; }, traLai);
  /** Sửa bằng lời hay hoàn tác vừa thêm một phiên bản: ghi cả giờ sửa. */
  const themTinBan = (chatId: string, id: string, tin: ReturnType<typeof tinSua>) => themTin(chatId, tin, (ms) => ({ messages: ghiSua(ms, id) }), true);
  /** Chỉ gọi từ nút [Đồng ý] của bảng. */
  async function dongYSua(c: ChoSua, doi: Doi[], bang: Bang, mo: boolean) {
    const { dich, mau } = c, cu = dich && banCuaDich(userId, dich);
    if (!dich || !mau || !cu || sendingRef.current) return;
    sendingRef.current = true; setSending(true);
    try {
      const ten = doi.map((d) => tenO(mau, d.id)), nguon = Object.fromEntries(Object.entries(cu.nguon).filter(([k]) => cu.v[k] === bang.moi[k]));
      if (dich.la === "the") {
        if (!(await themTin(c.chatId, tinSua(ten, {})))) return;
        if (!apVaoThe(userId, dich.id, cu.v, bang.moi)) { chatActions.setError("Chưa đổi được trên thẻ. Bạn sửa thẳng trên thẻ giúp mình nhé."); return; }
        ghiLanSua(c.chatId, { dich, mau, truoc: cu.v, sau: bang.moi, nguon: cu.nguon });
      } else if (mo) {
        catBan(userId, dich.id, { v: bang.moi, nguon, vai_tro: cu.vai_tro, tu_ban: cu.so });
        if (!(await themTin(c.chatId, tinSua(ten, { mo: true }), (ms) => reopenCard(ms, dich.id, daNhapThe)))) { xoaBan(userId, dich.id); return; }
        ghiLanSua(c.chatId, undefined);
        setKhung(null);
        requestAnimationFrame(() => { toiThe(dich.id); document.getElementById(`draft-${dich.id}`)?.focus({ preventScroll: true }); });
      } else {
        const so = taoBan(userId, dich, mau, { v: bang.moi, nguon, vai_tro: cu.vai_tro });
        if (so === null) { chatActions.setError("Trình duyệt không còn chỗ để giữ văn bản. Bạn đóng bớt thẻ trình duyệt rồi thử lại nhé."); return; }
        if (!(await themTinBan(c.chatId, dich.id, tinSua(ten, { so })))) { goBan(userId, dich.id, so); return; }
        ghiLanSua(c.chatId, { dich, mau, truoc: cu.v, sau: bang.moi, nguon: cu.nguon, so_truoc: cu.so, so_sau: so });
        if (vanBanMo?.id === dich.id) moVanBan(c.chatId, dich.id);
        void tuTai(dich.id);
      }
      dongCho(c);
    } finally { sendingRef.current = false; setSending(false); }
  }
  async function dongYHoan(c: ChoSua, l: LanSua, bang: Bang) {
    if (sendingRef.current) return;
    sendingRef.current = true; setSending(true);
    try {
      const ten = bang.dong.filter((d) => d.cu !== d.moi).map((d) => d.ten);
      if (l.dich.la === "the") {
        if (!(await themTin(c.chatId, tinSua(ten, { hoan: true })))) return;
        if (!hoanThe(userId, l, bang.moi)) { chatActions.setError("Chưa hoàn tác được trên thẻ. Bạn sửa thẳng trên thẻ giúp mình nhé."); return; }
      } else {
        const so = hoanVanBan(userId, l);
        if (so === null) { chatActions.setError("Chưa hoàn tác được, bạn thử lại nhé."); return; }
        if (!(await themTinBan(c.chatId, l.dich.id, tinSua(ten, { hoan: true, so })))) { goBan(userId, l.dich.id, so); return; }
        if (vanBanMo?.id === l.dich.id) moVanBan(c.chatId, l.dich.id);
        void tuTai(l.dich.id);
      }
      ghiLanSua(c.chatId, undefined);
      setChoSua(null);
    } finally { sendingRef.current = false; setSending(false); }
  }

  // ── Hộp hỏi khi tin nhắn có thông tin nhận dạng ─────────────────────────────
  function guiSauKhiHoi(boQua: boolean) {
    const c = chanTin;
    if (!c || sendingRef.current) return;
    if (boQua) boChan(userId, c.kq.rieng);
    else if (c.chatId) themKhay(userId, c.chatId, [], c.kq.bang);
    void onSend(undefined, c.plain ? c.cau : undefined, c.plain, undefined, boQua ? c.cau : c.kq.chu, c.raSoat);
  }
  async function dienTuTin() {
    const c = chanTin, ms = activeChat?.messages ?? [];
    if (!c?.chatId || sendingRef.current) return;
    themKhay(userId, c.chatId, c.kq.rieng);
    setChanTin(null);
    setInput("");
    const mo = openCard(ms);
    if (mo) { toiThe(mo.id); document.getElementById(`draft-${mo.id}`)?.focus({ preventScroll: true }); return; }
    const f = vanBanMo ?? ms.filter((m) => m.kind === "draft_file").at(-1)?.draft_file;
    if (f) await suaVanBan(c.chatId, f.id, docVanBan(userId, f.id)?.ban.at(-1)?.so ?? null, true);
  }
  function suaLaiTin() {
    setChanTin(null);
    inputRef.current?.focus();
  }
  /** Đoạn chat có thẻ hoặc văn bản: nhắc một lần cho mỗi thẻ trước khi ghi âm. */
  function batGhiAm() {
    const ms = activeChat?.messages ?? [], the = soanDuoc && coTheHayVanBan(ms) ? openCard(ms)?.id ?? ms.filter((m) => m.draft_file).at(-1)!.draft_file!.id : null;
    if (the && !daNhacMic(userId, the)) { setNhacMic(the); return; }
    void startRecording();
  }

  // ── Rà soát trong chat ──────────────────────────────────────────────────────
  // Kéo thả tệp vào bất kỳ đâu trong khung chat. Thả trượt ra ngoài (thanh bên…) thì trình duyệt mặc định mở
  // luôn tệp và rời trang → chặn ở cấp window.
  useEffect(() => {
    if (!REVIEW_IN_CHAT) return;
    const block = (e: DragEvent) => { if (e.dataTransfer?.types.includes("Files")) e.preventDefault(); };
    window.addEventListener("dragover", block);
    window.addEventListener("drop", block);
    return () => { window.removeEventListener("dragover", block); window.removeEventListener("drop", block); };
  }, []);
  const hasFiles = (e: React.DragEvent) => e.dataTransfer.types.includes("Files");
  const dropHandlers = REVIEW_IN_CHAT ? {
    onDragEnter: (e: React.DragEvent) => { if (!hasFiles(e)) return; e.preventDefault(); dragDepth.current += 1; setDragOver(true); },
    onDragOver: (e: React.DragEvent) => { if (!hasFiles(e)) return; e.preventDefault(); e.dataTransfer.dropEffect = "copy"; },
    onDragLeave: (e: React.DragEvent) => {
      if (!hasFiles(e)) return;
      dragDepth.current = Math.max(0, dragDepth.current - 1);
      if (dragDepth.current === 0) setDragOver(false);
    },
    onDrop: (e: React.DragEvent) => {
      if (!hasFiles(e)) return;
      e.preventDefault();
      dragDepth.current = 0;
      setDragOver(false);
      if (needLogin) { chatActions.setError("Đăng nhập (nút ở góc trên) để gửi tệp."); return; }
      pickAttachment(e.dataTransfer.files?.[0]);
    },
  } : {};

  function pickAttachment(f: File | undefined | null) {
    if (!f) return;
    if (!/\.(pdf|docx|txt|md)$/i.test(f.name)) { chatActions.setError("Chỉ nhận tệp .pdf, .docx, .txt, .md"); return; }
    if (f.size > REVIEW_MAX_BYTES) { chatActions.setError("Tệp lớn hơn 15MB"); return; }
    chatActions.setError(null);
    setOffer(null);
    setAttached(f);
    setTepNha(null); setTepLa(null); setKhongSua(null); setViecTep(null);
    // Chỉ đọc trong trình duyệt. File không phải do VNLaw tạo thì hỏi khi máy chủ được phép đọc file, còn không thì đi như trước
    const viec: NonNullable<typeof nhanTep.current> = { f, xong: Promise.resolve(null) };
    if (DRAFTING && /\.docx$/i.test(f.name)) viec.xong = docTep(f).catch((e) => { viec.hong = e instanceof LoiTep && e.ma === "bi_sua"; return null; });
    nhanTep.current = viec;
    void viec.xong.then((tep) => {
      if (nhanTep.current !== viec) return;
      if (tep) setTepNha((c) => c ?? { f, tep }); else setTepLa((c) => c ?? { f, hong: !!viec.hong });
    });
    inputRef.current?.focus();
  }
  function boTep() { nhanTep.current = null; setTepNha(null); setTepLa(null); setKhongSua(null); setViecTep(null); setAttached(null); }

  /**
   * Tin nhắn có tài liệu (tệp đính kèm, chữ dán dài là hợp đồng, hoặc một link) → đề nghị rà soát
   * thay vì gửi như câu hỏi. Trả true nếu đã xử lý. Nhận diện chạy trong trình duyệt, không gửi gì đi.
   */
  async function routeToReview(message: string, chon: boolean | "hoi_dap" = false): Promise<boolean> {
    if (REVIEW_CHAT_INTAKE) return routeToIntake(message, chon);
    if (attached) {
      const f = attached;
      const det = /\.(txt|md)$/i.test(f.name) ? detectContract(await f.text()) : null;
      boTep();
      if (chon === true || wantsReview(message)) { void startReview({ type: "file", file: f }, message); return true; }
      setOffer({ source: { type: "file", file: f }, question: message, raw: message, det });
      setInput("");
      return true;
    }
    if (message.length >= PASTE_MIN_CHARS) {
      const det = detectContract(message);
      if (!det.hopDong) return false;                       // văn bản dài nhưng không phải hợp đồng → chat thường
      setOffer({ source: { type: "text", text: message }, question: "", raw: message, det });
      setInput("");
      return true;
    }
    const u = singleUrl(message);
    if (u) {
      if (wantsReview(u.rest)) { void startReview({ type: "url", url: u.url }, u.rest); return true; }
      setOffer({ source: { type: "url", url: u.url }, question: u.rest, raw: message, det: null });
      setInput("");
      return true;
    }
    return false;
  }

  /** Bước 4d: tệp đính kèm, chữ dán dài hoặc một link → gửi /review/intake; trả true nếu đã xử lý. */
  function routeToIntake(message: string, chon: boolean | "hoi_dap"): boolean {
    let source: ReviewSource | null = null;
    let question = message;
    if (attached) { source = { type: "file", file: attached }; boTep(); }
    else if (message.length >= PASTE_MIN_CHARS) { source = { type: "text", text: message }; question = ""; }
    else {
      const u = singleUrl(message);
      if (u) { source = { type: "url", url: u.url }; question = u.rest; }
    }
    if (!source) return false;
    setInput("");
    void runIntake(source, question, message, chon);
    return true;
  }

  /**
   * Gửi tài liệu tới backend để nhận diện (không rà soát, không tra cứu). Kết quả là thẻ trong tin nhắn của bot, lưu
   * cùng cuộc trò chuyện. Toàn văn không lưu trong chat; câu hỏi kèm theo lưu bản đã che.
   */
  async function runIntake(source: ReviewSource, question: string, raw: string, chon: boolean | "hoi_dap" = false) {
    const chiHoi = chon === "hoi_dap";
    if (sendingRef.current) return;
    sendingRef.current = true;
    setSending(true);
    let chat = activeChat;
    try {
      if (!chat) chat = await chatActions.createChat();
    } catch (err) {
      chatActions.setError(`Không tạo được cuộc trò chuyện: ${String(err)}`);
      setSending(false); sendingRef.current = false;
      return;
    }
    const chatId = chat._id;
    const base = chat.messages;
    const attachment: Message["attachment"] =
      source.type === "file" ? { type: "file", name: source.file.name, size: source.file.size }
      : source.type === "url" ? { type: "url", url: source.url }
      : { type: "text", chars: source.text.length };
    const firstTurn = !base.some((m) => m.role === "user");
    const name = source.type === "file" ? source.file.name : source.type === "url" ? "văn bản từ link" : "văn bản dán vào";
    let msgs: Message[] = [...base, { role: "user", content: "", attachment }];
    let follow: { card: IntakeCard; idx: number } | null = null;
    let plainResend = false;
    const chu = chuPhien();
    try {
      await patchChat(chatId, {
        messages: msgs,
        ...(firstTurn && (!chat.title_source || chat.title_source === "auto")
          ? { title: `Tài liệu: ${name.length > 40 ? `${name.slice(0, 40)}…` : name}`, title_source: "auto" as const } : {}),
      });
      setPendingChatId(chatId);
      setPendingStatus("Đang đọc văn bản…");
      const fd = new FormData();
      if (source.type === "file") fd.append("file", source.file);
      if (source.type === "url") fd.append("url", source.url);
      if (source.type === "text") fd.append("text", source.text);
      if (question) fd.append("cau_hoi", question);
      const token = await getIdToken();
      const res = await fetch("/api/review/intake", { method: "POST", body: fd, headers: token ? { Authorization: `Bearer ${token}` } : {} });
      const data = (await res.json().catch(() => ({}))) as IntakeResponse & { detail?: unknown };
      if (!res.ok) {
        const msg = typeof data.detail === "string" ? data.detail : "Không đọc được văn bản, vui lòng thử lại.";
        await patchChat(chatId, { messages: [...msgs, { role: "assistant", content: `⚠️ ${msg}` }] });
        return;
      }
      if (data.hanh_dong === "tin_nhan") {                   // chữ ngắn hơn ngưỡng: tin nhắn thường
        await patchChat(chatId, { messages: base });
        plainResend = true;
        return;
      }
      const anhXa = data.anh_xa ?? {};
      if (data.intake_id && chu === chuPhien()) saveMapping(data.intake_id, anhXa);
      const masked = question ? maskWith(question, anhXa) : "";
      const the = toCard(data, masked, Date.now());
      if (!the) throw new Error("intake");
      const card = chon === true ? daBamRaSoat(the) : the;
      // Không phải hợp đồng: lượt chat kế tiếp dùng tài liệu làm ngữ cảnh. Có câu hỏi kèm → hỏi luôn (tách thành lượt
      // riêng để câu hỏi không lặp trong tin nhắn tài liệu)
      if (card.hanh_dong === "hoi_dap") card.cho_cau_hoi = true;
      else if (masked) msgs = [...base, { role: "user", content: masked, attachment }];
      msgs = [...msgs, { role: "assistant", kind: "intake", intake: card, content: cardText(card) }];
      await patchChat(chatId, { messages: msgs });
      if (chiHoi || card.da_bam_truoc || card.hanh_dong === "chay_luon" || (card.hanh_dong === "hoi_dap" && masked)) follow = { card, idx: msgs.length - 1 };
    } catch {
      await patchChat(chatId, { messages: [...msgs, { role: "assistant", content: "⚠️ Mất kết nối khi đọc văn bản, vui lòng thử lại." }] })
        .catch(() => {});
    } finally {
      setPendingChatId(null); setPendingStatus(null);
      setSending(false);
      sendingRef.current = false;
    }
    if (plainResend) { void onSend(undefined, raw, true); return; }
    if (chiHoi && follow && follow.card.hanh_dong !== "hoi_dap") void onIntake(follow.idx, { kind: "hoi_dap" }, chatId);      // đã chọn ở hộp trước đó
    else if (follow?.card.da_bam_truoc || follow?.card.hanh_dong === "chay_luon") void onIntake(follow.idx, { kind: "ra_soat" }, chatId);
    else if (follow?.card.cau_hoi) void onSend(undefined, follow.card.cau_hoi, true);
  }

  /** Người dùng bấm trên thẻ tài liệu (bước 4d). Bấm xong khoá thẻ, lưu lựa chọn cùng cuộc trò chuyện. */
  async function onIntake(msgIdx: number, ev: IntakeEvent, chatIdArg?: string) {
    if (sendingRef.current) return;
    const chat = chatIdArg ? chatActions.getChat(chatIdArg) : activeChat;
    const card = chat?.messages[msgIdx]?.intake;
    if (!chat || !card) return;
    if (intakeExpired(card, Date.now())) { chatActions.setError(INTAKE_EXPIRED); return; }
    const setCard = async (c: IntakeCard) => {
      const cur = chatActions.getChat(chat._id)?.messages ?? chat.messages;
      await patchChat(chat._id, { messages: cur.map((m, i) => (i === msgIdx ? { ...m, intake: c, content: cardText(c) } : m)) });
    };
    if (ev.kind === "doi_loai") { await setCard({ ...card, doi_loai: true }); return; }
    if (ev.kind === "hoi_dap") {
      await setCard({ ...card, chon: { kieu: "hoi_dap" }, cho_cau_hoi: true });
      if (card.cau_hoi) void onSend(undefined, card.cau_hoi, true);
      else inputRef.current?.focus();
      return;
    }
    if (ev.loai) {
      const next = afterTypeChoice(card, ev.loai, ev.ten_loai ?? "");
      if (next !== "ra_soat") { await setCard(next); return; }       // loại chưa hỗ trợ: thẻ báo, không rà soát
    }
    sendingRef.current = true;
    setSending(true);
    try {
      await setCard({ ...card, chon: { kieu: "ra_soat", ...(ev.loai ? { loai: ev.loai } : {}), ...(ev.ten_loai ? { ten_loai: ev.ten_loai } : {}) } });
      setPendingChatId(chat._id);
      setPendingStatus("Đang đọc các bên trong hợp đồng…");
      const fd = new FormData();
      fd.append("intake_id", card.intake_id);
      if (ev.loai) fd.append("contract_type", ev.loai);
      if (ev.ten_loai) fd.append("ten_loai", ev.ten_loai);
      const token = await getIdToken();
      const res = await fetch("/api/review/prepare", { method: "POST", body: fd, headers: token ? { Authorization: `Bearer ${token}` } : {} });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        await setCard({ ...card, chon: null });
        chatActions.setError(typeof data.detail === "string" ? data.detail : "Không đọc được văn bản, vui lòng thử lại.");
        return;
      }
      // Bản scan (bước 4b): có vùng viết tay cần xác nhận, máy chủ trả bảng ánh xạ của bản nháp mới
      setChatPrep({ chatId: chat._id, msgIdx, prep: { ...(data as PrepareCoVung), anh_xa: anhXaTuIntake(data, loadMapping(card.intake_id)) } });
    } catch {
      await setCard({ ...card, chon: null }).catch(() => {});
      chatActions.setError("Mất kết nối khi đọc văn bản, vui lòng thử lại.");
    } finally {
      setPendingChatId(null); setPendingStatus(null);
      setSending(false);
      sendingRef.current = false;
    }
  }

  /** Huỷ ở thẻ chọn bên → mở khoá thẻ tài liệu để chọn lại. */
  async function cancelChatPrep() {
    const cp = chatPrep;
    setChatPrep(null);
    if (!cp) return;
    if (cp.vanBan) { document.getElementById(maTheFile(cp.vanBan))?.focus(); return; }
    const chat = chatActions.getChat(cp.chatId);
    const card = chat?.messages[cp.msgIdx]?.intake;
    if (chat && card) {
      await patchChat(chat._id, { messages: chat.messages.map((m, i) => (i === cp.msgIdx ? { ...m, intake: { ...card, chon: null } } : m)) })
        .catch(() => {});
    }
  }

  /** Rà soát v2 từ bản nháp (đã chọn bên); kết quả đã che, trình duyệt giữ bảng ánh xạ theo mã lần rà soát. */
  async function runChatAnalyze(c: PrepareChoice) {
    const cp = chatPrep;
    if (!cp || sendingRef.current) return;
    sendingRef.current = true;
    setSending(true);
    setChatPrep(null);
    const chat = chatActions.getChat(cp.chatId);
    if (!chat) { setSending(false); sendingRef.current = false; return; }
    const map = cp.prep.anh_xa, chu = chuPhien();
    setReviewing({ chatId: chat._id, stage: "analyze" });
    let result: Record<string, unknown> | null = null;
    let errMsg: string | null = null;
    try {
      const fd = new FormData();
      fd.append("draft_id", cp.prep.draft_id);
      fd.append("party", c.party);
      fd.append("contract_type", c.contract_type);
      if (c.contract_type === "khac" && c.ten_loai.trim()) fd.append("ten_loai", c.ten_loai.trim());
      if (c.signed_on) fd.append("signed_on", c.signed_on);
      if (c.tinh_trang) fd.append("tinh_trang", c.tinh_trang);
      fd.append("save", "true");
      const token = await getIdToken();
      const res = await fetch("/api/review", { method: "POST", body: fd, headers: token ? { Authorization: `Bearer ${token}` } : {} });
      await readSSE(res, (ev) => {
        if (ev.type === "status") setReviewing({ chatId: chat._id, stage: String(ev.stage) });
        else if (ev.type === "result") result = ev;
        else if (ev.type === "error") errMsg = String(ev.message);
      });
    } catch {
      errMsg = "Mất kết nối khi rà soát, vui lòng thử lại.";
    }
    const got = result as Record<string, unknown> | null;
    const msgs = chatActions.getChat(chat._id)?.messages ?? chat.messages;
    try {
      if (got && got.trang_thai === "chua_ho_tro") {
        await patchChat(chat._id, { messages: [...msgs, { role: "assistant", content: String(got.thong_bao ?? "") }] });
      } else if (got) {
        const review = summarizeResult(got, reviewLabel);           // bản đã che; hiển thị thay nhãn ở trình duyệt
        const hid = typeof got.history_id === "string" ? got.history_id : null;
        if (hid && chu === chuPhien()) saveMapping(hid, map);
        await patchChat(chat._id, {
          messages: [...msgs, { role: "assistant", kind: "review_result", review, content: summaryText(review) }],
          ...(hid ? { review_ids: nextReviewIds(chat.review_ids, [hid]) } : {}),
        });
        setAnswers((n) => n + 1);
      } else {
        await patchChat(chat._id, {
          messages: [...msgs, { role: "assistant", content: `⚠️ ${errMsg ?? "Không nhận được kết quả rà soát, vui lòng thử lại."}` }],
        });
      }
    } finally {
      setReviewing(null);
      setSending(false);
      sendingRef.current = false;
    }
  }

  /** Nhãn căn cứ trong thẻ kết quả rà soát. */
  function reviewLabel(p: { source?: string; url?: string; mapc?: string; ten?: string; vbqppl?: string }): string {
    if (p.source === "web" || p.source === "web_realtime") {   // bài viết web không phải văn bản luật
      let host = "";
      try { host = p.url ? new URL(p.url).hostname.replace(/^www\./, "") : ""; } catch { /* url hỏng */ }
      return `bài viết web${host ? ` (${host})` : ""}`;
    }
    return citationOf({ mapc: p.mapc ?? "", ten: p.ten ?? "", noidung: "", vbqppl: p.vbqppl, source: p.source }).label;
  }

  /** Gọi /review/analyze (v1) có sẵn; tiến trình và kết quả hiện thành tin nhắn trong chat. */
  async function startReview(source: ReviewSource, question: string) {
    if (sendingRef.current) return;
    const chu = chuPhien();
    sendingRef.current = true;
    setSending(true);
    setOffer(null);
    let chat = activeChat;
    try {
      if (!chat) chat = await chatActions.createChat();
    } catch (err) {
      chatActions.setError(`Không tạo được cuộc trò chuyện: ${String(err)}`);
      setSending(false); sendingRef.current = false;
      return;
    }
    const chatId = chat._id;
    const attachment: Message["attachment"] =
      source.type === "file" ? { type: "file", name: source.file.name, size: source.file.size }
      : source.type === "url" ? { type: "url", url: source.url }
      : { type: "text", chars: source.text.length };
    // Không lưu toàn văn hợp đồng vào lịch sử chat: chỉ mô tả tài liệu + câu người dùng gõ
    const nextMessages: Message[] = [...chat.messages, { role: "user", content: question || "Rà soát hợp đồng này giúp tôi.", attachment }];
    try {
      await patchChat(chatId, { messages: nextMessages });
    } catch (err) {
      chatActions.setError(`Không lưu được tin nhắn: ${String(err)}`);
      setSending(false); sendingRef.current = false;
      return;
    }
    setReviewing({ chatId, stage: source.type === "text" ? "analyze" : "extract" });
    let result: Record<string, unknown> | null = null;
    let errMsg: string | null = null;
    try {
      const fd = new FormData();
      if (source.type === "file") fd.append("file", source.file);
      if (source.type === "url") fd.append("url", source.url);
      if (source.type === "text") fd.append("text", source.text);
      fd.append("save", "true");                       // lưu lịch sử rà soát để mở "Xem đầy đủ"
      if (userId) fd.append("user_id", userId);
      const token = await getIdToken();
      const res = await fetch("/api/review", { method: "POST", body: fd, headers: token ? { Authorization: `Bearer ${token}` } : {} });
      await readSSE(res, (ev) => {
        if (ev.type === "status") setReviewing({ chatId, stage: String(ev.stage) });
        else if (ev.type === "result") result = ev;
        else if (ev.type === "error") errMsg = String(ev.message);
      });
    } catch {
      errMsg = "Mất kết nối khi rà soát, vui lòng thử lại.";
    }
    let got = result as Record<string, unknown> | null;
    const firstTurn = nextMessages.filter((m) => m.role === "user").length === 1;
    // Bước 4c (backend bật DOC_REVIEW_CHAT_CONTEXT): kết quả kèm bảng ánh xạ → giữ bảng ở trình duyệt, che lại bản
    // tóm tắt trước khi lưu vào chat, gắn mã lần rà soát vào cuộc trò chuyện để hỏi tiếp
    let attachId: string | null = null;
    if (got && got.anh_xa && typeof got.history_id === "string") {
      const { anh_xa, ...rest } = got as Record<string, unknown> & { anh_xa: AnhXa };
      if (chu === chuPhien()) saveMapping(got.history_id, anh_xa);
      got = mapStrings(rest, (s) => maskWith(s, anh_xa));
      attachId = got.history_id as string;
    }
    try {
      if (got) {
        const review = summarizeResult(got, (p) => {
          if (p.source === "web" || p.source === "web_realtime") {   // bài viết web không phải văn bản luật
            let host = "";
            try { host = p.url ? new URL(p.url).hostname.replace(/^www\./, "") : ""; } catch { /* url hỏng */ }
            return `bài viết web${host ? ` (${host})` : ""}`;
          }
          return citationOf({ mapc: p.mapc ?? "", ten: p.ten ?? "", noidung: "", vbqppl: p.vbqppl, source: p.source }).label;
        });
        const name = review.tieu_de || review.loai_van_ban;
        await patchChat(chatId, {
          messages: [...nextMessages, { role: "assistant", kind: "review_result", review, content: summaryText(review) }],
          ...(attachId ? { review_ids: nextReviewIds(chat.review_ids, [attachId]) } : {}),
          ...(firstTurn && name && (!chat.title_source || chat.title_source === "auto")
            ? { title: `Rà soát: ${name.length > 40 ? `${name.slice(0, 40)}…` : name}`, title_source: "auto" as const } : {}),
        });
        setAnswers((n) => n + 1);
      } else {
        await patchChat(chatId, {
          messages: [...nextMessages, { role: "assistant", content: `⚠️ ${errMsg ?? "Không nhận được kết quả rà soát, vui lòng thử lại."}` }],
        });
      }
    } finally {
      setReviewing(null);
      setSending(false);
      sendingRef.current = false;
    }
  }

  const sendVoice = async () => {
    if (!audioBlob) return;
    setSending(true);
    const formData = new FormData();
    formData.append("file", audioBlob, "audio.webm");
    try {
      const token = await getIdToken();
      const res  = await fetch("/api/stt", {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: formData,
      });
      const data = await res.json() as { text: string };
      if (data.text) { setInput(data.text); clearBlob(); }
    } catch (err) {
      console.error("[STT]", err);
    } finally {
      setSending(false); clearBlob();
    }
  };

  const filtered      = chats.filter((c) => (c.title ?? "").toLowerCase().includes(search.toLowerCase()));
  const pinnedChats   = filtered.filter((c) => c.pinned);
  const unpinnedChats = filtered.filter((c) => !c.pinned);

  // ── Portal-based ChatMenu ────────────────────────────────────────────────────
  // Renders into document.body so it is never clipped by overflow:hidden parents.
  function ChatMenuPortal({ chat }: { chat: Chat }) {
    if (openMenuChatId !== chat._id || !menuAnchor) return null;

    const menuContent = (
      <div
        ref={menuRef}
        style={{
          position: "fixed",
          top: menuAnchor.top,
          left: menuAnchor.left,
          width: 200,
          borderRadius: 10,
          padding: 4,
          background: "var(--bg-surface)",
          border: "1px solid var(--border)",
          boxShadow: "0 8px 24px rgba(14, 19, 27, 0.16)",
          zIndex: 9000,
        }}
      >
        {/* Đổi tên */}
        <button
          className="w-full rounded-lg px-3 py-2 text-left text-sm"
          style={{ color: "var(--text-primary)" }}
          onPointerDown={(e) => e.stopPropagation()}
          onClick={(e) => {
            e.stopPropagation();
            setRenameChatId(chat._id);
            setRenameValue(chat.title ?? "");
            setOpenMenuChatId(null);
            setMenuAnchor(null);
          }}
          onMouseEnter={(e) => (e.currentTarget.style.background = "var(--bg-hover)")}
          onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}
        >
          <div className="flex items-center gap-2"><Pencil size={16} />Đổi tên</div>
        </button>

        {/* Ghim / Bỏ ghim */}
        <button
          className="w-full rounded-lg px-3 py-2 text-left text-sm"
          style={{ color: "var(--text-primary)" }}
          onPointerDown={(e) => e.stopPropagation()}
          onClick={async (e) => {
            e.stopPropagation();
            await patchChat(chat._id, { pinned: !chat.pinned });
            setOpenMenuChatId(null);
            setMenuAnchor(null);
          }}
          onMouseEnter={(e) => (e.currentTarget.style.background = "var(--bg-hover)")}
          onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}
        >
          <div className="flex items-center gap-2"><Pin size={16} />Ghim / Bỏ ghim</div>
        </button>

        {/* Xóa */}
        <button
          className="w-full rounded-lg px-3 py-2 text-left text-sm"
          style={{ color: "var(--danger-text)", background: "transparent" }}
          onPointerDown={(e) => e.stopPropagation()}
          onClick={async (e) => {
            e.stopPropagation();
            setOpenMenuChatId(null);
            setMenuAnchor(null);
            await yeuCauXoa(chat);
          }}
          onMouseEnter={(e) => (e.currentTarget.style.background = "var(--danger-bg)")}
          onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}
        >
          <div className="flex items-center gap-2"><Trash2 size={16} />Xóa</div>
        </button>
      </div>
    );

    if (typeof document === "undefined") return null;
    return createPortal(menuContent, document.body);
  }

  function ChatItem({ chat }: { chat: Chat }) {
    const active = activeId === chat._id;
    const menuOpen = openMenuChatId === chat._id;
    return (
      <div
        className={`group relative flex h-9 items-center rounded-md transition-colors ${active ? "" : "hover:bg-[var(--bg-hover)]"}`}
        style={active ? { background: "var(--bg-surface)", boxShadow: "var(--shadow-sm)" } : undefined}
      >
        <button
          onClick={() => { chatActions.setActiveChat(chat._id); setMobileSidebarOpen(false); }}
          aria-current={active ? "page" : undefined}
          className="h-full min-w-0 flex-1 truncate rounded-md pl-2.5 pr-1 text-left text-sm"
          style={{ color: active ? "var(--text-primary)" : "var(--text-secondary)", fontWeight: active ? 500 : 400 }}
        >
          {chat.title ?? "Cuộc trò chuyện mới"}
        </button>

        {/* Nút "…" — tính vị trí để menu (portal) không bị cắt bởi overflow */}
        <button
          aria-label={`Tuỳ chọn cho “${chat.title ?? "đoạn chat"}”`}
          aria-expanded={menuOpen}
          onPointerDown={(e) => {
            e.stopPropagation();
            // Đánh dấu cử chỉ mở menu để handler click-ra-ngoài bỏ qua
            openingRef.current = true;
          }}
          onClick={(e) => {
            e.stopPropagation();
            if (menuOpen) {
              setOpenMenuChatId(null);
              setMenuAnchor(null);
              openingRef.current = false;
              return;
            }
            const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
            const MENU_WIDTH = 200;
            let left = rect.right - MENU_WIDTH;
            if (left < 8) left = 8;
            if (left + MENU_WIDTH > window.innerWidth - 8) left = window.innerWidth - MENU_WIDTH - 8;
            setMenuAnchor({ top: rect.bottom + 4, left });
            setOpenMenuChatId(chat._id);
          }}
          className={`mr-1 flex h-7 w-7 shrink-0 items-center justify-center rounded transition-opacity hover:bg-[var(--bg-hover)] focus-visible:opacity-100 ${
            menuOpen || active ? "opacity-100" : "opacity-100 md:opacity-0 md:group-hover:opacity-100"}`}
          style={{ color: "var(--text-muted)" }}
        >
          <MoreHorizontal size={16} />
        </button>

        <ChatMenuPortal chat={chat} />
      </div>
    );
  }

  const BrandMark = ({ size = 32 }: { size?: number }) => (
    <Image src="/mascot-mark.svg" alt="" width={size} height={size} unoptimized className="shrink-0" />
  );

  const sectionLabel = (text: string) => (
    <div className="px-2.5 pb-1 pt-4 text-xs font-medium first:pt-1" style={{ color: "var(--text-muted)" }}>{text}</div>
  );

  const sidebarAccount = (compact = false) => authUser && (
    <AuthButton key={authUser.uid} profile={(logout) =>
      <SidebarAccount user={authUser} compact={compact} logout={logout}
        office={OFFICE_3D ? (activeChat ? `/office?chat=${encodeURIComponent(activeChat._id)}` : "/office?live=1") : undefined} />
    } />
  );

  const renderSidebarPanel = (mobile: boolean) => (
    <div className="flex h-full w-full min-w-0 flex-col">
      {/* Thương hiệu + đóng/thu gọn — cùng một hàng với header bên phải (h-14) */}
      <div className="flex h-14 shrink-0 items-center justify-between gap-2 pl-3 pr-2">
        <div className="flex min-w-0 items-center gap-2.5">
          <BrandMark />
          <span className="truncate text-[15px] font-semibold tracking-tight" style={{ color: "var(--text-primary)" }}>
            Chatbot VNLaw
          </span>
        </div>
        <SidebarIconButton
          label={mobile ? "Đóng danh sách đoạn chat" : "Thu gọn thanh bên"}
          onClick={() => (mobile ? setMobileSidebarOpen(false) : setSidebarOpen(false))}
        >
          {mobile ? <X size={18} /> : <PanelLeftClose size={18} />}
        </SidebarIconButton>
      </div>

      <div className="shrink-0 space-y-1 px-2 pb-2">
        <button
          onClick={() => { createChat(); setMobileSidebarOpen(false); }}
          className="flex h-9 w-full items-center gap-2.5 rounded-md px-2.5 text-sm font-medium transition-colors hover:bg-[var(--bg-hover)]"
          style={{ color: "var(--text-primary)" }}
        >
          <SquarePen size={17} aria-hidden />Đoạn chat mới
        </button>
        {(soanDuoc || coVanBan) && (
          <Link href="/documents" className="flex h-9 w-full items-center gap-2.5 rounded-md px-2.5 text-sm font-medium transition-colors hover:bg-[var(--bg-hover)]" style={{ color: "var(--text-primary)" }}>
            <History size={17} aria-hidden />Lịch sử soạn thảo
          </Link>
        )}
        <a href="/review" className="flex h-9 w-full items-center gap-2.5 rounded-md px-2.5 text-sm font-medium transition-colors hover:bg-[var(--bg-hover)]" style={{ color: "var(--text-primary)" }}>
          <FileSearch size={17} aria-hidden />Trang rà soát
        </a>
        <label
          className="flex h-9 items-center gap-2.5 rounded-md px-2.5 transition-shadow focus-within:shadow-[var(--focus-ring)]"
          style={{ background: "var(--bg-surface)", border: "1px solid var(--border)" }}
        >
          <Search size={16} aria-hidden style={{ color: "var(--text-muted)" }} />
          <input
            ref={searchRef}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Tìm đoạn chat"
            aria-label="Tìm đoạn chat"
            className="min-w-0 flex-1 bg-transparent text-sm outline-none placeholder:text-[var(--text-muted)]"
            style={{ color: "var(--text-primary)", boxShadow: "none" }}
          />
          {search && (
            <button type="button" onClick={() => setSearch("")} aria-label="Xoá từ khoá tìm kiếm"
              className="rounded p-0.5 hover:bg-[var(--bg-hover)]" style={{ color: "var(--text-muted)" }}>
              <X size={14} />
            </button>
          )}
        </label>
      </div>

      {error && (
        <div className="mx-2 mb-2 rounded-md px-3 py-2 text-xs"
          style={{ background: "var(--danger-bg)", border: "1px solid var(--danger-border)", color: "var(--danger-text)" }}>
          {error}
        </div>
      )}

      <nav className="relative min-h-0 flex-1 overflow-y-auto overscroll-contain px-2 pb-3" aria-label="Các đoạn chat">
        {pinnedChats.length > 0 && (
          <>
            {sectionLabel("Đã ghim")}
            <div className="space-y-0.5">{pinnedChats.map((chat) => <ChatItem key={chat._id} chat={chat} />)}</div>
          </>
        )}
        {unpinnedChats.length > 0 && (
          <>
            {sectionLabel("Gần đây")}
            <div className="space-y-0.5">{unpinnedChats.map((chat) => <ChatItem key={chat._id} chat={chat} />)}</div>
          </>
        )}
        {filtered.length === 0 && !search && (
          <LottiePlayer src="/lottie/empty-history.json" width={96} height={61} delay={200} className="ml-2 mt-4" />
        )}
        {filtered.length === 0 && (
          <p className="px-2.5 pt-3 text-[13px] leading-relaxed" style={{ color: "var(--text-muted)" }}>
            {search
              ? `Không có đoạn chat nào khớp “${search}”.`
              : "Chưa có đoạn chat nào. Câu hỏi đầu tiên của bạn sẽ được lưu ở đây."}
          </p>
        )}
      </nav>
      {sidebarAccount()}
    </div>
  );

  return (
    // dvh, không dùng vh: trên iOS nó tính cả phần nằm dưới thanh công cụ, trang cao hơn vùng nhìn thấy và bị cuộn hai lớp
    <div className="h-dvh" style={{ background: "var(--bg-base)", color: "var(--text-primary)" }}>
      <div className="mx-auto flex h-full">

        {/* MOBILE SIDEBAR (ngăn kéo) */}
        {mobileSidebarOpen && (
          <>
            <div
              className="fixed inset-0 z-40 md:hidden"
              style={{ background: "rgba(14, 19, 27, 0.45)" }}
              onClick={() => setMobileSidebarOpen(false)}
              aria-hidden
            />
            <aside
              className="fixed left-0 top-0 z-50 flex h-dvh md:hidden"
              role="dialog" aria-modal="true" aria-label="Danh sách đoạn chat"
              style={{
                width: "min(85vw, 300px)",
                background: "var(--bg-sidebar)",
                borderRight: "1px solid var(--border)",
                boxShadow: "8px 0 24px rgba(14, 19, 27, 0.18)",
                animation: "slideInLeft 0.2s ease-out",
              }}
            >
              {renderSidebarPanel(true)}
            </aside>
          </>
        )}

        {/* DESKTOP SIDEBAR — mở: 272px · thu gọn: thanh icon 60px */}
        <aside
          className="relative hidden h-full shrink-0 overflow-hidden transition-[width] duration-200 ease-out md:flex"
          style={{
            width: sidebarOpen ? SIDEBAR_W : RAIL_W,
            background: "var(--bg-sidebar)",
            borderRight: "1px solid var(--border)",
          }}
          aria-label="Thanh bên"
        >
          {sidebarOpen ? (
            // Bề rộng cố định: khi mở, nội dung được "lộ ra" thay vì bị bóp méo trong lúc chuyển động
            <div className="flex h-full shrink-0" style={{ width: SIDEBAR_W }}>{renderSidebarPanel(false)}</div>
          ) : (
            <div className="flex h-full w-full flex-col items-center gap-1 pt-3">
              <button
                onClick={() => setSidebarOpen(true)}
                title="Mở thanh bên" aria-label="Mở thanh bên"
                className="group relative mb-2 flex h-10 w-10 items-center justify-center rounded-lg transition-colors hover:bg-[var(--bg-hover)]"
              >
                <span className="transition-opacity group-hover:opacity-0 group-focus-visible:opacity-0"><BrandMark /></span>
                <PanelLeftOpen size={18} aria-hidden
                  className="absolute opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100"
                  style={{ color: "var(--text-secondary)" }} />
              </button>
              <SidebarIconButton label="Đoạn chat mới" onClick={createChat}><SquarePen size={18} /></SidebarIconButton>
              <SidebarIconButton
                label="Tìm đoạn chat"
                onClick={() => { setSidebarOpen(true); setTimeout(() => searchRef.current?.focus(), 220); }}
              >
                <Search size={18} />
              </SidebarIconButton>
              {(soanDuoc || coVanBan) && (
                <Link href="/documents" title="Lịch sử soạn thảo" aria-label="Lịch sử soạn thảo" className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md transition-colors hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
                  style={{ color: "var(--text-secondary)" }}><History size={18} aria-hidden /></Link>
              )}
              <a href="/review" title="Trang rà soát" aria-label="Trang rà soát" className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md transition-colors hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
                style={{ color: "var(--text-secondary)" }}><FileSearch size={18} aria-hidden /></a>
              {sidebarAccount(true)}
            </div>
          )}
        </aside>

        {/* MAIN CONTENT */}
        <main className="flex flex-1 flex-col overflow-hidden" style={{ background: "var(--bg-main)", minWidth: 0 }}>
          <div className="flex flex-1 overflow-hidden">
            <div className={`@container relative flex flex-1 flex-col overflow-hidden ${vanBanMo ? "min-w-0 lg:min-w-[22rem]" : "min-w-0"}`} {...dropHandlers}>
              {REVIEW_IN_CHAT && dragOver && (
                <div className="anim-fade pointer-events-none absolute inset-0 z-30 flex items-center justify-center p-6"
                  style={{ background: "color-mix(in srgb, var(--bg-base) 84%, transparent)", backdropFilter: "blur(2px)" }}>
                  <div className="anim-scale-in flex flex-col items-center gap-1.5 rounded-[24px] px-12 py-9 text-center"
                    style={{ border: "1.5px dashed var(--border-strong)", background: "var(--bg-surface)", boxShadow: "var(--shadow-pop)" }}>
                    <LottiePlayer src="/lottie/upload-drop.json" loop width={104} height={86} />
                    <p className="text-[15px] font-medium" style={{ color: "var(--text-primary)" }}>
                      {needLogin ? "Đăng nhập để gửi tệp" : "Thả hợp đồng vào đây để rà soát"}
                    </p>
                    <p className="text-xs" style={{ color: "var(--text-muted)" }}>PDF, DOCX, TXT hoặc MD · tối đa 15MB</p>
                  </div>
                </div>
              )}

              {/* Topbar */}
              <header className="flex h-14 shrink-0 items-center justify-between gap-2 px-3 md:px-5"
                style={{ borderBottom: "1px solid var(--border)" }}>
                <div className="flex min-w-0 items-center gap-2">
                  <button
                    className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md transition-colors hover:bg-[var(--bg-hover)] md:hidden"
                    style={{ color: "var(--text-secondary)" }}
                    onClick={() => setMobileSidebarOpen(true)}
                    aria-label="Mở danh sách đoạn chat"
                  >
                    <Menu size={18} />
                  </button>
                  <h1 className="truncate text-[15px] font-medium" style={{ color: "var(--text-primary)" }}>
                    {activeChat?.title ?? "Hỏi đáp pháp luật"}
                  </h1>
                </div>
                <div className="flex shrink-0 items-center gap-0.5 md:gap-1">
                  <button
                    onClick={toggleDarkMode}
                    className="flex h-9 w-9 items-center justify-center rounded-md transition-colors hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
                    style={{ color: "var(--text-secondary)" }}
                    title={darkMode ? "Chuyển sang nền sáng" : "Chuyển sang nền tối"}
                    aria-label={darkMode ? "Chuyển sang nền sáng" : "Chuyển sang nền tối"}
                  >
                    {darkMode ? <Sun size={17} /> : <Moon size={17} />}
                  </button>
                  {!authUser && <AuthButton />}
                </div>
              </header>

              {/* Hội thoại + ô nhập. Trống: lời chào, ô nhập, gợi ý đứng giữa; có tin: ô nhập trượt xuống đáy */}
              {/* Có tin: khung này chỉ cuộn khi riêng phần ô nhập đã cao hơn màn hình (nằm ngang, đang mở danh sách loại văn bản); bình thường chỉ khung tin nhắn cuộn */}
              <div className={`relative flex min-h-0 flex-1 flex-col overflow-y-auto overscroll-contain ${isEmpty ? `justify-center-safe [&>:not(form)_button]:scroll-mb-60 [@media(max-height:500px)]:pb-0 [@media(max-height:500px)]:pt-2 [@media(max-height:500px)]:[&>:not(form)_button]:scroll-mb-48 ${hd.buoc1 ? "py-3" : "py-8"}` : ""}`}>
              {!isEmpty && activeChat ? (
              // "relative": chữ ẩn cho trình đọc màn hình trên thẻ nằm trong vùng cuộn này; không có thì chúng kéo dài cả trang và trang bị trượt lên
              <div className="relative flex-1 overflow-y-auto overscroll-contain">
                <div key={activeChat._id} className="anim-fade mx-auto w-full px-4 py-6 md:py-10" style={{ maxWidth: "var(--reading-width)" }}>
                  <div className="space-y-8">
                    {missingMapNote && (
                      <p className="rounded-lg px-3 py-2 text-[13px]"
                        style={{ background: "var(--bg-hover)", color: "var(--text-secondary)" }}>{NOTE_NO_MAPPING}</p>
                    )}
                    {activeChat.messages.map((m, idx) => {
                      if (idx === revealHideIdx) return null;
                      const row = soanDuoc && m.kind === "draft_sua" && m.role === "assistant" ? (
                        <DaSua chu={m.content} onHoan={lanSua[`${userId}:${activeChat._id}`] && idx === activeChat.messages.findLastIndex((x) => x.kind === "draft_sua") ? () => moHoanTac(activeChat._id) : undefined} />
                      ) : soanDuoc && m.kind === "draft" && m.draft ? (
                        <DraftCardView key={`${m.draft.the}:${m.draft.id}:${m.draft.sua ?? 0}`} card={m.draft} content={m.content} uid={userId} chatId={activeChat._id} getToken={getIdToken} busy={sending}
                          openId={openCard(activeChat.messages)?.id ?? null}
                          onPatch={(id, doi: Partial<DraftCard>) => doiThe(activeChat._id, (ms) => ({ messages: patchCard(ms, id, doi) }))}
                          onCreated={(id) => daTaoVanBan(activeChat._id, id)}
                          onPick={(id, i) => void chonLoai(activeChat._id, id, i)}
                          onClose={(id, dong) => { void doiThe(activeChat._id, dongThe(id, dong)); if (!dong) toiThe(id); }}
                          onReplace={(id, bo) => {
                            const cu = openCard(activeChat.messages)?.id;
                            void doiThe(activeChat._id, thayThe(id, bo)).then(() => { if (!bo && cu) toiThe(cu); });
                          }} />
                      ) : soanDuoc && m.kind === "draft_file" && m.draft_file ? (
                        <>
                        <DraftFileCard file={m.draft_file} uid={userId} token={getIdToken} onEdit={(so) => void suaVanBan(activeChat._id, m.draft_file!.id, so, false)} dangXem={vanBanMo?.id === m.draft_file.id}
                          onOpen={() => moVanBan(activeChat._id, m.draft_file!.id)} onRefill={() => void suaVanBan(activeChat._id, m.draft_file!.id, null, false)}
                          banViec={sending} onTep={(f) => void moTep(f, { chatId: activeChat._id, file: m.draft_file! })} />
                        {chatPrep?.vanBan === m.draft_file.id && chatPrep.chatId === activeChat._id && (
                          <div id={`ra-soat-${m.draft_file.id}`} tabIndex={-1} className="scroll-mt-4 md:max-w-[85%]" style={{ outline: "none", boxShadow: "none" }}>
                            <PrepareCard key={chatPrep.prep.draft_id} prep={chatPrep.prep} busy={sending} onConfirm={(c) => void runChatAnalyze(c)}
                              onCancel={() => void cancelChatPrep()} />
                          </div>
                        )}
                        </>
                      ) : (
                      <MessageRow
                        m={hienTin(m)} idx={idx} chatId={activeChat._id}
                        isSelected={selectedMsgIdx === idx}
                        onSelect={(passages, focusIndex) => {
                          hd.daMoCanCu(idx);
                          if (focusIndex != null && focusIndex >= 0) {
                            // Bấm chip căn cứ: luôn mở panel và nhảy tới đúng điều luật
                            setKhung({ loai: "can_cu", passages, idx, focus: { index: focusIndex, nonce: Date.now() } });
                          } else if (selectedMsgIdx === idx) {
                            setKhung(null);
                          } else {
                            setKhung({ loai: "can_cu", passages, idx, focus: null });
                          }
                        }}
                        onSpeak={speak}
                        isSpeaking={speakingIdx === idx}
                        isLoadingTTS={loadingIdx === idx}
                        onSaveTtsUrl={saveTtsUrl}
                        isAnyTTSActive={speakingIdx !== null || loadingIdx !== null}
                        onSaveFeedback={m.role === "assistant" ? handleFeedback : undefined}
                        onIntake={REVIEW_CHAT_INTAKE ? (i, ev) => void onIntake(i, ev) : undefined}
                        intakeBusy={sending || !!chatPrep}
                        now={now}
                        onAskLaw={lawQuestion(activeChat.messages, idx) !== null
                          ? () => void onSend(undefined, lawQuestion(activeChat.messages, idx) ?? "", true, idx) : undefined}
                        askLawBusy={sending}
                        askLawWaiting={safetyNow?.chatId === activeChat._id && safetyNow.lawIdx === idx}
                        duoi={(() => {
                          if (soanDuoc && REVIEW_IN_CHAT && m.moi_ra_soat) return <MoiRaSoat loi={m.moi_ra_soat} ban={sending || recording || !!audioBlob} onClick={() => fileRef.current?.click()} />;
                          const l = soanDuoc && m.soan_loai ? loaiSoan.find((x) => x.ma === m.soan_loai) : null;
                          return l ? <NutSoanNay ten={l.ten} ban={sending} onClick={() => void moLoai(l)} /> : null;
                        })()}
                      />
                      );
                      const daGiu = soanDuoc && m.role === "user" && Object.keys(khay.bang).some((n) => m.content.includes(n));
                      // Câu hỏi vừa gửi bay lên nhẹ; tin tải từ lịch sử và câu trả lời (đã hiện dần) giữ nguyên
                      return idx >= freshFrom && m.role === "user"
                        ? <div key={idx} className="anim-msg-in">{row}{daGiu && <DaGiu />}</div>
                        : <Fragment key={idx}><HuongDanSoan hd={hd} m={m} tren />{row}{daGiu && <DaGiu />}<HuongDanSoan hd={hd} m={m} /></Fragment>;
                    })}
                    {streamingChatId === activeChat._id && (postStreamReveal || revealedStreamText.length > 0) && (
                      <div className="anim-fade-up"><BotBubble content={(soanDuoc ? nhanDoc(shown(revealedStreamText)) : shown(revealedStreamText)) || " "} /></div>
                    )}
                    {safetyNow?.chatId === activeChat._id && safetyNow.lawIdx === undefined && (
                      <div role="status" aria-live="assertive">
                        {safetyNow.text && <BotBubble content={safetyNow.text} />}
                        {safetyNow.waiting && (
                          <p className="mt-3 text-sm" style={{ color: "var(--text-secondary)" }}>{LAW_WAITING}</p>
                        )}
                      </div>
                    )}
                    {REVIEW_CHAT_INTAKE && chatPrep?.chatId === activeChat._id && !chatPrep.vanBan && (
                      <div ref={chonBenRef} tabIndex={-1} style={{ outline: "none", boxShadow: "none" }} className="anim-fade-up scroll-mt-4 max-w-[85%] md:max-w-[75%]">
                        {(chatPrep.prep as PrepareCoVung).vung_can_xac_nhan?.length ? (
                          <RegionsCard prep={chatPrep.prep as PrepareCoVung} busy={sending} getToken={getIdToken}
                            onApplied={(next) => setChatPrep((cp) => (cp ? { ...cp, prep: next } : cp))} onChoLuu={setChoLuuTay} />
                        ) : null}
                        <PrepareCard key={chatPrep.prep.draft_id} prep={chatPrep.prep} busy={sending} choLuu={choLuuTay} onConfirm={(c) => void runChatAnalyze(c)}
                          onCancel={() => void cancelChatPrep()} />
                      </div>
                    )}
                    {reviewing?.chatId === activeChat._id && (
                      <div className="anim-fade-up"><ReviewProgressCard stage={reviewing.stage} /></div>
                    )}
                    {pendingChatId === activeChat._id && pendingStatus && (
                      <div className="anim-fade flex items-center gap-3 text-sm" role="status" aria-live="polite"
                        style={{ color: "var(--text-secondary)" }}>
                        <LottiePlayer src="/lottie/searching.json" loop width={36} height={24} />
                        <span key={pendingStatus} className="anim-fade min-w-0 break-words">{pendingStatus}</span>
                      </div>
                    )}
                    {soanDuoc && choSua && choSua.chatId === activeChat._id && (
                      <BangSua cho={choSua} uid={userId} ban={sending} onDong={() => dongCho(choSua)}
                        onDongY={(doi, bang, mo) => void dongYSua(choSua, doi, bang, mo)} onHoan={(l, bang) => void dongYHoan(choSua, l, bang)}
                        onTraLoi={(d) => { const { hoi, ...c } = choSua; datCho({ ...c, doi: gopDoi(c.mau!, banCuaDich(userId, c.dich!)?.v ?? {}, hoi!.doi, [d]) }); }}
                        onChonVanBan={(d) => void xetSuaTin(activeChat, choSua.cau, d)}
                        onHoiLuat={(c) => { setChoSua(choSua.doi || choSua.hoi ? { ...choSua, luat: null } : null); void onSend(undefined, c, true); }}
                        onGuiCau={() => { const c = choSua.cau; setChoSua(null); void onSend(undefined, c, true); }} />
                    )}
                    <HuongDanCuoi hd={hd} ban={sending} onHoi={hoiMau} loai={soanDuoc ? loaiSoan : []} onSoan={() => setMenuSoan(true)} />
                    <div ref={bottomRef} />
                  </div>
                </div>
              </div>
              ) : (
                <>
                <section className={`anim-fade-up mx-auto w-full px-4 text-center ${hd.buoc1 ? "pb-4" : "pb-6 md:pb-10"}`} style={{ maxWidth: "var(--reading-width)" }}
                  aria-labelledby="empty-title">
                  {!hd.buoc1 && <LottiePlayer src="/lottie/hero-seal.json" width={120} height={90} delay={150} className="mx-auto mb-2 [@media(max-height:500px)]:hidden" />}
                  <h2 id="empty-title" className="font-display text-[30px] leading-[1.15] md:text-[40px]"
                    style={{ color: "var(--text-primary)" }}>
                    <TypeText parts="Bạn đang gặp vấn đề pháp lý gì?" delay={250} onceKey="chat-empty" />
                  </h2>
                  {!hd.buoc1 && <p className="mx-auto mt-3 max-w-[34rem] text-[15px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                    Hỏi bằng lời của bạn. Mỗi câu trả lời dẫn điều luật cụ thể để bạn tự kiểm tra lại.
                  </p>}
                </section>
                <HuongDanTrong hd={hd} ban={sending} onHoi={hoiMau} />
                </>
              )}

              {/* Input form */}
              {/* Trang trống mà màn hình thấp: ô nhập ghim ở đáy khung cuộn, gợi ý lên trên nó, để nút gửi luôn trong màn hình.
                  Nút ở phần cuộn có scroll-margin để đi bằng phím Tab không dừng ở sau ô nhập */}
              <form ref={composerRef} onSubmit={onSend} className={`${isEmpty ? "sticky bottom-0 bg-[var(--bg-main)] [@media(max-height:500px)]:order-1" : "relative"} z-10 shrink-0 px-3 pb-3 pt-2 md:px-5 md:pb-4`}>
                <div className="mx-auto w-full" style={{ maxWidth: "var(--reading-width)" }}>
                {/* Linh vật đứng trên mép phải ô nhập, không chiếm chiều cao: hàng này chỉ cao bằng nút chọn kiểu câu hỏi,
                    phần đầu linh vật nhô lên đè nhẹ lên hội thoại. Chừa lề phải để chữ và tệp đính kèm trong hàng không chui xuống dưới nó */}
                <div className="relative pb-2 pr-[78px] @min-[40rem]:pr-[115px]">
                <div className="flex flex-wrap items-center gap-3">
                  <div role="radiogroup" aria-label="Kiểu câu hỏi" className="inline-flex rounded-lg p-0.5"
                    style={{ background: "var(--bg-hover)" }}>
                    {([["normal", "Hỏi đáp"], ["situation", "Phân tích tình huống"]] as const).map(([mode, label]) => (
                      <button key={mode} type="button" role="radio" aria-checked={queryMode === mode}
                        onClick={() => setQueryMode(mode)}
                        className="rounded-md px-3 py-1 text-[13px] transition-colors"
                        style={queryMode === mode
                          ? { background: "var(--bg-surface)", color: "var(--text-primary)", boxShadow: "var(--shadow-sm)", fontWeight: 500 }
                          : { color: "var(--text-secondary)" }}>
                        {label}
                      </button>
                    ))}
                  </div>
                  {/* Cột hẹp: hai nút đứng riêng một hàng phía trên, dùng cả phần lề chừa cho linh vật (linh vật chỉ cao tới hàng dưới) */}
                  <div className="order-first -mr-[78px] mb-1.5 flex w-[calc(100%+78px)] shrink-0 items-center gap-2 @min-[40rem]:mb-0 @min-[40rem]:order-none @min-[40rem]:mr-0 @min-[40rem]:w-auto">
                    {soanDuoc && loaiSoan.length > 0 && <NutSoan mo={menuSoan} ban={sending || recording} onClick={() => setMenuSoan((x) => !x)} />}
                    <NutRaSoat ban={sending || recording || !!audioBlob} onChonTep={REVIEW_IN_CHAT && !needLogin ? () => fileRef.current?.click() : undefined} />
                  </div>
                  {queryMode === "situation" && (
                    <span className="hidden text-[13px] sm:inline" style={{ color: "var(--text-muted)" }}>
                      Kể rõ ai, đã làm gì, trong hoàn cảnh nào và hậu quả ra sao.
                    </span>
                  )}
                </div>
                {REVIEW_IN_CHAT && attached && !khungTep && !khungLa && !khungKhong && (
                  <div className="mt-2 flex items-center gap-1.5">
                    <AttachmentChip a={{ type: "file", name: attached.name, size: attached.size }} />
                    <button type="button" onClick={boTep} title="Bỏ tệp" aria-label="Bỏ tệp đính kèm"
                      className="flex h-7 w-7 items-center justify-center rounded-md hover:bg-[var(--bg-hover)]"
                      style={{ color: "var(--text-muted)" }}>
                      <X size={15} />
                    </button>
                  </div>
                )}
                <Mascot height={56} thinking={sending && !safetyTurn} answers={answers} className="absolute bottom-0 right-3 @min-[40rem]:hidden" />
                <Mascot height={88} thinking={sending && !safetyTurn} answers={answers} className="absolute bottom-0 right-4 hidden @min-[40rem]:block" />
                </div>

                {/* Báo lỗi vốn chỉ nằm trong thanh bên: trên điện thoại hoặc khi thu thanh bên thì không thấy */}
                {error && (
                  <p role="alert" className={`mb-2 rounded-lg px-3 py-2 text-sm ${sidebarOpen ? "md:hidden" : ""}`}
                    style={{ background: "var(--danger-bg)", border: "1px solid var(--danger-border)", color: "var(--danger-text)" }}>{error}</p>
                )}
                {soanDuoc && menuSoan && loaiSoan.length > 0 && <DanhSachSoan loai={loaiSoan} ban={sending} onTep={(f) => { setMenuSoan(false); void moTep(f); }} onDong={() => setMenuSoan(false)} onChon={(l) => { setMenuSoan(false); if (khongSua) boTep(); void moLoai(l); }} />}
                {soanDuoc && chanTin && (
                  <ChanTin kq={chanTin.kq} ban={sending} onDien={chanTin.kq.coThe ? () => void dienTuTin() : undefined}
                    onGuiNhan={() => guiSauKhiHoi(false)} onSua={suaLaiTin} onCuGui={() => guiSauKhiHoi(true)} />
                )}
                {soanDuoc && nhacMic && !recording && (
                  <div role="group" aria-label="Trước khi ghi âm" className="mb-2 rounded-xl px-4 py-3" style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)" }}>
                    <p role="alert" className="text-[15px]">{NHAC_GHI_AM} Phần này mình không chặn được.</p>
                    <div className="mt-3 flex flex-wrap gap-2">
                      <button type="button" className="min-h-10 rounded-lg px-3.5 py-2 text-sm font-medium" style={{ background: "var(--accent)", color: "var(--text-on-accent)" }}
                        onClick={() => { nhoNhacMic(userId, nhacMic); setNhacMic(null); void startRecording(); }}>Ghi âm</button>
                      <button type="button" className="min-h-10 rounded-lg px-3.5 py-2 text-sm font-medium" style={{ border: "1px solid var(--border-strong)" }} onClick={() => setNhacMic(null)}>Thôi</button>
                    </div>
                  </div>
                )}
                {soanDuoc && recording && <p role="status" className="mb-1.5 text-[13px]" style={{ color: "var(--text-secondary)" }}>{NHAC_GHI_AM}</p>}

                {khungTep && (
                  <KhungTep ten={khungTep.ten} tep={khungTep.f} nhac={!!khungTep.nhac} ban={sending}
                    onSua={() => void moTep(khungTep.f, undefined, khungTep.f)} onRaSoat={() => void onSend(undefined, undefined, false, undefined, undefined, true)}
                    onBo={() => { boTep(); inputRef.current?.focus(); }} />
                )}
                {khungLa && (
                  <KhungTep tep={khungLa.f} nhac={!!khungLa.nhac} ban={sending} dangDoc={khungLa.dangDoc} hong={khungLa.hong} loi={khungLa.loi}
                    onSua={() => void docTepLa(khungLa.f)} onRaSoat={() => void onSend(undefined, undefined, false, undefined, undefined, true)}
                    onBo={() => { boTep(); inputRef.current?.focus(); }} />
                )}
                {khungKhong && (
                  <KhungKhongSua ref={khongSuaRef} tep={khungKhong.f} soanDuoc={soanDuoc} hong={khungKhong.hong} ban={sending}
                    onRaSoat={() => void onSend(undefined, undefined, false, undefined, undefined, true)}
                    onHoiDap={REVIEW_CHAT_INTAKE ? () => void onSend(undefined, undefined, false, undefined, undefined, "hoi_dap") : undefined}
                    onSoan={soanDuoc && loaiSoan.length > 0 ? () => setMenuSoan(true) : undefined}
                    onBo={() => { boTep(); inputRef.current?.focus(); }} />
                )}
                {REVIEW_IN_CHAT && offer && (
                  <div className="mb-2 rounded-xl px-3.5 py-3" role="group" aria-label="Đề nghị rà soát"
                    style={{ background: "var(--bg-surface)", border: "1px solid var(--border)" }}>
                    <p className="text-[14px]" style={{ color: "var(--text-primary)" }}>
                      {offer.det?.hopDong
                        ? <>Đây có vẻ là <b>{offer.det.loai ?? "hợp đồng"}</b>. Rà soát hợp đồng này?</>
                        : offer.det && !offer.det.hopDong
                          ? <>Văn bản này có vẻ không phải hợp đồng. Vẫn rà soát?</>
                          : offer.source.type === "file"
                            ? <>Rà soát văn bản <b>{offer.source.file.name}</b>?</>
                            : <>Rà soát văn bản ở link này?</>}
                    </p>
                    <p className="mt-1 text-[12px]" style={{ color: "var(--text-muted)" }}>
                      Mất khoảng 20–40 giây; văn bản được lưu vào lịch sử rà soát của bạn (xoá được).
                    </p>
                    <div className="mt-2.5 flex flex-wrap gap-2">
                      <button type="button" disabled={sending}
                        onClick={() => void startReview(offer.source, offer.question)}
                        className="rounded-lg px-3 py-1.5 text-[13px] font-medium disabled:opacity-60"
                        style={{ background: "var(--accent)", color: "var(--text-on-accent)" }}>
                        Rà soát
                      </button>
                      {offer.source.type !== "file" ? (
                        <button type="button" disabled={sending}
                          onClick={() => { const raw = offer.raw; setOffer(null); void onSend(undefined, raw, true); }}
                          className="rounded-lg px-3 py-1.5 text-[13px] disabled:opacity-60"
                          style={{ background: "var(--bg-hover)", color: "var(--text-secondary)" }}>
                          Chỉ hỏi đáp
                        </button>
                      ) : (
                        <button type="button" onClick={() => { setOffer(null); setInput(offer.question); }}
                          className="rounded-lg px-3 py-1.5 text-[13px]"
                          style={{ background: "var(--bg-hover)", color: "var(--text-secondary)" }}>
                          Bỏ tệp
                        </button>
                      )}
                    </div>
                  </div>
                )}

                <ViewTransition name="ask-box" share="morph" default="none">
                <div className="flex items-end gap-2 rounded-[22px] p-2 transition-[box-shadow,border-color] duration-200 focus-within:shadow-[var(--focus-ring)]"
                  style={{ background: "var(--bg-input)", border: `1px ${dragOver ? "dashed var(--accent)" : "solid var(--border-strong)"}`, boxShadow: "var(--shadow-input)" }}>
                  {!recording && !audioBlob && (
                    <textarea
                      ref={inputRef}
                      rows={1}
                      value={input}
                      onChange={(e) => {
                        setInput(e.target.value);
                        if (chanTin) setChanTin(null);                  // chữ đã khác: xét lại khi gửi
                        e.target.style.height = "auto";
                        e.target.style.height = `${Math.min(e.target.scrollHeight, 200)}px`;
                      }}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                          e.preventDefault();
                          // Chặn double-fire khi đang xử lý request trước
                          if (sending || sendingRef.current) return;
                          onSend();
                        }
                      }}
                      disabled={sending || (needLogin && !HUONG_DAN)}
                      aria-label="Câu hỏi của bạn"
                      placeholder={needLogin && !HUONG_DAN ? "Đăng nhập (nút ở góc trên) để bắt đầu hỏi đáp"
                        : REVIEW_IN_CHAT && attached ? "Thêm câu hỏi về văn bản (không bắt buộc)…"
                        : queryMode === "situation" ? "Kể tình huống…" : "Gõ câu hỏi…"}
                      className="max-h-[200px] min-h-[40px] flex-1 resize-none bg-transparent px-2 py-2 text-[15px] leading-relaxed outline-none placeholder:text-[var(--text-muted)] disabled:opacity-70 pointer-coarse:text-base"
                      style={{ color: "var(--text-primary)", minWidth: 0, boxShadow: "none" }}
                    />
                  )}
                  {recording && (
                    <>
                      <div className="flex min-h-[40px] flex-1 items-center gap-2 px-2 md:gap-3">
                        <span className="relative flex h-3 w-3 shrink-0" aria-hidden>
                          <span className="absolute inline-flex h-full w-full animate-ping rounded-full opacity-75" style={{ background: "var(--accent)" }} />
                          <span className="relative inline-flex h-3 w-3 rounded-full" style={{ background: "var(--accent)" }} />
                        </span>
                        <LiveWaveform recording={recording} />
                        <span className="shrink-0 text-xs tabular-nums" style={{ color: "var(--accent-text)" }}>
                          {String(Math.floor(duration / 60)).padStart(2, "0")}:{String(duration % 60).padStart(2, "0")}
                        </span>
                      </div>
                      <button type="button" onClick={stopRecording} title="Dừng ghi âm" aria-label="Dừng ghi âm"
                        className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full"
                        style={{ background: "var(--accent)", color: "var(--text-on-accent)" }}>
                        <Square size={14} fill="currentColor" />
                      </button>
                    </>
                  )}
                  {!recording && audioBlob && (
                    <div className="flex min-h-[40px] flex-1 items-center gap-2 px-2">
                      <VoiceMessage audioBlob={audioBlob} onCancel={cancelRecording} />
                    </div>
                  )}
                  {REVIEW_IN_CHAT && !needLogin && !recording && !audioBlob && (
                    <>
                      <input ref={fileRef} type="file" accept={REVIEW_ACCEPT} hidden
                        onChange={(e) => { pickAttachment(e.target.files?.[0]); e.target.value = ""; }} />
                      <button type="button" onClick={() => fileRef.current?.click()} disabled={sending}
                        title="Gửi hợp đồng để rà soát (.pdf, .docx, .txt, .md)" aria-label="Đính kèm hợp đồng"
                        className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full transition-colors hover:bg-[var(--bg-hover)] disabled:opacity-60"
                        style={{ color: "var(--text-secondary)" }}>
                        <Paperclip size={18} />
                      </button>
                    </>
                  )}
                  {sttSupported && !needLogin && !recording && !audioBlob && (
                    <button type="button" onClick={batGhiAm} title="Hỏi bằng giọng nói" aria-label="Hỏi bằng giọng nói"
                      className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full transition-colors hover:bg-[var(--bg-hover)]"
                      style={{ color: "var(--text-secondary)" }}>
                      <Mic size={18} />
                    </button>
                  )}
                  <button
                    type={audioBlob ? "button" : "submit"}
                    onClick={audioBlob ? sendVoice : undefined}
                    disabled={loading || sending || khoaGui || (!audioBlob && !input.trim() && !(REVIEW_IN_CHAT && attached))}
                    title="Gửi câu hỏi" aria-label="Gửi câu hỏi"
                    className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full transition-colors enabled:hover:bg-[var(--accent-hover)] disabled:cursor-not-allowed"
                    style={(loading || sending || khoaGui || (!audioBlob && !input.trim() && !(REVIEW_IN_CHAT && attached)))
                      ? { background: "var(--bg-hover)", color: "var(--text-muted)" }
                      : { background: "var(--accent)", color: "var(--text-on-accent)" }}
                  >
                    {sending ? <span className="text-xs" aria-hidden>{loadingDots}</span> : <ArrowUp size={18} strokeWidth={2.25} />}
                  </button>
                </div>
                </ViewTransition>
                {HUONG_DAN && needLogin && <DangNhapDeGui coChu={!!input.trim()} onMo={() => setMoDangNhap(true)} />}
                <p className="mt-2 text-center text-xs" style={{ color: "var(--text-muted)" }}>
                  {REVIEW_IN_CHAT && isEmpty && !needLogin && !hd.buoc1 && (
                    <span className="block pb-0.5 [@media(max-height:500px)]:hidden">Kéo thả hoặc bấm <Paperclip size={11} className="inline align-[-1px]" aria-label="đính kèm" /> để gửi hợp đồng cần rà soát.</span>
                  )}
                  {HUONG_DAN ? <LuuY hd={hd} ban={sending} /> : "Thông tin chỉ để tham khảo, không thay thế tư vấn của luật sư."}
                </p>
                </div>
              </form>

              {HUONG_DAN && isEmpty && <GiuCho o={composerRef} khoa={hd.khoa && `${hd.khoa}${hd.coChu}`} />}
              {isEmpty && !hd.buoc1 && (
                <ul className="mx-auto grid w-full gap-2 px-3 pt-2 sm:grid-cols-2 md:px-5" style={{ maxWidth: "var(--reading-width)" }}
                  aria-label="Câu hỏi gợi ý">
                  {SUGGESTIONS.map((sg, i) => (
                    <li key={sg.q} className="anim-fade-up" style={{ animationDelay: `${120 + i * 60}ms` }}>
                      <button
                        type="button" disabled={sending || (needLogin && !HUONG_DAN)}
                        onClick={() => hoiMau(sg.q)}
                        className="group flex h-full w-full flex-col gap-1 rounded-2xl px-4 py-3 text-left transition-[background,border-color,transform] duration-200 hover:-translate-y-0.5 hover:border-[var(--border-strong)] disabled:opacity-60 disabled:hover:translate-y-0"
                        style={{ background: "var(--bg-surface)", border: "1px solid var(--border)" }}
                      >
                        <span className="text-[12px]" style={{ color: "var(--text-muted)" }}>{sg.topic}</span>
                        <span className="text-[14.5px] leading-snug" style={{ color: "var(--text-primary)" }}>{sg.q}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
              </div>
            </div>

            {/* Passage panel */}
            {selectedPassages && (
              <>
                <div className="anim-panel-in hidden md:flex">
                  <PassagePanel key={passageFocus?.nonce ?? 0} passages={selectedPassages} focusIndex={passageFocus?.index} onClose={() => setKhung(null)} />
                </div>
                <div className="fixed inset-0 z-50 flex flex-col md:hidden" style={{ background: "var(--bg-sidebar)" }}>
                  <div className="flex items-center justify-between px-4 py-3" style={{ borderBottom: "0.5px solid var(--border)" }}>
                    <div className="flex items-center gap-2 text-base font-bold" style={{ color: "var(--text-primary)" }}>
                      <BookOpen className="h-5 w-5" style={{ color: "var(--seal-text)" }} aria-hidden />Căn cứ pháp lý
                    </div>
                    <button onClick={() => setKhung(null)} aria-label="Đóng căn cứ pháp lý"
                      className="rounded-lg px-2 py-1 text-sm"
                      style={{ background: "var(--bg-hover)", color: "var(--text-muted)" }}>
                      <X size={18} />
                    </button>
                  </div>
                  <div className="flex-1 overflow-y-auto">
                    <PassagePanel key={passageFocus?.nonce ?? 0} passages={selectedPassages} focusIndex={passageFocus?.index} onClose={() => setKhung(null)} mobileEmbedded />
                  </div>
                </div>
              </>
            )}
            {vanBanMo && khung?.loai === "van_ban" && (
              <DraftPanel key={`${khung.id}:${khung.nonce}`} file={vanBanMo} uid={userId} token={getIdToken} onClose={dongVanBan}
                onEdit={(so, toanManHinh) => void suaVanBan(khung.chatId, khung.id, so, toanManHinh)}
                banViec={sending} onReview={(so, toanManHinh) => void raSoatVanBan(khung.chatId, khung.id, so, toanManHinh)} />
            )}
          </div>
        </main>

        {moDangNhap && needLogin && <AuthModal onClose={() => setMoDangNhap(false)} tieuDe={HOP_DE_HOI} moTa={input.trim() ? HOP_CON_CHU : undefined} />}
        {xoaChat && authUser && (
          <XoaChat uid={authUser.uid} token={getIdToken} ten={xoaChat.ten} the={xoaChat.the} coLuu={xoaChat.coLuu} lichSu={xoaChat.lichSu} onXoa={(giu) => removeChat(xoaChat.id, giu)} onDong={() => setXoaChat(null)} />
        )}
        {choMo && <HoiMoTep cho={choMo} onMo={() => void dienTuTep(choMo)} onDong={() => setChoMo(null)}
          onDocLai={choMo.kep && tinhTrang?.nhap_tep ? () => { const f = choMo.kep!; setChoMo(null); setTepNha(null); void docTepLa(f); } : undefined} />}
        {viecTep && khungLa && (
          <HopNhapTep key={`${viecTep.kq.buoc}:${viecTep.kq.buoc === "vung" ? "" : viecTep.kq.draft_id}`} viec={viecTep} ban={sending} getToken={getIdToken}
            onVung={(p) => setViecTep((v) => (v ? { f: v.f, kq: { ...v.kq, ...p } as ViecTep["kq"] } : v))} onTiep={() => void docTepLa(viecTep.f, { draft_id: viecTep.kq.draft_id })}
            onChonLoai={chonLoaiTep} onVai={(vai) => { if (viecTep.kq.buoc === "xong") void moBangTuFile(viecTep.f, viecTep.kq, vai); }}
            onRaSoat={() => { setViecTep(null); void onSend(undefined, undefined, false, undefined, undefined, true); }}
            onHoiDap={REVIEW_CHAT_INTAKE ? () => { setViecTep(null); void onSend(undefined, undefined, false, undefined, undefined, "hoi_dap"); } : undefined} onDong={dongViecTep} />
        )}
        {fullViewPassage && <PassageFullModal passage={fullViewPassage} onClose={() => setFullViewPassage(null)} />}
      </div>

      {/* Rename modal */}
      {renameChatId && (
        <div
          className="anim-fade fixed inset-0 flex items-center justify-center p-4"
          style={{ background: "rgba(20,19,17,0.45)", zIndex: 300 }}
          onClick={(e) => { if (e.target === e.currentTarget) { setRenameChatId(null); } }}
        >
          <div className="anim-scale-in w-full max-w-sm rounded-2xl p-5 md:max-w-md"
            style={{ background: "var(--bg-surface)", border: "1px solid var(--border)", boxShadow: "var(--shadow-pop)" }}>
            <div className="mb-3 text-base font-semibold" style={{ color: "var(--text-primary)" }}>
              Đổi tên cuộc trò chuyện
            </div>
            <input
              value={renameValue}
              onChange={(e) => setRenameValue(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); handleRename(); } }}
              className="w-full rounded-lg px-3 py-2 text-sm outline-none"
              style={{ background: "var(--bg-input)", border: "0.5px solid var(--border)", color: "var(--text-primary)" }}
              placeholder="Nhập tên mới..."
              autoFocus
            />
            <div className="mt-4 flex justify-end gap-2">
              <button
                onClick={() => { setRenameChatId(null); setRenameValue(""); }}
                className="rounded-lg px-3 py-2 text-sm transition"
                style={{ background: "var(--bg-hover)", color: "var(--text-secondary)" }}
              >Hủy</button>
              <button
                onClick={handleRename}
                className="rounded-lg px-3 py-2 text-sm font-medium transition"
                style={{ background: "var(--accent)", color: "var(--text-on-accent)" }}
              >Lưu</button>
            </div>
          </div>
        </div>
      )}

      <style>{`
        @keyframes slideInLeft {
          from { transform: translateX(-100%); opacity: 0; }
          to   { transform: translateX(0);    opacity: 1; }
        }
      `}</style>
    </div>
  );
}