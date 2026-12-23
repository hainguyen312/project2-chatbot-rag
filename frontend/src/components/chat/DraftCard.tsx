"use client";
/**
 * Thẻ soạn thảo trong tin nhắn (docs/specs/drafting-v1/03-thiet-ke.md mục 4): câu làm rõ, thẻ điền, câu hỏi đóng thẻ.
 * Giá trị người dùng điền chỉ ở state của thẻ và sessionStorage; các hàm báo ra ngoài (onPatch, onPick…) chỉ mang mã thẻ và trạng thái.
 */
import { useEffect, useId, useMemo, useRef, useState } from "react";
import { FileText, X } from "lucide-react";
import { bangChu } from "@/lib/draft-build";
import {
  HAI_NAM_SINH, NHAN_NGUON, VAI_TRO, catBan, chamNghin, conThieu, congThang, dienBoNho, dienSan, docBan, hieuLuc, homNay, kiem, kyLai, oDauTien,
  readMemory, vietNgay, vietSo, xoaBan, type BanCat, type BoNho, type MauVanBan, type TruongMau,
} from "@/lib/draft-form";
import { HOI_BO, HOI_DONG, type DraftCard } from "@/lib/drafting";

export type DraftHandlers = {
  uid: string;
  getToken: () => Promise<string | null>;
  busy: boolean;
  /** Mã thẻ điền đang mở trong cuộc trò chuyện (tối đa một). */
  openId: string | null;
  /** Đổi trạng thái thẻ điền; false: chưa lưu được. */
  onPatch: (id: string, doi: Partial<DraftCard>) => Promise<boolean>;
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
const oNhap = "min-h-10 w-full min-w-0 rounded-lg px-3 py-2 text-base outline-none focus:shadow-[var(--focus-ring)] sm:text-sm [.dark_&]:[color-scheme:dark]";

export function DraftCardView({ card, content, ...h }: { card: DraftCard; content: string } & DraftHandlers) {
  if (card.the === "lam_ro") return <Question card={card} content={content} {...h} />;
  if (card.the === "huy") return <CloseQuestion card={card} {...h} />;
  if (card.cho && card.trang_thai === "dang_dien")
    return (
      <Hoi loi={HOI_BO} nhan="Bỏ bản đang điền?">
        <button type="button" disabled={h.busy} className={nut} style={chinh} onClick={() => h.onReplace(card.id, false)}>Giữ lại</button>
        <button type="button" disabled={h.busy} className={nut} style={phu} onClick={() => h.onReplace(card.id, true)}>Bỏ bản đang điền</button>
      </Hoi>
    );
  return <FillCard card={card} {...h} />;
}

function Hoi({ loi, nhan, children }: { loi: string; nhan: string; children?: React.ReactNode }) {
  return (
    <div className="w-fit max-w-full rounded-xl px-4 py-3 md:max-w-[85%]" role="group" aria-label={nhan} style={khung}>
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

function FillCard({ card, uid, getToken, openId, onPatch }: { card: DraftCard } & DraftHandlers) {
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
  const [daBam, setDaBam] = useState(false);
  const [xong, setXong] = useState(false);
  /** Bản giữ trong bộ nhớ trang sau khi đóng, cho [Hoàn tác]; sessionStorage đã xoá. */
  const [giu, setGiu] = useState<BanCat | null>(null);
  const [luuLoi, setLuuLoi] = useState(false);
  const ten = card.ten ?? "văn bản";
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

  useEffect(() => { if (mo && mau) catBan(uid, card.id, ban); }, [mo, mau, uid, card.id, ban]);

  const nay = homNay();
  const kq = useMemo(() => (mau ? kiem(mau, ban, nay) : null), [mau, ban, nay]);
  const { hien, x } = useMemo(() => (mau ? hieuLuc(mau, ban.v) : { hien: [] as TruongMau[], x: {} as Record<string, string> }), [mau, ban.v]);
  const con = kq ? conThieu(kq) : 0;

  const sua = (id: string, g: string) => {
    setXong(false);
    setBan((b) => { const nguon = { ...b.nguon }; delete nguon[id]; return { ...b, v: { ...b.v, [id]: g }, nguon }; });
  };
  const chonVaiTro = (ma: string) => { setXong(false); setBan((b) => (mau ? dienBoNho(mau, nho, { ...b, vai_tro: ma }) : b)); };

  async function dong() {
    const cu = ban;
    setGiu(cu); setLuuLoi(false);
    chuyen.current = true;
    if (await onPatch(card.id, { trang_thai: "huy" })) xoaBan(uid, card.id);
    else { chuyen.current = false; setLuuLoi(true); }
  }
  async function hoanTac() {
    if (!giu) return;
    catBan(uid, card.id, giu); setBan(giu);
    chuyen.current = true;
    if (await onPatch(card.id, { trang_thai: "dang_dien" })) setGiu(null);
    else { chuyen.current = false; xoaBan(uid, card.id); setLuuLoi(true); }
  }
  function tao() {
    if (!mau || !kq) return;
    setDaBam(true);
    const id = oDauTien(mau, kq);
    if (!id) { setXong(true); return; }
    const khu = document.getElementById(`${gid}${id}`);
    const o = khu?.querySelector<HTMLElement>("input:checked") ?? khu?.querySelector<HTMLElement>("input, select");
    o?.focus();
    khu?.scrollIntoView({ block: "center" });
  }

  if (!mo) {
    return (
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2 text-sm" style={{ color: "var(--text-secondary)" }} role="status">
        <span>{card.trang_thai === "huy" ? `Đã đóng thẻ soạn ${ten}.` : `Đã tạo ${ten}.`}</span>
        {giu && !openId && <button ref={nutHoanTac} type="button" className={nut} style={phu} onClick={() => void hoanTac()}>Hoàn tác</button>}
        {luuLoi && <span style={{ color: "var(--danger-text)" }}>Chưa lưu được, bạn thử lại nhé.</span>}
      </div>
    );
  }

  const nhom: { ten: string; ben?: string; o: TruongMau[] }[] = [];
  for (const t of hien) {
    const cuoi = nhom.at(-1);
    if (!cuoi || t.nhom || cuoi.ben !== t.ben) nhom.push({ ten: t.nhom ?? mau?.vai_tro.find((r) => r.ma === t.ben)?.ten ?? "", ben: t.ben, o: [t] });
    else cuoi.o.push(t);
  }
  const tienDo = con ? `Còn ${con} mục cần điền` : "Đã đủ thông tin cần điền";

  return (
    <form id={`draft-${card.id}`} noValidate autoComplete="off" aria-label={`Soạn ${ten}`} className="scroll-mt-4 rounded-xl p-4 sm:p-5" style={khung}
      onSubmit={(e) => { e.preventDefault(); tao(); }}>
      <div className="flex items-start gap-3">
        <FileText size={20} className="mt-0.5 shrink-0" aria-hidden style={{ color: "var(--accent)" }} />
        <div className="min-w-0 flex-1">
          <h3 className="text-base font-semibold">Soạn {ten}</h3>
          <p className="mt-0.5 text-[13px]" style={{ color: con ? "var(--text-secondary)" : "var(--ok-text)" }}>{mau ? tienDo : "Đang tải mẫu văn bản…"}</p>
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
          <div className="mt-3 space-y-1.5 text-[13px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>
            {mat && <p role="status" style={{ color: "var(--text-primary)" }}>Phần bạn đã điền trước đây không còn, vì nó chỉ được giữ trong thẻ trình duyệt cũ. Bạn điền lại giúp mình nhé.</p>}
            <p>Nhập tên, số giấy tờ vào ô bên dưới, không cần gõ vào tin nhắn. Thông tin chỉ nằm trên trình duyệt này và mất khi bạn đóng thẻ trình duyệt.</p>
            {mau.ghi_chu_the.map((g) => <p key={g}>{g}</p>)}
            {mau.muc !== "da_duyet" && <p>Mẫu {mau.muc === "nhap" ? "nháp" : "thử nghiệm"}, chưa được người có chuyên môn luật duyệt.</p>}
          </div>

          <fieldset id={`${gid}${VAI_TRO}`} data-truong={VAI_TRO} className="mt-5 min-w-0" aria-describedby={daBam && kq.thieu.includes(VAI_TRO) ? `${gid}${VAI_TRO}-loi` : undefined}>
            <legend className="text-sm font-medium">Bạn là bên nào?<BatBuoc /></legend>
            <div className="mt-2 grid gap-2 sm:grid-cols-2">
              {mau.vai_tro.map((r) => (
                <LuaChonRadio key={r.ma} name={`${gid}-vt`} ma={r.ma} ten={r.ten} chon={ban.vai_tro === r.ma} onChon={chonVaiTro} />
              ))}
            </div>
            {daBam && kq.thieu.includes(VAI_TRO) && <Loi id={`${gid}${VAI_TRO}-loi`}>Bạn chọn giúp mình là bên nào.</Loi>}
          </fieldset>

          {nhom.map((n) => (
            <section key={`${n.ten}${n.ben ?? ""}`} aria-label={n.ten} className="mt-6 pt-5" style={{ borderTop: "1px solid var(--border)" }}>
              <h4 className="text-[15px] font-semibold">{n.ten}{n.ben && n.ben === ban.vai_tro ? " (bạn)" : ""}</h4>
              <div className="mt-3 grid gap-x-4 gap-y-4 sm:grid-cols-2">
                {n.o.map((t) => (
                  <O key={t.id} t={t} goc={gid} ban={ban} x={x}
                    loi={kq.loi[t.id] && (cham[t.id] || daBam || t.tran) ? kq.loi[t.id] : daBam && kq.thieu.includes(t.id) ? "Mục này cần điền." : undefined}
                    nhac={kq.nhac[t.id] ?? (t.tu_bo_nho === "nam_sinh" && nho.hai_nam_sinh && t.ben === ban.vai_tro && !ban.v[t.id] ? HAI_NAM_SINH : undefined)}
                    onSua={sua} onRoi={(id) => setCham((c) => (c[id] ? c : { ...c, [id]: true }))} />
                ))}
              </div>
            </section>
          ))}

          <div className="mt-6 flex flex-wrap items-center gap-x-4 gap-y-3 pt-4" style={{ borderTop: "1px solid var(--border)" }}>
            <button type="submit" className={nut} style={chinh}>Tạo văn bản</button>
            <p aria-live="polite" className="text-sm" style={{ color: "var(--text-secondary)" }}>
              {xong ? "Đã đủ thông tin. Phần xem trước và tải văn bản đang được làm; những gì bạn điền vẫn giữ trên trình duyệt này." : tienDo}
            </p>
          </div>
        </>
      )}
    </form>
  );
}

const BatBuoc = () => <><span aria-hidden style={{ color: "var(--danger-text)" }}> *</span><span className="sr-only"> (bắt buộc)</span></>;
const Loi = ({ id, children }: { id: string; children: React.ReactNode }) => (
  <p id={id} role="alert" className="mt-1.5 text-[13px] leading-relaxed" style={{ color: "var(--danger-text)" }}>{children}</p>
);

function LuaChonRadio({ name, ma, ten, giai_thich, chon, onChon }: {
  name: string; ma: string; ten: string; giai_thich?: string; chon: boolean; onChon: (ma: string) => void;
}) {
  return (
    <label className="flex min-h-10 cursor-pointer items-start gap-2.5 rounded-lg px-3 py-2.5 text-sm"
      style={{ border: `1px solid ${chon ? "var(--accent)" : "var(--border-strong)"}`, background: chon ? "var(--accent-light)" : "transparent" }}>
      <input type="radio" name={name} value={ma} checked={chon} onChange={() => onChon(ma)} aria-labelledby={`${name}-${ma}-ten`} aria-describedby={giai_thich ? `${name}-${ma}` : undefined}
        className="mt-0.5 h-4 w-4 shrink-0 accent-[var(--accent)]" />
      <span className="min-w-0">
        <span id={`${name}-${ma}-ten`}>{ten}</span>
        {giai_thich && <span id={`${name}-${ma}`} className="mt-0.5 block text-[13px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>{giai_thich}</span>}
      </span>
    </label>
  );
}

/** Một ô: nhãn, nhãn nguồn, ô nhập, dòng phụ (đổi đơn vị, đọc số), nhắc, lỗi. */
function O({ t, goc, ban, x, loi, nhac, onSua, onRoi }: {
  t: TruongMau; goc: string; ban: BanCat; x: Record<string, string>; loi?: string; nhac?: string;
  onSua: (id: string, g: string) => void; onRoi: (id: string) => void;
}) {
  const id = `${goc}${t.id}`, g = ban.v[t.id] ?? "", nguon = ban.nguon[t.id];
  const nhanNguon = nguon && g && (
    <span className="rounded px-1.5 py-0.5 text-xs" style={{ background: "var(--bg-hover)", color: "var(--text-secondary)" }}>{NHAN_NGUON[nguon]}</span>
  );
  const moc = t.tu_ngay && x[t.tu_ngay] && x[t.id] ? `Dự kiến đến hạn ngày ${vietNgay(congThang(x[t.tu_ngay], Number(x[t.id])))}.` : null;
  const phuChu = t.kieu === "tien" && x[t.id] ? bangChu(Number(x[t.id]))
    : t.kieu === "phan_tram" && x[t.id] ? `Tức ${vietSo(Number(x[t.id]))}%/năm, ${vietSo(Number(x[t.id]) / 12)}%/tháng.`
    : t.kieu === "ngay" && x[t.id] ? `Ngày ${vietNgay(x[t.id])}`          // ô ngày hiện theo ngôn ngữ trình duyệt, có khi là tháng/ngày
    : t.tran ? `Tối đa ${vietSo(t.tran.nguong)}${t.tran.don_vi}, ${t.tran.can_cu}.` : moc;
  const moTa = [phuChu && `${id}-phu`, nhac && `${id}-nhac`, loi && `${id}-loi`].filter(Boolean).join(" ") || undefined;
  const duoi = (
    <>
      {phuChu && <p id={`${id}-phu`} className="mt-1 text-[13px]" style={{ color: "var(--text-secondary)" }}>{phuChu}</p>}
      {nhac && !loi && <p id={`${id}-nhac`} role="status" className="mt-1.5 text-[13px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>Lưu ý: {nhac}</p>}
      {loi && <Loi id={`${id}-loi`}>{loi}</Loi>}
    </>
  );

  if (t.kieu === "chon") {
    const dai = t.lua_chon!.some((c) => c.giai_thich) || t.lua_chon!.length > 2;
    return (
      <fieldset id={id} data-truong={t.id} className="min-w-0 sm:col-span-2" aria-describedby={moTa}>
        <legend className="text-sm font-medium">{t.ten}{t.bat_buoc && <BatBuoc />} {nhanNguon}</legend>
        <div className={`mt-2 grid gap-2 ${dai ? "" : "sm:grid-cols-2"}`}>
          {t.lua_chon!.map((c) => <LuaChonRadio key={c.ma} name={id} {...c} chon={g === c.ma} onChon={(ma) => onSua(t.id, ma)} />)}
        </div>
        {duoi}
      </fieldset>
    );
  }

  const so = ["tien", "thang", "so", "nam", "can_cuoc", "so_tai_khoan"].includes(t.kieu);
  const input = (
    <input id={`${id}-o`} type={t.kieu === "ngay" ? "date" : "text"} value={g} maxLength={t.kieu === "chu" ? 200 : 30} autoComplete="off" spellCheck={false}
      inputMode={so ? "numeric" : t.kieu === "phan_tram" ? "decimal" : t.kieu === "dien_thoai" ? "tel" : undefined}
      placeholder={t.goi_nhap} aria-required={t.bat_buoc || undefined} aria-invalid={loi ? true : undefined} aria-describedby={moTa}
      onChange={(e) => onSua(t.id, t.kieu === "tien" && /^[\d.\s]*$/.test(e.target.value) ? chamNghin(e.target.value) : e.target.value)}
      onBlur={() => onRoi(t.id)} className={oNhap}
      style={{ background: "var(--bg-input)", border: `1px solid ${loi ? "var(--danger-text)" : "var(--border-strong)"}`, color: "var(--text-primary)" }} />
  );
  const rong = t.kieu === "chu" && !t.tu_bo_nho;
  return (
    <div id={id} data-truong={t.id} className={`min-w-0 ${rong ? "sm:col-span-2" : ""}`}>
      <div className="mb-1.5 flex flex-wrap items-center gap-x-2 gap-y-1">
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
      ) : input}
      {duoi}
    </div>
  );
}
