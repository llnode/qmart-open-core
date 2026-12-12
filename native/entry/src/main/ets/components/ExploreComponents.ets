import { common } from '@kit.AbilityKit';
import { isQmartWideUi } from '../data/DisplayLayoutPolicy';
import { OpenCoreStoreActions } from '../data/OpenCoreStoreActions';
import { QmartApi, QmartAppSummary, QmartExploreCard, QmartMediaItem } from '../data/QmartApi';
import { QmartI18n } from '../data/QmartI18n';
import { VerifiedShieldIcon } from './StoreShelves';

const COVER_DECODE_WIDTH = 760;
const COVER_DECODE_HEIGHT = 440;
const EXPLORE_CARD_RADIUS = 22;

export function safeAccentHex(raw?: string, fallback: string = '#172C53'): string {
  const c = (raw ?? '').trim();
  if (/^#[0-9a-fA-F]{6}$/.test(c) && c.toLowerCase() !== '#ffffff') {
    return c;
  }
  return fallback;
}

/**
 * Computes a contrast-safe brand tonal hex from `accent_color` so white editorial
 * headlines stay legible while preserving each card's brand hue (steel blue, velvet
 * burgundy, emerald, ocean blue) instead of crushing covers into pitch-black #0A1224.
 */
export function resolveCardTonalHex(raw: string | undefined, darkMode: boolean, fallback: string = '#1E3A5F'): string {
  const clean = safeAccentHex(raw, fallback).replace('#', '');
  const r = parseInt(clean.substring(0, 2), 16);
  const g = parseInt(clean.substring(2, 4), 16);
  const b = parseInt(clean.substring(4, 6), 16);
  const luma = 0.299 * r + 0.587 * g + 0.114 * b;
  const maxLuma = darkMode ? 52 : 76;
  const minLuma = darkMode ? 24 : 38;
  let nr = r;
  let ng = g;
  let nb = b;
  if (luma > maxLuma && luma > 0) {
    const scale = maxLuma / luma;
    nr = Math.round(r * scale);
    ng = Math.round(g * scale);
    nb = Math.round(b * scale);
  } else if (luma < minLuma) {
    const lift = minLuma - luma;
    nr = Math.round(r + lift * 0.72);
    ng = Math.round(g + lift * 0.88);
    nb = Math.round(b + lift * 1.15);
  }
  const toHex = (v: number): string => Math.max(0, Math.min(255, v)).toString(16).padStart(2, '0');
  return `#${toHex(nr)}${toHex(ng)}${toHex(nb)}`;
}

export function withCardAlpha(hex6: string, alphaHex: string): string {
  const clean = hex6.replace('#', '');
  if (clean.length === 6) {
    return `#${alphaHex}${clean}`;
  }
  return `#${alphaHex}1E3A5F`;
}

export function exploreDockBg(accent: string | undefined, darkMode: boolean, fallback: string = '#1E3A5F'): string {
  return darkMode ? resolveCardTonalHex(accent, true, fallback) : '#FFFFFFFF';
}

export function exploreDockPrimaryInk(darkMode: boolean): ResourceColor {
  return darkMode ? Color.White : '#18181B';
}

export function exploreDockSecondaryInk(darkMode: boolean): string {
  return darkMode ? '#CCFFFFFF' : '#64748B';
}

export function exploreDockDividerColor(darkMode: boolean): string {
  return darkMode ? '#24FFFFFF' : '#ECEEF2';
}

export function exploreCardRimColor(darkMode: boolean): string {
  return darkMode ? '#1CFFFFFF' : '#18000000';
}

export function exploreStageBgStops(
  accent: string | undefined,
  darkMode: boolean,
  fallback: string = '#1E3A5F'
): Array<[ResourceColor, number]> {
  const topHex = safeAccentHex(accent, fallback);
  const tonalHex = resolveCardTonalHex(accent, darkMode, fallback);
  return [[topHex, 0.0], [tonalHex, 1.0]];
}

export function exploreStageScrimStops(
  accent: string | undefined,
  darkMode: boolean,
  fallback: string = '#1E3A5F'
): Array<[ResourceColor, number]> {
  const tonalHex = resolveCardTonalHex(accent, darkMode, fallback);
  if (darkMode) {
    return [
      ['#00000000', 0.0],
      [withCardAlpha(tonalHex, '12'), 0.36],
      [withCardAlpha(tonalHex, '99'), 0.72],
      [withCardAlpha(tonalHex, 'FF'), 1.0]
    ];
  }
  return [
    ['#00000000', 0.0],
    [withCardAlpha(tonalHex, '0D'), 0.42],
    [withCardAlpha(tonalHex, '85'), 0.76],
    [withCardAlpha(tonalHex, 'CC'), 1.0]
  ];
}

export function fullBleedExploreTonalHex(raw: string | undefined, darkMode: boolean, fallback: string = '#1E3A5F'): string {
  const clean = safeAccentHex(raw, fallback).replace('#', '');
  const r = parseInt(clean.substring(0, 2), 16);
  const g = parseInt(clean.substring(2, 4), 16);
  const b = parseInt(clean.substring(4, 6), 16);
  const luma = 0.299 * r + 0.587 * g + 0.114 * b;
  const maxLuma = darkMode ? 44 : 60;
  const minLuma = darkMode ? 20 : 34;
  let nr = r;
  let ng = g;
  let nb = b;
  if (luma > maxLuma && luma > 0) {
    const scale = maxLuma / luma;
    nr = Math.round(r * scale);
    ng = Math.round(g * scale);
    nb = Math.round(b * scale);
  } else if (luma < minLuma) {
    const lift = minLuma - luma;
    nr = Math.round(r + lift * 0.72);
    ng = Math.round(g + lift * 0.88);
    nb = Math.round(b + lift * 1.15);
  }
  const toHex = (v: number): string => Math.max(0, Math.min(255, v)).toString(16).padStart(2, '0');
  return `#${toHex(nr)}${toHex(ng)}${toHex(nb)}`;
}

export function fullBleedTitleScrimStops(
  accent: string | undefined,
  darkMode: boolean,
  fallback: string = '#1E3A5F'
): Array<[ResourceColor, number]> {
  const tonalHex = fullBleedExploreTonalHex(accent, darkMode, fallback);
  return darkMode
    ? [
        ['#00000000', 0.0],
        [withCardAlpha(tonalHex, '78'), 0.48],
        [withCardAlpha(tonalHex, 'CC'), 1.0]
      ]
    : [
        ['#00000000', 0.0],
        [withCardAlpha(tonalHex, '68'), 0.48],
        [withCardAlpha(tonalHex, 'BF'), 1.0]
      ];
}

export function fullBleedDockScrimStops(
  accent: string | undefined,
  darkMode: boolean,
  fallback: string = '#1E3A5F'
): Array<[ResourceColor, number]> {
  const tonalHex = fullBleedExploreTonalHex(accent, darkMode, fallback);
  return darkMode
    ? [
        [withCardAlpha(tonalHex, 'CC'), 0.0],
        [withCardAlpha(tonalHex, 'E0'), 1.0]
      ]
    : [
        [withCardAlpha(tonalHex, 'BF'), 0.0],
        [withCardAlpha(tonalHex, 'D1'), 1.0]
      ];
}

/**
 * Single continuous gradient applied once to the outer bottom overlay container
 * wrapping both title and app list — eliminates any horizontal join seam or divider.
 */
export function fullBleedUnifiedOverlayStops(
  accent: string | undefined,
  darkMode: boolean,
  fallback: string = '#1E3A5F',
  tallDock: boolean = false
): Array<[ResourceColor, number]> {
  const tonalHex = fullBleedExploreTonalHex(accent, darkMode, fallback);
  const mid1 = tallDock ? 0.14 : 0.22;
  const mid2 = tallDock ? 0.28 : 0.42;
  const solid = tallDock ? 0.42 : 0.62;
  return darkMode
    ? [
        ['#00000000', 0.0],
        [withCardAlpha(tonalHex, '3B'), mid1],
        [withCardAlpha(tonalHex, 'A8'), mid2],
        [withCardAlpha(tonalHex, 'D1'), solid],
        [withCardAlpha(tonalHex, 'E3'), 1.0]
      ]
    : [
        ['#00000000', 0.0],
        [withCardAlpha(tonalHex, '2E'), mid1],
        [withCardAlpha(tonalHex, '94'), mid2],
        [withCardAlpha(tonalHex, 'C2'), solid],
        [withCardAlpha(tonalHex, 'D4'), 1.0]
      ];
}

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
 * Lightweight native HarmonyOS capsule CTA button ("AppGallery" / "AppTest" / "View") for scrolling lists & cards.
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
  @StorageProp('qmartAccent') accentColor: string = '#0A59F7';
  onTap: () => void = () => {};

  private safeAccent(): string {
    return safeAccentHex(this.accentColor, '#0A59F7');
  }

  private bgColor(): ResourceColor {
    if (this.filled) {
      return this.safeAccent();
    }
    if (this.darkSurface) {
      return '#36FFFFFF';
    }
    return this.darkMode ? '#272B36' : withCardAlpha(this.safeAccent(), '1A');
  }

  private fgColor(): ResourceColor {
    if (this.filled || this.darkSurface) {
      return Color.White;
    }
    return this.darkMode ? '#60A5FA' : this.safeAccent();
  }

  private rimColor(): ResourceColor {
    if (this.filled) {
      return '#40FFFFFF';
    }
    if (this.darkSurface) {
      return '#5CFFFFFF';
    }
    return this.darkMode ? '#26FFFFFF' : withCardAlpha(this.safeAccent(), '2B');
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

function safeOpenCoreActionLabel(raw: string, locale: string): string {
  const clean = (raw || '').trim();
  const low = clean.toLowerCase();
  if (
    clean.length === 0 ||
    clean === '安装' ||
    clean === '安裝' ||
    low === 'install' ||
    low === 'get'
  ) {
    return QmartI18n.t('view', locale);
  }
  return clean;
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
  @StorageProp('qmartFullHdImages') fullHdImages: boolean = false;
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
    // Full-bleed continuous studio artwork spanning 100% of card behind title + translucent brand-tinted app dock
    Stack({ alignContent: Alignment.BottomStart }) {
      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 145,
          colors: exploreStageBgStops(this.card.accent_color, this.darkMode, '#1E3A8A')
        })

      if (this.resolveCoverUrl().length > 0 && isRealWideCover(this.resolveCoverUrl())) {
        if (this.fullHdImages) {
          Image(this.resolveCoverUrl())
            .width('100%')
            .height('100%')
            .syncLoad(false)
            .autoResize(false)
            .interpolation(ImageInterpolation.Medium)
            .objectFit(ImageFit.Cover)
        } else {
          Image(this.resolveCoverUrl())
            .width('100%')
            .height('100%')
            .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
            .syncLoad(false)
            .autoResize(true)
            .objectFit(ImageFit.Cover)
        }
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

      Column({ space: 0 }) {
        Column({ space: 4 }) {
          Text(this.card.title)
            .fontSize(this.isWide() ? 22 : 21)
            .fontWeight(FontWeight.Bold)
            .fontColor(Color.White)
            .lineHeight(28)
            .maxLines(2)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
            .textShadow({ radius: 8, color: '#45000000', offsetX: 0, offsetY: 1 })
        }
        .width('100%')
        .padding({ left: 18, right: 18, top: 48, bottom: 10 })
        .alignItems(HorizontalAlign.Start)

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
            }, (app: QmartAppSummary) => `hero-tray-${this.card.id}-${app.id}-${app.latest_version ?? ''}`)
          }
          .width('100%')
          .height(74)
          .justifyContent(FlexAlign.SpaceEvenly)
          .padding({ left: 14, right: 14 })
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
                .fontColor('#EBFFFFFF')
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
        } else {
          Row() {
            Text(this.card.subtitle || QmartI18n.t('view_story', this.locale))
              .fontSize(13)
              .fontColor('#EBFFFFFF')
              .layoutWeight(1)
              .maxLines(1)
            if (this.card.action_label.length > 0) {
              AppGalleryPillButton({
                label: safeOpenCoreActionLabel(this.card.action_label, this.locale),
                darkSurface: true,
                darkMode: this.darkMode,
                onTap: () => this.onAction(this.card.action_target)
              })
            }
          }
          .width('100%')
          .height(70)
          .padding({ left: 16, right: 16 })
        }
      }
      .width('100%')
      .linearGradient({
        angle: 180,
        colors: fullBleedUnifiedOverlayStops(this.card.accent_color, this.darkMode, '#1E3A8A', false)
      })

      // Non-insetting crisp hairline rim overlay matching outer card corner radius
      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: exploreCardRimColor(this.darkMode) })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.stageHeight() + 76)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(fullBleedExploreTonalHex(this.card.accent_color, this.darkMode, '#1E3A8A'))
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
  @StorageProp('qmartFullHdImages') fullHdImages: boolean = false;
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
    // Full-bleed continuous studio artwork behind headline + translucent brand-tinted app dock
    Stack({ alignContent: Alignment.BottomStart }) {
      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 140,
          colors: exploreStageBgStops(this.card.accent_color, this.darkMode, '#2B3266')
        })

      if (this.backdropUrl().length > 0 && isRealWideCover(this.backdropUrl())) {
        if (this.fullHdImages) {
          Image(this.backdropUrl())
            .width('100%')
            .height('100%')
            .syncLoad(false)
            .autoResize(false)
            .interpolation(ImageInterpolation.Medium)
            .objectFit(ImageFit.Cover)
        } else {
          Image(this.backdropUrl())
            .width('100%')
            .height('100%')
            .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
            .syncLoad(false)
            .autoResize(true)
            .objectFit(ImageFit.Cover)
        }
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

      Column({ space: 0 }) {
        Column() {
          Text(this.card.title || (this.primaryApp()?.name ?? QmartI18n.t('edit_pick', this.locale)))
            .fontSize(this.isWide() ? 22 : 20)
            .fontWeight(FontWeight.Bold)
            .fontColor(Color.White)
            .lineHeight(28)
            .maxLines(2)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
            .textShadow({ radius: 8, color: '#45000000', offsetX: 0, offsetY: 1 })
            .width('100%')
        }
        .width('100%')
        .padding({ left: 18, right: 18, top: 48, bottom: 10 })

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
              .fontColor('#EBFFFFFF')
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
      }
      .width('100%')
      .linearGradient({
        angle: 180,
        colors: fullBleedUnifiedOverlayStops(this.card.accent_color, this.darkMode, '#2B3266', false)
      })

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: exploreCardRimColor(this.darkMode) })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.stageHeight() + 76)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(fullBleedExploreTonalHex(this.card.accent_color, this.darkMode, '#2B3266'))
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
  @StorageProp('qmartFullHdImages') fullHdImages: boolean = false;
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
          colors: exploreStageBgStops(this.card.accent_color, this.darkMode, '#1E293B')
        })

      if (this.coverUrl().length > 0) {
        if (this.fullHdImages) {
          Image(this.coverUrl())
            .width('100%')
            .height('100%')
            .syncLoad(false)
            .autoResize(false)
            .interpolation(ImageInterpolation.Medium)
            .objectFit(ImageFit.Cover)
        } else {
          Image(this.coverUrl())
            .width('100%')
            .height('100%')
            .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
            .syncLoad(false)
            .autoResize(true)
            .objectFit(ImageFit.Cover)
        }
      }

      Column({ space: 0 }) {
        Row({ space: 8 }) {
          Text(this.card.title)
            .fontSize(21)
            .fontWeight(FontWeight.Bold)
            .fontColor(Color.White)
            .lineHeight(27)
            .maxLines(2)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
            .textShadow({ radius: 8, color: '#45000000', offsetX: 0, offsetY: 1 })
            .layoutWeight(1)
          SymbolGlyph($r('sys.symbol.chevron_right'))
            .fontSize(17)
            .fontColor(['#E6FFFFFF'])
        }
        .width('100%')
        .padding({ left: 18, right: 18, top: 48, bottom: 8 })

        if (this.card.apps.length > 0) {
          Column({ space: 0 }) {
            ForEach(this.card.apps.slice(0, 3), (app: QmartAppSummary) => {
              Row({ space: 12 }) {
                QmartAppIcon({
                  iconUrl: app.icon_url ?? '',
                  fallbackText: app.name,
                  iconSize: 46,
                  iconRadius: 12,
                  showContour: false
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
                      VerifiedShieldIcon({ iconSize: 13, onDarkSurface: true })
                    }
                  }
                  .width('100%')
                  .alignItems(VerticalAlign.Center)
                  Text(app.subtitle || `${app.category}${app.latest_version ? ' · v' + app.latest_version : ''}`)
                    .fontSize(12)
                    .fontColor('#EBFFFFFF')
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
            }, (app: QmartAppSummary) => `shelf-${this.card.id}-${app.id}-${app.latest_version ?? ''}-${app.appgallery_url ?? ''}-${app.apptest_url ?? ''}`)
          }
          .width('100%')
          .padding({ left: 16, right: 16, top: 4, bottom: 10 })
        }
      }
      .width('100%')
      .linearGradient({
        angle: 180,
        colors: fullBleedUnifiedOverlayStops(this.card.accent_color, this.darkMode, '#1E293B', this.card.apps.length >= 2)
      })

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: exploreCardRimColor(this.darkMode) })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.fixedHeight > 0 ? this.fixedHeight : 410)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(fullBleedExploreTonalHex(this.card.accent_color, this.darkMode, '#1E293B'))
    .onClick(() => this.onOpenStory(this.card))
  }
}

/**
 * 4. CollectionGridCard — Full-bleed continuous editorial collection card (uses card.cover_url, zero nested cards).
 */
@Component
export struct CollectionGridCard {
  @StorageProp('qmartFullHdImages') fullHdImages: boolean = false;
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
          colors: exploreStageBgStops(this.card.accent_color, this.darkMode, '#1E293B')
        })

      if (this.coverUrl().length > 0) {
        if (this.fullHdImages) {
          Image(this.coverUrl())
            .width('100%')
            .height('100%')
            .syncLoad(false)
            .autoResize(false)
            .interpolation(ImageInterpolation.Medium)
            .objectFit(ImageFit.Cover)
        } else {
          Image(this.coverUrl())
            .width('100%')
            .height('100%')
            .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
            .syncLoad(false)
            .autoResize(true)
            .objectFit(ImageFit.Cover)
        }
      }

      Column({ space: 0 }) {
        Column() {
          Text(this.card.title)
            .fontSize(21)
            .fontWeight(FontWeight.Bold)
            .fontColor(Color.White)
            .lineHeight(27)
            .maxLines(2)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
            .textShadow({ radius: 8, color: '#45000000', offsetX: 0, offsetY: 1 })
            .width('100%')
        }
        .width('100%')
        .padding({ left: 18, right: 18, top: 48, bottom: 8 })

        if (this.card.apps.length > 0) {
          Column({ space: 0 }) {
            ForEach(this.card.apps.slice(0, 3), (app: QmartAppSummary) => {
              Row({ space: 12 }) {
                QmartAppIcon({
                  iconUrl: app.icon_url ?? '',
                  fallbackText: app.name,
                  iconSize: 46,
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
                    .fontColor('#EBFFFFFF')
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
            }, (app: QmartAppSummary) => `grid-${this.card.id}-${app.id}-${app.latest_version ?? ''}-${app.appgallery_url ?? ''}-${app.apptest_url ?? ''}`)
          }
          .width('100%')
          .padding({ left: 16, right: 16, top: 4, bottom: 10 })
        }
      }
      .width('100%')
      .linearGradient({
        angle: 180,
        colors: fullBleedUnifiedOverlayStops(this.card.accent_color, this.darkMode, '#1E293B', this.card.apps.length >= 2)
      })

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: exploreCardRimColor(this.darkMode) })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.fixedHeight > 0 ? this.fixedHeight : 410)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(fullBleedExploreTonalHex(this.card.accent_color, this.darkMode, '#1E293B'))
    .onClick(() => this.onOpenStory(this.card))
  }
}

/**
 * 5. HorizontalCarouselCard — Single unified full-bleed wide editorial cover card with flush frosted bottom strip!
 *    ZERO nested cards ("无卡片套卡片") and showcases card.cover_url (story header art) edge-to-edge!
 */
@Component
export struct HorizontalCarouselCard {
  @StorageProp('qmartFullHdImages') fullHdImages: boolean = false;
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
        iconRadius: 11,
        showContour: false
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
          .fontColor('#EBFFFFFF')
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
          colors: exploreStageBgStops(this.card.accent_color, this.darkMode, '#1E3A8A')
        })

      if (this.coverUrl().length > 0) {
        if (this.fullHdImages) {
          Image(this.coverUrl())
            .width('100%')
            .height('100%')
            .syncLoad(false)
            .autoResize(false)
            .interpolation(ImageInterpolation.Medium)
            .objectFit(ImageFit.Cover)
        } else {
          Image(this.coverUrl())
            .width('100%')
            .height('100%')
            .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
            .syncLoad(false)
            .autoResize(true)
            .objectFit(ImageFit.Cover)
        }
      }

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
              .textShadow({ radius: 8, color: '#45000000', offsetX: 0, offsetY: 1 })
            if (this.card.subtitle && this.card.subtitle.length > 0) {
              Text(this.card.subtitle)
                .fontSize(13)
                .fontColor('#EBF2FF')
                .maxLines(1)
                .textOverflow({ overflow: TextOverflow.Ellipsis })
            }
          }
          .layoutWeight(1)
          .alignItems(HorizontalAlign.Start)

          SymbolGlyph($r('sys.symbol.chevron_right'))
            .fontSize(18)
            .fontColor(['#E6FFFFFF'])
        }
        .width('100%')
        .padding({ left: 20, right: 20, top: 48, bottom: 10 })

        if (this.card.apps.length > 0) {
          if (this.isWide()) {
            Row({ space: 0 }) {
              ForEach(this.card.apps.slice(0, 3), (app: QmartAppSummary) => {
                Column() {
                  this.FramelessAppColumn(app)
                }
                .layoutWeight(1)
              }, (app: QmartAppSummary) => `rail-wide-${this.card.id}-${app.id}-${app.latest_version ?? ''}-${app.appgallery_url ?? ''}-${app.apptest_url ?? ''}`)
            }
            .width('100%')
            .padding({ left: 6, right: 6, top: 4, bottom: 8 })
          } else {
            Column({ space: 0 }) {
              ForEach(this.card.apps.slice(0, 3), (app: QmartAppSummary) => {
                this.FramelessAppColumn(app)
              }, (app: QmartAppSummary) => `rail-phone-${this.card.id}-${app.id}-${app.latest_version ?? ''}-${app.appgallery_url ?? ''}-${app.apptest_url ?? ''}`)
            }
            .width('100%')
            .padding({ top: 4, bottom: 8 })
          }
        }
      }
      .width('100%')
      .linearGradient({
        angle: 180,
        colors: fullBleedUnifiedOverlayStops(this.card.accent_color, this.darkMode, '#1E3A8A', !this.isWide() && this.card.apps.length >= 2)
      })

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: exploreCardRimColor(this.darkMode) })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.isWide() ? 336 : 410)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(fullBleedExploreTonalHex(this.card.accent_color, this.darkMode, '#1E3A8A'))
    .onClick(() => this.onOpenStory(this.card))
  }
}

/**
 * 6. RankChartCard — Full-bleed continuous editorial cover card + frosted ranked top list (uses card.cover_url, ZERO nested cards).
 */
@Component
export struct RankChartCard {
  @StorageProp('qmartFullHdImages') fullHdImages: boolean = false;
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
      return '#F1F5F9';
    }
    if (idx === 2) {
      return '#F59E0B';
    }
    return '#E2E8F0';
  }

  build() {
    Stack({ alignContent: Alignment.BottomStart }) {
      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 145,
          colors: exploreStageBgStops(this.card.accent_color, this.darkMode, '#1E293B')
        })

      if (this.coverUrl().length > 0) {
        if (this.fullHdImages) {
          Image(this.coverUrl())
            .width('100%')
            .height('100%')
            .syncLoad(false)
            .autoResize(false)
            .interpolation(ImageInterpolation.Medium)
            .objectFit(ImageFit.Cover)
        } else {
          Image(this.coverUrl())
            .width('100%')
            .height('100%')
            .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
            .syncLoad(false)
            .autoResize(true)
            .objectFit(ImageFit.Cover)
        }
      }

      Column({ space: 0 }) {
        Row({ space: 8 }) {
          Text(this.card.title)
            .fontSize(21)
            .fontWeight(FontWeight.Bold)
            .fontColor(Color.White)
            .lineHeight(27)
            .maxLines(2)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
            .textShadow({ radius: 8, color: '#45000000', offsetX: 0, offsetY: 1 })
            .layoutWeight(1)

          SymbolGlyph($r('sys.symbol.chevron_right'))
            .fontSize(17)
            .fontColor(['#E6FFFFFF'])
        }
        .width('100%')
        .padding({ left: 18, right: 18, top: 48, bottom: 8 })

        Column({ space: 0 }) {
          ForEach(this.card.apps.slice(0, 3), (app: QmartAppSummary, idx: number) => {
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
                Text(`★ ${(app.composite_rating ?? 4.0).toFixed(1)} · ${QmartI18n.tCategory(app.category, this.locale)}`)
                  .fontSize(12)
                  .fontColor('#EBFFFFFF')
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
          }, (app: QmartAppSummary) => `rank-${this.card.id}-${app.id}-${app.latest_version ?? ''}-${app.composite_rating ?? 0}-${app.appgallery_url ?? ''}-${app.apptest_url ?? ''}`)
        }
        .width('100%')
        .padding({ left: 16, right: 16, top: 4, bottom: 10 })
      }
      .width('100%')
      .linearGradient({
        angle: 180,
        colors: fullBleedUnifiedOverlayStops(this.card.accent_color, this.darkMode, '#1E293B', this.card.apps.length >= 2)
      })

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: exploreCardRimColor(this.darkMode) })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.fixedHeight > 0 ? this.fixedHeight : 410)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(fullBleedExploreTonalHex(this.card.accent_color, this.darkMode, '#1E293B'))
    .onClick(() => this.onOpenStory(this.card))
  }
}

/**
 * 7. EditorialBannerCard — Wide sleek promotional banner (NO eyebrow above title).
 */
@Component
export struct EditorialBannerCard {
  @StorageProp('qmartFullHdImages') fullHdImages: boolean = false;
  @Prop card: QmartExploreCard;
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  onOpenStory: (card: QmartExploreCard) => void = () => {};
  onAction: (target: string) => void = () => {};

  build() {
    Stack({ alignContent: Alignment.Center }) {
      if (resolveCardCoverUrl(this.card).length > 0) {
        if (this.fullHdImages) {
          Image(resolveCardCoverUrl(this.card))
            .width('100%')
            .height(148)
            .syncLoad(false)
            .autoResize(false)
            .interpolation(ImageInterpolation.Medium)
            .objectFit(ImageFit.Cover)
        } else {
          Image(resolveCardCoverUrl(this.card))
            .width('100%')
            .height(148)
            .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
            .syncLoad(false)
            .autoResize(true)
            .objectFit(ImageFit.Cover)
        }
      } else {
        Column()
          .width('100%')
          .height(148)
          .linearGradient({
            angle: 135,
            colors: exploreStageBgStops(this.card.accent_color, this.darkMode, '#1D4ED8')
          })
      }

      Column()
        .width('100%')
        .height(148)
        .linearGradient({
          angle: 90,
          colors: this.darkMode
            ? [
                [withCardAlpha(resolveCardTonalHex(this.card.accent_color, true, '#1D4ED8'), 'E0'), 0.0],
                [withCardAlpha(resolveCardTonalHex(this.card.accent_color, true, '#1D4ED8'), 'A6'), 0.55],
                [withCardAlpha(resolveCardTonalHex(this.card.accent_color, true, '#1D4ED8'), '2E'), 1.0]
              ]
            : [
                [withCardAlpha(resolveCardTonalHex(this.card.accent_color, false, '#1D4ED8'), 'CC'), 0.0],
                [withCardAlpha(resolveCardTonalHex(this.card.accent_color, false, '#1D4ED8'), '8A'), 0.52],
                [withCardAlpha(resolveCardTonalHex(this.card.accent_color, false, '#1D4ED8'), '18'), 1.0]
              ]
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
              .fontColor('#E2ECFF')
              .maxLines(2)
          }
        }
        .layoutWeight(1)
        .alignItems(HorizontalAlign.Start)

        if (this.card.action_label.length > 0) {
          AppGalleryPillButton({
            label: safeOpenCoreActionLabel(this.card.action_label, this.locale),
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
        .border({ width: 0.5, color: exploreCardRimColor(this.darkMode) })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(148)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(resolveCardTonalHex(this.card.accent_color, this.darkMode, '#1D4ED8'))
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
  @StorageProp('qmartFullHdImages') fullHdImages: boolean = false;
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
    Stack({ alignContent: Alignment.BottomStart }) {
      if (resolveCardCoverUrl(this.card).length > 0) {
        if (this.fullHdImages) {
          Image(resolveCardCoverUrl(this.card))
            .width('100%')
            .height('100%')
            .syncLoad(false)
            .autoResize(false)
            .interpolation(ImageInterpolation.Medium)
            .objectFit(ImageFit.Cover)
        } else {
          Image(resolveCardCoverUrl(this.card))
            .width('100%')
            .height('100%')
            .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
            .syncLoad(false)
            .autoResize(true)
            .objectFit(ImageFit.Cover)
        }
      } else {
        Column()
          .width('100%')
          .height('100%')
          .linearGradient({
            angle: 135,
            colors: exploreStageBgStops(this.card.accent_color, this.darkMode, '#2563EB')
          })
      }

      Column({ space: 0 }) {
        Column() {
          Text(this.card.title)
            .fontSize(this.isWide() ? 22 : 21)
            .fontWeight(FontWeight.Bold)
            .fontColor(Color.White)
            .lineHeight(28)
            .maxLines(2)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
            .textShadow({ radius: 8, color: '#45000000', offsetX: 0, offsetY: 1 })
            .width('100%')
        }
        .width('100%')
        .padding({ left: 18, right: 18, top: 48, bottom: 10 })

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
                .fontColor('#F5F7FA')
                .maxLines(1)
                .width(54)
                .textAlign(TextAlign.Center)
            }
            .onClick(() => this.onOpenApp(app.slug))
          }, (app: QmartAppSummary) => `multidock-${this.card.id}-${app.id}-${app.latest_version ?? ''}`)
        }
        .width('100%')
        .height(76)
        .justifyContent(FlexAlign.SpaceEvenly)
        .padding({ left: 12, right: 12 })
      }
      .width('100%')
      .linearGradient({
        angle: 180,
        colors: fullBleedUnifiedOverlayStops(this.card.accent_color, this.darkMode, '#2563EB', false)
      })

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: exploreCardRimColor(this.darkMode) })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.stageHeight() + 76)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(fullBleedExploreTonalHex(this.card.accent_color, this.darkMode, '#2563EB'))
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
  @StorageProp('qmartFullHdImages') fullHdImages: boolean = false;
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
          colors: exploreStageBgStops(this.card.accent_color, this.darkMode, '#1E293B')
        })

      if (this.coverUrl().length > 0) {
        if (this.fullHdImages) {
          Image(this.coverUrl())
            .width('100%')
            .height('100%')
            .syncLoad(false)
            .autoResize(false)
            .interpolation(ImageInterpolation.Medium)
            .objectFit(ImageFit.Cover)
        } else {
          Image(this.coverUrl())
            .width('100%')
            .height('100%')
            .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
            .syncLoad(false)
            .autoResize(true)
            .objectFit(ImageFit.Cover)
        }
      }

      Column({ space: 0 }) {
        Column({ space: 4 }) {
          Text(this.card.title)
            .fontSize(this.isWide() ? 23 : 20)
            .fontWeight(FontWeight.Bold)
            .fontColor(Color.White)
            .lineHeight(28)
            .maxLines(2)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
            .textShadow({ radius: 8, color: '#45000000', offsetX: 0, offsetY: 1 })
          if (this.card.subtitle && this.card.subtitle.length > 0) {
            Text(this.card.subtitle)
              .fontSize(13)
              .fontColor('#EBF2FF')
              .maxLines(1)
              .textOverflow({ overflow: TextOverflow.Ellipsis })
          }
        }
        .width('100%')
        .padding({ left: 20, right: 20, top: 48, bottom: 10 })
        .alignItems(HorizontalAlign.Start)

        if (this.primary()) {
          Row({ space: 12 }) {
            QmartAppIcon({
              iconUrl: this.primary()!.icon_url ?? '',
              fallbackText: this.primary()!.name,
              iconSize: 46,
              iconRadius: 12,
              showContour: false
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
                .fontColor('#EBFFFFFF')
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
          .onClick(() => this.onOpenApp(this.primary()!.slug))
        }
      }
      .width('100%')
      .linearGradient({
        angle: 180,
        colors: fullBleedUnifiedOverlayStops(this.card.accent_color, this.darkMode, '#1E293B', false)
      })

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: exploreCardRimColor(this.darkMode) })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.isWide() ? 344 : 318)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(fullBleedExploreTonalHex(this.card.accent_color, this.darkMode, '#1E293B'))
    .onClick(() => this.onOpenStory(this.card))
  }
}

/**
 * 10. TwoColumnPairCard — Single unified full-bleed continuous cover card showcasing card.cover_url + 2 paired apps!
 *     ZERO nested cards ("无卡片套卡片") and aligns cleanly with sibling Explore cards!
 */
@Component
export struct TwoColumnPairCard {
  @StorageProp('qmartFullHdImages') fullHdImages: boolean = false;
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
          colors: exploreStageBgStops(this.card.accent_color, this.darkMode, '#14357A')
        })

      if (this.coverUrl().length > 0) {
        if (this.fullHdImages) {
          Image(this.coverUrl())
            .width('100%')
            .height('100%')
            .syncLoad(false)
            .autoResize(false)
            .interpolation(ImageInterpolation.Medium)
            .objectFit(ImageFit.Cover)
        } else {
          Image(this.coverUrl())
            .width('100%')
            .height('100%')
            .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
            .syncLoad(false)
            .autoResize(true)
            .objectFit(ImageFit.Cover)
        }
      }

      Column({ space: 0 }) {
        Row({ space: 8 }) {
          Text(this.card.title)
            .fontSize(21)
            .fontWeight(FontWeight.Bold)
            .fontColor(Color.White)
            .lineHeight(27)
            .maxLines(2)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
            .textShadow({ radius: 8, color: '#45000000', offsetX: 0, offsetY: 1 })
            .layoutWeight(1)
          SymbolGlyph($r('sys.symbol.chevron_right'))
            .fontSize(17)
            .fontColor(['#E6FFFFFF'])
        }
        .width('100%')
        .padding({ left: 18, right: 18, top: 48, bottom: 8 })

        if (this.card.apps.length > 0) {
          Column({ space: 0 }) {
            ForEach(this.card.apps.slice(0, 2), (app: QmartAppSummary) => {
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
                    .fontColor('#EBFFFFFF')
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
            }, (app: QmartAppSummary) => `pair-${this.card.id}-${app.id}-${app.latest_version ?? ''}-${app.appgallery_url ?? ''}-${app.apptest_url ?? ''}`)
          }
          .width('100%')
          .padding({ left: 16, right: 16, top: 4, bottom: 10 })
        }
      }
      .width('100%')
      .linearGradient({
        angle: 180,
        colors: fullBleedUnifiedOverlayStops(this.card.accent_color, this.darkMode, '#14357A', this.card.apps.length >= 2)
      })

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: exploreCardRimColor(this.darkMode) })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.fixedHeight > 0 ? this.fixedHeight : 386)
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(fullBleedExploreTonalHex(this.card.accent_color, this.darkMode, '#14357A'))
    .onClick(() => this.onOpenStory(this.card))
  }
}

/**
 * 11. VideoSpotlightCard — Full-bleed looping muted video spotlight card (Open Core official store channel actions).
 */
@Component
export struct VideoSpotlightCard {
  @Prop card: QmartExploreCard;
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('windowWidth') windowWidth: number = 412;
  @StorageProp('windowHeight') windowHeight: number = 820;
  @StorageProp('qmartDisplayWide') displayWide: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  @State muted: boolean = true;
  onOpenApp: (slug: string) => void = () => {};
  onOpenStory: (card: QmartExploreCard) => void = () => {};
  onAction: (target: string) => void = () => {};

  private isWide(): boolean {
    return isQmartWideUi(this.windowWidth, this.windowHeight, this.displayWide);
  }

  private cardHeight(): number {
    if (this.isWide()) {
      return (this.windowHeight > 0 && this.windowHeight < 500) ? 292 : 352;
    }
    const cardW = Math.max(320, this.windowWidth - 32);
    return Math.max(330, Math.min(368, Math.round(cardW * 0.96)));
  }

  private primaryApp(): QmartAppSummary | undefined {
    return this.card.apps.length > 0 ? this.card.apps[0] : undefined;
  }

  private videoUrl(): string {
    const raw = (this.card.video_url ?? '').trim();
    return raw.length > 0 ? QmartApi.resolveUrl(raw) : '';
  }

  private posterUrl(): string {
    return resolveCardCoverUrl(this.card);
  }

  build() {
    Stack({ alignContent: Alignment.BottomStart }) {
      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 145,
          colors: exploreStageBgStops(this.card.accent_color, this.darkMode, '#8B1E24')
        })

      if (this.videoUrl().length > 0) {
        Video({
          src: this.videoUrl(),
          previewUri: this.posterUrl().length > 0 ? this.posterUrl() : undefined
        })
          .width('100%')
          .height('100%')
          .autoPlay(true)
          .muted(this.muted)
          .loop(true)
          .controls(false)
          .objectFit(ImageFit.Cover)
          .hitTestBehavior(HitTestMode.None)
      } else if (this.posterUrl().length > 0) {
        Image(this.posterUrl())
          .width('100%')
          .height('100%')
          .sourceSize({ width: COVER_DECODE_WIDTH, height: COVER_DECODE_HEIGHT })
          .syncLoad(false)
          .autoResize(true)
          .objectFit(ImageFit.Cover)
      }

      if (this.videoUrl().length > 0) {
        Row() {
          Blank()
          Button({ type: ButtonType.Circle }) {
            SymbolGlyph(this.muted ? $r('sys.symbol.speaker_slash') : $r('sys.symbol.speaker_wave_2'))
              .fontSize(15)
              .fontColor([Color.White])
          }
          .width(32)
          .height(32)
          .backgroundColor('#55000000')
          .onClick(() => {
            this.muted = !this.muted;
          })
        }
        .width('100%')
        .padding({ top: 14, right: 14 })
        .alignItems(VerticalAlign.Top)
        .position({ x: 0, y: 0 })
        .zIndex(3)
      }

      Column({ space: 0 }) {
        Column({ space: 3 }) {
          if ((this.card.eyebrow ?? '').trim().length > 0) {
            Text(this.card.eyebrow.trim())
              .fontSize(10.5)
              .fontWeight(FontWeight.Medium)
              .fontColor('#D9FFFFFF')
              .letterSpacing(0.6)
              .maxLines(1)
              .textOverflow({ overflow: TextOverflow.Ellipsis })
              .width('100%')
          }
          Text(this.card.title || (this.primaryApp()?.name ?? QmartI18n.t('edit_pick', this.locale)))
            .fontSize(this.isWide() ? 22 : 20)
            .fontWeight(FontWeight.Bold)
            .fontColor(Color.White)
            .lineHeight(26)
            .maxLines(1)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
            .textShadow({ radius: 8, color: '#55000000', offsetX: 0, offsetY: 1 })
            .width('100%')
          if ((this.card.subtitle ?? '').trim().length > 0) {
            Text(this.card.subtitle.trim())
              .fontSize(12.5)
              .fontColor('#E5FFFFFF')
              .maxLines(1)
              .textOverflow({ overflow: TextOverflow.Ellipsis })
              .width('100%')
          }
        }
        .width('100%')
        .padding({ left: 16, right: 16, top: 28, bottom: 6 })

        Row({ space: 10 }) {
          if (this.primaryApp()) {
            QmartAppIcon({
              iconUrl: this.primaryApp()!.icon_url ?? '',
              fallbackText: this.primaryApp()!.name,
              iconSize: 40,
              iconRadius: 10,
              showContour: false
            })
          }
          Column({ space: 2 }) {
            Text(this.primaryApp()?.name ?? this.card.title)
              .fontSize(14.5)
              .fontWeight(FontWeight.Medium)
              .fontColor(Color.White)
              .maxLines(1)
              .textOverflow({ overflow: TextOverflow.Ellipsis })
            Text(this.primaryApp()?.subtitle || this.card.subtitle || this.primaryApp()?.category || '')
              .fontSize(11.5)
              .fontColor('#D9FFFFFF')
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
        .height(60)
        .padding({ left: 16, right: 16, bottom: 4 })
      }
      .width('100%')
      .linearGradient({
        angle: 180,
        colors: [
          ['#00000000', 0.0],
          ['#38000000', 0.34],
          ['#990B0E14', 0.72],
          ['#CC0B0E14', 1.0]
        ]
      })

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: exploreCardRimColor(this.darkMode) })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.cardHeight())
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(fullBleedExploreTonalHex(this.card.accent_color, this.darkMode, '#8B1E24'))
    .onClick(() => {
      const app = this.primaryApp();
      if (app) {
        this.onOpenApp(app.slug);
      } else {
        this.onOpenStory(this.card);
      }
    })
  }
}

/**
 * 12. CompactAppCard — Animated tilted screenshot-wall single-app spotlight card (Open Core official store channel actions).
 */
@Component
export struct CompactAppCard {
  @Prop card: QmartExploreCard;
  @Prop fixedHeight: number = 0;
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('windowWidth') windowWidth: number = 412;
  @StorageProp('windowHeight') windowHeight: number = 820;
  @StorageProp('qmartDisplayWide') displayWide: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  @State driftOffset: number = -28;
  private driftStarted: boolean = false;
  onOpenApp: (slug: string) => void = () => {};
  onAction: (target: string) => void = () => {};

  private isWide(): boolean {
    return isQmartWideUi(this.windowWidth, this.windowHeight, this.displayWide);
  }

  private primaryApp(): QmartAppSummary | undefined {
    return this.card.apps.length > 0 ? this.card.apps[0] : undefined;
  }

  private backdropUrl(): string {
    return resolveCardCoverUrl(this.card);
  }

  private screenshotTiles(): string[] {
    const urls: string[] = [];
    const app = this.primaryApp();
    if (app && app.preview_screenshots && app.preview_screenshots.length > 0) {
      for (let i = 0; i < app.preview_screenshots.length; i++) {
        const u = (app.preview_screenshots[i].url ?? '').trim();
        if (u.length > 0) {
          urls.push(QmartApi.resolveUrl(u));
        }
      }
    }
    const cover = this.backdropUrl();
    if (urls.length === 0 && cover.length > 0) {
      urls.push(cover);
    }
    if (urls.length === 0) {
      return [];
    }
    const tileCount = this.isWide() ? 16 : 6;
    const filled: string[] = [];
    for (let i = 0; i < tileCount; i++) {
      filled.push(urls[i % urls.length]);
    }
    return filled;
  }

  private startBackdropDrift(): void {
    if (this.driftStarted) {
      return;
    }
    this.driftStarted = true;
    try {
      this.getUIContext().animateTo({
        duration: 11000,
        curve: Curve.EaseInOut,
        iterations: -1,
        playMode: PlayMode.Alternate
      }, () => {
        this.driftOffset = 28;
      });
    } catch (_) {
      // keep static tilt if UIContext animation is unavailable
    }
  }

  build() {
    Stack({ alignContent: Alignment.BottomStart }) {
      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 135,
          colors: exploreStageBgStops(this.card.accent_color, this.darkMode, '#1E293B')
        })

      if (this.screenshotTiles().length > 0) {
        Stack({ alignContent: Alignment.Center }) {
          Column({ space: 10 }) {
            Row({ space: 10 }) {
              ForEach(this.screenshotTiles(), (url: string, idx: number) => {
                Image(url)
                  .width(84)
                  .height(124)
                  .borderRadius(9)
                  .objectFit(ImageFit.Cover)
                  .sourceSize({ width: 200, height: 300 })
                  .syncLoad(false)
                  .autoResize(true)
              }, (url: string, idx: number) => `compact-r1-${this.card.id}-${idx}-${url}`)
            }
            .translate({ x: this.driftOffset, y: 0 })

            Row({ space: 10 }) {
              ForEach(this.screenshotTiles().slice().reverse(), (url: string, idx: number) => {
                Image(url)
                  .width(84)
                  .height(124)
                  .borderRadius(9)
                  .objectFit(ImageFit.Cover)
                  .sourceSize({ width: 200, height: 300 })
                  .syncLoad(false)
                  .autoResize(true)
              }, (url: string, idx: number) => `compact-r2-${this.card.id}-${idx}-${url}`)
            }
            .translate({ x: -this.driftOffset, y: 0 })
          }
          .rotate({ angle: -14 })
          .opacity(0.68)
        }
        .width('100%')
        .height('100%')
        .clip(true)
        .hitTestBehavior(HitTestMode.None)
        .onAppear(() => {
          this.startBackdropDrift();
        })
      }

      Column()
        .width('100%')
        .height('100%')
        .linearGradient({
          angle: 180,
          colors: [
            ['#26000000', 0.0],
            ['#5C000000', 0.45],
            ['#D911141B', 0.84],
            ['#F211141B', 1.0]
          ]
        })
        .hitTestBehavior(HitTestMode.None)

      if (this.primaryApp()) {
        Column() {
          Column() {
            QmartAppIcon({
              iconUrl: this.primaryApp()!.icon_url ?? '',
              fallbackText: this.primaryApp()!.name,
              iconSize: 56,
              iconRadius: 14,
              showContour: false
            })
          }
          .borderRadius(14)
          .shadow({ radius: 16, color: '#66000000', offsetX: 0, offsetY: 5 })
        }
        .width('100%')
        .height('100%')
        .justifyContent(FlexAlign.Start)
        .alignItems(HorizontalAlign.Center)
        .padding({ top: 18 })
        .hitTestBehavior(HitTestMode.None)
      }

      Row({ space: 12 }) {
        Column({ space: 2 }) {
          Text(this.primaryApp()?.name ?? this.card.title)
            .fontSize(16)
            .fontWeight(FontWeight.Bold)
            .fontColor(Color.White)
            .maxLines(1)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
          Text(this.card.subtitle || this.primaryApp()?.subtitle || this.primaryApp()?.category || '')
            .fontSize(12)
            .fontColor('#D9FFFFFF')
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
      .padding({ left: 16, right: 16, bottom: 13, top: 6 })
      .alignItems(VerticalAlign.Center)

      Column()
        .width('100%')
        .height('100%')
        .borderRadius(EXPLORE_CARD_RADIUS)
        .border({ width: 0.5, color: exploreCardRimColor(this.darkMode) })
        .hitTestBehavior(HitTestMode.None)
    }
    .width('100%')
    .height(this.fixedHeight > 0 ? this.fixedHeight : (this.isWide() ? 178 : 164))
    .borderRadius(EXPLORE_CARD_RADIUS)
    .clip(true)
    .backgroundColor(fullBleedExploreTonalHex(this.card.accent_color, this.darkMode, '#1E293B'))
    .onClick(() => {
      const app = this.primaryApp();
      if (app) {
        this.onOpenApp(app.slug);
      } else if (this.card.action_target.length > 0) {
        this.onAction(this.card.action_target);
      }
    })
  }
}

/**
 * Dispatcher component rendering all 12 Explore card types cleanly.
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
      } else if (this.card.card_type === 'video_spotlight') {
        VideoSpotlightCard({ card: this.card, onOpenApp: this.onOpenApp, onOpenStory: this.onOpenStory, onAction: this.onAction })
      } else if (this.card.card_type === 'compact_app_card') {
        CompactAppCard({ card: this.card, fixedHeight: this.fixedHeight, onOpenApp: this.onOpenApp, onAction: this.onAction })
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
