"use client";
/** "Lịch sử soạn thảo": loại văn bản và thời điểm tạo (docs/specs/drafting-v1/03-thiet-ke.md mục 14). Bên dưới là khối riêng "Văn bản của tôi" cho
 *  tài khoản còn văn bản đã lưu theo cờ cũ (mục 12); tắt cờ lưu vẫn xem, tải và xoá được.
 *  Tài khoản không có mục này (cùng điều kiện với thanh bên) thì trang không nói gì về nó, chỉ đưa về trang hỏi đáp. */
import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, Download, Eye, FileText, Moon, Pencil, Sun, Trash2 } from "lucide-react";
import { AuthButton } from "@/components/auth/AuthButton";
import { DraftPanel, HoiThieu } from "@/components/chat/DraftDoc";
import { SAO_LUU, useMoDaLuu } from "@/components/chat/DraftLuu";
import { HopThoai, chinh, nguy, nut, phu } from "@/components/chat/HopThoai";
import { useAuth } from "@/hooks/useAuth";
import { useThemeMode } from "@/hooks/useThemeMode";
import { datTep } from "@/lib/draft-lich-su";
import { docVanBan, moiVanBan } from "@/lib/draft-doc";
import { banDangGiu, chuLoi, duocSoan, hienMuc, trang, useTinhTrang, xoaDaLuu, type DongLuu, type LayToken } from "@/lib/draft-luu";
import { type DraftFile } from "@/lib/drafting";
import { LichSu } from "./LichSu";

const luc = (s: string) => new Date(s).toLocaleString("vi-VN", { hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit", year: "numeric" });

export default function DocumentsPage() {
  const { user, loading, getIdToken } = useAuth();
  const [toi, doiNen] = useThemeMode();
  const router = useRouter();
  const uid = user?.uid ?? null, tinhTrang = useTinhTrang(uid, getIdToken);
  const [daHien, setDaHien] = useState<string | null>(null);        // xoá văn bản cuối cùng thì khối đó vẫn còn để thấy câu báo
  const coLuu = !!uid && (daHien === uid || hienMuc(tinhTrang)), soanDuoc = !!uid && duocSoan(tinhTrang, uid);
  const co = coLuu || soanDuoc, khong = !!uid && !!tinhTrang && !co;
  if (coLuu && daHien !== uid) setDaHien(uid);
  useEffect(() => { if (khong) router.replace("/chat"); }, [khong, router]);
  useEffect(() => { if (co) document.title = "Lịch sử soạn thảo — VNLaw"; }, [co]);
  return (
    <div className="flex h-dvh flex-col" style={{ background: "var(--bg-base)", color: "var(--text-primary)" }}>
      <header className="flex h-14 shrink-0 items-center justify-between gap-2 px-3 md:px-5" style={{ borderBottom: "1px solid var(--border)" }}>
        <div className="flex min-w-0 items-center gap-1">
          <Link href="/chat" aria-label="Về trang hỏi đáp" title="Về trang hỏi đáp"
            className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-md outline-none hover:bg-[var(--bg-hover)] focus-visible:shadow-[var(--focus-ring)]"><ArrowLeft size={18} aria-hidden /></Link>
          {co && <h1 className="truncate text-[15px] font-medium">Lịch sử soạn thảo</h1>}
        </div>
        <div className="flex shrink-0 items-center gap-1">
          <button type="button" onClick={doiNen} aria-label={toi ? "Chuyển sang nền sáng" : "Chuyển sang nền tối"} title={toi ? "Nền sáng" : "Nền tối"}
            className="inline-flex h-10 w-10 items-center justify-center rounded-md outline-none hover:bg-[var(--bg-hover)] focus-visible:shadow-[var(--focus-ring)]">{toi ? <Sun size={18} aria-hidden /> : <Moon size={18} aria-hidden />}</button>
          <AuthButton />
        </div>
      </header>
      {co ? <NoiDung key={uid} uid={uid!} token={getIdToken} coLuu={coLuu} soanDuoc={soanDuoc} />
        : <p role="status" className="mx-auto w-full max-w-3xl px-4 py-8 text-sm" style={{ color: "var(--text-secondary)" }}>{loading || uid ? "Đang tải…" : "Bạn đăng nhập để tiếp tục."}</p>}
    </div>
  );
}

function NoiDung({ uid, token, coLuu, soanDuoc }: { uid: string; token: LayToken; coLuu: boolean; soanDuoc: boolean }) {
  const router = useRouter();
  const lichSu = <LichSu token={token} onTep={soanDuoc ? (f) => { datTep(uid, f); router.push("/chat"); } : undefined} />;
  if (coLuu) return <DanhSach uid={uid} token={token} soanDuoc={soanDuoc}>{lichSu}</DanhSach>;
  return <main className="min-h-0 flex-1 overflow-y-auto"><div className="mx-auto w-full max-w-3xl px-4 py-6">{lichSu}</div></main>;
}

type Viec = { d: DongLuu; dang?: "mo" | "sua" | "tai"; loi?: string };

/** Văn bản đã lưu theo cờ cũ. `children`: khối lịch sử, đứng trên và không trộn với danh sách này. */
function DanhSach({ uid, token, soanDuoc, children }: { uid: string; token: LayToken; /** Không được soạn nữa: vẫn mở, tải, xoá; không sửa. */ soanDuoc: boolean; children: React.ReactNode }) {
  const router = useRouter();
  const tk = useRef(token);
  useEffect(() => { tk.current = token; });
  const [xs, setXs] = useState<DongLuu[] | null>(null);
  const [tiep, setTiep] = useState<string | null>(null);
  const [loi, setLoi] = useState<string | null>(null);
  const [dangTai, setDangTai] = useState(true);
  const [viec, setViec] = useState<Viec | null>(null);
  const [mo, setMo] = useState<{ file: DraftFile; so: number; dong: string } | null>(null);
  const [hoiTai, setHoiTai] = useState<{ d: DongLuu; id: string; so: number; thieu: string[] } | null>(null);
  /** Văn bản đang hỏi xoá; "het": tất cả. */
  const [xoa, setXoa] = useState<DongLuu | "het" | null>(null);
  const [dangXoa, setDangXoa] = useState(false);
  const [loiXoa, setLoiXoa] = useState<string | null>(null);
  const [bao, setBao] = useState("");
  const { lay, hop } = useMoDaLuu(uid, token);
  const dau = useRef<HTMLParagraphElement>(null);

  const tai = useCallback(async (truoc = "") => {
    setDangTai(true); setLoi(null);
    const r = await trang(() => tk.current(), truoc);
    setDangTai(false);
    if (!r.ok || !Array.isArray(r.d.van_ban)) { setLoi(chuLoi(r)); return; }
    setXs((cu) => (truoc ? [...(cu ?? []), ...r.d.van_ban.filter((d) => !cu?.some((c) => c.id === d.id))] : r.d.van_ban));
    setTiep(r.d.tiep ?? null);
  }, []);
  useEffect(() => { void tai(); }, [tai]);

  /** Bản đầy đủ còn trên trình duyệt này thì dùng ngay; không thì lấy từ tài khoản và dựng lại. */
  async function lam(d: DongLuu, dang: NonNullable<Viec["dang"]>, xong: (id: string, so: number) => void | Promise<void>) {
    if (viec?.dang) return;
    setViec({ d, dang });
    const r = banDangGiu(uid, d) ?? await lay(d);
    if (typeof r === "string") { setViec({ d, loi: r }); return; }
    try { if (r) await xong(r.id, r.so); setViec(null); } catch { setViec({ d, loi: "Chưa tạo được file Word, bạn thử lại nhé." }); }
  }
  const ban = (id: string, so: number) => { const vb = docVanBan(uid, id)!; return { vb, b: vb.ban.find((x) => x.so === so)! }; };
  const xem = (d: DongLuu) => lam(d, "mo", (id, so) => { const { vb } = ban(id, so); setMo({ file: { id, loai: vb.loai, ten: vb.ten }, so, dong: d.id }); });
  const sua = (id: string, so: number) => router.push(`/chat?sua=${id}&ban=${so}`);
  async function word(id: string, so: number) {
    const { vb, b } = ban(id, so), { taiWord } = await import("@/lib/draft-docx");
    await taiWord(uid, vb, b);
  }
  const taiVe = (d: DongLuu) => lam(d, "tai", async (id, so) => {
    const { thieu } = ban(id, so).b;
    if (thieu?.length) setHoiTai({ d, id, so, thieu }); else await word(id, so);
  });

  async function chayXoa() {
    if (!xoa || dangXoa) return;
    setDangXoa(true); setLoiXoa(null);
    const l = await xoaDaLuu(uid, token, xoa === "het" ? null : xoa.id);
    setDangXoa(false);
    if (l) { setLoiXoa(l); return; }
    if (xoa === "het") { setXs([]); setTiep(null); } else setXs((cu) => (cu ?? []).filter((d) => d.id !== xoa.id));
    setViec(null); setMo(null); setXoa(null);
    setBao(xoa === "het" ? "Đã xoá tất cả văn bản." : `Đã xoá ${xoa.ten}.`);
    requestAnimationFrame(() => dau.current?.focus({ preventScroll: true }));      // nút vừa bấm không còn
  }
  const conTrenMay = xoa && moiVanBan(uid).some((v) => v.luu?.some((l) => xoa === "het" || l.id === xoa.id));

  return (
    <div className="flex min-h-0 flex-1">
      <main className="min-w-0 flex-1 overflow-y-auto">
        <div className="mx-auto w-full max-w-3xl px-4 py-6">
          {children}
          <h2 className="mt-8 pt-6 text-[17px] font-semibold" style={{ borderTop: "1px solid var(--border)" }}>Văn bản của tôi</h2>
          <div className="mt-2 flex flex-wrap items-start justify-between gap-3">
            <p className="min-w-0 max-w-[34rem] flex-1 basis-64 text-sm leading-relaxed" style={{ color: "var(--text-secondary)" }}>
              Văn bản bạn đã lưu vào tài khoản. Thông tin nhận dạng của bên kia, địa chỉ nhà cho thuê, mô tả tài sản, phần bạn tự mô tả, nơi ký, nơi giao và nơi làm việc không được lưu. {SAO_LUU.replace("Bản sao lưu", "Khi bạn xoá văn bản, bản sao lưu")}
            </p>
            {!!xs?.length && <button type="button" className={nut} style={nguy} onClick={() => { setLoiXoa(null); setXoa("het"); }}><Trash2 size={16} aria-hidden />Xoá tất cả</button>}
          </div>
          <p ref={dau} tabIndex={-1} role="status" className="mt-3 text-sm outline-none" style={{ color: "var(--ok-text)" }}>{bao}</p>

          {xs === null && !loi && <p role="status" className="mt-4 text-sm" style={{ color: "var(--text-secondary)" }}>Đang tải danh sách…</p>}
          {xs?.length === 0 && !loi && (
            <div className="mt-4 rounded-xl px-5 py-8 text-center" style={{ background: "var(--bg-surface)", border: "1px solid var(--border)" }}>
              <p className="text-[15px] font-medium">Chưa có văn bản nào</p>
              {soanDuoc && <p className="mx-auto mt-1 max-w-sm text-sm" style={{ color: "var(--text-secondary)" }}>Văn bản bạn soạn trong đoạn chat chỉ nằm trên trình duyệt cho tới khi bạn bấm “Lưu vào tài khoản”.</p>}
              <Link href="/chat" className={`${nut} mt-4`} style={chinh}>Về trang hỏi đáp</Link>
            </div>
          )}
          {!!xs?.length && (
            <ul className="mt-2 space-y-3" aria-label="Văn bản đã lưu">
              {xs.map((d) => {
                const v = viec?.d.id === d.id ? viec : null, ban = !!viec?.dang;
                const o = (dang: NonNullable<Viec["dang"]>, chu: string, icon: React.ReactNode, f: () => void) => (
                  <button type="button" className={nut} style={phu} aria-disabled={ban} aria-label={`${chu} ${d.ten}`} onClick={f}>{icon}{v?.dang === dang ? "Đang mở…" : chu}</button>
                );
                return (
                  <li key={d.id} data-dong={d.id} className="rounded-xl px-4 py-3.5" style={{ background: "var(--bg-surface)", border: `1px solid ${mo?.dong === d.id ? "var(--accent)" : "var(--border)"}` }}>
                    <div className="flex items-start gap-3">
                      <FileText size={20} className="mt-0.5 shrink-0" aria-hidden style={{ color: "var(--accent)" }} />
                      <div className="min-w-0">
                        <h3 className="break-words text-[15px] font-semibold">{d.ten}</h3>
                        <p className="mt-0.5 text-[13px]" style={{ color: "var(--text-secondary)" }}>
                          {d.so_phien_ban > 1 ? `${d.so_phien_ban} bản, bản mới nhất lưu lúc ${luc(d.sua_luc)}` : `Lưu lúc ${luc(d.sua_luc)}`}
                        </p>
                      </div>
                    </div>
                    {!d.mo_duoc && <p className="mt-2 text-[13px]" style={{ color: "var(--danger-text)" }}>Hiện không mở được bản mới nhất của văn bản này. Văn bản vẫn còn trong tài khoản, bạn thử lại sau hoặc xoá.</p>}
                    <div className="mt-3 flex flex-wrap gap-2">
                      {o("mo", d.mo_duoc ? "Mở" : "Thử mở lại", <Eye size={16} aria-hidden />, () => void xem(d))}
                      {d.mo_duoc && soanDuoc && o("sua", "Sửa", <Pencil size={16} aria-hidden />, () => void lam(d, "sua", sua))}
                      {d.mo_duoc && o("tai", "Tải Word", <Download size={16} aria-hidden />, () => void taiVe(d))}
                      <button type="button" className={nut} style={{ ...phu, color: "var(--danger-text)" }} aria-label={`Xoá ${d.ten}`} onClick={() => { setLoiXoa(null); setXoa(d); }}><Trash2 size={16} aria-hidden />Xoá</button>
                    </div>
                    {v?.loi && <p role="alert" className="mt-2 text-[13px]" style={{ color: "var(--danger-text)" }}>{v.loi}</p>}
                  </li>
                );
              })}
            </ul>
          )}
          {loi && (
            <div role="alert" className="mt-4 flex flex-wrap items-center gap-3 text-sm">
              <span style={{ color: "var(--danger-text)" }}>Chưa tải được danh sách. {loi}</span>
              <button type="button" className={nut} style={phu} onClick={() => void tai(xs?.length ? tiep ?? "" : "")}>Tải lại</button>
            </div>
          )}
          {!!xs?.length && tiep && !loi && <button type="button" className={`${nut} mt-4`} style={phu} aria-disabled={dangTai} onClick={() => { if (!dangTai) void tai(tiep); }}>{dangTai ? "Đang tải…" : "Xem thêm"}</button>}
        </div>
      </main>
      {mo && (
        <DraftPanel key={`${mo.file.id}:${mo.so}`} file={mo.file} uid={uid} token={token} soDau={mo.so} banViec={false}
          onClose={() => { const { dong } = mo; setMo(null); requestAnimationFrame(() => document.querySelector<HTMLElement>(`[data-dong="${dong}"] button`)?.focus()); }}
          onEdit={soanDuoc ? (so) => sua(mo.file.id, so) : undefined} />
      )}
      {hoiTai && (
        <HoiThieu thieu={hoiTai.thieu} onDong={() => setHoiTai(null)} onDien={soanDuoc ? () => sua(hoiTai.id, hoiTai.so) : undefined}
          onTai={() => { const { d, id, so } = hoiTai; void word(id, so).catch(() => setViec({ d, loi: "Chưa tạo được file Word, bạn thử lại nhé." })); }} />
      )}
      {hop}
      {xoa && (
        <HopThoai ten={xoa === "het" ? "Xoá tất cả văn bản đã lưu?" : "Xoá văn bản này?"} khoa={dangXoa} onDong={() => setXoa(null)} cacNut={(
          <>
            <button type="button" className={nut} style={phu} disabled={dangXoa} onClick={() => setXoa(null)}>Không xoá</button>
            <button type="button" className={nut} style={nguy} disabled={dangXoa} onClick={() => void chayXoa()}>{dangXoa ? "Đang xoá…" : xoa === "het" ? "Xoá tất cả" : "Xoá"}</button>
          </>
        )}>
          <p>{xoa === "het" ? "Mọi văn bản trong tài khoản, cùng tất cả các bản, sẽ bị xoá và không lấy lại được." : <>{xoa.ten}{xoa.so_phien_ban > 1 ? `, cả ${xoa.so_phien_ban} bản,` : ""} sẽ bị xoá khỏi tài khoản và không lấy lại được.</>}</p>
          <p>{SAO_LUU}</p>
          {conTrenMay && <p>Bản đang giữ trong thẻ trình duyệt này không bị xoá theo; nó mất khi bạn đóng thẻ hoặc đăng xuất.</p>}
          {loiXoa && <p role="alert" style={{ color: "var(--danger-text)" }}>{loiXoa}</p>}
        </HopThoai>
      )}
    </div>
  );
}
