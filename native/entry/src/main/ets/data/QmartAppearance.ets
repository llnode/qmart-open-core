import { common } from '@kit.AbilityKit';
import { preferences } from '@kit.ArkData';
import { uiMaterial } from '@kit.ArkUI';
import { deviceInfo } from '@kit.BasicServicesKit';
import { StoreMaterial } from '../theme/StoreMaterial';
import { MaterialPreferences } from './MaterialPreferences';
import { QmartI18n } from './QmartI18n';

/**
 * Qmart Open Core visual appearance preferences and API 26 Liquid Glass factory.
 *
 * Compatibility note (HarmonyOS API 24/25 vs API 26+):
 * `uiMaterial.ImmersiveStyle` and `uiMaterial.ImmersiveMaterial` were introduced
 * in HarmonyOS SDK 26.0.0. Evaluating `uiMaterial.ImmersiveStyle.*` eagerly at
 * module top-level crashes cold start on API 24/25 devices with a TypeError
 * before any page mounts. All `uiMaterial` access here is strictly lazy and
 * guarded by `deviceInfo.sdkApiVersion >= 26` plus `try/catch`.
 */
const STORE_NAME = 'qmart-appearance';

export const QMART_TAB_HEIGHTS: number[] = [48, 56, 64];
export const QMART_DEFAULT_TAB_HEIGHT: number = 56;
export const QMART_DEFAULT_MATERIAL_INDEX: number = 1; // THIN liquid glass
export const QMART_MATERIAL_COUNT: number = 5;
export const QMART_DEFAULT_ACCENT: string = '#0A59F7';
export const QMART_DEFAULT_FULL_HD_IMAGES: boolean = false;
export const QMART_DEFAULT_HIDE_DEVELOPER_TAB: boolean = false;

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

  /**
   * Lazily resolves the API 26 `uiMaterial.ImmersiveStyle` enum for a material index (0..4).
   * Returns `undefined` on API < 26 or when the runtime lacks ImmersiveStyle symbols.
   */
  static styleFor(index: number): uiMaterial.ImmersiveStyle | undefined {
    try {
      if (deviceInfo.sdkApiVersion < 26) {
        return undefined;
      }
      if (index === 0) {
        return uiMaterial.ImmersiveStyle.ULTRA_THIN;
      }
      if (index === 2) {
        return uiMaterial.ImmersiveStyle.REGULAR;
      }
      if (index === 3) {
        return uiMaterial.ImmersiveStyle.THICK;
      }
      if (index === 4) {
        return uiMaterial.ImmersiveStyle.ULTRA_THICK;
      }
      return uiMaterial.ImmersiveStyle.THIN;
    } catch (_) {
      return undefined;
    }
  }

  static materialLabel(index: number, locale?: string): string {
    const keys: string[] = ['mat_ultra_thin', 'mat_thin', 'mat_regular', 'mat_thick', 'mat_ultra_thick'];
    const k = keys[index] ?? keys[QMART_DEFAULT_MATERIAL_INDEX];
    return QmartI18n.t(k, locale);
  }

  /**
   * Creates (or returns a cached) API 26 floating tab-bar ImmersiveMaterial.
   * Returns `undefined` on API 24/25 or when Liquid Glass is disabled/unsupported,
   * allowing `QmartHome` to render its frosted pill fallback bar safely.
   */
  static createTabBarMaterial(
    materialIndex: number,
    _accent: string,
    darkMode: boolean,
    materialMode: string = 'adaptive'
  ): uiMaterial.ImmersiveMaterial | undefined {
    try {
      if (deviceInfo.sdkApiVersion < 26) {
        return undefined;
      }
      const normMode = MaterialPreferences.normalize(materialMode);
      const key = `${materialIndex}:${darkMode ? '1' : '0'}:${normMode}`;
      const cached = QmartAppearance.tabBarMaterialCache.get(key);
      if (cached !== undefined) {
        return cached;
      }
      const style = QmartAppearance.styleFor(materialIndex);
      if (style === undefined) {
        return undefined;
      }
      // Enable full HarmonyOS API 26 Immersive Light (沉浸光感):
      // colorInvert + applyShadow + interactive + sensing specular glow.
      const created = new uiMaterial.ImmersiveMaterial({
        style: style,
        materialColor: '#00000000',
        colorInvert: true,
        applyShadow: true,
        interactive: true,
        lightEffect: { color: MaterialPreferences.lightColor(normMode, '#FFFFFF') }
      });
      QmartAppearance.tabBarMaterialCache.set(key, created);
      return created;
    } catch (_) {
      return undefined;
    }
  }

  static async load(context: common.UIAbilityContext): Promise<void> {
    let tabHeight = QMART_DEFAULT_TAB_HEIGHT;
    let tabMaterial = QMART_DEFAULT_MATERIAL_INDEX;
    let accent = QMART_DEFAULT_ACCENT;
    let fullHdImages = QMART_DEFAULT_FULL_HD_IMAGES;
    let hideDeveloperTab = QMART_DEFAULT_HIDE_DEVELOPER_TAB;
    try {
      const store = await preferences.getPreferences(context, STORE_NAME);
      const savedH = Number(await store.get('tabHeight', QMART_DEFAULT_TAB_HEIGHT));
      if (QMART_TAB_HEIGHTS.includes(savedH)) {
        tabHeight = savedH;
      }
      const savedM = Number(await store.get('tabMaterial', QMART_DEFAULT_MATERIAL_INDEX));
      if (Number.isInteger(savedM) && savedM >= 0 && savedM < QMART_MATERIAL_COUNT) {
        tabMaterial = savedM;
      }
      const savedAccent = String(await store.get('accent', QMART_DEFAULT_ACCENT));
      if (/^#[0-9a-fA-F]{6}$/.test(savedAccent)) {
        accent = savedAccent;
      }
      const savedFullHd = await store.get('fullHdImagesV2', QMART_DEFAULT_FULL_HD_IMAGES);
      fullHdImages = Boolean(savedFullHd);
      const savedHideDev = await store.get('hideDeveloperTab', QMART_DEFAULT_HIDE_DEVELOPER_TAB);
      hideDeveloperTab = Boolean(savedHideDev);
    } catch (_) {
      // keep defaults
    }
    AppStorage.setOrCreate<number>('qmartTabHeight', tabHeight);
    AppStorage.setOrCreate<number>('qmartTabMaterial', tabMaterial);
    AppStorage.setOrCreate<string>('qmartAccent', accent);
    AppStorage.setOrCreate<boolean>('qmartFullHdImages', fullHdImages);
    AppStorage.setOrCreate<boolean>('qmartHideDeveloperTab', hideDeveloperTab);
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
    if (!Number.isInteger(index) || index < 0 || index >= QMART_MATERIAL_COUNT) {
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

  static async saveFullHdImages(context: common.UIAbilityContext, enabled: boolean): Promise<void> {
    const store = await preferences.getPreferences(context, STORE_NAME);
    await store.put('fullHdImagesV2', enabled);
    await store.flush();
    AppStorage.setOrCreate<boolean>('qmartFullHdImages', enabled);
  }

  static async saveHideDeveloperTab(context: common.UIAbilityContext, hidden: boolean): Promise<void> {
    const store = await preferences.getPreferences(context, STORE_NAME);
    await store.put('hideDeveloperTab', hidden);
    await store.flush();
    AppStorage.setOrCreate<boolean>('qmartHideDeveloperTab', hidden);
  }
}
