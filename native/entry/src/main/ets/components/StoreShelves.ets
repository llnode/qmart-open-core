import { common } from '@kit.AbilityKit';
import { isQmartWideUi } from '../data/DisplayLayoutPolicy';
import { OpenCoreStoreActions } from '../data/OpenCoreStoreActions';
import { QmartApi, QmartAppSummary, QmartCategoryCount, QmartStoreBanner } from '../data/QmartApi';
import { QmartI18n } from '../data/QmartI18n';
import {
  AppGalleryPillButton,
  exploreCardRimColor,
  exploreStageBgStops,
  fullBleedExploreTonalHex,
  fullBleedUnifiedOverlayStops,
  QmartAppIcon
} from './ExploreComponents';

export interface TriadAppBlock {
  blockIndex: number;
  items: QmartAppSummary[];
}

export function chunkIntoTriads(apps: QmartAppSummary[]): TriadAppBlock[] {
  const out: TriadAppBlock[] = [];
  const limit = Math.min(apps.length, 15);
  for (let i = 0; i < limit; i += 3) {
    out.push({
      blockIndex: Math.floor(i / 3),
      items: apps.slice(i, Math.min(i + 3, limit))
    });
  }
  return out;
}

/**
 * Compact shield-only verified icon for App list areas (spaced 10vp to the right of app name, no text pill).
 */
@Component
export struct VerifiedShieldIcon {
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('qmartAccent') accent: string = '#0A59F7';
  @Prop iconSize: number = 14;
  @Prop onDarkSurface: boolean = false;

  build() {
    SymbolGlyph($r('sys.symbol.checkmark_shield_fill'))
      .fontSize(this.iconSize)
      .fontColor([this.onDarkSurface ? '#93C5FD' : (this.accent || '#0A59F7')])
      .margin({ left: 10 })
  }
}

/**
 * Metallic Platinum Verified Badge for App Detail header.
 */
@Component
export struct PlatinumVerifiedBadge {
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  @Prop compact: boolean = false;

  build() {
    if (this.compact) {
      VerifiedShieldIcon({ iconSize: 14 })
    } else {
      Row({ space: 4 }) {
        SymbolGlyph($r('sys.symbol.checkmark_shield'))
          .fontSize(13)
          .fontColor([this.darkMode ? '#F8FAFC' : '#1E293B'])
        Text(QmartI18n.t('verified', this.locale))
          .fontSize(11)
          .fontWeight(FontWeight.Bold)
          .fontColor(this.darkMode ? '#F8FAFC' : '#1E293B')
      }
      .height(24)
      .padding({ left: 9, right: 9 })
      .borderRadius(12)
      .linearGradient({
        angle: 135,
        colors: this.darkMode
          ? [['#64748B', 0.0], ['#334155', 0.55], ['#1E293B', 1.0]]
          : [['#FFFFFF', 0.0], ['#E2E8F0', 0.5], ['#CBD5E1', 1.0]]
      })
      .border({ width: 0.8, color: '#94A3B8' })
      .shadow({ radius: 4, color: '#1F000000', offsetX: 0, offsetY: 1 })
    }
  }
}

/**
 * MateBook AppGallery-Matched Multi-Hero Banner Swiper:
 * - PC / 2in1 & Tablet (windowWidth >= 720): 2 tall 4:3 cards side-by-side (328vp tall: 252vp artwork stage + 76vp flush bottom app tray)
 * - Phone: single full-width tall editorial card (304vp tall: 228vp artwork stage + 76vp flush bottom app tray)
 */
@Component
export struct StoreHeroSwiper {
  @Prop banners: QmartStoreBanner[] = [];
  @Prop edgeInset: number = 16;
  @Prop active: boolean = true;
  @Prop installedTick: number = 0;
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('windowWidth') windowWidth: number = 412;
  @StorageProp('windowHeight') windowHeight: number = 820;
  @StorageProp('qmartDisplayWide') displayWide: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  @StorageProp('qmartFullHdImages') fullHdImages: boolean = false;
  onOpenApp: (slug: string) => void = () => {};

  private isWide(): boolean {
    return isQmartWideUi(this.windowWidth, this.windowHeight, this.displayWide);
  }

  private stageHeight(): number {
    if (this.isWide()) {
      return (this.windowHeight > 0 && this.windowHeight < 500) ? 196 : 252;
    }
    return 228;
  }

  private totalHeight(): number {
    return this.stageHeight() + 76;
  }

  private safeAccent(hex: string): string {
    const clean = (hex || '').trim();
    if (/^#[0-9a-fA-F]{6}$/.test(clean)) {
      return clean;
    }
    return '#0A59F7';
  }

  private hasWideCover(b: QmartStoreBanner): boolean {
    const u = (b.cover_url ?? '').trim();
    return u.length > 0 && u.indexOf('/icon/') < 0;
  }

  private showcaseIconUrl(b: QmartStoreBanner): string {
    if (b.app && b.app.icon_url && b.app.icon_url.length > 0) {
      return b.app.icon_url;
    }
    return b.cover_url ?? '';
  }

  private eligibleBanners(): QmartStoreBanner[] {
    return OpenCoreStoreActions.filterEligibleBanners(this.banners);
  }

  build() {
    if (this.eligibleBanners().length > 0) {
      Swiper() {
        ForEach(this.eligibleBanners(), (b: QmartStoreBanner) => {
          // Full-bleed continuous studio artwork spanning 100% of banner behind headline + translucent brand-tinted app dock
          Stack({ alignContent: Alignment.BottomStart }) {
            Column()
              .width('100%')
              .height('100%')
              .linearGradient({
                angle: 150,
                colors: exploreStageBgStops(b.accent_color, this.darkMode, '#0A59F7')
              })

            if (this.hasWideCover(b)) {
              if (this.fullHdImages) {
                Image(QmartApi.resolveUrl(b.cover_url))
                  .width('100%')
                  .height('100%')
                  .syncLoad(false)
                  .autoResize(false)
                  .interpolation(ImageInterpolation.Medium)
                  .objectFit(ImageFit.Cover)
              } else {
                Image(QmartApi.resolveUrl(b.cover_url))
                  .width('100%')
                  .height('100%')
                  .sourceSize({ width: 760, height: 420 })
                  .syncLoad(false)
                  .autoResize(true)
                  .objectFit(ImageFit.Cover)
              }
            } else if (this.showcaseIconUrl(b).length > 0) {
              Column() {
                QmartAppIcon({
                  iconUrl: this.showcaseIconUrl(b),
                  fallbackText: b.app ? b.app.name : b.title,
                  iconSize: this.isWide() ? 92 : 82,
                  iconRadius: 22,
                  showContour: false
                })
              }
              .width('100%')
              .height('100%')
              .justifyContent(FlexAlign.Start)
              .alignItems(HorizontalAlign.Center)
              .padding({ top: this.isWide() ? 42 : 34 })
            }

            Column({ space: 0 }) {
              Column({ space: 4 }) {
                if (b.eyebrow.length > 0) {
                  Text(b.eyebrow)
                    .fontSize(12)
                    .fontWeight(FontWeight.Medium)
                    .fontColor('#EBF2FF')
                    .maxLines(1)
                }
                Text(b.title)
                  .fontSize(this.isWide() ? 22 : 20)
                  .fontWeight(FontWeight.Bold)
                  .fontColor(Color.White)
                  .maxLines(1)
                  .textOverflow({ overflow: TextOverflow.Ellipsis })
                  .textShadow({ radius: 8, color: '#45000000', offsetX: 0, offsetY: 1 })
              }
              .width('100%')
              .alignItems(HorizontalAlign.Start)
              .padding({ left: 18, right: 18, top: 48, bottom: 10 })

              if (b.app) {
                Row({ space: 12 }) {
                  QmartAppIcon({
                    iconUrl: b.app.icon_url ?? '',
                    fallbackText: b.app.name,
                    iconSize: 46,
                    iconRadius: 11,
                    showContour: false
                  })

                  Column({ space: 2 }) {
                    Text(b.app.name)
                      .fontSize(14.5)
                      .fontWeight(FontWeight.Medium)
                      .fontColor(Color.White)
                      .maxLines(1)
                      .textOverflow({ overflow: TextOverflow.Ellipsis })
                    Text(b.app.subtitle || `${b.app.developer_name} · ★ ${(b.app.composite_rating ?? 4.0).toFixed(1)}`)
                      .fontSize(12)
                      .fontColor('#EBFFFFFF')
                      .maxLines(1)
                      .textOverflow({ overflow: TextOverflow.Ellipsis })
                  }
                  .layoutWeight(1)
                  .alignItems(HorizontalAlign.Start)

                  AppGalleryPillButton({
                    label: OpenCoreStoreActions.pillLabel(b.app, this.locale),
                    darkSurface: true,
                    darkMode: this.darkMode,
                    onTap: () => {
                      if (b.app) {
                        const ctx = this.getUIContext().getHostContext() as common.UIAbilityContext;
                        if (OpenCoreStoreActions.preferredOfficialStoreUrl(b.app).length > 0) {
                          OpenCoreStoreActions.openAppOfficialChannel(ctx, b.app, this.locale);
                        } else {
                          this.onOpenApp(b.app.slug);
                        }
                      }
                    }
                  })
                }
                .width('100%')
                .height(74)
                .padding({ left: 16, right: 16 })
              }
            }
            .width('100%')
            .linearGradient({
              angle: 180,
              colors: fullBleedUnifiedOverlayStops(b.accent_color, this.darkMode, '#0A59F7', false)
            })

            Column()
              .width('100%')
              .height('100%')
              .borderRadius(20)
              .border({ width: 0.5, color: exploreCardRimColor(this.darkMode) })
              .hitTestBehavior(HitTestMode.None)
          }
          .width('100%')
          .height(b.app ? this.totalHeight() : this.stageHeight())
          .borderRadius(20)
          .clip(true)
          .backgroundColor(fullBleedExploreTonalHex(b.accent_color, this.darkMode, '#0A59F7'))
          .onClick(() => {
            if (b.app) {
              this.onOpenApp(b.app.slug);
            }
          })
        }, (b: QmartStoreBanner) => `hero-banner-${b.id}-${b.title}-${b.cover_url ?? ''}-${b.accent_color ?? ''}-${b.app?.id ?? 0}-${b.app?.latest_version ?? ''}`)
      }
      .width('100%')
      .cachedCount(1)
      .displayCount(this.isWide() && this.eligibleBanners().length >= 2 ? 2 : 1)
      .prevMargin(Math.max(0, this.edgeInset - 14))
      .nextMargin(this.eligibleBanners().length > (this.isWide() ? 2 : 1) ? (this.isWide() ? 52 : 36) : Math.max(0, this.edgeInset - 14))
      .autoPlay(false)
      .loop(this.eligibleBanners().length > (this.isWide() ? 2 : 1))
      .indicator(this.eligibleBanners().length > (this.isWide() ? 2 : 1))
      .itemSpace(14)
    }
  }
}

/**
 * AppGallery Horizontal 3-Apps-Per-Block Swiped Shelf (up to 15 apps -> 5 swipeable triads).
 */
@Component
export struct TriadAppShelf {
  @Prop title: string = '';
  @Prop subtitle: string = '';
  @Prop @Watch('rebuildBlocks') apps: QmartAppSummary[] = [];
  @Prop showRank: boolean = false;
  @Prop moreLabel: string = '';
  @Prop edgeInset: number = 16;
  @Prop installedTick: number = 0;
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('windowWidth') windowWidth: number = 412;
  @StorageProp('windowHeight') windowHeight: number = 820;
  @StorageProp('qmartDisplayWide') displayWide: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  @StorageProp('qmartAccent') accentColor: string = '#0A59F7';
  @State private blocks: TriadAppBlock[] = [];
  onOpenApp: (slug: string) => void = () => {};
  onMore?: () => void = undefined;

  aboutToAppear(): void {
    this.rebuildBlocks();
  }

  private rebuildBlocks(): void {
    this.blocks = chunkIntoTriads(OpenCoreStoreActions.filterEligibleApps(this.apps));
  }

  private visibleCols(): number {
    if (this.windowWidth >= 1160) {
      return 3;
    }
    if (isQmartWideUi(this.windowWidth, this.windowHeight, this.displayWide)) {
      return 2;
    }
    return 1;
  }

  private peekNextMargin(): number {
    if (this.windowWidth >= 1160) {
      return 96;
    }
    if (this.windowWidth >= 720) {
      return 78;
    }
    if (isQmartWideUi(this.windowWidth, this.windowHeight, this.displayWide)) {
      return 48;
    }
    return 58;
  }

  private blockWidth(): number {
    const cols = this.visibleCols();
    const avail = this.windowWidth - this.edgeInset - this.peekNextMargin() - (cols - 1) * 12;
    const minCardW = cols >= 2 ? 240 : 264;
    return Math.max(minCardW, Math.min(368, Math.floor(avail / cols)));
  }

  @Builder
  private TriadBlockCard(blk: TriadAppBlock) {
    Column({ space: 0 }) {
      ForEach(blk.items, (app: QmartAppSummary, idx: number) => {
        Column() {
          Row({ space: 10 }) {
            if (this.showRank) {
              Text(String(blk.blockIndex * 3 + idx + 1))
                .width(20)
                .textAlign(TextAlign.Center)
                .fontSize(14)
                .fontWeight(FontWeight.Bold)
                .fontColor(this.rankColor(blk.blockIndex * 3 + idx + 1))
            }

            QmartAppIcon({
              iconUrl: app.icon_url ?? '',
              fallbackText: app.name,
              iconSize: 52,
              iconRadius: 13
            })

            Column({ space: 3 }) {
              Row({ space: 0 }) {
                Text(app.name)
                  .fontSize(15)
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
                .fontSize(12)
                .fontColor(this.darkMode ? '#9CA3AF' : '#7A828E')
                .maxLines(1)
                .textOverflow({ overflow: TextOverflow.Ellipsis })
                .width('100%')

              Text(`★ ${(app.composite_rating ?? 4.0).toFixed(1)} · ${QmartI18n.tCategory(app.category, this.locale)}${app.download_count > 0 ? ' · ' + app.download_count : ''}`)
                .fontSize(11)
                .fontColor(this.darkMode ? '#6B7280' : '#9AA2B0')
                .maxLines(1)
                .width('100%')
            }
            .layoutWeight(1)
            .alignItems(HorizontalAlign.Start)

            AppGalleryPillButton({
              label: OpenCoreStoreActions.pillLabel(app, this.locale),
              darkSurface: false,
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
        }
        .width('100%')
      }, (app: QmartAppSummary, idx: number) => `triad-app-${this.title}-${blk.blockIndex}-${idx}-${app.id}-${app.latest_version ?? ''}-${app.appgallery_url ?? ''}-${app.apptest_url ?? ''}`)
    }
    .width('100%')
    .padding({ left: 14, right: 14, top: 4, bottom: 4 })
    .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
    .borderRadius(20)
  }

  private rankColor(rank: number): string {
    if (rank === 1) {
      return '#D97706';
    }
    if (rank === 2) {
      return '#64748B';
    }
    if (rank === 3) {
      return '#B45309';
    }
    return this.darkMode ? '#8E8E93' : '#9AA2B0';
  }

  private blockSignature(blk: TriadAppBlock): string {
    return blk.items.map((a: QmartAppSummary) => `${a.id}:${a.latest_version ?? ''}`).join(',');
  }

  build() {
    if (this.blocks.length > 0) {
      Column({ space: 10 }) {
        // Section header (tapping title or right chevron opens full list when onMore is provided)
        Row({ space: 8 }) {
          Column({ space: 2 }) {
            Text(this.title)
              .fontSize(19)
              .fontWeight(FontWeight.Bold)
              .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
              .maxLines(1)
              .textOverflow({ overflow: TextOverflow.Ellipsis })
            if (this.subtitle.length > 0) {
              Text(this.subtitle)
                .fontSize(12)
                .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
                .maxLines(1)
                .textOverflow({ overflow: TextOverflow.Ellipsis })
            }
          }
          .alignItems(HorizontalAlign.Start)
          .layoutWeight(1)

          if (this.onMore !== undefined) {
            Row({ space: 3 }) {
              if (this.moreLabel.length > 0) {
                Text(this.moreLabel)
                  .fontSize(13)
                  .fontWeight(FontWeight.Medium)
                  .fontColor(this.accentColor)
              }
              SymbolGlyph($r('sys.symbol.chevron_right'))
                .fontSize(15)
                .fontColor([this.moreLabel.length > 0 ? this.accentColor : (this.darkMode ? '#D1D5DB' : '#52525B')])
            }
            .height(30)
            .constraintSize({ minWidth: 30 })
            .justifyContent(FlexAlign.Center)
            .padding({
              left: this.moreLabel.length > 0 ? 10 : 7,
              right: this.moreLabel.length > 0 ? 8 : 7,
              top: 4,
              bottom: 4
            })
            .backgroundColor(
              this.moreLabel.length > 0
                ? (this.darkMode ? '#1C2438' : '#EAF2FF')
                : (this.darkMode ? '#1F2127' : '#FFFFFF')
            )
            .borderRadius(15)
            .border({
              width: this.moreLabel.length > 0 ? 0 : 0.6,
              color: this.darkMode ? '#2C2C2E' : '#14000000'
            })
          }
        }
        .width('100%')
        .padding({ left: this.edgeInset, right: this.edgeInset })
        .onClick(() => {
          if (this.onMore) {
            this.onMore();
          }
        })

        // AppGallery single-step horizontal paging Swiper (advances 1 triad block per flick & pauses, with right-edge peek!)
        if (this.blocks.length > this.visibleCols()) {
          Swiper() {
            ForEach(this.blocks, (blk: TriadAppBlock) => {
              Column() {
                this.TriadBlockCard(blk)
              }
              .width('100%')
              .justifyContent(FlexAlign.Start)
              .alignItems(HorizontalAlign.Start)
            }, (blk: TriadAppBlock) => `triad-blk-${this.title}-${blk.blockIndex}-${this.blockSignature(blk)}`)
          }
          .width('100%')
          .cachedCount(1)
          .displayCount(this.visibleCols())
          .prevMargin(Math.max(0, this.edgeInset - 12))
          .nextMargin(this.peekNextMargin())
          .itemSpace(12)
          .loop(false)
          .autoPlay(false)
          .indicator(false)
          .effectMode(EdgeEffect.Spring)
        } else {
          // Fewer blocks than visible columns (e.g. 1-2 triad groups on PC/Tablet): strictly LEFT-TO-RIGHT!
          Row({ space: 12 }) {
            ForEach(this.blocks, (blk: TriadAppBlock) => {
              Column() {
                this.TriadBlockCard(blk)
              }
              .width(this.blockWidth())
            }, (blk: TriadAppBlock) => `triad-static-${this.title}-${blk.blockIndex}-${this.blockSignature(blk)}`)
          }
          .width('100%')
          .justifyContent(FlexAlign.Start)
          .alignItems(VerticalAlign.Top)
          .padding({ left: this.edgeInset, right: this.edgeInset })
        }
      }
      .width('100%')
    }
  }
}

export function categorySymbolFor(category: string): Resource {
  switch (category) {
    case '效率工具':
      return $r('sys.symbol.briefcase_fill');
    case '影音娱乐':
      return $r('sys.symbol.play_circle_fill');
    case '社交通讯':
      return $r('sys.symbol.ellipsis_message');
    case '阅读资讯':
      return $r('sys.symbol.book_pages_fill');
    case '开发调试':
      return $r('sys.symbol.code_square');
    case '系统增强':
      return $r('sys.symbol.wrench_and_screwdriver_fill');
    case '生活服务':
      return $r('sys.symbol.house_fill');
    case '游戏':
      return $r('sys.symbol.gamecontroller_fill');
    default:
      return $r('sys.symbol.square_grid_2x2');
  }
}

export function categoryAccentFor(category: string): string {
  switch (category) {
    case '效率工具':
      return '#0A59F7';
    case '影音娱乐':
      return '#7C3AED';
    case '社交通讯':
      return '#0284C7';
    case '阅读资讯':
      return '#059669';
    case '开发调试':
      return '#475569';
    case '系统增强':
      return '#2563EB';
    case '生活服务':
      return '#EA580C';
    case '游戏':
      return '#DC2626';
    default:
      return '#0A59F7';
  }
}

@Component
export struct StoreCategoriesSection {
  @Prop title: string = '';
  @Prop categories: QmartCategoryCount[] = [];
  @Prop edgeInset: number = 16;
  @Prop showHeader: boolean = true;
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('windowWidth') windowWidth: number = 412;
  @StorageProp('windowHeight') windowHeight: number = 820;
  @StorageProp('qmartDisplayWide') displayWide: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  onOpenCategory: (category: string) => void = () => {};
  onMore?: () => void = undefined;

  private colCount(): number {
    if (this.windowWidth >= 900 || isQmartWideUi(this.windowWidth, this.windowHeight, this.displayWide)) {
      return 4;
    }
    return 2;
  }

  private categoryRows(): QmartCategoryCount[][] {
    const cols = this.colCount();
    const rows: QmartCategoryCount[][] = [];
    for (let i = 0; i < this.categories.length; i += cols) {
      rows.push(this.categories.slice(i, Math.min(i + cols, this.categories.length)));
    }
    return rows;
  }

  build() {
    if (this.categories.length > 0) {
      Column({ space: 12 }) {
        if (this.showHeader) {
          Row({ space: 8 }) {
            Text(this.title.length > 0 ? this.title : QmartI18n.t('categories', this.locale))
              .fontSize(19)
              .fontWeight(FontWeight.Bold)
              .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
              .layoutWeight(1)

            if (this.onMore !== undefined) {
              Row() {
                SymbolGlyph($r('sys.symbol.chevron_right'))
                  .fontSize(15)
                  .fontColor([this.darkMode ? '#D1D5DB' : '#52525B'])
              }
              .width(30)
              .height(30)
              .justifyContent(FlexAlign.Center)
              .backgroundColor(this.darkMode ? '#1F2127' : '#FFFFFF')
              .borderRadius(15)
              .border({ width: 0.6, color: this.darkMode ? '#2C2C2E' : '#14000000' })
            }
          }
          .width('100%')
          .padding({ left: this.edgeInset, right: this.edgeInset })
          .onClick(() => {
            if (this.onMore) {
              this.onMore();
            }
          })
        }

        Column({ space: 10 }) {
          ForEach(this.categoryRows(), (rowItems: QmartCategoryCount[], rowIdx: number) => {
            Row({ space: 10 }) {
              ForEach(rowItems, (cat: QmartCategoryCount) => {
                Row({ space: 10 }) {
                  Row() {
                    SymbolGlyph(categorySymbolFor(cat.name))
                      .fontSize(18)
                      .fontColor([categoryAccentFor(cat.name)])
                  }
                  .width(38)
                  .height(38)
                  .borderRadius(11)
                  .justifyContent(FlexAlign.Center)
                  .backgroundColor(this.darkMode ? '#262830' : '#F2F5FA')

                  Column({ space: 2 }) {
                    Text(QmartI18n.tCategory(cat.name, this.locale))
                      .fontSize(14.5)
                      .fontWeight(FontWeight.Medium)
                      .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                      .maxLines(1)
                      .textOverflow({ overflow: TextOverflow.Ellipsis })
                    Text(String(cat.count))
                      .fontSize(11.5)
                      .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
                      .maxLines(1)
                  }
                  .alignItems(HorizontalAlign.Start)
                  .layoutWeight(1)

                  SymbolGlyph($r('sys.symbol.chevron_right'))
                    .fontSize(14)
                    .fontColor([this.darkMode ? '#6B7280' : '#9AA2B0'])
                }
                .layoutWeight(1)
                .padding({ left: 12, right: 12, top: 12, bottom: 12 })
                .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
                .borderRadius(18)
                .border({ width: 0.5, color: this.darkMode ? '#2C2C2E' : '#10000000' })
                .onClick(() => this.onOpenCategory(cat.name))
              }, (cat: QmartCategoryCount) => `cat-tile-${cat.name}-${cat.count}-${this.locale}`)
            }
            .width('100%')
          }, (_row: QmartCategoryCount[], idx: number) => `cat-row-${idx}-${this.colCount()}`)
        }
        .width('100%')
        .padding({ left: this.edgeInset, right: this.edgeInset })
      }
      .width('100%')
    }
  }
}
