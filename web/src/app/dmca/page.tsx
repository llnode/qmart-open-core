import type { Metadata } from "next";
import DmcaTakedownView from "@/components/DmcaTakedownView";

export const metadata: Metadata = {
  title: "DMCA / 侵权与合规下架通道 · Qmart Open Core",
  description:
    "Qmart Open Core 官方 DMCA（17 U.S.C. § 512）、EU DSA 及知识产权投诉与快速下架通道。",
  alternates: { canonical: "/dmca" },
};

export default function DmcaPage() {
  return <DmcaTakedownView />;
}
