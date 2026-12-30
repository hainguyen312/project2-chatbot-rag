/**
 * Nhận hợp đồng từ ô chat (bước 4d, docs/specs/contract-review-v2/03-thiet-ke.md mục 14).
 * Cờ build NEXT_PUBLIC_REVIEW_CHAT_INTAKE=1 (cần NEXT_PUBLIC_REVIEW_IN_CHAT=1; backend DOC_REVIEW_CHAT_INTAKE,
 * DOC_REVIEW_V2, DOC_REVIEW_CHAT_CONTEXT). Tắt → ô chat như bước 2c (nhận diện tạm ở trình duyệt).
 *
 * Bật: file / link / chữ dán dài gửi tới backend /review/intake (lấy chữ, che, nhận diện bằng code; LLM trên bản đã che
 * chỉ khi chưa chắc). Không rà soát, không tra cứu trước khi người dùng bấm. Kết quả là một thẻ trong tin nhắn của bot,
 * lưu cùng cuộc trò chuyện: bấm xong thì khoá thẻ; tải lại trang vẫn thấy đúng trạng thái.
 */
import { REVIEW_IN_CHAT } from "@/lib/review-in-chat";

export const REVIEW_CHAT_INTAKE = REVIEW_IN_CHAT && process.env.NEXT_PUBLIC_REVIEW_CHAT_INTAKE === "1";

export type IntakeAction = "de_nghi" | "xac_nhan_loai" | "chua_ho_tro" | "chay_luon" | "hoi_dap";
export type IntakeLoai = {
  ma: string; ten: string; do_tin_cay: "cao" | "thap"; nguon: string; ten_goi_y: string | null; ho_tro?: boolean;
};
export type IntakeTypeOption = { ma: string; ten: string; ho_tro: boolean };

/** Trả về từ POST /api/review/intake. `hanh_dong: "tin_nhan"` = chữ ngắn, gửi như tin nhắn thường (không lưu gì). */
export type IntakeResponse = {
  intake_id: string | null;
  hanh_dong: IntakeAction | "tin_nhan";
  ket_qua?: "hop_dong" | "khong_phai";
  loai_hop_dong?: IntakeLoai | null;
  muon_ra_soat?: boolean;
  cac_loai?: IntakeTypeOption[];
  anh_xa?: Record<string, string>;
  het_han_sau_giay?: number;
  warnings?: string[];
};

/** Lựa chọn đã bấm trên thẻ (khoá thẻ). */
export type IntakeChosen = { kieu: "ra_soat" | "hoi_dap"; loai?: string; ten_loai?: string };

/** Thẻ lưu trong tin nhắn của bot (không có nội dung văn bản, chỉ mô tả + mã bản nháp đã che). */
export type IntakeCard = {
  intake_id: string;
  hanh_dong: IntakeAction;
  ket_qua: "hop_dong" | "khong_phai";
  loai: IntakeLoai | null;
  cac_loai: IntakeTypeOption[];
  /** epoch ms: bản nháp ở backend hết hạn (30 phút) → thẻ không bấm được nữa */
  het_han_luc: number;
  /** Câu người dùng gõ kèm tài liệu (đã che bằng bảng ánh xạ của tài liệu) */
  cau_hoi?: string;
  chon?: IntakeChosen | null;
  /** Đã bấm [Rà soát hợp đồng] từ trước khi gửi tài liệu: thẻ không hỏi lại, trừ khi người dùng huỷ ở bước chọn bên. */
  da_bam_truoc?: boolean;
  /** Thẻ chưa hỗ trợ: người dùng bấm [Đổi loại hợp đồng] → hiện danh sách loại */
  doi_loai?: boolean;
  /** Không phải hợp đồng / chỉ hỏi đáp mà chưa có câu hỏi: lượt chat kế tiếp dùng tài liệu này làm ngữ cảnh */
  cho_cau_hoi?: boolean;
};

const ID_RE = /^[0-9a-f]{32}$/;
const KHAC = "khac";

export function toCard(r: IntakeResponse, cauHoi: string, now: number): IntakeCard | null {
  if (!r.intake_id || !ID_RE.test(r.intake_id) || r.hanh_dong === "tin_nhan") return null;
  return {
    intake_id: r.intake_id,
    hanh_dong: r.hanh_dong,
    ket_qua: r.ket_qua === "hop_dong" ? "hop_dong" : "khong_phai",
    loai: r.loai_hop_dong ?? null,
    cac_loai: r.cac_loai ?? [],
    het_han_luc: now + (r.het_han_sau_giay ?? 1800) * 1000,
    ...(cauHoi ? { cau_hoi: cauHoi } : {}),
    chon: null,
  };
}

/** Loại rà soát được ngay thì khoá thẻ ở "rà soát"; các trường hợp khác giữ nguyên để thẻ báo hoặc hỏi loại như thường. */
export const daBamRaSoat = (card: IntakeCard): IntakeCard =>
  card.hanh_dong === "de_nghi" || card.hanh_dong === "chay_luon" ? { ...card, chon: { kieu: "ra_soat" }, da_bam_truoc: true } : card;
/** Có hiện câu "Rà soát hợp đồng này?" không. */
export const conHoi = (card: IntakeCard): boolean => !(card.da_bam_truoc && card.chon?.kieu === "ra_soat");

export function expired(card: IntakeCard, now: number): boolean {
  return now >= card.het_han_luc;
}

/** Cùng câu với backend contract_types.thong_bao_chua_ho_tro (03-thiet-ke.md mục 12). */
export function thongBaoChuaHoTro(ten: string | null | undefined): string {
  const t = (ten ?? "").trim();
  const loai = t.toLowerCase().startsWith("hợp đồng") ? t.charAt(0).toLowerCase() + t.slice(1) : (t || "loại hợp đồng này");
  return `Hệ thống chưa hỗ trợ rà soát ${loai}. Chúng tôi sẽ hỗ trợ loại hợp đồng này trong các bản cập nhật sắp tới.`;
}

export function typeOption(card: IntakeCard, ma: string): IntakeTypeOption | undefined {
  return card.cac_loai.find((t) => t.ma === ma);
}

/** Loại đã chọn có được rà soát không (theo `ho_tro` backend trả; không có thông tin → coi là được). */
export function supported(card: IntakeCard, ma: string): boolean {
  return typeOption(card, ma)?.ho_tro !== false;
}

/** Tên loại hiển thị cho mã đã chọn ("khac" + tên gợi ý → tên gợi ý). */
export function tenLoai(card: IntakeCard, ma: string, tenGoiY?: string): string {
  if (ma === KHAC) return (tenGoiY ?? "").trim() || card.loai?.ten_goi_y || "loại hợp đồng này";
  return typeOption(card, ma)?.ten ?? card.loai?.ten ?? "hợp đồng";
}

/** Nội dung chữ của tin nhắn thẻ: hiện trong lịch sử và gửi kèm history cho LLM (không có dữ liệu văn bản). */
export function cardText(card: IntakeCard): string {
  const loai = card.loai?.ten ?? "hợp đồng";
  switch (card.hanh_dong) {
    case "de_nghi":
    case "chay_luon":
      return `Đây có vẻ là ${loai}.${conHoi(card) ? " Rà soát hợp đồng này?" : ""}`;
    case "xac_nhan_loai":
      return "Tôi chưa chắc đây là loại hợp đồng nào. Bạn chọn giúp loại hợp đồng.";
    case "chua_ho_tro":
      return thongBaoChuaHoTro(card.loai?.ma === KHAC ? card.loai?.ten_goi_y ?? card.loai?.ten : card.loai?.ten);
    default:
      return card.cho_cau_hoi
        ? "Văn bản này không phải hợp đồng nên tôi không rà soát. Bạn muốn hỏi gì về văn bản này?"
        : "Văn bản này không phải hợp đồng nên tôi không rà soát; tôi trả lời câu hỏi dựa trên nội dung văn bản.";
  }
}

/** Người dùng chọn loại trên thẻ xác nhận / đổi loại: loại chưa hỗ trợ → thẻ chuyển sang báo chưa hỗ trợ. */
export function afterTypeChoice(card: IntakeCard, ma: string, tenGoiY: string): IntakeCard | "ra_soat" {
  if (supported(card, ma)) return "ra_soat";
  const ten = tenLoai(card, ma, tenGoiY);
  return {
    ...card, hanh_dong: "chua_ho_tro", doi_loai: false, chon: null,
    loai: { ma, ten, do_tin_cay: "cao", nguon: "nguoi_dung", ten_goi_y: ma === KHAC ? ten : null, ho_tro: false },
  };
}

/**
 * Mã tài liệu dùng làm ngữ cảnh cho lượt chat kế tiếp: tin nhắn cuối là thẻ đang chờ câu hỏi và còn hạn.
 * Chỉ một lượt (mục 14: "dùng nội dung làm ngữ cảnh cho lượt đó").
 */
export function pendingIntake(messages: { kind?: string; intake?: IntakeCard }[], now: number): string | null {
  const last = messages[messages.length - 1];
  if (!last || last.kind !== "intake" || !last.intake?.cho_cau_hoi) return null;
  return expired(last.intake, now) ? null : last.intake.intake_id;
}

/** Mã tài liệu của mọi thẻ trong cuộc trò chuyện: để gộp bảng ánh xạ khi hiển thị. */
export function intakeIds(messages: { kind?: string; intake?: IntakeCard }[]): string[] {
  return messages.filter((m) => m.kind === "intake" && m.intake).map((m) => m.intake!.intake_id);
}

export const INTAKE_EXPIRED = "Tài liệu đã hết hạn (30 phút). Vui lòng gửi lại văn bản.";
