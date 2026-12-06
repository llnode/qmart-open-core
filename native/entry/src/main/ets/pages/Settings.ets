import { common, bundleManager } from '@kit.AbilityKit';
import { router, promptAction } from '@kit.ArkUI';
import { AppBackground, AppBackgroundPreferences } from '../data/AppBackgroundPreferences';
import { HomeNavigationPreferences } from '../data/HomeNavigationPreferences';
import { AppLanguage, AppLanguagePreferences } from '../data/AppLanguagePreferences';
import { MaterialMode, MaterialPreferences } from '../data/MaterialPreferences';
import { SettingsCache } from '../data/SettingsCache';
import { errorText } from '../jobs/ErrorText';
import { ForegroundIdle } from '../jobs/ForegroundIdle';
import { Palette } from '../theme/Palette';
import { StoreLayout } from '../theme/StoreDesign';
import { StorePageMotion } from '../theme/StorePageMotion';
import { UpdatePushDialog } from '../components/UpdatePushDialog';
import { AppBackgroundDialog } from '../components/AppBackgroundDialog';
import { AppThemeBackground } from '../components/AppThemeBackground';
import { QmartIconPicker, findQmartIconById } from '../components/QmartIconPicker';
import { QmartGlassButton } from '../components/QmartGlassButton';
import { QmartStatusBarBlurOverlay } from '../components/QmartTopBlur';
import { I18n } from '../data/I18n';
import {
  QMART_ACCENT_PRESETS,
  QMART_DEFAULT_ACCENT,
  QMART_DEFAULT_MATERIAL_INDEX,
  QMART_DEFAULT_TAB_HEIGHT,
  QMART_TAB_HEIGHTS,
  QmartAccentPreset,
  QmartAppearance
} from '../data/QmartAppearance';
import { QMART_LANGUAGES, QmartI18n, QmartLanguageOption } from '../data/QmartI18n';
import { QmartApi, QmartLatestSelfRelease } from '../data/QmartApi';
import { QmartUpdateService } from '../data/QmartUpdateService';
import { WindowDisplayAdapter } from '../jobs/WindowDisplayAdapter';

@Entry
@Component
struct Settings {
  @StorageProp('darkMode') private darkMode: boolean = false;
  @StorageProp('appBackground') private themeState: AppBackground = new AppBackground();
  @StorageProp('homeNavigationAutoHide') private homeNavigationAutoHide: boolean = true;
  @StorageProp('materialMode') private materialMode: string = 'adaptive';
  @StorageProp('statusBarInset') private statusInset: number = 38;
  @StorageProp('windowWidth') private windowWidth: number = 412;
  @StorageProp('windowHeight') private windowHeight: number = 820;
  @StorageProp('navigationBottomInset') private navigationBottomInset: number = 20;

  // Qmart v0.2.0 Appearance & i18n storage bindings
  @StorageProp('qmartLocale') private locale: string = 'zh-Hans';
  @StorageProp('qmartRtl') private isRtl: boolean = false;
  @StorageProp('qmartTabHeight') private tabHeight: number = QMART_DEFAULT_TAB_HEIGHT;
  @StorageProp('qmartTabMaterial') private tabMaterialIndex: number = QMART_DEFAULT_MATERIAL_INDEX;
  @StorageProp('qmartAccent') private accentColor: string = QMART_DEFAULT_ACCENT;
  @StorageProp('qmartSelectedIconId') private selectedIconId: string = '';
  @StorageProp('qmartSelfUpdateAvailable') private selfUpdateAvailable: boolean = false;
  @StorageProp('qmartSelfUpdateVersion') private selfUpdateVersion: string = '';
  @StorageProp('qmartBigScreenLandscape') private bigScreenLandscape: boolean = false;
  @StorageProp('qmartExternalCastDetected') private externalCastDetected: boolean = false;

  private backgroundDialog?: CustomDialogController;
  @State private viewportHeight: number = 820;
  @State private navigationBusy: boolean = false;
  @State private materialMenuOpen: boolean = false;
  @State private languagePickerOpen: boolean = false;
  @State private languageBusy: boolean = false;
  @State private materialBusy: boolean = false;
  @State private visible: boolean = true;
  @State private cacheBusy: boolean = false;
  @State private cacheReading: boolean = true;
  @State private cacheSize: number = 0;
  @State private version: string = '0.2.0';
  @State private versionCode: string = '100002';

  // GitHub release check state (opens GitHub Releases in browser only; zero sideloading)
  @State private checkingSelfUpdate: boolean = false;
  @State private selfUpdateDialogOpen: boolean = false;
  @State private selfHasUpdate: boolean = false;
  @State private latestSelfInfo: QmartLatestSelfRelease | undefined = undefined;

  @State private telemetryEnabled: boolean = true;
  @State private telemetryBusy: boolean = false;
  @State private pushDialogOpen: boolean = false;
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
    return getContext(this) as common.UIAbilityContext;
  }

  aboutToAppear(): void {
    this.disposed = false;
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
        }
      })
      .catch(() => {});
  }

  aboutToDisappear(): void {
    this.backgroundDialog?.close();
    this.pushDialogOpen = false;
    this.languagePickerOpen = false;
    this.selfUpdateDialogOpen = false;
    this.materialMenuOpen = false;
    this.disposed = true;
    this.visible = false;
    if (this.backTimer !== -1) {
      clearTimeout(this.backTimer);
    }
  }

  onPageShow(): void {
    if (!this.disposed && !this.returning) {
      this.visible = true;
    }
  }

  onPageHide(): void {
    this.visible = false;
    this.materialMenuOpen = false;
  }

  onBackPress(): boolean {
    if (this.selfUpdateDialogOpen) {
      this.selfUpdateDialogOpen = false;
      return true;
    }
    if (this.languagePickerOpen) {
      this.languagePickerOpen = false;
      return true;
    }
    if (this.pushDialogOpen) {
      this.pushDialogOpen = false;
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
      router.clear();
      router.replaceUrl({ url: 'pages/QmartHome' });
      return;
    }
    this.backTimer = setTimeout(() => {
      if (!this.disposed) {
        router.back({ url: 'pages/QmartHome' });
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

  private async changeNavigationAutoHide(enabled: boolean): Promise<void> {
    if (this.navigationBusy || enabled === this.homeNavigationAutoHide) {
      return;
    }
    this.navigationBusy = true;
    try {
      await HomeNavigationPreferences.save(this.ctx(), enabled);
    } catch (error) {
      if (!this.disposed) {
        promptAction.showToast({ message: errorText(error) });
      }
    } finally {
      if (!this.disposed) {
        this.navigationBusy = false;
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
      const legacyLang: AppLanguage = (code === 'zh-Hans' || code === 'zh-Hant' || code === 'system') ? 'zh' : 'en';
      await AppLanguagePreferences.save(this.ctx(), legacyLang);
      this.languageChanged = true;
      this.languagePickerOpen = false;
      if (!this.disposed) {
        promptAction.showToast({ message: `${QmartI18n.t('language', this.locale)}: ${QmartI18n.languageName()}` });
      }
    } catch (err) {
      if (!this.disposed) {
        promptAction.showToast({ message: String(err) });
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
        promptAction.showToast({ message: QmartI18n.tf('self_update_check_failed', { 'err': String(err) }, this.locale) });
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
    this.telemetryBusy = true;
    this.telemetryEnabled = enabled;
    try {
      await QmartApi.setTelemetryEnabled(this.ctx(), enabled);
      if (!this.disposed) {
        const isZh = this.locale.startsWith('zh');
        promptAction.showToast({
          message: enabled
            ? (isZh ? '已开启匿名统计（IP 满 7 天自动清理）' : 'Anonymous telemetry enabled (IP auto-purged after 7 days)')
            : (isZh ? '已关闭匿名统计并清除终端 IP 记录' : 'Anonymous telemetry disabled and stored IP scrubbed')
        });
      }
    } catch (_) {
      // non-fatal
    } finally {
      if (!this.disposed) {
        this.telemetryBusy = false;
      }
    }
  }

  private async openExternalLegalUrl(url: string): Promise<void> {
    try {
      await this.ctx().startAbility({ action: 'ohos.want.action.viewData', uri: url });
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
                Circle()
                  .width(34)
                  .height(34)
                  .fill(preset.color)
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

      // 6. Theme Background & Auto-Hide Bottom Bar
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

      Row({ space: 12 }) {
        this.RowIconBadge($r('sys.symbol.arrow_down'), '#64748B')
        Text(QmartI18n.t('settings_auto_hide_bar', this.locale))
          .fontSize(15.5)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.colors().text)
          .layoutWeight(1)
        Toggle({ type: ToggleType.Switch, isOn: this.homeNavigationAutoHide })
          .selectedColor(this.accentColor)
          .enabled(!this.navigationBusy)
          .onChange((enabled: boolean) => this.changeNavigationAutoHide(enabled))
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
          label: QmartI18n.languageName(),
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

      // WebPush Settings
      Row({ space: 12 }) {
        this.RowIconBadge($r('sys.symbol.bell_fill'), '#EA580C')
        Text(QmartI18n.t('updates_push', this.locale))
          .fontSize(15.5)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.colors().text)
          .layoutWeight(1)

        QmartGlassButton({
          label: QmartI18n.t('settings_configure', this.locale),
          buttonHeight: 34,
          fontSize: 13,
          onTap: () => {
            this.pushDialogOpen = true;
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
          Text(this.locale.startsWith('zh') ? '匿名统计' : 'Anonymous Telemetry')
            .fontSize(15.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.colors().text)
          Text(this.locale.startsWith('zh')
            ? '仅用于版本与国家分布统计，终端 IP 满 7 天自动脱敏清理；关闭后停止上报并即时清除已存 IP'
            : 'Used only for version & country counts; IP auto-purged after 7 days. Turning off scrubs IP immediately.')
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
          Text(this.locale.startsWith('zh') ? 'Qmart Open Core 使用条款' : 'Qmart Open Core Terms')
            .fontSize(15.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.colors().text)
          Text(this.locale.startsWith('zh')
            ? '面向全球用户的开源应用目录，仅按区域展示并跳转官方 AppGallery / AppTest'
            : 'Global open-source catalog redirecting to official AppGallery / AppTest by region')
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
          onTap: () => this.openExternalLegalUrl('https://mart.qabc.net/open-core/terms')
        })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })

      Divider().strokeWidth(0.5).color(this.colors().border).margin({ left: 16, right: 16 })

      // 3. Qmart Open Core Privacy Policy
      Row({ space: 12 }) {
        Text(this.locale.startsWith('zh') ? 'Qmart Open Core 隐私政策' : 'Qmart Open Core Privacy')
          .fontSize(15.5)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.colors().text)
          .layoutWeight(1)
        QmartGlassButton({
          label: QmartI18n.t('view', this.locale),
          buttonHeight: 34,
          fontSize: 13,
          onTap: () => this.openExternalLegalUrl('https://mart.qabc.net/open-core/privacy')
        })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })

      Divider().strokeWidth(0.5).color(this.colors().border).margin({ left: 16, right: 16 })

      // 4. DMCA / Legal Takedown Channel
      Row({ space: 12 }) {
        Text(this.locale.startsWith('zh') ? 'DMCA / 侵权下架通道' : 'DMCA & Legal Takedown')
          .fontSize(15.5)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.colors().text)
          .layoutWeight(1)
        QmartGlassButton({
          label: QmartI18n.t('view', this.locale),
          buttonHeight: 34,
          fontSize: 13,
          onTap: () => this.openExternalLegalUrl('https://mart.qabc.net/dmca')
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

      Row() {
        Text(QmartI18n.t('settings_service_domain', this.locale)).fontSize(13).fontColor(this.colors().textSecondary)
        Blank()
        Text(QmartApi.getBaseUrl()).fontSize(13).fontWeight(FontWeight.Medium).fontColor(this.colors().text)
      }.width('100%')

      Row() {
        Text(QmartI18n.t('settings_release_repo', this.locale)).fontSize(13).fontColor(this.colors().textSecondary)
        Blank()
        Text('github.com/llnode/qmart-open-core')
          .fontSize(13)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.accentColor)
          .onClick(() => {
            this.ctx().startAbility({
              action: 'ohos.want.action.viewData',
              uri: 'https://github.com/llnode/qmart-open-core/releases'
            }).catch(() => {});
          })
      }.width('100%')
    }
    .width('100%')
    .padding(16)
    .backgroundColor(this.cardSurface())
    .borderRadius(22)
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
                Text(lang.name)
                  .fontSize(15)
                  .fontWeight(QmartI18n.currentChoice() === lang.tag ? FontWeight.Bold : FontWeight.Normal)
                  .fontColor(QmartI18n.currentChoice() === lang.tag ? this.accentColor : this.colors().text)
                  .layoutWeight(1)

                if (QmartI18n.currentChoice() === lang.tag) {
                  SymbolGlyph($r('sys.symbol.checkmark'))
                    .fontSize(16)
                    .fontColor([this.accentColor])
                }
              }
              .width('100%')
              .padding({ left: 14, right: 14, top: 10, bottom: 10 })
              .backgroundColor(
                QmartI18n.currentChoice() === lang.tag
                  ? (this.darkMode ? '#16233E' : '#EEF4FF')
                  : Color.Transparent
              )
              .borderRadius(12)
              .onClick(() => this.selectQmartLanguage(lang.tag))
            }, (lang: QmartLanguageOption) => `lang-${lang.tag}`)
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
              ? (this.locale.startsWith('zh')
                ? '检测到 GitHub 已发布新版本，点击下方前往 GitHub Releases 页面查看（本版本不包含侧载安装器）。'
                : 'A newer version is available on GitHub Releases.')
              : (this.locale.startsWith('zh')
                ? '当前安装的 Qmart Open Core 已是最新版本。'
                : 'Your Qmart Open Core build is up to date.')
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
              this.ctx().startAbility({
                action: 'ohos.want.action.viewData',
                uri: this.latestSelfInfo?.html_url || 'https://github.com/llnode/qmart-open-core/releases'
              }).catch(() => {});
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

  build() {
    Stack({ alignContent: Alignment.Top }) {
      AppThemeBackground()

      Scroll() {
        Column({ space: 20 }) {
          // Section 1: 外观与交互 (Appearance — App Icon, Tab Height, Liquid Glass, Light Effect, Accent, Background)
          Column({ space: 8 }) {
            this.SectionLabel(QmartI18n.t('appearance', this.locale))
            this.AppearanceGroup()
          }.width('100%')

          // Section 2: 语言与推送更新 (24 Languages, WebPush, Installed App Update Check)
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

          // Section 5: 关于 Qmart & Self-Update Check
          Column({ space: 8 }) {
            this.SectionLabel(QmartI18n.t('about_qmart', this.locale))
            this.AboutQmartGroup()
          }.width('100%')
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
      .scrollBar(BarState.Off)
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
          fixedWidth: 40,
          buttonHeight: 40,
          iconSize: 20,
          onTap: () => this.onBackPress()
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
        right: StoreLayout.inset(this.windowWidth),
        top: this.statusInset + 8,
        bottom: 8
      })
      .backgroundColor(Color.Transparent)

      if (this.pushDialogOpen) {
        UpdatePushDialog({ onClose: () => { this.pushDialogOpen = false; } })
      }
      if (this.languagePickerOpen) {
        this.LanguagePickerModal()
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

  pageTransition() {
    PageTransitionEnter(StorePageMotion.options(RouteType.Push)).slide(SlideEffect.Right).opacity(1).scale({ x: 1, y: 1 })
    PageTransitionEnter(StorePageMotion.stationary(RouteType.Pop)).translate({ x: 0 }).opacity(1).scale({ x: 1, y: 1 })
    PageTransitionExit(StorePageMotion.stationary(RouteType.Push)).translate({ x: 0 }).opacity(1).scale({ x: 1, y: 1 })
    PageTransitionExit(StorePageMotion.options(RouteType.Pop)).slide(SlideEffect.Right).opacity(1).scale({ x: 1, y: 1 })
  }
}
