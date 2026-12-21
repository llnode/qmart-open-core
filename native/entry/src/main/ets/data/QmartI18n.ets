/**
 * Qmart Open Core — 24-Language Localization Engine & RTL Resolver.
 *
 * Loads and persists the user's locale preference (`system` or one of 24 BCP-47 tags),
 * parses core + extended (`QmartI18nData.ets`) pipe-delimited translation packs into
 * in-memory lookup maps, publishes `qmartLocale` / `qmartRtl` to `AppStorage`, and
 * synchronizes the coarse `zh`/`en` fallback used by shared dialogs.
 */
import { common } from '@kit.AbilityKit';
import { preferences } from '@kit.ArkData';
import { i18n } from '@kit.LocalizationKit';
import { util } from '@kit.ArkTS';
import { AppLanguagePreferences } from './AppLanguagePreferences';
import { I18n } from './I18n';
import { QMART_EXT_KEYS, QMART_EXT_PACKS } from './QmartI18nData';

export interface QmartLanguageOption {
  tag: string;
  name: string;
  rtl: boolean;
}

export const QMART_LANGUAGES: QmartLanguageOption[] = [
  { tag: 'system', name: '自动（跟随系统） / Auto', rtl: false },
  { tag: 'zh-Hans', name: '简体中文（中国）', rtl: false },
  { tag: 'zh-Hant', name: '繁體中文（港澳臺）', rtl: false },
  { tag: 'en-US', name: 'English (US)', rtl: false },
  { tag: 'en-GB', name: 'English (UK)', rtl: false },
  { tag: 'fr-FR', name: 'Français', rtl: false },
  { tag: 'de-DE', name: 'Deutsch', rtl: false },
  { tag: 'ja-JP', name: '日本語', rtl: false },
  { tag: 'ko-KR', name: '한국어', rtl: false },
  { tag: 'it-IT', name: 'Italiano', rtl: false },
  { tag: 'nl-NL', name: 'Nederlands', rtl: false },
  { tag: 'es-ES', name: 'Español', rtl: false },
  { tag: 'es-419', name: 'Español (Latinoamérica)', rtl: false },
  { tag: 'pt-PT', name: 'Português', rtl: false },
  { tag: 'pt-BR', name: 'Português (Brasil)', rtl: false },
  { tag: 'ar', name: 'العربية', rtl: true },
  { tag: 'id-ID', name: 'Bahasa Indonesia', rtl: false },
  { tag: 'vi-VN', name: 'Tiếng Việt', rtl: false },
  { tag: 'th-TH', name: 'ไทย', rtl: false },
  { tag: 'ms-MY', name: 'Bahasa Melayu', rtl: false },
  { tag: 'fil-PH', name: 'Filipino', rtl: false },
  { tag: 'sw', name: 'Kiswahili', rtl: false },
  { tag: 'ru-RU', name: 'Русский', rtl: false },
  { tag: 'pl-PL', name: 'Polski', rtl: false },
  { tag: 'tr-TR', name: 'Türkçe', rtl: false }
];

const KEYS: string[] = [
  'tab_explore', 'tab_apps', 'tab_upload', 'tab_me',
  'search_placeholder', 'search', 'cancel', 'confirm', 'retry', 'refresh', 'close',
  'featured', 'worth_trying', 'fresh_apps', 'popular_apps', 'history_recs',
  'install', 'open', 'update', 'claim_app', 'verified', 'more', 'collapse',
  'version_history', 'view_more_versions', 'collapse_versions', 'permissions',
  'ratings_reviews', 'write_review', 'related_collections', 'more_by_dev', 'try_more_apps',
  'settings', 'appearance', 'app_icon', 'tab_height', 'liquid_glass', 'accent_color',
  'language', 'updates_push', 'check_app_updates', 'check_self_update', 'about_qmart',
  'google_signin', 'email_signin', 'create_account', 'sign_out',
  'upload_title', 'upload_desc', 'import_github_btn', 'updates_available',
  'cat_效率工具', 'cat_影音娱乐', 'cat_社交通讯', 'cat_阅读资讯',
  'cat_开发调试', 'cat_系统增强', 'cat_生活服务', 'cat_游戏', 'categories'
];

const PACKS: Record<string, string> = {
  'zh-Hans': '探索|应用|开发者|我的|搜索应用、包名或仓库…|搜索|取消|确认|重试|刷新|关闭|精选|这些 App 值得一试|新鲜 App|大家都在用的 App|历史推荐|安装|打开|更新|认领应用|已认证|更多|收起|版本信息与历史版本|查看更多历史版本|收起历史版本|应用权限|评分与评论|写评论|相关专题|此开发者的其它 App|试试更多 App|设置|外观|应用图标|底部导航栏高度|液态玻璃与光感|主题强调色|界面语言|推送配置|检查应用更新|检查 Qmart Open Core 更新|关于 Qmart Open Core|使用 Google 账号一键登录|邮箱登录|创建账户|退出登录|开发者与社区志愿者中心|支持开发者、社区志愿者及管理员使用 Google 或邮箱登录，三步上架鸿蒙应用或处理社区待审核队列。|一键抓取 GitHub Release 并提交审核|可更新应用|效率工具|影音娱乐|社交通讯|阅读资讯|开发调试|系统增强|生活服务|游戏|分类',
  'zh-Hant': '探索|應用|開發者|我的|搜尋應用、套件名或倉庫…|搜尋|取消|確認|重試|重新整理|關閉|精選|這些 App 值得一試|新鮮 App|大家都在用的 App|歷史推薦|安裝|開啟|更新|認領應用|已認證|更多|收起|版本資訊與歷史版本|查看更多歷史版本|收起歷史版本|應用權限|評分與評論|撰寫評論|相關專題|此開發者的其他 App|試試更多 App|設定|外觀|應用圖示|底部導覽列高度|液態玻璃與光感|主題強調色|介面語言|推播設定|檢查應用更新|檢查 Qmart Open Core 更新|關於 Qmart Open Core|使用 Google 帳號一鍵登入|電子郵件登入|建立帳戶|登出|開發者與社群志工中心|支援開發者、社群志工及管理員使用 Google 或電子郵件登入，三步驟上架鴻蒙應用或處理待審核佇列。|一鍵抓取 GitHub Release 並提交審核|可更新應用|效率工具|影音娛樂|社交通訊|閱讀資訊|開發除錯|系統增強|生活服務|遊戲|分類',
  'en-US': 'Explore|Apps|Developer|Me|Search apps, bundles or repos…|Search|Cancel|Confirm|Retry|Refresh|Close|Featured|Apps Worth Trying|Fresh Apps|Popular Right Now|Past Picks|Install|Open|Update|Claim App|Verified|More|Less|Version History|Show More Versions|Collapse History|Permissions|Ratings & Reviews|Write Review|Related Collections|More by Developer|Try More Apps|Settings|Appearance|App Icon|Tab Bar Height|Liquid Glass & Light|Accent Color|Language|Push Settings|Check App Updates|Check Qmart Open Core Update|About Qmart Open Core|Continue with Google|Email Sign In|Create Account|Sign Out|Developer & Volunteer Hub|Sign in with Google or email as a Developer, Community Volunteer, or Admin to publish apps or review queues.|Import GitHub Release & Submit|Available Updates|Productivity|Media|Social|Reading|Developer|Utilities|Lifestyle|Games|Categories',
  'en-GB': 'Explore|Apps|Developer|Me|Search apps, bundles or repos…|Search|Cancel|Confirm|Retry|Refresh|Close|Featured|Apps Worth Trying|Fresh Apps|Popular Right Now|Past Picks|Install|Open|Update|Claim App|Verified|More|Less|Version History|Show More Versions|Collapse History|Permissions|Ratings & Reviews|Write Review|Related Collections|More by Developer|Try More Apps|Settings|Appearance|App Icon|Tab Bar Height|Liquid Glass & Light|Accent Colour|Language|Push Settings|Check App Updates|Check Qmart Open Core Update|About Qmart Open Core|Continue with Google|Email Sign In|Create Account|Sign Out|Developer & Volunteer Hub|Sign in with Google or email as a Developer, Community Volunteer, or Admin to publish apps or review queues.|Import GitHub Release & Submit|Available Updates|Productivity|Media|Social|Reading|Developer|Utilities|Lifestyle|Games|Categories',
  'fr-FR': 'Explorer|Apps|Développeur|Moi|Rechercher une app ou un dépôt…|Rechercher|Annuler|Confirmer|Réessayer|Actualiser|Fermer|À la une|Apps à découvrir|Nouveautés|Populaires|Sélections passées|Installer|Ouvrir|Mettre à jour|Revendiquer|Vérifié|Plus|Réduire|Historique des versions|Voir plus de versions|Masquer l’historique|Autorisations|Notes et avis|Rédiger un avis|Collections associées|Autres apps du développeur|Découvrir plus|Paramètres|Apparence|Icône de l’app|Hauteur de la barre|Verre liquide|Couleur d’accent|Langue|Paramètres push|Vérifier les apps|Mettre à jour Qmart Open Core|À propos de Qmart Open Core|Continuer avec Google|Connexion e-mail|Créer un compte|Déconnexion|Espace Développeur & Bénévole|Connectez-vous avec Google ou e-mail en tant que développeur, bénévole ou administrateur pour publier ou modérer.|Importer GitHub Release|Mises à jour disponibles|Productivité|Multimédia|Social|Lecture|Développement|Système|Vie quotidienne|Jeux|Catégories',
  'de-DE': 'Entdecken|Apps|Entwickler|Ich|Apps, Pakete oder Repos suchen…|Suchen|Abbrechen|Bestätigen|Erneut|Aktualisieren|Schließen|Empfohlen|Sehenswerte Apps|Neue Apps|Beliebt|Frühere Tipps|Installieren|Öffnen|Aktualisieren|Beanspruchen|Verifiziert|Mehr|Weniger|Versionsverlauf|Weitere Versionen|Verlauf einklappen|Berechtigungen|Bewertungen|Rezension schreiben|Ähnliche Sammlungen|Mehr vom Entwickler|Weitere Apps|Einstellungen|Erscheinungsbild|App-Symbol|Tab-Leistenhöhe|Flüssigglas & Licht|Akzentfarbe|Sprache|Push-Einstellungen|App-Updates prüfen|Qmart Open Core-Update prüfen|Über Qmart Open Core|Mit Google fortfahren|E-Mail-Login|Konto erstellen|Abmelden|Entwickler & Freiwillige|Melde dich mit Google oder E-Mail als Entwickler, Freiwilliger oder Admin an, um Apps einzureichen oder zu prüfen.|GitHub Release importieren|Verfügbare Updates|Produktivität|Medien|Soziales|Lesen|Entwicklung|System|Alltag|Spiele|Kategorien',
  'ja-JP': '見つける|アプリ|開発者|マイ|アプリ名・パッケージ・リポジトリを検索…|検索|キャンセル|確認|再試行|更新|閉じる|注目|おすすめのアプリ|新着アプリ|人気のアプリ|過去のおすすめ|入手|開く|更新|申請する|認証済み|もっと見る|閉じる|バージョン履歴|過去のバージョンを表示|履歴を折りたたむ|権限|評価とレビュー|レビューを書く|関連特集|この開発者の他アプリ|似たアプリを試す|設定|外観|アプリアイコン|タブバーの高さ|リキッドグラス効果|アクセントカラー|言語|プッシュ設定|アプリ更新を確認|Qmart Open Core の更新を確認|Qmart Open Core について|Google で続行|メールでログイン|アカウント作成|ログアウト|開発者・ボランティアセンター|開発者・コミュニティボランティア・管理者は Google またはメールでログインし、公開や審査を行えます。|GitHub Release を取り込んで申請|更新可能なアプリ|仕事効率化|エンタメ|ソーシャル|読書・ニュース|開発ツール|システム|ライフスタイル|ゲーム|カテゴリ',
  'ko-KR': '탐색|앱|개발자|내 정보|앱, 패키지 또는 저장소 검색…|검색|취소|확인|재시도|새로고침|닫기|추천|추천할 만한 앱|신규 앱|인기 앱|이전 추천|설치|열기|업데이트|소유권 신청|인증됨|더 보기|접기|버전 기록|이전 버전 더 보기|버전 기록 접기|권한|평점 및 리뷰|리뷰 작성|관련 컬렉션|개발자의 다른 앱|비슷한 앱 더 보기|설정|외관|앱 아이콘|탭 바 높이|리퀴드 글래스|강조 색상|언어|푸시 설정|앱 업데이트 확인|Qmart Open Core 업데이트 확인|Qmart Open Core 정보|Google로 계속하기|이메일 로그인|계정 만들기|로그아웃|개발자 및 커뮤니티 자원봉사자|개발자·커뮤니티 자원봉사자·관리자는 Google 또는 이메일로 로그인해 앱 등록 및 심사 대기열을 처리할 수 있습니다.|GitHub Release 가져오기|업데이트 가능|생산성|미디어|소셜|독서|개발 도구|시스템|라이프스타일|게임|카테고리',
  'it-IT': 'Esplora|App|Sviluppatore|Profilo|Cerca app, pacchetti o repo…|Cerca|Annulla|Conferma|Riprova|Aggiorna|Chiudi|In evidenza|App da provare|Nuove App|Più usate|Scelte precedenti|Installa|Apri|Aggiorna|Rivendica|Verificata|Altro|Riduci|Cronologia versioni|Mostra più versioni|Comprimi cronologia|Permessi|Valutazioni e recensioni|Scrivi recensione|Raccolte correlate|Altro dallo sviluppatore|Prova altre app|Impostazioni|Aspetto|Icona app|Altezza barra schede|Vetro liquido|Colore accento|Lingua|Impostazioni push|Controlla aggiornamenti|Aggiorna Qmart Open Core|Info su Qmart Open Core|Continua con Google|Accedi con e-mail|Crea account|Esci|Area Sviluppatori e Volontari|Accedi con Google o e-mail come sviluppatore, volontario o admin per pubblicare app o gestire le revisioni.|Importa GitHub Release|Aggiornamenti disponibili|Produttività|Media|Social|Lettura|Sviluppo|Sistema|Stile di vita|Giochi|Categorie',
  'nl-NL': 'Ontdekken|Apps|Ontwikkelaar|Ik|Zoek apps, pakketten of repo’s…|Zoeken|Annuleren|Bevestigen|Opnieuw|Vernieuwen|Sluiten|Uitgelicht|Apps om te proberen|Nieuwe Apps|Populair|Eerdere keuzes|Installeren|Openen|Bijwerken|Claimen|Geverifieerd|Meer|Minder|Versiegeschiedenis|Meer versies tonen|Geschiedenis inklappen|Machtigingen|Beoordelingen|Review schrijven|Gerelateerde collecties|Meer van ontwikkelaar|Meer apps proberen|Instellingen|Weergave|App-icoon|Tabbalkhoogte|Vloeibaar glas|Accentkleur|Taal|Push-instellingen|Updates controleren|Qmart Open Core-update zoeken|Over Qmart Open Core|Doorgaan met Google|E-mail login|Account maken|Uitloggen|Ontwikkelaars & Vrijwilligers|Log in met Google of e-mail als ontwikkelaar, vrijwilliger of beheerder om apps te publiceren of te beoordelen.|GitHub Release importeren|Beschikbare updates|Productiviteit|Media|Sociaal|Lezen|Ontwikkeling|Systeem|Lifestyle|Games|Categorieën',
  'es-ES': 'Explorar|Apps|Desarrollador|Yo|Buscar apps, paquetes o repos…|Buscar|Cancelar|Confirmar|Reintentar|Actualizar|Cerrar|Destacados|Apps recomendadas|Nuevas Apps|Populares|Recomendaciones previas|Instalar|Abrir|Actualizar|Reclamar|Verificada|Más|Menos|Historial de versiones|Ver más versiones|Ocultar historial|Permisos|Valoraciones y reseñas|Escribir reseña|Colecciones relacionadas|Más del desarrollador|Prueba más apps|Ajustes|Apariencia|Icono de la app|Altura de barra|Cristal líquido|Color de acento|Idioma|Ajustes de notificaciones|Buscar actualizaciones|Actualizar Qmart Open Core|Acerca de Qmart Open Core|Continuar con Google|Iniciar con correo|Crear cuenta|Cerrar sesión|Centro de Desarrolladores y Voluntarios|Inicia sesión con Google o correo como desarrollador, voluntario o administrador para publicar o revisar apps.|Importar GitHub Release|Actualizaciones disponibles|Productividad|Multimedia|Social|Lectura|Desarrollo|Sistema|Estilo de vida|Juegos|Categorías',
  'es-419': 'Explorar|Apps|Desarrollador|Yo|Buscar apps, paquetes o repos…|Buscar|Cancelar|Confirmar|Reintentar|Actualizar|Cerrar|Destacados|Apps recomendadas|Apps nuevas|Populares|Recomendaciones previas|Instalar|Abrir|Actualizar|Reclamar|Verificada|Más|Menos|Historial de versiones|Ver más versiones|Ocultar historial|Permisos|Calificaciones y reseñas|Escribir reseña|Colecciones relacionadas|Más del desarrollador|Descubre más apps|Configuración|Apariencia|Ícono de la app|Altura de barra|Cristal líquido|Color de acento|Idioma|Configuración de push|Buscar actualizaciones|Actualizar Qmart Open Core|Acerca de Qmart Open Core|Continuar con Google|Iniciar con correo|Crear cuenta|Cerrar sesión|Centro de Desarrolladores y Voluntarios|Inicia sesión con Google o correo como desarrollador, voluntario o administrador para publicar o revisar apps.|Importar GitHub Release|Actualizaciones disponibles|Productividad|Multimedia|Social|Lectura|Desarrollo|Sistema|Estilo de vida|Juegos|Categorías',
  'pt-PT': 'Explorar|Apps|Programador|Eu|Pesquisar apps, pacotes ou repos…|Pesquisar|Cancelar|Confirmar|Tentar novamente|Atualizar|Fechar|Destaques|Apps a experimentar|Novas Apps|Populares|Escolhas anteriores|Instalar|Abrir|Atualizar|Reivindicar|Verificada|Mais|Menos|Histórico de versões|Ver mais versões|Recolher histórico|Permissões|Classificações|Escrever opinião|Coleções relacionadas|Mais do programador|Experimente mais apps|Definições|Aspeto|Ícone da app|Altura da barra|Vidro líquido|Cor de destaque|Idioma|Definições de push|Procurar atualizações|Atualizar Qmart Open Core|Sobre o Qmart Open Core|Continuar com Google|Iniciar com e-mail|Criar conta|Terminar sessão|Centro de Programadores e Voluntários|Inicie sessão com o Google ou e-mail como programador, voluntário ou administrador para publicar ou rever apps.|Importar GitHub Release|Atualizações disponíveis|Produtividade|Multimédia|Social|Leitura|Desenvolvimento|Sistema|Estilo de vida|Jogos|Categorias',
  'pt-BR': 'Explorar|Apps|Desenvolvedor|Eu|Buscar apps, pacotes ou repos…|Buscar|Cancelar|Confirmar|Tentar novamente|Atualizar|Fechar|Destaques|Apps que valem a pena|Novos Apps|Populares|Destaques anteriores|Instalar|Abrir|Atualizar|Reivindicar|Verificado|Mais|Menos|Histórico de versões|Ver mais versões|Recolher histórico|Permissões|Avaliações|Escrever avaliação|Coleções relacionadas|Mais do desenvolvedor|Experimente mais apps|Configurações|Aparência|Ícone do app|Altura da barra|Vidro líquido|Cor de destaque|Idioma|Configurações de push|Verificar atualizações|Atualizar Qmart Open Core|Sobre o Qmart Open Core|Continuar com Google|Entrar com e-mail|Criar conta|Sair|Central de Desenvolvedores e Voluntários|Entre com o Google ou e-mail como desenvolvedor, voluntário ou administrador para publicar ou revisar apps.|Importar GitHub Release|Atualizações disponíveis|Produtividade|Mídia|Social|Leitura|Desenvolvimento|Sistema|Estilo de vida|Jogos|Categorias',
  'ar': 'استكشاف|التطبيقات|المطوّر|حسابي|ابحث عن التطبيقات أو الحزم…|بحث|إلغاء|تأكيد|إعادة المحاولة|تحديث|إغلاق|مميز|تطبيقات تستحق التجربة|تطبيقات جديدة|الأكثر شعبية|توصيات سابقة|تثبيت|فتح|تحديث|المطالبة بالملكية|موثّق|المزيد|طي|سجل الإصدارات|عرض المزيد من الإصدارات|طي السجل|الأذونات|التقييمات والمراجعات|كتابة مراجعة|مجموعات ذات صلة|المزيد من المطوّر|جرّب تطبيقات مشابهة|الإعدادات|المظهر|أيقونة التطبيق|ارتفاع شريط التبويب|الزجاج السائل|لون التمييز|اللغة|إعدادات الإشعارات|فحص تحديثات التطبيقات|تحديث Qmart Open Core|حول Qmart Open Core|المتابعة باستخدام Google|تسجيل الدخول بالبريد|إنشاء حساب|تسجيل الخروج|مركز المطوّرين والمتطوعين|سجّل الدخول عبر Google أو البريد كمطوّر أو متطوّع مجتمعي أو مسؤول لنشر التطبيقات أو مراجعة قوائم الانتظار.|استيراد GitHub Release|تحديثات متوفرة|الإنتاجية|الوسائط|التواصل|القراءة|التطوير|النظام|أسلوب الحياة|الألعاب|الفئات',
  'id-ID': 'Jelajahi|Aplikasi|Pengembang|Saya|Cari aplikasi, paket, atau repo…|Cari|Batal|Konfirmasi|Coba Lagi|Segarkan|Tutup|Pilihan|Layak Dicoba|Aplikasi Baru|Populer|Pilihan Sebelumnya|Pasang|Buka|Perbarui|Klaim Aplikasi|Terverifikasi|Lainnya|Ringkas|Riwayat Versi|Lihat Versi Lainnya|Tutup Riwayat|Izin|Rating & Ulasan|Tulis Ulasan|Koleksi Terkait|Lainnya dari Pengembang|Coba Aplikasi Lain|Pengaturan|Tampilan|Ikon Aplikasi|Tinggi Bilah Tab|Kaca Cair|Warna Aksen|Bahasa|Pengaturan Push|Cek Pembaruan Aplikasi|Cek Pembaruan Qmart Open Core|Tentang Qmart Open Core|Lanjut dengan Google|Masuk Email|Buat Akun|Keluar|Pusat Pengembang & Relawan|Masuk dengan Google atau email sebagai Pengembang, Relawan Komunitas, atau Admin untuk menerbitkan atau meninjau aplikasi.|Impor GitHub Release|Pembaruan Tersedia|Produktivitas|Media|Sosial|Bacaan|Pengembang|Utilitas|Gaya Hidup|Game|Kategori',
  'vi-VN': 'Khám phá|Ứng dụng|Nhà phát triển|Tôi|Tìm ứng dụng, gói hoặc kho mã…|Tìm|Hủy|Xác nhận|Thử lại|Làm mới|Đóng|Nổi bật|Đáng trải nghiệm|Ứng dụng mới|Phổ biến nhất|Đề xuất trước|Cài đặt|Mở|Cập nhật|Xác nhận sở hữu|Đã xác minh|Thêm|Thu gọn|Lịch sử phiên bản|Xem thêm phiên bản|Thu gọn lịch sử|Quyền hệ thống|Đánh giá & Nhận xét|Viết nhận xét|Bộ sưu tập liên quan|Ứng dụng khác cùng tác giả|Thử thêm ứng dụng|Cài đặt|Giao diện|Biểu tượng ứng dụng|Chiều cao thanh tab|Kính lỏng|Màu nhấn|Ngôn ngữ|Cấu hình thông báo|Kiểm tra cập nhật|Cập nhật Qmart Open Core|Giới thiệu Qmart Open Core|Tiếp tục với Google|Đăng nhập Email|Tạo tài khoản|Đăng xuất|Trung tâm Nhà phát triển & Tình nguyện viên|Đăng nhập bằng Google hoặc email với vai trò Nhà phát triển, Tình nguyện viên hoặc Quản trị để đăng hoặc duyệt ứng dụng.|Nhập GitHub Release|Có bản cập nhật|Hiệu suất|Giải trí|Mạng xã hội|Đọc sách|Lập trình|Hệ thống|Đời sống|Trò chơi|Danh mục',
  'th-TH': 'สำรวจ|แอป|นักพัฒนา|ฉัน|ค้นหาแอป แพ็กเกจ หรือรีโป…|ค้นหา|ยกเลิก|ยืนยัน|ลองใหม่|รีเฟรช|ปิด|แนะนำ|แอปที่น่าลอง|แอปมาใหม่|แอปยอดนิยม|แนะนำก่อนหน้า|ติดตั้ง|เปิด|อัปเดต|ยืนยันเจ้าของ|ยืนยันแล้ว|เพิ่มเติม|ย่อ|ประวัติเวอร์ชัน|ดูเวอร์ชันเพิ่มเติม|ย่อประวัติ|สิทธิ์การใช้งาน|คะแนนและรีวิว|เขียนรีวิว|คอลเลกชันที่เกี่ยวข้อง|แอปอื่นจากนักพัฒนานี้|ลองแอปเพิ่มเติม|การตั้งค่า|รูปลักษณ์|ไอคอนแอป|ความสูงแถบแท็บ|เอฟเฟกต์กระจกเหลว|สีเน้น|ภาษา|ตั้งค่าการแจ้งเตือน|ตรวจสอบอัปเดตแอป|ตรวจสอบอัปเดต Qmart Open Core|เกี่ยวกับ Qmart Open Core|ดำเนินการต่อด้วย Google|เข้าสู่ระบบด้วยอีเมล|สร้างบัญชี|ออกจากระบบ|ศูนย์นักพัฒนาและอาสาสมัคร|เข้าสู่ระบบด้วย Google หรืออีเมลในฐานะนักพัฒนา อาสาสมัครชุมชน หรือผู้ดูแลระบบ เพื่อเผยแพร่หรือตรวจสอบแอป|นำเข้า GitHub Release|มีอัปเดตใหม่|ประสิทธิภาพ|สื่อบันเทิง|โซเชียล|การอ่าน|นักพัฒนา|ระบบ|ไลฟ์สไตล์|เกม|หมวดหมู่',
  'ms-MY': 'Teroka|Aplikasi|Pembangun|Saya|Cari aplikasi, pakej atau repo…|Cari|Batal|Sahkan|Cuba Lagi|Segar Semula|Tutup|Pilihan|Patut Dicuba|Aplikasi Baharu|Popular|Pilihan Lalu|Pasang|Buka|Kemas Kini|Tuntut Aplikasi|Disahkan|Lagi|Kuncupkan|Sejarah Versi|Lihat Lagi Versi|Kuncupkan Sejarah|Kebenaran|Penarafan & Ulasan|Tulis Ulasan|Koleksi Berkaitan|Lagi oleh Pembangun|Cuba Lagi Aplikasi|Tetapan|Penampilan|Ikon Aplikasi|Ketinggian Bar Tab|Kaca Cecair|Warna Aksen|Bahasa|Tetapan Pemberitahuan|Semak Kemas Kini|Semak Kemas Kini Qmart Open Core|Perihal Qmart Open Core|Teruskan dengan Google|Log Masuk E-mel|Cipta Akaun|Log Keluar|Hab Pembangun & Sukarelawan|Log masuk dengan Google atau e-mel sebagai Pembangun, Sukarelawan Komuniti atau Pentadbir untuk menerbit atau menyemak aplikasi.|Import GitHub Release|Kemas Kini Tersedia|Produktiviti|Media|Sosial|Bacaan|Pembangun|Sistem|Gaya Hidup|Permainan|Kategori',
  'fil-PH': 'Tuklasin|Mga App|Developer|Ako|Maghanap ng app, package o repo…|Hanapin|Kanselahin|Kumpirmahin|Subukan Muli|I-refresh|Isara|Tampok|Sulit Subukan|Mga Bagong App|Sikat Ngayon|Nakaraang Tampok|I-install|Buksan|I-update|Angkinin|Beripikado|Higit pa|Itago|Kasaysayan ng Bersyon|Tingnan ang Iba Pang Bersyon|Itago ang Kasaysayan|Mga Pahintulot|Mga Rating at Review|Sumulat ng Review|Kaugnay na Koleksyon|Iba pa ng Developer|Subukan ang Iba|Mga Setting|Hitsura|Icon ng App|Taas ng Tab Bar|Liquid Glass|Kulay ng Accent|Wika|Mga Setting ng Push|Suriin ang Mga Update|I-update ang Qmart Open Core|Tungkol sa Qmart Open Core|Magpatuloy sa Google|Mag-sign in sa Email|Gumawa ng Account|Mag-sign Out|Hub ng Developer at Volunteer|Mag-sign in sa Google o email bilang Developer, Community Volunteer, o Admin upang mag-publish o mag-review ng mga app.|I-import ang GitHub Release|May Mga Update|Produktibidad|Midya|Sosyal|Pagbabasa|Developer|Sistema|Pamumuhay|Mga Laro|Mga Kategorya',
  'sw': 'Gundua|Programu|Msanidi|Mimi|Tafuta programu au vifurushi…|Tafuta|Ghairi|Thibitisha|Jaribu Tena|Onyesha Upya|Funga|Zilizopendekezwa|Programu za Kujaribu|Programu Mpya|Maarufu Sasa|Chaguo za Awali|Sakinisha|Fungua|Sasisha|Dai Umiliki|Imethibitishwa|Zaidi|Kunja|Historia ya Matoleo|Onyesha Matoleo Zaidi|Kunja Historia|Ruhusa|Ukadiriaji na Maoni|Andika Maoni|Mikusanyiko Husika|Zaidi kutoka Msanidi|Jaribu Zaidi|Mipangilio|Mwonekano|Aikoni ya Programu|Urefu wa Mwambaa|Kioo Kioevu|Rangi ya Msisitizo|Lugha|Mipangilio ya Arifa|Kagua Masasisho|Sasisha Qmart Open Core|Kuhusu Qmart Open Core|Endelea na Google|Ingia kwa Barua Pepe|Fungua Akaunti|Toka|Kituo cha Wasanidi na Wajitolea|Ingia kwa Google au barua pepe kama Msanidi, Mjitolea wa Jamii au Msimamizi ili kuchapisha au kukagua programu.|Leta GitHub Release|Masasisho Yapo|Tija|Vyombo vya Habari|Kijamii|Usomaji|Wasanidi|Mfumo|Maisha|Michezo|Kategoria',
  'ru-RU': 'Обзор|Приложения|Разработчик|Профиль|Поиск приложений, пакетов или репо…|Поиск|Отмена|Подтвердить|Повторить|Обновить|Закрыть|Избранное|Стоит попробовать|Новые приложения|Популярные сейчас|Прошлые подборки|Установить|Открыть|Обновить|Заявить права|Подтверждено|Ещё|Свернуть|История версий|Показать ещё версии|Свернуть историю|Разрешения|Оценки и отзывы|Написать отзыв|Связанные подборки|Другие от разработчика|Похожие приложения|Настройки|Оформление|Значок приложения|Высота панели вкладок|Жидкое стекло|Акцентный цвет|Язык|Настройки пуш-уведомлений|Проверить обновления|Обновить Qmart Open Core|О Qmart Open Core|Войти через Google|Вход по e-mail|Создать аккаунт|Выйти|Центр разработчиков и волонтёров|Войдите через Google или e-mail как разработчик, волонтёр или администратор для публикации и модерации приложений.|Импортировать GitHub Release|Доступны обновления|Продуктивность|Мультимедиа|Общение|Чтение|Разработка|Система|Образ жизни|Игры|Категории',
  'pl-PL': 'Odkrywaj|Aplikacje|Deweloper|Profil|Szukaj aplikacji, pakietów lub repo…|Szukaj|Anuluj|Potwierdź|Ponów|Odśwież|Zamknij|Polecane|Warto wypróbować|Nowe aplikacje|Popularne teraz|Wcześniejsze wybory|Zainstaluj|Otwórz|Aktualizuj|Przejmij|Zweryfikowana|Więcej|Zwiń|Historia wersji|Pokaż więcej wersji|Zwiń historię|Uprawnienia|Oceny i opinie|Napisz opinię|Powiązane kolekcje|Więcej od dewelopera|Sprawdź podobne|Ustawienia|Wygląd|Ikona aplikacji|Wysokość paska kart|Płynne szkło|Kolor akcentu|Język|Ustawienia powiadomień|Sprawdź aktualizacje|Zaktualizuj Qmart Open Core|O aplikacji Qmart Open Core|Kontynuuj z Google|Logowanie e-mail|Utwórz konto|Wyloguj|Centrum Deweloperów i Wolontariuszy|Zaloguj się przez Google lub e-mail jako deweloper, wolontariusz lub administrator, aby publikować lub weryfikować aplikacje.|Importuj GitHub Release|Dostępne aktualizacje|Produktywność|Multimedia|Społeczność|Czytanie|Programowanie|System|Styl życia|Gry|Kategorie',
  'tr-TR': 'Keşfet|Uygulamalar|Geliştirici|Ben|Uygulama, paket veya repo ara…|Ara|İptal|Onayla|Tekrar Dene|Yenile|Kapat|Öne Çıkanlar|Denemeye Değer|Yeni Uygulamalar|Popüler|Geçmiş Seçkiler|Yükle|Aç|Güncelle|Sahiplen|Doğrulandı|Daha fazla|Daralt|Sürüm Geçmişi|Daha Fazla Sürüm|Geçmişi Daralt|İzinler|Puanlar ve Yorumlar|Yorum Yaz|İlgili Koleksiyonlar|Geliştiricinin Diğerleri|Benzer Uygulamalar|Ayarlar|Görünüm|Uygulama Simgesi|Sekme Çubuğu Yüksekliği|Sıvı Cam Efekti|Vurgu Rengi|Dil|Bildirim Ayarları|Güncellemeleri Denetle|Qmart Open Core Güncelle|Qmart Open Core Hakkında|Google ile Devam Et|E-posta Girişi|Hesap Oluştur|Çıkış Yap|Geliştirici ve Gönüllü Merkezi|Uygulama yayınlamak veya inceleme kuyruklarını yönetmek için geliştirici, gönüllü veya yönetici olarak giriş yapın.|GitHub Release İçe Aktar|Mevcut Güncellemeler|Üretkenlik|Medya|Sosyal|Okuma|Geliştirme|Sistem|Yaşam|Oyunlar|Kategoriler'
};

const STORE_NAME = 'qmart-i18n';
const PARSED: Map<string, Map<string, string>> = new Map<string, Map<string, string>>();
const JSON_PACKS: Map<string, Record<string, string>> = new Map<string, Record<string, string>>();
let i18nVersion: number = 0;

function ensureParsed(): void {
  if (PARSED.size > 0) {
    return;
  }
  const tags = Object.keys(PACKS);
  for (let i = 0; i < tags.length; i++) {
    const tag = tags[i];
    const parts = PACKS[tag].split('|');
    const dict = new Map<string, string>();
    for (let k = 0; k < KEYS.length; k++) {
      dict.set(KEYS[k], parts[k] ?? KEYS[k]);
    }
    const extRaw = QMART_EXT_PACKS[tag];
    if (extRaw !== undefined) {
      const extParts = extRaw.split('|');
      for (let e = 0; e < QMART_EXT_KEYS.length; e++) {
        dict.set(QMART_EXT_KEYS[e], extParts[e] ?? QMART_EXT_KEYS[e]);
      }
    }
    PARSED.set(tag, dict);
  }
}

export class QmartI18n {
  private static choice: string = 'system';
  private static resolved: string = 'en-US';
  private static appCtx?: common.Context;

  private static normalizeOverride(tag?: string): string {
    const raw = (tag ?? '').trim();
    if (raw.length === 0) {
      return '';
    }
    const low = raw.toLowerCase().replace(/_/g, '-');
    if (low === 'ar' || low.startsWith('ar-')) {
      return 'ar';
    }
    if (PARSED.has(raw)) {
      return raw;
    }
    const tags = Object.keys(PACKS);
    for (let i = 0; i < tags.length; i++) {
      if (tags[i].toLowerCase() === low) {
        return tags[i];
      }
    }
    return '';
  }

  private static loadJsonPack(tag: string, context?: common.Context): Record<string, string> {
    const clean = QmartI18n.normalizeOverride(tag) || 'en-US';
    const hit = JSON_PACKS.get(clean);
    if (hit !== undefined) {
      return hit;
    }
    const ctx = context ?? QmartI18n.appCtx;
    if (!ctx) {
      return {};
    }
    try {
      const bytes = ctx.resourceManager.getRawFileContentSync('locales/' + clean + '.json');
      const text = util.TextDecoder.create('utf-8').decodeToString(bytes);
      const parsed = JSON.parse(text) as Record<string, string>;
      JSON_PACKS.set(clean, parsed);
      return parsed;
    } catch (_) {
      return {};
    }
  }

  private static publishState(): void {
    const legacy = QmartI18n.resolved.startsWith('zh') ? 'zh' : 'en';
    I18n.setLanguage(legacy);
    i18nVersion += 1;
    AppStorage.setOrCreate<string>('appLanguage', legacy);
    AppStorage.setOrCreate<string>('qmartLocaleChoice', QmartI18n.choice);
    AppStorage.setOrCreate<string>('qmartLocale', QmartI18n.resolved);
    AppStorage.setOrCreate<boolean>('qmartRtl', QmartI18n.isRtl(QmartI18n.resolved));
    AppStorage.setOrCreate<number>('qmartI18nVersion', i18nVersion);
  }

  static resolveTag(choice: string): string {
    ensureParsed();
    const explicit = choice && choice !== 'system' ? QmartI18n.normalizeOverride(choice) : '';
    if (explicit.length > 0) {
      return explicit;
    }
    let source = choice && choice !== 'system' ? choice : '';
    if (source.length === 0) {
      try {
        source = String(i18n.System.getSystemLanguage() ?? 'en-US');
      } catch (_) {
        source = 'en-US';
      }
    }
    const norm = source.trim().replace(/_/g, '-').toLowerCase();
    const tags = Object.keys(PACKS);
    for (let i = 0; i < tags.length; i++) {
      if (tags[i].toLowerCase() === norm) {
        return tags[i];
      }
    }
    const base = norm.split('-')[0];
    if (base === 'zh') {
      return /(?:hant|tw|hk|mo)/.test(norm) ? 'zh-Hant' : 'zh-Hans';
    }
    if (base === 'en') {
      return norm.indexOf('gb') >= 0 ? 'en-GB' : 'en-US';
    }
    if (base === 'es') {
      return /(?:419|mx|ar|cl|co|pe|ve|uy|ec|bo|py|do|cr|pa|gt|hn|sv|ni|cu|pr)/.test(norm) ? 'es-419' : 'es-ES';
    }
    if (base === 'pt') {
      return norm.indexOf('br') >= 0 ? 'pt-BR' : 'pt-PT';
    }
    if (base === 'ar') {
      return 'ar';
    }
    if (base === 'sw') {
      return 'sw';
    }
    if (base === 'fil' || base === 'tl') {
      return 'fil-PH';
    }
    if (base === 'in' || base === 'id') {
      return 'id-ID';
    }
    for (let i = 0; i < tags.length; i++) {
      if (tags[i].toLowerCase().split('-')[0] === base) {
        return tags[i];
      }
    }
    return 'en-US';
  }

  static isRtl(locale?: string): boolean {
    const tag = (locale ?? QmartI18n.resolved).toLowerCase().replace(/_/g, '-');
    return tag === 'ar' || tag.startsWith('ar-');
  }

  static languageName(choiceTag?: string): string {
    const raw = choiceTag ?? QmartI18n.choice;
    if (raw === 'system') {
      return QmartI18n.t('system_lang_auto');
    }
    const tag = QmartI18n.normalizeOverride(raw) || raw;
    for (let i = 0; i < QMART_LANGUAGES.length; i++) {
      if (QMART_LANGUAGES[i].tag === tag) {
        return QMART_LANGUAGES[i].name;
      }
    }
    return 'English (US)';
  }

  static currentChoice(): string {
    return QmartI18n.choice;
  }

  static currentLocale(): string {
    return QmartI18n.resolved;
  }

  static async load(context: common.UIAbilityContext): Promise<void> {
    ensureParsed();
    QmartI18n.appCtx = context.getApplicationContext();
    let saved = 'system';
    try {
      const store = await preferences.getPreferences(context, STORE_NAME);
      saved = String(await store.get('localeChoice', 'system'));
    } catch (_) {
      saved = 'system';
    }
    QmartI18n.choice = saved;
    QmartI18n.resolved = QmartI18n.resolveTag(saved);
    QmartI18n.loadJsonPack('en-US', context);
    QmartI18n.loadJsonPack(QmartI18n.resolved, context);
    QmartI18n.publishState();
  }

  static async save(context: common.UIAbilityContext, choiceTag: string): Promise<void> {
    ensureParsed();
    QmartI18n.appCtx = context.getApplicationContext();
    const norm = QmartI18n.normalizeOverride(choiceTag);
    const clean = choiceTag === 'system' || norm.length > 0 ? (choiceTag === 'system' ? 'system' : norm) : 'system';
    const store = await preferences.getPreferences(context, STORE_NAME);
    await store.put('localeChoice', clean);
    await store.flush();
    QmartI18n.choice = clean;
    QmartI18n.resolved = QmartI18n.resolveTag(clean);
    QmartI18n.loadJsonPack('en-US', context);
    QmartI18n.loadJsonPack(QmartI18n.resolved, context);
    // Sync legacy zh/en state BEFORE publishing qmartLocale so mounted listeners never read stale I18n.selected
    QmartI18n.publishState();
    const legacy = QmartI18n.resolved.startsWith('zh') ? 'zh' : 'en';
    await AppLanguagePreferences.save(context, legacy).catch(() => {});
  }

  static refreshOnSystemLanguageChange(): void {
    if (QmartI18n.choice !== 'system') {
      return;
    }
    const next = QmartI18n.resolveTag('system');
    if (next === QmartI18n.resolved) {
      return;
    }
    QmartI18n.resolved = next;
    QmartI18n.loadJsonPack(next);
    QmartI18n.publishState();
  }

  static t(key: string, localeOverride?: string): string {
    ensureParsed();
    const tag = QmartI18n.normalizeOverride(localeOverride) || QmartI18n.resolved;
    const jsonDict = QmartI18n.loadJsonPack(tag);
    const jsonHit = jsonDict[key];
    if (jsonHit !== undefined && jsonHit.length > 0) {
      return jsonHit;
    }
    const dict = PARSED.get(tag) ?? PARSED.get('en-US');
    if (dict) {
      const hit = dict.get(key);
      if (hit !== undefined && hit.length > 0) {
        return hit;
      }
    }
    const enJson = QmartI18n.loadJsonPack('en-US')[key];
    if (enJson !== undefined && enJson.length > 0) {
      return enJson;
    }
    const enHit = PARSED.get('en-US')?.get(key);
    if (enHit !== undefined && enHit.length > 0) {
      return enHit;
    }
    return key;
  }

  static tp(key: string, ...values: string[]): string {
    let out = QmartI18n.t(key);
    for (let i = 0; i < values.length; i++) {
      if (values[i] !== undefined) {
        out = out.split('{' + i.toString() + '}').join(values[i]);
      }
    }
    return out;
  }

  static tpf(key: string, localeOverride: string | undefined, ...values: string[]): string {
    let out = QmartI18n.t(key, localeOverride);
    for (let i = 0; i < values.length; i++) {
      if (values[i] !== undefined) {
        out = out.split('{' + i.toString() + '}').join(values[i]);
      }
    }
    return out;
  }

  static tf(key: string, params: Record<string, string>, localeOverride?: string): string {
    let out = QmartI18n.t(key, localeOverride);
    const pKeys = Object.keys(params);
    for (let i = 0; i < pKeys.length; i++) {
      const k = pKeys[i];
      out = out.split(`{${k}}`).join(params[k]);
    }
    return out;
  }

  static tCategory(cat: string, localeOverride?: string): string {
    if (cat === '精选') {
      return QmartI18n.t('featured', localeOverride);
    }
    const key = `cat_${cat}`;
    const val = QmartI18n.t(key, localeOverride);
    return val === key ? cat : val;
  }
}
