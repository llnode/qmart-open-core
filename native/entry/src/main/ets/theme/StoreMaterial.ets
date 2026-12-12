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
    if (StoreMaterial.immersiveSupported === undefined) {
      try {
        if (deviceInfo.sdkApiVersion >= 26) {
          const cap = uiMaterial.isImmersiveMaterialSupported() === true && MaterialPreferences.supported();
          if (cap) {
            // Some API 26 builds expose the API while the material service cannot initialize.
            // Probe constructor once before any control switches to transparent.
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
            } else {
              StoreMaterial.immersiveSupported = false;
            }
          } else {
            StoreMaterial.immersiveSupported = false;
          }
        } else {
          StoreMaterial.immersiveSupported = false;
        }
      } catch (_) {
        StoreMaterial.immersiveSupported = false;
      }
    }
    return StoreMaterial.immersiveSupported;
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
