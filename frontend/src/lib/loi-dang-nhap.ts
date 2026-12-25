/** Lỗi của Firebase khi đăng nhập hoặc đăng ký → câu tiếng Việt cho người dùng. Không bao giờ trả nguyên câu tiếng Anh. */
const CAU: [ma: string[], cau: string][] = [
  [["auth/invalid-credential", "auth/wrong-password", "auth/user-not-found"], "Sai email hoặc mật khẩu."],
  [["auth/email-already-in-use"], "Email đã được dùng."],
  [["auth/weak-password"], "Mật khẩu quá yếu (cần ít nhất 6 ký tự)."],
  [["auth/popup-closed-by-user", "auth/cancelled-popup-request"], "Đã hủy đăng nhập."],
  [["auth/popup-blocked"], "Trình duyệt đang chặn cửa sổ đăng nhập Google. Bạn cho phép mở cửa sổ rồi thử lại, hoặc dùng email."],
  [["auth/network-request-failed"], "Không có kết nối mạng. Bạn kiểm tra mạng rồi thử lại nhé."],
  [["auth/too-many-requests"], "Bạn đã thử quá nhiều lần. Chờ vài phút rồi thử lại nhé."],
  [["auth/invalid-email"], "Email không hợp lệ. Bạn kiểm tra lại nhé."],
];

export function loiDangNhap(e: unknown): string {
  const ma = (e as { code?: unknown } | null)?.code;
  const chu = `${typeof ma === "string" ? ma : ""} ${e instanceof Error ? e.message : String(e)}`;
  return CAU.find(([ds]) => ds.some((m) => chu.includes(m)))?.[1] ?? "Chưa đăng nhập được, bạn thử lại nhé.";
}
