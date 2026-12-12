/**
 * Root Next.js App Router layout for Qmart Open Core.
 *
 * Sets Open Core metadata (Apache-2.0 global catalog for OpenHarmony, Eclipse Oniro,
 * and commercial HarmonyOS official channels — zero sideloading), injects a synchronous
 * pre-paint theme bootstrap script to avoid light/dark flash, and wraps children in
 * Theme + I18n providers.
 */
import type { Metadata } from "next";
import AppProviders from "@/components/AppProviders";
import "./globals.css";

export const metadata: Metadata = {
  title: "Qmart Open Core · OpenHarmony, Oniro & HarmonyOS Open-Source Catalog",
  description:
    "Qmart Open Core — Global Apache-2.0 open-source catalog for OpenHarmony, Eclipse Oniro, and HarmonyOS. Zero sideloading: routes commercial HarmonyOS users exclusively to regionally available official Huawei AppGallery / AppTest listings and delivers verified signed releases on OpenHarmony / Oniro.",
  icons: {
    icon: [
      { url: "/favicon.ico", sizes: "any" },
      { url: "/qmart-logo.png", type: "image/png" },
    ],
    shortcut: "/favicon.ico",
    apple: "/qmart-logo.png",
  },
};

const THEME_INIT_SCRIPT = `(function(){try{var t=localStorage.getItem('qmart_theme');if(t==='dark'||(!t&&window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches)){document.documentElement.classList.add('theme-dark');document.documentElement.style.colorScheme='dark';}}catch(e){}})();`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-Hans" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      </head>
      <body>
        <AppProviders>{children}</AppProviders>
      </body>
    </html>
  );
}
