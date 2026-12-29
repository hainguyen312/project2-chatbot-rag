"use client";
import { useMemo, useState } from "react";
import { FileSearch, LoaderCircle, ShieldCheck, X } from "lucide-react";
import { CHU_THE, type PrepareResult, unmaskText } from "@/lib/review-v2";

export type PrepareChoice = { party: string; contract_type: string; ten_loai: string; signed_on: string; tinh_trang?: string };

/**
 * Bước xác nhận trước khi phân tích (03-thiet-ke.md mục 1): loại hợp đồng (sửa được), "Bạn là bên nào?" (gợi ý sẵn),
 * ngày ký. Tên các bên hiển thị từ bảng ánh xạ của trình duyệt; giá trị gửi đi là nhãn che của bên.
 */
export function PrepareCard({ prep, busy, choLuu = 0, onConfirm, onCancel }: {
  prep: PrepareResult; busy: boolean; onConfirm: (c: PrepareChoice) => void; onCancel: () => void;
  /** Số chỗ viết tay đã xác nhận mà chưa lưu: rà soát ngay thì các chỗ đó bị bỏ, nên phải lưu trước */
  choLuu?: number;
}) {
  const goiY = prep.cac_ben.find((b) => b.ma === prep.ben_goi_y)?.nhan ?? "";
  const [party, setParty] = useState(goiY);
  const [loai, setLoai] = useState(prep.loai_hop_dong.ma);
  const [tenLoai, setTenLoai] = useState(prep.loai_hop_dong.ten_goi_y ?? "");
  const [ngay, setNgay] = useState(prep.ngay_ky?.gia_tri ?? "");
  const [tinhTrang, setTinhTrang] = useState("khong_ro");
  const daChe = useMemo(() => Object.values(prep.so_nhan).reduce((a, b) => a + b, 0), [prep.so_nhan]);
  const thap = prep.loai_hop_dong.do_tin_cay === "thap" && loai === prep.loai_hop_dong.ma;
  // Cờ DOC_REVIEW_TYPE_GATE (bước 4e): có trường ho_tro → loại chưa hỗ trợ sẽ không được rà soát
  const chuaHoTro = prep.cac_loai.find((t) => t.ma === loai)?.ho_tro === false;

  const field = "w-full rounded-lg px-3 py-2 text-sm outline-none focus:shadow-[var(--focus-ring)]";
  const fieldStyle = { background: "var(--bg-input)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" };

  return (
    <form className="anim-fade-up mt-6 rounded-xl p-4" aria-label="Xác nhận trước khi rà soát"
      style={{ background: "var(--bg-surface)", border: "1px solid var(--border)" }}
      onSubmit={(e) => { e.preventDefault(); if (party) onConfirm({ party, contract_type: loai, ten_loai: tenLoai, signed_on: ngay, ...(prep.hoi_tinh_trang ? { tinh_trang: tinhTrang } : {}) }); }}>
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold">Kiểm tra lại trước khi rà soát</h3>
          <p className="mt-1 text-xs leading-relaxed" style={{ color: "var(--text-muted)" }}>
            Kết quả phụ thuộc loại hợp đồng và bạn là bên nào. Sửa nếu hệ thống đoán chưa đúng.
          </p>
        </div>
        <button type="button" onClick={onCancel} disabled={busy} aria-label="Huỷ"
          className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-md hover:bg-[var(--bg-hover)]"><X size={16} /></button>
      </div>

      {prep.xac_nhan_loai && (
        <p role="note" className="mt-4 rounded-lg px-3 py-2 text-xs leading-relaxed"
          style={{ background: "var(--accent-light)", border: "1px solid var(--accent)", color: "var(--text-primary)" }}>
          Hệ thống chưa chắc đây là loại hợp đồng nào. Hãy kiểm tra và chọn đúng loại trước khi rà soát.
        </p>
      )}
      <label className="mt-4 block text-sm font-medium" htmlFor="v2-loai">Loại hợp đồng</label>
      <select id="v2-loai" value={loai} onChange={(e) => setLoai(e.target.value)} disabled={busy} className={`${field} mt-1.5`} style={fieldStyle}>
        {prep.cac_loai.map((t) => <option key={t.ma} value={t.ma}>{t.ten}{t.ho_tro === false ? " (chưa hỗ trợ)" : ""}</option>)}
      </select>
      {loai === "khac" && (
        <input value={tenLoai} onChange={(e) => setTenLoai(e.target.value)} disabled={busy} maxLength={80}
          placeholder="Tên loại, vd. Hợp đồng gia công" aria-label="Tên loại hợp đồng" className={`${field} mt-2`} style={fieldStyle} />
      )}
      <p className="mt-1 text-xs" style={{ color: "var(--text-muted)" }}>
        {chuaHoTro
          ? "Hệ thống chưa hỗ trợ rà soát loại này; bạn sẽ nhận thông báo thay vì kết quả rà soát."
          : loai === "khac"
          ? "Loại này chưa có bộ kiểm tra riêng: hệ thống rà soát theo nguyên tắc chung về hợp đồng."
          : thap ? "Hệ thống đoán từ nội dung, chưa chắc chắn — hãy kiểm tra lại." : null}
      </p>

      <fieldset className="mt-4">
        <legend className="text-sm font-medium">Bạn là bên nào?</legend>
        <div className="mt-2 flex flex-col gap-2">
          {prep.cac_ben.map((b) => {
            const name = unmaskText(b.nhan, prep.anh_xa);
            const kind = CHU_THE[b.loai_chu_the];
            return (
              <label key={b.nhan} className="flex cursor-pointer items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition-colors"
                style={{ border: `1px solid ${party === b.nhan ? "var(--accent)" : "var(--border-strong)"}`,
                  background: party === b.nhan ? "var(--accent-light)" : "transparent" }}>
                <input type="radio" name="v2-party" value={b.nhan} checked={party === b.nhan} onChange={() => setParty(b.nhan)}
                  disabled={busy} className="h-4 w-4 accent-[var(--accent)]" />
                <span className="min-w-0 flex-1">
                  <span className="font-medium">{b.ten}</span>{b.bi_danh ? <span style={{ color: "var(--text-muted)" }}> ({b.bi_danh})</span> : null}
                  <span className="block truncate text-xs" style={{ color: "var(--text-muted)" }}>{name}{kind ? ` · ${kind}` : ""}</span>
                </span>
              </label>
            );
          })}
          <label className="flex cursor-pointer items-center gap-3 rounded-lg px-3 py-2 text-sm"
            style={{ border: `1px solid ${party === "trung_lap" ? "var(--accent)" : "var(--border)"}` }}>
            <input type="radio" name="v2-party" value="trung_lap" checked={party === "trung_lap"} onChange={() => setParty("trung_lap")}
              disabled={busy} className="h-4 w-4 accent-[var(--accent)]" />
            <span>Tôi không phải bên nào / chỉ xem giúp</span>
          </label>
        </div>
        {prep.cac_ben.length === 0 && (
          <p className="mt-1 text-xs" style={{ color: "var(--text-muted)" }}>Không nhận ra các bên trong văn bản.</p>
        )}
      </fieldset>

      {prep.hoi_tinh_trang && prep.cac_tinh_trang?.length ? (
        <fieldset className="mt-4">
          <legend className="text-sm font-medium">Hợp đồng đang ở giai đoạn nào?</legend>
          <p className="mt-0.5 text-xs" style={{ color: "var(--text-muted)" }}>Để gợi ý việc nên làm cho đúng lúc: sửa trước khi ký, lập phụ lục, hay giữ bằng chứng.</p>
          <div className="mt-2 grid gap-2 sm:grid-cols-2">
            {prep.cac_tinh_trang.map((t) => (
              <label key={t.ma} className="flex cursor-pointer items-center gap-3 rounded-lg px-3 py-2 text-sm"
                style={{ border: `1px solid ${tinhTrang === t.ma ? "var(--accent)" : "var(--border)"}`,
                  background: tinhTrang === t.ma ? "var(--accent-light)" : "transparent" }}>
                <input type="radio" name="v2-tinh-trang" value={t.ma} checked={tinhTrang === t.ma}
                  onChange={() => setTinhTrang(t.ma)} disabled={busy} className="h-4 w-4 accent-[var(--accent)]" />
                <span>{t.ten}</span>
              </label>
            ))}
          </div>
        </fieldset>
      ) : null}

      <label className="mt-4 block text-sm font-medium" htmlFor="v2-ngay">Ngày ký</label>
      <input id="v2-ngay" type="date" value={ngay} onChange={(e) => setNgay(e.target.value)} disabled={busy}
        className={`${field} mt-1.5 sm:max-w-[14rem]`} style={fieldStyle} />
      <p className="mt-1 text-xs" style={{ color: "var(--text-muted)" }}>
        {prep.ngay_ky ? `Đọc từ hợp đồng: “${prep.ngay_ky.trich_dan}”` : "Không thấy ngày ký trong văn bản; để trống sẽ tính là hôm nay."}
      </p>

      {daChe > 0 && (
        <p className="mt-4 flex items-start gap-2 text-xs leading-relaxed" style={{ color: "var(--text-secondary)" }}>
          <ShieldCheck size={15} className="mt-0.5 shrink-0" style={{ color: "var(--ok-text)" }} aria-hidden />
          Tên và thông tin cá nhân nhận ra được sẽ được che trước khi gửi cho AI phân tích: đã che {daChe}, có thể còn sót.
          Lịch sử chỉ lưu bản đã che.
        </p>
      )}

      <div className="mt-4 flex flex-wrap items-center justify-end gap-3">
        {choLuu > 0 && <p className="min-w-0 flex-1 basis-48 text-xs" style={{ color: "var(--text-secondary)" }}>Bạn lưu {choLuu} chỗ viết tay vừa xác nhận trước khi rà soát.</p>}
        <button type="submit" disabled={!party || busy || choLuu > 0}
          className="inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
          style={{ background: "var(--accent)", color: "var(--text-on-accent)" }}>
          {busy ? <LoaderCircle size={16} className="animate-spin" aria-hidden /> : <FileSearch size={16} aria-hidden />}
          {busy ? "Đang phân tích…" : chuaHoTro ? "Xác nhận loại" : prep.xac_nhan_loai ? "Xác nhận loại và rà soát" : "Rà soát"}
        </button>
      </div>
    </form>
  );
}
