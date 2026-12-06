"use client";

import { useCallback, useEffect, useState } from "react";
import { useI18n } from "./i18n";
import enUSPack from "./consoleLocales/en-US.json";

type ConsoleDict = Record<string, string>;

const EN_US: ConsoleDict = enUSPack as ConsoleDict;

const LOADERS: Record<string, () => Promise<{ default: ConsoleDict }>> = {
  "zh-Hant": () => import("./consoleLocales/zh-Hant.json"),
  "en-GB": () => import("./consoleLocales/en-GB.json"),
  "fr-FR": () => import("./consoleLocales/fr-FR.json"),
  "de-DE": () => import("./consoleLocales/de-DE.json"),
  "ja-JP": () => import("./consoleLocales/ja-JP.json"),
  "ko-KR": () => import("./consoleLocales/ko-KR.json"),
  "it-IT": () => import("./consoleLocales/it-IT.json"),
  "nl-NL": () => import("./consoleLocales/nl-NL.json"),
  "es-ES": () => import("./consoleLocales/es-ES.json"),
  "es-419": () => import("./consoleLocales/es-419.json"),
  "pt-PT": () => import("./consoleLocales/pt-PT.json"),
  "pt-BR": () => import("./consoleLocales/pt-BR.json"),
  ar: () => import("./consoleLocales/ar.json"),
  "id-ID": () => import("./consoleLocales/id-ID.json"),
  "vi-VN": () => import("./consoleLocales/vi-VN.json"),
  "th-TH": () => import("./consoleLocales/th-TH.json"),
  "ms-MY": () => import("./consoleLocales/ms-MY.json"),
  "fil-PH": () => import("./consoleLocales/fil-PH.json"),
  sw: () => import("./consoleLocales/sw.json"),
  "ru-RU": () => import("./consoleLocales/ru-RU.json"),
  "pl-PL": () => import("./consoleLocales/pl-PL.json"),
  "tr-TR": () => import("./consoleLocales/tr-TR.json"),
};

const CACHE = new Map<string, ConsoleDict>([["en-US", EN_US]]);

function interpolate(template: string, vars?: Record<string, string | number>): string {
  if (!vars) return template;
  return template.replace(/\{([a-zA-Z0-9_]+)\}/g, (match, name: string) => {
    const val = vars[name];
    return val === undefined || val === null ? match : String(val);
  });
}

export function useConsoleI18n() {
  const i18n = useI18n();
  const { locale, t } = i18n;
  const [dict, setDict] = useState<ConsoleDict | null>(() => CACHE.get(locale) ?? null);

  useEffect(() => {
    if (locale === "zh-Hans") {
      setDict(null);
      return;
    }
    const cached = CACHE.get(locale);
    if (cached) {
      setDict(cached);
      return;
    }
    const loader = LOADERS[locale];
    if (!loader) {
      setDict(EN_US);
      return;
    }
    let cancelled = false;
    loader()
      .then((mod) => {
        const loaded = (mod.default || mod) as ConsoleDict;
        CACHE.set(locale, loaded);
        if (!cancelled) setDict(loaded);
      })
      .catch(() => {
        if (!cancelled) setDict(EN_US);
      });
    return () => {
      cancelled = true;
    };
  }, [locale]);

  const ct = useCallback(
    (zhKey: string, vars?: Record<string, string | number>): string => {
      const raw =
        locale === "zh-Hans"
          ? zhKey
          : (dict && dict[zhKey]) || EN_US[zhKey] || zhKey;
      return interpolate(raw, vars);
    },
    [locale, dict]
  );

  const tDevice = useCallback(
    (code: string): string => {
      if (code === "phone") return t("phone");
      if (code === "tablet") return t("tablet");
      if (code === "pc_2in1") return t("pc2in1");
      if (code === "all") return t("allDevices");
      return code;
    },
    [t]
  );

  const formatDateTime = useCallback(
    (iso?: string | null, opts?: { timeZone?: string; dateOnly?: boolean }): string => {
      if (!iso) return "-";
      const d = new Date(iso);
      if (Number.isNaN(d.getTime())) return iso;
      try {
        return new Intl.DateTimeFormat(locale, {
          timeZone: opts?.timeZone,
          year: "numeric",
          month: "2-digit",
          day: "2-digit",
          ...(opts?.dateOnly ? {} : { hour: "2-digit", minute: "2-digit", hour12: false }),
        }).format(d);
      } catch {
        const p = (n: number) => String(n).padStart(2, "0");
        return opts?.dateOnly
          ? `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
          : `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
      }
    },
    [locale]
  );

  const formatNumber = useCallback(
    (n?: number | null): string => {
      const num = typeof n === "number" && Number.isFinite(n) ? n : 0;
      try {
        return num.toLocaleString(locale);
      } catch {
        return String(num);
      }
    },
    [locale]
  );

  return {
    ...i18n,
    ct,
    tDevice,
    formatDateTime,
    formatNumber,
  };
}
