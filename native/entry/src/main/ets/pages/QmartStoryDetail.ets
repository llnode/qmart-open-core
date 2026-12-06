import { common } from '@kit.AbilityKit';
import { deviceInfo } from '@kit.BasicServicesKit';
import { promptAction } from '@kit.ArkUI';
import { webview } from '@kit.ArkWeb';
import { QmartGlassButton } from '../components/QmartGlassButton';
import { QmartStatusBarBlurOverlay } from '../components/QmartTopBlur';
import { resolveEffectiveStoreDevice } from '../data/DisplayLayoutPolicy';
import { OpenCoreStoreActions } from '../data/OpenCoreStoreActions';
import { QmartApi } from '../data/QmartApi';
import { QmartI18n } from '../data/QmartI18n';

interface StoryRouteParams {
  cardId?: number;
  title?: string;
  slugs?: string;
}

@Entry
@Component
struct QmartStoryDetail {
  @StorageProp('darkMode') @Watch('onThemeChanged') darkMode: boolean = false;
  @StorageProp('qmartLocale') @Watch('onThemeChanged') locale: string = 'zh-Hans';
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
  @State openingSlug: string = '';

  private cardId: number = -101;
  private titleHint: string = '';
  private slugsHint: string = '';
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
      if (this.webAttached && data.story_html && data.story_html.length > 0) {
        this.webController.loadData(
          data.story_html,
          'text/html',
          'UTF-8',
          `${QmartApi.getBaseUrl()}/`,
          ''
        );
        this.pageRendered = true;
        this.loading = false;
        this.errorText = '';
      }
    } catch (err) {
      if (!this.disposed && !this.pageRendered) {
        this.loading = false;
        this.errorText = QmartI18n.tf('story_load_failed', { 'err': String(err) }, this.locale);
      }
    }
  }

  aboutToAppear(): void {
    this.disposed = false;
    const params = this.getUIContext().getRouter().getParams() as StoryRouteParams | undefined;
    this.cardId = params?.cardId !== undefined ? Number(params.cardId) : -101;
    this.titleHint = params?.title ?? '';
    this.slugsHint = params?.slugs ?? '';
    this.storyUrl = this.buildStoryPageUrl();
    this.pageStarted = false;
    this.pageRendered = false;
    this.fallbackAttempted = false;
    this.loading = true;
    this.errorText = '';
    this.startLoadWatchdog();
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

  private async openOfficialChannelForSlug(slug: string): Promise<void> {
    if (this.openingSlug.length > 0) {
      this.openAppDetail(slug);
      return;
    }
    this.openingSlug = slug;
    try {
      const detail = await QmartApi.getAppDetail(slug);
      const opened = await OpenCoreStoreActions.openAppOfficialChannel(this.abilityContext(), detail, this.locale);
      if (!opened) {
        this.openAppDetail(slug);
      }
    } catch (_) {
      this.openAppDetail(slug);
    } finally {
      this.openingSlug = '';
    }
  }

  private handleInterceptUrl(rawUrl: string): boolean {
    if (!rawUrl || rawUrl.startsWith('about:') || rawUrl.startsWith('data:')) {
      return false;
    }
    if (rawUrl.startsWith('qmart://app/')) {
      const slug = decodeURIComponent(rawUrl.substring('qmart://app/'.length).split('?')[0].split('#')[0]);
      if (slug.length > 0) {
        this.openAppDetail(slug);
      }
      return true;
    }
    if (rawUrl.startsWith('qmart://install/')) {
      const slug = decodeURIComponent(rawUrl.substring('qmart://install/'.length).split('?')[0].split('#')[0]);
      if (slug.length > 0) {
        this.openOfficialChannelForSlug(slug);
      }
      return true;
    }
    if (rawUrl.startsWith('qmart://upload')) {
      AppStorage.setOrCreate<number>('qmartSwitchTab', 2);
      this.getUIContext().getRouter().back();
      return true;
    }
    if (rawUrl.startsWith('http://') || rawUrl.startsWith('https://')) {
      // Allow the story page itself to load inside ArkWeb
      if (rawUrl.indexOf('/api/v1/explore/cards/') >= 0 && rawUrl.indexOf('/story.html') >= 0) {
        return false;
      }
      this.abilityContext().startAbility({
        action: 'ohos.want.action.viewData',
        entities: ['entity.system.browsable'],
        uri: rawUrl
      }).catch(() => {});
      return true;
    }
    return false;
  }

  build() {
    Stack({ alignContent: Alignment.TopStart }) {
      if (this.storyUrl.length > 0) {
        Web({ src: this.storyUrl, controller: this.webController })
          .width('100%')
          .height('100%')
          .backgroundColor(this.darkMode ? '#000000' : '#FAFAF8')
          .javaScriptAccess(true)
          .domStorageAccess(true)
          .fileAccess(false)
          .mixedMode(MixedMode.Compatible)
          .cacheMode(CacheMode.Default)
          .onControllerAttached(() => {
            this.webAttached = true;
            // Immediately ensure ArkWeb starts loading on fresh router push
            if (!this.pageStarted && !this.pageRendered && this.storyUrl.length > 0) {
              try {
                this.webController.loadUrl(this.storyUrl);
              } catch (_) {
                // ignore
              }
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
            const url = event.data.getRequestUrl();
            if (url.startsWith('qmart://')) {
              return this.handleInterceptUrl(url);
            }
            if (!event.data.isRequestGesture()) {
              return false;
            }
            return this.handleInterceptUrl(url);
          })
      }

      if (this.loading && this.errorText.length === 0) {
        Column({ space: 12 }) {
          LoadingProgress().width(32).height(32).color('#0A59F7')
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
          fixedWidth: 40,
          buttonHeight: 40,
          iconSize: 20,
          darkSurface: true,
          onTap: () => {
            this.getUIContext().getRouter().back();
          }
        })

        Blank().layoutWeight(1)

        QmartGlassButton({
          symbol: $r('sys.symbol.arrow_clockwise'),
          fixedWidth: 40,
          buttonHeight: 40,
          iconSize: 18,
          darkSurface: true,
          busy: this.loading,
          onTap: () => this.reloadStory()
        })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: this.statusBarInset + 8, bottom: 8 })
      .backgroundColor(Color.Transparent)
    }
    .width('100%')
    .height('100%')
    .backgroundColor(this.darkMode ? '#000000' : '#FAFAF8')
  }
}
