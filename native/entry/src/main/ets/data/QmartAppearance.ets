import { common } from '@kit.AbilityKit';
import { preferences } from '@kit.ArkData';
import { uiMaterial } from '@kit.ArkUI';
import { deviceInfo } from '@kit.BasicServicesKit';
import { StoreMaterial } from '../theme/StoreMaterial';
import { QmartI18n } from './QmartI18n';

const STORE_NAME = 'qmart-appearance';

export const QMART_TAB_HEIGHTS: number[] = [48, 56, 64];
export const QMART_DEFAULT_TAB_HEIGHT: number = 56;
export const QMART_DEFAULT_MATERIAL_INDEX: number = 1; // THIN liquid glass
export const QMART_DEFAULT_ACCENT: string = '#0A59F7';

export const QMART_MATERIAL_STYLES: uiMaterial.ImmersiveStyle[] = [
  uiMaterial.ImmersiveStyle.ULTRA_THIN,
  uiMaterial.ImmersiveStyle.THIN,
  uiMaterial.ImmersiveStyle.REGULAR,
  uiMaterial.ImmersiveStyle.THICK,
  uiMaterial.ImmersiveStyle.ULTRA_THICK
];

export interface QmartAccentPreset {
  name: string;
  labelKey: string;
  color: string;
}

export const QMART_ACCENT_PRESETS: QmartAccentPreset[] = [
  { name: 'Harmony Blue', labelKey: 'accent_harmony_blue', color: '#0A59F7' },
  { name: 'Sky Blue', labelKey: 'accent_sky_blue', color: '#00A7F5' },
  { name: 'Indigo', labelKey: 'accent_indigo', color: '#6147C7' },
  { name: 'Emerald', labelKey: 'accent_emerald', color: '#0F9D58' },
  { name: 'Amber', labelKey: 'accent_amber', color: '#EA580C' },
  { name: 'Coral', labelKey: 'accent_coral', color: '#E04F5F' },
  { name: 'Obsidian', labelKey: 'accent_obsidian', color: '#334155' }
];

export class QmartAppearance {
  private static tabBarMaterialCache: Map<string, uiMaterial.ImmersiveMaterial> = new Map();

  static glassAvailable(materialMode: string = 'adaptive'): boolean {
    if (materialMode === 'off') {
      return false;
    }
    try {
      return deviceInfo.sdkApiVersion >= 26 && StoreMaterial.supported(materialMode);
    } catch (_) {
      return false;
    }
  }

  static styleFor(index: number): uiMaterial.ImmersiveStyle {
    return QMART_MATERIAL_STYLES[index] ?? uiMaterial.ImmersiveStyle.THIN;
  }

  static materialLabel(index: number, locale?: string): string {
    const keys: string[] = ['mat_ultra_thin', 'mat_thin', 'mat_regular', 'mat_thick', 'mat_ultra_thick'];
    const k = keys[index] ?? keys[QMART_DEFAULT_MATERIAL_INDEX];
    return QmartI18n.t(k, locale);
  }

  static createTabBarMaterial(
    materialIndex: number,
    _accent: string,
    darkMode: boolean
  ): uiMaterial.ImmersiveMaterial {
    const key = `${materialIndex}:${darkMode ? '1' : '0'}`;
    const cached = QmartAppearance.tabBarMaterialCache.get(key);
    if (cached !== undefined) {
      return cached;
    }
    // Disable continuous touch/sensor lightEffect & per-frame backdrop luminance colorInvert readbacks
    // (DockTabItem explicitly colors its own icons/labels with accentColor & darkMode-aware contrast).
    const created = new uiMaterial.ImmersiveMaterial({
      style: QmartAppearance.styleFor(materialIndex),
      materialColor: '#00000000',
      colorInvert: false,
      applyShadow: false,
      interactive: false,
      lightEffect: null
    });
    QmartAppearance.tabBarMaterialCache.set(key, created);
    return created;
  }

  static createButtonMaterial(
    materialIndex: number,
    filled: boolean,
    accent: string,
    _darkMode: boolean
  ): uiMaterial.ImmersiveMaterial {
    return new uiMaterial.ImmersiveMaterial({
      style: QmartAppearance.styleFor(materialIndex),
      materialColor: filled ? accent : '#00000000',
      colorInvert: !filled,
      applyShadow: filled,
      interactive: false,
      lightEffect: null
    });
  }

  static async load(context: common.UIAbilityContext): Promise<void> {
    let tabHeight = QMART_DEFAULT_TAB_HEIGHT;
    let tabMaterial = QMART_DEFAULT_MATERIAL_INDEX;
    let accent = QMART_DEFAULT_ACCENT;
    try {
      const store = await preferences.getPreferences(context, STORE_NAME);
      const savedH = Number(await store.get('tabHeight', QMART_DEFAULT_TAB_HEIGHT));
      if (QMART_TAB_HEIGHTS.includes(savedH)) {
        tabHeight = savedH;
      }
      const savedM = Number(await store.get('tabMaterial', QMART_DEFAULT_MATERIAL_INDEX));
      if (savedM >= 0 && savedM < QMART_MATERIAL_STYLES.length) {
        tabMaterial = savedM;
      }
      const savedAccent = String(await store.get('accent', QMART_DEFAULT_ACCENT));
      if (/^#[0-9a-fA-F]{6}$/.test(savedAccent)) {
        accent = savedAccent;
      }
    } catch (_) {
      // keep defaults
    }
    AppStorage.setOrCreate<number>('qmartTabHeight', tabHeight);
    AppStorage.setOrCreate<number>('qmartTabMaterial', tabMaterial);
    AppStorage.setOrCreate<string>('qmartAccent', accent);
  }

  static async saveTabHeight(context: common.UIAbilityContext, height: number): Promise<void> {
    if (!QMART_TAB_HEIGHTS.includes(height)) {
      return;
    }
    const store = await preferences.getPreferences(context, STORE_NAME);
    await store.put('tabHeight', height);
    await store.flush();
    AppStorage.setOrCreate<number>('qmartTabHeight', height);
  }

  static async saveTabMaterial(context: common.UIAbilityContext, index: number): Promise<void> {
    if (index < 0 || index >= QMART_MATERIAL_STYLES.length) {
      return;
    }
    const store = await preferences.getPreferences(context, STORE_NAME);
    await store.put('tabMaterial', index);
    await store.flush();
    AppStorage.setOrCreate<number>('qmartTabMaterial', index);
  }

  static async saveAccent(context: common.UIAbilityContext, color: string): Promise<void> {
    if (!/^#[0-9a-fA-F]{6}$/.test(color)) {
      return;
    }
    const store = await preferences.getPreferences(context, STORE_NAME);
    await store.put('accent', color);
    await store.flush();
    AppStorage.setOrCreate<string>('qmartAccent', color);
  }
}
