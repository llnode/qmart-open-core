import type { Metadata } from "next";
import LegalDocumentsView from "@/components/LegalDocumentsView";

export const metadata: Metadata = {
  title: "使用条款 · Qmart",
  description:
    "Qmart（com.cex.qmart）使用条款：明确不向中国大陆用户提供服务、开源目录与个人开发工具边界、DMCA/DSA 下架通道与责任限制。",
  alternates: { canonical: "/terms" },
};

export default function QmartTermsPage() {
  return <LegalDocumentsView edition="qmart" docType="terms" />;
}
