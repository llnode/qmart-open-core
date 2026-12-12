/**
 * `/terms` route in Qmart Open Core.
 * Always renders the global Open Core Terms of Service (`edition="open_core"`) with canonical URL `/open-core/terms`.
 */
import type { Metadata } from "next";
import LegalDocumentsView from "@/components/LegalDocumentsView";

export const metadata: Metadata = {
  title: "使用条款 · Qmart Open Core",
  description:
    "Qmart Open Core（org.qmart.opencore）全球合规版使用条款：Apache-2.0 开源协议、基于 IP 区域的 AppGallery/AppTest 官方跳转与 OpenHarmony/Oniro 官方开源发行版。",
  alternates: { canonical: "/open-core/terms" },
};

export default function TermsOfServicePage() {
  return <LegalDocumentsView edition="open_core" docType="terms" />;
}
