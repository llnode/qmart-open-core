/**
 * Qmart Open Core — Category Channel Hub Page.
 *
 * Renders a category's featured hero banners, fresh releases, download chart, and
 * reputation chart, filtering every app and banner through `OpenCoreStoreActions`
 * so only listings with regionally eligible official Huawei store channels appear.
 */
import { promptAction } from '@kit.ArkUI';
import { QmartGlassButton } from '../components/QmartGlassButton';
import { isQmartPc2in1Device, QMART_PC_DECOR_RIGHT_INSET, QmartPcShell, safeQmartBack } from '../components/QmartPcSidebar';
import { QmartStatusBarBlurOverlay } from '../components/QmartTopBlur';
import { OpenCoreStoreActions } from '../data/OpenCoreStoreActions';
import { QmartApi, QmartCategoryHubData } from '../data/QmartApi';
import { QMART_DEFAULT_ACCENT } from '../data/QmartAppearance';
import { QmartI18n } from '../data/QmartI18n';
import { StoreHeroSwiper, TriadAppShelf } from '../components/StoreShelves';
import { errorText } from '../jobs/ErrorText';

interface CategoryRouteParams {
  category?: string;
}

@Entry
@Component
struct QmartCategory {
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'en-US';
  @StorageProp('qmartRtl') isRtl: boolean = false;
  @StorageProp('qmartAccent') accentColor: string = QMART_DEFAULT_ACCENT;
  @StorageProp('statusBarInset') statusBarInset: number = 38;
  @StorageProp('navigationBottomInset') navigationBottomInset: number = 20;

  @State categoryName: string = '效率工具';
  @State hub: QmartCategoryHubData | undefined = undefined;
  @State loading: boolean = true;
  @State refreshing: boolean = false;
  @State viewportHeight: number = 820;
  @State installedTick: number = 0;
  @State errorText: string = '';
  private loadToken: number = 0;
  private disposed: boolean = false;

  aboutToAppear(): void {
    this.disposed = false;
    const params = this.getUIContext().getRouter().getParams() as CategoryRouteParams | undefined;
    if (params?.category && params.category.length > 0) {
      this.categoryName = params.category;
    }
    this.loadCategory();
  }

  aboutToDisappear(): void {
    this.disposed = true;
    this.loadToken += 1;
  }

  onBackPress(): boolean {
    safeQmartBack(this.getUIContext());
    return true;
  }

  private async loadCategory(): Promise<void> {
    const token = ++this.loadToken;
    this.loading = true;
    this.errorText = '';
    try {
      const data = await QmartApi.getCategoryHub(this.categoryName, 'all');
      if (this.disposed || token !== this.loadToken) {
        return;
      }
      data.hero_banners = OpenCoreStoreActions.filterEligibleBanners(data.hero_banners);
      data.fresh_apps = OpenCoreStoreActions.filterEligibleApps(data.fresh_apps);
      data.top_downloads = OpenCoreStoreActions.filterEligibleApps(data.top_downloads);
      data.top_rated = OpenCoreStoreActions.filterEligibleApps(data.top_rated);
      this.hub = data;
    } catch (err) {
      if (!this.disposed && token === this.loadToken) {
        this.errorText = QmartI18n.tf('cat_load_failed', { 'err': errorText(err) }, this.locale);
      }
    } finally {
      if (!this.disposed && token === this.loadToken) {
        this.loading = false;
      }
    }
  }

  private openDetail(slug: string): void {
    this.getUIContext().getRouter().pushUrl({
      url: 'pages/QmartDetail',
      params: { slug: slug }
    }).catch((err: Object) => {
      promptAction.showToast({ message: QmartI18n.tf('open_detail_failed', { 'err': errorText(err) }, this.locale) });
    });
  }

  private openRanking(by: string): void {
    this.getUIContext().getRouter().pushUrl({
      url: 'pages/QmartRanking',
      params: {
        category: this.categoryName,
        by: by
      }
    }).catch((err: Object) => {
      promptAction.showToast({ message: QmartI18n.tf('open_ranking_failed', { 'err': errorText(err) }, this.locale) });
    });
  }

  build() {
    Column() {
      QmartPcShell({ activePage: 'category', activeCategory: this.categoryName }) {
        Stack({ alignContent: Alignment.TopStart }) {
      Refresh({ refreshing: $$this.refreshing }) {
        Scroll() {
        Column({ space: 20 }) {
          if (this.errorText.length > 0) {
            Row({ space: 10 }) {
              SymbolGlyph($r('sys.symbol.exclamationmark_circle'))
                .fontSize(18)
                .fontColor(['#D93025'])
              Text(this.errorText)
                .fontSize(13)
                .fontColor('#D93025')
                .layoutWeight(1)
            }
            .width('calc(100% - 32vp)')
            .margin({ left: 16, right: 16 })
            .padding(14)
            .backgroundColor(this.darkMode ? '#331A1A' : '#FEF2F2')
            .borderRadius(16)
          }

          if (this.loading && !this.hub) {
            Column({ space: 12 }) {
              LoadingProgress().width(32).height(32).color(this.accentColor)
              Text(QmartI18n.tf('cat_loading', { 'cat': QmartI18n.tCategory(this.categoryName, this.locale) }, this.locale))
                .fontSize(13)
                .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
            }
            .width('100%')
            .padding({ top: 96, bottom: 96 })
            .alignItems(HorizontalAlign.Center)
          } else if (this.hub) {
            // 1. Category-specific Top Featured Hero Banners (2-up tall cards on PC/Tablet)
            if (this.hub.hero_banners.length > 0) {
              StoreHeroSwiper({
                banners: this.hub.hero_banners,
                installedTick: this.installedTick,
                onOpenApp: (slug: string) => this.openDetail(slug)
              })
            }

            // 2. Fresh Apps in Category (15 newest, 3 per block)
            TriadAppShelf({
              title: QmartI18n.t('fresh_apps', this.locale),
              apps: this.hub.fresh_apps,
              showRank: false,
              installedTick: this.installedTick,
              onOpenApp: (slug: string) => this.openDetail(slug)
            })

            // 3. Download Chart (15 most downloaded, 3 per block + Full Chart button)
            TriadAppShelf({
              title: QmartI18n.t('download_chart', this.locale),
              apps: this.hub.top_downloads,
              showRank: true,
              moreLabel: QmartI18n.t('full_chart', this.locale),
              installedTick: this.installedTick,
              onOpenApp: (slug: string) => this.openDetail(slug),
              onMore: () => this.openRanking('downloads')
            })

            // 4. Reputation Chart (15 highest rated, 3 per block + Full Chart button)
            TriadAppShelf({
              title: QmartI18n.t('reputation_chart', this.locale),
              apps: this.hub.top_rated,
              showRank: true,
              moreLabel: QmartI18n.t('full_chart', this.locale),
              installedTick: this.installedTick,
              onOpenApp: (slug: string) => this.openDetail(slug),
              onMore: () => this.openRanking('rating')
            })
          }
        }
        .width('100%')
        .padding({
          top: this.statusBarInset + 64,
          bottom: Math.max(24, this.navigationBottomInset) + 36
        })
      }
      .align(Alignment.TopStart)
      .width('100%')
      .height('100%')
      .scrollBar(BarState.Off)
      .edgeEffect(EdgeEffect.Spring)
      }
      .width('100%')
      .height('100%')
      .onRefreshing(async () => {
        await this.loadCategory();
        if (!this.disposed) {
          this.refreshing = false;
        }
      })

      QmartStatusBarBlurOverlay({
        statusBarInset: this.statusBarInset,
        extraHeight: 48
      })

      // Transparent Top Floating Header with Liquid Glass buttons
      Row({ space: 12 }) {
        QmartGlassButton({
          symbol: $r('sys.symbol.chevron_left'),
          liquidGlass: true,
          fixedWidth: 40,
          buttonHeight: 40,
          iconSize: 20,
          onTap: () => {
            safeQmartBack(this.getUIContext());
          }
        })

        Column({ space: 1 }) {
          Text(QmartI18n.tCategory(this.categoryName, this.locale))
            .fontSize(20)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
            .maxLines(1)
          if (this.hub) {
            Text(`${this.hub.total_count}`)
              .fontSize(11)
              .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
          }
        }
        .alignItems(HorizontalAlign.Start)
        .layoutWeight(1)

        QmartGlassButton({
          symbol: $r('sys.symbol.arrow_clockwise'),
          liquidGlass: true,
          fixedWidth: 40,
          buttonHeight: 40,
          iconSize: 18,
          onTap: () => this.loadCategory()
        })
      }
      .width('100%')
      .padding({
        left: 16,
        right: isQmartPc2in1Device() ? QMART_PC_DECOR_RIGHT_INSET : 16,
        top: this.statusBarInset + 8,
        bottom: 10
      })
      .backgroundColor(Color.Transparent)
        }
        .width('100%')
        .height('100%')
        .backgroundColor(this.darkMode ? '#000000' : '#F1F3F5')
      }
    }
    .width('100%')
    .height('100%')
    .direction(this.isRtl ? Direction.Rtl : Direction.Ltr)
    .onSizeChange((_old: SizeOptions, size: SizeOptions) => {
      const h = Number(size.height);
      if (h > 200 && Math.abs(h - this.viewportHeight) > 2) {
        this.viewportHeight = h;
      }
    })
  }
}
