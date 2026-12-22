import { common, bundleManager } from '@kit.AbilityKit';
import { promptAction } from '@kit.ArkUI';
import { util } from '@kit.ArkTS';
import { AppBackground, AppBackgroundPreferences } from '../data/AppBackgroundPreferences';
import { MaterialMode, MaterialPreferences } from '../data/MaterialPreferences';
import { OpenCoreStoreActions } from '../data/OpenCoreStoreActions';
import { SettingsCache } from '../data/SettingsCache';
import { errorText } from '../jobs/ErrorText';
import { ForegroundIdle } from '../jobs/ForegroundIdle';
import { Palette } from '../theme/Palette';
import { StoreLayout } from '../theme/StoreDesign';
import { StorePageMotion } from '../theme/StorePageMotion';
import { AppBackgroundDialog } from '../components/AppBackgroundDialog';
import { AppThemeBackground } from '../components/AppThemeBackground';
import { QmartIconPicker, findQmartIconById } from '../components/QmartIconPicker';
import { QmartGlassButton } from '../components/QmartGlassButton';
import { isQmartPc2in1Device, QMART_PC_DECOR_RIGHT_INSET, QmartPcShell, safeQmartBack } from '../components/QmartPcSidebar';
import { QmartStatusBarBlurOverlay } from '../components/QmartTopBlur';
import { UpdatePushDialog } from '../components/UpdatePushDialog';
import { I18n } from '../data/I18n';
import {
  QMART_ACCENT_PRESETS,
  QMART_DEFAULT_ACCENT,
  QMART_DEFAULT_FULL_HD_IMAGES,
  QMART_DEFAULT_HIDE_DEVELOPER_TAB,
  QMART_DEFAULT_MATERIAL_INDEX,
  QMART_DEFAULT_TAB_HEIGHT,
  QMART_TAB_HEIGHTS,
  QmartAccentPreset,
  QmartAppearance
} from '../data/QmartAppearance';
import { QMART_LANGUAGES, QmartI18n, QmartLanguageOption } from '../data/QmartI18n';
import { QMART_DEFAULT_BASE_URL, QmartApi, QmartLatestSelfRelease } from '../data/QmartApi';
import { QmartUpdateService } from '../data/QmartUpdateService';
import { WindowDisplayAdapter } from '../jobs/WindowDisplayAdapter';

interface SettingsPageHooks {
  show?: () => void;
  hide?: () => void;
  back?: () => boolean;
}

const settingsPageHooks: SettingsPageHooks = {};

/**
 * Qmart Open Core — Native Settings Content (reusable standalone & embedded PC/2in1 pane).
 *
 * Groups appearance, 24-language localization, opt-in update push configuration,
 * cache management, anonymous telemetry opt-out, dynamic legal links (derived from
 * the active catalog server URL), open-source license attributions (read from
 * `rawfile/licenses/`), and configurable self-hosted catalog server URL.
 */
@Component
export struct QmartSettingsContent {
  @Prop embedded: boolean = false;
  @Prop splitPane: boolean = false;
  @Prop bottomPadding: number = 0;
  @Prop @Watch('onSplitResetSignal') resetSignal: number = 0;
  registerBackHandler?: (fn?: () => boolean) => void = undefined;
  @StorageProp('darkMode') private darkMode: boolean = false;
  @StorageProp('appBackground') private themeState: AppBackground = new AppBackground();
  @StorageProp('materialMode') private materialMode: string = 'adaptive';
  @StorageProp('statusBarInset') private statusInset: number = 38;
  @StorageProp('windowWidth') private windowWidth: number = 412;
  @StorageProp('windowHeight') private windowHeight: number = 820;
  @StorageProp('navigationBottomInset') private navigationBottomInset: number = 20;

  // Qmart Open Core Appearance, Server & i18n storage bindings
  @StorageProp('qmartLocale') private locale: string = 'zh-Hans';
  @StorageProp('qmartLocaleChoice') private localeChoice: string = 'system';
  @StorageProp('appLanguage') private appLanguage: string = 'zh';
  @StorageProp('qmartRtl') private isRtl: boolean = false;
  @StorageProp('qmartBaseUrl') private configuredBaseUrl: string = QMART_DEFAULT_BASE_URL;
  @StorageProp('qmartTabHeight') private tabHeight: number = QMART_DEFAULT_TAB_HEIGHT;
  @StorageProp('qmartTabMaterial') private tabMaterialIndex: number = QMART_DEFAULT_MATERIAL_INDEX;
  @StorageProp('qmartAccent') private accentColor: string = QMART_DEFAULT_ACCENT;
  @StorageProp('qmartFullHdImages') private fullHdImages: boolean = QMART_DEFAULT_FULL_HD_IMAGES;
  @StorageProp('qmartHideDeveloperTab') private hideDeveloperTab: boolean = QMART_DEFAULT_HIDE_DEVELOPER_TAB;
  @StorageProp('qmartSelectedIconId') private selectedIconId: string = '';
  @StorageProp('qmartSelfUpdateAvailable') private selfUpdateAvailable: boolean = false;
  @StorageProp('qmartSelfUpdateVersion') private selfUpdateVersion: string = '';
  @StorageProp('qmartBigScreenLandscape') private bigScreenLandscape: boolean = false;
  @StorageProp('qmartExternalCastDetected') private externalCastDetected: boolean = false;

  private backgroundDialog?: CustomDialogController;
  @State private viewportHeight: number = 820;
  @State private materialMenuOpen: boolean = false;
  @State private languagePickerOpen: boolean = false;
  @State private updatePushOpen: boolean = false;
  @State private licensesDialogOpen: boolean = false;
  @State private licensesLoading: boolean = false;
  @State private octiconsLicenseText: string = '';
  @State private meshLicenseText: string = '';
  @State private serverUrlDialogOpen: boolean = false;
  @State private serverUrlDraft: string = '';
  @State private serverUrlError: string = '';
  @State private serverUrlBusy: boolean = false;
  @State private languageBusy: boolean = false;
  @State private materialBusy: boolean = false;
  @State private visible: boolean = true;
  @State private cacheBusy: boolean = false;
  @State private cacheReading: boolean = true;
  @State private cacheSize: number = 0;
  @State private version: string = '1.0.52';
  @State private versionCode: string = '1005200';

  // GitHub release check state (opens GitHub Releases in browser only)
  @State private checkingSelfUpdate: boolean = false;
  @State private selfUpdateDialogOpen: boolean = false;
  @State private selfHasUpdate: boolean = false;
  @State private latestSelfInfo: QmartLatestSelfRelease | undefined = undefined;

  @State private telemetryEnabled: boolean = true;
  @State private telemetryBusy: boolean = false;
  private disposed: boolean = false;
  private returning: boolean = false;
  private languageChanged: boolean = false;
  private backTimer: number = -1;

  private colors(): Palette {
    return Palette.forMode(this.darkMode);
  }

  private cardSurface(): string {
    return Palette.containerPaint(this.colors().surface, this.themeState.containerOpacity);
  }

  private ctx(): common.UIAbilityContext {
    return this.getUIContext().getHostContext() as common.UIAbilityContext;
  }

  aboutToAppear(): void {
    this.disposed = false;
    if (this.splitPane && this.registerBackHandler) {
      this.registerBackHandler(() => this.handleSplitPaneBack());
    } else if (!this.embedded) {
      settingsPageHooks.show = () => this.handlePageShow();
      settingsPageHooks.hide = () => this.handlePageHide();
      settingsPageHooks.back = () => this.handleBackPress();
    }
    this.readCache();
    QmartApi.isTelemetryEnabled(this.ctx())
      .then((enabled: boolean) => {
        if (!this.disposed) {
          this.telemetryEnabled = enabled;
        }
      })
      .catch(() => {});
    bundleManager.getBundleInfoForSelf(bundleManager.BundleFlag.GET_BUNDLE_INFO_DEFAULT)
      .then((info: bundleManager.BundleInfo) => {
        if (!this.disposed) {
          this.version = info.versionName;
          this.versionCode = String(info.versionCode);
          if (AppStorage.get<boolean>('qmartSelfUpdateAvailable') === true) {
            const selfVer = AppStorage.get<string>('qmartSelfUpdateVersion') ?? '';
            if (!QmartUpdateService.isNewerVersion(selfVer, 0, info.versionName, info.versionCode)) {
              AppStorage.setOrCreate<boolean>('qmartSelfUpdateAvailable', false);
              AppStorage.setOrCreate<string>('qmartSelfUpdateVersion', '');
            }
          }
        }
      })
      .catch(() => {});
  }

  aboutToDisappear(): void {
    this.backgroundDialog?.close();
    this.languagePickerOpen = false;
    this.updatePushOpen = false;
    this.licensesDialogOpen = false;
    this.serverUrlDialogOpen = false;
    this.selfUpdateDialogOpen = false;
    this.materialMenuOpen = false;
    this.disposed = true;
    this.visible = false;
    if (this.splitPane && this.registerBackHandler) {
      this.registerBackHandler(undefined);
    } else if (!this.embedded) {
      settingsPageHooks.show = undefined;
      settingsPageHooks.hide = undefined;
      settingsPageHooks.back = undefined;
    }
    if (this.backTimer !== -1) {
      clearTimeout(this.backTimer);
    }
  }

  private handlePageShow(): void {
    if (!this.disposed && !this.returning) {
      this.visible = true;
    }
  }

  private handlePageHide(): void {
    this.visible = false;
    this.materialMenuOpen = false;
  }

  private handleBackPress(): boolean {
    if (this.licensesDialogOpen) {
      this.licensesDialogOpen = false;
      return true;
    }
    if (this.serverUrlDialogOpen) {
      this.serverUrlDialogOpen = false;
      return true;
    }
    if (this.updatePushOpen) {
      this.updatePushOpen = false;
      return true;
    }
    if (this.selfUpdateDialogOpen) {
      this.selfUpdateDialogOpen = false;
      return true;
    }
    if (this.languagePickerOpen) {
      this.languagePickerOpen = false;
      return true;
    }
    if (StorePageMotion.dismissDevicePanel?.()) {
      return true;
    }
    this.back();
    return true;
  }

  private back(): void {
    if (this.materialMenuOpen) {
      this.materialMenuOpen = false;
      return;
    }
    if (this.disposed || this.returning) {
      return;
    }
    this.returning = true;
    this.visible = false;
    StorePageMotion.prepare();
    if (this.languageChanged) {
      const uiRouter = this.getUIContext().getRouter();
      uiRouter.clear();
      uiRouter.replaceUrl({ url: 'pages/QmartHome' }).catch(() => {});
      return;
    }
    this.backTimer = setTimeout(() => {
      if (!this.disposed) {
        safeQmartBack(this.getUIContext());
      }
    }, 32);
  }

  private chooseBackground(): void {
    if (this.backgroundDialog) {
      return;
    }
    this.backgroundDialog = new CustomDialogController({
      builder: AppBackgroundDialog({}),
      alignment: DialogAlignment.Center,
      customStyle: true,
      autoCancel: true,
      onDidDisappear: () => {
        this.backgroundDialog = undefined;
      }
    });
    this.backgroundDialog.open();
  }

  private async readRawLicense(path: string): Promise<string> {
    try {
      const bytes = await this.ctx().resourceManager.getRawFileContent(path);
      const decoder = util.TextDecoder.create('utf-8', { ignoreBOM: true });
      return decoder.decodeToString(bytes).trim();
    } catch (err) {
      return errorText(err);
    }
  }

  private async openLicensesModal(): Promise<void> {
    this.licensesDialogOpen = true;
    if (this.octiconsLicenseText.length > 0 && this.meshLicenseText.length > 0) {
      return;
    }
    this.licensesLoading = true;
    try {
      const results = await Promise.all([
        this.readRawLicense('licenses/octicons.txt'),
        this.readRawLicense('licenses/mesh-gradient-generator.txt')
      ]);
      if (!this.disposed) {
        this.octiconsLicenseText = results[0];
        this.meshLicenseText = results[1];
      }
    } finally {
      if (!this.disposed) {
        this.licensesLoading = false;
      }
    }
  }

  private openServerUrlModal(): void {
    this.serverUrlDraft = QmartApi.getBaseUrl();
    this.serverUrlError = '';
    this.serverUrlDialogOpen = true;
  }

  private async handleSaveServerUrl(): Promise<void> {
    if (this.serverUrlBusy) {
      return;
    }
    this.serverUrlBusy = true;
    this.serverUrlError = '';
    try {
      const ok = await QmartApi.saveBaseUrl(this.ctx(), this.serverUrlDraft);
      if (this.disposed) {
        return;
      }
      if (!ok) {
        this.serverUrlError = QmartI18n.t('oc_server_url_invalid', this.locale);
        return;
      }
      this.serverUrlDialogOpen = false;
      this.languageChanged = true; // Reload home cleanly against the newly configured catalog server
      promptAction.showToast({
        message: QmartI18n.tpf('oc_server_url_updated', this.locale, QmartApi.getBaseHost())
      });
    } catch (err) {
      if (!this.disposed) {
        this.serverUrlError = errorText(err);
      }
    } finally {
      if (!this.disposed) {
        this.serverUrlBusy = false;
      }
    }
  }

  private async handleResetServerUrl(): Promise<void> {
    if (this.serverUrlBusy) {
      return;
    }
    this.serverUrlBusy = true;
    this.serverUrlError = '';
    try {
      await QmartApi.resetBaseUrl(this.ctx());
      if (this.disposed) {
        return;
      }
      this.serverUrlDraft = QmartApi.getBaseUrl();
      this.serverUrlDialogOpen = false;
      this.languageChanged = true;
      promptAction.showToast({
        message: QmartI18n.tpf('oc_server_url_restored', this.locale, QmartApi.getBaseHost())
      });
    } catch (err) {
      if (!this.disposed) {
        this.serverUrlError = errorText(err);
      }
    } finally {
      if (!this.disposed) {
        this.serverUrlBusy = false;
      }
    }
  }

  private async selectMaterial(mode: MaterialMode): Promise<void> {
    this.materialMenuOpen = false;
    if (this.materialBusy || mode === this.materialMode) {
      return;
    }
    this.materialBusy = true;
    try {
      await MaterialPreferences.save(this.ctx(), mode);
    } catch (error) {
      if (!this.disposed) {
        promptAction.showToast({ message: errorText(error) });
      }
    } finally {
      if (!this.disposed) {
        this.materialBusy = false;
      }
    }
  }

  private async selectQmartLanguage(code: string): Promise<void> {
    if (this.languageBusy) {
      return;
    }
    this.languageBusy = true;
    try {
      await QmartI18n.save(this.ctx(), code);
      this.languageChanged = true;
      this.languagePickerOpen = false;
      if (!this.disposed) {
        promptAction.showToast({
          message: `${QmartI18n.t('language', QmartI18n.currentLocale())}: ${QmartI18n.languageName(QmartI18n.currentChoice())}`
        });
      }
    } catch (err) {
      if (!this.disposed) {
        promptAction.showToast({ message: errorText(err) });
      }
    } finally {
      if (!this.disposed) {
        this.languageBusy = false;
      }
    }
  }

  private async handleCheckSelfUpdate(): Promise<void> {
    if (this.checkingSelfUpdate) {
      return;
    }
    this.checkingSelfUpdate = true;
    try {
      const res = await QmartUpdateService.checkSelfUpdate(this.ctx(), true);
      if (this.disposed) {
        return;
      }
      if (!res || !res.latest) {
        promptAction.showToast({ message: QmartI18n.t('self_update_server_err', this.locale) });
        return;
      }
      this.latestSelfInfo = res.latest;
      this.selfHasUpdate = res.hasUpdate;
      this.selfUpdateDialogOpen = true;
    } catch (err) {
      if (!this.disposed) {
        promptAction.showToast({ message: QmartI18n.tf('self_update_check_failed', { 'err': errorText(err) }, this.locale) });
      }
    } finally {
      if (!this.disposed) {
        this.checkingSelfUpdate = false;
      }
    }
  }

  private async readCache(): Promise<void> {
    const size = await SettingsCache.size(this.ctx());
    if (!this.disposed) {
      this.cacheSize = size;
      this.cacheReading = false;
    }
  }

  private async cleanCache(): Promise<void> {
    if (this.cacheBusy) {
      return;
    }
    this.cacheBusy = true;
    const context = this.ctx();
    try {
      const before = await SettingsCache.size(context);
      await SettingsCache.clean(context);
      const after = await SettingsCache.size(context);
      if (!this.disposed) {
        this.cacheSize = after;
        const remaining = after > 0
          ? QmartI18n.tf('settings_cache_remaining', { 'size': SettingsCache.format(after) }, this.locale)
          : '';
        promptAction.showToast({
          message: before > after
            ? QmartI18n.tf('settings_cache_reduced', { 'freed': SettingsCache.format(before - after) }, this.locale) + remaining
            : (after > 0
              ? QmartI18n.tf('settings_cache_cleaned', { 'size': SettingsCache.format(after) }, this.locale)
              : QmartI18n.t('settings_cache_none', this.locale))
        });
      }
    } catch (error) {
      if (!this.disposed) {
        promptAction.showToast({ message: errorText(error) });
      }
    } finally {
      if (!this.disposed) {
        this.cacheBusy = false;
      }
    }
  }

  private async changeTelemetry(enabled: boolean): Promise<void> {
    if (this.telemetryBusy || enabled === this.telemetryEnabled) {
      return;
    }
    const prev = this.telemetryEnabled;
    this.telemetryBusy = true;
    this.telemetryEnabled = enabled;
    try {
      const res = await QmartApi.setTelemetryEnabled(this.ctx(), enabled);
      if (this.disposed) {
        return;
      }
      if (!res.ok || !res.saved) {
        this.telemetryEnabled = prev;
        promptAction.showToast({
          message: QmartI18n.t('oc_telemetry_save_err', this.locale)
        });
        return;
      }
      if (enabled) {
        if (!res.pendingRetry) {
          promptAction.showToast({
            message: QmartI18n.t('set_tel_on', this.locale)
          });
        } else {
          promptAction.showToast({
            message: QmartI18n.t('oc_telemetry_on_offline', this.locale)
          });
        }
      } else if (!res.pendingRetry) {
        promptAction.showToast({
          message: QmartI18n.t('set_tel_off', this.locale)
        });
      } else {
        promptAction.showToast({
          message: QmartI18n.t('oc_telemetry_off_offline', this.locale)
        });
      }
    } catch (_) {
      if (!this.disposed) {
        this.telemetryEnabled = prev;
      }
    } finally {
      if (!this.disposed) {
        this.telemetryBusy = false;
      }
    }
  }

  private async openExternalLegalUrl(url: string): Promise<void> {
    if (!OpenCoreStoreActions.isAllowedExternalUrl(url)) {
      promptAction.showToast({
        message: QmartI18n.t('oc_https_only', this.locale)
      });
      return;
    }
    try {
      await this.ctx().startAbility({
        action: 'ohos.want.action.viewData',
        entities: ['entity.system.browsable'],
        uri: url
      });
    } catch (error) {
      if (!this.disposed) {
        promptAction.showToast({ message: errorText(error) });
      }
    }
  }

  private lightIntensityLabel(mode: string): string {
    if (mode === 'strong') {
      return QmartI18n.t('settings_light_strong', this.locale);
    }
    if (mode === 'balanced') {
      return QmartI18n.t('settings_light_balanced', this.locale);
    }
    if (mode === 'weak') {
      return QmartI18n.t('settings_light_weak', this.locale);
    }
    if (mode === 'off') {
      return QmartI18n.t('settings_light_off', this.locale);
    }
    return QmartI18n.t('settings_light_auto', this.locale);
  }

  private themeBgLabel(theme: string): string {
    if (theme === 'fog') {
      return QmartI18n.t('settings_theme_fog', this.locale);
    }
    if (theme === 'fern') {
      return QmartI18n.t('settings_theme_fern', this.locale);
    }
    if (theme === 'violet') {
      return QmartI18n.t('settings_theme_violet', this.locale);
    }
    if (theme === 'photo') {
      return QmartI18n.t('settings_theme_photo', this.locale);
    }
    return QmartI18n.t('settings_theme_default', this.locale);
  }

  @Builder
  private SectionLabel(title: string) {
    Text(title)
      .fontSize(13)
      .fontWeight(FontWeight.Medium)
      .fontColor(this.colors().textSecondary)
      .width('100%')
      .padding({ left: 8, bottom: 2 })
  }

  @Builder
  private RowIconBadge(symbol: Resource, bgHex: string) {
    Column() {
      SymbolGlyph(symbol)
        .fontSize(16)
        .fontColor([Color.White])
    }
    .width(30)
    .height(30)
    .borderRadius(9)
    .backgroundColor(bgHex)
    .justifyContent(FlexAlign.Center)
    .alignItems(HorizontalAlign.Center)
  }

  @Builder
  private AppearanceGroup() {
    Column({ space: 0 }) {
      // 1. App Icon Picker (moved cleanly from Me tab into Settings -> Appearance!)
      QmartIconPicker({ embedded: true })

      Divider().strokeWidth(0.5).color(this.colors().border).margin({ left: 16, right: 16 })

      // 2. Floating Bottom Tab Height: 48 / 56 (default) / 64 vp
      Column({ space: 10 }) {
        Row() {
          this.RowIconBadge($r('sys.symbol.rectangle_split_3x1'), '#0A59F7')
          Text(QmartI18n.t('tab_height', this.locale))
            .fontSize(15.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.colors().text)
            .layoutWeight(1)
            .margin({ left: 12 })
          Text(`${this.tabHeight} vp`)
            .fontSize(13)
            .fontColor(this.colors().textSecondary)
        }
        .width('100%')

        Row({ space: 8 }) {
          ForEach(QMART_TAB_HEIGHTS, (h: number) => {
            Row() {
              QmartGlassButton({
                label: h === 56 ? QmartI18n.t('settings_default_height', this.locale) : `${h}vp`,
                filled: this.tabHeight === h,
                fillWidth: true,
                buttonHeight: 36,
                fontSize: 13,
                onTap: () => {
                  QmartAppearance.saveTabHeight(this.ctx(), h);
                }
              })
            }.layoutWeight(1)
          }, (h: number) => `tab-h-${h}`)
        }
        .width('100%')
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 14, bottom: 14 })

      Divider().strokeWidth(0.5).color(this.colors().border).margin({ left: 16, right: 16 })

      // 3. Liquid Glass Material Thickness (0..4)
      Column({ space: 10 }) {
        Row() {
          this.RowIconBadge($r('sys.symbol.star_fill'), '#7C3AED')
          Text(QmartI18n.t('liquid_glass', this.locale))
            .fontSize(15.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.colors().text)
            .layoutWeight(1)
            .margin({ left: 12 })
          Text(QmartAppearance.materialLabel(this.tabMaterialIndex, this.locale))
            .fontSize(13)
            .fontColor(this.colors().textSecondary)
        }
        .width('100%')

        Scroll() {
          Row({ space: 8 }) {
            ForEach([0, 1, 2, 3, 4], (idx: number) => {
              QmartGlassButton({
                label: QmartAppearance.materialLabel(idx, this.locale),
                filled: this.tabMaterialIndex === idx,
                buttonHeight: 34,
                fontSize: 12.5,
                onTap: () => {
                  QmartAppearance.saveTabMaterial(this.ctx(), idx);
                }
              })
            }, (idx: number) => `mat-${idx}`)
          }
        }
        .align(Alignment.TopStart)
        .scrollable(ScrollDirection.Horizontal)
        .scrollBar(BarState.Off)
        .width('100%')
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 14, bottom: 14 })

      Divider().strokeWidth(0.5).color(this.colors().border).margin({ left: 16, right: 16 })

      // 4. Immersive Light Intensity (MaterialPreferences)
      Row({ space: 12 }) {
        this.RowIconBadge($r('sys.symbol.sun_max'), '#F59E0B')
        Text(QmartI18n.t('settings_light_intensity', this.locale))
          .fontSize(15.5)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.colors().text)
          .layoutWeight(1)
        Row() {
          QmartGlassButton({
            label: this.lightIntensityLabel(this.materialMode),
            buttonHeight: 34,
            fontSize: 13,
            enabledState: !this.materialBusy,
            onTap: () => {
              this.materialMenuOpen = !this.materialMenuOpen;
            }
          })
        }
        .bindMenu(
          this.materialMenuOpen,
          [
            { value: QmartI18n.t('settings_light_auto', this.locale), action: () => this.selectMaterial('adaptive') },
            { value: QmartI18n.t('settings_light_strong', this.locale), action: () => this.selectMaterial('strong') },
            { value: QmartI18n.t('settings_light_balanced', this.locale), action: () => this.selectMaterial('balanced') },
            { value: QmartI18n.t('settings_light_weak', this.locale), action: () => this.selectMaterial('weak') },
            { value: QmartI18n.t('settings_light_off', this.locale), action: () => this.selectMaterial('off') }
          ],
          {
            placement: Placement.BottomRight,
            backgroundColor: this.colors().surface,
            backgroundBlurStyle: BlurStyle.NONE,
            borderRadius: 12,
            onDisappear: () => {
              this.materialMenuOpen = false;
            }
          }
        )
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })

      Divider().strokeWidth(0.5).color(this.colors().border).margin({ left: 16, right: 16 })

      // 4b. Car / HiCar / HarmonyOS Space / External Display Big-Screen Landscape Mode
      Row({ space: 12 }) {
        this.RowIconBadge($r('sys.symbol.display'), '#0EA5E9')
        Column({ space: 2 }) {
          Text(I18n.t('大屏 / 车机横屏模式'))
            .fontSize(15.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.colors().text)
          Text(
            this.bigScreenLandscape
              ? I18n.t('已开启横屏大屏视图（自动适配平板 / PC 排版）')
              : (this.externalCastDetected
                ? I18n.t('已检测到投屏或外接大屏，可随时切换')
                : I18n.t('车机、HiCar、外接屏与鸿蒙座舱自动切换，也可手动开启'))
          )
            .fontSize(12)
            .fontColor(this.colors().textSecondary)
            .maxLines(2)
        }
        .layoutWeight(1)
        .alignItems(HorizontalAlign.Start)

        QmartGlassButton({
          label: this.bigScreenLandscape ? I18n.t('退出横屏') : I18n.t('开启横屏'),
          filled: this.bigScreenLandscape,
          buttonHeight: 34,
          fontSize: 13,
          onTap: () => {
            WindowDisplayAdapter.toggleBigScreenLandscape();
          }
        })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })

      Divider().strokeWidth(0.5).color(this.colors().border).margin({ left: 16, right: 16 })

      // 5. Accent Color Swatches (Qyx style!)
      Column({ space: 10 }) {
        Row() {
          this.RowIconBadge($r('sys.symbol.paintpalette'), this.accentColor)
          Text(QmartI18n.t('accent_color', this.locale))
            .fontSize(15.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.colors().text)
            .layoutWeight(1)
            .margin({ left: 12 })
        }
        .width('100%')

        Row({ space: 12 }) {
          ForEach(QMART_ACCENT_PRESETS, (preset: QmartAccentPreset) => {
            Column({ space: 4 }) {
              Stack({ alignContent: Alignment.Center }) {
                Row()
                  .width(34)
                  .height(34)
                  .borderRadius(17)
                  .backgroundColor(preset.color)
                if (this.accentColor.toLowerCase() === preset.color.toLowerCase()) {
                  SymbolGlyph($r('sys.symbol.checkmark'))
                    .fontSize(15)
                    .fontColor([Color.White])
                }
              }
              .width(34)
              .height(34)
              Text(QmartI18n.t(preset.labelKey, this.locale))
                .fontSize(11)
                .fontColor(this.colors().textSecondary)
                .maxLines(1)
            }
            .layoutWeight(1)
            .alignItems(HorizontalAlign.Center)
            .onClick(() => {
              QmartAppearance.saveAccent(this.ctx(), preset.color);
            })
          }, (preset: QmartAccentPreset) => preset.color)
        }
        .width('100%')
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 14, bottom: 14 })

      Divider().strokeWidth(0.5).color(this.colors().border).margin({ left: 16, right: 16 })

      // 6. Theme Background
      Row({ space: 12 }) {
        this.RowIconBadge($r('sys.symbol.paintpalette'), '#059669')
        Text(QmartI18n.t('settings_theme_bg', this.locale))
          .fontSize(15.5)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.colors().text)
          .layoutWeight(1)
        QmartGlassButton({
          label: this.themeBgLabel(this.themeState.theme),
          buttonHeight: 34,
          fontSize: 13,
          onTap: () => this.chooseBackground()
        })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })

      Divider().strokeWidth(0.5).color(this.colors().border).margin({ left: 16, right: 16 })

      // 7. Full HD Images (Hero, Banners, Explore, Screenshots)
      Row({ space: 12 }) {
        this.RowIconBadge($r('sys.symbol.display'), '#2563EB')
        Column({ space: 2 }) {
          Text(QmartI18n.t('set_full_hd', this.locale))
            .fontSize(15.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.colors().text)
          Text(QmartI18n.t('set_full_hd_sub', this.locale))
            .fontSize(12)
            .fontColor(this.colors().textSecondary)
            .maxLines(2)
        }
        .alignItems(HorizontalAlign.Start)
        .layoutWeight(1)
        Toggle({ type: ToggleType.Switch, isOn: this.fullHdImages })
          .selectedColor(this.accentColor)
          .onChange((enabled: boolean) => {
            if (enabled === this.fullHdImages) {
              return;
            }
            QmartAppearance.saveFullHdImages(this.ctx(), enabled);
          })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })

      Divider().strokeWidth(0.5).color(this.colors().border).margin({ left: 16, right: 16 })

      // 8. Hide Developer Tab in Navigation Bar (BUG-000173)
      Row({ space: 12 }) {
        this.RowIconBadge($r('sys.symbol.square_stack_3d_fill'), '#6366F1')
        Column({ space: 2 }) {
          Text(QmartI18n.t('set_hide_dev_tab', this.locale))
            .fontSize(15.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.colors().text)
          Text(QmartI18n.t('set_hide_dev_sub', this.locale))
            .fontSize(12)
            .fontColor(this.colors().textSecondary)
            .maxLines(2)
        }
        .alignItems(HorizontalAlign.Start)
        .layoutWeight(1)
        Toggle({ type: ToggleType.Switch, isOn: this.hideDeveloperTab })
          .selectedColor(this.accentColor)
          .onChange((hidden: boolean) => {
            if (hidden === this.hideDeveloperTab) {
              return;
            }
            QmartAppearance.saveHideDeveloperTab(this.ctx(), hidden);
          })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })
    }
    .width('100%')
    .backgroundColor(this.cardSurface())
    .borderRadius(22)
    .clip(true)
  }

  @Builder
  private LanguageAndUpdatesGroup() {
    Column({ space: 0 }) {
      // 24-Language Selector
      Row({ space: 12 }) {
        this.RowIconBadge($r('sys.symbol.translate'), '#0284C7')
        Text(QmartI18n.t('language', this.locale))
          .fontSize(15.5)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.colors().text)
          .layoutWeight(1)

        QmartGlassButton({
          label: QmartI18n.languageName(this.localeChoice),
          buttonHeight: 34,
          fontSize: 12.5,
          onTap: () => {
            this.languagePickerOpen = true;
          }
        })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })

      Divider().strokeWidth(0.5).color(this.colors().border).margin({ left: 16, right: 16 })

      // Opt-In Update Push Notifications (MeoW / WebPush for explicitly watched apps)
      Row({ space: 12 }) {
        this.RowIconBadge($r('sys.symbol.bell_fill'), '#7C3AED')
        Column({ space: 2 }) {
          Text(QmartI18n.t('updates_push', this.locale))
            .fontSize(15.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.colors().text)
          Text(QmartI18n.t('oc_push_settings_sub', this.locale))
            .fontSize(11.5)
            .fontColor(this.colors().textSecondary)
            .maxLines(2)
        }
        .layoutWeight(1)
        .alignItems(HorizontalAlign.Start)

        QmartGlassButton({
          label: QmartI18n.t('settings_configure', this.locale),
          buttonHeight: 34,
          fontSize: 12.5,
          onTap: () => {
            this.updatePushOpen = true;
          }
        })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })
    }
    .width('100%')
    .backgroundColor(this.cardSurface())
    .borderRadius(22)
    .clip(true)
  }

  @Builder
  private StorageGroup() {
    Column({ space: 0 }) {
      // Cache Management
      Row({ space: 12 }) {
        this.RowIconBadge($r('sys.symbol.trash'), '#DC2626')
        Column({ space: 2 }) {
          Text(QmartI18n.t('settings_cache_mgmt', this.locale))
            .fontSize(15.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.colors().text)
          Text(
            this.cacheReading
              ? QmartI18n.t('settings_reading', this.locale)
              : QmartI18n.tf('settings_cache_total', { 'size': SettingsCache.format(this.cacheSize) }, this.locale)
          )
            .fontSize(12)
            .fontColor(this.colors().textSecondary)
        }
        .layoutWeight(1)
        .alignItems(HorizontalAlign.Start)

        QmartGlassButton({
          label: this.cacheBusy ? QmartI18n.t('settings_clearing', this.locale) : QmartI18n.t('settings_clear_idle', this.locale),
          buttonHeight: 34,
          fontSize: 13,
          busy: this.cacheBusy,
          enabledState: !this.cacheBusy && !this.cacheReading,
          onTap: () => this.cleanCache()
        })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })
    }
    .width('100%')
    .backgroundColor(this.cardSurface())
    .borderRadius(22)
    .clip(true)
  }

  @Builder
  private PrivacyGroup() {
    Column({ space: 0 }) {
      // 1. Anonymous Telemetry Toggle (always visible, 7-day auto-purge + instant opt-out)
      Row({ space: 12 }) {
        Column({ space: 3 }) {
          Text(QmartI18n.t('set_telemetry', this.locale))
            .fontSize(15.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.colors().text)
          Text(QmartI18n.t('oc_telemetry_sub', this.locale))
            .fontSize(11.5)
            .fontColor(this.colors().textSecondary)
            .maxLines(3)
        }
        .layoutWeight(1)
        .alignItems(HorizontalAlign.Start)

        Toggle({ type: ToggleType.Switch, isOn: this.telemetryEnabled })
          .enabled(!this.telemetryBusy)
          .selectedColor(this.accentColor)
          .onChange((enabled: boolean) => this.changeTelemetry(enabled))
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 14, bottom: 12 })

      Divider().strokeWidth(0.5).color(this.colors().border).margin({ left: 16, right: 16 })

      // 2. Qmart Open Core Terms of Service (Global Compliant Catalog)
      Row({ space: 12 }) {
        Column({ space: 3 }) {
          Text(QmartI18n.t('oc_terms_short', this.locale))
            .fontSize(15.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.colors().text)
          Text(QmartI18n.t('oc_terms_sub', this.locale))
            .fontSize(11.5)
            .fontColor(this.colors().textSecondary)
            .maxLines(2)
        }
        .layoutWeight(1)
        .alignItems(HorizontalAlign.Start)

        QmartGlassButton({
          label: QmartI18n.t('view', this.locale),
          buttonHeight: 34,
          fontSize: 13,
          onTap: () => this.openExternalLegalUrl(`${QmartApi.getBaseUrl()}/open-core/terms`)
        })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })

      Divider().strokeWidth(0.5).color(this.colors().border).margin({ left: 16, right: 16 })

      // 3. Qmart Open Core Privacy Policy
      Row({ space: 12 }) {
        Text(QmartI18n.t('oc_privacy_short', this.locale))
          .fontSize(15.5)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.colors().text)
          .layoutWeight(1)
        QmartGlassButton({
          label: QmartI18n.t('view', this.locale),
          buttonHeight: 34,
          fontSize: 13,
          onTap: () => this.openExternalLegalUrl(`${QmartApi.getBaseUrl()}/open-core/privacy`)
        })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })

      Divider().strokeWidth(0.5).color(this.colors().border).margin({ left: 16, right: 16 })

      // 4. DMCA / Legal Takedown Channel
      Row({ space: 12 }) {
        Text(QmartI18n.t('set_dmca', this.locale))
          .fontSize(15.5)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.colors().text)
          .layoutWeight(1)
        QmartGlassButton({
          label: QmartI18n.t('view', this.locale),
          buttonHeight: 34,
          fontSize: 13,
          onTap: () => this.openExternalLegalUrl(`${QmartApi.getBaseUrl()}/dmca`)
        })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })

      Divider().strokeWidth(0.5).color(this.colors().border).margin({ left: 16, right: 16 })

      // 5. Open Source Licenses (reads rawfile/licenses/octicons.txt & mesh-gradient-generator.txt)
      Row({ space: 12 }) {
        Column({ space: 2 }) {
          Text(QmartI18n.t('oc_oss_licenses', this.locale))
            .fontSize(15.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.colors().text)
          Text('Apache-2.0 · Primer Octicons (MIT) · mesh-gradient-generator (MIT)')
            .fontSize(11.5)
            .fontColor(this.colors().textSecondary)
            .maxLines(2)
        }
        .layoutWeight(1)
        .alignItems(HorizontalAlign.Start)

        QmartGlassButton({
          label: QmartI18n.t('view', this.locale),
          buttonHeight: 34,
          fontSize: 13,
          onTap: () => this.openLicensesModal()
        })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })
    }
    .width('100%')
    .backgroundColor(this.cardSurface())
    .borderRadius(22)
    .clip(true)
  }

  @Builder
  private AboutQmartGroup() {
    Column({ space: 12 }) {
      Row({ space: 14 }) {
        Image(findQmartIconById(this.selectedIconId).image)
          .width(54)
          .height(54)
          .borderRadius(14)
          .clip(true)
          .interpolation(ImageInterpolation.High)

        Column({ space: 3 }) {
          Text('Qmart Open Core')
            .fontSize(18)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.colors().text)
          Text(`v${this.version} (${this.versionCode})`)
            .fontSize(12.5)
            .fontColor(this.colors().textSecondary)
        }
        .layoutWeight(1)
        .alignItems(HorizontalAlign.Start)

        QmartGlassButton({
          label: this.checkingSelfUpdate
            ? QmartI18n.t('settings_checking', this.locale)
            : (this.selfUpdateAvailable ? QmartI18n.tf('self_update_btn_short', { 'version': this.selfUpdateVersion }, this.locale) : QmartI18n.t('check_self_update', this.locale)),
          filled: this.selfUpdateAvailable,
          buttonHeight: 36,
          fontSize: 12.5,
          busy: this.checkingSelfUpdate,
          enabledState: !this.checkingSelfUpdate,
          onTap: () => this.handleCheckSelfUpdate()
        })
      }
      .width('100%')

      Divider().strokeWidth(0.5).color(this.colors().border)

      // Configurable Catalog Server URL (supports self-hosted Open Core deployments)
      Row({ space: 8 }) {
        Text(QmartI18n.t('settings_service_domain', this.locale))
          .fontSize(13)
          .fontColor(this.colors().textSecondary)
        Blank()
        Text(this.configuredBaseUrl || QmartApi.getBaseUrl())
          .fontSize(13)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.accentColor)
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
        SymbolGlyph($r('sys.symbol.chevron_right'))
          .fontSize(13)
          .fontColor([this.colors().textSecondary])
      }
      .width('100%')
      .onClick(() => this.openServerUrlModal())

      Row() {
        Text(QmartI18n.t('settings_release_repo', this.locale)).fontSize(13).fontColor(this.colors().textSecondary)
        Blank()
        Text('github.com/llnode/qmart-open-core')
          .fontSize(13)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.accentColor)
          .onClick(() => {
            this.openExternalLegalUrl('https://github.com/llnode/qmart-open-core/releases');
          })
      }.width('100%')
    }
    .width('100%')
    .padding(16)
    .backgroundColor(this.cardSurface())
    .borderRadius(22)
  }

  @Builder
  private ServerUrlModal() {
    Stack({ alignContent: Alignment.Center }) {
      Column()
        .width('100%')
        .height('100%')
        .backgroundColor(this.colors().scrim)
        .onClick(() => {
          this.serverUrlDialogOpen = false;
        })

      Column({ space: 14 }) {
        Row({ space: 10 }) {
          Text(QmartI18n.t('oc_catalog_server_url', this.locale))
            .fontSize(18)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.colors().text)
            .layoutWeight(1)
          QmartGlassButton({
            symbol: $r('sys.symbol.xmark'),
            fixedWidth: 32,
            buttonHeight: 32,
            iconSize: 15,
            onTap: () => {
              this.serverUrlDialogOpen = false;
            }
          })
        }
        .width('100%')

        Text(QmartI18n.t('oc_catalog_server_desc', this.locale))
          .fontSize(12)
          .lineHeight(18)
          .fontColor(this.colors().textSecondary)
          .width('100%')

        TextInput({
          text: this.serverUrlDraft,
          placeholder: QMART_DEFAULT_BASE_URL
        })
          .width('100%')
          .height(44)
          .fontSize(13.5)
          .fontColor(this.colors().text)
          .backgroundColor(this.colors().fill)
          .borderRadius(12)
          .padding({ left: 12, right: 12 })
          .onChange((val: string) => {
            this.serverUrlDraft = val;
            this.serverUrlError = '';
          })

        if (this.serverUrlError.length > 0) {
          Text(this.serverUrlError)
            .fontSize(12)
            .fontColor('#D93025')
            .width('100%')
        }

        Row({ space: 10 }) {
          Row() {
            QmartGlassButton({
              label: QmartI18n.t('oc_reset_default', this.locale),
              filled: false,
              fillWidth: true,
              buttonHeight: 40,
              fontSize: 13,
              enabledState: !this.serverUrlBusy,
              onTap: () => this.handleResetServerUrl()
            })
          }.layoutWeight(1)

          Row() {
            QmartGlassButton({
              label: QmartI18n.t('confirm', this.locale),
              filled: true,
              fillWidth: true,
              buttonHeight: 40,
              fontSize: 13,
              busy: this.serverUrlBusy,
              enabledState: !this.serverUrlBusy,
              onTap: () => this.handleSaveServerUrl()
            })
          }.layoutWeight(1)
        }
        .width('100%')
      }
      .width('calc(100% - 36vp)')
      .constraintSize({ maxWidth: StoreLayout.sheetWidth })
      .padding(20)
      .backgroundColor(this.colors().surface)
      .borderRadius(StoreLayout.dialogRadius)
    }
    .width('100%')
    .height('100%')
    .position({ x: 0, y: 0 })
  }

  @Builder
  private OpenSourceLicensesModal() {
    Stack({ alignContent: Alignment.Center }) {
      Column()
        .width('100%')
        .height('100%')
        .backgroundColor(this.colors().scrim)
        .onClick(() => {
          this.licensesDialogOpen = false;
        })

      Column({ space: 0 }) {
        Row({ space: 10 }) {
          Text(QmartI18n.t('oc_oss_licenses', this.locale))
            .fontSize(18)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.colors().text)
            .layoutWeight(1)
          QmartGlassButton({
            symbol: $r('sys.symbol.xmark'),
            fixedWidth: 34,
            buttonHeight: 34,
            iconSize: 16,
            onTap: () => {
              this.licensesDialogOpen = false;
            }
          })
        }
        .width('100%')
        .padding({ left: 20, right: 16, top: 16, bottom: 10 })

        Scroll() {
          Column({ space: 14 }) {
            if (this.licensesLoading) {
              Row() {
                LoadingProgress().width(28).height(28).color(this.accentColor)
              }
              .width('100%')
              .padding({ top: 24, bottom: 24 })
              .justifyContent(FlexAlign.Center)
            } else {
              Column({ space: 6 }) {
                Text('Qmart Open Core')
                  .fontSize(14.5)
                  .fontWeight(FontWeight.Bold)
                  .fontColor(this.colors().text)
                Text('Licensed under the Apache License, Version 2.0 (Apache-2.0).\nhttps://github.com/llnode/qmart-open-core')
                  .fontSize(12)
                  .lineHeight(18)
                  .fontColor(this.colors().textSecondary)
              }
              .width('100%')
              .padding(14)
              .backgroundColor(this.colors().fill)
              .borderRadius(14)
              .alignItems(HorizontalAlign.Start)

              Column({ space: 6 }) {
                Text('Primer Octicons (MIT License)')
                  .fontSize(14.5)
                  .fontWeight(FontWeight.Bold)
                  .fontColor(this.colors().text)
                Text(this.octiconsLicenseText || 'MIT License')
                  .fontSize(11.5)
                  .lineHeight(17)
                  .fontColor(this.colors().textSecondary)
              }
              .width('100%')
              .padding(14)
              .backgroundColor(this.colors().fill)
              .borderRadius(14)
              .alignItems(HorizontalAlign.Start)

              Column({ space: 6 }) {
                Text('mesh-gradient-generator (MIT License)')
                  .fontSize(14.5)
                  .fontWeight(FontWeight.Bold)
                  .fontColor(this.colors().text)
                Text(this.meshLicenseText || 'MIT License')
                  .fontSize(11.5)
                  .lineHeight(17)
                  .fontColor(this.colors().textSecondary)
              }
              .width('100%')
              .padding(14)
              .backgroundColor(this.colors().fill)
              .borderRadius(14)
              .alignItems(HorizontalAlign.Start)
            }
          }
          .width('100%')
          .padding({ left: 16, right: 16, bottom: 20 })
        }
        .width('100%')
        .constraintSize({ maxHeight: Math.min(540, StoreLayout.sheetMaxHeight(this.windowHeight)) })
        .scrollBar(BarState.Auto)
      }
      .width('calc(100% - 36vp)')
      .constraintSize({ maxWidth: StoreLayout.sheetWidth })
      .backgroundColor(this.colors().surface)
      .borderRadius(StoreLayout.dialogRadius)
      .clip(true)
    }
    .width('100%')
    .height('100%')
    .position({ x: 0, y: 0 })
  }

  @Builder
  private LanguagePickerModal() {
    Stack({ alignContent: Alignment.Center }) {
      Column()
        .width('100%')
        .height('100%')
        .backgroundColor(this.colors().scrim)
        .onClick(() => {
          this.languagePickerOpen = false;
        })

      Column({ space: 0 }) {
        Row({ space: 10 }) {
          Text(QmartI18n.t('language', this.locale))
            .fontSize(19)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.colors().text)
            .layoutWeight(1)
          QmartGlassButton({
            symbol: $r('sys.symbol.xmark'),
            fixedWidth: 34,
            buttonHeight: 34,
            iconSize: 16,
            onTap: () => {
              this.languagePickerOpen = false;
            }
          })
        }
        .width('100%')
        .padding({ left: 20, right: 16, top: 16, bottom: 10 })

        Scroll() {
          Column({ space: 4 }) {
            ForEach(QMART_LANGUAGES, (lang: QmartLanguageOption) => {
              Row({ space: 10 }) {
                Text(lang.tag === 'system' ? QmartI18n.t('system_lang_auto', this.locale) : lang.name)
                  .fontSize(15)
                  .fontWeight(this.localeChoice === lang.tag ? FontWeight.Bold : FontWeight.Normal)
                  .fontColor(this.localeChoice === lang.tag ? this.accentColor : this.colors().text)
                  .layoutWeight(1)

                if (this.localeChoice === lang.tag) {
                  SymbolGlyph($r('sys.symbol.checkmark'))
                    .fontSize(16)
                    .fontColor([this.accentColor])
                }
              }
              .width('100%')
              .padding({ left: 14, right: 14, top: 10, bottom: 10 })
              .backgroundColor(
                this.localeChoice === lang.tag
                  ? (this.darkMode ? '#16233E' : '#EEF4FF')
                  : Color.Transparent
              )
              .borderRadius(12)
              .onClick(() => this.selectQmartLanguage(lang.tag))
            }, (lang: QmartLanguageOption) => `lang-${lang.tag}-${this.localeChoice === lang.tag ? 1 : 0}`)
          }
          .width('100%')
          .padding({ left: 12, right: 12, bottom: 16 })
        }
        .width('100%')
        .constraintSize({ maxHeight: Math.min(520, StoreLayout.sheetMaxHeight(this.windowHeight)) })
        .scrollBar(BarState.Auto)
      }
      .width('calc(100% - 36vp)')
      .constraintSize({ maxWidth: StoreLayout.sheetWidth })
      .backgroundColor(this.colors().surface)
      .borderRadius(StoreLayout.dialogRadius)
      .clip(true)
    }
    .width('100%')
    .height('100%')
    .position({ x: 0, y: 0 })
  }

  @Builder
  private SelfUpdateModal() {
    Stack({ alignContent: Alignment.Center }) {
      Column()
        .width('100%')
        .height('100%')
        .backgroundColor(this.colors().scrim)
        .onClick(() => {
          this.selfUpdateDialogOpen = false;
        })

      Column({ space: 14 }) {
        Row({ space: 10 }) {
          Text(
            this.latestSelfInfo && this.selfHasUpdate
              ? QmartI18n.tf('self_update_modal_title', { 'version': this.latestSelfInfo.version_name }, this.locale)
              : QmartI18n.tf('self_update_up_to_date', { 'version': this.version }, this.locale)
          )
            .fontSize(18)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.colors().text)
            .layoutWeight(1)
          QmartGlassButton({
            symbol: $r('sys.symbol.xmark'),
            fixedWidth: 32,
            buttonHeight: 32,
            iconSize: 15,
            onTap: () => {
              this.selfUpdateDialogOpen = false;
            }
          })
        }
        .width('100%')

        if (this.latestSelfInfo) {
          Text(QmartI18n.tf('self_update_source', { 'repo': this.latestSelfInfo.repo, 'tag': this.latestSelfInfo.tag_name }, this.locale))
            .fontSize(12)
            .fontColor(this.colors().textSecondary)
            .width('100%')

          Text(
            this.selfHasUpdate
              ? QmartI18n.t('oc_update_avail_body', this.locale)
              : QmartI18n.t('oc_update_latest_body', this.locale)
          )
            .fontSize(13.5)
            .lineHeight(21)
            .fontColor(this.colors().text)
            .width('100%')

          QmartGlassButton({
            label: QmartI18n.t('self_update_view_github', this.locale),
            filled: this.selfHasUpdate,
            fillWidth: true,
            buttonHeight: 42,
            fontSize: 14,
            customTint: this.accentColor,
            onTap: () => {
              this.openExternalLegalUrl(
                this.latestSelfInfo?.html_url || 'https://github.com/llnode/qmart-open-core/releases'
              );
            }
          })
        }
      }
      .width('calc(100% - 36vp)')
      .constraintSize({ maxWidth: StoreLayout.sheetWidth })
      .padding(20)
      .backgroundColor(this.colors().surface)
      .borderRadius(StoreLayout.dialogRadius)
    }
    .width('100%')
    .height('100%')
    .position({ x: 0, y: 0 })
  }

  @Builder
  private SettingsSectionsColumn() {
    Column({ space: 20 }) {
      // Section 1: 外观与交互 (Appearance — App Icon, Tab Height, Liquid Glass, Light Effect, Accent, Background)
      Column({ space: 8 }) {
        this.SectionLabel(QmartI18n.t('appearance', this.locale))
        this.AppearanceGroup()
      }.width('100%')

      // Section 2: 语言与更新推送 (24 Languages + Explicit Opt-In Update Push)
      Column({ space: 8 }) {
        this.SectionLabel(QmartI18n.t('settings_section_lang_push', this.locale))
        this.LanguageAndUpdatesGroup()
      }.width('100%')

      // Section 3: 存储空间 (Cache Management)
      Column({ space: 8 }) {
        this.SectionLabel(QmartI18n.t('settings_section_storage', this.locale))
        this.StorageGroup()
      }.width('100%')

      // Section 4: 隐私、匿名统计与法律条款 (Always visible!)
      Column({ space: 8 }) {
        this.SectionLabel(QmartI18n.t('settings_section_privacy', this.locale))
        this.PrivacyGroup()
      }.width('100%')

      // Section 5: 关于 Qmart Open Core & Self-Update Check
      Column({ space: 8 }) {
        this.SectionLabel(QmartI18n.t('about_qmart', this.locale))
        this.AboutQmartGroup()
      }.width('100%')
    }
    .width('100%')
  }

  @Builder
  private EmbeddedLanguageCover() {
    this.LanguagePickerModal()
  }

  @Builder
  private EmbeddedPushCover() {
    UpdatePushDialog({
      onClose: () => {
        this.updatePushOpen = false;
      }
    })
  }

  @Builder
  private EmbeddedServerUrlCover() {
    this.ServerUrlModal()
  }

  @Builder
  private EmbeddedLicensesCover() {
    this.OpenSourceLicensesModal()
  }

  @Builder
  private EmbeddedSelfUpdateCover() {
    this.SelfUpdateModal()
  }

  private onSplitResetSignal(): void {
    if (!this.splitPane) {
      return;
    }
    this.languagePickerOpen = false;
    this.updatePushOpen = false;
    this.serverUrlDialogOpen = false;
    this.licensesDialogOpen = false;
    this.selfUpdateDialogOpen = false;
  }

  private activeSplitSubPage(): string {
    if (this.languagePickerOpen) {
      return 'language';
    }
    if (this.updatePushOpen) {
      return 'push';
    }
    if (this.serverUrlDialogOpen) {
      return 'server_url';
    }
    if (this.licensesDialogOpen) {
      return 'licenses';
    }
    if (this.selfUpdateDialogOpen) {
      return 'self_update';
    }
    return '';
  }

  private splitSubPageTitle(sub: string): string {
    switch (sub) {
      case 'language':
        return QmartI18n.t('language', this.locale);
      case 'push':
        return QmartI18n.t('updates_push', this.locale);
      case 'server_url':
        return QmartI18n.t('oc_catalog_server_url', this.locale);
      case 'licenses':
        return QmartI18n.t('oc_oss_licenses', this.locale);
      case 'self_update':
        return QmartI18n.t('check_self_update', this.locale);
      default:
        return QmartI18n.t('settings', this.locale);
    }
  }

  private handleSplitPaneBack(): boolean {
    if (this.licensesDialogOpen) {
      this.licensesDialogOpen = false;
      return true;
    }
    if (this.serverUrlDialogOpen) {
      this.serverUrlDialogOpen = false;
      return true;
    }
    if (this.updatePushOpen) {
      this.updatePushOpen = false;
      return true;
    }
    if (this.selfUpdateDialogOpen) {
      this.selfUpdateDialogOpen = false;
      return true;
    }
    if (this.languagePickerOpen) {
      this.languagePickerOpen = false;
      return true;
    }
    if (StorePageMotion.dismissDevicePanel?.()) {
      return true;
    }
    return false;
  }

  @Builder
  private SplitPaneLanguageContent() {
    Column({ space: 4 }) {
      ForEach(QMART_LANGUAGES, (lang: QmartLanguageOption) => {
        Row({ space: 10 }) {
          Text(lang.tag === 'system' ? QmartI18n.t('system_lang_auto', this.locale) : lang.name)
            .fontSize(15)
            .fontWeight(this.localeChoice === lang.tag ? FontWeight.Bold : FontWeight.Normal)
            .fontColor(this.localeChoice === lang.tag ? this.accentColor : this.colors().text)
            .layoutWeight(1)
          if (this.localeChoice === lang.tag) {
            SymbolGlyph($r('sys.symbol.checkmark'))
              .fontSize(16)
              .fontColor([this.accentColor])
          }
        }
        .width('100%')
        .padding({ left: 14, right: 14, top: 11, bottom: 11 })
        .backgroundColor(
          this.localeChoice === lang.tag
            ? (this.darkMode ? '#16233E' : '#EEF4FF')
            : Color.Transparent
        )
        .borderRadius(12)
        .onClick(() => this.selectQmartLanguage(lang.tag))
      }, (lang: QmartLanguageOption) => `oc-split-lang-${lang.tag}-${this.localeChoice === lang.tag ? 1 : 0}`)
    }
    .width('100%')
    .padding(12)
    .backgroundColor(this.cardSurface())
    .borderRadius(20)
  }

  @Builder
  private SplitPaneServerUrlContent() {
    Column({ space: 14 }) {
      Text(QmartI18n.t('oc_catalog_server_desc', this.locale))
        .fontSize(12.5)
        .lineHeight(18)
        .fontColor(this.colors().textSecondary)
        .width('100%')

      TextInput({
        text: this.serverUrlDraft,
        placeholder: QMART_DEFAULT_BASE_URL
      })
        .width('100%')
        .height(44)
        .fontSize(13.5)
        .fontColor(this.colors().text)
        .backgroundColor(this.colors().fill)
        .borderRadius(12)
        .padding({ left: 12, right: 12 })
        .onChange((val: string) => {
          this.serverUrlDraft = val;
          this.serverUrlError = '';
        })

      if (this.serverUrlError.length > 0) {
        Text(this.serverUrlError)
          .fontSize(12)
          .fontColor('#D93025')
          .width('100%')
      }

      Row({ space: 10 }) {
        Row() {
          QmartGlassButton({
            label: QmartI18n.t('oc_reset_default', this.locale),
            filled: false,
            fillWidth: true,
            buttonHeight: 40,
            fontSize: 13,
            enabledState: !this.serverUrlBusy,
            onTap: () => this.handleResetServerUrl()
          })
        }.layoutWeight(1)

        Row() {
          QmartGlassButton({
            label: QmartI18n.t('confirm', this.locale),
            filled: true,
            fillWidth: true,
            buttonHeight: 40,
            fontSize: 13,
            busy: this.serverUrlBusy,
            enabledState: !this.serverUrlBusy,
            onTap: () => this.handleSaveServerUrl()
          })
        }.layoutWeight(1)
      }
      .width('100%')
    }
    .width('100%')
    .padding(18)
    .backgroundColor(this.cardSurface())
    .borderRadius(20)
  }

  @Builder
  private SplitPaneLicensesContent() {
    Column({ space: 14 }) {
      if (this.licensesLoading) {
        Row() {
          LoadingProgress().width(28).height(28).color(this.accentColor)
        }
        .width('100%')
        .padding({ top: 24, bottom: 24 })
        .justifyContent(FlexAlign.Center)
      } else {
        Column({ space: 6 }) {
          Text('Qmart Open Core')
            .fontSize(14.5)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.colors().text)
          Text('Licensed under the Apache License, Version 2.0 (Apache-2.0).\nhttps://github.com/llnode/qmart-open-core')
            .fontSize(12)
            .lineHeight(18)
            .fontColor(this.colors().textSecondary)
        }
        .width('100%')
        .padding(14)
        .backgroundColor(this.colors().fill)
        .borderRadius(14)
        .alignItems(HorizontalAlign.Start)

        Column({ space: 6 }) {
          Text('Primer Octicons (MIT License)')
            .fontSize(14.5)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.colors().text)
          Text(this.octiconsLicenseText || 'MIT License')
            .fontSize(11.5)
            .lineHeight(17)
            .fontColor(this.colors().textSecondary)
        }
        .width('100%')
        .padding(14)
        .backgroundColor(this.colors().fill)
        .borderRadius(14)
        .alignItems(HorizontalAlign.Start)

        Column({ space: 6 }) {
          Text('mesh-gradient-generator (MIT License)')
            .fontSize(14.5)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.colors().text)
          Text(this.meshLicenseText || 'MIT License')
            .fontSize(11.5)
            .lineHeight(17)
            .fontColor(this.colors().textSecondary)
        }
        .width('100%')
        .padding(14)
        .backgroundColor(this.colors().fill)
        .borderRadius(14)
        .alignItems(HorizontalAlign.Start)
      }
    }
    .width('100%')
    .padding(16)
    .backgroundColor(this.cardSurface())
    .borderRadius(20)
  }

  @Builder
  private SplitPaneSelfUpdateContent() {
    Column({ space: 14 }) {
      Text(
        this.latestSelfInfo && this.selfHasUpdate
          ? QmartI18n.tf('self_update_modal_title', { 'version': this.latestSelfInfo.version_name }, this.locale)
          : QmartI18n.tf('self_update_up_to_date', { 'version': this.version }, this.locale)
      )
        .fontSize(18)
        .fontWeight(FontWeight.Bold)
        .fontColor(this.colors().text)
        .width('100%')

      if (this.latestSelfInfo) {
        Text(QmartI18n.tf('self_update_source', { 'repo': this.latestSelfInfo.repo, 'tag': this.latestSelfInfo.tag_name }, this.locale))
          .fontSize(12)
          .fontColor(this.colors().textSecondary)
          .width('100%')

        Text(
          this.selfHasUpdate
            ? QmartI18n.t('oc_update_avail_body', this.locale)
            : QmartI18n.t('oc_update_latest_body', this.locale)
        )
          .fontSize(13.5)
          .lineHeight(21)
          .fontColor(this.colors().text)
          .width('100%')

        QmartGlassButton({
          label: QmartI18n.t('self_update_view_github', this.locale),
          filled: this.selfHasUpdate,
          fillWidth: true,
          buttonHeight: 42,
          fontSize: 14,
          customTint: this.accentColor,
          onTap: () => {
            this.openExternalLegalUrl(
              this.latestSelfInfo?.html_url || 'https://github.com/llnode/qmart-open-core/releases'
            );
          }
        })
      }
    }
    .width('100%')
    .padding(18)
    .backgroundColor(this.cardSurface())
    .borderRadius(20)
  }

  @Builder
  private SplitPaneSettingsView() {
    Stack({ alignContent: Alignment.Top }) {
      Scroll() {
        Column() {
          this.SettingsSectionsColumn()
        }
        .width('100%')
        .padding({
          left: 18,
          right: 18,
          top: this.statusInset + 66,
          bottom: Math.max(32, this.bottomPadding > 0 ? this.bottomPadding : this.navigationBottomInset + 20)
        })
      }
      .width('100%')
      .height('100%')
      .align(Alignment.Top)
      .scrollBar(BarState.Auto)
      .edgeEffect(EdgeEffect.Spring)
      .visibility(this.activeSplitSubPage().length === 0 ? Visibility.Visible : Visibility.None)
      .onDidScroll(() => ForegroundIdle.interaction())

      if (this.activeSplitSubPage().length > 0) {
        Scroll() {
          Column({ space: 14 }) {
            if (this.activeSplitSubPage() === 'language') {
              this.SplitPaneLanguageContent()
            } else if (this.activeSplitSubPage() === 'push') {
              Column() {
                UpdatePushDialog({
                  embedded: true,
                  onClose: () => {
                    this.updatePushOpen = false;
                  }
                })
              }
              .width('100%')
              .padding(16)
              .backgroundColor(this.cardSurface())
              .borderRadius(20)
            } else if (this.activeSplitSubPage() === 'server_url') {
              this.SplitPaneServerUrlContent()
            } else if (this.activeSplitSubPage() === 'licenses') {
              this.SplitPaneLicensesContent()
            } else if (this.activeSplitSubPage() === 'self_update') {
              this.SplitPaneSelfUpdateContent()
            }
          }
          .width('100%')
          .padding({
            left: 18,
            right: 18,
            top: this.statusInset + 66,
            bottom: Math.max(32, this.bottomPadding > 0 ? this.bottomPadding : this.navigationBottomInset + 20)
          })
        }
        .width('100%')
        .height('100%')
        .align(Alignment.Top)
        .scrollBar(BarState.Auto)
        .edgeEffect(EdgeEffect.Spring)
        .onDidScroll(() => ForegroundIdle.interaction())
      }

      QmartStatusBarBlurOverlay({
        statusBarInset: this.statusInset,
        extraHeight: 48
      })

      Row({ space: 10 }) {
        if (this.activeSplitSubPage().length > 0) {
          QmartGlassButton({
            symbol: $r('sys.symbol.chevron_left'),
            liquidGlass: true,
            fixedWidth: 38,
            buttonHeight: 38,
            iconSize: 18,
            onTap: () => this.handleSplitPaneBack()
          })
        }
        Text(this.splitSubPageTitle(this.activeSplitSubPage()))
          .fontSize(22)
          .fontWeight(FontWeight.Bold)
          .fontColor(this.colors().text)
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
          .layoutWeight(1)
      }
      .width('100%')
      .padding({
        left: 18,
        right: isQmartPc2in1Device() ? QMART_PC_DECOR_RIGHT_INSET : 18,
        top: this.statusInset + 8,
        bottom: 8
      })
      .alignItems(VerticalAlign.Center)
      .backgroundColor(Color.Transparent)
    }
    .width('100%')
    .height('100%')
    .direction(this.isRtl ? Direction.Rtl : Direction.Ltr)
    .backgroundColor(Color.Transparent)
    .onSizeChange((_old: SizeOptions, size: SizeOptions) => {
      const h = Number(size.height);
      if (h > 200 && Math.abs(h - this.viewportHeight) > 2) {
        this.viewportHeight = h;
      }
    })
  }

  build() {
    if (this.splitPane) {
      this.SplitPaneSettingsView()
    } else if (this.embedded) {
      Stack({ alignContent: Alignment.Top }) {
        Column() {
          this.SettingsSectionsColumn()
        }
        .width('100%')

        // Each bindContentCover MUST be attached to its own host node; chaining multiple
        // bindContentCover calls on the same node overwrites all earlier covers in ArkUI.
        Column().width(0).height(0).hitTestBehavior(HitTestMode.None)
          .bindContentCover($$this.languagePickerOpen, this.EmbeddedLanguageCover(), {
            modalTransition: ModalTransition.NONE,
            backgroundColor: Color.Transparent
          })
        Column().width(0).height(0).hitTestBehavior(HitTestMode.None)
          .bindContentCover($$this.updatePushOpen, this.EmbeddedPushCover(), {
            modalTransition: ModalTransition.NONE,
            backgroundColor: Color.Transparent
          })
        Column().width(0).height(0).hitTestBehavior(HitTestMode.None)
          .bindContentCover($$this.serverUrlDialogOpen, this.EmbeddedServerUrlCover(), {
            modalTransition: ModalTransition.NONE,
            backgroundColor: Color.Transparent
          })
        Column().width(0).height(0).hitTestBehavior(HitTestMode.None)
          .bindContentCover($$this.licensesDialogOpen, this.EmbeddedLicensesCover(), {
            modalTransition: ModalTransition.NONE,
            backgroundColor: Color.Transparent
          })
        Column().width(0).height(0).hitTestBehavior(HitTestMode.None)
          .bindContentCover($$this.selfUpdateDialogOpen, this.EmbeddedSelfUpdateCover(), {
            modalTransition: ModalTransition.NONE,
            backgroundColor: Color.Transparent
          })
      }
      .width('100%')
    } else {
      Stack({ alignContent: Alignment.Top }) {
        AppThemeBackground()

        Scroll() {
          Column() {
            this.SettingsSectionsColumn()
          }
          .width('100%')
          .constraintSize({ maxWidth: StoreLayout.frameMaxWidth(this.windowWidth) })
          .padding({
            left: StoreLayout.inset(this.windowWidth),
            right: StoreLayout.inset(this.windowWidth),
            top: this.statusInset + 70,
            bottom: Math.max(32, this.navigationBottomInset + 20)
          })
        }
        .width('100%')
        .height('100%')
        .align(Alignment.Top)
        .scrollBar(BarState.Auto)
        .edgeEffect(EdgeEffect.Spring)
        .onDidScroll(() => ForegroundIdle.interaction())

        // Soft feathered status-bar gradient blur (NO opaque header bar!)
        QmartStatusBarBlurOverlay({
          statusBarInset: this.statusInset,
          extraHeight: 48
        })

        // Completely transparent Top Header with Liquid Glass back button
        Row({ space: 12 }) {
          QmartGlassButton({
            symbol: $r('sys.symbol.chevron_left'),
            liquidGlass: true,
            fixedWidth: 40,
            buttonHeight: 40,
            iconSize: 20,
            onTap: () => this.handleBackPress()
          })
          Text(QmartI18n.t('settings', this.locale))
            .fontSize(22)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.colors().text)
            .layoutWeight(1)
        }
        .width('100%')
        .constraintSize({ maxWidth: StoreLayout.frameMaxWidth(this.windowWidth) })
        .padding({
          left: StoreLayout.inset(this.windowWidth),
          right: isQmartPc2in1Device() ? QMART_PC_DECOR_RIGHT_INSET : StoreLayout.inset(this.windowWidth),
          top: this.statusInset + 8,
          bottom: 8
        })
        .backgroundColor(Color.Transparent)

        if (this.languagePickerOpen) {
          this.LanguagePickerModal()
        }
        if (this.updatePushOpen) {
          UpdatePushDialog({
            onClose: () => {
              this.updatePushOpen = false;
            }
          })
        }
        if (this.serverUrlDialogOpen) {
          this.ServerUrlModal()
        }
        if (this.licensesDialogOpen) {
          this.OpenSourceLicensesModal()
        }
        if (this.selfUpdateDialogOpen) {
          this.SelfUpdateModal()
        }
      }
      .width('100%')
      .height('100%')
      .direction(this.isRtl ? Direction.Rtl : Direction.Ltr)
      .backgroundColor(this.colors().bg)
      .expandSafeArea([SafeAreaType.SYSTEM], [SafeAreaEdge.TOP, SafeAreaEdge.BOTTOM])
      .ignoreLayoutSafeArea([LayoutSafeAreaType.SYSTEM], [LayoutSafeAreaEdge.TOP, LayoutSafeAreaEdge.BOTTOM])
      .onSizeChange((_old: SizeOptions, size: SizeOptions) => {
        const h = Number(size.height);
        if (h > 200 && Math.abs(h - this.viewportHeight) > 2) {
          this.viewportHeight = h;
        }
      })
    }
  }
}

@Entry
@Component
struct Settings {
  build() {
    Column() {
      QmartPcShell({ activePage: 'settings' }) {
        Column() {
          QmartSettingsContent({ embedded: false })
        }
        .width('100%')
        .height('100%')
      }
    }
    .width('100%')
    .height('100%')
  }

  onPageShow(): void {
    settingsPageHooks.show?.();
  }

  onPageHide(): void {
    settingsPageHooks.hide?.();
  }

  onBackPress(): boolean {
    const handler = settingsPageHooks.back;
    return handler ? handler() : false;
  }

  pageTransition() {
    PageTransitionEnter(StorePageMotion.options(RouteType.Push)).slide(SlideEffect.Right).opacity(1).scale({ x: 1, y: 1 })
    PageTransitionEnter(StorePageMotion.stationary(RouteType.Pop)).translate({ x: 0 }).opacity(1).scale({ x: 1, y: 1 })
    PageTransitionExit(StorePageMotion.stationary(RouteType.Push)).translate({ x: 0 }).opacity(1).scale({ x: 1, y: 1 })
    PageTransitionExit(StorePageMotion.options(RouteType.Pop)).slide(SlideEffect.Right).opacity(1).scale({ x: 1, y: 1 })
  }
}
