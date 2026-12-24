// @vitest-environment jsdom
/** Bộ đọc yêu cầu sửa (docs/specs/drafting-v1/07-sua-bang-loi.md mục 8). Câu ở đây khác các câu trong cau_sua.yaml. */
import { describe, expect, it } from "vitest";
import { MAU, V_MAU } from "./may-chat";
import { doc, hieuLuc } from "@/lib/draft-form";
import { docSo, LUA_CHON, TEN_CHU, TEN_O, apDoi, thoiDoi, xetSua } from "@/lib/sua-loi";

const xet = (cau: string, loai = "vay", vai: string | null = "ben_cho_vay", coBang = false) => xetSua(cau, { mau: MAU[loai], vai_tro: vai, coBang });
/** Ô → giá trị chuẩn sau khi áp; ném lỗi nếu không ra bảng. */
function ra(cau: string, loai = "vay") {
  const k = xet(cau, loai);
  if (k.kieu !== "sua") return k.kieu === "hoi" ? `hoi ${k.gi}` : k.kieu;
  const v = apDoi(MAU[loai], V_MAU[loai], k.doi);
  return v && Object.fromEntries(k.doi.map((d) => [d.id, doc(MAU[loai].truong.find((t) => t.id === d.id)!, v)]));
}

describe("từ điển không lệch mẫu", () => {
  const mau = Object.values(MAU), co = (id: string) => mau.some((m) => m.truong.some((t) => t.id === id));
  it("mọi ô và lựa chọn nhắc tới đều có trong một mẫu", () => {
    for (const [, id, ma] of LUA_CHON) expect(mau.some((m) => m.truong.find((t) => t.id === id)?.lua_chon?.some((c) => c.ma === ma)), `${id}=${ma}`).toBe(true);
    for (const id of [...TEN_O.flatMap(([, ids]) => ids), ...TEN_CHU.map(([, id]) => id)]) expect(co(id), id).toBe(true);
  });
  it("mọi lựa chọn hay đổi của mẫu vay đều nói được", () => {
    for (const id of ["hinh_thuc_giao", "cach_tra", "co_lai", "tra_lai", "lai_cham_tra", "tra_truoc_han"])
      for (const c of MAU.vay.truong.find((t) => t.id === id)!.lua_chon!) expect(LUA_CHON.some(([, i, ma]) => i === id && ma === c.ma), `${id}=${c.ma}`).toBe(true);
  });
});

describe("đọc câu sửa", () => {
  it.each<[string, Record<string, string>]>([
    ["đổi thành 100tr, trả góp 10 tháng, lãi 9%/năm", { so_tien: "100000000", cach_tra: "hang_thang", thoi_han_thang: "10", lai_suat: "9" }],
    ["nâng lãi từ 12% lên 15%/năm", { lai_suat: "15" }],
    ["cho lãi 0,8 %/tháng đi bạn", { lai_suat: "9.6" }],
    ["đổi lãi thành 0%", { co_lai: "khong" }],
    ["thời hạn 1 năm 6 tháng", { thoi_han_thang: "18" }],
    ["đổi thành 2 tỷ rưỡi", { so_tien: "2500000000" }],
    ["số tiền 5.5 triệu", { so_tien: "5500000" }],
    ["giao tiền mặt chứ không chuyển khoản", { hinh_thuc_giao: "tien_mat" }],
    ["đổi hạn trả sang 1/1/2028", { ngay_tra: "2028-01-01" }],
    ["mục đích vay: đóng học phí cho con", { muc_dich: "đóng học phí cho con" }],
    ["đổi tên bên vay thành Lê Văn Tám", { vay_ho_ten: "Lê Văn Tám" }],
    ["số điện thoại của tôi là 0901234567", { cho_vay_dien_thoai: "0901234567" }],
  ])("%s", (cau, o) => expect(ra(cau)).toEqual(o));

  it("cùng một chữ, khác mẫu thì khác ô", () => {
    expect(ra("đổi số tiền vay thành 70 triệu", "xac_nhan_no")).toEqual({ goc_ban_dau: "70000000" });
    expect(ra("đổi thành 60 triệu", "xac_nhan_no")).toBe("chua_hieu");                // có ba ô tiền: không đoán
    expect(ra("đổi thời hạn thành 24 tháng", "xac_nhan_no")).toBe("chua_hieu");
  });

  it.each([["giảm số tiền 5 triệu", "gia_tri"], ["tăng thêm 10 triệu nữa", "gia_tri"], ["đổi lãi được không", "gia_tri"], ["đổi lãi thành 1%", "don_vi"],
    ["đổi căn cước thành 001099012345", "ben"], ["đổi số tiền 60 triệu hoặc 70 triệu", "hai_gia_tri"], ["đổi lãi 10%/năm, à không 11%/năm", "hai_gia_tri"]])("không tự đoán, hỏi lại: %s", (cau, gi) => expect(ra(cau)).toBe(`hoi ${gi}`));

  it.each(["lãi 12% có cao quá không", "nếu lãi 25% thì sao", "đổi lãi thành 25% có bị phạt không", "tôi đã trả 20 triệu rồi", "nó đã chuyển 20 triệu rồi", "tôi cho bạn vay 50 triệu lãi 10% năm ngoái", "hôm qua tôi trả lãi 2 triệu",
    "làm sao để đổi lãi", "50 triệu lãi 12% thì mỗi tháng trả bao nhiêu", "tôi chuyển khoản 20 triệu hôm qua", "soạn giúp tôi hợp đồng thuê nhà", "ok"])(
    "không phải yêu cầu sửa: %s", (cau) => expect(ra(cau)).toBe("khong"));

  // Agent không đổi được thẻ, nên câu có vẻ muốn sửa mà chưa hiểu thì giữ lại, không để đi như chat thường (07 mục 8)
  it.each(["đừng đổi lãi", "đừng bỏ lãi", "không đổi lãi", "giữ nguyên lãi 12%", "lãi suất tối đa là 20%/năm", "cho lãi mềm lại xíu nha", "bên kia chịu sáu chục rồi đó, ghi vô giùm"])(
    "có vẻ muốn sửa mà chưa hiểu thì giữ lại: %s", (cau) => expect(ra(cau)).toBe("chua_hieu"));

  it.each([["60 triệu", { so_tien: "60000000" }], ["đổi lãi thành mười phần trăm", { lai_suat: "10" }], ["lãi 5%", { lai_suat: "5" }], ["lãi một năm mười hai phần trăm", { lai_suat: "12" }],
    ["số tiền ba trăm sáu mươi lăm triệu", { so_tien: "365000000" }], ["tính lãi 10%", { lai_suat: "10" }], ["trả một lần sau 15 tháng", { cach_tra: "mot_lan", thoi_han_thang: "15" }]])("số bằng chữ, không có tên ô: %s", (cau, o) => expect(ra(cau)).toEqual(o));

  it.each([["lãi 4,9%", "don_vi"], ["lãi 2%", "don_vi"], ["đổi lãi thành bốn phần trăm", "don_vi"], ["số tiền hai ba chục triệu", "gia_tri"], ["số tiền trăm hai", "gia_tri"], ["số tiền vài chục triệu", "gia_tri"], ["đổi lãi thành 10", "gia_tri"]])(
    "đọc không chắc thì hỏi lại: %s", (cau, gi) => expect(ra(cau)).toBe(`hoi ${gi}`));

  it.each([["năm mươi lăm", 55], ["hai lăm", 25], ["ba trăm sáu mươi lăm", 365], ["một trăm linh năm", 105], ["trăm rưỡi", 150], ["mười hai rưỡi", 12.5], ["một phẩy năm", 1.5], ["6 chục", 60], ["sau muoi lam", 65],
    ["hai ba", NaN], ["trăm hai", NaN], ["năm mười", NaN], ["vài", NaN]])("đọc số %s", (chu, n) => expect(docSo(chu)).toEqual(n));

  it("ngoài các ô, giấu lãi, lùi ngày, hoàn tác", () => {
    for (const c of ["thêm điều khoản phạt 5 triệu nếu trả chậm", "bỏ điều 5", "thêm người làm chứng là ông Ba"]) expect(ra(c), c).toBe("ngoai_o");
    for (const c of ["ghi lãi 10% trong giấy nhưng thực tế thu 30%", "lùi ngày ký về tháng trước"]) expect(ra(c), c).toBe("tu_choi");
    for (const c of ["hoàn tác giúp mình", "quay lại bản trước"]) expect(ra(c), c).toBe("hoan_tac");
  });

  it("vừa sửa vừa hỏi: tách đúng câu hỏi", () => {
    expect(xet("sửa số tiền thành 60 triệu và cho hỏi lãi tối đa là bao nhiêu")).toMatchObject({ kieu: "sua", doi: [{ id: "so_tien" }], luat: "cho hỏi lãi tối đa là bao nhiêu" });
  });
  it("câu hỏi kèm thông tin nhận dạng thì để bộ chặn lo, không đưa vào phần hỏi luật", () => {
    expect(xet("đổi lãi thành 10%/năm, căn cước 001099012345 của bên vay có đúng không").kieu).toBe("khong");
  });
  it("chữ đồng ý chỉ được nhắc khi đang có bảng", () => {
    expect(xet("ok bạn").kieu).toBe("khong");
    for (const c of ["ok", "đồng ý", "ừ đổi đi"]) expect(xet(c, "vay", "ben_cho_vay", true).kieu, c).toBe("nhac_bam");
    expect(["thôi", "không đổi nữa", "thôi nhé"].every(thoiDoi) && !["không", "thôi"].some((c) => thoiDoi(`${c} trả thì sao`))).toBe(true);
  });
  it("chưa chọn vai trò thì \"của tôi\" vẫn phải hỏi", () => expect(xet("số căn cước của tôi là 001099012345", "vay", null)).toMatchObject({ kieu: "hoi", gi: "ben" }));
});

it("đặt lựa chọn đi kèm để ô được gọi hiện ra, không đè lên điều vừa nói", () => {
  const v = apDoi(MAU.vay, V_MAU.vay, [{ id: "ngay_tra", v: "01/01/2028" }])!;
  expect(v.thoi_han_kieu).toBe("den_ngay");
  expect(hieuLuc(MAU.vay, v).hien.map((t) => t.id)).toContain("ngay_tra");
  expect(apDoi(MAU.vay, V_MAU.vay, [{ id: "co_lai", v: "khong" }, { id: "lai_suat", v: "10", ky: "nam" }])).toBeNull();
  expect(V_MAU.vay.thoi_han_kieu).toBe("theo_thang");
});
