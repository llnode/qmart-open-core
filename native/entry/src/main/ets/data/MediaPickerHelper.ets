import { common } from '@kit.AbilityKit';
import { fileIo, picker } from '@kit.CoreFileKit';
import { photoAccessHelper } from '@kit.MediaLibraryKit';

export interface PickedBinaryFile {
  filename: string;
  mimeType: string;
  bytes: Uint8Array;
}

export class MediaPickerHelper {
  static detectImageMime(bytes: Uint8Array): string {
    if (bytes.length >= 4 && bytes[0] === 0x89 && bytes[1] === 0x50 && bytes[2] === 0x4E && bytes[3] === 0x47) {
      return 'image/png';
    }
    if (bytes.length >= 3 && bytes[0] === 0xFF && bytes[1] === 0xD8 && bytes[2] === 0xFF) {
      return 'image/jpeg';
    }
    if (
      bytes.length >= 12 &&
      bytes[0] === 0x52 && bytes[1] === 0x49 && bytes[2] === 0x46 && bytes[3] === 0x46 &&
      bytes[8] === 0x57 && bytes[9] === 0x45 && bytes[10] === 0x42 && bytes[11] === 0x50
    ) {
      return 'image/webp';
    }
    return 'image/png';
  }

  static extForMime(mime: string): string {
    if (mime === 'image/jpeg') {
      return '.jpg';
    }
    if (mime === 'image/webp') {
      return '.webp';
    }
    return '.png';
  }

  static readUriBytes(uri: string, fallbackBaseName: string, forceImageMime: boolean): PickedBinaryFile {
    const file = fileIo.openSync(uri, fileIo.OpenMode.READ_ONLY);
    try {
      const stat = fileIo.statSync(file.fd);
      const size = Number(stat.size);
      if (!Number.isFinite(size) || size <= 0) {
        throw new Error('Selected file is empty');
      }
      const buffer = new ArrayBuffer(size);
      const bytesRead = fileIo.readSync(file.fd, buffer);
      const bytes = new Uint8Array(buffer, 0, bytesRead);
      let rawName = '';
      try {
        const decoded = decodeURIComponent(uri);
        const idx = decoded.lastIndexOf('/');
        rawName = idx >= 0 ? decoded.substring(idx + 1) : decoded;
      } catch (_) {
        rawName = '';
      }
      if (forceImageMime) {
        const mime = MediaPickerHelper.detectImageMime(bytes);
        const ext = MediaPickerHelper.extForMime(mime);
        const safeName = rawName.length > 0 && /\.(png|jpe?g|webp)$/i.test(rawName)
          ? rawName
          : `${fallbackBaseName}${ext}`;
        return { filename: safeName, mimeType: mime, bytes: bytes };
      }
      const safePkgName = rawName.length > 0 ? rawName : fallbackBaseName;
      return { filename: safePkgName, mimeType: 'application/octet-stream', bytes: bytes };
    } finally {
      try {
        fileIo.closeSync(file.fd);
      } catch (_) {
        // ignore
      }
    }
  }

  /** Pick 1..N images from HarmonyOS system gallery (no sensitive photo permission needed). */
  static async pickImagesFromGallery(maxCount: number = 1): Promise<PickedBinaryFile[]> {
    const photoPicker = new photoAccessHelper.PhotoViewPicker();
    const opts = new photoAccessHelper.PhotoSelectOptions();
    opts.MIMEType = photoAccessHelper.PhotoViewMIMETypes.IMAGE_TYPE;
    opts.maxSelectNumber = Math.max(1, Math.min(8, maxCount));
    const result = await photoPicker.select(opts);
    const uris = result?.photoUris ?? [];
    const picked: PickedBinaryFile[] = [];
    for (let i = 0; i < uris.length; i++) {
      const uri = uris[i];
      if (uri && uri.length > 0) {
        picked.push(MediaPickerHelper.readUriBytes(uri, `image_${Date.now()}_${i}`, true));
      }
    }
    return picked;
  }

  /** Pick 1..N images via HarmonyOS file manager (works on Phone / Tablet / PC 2in1 / TV). */
  static async pickImagesFromFiles(context: common.UIAbilityContext, maxCount: number = 1): Promise<PickedBinaryFile[]> {
    const docPicker = new picker.DocumentViewPicker(context);
    const opts = new picker.DocumentSelectOptions();
    opts.maxSelectNumber = Math.max(1, Math.min(8, maxCount));
    opts.fileSuffixFilters = ['Images|.png,.jpg,.jpeg,.webp'];
    const uris = await docPicker.select(opts);
    const picked: PickedBinaryFile[] = [];
    for (let i = 0; i < uris.length; i++) {
      const uri = uris[i];
      if (uri && uri.length > 0) {
        picked.push(MediaPickerHelper.readUriBytes(uri, `image_${Date.now()}_${i}`, true));
      }
    }
    return picked;
  }

  /** Pick a single HarmonyOS package (.hap / .app / .hsp / .zip) for Step 1 upload. */
  static async pickPackageFile(context: common.UIAbilityContext): Promise<PickedBinaryFile | undefined> {
    const docPicker = new picker.DocumentViewPicker(context);
    const opts = new picker.DocumentSelectOptions();
    opts.maxSelectNumber = 1;
    opts.fileSuffixFilters = ['HarmonyOS Package|.hap,.app,.hsp,.zip'];
    const uris = await docPicker.select(opts);
    if (!uris || uris.length === 0 || !uris[0]) {
      return undefined;
    }
    return MediaPickerHelper.readUriBytes(uris[0], `package_${Date.now()}.hap`, false);
  }
}
