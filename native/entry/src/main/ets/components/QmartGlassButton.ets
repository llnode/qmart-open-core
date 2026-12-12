import { uiMaterial } from '@kit.ArkUI';
import { deviceInfo } from '@kit.BasicServicesKit';
import { HdsTabs } from '@kit.UIDesignKit';
import { isQmartPc2in1Device } from './QmartPcSidebar';
import { MaterialPreferences } from '../data/MaterialPreferences';
import { QmartAppearance, QMART_DEFAULT_ACCENT, QMART_DEFAULT_MATERIAL_INDEX } from '../data/QmartAppearance';
import { StoreMaterial } from '../theme/StoreMaterial';

/**
 * Reusable frosted/translucent glass modifier for inline containers such as the expanded search pill.
 */
export class QmartLiquidGlassModifier implements AttributeModifier<CommonAttribute> {
  private readonly enabled: boolean;
  private readonly darkMode: boolean;
  private readonly materialMode: string;

  constructor(
    enabled: boolean,
    darkMode: boolean,
    materialMode: string,
    _materialIndex: number,
    _accent: string
  ) {
    this.enabled = enabled;
    this.darkMode = darkMode;
    this.materialMode = materialMode;
  }

  applyNormalAttribute(instance: CommonAttribute): void {
    if (!this.enabled) {
      return;
    }
    instance
      .backgroundBlurStyle(StoreMaterial.blurStyle(this.materialMode), {
        colorMode: this.darkMode ? ThemeColorMode.DARK : ThemeColorMode.LIGHT,
        adaptiveColor: AdaptiveColor.DEFAULT,
        scale: 1.0
      })
      .backgroundColor(StoreMaterial.fallbackFill(this.darkMode));
  }
}

class GlassButtonTabsFloatingModifier implements AttributeModifier<TabsAttribute> {
  private readonly widthVp: number;
  private readonly material: uiMaterial.ImmersiveMaterial | undefined;

  constructor(widthVp: number, material: uiMaterial.ImmersiveMaterial | undefined) {
    this.widthVp = widthVp;
    this.material = material;
  }

  applyNormalAttribute(instance: TabsAttribute): void {
    try {
      if (deviceInfo.sdkApiVersion >= 26 && this.material !== undefined && typeof deviceInfo.apiAvailable === 'function') {
        if (deviceInfo.apiAvailable('26.0.0')) {
          instance.barFloatingStyle({
            barWidth: {
              smallBarWidth: this.widthVp,
              mediumBarWidth: this.widthVp,
              largeBarWidth: this.widthVp
            },
            barSideMargin: 0,
            barBottomMargin: 0,
            maskHeight: 0,
            maskColor: Color.Transparent,
            systemMaterial: this.material
          });
        }
      }
    } catch (_) {
      // Graceful fallback on unsupported runtimes
    }
  }
}

/**
 * Capsule/circle button with true HarmonyOS 6 Liquid Glass (`liquidGlass: true`)
 * hosted via `Tabs.barFloatingStyle` (API 26+) / `HdsTabs.barFloatingStyle` (API 24-25),
 * with deferred click dispatch (avoiding synchronous ArkUI teardown crashes on Back)
 * and native `Button` host on PC / 2in1 devices.
 */
@Component
export struct QmartGlassButton {
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('qmartAccent') accent: string = QMART_DEFAULT_ACCENT;
  @StorageProp('materialMode') materialMode: string = 'adaptive';
  @StorageProp('qmartTabMaterial') tabMaterialIndex: number = QMART_DEFAULT_MATERIAL_INDEX;

  @Prop filled: boolean = false;
  @Prop liquidGlass: boolean = false;
  @Prop label: string = '';
  @Prop fixedWidth: number = 0;
  @Prop fillWidth: boolean = false;
  @Prop buttonHeight: number = 40;
  @Prop fontSize: number = 14;
  @Prop iconSize: number = 18;
  @Prop darkSurface: boolean = false;
  @Prop busy: boolean = false;
  @Prop enabledState: boolean = true;
  @Prop customTint: string = '';
  symbol: Resource | null = null;
  onTap: () => void = () => {};
  private disposed: boolean = false;

  aboutToDisappear(): void {
    this.disposed = true;
  }

  private dispatchTapDeferred(): void {
    if (!this.isInteractive()) {
      return;
    }
    setTimeout(() => {
      if (!this.disposed) {
        this.onTap();
      }
    }, 16);
  }

  private glassHostWidth(): number {
    return this.fixedWidth > 0 ? this.fixedWidth : this.buttonHeight;
  }

  private useLiquidGlassHost(): boolean {
    if (isQmartPc2in1Device()) {
      return false;
    }
    return this.liquidGlass && !this.filled && this.customTint.length === 0 && this.label.length === 0 && this.fixedWidth > 0;
  }

  private useApi26LiquidGlass(): boolean {
    return this.useLiquidGlassHost() && QmartAppearance.glassAvailable(this.materialMode);
  }

  private useHdsLiquidGlass(): boolean {
    return this.useLiquidGlassHost() && !QmartAppearance.glassAvailable(this.materialMode) &&
      this.materialMode !== 'off' && MaterialPreferences.supported();
  }

  private resolveGlassMaterial(): uiMaterial.ImmersiveMaterial | undefined {
    try {
      return QmartAppearance.createTabBarMaterial(this.tabMaterialIndex, this.accent, this.darkMode, this.materialMode);
    } catch (_) {
      return undefined;
    }
  }

  private effectiveAccent(): string {
    return this.customTint.length > 0 ? this.customTint : this.accent;
  }

  private isInteractive(): boolean {
    return this.enabledState && !this.busy;
  }

  private glassIconColor(): ResourceColor {
    return $r('sys.color.icon_primary');
  }

  private labelColor(): ResourceColor {
    if (this.filled) {
      if (!this.enabledState && !this.busy) {
        return this.darkMode ? '#8E8E93' : '#64748B';
      }
      return Color.White;
    }
    if (this.darkSurface) {
      return Color.White;
    }
    if (this.customTint.length > 0) {
      return this.customTint;
    }
    return this.darkMode ? '#F5F7FA' : '#18181B';
  }

  private buttonBg(): ResourceColor {
    if (this.filled) {
      if (!this.enabledState && !this.busy) {
        return this.darkMode ? '#2C2C2E' : '#CBD5E1';
      }
      return this.effectiveAccent();
    }
    if (this.darkSurface) {
      return '#730C1220';
    }
    if (!this.darkMode && this.customTint.length > 0) {
      return '#EBF2FF';
    }
    return this.darkMode ? '#D9262830' : '#EBFFFFFF';
  }

  private buttonBorderColor(): ResourceColor {
    if (this.filled) {
      return (!this.enabledState && !this.busy)
        ? (this.darkMode ? '#1FFFFFFF' : '#14000000')
        : '#33FFFFFF';
    }
    if (this.darkSurface) {
      return '#52FFFFFF';
    }
    if (!this.darkMode && this.customTint.length > 0) {
      return '#260A59F7';
    }
    return this.darkMode ? '#29FFFFFF' : '#1A000000';
  }

  @Builder
  private GlassIconFace() {
    Stack({ alignContent: Alignment.Center }) {
      if (this.busy) {
        LoadingProgress()
          .width(this.iconSize)
          .height(this.iconSize)
          .color(this.glassIconColor())
      } else if (this.symbol !== null) {
        SymbolGlyph(this.symbol)
          .fontSize(this.iconSize)
          .fontColor([this.glassIconColor()])
      }
    }
    .width('100%')
    .height('100%')
  }

  @Builder
  private GlassTabItem() {
    TabContent() {}
      .tabBar(this.GlassIconFace())
  }

  build() {
    if (this.useApi26LiquidGlass()) {
      Stack({ alignContent: Alignment.Center }) {
        Tabs({ barPosition: BarPosition.End }) {
          this.GlassTabItem()
        }
        .width('100%')
        .height('100%')
        .borderRadius(this.buttonHeight / 2)
        .clip(true)
        .scrollable(false)
        .animationMode(AnimationMode.NO_ANIMATION)
        .animationDuration(0)
        .barMode(BarMode.Fixed)
        .barHeight(this.buttonHeight)
        .barOverlap(true)
        .attributeModifier(new GlassButtonTabsFloatingModifier(this.glassHostWidth(), this.resolveGlassMaterial()))
        .backgroundColor(Color.Transparent)
        .barBackgroundColor(Color.Transparent)
        .onTabBarClick(() => {
          this.dispatchTapDeferred();
        })
      }
      .width(this.glassHostWidth())
      .height(this.buttonHeight)
      .borderRadius(this.buttonHeight / 2)
      .shadow({ radius: 10, color: this.darkMode ? '#52000000' : '#24344769', offsetX: 0, offsetY: 3 })
      .opacity((this.busy || this.enabledState) ? 1 : 0.5)
      .hitTestBehavior(this.isInteractive() ? HitTestMode.Default : HitTestMode.None)
    } else if (this.useHdsLiquidGlass()) {
      Stack({ alignContent: Alignment.Center }) {
        HdsTabs({ barPosition: BarPosition.End }) {
          this.GlassTabItem()
        }
        .width('100%')
        .height('100%')
        .borderRadius(this.buttonHeight / 2)
        .clip(true)
        .scrollable(false)
        .animationDuration(0)
        .barMode(BarMode.Fixed)
        .barHeight(this.buttonHeight)
        .barOverlap(true)
        .barFloatingStyle({
          gradientMask: { maskColor: Color.Transparent },
          barSideMargin: 0,
          barBottomMargin: 0,
          barWidth: {
            smallWidth: this.glassHostWidth(),
            mediumWidth: this.glassHostWidth(),
            largeWidth: this.glassHostWidth()
          },
          systemMaterialEffect: {
            materialType: MaterialPreferences.type(this.materialMode),
            materialLevel: MaterialPreferences.level(this.materialMode)
          }
        })
        .backgroundColor(Color.Transparent)
        .barBackgroundColor(Color.Transparent)
        .onTabBarClick(() => {
          this.dispatchTapDeferred();
        })
      }
      .width(this.glassHostWidth())
      .height(this.buttonHeight)
      .borderRadius(this.buttonHeight / 2)
      .shadow({ radius: 10, color: this.darkMode ? '#52000000' : '#24344769', offsetX: 0, offsetY: 3 })
      .opacity((this.busy || this.enabledState) ? 1 : 0.5)
      .hitTestBehavior(this.isInteractive() ? HitTestMode.Default : HitTestMode.None)
    } else {
      Button({ type: ButtonType.Capsule, stateEffect: this.isInteractive() }) {
        Row({ space: 6 }) {
          if (this.busy) {
            LoadingProgress().width(this.iconSize).height(this.iconSize).color(this.labelColor())
          } else if (this.symbol !== null) {
            SymbolGlyph(this.symbol).fontSize(this.iconSize).fontColor([this.labelColor()])
          }
          if (this.label.length > 0) {
            Text(this.label)
              .fontSize(this.fontSize)
              .fontWeight(FontWeight.Medium)
              .fontColor(this.labelColor())
              .maxLines(1)
              .textOverflow({ overflow: TextOverflow.Ellipsis })
          }
        }
        .justifyContent(FlexAlign.Center)
        .alignItems(VerticalAlign.Center)
      }
      .height(this.buttonHeight)
      .width(this.fixedWidth > 0 ? this.fixedWidth : (this.fillWidth ? '100%' : 'auto'))
      .constraintSize({ minWidth: this.buttonHeight })
      .padding(this.label.length > 0 ? { left: 16, right: 16 } : 0)
      .backgroundColor(this.buttonBg())
      .border({ width: 0.7, color: this.buttonBorderColor() })
      .shadow(
        this.filled
          ? { radius: 10, color: this.darkMode ? '#33000000' : '#220A59F7', offsetX: 0, offsetY: 3 }
          : { radius: 8, color: this.darkMode ? '#2E000000' : '#12000000', offsetX: 0, offsetY: 2 }
      )
      .opacity((this.filled || this.busy || this.enabledState) ? 1 : 0.5)
      .hitTestBehavior(this.isInteractive() ? HitTestMode.Default : HitTestMode.None)
      .onClick(() => {
        if (this.isInteractive()) {
          this.onTap();
        }
      })
    }
  }
}
