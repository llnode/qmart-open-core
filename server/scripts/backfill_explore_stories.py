"""Backfill deeply crafted, frameless magazine-style editorial stories for all 11 Explore cards.

Design principles:
- Zero nested cards, zero mechanical sub-eyebrows.
- Base prose uses crisp system default typography; opening leads & reflective pull-quotes
  use self-hosted literary typography (Proxima Nova + LXGW WenKai Screen).
- Every app — especially inside multi-app stories (#4, #5, #6, #7, #9, #10) — receives
  its own distinct, concrete functional story and frameless hairline capability highlights,
  paired with cleanly framed in-device UI showcase crops (`ui-phone` / `ui-wide`).
- Native Qmart app list row (`{{APP_CARD:<slug>}}`) at the end of every app's story.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import select

from qmart.database import SessionLocal, ensure_schema_columns
from qmart.models import ExploreCard

CARD_STORIES: dict[int, str] = {
    # Card 1: Qodex — Single-app editorial essay
    1: """
<p class="lead-paragraph">
  写代码这件事，长久以来都被拴在一张固定的书桌前。直到某天下午，你在高铁靠窗的小桌板上摊开 MatePad，突然想起一个还没修完的界面抖动——如果手边这台设备本身就能看代码、跑构建、再把改好的安装包推到屏幕上亲自点一点，那会是什么感觉？
</p>

<p>
  <strong>Qodex</strong> 就是顺着这个念头长出来的。它没有把平板当成另一台电脑的远程投影，而是直接把移植后的 Codex App Server 搬进了 HarmonyOS 设备里。点开界面，对话、文件编辑、代码审查、终端和内置浏览器都在纯 ArkUI 的原生动效里自然衔接，像一间随时可以铺开图纸的随身工作台。
</p>

{{APP_CROP:qodex|tablet:0|ui-wide|MatePad / PC 上的 Qodex 原生工作台：AI 对话、代码 Diff 与构建终端并肩展开}}

<p>
  在 MatePad、二合一和鸿蒙 PC 上，Qodex 2.0 把按需启动的 ARM64 Linux 环境也收进了同一个应用里。只要预先备好兼容的 DevEco CLI、Hvigor、SDK 与签名材料，你不必守着一台常驻云主机，就能在同一块屏幕上完成需求推演、修改代码、编译 HAP、签名并安装验收。
</p>

<p>
  换到口袋里的鸿蒙手机，它又显得格外务实——源码安安静静地留在掌心，真正吃算力的编译任务通过 SSH 交给预先配置好的构建机，日志与安装包实时回传，再经签名与 HDC 通道直接装回手机眼前。平板和手机之间扫一下码，未完的对话与项目进度便顺滑接上。
</p>

<ul class="feature-list">
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>端侧 Codex App Server</strong><span class="feature-sep"> — </span>原生 ArkUI 驱动对话、文件编辑、代码审查与终端，不再依赖卡顿的远程桌面。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>大屏本地 ARM64 Linux 闭环</strong><span class="feature-sep"> — </span>MatePad 与鸿蒙 PC 按需拉起编译环境，一站完成编辑、Hvigor 构包与装机验收。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>手机端 SSH 远端构建 + 扫码续接</strong><span class="feature-sep"> — </span>掌心轻量修改、构建机高效编译，实时回传 HAP 并通过 HDC 直接落到真机。</div></li>
</ul>

{{APP_DUO:qodex|phone:0|ui-phone|phone:1|ui-phone|从掌心代码审查到远程构建流水线，同一套工具链安静流转}}

<p class="story-whisper">
  好工具的妙处，在于灵感浮现的当下不必再等「回家打开电脑」——此刻摊开屏幕，就已经在路上了。
</p>

{{APP_CARD:qodex}}
""".strip(),

    # Card 2: Qly 巧理 — Single-app editorial essay
    2: """
<p class="lead-paragraph">
  早上八点半，咖啡刚冒出第一缕热气，收件箱里却已经躺了四十多封未读信。促销简报、系统周报、论坛提醒层层叠叠，而真正需要上午前签字的审批、今晚起飞的登机口变更，偏偏藏在第二屏的角落里。
</p>

<p>
  <strong>Qly 巧理</strong> 想改变的，正是每天清晨这最初的五分钟焦虑。打开它，扑面而来的不是密密麻麻的文件夹和刺眼红点，而是经过后台温和梳理的 <strong>AI 焦点关注卡片</strong>——账单截止日、行程提醒、待回复对话被轻声请到最前面，其余喧嚣则安静退到视野之外。所有提炼结果都在本机缓存，连同模型 Token 用量也清清楚楚，毫无黑箱感。
</p>

{{APP_CROP:qly|phone:0|ui-phone|收件箱顶部的 AI 焦点区域：账单、行程与高优邮件自然排在最前}}

<p>
  工作与私人邮箱常常散落在不同阵营，Qly 很自然地把它们收进了同一片安静的屋檐下：Google Gmail 的真实 OAuth 增量同步、Outlook 与 Microsoft 365 的 Graph 接入，以及阿里企业邮箱的 IMAP TLS 直连，已读与星标双向回写，切回电脑端依然井井有条。
</p>

<p>
  真正让人愿意长久用下去的，是阅读时那些几乎察觉不到的体贴。长篇 HTML 简报与内嵌图片安全呈现，深浅色随系统平滑过渡，遇到超宽的对账单表格只需指尖轻轻横滑；账户凭据、草稿与本机缓存各自加密安放，发信时还有防重复保护。
</p>

<ul class="feature-list">
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>本地缓存 AI 焦点卡片</strong><span class="feature-sep"> — </span>自动识别账单、航班、审批与待回复线索置顶呈现，Token 消耗透明可查。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>多协议真增量同步</strong><span class="feature-sep"> — </span>原生支持 Gmail OAuth、Outlook Graph 与阿里企业邮 IMAP TLS，双向状态实时回写。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>三端从容读信与独立加密</strong><span class="feature-sep"> — </span>超宽表格横滑、安全内嵌图片与独立加密凭据沙箱，手机、平板与 PC 同样顺手。</div></li>
</ul>

{{APP_DUO:qly|tablet:0|ui-wide|phone:1|ui-phone|从掌心阅读到平板分栏，留白与秩序一以贯之}}

{{APP_CARD:qly}}
""".strip(),

    # Card 3: Qilo — Single-app editorial essay
    3: """
<p class="lead-paragraph">
  当你的朋友在 WhatsApp 上发来晚饭定位，同事在 Signal 里确认一段密钥，开源社区的讨论又在 Telegram 群组里热火朝天地滚动——每天在不同图标之间来回切换，时间就在一次次跳出与等待里被切得支离破碎。
</p>

<p>
  <strong>Qilo</strong> 做的减法很彻底：它把三个原本割裂的世界，稳稳汇成一条安静的时间线。打开收件箱，最新对话按时间自然排开，想专注某一个圈子时轻点一下就能按协议筛选；而在「全部」视图里，那些已被你静音的群组与频道会自动隐去，只把真正找你说话的人留在眼前。
</p>

{{APP_CROP:qilo|phone:0|ui-phone|Qilo 统一时间线界面：WhatsApp、Signal 与 Telegram 在一个清爽收件箱里自然汇合}}

<p>
  市面上不少聚合客户端会图省事套一层网页，但 Qilo 选择了更笨重也更踏实的路——将三套独立的 ARM64 原生协议内核直接编译进鸿蒙应用：基于 Rust 的 <code>whatsapp-rust</code>、<code>presage</code> 与 <code>libsignal</code>，以及官方静态编译的 <code>TDLib 1.8.71</code>。三套引擎彼此隔离，没有浏览器壳子的迟钝，滑动跟手、后台也更省电。
</p>

<p>
  越是私密的对话，越经不起多一道转手。Qilo 的每一条消息都由你的设备直连官方加密节点，不经过任何第三方中转服务器；本地记录落盘于独立加密沙箱与 SQLCipher，会话凭据交由鸿蒙系统 Asset Store 守护。
</p>

<ul class="feature-list">
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>三套 ARM64 原生协议内核</strong><span class="feature-sep"> — </span>真编译内置 whatsapp-rust、presage/libsignal 与 TDLib，告别网页套壳卡顿。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>端侧直连零中转</strong><span class="feature-sep"> — </span>消息直连各平台官方加密节点，SQLCipher 本地库 + Asset Store 守护会话密钥。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>静音退隐统一时间线</strong><span class="feature-sep"> — </span>「全部」视图自动过滤静音群组与频道，可一键按协议切回单一社交圈。</div></li>
</ul>

{{APP_DUO:qilo|phone:1|ui-phone|tablet:0|ui-wide|从手机端侧加密直连到平板双栏会话，三种协议在同一套原生设计语言下和谐共处}}

{{APP_CARD:qilo}}
""".strip(),

    # Card 4: Qtube 领衔 · 鸿蒙 4K 观影与动态 (Multi-app: apps 5, 6, 3 — rich functional walkthrough per app!)
    4: """
<p class="lead-paragraph">
  晚饭后的客厅灯光暗下来，一天里最松弛的两个小时才算真正开始。看一支画面通透的 4K 纪录片，切出去刷几条全球科技圈的实时讨论，睡前再确认一遍明天有没有漏掉的账单与行程——下面这三款原生鸿蒙应用，各自用截然不同的工程解法，接住了一整晚的轻松节奏。
</p>

<section class="story-section">
  <h2 class="app-heading">Qtube</h2>
  <p>
    打开 <strong>Qtube</strong>，最直观的感受是「没有多余的推销」。它用纯 ArkUI 重写了整个发现与订阅流，从首页推荐、频道主页到分层评论区都保持克制排版，而核心播放层则直接接入影音玩家最信赖的 <code>libmpv</code> 硬解引擎，高码率 4K 与 HDR 画面起播干脆、拖拽进度条几乎没有掉帧迟滞。
  </p>
  <p>
    更贴近真实观影习惯的是它对系统级多任务能力的吃透：追长技术讲座时可以缩进鸿蒙系统画中画边看边记笔记，通勤或睡前干脆切去熄屏后台纯听音频；刷竖屏 Shorts 时支持顺滑上下手势切换，本地数据库还会默默记住你每次停下的精确秒数，隔天回来无缝续播。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>libmpv 原生 4K 硬解</strong><span class="feature-sep"> — </span>支持多档分辨率、倍速调节与硬解渲染，大屏平板与手机画面同样锐利流畅。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>画中画与熄屏后台播控</strong><span class="feature-sep"> — </span>深度联动系统播控中心，锁屏、切应用也能连续收听播客与长视频音轨。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>手势 Shorts 与本地续播记忆</strong><span class="feature-sep"> — </span>竖屏短视频跟手滑切，本地自动记录观看进度，完全开源透明。</div></li>
  </ul>
  {{APP_CROP:qflick|phone:0|ui-phone|Qtube 原生观影界面：4K 硬解播放与清爽分层评论流}}
  {{APP_CARD:qflick}}
</section>

<hr class="story-divider" />

<section class="story-section">
  <h2 class="app-heading">Quitter</h2>
  <p>
    长片看累了，切进 <strong>Quitter</strong> 翻翻世界各地的新鲜动态会格外轻快。它坚持 100% 纯血 ArkUI 绘制时间线，不塞入笨重网页壳，列表惯性滚动、顶部新帖提醒与双击顺滑回顶都带着鲜明的原生跟手感。
  </p>
  <p>
    读长串讨论时，子回复沿着原位层级清楚铺开，不会像传统单列列表那样看几层就丢了上下文；遇到多图摄影帖，全屏手势缩放与横滑切换利落干脆。更贴心的是离线快照机制——应用会悄悄缓存近 12 小时读过的 32 条内容与阅读位置，进出地铁隧道也不怕白屏，还能在 12 套个性图标里换一个合眼缘的桌面徽章。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>五维分类搜索 + 层级回复</strong><span class="feature-sep"> — </span>热门、最新、用户、媒体、列表一键切分，长讨论脉络原位展开不迷路。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>12 小时离线快照</strong><span class="feature-sep"> — </span>自动保存近期阅读记录与精确滚动位，弱网或离线打开依旧从容续读。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>折叠屏双栏与 12 套图标</strong><span class="feature-sep"> — </span>大屏自动展开时间线与详情双栏，支持自由切换个性化桌面图标。</div></li>
  </ul>
  {{APP_CROP:quitter|phone:0|ui-phone|Quitter 时间线与五维搜索界面：纯血 ArkUI 轻快手感}}
  {{APP_CARD:quitter}}
</section>

<hr class="story-divider" />

<section class="story-section">
  <h2 class="app-heading">Qly 巧理</h2>
  <p>
    合上手机前，没人想在几十封订阅促销信里翻找明天早上的登机提醒。<strong>Qly 巧理</strong> 把 Gmail、Outlook 与阿里企业邮汇聚到同一片界面里，由本机缓存的 AI 焦点关注卡片提前将账单、行程与待回复邮件轻声托到最上方。
  </p>
  <p>
    读完顶部的三两张焦点卡片、随手标好已读或星标，状态便双向回写至各邮箱服务端；明早打开电脑，一切早已井井有条。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>AI 焦点优先呈现</strong><span class="feature-sep"> — </span>自动提炼高优行程、账单与重要来信，睡前一眼扫完即可安心放下设备。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>多邮箱双向增量同步</strong><span class="feature-sep"> — </span>覆盖 Gmail、Outlook / M365 与阿里企业邮，已读星标实时一致。</div></li>
  </ul>
  {{APP_CROP:qly|phone:0|ui-phone|Qly 焦点关注视图：把真正重要的邮件托在视野最前方}}
  {{APP_CARD:qly}}
</section>
""".strip(),

    # Card 5: Quitter 与本周值得装的新锐应用 (Multi-app: apps 6, 4, 5, 3)
    5: """
<p class="lead-paragraph">
  判断一款鸿蒙应用有没有真正在打磨细节，不用先看很长的功能表——手指松开后列表停住的阻尼、大屏展开时多栏衔接的比例、还有断网瞬间的从容程度，都会替开发者说真话。本周这四款纯血原生新作，覆盖阅读动态、跨协议聊天、4K 影音与智能邮件，每一款都藏着扎实的技术底子。
</p>

<section class="story-section">
  <h2 class="app-heading">Quitter</h2>
  <p>
    很多第三方社交客户端输就输在「重」和「乱」。<strong>Quitter</strong> 反其道而行之，在纯血 ArkUI 之上搭出一套异常轻盈的 X 阅读流：官方网页通道完成登录与 2FA 验证，既守住账号安全，又保留原生级别的滑动流畅度。
  </p>
  <p>
    无论是按「热门 / 最新 / 用户 / 媒体 / 列表」五维精准检索，还是在平板与折叠屏上左侧刷时间线、右侧直接展开整串层级回复，都显得干脆利落。搭配 12 小时本地离线快照，通勤途中断网也能接着把刚才没看完的长帖读完。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>纯血 ArkUI 丝滑流式排版</strong><span class="feature-sep"> — </span>多图网格、全屏手势缩放与双击回顶响应极快，告别网页卡顿。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>原位层级回复与离线快照</strong><span class="feature-sep"> — </span>长讨论上下文一目了然，近 12 小时 32 条动态自动缓存续读。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>12 套个性桌面图标</strong><span class="feature-sep"> — </span>内建多风格图标主题，随心搭配你的鸿蒙主屏美学。</div></li>
  </ul>
  {{APP_DUO:quitter|phone:0|ui-phone|phone:1|ui-phone|时间线搜索与多图手势看图界面：克制清爽、一滑到底}}
  {{APP_CARD:quitter}}
</section>

<hr class="story-divider" />

<section class="story-section">
  <h2 class="app-heading">Qilo</h2>
  <p>
    跨国团队和开源圈子里，WhatsApp、Signal 与 Telegram 往往一个都少不了。<strong>Qilo</strong> 把三套独立的 ARM64 原生协议引擎（<code>whatsapp-rust</code>、<code>presage/libsignal</code>、<code>TDLib</code>）直接编译进同一个鸿蒙应用，彻底省掉每天在三款 App 之间反复切换的心神。
  </p>
  <p>
    它在信息降噪上尤其懂得克制：默认「全部」收件箱会自动藏起你已经静音的喧闹群组，需要时轻点顶部协议标签就能切回单个平台；所有消息均由设备直连官方加密服务器，本地聊天记录存入 SQLCipher 加密库，凭据托管于系统 Asset Store。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>三引擎原生融合</strong><span class="feature-sep"> — </span>三大加密协议在端侧原生隔离运行，比网页聚合方案更省电也更跟手。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>静音群组智能退隐</strong><span class="feature-sep"> — </span>主收件箱聚焦真正需要回复的人，不被海量频道推送淹没。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>无中转端侧隐私守护</strong><span class="feature-sep"> — </span>零第三方服务器经手，SQLCipher 与鸿蒙 Asset Store 双重护航。</div></li>
  </ul>
  {{APP_CROP:qilo|phone:0|ui-phone|Qilo 聚合收件箱：三条加密消息流在同一个清爽界面里汇合}}
  {{APP_CARD:qilo}}
</section>

<hr class="story-divider" />

<section class="story-section">
  <h2 class="app-heading">Qtube</h2>
  <p>
    想在鸿蒙设备上安安静静看高码率长视频，<strong>Qtube</strong> 是少见的「内核硬核、界面干净」之作。底层靠 <code>libmpv</code> 硬件解码稳稳撑起 4K 画面，上层则用纯 ArkUI 呈现出清透的频道订阅流、画中画悬浮窗与锁屏播控体验。
  </p>
  <p>
    无论是倍速刷技术分享、后台听访谈音频，还是碎片时间上下手势翻看 Shorts，本地进度记录都会替你接住上次离开的那一帧。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>libmpv 4K 硬解与倍速</strong><span class="feature-sep"> — </span>流畅驾驭高码率视频流，清晰度与音轨切换顺滑无卡顿。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>系统画中画 + 后台音频</strong><span class="feature-sep"> — </span>切出聊消息或熄屏听讲都不断线，完整接入系统播控中心。</div></li>
  </ul>
  {{APP_CROP:qflick|phone:1|ui-phone|Qtube 沉浸播放与画中画体验：把注意力完整还给画面}}
  {{APP_CARD:qflick}}
</section>

<hr class="story-divider" />

<section class="story-section">
  <h2 class="app-heading">Qly 巧理</h2>
  <p>
    把邮箱做成「不会制造焦虑的软件」其实很难。<strong>Qly 巧理</strong> 用端侧缓存的 AI 焦点卡片把账单、审批和航班变动从杂乱的收件箱里单独请出来，让 Gmail、Outlook 与阿里企业邮在同一套温润排版下协同工作。
  </p>
  <p>
    长篇 HTML 邮件与宽幅对账表格支持顺滑横滑阅读，深浅色随系统平滑过渡，每个邮箱账号的凭据与离线缓存均独立加密存放。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>透明可控的 AI 摘要</strong><span class="feature-sep"> — </span>提炼高优待办与焦点提醒，本机缓存并清晰展示 Token 用量。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>三端自适应读信体验</strong><span class="feature-sep"> — </span>手机单手快阅、折叠屏与鸿蒙 PC 双栏处理，节奏同样优雅。</div></li>
  </ul>
  {{APP_CROP:qly|phone:1|ui-phone|Qly 邮件正文阅读界面：长文、图表与深浅色自然适配}}
  {{APP_CARD:qly}}
</section>
""".strip(),

    # Card 6: SafeHouse · 你的鸿蒙零知识安全空间 (Multi-app: apps 7, 3, 4, 2)
    6: """
<p class="lead-paragraph">
  越是把账号、账单、私密对话和项目源码托付给随身设备，越容易在心里留一根弦：这些真正要紧的数字资产，到底有没有握在自己手里？这一组四款鸿蒙原生作品，从密码库、邮箱、加密聊天一直延伸到端侧代码工作台，用严谨的端侧密码学为你搭起一座不靠云端黑箱的数字庇护所。
</p>

<section class="story-section">
  <h2 class="app-heading">SafeHouse</h2>
  <p>
    大多数密码管理器总让人觉得冰冷繁琐，<strong>SafeHouse</strong> 却把它打磨得像一件值得每天把玩的工艺品。在手机端，密码、通行密钥、动态验证码与安全体检排成一片通透的 2×3 液态玻璃网格；切到折叠屏、MatePad 或鸿蒙 PC 时，界面顺势舒展为高效的三栏工作台。
  </p>
  <p>
    温柔外表之下是毫不妥协的零知识安全架构：保险库在本地通过 Scrypt、HKDF-SHA256 与 AES-256-GCM（含 AAD）加密，并交由鸿蒙 <strong>HUKS TEE</strong> 不可导出硬件密钥牢牢锁住。配合专属安全填充键盘、内置 2FA 令牌、HIBP k-Anonymity 泄露体检以及基于混合逻辑时钟的无损多端同步，就算两台设备同时改了一条密码，历史记录也会安安稳稳留存。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>零知识加密 + HUKS TEE 硬件锁</strong><span class="feature-sep"> — </span>密钥不出安全芯片，必须通过面容、指纹或锁屏验证才能解封保险库。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>安全填充键盘 + 实时 2FA + HIBP 体检</strong><span class="feature-sep"> — </span>登录一键填充账号与动态口令，不泄露明文即可排查弱密码与泄露风险。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>混合逻辑时钟无损同步</strong><span class="feature-sep"> — </span>近场分布式 KV 与不可变增量包字段级合并，并发编辑永不丢旧密码。</div></li>
  </ul>
  {{APP_CROP:safehouse|phone:0|ui-phone|SafeHouse 2×3 液态玻璃主界面：光感通透，所有凭证一目了然}}
  {{APP_CARD:safehouse}}
</section>

<hr class="story-divider" />

<section class="story-section">
  <h2 class="app-heading">Qly 巧理</h2>
  <p>
    邮箱几乎是所有重要账号的「最后一道找回钥匙」。<strong>Qly 巧理</strong> 把每个邮箱账号的授权凭据、草稿与本机缓存彼此独立加密隔离，发信时还内建防重复发送保护。
  </p>
  <p>
    遇到异地登录告警、账单扣款或重要审批邮件，AI 焦点卡片会在第一时间将它提到收件箱最前端，让你不错过任何涉及账号与资金安全的关键信号。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>分账号独立加密沙箱</strong><span class="feature-sep"> — </span>Gmail、Outlook 与阿里企业邮凭据与本地缓存隔离加密存储。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>关键安全提醒前置</strong><span class="feature-sep"> — </span>账单与异常验证邮件自动聚合成焦点卡片，告别大海捞针。</div></li>
  </ul>
  {{APP_CROP:qly|phone:0|ui-phone|Qly 焦点卡片区域：异常通知与账单提醒第一时间落入视线}}
  {{APP_CARD:qly}}
</section>

<hr class="story-divider" />

<section class="story-section">
  <h2 class="app-heading">Qilo</h2>
  <p>
    对于重视沟通边界的人来说，「不经第三方中转」是不可让步的底线。<strong>Qilo</strong> 在鸿蒙端侧直接运行 WhatsApp、Signal 与 Telegram 三套原生加密内核，端到端密钥始终留在你的设备上，聊天记录落盘 SQLCipher 加密数据库，凭据交由鸿蒙系统 Asset Store 托管。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>端侧直连官方加密节点</strong><span class="feature-sep"> — </span>绝不经第三方云中转转发聊天明文，协议层原生隔离。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>SQLCipher + Asset Store</strong><span class="feature-sep"> — </span>本地聊天记录与登录会话全面受系统级安全存储保护。</div></li>
  </ul>
  {{APP_CROP:qilo|phone:1|ui-phone|Qilo 端侧加密保护详情：三协议直连、本地密文存储}}
  {{APP_CARD:qilo}}
</section>

<hr class="story-divider" />

<section class="story-section">
  <h2 class="app-heading">Qodex</h2>
  <p>
    对开发者而言，安全感同样意味着「源码留在自己掌控的设备里」。<strong>Qodex</strong> 把 Codex App Server 直接运行在鸿蒙端侧，无论是平板本地拉起 ARM64 Linux 环境直接编译，还是手机通过你自己的 SSH 密钥连接自有构建机，代码仓库与构建产物都清晰留在可控边界之内。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>源码本地留存</strong><span class="feature-sep"> — </span>在 MatePad、鸿蒙 PC 与手机上直接检视 Diff 与完整工程目录。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>可控本地/自有构建流</strong><span class="feature-sep"> — </span>不依赖陌生第三方云编译平台，签名与 HDC 安装全程透明。</div></li>
  </ul>
  {{APP_CROP:qodex|pc_2in1:0|ui-wide|Qodex 桌面级开发工作台：源码、Diff 与终端一目了然}}
  {{APP_CARD:qodex}}
</section>
""".strip(),

    # Card 7: Q 系列鸿蒙全家桶一周精选 (Multi-app: apps 3, 4, 5, 6, 7)
    7: """
<p class="lead-paragraph">
  给一台新到手的鸿蒙设备装软件，最难得的不是「每个需求都能凑合找个替代品」，而是从清晨到深夜打开的每一款应用，都带着同一种克制、细腻的纯血原生手感。这一周，我们顺着一天里真实的五个时刻，把 Q 系列五款代表作逐一拆解给你看。
</p>

<section class="story-section">
  <h2 class="app-heading">Qly 巧理</h2>
  <p>
    清晨八点半，先用 <strong>Qly 巧理</strong> 把一天的主次理顺。它通过原生 OAuth、Graph 与 IMAP TLS 聚合你的 Gmail、Outlook 和阿里企业邮，并由本机缓存的 AI 焦点关注卡片把账单到期日、航班动态和重要审批提前置顶，不必再被几十封推广简报分散精力。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>AI 焦点置顶 + 透明 Token</strong><span class="feature-sep"> — </span>重点来信一眼直达，本地缓存、用量清晰。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>多邮箱双向同步</strong><span class="feature-sep"> — </span>支持超宽报表横滑与深浅色平滑过渡，三端读信同样舒展。</div></li>
  </ul>
  {{APP_CROP:qly|phone:0|ui-phone|清晨的收件箱：AI 焦点卡片帮你用两分钟看清全天重点}}
  {{APP_CARD:qly}}
</section>

<hr class="story-divider" />

<section class="story-section">
  <h2 class="app-heading">Qilo</h2>
  <p>
    上午进入跨团队沟通节奏，<strong>Qilo</strong> 把 WhatsApp、Signal 与 Telegram 三个圈子收束成一条干净的统一时间线。三套 ARM64 原生协议内核直连官方加密节点、不经过任何中转服务器，且在「全部」视图里自动隐去静音群组，让你只回应真正找你的人。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>三协议原生内核直连</strong><span class="feature-sep"> — </span>内置 whatsapp-rust、libsignal 与 TDLib，轻快省电不套壳。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>SQLCipher 端侧加密</strong><span class="feature-sep"> — </span>聊天落盘加密、凭据托管系统 Asset Store，隐私边界清晰。</div></li>
  </ul>
  {{APP_CROP:qilo|phone:0|ui-phone|上午的跨国协作：一个收件箱承接三套加密协议}}
  {{APP_CARD:qilo}}
</section>

<hr class="story-divider" />

<section class="story-section">
  <h2 class="app-heading">Qtube</h2>
  <p>
    午休或者晚饭之后，打开 <strong>Qtube</strong> 让大脑彻底放空。纯 ArkUI 浏览流搭配 <code>libmpv</code> 硬解引擎，4K 高清画面清澈顺滑；无论是开系统画中画边看边聊、熄屏后台听播客，还是上下手势刷 Shorts，本地数据库都会默默记牢你的上次进度。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>libmpv 4K 硬解引擎</strong><span class="feature-sep"> — </span>高码率视频秒开流畅，清晰度与倍速切换丝滑不卡顿。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>画中画与熄屏听视频</strong><span class="feature-sep"> — </span>完整对接鸿蒙系统播控中心，并自动持久化每条视频播放位置。</div></li>
  </ul>
  {{APP_CROP:qflick|phone:0|ui-phone|傍晚的松弛时刻：原生 4K 硬解与无打扰观影界面}}
  {{APP_CARD:qflick}}
</section>

<hr class="story-divider" />

<section class="story-section">
  <h2 class="app-heading">Quitter</h2>
  <p>
    临睡前刷一会儿社区与创作者动态，<strong>Quitter</strong> 凭纯血 ArkUI 带来了极其跟手的滑动质感。五维分类搜索、全屏多图手势浏览、原位展开的层级回复，加上 12 小时本地离线快照与 12 款可选桌面图标，让信息浏览重新变得轻盈愉悦。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>双栏大屏 + 层级回复</strong><span class="feature-sep"> — </span>手机顺手单滑、折叠屏与平板双栏同看，长讨论不丢上下文。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>离线快照与个性图标</strong><span class="feature-sep"> — </span>自动留存近期 32 条阅读进度，内置 12 套个性图标随心更换。</div></li>
  </ul>
  {{APP_CROP:quitter|phone:0|ui-phone|夜晚的片刻漫游：原生时间线与五维快捷搜索}}
  {{APP_CARD:quitter}}
</section>

<hr class="story-divider" />

<section class="story-section">
  <h2 class="app-heading">SafeHouse</h2>
  <p>
    撑起这一整天所有账号、通行密钥与二步验证码的，是安静守在底层的 <strong>SafeHouse</strong>。液态玻璃质感搭配三栏大屏工作台，内部以 AES-256-GCM 与鸿蒙 HUKS TEE 不可导出硬件密钥构筑零知识保险库，配合专属安全填充键盘与无损多端同步，把安心变成每天顺手的小动作。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>HUKS TEE 零知识保险库</strong><span class="feature-sep"> — </span>硬件级加密守护密码、通行密钥与 2FA 令牌，支持 HIBP 隐私体检。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>专属安全键盘 + 无损同步</strong><span class="feature-sep"> — </span>一键安全填密，多设备并发修改也能完整保留历史密码。</div></li>
  </ul>
  {{APP_CROP:safehouse|phone:0|ui-phone|全天候的零知识守护：SafeHouse 液态玻璃密码库}}
  {{APP_CARD:safehouse}}
</section>
""".strip(),

    # Card 8: SafeHouse 界面抢先看 — Single-app visual & feature essay
    8: """
<p class="lead-paragraph">
  大多数密码管理器总像一张严肃的财务账本——你知道它很重要，却只在忘记密码的那几秒才勉强点开。SafeHouse 换了一种脾气：把所有严密的密码学藏进幕后，把每天与你见面的屏幕，打磨成一块温润通透的液态玻璃。
</p>

<p>
  指尖点开 <strong>SafeHouse</strong>，鸿蒙 API 26 的沉浸光感材质轻轻浮现出来。在手机上，全部凭证、通行密钥、动态验证码、安全笔记与隐私体检整齐落在一片 <strong>2×3 液态玻璃网格</strong>里，光影会随着深浅色主题缓缓呼吸；当你换到折叠屏、MatePad 或鸿蒙 PC，空间又会顺其自然地舒展为从容的三栏工作台。
</p>

{{APP_CROP:safehouse|phone:0|ui-phone|2×3 液态玻璃分类网格：每一块玻璃都透出柔和的光感层次}}

<p>
  好看绝不是妥协的借口。保险库全程在端侧以 Scrypt、HKDF-SHA256 与 AES-256-GCM（含 AAD）加密，并交由鸿蒙 <strong>HUKS TEE</strong> 不可导出硬件密钥包裹，只有面容、指纹或锁屏密码验证通过才会解封。
</p>

<p>
  日常登录网站或 App 时，切出专属的 <strong>SafeHouse 安全填充键盘</strong>，密码与动态 2FA 验证码一键落位，内置的 HIBP k-Anonymity 体检会在不泄露明文的前提下悄悄提醒你哪些旧密码该换了。跨设备同步则通过近场分布式 KV 与不可变增量包，借助混合逻辑时钟做到字段级无损合并——就算两台设备同时改了一条密码，历史记录也会安安稳稳留给你。
</p>

<ul class="feature-list">
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>手机液态玻璃 × 大屏三栏工作台</strong><span class="feature-sep"> — </span>自适应手机、折叠屏、MatePad 与鸿蒙 PC，视觉通透且高效。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>安全填充键盘与内置 TOTP</strong><span class="feature-sep"> — </span>登录瞬间自动填密码与 6 位动态验证码，无需来回切屏复制。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>HIBP 隐私体检 + 无损合并同步</strong><span class="feature-sep"> — </span>零明文泄露检测高危口令，混合逻辑时钟确保多端修改零丢失。</div></li>
</ul>

{{APP_DUO:safehouse|phone:1|ui-phone|tablet:0|ui-wide|动态 2FA 安全键盘与大屏三栏工作台：严谨，也可以很美}}

<p class="story-whisper">
  当一把锁做得像一件工艺品，保护隐私这件事，也就少了许多心理负担。
</p>

{{APP_CARD:safehouse}}
""".strip(),

    # Card 9: Qly × Qtube · 工作娱乐双绝 (Multi-app: apps 3, 5)
    9: """
<p class="lead-paragraph">
  同一台鸿蒙设备，在早上九点和晚上九点其实扮演着完全不同的角色。前者需要头脑清醒、帮你在信息洪流里迅速抓住要紧事；后者则该卸下紧绷，把 4K 画质、通透音轨和松弛感完完整整还给你。
</p>

<section class="story-section">
  <h2 class="app-heading">Qly 巧理</h2>
  <p>
    白天的节奏总是很密。<strong>Qly 巧理</strong> 把 Gmail、Outlook / Microsoft 365 与阿里企业邮安静地收进同一座收件箱，不再需要反复切换三四个客户端。本机缓存的 AI 焦点关注卡片会在你打开屏幕的第一秒，就把账单截止日、登机口变化与待确认审批挑出来排在最前。
  </p>
  <p>
    处理长篇项目周报或超宽财务对账单时，排版自适应横滑顺滑自然；已读与星标实时双向回写，发信自带防重复保护，连每个邮箱账号的凭据与离线缓存都相互独立加密隔离，让白天的工作干净利落。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>AI 焦点优先梳理</strong><span class="feature-sep"> — </span>自动过滤营销杂音，把账单、行程与高优待办稳稳置顶。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>三大主流邮箱协议齐聚</strong><span class="feature-sep"> — </span>Gmail OAuth、Outlook Graph 与阿里企业邮 IMAP TLS 一站双向同步。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>手机、平板与 PC 无缝衔接</strong><span class="feature-sep"> — </span>大屏分栏浏览、长表格横滑阅读与防重发机制，办公效率拉满。</div></li>
  </ul>
  {{APP_CROP:qly|tablet:0|ui-wide|白天的秩序感：Qly 巧理在大屏分栏下的从容收件箱}}
  {{APP_CARD:qly}}
</section>

<hr class="story-divider" />

<section class="story-section">
  <h2 class="app-heading">Qtube</h2>
  <p>
    夜幕降临，合上工作邮件，把整块屏幕交给 <strong>Qtube</strong>。它抛弃繁复冗余的干扰元素，用纯血 ArkUI 打造清澈的订阅与频道浏览流，底层则以 <code>libmpv</code> 原生硬件解码撑起顺滑细腻的 4K 画面。
  </p>
  <p>
    窝在沙发上全屏看一支纪录片，或者缩成系统画中画边看边和朋友聊几句，睡前甚至可以熄屏后台只听声音；上下手势切换 Shorts 时，本地续播记忆总会体贴地接住你离开时的那一秒。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>libmpv 原生 4K 硬解</strong><span class="feature-sep"> — </span>高码率清晰画面与流畅倍速控制，充分发挥鸿蒙屏幕素质。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>系统画中画 + 熄屏后台听</strong><span class="feature-sep"> — </span>深度集成系统播控中心，多任务切换观影听课两不误。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>手势 Shorts 与断点续播</strong><span class="feature-sep"> — </span>本地自动记住上次播放进度，开源透明、持续追更。</div></li>
  </ul>
  {{APP_CROP:qflick|tablet:0|ui-wide|夜晚的沉浸感：Qtube 大屏 4K 观影与清晰信息布局}}
  {{APP_CARD:qflick}}
</section>
""".strip(),

    # Card 10: 鸿蒙原生装机热榜 (Multi-app: apps 2, 3, 4, 5, 6)
    10: """
<p class="lead-paragraph">
  换上一台全新的 HarmonyOS NEXT 设备后，最先被问起的问题往往很朴素：「大家每天真正在用、装完就不想卸的原生应用有哪些？」下面这五款社区人气最高的作品，从端侧编码、智能邮箱、加密聚合聊天到 4K 观影和 X 时间线，正好拼出一份经得起日用检验的开荒清单。
</p>

<section class="story-section">
  <h2 class="app-heading">Qodex</h2>
  <p>
    把 Codex App Server 搬到鸿蒙端侧的原生 AI 开发工作台。平板与鸿蒙 PC 上可按需启动 ARM64 Linux 环境完成改代码、Hvigor 构包、签名到真机安装的一体闭环；手机上则轻巧对接自有 SSH 构建机与 HDC 调试通道，让灵感不必再等到回到书桌前。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>端侧全功能开发工作台</strong><span class="feature-sep"> — </span>原生 ArkUI 串联对话、文件 Diff、终端与内置预览浏览器。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>大屏本机构建 × 手机远程协同</strong><span class="feature-sep"> — </span>扫码即可无缝接续项目会话与编译流水线。</div></li>
  </ul>
  {{APP_CROP:qodex|tablet:0|ui-wide|Qodex 原生开发工作台：平板与 PC 上直接完成编辑与构建}}
  {{APP_CARD:qodex}}
</section>

<hr class="story-divider" />

<section class="story-section">
  <h2 class="app-heading">Qly 巧理</h2>
  <p>
    「重要的，自然在前」是它最打动人的地方。把 Gmail、Outlook 与阿里企业邮汇聚进同一个清爽收件箱，用本地缓存的 AI 焦点卡片把账单、行程与高优审批稳稳置顶，读信优雅、账号凭据独立加密。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>AI 焦点关注卡片</strong><span class="feature-sep"> — </span>关键来信自动提炼置顶，本机缓存且用量透明。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>多协议双向同步</strong><span class="feature-sep"> — </span>支持宽表格横滑与三端响应式排版，读信毫不费力。</div></li>
  </ul>
  {{APP_CROP:qly|phone:0|ui-phone|Qly AI 焦点收件箱：从早间第一封信开始保持清醒秩序}}
  {{APP_CARD:qly}}
</section>

<hr class="story-divider" />

<section class="story-section">
  <h2 class="app-heading">Qilo</h2>
  <p>
    用三套真正编译进 ARM64 端侧的原生协议内核，把 WhatsApp、Signal 与 Telegram 织进同一条清爽时间线。告别浏览器套壳与多软件折返，默认隐藏静音群组，直连官方加密节点并由 SQLCipher 守护本地消息库。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>三协议原生隔离引擎</strong><span class="feature-sep"> — </span>直连官方节点、无中转服务器，滑动流畅省电。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>统一收件箱自动降噪</strong><span class="feature-sep"> — </span>静音群组自动退隐，专注真正重要的跨国对话。</div></li>
  </ul>
  {{APP_CROP:qilo|phone:0|ui-phone|Qilo 多协议统一时间线：三个加密世界，一个安静入口}}
  {{APP_CARD:qilo}}
</section>

<hr class="story-divider" />

<section class="story-section">
  <h2 class="app-heading">Qtube</h2>
  <p>
    开源透明的纯血原生鸿蒙视频客户端，将清爽 ArkUI 浏览流与 <code>libmpv</code> 硬解引擎结合在一起。支持 4K 高清播放、系统画中画、熄屏后台听音频、手势 Shorts 与本地断点续播。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>libmpv 4K 硬件解码</strong><span class="feature-sep"> — </span>高清播放与倍速控制稳定流畅，大屏手机同样出色。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>系统画中画与续播记忆</strong><span class="feature-sep"> — </span>后台听音频不中断，本地持久化保存每段观看进度。</div></li>
  </ul>
  {{APP_CROP:qflick|phone:0|ui-phone|Qtube 4K 观影界面：干净专注、流畅跟手}}
  {{APP_CARD:qflick}}
</section>

<hr class="story-divider" />

<section class="story-section">
  <h2 class="app-heading">Quitter</h2>
  <p>
    纯血 ArkUI 绘制的 X 客户端，双栏时间线轻快跟手。支持五维分类搜索、全屏多图手势浏览、原位展开的层级回复，并贴心内置 12 小时离线阅读快照与 12 套个性桌面图标。
  </p>
  <ul class="feature-list">
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>五维搜索 + 层级讨论流</strong><span class="feature-sep"> — </span>热门、最新、用户、媒体、列表一键筛选，回复脉络清晰。</div></li>
    <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>离线快照 + 双栏大屏</strong><span class="feature-sep"> — </span>弱网也能接续阅读，折叠屏与平板自动展开双栏视图。</div></li>
  </ul>
  {{APP_CROP:quitter|phone:0|ui-phone|Quitter 原生时间线与多图阅读流}}
  {{APP_CARD:quitter}}
</section>
""".strip(),

    # Card 11: 开源鸿蒙应用 · GitHub Release 一键上架
    11: """
<p class="lead-paragraph">
  许多让人眼前一亮的鸿蒙独立应用，起初都只是某个深夜被推送到 GitHub Releases 里的第一个 <code>.hap</code> 文件。代码写得再用心，如果只静静躺在仓库角落里，很少有人会恰好路过它。
</p>

<p>
  我们在 Qmart 里搭起了一条轻盈的发布通道，就是想省去独立开发者反复搬运安装包、手动填表格的繁琐。不管你的项目完全开源，还是只习惯在 GitHub Releases 分发编译好的 <code>.hap</code> 或 <code>.app</code> 安装包，只要填入仓库地址，服务端便会自动解析真实包名、版本号、最低兼容 API、声明权限与清晰图标，顺带整理好更新日志与三端截图。
</p>

<p>
  上架之后，你依然可以把全部精力留给写代码本身。Qmart 会以温和恰当的频率自动检查仓库的新 Release，用户下拉详情页也能随时手动刷新；一旦你发布了新版本，已安装用户便会收到 <strong>WebPush</strong> 更新提醒与角标提示，像使用系统商店一样自然完成升级。
</p>

<p>
  如果你发现社区已经提前收录了你的开源作品，随时可以通过 GitHub 文件、Release、DNS TXT 或签名证书完成开发者认领，点亮专属认证蓝盾并接管多端展示。同时支持关联华为应用市场（AppGallery）或 AppTest 邀测链接，让用户自由选择最顺手的安装通道。
</p>

<ul class="feature-list">
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>GitHub Release 自动解析与追更</strong><span class="feature-sep"> — </span>自动提取包名、图标、最低 API 与权限清单，新版本发布即时推送提醒。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>多渠道认领与官方蓝盾</strong><span class="feature-sep"> — </span>支持仓库文件、Release、DNS TXT 与 HAP 证书四种权属核验方式。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>AppGallery / AppTest 直连联动</strong><span class="feature-sep"> — </span>已上架或邀测应用可在详情页直接展示官方徽章与一键跳转入口。</div></li>
</ul>

<p class="story-whisper">
  支持 Google 一键登录与邮箱注册。带上你的 GitHub 仓库或本地安装包，让更多鸿蒙用户遇见你的作品。
</p>

{{DEV_UPLOAD_CTA}}
""".strip(),

    # Card 12: Qflick 1.0.0 — Milestone single-app editorial essay
    12: """
<p class="lead-paragraph">
  一款每天晚上都要打开的视频客户端，真正的试金石从来不是宣传页上的参数，而是三个最挑剔的日常瞬间：4K HDR 高码率画面能不能稳如磐石、挂在后台待机一整天会不会悄悄吃掉电量，以及戴着耳机听完二十分钟长访谈再点亮屏幕时，声音与画面能不能毫无卡顿地瞬间衔接。历时上百个迭代版本，<strong>Qflick</strong> 终于带着 <strong>1.0.0</strong> 正式版交出了一份扎实答卷。
</p>

<p>
  <strong>Qflick</strong> 是一款开源透明的纯血鸿蒙原生视频客户端。它用简洁克制的 ArkUI 重构了首页发现、频道主页、订阅动态、直播聊天与分层评论流，而把真正决定观影质感的播放核心交给了影音玩家最信赖的 <code>libmpv</code> 原生硬解引擎。搭配严格校验的硬件解码白名单与 <code>#EXT-X-DISCONTINUITY</code> 清晰度无缝切换机制，即便网络波动触发自适应码率切换（ABR），高码率 4K 与 HDR 画面也彻底告别花屏与掉帧，起播干脆、拖动进度条指哪打哪。
</p>

{{APP_CROP:qflick|tablet:0|ui-wide|Qflick 大屏原生观影界面：libmpv 4K 硬解播放与清爽分层信息布局}}

<p>
  迈入 1.0 时代，近期改动把重点押在了最容易被忽视的「底层功耗」与「后台回切体验」上。全新的协同功耗引擎 <code>WebPowerCoordinator</code> 会在后台与不可见状态自动暂停冗余 WebView 渲染、清理空闲动画与高频计时器唤醒，在完全不影响后台听音频的前提下，让待机功耗与机身发热大幅回落。
</p>

<p>
  针对长时后台听音后返回前台容易出现数秒静音断层的顽疾，Qflick 1.0 引入了自研的 <code>Fmp4AudioCover</code> 音频覆盖引擎——基于 ISO-BMFF <code>moof</code>/<code>trun</code> 盒结构的 AAC 帧级切片重构，即便上游音视频分片时长天然错位（10 秒音频与 5 秒视频交错），每一段动态重建的 HLS <code>.m4s</code> 分片依然严丝合缝覆盖完整音轨。配合精准的时间轴锚点对齐与平滑音量交叉淡入，切回前台半秒内即可拉回视频画面，全程不断声、不跳秒。
</p>

<ul class="feature-list">
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>1.0 待机功耗深度瘦身</strong><span class="feature-sep"> — </span>引入 WebPowerCoordinator 协同暂停隐藏 WebView、空闲动效与后台唤醒，待机更省电且零影响后台播放。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>无断层后台听音与前台秒回</strong><span class="feature-sep"> — </span>自研 Fmp4AudioCover ISO-BMFF AAC 帧级切片与平滑音量淡入，长时后台切回前台半秒恢复画面不断声。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>libmpv 4K HDR 硬解与防花屏</strong><span class="feature-sep"> — </span>硬件解码白名单配合 #EXT-X-DISCONTINUITY 自适应切换机制，高码率 4K 流畅锐利、彻底消除 ABR 花屏。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>拖拽迷你窗、系统画中画与全场景续播</strong><span class="feature-sep"> — </span>支持自由拖拽应用内迷你播放器、系统画中画、锁屏播控、手势 Shorts、离线下载与本地 SQLite 精准续播。</div></li>
</ul>

{{APP_DUO:qflick|phone:0|ui-phone|phone:1|ui-phone|手机端发现流与沉浸播放体验：手势 Shorts、可拖拽迷你窗与熄屏后台播控自然衔接}}

<p class="story-whisper">
  不打扰的省电、不断声的回切、不花屏的 4K——好的播放器只把最纯粹的画面与声音留给你。
</p>

{{APP_CARD:qflick}}
""".strip(),

    # Card 13: Qwitter 1.0.1 — Architecture rewrite single-app editorial essay
    13: """
<p class="lead-paragraph">
  刷时间线本该是一件轻盈顺手的事：手指轻轻一滑，文字、多图、视频与长串讨论如水流般铺开，没有网页套壳的卡顿迟滞，也没有在帖子和评论之间来回迷路的焦躁。随着 <strong>Qwitter 1.0.1</strong> 正式亮相，这款开源纯血鸿蒙 X 客户端完成了一次从状态架构到视频引擎的彻底重塑。
</p>

<p>
  近期 1.0 系列最核心的跃升，是整套工程全面重写至 <strong>ArkUI V2 模块化架构</strong>。它彻底告别了旧版单页重结构与高频后台轮询，改以事件驱动的被动 GraphQL / REST 拦截、加密 SQLite 缓存秒开、预分词富文本以及按帖隔离的 <code>@ObservedV2</code> 细粒度状态驱动交互——点赞、转发、书签更新精准落到单条卡片，滑动惯性干净利落，后台负载也明显下降。
</p>

{{APP_CROP:qwitter|tablet:0|ui-wide|Qwitter 大屏多栏界面：ArkUI V2 丝滑时间线与原生媒体预览并肩展开}}

<p>
  视频与富媒体体验同样迎来了跨越式进化。Qwitter 内嵌了 <strong><code>libmpv</code> + <code>OHCodec</code> 原生硬件视频管线</strong>，叠加 Vulkan 着色器缓存、Keep-Alive 本地 HLS/MP4 中继与双槽位乒乓预热机制，把竖屏视频的 1:1 丝滑切换与无限 X <code>ImmersiveMedia</code> 推荐视频流搬进了原生鸿蒙；切入沉浸视频流时自动停放后台 WebView 以降低 CPU 发热，并支持 HLS 分段视频后台下载直存系统相册。
</p>

<p>
  回到日常阅读细节，1.0.1 把社区反馈最密集的痛点一并熨平：时间线内自动串联同一作者的连续回复，并严格去重父子评论树、消除空隙；点击引用推文一步直达原帖，引用配图也可直接全屏展开；全新纯 ArkUI V2 渐进式多图浏览器配合 1/2/3/4 图原生网格彻底杜绝卡片复用错位与手势冲突。底部换上 HarmonyOS 6 原生<strong>悬浮液态玻璃四标签栏</strong>（首页 / 搜索 / 通知 / 私信），融合五维分类原生搜索、API 优先通知中心（全部 / 优先 / 提及）、原生私信列表与 E2EE 网页切换，还奉上 13 套黑金 Q 系列桌面图标。
</p>

<ul class="feature-list">
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>ArkUI V2 模块化重写与加密秒开</strong><span class="feature-sep"> — </span>事件驱动 GraphQL/REST 拦截、加密 SQLite 缓存与 @ObservedV2 隔离状态，告别卡顿与冗余轮询。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>libmpv + OHCodec 原生视频与无限推荐流</strong><span class="feature-sep"> — </span>Vulkan 着色器缓存与双槽位乒乓预热，支持 1:1 竖屏滑切、后台 WebView 停放降热及 HLS 视频下载入相册。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>串联话题、引用直达与纯 V2 看图器</strong><span class="feature-sep"> — </span>连续线程自动串联与评论树去重、一键跳转引用推文与配图，1/2/3/4 图原生网格与零冲突渐进看图。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>液态玻璃四标签栏、通知私信与五维搜索</strong><span class="feature-sep"> — </span>原生 HarmonyOS 6 悬浮玻璃导航，集齐五维搜索、API 通知中心、E2EE 私信切换与 13 套黑金桌面图标。</div></li>
</ul>

{{APP_DUO:qwitter|phone:0|ui-phone|phone:1|ui-phone|手机端悬浮液态玻璃导航、五维原生搜索与渐进式多图浏览体验}}

<p class="story-whisper">
  以 MIT 协议开源，用纯血原生工程把全球实时讨论装进一块通透顺手的玻璃里。
</p>

{{APP_CARD:qwitter}}
""".strip(),

    # Card 14: Aira Browser — Open-source native HarmonyOS browser editorial story
    14: """
<p class="lead-paragraph">
  浏览器是我们每天打开次数最多的效率入口，却也最容易沦为弹窗、信息流与强制跳转的重灾区。开源鸿蒙原生浏览器 <strong>Aira</strong> 用一套干净克制的工程答卷，把安静、锋利且不绑架数据的上网体验重新交回你手里。
</p>

<p>
  <strong>Aira</strong> 以 <code>GPL-3.0</code> 协议开源，原生面向 HarmonyOS NEXT 的手机、平板与二合一电脑打磨。从多标签启动恢复、按未使用时长自动收拢沉睡标签，到可拖拽排序的底部工具栏、自定义主页以及大屏端的键盘快捷键与双栏设置，它把浏览器当成真正顺手的工作台，而不是喧闹的资讯门户。
</p>

<p>
  真正让重度效率用户一用上瘾的，是它把「网页掌控权」拆解到了每个细节里：遇到动辄劫持跳转 App 的问答与资讯站点，开启外部应用跳转拦截就能安静留在浏览器里读完；公网访问默认优先 HTTPS，开启严格模式回退前主动询问，同时又不误伤局域网路由器后台。到了 <strong>v4.9.11</strong>，折叠屏从外屏展开到内屏也能无感保持原阅读位置，连 Markdown 文档里的 <code>Mermaid</code> 流程图都能完全离线查看。
</p>

<p>
  在数据与跨端协同上，Aira 社区版坚持不绑定官方云或特定账号——书签、历史、用户脚本、广告过滤规则与本机密码保险箱默认全部留在本机；当你需要跨设备接力时，接入自己的 <strong>WebDAV</strong> 或自建单所有者 <strong>Personal Server</strong>，再配合同仓库的桌面扩展 <code>Aira-sync</code>，就能直接把 Chromium 与 Firefox 接进同一套跨端标签与页面推送体系。
</p>

<ul class="feature-list">
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>全能网页工具箱与离线 Mermaid</strong><span class="feature-sep"> — </span>原生支持用户脚本、广告与手动元素隐藏、可配置网页翻译、分片下载管理、阅读/小说模式，以及 Markdown 内 Mermaid 图表离线查看。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>隐私隔离与防外跳掌控</strong><span class="feature-sep"> — </span>私密模式独立存储且支持身份验证与模糊预览，内置严格 HTTPS 提示、安全 DNS、本机密码保险箱与外部应用跳转精准拦截。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>三端与折叠屏原生打磨</strong><span class="feature-sep"> — </span>覆盖手机、平板与 2in1，提供可拖拽底部工具栏、大屏快捷键与双栏设置，以及折叠屏内外屏展开不断档续读。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>无锁定自建跨端同步</strong><span class="feature-sep"> — </span>社区版支持自选 WebDAV 与 Personal Server 同步书签、标签与页面推送，并可通过 Aira-sync 扩展直连桌面 Chromium / Firefox。</div></li>
</ul>

<p class="story-whisper">
  当浏览器不再替你做决定，上网查资料这件事才真正重新变得轻快而专注。
</p>

{{APP_CARD:aira}}
""".strip(),

    # Card 15: HandySend — Rust + ArkUI cross-device transfer editorial story
    15: """
<p class="lead-paragraph">
  办公桌前最消耗心力的瞬间，莫过于在鸿蒙手机、Mac、Windows 与另一台安卓机之间来回倒腾一份大文件或一段剪贴板文本。<strong>HandySend（便捷快传）</strong> 用纯原生 ArkUI 加上 Rust 传输内核，一次性拆掉了横在多系统之间的那堵墙。
</p>

<p>
  HandySend 没有停留在简单的跨平台壳子，而是用纯血鸿蒙 <strong>ArkUI（ArkTS）</strong> 搭配 HarmonyOS NAPI 桥接自研 <strong>Rust</strong> 传输核心库（<code>libhandysend_core.so</code>），把速度、稳定性与全形态响应式体验一并握在手里。无论是手机、平板还是鸿蒙 2in1 电脑，打开即自动发现同一局域网下的 Windows、macOS、Linux、iOS 与 Android LocalSend 客户端，完整保留相对路径目录树，一键发送整批文件与文件夹。
</p>

<p>
  更让人拍案叫绝的是它同时原生实现了<strong>互传联盟（MTA）</strong>协议：哪怕户外没有路由器、双方不在同一个 Wi-Fi 下，也能通过低功耗蓝牙（BLE）自动发现荣耀、小米、OPPO、vivo 等品牌设备，随即拉起 Wi-Fi Direct 直连完成 WebSocket 协商与 HTTPS/ZIP 传输；遇到没装客户端的临时电脑，扫一下内置网页传输二维码就能直接通过浏览器下载或反向上传文件与文本。
</p>

<p>
  那些真正决定日常顺手度的细节它同样考虑周全：发送图库里的动态照片（Live Photo）时，会根据对端品牌智能转换为 Google Motion Photo、鸿蒙 OpenHarmony、OPPO O-Live 或 vivo 单文件格式；剪贴板文本可通过系统安全控件一键读取发送，还支持「发送原图」保留 HEIC、HTTPS 加密传输、指纹图标化身份核验、可选 SHA-256 完整性校验与常用设备收藏。
</p>

<ul class="feature-list">
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>ArkUI 原生 + Rust NAPI 传输内核</strong><span class="feature-sep"> — </span>纯原生界面通过 HarmonyOS NAPI 直连 libhandysend_core.so，支持整目录结构传输、任意阶段取消与三端深浅色自适应。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>LocalSend v2 + 互传联盟 MTA 双协议</strong><span class="feature-sep"> — </span>局域网无缝互通全平台 LocalSend，更可借 BLE 发现 + Wi-Fi Direct 免同 Wi-Fi 直连荣耀、小米、OPPO、vivo 等品牌手机。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>动态照片跨品牌转码与剪贴板快传</strong><span class="feature-sep"> — </span>按对端自动转换 Live Photo 格式并可选保留 HEIC 原图；通过系统安全控件一键互传剪贴板与长文本，还支持浏览器二维码传/收。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>HTTPS 加密与 SHA-256 校验守护</strong><span class="feature-sep"> — </span>全程 HTTPS 加密并支持指纹图标化身份核验、可选 SHA-256 哈希校验、接收历史管理与收藏常用设备极速发送。</div></li>
</ul>

<p class="story-whisper">
  当文件与剪贴板能在所有手边设备间自然滑过，多平台混用就不再是负担。
</p>

{{APP_CARD:handysend}}
""".strip(),

    # Card 16: 澄笺 (ChengJian / app-95) — Local-first luminous Markdown studio editorial story
    16: """
<p class="lead-paragraph">
  「澄」是澄澈透光，「笺」是文人读写的纸笺。当越来越多笔记软件逼你注册云账号、在冗余弹窗里消费注意力时，开源纯血鸿蒙应用<strong>澄笺</strong>选择把全部数据留在本机，只给你一方安安静静、能渲染公式与图表的透光书桌。
</p>

<p>
  <strong>澄笺（LiteMdReader）</strong> 基于 HarmonyOS ArkTS / ArkUI Stage 模型原生构建，以 <code>GPL-3.0</code> 完整开源，覆盖手机、平板与 2in1 电脑。它最动人的底色是「彻底的本地主权」——不设账号、不上传、不收集，所有文档与插图都稳妥安放在设备本地；书架用程序化哈希取色生成清爽三列封面，支持长按拖拽归组成原地展开的文件夹、自定义彩色标签筛选与全库上下文直达检索。
</p>

<p>
  点开长篇技术笔记或论文草稿，澄笺的工程含金量会立刻显现：除了支持顶栏与底部悬浮胶囊切换的多标签阅读、以及宽屏左右常驻抽屉（分级折叠大纲 + 荧光笔批注坐标跳转），它内置了一整套完全离线的渲染子系统——<code>Mermaid</code>、<code>ECharts</code>、<code>Graphviz</code>、<code>Flowchart</code>、<code>Markmap</code>、ABC 乐谱以及行内与块级 <code>LaTeX</code> 数学公式全都不靠联网即可渲染，还能全屏旋转捏合缩放并一键存成浅色 PNG。
</p>

<p>
  切进写作模式，分段实时预览与阅读页共用同一套渲染器，输入停顿约一秒便自动落盘，配合可设 1 / 5 / 10 分钟间隔的版本快照、差异对比与一键恢复，灵感与修改再也不怕意外丢失。界面采用 API 26 沉浸光感材质（<code>uiMaterial</code>），可在五档阅读主题与「澄光 / 宣纸 / 砚青 / 竹影 / 霞笺」五款雅色之间切换，还能按需接入用户自配的 OpenAI 兼容或 Anthropic 双协议 AI 助手，在后台继续生成并将成稿直接存入书架。
</p>

<ul class="feature-list">
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>全离线图表与数学公式引擎</strong><span class="feature-sep"> — </span>无需联网即可本地渲染 Mermaid、ECharts、Graphviz、Flowchart、Markmap、ABC 乐谱与 LaTeX 公式，支持全屏缩放旋转与 PNG 导出。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>分段实时预览与版本快照</strong><span class="feature-sep"> — </span>与阅读页同源的实时预览编辑器，停顿约 1 秒自动保存，内置定时快照、差异对比一键恢复与单篇只读锁保护。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>多标签胶囊、大纲与荧光笔批注</strong><span class="feature-sep"> — </span>支持顶栏或底部悬浮胶囊多标签切换，宽屏常驻目录大纲与批注抽屉，点击高亮注释即可精准跳回原文坐标。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>GPL-3.0 零账号光感美学 + 自配 AI</strong><span class="feature-sep"> — </span>全部数据留存本机，融合 API 26 光感材质与五款中式雅色主题，并支持自配 OpenAI / Anthropic 接口后台生成文稿入架。</div></li>
</ul>

<p class="story-whisper">
  澄心执笔，笺上生光——当写作工具足够安静且忠于本地，思考本身便有了重量。
</p>

{{APP_CARD:app-95}}
""".strip(),

    # Card 17: DSH Go (dsh-go) — Official upstream ccch1mneyyy/dsh-Go v1.7.0 editorial story
    17: """
<p class="lead-paragraph">
  以前想在手机或平板上让 AI 真正动手写代码、跑脚本、生成报表，总绕不开简陋的网页对话或繁琐的终端折腾。如今，由原作者 <code>ccch1mneyyy</code> 打造、在 GitHub 斩获近四万星标的开源项目 <strong>DSH Go</strong> 带着官方鸿蒙版 <strong>v1.7.0</strong> 正式登陆 Qmart，把本机 Linux 沙盒与多主机远程工作台一并装进了随身设备。
</p>

<p>
  <strong>DSH Go</strong>（<code>ccch1mneyyy/dsh-Go</code>）是一款基于 <code>AGPL-3.0</code> 协议开源的 DeepSeek Harness 跨平台独立社区客户端（非 DeepSeek 官方应用）。最先让人眼前一亮的，是它内置了完整的本地 Linux 运行环境（Ubuntu + Node.js + DSH 引擎），无需 Root 也不必额外折腾终端容器——在手机上直接下达任务，就能跑脚本、算账单、生成 Excel 表格与趋势图表并把交付文件清晰列在对话下方。
</p>

{{APP_CROP:dsh-go|tablet:0|ui-wide|DSH Go 官方 v1.7.0 平板双栏与横屏自适应界面：左侧会话列表与右侧交付结果同屏展开}}

<p>
  当你真正的工程仓库躺在书房电脑、工作室 Mac 或云端服务器里时，只需拉起底部的「切换主机」面板，通过 <code>SSH</code> 或 <code>ds-harness-remote</code> 即可一键切到远程环境，把手机和平板变成随身工程控制台——查看终端执行过程、核对代码 Diff、补跑单元测试一气呵成。面对耗时较长的多步任务，你不必干等输出结束：<strong>生成中随时插话纠偏</strong>或排队追加下一条指令，冗长的工具调用会自动折叠成清爽摘要，支持消息版本原地切换、行内图片预览、HTML / SVG / 音视频 / ZIP 文件直看，以及鸿蒙端的<strong>后台与锁屏实时语音通话</strong>。
</p>

{{APP_CROP:dsh-go|tablet:1|ui-wide|本机运行与多主机 SSH 一键遥控：在一台鸿蒙设备上串联手机本地沙盒、桌面 Mac 与远程服务器}}

<p>
  细节打磨同样处处见功力：如果你更习惯熟悉的网页布局，只需一键即可在原生界面与官方 Web 视图间无损切换；「手机操控」支持快速通道与参数化技能脚本录制回放，并配备<strong>每次都询问 / 本任务免确认 / 始终免确认</strong>三档确认机制，对密码、验证码、付款和系统设置等敏感操作严格设防。完成一次精彩协作后，还能生成多种风格的长图分享卡片、执行过程回放页或可设有效期、随时撤销的端到端加密链接，并能在主题工作室里挑一套雾蓝或玻璃质感配色，让像素鲸鱼 Deepy 与鲸娘陪你把活干完。
</p>

<ul class="feature-list">
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>本机 Ubuntu 沙盒 + 多主机 SSH 遥控</strong><span class="feature-sep"> — </span>内置本地 Linux 与 Node.js 环境免 Root 直跑任务，同时支持一键切换电脑、Mac 与服务器查看实时代码 Diff。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>生成中随时插话与全能文件预览</strong><span class="feature-sep"> — </span>流式回复中可实时插话纠偏或排队追问，工具步骤自动折叠，内置 HTML / SVG / 音视频 / ZIP 预览与鸿蒙后台语音通话。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>手机操控与三档安全确认护航</strong><span class="feature-sep"> — </span>支持技能脚本录制回放，敏感操作受逐级授权保护，自动化效率与安全边界清晰兼得。</div></li>
  <li class="feature-item"><span class="feature-dot"></span><div class="feature-copy"><strong>平板双栏、原生/网页切换与加密分享</strong><span class="feature-sep"> — </span>大屏横屏原生双栏布局、原生与 Web 视图一键互切、可撤销端到端加密链接、主题工作室与像素鲸鱼桌宠一次齐备。</div></li>
</ul>

{{APP_DUO:dsh-go|phone:2|ui-phone|phone:3|ui-phone|手机端实拍体验：生成中实时插话排队（左）与手机操控三档安全确认（右）}}

<p class="story-whisper">
  认准原作者 ccch1mneyyy 官方开源仓库（AGPL-3.0）——从本机沙盒到远程主机，把一整套趁手的 AI 工作台稳稳装进口袋。
</p>

{{APP_CARD:dsh-go}}
""".strip(),
}

# Rich bespoke editorial covers for DB cards whose cover was missing or mismatched
CARD_COVER_UPGRADES: dict[int, str] = {
    1: "/media/explore/covers/cat_dev.jpg",
    9: "/media/explore/covers/cat_media.jpg",
    10: "/media/explore/covers/cat_charts.jpg",
}


def main() -> None:
    ensure_schema_columns()
    updated = 0
    with SessionLocal() as db:
        cards = db.scalars(select(ExploreCard).order_by(ExploreCard.id.asc())).all()
        for card in cards:
            story = CARD_STORIES.get(card.id)
            if not story:
                continue
            card.story_html = story
            if card.id in CARD_COVER_UPGRADES:
                card.cover_url = CARD_COVER_UPGRADES[card.id]
            updated += 1
            print(f"[OK] card#{card.id:02d} ({card.card_type}) {card.title!r}: story_len={len(story)} cover={card.cover_url}")
        db.commit()
    print(f"Backfilled {updated} Explore cards successfully.")


if __name__ == "__main__":
    main()
