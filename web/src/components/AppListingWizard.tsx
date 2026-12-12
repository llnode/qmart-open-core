"use client";

/**
 * Qmart Open Core — 3-Step Application Listing & Curation Wizard (`AppListingWizard`).
 *
 * Workflow & RBAC Invariants:
 * - Step 1: Import from GitHub Releases or upload a HarmonyOS / OpenHarmony `.hap`/`.app`/`.hsp`/`.zip`
 *   package to extract `bundleName`, permissions, version, and icon, plus configure regional Huawei
 *   AppGallery / AppTest URLs (validated against `GLOBAL|ALL|OVERSEAS|ISO-2` before submit).
 * - Step 2: Manage custom/auto-generated hero covers, 3-device screenshots (Phone/Tablet/PC), and video.
 * - Step 3: Developers submit for review (`POST /developer/apps/{id}/submit`); Staff (`isStaff || isAdmin`)
 *   publish directly (`POST /admin/apps/{id}/publish`), while `auto_publish_github` (trusted source toggle)
 *   is strictly gated on `isAdmin` so Community Volunteers never trigger HTTP 403.
 */

import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  apiFetch,
  AppDetail,
  DeviceType,
  formatBytes,
  mediaUrl,
  parseAndValidateRegions,
  VideoDeviceType,
} from "@/lib/api";
import {
  AxFileDropzone,
  AxIcon,
  AxSelect,
  AxSwitch,
  formatMinApi,
  SelectOption,
} from "./UiControls";
import { useConsoleI18n } from "@/lib/consoleI18n";

const CATEGORY_VALUES = [
  "效率工具",
  "影音娱乐",
  "社交通讯",
  "阅读资讯",
  "开发调试",
  "系统增强",
  "生活服务",
  "游戏",
] as const;

const normalizeRegionsCsv = (regions?: string[] | null): string =>
  (regions || [])
    .map((r) => r.trim().toUpperCase())
    .filter(Boolean)
    .join(",");

interface Props {
  token: string;
  isAdmin?: boolean;
  isStaff?: boolean;
  initialApp?: AppDetail | null;
  onChanged?: (app: AppDetail) => void;
}

export default function AppListingWizard({
  token,
  isAdmin = false,
  isStaff = false,
  initialApp = null,
  onChanged,
}: Props) {
  const canStaffPublish = Boolean(isAdmin || isStaff);
  const { ct, tCategory, tDevice, formatNumber } = useConsoleI18n();

  const categoryOptions: SelectOption[] = CATEGORY_VALUES.map((c) => ({
    value: c,
    label: tCategory(c),
  }));

  const videoDeviceOptions: SelectOption[] = [
    { value: "universal", label: ct("全端通用"), description: ct("1920×1080 或 1080×1920") },
    { value: "phone", label: tDevice("phone"), description: "1080×1920 / 1920×1080" },
    { value: "tablet", label: tDevice("tablet"), description: ct("横屏 1920×1200 / 1920×1080") },
    { value: "pc_2in1", label: tDevice("pc_2in1"), description: ct("横屏 1920×1080 / 2560×1440") },
  ];

  const imageHints: Record<DeviceType, string> = {
    phone: ct("手机：推荐 1080×1920 或 1260×2720（竖屏短边 ≥ 720px，最多 10 张，≤ 5 MB）"),
    tablet: ct("平板：推荐横屏 2560×1600 或 1920×1200（长边 ≥ 1600px，最多 10 张，≤ 5 MB）"),
    pc_2in1: ct("PC / 2in1：推荐横屏 2560×1440 或 1920×1080（长边 ≥ 1920px，最多 10 张，≤ 5 MB）"),
  };

  const videoHints: Record<VideoDeviceType, string> = {
    universal: ct("全端通用：MP4 (H.264+AAC)，推荐 1920×1080 / 1080×1920，≤ 90s，≤ 100 MB"),
    phone: ct("手机视频：推荐 1080×1920 或 1920×1080，≤ 90s，≤ 100 MB"),
    tablet: ct("平板视频：推荐横屏 1920×1200 或 1920×1080，≤ 90s，≤ 100 MB"),
    pc_2in1: ct("PC / 2in1 视频：推荐横屏 1920×1080 或 2560×1440，≤ 90s，≤ 100 MB"),
  };

  const [step, setStep] = useState<1 | 2 | 3>(initialApp ? 2 : 1);
  const [sourceMode, setSourceMode] = useState<"github" | "upload">("github");
  const [app, setApp] = useState<AppDetail | null>(initialApp);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);

  // Step 1 GitHub mode
  const [githubRepo, setGithubRepo] = useState(initialApp?.github_repo || "");
  const [releaseTagPrefix, setReleaseTagPrefix] = useState(initialApp?.release_tag_prefix || "");
  const [includePrerelease, setIncludePrerelease] = useState(initialApp?.include_prerelease || false);
  const [category, setCategory] = useState<string>(initialApp?.category || CATEGORY_VALUES[0]);
  const [step1AppGalleryUrl, setStep1AppGalleryUrl] = useState(initialApp?.appgallery_url || "");
  const [step1AppTestUrl, setStep1AppTestUrl] = useState(initialApp?.apptest_url || "");
  const [step1AppGalleryRegions, setStep1AppGalleryRegions] = useState(
    normalizeRegionsCsv(initialApp?.appgallery_regions)
  );
  const [step1AppTestRegions, setStep1AppTestRegions] = useState(
    normalizeRegionsCsv(initialApp?.apptest_regions)
  );

  // Step 1 Manual package upload mode
  const [manualFile, setManualFile] = useState<File | null>(null);
  const [manualName, setManualName] = useState("");
  const [manualSubtitle, setManualSubtitle] = useState("");
  const [manualDesc, setManualDesc] = useState("");
  const [manualNotes, setManualNotes] = useState("");

  // Editable details after Step 1 parse
  const [editName, setEditName] = useState(initialApp?.name || "");
  const [editSubtitle, setEditSubtitle] = useState(initialApp?.subtitle || "");
  const [editDesc, setEditDesc] = useState(initialApp?.description || "");
  const [editCategory, setEditCategory] = useState<string>(initialApp?.category || CATEGORY_VALUES[0]);
  const [editAppGalleryUrl, setEditAppGalleryUrl] = useState(initialApp?.appgallery_url || "");
  const [editAppTestUrl, setEditAppTestUrl] = useState(initialApp?.apptest_url || "");
  const [editAppGalleryRegions, setEditAppGalleryRegions] = useState(
    normalizeRegionsCsv(initialApp?.appgallery_regions)
  );
  const [editAppTestRegions, setEditAppTestRegions] = useState(
    normalizeRegionsCsv(initialApp?.apptest_regions)
  );

  // Step 2 Media
  const [imgDevice, setImgDevice] = useState<DeviceType>("phone");
  const [vidDevice, setVidDevice] = useState<VideoDeviceType>("universal");

  // Step 3 Staff/Admin publish options
  const [publishFeatured, setPublishFeatured] = useState(Boolean(initialApp?.is_featured));
  const [trustedAutoPublish, setTrustedAutoPublish] = useState(initialApp?.auto_publish_github || false);
  const prevInitialAppRef = useRef<typeof initialApp>(null);

  const validateRegionsPair = (agRaw: string, atRaw: string): { ag: string[]; at: string[] } | null => {
    const agCheck = parseAndValidateRegions(agRaw);
    const atCheck = parseAndValidateRegions(atRaw);
    const invalidTokens = Array.from(new Set([...agCheck.invalid, ...atCheck.invalid]));
    if (invalidTokens.length > 0) {
      setMsg({
        type: "error",
        text: ct("区域代码无效：{tokens}（仅支持 GLOBAL / ALL / OVERSEAS 或 2 位 ISO 国家码，不含 XX/T1）", {
          tokens: invalidTokens.join(", "),
        }),
      });
      return null;
    }
    return { ag: agCheck.regions, at: atCheck.regions };
  };

  const syncServerFieldsDiff = useCallback((next: AppDetail, prev: AppDetail | null, switchedApp: boolean) => {
    const nextName = next.name || "";
    const prevName = prev?.name || "";
    if (switchedApp || nextName !== prevName) {
      setEditName(nextName);
    }
    const nextSubtitle = next.subtitle || "";
    const prevSubtitle = prev?.subtitle || "";
    if (switchedApp || nextSubtitle !== prevSubtitle) {
      setEditSubtitle(nextSubtitle);
    }
    const nextDesc = next.description || "";
    const prevDesc = prev?.description || "";
    if (switchedApp || nextDesc !== prevDesc) {
      setEditDesc(nextDesc);
    }
    const nextCategory = next.category || CATEGORY_VALUES[0];
    const prevCategory = prev?.category || CATEGORY_VALUES[0];
    if (switchedApp || nextCategory !== prevCategory) {
      setEditCategory(nextCategory);
      setCategory(nextCategory);
    }
    const nextAgUrl = next.appgallery_url || "";
    const prevAgUrl = prev?.appgallery_url || "";
    if (switchedApp || nextAgUrl !== prevAgUrl) {
      setEditAppGalleryUrl(nextAgUrl);
      setStep1AppGalleryUrl(nextAgUrl);
    }
    const nextAtUrl = next.apptest_url || "";
    const prevAtUrl = prev?.apptest_url || "";
    if (switchedApp || nextAtUrl !== prevAtUrl) {
      setEditAppTestUrl(nextAtUrl);
      setStep1AppTestUrl(nextAtUrl);
    }
    const nextAgRegions = normalizeRegionsCsv(next.appgallery_regions);
    const prevAgRegions = normalizeRegionsCsv(prev?.appgallery_regions);
    if (switchedApp || nextAgRegions !== prevAgRegions) {
      setEditAppGalleryRegions(nextAgRegions);
      setStep1AppGalleryRegions(nextAgRegions);
    }
    const nextAtRegions = normalizeRegionsCsv(next.apptest_regions);
    const prevAtRegions = normalizeRegionsCsv(prev?.apptest_regions);
    if (switchedApp || nextAtRegions !== prevAtRegions) {
      setEditAppTestRegions(nextAtRegions);
      setStep1AppTestRegions(nextAtRegions);
    }
    if (switchedApp || (next.github_repo || "") !== (prev?.github_repo || "")) {
      setGithubRepo(next.github_repo || "");
    }
    if (switchedApp || (next.release_tag_prefix || "") !== (prev?.release_tag_prefix || "")) {
      setReleaseTagPrefix(next.release_tag_prefix || "");
    }
    if (switchedApp || Boolean(next.include_prerelease) !== Boolean(prev?.include_prerelease)) {
      setIncludePrerelease(Boolean(next.include_prerelease));
    }
    if (switchedApp || Boolean(next.is_featured) !== Boolean(prev?.is_featured)) {
      setPublishFeatured(Boolean(next.is_featured));
    }
    if (switchedApp || Boolean(next.auto_publish_github) !== Boolean(prev?.auto_publish_github)) {
      setTrustedAutoPublish(Boolean(next.auto_publish_github));
    }
  }, []);

  const applyServerSnapshot = (next: AppDetail, forceSwitched = false) => {
    const prevSnapshot = prevInitialAppRef.current ?? app;
    const switchedApp = forceSwitched || !prevSnapshot || prevSnapshot.id !== next.id;
    setApp(next);
    syncServerFieldsDiff(next, prevSnapshot, switchedApp);
    prevInitialAppRef.current = next;
  };

  useEffect(() => {
    const prev = prevInitialAppRef.current;

    setApp(initialApp);
    if (initialApp) {
      const switchedApp = !prev || prev.id !== initialApp.id;
      if (switchedApp) {
        setMsg(null);
        setManualFile(null);
        setManualName("");
        setManualSubtitle("");
        setManualDesc("");
        setManualNotes("");
      }
      syncServerFieldsDiff(initialApp, prev, switchedApp);
      prevInitialAppRef.current = initialApp;
    } else {
      // Reset wizard to Step 1 and clear all draft inputs when switching to a brand-new submission
      prevInitialAppRef.current = null;
      setStep(1);
      setMsg(null);
      setGithubRepo("");
      setReleaseTagPrefix("");
      setIncludePrerelease(false);
      setCategory(CATEGORY_VALUES[0]);
      setStep1AppGalleryUrl("");
      setStep1AppTestUrl("");
      setStep1AppGalleryRegions("");
      setStep1AppTestRegions("");
      setManualFile(null);
      setManualName("");
      setManualSubtitle("");
      setManualDesc("");
      setManualNotes("");
      setEditName("");
      setEditSubtitle("");
      setEditDesc("");
      setEditCategory(CATEGORY_VALUES[0]);
      setEditAppGalleryUrl("");
      setEditAppTestUrl("");
      setEditAppGalleryRegions("");
      setEditAppTestRegions("");
      setPublishFeatured(false);
      setTrustedAutoPublish(false);
    }
  }, [initialApp, syncServerFieldsDiff]);

  const reloadApp = async (id: number) => {
    const endpoint = canStaffPublish ? `/api/v1/admin/apps/${id}` : `/api/v1/developer/apps/${id}`;
    const fresh = await apiFetch<AppDetail>(endpoint, {}, token);
    applyServerSnapshot(fresh);
    onChanged?.(fresh);
    return fresh;
  };

  const handleGitHubImport = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    const validated = validateRegionsPair(step1AppGalleryRegions, step1AppTestRegions);
    if (!validated) return;
    setBusy(true);
    try {
      const endpoint = canStaffPublish ? "/api/v1/admin/apps/import-github" : "/api/v1/developer/apps/import-github";
      const hasExistingApp = Boolean(app?.id);
      const trimmedAgUrl = step1AppGalleryUrl.trim();
      const trimmedAtUrl = step1AppTestUrl.trim();
      const created = await apiFetch<AppDetail>(
        endpoint,
        {
          method: "POST",
          body: JSON.stringify({
            ...(app?.id ? { app_id: app.id } : {}),
            github_repo: githubRepo,
            release_tag_prefix: releaseTagPrefix.trim() || null,
            category,
            include_prerelease: includePrerelease,
            ...(isAdmin ? { auto_publish_github: trustedAutoPublish } : {}),
            ...(hasExistingApp
              ? {
                  appgallery_url: trimmedAgUrl,
                  apptest_url: trimmedAtUrl,
                  appgallery_regions: validated.ag,
                  apptest_regions: validated.at,
                }
              : {
                  ...(trimmedAgUrl ? { appgallery_url: trimmedAgUrl } : {}),
                  ...(trimmedAtUrl ? { apptest_url: trimmedAtUrl } : {}),
                  ...(validated.ag.length > 0 ? { appgallery_regions: validated.ag } : {}),
                  ...(validated.at.length > 0 ? { apptest_regions: validated.at } : {}),
                }),
          }),
        },
        token
      );
      applyServerSnapshot(created, !hasExistingApp);
      setCategory(created.category || CATEGORY_VALUES[0]);
      setStep1AppGalleryUrl(created.appgallery_url || "");
      setStep1AppTestUrl(created.apptest_url || "");
      setStep1AppGalleryRegions(normalizeRegionsCsv(created.appgallery_regions));
      setStep1AppTestRegions(normalizeRegionsCsv(created.apptest_regions));
      setGithubRepo(created.github_repo || "");
      setReleaseTagPrefix(created.release_tag_prefix || "");
      setIncludePrerelease(Boolean(created.include_prerelease));
      if (isAdmin) {
        setTrustedAutoPublish(Boolean(created.auto_publish_github));
      }
      onChanged?.(created);
      setMsg({
        type: "success",
        text: ct("已抓取 GitHub Release 并完成包体解析（包名 {bundle}，图标与 README 已自动填充）。", {
          bundle: created.bundle_name,
        }),
      });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("GitHub 抓取解析失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleManualUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!manualFile) {
      setMsg({ type: "error", text: ct("请先选择 .hap、.app、.hsp 或包含安装包的 .zip 文件") });
      return;
    }
    setMsg(null);
    const validated = validateRegionsPair(step1AppGalleryRegions, step1AppTestRegions);
    if (!validated) return;
    setBusy(true);
    try {
      const fd = new FormData();
      const hasExistingApp = Boolean(app?.id);
      const trimmedAgUrl = step1AppGalleryUrl.trim();
      const trimmedAtUrl = step1AppTestUrl.trim();
      const agRegionsCsv = validated.ag.join(",");
      const atRegionsCsv = validated.at.join(",");
      fd.append("file", manualFile);
      if (app?.id) fd.append("app_id", String(app.id));
      if (manualName.trim()) fd.append("name", manualName.trim());
      if (manualSubtitle.trim()) fd.append("subtitle", manualSubtitle.trim());
      if (manualDesc.trim()) fd.append("description", manualDesc.trim());
      fd.append("category", category);
      fd.append("release_notes", manualNotes.trim());
      if (hasExistingApp) {
        // Explicit existing-app edit: always pass store URLs and region CSV strings so clearing resets them atomically
        fd.append("appgallery_url", trimmedAgUrl);
        fd.append("apptest_url", trimmedAtUrl);
        fd.append("appgallery_regions", agRegionsCsv);
        fd.append("apptest_regions", atRegionsCsv);
      } else {
        // Brand-new upload or staff Curate auto-attach without app_id: omit empty fields so existing developer URLs/regions are never wiped
        if (trimmedAgUrl) fd.append("appgallery_url", trimmedAgUrl);
        if (trimmedAtUrl) fd.append("apptest_url", trimmedAtUrl);
        if (agRegionsCsv) fd.append("appgallery_regions", agRegionsCsv);
        if (atRegionsCsv) fd.append("apptest_regions", atRegionsCsv);
      }

      const created = await apiFetch<AppDetail>(
        "/api/v1/developer/apps/upload-package",
        { method: "POST", body: fd },
        token
      );
      applyServerSnapshot(created, !hasExistingApp);
      setCategory(created.category || CATEGORY_VALUES[0]);
      setStep1AppGalleryUrl(created.appgallery_url || "");
      setStep1AppTestUrl(created.apptest_url || "");
      setStep1AppGalleryRegions(normalizeRegionsCsv(created.appgallery_regions));
      setStep1AppTestRegions(normalizeRegionsCsv(created.apptest_regions));
      setManualFile(null);
      setManualName("");
      setManualSubtitle("");
      setManualDesc("");
      setManualNotes("");
      onChanged?.(created);
      setMsg({
        type: "success",
        text: ct("安装包解析完成（包名 {bundle}，版本 {version}）。", {
          bundle: created.bundle_name,
          version: created.releases[0]?.version_name || "-",
        }),
      });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("安装包上传解析失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleSaveMetadata = async () => {
    if (!app) return;
    setMsg(null);
    const validated = validateRegionsPair(editAppGalleryRegions, editAppTestRegions);
    if (!validated) return;
    setBusy(true);
    try {
      const updated = await apiFetch<AppDetail>(
        `/api/v1/developer/apps/${app.id}`,
        {
          method: "PATCH",
          body: JSON.stringify({
            name: editName,
            subtitle: editSubtitle,
            description: editDesc,
            category: editCategory,
            appgallery_url: editAppGalleryUrl.trim() || null,
            apptest_url: editAppTestUrl.trim() || null,
            appgallery_regions: validated.ag,
            apptest_regions: validated.at,
          }),
        },
        token
      );
      applyServerSnapshot(updated);
      setEditName(updated.name || "");
      setEditSubtitle(updated.subtitle || "");
      setEditDesc(updated.description || "");
      setEditCategory(updated.category || CATEGORY_VALUES[0]);
      setEditAppGalleryUrl(updated.appgallery_url || "");
      setEditAppTestUrl(updated.apptest_url || "");
      setEditAppGalleryRegions(normalizeRegionsCsv(updated.appgallery_regions));
      setEditAppTestRegions(normalizeRegionsCsv(updated.apptest_regions));
      onChanged?.(updated);
      setMsg({ type: "success", text: ct("应用资料已保存") });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("保存失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleUploadIconFiles = async (files: FileList) => {
    if (!app || !files[0]) return;
    setMsg(null);
    setBusy(true);
    try {
      const fd = new FormData();
      fd.append("file", files[0]);
      const updated = await apiFetch<AppDetail>(
        `/api/v1/developer/apps/${app.id}/icon`,
        { method: "POST", body: fd },
        token
      );
      applyServerSnapshot(updated);
      onChanged?.(updated);
      setMsg({ type: "success", text: ct("自定义应用图标已更新") });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("图标上传失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleUploadHeroCoverFiles = async (files: FileList) => {
    if (!app || !files[0]) return;
    setMsg(null);
    setBusy(true);
    try {
      const fd = new FormData();
      fd.append("file", files[0]);
      const updated = await apiFetch<AppDetail>(
        `/api/v1/developer/apps/${app.id}/hero-cover`,
        { method: "POST", body: fd },
        token
      );
      applyServerSnapshot(updated);
      onChanged?.(updated);
      setMsg({ type: "success", text: ct("自定义详情页顶部背景图已上传") });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("顶部背景图上传失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleRegenerateHeroCover = async () => {
    if (!app) return;
    setMsg(null);
    setBusy(true);
    try {
      const updated = await apiFetch<AppDetail>(
        `/api/v1/developer/apps/${app.id}/hero-cover/regenerate`,
        { method: "POST" },
        token
      );
      applyServerSnapshot(updated);
      onChanged?.(updated);
      setMsg({ type: "success", text: ct("已结合应用功能与图标配色重新生成顶部背景图") });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("自动生成背景图失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleResetHeroCover = async () => {
    if (!app) return;
    setMsg(null);
    setBusy(true);
    try {
      const updated = await apiFetch<AppDetail>(
        `/api/v1/developer/apps/${app.id}/hero-cover`,
        { method: "DELETE" },
        token
      );
      applyServerSnapshot(updated);
      onChanged?.(updated);
      setMsg({ type: "success", text: ct("已清除自定义背景图并恢复系统自动生成") });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("恢复自动背景图失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleUploadImageFiles = async (files: FileList) => {
    if (!app || !files.length) return;
    setMsg(null);
    setBusy(true);
    let uploadedAny = false;
    try {
      for (const file of Array.from(files)) {
        const fd = new FormData();
        fd.append("device_type", imgDevice);
        fd.append("file", file);
        await apiFetch(`/api/v1/developer/apps/${app.id}/media/image`, { method: "POST", body: fd }, token);
        uploadedAny = true;
      }
      setMsg({ type: "success", text: ct("截图已通过分辨率校验并上传") });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("截图上传失败") });
    } finally {
      if (uploadedAny) {
        try {
          await reloadApp(app.id);
        } catch {
          // ignore secondary reload error when primary error is already displayed
        }
      }
      setBusy(false);
    }
  };

  const handleUploadVideoFiles = async (files: FileList) => {
    if (!app || !files[0]) return;
    setMsg(null);
    setBusy(true);
    try {
      const fd = new FormData();
      fd.append("device_type", vidDevice);
      fd.append("file", files[0]);
      await apiFetch(`/api/v1/developer/apps/${app.id}/media/video`, { method: "POST", body: fd }, token);
      await reloadApp(app.id);
      setMsg({ type: "success", text: ct("宣传视频已通过校验并上传") });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("视频上传失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteMedia = async (mediaId: number) => {
    if (!app || busy) return;
    setMsg(null);
    setBusy(true);
    try {
      await apiFetch(`/api/v1/developer/apps/${app.id}/media/${mediaId}`, { method: "DELETE" }, token);
      await reloadApp(app.id);
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("删除媒体失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleSubmitOrPublish = async () => {
    if (!app) return;
    setMsg(null);
    setBusy(true);
    try {
      if (canStaffPublish) {
        const publishBody: Record<string, unknown> = {
          is_featured: publishFeatured,
          featured_rank: publishFeatured ? 10 : 100,
        };
        // Only super admins may configure trusted GitHub auto-publish; volunteers omit this field
        if (isAdmin) {
          publishBody.auto_publish_github = trustedAutoPublish;
        }
        const published = await apiFetch<AppDetail>(
          `/api/v1/admin/apps/${app.id}/publish`,
          {
            method: "POST",
            body: JSON.stringify(publishBody),
          },
          token
        );
        applyServerSnapshot(published);
        setPublishFeatured(Boolean(published.is_featured));
        if (isAdmin) {
          setTrustedAutoPublish(Boolean(published.auto_publish_github));
        }
        onChanged?.(published);
        setMsg({ type: "success", text: ct("应用「{name}」已正式发布到 Qmart 应用商店！", { name: published.name }) });
      } else {
        const submitted = await apiFetch<AppDetail>(
          `/api/v1/developer/apps/${app.id}/submit`,
          { method: "POST" },
          token
        );
        applyServerSnapshot(submitted);
        onChanged?.(submitted);
        setMsg({ type: "success", text: ct("已提交至管理员审核队列，审核通过后将立即上线！") });
      }
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("提交失败") });
    } finally {
      setBusy(false);
    }
  };

  const totalImages = app
    ? (app.screenshots.phone?.length || 0) +
      (app.screenshots.tablet?.length || 0) +
      (app.screenshots.pc_2in1?.length || 0)
    : 0;

  const latestSha = app?.releases.find((r) => r.sha256)?.sha256;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      {/* Unified Stepper */}
      <div className="panel">
        <div className="panel-body" style={{ display: "grid", gridTemplateColumns: "repeat(3, minmax(0, 1fr))", gap: 10 }}>
          {[
            { n: 1 as const, title: ct("1. 来源与包体解析"), desc: ct("GitHub 抓取或上传 HAP/APP/ZIP") },
            { n: 2 as const, title: ct("2. 三端截图与视频"), desc: ct("手机 / 平板 / PC 各最多 10 张图") },
            { n: 3 as const, title: canStaffPublish ? ct("3. 核验并发布上架") : ct("3. 提交管理员审核"), desc: ct("检查完整性并上架开放") },
          ].map((item) => (
            <button
              key={item.n}
              type="button"
              onClick={() => {
                if (item.n === 1 || app) setStep(item.n);
              }}
              style={{
                textAlign: "left",
                padding: "12px 14px",
                borderRadius: 8,
                border: step === item.n ? "1px solid var(--text)" : "1px solid var(--border)",
                background: step === item.n ? "var(--surface-2)" : "var(--surface)",
                cursor: item.n === 1 || app ? "pointer" : "not-allowed",
                opacity: item.n === 1 || app ? 1 : 0.45,
                transition: "border-color 0.12s ease, background 0.12s ease",
              }}
            >
              <strong style={{ display: "block", fontSize: 13, fontWeight: 600 }}>{item.title}</strong>
              <small style={{ color: "var(--muted)", fontSize: 11 }}>{item.desc}</small>
            </button>
          ))}
        </div>
      </div>

      {canStaffPublish && app && (
        <div
          style={{
            padding: "10px 14px",
            borderRadius: 8,
            background: "var(--surface-2)",
            border: "1px solid var(--border)",
            fontSize: 12.5,
            color: "var(--muted)",
            display: "flex",
            alignItems: "center",
            gap: 8,
            flexWrap: "wrap",
          }}
        >
          <span className={`ax-badge ${app.is_claimed || (!app.is_curated && app.owner_role === "developer") ? "ax-badge-success" : ""}`}>
            {app.is_claimed
              ? ct("已认领")
              : !app.is_curated && app.owner_role === "developer"
              ? ct("开发者提交")
              : ct("平台收录")}
          </span>
          <span>
            {ct("正在协助编辑「{name}」· 当前归属：{owner}（所有编辑操作均保留原开发者归属不变）", {
              name: app.name,
              owner: app.owner_display_name || app.developer_name,
            })}
          </span>
        </div>
      )}

      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

      {/* STEP 1 */}
      {step === 1 && (
        <>
          <div className="panel">
            <div className="panel-header">
              <div>
                <h2>{ct("Step 1 · 导入或上传 HarmonyOS 安装包")}</h2>
                <p>{ct("支持 GitHub Release 自动抓取（含 README、图标、包名、版本日志）或直接上传 .hap / .app / .zip")}</p>
              </div>
              <div className="segmented">
                <button type="button" className={sourceMode === "github" ? "active" : ""} onClick={() => setSourceMode("github")}>
                  <AxIcon name="github" size={14} />
                  GitHub Release
                </button>
                <button type="button" className={sourceMode === "upload" ? "active" : ""} onClick={() => setSourceMode("upload")}>
                  <AxIcon name="upload" size={14} />
                  {ct("上传安装包")}
                </button>
              </div>
            </div>

            <div className="panel-body">
              {sourceMode === "github" ? (
                <form onSubmit={handleGitHubImport} style={{ maxWidth: 660 }}>
                  <div className="field">
                    <label>{ct("GitHub 仓库链接或 owner/repo")}</label>
                    <input
                      className="input"
                      required
                      value={githubRepo}
                      onChange={(e) => setGithubRepo(e.target.value)}
                      placeholder={ct("例如 thx853068675-dev/QSStore 或 https://github.com/owner/repo")}
                    />
                  </div>
                  <div className="field">
                    <label>{ct("Release Tag / 安装包前缀过滤（可选，多应用仓库专用）")}</label>
                    <input
                      className="input"
                      value={releaseTagPrefix}
                      onChange={(e) => setReleaseTagPrefix(e.target.value)}
                      placeholder={ct("例如 whatsaqq- 或 qilo-（留空则抓取仓库全部版本）")}
                    />
                  </div>
                  <div className="field">
                    <label>{ct("应用分类")}</label>
                    <AxSelect value={category} options={categoryOptions} onChange={setCategory} />
                  </div>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 12 }}>
                    <div className="field">
                      <label>{ct("华为应用市场 AppGallery 链接（可选）")}</label>
                      <input
                        className="input"
                        value={step1AppGalleryUrl}
                        onChange={(e) => setStep1AppGalleryUrl(e.target.value)}
                        placeholder="https://appgallery.huawei.com/app/detail?id=..."
                      />
                    </div>
                    <div className="field">
                      <label>{ct("华为 AppTest 邀测链接（可选）")}</label>
                      <input
                        className="input"
                        value={step1AppTestUrl}
                        onChange={(e) => setStep1AppTestUrl(e.target.value)}
                        placeholder="https://appgallery.huawei.com/apptest/..."
                      />
                    </div>
                    <div className="field">
                      <label>{ct("AppGallery 可用区域（留空=全球，支持 CN / OVERSEAS / ISO 国家码）")}</label>
                      <input
                        className="input"
                        value={step1AppGalleryRegions}
                        onChange={(e) => setStep1AppGalleryRegions(e.target.value)}
                        placeholder="GLOBAL / CN / OVERSEAS / CN,HK,SG"
                      />
                    </div>
                    <div className="field">
                      <label>{ct("AppTest 可用区域（留空=全球，支持 CN / OVERSEAS / ISO 国家码）")}</label>
                      <input
                        className="input"
                        value={step1AppTestRegions}
                        onChange={(e) => setStep1AppTestRegions(e.target.value)}
                        placeholder="GLOBAL / CN / OVERSEAS"
                      />
                    </div>
                  </div>
                  <div className="field">
                    <AxSwitch
                      checked={includePrerelease}
                      onChange={setIncludePrerelease}
                      label={ct("允许抓取 GitHub Pre-release 预览版")}
                      description={ct("开启后若仓库最新为预发布版本，也会一并解析并同步")}
                    />
                  </div>
                  {isAdmin && (
                    <div className="field">
                      <AxSwitch
                        checked={trustedAutoPublish}
                        onChange={setTrustedAutoPublish}
                        label={ct("标记为「可信 GitHub 源」")}
                        description={ct("首次发布后，后续新 Release 自动同步上架，无需重复人工审核")}
                      />
                    </div>
                  )}
                  <button className="button button-primary" disabled={busy}>
                    <AxIcon name="github" size={15} />
                    {busy
                      ? ct("正在抓取 Release 并解析包体...")
                      : app?.id
                      ? ct("更新仓库配置并同步当前应用 Release")
                      : ct("一键抓取 Release 并解析图标 / 包名 / README")}
                  </button>
                </form>
              ) : (
                <form onSubmit={handleManualUpload} style={{ maxWidth: 660 }}>
                  <div className="field">
                    <label>{ct("选择或拖拽安装包")}</label>
                    <AxFileDropzone
                      accept=".hap,.app,.hsp,.zip"
                      selectedName={manualFile ? `${manualFile.name} (${formatBytes(manualFile.size)})` : null}
                      title={ct("点击或拖拽 .hap / .app / .hsp / .zip 到此处")}
                      subtitle={ct("自动解析 bundleName、版本号、minAPI、支持设备、权限与默认图标（最大 512 MB）")}
                      onFiles={(files) => setManualFile(files[0] || null)}
                    />
                  </div>
                  <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
                    <div className="field">
                      <label>{ct("应用名称（留空自动取包内名称）")}</label>
                      <input className="input" value={manualName} onChange={(e) => setManualName(e.target.value)} placeholder={ct("自动解析或手动填写")} />
                    </div>
                    <div className="field">
                      <label>{ct("应用分类")}</label>
                      <AxSelect value={category} options={categoryOptions} onChange={setCategory} />
                    </div>
                  </div>
                  <div className="field">
                    <label>{ct("一句话简介")}</label>
                    <input className="input" value={manualSubtitle} onChange={(e) => setManualSubtitle(e.target.value)} placeholder={ct("简述核心功能")} />
                  </div>
                  <div className="field">
                    <label>{ct("应用说明")}</label>
                    <textarea className="textarea" rows={3} value={manualDesc} onChange={(e) => setManualDesc(e.target.value)} placeholder={ct("详细介绍应用功能与特性")} />
                  </div>
                  <div className="field">
                    <label>{ct("版本更新日志")}</label>
                    <textarea className="textarea" rows={2} value={manualNotes} onChange={(e) => setManualNotes(e.target.value)} placeholder={ct("本版本新增功能与修复说明")} />
                  </div>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 12 }}>
                    <div className="field">
                      <label>{ct("华为应用市场 AppGallery 链接（可选）")}</label>
                      <input
                        className="input"
                        value={step1AppGalleryUrl}
                        onChange={(e) => setStep1AppGalleryUrl(e.target.value)}
                        placeholder="https://appgallery.huawei.com/app/detail?id=..."
                      />
                    </div>
                    <div className="field">
                      <label>{ct("华为 AppTest 邀测链接（可选）")}</label>
                      <input
                        className="input"
                        value={step1AppTestUrl}
                        onChange={(e) => setStep1AppTestUrl(e.target.value)}
                        placeholder="https://appgallery.huawei.com/apptest/..."
                      />
                    </div>
                    <div className="field">
                      <label>{ct("AppGallery 可用区域（留空=全球，支持 CN / OVERSEAS / ISO 国家码）")}</label>
                      <input
                        className="input"
                        value={step1AppGalleryRegions}
                        onChange={(e) => setStep1AppGalleryRegions(e.target.value)}
                        placeholder="GLOBAL / CN / OVERSEAS / CN,HK,SG"
                      />
                    </div>
                    <div className="field">
                      <label>{ct("AppTest 可用区域（留空=全球，支持 CN / OVERSEAS / ISO 国家码）")}</label>
                      <input
                        className="input"
                        value={step1AppTestRegions}
                        onChange={(e) => setStep1AppTestRegions(e.target.value)}
                        placeholder="GLOBAL / CN / OVERSEAS"
                      />
                    </div>
                  </div>
                  <button className="button button-primary" disabled={busy}>
                    <AxIcon name="upload" size={15} />
                    {busy ? ct("正在上传并解析安装包...") : ct("上传安装包并自动解析元数据")}
                  </button>
                </form>
              )}
            </div>
          </div>

          {app && (
            <div className="panel">
              <div className="panel-header">
                <div>
                  <h2>{ct("已解析元数据与资料微调")}</h2>
                  <p>
                    {ct("包名：{bundle} · 最低兼容：{minApi} · 版本：{version} · SHA-256：{sha}", {
                      bundle: app.bundle_name,
                      minApi: formatMinApi(app.min_api_version),
                      version: app.releases[0]?.version_name || "-",
                      sha: latestSha ? `${latestSha.slice(0, 12)}...` : "-",
                    })}
                  </p>
                </div>
                <div style={{ display: "flex", gap: 8 }}>
                  <label className="button">
                    <AxIcon name="image" size={14} />
                    {ct("更换应用图标")}
                    <input
                      type="file"
                      accept="image/png,image/jpeg,image/webp"
                      hidden
                      onChange={(e) => {
                        if (e.target.files?.length) handleUploadIconFiles(e.target.files);
                        e.target.value = "";
                      }}
                    />
                  </label>
                  <button type="button" className="button button-primary" onClick={() => setStep(2)}>
                    {ct("下一步：上传三端截图 →")}
                  </button>
                </div>
              </div>

              <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                <div style={{ display: "flex", gap: 14, alignItems: "center" }}>
                  <div className="squircle">
                    {app.icon_url ? <img src={mediaUrl(app.icon_url)} alt="icon" /> : app.name.slice(0, 1).toUpperCase()}
                  </div>
                  <div>
                    <strong style={{ fontSize: 15 }}>{app.name}</strong>
                    <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 6 }}>
                      {app.permissions.length === 0 ? (
                        <span className="ax-badge">{ct("未声明敏感权限")}</span>
                      ) : (
                        app.permissions.map((p) => (
                          <span key={p.name} className="ax-badge" title={p.name}>
                            {p.label}
                          </span>
                        ))
                      )}
                    </div>
                  </div>
                </div>

                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
                  <div className="field">
                    <label>{ct("应用名称")}</label>
                    <input className="input" value={editName} onChange={(e) => setEditName(e.target.value)} />
                  </div>
                  <div className="field">
                    <label>{ct("分类")}</label>
                    <AxSelect value={editCategory} options={categoryOptions} onChange={setEditCategory} />
                  </div>
                </div>
                <div className="field">
                  <label>{ct("一句话简介")}</label>
                  <input className="input" value={editSubtitle} onChange={(e) => setEditSubtitle(e.target.value)} />
                </div>
                <div className="field">
                  <label>{ct("应用说明（GitHub 导入时已自动拉取 README，可编辑）")}</label>
                  <textarea className="textarea" rows={5} value={editDesc} onChange={(e) => setEditDesc(e.target.value)} />
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 12 }}>
                  <div className="field">
                    <label>{ct("华为应用市场 AppGallery 链接（可选，支持详情页一键跳转）")}</label>
                    <input
                      className="input"
                      value={editAppGalleryUrl}
                      onChange={(e) => setEditAppGalleryUrl(e.target.value)}
                      placeholder="https://appgallery.huawei.com/app/detail?id=..."
                    />
                  </div>
                  <div className="field">
                    <label>{ct("华为 AppTest 邀测链接（可选，过期后可随时替换新链接）")}</label>
                    <input
                      className="input"
                      value={editAppTestUrl}
                      onChange={(e) => setEditAppTestUrl(e.target.value)}
                      placeholder="https://appgallery.huawei.com/apptest/..."
                    />
                  </div>
                  <div className="field">
                    <label>{ct("AppGallery 可用区域（留空=全球，支持 CN / OVERSEAS / ISO 国家码）")}</label>
                    <input
                      className="input"
                      value={editAppGalleryRegions}
                      onChange={(e) => setEditAppGalleryRegions(e.target.value)}
                      placeholder="GLOBAL / CN / OVERSEAS / CN,HK,SG"
                    />
                  </div>
                  <div className="field">
                    <label>{ct("AppTest 可用区域（留空=全球，支持 CN / OVERSEAS / ISO 国家码）")}</label>
                    <input
                      className="input"
                      value={editAppTestRegions}
                      onChange={(e) => setEditAppTestRegions(e.target.value)}
                      placeholder="GLOBAL / CN / OVERSEAS"
                    />
                  </div>
                </div>
                <div>
                  <button type="button" className="button" disabled={busy} onClick={handleSaveMetadata}>
                    {ct("保存应用资料与商店链接")}
                  </button>
                </div>
              </div>
            </div>
          )}
        </>
      )}

      {/* STEP 2 */}
      {step === 2 && app && (
        <>
          <div className="panel">
            <div className="panel-header">
              <div>
                <h2>{ct("详情页顶部背景图（可选 · 非必选）")}</h2>
                <p>{ct("推荐 1280×720 横图（PNG/JPG/WebP，≤ 5 MB）。若不上传，系统已自动结合应用功能与图标配色生成专属背景图。")}</p>
              </div>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
                <span className={`ax-badge ${app.hero_cover_source === "custom" ? "ax-badge-info" : "ax-badge-success"}`}>
                  {app.hero_cover_source === "custom" ? ct("自定义上传") : app.hero_cover_source === "ai" ? ct("AI 专属精绘") : ct("系统自动生成")}
                </span>
                <button type="button" className="button" disabled={busy} onClick={handleRegenerateHeroCover}>
                  <AxIcon name="refresh" size={14} />
                  {ct("重新自动生成")}
                </button>
                {app.hero_cover_source === "custom" && (
                  <button type="button" className="button" disabled={busy} onClick={handleResetHeroCover}>
                    {ct("恢复系统生成")}
                  </button>
                )}
              </div>
            </div>
            <div className="panel-body" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 16, alignItems: "center" }}>
              <div
                style={{
                  position: "relative",
                  width: "100%",
                  aspectRatio: "16 / 9",
                  borderRadius: 12,
                  overflow: "hidden",
                  border: "1px solid var(--border)",
                  background: "var(--surface-2)",
                }}
              >
                {app.hero_cover_url ? (
                  <img
                    src={mediaUrl(app.hero_cover_url)}
                    alt={ct("{name} 详情页顶部背景图", { name: app.name })}
                    style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
                  />
                ) : (
                  <div style={{ width: "100%", height: "100%", display: "grid", placeItems: "center", color: "var(--faint)", fontSize: 13 }}>
                    {ct("尚未生成背景图")}
                  </div>
                )}
              </div>

              <AxFileDropzone
                accept="image/png,image/jpeg,image/webp"
                icon="image"
                title={ct("点击或拖拽上传自定义顶部背景图（非必选）")}
                subtitle={ct("留空将保留系统自动生成图；分辨率 ≥ 480×240，推荐 1280×720 横图，≤ 5 MB")}
                onFiles={handleUploadHeroCoverFiles}
              />
            </div>
          </div>

          <div className="panel">
            <div className="panel-header">
              <div>
                <h2>{ct("Step 2 · 三端应用介绍图片（每形态最多 10 张）")}</h2>
                <p>{imageHints[imgDevice]}</p>
              </div>
              <button type="button" className="button button-primary" onClick={() => setStep(3)}>
                {ct("下一步：提交上架 →")}
              </button>
            </div>
            <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div className="ax-tabs" style={{ marginBottom: 4 }}>
                {(["phone", "tablet", "pc_2in1"] as DeviceType[]).map((d) => (
                  <button type="button" key={d} className={imgDevice === d ? "active" : ""} onClick={() => setImgDevice(d)}>
                    {tDevice(d)} ({formatNumber(app.screenshots[d]?.length || 0)}/10)
                  </button>
                ))}
              </div>

              <AxFileDropzone
                accept="image/png,image/jpeg,image/webp"
                multiple
                icon="image"
                title={ct("点击或拖拽上传{device}截图（支持多选）", { device: tDevice(imgDevice) })}
                subtitle={imageHints[imgDevice]}
                onFiles={handleUploadImageFiles}
              />

              <div className="media-strip">
                {(app.screenshots[imgDevice] || []).length === 0 ? (
                  <span style={{ color: "var(--faint)", fontSize: 13 }}>{ct("当前设备形态尚未上传截图")}</span>
                ) : (
                  app.screenshots[imgDevice].map((img) => (
                    <div key={img.id} className="media-thumb">
                      <img src={mediaUrl(img.url)} alt="shot" style={{ height: 180, display: "block" }} />
                      <div style={{ padding: "4px 8px", fontSize: 10, color: "#cbd5e1" }}>
                        {img.width}×{img.height}
                      </div>
                      <button
                        type="button"
                        className="button button-danger"
                        style={{ position: "absolute", top: 6, right: 6, height: 26, padding: "0 8px", fontSize: 11 }}
                        onClick={() => handleDeleteMedia(img.id)}
                      >
                        <AxIcon name="trash" size={12} />
                        {ct("删除")}
                      </button>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>

          <div className="panel">
            <div className="panel-header">
              <div>
                <h2>{ct("应用演示视频（可选，MP4）")}</h2>
                <p>{videoHints[vidDevice]}</p>
              </div>
              <AxSelect
                value={vidDevice}
                options={videoDeviceOptions}
                onChange={(v) => setVidDevice(v as VideoDeviceType)}
                compact
                style={{ width: 200 }}
              />
            </div>
            <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <AxFileDropzone
                accept="video/mp4"
                icon="video"
                title={ct("点击或拖拽上传应用演示视频 (MP4)")}
                subtitle={videoHints[vidDevice]}
                onFiles={handleUploadVideoFiles}
              />

              {(app.videos[vidDevice] || []).length > 0 &&
                app.videos[vidDevice].map((vid) => (
                  <div key={vid.id}>
                    <video src={mediaUrl(vid.url)} controls style={{ width: 360, borderRadius: 10, background: "#000" }} />
                    <div style={{ marginTop: 6, fontSize: 12, color: "var(--muted)", display: "flex", alignItems: "center", gap: 10 }}>
                      <span>
                        {vid.width}×{vid.height} · {vid.duration_sec}s · {formatBytes(vid.file_size)}
                      </span>
                      <button type="button" className="button button-danger" style={{ height: 26, padding: "0 8px", fontSize: 11 }} onClick={() => handleDeleteMedia(vid.id)}>
                        <AxIcon name="trash" size={12} />
                        {ct("删除")}
                      </button>
                    </div>
                  </div>
                ))}
            </div>
          </div>
        </>
      )}

      {/* STEP 3 */}
      {step === 3 && app && (
        <div className="panel">
          <div className="panel-header">
            <div>
              <h2>{ct("Step 3 · 上架前完整性检查")}</h2>
              <p>
                {canStaffPublish
                  ? ct("核验通过后即可直接发布至 Qmart 商店")
                  : ct("核验通过后即可提交至管理员审核，通过后公开上架")}
              </p>
            </div>
          </div>
          <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))", gap: 10 }}>
              <div className="stat-card" style={{ minHeight: 82 }}>
                <div className="stat-top"><span>{ct("安装包版本")}</span></div>
                <strong style={{ fontSize: 18 }}>{app.releases.length > 0 ? `v${app.releases[0].version_name}` : ct("缺失")}</strong>
              </div>
              <div className="stat-card" style={{ minHeight: 82 }}>
                <div className="stat-top"><span>{ct("应用图标")}</span></div>
                <strong style={{ fontSize: 18 }}>{app.icon_url ? ct("已就绪") : ct("默认占位")}</strong>
              </div>
              <div className="stat-card" style={{ minHeight: 82 }}>
                <div className="stat-top"><span>{ct("详情顶部背景图")}</span></div>
                <strong style={{ fontSize: 18 }}>
                  {app.hero_cover_source === "custom"
                    ? ct("自定义已上传")
                    : app.hero_cover_url
                    ? ct("系统已自动生成")
                    : ct("提交时自动生成")}
                </strong>
              </div>
              <div className="stat-card" style={{ minHeight: 82 }}>
                <div className="stat-top"><span>{ct("三端截图总数")}</span></div>
                <strong style={{ fontSize: 18 }}>
                  {totalImages > 0 ? ct("{count} 张", { count: formatNumber(totalImages) }) : ct("至少 1 张")}
                </strong>
              </div>
              <div className="stat-card" style={{ minHeight: 82 }}>
                <div className="stat-top"><span>{ct("权限提取")}</span></div>
                <strong style={{ fontSize: 18 }}>{ct("{count} 项", { count: formatNumber(app.permissions.length) })}</strong>
              </div>
            </div>

            {canStaffPublish && (
              <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
                <AxSwitch
                  checked={publishFeatured}
                  onChange={setPublishFeatured}
                  label={ct("设为首页精选推荐")}
                  description={ct("置顶展示在 Qmart 应用商店首页")}
                />
                {isAdmin && app.github_repo && (
                  <AxSwitch
                    checked={trustedAutoPublish}
                    onChange={setTrustedAutoPublish}
                    label={ct("设为可信 GitHub 源")}
                    description={ct("后续新 Release 自动同步上线")}
                  />
                )}
              </div>
            )}

            <div style={{ display: "flex", gap: 10 }}>
              <button type="button" className="button" onClick={() => setStep(2)}>
                {ct("← 返回修改素材")}
              </button>
              <button
                type="button"
                className="button button-primary"
                disabled={busy || app.releases.length === 0 || (!canStaffPublish && totalImages === 0)}
                onClick={handleSubmitOrPublish}
              >
                {busy ? ct("处理中...") : canStaffPublish ? ct("立即发布到 Qmart 商店") : ct("提交管理员审核上架")}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
