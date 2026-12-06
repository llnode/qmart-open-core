/*
 * Copyright 2026 Qmart Open Core Contributors
 * Licensed under the Apache License, Version 2.0 (the "License").
 *
 * Qmart Open Core App Detail:
 * - Commercial HarmonyOS ONLY redirects to regionally available AppGallery or AppTest.
 * - Contains ZERO signing, AGC, HDC, or sideload installation UI or code.
 */
import { common } from '@kit.AbilityKit';
import { promptAction, router } from '@kit.ArkUI';
import { OpenCoreApi, OpenCoreAppDetail, OpenCoreMediaItem, resolveMediaUrl } from '../data/OpenCoreApi';

interface DetailParams {
  slug?: string;
}

@Entry
@Component
struct OpenCoreDetail {
  @StorageProp('ocDarkMode') darkMode: boolean = false;
  @StorageProp('ocTopInset') topInset: number = 36;
  @StorageProp('ocBottomInset') bottomInset: number = 16;

  @State app: OpenCoreAppDetail | undefined = undefined;
  @State loading: boolean = true;
  @State errorText: string = '';
  private slug: string = '';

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
    const params = router.getParams() as DetailParams | undefined;
    this.slug = (params?.slug ?? '').trim();
    this.loadDetail();
  }

  private async loadDetail(): Promise<void> {
    if (this.slug.length === 0) {
      this.errorText = '缺少应用标识';
      this.loading = false;
      return;
    }
    this.loading = true;
    this.errorText = '';
    try {
      const detail = await OpenCoreApi.getRegionalAppDetail(this.slug);
      this.app = detail;
      this.probeDetailRelease(detail);
    } catch (err) {
      this.errorText = `该应用在您当前所在区域暂无可用的官方渠道或加载失败：${String(err)}`;
    } finally {
      this.loading = false;
    }
  }

  private async probeDetailRelease(detail: OpenCoreAppDetail): Promise<void> {
    const repo = (detail.github_repo ?? '').trim();
    if (repo.length === 0) {
      return;
    }
    const tag = await OpenCoreApi.probeGitHubLatestTag(repo, detail.release_tag_prefix ?? '');
    if (tag.length === 0) {
      return;
    }
    const known = (detail.latest_version ?? '').trim().replace(/^[vV]/, '');
    const obs = tag.trim().replace(/^[vV]/, '');
    if (known.length > 0 && obs === known) {
      return;
    }
    await OpenCoreApi.reportUpdateHint(this.ctx(), detail.slug, tag, 'open_core_detail');
  }

  private async openExternalUrl(url: string): Promise<void> {
    try {
      await this.ctx().startAbility({
        action: 'ohos.want.action.viewData',
        uri: url
      });
    } catch (err) {
      promptAction.showToast({ message: `无法打开链接：${String(err)}` });
    }
  }

  private allScreenshots(): OpenCoreMediaItem[] {
    if (!this.app || !this.app.screenshots) {
      return [];
    }
    const keys: string[] = ['phone', 'tablet', 'pc_2in1'];
    const out: OpenCoreMediaItem[] = [];
    for (let i = 0; i < keys.length; i++) {
      const list = this.app.screenshots[keys[i]];
      if (list && list.length > 0) {
        for (let j = 0; j < list.length; j++) {
          out.push(list[j]);
        }
      }
    }
    return out;
  }

  build() {
    Column({ space: 0 }) {
      // Top Navigation Bar
      Row({ space: 10 }) {
        Button('返回')
          .height(34)
          .fontSize(13)
          .fontColor(this.textPrimary())
          .backgroundColor(this.cardBg())
          .border({ width: 0.5, color: this.strokeColor() })
          .borderRadius(17)
          .padding({ left: 14, right: 14 })
          .onClick(() => {
            router.back();
          })

        Text(this.app ? this.app.name : '应用详情')
          .fontSize(16.5)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.textPrimary())
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
          .layoutWeight(1)
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: this.topInset + 8, bottom: 10 })

      if (this.loading) {
        Column({ space: 10 }) {
          LoadingProgress().width(36).height(36).color('#0A59F7')
          Text('加载应用详情...').fontSize(13).fontColor(this.textSecondary())
        }
        .width('100%')
        .layoutWeight(1)
        .justifyContent(FlexAlign.Center)
      } else if (this.errorText.length > 0 || !this.app) {
        Column({ space: 12 }) {
          Text(this.errorText || '应用不存在')
            .fontSize(14)
            .fontColor('#DC2626')
            .textAlign(TextAlign.Center)
            .padding({ left: 24, right: 24 })
          Button('返回目录')
            .height(36)
            .backgroundColor('#0A59F7')
            .fontColor('#FFFFFF')
            .borderRadius(18)
            .onClick(() => router.back())
        }
        .width('100%')
        .layoutWeight(1)
        .justifyContent(FlexAlign.Center)
      } else {
        Scroll() {
          Column({ space: 14 }) {
            // Identity Card
            Column({ space: 14 }) {
              Row({ space: 14 }) {
                Image(resolveMediaUrl(this.app.icon_url) || $r('app.media.app_icon'))
                  .width(72)
                  .height(72)
                  .borderRadius(18)
                  .objectFit(ImageFit.Cover)
                  .backgroundColor(this.strokeColor())

                Column({ space: 4 }) {
                  Text(this.app.name)
                    .fontSize(20)
                    .fontWeight(FontWeight.Bold)
                    .fontColor(this.textPrimary())
                  Text(this.app.subtitle || this.app.category)
                    .fontSize(13)
                    .fontColor(this.textSecondary())
                    .maxLines(2)
                  Text(`${this.app.category} · ${this.app.developer_name || 'Open Source'}`)
                    .fontSize(11.5)
                    .fontColor(this.textSecondary())
                }
                .layoutWeight(1)
                .alignItems(HorizontalAlign.Start)
              }
              .width('100%')

              // Official Store Redirect Buttons ONLY (zero signing / zero sideload)
              Row({ space: 10 }) {
                if ((this.app.appgallery_url ?? '').trim().length > 0) {
                  Button('前往华为 AppGallery 获取')
                    .layoutWeight(1)
                    .height(42)
                    .fontSize(14)
                    .fontWeight(FontWeight.Medium)
                    .fontColor('#FFFFFF')
                    .backgroundColor('#0A59F7')
                    .borderRadius(21)
                    .onClick(() => {
                      this.openExternalUrl((this.app?.appgallery_url ?? '').trim());
                    })
                }
                if ((this.app.apptest_url ?? '').trim().length > 0) {
                  Button('前往华为 AppTest 邀测')
                    .layoutWeight(1)
                    .height(42)
                    .fontSize(14)
                    .fontWeight(FontWeight.Medium)
                    .fontColor((this.app.appgallery_url ?? '').trim().length > 0 ? '#0A59F7' : '#FFFFFF')
                    .backgroundColor((this.app.appgallery_url ?? '').trim().length > 0
                      ? (this.darkMode ? '#182848' : '#EBF2FF')
                      : '#0A59F7')
                    .borderRadius(21)
                    .onClick(() => {
                      this.openExternalUrl((this.app?.apptest_url ?? '').trim());
                    })
                }
              }
              .width('100%')

              Text('合规说明：Qmart Open Core 商用鸿蒙版不含任何签名或侧载代码，仅为您跳转当前区域可用的华为官方 AppGallery / AppTest 页面。')
                .fontSize(11.5)
                .fontColor(this.textSecondary())
                .lineHeight(17)
            }
            .width('100%')
            .padding(16)
            .backgroundColor(this.cardBg())
            .borderRadius(20)
            .border({ width: 0.5, color: this.strokeColor() })

            // Screenshots
            if (this.allScreenshots().length > 0) {
              Column({ space: 10 }) {
                Text('应用预览')
                  .fontSize(15)
                  .fontWeight(FontWeight.Bold)
                  .fontColor(this.textPrimary())
                  .width('100%')

                Scroll() {
                  Row({ space: 10 }) {
                    ForEach(this.allScreenshots(), (shot: OpenCoreMediaItem) => {
                      Image(resolveMediaUrl(shot.url))
                        .height(220)
                        .borderRadius(14)
                        .objectFit(ImageFit.Cover)
                        .backgroundColor(this.strokeColor())
                    }, (shot: OpenCoreMediaItem) => `${shot.id}`)
                  }
                }
                .scrollable(ScrollDirection.Horizontal)
                .scrollBar(BarState.Off)
                .width('100%')
              }
              .width('100%')
              .padding(16)
              .backgroundColor(this.cardBg())
              .borderRadius(20)
              .border({ width: 0.5, color: this.strokeColor() })
            }

            // Description
            Column({ space: 8 }) {
              Text('应用介绍')
                .fontSize(15)
                .fontWeight(FontWeight.Bold)
                .fontColor(this.textPrimary())
                .width('100%')

              Text(this.app.description || '暂无详细介绍')
                .fontSize(13.5)
                .fontColor(this.textSecondary())
                .lineHeight(21)
                .width('100%')
            }
            .width('100%')
            .padding(16)
            .backgroundColor(this.cardBg())
            .borderRadius(20)
            .border({ width: 0.5, color: this.strokeColor() })

            // Open-Source Metadata
            Column({ space: 8 }) {
              Text('开源与合规信息')
                .fontSize(15)
                .fontWeight(FontWeight.Bold)
                .fontColor(this.textPrimary())
                .width('100%')

              Text(`包名：${this.app.bundle_name}`)
                .fontSize(12.5)
                .fontColor(this.textSecondary())
                .width('100%')

              if ((this.app.github_repo ?? '').trim().length > 0) {
                Row({ space: 8 }) {
                  Text(`GitHub：${this.app.github_repo}`)
                    .fontSize(12.5)
                    .fontColor('#0A59F7')
                    .layoutWeight(1)
                    .onClick(() => {
                      this.openExternalUrl(`https://github.com/${(this.app?.github_repo ?? '').trim()}`);
                    })
                }
                .width('100%')
              }
            }
            .width('100%')
            .padding(16)
            .backgroundColor(this.cardBg())
            .borderRadius(20)
            .border({ width: 0.5, color: this.strokeColor() })
          }
          .padding({ left: 16, right: 16, bottom: this.bottomInset + 24 })
        }
        .layoutWeight(1)
        .scrollBar(BarState.Off)
      }
    }
    .width('100%')
    .height('100%')
    .backgroundColor(this.bgColor())
  }
}
