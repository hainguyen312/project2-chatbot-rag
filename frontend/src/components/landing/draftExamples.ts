import type { GiaTri, MauVanBan } from "@/lib/draft-form";
import { congThang } from "@/lib/draft-form";
// Các bản JSON được kiểm thử đối chiếu với khai báo của API soạn thảo.
import rent from "../../../tests/fixtures/draft-thue-nha.json";
import loan from "../../../tests/fixtures/draft-vay.json";
import debt from "../../../tests/fixtures/draft-xac-nhan-no.json";

export const examples = [
  { title: "Hợp đồng thuê nhà", prompt: "Soạn hợp đồng thuê nhà 6 triệu mỗi tháng, thuê 12 tháng.", template: rent },
  { title: "Hợp đồng vay tiền", prompt: "Soạn hợp đồng vay 50 triệu trong 6 tháng, không lãi.", template: loan },
  { title: "Giấy xác nhận nợ", prompt: "Soạn giấy xác nhận nợ 20 triệu, trả sau 3 tháng.", template: debt },
];

export function readExample(text: string) {
  const line = text.toLowerCase().normalize("NFC");
  const index = /xác nhận nợ/.test(line) ? 2 : /thuê nhà/.test(line) ? 0 : /vay/.test(line) ? 1 : -1;
  const amounts = [...line.matchAll(/(\d+(?:[.,]\d+)?)\s*triệu/g)];
  const money = Math.round(Number(amounts[0]?.[1].replace(",", ".")) * 1e6);
  const months = Number(line.match(/(\d+)\s*tháng/)?.[1]);
  if (index < 0 || amounts.length !== 1 || !money || money >= 1e12 || !months || months > 120 || /%|có lãi/.test(line)) return null;
  return { index, money: String(money), months: String(months), text };
}

export type Request = NonNullable<ReturnType<typeof readExample>>;
export type Fields = Pick<Request, "money" | "months"> & { first: string; second: string; place: string; date: string };

export function buildExample(index: number, fields: Fields) {
  const { first, second, place, date, money, months } = fields;
  const template = examples[index].template as unknown as MauVanBan;
  const names = index === 0 ? ["cho_thue", "thue"] : ["cho_vay", "vay"];
  const values: GiaTri = { noi_ky: place, ngay_ky: date, ngay_giao: date, thoi_han_thang: months, hinh_thuc_giao: "tien_mat" };
  for (const [i, key] of names.entries()) {
    values[key + "_ho_ten"] = i ? second : first;
    values[key + "_nam_sinh"] = i ? "1995" : "1987";
    values[key + "_dia_chi"] = i ? "Số 8 phố Ví Dụ, Hà Nội" : "Số 12 phố Ví Dụ, Hà Nội";
  }
  if (index === 0) {
    Object.assign(values, {
      loai_nha: "can_ho", dia_chi_nha: "Căn hộ 302, số 12 phố Ví Dụ, Hà Nội", dac_diem: "60 m², hai phòng ngủ",
      gia_thue: money, ky_tra: "hang_thang", ngay_tra: "5", tang_gia: "giu_nguyen",
      co_coc: "co", tien_coc: money, so_ngay_tra_coc: "7", dien_nuoc: "hoa_don", bao_truoc: "ngay_30", tra_nha_som: "bao_truoc",
    });
  } else {
    Object.assign(values, {
      so_tien: money, cach_tra: "mot_lan", co_lai: "khong", lai_cham_tra: "khong_tinh",
      tra_truoc_han: "theo_luat", thoi_han_kieu: "theo_thang",
    });
    if (index === 2) Object.assign(values, {
      goc_ban_dau: money, ngay_nhan_tien: congThang(date, -1), giay_cu: "khong",
      tinh_trang: "khong_hen", lai_cu: "khong", han_tra: congThang(date, Number(months)),
    });
  }
  return { template, values };
}
