import { notFound } from "next/navigation";

import { OFFICE_3D } from "@/lib/flags";

/** Tắt cờ NEXT_PUBLIC_OFFICE_3D thì /office trả 404, không tải bundle 3D. */
export default function OfficeLayout({ children }: { children: React.ReactNode }) {
  if (!OFFICE_3D) notFound();
  return children;
}
