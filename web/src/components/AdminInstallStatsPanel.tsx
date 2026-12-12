"use client";

/**
 * Qmart Open Core — Privacy-Preserving Client Install & Activity Dashboard (`AdminInstallStatsPanel`).
 *
 * Privacy & Architecture Notes:
 * - Displays aggregate opt-in client heartbeat counts (`total_unique_devices`, `active_today/7d/30d`,
 *   device form-factor breakdown, version distribution, 14-day daily trend, and country-level counts)
 *   backed by `GET /api/v1/admin/stats/installs`.
 * - Renders only masked `client_id` values and non-personal 2-letter ISO region codes; raw visitor
 *   browsing IPs are never collected and optional telemetry IPs auto-purge after 7 days server-side.
 */

import React, { useEffect, useMemo, useState } from "react";
import { AdminInstallStats, apiFetch } from "@/lib/api";
import { useConsoleI18n } from "@/lib/consoleI18n";
import { AxIcon } from "./UiControls";

function countryFlag(code?: string | null): string {
  const cc = (code || "").trim().toUpperCase();
  if (cc.length !== 2 || !/^[A-Z]{2}$/.test(cc)) return "🌐";
  return String.fromCodePoint(0x1f1e6 + (cc.charCodeAt(0) - 65), 0x1f1e6 + (cc.charCodeAt(1) - 65));
}

export default function AdminInstallStatsPanel({ token }: { token: string }) {
  const { ct, locale, formatDateTime, formatNumber } = useConsoleI18n();
  const [stats, setStats] = useState<AdminInstallStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorText, setErrorText] = useState<string | null>(null);

  const regionNames = useMemo(() => {
    try {
      return new Intl.DisplayNames([locale || "zh-Hans"], { type: "region" });
    } catch {
      return null;
    }
  }, [locale]);

  const countryLabel = (code?: string | null): string => {
    const cc = (code || "").trim().toUpperCase();
    if (!cc || cc === "UNKNOWN") return ct("未知 / 待上报");
    try {
      const name = regionNames?.of(cc);
      if (name && name.toUpperCase() !== cc) return name;
    } catch {
      // fall through
    }
    return cc;
  };

  const deviceLabel = (code: string): string => {
    if (code === "phone") return ct("鸿蒙手机");
    if (code === "tablet") return ct("鸿蒙平板");
    if (code === "pc_2in1") return ct("鸿蒙 PC / 2in1");
    if (code === "unknown") return ct("其他 / 早期版本");
    return code;
  };

  const load = async (isCancelled?: () => boolean) => {
    setLoading(true);
    setErrorText(null);
    try {
      const data = await apiFetch<AdminInstallStats>("/api/v1/admin/stats/installs", {}, token);
      if (isCancelled?.()) return;
      setStats(data);
    } catch (err) {
      if (isCancelled?.()) return;
      setErrorText(err instanceof Error ? err.message : ct("加载装机量统计失败"));
    } finally {
      if (!isCancelled?.()) setLoading(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    load(() => cancelled);
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  if (loading && !stats) {
    return (
      <div className="panel">
        <div className="panel-body" style={{ padding: 48, textAlign: "center", color: "var(--muted)" }}>
          {ct("正在汇总 Qmart 客户端装机量数据...")}
        </div>
      </div>
    );
  }

  if (errorText) {
    return (
      <div className="panel">
        <div className="panel-body">
          <div className="alert alert-error">{errorText}</div>
          <button type="button" className="button" onClick={() => load()}>
            {ct("重新加载")}
          </button>
        </div>
      </div>
    );
  }

  if (!stats) return null;

  const maxTrend = Math.max(
    1,
    ...stats.daily_trend_14d.map((d) => Math.max(d.new_installs, d.active_devices))
  );
  const totalDevicesForPct = Math.max(1, stats.total_unique_devices);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      {/* Top KPI Cards */}
      <div className="stats-grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))" }}>
        <div className="stat-card">
          <div className="stat-top"><span>{ct("Qmart 累计独立装机")}</span></div>
          <strong>{formatNumber(stats.total_unique_devices)}</strong>
          <div className="stat-meta">
            {ct("心跳设备 {heartbeat} · 推送注册 {push}", {
              heartbeat: formatNumber(stats.native_heartbeat_devices),
              push: formatNumber(stats.push_registered_devices),
            })}
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-top"><span>{ct("今日活跃设备 (DAU)")}</span></div>
          <strong>{formatNumber(stats.active_today)}</strong>
          <div className="stat-meta">
            {ct("近 7 天 WAU {wau} · 近 30 天 MAU {mau}", {
              wau: formatNumber(stats.active_7d),
              mau: formatNumber(stats.active_30d),
            })}
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-top"><span>{ct("累计客户端启动")}</span></div>
          <strong>{formatNumber(stats.total_launches)}</strong>
          <div className="stat-meta">{ct("基于 Qmart 客户端匿名启动心跳")}</div>
        </div>
        <div className="stat-card">
          <div className="stat-top"><span>{ct("Qmart Release 累计下载")}</span></div>
          <strong>{formatNumber(stats.qmart_github_downloads)}</strong>
          <div className="stat-meta">{ct("GitHub llnode/qmart-open-core 各版本总下载")}</div>
        </div>
        <div className="stat-card">
          <div className="stat-top"><span>{ct("覆盖国家 / 地区")}</span></div>
          <strong>{formatNumber(stats.known_country_count ?? 0)}</strong>
          <div className="stat-meta">{ct("基于终端 IP 统计的国家与地区数")}</div>
        </div>
        <div className="stat-card">
          <div className="stat-top"><span>{ct("目录应用累计获取")}</span></div>
          <strong>{formatNumber(stats.store_total_app_downloads)}</strong>
          <div className="stat-meta">{ct("商店目录内全部已上架应用累计官方跳转与已签名包获取")}</div>
        </div>
      </div>

      {/* 14-day Daily Trend */}
      <div className="panel">
        <div className="panel-header">
          <div>
            <h2>{ct("近 14 天新增装机与活跃趋势")}</h2>
            <p>{ct("深蓝色为当日活跃设备数，浅蓝色为当日首次上报装机设备数（按北京时间自然日统计）")}</p>
          </div>
          <button type="button" className="button" disabled={loading} onClick={() => load()}>
            <AxIcon name="refresh" size={14} />
            {loading ? ct("刷新中...") : ct("刷新统计")}
          </button>
        </div>
        <div className="panel-body">
          {stats.daily_trend_14d.length === 0 ? (
            <div style={{ padding: "24px 0", textAlign: "center", color: "var(--muted)", fontSize: 13 }}>
              {ct("暂无近 14 天趋势数据")}
            </div>
          ) : (
            <div
              style={{
                display: "grid",
                gridTemplateColumns: `repeat(${Math.max(1, stats.daily_trend_14d.length)}, minmax(0, 1fr))`,
                gap: 8,
                alignItems: "end",
                height: 156,
                paddingTop: 12,
              }}
            >
              {stats.daily_trend_14d.map((item) => {
                const activeH = Math.max(4, Math.round((item.active_devices / maxTrend) * 108));
                const newH = Math.max(item.new_installs > 0 ? 4 : 0, Math.round((item.new_installs / maxTrend) * 108));
                return (
                  <div
                    key={item.date}
                    title={ct("{date} · 活跃 {active} / 新增 {added}", {
                      date: item.date,
                      active: formatNumber(item.active_devices),
                      added: formatNumber(item.new_installs),
                    })}
                    style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 6 }}
                  >
                    <span style={{ fontSize: 10.5, color: "var(--muted)", fontWeight: 600 }}>
                      {item.active_devices > 0 ? formatNumber(item.active_devices) : ""}
                    </span>
                    <div style={{ display: "flex", alignItems: "flex-end", gap: 3, height: 112 }}>
                      <div
                        style={{
                          width: 10,
                          height: activeH,
                          borderRadius: "4px 4px 2px 2px",
                          background: "var(--blue)",
                          opacity: item.active_devices > 0 ? 0.92 : 0.16,
                        }}
                      />
                      <div
                        style={{
                          width: 8,
                          height: newH || 2,
                          borderRadius: "4px 4px 2px 2px",
                          background: "#38bdf8",
                          opacity: item.new_installs > 0 ? 0.92 : 0.14,
                        }}
                      />
                    </div>
                    <span style={{ fontSize: 10, color: "var(--faint)" }}>{item.date.slice(5)}</span>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Country / Region Breakdown */}
      <div className="panel">
        <div className="panel-header">
          <div>
            <h2>{ct("国家 / 地区分布")}</h2>
            <p>
              {ct("基于终端 IP 解析的独立设备国家与地区统计（已覆盖 {countries} 个）", {
                countries: formatNumber(stats.known_country_count ?? 0),
              })}
            </p>
          </div>
        </div>
        <div className="panel-body">
          {(stats.by_country ?? []).length === 0 ? (
            <div style={{ color: "var(--muted)", fontSize: 13, padding: "12px 0" }}>
              {ct("暂无国家/地区统计记录，客户端上报心跳后将自动按终端 IP 归类。")}
            </div>
          ) : (
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fill, minmax(240px, 1fr))",
                gap: 14,
              }}
            >
              {(stats.by_country ?? []).map((item) => {
                const isUnknown = !item.country_code || item.country_code === "UNKNOWN";
                const pct = Math.round((item.count / totalDevicesForPct) * 100);
                return (
                  <div
                    key={item.country_code}
                    style={{
                      padding: "10px 12px",
                      borderRadius: 10,
                      background: "var(--surface-2)",
                      display: "flex",
                      flexDirection: "column",
                      gap: 6,
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, fontSize: 13 }}>
                      <span style={{ display: "inline-flex", alignItems: "center", gap: 6, minWidth: 0 }}>
                        <span style={{ fontSize: 16, lineHeight: 1 }}>{countryFlag(isUnknown ? "" : item.country_code)}</span>
                        <span style={{ fontWeight: 600, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                          {countryLabel(item.country_code)}
                        </span>
                        {!isUnknown && (
                          <span style={{ fontFamily: "monospace", fontSize: 11, color: "var(--faint)" }}>
                            {item.country_code}
                          </span>
                        )}
                      </span>
                      <strong style={{ whiteSpace: "nowrap" }}>
                        {formatNumber(item.count)} ({pct}%)
                      </strong>
                    </div>
                    <div style={{ height: 6, borderRadius: 4, background: "var(--surface)", overflow: "hidden" }}>
                      <div
                        style={{
                          width: `${Math.max(item.count > 0 ? 3 : 0, pct)}%`,
                          height: "100%",
                          background: isUnknown ? "#94a3b8" : "#6366f1",
                          borderRadius: 4,
                        }}
                      />
                    </div>
                    <div style={{ fontSize: 11.5, color: "var(--muted)" }}>
                      {ct("近 7 天活跃 {active}", { active: formatNumber(item.active_7d) })}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Breakdown by Device Form Factor & Client Version */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))", gap: 16, alignItems: "stretch" }}>
        <div className="panel" style={{ margin: 0, display: "flex", flexDirection: "column" }}>
          <div className="panel-header">
            <div>
              <h2>{ct("设备形态分布")}</h2>
              <p>{ct("手机 / 平板 / 鸿蒙 PC 独立设备占比")}</p>
            </div>
          </div>
          <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 12, flex: 1 }}>
            {Object.entries(stats.by_device_type).map(([key, count]) => {
              const pct = Math.round((count / totalDevicesForPct) * 100);
              return (
                <div key={key}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13, marginBottom: 5 }}>
                    <span>{deviceLabel(key)}</span>
                    <strong>{formatNumber(count)} ({pct}%)</strong>
                  </div>
                  <div style={{ height: 7, borderRadius: 4, background: "var(--surface-2)", overflow: "hidden" }}>
                    <div style={{ width: `${pct}%`, height: "100%", background: "var(--blue)", borderRadius: 4 }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="panel" style={{ margin: 0, display: "flex", flexDirection: "column" }}>
          <div className="panel-header">
            <div>
              <h2>{ct("客户端版本分布")}</h2>
              <p>{ct("各 Qmart 客户端版本号装机统计")}</p>
            </div>
          </div>
          <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 12, flex: 1 }}>
            {stats.by_version.length === 0 ? (
              <div style={{ color: "var(--muted)", fontSize: 13, padding: "12px 0" }}>
                {ct("暂无客户端版本上报记录（Qmart Open Core 客户端启动时自动上报匿名心跳）。")}
              </div>
            ) : (
              stats.by_version.map((item) => {
                const pct = Math.round((item.count / totalDevicesForPct) * 100);
                return (
                  <div key={item.version}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13, marginBottom: 5 }}>
                      <span style={{ fontFamily: "monospace" }}>{item.version}</span>
                      <strong>{formatNumber(item.count)} ({pct}%)</strong>
                    </div>
                    <div style={{ height: 7, borderRadius: 4, background: "var(--surface-2)", overflow: "hidden" }}>
                      <div style={{ width: `${pct}%`, height: "100%", background: "#059669", borderRadius: 4 }} />
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>

      {/* Recent Active Devices Table */}
      <div className="panel">
        <div className="panel-header">
          <div>
            <h2>{ct("最近活跃设备 ({count})", { count: formatNumber(stats.recent_devices.length) })}</h2>
            <p>{ct("记录匿名随机设备标识、终端 IP 及国家/地区分布，用于装机与地域统计（终端 IP 满 7 天自动脱敏清空，仅长期保留国家代码）")}</p>
          </div>
        </div>
        <div className="table-wrap">
          <table className="ax-table">
            <thead>
              <tr>
                <th>{ct("设备标识")}</th>
                <th>{ct("国家 / 地区")}</th>
                <th>{ct("终端 IP")}</th>
                <th>{ct("形态")}</th>
                <th>{ct("设备型号")}</th>
                <th>{ct("Qmart 版本")}</th>
                <th>{ct("系统版本")}</th>
                <th>{ct("启动次数")}</th>
                <th>{ct("首次装机")}</th>
                <th>{ct("最近活跃")}</th>
              </tr>
            </thead>
            <tbody>
              {stats.recent_devices.length === 0 ? (
                <tr>
                  <td colSpan={10} style={{ textAlign: "center", padding: 32, color: "var(--muted)" }}>
                    {ct("暂无客户端心跳记录，设备启动 Qmart Open Core 客户端后将自动计入实时装机量。")}
                  </td>
                </tr>
              ) : (
                stats.recent_devices.map((d, idx) => (
                  <tr key={`${d.client_id_masked}-${d.first_seen_at}-${idx}`}>
                    <td style={{ fontFamily: "monospace", fontSize: 12 }}>{d.client_id_masked}</td>
                    <td style={{ whiteSpace: "nowrap", fontSize: 12.5 }}>
                      <span style={{ marginRight: 5 }}>{countryFlag(d.country_code)}</span>
                      <span>{countryLabel(d.country_code)}</span>
                    </td>
                    <td style={{ fontFamily: "monospace", fontSize: 12, color: d.last_ip ? "var(--text)" : "var(--faint)" }}>
                      {d.last_ip || "-"}
                    </td>
                    <td><span className="ax-badge">{deviceLabel(d.device_type)}</span></td>
                    <td>{d.device_name}</td>
                    <td><strong>v{d.app_version}</strong> <span style={{ color: "var(--faint)", fontSize: 11 }}>({d.version_code})</span></td>
                    <td style={{ fontSize: 12, color: "var(--muted)" }}>{d.os_version}</td>
                    <td>{formatNumber(d.launch_count)}</td>
                    <td style={{ fontSize: 12, color: "var(--muted)" }}>{formatDateTime(d.first_seen_at)}</td>
                    <td style={{ fontSize: 12 }}>{formatDateTime(d.last_seen_at)}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
