import type { Metadata } from "next";
import { Landing } from "@/components/landing/Landing";

export const metadata: Metadata = {
  title: "VNLaw — Hỏi luật bằng lời của bạn, nhận câu trả lời có căn cứ",
  description: "Trợ lý pháp luật Việt Nam: hỏi đáp, phân tích tình huống và rà soát hợp đồng, mỗi câu trả lời dẫn điều luật cụ thể.",
};

export default function Home() {
  return <Landing />;
}
