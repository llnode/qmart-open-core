import type { Metadata } from "next";
import LegalDocumentsView from "@/components/LegalDocumentsView";

export const metadata: Metadata = {
  title: "隐私政策 · Qmart Open Core",
  description:
    "Qmart Open Core（org.qmart.opencore）全球合规版隐私政策：覆盖 PIPL、GDPR 与 CCPA/CPRA，实时 IP 区域匹配不落盘、7 天遥测 IP 自动清理与匿名统计开关。",
  alternates: { canonical: "/open-core/privacy" },
};

export default function OpenCorePrivacyPage() {
  return <LegalDocumentsView edition="open_core" docType="privacy" />;
}
