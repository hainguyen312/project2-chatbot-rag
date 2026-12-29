"use client";
/** Các bước hỏi giữa lúc gửi file và lúc mở bảng soạn thảo (docs/specs/drafting-v1/10-sua-file-tai-len.md phần B). Mọi thứ ở đây chỉ nằm trong bộ nhớ trang. */
import { useId, useState } from "react";
import { HopThoai, chinh, nut, phu } from "@/components/chat/HopThoai";
import { XacNhanVietTay } from "@/components/shared/XacNhanVietTay";
import type { PrepareCoVung } from "@/lib/handwriting";
import type { KetQuaTep, TepXong } from "@/lib/nhap-tep";
import { unmaskText } from "@/lib/review-v2";

export type ViecTep = { f: File; kq: KetQuaTep; loi?: string };

function Chon({ ten, ds, chon, onChon, ban }: { ten: string; ds: { ma: string; ten: string }[]; chon: string; onChon: (ma: string) => void; ban: boolean }) {
  const n = useId();
  return (
    <fieldset disabled={ban} className="min-w-0">
      <legend className="sr-only">{ten}</legend>
      <div className="grid gap-2">
        {ds.map((x) => (
          <label key={x.ma} className="flex min-h-10 min-w-0 cursor-pointer items-center gap-2 rounded-lg px-3 py-2"
            style={{ border: `1px solid ${chon === x.ma ? "var(--accent)" : "var(--border-strong)"}`, background: chon === x.ma ? "var(--accent-light)" : "transparent" }}>
            <input type="radio" name={n} value={x.ma} checked={chon === x.ma} onChange={() => onChon(x.ma)} className="h-4 w-4 shrink-0 accent-[var(--accent)]" />
            <span className="min-w-0 break-words">{x.ten}</span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}

export function HopNhapTep({ viec, ban, getToken, onVung, onTiep, onChonLoai, onVai, onRaSoat, onHoiDap, onDong }: {
  viec: ViecTep; ban: boolean; getToken: () => Promise<string | null>;
  onVung: (p: PrepareCoVung) => void; onTiep: () => void; onChonLoai: (ma: string) => void; onVai: (vai: [string, string] | null) => void;
  onRaSoat: () => void; onHoiDap?: () => void; onDong: () => void;
}) {
  const { kq, loi } = viec, [chon, setChon] = useState(""), [choLuu, setChoLuu] = useState(0);
  const baoLoi = loi && <p role="alert" style={{ color: "var(--danger-text)" }}>{loi}</p>;
  const huy = <button type="button" disabled={ban} className={nut} style={phu} onClick={onDong}>Thôi</button>;
  const dangDoc = ban && <p role="status" style={{ color: "var(--text-secondary)" }}>Đang lấy thông tin từ file…</p>;

  if (kq.buoc === "vung") {
    const con = (kq.vung_can_xac_nhan ?? []).filter((v) => v.trang_thai === "chua_xac_nhan").length;
    return (
      <HopThoai ten="File có chữ viết tay" khoa={ban} onDong={onDong} cacNut={<>{huy}<button type="button" disabled={ban || choLuu > 0} className={nut} style={chinh} onClick={onTiep}>Lấy thông tin vào bảng</button></>}>
        <p>Máy đọc chữ tay hay sai, nhất là số. Bạn so với ảnh rồi xác nhận từng chỗ. Chỗ chưa xác nhận hoặc không đọc được thì không gửi cho mô hình AI, ô tương ứng để trống.</p>
        <XacNhanVietTay prep={kq} busy={ban} getToken={getToken} onApplied={onVung} onChoLuu={setChoLuu} cauConLai="Chỗ chưa xác nhận sẽ để trống trong bảng." />
        {choLuu > 0 ? <p>Bạn lưu {choLuu} chỗ vừa xác nhận trước khi lấy thông tin.</p> : con > 0 && <p>Còn {con} chỗ chưa xác nhận. Lấy thông tin ngay thì các chỗ đó để trống.</p>}
        {baoLoi}{dangDoc}
      </HopThoai>
    );
  }
  if (kq.buoc === "chon_loai") {
    return (
      <HopThoai ten="File này là loại văn bản nào?" khoa={ban} onDong={onDong} cacNut={<>{huy}<button type="button" disabled={ban || !chon} className={nut} style={chinh} onClick={() => onChonLoai(chon)}>Tiếp tục</button></>}>
        <p>Hệ thống chưa nhận ra chắc loại văn bản. Bạn chọn giúp mình nhé.</p>
        <Chon ten="Loại văn bản" ds={[...kq.cac_loai.map((l) => ({ ma: l.ma, ten: l.ten[0].toUpperCase() + l.ten.slice(1) })), { ma: "khac", ten: "Không có trong danh sách này" }]} chon={chon} onChon={setChon} ban={ban} />
        {baoLoi}{dangDoc}
      </HopThoai>
    );
  }
  if (kq.buoc === "chua_ho_tro") {
    return (
      <HopThoai ten="Chưa sửa được loại văn bản này" onDong={onDong} cacNut={(
        <>
          {huy}
          {onHoiDap && <button type="button" disabled={ban} className={nut} style={phu} onClick={onHoiDap}>Chỉ hỏi đáp</button>}
          {kq.ra_soat && <button type="button" disabled={ban} className={nut} style={chinh} onClick={onRaSoat}>Rà soát hợp đồng</button>}
        </>
      )}>
        <p>Hệ thống chưa hỗ trợ soạn {kq.ten}. Hiện hỗ trợ: {kq.cac_loai.map((l) => l.ten).join(", ")}.</p>
      </HopThoai>
    );
  }
  return <HoiVai kq={kq} ban={ban} loi={loi} onVai={onVai} huy={huy} onDong={onDong} />;
}

/** Hai người trong file, chưa chắc ai là bên nào. */
function HoiVai({ kq, ban, loi, onVai, huy, onDong }: { kq: TepXong; ban: boolean; loi?: string; onVai: (vai: [string, string] | null) => void; huy: React.ReactNode; onDong: () => void }) {
  const [chon, setChon] = useState(""), [a, b] = kq.vai, that = (s?: string) => unmaskText(s ?? "", kq.anh_xa);
  const ten = kq.ben.map((x) => that(x.o.ho_ten?.v)), ghep = (x: string, y: string) => `${ten[0]} là ${x.toLowerCase()}, ${ten[1]} là ${y.toLowerCase()}`;
  return (
    <HopThoai ten="Ai là bên nào?" khoa={ban} onDong={onDong} cacNut={<>{huy}<button type="button" disabled={ban || !chon} className={nut} style={chinh} onClick={() => onVai(chon === "xuoi" ? [a.ma, b.ma] : chon === "nguoc" ? [b.ma, a.ma] : null)}>Mở bảng soạn thảo</button></>}>
      <p>File có tên hai người nhưng chưa rõ ai là bên nào. Bạn chọn giúp mình để không điền nhầm.</p>
      <Chon ten="Ai là bên nào" ds={[{ ma: "xuoi", ten: ghep(a.ten, b.ten) }, { ma: "nguoc", ten: ghep(b.ten, a.ten) }, { ma: "trong", ten: "Mình không chắc, để trống thông tin hai bên" }]} chon={chon} onChon={setChon} ban={ban} />
      {loi && <p role="alert" style={{ color: "var(--danger-text)" }}>{loi}</p>}
    </HopThoai>
  );
}
