import { uiMaterial } from '@kit.ArkUI';
import { deviceInfo } from '@kit.BasicServicesKit';
import { MaterialPreferences } from '../data/MaterialPreferences';
import { Palette } from './Palette';

/**
 * Runtime capability probe for HarmonyOS API 26 Immersive Liquid Glass material.
 *
 * Keeps device capability cached independently of user preference so toggling
 * `materialMode` off and back on never re-probes native RenderService state.
 */
export class StoreMaterial {
  private static immersiveSupported: boolean | undefined;

  static supported(mode: string = 'adaptive'): boolean {
    // Preference is not capability: turning it back on reuses the cached device probe result.
    if (mode === 'off') {
      return false;
    }
    if (StoreMaterial.immersiveSupported !== undefined) {
      return StoreMaterial.immersiveSupported;
    }
    if (deviceInfo.sdkApiVersion < 26) {
      StoreMaterial.immersiveSupported = false;
      return false;
    }
    try {
      const apiSupported = uiMaterial.isImmersiveMaterialSupported();
      if (!apiSupported) {
        try {
          uiMaterial.getGlobalMaterialLevel();
          StoreMaterial.immersiveSupported = false;
          return false;
        } catch (_) {
          // Early init before AceContainer is ready; fail open without caching false.
          return true;
        }
      }
      try {
        const info = uiMaterial.getMaterialInfo();
        if (info && info.state === uiMaterial.MaterialState.DISABLE) {
          return false;
        }
      } catch (_) {}
      try {
        if (uiMaterial.getGlobalMaterialLevel() === uiMaterial.MaterialLevel.SMOOTH) {
          return false;
        }
      } catch (_) {}
      const style = MaterialPreferences.style('adaptive');
      if (style !== undefined) {
        new uiMaterial.ImmersiveMaterial({
          style: style,
          materialColor: '#00000000',
          colorInvert: true,
          applyShadow: false,
          interactive: false
        });
        StoreMaterial.immersiveSupported = true;
        return true;
      }
      StoreMaterial.immersiveSupported = false;
      return false;
    } catch (_) {
      return true;
    }
  }

  static unavailable(): void {
    StoreMaterial.immersiveSupported = false;
  }

  static fallbackFill(dark: boolean): string {
    return '#E6' + Palette.forMode(dark).surface.slice(-6);
  }

  static blurStyle(mode: string): BlurStyle {
    const value = MaterialPreferences.normalize(mode);
    return value === 'strong'
      ? BlurStyle.COMPONENT_ULTRA_THIN
      : value === 'weak'
        ? BlurStyle.COMPONENT_REGULAR
        : BlurStyle.COMPONENT_THIN;
  }
}
