/*
 * Copyright 2026 Qmart Open Core Contributors
 * Licensed under the Apache License, Version 2.0 (the "License").
 */
import { bundleManager, common } from '@kit.AbilityKit';
import { promptAction, router } from '@kit.ArkUI';
import { OpenCoreApi, OpenCoreRegionInfo } from '../data/OpenCoreApi';

@Entry
@Component
struct OpenCoreSettings {
  @StorageProp('ocDarkMode') darkMode: boolean = false;
  @StorageProp('ocTopInset') topInset: number = 36;
  @StorageProp('ocBottomInset') bottomInset: number = 16;

  @State telemetryEnabled: boolean = true;
  @State telemetryBusy: boolean = false;
  @State regionInfo: OpenCoreRegionInfo | undefined = undefined;
  @State versionText: string = '0.1.0 (100001)';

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
    OpenCoreApi.isTelemetryEnabled(this.ctx())
      .then((enabled: boolean) => {
        this.telemetryEnabled = enabled;
      })
      .catch(() => {});
    OpenCoreApi.getRegionInfo()
      .then((info: OpenCoreRegionInfo) => {
        this.regionInfo = info;
      })
      .catch(() => {});
    bundleManager.getBundleInfoForSelf(bundleManager.BundleFlag.GET_BUNDLE_INFO_DEFAULT)
      .then((info: bundleManager.BundleInfo) => {
        this.versionText = `${info.versionName} (${info.versionCode})`;
      })
      .catch(() => {});
  }

  private async toggleTelemetry(enabled: boolean): Promise<void> {
    if (this.telemetryBusy || enabled === this.telemetryEnabled) {
      return;
    }
    this.telemetryBusy = true;
    this.telemetryEnabled = enabled;
    try {
      await OpenCoreApi.setTelemetryEnabled(this.ctx(), enabled);
      promptAction.showToast({
        message: enabled
          ? '已开启匿名统计（终端 IP 满 7 天自动清理）'
          : '已关闭匿名统计并即时清除终端 IP 记录'
      });
    } finally {
      this.telemetryBusy = false;
    }
  }

  private async openUrl(url: string): Promise<void> {
    try {
      await this.ctx().startAbility({
        action: 'ohos.want.action.viewData',
        uri: url
      });
    } catch (err) {
      promptAction.showToast({ message: `无法打开链接：${String(err)}` });
    }
  }

  build() {
    Column({ space: 0 }) {
      Row({ space: 10 }) {
        Button('返回')
          .height(34)
          .fontSize(13)
          .fontColor(this.textPrimary())
          .backgroundColor(this.cardBg())
          .border({ width: 0.5, color: this.strokeColor() })
          .borderRadius(17)
          .padding({ left: 14, right: 14 })
          .onClick(() => router.back())

        Text('设置与隐私合规')
          .fontSize(17)
          .fontWeight(FontWeight.Bold)
          .fontColor(this.textPrimary())
          .layoutWeight(1)
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: this.topInset + 8, bottom: 12 })

      Scroll() {
        Column({ space: 14 }) {
          // Region Status Card
          Column({ space: 6 }) {
            Text('当前 IP 区域策略')
              .fontSize(15)
              .fontWeight(FontWeight.Bold)
              .fontColor(this.textPrimary())
              .width('100%')
            Text(`识别国家 / 地区：${this.regionInfo?.country_code ?? '检测中...'}`)
              .fontSize(13)
              .fontColor('#0A59F7')
              .width('100%')
            Text('Qmart Open Core 面向全球提供服务（含中国大陆及海外），实时按当前 IP 仅加载所在区域合法可用的华为 AppGallery / AppTest 应用。')
              .fontSize(12)
              .fontColor(this.textSecondary())
              .lineHeight(18)
              .width('100%')
          }
          .width('100%')
          .padding(16)
          .backgroundColor(this.cardBg())
          .borderRadius(20)
          .border({ width: 0.5, color: this.strokeColor() })

          // Privacy & Telemetry Card
          Column({ space: 0 }) {
            Row({ space: 12 }) {
              Column({ space: 4 }) {
                Text('匿名统计')
                  .fontSize(15.5)
                  .fontWeight(FontWeight.Medium)
                  .fontColor(this.textPrimary())
                Text('仅统计客户端版本与国家分布，终端 IP 满 7 天自动脱敏清空；关闭后停止上报并即时清除已存 IP。')
                  .fontSize(11.5)
                  .fontColor(this.textSecondary())
                  .lineHeight(17)
              }
              .layoutWeight(1)
              .alignItems(HorizontalAlign.Start)

              Toggle({ type: ToggleType.Switch, isOn: this.telemetryEnabled })
                .enabled(!this.telemetryBusy)
                .selectedColor('#0A59F7')
                .onChange((val: boolean) => this.toggleTelemetry(val))
            }
            .width('100%')
            .padding(16)

            Divider().strokeWidth(0.5).color(this.strokeColor()).margin({ left: 16, right: 16 })

            Row({ space: 12 }) {
              Text('Qmart Open Core 使用条款')
                .fontSize(15)
                .fontColor(this.textPrimary())
                .layoutWeight(1)
              Button('查看')
                .height(32)
                .fontSize(12.5)
                .fontColor('#0A59F7')
                .backgroundColor(this.darkMode ? '#182848' : '#EBF2FF')
                .borderRadius(16)
                .onClick(() => this.openUrl('https://mart.qabc.net/open-core/terms'))
            }
            .width('100%')
            .padding(16)

            Divider().strokeWidth(0.5).color(this.strokeColor()).margin({ left: 16, right: 16 })

            Row({ space: 12 }) {
              Text('Qmart Open Core 隐私政策')
                .fontSize(15)
                .fontColor(this.textPrimary())
                .layoutWeight(1)
              Button('查看')
                .height(32)
                .fontSize(12.5)
                .fontColor('#0A59F7')
                .backgroundColor(this.darkMode ? '#182848' : '#EBF2FF')
                .borderRadius(16)
                .onClick(() => this.openUrl('https://mart.qabc.net/open-core/privacy'))
            }
            .width('100%')
            .padding(16)

            Divider().strokeWidth(0.5).color(this.strokeColor()).margin({ left: 16, right: 16 })

            Row({ space: 12 }) {
              Text('DMCA / 侵权与合规下架通道')
                .fontSize(15)
                .fontColor(this.textPrimary())
                .layoutWeight(1)
              Button('前往')
                .height(32)
                .fontSize(12.5)
                .fontColor('#0A59F7')
                .backgroundColor(this.darkMode ? '#182848' : '#EBF2FF')
                .borderRadius(16)
                .onClick(() => this.openUrl('https://mart.qabc.net/dmca'))
            }
            .width('100%')
            .padding(16)
          }
          .width('100%')
          .backgroundColor(this.cardBg())
          .borderRadius(20)
          .border({ width: 0.5, color: this.strokeColor() })

          // About Card
          Column({ space: 6 }) {
            Text(`Qmart Open Core v${this.versionText}`)
              .fontSize(15)
              .fontWeight(FontWeight.Bold)
              .fontColor(this.textPrimary())
              .width('100%')
            Text('Apache-2.0 开源许可 · 零签名/零侧载代码 · 仅需网络权限')
              .fontSize(12)
              .fontColor(this.textSecondary())
              .width('100%')
            Button('访问开源仓库 (GitHub)')
              .height(36)
              .fontSize(13)
              .fontColor('#FFFFFF')
              .backgroundColor('#0A59F7')
              .borderRadius(18)
              .margin({ top: 6 })
              .onClick(() => this.openUrl('https://github.com/llnode/qmart-open-core'))
          }
          .width('100%')
          .padding(16)
          .alignItems(HorizontalAlign.Start)
          .backgroundColor(this.cardBg())
          .borderRadius(20)
          .border({ width: 0.5, color: this.strokeColor() })
        }
        .padding({ left: 16, right: 16, bottom: this.bottomInset + 24 })
      }
      .layoutWeight(1)
      .scrollBar(BarState.Off)
    }
    .width('100%')
    .height('100%')
    .backgroundColor(this.bgColor())
  }
}
