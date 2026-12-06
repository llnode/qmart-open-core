import { bundleManager } from '@kit.AbilityKit';
import { promptAction } from '@kit.ArkUI';
import { QMART_DEFAULT_ACCENT } from '../data/QmartAppearance';
import { QmartI18n } from '../data/QmartI18n';
import { I18n } from '../data/I18n';

export type QmartIconGroupId = 'pearl' | 'chrome' | 'ring';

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
  { id: 'pearl', titleKey: '珍珠玻璃' },
  { id: 'chrome', titleKey: '液态金属' },
  { id: 'ring', titleKey: '曜石流光' }
];

export const QMART_ICON_OPTIONS: QmartIconOption[] = [
  // Group 1: 珍珠液态玻璃 (01–08)
  { id: '',                    index: 1,  nameKey: '珍珠白',   badgeKey: '默认', group: 'pearl',  image: $r('app.media.app_icon_01') },
  { id: 'pearl_sunset_orange', index: 2,  nameKey: '落日暖橙', badgeKey: '单色', group: 'pearl',  image: $r('app.media.app_icon_02') },
  { id: 'pearl_champagne',     index: 3,  nameKey: '香槟钛金', badgeKey: '单色', group: 'pearl',  image: $r('app.media.app_icon_03') },
  { id: 'pearl_cyber_blue',    index: 4,  nameKey: '星辰蓝紫', badgeKey: '双色', group: 'pearl',  image: $r('app.media.app_icon_04') },
  { id: 'pearl_emerald_cyan',  index: 5,  nameKey: '翡翠青绿', badgeKey: '双色', group: 'pearl',  image: $r('app.media.app_icon_05') },
  { id: 'pearl_sakura_violet', index: 6,  nameKey: '樱花粉紫', badgeKey: '双色', group: 'pearl',  image: $r('app.media.app_icon_06') },
  { id: 'pearl_aurora',        index: 7,  nameKey: '极光三色', badgeKey: '三色', group: 'pearl',  image: $r('app.media.app_icon_07') },
  { id: 'pearl_sunset',        index: 8,  nameKey: '晚霞流光', badgeKey: '三色', group: 'pearl',  image: $r('app.media.app_icon_08') },

  // Group 2: 液态金属琉璃 (09–16)
  { id: 'chrome_mercury',      index: 9,  nameKey: '液态水银', badgeKey: '原色', group: 'chrome', image: $r('app.media.app_icon_09') },
  { id: 'chrome_gold',         index: 10, nameKey: '黑金流光', badgeKey: '单色', group: 'chrome', image: $r('app.media.app_icon_10') },
  { id: 'chrome_crimson',      index: 11, nameKey: '绯红宝石', badgeKey: '单色', group: 'chrome', image: $r('app.media.app_icon_11') },
  { id: 'chrome_cobalt',       index: 12, nameKey: '冰川蓝青', badgeKey: '双色', group: 'chrome', image: $r('app.media.app_icon_12') },
  { id: 'chrome_amber_rose',   index: 13, nameKey: '琥珀玫瑰', badgeKey: '双色', group: 'chrome', image: $r('app.media.app_icon_13') },
  { id: 'chrome_mint_teal',    index: 14, nameKey: '薄荷翠青', badgeKey: '双色', group: 'chrome', image: $r('app.media.app_icon_14') },
  { id: 'chrome_nebula',       index: 15, nameKey: '星云幻紫', badgeKey: '三色', group: 'chrome', image: $r('app.media.app_icon_15') },
  { id: 'chrome_prism',        index: 16, nameKey: '棱镜青金', badgeKey: '三色', group: 'chrome', image: $r('app.media.app_icon_16') },

  // Group 3: 曜石霓虹流光 (17–24)
  { id: 'ring_obsidian',       index: 17, nameKey: '曜石冰银', badgeKey: '原色', group: 'ring',   image: $r('app.media.app_icon_17') },
  { id: 'ring_amber',          index: 18, nameKey: '熔岩橙环', badgeKey: '单色', group: 'ring',   image: $r('app.media.app_icon_18') },
  { id: 'ring_sapphire',       index: 19, nameKey: '深海蓝环', badgeKey: '单色', group: 'ring',   image: $r('app.media.app_icon_19') },
  { id: 'ring_gold_bronze',    index: 20, nameKey: '鎏金古铜', badgeKey: '双色', group: 'ring',   image: $r('app.media.app_icon_20') },
  { id: 'ring_ice_violet',     index: 21, nameKey: '冰蓝紫环', badgeKey: '双色', group: 'ring',   image: $r('app.media.app_icon_21') },
  { id: 'ring_jade_blue',      index: 22, nameKey: '玉青深蓝', badgeKey: '双色', group: 'ring',   image: $r('app.media.app_icon_22') },
  { id: 'ring_aurora_tri',     index: 23, nameKey: '极光流影', badgeKey: '三色', group: 'ring',   image: $r('app.media.app_icon_23') },
  { id: 'ring_harmony_tri',    index: 24, nameKey: '鸿蒙幻彩', badgeKey: '三色', group: 'ring',   image: $r('app.media.app_icon_24') }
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
  @State private activeGroup: QmartIconGroupId = 'pearl';
  @State private busy: boolean = false;
  @State private statusTip: string = '';

  aboutToAppear(): void {
    this.syncCurrentIcon();
  }

  private async syncCurrentIcon(): Promise<void> {
    try {
      const list = await bundleManager.getAlternateIcons();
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
      this.selectedId = '';
      this.activeGroup = 'pearl';
      AppStorage.setOrCreate<string>('qmartSelectedIconId', '');
    }
  }

  private formatIndex(num: number): string {
    return num < 10 ? `0${num}` : String(num);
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
    if (this.busy || this.selectedId === option.id) {
      return;
    }
    this.busy = true;
    this.statusTip = '';
    const optLabel = I18n.t(option.nameKey);
    try {
      await bundleManager.setAlternateIcon(option.id);
      this.selectedId = option.id;
      this.activeGroup = option.group;
      AppStorage.setOrCreate<string>('qmartSelectedIconId', option.id);
      promptAction.showToast({ message: QmartI18n.tf('icon_switched', { 'name': optLabel }, this.locale) });
    } catch (err) {
      const msg = String(err);
      if (option.id === '' && msg.indexOf('17700309') >= 0) {
        this.selectedId = '';
        this.activeGroup = 'pearl';
        AppStorage.setOrCreate<string>('qmartSelectedIconId', '');
        promptAction.showToast({ message: QmartI18n.tf('icon_restored', { 'name': optLabel }, this.locale) });
      } else {
        this.statusTip = QmartI18n.tf('icon_switch_failed', { 'err': msg }, this.locale);
        promptAction.showToast({ message: QmartI18n.t('icon_unsupported', this.locale) });
      }
    } finally {
      this.busy = false;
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

      Text(I18n.t(opt.nameKey))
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

      Text(I18n.t(opt.badgeKey))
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
          Text(`#${this.formatIndex(this.currentOption().index)} · ${I18n.t(this.currentOption().nameKey)} · ${I18n.t('24 款可选')}`)
            .fontSize(12)
            .fontColor(this.darkMode ? '#8E8E93' : '#7A828E')
            .maxLines(1)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
        }
        .layoutWeight(1)
        .alignItems(HorizontalAlign.Start)
      }
      .width('100%')

      // 3-Group Material Segmented Switcher (SafeHouse 3 × 8 = 24 icons)
      Row({ space: 6 }) {
        ForEach(QMART_ICON_GROUPS, (grp: QmartIconGroupMeta) => {
          Text(I18n.t(grp.titleKey))
            .fontSize(12.5)
            .fontWeight(this.activeGroup === grp.id ? FontWeight.Bold : FontWeight.Medium)
            .fontColor(
              this.activeGroup === grp.id
                ? Color.White
                : (this.darkMode ? '#C7CBD4' : '#4B5563')
            )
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
        }, (grp: QmartIconGroupMeta) => `grp-${grp.id}`)
      }
      .width('100%')

      // 2 rows × 4 columns (8 icons per material group)
      Column({ space: 8 }) {
        ForEach(this.groupRows(), (rowItems: QmartIconOption[], rIdx: number) => {
          Row({ space: 6 }) {
            ForEach(rowItems, (opt: QmartIconOption) => {
              this.IconCell(opt)
            }, (opt: QmartIconOption) => `qmart-icon-${opt.id || 'default'}-${this.selectedId === opt.id ? 1 : 0}`)
          }
          .width('100%')
        }, (_rowItems: QmartIconOption[], rIdx: number) => `${this.activeGroup}-row-${rIdx}`)
      }
      .width('100%')

      if (this.statusTip.length > 0) {
        Text(this.statusTip)
          .fontSize(12)
          .fontColor('#D93025')
          .width('100%')
      }
    }
    .width('100%')
    .padding(this.embedded ? { left: 16, right: 16, top: 14, bottom: 14 } : 16)
    .backgroundColor(this.embedded ? Color.Transparent : (this.darkMode ? '#1C1C1E' : Color.White))
    .borderRadius(this.embedded ? 0 : 20)
  }
}
