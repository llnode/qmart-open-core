/**
 * Qmart Open Core — Editorial Story Reader (Hardened ArkWeb Sandbox).
 *
 * Security invariants:
 * - JavaScript, DOM storage, file access, and mixed HTTP/HTTPS content are all disabled.
 * - Only the configured catalog server's `/api/v1/explore/cards/{id}/story.html` endpoint
 *   is allowed to load inside the WebView; non-gesture redirects are dropped unconditionally.
 * - User-tapped links support `qmart://` and `qmart-opencore://` in-app routes, safely
 *   route `install/<slug>` deep links to the in-app detail page (zero sideloading),
 *   and validate all external links through strict HTTPS checks.
 */
import { common } from '@kit.AbilityKit';
import { deviceInfo } from '@kit.BasicServicesKit';
import { router } from '@kit.ArkUI';
import { webview } from '@kit.ArkWeb';
import { QmartGlassButton } from '../components/QmartGlassButton';
import { isQmartPc2in1Device, QMART_PC_DECOR_RIGHT_INSET, QmartPcShell, safeQmartBack } from '../components/QmartPcSidebar';
import { QmartStatusBarBlurOverlay } from '../components/QmartTopBlur';
import { resolveEffectiveStoreDevice } from '../data/DisplayLayoutPolicy';
import { OpenCoreStoreActions } from '../data/OpenCoreStoreActions';
import { QmartApi, QmartAppSummary } from '../data/QmartApi';
import { QMART_DEFAULT_ACCENT } from '../data/QmartAppearance';
import { QmartI18n } from '../data/QmartI18n';
import { errorText } from '../jobs/ErrorText';

interface StoryRouteParams {
  cardId?: number;
  title?: string;
  slugs?: string;
}

@Entry
@Component
struct QmartStoryDetail {
  @StorageProp('darkMode') @Watch('onThemeChanged') darkMode: boolean = false;
  @StorageProp('qmartLocale') @Watch('onThemeChanged') locale: string = 'en-US';
  @StorageProp('qmartRtl') isRtl: boolean = false;
  @StorageProp('qmartAccent') accentColor: string = QMART_DEFAULT_ACCENT;
  @StorageProp('statusBarInset') statusBarInset: number = 38;
  @StorageProp('navigationBottomInset') navigationBottomInset: number = 20;
  @StorageProp('windowWidth') windowWidth: number = 412;
  @StorageProp('windowHeight') windowHeight: number = 820;
  @StorageProp('qmartDisplayWide') displayWide: boolean = false;
  @StorageProp('qmartForeground') @Watch('onForegroundStateChanged') appForeground: boolean = true;

  @State storyUrl: string = '';
  @State loading: boolean = true;
  @State errorText: string = '';
  @State pageVisible: boolean = true;

  private cardId: number = -101;
  private titleHint: string = '';
  private slugsHint: string = '';
  private storyApps: QmartAppSummary[] = [];
  private storyMetaLoading: boolean = false;
  private webController: webview.WebviewController = new webview.WebviewController();
  private webAttached: boolean = false;
  private pageStarted: boolean = false;
  private pageRendered: boolean = false;
  private fallbackAttempted: boolean = false;
  private disposed: boolean = false;
  private kickTimer: number = -1;
  private watchdogTimer: number = -1;

  private abilityContext(): common.UIAbilityContext {
    return this.getUIContext().getHostContext() as common.UIAbilityContext;
  }

  private effectiveStoryDevice(): string {
    return resolveEffectiveStoreDevice(
      String(deviceInfo.deviceType || ''),
      this.windowWidth,
      this.windowHeight,
      this.displayWide
    );
  }

  private buildStoryPageUrl(): string {
    const lang = this.locale || QmartI18n.currentLocale();
    const parts: string[] = [
      'edition=open_core',
      'os_family=harmonyos',
      `device=${encodeURIComponent(this.effectiveStoryDevice())}`,
      `theme=${this.darkMode ? 'dark' : 'light'}`,
      'mode=native',
      `lang=${encodeURIComponent(lang)}`
    ];
    if (this.slugsHint.length > 0) {
      parts.push(`slugs=${encodeURIComponent(this.slugsHint)}`);
    }
    if (this.titleHint.length > 0) {
      parts.push(`title=${encodeURIComponent(this.titleHint)}`);
    }
    return `${QmartApi.getBaseUrl()}/api/v1/explore/cards/${this.cardId}/story.html?${parts.join('&')}`;
  }

  private isAllowedStoryOriginUrl(rawUrl: string): boolean {
    const base = QmartApi.getBaseUrl().replace(/\/+$/, '');
    const prefix = `${base}/api/v1/explore/cards/`;
    if (!rawUrl.toLowerCase().startsWith(prefix.toLowerCase())) {
      return false;
    }
    const pathPart = rawUrl.substring(base.length).split('?')[0].split('#')[0];
    return /^\/api\/v1\/explore\/cards\/-?\d+\/story\.html$/i.test(pathPart);
  }

  private safeDecode(raw: string): string {
    try {
      return decodeURIComponent(raw).trim();
    } catch (_) {
      return raw.trim();
    }
  }

  private clearTimers(): void {
    if (this.kickTimer !== -1) {
      clearTimeout(this.kickTimer);
      this.kickTimer = -1;
    }
    if (this.watchdogTimer !== -1) {
      clearTimeout(this.watchdogTimer);
      this.watchdogTimer = -1;
    }
  }

  private startLoadWatchdog(): void {
    this.clearTimers();
    // 1. On HarmonyOS ArkWeb cold mount, explicitly kick loadUrl if onPageBegin hasn't started yet
    this.kickTimer = setTimeout(() => {
      if (this.disposed || this.pageStarted || this.pageRendered) {
        return;
      }
      if (this.webAttached && this.storyUrl.length > 0) {
        try {
          this.webController.loadUrl(this.storyUrl);
        } catch (_) {
          // ignore
        }
      }
    }, 240);

    // 2. If still not rendered after 3.2s, fetch story HTML directly via QmartApi and inject via loadData
    this.watchdogTimer = setTimeout(() => {
      if (this.disposed || this.pageRendered) {
        return;
      }
      if (!this.fallbackAttempted) {
        this.fallbackAttempted = true;
        this.loadStoryViaApiFallback();
      } else {
        this.loading = false;
      }
    }, 3200);
  }

  private rememberStoryMetadata(apps: QmartAppSummary[] | undefined, title?: string): void {
    if (apps && apps.length > 0) {
      this.storyApps = apps;
      if (this.slugsHint.trim().length === 0) {
        this.slugsHint = apps
          .map((a: QmartAppSummary) => (a.slug ?? '').trim())
          .filter((s: string) => s.length > 0)
          .join(',');
      }
    }
    if (this.titleHint.trim().length === 0 && title && title.trim().length > 0) {
      this.titleHint = title.trim();
    }
  }

  private async hydrateStoryMetadataIfNeeded(): Promise<void> {
    if (this.disposed || this.storyMetaLoading || this.slugsHint.trim().length > 0) {
      return;
    }
    this.storyMetaLoading = true;
    try {
      const data = await QmartApi.getExploreCardStory(
        this.cardId,
        this.effectiveStoryDevice(),
        this.darkMode,
        this.slugsHint,
        this.titleHint,
        this.locale || QmartI18n.currentLocale()
      );
      if (this.disposed) {
        return;
      }
      this.rememberStoryMetadata(data.apps, data.title);
    } catch (_) {
      // Best-effort metadata hydration for deep-link entry (`qmart-opencore://story/{cardId}`)
    } finally {
      this.storyMetaLoading = false;
    }
  }

  private async loadStoryViaApiFallback(): Promise<void> {
    if (this.disposed) {
      return;
    }
    try {
      const data = await QmartApi.getExploreCardStory(
        this.cardId,
        this.effectiveStoryDevice(),
        this.darkMode,
        this.slugsHint,
        this.titleHint,
        this.locale || QmartI18n.currentLocale()
      );
      if (this.disposed) {
        return;
      }
      this.rememberStoryMetadata(data.apps, data.title);
      if (this.webAttached && data.story_html && data.story_html.length > 0) {
        this.webController.loadData(
          data.story_html,
          'text/html',
          'UTF-8',
          `${QmartApi.getBaseUrl()}/api/v1/explore/cards/${this.cardId}/story.html`,
          ''
        );
        this.pageRendered = true;
        this.loading = false;
        this.errorText = '';
      }
    } catch (err) {
      if (!this.disposed && !this.pageRendered) {
        this.loading = false;
        this.errorText = QmartI18n.tf('story_load_failed', { 'err': errorText(err) }, this.locale);
      }
    }
  }

  aboutToAppear(): void {
    this.disposed = false;
    const params = this.getUIContext().getRouter().getParams() as StoryRouteParams | undefined;
    const parsedId = params?.cardId !== undefined ? Number(params.cardId) : -101;
    this.cardId = Number.isFinite(parsedId) ? Math.trunc(parsedId) : -101;
    this.titleHint = params?.title ?? '';
    this.slugsHint = params?.slugs ?? '';
    this.storyApps = [];
    this.storyMetaLoading = false;
    this.storyUrl = this.buildStoryPageUrl();
    this.pageStarted = false;
    this.pageRendered = false;
    this.fallbackAttempted = false;
    this.loading = true;
    this.errorText = '';
    this.startLoadWatchdog();
    if (this.slugsHint.trim().length === 0) {
      this.hydrateStoryMetadataIfNeeded();
    }
  }

  aboutToDisappear(): void {
    this.disposed = true;
    this.pageVisible = false;
    if (this.webAttached) {
      try {
        this.webController.stop();
        this.webController.onInactive();
      } catch (_) {
        // ignore if already detached
      }
    }
    this.webAttached = false;
    this.clearTimers();
  }

  private onForegroundStateChanged(): void {
    if (!this.webAttached) {
      return;
    }
    try {
      if (this.appForeground && this.pageVisible) {
        this.webController.onActive();
      } else {
        this.webController.onInactive();
      }
    } catch (_) {
      // ignore if controller detaching
    }
  }

  onPageShow(): void {
    this.pageVisible = true;
    if (this.webAttached) {
      try {
        this.webController.onActive();
      } catch (_) {
        // ignore
      }
    }
    if (this.webAttached && !this.pageRendered && !this.pageStarted && this.storyUrl.length > 0) {
      try {
        this.webController.loadUrl(this.storyUrl);
      } catch (_) {
        // ignore
      }
    }
  }

  onPageHide(): void {
    this.pageVisible = false;
    if (this.webAttached) {
      try {
        this.webController.onInactive();
      } catch (_) {
        // ignore
      }
    }
  }

  private onThemeChanged(): void {
    if (this.disposed) {
      return;
    }
    this.reloadStory();
  }

  private reloadStory(): void {
    const nextUrl = this.buildStoryPageUrl();
    this.storyUrl = nextUrl;
    this.pageStarted = false;
    this.pageRendered = false;
    this.fallbackAttempted = false;
    this.loading = true;
    this.errorText = '';
    if (this.webAttached) {
      try {
        this.webController.loadUrl(nextUrl);
      } catch (_) {
        // ignore if controller detaching
      }
    }
    this.startLoadWatchdog();
  }

  private openAppDetail(slug: string): void {
    this.getUIContext().getRouter().pushUrl({
      url: 'pages/QmartDetail',
      params: { slug: slug }
    }).catch(() => {});
  }

  private openStoryCard(cardId: number): void {
    this.getUIContext().getRouter().pushUrl({
      url: 'pages/QmartStoryDetail',
      params: { cardId: cardId }
    }).catch(() => {});
  }

  private handleGestureInterceptUrl(rawUrl: string): boolean {
    const url = (rawUrl || '').trim();
    if (url.length === 0) {
      return true;
    }

    // Safely route `qmart://install/<slug>` and `qmart-opencore://install/<slug>` to the in-app detail page
    // (zero sideloading; prevents dead clicks when editorial story HTML emits install deep links).
    const installMatch = /^qmart(?:-opencore)?:\/\/install\/([^/?#]+)/i.exec(url);
    if (installMatch && installMatch[1]) {
      const slug = this.safeDecode(installMatch[1]);
      if (slug.length > 0) {
        this.openAppDetail(slug);
      }
      return true;
    }
    if (/^qmart(?:-opencore)?:\/\/install(?:[/?#].*)?$/i.test(url)) {
      return true;
    }

    const appMatch = /^qmart(?:-opencore)?:\/\/(?:app|apps)\/([^/?#]+)/i.exec(url);
    if (appMatch && appMatch[1]) {
      const slug = this.safeDecode(appMatch[1]);
      if (slug.length > 0) {
        this.openAppDetail(slug);
      }
      return true;
    }

    const storyMatch = /^qmart(?:-opencore)?:\/\/story\/(-?\d+)(?:[/?#].*)?$/i.exec(url);
    if (storyMatch && storyMatch[1]) {
      const nextId = parseInt(storyMatch[1], 10);
      if (Number.isFinite(nextId)) {
        this.openStoryCard(nextId);
      }
      return true;
    }

    if (/^qmart(?:-opencore)?:\/\/upload(?:[/?#].*)?$/i.test(url)) {
      AppStorage.setOrCreate<number>('qmartSwitchTab', 2);
      this.getUIContext().getRouter().pushUrl(
        { url: 'pages/QmartHome' },
        router.RouterMode.Single
      ).catch(() => {});
      return true;
    }

    if (OpenCoreStoreActions.isOfficialAppGalleryUrl(url)) {
      OpenCoreStoreActions.openOfficialStoreUrl(this.abilityContext(), url, this.locale, 'appgallery');
      return true;
    }
    if (OpenCoreStoreActions.isOfficialAppTestUrl(url)) {
      OpenCoreStoreActions.openOfficialStoreUrl(this.abilityContext(), url, this.locale, 'apptest');
      return true;
    }
    if (OpenCoreStoreActions.isAllowedExternalUrl(url)) {
      this.abilityContext().startAbility({
        action: 'ohos.want.action.viewData',
        entities: ['entity.system.browsable'],
        uri: url
      }).catch(() => {});
      return true;
    }

    // Block all unknown / unsafe schemes by default
    return true;
  }

  onBackPress(): boolean {
    safeQmartBack(this.getUIContext());
    return true;
  }

  build() {
    Column() {
      QmartPcShell({ activePage: 'story' }) {
        Stack({ alignContent: Alignment.TopStart }) {
      if (this.storyUrl.length > 0) {
        Web({ src: this.storyUrl, controller: this.webController })
          .width('100%')
          .height('100%')
          .backgroundColor(this.darkMode ? '#000000' : '#FAFAF8')
          .javaScriptAccess(false)
          .domStorageAccess(false)
          .fileAccess(false)
          .mixedMode(MixedMode.None)
          .cacheMode(CacheMode.Default)
          .onControllerAttached(() => {
            if (!this.disposed) {
              this.webAttached = true;
            }
          })
          .onDisAppear(() => {
            this.webAttached = false;
          })
          .onPageBegin(() => {
            if (!this.disposed) {
              this.pageStarted = true;
              this.errorText = '';
            }
          })
          .onProgressChange((event) => {
            if (!this.disposed && event && event.newProgress >= 70) {
              this.pageRendered = true;
              this.loading = false;
              this.clearTimers();
            }
          })
          .onFirstContentfulPaint(() => {
            if (!this.disposed) {
              this.pageRendered = true;
              this.loading = false;
              this.clearTimers();
            }
          })
          .onPageEnd(() => {
            if (!this.disposed) {
              this.pageRendered = true;
              this.loading = false;
              this.clearTimers();
            }
          })
          .onErrorReceive((event) => {
            if (!this.disposed && event && event.request.isMainFrame()) {
              if (event.error.getErrorCode() === -3) {
                return;
              }
              if (!this.fallbackAttempted) {
                this.fallbackAttempted = true;
                this.loadStoryViaApiFallback();
              } else {
                this.loading = false;
                this.errorText = QmartI18n.tf(
                  'story_load_failed',
                  { 'err': event.error.getErrorInfo() || QmartI18n.t('story_network_retry', this.locale) },
                  this.locale
                );
              }
            }
          })
          .onLoadIntercept((event) => {
            if (this.disposed) {
              return true;
            }
            const url = (event.data.getRequestUrl() || '').trim();
            if (url.length === 0) {
              return true;
            }
            if (url === 'about:blank' || this.isAllowedStoryOriginUrl(url)) {
              return false;
            }
            const low = url.toLowerCase();
            if (
              low.startsWith('data:') ||
              low.startsWith('javascript:') ||
              low.startsWith('file:') ||
              low.startsWith('vbscript:') ||
              low.startsWith('blob:')
            ) {
              return true;
            }
            if (!event.data.isRequestGesture()) {
              return true;
            }
            return this.handleGestureInterceptUrl(url);
          })
      }

      if (this.loading && this.errorText.length === 0) {
        Column({ space: 12 }) {
          LoadingProgress().width(32).height(32).color(this.accentColor)
          Text(QmartI18n.t('story_loading', this.locale))
            .fontSize(13)
            .fontColor(this.darkMode ? '#9CA3AF' : '#6B7280')
        }
        .width('100%')
        .height('100%')
        .backgroundColor(this.darkMode ? '#CC000000' : '#CCFAFAF8')
        .justifyContent(FlexAlign.Center)
        .alignItems(HorizontalAlign.Center)
        .hitTestBehavior(HitTestMode.None)
      }

      if (this.errorText.length > 0) {
        Column({ space: 14 }) {
          Text(this.errorText)
            .fontSize(14)
            .fontColor(this.darkMode ? '#9CA3AF' : '#6B7280')
            .textAlign(TextAlign.Center)
            .padding({ left: 24, right: 24 })
          QmartGlassButton({
            label: QmartI18n.t('reload', this.locale),
            filled: true,
            buttonHeight: 40,
            onTap: () => this.reloadStory()
          })
        }
        .width('100%')
        .height('100%')
        .backgroundColor(this.darkMode ? '#000000' : '#FAFAF8')
        .justifyContent(FlexAlign.Center)
        .alignItems(HorizontalAlign.Center)
      }

      // Soft feathered status-bar gradient blur (ZERO opaque bar background!)
      QmartStatusBarBlurOverlay({
        statusBarInset: this.statusBarInset,
        extraHeight: 48,
        darkSurface: true
      })

      // Completely transparent floating Liquid Glass navigation controls
      Row({ space: 10 }) {
        QmartGlassButton({
          symbol: $r('sys.symbol.chevron_left'),
          liquidGlass: true,
          fixedWidth: 40,
          buttonHeight: 40,
          iconSize: 20,
          darkSurface: true,
          onTap: () => {
            safeQmartBack(this.getUIContext());
          }
        })

        Blank().layoutWeight(1)

        QmartGlassButton({
          symbol: $r('sys.symbol.arrow_clockwise'),
          liquidGlass: true,
          fixedWidth: 40,
          buttonHeight: 40,
          iconSize: 18,
          darkSurface: true,
          busy: this.loading,
          onTap: () => this.reloadStory()
        })
      }
      .width('100%')
      .padding({
        left: 16,
        right: isQmartPc2in1Device() ? QMART_PC_DECOR_RIGHT_INSET : 16,
        top: this.statusBarInset + 8,
        bottom: 8
      })
      .backgroundColor(Color.Transparent)
        }
        .width('100%')
        .height('100%')
        .backgroundColor(this.darkMode ? '#000000' : '#FAFAF8')
      }
    }
    .width('100%')
    .height('100%')
    .direction(this.isRtl ? Direction.Rtl : Direction.Ltr)
  }
}
