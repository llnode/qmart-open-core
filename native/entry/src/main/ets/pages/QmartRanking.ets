/**
 * Qmart Open Core — Category Full Ranking Chart Page.
 *
 * Displays up to 100 ranked apps for a category (switchable between Top Downloads
 * and Top Rated) using a virtualized `LazyForEach` list, with one-tap navigation to
 * official Huawei AppGallery / AppTest channels or the in-app detail screen.
 */
import { common } from '@kit.AbilityKit';
import { promptAction } from '@kit.ArkUI';
import { AppGalleryPillButton, QmartAppIcon } from '../components/ExploreComponents';
import { QmartGlassButton } from '../components/QmartGlassButton';
import { isQmartPc2in1Device, QMART_PC_DECOR_RIGHT_INSET, QmartPcShell, safeQmartBack } from '../components/QmartPcSidebar';
import { QmartStatusBarBlurOverlay } from '../components/QmartTopBlur';
import { VerifiedShieldIcon } from '../components/StoreShelves';
import { LazyListDataSource } from '../data/LazyListDataSource';
import { OpenCoreStoreActions } from '../data/OpenCoreStoreActions';
import { QmartApi, QmartAppSummary } from '../data/QmartApi';
import { QMART_DEFAULT_ACCENT } from '../data/QmartAppearance';
import { QmartI18n } from '../data/QmartI18n';
import { errorText } from '../jobs/ErrorText';

interface RankingRouteParams {
  category?: string;
  by?: string;
}

interface RankedAppRow {
  rank: number;
  app: QmartAppSummary;
}

@Entry
@Component
struct QmartRanking {
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'en-US';
  @StorageProp('qmartRtl') isRtl: boolean = false;
  @StorageProp('qmartAccent') accentColor: string = QMART_DEFAULT_ACCENT;
  @StorageProp('statusBarInset') statusBarInset: number = 38;
  @StorageProp('navigationBottomInset') navigationBottomInset: number = 20;

  @State categoryName: string = '效率工具';
  @State rankBy: string = 'downloads';
  @State appsCount: number = 0;
  @State loading: boolean = true;
  @State refreshing: boolean = false;
  @State installedTick: number = 0;
  @State errorText: string = '';

  private rankDataSource: LazyListDataSource<RankedAppRow> = new LazyListDataSource<RankedAppRow>();
  private loadToken: number = 0;
  private disposed: boolean = false;

  aboutToAppear(): void {
    this.disposed = false;
    const params = this.getUIContext().getRouter().getParams() as RankingRouteParams | undefined;
    if (params?.category && params.category.length > 0) {
      this.categoryName = params.category;
    }
    if (params?.by === 'rating') {
      this.rankBy = 'rating';
    } else {
      this.rankBy = 'downloads';
    }
    this.loadRanking();
  }

  aboutToDisappear(): void {
    this.disposed = true;
    this.loadToken += 1;
  }

  onBackPress(): boolean {
    safeQmartBack(this.getUIContext());
    return true;
  }

  private async loadRanking(): Promise<void> {
    const token = ++this.loadToken;
    const requestedBy = this.rankBy;
    this.loading = true;
    this.errorText = '';
    try {
      const raw = await QmartApi.getCategoryRanking(this.categoryName, requestedBy, 'all', 100);
      if (this.disposed || token !== this.loadToken || this.rankBy !== requestedBy) {
        return;
      }
      const list = OpenCoreStoreActions.filterEligibleApps(raw);
      const rows: RankedAppRow[] = [];
      for (let i = 0; i < list.length; i++) {
        rows.push({ rank: i + 1, app: list[i] });
      }
      this.appsCount = rows.length;
      this.rankDataSource.setItems(rows);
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

  @Builder
  private ModeSwitcher() {
    Row({ space: 10 }) {
      Button({ type: ButtonType.Capsule, stateEffect: true }) {
        Text(QmartI18n.t('download_chart', this.locale))
          .fontSize(14)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.rankBy === 'downloads' ? Color.White : (this.darkMode ? '#E5E7EB' : '#18181B'))
      }
      .layoutWeight(1)
      .height(38)
      .backgroundColor(this.rankBy === 'downloads' ? this.accentColor : (this.darkMode ? '#1C1C1E' : Color.White))
      .border({ width: 0.6, color: this.rankBy === 'downloads' ? this.accentColor : (this.darkMode ? '#2C2C2E' : '#1A000000') })
      .onClick(() => {
        if (this.rankBy !== 'downloads') {
          this.rankBy = 'downloads';
          this.loadRanking();
        }
      })

      Button({ type: ButtonType.Capsule, stateEffect: true }) {
        Text(QmartI18n.t('reputation_chart', this.locale))
          .fontSize(14)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.rankBy === 'rating' ? Color.White : (this.darkMode ? '#E5E7EB' : '#18181B'))
      }
      .layoutWeight(1)
      .height(38)
      .backgroundColor(this.rankBy === 'rating' ? this.accentColor : (this.darkMode ? '#1C1C1E' : Color.White))
      .border({ width: 0.6, color: this.rankBy === 'rating' ? this.accentColor : (this.darkMode ? '#2C2C2E' : '#1A000000') })
      .onClick(() => {
        if (this.rankBy !== 'rating') {
          this.rankBy = 'rating';
          this.loadRanking();
        }
      })
    }
    .width('100%')
  }

  build() {
    Column() {
      QmartPcShell({ activePage: 'ranking', activeCategory: this.categoryName }) {
        Stack({ alignContent: Alignment.TopStart }) {
      Refresh({ refreshing: $$this.refreshing }) {
        List({ space: 0 }) {
          ListItem() {
            Column({ space: 12 }) {
              this.ModeSwitcher()

              if (this.errorText.length > 0) {
                Text(this.errorText)
                  .fontSize(13)
                  .fontColor('#D93025')
                  .padding(12)
                  .backgroundColor(this.darkMode ? '#331A1A' : '#FEF2F2')
                  .borderRadius(14)
                  .width('100%')
              }
            }
            .width('100%')
            .padding({ bottom: 14 })
          }

          if (this.loading) {
            ListItem() {
              Column({ space: 12 }) {
                LoadingProgress().width(30).height(30).color(this.accentColor)
                Text(QmartI18n.t('rank_loading', this.locale))
                  .fontSize(13)
                  .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
              }
              .width('100%')
              .padding({ top: 72, bottom: 72 })
              .alignItems(HorizontalAlign.Center)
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
            LazyForEach(this.rankDataSource, (row: RankedAppRow) => {
              ListItem() {
                Column() {
                  Row({ space: 12 }) {
                    Text(String(row.rank))
                      .width(26)
                      .textAlign(TextAlign.Center)
                      .fontSize(16)
                      .fontWeight(FontWeight.Bold)
                      .fontColor(this.rankColor(row.rank))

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

                      Text(QmartI18n.tf('rank_meta', {
                        'rating': (row.app.composite_rating ?? 4.0).toFixed(1),
                        'count': String(row.app.download_count),
                        'dev': row.app.developer_name
                      }, this.locale))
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
            }, (row: RankedAppRow) => `rank-${this.rankBy}-${this.locale}-${this.appsCount}-${row.rank}-${row.app.id}-${row.app.latest_version ?? ''}-${this.installedTick}`)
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
        await this.loadRanking();
        if (!this.disposed) {
          this.refreshing = false;
        }
      })

      QmartStatusBarBlurOverlay({
        statusBarInset: this.statusBarInset,
        extraHeight: 48
      })

      // Transparent Top Header with Liquid Glass back button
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

        Text(
          this.categoryName === '全部'
            ? (this.rankBy === 'downloads' ? QmartI18n.t('download_chart', this.locale) : QmartI18n.t('reputation_chart', this.locale))
            : `${QmartI18n.tCategory(this.categoryName, this.locale)} · ${this.rankBy === 'downloads' ? QmartI18n.t('download_chart', this.locale) : QmartI18n.t('reputation_chart', this.locale)}`
        )
          .fontSize(18)
          .fontWeight(FontWeight.Bold)
          .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
          .maxLines(1)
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
