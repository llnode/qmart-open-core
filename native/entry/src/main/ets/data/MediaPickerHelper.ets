import { common } from '@kit.AbilityKit';
import { fileIo, picker } from '@kit.CoreFileKit';
import { photoAccessHelper } from '@kit.MediaLibraryKit';

export interface PickedBinaryFile {
  filename: string;
  mimeType: string;
  bytes: Uint8Array;
}

const DEFAULT_MAX_IMAGE_BYTES: number = 10 * 1024 * 1024;
const MAX_SCREENSHOT_SELECT: number = 10;
const READ_CHUNK_BYTES: number = 64 * 1024;

/**
 * Safe asynchronous file / gallery picker for HarmonyOS (Phone, Tablet, PC 2in1, TV).
 *
 * Reads selected URIs off the UI main thread in bounded chunks, enforces `maxBytes`
 * BEFORE allocating the final buffer, and validates magic bytes for images so
 * non-image files cannot masquerade as PNG/JPEG/WebP uploads.
 */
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
    return '';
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

  static async readUriBytes(
    uri: string,
    fallbackBaseName: string,
    forceImageMime: boolean,
    maxBytes: number = DEFAULT_MAX_IMAGE_BYTES
  ): Promise<PickedBinaryFile> {
    const cap = Math.max(1024, maxBytes);
    const file = await fileIo.open(uri, fileIo.OpenMode.READ_ONLY);
    try {
      const stat = await fileIo.stat(file.fd);
      const declaredSize = Number(stat.size);
      if (Number.isFinite(declaredSize) && declaredSize > cap) {
        throw new Error(`File exceeds maximum allowed size (${Math.round(cap / (1024 * 1024))} MB)`);
      }

      const chunks: Uint8Array[] = [];
      let totalRead = 0;
      while (true) {
        const remaining = cap - totalRead + 1;
        const step = Math.min(READ_CHUNK_BYTES, remaining);
        const chunkBuf = new ArrayBuffer(step);
        // Sequential read without breaking on `n < step` so short POSIX/FUSE reads never truncate files.
        const n = await fileIo.read(file.fd, chunkBuf);
        if (n <= 0) {
          break;
        }
        totalRead += n;
        if (totalRead > cap) {
          throw new Error(`File exceeds maximum allowed size (${Math.round(cap / (1024 * 1024))} MB)`);
        }
        chunks.push(new Uint8Array(chunkBuf, 0, n));
      }

      if (totalRead <= 0) {
        throw new Error('Selected file is empty');
      }

      const bytes = new Uint8Array(totalRead);
      let cursor = 0;
      for (let i = 0; i < chunks.length; i++) {
        bytes.set(chunks[i], cursor);
        cursor += chunks[i].byteLength;
      }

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
        if (mime.length === 0) {
          throw new Error('Unsupported image format: only PNG, JPEG, and WebP are accepted');
        }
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
        await fileIo.close(file.fd);
      } catch (_) {
        // ignore close error
      }
    }
  }

  /** Pick 1..N images from HarmonyOS system gallery (no sensitive photo permission needed). */
  static async pickImagesFromGallery(
    maxCount: number = 1,
    maxBytes: number = DEFAULT_MAX_IMAGE_BYTES
  ): Promise<PickedBinaryFile[]> {
    const photoPicker = new photoAccessHelper.PhotoViewPicker();
    const opts = new photoAccessHelper.PhotoSelectOptions();
    opts.MIMEType = photoAccessHelper.PhotoViewMIMETypes.IMAGE_TYPE;
    opts.maxSelectNumber = Math.max(1, Math.min(MAX_SCREENSHOT_SELECT, maxCount));
    const result = await photoPicker.select(opts);
    const uris = result?.photoUris ?? [];
    const picked: PickedBinaryFile[] = [];
    for (let i = 0; i < uris.length; i++) {
      const uri = uris[i];
      if (uri && uri.length > 0) {
        picked.push(await MediaPickerHelper.readUriBytes(uri, `image_${Date.now()}_${i}`, true, maxBytes));
      }
    }
    return picked;
  }

  /** Pick 1..N images via HarmonyOS file manager (works on Phone / Tablet / PC 2in1 / TV). */
  static async pickImagesFromFiles(
    context: common.UIAbilityContext,
    maxCount: number = 1,
    maxBytes: number = DEFAULT_MAX_IMAGE_BYTES
  ): Promise<PickedBinaryFile[]> {
    const docPicker = new picker.DocumentViewPicker(context);
    const opts = new picker.DocumentSelectOptions();
    opts.maxSelectNumber = Math.max(1, Math.min(MAX_SCREENSHOT_SELECT, maxCount));
    opts.fileSuffixFilters = ['Images|.png,.jpg,.jpeg,.webp'];
    const uris = await docPicker.select(opts);
    const picked: PickedBinaryFile[] = [];
    for (let i = 0; i < uris.length; i++) {
      const uri = uris[i];
      if (uri && uri.length > 0) {
        picked.push(await MediaPickerHelper.readUriBytes(uri, `image_${Date.now()}_${i}`, true, maxBytes));
      }
    }
    return picked;
  }
}
