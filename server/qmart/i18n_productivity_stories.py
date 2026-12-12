"""Full 24-language editorial localization for the 3 Productivity Power-Tool Explore cards & stories:
- Card 14 (`aira`): Aira Browser — Open-source native HarmonyOS browser
- Card 15 (`handysend`): HandySend — Native Rust + ArkUI LocalSend v2 & MTA cross-device transfer
- Card 16 (`app-95`): 澄笺 (ChengJian) — Local-first luminous HarmonyOS Markdown writing & reading studio

Covers all 24 locale tags supported by Qmart (`QmartI18n.ets` & `i18n_explore.SUPPORTED_LOCALES`):
zh-Hans, zh-Hant, en-US, en-GB, fr-FR, de-DE, ja-JP, ko-KR, it-IT, nl-NL,
es-ES, es-419, pt-PT, pt-BR, ar, id-ID, vi-VN, th-TH, ms-MY, fil-PH, sw,
ru-RU, pl-PL, tr-TR.
"""
from __future__ import annotations

from .i18n_flagship_stories import LocalizedCardMeta, LocalizedStoryBundle

# Live production DB card IDs (plus unambiguous single-app slug fallback for tests/other envs)
AIRA_STORY_CARD_ID = 14
HANDYSEND_STORY_CARD_ID = 15
CHENGJIAN_STORY_CARD_ID = 16

PRODUCTIVITY_CARD_ID_TO_SLUG: dict[int, str] = {
    AIRA_STORY_CARD_ID: "aira",
    HANDYSEND_STORY_CARD_ID: "handysend",
    CHENGJIAN_STORY_CARD_ID: "app-95",
}

PRODUCTIVITY_SLUGS: frozenset[str] = frozenset({"aira", "handysend", "app-95"})

# Localized display names for non-ASCII brand names so ZERO CJK leaks into non-CJK locales
APP_LOCALIZED_DISPLAY_NAMES: dict[str, dict[str, str]] = {
    "app-95": {
        "zh-Hans": "澄笺",
        "zh-Hant": "澄箋",
        "_default": "ChengJian",
    },
}


def localize_productivity_app_name(slug: str, raw_name: str, lang: str) -> str:
    entry = APP_LOCALIZED_DISPLAY_NAMES.get((slug or "").strip().lower())
    if not entry:
        return raw_name
    return entry.get(lang) or entry.get("_default") or raw_name


# ==============================================================================
# 1. AIRA BROWSER (`aira`, Card 14) — Card Metadata (24 Locales)
# ==============================================================================

AIRA_CARD_I18N: dict[str, LocalizedCardMeta] = {
    "zh-Hans": LocalizedCardMeta(
        eyebrow="效率神器 · 纯净浏览",
        title="Aira：把网页掌控权还给你的开源鸿蒙原生浏览器",
        subtitle="GPL-3.0 开源三端原生：用户脚本、广告过滤、拦截外跳、离线 Mermaid 图表与自建 WebDAV 跨端同步一次到位。",
        editorial_lead="浏览器是我们每天打开次数最多的效率入口，却也最容易沦为弹窗、信息流与强制跳转的重灾区。开源鸿蒙原生浏览器 Aira 用一套干净克制的工程答卷，把安静、锋利且不绑架数据的上网体验重新交回你手里。",
    ),
    "zh-Hant": LocalizedCardMeta(
        eyebrow="效率神器 · 純淨瀏覽",
        title="Aira：把網頁掌控權還給你的開源鴻蒙原生瀏覽器",
        subtitle="GPL-3.0 開源三端原生：使用者腳本、廣告過濾、攔截外跳、離線 Mermaid 圖表與自建 WebDAV 跨端同步一次到位。",
        editorial_lead="瀏覽器是我們每天開啟次數最多的效率入口，卻也最容易淪為彈窗、資訊流與強制跳轉的重災區。開源鴻蒙原生瀏覽器 Aira 用一套乾淨克制的工程答卷，把安靜、鋒利且不綁架資料的上網體驗重新交回你手裡。",
    ),
    "en-US": LocalizedCardMeta(
        eyebrow="PRODUCTIVITY · PURE BROWSING",
        title="Aira: The Open-Source HarmonyOS Browser That Puts You Back in Control",
        subtitle="GPL-3.0 native across phone, tablet, and 2-in-1: userscripts, element blocking, anti-app-hijack, offline Mermaid rendering, and self-hosted WebDAV sync.",
        editorial_lead="A browser is the tool you open more than any other—yet it's often crowded with news feeds, popups, and forced app redirects. Aira reclaims that daily space with a crisp, GPL-3.0 HarmonyOS native browser where your tabs, rules, and sync server belong strictly to you.",
    ),
    "en-GB": LocalizedCardMeta(
        eyebrow="PRODUCTIVITY · PURE BROWSING",
        title="Aira: The Open-Source HarmonyOS Browser That Puts You Back in Control",
        subtitle="GPL-3.0 native across phone, tablet, and 2-in-1 with userscripts, ad and element filtering, redirect blocking, offline Mermaid diagrams, and WebDAV sync.",
        editorial_lead="Your browser is the doorway you step through dozens of times a day, yet modern browsers are too often cluttered with feeds and forced app jumps. Aira restores calm precision—an open-source HarmonyOS native browser built around privacy, speed, and self-hosted sync.",
    ),
    "ja-JP": LocalizedCardMeta(
        eyebrow="仕事効率化 · 純粋ブラウザ",
        title="Aira：Web の主導権を取り戻すオープンソース HarmonyOS ブラウザ",
        subtitle="GPL-3.0 でスマホ・タブレット・2in1 にネイティブ対応。ユーザースクリプト、広告フィルタ、外部アプリ強制遷移ブロック、WebDAV 同期を完備。",
        editorial_lead="一日に何度も開くブラウザこそ、本来は最も静かで軽快な作業場であるべきです。オープンソースの HarmonyOS ネイティブブラウザ Aira は、余計なニュースや強制アプリ起動を排し、自由で透明な閲覧体験を取り戻します。",
    ),
    "ko-KR": LocalizedCardMeta(
        eyebrow="생산성 필수 앱 · 클린 브라우저",
        title="Aira: 웹의 주도권을 되찾아주는 오픈소스 HarmonyOS 네이티브 브라우저",
        subtitle="GPL-3.0 폰·태블릿·2in1 네이티브 지원: 유저스크립트, 광고·요소 차단, 외부 앱 강제 이동 방지, 오프라인 Mermaid 렌더링, WebDAV 동기화.",
        editorial_lead="하루에도 수십 번 여는 브라우저가 광고와 강제 앱 전환으로 번잡해져서는 안 됩니다. 오픈소스 HarmonyOS 네이티브 브라우저 Aira는 깔끔한 인터페이스와 자가 호스팅 동기화로 집중력 있는 웹 작업 환경을 돌려줍니다.",
    ),
    "fr-FR": LocalizedCardMeta(
        eyebrow="PRODUCTIVITÉ · NAVIGATION PURE",
        title="Aira : le navigateur natif HarmonyOS open source qui vous rend le contrôle",
        subtitle="Natif GPL-3.0 sur mobile, tablette et 2-en-1 : scripts utilisateur, filtrage d'éléments, blocage des redirections forcées, Mermaid hors ligne et synchro WebDAV.",
        editorial_lead="Le navigateur est l'outil que l'on ouvre le plus souvent chaque jour, mais aussi le plus envahi par les flux parasites et les redirections d'apps. Aira remet la maîtrise au centre avec un navigateur natif HarmonyOS libre, sobre et synchronisé sur vos propres serveurs.",
    ),
    "de-DE": LocalizedCardMeta(
        eyebrow="PRODUKTIVITÄT · KLARES SURFEN",
        title="Aira: Der offene HarmonyOS-Browser, der Ihnen die Kontrolle zurückgibt",
        subtitle="GPL-3.0 nativ für Smartphone, Tablet und 2-in-1: Benutzerskripte, Werbe- & Elementfilter, Schutz vor App-Umleitungen, Offline-Mermaid und WebDAV-Sync.",
        editorial_lead="Kaum eine App öffnen wir täglich häufiger als den Browser – und kaum eine wird schneller mit Feeds und erzwungenen App-Sprüngen überladen. Aira bringt Ruhe und Schärfe zurück: nativ für HarmonyOS, quelloffen und komplett ohne Cloud-Zwang.",
    ),
    "es-ES": LocalizedCardMeta(
        eyebrow="PRODUCTIVIDAD · NAVEGACIÓN PURA",
        title="Aira: el navegador nativo HarmonyOS de código abierto que te devuelve el control",
        subtitle="GPL-3.0 nativo en móvil, tablet y 2-en-1: scripts de usuario, bloqueo de anuncios y elementos, freno a saltos forzados, Mermaid sin conexión y sincronización WebDAV.",
        editorial_lead="El navegador es la herramienta que más abres al día y, sin embargo, suele llenarse de noticias intrusivas y saltos forzados a otras apps. Aira recupera ese espacio con un diseño nativo de HarmonyOS limpio, potente y libre de ataduras en la nube.",
    ),
    "es-419": LocalizedCardMeta(
        eyebrow="PRODUCTIVIDAD · NAVEGACIÓN LIMPIA",
        title="Aira: el navegador nativo HarmonyOS open source que te devuelve el control",
        subtitle="GPL-3.0 nativo para celular, tablet y 2-en-1: userscripts, filtro de anuncios, bloqueo de redirecciones externas, Mermaid offline y sincronización por WebDAV.",
        editorial_lead="Usamos el navegador decenas de veces al día, pero casi siempre termina lleno de distracciones y saltos forzados a otras aplicaciones. Aira devuelve la calma con un navegador nativo de HarmonyOS rápido, privado y sincronizado a tu manera.",
    ),
    "it-IT": LocalizedCardMeta(
        eyebrow="PRODUTTIVITÀ · NAVIGAZIONE PULITA",
        title="Aira: il browser nativo HarmonyOS open source che ti restituisce il controllo",
        subtitle="GPL-3.0 nativo su telefono, tablet e 2-in-1: script utente, blocco pubblicità ed elementi, stop ai reindirizzamenti forzati, Mermaid offline e sync WebDAV.",
        editorial_lead="Il browser è lo strumento che apriamo più volte al giorno, ma troppo spesso si riempie di feed invasivi e rimandi forzati ad altre app. Aira ripristina essenzialità e controllo con un browser nativo HarmonyOS veloce, aperto e rispettoso dei tuoi dati.",
    ),
    "nl-NL": LocalizedCardMeta(
        eyebrow="PRODUCTIVITEIT · PUUR BROWSEN",
        title="Aira: de open-source HarmonyOS-browser die jou weer de regie geeft",
        subtitle="GPL-3.0 native voor telefoon, tablet en 2-in-1: gebruikersscripts, advertentie- en elementfilters, blokkering van app-omleidingen, offline Mermaid en WebDAV-sync.",
        editorial_lead="Je browser open je vaker dan elke andere app, maar juist die plek slibt vaak dicht met nieuwsfeeds en gedwongen app-sprongen. Aira brengt rust en precisie terug met een snelle, open HarmonyOS-browser zonder verplichte cloud.",
    ),
    "pt-PT": LocalizedCardMeta(
        eyebrow="PRODUTIVIDADE · NAVEGAÇÃO LIMPA",
        title="Aira: o navegador nativo HarmonyOS open-source que lhe devolve o controlo",
        subtitle="GPL-3.0 nativo em telemóvel, tablet e 2-em-1: scripts de utilizador, filtro de anúncios, bloqueio de saltos externos, Mermaid offline e sincronização WebDAV.",
        editorial_lead="O navegador é a ferramenta que abrimos mais vezes por dia, mas muitas vezes fica sobrecarregado com distrações e redirecionamentos forçados. O Aira devolve foco e autonomia num navegador nativo HarmonyOS aberto e privado.",
    ),
    "pt-BR": LocalizedCardMeta(
        eyebrow="PRODUTIVIDADE · NAVEGAÇÃO PURA",
        title="Aira: o navegador nativo HarmonyOS open source que devolve o controle a você",
        subtitle="GPL-3.0 nativo para celular, tablet e 2-em-1: scripts de usuário, bloqueio de anúncios e elementos, trava de redirecionamentos, Mermaid offline e sync WebDAV.",
        editorial_lead="O navegador é a porta de entrada que mais abrimos no dia a dia, mas costuma ficar tomado por feeds e redirecionamentos irritantes. O Aira resgata uma web rápida, silenciosa e totalmente sob seu domínio no HarmonyOS.",
    ),
    "ar": LocalizedCardMeta(
        eyebrow="أداة إنتاجية · تصفح نقي",
        title="Aira: متصفح HarmonyOS الأصلي مفتوح المصدر الذي يعيد إليك زمام الويب",
        subtitle="أصلي بترخيص GPL-3.0 للهاتف واللوحي والحاسوب: سكريبتات المستخدم، حجب الإعلانات والعناصر، منع التحويل القسري للتطبيقات، مخططات Mermaid دون إنترنت ومزامنة WebDAV.",
        editorial_lead="المتصفح هو الأداة التي نفتحها أكثر من غيرها كل يوم، لكنه غالباً ما يمتلئ بالإشعارات والتحويلات القسرية. يعيد Aira الهدوء والتحكم عبر متصفح أصلي مفتوح المصدر لنظام HarmonyOS يحترم خصوصيتك ويمنحك حرية المزامنة الذاتية.",
    ),
    "id-ID": LocalizedCardMeta(
        eyebrow="PRODUKTIVITAS · BROWSING BERSIH",
        title="Aira: Browser Native HarmonyOS Open-Source yang Mengembalikan Kendali ke Tanganmu",
        subtitle="Native GPL-3.0 di ponsel, tablet, dan 2-in-1: skrip pengguna, filter iklan & elemen, blokir lompatan aplikasi, Mermaid offline, serta sinkronisasi WebDAV mandiri.",
        editorial_lead="Browser adalah alat yang paling sering dibuka setiap hari, namun sering dipenuhi umpan berita dan pengalihan paksa ke aplikasi lain. Aira mengembalikan ruang kerja web yang tenang, cepat, dan sepenuhnya bebas ketergantungan cloud.",
    ),
    "vi-VN": LocalizedCardMeta(
        eyebrow="HIỆU SUẤT · DUYỆT WEB THUẦN KHIẾT",
        title="Aira: Trình duyệt gốc HarmonyOS mã nguồn mở trả lại toàn quyền cho bạn",
        subtitle="Thuần bản địa GPL-3.0 trên điện thoại, máy tính bảng và 2-trong-1: userscript, chặn quảng cáo & phần tử, chặn ép mở ứng dụng ngoài, Mermaid ngoại tuyến và đồng bộ WebDAV.",
        editorial_lead="Trình duyệt là công cụ ta mở nhiều lần nhất mỗi ngày, nhưng lại hay bị làm phiền bởi bảng tin rác và liên kết ép chuyển sang ứng dụng khác. Aira mang sự gọn gàng, sắc bén và quyền tự chủ dữ liệu trở lại trên HarmonyOS.",
    ),
    "th-TH": LocalizedCardMeta(
        eyebrow="แอปเพิ่มประสิทธิภาพ · ท่องเว็บคลีน",
        title="Aira: เบราว์เซอร์เนทีฟ HarmonyOS โอเพนซอร์สที่คืนอำนาจการควบคุมเว็บให้คุณ",
        subtitle="เนทีฟ GPL-3.0 ครบมือถือ แท็บเล็ต และ 2-in-1: รองรับ Userscript บล็อกโฆษณาและองค์ประกอบ กันเด้งเปิดแอปอื่น ดู Mermaid ออฟไลน์ และซิงก์ผ่าน WebDAV",
        editorial_lead="เบราว์เซอร์คือเครื่องมือที่เราเปิดบ่อยที่สุดในแต่ละวัน แต่กลับเต็มไปด้วยฟีดข่าวและการบังคับเด้งไปแอปอื่น Aira พาความสงบและความเร็วกลับมา ด้วยเบราว์เซอร์เนทีฟ HarmonyOS ที่โปร่งใสและไม่ผูกมัดข้อมูลกับคลาวด์ใด",
    ),
    "ms-MY": LocalizedCardMeta(
        eyebrow="PRODUKTIVITI · PELAYARAN BERSIH",
        title="Aira: Pelayar Natif HarmonyOS Sumber Terbuka yang Memulangkan Kawalan kepada Anda",
        subtitle="Natif GPL-3.0 untuk telefon, tablet dan 2-dalam-1: skrip pengguna, penapis iklan & elemen, sekat lompatan aplikasi luar, Mermaid luar talian dan segerak WebDAV.",
        editorial_lead="Pelayar web ialah alat yang paling kerap dibuka setiap hari, tetapi sering sarat dengan gangguan dan lencongan aplikasi paksa. Aira mengembalikan ruang pelayaran HarmonyOS yang pantas, senyap dan bebas kawalan awan.",
    ),
    "fil-PH": LocalizedCardMeta(
        eyebrow="PRODUKTIBIDAD · MALINIS NA BROWSER",
        title="Aira: Open-Source Native HarmonyOS Browser na Nagbabalik ng Kontrol sa Iyo",
        subtitle="GPL-3.0 native sa phone, tablet, at 2-in-1: userscripts, ad at element filter, harang sa sapilitang app redirect, offline Mermaid, at sariling WebDAV sync.",
        editorial_lead="Browser ang pinakamadalas nating buksan araw-araw, ngunit madalas itong puno ng distraksyon at sapilitang paglipat sa ibang app. Ibinabalik ng Aira ang tahimik, mabilis, at pribadong web workspace sa HarmonyOS.",
    ),
    "sw": LocalizedCardMeta(
        eyebrow="TIJA · UVINJARI SAFI",
        title="Aira: Kivinjari Asili cha Chanzo Huria cha HarmonyOS Kinachokurudishia Udhibiti",
        subtitle="Asili chini ya GPL-3.0 kwa simu, kishikwambi na 2-in-1: hati za mtumiaji, kichujio cha matangazo, kuzuia uhamisho wa programu, Mermaid bila mtandao na usawazishaji wa WebDAV.",
        editorial_lead="Kivinjari ndicho chombo tunachofungua mara nyingi zaidi kila siku, lakini mara nyingi hujazwa matangazo na uhamisho wa lazima. Aira inarejesha utulivu, kasi na uhuru kamili wa data kwenye HarmonyOS.",
    ),
    "ru-RU": LocalizedCardMeta(
        eyebrow="ПРОДУКТИВНОСТЬ · ЧИСТЫЙ ВЕБ",
        title="Aira: открытый нативный браузер HarmonyOS, возвращающий контроль над вебом",
        subtitle="GPL-3.0 для смартфонов, планшетов и 2-в-1: пользовательские скрипты, фильтрация рекламы и элементов, запрет навязчивых переходов в приложения, офлайн Mermaid и WebDAV.",
        editorial_lead="Браузер мы открываем чаще любой другой программы, но именно он быстрее всего обрастает новостным шумом и принудительными переходами в сторонние приложения. Aira возвращает тишину, скорость и независимую синхронизацию на HarmonyOS.",
    ),
    "pl-PL": LocalizedCardMeta(
        eyebrow="PRODUKTYWNOŚĆ · CZYSTA SIEĆ",
        title="Aira: otwarta natywna przeglądarka HarmonyOS, która oddaje kontrolę użytkownikowi",
        subtitle="GPL-3.0 na telefon, tablet i 2-w-1: skrypty użytkownika, blokowanie reklam i elementów, ochrona przed wymuszonym otwieraniem aplikacji, offline Mermaid i sync WebDAV.",
        editorial_lead="Przeglądarkę otwieramy najczęściej w ciągu dnia, a mimo to łatwo zamienia się w źródło szumu i wymuszonych przekierowań. Aira przywraca porządek i szybkość dzięki otwartej natywnej konstrukcji dla HarmonyOS bez narzuconej chmury.",
    ),
    "tr-TR": LocalizedCardMeta(
        eyebrow="VERİMLİLİK · SAF TARAYICI",
        title="Aira: Web Kontrolünü Size Geri Veren Açık Kaynak Yerel HarmonyOS Tarayıcısı",
        subtitle="Telefon, tablet ve 2'si 1 arada için GPL-3.0 yerel deneyim: kullanıcı betikleri, reklam ve öğe engelleme, uygulama yönlendirme kilidi, çevrimdışı Mermaid ve WebDAV eşitleme.",
        editorial_lead="Gün içinde en sık açtığımız araç tarayıcıdır; ancak en çabuk haber akışları ve zorunlu uygulama yönlendirmeleriyle dolan yer de odur. Aira, HarmonyOS üzerinde sessiz, hızlı ve tamamen sizin kontrolünüzde bir web deneyimi sunar.",
    ),
}

# ==============================================================================
# 1. AIRA BROWSER (`aira`, Card 14) — Story Bundles (24 Locales)
# ==============================================================================

AIRA_STORY_I18N: dict[str, LocalizedStoryBundle] = {
    "zh-Hans": LocalizedStoryBundle(
        paragraphs=(
            "Aira 是一款以 GPL-3.0 协议开源的纯血鸿蒙 NEXT 浏览器，完整适配手机、平板与二合一电脑。无论是日常查资料、挂用户脚本改造网页，还是在大屏端配合键盘快捷键与双栏设置高速处理多标签，它都保持着利落克制的原生响应，还能按未使用时长自动收拢沉睡标签，告别内存堆积。",
            "真正让重度效率用户一用上瘾的，是它把「网页掌控权」拆解到了每个细节里：遇到动辄劫持跳转 App 的问答与资讯站点，开启外部应用跳转拦截就能安静留在浏览器里读完；公网访问默认优先 HTTPS，开启严格模式回退前主动询问，同时又不误伤局域网路由器后台。到了 v4.9.11，折叠屏从外屏展开到内屏也能无感保持原阅读位置，连 Markdown 文档里的 Mermaid 流程图都能完全离线查看。",
            "在数据与跨端协同上，Aira 社区版坚持不绑定官方云或特定账号——书签、历史、自定义主页、小说书架与常用设置既可全部留在本地，也能通过你自己的 WebDAV 或单所有者 Personal Server 在设备间流转；配合同仓库的桌面扩展 Aira-sync，还能直接把 Chromium 与 Firefox 接进同一套跨端标签与页面推送体系。",
        ),
        features=(
            ("全能网页工具箱与离线渲染", "原生支持用户脚本、广告与手动元素隐藏、可配置网页翻译、分片下载管理、阅读/小说模式，以及 Markdown 内 Mermaid 图表离线查看。"),
            ("隐私隔离与防外跳掌控", "私密模式独立存储且支持身份验证与模糊预览，提供严格 HTTPS 提示、安全 DNS、本机密码保险箱与外部应用跳转精准拦截。"),
            ("三端与折叠屏原生打磨", "覆盖手机、平板与 2in1，支持可拖拽底部工具栏、大屏快捷键与双栏设置，以及折叠屏内外屏展开不断档续读。"),
            ("无锁定自建跨端同步", "社区版支持自选 WebDAV 与 Personal Server 同步书签、标签与页面推送，并可通过 Aira-sync 扩展直连桌面 Chromium / Firefox。"),
        ),
        wide_caption="Aira 浏览器在鸿蒙平板与 2in1 大屏上展现高效多标签与纯净网页工作区",
        duo_caption="移动端的自定义工具栏、阅读模式与跨设备页面推送",
        whisper="当浏览器不再替你做决定，上网查资料这件事才真正重新变得轻快而专注。",
    ),
    "zh-Hant": LocalizedStoryBundle(
        paragraphs=(
            "Aira 是一款以 GPL-3.0 協議開源的純血鴻蒙 NEXT 瀏覽器，完整適配手機、平板與二合一電腦。無論是日常查資料、掛載使用者腳本改造網頁，還是在大螢幕端配合鍵盤快速鍵與雙欄設定高速處理多分頁，它都保持著俐落克制的原生回應，還能按未使用時長自動收攏沉睡分頁，告別記憶體堆積。",
            "真正讓重度效率用戶一用上癮的，是它把「網頁掌控權」拆解到了每個細節裡：遇到動輒劫持跳轉 App 的問答與資訊站點，開啟外部應用跳轉攔截就能安靜留在瀏覽器裡讀完；公網存取預設優先 HTTPS，開啟嚴格模式回退前主動詢問，同時又不誤傷區域網路路由器後台。到了 v4.9.11，摺疊機從外螢幕展開到內螢幕也能無感保持原閱讀位置，連 Markdown 文件裡的 Mermaid 流程圖都能完全離線檢視。",
            "在資料與跨端協同上，Aira 社群版堅持不綁定官方雲端或特定帳號——書籤、歷史、自訂首頁、小說書架與常用設定既可全部留在本機，也能透過你自己的 WebDAV 或單一擁有者 Personal Server 在裝置間流轉；配合同倉庫的桌面擴充 Aira-sync，還能直接把 Chromium 與 Firefox 接進同一套跨端分頁與頁面推送體系。",
        ),
        features=(
            ("全能網頁工具箱與離線算繪", "原生支援使用者腳本、廣告與手動元素隱藏、可設定網頁翻譯、分片下載管理、閱讀／小說模式，以及 Markdown 內 Mermaid 圖表離線檢視。"),
            ("隱私隔離與防外跳掌控", "私密模式獨立儲存且支援身分驗證與模糊預覽，提供嚴格 HTTPS 提示、安全 DNS、本機密碼保險箱與外部應用跳轉精準攔截。"),
            ("三端與摺疊機原生打磨", "涵蓋手機、平板與 2in1，支援可拖曳底部工具列、大螢幕快速鍵與雙欄設定，以及摺疊機內外螢幕展開不斷檔續讀。"),
            ("無鎖定自建跨端同步", "社群版支援自選 WebDAV 與 Personal Server 同步書籤、分頁與頁面推送，並可透過 Aira-sync 擴充直連桌面 Chromium / Firefox。"),
        ),
        wide_caption="Aira 瀏覽器在鴻蒙平板與 2in1 大螢幕上展現高效多分頁與純淨網頁工作區",
        duo_caption="行動端的自訂工具列、閱讀模式與跨裝置頁面推送",
        whisper="當瀏覽器不再替你做決定，上網查資料這件事才真正重新變得輕快而專注。",
    ),
    "en-US": LocalizedStoryBundle(
        paragraphs=(
            "Aira is a GPL-3.0 open-source browser built natively for HarmonyOS NEXT across phones, tablets, and 2-in-1 PCs. From multi-tab session recovery and automatic idle-tab cleanup to a draggable bottom toolbar, desktop keyboard shortcuts, and two-column large-screen settings, it treats browsing as a real productivity tool rather than an ad billboard.",
            "Power users immediately notice how thoroughly Aira hands control back to the reader. Blocking external app redirects keeps articles on stubborn sites right inside your tab; public sites default to HTTPS with strict-mode prompts while local router panels keep working smoothly. Version 4.9.11 also preserves your exact scroll position when unfolding a foldable device and renders Mermaid diagrams offline inside Markdown documents.",
            "Best of all, the open Community build avoids cloud lock-in entirely. Bookmarks, history, filters, scripts, and your local password vault stay on-device by default—and whenever you want cross-device sync, plug in your own WebDAV server or self-hosted Personal Server, paired with the Aira-sync extension for desktop Chromium and Firefox.",
        ),
        features=(
            ("Power Web Toolkit & Offline Mermaid", "Includes userscripts, ad and manual element hiding, configurable translation, resumable segmented downloads, reading and novel modes, plus offline Mermaid diagrams in Markdown."),
            ("Privacy Isolation & Redirect Control", "Isolated private tabs with lock authentication and blurred previews, strict HTTPS prompts, safe DNS, local password autofill, and external app-jump blocking."),
            ("Phone, Tablet, 2-in-1 & Foldable Polish", "Responsive layouts with keyboard shortcuts, two-column settings, customizable bottom toolbars, and seamless cover-to-inner screen reading continuity."),
            ("Vendor-Free WebDAV & Desktop Sync", "Sync bookmarks, tabs, shelves, and pushed pages through your own WebDAV or Personal Server, bridged to Chromium and Firefox via Aira-sync."),
        ),
        wide_caption="Aira Browser on wide HarmonyOS screens: keyboard-ready multi-tab workspace without distractions",
        duo_caption="Customizable mobile toolbar, clean reading mode, and instant cross-device page sync",
        whisper="When your browser stops fighting for your attention, researching on the web feels effortless again.",
    ),
    "en-GB": LocalizedStoryBundle(
        paragraphs=(
            "Aira is a GPL-3.0 open-source browser crafted natively for HarmonyOS NEXT across smartphones, tablets, and 2-in-1 PCs. With startup tab recovery, idle-tab pruning, a reorderable bottom toolbar, keyboard shortcuts, and two-column settings on larger screens, it turns everyday web work into a calm, responsive routine.",
            "Its engineering shines in the details heavy users care about most. External app-jump blocking stops sites from hijacking links out of your browser; public domains prefer HTTPS with strict fallback warnings whilst local router addresses load naturally. Release 4.9.11 also keeps your exact scroll position across foldable screen transitions and renders Mermaid diagrams offline in Markdown files.",
            "The open Community edition keeps every bookmark, script, filter, and local vault entry on your device without forcing an official cloud account. For multi-device workflows, connect your own WebDAV storage or self-hosted Personal Server alongside the Aira-sync extension for desktop Chromium and Firefox.",
        ),
        features=(
            ("Full Web Toolkit & Offline Diagrams", "Userscripts, custom ad and element filtering, web translation, segmented downloads with resume, reading and novel modes, and offline Mermaid charts in Markdown."),
            ("Layered Privacy & Anti-Hijack Guards", "Separate authenticated private storage with blurred previews, strict HTTPS prompts, safe DNS, on-device password vault, and redirect blocking."),
            ("Adaptive Across Every Form Factor", "Built natively for phone, tablet, 2-in-1, and foldables—preserving your exact reading position when unfolding from cover to inner display."),
            ("Self-Hosted WebDAV & Desktop Sync", "Synchronise bookmarks, history, and live tabs via WebDAV or a self-hosted Personal Server, linked directly to Chromium and Firefox with Aira-sync."),
        ),
        wide_caption="Aira Browser on HarmonyOS tablets and 2-in-1s: crisp multi-tab layout built for focused reading",
        duo_caption="Reorderable mobile toolbar, distraction-free reading mode, and private browsing controls",
        whisper="When a browser quietly respects your rules, the open web feels sharp and spacious again.",
    ),
    "ja-JP": LocalizedStoryBundle(
        paragraphs=(
            "Aira は GPL-3.0 で公開されている HarmonyOS NEXT ネイティブブラウザで、スマホ・タブレット・2in1 PC のすべてに対応します。タブ復元や未使用タブの自動クローズ、並び替え可能な下部ツールバー、大画面向けのキーボードショートカットと2カラム設定まで、日々の調べ物を快適にする機能が凝縮されています。",
            "使い込むほど際立つのが細部へのこだわりです。外部アプリへの強制遷移をブロックして記事をブラウザ内で読み切れるほか、公開サイトは HTTPS 優先・厳格モード確認付きで守りつつローカルルーター画面も迷わず開けます。v4.9.11 では折りたたみ端末の展開時に閲覧位置を維持し、Markdown 内の Mermaid 図もオフライン描画できます。",
            "Community 版は公式クラウドや特定アカウントに依存せず、ブックマーク・履歴・スクリプト・ローカルパスワード金庫を端末内で完結。複数端末で同期したい場合は自分の WebDAV やセルフホスト Personal Server を接続でき、Aira-sync 拡張機能でデスクトップの Chromium や Firefox ともシームレスに連携できます。",
        ),
        features=(
            ("多機能 Web ツール＆オフライン Mermaid", "ユーザースクリプト、広告・要素非表示、ページ翻訳、分割ダウンロード、リーダー／小説モード、Markdown 内 Mermaid のオフライン表示に対応。"),
            ("強固なプライバシーと遷移ブロック", "認証保護とプレビューぼかし付きシークレットモード、厳格 HTTPS、セキュア DNS、ローカルパスワード管理、外部アプリ遷移防止を搭載。"),
            ("3形態＆折りたたみ端末に最適化", "スマホ・タブレット・2in1 にネイティブ適応し、大画面ショートカットや折りたたみ開閉時の閲覧位置維持まで丁寧に実装。"),
            ("自由な WebDAV＆デスクトップ同期", "自前の WebDAV や Personal Server でブックマークとタブを同期し、Aira-sync 拡張で PC の Chromium / Firefox とも連携可能。"),
        ),
        wide_caption="大画面 HarmonyOS での Aira：ショートカット対応の静かなマルチタブ作業環境",
        duo_caption="自在に並べ替えできるモバイルツールバーと集中リーダーモード",
        whisper="ブラウザが余計な主張をやめたとき、Web での調べ物は驚くほど軽やかになります。",
    ),
    "ko-KR": LocalizedStoryBundle(
        paragraphs=(
            "Aira는 GPL-3.0으로 공개된 HarmonyOS NEXT 네이티브 브라우저로 스마트폰, 태블릿, 2in1 PC를 모두 아우릅니다. 세션 복구와 미사용 탭 자동 정리, 드래그로 순서를 바꾸는 하단 툴바, 대화면 키보드 단축키와 2열 설정까지 정보 탐색의 흐름을 끊지 않는 실용적 설계가 돋보입니다.",
            "파워 유저가 반길 디테일도 촘촘합니다. 외부 앱 강제 이동을 차단해 링크를 브라우저 안에서 끝까지 읽을 수 있고, 공용 웹사이트는 HTTPS 우선 및 엄격 모드 확인으로 보호하면서도 공유기 설정 페이지 같은 로컬 주소는 매끄럽게 엽니다. v4.9.11에서는 폴더블 기기 전개 시 읽기 위치가 그대로 유지되며 Markdown 문서의 Mermaid 다이어그램도 오프라인으로 렌더링합니다.",
            "커뮤니티 빌드는 특정 클라우드나 계정 로그인을 강요하지 않습니다. 북마크, 스크립트, 필터와 로컬 비밀번호 금고를 기기에 보관하고, 원할 때만 개인 WebDAV나 자체 호스팅 Personal Server로 동기화하며 Aira-sync 확장 프로그램으로 데스크톱 Chromium·Firefox와 탭을 주고받을 수 있습니다.",
        ),
        features=(
            ("강력한 웹 도구 & 오프라인 Mermaid", "유저스크립트, 광고·요소 수동 숨기기, 웹 번역, 분할 다운로드 관리, 읽기·소설 모드와 Markdown 내 Mermaid 오프라인 렌더링을 지원합니다."),
            ("프라이버시 격리 & 강제 이동 차단", "인증 잠금과 흐림 미리보기가 있는 시크릿 모드, 엄격 HTTPS 알림, 보안 DNS, 로컬 비밀번호 금고, 외부 앱 점프 차단을 제공합니다."),
            ("멀티 폼팩터 & 폴더블 연속성", "폰·태블릿·2in1에 맞춘 반응형 UI와 단축키를 제공하며, 폴더블 커버에서 메인 화면으로 펼쳐도 보던 위치를 그대로 유지합니다."),
            ("종속 없는 WebDAV & 데스크톱 동기화", "개인 WebDAV나 Personal Server로 북마크와 열린 탭을 동기화하고 Aira-sync로 PC Chromium·Firefox와 연결할 수 있습니다."),
        ),
        wide_caption="대화면 HarmonyOS에서의 Aira: 방해 요소 없는 깔끔한 멀티탭 작업 공간",
        duo_caption="맞춤형 모바일 툴바, 몰입 읽기 모드, 기기 간 페이지 전송",
        whisper="브라우저가 당신의 집중을 방해하지 않을 때, 웹 검색은 비로소 진짜 생산성이 됩니다.",
    ),
    "fr-FR": LocalizedStoryBundle(
        paragraphs=(
            "Aira est un navigateur open source sous licence GPL-3.0 conçu nativement pour HarmonyOS NEXT sur téléphone, tablette et PC 2-en-1. Restauration des onglets, fermeture automatique des pages inactives, barre d'outils inférieure réorganisable, raccourcis clavier et réglages à deux colonnes sur grand écran en font un véritable outil de travail quotidien.",
            "Sa précision se remarque dans chaque détail : le blocage des redirections externes garde les articles dans votre onglet au lieu de lancer d'autres apps, tandis que le mode HTTPS strict sécurise les sites publics sans casser l'accès aux interfaces de routeurs locaux. La version 4.9.11 conserve aussi votre position exacte en dépliant un écran pliable et affiche hors ligne les diagrammes Mermaid dans les fichiers Markdown.",
            "Surtout, l'édition Community refuse tout enfermement dans le cloud. Favoris, scripts, filtres et coffre-fort de mots de passe restent en local par défaut, et la synchronisation multi-appareils passe au choix par votre propre WebDAV ou un Personal Server auto-hébergé, relié à Chromium et Firefox sur ordinateur via l'extension Aira-sync.",
        ),
        features=(
            ("Boîte à outils web & Mermaid hors ligne", "Scripts utilisateur, filtrage des publicités et éléments, traduction configurable, téléchargements segmentés, mode lecture/roman et diagrammes Mermaid hors ligne."),
            ("Confidentialité cloisonnée & anti-redirection", "Navigation privée verrouillable avec aperçus floutés, HTTPS strict, DNS sécurisé, coffre local de mots de passe et blocage des sauts d'apps."),
            ("Pensé pour mobile, tablette, 2-en-1 et pliables", "Barre inférieure personnalisable, raccourcis clavier sur grand écran et continuité de lecture intacte lors de l'ouverture d'un écran pliable."),
            ("Synchronisation libre WebDAV & bureau", "Synchronisez favoris, historique et onglets via WebDAV ou Personal Server, avec pont vers Chromium et Firefox grâce à Aira-sync."),
        ),
        wide_caption="Aira sur grand écran HarmonyOS : espace multi-onglets fluide et raccourcis clavier natifs",
        duo_caption="Barre mobile modulable, mode lecture épuré et transfert d'onglets entre appareils",
        whisper="Quand le navigateur cesse de décider à votre place, le web redevient rapide, calme et productif.",
    ),
    "de-DE": LocalizedStoryBundle(
        paragraphs=(
            "Aira ist ein unter GPL-3.0 quelloffener Browser, der nativ für HarmonyOS NEXT auf Smartphone, Tablet und 2-in-1-PC entwickelt wurde. Tab-Wiederherstellung, automatisches Schließen inaktiver Tabs, frei sortierbare untere Werkzeugleiste sowie Tastenkürzel und zweispaltige Einstellungen auf großen Displays machen ihn zum ernsthaften Arbeitswerkzeug.",
            "Gerade im Alltag glänzen die durchdachten Details: Die Sperre externer App-Sprünge hält Artikel zuverlässig im Browser, während HTTPS-Priorität mit strengem Rückfrage-Modus öffentliche Websites schützt und lokale Router-Oberflächen sauber erreichbar lässt. Version 4.9.11 behält beim Aufklappen von Foldables die exakte Leseposition bei und rendert Mermaid-Diagramme in Markdown komplett offline.",
            "Die Community-Edition verzichtet bewusst auf Cloud-Zwang oder Kontenbindung. Lesezeichen, Skripte, Filter und der lokale Passworttresor bleiben auf dem Gerät – für geräteübergreifende Synchronisierung verbinden Sie einfach eigenes WebDAV oder einen selbst gehosteten Personal Server samt Aira-sync-Erweiterung für Chromium und Firefox.",
        ),
        features=(
            ("Power-Web-Toolkit & Offline-Mermaid", "Benutzerskripte, Werbe- und Elementfilter, konfigurierbare Übersetzung, segmentierter Download-Manager, Lese-/Romanmodus und Offline-Mermaid in Markdown."),
            ("Strikte Privatsphäre & Weiterleitungsschutz", "Getrennter Privatmodus mit Authentifizierung und unscharfer Vorschau, strenges HTTPS, sicheres DNS, lokaler Passworttresor und App-Sprung-Blocker."),
            ("Smartphone, Tablet, 2-in-1 & Foldables", "Anpassbare Werkzeugleiste, Desktop-Tastenkürzel, zweispaltige Einstellungen und nahtlose Leseposition beim Wechsel zwischen Außen- und Innendisplay."),
            ("Unabhängiger WebDAV- & Desktop-Sync", "Lesezeichen, Tabs und Seiten-Push über eigenes WebDAV oder Personal Server – direkt verknüpft mit Chromium und Firefox via Aira-sync."),
        ),
        wide_caption="Aira auf großen HarmonyOS-Bildschirmen: ruhiger Multi-Tab-Arbeitsplatz mit Tastaturkürzeln",
        duo_caption="Sortierbare mobile Leiste, fokussierter Lesemodus und direkter Tab-Abgleich",
        whisper="Wenn ein Browser sich wieder ganz nach Ihnen richtet, wird konzentriertes Recherchieren im Web mühelos.",
    ),
    "es-ES": LocalizedStoryBundle(
        paragraphs=(
            "Aira es un navegador de código abierto con licencia GPL-3.0 creado de forma nativa para HarmonyOS NEXT en móviles, tablets y equipos 2-en-1. Recuperación de pestañas, cierre automático de pestañas inactivas, barra inferior personalizable, atajos de teclado y ajustes a doble columna en pantalla grande lo convierten en una herramienta seria para trabajar a diario.",
            "Donde de verdad destaca es en el control fino sobre la web: al bloquear saltos a aplicaciones externas puedes leer artículos completos sin interrupciones, y el modo HTTPS estricto protege sitios públicos sin entorpecer paneles locales de routers. Además, la versión 4.9.11 mantiene tu posición exacta al desplegar un plegable y renderiza diagramas Mermaid sin conexión dentro de archivos Markdown.",
            "Su edición Community no exige cuentas ni nubes propietarias. Marcadores, filtros, scripts y bóveda local de contraseñas permanecen en tu dispositivo, y si deseas sincronizar entre equipos puedes usar tu propio servidor WebDAV o Personal Server junto con la extensión Aira-sync para Chromium y Firefox en escritorio.",
        ),
        features=(
            ("Caja de herramientas web y Mermaid offline", "Admite userscripts, bloqueo de anuncios y elementos, traducción configurable, descargas segmentadas, modo lectura/novela y diagramas Mermaid sin conexión."),
            ("Privacidad aislada y control de redirecciones", "Modo privado protegido con verificación y vistas previas difuminadas, HTTPS estricto, DNS seguro, bóveda local y bloqueo de saltos externos."),
            ("Pulido para móvil, tablet, 2-en-1 y plegables", "Barra inferior reordenable, atajos de teclado en pantalla grande y continuidad exacta de lectura al desplegar la pantalla interior."),
            ("Sincronización libre con WebDAV y escritorio", "Sincroniza marcadores, pestañas y envíos de páginas mediante WebDAV o Personal Server, conectado a Chromium y Firefox con Aira-sync."),
        ),
        wide_caption="Aira en pantallas amplias de HarmonyOS: espacio multipestaña ágil con atajos de teclado",
        duo_caption="Barra móvil personalizable, modo lectura sereno y sincronización entre dispositivos",
        whisper="Cuando el navegador deja de imponerte distracciones, investigar en la web vuelve a fluir con claridad.",
    ),
    "es-419": LocalizedStoryBundle(
        paragraphs=(
            "Aira es un navegador open source bajo licencia GPL-3.0 hecho de forma nativa para HarmonyOS NEXT en celulares, tablets y equipos 2-en-1. Recupera pestañas al iniciar, cierra automáticamente las que ya no usas, permite ordenar la barra inferior a tu gusto y suma atajos de teclado en pantallas grandes para trabajar sin fricción.",
            "Su valor real aparece en el control diario: al bloquear saltos forzados a apps externas terminas de leer sin interrupciones, mientras HTTPS prioritario con modo estricto cuida tu navegación pública sin romper routers locales. En la versión 4.9.11 también conserva exactamente tu lugar de lectura al desplegar un plegable y muestra diagramas Mermaid sin internet en documentos Markdown.",
            "La versión Community no te ata a ninguna nube obligatoria. Tus marcadores, filtros, userscripts y bóveda local viven en el dispositivo, y cuando quieras sincronizar puedes conectar tu propio WebDAV o Personal Server junto con la extensión de escritorio Aira-sync para Chromium y Firefox.",
        ),
        features=(
            ("Herramientas web completas y Mermaid offline", "Userscripts, filtro de anuncios y elementos manuales, traducción configurable, descargas con reanudación, modo lectura/novela y diagramas Mermaid offline."),
            ("Privacidad real y freno a redirecciones", "Pestañas privadas separadas con verificación y miniaturas borrosas, HTTPS estricto, DNS seguro, contraseñas locales y bloqueo de saltos a otras apps."),
            ("Nativo en celular, tablet, 2-en-1 y plegables", "Interfaz adaptable con atajos de teclado, ajustes en dos columnas y continuidad exacta al pasar de la pantalla externa a la interna."),
            ("Sincronización abierta por WebDAV y PC", "Comparte marcadores, historial y pestañas usando WebDAV o Personal Server propio, enlazado a Chromium y Firefox mediante Aira-sync."),
        ),
        wide_caption="Aira en tablets y 2-en-1 HarmonyOS: navegación multipestaña limpia y lista para teclado",
        duo_caption="Barra móvil adaptable, lectura sin distracciones y envío de páginas entre equipos",
        whisper="Cuando recuperas el control de tu navegador, investigar en la web vuelve a sentirse rápido y ligero.",
    ),
    "it-IT": LocalizedStoryBundle(
        paragraphs=(
            "Aira è un browser open source GPL-3.0 sviluppato nativamente per HarmonyOS NEXT su smartphone, tablet e 2-in-1. Ripristino delle schede, chiusura automatica di quelle inattive, barra inferiore riordinabile, scorciatoie da tastiera e impostazioni a due colonne sugli schermi ampi lo rendono un autentico strumento di lavoro quotidiano.",
            "La cura emerge nei dettagli che contano davvero: il blocco dei rimandi ad app esterne impedisce interruzioni durante la lettura, mentre la modalità HTTPS rigorosa protegge i siti pubblici senza ostacolare le pagine locali dei router. La versione 4.9.11 mantiene la posizione esatta aprendo un pieghevole e renderizza offline i diagrammi Mermaid nei documenti Markdown.",
            "L'edizione Community non impone alcun account né cloud proprietario. Segnalibri, script, filtri e cassaforte locale delle password restano sul dispositivo; per sincronizzare più schermi bastano un proprio server WebDAV o un Personal Server self-hosted, collegabili a Chromium e Firefox desktop tramite l'estensione Aira-sync.",
        ),
        features=(
            ("Toolkit web avanzato e Mermaid offline", "Script utente, blocco annunci ed elementi manuali, traduzione configurabile, download segmentati, modalità lettura/romanzo e diagrammi Mermaid offline."),
            ("Privacy separata e stop ai reindirizzamenti", "Schede private isolate con verifica e anteprime sfocate, avvisi HTTPS rigorosi, DNS sicuro, password locali e blocco dei salti verso app esterne."),
            ("Ottimizzato per telefono, tablet, 2-in-1 e pieghevoli", "Barra inferiore trascinabile, scorciatoie da tastiera, impostazioni a due colonne e continuità di lettura dallo schermo esterno a quello interno."),
            ("Sync libero via WebDAV e desktop", "Sincronizza segnalibri, cronologia e schede con il tuo WebDAV o Personal Server, integrato con Chromium e Firefox tramite Aira-sync."),
        ),
        wide_caption="Aira sugli schermi ampi HarmonyOS: area multi-scheda pulita con scorciatoie da tastiera",
        duo_caption="Barra mobile personalizzabile, modalità lettura essenziale e condivisione schede",
        whisper="Quando il browser torna a seguire le tue regole, cercare informazioni sul web diventa di nuovo naturale.",
    ),
    "nl-NL": LocalizedStoryBundle(
        paragraphs=(
            "Aira is een open-source browser onder GPL-3.0 die native is gebouwd voor HarmonyOS NEXT op telefoon, tablet en 2-in-1-pc. Tabherstel, automatisch sluiten van inactieve tabbladen, een herschikbare onderbalk, sneltoetsen en tweekoloms instellingen op grote schermen maken surfen weer doelgericht.",
            "Juist de praktische details maken het verschil: door externe app-omleidingen te blokkeren blijf je ongestoord in je tabblad lezen, terwijl strikte HTTPS-bescherming openbare sites beveiligt zonder lokale routerpagina's te hinderen. Versie 4.9.11 behoudt bovendien je exacte leespositie bij het openklappen van een foldable en toont Mermaid-diagrammen offline in Markdown.",
            "De Community-editie kent geen verplichte cloud of account. Bladwijzers, filters, scripts en de lokale wachtwoordkluis blijven op je eigen toestel; voor synchronisatie koppel je eenvoudig je eigen WebDAV of een zelfgehoste Personal Server, inclusief de Aira-sync-extensie voor Chromium en Firefox op de desktop.",
        ),
        features=(
            ("Uitgebreide webtools & offline Mermaid", "Gebruikersscripts, advertentie- en elementfilters, instelbare vertaling, hervatbare downloads, lees- en romanmodus plus offline Mermaid in Markdown."),
            ("Gescheiden privacy & anti-omleiding", "Aparte privémodus met vergrendeling en vervaagde voorvertoning, strikte HTTPS-meldingen, veilige DNS, lokale wachtwoordkluis en blokkering van app-sprongen."),
            ("Gepolijst voor elk schermformaat", "Volledig native voor telefoon, tablet, 2-in-1 en foldables, met toetsenbordsneltoetsen en naadloos doorlezen bij het openvouwen."),
            ("Vrije WebDAV- & desktopsynchronisatie", "Synchroniseer bladwijzers, geschiedenis en tabbladen via eigen WebDAV of Personal Server, gekoppeld aan Chromium en Firefox via Aira-sync."),
        ),
        wide_caption="Aira op grote HarmonyOS-schermen: rustige multi-tabwerkplek met sneltoetsen",
        duo_caption="Aanpasbare mobiele werkbalk, geconcentreerde leesmodus en directe pagsync",
        whisper="Zodra je browser geen aandacht meer opeist, voelt werken op het web weer licht en scherp.",
    ),
    "pt-PT": LocalizedStoryBundle(
        paragraphs=(
            "O Aira é um navegador open-source sob licença GPL-3.0 criado nativamente para HarmonyOS NEXT em telemóveis, tablets e 2-em-1. Com restauro de separadores, fecho automático de páginas inativas, barra inferior reordenável, atalhos de teclado e definições em duas colunas, transforma a navegação numa verdadeira estação produtiva.",
            "Os pormenores revelam o cuidado de engenharia: bloquear saltos para aplicações externas mantém a leitura no navegador sem interrupções, enquanto a prioridade HTTPS com modo estrito protege sites públicos sem quebrar painéis locais de routers. A versão 4.9.11 preserva ainda a posição exata ao desdobrar ecrãs dobráveis e renderiza diagramas Mermaid offline em Markdown.",
            "A edição Community dispensa qualquer nuvem obrigatória. Favoritos, scripts, filtros e o cofre local de palavras-passe permanecem no equipamento, podendo sincronizar entre dispositivos através do seu próprio WebDAV ou Personal Server, ligado ao Chromium e Firefox no computador com a extensão Aira-sync.",
        ),
        features=(
            ("Ferramentas web completas e Mermaid offline", "Suporta scripts de utilizador, filtro de anúncios e elementos, tradução configurável, transferências segmentadas, modo leitura/romance e Mermaid offline em Markdown."),
            ("Privacidade isolada e controlo de redirecionamentos", "Modo privado separado com autenticação e pré-visualização desfocada, HTTPS estrito, DNS seguro, cofre local e bloqueio de saltos externos."),
            ("Refinado para telemóvel, tablet, 2-em-1 e dobráveis", "Barra personalizável, atalhos de teclado em ecrãs largos e continuidade exata ao passar do ecrã exterior para o interior."),
            ("Sincronização livre via WebDAV e computador", "Sincronize favoritos, histórico e separadores pelo seu WebDAV ou Personal Server, integrado com Chromium e Firefox através do Aira-sync."),
        ),
        wide_caption="Aira em ecrãs largos HarmonyOS: espaço limpo de vários separadores pronto para teclado",
        duo_caption="Barra móvel personalizável, modo de leitura sereno e sincronização entre dispositivos",
        whisper="Quando o navegador deixa de o distrair, pesquisar na web volta a ser rápido e sereno.",
    ),
    "pt-BR": LocalizedStoryBundle(
        paragraphs=(
            "O Aira é um navegador open source GPL-3.0 construído nativamente para HarmonyOS NEXT em celulares, tablets e PCs 2-em-1. Restauração de abas, fechamento automático de páginas ociosas, barra inferior reorganizável, atalhos de teclado e ajustes em duas colunas nas telas grandes fazem dele uma ferramenta de produtividade de verdade.",
            "Os detalhes mostram foco em quem usa a web a sério: bloquear redirecionamentos para apps externos mantém textos e fóruns dentro do próprio navegador, enquanto o HTTPS prioritário com modo estrito protege sites públicos sem atrapalhar roteadores na rede local. A versão 4.9.11 também preserva o ponto exato de leitura ao abrir celulares dobráveis e renderiza diagramas Mermaid offline em arquivos Markdown.",
            "Na edição Community, não existe dependência de nuvem proprietária. Favoritos, filtros, scripts e cofre local de senhas ficam no dispositivo, e para sincronizar tudo basta usar seu próprio WebDAV ou um Personal Server auto-hospedado junto com a extensão Aira-sync no Chromium e no Firefox do computador.",
        ),
        features=(
            ("Arsenal web completo e Mermaid offline", "Scripts de usuário, bloqueio de anúncios e elementos, tradução configurável, downloads em partes com retomada, modo leitura/novela e Mermaid offline em Markdown."),
            ("Privacidade isolada e trava de redirecionamento", "Aba privada separada com autenticação e prévia borrada, HTTPS estrito, DNS seguro, cofre local de senhas e bloqueio de saltos para outros apps."),
            ("Lapidado para celular, tablet, 2-em-1 e dobráveis", "Barra inferior arrastável, atalhos de teclado em telas amplas e continuidade exata da rolagem ao abrir a tela interna."),
            ("Sincronização livre por WebDAV e desktop", "Sincronize favoritos, histórico e abas via WebDAV ou Personal Server próprio, conectado ao Chromium e Firefox com a extensão Aira-sync."),
        ),
        wide_caption="Aira em telas amplas HarmonyOS: múltiplas abas organizadas com atalhos de teclado",
        duo_caption="Barra móvel ajustável, modo leitura limpo e envio rápido de páginas entre aparelhos",
        whisper="Quando o navegador para de competir pela sua atenção, pesquisar na web volta a ser leve e preciso.",
    ),
    "ar": LocalizedStoryBundle(
        paragraphs=(
            "Aira متصفح مفتوح المصدر بترخيص GPL-3.0 مبني أصلياً لنظام HarmonyOS NEXT على الهواتف والأجهزة اللوحية وحواسيب 2-في-1. يجمع بين استعادة الجلسات وإغلاق التبويبات الخاملة تلقائياً وشريط أدوات سفلي قابل لإعادة الترتيب واختصارات لوحة المفاتيح وإعدادات بعمودين للشاشات الواسعة، ليحول التصفح اليومي إلى بيئة عمل منظمة.",
            "تظهر قوته الحقيقية في التفاصيل الدقيقة: حظر التحويل القسري إلى التطبيقات الخارجية يبقي المقالات داخل المتصفح دون مقاطعة، بينما يفضّل HTTPS للمواقع العامة مع تنبيه الوضع الصارم دون تعطيل صفحات الموجهات المحلية. كما يحفظ الإصدار 4.9.11 موضع القراءة بدقة عند فتح الأجهزة القابلة للطي ويعرض مخططات Mermaid داخل مستندات Markdown دون اتصال.",
            "لا يفرض إصدار Community أي سحابة أو حساب إلزامي؛ إذ تبقى الإشارات والسكريبتات والفلاتر وخزنة كلمات المرور المحلية على جهازك، وعند رغبتك بالمزامنة يمكنك ربط خادم WebDAV الخاص بك أو Personal Server المستضاف ذاتياً مع إضافة Aira-sync لمتصفحي Chromium وFirefox على الحاسوب.",
        ),
        features=(
            ("أدوات ويب متكاملة وMermaid دون إنترنت", "يدعم سكريبتات المستخدم وحجب الإعلانات والعناصر والترجمة القابلة للتخصيص وإدارة التنزيلات المجزأة ووضع القراءة والروايات وعرض Mermaid محلياً."),
            ("عزل الخصوصية ومنع التحويل القسري", "وضع خاص معزول بقفل تحقق ومعاينة مموهة، وتنبيه HTTPS الصارم، وDNS آمن، وخزنة كلمات مرور محلية ومنع فتح التطبيقات الخارجية قسراً."),
            ("توافق أصلي لكل الأحجام والأجهزة القابلة للطي", "شريط سفلي قابل للسحب واختصارات لوحة مفاتيح للشاشات الكبيرة واستمرارية قراءة سلسة عند الانتقال من الشاشة الخارجية إلى الداخلية."),
            ("مزامنة حرة عبر WebDAV والحاسوب", "زامن الإشارات والتبويبات والسجل عبر WebDAV أو Personal Server الخاص بك مع ربط مباشر بـ Chromium وFirefox عبر Aira-sync."),
        ),
        wide_caption="متصفح Aira على شاشات HarmonyOS الواسعة: مساحة تبويبات هادئة مع اختصارات لوحة المفاتيح",
        duo_caption="شريط أدوات مرن للهاتف ووضع قراءة مريح ومزامنة صفحات بين الأجهزة",
        whisper="عندما يتوقف المتصفح عن تشتيتك، تعود القراءة والبحث على الويب إلى سرعتهما وصفائهما.",
    ),
    "id-ID": LocalizedStoryBundle(
        paragraphs=(
            "Aira adalah browser open-source berlisensi GPL-3.0 yang dibangun native untuk HarmonyOS NEXT di ponsel, tablet, dan PC 2-in-1. Pemulihan tab saat dibuka, penutupan otomatis tab tak terpakai, bilah bawah yang bisa disusun ulang, hingga pintasan keyboard dan pengaturan dua kolom di layar besar menjadikannya alat kerja web yang serius.",
            "Keunggulannya paling terasa pada detail sehari-hari: memblokir lompatan aplikasi eksternal menjaga artikel tetap terbuka di dalam browser, sementara prioritas HTTPS dengan mode ketat melindungi situs publik tanpa mengganggu halaman router lokal. Versi 4.9.11 juga menjaga posisi baca saat ponsel lipat dibuka dan merender diagram Mermaid secara offline di dokumen Markdown.",
            "Edisi Community bebas dari ketergantungan cloud resmi. Penanda, skrip, filter, dan brankas kata sandi lokal tersimpan langsung di perangkat; saat butuh sinkronisasi lintas perangkat, cukup hubungkan WebDAV milik sendiri atau Personal Server self-hosted bersama ekstensi Aira-sync untuk Chromium dan Firefox di desktop.",
        ),
        features=(
            ("Toolkit Web Lengkap & Mermaid Offline", "Mendukung userscript, filter iklan dan elemen manual, terjemahan web, unduhan tersegmentasi, mode baca/novel, serta diagram Mermaid offline di Markdown."),
            ("Privasi Terpisah & Cegah Pengalihan Paksa", "Mode privat terisolasi dengan verifikasi dan pratinjau buram, peringatan HTTPS ketat, DNS aman, brankas kata sandi lokal, dan pemblokir lompatan aplikasi."),
            ("Matang di Ponsel, Tablet, 2-in-1 & Lipat", "Bilah bawah dapat diatur ulang, pintasan keyboard layar lebar, dan kontinuitas posisi gulir mulus saat membuka layar perangkat lipat."),
            ("Sinkronisasi Mandiri WebDAV & Desktop", "Sinkronkan penanda, riwayat, dan tab melalui WebDAV atau Personal Server sendiri, tersambung ke Chromium dan Firefox lewat Aira-sync."),
        ),
        wide_caption="Aira di layar lebar HarmonyOS: ruang kerja multi-tab bersih dengan pintasan keyboard",
        duo_caption="Bilah bawah fleksibel di ponsel, mode baca fokus, dan kirim halaman lintas perangkat",
        whisper="Saat browser berhenti berebut perhatianmu, mencari informasi di web kembali terasa cepat dan jernih.",
    ),
    "vi-VN": LocalizedStoryBundle(
        paragraphs=(
            "Aira là trình duyệt mã nguồn mở GPL-3.0 xây dựng thuần bản địa cho HarmonyOS NEXT trên điện thoại, máy tính bảng và máy tính 2-trong-1. Từ khôi phục phiên thẻ, tự động đóng thẻ nhàn rỗi, thanh công cụ dưới kéo thả sắp xếp đến phím tắt và cài đặt hai cột trên màn hình lớn, mọi chi tiết đều phục vụ tốc độ làm việc thực thụ.",
            "Điểm khiến người dùng chuyên sâu hài lòng nằm ở quyền kiểm soát đến từng thao tác: chặn chuyển hướng sang ứng dụng ngoài giúp bạn đọc trọn bài viết ngay trong trình duyệt, còn chế độ HTTPS nghiêm ngặt bảo vệ trang công cộng mà vẫn mở mượt trang cấu hình router nội bộ. Bản 4.9.11 còn giữ nguyên vị trí cuộn khi mở màn hình gập và dựng sơ đồ Mermaid ngoại tuyến ngay trong tài liệu Markdown.",
            "Phiên bản Community không trói buộc vào đám mây hay tài khoản riêng. Dấu trang, userscript, bộ lọc và kho mật khẩu nằm gọn trên máy; khi cần đồng bộ đa thiết bị, bạn chỉ cần nối WebDAV cá nhân hoặc Personal Server tự lưu trữ cùng tiện ích Aira-sync cho Chromium và Firefox trên máy tính.",
        ),
        features=(
            ("Bộ công cụ web toàn diện & Mermaid ngoại tuyến", "Hỗ trợ userscript, chặn quảng cáo và ẩn phần tử thủ công, dịch trang, quản lý tải phân mảnh, chế độ đọc/tiểu thuyết và vẽ Mermaid ngoại tuyến trong Markdown."),
            ("Tách biệt riêng tư & chặn ép mở ứng dụng", "Chế độ ẩn danh tách riêng có khóa xác thực và làm mờ xem trước, nhắc HTTPS nghiêm ngặt, DNS an toàn, kho mật khẩu cục bộ và chặn nhảy ứng dụng ngoài."),
            ("Tối ưu điện thoại, máy tính bảng, 2-trong-1 và máy gập", "Thanh công cụ dưới tùy chỉnh thứ tự, phím tắt màn hình lớn và giữ nguyên vị trí đọc liền mạch khi mở từ màn hình ngoài vào trong."),
            ("Đồng bộ tự chủ qua WebDAV & máy tính", "Đồng bộ dấu trang, lịch sử và thẻ mở bằng WebDAV hoặc Personal Server tự dựng, kết nối thẳng Chromium và Firefox qua Aira-sync."),
        ),
        wide_caption="Aira trên màn hình rộng HarmonyOS: không gian đa thẻ gọn gàng sẵn sàng phím tắt",
        duo_caption="Thanh công cụ di động linh hoạt, chế độ đọc tập trung và đẩy trang giữa các thiết bị",
        whisper="Khi trình duyệt không còn tự ý làm phiền, việc tra cứu trên web lại nhẹ nhàng và sắc nét.",
    ),
    "th-TH": LocalizedStoryBundle(
        paragraphs=(
            "Aira คือเบราว์เซอร์โอเพนซอร์สสัญญาอนุญาต GPL-3.0 ที่พัฒนาแบบเนทีฟสำหรับ HarmonyOS NEXT ครบทั้งมือถือ แท็บเล็ต และพีซี 2-in-1 ตั้งแต่การกู้คืนแท็บ ปิดแท็บที่ไม่ได้ใช้อัตโนมัติ แถบเครื่องมือด้านล่างที่ลากเรียงเองได้ ไปจนถึงคีย์ลัดและหน้าตั้งค่าสองคอลัมน์บนจอใหญ่ ทุกอย่างออกแบบมาเพื่อการทำงานจริง",
            "จุดเด่นที่ผู้ใช้สายจริงจังหลงรักคือการคุมเว็บได้ละเอียดทุกจุด ทั้งบล็อกการเด้งเปิดแอปภายนอกเพื่ออ่านบทความต่อได้ไม่สะดุด และโหมด HTTPS เข้มงวดที่เตือนก่อนลดระดับความปลอดภัยโดยไม่กระทบการเข้าหน้าตั้งค่าเราเตอร์ในวงแลน เวอร์ชัน 4.9.11 ยังคงตำแหน่งการอ่านเดิมเมื่อกางจอพับ และแสดงแผนภาพ Mermaid ในเอกสาร Markdown แบบออฟไลน์ได้ด้วย",
            "รุ่น Community ไม่ผูกมัดกับคลาวด์หรือบัญชีใด บุ๊กมาร์ก สคริปต์ ตัวกรอง และคลังรหัสผ่านเก็บไว้ในเครื่องโดยค่าเริ่มต้น หากต้องการซิงก์ข้ามอุปกรณ์ก็ต่อ WebDAV ของคุณเองหรือ Personal Server ที่โฮสต์เอง พร้อมส่วนขยาย Aira-sync สำหรับ Chromium และ Firefox บนเดสก์ท็อปได้ทันที",
        ),
        features=(
            ("เครื่องมือเว็บครบเครื่องและ Mermaid ออฟไลน์", "รองรับ Userscript บล็อกโฆษณาและซ่อนองค์ประกอบ แปลหน้าเว็บ จัดการดาวน์โหลดแบบแบ่งส่วน โหมดอ่าน/นิยาย และแสดงผัง Mermaid ออฟไลน์ใน Markdown"),
            ("แยกความเป็นส่วนตัวและกันเด้งข้ามแอป", "โหมดส่วนตัวแยกข้อมูลพร้อมยืนยันตัวตนและเบลอพรีวิว เตือน HTTPS เข้มงวด DNS ปลอดภัย คลังรหัสผ่านในเครื่อง และบล็อกการเด้งไปแอปอื่น"),
            ("ลงตัวทุกขนาดหน้าจอและเครื่องจอพับ", "แถบเครื่องมือปรับตำแหน่งได้ คีย์ลัดสำหรับจอใหญ่ และอ่านต่อจากตำแหน่งเดิมได้ทันทีเมื่อกางจอพับจากจอนอกสู่จอใน"),
            ("ซิงก์อิสระผ่าน WebDAV และเดสก์ท็อป", "ซิงก์บุ๊กมาร์ก ประวัติ และแท็บข้ามเครื่องผ่าน WebDAV หรือ Personal Server ของคุณเอง เชื่อมต่อ Chromium และ Firefox ด้วย Aira-sync"),
        ),
        wide_caption="Aira บนหน้าจอกว้าง HarmonyOS: พื้นที่หลายแท็บสะอาดตาพร้อมคีย์ลัดครบครัน",
        duo_caption="แถบเครื่องมือมือถือปรับแต่งได้ โหมดอ่านไร้สิ่งรบกวน และการส่งหน้าเว็บข้ามอุปกรณ์",
        whisper="เมื่อเบราว์เซอร์หยุดแย่งสมาธิจากคุณ การค้นคว้าบนเว็บก็กลับมาลื่นไหลและชัดเจนอีกครั้ง",
    ),
    "ms-MY": LocalizedStoryBundle(
        paragraphs=(
            "Aira ialah pelayar web sumber terbuka berlesen GPL-3.0 yang dibina secara natif untuk HarmonyOS NEXT merentasi telefon, tablet dan PC 2-dalam-1. Pemulihan tab, penutupan automatik tab terbiar, bar alat bawah boleh seret, pintasan papan kekunci serta tetapan dua lajur pada skrin besar menjadikannya ruang kerja web yang benar-benar cekap.",
            "Ketelitiannya paling ketara dalam penggunaan harian: sekatan lompatan aplikasi luar memastikan artikel kekal dibuka dalam pelayar, manakala keutamaan HTTPS mod ketat melindungi laman awam tanpa mengganggu halaman penghala tempatan. Versi 4.9.11 turut mengekalkan kedudukan bacaan apabila skrin boleh lipat dibuka dan memaparkan carta Mermaid secara luar talian dalam dokumen Markdown.",
            "Edisi Community bebas sepenuhnya daripada kunci awan. Penanda buku, skrip, penapis dan peti kata laluan disimpan secara setempat; apabila memerlukan penyegerakan rentas peranti, sambungkan sahaja WebDAV sendiri atau Personal Server hos kendiri bersama sambungan Aira-sync untuk Chromium dan Firefox di desktop.",
        ),
        features=(
            ("Kit Alat Web Lengkap & Mermaid Luar Talian", "Menyokong skrip pengguna, penapis iklan dan elemen manual, terjemahan web, muat turun bersegmen, mod bacaan/novel serta carta Mermaid luar talian dalam Markdown."),
            ("Privasi Terasing & Kawalan Lencongan", "Mod peribadi berasingan dengan pengesahan dan pratonton kabur, amaran HTTPS ketat, DNS selamat, peti kata laluan tempatan dan sekatan lompatan aplikasi."),
            ("Halus untuk Telefon, Tablet, 2-dalam-1 & Lipat", "Bar alat boleh disusun semula, pintasan papan kekunci skrin besar dan kesinambungan kedudukan bacaan ketika membuka skrin lipat."),
            ("Segerak Bebas melalui WebDAV & Desktop", "Segerakkan penanda buku, sejarah dan tab menerusi WebDAV atau Personal Server sendiri, dipautkan ke Chromium dan Firefox melalui Aira-sync."),
        ),
        wide_caption="Aira pada skrin lebar HarmonyOS: ruang kerja berbilang tab kemas dengan pintasan papan kekunci",
        duo_caption="Bar alat mudah alih boleh laras, mod bacaan tenang dan hantaran halaman rentas peranti",
        whisper="Apabila pelayar tidak lagi mengganggu tumpuan anda, pencarian maklumat di web kembali pantas dan tenang.",
    ),
    "fil-PH": LocalizedStoryBundle(
        paragraphs=(
            "Ang Aira ay isang GPL-3.0 open-source browser na binuo nang native para sa HarmonyOS NEXT sa phone, tablet, at 2-in-1 PC. Mula sa pagbabalik ng mga tab, awtomatikong pagsasara ng matagal nang hindi ginagamit na tab, naiaayos na bottom toolbar, hanggang keyboard shortcuts at two-column settings sa malaking screen, ginawa itong tunay na katuwang sa trabaho.",
            "Ramdam ang maingat na disenyo sa maliliit na detalye: pinipigilan ng external app-jump blocking ang sapilitang paglipat sa ibang app para matapos mo ang binabasa sa loob ng browser, habang inuuna ang HTTPS na may babala sa strict mode nang hindi sinisira ang lokal na router page. Sa v4.9.11, nananatili rin ang eksaktong puwesto ng binabasa pagbukas ng foldable screen at gumagana nang offline ang Mermaid diagrams sa Markdown.",
            "Walang sapilitang cloud account ang Community build. Nananatili sa device ang mga bookmark, script, filter, at local password vault—at kung gusto mong mag-sync sa iba't ibang device, ikabit lang ang sarili mong WebDAV o Personal Server kasama ang Aira-sync extension para sa desktop Chromium at Firefox.",
        ),
        features=(
            ("Kumpletong Web Toolkit at Offline Mermaid", "May userscripts, ad at element hiding, web translation, segmented download manager, reading/novel modes, at offline Mermaid diagrams sa Markdown."),
            ("Hiwalay na Privacy at Redirect Blocker", "Hiwalay na private browsing na may lock at malabong preview, strict HTTPS prompts, safe DNS, lokal na password vault, at harang sa app redirect."),
            ("Pulido sa Phone, Tablet, 2-in-1 at Foldable", "Naiaayos na bottom toolbar, keyboard shortcuts sa malaking screen, at tuloy-tuloy na posisyon ng pagbabasa mula cover hanggang inner screen."),
            ("Malayang WebDAV at Desktop Sync", "I-sync ang bookmarks, history, at tabs gamit ang sariling WebDAV o Personal Server, na nakakonekta sa Chromium at Firefox sa pamamagitan ng Aira-sync."),
        ),
        wide_caption="Aira sa malawak na screen ng HarmonyOS: malinis na multi-tab workspace na handa sa keyboard",
        duo_caption="Naiaayos na mobile toolbar, tahimik na reading mode, at mabilis na page push",
        whisper="Kapag hindi na nakikipag-agawan ng atensyon ang browser mo, nagiging magaan at malinaw muli ang pagre-research.",
    ),
    "sw": LocalizedStoryBundle(
        paragraphs=(
            "Aira ni kivinjari cha chanzo huria chini ya GPL-3.0 kilichojengwa asili kwa HarmonyOS NEXT kwenye simu, vishikwambi na kompyuta za 2-in-1. Kuanzia kurejesha vichupo, kufunga vichupo visivyotumika kiotomatiki, upau wa chini unaopangika upya hadi njia za mkato za kibodi kwenye skrini kubwa, kimeundwa kwa kazi makini za kila siku.",
            "Ubora wake unaonekana katika maelezo madogo: kuzuia uhamisho wa lazima kwenda programu za nje kunakuwezesha kumaliza kusoma ndani ya kivinjari, huku HTTPS kali ikilinda tovuti za umma bila kuharibu kurasa za ruta za ndani. Toleo la 4.9.11 pia huhifadhi nafasi yako halisi ya kusoma unapofungua simu inayokunjika na kuonyesha michoro ya Mermaid bila mtandao katika Markdown.",
            "Toleo la Community halikulazimishi akaunti wala wingu la kampuni. Alamisho, hati za mtumiaji, vichujio na hifadhi ya nywila hukaa kwenye kifaa chako, na ukitaka kusawazisha unaweza kuunganisha WebDAV yako au Personal Server binafsi pamoja na kiendelezi cha Aira-sync kwa Chromium na Firefox.",
        ),
        features=(
            ("Zana Kamili za Wavuti & Mermaid Bila Mtandao", "Hati za mtumiaji, kuzuia matangazo na vipengele, tafsiri ya kurasa, upakuaji uliogawanywa, hali ya kusoma na michoro ya Mermaid bila mtandao."),
            ("Faragha Iliyotengwa & Kuzuia Uhamisho", "Hali ya faragha yenye uthibitisho na muhtasari wenye ukungu, arifa za HTTPS kali, DNS salama, hifadhi ya nywila ya ndani na kuzuia kuruka kwenda programu nyingine."),
            ("Imara Kwenye Kila Aina ya Skrini", "Upau wa chini unaopangwa upya, njia za mkato za kibodi na muendelezo sahihi wa kusoma unapofungua skrini inayokunjika."),
            ("Usawazishaji Huru wa WebDAV & Kompyuta", "Sawazisha alamisho, historia na vichupo kupitia WebDAV au Personal Server yako, ikiunganishwa na Chromium na Firefox kwa Aira-sync."),
        ),
        wide_caption="Aira kwenye skrini pana za HarmonyOS: nafasi safi ya vichupo vingi tayari kwa kibodi",
        duo_caption="Upau wa simu unaoweza kubinafsishwa, hali ya kusoma tulivu na ushiriki wa kurasa",
        whisper="Kivinjari kinapoacha kukuvuruga, utafiti mtandaoni unarudi kuwa mwepesi na wenye umakini.",
    ),
    "ru-RU": LocalizedStoryBundle(
        paragraphs=(
            "Aira — открытый браузер под лицензией GPL-3.0, созданный нативно для HarmonyOS NEXT на смартфонах, планшетах и ПК 2-в-1. Восстановление сессии, автозакрытие неактивных вкладок, перестраиваемая нижняя панель, клавиатурные сочетания и двухколоночные настройки на больших экранах превращают его в собранный рабочий инструмент.",
            "Его сильная сторона — тонкий контроль над вебом: блокировка переходов во внешние приложения позволяет дочитывать статьи прямо во вкладке, а строгий режим HTTPS защищает публичные сайты, не мешая открывать локальные панели роутеров. В версии 4.9.11 сохраняется точная позиция чтения при раскрытии складного экрана, а диаграммы Mermaid в Markdown рендерятся полностью офлайн.",
            "Версия Community принципиально не привязана к фирменному облаку. Закладки, скрипты, фильтры и локальное хранилище паролей остаются на устройстве, а для синхронизации между устройствами подключается ваш WebDAV или собственный Personal Server с расширением Aira-sync для настольных Chromium и Firefox.",
        ),
        features=(
            ("Инструменты для веба и офлайн Mermaid", "Пользовательские скрипты, фильтрация рекламы и элементов, настраиваемый перевод, многопоточные загрузки, режим чтения/книг и офлайн-диаграммы Mermaid в Markdown."),
            ("Изоляция приватности и защита от переходов", "Отдельный приватный режим с проверкой доступа и размытием превью, строгий HTTPS, безопасный DNS, локальный менеджер паролей и блокировка скачков в сторонние приложения."),
            ("Смартфоны, планшеты, 2-в-1 и складные экраны", "Перетаскиваемая нижняя панель, горячие клавиши на широких экранах и бесшовное сохранение позиции при раскрытии складного устройства."),
            ("Независимая синхронизация WebDAV и ПК", "Синхронизируйте закладки, историю и вкладки через собственный WebDAV или Personal Server, связанный с Chromium и Firefox расширением Aira-sync."),
        ),
        wide_caption="Aira на широких экранах HarmonyOS: чистое рабочее пространство с вкладками и горячими клавишами",
        duo_caption="Настраиваемая мобильная панель, режим чтения и мгновенная передача страниц между устройствами",
        whisper="Когда браузер перестаёт решать за вас, работа с информацией в сети снова становится лёгкой и точной.",
    ),
    "pl-PL": LocalizedStoryBundle(
        paragraphs=(
            "Aira to otwarta przeglądarka na licencji GPL-3.0 stworzona natywnie dla HarmonyOS NEXT na telefony, tablety i komputery 2-w-1. Przywracanie sesji, automatyczne zamykanie bezczynnych kart, konfigurowalny dolny pasek, skróty klawiszowe i dwukolumnowe ustawienia na większych ekranach czynią z niej konkretne narzędzie codziennej pracy.",
            "Jej jakość widać w detalach, które liczą się na co dzień: blokowanie skoków do zewnętrznych aplikacji pozwala spokojnie doczytać artykuł w przeglądarce, a ścisły tryb HTTPS chroni publiczne witryny bez utrudniania dostępu do panelu lokalnego routera. Wersja 4.9.11 zachowuje też dokładną pozycję tekstu po rozłożeniu składanego ekranu i renderuje diagramy Mermaid offline w plikach Markdown.",
            "Edycja Community obywa się bez obowiązkowej chmury i konta. Zakładki, skrypty, filtry oraz lokalny sejf haseł pozostają na urządzeniu, a synchronizację między sprzętami zapewnia własny serwer WebDAV lub Personal Server połączony z Chromium i Firefoxem na komputerze przez rozszerzenie Aira-sync.",
        ),
        features=(
            ("Zaawansowane narzędzia webowe i Mermaid offline", "Skrypty użytkownika, blokowanie reklam i ręczne ukrywanie elementów, tłumaczenie stron, pobieranie z wznawianiem, tryb czytania/powieści i diagramy Mermaid offline."),
            ("Odizolowana prywatność i kontrola przekierowań", "Osobny tryb prywatny z blokadą i rozmytym podglądem, komunikaty ścisłego HTTPS, bezpieczny DNS, lokalny sejf haseł i blokada zewnętrznych przekierowań."),
            ("Dopracowana na telefon, tablet, 2-w-1 i składane", "Przeciągany dolny pasek, skróty klawiszowe na dużych ekranach i płynne zachowanie pozycji przy rozkładaniu ekranu."),
            ("Niezależna synchronizacja WebDAV i desktop", "Synchronizuj zakładki, historię i karty przez własny WebDAV lub Personal Server, spięty z Chromium i Firefoxem dodatkiem Aira-sync."),
        ),
        wide_caption="Aira na dużych ekranach HarmonyOS: przejrzyste karty i obsługa skrótów klawiszowych",
        duo_caption="Konfigurowalny pasek mobilny, spokojny tryb czytania i szybkie przesyłanie stron",
        whisper="Gdy przeglądarka przestaje walczyć o Twoją uwagę, wyszukiwanie informacji w sieci znów staje się lekkie.",
    ),
    "tr-TR": LocalizedStoryBundle(
        paragraphs=(
            "Aira, telefon, tablet ve 2'si 1 arada bilgisayarlar için HarmonyOS NEXT'e yerel olarak geliştirilen GPL-3.0 açık kaynaklı bir tarayıcıdır. Sekme kurtarma, kullanılmayan sekmeleri otomatik kapatma, sürüklenebilir alt araç çubuğu, klavye kısayolları ve geniş ekranda çift sütunlu ayarlarla günlük web işlerini akıcı kılar.",
            "Asıl farkı günlük ayrıntılarda hissedilir: harici uygulama yönlendirmelerini engellediğinizde makaleler tarayıcı içinde kalır; sıkı HTTPS modu yerel yönlendirici arayüzlerini bozmadan genel siteleri korur. 4.9.11 sürümü ayrıca katlanabilir cihazlarda ekranı açtığınızda okuma konumunu korur ve Markdown belgelerindeki Mermaid diyagramlarını çevrimdışı işler.",
            "Community sürümü hiçbir bulut hesabına bağlı kalmaz. Yer imleri, kullanıcı betikleri, filtreler ve yerel parola kasası cihazınızda saklanır; cihazlar arası eşitleme için kendi WebDAV sunucunuzu veya Personal Server kurulumunuzu, masaüstünde Chromium ve Firefox için Aira-sync eklentisiyle birlikte kullanabilirsiniz.",
        ),
        features=(
            ("Güçlü Web Araçları ve Çevrimdışı Mermaid", "Kullanıcı betikleri, reklam ve öğe gizleme, yapılandırılabilir çeviri, parçalı indirme yöneticisi, okuma/roman modu ve Markdown içinde çevrimdışı Mermaid desteği."),
            ("Yalıtılmış Gizlilik ve Yönlendirme Kilidi", "Kimlik doğrulamalı ve bulanık önizlemeli özel mod, sıkı HTTPS uyarıları, güvenli DNS, yerel parola kasası ve harici uygulama sıçrama engeli."),
            ("Telefon, Tablet, 2'si 1 Arada ve Katlanabilir Uyumu", "Özelleştirilebilir alt çubuk, geniş ekran kısayolları ve dış ekrandan iç ekrana geçerken kesintisiz okuma konumu."),
            ("Özgür WebDAV ve Masaüstü Eşitleme", "Yer imlerini, geçmişi ve sekmeleri kendi WebDAV veya Personal Server'ınızla eşitleyin; Aira-sync ile Chromium ve Firefox'a bağlanın."),
        ),
        wide_caption="Geniş HarmonyOS ekranlarında Aira: klavye dostu, sade çoklu sekme çalışma alanı",
        duo_caption="Özelleştirilebilir mobil araç çubuğu, odaklanmış okuma modu ve cihazlar arası sayfa aktarımı",
        whisper="Tarayıcınız dikkatiniz için yarışmayı bıraktığında, webde araştırma yapmak yeniden akıcı ve berrak olur.",
    ),
}


# ==============================================================================
# 2. HANDYSEND (`handysend`, Card 15) — Card Metadata (24 Locales)
# ==============================================================================

HANDYSEND_CARD_I18N: dict[str, LocalizedCardMeta] = {
    "zh-Hans": LocalizedCardMeta(
        eyebrow="效率神器 · 跨端快传",
        title="HandySend：Rust 原生内核，打通 LocalSend 与互传联盟",
        subtitle="纯血 ArkUI 桥接 Rust 传输核心：局域网整目录直传电脑，更可借蓝牙发现 + Wi-Fi Direct 免同 Wi-Fi 互传动态照片。",
        editorial_lead="办公桌前最消耗心力的瞬间，莫过于在鸿蒙手机、Mac、Windows 与另一台安卓机之间来回倒腾一份大文件或一段剪贴板文本。HandySend 便捷快传用纯原生 ArkUI 加上 Rust 传输内核，一次性拆掉了横在多系统之间的那堵墙。",
    ),
    "zh-Hant": LocalizedCardMeta(
        eyebrow="效率神器 · 跨端快傳",
        title="HandySend：Rust 原生核心，打通 LocalSend 與互傳聯盟",
        subtitle="純血 ArkUI 橋接 Rust 傳輸核心：區域網路整目錄直傳電腦，更可藉藍牙發現 + Wi-Fi Direct 免同 Wi-Fi 互傳動態照片。",
        editorial_lead="辦公桌前最消耗心力的瞬間，莫過於在鴻蒙手機、Mac、Windows 與另一台安卓機之間來回倒騰一份大檔案或一段剪貼簿文字。HandySend 便捷快傳用純原生 ArkUI 加上 Rust 傳輸核心，一次性拆掉了橫在多系統之間的那堵牆。",
    ),
    "en-US": LocalizedCardMeta(
        eyebrow="PRODUCTIVITY · INSTANT TRANSFER",
        title="HandySend: Rust-Powered LocalSend v2 & Cross-Brand Direct Transfer",
        subtitle="Native HarmonyOS ArkUI + Rust NAPI engine: send folders, clipboards, and Live Photos over LAN or Wi-Fi Direct without sharing a Wi-Fi network.",
        editorial_lead="Nothing breaks creative momentum faster than emailing yourself a video or fighting cables between a HarmonyOS device, a laptop, and another phone. HandySend pairs native ArkUI with a Rust transport core to move files, folders, clipboards, and Live Photos effortlessly across ecosystems.",
    ),
    "en-GB": LocalizedCardMeta(
        eyebrow="PRODUCTIVITY · INSTANT TRANSFER",
        title="HandySend: Rust-Powered LocalSend v2 & Cross-Brand Direct Transfer",
        subtitle="Native HarmonyOS ArkUI bridged to Rust via NAPI: transfer folders, clipboards, and Live Photos across LAN or Wi-Fi Direct with no shared Wi-Fi needed.",
        editorial_lead="Few everyday tasks sap momentum like juggling chat apps and cables just to pass files between a HarmonyOS phone, a computer, and a colleague's handset. HandySend unites native ArkUI with a Rust core so cross-platform transfers simply flow.",
    ),
    "ja-JP": LocalizedCardMeta(
        eyebrow="仕事効率化 · 高速クロス転送",
        title="HandySend：Rust ネイティブ核で LocalSend と相互転送アライアンスを両立",
        subtitle="ArkUI + Rust NAPI でフォルダ・クリップボード・ライブ写真を高速転送。同一 Wi-Fi 不要の BLE + Wi-Fi Direct にも対応。",
        editorial_lead="HarmonyOS スマホやタブレットと PC、他社製スマホの間で大容量ファイルやクリップボードを行き来させる手間は意外と大きいもの。HandySend はネイティブ ArkUI と Rust 転送コアで OS の垣根を軽々と越えます。",
    ),
    "ko-KR": LocalizedCardMeta(
        eyebrow="생산성 필수 앱 · 초고속 전송",
        title="HandySend: Rust 네이티브 코어로 LocalSend와 기기 직통 전송을 하나로",
        subtitle="순수 ArkUI + Rust NAPI 전송 엔진: 폴더 트리, 클립보드, 라이브 포토까지 LAN 및 Wi-Fi Direct로 같은 Wi-Fi 없이도 고속 전송.",
        editorial_lead="HarmonyOS 폰과 노트북, 다른 브랜드 스마트폰 사이에서 파일 하나 옮기자고 메신저를 거치는 일은 늘 번거롭습니다. HandySend는 네이티브 ArkUI와 Rust 전송 코어로 운영체제의 벽을 단숨에 허뭅니다.",
    ),
    "fr-FR": LocalizedCardMeta(
        eyebrow="PRODUCTIVITÉ · TRANSFERT ÉCLAIR",
        title="HandySend : moteur Rust natif combinant LocalSend v2 et Wi-Fi Direct",
        subtitle="ArkUI natif + cœur Rust via NAPI : dossiers, presse-papiers et Live Photos en LAN ou en transfert direct Bluetooth + Wi-Fi Direct sans réseau commun.",
        editorial_lead="Rien ne coupe l'élan comme devoir s'envoyer un fichier par messagerie entre un appareil HarmonyOS, un ordinateur et un autre téléphone. HandySend associe ArkUI et un moteur Rust pour faire circuler dossiers, textes et Live Photos sans friction.",
    ),
    "de-DE": LocalizedCardMeta(
        eyebrow="PRODUKTIVITÄT · SCHNELLTRANSFER",
        title="HandySend: Rust-Transferkern für LocalSend v2 und Direktübertragung",
        subtitle="Natives ArkUI + Rust-NAPI-Engine: Ordner, Zwischenablage und Live Photos per LAN oder über BLE + Wi-Fi Direct ganz ohne gemeinsames WLAN.",
        editorial_lead="Nichts bremst den Arbeitsfluss so schnell wie Umwege über Messenger oder Kabel zwischen HarmonyOS, Laptop und einem anderen Smartphone. HandySend kombiniert natives ArkUI mit einem Rust-Kern und reißt die Grenzen zwischen den Plattformen ein.",
    ),
    "es-ES": LocalizedCardMeta(
        eyebrow="PRODUCTIVIDAD · ENVÍO INSTANTÁNEO",
        title="HandySend: motor nativo en Rust con LocalSend v2 y transferencia directa",
        subtitle="ArkUI nativo + núcleo Rust por NAPI: envía carpetas, portapapeles y Live Photos por red local o Wi-Fi Direct sin compartir Wi-Fi.",
        editorial_lead="Nada corta tanto el ritmo de trabajo como reenviarse archivos entre un dispositivo HarmonyOS, el portátil y otro móvil. HandySend une ArkUI nativo con un núcleo en Rust para mover carpetas, textos y fotos en movimiento entre ecosistemas sin cables.",
    ),
    "es-419": LocalizedCardMeta(
        eyebrow="PRODUCTIVIDAD · TRANSFERENCIA RÁPIDA",
        title="HandySend: motor Rust nativo con LocalSend v2 y envío directo sin mismo Wi-Fi",
        subtitle="ArkUI nativo + núcleo Rust vía NAPI: comparte carpetas, portapapeles y fotos animadas por red local o Bluetooth + Wi-Fi Direct.",
        editorial_lead="Pasar archivos pesados o texto del portapapeles entre HarmonyOS, tu laptop y otro teléfono no debería requerir cables ni chats auxiliares. HandySend combina ArkUI y Rust para transferir entre sistemas en segundos.",
    ),
    "it-IT": LocalizedCardMeta(
        eyebrow="PRODUTTIVITÀ · TRASFERIMENTO RAPIDO",
        title="HandySend: motore nativo Rust con LocalSend v2 e trasferimento diretto",
        subtitle="ArkUI nativo + core Rust via NAPI: cartelle, appunti e Live Photo su LAN oppure via Bluetooth + Wi-Fi Direct senza stessa rete Wi-Fi.",
        editorial_lead="Nulla spezza il ritmo come rincorrere cavi o chat per spostare file fra HarmonyOS, computer e altri smartphone. HandySend unisce ArkUI nativo e un motore Rust per condividere cartelle, testi e foto animate oltre ogni barriera di sistema.",
    ),
    "nl-NL": LocalizedCardMeta(
        eyebrow="PRODUCTIVITEIT · DIRECT DELEN",
        title="HandySend: native Rust-kern met LocalSend v2 en directe overdracht",
        subtitle="Native ArkUI + Rust-NAPI-engine: verstuur mappen, klembordtekst en Live Photos via LAN of Bluetooth + Wi-Fi Direct zonder hetzelfde wifi-netwerk.",
        editorial_lead="Niets haalt je sneller uit je ritme dan bestanden heen en weer mailen tussen HarmonyOS, je laptop en een andere telefoon. HandySend koppelt native ArkUI aan een Rust-kern zodat delen tussen systemen direct en moeiteloos werkt.",
    ),
    "pt-PT": LocalizedCardMeta(
        eyebrow="PRODUTIVIDADE · PARTILHA RÁPIDA",
        title="HandySend: motor nativo em Rust com LocalSend v2 e envio direto",
        subtitle="ArkUI nativo + núcleo Rust via NAPI: transfira pastas, área de transferência e Live Photos por LAN ou Bluetooth + Wi-Fi Direct sem a mesma rede Wi-Fi.",
        editorial_lead="Nada quebra mais o ritmo de trabalho do que procurar cabos ou enviar ficheiros a si próprio entre HarmonyOS, computador e outros telemóveis. O HandySend combina ArkUI nativo e Rust para partilhar entre ecossistemas num instante.",
    ),
    "pt-BR": LocalizedCardMeta(
        eyebrow="PRODUTIVIDADE · ENVIO INSTANTÂNEO",
        title="HandySend: motor nativo em Rust com LocalSend v2 e envio direto entre marcas",
        subtitle="ArkUI nativo + núcleo Rust via NAPI: envie pastas, área de transferência e Live Photos por rede local ou Bluetooth + Wi-Fi Direct sem o mesmo Wi-Fi.",
        editorial_lead="Nada quebra tanto o foco quanto mandar arquivos para si mesmo no chat só para cruzar entre HarmonyOS, notebook e outro celular. O HandySend une ArkUI nativo e Rust para mover arquivos, textos e fotos vivas sem barreiras.",
    ),
    "ar": LocalizedCardMeta(
        eyebrow="أداة إنتاجية · نقل فوري",
        title="HandySend: نواة Rust أصلية تجمع LocalSend v2 والنقل المباشر بين العلامات",
        subtitle="واجهة ArkUI أصلية مع محرّك Rust عبر NAPI: انقل المجلدات والحافظة والصور الحية عبر الشبكة المحلية أو Wi-Fi Direct دون الحاجة لنفس شبكة Wi-Fi.",
        editorial_lead="لا شيء يقطع تركيز العمل مثل البحث عن كابلات أو إرسال الملفات لنفسك عبر المحادثات بين HarmonyOS والحاسوب وهواتف أخرى. يجمع HandySend بين ArkUI ونواة Rust ليهدم الحواجز بين الأنظمة بضغطة واحدة.",
    ),
    "id-ID": LocalizedCardMeta(
        eyebrow="PRODUKTIVITAS · KIRIM INSTAN",
        title="HandySend: Inti Rust Native untuk LocalSend v2 & Transfer Langsung Lintas Merek",
        subtitle="ArkUI native + inti Rust lewat NAPI: kirim folder, papan klip, dan Live Photo via LAN atau Bluetooth + Wi-Fi Direct tanpa harus satu Wi-Fi.",
        editorial_lead="Memindahkan berkas besar atau teks papan klip antara HarmonyOS, laptop, dan ponsel merek lain sering memotong alur kerja. HandySend memadukan ArkUI native dengan inti Rust agar transfer lintas ekosistem berjalan sekejap.",
    ),
    "vi-VN": LocalizedCardMeta(
        eyebrow="HIỆU SUẤT · TRUYỀN TỆP TỨC THÌ",
        title="HandySend: Lõi Rust bản địa kết hợp LocalSend v2 và truyền trực tiếp đa hãng",
        subtitle="ArkUI gốc nối lõi Rust qua NAPI: gửi thư mục, bảng nhớ tạm và ảnh động qua LAN hoặc Bluetooth + Wi-Fi Direct mà không cần chung Wi-Fi.",
        editorial_lead="Chẳng gì cắt ngang mạch làm việc khó chịu hơn việc phải tự gửi tệp qua ứng dụng chat giữa máy HarmonyOS, laptop và điện thoại khác. HandySend kết hợp ArkUI bản địa với lõi Rust để xóa bỏ rào cản giữa mọi hệ điều hành.",
    ),
    "th-TH": LocalizedCardMeta(
        eyebrow="แอปเพิ่มประสิทธิภาพ · ส่งไฟล์ข้ามเครื่อง",
        title="HandySend: เอนจิน Rust เนทีฟที่รวม LocalSend v2 และส่งตรงข้ามแบรนด์ในแอปเดียว",
        subtitle="ArkUI เนทีฟเชื่อมแกน Rust ผ่าน NAPI: ส่งโฟลเดอร์ คลิปบอร์ด และภาพเคลื่อนไหวผ่าน LAN หรือบลูทูธ + Wi-Fi Direct โดยไม่ต้องอยู่วง Wi-Fi เดียวกัน",
        editorial_lead="ไม่มีอะไรขัดจังหวะการทำงานได้มากเท่าการต้องส่งไฟล์เข้าแชตตัวเองเพื่อย้ายข้ามระหว่าง HarmonyOS คอมพิวเตอร์ และมือถือเครื่องอื่น HandySend ผสาน ArkUI เนทีฟเข้ากับแกน Rust เพื่อทลายกำแพงข้ามระบบอย่างหมดจด",
    ),
    "ms-MY": LocalizedCardMeta(
        eyebrow="PRODUKTIVITI · PINDAH PANTAS",
        title="HandySend: Teras Rust Natif untuk LocalSend v2 & Pemindahan Terus Rentas Jenama",
        subtitle="ArkUI natif + enjin Rust melalui NAPI: hantar folder, papan keratan dan foto bergerak melalui LAN atau Bluetooth + Wi-Fi Direct tanpa Wi-Fi sama.",
        editorial_lead="Tiada apa yang lebih mengganggu aliran kerja selain terpaksa menghantar fail kepada diri sendiri antara HarmonyOS, komputer riba dan telefon lain. HandySend menggabungkan ArkUI natif dengan teras Rust agar perkongsian rentas sistem sentiasa lancar.",
    ),
    "fil-PH": LocalizedCardMeta(
        eyebrow="PRODUKTIBIDAD · MABILIS NA PAGLIPAT",
        title="HandySend: Rust-Powered LocalSend v2 at Direktang Pagpasa sa Ibang Brand",
        subtitle="Native ArkUI + Rust NAPI core: magpasa ng folder, clipboard, at Live Photo sa LAN o Bluetooth + Wi-Fi Direct kahit walang iisang Wi-Fi.",
        editorial_lead="Nakakasira ng momentum ang paulit-ulit na pag-upload sa chat para lang maglipat ng file sa pagitan ng HarmonyOS, laptop, at ibang phone. Pinagsama ng HandySend ang native ArkUI at Rust engine para tuloy-tuloy ang palitan ng file.",
    ),
    "sw": LocalizedCardMeta(
        eyebrow="TIJA · UHAMISHO WA HARAKA",
        title="HandySend: Kiini Asili cha Rust cha LocalSend v2 na Uhamisho wa Moja kwa Moja",
        subtitle="ArkUI asili + injini ya Rust kupitia NAPI: tuma folda, ubao wa kunakili na picha hai kupitia LAN au Bluetooth + Wi-Fi Direct bila Wi-Fi moja.",
        editorial_lead="Hakuna kinachokata mtiririko wa kazi kama kutafuta nyaya ili kuhamisha faili kati ya HarmonyOS, kompyuta na simu nyingine. HandySend inaunganisha ArkUI asili na Rust ili kushiriki faili kati ya mifumo yote kwa sekunde.",
    ),
    "ru-RU": LocalizedCardMeta(
        eyebrow="ПРОДУКТИВНОСТЬ · БЫСТРЫЙ ОБМЕН",
        title="HandySend: нативное ядро Rust с поддержкой LocalSend v2 и прямой передачи",
        subtitle="Нативный ArkUI + движок Rust через NAPI: папки, буфер обмена и живые фото по локальной сети или через Bluetooth + Wi-Fi Direct без общего Wi-Fi.",
        editorial_lead="Ничто так не сбивает рабочий ритм, как пересылка файлов самому себе между HarmonyOS, ноутбуком и другим смартфоном. HandySend объединяет нативный ArkUI и транспортное ядро на Rust, стирая границы между экосистемами.",
    ),
    "pl-PL": LocalizedCardMeta(
        eyebrow="PRODUKTYWNOŚĆ · SZYBKI TRANSFER",
        title="HandySend: natywny silnik Rust łączący LocalSend v2 i bezpośredni transfer",
        subtitle="Natywny ArkUI + rdzeń Rust przez NAPI: przesyłaj foldery, schowek i Live Photos w sieci LAN lub przez Bluetooth + Wi-Fi Direct bez wspólnego Wi-Fi.",
        editorial_lead="Nic tak nie wybija z rytmu jak wysyłanie sobie plików przez komunikator między HarmonyOS, laptopem a innym smartfonem. HandySend łączy natywny ArkUI z silnikiem Rust, znosząc bariery między systemami operacyjnymi.",
    ),
    "tr-TR": LocalizedCardMeta(
        eyebrow="VERİMLİLİK · ANINDA AKTARIM",
        title="HandySend: LocalSend v2 ve Markalar Arası Doğrudan Aktarım için Rust Çekirdeği",
        subtitle="Yerel ArkUI + NAPI üzerinden Rust motoru: aynı Wi-Fi gerekmeden LAN veya Bluetooth + Wi-Fi Direct ile klasör, pano ve canlı fotoğraf aktarımı.",
        editorial_lead="HarmonyOS cihazınız, bilgisayarınız ve başka bir telefon arasında dosya taşımak için kablolarla veya sohbet uygulamalarıyla uğraşmak odağı bozar. HandySend, yerel ArkUI ile Rust çekirdeğini birleştirerek platformlar arası duvarı kaldırır.",
    ),
}

# ==============================================================================
# 2. HANDYSEND (`handysend`, Card 15) — Story Bundles (24 Locales)
# ==============================================================================

HANDYSEND_STORY_I18N: dict[str, LocalizedStoryBundle] = {
    "zh-Hans": LocalizedStoryBundle(
        paragraphs=(
            "HandySend（便捷快传）没有停留在简单的跨平台壳子，而是用纯血鸿蒙 ArkUI（ArkTS）搭配 HarmonyOS NAPI 桥接自研 Rust 传输核心库（libhandysend_core.so），把速度、稳定性与全形态响应式体验一并握在手里。无论是手机、平板还是鸿蒙 2in1 电脑，打开即自动发现同一局域网下的 Windows、macOS、Linux、iOS 与 Android LocalSend 客户端，完整保留相对路径目录树，一键发送整批文件与文件夹。",
            "更让人拍案叫绝的是它同时原生实现了互传联盟（MTA）协议：哪怕户外没有路由器、双方不在同一个 Wi-Fi 下，也能通过低功耗蓝牙（BLE）自动发现荣耀、小米、OPPO、vivo 等设备，随即拉起 Wi-Fi Direct 直连完成 WebSocket 协商与 HTTPS/ZIP 传输；遇到没装客户端的临时电脑，扫一下内置网页传输二维码就能直接下载或反向上传文件与文本。",
            "那些真正决定日常顺手度的细节它同样考虑周全：发送图库里的动态照片（Live Photo）时，会根据对端品牌智能转换为 Google Motion Photo、鸿蒙 OpenHarmony、OPPO O-Live 或 vivo 单文件格式；剪贴板文本可通过系统安全控件一键读取发送，还支持「发送原图」保留 HEIC、HTTPS 加密传输、可选 SHA-256 完整性校验与常用设备收藏。",
        ),
        features=(
            ("ArkUI 原生 + Rust NAPI 传输内核", "纯原生界面通过 HarmonyOS NAPI 直连 libhandysend_core.so，支持整目录结构传输、批量取消与三端深浅色自适应。"),
            ("LocalSend v2 + 互传联盟 MTA 双协议", "局域网无缝互通全平台 LocalSend，更可借 BLE 发现 + Wi-Fi Direct 免同 Wi-Fi 直连荣耀、小米、OPPO、vivo 等品牌手机。"),
            ("动态照片跨品牌转码与剪贴板快传", "按对端自动转换 Live Photo 格式并可选保留 HEIC 原图；通过系统安全控件一键互传剪贴板与长文本，还支持浏览器二维码传/收。"),
            ("HTTPS 加密与 SHA-256 校验守护", "全程 HTTPS 加密并支持指纹图标化身份核验、可选 SHA-256 哈希校验、接收历史管理与收藏常用设备极速发送。"),
        ),
        wide_caption="HandySend 在大屏与桌面端清晰呈现发现设备、目录传输进度与常用设备列表",
        duo_caption="手机端一键互传动态照片、安全控件读取剪贴板与网页二维码直传",
        whisper="当文件与剪贴板能在所有手边设备间自然滑过，多平台混用就不再是负担。",
    ),
    "zh-Hant": LocalizedStoryBundle(
        paragraphs=(
            "HandySend（便捷快傳）沒有停留在簡單的跨平台殼子，而是用純血鴻蒙 ArkUI（ArkTS）搭配 HarmonyOS NAPI 橋接自研 Rust 傳輸核心庫（libhandysend_core.so），把速度、穩定性與全形態響應式體驗一併握在手裡。無論是手機、平板還是鴻蒙 2in1 電腦，開啟即自動發現同一區域網路下的 Windows、macOS、Linux、iOS 與 Android LocalSend 用戶端，完整保留相對路徑目錄樹，一鍵傳送整批檔案與資料夾。",
            "更讓人拍案叫絕的是它同時原生實作了互傳聯盟（MTA）協議：哪怕戶外沒有路由器、雙方不在同一個 Wi-Fi 下，也能透過低功耗藍牙（BLE）自動發現榮耀、小米、OPPO、vivo 等裝置，隨即拉起 Wi-Fi Direct 直連完成 WebSocket 協商與 HTTPS/ZIP 傳輸；遇到沒裝用戶端的臨時電腦，掃一下內建網頁傳輸二維碼就能直接下載或反向 上傳檔案與文字。",
            "那些真正決定日常順手度的細節它同樣考慮周全：傳送圖庫裡的動態照片（Live Photo）時，會根據對端品牌智慧轉換為 Google Motion Photo、鴻蒙 OpenHarmony、OPPO O-Live 或 vivo 單檔案格式；剪貼簿文字可透過系統安全控制項一鍵讀取傳送，還支援「傳送原圖」保留 HEIC、HTTPS 加密傳輸、可選 SHA-256 完整性校驗與常用裝置收藏。",
        ),
        features=(
            ("ArkUI 原生 + Rust NAPI 傳輸核心", "純原生介面透過 HarmonyOS NAPI 直連 libhandysend_core.so，支援整目錄結構傳輸、批次取消與三端深淺色自適應。"),
            ("LocalSend v2 + 互傳聯盟 MTA 雙協議", "區域網路無縫互通全平台 LocalSend，更可藉 BLE 發現 + Wi-Fi Direct 免同 Wi-Fi 直連榮耀、小米、OPPO、vivo 等品牌手機。"),
            ("動態照片跨品牌轉碼與剪貼簿快傳", "按對端自動轉換 Live Photo 格式並可選保留 HEIC 原圖；透過系統安全控制項一鍵互傳剪貼簿與長文字，還支援瀏覽器二維碼傳／收。"),
            ("HTTPS 加密與 SHA-256 校驗守護", "全程 HTTPS 加密並支援指紋圖示化身分核驗、可選 SHA-256 雜湊校驗、接收歷史管理與收藏常用裝置極速傳送。"),
        ),
        wide_caption="HandySend 在大螢幕與桌面端清晰呈現發現裝置、目錄傳輸進度與常用裝置清單",
        duo_caption="手機端一鍵互傳動態照片、安全控制項讀取剪貼簿與網頁二維碼直傳",
        whisper="當檔案與剪貼簿能在所有手邊裝置間自然滑過，多平台混用就不再是負擔。",
    ),
    "en-US": LocalizedStoryBundle(
        paragraphs=(
            "HandySend goes far beyond a basic cross-platform wrapper. Built with pure HarmonyOS ArkUI bridged through NAPI to a native Rust transport core (libhandysend_core.so), it adapts cleanly across phones, tablets, and 2-in-1 PCs. On local networks, it implements LocalSend v2 so you can discover Windows, macOS, Linux, iOS, and Android devices automatically and send batches of files or entire nested folder trees without losing directory structure.",
            "What makes HandySend truly standout is native Mutual Transfer Alliance (MTA) support alongside LocalSend. Even outdoors with no shared Wi-Fi router, it discovers compatible Honor, Xiaomi, OPPO, and vivo phones over Bluetooth Low Energy and opens a high-speed Wi-Fi Direct link with WebSocket negotiation and HTTPS/ZIP transfer. For any computer without an app installed, its built-in Web Transfer creates a QR link for instant browser downloads and uploads.",
            "Everyday craftsmanship shows up in the subtleties too: Live Photos picked from the gallery convert intelligently to match the receiving brand (Google Motion Photo, HarmonyOS, OPPO O-Live, or vivo single-file), clipboard text sends directly via system security controls, and optional original-HEIC mode pairs with HTTPS encryption, visual fingerprint identity checks, and SHA-256 integrity verification.",
        ),
        features=(
            ("Native ArkUI + Rust NAPI Core", "Calls libhandysend_core.so natively via HarmonyOS NAPI for fast, cancellable folder-tree transfers across phone, tablet, and 2-in-1."),
            ("LocalSend v2 + MTA Wi-Fi Direct", "Interoperates over LAN with LocalSend on every desktop and mobile OS, plus BLE + Wi-Fi Direct peer transfer with MTA devices without shared Wi-Fi."),
            ("Smart Live Photo, Clipboard & Web QR", "Converts Live Photos per target brand, preserves original HEIC on demand, sends clipboard text safely, and supports browser QR download/upload."),
            ("HTTPS Encryption & SHA-256 Integrity", "End-to-end HTTPS encryption with visual fingerprint verification, optional SHA-256 checksums, receive history, and pinned favorite devices."),
        ),
        wide_caption="HandySend on HarmonyOS tablets and 2-in-1s: discovered LAN peers, folder queues, and favorites",
        duo_caption="Instant Live Photo sharing, secure clipboard send, and QR web transfer on mobile",
        whisper="When files and clipboards glide across every OS on your desk, switching devices stops feeling like friction.",
    ),
    "en-GB": LocalizedStoryBundle(
        paragraphs=(
            "HandySend is engineered natively for HarmonyOS from the ground up, pairing ArkUI with a Rust transport core (libhandysend_core.so) linked via HarmonyOS NAPI. Across phone, tablet, and 2-in-1 layouts, its LocalSend v2 engine automatically discovers Windows, macOS, Linux, iOS, and Android peers on your LAN, sending full folder hierarchies and batch selections cleanly.",
            "Equally impressive is its native Mutual Transfer Alliance (MTA) protocol: without needing a shared Wi-Fi network, HandySend pairs via Bluetooth Low Energy and spins up a Wi-Fi Direct channel to exchange files, text, and Live Photos directly with compatible Honor, Xiaomi, OPPO, and vivo handsets. When sharing with a guest machine, built-in Web Transfer serves a QR link for browser downloads and uploads.",
            "Thoughtful touches elevate daily use—Live Photos adapt automatically to the recipient's ecosystem format, clipboard text can be dispatched through HarmonyOS security controls, and original-quality HEIC transfers sit alongside HTTPS encryption, visual fingerprint checks, and optional SHA-256 checksums.",
        ),
        features=(
            ("Native ArkUI & Rust NAPI Engine", "Bridges directly to libhandysend_core.so for responsive, cancellable file and directory transfers across phone, tablet, and 2-in-1."),
            ("Dual Protocol: LocalSend v2 & MTA", "Works over LAN with all LocalSend clients and establishes direct BLE + Wi-Fi Direct transfers with MTA phones without shared Wi-Fi."),
            ("Live Photo Conversion & Web QR", "Translates Live Photos to match target brands, preserves HEIC originals, transfers clipboard text safely, and supports QR browser sharing."),
            ("Verified HTTPS & SHA-256 Security", "Protected by HTTPS encryption, visual fingerprint authentication, optional SHA-256 verification, transfer history, and favourite devices."),
        ),
        wide_caption="HandySend across larger HarmonyOS displays: clean peer discovery and batch folder transfers",
        duo_caption="Mobile Live Photo conversion, clipboard dispatch, and browser QR transfer",
        whisper="When files and clipboards glide effortlessly across every system you own, multi-device work truly clicks.",
    ),
    "ja-JP": LocalizedStoryBundle(
        paragraphs=(
            "HandySend は単なる移植アプリではなく、純粋な HarmonyOS ArkUI（ArkTS）から NAPI 経由で Rust 製ネイティブ転送コア（libhandysend_core.so）を呼び出す本格設計です。スマホ・タブレット・2in1 に自然に適応し、LocalSend v2 によって同一 LAN 上の Windows・macOS・Linux・iOS・Android 端末を自動検出し、相対パス構造を保ったままフォルダ丸ごと高速送信できます。",
            "さらに際立つのが相互転送アライアンス（MTA）へのネイティブ対応です。外出先など同一 Wi-Fi がない環境でも、BLE 検出と Wi-Fi Direct 直結によって対応する Honor・Xiaomi・OPPO・vivo 端末とファイルやテキストを直接やり取り可能。アプリ未導入の PC 相手でも、QR コードによる Web 転送からブラウザで即座に送受信できます。",
            "日常の使い勝手も抜かりありません。ライブ写真は送信先ブランドに合わせて Google Motion Photo や HarmonyOS 形式へ自動変換し、HEIC 原画送信やシステム安全コントロール経由のクリップボード送信にも対応。HTTPS 暗号化、指紋アイコン認証、オプションの SHA-256 整合性検証まで備えています。",
        ),
        features=(
            ("ArkUI ネイティブ × Rust NAPI コア", "libhandysend_core.so を直接駆動し、フォルダ階層保持の一括送信や途中キャンセルを3形態で軽快に処理します。"),
            ("LocalSend v2 ＋ MTA デュアル対応", "全 OS の LocalSend と LAN 連携できるほか、同一 Wi-Fi 不要の BLE + Wi-Fi Direct で MTA 対応端末と直接送受信できます。"),
            ("ライブ写真変換・クリップボード・Web QR", "相手機種に応じたライブ写真変換や HEIC 原画送信、クリップボード送信、ブラウザ向け QR ダウンロード／アップロードに対応。"),
            ("HTTPS 暗号化と SHA-256 検証", "HTTPS 暗号化通信に加え、視覚的フィンガープリント確認、SHA-256 ハッシュ検証、受信履歴、お気に入り端末機能を搭載。"),
        ),
        wide_caption="大画面 HarmonyOS での HandySend：LAN 端末一覧とフォルダ転送状況をひと目で把握",
        duo_caption="モバイルからのライブ写真変換、クリップボード送信、QR Web 転送",
        whisper="手元のあらゆる端末の間をファイルが滑らかに行き来すれば、OS の違いはもう気になりません。",
    ),
    "ko-KR": LocalizedStoryBundle(
        paragraphs=(
            "HandySend는 순수 HarmonyOS ArkUI(ArkTS)와 HarmonyOS NAPI로 연결된 Rust 네이티브 전송 엔진(libhandysend_core.so)을 결합해 속도, 안정성, 폼팩터 대응을 모두 챙겼습니다. 폰·태블릿·2in1에서 LocalSend v2 프로토콜로 같은 네트워크의 Windows, macOS, Linux, iOS, Android 기기를 자동 탐색해 폴더 트리 구조 그대로 일괄 전송합니다.",
            "더 인상적인 점은 상호 전송 연합(MTA) 프로토콜의 네이티브 구현입니다. 공용 Wi-Fi가 없는 환경에서도 BLE 탐색 후 Wi-Fi Direct로 직접 연결해 Honor, Xiaomi, OPPO, vivo 등 호환 기기와 파일·텍스트·라이브 포토를 주고받을 수 있습니다. 앱이 없는 임시 PC에는 QR 코드 기반 웹 전송으로 브라우저에서 곧바로 내려받거나 업로드할 수 있습니다.",
            "실사용 디테일도 탄탄합니다. 갤러리의 라이브 포토는 수신 기기 브랜드에 맞춰 Google Motion Photo, HarmonyOS, OPPO O-Live, vivo 형식으로 지능 변환하며, 원본 HEIC 유지, 보안 컨트롤을 통한 클립보드 전송, HTTPS 암호화, 시각적 지문 확인, 선택형 SHA-256 무결성 검증까지 갖췄습니다.",
        ),
        features=(
            ("네이티브 ArkUI + Rust NAPI 코어", "libhandysend_core.so를 네이티브 호출해 폴더 트리 전송, 일괄 선택, 단계별 취소와 3단 반응형 다크 모드를 매끄럽게 지원합니다."),
            ("LocalSend v2 + MTA 듀얼 프로토콜", "모든 OS의 LocalSend와 LAN 연동은 물론, 같은 Wi-Fi 없이 BLE + Wi-Fi Direct로 MTA 지원 기기와 직접 전송합니다."),
            ("라이브 포토 변환 · 클립보드 · 웹 QR", "기기별 라이브 포토 포맷 변환, HEIC 원본 전송, 안전한 클립보드 텍스트 전송, 브라우저용 QR 송수신을 제공합니다."),
            ("HTTPS 암호화 & SHA-256 무결성 검증", "HTTPS 암호화와 아이콘 지문 인증, 선택적 SHA-256 체크섬, 수신 기록 관리, 즐겨찾기 기기 빠른 전송을 지원합니다."),
        ),
        wide_caption="태블릿·2in1 화면의 HandySend: 주변 기기 탐색과 폴더 전송 현황을 한눈에 확인",
        duo_caption="모바일 라이브 포토 스마트 변환, 클립보드 전송, 브라우저 QR 공유",
        whisper="책상 위 모든 기기 사이로 파일과 텍스트가 자연스럽게 흐를 때 멀티 디바이스가 비로소 완성됩니다.",
    ),
    "fr-FR": LocalizedStoryBundle(
        paragraphs=(
            "HandySend va bien au-delà d'un simple utilitaire multiplateforme. Son interface 100 % ArkUI dialogue via HarmonyOS NAPI avec un cœur de transfert écrit en Rust (libhandysend_core.so), garantissant vitesse et fiabilité sur téléphone, tablette et 2-en-1. Grâce à LocalSend v2, il détecte automatiquement vos appareils Windows, macOS, Linux, iOS et Android sur le réseau local pour envoyer des fichiers et des arborescences complètes de dossiers.",
            "Sa grande force réside dans la prise en charge native du protocole Mutual Transfer Alliance (MTA) : même sans réseau Wi-Fi partagé, la découverte Bluetooth Low Energy lance une liaison Wi-Fi Direct sécurisée vers les smartphones compatibles Honor, Xiaomi, OPPO et vivo. Et face à un ordinateur sans application installée, le mode Web génère un QR code permettant de télécharger ou d'envoyer des fichiers depuis n'importe quel navigateur.",
            "Les finitions facilitent chaque échange : les Live Photos sont converties intelligemment selon la marque destinataire, le presse-papiers s'envoie via les contrôles sécurisés du système, et l'option d'envoi original HEIC s'accompagne du chiffrement HTTPS, de la vérification visuelle par empreinte et du contrôle SHA-256 en option.",
        ),
        features=(
            ("ArkUI natif + moteur Rust NAPI", "S'appuie sur libhandysend_core.so pour transférer des dossiers complets avec annulation instantanée sur mobile, tablette et 2-en-1."),
            ("Double protocole LocalSend v2 et MTA", "Compatible sur LAN avec tous les clients LocalSend, plus transfert direct BLE + Wi-Fi Direct sans Wi-Fi commun vers les appareils MTA."),
            ("Live Photos adaptatives, presse-papiers & Web QR", "Conversion par marque des Live Photos, option HEIC d'origine, partage sécurisé du presse-papiers et échange par QR code via navigateur."),
            ("Chiffrement HTTPS & contrôle SHA-256", "Transport HTTPS chiffré, authentification par empreinte visuelle, vérification SHA-256 optionnelle, historique et appareils favoris."),
        ),
        wide_caption="HandySend sur grand écran HarmonyOS : appareils détectés, dossiers en cours et favoris",
        duo_caption="Partage de Live Photos, envoi du presse-papiers et transfert Web par QR code sur mobile",
        whisper="Quand fichiers et textes circulent librement entre tous vos appareils, la frontière entre les systèmes disparaît.",
    ),
    "de-DE": LocalizedStoryBundle(
        paragraphs=(
            "HandySend setzt statt auf eine träge Web-Hülle auf natives HarmonyOS ArkUI, das per NAPI einen in Rust geschriebenen Transferkern (libhandysend_core.so) ansteuert. Auf Smartphone, Tablet und 2-in-1 findet es über LocalSend v2 automatisch Windows-, macOS-, Linux-, iOS- und Android-Geräte im lokalen Netzwerk und überträgt ganze Ordnerstrukturen verlustfrei samt relativen Pfaden.",
            "Besonders stark ist die zusätzliche native Unterstützung des Mutual-Transfer-Alliance-Protokolls (MTA): Selbst unterwegs ohne gemeinsames WLAN erkennen sich kompatible Honor-, Xiaomi-, OPPO- und vivo-Geräte über Bluetooth Low Energy und bauen eine schnelle Wi-Fi-Direct-Verbindung mit HTTPS/ZIP-Übertragung auf. Für Rechner ohne installierte App stellt der Web-Transfer sofort einen QR-Link für Browser-Downloads und -Uploads bereit.",
            "Auch die Details überzeugen im Alltag: Live Photos werden markenspezifisch passend konvertiert, Zwischenablage-Texte sicher über System-Kontrollen verschickt und Original-HEIC-Dateien auf Wunsch unverändert bewahrt – abgesichert durch HTTPS, visuelle Fingerabdruck-Prüfung und optionale SHA-256-Prüfsummen.",
        ),
        features=(
            ("Natives ArkUI + Rust-NAPI-Kern", "Nutzt libhandysend_core.so direkt für schnelle, jederzeit abbrechbare Datei- und Ordnertransfers auf Smartphone, Tablet und 2-in-1."),
            ("LocalSend v2 + MTA über Wi-Fi Direct", "Volle LAN-Kompatibilität mit LocalSend auf allen Plattformen sowie direktes BLE + Wi-Fi Direct mit MTA-Geräten ohne gemeinsames WLAN."),
            ("Smarte Live Photos, Zwischenablage & Web-QR", "Konvertiert Live Photos passend zum Zielgerät, bewahrt HEIC-Originale, sendet Zwischenablagen sicher und teilt per Browser-QR."),
            ("HTTPS-Verschlüsselung & SHA-256-Prüfung", "HTTPS-Transport, grafische Fingerabdruck-Verifikation, optionale SHA-256-Integritätsprüfung, Empfangshistorie und Geräte-Favoriten."),
        ),
        wide_caption="HandySend auf Tablet und 2-in-1: erkannte Geräte, Ordner-Warteschlange und Favoriten",
        duo_caption="Live-Photo-Konvertierung, Zwischenablage-Versand und Browser-QR-Transfer auf dem Smartphone",
        whisper="Wenn Dateien und Zwischenablagen mühelos über Systemgrenzen gleiten, arbeitet jeder Gerätepark wie aus einem Guss.",
    ),
    "es-ES": LocalizedStoryBundle(
        paragraphs=(
            "HandySend apuesta por una arquitectura nativa de primer nivel: interfaz ArkUI en ArkTS conectada mediante HarmonyOS NAPI a un núcleo de transferencia escrito en Rust (libhandysend_core.so). En móvil, tablet y 2-en-1 descubre al instante equipos Windows, macOS, Linux, iOS y Android compatibles con LocalSend v2 para enviar lotes de archivos y carpetas enteras respetando su estructura.",
            "Lo que lo distingue de cualquier otra app es sumar de forma nativa el protocolo Mutual Transfer Alliance (MTA): incluso sin compartir red Wi-Fi, detecta dispositivos Honor, Xiaomi, OPPO y vivo por Bluetooth Low Energy y establece un enlace Wi-Fi Direct de alta velocidad. Y para cualquier ordenador sin aplicación instalada, la transferencia web genera un código QR para descargar o subir desde el navegador.",
            "Los detalles redondean la experiencia: convierte Live Photos según la marca receptora, envía el portapapeles mediante controles seguros del sistema, permite conservar originales HEIC y protege cada envío con cifrado HTTPS, verificación visual de huella y suma SHA-256 opcional.",
        ),
        features=(
            ("ArkUI nativo + núcleo Rust NAPI", "Invoca libhandysend_core.so de forma nativa para transferencias rápidas y cancelables de archivos y carpetas en los tres formatos."),
            ("Doble protocolo LocalSend v2 y MTA", "Conecta por red local con todos los clientes LocalSend y transfiere por BLE + Wi-Fi Direct con dispositivos MTA sin compartir Wi-Fi."),
            ("Live Photos inteligentes, portapapeles y Web QR", "Adapta Live Photos al fabricante destino, conserva HEIC originales, envía texto del portapapeles y habilita envío/descarga por navegador."),
            ("Cifrado HTTPS y verificación SHA-256", "Transporte cifrado HTTPS, comprobación visual por huella, checksum SHA-256 opcional, historial de recepción y dispositivos favoritos."),
        ),
        wide_caption="HandySend en pantallas grandes HarmonyOS: dispositivos cercanos, cola de carpetas y favoritos",
        duo_caption="Conversión inteligente de Live Photos, envío de portapapeles y transferencia web por QR",
        whisper="Cuando archivos y portapapeles cruzan entre sistemas sin esfuerzo, trabajar con varios dispositivos deja de ser una carga.",
    ),
    "es-419": LocalizedStoryBundle(
        paragraphs=(
            "HandySend combina una interfaz 100 % nativa en HarmonyOS ArkUI con un motor de transferencia escrito en Rust (libhandysend_core.so) conectado por NAPI. Adaptado a celular, tablet y 2-en-1, implementa LocalSend v2 para descubrir equipos Windows, macOS, Linux, iOS y Android en tu red local y mover lotes de archivos o carpetas completas manteniendo cada subdirectorio intacto.",
            "Su gran diferencial es sumar compatibilidad nativa con el protocolo Mutual Transfer Alliance (MTA): aunque no compartan el mismo Wi-Fi, descubre teléfonos Honor, Xiaomi, OPPO y vivo vía Bluetooth Low Energy y abre un canal Wi-Fi Direct veloz con HTTPS/ZIP. Si la otra computadora no tiene ninguna app instalada, el modo web crea un código QR para bajar o subir archivos directo en el navegador.",
            "El cuidado en los detalles se nota al instante: convierte Live Photos según la marca que recibe, envía texto del portapapeles con controles seguros del sistema, ofrece envío de originales HEIC y resguarda todo con HTTPS, huella visual de identidad y validación SHA-256 opcional.",
        ),
        features=(
            ("ArkUI nativo + motor Rust NAPI", "Ejecuta libhandysend_core.so para envíos veloces y cancelables de archivos y carpetas en celular, tablet y 2-en-1."),
            ("LocalSend v2 + MTA sin mismo Wi-Fi", "Compatible por LAN con cualquier cliente LocalSend y transferencia directa BLE + Wi-Fi Direct con equipos MTA sin router común."),
            ("Live Photos, portapapeles y QR web", "Convierte fotos animadas por fabricante, conserva HEIC originales, comparte el portapapeles y habilita descargas o cargas por navegador."),
            ("Seguridad HTTPS y chequeo SHA-256", "Cifrado HTTPS completo, identidad visual por huella, verificación SHA-256 opcional, historial y lista de dispositivos favoritos."),
        ),
        wide_caption="HandySend en tablet y 2-en-1 HarmonyOS: radar de equipos locales y envío de carpetas",
        duo_caption="Conversión de Live Photos, envío rápido del portapapeles y transferencia QR en el navegador",
        whisper="Cuando los archivos fluyen entre todos tus equipos sin fricción, mezclar plataformas deja de ser un obstáculo.",
    ),
    "it-IT": LocalizedStoryBundle(
        paragraphs=(
            "HandySend unisce un'interfaccia HarmonyOS ArkUI pura a un motore di trasferimento scritto in Rust (libhandysend_core.so) collegato via NAPI. Su telefono, tablet e 2-in-1 implementa LocalSend v2 per rilevare automaticamente dispositivi Windows, macOS, Linux, iOS e Android sulla rete locale e trasferire interi alberi di cartelle mantenendo i percorsi relativi.",
            "A renderlo davvero unico è il supporto nativo al protocollo Mutual Transfer Alliance (MTA): anche senza una rete Wi-Fi condivisa, individua dispositivi compatibili Honor, Xiaomi, OPPO e vivo tramite Bluetooth Low Energy e attiva un collegamento diretto Wi-Fi Direct con scambio HTTPS/ZIP. Per i computer privi di client, la modalità Web genera un codice QR per scaricare o caricare file dal browser.",
            "La cura quotidiana si nota ovunque: le Live Photo vengono convertite in base al marchio ricevente, gli appunti partono tramite controlli sicuri di sistema, gli originali HEIC possono essere preservati e ogni trasferimento beneficia di cifratura HTTPS, verifica visiva dell'impronta e checksum SHA-256 opzionale.",
        ),
        features=(
            ("ArkUI nativo + core Rust NAPI", "Collega direttamente libhandysend_core.so per invii rapidi e annullabili di file e cartelle su telefono, tablet e 2-in-1."),
            ("Doppio protocollo LocalSend v2 e MTA", "Dialoga via LAN con ogni client LocalSend e collega direttamente dispositivi MTA via BLE + Wi-Fi Direct senza Wi-Fi comune."),
            ("Live Photo smart, appunti e Web QR", "Adatta le Live Photo al destinatario, preserva gli originali HEIC, invia appunti in sicurezza e offre trasferimento via QR nel browser."),
            ("Crittografia HTTPS e verifica SHA-256", "Trasporto HTTPS, identità visiva a impronta, controllo opzionale SHA-256, cronologia ricezioni e dispositivi preferiti."),
        ),
        wide_caption="HandySend su schermi ampi HarmonyOS: dispositivi rilevati, code di cartelle e preferiti",
        duo_caption="Condivisione Live Photo, invio rapido degli appunti e trasferimento web con QR",
        whisper="Quando file e appunti scorrono senza ostacoli tra ogni dispositivo sulla scrivania, la produttività accelera davvero.",
    ),
    "nl-NL": LocalizedStoryBundle(
        paragraphs=(
            "HandySend combineert pure HarmonyOS ArkUI met een native Rust-overdrachtskern (libhandysend_core.so) via HarmonyOS NAPI. Op telefoon, tablet en 2-in-1 ondersteunt de app LocalSend v2, zodat je Windows-, macOS-, Linux-, iOS- en Android-apparaten op hetzelfde netwerk automatisch ziet en volledige mapstructuren in één keer verstuurt.",
            "Wat HandySend uniek maakt is de ingebouwde ondersteuning voor het Mutual Transfer Alliance-protocol (MTA): zelfs zonder gezamenlijke wifi-router vindt de app compatibele Honor-, Xiaomi-, OPPO- en vivo-toestellen via Bluetooth Low Energy en zet direct een snelle Wi-Fi Direct-verbinding op. Voor computers zonder geïnstalleerde app maakt Web Transfer meteen een QR-link voor downloaden en uploaden via de browser.",
            "Ook de details kloppen: Live Photos worden automatisch omgezet naar het formaat van het ontvangende merk, klembordtekst verstuur je veilig via systeemcontroles, originele HEIC-foto's blijven desgewenst behouden en alles loopt over HTTPS met visuele vingerafdrukcontrole en optionele SHA-256-verificatie.",
        ),
        features=(
            ("Native ArkUI + Rust-NAPI-kern", "Stuurt libhandysend_core.so rechtstreeks aan voor snelle, annuleerbare map- en bestandsoverdrachten op telefoon, tablet en 2-in-1."),
            ("LocalSend v2 + MTA Wi-Fi Direct", "Werkt via LAN met elke LocalSend-client en verbindt zonder gezamenlijke wifi via BLE + Wi-Fi Direct met MTA-telefoons."),
            ("Live Photos, klembord & Web-QR", "Converteert Live Photos per merk, behoudt originele HEIC-bestanden, deelt klembordtekst veilig en ondersteunt browser-QR."),
            ("HTTPS-versleuteling & SHA-256-controle", "Beveiligd met HTTPS, visuele vingerafdrukherkenning, optionele SHA-256-checksums, ontvangstgeschiedenis en favoriete apparaten."),
        ),
        wide_caption="HandySend op grotere HarmonyOS-schermen: ontdekte apparaten, mapoverdracht en favorieten",
        duo_caption="Live Photo-conversie, veilig klembord delen en QR-weboverdracht op mobiel",
        whisper="Zodra bestanden en tekst vanzelf tussen al je apparaten bewegen, merk je de grenzen tussen systemen niet meer.",
    ),
    "pt-PT": LocalizedStoryBundle(
        paragraphs=(
            "O HandySend junta uma interface ArkUI puramente nativa de HarmonyOS a um motor de transferência em Rust (libhandysend_core.so) ligado por NAPI. Adaptado a telemóvel, tablet e 2-em-1, implementa LocalSend v2 para detetar automaticamente equipamentos Windows, macOS, Linux, iOS e Android na rede local e transferir pastas completas preservando toda a estrutura de diretórios.",
            "O grande destaque é a integração nativa do protocolo Mutual Transfer Alliance (MTA): mesmo sem uma rede Wi-Fi comum, localiza telemóveis compatíveis Honor, Xiaomi, OPPO e vivo por Bluetooth Low Energy e abre uma ligação direta Wi-Fi Direct com transferência HTTPS/ZIP. Para computadores sem cliente instalado, a partilha Web gera um código QR para transferir ou carregar pelo navegador.",
            "Cada detalhe foi afinado para o uso real: as Live Photos são convertidas conforme a marca de destino, o texto da área de transferência segue por controlos seguros do sistema, a opção de originais HEIC mantém a qualidade máxima e o envio é protegido por HTTPS, impressão digital visual e verificação SHA-256 opcional.",
        ),
        features=(
            ("ArkUI nativo + motor Rust NAPI", "Liga-se nativamente a libhandysend_core.so para transferências rápidas e canceláveis de ficheiros e pastas nos três formatos."),
            ("LocalSend v2 + MTA sem Wi-Fi comum", "Interopera em rede local com todos os clientes LocalSend e transfere diretamente via BLE + Wi-Fi Direct com dispositivos MTA."),
            ("Live Photos, área de transferência e QR Web", "Converte Live Photos por marca, preserva originais HEIC, envia texto da área de transferência e permite partilha por QR no navegador."),
            ("Encriptação HTTPS e verificação SHA-256", "Segurança HTTPS, validação visual por impressão digital, checksum SHA-256 opcional, histórico e equipamentos favoritos."),
        ),
        wide_caption="HandySend em ecrãs largos HarmonyOS: equipamentos detetados, filas de pastas e favoritos",
        duo_caption="Partilha de Live Photos, envio seguro da área de transferência e transferência QR",
        whisper="Quando ficheiros e texto deslizam livremente entre todos os seus equipamentos, trabalhar entre sistemas deixa de custar.",
    ),
    "pt-BR": LocalizedStoryBundle(
        paragraphs=(
            "O HandySend vai muito além de um aplicativo genérico: sua interface 100% nativa em HarmonyOS ArkUI conversa via NAPI com um núcleo de transferência escrito em Rust (libhandysend_core.so). No celular, tablet e 2-em-1, o protocolo LocalSend v2 descobre automaticamente dispositivos Windows, macOS, Linux, iOS e Android na rede local para enviar arquivos e pastas inteiras mantendo a árvore de diretórios.",
            "O grande diferencial é incluir nativamente o protocolo Mutual Transfer Alliance (MTA): mesmo fora de casa, sem Wi-Fi em comum, ele encontra celulares compatíveis Honor, Xiaomi, OPPO e vivo por Bluetooth Low Energy e cria um link Wi-Fi Direct veloz com transferência HTTPS/ZIP. Para qualquer PC sem app instalado, o modo Web gera um QR code para baixar ou enviar arquivos direto no navegador.",
            "Os detalhes fazem a diferença todo dia: Live Photos são convertidas conforme a marca do aparelho de destino, a área de transferência é enviada com controles seguros do sistema, há opção de manter originais HEIC e cada troca conta com criptografia HTTPS, identidade visual por impressão digital e checagem SHA-256 opcional.",
        ),
        features=(
            ("ArkUI nativo + núcleo Rust NAPI", "Chama libhandysend_core.so nativamente para envios velozes e canceláveis de pastas e arquivos em celular, tablet e 2-em-1."),
            ("LocalSend v2 + MTA sem o mesmo Wi-Fi", "Compatível em rede local com todo cliente LocalSend e transferência direta BLE + Wi-Fi Direct com aparelhos MTA."),
            ("Live Photos, área de transferência e Web QR", "Converte Live Photos por marca, preserva originais HEIC, envia textos copiados com segurança e suporta envio/download por navegador."),
            ("HTTPS criptografado e checagem SHA-256", "Transporte HTTPS, validação visual de identidade, checksum SHA-256 opcional, histórico de recebimento e dispositivos favoritos."),
        ),
        wide_caption="HandySend em tablets e 2-em-1 HarmonyOS: dispositivos descobertos, pastas e favoritos",
        duo_caption="Conversão inteligente de Live Photos, envio de área de transferência e transferência Web por QR",
        whisper="Quando arquivos e textos deslizam naturalmente entre todos os seus aparelhos, usar vários sistemas deixa de ser barreira.",
    ),
    "ar": LocalizedStoryBundle(
        paragraphs=(
            "يتجاوز HandySend فكرة التطبيقات التقليدية ببناء واجهة ArkUI أصلية خالصة لنظام HarmonyOS متصلة عبر NAPI بنواة نقل مكتوبة بلغة Rust (libhandysend_core.so) تمنحه سرعة وثباتاً على الهاتف واللوحي وحواسيب 2-في-1. عبر بروتوكول LocalSend v2 يكتشف تلقائياً أجهزة Windows وmacOS وLinux وiOS وAndroid على الشبكة المحلية لينقل الملفات والمجلدات الكاملة مع الحفاظ على بنيتها.",
            "ويتميز أيضاً بدعم أصلي لبروتوكول تحالف النقل المتبادل (MTA): حتى دون شبكة Wi-Fi مشتركة، يتعرف عبر Bluetooth Low Energy على هواتف Honor وXiaomi وOPPO وvivo المتوافقة ثم يفتح اتصال Wi-Fi Direct سريعاً لنقل الملفات والنصوص والصور الحية. ولأي حاسوب بلا تطبيق مثبت، يوفر النقل عبر الويب رمز QR للتنزيل والرفع مباشرة من المتصفح.",
            "تمتد العناية إلى أدق التفاصيل اليومية: تحويل الصور الحية تلقائياً لتوافق علامة الجهاز المستلم، وإرسال نصوص الحافظة عبر عناصر الأمان النظامية، وخيار الحفاظ على صور HEIC الأصلية مع تشفير HTTPS والتحقق البصري بالبصمة وفحص SHA-256 الاختياري.",
        ),
        features=(
            ("واجهة ArkUI أصلية ونواة Rust عبر NAPI", "يعتمد على libhandysend_core.so لنقل سريع للملفات والمجلدات مع إمكانية الإلغاء الفوري وتكيف كامل للهاتف واللوحي و2-في-1."),
            ("بروتوكول مزدوج: LocalSend v2 وMTA", "يعمل عبر الشبكة المحلية مع جميع عملاء LocalSend، وعبر BLE وWi-Fi Direct مباشرة مع أجهزة MTA دون نفس شبكة Wi-Fi."),
            ("تحويل الصور الحية والحافظة ورمز QR للويب", "يحول الصور الحية حسب العلامة التجارية ويحفظ أصل HEIC وينقل الحافظة بأمان ويدعم التحميل والرفع من المتصفح."),
            ("تشفير HTTPS وتحقق SHA-256", "نقل مشفر بالكامل مع تحقق بصري للهوية، وفحص سلامة SHA-256 اختياري، وسجل استلام وقائمة أجهزة مفضلة."),
        ),
        wide_caption="HandySend على شاشات HarmonyOS الواسعة: الأجهزة المكتشفة ونقل المجلدات والمفضلة",
        duo_caption="مشاركة الصور الحية ونقل الحافظة السريع والنقل عبر المتصفح برمز QR على الهاتف",
        whisper="عندما تنساب الملفات والنصوص بين جميع أجهزتك بلا عوائق، يصبح العمل متعدد الأنظمة متعة حقيقية.",
    ),
    "id-ID": LocalizedStoryBundle(
        paragraphs=(
            "HandySend dibangun jauh melampaui aplikasi transfer biasa: antarmuka ArkUI native HarmonyOS terhubung lewat NAPI ke inti transfer Rust (libhandysend_core.so) yang cepat dan stabil di ponsel, tablet, maupun PC 2-in-1. Melalui LocalSend v2, ia otomatis menemukan perangkat Windows, macOS, Linux, iOS, dan Android di jaringan lokal serta mengirim seluruh struktur folder tanpa merusak susunan direktori.",
            "Keunggulan utamanya adalah dukungan native Mutual Transfer Alliance (MTA): bahkan tanpa jaringan Wi-Fi yang sama, HandySend mendeteksi perangkat Honor, Xiaomi, OPPO, dan vivo yang kompatibel lewat Bluetooth Low Energy lalu membangun koneksi langsung Wi-Fi Direct berkecepatan tinggi. Untuk komputer tanpa aplikasi, fitur Web Transfer menyediakan tautan QR guna mengunduh atau mengunggah lewat browser.",
            "Detail harian pun digarap matang: Live Photo dikonversi otomatis sesuai merek penerima, teks papan klip dikirim aman lewat kontrol sistem, tersedia opsi pertahankan HEIC asli, serta perlindungan enkripsi HTTPS, verifikasi sidik jari visual, dan cek integritas SHA-256 opsional.",
        ),
        features=(
            ("ArkUI Native + Inti Rust NAPI", "Memanggil libhandysend_core.so secara native untuk transfer berkas dan pohon folder yang cepat serta bisa dibatalkan kapan saja."),
            ("Protokol Ganda LocalSend v2 & MTA", "Terhubung via LAN dengan semua klien LocalSend plus transfer langsung BLE + Wi-Fi Direct ke perangkat MTA tanpa Wi-Fi sama."),
            ("Live Photo Cerdas, Papan Klip & Web QR", "Mengonversi Live Photo sesuai merek tujuan, menjaga HEIC asli, mengirim teks papan klip aman, dan mendukung unggah/unduh browser via QR."),
            ("Enkripsi HTTPS & Verifikasi SHA-256", "Dilengkapi enkripsi HTTPS, identifikasi ikon sidik jari, checksum SHA-256 opsional, riwayat terima, dan daftar perangkat favorit."),
        ),
        wide_caption="HandySend di layar besar HarmonyOS: daftar perangkat lokal, antrean folder, dan favorit",
        duo_caption="Konversi Live Photo, kirim papan klip cepat, dan transfer browser lewat QR di ponsel",
        whisper="Saat berkas dan papan klip mengalir mulus lintas perangkat, bekerja di banyak sistem tak lagi terasa merepotkan.",
    ),
    "vi-VN": LocalizedStoryBundle(
        paragraphs=(
            "HandySend không chỉ là bản chuyển thể đơn giản mà kết hợp giao diện ArkUI thuần HarmonyOS với lõi truyền dữ liệu viết bằng Rust (libhandysend_core.so) qua NAPI. Hoạt động mượt trên điện thoại, máy tính bảng và 2-trong-1, giao thức LocalSend v2 tự động tìm thiết bị Windows, macOS, Linux, iOS và Android trong mạng LAN để gửi hàng loạt tệp lẫn nguyên cây thư mục.",
            "Điểm nổi bật hiếm có là hỗ trợ gốc giao thức Liên minh truyền tải (MTA): ngay cả khi không chung Wi-Fi, máy vẫn dò thấy điện thoại Honor, Xiaomi, OPPO, vivo tương thích qua Bluetooth Low Energy rồi nối thẳng Wi-Fi Direct tốc độ cao. Với máy tính chưa cài ứng dụng, chế độ truyền qua web tạo mã QR cho phép tải xuống hoặc tải lên trực tiếp bằng trình duyệt.",
            "Mọi chi tiết dùng hằng ngày đều tinh tế: ảnh động Live Photo tự chuyển đổi theo hãng máy nhận, văn bản bảng nhớ tạm gửi an toàn qua thành phần hệ thống, hỗ trợ giữ nguyên ảnh gốc HEIC, mã hóa HTTPS, xác thực dấu vân tay trực quan và tùy chọn kiểm tra SHA-256.",
        ),
        features=(
            ("ArkUI bản địa + lõi Rust NAPI", "Gọi trực tiếp libhandysend_core.so cho tốc độ truyền thư mục nhanh, hủy linh hoạt ở mọi bước và thích ứng cả ba kích thước màn hình."),
            ("Song giao thức LocalSend v2 & MTA", "Tương thích LAN với mọi ứng dụng LocalSend, đồng thời truyền thẳng BLE + Wi-Fi Direct tới thiết bị MTA mà không cần chung Wi-Fi."),
            ("Ảnh động thông minh, bảng nhớ tạm & Web QR", "Chuyển đổi Live Photo theo hãng máy nhận, giữ ảnh HEIC gốc, gửi nhanh bảng nhớ tạm và chia sẻ trình duyệt qua mã QR."),
            ("Mã hóa HTTPS & kiểm tra SHA-256", "Bảo mật HTTPS xuyên suốt, xác minh nhận dạng bằng biểu tượng vân tay, tùy chọn đối chiếu SHA-256, lịch sử nhận và thiết bị yêu thích."),
        ),
        wide_caption="HandySend trên máy tính bảng và 2-trong-1 HarmonyOS: thiết bị xung quanh và tiến trình thư mục",
        duo_caption="Chuyển đổi Live Photo, gửi bảng nhớ tạm an toàn và truyền qua trình duyệt bằng mã QR",
        whisper="Khi tệp và văn bản trôi chảy giữa mọi thiết bị trên bàn, ranh giới giữa các hệ điều hành gần như biến mất.",
    ),
    "th-TH": LocalizedStoryBundle(
        paragraphs=(
            "HandySend สร้างด้วย ArkUI เนทีฟของ HarmonyOS เชื่อมต่อผ่าน NAPI ไปยังแกนส่งข้อมูลที่เขียนด้วยภาษา Rust (libhandysend_core.so) ให้ทั้งความเร็วและความเสถียรบนมือถือ แท็บเล็ต และพีซี 2-in-1 ด้วยโปรโตคอล LocalSend v2 จึงค้นหาเครื่อง Windows, macOS, Linux, iOS และ Android ในวงแลนเดียวกันได้อัตโนมัติ พร้อมส่งทั้งไฟล์และโครงสร้างโฟลเดอร์ครบถ้วน",
            "จุดเด่นที่หาตัวจับยากคือการรองรับโปรโตคอล Mutual Transfer Alliance (MTA) แบบเนทีฟ แม้ไม่ได้ต่อ Wi-Fi เดียวกันก็ค้นหามือถือ Honor, Xiaomi, OPPO และ vivo ที่รองรับผ่านบลูทูธพลังงานต่ำแล้วเชื่อมต่อ Wi-Fi Direct ส่งข้อมูลความเร็วสูงได้ทันที ส่วนคอมพิวเตอร์ที่ไม่ได้ติดตั้งแอปก็สแกนคิวอาร์โค้ดเพื่อรับหรืออัปโหลดผ่านเบราว์เซอร์ได้",
            "รายละเอียดการใช้งานจริงก็ครบถ้วน ทั้งการแปลง Live Photo ตามแบรนด์เครื่องปลายทาง ส่งข้อความคลิปบอร์ดอย่างปลอดภัยผ่านคอมโพเนนต์ระบบ ตัวเลือกส่งไฟล์ HEIC ต้นฉบับ การเข้ารหัส HTTPS การยืนยันตัวตนด้วยลายนิ้วมือภาพ และตรวจสอบ SHA-256",
        ),
        features=(
            ("ArkUI เนทีฟ + แกนส่งข้อมูล Rust NAPI", "ขับเคลื่อนด้วย libhandysend_core.so ส่งทั้งโครงสร้างโฟลเดอร์ได้รวดเร็ว ยกเลิกได้ทุกขั้นตอน และปรับตามหน้าจอ 3 รูปแบบ"),
            ("สองโปรโตคอล LocalSend v2 และ MTA", "เชื่อมวงแลนกับ LocalSend ทุกแพลตฟอร์ม และส่งตรงผ่าน BLE + Wi-Fi Direct กับมือถือกลุ่ม MTA โดยไม่ต้องใช้ Wi-Fi เดียวกัน"),
            ("แปลง Live Photo คลิปบอร์ด และ Web QR", "แปลงภาพเคลื่อนไหวให้ตรงแบรนด์ปลายทาง คงไฟล์ HEIC ต้นฉบับ ส่งคลิปบอร์ดอย่างปลอดภัย และรับส่งผ่านเบราว์เซอร์ด้วยคิวอาร์โค้ด"),
            ("เข้ารหัส HTTPS และตรวจความถูกต้อง SHA-256", "ปลอดภัยด้วย HTTPS พร้อมไอคอนลายนิ้วมือยืนยันตัวตน ตัวเลือกตรวจแฮช SHA-256 ประวัติการรับ และปักหมุดอุปกรณ์โปรด"),
        ),
        wide_caption="HandySend บนแท็บเล็ตและ 2-in-1 HarmonyOS: เห็นอุปกรณ์ใกล้เคียงและคิวส่งโฟลเดอร์ชัดเจน",
        duo_caption="แปลง Live Photo ส่งคลิปบอร์ดอย่างปลอดภัย และแชร์ผ่านเบราว์เซอร์ด้วยคิวอาร์โค้ดบนมือถือ",
        whisper="เมื่อไฟล์และคลิปบอร์ดไหลผ่านทุกเครื่องบนโต๊ะได้อย่างไร้รอยต่อ การใช้หลายระบบก็ไม่ใช่เรื่องยุ่งยากอีกต่อไป",
    ),
    "ms-MY": LocalizedStoryBundle(
        paragraphs=(
            "HandySend menggabungkan antara muka ArkUI natif HarmonyOS bersama teras pemindahan Rust (libhandysend_core.so) melalui NAPI untuk kelajuan dan kestabilan di telefon, tablet serta PC 2-dalam-1. Menerusi LocalSend v2, ia menemui peranti Windows, macOS, Linux, iOS dan Android dalam rangkaian tempatan secara automatik serta menghantar seluruh struktur folder tanpa mengubah susunan direktori.",
            "Keistimewaannya terserlah melalui sokongan natif Mutual Transfer Alliance (MTA): tanpa memerlukan Wi-Fi yang sama, ia mengesan telefon Honor, Xiaomi, OPPO dan vivo yang serasi melalui Bluetooth Low Energy lalu mewujudkan sambungan terus Wi-Fi Direct berkelajuan tinggi. Bagi komputer tanpa aplikasi, mod Web Transfer menjana pautan QR untuk muat turun atau muat naik terus daripada pelayar.",
            "Perincian harian turut dititikberatkan: foto bergerak Live Photo ditukar mengikut jenama penerima, teks papan keratan dihantar melalui kawalan keselamatan sistem, pilihan mengekalkan HEIC asal tersedia bersama penyulitan HTTPS, pengesahan cap jari visual dan semakan SHA-256 pilihan.",
        ),
        features=(
            ("ArkUI Natif + Teras Rust NAPI", "Memanggil libhandysend_core.so secara langsung bagi pemindahan fail dan folder yang pantas, boleh dibatalkan dan responsif pada tiga bentuk peranti."),
            ("Dwi Protokol LocalSend v2 & MTA", "Berhubung melalui LAN dengan semua klien LocalSend serta pemindahan terus BLE + Wi-Fi Direct dengan peranti MTA tanpa Wi-Fi sama."),
            ("Live Photo Pintar, Papan Keratan & Web QR", "Menukar format Live Photo mengikut jenama sasaran, mengekalkan HEIC asal, menghantar papan keratan selamat dan menyokong perkongsian QR pelayar."),
            ("Penyulitan HTTPS & Semakan SHA-256", "Dilindungi HTTPS dengan identiti cap jari visual, semakan integriti SHA-256 pilihan, sejarah penerimaan dan peranti kegemaran."),
        ),
        wide_caption="HandySend pada skrin besar HarmonyOS: peranti ditemui, giliran folder dan kegemaran",
        duo_caption="Penukaran Live Photo, hantaran papan keratan selamat dan pemindahan web QR di telefon",
        whisper="Apabila fail dan papan keratan mengalir lancar antara semua peranti anda, sempadan sistem tidak lagi terasa.",
    ),
    "fil-PH": LocalizedStoryBundle(
        paragraphs=(
            "Pinagsasama ng HandySend ang purong HarmonyOS ArkUI at isang native Rust transfer core (libhandysend_core.so) sa pamamagitan ng NAPI para sa bilis at katatagan sa phone, tablet, at 2-in-1 PC. Gamit ang LocalSend v2, kusa nitong nahahanap ang mga Windows, macOS, Linux, iOS, at Android device sa LAN at naipapasa nang buo ang mga file at folder tree.",
            "Ang tunay na nagpapaangat dito ay ang native na suporta sa Mutual Transfer Alliance (MTA): kahit walang iisang Wi-Fi router, nakikita nito ang mga tugmang Honor, Xiaomi, OPPO, at vivo phone gamit ang Bluetooth Low Energy at direktang nagkokonekta sa Wi-Fi Direct. Para sa mga PC na walang naka-install na app, may Web Transfer QR link para mag-download o mag-upload diretso sa browser.",
            "Maayos din ang maliliit na detalye: awtomatikong kino-convert ang Live Photo ayon sa brand ng tatanggap, ligtas na naipapasa ang clipboard text gamit ang system security control, may opsyon para panatilihin ang orihinal na HEIC, at may HTTPS encryption, visual fingerprint check, at opsyonal na SHA-256 verification.",
        ),
        features=(
            ("Native ArkUI + Rust NAPI Engine", "Direktang gumagamit ng libhandysend_core.so para sa mabilis at puwedeng ikanselang pagpasa ng mga file at folder sa phone, tablet, at 2-in-1."),
            ("LocalSend v2 + MTA Wi-Fi Direct", "Gumagana sa LAN kasama ang lahat ng LocalSend client at nakakapagpasa nang direkta via BLE + Wi-Fi Direct sa MTA phones kahit walang iisang Wi-Fi."),
            ("Live Photo Conversion, Clipboard at Web QR", "Iniaangkop ang Live Photo sa brand ng receiver, pinananatili ang HEIC original, nagpapasa ng clipboard text, at may QR transfer sa browser."),
            ("HTTPS Encryption at SHA-256 Checksum", "Ligtas na HTTPS transfer na may visual fingerprint identity, opsyonal na SHA-256 verification, receive history, at paboritong device."),
        ),
        wide_caption="HandySend sa HarmonyOS tablet at 2-in-1: mga nakitang device, folder queue, at paborito",
        duo_caption="Live Photo sharing, mabilis na pagpasa ng clipboard, at browser QR transfer sa phone",
        whisper="Kapag madaling dumadaloy ang mga file at text sa lahat ng gamit mo, nawawala ang hadlang sa pagitan ng mga OS.",
    ),
    "sw": LocalizedStoryBundle(
        paragraphs=(
            "HandySend inaunganisha kiolesura asili cha HarmonyOS ArkUI na kiini cha uhamisho kilichoandikwa kwa Rust (libhandysend_core.so) kupitia NAPI kwa kasi na uthabiti kwenye simu, kishikwambi na 2-in-1. Kupitia LocalSend v2, hugundua kiotomatiki vifaa vya Windows, macOS, Linux, iOS na Android kwenye mtandao mmoja na kutuma faili pamoja na folda nzima bila kuharibu mpangilio.",
            "Kinachoifanya iwe ya kipekee ni msaada asili wa itifaki ya Mutual Transfer Alliance (MTA): hata bila Wi-Fi ya pamoja, hutambua simu zinazokubaliana za Honor, Xiaomi, OPPO na vivo kupitia Bluetooth Low Energy na kufungua muunganisho wa moja kwa moja wa Wi-Fi Direct. Kwa kompyuta isiyo na programu, Web Transfer hutengeneza msimbo wa QR wa kupakua au kupakia kupitia kivinjari.",
            "Maelezo ya matumizi ya kila siku pia yameboreshwa: picha hai hubadilishwa kulingana na chapa ya mpokeaji, maandishi ya ubao wa kunakili hutumwa kwa usalama, faili asili za HEIC zinaweza kuhifadhiwa, na kila uhamisho unalindwa kwa HTTPS, uthibitisho wa alama ya kidole na ukaguzi wa SHA-256.",
        ),
        features=(
            ("ArkUI Asili + Kiini cha Rust NAPI", "Hutumia libhandysend_core.so moja kwa moja kwa uhamisho wa haraka wa faili na folda unaoweza kusitishwa wakati wowote."),
            ("Itifaki Mbili: LocalSend v2 & MTA", "Inafanya kazi kwenye LAN na programu zote za LocalSend na pia BLE + Wi-Fi Direct na simu za MTA bila Wi-Fi moja."),
            ("Picha Hai, Ubao wa Kunakili & QR ya Wavuti", "Hubadilisha Live Photos kwa chapa husika, huhifadhi HEIC asili, hutuma maandishi ya clipboard na inasaidia QR kwenye kivinjari."),
            ("Usimbaji wa HTTPS & Ukaguzi wa SHA-256", "Usalama kamili wa HTTPS, uthibitisho wa picha wa alama, ukaguzi wa hiari wa SHA-256, historia na vifaa vipendwa."),
        ),
        wide_caption="HandySend kwenye skrini pana za HarmonyOS: vifaa vilivyopatikana, folda na vipendwa",
        duo_caption="Kushiriki Live Photo, kutuma clipboard kwa haraka na uhamisho wa QR kwenye simu",
        whisper="Faili na maandishi yanapopita bila kizuizi kati ya vifaa vyako vyote, tofauti ya mifumo haikupunguzii kasi.",
    ),
    "ru-RU": LocalizedStoryBundle(
        paragraphs=(
            "HandySend построен по-настоящему нативно: интерфейс на ArkUI через HarmonyOS NAPI обращается к собственному транспортному ядру на Rust (libhandysend_core.so), обеспечивая высокую скорость и адаптивный вид на смартфоне, планшете и ПК 2-в-1. Протокол LocalSend v2 автоматически находит устройства Windows, macOS, Linux, iOS и Android в локальной сети и передаёт целые деревья каталогов с сохранением структуры.",
            "Особую ценность приложению даёт нативная поддержка протокола Mutual Transfer Alliance (MTA): даже без общего роутера Wi-Fi устройства Honor, Xiaomi, OPPO и vivo находятся через Bluetooth Low Energy и соединяются напрямую по Wi-Fi Direct с обменом по HTTPS/ZIP. А для любого компьютера без установленного клиента веб-режим создаёт QR-ссылку для скачивания и загрузки через браузер.",
            "Продуманы и повседневные мелочи: живые фото автоматически конвертируются под бренд получателя, текст из буфера обмена отправляется через защищённый системный контрол, оригиналы HEIC сохраняются по выбору, а защиту обеспечивают HTTPS, визуальная сверка отпечатка и опциональная проверка SHA-256.",
        ),
        features=(
            ("Нативный ArkUI + ядро Rust NAPI", "Работает напрямую с libhandysend_core.so: быстрая передача файлов и папок, отмена на любом этапе и адаптация под три форм-фактора."),
            ("Два протокола: LocalSend v2 и MTA", "Совместим по LAN со всеми клиентами LocalSend и умеет передавать напрямую через BLE + Wi-Fi Direct на смартфоны MTA без общего Wi-Fi."),
            ("Живые фото, буфер обмена и Web QR", "Умная конвертация Live Photo под бренд получателя, опция оригинала HEIC, быстрая отправка буфера и обмен по QR в браузере."),
            ("Шифрование HTTPS и проверка SHA-256", "Полное HTTPS-шифрование, визуальная идентификация отпечатка, опциональный контроль SHA-256, история и избранные устройства."),
        ),
        wide_caption="HandySend на планшетах и 2-в-1 HarmonyOS: найденные устройства, очереди папок и избранное",
        duo_caption="Конвертация Live Photo, безопасная отправка буфера обмена и веб-передача по QR на смартфоне",
        whisper="Когда файлы и буфер обмена свободно скользят между всеми устройствами на столе, разные ОС перестают мешать работе.",
    ),
    "pl-PL": LocalizedStoryBundle(
        paragraphs=(
            "HandySend stawia na pełną natywność: interfejs ArkUI łączy się przez HarmonyOS NAPI z silnikiem transferu napisanym w Rust (libhandysend_core.so), zapewniając szybkość i spójny układ na telefonie, tablecie oraz 2-w-1. Dzięki LocalSend v2 automatycznie wykrywa komputery i telefony z Windows, macOS, Linux, iOS i Androidem w sieci lokalnej, przesyłając całe drzewa folderów bez utraty struktury.",
            "Prawdziwym wyróżnikiem jest natywna obsługa protokołu Mutual Transfer Alliance (MTA): nawet bez wspólnej sieci Wi-Fi wykrywa zgodne telefony Honor, Xiaomi, OPPO i vivo przez Bluetooth Low Energy i otwiera bezpośrednie łącze Wi-Fi Direct z transmisją HTTPS/ZIP. Dla komputerów bez aplikacji wbudowany tryb Web tworzy kod QR do pobierania i wysyłania przez przeglądarkę.",
            "Dopracowano każdy detal codziennej pracy: zdjęcia Live Photo są konwertowane pod markę odbiorcy, tekst ze schowka wysyłany jest bezpiecznymi kontrolkami systemu, pliki HEIC można zachować w oryginale, a bezpieczeństwo gwarantuje szyfrowanie HTTPS, wizualny odcisk tożsamości i opcjonalna suma SHA-256.",
        ),
        features=(
            ("Natywny ArkUI + rdzeń Rust NAPI", "Wykorzystuje libhandysend_core.so do szybkiego, przerywalnego przesyłania plików i folderów na telefonie, tablecie i 2-w-1."),
            ("Podwójny protokół LocalSend v2 i MTA", "Współpracuje w LAN z każdym klientem LocalSend oraz łączy się bezpośrednio przez BLE + Wi-Fi Direct z telefonami MTA bez wspólnego Wi-Fi."),
            ("Inteligentne Live Photos, schowek i Web QR", "Konwertuje Live Photos pod markę odbiorcy, zachowuje oryginały HEIC, wysyła schowek i umożliwia wymianę przez QR w przeglądarce."),
            ("Szyfrowanie HTTPS i weryfikacja SHA-256", "Pełne szyfrowanie HTTPS, graficzna weryfikacja odcisku, opcjonalne sumy SHA-256, historia odbioru i ulubione urządzenia."),
        ),
        wide_caption="HandySend na tabletach i 2-w-1 HarmonyOS: wykryte urządzenia, kolejki folderów i ulubione",
        duo_caption="Konwersja Live Photos, szybkie wysyłanie schowka i transfer przeglądarkowy przez QR",
        whisper="Gdy pliki i schowek swobodnie krążą między każdym urządzeniem na biurku, różnice między systemami znikają.",
    ),
    "tr-TR": LocalizedStoryBundle(
        paragraphs=(
            "HandySend sıradan bir aktarım aracı değil; saf HarmonyOS ArkUI arayüzünü NAPI üzerinden Rust ile yazılmış yerel aktarım çekirdeğine (libhandysend_core.so) bağlar. Telefon, tablet ve 2'si 1 arada cihazlarda LocalSend v2 ile aynı ağdaki Windows, macOS, Linux, iOS ve Android cihazları otomatik bulur, klasör ağaçlarını dizin yapısını bozmadan gönderir.",
            "Onu benzersiz kılan ise yerel Mutual Transfer Alliance (MTA) desteğidir: ortak bir Wi-Fi ağı olmasa bile Bluetooth Low Energy ile uyumlu Honor, Xiaomi, OPPO ve vivo telefonları keşfeder ve Wi-Fi Direct üzerinden yüksek hızlı HTTPS/ZIP bağlantısı kurar. Uygulama yüklü olmayan bilgisayarlar için yerleşik Web Aktarımı, tarayıcıdan indirme ve yükleme için anında QR bağlantısı oluşturur.",
            "Günlük ayrıntılar da incelikle düşünülmüş: galerideki canlı fotoğraflar alıcı markaya göre otomatik dönüştürülür, pano metinleri sistem güvenlik denetimiyle tek dokunuşta gönderilir, orijinal HEIC seçeneği korunur ve her aktarım HTTPS şifreleme, görsel parmak izi doğrulama ve isteğe bağlı SHA-256 kontrolüyle güvenceye alınır.",
        ),
        features=(
            ("Yerel ArkUI + Rust NAPI Çekirdeği", "libhandysend_core.so ile telefon, tablet ve 2'si 1 arada cihazlarda hızlı, her aşamada iptal edilebilir dosya ve klasör aktarımı sunar."),
            ("Çift Protokol: LocalSend v2 ve MTA", "Tüm LocalSend istemcileriyle yerel ağda çalışır; ortak Wi-Fi gerekmeden BLE + Wi-Fi Direct ile MTA telefonlara doğrudan bağlanır."),
            ("Akıllı Canlı Fotoğraf, Pano ve Web QR", "Canlı fotoğrafları hedef markaya uyarlar, HEIC orijinallerini korur, panoyu güvenle paylaşır ve tarayıcıdan QR ile aktarım sağlar."),
            ("HTTPS Şifreleme ve SHA-256 Doğrulama", "Uçtan uca HTTPS, görsel parmak izi doğrulaması, isteğe bağlı SHA-256 bütünlük kontrolü, alım geçmişi ve favori cihazlar."),
        ),
        wide_caption="Büyük HarmonyOS ekranlarında HandySend: keşfedilen cihazlar, klasör kuyruğu ve favoriler",
        duo_caption="Telefonda canlı fotoğraf dönüştürme, güvenli pano aktarımı ve tarayıcı QR paylaşımı",
        whisper="Dosyalar ve pano metinleri masanızdaki tüm cihazlar arasında zahmetsizce aktığında, sistem sınırları anlamını yitirir.",
    ),
}


# ==============================================================================
# 3. CHENGJIAN / 澄笺 (`app-95`, Card 16) — Card Metadata (24 Locales)
# ==============================================================================

CHENGJIAN_CARD_I18N: dict[str, LocalizedCardMeta] = {
    "zh-Hans": LocalizedCardMeta(
        eyebrow="效率神器 · 沉浸写作",
        title="澄笺：澄心执笔，全离线光感 Markdown 写作与阅读器",
        subtitle="纯血鸿蒙开源零账号：Mermaid / ECharts / LaTeX 公式全离线渲染、荧光笔批注、多标签阅读与版本快照守护每一字。",
        editorial_lead="「澄」是澄澈透光，「笺」是文人读写的纸笺。当越来越多笔记软件逼你注册云账号、在冗余弹窗里消费注意力时，开源纯血鸿蒙应用澄笺选择把全部数据留在本机，只给你一方安安静静、能渲染公式与图表的透光书桌。",
    ),
    "zh-Hant": LocalizedCardMeta(
        eyebrow="效率神器 · 沉浸寫作",
        title="澄箋：澄心執筆，全離線光感 Markdown 寫作與閱讀器",
        subtitle="純血鴻蒙開源零帳號：Mermaid / ECharts / LaTeX 公式全離線算繪、螢光筆批註、多分頁閱讀與版本快照守護每一字。",
        editorial_lead="「澄」是澄澈透光，「箋」是文人讀寫的紙箋。當越來越多筆記軟體逼你註冊雲端帳號、在冗餘彈窗裡消費注意力時，開源純血鴻蒙應用澄箋選擇把全部資料留在本機，只給你一方安安靜靜、能算繪公式與圖表的透光書桌。",
    ),
    "en-US": LocalizedCardMeta(
        eyebrow="PRODUCTIVITY · DEEP WRITING",
        title="ChengJian: Local-First Luminous Markdown Writing & Reading on HarmonyOS",
        subtitle="GPL-3.0 open-source with zero accounts: offline Mermaid, ECharts, Graphviz & LaTeX rendering, highlighter annotations, multi-tab reading, and auto snapshots.",
        editorial_lead="As note apps grow louder with mandatory cloud logins and subscription popups, ChengJian takes the quiet opposite path—a GPL-3.0 native HarmonyOS Markdown studio that keeps every document strictly on your device while rendering formulas, charts, and annotations completely offline.",
    ),
    "en-GB": LocalizedCardMeta(
        eyebrow="PRODUCTIVITY · DEEP WRITING",
        title="ChengJian: Local-First Luminous Markdown Writing & Reading on HarmonyOS",
        subtitle="GPL-3.0 open-source, zero accounts: offline Mermaid, ECharts, Graphviz & LaTeX maths rendering, highlighter notes, multi-tab reading, and version snapshots.",
        editorial_lead="Whilst modern note-taking suites increasingly demand cloud sign-ins and cluttered dashboards, ChengJian offers a serene native HarmonyOS Markdown desk—keeping every word local whilst rendering technical diagrams and equations wholly offline.",
    ),
    "ja-JP": LocalizedCardMeta(
        eyebrow="仕事効率化 · 没入 Markdown",
        title="ChengJian：光感デザインと完全オフライン描画の HarmonyOS Markdown 執筆環境",
        subtitle="GPL-3.0・アカウント不要の純粋ローカル設計：Mermaid・ECharts・LaTeX 数式オフライン描画、蛍光ペン注釈、マルチタブ読書、自動履歴を搭載。",
        editorial_lead="クラウド登録や通知に追われるノートアプリが増えるなか、オープンソースの HarmonyOS ネイティブアプリ ChengJian はすべての文書を端末内だけに留め、数式や図表まで完全オフラインで美しく描き出します。",
    ),
    "ko-KR": LocalizedCardMeta(
        eyebrow="생산성 필수 앱 · 몰입 글쓰기",
        title="ChengJian: 계정 없이 완성하는 오프라인 광감 Markdown 글쓰기·독서 스튜디오",
        subtitle="GPL-3.0 100% 로컬 저장: Mermaid·ECharts·Graphviz·LaTeX 수식 오프라인 렌더링, 형광펜 주석, 멀티탭 독서, 자동 버전 스냅샷 지원.",
        editorial_lead="클라우드 로그인과 번잡한 팝업이 넘치는 노트 앱 사이에서, 오픈소스 HarmonyOS 네이티브 앱 ChengJian은 모든 문서를 기기에만 보관한 채 도표와 수식까지 완전 오프라인으로 그려내는 고요한 책상을 선사합니다.",
    ),
    "fr-FR": LocalizedCardMeta(
        eyebrow="PRODUCTIVITÉ · ÉCRITURE SEREINE",
        title="ChengJian : studio Markdown lumineux et 100 % hors ligne sur HarmonyOS",
        subtitle="Open source GPL-3.0 sans compte : rendu hors ligne Mermaid, ECharts, Graphviz et LaTeX, surlignage annoté, lecture multi-onglets et instantanés automatiques.",
        editorial_lead="À l'heure où tant d'apps de notes imposent un compte cloud, ChengJian choisit la clarté absolue : un atelier Markdown natif HarmonyOS qui garde tous vos textes sur l'appareil tout en rendant formules et diagrammes entièrement hors ligne.",
    ),
    "de-DE": LocalizedCardMeta(
        eyebrow="PRODUKTIVITÄT · FOKUSSIERTES SCHREIBEN",
        title="ChengJian: Lokales, lichtdurchflutetes Markdown-Studio für HarmonyOS",
        subtitle="GPL-3.0 Open Source ganz ohne Konto: Offline-Rendering für Mermaid, ECharts, Graphviz & LaTeX, Textmarker-Notizen, Multi-Tab-Lesen und Auto-Snapshots.",
        editorial_lead="Während viele Notiz-Apps Cloud-Konten und Popups aufzwingen, geht ChengJian den ruhigen Gegenweg: ein natives HarmonyOS-Markdown-Studio, das jedes Dokument lokal behält und Diagramme samt Formeln vollständig offline rendert.",
    ),
    "es-ES": LocalizedCardMeta(
        eyebrow="PRODUCTIVIDAD · ESCRITURA PROFUNDA",
        title="ChengJian: estudio Markdown luminoso y 100 % local para HarmonyOS",
        subtitle="GPL-3.0 abierto y sin cuentas: renderizado offline de Mermaid, ECharts, Graphviz y LaTeX, subrayado con notas, lectura multipestaña e instantáneas automáticas.",
        editorial_lead="Mientras muchas apps de notas exigen registros en la nube y distraen con avisos, ChengJian devuelve la calma: un estudio Markdown nativo de HarmonyOS que guarda todo en tu dispositivo y dibuja fórmulas y gráficos sin conexión.",
    ),
    "es-419": LocalizedCardMeta(
        eyebrow="PRODUCTIVIDAD · ESCRITURA SIN DISTRACCIÓN",
        title="ChengJian: estudio Markdown luminoso y totalmente offline en HarmonyOS",
        subtitle="GPL-3.0 open source sin cuentas: gráficos Mermaid, ECharts, Graphviz y fórmulas LaTeX offline, resaltador con notas, pestañas múltiples y copias automáticas.",
        editorial_lead="Frente a aplicaciones de notas cargadas de cuentas obligatorias, ChengJian apuesta por la serenidad: un taller Markdown nativo de HarmonyOS que mantiene tus documentos solo en el equipo y renderiza diagramas y matemáticas sin internet.",
    ),
    "it-IT": LocalizedCardMeta(
        eyebrow="PRODUTTIVITÀ · SCRITTURA IMMERSIVA",
        title="ChengJian: studio Markdown luminoso e interamente locale su HarmonyOS",
        subtitle="Open source GPL-3.0 senza account: rendering offline di Mermaid, ECharts, Graphviz e LaTeX, evidenziatore con note, lettura a schede e snapshot automatici.",
        editorial_lead="Mentre tante app di appunti impongono login cloud e distrazioni continue, ChengJian sceglie l'essenziale: uno studio Markdown nativo HarmonyOS dove ogni documento resta sul dispositivo con grafici e formule renderizzati offline.",
    ),
    "nl-NL": LocalizedCardMeta(
        eyebrow="PRODUCTIVITEIT · DIEP SCHRIJVEN",
        title="ChengJian: lokaal, lichtgevend Markdown-schrijfstudio voor HarmonyOS",
        subtitle="GPL-3.0 open source zonder account: offline Mermaid, ECharts, Graphviz & LaTeX-weergave, markeerstift-notities, multitab-lezen en automatische snapshots.",
        editorial_lead="Terwijl notitie-apps steeds vaker verplichte cloudaccounts opleggen, kiest ChengJian voor rust: een native HarmonyOS Markdown-werkplek die elk document lokaal bewaart en diagrammen plus formules volledig offline rendert.",
    ),
    "pt-PT": LocalizedCardMeta(
        eyebrow="PRODUTIVIDADE · ESCRITA IMERSIVA",
        title="ChengJian: estúdio Markdown luminoso e totalmente local para HarmonyOS",
        subtitle="Open-source GPL-3.0 sem conta: renderização offline de Mermaid, ECharts, Graphviz e LaTeX, sublinhados com notas, leitura em separadores e cópias automáticas.",
        editorial_lead="Quando tantas aplicações de notas obrigam a registos na nuvem, o ChengJian oferece serenidade: um estúdio Markdown nativo de HarmonyOS que mantém todos os documentos no dispositivo e desenha gráficos e fórmulas offline.",
    ),
    "pt-BR": LocalizedCardMeta(
        eyebrow="PRODUTIVIDADE · ESCRITA PROFUNDA",
        title="ChengJian: estúdio Markdown luminoso e 100% local no HarmonyOS",
        subtitle="Open source GPL-3.0 sem conta: renderização offline de Mermaid, ECharts, Graphviz e LaTeX, marca-texto com anotações, abas múltiplas e snapshots automáticos.",
        editorial_lead="Enquanto muitos apps de notas exigem login na nuvem e roubam sua atenção, o ChengJian devolve o foco: um estúdio Markdown nativo do HarmonyOS que guarda tudo no aparelho e renderiza diagramas e equações sem internet.",
    ),
    "ar": LocalizedCardMeta(
        eyebrow="أداة إنتاجية · كتابة عميقة",
        title="ChengJian: استوديو Markdown مضيء ومحلي بالكامل للكتابة والقراءة على HarmonyOS",
        subtitle="مفتوح المصدر GPL-3.0 بلا حسابات: عرض Mermaid وECharts وGraphviz ومعادلات LaTeX دون إنترنت، تظليل مع ملاحظات، تبويبات متعددة ولقطات إصدار تلقائية.",
        editorial_lead="بينما تفرض تطبيقات الملاحظات حسابات سحابية ومشتتات متواصلة، يقدم ChengJian مكتباً هادئاً ومضيئاً للكتابة بـ Markdown أصلياً على HarmonyOS يحفظ كل مستنداتك محلياً ويعرض المخططات والمعادلات دون اتصال.",
    ),
    "id-ID": LocalizedCardMeta(
        eyebrow="PRODUKTIVITAS · MENULIS FOKUS",
        title="ChengJian: Studio Menulis & Membaca Markdown Lokal Penuh Cahaya di HarmonyOS",
        subtitle="Open-source GPL-3.0 tanpa akun: render offline Mermaid, ECharts, Graphviz & LaTeX, stabilo catatan, baca multi-tab, dan snapshot versi otomatis.",
        editorial_lead="Di tengah aplikasi catatan yang menuntut akun cloud dan penuh gangguan, ChengJian menghadirkan ruang tulis Markdown native HarmonyOS yang menyimpan seluruh dokumen secara lokal serta merender grafik dan rumus sepenuhnya offline.",
    ),
    "vi-VN": LocalizedCardMeta(
        eyebrow="HIỆU SUẤT · VIẾT LÁCH CHUYÊN SÂU",
        title="ChengJian: Xưởng viết và đọc Markdown thuần cục bộ đầy ánh sáng trên HarmonyOS",
        subtitle="Mã nguồn mở GPL-3.0 không cần tài khoản: dựng ngoại tuyến Mermaid, ECharts, Graphviz & LaTeX, đánh dấu ghi chú, đọc đa thẻ và tự lưu phiên bản.",
        editorial_lead="Giữa vô vàn ứng dụng ghi chú ép đăng nhập đám mây, ChengJian mang lại sự tĩnh tại: một không gian Markdown bản địa cho HarmonyOS giữ trọn tài liệu trên máy và hiển thị mượt mọi biểu đồ lẫn công thức mà không cần mạng.",
    ),
    "th-TH": LocalizedCardMeta(
        eyebrow="แอปเพิ่มประสิทธิภาพ · เขียนอย่างมีสมาธิ",
        title="ChengJian: สตูดิโอเขียนและอ่าน Markdown แบบโลคัลเต็มรูปแบบบน HarmonyOS",
        subtitle="โอเพนซอร์ส GPL-3.0 ไม่ต้องสมัครบัญชี: เรนเดอร์ Mermaid, ECharts, Graphviz และสูตร LaTeX ออฟไลน์ ไฮไลต์จดโน้ต อ่านหลายแท็บ และบันทึกเวอร์ชันอัตโนมัติ",
        editorial_lead="ท่ามกลางแอปจดโน้ตที่บังคับล็อกอินคลาวด์และเต็มไปด้วยสิ่งรบกวน ChengJian มอบโต๊ะเขียน Markdown เนทีฟบน HarmonyOS ที่เก็บทุกไฟล์ไว้ในเครื่องและแสดงผังงานกับสมการได้แบบออฟไลน์ทั้งหมด",
    ),
    "ms-MY": LocalizedCardMeta(
        eyebrow="PRODUKTIVITI · PENULISAN FOKUS",
        title="ChengJian: Studio Penulisan & Bacaan Markdown Setempat Bercahaya untuk HarmonyOS",
        subtitle="Sumber terbuka GPL-3.0 tanpa akaun: paparan luar talian Mermaid, ECharts, Graphviz & LaTeX, sorotan nota, bacaan berbilang tab dan syot kilat versi automatik.",
        editorial_lead="Ketika banyak aplikasi nota memaksa log masuk awan, ChengJian menawarkan ketenangan: ruang kerja Markdown natif HarmonyOS yang menyimpan semua dokumen secara setempat sambil merender carta dan rumus sepenuhnya luar talian.",
    ),
    "fil-PH": LocalizedCardMeta(
        eyebrow="PRODUKTIBIDAD · MALALIM NA PAGSULAT",
        title="ChengJian: Local-First na Markdown Writing at Reading Studio sa HarmonyOS",
        subtitle="GPL-3.0 open-source na walang account: offline rendering ng Mermaid, ECharts, Graphviz at LaTeX, highlighter notes, multi-tab reading, at auto snapshots.",
        editorial_lead="Habang dumadami ang note apps na humihingi ng cloud login, tahimik na ibinabalik ng ChengJian ang pokus—isang native HarmonyOS Markdown studio na nagtatago ng lahat ng dokumento sa device at nagre-render ng chart at formula nang offline.",
    ),
    "sw": LocalizedCardMeta(
        eyebrow="TIJA · UANDISHI WA KINA",
        title="ChengJian: Studio ya Markdown Inayofanya Kazi Ndani ya Kifaa Bila Mtandao kwenye HarmonyOS",
        subtitle="Chanzo huria GPL-3.0 bila akaunti: kuonyesha Mermaid, ECharts, Graphviz na LaTeX bila intaneti, mwangaza wa maandishi, vichupo vingi na hifadhi za matoleo.",
        editorial_lead="Wakati programu nyingi za maelezo zinalazimisha akaunti za wingu, ChengJian inakupa meza tulivu ya Markdown asili ya HarmonyOS inayohifadhi kila waraka kwenye kifaa chako na kuchora michoro na fomula bila mtandao.",
    ),
    "ru-RU": LocalizedCardMeta(
        eyebrow="ПРОДУКТИВНОСТЬ · ГЛУБОКОЕ ПИСЬМО",
        title="ChengJian: локальная световая студия Markdown для письма и чтения на HarmonyOS",
        subtitle="Open source GPL-3.0 без аккаунтов: офлайн-рендер Mermaid, ECharts, Graphviz и LaTeX, выделение маркером с заметками, мульти-вкладки и автоснимки версий.",
        editorial_lead="Пока заметки всё чаще требуют облачной регистрации и отвлекают баннерами, нативное приложение ChengJian для HarmonyOS хранит все тексты строго на устройстве и отрисовывает графики и формулы полностью без сети.",
    ),
    "pl-PL": LocalizedCardMeta(
        eyebrow="PRODUKTYWNOŚĆ · GŁĘBOKIE PISANIE",
        title="ChengJian: lokalne, świetliste studio Markdown do pisania i czytania na HarmonyOS",
        subtitle="Open source GPL-3.0 bez konta: renderowanie offline Mermaid, ECharts, Graphviz i LaTeX, zakreślacz z notatkami, wiele kart i automatyczne migawki wersji.",
        editorial_lead="Gdy aplikacje do notatek coraz częściej wymuszają logowanie w chmurze, natywny ChengJian dla HarmonyOS wybiera spokój: trzyma wszystkie dokumenty wyłącznie na urządzeniu i renderuje wykresy oraz wzory całkowicie offline.",
    ),
    "tr-TR": LocalizedCardMeta(
        eyebrow="VERİMLİLİK · DERİN YAZIM",
        title="ChengJian: HarmonyOS için Tamamen Yerel ve Işıltılı Markdown Yazım Stüdyosu",
        subtitle="Hesapsız GPL-3.0 açık kaynak: çevrimdışı Mermaid, ECharts, Graphviz ve LaTeX işleme, fosforlu kalem notları, çoklu sekme okuma ve otomatik sürüm anlık görüntüleri.",
        editorial_lead="Not uygulamaları giderek daha fazla bulut üyeliği ve dikkat dağıtıcı bildirimler dayatırken ChengJian sakin bir alternatif sunar: her belgeyi cihazınızda tutan, grafik ve formülleri tamamen çevrimdışı işleyen yerel bir HarmonyOS Markdown masası.",
    ),
}

# ==============================================================================
# 3. CHENGJIAN / 澄笺 (`app-95`, Card 16) — Story Bundles (24 Locales)
# ==============================================================================

CHENGJIAN_STORY_I18N: dict[str, LocalizedStoryBundle] = {
    "zh-Hans": LocalizedStoryBundle(
        paragraphs=(
            "澄笺（LiteMdReader）基于 HarmonyOS ArkTS / ArkUI Stage 模型原生构建，以 GPL-3.0 完整开源，覆盖手机、平板与 2in1 电脑。它最动人的底色是「彻底的本地主权」——不设账号、不上传、不收集，所有文档与插图都稳妥安放在设备本地；书架用程序化哈希取色生成清爽三列封面，支持长按拖拽归组成原地展开的文件夹、自定义彩色标签筛选与全库上下文直达检索。",
            "点开长篇技术笔记或论文草稿，澄笺的工程含金量会立刻显现：除了多标签胶囊阅读与宽屏左右常驻抽屉（分级折叠大纲 + 荧光笔批注坐标跳转），它内置了一整套完全离线的渲染子系统——Mermaid、ECharts、Graphviz、Flowchart、Markmap、ABC 乐谱以及行内与块级 LaTeX 数学公式全都不靠联网即可渲染，还能全屏旋转捏合缩放并一键存成浅色 PNG。",
            "切进写作模式，分段实时预览与阅读页共用同一套渲染器，输入停顿约一秒便自动落盘，配合可设 1 / 5 / 10 分钟间隔的版本快照、差异对比与一键恢复，灵感与修改再也不怕意外丢失。界面采用 API 26 沉浸光感材质（uiMaterial），在五档阅读主题与「澄光 / 宣纸 / 砚青 / 竹影 / 霞笺」五款雅色之间切换，还能按需接入用户自配的 OpenAI 兼容或 Anthropic 双协议 AI 助手，在后台继续生成并将成稿直接存入书架。",
        ),
        features=(
            ("全离线图表与数学公式引擎", "无需联网即可本地渲染 Mermaid、ECharts、Graphviz、Flowchart、Markmap、ABC 乐谱与 LaTeX 公式，支持全屏缩放旋转与 PNG 导出。"),
            ("分段实时预览与版本快照", "与阅读页同源的实时预览编辑器，停顿约 1 秒自动保存，内置定时快照、差异对比一键恢复与单篇只读锁保护。"),
            ("多标签胶囊、大纲与荧光笔批注", "支持顶栏或底部悬浮胶囊多标签切换，宽屏常驻目录大纲与批注抽屉，点击高亮注释即可精准跳回原文坐标。"),
            ("GPL-3.0 零账号光感美学 + 自配 AI", "全部数据留存本机，融合 API 26 光感材质与五款中式雅色主题，并支持自配 OpenAI / Anthropic 接口后台生成文稿入架。"),
        ),
        wide_caption="澄笺在鸿蒙平板与 2in1 大屏上展开左右双抽屉：目录大纲、离线图表与荧光笔批注一目了然",
        duo_caption="手机端三列书架、底部悬浮多标签胶囊与沉浸光感主题切换",
        whisper="澄心执笔，笺上生光——当写作工具足够安静且忠于本地，思考本身便有了重量。",
    ),
    "zh-Hant": LocalizedStoryBundle(
        paragraphs=(
            "澄箋（LiteMdReader）基於 HarmonyOS ArkTS / ArkUI Stage 模型原生建構，以 GPL-3.0 完整開源，涵蓋手機、平板與 2in1 電腦。它最動人的底色是「徹底的本機主權」——不設帳號、不上傳、不收集，所有文件與插圖都穩妥安放在裝置本機；書架用程式化雜湊取色產生清爽三欄封面，支援長按拖曳歸組成原地展開的資料夾、自訂彩色標籤篩選與全庫上下文直達檢索。",
            "點開長篇技術筆記或論文草稿，澄箋的工程含金量會立刻顯現：除了多分頁膠囊閱讀與寬螢幕左右常駐抽屜（分級摺疊大綱 + 螢光筆批註座標跳轉），它內建了一整套完全離線的算繪子系統——Mermaid、ECharts、Graphviz、Flowchart、Markmap、ABC 樂譜以及行內與區塊級 LaTeX 數學公式全都不靠連網即可算繪，還能全螢幕旋轉捏合縮放並一鍵存成淺色 PNG。",
            "切進寫作模式，分段即時預覽與閱讀頁共用同一套算繪器，輸入停頓約一秒便自動寫入磁碟，配合可設 1 / 5 / 10 分鐘間隔的版本快照、差異比對與一鍵還原，靈感與修改再也不怕意外遺失。介面採用 API 26 沉浸光感材質（uiMaterial），在五檔閱讀主題與「澄光 / 宣紙 / 硯青 / 竹影 / 霞箋」五款雅色之間切換，還能按需接入使用者自配的 OpenAI 相容或 Anthropic 雙協議 AI 助手，在背景繼續生成並將成稿直接存入書架。",
        ),
        features=(
            ("全離線圖表與數學公式引擎", "無需連網即可本機算繪 Mermaid、ECharts、Graphviz、Flowchart、Markmap、ABC 樂譜與 LaTeX 公式，支援全螢幕縮放旋轉與 PNG 匯出。"),
            ("分段即時預覽與版本快照", "與閱讀頁同源的即時預覽編輯器，停頓約 1 秒自動儲存，內建定時快照、差異比對一鍵還原與單篇唯讀鎖保護。"),
            ("多分頁膠囊、大綱與螢光筆批註", "支援頂欄或底部懸浮膠囊多分頁切換，寬螢幕常駐目錄大綱與批註抽屜，點擊高光註釋即可精準跳回原文座標。"),
            ("GPL-3.0 零帳號光感美學 + 自配 AI", "全部資料留存本機，融合 API 26 光感材質與五款中式雅色主題，並支援自配 OpenAI / Anthropic 介面背景生成文稿入架。"),
        ),
        wide_caption="澄箋在鴻蒙平板與 2in1 大螢幕上展開左右雙抽屜：目錄大綱、離線圖表與螢光筆批註一目了然",
        duo_caption="手機端三欄書架、底部懸浮多分頁膠囊與沉浸光感主題切換",
        whisper="澄心執筆，箋上生光——當寫作工具足夠安靜且忠於本機，思考本身便有了重量。",
    ),
    "en-US": LocalizedStoryBundle(
        paragraphs=(
            "Built natively on HarmonyOS with ArkTS and ArkUI (Stage model) and open-sourced under GPL-3.0 across phone, tablet, and 2-in-1 PC, ChengJian starts from one uncompromising promise: every document stays strictly on your device—no mandatory accounts, no silent uploads, no tracking. Its three-column bookshelf generates clean hashed document covers, expands folders inline on drag-and-drop, and supports color-coded tags plus full-library contextual search.",
            "Open a long technical spec or research essay and its engineering depth shines immediately. Beyond numbered multi-tab capsules and wide-screen side drawers for collapsible outlines and highlighter annotations that jump straight back to exact passages, ChengJian bundles a completely offline rendering subsystem: Mermaid, ECharts, Graphviz, Flowchart, Markmap, ABC music notation, and inline or block LaTeX math all render without internet—complete with full-screen zoom, rotation, and light-background PNG export.",
            "Switch to editing and segmented live preview runs on the exact same renderer as the reader, auto-saving roughly one second after you pause alongside configurable 1-, 5-, or 10-minute version snapshots with diffing and one-tap restore. Wrapped in API 26 luminous uiMaterial glass across five reading themes and five refined palettes, it also includes an optional bring-your-own-key OpenAI or Anthropic AI assistant that generates drafts in the background and saves them straight to your shelf.",
        ),
        features=(
            ("100% Offline Diagrams & LaTeX Engine", "Renders Mermaid, ECharts, Graphviz, Flowchart, Markmap, ABC music scores, and LaTeX math fully offline with pinch-zoom, rotation, and PNG export."),
            ("Live Segmented Preview & Version Snapshots", "Shared reader-grade preview while typing, ~1-second auto-save, timed snapshots with diff/restore, and per-document read-only locks."),
            ("Multi-Tab Reading, Outlines & Highlighter", "Switch tabs from the top bar or floating bottom capsule; wide screens pin outline and annotation drawers that jump straight to exact lines."),
            ("Local-First GPL-3.0 + Optional BYOK AI", "Zero accounts or cloud lock-in, API 26 luminous material with five themes, plus optional user-configured OpenAI and Anthropic background drafting."),
        ),
        wide_caption="ChengJian on wide HarmonyOS screens: dual outline and annotation drawers beside offline diagrams",
        duo_caption="Procedural three-column shelf, floating multi-tab capsule, and serene reading themes on mobile",
        whisper="Clear mind, radiant page—when your writing studio stays quiet and local-first, deep thought takes flight.",
    ),
    "en-GB": LocalizedStoryBundle(
        paragraphs=(
            "Crafted natively on HarmonyOS with ArkTS and ArkUI under GPL-3.0 for phone, tablet, and 2-in-1 PC, ChengJian honours local data ownership completely: no account walls, no background uploads, and zero telemetry. Its three-column shelf paints distinctive procedural covers, groups files into inline expanding folders via drag-and-drop, and indexes your whole library for instant contextual search.",
            "Step into a technical paper or study draft and the offline renderer stands out at once. Alongside numbered multi-tab reading and wide-screen drawers for nested outlines and highlighter annotations that jump back to the exact line, ChengJian renders Mermaid, ECharts, Graphviz, Flowchart, Markmap, ABC notation, and LaTeX equations entirely offline—ready for full-screen zoom, rotation, and crisp PNG export.",
            "Editing pairs segmented live preview using the identical reader engine with one-second auto-save and timed version snapshots offering diff inspection and one-tap recovery. Finished with API 26 luminous uiMaterial across five reading themes, it also supports an optional bring-your-own-key OpenAI or Anthropic assistant capable of drafting in the background directly onto your bookshelf.",
        ),
        features=(
            ("Offline Technical Diagrams & LaTeX Maths", "Renders Mermaid, ECharts, Graphviz, Flowchart, Markmap, ABC scores, and LaTeX formulas offline with full-screen zoom and PNG export."),
            ("Same-Engine Live Preview & Snapshots", "Segmented real-time preview, one-second auto-save, automatic snapshots with diff restore, and individual read-only locks."),
            ("Multi-Tab Capsule, Outlines & Highlights", "Choose top tabs or a floating bottom capsule, paired with wide-screen outline and annotation drawers anchored to exact text coordinates."),
            ("GPL-3.0 Local-First & Bring-Your-Own AI", "All notes remain on-device in luminous API 26 styling, with optional self-configured OpenAI or Anthropic background document generation."),
        ),
        wide_caption="ChengJian on HarmonyOS tablets and 2-in-1s: outline, offline diagrams, and highlight notes side by side",
        duo_caption="Three-column library, compact multi-tab capsule, and eye-friendly reading themes on phone",
        whisper="When a writing desk stays genuinely calm and strictly local, ideas settle cleanly onto the page.",
    ),
    "ja-JP": LocalizedStoryBundle(
        paragraphs=(
            "ChengJian は HarmonyOS の ArkTS / ArkUI Stage モデルでネイティブ開発され、GPL-3.0 で全ソース公開されている Markdown 執筆・読書アプリです。スマホ・タブレット・2in1 に対応し、アカウント登録もクラウド送信も一切不要。本棚では文書ごとに自動配色された3列表紙が並び、ドラッグによるインラインフォルダ整理、色付きタグ、全文コンテキスト検索が軽快に動きます。",
            "長文の技術資料や論文メモを開くと、その完成度が際立ちます。番号付きマルチタブや大画面の常駐アウトライン・注釈ドロワーに加え、Mermaid・ECharts・Graphviz・Flowchart・Markmap・ABC 楽譜・LaTeX 数式をすべて完全オフラインで描画可能。図表は全画面で回転・ピンチ拡大でき、白背景の PNG として書き出せます。",
            "執筆モードでは読書画面と同一エンジンによる段落リアルタイムプレビューを採用し、入力停止から約1秒で自動保存。1・5・10分間隔の自動スナップショットと差分比較・ワンタップ復元も備えます。API 26 の光感マテリアル（uiMaterial）による5種のテーマに加え、自前 API キーで OpenAI 互換／Anthropic の AI アシスタントを接続し、バックグラウンド生成した記事をそのまま本棚へ保存できます。",
        ),
        features=(
            ("完全オフラインの図表＆LaTeX 数式描画", "Mermaid・ECharts・Graphviz・Flowchart・Markmap・ABC 楽譜・LaTeX 数式をオフライン描画し、拡大回転や PNG 保存に対応。"),
            ("同源リアルタイムプレビュー＆履歴復元", "読書と同じ描画器で段落プレビューしつつ約1秒で自動保存。定期スナップショットの差分確認や文書ごとの読み取り専用ロックも搭載。"),
            ("マルチタブ・目次アウトライン・蛍光ペン注釈", "上部または下部フローティングタブ切替に対応し、大画面では目次と注釈ドロワーから本文位置へ即ジャンプできます。"),
            ("GPL-3.0 ローカル完結＆持ち込み AI 連携", "端末内完結の安心設計と API 26 光感テーマに加え、独自設定の OpenAI / Anthropic API でバックグラウンド執筆にも対応。"),
        ),
        wide_caption="大画面 HarmonyOS での ChengJian：目次アウトライン、オフライン図表、蛍光ペン注釈を一望",
        duo_caption="3列本棚、下部フローティングタブ、目に優しい5種の読書テーマ",
        whisper="静かで端末内に完結する執筆環境こそ、深い思考をそのまま言葉に変えてくれます。",
    ),
    "ko-KR": LocalizedStoryBundle(
        paragraphs=(
            "ChengJian은 HarmonyOS ArkTS/ArkUI Stage 모델로 네이티브 개발되어 GPL-3.0으로 완전 공개된 Markdown 글쓰기·독서 스튜디오입니다. 폰·태블릿·2in1을 지원하며 계정이나 클라우드 업로드 없이 모든 문서를 기기에 보관합니다. 문서명 기반의 3열 서가, 드래그 폴더 묶기, 색상 태그, 전체 문서 문맥 검색까지 정갈하게 담아냈습니다.",
            "긴 기술 문서나 학습 노트를 열면 진가가 드러납니다. 멀티탭 캡슐 전환과 대화면 좌우 상시 서랍(접이식 목차 + 형광펜 주석 위치 점프)은 물론, Mermaid, ECharts, Graphviz, Flowchart, Markmap, ABC 악보, LaTeX 수식을 모두 완전 오프라인으로 렌더링하며 전체 화면 회전·확대 후 PNG로 저장할 수 있습니다.",
            "편집 모드에서는 독서 뷰와 동일한 엔진으로 실시간 문단 미리보기를 제공하고, 입력을 멈추면 약 1초 만에 자동 저장됩니다. 1·5·10분 간격 자동 스냅샷과 차이 비교 복원, 문서별 읽기 전용 잠금까지 지원합니다. API 26 광감 재질(uiMaterial) 기반 5가지 테마에 더해 사용자가 직접 설정하는 OpenAI 호환·Anthropic AI 어시스턴트로 백그라운드 문서를 생성해 서가에 바로 저장할 수도 있습니다.",
        ),
        features=(
            ("100% 오프라인 도표·수식 렌더링", "인터넷 없이 Mermaid, ECharts, Graphviz, Flowchart, Markmap, ABC 악보와 LaTeX 수식을 렌더링하고 전체 화면 확대 및 PNG 내보내기를 지원합니다."),
            ("실시간 문단 미리보기 & 버전 스냅샷", "읽기 화면과 같은 렌더러로 즉시 미리보기를 제공하며 약 1초 자동 저장, 주기적 스냅샷 비교 복원, 읽기 전용 잠금을 갖췄습니다."),
            ("멀티탭 캡슐 · 목차 · 형광펜 주석", "상단 바 또는 하단 플로팅 캡슐 탭을 선택할 수 있고, 대화면 목차·주석 서랍에서 원문 좌표로 바로 이동합니다."),
            ("GPL-3.0 로컬 우선 + 사용자 설정 AI", "계정 없는 로컬 저장, API 26 광감 테마 5종과 함께 직접 등록한 OpenAI·Anthropic API로 백그라운드 초안 작성을 지원합니다."),
        ),
        wide_caption="대화면 HarmonyOS에서의 ChengJian: 목차 서랍, 오프라인 도표, 형광펜 주석이 한 화면에",
        duo_caption="모바일 3열 서가, 하단 플로팅 멀티탭 캡슐, 편안한 5가지 읽기 테마",
        whisper="글쓰기 도구가 고요하고 온전히 내 기기에 머물 때, 생각은 비로소 깊은 무게를 얻습니다.",
    ),
    "fr-FR": LocalizedStoryBundle(
        paragraphs=(
            "Conçu nativement en ArkTS / ArkUI pour HarmonyOS et entièrement libre sous GPL-3.0 sur mobile, tablette et 2-en-1, ChengJian repose sur un principe ferme : vos écrits restent sur votre appareil, sans compte obligatoire ni télémétrie. Sa bibliothèque à trois colonnes génère des couvertures élégantes, regroupe vos fichiers en dossiers par glisser-déposer et propose des étiquettes colorées ainsi qu'une recherche contextuelle globale.",
            "Sur un document technique ou un long essai, sa richesse impressionne : lecture multi-onglets en capsules numérotées, panneaux latéraux fixes sur grand écran pour le sommaire pliable et les annotations au surligneur qui ramènent au passage exact, et surtout un moteur de rendu totalement hors ligne pour Mermaid, ECharts, Graphviz, Flowchart, Markmap, partitions ABC et formules LaTeX, exportables en PNG.",
            "Côté écriture, l'aperçu segmenté en temps réel partage exactement le même moteur que le lecteur, sauvegarde automatiquement après une seconde de pause et conserve des instantanés versionnés avec comparaison et restauration en un geste. Habillé du matériau lumineux API 26 uiMaterial en cinq thèmes, il intègre aussi un assistant IA optionnel compatible OpenAI et Anthropic avec vos propres clés API.",
        ),
        features=(
            ("Diagrammes et formules LaTeX 100 % hors ligne", "Affiche sans réseau Mermaid, ECharts, Graphviz, Flowchart, Markmap, partitions ABC et maths LaTeX avec zoom plein écran et export PNG."),
            ("Aperçu direct et instantanés automatiques", "Même moteur d'aperçu qu'en lecture, sauvegarde automatique en une seconde, historique par snapshots avec diff et verrouillage en lecture seule."),
            ("Multi-onglets, sommaire et surligneur précis", "Barre d'onglets en haut ou capsule flottante en bas, avec tiroirs de plan et d'annotations sur grand écran pointant vers la ligne exacte."),
            ("GPL-3.0 local et assistant IA à clé libre", "Zéro compte imposé, matériau lumineux API 26 en cinq ambiances et génération IA en arrière-plan via votre propre API OpenAI ou Anthropic."),
        ),
        wide_caption="ChengJian sur grand écran HarmonyOS : plan, diagrammes hors ligne et annotations côte à côte",
        duo_caption="Bibliothèque à trois colonnes, capsule multi-onglets et thèmes de lecture lumineux sur mobile",
        whisper="Quand l'outil d'écriture reste silencieux et fidèle au local, la pensée retrouve toute sa clarté.",
    ),
    "de-DE": LocalizedStoryBundle(
        paragraphs=(
            "ChengJian wurde nativ mit ArkTS und ArkUI für HarmonyOS entwickelt, steht vollständig unter GPL-3.0 und deckt Smartphone, Tablet und 2-in-1 ab. Sein Fundament ist kompromisslose lokale Datenhoheit: kein Konto, keine Uploads, kein Tracking. Das dreispaltige Bücherregal erzeugt farbige Cover, ordnet Dokumente per Drag-and-drop in aufklappbare Ordner und durchsucht die gesamte Bibliothek blitzschnell im Kontext.",
            "Bei technischen Spezifikationen oder langen Entwürfen zeigt sich die ganze Stärke: nummerierte Multi-Tab-Kapseln, feste Seitenleisten auf großen Bildschirmen für Gliederung und Textmarker-Notizen mit exaktem Rücksprung sowie ein komplett offline arbeitender Renderer für Mermaid, ECharts, Graphviz, Flowchart, Markmap, ABC-Noten und LaTeX-Formeln – inklusive Vollbild-Zoom, Drehung und PNG-Export.",
            "Beim Schreiben nutzt die abschnittsweise Live-Vorschau exakt denselben Renderer wie der Lesemodus, speichert nach rund einer Sekunde Pause automatisch und erstellt zeitgesteuerte Snapshots samt Diff-Ansicht und Wiederherstellung. Das lichtdurchlässige API-26-Material (uiMaterial) bietet fünf Lesethemen und auf Wunsch einen selbst konfigurierten OpenAI- oder Anthropic-Assistenten für Hintergrundentwürfe.",
        ),
        features=(
            ("Komplette Offline-Diagramme & LaTeX-Engine", "Rendert Mermaid, ECharts, Graphviz, Flowchart, Markmap, ABC-Noten und LaTeX-Formeln ohne Internet samt Zoom, Rotation und PNG-Export."),
            ("Live-Vorschau & automatische Snapshots", "Identischer Renderer in Editor und Leser, Autosave nach einer Sekunde, Snapshot-Diff-Wiederherstellung und Schreibschutz pro Dokument."),
            ("Multi-Tab-Kapsel, Gliederung & Textmarker", "Tabs oben oder als schwebende Kapsel unten; breite Displays pinnen Inhaltsverzeichnis und Markierungen mit direktem Textsprung."),
            ("GPL-3.0 lokal-first & optionale BYOK-KI", "Keine Kontopflicht, lichtdurchlässiges API-26-Design in fünf Themen sowie optionale OpenAI- und Anthropic-Integration mit eigenem API-Schlüssel."),
        ),
        wide_caption="ChengJian auf großen HarmonyOS-Displays: Gliederung, Offline-Diagramme und Notizen im Blick",
        duo_caption="Dreispaltiges Regal, schwebende Multi-Tab-Kapsel und augenschonende Themen auf dem Smartphone",
        whisper="Bleibt ein Schreibwerkzeug still und ganz auf dem eigenen Gerät, gewinnt jeder Gedanke an Tiefe.",
    ),
    "es-ES": LocalizedStoryBundle(
        paragraphs=(
            "Desarrollado de forma nativa para HarmonyOS con ArkTS y ArkUI y publicado íntegro bajo licencia GPL-3.0 en móvil, tablet y 2-en-1, ChengJian parte de una promesa rotunda: todos tus textos permanecen en tu dispositivo, sin cuentas obligatorias ni recopilación de datos. Su estantería de tres columnas genera portadas automáticas, agrupa archivos en carpetas desplegables al arrastrar y permite buscar en toda la biblioteca con contexto.",
            "Al abrir apuntes técnicos o borradores extensos deslumbra su motor técnico: lectura en varias pestañas, paneles laterales fijos en pantalla grande para el índice desplegable y anotaciones con subrayador que regresan a la línea exacta, además de renderizado totalmente sin conexión para Mermaid, ECharts, Graphviz, Flowchart, Markmap, partituras ABC y fórmulas LaTeX exportables a PNG.",
            "En edición, la vista previa segmentada comparte exactamente el mismo motor del lector, guarda automáticamente tras un segundo de pausa y crea instantáneas periódicas con comparación y restauración en un toque. Vestido con el material luminoso API 26 uiMaterial en cinco temas, permite añadir opcionalmente tu propia clave de OpenAI o Anthropic para generar borradores en segundo plano directos a la estantería.",
        ),
        features=(
            ("Gráficos y fórmulas LaTeX 100 % offline", "Renderiza sin conexión Mermaid, ECharts, Graphviz, Flowchart, Markmap, notación ABC y matemáticas LaTeX con zoom, rotación y exportación PNG."),
            ("Vista previa en vivo e instantáneas automáticas", "Mismo motor en lectura y edición, autoguardado en 1 segundo, historial de copias con diferencias y bloqueo de solo lectura por documento."),
            ("Multipestaña, índice y subrayador preciso", "Alterna entre barra superior o cápsula flotante inferior; en pantallas amplias mantiene fijos el esquema y las notas con salto exacto."),
            ("GPL-3.0 local y asistente IA con tu propia clave", "Sin cuentas ni nube obligatoria, material luminoso API 26 en cinco temas y asistente opcional OpenAI / Anthropic en segundo plano."),
        ),
        wide_caption="ChengJian en pantallas grandes HarmonyOS: esquema, diagramas sin conexión y notas subrayadas",
        duo_caption="Estantería de tres columnas, cápsula multipestaña y temas serenos en el móvil",
        whisper="Cuando tu mesa de escritura guarda silencio y respeta tus archivos locales, pensar con claridad resulta natural.",
    ),
    "es-419": LocalizedStoryBundle(
        paragraphs=(
            "Construido de forma nativa para HarmonyOS con ArkTS y ArkUI bajo licencia GPL-3.0 para celular, tablet y 2-en-1, ChengJian defiende la soberanía total de tus notas: sin cuentas, sin subidas ocultas y sin rastreo. Su biblioteca de tres columnas crea portadas ordenadas, agrupa documentos en carpetas al arrastrarlos y ofrece etiquetas de color junto con búsqueda contextual en toda tu colección.",
            "Con apuntes técnicos o textos largos muestra todo su potencial: lectura con múltiples pestañas, paneles laterales fijos en pantallas grandes para el índice y las notas con resaltador que saltan directo a la línea original, y un motor completamente offline para Mermaid, ECharts, Graphviz, Flowchart, Markmap, partituras ABC y fórmulas LaTeX con zoom en pantalla completa y exportación a PNG.",
            "Al escribir, la vista previa por bloques usa el mismo renderizador que el modo lectura, guarda solo tras un segundo de pausa y mantiene respaldos automáticos con comparación de cambios y restauración rápida. Con material luminoso API 26 en cinco temas, también ofrece un asistente IA opcional compatible con OpenAI y Anthropic configurado con tu propia API para guardar borradores en tu biblioteca.",
        ),
        features=(
            ("Diagramas y LaTeX totalmente sin internet", "Renderiza Mermaid, ECharts, Graphviz, Flowchart, Markmap, música ABC y fórmulas LaTeX sin conexión, con zoom, giro y guardado en PNG."),
            ("Edición con vista previa real y respaldos", "Mismo motor de lectura al editar, autoguardado al segundo, instantáneas automáticas con historial de cambios y modo solo lectura por archivo."),
            ("Pestañas múltiples, esquema y resaltador", "Barra superior o cápsula inferior flotante; en tablets y 2-en-1 fija el índice y tus notas subrayadas para volver al punto exacto."),
            ("GPL-3.0 local-first e IA opcional con tu clave", "Todos los documentos quedan en tu equipo, con diseño luminoso API 26 y opción de conectar OpenAI o Anthropic en segundo plano."),
        ),
        wide_caption="ChengJian en tablet y 2-en-1 HarmonyOS: índice lateral, gráficos offline y notas destacadas",
        duo_caption="Estantería de tres columnas, cápsula flotante de pestañas y temas cómodos para leer",
        whisper="Cuando el lugar donde escribes es tranquilo y cien por ciento tuyo, cada idea encuentra su forma.",
    ),
    "it-IT": LocalizedStoryBundle(
        paragraphs=(
            "Sviluppato nativamente per HarmonyOS in ArkTS e ArkUI con codice libero GPL-3.0 su telefono, tablet e 2-in-1, ChengJian nasce da una scelta chiara: ogni documento resta sul tuo dispositivo, senza account, upload o tracciamento. La libreria a tre colonne genera copertine pulite, crea cartelle espandibili trascinando i file e offre etichette colorate con ricerca contestuale su tutto l'archivio.",
            "Aprendo appunti tecnici o bozze lunghe emerge la sua profondità: schede multiple numerate, cassetti laterali fissi sugli schermi ampi per indice e annotazioni evidenziate che riportano esattamente al passaggio originale, oltre a un motore completamente offline per Mermaid, ECharts, Graphviz, Flowchart, Markmap, notazione ABC e formule LaTeX esportabili in PNG.",
            "In scrittura l'anteprima segmentata in tempo reale condivide lo stesso renderer della lettura, salva automaticamente dopo circa un secondo di pausa e registra snapshot periodici con confronto differenze e ripristino rapido. Rifinito con materiale luminoso API 26 in cinque temi, integra anche un assistente IA opzionale OpenAI o Anthropic configurabile con le tue chiavi per creare bozze in background.",
        ),
        features=(
            ("Grafici e formule LaTeX 100% offline", "Renderizza senza rete Mermaid, ECharts, Graphviz, Flowchart, Markmap, spartiti ABC e matematica LaTeX con zoom, rotazione ed export PNG."),
            ("Anteprima live e snapshot automatici", "Stesso motore tra lettura e scrittura, salvataggio automatico in un secondo, cronologia con diff e blocco sola lettura per documento."),
            ("Multi-scheda, indice ed evidenziatore preciso", "Schede in alto o in capsula flottante in basso; su schermi grandi indice e note restano visibili con salto diretto al testo."),
            ("GPL-3.0 locale e IA opzionale con tua chiave", "Zero account o cloud imposti, estetica luminosa API 26 in cinque temi e supporto opzionale a OpenAI e Anthropic in background."),
        ),
        wide_caption="ChengJian su schermi grandi HarmonyOS: indice, diagrammi offline e note evidenziate insieme",
        duo_caption="Libreria a tre colonne, capsula multi-scheda e temi riposanti su smartphone",
        whisper="Quando lo strumento di scrittura resta silenzioso e fedele ai tuoi file locali, pensare scorre senza sforzo.",
    ),
    "nl-NL": LocalizedStoryBundle(
        paragraphs=(
            "ChengJian is native gebouwd voor HarmonyOS met ArkTS en ArkUI onder GPL-3.0 voor telefoon, tablet en 2-in-1 en houdt vast aan volledige lokale controle: geen account, geen uploads en geen tracking. De boekenplank met drie kolommen maakt automatische omslagen, laat je mappen vormen door te slepen en doorzoekt je volledige bibliotheek razendsnel met context.",
            "Bij technische documentatie of lange teksten valt de diepgang direct op: genummerde tabbladen, vaste zijpanelen op grote schermen voor inhoudsopgave en gemarkeerde notities die meteen naar de juiste regel springen, plus een volledig offline renderengine voor Mermaid, ECharts, Graphviz, Flowchart, Markmap, ABC-muzieknotatie en LaTeX-formules met volledig scherm, rotatie en PNG-export.",
            "Tijdens het schrijven gebruikt de live voorbeeldweergave exact dezelfde renderer als de leesmodus, slaat na ongeveer één seconde pauze automatisch op en bewaart tijdgestuurde snapshots met diff-weergave en herstel in één tik. Afgewerkt met API 26 lichtgevend uiMaterial in vijf thema's, inclusief een optionele eigen-sleutel OpenAI- of Anthropic-assistent die op de achtergrond concepten direct op je plank opslaat.",
        ),
        features=(
            ("100% offline diagrammen & LaTeX-engine", "Rendert Mermaid, ECharts, Graphviz, Flowchart, Markmap, ABC-notatie en LaTeX-wiskunde zonder internet, met zoom en PNG-export."),
            ("Live voorbeeld & automatische snapshots", "Eenzelfde renderer bij lezen en typen, opslaan na één seconde, snapshot-diff herstel en alleen-lezen vergrendeling per document."),
            ("Multitab-capsule, overzicht & markeerstift", "Kies tabbladen bovenin of een zwevende onderste capsule; brede schermen pinnen inhoudsopgave en notities met directe sprong."),
            ("GPL-3.0 lokaal eerst + optionele BYOK-AI", "Geen verplicht account, vijf lichtgevende API 26-thema's en optionele OpenAI- of Anthropic-koppeling met eigen API-sleutel."),
        ),
        wide_caption="ChengJian op grote HarmonyOS-schermen: inhoudsopgave, offline grafieken en markeringen naast elkaar",
        duo_caption="Driekoloms boekenplank, zwevende tabcapsule en rustige leesthema's op mobiel",
        whisper="Wanneer je schrijfplek stil en volledig lokaal blijft, krijgen goede gedachten vanzelf de ruimte.",
    ),
    "pt-PT": LocalizedStoryBundle(
        paragraphs=(
            "Construído nativamente para HarmonyOS em ArkTS e ArkUI e aberto sob GPL-3.0 para telemóvel, tablet e 2-em-1, o ChengJian assenta numa regra simples: todos os textos ficam no seu equipamento, sem contas obrigatórias nem recolha de dados. A estante de três colunas gera capas automáticas, organiza pastas ao arrastar e pesquisa toda a biblioteca com contexto imediato.",
            "Em notas técnicas ou ensaios longos destaca-se de imediato: leitura em vários separadores, painéis laterais fixos em ecrãs largos para índice e anotações sublinhadas com regresso exato à linha original, além de renderização totalmente offline de Mermaid, ECharts, Graphviz, Flowchart, Markmap, partituras ABC e fórmulas LaTeX exportáveis em PNG.",
            "Ao escrever, a pré-visualização segmentada usa exatamente o mesmo motor da leitura, guarda automaticamente após cerca de um segundo de pausa e cria cópias periódicas com comparação de alterações e restauro num toque. Com material luminoso API 26 em cinco temas, inclui ainda um assistente IA opcional compatível com OpenAI e Anthropic através das suas próprias chaves.",
        ),
        features=(
            ("Diagramas e fórmulas LaTeX 100% offline", "Renderiza sem ligação Mermaid, ECharts, Graphviz, Flowchart, Markmap, notação ABC e matemática LaTeX com zoom e exportação PNG."),
            ("Pré-visualização em direto e cópias de versão", "Mesmo motor na leitura e edição, gravação automática num segundo, histórico com diferenças e bloqueio só de leitura por documento."),
            ("Vários separadores, índice e sublinhados", "Separadores no topo ou cápsula flutuante inferior; em ecrãs largos fixa o índice e as anotações com salto direto ao texto."),
            ("GPL-3.0 local e IA opcional com chave própria", "Sem contas nem nuvem obrigatória, material luminoso API 26 em cinco temas e geração em segundo plano via OpenAI ou Anthropic."),
        ),
        wide_caption="ChengJian em ecrãs largos HarmonyOS: índice, gráficos offline e anotações lado a lado",
        duo_caption="Estante de três colunas, cápsula de separadores e temas de leitura confortáveis",
        whisper="Quando o espaço de escrita permanece calmo e fiel aos seus ficheiros locais, o pensamento flui com clareza.",
    ),
    "pt-BR": LocalizedStoryBundle(
        paragraphs=(
            "Feito nativamente para HarmonyOS em ArkTS e ArkUI e aberto sob licença GPL-3.0 para celular, tablet e 2-em-1, o ChengJian parte de uma regra inegociável: tudo fica no seu aparelho, sem conta obrigatória, sem envio oculto e sem rastreamento. Sua estante em três colunas gera capas automáticas, cria pastas ao arrastar documentos e busca em toda a biblioteca mostrando o contexto exato.",
            "Em anotações técnicas ou textos longos o diferencial salta aos olhos: leitura em múltiplas abas, painéis laterais fixos nas telas grandes para sumário e destaques com marca-texto que levam de volta à linha exata, além de renderização totalmente offline para Mermaid, ECharts, Graphviz, Flowchart, Markmap, partituras ABC e equações LaTeX prontas para zoom e exportação em PNG.",
            "Na escrita, a prévia segmentada em tempo real usa o mesmo motor do leitor, salva automaticamente após cerca de um segundo de pausa e guarda snapshots periódicos com comparação de mudanças e restauração em um toque. Com material luminoso API 26 em cinco temas, também traz um assistente de IA opcional compatível com OpenAI e Anthropic configurado com sua própria chave.",
        ),
        features=(
            ("Gráficos e fórmulas LaTeX 100% offline", "Renderiza sem internet Mermaid, ECharts, Graphviz, Flowchart, Markmap, notação ABC e matemática LaTeX com zoom, rotação e exportação PNG."),
            ("Prévia em tempo real e snapshots automáticos", "Mesmo motor na leitura e edição, salvamento automático em 1 segundo, histórico com diff e trava somente leitura por documento."),
            ("Múltiplas abas, sumário e marca-texto preciso", "Abas no topo ou cápsula flutuante inferior; telas largas fixam sumário e anotações com salto direto para o trecho exato."),
            ("GPL-3.0 local-first e IA opcional com sua chave", "Sem conta nem nuvem obrigatória, estética luminosa API 26 em cinco temas e geração em segundo plano via OpenAI ou Anthropic."),
        ),
        wide_caption="ChengJian em tablets e 2-em-1 HarmonyOS: sumário, diagramas offline e anotações integrados",
        duo_caption="Estante em três colunas, cápsula flutuante de abas e temas confortáveis no celular",
        whisper="Quando a ferramenta de escrita é silenciosa e inteiramente sua, pensar com profundidade volta a ser natural.",
    ),
    "ar": LocalizedStoryBundle(
        paragraphs=(
            "بُني ChengJian أصلياً لنظام HarmonyOS بلغة ArkTS وArkUI وبترخيص GPL-3.0 مفتوح المصدر للهاتف واللوحي وحواسيب 2-في-1، انطلاقاً من مبدأ راسخ: تبقى كل مستنداتك على جهازك فقط، بلا حسابات إلزامية ولا رفع خفي ولا تتبع. ينشئ الرف ذو الأعمدة الثلاثة أغلفة أنيقة تلقائياً، ويدعم تجميع المجلدات بالسحب والإفلات، والوسوم الملونة، والبحث الفوري عبر المكتبة كاملة.",
            "عند فتح مستند تقني طويل تتجلى قوته الهندسية فوراً: قراءة متعددة التبويبات مع أدراج جانبية ثابتة على الشاشات الواسعة للفهرس والملاحظات المظللة التي تعيدك إلى السطر الدقيق، إلى جانب محرّك عرض يعمل دون إنترنت بالكامل لـ Mermaid وECharts وGraphviz وFlowchart وMarkmap ونوتات ABC ومعادلات LaTeX مع التكبير والتدوير والتصدير بصيغة PNG.",
            "وفي وضع الكتابة تعتمد المعاينة الحية المجزأة نفس محرّك القراءة مع حفظ تلقائي بعد ثانية من التوقف، ولقطات إصدار دورية تتيح المقارنة والاستعادة بنقرة واحدة. وبخامة API 26 المضيئة وخمسة سمات مريحة للعين، يتيح أيضاً ربط مساعد ذكاء اصطناعي اختياري بمفاتيح OpenAI أو Anthropic الخاصة بك لتوليد مسودات في الخلفية وحفظها مباشرة في الرف.",
        ),
        features=(
            ("مخططات ومعادلات LaTeX دون إنترنت بالكامل", "يعرض Mermaid وECharts وGraphviz وFlowchart وMarkmap ونوتات ABC ومعادلات LaTeX محلياً مع تكبير ملء الشاشة وتصدير PNG."),
            ("معاينة حية ولقطات إصدار تلقائية", "نفس محرّك العرض أثناء الكتابة، وحفظ تلقائي خلال ثانية، ومقارنة فروق اللقطات مع استعادة فورية وقفل قراءة فقط لكل مستند."),
            ("تبويبات متعددة وفهرس وتظليل دقيق", "اختر شريط التبويبات العلوي أو الكبسولة العائمة السفلية مع أدراج الفهرس والتعليقات على الشاشات الكبيرة للقفز المباشر للنص."),
            ("محلي بالكامل GPL-3.0 ومساعد ذكي اختياري", "بلا حسابات أو سحابة مفروضة، وخامة API 26 المضيئة بخمسة سمات، مع دعم اختياري لواجهات OpenAI وAnthropic عبر مفاتيحك الخاصة."),
        ),
        wide_caption="ChengJian على شاشات HarmonyOS الواسعة: الفهرس والمخططات المحلية والملاحظات المظللة جنباً إلى جنب",
        duo_caption="رف بثلاثة أعمدة وكبسولة تبويبات عائمة وسمات قراءة هادئة على الهاتف",
        whisper="عندما يظل مكتب الكتابة هادئاً ومحلياً بالكامل، تتدفق الأفكار العميقة بصفاء واتزان.",
    ),
    "id-ID": LocalizedStoryBundle(
        paragraphs=(
            "Dibangun native untuk HarmonyOS memakai ArkTS dan ArkUI serta terbuka penuh di bawah GPL-3.0 untuk ponsel, tablet, dan 2-in-1, ChengJian memegang prinsip kuat: semua dokumen tetap berada di perangkatmu tanpa akun wajib, tanpa unggahan tersembunyi, dan tanpa pelacakan. Rak tiga kolomnya menghasilkan sampul rapi otomatis, mendukung seret-lepas untuk membuat folder, tag warna, dan pencarian kontekstual menyeluruh.",
            "Saat membuka catatan teknis panjang, keunggulannya langsung terlihat: baca multi-tab, laci samping tetap di layar lebar untuk daftar isi dan catatan stabilo yang melompat tepat ke baris asalnya, serta mesin render sepenuhnya offline untuk Mermaid, ECharts, Graphviz, Flowchart, Markmap, notasi musik ABC, dan rumus LaTeX lengkap dengan zoom layar penuh serta ekspor PNG.",
            "Di mode menulis, pratinjau langsung per segmen memakai renderer yang sama persis dengan pembaca, menyimpan otomatis sekitar satu detik setelah jeda ketik, dan menyiapkan snapshot berkala dengan perbandingan perubahan serta pemulihan sekali ketuk. Dibalut material bercahaya API 26 dalam lima tema, tersedia pula asisten AI opsional OpenAI atau Anthropic memakai kunci API milikmu sendiri.",
        ),
        features=(
            ("Diagram & Rumus LaTeX 100% Offline", "Merender Mermaid, ECharts, Graphviz, Flowchart, Markmap, notasi ABC, dan matematika LaTeX tanpa internet dengan zoom penuh serta ekspor PNG."),
            ("Pratinjau Langsung & Snapshot Otomatis", "Renderer seragam antara baca dan tulis, simpan otomatis 1 detik, riwayat snapshot dengan diff/pulihkan, serta kunci baca-saja per dokumen."),
            ("Multi-Tab, Daftar Isi & Stabilo Presisi", "Pilih tab atas atau kapsul mengambang bawah; layar lebar menyematkan laci garis besar dan catatan yang melompat tepat ke sumber teks."),
            ("GPL-3.0 Lokal Utama + AI Opsional Kunci Sendiri", "Tanpa akun atau cloud wajib, material cahaya API 26 lima tema, plus dukungan opsional OpenAI dan Anthropic di latar belakang."),
        ),
        wide_caption="ChengJian di layar lebar HarmonyOS: daftar isi, diagram offline, dan sorotan catatan berdampingan",
        duo_caption="Rak tiga kolom, kapsul multi-tab mengambang, dan tema baca nyaman di ponsel",
        whisper="Ketika ruang menulismu tenang dan sepenuhnya berada di perangkat sendiri, gagasan mengalir lebih jernih.",
    ),
    "vi-VN": LocalizedStoryBundle(
        paragraphs=(
            "Được xây dựng thuần bản địa cho HarmonyOS bằng ArkTS và ArkUI theo giấy phép GPL-3.0 trên điện thoại, máy tính bảng và 2-trong-1, ChengJian giữ vững cam kết dữ liệu tại máy: không tài khoản, không tải lên, không theo dõi. Kệ sách ba cột tự tạo bìa trang nhã, kéo thả gom thư mục mở tại chỗ, gắn thẻ màu và tìm kiếm toàn thư viện kèm ngữ cảnh.",
            "Mở một tài liệu kỹ thuật dài, sức mạnh của ứng dụng lập tức hiện rõ: đọc nhiều thẻ gọn gàng, hai ngăn bên cố định trên màn hình lớn cho mục lục và ghi chú tô sáng nhảy đúng vị trí câu gốc, cùng hệ thống dựng hình hoàn toàn ngoại tuyến cho Mermaid, ECharts, Graphviz, Flowchart, Markmap, khuông nhạc ABC và công thức LaTeX hỗ trợ phóng to toàn màn hình và xuất PNG.",
            "Khi soạn thảo, khung xem trước theo đoạn dùng chung đúng bộ kết xuất của trang đọc, tự động lưu sau khoảng một giây ngừng gõ và lưu ảnh chụp phiên bản định kỳ cho phép so sánh khác biệt và khôi phục tức thì. Kết hợp chất liệu ánh sáng API 26 với năm chủ đề dịu mắt, ChengJian còn hỗ trợ tùy chọn trợ lý AI OpenAI hoặc Anthropic bằng khóa API riêng để viết nháp chạy nền lưu thẳng lên kệ.",
        ),
        features=(
            ("Biểu đồ & công thức LaTeX 100% ngoại tuyến", "Hiển thị không cần mạng Mermaid, ECharts, Graphviz, Flowchart, Markmap, nhạc ABC và công thức LaTeX kèm phóng to xoay ngang và xuất PNG."),
            ("Xem trước trực tiếp & ảnh chụp phiên bản", "Dùng chung bộ dựng hình với trình đọc, tự lưu sau 1 giây, so sánh khác biệt ảnh chụp khôi phục một chạm và khóa chỉ đọc từng bài."),
            ("Đa thẻ, mục lục & tô sáng nhảy đúng dòng", "Chọn thanh thẻ trên cùng hoặc viên nang nổi bên dưới; màn hình rộng ghim sẵn mục lục và danh sách ghi chú trỏ chính xác về đoạn gốc."),
            ("GPL-3.0 thuần cục bộ + AI tùy chọn khóa riêng", "Không ép đăng nhập đám mây, chất liệu ánh sáng API 26 với năm chủ đề và hỗ trợ cấu hình API OpenAI / Anthropic tạo tài liệu chạy nền."),
        ),
        wide_caption="ChengJian trên màn hình lớn HarmonyOS: mục lục, biểu đồ ngoại tuyến và ghi chú tô sáng song hành",
        duo_caption="Kệ tài liệu ba cột, viên nang đa thẻ nổi và các chủ đề đọc dịu mắt trên điện thoại",
        whisper="Khi công cụ viết đủ tĩnh lặng và hoàn toàn thuộc về thiết bị của bạn, suy nghĩ sâu sẽ tự nhiên thành hình.",
    ),
    "th-TH": LocalizedStoryBundle(
        paragraphs=(
            "ChengJian พัฒนาแบบเนทีฟสำหรับ HarmonyOS ด้วย ArkTS และ ArkUI ภายใต้สัญญาอนุญาต GPL-3.0 ครบทั้งมือถือ แท็บเล็ต และพีซี 2-in-1 โดยยึดหลักความเป็นส่วนตัวเต็มร้อย: ไม่ต้องมีบัญชี ไม่อัปโหลด และไม่เก็บข้อมูล ชั้นหนังสือ 3 คอลัมน์สร้างปกเอกสารให้อัตโนมัติ ลากจัดกลุ่มเป็นโฟลเดอร์ได้ทันที พร้อมแท็กสีและค้นหาทั่วคลังแบบเห็นบริบท",
            "เมื่อเปิดบันทึกวิชาการหรืองานเขียนยาว ๆ ความเหนือชั้นก็โดดเด่นทันที ทั้งการอ่านหลายแท็บ ลิ้นชักข้างบนจอใหญ่สำหรับสารบัญและไฮไลต์โน้ตที่แตะกระโดดกลับไปยังบรรทัดเดิมอย่างแม่นยำ พร้อมระบบเรนเดอร์ออฟไลน์เต็มรูปแบบสำหรับ Mermaid, ECharts, Graphviz, Flowchart, Markmap, โน้ตเพลง ABC และสมการ LaTeX ที่ซูมเต็มจอและบันทึกเป็น PNG ได้",
            "ในโหมดแก้ไข พรีวิวแบบแบ่งช่วงใช้เอนจินเดียวกับหน้าอ่าน บันทึกอัตโนมัติในราว 1 วินาทีหลังหยุดพิมพ์ พร้อมสแนปช็อตเวอร์ชันตั้งเวลาได้สำหรับเทียบความต่างและกู้คืนในแตะเดียว ผสานวัสดุแสง API 26 ที่มีให้เลือก 5 ธีม และรองรับผู้ช่วย AI แบบตั้งค่าคีย์ OpenAI หรือ Anthropic เองเพื่อสร้างเอกสารเบื้องหลังลงชั้นได้ทันที",
        ),
        features=(
            ("แผนภาพและสูตร LaTeX ออฟไลน์ 100%", "เรนเดอร์ Mermaid, ECharts, Graphviz, Flowchart, Markmap, โน้ต ABC และสูตร LaTeX โดยไม่ต้องต่อเน็ต พร้อมซูมเต็มจอและส่งออก PNG"),
            ("พรีวิวสดเอนจินเดียวกับหน้าอ่านและสแนปช็อต", "เห็นผลจริงขณะพิมพ์ บันทึกอัตโนมัติใน 1 วินาที เก็บประวัติเวอร์ชันเทียบความต่างกู้คืนได้ และล็อกโหมดอ่านอย่างเดียวรายเอกสาร"),
            ("อ่านหลายแท็บ สารบัญ และไฮไลต์แม่นยำ", "เลือกแถบแท็บด้านบนหรือแคปซูลลอยด้านล่าง บนจอใหญ่ตรึงสารบัญและโน้ตไฮไลต์ไว้ข้างกันเพื่อกระโดดกลับจุดเดิมได้ทันที"),
            ("GPL-3.0 โลคัลเต็มตัว + AI คีย์ของคุณเอง", "ไม่มีบัญชีบังคับ มาพร้อมดีไซน์แสง API 26 ห้าธีม และเลือกต่อ OpenAI หรือ Anthropic API ของคุณเพื่อสร้างบทความเบื้องหลังได้"),
        ),
        wide_caption="ChengJian บนจอใหญ่ HarmonyOS: สารบัญ แผนภาพออฟไลน์ และโน้ตไฮไลต์เคียงข้างกัน",
        duo_caption="ชั้นหนังสือ 3 คอลัมน์ แคปซูลหลายแท็บลอยตัว และธีมอ่านสบายตาบนมือถือ",
        whisper="เมื่อพื้นที่เขียนหนังสือเงียบสงบและอยู่บนเครื่องของคุณอย่างแท้จริง ความคิดลึกซึ้งก็ถ่ายทอดออกมาได้อย่างเป็นธรรมชาติ",
    ),
    "ms-MY": LocalizedStoryBundle(
        paragraphs=(
            "Dibina secara natif untuk HarmonyOS menggunakan ArkTS dan ArkUI di bawah lesen terbuka GPL-3.0 merentasi telefon, tablet dan 2-dalam-1, ChengJian berpegang teguh pada pemilikan setempat: tiada akaun, tiada muat naik tersembunyi dan tiada penjejakan. Rak tiga lajurnya menjana kulit dokumen kemas secara automatik, membentuk folder melalui seret-lepas serta menyokong tag berwarna dan carian penuh berkonteks.",
            "Apabila membuka nota teknikal panjang, kedalaman kejuruteraannya segera terserlah: bacaan berbilang tab, laci sisi tetap pada skrin lebar untuk rangka kandungan serta nota sorotan yang melompat tepat ke baris asal, di samping enjin paparan luar talian sepenuhnya untuk Mermaid, ECharts, Graphviz, Flowchart, Markmap, skor ABC dan rumus LaTeX lengkap dengan zum skrin penuh serta eksport PNG.",
            "Semasa menulis, pratonton segmen langsung menggunakan pemapar yang sama dengan mod bacaan, menyimpan automatik selepas kira-kira sesaat berhenti menaip serta merakam syot kilat berkala dengan perbandingan beza dan pemulihan satu ketik. Dibaluti bahan bercahaya API 26 dengan lima tema, ia juga menyokong pembantu AI pilihan OpenAI atau Anthropic menggunakan kunci API anda sendiri.",
        ),
        features=(
            ("Carta & Rumus LaTeX 100% Luar Talian", "Memaparkan Mermaid, ECharts, Graphviz, Flowchart, Markmap, notasi ABC dan matematik LaTeX tanpa internet dengan zum penuh dan eksport PNG."),
            ("Pratonton Langsung & Syot Kilat Automatik", "Enjin seragam bagi bacaan dan suntingan, simpan automatik 1 saat, sejarah versi dengan pemulihan diff serta kunci baca-sahaja setiap dokumen."),
            ("Berbilang Tab, Rangka & Sorotan Tepat", "Pilih bar tab atas atau kapsul terapung bawah; skrin lebar memaparkan rangka dan catatan sorotan yang melompat terus ke teks asal."),
            ("GPL-3.0 Setempat + AI Pilihan Kunci Sendiri", "Bebas akaun dan awan wajib, bahan bercahaya API 26 lima tema serta sokongan pilihan OpenAI dan Anthropic di latar belakang."),
        ),
        wide_caption="ChengJian pada skrin besar HarmonyOS: rangka kandungan, carta luar talian dan nota sorotan serentak",
        duo_caption="Rak tiga lajur, kapsul tab terapung dan tema bacaan lembut pada telefon",
        whisper="Apabila ruang penulisan kekal tenang dan sepenuhnya setempat, pemikiran mendalam mengalir dengan lebih jernih.",
    ),
    "fil-PH": LocalizedStoryBundle(
        paragraphs=(
            "Binuo nang native para sa HarmonyOS gamit ang ArkTS at ArkUI at bukas sa ilalim ng GPL-3.0 sa phone, tablet, at 2-in-1 PC, naninindigan ang ChengJian sa ganap na local ownership: walang account, walang upload, at walang tracking. Ang three-column bookshelf nito ay gumagawa ng malilinis na cover, may drag-and-drop na folder grouping, may kulay na tag, at mabilis na contextual search sa buong koleksyon.",
            "Sa mahahabang technical notes o sulatin lumilitaw ang husay nito: may multi-tab capsule reading, permanenteng side drawers sa malaking screen para sa outline at highlighter notes na diretso sa eksaktong linya, at buong offline rendering engine para sa Mermaid, ECharts, Graphviz, Flowchart, Markmap, ABC music notation, at LaTeX math na puwedeng i-zoom nang full-screen at i-save bilang PNG.",
            "Sa pag-edit, kapareho ng reader ang live segmented preview engine, nag-a-auto-save halos isang segundo pagkatapos huminto sa pag-type, at may awtomatikong version snapshots na may diff at one-tap restore. Sa tulong ng API 26 luminous uiMaterial sa limang tema, may opsyon ding ikabit ang sarili mong OpenAI o Anthropic API key para gumawa ng draft sa background diretso sa bookshelf.",
        ),
        features=(
            ("100% Offline Diagrams at LaTeX Math", "Nagre-render nang walang internet ng Mermaid, ECharts, Graphviz, Flowchart, Markmap, ABC scores, at LaTeX formulas na may zoom at PNG export."),
            ("Live Segmented Preview at Auto Snapshots", "Parehong renderer sa pagbasa at pagsulat, ~1-segundong auto-save, timed snapshots na may diff restore, at read-only lock bawat dokumento."),
            ("Multi-Tab Capsule, Outline at Highlighter", "Piliin ang top tab bar o floating bottom capsule; sa malaking screen naka-pin ang outline at highlight notes na direktang tumatalon sa teksto."),
            ("GPL-3.0 Local-First at Opsyonal na BYOK AI", "Walang pilit na account, limang API 26 luminous reading themes, at opsyonal na OpenAI o Anthropic background drafting gamit ang sariling key."),
        ),
        wide_caption="ChengJian sa HarmonyOS tablet at 2-in-1: magkatabing outline, offline diagrams, at highlight notes",
        duo_caption="Three-column shelf, floating multi-tab capsule, at maaliwalas na reading themes sa phone",
        whisper="Kapag tahimik at nasa sariling device lang ang iyong sulatan, mas malinaw na nabubuo ang bawat ideya.",
    ),
    "sw": LocalizedStoryBundle(
        paragraphs=(
            "Iliyojengwa asili kwa HarmonyOS kwa ArkTS na ArkUI chini ya leseni ya GPL-3.0 kwa simu, kishikwambi na 2-in-1, ChengJian inasimamia umiliki kamili wa data ndani ya kifaa: hakuna akaunti, hakuna upakiaji wa siri wala ufuatiliaji. Rafu yake ya safu tatu huunda majalada safi kiotomatiki, hupanga folda kwa kuburuta, na hutafuta maktaba yote kwa muktadha.",
            "Unapofungua maelezo marefu ya kiufundi, ubora wake huonekana mara moja: usomaji wa vichupo vingi, droo za pembeni kwenye skrini kubwa za muhtasari na alama za rangi zinazorudi moja kwa moja kwenye mstari husika, pamoja na injini kamili isiyohitaji mtandao kwa Mermaid, ECharts, Graphviz, Flowchart, Markmap, noti za muziki ABC na fomula za LaTeX zenye ukuzaji na uhamishaji wa PNG.",
            "Wakati wa kuandika, onyesho la moja kwa moja linatumia injini ileile ya usomaji, huhifadhi kiotomatiki baada ya sekunde moja ya kusita na kuunda nakala za matoleo zenye ulinganisho na urejeshaji wa mguso mmoja. Ikiwa na muundo wa mwanga wa API 26 katika mandhari tano, pia inaruhusu kuunganisha msaidizi wa AI wa OpenAI au Anthropic kwa ufunguo wako binafsi.",
        ),
        features=(
            ("Michoro & Fomula za LaTeX Bila Intaneti", "Huonyesha Mermaid, ECharts, Graphviz, Flowchart, Markmap, muziki wa ABC na hesabu za LaTeX bila mtandao pamoja na kukuza na kuhamisha PNG."),
            ("Onyesho la Papo Hapo & Nakala za Matoleo", "Injini moja kwa kusoma na kuandika, kuhifadhi kiotomatiki kwa sekunde moja, urejeshaji wa matoleo na kufuli ya kusoma tu kwa kila waraka."),
            ("Vichupo Vingi, Muhtasari & Alama za Rangi", "Vichupo juu au kapsuli inayoelea chini; skrini pana hushikilia muhtasari na maelezo yanayoruka moja kwa moja kwenye maandishi."),
            ("GPL-3.0 Ndani ya Kifaa + AI ya Hiari", "Hakuna akaunti ya lazima, mandhari tano za mwanga za API 26 na chaguo la kuunganisha OpenAI au Anthropic kwa ufunguo wako."),
        ),
        wide_caption="ChengJian kwenye skrini kubwa za HarmonyOS: muhtasari, michoro bila mtandao na alama za rangi",
        duo_caption="Rafu ya safu tatu, kapsuli ya vichupo vingi na mandhari tulivu za kusoma kwenye simu",
        whisper="Mahali pa kuandikia panapobaki tulivu na ndani ya kifaa chako, mawazo mazito hupata sauti yake safi.",
    ),
    "ru-RU": LocalizedStoryBundle(
        paragraphs=(
            "Созданный нативно для HarmonyOS на ArkTS и ArkUI и полностью открытый под лицензией GPL-3.0 для смартфонов, планшетов и 2-в-1, ChengJian держится принципиальной локальности: никаких аккаунтов, скрытых выгрузок и трекинга. Трёхколоночная полка автоматически подбирает аккуратные обложки, группирует документы перетаскиванием в раскрывающиеся папки и мгновенно ищет по всей библиотеке с контекстом.",
            "На длинных технических заметках и черновиках раскрывается вся глубина инструмента: мульти-вкладки в компактных капсулах, закреплённые боковые панели оглавления и цветовых заметок с переходом точно к выделенной строке, а главное — полностью автономный движок рендера Mermaid, ECharts, Graphviz, Flowchart, Markmap, нот ABC и формул LaTeX с полноэкранным зумом и экспортом в PNG.",
            "В режиме редактирования блочный предпросмотр работает на том же движке, что и читалка, автоматически сохраняет текст через секунду паузы и ведёт снимки версий с просмотром отличий и восстановлением в одно касание. Световая эстетика API 26 uiMaterial предлагает пять тем, а по желанию можно подключить собственный API-ключ OpenAI или Anthropic для фоновой генерации черновиков прямо на полку.",
        ),
        features=(
            ("Диаграммы и LaTeX на 100% офлайн", "Локальный рендер Mermaid, ECharts, Graphviz, Flowchart, Markmap, нот ABC и формул LaTeX без сети, с масштабированием и экспортом PNG."),
            ("Живой предпросмотр и снимки версий", "Единый рендерер для чтения и правки, автосохранение за секунду, история снимков с diff-восстановлением и блокировка «только чтение»."),
            ("Мульти-вкладки, оглавление и маркер", "Верхняя панель или плавающая нижняя капсула; на широких экранах оглавление и аннотации закреплены с точным переходом к тексту."),
            ("Локальный GPL-3.0 и опциональный AI со своим ключом", "Без обязательных облаков, пять световых тем API 26 и настраиваемый помощник OpenAI / Anthropic для фонового создания заметок."),
        ),
        wide_caption="ChengJian на широких экранах HarmonyOS: оглавление, офлайн-диаграммы и заметки маркером рядом",
        duo_caption="Трёхколоночная полка, плавающая капсула вкладок и комфортные темы чтения на смартфоне",
        whisper="Когда рабочий стол для письма тих и полностью принадлежит вашему устройству, мысли обретают кристальную ясность.",
    ),
    "pl-PL": LocalizedStoryBundle(
        paragraphs=(
            "Stworzony natywnie dla HarmonyOS w ArkTS i ArkUI i w pełni otwarty na licencji GPL-3.0 na telefon, tablet i 2-w-1, ChengJian stawia na absolutną lokalność danych: bez kont, bez wysyłania w chmurę i bez śledzenia. Trzykolumnowa półka generuje estetyczne okładki, pozwala łączyć dokumenty w rozwijane foldery przeciąganiem i przeszukuje całą bibliotekę z kontekstem.",
            "Przy dłuższych notatkach technicznych natychmiast widać inżynierski kunszt: czytanie w wielu kartach, przypięte na dużych ekranach panele spisu treści oraz zakreśleń z precyzyjnym skokiem do właściwego akapitu, a przede wszystkim całkowicie działający offline silnik Mermaid, ECharts, Graphviz, Flowchart, Markmap, zapisu nutowego ABC i wzorów LaTeX z pełnoekranowym powiększeniem i eksportem do PNG.",
            "Podczas pisania podgląd segmentowy na żywo korzysta z tego samego silnika co czytnik, zapisuje zmiany po około sekundzie pauzy i tworzy okresowe migawki z podglądem różnic oraz szybkim przywracaniem. Świetlisty materiał API 26 uiMaterial daje pięć motywów, a opcjonalny asystent OpenAI lub Anthropic z własnym kluczem API może generować szkice w tle prosto na półkę.",
        ),
        features=(
            ("Diagramy i wzory LaTeX w 100% offline", "Renderuje bez sieci Mermaid, ECharts, Graphviz, Flowchart, Markmap, nuty ABC oraz matematykę LaTeX z zoomem i eksportem PNG."),
            ("Podgląd na żywo i migawki wersji", "Ten sam silnik podczas czytania i pisania, autozapis po sekundzie, historia migawek z diffem oraz blokada tylko do odczytu."),
            ("Wiele kart, spis treści i precyzyjny zakreślacz", "Górny pasek kart lub pływająca dolna kapsuła; na dużych ekranach spis i notatki pozwalają jednym kliknięciem wrócić do linii tekstu."),
            ("Lokalny GPL-3.0 i opcjonalne AI z własnym kluczem", "Zero wymuszonych kont, pięć świetlistych motywów API 26 oraz opcjonalne tworzenie szkiców w tle przez OpenAI lub Anthropic."),
        ),
        wide_caption="ChengJian na dużych ekranach HarmonyOS: spis treści, diagramy offline i notatki obok siebie",
        duo_caption="Trzykolumnowa półka, pływająca kapsuła kart i łagodne motywy czytania na telefonie",
        whisper="Gdy narzędzie do pisania pozostaje ciche i wierne lokalnym plikom, głębokie myślenie przychodzi bez wysiłku.",
    ),
    "tr-TR": LocalizedStoryBundle(
        paragraphs=(
            "Telefon, tablet ve 2'si 1 arada cihazlar için HarmonyOS üzerinde ArkTS ve ArkUI ile yerel geliştirilen ve GPL-3.0 altında tamamen açık kaynak sunulan ChengJian, sarsılmaz bir yerel veri ilkesine dayanır: hesap yok, gizli yükleme yok, takip yok. Üç sütunlu kitaplığı otomatik kapaklar üretir, sürükle-bırak ile klasör oluşturur ve tüm arşivde bağlamlı arama sunar.",
            "Uzun teknik notlar veya makale taslakları açtığınızda mühendislik derinliği hemen hissedilir: çoklu sekme kapsülleri, geniş ekranda sabit içindekiler ve metne tam konumundan dönen fosforlu kalem notları ile birlikte Mermaid, ECharts, Graphviz, Flowchart, Markmap, ABC nota yazımı ve LaTeX matematik formüllerini tamamen çevrimdışı işleyip PNG olarak dışa aktarabilir.",
            "Yazım modunda parçalı canlı önizleme okuyucuyla aynı motoru paylaşır, yazmaya ara verdiğinizde yaklaşık bir saniyede otomatik kaydeder ve fark karşılaştırmalı sürüm anlık görüntüleriyle tek dokunuşta geri alma sağlar. Beş okuma temalı API 26 ışıklı uiMaterial tasarımına ek olarak, kendi OpenAI veya Anthropic API anahtarınızla arka planda taslak üretip doğrudan kitaplığa kaydedebilirsiniz.",
        ),
        features=(
            ("Yüzde 100 Çevrimdışı Diyagram ve LaTeX Motoru", "İnternet olmadan Mermaid, ECharts, Graphviz, Flowchart, Markmap, ABC notaları ve LaTeX formüllerini işler; tam ekran yakınlaştırma ve PNG dışa aktarımı sunar."),
            ("Canlı Önizleme ve Otomatik Sürüm Anlık Görüntüleri", "Okuma ve yazmada aynı motor, 1 saniyede otomatik kayıt, fark karşılaştırmalı geri yükleme ve belge bazlı salt okunur kilidi."),
            ("Çoklu Sekme, İçindekiler ve Hassas Vurgulama", "Üst sekme çubuğu veya yüzen alt kapsül seçimi; geniş ekranlarda sabit taslak ve not çekmeceleri doğrudan ilgili satıra atlar."),
            ("Yerel Öncelikli GPL-3.0 ve İsteğe Bağlı BYOK Yapay Zeka", "Zorunlu hesap olmadan beş API 26 ışıklı tema ve kendi OpenAI / Anthropic anahtarınızla arka planda belge oluşturma desteği."),
        ),
        wide_caption="Geniş HarmonyOS ekranlarında ChengJian: içindekiler, çevrimdışı diyagramlar ve notlar yan yana",
        duo_caption="Üç sütunlu kitaplık, yüzen çoklu sekme kapsülü ve göz yormayan temalar",
        whisper="Yazı masanız sessiz ve bütünüyle kendi cihazınızda kaldığında, derin düşünceler berrak biçimde akmaya başlar.",
    ),
}


def resolve_productivity_slug_for_card(card_id: int | None, app_slugs: list[str] | None = None) -> str | None:
    # Prefer verified app_slugs so unrelated self-hosted cards with IDs 14..16 are never hijacked.
    if app_slugs is not None and len(app_slugs) > 0:
        if len(app_slugs) == 1:
            slug = app_slugs[0].strip().lower()
            if slug in PRODUCTIVITY_SLUGS:
                return slug
        return None
    if card_id in PRODUCTIVITY_CARD_ID_TO_SLUG:
        return PRODUCTIVITY_CARD_ID_TO_SLUG[card_id]
    return None


def get_productivity_card_meta(
    card_id: int | None,
    lang: str,
    *,
    app_slugs: list[str] | None = None,
) -> LocalizedCardMeta | None:
    slug = resolve_productivity_slug_for_card(card_id, app_slugs)
    if slug == "aira":
        return AIRA_CARD_I18N.get(lang) or AIRA_CARD_I18N["en-US"]
    if slug == "handysend":
        return HANDYSEND_CARD_I18N.get(lang) or HANDYSEND_CARD_I18N["en-US"]
    if slug == "app-95":
        return CHENGJIAN_CARD_I18N.get(lang) or CHENGJIAN_CARD_I18N["en-US"]
    return None


def get_productivity_rich_story(slug: str, lang: str) -> LocalizedStoryBundle | None:
    key = (slug or "").strip().lower()
    if key == "aira":
        return AIRA_STORY_I18N.get(lang) or AIRA_STORY_I18N["en-US"]
    if key == "handysend":
        return HANDYSEND_STORY_I18N.get(lang) or HANDYSEND_STORY_I18N["en-US"]
    if key == "app-95":
        return CHENGJIAN_STORY_I18N.get(lang) or CHENGJIAN_STORY_I18N["en-US"]
    return None
