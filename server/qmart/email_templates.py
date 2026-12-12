"""24-language HTML and plain-text transactional email templates for Qmart Open Core.

Covers:
  - `render_app_published_email`: sent when a developer-owned app is published.
  - `render_app_claimed_email`: sent when an ownership claim handover completes.

Brand assets reference `/qmart-logo.png` under `public_base_url` (matching the
static web storefront asset), and copy reflects Qmart Open Core distribution
(GitHub Release metadata sync, official AppGallery / AppTest regional links,
and natively signed OpenHarmony packages).
"""
from __future__ import annotations

from dataclasses import dataclass
from html import escape
import re


SUPPORTED_EMAIL_LOCALES: tuple[str, ...] = (
    "zh-Hans",
    "zh-Hant",
    "en-US",
    "en-GB",
    "ja-JP",
    "ko-KR",
    "fr-FR",
    "de-DE",
    "es-ES",
    "es-419",
    "pt-PT",
    "pt-BR",
    "it-IT",
    "nl-NL",
    "ru-RU",
    "pl-PL",
    "tr-TR",
    "ar",
    "id-ID",
    "vi-VN",
    "th-TH",
    "ms-MY",
    "fil-PH",
    "sw",
)

RTL_LOCALES = {"ar"}

_CATEGORY_TRANSLATIONS: dict[str, dict[str, str]] = {
    "zh-Hans": {"效率工具": "效率工具", "影音娱乐": "影音娱乐", "社交通讯": "社交通讯", "阅读资讯": "阅读资讯", "开发调试": "开发调试", "系统增强": "系统增强", "生活服务": "生活服务", "游戏": "游戏"},
    "zh-Hant": {"效率工具": "效率工具", "影音娱乐": "影音娛樂", "社交通讯": "社交通訊", "阅读资讯": "閱讀資訊", "开发调试": "開發除錯", "系统增强": "系統增強", "生活服务": "生活服務", "游戏": "遊戲"},
    "en-US": {"效率工具": "Productivity", "影音娱乐": "Media & Entertainment", "社交通讯": "Social & Communication", "阅读资讯": "Reading & News", "开发调试": "Developer Tools", "系统增强": "System Utilities", "生活服务": "Lifestyle", "游戏": "Games"},
    "en-GB": {"效率工具": "Productivity", "影音娱乐": "Media & Entertainment", "社交通讯": "Social & Communication", "阅读资讯": "Reading & News", "开发调试": "Developer Tools", "系统增强": "System Utilities", "生活服务": "Lifestyle", "游戏": "Games"},
    "ja-JP": {"效率工具": "仕事効率化", "影音娱乐": "メディア・エンタメ", "社交通讯": "SNS・通信", "阅读资讯": "読書・ニュース", "开发调试": "開発ツール", "系统增强": "システム強化", "生活服务": "ライフスタイル", "游戏": "ゲーム"},
    "ko-KR": {"效率工具": "생산성", "影音娱乐": "미디어 · 엔터테인먼트", "社交通讯": "소셜 · 커뮤니케이션", "阅读资讯": "독서 · 뉴스", "开发调试": "개발자 도구", "系统增强": "시스템 유틸리티", "生活服务": "라이프스타일", "游戏": "게임"},
    "fr-FR": {"效率工具": "Productivité", "影音娱乐": "Multimédia", "社交通讯": "Social et communication", "阅读资讯": "Lecture et actualités", "开发调试": "Outils développeur", "系统增强": "Utilitaires système", "生活服务": "Vie quotidienne", "游戏": "Jeux"},
    "de-DE": {"效率工具": "Produktivität", "影音娱乐": "Medien & Unterhaltung", "社交通讯": "Soziales & Kommunikation", "阅读资讯": "Lesen & Nachrichten", "开发调试": "Entwicklertools", "系统增强": "System-Tools", "生活服务": "Lifestyle", "游戏": "Spiele"},
    "es-ES": {"效率工具": "Productividad", "影音娱乐": "Multimedia", "社交通讯": "Social y comunicación", "阅读资讯": "Lectura y noticias", "开发调试": "Desarrollo", "系统增强": "Utilidades del sistema", "生活服务": "Estilo de vida", "游戏": "Juegos"},
    "es-419": {"效率工具": "Productividad", "影音娱乐": "Multimedia", "社交通讯": "Social y comunicación", "阅读资讯": "Lectura y noticias", "开发调试": "Desarrollo", "系统增强": "Utilidades del sistema", "生活服务": "Estilo de vida", "游戏": "Juegos"},
    "pt-PT": {"效率工具": "Produtividade", "影音娱乐": "Multimédia", "社交通讯": "Social e comunicação", "阅读资讯": "Leitura e notícias", "开发调试": "Desenvolvimento", "系统增强": "Utilitários de sistema", "生活服务": "Estilo de vida", "游戏": "Jogos"},
    "pt-BR": {"效率工具": "Produtividade", "影音娱乐": "Mídia e entretenimento", "社交通讯": "Social e comunicação", "阅读资讯": "Leitura e notícias", "开发调试": "Desenvolvimento", "系统增强": "Utilitários do sistema", "生活服务": "Estilo de vida", "游戏": "Jogos"},
    "it-IT": {"效率工具": "Produttività", "影音娱乐": "Media e intrattenimento", "社交通讯": "Social e comunicazione", "阅读资讯": "Lettura e notizie", "开发调试": "Strumenti di sviluppo", "系统增强": "Utilità di sistema", "生活服务": "Stile di vita", "游戏": "Giochi"},
    "nl-NL": {"效率工具": "Productiviteit", "影音娱乐": "Media & entertainment", "社交通讯": "Sociaal & communicatie", "阅读资讯": "Lezen & nieuws", "开发调试": "Ontwikkelaarstools", "系统增强": "Systeemhulpprogramma's", "生活服务": "Lifestyle", "游戏": "Games"},
    "ru-RU": {"效率工具": "Продуктивность", "影音娱乐": "Медиа и развлечения", "社交通讯": "Общение", "阅读资讯": "Чтение и новости", "开发调试": "Инструменты разработки", "系统增强": "Системные утилиты", "生活服务": "Образ жизни", "游戏": "Игры"},
    "pl-PL": {"效率工具": "Produktywność", "影音娱乐": "Media i rozrywka", "社交通讯": "Społeczność i komunikacja", "阅读资讯": "Czytanie i wiadomości", "开发调试": "Narzędzia deweloperskie", "系统增强": "Narzędzia systemowe", "生活服务": "Styl życia", "游戏": "Gry"},
    "tr-TR": {"效率工具": "Üretkenlik", "影音娱乐": "Medya ve Eğlence", "社交通讯": "Sosyal ve İletişim", "阅读资讯": "Okuma ve Haberler", "开发调试": "Geliştirici Araçları", "系统增强": "Sistem Araçları", "生活服务": "Yaşam Tarzı", "游戏": "Oyunlar"},
    "ar": {"效率工具": "الإنتاجية", "影音娱乐": "الوسائط والترفيه", "社交通讯": "التواصل الاجتماعي", "阅读资讯": "القراءة والأخبار", "开发调试": "أدوات التطوير", "系统增强": "أدوات النظام", "生活服务": "أسلوب الحياة", "游戏": "الألعاب"},
    "id-ID": {"效率工具": "Produktivitas", "影音娱乐": "Media & Hiburan", "社交通讯": "Sosial & Komunikasi", "阅读资讯": "Bacaan & Berita", "开发调试": "Alat Pengembang", "系统增强": "Utilitas Sistem", "生活服务": "Gaya Hidup", "游戏": "Gim"},
    "vi-VN": {"效率工具": "Năng suất", "影音娱乐": "Đa phương tiện & Giải trí", "社交通讯": "Mạng xã hội & Liên lạc", "阅读资讯": "Đọc & Tin tức", "开发调试": "Công cụ phát triển", "系统增强": "Tiện ích hệ thống", "生活服务": "Đời sống", "游戏": "Trò chơi"},
    "th-TH": {"效率工具": "ประสิทธิภาพ", "影音娱乐": "สื่อและความบันเทิง", "社交通讯": "โซเชียลและการสื่อสาร", "阅读资讯": "การอ่านและข่าวสาร", "开发调试": "เครื่องมือนักพัฒนา", "系统增强": "เครื่องมือระบบ", "生活服务": "ไลฟ์สไตล์", "游戏": "เกม"},
    "ms-MY": {"效率工具": "Produktiviti", "影音娱乐": "Media & Hiburan", "社交通讯": "Sosial & Komunikasi", "阅读资讯": "Bacaan & Berita", "开发调试": "Alat Pembangun", "系统增强": "Utiliti Sistem", "生活服务": "Gaya Hidup", "游戏": "Permainan"},
    "fil-PH": {"效率工具": "Produktibidad", "影音娱乐": "Media at Libangan", "社交通讯": "Sosyal at Komunikasyon", "阅读资讯": "Pagbabasa at Balita", "开发调试": "Mga Tool ng Developer", "系统增强": "Mga Utility ng System", "生活服务": "Pamumuhay", "游戏": "Mga Laro"},
    "sw": {"效率工具": "Tija", "影音娱乐": "Midia na Burudani", "社交通讯": "Jamii na Mawasiliano", "阅读资讯": "Usomaji na Habari", "开发调试": "Zana za Msanidi", "系统增强": "Zana za Mfumo", "生活服务": "Mtindo wa Maisha", "游戏": "Michezo"},
}


def localize_email_category(category: str, locale: str) -> str:
    loc = normalize_email_locale(locale) or "en-US"
    table = _CATEGORY_TRANSLATIONS.get(loc) or _CATEGORY_TRANSLATIONS["en-US"]
    return table.get(category, category)


@dataclass(frozen=True)
class RenderedEmail:
    locale: str
    subject: str
    preheader: str
    html: str
    text: str


# Native 24-language copy packs for the "App Published / Congratulations" developer email
_TEMPLATE_PACKS: dict[str, dict[str, str]] = {
    "zh-Hans": {
        "lang_name": "简体中文",
        "eyebrow": "QMART 应用上架通知",
        "subject": "恭喜！您的应用「{app_name}」已正式上架 Qmart",
        "subject_featured": "恭喜！您的应用「{app_name}」已上架 Qmart 并入选首页精选",
        "preheader": "感谢您的精彩创作，{app_name} 现已在 Qmart 正式公开上架。",
        "greeting": "尊敬的 {developer_name}，您好：",
        "headline": "恭喜！「{app_name}」已正式上架 Qmart",
        "intro": "非常感谢您为原生鸿蒙生态带来的用心之作。您的应用已通过 Qmart 审核，现已正式公开上架，所有手机、平板与鸿蒙 PC 用户均可在 Qmart 发现并通过官方渠道获取。",
        "featured_note": "特别祝贺：您的应用已同时入选 Qmart 精选推荐，将获得更高的商店曝光与首页推荐流量。",
        "label_app": "应用名称",
        "label_version": "当前版本",
        "label_bundle": "应用包名",
        "label_category": "所属分类",
        "label_featured": "推荐位状态",
        "featured_badge": "已入选精选推荐",
        "cta_store": "在 Qmart 查看应用页",
        "cta_console": "打开开发者控制台",
        "tips_title": "后续运营小贴士",
        "tip_1": "若绑定了 GitHub 仓库，发布新的 Release 后可一键同步（可信源将自动跟进上线）。",
        "tip_2": "随时可在开发者控制台补充手机 / 平板 / PC 三端截图、演示视频及华为应用市场 / AppTest 渠道链接。",
        "tip_3": "欢迎在应用详情页关注用户评分与评论，与鸿蒙社区用户持续互动。",
        "closing": "再次感谢您对 Qmart 与原生鸿蒙独立开发社区的支持！如有任何问题，直接回复此邮件即可联系我们。",
        "signoff": "顺祝商祺，",
        "team": "Qmart 团队",
        "footer": "此邮件由 Qmart ({base_url}) 发送给应用归属开发者。如需协助请联系 {support_email}。",
    },
    "zh-Hant": {
        "lang_name": "繁體中文",
        "eyebrow": "QMART 應用上架通知",
        "subject": "恭喜！您的應用「{app_name}」已正式上架 Qmart",
        "subject_featured": "恭喜！您的應用「{app_name}」已上架 Qmart 並入選精選推薦",
        "preheader": "感謝您的精彩創作，{app_name} 現已在 Qmart 正式公開上架。",
        "greeting": "親愛的 {developer_name}，您好：",
        "headline": "恭喜！「{app_name}」已正式上架 Qmart",
        "intro": "非常感謝您為原生鴻蒙生態帶來的優秀作品。您的應用已通過 Qmart 審核，現已正式公開上架，所有手機、平板與鴻蒙 PC 用戶均可在 Qmart 探索並透過官方管道取得。",
        "featured_note": "特別祝賀：您的應用已同步入選 Qmart 精選推薦，將獲得更高的商店曝光。",
        "label_app": "應用名稱",
        "label_version": "目前版本",
        "label_bundle": "應用包名",
        "label_category": "所屬分類",
        "label_featured": "推薦狀態",
        "featured_badge": "已入選精選推薦",
        "cta_store": "在 Qmart 檢視應用頁",
        "cta_console": "開啟開發者控制台",
        "tips_title": "後續維運小提示",
        "tip_1": "若已綁定 GitHub 倉庫，發布新 Release 後可一鍵同步（可信源將自動跟進上架）。",
        "tip_2": "您可隨時在開發者控制台補充手機 / 平板 / PC 三端截圖、宣傳影片與 AppGallery / AppTest 連結。",
        "tip_3": "歡迎關注商店詳情頁的用戶評分與評論，與鴻蒙社群保持互動。",
        "closing": "再次感謝您對 Qmart 與原生鴻蒙開發者社群的支持！如有任何疑問，直接回覆此郵件即可聯繫我們。",
        "signoff": "祝一切順利，",
        "team": "Qmart 團隊",
        "footer": "此郵件由 Qmart ({base_url}) 寄送給應用歸屬開發者。如需協助請聯繫 {support_email}。",
    },
    "en-US": {
        "lang_name": "English (US)",
        "eyebrow": "QMART APP PUBLISHED",
        "subject": "Congratulations! \"{app_name}\" is now live on Qmart",
        "subject_featured": "Congratulations! \"{app_name}\" is live & Featured on Qmart",
        "preheader": "Thank you for building for HarmonyOS! {app_name} is now publicly available on Qmart.",
        "greeting": "Hi {developer_name},",
        "headline": "Congratulations! \"{app_name}\" is now live on Qmart",
        "intro": "Thank you for crafting and sharing your work with the native HarmonyOS community. Your app has passed review and is now live on Qmart for Phone, Tablet, and HarmonyOS PC users worldwide.",
        "featured_note": "Special congratulations: Your app has also been selected as a Featured Pick on Qmart for heightened storefront visibility.",
        "label_app": "App Name",
        "label_version": "Latest Version",
        "label_bundle": "Bundle Name",
        "label_category": "Category",
        "label_featured": "Spotlight",
        "featured_badge": "Featured Pick",
        "cta_store": "View Listing on Qmart",
        "cta_console": "Open Developer Console",
        "tips_title": "Helpful Next Steps",
        "tip_1": "If linked to GitHub, new Releases can be synced in one click (Trusted Sources update automatically).",
        "tip_2": "Enhance your listing anytime in the Developer Console with Phone, Tablet, and PC screenshots, promo videos, or AppGallery / AppTest links.",
        "tip_3": "Keep an eye on user ratings and reviews on your store page to connect with HarmonyOS users.",
        "closing": "Thank you again for helping grow the HarmonyOS ecosystem with Qmart! Simply reply to this email anytime if you need help.",
        "signoff": "Warm regards,",
        "team": "The Qmart Team",
        "footer": "Sent by Qmart ({base_url}) to the registered app owner. Questions? Reach us at {support_email}.",
    },
    "en-GB": {
        "lang_name": "English (UK)",
        "eyebrow": "QMART APP PUBLISHED",
        "subject": "Congratulations! \"{app_name}\" is now live on Qmart",
        "subject_featured": "Congratulations! \"{app_name}\" is live & Featured on Qmart",
        "preheader": "Thank you for building for HarmonyOS! {app_name} is now publicly listed on Qmart.",
        "greeting": "Hello {developer_name},",
        "headline": "Congratulations! \"{app_name}\" is now live on Qmart",
        "intro": "Thank you for creating and sharing your work with the native HarmonyOS community. Your app has passed review and is now publicly available on Qmart across Phone, Tablet, and HarmonyOS PC.",
        "featured_note": "Special congratulations: Your app has also been selected as a Featured Pick on Qmart for prominent storefront placement.",
        "label_app": "App Name",
        "label_version": "Latest Version",
        "label_bundle": "Bundle Name",
        "label_category": "Category",
        "label_featured": "Spotlight",
        "featured_badge": "Featured Pick",
        "cta_store": "View Listing on Qmart",
        "cta_console": "Open Developer Console",
        "tips_title": "Helpful Next Steps",
        "tip_1": "If connected to GitHub, future Releases can be synced with a single click (Trusted Sources publish automatically).",
        "tip_2": "You can update screenshots for Phone, Tablet, and PC, add promo videos, or attach AppGallery / AppTest links anytime in the Developer Console.",
        "tip_3": "Follow ratings and reviews on your listing page to stay connected with your users.",
        "closing": "Thank you once again for supporting the HarmonyOS community on Qmart. Reply directly to this email if we can assist with anything.",
        "signoff": "Kind regards,",
        "team": "The Qmart Team",
        "footer": "Sent by Qmart ({base_url}) to the registered app owner. Need assistance? Contact {support_email}.",
    },
    "ja-JP": {
        "lang_name": "日本語",
        "eyebrow": "QMART アプリ公開のお知らせ",
        "subject": "おめでとうございます！「{app_name}」が Qmart に公開されました",
        "subject_featured": "おめでとうございます！「{app_name}」が Qmart に公開・おすすめ選出されました",
        "preheader": "素晴らしいアプリをご提供いただきありがとうございます。{app_name} が Qmart で公開されました。",
        "greeting": "{developer_name} 様",
        "headline": "おめでとうございます！「{app_name}」が公開されました",
        "intro": "ネイティブ HarmonyOS コミュニティに素晴らしいアプリをご提供いただき、心より感謝申し上げます。審査が完了し、スマホ・タブレット・HarmonyOS PC 向けに Qmart で公開されました。",
        "featured_note": "あわせておめでとうございます！本アプリは Qmart の「おすすめ（Featured）」にも選出されました。",
        "label_app": "アプリ名",
        "label_version": "公開バージョン",
        "label_bundle": "パッケージ名",
        "label_category": "カテゴリ",
        "label_featured": "掲載ステータス",
        "featured_badge": "おすすめ選出",
        "cta_store": "Qmart ストアページを見る",
        "cta_console": "開発者コンソールを開く",
        "tips_title": "今後の運用ヒント",
        "tip_1": "GitHub リポジトリと連携している場合、新しい Release をワンクリックで同期できます（信頼ソース設定時は自動反映）。",
        "tip_2": "開発者コンソールから、スマホ・タブレット・PC 向けのスクリーンショットや紹介動画、AppGallery / AppTest リンクをいつでも更新できます。",
        "tip_3": "アプリ詳細ページのレビューや評価を通じて、ユーザーとの交流にお役立てください。",
        "closing": "Qmart と HarmonyOS 開発者コミュニティへのご協力に改めて感謝いたします。ご不明な点がございましたら、このメールに直接ご返信ください。",
        "signoff": "今後ともよろしくお願いいたします。",
        "team": "Qmart チーム",
        "footer": "このメールは Qmart ({base_url}) よりアプリ所有開発者様へお送りしています。お問い合わせ：{support_email}",
    },
    "ko-KR": {
        "lang_name": "한국어",
        "eyebrow": "QMART 앱 출시 안내",
        "subject": "축하합니다! \"{app_name}\" 앱이 Qmart에 정식 출시되었습니다",
        "subject_featured": "축하합니다! \"{app_name}\" 앱이 Qmart 출시 및 추천 앱으로 선정되었습니다",
        "preheader": "멋진 앱을 만들어 주셔서 감사합니다. 이제 Qmart에서 {app_name}을(를) 만나보실 수 있습니다.",
        "greeting": "{developer_name} 개발자님, 안녕하세요.",
        "headline": "축하합니다! \"{app_name}\"이(가) Qmart에 출시되었습니다",
        "intro": "네이티브 HarmonyOS 생태계에 훌륭한 앱을 선보여 주셔서 진심으로 감사드립니다. 심사가 완료되어 이제 스마트폰, 태블릿, HarmonyOS PC 사용자 모두가 Qmart에서 앱을 확인하고 공식 채널로 이용할 수 있습니다.",
        "featured_note": "특별 축하 안내: 본 앱이 Qmart 추천(Featured) 앱으로도 함께 선정되어 더 많은 사용자에게 노출됩니다.",
        "label_app": "앱 이름",
        "label_version": "현재 버전",
        "label_bundle": "패키지명",
        "label_category": "카테고리",
        "label_featured": "추천 상태",
        "featured_badge": "추천 앱 선정",
        "cta_store": "Qmart 스토어에서 보기",
        "cta_console": "개발자 콘솔 열기",
        "tips_title": "운영을 위한 팁",
        "tip_1": "GitHub 저장소를 연결하셨다면 새 Release 배포 시 클릭 한 번으로 동기화할 수 있습니다(신뢰 소스 설정 시 자동 반영).",
        "tip_2": "개발자 콘솔에서 언제든지 폰·태블릿·PC 스크린샷, 홍보 영상, AppGallery / AppTest 링크를 추가·수정하실 수 있습니다.",
        "tip_3": "스토어 페이지의 평점과 리뷰를 확인하며 사용자들과 소통해 보세요.",
        "closing": "Qmart와 HarmonyOS 개발자 커뮤니티에 함께해 주셔서 다시 한 번 감사드립니다. 도움이 필요하시면 이 메일에 바로 회신해 주세요.",
        "signoff": "감사합니다.",
        "team": "Qmart 팀 드림",
        "footer": "본 메일은 Qmart ({base_url})에서 앱 소유 개발자님께 발송되었습니다. 문의: {support_email}",
    },
    "fr-FR": {
        "lang_name": "Français",
        "eyebrow": "APPLICATION PUBLIÉE SUR QMART",
        "subject": "Félicitations ! « {app_name} » est désormais disponible sur Qmart",
        "subject_featured": "Félicitations ! « {app_name} » est publiée et mise en avant sur Qmart",
        "preheader": "Merci pour votre contribution à HarmonyOS ! {app_name} est maintenant en ligne sur Qmart.",
        "greeting": "Bonjour {developer_name},",
        "headline": "Félicitations ! « {app_name} » est en ligne sur Qmart",
        "intro": "Un grand merci pour votre travail au service de la communauté HarmonyOS native. Votre application a passé la vérification et est désormais disponible sur Qmart pour smartphone, tablette et PC HarmonyOS.",
        "featured_note": "Mention spéciale : votre application a également été choisie comme Sélection à la une sur Qmart.",
        "label_app": "Application",
        "label_version": "Version",
        "label_bundle": "Identifiant",
        "label_category": "Catégorie",
        "label_featured": "Mise en avant",
        "featured_badge": "Sélection à la une",
        "cta_store": "Voir la fiche sur Qmart",
        "cta_console": "Ouvrir la console développeur",
        "tips_title": "Conseils pour la suite",
        "tip_1": "Si un dépôt GitHub est lié, synchronisez vos nouvelles versions en un clic (mise à jour automatique pour les sources vérifiées).",
        "tip_2": "Ajoutez ou mettez à jour vos captures téléphone/tablette/PC, vidéos et liens AppGallery / AppTest depuis la console développeur.",
        "tip_3": "Suivez les notes et avis des utilisateurs directement sur la fiche de votre application.",
        "closing": "Merci encore de faire grandir l'écosystème HarmonyOS avec Qmart ! Répondez simplement à cet e-mail si vous avez besoin d'aide.",
        "signoff": "Bien cordialement,",
        "team": "L'équipe Qmart",
        "footer": "Envoyé par Qmart ({base_url}) au développeur propriétaire de l'application. Contact : {support_email}.",
    },
    "de-DE": {
        "lang_name": "Deutsch",
        "eyebrow": "QMART APP VERÖFFENTLICHT",
        "subject": "Herzlichen Glückwunsch! „{app_name}“ ist jetzt auf Qmart live",
        "subject_featured": "Herzlichen Glückwunsch! „{app_name}“ ist live & als Empfehlung auf Qmart",
        "preheader": "Vielen Dank für Ihren Beitrag zu HarmonyOS! {app_name} ist jetzt auf Qmart verfügbar.",
        "greeting": "Hallo {developer_name},",
        "headline": "Herzlichen Glückwunsch! „{app_name}“ ist jetzt auf Qmart live",
        "intro": "Vielen Dank für Ihre großartige App für die native HarmonyOS-Community. Ihre Einreichung wurde erfolgreich geprüft und ist ab sofort auf Qmart für Smartphone, Tablet und HarmonyOS PC verfügbar.",
        "featured_note": "Besondere Auszeichnung: Ihre App wurde zusätzlich als Featured Pick auf Qmart hervorgehoben.",
        "label_app": "App-Name",
        "label_version": "Version",
        "label_bundle": "Paketname",
        "label_category": "Kategorie",
        "label_featured": "Hervorhebung",
        "featured_badge": "Redaktions-Empfehlung",
        "cta_store": "App auf Qmart ansehen",
        "cta_console": "Entwicklerkonsole öffnen",
        "tips_title": "Nächste Schritte",
        "tip_1": "Bei verknüpftem GitHub-Repository lassen sich neue Releases mit einem Klick synchronisieren (bei vertrauenswürdigen Quellen automatisch).",
        "tip_2": "Ergänzen Sie jederzeit Screenshots für Smartphone, Tablet und PC, Promovideos sowie AppGallery- / AppTest-Links in der Konsole.",
        "tip_3": "Verfolgen Sie Bewertungen und Feedback auf Ihrer App-Seite, um mit der Community in Kontakt zu bleiben.",
        "closing": "Nochmals herzlichen Dank für Ihre Unterstützung von Qmart und HarmonyOS! Antworten Sie einfach auf diese E-Mail, falls Sie Hilfe benötigen.",
        "signoff": "Viele Grüße,",
        "team": "Ihr Qmart-Team",
        "footer": "Gesendet von Qmart ({base_url}) an den App-Eigentümer. Kontakt: {support_email}.",
    },
    "es-ES": {
        "lang_name": "Español (España)",
        "eyebrow": "APP PUBLICADA EN QMART",
        "subject": "¡Enhorabuena! «{app_name}» ya está publicada en Qmart",
        "subject_featured": "¡Enhorabuena! «{app_name}» ya está publicada y destacada en Qmart",
        "preheader": "Gracias por tu aporte a HarmonyOS. {app_name} ya está disponible en Qmart.",
        "greeting": "Hola, {developer_name}:",
        "headline": "¡Enhorabuena! «{app_name}» ya está disponible en Qmart",
        "intro": "Muchas gracias por crear y compartir tu aplicación con la comunidad nativa de HarmonyOS. Tu app ha superado la revisión y ya está publicada en Qmart para móvil, tablet y PC HarmonyOS a través de los canales oficiales.",
        "featured_note": "Enhorabuena adicional: tu aplicación también ha sido elegida como Destacada en Qmart para darle mayor visibilidad.",
        "label_app": "Aplicación",
        "label_version": "Versión",
        "label_bundle": "Paquete",
        "label_category": "Categoría",
        "label_featured": "Destacada",
        "featured_badge": "Selección destacada",
        "cta_store": "Ver ficha en Qmart",
        "cta_console": "Abrir consola de desarrollador",
        "tips_title": "Siguientes pasos recomendados",
        "tip_1": "Si vinculaste un repositorio de GitHub, podrás sincronizar cada nueva Release en un clic (o automáticamente si es fuente de confianza).",
        "tip_2": "Actualiza en cualquier momento tus capturas de móvil, tablet y PC, vídeos y enlaces de AppGallery / AppTest desde la consola.",
        "tip_3": "Revisa las valoraciones y reseñas de los usuarios en la página de tu app.",
        "closing": "¡Gracias de nuevo por impulsar el ecosistema HarmonyOS junto a Qmart! Responde directamente a este correo si necesitas ayuda.",
        "signoff": "Un saludo cordial,",
        "team": "El equipo de Qmart",
        "footer": "Enviado por Qmart ({base_url}) al desarrollador propietario de la app. Soporte: {support_email}.",
    },
    "es-419": {
        "lang_name": "Español (Latinoamérica)",
        "eyebrow": "APP PUBLICADA EN QMART",
        "subject": "¡Felicidades! \"{app_name}\" ya está disponible en Qmart",
        "subject_featured": "¡Felicidades! \"{app_name}\" ya está publicada y destacada en Qmart",
        "preheader": "Gracias por aportar a HarmonyOS. {app_name} ya está disponible en Qmart.",
        "greeting": "Hola, {developer_name}:",
        "headline": "¡Felicidades! \"{app_name}\" ya está en vivo en Qmart",
        "intro": "Muchas gracias por desarrollar y compartir tu app con la comunidad nativa de HarmonyOS. Ya pasó la revisión y está disponible en Qmart para celular, tablet y PC HarmonyOS.",
        "featured_note": "¡Felicidades extra! Tu app también fue elegida como Destacada en Qmart para recibir mayor visibilidad.",
        "label_app": "Aplicación",
        "label_version": "Versión",
        "label_bundle": "Paquete",
        "label_category": "Categoría",
        "label_featured": "Destacada",
        "featured_badge": "App destacada",
        "cta_store": "Ver app en Qmart",
        "cta_console": "Abrir consola de desarrollador",
        "tips_title": "Próximos pasos útiles",
        "tip_1": "Si conectaste GitHub, podrás sincronizar nuevas Releases con un clic (o automáticamente si es fuente confiable).",
        "tip_2": "Completa o actualiza capturas de teléfono, tablet y PC, videos y enlaces de AppGallery / AppTest cuando quieras.",
        "tip_3": "Sigue las calificaciones y comentarios de la comunidad en la ficha de tu app.",
        "closing": "¡Gracias nuevamente por hacer crecer HarmonyOS con Qmart! Responde a este correo si necesitas cualquier apoyo.",
        "signoff": "Saludos cordiales,",
        "team": "El equipo de Qmart",
        "footer": "Enviado por Qmart ({base_url}) al propietario de la aplicación. Contacto: {support_email}.",
    },
    "pt-PT": {
        "lang_name": "Português (Portugal)",
        "eyebrow": "APLICAÇÃO PUBLICADA NO QMART",
        "subject": "Parabéns! «{app_name}» já está disponível no Qmart",
        "subject_featured": "Parabéns! «{app_name}» foi publicada e destacada no Qmart",
        "preheader": "Obrigado pelo seu contributo para o HarmonyOS! {app_name} já está disponível no Qmart.",
        "greeting": "Olá, {developer_name},",
        "headline": "Parabéns! «{app_name}» já está publicada no Qmart",
        "intro": "Muito obrigado por criar e partilhar a sua aplicação com a comunidade HarmonyOS nativa. A revisão foi concluída e a sua app já está disponível no Qmart para telemóvel, tablet e PC HarmonyOS.",
        "featured_note": "Parabéns especiais: a sua aplicação também foi selecionada como Destaque no Qmart.",
        "label_app": "Aplicação",
        "label_version": "Versão",
        "label_bundle": "Pacote",
        "label_category": "Categoria",
        "label_featured": "Destaque",
        "featured_badge": "Seleção em destaque",
        "cta_store": "Ver página no Qmart",
        "cta_console": "Abrir consola de programador",
        "tips_title": "Próximos passos",
        "tip_1": "Com um repositório GitHub associado, pode sincronizar novas Releases num clique (ou automaticamente em fontes fidedignas).",
        "tip_2": "Atualize capturas de ecrã para telemóvel, tablet e PC, vídeos ou ligações AppGallery / AppTest na consola.",
        "tip_3": "Acompanhe as classificações e comentários dos utilizadores na página da sua aplicação.",
        "closing": "Obrigado novamente pelo seu apoio ao Qmart e à comunidade HarmonyOS! Responda a este e-mail sempre que precisar de ajuda.",
        "signoff": "Com os melhores cumprimentos,",
        "team": "A equipa Qmart",
        "footer": "Enviado pelo Qmart ({base_url}) ao programador proprietário da aplicação. Contacto: {support_email}.",
    },
    "pt-BR": {
        "lang_name": "Português (Brasil)",
        "eyebrow": "APP PUBLICADO NO QMART",
        "subject": "Parabéns! \"{app_name}\" já está disponível no Qmart",
        "subject_featured": "Parabéns! \"{app_name}\" está no ar e em Destaque no Qmart",
        "preheader": "Obrigado por contribuir com o HarmonyOS! {app_name} já está publicado no Qmart.",
        "greeting": "Olá, {developer_name},",
        "headline": "Parabéns! \"{app_name}\" já está no ar no Qmart",
        "intro": "Muito obrigado por criar e compartilhar seu app com a comunidade HarmonyOS nativa. Seu envio foi aprovado e já está publicado no Qmart para celular, tablet e PC HarmonyOS.",
        "featured_note": "Parabéns especiais: seu app também foi selecionado como Destaque no Qmart para ganhar ainda mais visibilidade.",
        "label_app": "Aplicativo",
        "label_version": "Versão",
        "label_bundle": "Pacote",
        "label_category": "Categoria",
        "label_featured": "Destaque",
        "featured_badge": "App em destaque",
        "cta_store": "Ver página no Qmart",
        "cta_console": "Abrir console de desenvolvedor",
        "tips_title": "Dicas para os próximos passos",
        "tip_1": "Se o app estiver conectado ao GitHub, sincronize novas Releases com um clique (ou automaticamente em fontes confiáveis).",
        "tip_2": "Adicione ou atualize capturas de celular, tablet e PC, vídeos e links do AppGallery / AppTest pelo console.",
        "tip_3": "Acompanhe avaliações e comentários dos usuários na página do seu app.",
        "closing": "Mais uma vez, obrigado por fortalecer o ecossistema HarmonyOS no Qmart! Basta responder a este e-mail se precisar de ajuda.",
        "signoff": "Um abraço,",
        "team": "Equipe Qmart",
        "footer": "Enviado pelo Qmart ({base_url}) ao desenvolvedor responsável pelo app. Suporte: {support_email}.",
    },
    "it-IT": {
        "lang_name": "Italiano",
        "eyebrow": "APP PUBBLICATA SU QMART",
        "subject": "Congratulazioni! «{app_name}» è ora disponibile su Qmart",
        "subject_featured": "Congratulazioni! «{app_name}» è live e In evidenza su Qmart",
        "preheader": "Grazie per il tuo contributo a HarmonyOS! {app_name} è ora disponibile su Qmart.",
        "greeting": "Ciao {developer_name},",
        "headline": "Congratulazioni! «{app_name}» è online su Qmart",
        "intro": "Grazie di cuore per aver realizzato e condiviso la tua app con la community HarmonyOS nativa. La revisione è stata completata e la tua app è ora pubblica su Qmart per smartphone, tablet e PC HarmonyOS.",
        "featured_note": "Congratulazioni speciali: la tua app è stata scelta anche tra le app In evidenza di Qmart.",
        "label_app": "App",
        "label_version": "Versione",
        "label_bundle": "Pacchetto",
        "label_category": "Categoria",
        "label_featured": "In evidenza",
        "featured_badge": "Scelta della redazione",
        "cta_store": "Apri scheda su Qmart",
        "cta_console": "Apri Console sviluppatori",
        "tips_title": "Consigli utili",
        "tip_1": "Se hai collegato GitHub, puoi sincronizzare le nuove Release in un clic (o automaticamente per le fonti attendibili).",
        "tip_2": "Aggiungi o aggiorna screenshot per smartphone, tablet e PC, video e link AppGallery / AppTest dalla console.",
        "tip_3": "Segui valutazioni e recensioni degli utenti sulla pagina della tua app.",
        "closing": "Grazie ancora per far crescere l'ecosistema HarmonyOS con Qmart! Rispondi a questa email se hai bisogno di supporto.",
        "signoff": "Cordiali saluti,",
        "team": "Il team di Qmart",
        "footer": "Inviata da Qmart ({base_url}) allo sviluppatore proprietario dell'app. Assistenza: {support_email}.",
    },
    "nl-NL": {
        "lang_name": "Nederlands",
        "eyebrow": "QMART APP GEPUBLICEERD",
        "subject": "Gefeliciteerd! \"{app_name}\" staat nu live op Qmart",
        "subject_featured": "Gefeliciteerd! \"{app_name}\" staat live & Uitgelicht op Qmart",
        "preheader": "Bedankt voor je bijdrage aan HarmonyOS! {app_name} is nu beschikbaar op Qmart.",
        "greeting": "Hallo {developer_name},",
        "headline": "Gefeliciteerd! \"{app_name}\" staat nu live op Qmart",
        "intro": "Hartelijk dank voor je bijdrage aan de native HarmonyOS-community. Je app is goedgekeurd en nu beschikbaar op Qmart voor telefoon, tablet en HarmonyOS PC.",
        "featured_note": "Extra felicitaties: je app is ook geselecteerd als Uitgelicht op Qmart voor extra zichtbaarheid.",
        "label_app": "App-naam",
        "label_version": "Versie",
        "label_bundle": "Pakketnaam",
        "label_category": "Categorie",
        "label_featured": "Uitgelicht",
        "featured_badge": "Uitgelichte keuze",
        "cta_store": "Bekijk op Qmart",
        "cta_console": "Open ontwikkelaarsconsole",
        "tips_title": "Handige vervolgstappen",
        "tip_1": "Met een gekoppelde GitHub-repo synchroniseer je nieuwe Releases met één klik (of automatisch bij vertrouwde bronnen).",
        "tip_2": "Werk op elk moment screenshots voor telefoon, tablet en PC, video's en AppGallery / AppTest-links bij in de console.",
        "tip_3": "Volg beoordelingen en reacties op je app-pagina om contact te houden met gebruikers.",
        "closing": "Nogmaals bedankt voor het versterken van HarmonyOS via Qmart! Beantwoord deze e-mail gerust als we kunnen helpen.",
        "signoff": "Met vriendelijke groet,",
        "team": "Het Qmart-team",
        "footer": "Verzonden door Qmart ({base_url}) aan de geregistreerde app-eigenaar. Contact: {support_email}.",
    },
    "ru-RU": {
        "lang_name": "Русский",
        "eyebrow": "ПРИЛОЖЕНИЕ ОПУБЛИКОВАНО В QMART",
        "subject": "Поздравляем! «{app_name}» теперь доступно в Qmart",
        "subject_featured": "Поздравляем! «{app_name}» опубликовано и попало в подборку Qmart",
        "preheader": "Спасибо за ваш вклад в HarmonyOS! {app_name} уже опубликовано в Qmart.",
        "greeting": "Здравствуйте, {developer_name}!",
        "headline": "Поздравляем! «{app_name}» опубликовано в Qmart",
        "intro": "Большое спасибо за ваш вклад в сообщество нативных приложений HarmonyOS. Приложение успешно прошло проверку и теперь доступно в Qmart для смартфонов, планшетов и ПК на HarmonyOS.",
        "featured_note": "Особые поздравления: ваше приложение также выбрано в категорию «Рекомендуемые» в Qmart.",
        "label_app": "Приложение",
        "label_version": "Версия",
        "label_bundle": "Пакет",
        "label_category": "Категория",
        "label_featured": "Подборка",
        "featured_badge": "Выбор редакции",
        "cta_store": "Открыть страницу в Qmart",
        "cta_console": "Консоль разработчика",
        "tips_title": "Полезные советы",
        "tip_1": "Если привязан репозиторий GitHub, новые релизы синхронизируются в один клик (а для доверенных источников — автоматически).",
        "tip_2": "В консоли разработчика можно в любое время обновить скриншоты для телефона, планшета и ПК, видео и ссылки AppGallery / AppTest.",
        "tip_3": "Следите за оценками и отзывами пользователей на странице вашего приложения.",
        "closing": "Ещё раз спасибо за развитие экосистемы HarmonyOS вместе с Qmart! Если нужна помощь — просто ответьте на это письмо.",
        "signoff": "С уважением,",
        "team": "Команда Qmart",
        "footer": "Письмо отправлено Qmart ({base_url}) владельцу приложения. Поддержка: {support_email}.",
    },
    "pl-PL": {
        "lang_name": "Polski",
        "eyebrow": "APLIKACJA OPUBLIKOWANA W QMART",
        "subject": "Gratulacje! „{app_name}” jest już dostępne w Qmart",
        "subject_featured": "Gratulacje! „{app_name}” jest już w Qmart jako Polecane",
        "preheader": "Dziękujemy za tworzenie dla HarmonyOS! {app_name} jest już opublikowane w Qmart.",
        "greeting": "Cześć {developer_name},",
        "headline": "Gratulacje! „{app_name}” jest już w Qmart",
        "intro": "Bardzo dziękujemy za stworzenie i udostępnienie aplikacji społeczności natywnego HarmonyOS. Aplikacja przeszła weryfikację i jest już dostępna w Qmart na telefony, tablety i komputery HarmonyOS.",
        "featured_note": "Dodatkowe gratulacje: Twoja aplikacja została wyróżniona jako Polecana w Qmart.",
        "label_app": "Aplikacja",
        "label_version": "Wersja",
        "label_bundle": "Pakiet",
        "label_category": "Kategoria",
        "label_featured": "Wyróżnienie",
        "featured_badge": "Polecane",
        "cta_store": "Zobacz stronę w Qmart",
        "cta_console": "Otwórz konsolę dewelopera",
        "tips_title": "Przydatne wskazówki",
        "tip_1": "Jeśli połączono repozytorium GitHub, nowe wydania można zsynchronizować jednym kliknięciem (zaufane źródła aktualizują się automatycznie).",
        "tip_2": "W konsoli dewelopera zawsze możesz dodać zrzuty ekranu dla telefonu, tabletu i PC, filmy oraz linki AppGallery / AppTest.",
        "tip_3": "Śledź oceny i opinie użytkowników na stronie swojej aplikacji.",
        "closing": "Jeszcze raz dziękujemy za rozwijanie ekosystemu HarmonyOS z Qmart! W razie pytań po prostu odpowiedz na tę wiadomość.",
        "signoff": "Pozdrawiamy,",
        "team": "Zespół Qmart",
        "footer": "Wysłano przez Qmart ({base_url}) do właściciela aplikacji. Kontakt: {support_email}.",
    },
    "tr-TR": {
        "lang_name": "Türkçe",
        "eyebrow": "QMART UYGULAMA YAYINLANDI",
        "subject": "Tebrikler! \"{app_name}\" artık Qmart'ta yayında",
        "subject_featured": "Tebrikler! \"{app_name}\" Qmart'ta yayında ve Öne Çıkanlar'da",
        "preheader": "HarmonyOS'a katkınız için teşekkürler! {app_name} artık Qmart'ta yayında.",
        "greeting": "Merhaba {developer_name},",
        "headline": "Tebrikler! \"{app_name}\" Qmart'ta yayında",
        "intro": "Yerel HarmonyOS topluluğu için geliştirdiğiniz harika uygulama için çok teşekkür ederiz. İnceleme tamamlandı ve uygulamanız artık telefon, tablet ve HarmonyOS PC kullanıcıları için Qmart'ta yayında.",
        "featured_note": "Özel tebrikler: Uygulamanız ayrıca Qmart Öne Çıkanlar seçkisine dahil edildi.",
        "label_app": "Uygulama",
        "label_version": "Sürüm",
        "label_bundle": "Paket Adı",
        "label_category": "Kategori",
        "label_featured": "Vitrin",
        "featured_badge": "Öne Çıkan Seçim",
        "cta_store": "Qmart Sayfasını Gör",
        "cta_console": "Geliştirici Konsolunu Aç",
        "tips_title": "Sonraki Adımlar",
        "tip_1": "GitHub deposu bağlıysa yeni Release sürümlerini tek tıkla eşitleyebilirsiniz (güvenilir kaynaklarda otomatik yayınlanır).",
        "tip_2": "Geliştirici Konsolundan telefon, tablet ve PC ekran görüntüleri, tanıtım videoları ve AppGallery / AppTest bağlantılarını dilediğiniz zaman güncelleyebilirsiniz.",
        "tip_3": "Uygulama sayfanızdaki kullanıcı puan ve yorumlarını takip edebilirsiniz.",
        "closing": "HarmonyOS ekosistemini Qmart ile büyüttüğünüz için tekrar teşekkürler! Herhangi bir sorunuz olursa bu e-postayı yanıtlamanız yeterli.",
        "signoff": "Sevgilerimizle,",
        "team": "Qmart Ekibi",
        "footer": "Bu e-posta Qmart ({base_url}) tarafından uygulama sahibine gönderildi. Destek: {support_email}.",
    },
    "ar": {
        "lang_name": "العربية",
        "eyebrow": "إشعار نشر تطبيق على QMART",
        "subject": "تهانينا! تطبيقك «{app_name}» أصبح متاحًا الآن على Qmart",
        "subject_featured": "تهانينا! تطبيقك «{app_name}» متاح الآن ومُميّز على Qmart",
        "preheader": "شكرًا لمساهمتك في مجتمع HarmonyOS! أصبح {app_name} منشورًا ومتاحًا الآن على Qmart.",
        "greeting": "مرحبًا {developer_name}،",
        "headline": "تهانينا! أصبح «{app_name}» منشورًا الآن على Qmart",
        "intro": "شكرًا جزيلًا على إبداعك ومساهمتك في مجتمع HarmonyOS الأصلي. لقد اجتاز تطبيقك المراجعة بنجاح وأصبح متاحًا الآن لجميع مستخدمي الهواتف والأجهزة اللوحية وحواسيب HarmonyOS عبر متجر Qmart.",
        "featured_note": "تهنئة خاصة: تم اختيار تطبيقك أيضًا ضمن التطبيقات المميزة (Featured) في Qmart لزيادة ظهوره في المتجر.",
        "label_app": "اسم التطبيق",
        "label_version": "الإصدار الحالي",
        "label_bundle": "معرّف الحزمة",
        "label_category": "الفئة",
        "label_featured": "حالة التمييز",
        "featured_badge": "اختيار مميز",
        "cta_store": "عرض صفحة التطبيق على Qmart",
        "cta_console": "فتح لوحة المطور",
        "tips_title": "نصائح مفيدة للخطوة التالية",
        "tip_1": "إذا كان التطبيق مرتبطًا بمستودع GitHub، يمكنك مزامنة الإصدارات الجديدة بنقرة واحدة (أو تلقائيًا للمصادر الموثوقة).",
        "tip_2": "يمكنك في أي وقت تحديث لقطات الشاشة للهاتف واللوحي والحاسوب ومقاطع الفيديو وروابط AppGallery وAppTest عبر لوحة المطور.",
        "tip_3": "تابع تقييمات ومراجعات المستخدمين على صفحة تطبيقك للتواصل مع مجتمع HarmonyOS.",
        "closing": "شكرًا مرة أخرى لدعمك Qmart ومجتمع مطوري HarmonyOS! يمكنك الرد مباشرةً على هذا البريد إذا احتجت إلى أي مساعدة.",
        "signoff": "مع أطيب التحيات،",
        "team": "فريق Qmart",
        "footer": "أُرسلت هذه الرسالة من Qmart ({base_url}) إلى مالك التطبيق. للدعم: {support_email}.",
    },
    "id-ID": {
        "lang_name": "Bahasa Indonesia",
        "eyebrow": "APLIKASI TAYANG DI QMART",
        "subject": "Selamat! \"{app_name}\" kini resmi tayang di Qmart",
        "subject_featured": "Selamat! \"{app_name}\" tayang & masuk Pilihan Unggulan Qmart",
        "preheader": "Terima kasih telah berkarya untuk HarmonyOS! {app_name} kini tersedia di Qmart.",
        "greeting": "Halo {developer_name},",
        "headline": "Selamat! \"{app_name}\" kini resmi tayang di Qmart",
        "intro": "Terima kasih banyak telah menghadirkan karya terbaik Anda untuk komunitas HarmonyOS. Aplikasi Anda telah lulus peninjauan dan kini tersedia di Qmart untuk pengguna ponsel, tablet, dan PC HarmonyOS.",
        "featured_note": "Selamat khusus: Aplikasi Anda juga terpilih sebagai Pilihan Unggulan (Featured) di Qmart untuk visibilitas lebih tinggi.",
        "label_app": "Nama Aplikasi",
        "label_version": "Versi Terbaru",
        "label_bundle": "Nama Paket",
        "label_category": "Kategori",
        "label_featured": "Sorotan",
        "featured_badge": "Pilihan Unggulan",
        "cta_store": "Lihat Halaman di Qmart",
        "cta_console": "Buka Konsol Pengembang",
        "tips_title": "Langkah Berikutnya",
        "tip_1": "Jika terhubung dengan GitHub, Release baru dapat disinkronkan dengan satu klik (otomatis untuk Sumber Tepercaya).",
        "tip_2": "Perbarui tangkapan layar ponsel/tablet/PC, video promosi, atau tautan AppGallery / AppTest kapan saja melalui Konsol Pengembang.",
        "tip_3": "Pantau rating dan ulasan pengguna di halaman aplikasi Anda.",
        "closing": "Sekali lagi terima kasih telah ikut membesarkan ekosistem HarmonyOS bersama Qmart! Balas email ini kapan saja jika Anda membutuhkan bantuan.",
        "signoff": "Salam hangat,",
        "team": "Tim Qmart",
        "footer": "Dikirim oleh Qmart ({base_url}) kepada pemilik aplikasi terdaftar. Hubungi kami di {support_email}.",
    },
    "vi-VN": {
        "lang_name": "Tiếng Việt",
        "eyebrow": "ỨNG DỤNG ĐÃ LÊN KỆ QMART",
        "subject": "Chúc mừng! \"{app_name}\" đã chính thức có mặt trên Qmart",
        "subject_featured": "Chúc mừng! \"{app_name}\" đã lên kệ & được Nổi bật trên Qmart",
        "preheader": "Cảm ơn bạn đã xây dựng cho HarmonyOS! {app_name} hiện đã chính thức có mặt trên Qmart.",
        "greeting": "Xin chào {developer_name},",
        "headline": "Chúc mừng! \"{app_name}\" đã chính thức phát hành trên Qmart",
        "intro": "Cảm ơn bạn rất nhiều vì đã mang đến sản phẩm tâm huyết cho cộng đồng HarmonyOS. Ứng dụng của bạn đã vượt qua kiểm duyệt và hiện hiển thị công khai trên Qmart cho điện thoại, máy tính bảng và PC HarmonyOS.",
        "featured_note": "Chúc mừng đặc biệt: Ứng dụng của bạn còn được chọn vào mục Đề xuất nổi bật (Featured) trên Qmart.",
        "label_app": "Tên ứng dụng",
        "label_version": "Phiên bản",
        "label_bundle": "Tên gói",
        "label_category": "Danh mục",
        "label_featured": "Đề xuất",
        "featured_badge": "Đề xuất nổi bật",
        "cta_store": "Xem trang ứng dụng trên Qmart",
        "cta_console": "Mở Bảng điều khiển Nhà phát triển",
        "tips_title": "Gợi ý tiếp theo",
        "tip_1": "Nếu đã liên kết kho GitHub, bạn có thể đồng bộ Release mới chỉ với một cú nhấp chuột (nguồn tin cậy sẽ tự động cập nhật).",
        "tip_2": "Cập nhật ảnh chụp màn hình điện thoại, máy tính bảng, PC, video hoặc liên kết AppGallery / AppTest bất cứ lúc nào.",
        "tip_3": "Theo dõi đánh giá và bình luận của người dùng ngay trên trang chi tiết ứng dụng.",
        "closing": "Một lần nữa cảm ơn bạn đã đồng hành cùng Qmart và cộng đồng HarmonyOS! Chỉ cần trả lời email này nếu bạn cần hỗ trợ.",
        "signoff": "Trân trọng,",
        "team": "Đội ngũ Qmart",
        "footer": "Được gửi bởi Qmart ({base_url}) tới nhà phát triển sở hữu ứng dụng. Hỗ trợ: {support_email}.",
    },
    "th-TH": {
        "lang_name": "ไทย",
        "eyebrow": "แจ้งเตือนแอปเผยแพร่บน QMART",
        "subject": "ยินดีด้วย! แอป \"{app_name}\" เผยแพร่บน Qmart เรียบร้อยแล้ว",
        "subject_featured": "ยินดีด้วย! แอป \"{app_name}\" เผยแพร่และได้รับเลือกเป็นแอปแนะนำบน Qmart",
        "preheader": "ขอบคุณที่สร้างสรรค์ผลงานให้ชุมชน HarmonyOS! ตอนนี้ {app_name} เผยแพร่บน Qmart แล้ว",
        "greeting": "สวัสดีคุณ {developer_name}",
        "headline": "ยินดีด้วย! \"{app_name}\" เผยแพร่บน Qmart แล้ว",
        "intro": "ขอขอบคุณอย่างยิ่งสำหรับผลงานคุณภาพที่คุณมอบให้ชุมชน HarmonyOS แอปของคุณผ่านการตรวจสอบเรียบร้อยแล้ว และเปิดให้ผู้ใช้มือถือ แท็บเล็ต และพีซี HarmonyOS เข้าชมและเข้าถึงผ่านช่องทางทางการได้แล้ววันนี้",
        "featured_note": "ขอแสดงความยินดีเพิ่มเติม: แอปของคุณได้รับคัดเลือกเป็นแอปแนะนำ (Featured) บน Qmart ด้วย",
        "label_app": "ชื่อแอป",
        "label_version": "เวอร์ชันล่าสุด",
        "label_bundle": "ชื่อแพ็กเกจ",
        "label_category": "หมวดหมู่",
        "label_featured": "สถานะแนะนำ",
        "featured_badge": "แอปแนะนำพิเศษ",
        "cta_store": "ดูหน้าแอปบน Qmart",
        "cta_console": "เปิดคอนโซลนักพัฒนา",
        "tips_title": "คำแนะนำเพิ่มเติม",
        "tip_1": "หากเชื่อมต่อกับ GitHub ไว้ สามารถซิงก์ Release ใหม่ได้ในคลิกเดียว (แหล่งที่เชื่อถือได้จะอัปเดตอัตโนมัติ)",
        "tip_2": "สามารถอัปเดตภาพหน้าจอสำหรับมือถือ แท็บเล็ต พีซี วิดีโอ และลิงก์ AppGallery / AppTest ได้ตลอดเวลา",
        "tip_3": "ติดตามคะแนนและรีวิวจากผู้ใช้บนหน้ารายละเอียดแอปของคุณ",
        "closing": "ขอบคุณอีกครั้งที่ร่วมสร้างระบบนิเวศ HarmonyOS ไปกับ Qmart หากต้องการความช่วยเหลือสามารถตอบกลับอีเมลนี้ได้ทันที",
        "signoff": "ขอแสดงความนับถือ,",
        "team": "ทีมงาน Qmart",
        "footer": "ส่งโดย Qmart ({base_url}) ถึงนักพัฒนาเจ้าของแอป ติดต่อสอบถาม: {support_email}",
    },
    "ms-MY": {
        "lang_name": "Bahasa Melayu",
        "eyebrow": "APLIKASI DITERBITKAN DI QMART",
        "subject": "Tahniah! \"{app_name}\" kini rasmi di Qmart",
        "subject_featured": "Tahniah! \"{app_name}\" kini di Qmart & Pilihan Utama",
        "preheader": "Terima kasih atas sumbangan anda kepada HarmonyOS! {app_name} kini tersedia di Qmart.",
        "greeting": "Hai {developer_name},",
        "headline": "Tahniah! \"{app_name}\" kini tersedia di Qmart",
        "intro": "Terima kasih banyak kerana membina dan berkongsi karya anda bersama komuniti HarmonyOS. Aplikasi anda telah lulus semakan dan kini tersenarai secara rasmi di Qmart untuk telefon, tablet dan PC HarmonyOS.",
        "featured_note": "Tahniah istimewa: Aplikasi anda turut dipilih sebagai Pilihan Utama (Featured) di Qmart.",
        "label_app": "Nama Aplikasi",
        "label_version": "Versi Terkini",
        "label_bundle": "Nama Pakej",
        "label_category": "Kategori",
        "label_featured": "Sorotan",
        "featured_badge": "Pilihan Utama",
        "cta_store": "Lihat Halaman di Qmart",
        "cta_console": "Buka Konsol Pembangun",
        "tips_title": "Langkah Seterusnya",
        "tip_1": "Jika disambungkan ke GitHub, Release baharu boleh disegerakkan dengan satu klik (automatik bagi Sumber Dipercayai).",
        "tip_2": "Kemas kini tangkap layar telefon/tablet/PC, video promo atau pautan AppGallery / AppTest bila-bila masa melalui Konsol Pembangun.",
        "tip_3": "Ikuti penilaian dan ulasan pengguna di halaman aplikasi anda.",
        "closing": "Terima kasih sekali lagi kerana menyokong ekosistem HarmonyOS bersama Qmart! Balas e-mel ini jika anda memerlukan bantuan.",
        "signoff": "Salam mesra,",
        "team": "Pasukan Qmart",
        "footer": "Dihantar oleh Qmart ({base_url}) kepada pemilik aplikasi berdaftar. Bantuan: {support_email}.",
    },
    "fil-PH": {
        "lang_name": "Filipino",
        "eyebrow": "NA-PUBLISH NA SA QMART",
        "subject": "Binabati ka namin! Live na ang \"{app_name}\" sa Qmart",
        "subject_featured": "Binabati ka namin! Live at Featured na ang \"{app_name}\" sa Qmart",
        "preheader": "Maraming salamat sa pagbuo para sa HarmonyOS! Live at nakalista na ang {app_name} sa Qmart.",
        "greeting": "Kumusta {developer_name},",
        "headline": "Binabati ka namin! Live na ang \"{app_name}\" sa Qmart",
        "intro": "Maraming salamat sa pagbabahagi ng iyong app sa native HarmonyOS community. Pumasa na ito sa pagsusuri at bukas na ngayon sa Qmart para sa Phone, Tablet, at HarmonyOS PC users.",
        "featured_note": "Espesyal na pagbati: Napili rin ang iyong app bilang Featured Pick sa Qmart para sa mas mataas na visibility.",
        "label_app": "Pangalan ng App",
        "label_version": "Pinakabagong Bersyon",
        "label_bundle": "Bundle Name",
        "label_category": "Kategorya",
        "label_featured": "Tampok",
        "featured_badge": "Featured Pick",
        "cta_store": "Tingnan sa Qmart",
        "cta_console": "Buksan ang Developer Console",
        "tips_title": "Mga Susunod na Hakbang",
        "tip_1": "Kung naka-link sa GitHub, isang click lang ang pag-sync ng mga bagong Release (awtomatiko para sa Trusted Sources).",
        "tip_2": "Maaari kang magdagdag o mag-update ng screenshots para sa Phone/Tablet/PC, promo videos, at AppGallery / AppTest links anumang oras.",
        "tip_3": "Subaybayan ang ratings at reviews ng mga user sa pahina ng iyong app.",
        "closing": "Maraming salamat muli sa pagpapalago ng HarmonyOS ecosystem kasama ang Qmart! Mag-reply lang sa email na ito kung kailangan mo ng tulong.",
        "signoff": "Lubos na gumagalang,",
        "team": "Ang Qmart Team",
        "footer": "Ipinadala ng Qmart ({base_url}) sa nakarehistrong may-ari ng app. Suporta: {support_email}.",
    },
    "sw": {
        "lang_name": "Kiswahili",
        "eyebrow": "PROGRAMU IMECHAPISHWA QMART",
        "subject": "Hongera! \"{app_name}\" sasa inapatikana kwenye Qmart",
        "subject_featured": "Hongera! \"{app_name}\" iko hewani na Imependekezwa kwenye Qmart",
        "preheader": "Asante kwa kujenga kwa ajili ya HarmonyOS! {app_name} sasa inapatikana kwenye Qmart.",
        "greeting": "Habari {developer_name},",
        "headline": "Hongera! \"{app_name}\" sasa iko hewani kwenye Qmart",
        "intro": "Asante sana kwa kuunda na kushiriki programu yako na jamii ya HarmonyOS. Programu yako imepitishwa na sasa inapatikana kwenye Qmart kwa watumiaji wa simu, kompyuta kibao na PC za HarmonyOS.",
        "featured_note": "Hongera za kipekee: Programu yako pia imechaguliwa kuwa miongoni mwa Programu Maalum (Featured) kwenye Qmart.",
        "label_app": "Jina la Programu",
        "label_version": "Toleo la Sasa",
        "label_bundle": "Jina la Kifurushi",
        "label_category": "Kategoria",
        "label_featured": "Uteuzi",
        "featured_badge": "Chaguo Maalum",
        "cta_store": "Tazama kwenye Qmart",
        "cta_console": "Fungua Dashibodi ya Msanidi",
        "tips_title": "Hatua Zinazofuata",
        "tip_1": "Ikiwa imeunganishwa na GitHub, unaweza kusawazisha matoleo mapya kwa kubofya mara moja (kiotomatiki kwa Vyanzo Vinavyoaminika).",
        "tip_2": "Ongeza au sasisha picha za skrini za simu/kompyuta kibao/PC, video au viungo vya AppGallery / AppTest wakati wowote.",
        "tip_3": "Fuatilia ukadiriaji na maoni ya watumiaji kwenye ukurasa wa programu yako.",
        "closing": "Asante tena kwa kukuza mfumo wa HarmonyOS pamoja na Qmart! Jibu barua pepe hii wakati wowote ukihitaji msaada.",
        "signoff": "Kwa heshima,",
        "team": "Timu ya Qmart",
        "footer": "Imetumwa na Qmart ({base_url}) kwa mmiliki wa programu. Msaada: {support_email}.",
    },
}


def normalize_email_locale(raw: str | None) -> str | None:
    if not raw:
        return None
    s = raw.strip().replace("_", "-")
    if not s:
        return None
    if s in _TEMPLATE_PACKS:
        return s
    low = s.lower()
    if low in ("zh", "zh-cn", "zh-sg", "zh-hans", "zh-hans-cn"):
        return "zh-Hans"
    if low in ("zh-tw", "zh-hk", "zh-mo", "zh-hant", "zh-hant-tw", "zh-hant-hk"):
        return "zh-Hant"
    if low in ("en", "en-us"):
        return "en-US"
    if low in ("en-gb", "en-au", "en-nz", "en-ie"):
        return "en-GB"
    if low.startswith("ja"):
        return "ja-JP"
    if low.startswith("ko"):
        return "ko-KR"
    if low.startswith("fr"):
        return "fr-FR"
    if low.startswith("de"):
        return "de-DE"
    if low in ("es-419", "es-mx", "es-ar", "es-co", "es-cl", "es-pe"):
        return "es-419"
    if low.startswith("es"):
        return "es-ES"
    if low == "pt-br":
        return "pt-BR"
    if low.startswith("pt"):
        return "pt-PT"
    if low.startswith("it"):
        return "it-IT"
    if low.startswith("nl"):
        return "nl-NL"
    if low.startswith("ru"):
        return "ru-RU"
    if low.startswith("pl"):
        return "pl-PL"
    if low.startswith("tr"):
        return "tr-TR"
    if low.startswith("ar"):
        return "ar"
    if low.startswith("id"):
        return "id-ID"
    if low.startswith("vi"):
        return "vi-VN"
    if low.startswith("th"):
        return "th-TH"
    if low.startswith("ms"):
        return "ms-MY"
    if low.startswith("fil") or low.startswith("tl"):
        return "fil-PH"
    if low.startswith("sw"):
        return "sw"
    return None


def detect_email_locale(
    *,
    preferred_locale: str | None = None,
    default_locale: str = "auto",
    app_name: str = "",
    app_subtitle: str = "",
    app_description: str = "",
    developer_name: str = "",
) -> str:
    """Resolve recipient email language cleanly across all 24 Qmart locales."""
    if default_locale and default_locale != "auto":
        forced = normalize_email_locale(default_locale)
        if forced:
            return forced

    pref = normalize_email_locale(preferred_locale)
    if pref:
        return pref

    sample = f"{developer_name} {app_name} {app_subtitle} {app_description[:240]}"
    if re.search(r"[\u3040-\u30ff]", sample):
        return "ja-JP"
    if re.search(r"[\uac00-\ud7af]", sample):
        return "ko-KR"
    if re.search(r"[\u0600-\u06ff]", sample):
        return "ar"
    if re.search(r"[\u0400-\u04ff]", sample):
        return "ru-RU"
    if re.search(r"[\u0e00-\u0e7f]", sample):
        return "th-TH"
    if re.search(r"[\u4e00-\u9fff]", sample):
        # Count strictly Traditional-only vs strictly Simplified-only characters
        trad_hits = len(re.findall(r"[體應軟體開發網瀏覽檔設顯資訊發佈連結載與為這們個時機電語讀寫畫圖標頁說鴻極簡風]", sample))
        simp_hits = len(re.findall(r"[体应软件开发网浏览档设显资讯发布连结载与为这们个时机电语读写画图标页说鸿极简风]", sample))
        if trad_hits > 0 and trad_hits > simp_hits:
            return "zh-Hant"
        return "zh-Hans"
    return "en-US"


def list_email_locale_options() -> list[dict[str, str]]:
    return [
        {"locale": loc, "name": _TEMPLATE_PACKS[loc]["lang_name"]}
        for loc in SUPPORTED_EMAIL_LOCALES
    ]


def _resolve_public_asset_url(url: str | None, public_base_url: str) -> str | None:
    raw = (url or "").strip()
    if not raw:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        return None
    low = raw.lower()
    if low.startswith(("https://", "http://")):
        return raw
    if low.startswith(("javascript:", "vbscript:", "data:")) or raw.startswith(("//", "/\\")):
        return None
    base = public_base_url.rstrip("/")
    if raw.startswith("/"):
        return f"{base}{raw}"
    return f"{base}/{raw}"


def _clean_subtitle(subtitle: str | None, max_len: int = 86) -> str:
    s = (subtitle or "").strip()
    s = re.sub(r"^[\s｜|·•—\-–:：]+", "", s).strip()
    s = re.sub(r"\s+", " ", s)
    if len(s) > max_len:
        s = s[: max_len - 1].rstrip() + "…"
    return s


def _parse_hex_rgb(color: str | None) -> tuple[int, int, int] | None:
    raw = (color or "").strip().lstrip("#")
    if len(raw) == 3 and all(c in "0123456789abcdefABCDEF" for c in raw):
        raw = "".join(c * 2 for c in raw)
    if len(raw) != 6 or not all(c in "0123456789abcdefABCDEF" for c in raw):
        return None
    return (int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16))


def _mix_hex(rgb_a: tuple[int, int, int], rgb_b: tuple[int, int, int], weight_a: float) -> str:
    wb = 1.0 - weight_a
    r = max(0, min(255, round(rgb_a[0] * weight_a + rgb_b[0] * wb)))
    g = max(0, min(255, round(rgb_a[1] * weight_a + rgb_b[1] * wb)))
    b = max(0, min(255, round(rgb_a[2] * weight_a + rgb_b[2] * wb)))
    return f"#{r:02X}{g:02X}{b:02X}"


def _build_dock_palette(theme_color: str | None, fallback_hex: str) -> dict[str, str]:
    rgb = _parse_hex_rgb(theme_color) or _parse_hex_rgb(fallback_hex) or (10, 89, 247)
    obsidian = (11, 17, 32)
    deep_night = (7, 11, 22)
    return {
        "dock_bg": _mix_hex(rgb, obsidian, 0.24),
        "hero_a": _mix_hex(rgb, obsidian, 0.48),
        "hero_b": _mix_hex(rgb, deep_night, 0.20),
        "monogram_bg": _mix_hex(rgb, (30, 41, 59), 0.72),
    }


def _render_editorial_email_html(
    *,
    locale: str,
    subject: str,
    preheader: str,
    eyebrow: str,
    headline: str,
    greeting: str,
    intro: str,
    app_name: str,
    app_subtitle: str,
    app_url: str,
    version_label: str,
    hero_cover_url: str | None,
    icon_url: str | None,
    theme_color: str | None,
    public_base_url: str,
    support_email: str,
    dock_badge_text: str,
    dock_badge_style: str,
    spotlight_html: str,
    cta_primary: tuple[str, str],
    cta_secondary: tuple[str, str],
    accent_primary: str,
    step_badge_bg: str,
    step_badge_fg: str,
    grid_pairs: list[tuple[str, str, str | None]],
    full_width_rows: list[tuple[str, str, bool]],
    tips_title: str,
    tips: list[str],
    closing: str,
    signoff: str,
    team: str,
    footer: str,
) -> str:
    is_rtl = locale in RTL_LOCALES
    dir_attr = "rtl" if is_rtl else "ltr"
    align = "right" if is_rtl else "left"
    opp_align = "left" if is_rtl else "right"
    base = public_base_url.rstrip("/")
    brand_icon_url = f"{base}/qmart-logo.png"

    abs_hero = _resolve_public_asset_url(hero_cover_url, base)
    abs_icon = _resolve_public_asset_url(icon_url, base)
    palette = _build_dock_palette(theme_color, accent_primary)
    initial = escape((app_name[:1] or "Q").upper())

    if abs_icon:
        icon_block = (
            f'<a href="{escape(app_url)}" target="_blank" rel="noopener noreferrer" style="display:block;text-decoration:none;">'
            f'<img src="{escape(abs_icon)}" alt="{escape(app_name)}" width="56" height="56" '
            f'style="display:block;width:56px;height:56px;border-radius:14px;border:1px solid rgba(255,255,255,0.18);'
            f'background-color:rgba(255,255,255,0.08);object-fit:cover;" />'
            f'</a>'
        )
    else:
        icon_block = (
            f'<table role="presentation" width="56" height="56" cellspacing="0" cellpadding="0" border="0" '
            f'style="width:56px;height:56px;border-radius:14px;background-color:{palette["monogram_bg"]};'
            f'border:1px solid rgba(255,255,255,0.18);">'
            f'<tr><td align="center" valign="middle" style="font-size:24px;font-weight:700;color:#FFFFFF;">{initial}</td></tr>'
            f'</table>'
        )

    subtitle_html = ""
    if app_subtitle:
        subtitle_html = (
            f'<div style="margin-top:3px;font-size:13px;line-height:1.45;color:#CBD5E1;">'
            f'{escape(app_subtitle)}</div>'
        )

    icon_pad_prop = "padding-left:14px;" if is_rtl else "padding-right:14px;"
    ver_pad_prop = "padding-right:12px;" if is_rtl else "padding-left:12px;"

    dock_inner = f"""
      <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" dir="{dir_attr}">
        <tr>
          <td width="56" valign="middle" style="{icon_pad_prop}vertical-align:middle;">
            {icon_block}
          </td>
          <td valign="middle" style="text-align:{align};vertical-align:middle;">
            <div style="margin-bottom:5px;">
              <span style="display:inline-block;padding:3px 9px;border-radius:999px;font-size:11px;font-weight:700;letter-spacing:0.02em;{dock_badge_style}">{dock_badge_text}</span>
            </div>
            <div style="font-size:19px;font-weight:700;line-height:1.25;letter-spacing:-0.015em;color:#FFFFFF;">
              <a href="{escape(app_url)}" target="_blank" rel="noopener noreferrer" style="color:#FFFFFF;text-decoration:none;">{escape(app_name)}</a>
            </div>
            {subtitle_html}
          </td>
          <td valign="middle" align="{opp_align}" style="{ver_pad_prop}white-space:nowrap;vertical-align:middle;">
            <span style="display:inline-block;padding:5px 11px;border-radius:999px;background-color:rgba(255,255,255,0.11);border:1px solid rgba(255,255,255,0.16);color:#F1F5F9;font-size:12px;font-weight:600;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;">{escape(version_label)}</span>
          </td>
        </tr>
      </table>"""

    if abs_hero:
        showcase_section = f"""
          <tr>
            <td style="padding:0;background-color:{palette["dock_bg"]};line-height:0;font-size:0;">
              <a href="{escape(app_url)}" target="_blank" rel="noopener noreferrer" style="display:block;text-decoration:none;">
                <img src="{escape(abs_hero)}" alt="{escape(app_name)}" width="600" style="display:block;width:100%;max-width:600px;height:auto;border:0;outline:none;text-decoration:none;" />
              </a>
            </td>
          </tr>
          <tr>
            <td style="background-color:{palette["dock_bg"]};border-top:1px solid rgba(255,255,255,0.08);padding:18px 26px;">
              {dock_inner}
            </td>
          </tr>"""
    else:
        showcase_section = f"""
          <tr>
            <td style="background:linear-gradient(135deg,{palette["hero_a"]} 0%,{palette["hero_b"]} 100%);padding:26px 28px;">
              {dock_inner}
            </td>
          </tr>"""

    # Build refined 2-column metadata grid
    meta_rows_html = ""
    for i in range(0, len(grid_pairs), 2):
        left_item = grid_pairs[i]
        right_item = grid_pairs[i + 1] if i + 1 < len(grid_pairs) else None
        top_border = "border-top:1px solid #E2E8F0;" if i > 0 else ""
        l_color = left_item[2] or "#0F172A"
        if right_item is not None:
            r_color = right_item[2] or "#0F172A"
            sep_border = "border-right:1px solid #E2E8F0;" if is_rtl else "border-left:1px solid #E2E8F0;"
            meta_rows_html += f"""
                <tr>
                  <td width="50%" valign="top" style="padding:13px 18px;{top_border}text-align:{align};">
                    <div style="font-size:11px;font-weight:600;color:#64748B;letter-spacing:0.03em;margin-bottom:4px;">{escape(left_item[0])}</div>
                    <div style="font-size:13.5px;font-weight:600;color:{l_color};line-height:1.4;">{left_item[1]}</div>
                  </td>
                  <td width="50%" valign="top" style="padding:13px 18px;{top_border}{sep_border}text-align:{align};">
                    <div style="font-size:11px;font-weight:600;color:#64748B;letter-spacing:0.03em;margin-bottom:4px;">{escape(right_item[0])}</div>
                    <div style="font-size:13.5px;font-weight:600;color:{r_color};line-height:1.4;">{right_item[1]}</div>
                  </td>
                </tr>"""
        else:
            meta_rows_html += f"""
                <tr>
                  <td colspan="2" valign="top" style="padding:13px 18px;{top_border}text-align:{align};">
                    <div style="font-size:11px;font-weight:600;color:#64748B;letter-spacing:0.03em;margin-bottom:4px;">{escape(left_item[0])}</div>
                    <div style="font-size:13.5px;font-weight:600;color:{l_color};line-height:1.4;">{left_item[1]}</div>
                  </td>
                </tr>"""

    for fw_label, fw_val, is_mono in full_width_rows:
        mono_style = (
            "font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.5px;color:#334155;"
            if is_mono
            else "font-size:13.5px;color:#334155;line-height:1.6;"
        )
        meta_rows_html += f"""
                <tr>
                  <td colspan="2" valign="top" style="padding:13px 18px;border-top:1px solid #E2E8F0;text-align:{align};">
                    <div style="font-size:11px;font-weight:600;color:#64748B;letter-spacing:0.03em;margin-bottom:4px;">{escape(fw_label)}</div>
                    <div style="{mono_style}word-break:break-word;">{escape(fw_val)}</div>
                  </td>
                </tr>"""

    # Build numbered steps checklist
    step_pad_prop = "padding-left:12px;" if is_rtl else "padding-right:12px;"
    steps_html = ""
    for idx, tip in enumerate(tips, start=1):
        row_pad = "padding-top:10px;" if idx > 1 else ""
        steps_html += f"""
                <tr>
                  <td width="24" valign="top" style="{row_pad}{step_pad_prop}">
                    <table role="presentation" width="22" height="22" cellspacing="0" cellpadding="0" border="0" style="width:22px;height:22px;border-radius:999px;background-color:{step_badge_bg};">
                      <tr>
                        <td align="center" valign="middle" style="font-size:11.5px;font-weight:700;color:{step_badge_fg};line-height:1;">{idx}</td>
                      </tr>
                    </table>
                  </td>
                  <td valign="top" style="{row_pad}font-size:13px;line-height:1.65;color:#475569;text-align:{align};">
                    {escape(tip)}
                  </td>
                </tr>"""

    brand_icon_pad = "padding-left:9px;" if is_rtl else "padding-right:9px;"
    clean_domain = re.sub(r"^https?://", "", base, flags=re.IGNORECASE)

    return f"""<!doctype html>
<html lang="{escape(locale)}" dir="{dir_attr}">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="color-scheme" content="light" />
  <title>{escape(subject)}</title>
</head>
<body style="margin:0;padding:0;background-color:#EEF1F6;font-family:-apple-system,BlinkMacSystemFont,'SF Pro Text','Segoe UI',Roboto,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#0F172A;-webkit-font-smoothing:antialiased;">
  <div style="display:none;max-height:0;overflow:hidden;opacity:0;mso-hide:all;">{escape(preheader)}</div>
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color:#EEF1F6;padding:28px 14px 40px;">
    <tr>
      <td align="center">
        <!-- Brand Header Strip -->
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="max-width:600px;margin-bottom:14px;" dir="{dir_attr}">
          <tr>
            <td valign="middle" style="padding:0 4px;text-align:{align};">
              <table role="presentation" cellspacing="0" cellpadding="0" border="0" dir="{dir_attr}">
                <tr>
                  <td valign="middle" style="{brand_icon_pad}">
                    <a href="{escape(base)}" target="_blank" rel="noopener noreferrer" style="display:block;text-decoration:none;">
                      <img src="{escape(brand_icon_url)}" alt="Qmart" width="26" height="26" style="display:block;width:26px;height:26px;border-radius:7px;border:1px solid rgba(15,23,42,0.08);" />
                    </a>
                  </td>
                  <td valign="middle">
                    <a href="{escape(base)}" target="_blank" rel="noopener noreferrer" style="font-size:15.5px;font-weight:700;letter-spacing:-0.02em;color:#0F172A;text-decoration:none;">Qmart</a>
                  </td>
                </tr>
              </table>
            </td>
            <td valign="middle" align="{opp_align}" style="padding:0 4px;font-size:11px;font-weight:700;letter-spacing:0.1em;color:#64748B;text-transform:uppercase;">
              {escape(eyebrow)}
            </td>
          </tr>
        </table>

        <!-- Main Elevated Editorial Card -->
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="max-width:600px;background-color:#FFFFFF;border-radius:22px;overflow:hidden;border:1px solid #E2E8F0;box-shadow:0 12px 36px rgba(15,23,42,0.07);" dir="{dir_attr}">
          {showcase_section}
          <tr>
            <td style="padding:30px 32px 26px;text-align:{align};">
              <h1 style="margin:0 0 16px;font-size:22px;font-weight:700;line-height:1.34;letter-spacing:-0.02em;color:#0F172A;">
                {escape(headline)}
              </h1>
              <p style="margin:0 0 10px;font-size:15px;font-weight:600;color:#0F172A;">
                {escape(greeting)}
              </p>
              <p style="margin:0;font-size:14.5px;line-height:1.78;color:#334155;">
                {escape(intro)}
              </p>
              {spotlight_html}

              <!-- Primary & Secondary Actions -->
              <table role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin:24px 0 0;" dir="{dir_attr}">
                <tr>
                  <td style="border-radius:12px;background-color:{accent_primary};">
                    <a href="{escape(cta_primary[1])}" target="_blank" rel="noopener noreferrer" style="display:inline-block;padding:13px 24px;font-size:14px;font-weight:600;color:#FFFFFF;text-decoration:none;border-radius:12px;">{escape(cta_primary[0])}</a>
                  </td>
                  <td style="width:10px;"></td>
                  <td style="border-radius:12px;border:1px solid #CBD5E1;background-color:#FFFFFF;">
                    <a href="{escape(cta_secondary[1])}" target="_blank" rel="noopener noreferrer" style="display:inline-block;padding:12px 20px;font-size:13.5px;font-weight:600;color:#1E293B;text-decoration:none;border-radius:12px;">{escape(cta_secondary[0])}</a>
                  </td>
                </tr>
              </table>

              <!-- Clean 2-Column Metadata Card -->
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="margin:26px 0 0;background-color:#F8FAFC;border:1px solid #E2E8F0;border-radius:14px;border-collapse:separate;border-spacing:0;overflow:hidden;" dir="{dir_attr}">
                {meta_rows_html}
              </table>

              <!-- Numbered What's Next Card -->
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="margin:20px 0 0;background-color:#F8FAFC;border:1px solid #E2E8F0;border-radius:14px;" dir="{dir_attr}">
                <tr>
                  <td style="padding:18px 20px;">
                    <div style="font-size:13.5px;font-weight:700;color:#0F172A;margin-bottom:12px;text-align:{align};">{escape(tips_title)}</div>
                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" dir="{dir_attr}">
                      {steps_html}
                    </table>
                  </td>
                </tr>
              </table>

              <p style="margin:24px 0 14px;font-size:14px;line-height:1.75;color:#475569;">
                {escape(closing)}
              </p>
              <p style="margin:0;font-size:14px;line-height:1.65;color:#0F172A;">
                {escape(signoff)}<br />
                <strong>{escape(team)}</strong>
              </p>
            </td>
          </tr>
          <tr>
            <td style="padding:18px 32px;background-color:#F8FAFC;border-top:1px solid #E2E8F0;text-align:{align};">
              <div style="font-size:11.5px;line-height:1.65;color:#64748B;margin-bottom:6px;">
                {escape(footer)}
              </div>
              <div style="font-size:11.5px;color:#94A3B8;">
                <a href="{escape(base)}" target="_blank" rel="noopener noreferrer" style="color:#475569;text-decoration:none;font-weight:600;">{escape(clean_domain)}</a>
                &nbsp;&middot;&nbsp;
                <a href="mailto:{escape(support_email)}" style="color:#475569;text-decoration:none;">{escape(support_email)}</a>
              </div>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def render_app_published_email(
    *,
    locale: str,
    developer_name: str,
    app_name: str,
    app_slug: str,
    bundle_name: str,
    category: str,
    version_name: str | None = None,
    is_featured: bool = False,
    app_subtitle: str | None = None,
    hero_cover_url: str | None = None,
    icon_url: str | None = None,
    theme_color: str | None = None,
    public_base_url: str = "http://localhost:3000",
    support_email: str = "noreply@example.com",
) -> RenderedEmail:
    loc = normalize_email_locale(locale) or "en-US"
    pack = _TEMPLATE_PACKS[loc]

    base = public_base_url.rstrip("/")
    app_url = f"{base}/apps/{app_slug}"
    console_url = f"{base}/developer"
    clean_dev = (developer_name or "Developer").strip()
    clean_app = (app_name or "App").strip()
    clean_sub = _clean_subtitle(app_subtitle)
    clean_cat = localize_email_category((category or "").strip(), loc)
    clean_ver = f"v{version_name.lstrip('vV')}" if version_name and version_name.strip() else "—"

    fmt = {
        "developer_name": clean_dev,
        "app_name": clean_app,
        "base_url": base,
        "support_email": support_email,
    }
    subject = (pack["subject_featured"] if is_featured else pack["subject"]).format(**fmt)
    preheader = pack["preheader"].format(**fmt)
    greeting = pack["greeting"].format(**fmt)
    headline = pack["headline"].format(**fmt)
    intro = pack["intro"].format(**fmt)
    featured_note = pack["featured_note"].format(**fmt) if is_featured else ""
    closing = pack["closing"].format(**fmt)
    footer = pack["footer"].format(**fmt)

    # Plain-text version
    text_lines = [
        greeting,
        "",
        headline,
        "",
        intro,
    ]
    if featured_note:
        text_lines.extend(["", f"★ {featured_note}"])
    text_lines.extend(
        [
            "",
            f"- {pack['label_app']}: {clean_app}",
            f"- {pack['label_version']}: {clean_ver}",
            f"- {pack['label_bundle']}: {bundle_name}",
            f"- {pack['label_category']}: {clean_cat}",
        ]
    )
    if is_featured:
        text_lines.append(f"- {pack['label_featured']}: {pack['featured_badge']}")
    text_lines.extend(
        [
            "",
            f"{pack['cta_store']}: {app_url}",
            f"{pack['cta_console']}: {console_url}",
            "",
            pack["tips_title"],
            f"1. {pack['tip_1']}",
            f"2. {pack['tip_2']}",
            f"3. {pack['tip_3']}",
            "",
            closing,
            "",
            pack["signoff"],
            pack["team"],
            "",
            "---",
            footer,
        ]
    )
    text_body = "\n".join(text_lines)

    spotlight_html = ""
    if is_featured:
        spotlight_html = (
            f'<div style="margin:20px 0 0;padding:14px 18px;border-radius:14px;'
            f'background-color:#FFFBEB;border:1px solid #FDE68A;color:#92400E;font-size:13.5px;line-height:1.65;">'
            f'<strong style="color:#B45309;">&#9733; {escape(pack["featured_badge"])}</strong><br />'
            f'{escape(featured_note)}</div>'
        )
        dock_badge_text = f'&#9733; {escape(pack["featured_badge"])}'
        dock_badge_style = "background-color:rgba(251,191,36,0.20);border:1px solid rgba(251,191,36,0.42);color:#FDE68A;"
    else:
        dock_badge_text = escape(clean_cat)
        dock_badge_style = "background-color:rgba(59,130,246,0.22);border:1px solid rgba(96,165,250,0.40);color:#BFDBFE;"

    grid_pairs: list[tuple[str, str, str | None]] = [
        (pack["label_app"], escape(clean_app), "#0F172A"),
        (pack["label_version"], escape(clean_ver), "#0F172A"),
        (pack["label_category"], escape(clean_cat), "#0F172A"),
    ]
    full_width_rows: list[tuple[str, str, bool]] = []
    if is_featured:
        grid_pairs.append((pack["label_featured"], f'&#9733; {escape(pack["featured_badge"])}', "#B45309"))
        full_width_rows.append((pack["label_bundle"], bundle_name, True))
    else:
        grid_pairs.append(
            (
                pack["label_bundle"],
                f'<span style="font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.5px;font-weight:500;word-break:break-all;">{escape(bundle_name)}</span>',
                "#334155",
            )
        )

    html_body = _render_editorial_email_html(
        locale=loc,
        subject=subject,
        preheader=preheader,
        eyebrow=pack["eyebrow"],
        headline=headline,
        greeting=greeting,
        intro=intro,
        app_name=clean_app,
        app_subtitle=clean_sub,
        app_url=app_url,
        version_label=clean_ver,
        hero_cover_url=hero_cover_url,
        icon_url=icon_url,
        theme_color=theme_color,
        public_base_url=base,
        support_email=support_email,
        dock_badge_text=dock_badge_text,
        dock_badge_style=dock_badge_style,
        spotlight_html=spotlight_html,
        cta_primary=(pack["cta_store"], app_url),
        cta_secondary=(pack["cta_console"], console_url),
        accent_primary="#0A59F7",
        step_badge_bg="#E8F1FF",
        step_badge_fg="#0A59F7",
        grid_pairs=grid_pairs,
        full_width_rows=full_width_rows,
        tips_title=pack["tips_title"],
        tips=[pack["tip_1"], pack["tip_2"], pack["tip_3"]],
        closing=closing,
        signoff=pack["signoff"],
        team=pack["team"],
        footer=footer,
    )

    return RenderedEmail(
        locale=loc,
        subject=subject,
        preheader=preheader,
        html=html_body,
        text=text_body,
    )


_CLAIM_METHOD_TRANSLATIONS: dict[str, dict[str, str]] = {
    "zh-Hans": {"github_file": "GitHub 仓库验证文件", "github_release": "GitHub Release 挑战码", "dns_txt": "域名 DNS TXT 记录", "hap_cert": "HAP 签名证书核验", "manual": "社区人工权属复核"},
    "zh-Hant": {"github_file": "GitHub 倉庫驗證檔", "github_release": "GitHub Release 挑戰碼", "dns_txt": "網域 DNS TXT 記錄", "hap_cert": "HAP 簽章憑證核驗", "manual": "社群人工權屬覆核"},
    "en-US": {"github_file": "GitHub Repository File", "github_release": "GitHub Release Challenge", "dns_txt": "Domain DNS TXT Record", "hap_cert": "HAP Signing Certificate", "manual": "Manual Ownership Review"},
    "en-GB": {"github_file": "GitHub Repository File", "github_release": "GitHub Release Challenge", "dns_txt": "Domain DNS TXT Record", "hap_cert": "HAP Signing Certificate", "manual": "Manual Ownership Review"},
    "ja-JP": {"github_file": "GitHub リポジトリ検証ファイル", "github_release": "GitHub Release チャレンジコード", "dns_txt": "ドメイン DNS TXT レコード", "hap_cert": "HAP 署名証明書検証", "manual": "スタッフによる所有権確認"},
    "ko-KR": {"github_file": "GitHub 저장소 인증 파일", "github_release": "GitHub Release 챌린지 코드", "dns_txt": "도메인 DNS TXT 레코드", "hap_cert": "HAP 서명 인증서 검증", "manual": "운영팀 수동 소유권 확인"},
    "fr-FR": {"github_file": "Fichier de dépôt GitHub", "github_release": "Défi GitHub Release", "dns_txt": "Enregistrement DNS TXT", "hap_cert": "Certificat de signature HAP", "manual": "Vérification manuelle"},
    "de-DE": {"github_file": "GitHub-Repository-Datei", "github_release": "GitHub-Release-Code", "dns_txt": "Domain-DNS-TXT-Eintrag", "hap_cert": "HAP-Signaturzertifikat", "manual": "Manuelle Inhaberprüfung"},
    "es-ES": {"github_file": "Archivo de repositorio GitHub", "github_release": "Código en GitHub Release", "dns_txt": "Registro DNS TXT", "hap_cert": "Certificado de firma HAP", "manual": "Revisión manual de propiedad"},
    "es-419": {"github_file": "Archivo de repositorio GitHub", "github_release": "Código en GitHub Release", "dns_txt": "Registro DNS TXT", "hap_cert": "Certificado de firma HAP", "manual": "Revisión manual de propiedad"},
    "pt-PT": {"github_file": "Ficheiro de repositório GitHub", "github_release": "Código em GitHub Release", "dns_txt": "Registo DNS TXT", "hap_cert": "Certificado de assinatura HAP", "manual": "Revisão manual de titularidade"},
    "pt-BR": {"github_file": "Arquivo de repositório GitHub", "github_release": "Código em GitHub Release", "dns_txt": "Registro DNS TXT", "hap_cert": "Certificado de assinatura HAP", "manual": "Revisão manual de titularidade"},
    "it-IT": {"github_file": "File repository GitHub", "github_release": "Codice GitHub Release", "dns_txt": "Record DNS TXT", "hap_cert": "Certificato di firma HAP", "manual": "Verifica manuale della titolarità"},
    "nl-NL": {"github_file": "GitHub-repositorybestand", "github_release": "GitHub Release-code", "dns_txt": "Domein DNS TXT-record", "hap_cert": "HAP-ondertekeningscertificaat", "manual": "Handmatige eigendomsverificatie"},
    "ru-RU": {"github_file": "Файл в репозитории GitHub", "github_release": "Код в GitHub Release", "dns_txt": "DNS TXT-запись домена", "hap_cert": "Сертификат подписи HAP", "manual": "Ручная проверка прав"},
    "pl-PL": {"github_file": "Plik w repozytorium GitHub", "github_release": "Kod w GitHub Release", "dns_txt": "Rekord DNS TXT domeny", "hap_cert": "Certyfikat podpisu HAP", "manual": "Ręczna weryfikacja własności"},
    "tr-TR": {"github_file": "GitHub Deposu Doğrulama Dosyası", "github_release": "GitHub Release Doğrulama Kodu", "dns_txt": "Alan Adı DNS TXT Kaydı", "hap_cert": "HAP İmza Sertifikası", "manual": "Manuel Sahiplik İncelemesi"},
    "ar": {"github_file": "ملف التحقق في مستودع GitHub", "github_release": "رمز التحقق في إصدار GitHub", "dns_txt": "سجل DNS TXT للنطاق", "hap_cert": "شهادة توقيع HAP", "manual": "مراجعة ملكية يدوية"},
    "id-ID": {"github_file": "Berkas Repositori GitHub", "github_release": "Kode GitHub Release", "dns_txt": "Catatan DNS TXT Domain", "hap_cert": "Sertifikat Penandatanganan HAP", "manual": "Tinjauan Kepemilikan Manual"},
    "vi-VN": {"github_file": "Tệp xác minh trên kho GitHub", "github_release": "Mã thử thách GitHub Release", "dns_txt": "Bản ghi DNS TXT tên miền", "hap_cert": "Chứng chỉ ký HAP", "manual": "Xác minh quyền sở hữu thủ công"},
    "th-TH": {"github_file": "ไฟล์ยืนยันในคลัง GitHub", "github_release": "รหัสยืนยันใน GitHub Release", "dns_txt": "ระเบียน DNS TXT ของโดเมน", "hap_cert": "ใบรับรองการลงนาม HAP", "manual": "การตรวจสอบสิทธิ์โดยทีมงาน"},
    "ms-MY": {"github_file": "Fail Repositori GitHub", "github_release": "Kod Cabaran GitHub Release", "dns_txt": "Rekod DNS TXT Domain", "hap_cert": "Sijil Tandatangan HAP", "manual": "Semakan Pemilikan Manual"},
    "fil-PH": {"github_file": "File sa GitHub Repository", "github_release": "GitHub Release Challenge", "dns_txt": "Domain DNS TXT Record", "hap_cert": "HAP Signing Certificate", "manual": "Manual na Pagsusuri ng Pagmamay-ari"},
    "sw": {"github_file": "Faili ya Hifadhi ya GitHub", "github_release": "Msimbo wa GitHub Release", "dns_txt": "Rekodi ya DNS TXT ya Kikoa", "hap_cert": "Cheti cha Saini cha HAP", "manual": "Ukaguzi wa Umiliki wa Mkono"},
}


def localize_claim_method(method: str, locale: str) -> str:
    loc = normalize_email_locale(locale) or "en-US"
    table = _CLAIM_METHOD_TRANSLATIONS.get(loc) or _CLAIM_METHOD_TRANSLATIONS["en-US"]
    return table.get((method or "").strip(), method or "manual")


_CLAIM_TEMPLATE_PACKS: dict[str, dict[str, str]] = {
    "zh-Hans": {
        "eyebrow": "QMART 应用认领与移交完成",
        "subject": "恭喜！您已成功接管应用「{app_name}」的 Qmart 官方管理权",
        "preheader": "权属移交已完成，{app_name} 现已绑定至您的开发者账号并点亮官方认证徽章。",
        "greeting": "尊敬的 {developer_name}，您好：",
        "headline": "欢迎接管！「{app_name}」已正式移交至您的账号",
        "intro": "感谢您认领并维护这款优秀的原生鸿蒙应用！您的权属验证已通过审核，该应用现已完整移交至您的 Qmart 开发者账号名下，商店详情页已同步点亮「官方认证开发者」徽章。",
        "verified_banner": "权属移交已生效：您现在拥有该应用的全部管理与发布权限，所有版本更新与商店信息均由您直接掌控。",
        "label_app": "应用名称",
        "label_version": "当前版本",
        "label_bundle": "应用包名",
        "label_category": "所属分类",
        "label_ownership": "归属状态",
        "ownership_badge": "已认证官方开发者 · 已移交",
        "label_method": "核验方式",
        "label_note": "审核备注",
        "cta_console": "打开开发者控制台管理",
        "cta_store": "查看应用商店详情页",
        "tips_title": "接管后您可以立即进行",
        "tip_1": "随时编辑应用简介、图标、顶部背景图与手机 / 平板 / PC 三端介绍截图。",
        "tip_2": "绑定或同步 GitHub Releases 版本元数据与 OpenHarmony 签名包，并维护华为应用市场 / AppTest 渠道链接及地区可见性。",
        "tip_3": "在 Qmart 鸿蒙客户端「开发者」页登录同一账号，即可随时在手机或平板上管理应用并关注社区评价。",
        "closing": "再次感谢您为原生鸿蒙生态带来的精彩作品！如在后续维护中需要任何协助，直接回复此邮件即可联系我们。",
        "signoff": "顺祝商祺，",
        "team": "Qmart 团队",
        "footer": "此邮件由 Qmart ({base_url}) 在应用权属移交完成后发送。如有疑问请联系 {support_email}。",
    },
    "zh-Hant": {
        "eyebrow": "QMART 應用認領與移交完成",
        "subject": "恭喜！您已成功接管應用「{app_name}」的 Qmart 官方管理權",
        "preheader": "權屬移交已完成，{app_name} 現已綁定至您的開發者帳號並點亮官方認證徽章。",
        "greeting": "親愛的 {developer_name}，您好：",
        "headline": "歡迎接管！「{app_name}」已正式移交至您的帳號",
        "intro": "感謝您認領並維護這款優秀的原生鴻蒙應用！您的權屬驗證已通過審核，該應用現已完整移交至您的 Qmart 開發者帳號名下，商店詳情頁已同步點亮「官方認證開發者」徽章。",
        "verified_banner": "權屬移交已生效：您現在擁有該應用的全部管理與發布權限，所有版本更新與商店資訊皆由您直接掌控。",
        "label_app": "應用名稱",
        "label_version": "目前版本",
        "label_bundle": "應用包名",
        "label_category": "所屬分類",
        "label_ownership": "歸屬狀態",
        "ownership_badge": "已認證官方開發者 · 已移交",
        "label_method": "核驗方式",
        "label_note": "審核備註",
        "cta_console": "開啟開發者控制台管理",
        "cta_store": "檢視應用商店詳情頁",
        "tips_title": "接管後您可以立即開始",
        "tip_1": "隨時編輯應用簡介、圖示、頂部背景圖與手機 / 平板 / PC 三端介紹截圖。",
        "tip_2": "綁定或同步 GitHub Releases 版本中繼資料與 OpenHarmony 簽章套件，並維護 AppGallery / AppTest 官方連結與地區設定。",
        "tip_3": "在 Qmart 鴻蒙用戶端「開發者」頁登入同一帳號，即可隨時在手機或平板上維護應用與檢視社群評價。",
        "closing": "再次感謝您為原生鴻蒙生態帶來的優秀作品！若後續維護需要任何協助，直接回覆此郵件即可聯繫我們。",
        "signoff": "祝一切順利，",
        "team": "Qmart 團隊",
        "footer": "此郵件由 Qmart ({base_url}) 於應用權屬移交完成後寄送。如有疑問請聯繫 {support_email}。",
    },
    "en-US": {
        "eyebrow": "QMART OWNERSHIP TRANSFER COMPLETE",
        "subject": "Congratulations! You now manage \"{app_name}\" on Qmart",
        "preheader": "Ownership transfer is complete. {app_name} is now linked to your developer account with a Verified badge.",
        "greeting": "Hi {developer_name},",
        "headline": "Welcome aboard! \"{app_name}\" has been transferred to your account",
        "intro": "Thank you for claiming and maintaining your native HarmonyOS app on Qmart. Your ownership verification has been approved, full management access has been transferred to your developer account, and the Verified Official Developer badge is now active on your store listing.",
        "verified_banner": "Ownership active: You now have full control over releases, listing metadata, visual assets, and store distribution links.",
        "label_app": "App Name",
        "label_version": "Latest Version",
        "label_bundle": "Bundle Name",
        "label_category": "Category",
        "label_ownership": "Ownership Status",
        "ownership_badge": "Verified Official Developer · Transferred",
        "label_method": "Verification Method",
        "label_note": "Reviewer Note",
        "cta_console": "Manage in Developer Console",
        "cta_store": "View Store Listing",
        "tips_title": "What You Can Do Next",
        "tip_1": "Update your app description, icon, hero cover, and Phone / Tablet / PC screenshots anytime.",
        "tip_2": "Sync GitHub Releases metadata and natively signed OpenHarmony packages in one click, and maintain official AppGallery / AppTest links and regional availability.",
        "tip_3": "Sign in with the same account in the Qmart HarmonyOS app's Developer tab to manage listings and read community reviews on the go.",
        "closing": "Thank you again for building for HarmonyOS and joining the Qmart developer community! Simply reply to this email anytime if you need assistance.",
        "signoff": "Warm regards,",
        "team": "The Qmart Team",
        "footer": "Sent by Qmart ({base_url}) upon completion of app ownership transfer. Questions? Contact {support_email}.",
    },
    "en-GB": {
        "eyebrow": "QMART OWNERSHIP TRANSFER COMPLETE",
        "subject": "Congratulations! You now manage \"{app_name}\" on Qmart",
        "preheader": "Ownership transfer is complete. {app_name} is now linked to your developer account with a Verified badge.",
        "greeting": "Hello {developer_name},",
        "headline": "Welcome aboard! \"{app_name}\" has been transferred to your account",
        "intro": "Thank you for claiming and maintaining your native HarmonyOS app on Qmart. Your ownership verification has been approved, full management control has been transferred to your developer account, and the Verified Official Developer badge is now displayed on your store listing.",
        "verified_banner": "Ownership active: You now hold full control over releases, listing metadata, artwork, and distribution links.",
        "label_app": "App Name",
        "label_version": "Latest Version",
        "label_bundle": "Bundle Name",
        "label_category": "Category",
        "label_ownership": "Ownership Status",
        "ownership_badge": "Verified Official Developer · Transferred",
        "label_method": "Verification Method",
        "label_note": "Reviewer Note",
        "cta_console": "Manage in Developer Console",
        "cta_store": "View Store Listing",
        "tips_title": "What You Can Do Next",
        "tip_1": "Edit your app description, icon, hero cover, and Phone / Tablet / PC screenshots whenever needed.",
        "tip_2": "Sync GitHub Releases metadata and natively signed OpenHarmony packages in one click, and update official AppGallery / AppTest links and regional availability.",
        "tip_3": "Sign in with the same account in the Qmart HarmonyOS app's Developer tab to manage your listing and follow community reviews.",
        "closing": "Thank you once again for supporting the HarmonyOS community on Qmart. Reply directly to this email if we can assist with anything.",
        "signoff": "Kind regards,",
        "team": "The Qmart Team",
        "footer": "Sent by Qmart ({base_url}) upon completion of app ownership transfer. Need assistance? Contact {support_email}.",
    },
    "ja-JP": {
        "eyebrow": "QMART 所有権移管完了のお知らせ",
        "subject": "おめでとうございます！「{app_name}」の公式管理権限が移管されました",
        "preheader": "所有権の認証と移管が完了しました。{app_name} に公式認証バッジが付与されています。",
        "greeting": "{developer_name} 様",
        "headline": "引き継ぎ完了！「{app_name}」があなたのアカウントに移管されました",
        "intro": "ネイティブ HarmonyOS アプリの所有権申請とメンテナンスにご協力いただきありがとうございます。認証審査が完了し、本アプリの公式管理権限がお客様の開発者アカウントへ移管され、ストアページに「公式認証開発者」バッジが表示されました。",
        "verified_banner": "所有権が有効化されました：リリース管理、アプリ情報、アイコン・スクリーンショット、配布リンクを自由に更新できます。",
        "label_app": "アプリ名",
        "label_version": "現在のバージョン",
        "label_bundle": "パッケージ名",
        "label_category": "カテゴリ",
        "label_ownership": "所有ステータス",
        "ownership_badge": "公式認証開発者 · 移管完了",
        "label_method": "認証方式",
        "label_note": "審査メモ",
        "cta_console": "開発者コンソールで管理する",
        "cta_store": "Qmart ストアページを見る",
        "tips_title": "移管後にご利用いただける機能",
        "tip_1": "アプリ説明文、アイコン、ヘッダー背景、スマホ・タブレット・PC 向けスクリーンショットをいつでも更新できます。",
        "tip_2": "GitHub Releases のメタデータや署名済み OpenHarmony パッケージをワンクリック同期し、公式 AppGallery / AppTest リンクと提供地域を設定できます。",
        "tip_3": "HarmonyOS 版 Qmart アプリの「開発者」タブからも同じアカウントでログインし、管理やレビュー確認を行えます。",
        "closing": "HarmonyOS エコシステムへの貢献に改めて感謝申し上げます。ご不明な点があればこのメールに直接ご返信ください。",
        "signoff": "今後ともよろしくお願いいたします。",
        "team": "Qmart チーム",
        "footer": "このメールは Qmart ({base_url}) よりアプリ所有権移管完了時に送信されています。お問い合わせ：{support_email}",
    },
    "ko-KR": {
        "eyebrow": "QMART 앱 소유권 이전 완료",
        "subject": "축하합니다! \"{app_name}\"의 공식 관리 권한을 인계받으셨습니다",
        "preheader": "소유권 인증 및 이전이 완료되어 {app_name}에 공식 인증 개발자 배지가 적용되었습니다.",
        "greeting": "{developer_name} 개발자님, 안녕하세요.",
        "headline": "인계 완료! \"{app_name}\"이(가) 개발자님 계정으로 이전되었습니다",
        "intro": "네이티브 HarmonyOS 앱의 소유권을 신청하고 직접 관리해 주셔서 감사합니다. 소유권 검증 심사가 승인되어 해당 앱의 모든 관리 권한이 개발자님 계정으로 이전되었으며, 스토어 상세 페이지에 '공식 인증 개발자' 배지가 활성화되었습니다.",
        "verified_banner": "소유권 이전 완료: 이제 버전 배포, 앱 소개, 아이콘·배경·스크린샷 및 스토어 링크를 직접 관리하실 수 있습니다.",
        "label_app": "앱 이름",
        "label_version": "현재 버전",
        "label_bundle": "패키지명",
        "label_category": "카테고리",
        "label_ownership": "소유 상태",
        "ownership_badge": "공식 인증 개발자 · 이전 완료",
        "label_method": "인증 방식",
        "label_note": "심사 메모",
        "cta_console": "개발자 콘솔에서 관리하기",
        "cta_store": "Qmart 스토어 페이지 보기",
        "tips_title": "지금 바로 할 수 있는 작업",
        "tip_1": "앱 소개, 아이콘, 상단 배경 이미지 및 폰·태블릿·PC 스크린샷을 언제든지 편집할 수 있습니다.",
        "tip_2": "GitHub Releases 메타데이터와 서명된 OpenHarmony 패키지를 원클릭으로 동기화하고, 공식 AppGallery / AppTest 링크 및 지역별 제공 범위를 관리하세요.",
        "tip_3": "Qmart HarmonyOS 앱의 '개발자' 탭에 동일 계정으로 로그인해 모바일에서도 간편하게 관리하고 리뷰를 확인하실 수 있습니다.",
        "closing": "HarmonyOS 생태계와 Qmart 커뮤니티에 함께해 주셔서 감사합니다. 도움이 필요하시면 이 메일에 바로 회신해 주세요.",
        "signoff": "감사합니다.",
        "team": "Qmart 팀 드림",
        "footer": "본 메일은 Qmart ({base_url})에서 앱 소유권 이전 완료 시 발송됩니다. 문의: {support_email}",
    },
    "fr-FR": {
        "eyebrow": "TRANSFERT DE PROPRIÉTÉ QMART TERMINÉ",
        "subject": "Félicitations ! Vous gérez désormais « {app_name} » sur Qmart",
        "preheader": "Le transfert est terminé : {app_name} est lié à votre compte développeur avec le badge Vérifié.",
        "greeting": "Bonjour {developer_name},",
        "headline": "Transfert réussi ! « {app_name} » appartient désormais à votre compte",
        "intro": "Merci d'avoir revendiqué et repris la gestion de votre application HarmonyOS sur Qmart. Votre vérification de propriété a été approuvée : tous les droits d'administration ont été transférés à votre compte et le badge Développeur officiel vérifié est désormais actif.",
        "verified_banner": "Propriété active : vous contrôlez désormais les versions, la fiche descriptive, les visuels et les liens AppGallery / AppTest.",
        "label_app": "Application",
        "label_version": "Version actuelle",
        "label_bundle": "Identifiant de paquet",
        "label_category": "Catégorie",
        "label_ownership": "Statut de propriété",
        "ownership_badge": "Développeur officiel vérifié · Transférée",
        "label_method": "Méthode de vérification",
        "label_note": "Note de révision",
        "cta_console": "Gérer dans la console développeur",
        "cta_store": "Voir la fiche sur Qmart",
        "tips_title": "Ce que vous pouvez faire dès maintenant",
        "tip_1": "Mettre à jour à tout moment la description, l'icône, la bannière et les captures téléphone / tablette / PC.",
        "tip_2": "Synchroniser en un clic les métadonnées GitHub Releases et les paquets OpenHarmony signés, et gérer vos liens officiels AppGallery / AppTest par région.",
        "tip_3": "Vous connecter avec le même compte dans l'onglet Développeur de l'application Qmart HarmonyOS pour suivre vos avis et mises à jour.",
        "closing": "Merci encore pour votre contribution à l'écosystème HarmonyOS ! Répondez simplement à cet e-mail si vous avez besoin d'aide.",
        "signoff": "Cordialement,",
        "team": "L'équipe Qmart",
        "footer": "Envoyé par Qmart ({base_url}) suite au transfert de propriété de l'application. Contact : {support_email}.",
    },
    "de-DE": {
        "eyebrow": "QMART EIGENTUMSÜBERTRAGUNG ABGESCHLOSSEN",
        "subject": "Glückwunsch! Du verwaltest jetzt „{app_name}“ auf Qmart",
        "preheader": "Die Übertragung ist abgeschlossen – {app_name} ist nun mit verifiziertem Abzeichen deinem Konto zugeordnet.",
        "greeting": "Hallo {developer_name},",
        "headline": "Übernahme abgeschlossen! „{app_name}“ wurde auf dein Konto übertragen",
        "intro": "Vielen Dank, dass du die Verwaltung deiner HarmonyOS-App auf Qmart übernommen hast. Deine Eigentumsprüfung wurde genehmigt, alle Verwaltungsrechte wurden auf dein Entwicklerkonto übertragen und das Abzeichen „Verifizierter Entwickler“ ist jetzt aktiv.",
        "verified_banner": "Eigentümerschaft aktiv: Du hast ab sofort volle Kontrolle über Releases, App-Details, Grafiken und Store-Links.",
        "label_app": "App-Name",
        "label_version": "Aktuelle Version",
        "label_bundle": "Paketname",
        "label_category": "Kategorie",
        "label_ownership": "Eigentumsstatus",
        "ownership_badge": "Verifizierter Entwickler · Übertragen",
        "label_method": "Prüfmethode",
        "label_note": "Prüfhinweis",
        "cta_console": "In der Entwicklerkonsole verwalten",
        "cta_store": "App-Seite auf Qmart ansehen",
        "tips_title": "Deine nächsten Möglichkeiten",
        "tip_1": "Bearbeite Beschreibung, App-Symbol, Titelbild sowie Screenshots für Smartphone, Tablet und PC jederzeit direkt.",
        "tip_2": "Synchronisiere GitHub-Releases-Metadaten sowie signierte OpenHarmony-Pakete per Klick und pflege offizielle AppGallery-/AppTest-Links samt regionaler Verfügbarkeit.",
        "tip_3": "Melde dich mit demselben Konto im Tab „Entwickler“ der Qmart-HarmonyOS-App an, um unterwegs Änderungen vorzunehmen.",
        "closing": "Nochmals vielen Dank für deinen Beitrag zum HarmonyOS-Ökosystem! Antworte einfach auf diese E-Mail, falls wir helfen können.",
        "signoff": "Viele Grüße,",
        "team": "Das Qmart-Team",
        "footer": "Gesendet von Qmart ({base_url}) nach Abschluss der App-Übertragung. Kontakt: {support_email}.",
    },
    "es-ES": {
        "eyebrow": "TRANSFERENCIA DE PROPIEDAD COMPLETADA EN QMART",
        "subject": "¡Enhorabuena! Ya gestionas «{app_name}» oficialmente en Qmart",
        "preheader": "Transferencia completada: {app_name} está vinculada a tu cuenta con insignia de desarrollador verificado.",
        "greeting": "Hola, {developer_name}:",
        "headline": "¡Transferencia completada! «{app_name}» ya está en tu cuenta",
        "intro": "Gracias por reclamar y mantener tu aplicación nativa de HarmonyOS en Qmart. Tu verificación de titularidad ha sido aprobada, el control completo ha pasado a tu cuenta de desarrollador y la insignia de Desarrollador Oficial Verificado ya está activa.",
        "verified_banner": "Propiedad activa: ya tienes control total sobre versiones, ficha, recursos visuales y enlaces de AppGallery / AppTest.",
        "label_app": "Aplicación",
        "label_version": "Versión actual",
        "label_bundle": "Nombre del paquete",
        "label_category": "Categoría",
        "label_ownership": "Estado de titularidad",
        "ownership_badge": "Desarrollador oficial verificado · Transferida",
        "label_method": "Método de verificación",
        "label_note": "Nota de revisión",
        "cta_console": "Gestionar en la consola",
        "cta_store": "Ver ficha en Qmart",
        "tips_title": "Qué puedes hacer ahora",
        "tip_1": "Actualizar descripción, icono, imagen de cabecera y capturas de teléfono, tablet y PC en cualquier momento.",
        "tip_2": "Sincronizar metadatos de GitHub Releases y paquetes OpenHarmony firmados en un clic, y gestionar enlaces oficiales de AppGallery y AppTest por región.",
        "tip_3": "Iniciar sesión con la misma cuenta en la pestaña Desarrollador de la app Qmart para gestionar tu ficha desde el móvil.",
        "closing": "¡Gracias de nuevo por impulsar la comunidad HarmonyOS en Qmart! Responde directamente a este correo si necesitas ayuda.",
        "signoff": "Un saludo cordial,",
        "team": "El equipo de Qmart",
        "footer": "Enviado por Qmart ({base_url}) tras completar la transferencia de propiedad. Contacto: {support_email}.",
    },
    "es-419": {
        "eyebrow": "TRANSFERENCIA DE PROPIEDAD COMPLETADA EN QMART",
        "subject": "¡Felicidades! Ahora administras \"{app_name}\" oficialmente en Qmart",
        "preheader": "Transferencia lista: {app_name} ya está vinculada a tu cuenta con insignia de desarrollador verificado.",
        "greeting": "Hola, {developer_name}:",
        "headline": "¡Transferencia completada! \"{app_name}\" ya pertenece a tu cuenta",
        "intro": "Gracias por reclamar y mantener tu app nativa de HarmonyOS en Qmart. Aprobamos tu verificación de propiedad, transferimos el control completo a tu cuenta de desarrollador y activamos la insignia de Desarrollador Oficial Verificado.",
        "verified_banner": "Propiedad activa: ahora tienes control total sobre versiones, descripción, imágenes y enlaces de AppGallery / AppTest.",
        "label_app": "Aplicación",
        "label_version": "Versión actual",
        "label_bundle": "Nombre del paquete",
        "label_category": "Categoría",
        "label_ownership": "Estado de propiedad",
        "ownership_badge": "Desarrollador oficial verificado · Transferida",
        "label_method": "Método de verificación",
        "label_note": "Nota de revisión",
        "cta_console": "Administrar en la consola",
        "cta_store": "Ver página en Qmart",
        "tips_title": "Qué puedes hacer ahora",
        "tip_1": "Editar descripción, ícono, portada y capturas para teléfono, tablet y PC cuando quieras.",
        "tip_2": "Sincronizar metadatos de GitHub Releases y paquetes OpenHarmony firmados en un clic, y actualizar los enlaces oficiales de AppGallery / AppTest y sus regiones.",
        "tip_3": "Iniciar sesión con la misma cuenta en la pestaña Desarrollador de la app Qmart para gestionar todo desde tu dispositivo.",
        "closing": "¡Gracias nuevamente por construir para HarmonyOS junto a Qmart! Responde a este correo si necesitas apoyo.",
        "signoff": "Saludos cordiales,",
        "team": "El equipo de Qmart",
        "footer": "Enviado por Qmart ({base_url}) al completarse la transferencia de propiedad. Contacto: {support_email}.",
    },
    "pt-PT": {
        "eyebrow": "TRANSFERÊNCIA DE TITULARIDADE CONCLUÍDA NO QMART",
        "subject": "Parabéns! Passou a gerir «{app_name}» oficialmente no Qmart",
        "preheader": "Transferência concluída: {app_name} está associada à sua conta com selo de Programador Verificado.",
        "greeting": "Olá, {developer_name}:",
        "headline": "Transferência concluída! «{app_name}» está agora na sua conta",
        "intro": "Obrigado por reivindicar e manter a sua aplicação nativa HarmonyOS no Qmart. A verificação de titularidade foi aprovada, o controlo total foi transferido para a sua conta e o selo de Programador Oficial Verificado já está ativo.",
        "verified_banner": "Titularidade ativa: dispõe agora de controlo total sobre versões, descrição, recursos visuais e ligações AppGallery / AppTest.",
        "label_app": "Aplicação",
        "label_version": "Versão atual",
        "label_bundle": "Nome do pacote",
        "label_category": "Categoria",
        "label_ownership": "Estado da titularidade",
        "ownership_badge": "Programador oficial verificado · Transferida",
        "label_method": "Método de verificação",
        "label_note": "Nota de revisão",
        "cta_console": "Gerir na consola de programador",
        "cta_store": "Ver página no Qmart",
        "tips_title": "O que pode fazer a seguir",
        "tip_1": "Atualizar descrição, ícone, capa superior e capturas de ecrã para telemóvel, tablet e PC sempre que desejar.",
        "tip_2": "Sincronizar metadados do GitHub Releases e pacotes OpenHarmony assinados num clique, e manter as ligações oficiais AppGallery / AppTest por região.",
        "tip_3": "Iniciar sessão com a mesma conta no separador Programador da app Qmart para gerir a aplicação em mobilidade.",
        "closing": "Obrigado novamente pelo seu contributo para a comunidade HarmonyOS! Responda a este e-mail se precisar de apoio.",
        "signoff": "Com os melhores cumprimentos,",
        "team": "Equipa Qmart",
        "footer": "Enviado pelo Qmart ({base_url}) após conclusão da transferência de titularidade. Contacto: {support_email}.",
    },
    "pt-BR": {
        "eyebrow": "TRANSFERÊNCIA DE TITULARIDADE CONCLUÍDA NO QMART",
        "subject": "Parabéns! Você agora gerencia \"{app_name}\" oficialmente no Qmart",
        "preheader": "Transferência concluída: {app_name} foi vinculada à sua conta com o selo de Desenvolvedor Verificado.",
        "greeting": "Olá, {developer_name},",
        "headline": "Transferência concluída! \"{app_name}\" agora está na sua conta",
        "intro": "Obrigado por reivindicar e manter seu aplicativo nativo HarmonyOS no Qmart. Sua verificação de titularidade foi aprovada, o controle total foi transferido para sua conta de desenvolvedor e o selo de Desenvolvedor Oficial Verificado já está ativo.",
        "verified_banner": "Titularidade ativa: você agora controla lançamentos, descrição, artes visuais e links da AppGallery / AppTest.",
        "label_app": "Aplicativo",
        "label_version": "Versão atual",
        "label_bundle": "Nome do pacote",
        "label_category": "Categoria",
        "label_ownership": "Status de titularidade",
        "ownership_badge": "Desenvolvedor oficial verificado · Transferido",
        "label_method": "Método de verificação",
        "label_note": "Nota da revisão",
        "cta_console": "Gerenciar no console",
        "cta_store": "Ver página no Qmart",
        "tips_title": "O que você pode fazer agora",
        "tip_1": "Atualizar descrição, ícone, capa superior e capturas de celular, tablet e PC a qualquer momento.",
        "tip_2": "Sincronizar metadados do GitHub Releases e pacotes OpenHarmony assinados com um clique, e manter os links oficiais AppGallery / AppTest por região.",
        "tip_3": "Entrar com a mesma conta na aba Desenvolvedor do app Qmart HarmonyOS para acompanhar avaliações e gerenciar tudo.",
        "closing": "Muito obrigado por fortalecer o ecossistema HarmonyOS com o Qmart! Basta responder a este e-mail se precisar de ajuda.",
        "signoff": "Atenciosamente,",
        "team": "Equipe Qmart",
        "footer": "Enviado pelo Qmart ({base_url}) após a transferência de titularidade do app. Dúvidas: {support_email}.",
    },
    "it-IT": {
        "eyebrow": "TRASFERIMENTO PROPRIETÀ QMART COMPLETATO",
        "subject": "Congratulazioni! Ora gestisci ufficialmente «{app_name}» su Qmart",
        "preheader": "Trasferimento completato: {app_name} è collegata al tuo account con il badge Sviluppatore Verificato.",
        "greeting": "Ciao {developer_name},",
        "headline": "Trasferimento completato! «{app_name}» è ora nel tuo account",
        "intro": "Grazie per aver rivendicato e preso in carico la gestione della tua app HarmonyOS su Qmart. La verifica della titolarità è stata approvata, il pieno controllo è stato trasferito al tuo account sviluppatore e il badge Sviluppatore Ufficiale Verificato è ora attivo.",
        "verified_banner": "Titolarità attiva: ora hai il pieno controllo su release, descrizione, risorse grafiche e link AppGallery / AppTest.",
        "label_app": "Nome app",
        "label_version": "Versione attuale",
        "label_bundle": "Nome pacchetto",
        "label_category": "Categoria",
        "label_ownership": "Stato proprietà",
        "ownership_badge": "Sviluppatore ufficiale verificato · Trasferita",
        "label_method": "Metodo di verifica",
        "label_note": "Nota revisione",
        "cta_console": "Gestisci nella console",
        "cta_store": "Vedi scheda su Qmart",
        "tips_title": "Cosa puoi fare subito",
        "tip_1": "Aggiornare descrizione, icona, copertina e screenshot per telefono, tablet e PC in qualsiasi momento.",
        "tip_2": "Sincronizzare metadati di GitHub Releases e pacchetti OpenHarmony firmati con un clic e gestire i link ufficiali AppGallery / AppTest e le regioni.",
        "tip_3": "Accedere con lo stesso account nella scheda Sviluppatore dell'app Qmart HarmonyOS per gestire l'app in mobilità.",
        "closing": "Grazie ancora per il tuo contributo alla community HarmonyOS! Rispondi pure a questa e-mail se hai bisogno di supporto.",
        "signoff": "Cordiali saluti,",
        "team": "Il team Qmart",
        "footer": "Inviato da Qmart ({base_url}) al termine del trasferimento di proprietà. Contatti: {support_email}.",
    },
    "nl-NL": {
        "eyebrow": "QMART EIGENDOMSOVERDRACHT VOLTOOID",
        "subject": "Gefeliciteerd! Je beheert nu officieel \"{app_name}\" op Qmart",
        "preheader": "Overdracht voltooid: {app_name} is nu gekoppeld aan je ontwikkelaarsaccount met Geverifieerd-badge.",
        "greeting": "Hallo {developer_name},",
        "headline": "Overname voltooid! \"{app_name}\" is overgedragen aan jouw account",
        "intro": "Bedankt voor het claimen en beheren van je native HarmonyOS-app op Qmart. Je eigendomsverificatie is goedgekeurd, alle beheerrechten zijn overgedragen aan je account en de badge Geverifieerde Officiële Ontwikkelaar is nu actief.",
        "verified_banner": "Eigendom actief: je hebt nu volledige controle over releases, appgegevens, afbeeldingen en AppGallery- / AppTest-links.",
        "label_app": "App-naam",
        "label_version": "Huidige versie",
        "label_bundle": "Pakketnaam",
        "label_category": "Categorie",
        "label_ownership": "Eigendomsstatus",
        "ownership_badge": "Geverifieerde ontwikkelaar · Overgedragen",
        "label_method": "Verificatiemethode",
        "label_note": "Beoordelingsnotitie",
        "cta_console": "Beheren in ontwikkelaarsconsole",
        "cta_store": "Bekijk app-pagina op Qmart",
        "tips_title": "Wat je nu kunt doen",
        "tip_1": "Werk beschrijving, pictogram, omslagafbeelding en screenshots voor telefoon, tablet en pc op elk moment bij.",
        "tip_2": "Synchroniseer GitHub Releases-metadata en ondertekende OpenHarmony-pakketten met één klik en beheer officiële AppGallery-/AppTest-links per regio.",
        "tip_3": "Log met hetzelfde account in op het tabblad Ontwikkelaar van de Qmart HarmonyOS-app voor onderweg beheer.",
        "closing": "Nogmaals bedankt voor je bijdrage aan HarmonyOS! Beantwoord deze e-mail gerust als we ergens mee kunnen helpen.",
        "signoff": "Met vriendelijke groet,",
        "team": "Het Qmart-team",
        "footer": "Verzonden door Qmart ({base_url}) na voltooiing van de eigendomsoverdracht. Contact: {support_email}.",
    },
    "ru-RU": {
        "eyebrow": "ПЕРЕДАЧА ПРАВ В QMART ЗАВЕРШЕНА",
        "subject": "Поздравляем! Вы официально приняли управление приложением «{app_name}» в Qmart",
        "preheader": "Передача прав завершена: «{app_name}» привязано к вашему аккаунту разработчика со значком подтверждения.",
        "greeting": "Здравствуйте, {developer_name}!",
        "headline": "Передача завершена! «{app_name}» теперь в вашем аккаунте",
        "intro": "Благодарим за подтверждение прав и поддержку вашего нативного приложения для HarmonyOS в Qmart. Проверка успешно пройдена: полный доступ к управлению передан вашему аккаунту разработчика, а на странице приложения активирован значок официального разработчика.",
        "verified_banner": "Права активны: теперь вы полностью управляете релизами, описанием, графикой и ссылками AppGallery / AppTest.",
        "label_app": "Приложение",
        "label_version": "Текущая версия",
        "label_bundle": "Имя пакета",
        "label_category": "Категория",
        "label_ownership": "Статус владения",
        "ownership_badge": "Официальный разработчик · Передано",
        "label_method": "Способ проверки",
        "label_note": "Комментарий проверки",
        "cta_console": "Управлять в консоли разработчика",
        "cta_store": "Открыть страницу в Qmart",
        "tips_title": "Что можно сделать прямо сейчас",
        "tip_1": "В любой момент обновлять описание, значок, обложку и скриншоты для смартфона, планшета и ПК.",
        "tip_2": "Синхронизировать метаданные GitHub Releases и подписанные пакеты OpenHarmony в один клик, а также настраивать официальные ссылки AppGallery / AppTest по регионам.",
        "tip_3": "Войти под тем же аккаунтом во вкладке «Разработчик» приложения Qmart для удобного управления с устройства.",
        "closing": "Спасибо за развитие экосистемы HarmonyOS вместе с Qmart! Если потребуется помощь, просто ответьте на это письмо.",
        "signoff": "С уважением,",
        "team": "Команда Qmart",
        "footer": "Отправлено Qmart ({base_url}) после завершения передачи прав на приложение. Поддержка: {support_email}.",
    },
    "pl-PL": {
        "eyebrow": "PRZEKAZANIE WŁASNOŚCI W QMART ZAKOŃCZONE",
        "subject": "Gratulacje! Zarządzasz teraz oficjalnie aplikacją „{app_name}” w Qmart",
        "preheader": "Przekazanie własności zakończone: {app_name} jest przypisana do Twojego konta ze znaczkiem Zweryfikowana.",
        "greeting": "Cześć {developer_name},",
        "headline": "Przejęcie zakończone! „{app_name}” jest już na Twoim koncie",
        "intro": "Dziękujemy za przejęcie i rozwijanie Twojej natywnej aplikacji HarmonyOS w Qmart. Weryfikacja własności została zatwierdzona, pełne uprawnienia zarządzania zostały przekazane na Twoje konto dewelopera, a na karcie aplikacji pojawiła się odznaka Oficjalnego Dewelopera.",
        "verified_banner": "Własność aktywna: masz teraz pełną kontrolę nad wydaniami, opisem, grafikami oraz linkami AppGallery / AppTest.",
        "label_app": "Nazwa aplikacji",
        "label_version": "Aktualna wersja",
        "label_bundle": "Nazwa pakietu",
        "label_category": "Kategoria",
        "label_ownership": "Status własności",
        "ownership_badge": "Zweryfikowany deweloper · Przekazana",
        "label_method": "Metoda weryfikacji",
        "label_note": "Uwaga recenzenta",
        "cta_console": "Zarządzaj w konsoli dewelopera",
        "cta_store": "Zobacz kartę w Qmart",
        "tips_title": "Co możesz zrobić teraz",
        "tip_1": "Aktualizuj opis, ikonę, grafikę nagłówkową i zrzuty ekranu dla telefonu, tabletu i PC w dowolnym momencie.",
        "tip_2": "Synchronizuj metadane GitHub Releases oraz podpisane pakiety OpenHarmony jednym kliknięciem i konfiguruj oficjalne linki AppGallery / AppTest dla regionów.",
        "tip_3": "Zaloguj się tym samym kontem w zakładce Deweloper aplikacji Qmart na HarmonyOS, aby zarządzać aplikacją mobilnie.",
        "closing": "Dziękujemy za wkład w społeczność HarmonyOS! W razie pytań odpowiedz bezpośrednio na tę wiadomość.",
        "signoff": "Pozdrawiamy,",
        "team": "Zespół Qmart",
        "footer": "Wysłano przez Qmart ({base_url}) po zakończeniu przekazania własności aplikacji. Kontakt: {support_email}.",
    },
    "tr-TR": {
        "eyebrow": "QMART SAHİPLİK DEVRİ TAMAMLANDI",
        "subject": "Tebrikler! \"{app_name}\" uygulamasının resmi yönetimini devraldınız",
        "preheader": "Sahiplik devri tamamlandı: {app_name} Doğrulanmış Geliştirici rozetiyle hesabınıza bağlandı.",
        "greeting": "Merhaba {developer_name},",
        "headline": "Devir tamamlandı! \"{app_name}\" artık hesabınızda",
        "intro": "Yerel HarmonyOS uygulamanızı Qmart'ta sahiplenip yönettiğiniz için teşekkür ederiz. Sahiplik doğrulamanız onaylandı, tüm yönetim yetkileri geliştirici hesabınıza devredildi ve mağaza sayfanızda Doğrulanmış Resmi Geliştirici rozeti etkinleştirildi.",
        "verified_banner": "Sahiplik etkin: sürümler, uygulama bilgileri, görseller ve AppGallery / AppTest bağlantıları artık tamamen kontrolünüzde.",
        "label_app": "Uygulama Adı",
        "label_version": "Güncel Sürüm",
        "label_bundle": "Paket Adı",
        "label_category": "Kategori",
        "label_ownership": "Sahiplik Durumu",
        "ownership_badge": "Doğrulanmış Resmi Geliştirici · Devredildi",
        "label_method": "Doğrulama Yöntemi",
        "label_note": "İnceleme Notu",
        "cta_console": "Geliştirici Konsolunda Yönet",
        "cta_store": "Qmart Sayfasını Görüntüle",
        "tips_title": "Şimdi Yapabilecekleriniz",
        "tip_1": "Uygulama açıklamasını, simgesini, kapak görselini ve telefon / tablet / PC ekran görüntülerini dilediğiniz zaman güncelleyin.",
        "tip_2": "GitHub Releases üst verilerini ve imzalı OpenHarmony paketlerini tek tıkla eşitleyin, resmi AppGallery / AppTest bağlantılarını ve bölgelerini düzenleyin.",
        "tip_3": "Aynı hesapla Qmart HarmonyOS uygulamasının Geliştirici sekmesine giriş yaparak mobilden de kolayca yönetin.",
        "closing": "HarmonyOS ekosistemine katkınız için tekrar teşekkür ederiz! Destek gerekirse bu e-postayı doğrudan yanıtlayabilirsiniz.",
        "signoff": "Saygılarımızla,",
        "team": "Qmart Ekibi",
        "footer": "Bu e-posta uygulama sahiplik devrinin tamamlanması üzerine Qmart ({base_url}) tarafından gönderilmiştir. İletişim: {support_email}.",
    },
    "ar": {
        "eyebrow": "اكتمال نقل ملكية التطبيق على QMART",
        "subject": "تهانينا! أصبحت الآن تدير التطبيق «{app_name}» رسمياً على Qmart",
        "preheader": "اكتمل نقل الملكية وتم ربط {app_name} بحساب المطوّر الخاص بك مع تفعيل شارة التوثيق.",
        "greeting": "مرحباً {developer_name}،",
        "headline": "مرحباً بك! تم نقل ملكية «{app_name}» إلى حسابك بنجاح",
        "intro": "شكراً لك على المطالبة بتطبيق HarmonyOS الأصلي الخاص بك وإدارته على Qmart. تمت الموافقة على توثيق الملكية، ونُقلت جميع صلاحيات الإدارة إلى حساب المطوّر الخاص بك، كما تم تفعيل شارة المطوّر الرسمي الموثّق في صفحة التطبيق.",
        "verified_banner": "الملكية مفعّلة الآن: يمكنك التحكم الكامل في الإصدارات والبيانات والأيقونة والصور وروابط AppGallery وAppTest.",
        "label_app": "اسم التطبيق",
        "label_version": "الإصدار الحالي",
        "label_bundle": "معرّف الحزمة",
        "label_category": "الفئة",
        "label_ownership": "حالة الملكية",
        "ownership_badge": "مطوّر رسمي موثّق · تم النقل",
        "label_method": "طريقة التحقق",
        "label_note": "ملاحظة المراجعة",
        "cta_console": "الإدارة عبر لوحة المطوّرين",
        "cta_store": "عرض صفحة التطبيق على Qmart",
        "tips_title": "خطوات مفيدة بعد الاستلام",
        "tip_1": "يمكنك تحديث وصف التطبيق والأيقونة وصورة الغلاف ولقطات الهاتف واللوحي والحاسوب في أي وقت.",
        "tip_2": "زامِن بيانات إصدارات GitHub وحزم OpenHarmony الموقّعة بنقرة واحدة، وحدّث روابط AppGallery وAppTest الرسمية وتوفرها الإقليمي.",
        "tip_3": "سجّل الدخول بنفس الحساب في تبويب المطوّر داخل تطبيق Qmart على HarmonyOS لإدارة تطبيقك بسهولة من جهازك.",
        "closing": "نشكرك مجدداً على مساهمتك في مجتمع HarmonyOS! لأي استفسار، ما عليك سوى الرد مباشرة على هذه الرسالة.",
        "signoff": "مع أطيب التحيات،",
        "team": "فريق Qmart",
        "footer": "أُرسلت هذه الرسالة من Qmart ({base_url}) بعد اكتمال نقل ملكية التطبيق. للدعم: {support_email}.",
    },
    "id-ID": {
        "eyebrow": "SERAH TERIMA KEPEMILIKAN QMART SELESAI",
        "subject": "Selamat! Anda kini resmi mengelola \"{app_name}\" di Qmart",
        "preheader": "Transfer kepemilikan selesai. {app_name} kini terhubung ke akun pengembang Anda dengan lencana Terverifikasi.",
        "greeting": "Halo {developer_name},",
        "headline": "Selamat bergabung! \"{app_name}\" telah dialihkan ke akun Anda",
        "intro": "Terima kasih telah mengklaim dan mengelola aplikasi HarmonyOS asli Anda di Qmart. Verifikasi kepemilikan Anda telah disetujui, akses pengelolaan penuh telah dipindahkan ke akun pengembang Anda, dan lencana Pengembang Resmi Terverifikasi kini aktif.",
        "verified_banner": "Kepemilikan aktif: Anda kini memiliki kendali penuh atas rilis, deskripsi, aset visual, serta tautan AppGallery / AppTest.",
        "label_app": "Nama Aplikasi",
        "label_version": "Versi Saat Ini",
        "label_bundle": "Nama Paket",
        "label_category": "Kategori",
        "label_ownership": "Status Kepemilikan",
        "ownership_badge": "Pengembang Resmi Terverifikasi · Dialihkan",
        "label_method": "Metode Verifikasi",
        "label_note": "Catatan Peninjau",
        "cta_console": "Kelola di Konsol Pengembang",
        "cta_store": "Lihat Halaman di Qmart",
        "tips_title": "Yang Bisa Anda Lakukan Sekarang",
        "tip_1": "Perbarui deskripsi, ikon, gambar sampul, dan tangkapan layar ponsel / tablet / PC kapan saja.",
        "tip_2": "Sinkronkan metadata GitHub Releases serta paket OpenHarmony bertanda tangan sekali klik, dan kelola tautan resmi AppGallery / AppTest beserta wilayahnya.",
        "tip_3": "Masuk dengan akun yang sama di tab Pengembang pada aplikasi Qmart HarmonyOS untuk mengelola aplikasi langsung dari perangkat Anda.",
        "closing": "Terima kasih kembali atas kontribusi Anda bagi ekosistem HarmonyOS! Balas langsung email ini jika membutuhkan bantuan.",
        "signoff": "Salam hangat,",
        "team": "Tim Qmart",
        "footer": "Dikirim oleh Qmart ({base_url}) setelah serah terima kepemilikan aplikasi selesai. Kontak: {support_email}.",
    },
    "vi-VN": {
        "eyebrow": "HOÀN TẤT BÀN GIAO QUYỀN SỞ HỮU TRÊN QMART",
        "subject": "Chúc mừng! Bạn đã chính thức tiếp quản ứng dụng \"{app_name}\" trên Qmart",
        "preheader": "Bàn giao quyền sở hữu hoàn tất. {app_name} đã gắn với tài khoản của bạn kèm huy hiệu Đã xác minh.",
        "greeting": "Xin chào {developer_name},",
        "headline": "Tiếp quản thành công! \"{app_name}\" đã được chuyển về tài khoản của bạn",
        "intro": "Cảm ơn bạn đã xác nhận quyền sở hữu và đồng hành phát triển ứng dụng HarmonyOS trên Qmart. Yêu cầu xác minh của bạn đã được phê duyệt, toàn bộ quyền quản trị đã được bàn giao cho tài khoản nhà phát triển của bạn và huy hiệu Nhà phát triển chính thức đã được kích hoạt.",
        "verified_banner": "Quyền sở hữu đã có hiệu lực: bạn hoàn toàn chủ động quản lý phiên bản, mô tả, hình ảnh và liên kết AppGallery / AppTest.",
        "label_app": "Tên ứng dụng",
        "label_version": "Phiên bản hiện tại",
        "label_bundle": "Tên gói",
        "label_category": "Danh mục",
        "label_ownership": "Trạng thái sở hữu",
        "ownership_badge": "Nhà phát triển chính thức · Đã bàn giao",
        "label_method": "Phương thức xác minh",
        "label_note": "Ghi chú duyệt",
        "cta_console": "Quản lý trong Bảng điều khiển",
        "cta_store": "Xem trang ứng dụng trên Qmart",
        "tips_title": "Những việc bạn có thể làm ngay",
        "tip_1": "Chỉnh sửa mô tả, biểu tượng, ảnh nền đầu trang và ảnh chụp màn hình điện thoại / máy tính bảng / PC bất cứ lúc nào.",
        "tip_2": "Đồng bộ siêu dữ liệu GitHub Releases cùng gói OpenHarmony đã ký chỉ với một chạm, và cập nhật liên kết chính thức AppGallery / AppTest theo khu vực.",
        "tip_3": "Đăng nhập cùng tài khoản tại mục Nhà phát triển trong ứng dụng Qmart HarmonyOS để quản lý tiện lợi ngay trên thiết bị.",
        "closing": "Một lần nữa cảm ơn bạn đã đóng góp cho cộng đồng HarmonyOS! Chỉ cần trả lời trực tiếp email này nếu cần hỗ trợ.",
        "signoff": "Trân trọng,",
        "team": "Đội ngũ Qmart",
        "footer": "Được gửi bởi Qmart ({base_url}) sau khi hoàn tất bàn giao quyền sở hữu ứng dụng. Hỗ trợ: {support_email}.",
    },
    "th-TH": {
        "eyebrow": "โอนสิทธิ์การดูแลแอปบน QMART เสร็จสมบูรณ์",
        "subject": "ยินดีด้วย! คุณได้รับสิทธิ์ดูแลแอป \"{app_name}\" บน Qmart อย่างเป็นทางการแล้ว",
        "preheader": "การโอนสิทธิ์เสร็จสมบูรณ์แล้ว {app_name} เชื่อมกับบัญชีนักพัฒนาของคุณพร้อมตราสัญลักษณ์ยืนยันตัวตนแล้ว",
        "greeting": "สวัสดีคุณ {developer_name}",
        "headline": "โอนสิทธิ์สำเร็จ! \"{app_name}\" อยู่ภายใต้บัญชีของคุณแล้ว",
        "intro": "ขอบคุณที่ยืนยันสิทธิ์และเข้ามาดูแลแอป HarmonyOS ของคุณบน Qmart คำขอยืนยันความเป็นเจ้าของได้รับการอนุมัติแล้ว สิทธิ์การจัดการทั้งหมดได้ถูกโอนไปยังบัญชีนักพัฒนาของคุณ พร้อมเปิดแสดงตราสัญลักษณ์นักพัฒนาอย่างเป็นทางการบนหน้าร้านค้าแล้ว",
        "verified_banner": "สิทธิ์การดูแลพร้อมใช้งาน: คุณสามารถจัดการเวอร์ชัน คำอธิบาย ไอคอน ภาพหน้าจอ และลิงก์ AppGallery / AppTest ได้เต็มรูปแบบ",
        "label_app": "ชื่อแอป",
        "label_version": "เวอร์ชันปัจจุบัน",
        "label_bundle": "ชื่อแพ็กเกจ",
        "label_category": "หมวดหมู่",
        "label_ownership": "สถานะความเป็นเจ้าของ",
        "ownership_badge": "นักพัฒนาที่ยืนยันแล้ว · โอนสิทธิ์สำเร็จ",
        "label_method": "วิธียืนยันสิทธิ์",
        "label_note": "หมายเหตุผู้ตรวจสอบ",
        "cta_console": "จัดการในคอนโซลนักพัฒนา",
        "cta_store": "ดูหน้าแอปบน Qmart",
        "tips_title": "สิ่งที่คุณทำได้ทันที",
        "tip_1": "แก้ไขคำอธิบาย ไอคอน ภาพปกด้านบน และภาพหน้าจอสำหรับมือถือ แท็บเล็ต และพีซีได้ทุกเมื่อ",
        "tip_2": "ซิงก์ข้อมูลเมตา GitHub Releases และแพ็กเกจ OpenHarmony ที่ลงนามแล้วได้ในคลิกเดียว พร้อมตั้งค่าลิงก์ทางการ AppGallery / AppTest และพื้นที่ให้บริการ",
        "tip_3": "เข้าสู่ระบบด้วยบัญชีเดียวกันในแท็บนักพัฒนาของแอป Qmart บน HarmonyOS เพื่อจัดการแอปและติดตามรีวิวได้สะดวก",
        "closing": "ขอบคุณอีกครั้งที่ร่วมสร้างสรรค์ระบบนิเวศ HarmonyOS ไปกับ Qmart หากต้องการความช่วยเหลือสามารถตอบกลับอีเมลนี้ได้ทันที",
        "signoff": "ขอแสดงความนับถือ",
        "team": "ทีมงาน Qmart",
        "footer": "ส่งโดย Qmart ({base_url}) เมื่อการโอนสิทธิ์ความเป็นเจ้าของแอปเสร็จสมบูรณ์ ติดต่อ: {support_email}",
    },
    "ms-MY": {
        "eyebrow": "PEMINDAHAN PEMILIKAN QMART SELESAI",
        "subject": "Tahniah! Anda kini mengurus \"{app_name}\" secara rasmi di Qmart",
        "preheader": "Pemindahan pemilikan selesai. {app_name} kini dipautkan ke akaun pembangun anda dengan lencana Disahkan.",
        "greeting": "Hai {developer_name},",
        "headline": "Pengambilalihan berjaya! \"{app_name}\" telah dipindahkan ke akaun anda",
        "intro": "Terima kasih kerana menuntut dan menyelenggara aplikasi HarmonyOS asli anda di Qmart. Pengesahan pemilikan anda telah diluluskan, akses pengurusan penuh telah dipindahkan ke akaun pembangun anda, dan lencana Pembangun Rasmi Disahkan kini aktif.",
        "verified_banner": "Pemilikan aktif: anda kini mempunyai kawalan penuh terhadap keluaran, penerangan, aset visual dan pautan AppGallery / AppTest.",
        "label_app": "Nama Aplikasi",
        "label_version": "Versi Semasa",
        "label_bundle": "Nama Pakej",
        "label_category": "Kategori",
        "label_ownership": "Status Pemilikan",
        "ownership_badge": "Pembangun Rasmi Disahkan · Dipindahkan",
        "label_method": "Kaedah Pengesahan",
        "label_note": "Nota Penyemak",
        "cta_console": "Urus di Konsol Pembangun",
        "cta_store": "Lihat Halaman di Qmart",
        "tips_title": "Perkara Yang Boleh Anda Lakukan Seterusnya",
        "tip_1": "Kemas kini penerangan, ikon, latar hadapan dan tangkapan skrin telefon / tablet / PC pada bila-bila masa.",
        "tip_2": "Segerakkan metadata GitHub Releases dan pakej OpenHarmony bertandatangan dengan satu klik serta selenggara pautan rasmi AppGallery / AppTest mengikut rantau.",
        "tip_3": "Log masuk dengan akaun yang sama di tab Pembangun dalam aplikasi Qmart HarmonyOS untuk pengurusan mudah alih.",
        "closing": "Terima kasih sekali lagi atas sumbangan anda kepada komuniti HarmonyOS! Balas e-mel ini jika memerlukan sebarang bantuan.",
        "signoff": "Salam mesra,",
        "team": "Pasukan Qmart",
        "footer": "Dihantar oleh Qmart ({base_url}) selepas pemindahan pemilikan aplikasi selesai. Hubungi: {support_email}.",
    },
    "fil-PH": {
        "eyebrow": "KUMPLETO NA ANG PAGLIPAT NG PAGMAMAY-ARI SA QMART",
        "subject": "Binabati ka! Opisyal mo nang pinamamahalaan ang \"{app_name}\" sa Qmart",
        "preheader": "Tapos na ang paglipat ng pagmamay-ari. Nakakonekta na ang {app_name} sa iyong developer account na may Verified badge.",
        "greeting": "Kumusta {developer_name},",
        "headline": "Tagumpay ang paglipat! Nasa iyong account na ang \"{app_name}\"",
        "intro": "Salamat sa pag-angkin at pagpapanatili ng iyong native HarmonyOS app sa Qmart. Naaprubahan na ang iyong beripikasyon ng pagmamay-ari, nailipat na ang buong kontrol sa iyong developer account, at aktibo na ang Verified Official Developer badge sa iyong pahina.",
        "verified_banner": "Aktibo na ang pagmamay-ari: may buong kontrol ka na ngayon sa mga release, detalye, larawan, at mga link ng AppGallery / AppTest.",
        "label_app": "Pangalan ng App",
        "label_version": "Kasalukuyang Bersyon",
        "label_bundle": "Pangalan ng Package",
        "label_category": "Kategorya",
        "label_ownership": "Katayuan ng Pagmamay-ari",
        "ownership_badge": "Verified Official Developer · Nailipat na",
        "label_method": "Paraan ng Beripikasyon",
        "label_note": "Tala ng Tagasuri",
        "cta_console": "Pamahalaan sa Developer Console",
        "cta_store": "Tingnan sa Qmart Store",
        "tips_title": "Mga Maaari Mong Gawin Ngayon",
        "tip_1": "I-update ang paglalarawan, icon, hero cover, at mga screenshot para sa phone, tablet, at PC anumang oras.",
        "tip_2": "I-sync ang metadata ng GitHub Releases at mga naka-sign na OpenHarmony package sa isang click, at panatilihin ang opisyal na mga link at rehiyon ng AppGallery / AppTest.",
        "tip_3": "Mag-sign in gamit ang parehong account sa tab na Developer ng Qmart HarmonyOS app para sa madaling pamamahala.",
        "closing": "Maraming salamat muli sa iyong ambag sa komunidad ng HarmonyOS! Sumagot lang sa email na ito kung kailangan mo ng tulong.",
        "signoff": "Lubos na gumagalang,",
        "team": "Ang Qmart Team",
        "footer": "Ipinadala ng Qmart ({base_url}) matapos makumpleto ang paglipat ng pagmamay-ari. Makipag-ugnayan sa {support_email}.",
    },
    "sw": {
        "eyebrow": "UHAMISHO WA UMILIKI WA QMART UMEKAMILIKA",
        "subject": "Hongera! Sasa unasimamia rasmi \"{app_name}\" kwenye Qmart",
        "preheader": "Uhamisho wa umiliki umekamilika. {app_name} sasa imeunganishwa na akaunti yako na beji ya Uthibitisho.",
        "greeting": "Habari {developer_name},",
        "headline": "Karibu! Umiliki wa \"{app_name}\" umehamishiwa kwenye akaunti yako",
        "intro": "Asante kwa kudai na kusimamia programu yako ya HarmonyOS kwenye Qmart. Uthibitisho wako wa umiliki umeidhinishwa, udhibiti kamili umehamishiwa kwenye akaunti yako ya msanidi, na beji ya Msanidi Rasmi Aliyethibitishwa sasa inaonekana.",
        "verified_banner": "Umiliki unafanya kazi: sasa una udhibiti kamili wa matoleo, maelezo, picha na viungo vya AppGallery / AppTest.",
        "label_app": "Jina la Programu",
        "label_version": "Toleo la Sasa",
        "label_bundle": "Jina la Kifurushi",
        "label_category": "Kategoria",
        "label_ownership": "Hali ya Umiliki",
        "ownership_badge": "Msanidi Rasmi Aliyethibitishwa · Imehamishwa",
        "label_method": "Njia ya Uthibitisho",
        "label_note": "Maelezo ya Mkaguzi",
        "cta_console": "Simamia kwenye Dashibodi",
        "cta_store": "Tazama Ukurasa wa Qmart",
        "tips_title": "Unachoweza Kufanya Sasa",
        "tip_1": "Sasisha maelezo, aikoni, picha ya juu na picha za skrini za simu, kompyuta kibao na PC wakati wowote.",
        "tip_2": "Sawazisha metadata ya GitHub Releases na vifurushi vilivyosainiwa vya OpenHarmony kwa kubofya mara moja, na usasishe viungo rasmi na maeneo ya AppGallery / AppTest.",
        "tip_3": "Ingia kwa akaunti hiyo hiyo kwenye kichupo cha Msanidi cha programu ya Qmart HarmonyOS kusimamia ukiwa popote.",
        "closing": "Asante tena kwa kuchangia jamii ya HarmonyOS! Jibu barua pepe hii moja kwa moja ukihitaji msaada wowote.",
        "signoff": "Kwa heshima,",
        "team": "Timu ya Qmart",
        "footer": "Imetumwa na Qmart ({base_url}) baada ya uhamisho wa umiliki kukamilika. Mawasiliano: {support_email}.",
    },
}


def render_app_claimed_email(
    *,
    locale: str,
    developer_name: str,
    app_name: str,
    app_slug: str,
    bundle_name: str,
    category: str,
    version_name: str | None = None,
    claim_method: str = "github_file",
    review_note: str | None = None,
    app_subtitle: str | None = None,
    hero_cover_url: str | None = None,
    icon_url: str | None = None,
    theme_color: str | None = None,
    public_base_url: str = "http://localhost:3000",
    support_email: str = "noreply@example.com",
) -> RenderedEmail:
    """Render the 24-language HTML + plain-text email sent after app ownership claim/handover succeeds."""
    loc = normalize_email_locale(locale) or "en-US"
    pack = _CLAIM_TEMPLATE_PACKS[loc]

    base = public_base_url.rstrip("/")
    app_url = f"{base}/apps/{app_slug}"
    console_url = f"{base}/developer"
    clean_dev = (developer_name or "Developer").strip()
    clean_app = (app_name or "App").strip()
    clean_sub = _clean_subtitle(app_subtitle)
    clean_cat = localize_email_category((category or "").strip(), loc)
    clean_ver = f"v{version_name.lstrip('vV')}" if version_name and version_name.strip() else "—"
    clean_method = localize_claim_method(claim_method, loc)
    clean_note = (review_note or "").strip()

    fmt = {
        "developer_name": clean_dev,
        "app_name": clean_app,
        "base_url": base,
        "support_email": support_email,
    }
    subject = pack["subject"].format(**fmt)
    preheader = pack["preheader"].format(**fmt)
    greeting = pack["greeting"].format(**fmt)
    headline = pack["headline"].format(**fmt)
    intro = pack["intro"].format(**fmt)
    verified_banner = pack["verified_banner"].format(**fmt)
    closing = pack["closing"].format(**fmt)
    footer = pack["footer"].format(**fmt)

    text_lines = [
        greeting,
        "",
        headline,
        "",
        intro,
        "",
        f"✓ {verified_banner}",
        "",
        f"- {pack['label_app']}: {clean_app}",
        f"- {pack['label_version']}: {clean_ver}",
        f"- {pack['label_bundle']}: {bundle_name}",
        f"- {pack['label_category']}: {clean_cat}",
        f"- {pack['label_ownership']}: {pack['ownership_badge']}",
        f"- {pack['label_method']}: {clean_method}",
    ]
    if clean_note:
        text_lines.append(f"- {pack['label_note']}: {clean_note}")
    text_lines.extend(
        [
            "",
            f"{pack['cta_console']}: {console_url}",
            f"{pack['cta_store']}: {app_url}",
            "",
            pack["tips_title"],
            f"1. {pack['tip_1']}",
            f"2. {pack['tip_2']}",
            f"3. {pack['tip_3']}",
            "",
            closing,
            "",
            pack["signoff"],
            pack["team"],
            "",
            "---",
            footer,
        ]
    )
    text_body = "\n".join(text_lines)

    spotlight_html = (
        f'<div style="margin:20px 0 0;padding:14px 18px;border-radius:14px;'
        f'background-color:#ECFDF5;border:1px solid #A7F3D0;color:#065F46;font-size:13.5px;line-height:1.65;">'
        f'<strong style="color:#047857;">&#10003; {escape(pack["ownership_badge"])}</strong><br />'
        f'{escape(verified_banner)}</div>'
    )

    grid_pairs: list[tuple[str, str, str | None]] = [
        (pack["label_app"], escape(clean_app), "#0F172A"),
        (pack["label_version"], escape(clean_ver), "#0F172A"),
        (pack["label_ownership"], f'&#10003; {escape(pack["ownership_badge"])}', "#047857"),
        (pack["label_method"], escape(clean_method), "#0F172A"),
        (pack["label_category"], escape(clean_cat), "#0F172A"),
        (
            pack["label_bundle"],
            f'<span style="font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.5px;font-weight:500;word-break:break-all;">{escape(bundle_name)}</span>',
            "#334155",
        ),
    ]
    full_width_rows: list[tuple[str, str, bool]] = []
    if clean_note:
        full_width_rows.append((pack["label_note"], clean_note, False))

    html_body = _render_editorial_email_html(
        locale=loc,
        subject=subject,
        preheader=preheader,
        eyebrow=pack["eyebrow"],
        headline=headline,
        greeting=greeting,
        intro=intro,
        app_name=clean_app,
        app_subtitle=clean_sub,
        app_url=app_url,
        version_label=clean_ver,
        hero_cover_url=hero_cover_url,
        icon_url=icon_url,
        theme_color=theme_color,
        public_base_url=base,
        support_email=support_email,
        dock_badge_text=f'&#10003; {escape(pack["ownership_badge"])}',
        dock_badge_style="background-color:rgba(16,185,129,0.22);border:1px solid rgba(52,211,153,0.42);color:#6EE7B7;",
        spotlight_html=spotlight_html,
        cta_primary=(pack["cta_console"], console_url),
        cta_secondary=(pack["cta_store"], app_url),
        accent_primary="#059669",
        step_badge_bg="#DCFCE7",
        step_badge_fg="#047857",
        grid_pairs=grid_pairs,
        full_width_rows=full_width_rows,
        tips_title=pack["tips_title"],
        tips=[pack["tip_1"], pack["tip_2"], pack["tip_3"]],
        closing=closing,
        signoff=pack["signoff"],
        team=pack["team"],
        footer=footer,
    )

    return RenderedEmail(
        locale=loc,
        subject=subject,
        preheader=preheader,
        html=html_body,
        text=text_body,
    )
