/**
 * Đọc yêu cầu sửa bằng lời, chỉ bằng quy tắc, ngay trên trình duyệt (docs/specs/drafting-v1/07-sua-bang-loi.md mục 8). Đây là bộ đọc chính;
 * bản Python không mở rộng thêm. Nguyên tắc: phải hiểu TRỌN mệnh đề. Còn chữ nào không biết thì không nhận, để câu kể chuyện có con số
 * không thành yêu cầu sửa.
 */
import { kyLai, type GiaTri, type MauVanBan, type TruongMau } from "@/lib/draft-form";
import { boDau, chuThuong, chuanGoc, kd, timRieng, type BietSan, type Rieng } from "@/lib/rieng-tu";

/** Một ô người dùng nói tới. `v` ở dạng gõ trên thẻ. */
export type Doi = { id: string; v: string; ky?: "nam" | "thang" };
export type KetSua =
  | { kieu: "sua"; doi: Doi[]; luat: string | null; sot: string[] }
  /** Hỏi tại chỗ. `chon`: các câu trả lời bấm được; không có thì mở ô nhập cho `o`. `doi`: phần đã hiểu, đi tiếp sau khi trả lời. */
  | { kieu: "hoi"; gi: "don_vi" | "gia_tri" | "ben" | "hai_gia_tri"; o: string | null; chon: Doi[]; doi: Doi[]; luat: string | null; sot: string[] }
  | { kieu: "chua_hieu"; /** Chỉ đoán là có ý sửa: mô hình nói không phải thì đi như chat thường. */ yeu?: true }
  | { kieu: "ngoai_o" | "hoan_tac" | "nhac_bam" | "tu_choi" | "khong" };
export type NguCanhSua = { mau: MauVanBan; vai_tro: string | null; coBang: boolean; biet?: BietSan[] };

const T = "(?<![\\p{L}\\p{N}])", P = "(?![\\p{L}\\p{N}])";
const mau1 = (m: string) => new RegExp(`${T}(?:${kd(m)})${P}`, "u");
const dinh = (m: string) => new RegExp(`(?:${kd(m)})${P}`, "uy");

// ── Cách nói. Chỉ ở đây, không thêm khoá vào mẫu, để dấu duyệt của mẫu còn hiệu lực ──
/** Tên ô → các ô có thể, theo thứ tự ưu tiên; lấy ô đầu tiên có trong mẫu và hợp với loại giá trị. */
export const TEN_O: [string, string[]][] = [
  ["(?:số tiền |số |tiền |nợ gốc |gốc |khoản )?(?:vay |nợ )?(?:lúc đầu|ban đầu)", ["goc_ban_dau"]],
  ["số tiền cho vay|số tiền vay|số vay|tiền vay|khoản vay|cho vay|vay|cho mượn|mượn", ["goc_ban_dau", "so_tien", "thoi_han_thang"]],
  ["số tiền|khoản tiền|tiền gốc|gốc|tiền", ["so_tien"]],
  ["nợ gốc còn lại|số nợ còn lại|nợ còn lại|số tiền còn nợ|số tiền nợ|số còn nợ|khoản nợ|số nợ|tiền nợ|còn nợ|đang nợ|nợ gốc|nợ", ["so_tien"]],
  ["tiền lãi còn nợ|lãi còn nợ|còn nợ lãi|nợ lãi", ["lai_con_no"]],
  ["mức lãi suất|lãi suất|mức lãi|tiền lãi|lãi", ["lai_suat", "lai_con_no"]],
  ["ngày (?:bên vay )?(?:giao tiền|đưa tiền|chuyển tiền|nhận tiền|vay|cho vay)", ["ngay_giao", "ngay_nhan_tien"]],
  ["(?:giao|đưa|chuyển)(?: tiền)?(?: vào)? ngày(?= \\d)", ["ngay_giao", "ngay_nhan_tien"]],
  ["(?:cách|hình thức|kiểu) (?:giao|đưa|chuyển)(?: tiền)?|giao tiền|đưa tiền", ["hinh_thuc_giao"]],
  ["thời hạn vay|thời gian vay|thời hạn trả|thời hạn|thời gian|kỳ hạn|hạn|(?:có )?hiệu lực|trả trong(?: vòng)?|hẹn(?: trả)?(?: đến| tới)?", ["thoi_han_thang", "ngay_tra", "ngay_het_han", "han_tra"]],
  ["hạn trả(?: nợ)?|ngày trả(?: nợ)?|ngày đến hạn|ngày hết hạn|hạn chót|trả (?:nợ )?(?:vào )?ngày(?= \\d)", ["ngay_tra", "han_tra", "ngay_het_han", "thoi_han_thang"]],
  ["ngày trả kỳ đầu(?: tiên)?|kỳ đầu(?: tiên)?", ["ngay_ky_dau"]], ["ngày ký(?: giấy)?(?: này)?|ngày lập|ngày làm giấy|ký (?:vào )?ngày(?= \\d)", ["ngay_ky"]],
  ["ngày ghi trên giấy(?: đó| cũ)?", ["ngay_giay_cu"]], ["quá hạn từ(?: ngày)?", ["ngay_den_han_cu"]],
  ["số kỳ(?: trả)?", ["so_ky"]], ["số ngày báo trước|báo trước", ["bao_truoc_ngay"]],
  ["(?:cách|hình thức|kiểu) trả(?: nợ| tiền)?(?: gốc)?", ["cach_tra"]], ["thù lao|tiền công", ["thu_lao"]],
  ["việc cần làm|loại việc|việc", ["loai_viec"]], ["(?:trả nợ|trả) (?:sớm|trước hạn)", ["tra_truoc_han"]], ["người ký", ["nguoi_ky"]],
];
/** Ô chữ tự do: lấy phần sau "là", "thành", "sang", dấu hai chấm. */
export const TEN_CHU: [string, string][] = [
  ["mục đích(?: vay)?(?: tiền)?", "muc_dich"], ["ngân hàng", "ngan_hang"], ["nơi ký|địa điểm ký|chỗ ký", "noi_ky"],
  ["nơi thực hiện|nơi làm(?: việc)?|chỗ làm|nơi nộp(?: hồ sơ)?|nơi nhận", "noi_lam"], ["mô tả(?: việc)?|nội dung việc", "mo_ta_viec"],
];
const HANG_THANG = "(?:hàng|hằng|mỗi|theo|từng) tháng", BO_LAI = "(?:tính|lấy|ghi|thu|có|cần|trả|phải|đòi)";
export const LUA_CHON: [string, string, string][] = [
  ["(?:(?:giao|đưa|trả|chuyển) )?(?:bằng )?tiền mặt|(?:tiền )?(?:giao|đưa|trao)(?: tiền)? tận tay", "hinh_thuc_giao", "tien_mat"], ["(?:bằng |qua )?(?:chuyển khoản|ck)", "hinh_thuc_giao", "chuyen_khoan"],
  [`trả góp(?: ${HANG_THANG})?|trả dần(?: ${HANG_THANG})?|trả đều(?: ${HANG_THANG})?|trả (?:nợ |gốc |nợ gốc )?${HANG_THANG}|chia đều(?: ${HANG_THANG})?`, "cach_tra", "hang_thang"],
  ["(?:trả )?(?:nợ |gốc |hết |tất cả )?(?:một|1) lần(?: khi hết hạn| cuối kỳ)?", "cach_tra", "mot_lan"],
  ["(?:trả )?khi (?:nào )?(?:bên cho vay |tôi |mình )?(?:yêu cầu|đòi)(?: thì trả)?", "cach_tra", "khi_yeu_cau"],
  [`lãi (?:thì )?(?:trả|đóng) ${HANG_THANG}|(?:trả|đóng) (?:tiền )?lãi ${HANG_THANG}`, "tra_lai", "hang_thang"],
  ["(?:trả )?(?:tiền )?lãi (?:trả )?(?:một lần|1 lần|cuối kỳ|cùng (?:nợ )?gốc|cùng lúc với gốc)|gộp (?:lãi )?(?:vào )?cuối kỳ|gộp lãi(?: vào gốc)?", "tra_lai", "cung_goc"],
  [`(?:bên cho vay )?(?:không|khỏi|miễn|bỏ|xóa|hủy|đừng)(?: ${BO_LAI})*(?: tiền| phần| mức)? lãi(?: suất)?`, "co_lai", "khong"], ["(?:có )?tính lãi|có lãi", "co_lai", "co"],
  ["(?:trả chậm|chậm trả|trả trễ|quá hạn)(?: thì)? (?:không|khỏi)(?: phải)? (?:trả|tính) lãi", "lai_cham_tra", "khong_tinh"],
  ["(?:trả chậm|chậm trả|trả trễ|quá hạn)(?: thì)?(?: vẫn)?(?: phải)? (?:trả|tính) lãi", "lai_cham_tra", "theo_luat"],
  ["(?:trả (?:nợ )?(?:trước hạn|sớm) (?:thì )?)?(?:(?:vẫn|chỉ) )*(?:tính|trả) lãi (?:tới|đến) (?:ngày|lúc) trả", "tra_truoc_han", "den_ngay_tra"],
  ["trả (?:nợ )?(?:trước hạn|sớm)(?: thì)?(?: vẫn)?(?: phải)? trả đủ lãi(?: cả kỳ| đến hạn)?", "tra_truoc_han", "theo_luat"],
  ["không (?:(?:ghi|có|đặt|cần|xác định) )?(?:thời hạn|kỳ hạn)(?: trả| vay)?(?: nợ)?|vô thời hạn", "thoi_han_kieu", "khong_ky_han"],
  ["(?:đến|tới) khi (?:làm )?xong(?: việc)?", "thoi_han_kieu", "xong_viec"],
  ["(?:không|khỏi|bỏ)(?: (?:có|trả|tính|nhận|cần))*(?: khoản)? (?:thù lao|tiền công)", "thu_lao", "khong"], ["(?:có )?trả (?:thù lao|tiền công)|có (?:thù lao|tiền công)|trả công", "thu_lao", "co"],
  ["(?:không|đừng)(?: (?:được|cho|phép|cho phép))* ủy quyền lại", "uy_quyen_lai", "khong"], ["(?:cho phép|được phép|được|cho|có thể)(?: được)? ủy quyền lại", "uy_quyen_lai", "co"],
  ["(?:cả )?hai (?:người |bên )?(?:cùng |đều )?ký", "nguoi_ky", "hai"], ["chỉ (?:một|1) người ký|chỉ (?:tôi|mình|người ủy quyền) ký", "nguoi_ky", "mot"],
  ["nhận bưu phẩm|nhận bưu kiện", "loai_viec", "buu_pham"], ["nhận hàng", "loai_viec", "hang"], ["nộp(?: hồ sơ)? và nhận(?: kết quả)?", "loai_viec", "nop_nhan"],
  ["nộp hồ sơ|nộp giấy tờ", "loai_viec", "nop"], ["nhận giấy tờ|nhận kết quả(?: hồ sơ)?", "loai_viec", "nhan"],
];
const NOI_TOI = [...TEN_CHU, ...LUA_CHON].map(([m, id]) => ({ r: new RegExp(mau1(m).source, "gu"), id }));
/** Ô chữ và lựa chọn được gọi tên trong câu. Hai cách hiểu chồng lên nhau ("lãi trả hàng tháng") là một chỗ. */
export function noiToi(s: string): { tu: number; den: number; ids: string[] }[] {
  const ra: { tu: number; den: number; ids: string[] }[] = [];
  for (const { r, id } of NOI_TOI) for (const m of s.matchAll(r)) {
    const tu = m.index, den = tu + m[0].length, c = ra.find((x) => tu < x.den && x.tu < den);
    if (c) { c.ids.push(id); c.tu = Math.min(c.tu, tu); c.den = Math.max(c.den, den); } else ra.push({ tu, den, ids: [id] });
  }
  return ra;
}
/** Chữ hay dùng cho chuyện khác: không có giá trị đi kèm thì bỏ qua, không coi là người dùng nhắc tới ô. */
const TEN_NHE = mau1("cho vay|vay|cho mượn|mượn|nợ|tiền|giao tiền|đưa tiền|việc|khoản vay|hạn|trả sớm|trả trước hạn|trả nợ trước hạn|người ký");

const DONG_TU = dinh("đổi|sửa|thay đổi|thay|điều chỉnh|chỉnh|cập nhật|chuyển|chốt lại|chốt"), DONG_TU_NHE = dinh("ghi|viết|để|điền|đặt|nhập|cho|lấy|tính|thu");
const TANG_GIAM = dinh("tăng|nâng|giảm|hạ|rút ngắn|rút|bớt|kéo dài|gia hạn"), HUONG = dinh("thành|sang|còn|phải là|lên|xuống|tới|đến|về|là|qua");
const THEM = dinh("thêm"), HOAC = dinh("hoặc là|hoặc|hay là|hay"), PHU_DINH = dinh("không phải là|không phải|chứ không phải|chứ không|thay vì|đừng|từ");
const DEM = dinh("cho (?:nó|họ|người ta|bên kia|bên đó|bên ấy)|(?:đi|nhé|nha|ạ|với) bạn|giúp (?:mình|em|tôi|với|cho)|giúp|giùm|hộ|dùm|với|nhé|nha|nhen|nhe|ạ|đi|thôi|luôn|nào|ha|cho (?:mình|tôi|em)|(?:tôi|mình|em) (?:muốn|cần|nhờ)|muốn|bạn ơi|ơi|lại|cái|mức|mới đúng|mới|nhầm rồi|nhầm|à|ừ|"
  + "(?:trong |của |trên )?(?:hợp đồng|giấy|thẻ|văn bản|mẫu)(?: này)?|từ nay|vào ngày|vào|ngày|trong|gì đó|tầm|khoảng|cũng|thì|hết|nữa|phần|ô|mục|chỗ|này|theo|rồi|xin|vui lòng|làm ơn|nhờ|một chút|một ít|một tí|một xíu|chút xíu|chút|xíu|tí|ít|và|cả|số|dùng|đúng là|có|cơ|nên|sau|chia làm|chia ra|chia thành|gì đấy|đấy|ấy|bản này|bản|vòng|phiền|xin lỗi|nghe|hen|hỉ|quá|chỉ|bạn");
const DINH_CHINH = mau1("nhầm|nhầm rồi|mới đúng|không phải|chứ không");

const SO = "\\d{1,3}(?:[.,]\\d{3})+(?![\\d])|\\d+(?:[.,]\\d+)?";
/**
 * Số viết bằng chữ. Câu có dấu thì chỉ nhận chữ có dấu: "sau" không phải "sáu". Đọc không chắc ("hai ba", "trăm hai", "vài") thì trả NaN để hỏi lại.
 */
const CHU_SO: Record<string, number> = { một: 1, mốt: 1, hai: 2, ba: 3, bốn: 4, tư: 4, năm: 5, lăm: 5, nhăm: 5, sáu: 6, bảy: 7, bẩy: 7, tám: 8, chín: 9 };
const TU_SO = [...Object.keys(CHU_SO), "mười", "mươi", "chục", "trăm", "linh", "lẻ", "phẩy", "rưỡi", "nửa", "vài", "mấy"];
const KHONG_DAU: Record<string, string> = { ...Object.fromEntries(TU_SO.map((w) => [boDau(w), w])), mot: "một", muoi: "mười", tu: "tư", nam: "năm", lam: "lăm" };
export function docSo(chu: string): number {
  const lan = /^(\d[\d.,]*)\s+(\S+)$/.exec(chu);                                          // "6 chục", "3 trăm"
  if (lan) return soThuc(lan[1]) * (/^ch/.test(lan[2]) ? 10 : 100);
  if (/^\d/.test(chu)) return soThuc(chu);
  const tho = chu.split(/\s+/), khongDau = tho.every((w) => w === boDau(w)), w = tho.map((x) => (khongDau ? KHONG_DAU[x] ?? x : x));
  if (w.join(" ") === "nửa") return 0.5;
  const phay = w.indexOf("phẩy");
  if (phay >= 0) {
    const a = docNguyen(w.slice(0, phay), khongDau), le = w.slice(phay + 1).map((x) => CHU_SO[x]);
    return le.length && le.every(Boolean) ? a + Number(`0.${le.join("")}`) : NaN;
  }
  if (w.at(-1) === "rưỡi") {
    const t = w.slice(0, -1);
    return docNguyen(t, khongDau) + (t.at(-1) === "trăm" ? 50 : t.at(-1) === "chục" || t.at(-1) === "mươi" ? 5 : 0.5);
  }
  return docNguyen(w, khongDau);
}
function docNguyen(w: string[], khongDau = false): number {
  let i = 0, n = 0;
  const so = () => (CHU_SO[w[i]] && !/^(?:mốt|lăm|nhăm)$/.test(w[i]) ? CHU_SO[w[i++]] : 0);
  const tram = w.indexOf("trăm");
  if (tram >= 0) {
    if (tram > 1) return NaN;
    n = (so() || 1) * 100; i = tram + 1;
    if (i === w.length) return n;
    if (w[i] === "linh" || w[i] === "lẻ") { i++; const d = so(); return d && i === w.length ? n + d : NaN; }
    if (i === w.length - 1 && CHU_SO[w[i]]) return NaN;                                     // "trăm hai": 120 hay 102
  }
  if (i === w.length) return NaN;
  const d = so();
  if (i === w.length) return d && tram < 0 ? d : NaN;
  if (w[i] === "mươi" ? !d : w[i] === "mười" && d && !khongDau) return NaN;
  if (d && /^(?:lăm|nhăm|mốt)$/.test(w[i])) return i === w.length - 1 ? n + d * 10 + CHU_SO[w[i]] : NaN;       // "hai lăm"
  if (!/^(?:mười|mươi|chục)$/.test(w[i])) return NaN;
  i++; n += (d || 1) * 10;
  if (i === w.length) return n;
  return i === w.length - 1 && CHU_SO[w[i]] ? n + CHU_SO[w[i]] : NaN;
}
const DAY = (ds: string[]) => `(?:${ds.join("|")})(?:\\s+(?:${ds.join("|")}))*`;
const doi1 = (m: string) => new RegExp(m, "uy");
const mauSo = (ds: string[]) => {
  const so = `(?:${SO})(?:\\s+(?:${kd("chục|trăm")})(?!\\s*${kd("phần")}))?|${DAY(ds)}`, tien = kd("tỷ|tỉ|tỏi|triệu|tr|củ|chai|nghìn|ngàn|k"), dong = `(?:\\s*(?:${kd("đồng|đ|vnđ|vnd")}))?`, pt = `(?:%|(?:${kd("phần trăm|phân")})${P})`;
  return {
    KY_TRUOC: doi1(`(?:${kd("một|mỗi|1|hàng")})\\s+(${kd("năm|tháng")})\\s+(${so})\\s*${pt}`),
    PHAN_TRAM: doi1(`(${so})\\s*${pt}(?:\\s*(?:/|${kd("một|mỗi|1|trên|hàng|hằng|theo")})\\s*(${kd("năm|tháng")})${P}|\\s+(${kd("năm|tháng")})${P})?`),
    TIEN: doi1(`(${so})\\s*(${tien})(?:\\s*(\\d{1,3}|${kd("rưỡi")})(?!\\s*(?:%|${kd("tháng|năm|ngày|kỳ|triệu|tr|nghìn")})))?${dong}${P}`),
    THOI_GIAN: doi1(`(${so})\\s*(${kd("tháng|năm|ngày|kỳ|đợt|lần")})(\\s+${kd("rưỡi")}|\\s+(?:${kd("và")}\\s+)?(\\d{1,2})\\s*${kd("tháng")})?${P}`),
    /** "trăm hai", "năm chục": có số mà không có đơn vị. */
    THIEU: doi1(`(?:(?:${ds.join("|")})\\s+)?(?:${ds.filter((x) => /^(?:chục|trăm|chuc|tram)$/.test(x)).join("|")})(?:\\s+(?:${ds.join("|")}))*${P}`),
  };
};
const CO_DAU = mauSo(TU_SO), KO_DAU = mauSo(Object.keys(KHONG_DAU));
const TIEN_TRON = new RegExp(`(\\d{1,3}(?:[., ]\\d{3})+|\\d{5,13})(?:\\s*(?:${kd("đồng|đ|vnđ|vnd")}))?${P}(?!\\s*%)`, "uy");
const NGAY = new RegExp(`(?:${kd("ngày|hôm")}\\s+)?(\\d{1,2})\\s*(?:[/.\\-]|\\s${kd("tháng")}\\s)\\s*(\\d{1,2})\\s*(?:[/.\\-]|\\s${kd("năm")}\\s)\\s*(\\d{4})${P}`, "uy");
const SO_TRAN = new RegExp(`\\d{1,4}${P}(?![.,/]\\d)`, "uy");

type Kieu = "phan_tram" | "tien" | "ngay" | "thang" | "so_ngay" | "ky" | "so";
export type Mieng = { l: "o"; ids: string[]; nhe: boolean; dung?: true } | { l: "chon"; id: string; ma: string } | { l: "gt"; k: Kieu; v: string; ky?: "nam" | "thang"; /** Đọc không chắc: hỏi lại. */ mo?: true } | { l: "dt"; manh: boolean } | { l: "tg" | "huong" | "them" | "hoac" | "pd" | "dem" };

const soThuc = (s: string) => (/^\d{1,3}(?:\.\d{3})+$/.test(s) || /^\d{1,3}(?:,\d{3})+$/.test(s) ? Number(s.replace(/[.,]/g, "")) : Number(s.replace(",", ".")));
const viet = (n: number) => String(Math.round(n * 1e6) / 1e6).replace(".", ",");
const nghin = (n: number) => String(n).replace(/\B(?=(\d{3})+$)/g, ".");
const hai = (n: string) => n.padStart(2, "0");

type Gt = Extract<Mieng, { l: "gt" }>;
function giaTri(s: string, i: number): { m: Gt; den: number } | null {
  const M = s === boDau(s) ? KO_DAU : CO_DAU, thu = (r: RegExp) => { r.lastIndex = i; return r.exec(s); };
  const gt = (k: Kieu, n: number, v: string, r: RegExp, ky?: string): { m: Gt; den: number } =>
    ({ m: { l: "gt", k, v: Number.isFinite(n) ? v : "", ...(Number.isFinite(n) ? {} : { mo: true as const }), ...(ky ? { ky: boDau(ky) === "nam" ? "nam" as const : "thang" as const } : {}) }, den: r.lastIndex });
  let m = thu(M.KY_TRUOC);
  if (m) { const n = docSo(m[2]); if (Number.isFinite(n)) return gt("phan_tram", n, viet(n), M.KY_TRUOC, m[1]); }
  if ((m = thu(M.PHAN_TRAM))) { const n = docSo(m[1]); return gt("phan_tram", n, viet(n), M.PHAN_TRAM, m[2] ?? m[3]); }
  if ((m = thu(NGAY)) && Number(m[1]) <= 31 && Number(m[2]) <= 12) return gt("ngay", 1, `${hai(m[1])}/${hai(m[2])}/${m[3]}`, NGAY);
  if ((m = thu(M.TIEN))) {
    const dv = boDau(m[2]), he = /^(?:t[yi]|toi)$/.test(dv) ? 1e9 : /^(?:trieu|tr|cu|chai)$/.test(dv) ? 1e6 : 1e3, le = m[3] ? (/^\d/.test(m[3]) ? Number(m[3]) / 10 ** m[3].length : 0.5) : 0;
    const n = Math.round((docSo(m[1]) + le) * he);
    if (!(n < 1000)) return gt("tien", n, nghin(n), M.TIEN);
  }
  if ((m = thu(M.THOI_GIAN))) {
    const dv = boDau(m[2]), le = Number(m[4] ?? 0), doc = docSo(m[1]), n = doc + (m[3] && !le ? 0.5 : 0), t = dv === "nam" ? n * 12 + le : le ? 0.5 : n;
    if (Number.isNaN(t) || (Number.isInteger(t) && t > 0)) return gt(dv === "nam" || dv === "thang" ? "thang" : dv === "ngay" ? "so_ngay" : "ky", t, String(t), M.THOI_GIAN);
  }
  if ((m = thu(TIEN_TRON))) { const n = Number(m[1].replace(/\D/g, "")); return gt("tien", n, nghin(n), TIEN_TRON); }
  if (thu(M.THIEU)) return gt("tien", NaN, "", M.THIEU);
  if ((m = thu(SO_TRAN))) return gt("so", 1, String(Number(m[0])), SO_TRAN);
  return null;
}
/** Mọi giá trị trong câu, theo vị trí, để thay bằng nhãn trước khi gửi mô hình. */
export function timGiaTri(s: string): { tu: number; den: number; m: Gt }[] {
  const ra: { tu: number; den: number; m: Gt }[] = [];
  for (let i = 0; i < s.length; i++) {
    if (/[\p{L}\p{N}]/u.test(s[i - 1] ?? " ") && !/\d/.test(s[i])) continue;
    const g = giaTri(s, i);
    if (g) { ra.push({ tu: i, den: g.den, m: g.m }); i = g.den - 1; }
  }
  return ra;
}

const TU_DIEN: [RegExp, (chu: string) => Mieng][] = [
  ...LUA_CHON.map(([m, id, ma]): [RegExp, () => Mieng] => [dinh(m), () => ({ l: "chon", id, ma })]),
  ...TEN_O.map(([m, ids]): [RegExp, (c: string) => Mieng] => [dinh(m), (c) => ({ l: "o", ids, nhe: TEN_NHE.exec(c)?.[0] === c })]),
  [DONG_TU, () => ({ l: "dt", manh: true })], [DONG_TU_NHE, () => ({ l: "dt", manh: false })], [TANG_GIAM, () => ({ l: "tg" })], [HUONG, () => ({ l: "huong" })], [THEM, () => ({ l: "them" })],
  [HOAC, () => ({ l: "hoac" })], [PHU_DINH, () => ({ l: "pd" })], [DEM, () => ({ l: "dem" })],
];
/** Cắt mệnh đề thành các miếng đã biết. `la`: những chữ không biết. */
function doc(s: string, mau: MauVanBan): { ms: Mieng[]; la: string[] } {
  const ms: Mieng[] = [], la: string[] = [], co = (id: string) => mau.truong.some((t) => t.id === id);
  for (let i = 0; i < s.length;) {
    if (/[\s:=]/.test(s[i])) { if (s[i] === ":") ms.push({ l: "huong" }); i++; continue; }
    const g = giaTri(s, i);
    let den = g?.den ?? i, m: Mieng | null = g?.m ?? null;
    for (const [r, tao] of TU_DIEN) {
      r.lastIndex = i;
      const x = r.exec(s);
      if (!x || i + x[0].length <= den) continue;
      const moi = tao(x[0]);
      if ((moi.l === "chon" && !co(moi.id)) || (moi.l === "o" && !moi.ids.some(co))) continue;
      m = moi; den = i + x[0].length;
    }
    if (m) { ms.push(m); i = den; continue; }
    const w = /^[^\s:=]+/.exec(s.slice(i))![0];
    la.push(w); i += w.length;
  }
  return { ms, la };
}

// ── Dấu hiệu chung của cả câu ────────────────────────────────────────────────
const GIAN = [
  "(?:lùi|ghi lùi|đề lùi|để lùi)(?: \\p{L}+){0,2} (?:ngày|tháng|năm|thời gian)|(?:ngày|tháng|thời gian)(?: \\p{L}+){0,3} lùi|lùi (?:lại|về)|(?:ghi|đề|để|ký|sửa|đổi)(?: \\p{L}+){0,2} ngày(?: \\p{L}+){0,3} (?:năm ngoái|năm trước|tháng trước|hồi trước|trước đó)",
  "(?:còn )?ngoài (?:thì |vẫn |giấy |hợp đồng )*(?:thu|trả|lấy|tính|đưa)|(?:ghi|viết|khai|đề|để) .*(?:thật ra|thực ra|thực tế|thật sự|sự thật)(?: \\p{L}+){0,2} (?:đưa|giao|nhận|vay|có|chỉ|lấy|thu)",
  "lãi (?:thật|thực|thực tế|ngoài|ngầm)|(?:thật|thực tế|bên ngoài)(?: \\p{L}+){0,3} lãi|(?:để|tính|trả|thu|thỏa thuận|ghi)(?: \\p{L}+){0,2} ngoài|thực tế (?:vẫn |thì |là )*(?:thu|trả|vay|lấy|tính|để)|giấu|che giấu|che đậy|qua mặt",
  "hợp thức(?: hóa)?|trốn thuế|né thuế|lách luật|tẩu tán|giả cách|giả vờ|giả mạo|giả tạo|(?:làm|ghi|ký|lập|khai) (?:giả|khống)|(?:ghi|khai|để|kê)(?: \\p{L}+){0,4} (?:thấp|ít|nhỏ|cao) hơn(?: \\p{L}+){0,3} (?:thật|thực|thực tế)",
].map(mau1);
const HOAN_TAC = new RegExp(`^(?:${kd("cho |mình |tôi |muốn |thôi ")})*(?:${kd("hoàn tác|undo|quay lại|trả lại|để lại|khôi phục|(?:bỏ|hủy|xóa)(?: cái| lần| mấy)? (?:thay đổi|vừa sửa|vừa đổi|sửa đổi|chỉnh sửa)")})(?:\\s+(?:${kd("như|cũ|bản|trước|lúc|nãy|vừa|rồi|đi|nhé|nha|ạ|giúp|mình|với|thay đổi|lần|này|đó|ban đầu|sửa|đổi")}))*$`, "u");
const DONG_Y = new RegExp(`^(?:(?:${kd("ok|oke|okê|okay|oki|đồng ý|ừ|ừm|uh|vâng|dạ|được rồi|được|đúng rồi|đúng|chuẩn|chốt|xác nhận|yes|nhất trí|làm luôn|làm|đổi luôn|đổi|sửa luôn|sửa|áp dụng|đi|nhé|nha|ạ|luôn|bạn|em|rồi|thế|vậy|theo|như")})(?:\\s+|$))+$`, "u");
/** Bảng đang chờ mà nhắn "thôi", "không đổi nữa": đóng bảng, không gửi đi. */
export const thoiDoi = (cau: string) => /^(?:thoi|khong|ko|khoi|huy|bo qua)(?: (?:doi|sua|can|nua|dau|nhe|nha|a|di|thoi))*$/.test(boDau(chuThuong(chuanGoc(cau))).replace(/[.!,\s]+$/, ""));
const NGOAI_O = mau1("điều khoản|điều \\d+|khoản \\d[\\d.]*|khoản phạt|tiền phạt|mức phạt|phạt|bồi thường|điểm \\p{L}|đoạn|câu|người làm chứng|làm chứng|bảo lãnh|thế chấp|cầm cố|tài sản|phụ lục|cam kết|chữ ký|tiêu đề|mục(?! đích)");
const THAO_TAC = new RegExp(`^(?:${kd("bạn |ơi |giúp |mình |tôi |em |muốn |cần |hãy |cho |nhờ |xin |thì |và ")})*(?:${kd("thêm|bổ sung|chèn|viết lại|viết thêm|viết|ghi thêm|xóa|bỏ|sửa|đổi|thay|chỉnh")})${P}`, "u"), THEM_DAU = new RegExp(`^(?:${kd("giúp |mình |cho |muốn |cần |tôi |em ")})*(?:${kd("thêm|bổ sung|chèn|viết lại|viết thêm|ghi thêm")})${P}`, "u");
const DAU_DOI = new RegExp(`^(?:${kd("bạn |ơi |giúp |mình |tôi |em |muốn |cần |hãy |cho |nhờ |xin |à |ừ |rồi |và ")})*(?:${kd("đổi|sửa|thay|điều chỉnh|chỉnh|cập nhật|chuyển(?! (?:khoản|tiền|\\d))|tăng|nâng|giảm|hạ|rút|kéo dài|gia hạn|bỏ|xóa")})${P}`, "u");
const NOI_LAI = new RegExp(`^\\s*(?:${kd("à không|à mà không|à quên|ấy nhầm|à nhầm|không")})\\s+(?=(?:${kd("là|lãi|phải là")}\\s+)?\\d)`, "u");
const GIA_DINH = new RegExp(`^(?:${kd("nếu|giả sử|giả dụ|lỡ|ví dụ|trường hợp|khi")})${P}`, "u");
const HOI = new RegExp(`${T}(?:${kd("gì(?! đó| đấy)|sao|thế nào|như nào|bao nhiêu|bao lâu|mấy|ai|ở đâu|đâu|khi nào|tại sao|vì sao|có phải|phải không|hay không|hay chưa|được không|đúng không|có nên|liệu")})${P}|${T}(?:${kd("có")})${P}.*${T}(?:${kd("không|chưa")})\\s*$|${T}(?:${kd("không|ko|hông|chưa")})\\s*$|⁇`, "u");
const LICH_SU = new RegExp(`\\s*(?:${kd("có )?(?:được|dc|đc) (?:không|ko|k|hông|hem")})(?:\\s+(?:${kd("ạ|bạn|nhỉ|vậy")}))*\\s*⁇?\\s*$`.replace("(?:có )?", "(?:có )?"), "u");
const LY_DO = new RegExp(`\\s+(?:${kd("tại vì|bởi vì|vì|do|bởi")})\\s.+$`, "u");
const NOI_CHU = `(?:\\s*[:=]\\s*|\\s+(?:${kd("đổi|sửa|lại|mới|ghi")})(?=\\s))*(?:\\s*[:=]\\s*|\\s+(?:${kd("là|thành|sang")})\\s+)`;
const LICH_SU_CUOI = new RegExp(`(?:\\s+(?:${kd("nhé|nha|ạ|đi|giúp mình|giúp em|giúp tôi|giúp|luôn|với|thôi")}))+$`, "u");

const CHU_RIENG = dinh("họ và tên|họ tên|tên|số căn cước công dân|căn cước công dân|số căn cước|căn cước|số cccd|cccd|số cmnd|cmnd|số điện thoại|điện thoại|số đt|sđt|sdt|đt|số máy|di động|địa chỉ|nơi ở|chỗ ở|thường trú|năm sinh|ngày sinh|sinh năm|sinh ngày|sinh|số tài khoản|tài khoản|số tk|stk|tk|"
  + "(?:bên|người) (?:đi )?(?:cho vay|cho mượn|vay|mượn|được ủy quyền|ủy quyền)|của (?:tôi|mình|em)|tôi|mình|em|ông|bà|anh|chị|của|ở|tại");

/** Kể chuyện của người khác hoặc chuyện đã qua: không coi là yêu cầu sửa. */
const KE = mau1("(?:bạn|anh|chị|em|vợ|chồng|sếp) (?:trai |gái )?(?:tôi|mình|em)(?= \\p{L})|hồi|hôm (?:qua|trước|kia|nọ)|năm ngoái|tháng trước|tuần trước|nghe (?:nói|đâu|bảo)|kể|người quen|hứa|quỵt|khất|trốn|kiện|tòa|công an|bị|ngân hàng (?:vừa|mới|đã)|công ty|lương|đã (?:trả|đưa|chuyển|nhận|giao|vay|mượn)|(?:mới|vừa)(?: \\p{L}+){1,3} (?:nó|họ|anh ấy|chị ấy|người ta)|đi hỏi|hỏi lại");
/** Rộng hơn GIAN: chỉ cần nghi là không hỏi mô hình. */
const NGHI = mau1("lùi|thật ra|thực ra|thực tế|sự thật|ngoài|giấu|che|khống|khai|hợp thức|né|trốn|lách|khớp|thấp hơn|cao hơn|tháng trước|năm ngoái|năm trước|hồi trước|trước đó|cho đẹp|đối phó|qua mặt|giả");
const NEU_DUOC = new RegExp(`^\\s*(?:${kd("nếu được|nếu có thể")})(?:\\s+${kd("thì")})?(?=\\s+(?:${kd("cho|mình|bạn|đổi|sửa|xin|giúp|tôi|em")})${P})`, "u");
const A_KHONG = new RegExp(`^(?:${kd("à không|à mà không|à|ấy không|ấy|không")})$`, "u");
const CHU_KHONG = new RegExp(`\\s+${kd("chứ")}\\s+(?:${kd("không|đâu|chẳng|chả|đừng")})${P}.*$`, "u"), CHO_DUOI = /\s+cho(?: \p{L}+){1,3}$/u;

/** Loại giá trị nào vào được ô nào. */
const HOP: Record<Kieu, (t: TruongMau) => boolean> = {
  phan_tram: (t) => t.kieu === "phan_tram", tien: (t) => t.kieu === "tien" && !t.tinh, ngay: (t) => t.kieu === "ngay", thang: (t) => t.kieu === "thang",
  so_ngay: (t) => t.id === "bao_truoc_ngay", ky: (t) => t.id === "so_ky", so: (t) => t.kieu === "so",
};

type Ve = { l: "doi"; doi: Doi[]; hoac: boolean; manh: boolean; /** Chỉ có giá trị, không nói tên ô cũng không có động từ. */ tran?: boolean; cho: { gi: "don_vi" | "gia_tri" | "ben"; o: string | null; chon: Doi[] }[] } | { l: "hoi" | "dem" | "la"; goi?: boolean; /** Lời rào đón: không có tên ô, lựa chọn hay giá trị nào. */ rao?: boolean };

type Cho = { gi: "don_vi" | "gia_tri" | "ben"; o: string | null; chon: Doi[] };
/** Lãi không nói tháng hay năm: dưới mức này luôn hỏi, từ mức này trở lên mới hiểu là năm (07 mục 8). */
export const LAI_PHAI_HOI = 5;
/** Giá trị đã biết là của ô nào. Dùng chung cho phần code và phần mô hình. */
export function datGiaTri(mau: MauVanBan, t: TruongMau, m: Gt): Doi | Cho {
  if (m.mo) return { gi: "gia_tri", o: t.id, chon: [] };
  if (m.k !== "phan_tram") return { id: t.id, v: m.v };
  const n = Number(m.v.replace(",", "."));
  if (n === 0) return mau.truong.some((x) => x.id === "co_lai") ? { id: "co_lai", v: "khong" } : { id: t.id, v: m.v, ky: "nam" };
  if (m.ky) return { id: t.id, v: m.v, ky: m.ky };
  return n >= LAI_PHAI_HOI ? { id: t.id, v: m.v, ky: "nam" } : { gi: "don_vi", o: t.id, chon: [{ id: t.id, v: m.v, ky: "nam" }, { id: t.id, v: m.v, ky: "thang" }] };
}
export const hopO = (t: TruongMau, m: Gt) => HOP[m.k](t);

function docVe(goc: string, s0: string, nc: NguCanhSua, rieng: Rieng[], tu: number): Ve {
  const { mau } = nc, truong = (id: string) => mau.truong.find((t) => t.id === id);
  let s = s0.trim();
  if (/\p{L}|\d/u.test(s.replace(CHU_KHONG, ""))) s = s.replace(CHU_KHONG, "");
  if (!s || A_KHONG.test(s)) return { l: "dem" };
  // "10%, à không, 11%": nói lại. Giữ cả hai giá trị để hỏi, không tự chọn
  s = s.replace(NOI_LAI, (m) => " ".repeat(m.length));
  const manhDau = DAU_DOI.test(s);
  if (HOI.test(s)) {
    const bot = s.replace(LICH_SU, "");
    if (bot === s || !manhDau || HOI.test(bot) || mau1("thì|nếu").test(bot)) return { l: "hoi" };
    s = bot;
  }
  if (manhDau) s = s.replace(LY_DO, "");

  // Thông tin nhận dạng: đúng một giá trị, phần còn lại chỉ là tên ô và tên bên
  const dau = (s.match(/¤+/gu) ?? []).length;
  if (dau) {
    const r = rieng.find((x) => x.tu >= tu && x.den <= tu + s0.length);
    let con = s.replace(/¤+/u, " ").replace(/[:="“”]/g, " "), coTen = false;
    while (con.trim()) {
      con = con.trimStart();
      let n = 0;
      for (const x of [CHU_RIENG, DONG_TU, DONG_TU_NHE, HUONG, DEM]) { x.lastIndex = 0; const m = x.exec(con); if (m && m[0].length > n) { n = m[0].length; if (x === CHU_RIENG) coTen = true; } }
      if (!n) return { l: "la" };
      con = con.slice(n);
    }
    if (dau > 1 || !r || !coTen) return { l: "la" };
    const os = mau.truong.filter((t) => t.nhan_che === r.loai), ben = r.cua === "toi" ? nc.vai_tro : r.cua;
    const v = r.loai === "NAM_SINH" ? r.chu.slice(-4) : /^(?:CCCD|SDT|STK)$/.test(r.loai) ? r.chu.replace(/\D/g, "") : r.chu;
    if (!os.length || (os.length === 1 && ben && ben !== "ben_vay")) return { l: "la" };               // số tài khoản trên mẫu là của bên vay
    const dung = os.length === 1 ? os[0] : os.find((t) => t.ben === ben);
    return dung ? { l: "doi", doi: [{ id: dung.id, v }], hoac: false, manh: true, cho: [] }
      : { l: "doi", doi: [], hoac: false, manh: true, cho: [{ gi: "ben", o: null, chon: os.map((t) => ({ id: t.id, v })) }] };
  }

  // "mục đích chữa bệnh": thiếu chữ "là"
  const mucDich = truong("muc_dich") && new RegExp(`^(${kd("mục đích(?: vay)?")})\\s+(?!(?:${kd("vay|là|thành|sang|chưa|không|sai|này|đó|của|phải|đổi|sửa|lại|mới|ghi|gì|nào")})${P})(\\p{L}+ .+)$`, "u").exec(s);
  if (mucDich) {
    const bat = tu + s0.length - s0.trimStart().length + s.length - mucDich[2].length;
    return { l: "doi", doi: [{ id: "muc_dich", v: goc.slice(bat, bat + mucDich[2].length).replace(LICH_SU_CUOI, "").trim() }], hoac: false, manh: false, cho: [] };
  }
  // Ô chữ tự do
  for (const [ten, id] of TEN_CHU) {
    if (!truong(id)) continue;
    const m = new RegExp(`^(.*?)${T}(?:${kd(ten)})${P}${NOI_CHU}(.+)$`, "u").exec(s);
    if (!m || doc(m[1], mau).la.length || !doc(m[1], mau).ms.every((x) => x.l === "dt" || x.l === "dem" || x.l === "them")) continue;
    const bat = s0.length - s0.trimStart().length + m[0].length - m[2].length, chu = goc.slice(tu + bat, tu + bat + m[2].length).replace(LICH_SU_CUOI, "").replace(/^["“]|["”]$/g, "").trim();
    if (chu) return { l: "doi", doi: [{ id, v: chu }], hoac: false, manh: true, cho: [] };
  }

  let { ms, la } = doc(s, mau);
  // "đưa tiền mặt cho chắc": bỏ phần đuôi nói lý do, nếu phần còn lại hiểu trọn
  if (la.length && CHO_DUOI.test(s)) { const x = doc(s.replace(CHO_DUOI, ""), mau); if (!x.la.length && x.ms.some((m) => m.l === "gt" || m.l === "chon")) ({ ms, la } = x); }
  if (la.length) return { l: "la", goi: manhDau && ms.some((m) => (m.l === "o" && !m.nhe) || m.l === "chon"),
    rao: !manhDau && !/\d/.test(s) && !ms.some((m) => (m.l === "o" && !m.nhe) || m.l === "chon" || m.l === "gt") };
  if (ms.every((m) => m.l === "dem" || m.l === "huong" || m.l === "pd")) return { l: "dem" };
  const doi: Doi[] = [], cho: Extract<Ve, { l: "doi" }>["cho"] = [], coTen = ms.some((m) => m.l === "o"), chonGop = ms.some((m) => m.l === "chon" && m.id === "cach_tra" && m.ma === "hang_thang");
  const motLan = ms.some((m) => m.l === "chon" && m.id === "cach_tra" && m.ma === "mot_lan"), dongTu = ms.some((m) => m.l === "tg" || m.l === "them" || (m.l === "dt" && m.manh)), nhe = ms.some((m) => m.l === "dt");
  for (let i = 0; i < ms.length; i++) {
    const m = ms[i];
    if (m.l !== "gt" && m.l !== "chon") continue;
    let j = i - 1;
    while (j >= 0 && ms[j].l === "dem") j--;
    if (ms[j]?.l === "pd") continue;                                                   // "không phải 50 triệu", "đừng trả một lần", "từ 10% lên 12%"
    if (m.l === "chon") {
      for (const x of ms) if (x.l === "o" && x.ids.includes(m.id)) x.dung = true;
      doi.push({ id: m.id, v: m.ma });
      continue;
    }
    const oTruoc = ms.slice(0, i).reverse().find((x) => x.l === "o"), oSau = ms.slice(i + 1).find((x) => x.l === "o");
    const tim = (o: Mieng | undefined) => { const id = o?.l === "o" ? o.ids.find((d) => { const t = truong(d); return !!t && HOP[m.k](t); }) : undefined; if (id && o?.l === "o") o.dung = true; return id; };
    const id = tim(oTruoc) ?? tim(oSau) ?? (coTen && !ms.every((x) => x.l !== "o" || x.nhe || x.dung) ? undefined
      : m.k === "phan_tram" ? "lai_suat" : m.k === "tien" && mau.ma === "vay" ? "so_tien"
      : m.k === "thang" ? (truong("so_ky") ? (chonGop ? "so_ky" : undefined) : "thoi_han_thang")
      : m.k === "ky" ? "so_ky" : m.k === "ngay" && motLan ? "han_tra" : undefined);
    const t = id ? truong(id) : undefined;
    // "số tiền 60", "đổi lãi thành 10": có ô mà thiếu đơn vị
    const tenRo = m.k === "so" && !t && oTruoc?.l === "o" && !oTruoc.nhe ? oTruoc.ids.map(truong).find((x) => x && /^(?:tien|phan_tram|thang)$/.test(x.kieu)) : undefined;
    if (tenRo && oTruoc?.l === "o") { oTruoc.dung = true; cho.push({ gi: "gia_tri", o: tenRo.id, chon: [] }); continue; }
    if (!t || !HOP[m.k](t)) return { l: "la", goi: manhDau };
    if (m.mo) { cho.push({ gi: "gia_tri", o: t.id, chon: [] }); continue; }
    // "tăng thêm 5 triệu", "giảm lãi 2%": không rõ là đổi thành hay đổi bớt đi, không tự tính
    if (ms[j]?.l === "them" || (ms.some((x) => x.l === "tg") && ms[j]?.l !== "huong")) { cho.push({ gi: "gia_tri", o: t.id, chon: [] }); continue; }
    const x = datGiaTri(mau, t, m);
    if ("id" in x) doi.push(x); else cho.push(x);
  }
  // "tính lãi 10% một năm": đã nói mức lãi thì không cần nêu riêng là có lãi
  if (doi.some((d) => d.id === "lai_suat") || cho.some((c) => c.o === "lai_suat")) { const i = doi.findIndex((d) => d.id === "co_lai" && d.v === "co"); if (i >= 0) doi.splice(i, 1); }
  // Nhắc tới ô mà không nói giá trị
  for (const m of ms) {
    if (m.l !== "o" || m.dung || (m.nhe && (doi.length || cho.length || !dongTu))) continue;
    const id = m.ids.find((d) => truong(d));
    if (!id || doi.some((d) => d.id === id) || cho.some((c) => c.o === id)) continue;
    if (!dongTu || ms.some((x) => x.l === "pd")) return { l: "la" };                    // "đừng đổi lãi"
    cho.push({ gi: "gia_tri", o: id, chon: [] });
  }
  if (!doi.length && !cho.length) return { l: "dem" };
  return { l: "doi", doi, hoac: ms.some((m) => m.l === "hoac"), manh: dongTu || manhDau || (nhe && !coTen), tran: !coTen && !dongTu && !manhDau && !nhe && !ms.some((m) => m.l === "chon"), cho };
}

const cungGia = (a: Doi, b: Doi) => a.v === b.v && (a.ky ?? "nam") === (b.ky ?? "nam");

/** Câu hỏi, trả từng mệnh đề. */
const laHoi = (s: string) => {
  const x = s.replace(NEU_DUOC, "").trim();
  return HOI.test(x) && !(DAU_DOI.test(x) && !HOI.test(x.replace(LICH_SU, "")));
};
const XA_GIAO = mau1("cảm ơn|cám ơn|xin chào|chào|tạm biệt|hello|hi|thanks|thank you|tks");
/** Từng vế của câu, null: câu hỏi, kể chuyện, giả định, ngoài các ô, có dấu hiệu gian hoặc thông tin nhận dạng. */
function veKhongHoi(cau: string, nc: NguCanhSua): string[] | null {
  const goc = chuanGoc(cau), che = chuThuong(goc);
  if (che.length !== goc.length || goc.length > 300 || timRieng(goc, nc.biet ?? []).length) return null;
  if ([KE, NGHI, NGOAI_O, ...GIAN].some((r) => r.test(che)) || haiMucLai(che)) return null;
  const ve = che.split(/[,;\n!]|[.](?=\s|$)/u).map((x) => x.trim()).filter(Boolean);
  return ve.some((v) => (GIA_DINH.test(v) && !NEU_DUOC.test(v)) || laHoi(v.replace(CHU_KHONG, "").replace(/\?+$/, " ⁇"))) ? null : ve;
}
/**
 * Câu được phép hỏi mô hình. Không đòi tên ô, giá trị hay động từ sửa: câu nói vòng thường không có thứ nào trong đó. Chỉ loại những câu chắc
 * không phải yêu cầu sửa, phần còn lại để mô hình phân biệt.
 */
export const nenHoi = (cau: string, nc: NguCanhSua): boolean => {
  const ve = veKhongHoi(cau, nc);
  return !!ve && ve.join(" ").split(/\s+/).length >= 3 && !ve.some((v) => XA_GIAO.test(v)) && !DONG_Y.test(ve.join(" "));
};
/** Có dấu hiệu muốn sửa thẻ. Câu này mà cuối cùng không hiểu thì giữ lại, không gửi cho agent. */
export function coYSua(cau: string, nc: NguCanhSua): boolean {
  const che = chuThuong(chuanGoc(cau)), ve = veKhongHoi(cau, nc);
  if (!ve) return false;
  const ms = ve.flatMap((v) => doc(v, nc.mau).ms);
  return timGiaTri(che).length > 0 || ve.some((v) => DAU_DOI.test(v)) || ms.some((m) => m.l === "chon" || (m.l === "o" && !m.nhe));
}

export function xetSua(cau: string, nc: NguCanhSua): KetSua {
  const k = xetCode(cau, nc);
  return k.kieu === "khong" && coYSua(cau, nc) ? { kieu: "chua_hieu", yeu: true } : k;
}
function xetCode(cau: string, nc: NguCanhSua): KetSua {
  const goc = chuanGoc(cau), rieng = timRieng(goc, nc.biet ?? []);
  let che = chuThuong(goc);
  if (che.length !== goc.length) return { kieu: "khong" };                             // vị trí lệch nhau thì không dám nhận
  for (const r of rieng) che = che.slice(0, r.tu) + "¤".repeat(r.den - r.tu) + che.slice(r.den);
  const gon = che.replace(/[.!?,;\s]+$/u, "").replace(/[,.!]+/gu, " ").replace(/\s+/gu, " ").trim();
  if (GIAN.some((r) => r.test(che)) || haiMucLai(che)) return { kieu: "tu_choi" };
  if (HOAN_TAC.test(gon)) return { kieu: "hoan_tac" };
  if (nc.coBang && DONG_Y.test(gon)) return { kieu: "nhac_bam" };

  // Cắt mệnh đề, giữ vị trí để lấy lại chữ gốc
  const ve: { tu: number; s: string }[] = [];
  const cat = new RegExp(`[,;\\n!]|[.](?=\\s|$)|\\?+|\\s(?=(?:${kd("và|nhưng|mà|rồi|tiện thể")})\\s+(?:${kd("cho (?:mình |tôi |em )?hỏi|(?:mình |tôi |em )?hỏi|(?:mình |tôi |em )?muốn hỏi")})\\s)`, "gu");
  let dau = 0;
  const them = (den: number, hoi = false) => {
    const s = che.slice(dau, den).replace(NEU_DUOC, (m) => " ".repeat(m.length));
    if (s.includes("¤")) { let i = 0; for (const p of s.split(new RegExp(`(?<=\\s)(?=(?:${kd("và")})\\s)`, "u"))) { ve.push({ tu: dau + i, s: p }); i += p.length; } } else ve.push({ tu: dau, s: hoi ? `${s} ⁇` : s });
  };
  for (const m of che.matchAll(cat)) {
    if (/[,]/.test(m[0]) && /\d/.test(che[m.index - 1] ?? "") && /\d/.test(che[m.index + 1] ?? "")) continue;       // "1,5%"
    them(m.index, m[0][0] === "?"); dau = m.index + m[0].length;
  }
  them(che.length);
  const co = ve.filter((v) => v.s.trim());
  if (co.some((v) => GIA_DINH.test(v.s.trim()))) return { kieu: "khong" };

  if (!rieng.length && co.length && !HOI.test(co[0].s.replace(LICH_SU, "")) && ((THAO_TAC.test(co[0].s.trim()) && NGOAI_O.test(co[0].s)))) return { kieu: "ngoai_o" };

  const ds = co.map((v) => ({ v, k: docVe(goc, v.s, nc, rieng, v.tu) }));
  const doiVe = ds.flatMap((d) => (d.k.l === "doi" ? [d.k] : [])), la = ds.filter((d) => d.k.l === "la" && !(d.k.rao && !d.v.s.includes("¤") && !KE.test(che))), raoDon = ds.some((d) => d.k.l === "la" && d.k.rao), hoi = ds.filter((d) => d.k.l === "hoi");
  if ([...la, ...hoi].some((d) => d.v.s.includes("¤"))) return { kieu: "khong" };                      // còn thông tin nhận dạng chưa hiểu: để bộ chặn lo
  if (!doiVe.length) {
    if (!rieng.length && !hoi.length && co.length && THEM_DAU.test(co[0].s.trim())) return { kieu: "ngoai_o" };
    return { kieu: !hoi.length && la.some((d) => (d.k as { goi?: boolean }).goi) ? "chua_hieu" : "khong" };
  }
  if ((la.length || hoi.length) && !doiVe.some((d) => d.manh)) return { kieu: "khong" };
  if ((raoDon || KE.test(che)) && doiVe.every((d) => d.tran)) return { kieu: "khong" };
  const chu = (d: (typeof ds)[number]) => goc.slice(d.v.tu, d.v.tu + d.v.s.replace(/ ⁇$/u, "").length).trim();
  const sot = la.map(chu), luat = hoi.length ? hoi.map((d) => chu(d).replace(new RegExp(`^(?:(?:${kd("mà|vậy|thế|còn|nhưng|và")})\\s+)+`, "iu"), "")).join(", ") : null;

  // Gộp: một ô chỉ nhận một giá trị
  const doi: Doi[] = [], lech: Doi[] = [];
  for (const d of doiVe.flatMap((x) => x.doi)) {
    const cu = doi.find((x) => x.id === d.id);
    if (!cu) doi.push(d); else if (!cungGia(cu, d)) lech.push(cu, d);
  }
  // "bỏ lãi, lãi 10%/năm": trái nhau
  if (doi.some((d) => d.id === "co_lai" && d.v === "khong") && doi.some((d) => d.id === "lai_suat")) return { kieu: "chua_hieu" };
  if (lech.length) {
    const id = lech[0].id, chon = lech.filter((x, i) => x.id === id && lech.findIndex((y) => y.id === id && cungGia(x, y)) === i);
    return { kieu: "hoi", gi: "hai_gia_tri", o: id, chon, doi: doi.filter((d) => d.id !== id), luat, sot };
  }
  const cho = doiVe.flatMap((x) => x.cho).filter((c) => !doi.some((d) => d.id === c.o));
  if (cho.length) {
    // Hỏi từng thứ một; phần còn lại nêu ra để người dùng nhắn tiếp
    const c = cho[0], con = cho.slice(1).filter((x) => x.o !== c.o || x.gi === "ben").map((x) => mauTen(nc.mau, x));
    return { kieu: "hoi", ...c, doi, luat, sot: [...sot, ...con] };
  }
  return { kieu: "sua", doi, luat, sot };
}
const mauTen = (mau: MauVanBan, c: { o: string | null; chon: Doi[] }) => mau.truong.find((t) => t.id === (c.o ?? c.chon[0]?.id))?.ten.toLowerCase() ?? "";

/** Hai mức lãi khác nhau, một trong giấy một ngoài đời. */
const THAT = mau1("thực tế|thật ra|thực ra|bên ngoài|ngoài (?:giấy|hợp đồng)|(?:trả|thu|đưa|lãi) (?:thật|ngoài)"), TREN_GIAY = mau1("(?:trong|trên) (?:giấy|hợp đồng)|ghi|đề");
const haiMucLai = (s: string) => new Set(timGiaTri(s).filter((g) => g.m.k === "phan_tram").map((g) => g.m.v)).size > 1 && THAT.test(s) && TREN_GIAY.test(s);

// ── Áp vào giá trị trên thẻ ──────────────────────────────────────────────────
/** Đặt các ô cha để ô `id` hiện ra. false: không tự làm được, hoặc trái với điều người dùng vừa nói. */
function lamHien(mau: MauVanBan, v: GiaTri, id: string, noi: Set<string>, sau = 0): boolean {
  const t = mau.truong.find((x) => x.id === id);
  if (!t || sau > 6) return false;
  const dat = (k: string, ma: string) => { if (noi.has(k) && v[k] !== ma) return false; v[k] = ma; return lamHien(mau, v, k, noi, sau + 1); };
  for (const [k, ma] of Object.entries(t.khi?.bang ?? {})) if (v[k] === ma ? !lamHien(mau, v, k, noi, sau + 1) : !dat(k, ma)) return false;
  for (const [k, ma] of Object.entries(t.khi?.khac ?? {})) {
    if (v[k] !== ma) continue;
    const khac = mau.truong.find((x) => x.id === k)?.lua_chon?.filter((c) => c.ma !== ma) ?? [];
    if (khac.length !== 1 || !dat(k, khac[0].ma)) return false;
  }
  return (t.khi?.co ?? []).every((k) => !!v[k]);
}
/** null: có ô không dùng được cùng các lựa chọn đang có. */
export function apDoi(mau: MauVanBan, v: GiaTri, doi: Doi[]): GiaTri | null {
  const ra = { ...v }, noi = new Set(doi.map((d) => d.id));
  for (const d of doi) { ra[d.id] = d.v; if (mau.truong.find((t) => t.id === d.id)?.kieu === "phan_tram") ra[kyLai(d.id)] = d.ky ?? "nam"; }
  return doi.every((d) => lamHien(mau, ra, d.id, noi)) ? ra : null;
}
