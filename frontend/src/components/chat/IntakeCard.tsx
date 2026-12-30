"use client";
import { useId, useState } from "react";
import { FileSearch } from "lucide-react";
import { cardText, conHoi, expired, type IntakeCard as Card, type IntakeChosen } from "@/lib/review-intake";

export type IntakeEvent =
  | { kind: "ra_soat"; loai?: string; ten_loai?: string }
  | { kind: "hoi_dap" }
  | { kind: "doi_loai" };

const btnMain = "rounded-lg px-3 py-1.5 text-[13px] font-medium disabled:opacity-60 focus-visible:shadow-[var(--focus-ring)] outline-none";
const btnSub = "rounded-lg px-3 py-1.5 text-[13px] disabled:opacity-60 focus-visible:shadow-[var(--focus-ring)] outline-none";

function chosenText(c: IntakeChosen, card: Card): string {
  if (c.kieu === "hoi_dap") return "Bạn đã chọn: chỉ hỏi đáp";
  const t = c.loai ? card.cac_loai.find((x) => x.ma === c.loai)?.ten : null;
  return `Bạn đã chọn: rà soát${t ? ` (${c.loai === "khac" && c.ten_loai ? c.ten_loai : t})` : ""}`;
}

/**
 * Thẻ trong tin nhắn của bot sau khi người dùng gửi tài liệu vào ô chat (bước 4d, 03-thiet-ke.md mục 14).
 * Đã chọn (`card.chon`) hoặc hết hạn → khoá, hiện lựa chọn. Nút là <button> thật, nhóm loại là radio có legend.
 */
export function IntakeCardView({ card, busy, now, onEvent }: {
  card: Card; busy: boolean; now: number; onEvent: (ev: IntakeEvent) => void;
}) {
  const gid = useId();
  const [loai, setLoai] = useState(card.loai?.ma ?? card.cac_loai[0]?.ma ?? "khac");
  const [tenKhac, setTenKhac] = useState(card.loai?.ten_goi_y ?? "");
  const het = expired(card, now);
  const locked = !!card.chon || het;
  const showTypes = !locked && (card.hanh_dong === "xac_nhan_loai" || (card.hanh_dong === "chua_ho_tro" && card.doi_loai));
  const text = cardText(card);
  const bold = card.loai?.ten;

  return (
    <div className="max-w-[85%] rounded-xl px-3.5 py-3 md:max-w-[75%]" role="group" aria-label="Tài liệu bạn vừa gửi"
      style={{ background: "var(--bg-surface)", border: "1px solid var(--border)" }}>
      <p className="flex items-start gap-2 text-[14px]" style={{ color: "var(--text-primary)" }}>
        <FileSearch size={16} className="mt-0.5 shrink-0" aria-hidden style={{ color: "var(--accent)" }} />
        <span>
          {(card.hanh_dong === "de_nghi" || card.hanh_dong === "chay_luon") && bold
            ? <>Đây có vẻ là <b>{bold}</b>.{conHoi(card) && " Rà soát hợp đồng này?"}</>
            : text}
        </span>
      </p>
      {(card.hanh_dong === "de_nghi" || card.hanh_dong === "chay_luon") && !locked && (
        <p className="mt-1 text-[12px]" style={{ color: "var(--text-muted)" }}>
          Rà soát mất khoảng 20–40 giây; bạn sẽ chọn mình là bên nào trước khi chạy. Kết quả được lưu vào lịch sử rà soát
          (xoá được).
        </p>
      )}

      {showTypes && (
        <fieldset className="mt-2.5" disabled={busy}>
          <legend className="text-[13px] font-medium" style={{ color: "var(--text-secondary)" }}>Loại hợp đồng</legend>
          <div className="mt-1.5 flex flex-col gap-1">
            {card.cac_loai.map((t) => (
              <label key={t.ma} className="flex items-center gap-2 text-[13px]" style={{ color: "var(--text-primary)" }}>
                <input type="radio" name={`${gid}-loai`} value={t.ma} checked={loai === t.ma}
                  onChange={() => setLoai(t.ma)} />
                {t.ten}{t.ho_tro === false && t.ma !== "khac" ? " (chưa hỗ trợ)" : ""}
              </label>
            ))}
          </div>
          {loai === "khac" && (
            <input value={tenKhac} onChange={(e) => setTenKhac(e.target.value)} maxLength={80}
              placeholder="Tên loại, vd. Hợp đồng gia công" aria-label="Tên loại hợp đồng"
              className="mt-2 w-full rounded-lg px-3 py-1.5 text-[13px] outline-none focus:shadow-[var(--focus-ring)]"
              style={{ background: "var(--bg-input)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" }} />
          )}
        </fieldset>
      )}

      {card.hanh_dong === "hoi_dap" ? null : locked ? (
        <p className="mt-2 text-[12px]" style={{ color: "var(--text-muted)" }} aria-live="polite">
          {card.chon ? chosenText(card.chon, card) : "Tài liệu đã hết hạn (30 phút); gửi lại văn bản nếu cần."}
        </p>
      ) : (
        <div className="mt-2.5 flex flex-wrap gap-2">
          {(card.hanh_dong === "de_nghi" || card.hanh_dong === "chay_luon") && (
            <button type="button" disabled={busy} className={btnMain}
              style={{ background: "var(--accent)", color: "var(--text-on-accent)" }}
              onClick={() => onEvent({ kind: "ra_soat" })}>Rà soát</button>
          )}
          {showTypes && (
            <button type="button" disabled={busy} className={btnMain}
              style={{ background: "var(--accent)", color: "var(--text-on-accent)" }}
              onClick={() => onEvent({ kind: "ra_soat", loai, ten_loai: loai === "khac" ? tenKhac.trim() : undefined })}>
              Xác nhận
            </button>
          )}
          {(
            <button type="button" disabled={busy} className={btnSub}
              style={{ background: "var(--bg-hover)", color: "var(--text-secondary)" }}
              onClick={() => onEvent({ kind: "hoi_dap" })}>
              {card.hanh_dong === "chua_ho_tro" ? "Hỏi đáp về hợp đồng này" : "Chỉ hỏi đáp"}
            </button>
          )}
          {card.hanh_dong === "chua_ho_tro" && !card.doi_loai && (
            <button type="button" disabled={busy} className={btnSub}
              style={{ background: "var(--bg-hover)", color: "var(--text-secondary)" }}
              onClick={() => onEvent({ kind: "doi_loai" })}>Đổi loại hợp đồng</button>
          )}
        </div>
      )}
    </div>
  );
}
