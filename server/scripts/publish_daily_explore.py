"""Daily Beijing-Time (Asia/Shanghai) 5-App Explore Editorial Publisher.

Operational workflow:
1. Every day (Asia/Shanghai calendar day), pick 5 newly featured, category-diverse
   open-source HarmonyOS apps that have NOT yet appeared in ANY curated Explore card
   OR active algorithmic Explore slot (`--candidates 5`).
2. Generate 5 unique 16:9 editorial cover illustrations via ChatGPT (zero text) and
   place them under `/media/explore/covers/` (`data/uploads/explore/covers/`).
3. Publish the 5 crafted magazine-style `hero_story` Explore cards with
   `sort_order = 10, 20, 30, 40, 50`, `history_sort_order = None`, and
   `published_at = now` (UTC timestamp corresponding to today's Beijing calendar day).

Feed ordering behavior (`qmart/routers/explore.py`):
- Today's 5 curated cards land in `feed_bucket == "today"` (tier 0, positions #1–#5).
- Previous days' curated cards automatically transition into `feed_bucket == "history_7d"`
  and sort by Beijing calendar day descending (`-day_ord`), shifting progressively further
  back each day without manual re-sorting.

Usage:
  python scripts/publish_daily_explore.py --candidates 5
  python scripts/publish_daily_explore.py --publish
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from qmart.database import SessionLocal, ensure_schema_columns
from qmart.explore_engine import EXCLUDED_EXPLORE_SLUGS, build_algorithmic_explore_cards
from qmart.models import AppListing, ExploreCard, StoreBanner, utcnow

SHANGHAI_TZ = timezone(timedelta(hours=8))

# Today's 5 truly unfeatured Explore editorial stories (Asia/Shanghai 2026-12-12 edition)
DAILY_EDITION_STORIES: list[dict[str, Any]] = [
    {
        "slug": "homowarden",
        "card_type": "video_spotlight",
        "sort_order": 10,
        "eyebrow": "今日精选 · 原生密码保险库",
        "title": "Homowarden：把 Bitwarden 密码生态接入鸿蒙原生密码学与多端桌面卡片",
        "subtitle": "结合 CryptoArchitectureKit、Argon2 与 UserAuthenticationKit，兼容自托管 Vaultwarden、离线 TOTP 与平板二合一窗口记忆",
        "cover_url": "/media/explore/covers/hero_homowarden.jpg",
        "video_url": "/media/explore/videos/video_homowarden.mp4",
        "accent_color": "#1D4ED8",
        "story_html": """
<p class="lead-paragraph">
  对于常年在电脑、NAS 与手机之间切换的开发者和极客来说，把几百个账号凭据交由开源自托管的 Bitwarden / Vaultwarden 管理早已是习惯；但切到 HarmonyOS 之后，能不能拥有一套不依赖网页套壳、能真正融入系统认证与多端窗口的原生客户端，一直是个现实痛点。
</p>

<p>
  <strong>Homowarden</strong>（<code>DreamistW/Homowarden</code>）给出的思路非常克制务实：不重新造一套封闭协议，而是完整对接成熟的 Bitwarden / Vaultwarden 生态，再把密码学运算、身份认证与本地加密缓存全面接到鸿蒙原生能力上，让跨平台密码同步在手机、平板与二合一设备上都能自然运行。
</p>

<ul class="feature-list">
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>原生密码学与分层资产管理</strong><span class="feature-sep"> — </span>底层采用 <code>CryptoArchitectureKit</code>、<code>@huozhiniao/argon2</code> 与 <code>UserAuthenticationKit</code> 实现主密码与生物识别解锁，并通过 ArkData 关系型数据库与系统关键资产区域分层隔离敏感数据。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>深度兼容 Vaultwarden 自托管环境</strong><span class="feature-sep"> — </span>专门适配自建服务常见的非标准端口、反向代理与子路径配置，在家用 NAS 或私有云服务器上也能顺畅登录同步。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>离线 TOTP、二维码识别与文件夹管理</strong><span class="feature-sep"> — </span>集成 ZBar 原生扫码导入、离线两步验证与强密码生成器，并支持按文件夹分类筛选、应用分身与 Send 分享优化。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>多端自适应与桌面卡片（v2.1.1）</strong><span class="feature-sep"> — </span>支持记忆 PC/平板窗口大小与位置并可缩放至手机布局，新版更加入 2×2 桌面卡片；同时作者坦诚提示项目尚未经独立安全审计，建议保留多端备份。</div></li>
</ul>

<p class="story-whisper">
  好用的密码管理器不该把你锁在某一台设备里——当你掌控着自己的加密库，在鸿蒙端也能从容开启每一扇数字之门。
</p>

{{APP_CARD:homowarden}}
""".strip(),
    },
    {
        "slug": "amcl",
        "card_type": "video_spotlight",
        "sort_order": 20,
        "eyebrow": "今日精选 · 桌面级方块世界",
        "title": "AMCL：用本地 JVM 与 MobileGL 把完整 Java 版《我的世界》带进鸿蒙平板与 PC",
        "subtitle": "首款鸿蒙全量 Java 版 Minecraft 启动器，实测 MobileGL 横屏高帧率跃升、原生手柄与键鼠捕获全面打通",
        "cover_url": "/media/explore/covers/hero_amcl.jpg",
        "video_url": "/media/explore/videos/video_amcl.mp4",
        "accent_color": "#047857",
        "story_html": """
<p class="lead-paragraph">
  在移动设备上玩《我的世界》基岩版并不稀奇，但想在鸿蒙平板或电脑上原汁原味地跑起完整的 <strong>Java 版 Minecraft</strong>，自由加载 Fabric、Forge 模组整合包甚至光影渲染，背后需要跨越 JVM 运行时、桌面 OpenGL 图形转换与原生输入系统三座技术大山。
</p>

<p>
  <strong>AMCL</strong>（<code>LZZLHY/amcl</code>）用一套极其硬核的原生移植链路啃下了这块硬骨头：上层是简洁的 ArkTS / ArkUI 启动器，底层则直接串联起本地 OpenJDK / JVM、LWJGL + <strong>MobileGL</strong> 图形兼容层、GLFW / SDL 窗口输入与 OpenAL Soft 音频管线，并非云游戏或简化移植，而是实打实的本地桌面运行环境。
</p>

<ul class="feature-list">
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>MobileGL 图形兼容层与可量化帧率提升</strong><span class="feature-sep"> — </span>借助状态管理与后端分离的 MobileGL 转换桌面 OpenGL 调用；v1.0.8（AMCL PR #43）在 MatePad Pro 原生分辨率同场景测试中，从旧版 40.92 FPS 提升至不固定刷新率 60.01 FPS，请求 120Hz 时可达 80.56 FPS。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>原生手柄直读与桌面键鼠捕获</strong><span class="feature-sep"> — </span>在 API 21+ 强化原生手柄能力，让 Controlify、Controllable 等模组直接读取按键与模拟摇杆，同时持续打磨实体鼠标捕获、横屏分辨率与屏幕常亮体验。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>已被开源社区验证的底层复用价值</strong><span class="feature-sep"> — </span>除自身持续迭代外，其源码基线已被开源鸿蒙 PC 开发者社区直接用于衍生启动器的桌面端移植，在 Fabric / Forge 与光影场景中跑通验证。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>从平板触屏到 PC 键鼠的多形态体验</strong><span class="feature-sep"> — </span>无论窝在沙发接手柄联机，还是在鸿蒙大屏上外接键鼠畅玩大型模组生存，都能找到贴近桌面的操作手感。</div></li>
</ul>

<p class="story-whisper">
  当一个开源启动器连同整套桌面图形与运行时链路一起落户鸿蒙，它点亮的不只是方块世界，更是原生桌面游戏移植的想象空间。
</p>

{{APP_CARD:amcl}}
""".strip(),
    },
    {
        "slug": "yourpipe",
        "card_type": "video_spotlight",
        "sort_order": 30,
        "eyebrow": "今日精选 · 原生流媒体引擎",
        "title": "YourPipe：参考 NewPipe 提取架构与 libmpv 原生内核，重构鸿蒙端 YouTube 观影体验",
        "subtitle": "模块化拆分提取层、SABR 本地媒体代理与 FFmpeg 无损 MKV 封装，原生支持后台听音频、画中画与外挂字幕管理",
        "cover_url": "/media/explore/covers/hero_yourpipe.jpg",
        "video_url": "/media/explore/videos/video_yourpipe.mp4",
        "accent_color": "#BE123C",
        "story_html": """
<p class="lead-paragraph">
  在浏览器里看长视频或学习外语频道，总免不了遇到切后台就断播、画中画手势别扭、想保存一份带字幕的本地资料却无从下手的尴尬。如果不想靠 WebView 套壳凑合，一个真正按原生媒体应用标准设计的客户端应该长什么样？
</p>

<p>
  <strong>YourPipe</strong>（<code>Ember5843/YourPipe</code>）交出了一份结构相当工整的工程答卷。它参考 <strong>NewPipe Extractor</strong> 的内容提取与数据模型，通过 C/C++ NAPI 桥接 <strong>libmpv</strong> 与 <strong>FFmpeg</strong> 原生内核，将界面、媒体服务、协议提取与底层解码拆分为 <code>entry</code>、<code>mediaservice</code>、<code>youtube_core</code>、<code>libmpv_napi</code> 四个独立模块。
</p>

<ul class="feature-list">
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>提取层与 MPV 原生播放管线解耦</strong><span class="feature-sep"> — </span>通过本地媒体代理组织 CipherHLS / SABR 音视频双轨流再交由 libmpv 解码，让上游协议变动与播放器解耦；v0.7.2 进一步降低了 MPV 原生事件与着色器的额外开销。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>FFmpeg 无损封装与独立字幕轨管理</strong><span class="feature-sep"> — </span>基于 <code>libmpv_napi</code> 中的 FFmpeg <code>muxMedia</code> 能力，支持独立导出 <code>.srt</code> 字幕或将音视频与字幕无损封装为 MKV 文件，无需二次重编码即可保留原始画质。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>完整融入鸿蒙系统级媒体体验</strong><span class="feature-sep"> — </span>原生接入 AVSession 播控、后台持续音频播放、画中画与本地媒体库，手机通勤听播客、平板横屏学习或智慧屏大屏观看都很顺手。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>透明的双轨登录与授权边界提示</strong><span class="feature-sep"> — </span>对齐最新认证流程修复年龄限制与 TV 登录问题，在 SABR 非会员前置等待或授权受阻时提供清晰倒计时与设置直达入口。</div></li>
</ul>

<p class="story-whisper">
  摆脱臃肿网页外壳、把控制权交还给原生播放器与你自己的本地媒体库，安静看一段好视频本该如此轻松。
</p>

{{APP_CARD:yourpipe}}
""".strip(),
    },
    {
        "slug": "hmtg",
        "card_type": "video_spotlight",
        "sort_order": 40,
        "eyebrow": "今日精选 · 高并发原生通讯",
        "title": "HMTG：用 500+ TDLib 原生绑定与独立 Worker 批处理，打造轻快高效的鸿蒙 Telegram 客户端",
        "subtitle": "C++ NAPI 桥接 libtdjson 核心、50ms 事件聚合窗口与 100ms 数据库批量落盘，告别高频群组消息下的主线程卡顿",
        "cover_url": "/media/explore/covers/hero_hmtg.jpg",
        "video_url": "/media/explore/videos/video_hmtg.mp4",
        "accent_color": "#0284C7",
        "story_html": """
<p class="lead-paragraph">
  对于同时加入了上百个技术频道与活跃讨论群的用户来说，即时通讯客户端最怕的不是功能少，而是刚打开 App 同步未读消息时，海量在线状态、已读回执与新消息事件瞬间涌向 UI 主线程，把整个列表拖得寸步难行。
</p>

<p>
  <strong>HMTG</strong>（<code>YuanChu-Tec/HMTG</code>）没有走轻量化网页封装的捷径，而是直接基于 Telegram 官方底层库 <strong>TDLib</strong> 构建鸿蒙原生架构。从其公开归档的工程设计可以看到，项目把高并发即时通讯最关键的线程隔离、事件批处理与缓存分层都做得相当扎实，最新发行版也已持续跟进升级至 HarmonyOS API 23。
</p>

<ul class="feature-list">
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>500+ TDLib API 原生 C++ / NAPI 桥接</strong><span class="feature-sep"> — </span>在公开归档架构中通过 <code>NAPIBinder.cpp</code>、<code>TDLibApi.cpp</code> 与 <code>libhome.so</code> 封装 <code>libtdjson.so</code>，在复用成熟协议栈的同时保持纯血 ArkUI 交互手感。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>独立 Worker 线程与 50ms 高频事件聚合</strong><span class="feature-sep"> — </span>将阻塞式消息接收移至 <code>TdlibWorker.ets</code> 独立线程，以 50ms 聚合窗口与 200 条批处理上限合并推送至 UI 主线程，大幅减少跨线程通信抖动。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>统一状态中心与 100ms 批量持久化</strong><span class="feature-sep"> — </span>由 <code>CoreService</code> 集中维护会话、消息与用户状态，配合独立 <code>storage_cache</code> 模块与约 100ms 数据库写入聚合，降低高频刷屏时的重复磁盘 I/O。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>面向重度频道与多群组场景打磨</strong><span class="feature-sep"> — </span>从架构上为高频群聊、频道资讯订阅与多媒体文件流转留足性能余量，兼顾日常聊天与重度信息消费（注：上述源码细节基于公开归档仓库，v1.0.4 发行版仍在持续迭代）。</div></li>
</ul>

<p class="story-whisper">
  即时通讯的流畅感从来不是动画堆出来的——把繁重的协议与消息洪流安放在后台线程里，指尖划过的每一页才会真正轻盈。
</p>

{{APP_CARD:hmtg}}
""".strip(),
    },
    {
        "slug": "harmotail",
        "card_type": "video_spotlight",
        "sort_order": 50,
        "eyebrow": "今日精选 · 零配置私有组网",
        "title": "HarmoTail：将 Tailscale 私有组网协议栈深度接入鸿蒙原生 VPN，随时直连你的每台设备",
        "subtitle": "内置 Tailscale Core 1.104.6 与 Go 1.27.4 运行时，模块化解耦、TUN/FD 非破坏性恢复与平板双栏布局全面进化",
        "cover_url": "/media/explore/covers/hero_harmotail.jpg",
        "video_url": "/media/explore/videos/video_harmotail.mp4",
        "accent_color": "#4F46E5",
        "story_html": """
<p class="lead-paragraph">
  出门在外想连回家里的 NAS 翻一份资料、打开 Home Assistant 看一眼传感器状态，或者用 SSH 登上实验室服务器排障，传统公网端口映射既繁琐又暴露风险。把所有个人设备安全地放进一张零配置私有网格（Tailnet），正是 <strong>Tailscale</strong> 在全球开发者圈长盛不衰的原因。
</p>

<p>
  <strong>HarmoTail</strong>（<code>wuwu888/HarmoTail-Releases</code>）将这套成熟的 WireGuard 组网核心直接搬进了 HarmonyOS NEXT 的原生 VPN 体系。根据官方发行日志，v0.17.6 已将底层升级至 <strong>Tailscale Core 1.104.6</strong> 与 <strong>Go Runtime 1.27.4</strong>，并完成了面向复杂移动网络环境的深度架构重构。
</p>

<ul class="feature-list">
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>完整接入官方控制面与核心组网能力</strong><span class="feature-sep"> — </span>原生支持 Tailscale 官方控制面、Exit Node 出口节点、DNS 管理、多账号切换与应用分流，把手机和平板真正变成私有网格中的一等公民。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>模块化重构与 TUN/FD 非破坏性恢复</strong><span class="feature-sep"> — </span>解耦连接、账号、出口节点与文件传输模块，重点治理网络切换、后台进程回收后的 TUN 与文件描述符释放及异步恢复，让隧道断网重连更稳健。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>公共 Wi-Fi 诊断与 Taildrop / Taildrive</strong><span class="feature-sep"> — </span>新增 Captive Portal 认证环境监测减少出门连不上网的排查成本，并持续完善 Taildrop、Taildrive 与 WebDAV 跨设备文件流转。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>鸿蒙平板双栏响应式适配</strong><span class="feature-sep"> — </span>v0.17.6 新增随屏宽自适应的单双栏布局，大屏查看节点状态与网络诊断一目了然（注：主要核心源码未完整公开，后台保活亦受系统策略影响，建议按需配置）。</div></li>
</ul>

<p class="story-whisper">
  无论身在咖啡馆、高铁还是差旅酒店，一键拉起那张只属于你的加密私网，家里的服务器与资料库便近在咫尺。
</p>

{{APP_CARD:harmotail}}
""".strip(),
    },
]


def _beijing_date_str(dt: datetime | None = None) -> str:
    now = dt or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return now.astimezone(SHANGHAI_TZ).date().isoformat()


def select_next_candidates(count: int = 5) -> list[AppListing]:
    """Select `count` unfeatured, category-diverse published apps for the next daily edition.

    Excludes ALL apps that have appeared in ANY curated `ExploreCard` OR active algorithmic
    Explore card across phone, tablet, and pc_2in1 so daily picks never repeat existing slots.
    """
    ensure_schema_columns()
    with SessionLocal() as db:
        curated_cards = db.scalars(select(ExploreCard)).all()
        featured_ids: set[int] = set()
        for card in curated_cards:
            try:
                for aid in json.loads(card.app_ids_json or "[]"):
                    if str(aid).isdigit():
                        featured_ids.add(int(aid))
            except Exception:
                continue

        apps = list(
            db.scalars(
                select(AppListing)
                .options(
                    selectinload(AppListing.developer),
                    selectinload(AppListing.releases),
                    selectinload(AppListing.media_items),
                )
                .where(AppListing.status == "published")
            ).all()
        )
        banners = list(db.scalars(select(StoreBanner).where(StoreBanner.is_published.is_(True))).all())
        now_utc = utcnow()
        for dev in ("phone", "tablet", "pc_2in1"):
            for ac in build_algorithmic_explore_cards(
                apps,
                dev,
                banners=banners,
                existing_app_ids=featured_ids,
                now_utc=now_utc,
            ):
                featured_ids.update(ac.app_ids or [])

        eligible = [
            a
            for a in apps
            if a.id not in featured_ids
            and (a.slug or "").lower() not in EXCLUDED_EXPLORE_SLUGS
            and a.icon_url
        ]
        eligible.sort(
            key=lambda a: (
                int(a.github_stars or 0),
                int(a.download_count or 0),
                float(a.composite_rating or 0.0),
            ),
            reverse=True,
        )
        picked: list[AppListing] = []
        used_cats: set[str] = set()
        for app in eligible:
            if len(picked) >= count:
                break
            cat = (app.category or "").strip()
            if cat in used_cats:
                continue
            picked.append(app)
            used_cats.add(cat)
        for app in eligible:
            if len(picked) >= count:
                break
            if app not in picked:
                picked.append(app)
        return picked


def publish_daily_edition(*, dry_run: bool = False) -> list[dict[str, Any]]:
    """Publish today's 5 Beijing-Time curated Explore stories into positions #1–#5."""
    ensure_schema_columns()
    now_utc = utcnow()
    today_bj = _beijing_date_str(now_utc)
    results: list[dict[str, Any]] = []

    with SessionLocal() as db:
        apps_by_slug = {
            a.slug: a
            for a in db.scalars(select(AppListing).where(AppListing.status == "published")).all()
        }
        existing_cards = db.scalars(select(ExploreCard)).all()

        for spec in DAILY_EDITION_STORIES:
            app = apps_by_slug.get(spec["slug"])
            if app is None:
                results.append({"slug": spec["slug"], "status": "skipped_missing_app"})
                continue

            # Idempotency: update if this app already has a card published today (Beijing Time)
            existing_today = None
            for c in existing_cards:
                try:
                    c_ids = [int(x) for x in json.loads(c.app_ids_json or "[]") if str(x).isdigit()]
                except Exception:
                    c_ids = []
                if app.id in c_ids and c.published_at and _beijing_date_str(c.published_at) == today_bj:
                    existing_today = c
                    break

            if dry_run:
                results.append(
                    {
                        "slug": spec["slug"],
                        "app_id": app.id,
                        "sort_order": spec["sort_order"],
                        "action": "update" if existing_today else "create",
                        "beijing_date": today_bj,
                    }
                )
                continue

            if existing_today is not None:
                existing_today.card_type = spec.get("card_type") or ("video_spotlight" if spec.get("video_url") else "hero_story")
                existing_today.eyebrow = spec["eyebrow"]
                existing_today.title = spec["title"]
                existing_today.subtitle = spec["subtitle"]
                existing_today.cover_url = spec["cover_url"]
                existing_today.video_url = spec.get("video_url")
                existing_today.accent_color = spec["accent_color"]
                existing_today.target_devices_csv = "phone,tablet,pc_2in1"
                existing_today.app_ids_json = json.dumps([app.id])
                existing_today.action_label = "查看详情"
                existing_today.action_target = app.slug
                existing_today.story_html = spec["story_html"]
                existing_today.sort_order = spec["sort_order"]
                existing_today.history_sort_order = None
                existing_today.is_published = True
                existing_today.published_at = now_utc
                existing_today.updated_at = now_utc
                results.append({"slug": spec["slug"], "card_id": existing_today.id, "status": "updated"})
            else:
                card = ExploreCard(
                    card_type=spec.get("card_type") or ("video_spotlight" if spec.get("video_url") else "hero_story"),
                    eyebrow=spec["eyebrow"],
                    title=spec["title"],
                    subtitle=spec["subtitle"],
                    cover_url=spec["cover_url"],
                    video_url=spec.get("video_url"),
                    accent_color=spec["accent_color"],
                    target_devices_csv="phone,tablet,pc_2in1",
                    app_ids_json=json.dumps([app.id]),
                    action_label="查看详情",
                    action_target=app.slug,
                    story_html=spec["story_html"],
                    sort_order=spec["sort_order"],
                    history_sort_order=None,
                    is_published=True,
                    published_at=now_utc,
                )
                db.add(card)
                db.flush()
                results.append({"slug": spec["slug"], "card_id": card.id, "status": "created"})

        if not dry_run:
            db.commit()

    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Daily Beijing-Time 5-app Explore editorial publisher.")
    parser.add_argument("--candidates", type=int, default=0, help="List N unfeatured candidate apps")
    parser.add_argument("--publish", action="store_true", help="Publish today's 5 editorial stories")
    parser.add_argument("--dry-run", action="store_true", help="Preview publish actions without DB writes")
    args = parser.parse_args()

    if args.candidates > 0:
        picks = select_next_candidates(args.candidates)
        print(f"Beijing Date: {_beijing_date_str()} | Top {len(picks)} unfeatured candidates:")
        for idx, a in enumerate(picks, start=1):
            print(f"  {idx}. [{a.category}] {a.name} ({a.slug}, id={a.id}) ★{a.github_stars} ↓{a.download_count}")
        return

    if args.publish or args.dry_run:
        res = publish_daily_edition(dry_run=args.dry_run)
        print(json.dumps({"beijing_date": _beijing_date_str(), "results": res}, ensure_ascii=False, indent=2))
        return

    parser.print_help()


if __name__ == "__main__":
    main()
