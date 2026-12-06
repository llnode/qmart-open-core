import { common } from '@kit.AbilityKit';
import { isQmartWideUi } from '../data/DisplayLayoutPolicy';
import { OpenCoreStoreActions } from '../data/OpenCoreStoreActions';
import { QmartApi, QmartAppSummary, QmartExploreCard, QmartMediaItem } from '../data/QmartApi';
import { QmartI18n } from '../data/QmartI18n';
import { VerifiedShieldIcon } from './StoreShelves';

const COVER_DECODE_WIDTH = 760;
const COVER_DECODE_HEIGHT = 440;
const EXPLORE_CARD_RADIUS = 22;
const EXPLORE_CARD_BASE_BG = '#0A1224';
const EXPLORE_DOCK_BG = '#F00A1224';

/**
 * Clean edge-to-edge rounded HarmonyOS app icon (NO square background box!).
 * Uses bounded `sourceSize` + async decode so scrolling lists never stall uploading full 1024px bitmaps.
 */
@Component
export struct QmartAppIcon {
  @Prop iconUrl: string = '';
  @Prop fallbackText: string = 'Q';
  @Prop iconSize: number = 56;
  @Prop iconRadius: number = 14;
  @Prop showContour: boolean = false;

  private decodePx(): number {
    return Math.min(240, Math.max(96, Math.round(this.iconSize * 3)));
  }

  build() {
    if (this.iconUrl.length > 0) {
      Image(QmartApi.resolveUrl(this.iconUrl))
        .width(this.iconSize)
        .height(this.iconSize)
        .sourceSize({ width: this.decodePx(), height: this.decodePx() })
        .syncLoad(false)
        .autoResize(true)
        .borderRadius(this.iconRadius)
        .clip(true)
        .objectFit(ImageFit.Cover)
        .interpolation(ImageInterpolation.Medium)
        .backgroundColor(Color.Transparent)
        .border(this.showContour ? { width: 0.5, color: '#14000000' } : { width: 0 })
    } else {
      Column() {
        Text(this.fallbackText.length > 0 ? this.fallbackText.substring(0, 1).toUpperCase() : 'Q')
          .fontSize(Math.round(this.iconSize * 0.44))
          .fontWeight(FontWeight.Bold)
          .fontColor(Color.White)
      }
      .width(this.iconSize)
      .height(this.iconSize)
      .justifyContent(FlexAlign.Center)
      .alignItems(HorizontalAlign.Center)
      .borderRadius(this.iconRadius)
      .clip(true)
      .linearGradient({
        angle: 135,
        colors: [['#0A59F7', 0.0], ['#3B82F6', 1.0]]
      })
    }
  }
}

/**
 * Lightweight native HarmonyOS capsule CTA button ("安装" / "打开" / "更新") for scrolling lists & cards.
 * Intentionally avoids `Tabs` + `uiMaterial.ImmersiveMaterial` + live `backgroundBlurStyle` + `onAreaChange`
 * so 120Hz scrolling across dozens of rows incurs zero offscreen FBO blur passes or layout feedback loops.
 */
@Component
export struct AppGalleryPillButton {
  @Prop label: string = '';
  @Prop darkSurface: boolean = false;
  @Prop darkMode: boolean = false;
  @Prop filled: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  onTap: () => void = () => {};

  private bgColor(): ResourceColor {
    if (this.filled) {
      return '#0A59F7';
    }
    if (this.darkSurface) {
      return '#660D1528';
    }
    return this.darkMode ? '#272B36' : '#EBF2FF';
  }

  private fgColor(): ResourceColor {
    if (this.filled || this.darkSurface) {
      return Color.White;
    }
    return this.darkMode ? '#60A5FA' : '#0A59F7';
  }

  private rimColor(): ResourceColor {
    if (this.filled) {
      return '#26FFFFFF';
    }
    if (this.darkSurface) {
      return '#52FFFFFF';
    }
    return this.darkMode ? '#26FFFFFF' : '#240A59F7';
  }

  build() {
    Button({ type: ButtonType.Capsule, stateEffect: true }) {
      Text(this.label.length > 0 ? this.label : QmartI18n.t('view', this.locale))
        .fontSize(12.5)
        .fontWeight(FontWeight.Medium)
        .fontColor(this.fgColor())
        .maxLines(1)
        .textOverflow({ overflow: TextOverflow.Ellipsis })
    }
    .height(32)
    .constraintSize({ minWidth: 64 })
    .padding({ left: 15, right: 15 })
    .backgroundColor(this.bgColor())
    .border({ width: 0.6, color: this.rimColor() })
    .onClick(() => this.onTap())
  }
}

function safeAccentHex(raw?: string, fallback: string = '#172C53'): string {
  const c = (raw ?? '').trim();
  if (/^#[0-9a-fA-F]{6}$/.test(c) && c.toLowerCase() !== '#ffffff') {
    return c;
  }
  return fallback;
}

function isRealWideCover(url?: string): boolean {
  const u = (url ?? '').trim();
  return u.length > 0 && u.indexOf('/icon/') < 0;
}

/**
 * Resolves the single authoritative full-bleed cover image for an Explore card:
 * 1. The card's own editorial story header cover (`card.cover_url`)
 * 2. Primary app's bespoke/AI hero cover (`app.hero_cover_url`)
 * 3. Primary app's first preview screenshot
 */
function resolveCardCoverUrl(card: QmartExploreCard): string {
  if (card.cover_url && isRealWideCover(card.cover_url)) {
    return QmartApi.resolveUrl(card.cover_url);
  }
  for (let i = 0; i < card.apps.length; i++) {
    const app = card.apps[i];
    if (app.hero_cover_url && isRealWideCover(app.hero_cover_url)) {
      return QmartApi.resolveUrl(app.hero_cover_url);
    }
  }
  for (let i = 0; i < card.apps.length; i++) {
    const app = card.apps[i];
    if (app.preview_screenshots && app.preview_screenshots.length > 0 && isRealWideCover(app.preview_screenshots[0].url)) {
      return QmartApi.resolveUrl(app.preview_screenshots[0].url);
    }
  }
  return '';
}

/**
 * 1. HeroStoryCard — Official AppGallery PC/Phone tall editorial visual card (NO eyebrow above title).
 *    Uniform height on wide screens (356vp = 280vp visual stage + 76vp flush bottom tray) so rows align perfectly.
 */
@Component
export struct HeroStoryCard {
  @Prop card: QmartExploreCard;
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('windowWidth') windowWidth: number = 412;
  @StorageProp('windowHeight') windowHeight: number = 820;
  @StorageProp('qmartDisplayWide') displayWide: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  onOpenApp: (slug: string) => void = () => {};
  onOpenStory: (card: QmartExploreCard) => void = () => {};
  onAction: (target: string) => void = () => {};

  private isWide(): boolean {
    return isQmartWideUi(this.windowWidth, this.windowHeight, this.displayWide);
  }

  private stageHeight(): number {
    if (this.isWide()) {
      return (this.windowHeight > 0 && this.windowHeight < 500) ? 216 : 276;
    }
    return 244;
  }

  private resolveCoverUrl(): string {
    return resolveCardCoverUrl(this.card);
  }

  build() {
    // Full-bleed continuous artwork extending 100% edge-to-edge behind the bottom app dock
    Stack({ alignContent: Alignment.BottomStart }) {
      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 145,
          colors: [[safeAccentHex(this.card.accent_color, '#1E3A8A'), 0.0], [EXPLORE_CARD_BASE_BG, 0.74], [EXPLORE_CARD_BASE_BG, 1.0]]
        })

      if (this.resolveCoverUrl().length > 0 && isRealWideCover(this.resolveCoverUrl())) {
        Image(this.resolveCoverUrl())
          .width('100%')
          .height('100%')
          .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
          .syncLoad(false)
          .autoResize(true)
          .objectFit(ImageFit.Cover)
      } else if (this.card.apps.length > 0 && this.card.apps[0].icon_url) {
        Column() {
          QmartAppIcon({
            iconUrl: this.card.apps[0].icon_url ?? '',
            fallbackText: this.card.apps[0].name,
            iconSize: 86,
            iconRadius: 21,
            showContour: false
          })
        }
        .width('100%')
        .height('100%')
        .justifyContent(FlexAlign.Start)
        .alignItems(HorizontalAlign.Center)
        .padding({ top: 52 })
      }

      // Smooth seamless vertical atmospheric scrim melting to solid dock base at bottom corners
      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 180,
          colors: [['#00000000', 0.0], ['#14000000', 0.36], ['#8A0A1224', 0.66], ['#FF0A1224', 0.84], ['#FF0A1224', 1.0]]
        })

      // Bottom-anchored title + flush bottom app dock sharing exact outer corner radius
      Column({ space: 0 }) {
        Column({ space: 4 }) {
          Text(this.card.title)
            .fontSize(this.isWide() ? 22 : 21)
            .fontWeight(FontWeight.Bold)
            .fontColor(Color.White)
            .lineHeight(28)
            .maxLines(2)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
        }
        .width('100%')
        .padding({ left: 18, right: 18, bottom: 12 })
        .alignItems(HorizontalAlign.Start)

        Divider()
          .strokeWidth(0.5)
          .color('#26FFFFFF')

        if (this.card.apps.length >= 2) {
          Row({ space: 10 }) {
            ForEach(this.card.apps.slice(0, 5), (app: QmartAppSummary) => {
              Column() {
                QmartAppIcon({
                  iconUrl: app.icon_url ?? '',
                  fallbackText: app.name,
                  iconSize: 48,
                  iconRadius: 12,
                  showContour: false
                })
              }
              .onClick(() => this.onOpenApp(app.slug))
            }, (app: QmartAppSummary) => `hero-tray-${this.card.id}-${app.id}`)
          }
          .width('100%')
          .height(74)
          .justifyContent(FlexAlign.SpaceEvenly)
          .padding({ left: 14, right: 14 })
          .backgroundColor(EXPLORE_DOCK_BG)
          .borderRadius({ topLeft: 0, topRight: 0, bottomLeft: EXPLORE_CARD_RADIUS, bottomRight: EXPLORE_CARD_RADIUS })
          .clip(true)
        } else if (this.card.apps.length === 1) {
          Row({ space: 12 }) {
            QmartAppIcon({
              iconUrl: this.card.apps[0].icon_url ?? '',
              fallbackText: this.card.apps[0].name,
              iconSize: 46,
              iconRadius: 11,
              showContour: false
            })
            Column({ space: 2 }) {
              Text(this.card.apps[0].name)
                .fontSize(15)
                .fontWeight(FontWeight.Medium)
                .fontColor(Color.White)
                .maxLines(1)
                .textOverflow({ overflow: TextOverflow.Ellipsis })
              Text(this.card.apps[0].subtitle || this.card.apps[0].category)
                .fontSize(12)
                .fontColor('#CCFFFFFF')
                .maxLines(1)
                .textOverflow({ overflow: TextOverflow.Ellipsis })
            }
            .layoutWeight(1)
            .alignItems(HorizontalAlign.Start)

            AppGalleryPillButton({
              label: OpenCoreStoreActions.pillLabel(this.card.apps[0], this.locale),
              darkSurface: true,
              darkMode: this.darkMode,
              onTap: () => {
                const target = this.card.apps[0];
                const ctx = this.getUIContext().getHostContext() as common.UIAbilityContext;
                if (OpenCoreStoreActions.preferredOfficialStoreUrl(target).length > 0) {
                  OpenCoreStoreActions.openAppOfficialChannel(ctx, target, this.locale);
                } else {
                  this.onOpenApp(target.slug);
                }
              }
            })
          }
          .width('100%')
          .height(74)
          .padding({ left: 16, right: 16 })
          .backgroundColor(EXPLORE_DOCK_BG)
          .borderRadius({ topLeft: 0, topRight: 0, bottomLeft: EXPLORE_CARD_RADIUS, bottomRight: EXPLORE_CARD_RADIUS })
          .clip(true)
        } else {
          Row() {
            Text(this.card.subtitle || QmartI18n.t('view_story', this.locale))
              .fontSize(13)
              .fontColor('#D4E0F5')
              .layoutWeight(1)
              .maxLines(1)
            if (this.card.action_label.length > 0) {
              AppGalleryPillButton({
                label: this.card.action_label,
                darkSurface: true,
                darkMode: this.darkMode,
                onTap: () => this.onAction(this.card.action_target)
              })
            }
          }
          .width('100%')
          .height(70)
          .padding({ left: 16, right: 16 })
          .backgroundColor(EXPLORE_DOCK_BG)
          .borderRadius({ topLeft: 0, topRight: 0, bottomLeft: EXPLORE_CARD_RADIUS, bottomRight: EXPLORE_CARD_RADIUS })
          .clip(true)
        }
      }
      .width('100%')

      // Non-insetting crisp hairline rim overlay matching outer card corner radius
      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: this.darkMode ? '#1CFFFFFF' : '#14000000' })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.stageHeight() + 76)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(EXPLORE_CARD_BASE_BG)
    .onClick(() => {
      this.onOpenStory(this.card);
    })
  }
}

/**
 * 2. SpotlightAppCard — Uniform-height AppGallery editorial spotlight card matching HeroStoryCard (352vp wide / 320vp phone).
 *    NO eyebrow above title; crisp artwork + flush bottom app footer tray!
 */
@Component
export struct SpotlightAppCard {
  @Prop card: QmartExploreCard;
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('windowWidth') windowWidth: number = 412;
  @StorageProp('windowHeight') windowHeight: number = 820;
  @StorageProp('qmartDisplayWide') displayWide: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  onOpenApp: (slug: string) => void = () => {};
  onOpenStory: (card: QmartExploreCard) => void = () => {};
  onAction: (target: string) => void = () => {};

  private isWide(): boolean {
    return isQmartWideUi(this.windowWidth, this.windowHeight, this.displayWide);
  }

  private stageHeight(): number {
    if (this.isWide()) {
      return (this.windowHeight > 0 && this.windowHeight < 500) ? 216 : 276;
    }
    return 244;
  }

  private primaryApp(): QmartAppSummary | undefined {
    return this.card.apps.length > 0 ? this.card.apps[0] : undefined;
  }

  private backdropUrl(): string {
    return resolveCardCoverUrl(this.card);
  }

  build() {
    // Full-bleed continuous artwork extending 100% behind the translucent bottom app bar!
    Stack({ alignContent: Alignment.BottomStart }) {
      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 140,
          colors: [[safeAccentHex(this.card.accent_color, '#2B3266'), 0.0], [EXPLORE_CARD_BASE_BG, 0.74], [EXPLORE_CARD_BASE_BG, 1.0]]
        })

      if (this.backdropUrl().length > 0 && isRealWideCover(this.backdropUrl())) {
        Image(this.backdropUrl())
          .width('100%')
          .height('100%')
          .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
          .syncLoad(false)
          .autoResize(true)
          .objectFit(ImageFit.Cover)
      } else if (this.primaryApp()) {
        Column() {
          QmartAppIcon({
            iconUrl: this.primaryApp()!.icon_url ?? '',
            fallbackText: this.primaryApp()!.name,
            iconSize: 88,
            iconRadius: 21,
            showContour: false
          })
        }
        .width('100%')
        .height('100%')
        .justifyContent(FlexAlign.Start)
        .alignItems(HorizontalAlign.Center)
        .padding({ top: 52 })
      }

      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 180,
          colors: [['#00000000', 0.0], ['#14000000', 0.36], ['#8A0A1224', 0.66], ['#FF0A1224', 0.84], ['#FF0A1224', 1.0]]
        })

      Column({ space: 0 }) {
        Text(this.card.title || (this.primaryApp()?.name ?? QmartI18n.t('edit_pick', this.locale)))
          .fontSize(this.isWide() ? 22 : 20)
          .fontWeight(FontWeight.Bold)
          .fontColor(Color.White)
          .lineHeight(28)
          .maxLines(2)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
          .padding({ left: 18, right: 18, bottom: 12 })
          .width('100%')

        Divider()
          .strokeWidth(0.5)
          .color('#26FFFFFF')

        Row({ space: 12 }) {
          if (this.primaryApp()) {
            QmartAppIcon({
              iconUrl: this.primaryApp()!.icon_url ?? '',
              fallbackText: this.primaryApp()!.name,
              iconSize: 46,
              iconRadius: 11,
              showContour: false
            })
          }
          Column({ space: 2 }) {
            Text(this.primaryApp()?.name ?? this.card.title)
              .fontSize(15)
              .fontWeight(FontWeight.Medium)
              .fontColor(Color.White)
              .maxLines(1)
              .textOverflow({ overflow: TextOverflow.Ellipsis })
            Text(this.primaryApp()?.subtitle || this.card.subtitle || this.primaryApp()?.category || '')
              .fontSize(12)
              .fontColor('#CCFFFFFF')
              .maxLines(1)
              .textOverflow({ overflow: TextOverflow.Ellipsis })
          }
          .layoutWeight(1)
          .alignItems(HorizontalAlign.Start)

          AppGalleryPillButton({
            label: this.primaryApp()
              ? OpenCoreStoreActions.pillLabel(this.primaryApp(), this.locale)
              : (this.card.action_label || QmartI18n.t('view', this.locale)),
            darkSurface: true,
            darkMode: this.darkMode,
            onTap: () => {
              const app = this.primaryApp();
              if (app) {
                const ctx = this.getUIContext().getHostContext() as common.UIAbilityContext;
                if (OpenCoreStoreActions.preferredOfficialStoreUrl(app).length > 0) {
                  OpenCoreStoreActions.openAppOfficialChannel(ctx, app, this.locale);
                } else {
                  this.onOpenApp(app.slug);
                }
              } else if (this.card.action_target.length > 0) {
                this.onAction(this.card.action_target);
              }
            }
          })
        }
        .width('100%')
        .height(74)
        .padding({ left: 16, right: 16 })
        .backgroundColor(EXPLORE_DOCK_BG)
        .borderRadius({ topLeft: 0, topRight: 0, bottomLeft: EXPLORE_CARD_RADIUS, bottomRight: EXPLORE_CARD_RADIUS })
        .clip(true)
      }
      .width('100%')

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: this.darkMode ? '#1CFFFFFF' : '#14000000' })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.stageHeight() + 76)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(EXPLORE_CARD_BASE_BG)
    .onClick(() => {
      this.onOpenStory(this.card);
    })
  }
}

/**
 * 3. AppListShelfCard — Full-bleed continuous cover artwork + frosted bottom app list (NO nested cards, uses card.cover_url!).
 */
@Component
export struct AppListShelfCard {
  @Prop card: QmartExploreCard;
  @Prop fixedHeight: number = 0;
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  onOpenApp: (slug: string) => void = () => {};
  onOpenStory: (card: QmartExploreCard) => void = () => {};

  private coverUrl(): string {
    return resolveCardCoverUrl(this.card);
  }

  build() {
    Stack({ alignContent: Alignment.BottomStart }) {
      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 145,
          colors: [[safeAccentHex(this.card.accent_color, '#1E293B'), 0.0], ['#0B1120', 1.0]]
        })

      if (this.coverUrl().length > 0) {
        Image(this.coverUrl())
          .width('100%')
          .height('100%')
          .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
          .syncLoad(false)
          .autoResize(true)
          .objectFit(ImageFit.Cover)
      }

      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 180,
          colors: [['#08000000', 0.0], ['#24081020', 0.30], ['#A60A1224', 0.58], ['#FF0A1224', 0.80], ['#FF0A1224', 1.0]]
        })

      Column({ space: 0 }) {
        Row({ space: 8 }) {
          Text(this.card.title)
            .fontSize(21)
            .fontWeight(FontWeight.Bold)
            .fontColor(Color.White)
            .lineHeight(27)
            .maxLines(2)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
            .layoutWeight(1)
          SymbolGlyph($r('sys.symbol.chevron_right'))
            .fontSize(17)
            .fontColor(['#CCFFFFFF'])
        }
        .width('100%')
        .padding({ left: 18, right: 18, bottom: 12 })

        if (this.card.apps.length > 0) {
          Divider()
            .strokeWidth(0.5)
            .color('#26FFFFFF')

          Column({ space: 0 }) {
            ForEach(this.card.apps.slice(0, 3), (app: QmartAppSummary, idx: number) => {
              Column() {
                Row({ space: 12 }) {
                  QmartAppIcon({
                    iconUrl: app.icon_url ?? '',
                    fallbackText: app.name,
                    iconSize: 46,
                    iconRadius: 12
                  })
                  Column({ space: 2 }) {
                    Row({ space: 0 }) {
                      Text(app.name)
                        .fontSize(15)
                        .fontWeight(FontWeight.Medium)
                        .fontColor(Color.White)
                        .maxLines(1)
                        .textOverflow({ overflow: TextOverflow.Ellipsis })
                        .constraintSize({ maxWidth: '84%' })
                      if (app.is_claimed) {
                        VerifiedShieldIcon({ iconSize: 13 })
                      }
                    }
                    .width('100%')
                    .alignItems(VerticalAlign.Center)
                    Text(app.subtitle || `${app.category}${app.latest_version ? ' · v' + app.latest_version : ''}`)
                      .fontSize(12)
                      .fontColor('#CCFFFFFF')
                      .maxLines(1)
                      .textOverflow({ overflow: TextOverflow.Ellipsis })
                  }
                  .layoutWeight(1)
                  .alignItems(HorizontalAlign.Start)

                  AppGalleryPillButton({
                    label: OpenCoreStoreActions.pillLabel(app, this.locale),
                    darkSurface: true,
                    darkMode: this.darkMode,
                    onTap: () => {
                      const ctx = this.getUIContext().getHostContext() as common.UIAbilityContext;
                      if (OpenCoreStoreActions.preferredOfficialStoreUrl(app).length > 0) {
                        OpenCoreStoreActions.openAppOfficialChannel(ctx, app, this.locale);
                      } else {
                        this.onOpenApp(app.slug);
                      }
                    }
                  })
                }
                .width('100%')
                .padding({ top: 9, bottom: 9 })
                .onClick(() => this.onOpenApp(app.slug))

                if (idx < Math.min(this.card.apps.length, 3) - 1) {
                  Divider()
                    .strokeWidth(0.5)
                    .color('#22FFFFFF')
                    .margin({ left: 58 })
                }
              }
              .width('100%')
            }, (app: QmartAppSummary) => `shelf-${this.card.id}-${app.id}`)
          }
          .width('100%')
          .padding({ left: 16, right: 16, top: 6, bottom: 8 })
          .backgroundColor(EXPLORE_DOCK_BG)
          .borderRadius({ topLeft: 0, topRight: 0, bottomLeft: EXPLORE_CARD_RADIUS, bottomRight: EXPLORE_CARD_RADIUS })
          .clip(true)
        }
      }
      .width('100%')

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: this.darkMode ? '#1CFFFFFF' : '#14000000' })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.fixedHeight > 0 ? this.fixedHeight : 410)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(EXPLORE_CARD_BASE_BG)
    .onClick(() => this.onOpenStory(this.card))
  }
}

/**
 * 4. CollectionGridCard — Full-bleed continuous editorial collection card (uses card.cover_url, zero nested cards).
 */
@Component
export struct CollectionGridCard {
  @Prop card: QmartExploreCard;
  @Prop fixedHeight: number = 0;
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  onOpenApp: (slug: string) => void = () => {};
  onOpenStory: (card: QmartExploreCard) => void = () => {};

  private coverUrl(): string {
    return resolveCardCoverUrl(this.card);
  }

  build() {
    // Full-bleed continuous artwork extending behind BOTH the title and the bottom app list!
    Stack({ alignContent: Alignment.BottomStart }) {
      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 145,
          colors: [[safeAccentHex(this.card.accent_color, '#1E293B'), 0.0], ['#0B1120', 1.0]]
        })

      if (this.coverUrl().length > 0) {
        Image(this.coverUrl())
          .width('100%')
          .height('100%')
          .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
          .syncLoad(false)
          .autoResize(true)
          .objectFit(ImageFit.Cover)
      }

      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 180,
          colors: [['#08000000', 0.0], ['#24081020', 0.34], ['#990A1224', 0.60], ['#FF0A1224', 0.80], ['#FF0A1224', 1.0]]
        })

      Column({ space: 0 }) {
        Text(this.card.title)
          .fontSize(21)
          .fontWeight(FontWeight.Bold)
          .fontColor(Color.White)
          .lineHeight(27)
          .maxLines(2)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
          .padding({ left: 18, right: 18, bottom: 12 })
          .width('100%')

        if (this.card.apps.length > 0) {
          Divider()
            .strokeWidth(0.5)
            .color('#26FFFFFF')

          Column({ space: 0 }) {
            ForEach(this.card.apps.slice(0, 3), (app: QmartAppSummary, idx: number) => {
              Column() {
                Row({ space: 12 }) {
                  QmartAppIcon({
                    iconUrl: app.icon_url ?? '',
                    fallbackText: app.name,
                    iconSize: 46,
                    iconRadius: 12
                  })
                  Column({ space: 2 }) {
                    Text(app.name)
                      .fontSize(15)
                      .fontWeight(FontWeight.Medium)
                      .fontColor(Color.White)
                      .maxLines(1)
                      .textOverflow({ overflow: TextOverflow.Ellipsis })
                    Text(app.subtitle || app.category)
                      .fontSize(12)
                      .fontColor('#CCFFFFFF')
                      .maxLines(1)
                      .textOverflow({ overflow: TextOverflow.Ellipsis })
                  }
                  .layoutWeight(1)
                  .alignItems(HorizontalAlign.Start)

                  AppGalleryPillButton({
                    label: OpenCoreStoreActions.pillLabel(app, this.locale),
                    darkSurface: true,
                    darkMode: this.darkMode,
                    onTap: () => {
                      const ctx = this.getUIContext().getHostContext() as common.UIAbilityContext;
                      if (OpenCoreStoreActions.preferredOfficialStoreUrl(app).length > 0) {
                        OpenCoreStoreActions.openAppOfficialChannel(ctx, app, this.locale);
                      } else {
                        this.onOpenApp(app.slug);
                      }
                    }
                  })
                }
                .width('100%')
                .padding({ top: 9, bottom: 9 })
                .onClick(() => this.onOpenApp(app.slug))

                if (idx < Math.min(this.card.apps.length, 3) - 1) {
                  Divider()
                    .strokeWidth(0.5)
                    .color('#22FFFFFF')
                    .margin({ left: 58 })
                }
              }
            }, (app: QmartAppSummary) => `grid-${this.card.id}-${app.id}`)
          }
          .width('100%')
          .padding({ left: 16, right: 16, top: 6, bottom: 8 })
          .backgroundColor(EXPLORE_DOCK_BG)
          .borderRadius({ topLeft: 0, topRight: 0, bottomLeft: EXPLORE_CARD_RADIUS, bottomRight: EXPLORE_CARD_RADIUS })
          .clip(true)
        }
      }
      .width('100%')

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: this.darkMode ? '#1CFFFFFF' : '#14000000' })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.fixedHeight > 0 ? this.fixedHeight : 410)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(EXPLORE_CARD_BASE_BG)
    .onClick(() => this.onOpenStory(this.card))
  }
}

/**
 * 5. HorizontalCarouselCard — Single unified full-bleed wide editorial cover card with flush frosted bottom strip!
 *    ZERO nested cards ("无卡片套卡片") and showcases card.cover_url (story header art) edge-to-edge!
 */
@Component
export struct HorizontalCarouselCard {
  @Prop card: QmartExploreCard;
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('windowWidth') windowWidth: number = 412;
  @StorageProp('windowHeight') windowHeight: number = 820;
  @StorageProp('qmartDisplayWide') displayWide: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  onOpenApp: (slug: string) => void = () => {};
  onOpenStory: (card: QmartExploreCard) => void = () => {};
  onAction: (target: string) => void = () => {};

  private isWide(): boolean {
    return isQmartWideUi(this.windowWidth, this.windowHeight, this.displayWide);
  }

  private coverUrl(): string {
    return resolveCardCoverUrl(this.card);
  }

  @Builder
  private FramelessAppColumn(app: QmartAppSummary) {
    Row({ space: 10 }) {
      QmartAppIcon({
        iconUrl: app.icon_url ?? '',
        fallbackText: app.name,
        iconSize: 44,
        iconRadius: 11
      })
      Column({ space: 2 }) {
        Text(app.name)
          .fontSize(14.5)
          .fontWeight(FontWeight.Medium)
          .fontColor(Color.White)
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
        Text(app.subtitle || app.category)
          .fontSize(11.5)
          .fontColor('#CCFFFFFF')
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
      }
      .layoutWeight(1)
      .alignItems(HorizontalAlign.Start)

      AppGalleryPillButton({
                    label: OpenCoreStoreActions.pillLabel(app, this.locale),
                    darkSurface: true,
                    darkMode: this.darkMode,
                    onTap: () => {
                      const ctx = this.getUIContext().getHostContext() as common.UIAbilityContext;
                      if (OpenCoreStoreActions.preferredOfficialStoreUrl(app).length > 0) {
                        OpenCoreStoreActions.openAppOfficialChannel(ctx, app, this.locale);
                      } else {
                        this.onOpenApp(app.slug);
                      }
                    }
                  })
    }
    .width('100%')
    .padding({ left: 14, right: 14, top: 10, bottom: 10 })
    .onClick(() => this.onOpenApp(app.slug))
  }

  build() {
    Stack({ alignContent: Alignment.BottomStart }) {
      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 145,
          colors: [[safeAccentHex(this.card.accent_color, '#1E3A8A'), 0.0], ['#0B1222', 1.0]]
        })

      if (this.coverUrl().length > 0) {
        Image(this.coverUrl())
          .width('100%')
          .height('100%')
          .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
          .syncLoad(false)
          .autoResize(true)
          .objectFit(ImageFit.Cover)
      }

      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 180,
          colors: [['#08000000', 0.0], ['#20081020', 0.34], ['#990A1224', 0.64], ['#FF0A1224', 0.82], ['#FF0A1224', 1.0]]
        })

      Column({ space: 0 }) {
        Row({ space: 10 }) {
          Column({ space: 4 }) {
            Text(this.card.title)
              .fontSize(this.isWide() ? 23 : 21)
              .fontWeight(FontWeight.Bold)
              .fontColor(Color.White)
              .lineHeight(29)
              .maxLines(2)
              .textOverflow({ overflow: TextOverflow.Ellipsis })
            if (this.card.subtitle && this.card.subtitle.length > 0) {
              Text(this.card.subtitle)
                .fontSize(13)
                .fontColor('#D4E0F5')
                .maxLines(1)
                .textOverflow({ overflow: TextOverflow.Ellipsis })
            }
          }
          .layoutWeight(1)
          .alignItems(HorizontalAlign.Start)

          SymbolGlyph($r('sys.symbol.chevron_right'))
            .fontSize(18)
            .fontColor(['#CCFFFFFF'])
        }
        .width('100%')
        .padding({ left: 20, right: 20, bottom: 14 })

        if (this.card.apps.length > 0) {
          Divider()
            .strokeWidth(0.5)
            .color('#26FFFFFF')

          if (this.isWide()) {
            Row({ space: 0 }) {
              ForEach(this.card.apps.slice(0, 3), (app: QmartAppSummary, idx: number) => {
                Row({ space: 0 }) {
                  if (idx > 0) {
                    Column()
                      .width(0.5)
                      .height(42)
                      .backgroundColor('#26FFFFFF')
                  }
                  Column() {
                    this.FramelessAppColumn(app)
                  }
                  .layoutWeight(1)
                }
                .layoutWeight(1)
                .alignItems(VerticalAlign.Center)
              }, (app: QmartAppSummary) => `rail-wide-${this.card.id}-${app.id}`)
            }
            .width('100%')
            .padding({ left: 6, right: 6, top: 6, bottom: 6 })
            .backgroundColor(EXPLORE_DOCK_BG)
            .borderRadius({ topLeft: 0, topRight: 0, bottomLeft: EXPLORE_CARD_RADIUS, bottomRight: EXPLORE_CARD_RADIUS })
            .clip(true)
          } else {
            Column({ space: 0 }) {
              ForEach(this.card.apps.slice(0, 3), (app: QmartAppSummary, idx: number) => {
                Column() {
                  this.FramelessAppColumn(app)
                  if (idx < Math.min(this.card.apps.length, 3) - 1) {
                    Divider()
                      .strokeWidth(0.5)
                      .color('#22FFFFFF')
                      .margin({ left: 68, right: 14 })
                  }
                }
                .width('100%')
              }, (app: QmartAppSummary) => `rail-phone-${this.card.id}-${app.id}`)
            }
            .width('100%')
            .padding({ top: 4, bottom: 6 })
            .backgroundColor(EXPLORE_DOCK_BG)
            .borderRadius({ topLeft: 0, topRight: 0, bottomLeft: EXPLORE_CARD_RADIUS, bottomRight: EXPLORE_CARD_RADIUS })
            .clip(true)
          }
        }
      }
      .width('100%')

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: this.darkMode ? '#1CFFFFFF' : '#14000000' })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.isWide() ? 336 : 410)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(EXPLORE_CARD_BASE_BG)
    .onClick(() => this.onOpenStory(this.card))
  }
}

/**
 * 6. RankChartCard — Full-bleed continuous editorial cover card + frosted ranked top list (uses card.cover_url, ZERO nested cards).
 */
@Component
export struct RankChartCard {
  @Prop card: QmartExploreCard;
  @Prop fixedHeight: number = 0;
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  onOpenApp: (slug: string) => void = () => {};
  onOpenStory: (card: QmartExploreCard) => void = () => {};
  onAction: (target: string) => void = () => {};

  private coverUrl(): string {
    return resolveCardCoverUrl(this.card);
  }

  private rankColor(idx: number): string {
    if (idx === 0) {
      return '#FBBF24';
    }
    if (idx === 1) {
      return '#E2E8F0';
    }
    if (idx === 2) {
      return '#F59E0B';
    }
    return '#CBD5E1';
  }

  build() {
    Stack({ alignContent: Alignment.BottomStart }) {
      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 145,
          colors: [[safeAccentHex(this.card.accent_color, '#1E293B'), 0.0], ['#0B1120', 1.0]]
        })

      if (this.coverUrl().length > 0) {
        Image(this.coverUrl())
          .width('100%')
          .height('100%')
          .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
          .syncLoad(false)
          .autoResize(true)
          .objectFit(ImageFit.Cover)
      }

      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 180,
          colors: [['#08000000', 0.0], ['#24081020', 0.30], ['#A60A1224', 0.58], ['#FF0A1224', 0.80], ['#FF0A1224', 1.0]]
        })

      Column({ space: 0 }) {
        Row({ space: 8 }) {
          Text(this.card.title)
            .fontSize(21)
            .fontWeight(FontWeight.Bold)
            .fontColor(Color.White)
            .lineHeight(27)
            .maxLines(2)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
            .layoutWeight(1)

          SymbolGlyph($r('sys.symbol.chevron_right'))
            .fontSize(17)
            .fontColor(['#CCFFFFFF'])
        }
        .width('100%')
        .padding({ left: 18, right: 18, bottom: 12 })

        Divider()
          .strokeWidth(0.5)
          .color('#26FFFFFF')

        Column({ space: 0 }) {
          ForEach(this.card.apps.slice(0, 3), (app: QmartAppSummary, idx: number) => {
            Column() {
              Row({ space: 10 }) {
                Text(String(idx + 1))
                  .width(20)
                  .fontSize(16)
                  .fontWeight(FontWeight.Bold)
                  .fontColor(this.rankColor(idx))
                  .textAlign(TextAlign.Center)

                QmartAppIcon({
                  iconUrl: app.icon_url ?? '',
                  fallbackText: app.name,
                  iconSize: 46,
                  iconRadius: 12
                })

                Column({ space: 2 }) {
                  Text(app.name)
                    .fontSize(15)
                    .fontWeight(FontWeight.Medium)
                    .fontColor(Color.White)
                    .maxLines(1)
                    .textOverflow({ overflow: TextOverflow.Ellipsis })
                  Text(QmartI18n.tf('explore_card_meta', {
                    'cat': QmartI18n.tCategory(app.category, this.locale),
                    'count': String(app.download_count)
                  }, this.locale))
                    .fontSize(12)
                    .fontColor('#CCFFFFFF')
                    .maxLines(1)
                }
                .layoutWeight(1)
                .alignItems(HorizontalAlign.Start)

                AppGalleryPillButton({
                    label: OpenCoreStoreActions.pillLabel(app, this.locale),
                    darkSurface: true,
                    darkMode: this.darkMode,
                    onTap: () => {
                      const ctx = this.getUIContext().getHostContext() as common.UIAbilityContext;
                      if (OpenCoreStoreActions.preferredOfficialStoreUrl(app).length > 0) {
                        OpenCoreStoreActions.openAppOfficialChannel(ctx, app, this.locale);
                      } else {
                        this.onOpenApp(app.slug);
                      }
                    }
                  })
              }
              .width('100%')
              .padding({ top: 9, bottom: 9 })
              .onClick(() => this.onOpenApp(app.slug))

              if (idx < Math.min(this.card.apps.length, 3) - 1) {
                Divider()
                  .strokeWidth(0.5)
                  .color('#22FFFFFF')
                  .margin({ left: 84 })
              }
            }
            .width('100%')
          }, (app: QmartAppSummary) => `rank-${this.card.id}-${app.id}`)
        }
        .width('100%')
        .padding({ left: 16, right: 16, top: 6, bottom: 8 })
        .backgroundColor(EXPLORE_DOCK_BG)
        .borderRadius({ topLeft: 0, topRight: 0, bottomLeft: EXPLORE_CARD_RADIUS, bottomRight: EXPLORE_CARD_RADIUS })
        .clip(true)
      }
      .width('100%')

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: this.darkMode ? '#1CFFFFFF' : '#14000000' })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.fixedHeight > 0 ? this.fixedHeight : 410)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(EXPLORE_CARD_BASE_BG)
    .onClick(() => this.onOpenStory(this.card))
  }
}

/**
 * 7. EditorialBannerCard — Wide sleek promotional banner (NO eyebrow above title).
 */
@Component
export struct EditorialBannerCard {
  @Prop card: QmartExploreCard;
  @StorageProp('darkMode') darkMode: boolean = false;
  onOpenStory: (card: QmartExploreCard) => void = () => {};
  onAction: (target: string) => void = () => {};

  build() {
    Stack({ alignContent: Alignment.Center }) {
      if (resolveCardCoverUrl(this.card).length > 0) {
        Image(resolveCardCoverUrl(this.card))
          .width('100%')
          .height(148)
          .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
          .syncLoad(false)
          .autoResize(true)
          .objectFit(ImageFit.Cover)
      } else {
        Column()
          .width('100%')
          .height(148)
          .linearGradient({
            angle: 135,
            colors: [['#0A59F7', 0.0], ['#1D4ED8', 0.55], ['#1E293B', 1.0]]
          })
      }

      Column()
        .width('100%')
        .height(148)
        .linearGradient({
          angle: 90,
          colors: [['#E60B1224', 0.0], ['#B80B1224', 0.55], ['#380B1224', 1.0]]
        })

      Row({ space: 14 }) {
        Column({ space: 6 }) {
          Text(this.card.title)
            .fontSize(20)
            .fontWeight(FontWeight.Bold)
            .fontColor(Color.White)
            .maxLines(2)
          if (this.card.subtitle.length > 0) {
            Text(this.card.subtitle)
              .fontSize(13)
              .lineHeight(18)
              .fontColor('#CBD5E1')
              .maxLines(2)
          }
        }
        .layoutWeight(1)
        .alignItems(HorizontalAlign.Start)

        if (this.card.action_label.length > 0) {
          AppGalleryPillButton({
            label: this.card.action_label,
            darkSurface: true,
            darkMode: this.darkMode,
            onTap: () => this.onAction(this.card.action_target)
          })
        }
      }
      .width('100%')
      .padding({ left: 22, right: 22, top: 16, bottom: 16 })

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: this.darkMode ? '#1CFFFFFF' : '#14000000' })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(148)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(EXPLORE_CARD_BASE_BG)
    .onClick(() => {
      this.onOpenStory(this.card);
    })
  }
}

/**
 * 8. HeroMultiDockCard — Official AppGallery tall multi-app icon dock card (matches HeroStoryCard height, NO eyebrow).
 */
@Component
export struct HeroMultiDockCard {
  @Prop card: QmartExploreCard;
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('windowWidth') windowWidth: number = 412;
  @StorageProp('windowHeight') windowHeight: number = 820;
  @StorageProp('qmartDisplayWide') displayWide: boolean = false;
  onOpenApp: (slug: string) => void = () => {};
  onOpenStory: (card: QmartExploreCard) => void = () => {};
  onAction: (target: string) => void = () => {};

  private isWide(): boolean {
    return isQmartWideUi(this.windowWidth, this.windowHeight, this.displayWide);
  }

  private stageHeight(): number {
    if (this.isWide()) {
      return (this.windowHeight > 0 && this.windowHeight < 500) ? 216 : 276;
    }
    return 244;
  }

  build() {
    // Full-bleed continuous artwork extending 100% behind the 5-icon frosted bottom dock!
    Stack({ alignContent: Alignment.BottomStart }) {
      if (resolveCardCoverUrl(this.card).length > 0) {
        Image(resolveCardCoverUrl(this.card))
          .width('100%')
          .height('100%')
          .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
          .syncLoad(false)
          .autoResize(true)
          .objectFit(ImageFit.Cover)
      } else {
        Column()
          .width('100%')
          .height('100%')
          .linearGradient({
            angle: 135,
            colors: [['#2563EB', 0.0], ['#1D4ED8', 0.55], ['#0F172A', 1.0]]
          })
      }

      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 180,
          colors: [['#00000000', 0.0], ['#12000000', 0.36], ['#8A0A1224', 0.66], ['#FF0A1224', 0.84], ['#FF0A1224', 1.0]]
        })

      Column({ space: 0 }) {
        Text(this.card.title)
          .fontSize(this.isWide() ? 22 : 21)
          .fontWeight(FontWeight.Bold)
          .fontColor(Color.White)
          .lineHeight(28)
          .maxLines(2)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
          .padding({ left: 18, right: 18, bottom: 12 })
          .width('100%')

        Divider()
          .strokeWidth(0.5)
          .color('#26FFFFFF')

        Row({ space: 10 }) {
          ForEach(this.card.apps.slice(0, 5), (app: QmartAppSummary) => {
            Column({ space: 4 }) {
              QmartAppIcon({
                iconUrl: app.icon_url ?? '',
                fallbackText: app.name,
                iconSize: 44,
                iconRadius: 11,
                showContour: false
              })
              Text(app.name)
                .fontSize(10)
                .fontColor('#E2ECFF')
                .maxLines(1)
                .width(54)
                .textAlign(TextAlign.Center)
            }
            .onClick(() => this.onOpenApp(app.slug))
          }, (app: QmartAppSummary) => `multidock-${this.card.id}-${app.id}`)
        }
        .width('100%')
        .height(76)
        .justifyContent(FlexAlign.SpaceEvenly)
        .padding({ left: 12, right: 12 })
        .backgroundColor(EXPLORE_DOCK_BG)
        .borderRadius({ topLeft: 0, topRight: 0, bottomLeft: EXPLORE_CARD_RADIUS, bottomRight: EXPLORE_CARD_RADIUS })
        .clip(true)
      }
      .width('100%')

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: this.darkMode ? '#1CFFFFFF' : '#14000000' })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.stageHeight() + 76)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(EXPLORE_CARD_BASE_BG)
    .onClick(() => {
      this.onOpenStory(this.card);
    })
  }
}

/**
 * 9. ScreenshotShowcaseCard — Single unified full-bleed cover card using card.cover_url (ZERO nested boxes!).
 */
@Component
export struct ScreenshotShowcaseCard {
  @Prop card: QmartExploreCard;
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('windowWidth') windowWidth: number = 412;
  @StorageProp('windowHeight') windowHeight: number = 820;
  @StorageProp('qmartDisplayWide') displayWide: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  onOpenApp: (slug: string) => void = () => {};
  onOpenStory: (card: QmartExploreCard) => void = () => {};

  private isWide(): boolean {
    return isQmartWideUi(this.windowWidth, this.windowHeight, this.displayWide);
  }

  private primary(): QmartAppSummary | undefined {
    return this.card.apps.length > 0 ? this.card.apps[0] : undefined;
  }

  private coverUrl(): string {
    return resolveCardCoverUrl(this.card);
  }

  build() {
    Stack({ alignContent: Alignment.BottomStart }) {
      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 145,
          colors: [[safeAccentHex(this.card.accent_color, '#1E293B'), 0.0], ['#0B1120', 1.0]]
        })

      if (this.coverUrl().length > 0) {
        Image(this.coverUrl())
          .width('100%')
          .height('100%')
          .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
          .syncLoad(false)
          .autoResize(true)
          .objectFit(ImageFit.Cover)
      }

      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 180,
          colors: [['#06000000', 0.0], ['#1C081020', 0.36], ['#8A0A1224', 0.66], ['#FF0A1224', 0.84], ['#FF0A1224', 1.0]]
        })

      Column({ space: 0 }) {
        Column({ space: 4 }) {
          Text(this.card.title)
            .fontSize(this.isWide() ? 23 : 20)
            .fontWeight(FontWeight.Bold)
            .fontColor(Color.White)
            .lineHeight(28)
            .maxLines(2)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
          if (this.card.subtitle && this.card.subtitle.length > 0) {
            Text(this.card.subtitle)
              .fontSize(13)
              .fontColor('#D4E0F5')
              .maxLines(1)
              .textOverflow({ overflow: TextOverflow.Ellipsis })
          }
        }
        .width('100%')
        .padding({ left: 20, right: 20, bottom: 14 })
        .alignItems(HorizontalAlign.Start)

        if (this.primary()) {
          Divider()
            .strokeWidth(0.5)
            .color('#26FFFFFF')

          Row({ space: 12 }) {
            QmartAppIcon({
              iconUrl: this.primary()!.icon_url ?? '',
              fallbackText: this.primary()!.name,
              iconSize: 46,
              iconRadius: 12
            })
            Column({ space: 2 }) {
              Text(this.primary()!.name)
                .fontSize(15)
                .fontWeight(FontWeight.Medium)
                .fontColor(Color.White)
                .maxLines(1)
                .textOverflow({ overflow: TextOverflow.Ellipsis })
              Text(this.primary()!.subtitle || this.primary()!.category)
                .fontSize(12)
                .fontColor('#CCFFFFFF')
                .maxLines(1)
                .textOverflow({ overflow: TextOverflow.Ellipsis })
            }
            .layoutWeight(1)
            .alignItems(HorizontalAlign.Start)

            AppGalleryPillButton({
              label: OpenCoreStoreActions.pillLabel(this.primary(), this.locale),
              darkSurface: true,
              darkMode: this.darkMode,
              onTap: () => {
                const target = this.primary();
                if (!target) { return; }
                const ctx = this.getUIContext().getHostContext() as common.UIAbilityContext;
                if (OpenCoreStoreActions.preferredOfficialStoreUrl(target).length > 0) {
                  OpenCoreStoreActions.openAppOfficialChannel(ctx, target, this.locale);
                } else {
                  this.onOpenApp(target.slug);
                }
              }
            })
          }
          .width('100%')
          .height(74)
          .padding({ left: 18, right: 18 })
          .backgroundColor(EXPLORE_DOCK_BG)
          .borderRadius({ topLeft: 0, topRight: 0, bottomLeft: EXPLORE_CARD_RADIUS, bottomRight: EXPLORE_CARD_RADIUS })
          .clip(true)
          .onClick(() => this.onOpenApp(this.primary()!.slug))
        }
      }
      .width('100%')

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: this.darkMode ? '#1CFFFFFF' : '#14000000' })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.isWide() ? 344 : 318)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(EXPLORE_CARD_BASE_BG)
    .onClick(() => this.onOpenStory(this.card))
  }
}

/**
 * 10. TwoColumnPairCard — Single unified full-bleed continuous cover card showcasing card.cover_url + 2 paired apps!
 *     ZERO nested cards ("无卡片套卡片") and aligns cleanly with sibling Explore cards!
 */
@Component
export struct TwoColumnPairCard {
  @Prop card: QmartExploreCard;
  @Prop fixedHeight: number = 0;
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  onOpenApp: (slug: string) => void = () => {};
  onOpenStory: (card: QmartExploreCard) => void = () => {};

  private coverUrl(): string {
    return resolveCardCoverUrl(this.card);
  }

  build() {
    Stack({ alignContent: Alignment.BottomStart }) {
      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 145,
          colors: [[safeAccentHex(this.card.accent_color, '#14357A'), 0.0], ['#0B1736', 1.0]]
        })

      if (this.coverUrl().length > 0) {
        Image(this.coverUrl())
          .width('100%')
          .height('100%')
          .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
          .syncLoad(false)
          .autoResize(true)
          .objectFit(ImageFit.Cover)
      }

      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 180,
          colors: [['#08000000', 0.0], ['#24081020', 0.34], ['#9E0A1224', 0.60], ['#FF0A1224', 0.80], ['#FF0A1224', 1.0]]
        })

      Column({ space: 0 }) {
        Row({ space: 8 }) {
          Text(this.card.title)
            .fontSize(21)
            .fontWeight(FontWeight.Bold)
            .fontColor(Color.White)
            .lineHeight(27)
            .maxLines(2)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
            .layoutWeight(1)
          SymbolGlyph($r('sys.symbol.chevron_right'))
            .fontSize(17)
            .fontColor(['#CCFFFFFF'])
        }
        .width('100%')
        .padding({ left: 18, right: 18, bottom: 12 })

        if (this.card.apps.length > 0) {
          Divider()
            .strokeWidth(0.5)
            .color('#26FFFFFF')

          Column({ space: 0 }) {
            ForEach(this.card.apps.slice(0, 2), (app: QmartAppSummary, idx: number) => {
              Column() {
                Row({ space: 12 }) {
                  QmartAppIcon({
                    iconUrl: app.icon_url ?? '',
                    fallbackText: app.name,
                    iconSize: 48,
                    iconRadius: 12,
                    showContour: false
                  })
                  Column({ space: 2 }) {
                    Text(app.name)
                      .fontSize(15)
                      .fontWeight(FontWeight.Medium)
                      .fontColor(Color.White)
                      .maxLines(1)
                      .textOverflow({ overflow: TextOverflow.Ellipsis })
                    Text(app.subtitle || app.category)
                      .fontSize(12)
                      .fontColor('#CCFFFFFF')
                      .maxLines(1)
                      .textOverflow({ overflow: TextOverflow.Ellipsis })
                  }
                  .layoutWeight(1)
                  .alignItems(HorizontalAlign.Start)

                  AppGalleryPillButton({
                    label: OpenCoreStoreActions.pillLabel(app, this.locale),
                    darkSurface: true,
                    darkMode: this.darkMode,
                    onTap: () => {
                      const ctx = this.getUIContext().getHostContext() as common.UIAbilityContext;
                      if (OpenCoreStoreActions.preferredOfficialStoreUrl(app).length > 0) {
                        OpenCoreStoreActions.openAppOfficialChannel(ctx, app, this.locale);
                      } else {
                        this.onOpenApp(app.slug);
                      }
                    }
                  })
                }
                .width('100%')
                .padding({ top: 10, bottom: 10 })
                .onClick(() => this.onOpenApp(app.slug))

                if (idx < Math.min(this.card.apps.length, 2) - 1) {
                  Divider()
                    .strokeWidth(0.5)
                    .color('#22FFFFFF')
                    .margin({ left: 60 })
                }
              }
              .width('100%')
            }, (app: QmartAppSummary) => `pair-${this.card.id}-${app.id}`)
          }
          .width('100%')
          .padding({ left: 16, right: 16, top: 6, bottom: 8 })
          .backgroundColor(EXPLORE_DOCK_BG)
          .borderRadius({ topLeft: 0, topRight: 0, bottomLeft: EXPLORE_CARD_RADIUS, bottomRight: EXPLORE_CARD_RADIUS })
          .clip(true)
        }
      }
      .width('100%')

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: this.darkMode ? '#1CFFFFFF' : '#14000000' })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.fixedHeight > 0 ? this.fixedHeight : 386)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(EXPLORE_CARD_BASE_BG)
    .onClick(() => this.onOpenStory(this.card))
  }
}

/**
 * Dispatcher component rendering all 10 Explore card types cleanly.
 */
@Component
export struct ExploreCardSection {
  @Prop card: QmartExploreCard;
  @Prop fixedHeight: number = 0;
  onOpenApp: (slug: string) => void = () => {};
  onOpenStory: (card: QmartExploreCard) => void = () => {};
  onAction: (target: string) => void = () => {};

  build() {
    Column() {
      if (this.card.card_type === 'hero_story') {
        HeroStoryCard({ card: this.card, onOpenApp: this.onOpenApp, onOpenStory: this.onOpenStory, onAction: this.onAction })
      } else if (this.card.card_type === 'hero_multi_dock') {
        HeroMultiDockCard({ card: this.card, onOpenApp: this.onOpenApp, onOpenStory: this.onOpenStory, onAction: this.onAction })
      } else if (this.card.card_type === 'spotlight_app') {
        SpotlightAppCard({ card: this.card, onOpenApp: this.onOpenApp, onOpenStory: this.onOpenStory, onAction: this.onAction })
      } else if (this.card.card_type === 'screenshot_showcase') {
        ScreenshotShowcaseCard({ card: this.card, onOpenApp: this.onOpenApp, onOpenStory: this.onOpenStory })
      } else if (this.card.card_type === 'app_list_shelf') {
        AppListShelfCard({ card: this.card, fixedHeight: this.fixedHeight, onOpenApp: this.onOpenApp, onOpenStory: this.onOpenStory })
      } else if (this.card.card_type === 'collection_grid') {
        CollectionGridCard({ card: this.card, fixedHeight: this.fixedHeight, onOpenApp: this.onOpenApp, onOpenStory: this.onOpenStory })
      } else if (this.card.card_type === 'horizontal_carousel') {
        HorizontalCarouselCard({ card: this.card, onOpenApp: this.onOpenApp, onOpenStory: this.onOpenStory, onAction: this.onAction })
      } else if (this.card.card_type === 'two_column_pair') {
        TwoColumnPairCard({ card: this.card, fixedHeight: this.fixedHeight, onOpenApp: this.onOpenApp, onOpenStory: this.onOpenStory })
      } else if (this.card.card_type === 'rank_chart') {
        RankChartCard({ card: this.card, fixedHeight: this.fixedHeight, onOpenApp: this.onOpenApp, onOpenStory: this.onOpenStory, onAction: this.onAction })
      } else {
        EditorialBannerCard({ card: this.card, onOpenStory: this.onOpenStory, onAction: this.onAction })
      }
    }
    .width('100%')
  }
}

export function previewShotsForCard(app: QmartAppSummary): QmartMediaItem[] {
  return app.preview_screenshots ?? [];
}
