/**
 * Cờ tính năng của frontend. Biến NEXT_PUBLIC_* được thay vào lúc build (`next build`), nên đổi giá trị phải build
 * lại image: production truyền qua build args trong docker-compose.prod.yml, giá trị đặt ở .env.prod.
 */

/** Văn phòng luật 3D (/office). Mặc định bật như trước khi có cờ; đặt "0" để tắt (ẩn nút, /office trả 404). */
export const OFFICE_3D = process.env.NEXT_PUBLIC_OFFICE_3D !== "0";
