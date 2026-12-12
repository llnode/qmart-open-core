"""24-language localization engine for Qmart Explore cards and HTML5 Editorial Stories.

Matches the exact 24 locale tags supported by native `QmartI18n.ets` (including Arabic RTL).
"""
from __future__ import annotations

import re

from .i18n_flagship_stories import (
    get_flagship_card_meta,
    get_flagship_rich_story,
)

SUPPORTED_LOCALES: tuple[str, ...] = (
    "zh-Hans", "zh-Hant", "en-US", "en-GB", "fr-FR", "de-DE", "ja-JP", "ko-KR",
    "it-IT", "nl-NL", "es-ES", "es-419", "pt-PT", "pt-BR", "ar", "id-ID",
    "vi-VN", "th-TH", "ms-MY", "fil-PH", "sw", "ru-RU", "pl-PL", "tr-TR",
)

# Build exact Simplified -> Traditional Chinese character map so every mapping is 1-to-1 verified
_S2T_MAP: dict[str, str] = {
    "应": "應", "用": "用", "软": "軟", "网": "網", "络": "絡", "连": "連", "设": "設", "备": "備",
    "体": "體", "验": "驗", "选": "選", "荐": "薦", "览": "覽", "载": "載", "装": "裝", "发": "發",
    "开": "開", "区": "區", "户": "戶", "评": "評", "论": "論", "热": "熱", "门": "門", "单": "單",
    "专": "專", "题": "題", "图": "圖", "视": "視", "频": "頻", "说": "說", "简": "簡", "详": "詳",
    "权": "權", "隐": "隱", "账": "帳", "号": "號", "录": "錄", "册": "冊", "置": "置", "语": "語",
    "显": "顯", "颜": "顏", "标": "標", "透": "透", "效": "效", "筛": "篩", "类": "類", "别": "別",
    "统": "統", "强": "強", "娱": "娛", "乐": "樂", "讯": "訊", "阅": "閱", "读": "讀", "资": "資",
    "调": "調", "试": "試", "务": "務", "游": "遊", "戏": "戲", "鸿": "鴻", "机": "機", "电": "電",
    "脑": "腦", "步": "步", "持": "持", "历": "歷", "记": "記", "证": "證", "书": "書", "签": "簽",
    "无": "無", "线": "線", "结": "結", "认": "認", "领": "領", "审": "審", "编": "編", "辑": "輯",
    "关": "關", "闭": "閉", "确": "確", "复": "復", "制": "製", "败": "敗", "请": "請", "当": "當",
    "实": "實", "时": "時", "动": "動", "态": "態", "优": "優", "问": "問", "独": "獨", "源": "源",
    "费": "費", "宝": "寶", "藏": "藏", "焕": "煥", "跃": "躍", "智": "智", "双": "雙", "衔": "銜",
    "观": "觀", "码": "碼", "险": "險", "间": "間", "抢": "搶", "绝": "絕", "键": "鍵", "解": "解",
    "截": "截", "追": "追", "送": "送", "离": "離", "云": "雲", "删": "刪", "释": "釋", "额": "額",
    "满": "滿", "过": "過", "盖": "蓋", "欢": "歡", "归": "歸", "进": "進", "里": "裡", "与": "與",
    "为": "為", "让": "讓", "从": "從", "这": "這", "个": "個", "们": "們", "来": "來", "对": "對",
    "将": "將", "会": "會", "能": "能", "给": "給", "把": "把", "只": "只", "变": "變", "还": "還",
    "点": "點", "击": "擊", "后": "後", "内": "內", "容": "容", "页": "頁", "面": "面", "条": "條",
    "款": "款", "经": "經", "续": "續", "齐": "齊", "数": "數", "据": "據", "处": "處", "理": "理",
    "畅": "暢", "享": "享", "轻": "輕", "松": "鬆", "杂": "雜", "乱": "亂", "纯": "純", "粹": "粹",
    "节": "節", "奏": "奏", "声": "聲", "画": "畫", "清": "清", "净": "淨", "讨": "討", "论": "論",
    "顺": "順", "眼": "眼", "余": "餘", "零": "零", "散": "散", "思": "思", "绪": "緒", "许": "許",
    "绝": "絕", "边": "邊", "台": "臺", "决": "決", "运": "運", "转": "轉", "级": "級", "细": "細",
    "灯": "燈", "账": "帳", "稳": "穩", "顿": "頓", "帧": "幀", "唤": "喚", "乐": "樂", "质": "質",
    "计": "計", "择": "擇", "拆": "拆", "真": "真", "玩": "玩", "亮": "亮", "拟": "擬", "觉": "覺",
    "开": "開", "放": "放", "界": "界", "背": "背", "每": "每", "鲜": "鮮", "答": "答", "卷": "卷",
    "随": "隨", "厅": "廳", "顶": "頂", "提": "提", "醒": "醒", "属": "屬", "几": "幾", "夹": "夾",
    "攒": "攢", "横": "橫", "气": "氣", "迥": "迥", "异": "異", "堆": "堆", "砌": "砌", "号": "號",
    "渐": "漸", "丰": "豐", "经": "經", "验": "驗", "清": "清", "晰": "晰", "克": "克", "达": "達",
    "邮": "郵", "协": "協", "议": "議", "汇": "匯", "总": "總", "传": "傳", "输": "輸", "库": "庫",
    "隐": "隱", "藏": "藏", "护": "護", "锁": "鎖", "键": "鍵", "盘": "盤", "鼠": "鼠", "标": "標",
    "窗": "窗", "口": "口", "栏": "欄", "菜": "菜", "级": "級", "档": "檔", "案": "案", "文": "文",
    "件": "件", "夹": "夾", "播": "播", "器": "器", "译": "譯", "翻": "翻", "转": "轉", "换": "換",
    "参": "參", "挂": "掛", "着": "著", "听": "聽", "钟": "鐘", "长": "長", "访": "訪", "谈": "談",
    "终": "終", "带": "帶", "洁": "潔", "构": "構", "现": "現", "订": "訂", "层": "層", "赖": "賴",
    "严": "嚴", "缝": "縫", "触": "觸", "适": "適", "彻": "徹", "迈": "邁", "见": "見", "状": "狀",
    "暂": "暫", "闲": "閒", "响": "響", "针": "針", "静": "靜", "断": "斷", "顽": "頑", "错": "錯",
    "丝": "絲", "轨": "軌", "准": "準", "该": "該", "铺": "鋪", "壳": "殼", "迟": "遲", "滞": "滯",
    "写": "寫", "块": "塊", "旧": "舊", "轮": "輪", "询": "詢", "驱": "驅", "拦": "攔", "缓": "緩",
    "预": "預", "词": "詞", "赞": "讚", "惯": "慣", "负": "負", "并": "並", "样": "樣", "叠": "疊",
    "继": "繼", "竖": "豎", "馈": "饋", "联": "聯", "树": "樹", "浏": "瀏", "势": "勢", "冲": "衝",
    "悬": "懸", "维": "維", "场": "場", "扰": "擾", "轴": "軸", "弹": "彈", "杂": "雜", "极": "極",
    "于": "於", "锚": "錨", "锐": "銳", "话": "話", "导": "導",
    "丢": "丟", "临": "臨", "义": "義", "仓": "倉", "伤": "傷", "储": "儲",
    "则": "則", "办": "辦", "启": "啟", "却": "卻", "坚": "堅", "墙": "牆",
    "够": "夠", "学": "學", "宽": "寬", "屉": "屜", "广": "廣", "径": "徑",
    "执": "執", "扩": "擴", "扫": "掃", "担": "擔", "拢": "攏", "术": "術",
    "桥": "橋", "检": "檢", "没": "沒", "沦": "淪", "浅": "淺", "滤": "濾",
    "灵": "靈", "灾": "災", "瘾": "癮", "砚": "硯", "笔": "筆", "笺": "箋",
    "约": "約", "纲": "綱", "纸": "紙", "纹": "紋", "组": "組", "绑": "綁",
    "缩": "縮", "胶": "膠", "脚": "腳", "腾": "騰", "荣": "榮", "荧": "螢",
    "蓝": "藍", "虑": "慮", "规": "規", "误": "誤", "谱": "譜", "贴": "貼",
    "辄": "輒", "锋": "鋒", "闹": "鬧", "阶": "階", "驻": "駐",
    "万": "萬", "习": "習", "侧": "側", "宠": "寵", "报": "報", "损": "損",
    "斩": "斬", "测": "測", "环": "環", "琐": "瑣", "种": "種", "纠": "糾",
    "绕": "繞", "获": "獲", "补": "補", "趋": "趨", "较": "較", "远": "遠",
    "遥": "遙", "销": "銷", "链": "鏈", "陆": "陸", "队": "隊", "雾": "霧",
    "项": "項", "风": "風", "骤": "驟", "鱼": "魚", "鲸": "鯨",
}
_S2T_TABLE = str.maketrans(_S2T_MAP)


def to_zh_hant(text: str) -> str:
    if not text:
        return text
    return text.translate(_S2T_TABLE)


def normalize_lang(raw: str | None) -> str:
    if not raw:
        return "zh-Hans"
    norm = raw.strip().replace("_", "-").lower()
    if norm in ("", "system", "auto"):
        return "zh-Hans"
    for tag in SUPPORTED_LOCALES:
        if tag.lower() == norm:
            return tag
    base = norm.split("-")[0]
    if base == "zh":
        return "zh-Hant" if any(k in norm for k in ("hant", "tw", "hk", "mo")) else "zh-Hans"
    if base == "en":
        return "en-GB" if "gb" in norm else "en-US"
    if base == "es":
        if any(k in norm for k in ("419", "mx", "ar", "cl", "co", "pe", "ve", "uy", "ec", "bo", "py")):
            return "es-419"
        return "es-ES"
    if base == "pt":
        return "pt-BR" if "br" in norm else "pt-PT"
    if base in ("fil", "tl"):
        return "fil-PH"
    if base in ("in", "id"):
        return "id-ID"
    for tag in SUPPORTED_LOCALES:
        if tag.lower().split("-")[0] == base:
            return tag
    return "en-US"


def is_rtl(lang: str) -> bool:
    return normalize_lang(lang) == "ar"


# Pipe-separated compact packs across all 24 locales for UI / Editorial strings
_UI_KEYS: tuple[str, ...] = (
    "install", "get", "view", "all", "more", "view_all_charts", "go_upload", "go_publish",
    "verified_dev", "min_read", "qmart_story", "qmart_editorial",
    "dev_phone", "dev_tablet", "dev_pc", "dev_fallback",
    "cat_效率工具", "cat_影音娱乐", "cat_社交通讯", "cat_阅读资讯",
    "cat_开发调试", "cat_系统增强", "cat_生活服务", "cat_游戏",
    "card_dual_title", "card_dual_sub",
    "card_picks_title", "card_picks_sub",
    "card_fresh_title", "card_fresh_sub",
    "card_charts_title", "card_charts_sub",
    "card_life_title", "card_life_sub",
    "single_sub_tpl", "app_row_sub_tpl",
    "lbl_core_focus", "lbl_devices", "lbl_latest_ver",
    "meta_supports", "meta_synced_ver", "meta_stars", "meta_appgallery", "meta_apptest",
    "dev_workbench_title", "dev_workbench_sub", "dev_workbench_stats",
    "story_fallback_lead",
)

_UI_PACKS: dict[str, str] = {
    "zh-Hans": (
        "安装|获取|查看|全部|更多|全部排行|前往上传|去发布|"
        "已认证开发者|{mins} 分钟阅读|QMART 专题|QMART 编辑部|"
        "鸿蒙手机|鸿蒙平板|鸿蒙 PC|鸿蒙设备|"
        "效率工具|影音娱乐|社交通讯|阅读资讯|开发调试|系统增强|生活服务|游戏|"
        "双星推荐 · 社区宝藏应用|不同领域的两款高分开源鸿蒙佳作，值得装机一试|"
        "今日编辑精选|综合社区口碑、多端适配与活跃度智能甄选|"
        "近期焕新 · 活跃迭代应用|第一时间同步 GitHub 最新 Release 版本|"
        "鸿蒙原生口碑热榜|依据真实安装量、社区评分与开源热度综合排序|"
        "智慧生活 · 日常实用精选|让日常出行、家居控制与账单管理更省心|"
        "{category} · 社区高口碑原生鸿蒙应用|{category} · 鸿蒙原生应用|"
        "核心定位|适配形态|最新版本|"
        "支持 {devices}|当前同步至 v{ver}|GitHub 社区累计 {stars} Stars|已上架华为应用市场|同步开放 AppTest 邀测|"
        "Qmart 开发者工作台|关联 GitHub Release 或上传 HAP，自动同步三端元数据|Google 一键登录 · 自动追更推送|"
        "Qmart 持续聚合优质开源与独立鸿蒙原生应用，让好作品更从容地抵达每一台设备。"
    ),
    "zh-Hant": (
        "安裝|取得|檢視|全部|更多|全部排行|前往上傳|去發佈|"
        "已認證開發者|{mins} 分鐘閱讀|QMART 專題|QMART 編輯部|"
        "鴻蒙手機|鴻蒙平板|鴻蒙 PC|鴻蒙裝置|"
        "效率工具|影音娛樂|社交通訊|閱讀資訊|開發除錯|系統增強|生活服務|遊戲|"
        "雙星推薦 · 社群寶藏應用|不同領域的兩款高分開源鴻蒙佳作，值得裝機一試|"
        "今日編輯精選|綜合社群口碑、多端適配與活躍度智慧甄選|"
        "近期煥新 · 活躍迭代應用|第一時間同步 GitHub 最新 Release 版本|"
        "鴻蒙原生口碑熱榜|依據真實安裝量、社群評分與開源熱度綜合排序|"
        "智慧生活 · 日常實用精選|讓日常出行、家居控制與帳單管理更省心|"
        "{category} · 社群高口碑原生鴻蒙應用|{category} · 鴻蒙原生應用|"
        "核心定位|適配形態|最新版本|"
        "支援 {devices}|目前同步至 v{ver}|GitHub 社群累計 {stars} Stars|已上架華為應用市場|同步開放 AppTest 邀測|"
        "Qmart 開發者工作台|關聯 GitHub Release 或上傳 HAP，自動同步三端中繼資料|Google 一鍵登入 · 自動追更推播|"
        "Qmart 持續聚合優質開源與獨立鴻蒙原生應用，讓好作品更從容地抵達每一台裝置。"
    ),
    "en-US": (
        "Install|Get|View|All|More|Top Charts|Upload|Publish|"
        "Verified Developer|{mins} MIN READ|QMART STORY|QMART EDITORIAL|"
        "HarmonyOS Phone|HarmonyOS Tablet|HarmonyOS PC|HarmonyOS Devices|"
        "Productivity|Media|Social|Reading|Developer|Utilities|Lifestyle|Games|"
        "Dual Picks · Community Gems|Two standout open-source HarmonyOS apps from different worlds|"
        "Editor's Picks Today|Curated by community ratings, multi-device polish, and active updates|"
        "Freshly Updated Apps|Synced directly from the latest GitHub Releases|"
        "Community Top Charts|Ranked by real installs, community ratings, and open-source momentum|"
        "Smart Living · Everyday Essentials|Thoughtful HarmonyOS apps for home, routines, and daily life|"
        "{category} · Top-Rated Native HarmonyOS App|{category} · Native HarmonyOS App|"
        "Core Focus|Device Support|Latest Release|"
        "Supports {devices}|Synced to v{ver}|{stars} GitHub Stars|Available on AppGallery|Open on AppTest|"
        "Qmart Developer Console|Link a GitHub Release or upload HAP/APP with automatic metadata sync|One-tap Google Sign-In · Automatic Update Alerts|"
        "Qmart curates quality open-source and indie HarmonyOS native apps so great software reaches every device effortlessly."
    ),
    "en-GB": (
        "Install|Get|View|All|More|Top Charts|Upload|Publish|"
        "Verified Developer|{mins} MIN READ|QMART STORY|QMART EDITORIAL|"
        "HarmonyOS Phone|HarmonyOS Tablet|HarmonyOS PC|HarmonyOS Devices|"
        "Productivity|Media|Social|Reading|Developer|Utilities|Lifestyle|Games|"
        "Dual Picks · Community Gems|Two standout open-source HarmonyOS apps from different worlds|"
        "Editor's Picks Today|Curated by community ratings, multi-device polish, and active updates|"
        "Freshly Updated Apps|Synced directly from the latest GitHub Releases|"
        "Community Top Charts|Ranked by real installs, community ratings, and open-source momentum|"
        "Smart Living · Everyday Essentials|Thoughtful HarmonyOS apps for home, routines, and daily life|"
        "{category} · Top-Rated Native HarmonyOS App|{category} · Native HarmonyOS App|"
        "Core Focus|Device Support|Latest Release|"
        "Supports {devices}|Synced to v{ver}|{stars} GitHub Stars|Available on AppGallery|Open on AppTest|"
        "Qmart Developer Console|Link a GitHub Release or upload HAP/APP with automatic metadata sync|One-tap Google Sign-In · Automatic Update Alerts|"
        "Qmart curates quality open-source and indie HarmonyOS native apps so great software reaches every device effortlessly."
    ),
    "ja-JP": (
        "入手|入手|表示|すべて|もっと見る|ランキング|投稿へ|公開する|"
        "認証済み開発者|約{mins}分で読めます|QMART 特集|QMART 編集部|"
        "HarmonyOS スマホ|HarmonyOS タブレット|HarmonyOS PC|HarmonyOS デバイス|"
        "仕事効率化|エンタメ|ソーシャル|読書・ニュース|開発ツール|システム|ライフスタイル|ゲーム|"
        "注目の2選 · コミュニティ名作|異なるジャンルから厳選した高評価オープンソースアプリ2選|"
        "今日の編集部セレクション|コミュニティ評価・マルチデバイス対応・更新頻度から厳選|"
        "最新アップデート · 活発な開発アプリ|GitHub の最新 Release をいち早く同期|"
        "HarmonyOS ネイティブ人気ランキング|インストール数・評価・GitHub 注目度に基づく総合ランク|"
        "スマートライフ · 毎日の実用アプリ|暮らしや家計・スマートホームをもっと快適に|"
        "{category} · 高評価 HarmonyOS ネイティブアプリ|{category} · HarmonyOS アプリ|"
        "主な特徴|対応デバイス|最新バージョン|"
        "{devices}対応|最新 v{ver} 同期済み|GitHub {stars} Stars|AppGallery 配信中|AppTest 公開中|"
        "Qmart 開発者コンソール|GitHub Release 連携または HAP アップロードで自動同期|Google ワンタップログイン · 自動更新通知|"
        "Qmart は優れたオープンソース・個人開発の HarmonyOS ネイティブアプリをすべてのデバイスへ届けます。"
    ),
    "ko-KR": (
        "설치|받기|보기|전체|더 보기|인기 차트|업로드|게시하기|"
        "인증된 개발자|{mins}분 소요|QMART 스토리|QMART 에디토리얼|"
        "HarmonyOS 폰|HarmonyOS 태블릿|HarmonyOS PC|HarmonyOS 기기|"
        "생산성|미디어|소셜|독서|개발 도구|시스템|라이프스타일|게임|"
        "듀얼 추천 · 커뮤니티 숨은 보석|서로 다른 분야의 고평점 오픈소스 HarmonyOS 앱 2선|"
        "오늘의 에디터 추천|커뮤니티 평점, 멀티 디바이스 완성도, 업데이트 활성을 종합 선정|"
        "최근 업데이트 · 활발한 오픈소스 앱|최신 GitHub Release를 가장 빠르게 동기화|"
        "HarmonyOS 네이티브 인기 차트|실제 설치 수와 커뮤니티 평점을 반영한 인기 순위|"
        "스마트 라이프 · 일상 필수 앱|스마트홈과 일상 관리를 더욱 간편하게|"
        "{category} · 고평점 HarmonyOS 네이티브 앱|{category} · HarmonyOS 네이티브 앱|"
        "핵심 기능|지원 기기|최신 버전|"
        "{devices} 지원|v{ver} 동기화 완료|GitHub {stars} Stars|AppGallery 출시됨|AppTest 참여 가능|"
        "Qmart 개발자 콘솔|GitHub Release 연동 또는 HAP 업로드로 자동 동기화|Google 원탭 로그인 · 자동 업데이트 알림|"
        "Qmart는 뛰어난 오픈소스 및 인디 HarmonyOS 네이티브 앱을 모든 기기에 가장 손쉽게 연결합니다."
    ),
    "fr-FR": (
        "Installer|Obtenir|Voir|Tout|Plus|Classements|Publier|Publier|"
        "Développeur vérifié|{mins} MIN DE LECTURE|QMART STORY|QMART ÉDITORIAL|"
        "Téléphone HarmonyOS|Tablette HarmonyOS|PC HarmonyOS|Appareils HarmonyOS|"
        "Productivité|Multimédia|Social|Lecture|Développement|Système|Vie quotidienne|Jeux|"
        "Duo de pépites communautaires|Deux excellentes apps open-source HarmonyOS aux univers variés|"
        "Sélection de la rédaction|Choisies selon les avis, l’adaptation multi-écrans et les mises à jour|"
        "Mises à jour récentes|Synchronisées directement avec les dernières GitHub Releases|"
        "Top classements HarmonyOS|Classées par installations réelles, notes et popularité open-source|"
        "Vie connectée · Essentiels du quotidien|Des apps utiles pour la maison, les trajets et le quotidien|"
        "{category} · App native HarmonyOS plébiscitée|{category} · App native HarmonyOS|"
        "Points clés|Appareils compatibles|Dernière version|"
        "Compatible {devices}|Synchronisée en v{ver}|{stars} étoiles GitHub|Disponible sur AppGallery|Ouvert sur AppTest|"
        "Console Développeur Qmart|Liez une GitHub Release ou importez un HAP automatiquement|Connexion Google · Alertes de mise à jour|"
        "Qmart rassemble le meilleur des apps natives HarmonyOS open-source et indépendantes."
    ),
    "de-DE": (
        "Installieren|Laden|Ansehen|Alle|Mehr|Top-Charts|Hochladen|Veröffentlichen|"
        "Verifizierter Entwickler|{mins} MIN. LESEZEIT|QMART STORY|QMART REDAKTION|"
        "HarmonyOS-Smartphone|HarmonyOS-Tablet|HarmonyOS-PC|HarmonyOS-Geräte|"
        "Produktivität|Medien|Soziales|Lesen|Entwicklung|System|Alltag|Spiele|"
        "Duo-Empfehlung · Community-Perlen|Zwei herausragende Open-Source-Apps für HarmonyOS|"
        "Redaktionstipps heute|Ausgewählt nach Bewertungen, Geräteanpassung und Aktivität|"
        "Frisch aktualisierte Apps|Direkt aus den neuesten GitHub Releases synchronisiert|"
        "HarmonyOS Top-Charts|Sortiert nach Installationen, Bewertungen und Open-Source-Trend|"
        "Smart Living · Alltagshelfer|Praktische native Apps für Zuhause und den Alltag|"
        "{category} · Beliebte native HarmonyOS-App|{category} · Native HarmonyOS-App|"
        "Kernfokus|Geräteunterstützung|Neueste Version|"
        "Unterstützt {devices}|Auf v{ver} synchronisiert|{stars} GitHub Stars|In der AppGallery|Auf AppTest verfügbar|"
        "Qmart Entwicklerkonsole|GitHub Release verknüpfen oder HAP automatisch hochladen|Google-Login · Automatische Update-Hinweise|"
        "Qmart kuratiert hochwertige Open-Source- und Indie-Apps nativ für jedes HarmonyOS-Gerät."
    ),
    "es-ES": (
        "Instalar|Obtener|Ver|Todo|Más|Top listas|Subir|Publicar|"
        "Desarrollador verificado|{mins} MIN DE LECTURA|QMART STORY|QMART EDITORIAL|"
        "Móvil HarmonyOS|Tablet HarmonyOS|PC HarmonyOS|Dispositivos HarmonyOS|"
        "Productividad|Multimedia|Social|Lectura|Desarrollo|Sistema|Estilo de vida|Juegos|"
        "Dúo destacado · Joyas de la comunidad|Dos grandes apps open-source de HarmonyOS que merece probar|"
        "Selección editorial de hoy|Elegidas por valoraciones, soporte multidispositivo y actividad|"
        "Recién actualizadas|Sincronizadas al instante con las últimas GitHub Releases|"
        "Top popularidad HarmonyOS|Ordenadas por instalaciones reales, valoraciones y comunidad|"
        "Vida inteligente · Imprescindibles diarios|Apps prácticas para el hogar y tu día a día|"
        "{category} · App nativa destacada de HarmonyOS|{category} · App nativa HarmonyOS|"
        "Enfoque principal|Dispositivos compatibles|Última versión|"
        "Compatible con {devices}|Sincronizada en v{ver}|{stars} estrellas en GitHub|Disponible en AppGallery|Disponible en AppTest|"
        "Consola de desarrolladores Qmart|Conecta GitHub Release o sube tu HAP con sincronización automática|Inicio con Google · Avisos de actualización|"
        "Qmart reúne las mejores apps nativas de HarmonyOS creadas por la comunidad y desarrolladores independientes."
    ),
    "es-419": (
        "Instalar|Obtener|Ver|Todo|Más|Populares|Subir|Publicar|"
        "Desarrollador verificado|{mins} MIN DE LECTURA|QMART STORY|QMART EDITORIAL|"
        "Teléfono HarmonyOS|Tablet HarmonyOS|PC HarmonyOS|Dispositivos HarmonyOS|"
        "Productividad|Multimedia|Social|Lectura|Desarrollo|Sistema|Estilo de vida|Juegos|"
        "Dúo recomendado · Joyas de la comunidad|Dos grandes apps open-source de HarmonyOS para probar hoy|"
        "Selección editorial de hoy|Elegidas por calificaciones, soporte multidispositivo y actualizaciones|"
        "Recién actualizadas|Sincronizadas directo desde GitHub Releases|"
        "Ranking de popularidad HarmonyOS|Ordenadas por descargas reales, reseñas y comunidad|"
        "Vida inteligente · Esenciales diarios|Apps útiles para tu hogar y rutina diaria|"
        "{category} · App nativa destacada de HarmonyOS|{category} · App nativa HarmonyOS|"
        "Enfoque principal|Dispositivos compatibles|Última versión|"
        "Compatible con {devices}|Sincronizada en v{ver}|{stars} estrellas en GitHub|Disponible en AppGallery|Disponible en AppTest|"
        "Consola de desarrolladores Qmart|Vincula GitHub Release o sube un HAP automáticamente|Inicio con Google · Alertas de actualización|"
        "Qmart reúne lo mejor de las apps nativas HarmonyOS de código abierto e independientes."
    ),
    "it-IT": (
        "Installa|Ottieni|Vedi|Tutti|Altro|Classifiche|Carica|Pubblica|"
        "Sviluppatore verificato|{mins} MIN DI LETTURA|QMART STORY|QMART REDAZIONE|"
        "Telefono HarmonyOS|Tablet HarmonyOS|PC HarmonyOS|Dispositivi HarmonyOS|"
        "Produttività|Media|Social|Lettura|Sviluppo|Sistema|Stile di vita|Giochi|"
        "Coppia consigliata · Gemme community|Due ottime app open-source HarmonyOS da provare subito|"
        "Scelte editoriali di oggi|Selezionate per valutazioni, supporto multi-dispositivo e aggiornamenti|"
        "Aggiornate di recente|Sincronizzate dalle ultime GitHub Releases|"
        "Classifica HarmonyOS|Ordinata per installazioni reali, recensioni e popolarità|"
        "Vita smart · Essenziali quotidiani|App pratiche per casa, routine e vita di tutti i giorni|"
        "{category} · App nativa HarmonyOS molto apprezzata|{category} · App nativa HarmonyOS|"
        "Funzione principale|Dispositivi supportati|Ultima versione|"
        "Supporta {devices}|Sincronizzata alla v{ver}|{stars} stelle GitHub|Disponibile su AppGallery|Disponibile su AppTest|"
        "Console Sviluppatori Qmart|Collega GitHub Release o carica un HAP con sincronizzazione automatica|Accesso Google · Notifiche aggiornamenti|"
        "Qmart raccoglie le migliori app native HarmonyOS open-source e indipendenti."
    ),
    "nl-NL": (
        "Installeren|Download|Bekijk|Alles|Meer|Toplijsten|Uploaden|Publiceren|"
        "Geverifieerde ontwikkelaar|{mins} MIN LEESTIJD|QMART STORY|QMART REDACTIE|"
        "HarmonyOS-telefoon|HarmonyOS-tablet|HarmonyOS-pc|HarmonyOS-apparaten|"
        "Productiviteit|Media|Sociaal|Lezen|Ontwikkeling|Systeem|Lifestyle|Games|"
        "Duo-aanraders · Communityparels|Twee uitstekende open-source HarmonyOS-apps om te proberen|"
        "Redactiekeuze vandaag|Geselecteerd op beoordelingen, ondersteuning en updates|"
        "Recent bijgewerkt|Direct gesynchroniseerd met de nieuwste GitHub Releases|"
        "HarmonyOS Toplijst|Gerangschikt op echte installaties, beoordelingen en populariteit|"
        "Slim leven · Dagelijkse essentials|Handige apps voor thuis en elke dag|"
        "{category} · Hoog gewaardeerde HarmonyOS-app|{category} · Native HarmonyOS-app|"
        "Kernfunctie|Apparaatondersteuning|Nieuwste versie|"
        "Ondersteunt {devices}|Gesynchroniseerd op v{ver}|{stars} GitHub Stars|Beschikbaar in AppGallery|Beschikbaar op AppTest|"
        "Qmart Ontwikkelaarsconsole|Koppel GitHub Release of upload HAP automatisch|Google-login · Automatische update-meldingen|"
        "Qmart verzamelt de beste open-source en indie HarmonyOS-apps voor elk apparaat."
    ),
    "pt-PT": (
        "Instalar|Obter|Ver|Tudo|Mais|Top tabelas|Enviar|Publicar|"
        "Programador verificado|{mins} MIN DE LEITURA|QMART STORY|QMART EDITORIAL|"
        "Telemóvel HarmonyOS|Tablet HarmonyOS|PC HarmonyOS|Dispositivos HarmonyOS|"
        "Produtividade|Multimédia|Social|Leitura|Desenvolvimento|Sistema|Estilo de vida|Jogos|"
        "Dupla recomendada · Pérolas da comunidade|Duas excelentes apps open-source HarmonyOS para experimentar|"
        "Escolhas editoriais de hoje|Selecionadas por classificação, suporte e atualizações|"
        "Atualizadas recentemente|Sincronizadas diretamente com as GitHub Releases|"
        "Top popularidade HarmonyOS|Ordenadas por instalações reais e avaliação da comunidade|"
        "Vida inteligente · Essenciais do dia a dia|Apps úteis para casa e rotina diária|"
        "{category} · App nativa HarmonyOS destacada|{category} · App nativa HarmonyOS|"
        "Foco principal|Dispositivos suportados|Última versão|"
        "Suporta {devices}|Sincronizada na v{ver}|{stars} estrelas GitHub|Disponível na AppGallery|Disponível no AppTest|"
        "Consola de Programador Qmart|Associe GitHub Release ou carregue HAP automaticamente|Início Google · Alertas de atualização|"
        "O Qmart reúne as melhores apps nativas HarmonyOS open-source e independentes."
    ),
    "pt-BR": (
        "Instalar|Obter|Ver|Tudo|Mais|Mais populares|Enviar|Publicar|"
        "Desenvolvedor verificado|{mins} MIN DE LEITURA|QMART STORY|QMART EDITORIAL|"
        "Celular HarmonyOS|Tablet HarmonyOS|PC HarmonyOS|Dispositivos HarmonyOS|"
        "Produtividade|Mídia|Social|Leitura|Desenvolvimento|Sistema|Estilo de vida|Jogos|"
        "Dupla em destaque · Joias da comunidade|Dois apps open-source de HarmonyOS que valem o teste|"
        "Escolhas do editor hoje|Selecionados por avaliações, adaptação e atualizações|"
        "Atualizados recentemente|Sincronizados direto das GitHub Releases|"
        "Top ranking HarmonyOS|Classificados por instalações reais e notas da comunidade|"
        "Vida inteligente · Essenciais do dia a dia|Apps práticos para casa e rotina|"
        "{category} · App nativo HarmonyOS bem avaliado|{category} · App nativo HarmonyOS|"
        "Foco principal|Dispositivos compatíveis|Última versão|"
        "Compatível com {devices}|Sincronizado na v{ver}|{stars} estrelas no GitHub|Disponível na AppGallery|Disponível no AppTest|"
        "Console de Desenvolvedor Qmart|Vincule GitHub Release ou envie HAP com sincronização automática|Login Google · Alertas automáticos|"
        "O Qmart reúne os melhores apps nativos HarmonyOS de código aberto e independentes."
    ),
    "ar": (
        "تثبيت|الحصول|عرض|الكل|المزيد|الأكثر شعبية|رفع|نشر|"
        "مطوّر موثّق|{mins} دقائق للقراءة|قصة QMART|تحرير QMART|"
        "هاتف HarmonyOS|جهاز لوحي HarmonyOS|حاسوب HarmonyOS|أجهزة HarmonyOS|"
        "الإنتاجية|الوسائط|التواصل|القراءة|التطوير|النظام|أسلوب الحياة|الألعاب|"
        "ثنائي مميز · جواهر المجتمع|تطبيقان رائعان مفتوحا المصدر لنظام HarmonyOS يستحقان التجربة|"
        "اختيارات المحرر اليوم|مختارة بناءً على تقييمات المجتمع وجودة التوافق والتحديثات|"
        "تحديثات حديثة · تطبيقات نشطة|تتم المزامنة مباشرة من أحدث إصدارات GitHub|"
        "قائمة الأعلى تقييماً على HarmonyOS|مرتّبة حسب التثبيتات الفعلية وتقييمات المجتمع|"
        "حياة ذكية · أساسيات يومية|تطبيقات عملية للمنزل والروتين اليومي|"
        "{category} · تطبيق HarmonyOS أصلي عالي التقييم|{category} · تطبيق HarmonyOS أصلي|"
        "الوظيفة الأساسية|الأجهزة المدعومة|أحدث إصدار|"
        "يدعم {devices}|محدّث إلى v{ver}|{stars} نجمة على GitHub|متوفر على AppGallery|متاح على AppTest|"
        "لوحة مطوّري Qmart|اربط إصدار GitHub أو ارفع ملف HAP للمزامنة التلقائية|تسجيل دخول Google · تنبيهات تحديث تلقائية|"
        "يجمع Qmart أفضل تطبيقات HarmonyOS الأصلية مفتوحة المصدر والمستقلة لتصل لكل جهاز بسهولة."
    ),
    "id-ID": (
        "Pasang|Dapatkan|Lihat|Semua|Lainnya|Peringkat Teratas|Unggah|Terbitkan|"
        "Pengembang Terverifikasi|{mins} MENIT BACA|CERITA QMART|REDAKSI QMART|"
        "Ponsel HarmonyOS|Tablet HarmonyOS|PC HarmonyOS|Perangkat HarmonyOS|"
        "Produktivitas|Media|Sosial|Bacaan|Pengembang|Utilitas|Gaya Hidup|Game|"
        "Pilihan Ganda · Permata Komunitas|Dua aplikasi open-source HarmonyOS unggulan dari bidang berbeda|"
        "Pilihan Editor Hari Ini|Dikurasi dari rating komunitas, dukungan multi-perangkat, dan pembaruan|"
        "Baru Diperbarui · Aplikasi Aktif|Tersinkron langsung dari GitHub Release terbaru|"
        "Peringkat Populer HarmonyOS|Diurutkan berdasarkan pemasangan nyata dan rating komunitas|"
        "Hidup Cerdas · Esensial Harian|Aplikasi praktis untuk rumah dan aktivitas harian|"
        "{category} · Aplikasi Native HarmonyOS Terbaik|{category} · Aplikasi Native HarmonyOS|"
        "Fokus Utama|Dukungan Perangkat|Versi Terbaru|"
        "Mendukung {devices}|Tersinkron v{ver}|{stars} Bintang GitHub|Tersedia di AppGallery|Tersedia di AppTest|"
        "Konsol Pengembang Qmart|Tautkan GitHub Release atau unggah HAP dengan sinkronisasi otomatis|Masuk Google · Notifikasi Pembaruan|"
        "Qmart menghadirkan aplikasi native HarmonyOS open-source dan indie terbaik ke setiap perangkat."
    ),
    "vi-VN": (
        "Cài đặt|Nhận|Xem|Tất cả|Thêm|Bảng xếp hạng|Tải lên|Phát hành|"
        "Nhà phát triển đã xác minh|{mins} PHÚT ĐỌC|CÂU CHUYỆN QMART|BIÊN TẬP QMART|"
        "Điện thoại HarmonyOS|Máy tính bảng HarmonyOS|PC HarmonyOS|Thiết bị HarmonyOS|"
        "Hiệu suất|Giải trí|Mạng xã hội|Đọc sách|Lập trình|Hệ thống|Đời sống|Trò chơi|"
        "Bộ đôi nổi bật · Ứng dụng cộng đồng|Hai ứng dụng mã nguồn mở HarmonyOS xuất sắc đáng trải nghiệm|"
        "Tuyển chọn biên tập hôm nay|Chọn lọc theo đánh giá cộng đồng, độ tương thích và tần suất cập nhật|"
        "Mới cập nhật · Phát triển sôi nổi|Đồng bộ trực tiếp từ bản phát hành GitHub mới nhất|"
        "Bảng xếp hạng HarmonyOS|Xếp hạng theo lượt cài đặt thực tế và đánh giá cộng đồng|"
        "Sống thông minh · Tiện ích mỗi ngày|Ứng dụng hữu ích cho nhà thông minh và sinh hoạt hàng ngày|"
        "{category} · Ứng dụng HarmonyOS đánh giá cao|{category} · Ứng dụng gốc HarmonyOS|"
        "Trọng tâm|Thiết bị hỗ trợ|Phiên bản mới nhất|"
        "Hỗ trợ {devices}|Đã đồng bộ v{ver}|{stars} sao GitHub|Có trên AppGallery|Mở trên AppTest|"
        "Bảng điều khiển Qmart Developer|Liên kết GitHub Release hoặc tải HAP để đồng bộ tự động|Đăng nhập Google · Thông báo cập nhật|"
        "Qmart tổng hợp các ứng dụng gốc HarmonyOS mã nguồn mở và độc lập chất lượng cao."
    ),
    "th-TH": (
        "ติดตั้ง|รับ|ดู|ทั้งหมด|เพิ่มเติม|อันดับยอดนิยม|อัปโหลด|เผยแพร่|"
        "นักพัฒนาที่ยืนยันแล้ว|อ่านประมาณ {mins} นาที|เรื่องราว QMART|กองบรรณาธิการ QMART|"
        "มือถือ HarmonyOS|แท็บเล็ต HarmonyOS|พีซี HarmonyOS|อุปกรณ์ HarmonyOS|"
        "ประสิทธิภาพ|สื่อบันเทิง|โซเชียล|การอ่าน|นักพัฒนา|ระบบ|ไลฟ์สไตล์|เกม|"
        "คู่เด่นแนะนำ · แอปคุณภาพจากชุมชน|สองแอปโอเพนซอร์ส HarmonyOS คะแนนสูงที่น่าลองใช้|"
        "คัดสรรโดยบรรณาธิการวันนี้|คัดเลือกจากคะแนนรีวิว การรองรับหลายอุปกรณ์ และการอัปเดต|"
        "อัปเดตล่าสุด · แอปที่พัฒนาต่อเนื่อง|ซิงก์ตรงจาก GitHub Release เวอร์ชันล่าสุด|"
        "อันดับแอปยอดนิยม HarmonyOS|จัดอันดับจากยอดติดตั้งจริงและคะแนนจากชุมชน|"
        "สมาร์ตไลฟ์ · แอปใช้งานประจำวัน|ช่วยให้ชีวิตประจำวันและสมาร์ตโฮมสะดวกขึ้น|"
        "{category} · แอปเนทีฟ HarmonyOS คะแนนสูง|{category} · แอปเนทีฟ HarmonyOS|"
        "จุดเด่นหลัก|อุปกรณ์ที่รองรับ|เวอร์ชันล่าสุด|"
        "รองรับ {devices}|ซิงก์ถึง v{ver}|{stars} ดาวบน GitHub|มีบน AppGallery|เปิดทดสอบบน AppTest|"
        "คอนโซลนักพัฒนา Qmart|เชื่อมต่อ GitHub Release หรืออัปโหลด HAP อัตโนมัติ|เข้าสู่ระบบ Google · แจ้งเตือนอัปเดต|"
        "Qmart รวบรวมแอปเนทีฟ HarmonyOS โอเพนซอร์สและอินดี้คุณภาพดีไว้ในที่เดียว"
    ),
    "ms-MY": (
        "Pasang|Dapatkan|Lihat|Semua|Lagi|Carta Teratas|Muat Naik|Terbitkan|"
        "Pembangun Disahkan|{mins} MINIT BACAAN|KISAH QMART|SIDANG REDAKSI QMART|"
        "Telefon HarmonyOS|Tablet HarmonyOS|PC HarmonyOS|Peranti HarmonyOS|"
        "Produktiviti|Media|Sosial|Bacaan|Pembangun|Sistem|Gaya Hidup|Permainan|"
        "Pilihan Berganda · Permata Komuniti|Dua aplikasi sumber terbuka HarmonyOS cemerlang untuk dicuba|"
        "Pilihan Editor Hari Ini|Dipilih berdasarkan penilaian komuniti, keserasian dan kemas kini|"
        "Baru Dikemas Kini · Aplikasi Aktif|Disegerakkan terus daripada GitHub Release terkini|"
        "Carta Popular HarmonyOS|Disusun mengikut pemasangan sebenar dan penilaian komuniti|"
        "Hidup Pintar · Keperluan Harian|Aplikasi praktikal untuk rumah dan rutin harian|"
        "{category} · Aplikasi Natif HarmonyOS Terbaik|{category} · Aplikasi Natif HarmonyOS|"
        "Fokus Utama|Sokongan Peranti|Versi Terkini|"
        "Menyokong {devices}|Disegerak ke v{ver}|{stars} Bintang GitHub|Tersedia di AppGallery|Dibuka di AppTest|"
        "Konsol Pembangun Qmart|Pautkan GitHub Release atau muat naik HAP secara automatik|Log Masuk Google · Makluman Kemas Kini|"
        "Qmart menghimpunkan aplikasi natif HarmonyOS sumber terbuka dan indie berkualiti tinggi."
    ),
    "fil-PH": (
        "I-install|Kunin|Tingnan|Lahat|Higit pa|Top Charts|I-upload|I-publish|"
        "Beripikadong Developer|{mins} MIN BASAHIN|KWENTO NG QMART|EDITORYAL NG QMART|"
        "HarmonyOS Phone|HarmonyOS Tablet|HarmonyOS PC|Mga HarmonyOS Device|"
        "Produktibidad|Midya|Sosyal|Pagbabasa|Developer|Sistema|Pamumuhay|Mga Laro|"
        "Dalawang Tampok · Hiyas ng Komunidad|Dalawang mahusay na open-source HarmonyOS app na sulit subukan|"
        "Pili ng Editor Ngayon|Pinili ayon sa rating, suporta sa device, at aktibong update|"
        "Kamakailang Na-update|Direktang naka-sync mula sa pinakabagong GitHub Releases|"
        "Top Charts ng HarmonyOS|Naka-rank ayon sa totoong install at rating ng komunidad|"
        "Smart Living · Pang-araw-araw na App|Mga praktikal na app para sa tahanan at araw-araw|"
        "{category} · Mataas na Rating na HarmonyOS App|{category} · Native HarmonyOS App|"
        "Pangunahing Gamit|Suportadong Device|Pinakabagong Bersyon|"
        "Suportado sa {devices}|Naka-sync sa v{ver}|{stars} GitHub Stars|Nasa AppGallery|Bukas sa AppTest|"
        "Qmart Developer Console|I-link ang GitHub Release o mag-upload ng HAP nang awtomatiko|Google Sign-In · Mga Alerto sa Update|"
        "Pinagsasama ng Qmart ang mahuhusay na open-source at indie native HarmonyOS apps."
    ),
    "sw": (
        "Sakinisha|Pata|Tazama|Zote|Zaidi|Chati Kuu|Pakia|Chapisha|"
        "Msanidi Aliyethibitishwa|DAKIKA {mins} ZA KUSOMA|HADITHI YA QMART|UHARIRI WA QMART|"
        "Simu ya HarmonyOS|Kishikwambi cha HarmonyOS|PC ya HarmonyOS|Vifaa vya HarmonyOS|"
        "Tija|Vyombo vya Habari|Kijamii|Usomaji|Wasanidi|Mfumo|Maisha|Michezo|"
        "Chaguo Mbili · Vito vya Jamii|Programu mbili bora za chanzo huria za HarmonyOS za kujaribu|"
        "Chaguo la Mhariri Leo|Zimechaguliwa kwa ukadiriaji, utangamano na masasisho|"
        "Zilizosasishwa Hivi Karibuni|Zinasawazishwa moja kwa moja kutoka GitHub Releases|"
        "Chati Bora za HarmonyOS|Zimepangwa kwa usakinishaji halisi na ukadiriaji wa jamii|"
        "Maisha Mahiri · Muhimu za Kila Siku|Programu muhimu kwa nyumbani na shughuli za kila siku|"
        "{category} · Programu Bora ya Asili ya HarmonyOS|{category} · Programu ya HarmonyOS|"
        "Lengo Kuu|Vifaa Vinavyotumika|Toleo la Hivi Punde|"
        "Inatumia {devices}|Imesawazishwa v{ver}|Nyota {stars} za GitHub|Inapatikana AppGallery|Inapatikana AppTest|"
        "Dashibodi ya Msanidi wa Qmart|Unganisha GitHub Release au pakia HAP kiotomatiki|Ingia na Google · Arifa za Masasisho|"
        "Qmart inakusanya programu bora za asili za HarmonyOS kwa kila kifaa."
    ),
    "ru-RU": (
        "Установить|Скачать|Открыть|Все|Ещё|Топ чарты|Загрузить|Опубликовать|"
        "Проверенный разработчик|{mins} МИН ЧТЕНИЯ|ИСТОРИЯ QMART|РЕДАКЦИЯ QMART|"
        "Смартфон HarmonyOS|Планшет HarmonyOS|ПК HarmonyOS|Устройства HarmonyOS|"
        "Продуктивность|Мультимедиа|Общение|Чтение|Разработка|Система|Образ жизни|Игры|"
        "Две находки · Жемчужины сообщества|Два отличных open-source приложения HarmonyOS из разных категорий|"
        "Выбор редакции сегодня|Отобрано по отзывам, адаптации под экраны и регулярным обновлениям|"
        "Недавно обновлённые|Синхронизация напрямую с последними GitHub Releases|"
        "Топ приложений HarmonyOS|Рейтинг по реальным установкам, оценкам и популярности|"
        "Умная жизнь · Полезное на каждый день|Удобные приложения для дома и повседневных задач|"
        "{category} · Популярное нативное приложение HarmonyOS|{category} · Нативное приложение HarmonyOS|"
        "Основное|Поддержка устройств|Последняя версия|"
        "Поддерживает {devices}|Синхронизировано v{ver}|{stars} звёзд на GitHub|Доступно в AppGallery|Открыто в AppTest|"
        "Консоль разработчика Qmart|Подключите GitHub Release или загрузите HAP с автосинхронизацией|Вход через Google · Автоуведомления|"
        "Qmart собирает лучшие open-source и инди-приложения для HarmonyOS."
    ),
    "pl-PL": (
        "Zainstaluj|Pobierz|Zobacz|Wszystkie|Więcej|Ranking|Dodaj|Opublikuj|"
        "Zweryfikowany deweloper|{mins} MIN CZYTANIA|HISTORIA QMART|REDAKCJA QMART|"
        "Telefon HarmonyOS|Tablet HarmonyOS|PC HarmonyOS|Urządzenia HarmonyOS|"
        "Produktywność|Multimedia|Społeczność|Czytanie|Programowanie|System|Styl życia|Gry|"
        "Duet poleceń · Perełki społeczności|Dwie świetne aplikacje open-source na HarmonyOS warte sprawdzenia|"
        "Wybór redakcji na dziś|Wybrane na podstawie ocen, dopasowania i aktualizacji|"
        "Ostatnio zaktualizowane|Synchronizowane prosto z najnowszych GitHub Releases|"
        "Top ranking HarmonyOS|Ułożone według realnych instalacji i ocen społeczności|"
        "Inteligentne życie · Codzienne narzędzia|Praktyczne aplikacje do domu i codziennych spraw|"
        "{category} · Wysoko oceniana aplikacja HarmonyOS|{category} · Natywna aplikacja HarmonyOS|"
        "Główna funkcja|Obsługiwane urządzenia|Najnowsza wersja|"
        "Obsługuje {devices}|Zsynchronizowano v{ver}|{stars} gwiazdek GitHub|Dostępne w AppGallery|Otwarte w AppTest|"
        "Konsola Dewelopera Qmart|Połącz GitHub Release lub prześlij HAP z automatyczną synchronizacją|Logowanie Google · Powiadomienia o aktualizacjach|"
        "Qmart gromadzi najlepsze otwartoźródłowe i niezależne aplikacje natywne HarmonyOS."
    ),
    "tr-TR": (
        "Yükle|Al|Görüntüle|Tümü|Daha fazla|En İyiler|Yükle|Yayınla|"
        "Doğrulanmış Geliştirici|{mins} DK OKUMA|QMART HİKAYESİ|QMART EDİTÖR|"
        "HarmonyOS Telefon|HarmonyOS Tablet|HarmonyOS PC|HarmonyOS Cihazları|"
        "Üretkenlik|Medya|Sosyal|Okuma|Geliştirme|Sistem|Yaşam|Oyunlar|"
        "İkili Seçki · Topluluk Hazineleri|Farklı alanlardan denemeye değer iki açık kaynak HarmonyOS uygulaması|"
        "Bugünün Editör Seçimleri|Topluluk puanı, çoklu cihaz uyumu ve güncellemelere göre seçildi|"
        "Yeni Güncellenen Uygulamalar|En güncel GitHub Release sürümlerinden anında senkronize|"
        "HarmonyOS Popüler Listesi|Gerçek kurulumlar ve topluluk puanlarına göre sıralandı|"
        "Akıllı Yaşam · Günlük Vazgeçilmezler|Ev ve günlük işlerinizi kolaylaştıran yerel uygulamalar|"
        "{category} · Yüksek Puanlı Yerel HarmonyOS Uygulaması|{category} · Yerel HarmonyOS Uygulaması|"
        "Ana Odak|Cihaz Desteği|Son Sürüm|"
        "{devices} uyumlu|v{ver} senkronize edildi|{stars} GitHub Yıldızı|AppGallery'de Mevcut|AppTest'te Açık|"
        "Qmart Geliştirici Konsolu|GitHub Release bağlayın veya HAP yükleyerek otomatik senkronize edin|Google ile Giriş · Otomatik Güncelleme Bildirimi|"
        "Qmart, kaliteli açık kaynak ve bağımsız HarmonyOS uygulamalarını her cihaza ulaştırır."
    ),
}

_PARSED_UI: dict[str, dict[str, str]] = {}


def _ensure_ui() -> None:
    if _PARSED_UI:
        return
    for tag, packed in _UI_PACKS.items():
        parts = packed.split("|")
        _PARSED_UI[tag] = {
            key: (parts[i] if i < len(parts) else key)
            for i, key in enumerate(_UI_KEYS)
        }


def ui_t(key: str, lang: str = "zh-Hans", **kwargs: object) -> str:
    _ensure_ui()
    tag = normalize_lang(lang)
    val = _PARSED_UI.get(tag, _PARSED_UI["en-US"]).get(key) or _PARSED_UI["en-US"].get(key) or key
    if kwargs:
        for k, v in kwargs.items():
            val = val.replace("{" + k + "}", str(v))
    return val


def t_category(category: str, lang: str = "zh-Hans") -> str:
    key = f"cat_{category}"
    res = ui_t(key, lang)
    return category if res == key else res


def t_device_sentence(devices_csv: str, lang: str = "zh-Hans") -> str:
    tag = normalize_lang(lang)
    devs = [d.strip() for d in (devices_csv or "").split(",") if d.strip()]
    key_map = {"phone": "dev_phone", "tablet": "dev_tablet", "pc_2in1": "dev_pc"}
    labels = [ui_t(key_map[d], tag) for d in devs if d in key_map]
    if not labels:
        return ui_t("dev_fallback", tag)
    if len(labels) == 1:
        return labels[0]
    if tag in ("zh-Hans", "zh-Hant"):
        sep = "、"
        conj = "与" if tag == "zh-Hans" else "與"
        return sep.join(labels[:-1]) + conj + labels[-1]
    if tag == "ja-JP":
        return "・".join(labels)
    if tag == "ar":
        return " و".join(labels)
    return ", ".join(labels[:-1]) + " & " + labels[-1]


# Localized category collection taglines (for algorithmic collection_grid cards)
_CAT_TAGLINES_EN: dict[str, tuple[str, str]] = {
    "效率工具": ("Productivity Essentials", "Clean, distraction-free HarmonyOS tools built for daily focus"),
    "影音娱乐": ("Immersive Media & Audio", "4K video players, music libraries, and seamless casting"),
    "社交通讯": ("Social & Community Clients", "Lightweight native clients for chats, forums, and feeds"),
    "阅读资讯": ("Reading & Knowledge", "Focused readers for comics, RSS, books, and long-form stories"),
    "开发调试": ("Developer & Terminal Toolkit", "SSH, Git, local servers, and diagnostics right on HarmonyOS"),
    "系统增强": ("System & Network Utilities", "VPN, proxies, file transfers, and power-user utilities"),
    "生活服务": ("Smart Living & Home", "Everyday HarmonyOS utilities for smart home and personal organization"),
    "游戏": ("Featured Games & Emulators", "Classic emulators, rhythm games, and smooth native play"),
}

_CAT_TAGLINES_JA: dict[str, tuple[str, str]] = {
    "效率工具": ("仕事効率化 · 厳選コレクション", "毎日の作業を軽やかにする HarmonyOS ネイティブツール"),
    "影音娱乐": ("エンタメ · 映像と音楽の定番", "4K 再生・音楽ライブラリ・ストリーミングを快適に"),
    "社交通讯": ("ソーシャル · コミュニティ厳選", "チャットやフォーラムを快適に楽しめるネイティブクライアント"),
    "阅读资讯": ("読書・ニュース · 没入リーダー", "マンガ・小説・RSS を快適に読める HarmonyOS アプリ"),
    "开发调试": ("開発ツール · エンジニア必携", "SSH・デバッグ・端末ツールを HarmonyOS デバイスで完結"),
    "系统增强": ("システム強化 · ネットワーク＆ユーティリティ", "プロキシ・ファイル転送・システム管理をスマートに"),
    "生活服务": ("ライフスタイル · 暮らしの便利アプリ", "スマートホームや日々の管理をもっと心地よく"),
    "游戏": ("厳選ゲーム · エミュレータ＆カジュアル", "音ゲーや名作エミュレータをネイティブの滑らかさで"),
}

_CAT_TAGLINES_KO: dict[str, tuple[str, str]] = {
    "效率工具": ("생산성 · 핵심 도구 모음", "하루의 집중력을 높여주는 네이티브 HarmonyOS 유틸리티"),
    "影音娱乐": ("미디어 · 고화질 영상과 음악", "4K 재생, 음악 스트리밍, 미디어 서버를 쾌적하게"),
    "社交通讯": ("소셜 · 커뮤니티 필수 클라이언트", "메신저와 커뮤니티를 깔끔하게 즐기는 네이티브 앱"),
    "阅读资讯": ("독서 · 몰입감 있는 리더 모음", "만화, 전자책, RSS를 눈 편하게 읽는 HarmonyOS 앱"),
    "开发调试": ("개발 도구 · 엔지니어 필수팩", "SSH, 터미널, 디버깅 도구를 HarmonyOS에서 바로"),
    "系统增强": ("시스템 강화 · 네트워크 유틸리티", "프록시, 파일 전송, 시스템 제어를 한 번에"),
    "生活服务": ("라이프스타일 · 일상 편의 앱", "스마트홈과 일상 정리를 더욱 스마트하게"),
    "游戏": ("추천 게임 · 에뮬레이터 & 캐주얼", "리듬 게임과 클래식 에뮬레이터를 부드럽게"),
}

_CAT_TAGLINES_OTHER: dict[str, dict[str, tuple[str, str]]] = {
    "ja-JP": _CAT_TAGLINES_JA,
    "ko-KR": _CAT_TAGLINES_KO,
}


def t_category_tagline(category: str, lang: str = "zh-Hans") -> tuple[str, str]:
    tag = normalize_lang(lang)
    zh_defaults: dict[str, tuple[str, str]] = {
        "效率工具": ("效率进阶 · 职场与日常利器", "精选高口碑原生效率工具，释放多端生产力"),
        "影音娱乐": ("影音精选 · 4K 播放与音乐视听", "发掘口碑出众的媒体播放器、音乐与追番利器"),
        "社交通讯": ("社交通讯 · 轻量纯净社区客户端", "聚合热门社区、论坛与加密通讯的原生鸿蒙客户端"),
        "阅读资讯": ("深度阅读 · 漫画、电子书与 RSS", "沉浸式阅读体验，支持多源聚合与本地书库"),
        "开发调试": ("开发者工具箱 · 终端与调试神器", "极客与开源开发者必备的原生鸿蒙工程工具"),
        "系统增强": ("系统与网络 · 进阶玩家必备", "网络代理、内网穿透、文件互传与系统增强工具"),
        "生活服务": ("智慧生活 · 智能家居与实用助手", "让日常出行、家居控制与账单管理更省心"),
        "游戏": ("精选游戏 · 模拟器与休闲佳作", "在原生鸿蒙畅玩经典模拟器、音游与独立游戏"),
    }
    if tag == "zh-Hans":
        return zh_defaults.get(category, (f"{category} · 精选合集", f"探索 {category} 分类高分应用"))
    if tag == "zh-Hant":
        t_pair = zh_defaults.get(category, (f"{category} · 精选合集", f"探索 {category} 分类高分应用"))
        return to_zh_hant(t_pair[0]), to_zh_hant(t_pair[1])
    if tag in _CAT_TAGLINES_OTHER and category in _CAT_TAGLINES_OTHER[tag]:
        return _CAT_TAGLINES_OTHER[tag][category]
    if tag in ("en-US", "en-GB"):
        return _CAT_TAGLINES_EN.get(category, (f"{t_category(category, tag)} · Collection", f"Top HarmonyOS apps in {t_category(category, tag)}"))
    # Other locales: localized category name + clean localized tagline
    loc_cat = t_category(category, tag)
    return f"{loc_cat} · {ui_t('card_picks_title', tag)}", ui_t("card_picks_sub", tag)


# Localized metadata for the 11 curated DB Explore cards (IDs 1..11)
_CURATED_CARDS_EN: dict[int, tuple[str, str, str]] = {
    # id: (title, subtitle, editorial_lead)
    1: (
        "Essential Vibe Coding on HarmonyOS PC & Tablet",
        "AI-assisted coding workspaces and mobile terminal workflows built natively for HarmonyOS.",
        "Turning a HarmonyOS tablet or PC into a serious coding companion starts with responsive native tools that stay out of your way while you think, edit, and ship.",
    ),
    2: (
        "Qly: What Matters Comes First",
        "An AI-native HarmonyOS email client that surfaces important threads and keeps noise quiet.",
        "Email shouldn't demand constant triage. Qly pairs clean native HarmonyOS design with smart attention ranking so urgent conversations rise naturally while routine updates stay calm and organized.",
    ),
    3: (
        "Qilo: One Inbox for Every Global Chat",
        "Multi-protocol encrypted messaging built natively for HarmonyOS across phone, tablet, and PC.",
        "Jumping between separate chat apps fragments every conversation. Qilo brings your encrypted messaging protocols into one fluid native workspace with clean synchronization across devices.",
    ),
    4: (
        "Qflick & HarmonyOS 4K Cinema Highlights",
        "Smooth libmpv 4K playback, vibrant media players, and curated entertainment picks.",
        "When it's time to unwind, native hardware decoding and clean controls make all the difference. Led by Qflick, this collection brings together standout HarmonyOS video and media experiences.",
    ),
    5: (
        "Qwitter & This Week's Standout New Apps",
        "Fresh independent HarmonyOS releases winning praise across the community.",
        "Every week brings fresh native craft from independent HarmonyOS builders—starting with Qwitter and a curated lineup of fast, thoughtful apps worth installing today.",
    ),
    6: (
        "SafeHouse · Your Zero-Knowledge HarmonyOS Vault",
        "Liquid-glass native password manager with end-to-end encryption and cross-device sync.",
        "Security tools only protect you when they feel effortless to use every day. SafeHouse pairs zero-knowledge encryption with crisp HarmonyOS liquid-glass craft so credentials stay safe and close at hand.",
    ),
    7: (
        "Q-Series Native HarmonyOS Weekly Suite",
        "From AI mail and encrypted chat to 4K video and liquid-glass password vault—one complete native lineup.",
        "Built from the ground up for HarmonyOS across phone, tablet, and PC: Qly, Qilo, Qflick, Qwitter, and SafeHouse form a cohesive suite covering email, messaging, 4K streaming, timelines, and zero-knowledge security.",
    ),
    8: (
        "SafeHouse · Liquid-Glass Vault First Look",
        "A closer tour of SafeHouse's clean native interface and zero-knowledge security design.",
        "See how SafeHouse balances tactile liquid-glass clarity with serious vault cryptography across HarmonyOS phone, tablet, and desktop layouts.",
    ),
    9: (
        "Qly × Qflick · Work & Play Together",
        "Stay on top of important mail by day, unwind with crisp 4K video by night.",
        "Two flagship native HarmonyOS experiences covering both halves of the day: Qly keeps your inbox effortlessly focused during work hours, while Qflick delivers silky 4K playback when it's time to relax.",
    ),
    10: (
        "HarmonyOS Native Top Install Charts",
        "The most installed native apps across the Qmart community right now.",
        "Real installs reflect what HarmonyOS users keep on their home screens every day. Explore the top-performing open-source and indie apps leading the Qmart charts.",
    ),
    11: (
        "Open-Source HarmonyOS · One-Click GitHub Release Publishing",
        "Link your repository once—Qmart parses icons, bundle metadata, permissions, and keeps releases synced.",
        "Publishing native HarmonyOS apps shouldn't mean repeating manual upload forms on every tag. Connect your GitHub repository to Qmart to parse HAP/APP packages automatically and deliver updates straight to users.",
    ),
}

_CURATED_CARDS_JA: dict[int, tuple[str, str, str]] = {
    1: ("HarmonyOS PC・タブレット必携 Vibe Coding ツール", "ネイティブ端末で快適にコーディングできる開発ワークスペース。", "HarmonyOS の大画面で快適にコードを書くためのネイティブ開発環境を厳選して紹介します。"),
    2: ("Qly：大切なメールが、自然と前に", "AI が重要なスレッドを見極める HarmonyOS ネイティブメールクライアント。", "本当に大事な連絡が埋もれないように。Qly は洗練されたネイティブ体験と賢い優先順位付けで受信トレイを静かに整えます。"),
    3: ("Qilo：世界のチャットをひとつの受信箱に", "複数プロトコル対応の暗号化メッセンジャーを HarmonyOS で軽快に。", "バラバラだったチャットを一箇所に集約し、スマホ・タブレット・PC 間で快適にやり取りできます。"),
    4: ("Qflick ほか · HarmonyOS 4K シネマ特集", "libmpv 4K 再生をはじめとする高画質エンタメアプリを厳選。", "ネイティブ最適化による滑らかな 4K 再生と洗練された操作感。Qflick を筆頭に注目の動画・音楽アプリを紹介します。"),
    5: ("Qwitter と今週注目の新鋭アプリ", "コミュニティで高く評価されている最新の HarmonyOS ネイティブ作品。", "今週コミュニティで注目を集めた Qwitter と、毎日使いたくなる個性豊かなネイティブアプリをまとめました。"),
    6: ("SafeHouse · ゼロ知識暗号化パスワード金庫", "リキッドグラス UI とエンドツーエンド暗号化を備えた安全空間。", "毎日のログインを安全かつ軽快に。SafeHouse はゼロ知識設計と美しい HarmonyOS UI を両立したパスワード管理アプリです。"),
    7: ("Q シリーズ HarmonyOS 週間セレクション", "AI メール、暗号化チャット、4K 動画、パスワード金庫まで一挙に紹介。", "Qly・Qilo・Qflick・Qwitter・SafeHouse——仕事から娯楽、セキュリティまで揃う純血 HarmonyOS アプリ特集です。"),
    8: ("SafeHouse · リキッドグラス UI 先行プレビュー", "美しい液状ガラスデザインと強固な暗号化設計を詳しくチェック。", "SafeHouse が HarmonyOS のスマホ・タブレット・PC で描く洗練されたセキュリティ体験を覗いてみましょう。"),
    9: ("Qly × Qflick · 仕事もエンタメも極上に", "昼は AI メールで効率的に、夜は 4K 映像でリラックス。", "一日のオンとオフを彩る 2 本の定番アプリ。Qly でメールをスマートに片付け、Qflick で高画質動画を楽しめます。"),
    10: ("HarmonyOS ネイティブ人気インストールランキング", "Qmart コミュニティで今もっとも支持されているアプリ一覧。", "実際のインストール数とコミュニティ評価をもとに、今すぐ入れたい人気ネイティブアプリをランキング形式でご紹介します。"),
    11: ("オープンソース HarmonyOS · GitHub Release ワンクリック公開", "リポジトリ連携だけでアイコン・権限・バージョンを自動解析＆追従。", "GitHub リポジトリを連携するだけで HAP/APP を自動解析し、新バージョンの配信と更新通知まで自動化できます。"),
}

_CURATED_CARDS_KO: dict[int, tuple[str, str, str]] = {
    1: ("HarmonyOS PC·태블릿 필수 Vibe Coding 도구", "HarmonyOS 대화면에서 쾌적하게 코딩하는 네이티브 개발 환경.", "HarmonyOS 태블릿과 PC를 본격적인 개발 도구로 바꿔주는 네이티브 코딩 워크스페이스를 소개합니다."),
    2: ("Qly: 중요한 메일이 자연스럽게 앞에", "AI가 중요한 대화를 먼저 보여주는 HarmonyOS 네이티브 이메일 앱.", "중요한 메일을 놓치지 않도록 Qly가 깔끔한 네이티브 UI와 스마트 우선순위로 받은편지함을 정돈해 줍니다."),
    3: ("Qilo: 하나의 받은편지함으로 전 세계 채팅 연결", "멀티 프로토콜 암호화 메신저 통합 HarmonyOS 클라이언트.", "흩어진 메신저를 하나로 모아 폰·태블릿·PC 어디서나 일관된 암호화 채팅을 즐길 수 있습니다."),
    4: ("Qflick 외 · HarmonyOS 4K 시네마 컬렉션", "libmpv 4K 재생을 비롯한 고화질 미디어 앱 엄선.", "부드러운 하드웨어 디코딩과 깔끔한 컨트롤로 완성한 Qflick 및 대표 영상 앱을 만나보세요."),
    5: ("Qwitter와 이번 주 주목할 신규 앱", "커뮤니티에서 호평받는 최신 HarmonyOS 네이티브 앱 모음.", "이번 주 화제를 모은 Qwitter를 비롯해 완성도 높은 인디·오픈소스 앱들을 한자리에 모았습니다."),
    6: ("SafeHouse · 영지식 암호화 보안 금고", "리퀴드 글래스 디자인과 종단간 암호화를 갖춘 네이티브 비밀번호 관리자.", "강력한 보안과 매일 쓰기 편한 인터페이스를 결합한 SafeHouse로 계정 정보를 안전하게 지켜보세요."),
    7: ("Q 시리즈 HarmonyOS 주간 풀세트 추천", "AI 메일, 암호화 채팅, 4K 비디오, 보안 금고까지 한 번에.", "Qly, Qilo, Qflick, Qwitter, SafeHouse로 완성하는 순수 HarmonyOS 생산성·엔터테인먼트 스위트입니다."),
    8: ("SafeHouse · 리퀴드 글래스 UI 미리보기", "투명한 유리 질감 인터페이스와 영지식 보안 구조를 살펴보세요.", "SafeHouse가 HarmonyOS 기기 전반에 구현한 정교한 보안 UI를 미리 확인해 보세요."),
    9: ("Qly × Qflick · 업무와 엔터테인먼트의 완벽한 조합", "낮에는 AI 메일로 집중하고, 밤에는 4K 영상으로 여유롭게.", "하루의 일과 휴식을 책임지는 두 대표 앱 Qly와 Qflick의 실사용 매력을 소개합니다."),
    10: ("HarmonyOS 네이티브 인기 설치 차트", "지금 Qmart 커뮤니티에서 가장 많이 설치된 인기 앱 순위.", "실제 설치 수와 사용자 평가를 바탕으로 선정된 HarmonyOS 인기 네이티브 앱들을 확인하세요."),
    11: ("오픈소스 HarmonyOS · GitHub Release 원클릭 등록", "저장소만 연결하면 아이콘·권한·버전을 자동 분석하고 최신 버전을 동기화합니다.", "GitHub Release를 연결해 HAP/APP 패키지를 자동 파싱하고 사용자에게 손쉽게 업데이트를 배포해 보세요."),
}


# Expected slugs for legacy curated cards 1..9 so freshly deployed self-hosted instances
# that create unrelated apps under auto-increment IDs 1..9 never get overwritten with
# unrelated flagship titles/subtitles.
_CURATED_CARD_EXPECTED_SLUGS: dict[int, set[str]] = {
    1: {"qodex", "codex"},
    2: {"qly"},
    3: {"qilo"},
    4: {"qflick"},
    5: {"qwitter"},
    6: {"safehouse"},
    7: {"qly", "qilo", "qflick", "qwitter", "safehouse"},
    8: {"safehouse"},
    9: {"qly", "qflick"},
}


def _curated_card_matches_slugs(card_id: int, app_slugs: list[str] | None) -> bool:
    """Verify curated ID override only fires when app_slugs is absent or matches expected slugs."""
    if not app_slugs:
        return True
    expected = _CURATED_CARD_EXPECTED_SLUGS.get(card_id)
    if expected is None:
        return True
    slug_set = {s.strip().lower() for s in app_slugs if s and s.strip()}
    return bool(slug_set & expected)


def localize_eyebrow(
    eyebrow: str | None,
    lang: str,
    *,
    card_id: int | None = None,
    app_slugs: list[str] | None = None,
) -> str:
    tag = normalize_lang(lang)
    raw = (eyebrow or "").strip()
    if tag == "zh-Hans":
        return raw
    flagship_meta = get_flagship_card_meta(card_id, tag, app_slugs=app_slugs)
    if flagship_meta and flagship_meta.eyebrow:
        return flagship_meta.eyebrow
    if not raw:
        return ""
    if tag == "zh-Hant":
        return to_zh_hant(raw)
    if re.search(r"[\u4e00-\u9fff]", raw):
        return ui_t("qmart_editorial", tag)
    return raw


def localize_curated_card_fields(
    card_id: int,
    title: str,
    subtitle: str,
    action_label: str,
    lang: str,
    *,
    app_slugs: list[str] | None = None,
) -> tuple[str, str, str, str | None]:
    """Return localized (title, subtitle, action_label, editorial_lead_override) for a DB ExploreCard."""
    tag = normalize_lang(lang)
    if tag == "zh-Hans":
        return title, subtitle, action_label, None

    loc_action = to_zh_hant(action_label) if tag == "zh-Hant" else _localize_action_label(action_label, tag)

    flagship_meta = get_flagship_card_meta(card_id, tag, app_slugs=app_slugs)
    if flagship_meta is not None:
        return flagship_meta.title, flagship_meta.subtitle, loc_action, flagship_meta.editorial_lead

    if tag == "zh-Hant":
        return to_zh_hant(title), to_zh_hant(subtitle), loc_action, None

    if _curated_card_matches_slugs(card_id, app_slugs):
        if tag == "ja-JP" and card_id in _CURATED_CARDS_JA:
            t, s, lead = _CURATED_CARDS_JA[card_id]
            return t, s, loc_action, lead
        if tag == "ko-KR" and card_id in _CURATED_CARDS_KO:
            t, s, lead = _CURATED_CARDS_KO[card_id]
            return t, s, loc_action, lead
        if card_id in _CURATED_CARDS_EN:
            t, s, lead = _CURATED_CARDS_EN[card_id]
            return t, s, loc_action, lead
    return title, subtitle, loc_action, None


def _localize_action_label(label: str, lang: str) -> str:
    raw = (label or "").strip()
    mapping = {
        "安装": "install",
        "获取": "get",
        "查看": "view",
        "查看详情": "view",
        "查看专题": "view",
        "全部": "all",
        "更多": "more",
        "全部排行": "view_all_charts",
        "前往上传": "go_upload",
        "去发布": "go_publish",
    }
    key = mapping.get(raw)
    return ui_t(key, lang) if key else raw


# Category story intros for non-Chinese locales
_CAT_INTROS_EN: dict[str, str] = {
    "效率工具": "The best productivity tools never shout for attention—they bridge phone, tablet, and PC quietly, smoothing away the friction of daily work.",
    "影音娱乐": "Dim the lights, open a crisp native screen, and let smooth 4K playback and clean audio carry the evening.",
    "社交通讯": "Fewer noisy badges, more clarity—keeping the conversations and communities you care about in one calm native space.",
    "阅读资讯": "Slow down and give your eyes room to breathe. Great reading apps stay invisible so every scattered moment turns back into deep reading.",
    "开发调试": "Many of the best open-source tools start with one late-night thought: 'What if this HarmonyOS device could handle this natively?'",
    "系统增强": "What makes a device truly irreplaceable isn't marketing buzzwords—it's the quiet system-level details working seamlessly every day.",
    "生活服务": "When home lights, subscriptions, and daily routines run effortlessly, every day feels calmer and more in your hands.",
    "游戏": "From split-second rhythm gameplay in your palms to smooth high-frame-rate play on tablets, native HarmonyOS optimization brings pure joy back.",
}

_CAT_INTROS_JA: dict[str, str] = {
    "效率工具": "本当に手に馴染むツールは主張しすぎません。スマホ・タブレット・PC の間を自然につなぎ、日々の手間を静かに減らしてくれます。",
    "影音娱乐": "明かりを落として、クリアな画面を開く。ネイティブ最適化された映像と音が、一日の終わりに心地よい余白を届けます。",
    "社交通讯": "通知に振り回されず、大切な人やコミュニティとの会話だけをすっきり整理できるネイティブ体験を。",
    "阅读资讯": "少しペースを落として、目に優しい読書時間を。良いリーダーは前に出すぎず、細切れの時間を豊かな没入に変えてくれます。",
    "开发调试": "優れたオープンソースツールの多くは、「手元の HarmonyOS 端末だけで完結できたら」という開発者のひらめきから生まれます。",
    "系统增强": "毎日手放せなくなるデバイスを決めるのは、派手な言葉ではなく日々静かに支えてくれるシステム級の細部です。",
    "生活服务": "照明の操作やサブスク管理といった日常の細かな用事が整うほど、暮らしにゆとりが生まれます。",
    "游戏": "指先のミリ秒単位の操作からタブレット大画面の高フレーム描画まで、ネイティブ最適化が純粋な楽しさを引き出します。",
}

_CAT_INTROS_KO: dict[str, str] = {
    "效率工具": "정말 손에 익은 생산성 도구는 요란하지 않습니다. 폰과 태블릿, PC 사이를 자연스럽게 이어 일상의 번거로움을 덜어줍니다.",
    "影音娱乐": "조명을 낮추고 선명한 화면을 여는 순간, 매끄러운 영상과 사운드가 하루의 피로를 풀어줍니다.",
    "社交通讯": "불필요한 알림은 줄이고 소중한 대화와 커뮤니티만 깔끔하게 남겨두는 네이티브 메신저 경험입니다.",
    "阅读资讯": "잠시 속도를 늦추고 눈에 여유를 주세요. 좋은 리더 앱은 방해 없이 온전한 독서에 집중하게 해줍니다.",
    "开发调试": "많은 뛰어난 오픈소스 도구는 '내 손안의 HarmonyOS 기기에서 바로 해결할 수 있다면'이라는 생각에서 시작됩니다.",
    "系统增强": "기기를 진정으로 아끼게 만드는 것은 화려한 수식어가 아니라 매일 조용히 제 역할을 다하는 시스템 디테일입니다.",
    "生活服务": "스마트홈 조명부터 구독 관리까지 일상의 작은 일들을 정리해 두면 하루가 훨씬 여유로워집니다.",
    "游戏": "손끝의 정밀한 리듬부터 태블릿 대화면의 고주사율 플레이까지, 네이티브 최적화가 순수한 재미를 되살립니다.",
}


def t_category_story_intro(category: str, lang: str = "zh-Hans") -> str:
    tag = normalize_lang(lang)
    zh_intros = {
        "效率工具": "真正称手的工具从不喧宾夺主——它们在手机、平板与电脑之间安静衔接，把一天里最耗神的切换与重复悄然化解。",
        "影音娱乐": "晚间灯光暗下来，点开一块清澈的屏幕，让画面、声音与节奏自然流动，本身就是一天里最难得的松弛。",
        "社交通讯": "少一点红点撕扯，多一点清净分寸，把真正关心的人与社区讨论留在一个顺手的地方。",
        "阅读资讯": "慢下来，给眼睛留一点呼吸的余地。好的阅读器不抢戏，只替你把零散的片刻接回完整的思绪。",
        "开发调试": "许多让人拍案叫绝的开源工具，都始于某个深夜的一句念头——「要是手边这台鸿蒙设备自己就能搞定就好了」。",
        "系统增强": "决定你是否真正离不开一台设备的，往往不是发布会上的大词，而是那些每天默默运转的系统级细节。",
        "生活服务": "把家里的一盏灯、账单里的一笔续费都安顿妥帖，日子便多了一份不慌不忙的掌控感。",
        "游戏": "无论是在掌心指尖的毫秒节奏里，还是在平板大屏的高帧世界里，原生适配总能唤回最初纯粹的快乐。",
    }
    if tag == "zh-Hans":
        return zh_intros.get(category, "在原生鸿蒙生态逐渐丰满的路上，每一款经得起日用考验的作品，背后都有一套清晰而克制的设计选择。")
    if tag == "zh-Hant":
        return to_zh_hant(zh_intros.get(category, "在原生鸿蒙生态逐渐丰满的路上，每一款经得起日用考验的作品，背后都有一套清晰而克制的设计选择。"))
    if tag == "ja-JP":
        return _CAT_INTROS_JA.get(category, ui_t("story_fallback_lead", tag))
    if tag == "ko-KR":
        return _CAT_INTROS_KO.get(category, ui_t("story_fallback_lead", tag))
    if tag in ("en-US", "en-GB"):
        return _CAT_INTROS_EN.get(category, ui_t("story_fallback_lead", tag))
    return ui_t("story_fallback_lead", tag)


def t_multi_app_lead(card_id: int, card_title: str, app_names: list[str], categories: list[str], lang: str = "zh-Hans") -> str:
    tag = normalize_lang(lang)
    names_str = ("、" if tag in ("zh-Hans", "zh-Hant", "ja-JP") else ", ").join(app_names[:3])
    count = len(app_names)
    cats_loc = [t_category(c, tag) for c in list(dict.fromkeys(categories))[:3]]
    cats_str = ("、" if tag in ("zh-Hans", "zh-Hant", "ja-JP") else ", ").join(cats_loc)

    if tag == "zh-Hant":
        return to_zh_hant(
            f"这一期精选横跨 {cats_str}，将 {names_str} 等 {count} 款气质迥异的鸿蒙原生作品收进同一份专题，逐一拆解它们的核心功能与上手体验。"
        )
    if tag == "ja-JP":
        return f"今回の特集では {cats_str} 分野から {names_str} をはじめ全 {count} 本の HarmonyOS ネイティブアプリを厳選し、それぞれの強みと魅力をご紹介します。"
    if tag == "ko-KR":
        return f"이번 특집에서는 {cats_str} 분야의 {names_str} 등 총 {count}개의 HarmonyOS 네이티브 앱을 엄선해 핵심 기능과 실사용 포인트를 정리했습니다."
    if tag == "fr-FR":
        return f"Cette sélection réunit {count} applications natives HarmonyOS — dont {names_str} — dans les catégories {cats_str}, avec leurs points forts essentiels."
    if tag == "de-DE":
        return f"Diese Auswahl vereint {count} native HarmonyOS-Apps — darunter {names_str} — aus den Bereichen {cats_str} mit ihren wichtigsten Stärken."
    if tag in ("es-ES", "es-419"):
        return f"Esta edición reúne {count} apps nativas de HarmonyOS — entre ellas {names_str} — de {cats_str}, repasando sus funciones clave."
    if tag == "it-IT":
        return f"Questa raccolta riunisce {count} app native HarmonyOS — tra cui {names_str} — nelle categorie {cats_str}, esplorandone le funzioni principali."
    if tag == "nl-NL":
        return f"Deze selectie brengt {count} native HarmonyOS-apps samen — waaronder {names_str} — binnen {cats_str}, met hun belangrijkste mogelijkheden."
    if tag in ("pt-PT", "pt-BR"):
        return f"Esta seleção reúne {count} apps nativos HarmonyOS — incluindo {names_str} — em {cats_str}, destacando seus principais recursos."
    if tag == "ar":
        return f"تجمع هذه المختارات {count} تطبيقات أصلية لنظام HarmonyOS — من بينها {names_str} — ضمن فئات {cats_str} مع أبرز مزاياها."
    if tag == "ru-RU":
        return f"В этой подборке собраны {count} нативных приложений HarmonyOS — включая {names_str} — из категорий {cats_str} с разбором их ключевых возможностей."
    if tag == "pl-PL":
        return f"To zestawienie łączy {count} natywnych aplikacji HarmonyOS — w tym {names_str} — z kategorii {cats_str}, prezentując ich najważniejsze funkcje."
    if tag == "tr-TR":
        return f"Bu seçkide {cats_str} kategorilerinden {names_str} dahil {count} yerel HarmonyOS uygulamasının öne çıkan özelliklerini bir araya getirdik."
    if tag == "id-ID":
        return f"Pilihan ini menghimpun {count} aplikasi native HarmonyOS — termasuk {names_str} — dari kategori {cats_str} beserta keunggulan utamanya."
    if tag == "vi-VN":
        return f"Tuyển tập này giới thiệu {count} ứng dụng gốc HarmonyOS — gồm {names_str} — thuộc nhóm {cats_str} cùng những tính năng nổi bật."
    if tag == "th-TH":
        return f"คอลเลกชันนี้คัดสรรแอปเนทีฟ HarmonyOS ทั้งหมด {count} แอป รวมถึง {names_str} ในหมวด {cats_str} พร้อมจุดเด่นที่น่าสนใจ"
    if tag == "ms-MY":
        return f"Koleksi ini menghimpunkan {count} aplikasi natif HarmonyOS — termasuk {names_str} — daripada kategori {cats_str} bersama ciri utamanya."
    if tag == "fil-PH":
        return f"Pinagsasama ng koleksyong ito ang {count} native HarmonyOS apps — kabilang ang {names_str} — sa {cats_str} at ang kanilang pangunahing tampok."
    if tag == "sw":
        return f"Mkusanyiko huu unakusanya programu {count} za asili za HarmonyOS — zikiwemo {names_str} — katika {cats_str} na vipengele vyake vikuu."
    return (
        f"This collection brings together {count} native HarmonyOS apps across {cats_str}—including {names_str}—"
        f"highlighting what makes each one worth installing."
    )


def t_app_intro_fallback(app_name: str, dev_name: str, category: str, devices_txt: str, lang: str = "zh-Hans") -> str:
    tag = normalize_lang(lang)
    cat_loc = t_category(category, tag)
    if tag == "zh-Hans":
        return f"{app_name} 是社区开发者 {dev_name} 面向 {devices_txt} 维护的一款{cat_loc}应用。"
    if tag == "zh-Hant":
        return to_zh_hant(f"{app_name} 是社群開發者 {dev_name} 面向 {devices_txt} 維護的一款{cat_loc}應用。")
    if tag == "ja-JP":
        return f"{app_name} は {dev_name} が {devices_txt} 向けに開発・保守している{cat_loc}アプリです。"
    if tag == "ko-KR":
        return f"{app_name}은(는) {dev_name}이(가) {devices_txt} 환경을 위해 개발·유지보수하는 {cat_loc} 앱입니다."
    if tag == "fr-FR":
        return f"{app_name} est une application {cat_loc} maintenue par {dev_name} pour {devices_txt}."
    if tag == "de-DE":
        return f"{app_name} ist eine native {cat_loc}-App von {dev_name} für {devices_txt}."
    if tag in ("es-ES", "es-419"):
        return f"{app_name} es una app nativa de {cat_loc} mantenida por {dev_name} para {devices_txt}."
    if tag == "it-IT":
        return f"{app_name} è un'app nativa di {cat_loc} sviluppata da {dev_name} per {devices_txt}."
    if tag == "nl-NL":
        return f"{app_name} is een native {cat_loc}-app van {dev_name} voor {devices_txt}."
    if tag in ("pt-PT", "pt-BR"):
        return f"{app_name} é um app nativo de {cat_loc} mantido por {dev_name} para {devices_txt}."
    if tag == "ar":
        return f"{app_name} هو تطبيق {cat_loc} أصلي يطوّره {dev_name} لأجهزة {devices_txt}."
    if tag == "ru-RU":
        return f"{app_name} — нативное приложение в категории «{cat_loc}» от {dev_name} для {devices_txt}."
    if tag == "pl-PL":
        return f"{app_name} to natywna aplikacja z kategorii {cat_loc} rozwijana przez {dev_name} dla {devices_txt}."
    if tag == "tr-TR":
        return f"{app_name}, {dev_name} tarafından {devices_txt} için geliştirilen yerel bir {cat_loc} uygulamasıdır."
    if tag == "id-ID":
        return f"{app_name} adalah aplikasi native {cat_loc} yang dikembangkan oleh {dev_name} untuk {devices_txt}."
    if tag == "vi-VN":
        return f"{app_name} là ứng dụng gốc thuộc nhóm {cat_loc} do {dev_name} phát triển cho {devices_txt}."
    if tag == "th-TH":
        return f"{app_name} เป็นแอปเนทีฟหมวด{cat_loc}ที่พัฒนาโดย {dev_name} สำหรับ{devices_txt}"
    if tag == "ms-MY":
        return f"{app_name} ialah aplikasi natif {cat_loc} yang dibangunkan oleh {dev_name} untuk {devices_txt}."
    if tag == "fil-PH":
        return f"Ang {app_name} ay isang native {cat_loc} app na ginawa ng {dev_name} para sa {devices_txt}."
    if tag == "sw":
        return f"{app_name} ni programu ya asili ya {cat_loc} inayotengenezwa na {dev_name} kwa {devices_txt}."
    return f"{app_name} is a native {cat_loc} app maintained by {dev_name} for {devices_txt}."


def t_fallback_devices_detail(dev_name: str, devices_txt: str, lang: str = "zh-Hans") -> str:
    tag = normalize_lang(lang)
    if tag == "zh-Hans":
        return f"原生支持 {devices_txt}，由 {dev_name} 持续迭代维护。"
    if tag == "zh-Hant":
        return to_zh_hant(f"原生支援 {devices_txt}，由 {dev_name} 持續迭代維護。")
    if tag == "ja-JP":
        return f"{devices_txt} にネイティブ対応し、{dev_name} により継続的にアップデートされています。"
    if tag == "ko-KR":
        return f"{devices_txt}을(를) 네이티브 지원하며 {dev_name}이(가) 지속적으로 업데이트합니다."
    if tag == "ar":
        return f"يدعم {devices_txt} بشكل أصلي مع تحديثات مستمرة من {dev_name}."
    return f"Native support for {devices_txt}, actively maintained by {dev_name}."


def t_fallback_latest_detail(ver: str, lang: str = "zh-Hans") -> str:
    tag = normalize_lang(lang)
    if tag == "zh-Hans":
        return f"已同步 v{ver} 安装包，支持 Qmart 一键追更。"
    if tag == "zh-Hant":
        return to_zh_hant(f"已同步 v{ver} 安裝包，支援 Qmart 一鍵追更。")
    if tag == "ja-JP":
        return f"最新 v{ver} パッケージを同期済み。Qmart からワンタップで更新できます。"
    if tag == "ko-KR":
        return f"최신 v{ver} 패키지가 동기화되어 Qmart에서 원탭으로 업데이트할 수 있습니다."
    if tag == "ar":
        return f"متزامن مع الإصدار v{ver} مع تحديث بنقرة واحدة عبر Qmart."
    return f"Synced to v{ver} with one-tap updates on Qmart."


# Handcrafted localized short editorial profiles for flagship apps (non-Chinese locales)
FLAGSHIP_PROFILES_EN: dict[str, tuple[str, list[tuple[str, str]], str]] = {
    "qly": (
        "Qly is an AI-native HarmonyOS email client designed to separate urgent threads from noisy newsletters automatically. Built with HarmonyOS liquid-glass aesthetics across phone, tablet, and PC, it delivers fast offline search, instant summaries, and calm inbox focus.",
        [
            ("Smart Attention Ranking", "Surfaces important messages automatically while grouping low-priority mail cleanly."),
            ("AI Thread Summaries", "Distills long email chains into crisp action points without clutter."),
            ("Multi-Device HarmonyOS UI", "Adapts naturally across phone, tablet split-view, and HarmonyOS PC."),
        ],
        "When the right message always rises to the top, email stops feeling like a chore.",
    ),
    "qilo": (
        "Qilo brings multiple encrypted chat protocols into one clean, native HarmonyOS inbox. Instead of juggling separate bridges and background clients, you can read, reply, and stay synced across phone, tablet, and desktop effortlessly.",
        [
            ("Unified Encrypted Inbox", "Keep conversations across protocols in a single native workspace."),
            ("Adaptive Multi-Screen Layout", "Comfortable two-column chat view on HarmonyOS tablets and PCs."),
            ("Lightweight Native Engine", "Fast startup and low battery overhead compared to web wrappers."),
        ],
        "One calm inbox for every conversation that matters.",
    ),
    "qflick": (
        "Qflick 1.0 is an open-source native HarmonyOS video client powered by libmpv for 4K HDR hardware-accelerated playback. Recent 1.0 milestones bring major standby power savings via WebPowerCoordinator, gapless background-to-foreground audio recovery with Fmp4AudioCover, a draggable mini-player, and glitch-free ABR transitions.",
        [
            ("1.0 Standby Power Optimization", "WebPowerCoordinator pauses hidden WebViews and idle wakeups without affecting background audio."),
            ("Gapless Background Audio Return", "Fmp4AudioCover ISO-BMFF AAC frame slicing plus smooth crossfade restores foreground video without silent gaps."),
            ("libmpv 4K HDR & Clean ABR", "Hardware decode whitelist and #EXT-X-DISCONTINUITY signaling prevent resolution-switch corruption."),
            ("Draggable Mini-Player & PiP", "In-app draggable mini-player, system PiP, Shorts gestures, offline downloads, and SQLite resume."),
        ],
        "Quiet battery life, seamless audio return, and sharp 4K—pure video playback free of distractions.",
    ),
    "qwitter": (
        "Qwitter 1.0.1 rebuilds the open-source HarmonyOS X client on a modular ArkUI V2 architecture with encrypted SQLite cache hydration, an embedded libmpv + OHCodec native video engine with infinite X video streams, connected threads, and a HarmonyOS 6 floating liquid-glass 4-tab bar.",
        [
            ("ArkUI V2 Modular Rewrite", "Event-driven GraphQL/REST interception, encrypted SQLite cache, and isolated @ObservedV2 post states."),
            ("libmpv + OHCodec Native Video", "Vulkan shader cache, 2-slot pre-warming, 1:1 vertical infinite X video feed, and HLS gallery downloads."),
            ("Connected Threads & Pure V2 Viewer", "Deduplicated comment trees, 1-tap quoted posts & media, 1/2/3/4-photo grids, and progressive paging."),
            ("Liquid-Glass 4-Tab Bar & DMs", "Floating glass navigation, 5-category search, API-first notifications, E2EE DM toggle, and 13 Q icons."),
        ],
        "Open-source under MIT—bringing global real-time conversation into one crisp pane of native glass.",
    ),
    "safehouse": (
        "SafeHouse is a zero-knowledge native HarmonyOS password vault wrapped in tactile liquid-glass design. Every secret is encrypted locally on your device before sync, giving you peace of mind without sacrificing everyday speed.",
        [
            ("Zero-Knowledge Encryption", "Master keys never leave your device; all vault items stay end-to-end encrypted."),
            ("Liquid-Glass Native Craft", "Clean, legible HarmonyOS UI across phone, tablet, and 2-in-1 PC."),
            ("Fast Vault Access", "Quick search, TOTP support, and structured credential organization."),
        ],
        "True security should feel calm, clear, and effortless.",
    ),
    "qodex": (
        "Qodex brings AI-assisted coding and project workflows natively to HarmonyOS tablets and PCs, letting developers review diffs, run tasks, and stay productive anywhere.",
        [
            ("Native Coding Companion", "Designed for wide HarmonyOS screens and keyboard workflows."),
            ("Fast Project Navigation", "Inspect repositories, tasks, and outputs smoothly on the go."),
        ],
        "Code and ship smoothly from your HarmonyOS workspace.",
    ),
}
