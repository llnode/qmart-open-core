"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { flushSync } from "react-dom";
import { safeGetItem, safeSetItem } from "./api";

export type ThemeMode = "light" | "dark";

interface ThemeContextValue {
  theme: ThemeMode;
  dark: boolean;
  setTheme: (next: ThemeMode) => void;
  toggleTheme: (event?: React.MouseEvent) => void;
}

const THEME_STORAGE_KEY = "qmart_theme";

const ThemeContext = createContext<ThemeContextValue>({
  theme: "light",
  dark: false,
  setTheme: () => undefined,
  toggleTheme: () => undefined,
});

function applyThemeToDom(mode: ThemeMode) {
  if (typeof document === "undefined") return;
  const root = document.documentElement;
  if (mode === "dark") {
    root.classList.add("theme-dark");
    root.style.colorScheme = "dark";
  } else {
    root.classList.remove("theme-dark");
    root.style.colorScheme = "light";
  }
}

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setThemeState] = useState<ThemeMode>("light");

  useEffect(() => {
    const saved = safeGetItem(THEME_STORAGE_KEY);
    if (saved === "dark" || saved === "light") {
      setThemeState(saved);
      applyThemeToDom(saved);
      return;
    }
    if (typeof window !== "undefined" && window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
      setThemeState("dark");
      applyThemeToDom("dark");
      return;
    }
    applyThemeToDom("light");
  }, []);

  const commitTheme = (next: ThemeMode) => {
    setThemeState(next);
    applyThemeToDom(next);
    safeSetItem(THEME_STORAGE_KEY, next);
  };

  const setTheme = (next: ThemeMode) => commitTheme(next);

  const toggleTheme = (event?: React.MouseEvent) => {
    const next: ThemeMode = theme === "dark" ? "light" : "dark";
    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    const doc = typeof document !== "undefined" ? (document as Document & {
      startViewTransition?: (cb: () => void) => { ready: Promise<void> };
    }) : null;

    if (!doc?.startViewTransition || prefersReduced) {
      commitTheme(next);
      return;
    }

    const x = event && typeof event.clientX === "number" && event.clientX > 0 ? event.clientX : window.innerWidth - 120;
    const y = event && typeof event.clientY === "number" && event.clientY > 0 ? event.clientY : 28;
    const endRadius = Math.hypot(
      Math.max(x, window.innerWidth - x),
      Math.max(y, window.innerHeight - y)
    );

    const transition = doc.startViewTransition(() => {
      flushSync(() => {
        commitTheme(next);
      });
    });

    transition.ready
      .then(() => {
        document.documentElement.animate(
          {
            clipPath: [
              `circle(0px at ${x}px ${y}px)`,
              `circle(${endRadius}px at ${x}px ${y}px)`,
            ],
          },
          {
            duration: 480,
            easing: "cubic-bezier(0.23, 1, 0.32, 1)",
            pseudoElement: "::view-transition-new(root)",
          }
        );
      })
      .catch(() => {
        // fallback already applied
      });
  };

  return (
    <ThemeContext.Provider value={{ theme, dark: theme === "dark", setTheme, toggleTheme }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme(): ThemeContextValue {
  return useContext(ThemeContext);
}
