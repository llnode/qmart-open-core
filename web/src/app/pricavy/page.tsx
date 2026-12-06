import type { Metadata } from "next";
import PrivacyPolicyView from "@/components/PrivacyPolicyView";

export const metadata: Metadata = {
  title: "隐私政策 · Qmart",
  description:
    "Qmart 原生鸿蒙应用商店（com.cex.qmart）与网页端（mart.qabc.net）隐私政策：数据最小化、本机优先签名、权限说明与用户权利。",
  alternates: {
    canonical: "/privacy",
  },
};

export default function PricavyPolicyAliasPage() {
  return <PrivacyPolicyView />;
}
