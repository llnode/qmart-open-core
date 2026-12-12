/**
 * `/privacy` route in Qmart Open Core.
 * Always renders the global Open Core privacy policy (`edition="open_core"`) with canonical URL `/open-core/privacy`
 * so no visitor to an Open Core deployment ever encounters commercial China-excluded copy.
 */
import type { Metadata } from "next";
import LegalDocumentsView from "@/components/LegalDocumentsView";

export const metadata: Metadata = {
  title: "隐私政策 · Qmart Open Core",
  description:
    "Qmart Open Core（org.qmart.opencore）全球合规版隐私政策：覆盖 PIPL、GDPR 与 CCPA/CPRA，仅声明 2 项基础网络权限，实时 IP 区域匹配不落盘、7 天遥测 IP 自动清理与匿名统计开关。",
  alternates: { canonical: "/open-core/privacy" },
};

export default function PrivacyPolicyPage() {
  return <LegalDocumentsView edition="open_core" docType="privacy" />;
}
