/**
 * Qmart Open Core — System / Light / Dark Color-Mode Persistence.
 *
 * Persists the user's preferred color scheme (`system`, `light`, `dark`) in the
 * `qmart-opencore-settings` preferences store, applies it to the HarmonyOS
 * application context, and broadcasts `appearance-changed` via `eventHub` so
 * `EntryAbility` can update system status/navigation bar tinting without flicker.
 */
import { common, ConfigurationConstant } from '@kit.AbilityKit';
import { preferences } from '@kit.ArkData';

export type AppearanceMode = 'system' | 'light' | 'dark';

const SETTINGS_STORE_NAME = 'qmart-opencore-settings';

export class AppearancePreferences {
  static normalize(value: string): AppearanceMode {
    return value === 'light' || value === 'dark' ? value : 'system';
  }

  private static apply(context: common.UIAbilityContext, mode: AppearanceMode): void {
    try {
      context.getApplicationContext().setColorMode(mode === 'system' ?
        ConfigurationConstant.ColorMode.COLOR_MODE_NOT_SET : mode === 'dark' ?
          ConfigurationConstant.ColorMode.COLOR_MODE_DARK : ConfigurationConstant.ColorMode.COLOR_MODE_LIGHT);
    } catch (_) {
      // Some preview/container hosts restrict application-wide setColorMode; still publish AppStorage state.
    }
    AppStorage.setOrCreate<string>('appearanceMode', mode);
    context.eventHub.emit('appearance-changed');
  }

  static async load(context: common.UIAbilityContext): Promise<void> {
    let mode: AppearanceMode = 'system';
    try {
      const store = await preferences.getPreferences(context, SETTINGS_STORE_NAME);
      mode = AppearancePreferences.normalize(String(await store.get('appearanceMode', 'system')));
    } catch (_) { /* A missing preferences file keeps the system appearance. */ }
    AppearancePreferences.apply(context, mode);
  }

  static async save(context: common.UIAbilityContext, mode: AppearanceMode,
    stagedSettings?: preferences.Preferences): Promise<void> {
    const store = stagedSettings ?? await preferences.getPreferences(context, SETTINGS_STORE_NAME);
    await store.put('appearanceMode', mode);
    await store.flush();
    AppearancePreferences.apply(context, mode);
  }
}
