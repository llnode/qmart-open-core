"""Full 24-language editorial localization for flagship Qflick 1.0.0 and Qwitter 1.0.1 Explore cards & stories.

Covers all 24 locale tags supported by Qmart (`QmartI18n.ets` & `i18n_explore.SUPPORTED_LOCALES`):
zh-Hans, zh-Hant, en-US, en-GB, fr-FR, de-DE, ja-JP, ko-KR, it-IT, nl-NL,
es-ES, es-419, pt-PT, pt-BR, ar, id-ID, vi-VN, th-TH, ms-MY, fil-PH, sw,
ru-RU, pl-PL, tr-TR.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LocalizedCardMeta:
    eyebrow: str
    title: str
    subtitle: str
    editorial_lead: str


@dataclass(frozen=True)
class LocalizedStoryBundle:
    paragraphs: tuple[str, ...]
    features: tuple[tuple[str, str], ...]
    wide_caption: str
    duo_caption: str
    whisper: str


# Live production DB card IDs (and slug fallback for other environments/tests)
QFLICK_STORY_CARD_ID = 12
QWITTER_STORY_CARD_ID = 13


QFLICK_CARD_I18N: dict[str, LocalizedCardMeta] = {
    "zh-Hans": LocalizedCardMeta(
        eyebrow="里程碑更新 · 1.0.0",
        title="Qflick 1.0：4K 硬解、极致省电与无断层后台回切",
        subtitle="开源纯血鸿蒙视频客户端迈入 1.0 正式版：待机功耗大降、后台听音秒切前台不断声、拖拽迷你窗与防花屏全面到位。",
        editorial_lead="一款每天晚上都要打开的视频客户端，真正的试金石从来不是宣传页上的参数，而是三个最挑剔的日常瞬间：4K HDR 画面稳不稳、后台待机省不省电，以及长时听音频切回前台时声音与画面能不能毫无断层地瞬间衔接。",
    ),
    "zh-Hant": LocalizedCardMeta(
        eyebrow="里程碑更新 · 1.0.0",
        title="Qflick 1.0：4K 硬解、極致省電與無斷層背景回切",
        subtitle="開源純血鴻蒙影音用戶端邁入 1.0 正式版：待機功耗大降、背景聽音秒切前景不斷聲、拖曳迷你窗與防花屏全面到位。",
        editorial_lead="一款每天晚上都要開啟的影音用戶端，真正的試金石從來不是宣傳頁上的參數，而是三個最挑剔的日常瞬間：4K HDR 畫面穩不穩、背景待機省不省電，以及長時間聽音訊切回前景時聲音與畫面能否毫無斷層地瞬間銜接。",
    ),
    "en-US": LocalizedCardMeta(
        eyebrow="MILESTONE · 1.0.0",
        title="Qflick 1.0: 4K Hardware Decode, Ultra-Low Standby & Gapless Resume",
        subtitle="Open-source native HarmonyOS video client hits 1.0 with standby power optimization, zero-gap background-to-foreground audio recovery, draggable mini-player, and glitch-free ABR.",
        editorial_lead="The true test of an everyday video player isn't a spec sheet—it's three demanding moments: rock-solid 4K HDR playback, whisper-quiet standby battery drain, and returning from long background audio to foreground video without a single second of silence.",
    ),
    "en-GB": LocalizedCardMeta(
        eyebrow="MILESTONE · 1.0.0",
        title="Qflick 1.0: 4K Hardware Decode, Ultra-Low Standby & Gapless Resume",
        subtitle="The open-source native HarmonyOS video client reaches 1.0 with major standby power savings, seamless background-to-foreground audio continuity, a draggable mini-player, and glitch-free ABR.",
        editorial_lead="The real test of an everyday video client is never a spec sheet—it is three demanding moments: steady 4K HDR playback, minimal standby battery use, and returning from long background listening to foreground video without losing a beat of audio.",
    ),
    "ja-JP": LocalizedCardMeta(
        eyebrow="マイルストーン · 1.0.0",
        title="Qflick 1.0：4K ハードウェア再生、徹底省電力、途切れないバックグラウンド復帰",
        subtitle="オープンソースの HarmonyOS ネイティブ動画クライアントが 1.0 へ。待機消費電力の大幅削減、バックグラウンド音声からの瞬時復帰、ドラッグ可能なミニプレイヤーを搭載。",
        editorial_lead="毎晩開く動画アプリの本質はスペック表ではなく、3つの瞬間に表れます。安定した 4K HDR 再生、待機中の徹底した省電力、そして長時間のバックグラウンド聴取から画面に戻った瞬間も音が一切途切れないシームレスな復帰です。",
    ),
    "ko-KR": LocalizedCardMeta(
        eyebrow="마일스톤 · 1.0.0",
        title="Qflick 1.0: 4K 하드웨어 디코딩, 초저전력 대기, 끊김 없는 백그라운드 복귀",
        subtitle="오픈소스 HarmonyOS 네이티브 비디오 클라이언트가 1.0 정식 버전에 도달했습니다. 대기 전력 절감, 무음 없는 포그라운드 복귀, 드래그 미니 플레이어, 화면 깨짐 방지까지 완성했습니다.",
        editorial_lead="매일 밤 여는 비디오 플레이어의 진짜 기준은 스펙표가 아니라 세 가지 순간입니다. 흔들림 없는 4K HDR 재생, 조용한 대기 배터리 절감, 그리고 긴 백그라운드 오디오 청취 후 화면으로 돌아와도 소리가 끊기지 않는 즉각적인 복귀입니다.",
    ),
    "fr-FR": LocalizedCardMeta(
        eyebrow="VERSION MAJEURE · 1.0.0",
        title="Qflick 1.0 : 4K matérielle, veille ultra-sobre et retour sans coupure",
        subtitle="Le client vidéo natif HarmonyOS open source passe en 1.0 : veille optimisée, reprise audio-vidéo instantanée sans silence, mini-lecteur déplaçable et changement de qualité sans artefacts.",
        editorial_lead="La vraie valeur d'un lecteur vidéo quotidien se mesure à trois instants précis : une lecture 4K HDR imperturbable, une veille presque invisible pour la batterie et un retour d'écoute en arrière-plan vers la vidéo sans la moindre coupure sonore.",
    ),
    "de-DE": LocalizedCardMeta(
        eyebrow="MEILENSTEIN · 1.0.0",
        title="Qflick 1.0: 4K-Hardware-Decodierung, Minimal-Standby & nahtlose Rückkehr",
        subtitle="Der Open-Source-Video-Client für HarmonyOS erreicht 1.0 mit stark gesenktem Standby-Verbrauch, unterbrechungsfreiem Wechsel von Hintergrundaudio ins Bild, beweglichem Mini-Player und fehlerfreiem ABR.",
        editorial_lead="Ein Video-Client beweist sich nicht auf Datenblättern, sondern in drei Alltagsmomenten: ruhige 4K-HDR-Wiedergabe, kaum messbarer Standby-Akkuverbrauch und die Rückkehr aus langem Hintergrundaudio ins Vollbild ohne eine Sekunde Stille.",
    ),
    "es-ES": LocalizedCardMeta(
        eyebrow="HITO · 1.0.0",
        title="Qflick 1.0: 4K por hardware, consumo mínimo en reposo y regreso sin cortes",
        subtitle="El cliente de vídeo nativo y abierto para HarmonyOS llega a 1.0 con gran ahorro en reposo, recuperación de audio sin silencios al volver al primer plano, minirreproductor arrastrable y ABR sin artefactos.",
        editorial_lead="La verdadera prueba de un reproductor diario no está en la ficha técnica, sino en tres momentos: 4K HDR fluido, consumo mínimo en reposo y volver de escuchar audio en segundo plano al vídeo sin perder ni un instante de sonido.",
    ),
    "es-419": LocalizedCardMeta(
        eyebrow="HITO · 1.0.0",
        title="Qflick 1.0: 4K por hardware, ahorro extremo en reposo y regreso sin cortes",
        subtitle="El cliente de video nativo open source para HarmonyOS llega a 1.0 con menor consumo en reposo, regreso instantáneo sin silencios desde segundo plano, minirreproductor arrastrable y ABR sin fallas.",
        editorial_lead="La prueba real de un reproductor cotidiano está en tres momentos clave: video 4K HDR estable, batería cuidada en reposo y volver de audio en segundo plano a la pantalla sin un solo segundo de silencio.",
    ),
    "it-IT": LocalizedCardMeta(
        eyebrow="TRAGUARDO · 1.0.0",
        title="Qflick 1.0: decodifica 4K hardware, standby leggerissimo e ripresa continua",
        subtitle="Il client video nativo open source per HarmonyOS raggiunge la 1.0 con consumi in standby ridotti, ritorno dal background senza vuoti audio, mini-player trascinabile e cambio qualità senza artefatti.",
        editorial_lead="Un lettore video di tutti i giorni si giudica in tre momenti precisi: fluidità 4K HDR, autonomia impeccabile in standby e passaggio dall'ascolto in background al video in primo piano senza perdere nemmeno un secondo di audio.",
    ),
    "nl-NL": LocalizedCardMeta(
        eyebrow="MIJLPAAL · 1.0.0",
        title="Qflick 1.0: 4K-hardwaredecodering, zuinige stand-by en naadloze terugkeer",
        subtitle="De open-source native HarmonyOS-videospeler bereikt 1.0 met veel lager stand-byverbruik, terugkeer zonder audiostilte vanuit achtergrondweergave, versleepbare minispeler en storingsvrije ABR.",
        editorial_lead="Een videospeler voor elke dag bewijst zich op drie momenten: strakke 4K HDR-weergave, minimaal batterijverbruik in stand-by en terugkeren vanuit lange achtergrondaudio naar beeld zonder enige stilte.",
    ),
    "pt-PT": LocalizedCardMeta(
        eyebrow="MARCO · 1.0.0",
        title="Qflick 1.0: 4K por hardware, consumo mínimo em espera e regresso contínuo",
        subtitle="O cliente de vídeo nativo open-source para HarmonyOS chega à versão 1.0 com poupança em espera, retorno sem falhas de áudio do segundo plano, minileitor arrastável e ABR sem artefactos.",
        editorial_lead="O verdadeiro teste de um leitor de vídeo diário está em três momentos: reprodução 4K HDR estável, consumo mínimo em espera e regressar do áudio em segundo plano ao vídeo sem um único segundo de silêncio.",
    ),
    "pt-BR": LocalizedCardMeta(
        eyebrow="MARCO · 1.0.0",
        title="Qflick 1.0: 4K por hardware, economia em espera e retorno sem cortes",
        subtitle="O cliente de vídeo nativo open source para HarmonyOS chega à 1.0 com menos gasto em espera, retorno instantâneo sem silêncio do segundo plano, miniplayer arrastável e ABR sem artefatos.",
        editorial_lead="O teste real de um player do dia a dia está em três momentos: vídeo 4K HDR firme, bateria preservada em espera e voltar do áudio em segundo plano para a tela sem perder um segundo de som.",
    ),
    "ar": LocalizedCardMeta(
        eyebrow="إصدار رئيسي · 1.0.0",
        title="Qflick 1.0: فك تشفير 4K عتادي، توفير طاقة فائق، وعودة بلا انقطاع",
        subtitle="عميل الفيديو المفتوح المصدر والأصلي لنظام HarmonyOS يصل إلى 1.0 مع خفض استهلاك وضع الاستعداد، عودة فورية من الخلفية بلا صمت صوتي، مشغّل مصغّر قابل للسحب، وتبديل جودة بلا تشوّه.",
        editorial_lead="الاختبار الحقيقي لمشغّل الفيديو اليومي يظهر في ثلاث لحظات: تشغيل 4K HDR ثابت، استهلاك بطارية شبه معدوم في وضع الاستعداد، والعودة من الاستماع الطويل في الخلفية إلى الفيديو دون ثانية صمت واحدة.",
    ),
    "id-ID": LocalizedCardMeta(
        eyebrow="TONGGAK · 1.0.0",
        title="Qflick 1.0: Dekode 4K Hardware, Siaga Hemat Daya & Kembali Tanpa Jeda",
        subtitle="Klien video native open-source HarmonyOS mencapai 1.0 dengan penghematan daya siaga, pemulihan audio tanpa hening dari latar belakang, mini-player geser, dan ABR bebas artefak.",
        editorial_lead="Ujian sesungguhnya pemutar video harian ada pada tiga momen: pemutaran 4K HDR yang stabil, daya siaga yang hemat baterai, dan kembali dari audio latar belakang ke layar video tanpa sedetik pun suara terputus.",
    ),
    "vi-VN": LocalizedCardMeta(
        eyebrow="CỘT MỐC · 1.0.0",
        title="Qflick 1.0: Giải mã 4K phần cứng, tiết kiệm pin chờ và trở lại không ngắt tiếng",
        subtitle="Ứng dụng video gốc mã nguồn mở cho HarmonyOS đạt mốc 1.0 với tối ưu điện năng chế độ chờ, khôi phục âm thanh liền mạch khi quay lại màn hình, trình phát thu nhỏ kéo thả và chống vỡ hình ABR.",
        editorial_lead="Thước đo thật sự của một trình phát video hằng ngày nằm ở ba khoảnh khắc: hình ảnh 4K HDR vững vàng, chế độ chờ siêu tiết kiệm pin và quay lại từ phát nền sang video mà âm thanh không hề khựng một giây.",
    ),
    "th-TH": LocalizedCardMeta(
        eyebrow="รุ่นสำคัญ · 1.0.0",
        title="Qflick 1.0: ถอดรหัส 4K ฮาร์ดแวร์ ประหยัดพลังงานสแตนด์บาย และสลับกลับไร้เสียงขาด",
        subtitle="ไคลเอนต์วิดีโอเนทีฟโอเพนซอร์สสำหรับ HarmonyOS สู่เวอร์ชัน 1.0 ลดการใช้พลังงานขณะพักหน้าจอ กลับจากฟังเสียงพื้นหลังได้ทันทีไม่เงียบ พร้อมมินิเพลเยอร์ลากได้และแก้ภาพแตก ABR",
        editorial_lead="บทพิสูจน์ของแอปดูวิดีโอที่ใช้ทุกวันอยู่ที่สามจังหวะสำคัญ: ภาพ 4K HDR ลื่นนิ่ง แบตเตอรี่ตอนสแตนด์บายลดลงอย่างเห็นได้ชัด และเมื่อกลับจากฟังเสียงพื้นหลังเข้าสู่หน้าจอวิดีโอ เสียงต้องต่อเนื่องไม่ขาดตอนแม้แต่วินาทีเดียว",
    ),
    "ms-MY": LocalizedCardMeta(
        eyebrow="PENCAPAIAN · 1.0.0",
        title="Qflick 1.0: Dekod 4K Perkakasan, Sedia Jimat Kuasa & Kembali Tanpa Henti",
        subtitle="Klien video natif sumber terbuka HarmonyOS mencapai 1.0 dengan penjimatan kuasa sedia, pemulihan audio tanpa senyap dari latar belakang, pemain mini boleh seret dan ABR bebas gangguan.",
        editorial_lead="Ujian sebenar pemain video harian terletak pada tiga detik: main balik 4K HDR yang mantap, penggunaan bateri sedia yang minimum, dan kembali daripada audio latar ke skrin video tanpa sesaat pun bunyi terputus.",
    ),
    "fil-PH": LocalizedCardMeta(
        eyebrow="MILESTONE · 1.0.0",
        title="Qflick 1.0: 4K Hardware Decode, Matipid sa Standby at Walang Putol na Pagbalik",
        subtitle="Umabot na sa 1.0 ang open-source native HarmonyOS video client na may malaking bawas sa standby power, agarang pagbalik mula background audio nang walang katahimikan, draggable mini-player, at malinaw na ABR.",
        editorial_lead="Ang tunay na sukatan ng araw-araw na video player ay makikita sa tatlong sandali: matatag na 4K HDR playback, matipid na baterya sa standby, at pagbalik mula sa mahabang background audio nang walang kahit isang segundong pagkaputol ng tunog.",
    ),
    "sw": LocalizedCardMeta(
        eyebrow="HATUA KUU · 1.0.0",
        title="Qflick 1.0: 4K ya Maunzi, Hali ya Kusubiri Isiyotumia Betri & Kurejea Bila Kukata Sauti",
        subtitle="Programu ya video ya asili ya chanzo huria ya HarmonyOS yafikia 1.0 ikiwa na upunguzaji mkubwa wa matumizi ya nishati, kurejea papo hapo bila ukimya, kichezaji kidogo kinachoburutwa na ABR safi.",
        editorial_lead="Kipimo halisi cha kichezaji video cha kila siku ni nyakati tatu: uchezaji thabiti wa 4K HDR, matumizi madogo sana ya betri kikiwa kinasubiri, na kurejea kutoka sauti ya nyuma hadi video bila sekunde moja ya ukimya.",
    ),
    "ru-RU": LocalizedCardMeta(
        eyebrow="ВЕХА · 1.0.0",
        title="Qflick 1.0: аппаратный 4K, сверхэкономичный режим ожидания и возврат без пауз",
        subtitle="Открытый нативный видеоклиент для HarmonyOS вышел в версии 1.0: снижено энергопотребление в простое, убраны провалы звука при возврате из фона, добавлен перетаскиваемый мини-плеер и чистый ABR.",
        editorial_lead="Настоящая проверка видеоплеера — три повседневных момента: стабильное 4K HDR без рывков, почти нулевой расход батареи в простое и мгновенный возврат из долгого фонового аудио к видео без единой секунды тишины.",
    ),
    "pl-PL": LocalizedCardMeta(
        eyebrow="KAMIEŃ MILOWY · 1.0.0",
        title="Qflick 1.0: sprzętowe 4K, ultraniski pobór w czuwaniu i powrót bez ciszy",
        subtitle="Otwarty natywny klient wideo dla HarmonyOS w wersji 1.0: mniejszy pobór mocy w spoczynku, płynny powrót z audio w tle bez przerw, przesuwany miniodtwarzacz i ABR bez artefaktów.",
        editorial_lead="Prawdziwy test odtwarzacza wideo to trzy momenty: stabilne 4K HDR, oszczędny tryb czuwania i powrót z długiego odsłuchu w tle do obrazu bez choćby sekundy utraty dźwięku.",
    ),
    "tr-TR": LocalizedCardMeta(
        eyebrow="DÖNÜM NOKTASI · 1.0.0",
        title="Qflick 1.0: Donanımsal 4K, Ultra Düşük Bekleme Gücü ve Kesintisiz Dönüş",
        subtitle="Açık kaynaklı yerel HarmonyOS video istemcisi 1.0 sürümüne ulaştı: düşük bekleme tüketimi, arka plan sesinden ön plana sessizliğe düşmeden dönüş, sürüklenebilir mini oynatıcı ve bozulmasız ABR.",
        editorial_lead="Her akşam açtığınız bir video uygulamasının gerçek sınavı üç anda belli olur: kararlı 4K HDR oynatma, beklemede pili yormayan verimlilik ve uzun arka plan dinlemesinden ekrana döndüğünüzde tek saniye bile kopmayan ses.",
    ),
}


QWITTER_CARD_I18N: dict[str, LocalizedCardMeta] = {
    "zh-Hans": LocalizedCardMeta(
        eyebrow="架构焕新 · 1.0.1",
        title="Qwitter 1.0：ArkUI V2 重写，原生视频与液态玻璃新体验",
        subtitle="全面升级至 ArkUI V2 模块化架构：内置 libmpv + OHCodec 原生视频流、串联话题评论、液态玻璃四标签栏与通知私信重塑。",
        editorial_lead="刷时间线本该是一件轻盈顺手的事：手指轻轻一滑，文字、多图、视频与长串讨论如水流般铺开。随着 Qwitter 1.0.1 亮相，这款开源纯血鸿蒙 X 客户端完成了从状态架构到原生视频引擎的彻底重塑。",
    ),
    "zh-Hant": LocalizedCardMeta(
        eyebrow="架構煥新 · 1.0.1",
        title="Qwitter 1.0：ArkUI V2 重寫，原生視訊與液態玻璃新體驗",
        subtitle="全面升級至 ArkUI V2 模組化架構：內建 libmpv + OHCodec 原生視訊流、串聯話題評論、液態玻璃四標籤欄與通知私訊重塑。",
        editorial_lead="滑時間軸本該是一件輕盈順手的事：指尖輕輕一滑，文字、多圖、視訊與長串討論如水流般鋪開。隨著 Qwitter 1.0.1 亮相，這款開源純血鴻蒙 X 用戶端完成了從狀態架構到原生視訊引擎的徹底重塑。",
    ),
    "en-US": LocalizedCardMeta(
        eyebrow="REBUILT · 1.0.1",
        title="Qwitter 1.0: ArkUI V2 Rewrite, Native Video & Liquid-Glass Navigation",
        subtitle="Rebuilt on modular ArkUI V2 with embedded libmpv + OHCodec video, infinite X video streams, connected thread replies, floating liquid-glass 4-tab bar, and rewritten notifications & DMs.",
        editorial_lead="Scrolling a timeline should feel effortless—text, multi-photo grids, smooth video, and connected conversations flowing under your thumb. Qwitter 1.0.1 rebuilds the open-source HarmonyOS X client from its state layer to its native video engine.",
    ),
    "en-GB": LocalizedCardMeta(
        eyebrow="REBUILT · 1.0.1",
        title="Qwitter 1.0: ArkUI V2 Rewrite, Native Video & Liquid-Glass Navigation",
        subtitle="Rebuilt on modular ArkUI V2 with embedded libmpv + OHCodec video, infinite X video streams, connected thread replies, a floating liquid-glass 4-tab bar, and redesigned notifications & DMs.",
        editorial_lead="Browsing a timeline should feel weightless—posts, crisp photo grids, native video, and threaded discussions gliding cleanly without web-wrapper lag. Qwitter 1.0.1 reimagines the open-source HarmonyOS X client from the ground up.",
    ),
    "ja-JP": LocalizedCardMeta(
        eyebrow="アーキテクチャ刷新 · 1.0.1",
        title="Qwitter 1.0：ArkUI V2 全面刷新、ネイティブ動画とリキッドグラス UI",
        subtitle="ArkUI V2 モジュール設計へ刷新。libmpv + OHCodec ネイティブ動画、無限 X 動画フィード、連結スレッド返信、フローティング4タブバー、通知・DM を一新。",
        editorial_lead="タイムライン閲覧は本来もっと軽やかなはずです。テキストも複数写真も動画も長い議論も指先に吸い付くように流れる——Qwitter 1.0.1 はオープンソース HarmonyOS X クライアントを状態管理から動画エンジンまで徹底刷新しました。",
    ),
    "ko-KR": LocalizedCardMeta(
        eyebrow="아키텍처 쇄신 · 1.0.1",
        title="Qwitter 1.0: ArkUI V2 전면 개편, 네이티브 비디오와 리퀴드 글래스 내비게이션",
        subtitle="모듈형 ArkUI V2 재작성, libmpv + OHCodec 네이티브 비디오와 무한 추천 피드, 연결된 스레드 댓글, 플로팅 리퀴드 글래스 4탭 바, 알림·DM 전면 개선.",
        editorial_lead="타임라인을 훑는 경험은 가볍고 매끄러워야 합니다. Qwitter 1.0.1은 상태 관리 아키텍처부터 네이티브 비디오 엔진까지 완전히 다시 설계해 HarmonyOS용 오픈소스 X 클라이언트의 완성도를 한 단계 끌어올렸습니다.",
    ),
    "fr-FR": LocalizedCardMeta(
        eyebrow="REFONTE · 1.0.1",
        title="Qwitter 1.0 : réécriture ArkUI V2, vidéo native et barre verre liquide",
        subtitle="Architecture modulaire ArkUI V2, moteur vidéo libmpv + OHCodec avec flux infini, fils de discussion reliés, barre flottante à 4 onglets en verre liquide et notifications/DM repensés.",
        editorial_lead="Parcourir son fil devrait rester fluide et léger : texte, grilles photo, vidéos natives et discussions suivies sous le doigt. Qwitter 1.0.1 refond en profondeur le client X open source pour HarmonyOS.",
    ),
    "de-DE": LocalizedCardMeta(
        eyebrow="NEUAUFBAU · 1.0.1",
        title="Qwitter 1.0: ArkUI-V2-Umbau, natives Video & Liquid-Glass-Navigation",
        subtitle="Modular in ArkUI V2 neu aufgebaut: libmpv + OHCodec Videopipeline, endlose X-Videostreams, verbundene Threads, schwebende 4-Tab-Glasleiste sowie neue Mitteilungen & DMs.",
        editorial_lead="Eine Timeline sollte sich leicht und direkt anfühlen: Beiträge, Fotogitter, flüssige Videos und klare Diskussionsfäden ohne Web-Wrapper-Ballast. Qwitter 1.0.1 baut den offenen HarmonyOS-X-Client von Grund auf neu.",
    ),
    "es-ES": LocalizedCardMeta(
        eyebrow="REDISEÑO · 1.0.1",
        title="Qwitter 1.0: reescritura ArkUI V2, vídeo nativo y barra de cristal líquido",
        subtitle="Arquitectura modular ArkUI V2 con vídeo nativo libmpv + OHCodec, flujo infinito de vídeos, hilos conectados, barra flotante de 4 pestañas y notificaciones y mensajes directos renovados.",
        editorial_lead="Recorrer el timeline debería ser ágil y limpio: publicaciones, galerías, vídeo nativo e hilos ordenados sin el lastre de una web envuelta. Qwitter 1.0.1 reconstruye el cliente X abierto para HarmonyOS de principio a fin.",
    ),
    "es-419": LocalizedCardMeta(
        eyebrow="REDISEÑO · 1.0.1",
        title="Qwitter 1.0: reescritura ArkUI V2, video nativo y barra de cristal líquido",
        subtitle="Arquitectura modular ArkUI V2 con video nativo libmpv + OHCodec, flujo infinito de videos, hilos conectados, barra flotante de 4 pestañas y notificaciones y mensajes directos renovados.",
        editorial_lead="Explorar tu timeline debería sentirse liviano y fluido: texto, cuadrículas de fotos, video nativo e hilos claros sin trabas. Qwitter 1.0.1 reconstruye el cliente X open source para HarmonyOS desde sus cimientos.",
    ),
    "it-IT": LocalizedCardMeta(
        eyebrow="RINNOVATO · 1.0.1",
        title="Qwitter 1.0: riscrittura ArkUI V2, video nativo e barra in vetro liquido",
        subtitle="Architettura modulare ArkUI V2 con motore video libmpv + OHCodec, feed video infinito, thread collegati, barra flottante a 4 schede e notifiche e DM riprogettati.",
        editorial_lead="Scorrere la timeline dovrebbe essere leggero e immediato: post, griglie fotografiche, video nativi e conversazioni continue senza rallentamenti. Qwitter 1.0.1 ricostruisce il client X open source per HarmonyOS dalle fondamenta.",
    ),
    "nl-NL": LocalizedCardMeta(
        eyebrow="VERNIEUWD · 1.0.1",
        title="Qwitter 1.0: ArkUI V2-herschrijving, native video & vloeibaar glas",
        subtitle="Modulair herbouwd in ArkUI V2 met libmpv + OHCodec-video, eindeloze X-videostreams, verbonden draadjes, zwevende glazen 4-tabbalk en vernieuwde meldingen & DM's.",
        editorial_lead="Door je tijdlijn scrollen hoort licht en soepel te voelen: berichten, fotorasters, vloeiende video's en heldere discussies zonder web-wrappervertraging. Qwitter 1.0.1 bouwt de open-source HarmonyOS X-client volledig opnieuw op.",
    ),
    "pt-PT": LocalizedCardMeta(
        eyebrow="RECONSTRUÍDO · 1.0.1",
        title="Qwitter 1.0: reescrita ArkUI V2, vídeo nativo e barra de vidro líquido",
        subtitle="Arquitetura modular ArkUI V2 com vídeo nativo libmpv + OHCodec, fluxo infinito de vídeo, conversas ligadas, barra flutuante de 4 separadores e notificações e mensagens renovadas.",
        editorial_lead="Percorrer a cronologia deve ser leve e fluido: texto, grelhas de fotos, vídeo nativo e discussões encadeadas sem arrastar páginas web. O Qwitter 1.0.1 reconstrói o cliente X open-source para HarmonyOS desde a base.",
    ),
    "pt-BR": LocalizedCardMeta(
        eyebrow="RECONSTRUÍDO · 1.0.1",
        title="Qwitter 1.0: reescrita ArkUI V2, vídeo nativo e barra em vidro líquido",
        subtitle="Arquitetura modular ArkUI V2 com vídeo nativo libmpv + OHCodec, feed infinito de vídeos, threads conectadas, barra flutuante de 4 abas e notificações e DMs refeitos.",
        editorial_lead="Navegar na timeline deve ser leve e direto: textos, grades de fotos, vídeos nativos e discussões encadeadas sem engasgos. O Qwitter 1.0.1 reconstrói o cliente X open source para HarmonyOS da arquitetura ao player.",
    ),
    "ar": LocalizedCardMeta(
        eyebrow="إعادة بناء · 1.0.1",
        title="Qwitter 1.0: إعادة كتابة ArkUI V2، فيديو أصلي، وشريط زجاجي عائم",
        subtitle="معمارية ArkUI V2 معيارية مع محرّك فيديو libmpv + OHCodec وتدفق فيديو لا نهائي، ردود مترابطة، شريط تنقل زجاجي من 4 تبويبات، وإعادة تصميم للإشعارات والرسائل المباشرة.",
        editorial_lead="تصفح الخط الزمني يجب أن يكون خفيفاً وسلساً دون ثقل متصفحات الويب: نصوص، شبكات صور، فيديو أصلي ومحادثات متصلة بانسيابية. يقدم Qwitter 1.0.1 إعادة بناء شاملة لعميل X المفتوح المصدر على HarmonyOS.",
    ),
    "id-ID": LocalizedCardMeta(
        eyebrow="ARSITEKTUR BARU · 1.0.1",
        title="Qwitter 1.0: Tulis Ulang ArkUI V2, Video Native & Navigasi Kaca Cair",
        subtitle="Arsitektur modular ArkUI V2 dengan mesin video libmpv + OHCodec, aliran video X tanpa batas, utas balasan tersambung, bilah 4 tab kaca cair mengambang, serta notifikasi & DM baru.",
        editorial_lead="Menjelajahi linimasa seharusnya terasa ringan dan gesit: teks, kisi foto, video native, dan utas diskusi mengalir halus di ujung jari. Qwitter 1.0.1 membangun ulang klien X open-source HarmonyOS dari lapisan status hingga mesin videonya.",
    ),
    "vi-VN": LocalizedCardMeta(
        eyebrow="KIẾN TRÚC MỚI · 1.0.1",
        title="Qwitter 1.0: Viết lại ArkUI V2, video gốc và thanh kính lỏng 4 thẻ",
        subtitle="Nâng cấp toàn diện lên kiến trúc mô-đun ArkUI V2 với động cơ video libmpv + OHCodec, luồng video X vô tận, chuỗi bình luận liền mạch, thanh điều hướng kính lỏng nổi cùng thông báo và tin nhắn mới.",
        editorial_lead="Lướt dòng thời gian vốn phải nhẹ nhàng và mượt mà: chữ, lưới ảnh, video gốc và các chuỗi thảo luận nối tiếp trôi chảy. Qwitter 1.0.1 tái thiết kế toàn diện ứng dụng X mã nguồn mở cho HarmonyOS từ kiến trúc trạng thái đến trình phát video.",
    ),
    "th-TH": LocalizedCardMeta(
        eyebrow="ปรับสถาปัตยกรรมใหม่ · 1.0.1",
        title="Qwitter 1.0: เขียนใหม่ด้วย ArkUI V2 วิดีโอเนทีฟ และแถบนำทางกระจกเหลว",
        subtitle="สถาปัตยกรรมโมดูลาร์ ArkUI V2 พร้อมเอนจินวิดีโอ libmpv + OHCodec ฟีดวิดีโอ X ต่อเนื่อง เธรดตอบกลับเชื่อมโยง แถบ 4 แท็บกระจกเหลวลอยตัว และระบบแจ้งเตือนกับข้อความใหม่",
        editorial_lead="การไถไทม์ไลน์ควรเบาลื่นติดนิ้ว ทั้งข้อความ ตารางรูปภาพ วิดีโอเนทีฟ และบทสนทนาต่อเนื่องโดยไม่หน่วงแบบเว็บแรปเปอร์ Qwitter 1.0.1 ยกเครื่องไคลเอนต์ X โอเพนซอร์สบน HarmonyOS ใหม่ตั้งแต่โครงสร้างสถานะจนถึงเอนจินวิดีโอ",
    ),
    "ms-MY": LocalizedCardMeta(
        eyebrow="SENI BINA BAHARU · 1.0.1",
        title="Qwitter 1.0: Tulis Semula ArkUI V2, Video Natif & Bar Kaca Cecair",
        subtitle="Seni bina modular ArkUI V2 dengan video natif libmpv + OHCodec, strim video X tanpa had, balasan bebenang bersambung, bar 4 tab kaca cecair terapung serta pemberitahuan & DM baharu.",
        editorial_lead="Menatal garis masa sepatutnya terasa ringan dan pantas: teks, grid foto, video natif dan perbualan berangkai mengalir lancar. Qwitter 1.0.1 membina semula klien X sumber terbuka HarmonyOS dari teras keadaan hingga enjin video.",
    ),
    "fil-PH": LocalizedCardMeta(
        eyebrow="BAGONG ARKITEKTURA · 1.0.1",
        title="Qwitter 1.0: ArkUI V2 Rewrite, Native Video at Liquid-Glass 4-Tab Bar",
        subtitle="Modular na ArkUI V2 na may libmpv + OHCodec native video, walang katapusang X video feed, magkakaugnay na thread reply, lumulutang na liquid-glass 4-tab bar, at bagong Notifications at DM.",
        editorial_lead="Dapat magaan at tuloy-tuloy ang pag-scroll sa timeline—teksto, photo grid, native video, at malinaw na thread nang walang bigat ng web wrapper. Ganap na binuo muli ng Qwitter 1.0.1 ang open-source HarmonyOS X client.",
    ),
    "sw": LocalizedCardMeta(
        eyebrow="MUUNDO MPYA · 1.0.1",
        title="Qwitter 1.0: Uandishi Upya wa ArkUI V2, Video Asili & Upau wa Kioo",
        subtitle="Muundo wa moduli wa ArkUI V2 wenye injini ya video ya libmpv + OHCodec, mtiririko usioisha wa video za X, majibu ya nyuzi yaliyounganishwa, upau unaoelea wa vichupo 4, na arifa na ujumbe mpya.",
        editorial_lead="Kusogeza mlisho kunapaswa kuwa kwepesi na laini: maandishi, picha, video asili na mazungumzo yenye mpangilio mzuri. Qwitter 1.0.1 inajenga upya mteja huria wa X kwa HarmonyOS kuanzia hali ya data hadi injini ya video.",
    ),
    "ru-RU": LocalizedCardMeta(
        eyebrow="ПЕРЕЗАПУСК · 1.0.1",
        title="Qwitter 1.0: переписан на ArkUI V2, нативное видео и жидкое стекло",
        subtitle="Модульная архитектура ArkUI V2, движок libmpv + OHCodec с бесконечной лентой видео X, связанные ветки ответов, парящая стеклянная панель из 4 вкладок и обновлённые уведомления и ЛС.",
        editorial_lead="Лента должна листаться легко и плавно: посты, сетки фото, нативное видео и связные ветки без тяжести веб-обёрток. Qwitter 1.0.1 полностью обновляет открытый X-клиент для HarmonyOS — от управления состоянием до видеодвижка.",
    ),
    "pl-PL": LocalizedCardMeta(
        eyebrow="NOWA ARCHITEKTURA · 1.0.1",
        title="Qwitter 1.0: przepisany w ArkUI V2, natywne wideo i pasek z płynnego szkła",
        subtitle="Modułowy ArkUI V2, silnik wideo libmpv + OHCodec z nieskończonym strumieniem X, połączone wątki odpowiedzi, pływający 4-kartowy pasek z płynnego szkła oraz odświeżone powiadomienia i DM.",
        editorial_lead="Przewijanie osi czasu powinno być lekkie i płynne: wpisy, siatki zdjęć, natywne wideo i czytelne wątki bez ciężaru webview. Qwitter 1.0.1 przebudowuje otwartego klienta X dla HarmonyOS od podstaw.",
    ),
    "tr-TR": LocalizedCardMeta(
        eyebrow="YENİ MİMARİ · 1.0.1",
        title="Qwitter 1.0: ArkUI V2 Yenilemesi, Yerel Video ve Sıvı Cam Gezinme",
        subtitle="Modüler ArkUI V2 mimarisi, libmpv + OHCodec yerel video ve sonsuz X video akışı, bağlantılı zincir yanıtlar, yüzen sıvı cam 4 sekmeli çubuk ve yenilenen bildirimler ile DM'ler.",
        editorial_lead="Zaman akışında gezinmek hafif ve akıcı olmalı: metinler, fotoğraf ızgaraları, yerel videolar ve kesintisiz yanıt zincirleri web kapsayıcı ağırlığı olmadan akar. Qwitter 1.0.1, açık kaynaklı HarmonyOS X istemcisini baştan sona yeniliyor.",
    ),
}


# Full 24-language rich editorial story bodies for Qflick 1.0.0 and Qwitter 1.0.1
QFLICK_STORY_I18N: dict[str, LocalizedStoryBundle] = {
    "zh-Hans": LocalizedStoryBundle(
        paragraphs=(
            "Qflick 是一款开源透明的纯血鸿蒙原生视频客户端。它用简洁克制的 ArkUI 重构了首页发现、频道主页、订阅动态、直播聊天与分层评论流，并将核心播放层交给 libmpv 原生硬解引擎，搭配硬件解码白名单与 #EXT-X-DISCONTINUITY 清晰度无缝切换，高码率 4K HDR 画面告别 ABR 花屏与掉帧。",
            "迈入 1.0.0 正式版，全新的 WebPowerCoordinator 会自动暂停不可见与后台 WebView 渲染、清理空闲动画与计时器唤醒，在不影响后台音频播放的前提下大幅降低待机功耗与机身发热。",
            "针对长时后台听音后切回前台偶发数秒静音断层的难题，1.0 引入自研 Fmp4AudioCover（ISO-BMFF moof/trun AAC 帧级切片重构）与时间轴锚点对齐、平滑音量淡入，即便音视频分片时长错位也能严丝合缝覆盖全段音轨，半秒内恢复画面不断声。",
        ),
        features=(
            ("1.0 待机功耗深度瘦身", "WebPowerCoordinator 协同暂停隐藏 WebView、空闲动效与后台唤醒，待机更省电且零影响后台播放。"),
            ("无断层后台听音与前台秒回", "Fmp4AudioCover ISO-BMFF AAC 帧级切片配合平滑音量交叉淡入，长时后台回切半秒恢复画面不断声。"),
            ("libmpv 4K HDR 硬解与防花屏", "硬件解码白名单与 #EXT-X-DISCONTINUITY 自适应切换机制，彻底消除 ABR 清晰度切换花屏。"),
            ("拖拽迷你窗、画中画与全场景续播", "支持可拖拽应用内迷你播放器、系统画中画、锁屏播控、手势 Shorts、离线下载与本地 SQLite 精准续播。"),
        ),
        wide_caption="Qflick 大屏原生观影界面：libmpv 4K 硬解播放与清爽分层信息布局",
        duo_caption="手机端发现流与沉浸播放体验：手势 Shorts、可拖拽迷你窗与熄屏后台播控自然衔接",
        whisper="不打扰的省电、不断声的回切、不花屏的 4K——好的播放器只把最纯粹的画面与声音留给你。",
    ),
    "zh-Hant": LocalizedStoryBundle(
        paragraphs=(
            "Qflick 是一款開源透明的純血鴻蒙原生影音用戶端。它以簡潔克制的 ArkUI 重構首頁探索、頻道主頁、訂閱動態、直播聊天與分層評論流，並將核心播放層交給 libmpv 原生硬解引擎，搭配硬體解碼白名單與 #EXT-X-DISCONTINUITY 畫質無縫切換，高碼率 4K HDR 畫面告別 ABR 花屏與掉幀。",
            "邁入 1.0.0 正式版，全新的 WebPowerCoordinator 會自動暫停不可見與背景 WebView 算繪、清理閒置動畫與計時器喚醒，在不影響背景音訊播放的前提下大幅降低待機功耗與機身發熱。",
            "針對長時間背景聽音後切回前景偶發數秒靜音斷層的難題，1.0 引入自研 Fmp4AudioCover（ISO-BMFF moof/trun AAC 幀級切片重構）與時間軸錨點對齊、平滑音量淡入，即使影音分片時長錯位也能嚴絲合縫覆蓋全段音軌，半秒內恢復畫面不斷聲。",
        ),
        features=(
            ("1.0 待機功耗深度瘦身", "WebPowerCoordinator 協同暫停隱藏 WebView、閒置動效與背景喚醒，待機更省電且零影響背景播放。"),
            ("無斷層背景聽音與前景秒回", "Fmp4AudioCover ISO-BMFF AAC 幀級切片搭配平滑音量交叉淡入，長時背景回切半秒恢復畫面不斷聲。"),
            ("libmpv 4K HDR 硬解與防花屏", "硬體解碼白名單與 #EXT-X-DISCONTINUITY 自適應切換機制，徹底消除 ABR 畫質切換花屏。"),
            ("拖曳迷你窗、子母畫面與全場景續播", "支援可拖曳應用內迷你播放器、系統子母畫面、鎖定畫面播控、手勢 Shorts、離線下載與本機 SQLite 精準續播。"),
        ),
        wide_caption="Qflick 大螢幕原生觀影介面：libmpv 4K 硬解播放與清爽分層資訊排版",
        duo_caption="手機端探索流與沉浸播放體驗：手勢 Shorts、可拖曳迷你窗與熄屏背景播控自然銜接",
        whisper="不打擾的省電、不斷聲的回切、不花屏的 4K——好的播放器只把最純粹的畫面與聲音留給你。",
    ),
    "en-US": LocalizedStoryBundle(
        paragraphs=(
            "Qflick is an open-source native HarmonyOS video client pairing a calm ArkUI browse experience—subscriptions, channels, live chat, Shorts, and nested comments—with the libmpv hardware decoding engine. A verified hardware decode whitelist and clean #EXT-X-DISCONTINUITY signaling eliminate ABR resolution-switch pixel corruption so 4K HDR streams stay crisp across phone, tablet, and HarmonyOS PC.",
            "With 1.0.0, recent engineering work focused on everyday battery efficiency. The new WebPowerCoordinator pauses inactive or hidden WebViews, removes idle UI animation and timer wakeups, and cuts standby power drain sharply while leaving active background audio untouched.",
            "To solve multi-second audio drop-outs when returning to video after long background listening, Qflick 1.0 introduces Fmp4AudioCover—ISO-BMFF moof/trun AAC frame slicing that guarantees full audio coverage across reconstructed HLS .m4s segments even when upstream audio and video chunk lengths differ (10s vs 5s). Combined with aligned resume anchors and smooth volume crossfade, foreground video snaps back in under half a second without a single audio gap.",
        ),
        features=(
            ("1.0 Standby Power Optimization", "WebPowerCoordinator suspends hidden WebViews, idle animations, and background wakeups without interrupting audio playback."),
            ("Gapless Background-to-Foreground Recovery", "Fmp4AudioCover ISO-BMFF AAC frame slicing plus smooth volume crossfade restores video in ~0.5s with zero audio drop-out."),
            ("libmpv 4K HDR & Glitch-Free ABR", "Hardware decode whitelist and clean #EXT-X-DISCONTINUITY transitions eliminate resolution-switch corruption."),
            ("Draggable Mini-Player, PiP & Local Resume", "In-app draggable mini-player, system Picture-in-Picture, lock-screen controls, gesture Shorts, offline downloads, and SQLite watch-position resume."),
        ),
        wide_caption="Qflick wide-screen native cinema layout: libmpv 4K hardware playback with crisp controls",
        duo_caption="Mobile discovery and immersive player: Shorts gestures, draggable mini-player, and lock-screen audio controls",
        whisper="Quiet battery life, seamless audio return, and sharp 4K—great players disappear behind the frame.",
    ),
    "en-GB": LocalizedStoryBundle(
        paragraphs=(
            "Qflick is an open-source native HarmonyOS video client combining a clean ArkUI browsing experience—subscriptions, channels, live chat, Shorts, and threaded comments—with the libmpv hardware decoding engine. A verified hardware decode whitelist and clean #EXT-X-DISCONTINUITY handling remove ABR resolution-switch artefacts so 4K HDR streams remain sharp across phone, tablet, and PC.",
            "In 1.0.0, recent optimisations target real-world standby efficiency. The new WebPowerCoordinator pauses hidden WebViews, trims idle animations and timer wakeups, and dramatically reduces standby battery use without affecting active background playback.",
            "For long background audio sessions returning to foreground video, Qflick 1.0 adds Fmp4AudioCover—ISO-BMFF moof/trun AAC frame slicing that keeps every reconstructed HLS .m4s segment fully covered even when audio and video chunks differ in duration (10s vs 5s). Aligned timestamps and gentle volume crossfades bring video straight back with uninterrupted sound.",
        ),
        features=(
            ("1.0 Standby Power Savings", "WebPowerCoordinator pauses hidden WebViews, idle timers, and background rendering while preserving uninterrupted background audio."),
            ("Zero-Gap Foreground Audio Return", "Fmp4AudioCover ISO-BMFF AAC frame slicing and smooth crossfade restore foreground video cleanly with no silent gap."),
            ("libmpv 4K HDR & Clean ABR", "Verified hardware decode whitelist and #EXT-X-DISCONTINUITY signalling prevent visual corruption on quality switches."),
            ("Draggable Mini-Player, PiP & Offline Sync", "Movable in-app mini-player, system PiP, lock-screen controls, gesture Shorts, offline downloads, and local SQLite resume."),
        ),
        wide_caption="Qflick native tablet view: libmpv 4K hardware playback and clean structured layout",
        duo_caption="Phone discovery and playback: gesture Shorts, draggable mini-player, and seamless background audio",
        whisper="Thoughtful power efficiency, uninterrupted sound, and crisp 4K—everything else stays quietly out of the way.",
    ),
    "ja-JP": LocalizedStoryBundle(
        paragraphs=(
            "Qflick はオープンソースの純粋な HarmonyOS ネイティブ動画クライアントです。登録チャンネル、ライブチャット、Shorts、階層コメントをすっきりした ArkUI で構築しつつ、再生エンジンには実績ある libmpv ハードウェアデコードを採用。検証済みデコードホワイトリストと #EXT-X-DISCONTINUITY 制御により、画質自動切替（ABR）時の画面乱れを解消し、4K HDR を滑らかに再生します。",
            "1.0.0 の大きな進化は待機時消費電力の徹底最適化です。新設の WebPowerCoordinator が非表示 WebView の描画や不要な UI アニメーション・タイマー起床を協調停止し、バックグラウンド音声再生を一切妨げずに待機消費電力と発熱を大きく抑えます。",
            "さらに長時間のバックグラウンド音声再生から画面へ戻った際に起きがちだった数秒間の無音問題を解決するため、ISO-BMFF の moof/trun 構造から AAC フレーム単位で再構築する Fmp4AudioCover を実装。音声 10 秒・映像 5 秒のセグメント長差があってもすべての HLS .m4s に完全な音声を敷き詰め、滑らかなクロスフェードで 0.5 秒以内に映像へシームレス復帰します。",
        ),
        features=(
            ("1.0 待機消費電力の大幅削減", "WebPowerCoordinator が非表示 WebView と不要な待機タイマーを停止し、バックグラウンド再生を保ったまま省電力化。"),
            ("無音ゼロのバックグラウンド復帰", "Fmp4AudioCover による ISO-BMFF AAC フレーム再構成と滑らかな音量フェードで、長時間聴取後も音が途切れず映像復帰。"),
            ("libmpv 4K HDR 硬解と画面乱れ防止", "ハードウェアデコードホワイトリストと #EXT-X-DISCONTINUITY 制御で ABR 切替時のブロックノイズを解消。"),
            ("ドラッグミニプレイヤー・PiP・ローカル続き再生", "自由に動かせるアプリ内ミニプレイヤー、システムピクチャーインピクチャー、Shorts、オフライン保存、SQLite 再生位置記憶に対応。"),
        ),
        wide_caption="Qflick 大画面ネイティブ再生 UI：libmpv 4K ハードウェア再生とすっきりしたレイアウト",
        duo_caption="スマホ向け発見フィードと没入再生：Shorts、ドラッグミニプレイヤー、ロック画面再生に対応",
        whisper="静かな省電力、途切れない復帰、澄んだ 4K。優れたプレイヤーは映像と音だけをまっすぐ届けます。",
    ),
    "ko-KR": LocalizedStoryBundle(
        paragraphs=(
            "Qflick은 깔끔한 ArkUI 탐색 흐름(구독, 채널, 라이브 채팅, Shorts, 계층 댓글)과 강력한 libmpv 하드웨어 디코딩 엔진을 결합한 오픈소스 HarmonyOS 네이티브 비디오 클라이언트입니다. 검증된 하드웨어 디코드 화이트리스트와 #EXT-X-DISCONTINUITY 처리를 통해 ABR 화질 전환 시 화면 깨짐을 없애고 4K HDR을 또렷하게 재생합니다.",
            "1.0.0 정식 버전의 핵심 개선은 대기 전력 최적화입니다. 새로 도입된 WebPowerCoordinator가 숨겨진 WebView 렌더링과 불필요한 UI 애니메이션·타이머 깨우기를 멈춰, 백그라운드 오디오 재생에는 전혀 영향을 주지 않으면서 대기 소비 전력과 발열을 크게 낮췄습니다.",
            "긴 백그라운드 청취 후 포그라운드로 돌아올 때 소리가 몇 초간 끊기던 문제도 해결했습니다. ISO-BMFF moof/trun 구조에서 AAC 프레임 단위로 슬라이싱하는 Fmp4AudioCover를 통해 10초 오디오와 5초 비디오 청크가 어긋나도 모든 HLS .m4s 세그먼트가 끊김 없는 오디오를 품으며, 부드러운 볼륨 크로스페이드로 0.5초 내 영상이 자연스럽게 복귀합니다.",
        ),
        features=(
            ("1.0 대기 전력 집중 최적화", "WebPowerCoordinator가 비활성 WebView와 유휴 타이머를 일시 중지해 백그라운드 재생을 유지하면서 배터리를 절약합니다."),
            ("무음 없는 포그라운드 즉각 복귀", "Fmp4AudioCover ISO-BMFF AAC 프레임 슬라이싱과 부드러운 크로스페이드로 복귀 시 소리 끊김을 완전히 제거했습니다."),
            ("libmpv 4K HDR 및 ABR 깨짐 방지", "하드웨어 디코드 화이트리스트와 #EXT-X-DISCONTINUITY 신호로 화질 전환 시 화면 깨짐 없이 부드럽게 재생합니다."),
            ("드래그 미니 플레이어·PiP·로컬 이어보기", "자유롭게 이동하는 인앱 미니 플레이어, 시스템 PiP, 잠금 화면 제어, Shorts, 오프라인 저장, SQLite 재생 위치 복원을 지원합니다."),
        ),
        wide_caption="Qflick 대화면 네이티브 재생 UI: libmpv 4K 하드웨어 디코딩과 정돈된 레이아웃",
        duo_caption="모바일 탐색 피드와 몰입 재생: Shorts 제스처, 드래그 미니 플레이어, 백그라운드 오디오 제어",
        whisper="조용한 배터리, 끊김 없는 복귀, 선명한 4K — 좋은 플레이어는 화면과 소리만 오롯이 남깁니다.",
    ),
    "fr-FR": LocalizedStoryBundle(
        paragraphs=(
            "Qflick est un client vidéo natif open source pour HarmonyOS qui allie une interface ArkUI épurée (abonnements, chaînes, chat en direct, Shorts et commentaires) au moteur matériel libmpv. Une liste blanche de décodage matériel et une signalisation #EXT-X-DISCONTINUITY propre suppriment les artefacts lors des changements de qualité ABR, même en 4K HDR.",
            "Pour la version 1.0.0, l'accent a été mis sur l'autonomie en veille. Le nouveau WebPowerCoordinator met en pause les WebViews masquées, supprime les réveils d'animations et de minuteurs inactifs, et réduit fortement la consommation sans jamais interrompre l'audio en arrière-plan.",
            "Pour éliminer les silences de plusieurs secondes au retour d'une longue écoute en arrière-plan, Qflick 1.0 introduit Fmp4AudioCover : un découpage AAC au niveau trame sur les boîtes ISO-BMFF moof/trun qui garantit une piste audio complète sur chaque segment HLS .m4s malgré des durées audio/vidéo différentes (10 s vs 5 s). L'image revient en moins d'une demi-seconde avec un fondu sonore parfaitement continu.",
        ),
        features=(
            ("Veille optimisée en 1.0", "WebPowerCoordinator suspend WebViews cachées, animations inactives et réveils inutiles sans affecter l'audio en arrière-plan."),
            ("Retour audio-vidéo sans silence", "Le découpage AAC ISO-BMFF Fmp4AudioCover et le fondu doux rétablissent la vidéo en ~0,5 s sans coupure sonore."),
            ("4K HDR libmpv et ABR sans artefacts", "Liste blanche de décodage matériel et transitions #EXT-X-DISCONTINUITY propres contre la corruption d'image."),
            ("Mini-lecteur déplaçable, PiP et reprise locale", "Mini-lecteur glissable, image dans l'image système, commandes écran verrouillé, Shorts, téléchargements hors ligne et reprise SQLite."),
        ),
        wide_caption="Interface grand écran Qflick : décodage matériel 4K libmpv et mise en page claire",
        duo_caption="Découverte mobile et lecture immersive : Shorts gestuels, mini-lecteur déplaçable et contrôle audio verrouillé",
        whisper="Sobriété en veille, retour sans silence et 4K limpide : le bon lecteur s'efface devant l'image et le son.",
    ),
    "de-DE": LocalizedStoryBundle(
        paragraphs=(
            "Qflick ist ein quelloffener, nativer HarmonyOS-Video-Client, der eine ruhige ArkUI-Oberfläche (Abos, Kanäle, Live-Chat, Shorts und Kommentare) mit der Hardware-Engine libmpv verbindet. Eine geprüfte Hardware-Decode-Whitelist und sauberes #EXT-X-DISCONTINUITY-Signaling beseitigen Bildfehler bei ABR-Qualitätswechseln für gestochen scharfes 4K HDR.",
            "Mit Version 1.0.0 stand die Standby-Effizienz im Mittelpunkt. Der neue WebPowerCoordinator pausiert verdeckte WebViews, entfernt unnötige Leerlauf-Animationen und Timer-Wakeups und senkt den Ruheverbrauch spürbar — ohne die aktive Hintergrund-Audiowiedergabe anzutasten.",
            "Gegen mehrsekündige Tonaussetzer bei der Rückkehr aus langem Hintergrundaudio führt Qflick 1.0 Fmp4AudioCover ein: ISO-BMFF-moof/trun-AAC-Frame-Slicing sorgt dafür, dass jedes rekonstruierte HLS-.m4s-Segment trotz unterschiedlicher Audio-/Videolängen (10 s vs. 5 s) vollständig vertont bleibt. Mit abgestimmten Zeitmarken und sanftem Crossfade erscheint das Bild in unter einer halben Sekunde ohne Tonlücke.",
        ),
        features=(
            ("1.0 Standby-Energieoptimierung", "WebPowerCoordinator pausiert versteckte WebViews und Leerlauf-Timer — deutlich weniger Akkuverbrauch bei unverändertem Hintergrundaudio."),
            ("Lückenlose Rückkehr ins Vordergrundbild", "Fmp4AudioCover (ISO-BMFF AAC-Slicing) und weiches Lautstärke-Crossfade bringen das Video in ~0,5 s ohne Tonpause zurück."),
            ("libmpv 4K HDR & fehlerfreies ABR", "Hardware-Decode-Whitelist und saubere #EXT-X-DISCONTINUITY-Übergänge verhindern Artefakte beim Auflösungswechsel."),
            ("Beweglicher Mini-Player, PiP & SQLite-Fortsetzung", "Frei ziehbarer Mini-Player, System-Bild-in-Bild, Sperrbildschirm-Steuerung, Shorts, Offline-Downloads und lokale Fortsetzung."),
        ),
        wide_caption="Qflick Großbild-Oberfläche: libmpv 4K-Hardwarewiedergabe mit klarer Struktur",
        duo_caption="Mobiles Entdecken & Player: Gesten-Shorts, beweglicher Mini-Player und nahtloses Hintergrundaudio",
        whisper="Sparsam im Standby, unterbrechungsfrei beim Zurückkehren und messerscharf in 4K — mehr braucht ein guter Player nicht.",
    ),
    "es-ES": LocalizedStoryBundle(
        paragraphs=(
            "Qflick es un cliente de vídeo nativo y abierto para HarmonyOS que combina una interfaz ArkUI limpia (suscripciones, canales, chat en directo, Shorts y comentarios) con el motor hardware libmpv. Su lista blanca de decodificación y la señalización #EXT-X-DISCONTINUITY eliminan los píxeles corruptos en cambios de calidad ABR para ofrecer un 4K HDR impecable.",
            "En la versión 1.0.0, las mejoras clave reducen drásticamente el consumo en reposo. El nuevo WebPowerCoordinator pausa WebViews ocultas y detiene animaciones y temporizadores inactivos sin interrumpir jamás el audio en segundo plano.",
            "Para acabar con los silencios de varios segundos al regresar desde largas sesiones de audio en segundo plano, Qflick 1.0 estrena Fmp4AudioCover: segmentación de tramas AAC sobre ISO-BMFF moof/trun que asegura cobertura de audio completa en cada fragmento HLS .m4s incluso cuando audio y vídeo duran distinto (10 s frente a 5 s). El vídeo regresa en medio segundo con fundido suave y sin cortes.",
        ),
        features=(
            ("Ahorro de energía en reposo 1.0", "WebPowerCoordinator pausa WebViews ocultas y despertares inactivos reduciendo consumo sin afectar el audio en segundo plano."),
            ("Regreso instantáneo sin cortes de audio", "Fmp4AudioCover (corte de tramas AAC ISO-BMFF) y fundido de volumen recuperan el vídeo en ~0,5 s sin silencios."),
            ("4K HDR con libmpv y ABR sin fallos", "Lista blanca de decodificación por hardware y transiciones #EXT-X-DISCONTINUITY limpias sin corrupción de imagen."),
            ("Minirreproductor arrastrable, PiP y reanudación local", "Minirreproductor flotante dentro de la app, PiP del sistema, controles en pantalla bloqueada, Shorts, descargas offline y SQLite."),
        ),
        wide_caption="Vista panorámica nativa de Qflick: reproducción 4K por hardware con libmpv",
        duo_caption="Exploración y reproducción móvil: Shorts gestuales, minirreproductor arrastrable y control en segundo plano",
        whisper="Consumo discreto, regreso sin silencios y 4K nítido: un gran reproductor cede todo el protagonismo a la pantalla.",
    ),
    "es-419": LocalizedStoryBundle(
        paragraphs=(
            "Qflick es un cliente de video nativo open source para HarmonyOS que une una interfaz ArkUI limpia (suscripciones, canales, chat en vivo, Shorts y comentarios) con el motor por hardware libmpv. Su lista blanca de decodificación y el manejo de #EXT-X-DISCONTINUITY eliminan distorsiones al cambiar de resolución ABR, manteniendo el 4K HDR siempre nítido.",
            "En 1.0.0, las optimizaciones más recientes apuntaron al consumo en reposo. WebPowerCoordinator pausa WebViews ocultas y elimina animaciones y temporizadores ociosos, cuidando la batería sin afectar la reproducción de audio en segundo plano.",
            "Para resolver los silencios de varios segundos al volver desde audio en segundo plano, Qflick 1.0 incorpora Fmp4AudioCover: recorte de tramas AAC sobre ISO-BMFF moof/trun que mantiene el audio continuo en cada segmento HLS .m4s aunque audio y video tengan duraciones distintas (10 s vs 5 s). El video vuelve en medio segundo con transición suave y sin cortes.",
        ),
        features=(
            ("Optimización de reposo 1.0", "WebPowerCoordinator suspende WebViews ocultas y procesos ociosos sin interrumpir el audio en segundo plano."),
            ("Regreso continuo desde segundo plano", "Fmp4AudioCover y fundido suave de volumen restauran el video en ~0.5 s sin silencios."),
            ("libmpv 4K HDR y ABR sin artefactos", "Lista blanca de decodificación por hardware y cambios #EXT-X-DISCONTINUITY limpios sin imagen dañada."),
            ("Minirreproductor arrastrable, PiP y guardado local", "Minirreproductor movible, PiP del sistema, controles de pantalla bloqueada, Shorts, descargas sin conexión y SQLite."),
        ),
        wide_caption="Interfaz nativa de pantalla grande en Qflick: reproducción 4K con libmpv",
        duo_caption="Descubrimiento y reproductor móvil: Shorts con gestos, minirreproductor arrastrable y audio de fondo",
        whisper="Ahorro real en reposo, regreso sin silencios y 4K puro: el buen reproductor deja brillar el contenido.",
    ),
    "it-IT": LocalizedStoryBundle(
        paragraphs=(
            "Qflick è un client video nativo open source per HarmonyOS che abbina un'interfaccia ArkUI pulita (iscrizioni, canali, chat live, Shorts e commenti) al motore hardware libmpv. La whitelist di decodifica hardware e la gestione #EXT-X-DISCONTINUITY eliminano artefatti nei cambi di risoluzione ABR, mantenendo il 4K HDR fluido e nitido.",
            "Con la 1.0.0 arrivano ottimizzazioni profonde per lo standby: il nuovo WebPowerCoordinator mette in pausa le WebView nascoste e rimuove animazioni e timer inattivi, riducendo drasticamente i consumi senza mai toccare l'audio in background.",
            "Per eliminare i vuoti audio al ritorno dall'ascolto prolungato in background, Qflick 1.0 introduce Fmp4AudioCover: slicing dei frame AAC ISO-BMFF moof/trun che garantisce copertura audio completa in ogni segmento HLS .m4s anche con durate audio/video diverse (10 s contro 5 s). Il video riprende in mezzo secondo con crossfade morbido e audio continuo.",
        ),
        features=(
            ("Risparmio energetico in standby 1.0", "WebPowerCoordinator sospende WebView nascoste e timer inattivi preservando l'audio in background."),
            ("Ritorno in primo piano senza vuoti audio", "Fmp4AudioCover (slicing AAC ISO-BMFF) e crossfade fluido ripristinano il video in ~0,5 s senza silenzi."),
            ("libmpv 4K HDR e ABR senza distorsioni", "Whitelist hardware e segnalazione #EXT-X-DISCONTINUITY pulita eliminano artefatti ai cambi qualità."),
            ("Mini-player trascinabile, PiP e ripresa locale", "Mini-player mobile, Picture-in-Picture di sistema, controlli lock-screen, Shorts, download offline e cronologia SQLite."),
        ),
        wide_caption="Layout tablet nativo di Qflick: riproduzione hardware 4K libmpv e interfaccia ordinata",
        duo_caption="Esperienza mobile Qflick: Shorts gestuali, mini-player trascinabile e audio in background",
        whisper="Consumi minimi, audio sempre presente e 4K nitido: un grande player lascia spazio solo a immagini e suono.",
    ),
    "nl-NL": LocalizedStoryBundle(
        paragraphs=(
            "Qflick is een open-source native HarmonyOS-videoclient die een rustige ArkUI-interface (abonnementen, kanalen, livechat, Shorts en reacties) koppelt aan de libmpv-hardwaredecoder. Een gecontroleerde hardware-whitelist en nette #EXT-X-DISCONTINUITY-signalering voorkomen beeldverstoring bij ABR-kwaliteitswissels in 4K HDR.",
            "In 1.0.0 ligt de nadruk op energiezuinigheid in stand-by. De nieuwe WebPowerCoordinator pauzeert verborgen WebViews en schakelt overbodige animaties en timers uit, zodat de accu merkbaar langer meegaat zonder achtergrondaudio te onderbreken.",
            "Om secondenlange stiltes bij terugkeer uit lange achtergrondaudio op te lossen, introduceert Qflick 1.0 Fmp4AudioCover: ISO-BMFF moof/trun AAC-frameslicing zorgt dat elk herbouwd HLS-.m4s-segment volledig geluid bevat ondanks ongelijke segmentlengtes (10 s vs. 5 s). Beeld keert binnen een halve seconde naadloos terug.",
        ),
        features=(
            ("1.0 Stand-by energieoptimalisatie", "WebPowerCoordinator pauzeert verborgen WebViews en inactieve timers zonder achtergrondaudio te raken."),
            ("Terugkeer zonder audiostilte", "Fmp4AudioCover ISO-BMFF AAC-slicing en vloeiende crossfade herstellen beeld in ~0,5 s met continu geluid."),
            ("libmpv 4K HDR & storingsvrije ABR", "Hardware-whitelist en zuivere #EXT-X-DISCONTINUITY-overgangen voorkomen blokvorming bij resolutiewissels."),
            ("Versleepbare minispeler, PiP & lokale hervatting", "Verplaatsbare minispeler, systeem-PiP, vergrendelschermbediening, Shorts, offline downloads en SQLite-hervatting."),
        ),
        wide_caption="Qflick breedbeeldweergave: libmpv 4K-hardwareweergave met strakke indeling",
        duo_caption="Mobiele feed en speler: Shorts-gebaren, versleepbare minispeler en vloeiende achtergrondaudio",
        whisper="Zuinig in rust, ononderbroken geluid en scherp 4K — een goede speler verdwijnt achter de film.",
    ),
    "pt-PT": LocalizedStoryBundle(
        paragraphs=(
            "O Qflick é um cliente de vídeo nativo open-source para HarmonyOS que combina uma interface ArkUI limpa (subscrições, canais, chat em direto, Shorts e comentários) com o motor de descodificação por hardware libmpv. A lista de descodificação verificada e a sinalização #EXT-X-DISCONTINUITY eliminam artefactos nas mudanças de resolução ABR em 4K HDR.",
            "Na versão 1.0.0, o foco recaiu na eficiência em espera. O novo WebPowerCoordinator suspende WebViews ocultas e remove animações e temporizadores inativos, reduzindo fortemente o consumo sem nunca afetar o áudio em segundo plano.",
            "Para resolver pausas silenciosas ao voltar de longas sessões em segundo plano, o Qflick 1.0 introduz o Fmp4AudioCover: corte de tramas AAC ISO-BMFF moof/trun que cobre integralmente cada segmento HLS .m4s mesmo com durações diferentes entre áudio e vídeo (10 s vs 5 s). O vídeo regressa em meio segundo sem qualquer corte de som.",
        ),
        features=(
            ("Poupança em espera 1.0", "O WebPowerCoordinator pausa WebViews ocultas e despertares ociosos preservando o áudio em segundo plano."),
            ("Regresso imediato sem falhas de som", "Fmp4AudioCover e transição suave de volume restauram o vídeo em ~0,5 s sem silêncios."),
            ("4K HDR libmpv e ABR limpo", "Lista branca de hardware e transições #EXT-X-DISCONTINUITY eliminam corrupção ao mudar de qualidade."),
            ("Minileitor arrastável, PiP e retoma local", "Minileitor flutuante, PiP de sistema, controlos no ecrã bloqueado, Shorts, transferências offline e SQLite."),
        ),
        wide_caption="Vista nativa em ecrã amplo do Qflick: reprodução 4K por hardware com libmpv",
        duo_caption="Exploração e reprodução móvel: Shorts gestuais, minileitor arrastável e áudio em segundo plano",
        whisper="Eficiência silenciosa, som sem interrupções e 4K cristalino — um bom leitor deixa brilhar apenas o vídeo.",
    ),
    "pt-BR": LocalizedStoryBundle(
        paragraphs=(
            "O Qflick é um cliente de vídeo nativo open source para HarmonyOS que combina interface ArkUI limpa (inscrições, canais, chat ao vivo, Shorts e comentários) com decodificação por hardware via libmpv. A whitelist de hardware e a sinalização #EXT-X-DISCONTINUITY eliminam borrões nas trocas de qualidade ABR em 4K HDR.",
            "No lançamento 1.0.0, o destaque foi a economia de energia em espera. O novo WebPowerCoordinator pausa WebViews ocultas e desativa animações e timers ociosos, derrubando o consumo em standby sem interromper o áudio em segundo plano.",
            "Para acabar com os segundos de silêncio ao voltar de longas reproduções em segundo plano, o Qflick 1.0 traz o Fmp4AudioCover: fatiamento de quadros AAC ISO-BMFF moof/trun que garante áudio contínuo em cada segmento HLS .m4s mesmo com blocos de duração diferente (10 s vs 5 s). A imagem volta em meio segundo sem cortes.",
        ),
        features=(
            ("Economia de energia em espera 1.0", "WebPowerCoordinator pausa WebViews ocultas e timers ociosos mantendo o áudio em segundo plano intacto."),
            ("Retorno ao vídeo sem corte de áudio", "Fmp4AudioCover e crossfade suave de volume devolvem a imagem em ~0,5 s sem silêncio."),
            ("libmpv 4K HDR e ABR sem artefatos", "Whitelist de hardware e transições #EXT-X-DISCONTINUITY limpas evitam tela corrompida."),
            ("Miniplayer arrastável, PiP e retomada local", "Miniplayer móvel no app, PiP do sistema, controles na tela de bloqueio, Shorts, downloads offline e SQLite."),
        ),
        wide_caption="Interface widescreen nativa do Qflick: reprodução 4K por hardware com libmpv",
        duo_caption="Experiência mobile do Qflick: Shorts por gestos, miniplayer arrastável e áudio em segundo plano",
        whisper="Economia real em espera, som contínuo ao voltar e 4K nítido — o bom player deixa só a história na tela.",
    ),
    "ar": LocalizedStoryBundle(
        paragraphs=(
            "يجمع Qflick، عميل الفيديو المفتوح المصدر والأصلي لنظام HarmonyOS، بين واجهة ArkUI هادئة للاشتراكات والقنوات والبث المباشر وShorts والتعليقات، وبين محرك libmpv لفك التشفير العتادي بدقة 4K HDR. وبفضل القائمة البيضاء لفك التشفير العتادي وإشارات #EXT-X-DISCONTINUITY الدقيقة، تختفي تشوّهات الصورة عند تبديل الجودة التلقائي ABR.",
            "في الإصدار 1.0.0 ركّزت التحديثات على كفاءة البطارية في وضع الاستعداد؛ إذ يوقف منسّق WebPowerCoordinator الجديد عروض الويب المخفية والحركات والمؤقتات الخاملة تلقائياً لخفض الاستهلاك والحرارة دون المساس بتشغيل الصوت في الخلفية.",
            "ولحل مشكلة انقطاع الصوت لثوانٍ عند العودة من الاستماع الطويل في الخلفية إلى الفيديو، يقدّم Qflick 1.0 تقنية Fmp4AudioCover لتقطيع إطارات AAC على مستوى ISO-BMFF moof/trun بحيث يغطي الصوت كل جزء HLS .m4s بالكامل حتى مع اختلاف طول مقاطع الصوت والفيديو (10 ثوانٍ مقابل 5 ثوانٍ)، لتعود الصورة خلال نصف ثانية بصوت متصل تماماً.",
        ),
        features=(
            ("خفض استهلاك الاستعداد في 1.0", "يوقف WebPowerCoordinator عروض الويب المخفية والمؤقتات الخاملة لتوفير البطارية دون التأثير على تشغيل الخلفية."),
            ("عودة فورية من الخلفية بلا صمت", "تقطيع إطارات AAC عبر Fmp4AudioCover مع تلاشي صوتي سلس يعيد الفيديو خلال ~0.5 ثانية بلا انقطاع."),
            ("فك تشفير libmpv 4K HDR بلا تشوّه ABR", "قائمة بيضاء عتادية وإشارات #EXT-X-DISCONTINUITY دقيقة تمنع تكسّر الصورة عند تغيّر الدقة."),
            ("مشغّل مصغّر قابل للسحب وPiP واستئناف محلي", "مشغّل مصغّر متحرك، صورة داخل صورة، تحكم من شاشة القفل، Shorts، تنزيل للعرض دون إنترنت وحفظ الموضع عبر SQLite."),
        ),
        wide_caption="واجهة Qflick الأصلية للشاشات الكبيرة: تشغيل 4K عتادي عبر libmpv وتنظيم واضح",
        duo_caption="تجربة الهاتف في Qflick: إيماءات Shorts والمشغّل المصغّر القابل للسحب والتحكم الصوتي من شاشة القفل",
        whisper="توفير هادئ للطاقة، عودة متصلة بلا صمت، و4K فائق النقاء — المشغّل الجيد يترك المسرح للصورة والصوت.",
    ),
    "id-ID": LocalizedStoryBundle(
        paragraphs=(
            "Qflick adalah klien video native open-source untuk HarmonyOS yang memadukan tampilan ArkUI rapi (langganan, kanal, obrolan langsung, Shorts, dan komentar) dengan mesin dekode perangkat keras libmpv. Daftar putih dekode hardware dan penandaan #EXT-X-DISCONTINUITY menghilangkan gambar pecah saat perpindahan kualitas ABR di 4K HDR.",
            "Pada rilis 1.0.0, pembaruan besar berfokus pada efisiensi daya siaga. WebPowerCoordinator terbaru menjeda WebView tersembunyi serta menghentikan animasi dan timer menganggur agar konsumsi baterai turun drastis tanpa mengganggu pemutaran audio latar belakang.",
            "Untuk mengatasi jeda hening beberapa detik saat kembali dari pemutaran audio latar panjang ke video, Qflick 1.0 menghadirkan Fmp4AudioCover—pemotongan frame AAC ISO-BMFF moof/trun agar setiap segmen HLS .m4s terisi audio penuh meski durasi segmen audio dan video berbeda (10 dtk vs 5 dtk). Video kembali dalam setengah detik tanpa suara terputus.",
        ),
        features=(
            ("Optimalisasi Daya Siaga 1.0", "WebPowerCoordinator menjeda WebView tersembunyi dan timer menganggur tanpa mengganggu audio latar belakang."),
            ("Kembali ke Video Tanpa Jeda Suara", "Fmp4AudioCover dan crossfade volume halus memulihkan tampilan video dalam ~0,5 detik tanpa hening."),
            ("libmpv 4K HDR & ABR Bebas Artefak", "Whitelist dekode perangkat keras dan transisi #EXT-X-DISCONTINUITY mencegah gambar rusak saat ganti resolusi."),
            ("Mini-Player Geser, PiP & Lanjut Lokal", "Mini-player yang bisa diseret, Picture-in-Picture sistem, kontrol layar kunci, Shorts, unduhan offline, dan SQLite."),
        ),
        wide_caption="Tampilan layar lebar native Qflick: pemutaran hardware 4K libmpv yang rapi",
        duo_caption="Pengalaman ponsel Qflick: gestur Shorts, mini-player geser, dan kontrol audio latar belakang",
        whisper="Hemat baterai saat siaga, kembali tanpa hening, dan 4K tajam — pemutar terbaik membiarkan tayangan jadi bintangnya.",
    ),
    "vi-VN": LocalizedStoryBundle(
        paragraphs=(
            "Qflick là ứng dụng video gốc mã nguồn mở cho HarmonyOS kết hợp giao diện ArkUI gọn gàng (kênh đăng ký, livestream chat, Shorts và bình luận phân tầng) với lõi giải mã phần cứng libmpv. Danh sách trắng giải mã phần cứng cùng tín hiệu #EXT-X-DISCONTINUITY sạch sẽ giúp loại bỏ hiện tượng vỡ hình khi chuyển độ phân giải ABR trên nội dung 4K HDR.",
            "Ở phiên bản 1.0.0, bản tối ưu trọng tâm nhắm vào điện năng chế độ chờ. WebPowerCoordinator mới tự động tạm dừng các WebView ẩn, loại bỏ hoạt ảnh và bộ hẹn giờ nhàn rỗi, giúp giảm mạnh hao pin mà không hề ảnh hưởng tới phát âm thanh nền.",
            "Để chấm dứt tình trạng mất tiếng vài giây khi quay lại màn hình sau thời gian dài nghe nền, Qflick 1.0 bổ sung Fmp4AudioCover — cắt khung AAC theo cấu trúc ISO-BMFF moof/trun giúp mọi phân đoạn HLS .m4s luôn phủ đủ âm thanh dù độ dài gói âm thanh và hình ảnh khác nhau (10 giây so với 5 giây). Hình ảnh trở lại chỉ sau nửa giây, âm thanh liền mạch hoàn toàn.",
        ),
        features=(
            ("Tối ưu pin chờ 1.0", "WebPowerCoordinator tạm dừng WebView ẩn và bộ đếm nhàn rỗi, tiết kiệm pin tối đa mà không ảnh hưởng phát nền."),
            ("Quay lại màn hình không ngắt tiếng", "Fmp4AudioCover cắt khung AAC ISO-BMFF kết hợp chuyển âm mượt khôi phục video trong ~0,5 giây không khoảng lặng."),
            ("libmpv 4K HDR & chống vỡ hình ABR", "Danh sách trắng phần cứng và chuyển tiếp #EXT-X-DISCONTINUITY mượt mà loại bỏ lỗi nhòe hình khi đổi độ phân giải."),
            ("Trình phát thu nhỏ kéo thả, PiP & lưu vị trí", "Mini-player kéo tự do, PiP hệ thống, điều khiển màn hình khóa, cử chỉ Shorts, tải ngoại tuyến và tiếp tục qua SQLite."),
        ),
        wide_caption="Giao diện màn hình lớn gốc của Qflick: phát 4K phần cứng libmpv sắc nét",
        duo_caption="Trải nghiệm di động Qflick: cử chỉ Shorts, mini-player kéo thả và phát âm thanh nền mượt mà",
        whisper="Tiết kiệm pin thầm lặng, âm thanh không đứt quãng và 4K trong trẻo — trình phát tốt chỉ giữ lại trọn vẹn khung hình.",
    ),
    "th-TH": LocalizedStoryBundle(
        paragraphs=(
            "Qflick คือไคลเอนต์วิดีโอเนทีฟโอเพนซอร์สสำหรับ HarmonyOS ที่ผสานหน้าตา ArkUI สะอาดตา (การติดตาม ช่อง แชตไลฟ์ Shorts และคอมเมนต์) เข้ากับเอนจินถอดรหัสฮาร์ดแวร์ libmpv พร้อมรายการอนุญาตฮาร์ดแวร์และการจัดการ #EXT-X-DISCONTINUITY เพื่อขจัดปัญหาภาพแตกเวลาปรับความละเอียดอัตโนมัติ ABR บนความคมชัด 4K HDR",
            "ในเวอร์ชัน 1.0.0 มีการปรับปรุงพลังงานขณะสแตนด์บายครั้งใหญ่ด้วย WebPowerCoordinator ที่หยุดเรนเดอร์ WebView ที่ซ่อนอยู่และตัดแอนิเมชันกับตัวจับเวลาที่ว่างงาน ช่วยประหยัดแบตเตอรี่และลดความร้อนโดยไม่กระทบการฟังเสียงพื้นหลัง",
            "เพื่อแก้ปัญหาเสียงหายหลายวินาทีเมื่อกลับจากการฟังพื้นหลังเป็นเวลานานเข้าสู่หน้าจอวิดีโอ Qflick 1.0 เพิ่ม Fmp4AudioCover ที่ตัดแบ่งเฟรม AAC ระดับ ISO-BMFF moof/trun ให้ทุกเซกเมนต์ HLS .m4s มีเสียงครบถ้วนแม้ความยาวชิ้นส่วนเสียงและภาพไม่เท่ากัน (10 วินาทีเทียบ 5 วินาที) ทำให้ภาพกลับมาในครึ่งวินาทีโดยเสียงไม่ขาดตอน",
        ),
        features=(
            ("ประหยัดพลังงานสแตนด์บายรุ่น 1.0", "WebPowerCoordinator พัก WebView ที่ซ่อนและตัวจับเวลาที่ไม่ได้ใช้ ลดกินแบตโดยไม่กระทบการเล่นเสียงพื้นหลัง"),
            ("กลับจากพื้นหลังไร้ช่วงเสียงเงียบ", "Fmp4AudioCover ตัดเฟรม AAC ระดับ ISO-BMFF พร้อมเฟดเสียงนุ่มนวล คืนภาพใน ~0.5 วินาทีโดยเสียงต่อเนื่อง"),
            ("libmpv 4K HDR และแก้ภาพแตก ABR", "รายการอนุญาตฮาร์ดแวร์และ #EXT-X-DISCONTINUITY ที่แม่นยำ ช่วยให้เปลี่ยนความละเอียดได้เนียนไร้ภาพเสีย"),
            ("มินิเพลเยอร์ลากได้ PiP และจำตำแหน่งในเครื่อง", "รองรับมินิเพลเยอร์ลากอิสระ PiP ระบบ การควบคุมหน้าจอล็อก Shorts ดาวน์โหลดออฟไลน์ และจำเวลาเล่นด้วย SQLite"),
        ),
        wide_caption="หน้าจอใหญ่เนทีฟของ Qflick: ถอดรหัส 4K ฮาร์ดแวร์ด้วย libmpv อย่างคมชัด",
        duo_caption="ประสบการณ์มือถือของ Qflick: ปัดดู Shorts มินิเพลเยอร์ลากได้ และคุมเสียงพื้นหลังลื่นไหล",
        whisper="ประหยัดพลังงานอย่างเงียบเชียบ เสียงไม่สะดุดตอนสลับกลับ และภาพ 4K คมชัด — แอปเล่นวิดีโอที่ดีให้คุณโฟกัสแค่เนื้อหา",
    ),
    "ms-MY": LocalizedStoryBundle(
        paragraphs=(
            "Qflick ialah klien video natif sumber terbuka untuk HarmonyOS yang menggabungkan antara muka ArkUI kemas (langganan, saluran, sembang langsung, Shorts dan komen) dengan enjin dekod perkakasan libmpv. Senarai putih dekod perkakasan dan isyarat #EXT-X-DISCONTINUITY menghapuskan kerosakan imej ketika penukaran kualiti ABR pada 4K HDR.",
            "Dalam versi 1.0.0, penambahbaikan utama menumpukan penjimatan kuasa sedia. WebPowerCoordinator baharu menjeda WebView tersembunyi serta menghentikan animasi dan pemasa terbiar agar bateri jauh lebih jimat tanpa mengganggu main balik audio latar belakang.",
            "Bagi menyelesaikan masalah audio terputus beberapa saat apabila kembali daripada audio latar panjang ke skrin video, Qflick 1.0 memperkenalkan Fmp4AudioCover — penghirisan bingkai AAC ISO-BMFF moof/trun yang memastikan setiap segmen HLS .m4s mempunyai liputan audio penuh walaupun tempoh audio dan video berbeza (10 saat vs 5 saat). Video kembali dalam setengah saat tanpa henti bunyi.",
        ),
        features=(
            ("Penjimatan Kuasa Sedia 1.0", "WebPowerCoordinator menjeda WebView tersembunyi dan pemasa terbiar tanpa menjejaskan audio latar belakang."),
            ("Kembali ke Video Tanpa Senyap", "Fmp4AudioCover dan peralihan kelantangan lembut memulihkan video dalam ~0.5 saat tanpa gangguan bunyi."),
            ("libmpv 4K HDR & ABR Bersih", "Senarai putih perkakasan dan peralihan #EXT-X-DISCONTINUITY mengelakkan gambar rosak ketika tukar resolusi."),
            ("Pemain Mini Seret, PiP & Sambung Tempatan", "Pemain mini boleh seret, PiP sistem, kawalan skrin kunci, Shorts, muat turun luar talian dan sambungan SQLite."),
        ),
        wide_caption="Paparan skrin lebar natif Qflick: main balik 4K perkakasan libmpv yang kemas",
        duo_caption="Pengalaman mudah alih Qflick: gerak isyarat Shorts, pemain mini boleh seret dan audio latar lancar",
        whisper="Jimat kuasa tanpa gangguan, audio bersambung lancar dan 4K tajam — pemain hebat memberi ruang penuh kepada tayangan.",
    ),
    "fil-PH": LocalizedStoryBundle(
        paragraphs=(
            "Ang Qflick ay isang open-source na native HarmonyOS video client na pinagsasama ang malinis na ArkUI browsing (mga subscription, channel, live chat, Shorts, at komento) at ang libmpv hardware decoding engine. Tinatanggal ng hardware decode whitelist at malinis na #EXT-X-DISCONTINUITY ang pixel corruption sa pagpalit ng ABR resolution para sa malinaw na 4K HDR.",
            "Sa 1.0.0, nakatuon ang bagong pag-optimize sa tipid-baterya kapag standby. Pinapahinto ng WebPowerCoordinator ang mga nakatagong WebView at hindi ginagamit na animation at timer nang hindi naaapektuhan ang background audio playback.",
            "Upang lutasin ang ilang segundong pagkawala ng tunog kapag bumabalik sa video mula sa matagal na background audio, ipinakilala ng Qflick 1.0 ang Fmp4AudioCover—ISO-BMFF moof/trun AAC frame slicing na tinitiyak na may kumpletong audio ang bawat HLS .m4s segment kahit magkaiba ang haba ng audio at video chunk (10s vs 5s). Bumabalik ang video sa wala pang kalahating segundo nang tuloy-tuloy ang tunog.",
        ),
        features=(
            ("1.0 Pagtitipid sa Standby Power", "Pinapahinto ng WebPowerCoordinator ang nakatagong WebView at idle timer nang hindi naaantala ang background audio."),
            ("Walang Putol na Pagbalik sa Video", "Ibinabalik ng Fmp4AudioCover at banayad na volume crossfade ang video sa ~0.5s nang walang katahimikan."),
            ("libmpv 4K HDR at Malinaw na ABR", "Pinipigilan ng hardware whitelist at #EXT-X-DISCONTINUITY ang pagkabasag ng larawan sa pagpalit ng kalidad."),
            ("Draggable Mini-Player, PiP at Local Resume", "Naililipat na mini-player, system PiP, lock-screen controls, Shorts gestures, offline download, at SQLite resume."),
        ),
        wide_caption="Wide-screen native view ng Qflick: libmpv 4K hardware playback na may malinis na layout",
        duo_caption="Mobile experience ng Qflick: Shorts gestures, draggable mini-player, at tuloy-tuloy na background audio",
        whisper="Matipid sa standby, walang patid na tunog, at malinaw na 4K — hinahayaan ng mahusay na player na umangat ang palabas.",
    ),
    "sw": LocalizedStoryBundle(
        paragraphs=(
            "Qflick ni programu huria ya video ya asili kwa HarmonyOS inayounganisha muundo safi wa ArkUI (usajili, chaneli, gumzo la moja kwa moja, Shorts na maoni) na injini ya maunzi ya libmpv. Orodha salama ya ufafanuzi wa maunzi na #EXT-X-DISCONTINUITY huondoa uharibifu wa picha wakati ubora wa ABR unapobadilika kwenye 4K HDR.",
            "Katika toleo la 1.0.0, uboreshaji mkuu umelenga kupunguza matumizi ya betri wakati wa kusubiri. WebPowerCoordinator husimamisha WebView zilizofichwa na michoro au saa zisizotumika bila kuathiri uchezaji wa sauti nyuma ya pazia.",
            "Ili kumaliza ukimya wa sekunde kadhaa unaporejea kutoka sauti ya nyuma hadi video, Qflick 1.0 inaleta Fmp4AudioCover — ukataji wa fremu za AAC za ISO-BMFF moof/trun unaohakikisha kila kipande cha HLS .m4s kina sauti kamili hata kama urefu wa vipande vya sauti na video unatofautiana (sekunde 10 dhidi ya 5). Video hurejea chini ya nusu sekunde bila kukata sauti.",
        ),
        features=(
            ("Uokoaji wa Nishati wa 1.0", "WebPowerCoordinator husimamisha WebView zilizofichwa na vipima muda bila kuvuruga sauti ya nyuma."),
            ("Kurejea Bila Ukimya wa Sauti", "Fmp4AudioCover na mpito laini wa sauti hurejesha video kwa takriban sekunde 0.5 bila kukatika."),
            ("libmpv 4K HDR & ABR Safi", "Orodha ya maunzi na #EXT-X-DISCONTINUITY huzuia picha kuharibika ubora unapobadilika."),
            ("Kichezaji Kidogo, PiP & Kuendelea Ndani", "Kichezaji kidogo kinachoburutwa, PiP ya mfumo, vidhibiti vya skrini iliyofungwa, Shorts, upakuaji na SQLite."),
        ),
        wide_caption="Mwonekano mpana wa asili wa Qflick: uchezaji wa maunzi wa 4K kupitia libmpv",
        duo_caption="Matumizi ya simu ya Qflick: ishara za Shorts, kichezaji kidogo kinachoburutwa na sauti ya nyuma",
        whisper="Uokoaji tulivu wa betri, sauti isiyokatika na 4K safi — kichezaji bora hukupa taswira na sauti pekee.",
    ),
    "ru-RU": LocalizedStoryBundle(
        paragraphs=(
            "Qflick — открытый нативный видеоклиент для HarmonyOS, объединяющий чистый интерфейс ArkUI (подписки, каналы, чат трансляций, Shorts и ветки комментариев) с аппаратным движком libmpv. Белый список аппаратного декодирования и корректная сигнализация #EXT-X-DISCONTINUITY устраняют артефакты при переключении качества ABR в 4K HDR.",
            "В версии 1.0.0 ключевые доработки направлены на энергопотребление в простое. Новый WebPowerCoordinator ставит на паузу скрытые WebView и отключает лишние анимации и таймеры пробуждения, ощутимо снижая разряд и нагрев без ущерба для фонового воспроизведения звука.",
            "Чтобы убрать многосекундные провалы звука при возврате из долгого фонового прослушивания к видео, в Qflick 1.0 добавлен движок Fmp4AudioCover — покадровая нарезка AAC по структуре ISO-BMFF moof/trun. Даже при разной длительности аудио- и видеосегментов (10 с против 5 с) каждый пересобранный фрагмент HLS .m4s полностью покрыт звуком, а видео возвращается за полсекунды с мягким переходом громкости.",
        ),
        features=(
            ("Энергосбережение в простое 1.0", "WebPowerCoordinator приостанавливает скрытые WebView и лишние таймеры, не мешая фоновому воспроизведению."),
            ("Мгновенный возврат без тишины", "Fmp4AudioCover (нарезка AAC ISO-BMFF) и плавный кроссфейд возвращают видео за ~0,5 с без провалов звука."),
            ("libmpv 4K HDR и чистый ABR", "Белый список аппаратного декодирования и переходы #EXT-X-DISCONTINUITY исключают рассыпание кадра."),
            ("Перетаскиваемый мини-плеер, PiP и SQLite", "Свободно перемещаемый мини-плеер, системный PiP, управление на экране блокировки, Shorts, офлайн-загрузка и возобновление."),
        ),
        wide_caption="Широкоэкранный интерфейс Qflick: аппаратное 4K на libmpv и чистая компоновка",
        duo_caption="Мобильный Qflick: жесты Shorts, перетаскиваемый мини-плеер и бесшовный фоновый звук",
        whisper="Тихая экономия заряда, непрерывный звук при возврате и чёткое 4K — хороший плеер оставляет только кадр и звук.",
    ),
    "pl-PL": LocalizedStoryBundle(
        paragraphs=(
            "Qflick to otwarty natywny klient wideo dla HarmonyOS łączący przejrzysty interfejs ArkUI (subskrypcje, kanały, czat na żywo, Shorts i komentarze) ze sprzętowym silnikiem libmpv. Zweryfikowana biała lista dekodowania i czysta sygnalizacja #EXT-X-DISCONTINUITY usuwają artefakty przy przełączaniu jakości ABR w 4K HDR.",
            "W wersji 1.0.0 najważniejsze zmiany skupiły się na zużyciu energii w spoczynku. Nowy WebPowerCoordinator wstrzymuje ukryte widoki WebView i wygasza zbędne animacje oraz timery, wyraźnie oszczędzając baterię bez wpływu na odtwarzanie dźwięku w tle.",
            "Aby wyeliminować kilkusekundową ciszę przy powrocie z długiego słuchania w tle do wideo, Qflick 1.0 wprowadza Fmp4AudioCover — cięcie ramek AAC na poziomie ISO-BMFF moof/trun gwarantujące pełne pokrycie audio w każdym segmencie HLS .m4s mimo różnych długości segmentów (10 s vs 5 s). Obraz wraca w pół sekundy bez przerwy w dźwięku.",
        ),
        features=(
            ("Oszczędność energii w czuwaniu 1.0", "WebPowerCoordinator usypia ukryte WebView i bezczynne timery, nie zakłócając odtwarzania w tle."),
            ("Powrót do wideo bez przerw w audio", "Fmp4AudioCover i płynny crossfade głośności przywracają obraz w ~0,5 s bez sekundy ciszy."),
            ("libmpv 4K HDR i czysty ABR", "Sprzętowa biała lista dekodowania oraz przejścia #EXT-X-DISCONTINUITY zapobiegają artefaktom obrazu."),
            ("Przesuwany miniodtwarzacz, PiP i SQLite", "Ruchomy miniodtwarzacz w aplikacji, systemowy PiP, sterowanie z ekranu blokady, Shorts, pobieranie offline i wznawianie."),
        ),
        wide_caption="Natywny widok szerokoekranowy Qflick: sprzętowe 4K libmpv i czytelny układ",
        duo_caption="Mobilny Qflick: gesty Shorts, przesuwany miniodtwarzacz i płynne audio w tle",
        whisper="Oszczędny w spoczynku, bez przerw w dźwięku i ostry w 4K — dobry odtwarzacz znika za obrazem.",
    ),
    "tr-TR": LocalizedStoryBundle(
        paragraphs=(
            "Qflick, sade bir ArkUI gezinme deneyimini (abonelikler, kanallar, canlı sohbet, Shorts ve yorumlar) donanım hızlandırmalı libmpv oynatma motoruyla birleştiren açık kaynaklı yerel bir HarmonyOS video istemcisidir. Doğrulanmış donanım beyaz listesi ve temiz #EXT-X-DISCONTINUITY sinyalleri, 4K HDR yayınlarda ABR çözünürlük değişimi bozulmalarını ortadan kaldırır.",
            "1.0.0 sürümüyle birlikte en önemli iyileştirmeler bekleme verimliliğine odaklandı. Yeni WebPowerCoordinator gizli WebView bileşenlerini, boşta çalışan animasyonları ve zamanlayıcı uyanmalarını duraklatarak arka plan sesini hiç etkilemeden bekleme güç tüketimini belirgin şekilde düşürür.",
            "Uzun arka plan dinlemesinden videoya dönerken yaşanan birkaç saniyelik sessizliği çözmek için Qflick 1.0, ISO-BMFF moof/trun yapısında AAC kare dilimleme yapan Fmp4AudioCover motorunu ekliyor. Ses ve video parça süreleri farklı olsa bile (10 sn ve 5 sn) her HLS .m4s parçası tam ses kapsar; yumuşak ses geçişiyle görüntü yarım saniyede kesintisiz geri gelir.",
        ),
        features=(
            ("1.0 Bekleme Gücü Optimizasyonu", "WebPowerCoordinator gizli WebView ve boşta zamanlayıcıları duraklatarak arka plan sesini bozmadan pil tasarrufu sağlar."),
            ("Sessizliğe Düşmeyen Ön Plan Dönüşü", "Fmp4AudioCover ISO-BMFF AAC dilimleme ve yumuşak geçişle video ~0,5 sn içinde kesintisiz sese kavuşur."),
            ("libmpv 4K HDR ve Bozulmasız ABR", "Donanım beyaz listesi ve temiz #EXT-X-DISCONTINUITY geçişleri kalite değişiminde görüntü bozulmasını önler."),
            ("Sürüklenebilir Mini Oynatıcı, PiP ve SQLite", "Uygulama içi sürüklenebilir mini oynatıcı, sistem PiP, kilit ekranı kontrolleri, Shorts, çevrimdışı indirme ve kaldığın yerden devam."),
        ),
        wide_caption="Qflick geniş ekran yerel görünümü: libmpv 4K donanım oynatma ve düzenli arayüz",
        duo_caption="Mobil Qflick deneyimi: Shorts hareketleri, sürüklenebilir mini oynatıcı ve kesintisiz arka plan sesi",
        whisper="Sessiz güç tasarrufu, kopmayan dönüş ve keskin 4K — iyi bir oynatıcı yalnızca görüntü ile sesi öne çıkarır.",
    ),
}


QWITTER_STORY_I18N: dict[str, LocalizedStoryBundle] = {
    "zh-Hans": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1 完成了向 ArkUI V2 模块化架构的彻底重写，告别旧版单页重结构与后台轮询，改以事件驱动的被动 GraphQL / REST 拦截、加密 SQLite 缓存秒开、预分词富文本与按帖隔离的 @ObservedV2 状态管理，让时间线滑动更轻盈、更省电。",
            "视频能力迎来跨越式升级：内置 libmpv + OHCodec 原生硬件视频管线，结合 Vulkan 着色器缓存、Keep-Alive 本地 HLS/MP4 中继与双槽位乒乓预热，支持 1:1 丝滑竖屏滑切与无限 X ImmersiveMedia 视频推荐流；切入视频流自动停放后台 WebView 降低 CPU 发热，并支持 HLS 分段视频后台下载直存系统相册。",
            "日常阅读细节同步打磨到位：时间线串联连续回复并去重父子评论树、消除空隙；一键跳转引用推文或直接查看引用配图；升级 1/2/3/4 图原生网格与纯 ArkUI V2 渐进式看图器；底部换上 HarmonyOS 6 原生悬浮液态玻璃四标签栏（首页 / 搜索 / 通知 / 私信），集成五维分类原生搜索、API 优先通知中心、原生私信与 E2EE 切换及 13 套黑金 Q 桌面图标。",
        ),
        features=(
            ("ArkUI V2 模块化重写与加密秒开", "事件驱动 GraphQL/REST 拦截、加密 SQLite 缓存与 @ObservedV2 隔离状态，告别卡顿与冗余轮询。"),
            ("libmpv + OHCodec 原生视频与无限推荐流", "Vulkan 着色器缓存与双槽位乒乓预热，支持 1:1 竖屏滑切、后台 WebView 停放降热及 HLS 下载入相册。"),
            ("串联话题、引用直达与纯 V2 看图器", "连续线程串联与评论树去重、一键直达引用推文与配图，1/2/3/4 图原生网格与零冲突渐进看图。"),
            ("液态玻璃四标签栏、通知私信与五维搜索", "原生悬浮液态玻璃导航，集齐五维搜索、API 通知中心、E2EE 私信切换与 13 套黑金桌面图标。"),
        ),
        wide_caption="Qwitter 大屏多栏界面：ArkUI V2 丝滑时间线与原生媒体预览并肩展开",
        duo_caption="手机端悬浮液态玻璃导航、五维原生搜索与渐进式多图浏览体验",
        whisper="以 MIT 协议开源，用纯血原生工程把全球实时讨论装进一块通透顺手的玻璃里。",
    ),
    "zh-Hant": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1 完成了向 ArkUI V2 模組化架構的徹底重寫，告別舊版單頁重結構與背景輪詢，改以事件驅動的被動 GraphQL / REST 攔截、加密 SQLite 快取秒開、預分詞富文本與按帖隔離的 @ObservedV2 狀態管理，讓時間軸滑動更輕盈、更省電。",
            "視訊能力迎來跨越式升級：內建 libmpv + OHCodec 原生硬體視訊管線，結合 Vulkan 著色器快取、Keep-Alive 本機 HLS/MP4 中繼與雙槽位乒乓預熱，支援 1:1 絲滑直式滑切與無限 X ImmersiveMedia 視訊推薦流；切入視訊流自動停放背景 WebView 降低 CPU 發熱，並支援 HLS 分段視訊背景下載直存系統相簿。",
            "日常閱讀細節同步打磨到位：時間軸串聯連續回覆並去重父子評論樹、消除空隙；一鍵跳轉引用推文或直接檢視引用配圖；升級 1/2/3/4 圖原生網格與純 ArkUI V2 漸進式看圖器；底部換上 HarmonyOS 6 原生懸浮液態玻璃四標籤欄（首頁 / 搜尋 / 通知 / 私訊），整合五維分類原生搜尋、API 優先通知中心、原生私訊與 E2EE 切換及 13 套黑金 Q 桌面圖示。",
        ),
        features=(
            ("ArkUI V2 模組化重寫與加密秒開", "事件驅動 GraphQL/REST 攔截、加密 SQLite 快取與 @ObservedV2 隔離狀態，告別卡頓與冗餘輪詢。"),
            ("libmpv + OHCodec 原生視訊與無限推薦流", "Vulkan 著色器快取與雙槽位乒乓預熱，支援 1:1 直式滑切、背景 WebView 停放降熱及 HLS 下載入相簿。"),
            ("串聯話題、引用直達與純 V2 看圖器", "連續討論串聯與評論樹去重、一鍵直達引用推文與配圖，1/2/3/4 圖原生網格與零衝突漸進看圖。"),
            ("液態玻璃四標籤欄、通知私訊與五維搜尋", "原生懸浮液態玻璃導覽，集齊五維搜尋、API 通知中心、E2EE 私訊切換與 13 套黑金桌面圖示。"),
        ),
        wide_caption="Qwitter 大螢幕多欄介面：ArkUI V2 絲滑時間軸與原生媒體預覽並肩展開",
        duo_caption="手機端懸浮液態玻璃導覽、五維原生搜尋與漸進式多圖瀏覽體驗",
        whisper="以 MIT 協議開源，用純血原生工程把全球即時討論裝進一塊通透順手的玻璃裡。",
    ),
    "en-US": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1 completes a full modular rewrite on ArkUI V2—replacing legacy single-page code and background polling with event-driven GraphQL/REST interception, encrypted SQLite cache hydration, pre-tokenized rich text, and isolated @ObservedV2 per-post interaction states for brisk scrolling and lower power use.",
            "Video playback leaps forward with an embedded libmpv + OHCodec hardware pipeline, Vulkan shader caching, a Keep-Alive local HLS/MP4 relay, and 2-slot ping-pong pre-warming. Swipe smoothly 1:1 through infinite X ImmersiveMedia vertical video feeds while background WebViews park automatically to stay cool, or download segmented HLS videos straight to your system gallery.",
            "Everyday reading is sharper across every detail: consecutive thread replies connect cleanly with strictly deduplicated comment trees, quoted tweets and quoted photos open in one tap, and 1/2/3/4-photo grids pair with a pure ArkUI V2 progressive full-screen viewer. A HarmonyOS 6 floating liquid-glass 4-tab bar (Home, Search, Notifications, Messages) unites five-category search, API-first notifications, on-demand DMs with live E2EE toggle, and 13 golden-bronze Q launcher icons under the MIT license.",
        ),
        features=(
            ("ArkUI V2 Rewrite & Encrypted Cache", "Event-driven GraphQL/REST interception, encrypted SQLite hydration, and isolated @ObservedV2 states eliminate lag and polling."),
            ("libmpv + OHCodec Native Video & Infinite Feed", "Vulkan shader cache, 2-slot pre-warming, 1:1 vertical swipe, automatic WebView parking, and background HLS video downloads to gallery."),
            ("Connected Threads, 1-Tap Quotes & Pure V2 Viewer", "Deduplicated comment trees without gaps, direct quoted media viewing, 1/2/3/4-photo grids, and gesture-clean progressive paging."),
            ("Liquid-Glass 4-Tab Bar, Search, Notifications & DMs", "HarmonyOS 6 floating glass navigation uniting 5-category search, API-first notifications, native/E2EE DMs, and 13 official Q icons."),
        ),
        wide_caption="Qwitter wide-screen layout: smooth ArkUI V2 timeline paired with native media previews",
        duo_caption="Phone experience: floating liquid-glass 4-tab bar, five-category native search, and progressive multi-photo viewer",
        whisper="Open-source under MIT—bringing global real-time conversation into one crisp pane of native HarmonyOS glass.",
    ),
    "en-GB": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1 delivers a modular ArkUI V2 rewrite that replaces legacy polling with event-driven GraphQL/REST interception, encrypted SQLite cache hydration, pre-tokenised rich text, and isolated @ObservedV2 post states for lighter, smoother scrolling.",
            "Native media takes a major step forward with an embedded libmpv + OHCodec hardware video pipeline, Vulkan shader caching, a local Keep-Alive HLS/MP4 relay, and 2-slot ping-pong pre-warming. Enjoy 1:1 vertical swiping across infinite X ImmersiveMedia video recommendations while inactive WebViews park automatically to cut heat, plus background HLS downloads straight to your gallery.",
            "Daily reading fixes polish every edge: consecutive thread replies stay connected with deduplicated comment trees, quoted tweets and media open in a tap, and 1/2/3/4-photo grids pair with a pure ArkUI V2 progressive viewer. A floating HarmonyOS 6 liquid-glass 4-tab bar unites five-category search, API-first notifications, native/E2EE DMs, and 13 golden-bronze Q icons.",
        ),
        features=(
            ("Modular ArkUI V2 & Encrypted Hydration", "Event-driven interception, encrypted SQLite caching, and isolated @ObservedV2 states keep timelines crisp and frugal."),
            ("libmpv + OHCodec Video & Infinite Stream", "Vulkan shader cache, 2-slot pre-warming, automatic background WebView parking, and HLS gallery downloads."),
            ("Connected Threads & Pure V2 Photo Viewer", "Gap-free deduplicated replies, one-tap quoted posts and photos, and conflict-free progressive multi-image swiping."),
            ("Liquid-Glass 4-Tab Bar, Notifications & DMs", "Floating glass navigation with five-category search, API-first notifications, live E2EE DM toggle, and 13 golden-bronze Q icons."),
        ),
        wide_caption="Qwitter tablet layout: modular ArkUI V2 timeline alongside native media previews",
        duo_caption="Mobile Qwitter: floating liquid-glass 4-tab bar, five-category search, and progressive photo viewer",
        whisper="MIT open source—turning global real-time conversation into one calm, responsive pane of native glass.",
    ),
    "ja-JP": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1 は ArkUI V2 モジュールアーキテクチャへ全面的に書き直されました。従来の単一ページ構成とバックグラウンドポーリングを廃し、イベント駆動の受動 GraphQL/REST インターセプト、暗号化 SQLite キャッシュによる即時復元、事前トークン化リッチテキスト、投稿単位の @ObservedV2 状態分離で軽快かつ省電力なスクロールを実現します。",
            "動画体験も大きく進化。内蔵 libmpv + OHCodec ハードウェア動画パイプラインに Vulkan シェーダーキャッシュ、Keep-Alive ローカル HLS/MP4 リレー、2 スロットのピンポン予熱を組み合わせ、1:1 の滑らかな縦スワイプと無限 X ImmersiveMedia おすすめ動画ストリームに対応。視聴中は背景 WebView を自動パークして発熱を抑え、HLS 動画のバックグラウンド保存にも対応します。",
            "細部の読みやすさも徹底改善。連続スレッド返信の連結と親子コメント重複排除、引用ツイートや引用写真のワンタップ表示、1〜4 枚グリッドと純粋な ArkUI V2 プログレッシブ写真ビューアを備えました。HarmonyOS 6 のフローティング・リキッドグラス 4 タブバー（ホーム／検索／通知／DM）に 5 カテゴリ検索、API 優先通知、E2EE 切替対応 DM、13 種のブラックゴールド Q アイコンまで揃えた MIT オープンソース作品です。",
        ),
        features=(
            ("ArkUI V2 全面刷新＆暗号化キャッシュ", "イベント駆動の GraphQL/REST 連携と @ObservedV2 状態分離で、ポーリング負荷をなくし滑らかに動作。"),
            ("libmpv + OHCodec 動画＆無限おすすめフィード", "Vulkan キャッシュと 2 スロット予熱による 1:1 縦スワイプ、背景 WebView パーク省発熱、HLS 動画ギャラリー保存に対応。"),
            ("連結スレッド・引用直達・純 V2 写真ビューア", "余白や重複のないコメントツリー、引用メディア即表示、1〜4 枚グリッドと快適なプログレッシブ拡大表示。"),
            ("リキッドグラス 4 タブバー・5 分類検索・通知＆DM", "HarmonyOS 6 フローティングナビゲーション、API 優先通知、E2EE 切替 DM、13 種の公式 Q アイコンを収録。"),
        ),
        wide_caption="Qwitter 大画面マルチカラム UI：ArkUI V2 タイムラインとネイティブメディア表示",
        duo_caption="スマホ版フローティング・リキッドグラスバー、5 カテゴリ検索、プログレッシブ多画像ビューア",
        whisper="MIT オープンソースで、世界中のリアルタイムな議論を透き通る HarmonyOS ネイティブ体験へ。",
    ),
    "ko-KR": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1은 모듈형 ArkUI V2 아키텍처로 전면 재작성되었습니다. 기존 단일 페이지 구조와 백그라운드 폴링을 버리고 이벤트 기반 GraphQL/REST 인터셉트, 암호화 SQLite 즉시 캐시 복원, 사전 토큰화 리치 텍스트, 게시물별 @ObservedV2 상태 격리로 훨씬 가볍고 매끄러운 스크롤을 제공합니다.",
            "비디오 엔진도 크게 도약했습니다. 내장 libmpv + OHCodec 하드웨어 파이프라인에 Vulkan 셰이더 캐시, Keep-Alive 로컬 HLS/MP4 릴레이, 2슬롯 핑퐁 예열을 결합해 1:1 세로 스와이프와 무한 X ImmersiveMedia 추천 비디오 스트림을 구현했습니다. 시청 중 백그라운드 WebView를 자동 대기시켜 발열을 줄이며 HLS 분할 비디오의 갤러리 백그라운드 저장도 지원합니다.",
            "일상 읽기 디테일도 꼼꼼히 다듬었습니다. 연속 스레드 답글 연결과 부모-자식 댓글 중복 제거, 인용 트윗 및 인용 이미지 원탭 이동, 1/2/3/4장 네이티브 그리드와 순수 ArkUI V2 점진적 이미지 뷰어를 갖췄습니다. HarmonyOS 6 플로팅 리퀴드 글래스 4탭 바(홈/검색/알림/DM)에 5분류 네이티브 검색, API 우선 알림, E2EE 전환 DM, 13종 골든 브론즈 Q 아이콘까지 담은 MIT 오픈소스 클라이언트입니다.",
        ),
        features=(
            ("ArkUI V2 모듈 재작성 & 암호화 캐시", "이벤트 기반 GraphQL/REST 처리와 @ObservedV2 격리 상태로 폴링 부하와 끊김을 없앴습니다."),
            ("libmpv + OHCodec 네이티브 비디오 & 무한 피드", "Vulkan 셰이더 캐시와 2슬롯 예열로 1:1 세로 스와이프, WebView 자동 파킹 저발열, HLS 갤러리 다운로드를 지원합니다."),
            ("연결 스레드 · 원탭 인용 · 순수 V2 뷰어", "빈틈없이 중복 제거된 댓글 트리, 인용 사진 즉시 열기, 1~4장 그리드와 충돌 없는 점진적 사진 넘기기."),
            ("리퀴드 글래스 4탭 바 · 알림 · DM · 5분류 검색", "HarmonyOS 6 플로팅 글래스 내비게이션, API 알림 센터, E2EE 전환 DM, 13종 공식 Q 아이콘 제공."),
        ),
        wide_caption="Qwitter 대화면 멀티 칼럼 UI: ArkUI V2 타임라인과 네이티브 미디어 프리뷰",
        duo_caption="모바일 플로팅 리퀴드 글래스 바, 5분류 네이티브 검색 및 점진적 멀티 이미지 뷰어",
        whisper="MIT 오픈소스로 전 세계 실시간 대화를 투명하고 쾌적한 HarmonyOS 네이티브 유리에 담았습니다.",
    ),
    "fr-FR": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1 a été entièrement réécrit sur une architecture modulaire ArkUI V2 : fini le polling en arrière-plan, place à l'interception passive GraphQL/REST événementielle, au cache SQLite chiffré instantané, au texte enrichi pré-découpé et aux états isolés @ObservedV2 par publication.",
            "Côté vidéo, Qwitter embarque un pipeline matériel libmpv + OHCodec avec cache de shaders Vulkan, relais local HLS/MP4 Keep-Alive et préchauffage à deux emplacements. Profitez d'un défilement vertical 1:1 fluide et du flux infini X ImmersiveMedia, avec mise en veille automatique des WebViews en arrière-plan pour limiter la chauffe et téléchargement HLS vers la galerie.",
            "La lecture quotidienne gagne en finesse : réponses de fil reliées et arbres de commentaires dédupliqués, accès en un geste aux citations et à leurs photos, grilles 1/2/3/4 photos et visionneuse plein écran progressive en pur ArkUI V2. Une barre flottante en verre liquide HarmonyOS 6 à 4 onglets réunit recherche en 5 catégories, notifications API, messages directs avec bascule E2EE et 13 icônes Q bronze doré sous licence MIT.",
        ),
        features=(
            ("Réécriture ArkUI V2 et cache chiffré", "Interception GraphQL/REST événementielle, cache SQLite chiffré et états @ObservedV2 isolés pour un fil ultra-fluide."),
            ("Vidéo native libmpv + OHCodec et flux infini", "Cache Vulkan, préchauffage double emplacement, veille WebView anti-chauffe et téléchargement HLS en galerie."),
            ("Fils reliés, citations directes et visionneuse V2", "Commentaires dédupliqués sans trous, ouverture directe des médias cités et visionneuse progressive sans conflit de gestes."),
            ("Barre verre liquide 4 onglets, notifications et DM", "Navigation flottante HarmonyOS 6, recherche 5 catégories, notifications API, DM avec E2EE et 13 icônes Q officielles."),
        ),
        wide_caption="Qwitter sur grand écran : fil ArkUI V2 fluide et aperçus médias natifs côte à côte",
        duo_caption="Qwitter mobile : barre flottante 4 onglets en verre liquide, recherche 5 catégories et visionneuse progressive",
        whisper="Open source sous licence MIT : toute la conversation mondiale dans un verre natif fluide et limpide.",
    ),
    "de-DE": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1 wurde modular in ArkUI V2 neu geschrieben: Statt trägem Polling sorgen ereignisgesteuerte GraphQL/REST-Erfassung, verschlüsselter SQLite-Cache, vortokenisierter Rich-Text und isolierte @ObservedV2-Zustände pro Beitrag für federleichtes Scrollen.",
            "Die Videowiedergabe nutzt eine eingebettete libmpv-+-OHCodec-Hardwarepipeline mit Vulkan-Shader-Cache, lokalem Keep-Alive-HLS/MP4-Relay und 2-Slot-Ping-Pong-Vorwärmung. So laufen 1:1-Vertikalwischen und der endlose X-ImmersiveMedia-Videostream geschmeidig, während Hintergrund-WebViews automatisch geparkt werden und HLS-Videos im Hintergrund in der Galerie landen.",
            "Auch beim Lesen greift jedes Detail ineinander: Zusammenhängende Thread-Antworten ohne doppelte Kommentare, direkter Sprung zu zitierten Beiträgen und Bildern, 1/2/3/4-Foto-Raster sowie ein reiner ArkUI-V2-Vollbildbetrachter. Die schwebende HarmonyOS-6-Liquid-Glass-4-Tab-Leiste vereint 5-Kategorien-Suche, API-Benachrichtigungen, native/E2EE-DMs und 13 goldbronzene Q-Icons unter MIT-Lizenz.",
        ),
        features=(
            ("ArkUI-V2-Neubau & verschlüsselter Cache", "Ereignisgesteuerte GraphQL/REST-Verarbeitung und isolierte @ObservedV2-Zustände ohne Hintergrund-Polling."),
            ("libmpv + OHCodec & endloser Videostream", "Vulkan-Shader-Cache, 2-Slot-Vorwärmung, automatisches WebView-Parken gegen Wärme und HLS-Galerie-Download."),
            ("Verbundene Threads & reiner V2-Fotobetrachter", "Bereinigte Kommentar-Bäume, 1-Tap-Zitate samt Fotos, 1/2/3/4-Raster und konfliktfreies progressives Wischen."),
            ("Liquid-Glass-4-Tab-Leiste, Suche, Mitteilungen & DM", "Schwebende HarmonyOS-6-Glasleiste mit 5-Kategorien-Suche, API-Mitteilungen, E2EE-DM-Wechsel und 13 Q-Icons."),
        ),
        wide_caption="Qwitter auf großen Bildschirmen: flüssige ArkUI-V2-Timeline neben nativen Medienvorschauen",
        duo_caption="Qwitter mobil: schwebende 4-Tab-Glasleiste, 5-Kategorien-Suche und progressiver Mehrfach-Fotobetrachter",
        whisper="MIT-Open-Source — weltweite Echtzeit-Diskussionen in einer klaren, reaktionsschnellen Scheibe aus nativem Glas.",
    ),
    "es-ES": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1 culmina una reescritura modular en ArkUI V2: sustituye el sondeo en segundo plano por interceptación pasiva GraphQL/REST basada en eventos, caché SQLite cifrada al instante, texto enriquecido pretokenizado y estados aislados @ObservedV2 por publicación para un desplazamiento mucho más ágil.",
            "El vídeo da un gran salto con un motor hardware integrado libmpv + OHCodec, caché de shaders Vulkan, relé local HLS/MP4 Keep-Alive y precalentamiento en dos ranuras. Desliza 1:1 en el flujo infinito de vídeos X ImmersiveMedia mientras las WebViews en segundo plano se aparcan para reducir calor, o descarga vídeos HLS directamente a la galería.",
            "Los detalles de lectura están pulidos al máximo: hilos consecutivos conectados y árboles de respuestas sin duplicados ni huecos, acceso directo en un toque a citas y sus fotos, cuadrículas de 1/2/3/4 imágenes y visor progresivo puro en ArkUI V2. La barra flotante de cristal líquido HarmonyOS 6 de 4 pestañas integra búsqueda en 5 categorías, notificaciones API, mensajes directos con modo E2EE y 13 iconos Q bronce dorado bajo licencia MIT.",
        ),
        features=(
            ("Reescritura ArkUI V2 y caché cifrada", "Interceptación GraphQL/REST por eventos, SQLite cifrado y estados @ObservedV2 aislados sin sondeo innecesario."),
            ("Vídeo nativo libmpv + OHCodec y flujo infinito", "Caché Vulkan, precalentamiento doble, aparcamiento automático de WebViews y descarga HLS a la galería."),
            ("Hilos conectados, citas directas y visor V2", "Respuestas sin duplicados, fotos citadas en un toque, cuadrículas 1/2/3/4 y visor progresivo sin conflictos."),
            ("Barra de cristal líquido, búsqueda, avisos y DM", "Navegación flotante de 4 pestañas, búsqueda en 5 categorías, notificaciones API, DM con E2EE y 13 iconos Q."),
        ),
        wide_caption="Qwitter en pantalla grande: timeline fluido en ArkUI V2 junto a vistas previas nativas",
        duo_caption="Qwitter móvil: barra flotante de 4 pestañas, búsqueda en 5 categorías y visor multifoto progresivo",
        whisper="Código abierto MIT para llevar la conversación global en tiempo real a un cristal nativo impecable.",
    ),
    "es-419": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1 completa una reescritura modular en ArkUI V2, reemplazando el sondeo constante por interceptación pasiva GraphQL/REST guiada por eventos, caché SQLite cifrada de arranque inmediato, texto enriquecido preprocesado y estados @ObservedV2 independientes por publicación.",
            "El motor de video integrado libmpv + OHCodec suma caché de shaders Vulkan, puente local HLS/MP4 Keep-Alive y precalentamiento doble para deslizar 1:1 por el flujo infinito de videos X ImmersiveMedia. Las WebViews en segundo plano se estacionan solas para cuidar la temperatura y puedes bajar videos HLS directo a la galería.",
            "Cada detalle de lectura fue pulido: hilos encadenados y respuestas sin duplicados ni huecos, salto en un toque a publicaciones y fotos citadas, cuadrículas de 1/2/3/4 fotos y visor progresivo 100 % ArkUI V2. La barra flotante de cristal líquido de 4 pestañas de HarmonyOS 6 reúne búsqueda en 5 categorías, notificaciones API, mensajes directos con cambio a E2EE y 13 íconos Q en bronce dorado bajo licencia MIT.",
        ),
        features=(
            ("Reescritura ArkUI V2 y caché cifrada", "Interceptación GraphQL/REST por eventos, SQLite cifrado y estados @ObservedV2 aislados para máxima fluidez."),
            ("Video nativo libmpv + OHCodec y feed infinito", "Caché Vulkan, precalentamiento doble, estacionamiento automático de WebView y descargas HLS a la galería."),
            ("Hilos conectados, citas directas y visor V2", "Árboles de comentarios limpios, fotos citadas al toque, cuadrículas 1/2/3/4 y gestos sin conflictos."),
            ("Barra cristal líquido, notificaciones y DM", "Navegación flotante de 4 pestañas, búsqueda en 5 categorías, notificaciones API, DM con E2EE y 13 íconos Q."),
        ),
        wide_caption="Qwitter en pantalla grande: timeline ArkUI V2 ágil con vista previa nativa de medios",
        duo_caption="Qwitter móvil: barra flotante de 4 pestañas, búsqueda en 5 categorías y visor progresivo",
        whisper="Código abierto MIT que reúne la conversación global en tiempo real sobre una lámina de cristal nativo.",
    ),
    "it-IT": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1 introduce una riscrittura modulare in ArkUI V2 che sostituisce il vecchio polling con intercettazione passiva GraphQL/REST a eventi, cache SQLite cifrata immediata, testo ricco pre-tokenizzato e stati @ObservedV2 isolati per ogni post.",
            "Il comparto video compie un balzo in avanti grazie alla pipeline hardware libmpv + OHCodec con cache shader Vulkan, relay locale HLS/MP4 Keep-Alive e preriscaldamento a doppio slot. Lo scorrimento verticale 1:1 nel feed infinito X ImmersiveMedia resta freschissimo grazie al parcheggio automatico delle WebView in background, con download HLS diretto in galleria.",
            "Anche la lettura quotidiana è curata nei dettagli: risposte consecutive collegate e alberi commenti deduplicati, apertura immediata di tweet e foto citati, griglie da 1/2/3/4 immagini e visualizzatore progressivo puro in ArkUI V2. La barra flottante in vetro liquido HarmonyOS 6 a 4 schede unisce ricerca in 5 categorie, notifiche API, DM con toggle E2EE e 13 icone Q bronzo dorato con licenza MIT.",
        ),
        features=(
            ("Riscrittura ArkUI V2 e cache cifrata", "Intercettazione GraphQL/REST a eventi, cache SQLite cifrata e stati @ObservedV2 isolati senza polling."),
            ("Video nativo libmpv + OHCodec e feed infinito", "Cache Vulkan, preriscaldamento a 2 slot, parcheggio WebView anti-calore e download HLS in galleria."),
            ("Thread collegati, citazioni dirette e viewer V2", "Alberi commenti puliti, media citati in un tocco, griglie 1/2/3/4 foto e sfoglio progressivo fluido."),
            ("Barra vetro liquido 4 schede, notifiche e DM", "Navigazione HarmonyOS 6, ricerca in 5 categorie, notifiche API, DM E2EE e 13 icone Q ufficiali."),
        ),
        wide_caption="Qwitter su grande schermo: timeline ArkUI V2 scorrevole accanto alle anteprime native",
        duo_caption="Qwitter mobile: barra flottante a 4 schede, ricerca in 5 categorie e viewer multifoto progressivo",
        whisper="Open source MIT: la conversazione globale in tempo reale raccolta in un pannello di vetro nativo.",
    ),
    "nl-NL": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1 is modulair herschreven in ArkUI V2 en vervangt verouderde polling door event-gedreven GraphQL/REST-onderschepping, versleutelde SQLite-cache, vooraf getokeniseerde tekst en geïsoleerde @ObservedV2-poststatussen voor vederlicht scrollen.",
            "De ingebouwde libmpv + OHCodec hardware-videopijplijn met Vulkan-shadercache, lokale Keep-Alive HLS/MP4-relay en 2-slot ping-pong-voorverwarming brengt vloeiend 1:1 verticaal vegen en eindeloze X ImmersiveMedia-videostreams. Achtergrond-WebViews worden automatisch geparkeerd om warmte te beperken, en HLS-video's worden op de achtergrond direct naar je galerij gedownload.",
            "Alle leesdetails zijn aangescherpt: doorlopende draadjes zonder dubbele reacties, direct openen van geciteerde posts en foto's, 1/2/3/4-fotorasters en een pure ArkUI V2 progressieve fotoviewer. De zwevende HarmonyOS 6 glazen 4-tabbalk bundelt 5-categorieënzoeken, API-meldingen, DM's met E2EE-schakelaar en 13 bronsgouden Q-iconen onder MIT-licentie.",
        ),
        features=(
            ("ArkUI V2-herschrijving & versleutelde cache", "Event-gedreven GraphQL/REST-afhandeling en geïsoleerde @ObservedV2-statussen zonder onnodige polling."),
            ("libmpv + OHCodec video & eindeloze feed", "Vulkan-shadercache, 2-slot voorverwarming, automatisch WebView-parkeren en HLS-downloads naar galerij."),
            ("Verbonden draadjes & pure V2-viewer", "Opschoning van reactiebomen, citaten en foto's met één tik en soepel progressief bladeren."),
            ("Glazen 4-tabbalk, zoeken, meldingen & DM's", "Zwevende HarmonyOS 6-navigatie met 5-categorieënzoeken, API-meldingen, E2EE-DM's en 13 Q-iconen."),
        ),
        wide_caption="Qwitter op groot scherm: vloeiende ArkUI V2-tijdlijn met native mediavoorbeelden",
        duo_caption="Qwitter mobiel: zwevende glazen 4-tabbalk, 5-categorieënzoeken en progressieve fotoviewer",
        whisper="MIT open source — wereldwijde realtime gesprekken samengebracht in helder, soepel HarmonyOS-glas.",
    ),
    "pt-PT": LocalizedStoryBundle(
        paragraphs=(
            "O Qwitter 1.0.1 foi reescrito numa arquitetura modular ArkUI V2, substituindo o polling em segundo plano por interceção passiva GraphQL/REST orientada a eventos, cache SQLite encriptada, texto pré-processado e estados isolados @ObservedV2 por publicação.",
            "O vídeo evolui com uma pipeline nativa libmpv + OHCodec, cache de shaders Vulkan, relay local HLS/MP4 Keep-Alive e pré-aquecimento duplo. Deslize 1:1 pelo fluxo infinito de vídeo X ImmersiveMedia enquanto WebViews em segundo plano estacionam automaticamente para reduzir aquecimento, com transferências HLS diretas para a galeria.",
            "Os detalhes de leitura foram refinados: respostas encadeadas sem duplicados nem espaços vazios, abertura num toque de citações e fotos citadas, grelhas de 1/2/3/4 imagens e visualizador progressivo puro em ArkUI V2. A barra flutuante de vidro líquido HarmonyOS 6 com 4 separadores reúne pesquisa em 5 categorias, notificações API, DM com alternância E2EE e 13 ícones Q bronze dourado sob licença MIT.",
        ),
        features=(
            ("Reescrita ArkUI V2 e cache encriptada", "Interceção GraphQL/REST orientada a eventos e estados @ObservedV2 isolados para deslocação leve."),
            ("Vídeo nativo libmpv + OHCodec e fluxo infinito", "Cache Vulkan, pré-aquecimento duplo, estacionamento automático de WebView e download HLS para a galeria."),
            ("Conversas ligadas, citações e visualizador V2", "Árvores de comentários sem duplicados, fotos citadas num toque e grelhas 1/2/3/4 com gestos suaves."),
            ("Barra de vidro líquido, pesquisa, notificações e DM", "Navegação flutuante de 4 separadores, pesquisa em 5 categorias, notificações API, DM E2EE e 13 ícones Q."),
        ),
        wide_caption="Qwitter em ecrã amplo: cronologia ArkUI V2 fluida com pré-visualizações nativas",
        duo_caption="Qwitter móvel: barra flutuante de 4 separadores, pesquisa em 5 categorias e visualizador progressivo",
        whisper="Código aberto MIT que leva as conversas globais em tempo real para um painel de vidro nativo.",
    ),
    "pt-BR": LocalizedStoryBundle(
        paragraphs=(
            "O Qwitter 1.0.1 traz uma reescrita modular completa em ArkUI V2, trocando polling em segundo plano por interceptação passiva GraphQL/REST orientada a eventos, cache SQLite criptografado, texto pré-tokenizado e estados isolados @ObservedV2 por postagem.",
            "O vídeo dá um salto com a pipeline nativa libmpv + OHCodec, cache de shaders Vulkan, relay local HLS/MP4 Keep-Alive e pré-aquecimento duplo. Deslize 1:1 pelo feed infinito de vídeos X ImmersiveMedia enquanto WebViews em segundo plano descansam automaticamente para evitar aquecimento, com download HLS direto para a galeria.",
            "A leitura diária ganhou acabamento fino: threads conectadas e árvores de respostas sem duplicatas, toque único para abrir posts e fotos citados, grades de 1/2/3/4 fotos e visualizador progressivo em ArkUI V2 puro. A barra flutuante em vidro líquido HarmonyOS 6 com 4 abas reúne busca em 5 categorias, notificações API, DMs com alternância E2EE e 13 ícones Q bronze dourado sob licença MIT.",
        ),
        features=(
            ("Reescrita ArkUI V2 e cache criptografado", "Interceptação GraphQL/REST por eventos e estados @ObservedV2 isolados para rolagem super leve."),
            ("Vídeo nativo libmpv + OHCodec e feed infinito", "Cache Vulkan, pré-aquecimento duplo, descanso automático de WebView e download HLS na galeria."),
            ("Threads conectadas, citações e visualizador V2", "Comentários sem duplicatas, mídia citada em um toque e grades 1/2/3/4 com gestos limpos."),
            ("Barra vidro líquido, busca, notificações e DMs", "Navegação flutuante de 4 abas, busca em 5 categorias, notificações API, DMs E2EE e 13 ícones Q."),
        ),
        wide_caption="Qwitter em tela grande: timeline ArkUI V2 fluida ao lado de prévias nativas de mídia",
        duo_caption="Qwitter mobile: barra flutuante de 4 abas, busca em 5 categorias e visualizador progressivo",
        whisper="Open source MIT para reunir a conversa global em tempo real numa lâmina limpa de vidro nativo.",
    ),
    "ar": LocalizedStoryBundle(
        paragraphs=(
            "يكمل Qwitter 1.0.1 إعادة كتابة معيارية شاملة على ArkUI V2، مستبدلاً الاستطلاع الخلفي بالتقاط أحداث GraphQL/REST السلبي، وذاكرة SQLite المشفّرة السريعة، والنص الغني المُحلَّل مسبقاً، وحالات @ObservedV2 المعزولة لكل منشور لتمرير أخف وأقل استهلاكاً للطاقة.",
            "كما تقفز تجربة الفيديو بفضل محرك libmpv + OHCodec العتادي المدمج، مع ذاكرة تظليل Vulkan ومُرحّل محلي HLS/MP4 وتجهيز مسبق ثنائي القنوات لتمرير عمودي 1:1 سلس وتدفق فيديو X ImmersiveMedia لا نهائي، مع إيقاف تلقائي لصفحات الويب الخلفية لخفض الحرارة وتنزيل مقاطع HLS مباشرة إلى المعرض.",
            "وتكتمل تفاصيل القراءة اليومية بربط ردود السلاسل المتتالية وإزالة التكرار من شجرة التعليقات، والوصول بنقرة واحدة للتغريدات والصور المقتبسة، وشبكات 1/2/3/4 صور مع عارض صور متدرّج خالص بـ ArkUI V2. ويجمع الشريط الزجاجي العائم من 4 تبويبات في HarmonyOS 6 بين البحث بخمس فئات والإشعارات والرسائل المباشرة مع خيار E2EE و13 أيقونة Q ذهبية برونزية برخصة MIT.",
        ),
        features=(
            ("إعادة كتابة ArkUI V2 وتخزين مشفّر", "التقاط GraphQL/REST بالأحداث وذاكرة SQLite مشفّرة وحالات @ObservedV2 معزولة دون عبء الاستطلاع."),
            ("فيديو libmpv + OHCodec وتدفق لا نهائي", "ذاكرة Vulkan وتجهيز ثنائي القنوات وإيقاف WebView الخلفي لخفض الحرارة مع تنزيل HLS للمعرض."),
            ("سلاسل مترابطة واقتباسات فورية وعارض V2", "إزالة تكرار الردود، فتح الصور المقتبسة بنقرة، شبكات صور متعددة وعارض تقدمي خالٍ من تعارض الإيماءات."),
            ("شريط زجاجي من 4 تبويبات وإشعارات وDM", "تنقّل عائم أنيق يجمع البحث بـ 5 فئات، إشعارات API، رسائل مباشرة بوضع E2EE و13 أيقونة Q رسمية."),
        ),
        wide_caption="واجهة Qwitter للشاشات الكبيرة: خط زمني سلس بـ ArkUI V2 إلى جانب معاينات الوسائط الأصلية",
        duo_caption="تجربة الهاتف في Qwitter: شريط زجاجي عائم من 4 تبويبات وبحث بخمس فئات وعارض صور متدرّج",
        whisper="مفتوح المصدر برخصة MIT — يجمع نقاشات العالم اللحظية داخل لوح زجاجي أصلي صافٍ وسريع الاستجابة.",
    ),
    "id-ID": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1 menuntaskan penulisan ulang modular di ArkUI V2, menggantikan polling latar belakang dengan intersepsi GraphQL/REST berbasis peristiwa, cache SQLite terenkripsi instan, teks kaya pra-tokenisasi, dan status @ObservedV2 terisolasi per unggahan agar guliran makin ringan.",
            "Pemutaran video melonjak lewat jalur hardware tertanam libmpv + OHCodec, cache shader Vulkan, relay lokal HLS/MP4 Keep-Alive, dan pra-pemanasan 2 slot untuk geseran vertikal 1:1 halus serta umpan video X ImmersiveMedia tanpa batas. WebView latar belakang otomatis diparkir agar perangkat tetap dingin, plus unduhan video HLS langsung ke galeri.",
            "Detail baca harian ikut disempurnakan: balasan utas berurutan tersambung rapi tanpa komentar ganda, kutipan dan fotonya terbuka sekali ketuk, kisi 1/2/3/4 foto, dan penampil layar penuh progresif murni ArkUI V2. Bilah 4 tab kaca cair mengambang HarmonyOS 6 menyatukan pencarian 5 kategori, notifikasi API, DM dengan sakelar E2EE, dan 13 ikon Q perunggu keemasan berlisensi MIT.",
        ),
        features=(
            ("Tulis Ulang ArkUI V2 & Cache Terenkripsi", "Intersepsi GraphQL/REST berbasis peristiwa dan status @ObservedV2 terisolasi menghilangkan jeda dan polling."),
            ("Video Native libmpv + OHCodec & Umpan Tanpa Batas", "Cache Vulkan, pra-pemanasan 2 slot, parkir WebView hemat panas, dan unduhan HLS ke galeri."),
            ("Utas Tersambung, Kutipan Instan & Penampil V2", "Pohon komentar bersih tanpa celah, buka media kutipan sekali ketuk, kisi 1/2/3/4 foto, dan geser bebas konflik."),
            ("Bilah Kaca Cair 4 Tab, Notifikasi & DM", "Navigasi mengambang HarmonyOS 6 dengan pencarian 5 kategori, notifikasi API, DM E2EE, dan 13 ikon Q resmi."),
        ),
        wide_caption="Tata letak layar lebar Qwitter: linimasa ArkUI V2 mulus berdampingan dengan pratinjau media native",
        duo_caption="Pengalaman ponsel Qwitter: bilah 4 tab kaca cair mengambang, pencarian 5 kategori, dan penampil foto progresif",
        whisper="Open-source berlisensi MIT — membawa percakapan dunia secara real-time ke selembar kaca native yang jernih.",
    ),
    "vi-VN": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1 hoàn tất cuộc viết lại theo kiến trúc mô-đun ArkUI V2, thay thế cơ chế thăm dò nền cũ bằng chặn bắt GraphQL/REST theo sự kiện, khôi phục tức thì từ bộ đệm SQLite mã hóa, văn bản phong phú tiền tách từ và trạng thái @ObservedV2 cô lập cho từng bài viết giúp cuộn nhẹ và tiết kiệm pin hơn.",
            "Trải nghiệm video bứt phá với đường ống phần cứng libmpv + OHCodec tích hợp, bộ đệm shader Vulkan, bộ chuyển tiếp HLS/MP4 nội bộ Keep-Alive và làm nóng sẵn 2 khe cho thao tác vuốt dọc 1:1 cùng luồng video đề xuất X ImmersiveMedia vô tận. WebView nền tự động nghỉ để giảm nhiệt CPU và hỗ trợ tải video HLS thẳng vào thư viện ảnh.",
            "Mọi chi tiết đọc hằng ngày đều sắc nét hơn: nối liền chuỗi trả lời liên tiếp và khử trùng lặp cây bình luận, một chạm mở bài trích dẫn hoặc ảnh trích dẫn, lưới 1/2/3/4 ảnh kết hợp trình xem ảnh tiến trình thuần ArkUI V2. Thanh kính lỏng nổi 4 thẻ của HarmonyOS 6 quy tụ tìm kiếm 5 danh mục, thông báo ưu tiên API, tin nhắn trực tiếp chuyển đổi E2EE và 13 biểu tượng Q vàng đồng theo giấy phép MIT.",
        ),
        features=(
            ("Viết lại ArkUI V2 & bộ đệm mã hóa", "Chặn bắt GraphQL/REST theo sự kiện, SQLite mã hóa và trạng thái @ObservedV2 cô lập loại bỏ giật lag."),
            ("Video gốc libmpv + OHCodec & luồng vô tận", "Bộ đệm Vulkan, làm nóng 2 khe, tự đỗ WebView nền giảm nhiệt và tải video HLS vào thư viện."),
            ("Chuỗi liền mạch, mở trích dẫn & trình xem V2", "Cây bình luận gọn sạch không khoảng trống, xem ngay ảnh trích dẫn và lưới 1/2/3/4 ảnh mượt mà."),
            ("Thanh kính lỏng 4 thẻ, thông báo & tin nhắn", "Điều hướng nổi HarmonyOS 6 gồm tìm kiếm 5 nhóm, thông báo API, DM hỗ trợ E2EE và 13 biểu tượng Q."),
        ),
        wide_caption="Bố cục màn hình lớn Qwitter: dòng thời gian ArkUI V2 mượt mà cạnh xem trước phương tiện gốc",
        duo_caption="Qwitter trên điện thoại: thanh kính lỏng nổi 4 thẻ, tìm kiếm 5 danh mục và trình xem nhiều ảnh tiến trình",
        whisper="Mã nguồn mở MIT — gói gọn nhịp thảo luận toàn cầu trong một tấm kính gốc trong trẻo và nhanh nhạy.",
    ),
    "th-TH": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1 ปรับโฉมใหม่ทั้งหมดด้วยสถาปัตยกรรมโมดูลาร์ ArkUI V2 แทนที่การดึงข้อมูลซ้ำเบื้องหลังด้วยการดักจับ GraphQL/REST แบบอิงเหตุการณ์ แคช SQLite เข้ารหัสที่เปิดปุ๊บติดปั๊บ ข้อความที่เตรียมโทเค็นล่วงหน้า และสถานะ @ObservedV2 แยกตามโพสต์ ทำให้การไถฟีดเบาและประหยัดพลังงานยิ่งขึ้น",
            "การเล่นวิดีโอก้าวกระโดดด้วยไปป์ไลน์ฮาร์ดแวร์ libmpv + OHCodec ในตัว ผสานแคชเชดเดอร์ Vulkan รีเลย์ HLS/MP4 แบบ Keep-Alive และการอุ่นเครื่องล่วงหน้า 2 สล็อต เพื่อการปัดแนวตั้ง 1:1 และฟีดวิดีโอแนะนำ X ImmersiveMedia แบบต่อเนื่อง พร้อมพัก WebView เบื้องหลังอัตโนมัติช่วยลดความร้อน และดาวน์โหลดวิดีโอ HLS ลงแกลเลอรีได้ทันที",
            "รายละเอียดการอ่านประจำวันครบเครื่องขึ้น: เชื่อมเธรดตอบกลับต่อเนื่องและตัดคอมเมนต์ซ้ำอย่างหมดจด แตะครั้งเดียวเข้าโพสต์หรือรูปที่อ้างอิง ตาราง 1/2/3/4 รูปพร้อมตัวดูภาพแบบโปรเกรสซีฟด้วย ArkUI V2 ล้วน และแถบนำทางกระจกเหลวลอยตัว 4 แท็บของ HarmonyOS 6 ที่รวมการค้นหา 5 หมวด การแจ้งเตือนแบบ API-first ข้อความพร้อมสลับ E2EE และไอคอน Q สีทองบรอนซ์ 13 แบบภายใต้สัญญาอนุญาต MIT",
        ),
        features=(
            ("เขียนใหม่ด้วย ArkUI V2 และแคชเข้ารหัส", "ดักจับ GraphQL/REST ตามเหตุการณ์และแยกสถานะ @ObservedV2 ลดอาการหน่วงและการโพลลิ่งเกินจำเป็น"),
            ("วิดีโอเนทีฟ libmpv + OHCodec และฟีดต่อเนื่อง", "แคช Vulkan อุ่นเครื่อง 2 สล็อต พัก WebView เบื้องหลังลดความร้อน และโหลดวิดีโอ HLS เข้าแกลเลอรี"),
            ("เธรดเชื่อมโยง แตะดูโพสต์อ้างอิง และตัวดูภาพ V2", "โครงสร้างคอมเมนต์ไม่ซ้ำไร้ช่องว่าง เปิดรูปอ้างอิงทันที และตาราง 1/2/3/4 รูปที่ปัดลื่นไม่ชนกัน"),
            ("แถบกระจกเหลว 4 แท็บ แจ้งเตือน และข้อความ", "แถบนำทางลอยตัว HarmonyOS 6 รวมค้นหา 5 หมวด แจ้งเตือน API ข้อความ E2EE และไอคอน Q 13 แบบ"),
        ),
        wide_caption="หน้าจอใหญ่ Qwitter: ไทม์ไลน์ ArkUI V2 ลื่นไหลเคียงข้างพรีวิวสื่อเนทีฟ",
        duo_caption="Qwitter บนมือถือ: แถบกระจกเหลว 4 แท็บ ค้นหา 5 หมวด และตัวดูหลายภาพแบบโปรเกรสซีฟ",
        whisper="โอเพนซอร์ส MIT ที่รวบรวมบทสนทนาเรียลไทม์ทั่วโลกไว้บนแผ่นกระจกเนทีฟใสสะอาดและคล่องมือ",
    ),
    "ms-MY": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1 melengkapkan penulisan semula modular pada ArkUI V2 — menggantikan tinjauan latar belakang dengan pintasan pasif GraphQL/REST berasaskan acara, cache SQLite tersulit pantas, teks kaya praproses dan keadaan @ObservedV2 terasing bagi setiap hantaran untuk tatalan lebih ringan.",
            "Keupayaan video melonjak melalui saluran perkakasan terbenam libmpv + OHCodec, cache shader Vulkan, geganti tempatan HLS/MP4 Keep-Alive dan prapemanasan 2 slot. Nikmati leretan menegak 1:1 yang licin serta strim video cadangan X ImmersiveMedia tanpa had sementara WebView latar belakang direhatkan automatik bagi mengurangkan haba, bersama muat turun video HLS terus ke galeri.",
            "Perincian bacaan harian turut diperhalusi: balasan bebenang berturut-turut disambung kemas tanpa komen berganda, satu ketik ke ciapan dan foto petikan, grid 1/2/3/4 foto serta pemapar progresif ArkUI V2 tulen. Bar 4 tab kaca cecair terapung HarmonyOS 6 menghimpunkan carian 5 kategori, pemberitahuan API, DM dengan togol E2EE dan 13 ikon Q gangsa keemasan berlesen MIT.",
        ),
        features=(
            ("Tulis Semula ArkUI V2 & Cache Tersulit", "Pintasan GraphQL/REST berasaskan acara dan keadaan @ObservedV2 terasing menghapuskan lengah dan tinjauan latar."),
            ("Video Natif libmpv + OHCodec & Strim Tanpa Had", "Cache Vulkan, prapemanasan 2 slot, rehat WebView automatik dan muat turun HLS terus ke galeri."),
            ("Bebenang Bersambung, Petikan 1 Ketik & Pemapar V2", "Pokok komen bersih tanpa jurang, paparan media petikan terus dan grid 1/2/3/4 foto bebas konflik gerak isyarat."),
            ("Bar Kaca Cecair 4 Tab, Pemberitahuan & DM", "Navigasi terapung HarmonyOS 6 dengan carian 5 kategori, pemberitahuan API, DM E2EE dan 13 ikon Q rasmi."),
        ),
        wide_caption="Susun atur skrin lebar Qwitter: garis masa ArkUI V2 licin bersama pratonton media natif",
        duo_caption="Qwitter mudah alih: bar kaca cecair 4 tab terapung, carian 5 kategori dan pemapar foto progresif",
        whisper="Sumber terbuka MIT — menghimpunkan perbualan global masa nyata pada sekeping kaca natif yang jernih.",
    ),
    "fil-PH": LocalizedStoryBundle(
        paragraphs=(
            "Ganap na isinulat muli ang Qwitter 1.0.1 sa modular na ArkUI V2, pinalitan ang lumang background polling ng event-driven GraphQL/REST interception, naka-encrypt na SQLite cache, pre-tokenized rich text, at hiwalay na @ObservedV2 state bawat post para sa mas magaang pag-scroll.",
            "Malaking hakbang din ang naka-embed na libmpv + OHCodec hardware video pipeline na may Vulkan shader cache, lokal na Keep-Alive HLS/MP4 relay, at 2-slot ping-pong pre-warming para sa 1:1 vertical swipe at walang katapusang X ImmersiveMedia video stream. Kusang nagpapahinga ang background WebView upang mabawasan ang init, at maaari ring mag-download ng HLS video diretso sa gallery.",
            "Mas pulido ang araw-araw na pagbabasa: magkakaugnay ang sunod-sunod na thread reply at walang dobleng komento, isang pindot lang ang quoted tweet at larawan, may 1/2/3/4-photo grid, at purong ArkUI V2 progressive viewer. Pinag-iisa ng lumulutang na liquid-glass 4-tab bar ng HarmonyOS 6 ang 5-category search, API-first notifications, DM na may E2EE toggle, at 13 golden-bronze Q icon sa ilalim ng MIT license.",
        ),
        features=(
            ("ArkUI V2 Rewrite at Encrypted Cache", "Event-driven GraphQL/REST interception at hiwalay na @ObservedV2 state na nag-aalis ng lag at polling."),
            ("libmpv + OHCodec Video at Infinite Feed", "Vulkan shader cache, 2-slot pre-warming, awtomatikong WebView parking, at HLS download sa gallery."),
            ("Magkakaugnay na Thread at Purong V2 Viewer", "Malinis na comment tree, isang pindot sa quoted media, 1/2/3/4 photo grid, at swabeng progressive swipe."),
            ("Liquid-Glass 4-Tab Bar, Notifications at DM", "Lumulutang na nabigasyon sa HarmonyOS 6 na may 5-category search, API notifications, E2EE DM, at 13 Q icon."),
        ),
        wide_caption="Wide-screen layout ng Qwitter: swabeng ArkUI V2 timeline at native media preview",
        duo_caption="Mobile Qwitter: lumulutang na liquid-glass 4-tab bar, 5-category search, at progressive photo viewer",
        whisper="MIT open source — inilalagay ang pandaigdigang usapan sa isang malinaw at mabilis na native glass.",
    ),
    "sw": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1 imeandikwa upya kikamilifu kwa muundo wa moduli wa ArkUI V2, ikiondoa utafutaji wa mara kwa mara nyuma ya pazia na kutumia GraphQL/REST ya matukio, hifadhi ya SQLite iliyosimbwa, maandishi yaliyochakatwa mapema na hali huru za @ObservedV2 kwa kila chapisho.",
            "Video imepiga hatua kubwa kupitia injini ya maunzi ya libmpv + OHCodec yenye akiba ya Vulkan, daraja la ndani la HLS/MP4 Keep-Alive na maandalizi ya nafasi 2 kwa kutelezesha wima 1:1 na mtiririko usioisha wa video za X ImmersiveMedia. WebView za nyuma hupumzishwa kiotomatiki kupunguza joto, na video za HLS hupakuliwa moja kwa moja kwenye ghala.",
            "Usomaji wa kila siku umesafishwa: majibu ya nyuzi huunganishwa bila kurudia maoni, nukuu na picha zake hufunguka kwa mguso mmoja, gridi za picha 1/2/3/4 na kitazamaji cha ArkUI V2 halisi. Upau unaoelea wa kioo wenye vichupo 4 wa HarmonyOS 6 unaunganisha utafutaji wa makundi 5, arifa za API, ujumbe wa moja kwa moja wenye E2EE na aikoni 13 za Q chini ya leseni ya MIT.",
        ),
        features=(
            ("Uandishi Upya wa ArkUI V2 & Akiba Iliyosimbwa", "Ushughulikiaji wa matukio wa GraphQL/REST na hali huru za @ObservedV2 huondoa uzito na kuchelewa."),
            ("Video ya libmpv + OHCodec & Mtiririko Usioisha", "Akiba ya Vulkan, maandalizi ya nafasi 2, kupumzisha WebView dhidi ya joto na kupakua HLS kwenye ghala."),
            ("Nyuzi Zilizounganishwa & Kitazamaji cha V2", "Maoni yasiyorudiwa, kufungua picha zilizonukuliwa mara moja na kutelezesha picha bila mgongano."),
            ("Upau wa Kioo wa Vichupo 4, Arifa & DM", "Urambazaji unaoelea wa HarmonyOS 6 wenye utafutaji wa makundi 5, arifa za API, DM za E2EE na aikoni 13 za Q."),
        ),
        wide_caption="Mwonekano mpana wa Qwitter: mlisho laini wa ArkUI V2 pamoja na hakiki za media za asili",
        duo_caption="Qwitter kwenye simu: upau wa kioo wa vichupo 4, utafutaji wa makundi 5 na kitazamaji picha",
        whisper="Chanzo huria cha MIT — kikileta mijadala ya dunia ya wakati halisi katika kioo safi cha asili.",
    ),
    "ru-RU": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1 полностью переписан на модульной архитектуре ArkUI V2: вместо фонового опроса работают событийный перехват GraphQL/REST, мгновенный зашифрованный кэш SQLite, предварительно токенизированный текст и изолированные состояния @ObservedV2 для каждого поста, делая прокрутку лёгкой и экономичной.",
            "Видео вышло на новый уровень благодаря встроенному аппаратному конвейеру libmpv + OHCodec, кэшу шейдеров Vulkan, локальному Keep-Alive релею HLS/MP4 и двухслотовому прогреву. Плавный вертикальный свайп 1:1 и бесконечная лента X ImmersiveMedia работают без перегрева за счёт автоматической парковки фоновых WebView, а HLS-видео сохраняются прямо в системную галерею.",
            "Повседневное чтение доведено до идеала: последовательные ветки ответов связаны без дублей и пустых зазоров, цитируемые посты и их фото открываются в одно касание, сетки на 1/2/3/4 снимка дополнены чистым прогрессивным просмотрщиком на ArkUI V2. Парящая панель из жидкого стекла HarmonyOS 6 на 4 вкладки объединяет поиск по 5 категориям, API-уведомления, личные сообщения с переключением E2EE и 13 фирменных золотисто-бронзовых иконок Q под лицензией MIT.",
        ),
        features=(
            ("Переход на ArkUI V2 и шифрованный кэш", "Событийный перехват GraphQL/REST, зашифрованный SQLite и изолированные состояния @ObservedV2 без лишнего опроса."),
            ("Нативное видео libmpv + OHCodec и бесконечный поток", "Кэш Vulkan, 2-слотовый прогрев, парковка WebView для снижения нагрева и сохранение HLS-видео в галерею."),
            ("Связные ветки, быстрые цитаты и просмотрщик V2", "Деревья комментариев без дублей, открытие цитируемых медиа в касание и плавная прогрессивная галерея."),
            ("Стеклянная панель 4 вкладок, уведомления и ЛС", "Навигация HarmonyOS 6, поиск по 5 категориям, API-уведомления, ЛС с E2EE и 13 официальных иконок Q."),
        ),
        wide_caption="Широкоэкранный Qwitter: плавная лента ArkUI V2 рядом с нативными превью медиа",
        duo_caption="Мобильный Qwitter: парящая панель из 4 вкладок, поиск по 5 категориям и прогрессивный просмотрщик фото",
        whisper="Открытый код под лицензией MIT — живое мировое обсуждение на чистом нативном стекле HarmonyOS.",
    ),
    "pl-PL": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1 został modułowo przepisany w ArkUI V2, zastępując odpytywanie w tle zdarzeniowym przechwytywaniem GraphQL/REST, szyfrowanym cache SQLite, wstępnie tokenizowanym tekstem i odizolowanymi stanami @ObservedV2 dla każdego wpisu — co zapewnia lekkość i niższe zużycie energii.",
            "Wideo zyskało wbudowany potok sprzętowy libmpv + OHCodec z pamięcią shaderów Vulkan, lokalnym przekaźnikiem HLS/MP4 Keep-Alive i dwuslotowym podgrzewaniem. Płynne przewijanie pionowe 1:1 i nieskończony strumień X ImmersiveMedia działają chłodno dzięki automatycznemu parkowaniu WebView w tle, a filmy HLS zapisują się wprost do galerii.",
            "Dopracowano każdy detal lektury: połączone ciągi odpowiedzi bez duplikatów i luk, jedno kliknięcie do cytowanego wpisu lub jego zdjęcia, siatki 1/2/3/4 zdjęć i progresywna przeglądarka w czystym ArkUI V2. Pływający 4-kartowy pasek z płynnego szkła HarmonyOS 6 łączy wyszukiwanie w 5 kategoriach, powiadomienia API, DM z przełącznikiem E2EE oraz 13 złoto-brązowych ikon Q na licencji MIT.",
        ),
        features=(
            ("Przepisanie w ArkUI V2 i szyfrowany cache", "Zdarzeniowe GraphQL/REST, szyfrowany SQLite i izolowane stany @ObservedV2 bez zbędnego odpytywania."),
            ("Natywne wideo libmpv + OHCodec i nieskończony feed", "Cache Vulkan, 2-slotowe podgrzewanie, parkowanie WebView przeciw nagrzewaniu i pobieranie HLS do galerii."),
            ("Połączone wątki, szybkie cytaty i przeglądarka V2", "Czyste drzewa komentarzy, bezpośrednie otwieranie cytowanych zdjęć i siatki 1/2/3/4 bez konfliktów gestów."),
            ("Szklany pasek 4 kart, powiadomienia i DM", "Pływająca nawigacja HarmonyOS 6, wyszukiwanie 5 kategorii, powiadomienia API, DM E2EE i 13 ikon Q."),
        ),
        wide_caption="Qwitter na dużym ekranie: płynna oś czasu ArkUI V2 obok natywnych podglądów mediów",
        duo_caption="Mobilny Qwitter: pływający pasek 4 kart, wyszukiwanie w 5 kategoriach i progresywna przeglądarka zdjęć",
        whisper="Otwarte oprogramowanie MIT — globalna rozmowa na żywo zamknięta w przejrzystym, natywnym szkle.",
    ),
    "tr-TR": LocalizedStoryBundle(
        paragraphs=(
            "Qwitter 1.0.1, modüler ArkUI V2 mimarisiyle baştan yazıldı; arka plan yoklaması yerine olay güdümlü GraphQL/REST yakalama, şifreli SQLite önbelleği, ön işlenmiş zengin metin ve gönderi bazlı yalıtılmış @ObservedV2 durumlarıyla çok daha hafif ve akıcı kaydırma sunuyor.",
            "Gömülü libmpv + OHCodec donanım video hattı, Vulkan gölgelendirici önbelleği, yerel Keep-Alive HLS/MP4 aktarıcı ve 2 yuvalı ön ısıtma ile 1:1 dikey kaydırma ve sonsuz X ImmersiveMedia video akışı pürüzsüz çalışıyor. Arka plan WebView'leri ısınmayı azaltmak için otomatik park edilirken HLS videoları doğrudan galeriye indirilebiliyor.",
            "Günlük okuma deneyimi her ayrıntıda cilalandı: ardışık yanıt zincirleri birbirine bağlanıp tekrar eden yorumlar temizlendi, alıntılanan gönderi ve fotoğraflar tek dokunuşla açılıyor, 1/2/3/4 fotoğraf ızgaraları saf ArkUI V2 aşamalı görüntüleyiciyle buluşuyor. HarmonyOS 6 yüzen sıvı cam 4 sekmeli çubuğu; 5 kategorili arama, API öncelikli bildirimler, E2EE geçişli DM'ler ve 13 altın-bronz Q simgesini MIT lisansı altında bir araya getiriyor.",
        ),
        features=(
            ("ArkUI V2 Yenilemesi ve Şifreli Önbellek", "Olay güdümlü GraphQL/REST yakalama ve yalıtılmış @ObservedV2 durumları takılma ve yoklama yükünü bitirir."),
            ("libmpv + OHCodec Video ve Sonsuz Akış", "Vulkan önbelleği, 2 yuvalı ön ısıtma, ısınmayı azaltan WebView parkı ve galeriye HLS indirme desteği."),
            ("Bağlantılı Zincirler, Tek Dokunuş Alıntı ve V2 Görüntüleyici", "Boşluksuz temiz yorum ağaçları, alıntı görsellerini doğrudan açma ve çakışmasız aşamalı fotoğraf kaydırma."),
            ("Sıvı Cam 4 Sekmeli Çubuk, Bildirimler ve DM", "HarmonyOS 6 yüzen cam gezinme, 5 kategorili arama, API bildirimleri, E2EE DM ve 13 resmi Q simgesi."),
        ),
        wide_caption="Geniş ekranda Qwitter: akıcı ArkUI V2 zaman akışı ve yerel medya önizlemeleri yan yana",
        duo_caption="Mobil Qwitter: yüzen sıvı cam 4 sekmeli çubuk, 5 kategorili arama ve aşamalı fotoğraf görüntüleyici",
        whisper="MIT açık kaynak — küresel anlık sohbeti berrak ve hızlı bir yerel HarmonyOS camında topluyor.",
    ),
}


def resolve_flagship_slug_for_card(card_id: int | None, app_slugs: list[str] | None = None) -> str | None:
    # Prefer verified app_slugs over bare auto-increment card_id so self-hosted cards
    # whose ID happens to be 12 or 13 are never overwritten with Qflick/Qwitter copy.
    if app_slugs is not None and len(app_slugs) > 0:
        if len(app_slugs) == 1:
            slug = app_slugs[0].strip().lower()
            if slug in ("qflick", "qwitter"):
                return slug
        return None
    if card_id == QFLICK_STORY_CARD_ID:
        return "qflick"
    if card_id == QWITTER_STORY_CARD_ID:
        return "qwitter"
    return None


def get_flagship_card_meta(
    card_id: int | None,
    lang: str,
    *,
    app_slugs: list[str] | None = None,
) -> LocalizedCardMeta | None:
    slug = resolve_flagship_slug_for_card(card_id, app_slugs)
    if slug == "qflick":
        return QFLICK_CARD_I18N.get(lang) or QFLICK_CARD_I18N["en-US"]
    if slug == "qwitter":
        return QWITTER_CARD_I18N.get(lang) or QWITTER_CARD_I18N["en-US"]
    from .i18n_productivity_stories import get_productivity_card_meta
    prod_meta = get_productivity_card_meta(card_id, lang, app_slugs=app_slugs)
    if prod_meta is not None:
        return prod_meta
    from .i18n_dsh_go_story import get_dsh_go_card_meta
    return get_dsh_go_card_meta(card_id, lang, app_slugs=app_slugs)


def get_flagship_rich_story(slug: str, lang: str) -> LocalizedStoryBundle | None:
    key = (slug or "").strip().lower()
    if key == "qflick":
        return QFLICK_STORY_I18N.get(lang) or QFLICK_STORY_I18N["en-US"]
    if key == "qwitter":
        return QWITTER_STORY_I18N.get(lang) or QWITTER_STORY_I18N["en-US"]
    from .i18n_productivity_stories import get_productivity_rich_story
    prod_story = get_productivity_rich_story(key, lang)
    if prod_story is not None:
        return prod_story
    from .i18n_dsh_go_story import get_dsh_go_rich_story
    return get_dsh_go_rich_story(key, lang)


def localize_app_display_name(slug: str, raw_name: str, lang: str) -> str:
    from .i18n_productivity_stories import localize_productivity_app_name
    return localize_productivity_app_name(slug, raw_name, lang)
