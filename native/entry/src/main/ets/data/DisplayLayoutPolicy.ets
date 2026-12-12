/**
 * Qmart Open Core — Pure Multi-Device Display & Responsive Layout Policy.
 *
 * Evaluates device form factor, window dimensions, external/mirror projection state,
 * and manual landscape overrides into deterministic layout and orientation decisions
 * (`isQmartWideUi`, `resolveEffectiveStoreDevice`, `evaluateDisplayPolicy`) without
 * direct UI or window-system side effects.
 */
export type BrowseOrientationKind =
  'unchanged' |
  'follow_desktop' |
  'landscape' |
  'auto_rotation_unspecified' |
  'auto_rotation_landscape' |
  'auto_rotation_restricted';

export type BigScreenOverride = 'auto' | 'landscape' | 'portrait';

export interface DisplaySnapshotInfo {
  id: number;
  name?: string;
  width: number;
  height: number;
  state: number;
  sourceMode?: number;
}

export interface DisplayPolicyInput {
  deviceType: string;
  displayWidthVp: number;
  displayHeightVp: number;
  windowWidthVp: number;
  windowHeightVp: number;
  isExternalDisplay: boolean;
  isFloatingWindow: boolean;
  hasMirrorOrExternalDisplay?: boolean;
  manualOverride?: BigScreenOverride;
}

export interface DisplayPolicyDecision {
  bigLandscapeDisplay: boolean;
  forcedLandscapeActive: boolean;
  enableLandscapeMultiWindow: boolean;
  browseOrientation: BrowseOrientationKind;
  shouldAutoMaximize: boolean;
}

const BIG_LANDSCAPE_MIN_WIDTH_VP = 720;
const PROJECTED_WIDE_UI_MIN_WIDTH_VP = 560;
const AUTO_MAXIMIZE_COVERAGE_RATIO = 0.8;
const DISPLAY_STATE_OFF = 1;
const DISPLAY_SOURCE_MIRROR = 2;
const EXTERNAL_MIRROR_MIN_LANDSCAPE_WIDTH_PX = 1280;
const SCREEN_CAPTURE_DISPLAY_NAME_PATTERN =
  /record|capture|screenshot|screen.?shot|scrcpy|hdc|avscreen|media.?projection|virtual/i;
const PROJECTED_DISPLAY_NAME_PATTERN =
  /superlauncher|hicar|carlink|smartscreen|cast|harmonyos.?space|harmonyspace|cockpit|\bcar\b|hdmi|displayport|\btv\b/i;

export function isScreenCaptureDisplayName(name?: string): boolean {
  return typeof name === 'string' && name.length > 0 && SCREEN_CAPTURE_DISPLAY_NAME_PATTERN.test(name);
}

export function isProjectedDisplayName(name?: string): boolean {
  if (isScreenCaptureDisplayName(name)) {
    return false;
  }
  return typeof name === 'string' && name.length > 0 && PROJECTED_DISPLAY_NAME_PATTERN.test(name);
}

export function hasActiveMirrorOrExternalDisplay(
  displays: DisplaySnapshotInfo[],
  defaultDisplayId: number
): boolean {
  // Only return true when another active display is MIRRORING the current phone screen onto a real external
  // big screen (e.g. TV / car wireless mirror, sourceMode === 2).
  // System screen recording / capture also creates a virtual mirror display (sourceMode === 2), typically
  // portrait or named ScreenRecorder/ScreenCapture/VirtualScreen — exclude those so recording never rotates the phone.
  for (let i = 0; i < displays.length; i++) {
    const item = displays[i];
    if (item.id === defaultDisplayId || item.state === DISPLAY_STATE_OFF) {
      continue;
    }
    if (item.sourceMode !== DISPLAY_SOURCE_MIRROR) {
      continue;
    }
    if (isScreenCaptureDisplayName(item.name)) {
      continue;
    }
    const isLandscapeMirror = item.width > 0 && item.height > 0 &&
      item.width > item.height && item.width >= EXTERNAL_MIRROR_MIN_LANDSCAPE_WIDTH_PX;
    if (isProjectedDisplayName(item.name) || isLandscapeMirror) {
      return true;
    }
  }
  return false;
}

export function evaluateDisplayPolicy(input: DisplayPolicyInput): DisplayPolicyDecision {
  const device = (input.deviceType || 'phone').toLowerCase();
  if (device === 'tv') {
    return {
      bigLandscapeDisplay: true,
      forcedLandscapeActive: false,
      enableLandscapeMultiWindow: false,
      browseOrientation: 'unchanged',
      shouldAutoMaximize: false
    };
  }

  const isCar = device === 'car';
  const isLargeDevice = device === 'tablet' || device === '2in1' || device === 'pc';
  const isWideLandscapeDisplay = input.displayWidthVp >= BIG_LANDSCAPE_MIN_WIDTH_VP &&
    input.displayHeightVp > 0 && input.displayWidthVp > input.displayHeightVp;
  const isExternalWide = input.isExternalDisplay &&
    input.displayWidthVp >= 600 && input.displayHeightVp > 0 && input.displayWidthVp >= input.displayHeightVp;

  const manualOverride: BigScreenOverride = input.manualOverride ?? 'auto';
  const hasMirrorOrExternal = input.hasMirrorOrExternalDisplay === true;
  // On phones, both projected mirror displays (e.g. TV/car mirror) and virtual external displays
  // (e.g. SuperLauncher / HiCar / HarmonySpace) default to portrait phone bounds unless the app requests landscape.
  const forcedLandscapeActive = manualOverride === 'landscape' ||
    (manualOverride === 'auto' && (input.isExternalDisplay || hasMirrorOrExternal) && !isCar && !isLargeDevice);

  const bigLandscapeDisplay = isCar || isWideLandscapeDisplay || isExternalWide || forcedLandscapeActive || input.isExternalDisplay;

  let browseOrientation: BrowseOrientationKind = 'unchanged';
  if (forcedLandscapeActive) {
    // External/virtual projected displays (SuperLauncher / HiCar / Carlink / HarmonySpace) often run with the phone
    // screen off and motion sensors disabled, and SuperLauncher only triggers ResizeVirtualScreen to landscape for
    // explicit window.Orientation.LANDSCAPE (not sensor-driven AUTO_ROTATION_LANDSCAPE).
    browseOrientation = input.isExternalDisplay ? 'landscape' : 'auto_rotation_landscape';
  } else if (manualOverride === 'portrait') {
    browseOrientation = 'follow_desktop';
  } else if (isCar) {
    browseOrientation = 'follow_desktop';
  } else if (isExternalWide) {
    browseOrientation = 'auto_rotation_unspecified';
  } else if (isLargeDevice) {
    browseOrientation = 'follow_desktop';
  }

  const enableLandscapeMultiWindow = bigLandscapeDisplay || isLargeDevice;
  const windowSmallerThanDisplay =
    (input.windowWidthVp > 0 && input.displayWidthVp > 0 &&
      input.windowWidthVp < input.displayWidthVp * AUTO_MAXIMIZE_COVERAGE_RATIO) ||
    (input.windowHeightVp > 0 && input.displayHeightVp > 0 &&
      input.windowHeightVp < input.displayHeightVp * AUTO_MAXIMIZE_COVERAGE_RATIO);
  const shouldAutoMaximize = input.isFloatingWindow && (isCar || input.isExternalDisplay) && windowSmallerThanDisplay;

  return {
    bigLandscapeDisplay,
    forcedLandscapeActive,
    enableLandscapeMultiWindow,
    browseOrientation,
    shouldAutoMaximize
  };
}

/**
 * Determines whether Qmart should render its Tablet/PC wide multi-column layout.
 * - Always active when window width >= 720vp (tablets, 2in1 PCs, unfolded foldables, wide car displays).
 * - Also active on Car / HiCar / HarmonyOS Space / external landscape displays down to 560vp width
 *   (e.g. 1280x720@2x or 1920x1080@3x car/cast screens report 640x360vp).
 */
export function isQmartWideUi(windowWidthVp: number, windowHeightVp: number, displayWide: boolean): boolean {
  if (windowWidthVp >= BIG_LANDSCAPE_MIN_WIDTH_VP) {
    return true;
  }
  return displayWide &&
    windowWidthVp >= PROJECTED_WIDE_UI_MIN_WIDTH_VP &&
    (windowHeightVp <= 0 || windowWidthVp >= windowHeightVp);
}

/**
 * Resolves the effective store API device bucket ('phone' | 'tablet' | 'pc_2in1').
 * Car head units, TVs, and phones projected onto HiCar / HarmonyOS Space / external wide screens
 * request 'tablet' layouts/screenshots rather than phone-only layouts.
 */
export function resolveEffectiveStoreDevice(
  rawDeviceType: string,
  windowWidthVp: number,
  windowHeightVp: number,
  displayWide: boolean
): string {
  const raw = (rawDeviceType || '').trim().toLowerCase();
  if (raw === '2in1' || raw === 'pc') {
    return 'pc_2in1';
  }
  if (raw === 'tablet' || raw === 'car' || raw === 'tv') {
    return 'tablet';
  }
  if (isQmartWideUi(windowWidthVp, windowHeightVp, displayWide)) {
    return 'tablet';
  }
  return 'phone';
}
