/**
 * Qmart Open Core — HarmonyOS Multi-Display & Window Topology Controller.
 *
 * Owns window resize, avoid-area, window-status, and display hot-plug listeners for
 * Phone, Foldable, Tablet, PC 2in1, Car/HiCar, and SuperLauncher projections. Coalesces
 * rapid resize events into bounded refreshes and applies orientation / maximize policies
 * computed by `DisplayLayoutPolicy`.
 */
import { display, window } from '@kit.ArkUI';
import { deviceInfo } from '@kit.BasicServicesKit';
import { hilog } from '@kit.PerformanceAnalysisKit';
import {
  BigScreenOverride,
  BrowseOrientationKind,
  DisplayPolicyDecision,
  DisplaySnapshotInfo,
  evaluateDisplayPolicy,
  hasActiveMirrorOrExternalDisplay,
  isProjectedDisplayName
} from '../data/DisplayLayoutPolicy';

const TAG = 'QmartDisplayAdapter';

function toWindowOrientation(kind: BrowseOrientationKind): window.Orientation {
  if (kind === 'landscape') {
    return window.Orientation.LANDSCAPE;
  }
  if (kind === 'auto_rotation_landscape') {
    return window.Orientation.AUTO_ROTATION_LANDSCAPE;
  }
  if (kind === 'follow_desktop') {
    return window.Orientation.FOLLOW_DESKTOP;
  }
  if (kind === 'auto_rotation_unspecified') {
    return window.Orientation.AUTO_ROTATION_UNSPECIFIED;
  }
  if (kind === 'auto_rotation_restricted') {
    return window.Orientation.AUTO_ROTATION_RESTRICTED;
  }
  return window.Orientation.FOLLOW_DESKTOP;
}

function toDisplaySnapshot(item: display.Display): DisplaySnapshotInfo {
  const mode = item.sourceMode;
  return {
    id: item.id,
    name: typeof item.name === 'string' ? item.name : undefined,
    width: item.width,
    height: item.height,
    state: item.state,
    sourceMode: typeof mode === 'number' ? mode : undefined
  };
}

/**
 * Adaptive display/window topology controller for HarmonyOS NEXT.
 *
 * Owns the single set of `windowSizeChange`, `avoidAreaChange`, `displayIdChange`,
 * `windowStatusChange`, and system `display` listeners, coalescing bursts (such as
 * live multi-window resize drags) into at most one in-flight refresh plus one
 * trailing refresh so IPC calls never pile up into an unbounded queue.
 */
export class WindowDisplayAdapter {
  private static mainWindow?: window.Window;
  private static attached: boolean = false;
  private static onMetricsSynced?: (size?: window.Size) => void;
  private static currentDecision: DisplayPolicyDecision = evaluateDisplayPolicy({
    deviceType: deviceInfo.deviceType,
    displayWidthVp: 0,
    displayHeightVp: 0,
    windowWidthVp: 0,
    windowHeightVp: 0,
    isExternalDisplay: false,
    isFloatingWindow: false,
    hasMirrorOrExternalDisplay: false,
    manualOverride: 'auto'
  });
  private static landscapeMultiWindowEnabled?: boolean;
  private static lastBrowseOrientation?: window.Orientation;
  private static lastOrientationDisplayId: number = -1;
  private static manualOverride: BigScreenOverride = 'auto';
  private static lastExternalOrMirrorActive: boolean = false;
  private static lastTopologyLog: string = '';
  private static autoMaximizedDisplayIds: Set<number> = new Set();
  private static cacheBustedDisplayIds: Set<number> = new Set();
  private static fullScreenAppliedDisplayIds: Set<number> = new Set();
  private static retryTimer: number = -1;
  private static refreshInFlight: boolean = false;
  private static refreshPending: boolean = false;
  private static pendingAutoMaximize: boolean = false;
  private static pendingSize?: window.Size = undefined;

  private static clearRetryTimer(): void {
    if (WindowDisplayAdapter.retryTimer >= 0) {
      clearTimeout(WindowDisplayAdapter.retryTimer);
      WindowDisplayAdapter.retryTimer = -1;
    }
  }

  private static scheduleExternalRetry(): void {
    WindowDisplayAdapter.clearRetryTimer();
    WindowDisplayAdapter.retryTimer = setTimeout(() => {
      WindowDisplayAdapter.retryTimer = -1;
      WindowDisplayAdapter.scheduleRefresh(true);
    }, 350);
  }

  private static readonly onDisplayIdChanged = (_displayId: number): void => {
    WindowDisplayAdapter.lastOrientationDisplayId = -1;
    WindowDisplayAdapter.cacheBustedDisplayIds.clear();
    WindowDisplayAdapter.scheduleRefresh(true);
    WindowDisplayAdapter.scheduleExternalRetry();
  };

  private static readonly onSystemDisplayChanged = (_displayId: number): void => {
    WindowDisplayAdapter.scheduleRefresh(true);
  };

  private static readonly onWindowSizeChanged = (size: window.Size): void => {
    WindowDisplayAdapter.scheduleRefresh(false, size);
  };

  private static readonly onWindowStatusChanged = (status: window.WindowStatusType): void => {
    AppStorage.setOrCreate('qmartWindowStatus', status);
    WindowDisplayAdapter.scheduleRefresh(status === window.WindowStatusType.FLOATING);
  };

  private static readonly onAvoidAreaChanged = (_options: window.AvoidAreaOptions): void => {
    const rev = (AppStorage.get<number>('qmartAvoidRevision') ?? 0) + 1;
    AppStorage.setOrCreate('qmartAvoidRevision', rev);
    if (WindowDisplayAdapter.onMetricsSynced) {
      WindowDisplayAdapter.onMetricsSynced();
    }
  };

  static async attach(
    mainWindow: window.Window,
    onMetricsSynced?: (size?: window.Size) => void
  ): Promise<void> {
    if (WindowDisplayAdapter.attached && WindowDisplayAdapter.mainWindow === mainWindow) {
      WindowDisplayAdapter.onMetricsSynced = onMetricsSynced;
      await WindowDisplayAdapter.refresh(true);
      return;
    }
    WindowDisplayAdapter.detach();
    WindowDisplayAdapter.mainWindow = mainWindow;
    WindowDisplayAdapter.onMetricsSynced = onMetricsSynced;
    WindowDisplayAdapter.attached = true;
    WindowDisplayAdapter.landscapeMultiWindowEnabled = undefined;
    WindowDisplayAdapter.lastBrowseOrientation = undefined;
    WindowDisplayAdapter.lastOrientationDisplayId = -1;

    try {
      mainWindow.on('displayIdChange', WindowDisplayAdapter.onDisplayIdChanged);
    } catch (_) {
      hilog.warn(0x0, TAG, 'displayIdChange listener unavailable');
    }
    try {
      mainWindow.on('windowSizeChange', WindowDisplayAdapter.onWindowSizeChanged);
    } catch (_) {
      hilog.warn(0x0, TAG, 'windowSizeChange listener unavailable');
    }
    try {
      mainWindow.on('windowStatusChange', WindowDisplayAdapter.onWindowStatusChanged);
    } catch (_) {
      hilog.warn(0x0, TAG, 'windowStatusChange listener unavailable');
    }
    try {
      mainWindow.on('avoidAreaChange', WindowDisplayAdapter.onAvoidAreaChanged);
    } catch (_) {
      hilog.warn(0x0, TAG, 'avoidAreaChange listener unavailable');
    }
    try {
      display.on('add', WindowDisplayAdapter.onSystemDisplayChanged);
      display.on('remove', WindowDisplayAdapter.onSystemDisplayChanged);
      display.on('change', WindowDisplayAdapter.onSystemDisplayChanged);
    } catch (_) {
      hilog.warn(0x0, TAG, 'system display listener unavailable');
    }

    await WindowDisplayAdapter.refresh(true);
  }

  static detach(): void {
    const win = WindowDisplayAdapter.mainWindow;
    if (win && WindowDisplayAdapter.attached) {
      try { win.off('displayIdChange', WindowDisplayAdapter.onDisplayIdChanged); } catch (_) {}
      try { win.off('windowSizeChange', WindowDisplayAdapter.onWindowSizeChanged); } catch (_) {}
      try { win.off('windowStatusChange', WindowDisplayAdapter.onWindowStatusChanged); } catch (_) {}
      try { win.off('avoidAreaChange', WindowDisplayAdapter.onAvoidAreaChanged); } catch (_) {}
    }
    if (WindowDisplayAdapter.attached) {
      try { display.off('add', WindowDisplayAdapter.onSystemDisplayChanged); } catch (_) {}
      try { display.off('remove', WindowDisplayAdapter.onSystemDisplayChanged); } catch (_) {}
      try { display.off('change', WindowDisplayAdapter.onSystemDisplayChanged); } catch (_) {}
    }
    WindowDisplayAdapter.clearRetryTimer();
    WindowDisplayAdapter.refreshPending = false;
    WindowDisplayAdapter.pendingAutoMaximize = false;
    WindowDisplayAdapter.pendingSize = undefined;
    WindowDisplayAdapter.mainWindow = undefined;
    WindowDisplayAdapter.onMetricsSynced = undefined;
    WindowDisplayAdapter.attached = false;
    WindowDisplayAdapter.landscapeMultiWindowEnabled = undefined;
    WindowDisplayAdapter.lastBrowseOrientation = undefined;
    WindowDisplayAdapter.lastOrientationDisplayId = -1;
    WindowDisplayAdapter.lastTopologyLog = '';
    WindowDisplayAdapter.autoMaximizedDisplayIds.clear();
    WindowDisplayAdapter.cacheBustedDisplayIds.clear();
    WindowDisplayAdapter.fullScreenAppliedDisplayIds.clear();
  }

  static toggleBigScreenLandscape(): void {
    if (WindowDisplayAdapter.currentDecision.forcedLandscapeActive) {
      WindowDisplayAdapter.manualOverride = WindowDisplayAdapter.lastExternalOrMirrorActive ? 'portrait' : 'auto';
    } else {
      WindowDisplayAdapter.manualOverride = 'landscape';
    }
    WindowDisplayAdapter.scheduleRefresh(true);
  }

  static isBigScreenLandscapeActive(): boolean {
    return WindowDisplayAdapter.currentDecision.forcedLandscapeActive;
  }

  static isBigLandscapeDisplay(): boolean {
    return WindowDisplayAdapter.currentDecision.bigLandscapeDisplay;
  }

  static scheduleRefresh(allowAutoMaximize: boolean = false, latestSize?: window.Size): void {
    WindowDisplayAdapter.pendingAutoMaximize = WindowDisplayAdapter.pendingAutoMaximize || allowAutoMaximize;
    if (latestSize !== undefined) {
      WindowDisplayAdapter.pendingSize = latestSize;
    }
    if (WindowDisplayAdapter.refreshInFlight) {
      WindowDisplayAdapter.refreshPending = true;
      return;
    }
    WindowDisplayAdapter.drainRefreshLoop();
  }

  private static drainRefreshLoop(): void {
    WindowDisplayAdapter.refreshInFlight = true;
    const autoMax = WindowDisplayAdapter.pendingAutoMaximize;
    const size = WindowDisplayAdapter.pendingSize;
    WindowDisplayAdapter.pendingAutoMaximize = false;
    WindowDisplayAdapter.pendingSize = undefined;
    WindowDisplayAdapter.refreshPending = false;
    WindowDisplayAdapter.refresh(autoMax, size)
      .catch(() => {})
      .then(() => {
        WindowDisplayAdapter.refreshInFlight = false;
        if (WindowDisplayAdapter.refreshPending && WindowDisplayAdapter.attached) {
          WindowDisplayAdapter.drainRefreshLoop();
        }
      });
  }

  static async refresh(allowAutoMaximize: boolean = false, latestSize?: window.Size): Promise<void> {
    const win = WindowDisplayAdapter.mainWindow;
    if (!win) {
      return;
    }

    let props: window.WindowProperties | undefined = undefined;
    try {
      props = win.getWindowProperties();
    } catch (_) {
      return;
    }

    let defaultDisplay: display.Display | undefined = undefined;
    try {
      defaultDisplay = display.getDefaultDisplaySync();
    } catch (_) {
      defaultDisplay = undefined;
    }

    const defaultDisplayId = defaultDisplay ? defaultDisplay.id : 0;
    const activeDisplayId = typeof props.displayId === 'number' ?
      props.displayId : defaultDisplayId;
    let activeDisplay: display.Display | undefined = defaultDisplay;
    if (typeof props.displayId === 'number' && (!defaultDisplay || props.displayId !== defaultDisplay.id)) {
      try {
        activeDisplay = display.getDisplayByIdSync(props.displayId);
      } catch (_) {
        activeDisplay = defaultDisplay;
      }
    }

    let allSnapshots: DisplaySnapshotInfo[] = [];
    try {
      const allDisplays = await display.getAllDisplays();
      allSnapshots = allDisplays.map(item => toDisplaySnapshot(item));
    } catch (_) {
      if (defaultDisplay) {
        allSnapshots = [toDisplaySnapshot(defaultDisplay)];
      }
    }

    const activeDisplayName = activeDisplay?.name ?? '';
    // On HarmonyOS SuperLauncher / HiCar / HarmonySpace, the virtual display lives in its own DisplayGroup
    // (e.g. screenId=1009, MainDisplayIdOfGroup=1009), so defaultDisplay.id may equal activeDisplayId.
    // Check activeDisplayId !== 0 and display name as well.
    const isExternalDisplay = activeDisplayId !== 0 ||
      (defaultDisplay !== undefined && activeDisplayId !== defaultDisplay.id) ||
      isProjectedDisplayName(activeDisplayName);
    const hasMirrorOrExternal = hasActiveMirrorOrExternalDisplay(allSnapshots, defaultDisplayId);
    const externalOrMirrorNow = isExternalDisplay || hasMirrorOrExternal;
    if (WindowDisplayAdapter.lastExternalOrMirrorActive && !externalOrMirrorNow &&
      WindowDisplayAdapter.manualOverride === 'portrait') {
      WindowDisplayAdapter.manualOverride = 'auto';
    }
    WindowDisplayAdapter.lastExternalOrMirrorActive = externalOrMirrorNow;

    const density = activeDisplay && activeDisplay.densityPixels > 0 ? activeDisplay.densityPixels : 3;
    const displayWidthVp = activeDisplay ? activeDisplay.width / density : 0;
    const displayHeightVp = activeDisplay ? activeDisplay.height / density : 0;
    const physW = (latestSize && latestSize.width > 0) ? latestSize.width : props.windowRect.width;
    const physH = (latestSize && latestSize.height > 0) ? latestSize.height : props.windowRect.height;
    const windowWidthVp = physW > 0 ? physW / density : 0;
    const windowHeightVp = physH > 0 ? physH / density : 0;

    // Keep AppStorage window dimensions in sync with active display's real density immediately.
    if (Number.isFinite(windowWidthVp) && windowWidthVp > 0 &&
      AppStorage.get<number>('windowWidth') !== windowWidthVp) {
      AppStorage.setOrCreate<number>('windowWidth', windowWidthVp);
    }
    if (Number.isFinite(windowHeightVp) && windowHeightVp > 0 &&
      AppStorage.get<number>('windowHeight') !== windowHeightVp) {
      AppStorage.setOrCreate<number>('windowHeight', windowHeightVp);
    }

    let windowStatus = window.WindowStatusType.UNDEFINED;
    try {
      windowStatus = win.getWindowStatus();
    } catch (_) {
      windowStatus = window.WindowStatusType.UNDEFINED;
    }

    const decision = evaluateDisplayPolicy({
      deviceType: deviceInfo.deviceType,
      displayWidthVp,
      displayHeightVp,
      windowWidthVp,
      windowHeightVp,
      isExternalDisplay,
      isFloatingWindow: windowStatus === window.WindowStatusType.FLOATING,
      hasMirrorOrExternalDisplay: hasMirrorOrExternal,
      manualOverride: WindowDisplayAdapter.manualOverride
    });

    const topologySummary = allSnapshots
      .map(d => `${d.id}(${d.name ?? ''}):${d.width}x${d.height}:st=${d.state}:sm=${d.sourceMode ?? -1}`)
      .join(',') +
      `|act=${activeDisplayId}(${activeDisplayName})|win=${Math.round(windowWidthVp)}x${Math.round(windowHeightVp)}` +
      `|ext=${isExternalDisplay}|mir=${hasMirrorOrExternal}|ovr=${WindowDisplayAdapter.manualOverride}|ori=${decision.browseOrientation}`;
    if (topologySummary !== WindowDisplayAdapter.lastTopologyLog) {
      WindowDisplayAdapter.lastTopologyLog = topologySummary;
      hilog.info(0x0, TAG, 'DisplayTopology %{public}s', topologySummary);
    }

    WindowDisplayAdapter.currentDecision = decision;
    AppStorage.setOrCreate('qmartDisplayId', activeDisplayId);
    AppStorage.setOrCreate('qmartDisplayWide', decision.bigLandscapeDisplay);
    AppStorage.setOrCreate('qmartBigScreenLandscape', decision.forcedLandscapeActive);
    AppStorage.setOrCreate('qmartExternalCastDetected', externalOrMirrorNow);
    AppStorage.setOrCreate('qmartWindowStatus', windowStatus);

    if (WindowDisplayAdapter.onMetricsSynced) {
      WindowDisplayAdapter.onMetricsSynced(latestSize);
    }

    // Ensure full-screen edge-to-edge layout is preserved when entering each display (especially car / HiCar / Space).
    if (!WindowDisplayAdapter.fullScreenAppliedDisplayIds.has(activeDisplayId)) {
      WindowDisplayAdapter.fullScreenAppliedDisplayIds.add(activeDisplayId);
      try {
        await win.setWindowLayoutFullScreen(true);
      } catch (_) {
        // Ignore if host window mode restricts full-screen layout.
      }
    }

    if ((deviceInfo.deviceType || '').toLowerCase() === 'tv') {
      return;
    }

    // 1. Toggle landscape multi-window mode (requires preferMultiWindowOrientation: "landscape_auto" in module.json5).
    if (WindowDisplayAdapter.landscapeMultiWindowEnabled !== decision.enableLandscapeMultiWindow) {
      try {
        if (decision.enableLandscapeMultiWindow) {
          await win.enableLandscapeMultiWindow();
        } else {
          await win.disableLandscapeMultiWindow();
        }
        WindowDisplayAdapter.landscapeMultiWindowEnabled = decision.enableLandscapeMultiWindow;
      } catch (_) {
        // Not all devices/window states support toggling landscape multi-window.
      }
    }

    // 2. Apply orientation policy for external/projected/car/large displays and restore cleanly when exiting.
    if (decision.browseOrientation !== 'unchanged') {
      const targetOrientation = toWindowOrientation(decision.browseOrientation);
      const stillPortraitWhenLandscapeWanted = decision.forcedLandscapeActive &&
        windowWidthVp > 0 && windowHeightVp > windowWidthVp;
      const displaySwitched = WindowDisplayAdapter.lastOrientationDisplayId !== activeDisplayId;
      if (WindowDisplayAdapter.lastBrowseOrientation !== targetOrientation ||
        displaySwitched ||
        stillPortraitWhenLandscapeWanted) {
        try {
          let currentPreferred = -1;
          try {
            currentPreferred = win.getPreferredOrientation();
          } catch (_) {
            currentPreferred = -1;
          }
          // If SuperLauncher/HiCar reparenting left the window portrait while WindowSceneSessionImpl still caches
          // targetOrientation (dropping the IPC), bounce through an alternate landscape enum once per display entry.
          if (isExternalDisplay && stillPortraitWhenLandscapeWanted && !displaySwitched &&
            currentPreferred === targetOrientation &&
            !WindowDisplayAdapter.cacheBustedDisplayIds.has(activeDisplayId)) {
            WindowDisplayAdapter.cacheBustedDisplayIds.add(activeDisplayId);
            const bounce = targetOrientation === window.Orientation.LANDSCAPE ?
              window.Orientation.AUTO_ROTATION_LANDSCAPE : window.Orientation.LANDSCAPE;
            await win.setPreferredOrientation(bounce);
          }
          await win.setPreferredOrientation(targetOrientation);
          let afterPreferred = -1;
          try {
            afterPreferred = win.getPreferredOrientation();
          } catch (_) {
            afterPreferred = -1;
          }
          hilog.info(0x0, TAG,
            'Applied orientation target=%{public}d before=%{public}d after=%{public}d display=%{public}d win=%{public}dx%{public}d',
            targetOrientation, currentPreferred, afterPreferred, activeDisplayId,
            Math.round(windowWidthVp), Math.round(windowHeightVp));
          WindowDisplayAdapter.lastBrowseOrientation = targetOrientation;
          WindowDisplayAdapter.lastOrientationDisplayId = activeDisplayId;
          if (isExternalDisplay && stillPortraitWhenLandscapeWanted &&
            !WindowDisplayAdapter.cacheBustedDisplayIds.has(activeDisplayId)) {
            WindowDisplayAdapter.scheduleExternalRetry();
          }
        } catch (_) {
          hilog.warn(0x0, TAG, 'Could not update orientation for display %{public}d', activeDisplayId);
        }
      }
    } else if (WindowDisplayAdapter.lastBrowseOrientation !== undefined) {
      // Restore module.json5 follow_desktop after exiting forced big-screen landscape.
      try {
        await win.setPreferredOrientation(window.Orientation.FOLLOW_DESKTOP);
        WindowDisplayAdapter.lastBrowseOrientation = undefined;
        WindowDisplayAdapter.lastOrientationDisplayId = activeDisplayId;
        WindowDisplayAdapter.cacheBustedDisplayIds.clear();
        WindowDisplayAdapter.clearRetryTimer();
        hilog.info(0x0, TAG, 'Restored follow_desktop orientation on display %{public}d', activeDisplayId);
      } catch (_) {
        hilog.warn(0x0, TAG, 'Could not restore follow_desktop orientation for display %{public}d', activeDisplayId);
      }
    }

    // 3. When projected onto HarmonyOS Space / HiCar / car / external wide display in a narrow floating window,
    //    request maximize once per display entry (never fights manual user resizing afterward).
    if (allowAutoMaximize && decision.shouldAutoMaximize &&
      !WindowDisplayAdapter.autoMaximizedDisplayIds.has(activeDisplayId)) {
      WindowDisplayAdapter.autoMaximizedDisplayIds.add(activeDisplayId);
      try {
        await win.maximize();
        hilog.info(0x0, TAG, 'Auto-maximized window on big display %{public}d (%{public}dx%{public}d vp)',
          activeDisplayId, Math.round(displayWidthVp), Math.round(displayHeightVp));
      } catch (_) {
        // System host may restrict programmatic maximize in some projection modes.
      }
    }
  }
}
