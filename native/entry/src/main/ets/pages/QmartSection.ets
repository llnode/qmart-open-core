import { common } from '@kit.AbilityKit';
import { promptAction } from '@kit.ArkUI';
import { AppGalleryPillButton, QmartAppIcon } from '../components/ExploreComponents';
import { QmartGlassButton } from '../components/QmartGlassButton';
import { isQmartPc2in1Device, QMART_PC_DECOR_RIGHT_INSET, QmartPcShell, safeQmartBack } from '../components/QmartPcSidebar';
import { QmartStatusBarBlurOverlay } from '../components/QmartTopBlur';
import { StoreCategoriesSection, VerifiedShieldIcon } from '../components/StoreShelves';
import { LazyListDataSource } from '../data/LazyListDataSource';
import { OpenCoreStoreActions } from '../data/OpenCoreStoreActions';
import { QmartApi, QmartAppSummary, QmartCategoryCount } from '../data/QmartApi';
import { QMART_DEFAULT_ACCENT } from '../data/QmartAppearance';
import { QmartI18n } from '../data/QmartI18n';
import { RecentDownloadsStore } from '../data/RecentDownloadsStore';
import { errorText } from '../jobs/ErrorText';

interface SectionRouteParams {
  sectionKey?: string;
  title?: string;
  subtitle?: string;
  showRank?: boolean;
}

interface SectionAppRow {
  rank: number;
  app: QmartAppSummary;
}

@Entry
@Component
struct QmartSection {
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'en-US';
  @StorageProp('qmartRtl') isRtl: boolean = false;
  @StorageProp('qmartAccent') accentColor: string = QMART_DEFAULT_ACCENT;
  @StorageProp('statusBarInset') statusBarInset: number = 38;
  @StorageProp('navigationBottomInset') navigationBottomInset: number = 20;

  @State sectionKey: string = 'worth_trying';
  @State sectionTitle: string = '';
  @State sectionSubtitle: string = '';
  @State showRank: boolean = false;
  @State appsCount: number = 0;
  @State totalCount: number = 0;
  @State categories: QmartCategoryCount[] = [];
  @State loading: boolean = true;
  @State refreshing: boolean = false;
  @State errorText: string = '';

  private rowDataSource: LazyListDataSource<SectionAppRow> = new LazyListDataSource<SectionAppRow>();
  private loadToken: number = 0;
  private disposed: boolean = false;

  aboutToAppear(): void {
    this.disposed = false;
    const params = this.getUIContext().getRouter().getParams() as SectionRouteParams | undefined;
    if (params?.sectionKey && params.sectionKey.length > 0) {
      this.sectionKey = params.sectionKey;
    }
    if (params?.title && params.title.length > 0) {
      this.sectionTitle = params.title;
    }
    if (params?.subtitle && params.subtitle.length > 0) {
      this.sectionSubtitle = params.subtitle;
    }
    if (params?.showRank === true) {
      this.showRank = true;
    }
    this.loadSection();
  }

  aboutToDisappear(): void {
    this.disposed = true;
    this.loadToken += 1;
  }

  onBackPress(): boolean {
    safeQmartBack(this.getUIContext());
    return true;
  }

  private async loadSection(forceRefresh: boolean = false): Promise<void> {
    const token = ++this.loadToken;
    this.loading = true;
    this.errorText = '';
    try {
      const ctx = this.getUIContext().getHostContext() as common.UIAbilityContext;
      if (this.sectionKey === 'categories') {
        const home = await QmartApi.getAppsHome('all', forceRefresh);
        if (this.disposed || token !== this.loadToken) {
          return;
        }
        this.categories = home.categories;
        this.sectionTitle = QmartI18n.t('categories', this.locale);
        this.sectionSubtitle = '';
        this.appsCount = home.categories.length;
        this.totalCount = home.categories.length;
      } else {
        const signals = await RecentDownloadsStore.load(ctx);
        const sec = await QmartApi.getStoreSection(
          this.sectionKey,
          'all',
          150,
          undefined,
          signals.bundles,
          signals.slugs
        );
        if (this.disposed || token !== this.loadToken) {
          return;
        }
        if (sec.title && sec.title.length > 0) {
          this.sectionTitle = sec.title;
        }
        this.sectionSubtitle = sec.subtitle ?? '';
        this.showRank = Boolean(sec.show_rank);
        const list = OpenCoreStoreActions.filterEligibleApps(sec.apps);
        const rows: SectionAppRow[] = [];
        for (let i = 0; i < list.length; i++) {
          rows.push({ rank: i + 1, app: list[i] });
        }
        this.appsCount = rows.length;
        this.totalCount = rows.length;
        this.rowDataSource.setItems(rows);
      }
    } catch (err) {
      if (!this.disposed && token === this.loadToken) {
        this.errorText = QmartI18n.tf('rank_load_failed', { 'err': errorText(err) }, this.locale);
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

  private openCategory(category: string): void {
    this.getUIContext().getRouter().pushUrl({
      url: 'pages/QmartCategory',
      params: { category: category }
    }).catch((err: Object) => {
      promptAction.showToast({ message: QmartI18n.tf('open_category_failed', { 'err': errorText(err) }, this.locale) });
    });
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

  private resolvedHeaderTitle(): string {
    if (this.sectionTitle.length > 0) {
      return this.sectionTitle;
    }
    if (this.sectionKey === 'categories') {
      return QmartI18n.t('categories', this.locale);
    }
    return this.sectionKey;
  }

  build() {
    Column() {
      QmartPcShell({ activePage: 'section' }) {
        Stack({ alignContent: Alignment.TopStart }) {
          Refresh({ refreshing: $$this.refreshing }) {
            List({ space: 0 }) {
              if (this.errorText.length > 0) {
                ListItem() {
                  Text(this.errorText)
                    .fontSize(13)
                    .fontColor('#D93025')
                    .padding(12)
                    .backgroundColor(this.darkMode ? '#331A1A' : '#FEF2F2')
                    .borderRadius(14)
                    .width('100%')
                    .margin({ bottom: 12 })
                }
              }

              if (this.loading) {
                ListItem() {
                  Column({ space: 12 }) {
                    LoadingProgress().width(30).height(30).color(this.accentColor)
                    Text(QmartI18n.t('apps_loading', this.locale))
                      .fontSize(13)
                      .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
                  }
                  .width('100%')
                  .padding({ top: 72, bottom: 72 })
                  .alignItems(HorizontalAlign.Center)
                }
              } else if (this.sectionKey === 'categories') {
                ListItem() {
                  StoreCategoriesSection({
                    title: QmartI18n.t('categories', this.locale),
                    categories: this.categories,
                    edgeInset: 0,
                    showHeader: false,
                    onOpenCategory: (cat: string) => this.openCategory(cat)
                  })
                }
              } else if (this.appsCount === 0) {
                ListItem() {
                  Text(QmartI18n.t('rank_empty', this.locale))
                    .fontSize(14)
                    .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
                    .padding(40)
                    .width('100%')
                    .textAlign(TextAlign.Center)
                }
              } else {
                LazyForEach(this.rowDataSource, (row: SectionAppRow) => {
                  ListItem() {
                    Column() {
                      Row({ space: 12 }) {
                        if (this.showRank) {
                          Text(String(row.rank))
                            .width(28)
                            .textAlign(TextAlign.Center)
                            .fontSize(16)
                            .fontWeight(FontWeight.Bold)
                            .fontColor(this.rankColor(row.rank))
                        }

                        QmartAppIcon({
                          iconUrl: row.app.icon_url ?? '',
                          fallbackText: row.app.name,
                          iconSize: 54,
                          iconRadius: 13
                        })

                        Column({ space: 3 }) {
                          Row({ space: 0 }) {
                            Text(row.app.name)
                              .fontSize(15)
                              .fontWeight(FontWeight.Medium)
                              .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                              .maxLines(1)
                              .textOverflow({ overflow: TextOverflow.Ellipsis })
                              .constraintSize({ maxWidth: '82%' })
                            if (row.app.is_claimed) {
                              VerifiedShieldIcon({ iconSize: 14 })
                            }
                          }
                          .width('100%')
                          .alignItems(VerticalAlign.Center)

                          Text(row.app.subtitle || row.app.developer_name)
                            .fontSize(12)
                            .fontColor(this.darkMode ? '#9CA3AF' : '#7A828E')
                            .maxLines(1)
                            .textOverflow({ overflow: TextOverflow.Ellipsis })
                            .width('100%')

                          Text(`★ ${(row.app.composite_rating ?? 4.0).toFixed(1)} · ${QmartI18n.tCategory(row.app.category, this.locale)}${row.app.download_count > 0 ? ' · ' + row.app.download_count : ''}`)
                            .fontSize(11)
                            .fontColor(this.darkMode ? '#6B7280' : '#9AA2B0')
                            .maxLines(1)
                            .width('100%')
                        }
                        .layoutWeight(1)
                        .alignItems(HorizontalAlign.Start)

                        AppGalleryPillButton({
                          label: OpenCoreStoreActions.pillLabel(row.app, this.locale),
                          darkSurface: false,
                          darkMode: this.darkMode,
                          onTap: () => {
                            const ctx = this.getUIContext().getHostContext() as common.UIAbilityContext;
                            if (OpenCoreStoreActions.preferredOfficialStoreUrl(row.app).length > 0) {
                              OpenCoreStoreActions.openAppOfficialChannel(ctx, row.app, this.locale);
                            } else {
                              this.openDetail(row.app.slug);
                            }
                          }
                        })
                      }
                      .width('100%')
                      .padding({ left: 14, right: 14, top: 12, bottom: 12 })
                      .onClick(() => this.openDetail(row.app.slug))
                    }
                    .width('100%')
                    .backgroundColor(this.darkMode ? '#1C1C1E' : Color.White)
                    .borderRadius({
                      topLeft: row.rank === 1 ? 20 : 0,
                      topRight: row.rank === 1 ? 20 : 0,
                      bottomLeft: row.rank === this.appsCount ? 20 : 0,
                      bottomRight: row.rank === this.appsCount ? 20 : 0
                    })
                  }
                }, (row: SectionAppRow) => `sec-${this.sectionKey}-${this.locale}-${this.appsCount}-${row.rank}-${row.app.id}-${row.app.latest_version ?? ''}`)
              }
            }
            .width('100%')
            .height('100%')
            .cachedCount(8)
            .scrollBar(BarState.Off)
            .edgeEffect(EdgeEffect.Spring)
            .contentStartOffset(this.statusBarInset + 64)
            .contentEndOffset(Math.max(24, this.navigationBottomInset) + 32)
            .padding({ left: 16, right: 16 })
          }
          .width('100%')
          .height('100%')
          .onRefreshing(async () => {
            await this.loadSection(true);
            if (!this.disposed) {
              this.refreshing = false;
            }
          })

          QmartStatusBarBlurOverlay({
            statusBarInset: this.statusBarInset,
            extraHeight: 48
          })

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
              Text(this.resolvedHeaderTitle())
                .fontSize(18)
                .fontWeight(FontWeight.Bold)
                .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
                .maxLines(1)
                .textOverflow({ overflow: TextOverflow.Ellipsis })
              if (this.sectionSubtitle.length > 0) {
                Text(this.sectionSubtitle)
                  .fontSize(11)
                  .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
                  .maxLines(1)
                  .textOverflow({ overflow: TextOverflow.Ellipsis })
              }
            }
            .alignItems(HorizontalAlign.Start)
            .layoutWeight(1)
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
  }
}
