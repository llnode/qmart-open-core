"use client";

/**
 * Editorial Explore Story reader (`/explore/[id]`).
 *
 * Security & Layout Invariants:
 * - Renders server-sanitized editorial HTML inside a sandboxed `<iframe>`.
 * - Iterates every `a[href]` element and parses it via WHATWG `new URL(rawHref, window.location.origin)`:
 *   - Rejects control characters and backslashes (e.g. `/\evil.com` WHATWG normalization tricks)
 *     and non-HTTP(S) schemes (`javascript:`, `data:`, `vbscript:`) by stripping `href`.
 *   - Allows `target="_top"` ONLY when `resolved.origin === window.location.origin`, protocol is
 *     `http:`/`https:`, `resolved.pathname` does not start with `"//"`, and `rawHref` has no
 *     backslashes/control chars (rewriting `href` to full origin-pinned `resolved.toString()`
 *     and preserving `#fragment` in-document anchors inside the iframe).
 *   - Rewrites all cross-origin `http:`/`https:` links (case-insensitive, including `//evil.com`)
 *     to `target="_blank" rel="noopener noreferrer"`, paired with `allow-popups-to-escape-sandbox`.
 * - Uses a `ResizeObserver` + image `load` listeners (cleaned up on unmount/reload) so tall
 *   editorial stories and late-loading images resize cleanly without clipping.
 * - Avoids negative horizontal margin bleed on mobile via `.explore-story-frame-wrap`.
 */
import React, { Suspense, useEffect, useRef, useState } from "react";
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
  const frameCleanupRef = useRef<(() => void) | null>(null);

  useEffect(() => {
    return () => {
      frameCleanupRef.current?.();
      frameCleanupRef.current = null;
    };
  }, []);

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
  }, [cardId, slugs, titleHint, dark, locale, t]);

  return (
    <StoreShell activeNav="explore">
      <div style={{ marginBottom: 14, display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10, flexWrap: "wrap" }}>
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
        <div className="explore-story-frame-wrap">
          <iframe
            title={story.title}
            srcDoc={story.story_html}
            sandbox="allow-same-origin allow-top-navigation-by-user-activation allow-popups allow-popups-to-escape-sandbox"
            style={{
              width: "100%",
              minHeight: "88vh",
              border: 0,
              display: "block",
            }}
            onLoad={(ev) => {
              frameCleanupRef.current?.();
              frameCleanupRef.current = null;
              try {
                const frame = ev.currentTarget;
                const doc = frame.contentDocument;
                if (!doc) return;

                // Inspect every anchor via WHATWG URL parsing to prevent backslash (`/\evil.com`),
                // control-char, case-variant (`HTTPS://`), protocol-relative (`//evil.com`),
                // double-slash same-origin path (`https://origin//evil.com`), and non-HTTP(S)
                // (`javascript:`, `data:`) navigation bypasses.
                const pageOrigin = window.location.origin;
                doc.querySelectorAll("a[href]").forEach((a) => {
                  const rawHref = (a.getAttribute("href") || "").trim();
                  if (!rawHref) {
                    a.removeAttribute("href");
                    a.removeAttribute("target");
                    a.removeAttribute("rel");
                    return;
                  }
                  const hasUnsafeChars = /[\u0000-\u001f\u007f\\]/.test(rawHref);
                  let resolved: URL;
                  try {
                    resolved = new URL(rawHref, pageOrigin);
                  } catch {
                    a.removeAttribute("href");
                    a.removeAttribute("target");
                    a.removeAttribute("rel");
                    return;
                  }
                  if (
                    hasUnsafeChars ||
                    (resolved.protocol !== "http:" && resolved.protocol !== "https:")
                  ) {
                    a.removeAttribute("href");
                    a.removeAttribute("target");
                    a.removeAttribute("rel");
                    return;
                  }
                  if (rawHref.startsWith("#")) {
                    // Keep in-story fragment links navigating inside the iframe
                    a.setAttribute("href", rawHref);
                    a.removeAttribute("target");
                    a.removeAttribute("rel");
                    return;
                  }
                  if (resolved.origin === pageOrigin) {
                    if (resolved.pathname.startsWith("//")) {
                      a.removeAttribute("href");
                      a.removeAttribute("target");
                      a.removeAttribute("rel");
                      return;
                    }
                    a.setAttribute("href", resolved.toString());
                    a.setAttribute("target", "_top");
                    a.removeAttribute("rel");
                  } else {
                    a.setAttribute("href", resolved.toString());
                    a.setAttribute("target", "_blank");
                    a.setAttribute("rel", "noopener noreferrer");
                  }
                });

                const syncHeight = () => {
                  try {
                    const bodyH = doc.body ? doc.body.scrollHeight : 0;
                    const docH = doc.documentElement ? doc.documentElement.scrollHeight : 0;
                    const h = Math.max(bodyH, docH);
                    if (h > 400) {
                      frame.style.height = `${h + 32}px`;
                    }
                  } catch {
                    // ignore resize errors on detached iframe
                  }
                };

                syncHeight();

                const cleanups: Array<() => void> = [];
                if (typeof ResizeObserver !== "undefined" && doc.body) {
                  const ro = new ResizeObserver(syncHeight);
                  ro.observe(doc.body);
                  if (doc.documentElement) ro.observe(doc.documentElement);
                  cleanups.push(() => ro.disconnect());
                }

                const imgs = Array.from(doc.querySelectorAll("img"));
                for (const img of imgs) {
                  if (!img.complete) {
                    img.addEventListener("load", syncHeight, { once: true });
                    img.addEventListener("error", syncHeight, { once: true });
                    cleanups.push(() => {
                      img.removeEventListener("load", syncHeight);
                      img.removeEventListener("error", syncHeight);
                    });
                  }
                }

                frameCleanupRef.current = () => {
                  cleanups.forEach((fn) => fn());
                };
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
