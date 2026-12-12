"use client";

import React, { createContext, useContext, useEffect, useMemo, useState } from "react";
import { safeGetItem, safeSetItem } from "./api";

export interface QmartLocaleOption {
  tag: string;
  name: string;
  rtl?: boolean;
}

/**
 * 24 full translated languages matching Qly's LocalePolicy.ets + system auto-detect.
 */
export const QMART_LANGUAGES: QmartLocaleOption[] = [
  { tag: "system", name: "自动（跟随浏览器） / Auto" },
  { tag: "zh-Hans", name: "简体中文（中国）" },
  { tag: "zh-Hant", name: "繁體中文（港澳臺）" },
  { tag: "en-US", name: "English (US)" },
  { tag: "en-GB", name: "English (UK)" },
  { tag: "fr-FR", name: "Français" },
  { tag: "de-DE", name: "Deutsch" },
  { tag: "ja-JP", name: "日本語" },
  { tag: "ko-KR", name: "한국어" },
  { tag: "it-IT", name: "Italiano" },
  { tag: "nl-NL", name: "Nederlands" },
  { tag: "es-ES", name: "Español" },
  { tag: "es-419", name: "Español (Latinoamérica)" },
  { tag: "pt-PT", name: "Português" },
  { tag: "pt-BR", name: "Português (Brasil)" },
  { tag: "ar", name: "العربية", rtl: true },
  { tag: "id-ID", name: "Bahasa Indonesia" },
  { tag: "vi-VN", name: "Tiếng Việt" },
  { tag: "th-TH", name: "ไทย" },
  { tag: "ms-MY", name: "Bahasa Melayu" },
  { tag: "fil-PH", name: "Filipino" },
  { tag: "sw", name: "Kiswahili" },
  { tag: "ru-RU", name: "Русский" },
  { tag: "pl-PL", name: "Polski" },
  { tag: "tr-TR", name: "Türkçe" },
];

const KEYS = [
  "storeTitle",
  "appsHome",
  "explore",
  "categories",
  "developerConsole",
  "adminConsole",
  "searchPlaceholder",
  "search",
  "lightMode",
  "darkMode",
  "language",
  "allDevices",
  "phone",
  "tablet",
  "pc2in1",
  "featuredHero",
  "worthTrying",
  "freshApps",
  "popularApps",
  "downloadChart",
  "reputationChart",
  "viewAll",
  "getPackage",
  "claimApp",
  "verifiedBadge",
  "backToStore",
  "screenshots",
  "introduction",
  "permissions",
  "versionInfo",
  "ratingsAndReviews",
  "writeReview",
  "submitReview",
  "relatedCollections",
  "moreByDeveloper",
  "tryMoreApps",
  "downloads",
  "communityScore",
  "userScore",
  "uploadApp",
  "cat_效率工具",
  "cat_影音娱乐",
  "cat_社交通讯",
  "cat_阅读资讯",
  "cat_开发调试",
  "cat_系统增强",
  "cat_生活服务",
  "cat_游戏",
  "todayPicks",
  "historyPicks",
  "backToExplore",
  "install",
  "loadingExplore",
  "loadingStory",
  "loadingStore",
  "emptyExplore",
  "clearSearch",
  "searchResults",
  "noSearchResults",
  "minRead",
  "curatedApps",
  "loadFailed",
  "downloadQmart",
  "pushUpdates",
  "pushSubscribed",
  "meowPushOn",
  "pushConfigureTitle",
  "pushSetup",
  "regionGlobalDefault",
] as const;

export type I18nKey = (typeof KEYS)[number];

const RAW_PACKS: Record<string, string> = {
  "zh-Hans": "Qmart Open Core 开源应用目录|应用|探索|应用分类|开发者控制台|管理后台|搜索应用名、包名或仓库…|搜索|浅色|深色|语言|全部设备|手机|平板|PC / 2in1|重磅精选|这些 App 值得一试|新鲜 App|大家都在用的 App|下载榜|口碑榜|完整榜单|官方渠道|认领应用|已认证|返回商店|应用截图|应用介绍|系统权限|版本信息|评分与评论|写评论|提交评分|相关专题|此开发者的其它 App|试试更多 App|次下载|社区评分|用户评分|上传应用|效率工具|影音娱乐|社交通讯|阅读资讯|开发调试|系统增强|生活服务|游戏|今日推荐|近 7 天历史推荐|← 返回探索|查看|加载探索推荐中…|正在为您展开探索故事…|正在加载应用商店…|当前暂无上架的探索推荐卡片。|清除搜索|搜索结果|未找到匹配的应用。|分钟阅读|款精选应用|加载失败|获取 Open Core|更新推送|已订阅推送|MeoW 已开启|配置 MeoW / WebPush 应用更新推送提醒|设置|全球默认",
  "zh-Hant": "Qmart Open Core 開源應用目錄|應用|探索|應用分類|開發者控制台|管理後台|搜尋應用名稱、套件名或倉庫…|搜尋|淺色|深色|語言|全部裝置|手機|平板|PC / 2in1|重磅精選|這些 App 值得一試|新鮮 App|大家都在用的 App|下載榜|口碑榜|完整榜單|官方管道|認領應用|已認證|返回商店|應用截圖|應用介紹|系統權限|版本資訊|評分與評論|撰寫評論|送出評分|相關專題|此開發者的其他 App|試試更多 App|次下載|社群評分|用戶評分|上傳應用|效率工具|影音娛樂|社交通訊|閱讀資訊|開發除錯|系統增強|生活服務|遊戲|今日推薦|近 7 天歷史推薦|← 返回探索|檢視|載入探索推薦中…|正在為您展開探索故事…|正在載入應用商店…|目前暫無上架的探索推薦卡片。|清除搜尋|搜尋結果|未找到相符的應用。|分鐘閱讀|款精選應用|載入失敗|取得 Open Core|更新推播|已訂閱推播|MeoW 已開啟|設定 MeoW / WebPush 應用更新推播提醒|設定|全球預設",
  "en-US": "Qmart Open Core Catalog|Apps|Explore|Categories|Developer Console|Admin|Search apps, bundles, or repos…|Search|Light|Dark|Language|All Devices|Phone|Tablet|PC / 2in1|Featured Picks|Apps Worth Trying|Fresh Apps|Popular Right Now|Top Downloads|Top Rated|Full Chart|Official Channel|Claim App|Verified|Back to Store|Screenshots|About|Permissions|Version History|Ratings & Reviews|Write a Review|Submit Review|Related Collections|More by Developer|Try More Apps|Downloads|Community|Users|Upload App|Productivity|Media|Social|Reading|Developer|Utilities|Lifestyle|Games|Today's Picks|Past 7 Days|← Back to Explore|View|Loading Explore feed…|Opening story…|Loading store…|No Explore cards available right now.|Clear Search|Search Results|No matching apps found.|min read|featured apps|Failed to load|Get Open Core|Update Alerts|Push On|MeoW On|Configure MeoW / WebPush app update alerts|Setup|Global",
  "en-GB": "Qmart Open Core Catalog|Apps|Explore|Categories|Developer Console|Admin|Search apps, bundles or repos…|Search|Light|Dark|Language|All Devices|Phone|Tablet|PC / 2in1|Featured Picks|Apps Worth Trying|Fresh Apps|Popular Right Now|Top Downloads|Top Rated|Full Chart|Official Channel|Claim App|Verified|Back to Store|Screenshots|About|Permissions|Version History|Ratings & Reviews|Write a Review|Submit Review|Related Collections|More by Developer|Try More Apps|Downloads|Community|Users|Upload App|Productivity|Media|Social|Reading|Developer|Utilities|Lifestyle|Games|Today's Picks|Past 7 Days|← Back to Explore|View|Loading Explore feed…|Opening story…|Loading store…|No Explore cards available right now.|Clear Search|Search Results|No matching apps found.|min read|featured apps|Failed to load|Get Open Core|Update Alerts|Push On|MeoW On|Configure MeoW / WebPush app update alerts|Setup|Global",
  "fr-FR": "Catalogue Qmart Open Core|Apps|Explorer|Catégories|Console Développeur|Admin|Rechercher une app ou un dépôt…|Rechercher|Clair|Sombre|Langue|Tous les appareils|Téléphone|Tablette|PC / 2in1|Sélection à la une|Apps à découvrir|Nouveautés|Populaires|Top téléchargements|Mieux notées|Classement|Canal officiel|Revendiquer|Vérifié|Retour|Captures d'écran|À propos|Autorisations|Historique|Notes et avis|Rédiger un avis|Publier|Collections associées|Autres apps du développeur|Découvrir plus|Téléchargements|Communauté|Utilisateurs|Publier une app|Productivité|Multimédia|Social|Lecture|Développement|Système|Vie quotidienne|Jeux|Sélection du jour|7 derniers jours|← Retour à Explorer|Voir|Chargement d'Explorer…|Ouverture de l'article…|Chargement du catalogue…|Aucune carte Explorer disponible.|Effacer|Résultats|Aucune app trouvée.|min de lecture|apps sélectionnées|Échec du chargement|Obtenir Open Core|Alertes MAJ|Push actif|MeoW actif|Configurer les alertes MeoW / WebPush|Configurer|Global",
  "de-DE": "Qmart Open Core Katalog|Apps|Entdecken|Kategorien|Entwicklerkonsole|Admin|Apps, Pakete oder Repos suchen…|Suchen|Hell|Dunkel|Sprache|Alle Geräte|Telefon|Tablet|PC / 2in1|Top-Empfehlungen|Sehenswerte Apps|Neue Apps|Beliebt|Top-Downloads|Bestbewertet|Alle Ränge|Offizieller Kanal|App beanspruchen|Verifiziert|Zurück|Screenshots|Über diese App|Berechtigungen|Versionen|Bewertungen & Rezensionen|Rezension schreiben|Absenden|Ähnliche Sammlungen|Mehr vom Entwickler|Weitere Apps|Downloads|Community|Nutzer|App hochladen|Produktivität|Medien|Soziales|Lesen|Entwicklung|System|Alltag|Spiele|Tipps des Tages|Letzte 7 Tage|← Zurück zu Entdecken|Ansehen|Entdecken wird geladen…|Story wird geöffnet…|Katalog wird geladen…|Derzeit keine Entdecken-Karten verfügbar.|Suche löschen|Suchergebnisse|Keine passenden Apps gefunden.|Min. Lesezeit|ausgewählte Apps|Laden fehlgeschlagen|Open Core erhalten|Update-Push|Push aktiv|MeoW aktiv|MeoW / WebPush Update-Benachrichtigungen konfigurieren|Einrichten|Global",
  "ja-JP": "Qmart Open Core カタログ|アプリ|見つける|カテゴリ|開発者コンソール|管理|アプリ名・パッケージ・リポジトリを検索…|検索|ライト|ダーク|言語|すべて|スマホ|タブレット|PC / 2in1|注目のおすすめ|おすすめのアプリ|新着アプリ|人気のアプリ|ダウンロードランキング|高評価ランキング|すべて見る|公式チャネル|アプリを申請|認証済み|カタログへ戻る|スクリーンショット|アプリ紹介|権限|バージョン履歴|評価とレビュー|レビューを書く|投稿する|関連特集|この開発者の他アプリ|似たアプリを試す|ダウンロード|コミュニティ|ユーザー|アプリを投稿|仕事効率化|エンタメ|ソーシャル|読書・ニュース|開発ツール|システム|ライフスタイル|ゲーム|今日のおすすめ|過去 7 日間のおすすめ|← 見つけるに戻る|詳細を見る|おすすめを読み込み中…|ストーリーを開いています…|カタログを読み込み中…|表示できるおすすめカードがありません。|検索をクリア|検索結果|一致するアプリが見つかりませんでした。|分で読了|件の注目アプリ|読み込みに失敗しました|Open Core を入手|更新通知|通知オン|MeoW オン|MeoW / WebPush の更新通知を設定|設定|グローバル",
  "ko-KR": "Qmart Open Core 카탈로그|앱|탐색|카테고리|개발자 콘솔|관리자|앱, 패키지 또는 저장소 검색…|검색|라이트|다크|언어|전체 기기|스마트폰|태블릿|PC / 2in1|주요 추천|추천할 만한 앱|신규 앱|인기 앱|다운로드 순위|평점 순위|전체 순위|공식 채널|앱 소유권 신청|인증됨|카탈로그로|스크린샷|앱 소개|권한|버전 정보|평점 및 리뷰|리뷰 작성|등록|관련 컬렉션|개발자의 다른 앱|비슷한 앱 더 보기|다운로드|커뮤니티|사용자|앱 업로드|생산성|미디어|소셜|독서|개발 도구|시스템|라이프스타일|게임|오늘의 추천|최근 7일 추천|← 탐색으로 돌아가기|보기|탐색 피드 불러오는 중…|스토리 여는 중…|카탈로그 불러오는 중…|표시할 탐색 카드가 없습니다.|검색 지우기|검색 결과|일치하는 앱을 찾을 수 없습니다.|분 읽기|개 추천 앱|불러오기 실패|Open Core 받기|업데이트 알림|알림 켜짐|MeoW 켜짐|MeoW / WebPush 앱 업데이트 알림 설정|설정|글로벌",
  "it-IT": "Catalogo Qmart Open Core|App|Esplora|Categorie|Console Sviluppatore|Admin|Cerca app, pacchetti o repo…|Cerca|Chiaro|Scuro|Lingua|Tutti i dispositivi|Telefono|Tablet|PC / 2in1|In evidenza|App da provare|Nuove App|Più usate|Più scaricate|Più votate|Classifica|Canale ufficiale|Rivendica app|Verificata|Torna al catalogo|Schermate|Informazioni|Permessi|Versioni|Valutazioni e recensioni|Scrivi recensione|Invia|Raccolte correlate|Altro dallo sviluppatore|Prova altre app|Download|Community|Utenti|Carica app|Produttività|Media|Social|Lettura|Sviluppo|Sistema|Stile di vita|Giochi|Scelte di oggi|Ultimi 7 giorni|← Torna a Esplora|Vedi|Caricamento Esplora…|Apertura storia…|Caricamento catalogo…|Nessuna scheda Esplora disponibile.|Cancella ricerca|Risultati|Nessuna app trovata.|min di lettura|app in evidenza|Caricamento fallito|Ottieni Open Core|Avvisi aggiornamenti|Push attivo|MeoW attivo|Configura avvisi MeoW / WebPush|Configura|Globale",
  "nl-NL": "Qmart Open Core Catalogus|Apps|Ontdekken|Categorieën|Ontwikkelaarsconsole|Beheer|Zoek apps, pakketten of repo's…|Zoeken|Licht|Donker|Taal|Alle apparaten|Telefoon|Tablet|PC / 2in1|Uitgelicht|Apps om te proberen|Nieuwe Apps|Populair|Meest gedownload|Best beoordeeld|Volledige lijst|Officieel kanaal|App claimen|Geverifieerd|Terug|Schermafbeeldingen|Over|Machtigingen|Versies|Beoordelingen & reviews|Review schrijven|Versturen|Gerelateerde collecties|Meer van ontwikkelaar|Meer apps proberen|Downloads|Community|Gebruikers|App uploaden|Productiviteit|Media|Sociaal|Lezen|Ontwikkeling|Systeem|Lifestyle|Games|Keuzes van vandaag|Afgelopen 7 dagen|← Terug naar Ontdekken|Bekijken|Ontdekken laden…|Verhaal openen…|Catalogus laden…|Momenteel geen Ontdekken-kaarten beschikbaar.|Wissen|Zoekresultaten|Geen overeenkomende apps gevonden.|min leestijd|uitgelichte apps|Laden mislukt|Open Core ophalen|Updatemeldingen|Push aan|MeoW aan|MeoW / WebPush updatemeldingen instellen|Instellen|Wereldwijd",
  "es-ES": "Catálogo Qmart Open Core|Apps|Explorar|Categorías|Consola Desarrollador|Admin|Buscar apps, paquetes o repos…|Buscar|Claro|Oscuro|Idioma|Todos|Teléfono|Tableta|PC / 2in1|Destacados|Apps recomendadas|Nuevas Apps|Populares|Más descargadas|Mejor valoradas|Ranking completo|Canal oficial|Reclamar app|Verificada|Volver|Capturas|Acerca de|Permisos|Versiones|Valoraciones y reseñas|Escribir reseña|Enviar|Colecciones relacionadas|Más del desarrollador|Prueba más apps|Descargas|Comunidad|Usuarios|Subir app|Productividad|Multimedia|Social|Lectura|Desarrollo|Sistema|Estilo de vida|Juegos|Recomendados de hoy|Últimos 7 días|← Volver a Explorar|Ver|Cargando Explorar…|Abriendo historia…|Cargando catálogo…|No hay tarjetas de Explorar disponibles.|Borrar búsqueda|Resultados|No se encontraron apps.|min de lectura|apps destacadas|Error al cargar|Obtener Open Core|Alertas de actualización|Push activo|MeoW activo|Configurar alertas MeoW / WebPush|Configurar|Global",
  "es-419": "Catálogo Qmart Open Core|Apps|Explorar|Categorías|Consola Desarrollador|Admin|Buscar apps, paquetes o repos…|Buscar|Claro|Oscuro|Idioma|Todos|Teléfono|Tableta|PC / 2in1|Destacados|Apps recomendadas|Apps nuevas|Populares|Más descargadas|Mejor calificadas|Ranking completo|Canal oficial|Reclamar app|Verificada|Volver|Capturas|Descripción|Permisos|Versiones|Calificaciones y reseñas|Escribir reseña|Enviar|Colecciones relacionadas|Más del desarrollador|Descubre más apps|Descargas|Comunidad|Usuarios|Subir app|Productividad|Multimedia|Social|Lectura|Desarrollo|Sistema|Estilo de vida|Juegos|Recomendados de hoy|Últimos 7 días|← Volver a Explorar|Ver|Cargando Explorar…|Abriendo historia…|Cargando catálogo…|No hay tarjetas de Explorar disponibles.|Borrar búsqueda|Resultados|No se encontraron apps.|min de lectura|apps destacadas|Error al cargar|Obtener Open Core|Alertas de actualización|Push activo|MeoW activo|Configurar alertas MeoW / WebPush|Configurar|Global",
  "pt-PT": "Catálogo Qmart Open Core|Apps|Explorar|Categorias|Consola Programador|Admin|Pesquisar apps, pacotes ou repos…|Pesquisar|Claro|Escuro|Idioma|Todos|Telemóvel|Tablet|PC / 2in1|Destaques|Apps a experimentar|Novas Apps|Populares|Mais descarregadas|Melhor avaliadas|Ranking completo|Canal oficial|Reivindicar app|Verificada|Voltar|Capturas|Sobre|Permissões|Versões|Classificações e comentários|Escrever opinião|Submeter|Coleções relacionadas|Mais do programador|Experimente mais apps|Transferências|Comunidade|Utilizadores|Carregar app|Produtividade|Multimédia|Social|Leitura|Desenvolvimento|Sistema|Estilo de vida|Jogos|Escolhas de hoje|Últimos 7 dias|← Voltar a Explorar|Ver|A carregar Explorar…|A abrir história…|A carregar catálogo…|Sem cartões Explorar disponíveis.|Limpar pesquisa|Resultados|Nenhuma app encontrada.|min de leitura|apps em destaque|Falha ao carregar|Obter Open Core|Alertas de atualização|Push ativo|MeoW ativo|Configurar alertas MeoW / WebPush|Configurar|Global",
  "pt-BR": "Catálogo Qmart Open Core|Apps|Explorar|Categorias|Console Desenvolvedor|Admin|Buscar apps, pacotes ou repos…|Buscar|Claro|Escuro|Idioma|Todos|Celular|Tablet|PC / 2in1|Destaques|Apps que valem a pena|Novos Apps|Populares|Mais baixados|Mais bem avaliados|Ranking completo|Canal oficial|Reivindicar app|Verificado|Voltar|Capturas|Sobre|Permissões|Versões|Avaliações e comentários|Escrever avaliação|Enviar|Coleções relacionadas|Mais do desenvolvedor|Experimente mais apps|Downloads|Comunidade|Usuários|Enviar app|Produtividade|Mídia|Social|Leitura|Desenvolvimento|Sistema|Estilo de vida|Jogos|Destaques de hoje|Últimos 7 dias|← Voltar a Explorar|Ver|Carregando Explorar…|Abrindo história…|Carregando catálogo…|Nenhum cartão Explorar disponível.|Limpar busca|Resultados|Nenhum app encontrado.|min de leitura|apps selecionados|Falha ao carregar|Obter Open Core|Alertas de atualização|Push ativo|MeoW ativo|Configurar alertas MeoW / WebPush|Configurar|Global",
  "ar": "دليل Qmart Open Core|التطبيقات|استكشاف|الفئات|لوحة المطوّر|الإدارة|ابحث عن التطبيقات أو الحزم…|بحث|فاتح|داكن|اللغة|كل الأجهزة|هاتف|لوحي|حاسوب|مختارات مميزة|تطبيقات تستحق التجربة|تطبيقات جديدة|الأكثر شعبية|الأكثر تحميلاً|الأعلى تقييماً|القائمة الكاملة|القناة الرسمية|المطالبة بالملكية|موثّق|العودة للدليل|لقطات الشاشة|حول التطبيق|الأذونات|سجل الإصدارات|التقييمات والمراجعات|كتابة مراجعة|إرسال|مجموعات ذات صلة|المزيد من المطوّر|جرّب تطبيقات مشابهة|التنزيلات|المجتمع|المستخدمون|رفع تطبيق|الإنتاجية|الوسائط|التواصل|القراءة|التطوير|النظام|أسلوب الحياة|الألعاب|مختارات اليوم|آخر 7 أيام|العودة إلى استكشاف →|عرض|جارٍ تحميل الاستكشاف…|جارٍ فتح القصة…|جارٍ تحميل الدليل…|لا توجد بطاقات استكشاف حالياً.|مسح البحث|نتائج البحث|لم يتم العثور على تطبيقات مطابقة.|دقيقة قراءة|تطبيقات مختارة|فشل التحميل|الحصول على Open Core|تنبيهات التحديث|الإشعارات مفعّلة|MeoW مفعّل|إعداد تنبيهات تحديث التطبيقات عبر MeoW / WebPush|إعداد|عالمي",
  "id-ID": "Katalog Qmart Open Core|Aplikasi|Jelajahi|Kategori|Konsol Pengembang|Admin|Cari aplikasi, paket, atau repo…|Cari|Terang|Gelap|Bahasa|Semua Perangkat|Ponsel|Tablet|PC / 2in1|Pilihan Utama|Layak Dicoba|Aplikasi Baru|Populer|Unduhan Teratas|Rating Tertinggi|Lihat Semua|Saluran Resmi|Klaim Aplikasi|Terverifikasi|Kembali|Tangkapan Layar|Tentang|Izin|Riwayat Versi|Rating & Ulasan|Tulis Ulasan|Kirim|Koleksi Terkait|Lainnya dari Pengembang|Coba Aplikasi Lain|Unduhan|Komunitas|Pengguna|Unggah Aplikasi|Produktivitas|Media|Sosial|Bacaan|Pengembang|Utilitas|Gaya Hidup|Game|Pilihan Hari Ini|7 Hari Terakhir|← Kembali ke Jelajahi|Lihat|Memuat Jelajahi…|Membuka cerita…|Memuat katalog…|Belum ada kartu Jelajahi tersedia.|Hapus Pencarian|Hasil Pencarian|Tidak ada aplikasi yang cocok.|mnt baca|aplikasi pilihan|Gagal memuat|Dapatkan Open Core|Notifikasi Pembaruan|Push Aktif|MeoW Aktif|Atur notifikasi pembaruan MeoW / WebPush|Atur|Global",
  "vi-VN": "Danh mục Qmart Open Core|Ứng dụng|Khám phá|Danh mục|Bảng điều khiển|Quản trị|Tìm ứng dụng, gói hoặc kho mã…|Tìm|Sáng|Tối|Ngôn ngữ|Tất cả thiết bị|Điện thoại|Máy tính bảng|PC / 2in1|Nổi bật|Đáng trải nghiệm|Ứng dụng mới|Phổ biến nhất|Tải nhiều nhất|Đánh giá cao nhất|Bảng đầy đủ|Kênh chính thức|Xác nhận chủ sở hữu|Đã xác minh|Quay lại|Ảnh chụp màn hình|Giới thiệu|Quyền hệ thống|Phiên bản|Đánh giá & Nhận xét|Viết nhận xét|Gửi|Bộ sưu tập liên quan|Ứng dụng khác cùng tác giả|Thử thêm ứng dụng|Lượt tải|Cộng đồng|Người dùng|Tải lên ứng dụng|Hiệu suất|Giải trí|Mạng xã hội|Đọc sách|Lập trình|Hệ thống|Đời sống|Trò chơi|Đề xuất hôm nay|7 ngày qua|← Quay lại Khám phá|Xem|Đang tải Khám phá…|Đang mở bài viết…|Đang tải danh mục…|Hiện chưa có thẻ Khám phá nào.|Xóa tìm kiếm|Kết quả tìm kiếm|Không tìm thấy ứng dụng phù hợp.|phút đọc|ứng dụng nổi bật|Tải thất bại|Nhận Open Core|Thông báo cập nhật|Push đang bật|MeoW đang bật|Cấu hình thông báo cập nhật MeoW / WebPush|Cài đặt|Toàn cầu",
  "th-TH": "แคตตาล็อก Qmart Open Core|แอป|สำรวจ|หมวดหมู่|คอนโซลนักพัฒนา|ผู้ดูแล|ค้นหาแอป แพ็กเกจ หรือรีโป…|ค้นหา|สว่าง|มืด|ภาษา|ทุกอุปกรณ์|มือถือ|แท็บเล็ต|PC / 2in1|แนะนำพิเศษ|แอปที่น่าลอง|แอปมาใหม่|แอปยอดนิยม|ยอดดาวน์โหลดสูงสุด|คะแนนสูงสุด|ดูอันดับทั้งหมด|ช่องทางอย่างเป็นทางการ|ยืนยันความเป็นเจ้าของ|ยืนยันแล้ว|กลับสู่แคตตาล็อก|ภาพหน้าจอ|เกี่ยวกับแอป|สิทธิ์การใช้งาน|ประวัติเวอร์ชัน|คะแนนและรีวิว|เขียนรีวิว|ส่งรีวิว|คอลเลกชันที่เกี่ยวข้อง|แอปอื่นจากนักพัฒนานี้|ลองแอปเพิ่มเติม|ดาวน์โหลด|ชุมชน|ผู้ใช้|อัปโหลดแอป|ประสิทธิภาพ|สื่อบันเทิง|โซเชียล|การอ่าน|นักพัฒนา|ระบบ|ไลฟ์สไตล์|เกม|แนะนำวันนี้|7 วันที่ผ่านมา|← กลับไปที่สำรวจ|ดูรายละเอียด|กำลังโหลดหน้าสำรวจ…|กำลังเปิดเรื่องราว…|กำลังโหลดแคตตาล็อก…|ยังไม่มีการ์ดสำรวจในขณะนี้|ล้างการค้นหา|ผลการค้นหา|ไม่พบแอปที่ตรงกัน|นาทีในการอ่าน|แอปแนะนำ|โหลดไม่สำเร็จ|รับ Open Core|แจ้งเตือนอัปเดต|เปิด Push แล้ว|เปิด MeoW แล้ว|ตั้งค่าการแจ้งเตือนอัปเดตผ่าน MeoW / WebPush|ตั้งค่า|ทั่วโลก",
  "ms-MY": "Katalog Qmart Open Core|Aplikasi|Teroka|Kategori|Konsol Pembangun|Admin|Cari aplikasi, pakej atau repo…|Cari|Cerah|Gelap|Bahasa|Semua Peranti|Telefon|Tablet|PC / 2in1|Pilihan Utama|Patut Dicuba|Aplikasi Baharu|Popular|Muat Turun Tertinggi|Penarafan Tertinggi|Carta Penuh|Saluran Rasmi|Tuntut Aplikasi|Disahkan|Kembali|Tangkapan Skrin|Perihal|Kebenaran|Sejarah Versi|Penarafan & Ulasan|Tulis Ulasan|Hantar|Koleksi Berkaitan|Lagi oleh Pembangun|Cuba Lagi Aplikasi|Muat Turun|Komuniti|Pengguna|Muat Naik|Produktiviti|Media|Sosial|Bacaan|Pembangun|Sistem|Gaya Hidup|Permainan|Pilihan Hari Ini|7 Hari Lalu|← Kembali ke Teroka|Lihat|Memuatkan Teroka…|Membuka cerita…|Memuatkan katalog…|Tiada kad Teroka tersedia buat masa ini.|Kosongkan Carian|Hasil Carian|Tiada aplikasi sepadan ditemui.|min bacaan|aplikasi pilihan|Gagal dimuatkan|Dapatkan Open Core|Makluman Kemas Kini|Push Aktif|MeoW Aktif|Tetapkan makluman kemas kini MeoW / WebPush|Tetapkan|Global",
  "fil-PH": "Katalogo ng Qmart Open Core|Mga App|Tuklasin|Mga Kategorya|Developer Console|Admin|Maghanap ng app, package o repo…|Hanapin|Maliwanag|Madilim|Wika|Lahat ng Device|Telepono|Tablet|PC / 2in1|Mga Tampok|Sulit Subukan|Mga Bagong App|Sikat Ngayon|Pinakamaraming Download|Pinakamataas na Rating|Buong Tsart|Opisyal na Channel|Angkinin ang App|Beripikado|Bumalik|Mga Screenshot|Tungkol sa App|Mga Pahintulot|Mga Bersyon|Mga Rating at Review|Sumulat ng Review|Isumite|Kaugnay na Koleksyon|Iba pa ng Developer|Subukan ang Iba|Download|Komunidad|Gumagamit|Mag-upload|Produktibidad|Midya|Sosyal|Pagbabasa|Developer|Sistema|Pamumuhay|Mga Laro|Mga Tampok Ngayon|Nakalipas na 7 Araw|← Bumalik sa Tuklasin|Tingnan|Nilo-load ang Tuklasin…|Binubuksan ang kuwento…|Nilo-load ang katalogo…|Walang magagamit na Explore card ngayon.|I-clear ang Paghahanap|Resulta ng Paghahanap|Walang nahanap na tumutugmang app.|min basahin|tampok na app|Nabigong mag-load|Kunin ang Open Core|Mga Alerto sa Update|Naka-on ang Push|Naka-on ang MeoW|I-configure ang mga alerto sa update ng MeoW / WebPush|I-setup|Global",
  "sw": "Katalogi ya Qmart Open Core|Programu|Gundua|Kategoria|Dashibodi ya Msanidi|Msimamizi|Tafuta programu au vifurushi…|Tafuta|Mwanga|Giza|Lugha|Vifaa Vyote|Simu|Kishikwambi|PC / 2in1|Zilizopendekezwa|Programu za Kujaribu|Programu Mpya|Maarufu Sasa|Zilizopakuliwa Zaidi|Ukadiriaji Bora|Orodha Kamili|Njia Rasmi|Dai Umiliki|Imethibitishwa|Rudi Kwenye Katalogi|Picha za Skrini|Kuhusu|Ruhusa|Matoleo|Ukadiriaji na Maoni|Andika Maoni|Wasilisha|Mikusanyiko Husika|Zaidi kutoka kwa Msanidi|Jaribu Zaidi|Vipakuliwa|Jamii|Watumiaji|Pakia Programu|Tija|Vyombo vya Habari|Kijamii|Usomaji|Wasanidi|Mfumo|Maisha|Michezo|Chaguo za Leo|Siku 7 Zilizopita|← Rudi Gundua|Tazama|Inapakia Gundua…|Inafungua hadithi…|Inapakia katalogi…|Hakuna kadi za Gundua kwa sasa.|Futa Utafutaji|Matokeo ya Utafutaji|Hakuna programu zilizolingana.|dak kusoma|programu teule|Imeshindwa kupakia|Pata Open Core|Arifa za Sasisho|Push Imewashwa|MeoW Imewashwa|Sanidi arifa za sasisho za MeoW / WebPush|Sanidi|Kimataifa",
  "ru-RU": "Каталог Qmart Open Core|Приложения|Обзор|Категории|Консоль разработчика|Админ|Поиск приложений, пакетов или репо…|Поиск|Светлая|Тёмная|Язык|Все устройства|Телефон|Планшет|PC / 2in1|Выбор редакции|Стоит попробовать|Новые приложения|Популярные сейчас|Топ загрузок|Топ рейтинга|Весь рейтинг|Официальный канал|Заявить права|Подтверждено|В каталог|Скриншоты|Описание|Разрешения|История версий|Оценки и отзывы|Написать отзыв|Отправить|Связанные подборки|Другие от разработчика|Похожие приложения|Загрузки|Сообщество|Пользователи|Загрузить|Продуктивность|Мультимедиа|Общение|Чтение|Разработка|Система|Образ жизни|Игры|Выбор дня|За последние 7 дней|← Назад к Обзору|Открыть|Загрузка Обзора…|Открытие статьи…|Загрузка каталога…|Карточки Обзора пока недоступны.|Сбросить поиск|Результаты поиска|Подходящих приложений не найдено.|мин чтения|подборка приложений|Ошибка загрузки|Получить Open Core|Уведомления об обновлениях|Push вкл.|MeoW вкл.|Настроить уведомления об обновлениях MeoW / WebPush|Настроить|Глобальный",
  "pl-PL": "Katalog Qmart Open Core|Aplikacje|Odkrywaj|Kategorie|Konsola Dewelopera|Admin|Szukaj aplikacji, pakietów lub repo…|Szukaj|Jasny|Ciemny|Język|Wszystkie|Telefon|Tablet|PC / 2in1|Polecane|Warto wypróbować|Nowe aplikacje|Popularne teraz|Najczęściej pobierane|Najwyżej oceniane|Pełny ranking|Oficjalny kanał|Przejmij aplikację|Zweryfikowana|Powrót|Zrzuty ekranu|O aplikacji|Uprawnienia|Wersje|Oceny i opinie|Napisz opinię|Wyślij|Powiązane kolekcje|Więcej od dewelopera|Sprawdź podobne|Pobrania|Społeczność|Użytkownicy|Dodaj aplikację|Produktywność|Multimedia|Społeczność|Czytanie|Programowanie|System|Styl życia|Gry|Wybór dnia|Ostatnie 7 dni|← Wróć do Odkrywaj|Zobacz|Ładowanie Odkrywaj…|Otwieranie artykułu…|Ładowanie katalogu…|Brak dostępnych kart Odkrywaj.|Wyczyść szukanie|Wyniki wyszukiwania|Nie znaleziono pasujących aplikacji.|min czytania|polecanych aplikacji|Błąd ładowania|Uzyskaj Open Core|Powiadomienia o aktualizacjach|Push wł.|MeoW wł.|Skonfiguruj powiadomienia MeoW / WebPush|Konfiguruj|Globalny",
  "tr-TR": "Qmart Open Core Kataloğu|Uygulamalar|Keşfet|Kategoriler|Geliştirici Paneli|Yönetim|Uygulama, paket veya repo ara…|Ara|Açık|Koyu|Dil|Tüm Cihazlar|Telefon|Tablet|PC / 2in1|Öne Çıkanlar|Denemeye Değer|Yeni Uygulamalar|Popüler|En Çok İndirilenler|En Yüksek Puanlılar|Tam Liste|Resmi Kanal|Uygulamayı Sahiplen|Doğrulandı|Kataloğa Dön|Ekran Görüntüleri|Hakkında|İzinler|Sürüm Geçmişi|Puanlar ve Yorumlar|Yorum Yaz|Gönder|İlgili Koleksiyonlar|Geliştiricinin Diğerleri|Benzer Uygulamalar|İndirme|Topluluk|Kullanıcılar|Uygulama Yükle|Üretkenlik|Medya|Sosyal|Okuma|Geliştirme|Sistem|Yaşam|Oyunlar|Günün Seçkileri|Son 7 Gün|← Keşfet'e Dön|Görüntüle|Keşfet yükleniyor…|Hikaye açılıyor…|Katalog yükleniyor…|Şu anda Keşfet kartı bulunmuyor.|Aramayı Temizle|Arama Sonuçları|Eşleşen uygulama bulunamadı.|dk okuma|seçili uygulama|Yüklenemedi|Open Core Edin|Güncelleme Bildirimleri|Push Açık|MeoW Açık|MeoW / WebPush güncelleme bildirimlerini ayarla|Ayarla|Küresel",
};

const PARSED_PACKS: Record<string, Record<I18nKey, string>> = {};
for (const [tag, raw] of Object.entries(RAW_PACKS)) {
  const vals = raw.split("|");
  const dict = {} as Record<I18nKey, string>;
  KEYS.forEach((k, idx) => {
    dict[k] = vals[idx] || k;
  });
  PARSED_PACKS[tag] = dict;
}

const LOCALE_STORAGE_KEY = "qmart_locale";

export function resolveLocaleTag(choice: string, navLangs?: readonly string[]): string {
  if (choice && choice !== "system" && PARSED_PACKS[choice]) return choice;
  const list =
    navLangs && navLangs.length > 0
      ? navLangs
      : typeof navigator !== "undefined"
        ? navigator.languages && navigator.languages.length > 0
          ? navigator.languages
          : [navigator.language]
        : ["zh-Hans"];
  for (const raw of list) {
    if (!raw) continue;
    const norm = raw.trim().replace(/_/g, "-").toLowerCase();
    const exact = Object.keys(PARSED_PACKS).find((t) => t.toLowerCase() === norm);
    if (exact) return exact;
    const base = norm.split("-")[0];
    if (base === "zh") return /(?:hant|tw|hk|mo)/.test(norm) ? "zh-Hant" : "zh-Hans";
    if (base === "en") return norm.includes("gb") ? "en-GB" : "en-US";
    if (base === "es") return /(?:419|mx|ar|cl|co|pe|ve|uy|ec|bo|py|do|cr|pa|gt|hn|sv|ni|cu|pr)/.test(norm) ? "es-419" : "es-ES";
    if (base === "pt") return norm.includes("br") ? "pt-BR" : "pt-PT";
    if (base === "ar") return "ar";
    if (base === "sw") return "sw";
    if (base === "fil" || base === "tl") return "fil-PH";
    if (base === "in" || base === "id") return "id-ID";
    const found = Object.keys(PARSED_PACKS).find((t) => t.toLowerCase().split("-")[0] === base);
    if (found) return found;
  }
  return "zh-Hans";
}

interface I18nContextValue {
  choice: string;
  locale: string;
  rtl: boolean;
  setChoice: (tag: string) => void;
  t: (key: I18nKey) => string;
  tCategory: (cat: string) => string;
}

const I18nContext = createContext<I18nContextValue>({
  choice: "system",
  locale: "zh-Hans",
  rtl: false,
  setChoice: () => undefined,
  t: (k) => PARSED_PACKS["zh-Hans"][k] || k,
  tCategory: (c) => c,
});

export function I18nProvider({ children }: { children: React.ReactNode }) {
  const [choice, setChoiceState] = useState<string>("system");
  const [locale, setLocale] = useState<string>("zh-Hans");

  useEffect(() => {
    const applyLocale = () => {
      const saved = safeGetItem(LOCALE_STORAGE_KEY);
      const nextChoice = saved && QMART_LANGUAGES.some((l) => l.tag === saved) ? saved : "system";
      const resolved = resolveLocaleTag(nextChoice);
      setChoiceState(nextChoice);
      setLocale(resolved);
      if (typeof document !== "undefined") {
        document.documentElement.lang = resolved;
        document.documentElement.dir = resolved === "ar" ? "rtl" : "ltr";
      }
    };
    applyLocale();
    window.addEventListener("languagechange", applyLocale);
    return () => window.removeEventListener("languagechange", applyLocale);
  }, []);

  const setChoice = (tag: string) => {
    const resolved = resolveLocaleTag(tag);
    setChoiceState(tag);
    setLocale(resolved);
    if (typeof document !== "undefined") {
      document.documentElement.lang = resolved;
      document.documentElement.dir = resolved === "ar" ? "rtl" : "ltr";
    }
    safeSetItem(LOCALE_STORAGE_KEY, tag);
  };

  const value = useMemo<I18nContextValue>(() => {
    const pack = PARSED_PACKS[locale] || PARSED_PACKS["zh-Hans"];
    return {
      choice,
      locale,
      rtl: locale === "ar",
      setChoice,
      t: (key: I18nKey) => pack[key] || PARSED_PACKS["en-US"][key] || key,
      tCategory: (cat: string) => {
        const k = `cat_${cat}` as I18nKey;
        return pack[k] || cat;
      },
    };
  }, [choice, locale]);

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18nContextValue {
  return useContext(I18nContext);
}
