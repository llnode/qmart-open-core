/**
 * Lightweight, zero-offscreen-FBO top status-bar gradient veil for HarmonyOS NEXT.
 *
 * A single smooth multi-stop atmospheric scrim preserves top legibility beneath
 * floating Liquid Glass chrome without offscreen FBO blur readbacks during scroll.
 */
@Component
export struct QmartStatusBarBlurOverlay {
  @Prop statusBarInset: number = 38;
  @Prop extraHeight: number = 46;
  @Prop darkSurface: boolean = false;
  @StorageProp('darkMode') darkMode: boolean = false;

  private gradientStops(): Array<[ResourceColor, number]> {
    if (this.darkSurface) {
      return [
        ['#99000000', 0.0],
        ['#66000000', 0.42],
        ['#26000000', 0.76],
        ['#00000000', 1.0]
      ];
    }
    if (this.darkMode) {
      return [
        ['#E6000000', 0.0],
        ['#B8000000', 0.48],
        ['#52000000', 0.78],
        ['#00000000', 1.0]
      ];
    }
    return [
      ['#E6F1F3F5', 0.0],
      ['#B8F1F3F5', 0.48],
      ['#52F1F3F5', 0.78],
      ['#00F1F3F5', 1.0]
    ];
  }

  build() {
    Column()
      .width('100%')
      .height(Math.max(56, this.statusBarInset + this.extraHeight))
      .linearGradient({
        angle: 180,
        colors: this.gradientStops()
      })
      .hitTestBehavior(HitTestMode.None)
      .accessibilityLevel('no-hide-descendants')
  }
}
