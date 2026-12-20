import { deviceInfo } from '@kit.BasicServicesKit';
import { UIContext } from '@kit.ArkUI';
import { QmartI18n } from '../data/QmartI18n';
import { QMART_DEFAULT_ACCENT } from '../data/QmartAppearance';
import { I18n } from '../data/I18n';

export const QMART_PC_SIDEBAR_WIDTH = 220;
export const QMART_PC_DECOR_HEIGHT = 56;
export const QMART_PC_DECOR_RIGHT_INSET = 152;

const FALLBACK_CATEGORIES: string[] = [
  '效率工具',
  '影音娱乐',
  '社交通讯',
  '阅读资讯',
  '开发调试',
  '系统增强',
  '生活服务',
  '游戏'
];

export function isQmartPc2in1Device(): boolean {
  const raw = (deviceInfo.deviceType || '').trim().toLowerCase();
  return raw === '2in1' || raw === 'pc';
}

export function useQmartPcSidebar(windowWidth: number): boolean {
  return isQmartPc2in1Device() && (windowWidth <= 0 || windowWidth >= 680);
}

/** Navigates back safely without ever closing the app if the router stack only has 1 page. */
export function safeQmartBack(uiContext: UIContext): void {
  try {
    const router = uiContext.getRouter();
    const stackLen = Number(router.getLength());
    if (Number.isFinite(stackLen) && stackLen > 1) {
      router.back();
      return;
    }
    router.replaceUrl({ url: 'pages/QmartHome' }).catch(() => {});
  } catch (_) {
    try {
      uiContext.getRouter().back();
    } catch (__) {
      // ignore
    }
  }
}

@Component
export struct QmartPcSidebar {
  @Prop isHomePage: boolean = false;
  @Prop activeTab: number = -1;
  @Prop activeCategory: string = '';
  @Prop activePage: string = '';
  @Prop externalSearchText: string = '';

  onSelectTab?: (index: number) => void;
  onSearchTextChange?: (val: string) => void;
  onSearchSubmit?: (query: string) => void;
  onSearchClear?: () => void;
  onSelectCategory?: (category: string) => void;

  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('statusBarInset') statusBarInset: number = 38;
  @StorageProp('qmartLocale') locale: string = 'zh-Hans';
  @StorageProp('qmartAccent') accentColor: string = QMART_DEFAULT_ACCENT;
  @StorageProp('qmartSelfUpdateAvailable') selfUpdateAvailable: boolean = false;
  @StorageProp('qmartCurrentTab') storedCurrentTab: number = 0;
  @StorageProp('qmartHideDeveloperTab') hideDeveloperTab: boolean = false;
  @StorageProp('qmartSidebarCategories') storedCategories: string[] = FALLBACK_CATEGORIES;
  @State localSearchText: string = '';

  private resolvedTab(): number {
    if (this.activePage === 'settings') {
      return 3;
    }
    if (this.activeCategory.length > 0) {
      return -1;
    }
    const raw = this.activeTab >= 0 ? this.activeTab : this.storedCurrentTab;
    return raw === 4 ? 3 : raw;
  }

  private currentSearchValue(): string {
    return this.isHomePage ? this.externalSearchText : this.localSearchText;
  }

  private categoryItems(): string[] {
    const src = (this.storedCategories && this.storedCategories.length > 0)
      ? this.storedCategories
      : FALLBACK_CATEGORIES;
    return src.filter((c: string) => c !== '精选');
  }

  private categorySymbol(cat: string, active: boolean): Resource {
    switch (cat) {
      case '效率工具':
        return active ? $r('sys.symbol.briefcase_fill') : $r('sys.symbol.briefcase');
      case '影音娱乐':
        return active ? $r('sys.symbol.play_circle_fill') : $r('sys.symbol.play_circle');
      case '社交通讯':
        return $r('sys.symbol.ellipsis_message');
      case '阅读资讯':
        return active ? $r('sys.symbol.book_pages_fill') : $r('sys.symbol.book_pages');
      case '开发调试':
        return $r('sys.symbol.code_square');
      case '系统增强':
        return active ? $r('sys.symbol.wrench_and_screwdriver_fill') : $r('sys.symbol.wrench_and_screwdriver');
      case '生活服务':
        return active ? $r('sys.symbol.house_fill') : $r('sys.symbol.house');
      case '游戏':
        return active ? $r('sys.symbol.gamecontroller_fill') : $r('sys.symbol.gamecontroller');
      default:
        return $r('sys.symbol.square_grid_2x2');
    }
  }

  private returnToHomeSafely(): void {
    try {
      const router = this.getUIContext().getRouter();
      const stackLen = Number(router.getLength());
      if (Number.isFinite(stackLen) && stackLen > 1) {
        router.back({ url: 'pages/QmartHome' });
        return;
      }
      router.replaceUrl({ url: 'pages/QmartHome' }).catch(() => {});
    } catch (_) {
      this.getUIContext().getRouter().replaceUrl({ url: 'pages/QmartHome' }).catch(() => {});
    }
  }

  private navigateToHomeTab(index: number): void {
    if (this.onSelectTab) {
      this.onSelectTab(index);
      return;
    }
    AppStorage.setOrCreate<number>('qmartCurrentTab', index);
    AppStorage.setOrCreate<number>('qmartSwitchTab', index);
    this.returnToHomeSafely();
  }

  private handleSearchSubmit(): void {
    const q = this.currentSearchValue().trim();
    if (this.onSearchSubmit) {
      this.onSearchSubmit(q);
      return;
    }
    if (q.length === 0) {
      return;
    }
    AppStorage.setOrCreate<string>('qmartPendingSearchQuery', q);
    AppStorage.setOrCreate<number>('qmartCurrentTab', 1);
    AppStorage.setOrCreate<number>('qmartSwitchTab', 1);
    this.returnToHomeSafely();
  }

  private handleSearchClear(): void {
    if (this.onSearchClear) {
      this.onSearchClear();
      return;
    }
    this.localSearchText = '';
  }

  private handleCategoryTap(cat: string): void {
    if (this.activePage === 'category' && this.activeCategory === cat) {
      return;
    }
    if (this.onSelectCategory) {
      this.onSelectCategory(cat);
      return;
    }
    const router = this.getUIContext().getRouter();
    if (this.activePage === 'category') {
      router.replaceUrl({
        url: 'pages/QmartCategory',
        params: { category: cat }
      }).catch(() => {});
    } else {
      router.pushUrl({
        url: 'pages/QmartCategory',
        params: { category: cat }
      }).catch(() => {});
    }
  }

  @Builder
  private NavItem(
    index: number,
    label: string,
    activeIcon: Resource,
    inactiveIcon: Resource,
    badgeCount: number = 0
  ) {
    Row({ space: 10 }) {
      SymbolGlyph(this.resolvedTab() === index ? activeIcon : inactiveIcon)
        .fontSize(18)
        .fontColor([
          this.resolvedTab() === index
            ? this.accentColor
            : (this.darkMode ? '#A1A8B5' : '#525866')
        ])
      Text(label)
        .fontSize(14)
        .fontWeight(this.resolvedTab() === index ? FontWeight.Bold : FontWeight.Medium)
        .fontColor(
          this.resolvedTab() === index
            ? (this.darkMode ? '#FFFFFF' : '#111827')
            : (this.darkMode ? '#D1D5DB' : '#374151')
        )
        .maxLines(1)
        .textOverflow({ overflow: TextOverflow.Ellipsis })
        .layoutWeight(1)
      if (badgeCount > 0) {
        Text(badgeCount > 99 ? '99+' : String(badgeCount))
          .fontSize(12)
          .fontWeight(FontWeight.Medium)
          .fontColor(this.resolvedTab() === index ? this.accentColor : (this.darkMode ? '#9CA3AF' : '#6B7280'))
      }
    }
    .width('100%')
    .height(40)
    .padding({ left: 12, right: 12 })
    .borderRadius(10)
    .backgroundColor(
      this.resolvedTab() === index
        ? (this.darkMode ? '#2B313C' : '#E5EAF2')
        : Color.Transparent
    )
    .onClick(() => this.navigateToHomeTab(index))
  }

  build() {
    Column({ space: 12 }) {
      // Top brand header
      Row({ space: 10 }) {
        Image($r('app.media.app_icon'))
          .width(26)
          .height(26)
          .borderRadius(7)
          .objectFit(ImageFit.Cover)
        Text('Qmart Open Core')
          .fontSize(14.5)
          .fontWeight(FontWeight.Bold)
          .fontColor(this.darkMode ? '#F5F7FA' : '#111827')
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
          .layoutWeight(1)
      }
      .width('100%')
      .padding({ left: 6, right: 6, top: 2, bottom: 2 })
      .onClick(() => this.navigateToHomeTab(0))

      // Embedded sidebar search bar
      Row({ space: 6 }) {
        SymbolGlyph($r('sys.symbol.magnifyingglass'))
          .fontSize(14)
          .fontColor([this.darkMode ? '#9CA3AF' : '#6B7280'])
        TextInput({
          text: this.currentSearchValue(),
          placeholder: QmartI18n.t('search_placeholder', this.locale)
        })
          .enterKeyType(EnterKeyType.Search)
          .layoutWeight(1)
          .height(34)
          .fontSize(13)
          .fontColor(this.darkMode ? '#F5F7FA' : '#18181B')
          .placeholderColor(this.darkMode ? '#8B93A1' : '#6B7280')
          .backgroundColor(Color.Transparent)
          .padding({ left: 0, right: 0 })
          .onChange((val: string) => {
            if (this.onSearchTextChange) {
              this.onSearchTextChange(val);
            } else {
              this.localSearchText = val;
            }
          })
          .onSubmit(() => {
            this.handleSearchSubmit();
          })

        if (this.currentSearchValue().length > 0) {
          SymbolGlyph($r('sys.symbol.xmark'))
            .fontSize(12)
            .fontColor([this.darkMode ? '#9CA3AF' : '#6B7280'])
            .padding(2)
            .onClick(() => this.handleSearchClear())
          Text(QmartI18n.t('search', this.locale))
            .fontSize(12)
            .fontWeight(FontWeight.Medium)
            .fontColor(this.accentColor)
            .padding({ left: 2, right: 2 })
            .onClick(() => this.handleSearchSubmit())
        }
      }
      .width('100%')
      .height(36)
      .padding({ left: 10, right: 10 })
      .borderRadius(10)
      .backgroundColor(this.darkMode ? '#2B2F37' : '#E6EAF0')
      .border({ width: 0.6, color: this.darkMode ? '#1FFFFFFF' : '#14000000' })

      // Primary navigation + category quick-jump
      Scroll() {
        Column({ space: 4 }) {
          this.NavItem(
            0,
            QmartI18n.t('tab_explore', this.locale),
            $r('sys.symbol.compass_circle_fill'),
            $r('sys.symbol.compass_circle'),
            0
          )
          this.NavItem(
            1,
            QmartI18n.t('tab_apps', this.locale),
            $r('sys.symbol.bag_fill'),
            $r('sys.symbol.bag'),
            0
          )
          if (!this.hideDeveloperTab) {
            this.NavItem(
              2,
              QmartI18n.t('tab_upload', this.locale),
              $r('sys.symbol.square_stack_3d_fill'),
              $r('sys.symbol.square_stack_3d'),
              0
            )
          }
          this.NavItem(
            3,
            QmartI18n.t('tab_me', this.locale),
            $r('sys.symbol.person_fill'),
            $r('sys.symbol.person'),
            this.selfUpdateAvailable ? 1 : 0
          )

          if (this.categoryItems().length > 0) {
            Divider()
              .color(this.darkMode ? '#1AFFFFFF' : '#14000000')
              .margin({ top: 10, bottom: 8, left: 6, right: 6 })

            Text(I18n.t('分类'))
              .fontSize(11.5)
              .fontWeight(FontWeight.Medium)
              .fontColor(this.darkMode ? '#8B93A1' : '#6B7280')
              .width('100%')
              .padding({ left: 12, right: 12, bottom: 4 })

            ForEach(this.categoryItems(), (cat: string) => {
              Row({ space: 10 }) {
                SymbolGlyph(this.categorySymbol(cat, this.activeCategory === cat))
                  .fontSize(16)
                  .fontColor([
                    this.activeCategory === cat
                      ? this.accentColor
                      : (this.darkMode ? '#8B93A1' : '#6B7280')
                  ])
                Text(QmartI18n.tCategory(cat, this.locale))
                  .fontSize(13.5)
                  .fontWeight(this.activeCategory === cat ? FontWeight.Bold : FontWeight.Normal)
                  .fontColor(
                    this.activeCategory === cat
                      ? (this.darkMode ? '#FFFFFF' : '#111827')
                      : (this.darkMode ? '#D1D5DB' : '#374151')
                  )
                  .maxLines(1)
                  .textOverflow({ overflow: TextOverflow.Ellipsis })
                  .layoutWeight(1)
              }
              .width('100%')
              .height(36)
              .padding({ left: 12, right: 12 })
              .borderRadius(9)
              .backgroundColor(
                this.activeCategory === cat
                  ? (this.darkMode ? '#2B313C' : '#E5EAF2')
                  : Color.Transparent
              )
              .onClick(() => this.handleCategoryTap(cat))
            }, (cat: string) => `pc-sidebar-cat-${cat}-${this.activeCategory}-${this.locale}`)
          }
        }
        .width('100%')
      }
      .layoutWeight(1)
      .width('100%')
      .scrollBar(BarState.Off)
      .align(Alignment.TopStart)
    }
    .width(QMART_PC_SIDEBAR_WIDTH)
    .height('100%')
    .padding({
      top: isQmartPc2in1Device() ? 15 : (Math.max(this.statusBarInset, 12) + 10),
      left: 12,
      right: 12,
      bottom: 14
    })
    .backgroundColor(this.darkMode ? '#1D2026' : '#F3F5F8')
    .border({
      width: { right: 0.7 },
      color: this.darkMode ? '#1AFFFFFF' : '#14000000'
    })
  }
}

@Component
export struct QmartPcShell {
  @Prop activePage: string = '';
  @Prop activeCategory: string = '';
  @BuilderParam content: () => void = this.emptyContent;
  @StorageProp('windowWidth') windowWidth: number = 412;

  @Builder
  private emptyContent() {}

  build() {
    if (useQmartPcSidebar(this.windowWidth)) {
      Row() {
        QmartPcSidebar({
          isHomePage: false,
          activePage: this.activePage,
          activeCategory: this.activeCategory
        })
        Column() {
          this.content()
        }
        .layoutWeight(1)
        .height('100%')
        .clip(true)
      }
      .width('100%')
      .height('100%')
    } else {
      this.content()
    }
  }
}
