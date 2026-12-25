"use client";

/** Hướng dẫn lần đầu soạn văn bản (cờ HUONG_DAN): thẻ ngay trên thẻ điền, và lời nhắc tải Word ngay dưới thẻ file. */
import { useEffect, useLayoutEffect, useRef } from "react";
import { CacBuoc, cuonToi, The } from "@/components/huong-dan/The";
import type { HuongDan } from "@/hooks/useHuongDan";
import { SOAN, TAO_XONG } from "@/lib/huong-dan";
import type { Message } from "@/store/chat-store";

/** Đặt trước (`tren`) và sau mỗi tin của trợ lý; chỉ vẽ ở đúng thẻ cần hướng dẫn. */
export function HuongDanSoan({ hd, m, tren = false }: { hd: HuongDan; m: Message; tren?: boolean }) {
  const s = hd.soan;
  if (tren) return s.dien && m.kind === "draft" && m.draft?.the === "dien" && m.draft.id === s.dien.id ? <TrenTheDien key={s.dien.sua} hd={hd} dien={s.dien} /> : null;
  return s.nhacTai && m.kind === "draft_file" && m.draft_file?.id === s.nhacTai ? <DuoiTheFile hd={hd} /> : null;
}

function TrenTheDien({ hd, dien }: { hd: HuongDan; dien: NonNullable<HuongDan["soan"]["dien"]> }) {
  const khung = useRef<HTMLElement>(null), tieuDe = useRef<HTMLHeadingElement>(null);
  // Trang tự cuộn tới đầu thẻ điền. Nới lề cuộn của thẻ đó đúng bằng phần hướng dẫn, để cuộn xong vẫn thấy cả hai.
  useLayoutEffect(() => {
    const k = khung.current, the = document.getElementById(`draft-${dien.id}`);
    if (!k || !the) return;
    const dat = () => { the.style.scrollMarginTop = `${Math.round(the.getBoundingClientRect().top - k.getBoundingClientRect().top) + 16}px`; };
    dat();
    const doi = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(dat);
    doi?.observe(k);
    return () => { doi?.disconnect(); the.style.scrollMarginTop = ""; };
  }, [dien.id]);
  useEffect(() => { if (dien.lan) { tieuDe.current?.focus({ preventScroll: true }); cuonToi(khung.current, true); } }, [dien.lan]);
  return (
    <The tieuDe="Có 3 bước" onDaHieu={hd.soan.daHieu} khungRef={khung} tieuDeRef={tieuDe}>
      <CacBuoc buoc={SOAN.buoc(dien.sua > 0)} nhac={hd.soan.coLuu ? null : SOAN.nhac} />
    </The>
  );
}

function DuoiTheFile({ hd }: { hd: HuongDan }) {
  const khung = useRef<HTMLElement>(null);
  useEffect(() => { cuonToi(khung.current); }, []);
  return (
    <The tieuDe={TAO_XONG.tieuDe} onDaHieu={hd.soan.daHieuTai} khungRef={khung}>
      <p className="mt-0.5 text-[15px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>{TAO_XONG.chu}</p>
    </The>
  );
}
