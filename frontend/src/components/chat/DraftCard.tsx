"use client";
/**
 * Thẻ soạn thảo trong tin nhắn (docs/specs/drafting-v1/03-thiet-ke.md mục 4): câu làm rõ, thẻ điền, câu hỏi đóng thẻ.
 * Giá trị người dùng điền chỉ ở state của thẻ và sessionStorage; các hàm báo ra ngoài (onPatch, onPick…) chỉ mang mã thẻ và trạng thái.
 */
import { useEffect, useId, useMemo, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { FileText, X } from "lucide-react";
import { NHAC_BEN_KIA } from "@/components/chat/DraftLuu";
import { LichChonNgay } from "@/components/chat/LichChonNgay";
import { bangChu, dongMuc, dungVanBan } from "@/lib/draft-build";
import { docVanBan, goBan } from "@/lib/draft-doc";
import {
  HAI_NAM_SINH, NHAN_NGUON, VAI_TRO, canDoiChieu, catBan, chamNghin, conThieu, congThang, dienBoNho, dienSan, docBan, gioiHanNgay, goNgay, hieuLuc, homNay, kiem, kyLai, ngayISO, oDauTien,
  readMemory, theoDoiBan, tinhRa, vietNgay, vietSo, xoaBan, type BanCat, type BoNho, type MauVanBan, type TruongMau,
} from "@/lib/draft-form";
import { caHang, gapDuoc } from "@/lib/draft-gon";
import { oNgoaiTep } from "@/lib/draft-tep";
import { THEO_MAU, anhO } from "@/lib/nhap-tep";
import { useTinhTrang } from "@/lib/draft-luu";
import { botKhay, oNhan, tuDien, useKhay, type MucKhay } from "@/lib/chan-gui";
import { TEN_LOAI } from "@/lib/rieng-tu";
import { taoBan } from "@/lib/sua-bang";
import { HOI_BO, HOI_DONG, type DraftCard } from "@/lib/drafting";

export type DraftHandlers = {
  uid: string;
  chatId: string;
  getToken: () => Promise<string | null>;
  busy: boolean;
  /** Mã thẻ điền đang mở trong cuộc trò chuyện (tối đa một). */
  openId: string | null;
  /** Đổi trạng thái thẻ điền; false: chưa lưu được. */
  onPatch: (id: string, doi: Partial<DraftCard>) => Promise<boolean>;
  /** Phiên bản mới đã cất trong trình duyệt: lưu trạng thái vào chat và mở bản xem trước. false: chưa lưu được. */
  onCreated: (id: string) => Promise<boolean>;
  onPick: (id: string, i: number) => void;
  /** Trả lời câu hỏi đóng thẻ. */
  onClose: (id: string, dong: boolean) => void;
  /** Trả lời câu hỏi bỏ bản đang điền để mở thẻ `id`. */
  onReplace: (id: string, bo: boolean) => void;
};

const nut = "min-h-10 rounded-lg px-3.5 py-2 text-sm font-medium outline-none transition-colors focus-visible:shadow-[var(--focus-ring)] disabled:opacity-60";
const chinh = { background: "var(--accent)", color: "var(--text-on-accent)" };
const phu = { background: "var(--bg-surface)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" };
const khung = { background: "var(--bg-surface)", border: "1px solid var(--border)", color: "var(--text-primary)" };
const oNhap = "min-h-10 w-full min-w-0 rounded-lg px-3 py-2 text-base outline-none focus:shadow-[var(--focus-ring)] scroll-mb-32 scroll-mt-4 sm:text-sm [.dark_&]:[color-scheme:dark]";

export function DraftCardView({ card, content, ...h }: { card: DraftCard; content: string } & DraftHandlers) {
  if (card.the === "lam_ro") return <Question card={card} content={content} {...h} />;
  if (card.the === "huy") return <CloseQuestion card={card} {...h} />;
  if (card.cho && card.trang_thai === "dang_dien")
    return (
      <Hoi id={card.id} loi={HOI_BO} nhan="Bỏ bản đang điền?">
        <button type="button" disabled={h.busy} className={nut} style={chinh} onClick={() => h.onReplace(card.id, false)}>Giữ lại</button>
        <button type="button" disabled={h.busy} className={nut} style={phu} onClick={() => h.onReplace(card.id, true)}>Bỏ bản đang điền</button>
      </Hoi>
    );
  return <FillCard card={card} {...h} />;
}

function Hoi({ id, loi, nhan, children }: { id?: string; loi: string; nhan: string; children?: React.ReactNode }) {
  return (
    <div id={id && `draft-${id}`} tabIndex={id ? -1 : undefined} className="w-fit max-w-full scroll-mt-4 rounded-xl px-4 py-3 outline-none md:max-w-[85%]" role="group" aria-label={nhan} style={khung}>
      <p className="text-[15px]">{loi}</p>
      {children && <div className="mt-3 flex flex-wrap gap-2">{children}</div>}
    </div>
  );
}

function Question({ card, content, busy, onPick }: { card: DraftCard; content: string } & DraftHandlers) {
  const khoa = card.chon !== undefined || card.trang_thai !== "dang_dien";
  const xs = card.lua_chon ?? [];
  return (
    <Hoi loi={content.split("\n")[0]} nhan="Bạn cần loại văn bản nào?">
      {khoa ? (card.chon !== undefined && <p className="text-[13px]" style={{ color: "var(--text-muted)" }}>Bạn đã chọn: {xs[card.chon]?.nhan}</p>)
        : xs.map((c, i) => (
          <button key={c.nhan} type="button" disabled={busy} className={`${nut} text-left`} style={phu} onClick={() => onPick(card.id, i)}>{c.nhan}</button>
        ))}
    </Hoi>
  );
}

function CloseQuestion({ card, busy, openId, onClose }: { card: DraftCard } & DraftHandlers) {
  const cho = card.trang_thai === "dang_dien" && openId === card.id;
  return (
    <Hoi loi={HOI_DONG} nhan="Đóng thẻ đang điền?">
      {cho && (
        <>
          <button type="button" disabled={busy} className={nut} style={chinh} onClick={() => onClose(card.id, false)}>Điền tiếp</button>
          <button type="button" disabled={busy} className={nut} style={phu} onClick={() => onClose(card.id, true)}>Đóng và xoá phần đã điền</button>
        </>
      )}
    </Hoi>
  );
}

const TRONG: BanCat = { v: {}, nguon: {}, vai_tro: null };

function FillCard({ card, uid, chatId, getToken, openId, onPatch, onCreated }: { card: DraftCard } & DraftHandlers) {
  const gid = useId();
  const mo = card.trang_thai === "dang_dien";
  const [ban, setBan] = useState<BanCat>(() => docBan(uid, card.id) ?? TRONG);
  /** Mở lại cuộc trò chuyện ở thẻ trình duyệt khác: bản đang điền không còn. */
  const [mat] = useState(() => mo && docBan(uid, card.id) === null);
  const [mau, setMau] = useState<MauVanBan | null>(null);
  const [taiLoi, setTaiLoi] = useState<string | null>(null);
  const [lan, setLan] = useState(0);
  const [nho, setNho] = useState<BoNho>({});
  const [cham, setCham] = useState<Record<string, true>>({});
  const [daBam, setDaBam] = useState(() => !!ban.tu_tep);
  /** Nhóm đang mở phần thông tin thêm. */
  const [moNhom, setMoNhom] = useState<Record<string, boolean>>({});
  /** Ô người dùng đã gõ vào: xoá trắng thì vẫn hiện, chỉ gập lại khi bấm [Thu gọn]. */
  const [daGo, setDaGo] = useState<Record<string, boolean>>({});
  /** Câu báo cạnh nút tạo: chưa đổi gì, hoặc chưa cất được. */
  const [bao, setBao] = useState<{ chu: string; loi?: boolean } | null>(null);
  const [dangTao, setDangTao] = useState(false);
  /** Văn bản đã có thì bấm là thêm phiên bản. */
  const [vanBan] = useState(() => (card.sua ? docVanBan(uid, card.id) : null));
  const goc = vanBan?.ban.find((b) => b.so === ban.tu_ban) ?? null;
  /** Bản giữ trong bộ nhớ trang sau khi đóng, cho [Hoàn tác]; sessionStorage đã xoá. */
  const [giu, setGiu] = useState<BanCat | null>(null);
  const [luuLoi, setLuuLoi] = useState(false);
  const ten = card.ten ?? "văn bản";
  const luuDuoc = !!useTinhTrang(uid, getToken)?.ghi_duoc;
  /** Bấm X hay [Hoàn tác] thì nút vừa bấm biến mất: chuyển tiêu điểm sang nút thay chỗ nó, không để rơi về đầu trang. */
  const chuyen = useRef(false), nutHoanTac = useRef<HTMLButtonElement>(null), nutDong = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (chuyen.current) (mo ? nutDong : nutHoanTac).current?.focus({ preventScroll: true });
    chuyen.current = false;
  }, [mo]);

  useEffect(() => {
    if (!mo || mau || !card.loai) return;
    let song = true;
    (async () => {
      const token = await getToken();
      const [res, bn] = await Promise.all([
        fetch(`/api/drafting/types/${encodeURIComponent(card.loai!)}`, { headers: token ? { Authorization: `Bearer ${token}` } : {} }),
        readMemory(uid, token),
      ]);
      if (!song) return;
      if (res.status === 404) { setTaiLoi("Mình chưa soạn được loại văn bản này."); return; }
      if (!res.ok) throw new Error(String(res.status));
      const m = (await res.json()) as MauVanBan;
      if (!song) return;
      setMau(m); setNho(bn); setTaiLoi(null);
      setBan((b) => dienBoNho(m, bn, dienSan(m, b.goi_y ?? {}, b, homNay())));
    })().catch(() => { if (song) setTaiLoi("Mình chưa tải được mẫu văn bản."); });
    return () => { song = false; };
  }, [mo, mau, card.loai, uid, getToken, lan]);

  // Nạp sẵn phần tạo file Word: bấm tạo là có file ngay, khi cú bấm còn hiệu lực với trình duyệt
  useEffect(() => { if (mo && mau) void import("docx").catch(() => {}); }, [mo, mau]);

  useEffect(() => { if (mo && mau) catBan(uid, card.id, ban); }, [mo, mau, uid, card.id, ban]);

  // Người dùng bấm [Đồng ý] ở bảng sửa bằng lời: lấy lại bản vừa được sửa
  useEffect(() => (mo ? theoDoiBan(() => { const b = docBan(uid, card.id); if (b) { setBao(null); setBan(b); } }) : undefined), [mo, uid, card.id]);

  // Giá trị giữ lại từ tin nhắn: chỉ tự điền khi chắc là của bên nào, không đè ô đã có
  const khay = useKhay(uid, chatId).muc;
  useEffect(() => {
    if (!mo || !mau || !khay.length) return;
    const ds = tuDien(mau, khay, ban.v, ban.vai_tro);
    if (!ds.length) return;
    // eslint-disable-next-line react-hooks/set-state-in-effect -- giá trị đến từ kho ngoài React (sessionStorage), điền xong thì lấy khỏi kho
    setBan((b) => ({ ...b, v: { ...b.v, ...Object.fromEntries(ds.map((d) => [d.id, d.muc.chu])) }, nguon: { ...b.nguon, ...Object.fromEntries(ds.map((d) => [d.id, "tin_nhan" as const])) } }));
    botKhay(uid, chatId, ds.map((d) => d.muc));
  }, [mo, mau, khay, ban.v, ban.vai_tro, uid, chatId]);

  const nay = homNay();
  const kq = useMemo(() => (mau ? kiem(mau, ban, nay) : null), [mau, ban, nay]);
  const { hien, x } = useMemo(() => (mau ? hieuLuc(mau, ban.v) : { hien: [] as TruongMau[], x: {} as Record<string, string> }), [mau, ban.v]);
  const con = kq ? conThieu(kq) : 0, tep = ban.tep, doiChieu = canDoiChieu(ban, hien);

  const sua = (id: string, g: string) => {
    setBao(null);
    setDaGo((d) => (d[id] ? d : { ...d, [id]: true }));
    setBan((b) => { const nguon = { ...b.nguon }; delete nguon[id]; return { ...b, v: { ...b.v, [id]: g }, nguon }; });
  };
  /** Ô của bản scan: người dùng đã so với ảnh. Nút xác nhận biến mất nên chuyển tiêu điểm sang dấu nguồn của chính ô đó. */
  function daXem(id: string) {
    flushSync(() => { setBao(null); setBan((b) => (b.tep ? { ...b, tep: { ...b.tep, da_xem: [...b.tep.da_xem, id] } } : b)); });
    document.getElementById(`${gid}${id}-nguon`)?.focus();
  }
  const chonVaiTro = (ma: string) => { setBao(null); setBan((b) => (mau ? dienBoNho(mau, nho, { ...b, vai_tro: ma }) : b)); };

  async function dong() {
    const cu = ban;
    setGiu(cu); setLuuLoi(false);
    chuyen.current = true;
    if (await onPatch(card.id, { trang_thai: card.sua ? "da_tao" : "huy" })) xoaBan(uid, card.id);
    else { chuyen.current = false; setLuuLoi(true); }
  }
  async function hoanTac() {
    if (!giu) return;
    catBan(uid, card.id, giu); setBan(giu);
    chuyen.current = true;
    if (await onPatch(card.id, { trang_thai: "dang_dien" })) setGiu(null);
    else { chuyen.current = false; xoaBan(uid, card.id); setLuuLoi(true); }
  }
  async function tao() {
    if (!mau || !kq || dangTao) return;
    setDaBam(true);
    const id = oDauTien(mau, kq);
    if (!id && doiChieu.length) {
      setBao({ chu: `Chưa tạo được: còn ${doiChieu.length} ô cần đối chiếu với bản scan. Bạn xem lại rồi bấm “Đã đúng” hoặc sửa ô đó.`, loi: true });
      document.getElementById(`${gid}${doiChieu[0]}-nguon`)?.focus({ preventScroll: true });
      document.getElementById(`${gid}${doiChieu[0]}`)?.scrollIntoView({ block: "center" });
      return;
    }
    if (!id) {
      const khoi = dungVanBan(mau, ban.v);
      if (goc && goc.phien_ban_mau === mau.phien_ban && goc.vai_tro === ban.vai_tro && JSON.stringify(goc.khoi) === JSON.stringify(khoi)) {
        setBao({ chu: `Bạn chưa đổi gì so với Bản ${goc.so} nên mình không tạo bản mới.` });
        return;
      }
      setDangTao(true); setBao(null);
      const so = taoBan(uid, { id: card.id, ten }, mau, ban);
      if (so === null) setBao({ chu: "Trình duyệt không còn chỗ để giữ văn bản. Bạn đóng bớt thẻ trình duyệt rồi thử lại nhé.", loi: true });
      else if (await onCreated(card.id)) xoaBan(uid, card.id);
      else { goBan(uid, card.id, so); setBao({ chu: "Chưa tạo được văn bản, bạn thử lại nhé.", loi: true }); }
      setDangTao(false);
      return;
    }
    const khu = document.getElementById(`${gid}${id}`);
    const o = khu?.querySelector<HTMLElement>("input:checked") ?? khu?.querySelector<HTMLElement>("input, select");
    o?.focus();
    khu?.scrollIntoView({ block: "center" });
  }

  if (!mo) {
    return (
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2 text-sm" style={{ color: "var(--text-secondary)" }} role="status">
        <span>{card.trang_thai === "huy" ? `Đã đóng thẻ soạn ${ten}.` : giu ? "Đã thôi sửa. Văn bản đã tạo vẫn giữ nguyên." : `Đã điền xong ${ten}.`}</span>
        {giu && !openId && <button ref={nutHoanTac} type="button" className={nut} style={phu} onClick={() => void hoanTac()}>Hoàn tác</button>}
        {luuLoi && <span style={{ color: "var(--danger-text)" }}>Chưa lưu được, bạn thử lại nhé.</span>}
      </div>
    );
  }

  const nhacO = (t: TruongMau) => kq?.nhac[t.id] ?? (t.tu_bo_nho === "nam_sinh" && nho.hai_nam_sinh && t.ben === ban.vai_tro && !ban.v[t.id] ? HAI_NAM_SINH : undefined);
  /** Ô đang trống, không lỗi, không có lời nhắc thì gập được. Giá trị vào ô bằng đường nào thì ô cũng tự hiện. */
  const dangGap = (t: TruongMau) => gapDuoc(t) && !tep?.chua_xn.includes(t.id) && !(ban.v[t.id] ?? "").trim() && !kq?.loi[t.id] && !nhacO(t);
  function batTatNhom(khoa: string, mo: boolean, o: TruongMau[]) {
    flushSync(() => {
      setMoNhom((m) => ({ ...m, [khoa]: mo }));
      if (!mo) setDaGo((d) => ({ ...d, ...Object.fromEntries(o.map((t) => [t.id, false])) }));
    });
    if (mo) document.getElementById(`${gid}${o[0].id}`)?.querySelector<HTMLElement>("input")?.focus();      // ô mới hiện nằm phía trên nút
  }
  const nhom: { ten: string; ben?: string; o: TruongMau[] }[] = [];
  for (const t of hien) {
    const cuoi = nhom.at(-1);
    if (!cuoi || t.nhom || cuoi.ben !== t.ben) nhom.push({ ten: t.nhom ?? mau?.vai_tro.find((r) => r.ma === t.ben)?.ten ?? "", ben: t.ben, o: [t] });
    else cuoi.o.push(t);
  }
  const tienDo = [con && `Còn ${con} mục cần điền`, doiChieu.length && `${con ? "còn" : "Còn"} ${doiChieu.length} ô cần đối chiếu với bản scan`].filter(Boolean).join(", ") || "Đã đủ thông tin cần điền";
  /** Mẫu đổi từ lúc tạo văn bản: nêu tên ô không còn, không lặng lẽ bỏ. */
  const matO = goc && mau && goc.phien_ban_mau !== mau.phien_ban
    ? Object.entries(goc.nhan).filter(([id]) => !mau.truong.some((t) => t.id === id)).map(([, n]) => n) : null;

  const ngoaiTep = ban.tu_tep && mau ? oNgoaiTep(mau, ban.v).filter((t) => t.bat_buoc && !x[t.id]).map((t) => t.ten.replace(/\?$/, "")) : [];

  return (
    <form id={`draft-${card.id}`} tabIndex={-1} noValidate autoComplete="off" aria-label={`Soạn ${ten}`} className="scroll-mt-4 rounded-xl p-4 outline-none sm:p-5" style={khung}
      onSubmit={(e) => { e.preventDefault(); void tao(); }}>
      <div className="flex items-start gap-3">
        <FileText size={20} className="mt-0.5 shrink-0" aria-hidden style={{ color: "var(--accent)" }} />
        <div className="min-w-0 flex-1">
          <h3 className="text-base font-semibold">{vanBan ? "Sửa" : "Soạn"} {ten}</h3>
          {goc && <p className="mt-0.5 text-[13px]" style={{ color: "var(--text-secondary)" }}>Đang sửa từ Bản {goc.so}. Cập nhật thì có thêm bản mới, bản cũ giữ nguyên.</p>}
          {!mau && !taiLoi && <p role="status" className="mt-0.5 text-[13px]" style={{ color: "var(--text-secondary)" }}>Đang tải mẫu văn bản…</p>}
        </div>
        <button ref={nutDong} type="button" onClick={() => void dong()} aria-label="Đóng thẻ" title="Đóng thẻ"
          className="-mr-1.5 -mt-1.5 inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-md outline-none hover:bg-[var(--bg-hover)] focus-visible:shadow-[var(--focus-ring)]">
          <X size={18} aria-hidden />
        </button>
      </div>
      {luuLoi && <p role="alert" className="mt-2 text-[13px]" style={{ color: "var(--danger-text)" }}>Chưa đóng được thẻ, bạn thử lại nhé.</p>}

      {taiLoi && (
        <div className="mt-3 flex flex-wrap items-center gap-3 text-sm" role="alert">
          <span>{taiLoi}</span>
          {!/chưa soạn được/.test(taiLoi) && <button type="button" className={nut} style={phu} onClick={() => { setTaiLoi(null); setLan((n) => n + 1); }}>Tải lại</button>}
        </div>
      )}

      {mau && kq && (
        <>
          <div className="mt-2 space-y-1 text-[13px] leading-normal" style={{ color: "var(--text-secondary)" }}>
            {mat && <p role="status" style={{ color: "var(--text-primary)" }}>Phần bạn đã điền trước đây không còn, vì nó chỉ được giữ trong thẻ trình duyệt cũ. Bạn điền lại giúp mình nhé.</p>}
            {tep && (
              <>
                <p style={{ color: "var(--text-primary)" }}><b className="font-semibold">{THEO_MAU}</b></p>
                <p>Bạn kiểm lại từng ô có dấu “Lấy từ file”{tep.scan ? " hoặc “Cần đối chiếu”" : ""}: bấm vào dấu để xem chỗ đó trong file.</p>
                {tep.canh_bao.map((c) => <p key={c}>{c}</p>)}
              </>
            )}
            <p>{tep ? "File đã được gửi lên máy chủ để đọc, máy chủ không lưu file. Từ đây, thông tin trong bảng chỉ nằm trên trình duyệt này." : "Thông tin bạn điền chỉ nằm trên trình duyệt này."}</p>
            {!luuDuoc && <p>Khi tạo, hệ thống chỉ ghi loại văn bản và thời điểm.</p>}
            <p>Nhập tên, số giấy tờ vào ô bên dưới, không cần gõ vào tin nhắn. Đóng tab là mất phần đang điền dở. {vanBan ? "Cập nhật" : "Tạo"} xong, file Word tự tải về máy bạn.{luuDuoc ? " Tạo xong, bạn có thể tự bấm lưu văn bản vào tài khoản." : ""}</p>
            {mau.ghi_chu_the.map((g) => <p key={g}>{g}</p>)}
            {dongMuc(mau.muc) && <p>{dongMuc(mau.muc)}.</p>}
            {!!goc?.thieu?.length && <p role="status" style={{ color: "var(--text-primary)" }}><b className="font-semibold">{NHAC_BEN_KIA}</b> Còn trống: {goc.thieu.join(", ")}.</p>}
            {ngoaiTep.length > 0 && <p role="status" style={{ color: "var(--text-primary)" }}>File chỉ mang theo thông tin có trong văn bản, nên bạn chọn lại giúp mình: {ngoaiTep.join(", ")}.</p>}
            {matO && <p role="status" style={{ color: "var(--text-primary)" }}>Mẫu đã cập nhật từ lúc bạn tạo văn bản.{matO.length ? ` Mẫu mới không còn mục: ${matO.join(", ")}.` : ""}</p>}
          </div>

          {!!tep?.dieu_khoan.length && <NgoaiMau ds={tep.dieu_khoan} />}
          {khay.length > 0 && <KhayGiu mau={mau} khay={khay} v={ban.v} hien={hien} onDien={(id, m) => { sua(id, m.chu); botKhay(uid, chatId, [m]); }} onBo={(m) => botKhay(uid, chatId, [m])} />}

          <fieldset id={`${gid}${VAI_TRO}`} data-truong={VAI_TRO} className="mt-3 min-w-0" aria-describedby={daBam && kq.thieu.includes(VAI_TRO) ? `${gid}${VAI_TRO}-loi` : undefined}>
            <legend className="text-sm font-medium">Bạn là bên nào?<BatBuoc /></legend>
            <div className="mt-1.5 flex flex-wrap gap-2">
              {mau.vai_tro.map((r) => (
                <LuaChonRadio key={r.ma} name={`${gid}-vt`} ma={r.ma} ten={r.ten} chon={ban.vai_tro === r.ma} onChon={chonVaiTro} />
              ))}
            </div>
            {daBam && kq.thieu.includes(VAI_TRO) && <Loi id={`${gid}${VAI_TRO}-loi`}>Bạn chọn giúp mình là bên nào.</Loi>}
          </fieldset>

          {/* Số cột theo bề ngang của thẻ, không theo màn hình: thẻ hẹp lại khi mở khung xem trước */}
          <div className="@container">
            {nhom.map((n) => {
              const khoa = `${n.ten}${n.ben ?? ""}`, mo = !!moNhom[khoa], gap = n.o.filter(dangGap), an = mo ? [] : gap.filter((t) => !daGo[t.id]);
              const hienRa = n.o.filter((t) => !an.includes(t)), ca = caHang(hienRa), oGap = mo ? gap : an;
              const tenO = oGap.map((t) => t.ten[0].toLowerCase() + t.ten.slice(1)).join(", ");
              return (
                <section key={khoa} aria-label={n.ten} className="mt-3 pt-3" style={{ borderTop: "1px solid var(--border)" }}>
                  <h4 className="text-[15px] font-semibold">{n.ten}{n.ben && n.ben === ban.vai_tro ? " (bạn)" : ""}</h4>
                  <div className="mt-1.5 grid gap-x-4 gap-y-2.5 @md:grid-cols-2">
                    {hienRa.map((t) => (
                      <O key={t.id} t={t} goc={gid} ban={ban} x={x} ca={ca.has(t.id)}
                        loi={kq.loi[t.id] && (cham[t.id] || daBam || t.tran || t.khong_qua || t.xet_chu || t.kieu === "chon") ? kq.loi[t.id] : daBam && kq.thieu.includes(t.id) ? "Mục này cần điền." : undefined}
                        nhac={nhacO(t)} onSua={sua} daGo={!!daGo[t.id]} getToken={getToken} onDaXem={doiChieu.includes(t.id) ? daXem : undefined} onRoi={(id) => setCham((c) => (c[id] ? c : { ...c, [id]: true }))} />
                    ))}
                  </div>
                  {oGap.length > 0 && (
                    <button type="button" aria-expanded={mo} onClick={() => batTatNhom(khoa, !mo, oGap)}
                      className="-mx-2 mt-1 min-h-9 scroll-mb-32 rounded-lg px-2 py-1.5 text-left text-sm outline-none hover:bg-[var(--bg-hover)] focus-visible:shadow-[var(--focus-ring)] any-pointer-coarse:min-h-10"
                      style={{ color: "var(--accent)" }}>
                      {mo ? <>Thu gọn<span className="sr-only">: {tenO}</span></> : `+ Thêm thông tin (${oGap.length}): ${tenO}`}
                    </button>
                  )}
                </section>
              );
            })}
          </div>

          {/* Dính ở đáy vùng cuộn của hội thoại, phía trên ô chat. Ô nhập có scroll-margin nên được đưa lên trên thanh này khi nhận tiêu điểm. */}
          <div data-thanh-tao className="sticky bottom-0 z-[5] -mx-4 -mb-4 mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 rounded-b-xl px-4 py-3 sm:-mx-5 sm:-mb-5 sm:px-5"
            style={{ borderTop: "1px solid var(--border)", background: "var(--bg-surface)" }}>
            <button type="submit" disabled={dangTao} className={nut} style={chinh}>{vanBan ? "Cập nhật" : "Tạo văn bản"}</button>
            <p aria-live="polite" className="min-w-0 flex-1 basis-40 text-sm" style={{ color: bao?.loi ? "var(--danger-text)" : !con && !bao ? "var(--ok-text)" : "var(--text-secondary)" }}>
              {bao?.chu ?? tienDo}
            </p>
          </div>
        </>
      )}
    </form>
  );
}

/** Các giá trị lấy ra từ tin nhắn, chờ người dùng bấm vào đúng ô. */
function KhayGiu({ mau, khay, v, hien, onDien, onBo }: {
  mau: MauVanBan; khay: MucKhay[]; v: Record<string, string>; hien: TruongMau[]; onDien: (id: string, m: MucKhay) => void; onBo: (m: MucKhay) => void;
}) {
  const nhan = (t: TruongMau) => { const ben = mau.vai_tro.find((r) => r.ma === t.ben)?.ten; return ben ? `${ben}: ${t.ten.toLowerCase()}` : t.ten; };
  /** Ô chưa hiện thì nói cách làm nó hiện, không tự đổi lựa chọn khác. */
  const cachHien = (t: TruongMau) => Object.entries(t.khi?.bang ?? {}).map(([k, ma]) => {
    const o = mau.truong.find((x) => x.id === k);
    return `Ô ${t.ten.toLowerCase()} hiện ra khi bạn chọn “${o?.lua_chon?.find((c) => c.ma === ma)?.ten ?? ma}” ở mục ${o?.ten.toLowerCase() ?? k}.`;
  }).join(" ");
  return (
    <section aria-label="Thông tin lấy từ tin nhắn" className="mt-4 rounded-lg px-3.5 py-3" style={{ background: "var(--bg-hover)" }}>
      <h4 className="text-sm font-semibold">Thông tin lấy từ tin nhắn của bạn</h4>
      <p className="mt-0.5 text-[13px]" style={{ color: "var(--text-secondary)" }}>Bấm để điền vào đúng ô.</p>
      <ul className="mt-1">
        {khay.map((m) => {
          const os = oNhan(mau, m.loai), an = os.filter((t) => !hien.some((h) => h.id === t.id));
          return (
            <li key={`${m.loai}${m.cua}${m.chu}`} className="py-2 text-sm">
              <span style={{ color: "var(--text-secondary)" }}>{TEN_LOAI[m.loai][0].toUpperCase() + TEN_LOAI[m.loai].slice(1)}:</span> <b className="break-words font-semibold">{m.chu}</b>
              {!os.length && <span className="block text-[13px]" style={{ color: "var(--text-secondary)" }}>Mẫu này không có ô cho {TEN_LOAI[m.loai]}.</span>}
              {an.map((t) => <span key={t.id} className="block text-[13px]" style={{ color: "var(--text-secondary)" }}>{cachHien(t)}</span>)}
              <span className="mt-1.5 flex flex-wrap gap-2">
                {os.filter((t) => !an.includes(t)).map((t) => (
                  <button key={t.id} type="button" className={nut} style={phu} onClick={() => onDien(t.id, m)}>{nhan(t)}{(v[t.id] ?? "").trim() ? " (thay giá trị đang có)" : ""}</button>
                ))}
                <button type="button" className={nut} style={{ color: "var(--text-secondary)" }} onClick={() => onBo(m)} aria-label={`Bỏ ${TEN_LOAI[m.loai]} này`}>Bỏ</button>
              </span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

/** Điều khoản trong file mà mẫu không có: chép nguyên văn để người dùng biết, không đưa vào văn bản. */
function NgoaiMau({ ds }: { ds: { nhan: string; chu: string }[] }) {
  return (
    <details className="mt-3 rounded-lg px-3.5 py-2.5 text-sm" style={{ background: "var(--bg-hover)" }}>
      <summary className="min-h-9 cursor-pointer content-center rounded font-medium outline-none focus-visible:shadow-[var(--focus-ring)]">{ds.length} điều khoản trong file mà mẫu không có</summary>
      <p className="mt-1 text-[13px]" style={{ color: "var(--text-secondary)" }}>Các đoạn dưới đây chép nguyên văn từ file và không được đưa vào văn bản mới.</p>
      <ul className="mt-1.5 space-y-2">
        {ds.map((d, i) => <li key={i} className="whitespace-pre-line break-words border-l-2 pl-3" style={{ borderColor: "var(--border-strong)" }}>{d.chu}</li>)}
      </ul>
    </details>
  );
}

/** Dấu nguồn của ô lấy từ file: bấm để xem ảnh trang gốc (bản scan) hoặc đoạn trích. */
function NguonTep({ t, id, tep, getToken, onDaXem }: { t: TruongMau; id: string; tep: NonNullable<BanCat["tep"]>; getToken: () => Promise<string | null>; onDaXem?: (id: string) => void }) {
  const [mo, setMo] = useState(false), [anh, setAnh] = useState<string | null | undefined>(undefined), khoa = tep.anh[t.id];
  useEffect(() => {
    if (!mo || !khoa) return;
    let song = true, url: string | null = null;
    void anhO(getToken, tep.draft_id, khoa).then((u) => { url = u; if (song) setAnh(u); else if (u) URL.revokeObjectURL(u); });
    return () => { song = false; if (url) URL.revokeObjectURL(url); setAnh(undefined); };
  }, [mo, khoa, tep.draft_id, getToken]);
  const nhan = onDaXem ? "Cần đối chiếu" : NHAN_NGUON.tep, vien = "inline-flex min-h-7 items-center rounded px-2 py-0.5 text-xs font-normal outline-none focus-visible:shadow-[var(--focus-ring)] any-pointer-coarse:min-h-10";
  return (
    <>
      <button type="button" id={`${id}-nguon`} aria-expanded={mo} aria-label={`${nhan}: ${t.ten}. ${mo ? "Ẩn" : "Xem"} chỗ này trong file`} onClick={() => setMo((x) => !x)} className={`${vien} underline decoration-dotted underline-offset-2`}
        style={onDaXem ? { background: "var(--danger-bg)", border: "1px solid var(--danger-border)", color: "var(--danger-text)" } : { background: "var(--bg-hover)", color: "var(--text-secondary)" }}>{nhan}</button>
      {onDaXem && <button type="button" onClick={() => onDaXem(t.id)} aria-label={`Đã đúng: ${t.ten}`} className={`${vien} font-medium`} style={phu}>Đã đúng</button>}
      {mo && (
        <span role="group" aria-label={`Trong file: ${t.ten}`} className="block w-full min-w-0 rounded-lg px-3 py-2 text-[13px] font-normal leading-normal" style={{ background: "var(--bg-hover)", color: "var(--text-primary)" }}>
          {/* eslint-disable-next-line @next/next/no-img-element -- object URL trong bộ nhớ trang, next/image không tối ưu được */}
          {anh && <img src={anh} alt={`Trang gốc quanh mục ${t.ten}, có khung quanh chỗ lấy giá trị`} className="mb-1.5 block max-w-full rounded" />}
          {khoa && anh === undefined && <span role="status" className="block">Đang tải ảnh trang gốc…</span>}
          {khoa && anh === null && <span className="block" style={{ color: "var(--text-secondary)" }}>Ảnh trang gốc đã hết hạn lưu tạm. Bạn so với bản giấy, hoặc gửi lại file.</span>}
          <span className="block break-words">Trong file: “{tep.trich[t.id]}”</span>
        </span>
      )}
    </>
  );
}

const BatBuoc = () => <><span aria-hidden style={{ color: "var(--danger-text)" }}> *</span><span className="sr-only"> (bắt buộc)</span></>;
const Loi = ({ id, children }: { id: string; children: React.ReactNode }) => (
  <p id={id} role="alert" className="mt-1 text-[13px] leading-normal" style={{ color: "var(--danger-text)" }}>{children}</p>
);

function LuaChonRadio({ name, ma, ten, giai_thich, chon, onChon }: {
  name: string; ma: string; ten: string; giai_thich?: string; chon: boolean; onChon: (ma: string) => void;
}) {
  return (
    <label className={`flex min-h-9 min-w-0 max-w-full cursor-pointer items-start gap-2 rounded-lg px-2.5 py-[7px] text-sm any-pointer-coarse:min-h-10 any-pointer-coarse:py-[9px] ${giai_thich ? "" : "self-start"}`}
      style={{ border: `1px solid ${chon ? "var(--accent)" : "var(--border-strong)"}`, background: chon ? "var(--accent-light)" : "transparent" }}>
      <input type="radio" name={name} value={ma} checked={chon} onChange={() => onChon(ma)} aria-labelledby={`${name}-${ma}-ten`} aria-describedby={giai_thich ? `${name}-${ma}` : undefined}
        className="mt-0.5 h-4 w-4 shrink-0 scroll-mb-40 scroll-mt-12 accent-[var(--accent)]" />
      <span className="min-w-0">
        <span id={`${name}-${ma}-ten`}>{ten}</span>
        {giai_thich && <span id={`${name}-${ma}`} className="mt-0.5 block text-[13px] leading-normal" style={{ color: "var(--text-secondary)" }}>{giai_thich}</span>}
      </span>
    </label>
  );
}

/** Một ô: nhãn, nhãn nguồn, ô nhập, dòng phụ (đổi đơn vị, đọc số), nhắc, lỗi. */
function O({ t, goc, ban, x, ca, loi, nhac, onSua, onRoi, daGo, getToken, onDaXem }: {
  t: TruongMau; goc: string; /** Chiếm cả hàng. */ ca: boolean; ban: BanCat; x: Record<string, string>; loi?: string; nhac?: string;
  onSua: (id: string, g: string) => void; onRoi: (id: string) => void; daGo: boolean; getToken: () => Promise<string | null>; /** Có khi ô lấy từ bản scan và chưa ai đối chiếu. */ onDaXem?: (id: string) => void;
}) {
  const cot = ca ? "@md:col-span-2" : "";
  const id = `${goc}${t.id}`, g = ban.v[t.id] ?? "", nguon = ban.nguon[t.id];
  const tep = ban.tep, dau = (chu: string) => <span className="rounded px-1.5 py-0.5 text-xs font-normal" style={{ background: "var(--bg-hover)", color: "var(--text-secondary)" }}>{chu}</span>;
  const nhanNguon = nguon && g ? (nguon === "tep" && tep ? <NguonTep t={t} id={id} tep={tep} getToken={getToken} onDaXem={onDaXem} /> : dau(NHAN_NGUON[nguon]))
    : tep && !g && !daGo ? dau(tep.chua_xn.includes(t.id) ? "Chữ viết tay chưa xác nhận" : "Chưa thấy trong file") : null;
  if (t.tinh) {
    const n = tinhRa(t, x);
    return (
      <div id={id} data-truong={t.id} role="group" aria-label={t.ten} className={`min-w-0 ${cot}`}>
        <p className="mb-1 text-sm font-medium">{t.ten}</p>
        <p aria-live="polite" className="flex min-h-10 flex-col justify-center text-sm">
          {n === null ? <span style={{ color: "var(--text-secondary)" }}>App tự tính khi có đủ hai số tiền.</span>
            : <><span>{chamNghin(String(n))} đồng</span><span className="text-[13px]" style={{ color: "var(--text-secondary)" }}>App tự tính. Bạn kiểm tra lại giúp mình.</span></>}
        </p>
      </div>
    );
  }
  const moc = t.tu_ngay && x[t.tu_ngay] && x[t.id] ? `Dự kiến đến hạn ngày ${vietNgay(congThang(x[t.tu_ngay], Number(x[t.id])))}.` : null;
  const phuChu = t.kieu === "tien" && x[t.id] ? bangChu(Number(x[t.id]))
    : t.kieu === "phan_tram" && x[t.id] ? `Tức ${vietSo(Number(x[t.id]))}%/năm, ${vietSo(Number(x[t.id]) / 12)}%/tháng.`
    : t.tran ? `Tối đa ${vietSo(t.tran.nguong)}${t.tran.don_vi}, ${t.tran.can_cu}.` : t.giai_thich ?? moc;
  const moTa = [phuChu && `${id}-phu`, nhac && `${id}-nhac`, loi && `${id}-loi`].filter(Boolean).join(" ") || undefined;
  const duoi = (
    <>
      {phuChu && <p id={`${id}-phu`} className="mt-1 text-[13px]" style={{ color: "var(--text-secondary)" }}>{phuChu}</p>}
      {nhac && !loi && <p id={`${id}-nhac`} role="status" className="mt-1 text-[13px] leading-normal" style={{ color: "var(--text-secondary)" }}>Lưu ý: {nhac}</p>}
      {loi && <Loi id={`${id}-loi`}>{loi}</Loi>}
    </>
  );

  if (t.kieu === "chon") {
    // Có giải thích thì xếp cột đều nhau, tối đa ba cột; bốn lựa chọn thì hai cột cho khỏi lẻ
    const cotDeu = t.lua_chon!.some((c) => c.giai_thich) ? { gridTemplateColumns: `repeat(auto-fit, minmax(min(100%, max(12.5rem, ${t.lua_chon!.length === 4 ? 40 : 30}%)), 1fr))` } : undefined;
    return (
      <fieldset id={id} data-truong={t.id} className={`min-w-0 ${cot}`} aria-describedby={moTa}>
        <legend className="text-sm font-medium">{t.ten}{t.bat_buoc && <BatBuoc />}{!tep && <> {nhanNguon}</>}</legend>
        {tep && nhanNguon && <div className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1">{nhanNguon}</div>}
        <div className={`mt-1 gap-2 ${cotDeu ? "grid" : "flex flex-wrap"}`} style={cotDeu}>
          {t.lua_chon!.map((c) => <LuaChonRadio key={c.ma} name={id} {...c} chon={g === c.ma} onChon={(ma) => onSua(t.id, ma)} />)}
        </div>
        {duoi}
      </fieldset>
    );
  }

  const ngay = t.kieu === "ngay";
  const so = ["tien", "ngay", "thang", "so", "nam", "can_cuoc", "so_tai_khoan"].includes(t.kieu);
  const input = (
    <input id={`${id}-o`} type="text" value={ngay && /^\d{4}-/.test(g) ? vietNgay(g) : g} maxLength={t.kieu === "chu" ? 200 : 30} autoComplete="off" spellCheck={false}
      inputMode={so ? "numeric" : t.kieu === "phan_tram" ? "decimal" : t.kieu === "dien_thoai" ? "tel" : undefined}
      placeholder={ngay ? "dd/mm/yyyy" : t.goi_nhap} aria-required={t.bat_buoc || undefined} aria-invalid={loi ? true : undefined} aria-describedby={moTa}
      onChange={(e) => onSua(t.id, ngay ? goNgay(e.target.value, g) : t.kieu === "tien" && /^[\d.\s]*$/.test(e.target.value) ? chamNghin(e.target.value) : e.target.value)}
      onBlur={() => {
        const iso = ngay ? ngayISO(g) : null;                 // "5/1/2027" → "05/01/2027"
        if (iso && vietNgay(iso) !== g) onSua(t.id, vietNgay(iso));
        onRoi(t.id);
      }} className={`${oNhap} ${ngay ? "pr-11" : ""}`}
      style={{ background: "var(--bg-input)", border: `1px solid ${loi ? "var(--danger-text)" : "var(--border-strong)"}`, color: "var(--text-primary)" }} />
  );
  return (
    <div id={id} data-truong={t.id} className={`min-w-0 ${cot}`}>
      <div className="mb-1 flex flex-wrap items-center gap-x-2 gap-y-1">
        <label htmlFor={`${id}-o`} className="text-sm font-medium">{t.ten}{t.bat_buoc && <BatBuoc />}</label>
        {nhanNguon}
      </div>
      {t.kieu === "phan_tram" ? (
        <div className="flex gap-2">
          {input}
          <select aria-label="Lãi tính theo" value={ban.v[kyLai(t.id)] === "thang" ? "thang" : "nam"} onChange={(e) => onSua(kyLai(t.id), e.target.value)}
            className={`${oNhap} !w-auto shrink-0`} style={{ background: "var(--bg-input)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" }}>
            <option value="nam">% một năm</option>
            <option value="thang">% một tháng</option>
          </select>
        </div>
      ) : ngay ? (
        <div className="relative">
          {input}
          <LichChonNgay ten={t.ten} iso={x[t.id] ?? ""} gioiHan={gioiHanNgay(t, x, homNay())} onChon={(iso) => onSua(t.id, iso && vietNgay(iso))} />
        </div>
      ) : input}
      {duoi}
    </div>
  );
}
