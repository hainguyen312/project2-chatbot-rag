import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Docker: build ra .next/standalone (server.js + node_modules tối thiểu).
  output: "standalone",
  allowedDevOrigins: ["10.10.3.178"],
  // <ViewTransition> của React: ô hỏi ở landing "biến hình" thành ô nhập khi sang /chat (globals.css)
  experimental: { viewTransition: true },
};

export default nextConfig;
