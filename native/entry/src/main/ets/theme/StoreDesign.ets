/**
 * Shared layout metrics for Qmart Open Core sheets, dialogs, and Settings pages.
 * Keeps readable line lengths comfortable across phones, foldables, tablets,
 * HarmonyOS PCs (2in1), and projected car / external displays.
 */
export class StoreLayout {
  static readonly contentWidth: number = 720;
  static readonly sheetWidth: number = 520;
  static readonly dialogRadius: number = 24;

  static inset(width: number): number {
    return width > 0 && width < 360 ? 16 : 24;
  }

  /** `contentWidth` is the readable area; frames include the same horizontal inset on both sides. */
  static frameMaxWidth(windowWidth: number = 0): number {
    return StoreLayout.contentWidth + StoreLayout.inset(windowWidth) * 2;
  }

  static sheetMaxHeight(height: number, top: number = 0, bottom: number = 0): number {
    if (!Number.isFinite(height) || height <= 0) {
      return 640;
    }
    const topInset = Number.isFinite(top) ? Math.max(0, top) : 0;
    const bottomInset = Number.isFinite(bottom) ? Math.max(0, bottom) : 0;
    return Math.max(0, Math.min(height * 0.84, height - topInset - bottomInset - 32));
  }
}
