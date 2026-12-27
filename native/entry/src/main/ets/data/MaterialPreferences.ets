import { common } from '@kit.AbilityKit';
import { preferences } from '@kit.ArkData';
import { hdsMaterial } from '@kit.UIDesignKit';
import { uiMaterial } from '@kit.ArkUI';
import { deviceInfo } from '@kit.BasicServicesKit';
import { I18n } from './I18n';

export type MaterialMode = 'adaptive' | 'strong' | 'balanced' | 'weak' | 'off';

/**
 * User preference for HarmonyOS Design System (HDS) glass / immersive material intensity.
 *
 * Maps user preference cleanly onto device capability without forcing unsupported
 * API 26 material constructors on API 24/25 runtimes.
 */
export class MaterialPreferences {
  private static immersiveSupported: boolean | undefined;

  static normalize(value: string): MaterialMode {
    return value === 'strong' || value === 'balanced' || value === 'weak' || value === 'off' ? value : 'adaptive';
  }

  static label(value: string): string {
    return value === 'off' ? I18n.t('关闭')
      : value === 'strong' ? I18n.t('强')
      : value === 'balanced' ? I18n.t('均衡')
      : value === 'weak' ? I18n.t('弱')
      : I18n.t('自动');
  }

  /**
   * Maps user preference to an API 26 `uiMaterial.ImmersiveStyle`.
   * Guarded by `deviceInfo.sdkApiVersion >= 26` so API 24/25 builds remain warning- and crash-free.
   */
  static style(value: string): uiMaterial.ImmersiveStyle | undefined {
    try {
      if (deviceInfo.sdkApiVersion < 26) {
        return undefined;
      }
      const mode = MaterialPreferences.normalize(value);
      return mode === 'strong'
        ? uiMaterial.ImmersiveStyle.ULTRA_THIN
        : mode === 'weak'
          ? uiMaterial.ImmersiveStyle.REGULAR
          : uiMaterial.ImmersiveStyle.THIN;
    } catch (_) {
      return undefined;
    }
  }

  static lightColor(value: string, color: string): string {
    const mode = MaterialPreferences.normalize(value);
    if (mode !== 'balanced' && mode !== 'weak') {
      return color;
    }
    if (!/^#[A-Fa-f0-9]{6}([A-Fa-f0-9]{2})?$/.test(color)) {
      return color;
    }
    const alpha = Math.round(255 * (mode === 'balanced' ? 0.7 : 0.35)).toString(16).padStart(2, '0');
    return '#' + alpha + color.slice(-6);
  }

  static level(value: string): hdsMaterial.MaterialLevel {
    if (value === 'off') return hdsMaterial.MaterialLevel.SMOOTH;
    if (value === 'adaptive') return hdsMaterial.MaterialLevel.ADAPTIVE;
    if (!MaterialPreferences.supported()) return hdsMaterial.MaterialLevel.SMOOTH;
    return value === 'strong' ? hdsMaterial.MaterialLevel.EXQUISITE
      : value === 'balanced' ? hdsMaterial.MaterialLevel.GENTLE
      : hdsMaterial.MaterialLevel.SMOOTH;
  }

  static supported(): boolean {
    if (MaterialPreferences.immersiveSupported !== undefined) {
      return MaterialPreferences.immersiveSupported;
    }
    if (deviceInfo.sdkApiVersion >= 26) {
      try {
        const apiSupported = uiMaterial.isImmersiveMaterialSupported();
        if (!apiSupported) {
          try {
            uiMaterial.getGlobalMaterialLevel();
            MaterialPreferences.immersiveSupported = false;
            return false;
          } catch (_) {
            // Early init before AceContainer is ready; do not latch false.
            return true;
          }
        }
        try {
          if (uiMaterial.getGlobalMaterialLevel() === uiMaterial.MaterialLevel.SMOOTH) {
            return false;
          }
        } catch (_) {}
      } catch (_) {}
    }
    try {
      const hdsOk = hdsMaterial.getSystemMaterialTypes().includes(hdsMaterial.MaterialType.IMMERSIVE);
      MaterialPreferences.immersiveSupported = hdsOk;
      return hdsOk;
    } catch (_) {
      MaterialPreferences.immersiveSupported = false;
      return false;
    }
  }

  static type(value: string = 'adaptive'): hdsMaterial.MaterialType {
    if (value === 'off') return hdsMaterial.MaterialType.NONE;
    return MaterialPreferences.supported() ? hdsMaterial.MaterialType.IMMERSIVE : hdsMaterial.MaterialType.ADAPTIVE;
  }

  static async load(context: common.UIAbilityContext): Promise<void> {
    let mode: MaterialMode = 'adaptive';
    try {
      const store = await preferences.getPreferences(context, 'qmart-opencore-settings');
      mode = MaterialPreferences.normalize(String(await store.get('materialMode', 'adaptive')));
    } catch (_) {
      // keep default
    }
    AppStorage.setOrCreate<string>('materialMode', mode);
  }

  static async save(context: common.UIAbilityContext, value: MaterialMode): Promise<void> {
    const mode = MaterialPreferences.normalize(value);
    const store = await preferences.getPreferences(context, 'qmart-opencore-settings');
    await store.put('materialMode', mode);
    await store.flush();
    AppStorage.setOrCreate<string>('materialMode', mode);
  }
}
