/**
 * Qmart Open Core — Main Storefront Shell (Explore / Apps / Developer / Me).
 *
 * Key architecture & Open Core compliance invariants:
 * - Regional official-channel filtering: only apps with valid HTTPS Huawei AppGallery
 *   or AppTest channels available in the user's region are rendered as actionable items.
 * - SDK 24/25 compatibility: HarmonyOS API 26 Liquid Glass floating `Tabs` (`.barFloatingStyle`)
 *   is guarded by `deviceInfo.sdkApiVersion >= 26`, degrading smoothly to a frosted capsule bar.
 * - Privacy & opt-out: startup telemetry heartbeat and crowdsourced release probe respect
 *   the persisted telemetry toggle and flush any offline opt-out first.
 */
import { bundleManager, common } from '@kit.AbilityKit';
import { promptAction, uiMaterial } from '@kit.ArkUI';
import { deviceInfo, pasteboard } from '@kit.BasicServicesKit';
import {
  AppGalleryPillButton,
  ExploreCardSection,
  HeroStoryCard,
  QmartAppIcon
} from '../components/ExploreComponents';
import { AppMediaManagerPanel } from '../components/AppMediaManagerPanel';
import { AppThemeBackground } from '../components/AppThemeBackground';
import { QmartGlassButton } from '../components/QmartGlassButton';
import {
  isQmartPc2in1Device,
  QMART_PC_DECOR_RIGHT_INSET,
  QMART_PC_SIDEBAR_WIDTH,
  QmartPcSidebar,
  useQmartPcSidebar
} from '../components/QmartPcSidebar';
import { QmartResizableSplit, QMART_SPLIT_DEFAULT_WIDTH } from '../components/QmartResizableSplit';
import { QmartStatusBarBlurOverlay } from '../components/QmartTopBlur';
import { QmartSettingsContent } from './Settings';
import { StaffReviewHub } from '../components/StaffReviewHub';
import { StoreCategoriesSection, StoreHeroSwiper, TriadAppShelf, VerifiedShieldIcon } from '../components/StoreShelves';
import { isQmartWideUi, resolveEffectiveStoreDevice } from '../data/DisplayLayoutPolicy';
import { CustomRepoTracker, TrackedCustomRepo } from '../data/CustomRepoTracker';
import { LazyListDataSource } from '../data/LazyListDataSource';
import { SearchHistoryStore } from '../data/SearchHistoryStore';
import { OpenCoreStoreActions } from '../data/OpenCoreStoreActions';
import {
  formatQmartMinApi,
  QmartApi,
  QmartAppDetail,
  QmartAppsHomeData,
  QmartAppSummary,
  QmartExploreCard,
  QmartGoogleLoginStart,
  QmartLatestSelfRelease,
  QmartRegionInfo,
  QmartStoreShelfSection
} from '../data/QmartApi';
import { RecentDownloadsStore } from '../data/RecentDownloadsStore';
import {
  QMART_DEFAULT_ACCENT,
  QMART_DEFAULT_MATERIAL_INDEX,
  QMART_DEFAULT_TAB_HEIGHT,
  QmartAppearance
} from '../data/QmartAppearance';
import { QmartI18n } from '../data/QmartI18n';
import { I18n } from '../data/I18n';
import { QmartUpdateService } from '../data/QmartUpdateService';
import { errorText } from '../jobs/ErrorText';
import { WindowDisplayAdapter } from '../jobs/WindowDisplayAdapter';

const DEFAULT_CATEGORIES: string[] = ['精选', '效率工具', '影音娱乐', '社交通讯', '阅读资讯', '开发调试', '系统增强', '生活服务', '游戏'];

interface ExploreWideRow {
  rowKey: string;
  fixedHeight: number;
  cards: QmartExploreCard[];
}

type OpenCoreMeDetailKind = 'settings' | 'custom_repos';

function isHeroVisualCardType(cardType: string): boolean {
  return cardType === 'hero_story' || cardType === 'hero_multi_dock' || cardType === 'spotlight_app' || cardType === 'video_spotlight';
}

function isFullWidthWideCardType(cardType: string): boolean {
  return cardType === 'screenshot_showcase' || cardType === 'horizontal_carousel' || cardType === 'editorial_banner';
}

function isCompactWideCardType(cardType: string): boolean {
  return cardType === 'compact_app_card';
}

function isTallPairWideCardType(cardType: string): boolean {
  return cardType === 'app_list_shelf' || cardType === 'collection_grid' || cardType === 'two_column_pair' || cardType === 'rank_chart';
}

/**
 * Packs Explore cards into uniform-height AppGallery PC/Tablet rows so cards never leave jagged vertical holes:
 * - Visual Hero cards (`hero_story`, `hero_multi_dock`, `spotlight_app`, `video_spotlight`) pair 2-up (or 3-up on ultra-wide >= 1180vp) at equal 352vp height.
 * - Compact single-app banners (`compact_app_card`) pair only with other compact cards 2-up (or span 100% width solo) at 178vp height.
 * - Wide showcase cards (`screenshot_showcase`, `horizontal_carousel`, `editorial_banner`, or unknown fallback cards) span full 100% width cleanly.
 * - Grouped list / dual / collection cards (`app_list_shelf`, `rank_chart`, `collection_grid`, `two_column_pair`) pair 2-up at equal 420vp height.
 */
function buildWideExploreRows(cards: QmartExploreCard[], winWidth: number): ExploreWideRow[] {
  const rows: ExploreWideRow[] = [];
  const heroCols = winWidth >= 1180 ? 3 : 2;
  let heroBuf: QmartExploreCard[] = [];
  let compactBuf: QmartExploreCard[] = [];
  let pairBuf: QmartExploreCard[] = [];

  const flushHero = (): void => {
    while (heroBuf.length > 0) {
      let take = heroCols;
      if (heroBuf.length === 4) {
        take = 2;
      } else if (heroBuf.length < take) {
        take = heroBuf.length;
      }
      const slice = heroBuf.slice(0, take);
      heroBuf = heroBuf.slice(take);
      rows.push({
        rowKey: `hero-${slice.map((c: QmartExploreCard) => String(c.id)).join('_')}`,
        fixedHeight: 0,
        cards: slice
      });
    }
  };

  const flushCompact = (): void => {
    while (compactBuf.length > 0) {
      const slice = compactBuf.slice(0, 2);
      compactBuf = compactBuf.slice(2);
      rows.push({
        rowKey: `compact-${slice.map((c: QmartExploreCard) => String(c.id)).join('_')}`,
        fixedHeight: 0,
        cards: slice
      });
    }
  };

  const flushPair = (): void => {
    while (pairBuf.length > 0) {
      const slice = pairBuf.slice(0, 2);
      pairBuf = pairBuf.slice(2);
      rows.push({
        rowKey: `pair-${slice.map((c: QmartExploreCard) => String(c.id)).join('_')}`,
        fixedHeight: slice.length === 2 ? 420 : 0,
        cards: slice
      });
    }
  };

  for (let i = 0; i < cards.length; i++) {
    const c = cards[i];
    if (isHeroVisualCardType(c.card_type)) {
      flushCompact();
      flushPair();
      heroBuf.push(c);
    } else if (isCompactWideCardType(c.card_type)) {
      flushHero();
      flushPair();
      compactBuf.push(c);
      if (compactBuf.length >= 2) {
        flushCompact();
      }
    } else if (isTallPairWideCardType(c.card_type)) {
      flushHero();
      flushCompact();
      pairBuf.push(c);
      if (pairBuf.length >= 2) {
        flushPair();
      }
    } else if (isFullWidthWideCardType(c.card_type)) {
      flushHero();
      flushCompact();
      flushPair();
      rows.push({
        rowKey: `full-${c.id}`,
        fixedHeight: 0,
        cards: [c]
      });
    } else {
      flushHero();
      flushCompact();
      flushPair();
      rows.push({
        rowKey: `full-${c.id}`,
        fixedHeight: 0,
        cards: [c]
      });
    }
  }
  flushHero();
  flushCompact();
  flushPair();
  return rows;
}

function detectQmartDevice(windowWidthVp: number = 0, windowHeightVp: number = 0, displayWide: boolean = false): string {
  return resolveEffectiveStoreDevice(String(deviceInfo.deviceType || ''), windowWidthVp, windowHeightVp, displayWide);
}

/**
 * Applies HarmonyOS SDK 26 floating Liquid Glass tab bar styling only on API 26+
 * runtimes, keeping API 24/25 compatible builds free of compile-time SDK warnings
 * and runtime missing-method crashes.
 */
class FloatingTabsStyleModifier implements AttributeModifier<TabsAttribute> {
  private barWidth: number;
  private bottomMargin: number;
  private material: uiMaterial.ImmersiveMaterial | undefined;

  constructor(barWidth: number, bottomMargin: number, material: uiMaterial.ImmersiveMaterial | undefined) {
    this.barWidth = barWidth;
    this.bottomMargin = bottomMargin;
    this.material = material;
  }

  applyNormalAttribute(instance: TabsAttribute): void {
    try {
      // Short-circuit on sdkApiVersion and runtime typeof check for API 24/25 runtimes
      // where apiAvailable does not exist, then nest standalone apiAvailable('26.0.0')
      // for SDK 26 static compatibility checks.
      if (deviceInfo.sdkApiVersion >= 26 && this.material !== undefined && typeof deviceInfo.apiAvailable === 'function') {
        if (deviceInfo.apiAvailable('26.0.0')) {
          instance.barFloatingStyle({
            barWidth: {
              smallBarWidth: this.barWidth,
              mediumBarWidth: this.barWidth,
              largeBarWidth: this.barWidth
            },
            barSideMargin: 16,
            barBottomMargin: this.bottomMargin,
            maskHeight: 0,
            maskColor: Color.Transparent,
            systemMaterial: this.material
          });
        }
      }
    } catch (_) {
      // Gracefully fall back to standard capsule bar if floating style is unsupported at runtime.
    }
  }
}

@Entry
@Component
struct QmartHome {
  // ==========================================================================
  // State & AppStorage Bindings
  // ==========================================================================
  @StorageProp('darkMode') @Watch('rebuildSearchGlass') darkMode: boolean = false;
  @StorageProp('statusBarInset') statusBarInset: number = 38;
  @StorageProp('navigationBottomInset') navigationBottomInset: number = 20;
  @StorageProp('windowWidth') @Watch('onViewportMetricsChanged') windowWidth: number = 412;
  @StorageProp('windowHeight') @Watch('onViewportMetricsChanged') windowHeight: number = 820;
  @StorageProp('qmartDisplayWide') @Watch('onViewportMetricsChanged') displayWide: boolean = false;
  @StorageProp('qmartBigScreenLandscape') bigScreenLandscape: boolean = false;
  @StorageProp('qmartExternalCastDetected') externalCastDetected: boolean = false;
  @StorageProp('materialMode') @Watch('rebuildSearchGlass') materialMode: string = 'adaptive';
  @StorageProp('qmartLocale') @Watch('onLocaleChanged') locale: string = 'zh-Hans';
  @StorageProp('appLanguage') appLanguage: string = 'zh';
  @StorageProp('qmartRtl') isRtl: boolean = false;
  @StorageProp('qmartTabHeight') tabHeight: number = QMART_DEFAULT_TAB_HEIGHT;
  @StorageProp('qmartTabMaterial') @Watch('rebuildSearchGlass') tabMaterialIndex: number = QMART_DEFAULT_MATERIAL_INDEX;
  @StorageProp('qmartAccent') @Watch('rebuildSearchGlass') accentColor: string = QMART_DEFAULT_ACCENT;
  @StorageProp('qmartHideDeveloperTab') @Watch('onHideDeveloperTabChanged') hideDeveloperTab: boolean = false;
  @StorageProp('qmartSelfUpdateAvailable') selfUpdateAvailable: boolean = false;
  @StorageProp('qmartSelfUpdateVersion') selfUpdateVersion: string = '';
  @StorageProp('qmartForegroundTick') @Watch('onAppForeground') foregroundTick: number = 0;
  @StorageProp('qmartForeground') @Watch('onForegroundStateChanged') appForeground: boolean = true;
  @StorageProp('qmartSwitchTab') @Watch('onExternalSwitchTab') pendingSwitchTab: number = -1;
  @StorageProp('qmartPendingSearchQuery') @Watch('onPendingSearchQuery') pendingSearchQuery: string = '';
  @StorageProp('qmartAuthExpiredTick') @Watch('onAuthExpired') authExpiredTick: number = 0;

  @State currentTab: number = 0;
  @State pcSettingsOpen: boolean = false;
  @State meDetailKind: OpenCoreMeDetailKind = 'settings';
  @State meSplitSidebarWidth: number = QMART_SPLIT_DEFAULT_WIDTH;
  @State meDetailResetSignal: number = 0;
  private meDetailBackHandler?: () => boolean = undefined;
  @State pageVisible: boolean = true;
  private tabHistory: number[] = [];

  // Store & Explore state
  @State exploreCards: QmartExploreCard[] = [];
  @State todayExploreCards: QmartExploreCard[] = [];
  @State historyExploreCards: QmartExploreCard[] = [];
  @State appsHome: QmartAppsHomeData | undefined = undefined;
  @State apps: QmartAppSummary[] = [];
  @State categories: string[] = DEFAULT_CATEGORIES;
  @State selectedCategory: string = '精选';
  @State searchOpen: boolean = false;
  @State searchText: string = '';
  @State submittedSearchQuery: string = '';
  @State searchHistory: string[] = [];
  @State tabBarMaterial: uiMaterial.ImmersiveMaterial | undefined = undefined;
  @State installedTick: number = 0;
  @State exploreDisplayCount: number = 0;
  @State searchDisplayCount: number = 0;
  @State selfVersionName: string = '1.0.52';
  private tabBeforeSearch: number = 0;
  private explorePhoneDataSource: LazyListDataSource<QmartExploreCard> = new LazyListDataSource<QmartExploreCard>();
  private exploreHistoryDataSource: LazyListDataSource<QmartExploreCard> = new LazyListDataSource<QmartExploreCard>();
  private exploreWideDataSource: LazyListDataSource<ExploreWideRow> = new LazyListDataSource<ExploreWideRow>();
  private searchAppsDataSource: LazyListDataSource<QmartAppSummary> = new LazyListDataSource<QmartAppSummary>();
  @State loadingExplore: boolean = false;
  @State loadingApps: boolean = false;
  @State refreshingExplore: boolean = false;
  @State refreshingApps: boolean = false;
  @State viewportHeight: number = 820;
  @State bannerError: string = '';
  @State appsError: string = '';
  @State checkingUpdates: boolean = false;
  @State regionInfo: QmartRegionInfo | undefined = undefined;
  @State loadingRegion: boolean = false;
  @State customRepos: TrackedCustomRepo[] = [];
  @State customRepoModalOpen: boolean = false;
  @State customRepoBusy: boolean = false;
  @State editingCustomRepoId: string = '';
  @State customRepoInput: string = '';
  @State customNameInput: string = '';
  @State customPrefixInput: string = '';
  @State customIncludePre: boolean = false;
  @State customRepoError: string = '';

  // In-app developer upload & Auth (Google Login + Email Login + Create Account)
  @State devAuthMode: string = 'login'; // 'login' | 'register'
  @State devEmail: string = '';
  @State devUsername: string = '';
  @State devRegDisplayName: string = '';
  @State devGithubHandle: string = '';
  @State devPassword: string = '';
  @State devLoggedIn: boolean = false;
  @State devDisplayName: string = '';
  @State devUserEmail: string = '';
  @State devUserRole: string = 'developer';
  @State devWorkspaceTab: string = 'queues'; // 'queues' | 'apps' (for volunteer/admin)
  @State staffReviewRefreshTick: number = 0;
  @State googleTx: QmartGoogleLoginStart | undefined = undefined;
  @State mySubmittedApps: QmartAppSummary[] = [];
  @State devViewMode: string = 'workspace'; // 'workspace' | 'wizard'
  @State wizardStep: number = 1; // 1 | 2 | 3
  @State wizardApp: QmartAppDetail | undefined = undefined;
  @State private wizardImporting: boolean = false;
  @State wizardLoadingApp: boolean = false;
  @State wizardSavingLinks: boolean = false;
  @State wizardSyncing: boolean = false;
  @State wizardSubmitting: boolean = false;
  @State wizardCuratedMode: boolean = true;
  @State importRepo: string = '';
  @State importPrefix: string = '';
  @State importIncludePrerelease: boolean = false;
  @State showAdvancedImportOptions: boolean = false;
  @State importAppGalleryUrl: string = '';
  @State importAppTestUrl: string = '';
  @State importAppGalleryRegions: string[] = ['GLOBAL'];
  @State importAppTestRegions: string[] = ['GLOBAL'];
  @State wizardStoreAppGallery: string = '';
  @State wizardStoreAppTest: string = '';
  @State wizardStoreAppGalleryRegions: string[] = ['GLOBAL'];
  @State wizardStoreAppTestRegions: string[] = ['GLOBAL'];
  @State importCategory: string = '效率工具';
  @State devBusy: boolean = false;
  @State devMessage: string = '';
  @State devMessageError: boolean = false;

  private googlePollTimer: number = -1;
  private googlePollSeq: number = 0;
  private googlePollActiveSeq: number = 0;
  private googlePollFailures: number = 0;
  private startupCheckTimer: number = -1;
  private launchProbeTimer: number = -1;
  private searchFocusTimers: number[] = [];
  private exploreReqSeq: number = 0;
  private appsReqSeq: number = 0;
  private regionReqSeq: number = 0;
  private devAppsReqSeq: number = 0;
  private devSessionGen: number = 0;
  private wizardOpGen: number = 0;
  private disposed: boolean = false;
  private lastDevAppsFetchAt: number = 0;
  private tabController: TabsController = new TabsController();
  private compactTabController: TabsController = new TabsController();

  @State selfUpdatePromptOpen: boolean = false;
  @State selfUpdateRelease: QmartLatestSelfRelease | undefined = undefined;

  private deviceKind: string = detectQmartDevice();
  private lastLoadedExploreDevice: string = '';

  // ==========================================================================
  // Lifecycle, Viewport & Search Controllers
  // ==========================================================================

  private abilityContext(): common.UIAbilityContext {
    return this.getUIContext().getHostContext() as common.UIAbilityContext;
  }

  aboutToAppear(): void {
    this.disposed = false;
    this.rebuildSearchGlass();
    this.syncDevSessionFromStore(false);
    this.loadStorefront();
    this.loadRegionInfo();
    SearchHistoryStore.load(this.abilityContext())
      .then((items: string[]) => {
        if (!this.disposed) {
          this.searchHistory = items;
        }
      })
      .catch(() => {});
    CustomRepoTracker.load(this.abilityContext())
      .then((items: TrackedCustomRepo[]) => {
        if (!this.disposed) {
          this.customRepos = items;
        }
      })
      .catch(() => {});
    bundleManager.getBundleInfoForSelf(bundleManager.BundleFlag.GET_BUNDLE_INFO_DEFAULT)
      .then((info: bundleManager.BundleInfo) => {
        if (!this.disposed && info.versionName && info.versionName.length > 0) {
          this.selfVersionName = info.versionName;
        }
      })
      .catch(() => {});
    QmartApi.flushPendingTelemetryOptOut(this.abilityContext()).catch(() => {});
    // Single lightweight crowdsourced GitHub release probe per app open (deferred 3.5s, foreground only)
    this.launchProbeTimer = setTimeout(() => {
      this.launchProbeTimer = -1;
      if (this.disposed || !this.pageVisible || !this.appForeground) {
        return;
      }
      QmartUpdateService.probeOneReleaseOnLaunch(this.abilityContext()).catch(() => {});
    }, 3500);
    // Defer low-priority GitHub self-update check & anonymous telemetry heartbeat by 8s
    this.startupCheckTimer = setTimeout(() => {
      this.startupCheckTimer = -1;
      if (this.disposed || !this.pageVisible || !this.appForeground) {
        return;
      }
      this.runStartupUpdateChecks(false);
      bundleManager.getBundleInfoForSelf(bundleManager.BundleFlag.GET_BUNDLE_INFO_DEFAULT)
        .then((selfInfo: bundleManager.BundleInfo) => {
          if (!this.disposed && selfInfo.versionName && selfInfo.versionName.length > 0) {
            this.selfVersionName = selfInfo.versionName;
          }
          return QmartApi.sendClientHeartbeat(
            this.abilityContext(),
            this.effectiveDeviceKind(),
            String(deviceInfo.marketName || deviceInfo.productModel || this.effectiveDeviceKind()),
            String(selfInfo.versionName || '1.0.22'),
            Number(selfInfo.versionCode || 1002200),
            String(deviceInfo.osFullName || ''),
            this.locale
          );
        })
        .catch(() => {
          QmartApi.sendClientHeartbeat(
            this.abilityContext(),
            this.effectiveDeviceKind(),
            String(deviceInfo.marketName || deviceInfo.productModel || this.effectiveDeviceKind()),
            '1.0.22',
            1002200,
            String(deviceInfo.osFullName || ''),
            this.locale
          ).catch(() => {});
        });
    }, 8000);
  }

  onBackPress(): boolean {
    if (this.customRepoModalOpen) {
      this.customRepoModalOpen = false;
      return true;
    }
    if (this.selfUpdatePromptOpen) {
      this.selfUpdatePromptOpen = false;
      return true;
    }
    if (this.pcSettingsOpen) {
      this.pcSettingsOpen = false;
      return true;
    }
    if (this.currentTab === 3 && this.useMeSplitPane()) {
      if (this.meDetailBackHandler?.()) {
        return true;
      }
    }
    if (this.currentTab === 2 && this.devLoggedIn && this.devViewMode === 'wizard') {
      this.closeDeveloperWizard();
      return true;
    }
    if (this.searchOpen || this.searchText.trim().length > 0 || this.submittedSearchQuery.length > 0) {
      this.closeSearch();
      return true;
    }
    if (this.tabHistory.length > 0) {
      const prev = this.tabHistory.pop();
      if (prev !== undefined && prev >= 0 && prev <= 3) {
        this.switchTab(prev, false);
        this.syncTabBarIndex(prev);
        return true;
      }
    }
    if (isQmartPc2in1Device()) {
      return true;
    }
    return false;
  }

  private effectiveContentWidth(): number {
    return useQmartPcSidebar(this.windowWidth)
      ? Math.max(480, this.windowWidth - QMART_PC_SIDEBAR_WIDTH)
      : this.windowWidth;
  }

  private useMeSplitPane(): boolean {
    return this.isWideScreen() || this.effectiveContentWidth() >= 640;
  }

  private openMeDetail(kind: OpenCoreMeDetailKind): void {
    if (this.meDetailKind === kind) {
      this.meDetailResetSignal += 1;
    } else {
      this.meDetailBackHandler = undefined;
      this.meDetailKind = kind;
    }
    if (kind === 'custom_repos') {
      void this.refreshCustomRepos(false);
    }
  }

  private openSettingsView(): void {
    if (this.useMeSplitPane()) {
      this.pcSettingsOpen = false;
      this.openMeDetail('settings');
      if (this.currentTab !== 3) {
        this.switchTab(3);
        this.syncTabBarIndex(3);
      }
      return;
    }
    if (useQmartPcSidebar(this.windowWidth)) {
      this.pcSettingsOpen = true;
      return;
    }
    this.openPage('pages/Settings');
  }

  private handlePcBackTap(): void {
    if (this.pcSettingsOpen) {
      this.pcSettingsOpen = false;
      return;
    }
    if (this.tabHistory.length > 0) {
      const prev = this.tabHistory.pop();
      if (prev !== undefined && prev >= 0 && prev <= 3) {
        this.switchTab(prev, false);
        this.syncTabBarIndex(prev);
      }
    }
  }

  private onPendingSearchQuery(): void {
    const q = (AppStorage.get<string>('qmartPendingSearchQuery') ?? '').trim();
    if (q.length === 0) {
      return;
    }
    AppStorage.setOrCreate<string>('qmartPendingSearchQuery', '');
    this.pcSettingsOpen = false;
    this.searchText = q;
    this.submittedSearchQuery = q;
    this.recordSearchHistory(q);
    this.switchTab(1);
    this.loadApps(true);
  }

  private onLocaleChanged(): void {
    QmartApi.invalidateStoreCaches();
    this.loadExplore(true);
    this.loadApps(true);
    this.loadRegionInfo();
  }

  private onAuthExpired(): void {
    if (!QmartApi.hasDevToken()) {
      try {
        QmartApi.clearPersistedDevSessionIfSignedOut(this.abilityContext()).catch(() => {});
      } catch (_) {
        QmartApi.clearPersistedDevSessionIfSignedOut().catch(() => {});
      }
      if (this.disposed) {
        return;
      }
      this.stopGooglePolling();
      this.devSessionGen += 1;
      this.wizardOpGen += 1;
      this.devLoggedIn = false;
      this.devDisplayName = '';
      this.devUserEmail = '';
      this.devUserRole = 'developer';
      this.devWorkspaceTab = 'queues';
      this.lastDevAppsFetchAt = 0;
      this.devAppsReqSeq += 1;
      this.resetDevWorkspaceState();
      this.devMessage = QmartI18n.t('oc_session_expired', this.locale);
      this.devMessageError = true;
    }
  }

  private rebuildSearchGlass(): void {
    this.tabBarMaterial = this.floatingTabMaterial();
  }

  private effectiveDeviceKind(): string {
    return detectQmartDevice(this.windowWidth, this.windowHeight, this.displayWide);
  }

  private onViewportMetricsChanged(): void {
    this.rebuildExploreDataSources();
    const nextDev = this.effectiveDeviceKind();
    if (this.lastLoadedExploreDevice.length > 0 && nextDev !== this.lastLoadedExploreDevice && !this.loadingExplore) {
      this.deviceKind = nextDev;
      this.loadExplore(false);
    }
  }

  private rebuildExploreDataSources(): void {
    const resolved = this.resolvedExploreCards();
    const eligibleToday = OpenCoreStoreActions.filterEligibleExploreCards(this.todayExploreCards);
    const eligibleHistory = OpenCoreStoreActions.filterEligibleExploreCards(this.historyExploreCards);
    let phoneToday: QmartExploreCard[];
    if (eligibleToday.length > 0) {
      phoneToday = eligibleToday;
    } else if (eligibleHistory.length > 0) {
      const historyIds: Set<number> = new Set<number>();
      for (let i = 0; i < eligibleHistory.length; i++) {
        historyIds.add(eligibleHistory[i].id);
      }
      phoneToday = resolved.filter((c: QmartExploreCard) => c.feed_bucket !== 'history_7d' && !historyIds.has(c.id));
    } else {
      phoneToday = resolved;
    }
    this.exploreDisplayCount = Math.max(resolved.length, phoneToday.length + eligibleHistory.length);
    this.explorePhoneDataSource.setItems(phoneToday);
    this.exploreHistoryDataSource.setItems(eligibleHistory);
    if (this.isWideScreen()) {
      this.exploreWideDataSource.setItems(buildWideExploreRows(resolved, this.windowWidth));
    } else {
      this.exploreWideDataSource.setItems([]);
    }
  }

  private clearSearchFocusTimers(): void {
    for (let i = 0; i < this.searchFocusTimers.length; i++) {
      clearTimeout(this.searchFocusTimers[i]);
    }
    this.searchFocusTimers = [];
  }

  private openSearch(): void {
    if (!this.searchOpen) {
      this.tabBeforeSearch = this.currentTab;
      this.searchOpen = true;
    }
    this.clearSearchFocusTimers();
    const focusSearch = (): void => {
      if (this.disposed || !this.searchOpen) {
        return;
      }
      try {
        this.getUIContext().getFocusController().requestFocus('qmart_search_input');
      } catch (_) {
        // view may still be mounting
      }
    };
    this.searchFocusTimers.push(setTimeout(focusSearch, 40));
    this.searchFocusTimers.push(setTimeout(focusSearch, 160));
  }

  private recordSearchHistory(query: string): void {
    const trimmed = query.trim();
    if (trimmed.length === 0) {
      return;
    }
    SearchHistoryStore.add(trimmed, this.abilityContext())
      .then((items: string[]) => {
        if (!this.disposed) {
          this.searchHistory = items;
        }
      })
      .catch(() => {});
  }

  private removeSearchHistoryItem(query: string): void {
    SearchHistoryStore.remove(query, this.abilityContext())
      .then((items: string[]) => {
        if (!this.disposed) {
          this.searchHistory = items;
        }
      })
      .catch(() => {});
  }

  private clearSearchHistory(): void {
    SearchHistoryStore.clear(this.abilityContext())
      .then((items: string[]) => {
        if (!this.disposed) {
          this.searchHistory = items;
        }
      })
      .catch(() => {});
  }

  private filteredSearchHistory(): string[] {
    const q = this.searchText.trim().toLowerCase();
    if (q.length === 0) {
      return this.searchHistory;
    }
    return this.searchHistory.filter((item: string) => item.toLowerCase().includes(q));
  }

  private shouldShowSearchHistoryCard(): boolean {
    return !useQmartPcSidebar(this.windowWidth)
      && this.searchOpen
      && (this.currentTab === 0 || this.currentTab === 1)
      && this.submittedSearchQuery.trim().length === 0
      && this.filteredSearchHistory().length > 0;
  }

  private submitSearch(): void {
    const trimmed = this.searchText.trim();
    this.submittedSearchQuery = trimmed;
    if (trimmed.length > 0) {
      this.recordSearchHistory(trimmed);
    }
    if (this.currentTab !== 1) {
      this.currentTab = 1;
      this.syncTabBarIndex(1);
    }
    this.loadApps();
  }

  private closeSearch(): void {
    this.clearSearchFocusTimers();
    try {
      this.getUIContext().getFocusController().clearFocus();
    } catch (_) {
      // ignore focus clear error
    }
    this.searchOpen = false;
    this.searchText = '';
    this.submittedSearchQuery = '';
    const target = (this.tabBeforeSearch === 0 || this.tabBeforeSearch === 1) ? this.tabBeforeSearch : 0;
    if (this.currentTab !== target) {
      this.currentTab = target;
      this.syncTabBarIndex(target);
    }
    this.loadApps();
  }

  aboutToDisappear(): void {
    this.disposed = true;
    this.pageVisible = false;
    this.exploreReqSeq += 1;
    this.appsReqSeq += 1;
    this.regionReqSeq += 1;
    this.devAppsReqSeq += 1;
    this.devSessionGen += 1;
    this.wizardOpGen += 1;
    this.clearSearchFocusTimers();
    if (this.launchProbeTimer !== -1) {
      clearTimeout(this.launchProbeTimer);
      this.launchProbeTimer = -1;
    }
    if (this.startupCheckTimer !== -1) {
      clearTimeout(this.startupCheckTimer);
      this.startupCheckTimer = -1;
    }
    this.stopGooglePolling();
  }

  private onForegroundStateChanged(): void {
    if (!this.appForeground) {
      if (this.startupCheckTimer !== -1) {
        clearTimeout(this.startupCheckTimer);
        this.startupCheckTimer = -1;
      }
      this.pauseGooglePollingTimer();
    } else if (this.googleTx && this.pageVisible && !this.devLoggedIn && !QmartApi.hasDevToken()) {
      this.pollGoogleLoginOnce(false);
      this.startGooglePollingTimer();
    }
  }

  private onAppForeground(): void {
    if (!this.disposed && this.googleTx && this.pageVisible && !this.devLoggedIn && !QmartApi.hasDevToken()) {
      this.pollGoogleLoginOnce(false);
    }
  }

  private onExternalSwitchTab(): void {
    const target = AppStorage.get<number>('qmartSwitchTab') ?? -1;
    if (target >= 0 && target <= 3) {
      AppStorage.setOrCreate<number>('qmartSwitchTab', -1);
      this.switchTab(target);
      this.syncTabBarIndex(target);
    }
  }

  // ==========================================================================
  // Data Loading, Auth, Developer Wizard & Navigation Actions
  // ==========================================================================

  private isDevStaff(): boolean {
    return this.devLoggedIn && (this.devUserRole === 'admin' || this.devUserRole === 'volunteer');
  }

  private devRoleLabel(): string {
    if (this.devUserRole === 'admin') {
      return I18n.t('管理员');
    }
    if (this.devUserRole === 'volunteer') {
      return I18n.t('社区志愿者');
    }
    return I18n.t('开发者');
  }

  private resetWizardBusyFlags(): void {
    this.wizardImporting = false;
    this.wizardLoadingApp = false;
    this.wizardSyncing = false;
    this.wizardSavingLinks = false;
    this.wizardSubmitting = false;
  }

  private resetWizardDraftFields(): void {
    this.importRepo = '';
    this.importPrefix = '';
    this.importIncludePrerelease = false;
    this.showAdvancedImportOptions = false;
    this.wizardCuratedMode = true;
    this.importAppGalleryUrl = '';
    this.importAppTestUrl = '';
    this.importAppGalleryRegions = ['GLOBAL'];
    this.importAppTestRegions = ['GLOBAL'];
    this.wizardStoreAppGallery = '';
    this.wizardStoreAppTest = '';
    this.wizardStoreAppGalleryRegions = ['GLOBAL'];
    this.wizardStoreAppTestRegions = ['GLOBAL'];
    this.importCategory = '效率工具';
  }

  private resetDevWorkspaceState(): void {
    this.devViewMode = 'workspace';
    this.wizardStep = 1;
    this.wizardApp = undefined;
    this.resetWizardBusyFlags();
    this.resetWizardDraftFields();
    this.mySubmittedApps = [];
    this.devMessage = '';
    this.devMessageError = false;
  }

  private syncDevSessionFromStore(fetchApps: boolean = false): void {
    const u = QmartApi.getDevUser();
    if (QmartApi.hasDevToken() && u) {
      const wasLoggedIn = this.devLoggedIn;
      const prevEmail = this.devUserEmail;
      const prevRole = this.devUserRole;
      const sessionChanged = !wasLoggedIn || prevEmail !== u.email || prevRole !== (u.role || 'developer');
      this.stopGooglePolling();
      this.devLoggedIn = true;
      this.devDisplayName = u.display_name || u.username || u.email;
      this.devUserEmail = u.email;
      this.devUserRole = u.role || 'developer';
      if (sessionChanged) {
        this.devSessionGen += 1;
        this.wizardOpGen += 1;
        this.devAppsReqSeq += 1;
        this.lastDevAppsFetchAt = 0;
        this.resetDevWorkspaceState();
        if (this.devUserRole === 'admin' || this.devUserRole === 'volunteer') {
          this.devWorkspaceTab = 'queues';
        }
      }
      if (fetchApps && (sessionChanged || (Date.now() - this.lastDevAppsFetchAt) > 120000)) {
        this.loadMySubmittedApps();
      }
    } else if (this.devLoggedIn) {
      this.stopGooglePolling();
      this.devSessionGen += 1;
      this.wizardOpGen += 1;
      this.devLoggedIn = false;
      this.devDisplayName = '';
      this.devUserEmail = '';
      this.devUserRole = 'developer';
      this.devWorkspaceTab = 'queues';
      this.lastDevAppsFetchAt = 0;
      this.devAppsReqSeq += 1;
      this.resetDevWorkspaceState();
    }
  }

  private async loadMySubmittedApps(): Promise<void> {
    if (!this.devLoggedIn || !QmartApi.hasDevToken()) {
      this.mySubmittedApps = [];
      return;
    }
    const gen = this.devSessionGen;
    const reqSeq = ++this.devAppsReqSeq;
    this.lastDevAppsFetchAt = Date.now();
    try {
      const rows = await QmartApi.getMyDeveloperApps();
      if (
        this.disposed ||
        !this.devLoggedIn ||
        !QmartApi.hasDevToken() ||
        gen !== this.devSessionGen ||
        reqSeq !== this.devAppsReqSeq
      ) {
        return;
      }
      this.mySubmittedApps = rows;
    } catch (_) {
      // non-fatal
    }
  }

  private async loadRegionInfo(): Promise<void> {
    const reqSeq = ++this.regionReqSeq;
    this.loadingRegion = true;
    try {
      const info = await QmartApi.getRegionInfo(this.locale);
      if (!this.disposed && reqSeq === this.regionReqSeq) {
        this.regionInfo = info;
      }
    } catch (_) {
      // keep previous region info on transient error
    } finally {
      if (!this.disposed && reqSeq === this.regionReqSeq) {
        this.loadingRegion = false;
      }
    }
  }

  private resolvedRegionNotice(): string {
    const isZh = (this.locale || 'en-US').toLowerCase().startsWith('zh');
    const srv = (this.regionInfo?.notice || '').trim();
    if (srv.length > 0) {
      const hasCjk = /[\u4e00-\u9fff]/.test(srv);
      if (isZh || !hasCjk) {
        return srv;
      }
    }
    return QmartI18n.t('oc_region_notice', this.locale);
  }

  private openExternalUrl(url: string): void {
    const clean = (url || '').trim();
    if (!OpenCoreStoreActions.isAllowedExternalUrl(clean)) {
      promptAction.showToast({ message: QmartI18n.t('detail_open_external_failed', this.locale) });
      return;
    }
    this.abilityContext().startAbility({
      action: 'ohos.want.action.viewData',
      entities: ['entity.system.browsable'],
      uri: clean
    }).catch((err: Object) => {
      promptAction.showToast({ message: errorText(err) });
    });
  }

  private async openCustomRepoModal(): Promise<void> {
    this.customRepoError = '';
    this.customRepoModalOpen = true;
    await this.refreshCustomRepos(false);
  }

  private async refreshCustomRepos(showToast: boolean = true): Promise<void> {
    if (this.customRepoBusy || this.disposed) {
      return;
    }
    this.customRepoBusy = true;
    try {
      const res = await CustomRepoTracker.refreshAll(this.abilityContext());
      if (this.disposed) {
        return;
      }
      this.customRepos = res.items;
      if (res.newlyMerged.length > 0) {
        const names = res.newlyMerged.map((m: TrackedCustomRepo) => m.mergedAppName || m.appName || m.repo).join(', ');
        promptAction.showToast({
          message: QmartI18n.tpf('oc_repo_newly_merged', this.locale, names)
        });
      } else if (showToast) {
        promptAction.showToast({ message: QmartI18n.t('upd_custom_checked', this.locale) });
      }
    } catch (err) {
      if (showToast && !this.disposed) {
        promptAction.showToast({ message: errorText(err) });
      }
    } finally {
      if (!this.disposed) {
        this.customRepoBusy = false;
      }
    }
  }

  private startEditCustomRepo(entry: TrackedCustomRepo): void {
    this.editingCustomRepoId = entry.id;
    this.customRepoInput = entry.repo;
    this.customNameInput = entry.appName;
    this.customPrefixInput = entry.tagPrefix;
    this.customIncludePre = entry.includePrerelease;
    this.customRepoError = '';
  }

  private cancelEditCustomRepo(): void {
    this.editingCustomRepoId = '';
    this.customRepoInput = '';
    this.customNameInput = '';
    this.customPrefixInput = '';
    this.customIncludePre = false;
    this.customRepoError = '';
  }

  private async copyCustomRepoUrl(repoValue: string): Promise<void> {
    const clean = (repoValue || '').trim();
    if (clean.length === 0) {
      return;
    }
    const url = /^https?:\/\//i.test(clean) ? clean : `https://github.com/${clean}`;
    try {
      await pasteboard.getSystemPasteboard().setData(
        pasteboard.createData(pasteboard.MIMETYPE_TEXT_PLAIN, url)
      );
      promptAction.showToast({
        message: QmartI18n.tpf('upd_repo_copied', this.locale, url)
      });
    } catch (_) {
      promptAction.showToast({
        message: QmartI18n.t('upd_copy_failed', this.locale)
      });
    }
  }

  private async submitAddCustomRepo(): Promise<void> {
    if (this.customRepoBusy || this.disposed) {
      return;
    }
    this.customRepoBusy = true;
    this.customRepoError = '';
    const isEdit = this.editingCustomRepoId.length > 0;
    try {
      const entry = isEdit
        ? await CustomRepoTracker.updateRepo(
          this.abilityContext(),
          this.editingCustomRepoId,
          this.customRepoInput,
          this.customNameInput,
          '',
          this.customPrefixInput,
          this.customIncludePre
        )
        : await CustomRepoTracker.addRepo(
          this.abilityContext(),
          this.customRepoInput,
          this.customNameInput,
          '',
          this.customPrefixInput,
          this.customIncludePre
        );
      if (this.disposed) {
        return;
      }
      this.customRepos = CustomRepoTracker.snapshot();
      this.editingCustomRepoId = '';
      this.customRepoInput = '';
      this.customNameInput = '';
      this.customPrefixInput = '';
      this.customIncludePre = false;
      promptAction.showToast({
        message: entry.mergedSlug.length > 0
          ? QmartI18n.tpf('oc_repo_auto_merged_toast', this.locale, entry.mergedAppName || entry.appName)
          : (isEdit
            ? QmartI18n.tpf('upd_repo_updated', this.locale, entry.repo)
            : QmartI18n.tpf('upd_repo_added', this.locale, entry.repo))
      });
    } catch (err) {
      if (!this.disposed) {
        this.customRepoError = errorText(err);
      }
    } finally {
      if (!this.disposed) {
        this.customRepoBusy = false;
      }
    }
  }

  private async removeCustomRepo(entry: TrackedCustomRepo): Promise<void> {
    try {
      const next = await CustomRepoTracker.removeRepo(this.abilityContext(), entry.id);
      if (!this.disposed) {
        this.customRepos = next;
      }
    } catch (_) {}
  }

  private async ignoreOpenCoreSelfUpdate(): Promise<void> {
    const ver = this.selfUpdateRelease?.version_name || this.selfUpdateVersion;
    this.selfUpdatePromptOpen = false;
    this.selfUpdateRelease = undefined;
    if (ver.length > 0) {
      await QmartUpdateService.ignoreSelfUpdateVersion(this.abilityContext(), ver).catch(() => {});
      try {
        promptAction.showToast({
          message: QmartI18n.tpf('oc_self_update_skipped', this.locale, ver)
        });
      } catch (_) {}
    }
  }

  private async runStartupUpdateChecks(force: boolean = false): Promise<void> {
    const ctx = this.abilityContext();
    try {
      const res = await QmartUpdateService.checkSelfUpdate(ctx, force);
      if (this.disposed) {
        return;
      }
      if (res.hasUpdate && res.latest && res.latest.asset_url.length > 0) {
        this.selfUpdateRelease = res.latest;
        const promptedVer = AppStorage.get<string>('qmartPromptedSelfVer') ?? '';
        if (promptedVer !== res.latest.version_name) {
          AppStorage.setOrCreate<string>('qmartPromptedSelfVer', res.latest.version_name);
          this.selfUpdatePromptOpen = true;
        }
      } else {
        this.selfUpdateRelease = undefined;
        this.selfUpdatePromptOpen = false;
      }
    } catch (_) {
      // non-fatal
    }
  }

  private async handleCheckOpenCoreUpdatesNow(): Promise<void> {
    if (this.checkingUpdates) {
      return;
    }
    this.checkingUpdates = true;
    try {
      const res = await QmartUpdateService.checkSelfUpdate(this.abilityContext(), true);
      if (this.disposed) {
        return;
      }
      if (res.hasUpdate && res.latest) {
        this.selfUpdateRelease = res.latest;
        this.selfUpdatePromptOpen = true;
      } else {
        this.selfUpdateRelease = undefined;
        this.selfUpdatePromptOpen = false;
        promptAction.showToast({
          message: QmartI18n.tpf('oc_up_to_date_ver', this.locale, res.currentVersionName)
        });
      }
    } catch (err) {
      if (!this.disposed) {
        promptAction.showToast({
          message: QmartI18n.tf('self_update_check_failed', { 'err': errorText(err) }, this.locale)
        });
      }
    } finally {
      if (!this.disposed) {
        this.checkingUpdates = false;
      }
    }
  }

  private pauseGooglePollingTimer(): void {
    if (this.googlePollTimer !== -1) {
      clearInterval(this.googlePollTimer);
      this.googlePollTimer = -1;
    }
  }

  private startGooglePollingTimer(): void {
    this.pauseGooglePollingTimer();
    if (this.devLoggedIn || QmartApi.hasDevToken()) {
      this.stopGooglePolling();
      if (!this.devLoggedIn && QmartApi.hasDevToken()) {
        this.syncDevSessionFromStore(this.currentTab === 2);
      }
      return;
    }
    if (this.disposed || !this.googleTx) {
      return;
    }
    this.googlePollTimer = setInterval(() => {
      if (this.devLoggedIn || QmartApi.hasDevToken()) {
        this.stopGooglePolling();
        if (!this.devLoggedIn && QmartApi.hasDevToken()) {
          this.syncDevSessionFromStore(this.currentTab === 2);
        }
        return;
      }
      if (this.disposed || !this.googleTx) {
        this.pauseGooglePollingTimer();
        return;
      }
      if (this.appForeground && this.pageVisible && this.googlePollActiveSeq === 0) {
        this.pollGoogleLoginOnce(false);
      }
    }, 2500);
  }

  private stopGooglePolling(): void {
    this.pauseGooglePollingTimer();
    this.googlePollSeq += 1;
    this.googlePollActiveSeq = 0;
    this.googlePollFailures = 0;
    this.googleTx = undefined;
  }

  private async pollGoogleLoginOnce(manual: boolean): Promise<void> {
    if (this.devLoggedIn || QmartApi.hasDevToken()) {
      this.stopGooglePolling();
      if (!this.devLoggedIn && QmartApi.hasDevToken()) {
        this.syncDevSessionFromStore(this.currentTab === 2);
      }
      return;
    }
    const activeTx = this.googleTx;
    if (this.disposed || !activeTx || this.googlePollActiveSeq !== 0) {
      return;
    }
    const txId = activeTx.transaction_id;
    const expiresAtMs = activeTx.expires_at < 1e12 ? activeTx.expires_at * 1000 : activeTx.expires_at;
    if (activeTx.expires_at > 0 && Date.now() > expiresAtMs + 10000) {
      this.stopGooglePolling();
      this.devMessage = QmartI18n.t('auth_google_timeout', this.locale);
      this.devMessageError = true;
      return;
    }
    const ctx = this.abilityContext();
    const pollSeq = ++this.googlePollSeq;
    this.googlePollActiveSeq = pollSeq;
    try {
      const poll = await QmartApi.pollGoogleLogin(txId);
      if (this.devLoggedIn || QmartApi.hasDevToken()) {
        this.stopGooglePolling();
        if (!this.disposed && !this.devLoggedIn && QmartApi.hasDevToken()) {
          this.syncDevSessionFromStore(this.currentTab === 2);
        }
        return;
      }
      if (
        this.disposed ||
        this.googlePollActiveSeq !== pollSeq ||
        !this.googleTx ||
        this.googleTx.transaction_id !== txId
      ) {
        return;
      }
      this.googlePollFailures = 0;
      if (poll.status === 'complete' && poll.access_token && poll.user) {
        this.stopGooglePolling();
        await QmartApi.saveDevSession(ctx, poll.access_token, poll.user);
        if (this.disposed || this.devLoggedIn || !QmartApi.hasDevToken()) {
          return;
        }
        this.devSessionGen += 1;
        this.wizardOpGen += 1;
        this.devAppsReqSeq += 1;
        this.lastDevAppsFetchAt = 0;
        this.resetDevWorkspaceState();
        this.devLoggedIn = true;
        this.devDisplayName = poll.user.display_name || poll.user.username || poll.user.email;
        this.devUserEmail = poll.user.email;
        this.devUserRole = poll.user.role || 'developer';
        if (this.devUserRole === 'admin' || this.devUserRole === 'volunteer') {
          this.devWorkspaceTab = 'queues';
        }
        const welcome = QmartI18n.tf('auth_google_success_welcome', { 'name': this.devDisplayName }, this.locale);
        this.devMessage = welcome;
        this.devMessageError = false;
        promptAction.showToast({ message: welcome });
        this.loadMySubmittedApps();
      } else if (manual) {
        promptAction.showToast({ message: QmartI18n.t('auth_google_pending', this.locale) });
      }
    } catch (pollErr) {
      if (this.devLoggedIn || QmartApi.hasDevToken()) {
        this.stopGooglePolling();
        if (!this.disposed && !this.devLoggedIn && QmartApi.hasDevToken()) {
          this.syncDevSessionFromStore(this.currentTab === 2);
        }
        return;
      }
      if (
        this.disposed ||
        this.googlePollActiveSeq !== pollSeq ||
        !this.googleTx ||
        this.googleTx.transaction_id !== txId
      ) {
        return;
      }
      const msg = errorText(pollErr);
      const lower = msg.toLowerCase();
      this.googlePollFailures += 1;
      const terminal = msg.indexOf('\u5df2\u8fc7\u671f') >= 0 || msg.indexOf('\u4e0d\u5b58\u5728') >= 0 || msg.indexOf('\u5df2\u53d6\u6d88') >= 0 ||
        lower.indexOf('expired') >= 0 || lower.indexOf('cancel') >= 0 || lower.indexOf('not found') >= 0 ||
        msg.indexOf('(400)') >= 0;
      if (terminal || this.googlePollFailures >= 20) {
        this.stopGooglePolling();
        this.devMessage = QmartI18n.tf('auth_google_incomplete', { 'err': msg }, this.locale);
        this.devMessageError = true;
      }
    } finally {
      if (this.googlePollActiveSeq === pollSeq) {
        this.googlePollActiveSeq = 0;
      }
    }
  }

  private async handleStartGoogleLogin(): Promise<void> {
    if (this.devBusy || this.disposed) {
      return;
    }
    if (this.devLoggedIn || QmartApi.hasDevToken()) {
      this.stopGooglePolling();
      if (!this.devLoggedIn && QmartApi.hasDevToken()) {
        this.syncDevSessionFromStore(this.currentTab === 2);
      }
      return;
    }
    const ctx = this.abilityContext();
    this.devBusy = true;
    this.devMessage = '';
    this.devMessageError = false;
    this.stopGooglePolling();
    try {
      const started = await QmartApi.startGoogleLogin();
      if (this.disposed || this.devLoggedIn || QmartApi.hasDevToken()) {
        this.stopGooglePolling();
        if (!this.disposed && !this.devLoggedIn && QmartApi.hasDevToken()) {
          this.syncDevSessionFromStore(this.currentTab === 2);
        }
        return;
      }
      if (!OpenCoreStoreActions.isAllowedExternalUrl(started.authorization_url)) {
        throw new Error(QmartI18n.t('detail_open_external_failed', this.locale));
      }
      this.googleTx = started;
      await ctx.startAbility({
        action: 'ohos.want.action.viewData',
        entities: ['entity.system.browsable'],
        uri: started.authorization_url
      });
      if (
        this.disposed ||
        this.devLoggedIn ||
        QmartApi.hasDevToken() ||
        !this.googleTx ||
        this.googleTx.transaction_id !== started.transaction_id
      ) {
        if (this.disposed || this.devLoggedIn || QmartApi.hasDevToken()) {
          this.stopGooglePolling();
          if (!this.disposed && !this.devLoggedIn && QmartApi.hasDevToken()) {
            this.syncDevSessionFromStore(this.currentTab === 2);
          }
        }
        return;
      }
      this.devMessage = QmartI18n.t('auth_google_opened', this.locale);
      this.startGooglePollingTimer();
    } catch (err) {
      this.stopGooglePolling();
      if (!this.disposed) {
        this.devMessage = QmartI18n.tf('auth_google_start_failed', { 'err': errorText(err) }, this.locale);
        this.devMessageError = true;
      }
    } finally {
      if (!this.disposed) {
        this.devBusy = false;
      }
    }
  }

  private async handleEmailAuth(): Promise<void> {
    if (this.devBusy || this.disposed) {
      return;
    }
    if (this.devLoggedIn || QmartApi.hasDevToken()) {
      this.stopGooglePolling();
      if (!this.devLoggedIn && QmartApi.hasDevToken()) {
        this.syncDevSessionFromStore(this.currentTab === 2);
      }
      return;
    }
    const mail = this.devEmail.trim();
    if (mail.length < 3 || this.devPassword.length < 8) {
      this.devMessage = QmartI18n.t('auth_invalid_input', this.locale);
      this.devMessageError = true;
      return;
    }
    const mode = this.devAuthMode;
    const ctx = this.abilityContext();
    this.devBusy = true;
    this.devMessage = '';
    this.devMessageError = false;
    try {
      const res = mode === 'register'
        ? await QmartApi.registerDeveloper(
          mail,
          this.devUsername.trim() || mail.split('@')[0].replace(/[^a-zA-Z0-9_-]/g, ''),
          this.devRegDisplayName.trim() || this.devUsername.trim() || mail.split('@')[0],
          this.devPassword,
          this.devGithubHandle.trim()
        )
        : await QmartApi.loginDeveloper(mail, this.devPassword);
      if (this.disposed || this.devLoggedIn || QmartApi.hasDevToken()) {
        this.stopGooglePolling();
        if (!this.disposed && !this.devLoggedIn && QmartApi.hasDevToken()) {
          this.syncDevSessionFromStore(this.currentTab === 2);
        }
        return;
      }
      this.stopGooglePolling();
      await QmartApi.saveDevSession(ctx, res.access_token, res.user);
      if (this.disposed || this.devLoggedIn || !QmartApi.hasDevToken()) {
        return;
      }
      this.devSessionGen += 1;
      this.wizardOpGen += 1;
      this.devAppsReqSeq += 1;
      this.lastDevAppsFetchAt = 0;
      this.resetDevWorkspaceState();
      this.devLoggedIn = true;
      this.devDisplayName = res.user.display_name || res.user.username || res.user.email;
      this.devUserEmail = res.user.email;
      this.devUserRole = res.user.role || 'developer';
      if (this.devUserRole === 'admin' || this.devUserRole === 'volunteer') {
        this.devWorkspaceTab = 'queues';
      }
      this.devPassword = '';
      this.devMessage = mode === 'register'
        ? QmartI18n.tf('auth_register_welcome', { 'name': this.devDisplayName }, this.locale)
        : QmartI18n.tf('auth_login_welcome', { 'name': this.devDisplayName }, this.locale);
      this.devMessageError = false;
      this.loadMySubmittedApps();
    } catch (err) {
      if (!this.disposed && !this.devLoggedIn && !QmartApi.hasDevToken()) {
        this.devMessage = errorText(err);
        this.devMessageError = true;
      }
    } finally {
      if (!this.disposed) {
        this.devBusy = false;
      }
    }
  }

  onPageShow(): void {
    this.pageVisible = true;
    this.syncDevSessionFromStore(this.currentTab === 2);
    if (this.currentTab === 3) {
      this.loadRegionInfo();
    }
    if (this.googleTx && !this.devLoggedIn && !QmartApi.hasDevToken()) {
      this.pollGoogleLoginOnce(false);
      if (this.appForeground) {
        this.startGooglePollingTimer();
      }
    }
    this.onExternalSwitchTab();
    this.onPendingSearchQuery();
  }

  onPageHide(): void {
    this.pageVisible = false;
    this.pauseGooglePollingTimer();
  }

  private async loadStorefront(forceRefresh: boolean = false): Promise<void> {
    if (this.currentTab === 1) {
      await this.loadApps(forceRefresh);
    } else {
      await this.loadExplore(forceRefresh);
    }
  }

  private async loadExplore(forceRefresh: boolean = false): Promise<void> {
    const reqSeq = ++this.exploreReqSeq;
    this.loadingExplore = true;
    this.bannerError = '';
    const targetDevice = this.effectiveDeviceKind();
    this.deviceKind = targetDevice;
    try {
      const feed = await QmartApi.getExploreFeed(targetDevice, undefined, forceRefresh);
      if (this.disposed || reqSeq !== this.exploreReqSeq) {
        return;
      }
      this.lastLoadedExploreDevice = targetDevice;
      const eligibleCards = OpenCoreStoreActions.filterEligibleExploreCards(feed.cards);
      this.exploreCards = eligibleCards;
      const rawToday = feed.today_cards && feed.today_cards.length > 0
        ? feed.today_cards
        : eligibleCards.filter((c: QmartExploreCard) => c.feed_bucket !== 'history_7d');
      const rawHistory = feed.history_cards
        ? feed.history_cards
        : eligibleCards.filter((c: QmartExploreCard) => c.feed_bucket === 'history_7d');
      this.todayExploreCards = OpenCoreStoreActions.filterEligibleExploreCards(rawToday);
      this.historyExploreCards = OpenCoreStoreActions.filterEligibleExploreCards(rawHistory);
      if (feed.categories.length > 0) {
        this.categories = ['精选', ...feed.categories];
      }
      this.rebuildExploreDataSources();
    } catch (err) {
      if (!this.disposed && reqSeq === this.exploreReqSeq) {
        this.bannerError = QmartI18n.tf('explore_load_failed', { 'err': errorText(err) }, this.locale);
      }
    } finally {
      if (!this.disposed && reqSeq === this.exploreReqSeq) {
        this.loadingExplore = false;
      }
    }
  }

  private async loadApps(forceRefresh: boolean = false): Promise<void> {
    const reqSeq = ++this.appsReqSeq;
    this.loadingApps = true;
    this.appsError = '';
    try {
      const q = this.submittedSearchQuery.trim();
      if (q.length > 0) {
        const rawList = await QmartApi.listApps(q, '', '');
        if (this.disposed || reqSeq !== this.appsReqSeq) {
          return;
        }
        const list = OpenCoreStoreActions.filterEligibleApps(rawList);
        this.apps = list;
        this.searchDisplayCount = list.length;
        this.searchAppsDataSource.setItems(list);
      } else {
        const signals = await RecentDownloadsStore.load(this.abilityContext());
        const home = await QmartApi.getAppsHome('all', forceRefresh, undefined, signals.bundles, signals.slugs);
        if (this.disposed || reqSeq !== this.appsReqSeq) {
          return;
        }
        home.hero_banners = OpenCoreStoreActions.filterEligibleBanners(home.hero_banners);
        home.worth_trying = OpenCoreStoreActions.filterEligibleApps(home.worth_trying);
        home.fresh_apps = OpenCoreStoreActions.filterEligibleApps(home.fresh_apps);
        home.popular_apps = OpenCoreStoreActions.filterEligibleApps(home.popular_apps);
        if (home.sections) {
          const filteredSections: QmartStoreShelfSection[] = [];
          for (let i = 0; i < home.sections.length; i++) {
            const sec = home.sections[i];
            const eligible = OpenCoreStoreActions.filterEligibleApps(sec.apps);
            if (eligible.length > 0) {
              filteredSections.push({
                key: sec.key,
                title: sec.title,
                subtitle: sec.subtitle,
                show_rank: sec.show_rank,
                target_type: sec.target_type,
                target_value: sec.target_value,
                total_count: eligible.length,
                apps: eligible
              });
            }
          }
          home.sections = filteredSections;
        }
        this.appsHome = home;
        this.apps = home.worth_trying.length > 0 ? home.worth_trying : home.fresh_apps;
        this.searchDisplayCount = 0;
        this.searchAppsDataSource.setItems([]);
        if (home.categories.length > 0) {
          const cats: string[] = ['精选'];
          for (let i = 0; i < home.categories.length; i++) {
            cats.push(home.categories[i].name);
          }
          this.categories = cats;
          AppStorage.setOrCreate<string[]>('qmartSidebarCategories', cats);
        }
        if (this.exploreCards.length < 3) {
          this.rebuildExploreDataSources();
        }
      }
    } catch (err) {
      if (!this.disposed && reqSeq === this.appsReqSeq) {
        this.appsError = errorText(err);
        if (this.submittedSearchQuery.trim().length > 0) {
          this.apps = [];
          this.searchDisplayCount = 0;
          this.searchAppsDataSource.setItems([]);
        }
      }
    } finally {
      if (!this.disposed && reqSeq === this.appsReqSeq) {
        this.loadingApps = false;
      }
    }
  }

  private devPublishedCount(): number {
    let count = 0;
    for (let i = 0; i < this.mySubmittedApps.length; i++) {
      if (this.mySubmittedApps[i].status === 'published') {
        count += 1;
      }
    }
    return count;
  }

  private devPendingCount(): number {
    let count = 0;
    for (let i = 0; i < this.mySubmittedApps.length; i++) {
      if (this.mySubmittedApps[i].status === 'pending_review') {
        count += 1;
      }
    }
    return count;
  }

  private devTotalDownloads(): number {
    let total = 0;
    for (let i = 0; i < this.mySubmittedApps.length; i++) {
      total += this.mySubmittedApps[i].download_count || 0;
    }
    return total;
  }

  private formatCompactCount(n: number): string {
    if (n >= 10000) {
      return `${(n / 10000).toFixed(1)}w`;
    }
    if (n >= 1000) {
      return `${(n / 1000).toFixed(1)}k`;
    }
    return String(n);
  }

  private devStatusLabel(status: string): string {
    if (status === 'published') {
      return I18n.t('已发布');
    }
    if (status === 'pending_review') {
      return I18n.t('审核中');
    }
    if (status === 'rejected') {
      return I18n.t('已驳回');
    }
    if (status === 'unpublished') {
      return I18n.t('已下架');
    }
    return I18n.t('草稿');
  }

  private devStatusTextColor(status: string): string {
    if (status === 'published') {
      return '#0F9D58';
    }
    if (status === 'pending_review') {
      return '#D97706';
    }
    if (status === 'rejected') {
      return '#D93025';
    }
    if (status === 'unpublished') {
      return this.darkMode ? '#9CA3AF' : '#64748B';
    }
    return this.accentColor;
  }

  private devStatusBgColor(status: string): string {
    if (status === 'published') {
      return this.darkMode ? '#142B1E' : '#ECFDF3';
    }
    if (status === 'pending_review') {
      return this.darkMode ? '#33240C' : '#FFFBEB';
    }
    if (status === 'rejected') {
      return this.darkMode ? '#331A1A' : '#FEF2F2';
    }
    if (status === 'unpublished') {
      return this.darkMode ? '#26272C' : '#F1F5F9';
    }
    return this.darkMode ? '#172554' : '#EAF2FF';
  }

  private wizardScreenshotCount(deviceKey: string): number {
    if (!this.wizardApp || !this.wizardApp.screenshots) {
      return 0;
    }
    const items = this.wizardApp.screenshots[deviceKey];
    return items ? items.length : 0;
  }

  private normalizeRegionList(raw?: string[]): string[] {
    if (!raw || raw.length === 0) {
      return ['GLOBAL'];
    }
    const out: string[] = [];
    for (let i = 0; i < raw.length; i++) {
      const rawTag = (raw[i] ?? '').trim().toUpperCase();
      const tag = rawTag === 'ALL' ? 'GLOBAL' : rawTag;
      if ((tag === 'GLOBAL' || tag === 'CN' || tag === 'OVERSEAS' || /^[A-Z]{2}$/.test(tag)) && out.indexOf(tag) < 0) {
        out.push(tag);
      }
    }
    if (out.indexOf('GLOBAL') >= 0) {
      return ['GLOBAL'];
    }
    return out.length > 0 ? out : ['GLOBAL'];
  }

  private regionChipOptions(selected: string[]): string[] {
    const options: string[] = ['GLOBAL', 'CN', 'OVERSEAS'];
    for (let i = 0; i < selected.length; i++) {
      const tag = selected[i];
      if (options.indexOf(tag) < 0) {
        options.push(tag);
      }
    }
    return options;
  }

  private toggleRegionSelection(current: string[], tag: string): string[] {
    if (tag === 'GLOBAL') {
      return ['GLOBAL'];
    }
    const filtered = current.filter((item: string) => item !== 'GLOBAL');
    const idx = filtered.indexOf(tag);
    if (idx >= 0) {
      filtered.splice(idx, 1);
    } else {
      filtered.push(tag);
    }
    if (filtered.length === 0 || (filtered.indexOf('CN') >= 0 && filtered.indexOf('OVERSEAS') >= 0)) {
      return ['GLOBAL'];
    }
    return filtered;
  }

  private regionChipLabel(tag: string): string {
    if (tag === 'CN') {
      return QmartI18n.t('oc_region_cn', this.locale);
    }
    if (tag === 'OVERSEAS') {
      return QmartI18n.t('oc_region_overseas', this.locale);
    }
    if (tag === 'GLOBAL') {
      return QmartI18n.t('oc_region_global', this.locale);
    }
    return tag;
  }

  private openNewAppWizard(): void {
    this.wizardOpGen += 1;
    this.resetWizardBusyFlags();
    this.wizardApp = undefined;
    this.wizardStep = 1;
    this.resetWizardDraftFields();
    this.devMessage = '';
    this.devMessageError = false;
    this.devViewMode = 'wizard';
  }

  private async openExistingAppWizard(appId: number): Promise<void> {
    if (this.wizardLoadingApp || !this.devLoggedIn || !QmartApi.hasDevToken()) {
      return;
    }
    const gen = this.devSessionGen;
    const wGen = ++this.wizardOpGen;
    this.resetWizardBusyFlags();
    this.wizardLoadingApp = true;
    this.devMessage = '';
    this.devMessageError = false;
    try {
      const detail = this.isDevStaff()
        ? await QmartApi.getAdminAppDetail(appId)
        : await QmartApi.getDeveloperApp(appId);
      if (
        this.disposed ||
        !this.devLoggedIn ||
        !QmartApi.hasDevToken() ||
        gen !== this.devSessionGen ||
        wGen !== this.wizardOpGen
      ) {
        return;
      }
      this.wizardApp = detail;
      this.importRepo = detail.github_repo ?? '';
      this.importPrefix = detail.release_tag_prefix ?? '';
      this.importIncludePrerelease = detail.include_prerelease === true;
      this.showAdvancedImportOptions = false;
      this.importCategory = detail.category || '效率工具';
      const agUrl = detail.appgallery_url || '';
      const atUrl = detail.apptest_url || '';
      const agRegions = this.normalizeRegionList(detail.appgallery_regions);
      const atRegions = this.normalizeRegionList(detail.apptest_regions);
      this.importAppGalleryUrl = agUrl;
      this.importAppTestUrl = atUrl;
      this.importAppGalleryRegions = [...agRegions];
      this.importAppTestRegions = [...atRegions];
      this.wizardStoreAppGallery = agUrl;
      this.wizardStoreAppTest = atUrl;
      this.wizardStoreAppGalleryRegions = [...agRegions];
      this.wizardStoreAppTestRegions = [...atRegions];
      this.wizardStep = 2;
      this.devViewMode = 'wizard';
    } catch (err) {
      if (
        !this.disposed &&
        this.devLoggedIn &&
        QmartApi.hasDevToken() &&
        gen === this.devSessionGen &&
        wGen === this.wizardOpGen
      ) {
        this.devMessage = I18n.t('加载应用详情失败：') + errorText(err);
        this.devMessageError = true;
      }
    } finally {
      if (!this.disposed && gen === this.devSessionGen && wGen === this.wizardOpGen) {
        this.wizardLoadingApp = false;
      }
    }
  }

  private closeDeveloperWizard(): void {
    this.wizardOpGen += 1;
    this.resetWizardBusyFlags();
    this.devViewMode = 'workspace';
    this.wizardApp = undefined;
    this.wizardStep = 1;
    this.resetWizardDraftFields();
    this.devMessage = '';
    this.devMessageError = false;
  }

  private openWebDeveloperConsole(): void {
    this.openExternalUrl(`${QmartApi.getBaseUrl()}/developer`);
  }

  private isDefaultGlobalRegions(regions: string[]): boolean {
    if (regions.length === 0) {
      return true;
    }
    if (regions.length === 1) {
      const tag = (regions[0] ?? '').trim().toUpperCase();
      return tag === 'GLOBAL' || tag === 'ALL';
    }
    return false;
  }

  private async handleWizardImportGitHub(): Promise<void> {
    if (this.wizardImporting || !this.devLoggedIn || !QmartApi.hasDevToken() || this.devViewMode !== 'wizard') {
      return;
    }
    const repo = this.importRepo.trim();
    if (repo.length === 0) {
      this.devMessage = I18n.t('请先输入 GitHub 仓库地址');
      this.devMessageError = true;
      return;
    }
    const gen = this.devSessionGen;
    const wGen = this.wizardOpGen;
    const existingAppId: number | undefined = this.wizardApp ? this.wizardApp.id : undefined;
    const importAgUrl = this.importAppGalleryUrl.trim();
    const importAtUrl = this.importAppTestUrl.trim();
    const importAgRegions = [...this.importAppGalleryRegions];
    const importAtRegions = [...this.importAppTestRegions];
    const payloadAgRegions: string[] | undefined = existingAppId !== undefined
      ? importAgRegions
      : (!this.isDefaultGlobalRegions(importAgRegions) ? importAgRegions : undefined);
    const payloadAtRegions: string[] | undefined = existingAppId !== undefined
      ? importAtRegions
      : (!this.isDefaultGlobalRegions(importAtRegions) ? importAtRegions : undefined);
    this.wizardImporting = true;
    this.devMessage = '';
    this.devMessageError = false;
    try {
      const detail = (this.isDevStaff() && this.wizardCuratedMode)
        ? await QmartApi.importFromGitHubAsStaff(
          repo,
          this.importCategory,
          this.importPrefix.trim(),
          this.importIncludePrerelease,
          importAgUrl,
          importAtUrl,
          payloadAgRegions,
          payloadAtRegions,
          existingAppId
        )
        : await QmartApi.importFromGitHub(
          repo,
          this.importCategory,
          this.importPrefix.trim(),
          this.importIncludePrerelease,
          importAgUrl,
          importAtUrl,
          payloadAgRegions,
          payloadAtRegions,
          existingAppId
        );
      if (
        this.disposed ||
        !this.devLoggedIn ||
        !QmartApi.hasDevToken() ||
        gen !== this.devSessionGen ||
        wGen !== this.wizardOpGen ||
        this.devViewMode !== 'wizard'
      ) {
        return;
      }
      this.wizardApp = detail;
      const syncedAgUrl = detail.appgallery_url ?? importAgUrl;
      const syncedAtUrl = detail.apptest_url ?? importAtUrl;
      const syncedAgRegions = this.normalizeRegionList(detail.appgallery_regions ?? importAgRegions);
      const syncedAtRegions = this.normalizeRegionList(detail.apptest_regions ?? importAtRegions);
      this.importAppGalleryUrl = syncedAgUrl;
      this.importAppTestUrl = syncedAtUrl;
      this.importAppGalleryRegions = [...syncedAgRegions];
      this.importAppTestRegions = [...syncedAtRegions];
      this.wizardStoreAppGallery = syncedAgUrl;
      this.wizardStoreAppTest = syncedAtUrl;
      this.wizardStoreAppGalleryRegions = [...syncedAgRegions];
      this.wizardStoreAppTestRegions = [...syncedAtRegions];
      this.wizardStep = 2;
      this.devMessage = I18n.t('已导入应用信息，请核对官方渠道链接并继续');
      this.devMessageError = false;
      this.loadMySubmittedApps();
    } catch (err) {
      if (
        !this.disposed &&
        this.devLoggedIn &&
        QmartApi.hasDevToken() &&
        gen === this.devSessionGen &&
        wGen === this.wizardOpGen &&
        this.devViewMode === 'wizard'
      ) {
        this.devMessage = errorText(err);
        this.devMessageError = true;
      }
    } finally {
      if (!this.disposed && gen === this.devSessionGen && wGen === this.wizardOpGen) {
        this.wizardImporting = false;
      }
    }
  }

  private async handleWizardSyncGitHub(): Promise<void> {
    if (!this.wizardApp || this.wizardSyncing || !this.devLoggedIn || !QmartApi.hasDevToken() || this.devViewMode !== 'wizard') {
      return;
    }
    const targetAppId = this.wizardApp.id;
    const isStaff = this.isDevStaff();
    const gen = this.devSessionGen;
    const wGen = this.wizardOpGen;
    this.wizardSyncing = true;
    this.devMessage = '';
    this.devMessageError = false;
    try {
      if (isStaff) {
        await QmartApi.syncAdminAppGitHub(targetAppId);
      } else {
        await QmartApi.syncDeveloperAppGitHub(targetAppId);
      }
      if (
        this.disposed ||
        !this.devLoggedIn ||
        !QmartApi.hasDevToken() ||
        gen !== this.devSessionGen ||
        wGen !== this.wizardOpGen ||
        this.devViewMode !== 'wizard' ||
        this.wizardApp?.id !== targetAppId
      ) {
        return;
      }
      const refreshed = isStaff
        ? await QmartApi.getAdminAppDetail(targetAppId)
        : await QmartApi.getDeveloperApp(targetAppId);
      if (
        this.disposed ||
        !this.devLoggedIn ||
        !QmartApi.hasDevToken() ||
        gen !== this.devSessionGen ||
        wGen !== this.wizardOpGen ||
        this.devViewMode !== 'wizard' ||
        this.wizardApp?.id !== targetAppId
      ) {
        return;
      }
      this.wizardApp = refreshed;
      this.devMessage = I18n.t('已触发 GitHub Release 同步');
      this.devMessageError = false;
      this.loadMySubmittedApps();
    } catch (err) {
      if (
        !this.disposed &&
        this.devLoggedIn &&
        QmartApi.hasDevToken() &&
        gen === this.devSessionGen &&
        wGen === this.wizardOpGen &&
        this.devViewMode === 'wizard' &&
        this.wizardApp?.id === targetAppId
      ) {
        this.devMessage = errorText(err);
        this.devMessageError = true;
      }
    } finally {
      if (!this.disposed && gen === this.devSessionGen && wGen === this.wizardOpGen) {
        this.wizardSyncing = false;
      }
    }
  }

  private async handleWizardSaveStoreLinks(): Promise<void> {
    if (!this.wizardApp || this.wizardSavingLinks || !this.devLoggedIn || !QmartApi.hasDevToken() || this.devViewMode !== 'wizard') {
      return;
    }
    const targetAppId = this.wizardApp.id;
    const gen = this.devSessionGen;
    const wGen = this.wizardOpGen;
    this.wizardSavingLinks = true;
    this.devMessage = '';
    this.devMessageError = false;
    try {
      const updated = await QmartApi.updateAppStoreLinks(
        targetAppId,
        this.wizardStoreAppGallery.trim(),
        this.wizardStoreAppTest.trim(),
        this.wizardStoreAppGalleryRegions,
        this.wizardStoreAppTestRegions
      );
      if (
        this.disposed ||
        !this.devLoggedIn ||
        !QmartApi.hasDevToken() ||
        gen !== this.devSessionGen ||
        wGen !== this.wizardOpGen ||
        this.devViewMode !== 'wizard' ||
        this.wizardApp?.id !== targetAppId
      ) {
        return;
      }
      this.wizardApp = updated;
      const savedAgUrl = updated.appgallery_url ?? '';
      const savedAtUrl = updated.apptest_url ?? '';
      const savedAgRegions = this.normalizeRegionList(updated.appgallery_regions);
      const savedAtRegions = this.normalizeRegionList(updated.apptest_regions);
      this.importAppGalleryUrl = savedAgUrl;
      this.importAppTestUrl = savedAtUrl;
      this.importAppGalleryRegions = [...savedAgRegions];
      this.importAppTestRegions = [...savedAtRegions];
      this.wizardStoreAppGallery = savedAgUrl;
      this.wizardStoreAppTest = savedAtUrl;
      this.wizardStoreAppGalleryRegions = [...savedAgRegions];
      this.wizardStoreAppTestRegions = [...savedAtRegions];
      this.devMessage = I18n.t('已保存商店渠道链接');
      this.devMessageError = false;
      this.loadMySubmittedApps();
    } catch (err) {
      if (
        !this.disposed &&
        this.devLoggedIn &&
        QmartApi.hasDevToken() &&
        gen === this.devSessionGen &&
        wGen === this.wizardOpGen &&
        this.devViewMode === 'wizard' &&
        this.wizardApp?.id === targetAppId
      ) {
        this.devMessage = errorText(err);
        this.devMessageError = true;
      }
    } finally {
      if (!this.disposed && gen === this.devSessionGen && wGen === this.wizardOpGen) {
        this.wizardSavingLinks = false;
      }
    }
  }

  private async handleWizardSubmitReview(): Promise<void> {
    if (!this.wizardApp || this.wizardSubmitting || !this.devLoggedIn || !QmartApi.hasDevToken() || this.devViewMode !== 'wizard') {
      return;
    }
    const targetAppId = this.wizardApp.id;
    const gen = this.devSessionGen;
    const wGen = this.wizardOpGen;
    this.wizardSubmitting = true;
    this.devMessage = '';
    this.devMessageError = false;
    try {
      const submitted = await QmartApi.submitForReview(targetAppId);
      if (
        this.disposed ||
        !this.devLoggedIn ||
        !QmartApi.hasDevToken() ||
        gen !== this.devSessionGen ||
        wGen !== this.wizardOpGen ||
        this.devViewMode !== 'wizard' ||
        this.wizardApp?.id !== targetAppId
      ) {
        return;
      }
      this.wizardApp = submitted;
      this.devMessage = I18n.t('已提交至管理员审核队列！');
      this.devMessageError = false;
      promptAction.showToast({ message: I18n.t('已提交至管理员审核队列！') });
      this.loadMySubmittedApps();
      this.staffReviewRefreshTick += 1;
    } catch (err) {
      if (
        !this.disposed &&
        this.devLoggedIn &&
        QmartApi.hasDevToken() &&
        gen === this.devSessionGen &&
        wGen === this.wizardOpGen &&
        this.devViewMode === 'wizard' &&
        this.wizardApp?.id === targetAppId
      ) {
        this.devMessage = errorText(err);
        this.devMessageError = true;
      }
    } finally {
      if (!this.disposed && gen === this.devSessionGen && wGen === this.wizardOpGen) {
        this.wizardSubmitting = false;
      }
    }
  }

  private async handleWizardPublishDirectAsStaff(): Promise<void> {
    if (!this.wizardApp || this.wizardSubmitting || !this.isDevStaff() || !QmartApi.hasDevToken() || this.devViewMode !== 'wizard') {
      return;
    }
    const targetAppId = this.wizardApp.id;
    const gen = this.devSessionGen;
    const wGen = this.wizardOpGen;
    this.wizardSubmitting = true;
    this.devMessage = '';
    this.devMessageError = false;
    try {
      const published = await QmartApi.publishAppAsStaff(targetAppId, '');
      if (
        this.disposed ||
        !this.devLoggedIn ||
        !QmartApi.hasDevToken() ||
        gen !== this.devSessionGen ||
        wGen !== this.wizardOpGen ||
        this.devViewMode !== 'wizard' ||
        this.wizardApp?.id !== targetAppId
      ) {
        return;
      }
      this.wizardApp = published;
      this.devMessage = I18n.t('应用已直接审核通过并上架！');
      this.devMessageError = false;
      promptAction.showToast({ message: I18n.t('应用已直接审核通过并上架！') });
      this.loadMySubmittedApps();
      this.staffReviewRefreshTick += 1;
    } catch (err) {
      if (
        !this.disposed &&
        this.devLoggedIn &&
        QmartApi.hasDevToken() &&
        gen === this.devSessionGen &&
        wGen === this.wizardOpGen &&
        this.devViewMode === 'wizard' &&
        this.wizardApp?.id === targetAppId
      ) {
        this.devMessage = errorText(err);
        this.devMessageError = true;
      }
    } finally {
      if (!this.disposed && gen === this.devSessionGen && wGen === this.wizardOpGen) {
        this.wizardSubmitting = false;
      }
    }
  }

  private openDetail(slug: string): void {
    this.getUIContext().getRouter().pushUrl({
      url: 'pages/QmartDetail',
      params: { slug: slug }
    }).catch((err: Object) => {
      this.bannerError = QmartI18n.tf('open_detail_failed', { 'err': errorText(err) }, this.locale);
    });
  }

  private openStory(card: QmartExploreCard): void {
    const slugs = card.apps.map((a: QmartAppSummary) => a.slug).join(',');
    this.getUIContext().getRouter().pushUrl({
      url: 'pages/QmartStoryDetail',
      params: {
        cardId: card.id,
        title: card.title,
        slugs: slugs
      }
    }).catch(() => {
      if (card.apps.length > 0) {
        this.openDetail(card.apps[0].slug);
      }
    });
  }

  private openCategory(category: string): void {
    this.getUIContext().getRouter().pushUrl({
      url: 'pages/QmartCategory',
      params: { category: category }
    }).catch((err: Object) => {
      this.bannerError = QmartI18n.tf('open_category_failed', { 'err': errorText(err) }, this.locale);
    });
  }

  private openAllAppsRanking(by: string = 'downloads'): void {
    this.getUIContext().getRouter().pushUrl({
      url: 'pages/QmartRanking',
      params: {
        category: '全部',
        by: by
      }
    }).catch((err: Object) => {
      this.bannerError = QmartI18n.tf('open_ranking_failed', { 'err': errorText(err) }, this.locale);
    });
  }

  private openSection(sec: QmartStoreShelfSection): void {
    if (sec.target_type === 'ranking') {
      this.openAllAppsRanking(sec.target_value || 'downloads');
      return;
    }
    this.getUIContext().getRouter().pushUrl({
      url: 'pages/QmartSection',
      params: {
        sectionKey: sec.key,
        title: sec.title,
        subtitle: sec.subtitle ?? '',
        showRank: Boolean(sec.show_rank)
      }
    }).catch((err: Object) => {
      this.bannerError = QmartI18n.tf('open_ranking_failed', { 'err': errorText(err) }, this.locale);
    });
  }

  private openSectionByKey(key: string, title: string, showRank: boolean = false): void {
    this.getUIContext().getRouter().pushUrl({
      url: 'pages/QmartSection',
      params: {
        sectionKey: key,
        title: title,
        subtitle: '',
        showRank: showRank
      }
    }).catch((err: Object) => {
      this.bannerError = QmartI18n.tf('open_ranking_failed', { 'err': errorText(err) }, this.locale);
    });
  }

  private tabBarIndexForLogical(logicalTab: number): number {
    if (!this.hideDeveloperTab) {
      if (logicalTab >= 0 && logicalTab <= 3) {
        return logicalTab;
      }
      return 3;
    }
    if (logicalTab === 0 || logicalTab === 1) {
      return logicalTab;
    }
    return 2;
  }

  private logicalTabForBarIndex(barIdx: number): number {
    if (!this.hideDeveloperTab) {
      return barIdx;
    }
    if (barIdx === 0 || barIdx === 1) {
      return barIdx;
    }
    return 3;
  }

  private syncTabBarIndex(logicalTab: number): void {
    if (logicalTab < 0 || logicalTab > 3) {
      return;
    }
    if (this.hideDeveloperTab && logicalTab === 2) {
      return;
    }
    const barIdx = this.tabBarIndexForLogical(logicalTab);
    try {
      if (this.hideDeveloperTab) {
        this.compactTabController.changeIndex(barIdx);
      } else {
        this.tabController.changeIndex(barIdx);
      }
    } catch (_) {
      // ignore if tab controller not mounted
    }
  }

  private onHideDeveloperTabChanged(): void {
    if (this.hideDeveloperTab && this.currentTab === 2) {
      this.switchTab(3, false);
    }
    setTimeout(() => {
      this.syncTabBarIndex(this.currentTab);
    }, 0);
  }

  private handleExploreAction(target: string): void {
    if (target === 'developer_upload') {
      this.switchTab(2);
      this.syncTabBarIndex(2);
    } else if (target === 'downloads' || target === 'apps') {
      this.switchTab(1);
      this.syncTabBarIndex(1);
    } else if (target.length > 0) {
      this.openDetail(target);
    }
  }

  private openPage(url: string): void {
    this.getUIContext().getRouter().pushUrl({ url: url }).catch(() => {});
  }

  private resolvedExploreCards(): QmartExploreCard[] {
    const out: QmartExploreCard[] = OpenCoreStoreActions.filterEligibleExploreCards(this.exploreCards);
    const seenTypes: Set<string> = new Set<string>();
    for (let i = 0; i < out.length; i++) {
      seenTypes.add(out[i].card_type);
    }

    // Only build local fallback sections from apps that have a valid regional AppGallery / AppTest channel.
    const eligibleApps: QmartAppSummary[] = this.apps.filter(
      (a: QmartAppSummary) => OpenCoreStoreActions.hasOfficialStoreChannel(a)
    );
    if (eligibleApps.length > 0 && out.length < 3) {
      const primary = eligibleApps[0];
      const shots = primary.preview_screenshots;
      const heroCover = shots && shots.length > 0 ? shots[0].url : primary.icon_url;
      if (!seenTypes.has('hero_story')) {
        out.push({
          id: -901,
          card_type: 'hero_story',
          eyebrow: QmartI18n.t('editorial_featured', this.locale),
          title: QmartI18n.tf('fallback_hero_title', { 'name': primary.name }, this.locale),
          subtitle: primary.subtitle || QmartI18n.t('fallback_hero_sub', this.locale),
          cover_url: heroCover,
          accent_color: '#172C53',
          target_devices: ['phone', 'tablet', 'pc_2in1'],
          app_ids: eligibleApps.slice(0, 5).map((a: QmartAppSummary) => a.id),
          apps: eligibleApps.slice(0, 5),
          action_label: OpenCoreStoreActions.pillLabel(primary, this.locale),
          action_target: primary.slug,
          sort_order: 20,
          is_published: true
        });
      }
      if (!seenTypes.has('app_list_shelf')) {
        out.push({
          id: -902,
          card_type: 'app_list_shelf',
          eyebrow: QmartI18n.t('recommend', this.locale),
          title: QmartI18n.t('fallback_fresh_title', this.locale),
          subtitle: QmartI18n.t('fallback_fresh_sub', this.locale),
          cover_url: undefined,
          accent_color: this.accentColor,
          target_devices: ['phone', 'tablet', 'pc_2in1'],
          app_ids: eligibleApps.slice(0, 5).map((a: QmartAppSummary) => a.id),
          apps: eligibleApps.slice(0, 5),
          action_label: QmartI18n.t('view', this.locale),
          action_target: 'downloads',
          sort_order: 30,
          is_published: true
        });
      }
      if (!seenTypes.has('rank_chart')) {
        out.push({
          id: -903,
          card_type: 'rank_chart',
          eyebrow: QmartI18n.t('hot_ranking', this.locale),
          title: QmartI18n.t('fallback_hot_title', this.locale),
          subtitle: QmartI18n.t('fallback_hot_sub', this.locale),
          cover_url: undefined,
          accent_color: '#18181B',
          target_devices: ['phone', 'tablet', 'pc_2in1'],
          app_ids: eligibleApps.slice(0, 5).map((a: QmartAppSummary) => a.id),
          apps: eligibleApps.slice(0, 5),
          action_label: QmartI18n.t('all_rankings', this.locale),
          action_target: 'downloads',
          sort_order: 40,
          is_published: true
        });
      }
    }
    return out;
  }

  private featuredAppAsHeroCard(): QmartExploreCard | undefined {
    const eligible = this.apps.filter((a: QmartAppSummary) => OpenCoreStoreActions.hasOfficialStoreChannel(a));
    if (eligible.length === 0) {
      return undefined;
    }
    const hero = eligible[0];
    return {
      id: -101,
      card_type: 'hero_story',
      eyebrow: QmartI18n.t('featured_banner_badge', this.locale),
      title: hero.name,
      subtitle: hero.subtitle || QmartI18n.tf('featured_banner_sub', { 'cat': QmartI18n.tCategory(hero.category, this.locale) }, this.locale),
      cover_url: hero.preview_screenshots && hero.preview_screenshots.length > 0
        ? hero.preview_screenshots[0].url
        : hero.icon_url,
      accent_color: '#172C53',
      target_devices: ['phone', 'tablet', 'pc_2in1'],
      app_ids: [hero.id],
      apps: [hero],
      action_label: OpenCoreStoreActions.pillLabel(hero, this.locale),
      action_target: hero.slug,
      sort_order: 0,
      is_published: true
    };
  }

  private pageTitle(): string {
    if (this.currentTab === 1) {
      return QmartI18n.t('tab_apps', this.locale);
    }
    if (this.currentTab === 2) {
      return QmartI18n.t('tab_upload', this.locale);
    }
    if (this.currentTab === 3) {
      return QmartI18n.t('tab_me', this.locale);
    }
    return QmartI18n.t('tab_explore', this.locale);
  }

  private isWideScreen(): boolean {
    return isQmartWideUi(this.windowWidth, this.windowHeight, this.displayWide);
  }

  private isCompactWideLandscape(): boolean {
    return this.isWideScreen() && this.windowHeight > 0 && this.windowHeight < 500;
  }

  private floatingTabMaterial(): uiMaterial.ImmersiveMaterial | undefined {
    if (!QmartAppearance.glassAvailable(this.materialMode)) {
      return undefined;
    }
    try {
      return QmartAppearance.createTabBarMaterial(this.tabMaterialIndex, this.accentColor, this.darkMode, this.materialMode);
    } catch (_) {
      return undefined;
    }
  }

  private floatingBarWidth(): number {
    if (this.hideDeveloperTab) {
      return this.isWideScreen() ? 256 : Math.min(256, Math.max(216, this.windowWidth - 48));
    }
    return this.isWideScreen() ? 312 : Math.min(310, Math.max(264, this.windowWidth - 40));
  }

  // ==========================================================================
  // UI Builders (Top Header, Explore, Apps, Developer Hub, Me & Modals)
  // ==========================================================================

  @Builder
  private TopHeaderBar() {
    if (this.pcSettingsOpen && useQmartPcSidebar(this.windowWidth)) {
      Row({ space: 10 }) {
        QmartGlassButton({
          symbol: $r('sys.symbol.chevron_left'),
          liquidGlass: true,
          fixedWidth: 40,
          buttonHeight: 40,
          iconSize: 20,
          onTap: () => {
            this.pcSettingsOpen = false;
          }
        })
        Text(QmartI18n.t('settings', this.locale))
          .fontSize(22)
          .fontWeight(FontWeight.Bold)
          .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
          .maxLines(1)
          .layoutWeight(1)
      }
      .width('100%')
      .padding({
        left: 18,
        right: isQmartPc2in1Device() ? QMART_PC_DECOR_RIGHT_INSET : 16,
        top: this.statusBarInset + 10,
        bottom: 10
      })
    } else if (this.searchOpen && (this.currentTab === 0 || this.currentTab === 1) && !useQmartPcSidebar(this.windowWidth)) {
      Row({ space: 10 }) {
        QmartGlassButton({
          symbol: $r('sys.symbol.chevron_left'),
          liquidGlass: true,
          fixedWidth: 40,
          buttonHeight: 40,
          iconSize: 20,
          onTap: () => {
            this.closeSearch();
          }
        })

        Row({ space: 8 }) {
          SymbolGlyph($r('sys.symbol.magnifyingglass'))
            .fontSize(16)
            .fontColor([this.darkMode ? '#D1D5DB' : '#4B5563'])
          TextInput({ text: this.searchText, placeholder: QmartI18n.t('search_placeholder', this.locale) })
            .id('qmart_search_input')
            .defaultFocus(true)
            .focusable(true)
            .enterKeyType(EnterKeyType.Search)
            .layoutWeight(1)
            .height(38)
            .fontSize(14)
            .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
            .placeholderColor(this.darkMode ? '#9CA3AF' : '#6B7280')
            .backgroundColor(Color.Transparent)
            .padding({ left: 0, right: 0 })
            .onAppear(() => {
              try {
                this.getUIContext().getFocusController().requestFocus('qmart_search_input');
              } catch (_) {
                // ignore
              }
            })
            .onChange((val: string) => {
              this.searchText = val;
              if (val.trim().length === 0 && this.submittedSearchQuery.length > 0) {
                this.submittedSearchQuery = '';
                this.loadApps();
              }
            })
            .onSubmit(() => {
              this.submitSearch();
            })

          if (this.searchText.length > 0) {
            SymbolGlyph($r('sys.symbol.xmark'))
              .fontSize(14)
              .fontColor([this.darkMode ? '#D1D5DB' : '#666E7A'])
              .onClick(() => {
                this.searchText = '';
                this.submittedSearchQuery = '';
                this.loadApps();
                try {
                  this.getUIContext().getFocusController().requestFocus('qmart_search_input');
                } catch (_) {
                  // ignore
                }
              })
          }

          Text(QmartI18n.t('search', this.locale))
            .fontSize(14)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.accentColor)
            .padding({ left: 6, right: 4 })
            .onClick(() => {
              this.submitSearch();
            })
        }
        .layoutWeight(1)
        .height(42)
        .padding({ left: 14, right: 14 })
        .backgroundColor(this.darkMode ? '#E624262C' : '#F2FFFFFF')
        .borderRadius(21)
        .border({ width: 0.7, color: this.darkMode ? '#29FFFFFF' : '#1F000000' })
        .shadow({ radius: 12, color: this.darkMode ? '#33000000' : '#14000000', offsetX: 0, offsetY: 3 })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: this.statusBarInset + 8, bottom: 10 })
    } else if (this.currentTab === 2 && this.devLoggedIn && this.devViewMode === 'wizard') {
      Row({ space: 10 }) {
        QmartGlassButton({
          symbol: $r('sys.symbol.chevron_left'),
          liquidGlass: true,
          fixedWidth: 40,
          buttonHeight: 40,
          iconSize: 20,
          onTap: () => {
            this.closeDeveloperWizard();
          }
        })

        Text(this.wizardApp ? (I18n.t('管理 · ') + this.wizardApp.name) : I18n.t('上架新应用'))
          .fontSize(21)
          .fontWeight(FontWeight.Bold)
          .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
          .layoutWeight(1)
      }
      .width('100%')
      .padding({
        left: 16,
        right: isQmartPc2in1Device() ? QMART_PC_DECOR_RIGHT_INSET : 16,
        top: this.statusBarInset + 10,
        bottom: 10
      })
    } else {
      Row({ space: 10 }) {
        if (useQmartPcSidebar(this.windowWidth) && this.tabHistory.length > 0) {
          QmartGlassButton({
            symbol: $r('sys.symbol.chevron_left'),
            liquidGlass: true,
            fixedWidth: 36,
            buttonHeight: 36,
            iconSize: 18,
            onTap: () => this.handlePcBackTap()
          })
        }

        Row({ space: 8 }) {
          Text(this.pageTitle())
            .fontSize(this.isCompactWideLandscape() ? 24 : 28)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
            .maxLines(1)

          if ((this.currentTab === 0 || this.currentTab === 1) && this.regionInfo && this.regionInfo.country_code.length > 0) {
            Row({ space: 4 }) {
              SymbolGlyph($r('sys.symbol.worldclock'))
                .fontSize(11)
                .fontColor([this.accentColor])
              Text(this.regionInfo.country_code.toUpperCase())
                .fontSize(11)
                .fontWeight(FontWeight.Bold)
                .fontColor(this.accentColor)
            }
            .height(22)
            .padding({ left: 8, right: 8 })
            .borderRadius(11)
            .backgroundColor(this.darkMode ? '#221E3A8A' : '#EBF2FF')
            .border({ width: 0.6, color: this.darkMode ? '#443B82F6' : '#330A59F7' })
          }
        }
        .alignItems(VerticalAlign.Center)
        .layoutWeight(1)

        if (this.externalCastDetected || this.bigScreenLandscape) {
          QmartGlassButton({
            symbol: $r('sys.symbol.display'),
            liquidGlass: !this.bigScreenLandscape,
            filled: this.bigScreenLandscape,
            fixedWidth: 40,
            buttonHeight: 40,
            iconSize: 18,
            onTap: () => {
              WindowDisplayAdapter.toggleBigScreenLandscape();
            }
          })
        }

        if (this.currentTab === 0 || this.currentTab === 1) {
          QmartGlassButton({
            symbol: $r('sys.symbol.arrow_clockwise'),
            liquidGlass: true,
            fixedWidth: 40,
            buttonHeight: 40,
            iconSize: 18,
            onTap: () => {
              this.loadStorefront(true);
              this.runStartupUpdateChecks(true);
            }
          })
          if (!useQmartPcSidebar(this.windowWidth)) {
            QmartGlassButton({
              symbol: $r('sys.symbol.magnifyingglass'),
              liquidGlass: true,
              fixedWidth: 40,
              buttonHeight: 40,
              iconSize: 19,
              onTap: () => {
                this.openSearch();
              }
            })
          }
        } else if (this.currentTab === 2 && this.devLoggedIn) {
          QmartGlassButton({
            symbol: $r('sys.symbol.arrow_clockwise'),
            liquidGlass: true,
            fixedWidth: 40,
            buttonHeight: 40,
            iconSize: 18,
            onTap: () => {
              this.loadMySubmittedApps();
            }
          })
        } else if (this.currentTab === 3) {
          QmartGlassButton({
            symbol: $r('sys.symbol.gearshape'),
            liquidGlass: true,
            fixedWidth: 40,
            buttonHeight: 40,
            iconSize: 19,
            onTap: () => this.openSettingsView()
          })
        }
      }
      .width('100%')
      .padding({
        left: 18,
        right: isQmartPc2in1Device() ? QMART_PC_DECOR_RIGHT_INSET : 16,
        top: this.statusBarInset + 10,
        bottom: 10
      })
    }
  }

  private exploreCardKey(prefix: string, card: QmartExploreCard): string {
    const appSig = card.apps.map((a: QmartAppSummary) => `${a.id}:${a.latest_version ?? ''}`).join(',');
    return `${prefix}-${this.locale}-${card.id}-${card.card_type}-${card.title}-${card.cover_url ?? ''}-${appSig}`;
  }

  @Builder
  private ExploreTabView() {
    Refresh({ refreshing: $$this.refreshingExplore }) {
      List({ space: 18 }) {
        if (this.bannerError.length > 0) {
          ListItem() {
            Row({ space: 10 }) {
              SymbolGlyph($r('sys.symbol.exclamationmark_circle'))
                .fontSize(18)
                .fontColor(['#D93025'])
              Text(this.bannerError)
                .fontSize(13)
                .fontColor('#D93025')
                .layoutWeight(1)
            }
            .width('100%')
            .padding(14)
            .backgroundColor(this.darkMode ? '#331A1A' : '#FEF2F2')
            .borderRadius(16)
          }
        }

        if (this.loadingExplore && this.exploreCards.length === 0) {
          ListItem() {
            Column({ space: 12 }) {
              LoadingProgress().width(32).height(32).color(this.accentColor)
              Text(QmartI18n.t('explore_loading', this.locale))
                .fontSize(13)
                .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
            }
            .width('100%')
            .padding({ top: 96, bottom: 96 })
            .alignItems(HorizontalAlign.Center)
          }
        } else if (this.exploreDisplayCount === 0) {
          ListItem() {
            Column({ space: 12 }) {
              Text(QmartI18n.t('explore_empty_title', this.locale))
                .fontSize(16)
                .fontWeight(FontWeight.Medium)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
              Text(QmartI18n.t('explore_empty_desc', this.locale))
                .fontSize(13)
                .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
              Text(this.resolvedRegionNotice())
                .fontSize(12)
                .lineHeight(18)
                .textAlign(TextAlign.Center)
                .fontColor(this.darkMode ? '#9CA3AF' : '#64748B')
                .width('100%')
              QmartGlassButton({
                label: QmartI18n.t('explore_refresh', this.locale),
                filled: true,
                buttonHeight: 38,
                fontSize: 14,
                onTap: () => this.loadStorefront(true)
              })
            }
            .width('100%')
            .padding(32)
            .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
            .borderRadius(24)
            .alignItems(HorizontalAlign.Center)
          }
        } else if (this.isWideScreen()) {
          // Virtualized equal-height adaptive PC / Tablet rows
          LazyForEach(this.exploreWideDataSource, (row: ExploreWideRow) => {
            ListItem() {
              Row({ space: 16 }) {
                ForEach(row.cards, (card: QmartExploreCard) => {
                  Column() {
                    ExploreCardSection({
                      card: card,
                      fixedHeight: row.fixedHeight,
                      onOpenApp: (slug: string) => this.openDetail(slug),
                      onOpenStory: (c: QmartExploreCard) => this.openStory(c),
                      onAction: (target: string) => this.handleExploreAction(target)
                    })
                  }
                  .layoutWeight(1)
                }, (card: QmartExploreCard) => this.exploreCardKey('explore-wide', card))
              }
              .width('100%')
              .alignItems(VerticalAlign.Top)
            }
          }, (row: ExploreWideRow) => `${this.locale}-${row.rowKey}-${row.cards.map((c: QmartExploreCard) => this.exploreCardKey('r', c)).join('|')}`)
        } else {
          LazyForEach(this.explorePhoneDataSource, (card: QmartExploreCard) => {
            ListItem() {
              ExploreCardSection({
                card: card,
                onOpenApp: (slug: string) => this.openDetail(slug),
                onOpenStory: (c: QmartExploreCard) => this.openStory(c),
                onAction: (target: string) => this.handleExploreAction(target)
              })
            }
          }, (card: QmartExploreCard) => this.exploreCardKey('explore-today', card))

          if (this.historyExploreCards.length > 0) {
            ListItem() {
              Row({ space: 8 }) {
                Text(QmartI18n.t('history_recs', this.locale))
                  .fontSize(19)
                  .fontWeight(FontWeight.Bold)
                  .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
              }
              .width('100%')
              .padding({ top: 10, left: 4, right: 4 })
              .alignItems(VerticalAlign.Bottom)
            }

            LazyForEach(this.exploreHistoryDataSource, (card: QmartExploreCard) => {
              ListItem() {
                ExploreCardSection({
                  card: card,
                  onOpenApp: (slug: string) => this.openDetail(slug),
                  onOpenStory: (c: QmartExploreCard) => this.openStory(c),
                  onAction: (target: string) => this.handleExploreAction(target)
                })
              }
            }, (card: QmartExploreCard) => this.exploreCardKey('explore-hist', card))
          }
        }
      }
      .width('100%')
      .height('100%')
      .cachedCount(2)
      .scrollBar(BarState.Off)
      .edgeEffect(EdgeEffect.Spring)
      .contentStartOffset(this.statusBarInset + 64)
      .contentEndOffset(this.floatingTabBottomMargin() + this.tabHeight + 32)
      .padding({ left: 16, right: 16 })
    }
    .width('100%')
    .height('100%')
    .onRefreshing(async () => {
      await this.loadExplore(true);
      this.refreshingExplore = false;
    })
  }

  @Builder
  private AppsTabView() {
    Refresh({ refreshing: $$this.refreshingApps }) {
      if (this.submittedSearchQuery.length > 0) {
        // Virtualized Search Results List
        List({ space: 0 }) {
          ListItem() {
            Row() {
              Column({ space: 2 }) {
                Text(QmartI18n.tf('search_results_title', { 'q': this.submittedSearchQuery }, this.locale))
                  .fontSize(20)
                  .fontWeight(FontWeight.Bold)
                  .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                Text(QmartI18n.tf('search_results_count', { 'count': String(this.searchDisplayCount) }, this.locale))
                  .fontSize(12)
                  .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
              }
              .alignItems(HorizontalAlign.Start)
              .layoutWeight(1)
            }
            .width('100%')
            .padding({ left: 2, right: 2, bottom: 16 })
          }

          if (this.loadingApps && this.searchDisplayCount === 0) {
            ListItem() {
              Column({ space: 10 }) {
                LoadingProgress().width(28).height(28).color(this.accentColor)
                Text(QmartI18n.t('searching_apps', this.locale))
                  .fontSize(13)
                  .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
              }
              .width('100%')
              .padding(48)
              .alignItems(HorizontalAlign.Center)
            }
          } else if (this.appsError.length > 0 && this.searchDisplayCount === 0) {
            ListItem() {
              Column({ space: 12 }) {
                Text(this.appsError)
                  .fontSize(13)
                  .lineHeight(19)
                  .textAlign(TextAlign.Center)
                  .fontColor('#D93025')
                  .width('100%')
                QmartGlassButton({
                  label: QmartI18n.t('reload', this.locale),
                  filled: true,
                  buttonHeight: 36,
                  fontSize: 13.5,
                  onTap: () => this.loadApps(true)
                })
              }
              .width('100%')
              .padding(32)
              .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
              .borderRadius(20)
              .alignItems(HorizontalAlign.Center)
            }
          } else if (this.searchDisplayCount === 0) {
            ListItem() {
              Column({ space: 10 }) {
                Text(QmartI18n.t('search_empty_title', this.locale))
                  .fontSize(15)
                  .fontWeight(FontWeight.Medium)
                  .fontColor(this.darkMode ? '#E5E7EB' : '#4B5563')
                Text(QmartI18n.t('search_empty_desc', this.locale))
                  .fontSize(12)
                  .fontColor(this.darkMode ? '#8E8E93' : '#8E95A2')
              }
              .width('100%')
              .padding(44)
              .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
              .borderRadius(20)
              .alignItems(HorizontalAlign.Center)
            }
          } else {
            LazyForEach(this.searchAppsDataSource, (app: QmartAppSummary, idx: number) => {
              ListItem() {
                Column() {
                  Row({ space: 14 }) {
                    QmartAppIcon({
                      iconUrl: app.icon_url ?? '',
                      fallbackText: app.name,
                      iconSize: 56,
                      iconRadius: 14
                    })
                    Column({ space: 3 }) {
                      Row({ space: 0 }) {
                        Text(app.name)
                          .fontSize(16)
                          .fontWeight(FontWeight.Medium)
                          .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                          .maxLines(1)
                          .textOverflow({ overflow: TextOverflow.Ellipsis })
                          .constraintSize({ maxWidth: '82%' })
                        if (app.is_claimed) {
                          VerifiedShieldIcon({ iconSize: 14 })
                        }
                      }
                      .width('100%')
                      .alignItems(VerticalAlign.Center)

                      Text(app.subtitle || app.developer_name)
                        .fontSize(12.5)
                        .fontColor(this.darkMode ? '#9CA3AF' : '#7A828E')
                        .maxLines(1)
                        .textOverflow({ overflow: TextOverflow.Ellipsis })
                        .width('100%')

                      Text(`★ ${(app.composite_rating ?? 4.0).toFixed(1)} · ${QmartI18n.tCategory(app.category, this.locale)}${app.latest_version ? ' · v' + app.latest_version : ''}`)
                        .fontSize(11)
                        .fontColor(this.darkMode ? '#6B7280' : '#9AA2B0')
                    }
                    .layoutWeight(1)
                    .alignItems(HorizontalAlign.Start)

                    AppGalleryPillButton({
                      label: OpenCoreStoreActions.pillLabel(app, this.locale),
                      darkSurface: false,
                      darkMode: this.darkMode,
                      onTap: () => {
                        if (OpenCoreStoreActions.preferredOfficialStoreUrl(app).length > 0) {
                          OpenCoreStoreActions.openAppOfficialChannel(this.abilityContext(), app, this.locale);
                        } else {
                          this.openDetail(app.slug);
                        }
                      }
                    })
                  }
                  .width('100%')
                  .padding({ left: 16, right: 16, top: 12, bottom: 12 })
                  .onClick(() => this.openDetail(app.slug))
                }
                .width('100%')
                .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
                .borderRadius({
                  topLeft: idx === 0 ? 22 : 0,
                  topRight: idx === 0 ? 22 : 0,
                  bottomLeft: idx === this.searchDisplayCount - 1 ? 22 : 0,
                  bottomRight: idx === this.searchDisplayCount - 1 ? 22 : 0
                })
              }
            }, (app: QmartAppSummary, idx: number) => `app-search-${this.locale}-${this.searchDisplayCount}-${app.id}-${idx}-${app.latest_version ?? ''}-${app.appgallery_url ?? ''}-${app.apptest_url ?? ''}-${this.installedTick}`)
          }
        }
        .width('100%')
        .height('100%')
        .cachedCount(6)
        .scrollBar(BarState.Off)
        .edgeEffect(EdgeEffect.Spring)
        .contentStartOffset(this.statusBarInset + 64)
        .contentEndOffset(this.floatingTabBottomMargin() + this.tabHeight + 32)
        .padding({ left: 16, right: 16 })
      } else {
        List({ space: 20 }) {
          if (useQmartPcSidebar(this.windowWidth) && this.searchHistory.length > 0) {
            ListItem() {
              this.PcSearchHistoryStrip()
            }
          }
          // 1. Top Multi-Banner "重磅精选" Carousel (full-bleed with right-edge peek affordance)
          if (this.appsHome && this.appsHome.hero_banners.length > 0) {
            ListItem() {
              StoreHeroSwiper({
                banners: this.appsHome.hero_banners,
                edgeInset: 16,
                active: this.pageVisible && this.currentTab === 1,
                installedTick: this.installedTick,
                onOpenApp: (slug: string) => this.openDetail(slug)
              })
            }
          } else if (this.featuredAppAsHeroCard()) {
            ListItem() {
              Column() {
                HeroStoryCard({
                  card: this.featuredAppAsHeroCard()!,
                  onOpenApp: (slug: string) => this.openDetail(slug),
                  onOpenStory: (c: QmartExploreCard) => this.openStory(c),
                  onAction: (target: string) => this.handleExploreAction(target)
                })
              }
              .width('100%')
              .padding({ left: 16, right: 16 })
            }
          }

          // 2. Category Pill Strip — tapping any category opens its dedicated Category Hub page
          ListItem() {
            Scroll() {
              Row({ space: 10 }) {
                ForEach(this.categories, (cat: string) => {
                  Row({ space: 5 }) {
                    if (cat === '精选') {
                      SymbolGlyph($r('sys.symbol.star_fill'))
                        .fontSize(14)
                        .fontColor([Color.White])
                    }
                    Text(QmartI18n.tCategory(cat, this.locale))
                      .fontSize(14)
                      .fontWeight(FontWeight.Medium)
                      .fontColor(
                        cat === '精选'
                          ? Color.White
                          : (this.darkMode ? '#E5E7EB' : '#18181B')
                      )
                  }
                  .height(38)
                  .padding({ left: 16, right: 16 })
                  .backgroundColor(
                    cat === '精选'
                      ? (this.darkMode ? this.accentColor : '#2B2D33')
                      : (this.darkMode ? '#1C1C1E' : Color.White)
                  )
                  .borderRadius(19)
                  .border({
                    width: 0.5,
                    color: cat === '精选' ? Color.Transparent : (this.darkMode ? '#2C2C2E' : '#14000000')
                  })
                  .onClick(() => {
                    if (cat === '精选') {
                      this.selectedCategory = '精选';
                      this.loadApps(true);
                    } else {
                      this.openCategory(cat);
                    }
                  })
                }, (cat: string) => `cat-pill-${cat}`)
              }
              .padding({ left: 16, right: 16, top: 2, bottom: 4 })
            }
            .align(Alignment.TopStart)
            .scrollable(ScrollDirection.Horizontal)
            .scrollBar(BarState.Off)
            .width('100%')
          }

          if (this.loadingApps && !this.appsHome) {
            ListItem() {
              Column({ space: 10 }) {
                LoadingProgress().width(30).height(30).color(this.accentColor)
                Text(QmartI18n.t('apps_loading', this.locale))
                  .fontSize(13)
                  .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
              }
              .width('100%')
              .padding(52)
              .alignItems(HorizontalAlign.Center)
            }
          } else if (this.appsError.length > 0 && !this.appsHome) {
            ListItem() {
              Column({ space: 12 }) {
                Text(this.appsError)
                  .fontSize(13)
                  .lineHeight(19)
                  .textAlign(TextAlign.Center)
                  .fontColor('#D93025')
                  .width('100%')
                QmartGlassButton({
                  label: QmartI18n.t('reload', this.locale),
                  filled: true,
                  buttonHeight: 38,
                  fontSize: 14,
                  onTap: () => this.loadApps(true)
                })
              }
              .width('calc(100% - 32vp)')
              .margin({ left: 16, right: 16 })
              .padding(32)
              .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
              .borderRadius(22)
              .alignItems(HorizontalAlign.Center)
            }
          } else if (this.appsHome) {
            if (
              this.appsHome.worth_trying.length === 0 &&
              this.appsHome.fresh_apps.length === 0 &&
              this.appsHome.popular_apps.length === 0 &&
              this.appsHome.hero_banners.length === 0
            ) {
              ListItem() {
                Column({ space: 12 }) {
                  Text(QmartI18n.t('explore_empty_title', this.locale))
                    .fontSize(16)
                    .fontWeight(FontWeight.Medium)
                    .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                  Text(this.resolvedRegionNotice())
                    .fontSize(12.5)
                    .lineHeight(18)
                    .textAlign(TextAlign.Center)
                    .fontColor(this.darkMode ? '#9CA3AF' : '#64748B')
                    .width('100%')
                  QmartGlassButton({
                    label: QmartI18n.t('explore_refresh', this.locale),
                    filled: true,
                    buttonHeight: 38,
                    fontSize: 14,
                    onTap: () => this.loadApps(true)
                  })
                }
                .width('calc(100% - 32vp)')
                .margin({ left: 16, right: 16 })
                .padding(32)
                .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
                .borderRadius(22)
                .alignItems(HorizontalAlign.Center)
              }
            } else {
              if (this.appsHome.sections && this.appsHome.sections.length > 0) {
                ForEach(this.appsHome.sections, (sec: QmartStoreShelfSection) => {
                  ListItem() {
                    TriadAppShelf({
                      title: sec.title,
                      subtitle: sec.subtitle ?? '',
                      apps: sec.apps,
                      showRank: Boolean(sec.show_rank),
                      installedTick: this.installedTick,
                      onOpenApp: (slug: string) => this.openDetail(slug),
                      onMore: () => this.openSection(sec)
                    })
                  }
                }, (sec: QmartStoreShelfSection) => `oc-home-sec-${sec.key}-${sec.title}-${sec.apps.length}-${this.locale}`)
              } else {
                ListItem() {
                  TriadAppShelf({
                    title: QmartI18n.t('worth_trying', this.locale),
                    apps: this.appsHome.worth_trying,
                    showRank: false,
                    installedTick: this.installedTick,
                    onOpenApp: (slug: string) => this.openDetail(slug),
                    onMore: () => this.openSectionByKey('worth_trying', QmartI18n.t('worth_trying', this.locale), false)
                  })
                }

                ListItem() {
                  TriadAppShelf({
                    title: QmartI18n.t('fresh_apps', this.locale),
                    apps: this.appsHome.fresh_apps,
                    showRank: false,
                    installedTick: this.installedTick,
                    onOpenApp: (slug: string) => this.openDetail(slug),
                    onMore: () => this.openSectionByKey('fresh_apps', QmartI18n.t('fresh_apps', this.locale), false)
                  })
                }

                ListItem() {
                  TriadAppShelf({
                    title: QmartI18n.t('popular_apps', this.locale),
                    apps: this.appsHome.popular_apps,
                    showRank: true,
                    installedTick: this.installedTick,
                    onOpenApp: (slug: string) => this.openDetail(slug),
                    onMore: () => this.openSectionByKey('popular_apps', QmartI18n.t('popular_apps', this.locale), true)
                  })
                }
              }

              if (this.appsHome.categories && this.appsHome.categories.length > 0) {
                ListItem() {
                  StoreCategoriesSection({
                    title: QmartI18n.t('categories', this.locale),
                    categories: this.appsHome.categories,
                    onOpenCategory: (cat: string) => this.openCategory(cat),
                    onMore: () => this.openSectionByKey('categories', QmartI18n.t('categories', this.locale), false)
                  })
                }
              }
            }
          }
        }
        .width('100%')
        .height('100%')
        .cachedCount(1)
        .scrollBar(BarState.Off)
        .edgeEffect(EdgeEffect.Spring)
        .contentStartOffset(this.statusBarInset + 64)
        .contentEndOffset(this.floatingTabBottomMargin() + this.tabHeight + 32)
      }
    }
    .width('100%')
    .height('100%')
    .onRefreshing(async () => {
      await this.loadApps(true);
      this.refreshingApps = false;
    })
  }

  @Builder
  private DevInlineAlert() {
    if (this.devMessage.length > 0) {
      Row({ space: 10 }) {
        SymbolGlyph(this.devMessageError ? $r('sys.symbol.exclamationmark_circle') : $r('sys.symbol.checkmark_circle_fill'))
          .fontSize(16)
          .fontColor([this.devMessageError ? '#D93025' : '#0F9D58'])
        Text(this.devMessage)
          .fontSize(13)
          .lineHeight(19)
          .fontColor(this.devMessageError ? '#D93025' : (this.darkMode ? '#D1FAE5' : '#065F46'))
          .layoutWeight(1)
      }
      .width('100%')
      .padding({ left: 14, right: 14, top: 12, bottom: 12 })
      .backgroundColor(
        this.devMessageError
          ? (this.darkMode ? '#331A1A' : '#FEF2F2')
          : (this.darkMode ? '#142B1E' : '#ECFDF3')
      )
      .borderRadius(14)
    }
  }

  @Builder
  private DevGuideStepRow(stepNumber: string, title: string, subtitle: string) {
    Row({ space: 12 }) {
      Column() {
        Text(stepNumber)
          .fontSize(12)
          .fontWeight(FontWeight.Bold)
          .fontColor(this.accentColor)
      }
      .width(24)
      .height(24)
      .borderRadius(12)
      .justifyContent(FlexAlign.Center)
      .alignItems(HorizontalAlign.Center)
      .backgroundColor(this.darkMode ? '#172554' : '#EAF2FF')

      Column({ space: 2 }) {
        Text(title)
          .fontSize(14)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
        Text(subtitle)
          .fontSize(12)
          .lineHeight(17)
          .fontColor(this.darkMode ? '#9CA3AF' : '#64748B')
      }
      .layoutWeight(1)
      .alignItems(HorizontalAlign.Start)
    }
    .width('100%')
    .alignItems(VerticalAlign.Top)
  }

  @Builder
  private DevThreeStepGuideCard() {
    Column({ space: 14 }) {
      Text(I18n.t('上架流程 · 3 步完成'))
        .fontSize(15)
        .fontWeight(FontWeight.Bold)
        .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
        .width('100%')

      this.DevGuideStepRow('1', I18n.t('绑定开源仓库'), I18n.t('输入 GitHub 仓库与官方商店链接，自动提取应用基础信息'))
      this.DevGuideStepRow('2', I18n.t('核对资料与渠道'), I18n.t('核对解析结果，补充应用市场 / AppTest 链接与三端媒体'))
      this.DevGuideStepRow('3', I18n.t('提交管理员审核'), I18n.t('确认清单无误后提交审核，通过后按区域展示官方渠道'))
    }
    .width('100%')
    .padding(18)
    .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
    .borderRadius(22)
    .alignItems(HorizontalAlign.Start)
  }

  @Builder
  private DevChecklistRow(ok: boolean, label: string, value: string) {
    Row({ space: 12 }) {
      SymbolGlyph(ok ? $r('sys.symbol.checkmark_circle_fill') : $r('sys.symbol.info_circle'))
        .fontSize(18)
        .fontColor([ok ? '#0F9D58' : (this.darkMode ? '#6B7280' : '#94A3B8')])
      Column({ space: 2 }) {
        Text(label)
          .fontSize(12)
          .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
        Text(value)
          .fontSize(14)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
          .maxLines(2)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
      }
      .layoutWeight(1)
      .alignItems(HorizontalAlign.Start)
    }
    .width('100%')
    .padding({ top: 8, bottom: 8 })
    .alignItems(VerticalAlign.Top)
  }

  @Builder
  private DevWizardStepChip(stepNum: number, label: string) {
    Row({ space: 4 }) {
      if (this.wizardStep > stepNum && (stepNum === 1 || this.wizardApp !== undefined)) {
        SymbolGlyph($r('sys.symbol.checkmark'))
          .fontSize(11)
          .fontColor(['#0F9D58'])
      }
      Text(label)
        .fontSize(12)
        .fontWeight(this.wizardStep === stepNum ? FontWeight.Bold : FontWeight.Medium)
        .fontColor(
          this.wizardStep === stepNum
            ? Color.White
            : (this.wizardStep > stepNum
              ? '#0F9D58'
              : (this.darkMode ? '#9CA3AF' : '#64748B'))
        )
        .maxLines(1)
        .textOverflow({ overflow: TextOverflow.Ellipsis })
    }
    .layoutWeight(1)
    .height(34)
    .padding({ left: 8, right: 8 })
    .justifyContent(FlexAlign.Center)
    .backgroundColor(
      this.wizardStep === stepNum
        ? this.accentColor
        : (this.wizardStep > stepNum
          ? (this.darkMode ? '#142B1E' : '#ECFDF3')
          : (this.darkMode ? '#26272C' : '#F3F5F8'))
    )
    .borderRadius(17)
    .opacity((stepNum > 1 && this.wizardApp === undefined) ? 0.45 : 1)
    .onClick(() => {
      if (stepNum === 1 || this.wizardApp !== undefined) {
        this.wizardStep = stepNum;
        this.devMessage = '';
      }
    })
  }

  @Builder
  private DeveloperAuthView() {
    Column({ space: 14 }) {
      // Compact Developer Brand Card
      Row({ space: 12 }) {
        Column() {
          SymbolGlyph($r('sys.symbol.square_stack_3d_fill'))
            .fontSize(24)
            .fontColor([Color.White])
        }
        .width(46)
        .height(46)
        .borderRadius(14)
        .justifyContent(FlexAlign.Center)
        .alignItems(HorizontalAlign.Center)
        .linearGradient({
          angle: 135,
          colors: [[this.accentColor, 0.0], ['#3B82F6', 1.0]]
        })

        Column({ space: 3 }) {
          Text(I18n.t('开发者工作台'))
            .fontSize(18)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
          Text(I18n.t('开源项目收录 · AppGallery / AppTest 区域分发导流'))
            .fontSize(12)
            .fontColor(this.darkMode ? '#9CA3AF' : '#64748B')
        }
        .layoutWeight(1)
        .alignItems(HorizontalAlign.Start)
      }
      .width('100%')
      .padding(18)
      .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
      .borderRadius(22)

      // Unified Auth Card
      Column({ space: 14 }) {
        QmartGlassButton({
          label: QmartI18n.t('google_signin', this.locale),
          symbol: $r('sys.symbol.globe_badge_heart'),
          filled: false,
          fillWidth: true,
          buttonHeight: 46,
          fontSize: 15,
          busy: this.devBusy && this.googleTx !== undefined,
          enabledState: !this.devBusy,
          onTap: () => this.handleStartGoogleLogin()
        })

        if (this.googleTx !== undefined) {
          Row({ space: 10 }) {
            LoadingProgress().width(18).height(18).color(this.accentColor)
            Text(QmartI18n.t('auth_google_waiting', this.locale))
              .fontSize(12.5)
              .fontColor(this.darkMode ? '#CBD5E1' : '#334155')
              .layoutWeight(1)
            Text(QmartI18n.t('refresh', this.locale))
              .fontSize(12.5)
              .fontWeight(FontWeight.Medium)
              .fontColor(this.accentColor)
              .onClick(() => {
                this.pollGoogleLoginOnce(true);
              })
            Text(QmartI18n.t('auth_google_reopen', this.locale))
              .fontSize(12.5)
              .fontWeight(FontWeight.Medium)
              .fontColor(this.accentColor)
              .onClick(() => {
                if (this.googleTx && OpenCoreStoreActions.isAllowedExternalUrl(this.googleTx.authorization_url)) {
                  this.abilityContext().startAbility({
                    action: 'ohos.want.action.viewData',
                    entities: ['entity.system.browsable'],
                    uri: this.googleTx.authorization_url
                  }).catch(() => {});
                }
              })
            Text(QmartI18n.t('cancel', this.locale))
              .fontSize(12.5)
              .fontColor('#D93025')
              .onClick(() => this.stopGooglePolling())
          }
          .width('100%')
          .padding({ left: 12, right: 12, top: 10, bottom: 10 })
          .backgroundColor(this.darkMode ? '#26272C' : '#F3F6FB')
          .borderRadius(14)
        }

        Row({ space: 10 }) {
          Divider().strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#E5E7EB').layoutWeight(1)
          Text(I18n.t('或使用邮箱账号'))
            .fontSize(11.5)
            .fontColor(this.darkMode ? '#8E8E93' : '#94A3B8')
          Divider().strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#E5E7EB').layoutWeight(1)
        }
        .width('100%')

        // Ergonomic Segmented Switcher
        Row({ space: 4 }) {
          Column() {
            Text(QmartI18n.t('email_signin', this.locale))
              .fontSize(13.5)
              .fontWeight(this.devAuthMode === 'login' ? FontWeight.Bold : FontWeight.Medium)
              .fontColor(
                this.devAuthMode === 'login'
                  ? (this.darkMode ? '#F5F7FA' : '#18181B')
                  : (this.darkMode ? '#9CA3AF' : '#64748B')
              )
          }
          .layoutWeight(1)
          .height(36)
          .justifyContent(FlexAlign.Center)
          .backgroundColor(this.devAuthMode === 'login' ? (this.darkMode ? '#3A3A3C' : Color.White) : Color.Transparent)
          .borderRadius(12)
          .onClick(() => {
            this.devAuthMode = 'login';
            this.devMessage = '';
          })

          Column() {
            Text(QmartI18n.t('create_account', this.locale))
              .fontSize(13.5)
              .fontWeight(this.devAuthMode === 'register' ? FontWeight.Bold : FontWeight.Medium)
              .fontColor(
                this.devAuthMode === 'register'
                  ? (this.darkMode ? '#F5F7FA' : '#18181B')
                  : (this.darkMode ? '#9CA3AF' : '#64748B')
              )
          }
          .layoutWeight(1)
          .height(36)
          .justifyContent(FlexAlign.Center)
          .backgroundColor(this.devAuthMode === 'register' ? (this.darkMode ? '#3A3A3C' : Color.White) : Color.Transparent)
          .borderRadius(12)
          .onClick(() => {
            this.devAuthMode = 'register';
            this.devMessage = '';
          })
        }
        .width('100%')
        .padding(4)
        .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
        .borderRadius(16)

        // Labeled Inputs
        Column({ space: 6 }) {
          Text(this.devAuthMode === 'register' ? I18n.t('邮箱地址') : I18n.t('账号 / 邮箱'))
            .fontSize(12.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.darkMode ? '#D1D5DB' : '#374151')
          TextInput({
            text: this.devEmail,
            placeholder: this.devAuthMode === 'register'
              ? QmartI18n.t('auth_email_placeholder', this.locale)
              : QmartI18n.t('auth_account_placeholder', this.locale)
          })
            .height(46)
            .fontSize(14)
            .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
            .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
            .borderRadius(14)
            .padding({ left: 14, right: 14 })
            .onChange((val: string) => {
              this.devEmail = val;
            })
        }
        .width('100%')
        .alignItems(HorizontalAlign.Start)

        if (this.devAuthMode === 'register') {
          Column({ space: 6 }) {
            Text(I18n.t('用户名'))
              .fontSize(12.5)
              .fontWeight(FontWeight.Medium)
              .fontColor(this.darkMode ? '#D1D5DB' : '#374151')
            TextInput({ text: this.devUsername, placeholder: QmartI18n.t('auth_username_placeholder', this.locale) })
              .height(46)
              .fontSize(14)
              .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
              .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
              .borderRadius(14)
              .padding({ left: 14, right: 14 })
              .onChange((val: string) => {
                this.devUsername = val;
              })
          }
          .width('100%')
          .alignItems(HorizontalAlign.Start)

          Column({ space: 6 }) {
            Text(I18n.t('开发者展示名'))
              .fontSize(12.5)
              .fontWeight(FontWeight.Medium)
              .fontColor(this.darkMode ? '#D1D5DB' : '#374151')
            TextInput({ text: this.devRegDisplayName, placeholder: QmartI18n.t('auth_display_name_placeholder', this.locale) })
              .height(46)
              .fontSize(14)
              .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
              .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
              .borderRadius(14)
              .padding({ left: 14, right: 14 })
              .onChange((val: string) => {
                this.devRegDisplayName = val;
              })
          }
          .width('100%')
          .alignItems(HorizontalAlign.Start)

          Column({ space: 6 }) {
            Text(I18n.t('GitHub 用户名（可选）'))
              .fontSize(12.5)
              .fontWeight(FontWeight.Medium)
              .fontColor(this.darkMode ? '#D1D5DB' : '#374151')
            TextInput({ text: this.devGithubHandle, placeholder: QmartI18n.t('auth_github_placeholder', this.locale) })
              .height(46)
              .fontSize(14)
              .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
              .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
              .borderRadius(14)
              .padding({ left: 14, right: 14 })
              .onChange((val: string) => {
                this.devGithubHandle = val;
              })
          }
          .width('100%')
          .alignItems(HorizontalAlign.Start)
        }

        Column({ space: 6 }) {
          Text(I18n.t('密码'))
            .fontSize(12.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.darkMode ? '#D1D5DB' : '#374151')
          TextInput({ text: this.devPassword, placeholder: QmartI18n.t('auth_password_placeholder', this.locale) })
            .type(InputType.Password)
            .height(46)
            .fontSize(14)
            .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
            .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
            .borderRadius(14)
            .padding({ left: 14, right: 14 })
            .onChange((val: string) => {
              this.devPassword = val;
            })
        }
        .width('100%')
        .alignItems(HorizontalAlign.Start)

        this.DevInlineAlert()

        QmartGlassButton({
          label: this.devBusy
            ? QmartI18n.t('processing', this.locale)
            : (this.devAuthMode === 'register'
              ? QmartI18n.t('create_account', this.locale)
              : QmartI18n.t('email_signin', this.locale)),
          filled: true,
          fillWidth: true,
          buttonHeight: 46,
          fontSize: 15,
          busy: this.devBusy && this.googleTx === undefined,
          enabledState: !this.devBusy,
          onTap: () => this.handleEmailAuth()
        })
      }
      .width('100%')
      .padding(18)
      .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
      .borderRadius(22)

      // Concise 3-step overview below Auth card
      this.DevThreeStepGuideCard()
    }
    .width('100%')
  }

  @Builder
  private DeveloperWorkspaceView() {
    Column({ space: 14 }) {
      // 1. Account Header + Primary "+ Publish New App" CTA (No inline add-app form!)
      Column({ space: 16 }) {
        Row({ space: 12 }) {
          Column() {
            Text(this.devDisplayName.length > 0 ? this.devDisplayName.substring(0, 1).toUpperCase() : 'D')
              .fontSize(18)
              .fontWeight(FontWeight.Bold)
              .fontColor(Color.White)
          }
          .width(44)
          .height(44)
          .borderRadius(22)
          .justifyContent(FlexAlign.Center)
          .alignItems(HorizontalAlign.Center)
          .linearGradient({
            angle: 135,
            colors: [[this.accentColor, 0.0], ['#3B82F6', 1.0]]
          })

          Column({ space: 2 }) {
            Row({ space: 6 }) {
              Text(this.devDisplayName)
                .fontSize(16.5)
                .fontWeight(FontWeight.Bold)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                .maxLines(1)
                .textOverflow({ overflow: TextOverflow.Ellipsis })
                .flexShrink(1)
                .constraintSize({ minWidth: 0 })
              Text(this.devRoleLabel())
                .fontSize(10.5)
                .fontWeight(FontWeight.Medium)
                .fontColor(this.isDevStaff() ? '#0F9D58' : this.accentColor)
                .padding({ left: 7, right: 7, top: 2, bottom: 2 })
                .backgroundColor(
                  this.isDevStaff()
                    ? (this.darkMode ? '#0F2E1E' : '#ECFDF5')
                    : (this.darkMode ? '#172554' : '#EAF2FF')
                )
                .borderRadius(8)
                .flexShrink(0)
            }
            .width('100%')
            .alignItems(VerticalAlign.Center)
            Text(this.devUserEmail || 'Qmart Developer')
              .fontSize(12)
              .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
              .width('100%')
              .maxLines(1)
              .textOverflow({ overflow: TextOverflow.Ellipsis })
          }
          .layoutWeight(1)
          .constraintSize({ minWidth: 0 })
          .alignItems(HorizontalAlign.Start)

          Row() {
            QmartGlassButton({
              label: QmartI18n.t('sign_out', this.locale),
              buttonHeight: 32,
              fontSize: 12.5,
              onTap: () => {
                this.stopGooglePolling();
                QmartApi.clearDevSession(this.abilityContext());
                this.devSessionGen += 1;
                this.wizardOpGen += 1;
                this.devLoggedIn = false;
                this.devDisplayName = '';
                this.devUserEmail = '';
                this.devUserRole = 'developer';
                this.devWorkspaceTab = 'queues';
                this.lastDevAppsFetchAt = 0;
                this.devAppsReqSeq += 1;
                this.resetDevWorkspaceState();
              }
            })
          }
          .flexShrink(0)
        }
        .width('100%')

        QmartGlassButton({
          label: I18n.t('上架新应用'),
          symbol: $r('sys.symbol.plus'),
          filled: true,
          fillWidth: true,
          buttonHeight: 46,
          fontSize: 15,
          onTap: () => this.openNewAppWizard()
        })
      }
      .width('100%')
      .padding(18)
      .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
      .borderRadius(22)

      // 1.5 Volunteer / Admin Mode Switcher (Pending Queues vs My Apps)
      if (this.isDevStaff()) {
        Row({ space: 8 }) {
          Row() {
            Text(I18n.t('待审核队列'))
              .fontSize(13.5)
              .fontWeight(this.devWorkspaceTab === 'queues' ? FontWeight.Bold : FontWeight.Medium)
              .fontColor(this.devWorkspaceTab === 'queues' ? Color.White : (this.darkMode ? '#CBD5E1' : '#334155'))
          }
          .layoutWeight(1)
          .height(38)
          .justifyContent(FlexAlign.Center)
          .borderRadius(14)
          .backgroundColor(this.devWorkspaceTab === 'queues' ? this.accentColor : Color.Transparent)
          .onClick(() => {
            this.devWorkspaceTab = 'queues';
          })

          Row() {
            Text(I18n.t('我的应用'))
              .fontSize(13.5)
              .fontWeight(this.devWorkspaceTab === 'apps' ? FontWeight.Bold : FontWeight.Medium)
              .fontColor(this.devWorkspaceTab === 'apps' ? Color.White : (this.darkMode ? '#CBD5E1' : '#334155'))
          }
          .layoutWeight(1)
          .height(38)
          .justifyContent(FlexAlign.Center)
          .borderRadius(14)
          .backgroundColor(this.devWorkspaceTab === 'apps' ? this.accentColor : Color.Transparent)
          .onClick(() => {
            this.devWorkspaceTab = 'apps';
            this.loadMySubmittedApps();
          })
        }
        .width('100%')
        .padding(5)
        .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
        .borderRadius(18)
      }

      this.DevInlineAlert()

      if (this.wizardLoadingApp) {
        Row({ space: 10 }) {
          LoadingProgress().width(18).height(18).color(this.accentColor)
          Text(QmartI18n.t('loading', this.locale))
            .fontSize(13)
            .fontColor(this.darkMode ? '#CBD5E1' : '#475569')
        }
        .width('100%')
        .padding({ left: 14, right: 14, top: 10, bottom: 10 })
        .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
        .borderRadius(14)
      }

      if (this.isDevStaff() && this.devWorkspaceTab === 'queues') {
        StaffReviewHub({
          refreshTrigger: this.staffReviewRefreshTick,
          onOpenAppDetail: (slug: string) => this.openDetail(slug),
          onOpenWizardForApp: (appId: number) => this.openExistingAppWizard(appId)
        })
      } else {
      // 2. 4-Metric Developer Overview Strip (aligned with Web Store /developer KPIs)
      Row() {
        Column({ space: 4 }) {
          Text(String(this.mySubmittedApps.length))
            .fontSize(20)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
          Text(I18n.t('应用总数'))
            .fontSize(11.5)
            .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
        }
        .layoutWeight(1)
        .alignItems(HorizontalAlign.Center)

        Divider().vertical(true).height(28).strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#E5E7EB')

        Column({ space: 4 }) {
          Text(String(this.devPublishedCount()))
            .fontSize(20)
            .fontWeight(FontWeight.Bold)
            .fontColor('#0F9D58')
          Text(I18n.t('已发布'))
            .fontSize(11.5)
            .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
        }
        .layoutWeight(1)
        .alignItems(HorizontalAlign.Center)

        Divider().vertical(true).height(28).strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#E5E7EB')

        Column({ space: 4 }) {
          Text(String(this.devPendingCount()))
            .fontSize(20)
            .fontWeight(FontWeight.Bold)
            .fontColor('#D97706')
          Text(I18n.t('审核中'))
            .fontSize(11.5)
            .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
        }
        .layoutWeight(1)
        .alignItems(HorizontalAlign.Center)

        Divider().vertical(true).height(28).strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#E5E7EB')

        Column({ space: 4 }) {
          Text(this.formatCompactCount(this.devTotalDownloads()))
            .fontSize(20)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.accentColor)
          Text(I18n.t('累计下载'))
            .fontSize(11.5)
            .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
        }
        .layoutWeight(1)
        .alignItems(HorizontalAlign.Center)
      }
      .width('100%')
      .padding({ top: 16, bottom: 16, left: 6, right: 6 })
      .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
      .borderRadius(20)

      // 3. Concise 3-Step Publishing Guide (Read-only guide; wizard opens ONLY when clicking "+ Publish New App")
      this.DevThreeStepGuideCard()

      // 4. My Apps Management List
      Column({ space: 0 }) {
        Row({ space: 8 }) {
          Text(QmartI18n.tf('upload_my_apps', { 'count': String(this.mySubmittedApps.length) }, this.locale))
            .fontSize(16)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
            .layoutWeight(1)

          if (this.wizardLoadingApp) {
            LoadingProgress().width(18).height(18).color(this.accentColor)
          }
        }
        .width('100%')
        .padding({ left: 16, right: 16, top: 16, bottom: 10 })

        if (this.mySubmittedApps.length === 0) {
          Column({ space: 10 }) {
            SymbolGlyph($r('sys.symbol.square_stack_3d_fill'))
              .fontSize(28)
              .fontColor([this.darkMode ? '#4B5563' : '#CBD5E1'])
            Text(I18n.t('暂无已提交应用'))
              .fontSize(14.5)
              .fontWeight(FontWeight.Medium)
              .fontColor(this.darkMode ? '#D1D5DB' : '#334155')
            Text(I18n.t('点击上方「上架新应用」，3 步完成鸿蒙应用上架'))
              .fontSize(12.5)
              .textAlign(TextAlign.Center)
              .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
          }
          .width('100%')
          .padding({ left: 20, right: 20, top: 18, bottom: 24 })
          .alignItems(HorizontalAlign.Center)
        } else {
          ForEach(this.mySubmittedApps, (item: QmartAppSummary, idx: number) => {
            Column() {
              Row({ space: 12 }) {
                QmartAppIcon({
                  iconUrl: item.icon_url ?? '',
                  fallbackText: item.name,
                  iconSize: 46,
                  iconRadius: 12
                })
                Column({ space: 3 }) {
                  Text(item.name)
                    .fontSize(15)
                    .fontWeight(FontWeight.Medium)
                    .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                    .maxLines(1)
                    .textOverflow({ overflow: TextOverflow.Ellipsis })
                  Text(
                    (item.latest_version ? `v${item.latest_version} · ` : '') + item.bundle_name
                  )
                    .fontSize(11.5)
                    .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
                    .maxLines(1)
                    .textOverflow({ overflow: TextOverflow.Ellipsis })
                }
                .layoutWeight(1)
                .alignItems(HorizontalAlign.Start)

                Text(this.devStatusLabel(item.status))
                  .fontSize(11)
                  .fontWeight(FontWeight.Medium)
                  .fontColor(this.devStatusTextColor(item.status))
                  .padding({ left: 8, right: 8, top: 4, bottom: 4 })
                  .backgroundColor(this.devStatusBgColor(item.status))
                  .borderRadius(10)

                SymbolGlyph($r('sys.symbol.chevron_right'))
                  .fontSize(15)
                  .fontColor([this.darkMode ? '#6B7280' : '#B0B7C3'])
              }
              .width('100%')
              .padding({ left: 16, right: 16, top: 12, bottom: 12 })
              .onClick(() => {
                this.openExistingAppWizard(item.id);
              })

              if (idx < this.mySubmittedApps.length - 1) {
                Divider().strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#F0F2F5').margin({ left: 74 })
              }
            }
          }, (item: QmartAppSummary) => `my-sub-${item.id}-${item.status}-${item.latest_version ?? ''}`)
        }
      }
      .width('100%')
      .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
      .borderRadius(20)

      // 5. Compact Web Developer Console Entry
      Row({ space: 12 }) {
        SymbolGlyph($r('sys.symbol.globe_badge_heart'))
          .fontSize(20)
          .fontColor([this.accentColor])
        Column({ space: 2 }) {
          Text(I18n.t('Web 开发者控制台'))
            .fontSize(14.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
          Text(I18n.t('三端截图上传、Markdown 介绍与高级管理'))
            .fontSize(12)
            .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
        }
        .layoutWeight(1)
        .alignItems(HorizontalAlign.Start)

        SymbolGlyph($r('sys.symbol.arrow_up_right'))
          .fontSize(15)
          .fontColor([this.darkMode ? '#8E8E93' : '#94A3B8'])
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 14, bottom: 14 })
      .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
      .borderRadius(20)
      .onClick(() => this.openWebDeveloperConsole())
      }
    }
    .width('100%')
  }

  @Builder
  private DeveloperWizardView() {
    Column({ space: 14 }) {
      // 1. Interactive 3-Step Progress Stepper (aligned 1:1 with Web Store AppListingWizard)
      Row({ space: 8 }) {
        this.DevWizardStepChip(1, I18n.t('1. 来源解析'))
        this.DevWizardStepChip(2, I18n.t('2. 资料渠道'))
        this.DevWizardStepChip(3, I18n.t('3. 提交审核'))
      }
      .width('100%')
      .padding(8)
      .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
      .borderRadius(22)

      this.DevInlineAlert()

      if (this.wizardStep === 1) {
        // STEP 1: Submit GitHub Repo + Official Huawei AppGallery / AppTest Store Links
        Column({ space: 14 }) {
          Column({ space: 4 }) {
            Text(I18n.t('绑定开源仓库'))
              .fontSize(17)
              .fontWeight(FontWeight.Bold)
              .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
            Text(I18n.t('输入 GitHub 仓库与官方商店链接，自动提取应用基础信息'))
              .fontSize(12.5)
              .lineHeight(18)
              .fontColor(this.darkMode ? '#9CA3AF' : '#64748B')
          }
          .width('100%')
          .alignItems(HorizontalAlign.Start)

          // Required: GitHub Repo
          Column({ space: 6 }) {
            Text(I18n.t('GitHub 仓库地址 *'))
              .fontSize(12.5)
              .fontWeight(FontWeight.Medium)
              .fontColor(this.darkMode ? '#D1D5DB' : '#374151')
            TextInput({ text: this.importRepo, placeholder: QmartI18n.t('upload_repo_placeholder', this.locale) })
              .height(46)
              .fontSize(14)
              .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
              .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
              .borderRadius(14)
              .padding({ left: 14, right: 14 })
              .onChange((val: string) => {
                this.importRepo = val;
              })
          }
          .width('100%')
          .alignItems(HorizontalAlign.Start)

          // Category selector
          Column({ space: 8 }) {
            Text(I18n.t('应用分类'))
              .fontSize(12.5)
              .fontWeight(FontWeight.Medium)
              .fontColor(this.darkMode ? '#D1D5DB' : '#374151')
            Scroll() {
              Row({ space: 8 }) {
                ForEach(DEFAULT_CATEGORIES.slice(1), (cat: string) => {
                  Text(QmartI18n.tCategory(cat, this.locale))
                    .fontSize(12.5)
                    .fontWeight(this.importCategory === cat ? FontWeight.Medium : FontWeight.Normal)
                    .fontColor(this.importCategory === cat ? Color.White : (this.darkMode ? '#D1D5DB' : '#374151'))
                    .padding({ left: 12, right: 12, top: 8, bottom: 8 })
                    .backgroundColor(this.importCategory === cat ? this.accentColor : (this.darkMode ? '#26272C' : '#F2F4F7'))
                    .borderRadius(14)
                    .onClick(() => {
                      this.importCategory = cat;
                    })
                }, (cat: string) => `wiz-cat-${cat}`)
              }
            }
            .align(Alignment.TopStart)
            .scrollable(ScrollDirection.Horizontal)
            .scrollBar(BarState.Off)
            .width('100%')
          }
          .width('100%')
          .alignItems(HorizontalAlign.Start)

          // Collapsible Advanced Options (keeps Step 1 clean and uncluttered)
          Column({ space: 12 }) {
            Row({ space: 8 }) {
              Text(I18n.t('高级选项（Tag 前缀 / 预览版 / 商店链接）'))
                .fontSize(13)
                .fontWeight(FontWeight.Medium)
                .fontColor(this.darkMode ? '#CBD5E1' : '#475569')
                .layoutWeight(1)
              SymbolGlyph(this.showAdvancedImportOptions ? $r('sys.symbol.chevron_down') : $r('sys.symbol.chevron_right'))
                .fontSize(14)
                .fontColor([this.darkMode ? '#8E8E93' : '#94A3B8'])
            }
            .width('100%')
            .padding({ top: 6, bottom: 6 })
            .onClick(() => {
              this.showAdvancedImportOptions = !this.showAdvancedImportOptions;
            })

            if (this.showAdvancedImportOptions) {
              Column({ space: 12 }) {
                Column({ space: 6 }) {
                  Text(I18n.t('Release Tag 前缀（可选）'))
                    .fontSize(12)
                    .fontColor(this.darkMode ? '#9CA3AF' : '#64748B')
                  TextInput({ text: this.importPrefix, placeholder: QmartI18n.t('upload_tag_prefix_placeholder', this.locale) })
                    .height(44)
                    .fontSize(13.5)
                    .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                    .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
                    .borderRadius(12)
                    .padding({ left: 14, right: 14 })
                    .onChange((val: string) => {
                      this.importPrefix = val;
                    })
                }
                .width('100%')
                .alignItems(HorizontalAlign.Start)

                Row({ space: 10 }) {
                  Text(I18n.t('包含 Pre-release 预览版'))
                    .fontSize(13.5)
                    .fontColor(this.darkMode ? '#E5E7EB' : '#334155')
                    .layoutWeight(1)
                  Toggle({ type: ToggleType.Switch, isOn: this.importIncludePrerelease })
                    .selectedColor(this.accentColor)
                    .onChange((isOn: boolean) => {
                      this.importIncludePrerelease = isOn;
                    })
                }
                .width('100%')

                Column({ space: 6 }) {
                  Text(I18n.t('华为应用市场链接（可选）'))
                    .fontSize(12)
                    .fontColor(this.darkMode ? '#9CA3AF' : '#64748B')
                  TextInput({ text: this.importAppGalleryUrl, placeholder: QmartI18n.t('store_links_appgallery_placeholder', this.locale) })
                    .height(44)
                    .fontSize(13.5)
                    .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                    .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
                    .borderRadius(12)
                    .padding({ left: 14, right: 14 })
                    .onChange((val: string) => {
                      this.importAppGalleryUrl = val;
                    })
                  Flex({ wrap: FlexWrap.Wrap }) {
                    ForEach(this.regionChipOptions(this.importAppGalleryRegions), (regionTag: string) => {
                      Text(this.regionChipLabel(regionTag))
                        .fontSize(11.5)
                        .fontWeight(this.importAppGalleryRegions.indexOf(regionTag) >= 0 ? FontWeight.Medium : FontWeight.Normal)
                        .fontColor(
                          this.importAppGalleryRegions.indexOf(regionTag) >= 0
                            ? Color.White
                            : (this.darkMode ? '#CBD5E1' : '#334155')
                        )
                        .padding({ left: 10, right: 10, top: 5, bottom: 5 })
                        .margin({ right: 8, bottom: 6 })
                        .backgroundColor(
                          this.importAppGalleryRegions.indexOf(regionTag) >= 0
                            ? this.accentColor
                            : (this.darkMode ? '#2C2C2E' : '#EEF2F7')
                        )
                        .borderRadius(12)
                        .onClick(() => {
                          this.importAppGalleryRegions = this.toggleRegionSelection(this.importAppGalleryRegions, regionTag);
                        })
                    }, (regionTag: string) => `imp-ag-reg-${regionTag}`)
                  }
                  .width('100%')
                }
                .width('100%')
                .alignItems(HorizontalAlign.Start)

                Column({ space: 6 }) {
                  Text(I18n.t('AppTest 邀测链接（可选）'))
                    .fontSize(12)
                    .fontColor(this.darkMode ? '#9CA3AF' : '#64748B')
                  TextInput({ text: this.importAppTestUrl, placeholder: QmartI18n.t('store_links_apptest_placeholder', this.locale) })
                    .height(44)
                    .fontSize(13.5)
                    .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                    .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
                    .borderRadius(12)
                    .padding({ left: 14, right: 14 })
                    .onChange((val: string) => {
                      this.importAppTestUrl = val;
                    })
                  Flex({ wrap: FlexWrap.Wrap }) {
                    ForEach(this.regionChipOptions(this.importAppTestRegions), (regionTag: string) => {
                      Text(this.regionChipLabel(regionTag))
                        .fontSize(11.5)
                        .fontWeight(this.importAppTestRegions.indexOf(regionTag) >= 0 ? FontWeight.Medium : FontWeight.Normal)
                        .fontColor(
                          this.importAppTestRegions.indexOf(regionTag) >= 0
                            ? Color.White
                            : (this.darkMode ? '#CBD5E1' : '#334155')
                        )
                        .padding({ left: 10, right: 10, top: 5, bottom: 5 })
                        .margin({ right: 8, bottom: 6 })
                        .backgroundColor(
                          this.importAppTestRegions.indexOf(regionTag) >= 0
                            ? this.accentColor
                            : (this.darkMode ? '#2C2C2E' : '#EEF2F7')
                        )
                        .borderRadius(12)
                        .onClick(() => {
                          this.importAppTestRegions = this.toggleRegionSelection(this.importAppTestRegions, regionTag);
                        })
                    }, (regionTag: string) => `imp-at-reg-${regionTag}`)
                  }
                  .width('100%')
                }
                .width('100%')
                .alignItems(HorizontalAlign.Start)
              }
              .width('100%')
            }
          }
          .width('100%')
          .padding({ left: 14, right: 14, top: 8, bottom: 8 })
          .backgroundColor(this.darkMode ? '#222328' : '#F8FAFC')
          .borderRadius(16)

          if (this.isDevStaff()) {
            Row({ space: 10 }) {
              Column({ space: 2 }) {
                Text(I18n.t('标记为社区收录应用'))
                  .fontSize(13.5)
                  .fontWeight(FontWeight.Medium)
                  .fontColor(this.darkMode ? '#E5E7EB' : '#18181B')
                Text(I18n.t('允许原作者日后认领归属，不占用个人开发者名额'))
                  .fontSize(11.5)
                  .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
              }
              .layoutWeight(1)
              .alignItems(HorizontalAlign.Start)

              Toggle({ type: ToggleType.Switch, isOn: this.wizardCuratedMode })
                .selectedColor(this.accentColor)
                .onChange((isOn: boolean) => {
                  this.wizardCuratedMode = isOn;
                })
            }
            .width('100%')
            .padding({ left: 14, right: 14, top: 10, bottom: 10 })
            .backgroundColor(this.darkMode ? '#222328' : '#F0F6FF')
            .borderRadius(14)
          }

          QmartGlassButton({
            label: this.wizardImporting ? QmartI18n.t('upload_fetching', this.locale) : I18n.t('抓取 Release 并自动解析'),
            filled: true,
            fillWidth: true,
            buttonHeight: 46,
            fontSize: 15,
            busy: this.wizardImporting,
            enabledState: !this.wizardImporting && this.importRepo.trim().length > 0,
            onTap: () => this.handleWizardImportGitHub()
          })

          Row({ space: 8 }) {
            SymbolGlyph($r('sys.symbol.info_circle'))
              .fontSize(15)
              .fontColor([this.accentColor])
            Text(I18n.t('Qmart Open Core 仅收录开源项目元数据并引导跳转华为应用市场（AppGallery）或邀测（AppTest）官方渠道，不托管本地安装包。请在上方输入 GitHub 仓库与官方商店链接；若应用已被收录，可前往详情页认领。'))
              .fontSize(11.5)
              .lineHeight(17)
              .fontColor(this.darkMode ? '#9CA3AF' : '#64748B')
              .layoutWeight(1)
          }
          .width('100%')
          .alignItems(VerticalAlign.Top)
          .padding(12)
          .backgroundColor(this.darkMode ? '#222328' : '#F8FAFC')
          .borderRadius(14)
        }
        .width('100%')
        .padding(18)
        .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
        .borderRadius(22)
      } else if (this.wizardStep === 2 && this.wizardApp !== undefined) {
        // STEP 2: Review Parsed Metadata, Sync GitHub, Edit Store Links & Media Summary
        Column({ space: 14 }) {
          // 2A. Parsed App Identity & Release Summary Card
          Column({ space: 14 }) {
            Row({ space: 12 }) {
              QmartAppIcon({
                iconUrl: this.wizardApp.icon_url ?? '',
                fallbackText: this.wizardApp.name,
                iconSize: 54,
                iconRadius: 14
              })
              Column({ space: 4 }) {
                Row({ space: 8 }) {
                  Text(this.wizardApp.name)
                    .fontSize(17)
                    .fontWeight(FontWeight.Bold)
                    .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                    .maxLines(1)
                    .textOverflow({ overflow: TextOverflow.Ellipsis })
                    .layoutWeight(1)

                  Text(this.devStatusLabel(this.wizardApp.status))
                    .fontSize(11)
                    .fontWeight(FontWeight.Medium)
                    .fontColor(this.devStatusTextColor(this.wizardApp.status))
                    .padding({ left: 8, right: 8, top: 3, bottom: 3 })
                    .backgroundColor(this.devStatusBgColor(this.wizardApp.status))
                    .borderRadius(10)
                }
                .width('100%')

                Text(this.wizardApp.bundle_name)
                  .fontSize(12)
                  .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
                  .maxLines(1)
                  .textOverflow({ overflow: TextOverflow.Ellipsis })
              }
              .layoutWeight(1)
              .alignItems(HorizontalAlign.Start)
            }
            .width('100%')

            // Parsed metadata chips
            Row({ space: 8 }) {
              Text(this.wizardApp.latest_version ? `v${this.wizardApp.latest_version}` : I18n.t('暂无'))
                .fontSize(12)
                .fontWeight(FontWeight.Medium)
                .fontColor(this.accentColor)
                .padding({ left: 10, right: 10, top: 5, bottom: 5 })
                .backgroundColor(this.darkMode ? '#172554' : '#EAF2FF')
                .borderRadius(10)

              if (this.wizardApp.min_api_version && this.wizardApp.min_api_version > 0) {
                Text(formatQmartMinApi(this.wizardApp.min_api_version))
                  .fontSize(12)
                  .fontColor(this.darkMode ? '#CBD5E1' : '#334155')
                  .padding({ left: 10, right: 10, top: 5, bottom: 5 })
                  .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
                  .borderRadius(10)
              }

              Text(`${this.wizardApp.releases.length} ${I18n.t('个版本')}`)
                .fontSize(12)
                .fontColor(this.darkMode ? '#CBD5E1' : '#334155')
                .padding({ left: 10, right: 10, top: 5, bottom: 5 })
                .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
                .borderRadius(10)

              Text(`${this.wizardApp.permissions.length} ${I18n.t('项权限')}`)
                .fontSize(12)
                .fontColor(this.darkMode ? '#CBD5E1' : '#334155')
                .padding({ left: 10, right: 10, top: 5, bottom: 5 })
                .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
                .borderRadius(10)
            }
            .width('100%')

            if (this.wizardApp.github_repo && this.wizardApp.github_repo.length > 0) {
              QmartGlassButton({
                label: this.wizardSyncing ? I18n.t('同步中…') : I18n.t('同步最新 Release'),
                symbol: $r('sys.symbol.arrow_clockwise'),
                filled: false,
                fillWidth: true,
                buttonHeight: 40,
                fontSize: 13.5,
                busy: this.wizardSyncing,
                enabledState: !this.wizardSyncing,
                onTap: () => this.handleWizardSyncGitHub()
              })
            }
          }
          .width('100%')
          .padding(18)
          .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
          .borderRadius(22)

          // 2B. Store Distribution Links (AppGallery + AppTest)
          Column({ space: 12 }) {
            Row({ space: 8 }) {
              SymbolGlyph($r('sys.symbol.link'))
                .fontSize(17)
                .fontColor([this.accentColor])
              Text(I18n.t('商店渠道链接'))
                .fontSize(15.5)
                .fontWeight(FontWeight.Bold)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
            }
            .width('100%')

            Column({ space: 6 }) {
              Text(I18n.t('华为应用市场链接（可选）'))
                .fontSize(12)
                .fontColor(this.darkMode ? '#9CA3AF' : '#64748B')
              TextInput({ text: this.wizardStoreAppGallery, placeholder: QmartI18n.t('store_links_appgallery_placeholder', this.locale) })
                .height(44)
                .fontSize(13.5)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
                .borderRadius(12)
                .padding({ left: 14, right: 14 })
                .onChange((val: string) => {
                  this.wizardStoreAppGallery = val;
                })
              Flex({ wrap: FlexWrap.Wrap }) {
                ForEach(this.regionChipOptions(this.wizardStoreAppGalleryRegions), (regionTag: string) => {
                  Text(this.regionChipLabel(regionTag))
                    .fontSize(11.5)
                    .fontWeight(this.wizardStoreAppGalleryRegions.indexOf(regionTag) >= 0 ? FontWeight.Medium : FontWeight.Normal)
                    .fontColor(
                      this.wizardStoreAppGalleryRegions.indexOf(regionTag) >= 0
                        ? Color.White
                        : (this.darkMode ? '#CBD5E1' : '#334155')
                    )
                    .padding({ left: 10, right: 10, top: 5, bottom: 5 })
                    .margin({ right: 8, bottom: 6 })
                    .backgroundColor(
                      this.wizardStoreAppGalleryRegions.indexOf(regionTag) >= 0
                        ? this.accentColor
                        : (this.darkMode ? '#2C2C2E' : '#EEF2F7')
                    )
                    .borderRadius(12)
                    .onClick(() => {
                      this.wizardStoreAppGalleryRegions = this.toggleRegionSelection(this.wizardStoreAppGalleryRegions, regionTag);
                    })
                }, (regionTag: string) => `wiz-ag-reg-${regionTag}`)
              }
              .width('100%')
            }
            .width('100%')
            .alignItems(HorizontalAlign.Start)

            Column({ space: 6 }) {
              Text(I18n.t('AppTest 邀测链接（可选）'))
                .fontSize(12)
                .fontColor(this.darkMode ? '#9CA3AF' : '#64748B')
              TextInput({ text: this.wizardStoreAppTest, placeholder: QmartI18n.t('store_links_apptest_placeholder', this.locale) })
                .height(44)
                .fontSize(13.5)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                .backgroundColor(this.darkMode ? '#26272C' : '#F2F4F7')
                .borderRadius(12)
                .padding({ left: 14, right: 14 })
                .onChange((val: string) => {
                  this.wizardStoreAppTest = val;
                })
              Flex({ wrap: FlexWrap.Wrap }) {
                ForEach(this.regionChipOptions(this.wizardStoreAppTestRegions), (regionTag: string) => {
                  Text(this.regionChipLabel(regionTag))
                    .fontSize(11.5)
                    .fontWeight(this.wizardStoreAppTestRegions.indexOf(regionTag) >= 0 ? FontWeight.Medium : FontWeight.Normal)
                    .fontColor(
                      this.wizardStoreAppTestRegions.indexOf(regionTag) >= 0
                        ? Color.White
                        : (this.darkMode ? '#CBD5E1' : '#334155')
                    )
                    .padding({ left: 10, right: 10, top: 5, bottom: 5 })
                    .margin({ right: 8, bottom: 6 })
                    .backgroundColor(
                      this.wizardStoreAppTestRegions.indexOf(regionTag) >= 0
                        ? this.accentColor
                        : (this.darkMode ? '#2C2C2E' : '#EEF2F7')
                    )
                    .borderRadius(12)
                    .onClick(() => {
                      this.wizardStoreAppTestRegions = this.toggleRegionSelection(this.wizardStoreAppTestRegions, regionTag);
                    })
                }, (regionTag: string) => `wiz-at-reg-${regionTag}`)
              }
              .width('100%')
            }
            .width('100%')
            .alignItems(HorizontalAlign.Start)

            QmartGlassButton({
              label: this.wizardSavingLinks ? I18n.t('保存中…') : I18n.t('保存渠道链接'),
              filled: false,
              fillWidth: true,
              buttonHeight: 40,
              fontSize: 13.5,
              customTint: this.accentColor,
              busy: this.wizardSavingLinks,
              enabledState: !this.wizardSavingLinks,
              onTap: () => this.handleWizardSaveStoreLinks()
            })
          }
          .width('100%')
          .padding(18)
          .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
          .borderRadius(22)

          // 2C. Native Multi-Device Screenshots, App Icon & Hero Cover Manager
          Column({ space: 12 }) {
            Text(I18n.t('三端截图、图标与顶部背景图'))
              .fontSize(15.5)
              .fontWeight(FontWeight.Bold)
              .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
              .width('100%')

            AppMediaManagerPanel({
              app: this.wizardApp,
              asStaff: this.isDevStaff(),
              allowIconAndHero: true,
              onAppUpdated: (updated: QmartAppDetail) => {
                if (this.devViewMode === 'wizard' && this.wizardApp && this.wizardApp.id === updated.id) {
                  this.wizardApp = updated;
                }
              }
            })
          }
          .width('100%')
          .padding(18)
          .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
          .borderRadius(22)

          // Step 2 Bottom Actions
          Row({ space: 10 }) {
            Row() {
              QmartGlassButton({
                label: I18n.t('上一步'),
                filled: false,
                fillWidth: true,
                buttonHeight: 46,
                fontSize: 14,
                onTap: () => {
                  this.wizardStep = 1;
                  this.devMessage = '';
                }
              })
            }.layoutWeight(1)

            Row() {
              QmartGlassButton({
                label: I18n.t('下一步：核验并提交'),
                filled: true,
                fillWidth: true,
                buttonHeight: 46,
                fontSize: 14.5,
                onTap: () => {
                  this.wizardStep = 3;
                  this.devMessage = '';
                }
              })
            }.layoutWeight(2)
          }
          .width('100%')
        }
        .width('100%')
      } else if (this.wizardStep === 3 && this.wizardApp !== undefined) {
        // STEP 3: Pre-Submission Checklist & Final Review Submission
        Column({ space: 14 }) {
          Column({ space: 4 }) {
            Text(I18n.t('上架前核验清单'))
              .fontSize(17)
              .fontWeight(FontWeight.Bold)
              .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
              .width('100%')
              .margin({ bottom: 6 })

            this.DevChecklistRow(
              this.wizardApp.name.length > 0 && this.wizardApp.bundle_name.length > 0,
              I18n.t('应用标识'),
              `${this.wizardApp.name} · ${this.wizardApp.bundle_name}`
            )
            Divider().strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#F0F2F5')
            this.DevChecklistRow(
              OpenCoreStoreActions.hasOfficialStoreChannel(this.wizardApp),
              I18n.t('官方商店渠道'),
              OpenCoreStoreActions.distributionChannelLabel(this.wizardApp, this.locale)
            )
            Divider().strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#F0F2F5')
            this.DevChecklistRow(
              true,
              I18n.t('分类与当前状态'),
              `${QmartI18n.tCategory(this.wizardApp.category, this.locale)} · ${this.devStatusLabel(this.wizardApp.status)}`
            )
            Divider().strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#F0F2F5')
            this.DevChecklistRow(
              (this.wizardScreenshotCount('phone') + this.wizardScreenshotCount('tablet') + this.wizardScreenshotCount('pc_2in1')) > 0,
              I18n.t('三端媒体截图'),
              `${I18n.t('手机')} ${this.wizardScreenshotCount('phone')} · ${I18n.t('平板')} ${this.wizardScreenshotCount('tablet')} · PC ${this.wizardScreenshotCount('pc_2in1')}`
            )
          }
          .width('100%')
          .padding(18)
          .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
          .borderRadius(22)

          if (this.wizardApp.status === 'published') {
            Column({ space: 12 }) {
              Row({ space: 10 }) {
                SymbolGlyph($r('sys.symbol.checkmark_circle_fill'))
                  .fontSize(20)
                  .fontColor(['#0F9D58'])
                Text(I18n.t('已正式上架，公开可见'))
                  .fontSize(14.5)
                  .fontWeight(FontWeight.Medium)
                  .fontColor('#0F9D58')
              }
              .width('100%')

              QmartGlassButton({
                label: I18n.t('查看应用商店详情页'),
                filled: true,
                fillWidth: true,
                buttonHeight: 46,
                fontSize: 15,
                onTap: () => {
                  if (this.wizardApp) {
                    this.openDetail(this.wizardApp.slug);
                  }
                }
              })

              QmartGlassButton({
                label: I18n.t('返回工作台'),
                filled: false,
                fillWidth: true,
                buttonHeight: 42,
                fontSize: 14,
                onTap: () => this.closeDeveloperWizard()
              })
            }
            .width('100%')
            .padding(18)
            .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
            .borderRadius(22)
          } else if (this.wizardApp.status === 'pending_review') {
            Column({ space: 12 }) {
              Row({ space: 10 }) {
                SymbolGlyph($r('sys.symbol.info_circle'))
                  .fontSize(20)
                  .fontColor(['#D97706'])
                Text(I18n.t('正在等待管理员审核'))
                  .fontSize(14.5)
                  .fontWeight(FontWeight.Medium)
                  .fontColor('#D97706')
              }
              .width('100%')

              if (this.isDevStaff()) {
                QmartGlassButton({
                  label: this.wizardSubmitting ? I18n.t('上架中…') : I18n.t('直接审核通过并上架'),
                  filled: true,
                  fillWidth: true,
                  buttonHeight: 46,
                  fontSize: 15,
                  customTint: '#0F9D58',
                  busy: this.wizardSubmitting,
                  enabledState: !this.wizardSubmitting,
                  onTap: () => this.handleWizardPublishDirectAsStaff()
                })
              }

              QmartGlassButton({
                label: I18n.t('返回工作台'),
                filled: !this.isDevStaff(),
                fillWidth: true,
                buttonHeight: 44,
                fontSize: 14.5,
                onTap: () => this.closeDeveloperWizard()
              })
            }
            .width('100%')
            .padding(18)
            .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
            .borderRadius(22)
          } else {
            Column({ space: 10 }) {
              if (this.isDevStaff()) {
                QmartGlassButton({
                  label: this.wizardSubmitting ? I18n.t('上架中…') : I18n.t('直接审核通过并上架'),
                  filled: true,
                  fillWidth: true,
                  buttonHeight: 46,
                  fontSize: 15,
                  customTint: '#0F9D58',
                  busy: this.wizardSubmitting,
                  enabledState: !this.wizardSubmitting,
                  onTap: () => this.handleWizardPublishDirectAsStaff()
                })
              }

              Row({ space: 10 }) {
                Row() {
                  QmartGlassButton({
                    label: I18n.t('上一步'),
                    filled: false,
                    fillWidth: true,
                    buttonHeight: 46,
                    fontSize: 14,
                    onTap: () => {
                      this.wizardStep = 2;
                      this.devMessage = '';
                    }
                  })
                }.layoutWeight(1)

                Row() {
                  QmartGlassButton({
                    label: this.wizardSubmitting
                      ? I18n.t('提交中…')
                      : (this.isDevStaff() ? I18n.t('提交进入待审核队列') : I18n.t('提交管理员审核')),
                    filled: !this.isDevStaff(),
                    fillWidth: true,
                    buttonHeight: 46,
                    fontSize: 14.5,
                    busy: this.wizardSubmitting,
                    enabledState: !this.wizardSubmitting,
                    onTap: () => this.handleWizardSubmitReview()
                  })
                }.layoutWeight(2)
              }
              .width('100%')
            }
            .width('100%')
          }
        }
        .width('100%')
      }
    }
    .width('100%')
  }

  @Builder
  private DeveloperUploadTabView() {
    Scroll() {
      Column() {
        Column({ space: 14 }) {
          if (!this.devLoggedIn) {
            this.DeveloperAuthView()
          } else if (this.devViewMode === 'wizard') {
            this.DeveloperWizardView()
          } else {
            this.DeveloperWorkspaceView()
          }
        }
        .width('100%')
        .constraintSize({ maxWidth: 680 })
      }
      .width('100%')
      .alignItems(HorizontalAlign.Center)
      .padding({
        left: 16,
        right: 16,
        top: this.statusBarInset + 64,
        bottom: this.floatingTabBottomMargin() + this.tabHeight + 32
      })
    }
    .align(Alignment.TopStart)
    .width('100%')
    .height('100%')
    .scrollBar(BarState.Off)
    .edgeEffect(EdgeEffect.Spring)
  }

  @Builder
  private MeListRow(icon: Resource, title: string, value: string, onTap: () => void, selected: boolean = false) {
    Row({ space: 14 }) {
      SymbolGlyph(icon)
        .fontSize(21)
        .fontColor([selected ? this.accentColor : (this.darkMode ? '#D1D5DB' : '#2B2D33')])
        .flexShrink(0)
      Text(title)
        .fontSize(16)
        .fontWeight(selected ? FontWeight.Medium : FontWeight.Normal)
        .fontColor(selected ? this.accentColor : (this.darkMode ? '#F5F7FA' : '#18181B'))
        .layoutWeight(1)
        .maxLines(1)
        .textOverflow({ overflow: TextOverflow.Ellipsis })
      if (value.length > 0) {
        Text(value)
          .fontSize(13)
          .fontColor(selected ? this.accentColor : (this.darkMode ? '#8E8E93' : '#7A828E'))
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
          .constraintSize({ maxWidth: 140 })
          .flexShrink(0)
      }
      SymbolGlyph($r('sys.symbol.chevron_right'))
        .fontSize(16)
        .fontColor([selected ? this.accentColor : (this.darkMode ? '#6B7280' : '#B0B7C3')])
        .flexShrink(0)
    }
    .width('100%')
    .alignItems(VerticalAlign.Center)
    .constraintSize({ minHeight: 54 })
    .padding({ left: 16, right: 16, top: 12, bottom: 12 })
    .backgroundColor(
      selected
        ? (this.darkMode ? '#1B2A4A' : '#EDF4FF')
        : Color.Transparent
    )
    .onClick(() => onTap())
  }

  @Builder
  private MyTabView(inSplitPane: boolean = false) {
    Scroll() {
      Column() {
        Column({ space: 14 }) {
        // 1. Qmart Open Core Regional Compliance & Identity Card
        Column({ space: 12 }) {
          Row({ space: 14 }) {
            Column() {
              SymbolGlyph($r('sys.symbol.worldclock'))
                .fontSize(26)
                .fontColor([Color.White])
            }
            .width(52)
            .height(52)
            .borderRadius(26)
            .justifyContent(FlexAlign.Center)
            .alignItems(HorizontalAlign.Center)
            .linearGradient({
              angle: 135,
              colors: [[this.accentColor, 0.0], ['#3B82F6', 1.0]]
            })

            Column({ space: 3 }) {
              Row({ space: 6 }) {
                Text('Qmart Open Core')
                  .fontSize(18)
                  .fontWeight(FontWeight.Bold)
                  .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                  .maxLines(1)
                Text(this.regionInfo?.country_code ? this.regionInfo.country_code.toUpperCase() : 'GLOBAL')
                  .fontSize(11)
                  .fontWeight(FontWeight.Bold)
                  .fontColor(this.accentColor)
                  .padding({ left: 7, right: 7, top: 2, bottom: 2 })
                  .borderRadius(9)
                  .backgroundColor(this.darkMode ? '#1E293B' : '#EBF2FF')
              }
              .alignItems(VerticalAlign.Center)

              Text(QmartI18n.t('oc_me_tagline', this.locale))
                .fontSize(12)
                .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
                .maxLines(2)
            }
            .layoutWeight(1)
            .alignItems(HorizontalAlign.Start)

            QmartGlassButton({
              symbol: $r('sys.symbol.arrow_clockwise'),
              fixedWidth: 36,
              buttonHeight: 36,
              iconSize: 16,
              busy: this.loadingRegion,
              onTap: () => {
                this.loadRegionInfo();
                this.loadStorefront(true);
              }
            })
          }
          .width('100%')

          Text(this.resolvedRegionNotice())
            .fontSize(12)
            .lineHeight(18)
            .fontColor(this.darkMode ? '#A1A8B3' : '#64748B')
            .width('100%')
        }
        .width('100%')
        .padding(16)
        .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
        .borderRadius(20)

        // 2. New Open Core GitHub Release Notice (opens GitHub Releases in browser only)
        if (this.selfUpdateAvailable && this.selfUpdateRelease) {
          Row({ space: 12 }) {
            SymbolGlyph($r('sys.symbol.arrow_up_circle'))
              .fontSize(22)
              .fontColor([this.accentColor])
            Column({ space: 2 }) {
              Text(QmartI18n.tf('self_update_available', { 'version': this.selfUpdateVersion }, this.locale))
                .fontSize(15)
                .fontWeight(FontWeight.Bold)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
              Text(QmartI18n.t('oc_self_update_sub', this.locale))
                .fontSize(12)
                .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
                .maxLines(2)
            }
            .layoutWeight(1)
            .alignItems(HorizontalAlign.Start)

            Row({ space: 8 }) {
              Button({ type: ButtonType.Capsule, stateEffect: true }) {
                Text(QmartI18n.t('common_skip', this.locale))
                  .fontSize(12.5)
                  .fontWeight(FontWeight.Medium)
                  .fontColor(this.darkMode ? '#D1D5DB' : '#4B5563')
                  .maxLines(1)
              }
              .height(32)
              .padding({ left: 12, right: 12 })
              .backgroundColor(this.darkMode ? '#272B36' : '#EEF1F5')
              .border({ width: 0.6, color: this.darkMode ? '#26FFFFFF' : '#14000000' })
              .onClick(() => {
                void this.ignoreOpenCoreSelfUpdate();
              })

              AppGalleryPillButton({
                label: 'GitHub',
                filled: true,
                darkMode: this.darkMode,
                onTap: () => {
                  this.openExternalUrl(this.selfUpdateRelease?.asset_url || 'https://github.com/llnode/qmart-open-core/releases');
                }
              })
            }
            .flexShrink(0)
          }
          .width('100%')
          .padding({ left: 16, right: 16, top: 14, bottom: 14 })
          .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
          .borderRadius(20)
        }

        // 3. Primary Tools & Preferences Grouped Card
        Column({ space: 0 }) {
          this.MeListRow(
            $r('sys.symbol.square_stack_3d_fill'),
            QmartI18n.t('oc_dev_volunteer', this.locale),
            this.devLoggedIn ? this.devDisplayName : '',
            () => {
              this.switchTab(2);
              this.syncTabBarIndex(2);
            }
          )
          Divider().strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#F0F2F5').margin({ left: 52 })
          this.MeListRow(
            $r('sys.symbol.arrow_clockwise'),
            QmartI18n.t('oc_check_releases', this.locale),
            this.checkingUpdates ? '…' : (this.selfUpdateAvailable ? `v${this.selfUpdateVersion}` : ''),
            () => this.handleCheckOpenCoreUpdatesNow()
          )
          Divider().strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#F0F2F5').margin({ left: 52 })
          this.MeListRow(
            $r('sys.symbol.code_square'),
            QmartI18n.t('oc_custom_repos_row', this.locale),
            this.customRepos.length > 0 ? String(this.customRepos.length) : '',
            () => {
              if (inSplitPane) {
                this.openMeDetail('custom_repos');
              } else {
                void this.openCustomRepoModal();
              }
            },
            inSplitPane && this.meDetailKind === 'custom_repos'
          )
          Divider().strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#F0F2F5').margin({ left: 52 })
          this.MeListRow(
            $r('sys.symbol.gearshape'),
            QmartI18n.t('settings', this.locale),
            inSplitPane ? '' : QmartI18n.t('oc_settings_sub', this.locale),
            () => this.openSettingsView(),
            inSplitPane && this.meDetailKind === 'settings'
          )
        }
        .width('100%')
        .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
        .borderRadius(20)
        .clip(true)

        // 4. Compliance, Legal & Open-Source Governance Card
        Column({ space: 0 }) {
          this.MeListRow(
            $r('sys.symbol.doc_text'),
            QmartI18n.t('oc_terms_title', this.locale),
            '',
            () => this.openExternalUrl(`${QmartApi.getBaseUrl()}/open-core/terms`)
          )
          Divider().strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#F0F2F5').margin({ left: 52 })
          this.MeListRow(
            $r('sys.symbol.checkmark_shield'),
            QmartI18n.t('oc_privacy_title', this.locale),
            '',
            () => this.openExternalUrl(`${QmartApi.getBaseUrl()}/open-core/privacy`)
          )
          Divider().strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#F0F2F5').margin({ left: 52 })
          this.MeListRow(
            $r('sys.symbol.exclamationmark_circle'),
            QmartI18n.t('oc_dmca_title', this.locale),
            '',
            () => this.openExternalUrl(`${QmartApi.getBaseUrl()}/dmca`)
          )
          Divider().strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#F0F2F5').margin({ left: 52 })
          this.MeListRow(
            $r('sys.symbol.link'),
            'GitHub (Apache-2.0)',
            'llnode/qmart-open-core',
            () => this.openExternalUrl('https://github.com/llnode/qmart-open-core')
          )
          Divider().strokeWidth(0.5).color(this.darkMode ? '#2C2C2E' : '#F0F2F5').margin({ left: 52 })
          this.MeListRow(
            $r('sys.symbol.info_circle'),
            QmartI18n.t('me_device_service', this.locale),
            `${deviceInfo.productModel || this.effectiveDeviceKind()}`,
            () => {
              promptAction.showToast({ message: `Qmart Open Core ${this.selfVersionName} · API ${QmartApi.getBaseUrl()}` });
            }
          )
        }
        .width('100%')
        .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
        .borderRadius(20)
        }
        .width('100%')
        .constraintSize({ maxWidth: (!inSplitPane && this.isWideScreen()) ? 860 : '100%' })
      }
      .width('100%')
      .alignItems(HorizontalAlign.Center)
      .padding({
        left: inSplitPane ? 12 : 16,
        right: inSplitPane ? 12 : 16,
        top: useQmartPcSidebar(this.windowWidth) ? 58 : (this.statusBarInset + 64),
        bottom: this.floatingTabBottomMargin() + this.tabHeight + 32
      })
    }
    .align(Alignment.TopStart)
    .width('100%')
    .height('100%')
    .scrollBar(BarState.Off)
    .edgeEffect(EdgeEffect.Spring)
  }

  @Builder
  private CustomReposSplitPane() {
    Stack({ alignContent: Alignment.Top }) {
      Scroll() {
        Column({ space: 14 }) {
          Column({ space: 12 }) {
            Text(QmartI18n.t('oc_custom_repos_desc', this.locale))
              .fontSize(12.5)
              .lineHeight(18)
              .fontColor(this.darkMode ? '#9CA3AF' : '#6B7280')
              .width('100%')

            TextInput({
              text: this.customRepoInput,
              placeholder: QmartI18n.t('upd_repo_ph', this.locale)
            })
              .height(40)
              .fontSize(13.5)
              .borderRadius(12)
              .backgroundColor(this.darkMode ? '#24262C' : '#F4F5F7')
              .onChange((v: string) => {
                this.customRepoInput = v;
              })

            Row({ space: 8 }) {
              TextInput({
                text: this.customNameInput,
                placeholder: QmartI18n.t('upd_display_name_ph', this.locale)
              })
                .layoutWeight(1)
                .height(38)
                .fontSize(13)
                .borderRadius(12)
                .backgroundColor(this.darkMode ? '#24262C' : '#F4F5F7')
                .onChange((v: string) => {
                  this.customNameInput = v;
                })
              TextInput({
                text: this.customPrefixInput,
                placeholder: QmartI18n.t('upd_tag_prefix_ph', this.locale)
              })
                .layoutWeight(1)
                .height(38)
                .fontSize(13)
                .borderRadius(12)
                .backgroundColor(this.darkMode ? '#24262C' : '#F4F5F7')
                .onChange((v: string) => {
                  this.customPrefixInput = v;
                })
            }
            .width('100%')

            Row({ space: 8 }) {
              Text(QmartI18n.t('upd_prerelease', this.locale))
                .fontSize(12.5)
                .fontColor(this.darkMode ? '#D1D5DB' : '#4B5563')
              Toggle({ type: ToggleType.Switch, isOn: this.customIncludePre })
                .onChange((isOn: boolean) => {
                  this.customIncludePre = isOn;
                })
              Blank()
              if (this.editingCustomRepoId.length > 0) {
                AppGalleryPillButton({
                  label: QmartI18n.t('common_cancel', this.locale),
                  filled: false,
                  darkMode: this.darkMode,
                  onTap: () => this.cancelEditCustomRepo()
                })
              }
              AppGalleryPillButton({
                label: this.customRepoBusy
                  ? '…'
                  : (this.editingCustomRepoId.length > 0
                    ? QmartI18n.t('oc_save_changes', this.locale)
                    : QmartI18n.t('upd_add_check', this.locale)),
                filled: true,
                darkMode: this.darkMode,
                onTap: () => {
                  void this.submitAddCustomRepo();
                }
              })
            }
            .width('100%')
            .alignItems(VerticalAlign.Center)

            if (this.customRepoError.length > 0) {
              Text(this.customRepoError)
                .fontSize(12)
                .fontColor('#D93025')
                .width('100%')
            }
          }
          .width('100%')
          .padding(16)
          .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
          .borderRadius(20)

          if (this.customRepos.length > 0) {
            Column({ space: 8 }) {
              ForEach(this.customRepos, (repo: TrackedCustomRepo) => {
                Row({ space: 10 }) {
                  Column({ space: 2 }) {
                    Row({ space: 6 }) {
                      Text(repo.mergedAppName || repo.appName || repo.repo)
                        .fontSize(14)
                        .fontWeight(FontWeight.Medium)
                        .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                        .maxLines(1)
                        .textOverflow({ overflow: TextOverflow.Ellipsis })
                        .flexShrink(1)
                        .constraintSize({ minWidth: 0 })
                      if (repo.mergedSlug.length > 0) {
                        Text(QmartI18n.t('oc_auto_merged_badge', this.locale))
                          .fontSize(10)
                          .fontWeight(FontWeight.Medium)
                          .fontColor('#10B981')
                          .backgroundColor(this.darkMode ? '#064E3B' : '#DCFCE7')
                          .borderRadius(6)
                          .padding({ left: 6, right: 6, top: 1, bottom: 1 })
                          .flexShrink(0)
                      }
                    }
                    .width('100%')
                    .alignItems(VerticalAlign.Center)

                    Text(repo.latestVersion.length > 0 ? `${repo.repo} · v${repo.latestVersion}` : repo.repo)
                      .fontSize(11.5)
                      .fontColor(this.darkMode ? '#8E8E93' : '#6B7280')
                      .maxLines(1)
                      .textOverflow({ overflow: TextOverflow.Ellipsis })
                  }
                  .layoutWeight(1)
                  .constraintSize({ minWidth: 0 })
                  .alignItems(HorizontalAlign.Start)

                  Row({ space: 6 }) {
                    Button({ type: ButtonType.Circle, stateEffect: true }) {
                      SymbolGlyph($r('sys.symbol.link'))
                        .fontSize(11)
                        .fontColor([this.darkMode ? '#D1D5DB' : '#4B5563'])
                    }
                    .width(26)
                    .height(26)
                    .backgroundColor(this.darkMode ? '#272B36' : '#EEF1F5')
                    .onClick(() => {
                      void this.copyCustomRepoUrl(repo.repo);
                    })

                    Button({ type: ButtonType.Circle, stateEffect: true }) {
                      SymbolGlyph($r('sys.symbol.square_and_pencil'))
                        .fontSize(11)
                        .fontColor([this.darkMode ? '#60A5FA' : '#2563EB'])
                    }
                    .width(26)
                    .height(26)
                    .backgroundColor(this.darkMode ? '#1E2C45' : '#E8EEFF')
                    .onClick(() => {
                      this.startEditCustomRepo(repo);
                    })

                    Button({ type: ButtonType.Circle, stateEffect: true }) {
                      SymbolGlyph($r('sys.symbol.xmark'))
                        .fontSize(11)
                        .fontColor([this.darkMode ? '#9CA3AF' : '#6B7280'])
                    }
                    .width(26)
                    .height(26)
                    .backgroundColor(this.darkMode ? '#272B36' : '#EEF1F5')
                    .onClick(() => {
                      void this.removeCustomRepo(repo);
                    })

                    AppGalleryPillButton({
                      label: repo.mergedSlug.length > 0
                        ? QmartI18n.t('common_open', this.locale)
                        : 'GitHub',
                      filled: repo.mergedSlug.length > 0,
                      darkMode: this.darkMode,
                      onTap: () => {
                        if (repo.mergedSlug.length > 0) {
                          this.openDetail(repo.mergedSlug);
                        } else {
                          this.openExternalUrl(repo.htmlUrl || `https://github.com/${repo.repo}/releases`);
                        }
                      }
                    })
                  }
                  .flexShrink(0)
                }
                .width('100%')
                .padding(12)
                .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
                .borderRadius(16)
              }, (repo: TrackedCustomRepo) =>
                `oc-split-custom-${repo.id}-${repo.appName}-${repo.includePrerelease ? 1 : 0}-${repo.latestVersion}-${repo.mergedSlug}-${repo.lastCheckedAt}-${this.locale}`)
            }
            .width('100%')
          }
        }
        .width('100%')
        .padding({
          left: 18,
          right: 18,
          top: this.statusBarInset + 66,
          bottom: this.floatingTabBottomMargin() + this.tabHeight + 28
        })
      }
      .width('100%')
      .height('100%')
      .align(Alignment.Top)
      .scrollBar(BarState.Auto)
      .edgeEffect(EdgeEffect.Spring)

      QmartStatusBarBlurOverlay({
        statusBarInset: this.statusBarInset,
        extraHeight: 48
      })

      Row({ space: 10 }) {
        Text(QmartI18n.t('oc_custom_repos_title', this.locale))
          .fontSize(22)
          .fontWeight(FontWeight.Bold)
          .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
          .layoutWeight(1)
        if (this.customRepos.length > 0) {
          Button({ type: ButtonType.Capsule, stateEffect: true }) {
            Text(this.customRepoBusy ? '…' : QmartI18n.t('common_check', this.locale))
              .fontSize(12)
              .fontWeight(FontWeight.Medium)
              .fontColor(this.darkMode ? '#60A5FA' : this.accentColor)
          }
          .height(32)
          .padding({ left: 12, right: 12 })
          .backgroundColor(this.darkMode ? '#1E3A5F' : '#EAF2FF')
          .onClick(() => {
            void this.refreshCustomRepos(true);
          })
        }
      }
      .width('100%')
      .padding({
        left: 18,
        right: isQmartPc2in1Device() ? QMART_PC_DECOR_RIGHT_INSET : 18,
        top: this.statusBarInset + 8,
        bottom: 8
      })
      .alignItems(VerticalAlign.Center)
    }
    .width('100%')
    .height('100%')
  }

  @Builder
  private MeLeftMasterPane() {
    Stack({ alignContent: Alignment.TopStart }) {
      this.MyTabView(true)

      QmartStatusBarBlurOverlay({
        statusBarInset: this.statusBarInset,
        extraHeight: 48
      })

      Row({ space: 10 }) {
        Text(QmartI18n.t('tab_me', this.locale))
          .fontSize(26)
          .fontWeight(FontWeight.Bold)
          .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
          .layoutWeight(1)
      }
      .width('100%')
      .padding({
        left: 16,
        right: 12,
        top: useQmartPcSidebar(this.windowWidth) ? 8 : (this.statusBarInset + 10),
        bottom: 10
      })
    }
    .width('100%')
    .height('100%')
  }

  @Builder
  private MeRightDetailPane() {
    Stack({ alignContent: Alignment.TopStart }) {
      if (this.meDetailKind === 'custom_repos') {
        this.CustomReposSplitPane()
      } else {
        QmartSettingsContent({
          splitPane: true,
          bottomPadding: this.floatingTabBottomMargin() + this.tabHeight + 28,
          resetSignal: this.meDetailResetSignal,
          registerBackHandler: (fn?: () => boolean) => {
            this.meDetailBackHandler = fn;
          }
        })
      }
    }
    .width('100%')
    .height('100%')
  }

  @Builder
  private MeSplitWorkspace() {
    QmartResizableSplit({
      rightSide: this.isRtl,
      initialWidth: this.meSplitSidebarWidth,
      accentColor: this.accentColor,
      onWidthSettled: (width: number) => {
        this.meSplitSidebarWidth = width;
      },
      sidebarContent: () => {
        this.MeLeftMasterPane();
      },
      detailContent: () => {
        this.MeRightDetailPane();
      }
    })
  }

  @Builder
  private PcEmbeddedSettingsView() {
    Scroll() {
      Column() {
        QmartSettingsContent({ embedded: true })
      }
      .width('100%')
      .constraintSize({ maxWidth: 860 })
      .padding({
        left: 20,
        right: 20,
        top: this.statusBarInset + 64,
        bottom: 36
      })
    }
    .align(Alignment.Top)
    .width('100%')
    .height('100%')
    .scrollBar(BarState.Auto)
    .edgeEffect(EdgeEffect.Spring)
  }

  @Builder
  private DockTabItem(index: number, label: string, activeIcon: Resource, inactiveIcon: Resource, badgeCount: number = 0) {
    Column({ space: this.tabHeight <= 48 ? 1 : 3 }) {
      Stack({ alignContent: Alignment.TopEnd }) {
        SymbolGlyph(this.currentTab === index ? activeIcon : inactiveIcon)
          .fontSize(this.tabHeight <= 48 ? 20 : 22)
          .fontColor([
            this.currentTab === index
              ? this.accentColor
              : (this.darkMode ? '#F5F7FA' : '#000000')
          ])
        if (badgeCount > 0) {
          Text(badgeCount > 99 ? '99+' : String(badgeCount))
            .fontSize(9)
            .fontWeight(FontWeight.Bold)
            .fontColor(Color.White)
            .backgroundColor('#EF4444')
            .borderRadius(8)
            .padding({ left: 4, right: 4, top: 1, bottom: 1 })
            .margin({ right: -8, top: -4 })
        }
      }
      if (this.tabHeight >= 52) {
        Text(label)
          .fontSize(10)
          .lineHeight(12)
          .textAlign(TextAlign.Center)
          .fontWeight(this.currentTab === index ? FontWeight.Medium : FontWeight.Normal)
          .fontColor(
            this.currentTab === index
              ? this.accentColor
              : (this.darkMode ? '#F5F7FA' : '#000000')
          )
          .maxLines(1)
      }
    }
    .width('100%')
    .height('100%')
    .justifyContent(FlexAlign.Center)
    .alignItems(HorizontalAlign.Center)
  }

  private floatingTabBottomMargin(): number {
    // Sit cleanly just above the HarmonyOS gesture indicator bar (~8-13vp) without floating too high:
    // ~22vp on phones (when indicator inset is ~28vp), ~8-14vp on car/PC/windowed mode.
    if (this.navigationBottomInset > 0) {
      return Math.max(this.isCompactWideLandscape() ? 8 : 16, Math.round(this.navigationBottomInset) - 6);
    }
    if (this.isCompactWideLandscape()) {
      return 8;
    }
    return this.isWideScreen() ? 14 : 20;
  }

  private switchTab(index: number, pushHistory: boolean = true): void {
    const prev = this.currentTab;
    this.pcSettingsOpen = false;
    if (pushHistory && prev !== index) {
      this.tabHistory.push(prev);
      if (this.tabHistory.length > 20) {
        this.tabHistory.shift();
      }
    }
    this.currentTab = index;
    AppStorage.setOrCreate<number>('qmartCurrentTab', index);
    if (index === 0) {
      if (this.exploreCards.length === 0) {
        this.loadExplore();
      }
    } else if (index === 1) {
      if (!this.appsHome && this.submittedSearchQuery.length === 0) {
        this.loadApps();
      }
    } else if (index === 2) {
      this.syncDevSessionFromStore(true);
    } else if (index === 3) {
      this.loadRegionInfo();
    }
  }

  @Builder
  private SearchHistoryPanel() {
    Column({ space: 6 }) {
      Row({ space: 8 }) {
        Text(QmartI18n.t('home_search_history', this.locale))
          .fontSize(13)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.darkMode ? '#A1A8B3' : '#6B7280')
          .layoutWeight(1)

        Row({ space: 4 }) {
          SymbolGlyph($r('sys.symbol.trash'))
            .fontSize(12)
            .fontColor([this.darkMode ? '#9CA3AF' : '#6B7280'])
          Text(QmartI18n.t('home_clear_all', this.locale))
            .fontSize(12.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.darkMode ? '#D1D5DB' : '#4B5563')
        }
        .padding({ left: 8, right: 8, top: 4, bottom: 4 })
        .borderRadius(999)
        .backgroundColor(this.darkMode ? '#26FFFFFF' : '#0D000000')
        .onClick(() => {
          this.clearSearchHistory();
        })
      }
      .width('100%')
      .padding({ left: 4, right: 2, bottom: 2 })

      Scroll() {
        Column({ space: 0 }) {
          ForEach(this.filteredSearchHistory(), (item: string, idx: number) => {
            if (idx > 0) {
              Divider()
                .strokeWidth(0.5)
                .color(this.darkMode ? '#2A2A2E' : '#ECEFF3')
                .margin({ left: 32 })
            }
            Row({ space: 10 }) {
              Row({ space: 10 }) {
                SymbolGlyph($r('sys.symbol.magnifyingglass'))
                  .fontSize(14)
                  .fontColor([this.darkMode ? '#8E8E93' : '#6B7280'])
                  .flexShrink(0)
                Text(item)
                  .fontSize(14.5)
                  .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                  .layoutWeight(1)
                  .maxLines(1)
                  .textOverflow({ overflow: TextOverflow.Ellipsis })
              }
              .layoutWeight(1)
              .constraintSize({ minHeight: 40 })
              .alignItems(VerticalAlign.Center)
              .onClick(() => {
                this.searchText = item;
                this.submitSearch();
              })

              Row() {
                SymbolGlyph($r('sys.symbol.xmark'))
                  .fontSize(12)
                  .fontColor([this.darkMode ? '#8E8E93' : '#9AA2B0'])
              }
              .width(30)
              .height(30)
              .borderRadius(15)
              .justifyContent(FlexAlign.Center)
              .alignItems(VerticalAlign.Center)
              .onClick(() => {
                this.removeSearchHistoryItem(item);
              })
            }
            .width('100%')
            .alignItems(VerticalAlign.Center)
            .padding({ left: 4, right: 2 })
          }, (item: string, idx: number) => `oc-search-hist-${idx}-${item}`)
        }
        .width('100%')
      }
      .width('100%')
      .constraintSize({ maxHeight: 280 })
      .scrollBar(BarState.Off)
    }
    .width('calc(100% - 32vp)')
    .constraintSize({ maxWidth: 680 })
    .padding({ left: 12, right: 10, top: 12, bottom: 8 })
    .backgroundColor(this.darkMode ? '#F01C1C1E' : '#F7FFFFFF')
    .borderRadius(20)
    .border({ width: 0.7, color: this.darkMode ? '#29FFFFFF' : '#1A000000' })
    .shadow({ radius: 14, color: this.darkMode ? '#40000000' : '#1A000000', offsetX: 0, offsetY: 4 })
  }

  @Builder
  private PcSearchHistoryStrip() {
    Row({ space: 8 }) {
      Text(QmartI18n.t('home_recent', this.locale))
        .fontSize(12.5)
        .fontWeight(FontWeight.Medium)
        .fontColor(this.darkMode ? '#9CA3AF' : '#6B7280')
        .flexShrink(0)

      Scroll() {
        Row({ space: 8 }) {
          ForEach(this.searchHistory, (item: string, idx: number) => {
            Row({ space: 6 }) {
              Text(item)
                .fontSize(12.5)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                .maxLines(1)
                .constraintSize({ maxWidth: 160 })
                .textOverflow({ overflow: TextOverflow.Ellipsis })
                .onClick(() => {
                  this.searchText = item;
                  this.submitSearch();
                })
              SymbolGlyph($r('sys.symbol.xmark'))
                .fontSize(10.5)
                .fontColor([this.darkMode ? '#9CA3AF' : '#6B7280'])
                .onClick(() => {
                  this.removeSearchHistoryItem(item);
                })
            }
            .height(28)
            .padding({ left: 10, right: 8 })
            .borderRadius(14)
            .backgroundColor(this.darkMode ? '#24262C' : '#FFFFFF')
            .border({ width: 0.6, color: this.darkMode ? '#29FFFFFF' : '#14000000' })
          }, (item: string, idx: number) => `oc-pc-search-hist-${idx}-${item}`)
        }
      }
      .scrollable(ScrollDirection.Horizontal)
      .scrollBar(BarState.Off)
      .layoutWeight(1)

      Text(QmartI18n.t('common_clear', this.locale))
        .fontSize(12)
        .fontColor(this.darkMode ? '#9CA3AF' : '#6B7280')
        .padding({ left: 8, right: 8, top: 4, bottom: 4 })
        .onClick(() => {
          this.clearSearchHistory();
        })
    }
    .width('100%')
    .padding({ left: 16, right: 16 })
    .alignItems(VerticalAlign.Center)
  }

  @Builder
  private MainContentSurface() {
    Stack({ alignContent: Alignment.TopStart }) {
      AppThemeBackground()

      // Full-bleed tab body scrolling beneath top header & native HarmonyOS API 26 Liquid Glass Tab Bar
      if (this.pcSettingsOpen && useQmartPcSidebar(this.windowWidth)) {
        this.PcEmbeddedSettingsView()
      } else if (this.currentTab === 0) {
        this.ExploreTabView()
      } else if (this.currentTab === 1) {
        this.AppsTabView()
      } else if (this.currentTab === 2) {
        this.DeveloperUploadTabView()
      } else if (this.useMeSplitPane()) {
        this.MeSplitWorkspace()
      } else {
        this.MyTabView()
      }

      if (!(!this.pcSettingsOpen && this.currentTab === 3 && this.useMeSplitPane())) {
        // Smooth feathered status-bar gradient blur (Qly/Qwitter style — NO opaque top header background!)
        QmartStatusBarBlurOverlay({
          statusBarInset: this.statusBarInset,
          extraHeight: 50
        })

        // Completely transparent Top Floating Header (controls use Liquid Glass!)
        Column({ space: 6 }) {
          this.TopHeaderBar()
          if (this.shouldShowSearchHistoryCard()) {
            this.SearchHistoryPanel()
          }
        }
        .width('100%')
        .alignItems(HorizontalAlign.Center)
        .backgroundColor(Color.Transparent)
      }

      // Hide bottom floating Tab Bar when PC / 2in1 persistent left sidebar is active
      if (!useQmartPcSidebar(this.windowWidth)) {
        // TRUE HarmonyOS API 26 System Liquid Glass & Immersive Light Floating Tab Bar (Default 56vp, 48/56/64vp in Settings!).
        // Explicitly gated by `deviceInfo.sdkApiVersion >= 26` so API 24/25 builds safely fall back to the capsule bar.
        if (deviceInfo.sdkApiVersion >= 26 && this.tabBarMaterial !== undefined) {
          if (this.hideDeveloperTab) {
            Tabs({ barPosition: BarPosition.End, index: this.tabBarIndexForLogical(this.currentTab), controller: this.compactTabController }) {
              TabContent() {}.tabBar(this.DockTabItem(0, QmartI18n.t('tab_explore', this.locale), $r('sys.symbol.compass_circle_fill'), $r('sys.symbol.compass_circle_fill'), 0))
              TabContent() {}.tabBar(this.DockTabItem(1, QmartI18n.t('tab_apps', this.locale), $r('sys.symbol.bag_fill'), $r('sys.symbol.bag_fill'), 0))
              TabContent() {}.tabBar(this.DockTabItem(3, QmartI18n.t('tab_me', this.locale), $r('sys.symbol.person_fill'), $r('sys.symbol.person_fill'), this.selfUpdateAvailable ? 1 : 0))
            }
            .width('100%')
            .height(this.tabHeight + this.floatingTabBottomMargin() + 8)
            .scrollable(false)
            .animationMode(AnimationMode.NO_ANIMATION)
            .animationDuration(0)
            .barMode(BarMode.Fixed)
            .barHeight(this.tabHeight)
            .barOverlap(true)
            .attributeModifier(
              new FloatingTabsStyleModifier(
                this.floatingBarWidth(),
                this.floatingTabBottomMargin(),
                this.tabBarMaterial
              )
            )
            .backgroundColor(Color.Transparent)
            .barBackgroundColor(Color.Transparent)
            .onChange((idx: number) => this.switchTab(this.logicalTabForBarIndex(idx)))
            .onTabBarClick((idx: number) => this.switchTab(this.logicalTabForBarIndex(idx)))
            .position({ x: 0, y: '100%' })
            .translate({ y: '-100%' })
            .hitTestBehavior(HitTestMode.Transparent)
          } else {
            Tabs({ barPosition: BarPosition.End, index: this.tabBarIndexForLogical(this.currentTab), controller: this.tabController }) {
              TabContent() {}.tabBar(this.DockTabItem(0, QmartI18n.t('tab_explore', this.locale), $r('sys.symbol.compass_circle_fill'), $r('sys.symbol.compass_circle_fill'), 0))
              TabContent() {}.tabBar(this.DockTabItem(1, QmartI18n.t('tab_apps', this.locale), $r('sys.symbol.bag_fill'), $r('sys.symbol.bag_fill'), 0))
              TabContent() {}.tabBar(this.DockTabItem(2, QmartI18n.t('tab_upload', this.locale), $r('sys.symbol.square_stack_3d_fill'), $r('sys.symbol.square_stack_3d_fill'), 0))
              TabContent() {}.tabBar(this.DockTabItem(3, QmartI18n.t('tab_me', this.locale), $r('sys.symbol.person_fill'), $r('sys.symbol.person_fill'), this.selfUpdateAvailable ? 1 : 0))
            }
            .width('100%')
            .height(this.tabHeight + this.floatingTabBottomMargin() + 8)
            .scrollable(false)
            .animationMode(AnimationMode.NO_ANIMATION)
            .animationDuration(0)
            .barMode(BarMode.Fixed)
            .barHeight(this.tabHeight)
            .barOverlap(true)
            .attributeModifier(
              new FloatingTabsStyleModifier(
                this.floatingBarWidth(),
                this.floatingTabBottomMargin(),
                this.tabBarMaterial
              )
            )
            .backgroundColor(Color.Transparent)
            .barBackgroundColor(Color.Transparent)
            .onChange((idx: number) => this.switchTab(this.logicalTabForBarIndex(idx)))
            .onTabBarClick((idx: number) => this.switchTab(this.logicalTabForBarIndex(idx)))
            .position({ x: 0, y: '100%' })
            .translate({ y: '-100%' })
            .hitTestBehavior(HitTestMode.Transparent)
          }
        } else {
          // Fallback frosted floating pill bar when system liquid glass is disabled or unsupported
          Row() {
            Row({ space: 4 }) {
              Column() {
                this.DockTabItem(0, QmartI18n.t('tab_explore', this.locale), $r('sys.symbol.compass_circle_fill'), $r('sys.symbol.compass_circle_fill'), 0)
              }.layoutWeight(1).height('100%').onClick(() => this.switchTab(0))
              Column() {
                this.DockTabItem(1, QmartI18n.t('tab_apps', this.locale), $r('sys.symbol.bag_fill'), $r('sys.symbol.bag_fill'), 0)
              }.layoutWeight(1).height('100%').onClick(() => this.switchTab(1))
              if (!this.hideDeveloperTab) {
                Column() {
                  this.DockTabItem(2, QmartI18n.t('tab_upload', this.locale), $r('sys.symbol.square_stack_3d_fill'), $r('sys.symbol.square_stack_3d_fill'), 0)
                }.layoutWeight(1).height('100%').onClick(() => this.switchTab(2))
              }
              Column() {
                this.DockTabItem(3, QmartI18n.t('tab_me', this.locale), $r('sys.symbol.person_fill'), $r('sys.symbol.person_fill'), this.selfUpdateAvailable ? 1 : 0)
              }.layoutWeight(1).height('100%').onClick(() => this.switchTab(3))
            }
            .width(this.floatingBarWidth())
            .height(this.tabHeight)
            .padding({ left: 10, right: 10 })
            .backgroundColor(this.darkMode ? '#EB1C1C1E' : '#F2FFFFFF')
            .borderRadius(Math.round(this.tabHeight / 2))
            .border({ width: 0.8, color: this.darkMode ? '#2EFFFFFF' : '#1A000000' })
            .shadow({ radius: 10, color: this.darkMode ? '#33000000' : '#14000000', offsetX: 0, offsetY: 3 })
          }
          .width('100%')
          .justifyContent(FlexAlign.Center)
          .padding({ bottom: this.floatingTabBottomMargin() })
          .position({ x: 0, y: '100%' })
          .translate({ y: '-100%' })
          .hitTestBehavior(HitTestMode.Transparent)
        }
      }

      // Automatic Qmart Open Core GitHub Release Notice (opens GitHub Release page in browser only)
      if (this.selfUpdatePromptOpen && this.selfUpdateRelease) {
        Stack({ alignContent: Alignment.Center }) {
          Column()
            .width('100%')
            .height('100%')
            .backgroundColor('#80000000')
            .hitTestBehavior(HitTestMode.Block)
            .onClick(() => {
              this.selfUpdatePromptOpen = false;
            })

          Column({ space: 14 }) {
            Row({ space: 10 }) {
              Text(`Qmart Open Core v${this.selfUpdateRelease.version_name}`)
                .fontSize(19)
                .fontWeight(FontWeight.Bold)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                .layoutWeight(1)
              QmartGlassButton({
                symbol: $r('sys.symbol.xmark'),
                fixedWidth: 32,
                buttonHeight: 32,
                iconSize: 15,
                onTap: () => {
                  this.selfUpdatePromptOpen = false;
                }
              })
            }
            .width('100%')

            Text(QmartI18n.t('oc_update_modal_body', this.locale))
              .fontSize(13.5)
              .lineHeight(21)
              .fontColor(this.darkMode ? '#D1D5DB' : '#374151')
              .width('100%')

            Row({ space: 10 }) {
              QmartGlassButton({
                label: QmartI18n.t('oc_ignore_version', this.locale),
                filled: false,
                buttonHeight: 44,
                fontSize: 14,
                onTap: () => {
                  void this.ignoreOpenCoreSelfUpdate();
                }
              })
              Column() {
                QmartGlassButton({
                  label: QmartI18n.t('oc_open_github_releases', this.locale),
                  filled: true,
                  fillWidth: true,
                  buttonHeight: 44,
                  fontSize: 14.5,
                  onTap: () => {
                    this.selfUpdatePromptOpen = false;
                    this.openExternalUrl(this.selfUpdateRelease?.asset_url || 'https://github.com/llnode/qmart-open-core/releases');
                  }
                })
              }
              .layoutWeight(1)
            }
            .width('100%')
          }
          .width('calc(100% - 40vp)')
          .constraintSize({ maxWidth: 420 })
          .padding(20)
          .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
          .borderRadius(24)
        }
        .width('100%')
        .height('100%')
      }

      if (this.customRepoModalOpen) {
        Stack({ alignContent: Alignment.Center }) {
          Column()
            .width('100%')
            .height('100%')
            .backgroundColor('#80000000')
            .hitTestBehavior(HitTestMode.Block)
            .onClick(() => {
              if (!this.customRepoBusy) {
                this.customRepoModalOpen = false;
              }
            })

          Column({ space: 12 }) {
            Row({ space: 8 }) {
              Text(QmartI18n.t('oc_custom_repos_title', this.locale))
                .fontSize(18)
                .fontWeight(FontWeight.Bold)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                .layoutWeight(1)
              if (this.customRepos.length > 0) {
                Button({ type: ButtonType.Capsule, stateEffect: true }) {
                  Text(this.customRepoBusy ? '…' : QmartI18n.t('common_check', this.locale))
                    .fontSize(12)
                    .fontWeight(FontWeight.Medium)
                    .fontColor(this.darkMode ? '#60A5FA' : this.accentColor)
                }
                .height(30)
                .padding({ left: 10, right: 10 })
                .backgroundColor(this.darkMode ? '#1E3A5F' : '#EAF2FF')
                .onClick(() => {
                  void this.refreshCustomRepos(true);
                })
              }
              QmartGlassButton({
                symbol: $r('sys.symbol.xmark'),
                fixedWidth: 32,
                buttonHeight: 32,
                iconSize: 15,
                onTap: () => {
                  this.customRepoModalOpen = false;
                }
              })
            }
            .width('100%')

            Text(QmartI18n.t('oc_custom_repos_desc', this.locale))
              .fontSize(12)
              .lineHeight(17)
              .fontColor(this.darkMode ? '#9CA3AF' : '#6B7280')
              .width('100%')

            TextInput({
              text: this.customRepoInput,
              placeholder: QmartI18n.t('upd_repo_ph', this.locale)
            })
              .height(40)
              .fontSize(13.5)
              .borderRadius(12)
              .backgroundColor(this.darkMode ? '#24262C' : '#F4F5F7')
              .onChange((v: string) => {
                this.customRepoInput = v;
              })

            Row({ space: 8 }) {
              TextInput({
                text: this.customNameInput,
                placeholder: QmartI18n.t('upd_display_name_ph', this.locale)
              })
                .layoutWeight(1)
                .height(38)
                .fontSize(13)
                .borderRadius(12)
                .backgroundColor(this.darkMode ? '#24262C' : '#F4F5F7')
                .onChange((v: string) => {
                  this.customNameInput = v;
                })
              TextInput({
                text: this.customPrefixInput,
                placeholder: QmartI18n.t('upd_tag_prefix_ph', this.locale)
              })
                .layoutWeight(1)
                .height(38)
                .fontSize(13)
                .borderRadius(12)
                .backgroundColor(this.darkMode ? '#24262C' : '#F4F5F7')
                .onChange((v: string) => {
                  this.customPrefixInput = v;
                })
            }
            .width('100%')

            Row({ space: 8 }) {
              Text(QmartI18n.t('upd_prerelease', this.locale))
                .fontSize(12.5)
                .fontColor(this.darkMode ? '#D1D5DB' : '#4B5563')
              Toggle({ type: ToggleType.Switch, isOn: this.customIncludePre })
                .onChange((isOn: boolean) => {
                  this.customIncludePre = isOn;
                })
              Blank()
              if (this.editingCustomRepoId.length > 0) {
                AppGalleryPillButton({
                  label: QmartI18n.t('common_cancel', this.locale),
                  filled: false,
                  darkMode: this.darkMode,
                  onTap: () => this.cancelEditCustomRepo()
                })
              }
              AppGalleryPillButton({
                label: this.customRepoBusy
                  ? '…'
                  : (this.editingCustomRepoId.length > 0
                    ? QmartI18n.t('oc_save_changes', this.locale)
                    : QmartI18n.t('upd_add_check', this.locale)),
                filled: true,
                darkMode: this.darkMode,
                onTap: () => {
                  void this.submitAddCustomRepo();
                }
              })
            }
            .width('100%')
            .alignItems(VerticalAlign.Center)

            if (this.customRepoError.length > 0) {
              Text(this.customRepoError)
                .fontSize(12)
                .fontColor('#D93025')
                .width('100%')
            }

            if (this.customRepos.length > 0) {
              Scroll() {
                Column({ space: 8 }) {
                  ForEach(this.customRepos, (repo: TrackedCustomRepo) => {
                    Row({ space: 10 }) {
                      Column({ space: 2 }) {
                        Row({ space: 6 }) {
                          Text(repo.mergedAppName || repo.appName || repo.repo)
                            .fontSize(14)
                            .fontWeight(FontWeight.Medium)
                            .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                            .maxLines(1)
                            .textOverflow({ overflow: TextOverflow.Ellipsis })
                            .flexShrink(1)
                            .constraintSize({ minWidth: 0 })
                          if (repo.mergedSlug.length > 0) {
                            Text(QmartI18n.t('oc_auto_merged_badge', this.locale))
                              .fontSize(10)
                              .fontWeight(FontWeight.Medium)
                              .fontColor('#10B981')
                              .backgroundColor(this.darkMode ? '#064E3B' : '#DCFCE7')
                              .borderRadius(6)
                              .padding({ left: 6, right: 6, top: 1, bottom: 1 })
                              .flexShrink(0)
                          }
                        }
                        .width('100%')
                        .alignItems(VerticalAlign.Center)

                        Text(repo.latestVersion.length > 0 ? `${repo.repo} · v${repo.latestVersion}` : repo.repo)
                          .fontSize(11.5)
                          .fontColor(this.darkMode ? '#8E8E93' : '#6B7280')
                          .maxLines(1)
                          .textOverflow({ overflow: TextOverflow.Ellipsis })
                      }
                      .layoutWeight(1)
                      .constraintSize({ minWidth: 0 })
                      .alignItems(HorizontalAlign.Start)

                      Row({ space: 6 }) {
                        Button({ type: ButtonType.Circle, stateEffect: true }) {
                          SymbolGlyph($r('sys.symbol.link'))
                            .fontSize(11)
                            .fontColor([this.darkMode ? '#D1D5DB' : '#4B5563'])
                        }
                        .width(26)
                        .height(26)
                        .backgroundColor(this.darkMode ? '#272B36' : '#EEF1F5')
                        .onClick(() => {
                          void this.copyCustomRepoUrl(repo.repo);
                        })

                        Button({ type: ButtonType.Circle, stateEffect: true }) {
                          SymbolGlyph($r('sys.symbol.square_and_pencil'))
                            .fontSize(11)
                            .fontColor([this.darkMode ? '#60A5FA' : '#2563EB'])
                        }
                        .width(26)
                        .height(26)
                        .backgroundColor(this.darkMode ? '#1E2C45' : '#E8EEFF')
                        .onClick(() => {
                          this.startEditCustomRepo(repo);
                        })

                        Button({ type: ButtonType.Circle, stateEffect: true }) {
                          SymbolGlyph($r('sys.symbol.xmark'))
                            .fontSize(11)
                            .fontColor([this.darkMode ? '#9CA3AF' : '#6B7280'])
                        }
                        .width(26)
                        .height(26)
                        .backgroundColor(this.darkMode ? '#272B36' : '#EEF1F5')
                        .onClick(() => {
                          void this.removeCustomRepo(repo);
                        })

                        AppGalleryPillButton({
                          label: repo.mergedSlug.length > 0
                            ? QmartI18n.t('common_open', this.locale)
                            : 'GitHub',
                          filled: repo.mergedSlug.length > 0,
                          darkMode: this.darkMode,
                          onTap: () => {
                            if (repo.mergedSlug.length > 0) {
                              this.customRepoModalOpen = false;
                              this.openDetail(repo.mergedSlug);
                            } else {
                              this.openExternalUrl(repo.htmlUrl || `https://github.com/${repo.repo}/releases`);
                            }
                          }
                        })
                      }
                      .flexShrink(0)
                    }
                    .width('100%')
                    .padding(10)
                    .backgroundColor(this.darkMode ? '#24262C' : '#F4F5F7')
                    .borderRadius(14)
                  }, (repo: TrackedCustomRepo) =>
                    `oc-custom-${repo.id}-${repo.appName}-${repo.includePrerelease ? 1 : 0}-${repo.latestVersion}-${repo.mergedSlug}-${repo.lastCheckedAt}-${this.locale}`)
                }
                .width('100%')
              }
              .width('100%')
              .constraintSize({ maxHeight: 240 })
              .scrollBar(BarState.Off)
            }
          }
          .width('calc(100% - 36vp)')
          .constraintSize({ maxWidth: 460 })
          .padding(18)
          .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
          .borderRadius(22)
        }
        .width('100%')
        .height('100%')
      }
    }
    .width('100%')
    .height('100%')
    .backgroundColor(this.darkMode ? '#000000' : '#F1F3F5')
  }

  // ==========================================================================
  // Root Page Build
  // ==========================================================================

  build() {
    Column() {
      if (useQmartPcSidebar(this.windowWidth)) {
        Row() {
          QmartPcSidebar({
            isHomePage: true,
            activeTab: this.pcSettingsOpen ? 3 : this.currentTab,
            activePage: this.pcSettingsOpen ? 'settings' : '',
            externalSearchText: this.searchText,
            onSelectTab: (idx: number) => {
              this.pcSettingsOpen = false;
              this.switchTab(idx);
            },
            onSearchTextChange: (val: string) => {
              this.searchText = val;
            },
            onSearchSubmit: (q: string) => {
              this.pcSettingsOpen = false;
              this.searchText = q;
              this.submittedSearchQuery = q;
              this.recordSearchHistory(q);
              this.switchTab(1);
              this.loadApps(true);
            },
            onSearchClear: () => {
              this.searchText = '';
              this.submittedSearchQuery = '';
              this.loadApps(false);
            },
            onSelectCategory: (cat: string) => {
              this.openCategory(cat);
            }
          })
          Column() {
            this.MainContentSurface()
          }
          .layoutWeight(1)
          .height('100%')
          .clip(true)
        }
        .width('100%')
        .height('100%')
      } else {
        this.MainContentSurface()
      }
    }
    .width('100%')
    .height('100%')
    .direction(this.isRtl ? Direction.Rtl : Direction.Ltr)
    .backgroundColor(this.darkMode ? '#000000' : '#F1F3F5')
    .onSizeChange((_old: SizeOptions, size: SizeOptions) => {
      const w = Number(size.width);
      const h = Number(size.height);
      if (w > 200 && Math.abs(w - this.windowWidth) > 2) {
        AppStorage.setOrCreate<number>('windowWidth', w);
      }
      if (h > 200 && Math.abs(h - this.viewportHeight) > 2) {
        this.viewportHeight = h;
      }
      if (h > 200 && Math.abs(h - this.windowHeight) > 2) {
        AppStorage.setOrCreate<number>('windowHeight', h);
      }
    })
  }
}
