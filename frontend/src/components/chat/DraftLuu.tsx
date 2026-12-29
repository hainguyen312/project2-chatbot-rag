"use client";
/** Lưu văn bản vào tài khoản, mở lại, và hỏi khi xoá đoạn chat có văn bản đã lưu (docs/specs/drafting-v1/03-thiet-ke.md mục 12). */
import { useCallback, useEffect, useRef, useState } from "react";
import { CloudUpload } from "lucide-react";
import { HopThoai, nguy, nut, phu } from "@/components/chat/HopThoai";
import type { Ban, VanBan } from "@/lib/draft-doc";
import {
  chuLoi, daLuu, goiLuu, lienKetCua, luuBan, luuThemDuoc, nhap, taiTinhTrang, timDaLuu, useTinhTrang, xoaDaLuu,
  type DongLuu, type LayToken, type VanBanLuu,
} from "@/lib/draft-luu";

export const SAO_LUU = "Bản sao lưu đã mã hoá còn được giữ tối đa 14 ngày rồi tự xoá; nếu máy chủ đang tắt thì xoá khi máy bật lại.";
export const NHAC_BEN_KIA = "Thông tin của bên kia và phần bạn tự mô tả không được lưu, bạn điền lại giúp mình.";
const DOI_VAI = "Bạn đã đổi vai của mình, nên cần lưu thành văn bản mới.";

/** Dòng trạng thái và nút lưu của phiên bản đang xem. Không gửi gì trước khi bấm nút. */
export function LuuTaiKhoan({ uid, vb, ban, token }: { uid: string; vb: VanBan; ban: Ban; token: LayToken }) {
  const tt = useTinhTrang(uid, token);
  const [hoi, setHoi] = useState<{ moi: boolean } | null>(null);
  const [dang, setDang] = useState(false);
  const [bao, setBao] = useState<{ so: number; chu: string; loi?: boolean } | null>(null);
  /** Máy chủ nói phải lưu thành văn bản mới (đổi vai, hoặc không đọc được bản trước). */
  const [canMoi, setCanMoi] = useState<string | null>(null);
  const dong = useRef<HTMLParagraphElement>(null);
  if (!tt?.ghi_duoc && !vb.luu?.length) return null;

  const da = daLuu(vb, ban) !== null, l = lienKetCua(vb, ban);
  const doiVai = !da && (canMoi ?? (!l && vb.luu?.length ? DOI_VAI : null));
  const luuDuoc = !!tt?.ghi_duoc && !!ban.luu && !da && (!!doiVai || luuThemDuoc(vb, ban));

  async function chay(dongY: number | undefined, moi: boolean) {
    if (dang) return;
    setDang(true); setBao(null);
    const r = await luuBan(uid, token, vb.id, ban.so, dongY, moi);
    setDang(false);
    if (r.kq === "ban") return;
    if (r.kq === "dong_y") { const m = await taiTinhTrang(uid, token); if (m.dong_y) setHoi({ moi }); else setBao({ so: ban.so, chu: "Hiện chưa lưu thêm được. Văn bản vẫn còn trên trình duyệt này.", loi: true }); return; }
    if (r.kq === "van_ban_moi") { setCanMoi(r.chu); return; }
    if (r.kq === "loi") { setBao({ so: ban.so, chu: r.chu, loi: true }); return; }
    setCanMoi(null);
    dong.current?.focus({ preventScroll: true });              // nút vừa bấm biến mất
  }
  const bam = () => { if (dang) return; setBao(null); if (doiVai || !l) setHoi({ moi: !!doiVai }); else void chay(undefined, false); };
  const loi = bao?.so === ban.so ? bao : null;
  return (
    <div className="mt-2.5 flex flex-wrap items-center gap-x-3 gap-y-2">
      <p ref={dong} tabIndex={-1} role="status" className="text-[13px]" style={{ outline: "none", boxShadow: "none", color: da ? "var(--ok-text)" : "var(--text-secondary)" }}>
        {da ? `Đã lưu Bản ${ban.so}` : "Chỉ có trên trình duyệt này"}
      </p>
      {luuDuoc && (
        <button type="button" className={nut} style={phu} aria-disabled={dang} onClick={bam}>
          <CloudUpload size={16} aria-hidden />{dang ? "Đang lưu…" : doiVai ? "Lưu thành văn bản mới" : l ? "Lưu bản mới" : "Lưu vào tài khoản"}
        </button>
      )}
      {doiVai && <p role="status" className="w-full text-[13px]">{doiVai}</p>}
      {loi && <p role="alert" className="w-full text-[13px]" style={{ color: "var(--danger-text)" }}>{loi.chu}</p>}
      {hoi && tt?.dong_y && (
        <HopThoai ten={tt.dong_y.tieu_de} onDong={() => setHoi(null)} cacNut={(
          <>
            <button type="button" className={nut} style={phu} onClick={() => setHoi(null)}>{tt.dong_y.khong}</button>
            <button type="button" className={nut} style={phu} onClick={() => { const { moi } = hoi; setHoi(null); void chay(tt.dong_y!.phien_ban, moi); }}>{tt.dong_y.dong_y}</button>
          </>
        )}>
          {tt.dong_y.doan.map((d) => <p key={d}>{d}</p>)}
        </HopThoai>
      )}
    </div>
  );
}

/** Lấy một văn bản đã lưu về trình duyệt này. Mẫu đã đổi thì hỏi trước khi dựng lại. `hop` phải được vẽ ở nơi gọi. */
export function useMoDaLuu(uid: string, token: LayToken) {
  const [cho, setCho] = useState<{ ten: string; mat: number; ok: (b: boolean) => void } | null>(null);
  const lay = useCallback(async (d: Pick<DongLuu, "id">, the?: string): Promise<{ id: string; so: number } | string | null> => {
    const r = await goiLuu<VanBanLuu>(token, "GET", `docs/${d.id}`);
    if (!r.ok) return chuLoi(r);
    const cuoi = r.d.ban.filter((b) => b.mo_duoc).at(-1), mau = r.d.mau;
    if (!mau || !cuoi) return "Mẫu của văn bản này không còn nên chưa dựng lại được. Văn bản vẫn còn trong tài khoản.";
    if (cuoi.mau_da_doi) {
      const mat = Object.keys(cuoi.v ?? {}).filter((k) => !k.includes(":") && !mau.truong.some((t) => t.id === k)).length;
      if (!(await new Promise<boolean>((ok) => setCho({ ten: r.d.ten, mat, ok })))) return null;
    }
    return nhap(uid, r.d, the) ?? "Trình duyệt không còn chỗ để mở văn bản. Bạn đóng bớt thẻ trình duyệt rồi thử lại nhé.";
  }, [uid, token]);
  const tra = (b: boolean) => { cho?.ok(b); setCho(null); };
  const hop = cho && (
    <HopThoai ten="Mẫu đã đổi từ lúc bạn lưu" onDong={() => tra(false)} cacNut={(
      <>
        <button type="button" className={nut} style={phu} onClick={() => tra(false)}>Không mở</button>
        <button type="button" className={nut} style={phu} onClick={() => tra(true)}>Dựng theo mẫu mới</button>
      </>
    )}>
      <p>{cho.ten}: hệ thống chỉ lưu thông tin bạn điền, không lưu câu chữ. Mẫu hiện tại đã khác mẫu lúc bạn lưu, nên văn bản dựng lại có thể khác bản bạn từng xem hoặc đã ký.</p>
      {cho.mat > 0 && <p>Có {cho.mat} mục bạn đã điền không còn trong mẫu mới và sẽ không hiện.</p>}
      <p>Bản trong tài khoản không thay đổi khi bạn mở.</p>
    </HopThoai>
  );
  return { lay, hop };
}

/** Xoá đoạn chat: có văn bản đã lưu thì hỏi. Xoá văn bản trước; còn văn bản nào chưa xoá được thì giữ đoạn chat và nói rõ. */
export function XoaChat({ uid, token, ten, the, coLuu, lichSu, onXoa, onDong }: {
  uid: string; token: LayToken; ten: string;
  /** Mã các thẻ file trong đoạn chat. */
  the: string[];
  /** Tài khoản có thể còn văn bản đã lưu: hỏi máy chủ trước. */
  coLuu: boolean;
  /** Đoạn chat có dòng trong "Lịch sử soạn thảo". */
  lichSu: boolean;
  /** Xoá đoạn chat; `giu`: văn bản còn trong tài khoản nên giữ cả bản đầy đủ trên trình duyệt. false: chưa xoá được. */
  onXoa: (giu: DongLuu[]) => Promise<boolean>; onDong: () => void;
}) {
  const [ds, setDs] = useState<DongLuu[] | null | "dang">(coLuu ? "dang" : []);
  const [lan, setLan] = useState(0);
  const [chay, setChay] = useState(false);
  const [loi, setLoi] = useState<string | null>(null);
  const goi = useRef({ onXoa, onDong, token });
  useEffect(() => { goi.current = { onXoa, onDong, token }; });
  const xoaChat = useCallback(async (giu: DongLuu[], them = "") => {
    setChay(true);
    const ok = await goi.current.onXoa(giu);
    setChay(false);
    if (ok) goi.current.onDong(); else setLoi(`${them}Chưa xoá được đoạn chat, bạn thử lại nhé.`);
  }, []);
  const khoa = the.join();
  useEffect(() => {
    if (!coLuu) return;
    let song = true;
    void timDaLuu(uid, () => goi.current.token(), khoa.split(","), true).then((xs) => { if (song) setDs(xs); });
    return () => { song = false; };
  }, [uid, khoa, lan, coLuu]);

  async function xoaCa() {
    setChay(true); setLoi(null);
    const con: DongLuu[] = [];
    let ly = "";
    for (const d of ds as DongLuu[]) { const l = await xoaDaLuu(uid, token, d.id); if (l) { con.push(d); ly = l; } }
    const n = (ds as DongLuu[]).length - con.length;
    setDs(con);
    if (con.length) { setChay(false); setLoi(`${n ? `Đã xoá ${n} văn bản, còn ${con.length} văn bản chưa xoá được` : "Chưa xoá được văn bản"} nên đoạn chat vẫn được giữ. ${ly}`); return; }
    await xoaChat([], "Văn bản đã xoá. ");
  }
  if (ds === "dang") return (
    <HopThoai ten="Xoá đoạn chat?" onDong={onDong} cacNut={null}><p role="status">Đang kiểm tra văn bản đã lưu của đoạn chat này…</p></HopThoai>
  );
  const huy = <button type="button" className={nut} style={phu} disabled={chay} onClick={onDong}>Huỷ</button>;
  if (ds === null) return (
    <HopThoai ten="Chưa xoá đoạn chat" onDong={onDong} khoa={chay} cacNut={(
      <>
        {huy}
        <button type="button" className={nut} style={phu} disabled={chay} onClick={() => { setDs("dang"); setLan((n) => n + 1); }}>Thử lại</button>
      </>
    )}><p role="alert">Mình chưa kiểm được đoạn chat này có văn bản nào đã lưu vào tài khoản không, nên chưa xoá gì.</p></HopThoai>
  );
  return (
    <HopThoai ten={ds.length ? "Đoạn chat này có văn bản đã lưu" : "Xoá đoạn chat?"} onDong={onDong} khoa={chay} cacNut={ds.length ? (
      <>
        {huy}
        <button type="button" className={nut} style={phu} disabled={chay} onClick={() => { setLoi(null); void xoaChat(ds); }}>Giữ văn bản</button>
        <button type="button" className={nut} style={nguy} disabled={chay} onClick={() => void xoaCa()}>Xoá cả văn bản</button>
      </>
    ) : <>{huy}<button type="button" className={nut} style={nguy} disabled={chay} onClick={() => { setLoi(null); void xoaChat([]); }}>Xoá đoạn chat</button></>}>
      {ds.length > 0 && (
        <>
          <p>Bạn đang xoá “{ten}”. Trong tài khoản còn:</p>
          <ul className="list-disc space-y-1 pl-5">{ds.map((d) => <li key={d.id}>{d.ten}</li>)}</ul>
          <p>Giữ văn bản thì chỉ xoá đoạn chat, văn bản vẫn ở mục “Văn bản của tôi” trong Lịch sử soạn thảo. Xoá cả văn bản thì không lấy lại được. {SAO_LUU}</p>
        </>
      )}
      {!ds.length && <p>Bạn đang xoá “{ten}”. Đoạn chat này có văn bản đã tạo. File Word đã tải về máy bạn không bị ảnh hưởng, bản chưa tải thì mất.</p>}
      {lichSu && <p>Xoá đoạn chat thì dòng ghi loại văn bản và thời điểm tạo trong “Lịch sử soạn thảo” cũng mất theo.</p>}
      {chay && <p role="status">Đang xoá…</p>}
      {loi && <p role="alert" style={{ color: "var(--danger-text)" }}>{loi}</p>}
    </HopThoai>
  );
}
