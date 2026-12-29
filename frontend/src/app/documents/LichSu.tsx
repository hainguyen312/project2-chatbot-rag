"use client";
/** Khối "Lịch sử soạn thảo" (docs/specs/drafting-v1/03-thiet-ke.md mục 14): chỉ loại văn bản và thời điểm, không có nội dung. */
import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { FileText, MessageSquare } from "lucide-react";
import { chinh, nut, phu } from "@/components/chat/HopThoai";
import { NutMoTep } from "@/components/chat/MoTep";
import { gioViet, type DongLichSu } from "@/lib/draft-lich-su";
import { chuLoi, goiLuu, type LayToken } from "@/lib/draft-luu";

const hoa = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
const nhat = { color: "var(--text-secondary)" };

/** `onTep`: không có thì tài khoản này không soạn được nữa, chỉ xem. */
export function LichSu({ token, onTep }: { token: LayToken; onTep?: (f: File) => void }) {
  const tk = useRef(token);
  useEffect(() => { tk.current = token; });
  const [xs, setXs] = useState<DongLichSu[] | null>(null);
  const [loi, setLoi] = useState<string | null>(null);
  const tai = useCallback(async () => {
    setLoi(null);
    const r = await goiLuu<{ lich_su: DongLichSu[] }>(() => tk.current(), "GET", "history");
    if (r.ok && Array.isArray(r.d.lich_su)) setXs(r.d.lich_su); else setLoi(chuLoi(r));
  }, []);
  // eslint-disable-next-line react-hooks/set-state-in-effect -- lấy danh sách từ máy chủ khi mở trang
  useEffect(() => { void tai(); }, [tai]);

  return (
    <section aria-label="Lịch sử soạn thảo">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <p className="min-w-0 max-w-[34rem] flex-1 basis-64 text-sm leading-relaxed" style={nhat}>
          Hệ thống chỉ ghi loại văn bản và thời điểm tạo. Nội dung nằm trong file Word bạn đã tải về.
        </p>
        {onTep && <NutMoTep ban={false} onTep={onTep} />}
      </div>
      {xs === null && !loi && <p role="status" className="mt-4 text-sm" style={nhat}>Đang tải lịch sử…</p>}
      {loi && (
        <div role="alert" className="mt-4 flex flex-wrap items-center gap-3 text-sm">
          <span style={{ color: "var(--danger-text)" }}>Chưa tải được lịch sử. {loi}</span>
          <button type="button" className={nut} style={phu} onClick={() => void tai()}>Tải lại</button>
        </div>
      )}
      {xs?.length === 0 && (
        <div className="mt-4 rounded-xl px-5 py-8 text-center" style={{ background: "var(--bg-surface)", border: "1px solid var(--border)" }}>
          <p className="text-[15px] font-medium">Chưa có lịch sử nào</p>
          {onTep && <p className="mx-auto mt-1 max-w-sm text-sm" style={nhat}>Khi bạn tạo văn bản trong chat, loại văn bản và thời điểm sẽ hiện ở đây.</p>}
          <Link href="/chat" className={`${nut} mt-4`} style={chinh}>Về trang hỏi đáp</Link>
        </div>
      )}
      {!!xs?.length && (
        <ul className="mt-4 space-y-3" aria-label="Văn bản đã tạo">
          {xs.map((d) => {
            const tao = d.tao_luc ? `Tạo lúc ${gioViet(d.tao_luc)}` : "Không rõ giờ tạo";
            return (
              <li key={`${d.chat_id}:${d.id}`} className="flex flex-wrap items-center justify-between gap-x-4 gap-y-3 rounded-xl px-4 py-3.5" style={{ background: "var(--bg-surface)", border: "1px solid var(--border)" }}>
                <div className="flex min-w-0 flex-1 basis-56 items-start gap-3">
                  <FileText size={20} className="mt-0.5 shrink-0" aria-hidden style={{ color: "var(--accent)" }} />
                  <div className="min-w-0">
                    <h2 className="break-words text-[15px] font-semibold">{hoa(d.ten)}</h2>
                    <p className="mt-0.5 text-[13px]" style={nhat}>{tao}</p>
                    {d.sua_luc && <p className="text-[13px]" style={nhat}>Cập nhật lúc {gioViet(d.sua_luc)}</p>}
                  </div>
                </div>
                <Link href={`/chat?id=${encodeURIComponent(d.chat_id)}`} aria-label={`Mở đoạn chat: ${d.ten}, ${tao.toLowerCase()}`} className={nut} style={phu}><MessageSquare size={16} aria-hidden />Mở đoạn chat</Link>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
