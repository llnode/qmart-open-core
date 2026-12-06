/*
 * Copyright 2026 Qmart Open Core Contributors
 * Licensed under the Apache License, Version 2.0 (the "License").
 */
import { bundleManager, common } from '@kit.AbilityKit';
import { promptAction, router } from '@kit.ArkUI';
import { deviceInfo } from '@kit.BasicServicesKit';
import { OpenCoreApi, OpenCoreAppSummary, OpenCoreRegionInfo, resolveMediaUrl } from '../data/OpenCoreApi';

const CATEGORIES: string[] = [
  '全部',
  '效率工具',
  '影音娱乐',
  '社交通讯',
  '阅读资讯',
  '开发调试',
  '系统增强',
  '生活服务',
  '游戏'
];

@Entry
@Component
struct OpenCoreHome {
  @StorageProp('ocDarkMode') darkMode: boolean = false;
  @StorageProp('ocTopInset') topInset: number = 36;
  @StorageProp('ocBottomInset') bottomInset: number = 16;

  @State regionInfo: OpenCoreRegionInfo | undefined = undefined;
  @State apps: OpenCoreAppSummary[] = [];
  @State selectedCategory: string = '全部';
  @State searchText: string = '';
  @State loading: boolean = true;
  @State refreshing: boolean = false;
  @State errorText: string = '';

  private ctx(): common.UIAbilityContext {
    return this.getUIContext().getHostContext() as common.UIAbilityContext;
  }

  private bgColor(): string {
    return this.darkMode ? '#0F1115' : '#F4F6FA';
  }

  private cardBg(): string {
    return this.darkMode ? '#1A1E26' : '#FFFFFF';
  }

  private textPrimary(): string {
    return this.darkMode ? '#F3F6FC' : '#111827';
  }

  private textSecondary(): string {
    return this.darkMode ? '#9CA3AF' : '#6B7280';
  }

  private strokeColor(): string {
    return this.darkMode ? '#2A303C' : '#E5E7EB';
  }

  aboutToAppear(): void {
    this.loadCatalog();
    // 1 lightweight crowdsourced GitHub Release probe on launch
    setTimeout(() => {
      OpenCoreApi.probeOneReleaseOnLaunch(this.ctx()).catch(() => {});
    }, 3000);
    // Optional telemetry heartbeat (respects in-app Anonymous Telemetry switch)
    setTimeout(() => {
      bundleManager.getBundleInfoForSelf(bundleManager.BundleFlag.GET_BUNDLE_INFO_DEFAULT)
        .then((info: bundleManager.BundleInfo) => {
          return OpenCoreApi.sendHeartbeatIfEnabled(
            this.ctx(),
            String(deviceInfo.deviceType || 'phone'),
            String(deviceInfo.marketName || deviceInfo.productModel || 'HarmonyOS'),
            String(info.versionName || '0.1.0'),
            Number(info.versionCode || 100001),
            String(deviceInfo.osFullName || '')
          );
        })
        .catch(() => {});
    }, 5000);
  }

  private async loadCatalog(): Promise<void> {
    this.loading = this.apps.length === 0;
    this.errorText = '';
    try {
      const reg = await OpenCoreApi.getRegionInfo();
      this.regionInfo = reg;
      const list = await OpenCoreApi.listRegionalApps(this.searchText, this.selectedCategory);
      this.apps = list;
    } catch (err) {
      this.errorText = `加载区域目录失败：${String(err)}`;
    } finally {
      this.loading = false;
      this.refreshing = false;
    }
  }

  private async openOfficialStore(url: string): Promise<void> {
    try {
      await this.ctx().startAbility({
        action: 'ohos.want.action.viewData',
        uri: url
      });
    } catch (err) {
      promptAction.showToast({ message: `无法跳转官方商店：${String(err)}` });
    }
  }

  private channelLabel(app: OpenCoreAppSummary): string {
    const hasAg = (app.appgallery_url ?? '').trim().length > 0;
    const hasAt = (app.apptest_url ?? '').trim().length > 0;
    if (hasAg && hasAt) {
      return 'AppGallery · AppTest';
    }
    if (hasAg) {
      return 'AppGallery';
    }
    if (hasAt) {
      return 'AppTest 邀测';
    }
    return '官方渠道';
  }

  @Builder
  private AppRow(app: OpenCoreAppSummary) {
    Row({ space: 12 }) {
      Image(resolveMediaUrl(app.icon_url) || $r('app.media.app_icon'))
        .width(54)
        .height(54)
        .borderRadius(14)
        .objectFit(ImageFit.Cover)
        .backgroundColor(this.strokeColor())

      Column({ space: 4 }) {
        Row({ space: 6 }) {
          Text(app.name)
            .fontSize(15.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.textPrimary())
            .maxLines(1)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
            .layoutWeight(1)

          Text(this.channelLabel(app))
            .fontSize(10.5)
            .fontColor('#0A59F7')
            .backgroundColor(this.darkMode ? '#182848' : '#EBF2FF')
            .padding({ left: 7, right: 7, top: 2, bottom: 2 })
            .borderRadius(8)
        }
        .width('100%')

        Text(app.subtitle || app.category)
          .fontSize(12.5)
          .fontColor(this.textSecondary())
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })

        Row({ space: 8 }) {
          Text(app.category)
            .fontSize(11)
            .fontColor(this.textSecondary())
          if ((app.developer_name ?? '').length > 0) {
            Text(`· ${app.developer_name}`)
              .fontSize(11)
              .fontColor(this.textSecondary())
              .maxLines(1)
          }
        }
      }
      .layoutWeight(1)
      .alignItems(HorizontalAlign.Start)

      Button((app.appgallery_url ?? '').length > 0 ? '市场' : '邀测')
        .height(32)
        .fontSize(12.5)
        .fontWeight(FontWeight.Medium)
        .fontColor('#FFFFFF')
        .backgroundColor('#0A59F7')
        .borderRadius(16)
        .padding({ left: 14, right: 14 })
        .onClick(() => {
          const targetUrl = (app.appgallery_url ?? '').trim() || (app.apptest_url ?? '').trim();
          if (targetUrl.length > 0) {
            this.openOfficialStore(targetUrl);
          }
        })
    }
    .width('100%')
    .padding(14)
    .backgroundColor(this.cardBg())
    .borderRadius(18)
    .border({ width: 0.5, color: this.strokeColor() })
    .onClick(() => {
      router.pushUrl({
        url: 'pages/OpenCoreDetail',
        params: { slug: app.slug }
      }).catch(() => {});
    })
  }

  build() {
    Column({ space: 0 }) {
      // Header Bar
      Row({ space: 10 }) {
        Image($r('app.media.app_icon'))
          .width(34)
          .height(34)
          .borderRadius(9)

        Column({ space: 2 }) {
          Row({ space: 6 }) {
            Text('Qmart Open Core')
              .fontSize(18)
              .fontWeight(FontWeight.Bold)
              .fontColor(this.textPrimary())
            Text(this.regionInfo ? `IP: ${this.regionInfo.country_code}` : 'Apache-2.0')
              .fontSize(10.5)
              .fontWeight(FontWeight.Medium)
              .fontColor('#059669')
              .backgroundColor(this.darkMode ? '#0E2E24' : '#ECFDF5')
              .padding({ left: 7, right: 7, top: 2, bottom: 2 })
              .borderRadius(8)
          }
          Text('仅加载当前 IP 区域可用的官方 AppGallery / AppTest 应用')
            .fontSize(11)
            .fontColor(this.textSecondary())
            .maxLines(1)
        }
        .layoutWeight(1)
        .alignItems(HorizontalAlign.Start)

        Button('设置')
          .height(32)
          .fontSize(12.5)
          .fontColor(this.textPrimary())
          .backgroundColor(this.cardBg())
          .border({ width: 0.5, color: this.strokeColor() })
          .borderRadius(16)
          .padding({ left: 12, right: 12 })
          .onClick(() => {
            router.pushUrl({ url: 'pages/OpenCoreSettings' }).catch(() => {});
          })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: this.topInset + 8, bottom: 10 })

      // Search Input
      Row({ space: 8 }) {
        TextInput({ placeholder: '搜索当前区域可用开源应用...', text: this.searchText })
          .layoutWeight(1)
          .height(40)
          .fontSize(14)
          .fontColor(this.textPrimary())
          .placeholderColor(this.textSecondary())
          .backgroundColor(this.cardBg())
          .border({ width: 0.5, color: this.strokeColor() })
          .borderRadius(20)
          .padding({ left: 14, right: 14 })
          .onChange((val: string) => {
            this.searchText = val;
          })
          .onSubmit(() => {
            this.loadCatalog();
          })

        Button('搜索')
          .height(40)
          .fontSize(13.5)
          .fontColor('#FFFFFF')
          .backgroundColor('#0A59F7')
          .borderRadius(20)
          .padding({ left: 16, right: 16 })
          .onClick(() => {
            this.loadCatalog();
          })
      }
      .width('100%')
      .padding({ left: 16, right: 16, bottom: 10 })

      // Category Strip
      Scroll() {
        Row({ space: 8 }) {
          ForEach(CATEGORIES, (cat: string) => {
            Text(cat)
              .fontSize(13)
              .fontWeight(this.selectedCategory === cat ? FontWeight.Medium : FontWeight.Normal)
              .fontColor(this.selectedCategory === cat ? '#FFFFFF' : this.textPrimary())
              .backgroundColor(this.selectedCategory === cat ? '#0A59F7' : this.cardBg())
              .border({ width: 0.5, color: this.selectedCategory === cat ? '#0A59F7' : this.strokeColor() })
              .borderRadius(16)
              .padding({ left: 13, right: 13, top: 6, bottom: 6 })
              .onClick(() => {
                if (this.selectedCategory !== cat) {
                  this.selectedCategory = cat;
                  this.loadCatalog();
                }
              })
          }, (cat: string) => cat)
        }
        .padding({ left: 16, right: 16 })
      }
      .scrollable(ScrollDirection.Horizontal)
      .scrollBar(BarState.Off)
      .width('100%')
      .margin({ bottom: 10 })

      // App List
      Refresh({ refreshing: $$this.refreshing }) {
        if (this.loading) {
          Column({ space: 10 }) {
            LoadingProgress().width(36).height(36).color('#0A59F7')
            Text('正在按当前 IP 区域匹配官方可用应用...')
              .fontSize(13)
              .fontColor(this.textSecondary())
          }
          .width('100%')
          .height('100%')
          .justifyContent(FlexAlign.Center)
        } else if (this.errorText.length > 0) {
          Column({ space: 12 }) {
            Text(this.errorText)
              .fontSize(13.5)
              .fontColor('#DC2626')
              .textAlign(TextAlign.Center)
              .padding({ left: 24, right: 24 })
            Button('重试')
              .height(36)
              .backgroundColor('#0A59F7')
              .fontColor('#FFFFFF')
              .borderRadius(18)
              .onClick(() => this.loadCatalog())
          }
          .width('100%')
          .height('100%')
          .justifyContent(FlexAlign.Center)
        } else if (this.apps.length === 0) {
          Column({ space: 8 }) {
            Text('当前区域暂无匹配应用')
              .fontSize(15)
              .fontWeight(FontWeight.Medium)
              .fontColor(this.textPrimary())
            Text('Qmart Open Core 仅展示您所在国家/地区华为 AppGallery 或 AppTest 可用的合规应用。')
              .fontSize(12.5)
              .fontColor(this.textSecondary())
              .textAlign(TextAlign.Center)
              .padding({ left: 28, right: 28 })
          }
          .width('100%')
          .height('100%')
          .justifyContent(FlexAlign.Center)
        } else {
          List({ space: 10 }) {
            ForEach(this.apps, (app: OpenCoreAppSummary) => {
              ListItem() {
                this.AppRow(app)
              }
            }, (app: OpenCoreAppSummary) => `${app.id}-${app.slug}`)
          }
          .width('100%')
          .height('100%')
          .padding({ left: 16, right: 16, bottom: this.bottomInset + 20 })
          .scrollBar(BarState.Off)
        }
      }
      .layoutWeight(1)
      .onRefreshing(() => {
        this.loadCatalog();
      })
    }
    .width('100%')
    .height('100%')
    .backgroundColor(this.bgColor())
  }
}
