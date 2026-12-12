"use client";

/**
 * Qmart Open Core — Editorial Explore Feed Curation & Ordering Panel (`ExploreCuratorPanel`).
 *
 * Role & Architecture:
 * - Used by both super admins and Community Volunteers (`require_staff`) to author, schedule,
 *   drag-and-drop reorder, and publish editorial Explore cards (`today` vs `history_7d` buckets).
 * - Supports all 10 editorial card layouts, cover uploads, associated app selection, and live
 *   story HTML editing; server-side HTML sanitization and sandboxed iframe rendering protect readers.
 */

import React, { useEffect, useMemo, useState } from "react";
import { apiFetch, AppSummary, mediaUrl } from "@/lib/api";
import { useConsoleI18n } from "@/lib/consoleI18n";
import { useI18n } from "@/lib/i18n";
import { AxFileDropzone, AxIcon, AxSelect, AxSwitch, SelectOption } from "./UiControls";
import SearchableAppPicker from "./SearchableAppPicker";

export interface ExploreCardItem {
  id: number;
  card_type: string;
  eyebrow: string;
  title: string;
  subtitle: string;
  cover_url?: string | null;
  accent_color: string;
  target_devices: string[];
  app_ids: number[];
  apps: AppSummary[];
  action_label: string;
  action_target: string;
  story_html?: string | null;
  sort_order: number;
  is_published: boolean;
  published_at?: string | null;
  age_days?: number;
  feed_bucket?: "today" | "history_7d" | "archived" | "unpublished";
  source?: "curated" | "algorithmic";
  display_position?: number | null;
  section_position?: number | null;
  has_manual_order?: boolean;
}

type LiveSection = "today" | "history_7d";
type FilterTab = "live" | "today" | "history_7d" | "hidden" | "all";

export default function ExploreCuratorPanel({
  token,
  publishedApps,
}: {
  token: string;
  publishedApps: AppSummary[];
}) {
  const { locale } = useI18n();
  const { ct, formatDateTime, formatNumber } = useConsoleI18n();

  const [cards, setCards] = useState<ExploreCardItem[]>([]);
  const [activeTab, setActiveTab] = useState<FilterTab>("live");
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  // Create form state
  const [cardType, setCardType] = useState("hero_story");
  const [eyebrow, setEyebrow] = useState(() => ct("今日编辑精选"));
  const [title, setTitle] = useState("");
  const [subtitle, setSubtitle] = useState("");
  const [selectedAppIds, setSelectedAppIds] = useState<number[]>([]);
  const [sortOrder, setSortOrder] = useState("1");
  const [isPublished, setIsPublished] = useState(true);

  // Per-card UI state
  const [expandedEditIds, setExpandedEditIds] = useState<Record<number, boolean>>({});
  const [editingStoryCardId, setEditingStoryCardId] = useState<number | null>(null);
  const [storyDraft, setStoryDraft] = useState("");
  const [posDrafts, setPosDrafts] = useState<Record<number, string>>({});

  // Drag-and-drop state
  const [draggingCardId, setDraggingCardId] = useState<number | null>(null);
  const [dragOverKey, setDragOverKey] = useState<string | null>(null);

  const cardTypeOptions = useMemo<SelectOption[]>(
    () => [
      {
        value: "hero_story",
        label: ct("1. 今日焦点故事大卡 (Hero Story)"),
        description: ct("全出血大图 + 单品底部毛玻璃入口条（AppGallery / App Store Today 风格）"),
      },
      {
        value: "hero_multi_dock",
        label: ct("2. 一周精选多图标大卡 (App of the Week)"),
        description: ct("AppGallery 招牌「App 一星期」全出血插画 + 底部 5 应用图标横排托盘"),
      },
      {
        value: "spotlight_app",
        label: ct("3. 重磅单品聚焦卡 (Spotlight Banner)"),
        description: ct("AppGallery「万宗紫微」氛围模糊底 + 居中大图标 + 底部毛玻璃直达按钮"),
      },
      {
        value: "screenshot_showcase",
        label: ct("4. 沉浸截图画廊卡 (Screenshot Showcase)"),
        description: ct("Apple App Store 重磅单品卡，探索页直接横滑预览多张应用高清截图"),
      },
      {
        value: "app_list_shelf",
        label: ct("5. 精选专题清单卡 (Curated List)"),
        description: ct("AppGallery「本周新鲜应用」圆角白卡，纵向排列 3–5 款精选应用"),
      },
      {
        value: "collection_grid",
        label: ct("6. 多应用图标合集卡 (Icon Collection)"),
        description: ct("AppGallery「本月最佳」暖色调合集卡 + 底部图标矩阵托盘"),
      },
      {
        value: "horizontal_carousel",
        label: ct("7. 横向推荐滑轨 (Featured Shelf)"),
        description: ct("AppGallery 经典横向滑动推荐栏，展示多款应用卡片与预览图"),
      },
      {
        value: "two_column_pair",
        label: ct("8. 双星并排对卡 (Two-Column Pair)"),
        description: ct("左右双列大图标视觉对卡，一次并排推荐 2 款核心精品应用"),
      },
      {
        value: "rank_chart",
        label: ct("9. 热门排行榜卡片 (Top Charts)"),
        description: ct("带 1/2/3 金银铜排名的热门装机与社区关注榜单"),
      },
      {
        value: "editorial_banner",
        label: ct("10. 活动 / 生态横幅卡 (Editorial Banner)"),
        description: ct("全幅图文渐变横幅，支持跳转专题、应用或开发者上传入口"),
      },
    ],
    [ct]
  );

  const cardTypeLabel = useMemo<Record<string, string>>(
    () => Object.fromEntries(cardTypeOptions.map((o) => [o.value, o.label.split(" (")[0]])),
    [cardTypeOptions]
  );

  const syncCardsState = (list: ExploreCardItem[]) => {
    setCards(list);
    const nextPos: Record<number, string> = {};
    for (const c of list) {
      if (c.section_position != null) {
        nextPos[c.id] = String(c.section_position);
      } else {
        nextPos[c.id] = String(c.sort_order);
      }
    }
    setPosDrafts(nextPos);
  };

  const loadCards = async (isCancelled?: () => boolean) => {
    const list = await apiFetch<ExploreCardItem[]>(
      `/api/v1/admin/explore/cards?lang=${encodeURIComponent(locale)}`,
      {},
      token
    );
    if (isCancelled?.()) return;
    syncCardsState(list);
  };

  useEffect(() => {
    let cancelled = false;
    loadCards(() => cancelled).catch((err) => {
      if (cancelled) return;
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("加载探索推荐卡片失败") });
    });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, locale]);

  const todayCards = useMemo(
    () => cards.filter((c) => c.feed_bucket === "today"),
    [cards]
  );
  const historyCards = useMemo(
    () => cards.filter((c) => c.feed_bucket === "history_7d"),
    [cards]
  );
  const hiddenCards = useMemo(
    () => cards.filter((c) => c.feed_bucket === "archived" || c.feed_bucket === "unpublished"),
    [cards]
  );

  const liveCount = todayCards.length + historyCards.length;
  const curatedTodayCount = todayCards.filter((c) => c.source !== "algorithmic").length;
  const algoTodayCount = todayCards.filter((c) => c.source === "algorithmic").length;
  const hasAlgoOverrides = cards.some(
    (c) =>
      c.source === "algorithmic" &&
      (c.has_manual_order || !c.is_published || c.feed_bucket === "history_7d")
  );

  const applyReorder = async (
    nextTodayIds: number[],
    nextHistoryIds: number[],
    successMessage: string
  ) => {
    setBusy(true);
    setMsg(null);
    try {
      const updated = await apiFetch<ExploreCardItem[]>(
        "/api/v1/admin/explore/reorder",
        {
          method: "POST",
          body: JSON.stringify({
            today_ids: nextTodayIds,
            history_ids: nextHistoryIds,
            lang: locale,
          }),
        },
        token
      );
      syncCardsState(updated);
      setMsg({ type: "success", text: successMessage });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("调整顺序失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleMoveInSection = async (
    card: ExploreCardItem,
    section: LiveSection,
    direction: -1 | 1
  ) => {
    const tIds = todayCards.map((c) => c.id);
    const hIds = historyCards.map((c) => c.id);
    const list = section === "today" ? [...tIds] : [...hIds];
    const idx = list.indexOf(card.id);
    const nextIdx = idx + direction;
    if (idx < 0 || nextIdx < 0 || nextIdx >= list.length) return;
    [list[idx], list[nextIdx]] = [list[nextIdx], list[idx]];
    await applyReorder(
      section === "today" ? list : tIds,
      section === "history_7d" ? list : hIds,
      direction < 0
        ? ct("已上移「{title}」", { title: card.title })
        : ct("已下移「{title}」", { title: card.title })
    );
  };

  const handleJumpToSectionPosition = async (card: ExploreCardItem, section: LiveSection) => {
    const tIds = todayCards.map((c) => c.id);
    const hIds = historyCards.map((c) => c.id);
    const list = section === "today" ? [...tIds] : [...hIds];
    const parsed = Number(posDrafts[card.id]);
    if (!Number.isFinite(parsed) || parsed < 1) {
      setMsg({ type: "error", text: ct("请输入有效的正整数位次") });
      return;
    }
    const targetIdx = Math.max(0, Math.min(list.length - 1, Math.round(parsed) - 1));
    const currentIdx = list.indexOf(card.id);
    if (currentIdx < 0) return;
    list.splice(currentIdx, 1);
    list.splice(targetIdx, 0, card.id);
    await applyReorder(
      section === "today" ? list : tIds,
      section === "history_7d" ? list : hIds,
      section === "today"
        ? ct("已将「{title}」移至今日第 {pos} 位", {
            title: card.title,
            pos: formatNumber(targetIdx + 1),
          })
        : ct("已将「{title}」移至历史区第 {pos} 位", {
            title: card.title,
            pos: formatNumber(targetIdx + 1),
          })
    );
  };

  const handlePinToSectionTop = async (card: ExploreCardItem, targetSection: LiveSection) => {
    const tIds = todayCards.map((c) => c.id).filter((id) => id !== card.id);
    const hIds = historyCards.map((c) => c.id).filter((id) => id !== card.id);
    if (targetSection === "today") {
      tIds.unshift(card.id);
      await applyReorder(
        tIds,
        hIds,
        ct("已将「{title}」置顶至今日探索页第 1 位", { title: card.title })
      );
    } else {
      hIds.unshift(card.id);
      await applyReorder(
        tIds,
        hIds,
        ct("已将「{title}」移至历史推荐第 1 位", { title: card.title })
      );
    }
  };

  const handleDropOnCard = async (targetCardId: number, targetSection: LiveSection) => {
    const srcId = draggingCardId;
    setDraggingCardId(null);
    setDragOverKey(null);
    if (srcId === null || srcId === targetCardId) return;

    const srcCard = cards.find((c) => c.id === srcId);
    const tIds = todayCards.map((c) => c.id).filter((id) => id !== srcId);
    const hIds = historyCards.map((c) => c.id).filter((id) => id !== srcId);

    const targetList = targetSection === "today" ? tIds : hIds;
    const targetIdx = targetList.indexOf(targetCardId);
    if (targetIdx < 0) {
      targetList.push(srcId);
    } else {
      targetList.splice(targetIdx, 0, srcId);
    }

    await applyReorder(
      tIds,
      hIds,
      ct("已更新「{title}」在探索页的展示顺序", { title: srcCard?.title || `#${srcId}` })
    );
  };

  const handleDropOnSectionEnd = async (targetSection: LiveSection) => {
    const srcId = draggingCardId;
    setDraggingCardId(null);
    setDragOverKey(null);
    if (srcId === null) return;

    const srcCard = cards.find((c) => c.id === srcId);
    const tIds = todayCards.map((c) => c.id).filter((id) => id !== srcId);
    const hIds = historyCards.map((c) => c.id).filter((id) => id !== srcId);

    if (targetSection === "today") {
      tIds.push(srcId);
    } else {
      hIds.push(srcId);
    }

    await applyReorder(
      tIds,
      hIds,
      ct("已更新「{title}」在探索页的展示顺序", { title: srcCard?.title || `#${srcId}` })
    );
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    setBusy(true);
    try {
      const parsedSort = Number(sortOrder);
      await apiFetch<ExploreCardItem>(
        "/api/v1/admin/explore/cards",
        {
          method: "POST",
          body: JSON.stringify({
            card_type: cardType,
            eyebrow,
            title,
            subtitle,
            app_ids: selectedAppIds,
            target_devices: ["phone", "tablet", "pc_2in1"],
            sort_order: Number.isFinite(parsedSort) && parsedSort >= 0 ? Math.min(9999, Math.round(parsedSort)) : 1,
            is_published: isPublished,
          }),
        },
        token
      );
      setTitle("");
      setSubtitle("");
      setSelectedAppIds([]);
      setShowCreateForm(false);
      await loadCards();
      setMsg({ type: "success", text: ct("探索页推荐卡片已创建，鸿蒙客户端刷新即可立即展示！") });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("创建失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleUploadCover = async (cardId: number, files: FileList) => {
    if (!files[0]) return;
    setBusy(true);
    setMsg(null);
    try {
      const fd = new FormData();
      fd.append("file", files[0]);
      await apiFetch(`/api/v1/admin/explore/cards/${cardId}/cover`, { method: "POST", body: fd }, token);
      await loadCards();
      setMsg({ type: "success", text: ct("卡片封面图已上传") });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("封面上传失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleTogglePublish = async (card: ExploreCardItem) => {
    setBusy(true);
    setMsg(null);
    try {
      await apiFetch(
        `/api/v1/admin/explore/cards/${card.id}`,
        { method: "PATCH", body: JSON.stringify({ is_published: !card.is_published }) },
        token
      );
      await loadCards();
      const isAlgo = card.source === "algorithmic";
      setMsg({
        type: "success",
        text: card.is_published
          ? isAlgo
            ? ct("已隐藏系统推荐卡「{title}」（可随时在归档与未展示中恢复）", { title: card.title })
            : ct("已下架「{title}」（后台保留历史数据）", { title: card.title })
          : isAlgo
            ? ct("已恢复显示系统推荐卡「{title}」", { title: card.title })
            : ct("已上架「{title}」至今日探索推荐", { title: card.title }),
      });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("操作失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleResetAlgoDefaults = async () => {
    setBusy(true);
    setMsg(null);
    try {
      const updated = await apiFetch<ExploreCardItem[]>(
        `/api/v1/admin/explore/algo-slots/reset?lang=${encodeURIComponent(locale)}`,
        { method: "POST" },
        token
      );
      syncCardsState(updated);
      setMsg({ type: "success", text: ct("已恢复系统自动推荐卡片的默认顺序与显示状态") });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("恢复失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleSaveStoryHtml = async (card: ExploreCardItem) => {
    setBusy(true);
    setMsg(null);
    try {
      await apiFetch(
        `/api/v1/admin/explore/cards/${card.id}`,
        { method: "PATCH", body: JSON.stringify({ story_html: storyDraft }) },
        token
      );
      setEditingStoryCardId(null);
      await loadCards();
      setMsg({ type: "success", text: ct("已保存「{title}」的故事页 HTML 详情", { title: card.title }) });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("保存故事详情失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleUpdateCardApps = async (card: ExploreCardItem, nextIds: number[]) => {
    setBusy(true);
    try {
      await apiFetch(
        `/api/v1/admin/explore/cards/${card.id}`,
        { method: "PATCH", body: JSON.stringify({ app_ids: nextIds }) },
        token
      );
      await loadCards();
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("更新关联应用失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (card: ExploreCardItem) => {
    if (!window.confirm(ct("确认删除探索卡片「{title}」吗？此操作不可撤销。", { title: card.title }))) {
      return;
    }
    setBusy(true);
    setMsg(null);
    try {
      await apiFetch(`/api/v1/admin/explore/cards/${card.id}`, { method: "DELETE" }, token);
      await loadCards();
      setMsg({ type: "success", text: ct("已删除探索卡片「{title}」", { title: card.title }) });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("删除失败") });
    } finally {
      setBusy(false);
    }
  };

  const bucketBadge = (card: ExploreCardItem) => {
    const bucket = card.feed_bucket || (card.is_published ? "today" : "unpublished");
    const isAlgo = card.source === "algorithmic";
    if (bucket === "today") {
      return <span className="ax-badge ax-badge-success"><i />{ct("今日推荐")}</span>;
    }
    if (bucket === "history_7d") {
      return (
        <span className="ax-badge ax-badge-info">
          <i />
          {isAlgo
            ? ct("历史推荐")
            : ct("近 7 日历史 · {days} 天前", { days: formatNumber(card.age_days || 1) })}
        </span>
      );
    }
    if (bucket === "archived") {
      return (
        <span className="ax-badge ax-badge-warning">
          <i />
          {ct("已归档 · {days} 天前（App 隐藏）", { days: formatNumber(card.age_days || 8) })}
        </span>
      );
    }
    return <span className="ax-badge"><i />{isAlgo ? ct("系统已隐藏") : ct("已下架")}</span>;
  };

  const storyPreviewHref = (card: ExploreCardItem) => {
    const slugs = card.apps.map((a) => a.slug).filter(Boolean).join(",");
    const qs = new URLSearchParams();
    if (slugs) qs.set("slugs", slugs);
    if (card.title) qs.set("title", card.title);
    const suffix = qs.toString();
    return `/explore/${card.id}${suffix ? `?${suffix}` : ""}`;
  };

  const renderCardRow = (card: ExploreCardItem, liveSection: LiveSection | null, indexInSection: number, sectionTotal: number) => {
    const isAlgo = card.source === "algorithmic";
    const isExpanded = Boolean(expandedEditIds[card.id]);
    const thumbSrc = card.cover_url || card.apps[0]?.icon_url || null;
    const dragKey = liveSection ? `${liveSection}:${card.id}` : "";
    const isDragOver = Boolean(dragKey && dragOverKey === dragKey && draggingCardId !== card.id);
    const appNamesPreview = card.apps.slice(0, 4).map((a) => a.name).join("、");

    return (
      <div
        key={`${card.id}:${liveSection || card.feed_bucket}`}
        draggable={Boolean(liveSection) && !busy}
        onDragStart={(e) => {
          if (!liveSection) return;
          setDraggingCardId(card.id);
          e.dataTransfer.effectAllowed = "move";
          try {
            e.dataTransfer.setData("text/plain", String(card.id));
          } catch {
            // ignore
          }
        }}
        onDragOver={(e) => {
          if (!liveSection || draggingCardId === null) return;
          e.preventDefault();
          e.dataTransfer.dropEffect = "move";
          if (dragOverKey !== dragKey) setDragOverKey(dragKey);
        }}
        onDragLeave={() => {
          if (dragOverKey === dragKey) setDragOverKey(null);
        }}
        onDrop={(e) => {
          if (!liveSection) return;
          e.preventDefault();
          handleDropOnCard(card.id, liveSection);
        }}
        onDragEnd={() => {
          setDraggingCardId(null);
          setDragOverKey(null);
        }}
        style={{
          border: isDragOver
            ? "2px dashed var(--blue)"
            : liveSection === "today"
              ? "1px solid color-mix(in srgb, var(--blue) 35%, var(--border))"
              : "1px solid var(--border)",
          borderRadius: 10,
          padding: 12,
          background: draggingCardId === card.id ? "var(--surface)" : "var(--surface-2)",
          opacity: draggingCardId === card.id ? 0.55 : 1,
          display: "flex",
          flexDirection: "column",
          gap: 10,
          transition: "border-color 0.15s ease, opacity 0.15s ease",
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-start",
            gap: 12,
            flexWrap: "wrap",
          }}
        >
          {/* Left: Rank + Drag Handle + Thumbnail + Metadata */}
          <div style={{ display: "flex", alignItems: "flex-start", gap: 10, flex: "1 1 340px", minWidth: 0 }}>
            {liveSection && (
              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  justifyContent: "center",
                  minWidth: 52,
                  padding: "6px 6px",
                  borderRadius: 8,
                  background: liveSection === "today" ? "rgba(10, 89, 247, 0.10)" : "rgba(100, 116, 139, 0.12)",
                  border: liveSection === "today" ? "1px solid rgba(10, 89, 247, 0.25)" : "1px solid var(--border)",
                  cursor: busy ? "default" : "grab",
                  userSelect: "none",
                  flexShrink: 0,
                }}
                title={ct("按住拖拽可调整探索页顺序")}
              >
                <span style={{ fontSize: 11, color: "var(--muted)", lineHeight: 1 }}>⋮⋮</span>
                <strong
                  style={{
                    fontSize: 15,
                    lineHeight: 1.2,
                    marginTop: 2,
                    color: liveSection === "today" ? "var(--blue)" : "var(--text)",
                  }}
                >
                  #{formatNumber(card.display_position || indexInSection + 1)}
                </strong>
                <span style={{ fontSize: 10, color: "var(--muted)", marginTop: 1, whiteSpace: "nowrap" }}>
                  {liveSection === "today"
                    ? ct("今日 {pos}", { pos: formatNumber(indexInSection + 1) })
                    : ct("历史 {pos}", { pos: formatNumber(indexInSection + 1) })}
                </span>
              </div>
            )}

            {/* Cover / Icon thumbnail */}
            <div
              style={{
                width: 54,
                height: 54,
                borderRadius: 10,
                overflow: "hidden",
                flexShrink: 0,
                background: card.accent_color || "#0A59F7",
                border: "1px solid var(--border)",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                color: "#fff",
                fontWeight: 700,
                fontSize: 16,
              }}
            >
              {thumbSrc ? (
                <img
                  src={mediaUrl(thumbSrc)}
                  alt={card.title}
                  style={{ width: "100%", height: "100%", objectFit: "cover" }}
                />
              ) : (
                (card.title || "Q").slice(0, 1).toUpperCase()
              )}
            </div>

            {/* Badges + Title + Apps */}
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                {isAlgo ? (
                  <span
                    className="ax-badge"
                    style={{
                      background: "rgba(124, 58, 237, 0.12)",
                      color: "#7C3AED",
                      borderColor: "rgba(124, 58, 237, 0.28)",
                      fontWeight: 600,
                    }}
                  >
                    {ct("系统自动推荐")}
                  </span>
                ) : (
                  <span className="ax-badge ax-badge-info">{ct("人工编排")}</span>
                )}
                <span className="ax-badge">{cardTypeLabel[card.card_type] || card.card_type}</span>
                {bucketBadge(card)}
                {!isAlgo && card.published_at && (
                  <span style={{ fontSize: 11.5, color: "var(--muted)" }}>
                    {ct("发布于 {time}", {
                      time: formatDateTime(card.published_at, { timeZone: "Asia/Shanghai" }),
                    })}
                  </span>
                )}
              </div>
              <strong
                style={{
                  display: "block",
                  marginTop: 5,
                  fontSize: 14.5,
                  lineHeight: 1.35,
                  wordBreak: "break-word",
                }}
              >
                {card.eyebrow ? `${card.eyebrow} · ` : ""}
                {card.title}
              </strong>
              {card.subtitle && (
                <div
                  style={{
                    fontSize: 12,
                    color: "var(--muted)",
                    marginTop: 2,
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                    whiteSpace: "nowrap",
                  }}
                  title={card.subtitle}
                >
                  {card.subtitle}
                </div>
              )}
              {card.apps.length > 0 && (
                <div style={{ fontSize: 11.5, color: "var(--muted)", marginTop: 3 }}>
                  {ct("关联应用（{count} 款）：", { count: formatNumber(card.apps.length) })}
                  <span style={{ color: "var(--text)" }}>{appNamesPreview}</span>
                  {card.apps.length > 4 ? " …" : ""}
                </div>
              )}
            </div>
          </div>

          {/* Right: Order & Lifecycle Controls */}
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center", justifyContent: "flex-end" }}>
            {liveSection ? (
              <>
                <div style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                  <input
                    className="input"
                    type="number"
                    min={1}
                    max={sectionTotal}
                    style={{ width: 58, height: 30, padding: "0 6px", fontSize: 12, textAlign: "center" }}
                    value={posDrafts[card.id] ?? String(indexInSection + 1)}
                    onChange={(e) => setPosDrafts((prev) => ({ ...prev, [card.id]: e.target.value }))}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        e.preventDefault();
                        handleJumpToSectionPosition(card, liveSection);
                      }
                    }}
                    title={ct("输入当前分区内的目标位次（1 为第 1 位）")}
                  />
                  <button
                    type="button"
                    className="button"
                    style={{ height: 30, padding: "0 8px", fontSize: 12 }}
                    disabled={busy}
                    onClick={() => handleJumpToSectionPosition(card, liveSection)}
                  >
                    {ct("移至此位")}
                  </button>
                </div>

                <button
                  type="button"
                  className="button"
                  style={{ height: 30, padding: "0 8px", fontSize: 12 }}
                  disabled={busy || indexInSection <= 0}
                  onClick={() => handleMoveInSection(card, liveSection, -1)}
                  title={ct("上移一位")}
                >
                  {ct("↑ 上移")}
                </button>
                <button
                  type="button"
                  className="button"
                  style={{ height: 30, padding: "0 8px", fontSize: 12 }}
                  disabled={busy || indexInSection >= sectionTotal - 1}
                  onClick={() => handleMoveInSection(card, liveSection, 1)}
                  title={ct("下移一位")}
                >
                  {ct("↓ 下移")}
                </button>

                {liveSection === "today" ? (
                  <>
                    {indexInSection > 0 && (
                      <button
                        type="button"
                        className="button button-primary"
                        style={{ height: 30, padding: "0 9px", fontSize: 12 }}
                        disabled={busy}
                        onClick={() => handlePinToSectionTop(card, "today")}
                      >
                        {ct("置顶第 1 位")}
                      </button>
                    )}
                    <button
                      type="button"
                      className="button"
                      style={{ height: 30, padding: "0 9px", fontSize: 12 }}
                      disabled={busy}
                      onClick={() => handlePinToSectionTop(card, "history_7d")}
                      title={ct("移入历史推荐区（可随时再移回今日）")}
                    >
                      {ct("移至历史区")}
                    </button>
                  </>
                ) : (
                  <>
                    {indexInSection > 0 && (
                      <button
                        type="button"
                        className="button"
                        style={{ height: 30, padding: "0 9px", fontSize: 12 }}
                        disabled={busy}
                        onClick={() => handlePinToSectionTop(card, "history_7d")}
                      >
                        {ct("历史置顶")}
                      </button>
                    )}
                    <button
                      type="button"
                      className="button button-primary"
                      style={{ height: 30, padding: "0 9px", fontSize: 12 }}
                      disabled={busy}
                      onClick={() => handlePinToSectionTop(card, "today")}
                    >
                      {ct("置顶今日第1位")}
                    </button>
                  </>
                )}

                <button
                  type="button"
                  className="button"
                  style={{ height: 30, padding: "0 9px", fontSize: 12 }}
                  disabled={busy}
                  onClick={() => handleTogglePublish(card)}
                >
                  {isAlgo ? ct("隐藏") : ct("下架")}
                </button>
              </>
            ) : (
              <>
                <button
                  type="button"
                  className="button button-primary"
                  style={{ height: 30, padding: "0 9px", fontSize: 12 }}
                  disabled={busy}
                  onClick={() => handlePinToSectionTop(card, "today")}
                >
                  {ct("上架到今日")}
                </button>
                <button
                  type="button"
                  className="button"
                  style={{ height: 30, padding: "0 9px", fontSize: 12 }}
                  disabled={busy}
                  onClick={() => handlePinToSectionTop(card, "history_7d")}
                >
                  {ct("恢复到历史区")}
                </button>
              </>
            )}

            <a
              href={storyPreviewHref(card)}
              target="_blank"
              rel="noreferrer"
              className="button"
              style={{ height: 30, padding: "0 9px", fontSize: 12 }}
            >
              {ct("预览故事页")}
            </a>

            {!isAlgo && (
              <button
                type="button"
                className="button"
                style={{ height: 30, padding: "0 9px", fontSize: 12 }}
                onClick={() =>
                  setExpandedEditIds((prev) => ({ ...prev, [card.id]: !prev[card.id] }))
                }
              >
                {isExpanded ? ct("收起编辑") : ct("编辑内容")}
              </button>
            )}
          </div>
        </div>

        {/* Expandable content editor for curated DB cards */}
        {!isAlgo && isExpanded && (
          <div
            style={{
              borderTop: "1px solid var(--border)",
              paddingTop: 12,
              display: "flex",
              flexDirection: "column",
              gap: 12,
            }}
          >
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
              <button
                type="button"
                className="button"
                onClick={() => {
                  if (editingStoryCardId === card.id) {
                    setEditingStoryCardId(null);
                  } else {
                    setEditingStoryCardId(card.id);
                    setStoryDraft(card.story_html || "");
                  }
                }}
              >
                {editingStoryCardId === card.id
                  ? ct("收起故事编辑")
                  : card.story_html
                    ? ct("编辑故事 HTML")
                    : ct("补写故事 HTML")}
              </button>
              <button
                type="button"
                className="button button-danger"
                disabled={busy}
                onClick={() => handleDelete(card)}
              >
                <AxIcon name="trash" size={14} />
                {ct("删除")}
              </button>
            </div>

            {editingStoryCardId === card.id && (
              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  gap: 8,
                  padding: 12,
                  borderRadius: 10,
                  background: "var(--surface)",
                  border: "1px solid var(--border)",
                }}
              >
                <div style={{ fontSize: 12, color: "var(--muted)" }}>
                  {ct("支持 HTML 富文本，以及动态占位符：")}{" "}
                  <code>{"{{APP_SHOTS:slug}}"}</code>
                  {" · "}
                  <code>{"{{APP_CARD:slug}}"}</code>
                  {" · "}
                  <code>{"{{DEV_UPLOAD_CTA}}"}</code>
                </div>
                <textarea
                  className="input"
                  rows={10}
                  style={{
                    fontFamily: "ui-monospace, SFMono-Regular, monospace",
                    fontSize: 12,
                    height: "auto",
                    padding: 10,
                  }}
                  value={storyDraft}
                  onChange={(e) => setStoryDraft(e.target.value)}
                  placeholder={ct("输入该探索卡片的杂志风富文本故事 HTML…")}
                />
                <div style={{ display: "flex", gap: 8 }}>
                  <button
                    type="button"
                    className="button button-primary"
                    disabled={busy}
                    onClick={() => handleSaveStoryHtml(card)}
                  >
                    {ct("保存故事详情")}
                  </button>
                  <button
                    type="button"
                    className="button"
                    onClick={() => setEditingStoryCardId(null)}
                  >
                    {ct("取消")}
                  </button>
                </div>
              </div>
            )}

            {publishedApps.length > 0 && card.card_type !== "editorial_banner" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                <span style={{ fontSize: 12, color: "var(--muted)", fontWeight: 600 }}>
                  {ct("关联应用（已选 {count} 款）：", { count: formatNumber(card.app_ids.length) })}
                </span>
                <SearchableAppPicker
                  apps={publishedApps}
                  selectedIds={card.app_ids}
                  onChange={(nextIds) => handleUpdateCardApps(card, nextIds)}
                  multiple={true}
                  disabled={busy}
                  compact={true}
                  placeholder={ct("搜索应用名称 / 包名以添加或取消关联...")}
                  emptySelectedHint={ct("未手动关联时将自动展示精选应用")}
                />
              </div>
            )}

            {card.cover_url && (
              <img
                src={mediaUrl(card.cover_url)}
                alt="cover"
                style={{ maxHeight: 140, borderRadius: 8, objectFit: "cover", alignSelf: "flex-start" }}
              />
            )}

            <AxFileDropzone
              accept="image/png,image/jpeg,image/webp"
              icon="image"
              title={
                card.cover_url
                  ? ct("更换卡片背景封面图")
                  : ct("上传卡片背景封面图（可选，Hero Story 推荐 16:9 横图）")
              }
              subtitle={ct("PNG / JPG / WebP，≤ 5 MB")}
              onFiles={(files) => handleUploadCover(card.id, files)}
            />
          </div>
        )}
      </div>
    );
  };

  const showTodaySection = activeTab === "live" || activeTab === "today" || activeTab === "all";
  const showHistorySection = activeTab === "live" || activeTab === "history_7d" || activeTab === "all";
  const showHiddenSection = activeTab === "hidden" || activeTab === "all";

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

      {/* Main Explore Live Order Manager Panel */}
      <div className="panel">
        <div className="panel-header" style={{ flexWrap: "wrap", gap: 12 }}>
          <div style={{ flex: "1 1 420px" }}>
            <h2>
              {ct("探索页全部卡片顺序管理（当前展示 {live} 张 · 历史与系统推荐全可见）", {
                live: formatNumber(liveCount),
              })}
            </h2>
            <p>
              <strong>
                {ct("以下顺序与鸿蒙 App 及网页端探索页从上到下 1:1 完全一致（#1 → #{total}）。", {
                  total: formatNumber(liveCount),
                })}
              </strong>{" "}
              {ct("包含人工编排卡片、系统自动推荐卡片以及近 7 日历史卡片；支持拖拽排序、↑/↓ 调整、输入目标位次及跨区移动。")}
            </p>
          </div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
            {hasAlgoOverrides && (
              <button
                type="button"
                className="button"
                disabled={busy}
                onClick={handleResetAlgoDefaults}
              >
                {ct("恢复系统推荐默认")}
              </button>
            )}
            <button
              type="button"
              className="button button-primary"
              onClick={() => setShowCreateForm((v) => !v)}
            >
              <AxIcon name="plus" size={15} />
              {showCreateForm ? ct("收起新建表单") : ct("新建探索推荐卡片")}
            </button>
          </div>
        </div>

        {/* Collapsible Create Form */}
        {showCreateForm && (
          <div
            style={{
              padding: "16px 20px",
              borderBottom: "1px solid var(--border)",
              background: "var(--surface-2)",
            }}
          >
            <div style={{ marginBottom: 12 }}>
              <strong style={{ fontSize: 15 }}>
                {ct("新建探索页推荐组件（AppGallery / Apple App Store 风格）")}
              </strong>
              <div style={{ fontSize: 12.5, color: "var(--muted)", marginTop: 2 }}>
                {ct("支持 10 种模块化推荐卡片，发布后实时下发至鸿蒙原生端「探索」页面")}
              </div>
            </div>
            <form onSubmit={handleCreate} style={{ maxWidth: 740 }}>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 150px", gap: 12 }}>
                <div className="field">
                  <label>{ct("推荐组件样式")}</label>
                  <AxSelect value={cardType} options={cardTypeOptions} onChange={setCardType} />
                </div>
                <div className="field">
                  <label>{ct("排序权重（越小越靠前）")}</label>
                  <input
                    className="input"
                    type="number"
                    min={0}
                    max={9999}
                    value={sortOrder}
                    onChange={(e) => setSortOrder(e.target.value)}
                  />
                </div>
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "220px 1fr", gap: 12 }}>
                <div className="field">
                  <label>{ct("眉标 (Eyebrow)")}</label>
                  <input
                    className="input"
                    value={eyebrow}
                    onChange={(e) => setEyebrow(e.target.value)}
                    placeholder={ct("如 今日编辑精选 / 本周新锐")}
                  />
                </div>
                <div className="field">
                  <label>{ct("卡片主标题")}</label>
                  <input
                    className="input"
                    required
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    placeholder={ct("如 鸿蒙 PC 与平板必备效率神器")}
                  />
                </div>
              </div>

              <div className="field">
                <label>{ct("副标题 / 推荐导语")}</label>
                <input
                  className="input"
                  value={subtitle}
                  onChange={(e) => setSubtitle(e.target.value)}
                  placeholder={ct("简短介绍为何推荐该应用或专题")}
                />
              </div>

              <div className="field">
                <label>
                  {ct("关联已上架应用（输入名称或包名搜索添加，已选 {count} 款）", {
                    count: formatNumber(selectedAppIds.length),
                  })}
                </label>
                <SearchableAppPicker
                  apps={publishedApps}
                  selectedIds={selectedAppIds}
                  onChange={setSelectedAppIds}
                  multiple={true}
                  disabled={busy}
                  placeholder={ct("输入应用名称、包名、分类或开发者筛选添加...")}
                  emptySelectedHint={ct("暂未关联应用（留空时将自动展示精选应用）")}
                />
              </div>

              <div className="field">
                <AxSwitch
                  checked={isPublished}
                  onChange={setIsPublished}
                  label={ct("立即发布到探索页")}
                  description={ct("关闭则保存为草稿，随时可再开启展示")}
                />
              </div>

              <div style={{ display: "flex", gap: 8 }}>
                <button className="button button-primary" disabled={busy}>
                  <AxIcon name="plus" size={15} />
                  {ct("发布探索推荐卡片")}
                </button>
                <button
                  type="button"
                  className="button"
                  onClick={() => setShowCreateForm(false)}
                >
                  {ct("取消")}
                </button>
              </div>
            </form>
          </div>
        )}

        {/* Filter Segmented Control */}
        <div
          style={{
            padding: "12px 20px",
            borderBottom: "1px solid var(--border)",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: 12,
            flexWrap: "wrap",
          }}
        >
          <div className="segmented">
            {[
              { key: "live" as FilterTab, label: ct("探索页展示中 ({count})", { count: formatNumber(liveCount) }) },
              { key: "today" as FilterTab, label: ct("今日推荐 ({count})", { count: formatNumber(todayCards.length) }) },
              { key: "history_7d" as FilterTab, label: ct("历史推荐 ({count})", { count: formatNumber(historyCards.length) }) },
              { key: "hidden" as FilterTab, label: ct("归档与未展示 ({count})", { count: formatNumber(hiddenCards.length) }) },
              { key: "all" as FilterTab, label: ct("全部 ({count})", { count: formatNumber(cards.length) }) },
            ].map((tab) => (
              <button
                key={tab.key}
                type="button"
                className={activeTab === tab.key ? "active" : ""}
                onClick={() => setActiveTab(tab.key)}
              >
                {tab.label}
              </button>
            ))}
          </div>
          <span style={{ fontSize: 12, color: "var(--muted)" }}>
            {ct("提示：拖拽左侧 ⋮⋮ 顺位牌可实时调整顺序，或直接输入目标位次后回车")}
          </span>
        </div>

        <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 22 }}>
          {/* Section 1: Today */}
          {showTodaySection && (
            <section style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              <div
                onDragOver={(e) => {
                  if (draggingCardId === null) return;
                  e.preventDefault();
                  setDragOverKey("today:end");
                }}
                onDragLeave={() => {
                  if (dragOverKey === "today:end") setDragOverKey(null);
                }}
                onDrop={(e) => {
                  e.preventDefault();
                  handleDropOnSectionEnd("today");
                }}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "baseline",
                  gap: 10,
                  flexWrap: "wrap",
                  padding: "8px 12px",
                  borderRadius: 8,
                  background: "rgba(10, 89, 247, 0.06)",
                  border:
                    dragOverKey === "today:end"
                      ? "2px dashed var(--blue)"
                      : "1px solid rgba(10, 89, 247, 0.18)",
                }}
              >
                <strong style={{ fontSize: 14, color: "var(--blue)" }}>
                  {todayCards.length > 0
                    ? ct("区块一 · 今日推荐（探索页第 1 – {end} 位 · 共 {count} 张）", {
                        end: formatNumber(todayCards.length),
                        count: formatNumber(todayCards.length),
                      })
                    : ct("区块一 · 今日推荐（0 张）")}
                </strong>
                <span style={{ fontSize: 12, color: "var(--muted)" }}>
                  {ct("含 {curated} 张人工编排 + {algo} 张系统自动推荐，均可混合排序或移至历史区", {
                    curated: formatNumber(curatedTodayCount),
                    algo: formatNumber(algoTodayCount),
                  })}
                </span>
              </div>

              {todayCards.length === 0 ? (
                <div style={{ textAlign: "center", padding: 24, color: "var(--muted)", fontSize: 13 }}>
                  {ct("当前分组下暂无探索卡片。")}
                </div>
              ) : (
                todayCards.map((card, idx) => renderCardRow(card, "today", idx, todayCards.length))
              )}
            </section>
          )}

          {/* Section 2: History */}
          {showHistorySection && (
            <section style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              <div
                onDragOver={(e) => {
                  if (draggingCardId === null) return;
                  e.preventDefault();
                  setDragOverKey("history_7d:end");
                }}
                onDragLeave={() => {
                  if (dragOverKey === "history_7d:end") setDragOverKey(null);
                }}
                onDrop={(e) => {
                  e.preventDefault();
                  handleDropOnSectionEnd("history_7d");
                }}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "baseline",
                  gap: 10,
                  flexWrap: "wrap",
                  padding: "8px 12px",
                  borderRadius: 8,
                  background: "rgba(100, 116, 139, 0.08)",
                  border:
                    dragOverKey === "history_7d:end"
                      ? "2px dashed var(--blue)"
                      : "1px solid var(--border)",
                }}
              >
                <strong style={{ fontSize: 14 }}>
                  {historyCards.length > 0
                    ? ct("区块二 · 历史推荐（探索页第 {start} – {end} 位 · 共 {count} 张）", {
                        start: formatNumber(todayCards.length + 1),
                        end: formatNumber(todayCards.length + historyCards.length),
                        count: formatNumber(historyCards.length),
                      })
                    : ct("区块二 · 历史推荐（0 张）")}
                </strong>
                <span style={{ fontSize: 12, color: "var(--muted)" }}>
                  {ct("支持跨发布日期自由调整全部历史卡片顺序，也可拖拽或一键置顶到今日推荐")}
                </span>
              </div>

              {historyCards.length === 0 ? (
                <div style={{ textAlign: "center", padding: 24, color: "var(--muted)", fontSize: 13 }}>
                  {ct("暂无近 7 日历史推荐卡片（拖拽今日卡片到此标题栏可移入历史区）。")}
                </div>
              ) : (
                historyCards.map((card, idx) => renderCardRow(card, "history_7d", idx, historyCards.length))
              )}
            </section>
          )}

          {/* Section 3: Archived & Hidden */}
          {showHiddenSection && (
            <section style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "baseline",
                  gap: 10,
                  flexWrap: "wrap",
                  padding: "8px 12px",
                  borderRadius: 8,
                  background: "var(--surface-2)",
                  border: "1px solid var(--border)",
                }}
              >
                <strong style={{ fontSize: 14, color: "var(--muted)" }}>
                  {ct("未在探索页展示（>7 天归档 / 已下架 / 已隐藏系统卡 · 共 {count} 张）", {
                    count: formatNumber(hiddenCards.length),
                  })}
                </strong>
                <span style={{ fontSize: 12, color: "var(--muted)" }}>
                  {ct("点击「上架到今日」或「恢复到历史区」即可重新展示并参与排序")}
                </span>
              </div>

              {hiddenCards.length === 0 ? (
                <div style={{ textAlign: "center", padding: 24, color: "var(--muted)", fontSize: 13 }}>
                  {ct("当前没有已归档或已下架的探索卡片。")}
                </div>
              ) : (
                hiddenCards.map((card, idx) => renderCardRow(card, null, idx, hiddenCards.length))
              )}
            </section>
          )}
        </div>
      </div>
    </div>
  );
}
