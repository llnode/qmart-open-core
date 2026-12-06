import { common } from '@kit.AbilityKit';
import { fileIo } from '@kit.CoreFileKit';

/**
 * Pure cache inspection & cleanup for Qmart Open Core (image/HTTP/WebView caches in cacheDir).
 */
export class SettingsCache {
  private static async dirSize(path: string, depth: number = 0): Promise<number> {
    if (depth > 4) {
      return 0;
    }
    try {
      const root = await fileIo.lstat(path);
      if (root.isSymbolicLink()) {
        return 0;
      }
      if (root.isFile()) {
        return Math.max(0, root.size);
      }
      if (!root.isDirectory()) {
        return 0;
      }
      let total = 0;
      const entries = await fileIo.listFile(path);
      for (let i = 0; i < entries.length; i++) {
        const name = entries[i];
        if (!name || name === '.' || name === '..' || /[\\/\u0000-\u001f]/.test(name)) {
          continue;
        }
        total += await SettingsCache.dirSize(`${path}/${name}`, depth + 1);
      }
      return total;
    } catch (_) {
      return 0;
    }
  }

  private static async clearDirChildren(path: string): Promise<void> {
    try {
      const entries = await fileIo.listFile(path);
      for (let i = 0; i < entries.length; i++) {
        const name = entries[i];
        if (!name || name === '.' || name === '..' || /[\\/\u0000-\u001f]/.test(name)) {
          continue;
        }
        const child = `${path}/${name}`;
        try {
          const stat = await fileIo.lstat(child);
          if (stat.isDirectory() && !stat.isSymbolicLink()) {
            await fileIo.rmdir(child);
          } else {
            await fileIo.unlink(child);
          }
        } catch (_) {
          // ignore locked cache files
        }
      }
    } catch (_) {
      // ignore missing dir
    }
  }

  static async size(context: common.UIAbilityContext): Promise<number> {
    return SettingsCache.dirSize(context.cacheDir, 0);
  }

  static async clean(context: common.UIAbilityContext): Promise<void> {
    await SettingsCache.clearDirChildren(context.cacheDir);
  }

  static format(bytes: number): string {
    if (bytes < 1024) return Math.max(0, bytes) + ' B';
    if (bytes < 1048576) return (bytes / 1024).toFixed(1) + ' KB';
    if (bytes < 1073741824) return (bytes / 1048576).toFixed(1) + ' MB';
    return (bytes / 1073741824).toFixed(2) + ' GB';
  }
}
