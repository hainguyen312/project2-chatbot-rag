import { describe, expect, it } from "vitest";
import {
  afterTypeChoice, cardText, expired, intakeIds, pendingIntake, supported, thongBaoChuaHoTro, toCard,
  type IntakeCard, type IntakeResponse,
} from "../src/lib/review-intake";

const ID = "a".repeat(32);
const CAC_LOAI = [
  { ma: "vay", ten: "Hợp đồng vay", ho_tro: true },
  { ma: "thue_nha", ten: "Hợp đồng thuê nhà", ho_tro: true },
  { ma: "khac", ten: "Loại khác", ho_tro: false },
];
const resp = (over: Partial<IntakeResponse> = {}): IntakeResponse => ({
  intake_id: ID, hanh_dong: "de_nghi", ket_qua: "hop_dong",
  loai_hop_dong: { ma: "vay", ten: "Hợp đồng vay", do_tin_cay: "cao", nguon: "tieu_de", ten_goi_y: null, ho_tro: true },
  cac_loai: CAC_LOAI, het_han_sau_giay: 1800, anh_xa: { "[CA_NHAN_1]": "Đỗ Văn Khoa" }, ...over,
});

describe("thẻ tài liệu trong chat (bước 4d)", () => {
  it("không tạo thẻ cho chữ ngắn hay mã lạ", () => {
    expect(toCard(resp({ hanh_dong: "tin_nhan", intake_id: null }), "", 0)).toBeNull();
    expect(toCard(resp({ intake_id: "../x" }), "", 0)).toBeNull();
  });

  it("thẻ không giữ bảng ánh xạ, chỉ mã tài liệu và câu hỏi đã che", () => {
    const c = toCard(resp(), "Điều 5 với [CA_NHAN_1]?", 1000)!;
    expect(c.intake_id).toBe(ID);
    expect(c.het_han_luc).toBe(1000 + 1800 * 1000);
    expect(JSON.stringify(c)).not.toContain("Đỗ Văn Khoa");
    expect(expired(c, c.het_han_luc - 1)).toBe(false);
    expect(expired(c, c.het_han_luc)).toBe(true);
  });

  it("chữ của thẻ theo hành động", () => {
    expect(cardText(toCard(resp(), "", 0)!)).toBe("Đây có vẻ là Hợp đồng vay. Rà soát hợp đồng này?");
    expect(cardText(toCard(resp({ hanh_dong: "xac_nhan_loai" }), "", 0)!)).toContain("chưa chắc");
    const hd = toCard(resp({ hanh_dong: "hoi_dap", ket_qua: "khong_phai", loai_hop_dong: null }), "", 0)!;
    expect(cardText(hd)).toContain("không phải hợp đồng");
    expect(cardText({ ...hd, cho_cau_hoi: true })).toContain("Bạn muốn hỏi gì");
  });

  it("câu báo chưa hỗ trợ giống backend", () => {
    expect(thongBaoChuaHoTro("Hợp đồng gia công")).toBe(
      "Hệ thống chưa hỗ trợ rà soát hợp đồng gia công. Chúng tôi sẽ hỗ trợ loại hợp đồng này trong các bản cập nhật sắp tới.");
    expect(thongBaoChuaHoTro("")).toContain("rà soát loại hợp đồng này.");
  });

  it("chọn loại chưa hỗ trợ → thẻ chuyển sang báo chưa hỗ trợ, không rà soát", () => {
    const c = toCard(resp({ hanh_dong: "xac_nhan_loai" }), "", 0)!;
    expect(afterTypeChoice(c, "thue_nha", "")).toBe("ra_soat");
    const next = afterTypeChoice(c, "khac", "Hợp đồng gia công") as IntakeCard;
    expect(next.hanh_dong).toBe("chua_ho_tro");
    expect(next.chon).toBeNull();
    expect(cardText(next)).toContain("hợp đồng gia công");
    expect(supported(c, "khac")).toBe(false);
    expect(supported(c, "ma_la")).toBe(true);
  });

  it("chỉ lượt ngay sau thẻ đang chờ câu hỏi mới kèm tài liệu", () => {
    const card = { ...toCard(resp({ hanh_dong: "hoi_dap" }), "", 0)!, cho_cau_hoi: true };
    const msgs = [{ kind: undefined }, { kind: "intake", intake: card }];
    expect(pendingIntake(msgs, 1)).toBe(ID);
    expect(pendingIntake(msgs, card.het_han_luc)).toBeNull();               // hết hạn
    expect(pendingIntake([...msgs, { kind: undefined }], 1)).toBeNull();    // đã có lượt sau
    expect(pendingIntake([{ kind: "intake", intake: { ...card, cho_cau_hoi: false } }], 1)).toBeNull();
    expect(intakeIds(msgs)).toEqual([ID]);
  });
});
