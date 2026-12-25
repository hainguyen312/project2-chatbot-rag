"use client";

/** Hướng dẫn lần đầu ở màn tải tệp của /review (cờ HUONG_DAN). Khi thẻ hiện thì thay cho đoạn mô tả; tắt cờ thì chỉ có đoạn mô tả. */
import { ReactNode, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { CacBuoc, cuonToi, nutChu, The } from "@/components/huong-dan/The";
import { HUONG_DAN, REVIEW_V2 } from "@/lib/flags";
import { daXem, ghiDaXem, ngheDaXem, RA_SOAT } from "@/lib/huong-dan";

/** `an`: đang phân tích hoặc đang xem kết quả. `children`: đoạn mô tả của trang. */
export function HuongDanRaSoat({ an, children }: { an: boolean; children: ReactNode }) {
  const xemRoi = useSyncExternalStore(ngheDaXem, () => daXem("ra_soat"), () => true);
  const [lan, setLan] = useState(0);                                 // > 0: người dùng tự bấm "Xem hướng dẫn"
  const [veNut, setVeNut] = useState(false);
  if (an && lan) setLan(0);
  const khung = useRef<HTMLElement>(null), tieuDe = useRef<HTMLHeadingElement>(null), nut = useRef<HTMLButtonElement>(null);
  useEffect(() => { if (lan) { tieuDe.current?.focus({ preventScroll: true }); cuonToi(khung.current); } }, [lan]);
  useEffect(() => { if (veNut) nut.current?.focus({ preventScroll: true }); }, [veNut]);
  if (!HUONG_DAN || an) return children;
  if (xemRoi && !lan) return <>{children}<button ref={nut} type="button" onClick={() => { setVeNut(false); setLan(1); }} className={`${nutChu} -mb-3 -ml-1.5 text-sm font-medium`}>Xem hướng dẫn</button></>;
  const buoc = RA_SOAT.buoc(REVIEW_V2);
  return (
    <The tieuDe={`Có ${buoc.length} bước`} khungRef={khung} tieuDeRef={tieuDe} className="mt-4"
      onDaHieu={(e) => { ghiDaXem("ra_soat"); setLan(0); setVeNut(e.detail === 0); }}>
      <CacBuoc buoc={buoc} nhac={RA_SOAT.nhac} />
    </The>
  );
}
