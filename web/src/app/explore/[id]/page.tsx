"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { apiFetch, ExploreCardStoryData } from "@/lib/api";
import StoreShell from "@/components/StoreShell";
import { useTheme } from "@/lib/theme";
import { useI18n } from "@/lib/i18n";

function ExploreStoryInner() {
  const params = useParams<{ id: string }>();
  const searchParams = useSearchParams();
  const { dark } = useTheme();
  const { locale, t } = useI18n();
  const cardId = params?.id || "";
  const slugs = searchParams.get("slugs") || "";
  const titleHint = searchParams.get("title") || "";

  const [story, setStory] = useState<ExploreCardStoryData | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorText, setErrorText] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    const load = async () => {
      setLoading(true);
      setErrorText(null);
      try {
        const qs = new URLSearchParams();
        qs.set("device", "pc_2in1");
        qs.set("theme", dark ? "dark" : "light");
        qs.set("mode", "web");
        qs.set("lang", locale);
        if (slugs) qs.set("slugs", slugs);
        if (titleHint) qs.set("title", titleHint);
        const data = await apiFetch<ExploreCardStoryData>(
          `/api/v1/explore/cards/${encodeURIComponent(cardId)}/story?${qs.toString()}`
        );
        if (active) setStory(data);
      } catch (err) {
        if (active) setErrorText(err instanceof Error ? err.message : t("loadFailed"));
      } finally {
        if (active) setLoading(false);
      }
    };
    if (cardId) load();
    return () => {
      active = false;
    };
  }, [cardId, slugs, titleHint, dark, locale]);

  return (
    <StoreShell activeNav="explore">
      <div style={{ marginBottom: 14, display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <Link href="/?view=explore" className="button">
          {t("backToExplore")}
        </Link>
        {story && (
          <span style={{ fontSize: 12, color: "var(--muted)" }}>
            {story.reading_minutes} {t("minRead")} · {story.apps.length} {t("curatedApps")}
          </span>
        )}
      </div>

      {errorText && <div className="alert alert-error">{errorText}</div>}

      {loading ? (
        <div className="panel" style={{ padding: 64, textAlign: "center", color: "var(--muted)" }}>
          {t("loadingStory")}
        </div>
      ) : story ? (
        <div
          style={{
            margin: "0 -24px -24px",
            overflow: "hidden",
            borderRadius: 0,
            background: "transparent",
          }}
        >
          <iframe
            title={story.title}
            srcDoc={story.story_html}
            sandbox="allow-same-origin allow-top-navigation-by-user-activation allow-popups"
            style={{
              width: "100%",
              minHeight: "88vh",
              border: 0,
              display: "block",
            }}
            onLoad={(ev) => {
              try {
                const frame = ev.currentTarget;
                const doc = frame.contentDocument;
                if (doc) {
                  // Make embedded /apps/{slug} links navigate the top window
                  doc.querySelectorAll("a[href^='/']").forEach((a) => {
                    a.setAttribute("target", "_top");
                  });
                  const h = doc.documentElement.scrollHeight;
                  if (h > 400) {
                    frame.style.height = `${h + 32}px`;
                  }
                }
              } catch {
                // ignore cross-origin fallback
              }
            }}
          />
        </div>
      ) : null}
    </StoreShell>
  );
}

export default function ExploreStoryPage() {
  return (
    <Suspense fallback={<div style={{ padding: 64, textAlign: "center" }}>Loading Story...</div>}>
      <ExploreStoryInner />
    </Suspense>
  );
}
