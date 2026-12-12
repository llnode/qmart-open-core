"""Full 24-language editorial localization for the DSH Go Explore card & story:
- Card 17 (`dsh-go`): DSH Go — Official open-source pocket AI workspace & multi-host remote controller
  by ccch1mneyyy (ccch1mneyyy/dsh-Go, AGPL-3.0, latest official HarmonyOS v1.7.0 release).

Covers all 24 locale tags supported by Qmart (`QmartI18n.ets` & `i18n_explore.SUPPORTED_LOCALES`):
zh-Hans, zh-Hant, en-US, en-GB, fr-FR, de-DE, ja-JP, ko-KR, it-IT, nl-NL,
es-ES, es-419, pt-PT, pt-BR, ar, id-ID, vi-VN, th-TH, ms-MY, fil-PH, sw,
ru-RU, pl-PL, tr-TR.
"""
from __future__ import annotations

from .i18n_flagship_stories import LocalizedCardMeta, LocalizedStoryBundle

DSH_GO_STORY_CARD_ID = 17
DSH_GO_SLUG = "dsh-go"


# ==============================================================================
# DSH GO (`dsh-go`, Card 17) — Card Metadata (24 Locales)
# ==============================================================================

DSH_GO_CARD_I18N: dict[str, LocalizedCardMeta] = {
    "zh-Hans": LocalizedCardMeta(
        eyebrow="重磅上架 · 效率神器",
        title="DSH Go：把本机 Linux 与多主机 AI 工作台装进口袋",
        subtitle="原作者 ccch1mneyyy 官方鸿蒙版 v1.7.0 上线：内置本地 Ubuntu 环境、SSH 遥控多台电脑、实时插话纠偏与加密分享回放。",
        editorial_lead="以前想在手机或平板上让 AI 真正动手写代码、跑脚本、生成报表，总绕不开简陋的网页对话或繁琐的终端折腾。如今原作者 ccch1mneyyy 打造的开源项目 DSH Go 携官方鸿蒙版 v1.7.0 正式登陆 Qmart，把本机 Linux 沙盒与多主机远程工作台一并装进了随身设备。",
    ),
    "zh-Hant": LocalizedCardMeta(
        eyebrow="重磅上架 · 效率神器",
        title="DSH Go：把本機 Linux 與多主機 AI 工作台裝進口袋",
        subtitle="原作者 ccch1mneyyy 官方鴻蒙版 v1.7.0 上線：內建本地 Ubuntu 環境、SSH 遙控多台電腦、即時插話糾偏與加密分享回放。",
        editorial_lead="以前想在手機或平板上讓 AI 真正動手寫程式、跑腳本、產生報表，總繞不開簡陋的網頁對話或繁瑣的終端折騰。如今原作者 ccch1mneyyy 打造的開源專案 DSH Go 攜官方鴻蒙版 v1.7.0 正式登陸 Qmart，把本機 Linux 沙盒與多主機遠端工作台一併裝進了隨身裝置。",
    ),
    "en-US": LocalizedCardMeta(
        eyebrow="FEATURED RELEASE · AI WORKSPACE",
        title="DSH Go: Put a Local Linux Agent and Multi-Host AI Workspace in Your Pocket",
        subtitle="Official HarmonyOS v1.7.0 from upstream author ccch1mneyyy: built-in Ubuntu sandbox, SSH remote host switching, mid-stream steering, and encrypted replay sharing.",
        editorial_lead="Running a real AI coding and file-processing agent on a phone or tablet used to mean settling for bare web chats or wrestling with mobile terminal hacks. Upstream open-source client DSH Go arrives on Qmart with its official HarmonyOS v1.7.0 package, uniting an on-device Linux sandbox and multi-host SSH control in one crisp interface.",
    ),
    "en-GB": LocalizedCardMeta(
        eyebrow="FEATURED RELEASE · AI WORKSPACE",
        title="DSH Go: A Local Linux Agent and Multi-Host AI Workspace in Your Pocket",
        subtitle="Official HarmonyOS v1.7.0 from original author ccch1mneyyy: built-in Ubuntu runtime, multi-host SSH control, live mid-run steering, and encrypted session replay.",
        editorial_lead="Turning a phone or tablet into a genuine AI engineering workstation used to mean fragile web wrappers or endless terminal setup. Upstream open-source project DSH Go arrives on Qmart in its official HarmonyOS v1.7.0 build, uniting a local Linux sandbox with seamless remote workstation control.",
    ),
    "ja-JP": LocalizedCardMeta(
        eyebrow="注目リリース · AI ワークスペース",
        title="DSH Go：ローカル Linux とマルチホスト AI 作業環境をポケットに",
        subtitle="原作者 ccch1mneyyy 公式 HarmonyOS 版 v1.7.0 登場：内蔵 Ubuntu 環境、SSH リモート切替、生成中の割り込み指示、暗号化共有リプレイを搭載。",
        editorial_lead="スマホやタブレットから AI にコード修正やスクリプト実行まで任せようとすると、これまでは簡素な Web チャットか煩雑な端末設定が壁になっていました。原作者 ccch1mneyyy によるオープンソース版 DSH Go の公式 HarmonyOS v1.7.0 が Qmart に登場し、ローカル環境とリモート操作を一つの洗練された空間に統合します。",
    ),
    "ko-KR": LocalizedCardMeta(
        eyebrow="주요 출시 · AI 워크스페이스",
        title="DSH Go: 로컬 Linux 에이전트와 멀티 호스트 AI 작업실을 주머니 속에",
        subtitle="원작자 ccch1mneyyy 공식 HarmonyOS v1.7.0 출시: 내장 Ubuntu 샌드박스, SSH 원격 호스트 전환, 생성 중 실시간 개입, 종단간 암호화 공유 지원.",
        editorial_lead="스마트폰이나 태블릿에서 AI에게 직접 코드 수정과 스크립트 실행까지 맡기려면 그동안 불편한 웹 채팅이나 복잡한 터미널 설정을 감수해야 했습니다. 원작자 ccch1mneyyy의 오픈소스 DSH Go 공식 HarmonyOS v1.7.0이 Qmart에 정식 입점해 로컬 Linux 실행과 원격 PC 제어를 매끄럽게 하나로 묶어줍니다.",
    ),
    "fr-FR": LocalizedCardMeta(
        eyebrow="NOUVEAUTÉ · ESPACE AI",
        title="DSH Go : un agent Linux local et un poste AI multi-hôtes dans votre poche",
        subtitle="Version officielle HarmonyOS v1.7.0 de ccch1mneyyy : sandbox Ubuntu intégrée, pilotage SSH multi-machines, réorientation en direct et partage chiffré.",
        editorial_lead="Laisser un agent AI écrire du code, lancer des scripts et livrer des fichiers depuis un téléphone imposait jusqu'ici des bricolages pénibles. Le projet open source officiel DSH Go de ccch1mneyyy arrive sur Qmart en version HarmonyOS v1.7.0, réunissant bac à sable Linux embarqué et contrôle SSH distant dans une interface fluide.",
    ),
    "de-DE": LocalizedCardMeta(
        eyebrow="NEUHEIT · AI-ARBEITSPLATZ",
        title="DSH Go: Lokale Linux-Umgebung und Multi-Host-AI-Steuerung im Taschenformat",
        subtitle="Offizielle HarmonyOS-Version v1.7.0 von ccch1mneyyy: integrierte Ubuntu-Sandbox, SSH-Host-Wechsel, Live-Eingriffe im Stream und verschlüsselte Freigaben.",
        editorial_lead="Wer unterwegs per Smartphone oder Tablet einen echten AI-Agenten Code bearbeiten und Skripte ausführen lassen wollte, scheiterte bisher oft an simplen Web-Chats oder Terminal-Umwegen. Mit DSH Go v1.7.0 landet nun die offizielle HarmonyOS-Ausgabe des Originals von ccch1mneyyy auf Qmart.",
    ),
    "es-ES": LocalizedCardMeta(
        eyebrow="ESTRENO · ESPACIO AI",
        title="DSH Go: lleva un entorno Linux local y tu mesa AI multihost en el bolsillo",
        subtitle="Versión oficial HarmonyOS v1.7.0 de ccch1mneyyy: Ubuntu integrado sin root, control remoto por SSH, correcciones en tiempo real y enlaces cifrados.",
        editorial_lead="Pedirle a un agente de IA desde el móvil o la tablet que edite código, ejecute scripts y entregue archivos solía exigir chats web limitados o configuraciones tediosas. La versión oficial HarmonyOS v1.7.0 del proyecto original DSH Go de ccch1mneyyy llega a Qmart para unir ejecución local y control remoto sin fricción.",
    ),
    "es-419": LocalizedCardMeta(
        eyebrow="LANZAMIENTO · ESPACIO AI",
        title="DSH Go: un agente Linux local y control AI multiequipo en tu bolsillo",
        subtitle="Edición oficial HarmonyOS v1.7.0 de ccch1mneyyy: entorno Ubuntu integrado, cambio de servidores por SSH, intervención en vivo y enlaces cifrados.",
        editorial_lead="Usar un agente de IA desde el teléfono o la tablet para programar, correr scripts y generar archivos ya no requiere lidiar con terminales improvisadas. El proyecto original de código abierto DSH Go llega a Qmart con su paquete oficial HarmonyOS v1.7.0.",
    ),
    "pt-PT": LocalizedCardMeta(
        eyebrow="DESTAQUE · ESPAÇO AI",
        title="DSH Go: um agente Linux local e controlo AI multihost no seu bolso",
        subtitle="Edição oficial HarmonyOS v1.7.0 de ccch1mneyyy: ambiente Ubuntu integrado, comutação SSH entre máquinas, intervenção em tempo real e partilha encriptada.",
        editorial_lead="Executar um agente de IA capaz de editar código e correr scripts a partir do telemóvel obrigava quase sempre a soluções improvisadas. A versão oficial HarmonyOS v1.7.0 do projeto original DSH Go chega à Qmart com sandbox Linux local e controlo remoto multi-anfitrião.",
    ),
    "pt-BR": LocalizedCardMeta(
        eyebrow="DESTAQUE · ESPAÇO AI",
        title="DSH Go: leve um agente Linux local e controle AI multi-host no bolso",
        subtitle="Versão oficial HarmonyOS v1.7.0 do autor ccch1mneyyy: Ubuntu integrado, controle remoto via SSH, intervenção durante a geração e links criptografados.",
        editorial_lead="Rodar um agente de IA de verdade no celular ou tablet para editar código e gerar arquivos antes exigia gambiarras no terminal. Agora o projeto oficial de código aberto DSH Go chega à Qmart na versão HarmonyOS v1.7.0 unindo sandbox Linux local e controle remoto de PCs e servidores.",
    ),
    "it-IT": LocalizedCardMeta(
        eyebrow="NOVITÀ · SPAZIO AI",
        title="DSH Go: ambiente Linux locale e console AI multi-host sempre in tasca",
        subtitle="Build ufficiale HarmonyOS v1.7.0 di ccch1mneyyy: Ubuntu integrato senza root, cambio host SSH, intervento in diretta e condivisione cifrata.",
        editorial_lead="Far scrivere codice, eseguire script e generare file a un agente AI da smartphone o tablet finora significava accontentarsi di chat web ridotte. Ora il progetto open source originale DSH Go di ccch1mneyyy approda su Qmart con la versione ufficiale HarmonyOS v1.7.0.",
    ),
    "nl-NL": LocalizedCardMeta(
        eyebrow="UITGELICHT · AI-WERKPLEK",
        title="DSH Go: een lokale Linux-agent en multi-host AI-werkplek in je broekzak",
        subtitle="Officiële HarmonyOS v1.7.0 van maker ccch1mneyyy: ingebouwde Ubuntu-omgeving, SSH-hostwissel, direct bijsturen tijdens genereren en versleuteld delen.",
        editorial_lead="Een echte AI-agent code laten aanpassen en scripts laten draaien op telefoon of tablet vroeg vroeger om omslachtig terminalwerk. Het officiële open-sourceproject DSH Go van ccch1mneyyy is nu op Qmart beschikbaar als HarmonyOS v1.7.0.",
    ),
    "ru-RU": LocalizedCardMeta(
        eyebrow="ПРЕМЬЕРА · AI-РАБОЧАЯ СРЕДА",
        title="DSH Go: локальный Linux-агент и мультихост-управление AI в кармане",
        subtitle="Официальная сборка HarmonyOS v1.7.0 от автора ccch1mneyyy: встроенная среда Ubuntu, переключение SSH-хостов, вмешательство в реальном времени и шифрованный обмен.",
        editorial_lead="Запускать полноценного AI-агента с кодом, скриптами и файлами со смартфона раньше приходилось через урезанные веб-чаты или сложную настройку терминала. Оригинальный открытый клиент DSH Go от ccch1mneyyy теперь доступен в Qmart в официальной сборке HarmonyOS v1.7.0.",
    ),
    "pl-PL": LocalizedCardMeta(
        eyebrow="PREMIERA · PRZESTRZEŃ AI",
        title="DSH Go: lokalny agent Linux i zdalne zarządzanie hostami AI w kieszeni",
        subtitle="Oficjalne wydanie HarmonyOS v1.7.0 od autora ccch1mneyyy: wbudowane Ubuntu, przełączanie hostów SSH, sterowanie w trakcie generowania i szyfrowane udostępnianie.",
        editorial_lead="Uruchamianie prawdziwego agenta AI do kodu i plików na telefonie dotąd oznaczało prowizoryczne czaty webowe lub ręczną konfigurację terminala. Oryginalny open-source'owy DSH Go od ccch1mneyyy trafia do Qmart w oficjalnej wersji HarmonyOS v1.7.0.",
    ),
    "tr-TR": LocalizedCardMeta(
        eyebrow="ÖNE ÇIKAN · YAPAY ZEKA ALANI",
        title="DSH Go: Yerel Linux Ajanı ve Çoklu Sunucu Yapay Zeka Konsolu Cebinizde",
        subtitle="Asıl geliştirici ccch1mneyyy'den resmi HarmonyOS v1.7.0: dahili Ubuntu ortamı, SSH ile çoklu cihaz geçişi, üretim sırasında müdahale ve şifreli paylaşım.",
        editorial_lead="Telefondan veya tabletten bir yapay zeka ajanına gerçekten kod düzenletip dosya ürettirmek eskiden zahmetli terminal kurulumları gerektirirdi. Asıl açık kaynak proje DSH Go, resmi HarmonyOS v1.7.0 paketiyle artık Qmart'ta.",
    ),
    "ar": LocalizedCardMeta(
        eyebrow="إصدار مميز · مساحة عمل ذكية",
        title="DSH Go: بيئة لينكس محلية ومحطة تحكم ذكية لعدة أجهزة في جيبك",
        subtitle="الإصدار الرسمي لنظام HarmonyOS v1.7.0 من المطور الأصلي ccch1mneyyy: بيئة Ubuntu مدمجة، تحكم عبر SSH، توجيه فوري أثناء التوليد ومشاركة مشفرة.",
        editorial_lead="تشغيل وكيل ذكاء اصطناعي حقيقي لكتابة الشيفرة وتنفيذ السكربتات من الهاتف أو الجهاز اللوحي كان يتطلب سابقاً حلولاً معقدة. الآن يصل المشروع الأصلي مفتوح المصدر DSH Go من ccch1mneyyy إلى Qmart بإصدار HarmonyOS v1.7.0 الرسمي ليجمع البيئة المحلية والتحكم عن بُعد بسلاسة.",
    ),
    "id-ID": LocalizedCardMeta(
        eyebrow="RILIS UNGGULAN · RUANG KERJA AI",
        title="DSH Go: Bawa Agen Linux Lokal & Kendali AI Multi-Host di Saku Anda",
        subtitle="Rilis resmi HarmonyOS v1.7.0 dari penulis asli ccch1mneyyy: Ubuntu bawaan tanpa root, kendali jarak jauh SSH, intervensi langsung, dan tautan berbagi terenkripsi.",
        editorial_lead="Menjalankan agen AI sungguhan untuk mengedit kode dan membuat file dari ponsel dulu berarti repot dengan terminal rumit atau obrolan web terbatas. Kini proyek sumber terbuka asli DSH Go karya ccch1mneyyy hadir di Qmart dengan paket resmi HarmonyOS v1.7.0.",
    ),
    "vi-VN": LocalizedCardMeta(
        eyebrow="RA MẮT NỔI BẬT · KHÔNG GIAN AI",
        title="DSH Go: Mang môi trường Linux cục bộ và bàn làm việc AI đa máy vào túi",
        subtitle="Bản HarmonyOS v1.7.0 chính chủ từ tác giả ccch1mneyyy: tích hợp Ubuntu không cần root, chuyển máy qua SSH, ngắt chỉnh trực tiếp và chia sẻ mã hóa.",
        editorial_lead="Để một AI agent thực sự sửa mã nguồn, chạy script và xuất tệp ngay trên điện thoại trước đây luôn đầy rào cản. Giờ đây dự án mã nguồn mở chính chủ DSH Go của ccch1mneyyy đã lên kệ Qmart với bản HarmonyOS v1.7.0 hoàn chỉnh.",
    ),
    "th-TH": LocalizedCardMeta(
        eyebrow="เปิดตัวแนะนำ · พื้นที่งาน AI",
        title="DSH Go: พกสภาพแวดล้อม Linux ในเครื่องและศูนย์ควบคุม AI หลายโฮสต์ไว้ในกระเป๋า",
        subtitle="เวอร์ชันทางการ HarmonyOS v1.7.0 จากผู้พัฒนาต้นฉบับ ccch1mneyyy: Ubuntu ในตัว, สลับเครื่องผ่าน SSH, แทรกคำสั่งระหว่างทำงาน และลิงก์แชร์เข้ารหัส",
        editorial_lead="การให้ AI ช่วยแก้โค้ด รันสคริปต์ และส่งออกไฟล์จากมือถือหรือแท็บเล็ตเคยเป็นเรื่องยุ่งยาก วันนี้แอปโอเพนซอร์สต้นฉบับ DSH Go จาก ccch1mneyyy พร้อมแพ็กเกจ HarmonyOS v1.7.0 ทางการมาถึง Qmart แล้ว",
    ),
    "ms-MY": LocalizedCardMeta(
        eyebrow="KELUARAN PILIHAN · RUANG KERJA AI",
        title="DSH Go: Bawa Ejen Linux Tempatan & Kawalan AI Pelbagai Hos di Dalam Poket",
        subtitle="Versi rasmi HarmonyOS v1.7.0 oleh pencipta asal ccch1mneyyy: persekitaran Ubuntu terbina, pertukaran hos SSH, campur tangan masa nyata dan perkongsian disulitkan.",
        editorial_lead="Menjalankan ejen AI sebenar untuk menyunting kod dan menjana fail daripada telefon sebelum ini menuntut tetapan terminal yang rumit. Kini projek sumber terbuka asal DSH Go daripada ccch1mneyyy tiba di Qmart dengan pakej rasmi HarmonyOS v1.7.0.",
    ),
    "fil-PH": LocalizedCardMeta(
        eyebrow="TAMPOK NA RELEASE · AI WORKSPACE",
        title="DSH Go: Lokal na Linux Agent at Multi-Host AI Workspace sa Iyong Bulsa",
        subtitle="Opisyal na HarmonyOS v1.7.0 mula sa orihinal na may-akda na si ccch1mneyyy: built-in na Ubuntu, SSH host switching, live mid-run steering, at naka-encrypt na pagbabahagi.",
        editorial_lead="Dati, mahirap magpatakbo ng totoong AI coding at file agent sa telepono nang hindi nakikipagbuno sa masalimuot na terminal. Dumating na sa Qmart ang opisyal na HarmonyOS v1.7.0 ng open-source na DSH Go ni ccch1mneyyy.",
    ),
    "sw": LocalizedCardMeta(
        eyebrow="TOLEO MAALUM · NAFASI YA AI",
        title="DSH Go: Beba Mazingira ya Linux na Kituo cha AI cha Kompyuta Nyingi Mfukoni",
        subtitle="Toleo rasmi la HarmonyOS v1.7.0 kutoka kwa mwandishi asili ccch1mneyyy: Ubuntu iliyojengwa ndani, udhibiti wa SSH, kuelekeza moja kwa moja na kushiriki kwa usimbaji fiche.",
        editorial_lead="Kuendesha wakala halisi wa AI wa kuandika msimbo na kutoa faili kwenye simu kulihitaji usanidi mgumu wa terminal. Sasa mradi asili wa chanzo huria DSH Go wa ccch1mneyyy unawasili Qmart ukiwa na kifurushi rasmi cha HarmonyOS v1.7.0.",
    ),
}


# ==============================================================================
# DSH GO (`dsh-go`, Card 17) — Full Rich Editorial Story (All 24 Locales)
# ==============================================================================

DSH_GO_STORY_I18N: dict[str, LocalizedStoryBundle] = {
    "zh-Hans": LocalizedStoryBundle(
        paragraphs=(
            "由原作者 ccch1mneyyy 基于 AGPL-3.0 协议开源打造（社区独立开源客户端，与官方无隶属关系），DSH Go 把你的鸿蒙手机或平板变成一座随身 AI 工程工作台。它内置免 Root 的本地 Linux 沙盒（Ubuntu、Node.js 与 DSH 引擎），无需外接电脑就能在口袋里运行 Python 脚本、生成表格报表并直接查阅产出文件。",
            "当重度代码库留在桌面工作站或云服务器时，一键主机切换面板即可通过 SSH 或 ds-harness-remote 直连家里的电脑、Mac 或 Linux 主机。你可以实时跟踪代码差异、在生成中途插话纠偏或排队追加指令、将冗长的工具日志折叠为清晰摘要、内联预览 HTML/SVG/音视频与 ZIP 交付物，并支持鸿蒙后台与锁屏语音通话保活。",
            "细节打磨贯穿每一处场景：平板端自动展开自适应双栏侧边工作区，一键在原生客户端与官方 Web 界面之间切换；Phone Control 将参数化技能脚本回放与三级确认保护结合，守住敏感操作边界。会话结束后还可导出精美长图卡片、逐步执行回放或可随时撤销的端到端加密分享链接，并搭配自定义液态玻璃主题与像素鲸鱼伙伴 Deepy。",
        ),
        features=(
            ("内置本机 Ubuntu 沙盒 + 多主机 SSH", "免 Root 在本机运行 DSH 引擎，或一键切换连接桌面 PC、Mac 与远程服务器查看终端进度与实时代码差异。"),
            ("实时插话纠偏与丰富文件内联预览", "生成过程中随时打断或排队补充指令，自动折叠工具调用步骤，原地切换消息版本并直接预览 HTML/SVG/ZIP/媒体文件。"),
            ("Phone Control 与三级安全确认护栏", "支持自动化执行与参数化技能回放，自由选择每次询问、任务级确认或始终允许，并对敏感操作提供严格保护。"),
            ("平板双栏布局、原生/Web 切换与加密分享", "大屏自适应双栏、鸿蒙后台语音保活、一键切换原生与 Web 视图、可撤销端到端加密链接及自定义主题工坊。"),
        ),
        wide_caption="DSH Go 官方 v1.7.0 平板自适应双栏与横屏工作台",
        duo_caption="鸿蒙手机端本地 Linux 任务执行与多主机 SSH 快捷切换",
        whisper="源自原作者 ccch1mneyyy 的 AGPL-3.0 开源作品——把完整工作站的掌控力装进口袋。",
    ),
    "zh-Hant": LocalizedStoryBundle(
        paragraphs=(
            "由原作者 ccch1mneyyy 基於 AGPL-3.0 協議開源打造（社群獨立開源用戶端，與官方無隸屬關係），DSH Go 把你的鴻蒙手機或平板變成一座隨身 AI 工程工作台。它內建免 Root 的本地 Linux 沙盒（Ubuntu、Node.js 與 DSH 引擎），無需外接電腦就能在口袋裡執行 Python 腳本、產生表格報表並直接檢視產出檔案。",
            "當重度程式碼庫留在桌面工作站或雲端伺服器時，一鍵主機切換面板即可透過 SSH 或 ds-harness-remote 直連家裡的電腦、Mac 或 Linux 主機。你可以即時追蹤程式碼差異、在產生中途插話糾偏或排隊追加指令、將冗長的工具日誌摺疊為清晰摘要、內聯預覽 HTML/SVG/影音與 ZIP 交付物，並支援鴻蒙背景與鎖屏語音通話保活。",
            "細節打磨貫穿每一處場景：平板端自動展開自適應雙欄側邊工作區，一鍵在原生用戶端與官方 Web 介面之間切換；Phone Control 將參數化技能腳本回放與三級確認保護結合，守住敏感操作邊界。會話結束後還可匯出精美長圖卡片、逐步執行回放或可隨時撤銷的端對端加密分享連結，並搭配自訂液態玻璃主題與像素鯨魚夥伴 Deepy。",
        ),
        features=(
            ("內建本機 Ubuntu 沙盒 + 多主機 SSH", "免 Root 在本機執行 DSH 引擎，或一鍵切換連線桌面 PC、Mac 與遠端伺服器檢視終端進度與即時程式碼差異。"),
            ("即時插話糾偏與豐富檔案內聯預覽", "產生過程中隨時打斷或排隊補充指令，自動摺疊工具呼叫步驟，原地切換訊息版本並直接預覽 HTML/SVG/ZIP/媒體檔案。"),
            ("Phone Control 與三級安全確認護欄", "支援自動化執行與參數化技能回放，自由選擇每次詢問、任務級確認或始終允許，並對敏感操作提供嚴格保護。"),
            ("平板雙欄佈局、原生/Web 切換與加密分享", "大螢幕自適應雙欄、鴻蒙背景語音保活、一鍵切換原生與 Web 檢視、可撤銷端對端加密連結及自訂主題工坊。"),
        ),
        wide_caption="DSH Go 官方 v1.7.0 平板自適應雙欄與橫屏工作台",
        duo_caption="鴻蒙手機端本地 Linux 任務執行與多主機 SSH 快捷切換",
        whisper="源自原作者 ccch1mneyyy 的 AGPL-3.0 開源作品——把完整工作站的掌控力裝進口袋。",
    ),
    "en-US": LocalizedStoryBundle(
        paragraphs=(
            "Built by upstream author ccch1mneyyy under AGPL-3.0 (an independent community open-source client), DSH Go turns your HarmonyOS phone or tablet into a capable AI Agent Harness workspace. It ships a self-contained local Linux runtime—Ubuntu, Node.js, and the DSH engine—with zero root required, so generating spreadsheets, running Python scripts, and inspecting output files works right inside your pocket.",
            "When heavier projects live on your desk or in the cloud, a single host-switcher sheet connects over SSH or ds-harness-remote to your home PC, studio Mac, or Linux server. You can follow live code diffs, interrupt or queue follow-up instructions mid-generation without waiting for long runs to stop, collapse multi-step tool logs into crisp summaries, preview HTML, SVG, audio, video, or ZIP deliverables inline, and keep real-time voice calls running in the background or on the lock screen.",
            "Every layer shows thoughtful polish: tablets unlock an adaptive dual-pane sidebar layout, one tap flips between the native client and the official Web interface, and Phone Control adds parameterized skill replay guarded by a three-tier confirmation sheet that protects sensitive actions. Wrap up a session by exporting stylized long share cards, step-by-step execution replays, or revocable end-to-end encrypted links—and customize the space with glass themes and the Deepy pixel whale companion.",
        ),
        features=(
            ("Local Ubuntu Sandbox + Multi-Host SSH", "Run DSH locally without root, or switch in one tap to your desktop PC, Mac, or remote server to review terminal work and live code diffs."),
            ("Mid-Stream Steering & Rich File Delivery", "Interrupt or queue messages while the agent is still running, fold tool calls cleanly, switch message versions in place, and preview HTML/SVG/ZIP/media directly."),
            ("Phone Control with 3-Tier Safety Confirmation", "Automate device tasks and replay parameterized skill scripts while choosing Ask Every Time, Task-Level, or Always Allow—with sensitive actions protected."),
            ("Adaptive Tablet Layout, Native/Web Toggle & Encrypted Share", "Dual-pane tablet view, background HarmonyOS voice calls, one-tap native/Web switching, revocable E2EE share links, Custom Theme Studio, and pixel whale companion."),
        ),
        wide_caption="DSH Go adaptive dual-pane tablet & landscape phone workspace from official v1.7.0",
        duo_caption="On-device Linux task execution & multi-host SSH switcher on HarmonyOS phones",
        whisper="Open-source AGPL-3.0 directly from upstream ccch1mneyyy — pocket-sized agency without leaving your workstation behind.",
    ),
    "en-GB": LocalizedStoryBundle(
        paragraphs=(
            "Created by original upstream author ccch1mneyyy under AGPL-3.0 (an independent community open-source client), DSH Go brings a full AI Agent Harness workspace to HarmonyOS phones and tablets. Its built-in local Linux environment—Ubuntu, Node.js, and the DSH engine—requires no root access, letting you run scripts and produce spreadsheets or charts directly on the device.",
            "Whenever work sits on a desktop or server, the host switcher connects via SSH or ds-harness-remote to your PC, Mac, or Linux box. You can inspect live diffs, steer or queue prompts mid-generation instead of waiting for long loops to finish, fold noisy tool calls into tidy summaries, preview HTML, SVG, media, or ZIP files inline, and continue background or lock-screen voice calls on HarmonyOS.",
            "Attention to detail carries across every workflow: tablets open a responsive dual-pane sidebar, one tap switches between the native client and the official Web view, and Phone Control pairs skill-script replay with three-tier confirmation to safeguard sensitive actions. Export polished share cards, step-by-step replays, or revocable end-to-end encrypted links, all framed in custom glass themes alongside the Deepy pixel whale.",
        ),
        features=(
            ("Built-In Ubuntu Runtime & Multi-Host SSH", "Execute tasks locally with zero root or jump seamlessly to your PC, Mac, or server to track remote coding diffs."),
            ("Live Mid-Run Steering & Inline Previews", "Redirect or queue instructions mid-stream, collapse tool steps automatically, switch message versions in place, and inspect HTML/SVG/ZIP/media outputs."),
            ("Phone Control & Three-Tier Safety Guardrails", "Record and replay parameterised skill scripts with per-step, per-task, or always-allow confirmation and strict protection for sensitive actions."),
            ("Tablet Dual-Pane, Native/Web Toggle & E2EE Sharing", "Responsive tablet sidebar, HarmonyOS background voice calls, instant native-to-Web toggle, revocable encrypted share links, and Custom Theme Studio."),
        ),
        wide_caption="DSH Go responsive dual-pane tablet and landscape phone workspace in official v1.7.0",
        duo_caption="Local Ubuntu execution paired with instant multi-host SSH switching on mobile",
        whisper="AGPL-3.0 open source straight from ccch1mneyyy — serious workstation reach right inside your pocket.",
    ),
    "ja-JP": LocalizedStoryBundle(
        paragraphs=(
            "原作者 ccch1mneyyy によって AGPL-3.0 で公開されている DSH Go（独立コミュニティによるオープンソースクライアント）は、HarmonyOS スマホ・タブレットを本格的な AI Agent Harness 作業台へ変えます。ルート権限不要で Ubuntu・Node.js・DSH エンジンをローカル内蔵しているため、表計算やグラフ出力、スクリプト実行まで端末単体で完結します。",
            "重い開発作業がデスクトップやサーバー側にあるときは、ホスト切替シートから SSH または ds-harness-remote で自宅 PC・スタジオ Mac・リモートサーバーへ瞬時に接続。生成中でも待たずに割り込み指示やメッセージ予約ができ、複数ステップのツール呼び出しも自動で要約表示。HTML・SVG・音声・動画・ZIP のインラインプレビューや、HarmonyOS でのバックグラウンド／ロック画面音声通話にも対応します。",
            "細部の完成度も抜群です。タブレットでは左右 2 ペインの適応レイアウトが開き、ネイティブ画面と公式 Web 画面もワンタップで切替可能。端末操作機能ではスキル記録・再生に加えて 3 段階の確認ガードが機密操作を守ります。さらに暗号化共有リンク・実行リプレイ・長尺共有カード・カスタムテーマスタジオ、そしてピクセルクジラの Deepy も楽しめます。",
        ),
        features=(
            ("ローカル Ubuntu 内蔵＋マルチホスト SSH 遠隔操作", "Root 不要でローカル実行でき、PC・Mac・サーバーへワンタップ切替してコード差分やコマンドをリアルタイム追跡。"),
            ("生成中の割り込み指示＆豊富なファイルプレビュー", "ストリーミング中でも即座に軌道修正・キュー追加が可能。ツール履歴の折りたたみと HTML/SVG/ZIP/メディア直接再生に対応。"),
            ("端末自動化と 3 段階セーフティ確認", "パラメータ付きスキルスクリプトの再生に加え、毎回確認・タスク単位・常時許可の 3 段階制御で重要操作を保護。"),
            ("タブレット 2 ペイン、ネイティブ/Web 切替＆暗号化共有", "大画面サイドバー、HarmonyOS バックグラウンド音声通話、取消可能な E2EE 共有リンク、テーマスタジオを搭載。"),
        ),
        wide_caption="公式 v1.7.0 のタブレット 2 ペイン＆横画面レイアウト：会話一覧と成果物を快適に同時表示",
        duo_caption="ローカル Ubuntu 実行と複数ホスト SSH 切替・コード差分確認をスマホ 1 台で完結",
        whisper="原作者 ccch1mneyyy の AGPL-3.0 公式版——手元のポケットから本格的な開発・作業環境へ直結します。",
    ),
    "ko-KR": LocalizedStoryBundle(
        paragraphs=(
            "원작자 ccch1mneyyy가 AGPL-3.0으로 공개한 오픈소스 클라이언트 DSH Go(독립 커뮤니티 오픈소스 프로젝트)는 HarmonyOS 폰과 태블릿을 본격적인 AI Agent Harness 워크스페이스로 바꿔줍니다. 루팅 없이 내장된 로컬 Ubuntu·Node.js·DSH 엔진 덕분에 스프레드시트 생성과 스크립트 실행을 기기에서 바로 처리할 수 있습니다.",
            "더 큰 코드베이스가 데스크톱이나 서버에 있다면 호스트 전환 시트에서 SSH 또는 ds-harness-remote로 집 PC, 작업실 Mac, 리눅스 서버에 바로 연결할 수 있습니다. 답변 생성 도중에도 기다리지 않고 즉시 개입하거나 다음 지시를 대기열에 넣을 수 있으며, 다단계 도구 호출 요약 접기, HTML·SVG·오디오·비디오·ZIP 인라인 미리보기, HarmonyOS 백그라운드·잠금화면 음성 통화까지 지원합니다.",
            "태블릿 가로 모드에서는 2단 사이드바 레이아웃이 자동으로 펼쳐지고, 네이티브 UI와 공식 Web UI를 탭 한 번으로 오갈 수 있습니다. 스마트폰 제어 기능은 스킬 스크립트 재생과 함께 민감한 동작을 보호하는 3단계 확인창을 제공합니다. 세션이 끝나면 스타일리시한 공유 카드, 실행 리플레이, 만료·취소 가능한 종단간 암호화 링크로 공유하고, 커스텀 테마와 픽셀 고래 Deepy로 나만의 공간을 꾸며보세요.",
        ),
        features=(
            ("내장 Ubuntu 샌드박스 + 멀티 호스트 SSH", "루팅 없이 로컬에서 AI 작업을 실행하고, 한 번의 탭으로 PC·Mac·서버에 연결해 실시간 코드 Diff를 확인합니다."),
            ("생성 중 실시간 개입 및 파일 미리보기", "스트리밍 도중 방향 수정과 메시지 예약이 가능하며, 도구 단계 자동 접기와 HTML/SVG/ZIP/미디어 즉시 미리보기를 제공합니다."),
            ("기기 제어와 3단계 안전 확인", "매개변수화된 스킬 스크립트 재생과 함께 매번 묻기·작업 단위·항상 허용 3단계 승인으로 민감한 작업을 보호합니다."),
            ("태블릿 2단 레이아웃, 네이티브/웹 전환 및 E2EE 공유", "대화 목록 분할 화면, HarmonyOS 백그라운드 음성 통화, 취소 가능한 암호화 공유 링크, 테마 스튜디오와 픽셀 고래 동반자 지원."),
        ),
        wide_caption="공식 v1.7.0 태블릿 2단 및 가로 화면 적응형 레이아웃: 대화 목록과 결과 파일을 한눈에 확인",
        duo_caption="로컬 Linux 작업 실행과 다중 호스트 SSH 전환을 모바일 화면에 깔끔하게 통합",
        whisper="원작자 ccch1mneyyy의 공식 AGPL-3.0 오픈소스 — 주머니 속에서 로컬과 원격 작업실을 매끄럽게 잇습니다.",
    ),
    "fr-FR": LocalizedStoryBundle(
        paragraphs=(
            "Développé en open source sous licence AGPL-3.0 par l'auteur original ccch1mneyyy (client communautaire open source indépendant), DSH Go transforme votre téléphone ou tablette HarmonyOS en véritable poste AI Agent Harness. Il embarque un environnement Linux local complet — Ubuntu, Node.js et le moteur DSH — sans accès root, pour exécuter des scripts et produire des fichiers directement sur l'appareil.",
            "Pour les projets stockés sur ordinateur ou serveur, un sélecteur d'hôtes relie instantanément via SSH ou ds-harness-remote votre PC, votre Mac ou vos machines distantes. Vous pouvez suivre les diffs de code, réorienter ou mettre en file d'attente un message pendant la génération sans attendre, replier les appels d'outils en résumés lisibles, prévisualiser HTML, SVG, audio, vidéo ou ZIP, et poursuivre vos appels vocaux en arrière-plan sur HarmonyOS.",
            "Sur tablette, l'interface adopte un double volet adaptatif avec liste des conversations, tout en permettant de basculer d'un geste entre l'interface native et la vue Web officielle. Le contrôle du téléphone associe relecture de scripts et confirmation à trois niveaux pour protéger les actions sensibles, tandis que le studio de thèmes, le compagnon baleine pixelisée Deepy et les liens de partage chiffrés de bout en bout soignent chaque détail.",
        ),
        features=(
            ("Sandbox Ubuntu locale + SSH multi-hôtes", "Lancez DSH localement sans root ou basculez vers votre PC, Mac ou serveur pour suivre commandes et diffs de code en direct."),
            ("Intervention en direct et aperçus riches", "Réorientez ou empilez vos consignes en plein flux, repliez les étapes d'outils et consultez HTML, SVG, médias et archives ZIP sur place."),
            ("Contrôle mobile avec confirmation à 3 niveaux", "Rejouez des scripts de compétences paramétrés avec validation par étape, par tâche ou permanente, tout en protégeant les opérations sensibles."),
            ("Tablette double volet, bascule Natif/Web et partage E2EE", "Mise en page adaptative, appels vocaux en arrière-plan sur HarmonyOS, liens chiffrés révocables, studio de thèmes et compagnon Deepy."),
        ),
        wide_caption="DSH Go v1.7.0 sur tablette et paysage : barre latérale adaptative et livraison de fichiers en parallèle",
        duo_caption="Exécution locale Ubuntu et sélecteur d'hôtes SSH avec suivi des diffs sur mobile",
        whisper="Open source AGPL-3.0 directement issu de ccch1mneyyy — toute la portée de votre poste de travail au creux de la main.",
    ),
    "de-DE": LocalizedStoryBundle(
        paragraphs=(
            "Das von Originalautor ccch1mneyyy unter AGPL-3.0 entwickelte DSH Go (ein unabhängiger Community-Open-Source-Client) verwandelt HarmonyOS-Smartphones und -Tablets in einen vollwertigen AI-Agent-Harness-Arbeitsplatz. Eine integrierte lokale Linux-Umgebung mit Ubuntu, Node.js und DSH-Engine läuft ganz ohne Root, sodass Tabellen, Diagramme und Skripte direkt auf dem Gerät entstehen.",
            "Liegen größere Projekte auf dem Desktop oder Server, verbindet der Host-Wechsler per SSH oder ds-harness-remote direkt mit PC, Mac oder Linux-Rechner. Während der Generierung lassen sich laufende Antworten jederzeit umlenken oder Folgeaufträge einreihen, Werkzeugschritte übersichtlich einklappen, HTML, SVG, Medien und ZIP-Archive direkt prüfen sowie Hintergrund- und Sperrbildschirm-Sprachanrufe unter HarmonyOS nutzen.",
            "Auf Tablets entfaltet sich ein zweispaltiges Seitenleisten-Layout, ein Tipp wechselt verlustfrei zwischen nativer App und offizieller Web-Ansicht, und die Gerätesteuerung sichert sensible Aktionen mit einer dreistufigen Bestätigung ab. Zum Abschluss teilen Sie stilisierte Karten, Schritt-für-Schritt-Wiedergaben oder widerrufbare Ende-zu-Ende-verschlüsselte Links – abgerundet durch Glas-Themes und den Pixel-Wal Deepy.",
        ),
        features=(
            ("Lokale Ubuntu-Sandbox + Multi-Host-SSH", "DSH ohne Root lokal ausführen oder per Fingertipp auf PC, Mac und Server umschalten, inklusive Live-Code-Diffs."),
            ("Live-Eingriffe im Stream & direkte Dateivorschau", "Während der Ausführung nachsteuern oder Nachrichten einreihen, Tool-Schritte einklappen und HTML/SVG/ZIP/Medien direkt ansehen."),
            ("Gerätesteuerung mit 3-Stufen-Sicherheitsabfrage", "Parametrisierte Skill-Skripte abspielen und zwischen Einzelabfrage, Aufgaben-Freigabe oder Dauerfreigabe wählen – sensible Aktionen bleiben geschützt."),
            ("Tablet-Zweispaltig, Nativ/Web-Wechsel & E2EE-Links", "Adaptives Großbild-Layout, HarmonyOS-Hintergrund-Sprachanrufe, widerrufbare verschlüsselte Freigaben, Theme-Studio und Pixel-Wal Deepy."),
        ),
        wide_caption="Adaptives Tablet- und Querformat-Layout in DSH Go v1.7.0: Sitzungsliste und Ergebnisse nebeneinander",
        duo_caption="Lokale Linux-Ausführung und schneller SSH-Host-Wechsel direkt auf dem HarmonyOS-Smartphone",
        whisper="AGPL-3.0 Open Source direkt von ccch1mneyyy – echte Workstation-Reichweite im Taschenformat.",
    ),
    "es-ES": LocalizedStoryBundle(
        paragraphs=(
            "Creado por el autor original ccch1mneyyy bajo licencia AGPL-3.0 (un cliente comunitario de código abierto independiente), DSH Go convierte tu móvil o tablet HarmonyOS en un completo espacio de trabajo AI Agent Harness. Incluye un entorno Linux local con Ubuntu, Node.js y el motor DSH sin necesidad de root, para ejecutar scripts y generar archivos directamente en el dispositivo.",
            "Cuando el trabajo pesado vive en tu ordenador o servidor, el selector de hosts conecta por SSH o ds-harness-remote con tu PC, Mac o máquina Linux. Puedes revisar diffs en directo, intervenir o encolar instrucciones sin esperar a que termine la respuesta, plegar las llamadas a herramientas en resúmenes limpios, previsualizar HTML, SVG, audio, vídeo o ZIP y mantener llamadas de voz en segundo plano en HarmonyOS.",
            "En tablets se despliega una barra lateral adaptativa de doble panel, un toque alterna entre la interfaz nativa y la vista Web oficial, y el control del teléfono combina repetición de scripts con una confirmación en tres niveles para proteger acciones sensibles. Comparte tarjetas visuales, reproducciones paso a paso o enlaces cifrados de extremo a extremo revocables, todo con temas de cristal y la ballena pixelada Deepy.",
        ),
        features=(
            ("Ubuntu local integrado + SSH multihost", "Ejecuta DSH en local sin root o cambia con un toque a tu PC, Mac o servidor remoto para seguir diffs y comandos."),
            ("Intervención en vivo y vista previa completa", "Corrige el rumbo o pon mensajes en cola durante la generación, pliega pasos de herramientas y abre HTML, SVG, ZIP y multimedia al instante."),
            ("Control del teléfono con 3 niveles de confirmación", "Automatiza tareas y repite scripts parametrizados eligiendo preguntar siempre, por tarea o siempre permitir, protegiendo operaciones sensibles."),
            ("Doble panel en tablet, cambio Nativo/Web y enlaces E2EE", "Diseño adaptativo en gran pantalla, llamadas de voz en segundo plano en HarmonyOS, enlaces cifrados revocables y estudio de temas."),
        ),
        wide_caption="DSH Go v1.7.0 en tablet y horizontal: barra lateral de sesiones y entrega de archivos en paralelo",
        duo_caption="Ejecución local en Ubuntu y cambio rápido de hosts SSH desde el móvil HarmonyOS",
        whisper="Código abierto AGPL-3.0 directo de ccch1mneyyy: todo el alcance de tu estación de trabajo en el bolsillo.",
    ),
    "es-419": LocalizedStoryBundle(
        paragraphs=(
            "Desarrollado por su autor original ccch1mneyyy bajo licencia AGPL-3.0 (un cliente comunitario de código abierto independiente), DSH Go convierte tu teléfono o tablet HarmonyOS en un verdadero espacio de trabajo AI Agent Harness. Trae integrado un entorno Linux local con Ubuntu, Node.js y el motor DSH sin requerir root, listo para correr scripts y entregar archivos directo en el equipo.",
            "Si tus proyectos viven en la computadora o en un servidor, el selector de hosts se conecta por SSH o ds-harness-remote a tu PC, Mac o servidor Linux. Permite seguir diffs en tiempo real, interrumpir o poner mensajes en cola mientras genera, contraer los pasos de herramientas, previsualizar HTML, SVG, audio, video o ZIP y continuar llamadas de voz en segundo plano en HarmonyOS.",
            "En tablets activa un diseño adaptable de doble panel, un toque alterna entre la app nativa y la interfaz Web oficial, y el control del teléfono suma scripts reutilizables protegidos por tres niveles de confirmación para acciones sensibles. Además puedes compartir tarjetas estilizadas, repeticiones del proceso o enlaces cifrados de extremo a extremo revocables, junto con temas de vidrio y la ballena pixelada Deepy.",
        ),
        features=(
            ("Entorno Ubuntu local + SSH multiequipo", "Corre tareas en tu dispositivo sin root o salta con un toque a tu PC, Mac o servidor para revisar diffs de código."),
            ("Dirección en vivo y entrega de archivos", "Interviene o encola mensajes sin esperar a que termine el flujo, resume llamadas de herramientas y previsualiza HTML/SVG/ZIP/medios."),
            ("Control móvil con 3 niveles de seguridad", "Graba y reproduce scripts parametrizados con autorización paso a paso, por tarea o permanente, cuidando acciones sensibles."),
            ("Tablet doble panel, vista Nativa/Web y enlaces cifrados", "Interfaz adaptable, llamadas de voz en segundo plano en HarmonyOS, enlaces E2EE revocables, estudio de temas y mascota Deepy."),
        ),
        wide_caption="Diseño adaptable de doble panel en tablet y horizontal en la versión oficial DSH Go v1.7.0",
        duo_caption="Ejecución local en Linux y cambio instantáneo de hosts SSH en teléfonos HarmonyOS",
        whisper="Código abierto AGPL-3.0 directo de ccch1mneyyy: tu entorno local y remoto unido en la palma de la mano.",
    ),
    "pt-PT": LocalizedStoryBundle(
        paragraphs=(
            "Criado pelo autor original ccch1mneyyy sob licença AGPL-3.0 (um cliente comunitário independente de código aberto), o DSH Go transforma o seu telemóvel ou tablet HarmonyOS num espaço de trabalho AI Agent Harness completo. Integra um ambiente Linux local com Ubuntu, Node.js e motor DSH sem root, permitindo correr scripts e gerar ficheiros diretamente no dispositivo.",
            "Quando os projetos estão no computador ou servidor, o seletor de anfitriões liga-se por SSH ou ds-harness-remote ao seu PC, Mac ou máquina Linux. Pode acompanhar diffs em direto, intervir ou colocar instruções em fila durante a geração, recolher registos de ferramentas, pré-visualizar HTML, SVG, áudio, vídeo ou ZIP e manter chamadas de voz em segundo plano no HarmonyOS.",
            "Em tablets surge uma barra lateral de duplo painel, um toque alterna entre a interface nativa e a vista Web oficial, e o controlo do telemóvel junta repetição de scripts com confirmação em três níveis para proteger ações sensíveis. Partilhe cartões visuais, repetições passo a passo ou ligações encriptadas ponta a ponta revogáveis, acompanhados por temas em vidro e pela baleia em píxeis Deepy.",
        ),
        features=(
            ("Sandbox Ubuntu local + SSH multihost", "Corra o DSH localmente sem root ou mude num toque para o PC, Mac ou servidor para acompanhar diffs de código."),
            ("Intervenção em tempo real e pré-visualizações", "Redirecione ou enfileire mensagens durante o fluxo, recolha chamadas de ferramentas e abra HTML, SVG, ZIP e multimédia."),
            ("Controlo móvel com confirmação em 3 níveis", "Reproduza scripts parametrizados escolhendo perguntar sempre, por tarefa ou permitir sempre, protegendo ações sensíveis."),
            ("Tablet duplo painel, Nativo/Web e partilha E2EE", "Layout adaptativo, chamadas de voz em segundo plano no HarmonyOS, ligações cifradas revogáveis e estúdio de temas."),
        ),
        wide_caption="DSH Go v1.7.0 em tablet e paisagem: barra lateral de sessões e entrega de ficheiros lado a lado",
        duo_caption="Execução local Ubuntu e comutação SSH multi-anfitrião num smartphone HarmonyOS",
        whisper="Código aberto AGPL-3.0 diretamente de ccch1mneyyy — produtividade local e remota sempre no bolso.",
    ),
    "pt-BR": LocalizedStoryBundle(
        paragraphs=(
            "Desenvolvido pelo autor original ccch1mneyyy sob licença AGPL-3.0 (um cliente comunitário independente de código aberto), o DSH Go transforma seu celular ou tablet HarmonyOS em um workspace AI Agent Harness completo. Ele traz um ambiente Linux local com Ubuntu, Node.js e motor DSH sem precisar de root, gerando planilhas, gráficos e rodando scripts direto no aparelho.",
            "Quando o código principal está no desktop ou servidor, o seletor de hosts conecta via SSH ou ds-harness-remote ao seu PC, Mac ou servidor Linux. Você acompanha diffs ao vivo, interrompe ou enfileira mensagens no meio da geração sem esperar o ciclo terminar, recolhe chamadas de ferramentas em resumos limpos, visualiza HTML, SVG, áudio, vídeo ou ZIP e mantém chamadas de voz em segundo plano no HarmonyOS.",
            "No tablet, o layout abre automaticamente em painel duplo com lista de conversas, um toque alterna entre a interface nativa e a versão Web oficial, e o controle do celular combina scripts parametrizados com confirmação em três níveis para proteger ações sensíveis. Finalize compartilhando cards longos, replays passo a passo ou links com criptografia de ponta a ponta revogáveis, com estúdio de temas e a baleia pixelada Deepy.",
        ),
        features=(
            ("Ubuntu local integrado + SSH multi-host", "Execute tarefas no aparelho sem root ou troque com um toque para o PC, Mac ou servidor remoto acompanhando diffs ao vivo."),
            ("Intervenção durante a geração e prévias ricas", "Corrija o rumo ou coloque mensagens na fila em pleno stream, recolha etapas de ferramentas e abra HTML/SVG/ZIP/mídia."),
            ("Controle do celular com confirmação em 3 níveis", "Reproduza scripts de habilidades com aprovação passo a passo, por tarefa ou contínua, mantendo operações sensíveis protegidas."),
            ("Painel duplo no tablet, Nativo/Web e links E2EE", "Layout adaptativo, chamadas de voz em segundo plano no HarmonyOS, links criptografados revogáveis e estúdio de temas."),
        ),
        wide_caption="Layout adaptativo de painel duplo no tablet e modo paisagem no DSH Go v1.7.0 oficial",
        duo_caption="Execução local Linux e troca rápida de hosts SSH com diffs de código no celular HarmonyOS",
        whisper="Código aberto AGPL-3.0 direto do autor ccch1mneyyy — o poder da sua estação de trabalho no bolso.",
    ),
    "it-IT": LocalizedStoryBundle(
        paragraphs=(
            "Realizzato dall'autore originale ccch1mneyyy con licenza AGPL-3.0 (client open source comunitario indipendente), DSH Go trasforma smartphone e tablet HarmonyOS in un vero ambiente AI Agent Harness. Include un runtime Linux locale completo di Ubuntu, Node.js e motore DSH senza root, per eseguire script e generare file direttamente sul dispositivo.",
            "Quando i progetti risiedono sul computer o su un server, il selettore host si collega via SSH o ds-harness-remote a PC, Mac o macchine Linux. Puoi seguire i diff del codice dal vivo, intervenire o accodare richieste durante la generazione senza attendere, comprimere le chiamate agli strumenti in riepiloghi puliti, aprire anteprime HTML, SVG, audio, video o ZIP e mantenere attive le chiamate vocali in background su HarmonyOS.",
            "Su tablet si apre un layout adattivo a doppia colonna, un tocco passa dall'interfaccia nativa alla vista Web ufficiale e il controllo del telefono abbina script riutilizzabili a una conferma su tre livelli che tutela le operazioni sensibili. Esporta schede di condivisione, replay passo passo o link cifrati end-to-end revocabili, personalizzando lo spazio con temi in vetro e la balena pixel Deepy.",
        ),
        features=(
            ("Sandbox Ubuntu locale + SSH multi-host", "Avvia DSH in locale senza root o passa con un tocco a PC, Mac e server per monitorare comandi e diff in tempo reale."),
            ("Intervento in diretta e anteprime file", "Correggi o accoda istruzioni durante lo streaming, comprimi i passaggi degli strumenti e visualizza HTML, SVG, ZIP e media."),
            ("Controllo telefono con sicurezza a 3 livelli", "Riproduci script parametrizzati scegliendo conferma a ogni passo, per attività o sempre, proteggendo le azioni sensibili."),
            ("Doppia colonna tablet, Nativo/Web e link E2EE", "Sidebar adattiva, chiamate vocali in background su HarmonyOS, link cifrati revocabili, Theme Studio e mascotte Deepy."),
        ),
        wide_caption="DSH Go v1.7.0 su tablet e orizzontale: barra delle sessioni e consegna file affiancate",
        duo_caption="Esecuzione locale Ubuntu e cambio host SSH con diff del codice su smartphone HarmonyOS",
        whisper="Open source AGPL-3.0 direttamente da ccch1mneyyy: la tua postazione locale e remota sempre a portata di mano.",
    ),
    "nl-NL": LocalizedStoryBundle(
        paragraphs=(
            "DSH Go, gebouwd door oorspronkelijk auteur ccch1mneyyy onder AGPL-3.0 (een onafhankelijke open-source communityclient), verandert je HarmonyOS-telefoon of -tablet in een volwaardige AI Agent Harness-werkplek. Dankzij de ingebouwde lokale Linux-omgeving met Ubuntu, Node.js en de DSH-engine zonder root draai je scripts en genereer je bestanden rechtstreeks op het toestel.",
            "Staan je grotere projecten op een desktop of server, dan schakelt de hostkiezer via SSH of ds-harness-remote direct over naar je pc, Mac of Linux-server. Volg code-diffs live, stuur halverwege het genereren bij of zet vervolgopdrachten in de wachtrij, klap tool-stappen overzichtelijk in, bekijk HTML, SVG, media of ZIP direct en voer spraakgesprekken op de achtergrond onder HarmonyOS.",
            "Op tablets verschijnt automatisch een adaptieve zijbalk met twee kolommen, één tik wisselt tussen de native app en de officiële webweergave, en telefoonbediening koppelt skill-scripts aan drietraps bevestiging voor gevoelige acties. Deel fraaie kaarten, stap-voor-stap replays of intrekbare end-to-end versleutelde links in een zelfgekozen glasthema met pixelwalvis Deepy.",
        ),
        features=(
            ("Lokale Ubuntu-sandbox + Multi-Host SSH", "Draai DSH lokaal zonder root of schakel in één tik naar pc, Mac of server met directe weergave van code-diffs."),
            ("Bijsturen tijdens genereren & bestandsweergave", "Onderbreek of plaats berichten in de wachtrij, vouw toolstappen samen en bekijk HTML, SVG, ZIP en media direct."),
            ("Telefoonbediening met 3-traps beveiliging", "Speel geparametriseerde skill-scripts af met keuze uit altijd vragen, per taak of altijd toestaan, met extra bescherming voor gevoelige acties."),
            ("Tablet-dubbelpaneel, Native/Web & E2EE delen", "Adaptieve tabletweergave, achtergrond-spraakgesprekken op HarmonyOS, intrekbare versleutelde links en Custom Theme Studio."),
        ),
        wide_caption="Adaptieve tweekoloms tablet- en liggende weergave in het officiële DSH Go v1.7.0",
        duo_caption="Lokale Ubuntu-uitvoering en directe SSH-hostwissel op een HarmonyOS-telefoon",
        whisper="AGPL-3.0 open source rechtstreeks van ccch1mneyyy — de reikwijdte van je werkstation in zakformaat.",
    ),
    "ru-RU": LocalizedStoryBundle(
        paragraphs=(
            "Созданный оригинальным автором ccch1mneyyy под лицензией AGPL-3.0 (независимый открытый клиент сообщества), DSH Go превращает смартфон или планшет на HarmonyOS в полноценную рабочую среду AI Agent Harness. Встроенное локальное окружение Linux (Ubuntu, Node.js и движок DSH) работает без root-доступа, позволяя запускать скрипты и получать таблицы и графики прямо на устройстве.",
            "Если рабочие проекты находятся на компьютере или сервере, переключатель хостов по SSH или ds-harness-remote мгновенно подключается к домашнему ПК, рабочему Mac или Linux-серверу. Вы видите diff кода в реальном времени, можете вмешаться или поставить следующее сообщение в очередь прямо во время генерации, сворачивать вызовы инструментов, открывать HTML, SVG, медиа и ZIP внутри чата и вести голосовые звонки в фоне на HarmonyOS.",
            "На планшетах раскрывается адаптивный двухпанельный интерфейс со списком сессий, одно касание переключает между нативным клиентом и официальным веб-интерфейсом, а управление телефоном сочетает воспроизведение скриптов с трехуровневым подтверждением для защиты чувствительных действий. Сессиями удобно делиться через длинные карточки, пошаговые повторы или отзываемые сквозно-шифрованные ссылки, настраивая оформление в студии тем рядом с пиксельным китом Deepy.",
        ),
        features=(
            ("Локальная среда Ubuntu + SSH для нескольких хостов", "Запускайте DSH локально без root или одним нажатием переключайтесь на ПК, Mac и серверы с просмотром diff кода."),
            ("Вмешательство в потоке и встроенный предпросмотр", "Корректируйте задачу или ставьте запросы в очередь без ожидания, сворачивайте шаги инструментов и открывайте HTML/SVG/ZIP/медиа."),
            ("Управление телефоном с 3 уровнями подтверждения", "Запускайте параметризованные скрипты навыков с выбором режима подтверждения и защитой чувствительных операций."),
            ("Две панели на планшете, Натив/Веб и E2EE-ссылки", "Адаптивная боковая панель, фоновые голосовые звонки в HarmonyOS, отзываемые шифрованные ссылки, студия тем и кит Deepy."),
        ),
        wide_caption="Адаптивный двухпанельный интерфейс планшета и альбомного экрана в официальном DSH Go v1.7.0",
        duo_caption="Локальный запуск Ubuntu и мгновенное переключение SSH-хостов на смартфоне HarmonyOS",
        whisper="Открытый код AGPL-3.0 напрямую от автора ccch1mneyyy — рабочая станция и мобильный агент в одном окне.",
    ),
    "pl-PL": LocalizedStoryBundle(
        paragraphs=(
            "Stworzony przez oryginalnego autora ccch1mneyyy na licencji AGPL-3.0 (niezależny klient open source społeczności), DSH Go zamienia telefon lub tablet HarmonyOS w pełnoprawną przestrzeń roboczą AI Agent Harness. Wbudowane lokalne środowisko Linux — Ubuntu, Node.js i silnik DSH — działa bez roota, umożliwiając uruchamianie skryptów oraz tworzenie arkuszy i wykresów prosto w kieszeni.",
            "Gdy cięższe zadania czekają na komputerze lub serwerze, przełącznik hostów łączy się przez SSH lub ds-harness-remote z domowym PC, firmowym Makiem czy serwerem Linux. Możesz śledzić diffy kodu na żywo, korygować kurs lub kolejkować polecenia w trakcie generowania, zwijać kroki narzędzi w czytelne podsumowania, podglądać HTML, SVG, multimedia i ZIP oraz prowadzić połączenia głosowe w tle na HarmonyOS.",
            "Na tabletach włącza się dwukolumnowy układ z paskiem rozmów, jedno stuknięcie przełącza widok natywny i oficjalny Web, a sterowanie telefonem łączy skrypty umiejętności z trzystopniowym potwierdzeniem chroniącym wrażliwe operacje. Gotowe sesje udostępnisz jako karty graficzne, odtwarzane kroki lub odwoływalne linki z szyfrowaniem end-to-end — w wybranych szklanych motywach z pikselowym wielorybem Deepy.",
        ),
        features=(
            ("Lokalny sandbox Ubuntu + SSH wielu hostów", "Uruchamiaj DSH lokalnie bez roota lub jednym stuknięciem przełącz się na PC, Maca i serwer, by śledzić diffy kodu."),
            ("Sterowanie w locie i bogaty podgląd plików", "Przerywaj i kolejkuj wiadomości podczas strumieniowania, zwijaj wywołania narzędzi i otwieraj HTML/SVG/ZIP/media na miejscu."),
            ("Sterowanie telefonem z 3-poziomową ochroną", "Odtwarzaj sparametryzowane skrypty umiejętności z potwierdzeniem co krok, na zadanie lub na stałe — z ochroną wrażliwych akcji."),
            ("Dwa panele na tablecie, Natywny/Web i linki E2EE", "Adaptacyjny układ, połączenia głosowe w tle w HarmonyOS, odwoływalne szyfrowane linki, studio motywów i towarzysz Deepy."),
        ),
        wide_caption="Adaptacyjny dwukolumnowy układ tabletu i trybu poziomego w oficjalnym DSH Go v1.7.0",
        duo_caption="Lokalne uruchamianie Ubuntu i szybkie przełączanie hostów SSH na telefonie HarmonyOS",
        whisper="Open source AGPL-3.0 prosto od ccch1mneyyy — pełny zasięg stacji roboczej zawsze pod ręką.",
    ),
    "tr-TR": LocalizedStoryBundle(
        paragraphs=(
            "Asıl geliştirici ccch1mneyyy tarafından AGPL-3.0 lisansıyla sunulan DSH Go (bağımsız topluluk açık kaynak istemcisi), HarmonyOS telefon ve tabletinizi güçlü bir AI Agent Harness çalışma alanına dönüştürür. Root gerektirmeyen dahili yerel Linux ortamı — Ubuntu, Node.js ve DSH motoru — sayesinde komut dosyaları çalıştırıp tablo ve grafik dosyalarını doğrudan cihazda üretebilirsiniz.",
            "Daha büyük projeler masaüstünüzde veya sunucuda duruyorsa, ana bilgisayar değiştirici SSH ya da ds-harness-remote üzerinden ev PC'nize, Mac'inize veya Linux sunucunuza bağlanır. Canlı kod farklarını izleyebilir, yanıt üretilirken beklemeden araya girip yeni talimat sıraya alabilir, araç adımlarını özetleyebilir, HTML/SVG/medya/ZIP önizleyebilir ve HarmonyOS'ta arka plan veya kilit ekranı sesli görüşmeleri sürdürebilirsiniz.",
            "Tabletlerde çift sütunlu uyarlanabilir kenar çubuğu açılır; tek dokunuşla yerel arayüz ile resmi Web görünümü arasında geçiş yapılır; Telefon Kontrolü ise hassas işlemleri koruyan üç kademeli onay mekanizmasıyla beceri betiklerini güvenle yürütür. Şık paylaşım kartları, adım adım tekrarlar, iptal edilebilir uçtan uca şifreli bağlantılar, cam temalar ve piksel balina Deepy deneyimi tamamlar.",
        ),
        features=(
            ("Dahili Ubuntu Ortamı + Çoklu Sunucu SSH", "Root olmadan cihazda DSH çalıştırın ya da tek dokunuşla PC, Mac ve sunuculara geçerek canlı kod farklarını takip edin."),
            ("Üretim Sırasında Müdahale ve Dosya Önizleme", "Akış sürerken yön değiştirin veya mesaj sıraya alın, araç adımlarını daraltın ve HTML/SVG/ZIP/medya çıktılarını hemen açın."),
            ("3 Kademeli Güvenlik Onaylı Telefon Kontrolü", "Parametreli beceri betiklerini çalıştırırken her seferinde sor, görev bazlı veya daima izin ver seçenekleriyle hassas adımları koruyun."),
            ("Tablet Çift Panel, Yerel/Web Geçişi ve E2EE Paylaşım", "Geniş ekran kenar çubuğu, HarmonyOS arka plan sesli aramalar, iptal edilebilir şifreli bağlantılar ve Tema Stüdyosu."),
        ),
        wide_caption="Resmi DSH Go v1.7.0 tablet çift sütunlu ve yatay telefon uyarlanabilir çalışma düzeni",
        duo_caption="HarmonyOS telefonda yerel Ubuntu yürütme ve anında çoklu sunucu SSH geçişi",
        whisper="Doğrudan ccch1mneyyy'den AGPL-3.0 açık kaynak — iş istasyonunuzun gücü artık cebinizde.",
    ),
    "ar": LocalizedStoryBundle(
        paragraphs=(
            "طُوّر تطبيق DSH Go بواسطة المطور الأصلي ccch1mneyyy بترخيص AGPL-3.0 مفتوح المصدر (تطبيق مجتمعي مستقل ومفتوح المصدر)، ليحوّل هاتفك أو جهازك اللوحي بنظام HarmonyOS إلى مساحة عمل متكاملة لـ AI Agent Harness. يضم التطبيق بيئة لينكس محلية مدمجة تشمل Ubuntu وNode.js ومحرك DSH دون الحاجة لصلاحيات الجذر، ما يتيح تشغيل السكربتات وتوليد الجداول والملفات مباشرة على جهازك.",
            "وعندما تكون مشاريعك الكبرى على حاسوبك أو خادمك، يتيح مبدّل المضيفين الاتصال فوراً عبر SSH أو ds-harness-remote بحاسوب المنزل أو جهاز Mac أو خادم لينكس. يمكنك متابعة فروقات الشيفرة لحظياً، والتدخل أو جدولة تعليمات جديدة أثناء التوليد دون انتظار، وطي خطوات الأدوات في ملخصات منظمة، ومعاينة ملفات HTML وSVG والصوت والفيديو وZIP مباشرة، مع دعم المكالمات الصوتية في الخلفية وعلى شاشة القفل في HarmonyOS.",
            "وعلى الأجهزة اللوحية ينفتح تخطيط متكيف من عمودين مع شريط جانبي للمحادثات، بينما تتيح نقرة واحدة التبديل بين الواجهة الأصلية وواجهة الويب الرسمية. كما يجمع التحكم بالهاتف بين إعادة تشغيل سكربتات المهارات ونظام تأكيد من ثلاث درجات لحماية الإجراءات الحساسة، إلى جانب بطاقات المشاركة وإعادة العرض وروابط المشاركة المشفرة القابلة للإلغاء واستوديو السمات ورفيق الحوت البكسلي Deepy.",
        ),
        features=(
            ("بيئة Ubuntu محلية + تحكم SSH لعدة أجهزة", "شغّل المهام محلياً دون جذر، أو انتقل بنقرة إلى حاسوبك أو Mac أو الخادم لمتابعة الأوامر وفروقات الشيفرة."),
            ("توجيه فوري أثناء التوليد ومعاينة غنية للملفات", "قاطع المسار أو أضف رسائل إلى قائمة الانتظار أثناء البث، واطوِ خطوات الأدوات وعاين HTML وSVG وZIP والوسائط مباشرة."),
            ("تحكم بالهاتف مع حماية تأكيد من ثلاث مستويات", "شغّل سكربتات المهارات مع خيار السؤال في كل مرة أو على مستوى المهمة أو السماح الدائم، مع حماية العمليات الحساسة."),
            ("عمودان للوحيات وتبديل أصلي/ويب ومشاركة مشفرة", "تخطيط متكيف للشاشات الكبيرة، مكالمات صوتية بالخلفية على HarmonyOS، روابط E2EE قابلة للإلغاء واستوديو سمات."),
        ),
        wide_caption="تخطيط DSH Go v1.7.0 المتكيف بعمودين للأجهزة اللوحية والوضع الأفقي مع تسليم الملفات",
        duo_caption="التنفيذ المحلي عبر Ubuntu ومبدّل مضيفي SSH وفروقات الشيفرة على هواتف HarmonyOS",
        whisper="مشروع مفتوح المصدر بترخيص AGPL-3.0 مباشرة من ccch1mneyyy — قوة محطة عملك كاملة في متناول يدك.",
    ),
    "id-ID": LocalizedStoryBundle(
        paragraphs=(
            "Dibuat oleh penulis asli ccch1mneyyy di bawah lisensi AGPL-3.0 (klien komunitas sumber terbuka independen), DSH Go menyulap ponsel atau tablet HarmonyOS Anda menjadi ruang kerja AI Agent Harness yang utuh. Lingkungan Linux lokal bawaan — Ubuntu, Node.js, dan mesin DSH — berjalan tanpa root sehingga skrip, tabel, dan grafik dapat dihasilkan langsung di perangkat.",
            "Saat proyek besar berada di komputer atau server, pemilih host langsung menghubungkan via SSH atau ds-harness-remote ke PC rumah, Mac studio, atau server Linux Anda. Pantau diff kode secara langsung, interupsi atau antrekan instruksi di tengah generasi tanpa menunggu, lipat ringkasan pemanggilan alat, pratinjau HTML, SVG, audio, video, atau ZIP secara inline, serta lanjutkan panggilan suara latar belakang di HarmonyOS.",
            "Di tablet tersedia tata letak bilah samping dua panel adaptif, satu ketukan beralih antara antarmuka asli dan tampilan Web resmi, dan Kontrol Ponsel memadukan pemutaran ulang skrip keahlian dengan konfirmasi tiga tingkat untuk melindungi tindakan sensitif. Bagikan kartu panjang bergaya, tayangan ulang proses, atau tautan terenkripsi ujung-ke-ujung yang dapat dicabut, lengkap dengan studio tema kaca dan paus piksel Deepy.",
        ),
        features=(
            ("Sandbox Ubuntu Lokal + SSH Multi-Host", "Jalankan DSH lokal tanpa root, atau pindah sekali ketuk ke PC, Mac, dan server untuk memantau diff kode secara langsung."),
            ("Intervensi Langsung & Pratinjau File Lengkap", "Arahkan ulang atau antrekan pesan saat streaming berjalan, lipat langkah alat, dan buka HTML/SVG/ZIP/media langsung."),
            ("Kontrol Ponsel dengan Konfirmasi 3 Tingkat", "Putar ulang skrip keahlian berparameter sambil memilih tanya setiap saat, per tugas, atau selalu izinkan demi menjaga aksi sensitif."),
            ("Dua Panel Tablet, Alih Asli/Web & Tautan E2EE", "Tata letak layar lebar adaptif, panggilan suara latar HarmonyOS, tautan terenkripsi yang bisa dicabut, dan Studio Tema."),
        ),
        wide_caption="Tata letak tablet dua panel dan layar lanskap adaptif di rilis resmi DSH Go v1.7.0",
        duo_caption="Eksekusi Linux lokal dan pemilih host SSH dengan diff kode di ponsel HarmonyOS",
        whisper="Sumber terbuka AGPL-3.0 langsung dari ccch1mneyyy — kendali lokal dan jarak jauh dalam satu genggaman.",
    ),
    "vi-VN": LocalizedStoryBundle(
        paragraphs=(
            "Được tác giả gốc ccch1mneyyy phát triển mã nguồn mở theo giấy phép AGPL-3.0 (ứng dụng cộng đồng mã nguồn mở độc lập), DSH Go biến điện thoại và máy tính bảng HarmonyOS thành không gian làm việc AI Agent Harness hoàn chỉnh. Môi trường Linux cục bộ tích hợp sẵn Ubuntu, Node.js và nhân DSH không cần root giúp chạy script và xuất bảng tính, biểu đồ ngay trên thiết bị.",
            "Khi dự án lớn nằm trên máy tính hay máy chủ, bảng chuyển đổi host kết nối tức thì qua SSH hoặc ds-harness-remote tới PC, Mac hoặc máy chủ Linux. Bạn có thể theo dõi diff mã nguồn trực tiếp, chen lời chỉnh hướng hoặc xếp hàng yêu cầu ngay khi AI đang chạy, thu gọn nhật ký công cụ, xem trước HTML, SVG, âm thanh, video, ZIP tại chỗ và giữ cuộc gọi thoại nền hay màn hình khóa trên HarmonyOS.",
            "Trên máy tính bảng, giao diện tự động mở bố cục hai cột trực quan; một chạm chuyển qua lại giữa giao diện gốc và giao diện Web chính thức; còn tính năng điều khiển điện thoại kết hợp phát lại kịch bản kỹ năng với xác nhận ba mức bảo vệ thao tác nhạy cảm. Kết thúc phiên bằng thẻ ảnh chia sẻ, phát lại từng bước hoặc liên kết mã hóa đầu cuối có thể thu hồi, cùng xưởng chủ đề kính và cá voi pixel Deepy.",
        ),
        features=(
            ("Sandbox Ubuntu cục bộ + SSH đa máy chủ", "Chạy DSH trực tiếp không cần root hoặc chuyển một chạm sang PC, Mac và máy chủ để theo dõi diff mã nguồn."),
            ("Chen lời trực tiếp & xem trước tệp phong phú", "Điều chỉnh hướng hoặc xếp hàng tin nhắn ngay lúc đang chạy, thu gọn bước công cụ và xem ngay HTML/SVG/ZIP/đa phương tiện."),
            ("Điều khiển điện thoại với xác nhận 3 cấp độ", "Phát lại kịch bản kỹ năng tham số hóa cùng tùy chọn hỏi mỗi lần, miễn theo tác vụ hoặc luôn cho phép, bảo vệ thao tác nhạy cảm."),
            ("Hai cột máy tính bảng, chuyển Gốc/Web & chia sẻ E2EE", "Bố cục màn hình lớn thích ứng, gọi thoại nền trên HarmonyOS, liên kết mã hóa thu hồi được và xưởng chủ đề."),
        ),
        wide_caption="Bố cục hai cột máy tính bảng và màn hình ngang thích ứng trên bản DSH Go v1.7.0 chính thức",
        duo_caption="Chạy Ubuntu cục bộ kết hợp chuyển nhanh nhiều host SSH ngay trên điện thoại HarmonyOS",
        whisper="Mã nguồn mở AGPL-3.0 chính chủ từ ccch1mneyyy — gọn trong túi áo, vươn tới cả dàn máy chủ.",
    ),
    "th-TH": LocalizedStoryBundle(
        paragraphs=(
            "พัฒนาโดยผู้สร้างต้นฉบับ ccch1mneyyy ภายใต้สัญญาอนุญาตโอเพนซอร์ส AGPL-3.0 (แอปชุมชนโอเพนซอร์สอิสระ) DSH Go เปลี่ยนมือถือและแท็บเล็ต HarmonyOS ให้เป็นพื้นที่ทำงาน AI Agent Harness เต็มรูปแบบ มาพร้อมสภาพแวดล้อม Linux ในเครื่องอย่าง Ubuntu, Node.js และเอนจิน DSH โดยไม่ต้องรูท ให้รันสคริปต์และสร้างไฟล์ตารางหรือกราฟได้ทันที",
            "เมื่อโปรเจกต์ใหญ่อยู่บนคอมพิวเตอร์หรือเซิร์ฟเวอร์ ตัวสลับโฮสต์จะเชื่อมต่อผ่าน SSH หรือ ds-harness-remote ไปยัง PC, Mac หรือเซิร์ฟเวอร์ Linux ได้ทันที คุณสามารถดู diff โค้ดแบบสด แทรกคำสั่งหรือต่อคิวระหว่างที่ AI กำลังประมวลผล ยุบขั้นตอนเครื่องมือให้อ่านง่าย พรีวิวไฟล์ HTML, SVG, เสียง, วิดีโอ และ ZIP รวมถึงโทรเสียงเบื้องหลังหรือขณะล็อกหน้าจอบน HarmonyOS ได้",
            "บนแท็บเล็ตจะปรับเป็นเลย์เอาต์สองคอลัมน์โดยอัตโนมัติ แตะครั้งเดียวสลับระหว่างหน้าจอเนทีฟและหน้าเว็บทางการได้ ส่วนฟีเจอร์ควบคุมโทรศัพท์มาพร้อมการเล่นสคริปต์ทักษะซ้ำและระบบยืนยันความปลอดภัย 3 ระดับเพื่อปกป้องการกระทำสำคัญ พร้อมแชร์การ์ดยาว รีเพลย์ขั้นตอน ลิงก์เข้ารหัสแบบต้นทางถึงปลายทางที่เพิกถอนได้ สตูดิโอธีมกระจก และวาฬพิกเซล Deepy",
        ),
        features=(
            ("Ubuntu ในเครื่อง + ควบคุมหลายโฮสต์ผ่าน SSH", "รัน DSH ในเครื่องไม่ต้องรูท หรือสลับไป PC, Mac และเซิร์ฟเวอร์ได้ในแตะเดียวพร้อมติดตาม diff โค้ดสด"),
            ("แทรกคำสั่งระหว่างทำงาน & พรีวิวไฟล์ครบครัน", "ปรับทิศทางหรือต่อคิวข้อความขณะสตรีม ยุบขั้นตอนเครื่องมืออัตโนมัติ และเปิดดู HTML/SVG/ZIP/สื่อได้ทันที"),
            ("ควบคุมโทรศัพท์พร้อมระบบยืนยัน 3 ระดับ", "บันทึกและเล่นซ้ำสคริปต์ทักษะ เลือกถามทุกครั้ง ยกเว้นเฉพาะงาน หรืออนุญาตเสมอ พร้อมปกป้องคำสั่งสำคัญ"),
            ("สองคอลัมน์แท็บเล็ต สลับเนทีฟ/เว็บ และลิงก์เข้ารหัส E2EE", "เลย์เอาต์จอใหญ่ โทรเสียงเบื้องหลังบน HarmonyOS ลิงก์เข้ารหัสที่ยกเลิกได้ และสตูดิโอปรับแต่งธีม"),
        ),
        wide_caption="เลย์เอาต์สองคอลัมน์สำหรับแท็บเล็ตและแนวนอนใน DSH Go v1.7.0 ทางการ",
        duo_caption="การทำงานบน Ubuntu ในเครื่องคู่กับการสลับหลายโฮสต์ SSH บนมือถือ HarmonyOS",
        whisper="โอเพนซอร์ส AGPL-3.0 ตรงจากผู้พัฒนา ccch1mneyyy — พลังเวิร์กสเตชันที่พกติดกระเป๋าไปได้ทุกที่",
    ),
    "ms-MY": LocalizedStoryBundle(
        paragraphs=(
            "Dibina oleh pencipta asal ccch1mneyyy di bawah lesen sumber terbuka AGPL-3.0 (klien komuniti sumber terbuka bebas), DSH Go menukar telefon dan tablet HarmonyOS anda kepada ruang kerja AI Agent Harness serba lengkap. Persekitaran Linux tempatan terbina — Ubuntu, Node.js dan enjin DSH — berjalan tanpa root supaya skrip, hamparan dan carta boleh dijana terus pada peranti.",
            "Apabila projek lebih besar berada di komputer atau pelayan, penukar hos menyambung terus melalui SSH atau ds-harness-remote ke PC, Mac atau pelayan Linux anda. Jejaki diff kod secara langsung, campur tangan atau susun mesej dalam giliran ketika penjanaan berlangsung, lipat langkah alat dengan kemas, pratonton HTML, SVG, audio, video atau ZIP, serta kekalkan panggilan suara latar belakang pada HarmonyOS.",
            "Pada tablet, susun atur bar sisi dua panel terbuka secara adaptif, satu ketikan menukar antara paparan natif dan antaramuka Web rasmi, manakala Kawalan Telefon menggabungkan ulang tayang skrip kemahiran dengan pengesahan tiga tahap bagi melindungi tindakan sensitif. Kongsi kad visual, ulang tayang langkah demi langkah atau pautan disulitkan hujung ke hujung yang boleh dibatalkan, bersama studio tema kaca dan ikan paus piksel Deepy.",
        ),
        features=(
            ("Kotak Pasir Ubuntu Tempatan + SSH Pelbagai Hos", "Jalankan DSH secara tempatan tanpa root atau beralih sekali ketik ke PC, Mac dan pelayan untuk melihat diff kod langsung."),
            ("Campur Tangan Masa Nyata & Pratonton Fail", "Ubah haluan atau baris gilir mesej semasa penstriman, lipat panggilan alat dan buka HTML/SVG/ZIP/media terus."),
            ("Kawalan Telefon dengan Pengesahan 3 Tahap", "Main semula skrip kemahiran berparameter sambil memilih tanya setiap kali, ikut tugasan atau sentiasa benarkan bagi menjaga aksi sensitif."),
            ("Dua Panel Tablet, Tukar Natif/Web & Pautan E2EE", "Susun atur skrin besar adaptif, panggilan suara latar HarmonyOS, pautan disulitkan boleh dibatalkan dan Studio Tema."),
        ),
        wide_caption="Susun atur dua panel tablet dan landskap adaptif dalam DSH Go v1.7.0 rasmi",
        duo_caption="Pelaksanaan Ubuntu tempatan bersama penukar hos SSH pada telefon HarmonyOS",
        whisper="Sumber terbuka AGPL-3.0 terus daripada ccch1mneyyy — capaian stesen kerja penuh dalam genggaman anda.",
    ),
    "fil-PH": LocalizedStoryBundle(
        paragraphs=(
            "Nilikha ng orihinal na may-akda na si ccch1mneyyy sa ilalim ng lisensyang AGPL-3.0 (independiyenteng open-source community client), ginagawang ganap na AI Agent Harness workspace ng DSH Go ang iyong HarmonyOS phone o tablet. May nakapaloob itong lokal na Linux runtime — Ubuntu, Node.js, at DSH engine — nang walang kailangang root para makapagpatakbo ng script at makagawa ng mga file direkta sa device.",
            "Kapag nasa desktop o server ang mas malalaking proyekto, agad kumokonekta ang host switcher sa pamamagitan ng SSH o ds-harness-remote sa iyong PC, Mac, o Linux server. Masusubaybayan mo ang live code diffs, makapapasok o makapagpila ng bagong utos habang nagge-generate pa, maitutupi ang mga tool call, makikita agad ang preview ng HTML, SVG, audio, video, o ZIP, at maitutuloy ang background voice calls sa HarmonyOS.",
            "Sa tablet, awtomatikong lumilitaw ang dual-pane sidebar layout; isang pindot lang para magpalit sa pagitan ng native UI at opisyal na Web view; at pinagsasama ng Phone Control ang skill script replay at tatlong antas ng kumpirmasyon para protektahan ang mga sensitibong aksyon. Maaari ka ring magbahagi ng share cards, step-by-step replay, o mababawing end-to-end encrypted links kasama ng glass themes at pixel whale na si Deepy.",
        ),
        features=(
            ("Lokal na Ubuntu Sandbox + Multi-Host SSH", "Patakbuhin ang DSH nang lokal kahit walang root, o lumipat sa isang tap sa PC, Mac, at server para makita ang live code diffs."),
            ("Live Mid-Stream Steering at File Previews", "Sumingit o magpila ng mensahe habang tumatakbo ang AI, itupi ang tool steps, at direktang tingnan ang HTML/SVG/ZIP/media."),
            ("Phone Control na May 3-Antas na Kumpirmasyon", "Mag-replay ng parameterized skill scripts habang pinipili kung magtatanong bawat hakbang, bawat gawain, o laging papayagan."),
            ("Tablet Dual-Pane, Native/Web Switch at E2EE Sharing", "Adaptive na layout sa malaking screen, HarmonyOS background voice calls, mababawing naka-encrypt na link, at Theme Studio."),
        ),
        wide_caption="Adaptive na dual-pane tablet at landscape layout sa opisyal na DSH Go v1.7.0",
        duo_caption="Lokal na pagtakbo ng Ubuntu at mabilis na paglipat ng SSH hosts sa HarmonyOS phone",
        whisper="AGPL-3.0 open source diretso mula kay ccch1mneyyy — buong lakas ng workstation na kasya sa bulsa.",
    ),
    "sw": LocalizedStoryBundle(
        paragraphs=(
            "Imeundwa na mwandishi asili ccch1mneyyy chini ya leseni ya chanzo huria ya AGPL-3.0 (mteja huru wa chanzo huria wa jamii), DSH Go hugeuza simu au kompyuta kibao yako ya HarmonyOS kuwa nafasi kamili ya kazi ya AI Agent Harness. Ina mazingira ya ndani ya Linux — Ubuntu, Node.js na injini ya DSH — bila kuhitaji root, ili uweze kuendesha skripti na kutoa faili moja kwa moja kwenye kifaa.",
            "Miradi mikubwa ikiwa kwenye kompyuta au seva, kibadilishaji cha mwenyeji huunganisha kupitia SSH au ds-harness-remote kwenye PC, Mac au seva yako ya Linux. Unaweza kufuatilia mabadiliko ya msimbo mubashara, kuingilia kati au kupanga maagizo mapya wakati jibu linaendelea, kukunja hatua za zana kwa ufupi, kukagua faili za HTML, SVG, sauti, video au ZIP, na kuendelea na simu za sauti chinichini kwenye HarmonyOS.",
            "Kwenye kompyuta kibao mpangilio wa safu mbili hufunguka kiotomatiki, mguso mmoja hubadilisha kati ya mwonekano wa asili na wavuti rasmi, na udhibiti wa simu huunganisha marudio ya skripti za ujuzi na uthibitisho wa ngazi tatu kulinda hatua nyeti. Shiriki kadi maridadi, marudio ya hatua au viungo vilivyosimbwa mwisho hadi mwisho vinavyoweza kufutwa, pamoja na studio ya mandhari na nyangumi wa pikseli Deepy.",
        ),
        features=(
            ("Ubuntu ya Ndani + Udhibiti wa SSH wa Kompyuta Nyingi", "Endesha DSH ndani ya kifaa bila root au hamia kwa mguso mmoja kwenye PC, Mac na seva kufuatilia mabadiliko ya msimbo."),
            ("Kuelekeza Wakati wa Kazi na Kukagua Faili", "Sahihisha mwelekeo au panga ujumbe foleni bila kusubiri, kunja hatua za zana na fungua HTML/SVG/ZIP/media moja kwa moja."),
            ("Udhibiti wa Simu Wenye Uthibitisho wa Ngazi 3", "Rudia skripti za ujuzi huku ukichagua kuulizwa kila hatua, kwa kazi moja au ruhusa ya kudumu huku vitendo nyeti vikilindwa."),
            ("Safu Mbili ya Kibao, Asili/Wavuti na Viungo vya E2EE", "Mpangilio wa skrini kubwa, simu za sauti za chinichini za HarmonyOS, viungo vilivyosimbwa vinavyofutika na Studio ya Mandhari."),
        ),
        wide_caption="Mpangilio wa safu mbili kwa kompyuta kibao na skrini mlalo katika toleo rasmi la DSH Go v1.7.0",
        duo_caption="Utekelezaji wa Ubuntu ndani ya simu na ubadilishaji wa haraka wa SSH kwenye HarmonyOS",
        whisper="Chanzo huria cha AGPL-3.0 moja kwa moja kutoka kwa ccch1mneyyy — nguvu ya kituo cha kazi mfukoni mwako.",
    ),
}


def resolve_dsh_go_for_card(card_id: int | None, app_slugs: list[str] | None = None) -> bool:
    # Prefer verified app_slugs so unrelated self-hosted cards with ID 17 are never hijacked.
    if app_slugs is not None and len(app_slugs) > 0:
        return len(app_slugs) == 1 and app_slugs[0].strip().lower() == DSH_GO_SLUG
    if card_id == DSH_GO_STORY_CARD_ID:
        return True
    return False


def get_dsh_go_card_meta(
    card_id: int | None,
    lang: str,
    *,
    app_slugs: list[str] | None = None,
) -> LocalizedCardMeta | None:
    if not resolve_dsh_go_for_card(card_id, app_slugs):
        return None
    return DSH_GO_CARD_I18N.get(lang) or DSH_GO_CARD_I18N["en-US"]


def get_dsh_go_rich_story(slug: str, lang: str) -> LocalizedStoryBundle | None:
    if (slug or "").strip().lower() != DSH_GO_SLUG:
        return None
    return DSH_GO_STORY_I18N.get(lang) or DSH_GO_STORY_I18N["en-US"]
