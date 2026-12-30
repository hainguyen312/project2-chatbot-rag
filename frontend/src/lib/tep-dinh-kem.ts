/**
 * Người dùng muốn làm gì với file kẹp ở ô chat (docs/specs/drafting-v1/10-sua-file-tai-len.md mục 1). Chỉ là quy tắc chạy trên trình duyệt,
 * không gọi mạng. Không chắc thì trả "khong_ro": nơi gọi giữ khung chọn, không gửi gì.
 */
export type YTep = "sua" | "ra_soat" | "khong_ro";
/** Bấm [Rà soát hợp đồng] mà ô chat trống. */
export const CAU_RA_SOAT = "Rà soát hợp đồng này giúp tôi.";

const tu = (s: string) => new RegExp(`(?<![\\p{L}\\d])(?:${s})(?![\\p{L}\\d])`, "u");
const VIEC_SUA = "chỉnh sửa|sửa chữa|sửa đổi|sửa|điều chỉnh|chỉnh|thay đổi|(?<!trao )đổi|cập nhật";
const NHAC_SUA = tu(VIEC_SUA);
/** Đứng ngay trước động từ thì câu không phải yêu cầu sửa. */
const PHU_DINH = tu(`(?:đừng|không|chưa|khỏi|chẳng|khoan)(?: (?:cần|muốn|phải|được|nên|có|hãy|vội))*(?: (?:tự|bị))? (?:${VIEC_SUA})`);
const RA_SOAT = tu("rà soát|soát lại|soát (?:giúp|hộ)|kiểm tra (?:(?:giúp|hộ|lại|cho|tôi|mình|em) )*(?:hợp đồng|hđ|văn bản|giấy|file|tệp)|bất lợi|rủi ro|có vấn đề gì|trái luật");
const KHONG_RA_SOAT = tu("(?:đừng|không|chưa|khỏi|khoan)(?: (?:cần|muốn|phải))* (?:rà soát|soát|kiểm tra)");
/** Câu hỏi về việc sửa ("có sửa được không", "cần sửa chỗ nào"), trừ khi là nhờ làm hộ ("sửa giúp tôi được không"). */
const HOI_GI = tu("gì|nào|sao|bao nhiêu|bao lâu|bao giờ|ai|có (?:cần|phải|nên)"), HOI = tu("có được|được không|hay không|chưa|không"), HOI_CUOI = /\?\s*$/;
const NHO = tu(`(?:${VIEC_SUA})(?: \\p{L}+){0,4} (?:giúp|hộ|giùm|dùm|cho (?:tôi|mình|em))|(?:giúp|hộ|giùm|nhờ|muốn|cần|cho|hãy)(?: (?:tôi|mình|em|bạn|anh|chị|được|để))* (?:${VIEC_SUA})`);
/** Chủ ngữ khác người nhắn: "bên thuê đổi ý", "chủ nhà sửa giá". */
const KE = tu(`(?:bên|chủ nhà|chủ|họ|người ta|ông|bà|công ty)(?: \\p{L}+){0,3} (?:tự ý |tự |muốn |đòi |đã )?(?:${VIEC_SUA})`);
/** Đổi thứ không phải ô trong văn bản. */
const DOI_KHAC = tu("đổi (?:ý|trả|tiền lẻ|chủ|luật|mật khẩu)|sửa (?:nhà|xe|chữa|điện|luật)|cập nhật (?:luật|quy định)");

/** Tách câu thành các vế ở dấu câu, từ nối và ngay sau "rà soát". */
const VE = /[,.;?!\n]+|(?<![\p{L}\d])(?:và|rồi|sau đó|xong|hoặc|hay là|đồng thời|rà soát|soát lại)(?![\p{L}\d])/u;
const MO_DAU_SUA = new RegExp(`^(?:(?:chỉ|hãy|nhờ|để|còn|thì|vừa|cả) )*(?:${VIEC_SUA})(?![\\p{L}\\d])`, "u");
/** Câu có yêu cầu sửa, kể cả khi còn nhờ rà soát ("rà soát rồi sửa giúp tôi"). "Rà soát điều khoản thay đổi giá" thì không. */
export function coYSua(cau: string): boolean {
  if (yVoiTep(cau) === "sua") return true;
  const s = cau.normalize("NFC").toLowerCase().replace(/[^\S\n]+/g, " ").trim();
  return RA_SOAT.test(s) && s.split(VE).map((v) => v.trim()).some((v) => yVoiTep(v) === "sua" && (MO_DAU_SUA.test(v) || NHO.test(v)));
}

export function yVoiTep(cau: string): YTep {
  const s = cau.normalize("NFC").toLowerCase().replace(/\s+/g, " ").trim();
  if (!s) return "khong_ro";
  const nhacSua = NHAC_SUA.test(s), soat = RA_SOAT.test(s);
  if (soat) return nhacSua || KHONG_RA_SOAT.test(s) ? "khong_ro" : "ra_soat";
  if (!nhacSua || PHU_DINH.test(s) || KE.test(s) || DOI_KHAC.test(s)) return "khong_ro";
  if (HOI_GI.test(s)) return "khong_ro";
  return (HOI.test(s) || HOI_CUOI.test(s)) && !NHO.test(s) ? "khong_ro" : "sua";
}
