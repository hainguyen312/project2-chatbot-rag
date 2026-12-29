/**
 * Kiểm tra chéo giá trị viết tay ngay tại ô xác nhận (03-thiet-ke.md mục 9). Chỉ cảnh báo để người dùng nhìn lại ảnh, không
 * tự sửa và không chặn xác nhận: bản gốc có thể viết sai thật. Thuần hàm, không import gì, để `evaluation/kiem_tra_cheo.mjs`
 * chạy đúng mã này khi đo.
 */
export type MucKiem = { nhan: string; chu: string };
export type LoaiO = "cccd" | "mst" | "dien_thoai" | "ngay" | "phan_tram" | "tien" | "bang_chu" | "ngay_trong_thang";

const tran = (s: string) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[đĐ]/g, "d").toLowerCase().replace(/\s+/g, " ").trim();
const chuSo = (s: string) => s.replace(/\D/g, "");

const NGAY_SO = /^\D*(\d{1,2})\s*[/.\-–]\s*(\d{1,2})\s*[/.\-–]\s*(\d{4}|\d{2})\D*$/;
const NGAY_CHU = /ngay\s*(\d{1,2})\s*thang\s*(\d{1,2})\s*nam\s*(\d{4})/;
const TIEN_CHU = /\b(?:nghin|ngan|trieu|ty|ti)\b/;

/** Loại ô: theo nhãn in cùng dòng; không đọc được nhãn thì theo dạng của giá trị. */
export function loaiO({ nhan, chu }: MucKiem): LoaiO | null {
  const n = tran(nhan), c = tran(chu);
  if (/cccd|can cuoc|cmnd|cmtnd|chung minh/.test(n)) return "cccd";
  if (/ma so thue|\bmst\b/.test(n)) return "mst";
  if (/dien thoai|\bsdt\b/.test(n)) return "dien_thoai";
  if (/bang chu/.test(n)) return "bang_chu";
  if (/bang so|gia tri truoc thue|muc luong/.test(n) && !/%/.test(n)) return "tien";
  if (/%|thue gtgt|phat vi pham, |muc phat|lai cham/.test(n)) return "phan_tram";
  if (/tra luong vao ngay/.test(n)) return "ngay_trong_thang";
  if (/hom nay|sinh ngay|truoc ngay|bat dau lam viec|hop dong den|den ngay|ngay ky|cap ngay/.test(n)) return "ngay";
  if (/%/.test(c)) return "phan_tram";
  if (/\d/.test(c) && /\bdong\b|vnd/.test(c)) return "tien";
  if (!/\d/.test(c) && TIEN_CHU.test(c) && /dong$/.test(c)) return "bang_chu";
  if (NGAY_SO.test(c) || NGAY_CHU.test(c)) return "ngay";
  return null;
}

function ngayCoThat(d: number, m: number, y: number): boolean {
  const t = new Date(Date.UTC(y, m - 1, d));
  return y >= 1900 && y <= 2100 && t.getUTCMonth() === m - 1 && t.getUTCDate() === d;
}

const DON_VI: Record<string, number> = { khong: 0, mot: 1, hai: 2, ba: 3, bon: 4, tu: 4, nam: 5, lam: 5, sau: 6, bay: 7, tam: 8, chin: 9 };

/** "Một trăm bốn mươi bảy triệu một trăm nghìn đồng" → 147100000; có từ lạ hoặc sai thứ tự → null. */
export function docTienChu(s: string): number | null {
  const w = tran(s).replace(/[.,;:"'()]/g, " ").replace(/\bdong\b.*$/, "").split(/\s+/).filter((x) => x && !["chan", "va"].includes(x));
  if (!w.length) return null;
  let tong = 0, truoc = Infinity, i = 0;
  while (i < w.length) {                                       // từng nhóm: [0–999] + tỷ/triệu/nghìn
    let n = 0, co = false;
    if (w[i] in DON_VI && w[i + 1] === "tram") { n = DON_VI[w[i]] * 100; i += 2; co = true; }
    if (w[i] === "linh" || w[i] === "le") { if (!(w[i + 1] in DON_VI)) return null; n += DON_VI[w[i + 1]]; i += 2; co = true; }
    else if (w[i] in DON_VI && w[i + 1] === "muoi") { n += DON_VI[w[i]] * 10; i += 2; co = true; if (w[i] in DON_VI) n += DON_VI[w[i++]]; }
    else if (w[i] === "muoi") { n += 10; i++; co = true; if (w[i] in DON_VI) n += DON_VI[w[i++]]; }
    else if (w[i] in DON_VI) { if (co) return null; n = DON_VI[w[i++]]; co = true; }
    if (!co) return null;
    const hang = i >= w.length ? 1 : ({ ty: 1e9, ti: 1e9, trieu: 1e6, nghin: 1e3, ngan: 1e3 } as Record<string, number>)[w[i++]];
    if (!hang || hang >= truoc) return null;
    truoc = hang; tong += n * hang;
  }
  return tong;
}

/** Số tiền viết bằng chữ số → số; nhóm nghìn không đều hoặc có chữ lạ → null. */
export function docTienSo(s: string): number | null {
  const m = /^\D{0,3}?(\d{1,3}(?:([.,\s])\d{3})(?:\s?[.,\s]\s?\d{3})*|\d+)\s*(?:dong|d|vnd)?(?:\s*\/?\s*(?:thang|nam|ngay))?\W*$/.exec(tran(s).replace(/\s*([.,])\s*/g, "$1"));
  return m ? Number(chuSo(m[1])) : null;
}

function soKiemTraMst(d: string): boolean {
  const he = [31, 29, 23, 19, 17, 13, 7, 5, 3];
  return 10 - (he.reduce((t, h, i) => t + h * Number(d[i]), 0) % 11) === Number(d[9]);
}

const tienVN = (n: number) => String(n).replace(/\B(?=(\d{3})+$)/g, ".");

function kiemMot(x: MucKiem, loai: LoaiO | null): string | null {
  const c = tran(x.chu), d = chuSo(x.chu), chuLa = /[a-z]/.test(c);
  switch (loai) {
    case "cccd":
      if (chuLa) return "Số căn cước chỉ có chữ số.";
      return d.length === 12 ? null : `Số căn cước có 12 chữ số, ở đây có ${d.length}.`;
    case "mst":
      if (chuLa) return "Mã số thuế chỉ có chữ số.";
      if (![10, 12, 13].includes(d.length)) return `Mã số thuế có 10 hoặc 13 chữ số, ở đây có ${d.length}.`;
      return d.length === 12 || soKiemTraMst(d) ? null : "Mã số thuế không khớp chữ số kiểm tra.";
    case "dien_thoai":
      if (chuLa) return "Số điện thoại chỉ có chữ số.";
      return /^(?:0\d{9}|02\d{9}|84\d{9,10})$/.test(d) ? null : `Số điện thoại thường có 10 chữ số, bắt đầu bằng 0; ở đây có ${d.length}.`;
    case "ngay": {
      const m = NGAY_CHU.exec(c) ?? NGAY_SO.exec(c);
      if (!m) return "Chưa đủ ngày, tháng, năm.";
      const y = Number(m[3]) + (m[3].length === 2 ? 2000 : 0);
      if (!ngayCoThat(Number(m[1]), Number(m[2]), y)) return "Đây không phải một ngày có thật.";
      return /sinh ngay/.test(tran(x.nhan)) && y > new Date().getFullYear() ? "Ngày sinh ở tương lai." : null;
    }
    case "ngay_trong_thang": {
      const n = /^\D*(\d{1,2})\D*$/.exec(c);
      return n && Number(n[1]) >= 1 && Number(n[1]) <= 31 ? null : "Ô này là một ngày trong tháng, từ 1 đến 31.";
    }
    case "phan_tram": {
      if (!/%/.test(c)) return "Ô này là phần trăm nhưng chưa có dấu %.";
      const m = /^\D*(\d{1,3}(?:[.,]\d{1,3})?)\s*%/.exec(c);
      if (!m) return "Không đọc ra số phần trăm.";
      const n = Number(m[1].replace(",", ".")), nh = tran(x.nhan);
      if (n > 100) return "Phần trăm lớn hơn 100.";
      if (/gtgt/.test(nh) && ![0, 5, 8, 10].includes(n)) return "Thuế GTGT thường là 0%, 5%, 8% hoặc 10%.";
      return /moi ngay/.test(nh) && n > 1 ? "Mức mỗi ngày trên 1% là rất cao." : null;
    }
    case "tien":
      return docTienSo(x.chu) === null ? "Không đọc ra số tiền, xem lại dấu chấm ngăn hàng nghìn." : null;
    case "bang_chu":
      return docTienChu(x.chu) === null ? "Không đọc ra số tiền từ phần bằng chữ." : null;
    default:
      return /^[\d\s.]+$/.test(x.chu.trim()) && d.length >= 9 && ![10, 12, 13].includes(d.length)
        ? `Có ${d.length} chữ số: không khớp số căn cước (12), mã số thuế (10 hoặc 13) hay điện thoại (10).` : null;
  }
}

/** Cảnh báo cho từng ô, theo thứ tự các chỗ trên giấy. null: không có gì đáng ngờ. Ô trống không xét. */
export function kiemTraCheo(ds: MucKiem[]): (string | null)[] {
  const loai = ds.map((x) => (x.chu.trim() ? loaiO(x) : null));
  const ra = ds.map((x, i) => (x.chu.trim() ? kiemMot(x, loai[i]) : null));
  ds.forEach((x, j) => {                                       // tiền bằng số với phần bằng chữ ngay sau nó
    if (loai[j] !== "bang_chu") return;
    const i = [j - 1, j - 2].find((k) => k >= 0 && loai[k] === "tien");
    if (i === undefined) return;
    const a = docTienSo(ds[i].chu), b = docTienChu(x.chu);
    if (a !== null && b !== null && a !== b) ra[i] = ra[j] = `Số tiền bằng số (${tienVN(a)}) và bằng chữ (${tienVN(b)}) không khớp.`;
  });
  return ra;
}
