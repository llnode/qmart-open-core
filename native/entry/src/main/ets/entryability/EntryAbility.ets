/*
 * Copyright 2026 Qmart Open Core Contributors
 * Licensed under the Apache License, Version 2.0 (the "License").
 */
import { Configuration, ConfigurationConstant, UIAbility, Want } from '@kit.AbilityKit';
import { window } from '@kit.ArkUI';

export default class EntryAbility extends UIAbility {
  private mainWindow: window.Window | undefined = undefined;

  onCreate(_want: Want): void {
    const isDark = this.context.config.colorMode === ConfigurationConstant.ColorMode.COLOR_MODE_DARK;
    AppStorage.setOrCreate<boolean>('ocDarkMode', isDark);
    AppStorage.setOrCreate<boolean>('ocForeground', true);
    AppStorage.setOrCreate<number>('ocTopInset', 36);
    AppStorage.setOrCreate<number>('ocBottomInset', 16);
  }

  onConfigurationUpdate(newConfig: Configuration): void {
    const isDark = newConfig.colorMode === ConfigurationConstant.ColorMode.COLOR_MODE_DARK;
    AppStorage.setOrCreate<boolean>('ocDarkMode', isDark);
  }

  onForeground(): void {
    AppStorage.setOrCreate<boolean>('ocForeground', true);
  }

  onBackground(): void {
    AppStorage.setOrCreate<boolean>('ocForeground', false);
  }

  onWindowStageCreate(windowStage: window.WindowStage): void {
    windowStage.loadContent('pages/OpenCoreHome', (err) => {
      if (err && err.code) {
        return;
      }
      windowStage.getMainWindow().then((win: window.Window) => {
        this.mainWindow = win;
        win.setWindowLayoutFullScreen(true).catch(() => {});
        this.refreshSafeArea(win);
        win.on('avoidAreaChange', () => {
          this.refreshSafeArea(win);
        });
      }).catch(() => {});
    });
  }

  private refreshSafeArea(win: window.Window): void {
    try {
      const sysArea = win.getWindowAvoidArea(window.AvoidAreaType.TYPE_SYSTEM);
      const navArea = win.getWindowAvoidArea(window.AvoidAreaType.TYPE_NAVIGATION_INDICATOR);
      const topVp = Math.max(24, Math.round(px2vp(sysArea.topRect.height)));
      const bottomVp = Math.max(12, Math.round(px2vp(navArea.bottomRect.height)));
      AppStorage.setOrCreate<number>('ocTopInset', topVp);
      AppStorage.setOrCreate<number>('ocBottomInset', bottomVp);
    } catch (_) {
      // keep defaults
    }
  }

  onWindowStageDestroy(): void {
    this.mainWindow = undefined;
  }
}
