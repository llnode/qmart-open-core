import type { Metadata } from "next";
import LegalDocumentsView from "@/components/LegalDocumentsView";

export const metadata: Metadata = {
  title: "隐私政策 · Qmart",
  description:
    "Qmart（com.cex.qmart）隐私政策：明确不向中国大陆提供服务、7 天终端 IP 自动清理策略、应用内匿名统计开关、本机优先签名与 GDPR/CCPA 权利。",
  alternates: { canonical: "/privacy" },
};

export default function PrivacyPolicyPage() {
  return <LegalDocumentsView edition="qmart" docType="privacy" />;
}
