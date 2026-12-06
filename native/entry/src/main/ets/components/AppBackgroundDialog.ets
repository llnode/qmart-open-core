import { common } from '@kit.AbilityKit';
import { AppearanceMode, AppearancePreferences } from '../data/AppearancePreferences';
import { AppBackgroundPreferences } from '../data/AppBackgroundPreferences';
import { QMART_DEFAULT_ACCENT } from '../data/QmartAppearance';
import { QmartI18n } from '../data/QmartI18n';
import { errorText } from '../jobs/ErrorText';
import { Palette } from '../theme/Palette';
import { StoreLayout } from '../theme/StoreDesign';
import { AppThemeArtwork } from './AppThemeBackground';
import { QmartGlassButton } from './QmartGlassButton';

@CustomDialog
export struct AppBackgroundDialog {
  controller?: CustomDialogController;
  @StorageProp('darkMode') private darkMode: boolean = false;
  @StorageProp('appearanceMode') private savedAppearance: string = 'system';
  @StorageProp('windowHeight') private windowHeight: number = 760;
  @StorageProp('qmartLocale') private locale: string = 'zh-Hans';
  @StorageProp('qmartRtl') private isRtl: boolean = false;
  @StorageProp('qmartAccent') private accentColor: string = QMART_DEFAULT_ACCENT;
  @State private theme: string = 'default';
  @State private fit: string = 'cover';
  @State private photo: string = '';
  @State private uri: string = '';
  @State private appearance: AppearanceMode = 'system';
  @State private containerOpacity: number = 100;
  @State private photoMaskOpacity: number = 0;
  @State private picking: boolean = false;
  @State private saving: boolean = false;
  @State private message: string = '';
  private disposed: boolean = false;
  private context?: common.UIAbilityContext;

  private colors(): Palette { return Palette.forMode(this.darkMode); }

  private themeTitle(theme: string): string {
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

  private fitTitle(fit: string): string {
    if (fit === 'fill') {
      return QmartI18n.t('bg_fit_fill', this.locale);
    }
    if (fit === 'contain') {
      return QmartI18n.t('bg_fit_contain', this.locale);
    }
    return QmartI18n.t('bg_fit_cover', this.locale);
  }

  aboutToAppear(): void {
    this.context = this.getUIContext().getHostContext() as common.UIAbilityContext;
    const state = AppBackgroundPreferences.current();
    this.theme = state.theme;
    this.fit = state.fit;
    this.photo = state.photo;
    this.uri = state.uri;
    this.appearance = AppearancePreferences.normalize(this.savedAppearance);
    this.containerOpacity = state.containerOpacity;
    this.photoMaskOpacity = state.photoMaskOpacity;
  }

  aboutToDisappear(): void {
    this.disposed = true;
    if (this.context && !this.saving) AppBackgroundPreferences.discard(this.context, this.photo);
  }

  private async pick(): Promise<void> {
    const context = this.context;
    if (!context || this.picking || this.saving) return;
    this.picking = true;
    this.message = '';
    try {
      const photo = await AppBackgroundPreferences.pickPhoto(context);
      if (!photo) return;
      if (this.disposed) {
        await AppBackgroundPreferences.discard(context, photo);
        return;
      }
      AppBackgroundPreferences.discard(context, this.photo);
      this.photo = photo;
      this.uri = AppBackgroundPreferences.photoUri(context, photo);
      this.theme = 'photo';
    } catch (error) {
      if (!this.disposed) this.message = errorText(error);
    } finally { if (!this.disposed) this.picking = false; }
  }

  private async save(): Promise<void> {
    const context = this.context;
    if (!context || this.picking || this.saving) return;
    this.saving = true;
    this.message = '';
    try {
      await AppBackgroundPreferences.save(context, this.theme, this.fit, this.photo, this.appearance, this.containerOpacity,
        this.photoMaskOpacity);
      this.controller?.close();
    } catch (error) {
      if (!this.disposed) this.message = errorText(error);
    } finally {
      this.saving = false;
      if (this.disposed) await AppBackgroundPreferences.discard(context, this.photo);
    }
  }

  @Builder
  private themeOption(theme: string) {
    Button({ type: ButtonType.Normal }) {
      Column({ space: 5 }) {
        Stack({ alignContent: Alignment.BottomEnd }) {
          AppThemeArtwork({
            theme: theme,
            darkMode: this.appearance === 'system' ? this.darkMode : this.appearance === 'dark',
            miniature: true
          })
          if (this.theme === theme) {
            SymbolGlyph($r('sys.symbol.checkmark')).fontSize(11).fontColor([Color.White])
              .width(19).height(19).align(Alignment.Center).borderRadius(10)
              .backgroundColor(this.accentColor).margin(4)
          }
        }.height(38).width('100%').borderRadius(8).clip(true)
          .border({ width: 1, color: this.theme === theme ? this.accentColor : this.colors().border, radius: 8 })
        Text(this.themeTitle(theme)).fontSize(12).maxLines(1)
          .fontColor(this.theme === theme ? this.accentColor : this.colors().textSecondary)
      }.width('100%')
    }.layoutWeight(1).padding(2).backgroundColor(Color.Transparent).borderRadius(9)
      .accessibilitySelected(this.theme === theme).enabled(!this.picking && !this.saving)
      .id('background-preset-' + theme).onClick(() => { this.theme = theme; })
  }

  @Builder
  private appearanceOption(mode: AppearanceMode, labelKey: string) {
    Button(QmartI18n.t(labelKey, this.locale), { type: ButtonType.Normal }).layoutWeight(1).height(40)
      .fontSize(13).fontColor(this.appearance === mode ? this.accentColor : this.colors().text)
      .backgroundColor(this.appearance === mode ? this.colors().accentSoft : this.colors().fill).borderRadius(11)
      .accessibilitySelected(this.appearance === mode).enabled(!this.saving)
      .id('background-appearance-' + mode).onClick(() => { this.appearance = mode; })
  }

  @Builder
  private preview(dark: boolean) {
    Stack({ alignContent: Alignment.Center }) {
      AppThemeArtwork({
        theme: this.theme,
        fit: this.fit,
        photoUri: this.uri,
        photoMaskOpacity: this.photoMaskOpacity,
        darkMode: dark
      })
      Column({ space: 7 }) {
        Row() {
          Text(QmartI18n.t('tab_explore', this.locale)).fontSize(14).fontWeight(FontWeight.Bold)
            .fontColor(Palette.forMode(dark).text).layoutWeight(1)
          if (this.appearance === 'system') {
            Text(QmartI18n.t(dark ? 'bg_dark' : 'bg_light', this.locale))
              .fontSize(10).fontColor(Palette.forMode(dark).textBody)
          }
        }.width('100%')
        Row({ space: 5 }) {
          SymbolGlyph($r('sys.symbol.magnifyingglass')).fontSize(11).fontColor([Palette.forMode(dark).textSecondary])
          Text(QmartI18n.t('search_placeholder', this.locale))
            .fontSize(10).maxLines(1).textOverflow({ overflow: TextOverflow.Ellipsis })
            .fontColor(Palette.forMode(dark).textSecondary).layoutWeight(1)
        }.width('100%').height(24).padding({ left: 7, right: 7 }).borderRadius(12)
          .backgroundColor(dark ? '#9924262C' : '#B8FFFFFF')
          .border({ width: 0.6, color: dark ? '#29FFFFFF' : '#1F000000' })
        Row({ space: 6 }) {
          Image($r('app.media.app_icon')).width(24).height(24).borderRadius(6).interpolation(ImageInterpolation.High)
          Text('Qmart').fontSize(11.5).fontWeight(FontWeight.Medium).fontColor(Palette.forMode(dark).text)
            .layoutWeight(1).maxLines(1).textOverflow({ overflow: TextOverflow.Ellipsis })
          Text(QmartI18n.t('install', this.locale))
            .fontSize(9.5).fontWeight(FontWeight.Medium).fontColor(Color.White)
            .padding({ left: 7, right: 7, top: 3, bottom: 3 })
            .backgroundColor(this.accentColor).borderRadius(9)
        }.width('100%').height(36).padding({ left: 7, right: 7 }).borderRadius(10)
          .backgroundColor(Palette.containerPaint(Palette.forMode(dark).surface, this.containerOpacity))
      }.width('100%').padding(9)
    }.layoutWeight(1).height(116).borderRadius(14).clip(true).id(dark ? 'background-preview-dark' : 'background-preview-light')
      .border({ width: 1, color: Palette.forMode(dark).border, radius: 14 })
  }

  @Builder
  private opacityControl(labelKey: string, controlId: string, photoMask: boolean) {
    Column({ space: 2 }) {
      Row() {
        Text(QmartI18n.t(labelKey, this.locale)).fontSize(13).fontColor(this.colors().text).layoutWeight(1)
        Text((photoMask ? this.photoMaskOpacity : this.containerOpacity) + '%')
          .fontSize(12).fontColor(this.colors().textSecondary).id(controlId + '-value')
      }.width('100%')
      Slider({
        value: photoMask ? this.photoMaskOpacity : this.containerOpacity,
        min: 0,
        max: 100,
        step: 1,
        style: SliderStyle.InSet
      }).width('100%').height(34).selectedColor(this.accentColor)
        .trackColor(this.colors().border).enabled(!this.saving).id(controlId)
        .accessibilityText(QmartI18n.t(labelKey, this.locale)).onChange((value: number) => {
          if (photoMask) this.photoMaskOpacity = value;
          else this.containerOpacity = value;
        })
    }.width('100%')
  }

  @Builder
  private photoLayout() {
    Row({ space: 6 }) {
      ForEach(['cover', 'fill', 'contain'], (fit: string) => {
        Button(this.fitTitle(fit), { type: ButtonType.Capsule }).layoutWeight(1).height(36)
          .fontSize(12).fontColor(this.fit === fit ? this.accentColor : this.colors().textSecondary)
          .backgroundColor(this.fit === fit ? this.colors().accentSoft : this.colors().fill)
          .accessibilitySelected(this.fit === fit).enabled(!this.picking && !this.saving)
          .id('background-fit-' + fit).onClick(() => { this.fit = fit; })
      }, (fit: string) => fit)
    }.width('100%')
  }

  build() {
    Scroll() {
      Column({ space: 13 }) {
        Row({ space: 8 }) {
          Text(QmartI18n.t('settings_theme_bg', this.locale)).fontSize(20).fontWeight(FontWeight.Bold)
            .fontColor(this.colors().text).layoutWeight(1)
          QmartGlassButton({
            symbol: $r('sys.symbol.xmark'),
            fixedWidth: 34,
            buttonHeight: 34,
            iconSize: 15,
            enabledState: !this.saving,
            onTap: (): void => { this.controller?.close(); }
          })
        }.width('100%')
        Row({ space: 7 }) {
          if (this.appearance === 'system') {
            this.preview(false)
            this.preview(true)
          } else {
            this.preview(this.appearance === 'dark')
          }
        }.width('100%')
        Row({ space: 6 }) {
          this.appearanceOption('system', 'bg_follow_system')
          this.appearanceOption('light', 'bg_light')
          this.appearanceOption('dark', 'bg_dark')
        }.width('100%')
        Row({ space: 6 }) {
          ForEach(AppBackgroundPreferences.choices(), (theme: string) => { this.themeOption(theme) },
            (theme: string) => theme)
        }.width('100%')
        Row({ space: 8 }) {
          if (this.photo) {
            Button(QmartI18n.t('settings_theme_photo', this.locale), { type: ButtonType.Capsule }).layoutWeight(1).height(38)
              .fontSize(12).fontColor(this.theme === 'photo' ? this.accentColor : this.colors().text)
              .backgroundColor(this.theme === 'photo' ? this.colors().accentSoft : this.colors().fill)
              .enabled(!this.picking && !this.saving).accessibilitySelected(this.theme === 'photo')
              .id('background-custom-select').onClick(() => { this.theme = 'photo'; })
          }
          Button(
            QmartI18n.t(this.picking ? 'bg_processing_photo' : (this.photo ? 'bg_change_photo' : 'bg_choose_photo'), this.locale),
            { type: ButtonType.Capsule }
          ).layoutWeight(1).height(38).fontSize(12)
            .fontColor(this.accentColor).backgroundColor(this.colors().fill)
            .enabled(!this.picking && !this.saving).id('background-photo-picker').onClick(() => this.pick())
        }.width('100%')
        if (this.theme === 'photo') {
          this.photoLayout()
          this.opacityControl('bg_photo_mask_opacity', 'background-photo-opacity', true)
        }
        this.opacityControl('bg_card_opacity', 'background-opacity', false)
        if (this.message) {
          Text(this.message).fontSize(12).fontColor(this.colors().danger).width('100%')
        }
        QmartGlassButton({
          label: QmartI18n.t('bg_apply_theme', this.locale),
          filled: true,
          fillWidth: true,
          buttonHeight: 44,
          fontSize: 14.5,
          busy: this.saving,
          enabledState: !this.picking && !this.saving && (this.theme !== 'photo' || !!this.uri),
          onTap: () => this.save()
        })
      }.width('100%').padding(18)
    }.width('calc(100% - 40vp)').constraintSize({ maxWidth: StoreLayout.sheetWidth, maxHeight: Math.max(250, this.windowHeight - 56) })
      .direction(this.isRtl ? Direction.Rtl : Direction.Ltr)
      .scrollBar(BarState.Off).borderRadius(StoreLayout.dialogRadius).backgroundColor(this.colors().surface)
  }
}
