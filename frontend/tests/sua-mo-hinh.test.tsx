// @vitest-environment jsdom
/** Mô hình cho câu chưa hiểu (07-sua-bang-loi.md mục 10): cái gì được gửi, kết quả nào bị bỏ, khi nào không gọi. Mô hình ở đây là giả. */
import { act, fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { docCau } from "./cau-sua";
import { MAU, V_MAU, bam, dangHoi, dongMay, dungCanh, dungMay, guiCau, luong, may, moChat, oChat } from "./may-chat";
import { docBan } from "@/lib/draft-form";
import { CHO_MO_HINH_MS, docKetQua, hopVoi, thayGiaTri } from "@/lib/sua-mo-hinh";

vi.hoisted(() => { process.env.NEXT_PUBLIC_DRAFTING = "1"; });
const user = { uid: "u1" }, lay = async () => "tok";
vi.mock("react", async (goc) => ({ ...(await goc<typeof import("react")>()), ViewTransition: ({ children }: { children: React.ReactNode }) => children }));
vi.mock("@/hooks/useAuth", () => ({ useAuth: () => ({ user, loading: false, configured: true, getIdToken: lay, signOut: async () => {} }) }));
vi.mock("@/components/auth/AuthButton", () => ({ AuthButton: () => null }));
vi.mock("@/components/motion/LottiePlayer", () => ({ LottiePlayer: () => null, preloadLottie: () => {} }));
vi.mock("@/components/motion/Mascot", () => ({ Mascot: () => null }));

const nc = { mau: MAU.vay, vai_tro: "ben_cho_vay", coBang: false }, V = V_MAU.vay;
const sua = (...doi: object[]) => ({ viec: "sua", doi });
const d = (o: string, gia_tri: string | null, cach = "dat", trich = "lãi") => ({ o, gia_tri, cach, trich });
const goiMH = () => may.goi.filter((g) => g.url === "/api/drafting/edit");
const bang = () => screen.queryByRole("group", { name: "Sửa bằng lời" });

beforeEach(dungMay);
afterEach(dongMay);

describe("câu gửi đi", () => {
  it("mọi câu dev: không còn chữ số, không có tên hay giá trị nào đang ở trên thẻ", () => {
    let n = 0;
    for (const c of docCau()) {
      const loai = c.the === undefined ? "vay" : c.the;
      if (!loai) continue;
      const cn = thayGiaTri(c.cau, { ...nc, mau: MAU[loai] }, V_MAU[loai]);
      if (!cn) continue;
      n++;
      expect(cn.cau.replace(/\[[A-Z_]+_\d+\]/g, ""), c.cau).not.toMatch(/\d/);
      for (const x of ["Ngô Gia Huy", "Phan Quốc Toản", "Hải Châu"]) expect(cn.cau, c.cau).not.toContain(x);
    }
    expect(n).toBeGreaterThan(100);
  });
  it("câu có thông tin nhận dạng, câu hỏi luật, kể chuyện, dấu hiệu gian: không gửi", () => {
    for (const c of ["đổi lãi thành 10%, căn cước 048099001234", "lãi 2%/tháng có vượt mức luật cho phép không?", "hồi trước tôi cho vay 30 triệu lãi 2% một tháng mà không giấy tờ gì", "đổi ngày vay lùi về năm ngoái cho hợp thức"])
      expect(thayGiaTri(c, nc, V), c).toBeNull();
  });
});

describe("kết quả trả về", () => {
  const cn = () => thayGiaTri("đổi lãi còn 8% một năm nha", nc, V)!;
  it("đúng nhãn đúng ô thì ra giá trị của người dùng", () => {
    expect(cn().cau).toContain("[PHAN_TRAM_1]");
    expect(docKetQua(sua(d("lai_suat", "[PHAN_TRAM_1]")), cn(), nc, V)).toMatchObject({ kieu: "sua", doi: [{ id: "lai_suat", v: "8" }] });
  });
  it.each([
    ["ô lạ", sua(d("phat", "[PHAN_TRAM_1]"))], ["ô nhận dạng", sua(d("vay_ho_ten", "[PHAN_TRAM_1]"))], ["nhãn lạ", sua(d("lai_suat", "[PHAN_TRAM_9]"))], ["giá trị tự nghĩ ra", sua(d("lai_suat", "10"))],
    ["sai kiểu", sua(d("so_tien", "[PHAN_TRAM_1]"))], ["lựa chọn lạ", sua(d("co_lai", "co_the"))], ["dùng một nhãn hai lần", sua(d("lai_suat", "[PHAN_TRAM_1]"), d("lai_suat", "[PHAN_TRAM_1]"))],
    ["một ô đúng, một ô lạ", sua(d("lai_suat", "[PHAN_TRAM_1]"), d("phat", "[PHAN_TRAM_1]"))], ["không có căn cứ trong câu", sua(d("lai_suat", "[PHAN_TRAM_1]", "dat", "giảm tiền"))], ["không tính lãi mà câu vẫn nêu mức lãi", sua(d("co_lai", "khong"))], ["rỗng", sua()], ["không phải đối tượng", "đổi rồi"], ["null", null],
  ])("%s: bỏ cả kết quả", (_, k) => { expect(docKetQua(k, cn(), nc, V)).toBeNull(); });
  it("lựa chọn: phủ định phải có trong câu, và không dựa trên cụm bị phủ định", () => {
    const doc = (cau: string, x: object) => docKetQua(sua(x), thayGiaTri(cau, nc, V)!, nc, V);
    expect(doc("giảm lãi xuống chút", d("co_lai", "khong"))).toBeNull();
    expect(doc("lãi trả hàng tháng, đừng gộp cuối kỳ", d("cach_tra", "mot_lan", "dat", "đừng gộp cuối kỳ"))).toBeNull();
    expect(doc("chỗ lãi ấy mình không lấy nữa", d("co_lai", "khong"))).toMatchObject({ kieu: "sua", doi: [{ id: "co_lai", v: "khong" }] });
  });
  it("mô hình bỏ qua một vế có ý sửa thì bỏ cả kết quả; 'một lần' không bị coi là số", () => {
    const x = thayGiaTri("mục đích vay là mở quán cà phê, số tiền 120 triệu", nc, V)!;
    expect(docKetQua(sua(d("so_tien", "[TIEN_1]", "dat", "số tiền [TIEN_1]")), x, nc, V)).toBeNull();
    const y = thayGiaTri("hẹn tới 31/05/2027 trả hết một lần", { ...nc, mau: MAU.xac_nhan_no }, V_MAU.xac_nhan_no)!;
    expect(docKetQua(sua(d("han_tra", "[NGAY_1]", "dat", "hẹn tới [NGAY_1]")), y, { ...nc, mau: MAU.xac_nhan_no }, V_MAU.xac_nhan_no)).toBeNull();
    expect(thayGiaTri("đổi thành trả một lần", nc, V)!.cau).toBe("đổi thành trả một lần");
  });
  it("trái với phần code đã hiểu thì không dùng", () => {
    const code = { kieu: "sua" as const, doi: [{ id: "lai_suat", v: "8", ky: "nam" }], luat: null, sot: ["x"] };
    expect(hopVoi(code as never, { kieu: "sua", doi: [{ id: "so_tien", v: "1" }], luat: null, sot: [] } as never)).toBe(false);
  });
});

describe("trên trang chat", () => {
  // Câu code không hiểu được; mô hình giả trả lời
  const LA = "lãi mềm lại xíu nha";      // không có từ phủ định nên mô hình giả trả ô khác
  const DOI = d("cach_tra", "hang_thang", "dat", "mềm lại");
  const mo = async () => { const id = await dungCanh({}); await moChat(); await waitFor(() => expect(document.querySelector("[data-truong]")).toBeTruthy()); return id; };
  it("cờ tắt: không gọi, câu được giữ lại, không ra /api/stream", async () => {
    await mo();
    await guiCau(LA);
    expect(goiMH()).toEqual([]);
    expect(luong()).toEqual([]);
    expect(document.body.textContent).toContain("chưa rõ bạn muốn đổi ô nào");
  });
  it("request chỉ có mã mẫu và câu đã thay nhãn; phải bấm Đồng ý mới đổi", async () => {
    let than: Record<string, unknown> = {};
    may.moHinh = async (t) => { than = t; return sua(DOI); };
    const id = await mo();
    await guiCau(LA);
    await waitFor(() => expect(goiMH()).toHaveLength(1));
    expect(Object.keys(than).sort()).toEqual(["cau", "loai"]);
    for (const x of ["50.000.000", "Ngô Gia Huy", "Phan Quốc Toản", "chuyen_khoan"]) expect(goiMH()[0].toan).not.toContain(x);
    await waitFor(() => expect(bang()).toBeTruthy());
    expect(docBan("u1", id)!.v.cach_tra).toBe("mot_lan");
    await bam("Đồng ý");
    expect(docBan("u1", id)!.v.cach_tra).toBe("hang_thang");
    expect(luong()).toEqual([]);
  });
  it("mô hình lỗi hoặc trả ô lạ: nói chưa hiểu, thẻ giữ nguyên", async () => {
    for (const tra of [null, sua(d("phat", null, "chua_noi"))]) {
      may.moHinh = async () => tra;
      const id = await mo(), v = JSON.stringify(docBan("u1", id)!.v);
      await guiCau(LA);
      await waitFor(() => expect(document.body.textContent).toContain("chưa rõ bạn muốn đổi ô nào"));
      expect(JSON.stringify(docBan("u1", id)!.v)).toBe(v);
      expect(luong()).toEqual([]);
      await dongMay(); dungMay();
    }
  });
  describe("câu không có dấu hiệu sửa nào", () => {
    const VONG = "cho bên kia dễ thở hơn xíu nha";
    it("mô hình thấy yêu cầu sửa: ra bảng, chưa gửi đi", async () => {
      may.moHinh = async () => sua(d("cach_tra", "hang_thang", "dat", "dễ thở hơn"));
      const id = await mo();
      await guiCau(VONG);
      await waitFor(() => expect(bang()).toBeTruthy());
      expect(docBan("u1", id)!.v.cach_tra).toBe("mot_lan");
      expect(luong()).toEqual([]);
    });
    it.each([["không phải yêu cầu sửa", { viec: "khong", doi: [] }], ["ngoài các ô", { viec: "ngoai_o", doi: [] }], ["không dùng được", { viec: null, doi: [] }], ["lỗi", null]])("mô hình trả %s: đi như chat thường", async (_, tra) => {
      may.moHinh = async () => tra;
      await mo();
      await guiCau(VONG);
      await waitFor(() => expect(luong()).toHaveLength(1));
      expect(goiMH()).toHaveLength(1);
      expect(bang()).toBeNull();
    });
    it("cờ tắt: đi như chat thường, không gọi", async () => {
      await mo();
      await guiCau(VONG);
      await waitFor(() => expect(luong()).toHaveLength(1));
      expect(goiMH()).toEqual([]);
    });
  });
  it("câu hỏi luật, kể chuyện, cảm ơn: đi thẳng vào chat, không hỏi mô hình", async () => {
    may.moHinh = async () => sua(d("co_lai", "khong"));
    await mo();
    const cau = ["vay không có giấy tờ thì đòi thế nào?", "hồi trước tôi cho người quen vay mà không giấy tờ gì", "cảm ơn bạn nhiều nha", "ok được rồi bạn"];
    for (const c of cau) await guiCau(c);
    await waitFor(() => expect(luong()).toHaveLength(cau.length));
    expect(goiMH()).toEqual([]);
  });
  it("câu bị giữ lại: có nút gửi như câu hỏi ngay tại đó, bấm là gửi nguyên câu", async () => {
    await mo();
    await guiCau(LA);
    expect(luong()).toEqual([]);
    await bam("Gửi như câu hỏi");
    await waitFor(() => expect(luong()).toHaveLength(1));
    expect(JSON.stringify(luong()[0].body)).toContain(LA);
  });
  it("quá 3 giây: thôi chờ, nói chưa hiểu", async () => {
    may.moHinh = () => new Promise(() => {});
    await mo();
    const t = Date.now();
    fireEvent.change(oChat(), { target: { value: LA } });
    await act(async () => { fireEvent.submit(oChat().closest("form")!); });
    await waitFor(() => expect(document.body.textContent).toContain("chưa rõ bạn muốn đổi ô nào"), { timeout: 5000 });
    expect(Date.now() - t).toBeGreaterThanOrEqual(CHO_MO_HINH_MS - 50);
    expect(luong()).toEqual([]);
  }, 10_000);
  it("có số căn cước thì dừng lại hỏi, không gọi mô hình", async () => {
    may.moHinh = async () => sua(d("co_lai", "khong"));
    await mo();
    await guiCau("lãi mềm lại xíu nha, căn cước 048099001234");
    expect(goiMH()).toEqual([]);
    expect(luong()).toEqual([]);
    expect(dangHoi() ?? bang()).toBeTruthy();
  });
});
