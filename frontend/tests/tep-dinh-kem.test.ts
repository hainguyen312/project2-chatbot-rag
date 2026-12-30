import { describe, expect, it } from "vitest";
import { coYSua, yVoiTep } from "@/lib/tep-dinh-kem";

describe("ý với file kẹp ở ô chat", () => {
  it.each(["sửa giúp tôi", "Sửa nội dung", "chỉnh lại thông tin", "đổi số tiền thành 60 triệu", "cập nhật hợp đồng", "mình muốn sửa file này", "chỉnh sửa hợp đồng này", "thay đổi thông tin bên thuê",
    "sửa giúp tôi được không?", "SỬA FILE", "sửa tên bên mua", "cần cập nhật địa chỉ", "sửa hợp đồng", "đổi ngày giao nhà"])("sửa: %s", (c) => expect(yVoiTep(c)).toBe("sua"));
  it.each(["rà soát giúp tôi", "Rà soát hợp đồng này", "kiểm tra hợp đồng này giúp mình", "kiểm tra giúp tôi hợp đồng", "hợp đồng có bất lợi gì không", "có rủi ro gì không?", "điều này có trái luật không", "soát giúp em với"])("rà soát: %s", (c) => expect(yVoiTep(c)).toBe("ra_soat"));
  it.each(["tôi cần sửa lại hợp đồng này", "sửa giúp tôi", "sửa và rà soát", "rà soát và sửa", "rà soát rồi sửa giúp tôi", "đừng rà soát, chỉ sửa thôi", "rà soát hợp đồng, sau đó chỉnh lại giá", "có bất lợi gì không, sửa giúp tôi",
    "Rà soát, sửa giúp mình", "kiểm tra hợp đồng này rồi sửa giúp em"])("có nhờ sửa: %s", (c) => expect(coYSua(c)).toBe(true));
  it.each(["", "rà soát giúp tôi", "rà soát điều khoản thay đổi giá thuê", "rà soát hợp đồng sửa đổi bổ sung", "kiểm tra hợp đồng sửa đổi này", "rà soát xem có cần sửa gì không", "rà soát thôi, đừng sửa", "điều 5 nghĩa là gì",
    "chủ nhà tự ý sửa giá, có trái luật không", "hợp đồng này có cần sửa chỗ nào không"])("không nhờ sửa: %s", (c) => expect(coYSua(c)).toBe(false));
  it.each(["", "   ", "rà soát rồi sửa giúp tôi", "đừng rà soát, chỉ sửa thôi", "không cần rà soát", "rà soát thôi, đừng sửa", "đừng sửa gì", "không muốn đổi nội dung", "chưa cần chỉnh", "điều 5 nghĩa là gì", "file này là gì",
    "hợp đồng này có cần sửa chỗ nào không", "có được đổi chủ nhà không?", "bên thuê đổi ý thì sao", "chủ nhà tự ý sửa giá", "hai bên trao đổi rồi", "tóm tắt giúp tôi", "tiền sửa nhà ai trả", "xem giúp tôi"])("không rõ: %s", (c) => expect(yVoiTep(c)).toBe("khong_ro"));
});
