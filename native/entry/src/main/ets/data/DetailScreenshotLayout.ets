export interface DetailScreenshotBox {
  width: number;
  height: number;
}

const MIN_ASPECT_RATIO: number = 0.35;
const MAX_ASPECT_RATIO: number = 2.6;
const PORTRAIT_TARGET_HEIGHT: number = 368;
const LANDSCAPE_TARGET_HEIGHT: number = 212;
const MIN_PORTRAIT_WIDTH: number = 132;
const MAX_PORTRAIT_HEIGHT: number = 400;
const MIN_LANDSCAPE_HEIGHT: number = 132;

export function resolveDefaultDeviceAspect(deviceTab: string): number {
  if (deviceTab === 'tablet') {
    return 1.5;
  }
  if (deviceTab === 'pc_2in1') {
    return 16 / 9;
  }
  return 9 / 19.5;
}

export function clampScreenshotAspectRatio(rawRatio: number, fallbackRatio: number): number {
  if (!Number.isFinite(rawRatio) || rawRatio <= 0) {
    return fallbackRatio;
  }
  return Math.max(MIN_ASPECT_RATIO, Math.min(MAX_ASPECT_RATIO, rawRatio));
}

export function hasKnownScreenshotAspect(
  declaredWidth: number,
  declaredHeight: number,
  loadedRatio: number
): boolean {
  return (loadedRatio > 0 && Number.isFinite(loadedRatio)) || (declaredWidth > 0 && declaredHeight > 0);
}

export function resolveDetailScreenshotAspect(
  declaredWidth: number,
  declaredHeight: number,
  loadedRatio: number,
  deviceTab: string
): number {
  const fallback = resolveDefaultDeviceAspect(deviceTab);
  if (loadedRatio > 0 && Number.isFinite(loadedRatio)) {
    return clampScreenshotAspectRatio(loadedRatio, fallback);
  }
  if (declaredWidth > 0 && declaredHeight > 0) {
    return clampScreenshotAspectRatio(declaredWidth / declaredHeight, fallback);
  }
  return fallback;
}

export function resolveDetailScreenshotBox(
  declaredWidth: number,
  declaredHeight: number,
  loadedRatio: number,
  deviceTab: string,
  viewportWidth: number
): DetailScreenshotBox {
  const ratio = resolveDetailScreenshotAspect(declaredWidth, declaredHeight, loadedRatio, deviceTab);
  const safeViewport = viewportWidth > 0 ? viewportWidth : 412;
  const maxCardWidth = Math.max(220, Math.min(360, Math.floor(safeViewport - 48)));
  const isLandscape = ratio > 1.05 || ((deviceTab === 'tablet' || deviceTab === 'pc_2in1') && ratio >= 0.95);

  if (isLandscape) {
    let height: number = LANDSCAPE_TARGET_HEIGHT;
    let width: number = Math.round(height * ratio);
    if (width > maxCardWidth) {
      width = maxCardWidth;
      height = Math.max(MIN_LANDSCAPE_HEIGHT, Math.round(width / ratio));
    }
    return { width: width, height: height };
  }

  let height: number = PORTRAIT_TARGET_HEIGHT;
  let width: number = Math.round(height * ratio);
  if (width > maxCardWidth) {
    width = maxCardWidth;
    height = Math.max(180, Math.round(width / ratio));
  } else if (width < MIN_PORTRAIT_WIDTH) {
    width = MIN_PORTRAIT_WIDTH;
    height = Math.min(MAX_PORTRAIT_HEIGHT, Math.round(width / ratio));
  }
  return { width: width, height: height };
}

export function shouldRecordLoadedScreenshotRatio(
  declaredWidth: number,
  declaredHeight: number,
  existingLoadedRatio: number,
  loadedWidth: number,
  loadedHeight: number
): number {
  if (!(loadedWidth > 0 && loadedHeight > 0)) {
    return 0;
  }
  const actual = clampScreenshotAspectRatio(loadedWidth / loadedHeight, 0);
  if (actual <= 0) {
    return 0;
  }
  if (existingLoadedRatio > 0 && Math.abs(existingLoadedRatio - actual) < 0.01) {
    return 0;
  }
  if (declaredWidth > 0 && declaredHeight > 0) {
    const declared = clampScreenshotAspectRatio(declaredWidth / declaredHeight, 0);
    if (declared > 0 && Math.abs(declared - actual) < 0.02) {
      return 0;
    }
  }
  return actual;
}
