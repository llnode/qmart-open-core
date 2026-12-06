import { QMART_DEFAULT_ACCENT } from '../data/QmartAppearance';

/**
 * Lightweight, zero-offscreen-FBO translucent capsule/circle button.
 * Previously wrapped every single button in a hidden `Tabs` host with live
 * `uiMaterial.ImmersiveMaterial` + `lightEffect` + `onAreaChange`, allocating
 * extra RenderService blur/refraction passes and keeping GPU active when idle.
 */
@Component
export struct QmartGlassButton {
  @StorageProp('darkMode') darkMode: boolean = false;
  @StorageProp('qmartAccent') accent: string = QMART_DEFAULT_ACCENT;

  @Prop filled: boolean = false;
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

  private effectiveAccent(): string {
    return this.customTint.length > 0 ? this.customTint : this.accent;
  }

  private isInteractive(): boolean {
    return this.enabledState && !this.busy;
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

  build() {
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
