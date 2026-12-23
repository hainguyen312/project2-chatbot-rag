import type { Metadata } from "next";

export const metadata: Metadata = { title: "Văn bản của tôi — VNLaw" };

export default function DocumentsLayout({ children }: { children: React.ReactNode }) {
  return children;
}
