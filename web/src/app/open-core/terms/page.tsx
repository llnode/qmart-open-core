import type { Metadata } from "next";
import LegalDocumentsView from "@/components/LegalDocumentsView";

export const metadata: Metadata = {
  title: "使用条款 · Qmart Open Core",
  description:
    "Qmart Open Core（org.qmart.opencore）全球合规版使用条款：Apache-2.0 开源治理、零签名侧载代码、基于 IP 区域的 AppGallery/AppTest 官方跳转与 OpenHarmony/Oniro 原生安装。",
  alternates: { canonical: "/open-core/terms" },
};

export default function OpenCoreTermsPage() {
  return <LegalDocumentsView edition="open_core" docType="terms" />;
}
