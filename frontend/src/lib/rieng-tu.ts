/**
 * Nhận ra thông tin nhận dạng trong tin nhắn, ngay trên trình duyệt, trước khi lưu hay gửi (docs/specs/drafting-v1/07-sua-bang-loi.md mục 2).
 * Chỉ dùng quy tắc nên không bắt được hết: tên viết thường không có lời dẫn, số đọc bằng chữ thì lọt.
 */
export type LoaiRieng = "CCCD" | "CMND" | "HO_CHIEU" | "SDT" | "STK" | "EMAIL" | "CA_NHAN" | "DIA_CHI" | "NAM_SINH";
export const TEN_LOAI: Record<LoaiRieng, string> = {
  CCCD: "số căn cước", CMND: "số chứng minh", HO_CHIEU: "số hộ chiếu", SDT: "số điện thoại", STK: "số tài khoản", EMAIL: "email", CA_NHAN: "họ tên", DIA_CHI: "địa chỉ", NAM_SINH: "năm sinh",
};
/** `cua`: mã bên, "toi" là chính người dùng, null là câu không nói rõ. `chac`: không cho bỏ chặn. */
export type Rieng = { loai: LoaiRieng; tu: number; den: number; chu: string; cua: string | null; chac: boolean };
/** Giá trị đã biết là thông tin nhận dạng. `chac` false: trước đó chỉ nghi, vẫn cho bỏ chặn; số giấy tờ, điện thoại, tài khoản, email thì không bao giờ. */
export type BietSan = { loai: LoaiRieng; chu: string; chac?: boolean };

export const boDau = (s: string) => s.normalize("NFD").replace(/\p{M}/gu, "").replace(/đ/g, "d").replace(/Đ/g, "D");
/** NFC, chữ số kiểu toàn bề ngang về chữ số thường. Từ đây mọi phép đổi giữ nguyên độ dài, để vị trí dùng chung được. */
export const chuanGoc = (s: string) => s.normalize("NFC").replace(/[０-９]/g, (c) => String(c.charCodeAt(0) - 0xff10)).replace(/\u00a0/g, " ");
const DAT_DAU: [RegExp, string][] = ([["oà", "òa"], ["oá", "óa"], ["oả", "ỏa"], ["oã", "õa"], ["oạ", "ọa"], ["uỳ", "ùy"], ["uý", "úy"], ["uỷ", "ủy"], ["uỹ", "ũy"], ["uỵ", "ụy"]] as const)
  .map(([a, b]) => [new RegExp(`${a}(?!\\p{L})`, "gu"), b]);
export const chuThuong = (s: string) => DAT_DAU.reduce((x, [a, b]) => x.replace(a, b), s.toLowerCase());

/** Chữ trong mẫu viết có dấu; người dùng gõ không dấu vẫn khớp. */
export const kd = (m: string) => m.replace(/\\[a-zA-Z](?:\{[^}]*\})?|\p{L}+/gu, (w) => (w[0] === "\\" || boDau(w) === w ? w : `(?:${w}|${boDau(w)})`));
export const TRAI = "(?<![\\p{L}\\p{N}])", PHAI = "(?![\\p{L}\\p{N}])";
export const re = (m: string) => new RegExp(`${TRAI}(?:${kd(m)})${PHAI}`, "gu");

const BEN: [string, RegExp][] = [
  ["ben_cho_vay", re("(?:bên|người) cho (?:vay|mượn)")], ["ben_vay", re("(?:bên|người) (?:đi )?(?:vay|mượn|nợ)")],
  ["ben_duoc_uy_quyen", re("(?:bên|người) được (?:ủy quyền|nhờ)")], ["ben_uy_quyen", re("(?:bên|người) ủy quyền")],
];
export const TOI = "tôi|mình|em|tui|tớ";
const CUA_TOI = [re(`(?:tên|địa chỉ|nhà|số|cước|cccd|cmnd|thoại|sđt|sdt|đt|sinh|tài khoản|stk|email) của (?:${TOI})(?! (?:gái|trai|họ))`), re(`(?:tên|địa chỉ|số|căn cước|điện thoại|sđt|năm sinh) (?:${TOI})(?! (?:gái|trai|họ))`)];
/** Câu nói về người khác có liên quan ("vợ bên vay tên…", "em gái tôi…"), hoặc đang phủ định: không gán cho bên nào. */
const NGUOI_THAN = re("vợ|chồng|con|con trai|con gái|em gái|em trai|anh trai|chị gái|anh họ|chị họ|em họ|bố|mẹ|cha|má|ba mẹ|ông nội|bà nội|cháu|bạn|làm chứng|hàng xóm|kế toán|luật sư|người thân|không phải|chứ không");
const TOI_LA = new RegExp(`^\\s*(?:(?:${kd("dạ|chào bạn|chào|à|ừ")}) )*(?:${kd(TOI)})${PHAI}(?=\\s+(?:${kd("tên|là|sinh|ở|sống")})${PHAI})`, "u");

const DEM_BEN = "(?:bên|người) (?:đi )?(?:cho vay|cho mượn|vay|mượn|nợ|được ủy quyền|ủy quyền|kia)|" + TOI;
const DEM = `(?:[\\s:=,]|${TRAI}(?:${kd(`${DEM_BEN}|là|số|thành|sang|mới|cũ|của|đổi|sửa|ghi|đúng|này|công dân|có|hiện tại|hiện nay|\\d{1,2} (?:chữ )?số`)})${PHAI}){0,14}?`;
const DON_VI_TIEN = "(?:\\s*(?:đồng|dong|đ|vnđ|vnd|triệu|trieu|tr|nghìn|ngàn|nghin|ngan|k|tỷ|tỉ|ty|%|tháng|thang|năm|nam|ngày|ngay|lần|người)(?![\\p{L}\\p{N}]))";
const DAY = "\\+?\\d(?:[ .\\-–_]{0,2}\\d)";
const khoaSo = (k: string, n = "{3,23}") => new RegExp(`${TRAI}(?:${kd(k)})${PHAI}(${DEM})(${DAY}${n})(?!\\d)(?!${DON_VI_TIEN})`, "gu");
const KHOA_SO: [LoaiRieng, RegExp][] = [
  ["CCCD", khoaSo("căn cước công dân|căn cước|cccd|chứng minh nhân dân|chứng minh thư|chứng minh|cmnd|cmt|giấy tờ tùy thân")],
  ["SDT", khoaSo("số điện thoại|điện thoại|sđt|sdt|đt|di động|số máy|zalo|hotline|số phone|phone")], ["STK", khoaSo("số tài khoản|tài khoản|stk|số tk|tk")],
];
const HO_CHIEU = new RegExp(`${TRAI}(?:${kd("hộ chiếu|passport")})${PHAI}(${DEM})([a-z]?\\d{6,8})(?!\\d)`, "gu");
const HO_CHIEU_TRAN = /(?<![\p{L}\p{N}])[A-Z]\d{7,8}(?![\p{L}\p{N}])/gu;
const EMAIL = /[\p{L}\p{N}._%+-]+@[\p{L}\p{N}-]+(?:\.[\p{L}\p{N}-]+)+/gu;
const DAY_DAI = new RegExp(`(?<![\\d])${DAY}{7,23}(?!\\d)`, "gu");
const MAY_BAN = /(?<!\d)\(0\d{2,3}\)[ .-]?\d(?:[ .-]?\d){6,7}(?!\d)/gu;
const NGAY = /(?<![\d.\-/])(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})(?![.\-/]?\d)/gu;
const NAM_SINH = new RegExp(`${TRAI}(?:${kd("ngày tháng năm sinh|năm sinh|ngày sinh|sinh năm|sinh ngày|sn")}|(?<!h[ọo]c )sinh(?=\\s+(?:19|20)\\d{2}))${PHAI}(${DEM})((?:\\d{1,2}[/.\\-]\\d{1,2}[/.\\-])?(?:19|20)\\d{2})(?!\\d)`, "gu");
const HOI = new RegExp(`\\?|${TRAI}(?:${kd("không|gì|sao|bao nhiêu|bao lâu|thế nào|ai")})\\s*[.!]*$`, "u");

const HANH_CHINH = "xã|phường|thị trấn|đặc khu|quận|huyện|thị xã|thành phố|tỉnh|tp|số|đường|phố|ngõ|ngách|hẻm|thôn|xóm|ấp|tổ|khu phố";
const DAN_DIA_CHI = new RegExp(`${TRAI}(?:${kd("địa chỉ|nơi ở|chỗ ở|nơi cư trú|thường trú|tạm trú|hộ khẩu|cư trú tại|cư trú ở|trú tại|ngụ tại|quê quán|quê ở|nhà ở|nhà tại|sống ở|sống tại")})${PHAI}`
  + `((?:[\\s:=]|${TRAI}(?:${kd(`${DEM_BEN}|là|thành|sang|ở|tại|mới|của|nhà|anh|chị|ông|bà|ấy|nó|hiện tại|hiện nay|thường trú|liên hệ|đổi|sửa`)})${PHAI}){0,12})`, "gu");
const SO_TRONG = new RegExp(`(?<!(?:${kd("điều|khoản|điểm|mục|năm|tháng|ngày|bước|trang")})\\s)(?<![\\p{L}\\p{N}/.])\\d{1,4}[a-z]?(?:/\\d+[a-z]?)*\\s+(?!${DON_VI_TIEN.replace("(?:\\s*", "(?:")})\\p{L}{2}`, "u");
/** Sau dấu phẩy mà gặp các chữ này thì đã sang chuyện khác, không còn là địa chỉ. */
const HET_DIA_CHI = new RegExp(`[;\\n?¤]|(?<![\\p{L}\\p{N}](?:p|q|h|x|tp|tt|tx|đ))\\.(?=\\s)|,\\s*(?:${kd("số điện|số tài|số căn|căn cước|cccd|cmnd|sđt|sdt|đt|điện thoại|sinh|năm sinh|email|stk|tên|họ tên|lãi|thời hạn|vay|cho|cần|tôi|mình|bên|người|còn|và|đổi|sửa|bỏ|thì|nhờ|giúp|soạn|làm|có")})${PHAI}|`
  + `\\s(?:${kd("thì|mà|nhưng|nhé|nha|ạ|mượn|có được|có phải|được không|giúp|sinh năm|số điện thoại|căn cước|cccd|sđt|sdt")})${PHAI}`, "u");
const HOA = "\\p{Lu}[\\p{L}'’.]*";
const SO_NHA = new RegExp(`(?<![\\p{L}\\p{N}/.,¤])(?:[Ss]ố (?:nhà )?)?\\d{1,4}[A-Za-z]?(?:/\\d+[A-Za-z]?)*(?:,? (?:ngõ|ngách|hẻm|kiệt|đường|phố|tổ|ngo|ngach|hem|duong|pho) (?:\\d+[A-Za-z]?(?:/\\d+)*)?)*(?:,? ?(?:đường|phố|duong|pho))? ?${HOA}(?: (?:${HOA}|\\d+(?!\\d|/)))+`, "gu");
const THON = new RegExp(`${TRAI}(?:[Tt]hôn|[Xx]óm|[Ấấ]p|[Bb]uôn|[Tt]ổ dân phố|[Kk]hu phố) (?:số )?(?:${HOA}(?: ${HOA})*|\\d+)`, "gu");
const TRUOC_LUAT = new RegExp(`(?:${kd("điều|khoản|điểm|luật|nghị định|thông tư|nghị quyết|số hiệu|mục|chương")})\\s*(?:${kd("số")}\\s*)?$`, "u");
const CHU_LUAT = /^(?:luật|bộ|nghị|thông|tòa|điều|khoản|hiến|pháp|chính|quốc|ủy|công|sở|cục|viện|việt|hợp|bên|người|lãi|triệu|tháng|năm)$/u;

const HO = "nguyễn|trần|lê|phạm|hoàng|huỳnh|phan|vũ|võ|đặng|bùi|đỗ|hồ|ngô|dương|lý|đinh|trịnh|lưu|mai|đoàn|lương|tạ|tô|trương|hà|cao|châu|tống|thái|tăng|quách|kiều|đào|lâm|lại|la|nghiêm|chu|từ|triệu|khổng|văn|phùng|tôn|vương|doãn|giang|đồng|thạch|sơn|ông|thân|bạch|nông|hứa|viên|mạc|đàm|cù|bành|âu|ma|vi|lò|cầm|quàng|hầu|giàng|vừ|sùng|thào|lục|hoàng phủ";
const LA_HO = new Set(HO.split("|").flatMap((h) => [h, boDau(h)]));
/** Chữ thường có thể đứng đầu câu mà trùng họ ("Mai tôi trả", "Từ nay…"): cần thêm dấu hiệu khác. */
const DIA_DANH = new Set("hồ chí minh|hà nội|hà giang|hà nam|hà tĩnh|hà tây|hà đông|hà tiên|cao bằng|cao lãnh|thái bình|thái nguyên|thái lan|lâm đồng|đồng nai|đồng tháp|đồng hới|sơn la|sơn tây|sơn trà|lục nam|châu đốc|châu âu|châu á|giang nam|văn lang|văn phòng|vũ hán|mai châu|kiều hối|lương hưu|cao tốc|đồng ý|la mã|vi phạm|vi bằng|bạch mai|từ liêm|từ sơn".split("|"));
const TRUOC_DIA_DANH = new RegExp(`(?:${kd("quận|huyện|phường|xã|thành phố|tp|tỉnh|thị xã|luật|tòa án|công an|ngân hàng|công ty|trường|bệnh viện")})\\.?\\s*$`, "u");
const DUNG = new Set(("vay mượn cho sinh cccd cmnd căn số địa ở nhé nha ạ đi và có không thì là làm nợ trả nhận ký để cần với hay hoặc còn đã đang sẽ mà nhưng nếu của này đó kia ấy tên họ tuổi năm ngày bị được từ tới đến lúc khi hẹn hứa chịu cố rồi "
  + "sđt sdt đt điện email stk lãi tiền thời muốn nhờ giúp hộ viết soạn khất đòi quỵt vẫn cứ chưa gì nào sao ai trong ngoài trên dưới thành sang chữ in đầy đủ thật giả khác nhầm sai đúng cũng cùng tại vào ra lên xuống thôi luôn").split(" ").flatMap((w) => [w, boDau(w)]));
const KHONG_LA_TEN = new Set("ơi ạ em anh chị tôi mình nội ngoại ta ấy đó này kia nào gì bên người hợp luật tòa ủy bộ công ngân thành xin cảm chào đổi sửa lãi vay mượn cho không có là thì hai ba cả".split(" "));
const DAN_TEN = new RegExp(`${TRAI}(?:${kd("họ và tên|họ tên|tên")})${PHAI}((?:[\\s:=,"“]|${TRAI}(?:${kd(`${DEM_BEN}|là|thành|sang|mới|đầy đủ|của|đổi|sửa|đúng|ông|bà|anh|chị`)})${PHAI}){0,12})`, "gu");
const NOI = new RegExp(`(?:[:=]|${TRAI}(?:${kd("là|thành|sang")})${PHAI})`, "u");
const DAN_LA = new RegExp(`${TRAI}(?:${kd(`${DEM_BEN}|a|b|ai`)})${PHAI}\\s*(?::|${TRAI}(?:${kd("là|tên là|tên")})${PHAI})\\s*(?:(?:${kd("ông|bà|anh|chị|cô|chú")})\\s+)?`, "gu");
const XUNG = new RegExp(`${TRAI}(?:${kd("ông|bà|anh|chị")}|cô|chú|bác|cậu|dì|em|cháu|bạn)\\s+(?=\\p{L})`, "gu");
const BA_DIA_DANH = /^(?:rịa|vì|đình|tơ|tri|đồn|triệu|trưng|tháp|điểm|nà)$/u;
const LOT = "văn|thị|đình|hữu";

type Tu = { chu: string; thuong: string; tu: number; den: number };
/** Các chữ liền nhau từ vị trí `i`, cách đúng một khoảng trắng, tới dấu câu, chữ số hoặc hết. */
function docTu(goc: string, i: number, toiDa = 7): Tu[] {
  const ra: Tu[] = [], r = /\s*([\p{L}][\p{L}'’]*)/uy;
  r.lastIndex = i;
  for (let m = r.exec(goc); m && ra.length < toiDa; m = r.exec(goc)) ra.push({ chu: m[1], thuong: chuThuong(m[1]), tu: r.lastIndex - m[1].length, den: r.lastIndex });
  return ra;
}
const laHoa = (w: string) => /^\p{Lu}/u.test(w);

/** `chiBiet`: chỉ tìm các giá trị trong `biet`. */
export function timRieng(cau: string, biet: BietSan[] = [], chiBiet = false): Rieng[] {
  const goc = chuanGoc(cau), ra: Omit<Rieng, "cua">[] = [];
  let g = goc, s = chuThuong(goc);                           // `g` giữ hoa thường, `s` chữ thường; chỗ đã nhận thành "¤"
  const xoa = (tu: number, den: number) => { const x = "¤".repeat(den - tu); g = g.slice(0, tu) + x + g.slice(den); s = s.slice(0, tu) + x + s.slice(den); };
  const lay = (loai: LoaiRieng, tu: number, den: number, chac: boolean) => {
    while (den > tu && /[\s,.;:"”]/u.test(goc[den - 1])) den--;
    while (tu < den && /[\s,.;:"“]/u.test(goc[tu])) tu++;
    if (den <= tu || goc.slice(tu, den).includes("¤") || g.slice(tu, den).includes("¤")) return;
    ra.push({ loai, tu, den, chu: goc.slice(tu, den), chac }); xoa(tu, den);
  };
  const moi = (r: RegExp, chuoi: () => string, f: (m: RegExpExecArray) => void) => { for (const m of [...chuoi().matchAll(r)]) f(m as RegExpExecArray); };
  const chuSo = (x: string) => x.replace(/\D/g, "");

  moi(/\[[A-Z_]+\d*\]|https?:\/\/\S+/gu, () => g, (m) => xoa(m.index, m.index + m[0].length));
  moi(EMAIL, () => g, (m) => lay("EMAIL", m.index, m.index + m[0].length, true));

  // Giá trị đang có trong thẻ và văn bản trên trình duyệt này: khớp cả khi gõ không dấu, viết liền hay viết cách
  const khongDau = () => boDau(s);
  for (const b of biet) {
    const laSo = /^[\d\s.+-]+$/.test(b.chu), n = chuSo(b.chu), chu = boDau(chuThuong(chuanGoc(b.chu))).trim();
    if (laSo ? n.length < 6 : chu.length < 5 || !/\s/.test(chu)) continue;
    const m = laSo ? n.split("").join("[ .\\-–_]{0,2}") : chu.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/\s+/g, "\\s+");
    moi(new RegExp(`(?<![\\p{L}\\p{N}])${m}(?![\\p{L}\\p{N}])`, "gu"), khongDau, (x) => lay(b.loai, x.index, x.index + x[0].length, b.chac !== false || !/^(?:CA_NHAN|DIA_CHI|NAM_SINH)$/.test(b.loai)));
  }
  if (chiBiet) return ra.sort((a, b) => a.tu - b.tu).map((d) => ({ ...d, cua: null }));

  moi(HO_CHIEU, () => s, (m) => lay("HO_CHIEU", m.index + m[0].length - m[2].length, m.index + m[0].length, true));
  for (const [loai, r] of KHOA_SO) moi(r, () => s, (m) => {
    const n = chuSo(m[2]).length;
    if (/^[1-9]\d{0,2}(?:\.\d{3})+$/.test(m[2]) && /000$/.test(m[2])) return;        // "tài khoản 5.000.000": số tiền
    lay(loai === "CCCD" && n === 9 ? "CMND" : loai, m.index + m[0].length - m[2].length, m.index + m[0].length, true);
  });
  moi(MAY_BAN, () => s, (m) => lay("SDT", m.index, m.index + m[0].length, true));
  if (!HOI.test(s.trim())) moi(NAM_SINH, () => s, (m) => lay("NAM_SINH", m.index + m[0].length - m[2].length, m.index + m[0].length, false));
  moi(HO_CHIEU_TRAN, () => g, (m) => lay("HO_CHIEU", m.index, m.index + m[0].length, true));

  // Không phải thông tin nhận dạng: ngày, số tiền, số hiệu văn bản, dãy năm
  const quaDi = (r: RegExp, dk: (m: RegExpExecArray) => boolean = () => true) => moi(r, () => s, (m) => { if (dk(m)) xoa(m.index, m.index + m[0].length); });
  quaDi(NGAY, (m) => Number(m[1]) >= 1 && Number(m[1]) <= 31 && Number(m[2]) >= 1 && Number(m[2]) <= 12);
  quaDi(/\d+\/(?:19|20)\d{2}\/[\p{L}\d-]+/gu);
  quaDi(new RegExp(`(?<![\\d.,])[1-9]\\d{0,2}(?:[. ]\\d{3})+(?![\\d]|[. ]\\d{3}(?!\\d))`, "gu"), (m) => /000$/.test(m[0]) || new RegExp(`^${DON_VI_TIEN}`, "u").test(s.slice(m.index + m[0].length)));
  quaDi(new RegExp(`(?<![\\d.,])\\d+(?:[.,]\\d+)?(?=${DON_VI_TIEN})`, "gu"));
  quaDi(/(?<![\d.,])[1-9]\d{3,10}(?![\d]|[ .\-]\d)/gu, (m) => /000$/.test(m[0]));
  quaDi(/(?<!\d)(?:19|20)\d{2}(?:\s*[-– ]\s*(?:19|20)\d{2})+(?!\d)/gu);
  moi(DAY_DAI, () => s, (m) => {
    if (TRUOC_LUAT.test(s.slice(0, m.index)) && /^\d{1,3}(?: \d{1,3})+$/.test(m[0])) return;             // "điều 463 464 465 466"
    const n = chuSo(m[0]);
    if (/^1[89]00\d{4,6}$/.test(n)) return;                                                              // tổng đài
    lay(n.length === 12 ? "CCCD" : /^(?:0\d{9}|84\d{9})$/.test(n) ? "SDT" : n.length === 9 ? "CMND" : "STK", m.index, m.index + m[0].length, true);
  });

  // Địa chỉ
  moi(DAN_DIA_CHI, () => s, (m) => {
    const tu = m.index + m[0].length, con = s.slice(tu), h = HET_DIA_CHI.exec(con), den = tu + (h ? h.index : con.length), v = g.slice(tu, den);
    if (TRUOC_LUAT.test(s.slice(0, m.index)) || /^x[ãa] h[ộo]i(?!\p{L})/u.test(s.slice(tu, den))) return;            // "Luật Nhà ở 2023", "nhà ở xã hội"
    if (/^[\d\p{Lu}]/u.test(v) || SO_TRONG.test(chuThuong(v.split(",")[0])) || new RegExp(`^(?:${kd(HANH_CHINH)})${PHAI}`, "u").test(s.slice(tu, den))) lay("DIA_CHI", tu, den, false);
  });
  moi(SO_NHA, () => g, (m) => {
    const dau = /\p{Lu}[\p{L}]*/u.exec(m[0].replace(/^[Ss]ố/u, "  "))?.[0] ?? "";
    if (!TRUOC_LUAT.test(s.slice(0, m.index)) && !CHU_LUAT.test(chuThuong(dau))) lay("DIA_CHI", m.index, m.index + m[0].length, false);
  });
  moi(THON, () => g, (m) => lay("DIA_CHI", m.index, m.index + m[0].length, false));

  // Họ tên
  const chuCai = goc.replace(/[^\p{L}]/gu, ""), hoaHet = chuCai.length > 3 && chuCai === chuCai.toUpperCase();
  const hoa = (w: Tu) => !hoaHet && laHoa(w.chu);
  const dayHoa = (ws: Tu[]) => { const i = ws.findIndex((w) => !hoa(w)); return i < 0 ? ws : ws.slice(0, i); };
  // "trần văn thành", "lê văn năm": chữ dừng mà cũng là tên, đứng cuối mệnh đề thì là tên
  const hetVe = (w: Tu) => /^\s*(?:[,;.\n:)]|$)/u.test(g.slice(w.den));
  const dungLai = (w: Tu, i: number, ws: Tu[]) => DUNG.has(w.thuong) && !(i === 1 && w.thuong === "thi" && LA_HO.has(ws[0].thuong) && !hetVe(w)) && !(i > 0 && /^(?:thành|thanh|năm|nam)$/u.test(w.thuong) && hetVe(w));
  const dayThuong = (ws: Tu[]) => { const i = ws.findIndex(dungLai); return i < 0 ? ws : ws.slice(0, i); };
  const layTen = (ws: Tu[]) => { if (ws.length) lay("CA_NHAN", ws[0].tu, ws[ws.length - 1].den, false); };
  moi(DAN_TEN, () => s, (m) => {
    const ws = docTu(g, m.index + m[0].length);
    if (!ws.length || KHONG_LA_TEN.has(ws[0].thuong)) return;
    if (hoa(ws[0])) return layTen(dayHoa(ws));
    const d = dayThuong(ws), noi = NOI.test(m[1]);
    if (d.length && ((LA_HO.has(d[0].thuong) && d.length > 1) || noi)) layTen(d.slice(0, 6));
  });
  moi(DAN_LA, () => s, (m) => {
    const ws = docTu(g, m.index + m[0].length);
    if (!ws.length || KHONG_LA_TEN.has(ws[0].thuong)) return;
    if (hoa(ws[0])) { const d = dayHoa(ws); if (d.length > 1 || LA_HO.has(ws[0].thuong) || d.length === ws.length || DUNG.has(ws[1].thuong)) layTen(d); return; }
    const d = dayThuong(ws);
    if (d.length > 1 && d.length < 6 && LA_HO.has(d[0].thuong)) layTen(d);
  });
  moi(XUNG, () => s, (m) => {
    const ws = docTu(g, m.index + m[0].length);
    if (ws.length && hoa(ws[0]) && !KHONG_LA_TEN.has(ws[0].thuong) && !(/^b[àa]\s/u.test(m[0]) && BA_DIA_DANH.test(ws[0].thuong))) layTen(dayHoa(ws));
  });
  moi(/(?<![\p{L}\p{N}])H['’]\p{L}+(?: \p{Lu}[\p{L}'’]*){0,3}/gu, () => g, (m) => lay("CA_NHAN", m.index, m.index + m[0].length, false));       // "H'Hen Niê"
  // Họ Việt đi trước: "Nguyễn Văn An", "trần văn bình", "NGUYỄN VĂN AN"
  moi(/(?<![\p{L}\p{N}'’])\p{L}+/gu, () => g, (m) => {
    const w = chuThuong(m[0]);
    if (!LA_HO.has(w) || g[m.index] === "¤") return;
    const ws = docTu(g, m.index), truoc = s.slice(0, m.index);
    if (TRUOC_DIA_DANH.test(truoc)) return;
    if (hoa(ws[0])) {
      const d = dayHoa(ws), t = d.map((x) => x.thuong);
      if (d.length < 2 || d.length > 6 || DIA_DANH.has(t.slice(0, 2).join(" ")) || DIA_DANH.has(t.slice(0, 3).join(" "))) return;
      return layTen(d);
    }
    if (ws.length < 3 || !new RegExp(`^(?:${kd(LOT)})$`, "u").test(ws[1].thuong) || `${ws[0].thuong} ${ws[1].thuong}` === "tu van" || /^(?:bản|ban|phòng|phong|trường|truong|trấn|xã|minh|hóa|hoa học)$/u.test(`${ws[2].thuong}`)) {
      // Cả câu viết hoa: chỉ nhận khi trọn một mệnh đề là họ tên
      const ve = truoc.split(/[,;.\n:]/u).at(-1)!.trim() === "", het = ws.length < 6 && ws.length > 1 && hetVe(ws[ws.length - 1]);
      if (hoaHet && ve && het && !ws.some(dungLai)) layTen(ws);
      return;
    }
    layTen(dayThuong(ws).slice(0, 4));
  });
  // "đổi tên A thành B": B là tên dù viết kiểu gì
  for (const x of ra.filter((r) => r.loai === "CA_NHAN")) {
    const m = new RegExp(`^\\s+(?:${kd("thành|sang")})\\s+`, "u").exec(s.slice(x.den));
    if (m) { const ws = docTu(g, x.den + m[0].length); if (ws.length) layTen(hoa(ws[0]) ? dayHoa(ws) : dayThuong(ws)); }
  }

  ra.sort((a, b) => a.tu - b.tu);
  return ganBen(chuThuong(goc), ra);
}

// ── Của bên nào ──────────────────────────────────────────────────────────────
function benTrong(ve: string): string[] {
  NGUOI_THAN.lastIndex = 0;
  if (NGUOI_THAN.test(ve)) return ["?", "?"];                  // có người khác: coi như không rõ, và mệnh đề sau cũng không kế thừa
  let x = ve;
  const ra: string[] = [];
  for (const [ma, r] of BEN) { r.lastIndex = 0; if (r.test(x)) ra.push(ma); x = x.replace(r, " "); }
  if (TOI_LA.test(ve) || CUA_TOI.some((r) => { r.lastIndex = 0; return r.test(x); })) ra.push("toi");
  return ra;
}
/** Chỉ gán khi mệnh đề nói rõ đúng một bên. Mệnh đề kế tiếp không nói gì khác thì theo mệnh đề trước ("bên vay là A, căn cước …, sinh năm …"). */
function ganBen(s: string, ds: Omit<Rieng, "cua">[]): Rieng[] {
  const che = ds.reduce((x, d) => x.slice(0, d.tu) + "¤".repeat(d.den - d.tu) + x.slice(d.den), s);
  const cat: [number, number][] = [];
  let dau = 0;
  for (const m of che.matchAll(/[,;\n]|\.(?=\s|$)/gu)) { cat.push([dau, m.index]); dau = m.index + 1; }
  cat.push([dau, che.length]);
  const ve = (i: number) => cat.findIndex(([a, b]) => i >= a && i <= b);
  const ra: Rieng[] = [];
  let truoc: Rieng | null = null;
  for (const d of ds) {
    const v = ve(d.tu), chu = che.slice(...cat[v]), ben = benTrong(chu);
    let cua: string | null = ben.length === 1 ? ben[0] : null;
    if (!ben.length && truoc && v - ve(truoc.tu) <= 1 && !(d.loai === "CA_NHAN" || new RegExp(`${TRAI}(?:${kd("tôi|mình|em|anh|chị|ông|bà|nó|họ|bạn|hai bên")})${PHAI}`, "u").test(chu))) cua = truoc.cua;
    truoc = { ...d, cua };
    ra.push(truoc);
  }
  return ra;
}

// ── Thay bằng nhãn ───────────────────────────────────────────────────────────
/** Nhãn → giá trị. `daCo`: chữ có sẵn nhãn (đoạn chat, hợp đồng đã rà soát), để số thứ tự chạy tiếp. */
export type BangNhan = Record<string, string>;
export function thayNhan(cau: string, ds: Rieng[], bang: BangNhan, daCo: string): { chu: string; bang: BangNhan } {
  const goc = chuanGoc(cau), moi: BangNhan = { ...bang };
  const so = (loai: string) => Math.max(0, ...[...`${daCo} ${Object.keys(moi).join(" ")}`.matchAll(new RegExp(`\\[${loai}_(\\d+)\\]`, "g"))].map((m) => Number(m[1])));
  let ra = "", i = 0;
  for (const d of ds) {
    let nhan = Object.keys(moi).find((k) => moi[k] === d.chu && k.startsWith(`[${d.loai}_`));
    if (!nhan) { nhan = `[${d.loai}_${so(d.loai) + 1}]`; moi[nhan] = d.chu; }
    ra += goc.slice(i, d.tu) + nhan; i = d.den;
  }
  return { chu: ra + goc.slice(i), bang: moi };
}
/** "[CA_NHAN_1]" → "[họ tên 1]" khi hiện ra màn hình. */
export const nhanDoc = (s: string) => s.replace(new RegExp(`\\[(${Object.keys(TEN_LOAI).join("|")})_(\\d+)\\]`, "g"), (_, l: LoaiRieng, n) => `[${TEN_LOAI[l]} ${n}]`);

// ── Ý soạn ───────────────────────────────────────────────────────────────────
const VAN_BAN = re("hợp đồng|giấy|văn bản|đơn|mẫu|thỏa thuận|biên bản|biên nhận|cam kết|hđ");
const NHO = re("soạn|soạn thảo|thảo|viết|làm|lập|tạo|điền|ghi|xin|cần|nhờ|giúp|giùm|dùm|hộ|muốn|gửi|kiếm|tìm");
/** Cố ý rộng: nhận nhầm thì chỉ thay nhãn thừa, nhận sót thì lộ thông tin. */
export function coYSoan(cau: string): boolean {
  const s = chuThuong(chuanGoc(cau));
  VAN_BAN.lastIndex = 0; NHO.lastIndex = 0;
  return VAN_BAN.test(s) && (NHO.test(s) || !HOI.test(s.trim()));
}
