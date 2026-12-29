"use client";
import { useState } from "react";
import { ScanText } from "lucide-react";
import { XacNhanVietTay } from "@/components/shared/XacNhanVietTay";
import type { PrepareCoVung } from "@/lib/handwriting";

/** Thẻ xác nhận chữ viết tay trước khi rà soát hợp đồng. Phần xem ảnh, gõ và xác nhận nằm ở thành phần dùng chung. */
export function RegionsCard({ prep, busy, getToken, onApplied, onChoLuu }: {
  prep: PrepareCoVung; busy: boolean; getToken: () => Promise<string | null>; onApplied: (next: PrepareCoVung) => void;
  onChoLuu?: (n: number) => void;
}) {
  const vung = prep.vung_can_xac_nhan ?? [], xong = vung.filter((v) => v.trang_thai !== "chua_xac_nhan").length;
  const [mo, setMo] = useState(xong < vung.length);
  if (!vung.length) return null;
  return (
    <section className="anim-fade-up mt-6 rounded-xl p-3 sm:p-4" aria-label="Xác nhận chữ viết tay"
      style={{ background: "var(--bg-surface)", border: "1px solid var(--border)" }}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="flex items-center gap-2 text-base font-semibold"><ScanText size={17} aria-hidden />Xác nhận chữ viết tay</h3>
          <p className="mt-1 text-xs leading-relaxed" style={{ color: "var(--text-muted)" }}>
            Có {vung.length} chỗ viết tay. Máy đọc chữ tay hay sai, nhất là số: bạn so với ảnh rồi xác nhận từng chỗ.
          </p>
        </div>
        <button type="button" onClick={() => setMo((x) => !x)} aria-expanded={mo}
          className="min-h-8 shrink-0 rounded-md px-2 py-1 text-xs outline-none hover:bg-[var(--bg-hover)] focus-visible:shadow-[var(--focus-ring)]" style={{ color: "var(--text-muted)" }}>
          {mo ? "Thu gọn" : `Mở (${xong}/${vung.length})`}
        </button>
      </div>
      {/* Thu gọn chỉ giấu đi: chữ đang gõ và xác nhận chưa lưu vẫn còn */}
      <div className="mt-4" hidden={!mo}>
        <XacNhanVietTay prep={prep} busy={busy} getToken={getToken} onApplied={onApplied} onChoLuu={onChoLuu}
          cauConLai="Chỗ chưa xác nhận không được dùng để kết luận khi rà soát." />
      </div>
    </section>
  );
}
