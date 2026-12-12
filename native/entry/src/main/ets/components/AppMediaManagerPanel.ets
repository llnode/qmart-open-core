/**
 * Qmart Open Core — Developer / Staff App Media Manager.
 *
 * Allows authenticated developers (for their own apps) and staff reviewers to upload
 * or replace the app icon, hero cover, and per-form-factor screenshots (up to 10 each,
 * aligned with the backend `MAX_SCREENSHOTS_PER_DEVICE = 10` limit).
 */
import { common } from '@kit.AbilityKit';
import { promptAction } from '@kit.ArkUI';
import { MediaPickerHelper, PickedBinaryFile } from '../data/MediaPickerHelper';
import { QmartApi, QmartAppDetail, QmartMediaItem } from '../data/QmartApi';
import { I18n } from '../data/I18n';
import { errorText } from '../jobs/ErrorText';
import { QmartAppIcon } from './ExploreComponents';
import { QmartGlassButton } from './QmartGlassButton';

const MAX_SCREENSHOTS_PER_DEVICE = 10;

@Component
export struct AppMediaManagerPanel {
  @Prop app: QmartAppDetail;
  @Prop asStaff: boolean = false;
  @Prop allowIconAndHero: boolean = true;
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('qmartAccent') accentColor: string = '#0A59F7';
  @StorageProp('appLanguage') appLanguage: string = 'zh';

  onAppUpdated: (updated: QmartAppDetail) => void = () => {};

  @State selectedDevice: string = 'phone';
  @State busyAction: string = '';
  @State statusMessage: string = '';
  @State isError: boolean = false;
  private disposed: boolean = false;

  aboutToDisappear(): void {
    this.disposed = true;
  }

  private abilityContext(): common.UIAbilityContext {
    return this.getUIContext().getHostContext() as common.UIAbilityContext;
  }

  private screenshotsForDevice(dev: string): QmartMediaItem[] {
    if (!this.app || !this.app.screenshots) {
      return [];
    }
    const items: QmartMediaItem[] | undefined = this.app.screenshots[dev];
    return items ? items : [];
  }

  private async reloadAppDetail(appId: number = this.app.id): Promise<void> {
    const fresh = this.asStaff
      ? await QmartApi.getAdminAppDetail(appId)
      : await QmartApi.getDeveloperApp(appId);
    if (!this.disposed) {
      this.onAppUpdated(fresh);
    }
  }

  private setFeedback(msg: string, isErr: boolean): void {
    if (this.disposed) {
      return;
    }
    this.statusMessage = msg;
    this.isError = isErr;
    if (!isErr && msg.length > 0) {
      try {
        promptAction.showToast({ message: msg });
      } catch (_) {
        // ignore
      }
    }
  }

  private async pickSingleImage(fromGallery: boolean): Promise<PickedBinaryFile | undefined> {
    const files = fromGallery
      ? await MediaPickerHelper.pickImagesFromGallery(1)
      : await MediaPickerHelper.pickImagesFromFiles(this.abilityContext(), 1);
    return files.length > 0 ? files[0] : undefined;
  }

  private async handleReplaceIcon(fromGallery: boolean): Promise<void> {
    if (this.busyAction.length > 0) {
      return;
    }
    const targetAppId = this.app.id;
    this.busyAction = 'icon';
    this.statusMessage = '';
    try {
      const file = await this.pickSingleImage(fromGallery);
      if (this.disposed || !file) {
        return;
      }
      const updated = await QmartApi.uploadAppIcon(
        targetAppId,
        file.filename,
        file.mimeType,
        file.bytes,
        this.asStaff
      );
      if (this.disposed) {
        return;
      }
      this.onAppUpdated(updated);
      this.setFeedback(I18n.t('应用图标已更新'), false);
    } catch (err) {
      this.setFeedback(errorText(err), true);
    } finally {
      if (!this.disposed) {
        this.busyAction = '';
      }
    }
  }

  private async handleReplaceHero(fromGallery: boolean): Promise<void> {
    if (this.busyAction.length > 0) {
      return;
    }
    const targetAppId = this.app.id;
    this.busyAction = 'hero';
    this.statusMessage = '';
    try {
      const file = await this.pickSingleImage(fromGallery);
      if (this.disposed || !file) {
        return;
      }
      const updated = await QmartApi.uploadAppHeroCover(
        targetAppId,
        file.filename,
        file.mimeType,
        file.bytes,
        this.asStaff
      );
      if (this.disposed) {
        return;
      }
      this.onAppUpdated(updated);
      this.setFeedback(I18n.t('顶部背景图已更新'), false);
    } catch (err) {
      this.setFeedback(errorText(err), true);
    } finally {
      if (!this.disposed) {
        this.busyAction = '';
      }
    }
  }

  private async handleRegenerateHero(): Promise<void> {
    if (this.busyAction.length > 0) {
      return;
    }
    const targetAppId = this.app.id;
    this.statusMessage = '';
    this.busyAction = 'hero_regen';
    try {
      const updated = await QmartApi.regenerateAppHeroCover(targetAppId, this.asStaff);
      if (this.disposed) {
        return;
      }
      this.onAppUpdated(updated);
      this.setFeedback(I18n.t('已重新生成顶部背景图'), false);
    } catch (err) {
      this.setFeedback(errorText(err), true);
    } finally {
      if (!this.disposed) {
        this.busyAction = '';
      }
    }
  }

  private async handleUploadScreenshots(fromGallery: boolean): Promise<void> {
    if (this.busyAction.length > 0) {
      return;
    }
    const targetDevice = this.selectedDevice;
    const targetAppId = this.app.id;
    this.statusMessage = '';
    const existingCount = this.screenshotsForDevice(targetDevice).length;
    const remain = MAX_SCREENSHOTS_PER_DEVICE - existingCount;
    if (remain <= 0) {
      this.setFeedback(I18n.t('当前设备形态已达 10 张截图上限，请先删除旧截图再上传'), true);
      return;
    }
    this.busyAction = 'screenshot';
    try {
      const files = fromGallery
        ? await MediaPickerHelper.pickImagesFromGallery(Math.min(5, remain))
        : await MediaPickerHelper.pickImagesFromFiles(this.abilityContext(), Math.min(5, remain));
      if (this.disposed || files.length === 0) {
        return;
      }
      let okCount = 0;
      const errors: string[] = [];
      for (let i = 0; i < files.length; i++) {
        if (this.disposed) {
          return;
        }
        this.statusMessage = `${I18n.t('正在上传截图')} (${i + 1}/${files.length})…`;
        this.isError = false;
        try {
          await QmartApi.uploadAppScreenshot(
            targetAppId,
            targetDevice,
            files[i].filename,
            files[i].mimeType,
            files[i].bytes
          );
          okCount += 1;
        } catch (err) {
          errors.push(errorText(err));
        }
      }
      if (this.disposed) {
        return;
      }
      await this.reloadAppDetail(targetAppId);
      if (this.disposed) {
        return;
      }
      if (errors.length > 0 && okCount === 0) {
        this.setFeedback(errors[0], true);
      } else if (errors.length > 0) {
        this.setFeedback(`${I18n.t('已上传')} ${okCount} ${I18n.t('张')}，${errors.length} ${I18n.t('张失败')}：${errors[0]}`, true);
      } else {
        this.setFeedback(`${I18n.t('已成功上传')} ${okCount} ${I18n.t('张介绍截图')}`, false);
      }
    } catch (err) {
      this.setFeedback(errorText(err), true);
    } finally {
      if (!this.disposed) {
        this.busyAction = '';
      }
    }
  }

  private async handleDeleteMedia(mediaId: number): Promise<void> {
    if (this.busyAction.length > 0) {
      return;
    }
    const targetAppId = this.app.id;
    this.busyAction = `del_${mediaId}`;
    this.statusMessage = '';
    try {
      await QmartApi.deleteAppMedia(targetAppId, mediaId);
      if (this.disposed) {
        return;
      }
      await this.reloadAppDetail(targetAppId);
      this.setFeedback(I18n.t('已删除截图'), false);
    } catch (err) {
      this.setFeedback(errorText(err), true);
    } finally {
      if (!this.disposed) {
        this.busyAction = '';
      }
    }
  }

  @Builder
  private DeviceChip(code: string, label: string) {
    Row({ space: 4 }) {
      Text(label)
        .fontSize(12.5)
        .fontWeight(this.selectedDevice === code ? FontWeight.Bold : FontWeight.Medium)
        .fontColor(this.selectedDevice === code ? Color.White : (this.darkMode ? '#D1D5DB' : '#334155'))
      Text(`${this.screenshotsForDevice(code).length}/${MAX_SCREENSHOTS_PER_DEVICE}`)
        .fontSize(11)
        .fontColor(this.selectedDevice === code ? '#E0ECFF' : (this.darkMode ? '#8E8E93' : '#64748B'))
    }
    .padding({ left: 12, right: 12, top: 7, bottom: 7 })
    .borderRadius(14)
    .backgroundColor(this.selectedDevice === code ? this.accentColor : (this.darkMode ? '#26272C' : '#F2F4F7'))
    .onClick(() => {
      this.selectedDevice = code;
    })
  }

  build() {
    Column({ space: 14 }) {
      if (this.statusMessage.length > 0) {
        Text(this.statusMessage)
          .fontSize(12.5)
          .lineHeight(18)
          .fontColor(this.isError ? '#DC2626' : '#0F9D58')
          .padding(10)
          .width('100%')
          .backgroundColor(
            this.isError
              ? (this.darkMode ? '#3B1818' : '#FEF2F2')
              : (this.darkMode ? '#0F2E1E' : '#ECFDF5')
          )
          .borderRadius(12)
      }

      if (this.allowIconAndHero) {
        // 1. App Icon Replacement
        Column({ space: 10 }) {
          Text(I18n.t('应用图标 (Icon)'))
            .fontSize(14)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
            .width('100%')

          Row({ space: 12 }) {
            QmartAppIcon({
              iconUrl: this.app.icon_url ?? '',
              fallbackText: this.app.name,
              iconSize: 56,
              iconRadius: 14
            })
            Column({ space: 8 }) {
              Text(I18n.t('建议正方形 PNG/JPG/WebP，分辨率 ≥ 128×128，≤ 2 MB'))
                .fontSize(11.5)
                .fontColor(this.darkMode ? '#9CA3AF' : '#64748B')
                .width('100%')
              Row({ space: 8 }) {
                Row() {
                  QmartGlassButton({
                    label: this.busyAction === 'icon' ? I18n.t('上传中…') : I18n.t('相册换图标'),
                    filled: false,
                    fillWidth: true,
                    buttonHeight: 34,
                    fontSize: 12.5,
                    busy: this.busyAction === 'icon',
                    enabledState: this.busyAction.length === 0,
                    onTap: () => this.handleReplaceIcon(true)
                  })
                }.layoutWeight(1)

                Row() {
                  QmartGlassButton({
                    label: I18n.t('文件选图标'),
                    filled: false,
                    fillWidth: true,
                    buttonHeight: 34,
                    fontSize: 12.5,
                    enabledState: this.busyAction.length === 0,
                    onTap: () => this.handleReplaceIcon(false)
                  })
                }.layoutWeight(1)
              }
              .width('100%')
            }
            .layoutWeight(1)
            .alignItems(HorizontalAlign.Start)
          }
          .width('100%')
          .alignItems(VerticalAlign.Center)
        }
        .width('100%')
        .padding(14)
        .backgroundColor(this.darkMode ? '#24252A' : '#F8FAFC')
        .borderRadius(16)

        // 2. Hero Cover Replacement
        Column({ space: 10 }) {
          Row() {
            Text(I18n.t('顶部背景图 (Hero Cover)'))
              .fontSize(14)
              .fontWeight(FontWeight.Bold)
              .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
              .layoutWeight(1)
            Text(this.app.hero_cover_source === 'custom' ? I18n.t('自定义') : I18n.t('自动生成'))
              .fontSize(11)
              .fontColor(this.accentColor)
              .padding({ left: 8, right: 8, top: 2, bottom: 2 })
              .backgroundColor(this.darkMode ? '#172554' : '#EAF2FF')
              .borderRadius(8)
          }
          .width('100%')

          if ((this.app.hero_cover_url ?? '').length > 0) {
            Image(QmartApi.resolveUrl(this.app.hero_cover_url))
              .width('100%')
              .height(112)
              .borderRadius(12)
              .objectFit(ImageFit.Cover)
          }

          Row({ space: 8 }) {
            Row() {
              QmartGlassButton({
                label: this.busyAction === 'hero' ? I18n.t('上传中…') : I18n.t('相册换背景'),
                filled: false,
                fillWidth: true,
                buttonHeight: 34,
                fontSize: 12.5,
                busy: this.busyAction === 'hero',
                enabledState: this.busyAction.length === 0,
                onTap: () => this.handleReplaceHero(true)
              })
            }.layoutWeight(1)

            Row() {
              QmartGlassButton({
                label: I18n.t('文件选背景'),
                filled: false,
                fillWidth: true,
                buttonHeight: 34,
                fontSize: 12.5,
                enabledState: this.busyAction.length === 0,
                onTap: () => this.handleReplaceHero(false)
              })
            }.layoutWeight(1)
          }
          .width('100%')

          QmartGlassButton({
            label: this.busyAction === 'hero_regen' ? I18n.t('生成中…') : I18n.t('重新生成默认背景图'),
            filled: false,
            fillWidth: true,
            buttonHeight: 34,
            fontSize: 12.5,
            busy: this.busyAction === 'hero_regen',
            enabledState: this.busyAction.length === 0,
            onTap: () => this.handleRegenerateHero()
          })
        }
        .width('100%')
        .padding(14)
        .backgroundColor(this.darkMode ? '#24252A' : '#F8FAFC')
        .borderRadius(16)
      }

      // 3. Multi-Device App Screenshots
      Column({ space: 10 }) {
        Text(I18n.t('应用介绍截图（手机 / 平板 / PC）'))
          .fontSize(14)
          .fontWeight(FontWeight.Bold)
          .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
          .width('100%')

        Row({ space: 8 }) {
          this.DeviceChip('phone', I18n.t('手机'))
          this.DeviceChip('tablet', I18n.t('平板'))
          this.DeviceChip('pc_2in1', 'PC / 2in1')
        }
        .width('100%')

        Row({ space: 8 }) {
          Row() {
            QmartGlassButton({
              label: this.busyAction === 'screenshot' ? I18n.t('上传中…') : I18n.t('从相册添加截图'),
              symbol: $r('sys.symbol.plus'),
              filled: true,
              fillWidth: true,
              buttonHeight: 38,
              fontSize: 13,
              busy: this.busyAction === 'screenshot',
              enabledState: this.busyAction.length === 0,
              onTap: () => this.handleUploadScreenshots(true)
            })
          }.layoutWeight(1)

          Row() {
            QmartGlassButton({
              label: I18n.t('从文件选择'),
              filled: false,
              fillWidth: true,
              buttonHeight: 38,
              fontSize: 13,
              enabledState: this.busyAction.length === 0,
              onTap: () => this.handleUploadScreenshots(false)
            })
          }.layoutWeight(1)
        }
        .width('100%')

        if (this.screenshotsForDevice(this.selectedDevice).length === 0) {
          Text(I18n.t('当前设备形态暂无截图，点击上方按钮即可直接上传'))
            .fontSize(12)
            .fontColor(this.darkMode ? '#8E8E93' : '#64748B')
            .width('100%')
            .padding({ top: 6, bottom: 4 })
        } else {
          Scroll() {
            Row({ space: 10 }) {
              ForEach(
                this.screenshotsForDevice(this.selectedDevice),
                (item: QmartMediaItem) => {
                  Stack({ alignContent: Alignment.TopEnd }) {
                    Image(QmartApi.resolveUrl(item.url))
                      .width(this.selectedDevice === 'phone' ? 88 : 148)
                      .height(this.selectedDevice === 'phone' ? 156 : 96)
                      .borderRadius(12)
                      .objectFit(ImageFit.Cover)
                      .backgroundColor(this.darkMode ? '#1C1C1E' : '#E5E7EB')

                    Row() {
                      SymbolGlyph($r('sys.symbol.xmark'))
                        .fontSize(11)
                        .fontColor([Color.White])
                    }
                    .width(24)
                    .height(24)
                    .borderRadius(12)
                    .justifyContent(FlexAlign.Center)
                    .alignItems(VerticalAlign.Center)
                    .backgroundColor('#CCDC2626')
                    .margin({ top: 6, right: 6 })
                    .onClick(() => this.handleDeleteMedia(item.id))
                  }
                },
                (item: QmartMediaItem) => `media-${item.id}-${item.url}`
              )
            }
            .padding({ top: 4, bottom: 4 })
          }
          .scrollable(ScrollDirection.Horizontal)
          .scrollBar(BarState.Off)
          .width('100%')
        }
      }
      .width('100%')
      .padding(14)
      .backgroundColor(this.darkMode ? '#24252A' : '#F8FAFC')
      .borderRadius(16)
    }
    .width('100%')
  }
}
