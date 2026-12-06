/**
 * Lightweight, zero-offscreen-FBO top status-bar gradient veil for HarmonyOS NEXT.
 *
 * Previously combined full-viewport `.linearGradientBlur(24)` on Scroll containers WITH
 * `backgroundEffect(28)` + double `BlendApplyType.OFFSCREEN` (`DST_IN` + `SRC_OVER`),
 * causing multi-pass GPU stalls on every 120Hz scroll frame.
 *
 * A single smooth multi-stop atmospheric scrim preserves soft top legibility beneath
 * floating Liquid Glass chrome with zero offscreen FBO readbacks during scroll.
 */

export function qmartTopContentBlur(
  headerInset: number,
  viewportHeight: number,
  coverHeader: boolean = true,
  fadeBelowHeader: number = 14
): LinearGradientBlurOptions {
  const height = viewportHeight > 0 ? viewportHeight : 800;
  if (coverHeader) {
    const plateau = Math.min(0.6, Math.max(0.01, (headerInset + Math.min(0, fadeBelowHeader) - 6) / height));
    const end = Math.min(0.85, Math.max(plateau + 0.02, (headerInset + Math.max(8, fadeBelowHeader)) / height));
    return {
      direction: GradientDirection.Bottom,
      fractionStops: [
        [1, 0],
        [1, plateau],
        [0.58, (plateau + end) / 2],
        [0, end],
        [0, 1]
      ]
    };
  }
  const fadeEnd = Math.min(0.75, (headerInset + 14) / height);
  return {
    direction: GradientDirection.Bottom,
    fractionStops: [
      [1, 0],
      [1, fadeEnd * 0.57],
      [0.58, fadeEnd * 0.8],
      [0, fadeEnd],
      [0, 1]
    ]
  };
}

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
