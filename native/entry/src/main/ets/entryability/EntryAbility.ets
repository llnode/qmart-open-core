import { UIAbility, Want, AbilityConstant, Configuration, ConfigurationConstant } from '@kit.AbilityKit';
import { window, display } from '@kit.ArkUI';
import { AppearancePreferences } from '../data/AppearancePreferences';
import { AppBackgroundPreferences } from '../data/AppBackgroundPreferences';
import { AppLanguagePreferences } from '../data/AppLanguagePreferences';
import { MaterialPreferences } from '../data/MaterialPreferences';
import { QmartApi } from '../data/QmartApi';
import { QmartAppearance } from '../data/QmartAppearance';
import { QmartI18n } from '../data/QmartI18n';
import { ForegroundIdle } from '../jobs/ForegroundIdle';
import { NotificationOpen } from '../jobs/NotificationOpen';
import { WindowDisplayAdapter } from '../jobs/WindowDisplayAdapter';
import { Palette } from '../theme/Palette';
import { isQmartPc2in1Device, QMART_PC_DECOR_HEIGHT } from '../components/QmartPcSidebar';

const BARS_LIGHT: window.SystemBarProperties = {
  statusBarColor: '#00000000',
  statusBarContentColor: '#17213A',
  navigationBarColor: '#00000000',
  navigationBarContentColor: '#17213A'
};
const BARS_DARK: window.SystemBarProperties = {
  statusBarColor: '#00000000',
  statusBarContentColor: '#EAF0F7',
  navigationBarColor: '#00000000',
  navigationBarContentColor: '#EAF0F7'
};

/**
 * Main HarmonyOS UIAbility entrypoint for Qmart Open Core.
 *
 * Startup responsibilities:
 *   1. Restore configured catalog base URL (`QmartApi.loadBaseUrl`), appearance,
 *      Liquid Glass preference, 24-language i18n pack, and optional developer session
 *      BEFORE loading `pages/QmartHome` so the first frame renders without flicker.
 *   2. Delegate all window resize / avoid-area / multi-display listeners to
 *      `WindowDisplayAdapter` (single listener owner — no duplicate callbacks).
 *   3. Route incoming `qmart-opencore://` and catalog web deep links safely via
 *      `NotificationOpen`.
 */
export default class EntryAbility extends UIAbility {
  private mainWindow?: window.Window;
  private backgroundWindow?: window.Window;
  private backgroundColor: string = '';
  private contentReady: boolean = false;
  private baseUrlLoaded: boolean = false;
  private inConfigUpdate: boolean = false;
  private pendingColdStartWant?: Want = undefined;
  private appearanceTail: Promise<void> = Promise.resolve();
  private onAppearanceChanged = (): void => { this.applyAppearance(); };

  private syncStatusBarInset(size?: window.Size): void {
    const mainWindow = this.mainWindow;
    if (!mainWindow) return;
    try {
      const system = mainWindow.getWindowAvoidArea(window.AvoidAreaType.TYPE_SYSTEM);
      const cutout = mainWindow.getWindowAvoidArea(window.AvoidAreaType.TYPE_CUTOUT);
      const indicator = mainWindow.getWindowAvoidArea(window.AvoidAreaType.TYPE_NAVIGATION_INDICATOR);
      const top = Math.max(system.topRect.height, cutout.topRect.height);
      const properties = mainWindow.getWindowProperties();
      let screen: display.Display | undefined = undefined;
      try {
        screen = display.getDisplayByIdSync(properties.displayId);
      } catch (_) {
        try {
          screen = display.getDefaultDisplaySync();
        } catch (__) {
          screen = undefined;
        }
      }
      const density = screen ? screen.densityPixels : 0;
      if (!Number.isFinite(density) || density <= 0) return;
      const inset = top / density;
      if (AppStorage.get<number>('statusBarInset') !== inset) {
        AppStorage.setOrCreate<number>('statusBarInset', inset);
      }
      const bottom = Math.max(
        system.bottomRect?.height ?? 0,
        cutout.bottomRect?.height ?? 0,
        indicator.bottomRect?.height ?? 0
      ) / density;
      if (AppStorage.get<number>('navigationBottomInset') !== bottom) {
        AppStorage.setOrCreate<number>('navigationBottomInset', bottom);
      }
      const width = (size?.width ?? properties.windowRect?.width ?? 0) / density;
      const height = (size?.height ?? properties.windowRect?.height ?? 0) / density;
      if (Number.isFinite(width) && width > 0 && AppStorage.get<number>('windowWidth') !== width) {
        AppStorage.setOrCreate<number>('windowWidth', width);
      }
      if (Number.isFinite(height) && height > 0 && AppStorage.get<number>('windowHeight') !== height) {
        AppStorage.setOrCreate<number>('windowHeight', height);
      }
    } catch (_) {
      // keep previous insets during transient window transitions
    }
  }

  private isDark(): boolean {
    const mode = AppStorage.get<string>('appearanceMode') ?? 'system';
    return mode === 'dark' || (mode === 'system' &&
      this.context.config.colorMode === ConfigurationConstant.ColorMode.COLOR_MODE_DARK);
  }

  private sameBarColor(value: string | undefined, expected: string | undefined): boolean {
    const actual = (value ?? '').toLowerCase();
    const wanted = (expected ?? '').toLowerCase();
    return (actual.length === 7 ? '#ff' + actual.substring(1) : actual) ===
      (wanted.length === 7 ? '#ff' + wanted.substring(1) : wanted);
  }

  private systemBarsMatch(mainWindow: window.Window, bars: window.SystemBarProperties): boolean {
    try {
      const current = mainWindow.getWindowSystemBarProperties();
      return this.sameBarColor(current.statusBarColor, bars.statusBarColor) &&
        this.sameBarColor(current.statusBarContentColor, bars.statusBarContentColor) &&
        this.sameBarColor(current.navigationBarColor, bars.navigationBarColor) &&
        this.sameBarColor(current.navigationBarContentColor, bars.navigationBarContentColor);
    } catch (_) { return false; }
  }

  private applyAppearance(): Promise<void> {
    try {
      const dark = this.isDark();
      if (AppStorage.get<boolean>('darkMode') !== dark) AppStorage.setOrCreate<boolean>('darkMode', dark);
      const mainWindow = this.mainWindow;
      if (!mainWindow) return Promise.resolve();
      try {
        const background = Palette.forMode(dark).bg;
        if (this.contentReady && (this.backgroundWindow !== mainWindow || this.backgroundColor !== background)) {
          mainWindow.setWindowBackgroundColor(background);
          this.backgroundWindow = mainWindow;
          this.backgroundColor = background;
        }
      } catch (error) {
        console.warn('Unable to apply window background: ' + JSON.stringify(error));
      }
      const apply = this.appearanceTail.then(async (): Promise<void> => {
        if (this.mainWindow !== mainWindow) return;
        const bars = this.isDark() ? BARS_DARK : BARS_LIGHT;
        if (this.systemBarsMatch(mainWindow, bars)) return;
        await mainWindow.setSpecificSystemBarEnabled('navigation', true).catch(() => {});
        await mainWindow.setSpecificSystemBarEnabled('navigationIndicator', true).catch(() => {});
        await mainWindow.setWindowSystemBarProperties(bars);
      });
      this.appearanceTail = apply.catch((error: Error) => {
        console.warn('Unable to apply transparent system bars: ' + JSON.stringify(error));
      });
      return this.appearanceTail;
    } catch (error) {
      console.warn('Unable to apply appearance: ' + JSON.stringify(error));
      return Promise.resolve();
    }
  }

  onCreate(want: Want, _launchParam: AbilityConstant.LaunchParam): void {
    this.context.eventHub.on('appearance-changed', this.onAppearanceChanged);
    // Stash cold-start Want until QmartApi.loadBaseUrl() completes so custom self-hosted
    // catalog web deep links match the configured base host rather than the default host.
    this.pendingColdStartWant = want;
  }

  onNewWant(want: Want, _launchParam: AbilityConstant.LaunchParam): void {
    WindowDisplayAdapter.scheduleRefresh(true);
    if (!this.baseUrlLoaded) {
      this.pendingColdStartWant = want;
      return;
    }
    if (NotificationOpen.receive(want)) {
      if (this.contentReady && this.mainWindow) {
        NotificationOpen.configure(this.mainWindow.getUIContext());
        NotificationOpen.openPending();
      }
    }
  }

  private loadLanguage(): Promise<void> {
    try {
      const task = AppLanguagePreferences.load(this.context);
      return task === undefined ? Promise.resolve() : task.catch(() => {});
    } catch (_) {
      return Promise.resolve();
    }
  }

  onWindowStageRestore(windowStage: window.WindowStage): void {
    this.onWindowStageCreate(windowStage);
  }

  onWindowStageCreate(windowStage: window.WindowStage): void {
    AppStorage.setOrCreate<boolean>('qmartForeground', true);
    const mainWindow = windowStage.getMainWindowSync();
    this.mainWindow = mainWindow;
    if (isQmartPc2in1Device()) {
      try {
        mainWindow.setWindowDecorVisible(false);
        mainWindow.setWindowDecorHeight(QMART_PC_DECOR_HEIGHT);
      } catch (decorErr) {
        console.warn('Unable to apply PC immersive window decor: ' + JSON.stringify(decorErr));
      }
    }
    Promise.all([
      mainWindow.setWindowLayoutFullScreen(true).catch((error: Error) => {
        console.warn('Unable to enable full-screen layout: ' + JSON.stringify(error));
      }),
      WindowDisplayAdapter.attach(mainWindow, (size?: window.Size) => this.syncStatusBarInset(size)).catch((error: Error) => {
        console.warn('Unable to attach window display adapter: ' + JSON.stringify(error));
      })
    ]).then(() => Promise.all([
      AppearancePreferences.load(this.context).catch(() => {}),
      MaterialPreferences.load(this.context).catch(() => {}),
      this.loadLanguage().then(() => QmartI18n.load(this.context).catch(() => {})),
      QmartAppearance.load(this.context).catch(() => {}),
      QmartApi.loadBaseUrl(this.context)
        .catch(() => {})
        .then(() => {
          this.baseUrlLoaded = true;
          if (this.pendingColdStartWant) {
            const pendingWant = this.pendingColdStartWant;
            this.pendingColdStartWant = undefined;
            NotificationOpen.receive(pendingWant);
          }
          return QmartApi.restoreDevSession(this.context).catch(() => undefined);
        }),
      AppBackgroundPreferences.load(this.context).catch(() => {})
    ])).then(() => this.applyAppearance().catch(() => {}))
      .catch((error: Error) => {
        console.warn('Startup init warning: ' + JSON.stringify(error));
      })
      .then(() => {
        if (this.mainWindow !== mainWindow) return;
        this.syncStatusBarInset();
        windowStage.loadContent('pages/QmartHome', (error) => {
          if (error.code) {
            console.warn('Unable to load home page: ' + JSON.stringify(error));
            return;
          }
          if (this.mainWindow !== mainWindow) return;
          this.contentReady = true;
          this.applyAppearance();
          this.syncStatusBarInset();
          WindowDisplayAdapter.scheduleRefresh(true);
          NotificationOpen.configure(mainWindow.getUIContext());
          NotificationOpen.openPending();
        });
      });
  }

  onWindowStageDestroy(): void {
    WindowDisplayAdapter.detach();
    NotificationOpen.suspendRouting();
    this.mainWindow = undefined;
    this.backgroundWindow = undefined;
    this.backgroundColor = '';
    this.contentReady = false;
  }

  onConfigurationUpdate(config: Configuration): void {
    if (this.inConfigUpdate) {
      return;
    }
    this.inConfigUpdate = true;
    try {
      this.context.config = config;
      QmartI18n.refreshOnSystemLanguageChange();
      this.applyAppearance();
      this.syncStatusBarInset();
      WindowDisplayAdapter.scheduleRefresh(false);
    } finally {
      this.inConfigUpdate = false;
    }
  }

  onForeground(): void {
    AppStorage.setOrCreate<boolean>('qmartForeground', true);
    const fgTick = AppStorage.get<number>('qmartForegroundTick') ?? 0;
    AppStorage.setOrCreate<number>('qmartForegroundTick', fgTick + 1);
    ForegroundIdle.onForeground();
    this.applyAppearance();
    this.syncStatusBarInset();
    WindowDisplayAdapter.scheduleRefresh(true);
  }

  onBackground(): void {
    AppStorage.setOrCreate<boolean>('qmartForeground', false);
    ForegroundIdle.onBackground();
  }

  onDestroy(): void {
    WindowDisplayAdapter.detach();
    this.context.eventHub.off('appearance-changed', this.onAppearanceChanged);
  }
}
