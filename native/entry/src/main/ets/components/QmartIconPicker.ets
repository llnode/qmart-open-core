/**
 * Qmart Open Core — Dynamic Launcher App Icon Picker.
 *
 * Displays 32 curated Liquid Glass icon styles across four iconic brand shapes
 * (Glass Bag, Storefront, App Grid, Vitrine × 8 luminous finishes) and switches
 * the launcher icon via HarmonyOS `bundleManager.getAlternateIcons()` /
 * `setAlternateIcon()`. Strictly gated behind `deviceInfo.sdkApiVersion >= 26` +
 * runtime function checks so API 24/25 runtimes display a clean localized
 * unsupported notice instead of throwing.
 */
import { bundleManager } from '@kit.AbilityKit';
import { promptAction } from '@kit.ArkUI';
import { BusinessError, deviceInfo } from '@kit.BasicServicesKit';
import { QMART_DEFAULT_ACCENT } from '../data/QmartAppearance';
import { QmartI18n } from '../data/QmartI18n';
import { I18n } from '../data/I18n';
import { errorText } from '../jobs/ErrorText';

export type QmartIconGroupId = 'bag' | 'storefront' | 'appgrid' | 'vitrine';

export interface QmartIconGroupMeta {
  id: QmartIconGroupId;
  titleKey: string;
}

export interface QmartIconOption {
  id: string;
  index: number;
  nameKey: string;
  badgeKey: string;
  group: QmartIconGroupId;
  image: Resource;
}

export const QMART_ICON_GROUPS: QmartIconGroupMeta[] = [
  { id: 'bag', titleKey: '购物袋' },
  { id: 'storefront', titleKey: '商店展亭' },
  { id: 'appgrid', titleKey: '应用矩阵' },
  { id: 'vitrine', titleKey: '橱窗立方' }
];

export const QMART_ICON_OPTIONS: QmartIconOption[] = [
  // Group 1: 液态玻璃购物袋 (A_bag, 01–08)
  { id: '',                     index: 1,  nameKey: '黑曜珍珠', badgeKey: '默认', group: 'bag',        image: $r('app.media.app_icon_01') },
  { id: 'bag_sapphire',         index: 2,  nameKey: '鸿蒙钴蓝', badgeKey: '单色', group: 'bag',        image: $r('app.media.app_icon_02') },
  { id: 'bag_champagne',        index: 3,  nameKey: '香槟鎏金', badgeKey: '单色', group: 'bag',        image: $r('app.media.app_icon_03') },
  { id: 'bag_emerald',          index: 4,  nameKey: '翠玉碧琉', badgeKey: '双色', group: 'bag',        image: $r('app.media.app_icon_04') },
  { id: 'bag_sakura',           index: 5,  nameKey: '绯樱紫晶', badgeKey: '双色', group: 'bag',        image: $r('app.media.app_icon_05') },
  { id: 'bag_sunset',           index: 6,  nameKey: '落日琥珀', badgeKey: '双色', group: 'bag',        image: $r('app.media.app_icon_06') },
  { id: 'bag_aurora',           index: 7,  nameKey: '极光三色', badgeKey: '三色', group: 'bag',        image: $r('app.media.app_icon_07') },
  { id: 'bag_opal',             index: 8,  nameKey: '幻彩蛋白', badgeKey: '三色', group: 'bag',        image: $r('app.media.app_icon_08') },

  // Group 2: 液态玻璃商店展亭 (B_storefront, 09–16)
  { id: 'storefront_obsidian',  index: 9,  nameKey: '黑曜珍珠', badgeKey: '原色', group: 'storefront', image: $r('app.media.app_icon_09') },
  { id: 'storefront_sapphire',  index: 10, nameKey: '鸿蒙钴蓝', badgeKey: '单色', group: 'storefront', image: $r('app.media.app_icon_10') },
  { id: 'storefront_champagne', index: 11, nameKey: '香槟鎏金', badgeKey: '单色', group: 'storefront', image: $r('app.media.app_icon_11') },
  { id: 'storefront_emerald',   index: 12, nameKey: '翠玉碧琉', badgeKey: '双色', group: 'storefront', image: $r('app.media.app_icon_12') },
  { id: 'storefront_sakura',    index: 13, nameKey: '绯樱紫晶', badgeKey: '双色', group: 'storefront', image: $r('app.media.app_icon_13') },
  { id: 'storefront_sunset',    index: 14, nameKey: '落日琥珀', badgeKey: '双色', group: 'storefront', image: $r('app.media.app_icon_14') },
  { id: 'storefront_aurora',    index: 15, nameKey: '极光三色', badgeKey: '三色', group: 'storefront', image: $r('app.media.app_icon_15') },
  { id: 'storefront_opal',      index: 16, nameKey: '幻彩蛋白', badgeKey: '三色', group: 'storefront', image: $r('app.media.app_icon_16') },

  // Group 3: 液态玻璃应用矩阵 (C_appgrid, 17–24)
  { id: 'appgrid_obsidian',     index: 17, nameKey: '黑曜珍珠', badgeKey: '原色', group: 'appgrid',    image: $r('app.media.app_icon_17') },
  { id: 'appgrid_sapphire',     index: 18, nameKey: '鸿蒙钴蓝', badgeKey: '单色', group: 'appgrid',    image: $r('app.media.app_icon_18') },
  { id: 'appgrid_champagne',    index: 19, nameKey: '香槟鎏金', badgeKey: '单色', group: 'appgrid',    image: $r('app.media.app_icon_19') },
  { id: 'appgrid_emerald',      index: 20, nameKey: '翠玉碧琉', badgeKey: '双色', group: 'appgrid',    image: $r('app.media.app_icon_20') },
  { id: 'appgrid_sakura',       index: 21, nameKey: '绯樱紫晶', badgeKey: '双色', group: 'appgrid',    image: $r('app.media.app_icon_21') },
  { id: 'appgrid_sunset',       index: 22, nameKey: '落日琥珀', badgeKey: '双色', group: 'appgrid',    image: $r('app.media.app_icon_22') },
  { id: 'appgrid_aurora',       index: 23, nameKey: '极光三色', badgeKey: '三色', group: 'appgrid',    image: $r('app.media.app_icon_23') },
  { id: 'appgrid_opal',         index: 24, nameKey: '幻彩蛋白', badgeKey: '三色', group: 'appgrid',    image: $r('app.media.app_icon_24') },

  // Group 4: 液态玻璃橱窗立方 (D_vitrine, 25–32)
  { id: 'vitrine_obsidian',     index: 25, nameKey: '黑曜珍珠', badgeKey: '原色', group: 'vitrine',    image: $r('app.media.app_icon_25') },
  { id: 'vitrine_sapphire',     index: 26, nameKey: '鸿蒙钴蓝', badgeKey: '单色', group: 'vitrine',    image: $r('app.media.app_icon_26') },
  { id: 'vitrine_champagne',    index: 27, nameKey: '香槟鎏金', badgeKey: '单色', group: 'vitrine',    image: $r('app.media.app_icon_27') },
  { id: 'vitrine_emerald',      index: 28, nameKey: '翠玉碧琉', badgeKey: '双色', group: 'vitrine',    image: $r('app.media.app_icon_28') },
  { id: 'vitrine_sakura',       index: 29, nameKey: '绯樱紫晶', badgeKey: '双色', group: 'vitrine',    image: $r('app.media.app_icon_29') },
  { id: 'vitrine_sunset',       index: 30, nameKey: '落日琥珀', badgeKey: '双色', group: 'vitrine',    image: $r('app.media.app_icon_30') },
  { id: 'vitrine_aurora',       index: 31, nameKey: '极光三色', badgeKey: '三色', group: 'vitrine',    image: $r('app.media.app_icon_31') },
  { id: 'vitrine_opal',         index: 32, nameKey: '幻彩蛋白', badgeKey: '三色', group: 'vitrine',    image: $r('app.media.app_icon_32') }
];

export function findQmartIconById(iconId: string): QmartIconOption {
  for (let i = 0; i < QMART_ICON_OPTIONS.length; i++) {
    if (QMART_ICON_OPTIONS[i].id === iconId) {
      return QMART_ICON_OPTIONS[i];
    }
  }
  return QMART_ICON_OPTIONS[0];
}

function getIconsForGroup(groupId: QmartIconGroupId): QmartIconOption[] {
  const result: QmartIconOption[] = [];
  for (let i = 0; i < QMART_ICON_OPTIONS.length; i++) {
    if (QMART_ICON_OPTIONS[i].group === groupId) {
      result.push(QMART_ICON_OPTIONS[i]);
    }
  }
  return result;
}

@Component
export struct QmartIconPicker {
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  @StorageProp('qmartAccent') accentColor: string = QMART_DEFAULT_ACCENT;
  @Prop embedded: boolean = false;
  @State private selectedId: string = '';
  @State private activeGroup: QmartIconGroupId = 'bag';
  @State private busy: boolean = false;
  @State private dynamicIconSupported: boolean = true;
  @State private statusTip: string = '';
  private disposed: boolean = false;

  aboutToAppear(): void {
    this.disposed = false;
    this.dynamicIconSupported = this.supportsDynamicIcons();
    if (!this.dynamicIconSupported) {
      this.selectedId = '';
      this.activeGroup = 'bag';
      this.statusTip = QmartI18n.t('icon_unsupported', this.locale);
      AppStorage.setOrCreate<string>('qmartSelectedIconId', '');
      return;
    }
    this.syncCurrentIcon();
  }

  aboutToDisappear(): void {
    this.disposed = true;
  }

  private supportsDynamicIcons(): boolean {
    try {
      return deviceInfo.sdkApiVersion >= 26 &&
        typeof bundleManager.getAlternateIcons === 'function' &&
        typeof bundleManager.setAlternateIcon === 'function';
    } catch (_) {
      return false;
    }
  }

  private async syncCurrentIcon(): Promise<void> {
    if (!this.supportsDynamicIcons()) {
      this.dynamicIconSupported = false;
      this.selectedId = '';
      this.activeGroup = 'bag';
      this.statusTip = QmartI18n.t('icon_unsupported', this.locale);
      AppStorage.setOrCreate<string>('qmartSelectedIconId', '');
      return;
    }
    try {
      const list = await bundleManager.getAlternateIcons();
      if (this.disposed) {
        return;
      }
      let activeId: string = '';
      for (let i = 0; i < list.length; i++) {
        if (list[i].enabled) {
          activeId = list[i].iconName;
          break;
        }
      }
      const matched = findQmartIconById(activeId);
      this.selectedId = matched.id;
      this.activeGroup = matched.group;
      AppStorage.setOrCreate<string>('qmartSelectedIconId', matched.id);
    } catch (_err) {
      if (this.disposed) {
        return;
      }
      this.selectedId = '';
      this.activeGroup = 'bag';
      AppStorage.setOrCreate<string>('qmartSelectedIconId', '');
    }
  }

  private formatIndex(num: number): string {
    return num < 10 ? `0${num}` : String(num);
  }

  private tIcon(zh: string): string {
    return I18n.tForLocale(zh, this.locale);
  }

  private currentOption(): QmartIconOption {
    return findQmartIconById(this.selectedId);
  }

  private groupRows(): QmartIconOption[][] {
    const items = getIconsForGroup(this.activeGroup);
    const rows: QmartIconOption[][] = [];
    for (let i = 0; i < items.length; i += 4) {
      rows.push(items.slice(i, i + 4));
    }
    return rows;
  }

  private async applyIcon(option: QmartIconOption): Promise<void> {
    if (!this.supportsDynamicIcons()) {
      this.dynamicIconSupported = false;
      this.statusTip = QmartI18n.t('icon_unsupported', this.locale);
      promptAction.showToast({ message: QmartI18n.t('icon_unsupported', this.locale) });
      return;
    }
    if (this.busy || this.selectedId === option.id) {
      return;
    }
    this.busy = true;
    this.statusTip = '';
    const optLabel = this.tIcon(option.nameKey);
    try {
      await bundleManager.setAlternateIcon(option.id);
      if (this.disposed) {
        return;
      }
      this.selectedId = option.id;
      this.activeGroup = option.group;
      AppStorage.setOrCreate<string>('qmartSelectedIconId', option.id);
      promptAction.showToast({ message: QmartI18n.tf('icon_switched', { 'name': optLabel }, this.locale) });
    } catch (err) {
      if (this.disposed) {
        return;
      }
      const code = (err as BusinessError)?.code;
      if (option.id === '' && code === 17700309) {
        this.selectedId = '';
        this.activeGroup = 'bag';
        AppStorage.setOrCreate<string>('qmartSelectedIconId', '');
        promptAction.showToast({ message: QmartI18n.tf('icon_restored', { 'name': optLabel }, this.locale) });
      } else {
        this.statusTip = QmartI18n.tf('icon_switch_failed', { 'err': errorText(err) }, this.locale);
        promptAction.showToast({ message: QmartI18n.t('icon_unsupported', this.locale) });
      }
    } finally {
      if (!this.disposed) {
        this.busy = false;
      }
    }
  }

  @Builder
  private IconCell(opt: QmartIconOption) {
    Column({ space: 6 }) {
      Stack({ alignContent: Alignment.BottomEnd }) {
        Image(opt.image)
          .width(58)
          .height(58)
          .borderRadius(15)
          .clip(true)
          .objectFit(ImageFit.Cover)
          .interpolation(ImageInterpolation.High)
          .border({
            width: this.selectedId === opt.id ? 2.5 : 0.7,
            color: this.selectedId === opt.id
              ? this.accentColor
              : (this.darkMode ? '#33363E' : '#DCE0E8')
          })
          .shadow({ radius: 8, color: this.darkMode ? '#40000000' : '#18000000', offsetX: 0, offsetY: 2 })

        if (this.selectedId === opt.id) {
          Row() {
            SymbolGlyph($r('sys.symbol.checkmark'))
              .fontSize(10)
              .fontColor([Color.White])
          }
          .width(18)
          .height(18)
          .borderRadius(9)
          .backgroundColor(this.accentColor)
          .justifyContent(FlexAlign.Center)
          .alignItems(VerticalAlign.Center)
          .margin({ right: -3, bottom: -3 })
        }
      }
      .width(58)
      .height(58)

      Text(this.tIcon(opt.nameKey))
        .fontSize(11.5)
        .fontWeight(this.selectedId === opt.id ? FontWeight.Bold : FontWeight.Medium)
        .fontColor(
          this.selectedId === opt.id
            ? this.accentColor
            : (this.darkMode ? '#E5E7EB' : '#1F2937')
        )
        .maxLines(1)
        .textOverflow({ overflow: TextOverflow.Ellipsis })
        .textAlign(TextAlign.Center)

      Text(this.tIcon(opt.badgeKey))
        .fontSize(10)
        .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
        .maxLines(1)
    }
    .layoutWeight(1)
    .padding({ top: 7, bottom: 7, left: 2, right: 2 })
    .backgroundColor(
      this.selectedId === opt.id
        ? (this.darkMode ? '#16233E' : '#EEF4FF')
        : Color.Transparent
    )
    .borderRadius(14)
    .alignItems(HorizontalAlign.Center)
    .enabled(!this.busy)
    .onClick(() => this.applyIcon(opt))
  }

  build() {
    Column({ space: 12 }) {
      // Top header with live preview of the currently active icon
      Row({ space: 12 }) {
        Image(this.currentOption().image)
          .width(46)
          .height(46)
          .borderRadius(12)
          .clip(true)
          .objectFit(ImageFit.Cover)
          .interpolation(ImageInterpolation.High)
          .border({ width: 0.7, color: this.darkMode ? '#33363E' : '#DCE0E8' })

        Column({ space: 2 }) {
          Text(QmartI18n.t('app_icon', this.locale))
            .fontSize(15.5)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
          Text(`#${this.formatIndex(this.currentOption().index)} · ${this.tIcon(this.currentOption().nameKey)} · ${this.tIcon('32 款可选')}`)
            .fontSize(12)
            .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
            .maxLines(1)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
        }
        .layoutWeight(1)
        .alignItems(HorizontalAlign.Start)
      }
      .width('100%')

      // 4-Group Liquid Glass Shape Segmented Switcher (4 × 8 = 32 icons)
      Row({ space: 6 }) {
        ForEach(QMART_ICON_GROUPS, (grp: QmartIconGroupMeta) => {
          Text(this.tIcon(grp.titleKey))
            .fontSize(12)
            .fontWeight(this.activeGroup === grp.id ? FontWeight.Bold : FontWeight.Medium)
            .fontColor(
              this.activeGroup === grp.id
                ? Color.White
                : (this.darkMode ? '#C7CBD4' : '#4B5563')
            )
            .maxLines(1)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
            .padding({ left: 4, right: 4 })
            .textAlign(TextAlign.Center)
            .layoutWeight(1)
            .height(32)
            .backgroundColor(
              this.activeGroup === grp.id
                ? this.accentColor
                : (this.darkMode ? '#26272C' : '#F1F3F7')
            )
            .borderRadius(16)
            .onClick(() => {
              this.activeGroup = grp.id;
            })
        }, (grp: QmartIconGroupMeta) => `grp-${grp.id}-${this.activeGroup === grp.id ? 1 : 0}-${this.locale}-${this.darkMode ? 1 : 0}-${this.accentColor}`)
      }
      .width('100%')

      // 2 rows × 4 columns (8 icons per material group)
      Column({ space: 8 }) {
        ForEach(this.groupRows(), (rowItems: QmartIconOption[], rIdx: number) => {
          Row({ space: 6 }) {
            ForEach(rowItems, (opt: QmartIconOption) => {
              this.IconCell(opt)
            }, (opt: QmartIconOption) => `qmart-icon-${opt.id || 'default'}-${this.selectedId === opt.id ? 1 : 0}-${this.locale}-${this.darkMode ? 1 : 0}-${this.accentColor}`)
          }
          .width('100%')
        }, (_rowItems: QmartIconOption[], rIdx: number) => `${this.activeGroup}-row-${rIdx}-${this.locale}-${this.darkMode ? 1 : 0}-${this.accentColor}`)
      }
      .width('100%')

      if (!this.dynamicIconSupported || this.statusTip.length > 0) {
        Text(this.dynamicIconSupported ? this.statusTip : QmartI18n.t('icon_unsupported', this.locale))
          .fontSize(12)
          .fontColor(this.dynamicIconSupported ? '#D93025' : (this.darkMode ? '#8E8E93' : '#7A828E'))
          .width('100%')
      }
    }
    .width('100%')
    .padding(this.embedded ? { left: 16, right: 16, top: 14, bottom: 14 } : 16)
    .backgroundColor(this.embedded ? Color.Transparent : (this.darkMode ? '#1C1C1E' : Color.White))
    .borderRadius(this.embedded ? 0 : 20)
  }
}
