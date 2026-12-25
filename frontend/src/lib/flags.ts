/**
 * Cờ tính năng của frontend. Biến NEXT_PUBLIC_* được thay vào lúc build (`next build`), nên đổi giá trị phải build
 * lại image: production truyền qua build args trong docker-compose.prod.yml, giá trị đặt ở .env.prod.
 */

/** Văn phòng luật 3D (/office). Mặc định bật như trước khi có cờ; đặt "0" để tắt (ẩn nút, /office trả 404). */
export const OFFICE_3D = process.env.NEXT_PUBLIC_OFFICE_3D !== "0";

/**
 * Rà soát hợp đồng v2 (bước 4): /review gọi /review/prepare trước, người dùng xác nhận loại hợp đồng, chọn bên của
 * mình và ngày ký rồi mới phân tích; kết quả trả về đã che dữ liệu cá nhân, trình duyệt thay lại. Mặc định tắt; cần
 * DOC_REVIEW_V2=1 ở backend.
 */
export const REVIEW_V2 = process.env.NEXT_PUBLIC_REVIEW_V2 === "1";

/**
 * Nhận ảnh JPG/PNG ở /review (bước 4b): thêm .jpg/.png vào ô chọn file. Mặc định tắt; cần DOC_REVIEW_IMAGES=1 (và
 * DOC_REVIEW_HANDWRITING=1, DOC_REVIEW_V2=1) ở backend. Màn xác nhận vùng viết tay không cần cờ này: hiện khi backend
 * trả `vung_can_xac_nhan` (bản scan PDF).
 */
export const REVIEW_IMAGES = process.env.NEXT_PUBLIC_REVIEW_IMAGES === "1";

/** Hướng dẫn cho người lần đầu: khách gõ được câu hỏi rồi mới đăng nhập để gửi. Mặc định tắt. */
export const HUONG_DAN = process.env.NEXT_PUBLIC_HUONG_DAN === "1";
